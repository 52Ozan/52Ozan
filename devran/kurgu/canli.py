"""Bahçede gerçekten adım atan kişiler (yuru.py) için kurgu tarafı.

1) temizle: anahtar karelerdeki donuk halleri ve gölgeleri silinir; altları, kişinin başka yerde olduğu anahtarlardan gerçek görüntüyle dolar.
2) yerlestir: ayrı çekilen kişi, derinliği ve gölgesiyle istenen kareye konur.

python canli.py GEMI_KLASORU TEMIZ_KLASOR
"""
import math, os, sys
import numpy as np, cv2
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), q) for q in ("../motor", "../blender")]
import ara, yol, cekimler as C

PARCA = {4: ("sepetli", .34, [(.12 * a, 0, h) for a, h in ((0, .1), (0, .4), (0, .7), (0, 1.0), (0, 1.3), (0, 1.6))] + [(.45, 0, 1.05), (.55, 0, 1.15), (.3, 0, 1.0), (-.2, 0, .1), (.25, 0, .1)]),
         8: ("kiz", .30, [(0, 0, h) for h in (.1, .4, .7, 1.0, 1.25)] + [(.1, y, 1.05) for y in (-.6, -.35, .35, .6)] + [(-.25, 0, .35)]),
         10: ("ucak", .30, [(0, 0, h) for h in (.1, .35, .6, .85, 1.05)] + [(.05, y, .85) for y in (-.6, -.35, .35, .6)] + [(-.25, 0, .15)])}
GOLGE = np.array([.46, .40]) / .79


def duz(P, L, x, y, Z):
    """Piksel ve derinlikten bahçenin düz çerçevesi: x (boy), y (en), z (yükseklik)."""
    q = np.linalg.inv(np.concatenate([P, [[0, 0, 0, 1]]])) @ np.stack([x * Z, y * Z, Z, np.ones_like(Z)]); q = np.linalg.inv(L[1]) @ q; a = np.arctan2(q[2], q[1]); a = (a - yol.ANA + math.pi) % (2 * math.pi) - math.pi; return a * yol.RT, -q[0], yol.RT - np.hypot(q[1], q[2])


def maske(z, no, yer, P, L, t):
    """Anahtardaki donuk kişilerin ve yerdeki gölgelerinin pikselleri."""
    h, w = z.shape; m = cv2.dilate(np.isin(no, list(PARCA)).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0; yy, xx = np.nonzero((z < 5e4) & (no == 1)); X, Y, U = duz(P, L, (xx + yer[0]).astype(float), (yy + yer[1]).astype(float), z[yy, xx].astype(float)); k = (np.abs(X) < 13) & (np.abs(Y) < 4.7) & (U < .55) & (U > -.1); yy, xx, X, Y, U = yy[k], xx[k], X[k], Y[k], U[k]; v = np.zeros(len(X), bool)
    for ad, r, N in PARCA.values():
        x, y, yz, yon = yol.YOL[ad](t); c, s = math.cos(yon), math.sin(yon)
        for a, b, q in N: q += yz - U; v |= np.hypot(X - (x + c * a - s * b + GOLGE[0] * q), Y - (y + s * a + c * b + GOLGE[1] * q)) < r
    m[yy[v], xx[v]] = True; return m


def z_kodla(z): return np.where(z > 5e4, 65535, np.clip(np.log(np.maximum(z, .02) / .02) / math.log(2.5e6) * 65000, 0, 65000)).astype(np.uint16)       # sahne.py ile aynı


class Temiz(ara.Gemi):
    """Bütün anahtarları bellekte, kişiler silinmiş olarak tutar."""
    def __init__(self, kls, ad="e"):
        super().__init__(kls, ad); self.M, self.HAM = {}, {}
        for k in list(self.K):
            self.bel = {}; g, z, no, yer, P, L = super().anahtar(k); m = maske(z, no, yer, P, L, k / C.FPS); g = g.copy(); z = z.copy(); g[m] = (0, 0, 0, 1); z[m] = 1e10; self.HAM[k] = (np.minimum(g, 6e4).astype(np.float16), z.astype(np.float32), no.astype(np.uint8), yer, P, L); self.M[k] = m; print("maske", k, int(m.sum()), flush=True)

    def anahtar(self, k): q = self.HAM[k]; return (q[0].astype(np.float32), *q[1:])

    def doldur(self, k):
        g, z, no, yer, P, L = self.anahtar(k); m = self.M[k].copy(); g, z, no = g.copy(), z.copy(), no.copy(); h, w = z.shape; s = C.durum(self.ad, k / C.FPS)
        for q in sorted((q for q in self.K if q != k), key=lambda q: abs(q - k)):
            if m.sum() < 5: break
            t = self.tasi(q, s, P, L); d = np.s_[yer[1]:yer[1] + h, yer[0]:yer[0] + w]; Z, r, N = t[0][d], t[1][d], t[2][d]; y = m & (Z < 1e8) & (r[..., 3] > .97) & (N > 0); g[y], z[y], no[y] = r[y], Z[y], N[y]; m &= ~y
        if m.any(): g, z = ara.yama(g, np.where(z > 5e4, 1e9, z).astype(np.float32), m); z = np.where(z > 5e4, 1e10, z)
        e = cv2.GaussianBlur((cv2.dilate(self.M[k].astype(np.uint8), np.ones((3, 3), np.uint8)) - cv2.erode(self.M[k].astype(np.uint8), np.ones((3, 3), np.uint8))).astype(np.float32), (3, 3), .8)[..., None]; ic = z < 5e4; g = np.where(ic[..., None], g * (1 - e) + cv2.GaussianBlur(g, (3, 3), .9) * e, g); return g.astype(np.float32), z, no, int(m.sum())


def yerlestir(kls, f, o, Z, NO, P, L, cekim="e"):
    """f karesindeki kişileri bahçeye koyar."""
    d = f"{kls}/{cekim}_{f:04d}_y.npz"
    if not os.path.exists(d): return o, Z, NO
    Q = np.load(d); o, Z, NO = o.copy(), Z.copy(), NO.copy(); H, W = Z.shape
    for no, (ad, _, _) in PARCA.items():                                       # önce gölgeler: yalnız zemine yakın yüzeylere düşer
        if "s_" + ad not in Q: continue
        s = Q["s_" + ad].astype(np.float32); _, e, b, _ = cv2.connectedComponentsWithStats((s.min(-1) < .985).astype(np.uint8)); s[(b[:, 4] < 90)[e]] = 1; x, y = (int(v) for v in Q["t_" + ad]); h, w = s.shape[:2]; h, w = min(h, H - y), min(w, W - x); s = s[:h, :w]; dl = np.s_[y:y + h, x:x + w]; yy, xx = np.mgrid[y:y + h, x:x + w]; z = Z[dl].astype(float); _, _, U = duz(P, L, xx.ravel().astype(float), yy.ravel().astype(float), np.minimum(z, 1e5).ravel()); y_ = np.clip((.75 - U.reshape(h, w)) / .4, 0, 1).astype(np.float32)[..., None] * (z < 5e4)[..., None]; r = o[dl][..., :3]; l = r @ np.float32([.3, .59, .11]); g = cv2.GaussianBlur(np.where(r[..., 1] > 1.2 * r[..., 0], np.clip(l / .05 - 1, 0, 1), np.clip((l - .14) / .16, 0, 1)).astype(np.float32), (5, 5), 1.); o[dl][..., :3] *= 1 - (1 - s) * y_ * g[..., None]      # g: güneş alan zemin (gölgedeki yere ikinci gölge düşmez)
    for no, (ad, _, _) in PARCA.items():
        if "g_" + ad not in Q: continue
        g, z = Q["g_" + ad].astype(np.float32), Q["z_" + ad]; x, y = (int(v) for v in Q["y_" + ad]); z, _ = ara.doldur(g, np.where(z > 5e4, 1e10, z).astype(np.float32), np.zeros(z.shape, np.uint8)); h, w = z.shape; h, w = min(h, H - y), min(w, W - x); g, z = g[:h, :w], z[:h, :w]; dl = np.s_[y:y + h, x:x + w]; on = cv2.GaussianBlur((z < Z[dl] + .25).astype(np.float32), (3, 3), .6); g = g * on[..., None]; a = g[..., 3:]; o[dl] = g + o[dl] * (1 - a); k = a[..., 0] > .5; Z[dl] = np.where(k, z, Z[dl]); NO[dl] = np.where(k, no, NO[dl])
    return o, Z, NO


if __name__ == "__main__":
    a, b = sys.argv[1:3]; os.makedirs(b, exist_ok=True); G = Temiz(a)
    for k in G.K:
        g, z, no, n = G.doldur(k); d = f"{b}/e_{k:04d}_g.npz"; np.savez(d[:-4] + "_.npz", g=np.minimum(g, 6e4).astype(np.float16), z=z_kodla(z), i=no.astype(np.uint8), yer=np.array(G.HAM[k][3]), boy=1920); os.replace(d[:-4] + "_.npz", d); print("temiz", k, "kalan", n, flush=True)
