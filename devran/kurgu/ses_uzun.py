"""Uzun filmin sesi: verilen müzik (kurgunun saati odur) + geminin, evin ve deliğin sesleri. Eski çekimlerin efektleri ilk filmin kanallarından alınır, yenileri burada üretilir.

python ses_uzun.py --muzik muzik.wav --efekt efekt.npz --cikti film.wav
"""
import argparse, math, os, sys
import numpy as np, soundfile as sf
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [YER, os.path.join(YER, "..", "blender")]
import ses as Z, uzun as U, fener, iletiler, saatler
from ses import SR, tt, suz, gur, pembe, sinus, zarf, ss, egri, yavas, ekle, ruzgar, gumbur, ters, tin, tik, kus, kalp, inilti, motor, nefes
SON = U.KESIM[-1]["b"]; Z.n = int((SON + 2.) * SR); Z.KURU = np.zeros((Z.n, 2), np.float32); Z.YAS = np.zeros((Z.n, 2), np.float32); Z.sus = lambda i, m: 1.; r = np.random.default_rng(77)
B = {b["ad"]: b for b in U.KESIM}


def an(ad, q):
    """Kaynağın q. saniyesi filmde ne zaman görünür?"""
    b = B[ad]
    if not isinstance(b["hiz"], (list, tuple)): return b["a"] + (q - b["bas"]) / b["hiz"]
    m = round((b["b"] - b["a"]) * 24); X = [U.konum(b, i) / 24 for i in range(m)]; return b["a"] + float(np.interp(q, X, np.arange(m) / 24))


def muzik(y):
    """0-526 sn olduğu gibi; ardından açılış motifi geri döner ve söner. Kısık yerler hafifçe yükseltilir ki telefonda da duyulsun."""
    x, sr = sf.read(y, dtype="float32"); assert sr == SR; m = np.zeros((Z.n, 2), np.float32); a = int(528.2 * SR); m[:a] = x[:a]; m[a - int(1.6 * SR):a] *= np.linspace(1, 0, int(1.6 * SR), dtype=np.float32)[:, None] ** 1.5; b = int(526.6 * SR); k = min(Z.n - b, int(41 * SR)); w = x[:k].copy(); w[:int(.8 * SR)] *= np.linspace(0, 1, int(.8 * SR), dtype=np.float32)[:, None]; m[b:b + k] += w; t = np.arange(Z.n) / SR; m *= (1 - ss(SON - 5.5, SON - .2, t))[:, None]
    h = SR // 10; e = np.sqrt((m[:len(m) // h * h] ** 2).mean(1).reshape(-1, h).mean(1) + 1e-9); e = np.convolve(np.pad(e, 15, mode="edge"), np.hanning(31) / np.hanning(31).sum(), "valid"); d = 20 * np.log10(e); g = np.clip((-17 - d) * .42, 0, 9.5); g = np.convolve(np.pad(g, 12, mode="edge"), np.ones(25) / 25, "valid"); g = np.interp(np.arange(Z.n) / h, np.arange(len(g)) + .5, g); return (m * (10 ** (g / 20))[:, None]).astype(np.float32), np.interp(np.arange(Z.n) / h, np.arange(len(d)) + .5, d)


def eski(E, ad, kanallar, g=1., giris=.25, cikis=.25, kay=None):
    """İlk filmin efekt kanallarından bir çekimin sesi, yeni yerine."""
    b = B[ad]; t0 = Z.T[kay or b["kay"]] + b["bas"]; d = b["b"] - b["a"]; i = int(t0 * SR); m = int(d * SR); v = sum(E[k][i:i + m] for k in kanallar); q = np.arange(len(v)) / SR; v = v * (ss(0, giris, q) * (1 - ss(d - cikis, d, q)))[:, None]; j = int(b["a"] * SR); Z.KURU[j:j + len(v)] += v * g; Z.YAS[j:j + len(v)] += v * g * .10


def cirpi(t0, d, g=.03):
    """Gece böcekleri: birkaç ayrı ses, kendi vuruşunda."""
    for f, hz, p, v in ((4180, 2.1, -.7, 1.), (4420, 1.63, .6, .8), (3890, 1.27, .15, .5), (4650, 2.6, -.2, .35)):
        t = tt(d); vur = (np.sin(2 * np.pi * hz * t + f) > .1).astype(np.float32); vur = suz(vur, "low", 40); tr = .5 + .5 * np.sin(2 * np.pi * 31 * t + hz); ekle("ic", np.sin(2 * np.pi * f * t + 1.5 * np.sin(2 * np.pi * 7 * t)).astype(np.float32) * vur * tr * zarf(t, d, 2.5, 2.) * (.7 + .3 * yavas(d, .3, 0, 1)), t0, g * v, p)


def sinyal(f, d=.55, son=.35): q = tt(d + son); return ((np.sin(2 * np.pi * f * q) + .35 * np.sin(2 * np.pi * 2 * f * q) + .12 * np.sin(2 * np.pi * 3.01 * f * q)) * np.clip(q / .006, 0, 1) * np.exp(-q / (d * .45))).astype(np.float32)


def gul(f0, hece, F):
    """Uzaktan gelen çocuk gülüşü."""
    o = []
    for j in range(hece):
        s = r.uniform(.082, .105); q = tt(s); hz = f0 * (1.10 - .035 * j) * (1 + .10 * np.sin(np.pi * q / s)) * r.uniform(.97, 1.03); ph = 2 * np.pi * np.cumsum(hz) / SR; x = np.zeros_like(q)
        for k in range(1, 13): fk = float(hz.mean()) * k; x += (k ** -.75 * sum(a / math.sqrt(1 + ((fk - c) / w) ** 2) for c, w, a in F) * np.sin(k * ph)).astype(np.float32)
        z = np.sin(np.pi * q / s) ** .8 * (1. if j < 2 else .9 ** j); o += [x * z + suz(gur(s), "band", [900, 4200])[:len(q)] * z * .10, suz(gur(r.uniform(.045, .07)), "band", [700, 3800]) * .07 * .9 ** j]
    return np.concatenate(o).astype(np.float32)


def efektler(E):
    A_, I_ = ((900, 130, 1.), (1650, 170, .55), (3500, 260, .25)), ((480, 90, 1.), (2900, 220, .5), (3700, 280, .3))
    # ev: gece böcekleri, hafif rüzgâr; giden geminin sesi görüntüsünden geç gelir
    cirpi(0., 23.5, .020); ruzgar("uzay", 0., 23., 160, 900, .20, .25, 3., 3.); d = 7.4; t = tt(d); ekle("vur", suz(pembe(d), "low", 210) * (zarf(t, d, 2.4, 3.4) * (.75 + .25 * yavas(d, 6)))[:, None], an("ev1", 14.6) + 1.3, .55)
    # Dünya: telsizin uzak hışırtısı, sonra gün doğumu
    d = 20.; t = tt(d); w = suz(gur(d), "band", [900, 2600]) * np.clip(yavas(d, 3., -.7, 1.), 0, 1); ekle("isaret", w * zarf(t, d, 3., 6.), 23., .018, .3); [ekle("isaret", sinyal(1046.5, .07, .1), 25. + k * 2.6, .03, .4) for k in range(5)]; ruzgar("uzay", 22.5, 21., 70, 420, .32, .2, 3., 2.5); ters("vur", an("dn", 16.6), 4.2, .10, 400, 5200)
    # gemi: gövde, pencereler, bahçe
    eski(E, "b", ("gemi", "vur"), .55); [ekle("ic", suz(gul(f, h, F), "low", 1500), B["b"]["a"] + q, .10 * v, p) for q, f, h, F, p, v in ((2.6, 415, 6, A_, -.5, 1.), (3.5, 372, 5, I_, -.2, .9), (4.8, 440, 7, I_, .1, .8))]
    a = B["x"]["a"]; d = 13.1; t = tt(d); ekle("ic", suz(pembe(d), "band", [400, 2600]) * (zarf(t, d, .4, .6) * (.6 + .4 * yavas(d, 5, 0, 1)))[:, None], a, .05); [kus("ic", a + q, .05, r.uniform(-.8, .8)) for q in np.sort(r.uniform(.3, 12.3, 17))]; [ekle("ic", gul(f, h, F), a + q, .085, p) for q, f, h, F, p in ((3.0, 430, 6, A_, .35), (5.1, 392, 5, I_, .5), (8.3, 450, 8, A_, .2), (10.4, 405, 5, I_, -.1))]
    for j in range(14): t0 = a + .35 + j * .66; q = tt(.2); ekle("ic", suz(gur(.2), "band", [160, 1100]) * np.exp(-q / .028) * np.clip(q / .003, 0, 1), t0, .045, -.05 * (-1) ** j)      # adımlar
    for bas, m in ((2.2, 9), (7.1, 7)):
        for j in range(m): tin("ic", 3150 * (1.06 if j % 2 else 1.) * r.uniform(.985, 1.015), a + bas + j * .172 + r.uniform(-.012, .012), .06, -.45, .5, ((1, 1, .20), (1.72, .5, .12), (2.87, .3, .07)))
    a = B["v"]["a"]; d = 11.2; t = tt(d); motor("gemi", a, d, zarf(t, d, 2., 3.) * (.35 + .65 * np.exp(-((t - 4.6) / 2.2) ** 2)), .22, 41.); ruzgar("uzay", a, d, 120, 900, .30, .4, 2., 2.)
    eski(E, "a", ("uzay",), .7); eski(E, "c", ("gemi", "uzay"), .7); a = B["yp"]["a"]; d = 11.7; t = tt(d); oda = lambda a, d, g: ekle("ic", (suz(pembe(d), "low", 800) * .4 + (.10 * sinus(110, d) + .05 * sinus(220, d, 1))[:, None]) * zarf(tt(d), d, .4, .4)[:, None], a, g); oda(a, d, .20)
    # başlık: dönerek gelir, 135. saniyede yerine oturur
    ters("vur", 135., 5.2, .30, 200, 3800); gumbur("vur", 135., 1.0, 58, 27, 7.5); gumbur("vur", 122.3, .5, 60, 30, 5.)
    # ikinci perde
    oda(B["g"]["a"], 16.8, .22); [tik("ic", B["g"]["a"] + .5 + k, .15, 1., -.35) for k in range(16)]; [tin("cam", f, an("g", q), g, p, 1.4, ((1, 1, .22), (1.58, .5, .15), (2.9, .35, .09), (4.4, .2, .05))) for q, f, g, p in ((3.35, 2637, .13, .35), (3.62, 3136, .07, .4), (8.9, 2349, .11, -.2), (11.4, 2794, .07, -.5))]
    gumbur("vur", B["d"]["a"], .5, 56, 27, 7.); ruzgar("uzay", B["d"]["a"], 11., 110, 640, .30, .25, 1., 2.); eski(E, "e", ("ic", "gemi", "vur"), .55); oda(B["yd"]["a"], 11.2, .24); inilti("gemi", 186.4, 3.4, 58, .16, -.3, .10, 1.4); inilti("gemi", 190.2, 2.4, 71, .10, .4, .08, 1.2)
    a = B["u"]["a"]; d = 9.4; t = tt(d); motor("gemi", a, d, zarf(t, d, .5, 1.) * (.5 + .7 * np.exp(-((t - 5.2) / 1.8) ** 2)), .30, 44.); ruzgar("gaz", a + 2.2, 6., 240, 2400, .20, 1.5, 2.6, 2.4, .7); a = B["w"]["a"]; ruzgar("uzay", a, 9.4, 90, 520, .36, .3, 1., 1.); gumbur("vur", a + 4.6, .5, 52, 28, 6.)
    eski(E, "f", ("gemi", "gaz", "vur"), .46); a = B["q"]["a"]; ruzgar("gaz", a, 18.2, 120, 1500, .50, .8, 2.5, 1.5, .6); ruzgar("gaz", a, 18.2, 900, 5200, .10, 1.6, 3., 1.5); gumbur("vur", 233.4, .9, 60, 27, 7.); ters("vur", 233.4, 4.2, .22, 160, 2600)
    # iletiler: her satırda aynı iki nota, gittikçe sıklaşır
    a = B["il"]["a"]; oda(a, 21.7, .16)
    for i, (t0, _, m) in enumerate(iletiler.ILETI):
        g = .075 if i < 5 else .06; [ekle("isaret", sinyal(f, .16, .4), a + t0 + j * .11, g * v, p) for j, (f, v, p) in enumerate(((880., 1., -.1), (1318.5, .8, .1)))] if i < 9 or i % 2 == 0 else None
        if i <= 5: [tik("ic", a + t0 + .12 + k / 21, .035 * r.uniform(.6, 1.), r.uniform(1.6, 2.2), -.2) for k in range(len(m))]
    # saatler: GEMİ her saniye bir vurur; EV hızlanır, tıkırtı bir vızıltıya, vızıltı bir uğultuya karışır
    a = B["st"]["a"]; bas = B["st"]["bas"]; d = 19.5; [tik("ic", a + k + .1, .26 * (1 - ss(12., 15., k)), .82, -.55) for k in range(16)]; X = np.arange(0, 20., 1 / 2000); Y = np.array([saatler.tur(x) for x in X[::40]]); Y = np.interp(X, X[::40], Y) * 20; k_ = np.flatnonzero(np.diff(np.floor(Y)) > 0); son = -1.
    for k in k_:
        x = X[k]
        if x < bas or x - son < .028: continue
        son = x; h = 1 / max(X[min(k + 1, len(X) - 1)] - X[k], 1e-3); tik("ic", a + x - bas, .22 * (1 - .75 * float(ss(9.5, 13., x))), 1.12 + .5 * float(ss(4., 13., x)), .55)
    t = tt(d); hz = np.interp(t + bas, [0, 9, 12, 15.5, 20], [30, 55, 110, 220, 220]); v = ss(9.2, 14.5, t + bas) * (1 - ss(18.2, 19.5, t)); ekle("gaz", ((sinus(hz, d) * .5 + sinus(hz * 2.003, d) * .25 + sinus(hz * 3.01, d) * .10) * (1 + .3 * np.sin(2 * np.pi * np.interp(t, [0, 10, 19], [.5, 3., 6.]) * t)))[:, None] * v[:, None] + suz(gur(d, True), "band", [500, 3800]) * v[:, None] * .16, a, .16)
    # yıllar: gün geçtikçe hızlanan rüzgâr; sonra lamba söner
    a = B["ev2"]["a"]; d = 20.6; t = tt(d); g_ = .42 * t + .0052 * t ** 3; ruz = suz(gur(d, True), "band", [260, 2400]) * ((.25 + .75 * np.sin(np.pi * (g_ % 1.)) ** 2) * egri(d, (0, .15), (9, .45), (16, .9), (20., 1.), (20.6, 0)))[:, None]; ekle("gaz", ruz, a, .17); tik("ic", a + 20.35, .55, .6, .15); ekle("ic", suz(gur(.12), "band", [900, 4200]) * np.exp(-tt(.12) / .02), a + 20.35, .10, .15); ruzgar("uzay", a + 20.6, 9.2, 160, 760, .24, .2, 1.5, 3.)
    # nehir ve iniş
    eski(E, "h", ("nehir", "vur"), .55, .8, .6); a = B["r"]["a"]; ruzgar("nehir", a, 15., 170, 2300, .42, .6, 1.2, .5); ruzgar("nehir", a, 15., 60, 260, .5, .4, 2., .5); ters("vur", an("r", 15.8), 3.4, .22, 120, 1800)
    # fener: her yanışı bir öncekinden geç ve pes gelir
    a = B["s"]["a"]; ruzgar("uzay", a, 15., 90, 520, .34, .25, 1.5, 1.5)
    for i, q in enumerate(fener.YANIS): k = fener.kizil(q); ar = (fener.YANIS[i + 1] - q) if i + 1 < len(fener.YANIS) else 4.; ekle("isaret", sinyal(1318.5 * k ** 1.25, .22 + .30 * ar, .3 + .5 * ar), an("s", q), .17 * (.35 + .65 * k), .25 - .25 * (1 - k)); ekle("isaret", sinyal(1318.5 * k ** 1.25, .2 + .3 * ar, .4), an("s", q) + .21, .045 * k, -.5)
    eski(E, "i", ("gemi", "vur", "metal", "gaz"), .62, .1, .12)
    # dördüncü perde
    eski(E, "j", ("ic", "cam", "kalp"), .62); eski(E, "k", ("gemi", "gaz", "vur", "metal"), .30, .1, .4); eski(E, "k", ("ic", "kalp"), .60, .1, .4); eski(E, "l", ("uzay", "kalp"), .9)
    a = B["p"]["a"]; ruzgar("gaz", a, 12.6, 90, 1300, .50, .7, 1., 3.); gumbur("vur", an("p", 11.4), .9, 54, 25, 7.)
    a = B["t"]["a"]; [kalp("kalp", a + k * 1.18, .30) for k in range(9)]; nefes("ic", an("t", 10.2), 1.5, True, .15); nefes("ic", an("t", 11.8), 2.2, False, .13); d = 20.; t = tt(d); ruzgar("nehir", a + 11.4, 20.3, 200, 3200, .36, .7, 4., 1.2); ekle("gaz", (sinus(egri(d, (0, 55), (8, 82.4), (20, 110)), d) * .6 + sinus(egri(d, (0, 110), (8, 164.8), (20, 220)), d) * .3) * zarf(t, d, 6., 1.), a + 11.6, .08)
    a = B["y"]["a"]; ruzgar("cam", a, 14.9, 1400, 6200, .10, .9, 3., 1.5); ruzgar("gaz", a, 14.9, 90, 700, .34, .4, 2., 1.)
    # her şey döner: her kesmede bir vuruş, sıklaştıkça tek bir uğultuya karışır
    for b in U.KESIM:
        if b["ad"][0] == "n" and len(b["ad"]) == 2: gumbur("vur", b["a"], .55, 64, 34, 3.2, 1.2)
        if b["ad"][0] == "m" and len(b["ad"]) == 3: s = b["b"] - b["a"]; q = tt(min(.30, s * 1.4)); ekle("vur", suz(gur(len(q) / SR)[:len(q)], "band", [140, 2400]) * np.exp(-q / (.022 + .05 * s)) + sinus(92, len(q) / SR)[:len(q)] * np.exp(-q / .05) * .8, b["a"], .20 if s > .3 else .13, .5 * math.sin(b["a"] * 9))
    ters("vur", 523.12, 9., .34, 140, 5200)
    # sonunda ev: işaret uzaklaşır, lamba yeniden yanar
    eski(E, "m", ("isaret", "uzay"), .9); a = B["ev3"]["a"]; cirpi(a, 17., .020); ruzgar("uzay", a, 17., 160, 800, .20, .2, 2.5, 4.); tik("ic", a + 3.2, .55, .85, .15); ekle("ic", suz(gur(.10), "band", [1200, 5200]) * np.exp(-tt(.10) / .016), a + 3.2, .10, .15)


def usta(x):
    """Tepe sınırlayıcı: 4x örneklenmiş tepe -1 dB'yi geçmez."""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    from scipy.signal import resample_poly
    p = np.zeros(len(x), np.float32)
    for c in (0, 1):
        for i in range(0, len(x), SR * 20): s = x[max(0, i - 64):i + SR * 20 + 64, c]; u = np.abs(resample_poly(s, 4, 1)).reshape(-1, 4).max(1)[(i - max(0, i - 64)):][:min(SR * 20, len(x) - i)]; p[i:i + len(u)] = np.maximum(p[i:i + len(u)], u)
    g = np.minimum(1., .885 / np.maximum(p, 1e-6)); w = int(.005 * SR); g = -maximum_filter1d(-g, 2 * w + 1); g = uniform_filter1d(g, 2 * w + 1); return x * g[:, None]


def main():
    import pyloudnorm as pyln
    p = argparse.ArgumentParser(); p.add_argument("--muzik", required=True); p.add_argument("--efekt", required=True); p.add_argument("--cikti", required=True); p.add_argument("--efektler", default=""); p.add_argument("--guc", type=float, default=1.); A = p.parse_args()
    M, d = muzik(A.muzik); print("müzik", flush=True); efektler(np.load(A.efekt)); print("efekt", flush=True); F = Z.KURU + Z.yanki(suz(Z.YAS, "high", 90), 3.4, .02, 5600, 4)[:Z.n] * .8; F = suz(F, "high", 28); kis = 10 ** (-np.clip((d + 24) * .45, 0, 6.5) / 20); F = F * kis[:, None].astype(np.float32) * A.guc; x = M + F
    if A.efektler: sf.write(A.efektler, np.clip(F[:int(SON * SR)], -1, 1), SR, subtype="PCM_16")
    m = pyln.Meter(SR); L = m.integrated_loudness(x[:int(SON * SR)].astype(np.float64)); g = 10 ** ((-15. - L) / 20); print("yükseklik %.1f LUFS, kazanç %.1f dB; efekt %.1f, müzik %.1f" % (L, 20 * math.log10(g), m.integrated_loudness(F.astype(np.float64)), m.integrated_loudness(M.astype(np.float64))), flush=True)
    x = usta(x * g)[:int(SON * SR)]; x[-int(.05 * SR):] *= np.linspace(1, 0, int(.05 * SR))[:, None]; sf.write(A.cikti, x, SR, subtype="PCM_24"); print("son %.1f LUFS" % m.integrated_loudness(x.astype(np.float64)), "tepe %.2f" % np.abs(x).max(), A.cikti)


if __name__ == "__main__": main()
