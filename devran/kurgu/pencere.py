"""Gözlem penceresi sahnesi: gozlem.py'nin üç resmi (oda, anne, kız) + camın ardında ağır ağır dönen kara delik.

python pencere.py yp,yd --gecis oda_klasoru:arka_kareler:cekim:kare_plakalar --cikti klasor [--faz 0/2] [--kareler 10,20]
yp: anne ve kız. yd: kız tek başına; pencere gemiyle döndüğü için delik camın ardında döner (kare_plaka.py'nin plakaları).
"""
import math, os, sys
import numpy as np, cv2
YER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, YER)
import evsahne as E, renk
W, H, FPS = 1920, 804, 24; SURE = dict(yp=12., yd=11.5); ADIM, KADEME = 9, 8; yay = E.yay
def _yum(L): return [(a + (c - a) * k / 12, b + (d - b) * float(yay(k / 12))) for (a, b), (c, d) in zip(L, L[1:]) for k in range(12)] + [L[-1]]      # duruş anahtarları arası yumuşak
OYUN = dict(yp=dict(kiz=_yum([(0, 0), (.8, 0), (2.1, 1), (4.2, .9), (6.4, 1), (8.0, .06), (12, 0)]), anne=_yum([(0, 0), (2.7, 0), (4.5, 1), (7.3, .92), (9.3, .10), (12, .04)])), yd=dict(kiz=_yum([(0, 0), (4.0, 0), (5.8, .62), (7.6, .55), (9.4, .05), (11.5, 0)])))      # kız sorar, anne ona döner; sonra ikisi yine deliğe bakar
_X = np.geomspace(1e-5, 40, 8192); _Y = np.maximum.accumulate(renk.film(np.repeat(_X[None, :, None], 3, 2).astype(np.float32))[0, :, 1].astype(np.float64))      # film eğrisinin tersi: ekran değerinden ışığa


class Pencere:
    def __init__(self, g):
        oda, self.kls, self.ad, self.pl = (g + ":").split(":")[:4]; self.P, self.F = {}, {}; al = lambda n: (lambda a: np.dstack([np.maximum(np.nan_to_num(a[..., :3].astype(np.float32)), 0), np.clip(a[..., 3].astype(np.float32), 0, 1)]))(np.load(f"{oda}/{n}.npz")["g"]); self.K = {n: al(n) for n in ("oda", "anne", "kiz")}; self.oda, self.D, self.A = oda, {}, {}; self.n = max(int(x[len(self.ad) + 1:-4]) for x in os.listdir(self.kls) if x.startswith(self.ad + "_") and x.endswith(".png"))

    def bg(self, k):
        i = int(k); u = k - i; a, b = (cv2.imread(f"{self.kls}/{self.ad}_{min(j, self.n):04d}.png")[..., ::-1].astype(np.float32) / 255 for j in (i, i + 1)); c = a * (1 - u) + b * u; return np.interp(c, _Y, _X).astype(np.float32)

    def plaka(self, i):
        if i not in self.P:
            self.P[i] = np.load(f"{self.pl}/z_{i:04d}.npz")["a"].astype(np.float32); [self.P.pop(k) for k in list(self.P) if len(self.P) > 3 and k < i - ADIM]
        return self.P[i]

    def durus(self, ad, p):
        """Kişinin p duruşu (0: camdan bakar, 1: başını ötekine çevirmiş): gozlem.py'nin ara duruşları arasında akışla taşınır."""
        q = min(max(p, 0.), 1.) * KADEME; i = min(int(q), KADEME - 1); u = q - i
        if q < .02 or not os.path.exists(f"{self.oda}/{ad}1.npz"): return self.K[ad]
        for j in (i, i + 1):
            if (ad, j) in self.D: continue
            z = np.load(f"{self.oda}/{ad}{max(j, 1)}.npz"); x, y = (int(v) for v in z["yer"]); g = np.nan_to_num(z["g"].astype(np.float32)); h, w = g.shape[:2]; self.D[ad, j] = np.maximum(g, 0) if j else self.K[ad][y:y + h, x:x + w]; self.D[ad] = (x, y, w, h)
        x, y, w, h = self.D[ad]; a, b = self.D[ad, i], self.D[ad, i + 1]
        if (ad, i) not in self.A: G = [np.clip(np.sqrt(np.minimum(k[..., :3], 4)).mean(-1) * 260 + k[..., 3] * 70, 0, 255).astype(np.uint8) for k in (a, b)]; d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); self.A[ad, i] = [cv2.GaussianBlur(d.calc(*k, None), (0, 0), 1.5) for k in (G, G[::-1])]
        F, B = self.A[ad, i]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); al = lambda k, f, v: cv2.remap(k, xx - v * f[..., 0], yy - v * f[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); o = np.zeros_like(self.K[ad]); o[y:y + h, x:x + w] = al(a, F, u) * (1 - u) + al(b, B, 1 - u) * u; return o

    def donen(self, t):
        """Kare plakalardan t anı: aradaki gaz akışla taşınır, sonra bütün görüntü geminin dönüşüyle çevrilir."""
        k = t * FPS; i = int(k // ADIM) * ADIM; u = (k - i) / ADIM; a = self.plaka(i)
        if u > .01:
            b = self.plaka(i + ADIM); h = a.shape[0]; yy, xx = np.mgrid[0:h, 0:h].astype(np.float32)
            if i not in self.F: g = [cv2.resize(np.clip(np.log1p(np.minimum(q, 8) * 12).mean(-1) * 62, 0, 255).astype(np.uint8), (h // 2, h // 2), interpolation=cv2.INTER_AREA) for q in (a, b)]; d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); self.F = {i: [cv2.resize(cv2.GaussianBlur(d.calc(*q, None), (0, 0), 2.), (h, h), interpolation=cv2.INTER_LINEAR) * 2 for q in (g, g[::-1])]}
            F, G = self.F[i]; a = cv2.remap(a, xx - u * F[..., 0], yy - u * F[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * (1 - u) + cv2.remap(b, xx - (1 - u) * G[..., 0], yy - (1 - u) * G[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * u
        h = a.shape[0]; ol = (W / 2 * 32 / 18) / (h / 2 / .635) * (1.06 + .02 * t / 11.5); M = cv2.getRotationMatrix2D(((h - 1) / 2, (h - 1) / 2), 40 + math.degrees(2 * math.pi / 32) * 1.25 * t, ol); M[:, 2] += (W / 2 - h / 2, H * .45 - h / 2); return cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    def arka(self, t, u):
        o = self.bg(20 + t * 14.8); z = 1.10 + .03 * u; M = cv2.getRotationMatrix2D((W * .5, H * .45), 7. - 13. * u, z); M[:, 2] += (-70 + 20 * u, -34); o = cv2.warpAffine(o, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT); o = np.maximum(o, 0) * .95; return o

    def kare(self, ad, f):
        t = f / FPS; u = t / SURE[ad]; yd = ad == "yd"; o = np.maximum(self.donen(t), 0) if yd else self.arka(t, u); q = cv2.GaussianBlur(cv2.resize(o, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 5); sar = cv2.resize(q, (W, H), interpolation=cv2.INTER_LINEAR)
        yak = 1.30 + .09 * u if yd else 1.; Y = np.array([[yak, 0, W / 2 - yak * W * (.455 if yd else .5)], [0, yak, H / 2 - yak * H * (.555 if yd else .5)], [0, 0, 1.]])       # kıza yaklaşan kadraj
        def koy(o, n, z, dx, dy, aci=0., mx=.5, my=.5):
            g = self.K[n] if n == "oda" else self.durus(n, float(np.interp(t, *zip(*OYUN[ad][n]))) if n in OYUN[ad] else 0.); s = W / g.shape[1] * z; h, w = g.shape[:2]; M = cv2.getRotationMatrix2D((mx * w, my * h), aci, s); M[:, 2] += (mx * W * z + (1 - z) * W * .5 - mx * w + dx, my * H * z + (1 - z) * H * .47 - my * h + dy); M = (Y @ np.vstack([M, [0, 0, 1.]]))[:2]; r = cv2.warpAffine(g, M, (W, H), flags=cv2.INTER_AREA if s * yak < .7 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT if n != "oda" else cv2.BORDER_REPLICATE)
            a = np.clip(r[..., 3:4], 0, 1); ic = cv2.GaussianBlur(a[..., 0], (0, 0), 5.)[..., None]; return o * (1 - a) + np.maximum(r[..., :3], 0) + sar * a * np.clip(1 - ic, 0, 1) * .55      # camdan gelen ışık kenarlardan sarar
        o = koy(o, "oda", 1. + .075 * u, 0, 0); o = o if yd else koy(o, "anne", 1. + .088 * u, .8 * math.sin(t * .8), -.5 * math.sin(t * 1.55), .10 * math.sin(t * .73 + .4), .57, 1.)
        o = koy(o, "kiz", 1. + .088 * u, 2.4 * math.sin(t * .95 + 1), -.6 * math.sin(t * 2.1), .42 * math.sin(t * .95 + 1), .42, 1.); return E.bitir(np.minimum(o, 60), f, 79 + yd, .14)


if __name__ == "__main__": E.calistir(Pencere, SURE)
