"""DEVRAN filminin çekimleri. durum(ad, t) o andaki kamerayı, gemiyi ve kara delik ayarlarını verir.

Kara delik tarafı M birimiyle (G), gemi tarafı metreyle (kam: geminin merkezine göre kamera) çalışır; iki tarafın eksenleri aynıdır.
"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "motor"))

FPS, W0, H0 = 24, 1920, 804
SURE = dict(a=18., b=14., c=14., d=10., e=10., f=12., g=14., h=24., i=14., j=12., k=16., l=18., m=16., n=11.)
SURE.update(o=20., p=14., q=15., r=16., s=17., t=32., v=12., u=10., w=10., x=14., y=15., z=13.25)         # uzun filmin yeni çekimleri: o-t yalnız motor, v-w gemi
GEMILI = "bcefiklvuwx"          # Cycles ile çekilen dış sahneler
KABIN = "gj"
SPIN = 2 * math.pi / 32     # halkanın dönüşü (rad/s)
ADIM = dict(a=4, b=6, c=6, d=4, e=6, f=2, g=6, h=2, i=4, j=6, k=3, l=3, m=4, n=4)        # kara delik katmanı kaç karede bir izlenir (arası gerçek akışla tamamlanır)
ADIM.update(o=4, p=3, q=3, r=2, s=6, t=3, v=12, u=6, w=8, x=6, y=6)
GADIM = dict(b=6, c=12, e=6, f=12, i=6, k=12, l=12, v=12, u=8, w=24, x=12)                                # Cycles anahtar karelerinin aralığı
Z3 = np.array([0., 0., 1.])
def anahtarlar(ad, adim=0):
    """Cycles ile çekilecek kareler. Kabinde kamera hızlandıkça sıklaşır."""
    n = int(round(SURE[ad] * FPS)); P = dict(g=((0, 6), (120, 4)), j=((0, 6), (12, 4))).get(ad) or ((0, GADIM[ad]),)
    if adim: P = ((0, adim),)
    L = []; [L.extend(range(a, (P[i + 1][0] if i + 1 < len(P) else n), k)) for i, (a, k) in enumerate(P)]; return sorted({*L, n - 1})
YAKIN_F = (-.345, -.02, 13.2, 25.5)      # alçak uçuşun üstünden geçtiği gaz bölgesi (tur, tur, M, M)

clip = lambda x, a=0., b=1.: max(a, min(b, x))
def yay(x): x = clip(x); return x * x * (3 - 2 * x)
def yay5(x): x = clip(x); return x * x * x * (x * (6 * x - 15) + 10)
def ara(a, b, u): return np.asarray(a, float) * (1 - u) + np.asarray(b, float) * u
def egri(t, *N):
    """(zaman, değer) noktalarından yumuşak geçen eğri (Hermite, eğimleri sınırlı)."""
    T = [n[0] for n in N]; V = [np.asarray(n[1], float) for n in N]
    if t <= T[0]: return V[0]
    if t >= T[-1]: return V[-1]
    i = next(k for k in range(len(T) - 1) if t < T[k + 1]); h = T[i + 1] - T[i]; u = (t - T[i]) / h; m = lambda k: np.zeros_like(V[0]) if k in (0, len(T) - 1) else (V[k + 1] - V[k - 1]) / (T[k + 1] - T[k - 1])
    return (2 * u**3 - 3 * u**2 + 1) * V[i] + (u**3 - 2 * u**2 + u) * h * m(i) + (-2 * u**3 + 3 * u**2) * V[i + 1] + (u**3 - u**2) * h * m(i + 1)
def tek(t, *N):
    """egri gibi, ama iki nokta arasında asla taşmaz (tekdüze Hermite)."""
    T = [float(n[0]) for n in N]; V = [float(n[1]) for n in N]
    if t <= T[0]: return V[0]
    if t >= T[-1]: return V[-1]
    i = next(k for k in range(len(T) - 1) if t < T[k + 1]); h = T[i + 1] - T[i]; u = (t - T[i]) / h; d = [(V[k + 1] - V[k]) / (T[k + 1] - T[k]) for k in range(len(T) - 1)]
    m = lambda k: 0. if k in (0, len(T) - 1) or d[k - 1] * d[k] <= 0 else 2 * d[k - 1] * d[k] / (d[k - 1] + d[k])
    return (2 * u**3 - 3 * u**2 + 1) * V[i] + (u**3 - 2 * u**2 + u) * h * m(i) + (-2 * u**3 + 3 * u**2) * V[i + 1] + (u**3 - u**2) * h * m(i + 1)
def birim(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def kutup(r, az, el): a, e = math.radians(az), math.radians(el); return r * np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
SP = .6                                  # deliğin dönüşü (motordaki 'spin'); ufuk r = 1,8 M
def ks(r, az, el): a, e = math.radians(az), math.radians(el); k = math.sqrt(r * r + SP * SP) * math.cos(e); return np.array([k * math.cos(a), k * math.sin(a), r * math.sin(e)])   # dönen deliğin r yüzeyindeki nokta
def don(eks, a): k = birim(eks); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
def bak(p, q, up=Z3, roll=0.): f = birim(np.asarray(q, float) - np.asarray(p, float)); r = birim(np.cross(f, up)); u = np.cross(r, f); c, s = math.cos(roll), math.sin(roll); return np.array([c * r + s * u, c * u - s * r, f])
def eksen(f, roll=0., up=Z3): f = birim(f); y = birim(np.cross(up, f)); z = np.cross(f, y); return np.stack([f, y, z], 1) @ don((1, 0, 0), roll)
def titre(t, g, tohum=0): return g * np.array([sum(math.sin(t * w * (1 + .13 * k) + tohum * 1.7 + k * 2.1 + j) * a for j, (w, a) in enumerate(((5.3, .5), (9.1, .3), (17.7, .2)))) for k in range(3)])


def cekim_a(t):
    """Karanlıkta bir ışık çizgisi. Kamera çizgi boyunca kayar, yükselir: çizgi bir göze dönüşür."""
    u = yay5((t - 1.) / 13.5); el = float(egri(t, (0, .35), (5.5, .8), (15., 11.5), (18, 12.2))); r = float(egri(t, (0, 62), (6, 66), (15, 60), (18, 58.5))); az = -96 + 9 * yay(t / 18); G = kutup(r, az, el); sag = birim(np.cross(birim(-G), Z3))
    x = float(egri(t, (0, 25.), (3.5, 17.), (9.5, .5), (18, 0))) + 5 * (1 - yay(t / 4)); mm = float(egri(t, (0, 78), (3, 74), (11, 44), (18, 43))); return dict(G=G, ax=bak(G, sag * x + Z3 * .55 * u, roll=-.05 * u), mm=mm, zaman=(t - 9) * 3.2, poz=.85, mot={})


def yonle(h, G):
    """Geminin eksenlerindeki h yönü deliğe baksın: dönüş matrisi."""
    T = lambda f: np.stack([birim(f), birim(np.cross(Z3, f)), np.cross(birim(f), birim(np.cross(Z3, f)))], 1); return T(birim(-G)) @ T(birim(h)).T


def cekim_b(t):
    """Gövde yakın plan. Önce pencereler: içeride hayat, 'aşağı' halkanın dışı. Kamera yarım tur döner (gemide yön yoktur), ad düzelir, halkanın sırtından delik doğar."""
    h = birim((.13, -1., .16)); G = kutup(36, -78, 9); R = yonle(h, G)                         # h: geminin eksenlerinde deliğin yönü
    dn = math.radians(13.9) + SPIN * t * .5; x, al, r = egri(t, (0, (13.1, 39.4, 38.42)), (3., (13.9, 33.8, 38.75)), (5.4, (15.8, 28.6, 41.0)), (7.7, (15.6, 20.4, 44.0)), (9.6, (14.2, 8.4, 46.4)), (14, (9.4, -24., 49.2)))      # eksen, halka üstünde açı, yarıçap
    dx, dt, de = egri(t, (0, (-5.6, 2.3, -.33)), (3., (-6.4, 2.2, -.42)), (5.4, (-8.4, 2.2, -.9)), (7.7, (-5.9, 6.8, -2.6)), (9.6, (-4., 8.82, -2.66)), (14, (-1.5, 9.52, -3.12)))
    a = math.radians(al) + dn; e, q = np.array([0, math.cos(a), math.sin(a)]), np.array([0, -math.sin(a), math.cos(a)]); p = np.array([x, 0, 0]) + e * r; y = np.array([dx, 0, 0]) + q * dt + e * de; mm = float(egri(t, (0, 37), (3., 34.5), (5.4, 30), (9.6, 27.6), (14, 25)))
    return dict(G=G, ax=bak(p, p + y, up=birim(ara(e, Z3, yay((t - 5.7) / 4))), roll=math.pi * (1 - yay((t - 2.6) / 5.2))) @ R.T, mm=mm, kam=R @ p, R=R, don=dn, zaman=(t - 7) * 3, isik=20, yansi=8, dolgu=.0011, poz=1.05, yakin=1)


def cekim_c(t):
    """Geminin bütünü."""
    u = t / 14; G = kutup(45.5 - 3 * u, -103 + 6 * u, 9 - .6 * u); f = birim(-G); ax = bak(G, (10.5 - 1.5 * u, 0, 1.5), roll=-.10 + .02 * u); R = eksen(don(Z3, math.radians(-155 + 17 * u)) @ np.array([f[0], f[1], 0.]) + .10 * Z3, -.1)
    return dict(G=G, ax=ax, mm=35, kam=-ax[2] * (246 - 26 * u) - ax[0] * (60 - 11 * u) - ax[1] * (4 - 3 * u), R=R, don=.35 + SPIN * t, zaman=(t - 7) * 3, isik=36, yansi=11, dolgu=.0062, poz=1.)


def cekim_d(t):
    """Ölçek: diskin üstünde bir nokta kadar gemi (eğri uzayda izlenir)."""
    u = t / 11; G = kutup(53 - 2.5 * u, -101 + 3.2 * u, 8.9); ax = bak(G, (-3, 0, 1.5), roll=-.16); m = 18 / math.tan(math.radians(25)); p = ara((-1.8, -31., 5.9), (-8.2, -25., 4.3), yay(u) * .35 + u * .65); v = np.array([-1., .85 - .62 * yay((t - 1.5) / 7.5), -.22])
    return dict(G=G, ax=ax, mm=m, zaman=(t - 5.5) * 3, poz=.85, mot=dict(gemi=1, gemip=p, gemiR=eksen(v, .2), gemia=SPIN * t, gemis=.0125, gemiort=42, gemipar=5.0, gemiisik=(1, 1, 1)), Gisik=p)


def cekim_e(t):
    """Halkanın içinden: tavan camlarının altında bahçeler akar, delik halkanın öbür ucunda."""
    p = egri(t, (0, (8.5, 10., -15.)), (10, (6.8, 5., -19.5))); q = egri(t, (0, (-1.5, -12., -33.)), (10, (-2.2, -17., -29.))); f = birim((-.36, -.71, -.60)); s = birim(np.cross(f, Z3)); G = kutup(33, -60, 12); R = yonle(f - .44 * s + .20 * np.cross(s, f), G)
    b = bak(p, q, roll=.12); n = birim(b[2] - .183 * b[0] + .058 * b[1]); s = birim(np.cross(n, b[1])); b = np.array([s, np.cross(s, n), n])        # delik sol üstte, bahçe sağ altta
    return dict(G=G, ax=b @ R.T, mm=40, kam=R @ p, R=R, don=math.radians(-40.4 + 1.75 * t), zaman=(t - 4.5) * 3, isik=26, yansi=9, dolgu=.0026, poz=1.1, bahce=True)


def cekim_f(t):
    """Gazın üstünde alçak uçuş."""
    u = t / 12; a = -92 + 15 * u; r = 20.5 - 1.6 * u; z = float(egri(t, (0, 3.0), (5.6, 2.1), (12, 1.75))); G = np.array([r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z]); il = np.array([-math.sin(math.radians(a)), math.cos(math.radians(a)), 0]); ic = -birim(np.array([G[0], G[1], 0])); hed = G + il * 8 + ic * (5.2 + 1.6 * u) - Z3 * (1.05 - .1 * u)
    ax = bak(G, hed, roll=-.10 + .04 * math.sin(t * .5)); R = eksen(il * (.04 - .08 * u) + ic - Z3 * .05, -.35 + .25 * u)
    return dict(G=G, ax=ax, mm=27, kam=-ax[2] * (205 - 58 * yay(u)) + ax[0] * (20 - 44 * u) - ax[1] * (13 - 9 * u) + titre(t, .5), R=R, don=.2 + SPIN * t, zaman=(t - 6.5) * 4, isik=11, yansi=6, dolgu=.001, poz=.92, guc=1., yakin=True)


def nehir_gemi(t):
    """Gemi nehirle birlikte deliğin arkasına dolanır; hizaya gelince görüntüsü tam çembere açılır."""
    ec = 11.5; az = float(egri(t, (0, -50), (6, 6), (12.5, 62), (18.2, 90), (24, 128))); r = float(egri(t, (0, 18.5), (10, 13.8), (18.2, 11.2), (24, 10.2))); return kutup(r, az, -ec * math.sin(math.radians(az))), ec


def bulanik(s):
    """Sonsuzdaki gökyüzünün odak dışı çapı (1920'lik karede piksel). Birim: desimetre."""
    f, d = s["mm"], s["odak"] * 100; return f * f / (s["fstop"] * max(d - f, 1e-3)) / 36 * W0


def cekim_g(t):
    """Gözlem kubbesi: annenin notu, nazar boncuğu, içinde deliği baş aşağı gösteren çay damlası, iki saat."""
    h = birim((1., -.150, .012)); G = kutup(33 - .12 * t, -70 + .25 * t, 9.5); R = yonle(h, G)
    p = egri(t, (0, (-1.02, 1.58, .015)), (4.6, (-.74, 1.36, .03)), (8.4, (1.35, -.62, .12)), (11.4, (4.3, -1.05, .28)), (14, (6.1, -1.75, .34))); d = egri(t, (0, (1, 0., .0)), (4.6, (1, -.03, .0)), (8.4, (1, -.150, .004)), (11.4, (1, -.135, -.012)), (14, (1, -.120, -.022))); mm = float(egri(t, (0, 50), (5, 50), (8.4, 47), (11.4, 36), (14, 32)))
    dam = np.array([3.9, -1.56, .10]) + (t - 7) * np.array([.015, .022, .010]); od = float(np.exp(egri(t, (0, math.log(3.70)), (4.8, math.log(3.46)), (6.6, math.log(max(np.dot(dam - p, birim(d)), .5) if t < 9.6 else 1.6)), (9.0, math.log(max(np.dot(dam - p, birim(d)), .5) if t < 9.6 else 1.6)), (11., math.log(26.)), (14, math.log(40.)))))
    return dict(G=G, ax=bak(p, p + d, roll=.012 * math.sin(t * .5)) @ R.T, mm=mm, kam=R @ p, R=R, h=h, odak=od, fstop=float(egri(t, (0, 5.0), (4.8, 5.0), (7., 3.2), (10, 3.6), (14, 4.))), zaman=(t - 7) * 3, isik=15, yansi=5, kirilma=1.5, dolgu=.0012, poz=1.0, kabin=True, lamba=190., serit=2.2)


def cekim_j(t):
    """Aynı kubbe, deliğe yakın: ip gerilir, damla uzar, not cama uçar; her şey aynı noktaya düşer."""
    h = birim((1., -.150, -.030)); G = ks(13.5 - .08 * t, -78, 12); R = yonle(h, G); q = (.25 + 1.6 * yay((t - 2) / 7)) * titre(t * 1.1, 1., 4)
    p = egri(t, (0, (3.98, -1.22, 2.22)), (12, (4.30, -1.12, 2.20))); d = egri(t, (0, (1, .150, -.02)), (6, (1, .120, -.03)), (12, (1, .020, -.03)))
    od = float(np.exp(egri(t, (0, math.log(2.0)), (2.2, math.log(2.2)), (6.8, math.log(2.2)), (9.4, math.log(12.)), (12, math.log(16.)))))
    return dict(G=G, ax=bak(p, p + d, roll=-.02) @ R.T, sars=(7. * q[0], 6. * q[1], .0035 * q[2]), mm=30, kam=R @ p, R=R, h=h, odak=od, fstop=2.8, zaman=(t - 6) * 2.5, isik=5., yansi=2.2, kirilma=1.2, dolgu=.0010, poz=.72, kabin=True, lamba=90., serit=1.6)


def cekim_h(t):
    """Uzay bir nehir gibi görünür: çizgiler deliğe dökülür, gemi onunla sürüklenir, arkaya geçince ışığı halka olur."""
    p, ec = nehir_gemi(t); v = birim(nehir_gemi(t + .05)[0] - nehir_gemi(t - .05)[0])
    if t < 11: a = math.radians(114 + 3.6 * t); v = birim(v + (1 - yay((t - 7) / 4)) * (np.array([math.cos(a), math.sin(a), .16]) - v))        # başta akıntıda yan döner: halka hiç karşıdan görünmez
    k = yay((t - 13.) / 4.); G = kutup(37 - 3.5 * yay(t / 24), -90, ec); ac = yay(t / 3.); ax = bak(G, (3.0 * (1 - yay((t - 7) / 8)), 0, -.35), roll=.03 * math.sin(t * .2)); m = 18 / math.tan(math.radians(31))
    return dict(G=G, ax=ax, mm=m, zaman=0, poz=1.6, mot=dict(disc=0, haze=0, stars=.62, sky=.07, nehir=1.35 * ac * (1 - .40 * k), nehirt=t * 3.4, nehirr=62, nehircol=(.07, .50, .72), nehircol2=(.80, .96, 1.05), gemi=1, gemip=p, gemiR=eksen(v, .3), gemia=SPIN * t, gemis=.034, gemiort=1.2 + 1.1 * k, gemipar=4.0 + 15. * k), isikli=True, spp=6)


def cekim_i(t):
    """Gelgit: delik halkayı uzatır, zırh kopar."""
    u = t / 14; G = kutup(12.5 - 2.2 * u, -70 - 5 * u, 13); f = birim(-G); R = eksen(don(Z3, math.radians(-118)) @ np.array([f[0], f[1], 0.]) + .16 * Z3, .25); s = .012 + .05 * yay((t - 2.) / 9) + .006 * math.sin(t * 7.1) * yay((t - 2) / 3)
    p = egri(t, (0, (66., -44., 18.)), (7, (58., -52., 6.)), (14, (62., -58., -8.))); q = egri(t, (0, (2., -14., 8.)), (7, (0., -13., 4.)), (14, (0., -8., -1.))); kam = R @ p + titre(t, .22 * yay((t - 1) / 3), 3)
    return dict(G=G, ax=bak(kam, R @ q, up=R @ birim((0, .1, 1))), mm=28, kam=kam, R=R, don=1.1 + SPIN * t * (1 - .3 * u), zaman=(t - 7) * 2.6, isik=5.5, yansi=3.2, dolgu=.0008, poz=.80, gelgit=(f, s), kopma=t, alarm=1.)


def cekim_k(t):
    """Düşüş: gemi sağda, deliğe doğru; gölge büyür, motorlar susar, gökyüzü geride kalır."""
    v = t / 16; r = float(egri(t, (0, 8.6), (6, 6.2), (12, 3.5), (16, 2.25))); G = ks(r, -64 - 10 * v, 9 - 3 * v); f = birim(-G); g = birim(np.cross(f, Z3)); b = birim(np.cross(g, f)); y = birim(f + g * (.42 - .20 * v) - b * .04); ax = bak(G, G + y, roll=.10 - .10 * v)
    q = birim(y + ax[0] * (.22 - .16 * v) - ax[1] * (.03 - .03 * v)); kam = -q * (150 - 22 * yay(v)) + titre(t, .35 * (1 - yay((t - 6.6) / .5)), 5); sv = .40 + .50 * yay((t - 6.6) / 11.); R = eksen(f * math.cos(sv) - g * math.sin(sv) + b * (.05 - .20 * yay((t - 6.6) / 10.)), .15 + .35 * yay((t - 6.6) / 11.))        # motorlar susunca gemi savrulur
    return dict(G=G, ax=ax, mm=21, kam=kam, R=R, don=2. + SPIN * t * .8, zaman=(t - 8) * 1.5, dus=1., isik=float(egri(t, (0, 6.4), (9, 3.6), (16, 1.3))), yansi=3., dolgu=.0008, poz=float(egri(t, (0, .27), (8, .30), (16, .80))), guc=1.6 * (1 - yay((t - 6.6) / .45)), gelgit=(f, .055), envher=4)


def cekim_l(t):
    """Geriye bakış: geminin önünden, halkanın içinden: bütün evren bir çembere, sonra bir noktaya sığar."""
    r = float(egri(t, (0, 2.75), (6, 2.12), (11, 1.87), (15, 1.809), (18, 1.8012))); G = ks(r, -74, 24); f = birim(G); g = birim(np.cross(f, Z3)); b = birim(np.cross(g, f)); ax = bak(G, G + f + g * .05 + b * .02, roll=.22 + .010 * t); R = eksen(-f, .5)
    p = f * -(66 + .55 * t) + g * (-17 + .25 * t) + b * (13 - .2 * t)
    return dict(G=G, ax=ax, mm=20, kam=p, R=R, don=.55 + SPIN * t * .8, zaman=(t - 9) * .8, dus=0., isik=3.2, yansi=2.2, dolgu=0., poz=float(egri(t, (0, .62), (8, .5), (14, .9), (18, .9))), gelgit=(f, .05), sonuk=yay((t - 13.5) / 3.6), mot=dict(eta=.09), envher=4)


def cekim_m(t):
    """Dışarıdan: gemi ufkun kıyısında donar, kızarır, söner."""
    r = float(egri(t, (0, 4.6), (5, 3.0), (10, 2.45), (16, 2.28))); G = kutup(15.8 - .9 * t / 16, -70 + 2 * t / 16, 15); p = ks(r, -97 + 24 / r, 13); k = yay((t - 3.) / 10.5); ss = 1 - .96 * yay((t - 9.5) / 5.5); c = np.array([1. + .4 * k, (1 - k) ** 1.6 + .055 * k, (1 - k) ** 3.2]) * ss
    ax = bak(G, (.6, 0, .35), roll=-.05); pan = math.radians(float(egri(t, (0, -5.6), (5, -1.6), (10, .8), (16, 1.6)))); ax = np.array([ax[0] * math.cos(pan) - ax[2] * math.sin(pan), ax[1], ax[2] * math.cos(pan) + ax[0] * math.sin(pan)]); eg = math.radians(-1.6); ax = np.array([ax[0], ax[1] * math.cos(eg) - ax[2] * math.sin(eg), ax[2] * math.cos(eg) + ax[1] * math.sin(eg)])
    return dict(G=G, ax=ax, mm=float(egri(t, (0, 50), (16, 60))), zaman=(t - 8) * 1.5, poz=.36, mot=dict(gemi=1, gemip=p, gemiR=eksen(.6 * birim(-p) + .7 * birim(np.cross(Z3, p)) - .4 * Z3, .3), gemia=1. + 3.2 * (1 - math.exp(-t / 3.)), gemis=.0045, gemiort=5., gemipar=4.5, gemiisik=c), Gisik=kutup(max(r, 2.6), -80, 13), spp=4)


def cekim_n(t):
    """Kapanış: göz yeniden bir çizgiye iner, çizgi söner."""
    el = float(egri(t, (0, 9.), (7.5, .5), (11, .3))); G = kutup(62 + 10 * yay(t / 9), -88, el); return dict(G=G, ax=bak(G, (0, 0, .35), roll=0), mm=46, zaman=(t - 5.5) * 3, poz=.85, mot={})


# ---------------------------------------------------------------- uzun filmin yeni çekimleri
def cekim_o(t):
    """Tepeden bakış: her şey döner. Kamera iner, çember ağır ağır göze dönüşür."""
    el = float(egri(t, (0, 81), (4., 74), (9., 38), (13.5, 13.), (20, 8.4))); r = float(egri(t, (0, 60), (4., 55.5), (9., 48), (13.5, 43.5), (20, 41.5))); az = float(egri(t, (0, -204), (5, -166), (10, -121), (15, -99), (20, -93))); G = kutup(r, az, el)
    return dict(G=G, ax=bak(G, (0, 0, .75 * yay((t - 8) / 6)), roll=-.10 * yay((t - 6) / 8)), mm=float(egri(t, (0, 29), (8, 29), (14, 34), (20, 35.5))), zaman=(t - 10) * 3.2, poz=.85, mot={})


def cekim_p(t):
    """Düşerken ileri bakış: ateş çemberi büyür, kadrajdan çıkar, geriye karanlık kalır."""
    r = float(egri(t, (0, 12.5), (4.5, 8.0), (9., 3.9), (11.5, 2.3), (14, 1.35))); G = ks(r, -74 - 9 * yay(t / 14), 24); f = birim(-G); g = birim(np.cross(f, Z3)); b = np.cross(g, f)
    return dict(G=G, ax=bak(G, G + f - .10 * (1 - yay(t / 7)) * b, roll=.03 + .42 * yay(t / 15)), mm=17, zaman=(t - 7) * 2.2, dus=2., poz=float(egri(t, (0, .40), (6, .34), (14, .55))), mot=dict(haze=.0003))


def cekim_q(t):
    """Kemerin altı: kamera gazın hemen üstünden iç kenara süzülür, diskin arka yüzü tepeden aşar."""
    r = float(egri(t, (0, 16.5), (7, 12.4), (15, 9.4))); z = float(egri(t, (0, 3.3), (6, 2.0), (15, 1.75))); a = math.radians(float(egri(t, (0, -118), (7, -92), (15, -62)))); G = np.array([r * math.cos(a), r * math.sin(a), z]); il = np.array([-math.sin(a), math.cos(a), 0.])
    return dict(G=G, ax=bak(G, il * (2.4 * (1 - yay(t / 12))) + Z3 * float(egri(t, (0, 1.2), (8, 1.9), (15, 2.6))), roll=.10 - .13 * yay(t / 12)), mm=17, zaman=(t - 7) * 2.6, poz=float(egri(t, (0, .58), (15, .47))), mot={})


def cekim_r(t):
    """Nehir tepeden: uzay bir girdap gibi deliğe akar, gemi içinde bir yaprak; döne döne iner."""
    ko = lambda t: kutup(float(egri(t, (0, 18.5), (5, 14.2), (9, 10.4), (12.4, 6.9), (16, 3.6))), float(egri(t, (0, -58), (5, -20), (9, 34), (12.4, 112), (16, 262))), 0) + Z3 * .35
    p = ko(t); v = birim(ko(t + .05) - ko(t - .05)); son = yay((t - 13.) / 3.); G = kutup(float(egri(t, (0, 43), (8, 38), (16, 32))), -96 + 26 * yay(t / 16), float(egri(t, (0, 77), (8, 70), (16, 54)))); ac = yay(t / 2.6)
    return dict(G=G, ax=bak(G, (0, 0, 0), roll=.5 - .5 * yay(t / 16)), mm=30, zaman=0, poz=1.6, mot=dict(disc=0, haze=0, stars=.36, sky=.05, nehir=1.25 * ac, nehirt=t * 3.6, nehirr=70, nehircol=(.07, .50, .72), nehircol2=(.80, .96, 1.05), gemi=1, gemip=p, gemiR=eksen(v + .42 * Z3, .3), gemia=SPIN * t, gemis=.026 - .008 * son, gemiort=1.5, gemipar=5., gemiisik=(1., 1. - .5 * son, 1. - .7 * son)), isikli=True, spp=5)


def fener(t):
    """Önden gönderilen fener: yarıçapı (M), rengi, gücü. Kendi saatiyle her saniye bir kez yanar; bize ulaşan aralıklar uzar, ışık kızarır."""
    r = 1.8 + 9.2 * math.exp(-(max(t - 1., 0.) / 4.3) ** 1.5) + .012; g = math.sqrt(max(1 - 1.8 / r, 0.)); return r, g


def cekim_s(t):
    """Fener deliğe düşer; hiç varmaz: kızarır, yavaşlar, durur."""
    G = kutup(17.5 - 1.2 * yay(t / 17), -80 + 3.5 * t / 17, 13.5); return dict(G=G, ax=bak(G, (.9 - .5 * yay(t / 12), 0, .55), roll=-.04), mm=float(egri(t, (0, 31), (17, 38))), zaman=(t - 8) * 1.8, poz=.40, mot={})


def boncuk_hizi(r, el, A):
    """Asılı duran gözlemciden düşene geçiş payı (1..2): evrenin görünen çemberi, stereografik düzlemde A yarıçaplı olsun."""
    D, S, y = r * r - 2 * r + SP * SP, r * r + (SP * math.sin(math.radians(el))) ** 2, r * r + SP * SP; N2 = S * D / (y * y - SP * SP * D * math.cos(math.radians(el)) ** 2)
    if N2 <= 1e-6: return 2.
    return 1. + clip(1 - math.log(max(.80 / A, 1.)) / math.acosh(1 / math.sqrt(N2)), 1e-4, 1.)


def cekim_t(t):
    """Ufkun içi. Asılı duran gözlemci için bütün evren bir boncuk kadardır; kendini bırakınca gökyüzü geri açılır, sonra yıldızlar çembere döner.
    iz: yıldız izinin uzunluğu (tur); uzay gözlemciyi de deliğin ekseni çevresinde sürükler."""
    A = math.exp(tek(t, (0, math.log(.120)), (11.3, math.log(.165)), (14, math.log(.30)), (17.6, math.log(.80)))); r = tek(t, (0, 1.812), (17.2, 1.812), (19.5, 1.62), (23.5, .85), (27, .48), (32, .30)); donus = tek(t, (0, 0), (11, 5.), (16, 14.), (19, 34.), (23, 105.), (27, 330.), (32, 760.)); iz = tek(t, (0, 0), (17.6, 0), (19.5, .012), (23, .06), (27, .17), (32, .30))
    G = ks(r, -74 + donus, 79); f = birim(-G); g = birim(np.array([-math.sin(math.radians(-74)), math.cos(math.radians(-74)), 0.])); g = birim(g - f * (g @ f)); b = np.cross(g, f)
    return dict(G=G, ax=bak(G, G - f + b * tek(t, (0, .05), (11, .02), (19, .10), (32, .16)) + g * tek(t, (0, .06), (11, .01), (32, .0)), up=b, roll=.10 - .006 * t), mm=18 / tek(t, (0, 1.0), (11, .92), (14, 1.0), (17.6, 1.35), (23, 1.45), (32, 1.55)), zaman=(t - 11) * 2. + donus * .2, dus=boncuk_hizi(r, 79, A) if t < 17.6 else 2., poz=tek(t, (0, .42), (11, .46), (18, .62), (23, .9), (27, 2.4), (32, 9.)), iz=iz, donus=donus, mot=dict(proj=2, stars=.5 * (1 - yay((t - 17.8) / 2.6))))


def cekim_y(t):
    """Işık halkası: ince çizgiye kırk kat yaklaşılır; çizginin içinden bütün diskin bir kopyası, onun kıyısında bir kopyası daha çıkar."""
    G = kutup(34, -92, 15); f = birim(-G); g = birim(np.cross(f, Z3)); b = np.cross(g, f); u = yay5((t - .5) / 12.5); mm = 40 * math.exp(math.log(80.) * u); q = yay(t / 7.); n = np.array([-3.122, 3.036]) * q
    return dict(G=G, ax=bak(G, g * n[0] + b * n[1], roll=-.04 + .12 * u), mm=mm, zaman=(t - 7) * (3. - 1.6 * u), poz=.62, mot={})


def cekim_z(t):
    """Halkanın penceresinden: pencere gemiyle döner, bu yüzden dışarıda delik döner. Kare plaka; dönüş kurguda eklenir (kurgu/pencere.py)."""
    G = kutup(27, -86 + .5 * t, 9); ax = bak(G, (0, 0, .3), roll=.12); a, b = math.radians(8.6), math.radians(3.2); f = birim(ax[2] + math.tan(a) * ax[0] - math.tan(b) * ax[1]); g = birim(np.cross(f, ax[1])); return dict(G=G, ax=np.array([g, np.cross(g, f), f]), mm=18 / .635, zaman=(t - 6) * 3, poz=.70, mot={})


def cekim_v(t):
    """Yolculuk: gemi yıldızların arasından geçer; önünde tek bir kıvılcım vardır."""
    G = kutup(1500, -90, 6); R = yonle(birim((1., .10, .05)), G); p = egri(t, (0, (112., -104., 34.)), (6, (14., -112., 17.)), (12, (-104., -116., 3.))); q = egri(t, (0, (8., -6., 2.)), (6, (-4., -10., 0.)), (12, (58., -26., 1.)))
    return dict(G=G, ax=bak(p, q, roll=.10 - .012 * t) @ R.T, mm=27, kam=R @ p, R=R, don=.3 + SPIN * t, zaman=t, isik=620, yansi=230, dolgu=.0045, poz=1., envher=400, mot=dict(stars=.9))


def cekim_u(t):
    """Halkanın içinden geçiş: kamera arkadan dalar, köprülerin arasından süzülür, önünde delik açılır."""
    G = kutup(30, -84, 8); R = yonle(birim((1., -.16, .06)), G); p = egri(t, (0, (-70., -70., 48.)), (4.4, (-38., -41., 32.)), (7.8, (-9., -20., 19.5)), (12, (13., -17., 14.5))); q = egri(t, (0, (-2., -18., 12.)), (4.4, (4., -15., 12.)), (7.4, (34., -14., 11.)), (9.2, (84., -17., 6.)), (12, (150., -27., 5.)))
    return dict(G=G, ax=bak(p, q, roll=.16 * math.sin(t * .40 - .7)) @ R.T, mm=float(egri(t, (0, 24), (6.5, 20), (12, 21))), kam=R @ p, R=R, don=math.radians(49) + SPIN * (t - 6.3), zaman=(t - 6) * 3, isik=20, yansi=9, dolgu=.0042, poz=1.)


def cekim_w(t):
    """Uzun mercek: gemi, deliğin önünden bir gölge gibi geçer."""
    G = kutup(27, -86 + .3 * t, 7.5); ax = bak(G, (.0, 0, .4), roll=-.03); R = eksen(don(Z3, math.radians(-122 + 1.6 * t)) @ birim(np.array([-G[0], -G[1], 0.])) + .06 * Z3, .12)
    return dict(G=G, ax=ax, mm=76, kam=-ax[2] * 640 + ax[0] * (46 - 9.6 * t) + ax[1] * (13 - 1.6 * t), R=R, don=.9 + SPIN * t, zaman=(t - 5) * 3, isik=24, yansi=9, dolgu=.0006, poz=.8, envher=48)


def cekim_x(t):
    """Halkanın içi: bahçede bir akşamüstü. Yer iki yanda yukarı kıvrılır, tavan camından göbek ve delik döner."""
    import yol
    al = lambda q: (yol.yer4(yol.ANA, q[0], q[1], q[2], 0.) @ np.array([0, 0, 0, 1.]))[:3]
    p = al(egri(t, (0, (9.6, .30, 1.15)), (7, (6.6, .62, 1.55)), (14, (3.9, .78, 2.15)))); q = al(egri(t, (0, (2.4, -.75, 1.35)), (7, (-.6, -1.0, 1.55)), (14, (-4.5, -.6, 2.3)))); u = yol.yer4(yol.ANA, float(egri(t, (0, 9.6), (14, 3.9))), 0, 0, 0.)[:3, 2]
    G = kutup(30, -75, 10); R = yonle(birim((.35, -.55, .75)), G); D = don((1, 0, 0), math.radians(-62) + SPIN * t); zf = float(np.exp(egri(t, (0, math.log(1.75)), (1.5, math.log(1.75)), (3.6, math.log(4.9)), (7.4, math.log(4.4)), (9.6, math.log(9.5)), (14, math.log(8.5)))))
    return dict(G=G, ax=bak(p, q, up=u) @ D.T @ R.T, mm=24, kam=R @ D @ p, R=R, don=math.radians(-62) + SPIN * t, zaman=(t - 7) * 3, isik=20, yansi=8, dolgu=.0030, poz=1.05, bahce=True, kisi=2.7, alan=(zf, 15. / zf))


def durum(ad, t):
    s = globals()["cekim_" + ad](t); s.setdefault("mot", {}); s.setdefault("dus", 0.); s.setdefault("envher", 8); s.setdefault("guc", 0.); s["t"] = t; s["ad"] = ad; return s


def kesmesiz(M):
    """Blender nesneleri kesmeyi (shear) tutmaz: gerilme matrisini boy + dönüşe indirger. Kareler arası taşımada da onun kullandığı matris gerekir, yoksa yazılar çift görünür."""
    b = np.linalg.norm(M, axis=0); m = (M / b).T; a, d, k = m[0, 0], m[1, 1], m[2, 2]; x, y, z = m[1, 2], m[2, 0], m[0, 1]; X, Y, Z = m[2, 1], m[0, 2], m[1, 0]
    if k < 0: q = (x - X, 1 + a - d - k, z + Z, y + Y) if a > d else (y - Y, z + Z, 1 - a + d - k, x + X)
    else: q = (z - Z, y + Y, x + X, 1 - a - d + k) if a < -d else (1 + a + d + k, x - X, y - Y, z - Z)
    w, x, y, z = np.array(q) / np.linalg.norm(q); return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]]) * b


def dunya(s):
    """Parça numarası -> 4x4 dünya matrisi (1: halka, 2: gövde, 3...: kopan levhalar)."""
    R = np.asarray(s["R"], float); D = np.eye(3)
    if "gelgit" in s: f, e = s["gelgit"]; f = birim(f); D = np.eye(3) * (1 - e / 2) + np.outer(f, f) * (1.5 * e)
    def T(M, p=(0, 0, 0)): A = np.eye(4); A[:3, :3] = M; A[:3, 3] = p; return A
    L = {0: np.eye(4), 1: T(D @ R @ don((1, 0, 0), s["don"])), 2: T(D @ R)}
    if "bahce" in s: import yol; L.update({3 + i: L[1] @ M for i, M in enumerate(yol.matrisler(s["t"] + s.get("kisi", 0.)))})
    if "yakin" in s: import yol; L.update({3 + i: L[1] @ M for i, M in enumerate(yol.matrisler_yakin(s["t"]))})
    if "gelgit" in s: G = kesmesiz(D @ R); L[1], L[2] = T(G @ don((1, 0, 0), s["don"])), T(G)
    if "kopma" in s: from kopma import levhalar; L.update({3 + i: T(kesmesiz(M) if abs(M).max() > .01 else M, p) for i, (M, p) in enumerate(levhalar(s, D))})
    return L
