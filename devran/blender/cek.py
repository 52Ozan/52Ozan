"""Katmanları üretir. python cek.py a,b --katman arka|gemi --olcek .8333 --adim 2 --faz 0/1 --cikti klasor

arka: kara delik, gaz ve gökyüzü (yıldızsız) + yıldızlara kalan geçirgenlik. gemi: Cycles anahtar kareleri; renk, derinlik ve parça numarası.
Var olan kareler atlanır, yarıda kalan iş aynı komutla sürer.
"""
import sys, os, math, time, argparse
import numpy as np
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [YER, os.path.join(YER, "..", "motor")]
if {"gemi", "not"} & {*sys.argv} or os.environ.get("DEVRAN_BPY"): import bpy      # önce Blender yüklenmeli: iki tarafın iş parçacığı kitaplığı aynı olsun
import motor as M, cekimler as C
SAKLA = os.environ.get("DEVRAN_SAKLA", "/tmp/devran"); os.makedirs(SAKLA, exist_ok=True)


def motor_kur(ince=True):
    if ince: M.disk_kur(4096, 1152, 40, 14, saklama=SAKLA)
    else: M.disk_kur(2048, 576, 32, 12, saklama=SAKLA)
    M.BASE.update(haze=.0005); y = os.path.join(SAKLA, "gemi_ag.npz")
    if os.path.exists(y): M.gemi_yukle(y)


_yakin = [None]
def yakin(ad, ince=True):
    """Alçak uçuş için kameranın altındaki gazı ince örgüyle pişirir."""
    if _yakin[0] == ad: return
    if ad != "f": M.lib.dv_yakin_kapat(); _yakin[0] = ad; return
    n = 1. if ince else .5; M.yakin_kur(*C.YAKIN_F, int(3072 * n), int(1280 * n), 64, 16); _yakin[0] = ad


_iz = {}
def iz_goku(tur, W=4096, H=2048):
    """Yıldız izleri: gökyüzü haritasında her yıldız, deliğin ekseni çevresinde 'tur' kadar uzayan bir yaya döner. Harita satırları enlemdir: yay, satır boyunca ortalamadır."""
    if "yildiz" not in _iz:
        r = np.random.default_rng(20140711); n = 26000; z = r.uniform(-1, 1, n); u = r.random(n); F = np.minimum(.05 * (1 - u) ** -.92, 60.); T = r.normal(0, 1, n); renk = np.stack([1 + .28 * np.clip(-T, -1, 1.6), np.ones(n) * .95, 1 + .34 * np.clip(T, -1.2, 1.6)], 1); a = np.zeros((H, W, 3), np.float32); y = np.arccos(z) / math.pi * H - .5; x = r.random(n) * W
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                j, i = np.round(y).astype(int) + dy, np.round(x).astype(int) + dx; g = np.exp(-((j - y) ** 2 + ((i - x) * np.sqrt(np.maximum(1 - z * z, .01))) ** 2) / (2 * .62 ** 2)) * F; k = (j >= 0) & (j < H); np.add.at(a, (j[k], i[k] % W), (g[:, None] * renk).astype(np.float32)[k])
        _iz["yildiz"] = np.concatenate([a, a], 1).cumsum(1, dtype=np.float64)
    c = _iz["yildiz"]; L = max(1, int(round(tur * W))); q = np.concatenate([np.zeros((H, 1, 3)), c], 1); i = np.arange(W); return ((q[:, i + L] - q[:, i]) / max(L, 1) ** .72).astype(np.float32)


def ortak(s): return dict(time0=s["zaman"], fall0=s["dus"])


def arka(s, s1, W, H, spp=3, ek=3, tohum=1, yildiz=False, **k):
    """RGBA: gaz + gökyüzü, alfa: yıldızlara kalan geçirgenlik."""
    if s.get("Gisik") is not None or s.get("isikli"): M.gemi_isik(harita_uzak(s))
    if s.get("iz", 0) > 1e-4: g = np.ascontiguousarray(iz_goku(s["iz"])); M.lib.dv_gok(g.ctypes.data, g.shape[1], g.shape[0]); s["mot"].update(sky=1.6 * C.yay((s["t"] - 17.6) / 2.4))
    z = dict(s["mot"]); z.update(ortak(s)); z.update(time1=s1["zaman"], fall1=s1["dus"]); z.update(k); st = z.pop("stars", M.BASE["stars"]); return M.render(W, H, s["G"], s["ax"], pos1=s1["G"], ax1=s1["ax"], tanx=18 / s["mm"], spp=spp, adapt=ek, seed=tohum, stars=st if yildiz else 0, **z)


def yildizlar(s, W, H, taban):
    """Hazır karenin üstüne yalnızca yıldızları basar."""
    z = dict(s["mot"]); z.update(ortak(s)); z.update(spp=0, gemi=0, nehir=0, disc=0, haze=0); z.setdefault("stars", M.BASE["stars"]); k = (W / 1920) ** 1.2; z["stars"] *= k; z["starpsf"] = M.BASE["starpsf"] * max(.72, (W / 1920) ** .5); return M.render(W, H, s["G"], s["ax"], tanx=18 / s["mm"], taban=taban, **z)


def harita_uzak(s):
    """Eğri uzaydaki geminin ışığı."""
    if s.get("isikli"):       # nehir sahnesi: çizgilerin soluk ışığı + yıldız ışığı
        e = np.zeros((64, 128, 4), np.float32); th = np.linspace(1, -1, 64)[:, None]; ph = np.linspace(math.pi, -math.pi, 128); e[..., :3] = np.float32([.030, .055, .075]); e[..., :3] += (np.exp(-(th / .32) ** 2) * (1.1 + .5 * np.sin(ph * 3)))[..., None] * np.float32([.12, .42, .56]); k = np.exp(-((ph - .9) / .35) ** 2) * np.exp(-((th - .35) / .22) ** 2); e[..., :3] += k[..., None] * np.float32([11., 9.4, 7.6]); return e
    g = s["Gisik"]; return M.render(512, 256, g, np.eye(3), proj=1, spp=2, stars=0, time0=s["zaman"])


def cevre(s, w=1024):
    """Geminin bulunduğu yerden 360 derecelik ışık haritası (Blender düzeni)."""
    z = {k: v for k, v in s["mot"].items() if not k.startswith("gemi")}; e = M.render(w, w // 2, s["G"], np.eye(3), proj=1, spp=2, **{**z, **ortak(s), "stars": 0})[..., :3]; e = np.minimum(np.nan_to_num(e), 60.)
    return e + np.float32([.50, .65, 1.]) * s.get("dolgu", 0.) * 26 / max(s.get("isik", 26), 1e-3)


class Gemi:
    """Cycles sahnesi: DEVRAN ve kopan levhalar."""
    def __init__(self, bahceli=False, yakin=False):
        import bpy, sahne, gemi, kopma, malzeme
        self.bpy, self.sahne, self.malzeme = bpy, sahne, malzeme; self.sc, self.cam = sahne.temiz(); sahne.katmanli(self.sc); self.tur = bahceli, yakin; self.kok, self.don, self.MT, *q = gemi.kur(bahceli=bahceli, yakin=yakin); self.kisi = q[0] if q else []; kol = bpy.data.collections.new("Levhalar"); self.sc.collection.children.link(kol); self.levha = kopma.kur(self.MT, kol); self.kolL = kol; self.son = None
        for m in bpy.data.materials:                                       # pikselden küçük pürüz basamakları hesaplanmaz
            for x in (m.node_tree.nodes if m.node_tree else ()):
                if x.type == "TEX_NOISE" and not x.inputs["Detail"].is_linked: x.inputs["Detail"].default_value = {8.: 5.5, 7.: 4.}.get(round(x.inputs["Detail"].default_value, 3), x.inputs["Detail"].default_value)
        P = []                                                             # ekrandaki kutuyu bulmak için dış noktalar
        for k in range(24): a = k / 24 * 2 * math.pi; P += [(x, 46.5 * math.cos(a), 46.5 * math.sin(a)) for x in (-13.8, 8.2)]
        P += [(x, y, z) for x in (-51, 35.2) for y in (-6.8, 6.8) for z in (-6.8, 6.8)] + [(x, y * 24.5, 0) for x in (-25, -36.5) for y in (-1, 1)] + [(x, 0, y * 24.5) for x in (-25, -36.5) for y in (-1, 1)]; self.P = np.array(P)

    def kur(self, s):
        import mathutils
        n = self.MT; L = C.dunya(s); self.kok.matrix_world = mathutils.Matrix((L[2]).tolist()); self.don.rotation_euler = (s["don"], 0, 0); kop = "kopma" in s; self.kolL.hide_render = not kop
        if kop:
            for i, o in enumerate(self.levha): o.matrix_world = mathutils.Matrix(L[3 + i].tolist())
        for i, o in enumerate(self.kisi):
            o.matrix_world = mathutils.Matrix(L[3 + i].tolist()); g = s["ad"] == "x" and 3 + i in (4, 8, 10)        # bahçede adım atanlar ayrı çekilir (yuru.py)
            if o.hide_render != g:
                for q in (o, *o.children_recursive): q.hide_render = g
        g = lambda ad: n[ad].node_tree.nodes["Güç"].outputs[0]; g("alev").default_value = 7 * s["guc"]; g("huzme").default_value = 1.5 * s["guc"]
        for o in self.bpy.data.objects:
            if "hüzme" in o.name: o.hide_render = True          # motor huzmeleri birleştirmede hacim olarak çizilir
        cak = max(math.exp(-((s["t"] % 1.6) / .05) ** 2), math.exp(-(((s["t"] - .22) % 1.6) / .05) ** 2)); g("isik_beyaz").default_value = 3.; k = 1 - s.get("sonuk", 0.)
        if s.get("alarm"): k *= .72 + .28 * (math.sin(s["t"] * 23) * math.sin(s["t"] * 7.7) > -.45)
        self.malzeme.isiklar(n, max(k, 0.)); self.sahne.kamera(self.cam, s["kam"], s["ax"], s["mm"])

    def sinir(self, s, W, H):
        tx = 18 / s["mm"]; ty = tx * H / W; L = C.dunya(s)[2]; P = self.P
        if s["guc"] > .01: P = np.concatenate([P, [(-112, y, z) for y in (-7, 7) for z in (-7, 7)], [(-46, 46 * math.cos(a), 46 * math.sin(a)) for a in np.arange(8) * math.pi / 4]])
        P = P @ L[:3, :3].T
        if "kopma" in s: return 0., 1., 0., 1.
        d = (P - np.asarray(s["kam"])) @ np.asarray(s["ax"]).T
        if (d[:, 2] < 2.).any(): return 0., 1., 0., 1.
        X, Y = .5 + .5 * d[:, 0] / d[:, 2] / tx, .5 + .5 * d[:, 1] / d[:, 2] / ty; r = (max(0., X.min() - .012), min(1., X.max() + .012), max(0., Y.min() - .02), min(1., Y.max() + .02)); return r if r[1] - r[0] > .004 and r[3] - r[2] > .004 else None

    def cek(self, s, W, H, spp, tohum=0, dosya="/tmp/_g.exr"):
        k = (s["ad"], round(s["t"] * C.FPS) // s["envher"])
        if self.son != k: self.sahne.harita(self.sc, cevre(s, 1024 if W > 1000 else 512), s["isik"], s["yansi"]); self.son = k
        self.kur(s)
        if self.tur[1]:                                                    # yakın gövde: kamera dönerken köşeler boş kalmasın diye iki yandan taşkın çekilir
            p = 160 * W // C.W0; self.cam.data.lens = s["mm"] * W / (W + 2 * p); g, z, i, _ = self.sahne.cek_kat(self.sc, W + 2 * p, H, spp, dosya, None, tohum); return g, z, i, (-p, 0)
        b = self.sinir(s, W, H)
        if b is None: return np.zeros((1, 1, 4), np.float32), np.full((1, 1), 1e10, np.float32), np.zeros((1, 1), np.uint8), (0, 0)
        return self.sahne.cek_kat(self.sc, W, H, spp, dosya, b, tohum)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("cekim"); ap.add_argument("--katman", default="arka"); ap.add_argument("--olcek", type=float, default=1.); ap.add_argument("--adim", type=int, default=0); ap.add_argument("--faz", default="0/1"); ap.add_argument("--cikti", default="/tmp/devran/kare"); ap.add_argument("--spp", type=int, default=0); ap.add_argument("--kareler", default=""); A = ap.parse_args()
    k = round(12 * A.olcek); W, H = 160 * k, 67 * k; os.makedirs(A.cikti, exist_ok=True); fa, fb = map(int, A.faz.split("/")); motor_kur(); G = None; ge = A.katman == "gemi"
    if A.katman == "not":                                              # kabinde hızla dönen not: ara kareyle kurulamaz, çevresi her karede yeniden çekilir
        import kabin; G = kabin.Kabin()
        for f in range(int(5 * C.FPS), int(10.3 * C.FPS)):
            yol = f"{A.cikti}/j_{f:04d}_n.npz"; k = kabin.not_alani("j", f, W, H)
            if f % 6 == 0 or k is None or os.path.exists(yol): continue
            t0 = time.time(); g, k = G.cek(C.durum("j", f / C.FPS), W, H, A.spp or 12, f, f"/tmp/_{os.getpid()}.exr", k); np.savez(yol[:-4] + f".{os.getpid()}.npz", g=g.astype(np.float16), kutu=np.array(k)); os.replace(yol[:-4] + f".{os.getpid()}.npz", yol); print(f"KARE j {f} not {k} {time.time() - t0:.1f}", flush=True)
        return
    for ad in A.cekim.split(","):
        n = int(round(C.SURE[ad] * C.FPS)); L = [int(x) for x in A.kareler.split(",")] if A.kareler else C.anahtarlar(ad, A.adim) if ge else sorted({*range(0, n, A.adim or C.ADIM[ad]), n - 1})
        if not ge: yakin(ad)
        for f in L[fa::fb]:
            yol = f"{A.cikti}/{ad}_{f:04d}_{'g' if ge else 'a'}.npz"
            if os.path.exists(yol): continue
            t0 = time.time(); s = C.durum(ad, f / C.FPS)
            if ge and ad in C.KABIN:
                import kabin
                if not isinstance(G, kabin.Kabin): G = kabin.Kabin()
                veri = dict(g=G.cek(s, W, H, A.spp or 18, f, f"/tmp/_{os.getpid()}.exr").astype(np.float16))
            elif ge:
                if not isinstance(G, Gemi) or G.tur != (ad in "ex", ad == "b"): G = Gemi(ad in "ex", ad == "b")
                g, z, i, yer = G.cek(s, W, H, A.spp or 14, f, f"/tmp/_{os.getpid()}.exr"); veri = dict(g=g.astype(np.float16), z=G.sahne.z_kodla(z), i=i, yer=yer, boy=W)
            else: a = arka(s, C.durum(ad, min((f + .5) / C.FPS, C.SURE[ad])), W, H, A.spp or s.get("spp", 3), 3, f + 1); veri = dict(a=a.astype(np.float16))
            np.savez(yol[:-4] + f".{os.getpid()}.npz", **veri); os.replace(yol[:-4] + f".{os.getpid()}.npz", yol); print(f"KARE {ad} {f}/{n} {A.katman} {time.time() - t0:.1f}", flush=True)


if __name__ == "__main__": main()
