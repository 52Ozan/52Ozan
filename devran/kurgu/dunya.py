"""Yörüngeden Dünya: gece yüzü, şehir ışıkları, hava ışıması ve gün doğumu. Işın-küre kesişimi + tek saçılmalı atmosfer (Rayleigh, Mie, ozon).

python dunya.py dn --gecis doku_klasoru --cikti klasor [--faz 0/4] [--kareler 10,20]
Dokular (NASA Blue Marble ve Black Marble, kamu malı; three-globe paketindeki küçültülmüş kopyalar): earth-blue-marble.jpg, earth-night.jpg. Şehir ışıkları dokudan nokta nokta yeniden kurulur, o yüzden yakından da keskindir.
"""
import math, os, sys
import numpy as np, cv2
from numba import njit
YER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, YER)
import evsahne as E
W, H, FPS = 1920, 804, 24; SURE = dict(dn=22.); R0, HA = 6371., 100.; yay = E.yay
BR = np.array([5.8, 13.5, 33.1]) * 1e-3; BM = 3.6e-3; BO = np.array([.65, 1.88, .085]) * 1e-3


def yer(la, lo): la, lo = np.radians(la), np.radians(lo); return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)


@njit(cache=True)
def _yogunluk(h): return math.exp(-h / 8.), math.exp(-h / 1.25), max(0., 1 - abs(h - 25.) / 14.)


@njit(cache=True)
def tablo(nh=128, nm=768):
    """Yükseklik ve güneşin başucu açısına göre güneşe giden yoldaki madde (R, M, O); yere çarpan yollar yumuşak biçimde kapanır."""
    T = np.zeros((nh, nm, 4), np.float32)
    for i in range(nh):
        h = (i / (nh - 1)) ** 2 * HA; r = R0 + h; uf = -math.sqrt(max(0., 1 - (R0 / r) ** 2))
        for j in range(nm):
            m = -.45 + 1.45 * (j / (nm - 1)); b = r * m; L = -b + math.sqrt(b * b - r * r + (R0 + HA) ** 2); n = 60; a0 = a1 = a2 = 0.
            for k in range(n):
                s = L * (k + .5) / n; q = max(0., math.sqrt(r * r + s * s + 2 * s * b) - R0); d = _yogunluk(q); a0 += d[0]; a1 += d[1]; a2 += d[2]
            T[i, j, 0] = a0 * L / n; T[i, j, 1] = a1 * L / n; T[i, j, 2] = a2 * L / n; x = (m - uf) / .0062 + .5; T[i, j, 3] = min(1., max(0., x))
    return T


@njit(cache=True)
def gunes_yolu(T, h, m):
    nh, nm = T.shape[0], T.shape[1]; x = math.sqrt(min(max(h, 0.), HA) / HA) * (nh - 1); y = (m + .45) / 1.45 * (nm - 1)
    if y <= 0: return 0., 0., 0., 0.
    i, j = min(int(x), nh - 2), min(int(y), nm - 2); u, v = x - i, min(y - j, 1.); a = (1 - u) * (1 - v); b = (1 - u) * v; c = u * (1 - v); d = u * v
    return a * T[i, j, 0] + b * T[i, j + 1, 0] + c * T[i + 1, j, 0] + d * T[i + 1, j + 1, 0], a * T[i, j, 1] + b * T[i, j + 1, 1] + c * T[i + 1, j, 1] + d * T[i + 1, j + 1, 1], a * T[i, j, 2] + b * T[i, j + 1, 2] + c * T[i + 1, j, 2] + d * T[i + 1, j + 1, 2], a * T[i, j, 3] + b * T[i, j + 1, 3] + c * T[i + 1, j, 3] + d * T[i + 1, j + 1, 3]


@njit(cache=True, fastmath=True)
def ciz(O, P, A, tx, ty, S, T, gun, dok, bulut, BR, BO, n=24):
    """O: çıktı (H, W, 3), P: kamera (km), A: eksenler (sağ, yukarı, ileri), S: güneş yönü."""
    H, W = O.shape[0], O.shape[1]; r2 = P[0] ** 2 + P[1] ** 2 + P[2] ** 2; RA = R0 + HA; th, tw = dok.shape[0], dok.shape[1]; bh, bw = bulut.shape
    for i in range(H):
        for j in range(W):
            X = ((j + .5) / W * 2 - 1) * tx; Y = (1 - (i + .5) / H * 2) * ty; d0 = A[2, 0] + X * A[0, 0] + Y * A[1, 0]; d1 = A[2, 1] + X * A[0, 1] + Y * A[1, 1]; d2 = A[2, 2] + X * A[0, 2] + Y * A[1, 2]; q = 1 / math.sqrt(d0 * d0 + d1 * d1 + d2 * d2); d0 *= q; d1 *= q; d2 *= q
            b = P[0] * d0 + P[1] * d1 + P[2] * d2; e = b * b - r2; da = e + RA * RA; c0 = c1 = c2 = 0.; k0 = k1 = k2 = 1.; mu = d0 * S[0] + d1 * S[1] + d2 * S[2]; dy = e + R0 * R0; yerde = dy > 0 and b < 0
            if da > 0 and b < 0:
                g = math.sqrt(da); s0 = max(-b - g, 0.); s1 = -b + g; st = -b
                if yerde: s1 = -b - math.sqrt(dy)
                pr = .0596831 * (1 + mu * mu); gm = .78; pm = .1193662 * (1 - gm * gm) * (1 + mu * mu) / ((2 + gm * gm) * max(1 + gm * gm - 2 * gm * mu, 1e-4) ** 1.5); tr = tm = to = 0.; a0 = a1 = a2 = 0.
                for k in range(n):
                    u0, u1 = k / n, (k + 1.) / n; u = (k + .5) / n
                    if yerde: L = s1 - s0; sa = s1 - L * (1 - u) ** 2; ds = L * ((1 - u0) ** 2 - (1 - u1) ** 2)
                    else: v = 2 * u - 1; L = (s1 - s0) * .5; sa = st + L * v * abs(v); v0, v1 = 2 * u0 - 1, 2 * u1 - 1; ds = L * (v1 * abs(v1) - v0 * abs(v0))
                    x, y, z = P[0] + d0 * sa, P[1] + d1 * sa, P[2] + d2 * sa; r = math.sqrt(x * x + y * y + z * z); h = max(r - R0, 0.); f0, f1, f2 = _yogunluk(h); tr += f0 * ds * .5; tm += f1 * ds * .5; to += f2 * ds * .5; ms = (x * S[0] + y * S[1] + z * S[2]) / r; g0, g1, g2, gg = gunes_yolu(T, h, ms)
                    if gg > 0:
                        w0 = math.exp(-(BR[0] * (tr + g0) + BO[0] * (to + g2) + BM * 1.1 * (tm + g1))); w1 = math.exp(-(BR[1] * (tr + g0) + BO[1] * (to + g2) + BM * 1.1 * (tm + g1))); w2 = math.exp(-(BR[2] * (tr + g0) + BO[2] * (to + g2) + BM * 1.1 * (tm + g1))); c0 += gg * w0 * (BR[0] * f0 * pr + BM * f1 * pm) * ds; c1 += gg * w1 * (BR[1] * f0 * pr + BM * f1 * pm) * ds; c2 += gg * w2 * (BR[2] * f0 * pr + BM * f1 * pm) * ds
                    tr += f0 * ds * .5; tm += f1 * ds * .5; to += f2 * ds * .5
                k0 = math.exp(-(BR[0] * tr + BO[0] * to + BM * 1.1 * tm)); k1 = math.exp(-(BR[1] * tr + BO[1] * to + BM * 1.1 * tm)); k2 = math.exp(-(BR[2] * tr + BO[2] * to + BM * 1.1 * tm)); c0 *= gun; c1 *= gun; c2 *= gun
            for hg, dg, q0, q1, q2 in ((94., 5., .010, .021, .0095), (210., 60., .0032, .0009, .0008)):       # hava ışıması: ince yeşil kabuk, üstünde soluk kızıl
                e1 = e + (R0 + hg + dg) ** 2
                if e1 > 0 and b < 0: e0 = max(e + (R0 + hg) ** 2, 0.); l = (math.sqrt(e1) - math.sqrt(e0)) * (1. if yerde else 2.) / (2 * math.sqrt(2 * R0 * dg)); c0 += q0 * l; c1 += q1 * l; c2 += q2 * l
            if yerde:
                x, y, z = (P[0] + d0 * s1) / R0, (P[1] + d1 * s1) / R0, (P[2] + d2 * s1) / R0; la = math.asin(max(-1., min(1., z))); lo = math.atan2(y, x); u = (lo / math.pi * .5 + .5) * tw - .5; v = (.5 - la / math.pi) * th - .5; ui, vi = int(math.floor(u)), int(math.floor(v)); fu, fv = u - ui, v - vi; vi = min(max(vi, 0), th - 2); u0, u1 = ui % tw, (ui + 1) % tw
                bu = (lo / math.pi * .5 + .5) * 6 * bw; bv = (.5 - la / math.pi) * 3 * bh; bi, bj = int(bu), int(bv); gu, gv = bu - bi, bv - bj; bl = (bulut[bj % bh, bi % bw] * (1 - gu) + bulut[bj % bh, (bi + 1) % bw] * gu) * (1 - gv) + (bulut[(bj + 1) % bh, bi % bw] * (1 - gu) + bulut[(bj + 1) % bh, (bi + 1) % bw] * gu) * gv; ms = x * S[0] + y * S[1] + z * S[2]; g0, g1, g2, gg = gunes_yolu(T, .5, ms); cz = -(x * d0 + y * d1 + z * d2); ay = .031 * (.30 + .70 * cz)
                for c in range(3):
                    t = (dok[vi, u0, c] * (1 - fu) + dok[vi, u1, c] * fu) * (1 - fv) + (dok[vi + 1, u0, c] * (1 - fu) + dok[vi + 1, u1, c] * fu) * fv; t = t * (1 - .8 * bl) + .80 * bl; i_ = ay * (.50, .72, 1.05)[c] + gun * .32 * max(ms, 0.) * gg * math.exp(-(BR[c] * g0 + BO[c] * g2 + BM * g1)); o_ = t * i_ * (k0, k1, k2)[c]
                    if c == 0: c0 += o_
                    elif c == 1: c1 += o_
                    else: c2 += o_
            else:
                a = math.acos(min(1., max(-1., mu))) * 57.29578; gd = 1 / (1 + math.exp((a - .27) / .012)) * 2600 * gun / 20; c0 += gd * k0; c1 += gd * k1 * .97; c2 += gd * k2 * .90
            O[i, j, 0] = c0; O[i, j, 1] = c1; O[i, j, 2] = c2


@njit(cache=True)
def noktalar(O, N, F, C, P, A, tx, ty, yarim):
    """Birim yönlerdeki noktaları (yarim > 0: yeryüzünde şehir ışığı, 0: yıldız) küçük lekeler olarak basar."""
    H, W = O.shape[0], O.shape[1]; r = math.sqrt(P[0] ** 2 + P[1] ** 2 + P[2] ** 2)
    for k in range(len(N)):
        if yarim > 0:
            x, y, z = N[k, 0] * R0 - P[0], N[k, 1] * R0 - P[1], N[k, 2] * R0 - P[2]; d = math.sqrt(x * x + y * y + z * z); cz = -(x * N[k, 0] + y * N[k, 1] + z * N[k, 2]) / d
            if cz < .012: continue
            f = F[k] * (yarim / d) ** 1.5 * math.exp(-.16 / cz) * min(1., cz * 5)
        else: x, y, z = N[k, 0], N[k, 1], N[k, 2]; f = F[k]
        c = x * A[2, 0] + y * A[2, 1] + z * A[2, 2]
        if c <= 0: continue
        u = (x * A[0, 0] + y * A[0, 1] + z * A[0, 2]) / c / tx; v = (x * A[1, 0] + y * A[1, 1] + z * A[1, 2]) / c / ty; X = (u + 1) * .5 * W - .5; Y = (1 - v) * .5 * H - .5; i, j = int(math.floor(Y + .5)), int(math.floor(X + .5))
        if not (1 <= i < H - 1 and 1 <= j < W - 1): continue
        for a in range(-1, 2):
            for b in range(-1, 2): g = f * math.exp(-((i + a - Y) ** 2 + (j + b - X) ** 2) / .72); O[i + a, j + b, 0] += g * C[k, 0]; O[i + a, j + b, 1] += g * C[k, 1]; O[i + a, j + b, 2] += g * C[k, 2]


class Dunya:
    def __init__(self, kls):
        n = cv2.imread(f"{kls}/earth-night.jpg")[..., ::-1].astype(np.float32); b = cv2.imread(f"{kls}/earth-blue-marble.jpg")[..., ::-1].astype(np.float32) / 255; self.dok = (b ** 2.2).astype(np.float32); th, tw = n.shape[:2]; r = np.random.default_rng(3); L = np.maximum(n[..., 0] - .42 * n[..., 2] - 9, 0) / 90; y0, y1, x0, x1 = int((90 - 66) / 180 * th), int((90 - 8) / 180 * th), int((180 - 12) / 360 * tw), int((180 + 92) / 360 * tw); q = L[y0:y1, x0:x1]
        say = r.poisson(np.minimum(q * 26 + (q > .02) * .5, 60)); yy, xx = np.nonzero(say); k = np.repeat(np.arange(len(yy)), say[yy, xx]); g = q[yy, xx][k]; s = .55 / (1 + 1.4 * g); Y, X = yy[k] + .5 + np.clip(r.normal(0, s), -1.2, 1.2), xx[k] + .5 + np.clip(r.normal(0, s), -1.2, 1.2); la, lo = 90 - (Y + y0) / th * 180, (X + x0) / tw * 360 - 180; self.sN = yer(la, lo); m = len(la); self.sF = (.10 * (1 - r.random(m)) ** -.62 * (.5 + g)).clip(0, 3.2) * .55; T = r.random(m)[:, None]; self.sC = np.where(T < .72, [[1.35, .80, .33]], np.where(T < .9, [[1.2, 1., .72]], [[.85, 1., 1.15]])); print("şehir ışığı", m, flush=True)
        n2 = 16000; z = r.normal(0, 1, (n2, 3)); self.yN = z / np.linalg.norm(z, axis=1, keepdims=True); self.yF = np.minimum(.020 * (1 - r.random(n2)) ** -.8, 2.4); T = r.normal(0, 1, n2); self.yC = np.stack([1 + .3 * np.clip(-T, -1, 1.6), np.ones(n2), 1 + .35 * np.clip(T, -1, 1.5)], 1)
        a = np.zeros((1024, 1024), np.float32)                              # bulut: katlanan gürültü
        for o in range(1, 9): k = 2 ** (o + 1); g = r.normal(0, 1, (k, k)).astype(np.float32); a += cv2.resize(np.pad(g, 2, mode="wrap"), (1024 + 4 * 1024 // k,) * 2, interpolation=cv2.INTER_CUBIC)[2 * 1024 // k:2 * 1024 // k + 1024, 2 * 1024 // k:2 * 1024 // k + 1024] * .62 ** o
        a = (a - a.mean()) / a.std(); self.bulut = (np.clip((a - .55) / 1.5, 0, 1) ** 1.2 * .85).astype(np.float32); self.T = tablo()

    def kam(self, t):
        u = float(E.egri(t, (0, 0), (22, 1))); la, lo, alt = 31.8 + 2.2 * u, 24.6 + 3.4 * u, 760 + 760 * u; P = yer(la, lo) * (R0 + alt); y = P / np.linalg.norm(P); dog = np.cross((0, 0, 1.), y); dog /= np.linalg.norm(dog); kuz = np.cross(y, dog); dip = math.degrees(math.acos(R0 / (R0 + alt))); az = math.radians(41 + 5 * u); f = kuz * math.cos(az) + dog * math.sin(az); mm = 27.; ust = float(E.egri(t, (0, 12.2), (9, 9.4), (22, 4.6))); e = math.radians(-dip - ust); F = f * math.cos(e) + y * math.sin(e); S_ = np.cross(F, y); S_ /= np.linalg.norm(S_); U = np.cross(S_, F); ro = math.radians(-3.5 + 2.5 * u); A = np.array([S_ * math.cos(ro) + U * math.sin(ro), U * math.cos(ro) - S_ * math.sin(ro), F])
        gd = float(E.egri(t, (0, -11.5), (9, -6.2), (14.4, -.85), (17.5, .28), (22, .95))); sa = math.radians(41 + 5 * u + 15.5); g = kuz * math.cos(sa) + dog * math.sin(sa); se = math.radians(-dip + gd); return P, A, mm, g * math.cos(se) + y * math.sin(se), y, f

    def kare(self, ad, f):
        t = f / FPS; P, A, mm, S, y, il = self.kam(t); tx = 18 / mm; ty = tx * H / W; O = np.zeros((H, W, 3), np.float32); ciz(O, P, A, tx, ty, S, self.T, 20., self.dok, self.bulut, BR, BO); s = np.zeros_like(O); noktalar(s, self.yN, self.yF * .8, self.yC, P, A, tx, ty, 0.); d = O.max(-1); X, Y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2); D = A[2] + X[..., None] * tx * A[0] + Y[..., None] * ty * A[1]; D /= np.linalg.norm(D, axis=-1, keepdims=True); b = D @ P; ust = np.sqrt(np.maximum(P @ P - b * b, 0)) - R0; O += s * np.clip((ust - 12) / 60, 0, 1)[..., None] * np.float32(1.) * np.exp(-d * 9)[..., None]
        s = np.zeros_like(O); noktalar(s, self.sN, self.sF * 1.35, self.sC, P, A, tx, ty, 1500.); hl = cv2.GaussianBlur(s, (0, 0), 2.6) * .8 + cv2.resize(cv2.GaussianBlur(cv2.resize(s, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 3.2), (W, H), interpolation=cv2.INTER_LINEAR) * .55; O += s + hl
        # giden gemi: ışık noktası ve arkasında sönen izi
        q = lambda k: (yer(37.4 + .22 * k, 33.0 + .55 * k) * (R0 + 210 + 26 * k + 1.9 * k * k)); T = np.arange(max(0., t - 5.), t + 1e-6, .05); Q = np.array([q(k) for k in T]) - P; z = Q @ A[2]; x_, y_ = ((Q @ A[0]) / z / tx + 1) / 2 * W, (1 - (Q @ A[1]) / z / ty) / 2 * H; L = np.zeros((H, W), np.float32); k = float(yay(t / 1.5))
        for i in range(len(T) - 1):
            if 0 < x_[i] < W - 1 and 0 < y_[i] < H - 1: cv2.line(L, (int(x_[i] * 16), int(y_[i] * 16)), (int(x_[i + 1] * 16), int(y_[i + 1] * 16)), .34 * math.exp(-(t - T[i]) / 1.0), 1, cv2.LINE_AA, 4)
        L = cv2.GaussianBlur(L, (0, 0), .8); g = np.zeros((H, W), np.float32)
        if 2 < x_[-1] < W - 3 and 2 < y_[-1] < H - 3: cv2.circle(g, (int(x_[-1] * 16), int(y_[-1] * 16)), 24, 1., -1, cv2.LINE_AA, 4); g = cv2.GaussianBlur(g, (0, 0), 1.0)
        O += k * (L[..., None] * np.float32([.75, .85, 1.1]) + g[..., None] * np.float32([15., 16., 19.])); 
        sx, sy, sz = S @ A[0], S @ A[1], S @ A[2]; gx, gy = (sx / sz / tx + 1) / 2 * W, (1 - sy / sz / ty) / 2 * H       # güneş doğunca merceğin parlaması
        if 0 < gx < W and 0 < gy < H:
            v = float(np.clip(O[max(0, int(gy) - 9):int(gy) + 10, max(0, int(gx) - 9):int(gx) + 10].max(-1).mean() / 26, 0, 1)) ** .8; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); dx, dy = xx - gx, yy - gy; r = np.hypot(dx, dy) + 1; a = np.arctan2(dy, dx); isn = np.abs(np.cos(a * 3 + .4)) ** 60 + .5 * np.abs(np.cos(a * 7 + 1.1)) ** 90
            O += v * ((.55 * np.exp(-r / 26) + .11 * np.exp(-r / 110) + .013 * np.exp(-r / 420) + .5 * isn * np.exp(-r / 60))[..., None] * np.float32([1., .86, .66]) + (.10 * np.exp(-np.abs(dx) / 420 - np.abs(dy) / 2.2))[..., None] * np.float32([.75, .85, 1.1]))
        return E.bitir(np.minimum(O * 3.0, 90) * float(yay((t + .1) / .9)), f, 78, .15)


if __name__ == "__main__": E.calistir(Dunya, SURE)
