"""Çekim listesi. Her çekim, saniye cinsinden t için sahnenin tam durumunu verir.

Kara delik tarafı M biriminde (G = c = M = 1), gemi tarafı metre biriminde yaşar. İkisini Rwb dönüşümü bağlar:
v_delik = Rwb @ v_blender. Gemi ile kamera yan yanayken kara delik için ikisi aynı noktadadır.
"""
import math
import numpy as np

FPS = 24
GENISLIK, YUKSEKLIK = 1920, 804
DISK = dict(spin=.90, rin=2.9, rout=19.0, dens=.95, pB=1.8, emis=3.0, contrast=1.75, yarik=1.7, hr=.017, flare=.15, ncell=6, kcell=5, spiral=8,
            tin=8600, pT=.85, gsh=1.45, beam=1.8, dust=1.1, stars=.5, sky=.05, age0=-32.0, yumusak=1.)
IZGARA = dict(gdepth=9.0, gcell=2 * math.pi / 60, gwidth=.095, gz0=-1.2, gtwist=3.0, gopac=0.0, gcol=(.22, .72, 1.0), gcol2=(1.0, .42, .12))


def yay(x):
    x = min(1., max(0., x)); return x * x * x * (x * (6 * x - 15) + 10)
def ara(a, b, x): return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * x
def yol(t, *k):
    """(zaman, değer) anahtarları arasında yumuşak eğri (Catmull-Rom)."""
    T = [a for a, _ in k]; V = [np.asarray(b, float) for _, b in k]; t = min(max(t, T[0]), T[-1]); i = max(0, min(len(T) - 2, int(np.searchsorted(T, t, side="right")) - 1))
    m = lambda j: (V[min(j + 1, len(V) - 1)] - V[max(j - 1, 0)]) / (T[min(j + 1, len(T) - 1)] - T[max(j - 1, 0)])
    h = T[i + 1] - T[i]; u = (t - T[i]) / h
    return (2 * u**3 - 3 * u**2 + 1) * V[i] + (u**3 - 2 * u**2 + u) * h * m(i) + (-2 * u**3 + 3 * u**2) * V[i + 1] + (u**3 - u**2) * h * m(i + 1)
def birim(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def yorunge(r, i, az=180.):
    i, az = math.radians(i), math.radians(az); return np.array([r * math.cos(i) * math.cos(az), r * math.cos(i) * math.sin(az), r * math.sin(i)])
def bak(p, hedef, yukari=(0, 0, 1), yuvarlan=0.):
    f = birim(np.asarray(hedef, float) - np.asarray(p, float)); r = birim(np.cross(f, yukari)); u = np.cross(r, f); c, s = math.cos(yuvarlan), math.sin(yuvarlan)
    return np.array([c * r + s * u, c * u - s * r, f])          # satırlar: sağ, yukarı, ileri
def donus(yaw=0, pitch=0, roll=0):
    """Gemi yönelimi: önce yuvarlanma (X), sonra yunuslama (Y, + burun aşağı), sonra sapma (Z)."""
    a, b, c = map(math.radians, (yaw, pitch, roll)); ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    return np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]]) @ np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]]) @ np.array([[1, 0, 0], [0, cc, -sc], [0, sc, cc]])
def titre(t, hiz=1., n=0):
    s = 0.
    for k, (f, a) in enumerate(((1.3, 1.), (2.9, .55), (6.1, .3), (11.3, .16))): s += a * math.sin(2 * math.pi * f * hiz * t + 1.7 * k + 2.3 * n + 5.1 * n * k)
    return s / 1.6
def tanj(mm): return 18. / mm
def cakar(t, T=1.35, faz=.4):
    """Beyaz çakar: çift kısa parlama."""
    x = (t - faz) % T; return max(math.exp(-((x - .03) / .022)**2), .75 * math.exp(-((x - .19) / .022)**2))

def esle(d_b, yukari_b, G, yuv=0.):
    """Blender'daki d_b yönünü deliğin merkezine, yukari_b yönünü diskin eksenine götüren dönüşüm."""
    d_b = birim(d_b); u = np.asarray(yukari_b, float); u = birim(u - d_b * np.dot(u, d_b)); w = np.cross(d_b, u); c, s = math.cos(yuv), math.sin(yuv); u = c * u + s * w
    d = birim(-np.asarray(G)); z = birim(np.array([0, 0, 1.]) - d[2] * d); return np.array([d, z, np.cross(d, z)]).T @ np.array([d_b, u, np.cross(d_b, u)])


def c1(t, D):
    """Zifir: uzaktan ilk bakış."""
    q = t / D; r = 62 - 9 * q; G = yorunge(r, 2.4 + 2.2 * yay(q), 183.5 - 6.5 * q); ax = bak(G, ara((0, 7.4, 1.9), (0, 6.2, 1.5), yay(q)), yuvarlan=-.10 + .03 * q)
    f, rgt, up = ax[2], ax[0], ax[1]; d = 130 + 330 * (q ** .9); p = f * d + rgt * (-.215 + .285 * yay(q * .92)) * d + up * (-.078 + .062 * yay(q)) * d
    ileri = birim(ara(f, birim(-G), .55) + .10 * rgt); R = np.array([ileri, birim(np.cross((0, 0, 1), ileri)), np.cross(ileri, birim(np.cross((0, 0, 1), ileri)))]).T
    return dict(G=G, ax=ax, kam=(0, 0, 0), mm=18 / math.tan(math.radians(20)), gemi=p, R=R @ donus(0, 0, 8 * math.sin(.5 * t)), isik=20., zaman=2.0 * t, poz=.95, guc=9., cak=cakar(t), envher=12)


def c2(t, D):
    """Yelkovan: gemiyi arkadan geçip kara deliğe dönen kamera."""
    q = t / D; G = yorunge(24.5 - 5.5 * q, 10.5 - 1.5 * q, 180)
    k = yol(q, (0, (-24, 22, 10.5)), (.5, (-35, 11, 8.2)), (1, (-39, 1.5, 6.4))); h = yol(q, (0, (3, 2.0, 1.0)), (.5, (6, -2.0, 1.4)), (1, (9, -1.2, 2.1)))
    return dict(G=G, kam=k, hedef=h, yuv=.05 - .07 * q, mm=29 + 1.5 * q, gemi=(0, .25 * titre(t, .10), .18 * titre(t, .09, 1)), R=donus(.8 * titre(t, .08, 2), 1.2, -7 + 9 * yay(q) + .6 * titre(t, .12, 3)), isik=14.5, zaman=1.6 * t + 4, poz=1.0, guc=5 + .5 * titre(t, 2.1), cak=cakar(t), envher=4)


def c3(t, D):
    """Kokpit: diskin ışığı gövdeyi yalar, yansıması camların üzerinden kayar."""
    q = t / D; G = yorunge(12.6 - .8 * q, 15, 180)
    k = yol(q, (0, (16.4, -7.2, 3.1)), (1, (14.9, -5.2, 3.5))); h = ara((8.1, .15, .95), (8.0, .1, 1.05), q)
    V = birim(k - np.array([8.5, -.4, 1.55])); N = birim(ara((.53, -.30, .79), (.56, -.10, .82), q)); d_b = birim(2 * np.dot(N, V) * N - V)      # camda delik görünsün diye gemiyi döndür
    return dict(G=G, Rwb=esle(d_b, np.cross(d_b, (1, .2, 0)), G, C3_YUV), kam=k, hedef=h, yuv=.03, mm=44, gemi=(0, 0, 0), R=donus(0, 0, .5 * titre(t, .1)), isik=5.0, yansi=1.7, zaman=1.3 * t + 9, poz=1.0, guc=5., cak=cakar(t, faz=.1), envher=2, envw=1536, spp=.9)
C3_YUV = 3.64


def cv(t, D):
    """Vizör: kara delik pilotun yüzünün yerinde."""
    q = t / D; G = yorunge(10.4 - 1.9 * q, 13, 180); h = np.array([.03, .0, -.004]); k = yol(q, (0, (.90, -.17, .060)), (1, (.715, -.045, .034)))
    return dict(G=G, Rwb=esle((1, .26 - .20 * q, .10), (0, 0, 1), G, .20 - .12 * q), kam=k, hedef=h, yuv=-.035 + .03 * q, mm=52, gemi=(0, 0, 0), R=np.eye(3), isik=5.2, yansi=1.25, zaman=1.35 * t + 13, poz=1.0, guc=0., cak=0., envher=1, envw=1792, envspp=2, spp=.8, ic=True, odak=float(np.linalg.norm(k - np.array([.13, 0, 0]))), fstop=3.2)


def c4(t, D):
    """Uzay-zaman: disk söner, ızgara belirir, gemi huniye doğru süzülür."""
    q = t / D; O = 15.; m = yay((t - .3) / 7.5); r = 47 - 12 * yay(q); G = yorunge(r, 15 + 23 * m - 4 * yay((t - 9.) / 5.5), 196 - 27 * q); ax = bak(G, (0, 0, -1.2 - 1.6 * m), yuvarlan=.05 - .08 * q); a = yay((t - .5) / 2.8)
    x = max(0., (t - 2.2) / (D - 2.2)); u = .02 + .98 * x ** 1.10
    def P(u): rr = 15.0 * max(0., 1 - u) ** .91 + 2.65 * u; ph = math.radians(105 + 126 * u + 116 * u ** 2.25); z = IZGARA["gz0"] + .5 * IZGARA["gdepth"] * math.log(1 - 1.436 / rr); return np.array([rr * math.cos(ph), rr * math.sin(ph), z + .42])
    p, p2 = P(u), P(u + 1e-3); il = birim(p2 - p); sol = birim(np.cross((0, 0, 1), il)); R = np.array([il, sol, np.cross(il, sol)]).T
    iz = [P(y) for y in np.linspace(max(0, u - .55), u, 60)]
    g = dict(IZGARA, grid=1.15 * a, grmax=3 + 72 * yay((t - .3) / 4.2), gflow=-.42 * t, gopac=.62 * a)
    return dict(G=G, ax=ax, kam=G * O, mm=18 / math.tan(math.radians(27)), gemi=p * O, R=R @ donus(0, 0, -16), isik=26., zaman=1.4 * t + 2, poz=1.0, guc=9., cak=cakar(t), envher=12, zif=dict(g, emis=3.0 - 2.72 * a, dens=.95 - .84 * a, sky=.05 - .02 * a), iz=[x * O for x in iz], izguc=a, dolgu=((.030, .036, .044), birim(G - p) + np.array([0, 0, .9])))


def c5(t, D):
    """Dalış: karanlık büyür."""
    q = t / D; r = 15.5 - 12.2 * (q ** 1.35); G = yorunge(r, 21 + 17 * q, 180 - 14 * q); d = birim(-G); yaw = math.degrees(math.atan2(d[1], d[0])); pit = -math.degrees(math.asin(d[2]))
    sh = .02 + .75 * q ** 2.2; R = donus(yaw, pit * .93 + 2, -10 + 22 * yay(q)) ; b = ara((-36, 5.5, 5.4), (-27, -2.5, 4.4), yay(q)); h = ara((8, -1.6, 1.0), (10, .6, .6), yay(q))
    A = donus(yaw, pit, 0); k = A @ (b + sh * np.array([.0, .16 * titre(t, 1.4, 5), .16 * titre(t, 1.5, 6)])); hh = A @ (h + sh * np.array([0, .42 * titre(t, 1.2, 7), .42 * titre(t, 1.3, 8)]))
    return dict(G=G, kam=k, hedef=hh, yuv=-.04 + .16 * q + .012 * sh * titre(t, 1.1, 9), mm=27 - 5 * q, gemi=A @ np.array([0, .10 * sh * titre(t, 1.8, 2), .10 * sh * titre(t, 1.9, 3)]), R=R, isik=8., zaman=1.4 * t + 7, dus=.25 + .75 * yay(q), poz=.86 * (1 - q) ** 1.25 + .30 * q, guc=7 + 4 * q + titre(t, 3), cak=cakar(t), envher=4)


C6_TAU, C6_ARA = 3.2, .40       # dışarıdan görülen donma süresi (sn) ve geminin kendi saatine göre çakar aralığı
def c6(t, D):
    """Donan an: uzaktan bakan için gemi ufka varamaz; ışığı kızarır, çakarı seyrekleşir."""
    q = t / D; G = yorunge(37 - 3.5 * q, 13, 184 - 6 * q); ax = bak(G, (0, .35, .75), yuvarlan=.05); f, rgt, up = ax[2], ax[0], ax[1]
    s = 1 - math.exp(-t / 2.0); X = ara((-.158, -.066), (-.010, -.002), s); d = 270 + 235 * s; p = f * d + rgt * X[0] * d + up * X[1] * d
    il = birim(.80 * f + rgt * (.62 - .22 * s) + up * (.16 - .10 * s)); sol = birim(np.cross((0, 0, 1), il)); R = np.array([il, sol, np.cross(il, sol)]).T
    has = C6_TAU * (1 - math.exp(-t / C6_TAU))                         # geminin kendi saati: dışarıda t sonsuza giderken donar
    cizgi = math.exp(-((((has - .10) % C6_ARA) - .02) ** 2) / (2 * .012 ** 2))
    return dict(G=G, ax=ax, kam=(0, 0, 0), mm=18 / math.tan(math.radians(12.5)), gemi=p, R=R @ donus(0, 0, 20 * s), isik=.9, Gisik=yorunge(3.6, 30, 184), zaman=1.5 * t + 5, poz=.90, guc=10. * math.exp(-t / 5.5), cak=cizgi, kizar=math.exp(t / 4.8), envher=8, has=has)


def eksen_r(N, a=.90):
    """Dönme ekseninde, zamanın N katı yavaş aktığı yükseklik."""
    k = 1 - N * N; return (1 + math.sqrt(1 - k * k * a * a)) / k


def c7(t, D):
    """Kapanan göz: ufkun kıyısından geriye bakış; bütün evren geminin arkasında bir noktaya sığar."""
    q = t / D; N = math.exp(float(yol(t, (0, math.log(.585)), (3.0, math.log(.43)), (6.2, math.log(.215)), (9.0, math.log(.058)), (11.0, math.log(.0085)), (12.5, math.log(.0035)))))
    r = eksen_r(N); G = yorunge(r, 90 - 9 * (1 - yay(t / 6.)) - .02, 180); ax = bak(G, G * 2 + np.array([.03, .02, 0]) * r * (1 - q), yukari=(1, 0, .2), yuvarlan=.38 * q)
    f, rgt, up = ax[2], ax[0], ax[1]; d = 50 - 5 * q; p = f * d + rgt * (.9 * (1 - q) + .05 * titre(t, .1)) - up * (.6 + 1.0 * (1 - q) + .05 * titre(t, .09, 4)); e, y = math.radians(22 + 2 * q), math.radians(14 - 4 * q)
    il = birim(-f * math.cos(e) * math.cos(y) + rgt * math.sin(y) * math.cos(e) - up * math.sin(e)); sol = birim(np.cross(up, il)); R = np.array([il, sol, np.cross(il, sol)]).T     # üç çeyrek, burnu bize dönük: sonda ışık halkasının içinde siluet
    poz = math.exp(float(np.interp(math.log(N), np.log([.0035, .0184, .0331, .0607, .116, .2246, .33, .43, .6]), np.log([.0062, .0062, .0078, .020, .061, .23, .55, .85, 1.]))))
    return dict(G=G, ax=ax, kam=(0, 0, 0), mm=18 / math.tan(math.radians(43)), gemi=p, R=R @ donus(0, 0, 11 * (1 - q)), isik=4.4, zaman=1.0 * t + 11, poz=poz * (1 + 15 * yay((t - 8.8) / 3.) ** 1.5), mercek=.12 + .38 * yay((t - 8.) / 3.2), dikey=20., guc=2., cak=cakar(t, 1.6) * min(1., .4 + poz), envher=2, zif=dict(stars=.42), N=N, kay=np.array([29., 148.]) * yay((t - 7.) / 4.2))      # sonda gemi ağır ağır süzülür: son ışık iki kuyruğun üstünde bir yıldız gibi kalır


def a1(t, D):
    """Kara mercek: disk yok. Görünmez delik Samanyolu'nun önünden kayar; galaksi merkeziyle hizalanınca ışık tam halkaya bükülür."""
    q = t / D; e = yay(q * .94 + .03); G = yorunge(66 - 30 * yay(q), ara(-1., -4.5, e), ara(254, 216.5, e)); y, d = math.radians(ara(47, 38, e)), math.radians(ara(10, 4, e)); f = np.array([math.cos(d) * math.cos(y), math.cos(d) * math.sin(y), math.sin(d)])
    return dict(G=G, ax=bak(G, G + f, yuvarlan=.10 - .06 * q), kam=(0, 0, 0), mm=18 / math.tan(math.radians(37)), gemisiz=True, zaman=0., poz=1., zif=dict(disc=0, sky=.27, stars=1.))


def a2(t, D):
    """Alçak uçuş: Yelkovan, diskin hemen üstünde akıntıya karşı."""
    q = t / D; G = yorunge(16.5 - 5.3 * q, 6.6 - 2.4 * yay(q), 207 - 50 * q); e = birim(-G * [1, 1, 0]); tg = np.array([e[1], -e[0], 0]); f = birim(-(.66 - .10 * q) * tg + (.75 + .08 * q) * e + np.array([0, 0, -.125 + .02 * q])); ax = bak(G, G + f, yuvarlan=.13 * math.sin(1.1 + 3.0 * q))
    d = 82 + 34 * yay(q); p = ax[2] * d + ax[0] * (-.20 + .16 * yay(q) + .008 * titre(t, .12)) * d + ax[1] * (-.115 + .055 * yay(q) + .006 * titre(t, .10, 2)) * d; il = birim(ax[2] - .10 * ax[0] + .03 * ax[1]); sol = birim(np.cross((0, 0, 1), il)); R = np.array([il, sol, np.cross(il, sol)]).T
    return dict(G=G, ax=ax, kam=(0, 0, 0), mm=18 / math.tan(math.radians(34)), gemi=p, R=R @ donus(1.5 * titre(t, .15), 0, 16 * math.sin(1.0 + 3.0 * q) + titre(t, .2, 4)), isik=9., zaman=2.2 * t + 6, poz=.70, guc=7 + .6 * titre(t, 2.), cak=cakar(t), envher=4)


GOLGE = {100: (.0287, .16671), 120: (-.02608, .14562), 140: (-.06792, .10552), 160: (-.09129, .05413), 180: (-.09838, -.00025)}     # r = 30, i = 17: gölge kenarı (teğet düzlemi)
def a3(t, D):
    """Işık halkası: iç içe geçen görüntüler, ışığın deliğin çevresinde attığı turlardır."""
    q = t / D; G = yorunge(30, 17, 180); ax = bak(G, (0, 0, 0)); psi = 103 + 62 * (.5 * q + .5 * yay(q)); K = sorted(GOLGE); x, y = yol(psi, *[(k, GOLGE[k]) for k in K]); f = birim(ax[2] + x * ax[0] + y * ax[1])
    return dict(G=G, ax=bak(G, G + f, yuvarlan=.10 - .22 * q), kam=(0, 0, 0), mm=18 / math.tan(math.radians(2.6 - .75 * yay(q))), gemisiz=True, zaman=1.3 * t + 9, poz=.62 - .14 * q, zif=dict(eta=.08, maxit=700))


def a4(t, D):
    """Ufkun ötesi: içeri düşen göz. Dış evren bir ışık halkasına sıkışır, iç ufka varırken sonsuz maviye kayar."""
    q = t / D; r = float(yol(t, (0, 1.75), (2.6, 1.12), (5.0, .80), (7.6, .660), (9.8, .598), (D, .571))); G = yorunge(r, 62, 180 - 10 * q); u = -birim(G); yk = birim(np.array([0, 0, 1.]) - u[2] * u); sg = np.cross(u, yk)
    f = birim(u + math.tan(math.radians(27 - 7 * yay(q))) * sg + math.tan(math.radians(1 - 3 * q)) * yk); ax = bak(G, G + f, yukari=yk, yuvarlan=.10 - .16 * q); d = 56 + 60 * yay(q); p = ax[2] * d + ax[0] * (.05 + .05 * q + .008 * titre(t, .12)) * d + ax[1] * (-.13 + .10 * yay(q) + .006 * titre(t, .1, 3)) * d
    il = birim(ax[2] + .10 * ax[1]); sol = birim(np.cross(ax[1], il)); R = np.array([il, sol, np.cross(il, sol)]).T; par = float(np.interp(t, [0, 9.0, 10.3, D], [1, 1, 3.2, 26.]))
    return dict(G=G, ax=ax, kam=(0, 0, 0), mm=18 / math.tan(math.radians(54)), gemi=p, R=R @ donus(0, 0, -8 + 20 * q), isik=3., zaman=.8 * t + 30, dus=1., poz=.125 * par, guc=26., dikey=44., cak=cakar(t), envher=8, zif=dict(stars=1.2, sky=.22), parla=float(np.interp(t, [10.0, D - .15], [0, 1])))


CEKIM = [("a1", a1, 10.0), ("c1", c1, 11.0), ("c2", c2, 11.0), ("c3", c3, 4.0), ("cv", cv, 6.5), ("a2", a2, 9.5), ("c4", c4, 14.5), ("a3", a3, 8.0), ("c5", c5, 11.5), ("c6", c6, 11.5), ("c7", c7, 12.5), ("a4", a4, 11.0)]
SURE = {n: d for n, _, d in CEKIM}


def durum(ad, t):
    fn = {n: f for n, f, _ in CEKIM}[ad]; s = fn(t, SURE[ad]); s.setdefault("Rwb", np.eye(3)); s.setdefault("dus", 0.); s.setdefault("zif", {})
    if "ax" not in s: s["ax"] = bak(s["kam"], s["hedef"], yuvarlan=s.get("yuv", 0.))      # Blender eksenlerinde kamera
    else: s["ax"] = s["ax"] @ s["Rwb"]
    s["tanx"] = 18. / s["mm"]; s["axG"] = s["ax"] @ s["Rwb"].T; return s
