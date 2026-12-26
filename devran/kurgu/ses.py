"""Filmin sesi: orkestra (muzik.py) + ney + sentez efektler. python ses.py stem_klasoru cikti.wav

Uzayda ses yoktur; burada duyulan, geminin gövdesinden ve kulağın içinden gelenlerdir. Motorlar susunca her şey susar.
"""
import math, os, sys
import numpy as np
from scipy import signal as sg
import soundfile as sf
YER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(YER, "..", "blender"))
import cekimler as C
SR = 48000; rng = np.random.default_rng(52); T, x_ = {}, 0.
for ad, d_ in C.SURE.items(): T[ad] = x_; x_ += d_
FILM = x_; KUYRUK = 3.0; n = int((FILM + KUYRUK) * SR); KURU, YAS = np.zeros((n, 2), np.float32), np.zeros((n, 2), np.float32)      # toplam ve yankıya giden pay
tt = lambda d: np.arange(int(d * SR), dtype=np.float32) / SR
def suz(x, tip, f, o=2): return sg.sosfilt(sg.butter(o, f, tip, fs=SR, output="sos"), x, axis=0).astype(np.float32)
def gur(d, st=False): return rng.standard_normal((int(d * SR), 2) if st else int(d * SR), dtype=np.float32)
SUSAN = ("yayli", "koro", "nefesli", "arp", "vurmali", "kutu", "gaz")
def sus(i, m): t = np.arange(i, i + m) / SR; return (1 - ss(148.60, 148.63, t) * (1 - ss(149.55, 149.6, t)))[:, None].astype(np.float32)       # motorların sustuğu an müzik de kesilir; yankı kuyruğu kalır
def ss(a, b, x): x = np.clip((np.asarray(x, np.float32) - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def zarf(t, d, g, c): return ss(0, g, t) * (1 - ss(d - c, d, t))
def ekle(bus, x, t, g=1., pan=0.):
    i = int(round(t * SR))
    if i < 0: x = x[-i:]; i = 0
    m = min(len(x), n - i)
    if m <= 0: return
    if x.ndim == 1: p = np.broadcast_to(np.asarray(pan, np.float32), (len(x),)) if np.ndim(pan) == 0 else np.asarray(pan, np.float32); a = (p + 1) * np.pi / 4; x = np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.2
    x = (x[:m] * g * KAZANC.get(bus, 1.)).astype(np.float32); x = x * sus(i, m) if bus in SUSAN else x; KURU[i:i + m] += x; YAS[i:i + m] += x * ISLAK.get(bus, .1)
def yavas(d, hz, lo=-1., hi=1.):
    """Yumuşak rastgele eğri."""
    k = int(d * hz) + 5; p = rng.uniform(lo, hi, k); m = int(d * SR); q = np.linspace(1, k - 2.001, m); i = q.astype(int); f = q - i; a, b, c, e = p[i - 1], p[i], p[i + 1], p[np.minimum(i + 2, k - 1)]; return (b + .5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - e + f * (3 * (b - c) + e - a)))).astype(np.float32)
def pembe(d, st=True): x = gur(d, st); b, a = [.049922035, -.095993537, .050612699, -.004408786], [1, -2.494956002, 2.017265875, -.522189400]; return (sg.lfilter(b, a, x, axis=0) * 5).astype(np.float32)
def sinus(f, d, faz=0.): return np.sin(2 * np.pi * np.cumsum(np.broadcast_to(np.asarray(f, np.float64), (int(d * SR),))) / SR + faz).astype(np.float32)
def egri(d, *N): return np.interp(tt(d), [a for a, _ in N], [b for _, b in N]).astype(np.float32)


# ---------------------------------------------------------------- ney
HZ = lambda p: 440. * 2 ** ((p - 69) / 12)
def ney(notalar, t0, g=.5):
    """notalar: (midi perde, süre, şiddet). Nefesli, perdeden perdeye kayan tek soluk."""
    d = sum(q[1] for q in notalar) + .35; t = tt(d); f, a, cf, x = np.zeros_like(t), np.zeros_like(t), np.zeros_like(t), 0.
    for i, (p, s, v) in enumerate(notalar): m = t >= x; f[m] = math.log(HZ(p)); a[m] = v; cf += np.exp(-np.clip(t - x, 0, None) / .035) * m * (1. if i == 0 else .35); x += s
    def yum(q, w): k = np.hanning(int(w * SR)); k /= k.sum(); r = np.convolve(np.pad(q, len(k), mode="edge"), k, "same")[len(k):-len(k)]; return r[:len(t)]
    f, a = yum(f, .095), yum(a, .16); ustu = np.zeros_like(t); x = 0.
    for p, s, v in notalar: ustu = np.where(t >= x, np.clip((t - x - .4) / .9, 0, 1), ustu); x += s
    vib = .0085 * ustu * np.sin(2 * np.pi * np.cumsum(4.5 + .5 * yavas(d, 2)) / SR); hz = np.exp(f + vib + .0022 * yavas(d, 6)); ph = 2 * np.pi * np.cumsum(hz, dtype=np.float64) / SR; e = a * ss(0, .16, t) * (1 - ss(d - .6, d - .02, t)); sis = 1 + .12 * np.sin(2 * np.pi * 4.6 * t) * ustu; o = np.zeros_like(t)
    for k, q in enumerate((1., .50, .36, .14, .11, .05, .035, .015), 1): o += (q * e ** (1 + .16 * (k - 1)) * np.sin(k * ph + .3 * k)).astype(np.float32)
    w = gur(d); nef = suz(w, "band", [500, 1900]) * .32 + suz(w, "band", [2200, 6500]) * .10; nef = nef * (.45 + .55 * np.clip(np.sin(ph), 0, 1)) + suz(gur(d), "band", [180, 900]) * .05; y = o * sis * .42 + nef * (e * .46 + cf * a * .6 * ss(0, .02, t)); ekle("ney", suz(y, "low", 6500) * (1 - ss(d - .1, d, t)), t0, g, -.08)


# ---------------------------------------------------------------- gürültü ve makineler
def ruzgar(bus, t0, d, f0, f1, g, hiz=.35, gir=2., cik=2., q=.5):
    """Dolaşan, soluk alan gürültü bandı (iki kulakta ayrı)."""
    t = tt(d); o = np.zeros((len(t), 2), np.float32); par = int(.05 * SR); w = pembe(d)
    F = np.exp(yavas(d, hiz) * .5 * math.log(f1 / f0) + .5 * math.log(f0 * f1)); bant = np.geomspace(f0 * .8, f1 * 1.25, 9)
    for b in bant: k = np.exp(-(np.log(F / b) / q) ** 2); o += suz(w, "band", [b * .84, min(b * 1.19, SR * .45)]) * k[:, None]
    ekle(bus, o * (zarf(t, d, gir, cik) * (.7 + .3 * yavas(d, hiz * 2)))[:, None], t0, g)
def motor(bus, t0, d, zar, g, f=46., pan=0., govde=1.):
    """Motor: pes harmonikler + türbülanslı gürleme."""
    t = tt(d); w = pembe(d); u = suz(w, "low", 130, 3) * 2.6 + suz(w, "band", [130, 520]) * .75 * (1 + .5 * yavas(d, 9))[:, None] + suz(w, "band", [520, 2600]) * .20; h = sum(a * sinus(f * k * (1 + .006 * yavas(d, .7)), d, k) for k, a in ((1, .5), (2, .55), (3, .34), (4, .22), (5.02, .16), (7.03, .08), (9.98, .05))); h = np.tanh(h * 1.4) * (.8 + .2 * yavas(d, 5)); x = u + h[:, None] * .5 * govde; ekle(bus, x * zar[:, None], t0, g)
def gumbur(bus, t0, g=1., f0=70, f1=30, d=5., sert=1.8, kuy=.27):
    q = tt(d); f = f1 + (f0 - f1) * np.exp(-q / .18); x = sinus(f, d) * np.exp(-q / (d * kuy)); x = np.tanh(x * sert) * .8 + suz(gur(d), "low", 210) * np.exp(-q / .32) * .9 + suz(gur(d), "band", [200, 900]) * np.exp(-q / .10) * .16; ekle(bus, x * np.clip(q / .004, 0, 1) * (1 - ss(d - .4, d, q)), t0, g)
def ters(bus, t1, d, g=.5, lo=240, hi=3000): q = tt(d); w = suz(gur(d, True), "band", [lo, hi]) * ((q / d) ** 3.2)[:, None]; ekle(bus, w * (1 - ss(d - .012, d, q))[:, None], t1 - d, g)
def tin(bus, f, t0, g=.3, pan=0., d=2.6, oran=((1, 1, .30), (2.756, .42, .16), (5.404, .20, .08), (8.93, .09, .045))):
    q = tt(d); x = sum(a * np.sin(2 * np.pi * f * r * q + i) * np.exp(-q / (d * s)) for i, (r, a, s) in enumerate(oran)); ekle(bus, x * np.clip(q / .0012, 0, 1) * (1 - ss(d - .2, d, q)), t0, g * .35, pan)
def tik(bus, t0, g=1., p=1., pan=0., uz=1.):
    q = tt(.3 * uz); x = sum(a * np.sin(2 * np.pi * f * p * q + i) * np.exp(-q / (s * uz)) for i, (f, a, s) in enumerate(((2150, .6, .010), (3480, .45, .0065), (5230, .25, .004), (420, .35, .022), (172, .32, .045)))); ekle(bus, x + suz(gur(.3 * uz)[:len(q)] * np.exp(-q / .0016), "high", 1800) * .22, t0, g * .3, pan)
def kalp(bus, t0, g=1.):
    for dt, a, f in ((0., 1., 52), (.27, .66, 62)): q = tt(.42); x = np.sin(2 * np.pi * np.cumsum(f * (.72 + .9 * np.exp(-q / .035))) / SR) * np.exp(-q / .075); x = np.tanh(x * 2.6) * .7 + suz(gur(.42), "band", [90, 420]) * np.exp(-q / .03) * .5; ekle(bus, x * np.clip(q / .005, 0, 1), t0 + dt, g * a)
def nefes(bus, t0, d, ic=True, g=1.): q = tt(d); w = gur(d); x = suz(w, "band", [420, 2300] if ic else [260, 1350]) + suz(w, "band", [2600, 5200]) * (.35 if ic else .10); ekle(bus, x * np.sin(np.pi * np.clip(q / d, 0, 1) ** (.62 if ic else .42)) ** 1.5, t0, g * .33, .02)
def inilti(bus, t0, d, f, g=1., pan=0., kay=.25, sert=2.):
    """Gerilen metal: sürtünmeyle uyarılan gövde kipleri; perde yavaşça kayar."""
    t = tt(d); hz = f * (1 + kay * (t / d) ** 1.6 + .02 * yavas(d, 6)); tak = np.clip(yavas(d, 11, -.4, 1.2), 0, 1.3) ** 1.5; ph = np.cumsum(hz, dtype=np.float64) / SR; u = ((ph % 1) - .5).astype(np.float32) + gur(d) * .25; u = u * tak; o = np.zeros_like(t)
    for r, a, q in ((1.0, 1., 14), (2.31, .8, 20), (3.87, .6, 26), (5.6, .45, 30), (8.2, .28, 34), (11.9, .16, 38)):
        c = min(f * r * (1 + kay * .4), 9000); b, a_ = sg.iirpeak(c, q, fs=SR); o += a * sg.lfilter(b, a_, u).astype(np.float32)
    ekle(bus, np.tanh(o * sert) * zarf(t, d, .08 * d, .45 * d), t0, g * .5, pan)
def kopus(bus, t0, g=1., pan=0., f=180., d=2.4):
    """Levha kopuşu: vuruş, çınlayan sac, saçılan kırıntı."""
    q = tt(d); r = np.random.default_rng(int(t0 * 1000)); x = suz(r.standard_normal(len(q)).astype(np.float32), "low", 420) * np.exp(-q / .05) * 1.4; M = f * np.sort(np.r_[1, r.uniform(1.4, 11, 13)])
    for i, m in enumerate(M): x += np.sin(2 * np.pi * m * q * (1 - .015 * np.exp(-q / .1)) + i) * np.exp(-q / (.55 / (1 + i * .22))) * .26 / (1 + .16 * i)
    x += suz(r.standard_normal(len(q)).astype(np.float32), "band", [1500, 7000]) * np.exp(-q / .09) * .5
    for k in r.uniform(.1, 1.3, 14): m = q >= k; x[m] += .12 * r.random() * np.sin(2 * np.pi * r.uniform(900, 5200) * (q[m] - k)) * np.exp(-(q[m] - k) / .03)
    ekle(bus, np.tanh(x * 1.2) * np.clip(q / .0015, 0, 1) * (1 - ss(d - .3, d, q)), t0, g * .55, pan)
def ip(bus, t0, f=98., d=2.6, g=1., pan=0.):
    """Birden gerilen ip: Karplus-Strong."""
    m = int(d * SR); N = int(SR / f); x = np.zeros(m); x[:N] = suz(rng.uniform(-1, 1, N), "low", 3800); den = np.zeros(N + 2); den[0] = 1; den[N] = den[N + 1] = -.4965; o = sg.lfilter([1.], den, x); o = o / np.abs(o).max(); q = tt(d)[:m]; ekle(bus, (o * np.exp(-q / .55)).astype(np.float32), t0, g, pan)
def kus(bus, t0, g=1., pan=0.):
    r = np.random.default_rng(int(t0 * 977)); f0 = r.uniform(2300, 3900)
    for k in range(r.integers(2, 6)): d = r.uniform(.05, .13); q = tt(d); f = f0 * (1 + r.uniform(-.22, .3) * (q / d) + .05 * np.sin(2 * np.pi * r.uniform(22, 40) * q)); ekle(bus, sinus(f, d) * np.sin(np.pi * q / d) ** 1.2, t0, g * r.uniform(.5, 1.), pan); t0 += d + r.uniform(.03, .16)


def efektler():
    # sürekli taban: deliğin soluğu (telefon hoparlöründe de duyulsun diye üst harmonikleriyle)
    d = FILM + KUYRUK; t = tt(d); K = [(0, 0), (3, .5), (12, .8), (17, .5), (18, .16), (31, .3), (32, .3), (45.8, .45), (46.1, .85), (55.5, .7), (56, .14), (65.8, .25), (66.2, .7), (77.9, .9), (78.05, .10), (90, .22), (92, .5), (108, .6), (115.8, .5), (116.2, .75), (129.9, .95), (130.05, .34), (141.8, .6), (142.1, .9), (148.5, 1.), (148.62, .12), (153, .30), (158, .42), (166, .36), (173, .12), (175.4, .0), (176.4, .0), (180, .62), (190, .42), (192, .22), (200, .2), (d, 0)]
    z = np.interp(t, *zip(*K)).astype(np.float32); so = .72 + .28 * np.sin(2 * np.pi * t / 7.3) * (.6 + .4 * np.sin(2 * np.pi * t / 31)); h = sum(a * sinus(f * (1 + .0025 * yavas(d, .2)), d, i) for i, (f, a) in enumerate(((36.71, .9), (36.95, .5), (73.42, .55), (73.1, .3), (110.1, .30), (146.8, .16), (220.4, .07)))); h = np.tanh(h * 1.1); w = suz(pembe(d), "low", 90, 3) * 2.; ekle("dip", (h[:, None] * .55 + w * .5) * (z * so)[:, None], 0, .42)
    # a: boşluk
    ruzgar("uzay", 0., 18.6, 180, 1500, .30, .3, 5., 2.); ruzgar("uzay", 1., 17., 2400, 7000, .05, .5, 4., 3.); gumbur("vur", 12.0, .85, 62, 29, 6.5); ters("vur", 12.0, 3.2, .16); [tin("cam", f, t0, .10, p, 5.) for f, t0, p in ((1174.7, 2.2, -.5), (1760, 6.9, .5), (880, 11.95, 0), (2349, 12.02, .2))]
    # b: gövdenin içinden halkanın uğultusu
    d = 14.4; t = tt(d); u = sum(a * sinus(f, d, i) for i, (f, a) in enumerate(((55, .5), (110.3, .5), (165.2, .26), (220.9, .16), (331, .08)))) * (.75 + .25 * np.sin(2 * np.pi * t * .5)); ekle("gemi", (np.tanh(u) * .5)[:, None] + suz(pembe(d), "band", [90, 700]) * .5, 17.9, .0); ekle("gemi", ((np.tanh(u) * .4)[:, None] + suz(pembe(d), "band", [90, 700]) * .45) * zarf(t, d, 1.5, 3.)[:, None], 17.9, .20)
    for t0, f, p in ((26.2, 74, -.4), (24.1, 96, .5), (28.3, 61, .1)): inilti("gemi", t0, 2.6, f, .13, p, .06, 1.2)
    ters("vur", 32., 3.4, .24); gumbur("vur", 32., .9, 66, 31, 5.5)
    # c: gemi önümüzden geçer; d: boşluk
    d = 13.6; t = tt(d); motor("gemi", 32.2, d, zarf(t, d, 3., 5.) * (.5 + .5 * np.exp(-((t - 6.5) / 4.) ** 2)), .20, 38.); gumbur("vur", 46., .8, 58, 27, 7.); ruzgar("uzay", 46., 10., 120, 620, .30, .25, 1., 2.)
    # e: camın ardında bahçe
    for t0 in np.sort(rng.uniform(56.5, 65., 15)): kus("ic", t0, .055, rng.uniform(-.8, .8))
    d = 10.; t = tt(d); w = suz(pembe(d), "band", [500, 2600]) * (.5 + .5 * yavas(d, 7, 0, 1))[:, None]; ekle("ic", w * zarf(t, d, 1.5, 1.5)[:, None], 56., .07); [tin("ic", rng.uniform(700, 1500), t0, .04, rng.uniform(-.6, .6), .25, ((1, 1, .2), (1.6, .3, .1))) for t0 in np.sort(rng.uniform(56.3, 65.7, 20))]
    for bas, m in ((57.9, 11), (61.9, 7)):                             # ince belli bardakta dönen kaşık
        for j in range(m): tin("ic", 3150 * (1.06 if j % 2 else 1.) * rng.uniform(.985, 1.015), bas + j * .172 + rng.uniform(-.012, .012), .085 * (.6 + .4 * math.sin(math.pi * (j + 1) / (m + 1))), -.25, .5, ((1, 1, .20), (1.72, .5, .12), (2.87, .3, .07)))
    for j in range(7): t0 = 61.4 + .62 * (j + 1) - .02; q = tt(.22); ekle("ic", suz(gur(.22), "band", [180, 1500]) * np.exp(-q / .022) * np.clip(q / .002, 0, 1) + sinus(105, .22) * np.exp(-q / .035) * .7, t0, .11, .15)      # seksek
    for t0 in (57.2, 59.5, 61.8, 64.1): q = tt(.55); ekle("ic", sinus(910 + 240 * np.sin(np.pi * q / .55), .55) * np.clip(yavas(.55, 60, -.4, 1.), 0, 1) * np.sin(np.pi * q / .55) ** 2, t0, .013, .5)
    # f: alçak uçuş
    d = 12.4; t = tt(d); motor("gemi", 66., d, egri(d, (0, .35), (1.5, .8), (6, .85), (11.6, 1.25), (12.0, 1.2), (12.05, 0)), .42, 49.); ruzgar("gaz", 66., 12.05, 220, 2600, .62, 2.2, .6, .03, .7); ruzgar("gaz", 66., 12.05, 1500, 6000, .16, 3., .6, .03, .7); gumbur("vur", 66., .7, 74, 34, 3.5); ters("vur", 78., 2.6, .42)
    # g: kabin sessizliği
    def oda(t0, d, g): t = tt(d); w = suz(pembe(d), "low", 900) * .8 + suz(pembe(d), "band", [1800, 4200]) * .05; u = .10 * sinus(100, d) + .05 * sinus(200, d, 1) + .025 * sinus(300.4, d, 2); ekle("ic", (w * .45 + u[:, None]) * zarf(t, d, .25, .25)[:, None], t0, g)
    oda(78., 14., .20); [tik("ic", 78.45 + k, .20, 1., -.35) for k in range(14)]
    for t0, f, g, p in ((81.35, 2790, .20, .35), (81.62, 3110, .10, .4), (86.9, 2480, .16, -.2), (89.4, 2950, .10, -.5)): tin("cam", f, t0, g, p, 1.4, ((1, 1, .22), (1.58, .5, .15), (2.9, .35, .09), (4.4, .2, .05)))
    for t0, d_, g in ((78.5, .5, .06), (80.1, .35, .04)): q = tt(d_); ekle("ic", suz(gur(d_), "band", [1800, 7500]) * np.clip(yavas(d_, 45, -.6, 1.), 0, 1) * np.sin(np.pi * q / d_), t0, g, -.4)
    inilti("ic", 84.4, 1.8, 132, .05, .3, .04, 1.)
    # h: uzayın nehri
    d = 24.2; t = tt(d); w = gur(d, True); o = np.zeros((len(t), 2), np.float32)
    for i, b in enumerate(np.geomspace(170, 6800, 15)): o += suz(w, "band", [b * .9, b * 1.11]) * np.stack([(.62 * yavas(d, .22 + .045 * i, -.15, 1) + .38 * yavas(d, .5 + .05 * i, 0, 1)).clip(0) for k in (0, 1)], 1) ** 1.7 * 1.25 * (b / 170) ** -.18
    ekle("nehir", o * egri(d, (0, 0), (2.5, .5), (10, .8), (17.5, 1.), (18.6, .55), (24, .35), (24.2, 0))[:, None], 92., .50); ruzgar("nehir", 92., 24.2, 90, 420, .5, .4, 3., .5)
    ters("vur", 110.1, 4.6, .34, 500, 6500); gumbur("vur", 110.1, .75, 58, 36.7, 7.); [tin("cam", f, 110.1 + .07 * i, .16, (-.7, .7, -.4, .4, 0)[i % 5], 7.) for i, f in enumerate((587.3, 740., 880., 1174.7, 1480., 1760., 2349.3))]
    # i: gelgit
    def alarm(bus, t0, d, g):
        k = 0
        while k * 1.15 < d - .4: q = tt(.55); f = np.where(q < .26, 587.3, 466.2); x = np.tanh((sinus(f, .55) + .3 * sinus(f * 3, .55)) * 1.4) * zarf(q, .55, .012, .06); ekle(bus, suz(x, "band", [350, 2600]), t0 + k * 1.15, g, .1); k += 1
    alarm("gemi", 116.6, 13.4, .085); d = 14.; t = tt(d); motor("gemi", 116., d, egri(d, (0, .3), (6, .6), (13.9, 1.1), (14, 0)), .30, 43.); gumbur("vur", 116., .85, 60, 28, 5.)
    from kopma import N as adet, T0 as anlar
    r = np.random.default_rng(5); A = np.sort(np.asarray(anlar, float)); son = -1.
    for a in A:
        if a < 13.8 and a - son > .16: son = a; kopus("metal", 116. + a, r.uniform(.16, .5), r.uniform(-.8, .8), r.uniform(90, 330), r.uniform(1.6, 2.8))
    for t0, d_, f, g, p, k in ((116.8, 2.6, 88, .34, -.5, .14), (119.0, 3.2, 63, .42, .4, .22), (121.6, 2.4, 141, .30, -.2, .3), (123.6, 3.4, 71, .5, .5, .35), (125.9, 2.8, 190, .34, -.6, .4), (127.2, 2.8, 58, .6, .1, .6)): inilti("metal", t0, d_, f, g, p, k)
    ters("vur", 130., 2.2, .5)
    # j: kabin geriliyor
    oda(130., 12., .24); alarm("ic", 130.5, 11.5, .055); ip("ic", 132.45, 98., 2.6, .42, -.45); ip("ic", 132.46, 147., 1.8, .16, -.4); gumbur("ic", 132.45, .30, 120, 60, .8); [tin("cam", f, t0, .16, p, 1.2, ((1, 1, .22), (1.58, .5, .15), (2.9, .35, .09))) for f, t0, p in ((2790, 132.55, .3), (3020, 133.4, .5), (2480, 134.9, .2), (2650, 137.2, .4), (3300, 138.6, 0))]
    q0 = 130.4
    while q0 < 141.9: u = (q0 - 130) / 12; tik("ic", q0, .22 + .16 * u, 1 + .5 * u, .3); q0 += max(.032, 1. * math.exp(-4.0 * max(0., u - .12)))
    [kalp("kalp", 130.6 + k * .92, .34 + .02 * k) for k in range(12)]; d = 5.2; q = tt(d); ekle("ic", suz(gur(d), "band", [900, 5200]) * np.clip(yavas(d, 26, -.5, 1.), 0, 1) * egri(d, (0, .1), (4.9, 1.), (5.03, 0), (5.2, 0)), 135., .16, .1); tin("ic", 210, 140.04, .5, .1, .5, ((1, 1, .1), (2.3, .5, .05))); d = 12.; t = tt(d); motor("ic", 130., d, egri(d, (0, .2), (11.9, .9), (12, 0)), .20, 41.)
    for t0, d_, f, g in ((133.2, 2.2, 96, .18), (136.0, 2.6, 70, .26), (138.8, 3.0, 84, .34)): inilti("ic", t0, d_, f, g, .2, .3)
    ters("vur", 142., 2.8, .5)
    # k: son yanış, sonra sessizlik
    d = 6.75; motor("gemi", 142., d, egri(d, (0, .9), (2, 1.05), (6.0, 1.25), (6.57, 1.25), (6.62, .0), (6.75, 0)), .62, 52.); ruzgar("gaz", 142., 6.62, 260, 2400, .5, 2.4, .1, .02, .7); gumbur("vur", 142., .8, 70, 30, 4.); inilti("metal", 143.4, 3., 66, .5, -.4, .4); inilti("metal", 145.6, 3., 112, .5, .4, .5); gumbur("vur", 148.6, 1., 92, 26, 5., 2.2, .2)
    d = 3.4; q = tt(d); ekle("ic", (sinus(620 * np.exp(-q / 1.1) + 28, d) * .5 + sinus(1240 * np.exp(-q / 1.0) + 50, d) * .2) * np.exp(-q / 1.2) * ss(0, .03, q), 148.6, .15)
    [kalp("kalp", t0, g) for t0, g in ((150.2, .46), (151.45, .46), (152.75, .44), (154.1, .42), (155.5, .40), (157., .36))]; [nefes("ic", t0, d_, ic, g) for t0, d_, ic, g in ((149.8, 1.4, True, .20), (151.6, 1.7, False, .16), (154.4, 1.5, True, .18), (156.2, 1.9, False, .14))]
    # l: evren bir noktaya iner; en sonda tek bir ses, sonra hiç
    ruzgar("uzay", 158., 15., 300, 1800, .16, .3, 2., 5.); d = 5.6; q = tt(d); ekle("cam", sinus(587.33 * 2 ** (egri(d, (0, 0), (2.5, 0), (5.6, .5)) / 12), d) * egri(d, (0, 0), (2.2, .7), (4.4, .5), (5.52, .08), (5.55, 0), (5.6, 0)), 169.9, .10); [kalp("kalp", t0, g) for t0, g in ((166., .20), (168.2, .16), (170.8, .12))]
    # m: dışarıdan; geminin işareti seyrekleşir, pesleşir
    a, d_, k = 177.2, .85, 0
    while a < 191.3: u = (a - 176) / 15; d = .32 + .5 * u; q = tt(d); f = 1174.7 * 2 ** (-14 * u ** 1.4 / 12); ekle("isaret", sinus(f, d) * zarf(q, d, .02, .5 * d) * (1 - u) ** .8, a, .085, .35 - .3 * u); a += d_; d_ *= 1.24
    ruzgar("uzay", 176.2, 16., 140, 900, .24, .25, 3., 4.)
    # n: göz kapanır
    ruzgar("uzay", 191.5, 11.5, 180, 1100, .20, .3, 2., 5.); gumbur("vur", 200., .55, 56, 36.7, 5.5, 1.4); tin("cam", 2349.3, 201.72, .10, .15, 3.)


def pencereler():
    """b: pencerelerin önünden geçerken duvarın ardından gelenler. Bağlamada filmin ninnisi, çay kaşığı, gülen çocuklar; kamera uzaklaştıkça boğulup kapanır."""
    r = np.random.default_rng(1881); d = 9.; m = int(d * SR); t = tt(d); E = 2 / 7; saz, cam, ses = (np.zeros((m, 2), np.float32) for _ in range(3)); g = lambda k: r.standard_normal(k).astype(np.float32)
    def koy(o, x, t0, pan=0., v=1.):
        i = int(t0 * SR); x = x[:max(0, m - i)]; a = (pan + 1) * math.pi / 4; o[i:i + len(x)] += np.stack([x * math.cos(a), x * math.sin(a)], 1) * v
    def tel(p, s, sert=1.):
        """Tezeneyle çekilen çift tel (Karplus-Strong)."""
        k = int(s * SR); o = np.zeros(k, np.float32)
        for c, v in ((1.0017, .6), (.9984, .6)):
            f = HZ(p) * c; N = int(round(SR / f - .5)); x = np.zeros(k); u = suz(g(N * 2), "low", 2600 + 3400 * sert)[N:]; x[:N] = u; b = max(1, int(N * .13)); x[b:N + b] -= .85 * u; h = np.zeros(N + 2); h[0] = 1; h[N] = h[N + 1] = -.5 * 10 ** (-3 / (f * 1.7)); o += (sg.lfilter([1.], h, x) * v).astype(np.float32)
        q = np.arange(k) / SR; o /= np.abs(o).max() + 1e-6; return (o * np.clip(q / .0012, 0, 1) * (1 - ss(s - .03, s, q))).astype(np.float32)
    # ninninin ilk dört ölçüsü, La telinde; her vuruşta Re dem teli
    for o0, olcu in enumerate((((57, 3), (58, 2), (57, 2)), ((55, 3), (53, 2), (55, 2)), ((57, 3), (57, 2), (60, 2)), ((62, 3), (60, 2), (58, 2)))):
        e = 0
        for p, s in olcu:
            t0 = o0 * 2. + e * E + r.uniform(-.008, .008)
            if e: koy(saz, tel(p + 1 if p != 57 else 58, .06), t0 - .055, 0, .32)          # çarpma
            koy(saz, tel(p, min(1.5, s * E * 1.5)), t0, .05, .62); koy(saz, tel(p - 12, s * E * 1.3, .5), t0 + .004, -.05, .30); koy(saz, tel(50, 1.1, .5), t0 + .009, -.1, .26); koy(saz, tel(62, .8, .7), t0 + .013, .1, .13)
            for j in range(1, s): koy(saz, tel(62 if j % 2 else 57, .34, .6), t0 + j * E + r.uniform(-.006, .006), .1 * (-1) ** j, .15 + .05 * (j == 2))
            e += s
    # mutfak: ince belli bardakta kaşık, sonra tabağa bırakılır
    for j in range(10): q = tt(.5); f = 3150 * (1.06 if j % 2 else 1.) * r.uniform(.985, 1.015); koy(cam, sum(a * np.sin(2 * np.pi * f * k * q) * np.exp(-q / (.5 * s)) for k, a, s in ((1, 1, .20), (1.72, .5, .12), (2.87, .3, .07))).astype(np.float32) * np.clip(q / .001, 0, 1), .55 + j * .165 + r.uniform(-.012, .012), .15, .5 * (.55 + .45 * math.sin(math.pi * (j + 1) / 11)))
    for t0, f, v in ((2.42, 1870, .55), (2.47, 2410, .3)): q = tt(.7); koy(cam, (np.sin(2 * np.pi * f * q) * np.exp(-q / .07) + .5 * np.sin(2 * np.pi * f * 2.3 * q) * np.exp(-q / .04)).astype(np.float32), t0, .3, v)
    # çocuk odası: iki çocuk gülüyor (gırtlak darbesi + çocuk sesi biçimlendiricileri)
    def gul(f0, hece, F):
        o = []
        for j in range(hece):
            s = r.uniform(.082, .105); q = tt(s); hz = f0 * (1.10 - .035 * j) * (1 + .10 * np.sin(np.pi * q / s)) * r.uniform(.97, 1.03); ph = 2 * np.pi * np.cumsum(hz) / SR; x = np.zeros_like(q)
            for k in range(1, 13): fk = float(hz.mean()) * k; x += (k ** -.75 * sum(a / math.sqrt(1 + ((fk - c) / w) ** 2) for c, w, a in F) * np.sin(k * ph)).astype(np.float32)
            z = np.sin(np.pi * q / s) ** .8 * (1. if j < 2 else .9 ** j); o += [x * z + suz(g(len(q)), "band", [900, 4200]) * z * .10, suz(g(int(r.uniform(.045, .07) * SR)), "band", [700, 3800]) * .07 * .9 ** j]
        return np.concatenate(o).astype(np.float32)
    A, I = ((900, 130, 1.), (1650, 170, .55), (3500, 260, .25)), ((480, 90, 1.), (2900, 220, .5), (3700, 280, .3))
    for t0, f0, h, F, pan, v in ((2.55, 415, 6, A, -.55, .34), (3.35, 372, 5, I, -.25, .30), (4.55, 440, 7, I, -.05, .30), (4.95, 385, 5, A, .2, .24)): koy(ses, gul(f0, h, F), t0, pan, v)
    # duvar: tizler kalır içeride; oda yankısı; uzaklaştıkça iyice boğulur
    oda = g(int(.42 * SR) * 2).reshape(-1, 2) * np.exp(-np.arange(int(.42 * SR)) / (.085 * SR))[:, None]; oda = suz(oda, "band", [160, 3000]); oda /= np.sqrt((oda ** 2).sum(0)).mean()
    top = saz * .90 + cam * .24 + ses * .40; top = top + np.stack([sg.fftconvolve(top[:, c], oda[:, c])[:m] for c in (0, 1)], 1) * .55; yk = suz(top, "low", 1500, 3) * .85 + top * .17; uz = suz(top, "low", 520, 3) * .9; u = ss(4.6, 7.2, t)[:, None]; return ((yk * (1 - u) + uz * u) * egri(d, (0, .0), (.35, .35), (1.2, .9), (3., 1.), (5., .85), (6.6, .35), (8.6, 0), (9, 0))[:, None]).astype(np.float32)


def ney_yaz():
    ney([(69, 2.3, .55), (70, .45, .6), (69, 1.3, .6), (67, 1.1, .42)], 2.6, .40); ney([(65, .9, .5), (67, .55, .58), (69, 2.6, .66)], 7.7, .40); ney([(74, 1.5, .72), (72, .5, .64), (70, .5, .6), (69, 2.2, .5)], 13.6, .40)
    ney([(74, 2.2, .42), (72, .5, .4), (69, 2.6, .36)], 48.6, .32); ney([(57, 2.0, .60), (58, .6, .62), (57, 2.3, .5)], 150.6, .46); ney([(55, .9, .5), (53, .6, .5), (51, 1.9, .42)], 155.3, .44)
    ney([(74, 3.8, .40), (72, .6, .4), (70, 3.2, .34)], 160.4, .24); ney([(67, 1.0, .55), (65, .6, .55), (63, 1.3, .5)], 193.2, .44); ney([(65, .75, .5), (63, 1.2, .5), (62, 4.4, .46)], 196.6, .44)


def yanki(x, sn=4.2, on=.024, parlak=5200, tohum=1):
    """Büyük bir salon: yayılan gürültü kuyruğu; tizler önce söner."""
    r = np.random.default_rng(tohum); m = int(sn * SR); t = np.arange(m) / SR; ir = np.zeros((m, 2))
    for lo, hi, k in ((40, 250, 1.05), (250, 1200, 1.), (1200, 4000, .72), (4000, 9000, .42)): w = sg.sosfilt(sg.butter(2, [lo, hi], "band", fs=SR, output="sos"), r.standard_normal((m, 2)), axis=0); ir += w * (np.exp(-t * 6.9 / (sn * k)))[:, None] * (1. if hi < 4000 else .55)
    ir *= (1 - np.exp(-t / .02))[:, None]; o = int(on * SR); ir = np.concatenate([np.zeros((o, 2)), ir])[:m]
    for k in range(9): i = int(r.uniform(.009, .07) * SR); ir[i, k % 2] += r.uniform(.3, .8) * (.9 - .07 * k) * 6
    ir /= np.sqrt((ir ** 2).sum(0)).mean(); y = np.zeros(x.shape, np.float32)
    for c in (0, 1):
        for i in range(0, len(x), 20 * SR): q = sg.fftconvolve(x[i:i + 20 * SR, c], ir[:, c]); j = min(len(q), len(x) - i); y[i:i + j, c] += q[:j]      # 20 sn'lik parçalar: uzun filmde de az bellek
    return y


KAZANC = dict(ney=1.15, dip=.80, uzay=1.4, vur=.62, cam=1.5, gemi=.42, ic=1.0, gaz=1.5, nehir=1.0, metal=1.5, kalp=1.0, isaret=1.5)          # çalgı grupları arası denge
ISLAK = dict(yayli=.34, koro=.50, nefesli=.36, arp=.44, vurmali=.30, kutu=.50, ney=.62, vur=.22, cam=.70, uzay=.2, metal=.40, isaret=.8, nehir=.15)


def main():
    stem, cik = sys.argv[1:3]; efektler(); ney_yaz(); ekle("pencere", pencereler(), T["b"], .50); gumbur("vur", T["b"] + 9.7, .42, 58, 29, 5.5); hedef = dict(yayli=.110, koro=.085, nefesli=.066, arp=.055, vurmali=.085, kutu=.050)
    for ad in hedef:
        P = [f for f in sorted(os.listdir(stem)) if f.startswith(ad + "_") and f.endswith(".wav")]; x = np.zeros((n, 2), np.float32)
        for f in P: a, _ = sf.read(f"{stem}/{f}", dtype="float32"); m = min(n, len(a)); x[:m] += a[:m]
        e = np.sqrt(sg.fftconvolve((x ** 2).mean(1), np.ones(SR * 2) / (SR * 2), "same").clip(0)); x *= hedef[ad] / np.percentile(e[e > 1e-5], 90); ekle(ad, x, 0.)
    o = KURU + yanki(suz(YAS, "high", 110)) * .95; o = suz(o, "high", 24); so = np.interp(np.arange(n) / SR, [0, .4, 175.42, 175.55, 176.1, 176.4, FILM + KUYRUK - 1.2, FILM + KUYRUK - .05], [0, 1, 1, 0, 0, 1, 1, 0]).astype(np.float32); o *= so[:, None]                 # ufkun içi: mutlak sessizlik
    # nazik toplam sıkıştırma ve tavan
    e = np.maximum(np.abs(o).max(1), 1e-6); w = int(.012 * SR); e = np.sqrt(sg.fftconvolve(e ** 2, np.ones(w) / w, "same").clip(1e-12)); db = 20 * np.log10(e); g = -np.maximum(db + 17, 0) * .30; b = math.exp(-1 / (.18 * SR)); g = -sg.lfilter([1 - b], [1, -b], -g); o *= (10 ** (g / 20)).astype(np.float32)[:, None]
    import pyloudnorm as pyln
    L = pyln.Meter(SR).integrated_loudness(o.astype(np.float64)); o *= 10 ** ((-15.0 - L) / 20); o = np.where(np.abs(o) > .72, np.sign(o) * (.72 + .25 * np.tanh((np.abs(o) - .72) / .25)), o); sf.write(cik, o.astype(np.float32), SR, subtype="PCM_24"); print(f"kazanç {10 ** ((-15.0 - L) / 20):.3f}, süre {n / SR:.1f} sn, yükseklik {pyln.Meter(SR).integrated_loudness(o.astype(np.float64)):.1f} LUFS, tepe {np.abs(o).max():.3f}")


if __name__ == "__main__": main()
