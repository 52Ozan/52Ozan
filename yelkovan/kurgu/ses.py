"""Filmin sesi: tamamı sentez (numpy). Saat tıkırtısı geminin saatini, ney insanı, dip uğultusu Zifir'i taşır.

Tıkırtıların aralığı ve perdesi filmdeki yerçekimsel zaman yavaşlamasından hesaplanır.
"""
import os, sys, math
import numpy as np
from scipy import signal as sg
from scipy.io import wavfile
YER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(YER, "..", "blender"))
import cekimler as C
SR = 48000; SON = 10.0; rng = np.random.default_rng(52)
T, t_ = {}, 0.
for ad, _, d in C.CEKIM: T[ad] = t_; t_ += d
FILM = t_; DUR = FILM + SON; n = int(DUR * SR); KURU, ISLAK = np.zeros((n, 2)), np.zeros((n, 2)); A3 = 220.
tt = lambda d: np.arange(int(d * SR)) / SR
def suz(x, tip, f, o=2): return sg.sosfilt(sg.butter(o, f, tip, fs=SR, output="sos"), x, axis=0)
def gur(d, st=False): return rng.normal(size=(int(d * SR), 2) if st else int(d * SR))
def ss(a, b, x): x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def zarf(t, a, b, g, c): return ss(a, a + g, t) * (1 - ss(b - c, b, t))
def ekle(x, t, g=1., pan=0., yanki=.3):
    i = int(round(t * SR))
    if i < 0: x = x[-i:]; i = 0
    m = min(len(x), n - i)
    if m <= 0: return
    if x.ndim == 1: a = (pan + 1) * np.pi / 4; x = np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.2
    KURU[i:i + m] += x[:m] * g; ISLAK[i:i + m] += x[:m] * g * yanki
def _kub(p, m):
    x = np.linspace(1, len(p) - 2.001, m); i = x.astype(int); f = x - i; a, b, c, d = p[i - 1], p[i], p[i + 1], p[np.minimum(i + 2, len(p) - 1)]
    return b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * (b - c) + d - a)))


# ---- çalgılar -----------------------------------------------------------------
def yayli(f, d, parlak=1., seed=0):
    """Yaylı cam: harmonikleri ayrı ayrı soluk alan, hafif akortsuz çiftler."""
    t = tt(d); o = np.zeros((len(t), 2)); r = np.random.default_rng(seed + int(f * 7))
    for k in range(1, 15):
        fk = f * k * math.sqrt(1 + 6e-5 * k * k)
        if fk > 7000: break
        a = k ** (-1.35) * math.exp(-.12 * k / parlak) * (1 + .55 * _kub(r.uniform(-1, 1, int(d * .7) + 6), len(t)))
        for s, dt in ((0, -.6), (1, .6)): o[:, s] += a * np.sin(2 * np.pi * (fk * t + dt * (.5 + .12 * k) * t / 2.2) + r.uniform(0, 6.28) + .12 * np.sin(2 * np.pi * r.uniform(.1, .25) * t + r.uniform(0, 6.28)))
    return o * .22
def ped(f, t0, t1, g, gir=2., cik=2.5, parlak=1., yanki=.55, seed=0):
    d = t1 - t0; ekle(yayli(f, d, parlak, seed) * zarf(tt(d), 0, d, gir, cik)[:, None], t0, g, 0, yanki)

def ney(notalar, t0, g=.5, dus=None):
    """notalar: (Hz, süre, şiddet). Nefesli, perdeden perdeye kayan tek soluk."""
    d = sum(q[1] for q in notalar) + .35; t = tt(d); f = np.zeros_like(t); a = np.zeros_like(t); cf = np.zeros_like(t); x = 0.
    for i, (hz, s, v) in enumerate(notalar):
        m = t >= x; f[m] = math.log(hz); a[m] = v; cf += np.exp(-np.clip(t - x, 0, None) / .035) * (t >= x) * (1. if i == 0 else .35); x += s
    ker = np.hanning(int(.085 * SR)); ker /= ker.sum(); f = np.convolve(np.pad(f, len(ker), mode="edge"), ker, "same")[len(ker):-len(ker)]; k2 = np.hanning(int(.16 * SR)); k2 /= k2.sum(); a = np.convolve(np.pad(a, len(k2), mode="edge"), k2, "same")[len(k2):-len(k2)]
    ustu = np.zeros_like(t); x = 0.
    for hz, s, v in notalar: ustu = np.where(t >= x, np.clip((t - x - .35) / .8, 0, 1), ustu); x += s
    vib = .0075 * ustu * np.sin(2 * np.pi * np.cumsum(4.6 + .5 * _kub(rng.uniform(-1, 1, int(d * 2) + 6), len(t))) / SR); hz = np.exp(f + vib + .002 * _kub(rng.uniform(-1, 1, int(d * 6) + 6), len(t)))
    if dus is not None: hz = hz * dus(t)
    ph = 2 * np.pi * np.cumsum(hz) / SR; e = a * ss(0, .14, t) * (1 - ss(d - .55, d - .02, t)); sis = 1 + .10 * np.sin(2 * np.pi * 4.7 * t) * ustu; o = np.zeros_like(t)
    for k, q in enumerate((1., .52, .34, .13, .10, .045, .03), 1): o += q * e ** (1 + .16 * (k - 1)) * np.sin(k * ph + .3 * k)
    w = gur(d); nef = suz(w, "band", [500, 1900]) * .30 + suz(w, "band", [2200, 6200]) * .085; ton = suz(gur(d), "band", [180, 900]); nef = nef * (.45 + .55 * np.clip(np.sin(ph), 0, 1)) + ton * .05
    y = o * sis * .42 + nef * (e * .42 + cf * a * .55 * ss(0, .02, t)); y = suz(y, "low", 6200); ekle(y * (1 - ss(d - .1, d, t)), t0, g, -.06, .95)

def tik(t, g=1., p=1., pan=0., yanki=.25, uz=1.):
    """Saat tıkırtısı: iki metal kipi + küçük tahta gövde."""
    q = tt(.35 * uz); x = np.sin(2 * np.pi * 2150 * p * q) * np.exp(-q / (.010 * uz)) * .6 + np.sin(2 * np.pi * 3480 * p * q + 1) * np.exp(-q / (.0065 * uz)) * .45 + np.sin(2 * np.pi * 5230 * p * q) * np.exp(-q / (.004 * uz)) * .25
    x += np.sin(2 * np.pi * 420 * p * q) * np.exp(-q / (.022 * uz)) * .35 + np.sin(2 * np.pi * 172 * p * q) * np.exp(-q / (.045 * uz)) * .32; c = gur(.35 * uz)[:len(q)] * np.exp(-q / (.0016 * uz)); x += suz(c, "high", min(20000, 1800 * p)) * .22; ekle(x * np.clip(q / .0004, 0, 1), t, g * .30, pan, yanki)
def gumbur(t, g=1., f0=64, f1=27, d=4.2, sert=1.6):
    q = tt(d); f = f1 + (f0 - f1) * np.exp(-q / .20); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-q / (d * .27)); x = np.tanh(x * sert) * .8 + suz(gur(d), "low", 190) * np.exp(-q / .35) * .8; ekle(x * np.clip(q / .004, 0, 1) * (1 - ss(d - .3, d, q)), t, g * .75, 0, .35)
def ters(t1, d, g=.5, lo=240, hi=2600):
    q = tt(d); w = suz(gur(d, True), "band", [lo, hi]) * ((q / d) ** 3.4)[:, None]; ekle(w * (1 - ss(d - .012, d, q))[:, None], t1 - d, g, 0, .4)
def cam(f, t, g=.3, pan=0., d=3.2, yanki=.8):
    q = tt(d); x = sum(a * np.sin(2 * np.pi * f * r * q + p) * np.exp(-q / (d * s)) for r, a, s, p in ((1, 1, .30, 0), (2.756, .42, .16, 1), (5.404, .20, .08, 2), (8.93, .09, .045, .5))); ekle(x * np.clip(q / .002, 0, 1) * (1 - ss(d - .2, d, q)), t, g * .35, pan, yanki)
def nefes(t, d, ic=True, g=1.):
    q = tt(d); w = gur(d); f = [420, 2300] if ic else [260, 1350]; x = suz(w, "band", f) + suz(w, "band", [2600, 5200]) * (.35 if ic else .10); e = np.sin(np.pi * np.clip(q / d, 0, 1) ** (.62 if ic else .42)) ** 1.5; ekle(x * e, t, g * .33, .02, .06)


def tel(f, d=1.6, sert=1.):
    """Bağlama gibi çift telli mızrap sesi (Karplus–Strong)."""
    m = int(d * SR); o = np.zeros(m)
    for dt in (-.9, .8):
        N = SR / (f * 2 ** (dt / 1200 * 2.2)); k = int(N); fr = N - k; x = np.zeros(m); w = suz(rng.uniform(-1, 1, k), "low", min(9000, 2600 + 3200 * sert)); x[:k] = w; q = int(k * .13); x[q:k + q] -= w * .85
        g = .9965 ** (220 / f) ** .5; den = np.zeros(k + 3); den[0] = 1; den[k] -= g * (1 - fr) * .5; den[k + 1] -= g * .5; den[k + 2] -= g * fr * .5; o += sg.lfilter([1.], den, x)
    o = suz(o, "high", 70); o = o + suz(o, "band", [260, 420]) * .9 + suz(o, "band", [700, 1100]) * .5; return o / (np.abs(o).max() + 1e-9) * np.exp(-tt(d)[:m] / (d * .42)) * (1 - ss(d - .05, d, tt(d)[:m]))
def dum(t, g=1.):
    """Bendir: derinin pes vuruşu + hışırtısı."""
    q = tt(.9); f = 58 + 46 * np.exp(-q / .030); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-q / .20) + .35 * np.sin(2 * np.pi * np.cumsum(f * 1.59) / SR) * np.exp(-q / .11); x += suz(gur(.9), "band", [180, 1400]) * np.exp(-q / .045) * .35; ekle(np.tanh(x * 1.5) * np.clip(q / .001, 0, 1), t, g * .5, 0, .28)
def tek(t, g=1., pan=.2): q = tt(.22); x = suz(gur(.22), "band", [900, 6500]) * np.exp(-q / .022) + np.sin(2 * np.pi * 410 * q) * np.exp(-q / .03) * .5; ekle(x * np.clip(q / .0006, 0, 1), t, g * .22, pan, .35)


# ---- 1. dip: Zifir'in uğultusu -----------------------------------------------------
t = np.arange(n) / SR
def egri(*k): x, y = zip(*k); return np.interp(t, x, y)
S_ = C.SURE; sid = egri((0, 0), (3.5, .30), (T["c1"] - .1, .38), (T["c1"] + 1.7, .62), (T["c2"], .60), (T["c3"] - .1, .74), (T["c3"] + .2, .40), (T["cv"], .22), (T["a2"] - .02, .24), (T["a2"] + .3, .66), (T["c4"], .74), (T["c4"] + .6, .36), (T["c4"] + 9, .60), (T["a3"], .40), (T["a3"] + 5, .46), (T["c5"], .74), (T["c6"] - .3, 1.65), (T["c6"] + .02, .10), (T["c6"] + 5, .30), (T["c7"], .34), (T["c7"] + 8, .60), (T["c7"] + 11.4, .98), (T["c7"] + 11.95, .0), (T["a4"] + .5, 0), (T["a4"] + 3.5, .42), (T["a4"] + 8.5, .85), (FILM - .05, 1.5), (FILM + .25, .0), (FILM + 1.6, .22), (DUR - .8, 0))
kay = egri((0, 1), (T["c5"], 1), (T["c6"] - .2, 1.45), (T["c6"], 1), (T["c7"], 1), (T["c7"] + 11.4, .62), (T["a4"], 1), (T["a4"] + 7, 1), (FILM, 1.33), (FILM + .3, 1), (DUR, 1)); ph = 2 * np.pi * np.cumsum(kay) / SR; dip = np.zeros((n, 2))
for f, a in ((27.5, .75), (41.2, .34), (55.0, .62), (82.5, .20), (110., .11)):
    for s in (0, 1): dip[:, s] += a * np.sin(f * ph + (.7 if s else 0) + .5 * np.sin(2 * np.pi * (.031 + .007 * s) * t)) * (1 + .22 * _kub(rng.uniform(-1, 1, int(DUR * .5) + 8), n))
g1 = suz(gur(DUR, True), "low", 95) * 2.6; ekle((np.tanh(dip * .85) * .34 + g1 * .15) * sid[:, None], 0, .78, 0, .08)
# ---- 2. uyum ---------------------------------------------------------------------------
E, D_, F_, C_, H_ = 1.5, 4 / 3, 1.587, 32 / 27, 1.0987      # uşşak dizisi: segâh perdesi (H_) yarımla tam ses arasında
ped(110, 1.2, T["c1"] + 1.8, .16, 4, 2, .5, .9); ped(330, 3.0, T["c1"] + .6, .05, 4, 2, .5, 1., 1)
ped(110, T["c1"] + 1.2, T["c2"] + 1.5, .30, 2.5, 2); ped(165, T["c1"] + 2.4, T["c2"] + 1, .20, 3, 2, seed=1); ped(220, T["c1"] + 4.5, T["c2"] + .8, .11, 3, 2, seed=1)
for f, g in ((87.3, .30), (130.8, .20), (174.6, .19), (261.6, .13), (329.6, .10)): ped(f, T["c2"] - .3, T["c2"] + 6.4, g, 1.8, 1.6, 1.15, seed=2)
for f, g in ((98.0, .28), (146.8, .20), (196.0, .18), (293.7, .12), (440.0, .08)): ped(f, T["c2"] + 5.2, T["c3"] + .4, g, 1.8, 1.0, 1.2, seed=12)
ped(110, T["c3"] - .1, T["a2"] + .8, .16, 1.0, 1.2, .5, seed=3); ped(146.7, T["cv"], T["a2"] + .4, .10, 1.5, 1.0, .45, seed=4)
for f, g in ((110, .24), (165, .17), (220, .13)): ped(f, T["a2"], T["c4"] + .8, g, .8, 1.4, 1.2, .4, 13)
for f, g in ((73.4, .28), (110, .22), (165, .16), (220, .13), (293.7, .09), (440, .05)): ped(f, T["c4"] + .1, T["a3"] + .8, g, 3.0, 2.0, 1.2, seed=5)
d = S_["a3"]; q = tt(d + 1.2)         # ışık halkası: kulaktan kulağa dolanan çanaklar, turları gittikçe sıklaşır
for i, (f, g) in enumerate(((220, .9), (330, .7), (495, .55), (659.3, .42), (990, .28), (1318.5, .18))):
    th = 2 * np.pi * np.cumsum(.16 + .11 * i + (.10 + .16 * i) * (q / d) ** 2) / SR + i * 1.3; w = (.55 + .45 * np.cos(th)) * (1 + .25 * np.sin(2 * np.pi * (1.1 + .37 * i) * q)); x = np.sin(2 * np.pi * f * q + 1.1 * np.sin(2 * np.pi * f * 2.001 * q) * .25) * w; pn = np.sin(th) * .8; a = (pn + 1) * np.pi / 4
    ekle(np.stack([x * np.cos(a), x * np.sin(a)], 1) * (zarf(q, 0, d + 1.2, 1.8, 1.4))[:, None], T["a3"] - .2, g * .062, 0, 1.1)
ped(82.5, T["a3"], T["c5"] + .5, .22, 1.5, 1.2, .8, seed=14); ped(123.75, T["a3"] + 1, T["c5"] + .5, .13, 2, 1.2, .8, seed=15)
d = S_["c5"]; q = tt(d)          # dalış: üst üste binip yükselen küme
for f, g, k in ((55, .34, 1.0), (110, .26, 1.0), (116.5, .16, 1.26), (164.8, .19, 1.12), (233.1, .11, 1.33), (329.6, .08, 1.5)):
    y = np.zeros((len(q), 2)); fr = f * k ** (q / d) ** 2.2; p = 2 * np.pi * np.cumsum(fr) / SR
    for h in range(1, 12): y += (h ** -1.15 * (.5 + .5 * (q / d)) ** (.25 * h))[:, None] * np.stack([np.sin(h * p + h), np.sin(h * p * 1.0021 + 2 * h)], 1) if f * k * h < 6500 else 0
    ekle(y * (.12 * zarf(q, 0, d + 1, 1.8, .01) * (.28 + .72 * (q / d) ** 1.5) * (1 - ss(d - .02, d, q)))[:, None], T["c5"], g * 1.9, 0, .22)
ped(110, T["c6"] + .9, T["c7"] + 2.2, .15, 3.5, 2, .6, .8, 6); ped(220, T["c6"] + 2.5, T["c7"] + 1.6, .07, 3.5, 2, .6, .9, 7)
for f, g, a in ((73.4, .30, .7), (110, .26, 1.2), (165, .22, 2.0), (247.5, .17, 3.2), (371.3, .13, 4.4), (556.9, .10, 5.6), (740, .06, 6.6)):      # ufkun ötesi: beşli beşli açılan akor
    d = FILM - T["a4"] - a; q = tt(d); ekle(yayli(f, d, 1.5, 21) * ((q / d) ** 1.25 * np.clip(q / 1.2, 0, 1) * (1 - ss(d - .03, d, q)))[:, None], T["a4"] + a, g * 1.55, 0, .7)
for f, g in ((110, .16), (165, .12), (220, .09), (330, .05)): ped(f, FILM + 1.4, DUR - .1, g, 2.2, 3.6, .7, .9, 8)
# açılış: delik yıldızların önünden soldan ortaya kayarken pes bir soluk; Samanyolu halkaya kapanırken üst üste açılan cam tınılar
d = S_["a1"]; q = tt(d + 2.6); r9 = np.random.default_rng(9); pn = -.8 * (1 - ss(.5, d, q)); an = (pn + 1) * np.pi / 4
x = (np.sin(2 * np.pi * 55 * q + .7 * np.sin(2 * np.pi * .13 * q)) * .62 + np.sin(2 * np.pi * 82.5 * q) * .26 + suz(gur(d + 2.6), "low", 170)[:len(q)] * 1.3) * zarf(q, 0, d + 2.6, 3.0, 2.6) * (.30 + .70 * ss(2, 8.8, q)); ekle(np.stack([x * np.cos(an), x * np.sin(an)], 1), 0, .20, 0, .30)
for i, (f, g, a) in enumerate(((440, 1., 4.4), (660, .72, 5.2), (880, .60, 6.0), (1320, .40, 6.8), (1760, .26, 7.5), (2640, .13, 8.2))):
    w = ss(a, a + 2.4, q) * (1 - ss(d + .3, d + 2.6, q)) * (1 + .32 * np.sin(2 * np.pi * (.61 + .23 * i) * q + 1.9 * i)); y = np.sin(2 * np.pi * f * q + .35 * np.sin(2 * np.pi * f * 2.003 * q)) * w; th = .35 * math.sin(2.1 * i); ekle(np.stack([y * (1 - th), y * (1 + th)], 1) * .7, 0, g * .050, 0, 1.15)
for k in range(15): cam(880 * (1, 32 / 27, 4 / 3, 3 / 2, 16 / 9, 2, 8 / 3)[int(r9.integers(7))], .5 + 8.6 * (k + r9.random() * .8) / 15, .030 + .035 * r9.random(), r9.uniform(-.85, .85), 2.6, 1.2)
# ---- 3. ney: özgün ezgi, uşşak ------------------------------------------------------------
ney([(A3 * E, 1.7, .55), (A3 * D_, .5, .5), (A3 * C_, .5, .5), (A3 * D_, 2.1, .55)], 2.3, .40)
ney([(A3 * E, 1.25, .6), (A3 * D_, .42, .55), (A3 * E, .42, .6), (A3 * 16 / 9, 1.05, .75), (A3 * E, 1.7, .6)], T["c1"] + 3.4, .46)
ney([(A3 * 2, 1.15, .8), (A3 * 16 / 9, .42, .7), (A3 * F_, .42, .7), (A3 * E, .95, .75), (A3 * D_, .45, .6), (A3 * C_, .45, .6), (A3 * D_, 1.0, .65), (A3 * E, .45, .65), (A3 * 16 / 9, .6, .75), (A3 * 2, 2.2, .7)], T["c2"] + 1.1, .44)
ney([(A3 * 4 / 3, 1.3, .45), (A3 * C_, .6, .45), (A3 * H_, .6, .42), (A3, 2.6, .45)], T["c4"] + 5.6, .30)
tau = C.C6_TAU
ney([(A3 * E, .8, .6), (A3 * D_, .65, .55), (A3 * C_, .7, .55), (A3 * H_, .9, .55), (A3, 5.6, .6)], T["c6"] + .9, .42, dus=lambda t: 2 ** (-.95 * ss(2.6, 9.4, t) ** 1.25))
ney([(A3 * E, .9, .4), (A3 * D_, .45, .38), (A3 * C_, .45, .38), (A3 * H_, .8, .4), (A3, 2.6, .45)], FILM + 2.6, .34)
# ---- 4. saat: tıkırtı geminin saatidir, dışarıdan duyulur --------------------------------------
x = 6.0
while x < T["c3"] - .2: tik(x, (.16 + .22 * ss(6, 12, x)) * (1. if int(round(x)) % 2 else 1.35), 1., .12 * (-1) ** int(round(x)), .35); x += 1.
x = T["c4"] + .5; D4 = S_["c4"]
while x < T["a3"] - .1:
    s = C.durum("c4", x - T["c4"]); r = max(2.2, float(np.linalg.norm(np.asarray(s["gemi"]) / 15.))); N = math.sqrt(max(.02, 1 - 1.62 / r)) ** 1.6; tik(x, .55, .55 + .45 * N, -.25 + .5 * (x - T["c4"]) / D4, .5, 1 + 1.4 * (1 - N)); x += .5 / N
x = T["c5"] + .2
while x < T["c6"] - .3: r = float(np.linalg.norm(C.durum("c5", x - T["c5"])["G"])); N = math.sqrt(max(.05, 1 - 2.0 / r)); tik(x, .40 + .25 * (1 - N), .75 * N + .25, .1, .3, 1.3); x += .5 / N
k = 0
while (has := .12 + C.C6_ARA * k) < tau * .985:                        # donan an: çakarla aynı anda, aralığı üstel açılır, perdesi düşer
    x = -tau * math.log(1 - has / tau); z = math.exp(x / tau); k += 1
    if x < S_["c6"]: tik(T["c6"] + x, .95 / z ** .12, z ** -.62, -.18 + .1 * min(1, x / 2), .85, min(9., z ** .85)); cam(1318 * z ** -.62, T["c6"] + x, .16 / z ** .1, -.1, 2.5 + z * .25, 1.)
# ---- 5. motorlar ve ritim -----------------------------------------------------------------------
d = S_["c2"]; q = tt(d + .5); w = suz(gur(d + .5, True), "band", [38, 420]) * 1.5 + suz(gur(d + .5, True), "band", [900, 5200]) * .10; ekle(w * (zarf(q, 0, d + .5, .4, .5) * (.30 + .70 * ss(0, d, q)))[:, None], T["c2"], .22, 0, .12)
d = S_["c5"]; q = tt(d); w = suz(gur(d, True), "band", [30, 520]) * 1.7 + suz(gur(d, True), "band", [700, 6000]) * .20; tr = 1 + .5 * (q / d) ** 2 * np.sin(2 * np.pi * np.cumsum(7 + 6 * q / d) / SR) * _kub(rng.uniform(.2, 1, int(d * 5) + 6), len(q)); ekle(w * (zarf(q, 0, d + 1, .3, .01) * (.30 + 1.10 * (q / d) ** 1.9) * tr * (1 - ss(d - .015, d, q)))[:, None], T["c5"], .48, 0, .12)
q = tt(S_["c3"]); ekle(suz(gur(S_["c3"], True), "band", [45, 260]) * zarf(q, 0, S_["c3"], .05, .3)[:, None], T["c3"], .16, 0, .05)
d = S_["a2"]; q = tt(d + .4); w = suz(gur(d + .4, True), "band", [120, 1500]) * (1 + .5 * _kub(rng.uniform(-1, 1, int(d * 3) + 6), len(q)))[:, None] * .8 + suz(gur(d + .4, True), "band", [1800, 7000]) * (1 + .8 * _kub(rng.uniform(-1, 1, int(d * 4) + 6), len(q)))[:, None] * .16; ekle(w * zarf(q, 0, d + .4, .8, .5)[:, None], T["a2"], .16, 0, .15)
sek = .2150                                                # alçak uçuş: 9/8'lik aksak (2+2+2+3), bendir ve bağlama
ezgi = [(110, 0), (165, 1), (220, 2), (196, 3), (220, 4), (165, 5), (146.7, 6), (165, 7), (196, 8), (110, 9), (165, 10), (260.7, 11), (241.7, 12), (220, 13), (196, 14), (220, 15), (165, 16), (146.7, 17), (110, 18), (220, 19), (293.3, 20), (260.7, 21), (241.7, 22), (220, 23), (260.7, 24), (241.7, 25), (220, 26), (110, 27), (220, 28), (330, 29), (293.3, 30), (260.7, 31), (241.7, 32), (293.3, 33), (260.7, 34), (241.7, 35), (110, 36), (165, 37), (220, 38), (260.7, 39), (293.3, 40), (330, 41), (391.1, 42), (440, 43)]
for f, k in ezgi:
    x = T["a2"] + .12 + k * sek; v = (1. if k % 9 in (0, 2, 4, 6) else .62) * (.55 + .45 * min(1, k / 18))
    if x < T["c4"] - .15: ekle(tel(f, 1.5, v), x, .20 * v, -.22 + .06 * (k % 5), .42)
for k in range(44):
    x = T["a2"] + .12 + k * sek; b_ = k % 9; v = .55 + .45 * min(1, k / 18)
    if x > T["c4"] - .15: break
    if b_ in (0, 6): dum(x, (1. if b_ == 0 else .8) * v)
    elif b_ in (2, 4): tek(x, .9 * v)
    elif b_ in (3, 8): tek(x, .40 * v, -.3)
x = T["c5"] + 1.0
while x < T["c6"] - .1: y = (x - T["c5"]) / S_["c5"]; dum(x, .55 + .75 * y); x += .92 - .66 * y ** 1.3
# ---- 6. kabin: nefes, havalandırma, göstergeler --------------------------------------------------
d = S_["cv"]; q = tt(d); ekle((suz(gur(d, True), "band", [90, 520]) * .55 + np.stack([np.sin(2 * np.pi * 118 * q), np.sin(2 * np.pi * 118.4 * q)], 1) * .10) * zarf(q, 0, d, .05, .06)[:, None], T["cv"], .15, 0, .03)
for a, dd, ic, g in ((.12, 1.35, True, .95), (1.75, 1.45, False, .85), (3.55, 1.25, True, 1.0), (5.0, 1.35, False, .9)): nefes(T["cv"] + a, dd, ic, g)
for a, f in ((.75, 1760), (.87, 1760), (3.3, 1318), (3.42, 1760)): q = tt(.07); ekle(np.sin(2 * np.pi * f * q) * np.sin(np.pi * q / .07) ** .5, T["cv"] + a, .035, .35, .12)
for a in range(int(d)): tik(T["cv"] + a + .45, .22, 1.06, .3, .04)
# ---- 7. ızgara: cam sesleri yarıçapla alçalır ------------------------------------------------------
for k in range(38):
    a = (k / 38) ** 1.1; x = T["c4"] + .9 + 11.5 * a; f = 1760 * 2 ** (-round(a * 17) * 7 / 12 % 3) * (1 - .30 * a); cam(f if f > 300 else f * 2, x, .11 * (1 - .35 * a), .75 * math.sin(k * 2.4), 2.6, 1.0)
# ---- 8. kapanan göz: dışarının saati hızlanır, ışık gibi maviye kayar, sonra sessizlik ---------------
Nf = lambda v: C.durum("c7", float(v))["N"]; x = T["c7"] + 1.2; b = T["c7"] + 11.9; k = 0
while x < b: h = .56 / Nf(x - T["c7"]); tik(x, .34 / h ** .22, min(3.4, .9 * h ** .42), .5 * math.sin(k * 1.7), .35, max(.35, h ** -.25)); x += max(.0085, .5 / h); k += 1
L = 10.7; q = tt(L); N = np.interp(q + 1.2, np.linspace(1.2, 11.9, 260), [Nf(v) for v in np.linspace(1.2, 11.9, 260)]); h = .56 / N; y = np.zeros((len(q), 2))
for f, a in ((220, 1.), (330, .6), (440, .55), (586.7, .35), (660, .3), (880, .2)):
    fr = f * h ** .40; p = 2 * np.pi * np.cumsum(fr) / SR; w = a * np.exp(-(np.log2(fr / 900) / 1.7) ** 2); y += w[:, None] * np.stack([np.sin(p + .5 * np.sin(2 * np.pi * .7 * q)), np.sin(p * 1.0017 + 1)], 1)
ekle(y * ((q / q[-1]) ** 2.1 * (1 - ss(L - .02, L, q)) * .11)[:, None], T["c7"] + 1.2, 1.0, 0, .5); ters(b, 6.0, .34, 300, 7000)
# ---- 9. ufkun ötesi: kalp atışı, geriye akan rüzgâr, beyaz ----------------------------------------------
for i, x in enumerate(np.arange(.9, 8.2, 1.22)): dum(T["a4"] + x, .50 + .05 * i); dum(T["a4"] + x + .24, .30 + .04 * i)
ters(FILM - .01, 7.5, .62, 160, 9000)
for k in range(46): a = (k / 46) ** .62; cam([440, 660, 495, 742.5, 990, 1485, 1320][k % 7] * (1 + .5 * (k > 30)), T["a4"] + 2.4 + 8.4 * a, .035 + .075 * a, .8 * math.sin(k * 2.1), 2.4, 1.1)
# ---- 10. kesmeler ---------------------------------------------------------------------------------------
gumbur(T["c1"] + 1.75, .66, 58, 27, 5.0); ters(T["c1"] + 1.75, 2.6, .16, 200, 1800); ters(T["c2"], 1.6, .20); gumbur(T["c2"], .52, 70, 30, 3.6); ters(T["a2"], 1.0, .22, 300, 4000); gumbur(T["a2"], .70, 74, 29, 3.0, 2.0); gumbur(T["c4"] + .5, .50, 52, 27, 4.6); ters(T["c4"] + .5, 1.2, .10, 400, 5000); gumbur(T["a3"], .34, 48, 27, 4.); ters(T["c5"], 1.6, .22); gumbur(T["c5"], .74, 74, 29, 3.8, 2.0); gumbur(T["c5"] + 5.6, .5, 60, 27, 3.5, 2.); ters(T["c6"], 3.2, .60, 200, 5200); gumbur(T["c7"], .40, 50, 27, 4.); gumbur(T["a4"] + .9, .45, 46, 25, 4.5); gumbur(FILM + 1.6, .42, 55, 27.5, 5.0)
cam(440, FILM + 1.6, .26, -.1, 5.); cam(660, FILM + 1.6, .12, .2, 4.5)
# ---- yankı: uzun, karanlık bir boşluk -------------------------------------------------------------------
q = tt(5.2); ir = np.zeros((len(q), 2))
for lo, hi, rt, a in ((60, 320, 4.6, .8), (320, 1300, 3.9, 1.), (1300, 4200, 2.5, .8), (4200, 11000, 1.2, .45)): ir += suz(gur(5.2, True), "band", [lo, hi]) * (np.exp(-6.9 * q / rt) * a)[:, None]
ir *= (np.clip((q - .018) / .05, 0, 1))[:, None]; ir /= np.sqrt((ir ** 2).sum(0)); y = np.stack([sg.fftconvolve(ISLAK[:, s], ir[:, s])[:n] for s in (0, 1)], 1)
m = KURU + y * .62; m = suz(m, "high", 24); kis = np.ones(n); kis *= 1 - ss(DUR - 1.2, DUR - .05, t)
i0, i1 = T["c7"] + 11.95, T["a4"] + .75; kis *= 1 - .95 * ss(i0, i0 + .30, t) * (1 - ss(i1 - .1, i1 + .1, t))         # göz kapanınca gerçek sessizlik
m *= kis[:, None]; tepe = np.percentile(np.abs(m), 99.95); m = np.tanh(m / tepe * .86) * .92
cik = sys.argv[1] if len(sys.argv) > 1 else "ses.wav"; wavfile.write(cik, SR, (m * 32767).astype(np.int16)); print(f"{cik}: {DUR:.2f} sn, çekim başlangıçları", {k: round(v, 2) for k, v in T.items()})
