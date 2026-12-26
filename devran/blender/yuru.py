"""Bahçede yürüyen, koşan ve seksek oynayanlar.

Adımlar elle çizilmez: basan ayak yerde sabit kalacak biçimde bileğin yolu yazılır, diz ters kinematikle bulunur. Kişiler bahçenin ışığını taşıyan
küçük bir sahnede her kare için ayrı çekilir; gölgeleri beyaz zeminde ölçülür. Kurgu ikisini derinliğiyle bahçeye yerleştirir.

ANNY=anny-0.6.2-py3-none-any.whl python yuru.py --cikti /tmp/devran/gemi [--kareler 48,49]      -> e_{kare}_y.npz
"""
import argparse, copy, math, os, sys, time
import numpy as np
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [YER, os.path.join(YER, "..", "motor")]
import cekimler as C, yol, beden
from beden import eks

OLCU = {                                                               # uyluk, baldır, bilek yüksekliği, bilekten tabana (x, z), bilekten topuğa (x, z), kalça genişliği
    "sepetli": (.390, .396, .072, (.130, -.047), (-.045, -.072), .055), "ucak": (.253, .232, .048, (.084, -.031), (-.030, -.048), .03), "kiz": (.316, .294, .058, (.097, -.037), (-.035, -.058), .05)}
YURU, KOS = 1.04, .92                                                  # iki adımın boyu (m)
yum = lambda x: x * x * (3 - 2 * x)
sik = lambda x: min(max(x, 0.), 1.)
_don = lambda p, v: (v[0] * math.cos(p) + v[1] * math.sin(p), -v[0] * math.sin(p) + v[1] * math.cos(p))       # p > 0: burun aşağı


def adim(u, O, boy, bas, pmax, pvur, zs, on=1.):
    """Bir ayağın çevrimi (u = 0: topuk yere değer): bileğin kalçaya göre x'i, yüksekliği, ayağın eğimi. bas: yerde geçen pay."""
    l1, l2, za, b, h, _ = O; u %= 1.
    def dur(u):
        x = (bas / 2 - u) * boy; p = -pvur * (1 - sik(u / .08)) + pmax * sik((u - .56 * bas) / (.44 * bas)) ** 1.7
        if p < 0: q = _don(p, (-h[0], -h[1])); return x + h[0] + q[0], q[1], p
        q = _don(p, (-b[0], -b[1])); return x + b[0] + q[0], za + b[1] + q[1], p
    if u <= bas: return dur(u)
    w = (u - bas) / (1 - bas); x0, z0, p0 = dur(bas); x1, z1, p1 = dur(0.); m = -boy * (1 - bas); x = (2 * w ** 3 - 3 * w ** 2 + 1) * x0 + (w ** 3 - 2 * w ** 2 + w) * m + (3 * w ** 2 - 2 * w ** 3) * x1 + (w ** 3 - w ** 2) * m
    return x, z0 + (z1 - z0) * yum(w) + zs * math.sin(math.pi * w ** .75), p0 * 1.12 * (1 - yum(sik(w * 1.25))) + p1 * yum(sik(w * 1.25))


def bacak(P, yan, O, H, A, x0=.02, ic=None):
    """Kalça yüksekliği H, bilek A = (x, z, eğim): uyluk, baldır, ayak yönleri. Döner: tabanın en alçak noktası."""
    l1, l2, za, b, h, g = O; g = g if ic is None else ic; dx, dz = A[0], H - A[1]; d = min(math.hypot(dx, dz), l1 + l2 - .003); k = math.atan2(dx, dz); a = math.acos(max(-1., min(1., (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))); t = k + a; K = (l1 * math.sin(t), H - l1 * math.cos(t)); B = (math.sin(k) * d, H - math.cos(k) * d); s = ((B[0] - K[0]) / l2, (B[1] - K[1]) / l2)
    y = -g if yan == "Left" else g; P[yan + "UpLeg"] = ((math.sin(t), y / (l1 + l2), -math.cos(t)),); P[yan + "Leg"] = ((s[0], y / (l1 + l2), s[1]),); f = _don(A[2], b); P[yan + "Foot"] = ((f[0], -y * .06, f[1]),); q = _don(A[2] * .3, (.96, -.26)); P[yan + "ToeBase"] = ((q[0], -y * .06, q[1]),)
    return min(B[1] + _don(A[2], h)[1], B[1] + f[1] - (za + b[1]))


def poz_yuru(u):
    """Sepetli kız: sakin yürüyüş, sepet önde iki elle."""
    O = OLCU["sepetli"]; P = {}; H = .815 - .012 * math.cos(4 * math.pi * u); y = min(bacak(P, "Right", O, H, adim(u, O, YURU, .62, .86, .30, .035)), bacak(P, "Left", O, H, adim(u + .5, O, YURU, .62, .86, .30, .035))); t = .09 * math.cos(2 * math.pi * u)
    P["Hips"] = eks((0, 0, 1), t) @ eks((1, 0, 0), .025 * math.sin(2 * math.pi * u)); P["Spine"] = eks((0, 0, 1), -.6 * t); P["Spine1"] = eks((0, 0, 1), -.6 * t) @ eks((0, 1, 0), .03); P["Head"] = eks((0, 0, 1), .10 + .04 * math.sin(2 * math.pi * u)); return P, max(0., y)


def poz_kos(u):
    """Uçak olan çocuk: kollar kanat, küçük koşar adım."""
    O = OLCU["ucak"]; P = {}; b = .43; H = .484 - .020 * math.cos(4 * math.pi * (u - b / 2)); y = min(bacak(P, "Right", O, H, adim(u, O, KOS, b, .95, .10, .085)), bacak(P, "Left", O, H, adim(u + .5, O, KOS, b, .95, .10, .085))); t = .16 * math.cos(2 * math.pi * u); s = math.sin(2 * math.pi * u)
    P["Hips"] = eks((0, 0, 1), t); P["Spine"] = eks((0, 0, 1), -.5 * t); P["Spine1"] = eks((0, 0, 1), -.7 * t) @ eks((0, 1, 0), .17)
    for y_, k in (("Right", -1), ("Left", 1)): z = .10 + .10 * s * k; P[y_ + "Arm"] = ((.05, k, z),); P[y_ + "ForeArm"] = ((.05, k, z + .06), 0.); P[y_ + "Hand"] = ((.05, k, z + .04), 0.)
    return P, max(0., y)


SEK0, SEK, SEKB = 5.4, .62, .427; CIFT = (0, 0, 0, 1, 0, 1, 1)           # çizgiye göre: 1, 2, 3 tek ayak; 4-5 iki ayak; 6 tek; 7-8 iki ayak


def seksek(t):
    """Seksek oynayan kız: x (m) ve duruş. Her sıçrama: çömel-it (0,40), havada süzül (0,60)."""
    O = OLCU["kiz"]; q = (t - SEK0) / SEK; i = int(math.floor(q)) if q > 0 else 0; u = q - i if q > 0 else 0.
    if q >= 7: i, u = 7, 0.
    tur = lambda n: CIFT[n - 1] if n else 1; b, a = tur(i), tur(min(i + 1, 7)); P = {}; ha = max(0., (u - .40) / .60); dal = ha > 0; H0 = .655; cok = .085
    if q <= 0 or q >= 7: k = math.exp(-max(0., q - 7) * 6.) if q >= 7 else 0.; H = H0 - cok * .8 * k - .004 * math.sin(t * 2.1); z = 0.; ge = 0.
    elif not dal: v = u / .40; H = H0 - cok * math.sin(math.pi * v) ** .8 * (1 if i else yum(v) * .9 + .1); z = 0.; ge = .10 * yum(v)
    else: H = H0; z = .165 * 4 * ha * (1 - ha); ge = .10 + .90 * ha
    n = b if ha < .45 else a; w = yum(sik((ha - .25) / .4)) if dal else 0.; tek = (1 - b) * (1 - w) + (1 - a) * w                         # tek: 1 = sağ ayak havada
    bx = -(ge if not dal or ha < .5 else ge - 1) * SEKB * (1 if not dal else 0) ; c = math.sin(math.pi * ha) if dal else 0.
    yl = bacak(P, "Left", O, H, (bx + .03 * c, O[2] + .05 * c + (0 if not dal else 0), .5 * c), ic=.05 * tek - .045 * (1 - tek)); A = (bx * (1 - tek) + (-.20) * tek + .03 * c, O[2] + .05 * c + .27 * tek, .5 * c + 1.1 * tek); yr = bacak(P, "Right", O, H, A, ic=.03 * tek - .045 * (1 - tek)); y = min(yl, yr)
    k_ = .10 + .55 * c - .25 * (1 - (H - H0 + cok) / cok) * (q > 0)
    for s, k in (("Right", -1), ("Left", 1)): P[s + "Arm"] = ((.12, k * .9, k_),); P[s + "ForeArm"] = ((.20, k * .78, k_ + .35), 0.); P[s + "Hand"] = ((.20, k * .78, k_ + .3), 0.)
    P["Spine1"] = eks((0, 1, 0), .10 + .9 * max(0., H0 - H)); P["Head"] = eks((0, 1, 0), .10); return -9.98 + SEKB * min(i + ge, 7.), P, max(0., y) if not dal else 0., z


# ---------------------------------------------------------------- yollar
def _sepetli(t): s = .75 * t; d = math.hypot(7.5, .13); return (9.5 - 7.5 * s / d, .42 + .13 * s / d, math.atan2(.13, -7.5)), s / YURU
_T = np.linspace(-1, 12, 5201); _a = 1.05 * _T + 1.2; _s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(1.25 * np.cos(_a)), np.diff(1.05 * np.sin(_a))))])
def _ucak(t): a = 1.05 * t + 1.2; return (-6. + 1.25 * math.cos(a), -2.35 + 1.05 * math.sin(a), math.atan2(1.05 * math.cos(a), -1.25 * math.sin(a))), float(np.interp(t, _T, _s)) / KOS


PARCA = {"sepetli": 4, "kiz": 8, "ucak": 10}                               # cekimler.dunya'daki parça numaraları (halka 1, gövde 2, kişiler 3'ten başlar)


GOLGE = np.array([.46, .40]) / .79                                     # güneşin yerdeki kayması (boy başına, blok boyunca ve enine)
KAPLA = {"sepetli": (.66, 1.75), "ucak": (.70, 1.18), "kiz": (.72, 1.75)}  # kişiyi saran silindir: yarıçap, boy (m)


def kutu(ad, M, s, golge=False, W=1920, H=804):
    """Kişinin (ya da yerdeki gölgesinin) ekrandaki kutusu: çift sayılı x0, x1, y0, y1 ya da None. M: halka içindeki matrisi."""
    L = C.dunya(s)[1]; ax, k = np.asarray(s["ax"], float), np.asarray(s["kam"], float); r, h = KAPLA[ad]; a = np.linspace(0, 2 * math.pi, 13)[:-1]; P = np.array([(r * math.cos(q), r * math.sin(q), z) for q in a for z in (-.03, h)]); am = yol.ANA; t, e, u = np.array([0, -math.sin(am), math.cos(am)]), np.array([-1., 0, 0]), np.array([0, -math.cos(am), -math.sin(am)]); X = P @ M[:3, :3].T + M[:3, 3]
    if golge: z = P[:, 2:].clip(0); X = X - z * u + z * GOLGE[0] * t + z * GOLGE[1] * e
    d = (X @ L[:3, :3].T + L[:3, 3] - k) @ ax.T; f = W / 2 * s["mm"] / 18; x, y = (W - 1) / 2 + f * d[:, 0] / d[:, 2], (H - 1) / 2 - f * d[:, 1] / d[:, 2]; q = max(0, int(x.min()) - 3) // 2 * 2, min(W, (int(x.max()) + 5) // 2 * 2), max(0, int(y.min()) - 3) // 2 * 2, min(H, (int(y.max()) + 5) // 2 * 2); return q if q[1] - q[0] > 8 and q[3] - q[2] > 8 else None


# ---------------------------------------------------------------- sahne
class Sahne:
    def __init__(self, anny, cekim="e"):
        import bpy, sahne, bahce, malzeme
        from orgu import Orgu
        self.CAM = .75 if cekim == "e" else 1.                             # e: bahçeye camlı tavandan bakılır; ışığın dörtte biri camda kalır (gerçek kareyle ölçüldü). x: kamera içeride
        self.cekim = cekim; self.bpy, self.sahne, self.bahce = bpy, sahne, bahce; self.sc, self.cam = sahne.temiz(); sahne.katmanli(self.sc); self.D = beden.Veri(anny); self.kol = bpy.data.collections.new("Kişiler"); self.sc.collection.children.link(self.kol); self.zem = bpy.data.collections.new("Zemin"); self.sc.collection.children.link(self.zem)
        for ad in ("ten_mat", "kumas"):                                    # aynı malzeme her duruş için yeniden kurulmasın
            f, B = getattr(beden, ad), {}; setattr(beden, ad, lambda *a, f=f, B=B, **k: B.setdefault(repr((a, k)), None) or B.__setitem__(repr((a, k)), f(*a, **k)) or B[repr((a, k))])
        self.MT = bahce.hepsi(); self.MT["cam_ic"] = malzeme.camlar("Bardak camı", (.98, .99, .98), .93); o = Orgu(3); bahce.kabuk(o); bahce.duz_kare(o, 4.9, 12.6, -bahce.EN, 0., .003, "karo", 14); bahce.duz_kare(o, 4.9, 12.6, 1.22, bahce.EN, .003, "karo", 14); bahce.duz_kare(o, -3.4, 4.9, -bahce.EN, 0., .006, "tahta", 14); bahce.duz_kare(o, -3.4, 4.9, 1.22, bahce.EN, .006, "tahta", 14); bahce.duz_kare(o, -12.6, -3.4, -bahce.EN, 0., .004, "cim", 14); bahce.duz_kare(o, -12.6, -3.4, 1.22, bahce.EN, .004, "cim", 14); self.yer = bahce.bagla(o, "Zemin", self.MT, self.zem, yol.ANA)
        m, nt, N = malzeme.yeni("Beyaz"); nt.links.new(N("ShaderNodeBsdfDiffuse", {"Color": (.5, .5, .5, 1)}).outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); self.beyaz = m; o = Orgu(4); bahce.duz_kare(o, -12.6, 12.6, -bahce.EN, bahce.EN, .008, "beyaz", 30); self.olcek = bahce.bagla(o, "Ölçü", {**self.MT, "beyaz": m}, self.zem, yol.ANA); self.sc.world.node_tree.nodes["Işık"].outputs[0].default_value = 0.; self.sc.world.node_tree.nodes["Yansı"].outputs[0].default_value = 0.
        am = yol.ANA; t = np.array([0, -math.sin(am), math.cos(am)]); s = np.array([-1., 0, 0]); u = np.array([0, -math.cos(am), -math.sin(am)])
        def isik(ad, tip, guc, renk, d, y=(0, 0, 0), **oz):
            from mathutils import Matrix
            l = bpy.data.lights.new(ad, tip); l.energy = guc; l.color = renk; [setattr(l, a, b) for a, b in oz.items()]; w = bpy.data.objects.new(ad, l); self.sc.collection.objects.link(w); z = -beden.birim(t * d[0] + s * d[1] + u * d[2]); x = beden.birim(np.cross(t if abs(z @ t) < .9 else s, z)); q = np.cross(z, x); p = t * y[0] + s * y[1] - u * (yol.RT - y[2]); w.matrix_world = Matrix([[float(v) for v in (x[i], q[i], z[i], p[i])] for i in range(3)] + [[0, 0, 0, 1]]); return w
        isik("Akşam güneşi", "SUN", 15. * self.CAM, (.98, .75, .48), (.46, .40, -.79), angle=math.radians(2.2)); isik("Dolgu", "AREA", 430. * self.CAM, (.62, .82, 1.), (0, 0, -1), (0, 0, bahce.TAV - .1), shape="RECTANGLE", size=8., size_y=24.); self.B = {}

    def durus(self, ad, anah, P, yere):
        """Bir duruşu kurar (varsa bulur): kişinin kök nesnesi."""
        if anah in self.B: return self.B[anah]
        for a in [a for a in self.B if a[0] == "kiz" == ad]:               # seksek duruşları bir kez kullanılır: bellek dolmasın
            O = [self.B[a], *self.B.pop(a).children_recursive]; self.bpy.data.batch_remove([*O, *{o.data for o in O if o.data}])
        q = copy.deepcopy(beden.HEPSI()[ad + "_e"]); q["P"] = {**q["P"], **P}; q["yere"] = yere
        if q["sac"]["tur"] == "kuyruk": q["sac"]["sal"] = .024 * math.cos(2 * math.pi * anah[1] / 32 - .9)        # at kuyruğu adımla sallanır
        K = {}; beden.diz(K, ad + "_e", q, beden.hazirla(self.D, ad + "_e", q)); d = f"/tmp/_duruş_{os.getpid()}.npz"; np.savez(d, **K); eski = beden.DOSYA; beden.DOSYA = d
        try: k = self.bahce.kisi_kur(ad, self.MT, self.kol)
        finally: beden.DOSYA = eski
        for o in (k, *k.children_recursive): o.pass_index = PARCA[ad]
        self.B[anah] = k; return k

    def kisi(self, ad, t):
        """t anındaki kişi: kök nesne ve halka içindeki matrisi."""
        if ad == "kiz": t = 0. if t < SEK0 else min(t, SEK0 + 9 * SEK); x, P, yere, z = seksek(t); k = self.durus(ad, (ad, round(t * C.FPS)), P, yere); return k, yol.yer4(yol.ANA, x, .62, z + .004, 0.)
        (x, y, yon), f = (_sepetli if ad == "sepetli" else _ucak)(t); n = 32 if ad == "sepetli" else 20; i = int(round((f % 1.) * n)) % n; P, yere = (poz_yuru if ad == "sepetli" else poz_kos)(i / n); M = yol.yer4(yol.ANA, x, y, .004, yon)
        if ad == "ucak": M[:3, :3] = M[:3, :3] @ eks((1, 0, 0), -.10)       # dönerken içeri yatar
        return self.durus(ad, (ad, i), P, yere), M

    def cek(self, f, W=1920, H=804, spp=(26, 14)):
        """Görünen her kişi için renk (saydam zeminde), derinlik ve gölge çarpanı. Gölge yarı boyda, yalnız doğrudan ışıkla ölçülür."""
        import cv2
        from mathutils import Matrix
        s = C.durum(self.cekim, f / C.FPS); T = s["t"] + s.get("kisi", 0.); L = C.dunya(s)[1]; R = L[:3, :3]; self.sahne.kamera(self.cam, R.T @ (np.asarray(s["kam"], float) - L[:3, 3]), np.asarray(s["ax"], float) @ R, s["mm"]); S = []; Q = {}; c = self.sc.cycles; d = f"/tmp/_y{os.getpid()}.exr"; sn = lambda b: (b[0] / W, b[1] / W, 1 - b[3] / H, 1 - b[2] / H); gor = lambda O, v: [setattr(o, "visible_camera", v) for o in O]
        for ad in PARCA:
            k, M = self.kisi(ad, T); b, e = kutu(ad, M, s, False, W, H), kutu(ad, M, s, True, W, H)
            if b or e: S.append((ad, k, M, b, e))
        for o in self.kol.objects: o.hide_render = True
        for _, k, M, _, _ in S:
            k.matrix_world = Matrix(M.tolist())
            for o in (k, *k.children_recursive): o.hide_render = False
        self.yer.visible_camera = False; self.yer.hide_render = False; self.olcek.hide_render = True; gor(self.kol.objects, False); c.max_bounces = 4
        for ad, k, M, b, e in S:
            if not b: continue
            bu = [k, *k.children_recursive]; gor(bu, True); g, z, _, y = self.sahne.cek_kat(self.sc, W, H, spp[0], d, sn(b), f); gor(bu, False); Q.update({f"g_{ad}": g.astype(np.float16), f"z_{ad}": z.astype(np.float32), f"y_{ad}": np.array(y)})
        self.yer.hide_render = True; self.olcek.hide_render = False; c.max_bounces = 0
        for ad, k, M, b, e in S:
            if not e: continue
            h, _, _, y = self.sahne.cek_kat(self.sc, W // 2, H // 2, spp[1], d, sn(e), f); h = h[..., :3]; v = h.min(-1) > 1e-3; n = np.percentile(h[v], 80, axis=0) if v.sum() > 50 else np.ones(3); q = np.where(v[..., None], np.clip(h / n / .95, 0, 1.), 1.).astype(np.float32); q = np.clip(cv2.resize(q, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC), 0, 1); Q.update({f"s_{ad}": q.astype(np.float16), f"t_{ad}": np.array(y) * 2})
        return Q


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cikti", default="/tmp/devran/gemi"); ap.add_argument("--kareler", default=""); ap.add_argument("--faz", default="0/1"); ap.add_argument("--cekim", default="e"); A = ap.parse_args(); a, b = map(int, A.faz.split("/")); os.makedirs(A.cikti, exist_ok=True); G = None
    for f in ([int(x) for x in A.kareler.split(",")] if A.kareler else range(int(C.SURE[A.cekim] * C.FPS)))[a::b]:
        d = f"{A.cikti}/{A.cekim}_{f:04d}_y.npz"
        if os.path.exists(d): continue
        G = G or Sahne(os.environ["ANNY"], A.cekim); t = time.time(); np.savez(d[:-4] + f".{os.getpid()}.npz", **G.cek(f, spp=(26, 14) if A.cekim == "e" else (16, 8))); os.replace(d[:-4] + f".{os.getpid()}.npz", d); print(f"YURU {f} {time.time() - t:.1f}", flush=True)


if __name__ == "__main__": main()
