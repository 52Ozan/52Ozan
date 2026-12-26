"""İki saatin kolları: GEMİ ağır ağır yürür, EV gittikçe hızlanır; yelkovan önce titreşir, sonra bir ışık halkasına dönüşür. Kollar kadranın düzlemine kameranın gerçek izdüşümüyle oturtulur, hız arttıkça poz süresi boyunca taradığı açıya yayılır.

python saatler.py st --gecis saat_klasoru --cikti klasor [--faz 0/2] [--kareler 10,20]
"""
import math, os, sys
import numpy as np, cv2
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [YER, os.path.join(YER, "..", "blender")]
import evsahne as E
W, H, FPS = 1920, 804, 24; SURE = dict(st=20.); yay = E.yay; TAU = 2 * math.pi
MM, KAM, HED = 50., np.array([-.10, -2.34, .06]), np.array([.02, 0., -.005]); SAAT = dict(gemi=(-.40, 0.), ev=(.40, 0.)); YC, ZK = .29, -.034      # saat.py ile aynı


def izdus(p, w=W, h=H):
    f = HED - KAM; f = f / np.linalg.norm(f); s = np.cross(f, (0, 0, 1.)); s /= np.linalg.norm(s); u = np.cross(s, f); q = (np.asarray(p, float) - KAM) @ np.array([s, u, f]).T; k = w / 2 * MM / 18; return np.stack([w / 2 + q[..., 0] / q[..., 2] * k, h / 2 - q[..., 1] / q[..., 2] * k], -1)


def tur(t):
    """EV saatinin yelkovanının attığı tur; hız üstel artar."""
    v0, v1, T = .035, 26., 15.5; k = math.log(v1 / v0) / T; q = lambda x: v0 / k * (math.exp(k * x) - 1); return q(t) if t < T else q(T) + v1 * (t - T)


class Saatler:
    N = 900                                                                # kadran dokusu (piksel, 2 YC)
    def __init__(self, g):
        a = np.load(f"{g}/saat.npz")["g"][..., :3].astype(np.float32); self.taban = cv2.resize(np.maximum(np.nan_to_num(a), 0), (W, H), interpolation=cv2.INTER_AREA); n = self.N; y, x = np.mgrid[0:n, 0:n].astype(np.float32); self.x, self.y = (x + .5) / n * 2 - 1, 1 - (y + .5) / n * 2; self.r, self.a = np.hypot(self.x, self.y), np.arctan2(self.x, self.y); self.M = {}
        for ad, (cx, cz) in SAAT.items():
            for der, k in ((0., "kol"), (.010, "golge")): q = np.array([[cx - YC, ZK - .012 + der, cz + YC], [cx + YC, ZK - .012 + der, cz + YC], [cx + YC, ZK - .012 + der, cz - YC], [cx - YC, ZK - .012 + der, cz - YC]]); self.M[ad, k] = cv2.getPerspectiveTransform(np.float32([[0, 0], [n, 0], [n, n], [0, n]]), izdus(q).astype(np.float32))

    def kol(self, a0, a1, boy, en, kuyruk=.16):
        """a0..a1 açıları arasında (radyan) taranan kolun ortalama örtüsü; uca doğru incelen yaprak ve arkada kısa kuyruk. Tarama kapalı biçimde hesaplanır."""
        r = self.r; d = a1 - a0; uc = (en * np.interp(r, [0, .12, boy * .62, boy * .80, boy, boy + .001], [.55, .75, 1.0, .62, .10, 0])).astype(np.float32); ku = (en * np.interp(r, [0, kuyruk, kuyruk + .001], [.8, 1.1, 0])).astype(np.float32)
        if abs(d) < .004: a = (a0 + a1) / 2; return np.clip((np.where(np.cos(self.a - a) > 0, uc, ku) - np.abs(r * np.sin(self.a - a))) * self.N / 2 + .5, 0, 1) * (r < boy)
        r_ = np.maximum(r, 1e-3); o = np.zeros_like(r)
        for w, kay in ((uc, 0.), (ku, math.pi)):
            de = np.arcsin(np.minimum(w / r_, 1.))
            if abs(d) >= TAU * .995: o += np.minimum(2 * de / TAU, 1.); continue
            b = (self.a - (a0 % TAU) - kay)
            for m in range(-2, 4): o += np.maximum(np.minimum(d, b + m * TAU + de) - np.maximum(0., b + m * TAU - de), 0.) / d
        return np.minimum(o, 1.)

    def kare(self, ad, f):
        t = f / FPS; o = self.taban.copy(); poz = .55 / FPS; b0, b1 = tur(t), tur(t + poz); hiz = (b1 - b0) / poz; n = self.N; koyu = np.float32([.012, .012, .013])
        for sa in ("gemi", "ev"):
            if sa == "gemi": g = 4 + 9 / 60 + t / 3600; ak = g / 12 * TAU; ye = (g % 1) * TAU; s0 = t; sn = (math.floor(s0) + min((s0 % 1) / .10, 1.) - 1) / 60 * TAU; K = [(ak, ak, .50, .030), (ye, ye, .80, .021)]; S = (sn, sn, .86, .0065)
            else: q = lambda b: ((4 + 9 / 60 + b) / 12 * TAU, ((9 / 60 + b) % 1e9) * TAU); (a0, y0), (a1, y1) = q(b0), q(b1); K = [(a0, a1, .50, .030), (y0, y1, .80, .021)]; S = (y0 * 7., y0 * 7. + min((y1 - y0) * 7, TAU), .86, .0065)
            ort = np.zeros((n, n), np.float32)
            for a0, a1, boy, en in K: m = self.kol(a0, a1, boy, en); ort = 1 - (1 - ort) * (1 - m)
            sm = self.kol(S[0], S[1], S[2], S[3], .24); gob = np.clip((.045 - self.r) * n / 2 + .5, 0, 1); kap = lambda q, k: cv2.warpPerspective(q, self.M[sa, k], (W, H), flags=cv2.INTER_AREA)
            G = kap(np.maximum(np.maximum(ort, sm), gob), "golge"); G = cv2.GaussianBlur(G, (0, 0), 5.); G = cv2.warpAffine(G, np.float32([[1, 0, 7], [0, 1, 9]]), (W, H)); o *= 1 - .55 * G[..., None]
            m = kap(ort, "kol")[..., None]; pir = np.float32([.030, .028, .026]) if sa == "gemi" else np.float32([.030, .026, .020]); isl = kap((.5 + .5 * np.cos(2 * (self.a - .9))).astype(np.float32) ** 6, "kol")[..., None]; o = o * (1 - m) + m * (pir + isl * np.float32([.10, .075, .045]))
            m = kap(sm, "kol")[..., None]; o = o * (1 - m) + m * np.float32([.55, .045, .020]); m = kap(gob, "kol")[..., None]; o = o * (1 - m) + m * (np.float32([.45, .30, .13]) * (.35 + isl))
            if sa == "ev":                                                 # hız arttıkça kolların taradığı yol ışımaya başlar: disk
                k = float(yay((math.log(max(hiz, 1e-3)) - math.log(3.)) / (math.log(24.) - math.log(3.))))
                if k > 0:
                    r = self.r; hal = np.exp(-((r - .80) / .022) ** 2) * 1.5 + np.exp(-((r - .60) / .15) ** 2) * .55 + np.exp(-((r - .50) / .012) ** 2) * .5 + np.exp(-((r - .86) / .006) ** 2) * .7; w_ = TAU * .55 * t; isn = 1 + .42 * np.cos(self.a - w_) + .16 * np.cos(2 * self.a - 2.6 * w_ + 5 * r) + .10 * np.cos(5 * self.a - 4 * w_ - 9 * r); q = kap((hal * np.maximum(isn, 0) * (r < .97)).astype(np.float32), "kol"); o = o * (1 - .72 * k * kap(np.float32(r < .985), "kol")[..., None]) + k * q[..., None] * np.float32([7.5, 4.6, 2.0]) * k; hl = cv2.GaussianBlur(q, (0, 0), 38); o += k * k * hl[..., None] * np.float32([1.7, .95, .38])
        kr = float(yay((t - 15.2) / 3.4))                                  # sonunda geriye yalnız karanlığın çevresinde dönen ışık kalır
        if kr > 0: r = self.r; o *= 1 - kr * (1 - cv2.GaussianBlur(kap(np.float32((r > .60) & (r < .93)), "kol"), (0, 0), 16.) * .9)[..., None]
        u = float(E.egri(t, (0, 0), (SURE["st"], 1))); z = math.exp(math.log(2.05) * u ** 1.25); c = izdus((SAAT["ev"][0], ZK, 0.)); hx, hy = W / 2 + (c[0] - W / 2) * (1 - float(yay(u)) ) * 0 , 0
        s = float(yay(u)); cx, cy = W * .5 * (1 - s) + c[0] * s, H * .5 * (1 - s) + c[1] * s; M = np.float32([[z, 0, W * .5 - z * cx], [0, z, H * .5 - z * cy]]); lx = min(0., M[0, 2]); lx = max(lx, W - z * W); ly = min(0., M[1, 2]); ly = max(ly, H - z * H); M[0, 2], M[1, 2] = lx, ly; o = cv2.warpAffine(o, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        return E.bitir(np.minimum(np.maximum(o, 0) * 1.0, 60), f, 80, .16)


if __name__ == "__main__": E.calistir(Saatler, SURE)
