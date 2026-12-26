"""Gelgit sahnesinde halkadan kopan zırh levhaları: her birinin yeri ve dönüşü zamanın kapalı bir işlevidir."""
import math
import numpy as np
import cekimler as C
R_H = 38.0                             # gemi.R (gemi.py Blender ister, bu dosyayı kurgu da kullanır)
N = 210
_r = np.random.default_rng(77)
A0 = _r.uniform(0, 2 * math.pi, N); YUZ = _r.choice(3, N, p=[.45, .3, .25]); T0 = np.sort(2.2 + 11.3 * _r.random(N) ** .75); _b = 1.5 + 4.2 * _r.random(N) ** 2.2; BOY = np.stack([_b, _b * _r.uniform(.45, .85, N), .10 + .022 * _b], 1)                    # çoğu küçük, birkaçı kapı kadar büyük
EK = _r.normal(0, 1, (N, 3)); EK /= np.linalg.norm(EK, axis=1, keepdims=True); HIZ = _r.uniform(.4, 2.6, N); SAC = _r.normal(0, 1, (N, 3)) * [1.1, 1.1, 1.1]; X0 = _r.uniform(-1, 1, N)
MALZ = [("beyaz", "koyu", "gri", "beyaz")[k] for k in _r.integers(0, 4, N)]


def yer(i, a):
    """Halkanın kendi eksenlerinde, a açısındaki i. levhanın yeri ve dış normali."""
    c, s = math.cos(a), math.sin(a)
    if YUZ[i] == 0: r, x, n = R_H + 6.35, X0[i] * 4.4, np.array([0, c, s])
    else: q = 1 if YUZ[i] == 1 else -1; r, x = R_H + 4.95 + X0[i] * .7, q * (6.35 - X0[i] * .72); n = C.birim([q * .69, .72 * c, .72 * s])
    return np.array([x, r * c, r * s]), n


def levhalar(s, D):
    """Döner: [(3x3, konum)] dünya eksenlerinde (metre). Kopmadan önce levha gövdenin içinde saklı durur."""
    t = s["kopma"]; R = np.asarray(s["R"]); f, _ = s["gelgit"]; w = C.SPIN * .85; L = []
    for i in range(N):
        tk = min(t, T0[i]); a = A0[i] + s["don"] - w * (t - tk) - 0.; p, n = yer(i, a); y = np.array([0, -math.sin(a), math.cos(a)]); B = np.stack([y, np.cross(n, y), n], 1); u = max(0., t - T0[i])
        if u <= 0: L.append((D @ R @ B * 1e-3, D @ R @ (p - n * .8))); continue
        v = w * np.cross((1, 0, 0), p) * .55 + n * 1.3 + SAC[i]; q = R @ (p + v * u) + f * (.55 * u * u * (1 + .5 * HIZ[i] / 2.6)); L.append((R @ C.don(EK[i], HIZ[i] * u) @ B, D @ q))
    return L


def kur(MT, kol):
    from orgu import Orgu
    O = []
    for i in range(N):
        o = Orgu(900 + i); b = BOY[i]; o.kutu((0, 0, 0), b, MALZ[i], None, .03); o.kutu((0, 0, -b[2] * .5), (b[0] * .96, b[1] * .96, .03), "alt", None, .005)
        if i % 3 == 0: o.kutu((b[0] * .5, 0, 0), (.05, b[1] * .8, b[2] * .7), "kor", None, .01)
        for _ in range(3): o.kutu((o.r.uniform(-.4, .4) * b[0], o.r.uniform(-.4, .4) * b[1], -b[2] * .5 - .06), (.22, .16, .14), "titan", None, .02)
        x = o.nesne(f"Levha {i}", MT, kol); x.pass_index = 3 + i; O.append(x)
    return O
