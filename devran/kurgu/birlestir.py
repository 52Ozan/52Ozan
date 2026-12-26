"""Katmanları birleştirir: gaz ve gökyüzü + yıldızlar + gemi ya da kabin + motor huzmesi; mercek ışıması, film eğrisi, yazı, gren.

python birlestir.py a,b --arka klasor --gemi klasor --cikti klasor [--faz 0/2] [--kareler 10,20] [--adim 1]
"""
import argparse, math, os, sys, time
import numpy as np, cv2
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [YER, os.path.join(YER, "..", "blender"), os.path.join(YER, "..", "motor")]
import cekimler as C, ara, canli, renk, huzme
W, H = C.W0, C.H0
yay = C.yay


def buyut(a, w, h):
    """Kara delik karesini tam boya getirir; parlak kenarlarda taşma olmasın diye logaritmik uzayda."""
    if a.shape[1] == w: return a
    t = np.dstack([np.log1p(np.maximum(a[..., :3], 0) * 3), a[..., 3]]); t = cv2.resize(t, (w, h), interpolation=cv2.INTER_CUBIC); y = cv2.GaussianBlur(t[..., :3], (0, 0), 1.1); t[..., :3] = np.maximum(t[..., :3] + (t[..., :3] - y) * .38, 0); return np.dstack([np.expm1(t[..., :3]) / 3, np.clip(t[..., 3], 0, 1)]).astype(np.float32)


def odak_disi(a, d):
    """Dokuz bıçaklı diyaframın odak dışı lekesi, çapı d piksel."""
    if d < 1.2: return a
    k = max(1, int(d / 22)); b = cv2.resize(a, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA) if k > 1 else a; r = d / 2 / k; n = int(math.ceil(r)) + 1; y, x = np.mgrid[-n:n + 1, -n:n + 1]; p = np.arctan2(y, x) + .2; q = np.hypot(x, y) * np.cos((p % (2 * np.pi / 9)) - np.pi / 9) / np.cos(np.pi / 9)
    K = np.clip(r - q + .5, 0, 1).astype(np.float32); K *= 1 + .25 * np.clip(q / max(r, 1), 0, 1) ** 4; K /= K.sum(); b = cv2.filter2D(b, -1, K, borderType=cv2.BORDER_REPLICATE); return cv2.resize(b, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC) if k > 1 else b


def ortu(g):
    """Örtü kanalı gürültüsü giderilmeden gelir: odak dışı (geniş) kenarlarda yumuşatılır."""
    g = np.nan_to_num(g.astype(np.float32)); a = g[..., 3]; w = cv2.boxFilter(((a > .03) & (a < .97)).astype(np.float32), -1, (13, 13)); w = np.clip((w - .30) / .30, 0, 1); g[..., 3] = a * (1 - w) + cv2.GaussianBlur(cv2.medianBlur(a, 5), (0, 0), 2.0) * w; return g


class Kabin:
    """Kabin karelerinin arası optik akışla (saydamlıkla çarpılmış renk üstünde)."""
    def __init__(self, kls, ad): self.kls, self.ad = kls, ad; self.K = sorted(int(x.split("_")[1]) for x in os.listdir(kls) if x.startswith(ad + "_") and x.endswith("_g.npz")); self.bel = {}
    def oku(self, k):
        if k not in self.bel:
            self.bel[k] = ara._T(ortu(np.load(f"{self.kls}/{self.ad}_{k:04d}_g.npz")["g"]))
            if len(self.bel) > 3: self.bel.pop(min(self.bel))
        return self.bel[k]
    def kare(self, f):
        K = self.K; i = K[max(0, int(np.searchsorted(K, f, "right")) - 1)]; j = K[min(len(K) - 1, int(np.searchsorted(K, f)))]
        if i == j: return ara._iT(self.oku(i))
        A, B = self.oku(i), self.oku(j); u = (f - i) / (j - i); gri = lambda t: np.clip((t[..., :3] @ np.float32([.3, .59, .11])) * 110 + t[..., 3] * 45, 0, 255).astype(np.uint8); d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(1); a, b = gri(A), gri(B); F, G = d.calc(a, b, None), d.calc(b, a, None); h, w = a.shape; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        P = cv2.remap(A, xx - u * F[..., 0], yy - u * F[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); Q = cv2.remap(B, xx - (1 - u) * G[..., 0], yy - (1 - u) * G[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); return ara._iT((1 - u) * P + u * Q)


# ---------------------------------------------------------------- yazı
_f = {}
def yazi(metin, px, x, y, font, aralik=0., ss=3):
    """Harf harf dizilmiş yazının 0..1 maskesi; (x, y): orta nokta, ekran oranı; aralik: harf arası (boyun katı)."""
    from PIL import Image, ImageDraw, ImageFont
    px = px * W / C.W0; k = (font, px)
    if k not in _f: _f[k] = ImageFont.truetype(font, int(px * ss))
    F = _f[k]; g = [F.getlength(c) for c in metin]; top = sum(g) + aralik * px * ss * (len(g) - 1); im = Image.new("L", (W * ss, int(px * ss * 2)), 0); d = ImageDraw.Draw(im); q = x * W * ss - top / 2
    for c, w in zip(metin, g): d.text((q, px * ss * 1.35), c, 255, font=F, anchor="ls"); q += w + aralik * px * ss
    m = np.asarray(im.resize((W, im.height // ss), Image.LANCZOS), np.float32) / 255; o = np.zeros((H, W), np.float32); y0 = int(y * H - m.shape[0] * .55); a, b = max(0, y0), min(H, y0 + m.shape[0]); o[a:b] = m[a - y0:b - y0]; return o
def delik(s, dx, dy):
    """Deliğin ekrandaki merkezine göre konum: başlık delikle birlikte kayar."""
    q = np.asarray(s["ax"]) @ -np.asarray(s["G"], float); tx = 18 / s["mm"]; return .5 + .5 * q[0] / q[2] / tx + dx, .5 - .5 * q[1] / q[2] / (tx * H / W) + dy
def belir(t, a, b, g=1., c=1.): return yay((t - a) / g) * (1 - yay((t - b + c) / c))
INCE = "/usr/share/fonts/truetype/montserrat/Montserrat-ExtraLight.ttf"; INCE = INCE if os.path.exists(INCE) else "/usr/share/fonts/opentype/inter/Inter-ExtraLight.otf"
SERIF = "/usr/share/fonts/opentype/ebgaramond/EBGaramond12-Italic.otf"


# ---------------------------------------------------------------- kırıntılar (gelgit sahnesi)
class Kirinti:
    """Zırh koparken saçılan küçük parçalar: her biri kapalı formülle hareket eder, dönerken ışığı yakalar."""
    def __init__(self, n=2600):
        r = np.random.default_rng(77); self.t0 = 1.6 + 11.5 * r.random(n) ** .8; a = r.random(n) * 2 * math.pi; self.a = a; self.p = np.stack([r.uniform(-7, 7, n), (38 + r.uniform(-5, 7, n)) * np.cos(a), (38 + r.uniform(-5, 7, n)) * np.sin(a)], 1); self.v = r.normal(0, 1.5, (n, 3)); self.b = np.exp(r.normal(0, .7, n)); self.w = r.uniform(2, 14, n); self.f = r.random(n) * 7; self.iv = r.uniform(.6, 1.5, n)
    def ciz(self, img, s, Z):
        t = s["t"]; k = t > self.t0; dt = (t - self.t0)[k]; R = np.asarray(s["R"]); f = C.birim(s["gelgit"][0]); s0 = np.array([1.1 + C.SPIN * q * (1 - .3 * q / 14) for q in self.t0[k]]); P = self.p[k]; c, si = np.cos(s0), np.sin(s0); P = np.stack([P[:, 0], c * P[:, 1] - si * P[:, 2], si * P[:, 1] + c * P[:, 2]], 1) @ R.T; V = self.v[k] @ R.T; ax = np.asarray(s["ax"]); m = W / 2 * s["mm"] / 18
        def yer(d): q = P + V * d[:, None] + f * (.5 * 3.4 * self.iv[k] * d * d)[:, None] * np.sign((P @ f) + 6)[:, None]; c = (q - np.asarray(s["kam"])) @ ax.T; return W / 2 + c[:, 0] / c[:, 2] * m, H / 2 - c[:, 1] / c[:, 2] * m, c[:, 2]
        x0, y0, z = yer(dt); x1, y1, _ = yer(np.maximum(dt - .5 / C.FPS, 0)); par = np.abs(np.sin(self.w[k] * t + self.f[k])) ** 6 * 2.2 + .12; kt = np.zeros((H, W), np.float32)
        for a, b, a1, b1, d, e, w in zip(x0, y0, x1, y1, z, par, self.b[k]):
            if not (2 < a < W - 3 and 2 < b < H - 3 and d > 2) or Z[int(b), int(a)] < d: continue
            L = max(1., math.hypot(a - a1, b - b1)); r = w * .12 / d * m * .5; g = e * min(1.6, r) ** 2 / L; n = int(min(40, L)) + 1
            for q in range(n): u = q / n; X, Y = a + (a1 - a) * u, b + (b1 - b) * u; i, j = int(X), int(Y); fx, fy = X - i, Y - j; g1 = g; kt[j:j + 2, i:i + 2] += g1 * np.float32([[(1 - fx) * (1 - fy), fx * (1 - fy)], [(1 - fx) * fy, fx * fy]]) if 0 <= j < H - 2 and 0 <= i < W - 2 else 0
        return img + kt[..., None] * np.float32([1.9, 1.55, 1.2]) * 1.4


# ---------------------------------------------------------------- birleştirme
class Kurgu:
    def __init__(self, arka, gemi): self.a, self.g = arka, gemi; self.A, self.G = {}, {}; self.kir = None; self.motor = None

    def yildiz(self, s, a):
        import cek
        if self.motor is None: import motor as M; M.disk_kur(256, 72, 8, 2) if False else None; self.motor = cek
        return self.motor.yildizlar(s, W, H, a)

    def ham(self, ad, f):
        """Doğrusal ışık: bütün katmanlar."""
        t = f / C.FPS; s = C.durum(ad, t)
        if ad not in self.A: self.A = {ad: ara.Arka(self.a, ad)}
        b = buyut(self.A[ad].kare(f), W, H); y = f"{self.a}/{ad}_{f:04d}_y.npz"
        if W == C.W0 and os.path.exists(y):                                # küçük geminin her karede yeniden izlenen çevresi
            q = np.load(y); x0, y0, x1, y1 = q["kutu"]; h_, w_ = y1 - y0, x1 - x0; m = np.minimum(np.minimum(np.arange(w_)[None] + .5, w_ - .5 - np.arange(w_)[None]), np.minimum(np.arange(h_)[:, None] + .5, h_ - .5 - np.arange(h_)[:, None])); m = np.clip(m / 12., 0, 1); m = (m * m * (3 - 2 * m))[..., None].astype(np.float32); b[y0:y1, x0:x1] = b[y0:y1, x0:x1] * (1 - m) + q["a"].astype(np.float32) * m
        b = np.nan_to_num(self.yildiz(s, b), posinf=200.)[..., :3]
        if ad in C.KABIN:
            if ad not in self.G: self.G = {ad: Kabin(self.g, ad)}
            g = self.G[ad].kare(f); y = f"{self.g}/{ad}_{f:04d}_n.npz"
            if os.path.exists(y) and g.shape[1] == 1600:                        # dönen notun çevresi: bu karenin kendi render'ı
                q = np.load(y); x0, y0, x1, y1 = (int(v) for v in q["kutu"]); n = lambda a, b, u: np.minimum(np.where(a > 0, np.arange(b - a) + .5, 99), np.where(b < u, b - a - .5 - np.arange(b - a), 99)); m = np.minimum(n(y0, y1, g.shape[0])[:, None], n(x0, x1, g.shape[1])[None]); m = np.clip(m / 10., 0, 1)[..., None].astype(np.float32); g = g.copy(); g[y0:y1, x0:x1] = g[y0:y1, x0:x1] * (1 - m) + ortu(q["g"]) * m
            g = buyut(g, W, H); b = odak_disi(b, C.bulanik(s) * W / C.W0); b = b * (1 - g[..., 3:4]) + g[..., :3]
        elif ad in C.GEMILI:
            canli_ = ad == "e" and os.path.isdir(self.g + "_e")               # bahçede adım atanlar ayrı çekildi (canli.py)
            if ad not in self.G: self.G = {ad: ara.Gemi(self.g + "_e" * canli_, ad, W, H)}
            g, Z, NO, P1, L1 = self.G[ad].kare(f)
            if canli_: g, Z, NO = canli.yerlestir(self.g + "_e", f, g, Z, NO, P1, L1)
            v = ara.hiz(Z, NO, ad, f, P1, L1, W, H); g = ara.suzdur(g, v); b = b * (1 - np.clip(g[..., 3:4], 0, 1)) + g[..., :3]
            if s["guc"] > .004: b = huzme.ekle(b, s, Z)
            if "kopma" in s: self.kir = self.kir or Kirinti(); b = self.kir.ciz(b, s, Z)
        return b, s

    def kare(self, ad, f, yazili=True):
        b, s = self.ham(ad, f); t = s["t"]; D = C.SURE[ad]; o = np.minimum(b * s["poz"], 60.); o = renk.isima(o, s.get("mercek", .12)); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r2 = ((xx / W - .5) ** 2 + ((yy / H - .5) * H / W) ** 2) * 4; o *= (1 - .17 * r2)[..., None]
        if "sars" in s:                                                   # kamera sarsıntısı (dönüş): bütün katmanlar birlikte
            dx, dy, a = s["sars"]; M = cv2.getRotationMatrix2D((W / 2, H / 2), math.degrees(a), 1.012); M[:, 2] += (dx * W / C.W0, dy * W / C.W0); o = cv2.warpAffine(o, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); o = np.maximum(o, 0)
        c = renk.film(o.astype(np.float32)); d = c.copy()
        for k, m in ((0, 1.0005), (2, .9995)): d[..., k] = cv2.warpAffine(c[..., k], np.float32([[m, 0, W / 2 * (1 - m)], [0, m, H / 2 * (1 - m)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        c = d; k = 1.
        if ad == "a": k = yay((t - .4) / 3.2) * (1 - yay((t - D + .9) / .85))
        if ad == "b": k = yay(t / .9)
        if ad == "l": k = 1 - yay((t - D + .5) / .45)
        if ad == "m": k = yay((t - .2) / 2.2) * (1 - yay((t - D + 1.) / .95))
        if ad == "n": k = yay(t / 1.8) * (1 - yay((t - D + 2.4) / 2.2))
        c = c * k
        if yazili:
            for m, px, x, y, fo, ar, a, e, g1, g2, gu in YAZI.get(ad, ()):
                A = belir(t, a, e, g1, g2)
                if isinstance(x, tuple): x, y = delik(s, x[1], y)
                if A > 0: M = yazi(m, px, x, y, fo, ar + (.05 if fo == INCE else .006) * (t - a) / (e - a)); gol = np.clip(cv2.GaussianBlur(cv2.resize(M, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 4.5 * W / C.W0) * 3.4, 0, 1); c = c * (1 - (.62 if fo != INCE else .3) * A * cv2.resize(gol, (W, H), interpolation=cv2.INTER_LINEAR))[..., None]; c = c * (1 - .95 * A * gu * M[..., None]) + (M * A * gu)[..., None] * np.float32([.97, .95, .91])
        gr = np.random.default_rng(f * 7 + ord(ad) * 100003).normal(0, 1, (H, W)).astype(np.float32); gr = cv2.GaussianBlur(gr, (0, 0), .55); l = c.mean(-1); c = c + (gr * (.0065 + .013 * np.clip(l * (1 - l) * 4, 0, 1)))[..., None]; return np.minimum(np.clip(c, 0, 1) * 255 + np.random.default_rng(f).random((H, W, 1), np.float32), 255).astype(np.uint8)


# (metin, punto, x, y, yazı tipi, harf arası, başlangıç, bitiş, belirme, sönme, güç); süreler çekimin kendi saniyesiyle
def _s(m, a, b, x=.5, y=.905, px=37): return (m, px, x, y, SERIF, .018, a, b, .9, .8, .94)
YAZI = dict(
    a=[_s("Her şey döner.", 3.6, 7.0), _s("Dönen her şeyin ortasında bir karanlık vardır.", 7.5, 11.6), ("DEVRAN", 40, ("delik", .0248), -.1177, INCE, .42, 11.9, 17.3, 1.6, 1.2, 1.)],
    b=[_s("Gemiyi dönsün diye yaptık.", 5.9, 9.0), _s("Döndükçe ayağımız yere bastı.", 9.3, 12.9)],
    d=[_s("Yedi yıl ona doğru düştük.", 1.2, 4.9), _s("O hiç kıpırdamadı.", 5.4, 9.2)],
    e=[_s("İçeride domates ektik,", 1.0, 5.0, x=.135, y=.80), _s("çay demledik.", 1.5, 5.0, x=.135, y=.872), _s("Çocuklarımız oldu.", 5.5, 9.3, x=.135, y=.836)],
    h=[_s("Uzayı görebilseydik, bir nehir görürdük.", 1.6, 6.0), _s("Işık da o nehirde yüzer.", 6.6, 10.4), _s("Ama ufkun ötesinde nehir, ışıktan hızlı akar.", 11.0, 15.8), _s("Bir an için gemi, çemberin kendisi oldu.", 18.3, 23.2)],
    i=[_s("Ayaklarımız, başımızdan daha hızlı düşüyor.", 3.0, 7.6)],
    j=[_s("Annemin boncuğu artık aşağıyı gösteriyor.", 1.3, 5.4), _s("Oysa burada aşağı diye bir şey yoktu.", 6.2, 10.6)],
    k=[_s("Ufukta bir duvar yok.", 7.9, 10.4, x=.235, y=.40), _s("Bir ses yok.", 10.7, 12.9, x=.235, y=.40), _s("Yalnızca geri dönüş yok.", 13.2, 15.9, x=.235, y=.40)],
    l=[_s("Arkama baktım.", 2.6, 5.8), _s("Bütün evren bir yüzük kadar kalmıştı.", 6.6, 11.8)],
    m=[_s("Dışarıdan bakan biri için hiç düşmedik.", 2.8, 7.4, y=.79), _s("Hâlâ oradayız. Ufkun kıyısında, dönüyoruz.", 8.0, 13.6, y=.79)],
    n=[_s("Devran döner.", 4.4, 9.2, x=.5225, y=.665, px=40)])


def main():
    from PIL import Image
    p = argparse.ArgumentParser(); p.add_argument("cekim"); p.add_argument("--arka", required=True); p.add_argument("--gemi", required=True); p.add_argument("--cikti", required=True); p.add_argument("--faz", default="0/1"); p.add_argument("--kareler", default=""); p.add_argument("--adim", type=int, default=1); p.add_argument("--bol", type=int, default=1, help="taslak: boyu böl"); A = p.parse_args(); globals().update(W=C.W0 // A.bol, H=C.H0 // A.bol); os.makedirs(A.cikti, exist_ok=True); K = Kurgu(A.arka, A.gemi); fa, fb = map(int, A.faz.split("/")); cv2.setNumThreads(2)
    for ad in A.cekim.split(","):
        n = int(round(C.SURE[ad] * C.FPS)); L = [int(x) for x in A.kareler.split(",")] if A.kareler else list(range(0, n, A.adim)); m = (len(L) + fb - 1) // fb; L = L[fa * m:(fa + 1) * m]                 # ardışık parçalar: anahtar kareler bellekte kalsın
        for f in L:
            yol = f"{A.cikti}/{ad}_{f:04d}.png"
            if os.path.exists(yol): continue
            t0 = time.time(); Image.fromarray(K.kare(ad, f)).save(yol + ".tmp", format="PNG", compress_level=1); os.replace(yol + ".tmp", yol); print(f"BIRLES {ad} {f}/{n} {time.time() - t0:.2f}", flush=True)


if __name__ == "__main__": main()
