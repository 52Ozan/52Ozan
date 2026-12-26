"""Gövdenin yakından görülen bölümü (yalnız 'b' çekimi): ince zırh plakaları, cıvatalar, tutamaklar, kapaklar, menfezler, kablolar,
adı aydınlatan küçük projektörler ve pencerelerin ardında gerçek odalar. Uzaktan görünmediği için öteki çekimlerde kurulmaz.

Odalar bahçedekiyle aynı düz çerçevede kurulur (x: halka boyunca, y: -eksen, z: halkanın içine doğru) ve halkaya bükülür.
Dönüşün yarattığı 'aşağı' halkanın dışıdır: odaların tabanı dış zırha bakar.
"""
import math
import numpy as np
import bpy
from mathutils import Matrix
from orgu import Orgu, birim
import bahce, yol

TAU = 2 * math.pi
R = 38.; YX = 7.6                                                          # halkanın yarıçapı, yan yüzün ekseni
BLOKLAR = (0, 5); MAKINELER = (0, 1); ODALI = 0


def eksenler(a): return np.array([0, math.cos(a), math.sin(a)]), np.array([0, -math.sin(a), math.cos(a)])
def zemin(S, a, v, h=0.):
    """Yüzeydeki nokta ve yerel eksenler: normal, halka boyunca, yüzey boyunca (içe)."""
    p, n = S(np.array([a]), np.array([v])); n = n[0]; t = eksenler(a)[1]; return p[0] + n * h, n, t, np.cross(n, t)
def vr(r): return (R + 3.7 - r) / 7.2                                      # yan yüzde yarıçaptan şerit parametresine


def beyaz(r): z = r.random(); return ("beyaz_y" if z < .84 else "fildis_y" if z < .92 else "gri_y" if z < .975 else "firuze", r.random())


# ---------------------------------------------------------------- parçalar
def civata(o, p, n, r=.024, mat="celik"): o.donel([(0, r * 1.45), (r * .22, r * 1.45), (r * .24, r), (r * .62, r * .92), (r * .72, .001)], mat, 8, p, n)


def yuvar(o, p, n, t, u, w, h, q, z0, z1, mat, pah=.008, var=None, m=5):
    """Köşeleri yuvarlak plaka: w halka boyunca, h içe doğru."""
    C = []
    for sx, sy, b in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)): a = (b + np.linspace(0, 1, m + 1)) * math.pi / 2; C.append(np.stack([sx * (w / 2 - q) + q * np.cos(a), sy * (h / 2 - q) + q * np.sin(a)], 1))
    C = np.concatenate(C); k = len(C); f = np.array([1 - 2 * pah / w, 1 - 2 * pah / h]); V = []
    for c, z in ((C, z0), (C, z1 - pah), (C * f, z1)): V.append(p + n * z + c[:, :1] * t + c[:, 1:] * u)
    F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in (0, 1) for j in range(k)] + [tuple(2 * k + j for j in range(k))]; pk = np.concatenate([C + (w / 2, h / 2)] * 3); o.ekle(np.concatenate(V), F, mat, var, pk, (w, h))


def cevre_civata(o, p, n, t, u, w, h, ar, z, r=.018):
    for s in (-1, 1):
        for x in np.linspace(-w / 2, w / 2, max(2, int(round(w / ar)) + 1)): civata(o, p + n * z + t * x + u * s * h / 2, n, r)
        for y in np.linspace(-h / 2, h / 2, max(2, int(round(h / ar)) + 1))[1:-1]: civata(o, p + n * z + t * s * w / 2 + u * y, n, r)


def tutamak(o, S, a0, a1, v0, v1, h0=.135, y=.13, mat="sari"):
    """Dışarıda çalışanların tuttuğu ray: yüzey boyunca (a0, v0) -> (a1, v1)."""
    m = 9; q = np.linspace(0, 1, m); P, n = S(a0 + (a1 - a0) * q, v0 + (v1 - v0) * q); L = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum()); d0, d1 = birim(P[1] - P[0]), birim(P[-1] - P[-2]); U = P + n * (h0 + y)
    o.boru(np.concatenate([[P[0] + n[0] * h0, P[0] + n[0] * (h0 + y * .72), P[0] + n[0] * (h0 + y * .95) + d0 * .035], U[1:-1], [P[-1] + n[-1] * (h0 + y * .95) - d1 * .035, P[-1] + n[-1] * (h0 + y * .72), P[-1] + n[-1] * h0]]), .019, mat, 9)
    k = max(1, int(round(L / .85)))
    for i in range(k + 1):
        w = i / k; a, v = a0 + (a1 - a0) * w, v0 + (v1 - v0) * w; p, nn, t, u = zemin(S, a, v, h0); o.kutu(p + nn * .008, (.022, .085, .13), "celik", np.array([nn, u, t]), .006); [civata(o, p + nn * .019 + t * s * .043, nn, .011, "titan") for s in (-1, 1)]
        if 0 < i < k: o.boru([p, p + nn * y], .013, "celik", 7)


def kapak(o, S, a, v, w, h, h0=.133, lomboz=True):
    """Kurtarma kapağı: kasası, menteşeleri, kolu ve yuvarlak penceresi olan küçük kapı."""
    p, n, t, u = zemin(S, a, v, h0); E = np.array([n, u, t]); yuvar(o, p, n, t, u, w + .30, h + .30, .20, -.03, .030, "titan", .010); yuvar(o, p, n, t, u, w + .05, h + .05, .125, .02, .034, "koyu", .004); yuvar(o, p, n, t, u, w, h, .11, .02, .062, "beyaz_y", .012, .8); cevre_civata(o, p, n, t, u, w + .20, h + .20, .17, .030, .015)
    for s in (-1, 1): o.boru([p + n * .062 + t * (w / 2 + .02) + u * (s * h * .30 - .10), p + n * .062 + t * (w / 2 + .02) + u * (s * h * .30 + .10)], .030, "celik", 10)
    c = p + n * .062 - t * w * .24 + u * h * .16; o.donel([(0, .085), (.012, .085), (.016, .05), (.06, .045), (.064, .001)], "gri_y", 18, c, n); o.boru([c + n * .065 - t * .19 - u * .04, c + n * .075, c + n * .065 + t * .19 + u * .04], .018, "kirmizi", 8)
    yuvar(o, p + n * .0625 + u * h * .37, n, t, u, w * .62, .07, .02, 0, .003, "uyari", .001)
    if lomboz: c = p + n * .062 - u * h * .20; o.donel([(0, .22), (.028, .215), (.034, .19), (.030, .155), (.004, .150)], "celik", 32, c, n); o.donel([(.008, .152), (.008, .001)], "lomboz_y", 28, c, n); [civata(o, c + n * .031 + (t * math.cos(q) + u * math.sin(q)) * .185, n, .010, "titan") for q in np.arange(10) * TAU / 10]


def menfez(o, S, a, v, w, h, h0=.133):
    """Panjurlu havalandırma ağzı."""
    p, n, t, u = zemin(S, a, v, h0); yuvar(o, p, n, t, u, w + .13, h + .13, .05, -.03, .026, "gri_y", .008); yuvar(o, p, n, t, u, w, h, .02, .01, .0275, "alt", .001); k = max(3, int(h / .062)); c, s = math.cos(.70), math.sin(.70); n1, u1 = n * c + u * s, u * c - n * s
    for i in range(k): o.kutu(p + n * .042 + u * ((i + .5) / k - .5) * (h - .02), (.007, .066, w - .02), "titan", np.array([n1, u1, t]), .002)
    cevre_civata(o, p, n, t, u, w + .085, h + .085, .20, .026, .011)


def kablo(o, S, P, r, mat, h=.150, kelepce=.62):
    """Yüzeyde (açı, v) noktalarından geçen kablo ya da boru; kelepçeleriyle."""
    a = np.array([q[0] for q in P], float); v = np.array([q[1] for q in P], float); k = np.linspace(0, len(P) - 1, 10 * (len(P) - 1) + 1); i = np.minimum(k.astype(int), len(P) - 2); f = k - i; f = f * f * (3 - 2 * f) * .35 + f * .65; p, n = S(a[i] + (a[i + 1] - a[i]) * f, v[i] + (v[i + 1] - v[i]) * f); Q = p + n * (h + r); o.boru(Q, r, mat, 8); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    for s in np.arange(kelepce * .5, L[-1], kelepce): j = int(np.searchsorted(L, s)); j = min(max(j, 1), len(Q) - 1); d = birim(Q[j] - Q[j - 1]); nn = n[j]; o.kutu(Q[j] - nn * r * .2, (r * 2.7, r * 4.6, .035), "titan", np.array([nn, np.cross(nn, d), d]), .004)


def lamba(kol, don, ad, tip, guc, renk, p, yon, **oz):
    """Halkayla dönen ışık."""
    l = bpy.data.lights.new(ad, tip); l.energy = guc; l.color = renk; [setattr(l, k, x) for k, x in oz.items()]; w = bpy.data.objects.new(ad, l); kol.objects.link(w); w.parent = don; z = -birim(yon); x = birim(np.cross((1., 0, 0) if abs(z[0]) < .9 else (0, 1., 0), z)); y = np.cross(z, x); w.matrix_local = Matrix([[float(q) for q in (x[i], y[i], z[i], p[i])] for i in range(3)] + [[0, 0, 0, 1]]); return w


# ---------------------------------------------------------------- zırh
def yan_yuz(o, S, L, Lu, a0, a1, no):
    """+X yüzü: üst zırh ince plakalardan; pencere kuşağı; alt zırh."""
    r = o.r; am = (a0 + a1) / 2; oda = no == ODALI; n = 15; bas = lambda q: a0 + (a1 - a0) * q / n
    for k in range(5):
        a, b = a0 + (a1 - a0) * k / 5, a0 + (a1 - a0) * (k + 1) / 5; o.levha(S, a, b, .008, .372, Lu, L, .098, "koyu", .05, .03, 4, .3, -.64); o.kapla(S, a + .0008, b - .0008, .012, .368, Lu, L, beyaz, .40, 1.75, .016, (.118, .134), .006, .9, .60)
        p, nn, t, u = zemin(S, (a + b) / 2, .19, .131); w, h = (b - a) * 40.3 - .20, .356 * L - .16
        for x in np.linspace(-w / 2, w / 2, 13):                           # büyük panelin taşıyıcı cıvataları
            for v in (.024, .356): q, m_, t_, u_ = zemin(S, (a + b) / 2 + x / 40.3, v, .130); civata(o, q, m_, .026)
        for v in np.linspace(.024, .356, 6)[1:-1]:
            for s in (-1, 1): q, m_, t_, u_ = zemin(S, (a + b) / 2 + s * w / 2 / 40.3, v, .130); civata(o, q, m_, .026)
    for k in range(7): o.levha(S, a0 + (a1 - a0) * k / 7, a0 + (a1 - a0) * (k + 1) / 7, .80, .992, Lu, L, .085, "koyu", .05, .03, 3, .3); o.kapla(S, a0 + (a1 - a0) * k / 7 + .0008, a0 + (a1 - a0) * (k + 1) / 7 - .0008, .803, .988, Lu, L, beyaz, .40, 1.5, .016, (.104, .120), .006, .9, .6)
    for k in range(4): o.levha(S, a0 + (a1 - a0) * k / 4, a0 + (a1 - a0) * (k + 1) / 4, .685, .79, Lu, L, .13, "firuze" if k in (1, 2) else "beyaz_y", .05, .02, 4, .5)
    for k in range(6): o.levha(S, a0 + (a1 - a0) * k / 6, a0 + (a1 - a0) * (k + 1) / 6, .635, .68, Lu, L, .16, "gri_y", .04, .02, 3, r.random(), -.64)
    for k in range(n):                                                     # gömük pencereler
        a, b = bas(k), bas(k + 1)
        if k in (0, 7, 14):
            o.levha(S, a, b, .385, .625, Lu, L, -.30, "gri_y", .06, .02, 2, r.random(), -.62)
            for v in (.41, .60): [civata(o, *zemin(S, a + (b - a) * q, v, -.30)[:2], .020) for q in (.12, .37, .63, .88)]
            menfez(o, S, (a + b) / 2, .505, .95, .52, -.298); continue
        o.levha(S, a, b, .385, .425, Lu, L, -.32, "koyu", .02, .015, 2, r.random(), -.62); o.levha(S, a, b, .590, .625, Lu, L, -.32, "koyu", .02, .015, 2, r.random(), -.62); o.levha(S, a, b, .428, .587, Lu, L, -.48, "cam_y" if oda else "pencere", .10, .008, 2, r.random(), -.49 if oda else -.62)
        for q in (a, b):                                                   # dikmeler
            if q in (a0, a1): continue
            p, nn, t, u = zemin(S, q, .507, -.42); o.kutu(p, (.22, .175 * L, .085), "gri_y", np.array([nn, u, t]), .012); [civata(o, p + nn * .11 + u * s * .175 * L * .42, nn, .013) for s in (-1, 1)]
        for v in (.434, .581): p, nn, t, u = zemin(S, (a + b) / 2, v, -.455); o.kutu(p, (.07, .055, (b - a) * R), "titan", np.array([nn, u, t]), .008)      # cam çıtaları
    for v, kal, m in ((.378, .055, "bakir"), (.630, .05, "boru")): kablo(o, S, [(a0 + (a1 - a0) * q, v) for q in np.linspace(.004, .996, 7)], kal, m, -.24, 1.3)
    for k in (0, 1): p, nn, t, u = zemin(S, a0 + .035 if k else a1 - .035, vr(R + 1.5), .134); E = np.array([nn, u, t]); yuvar(o, p, nn, t, u, .34, .46, .05, -.02, .04, "titan", .01); o.donel([(.03, .125), (.10, .12), (.105, .10), (.03, .098)], "celik", 20, p, nn); o.kure(p + nn * .13, .095, "isik_kirmizi" if (no + k) % 2 else "isik_firuze", 16, 10); [o.boru([p + nn * .04 + (t * math.cos(q) + u * math.sin(q)) * .12, p + nn * .20 + (t * math.cos(q) + u * math.sin(q)) * .115, p + nn * .262], .007, "celik", 5) for q in np.arange(4) * TAU / 4 + .4]; cevre_civata(o, p, nn, t, u, .27, .39, .14, .04, .011)
    # adın çevresi: tutamak rayları, kapaklar, menfezler, kablolar
    for x0, x1, v in ((-7.4, -4.9, .350), (-1.1, 1.6, .350), (3.4, 5.6, .350), (8.4, 10.6, .350), (-11.4, -9.3, .028), (-3.6, -.8, .028), (6.8, 9.0, .028)): tutamak(o, S, am + x0 / 40, am + x1 / 40, v, v)
    for x in (-8.35, 7.75): tutamak(o, S, am + x / 40, am + x / 40, .07, .30)
    kapak(o, S, am + 9.55 / 40, .185, .92, 1.35); kapak(o, S, am - 10.3 / 40, .20, .92, 1.35)
    for x, v, w, h in ((11.6, .105, .85, .42), (11.6, .245, .85, .42), (-12.0, .11, .8, .40), (-6.7, .335, .62, .20), (6.55, .335, .62, .20)): menfez(o, S, am + x / 40, v, w, h)
    kablo(o, S, [(am + 13.4 / 40, .06), (am + 10.9 / 40, .06), (am + 10.6 / 40, .02)], .020, "boru"); kablo(o, S, [(am + 13.4 / 40, .315), (am + 8.6 / 40, .325), (am + 8.3 / 40, .372)], .016, "koyu"); kablo(o, S, [(am - 8.9 / 40, .012), (am - 8.9 / 40, .20), (am - 9.0 / 40, .36)], .022, "bakir"); kablo(o, S, [(am - 13.4 / 40, .30), (am - 11.3 / 40, .30), (am - 11.2 / 40, .372)], .016, "folyo_g")
    for x, v in ((8.55, .09), (-7.9, .30), (12.8, .175), (-12.95, .24), (6.4, .06), (-6.5, .06)):      # küçük alıcı kutuları ve antenler
        p, nn, t, u = zemin(S, am + x / 40, v, .134); E = np.array([nn, u, t]); d = r.uniform(.07, .15); o.kutu(p + nn * d / 2, (d, r.uniform(.14, .30), r.uniform(.16, .36)), r.choice(["gri_y", "titan", "koyu"]), E, .012); cevre_civata(o, p, nn, t, u, .40, .36, .36, 0, .010)
        if r.random() < .6: o.boru([p + nn * d, p + nn * (d + .34)], [.010, .005], "celik", 6); o.kure(p + nn * (d + .35), .017, "celik", 8, 6)


def projektorler(o, kol, don, am):
    """Adı alttan aydınlatan küçük lambalar."""
    from gemi import serit, BLOK
    S, L = serit(BLOK, 2)
    for k, x in enumerate((-5.3, -1.95, 2.0, 5.2)):
        a = am + x / 40; p, n, t, u = zemin(S, a, .362, .134); c = p + n * .30 - u * .02; yon = birim(-u * 1. - n * .235); o.kutu(p + n * .012, (.024, .13, .18), "titan", np.array([n, u, t]), .006); [o.boru([p + t * s * .06, p + n * .19 + t * s * .085, c + t * s * .085], .010, "celik", 6) for s in (-1, 1)]
        o.donel([(-.085, .03), (-.08, .062), (.02, .080), (.085, .085), (.088, .076), (.05, .070)], "gri_y", 22, c, yon); o.donel([(.055, .071), (.055, .001)], "projektor", 20, c, yon); lamba(kol, don, f"Projektör {k}", "SPOT", 95., (1., .80, .56), c + yon * .10, yon, spot_size=math.radians(104), spot_blend=.85, shadow_soft_size=.05)


def pah(o, am):
    """Dış pah ve sırt: ray, kablo, küçük kutular."""
    from gemi import serit, BLOK, YB
    r = o.r; a0, a1 = am - YB, am + YB; S, L = serit(BLOK, 1); h0 = .155
    for k in range(6): a = a0 + .02 + (a1 - a0 - .04) * k / 6; tutamak(o, S, a + .012, a + .052, .93, .93, h0)
    for x in (-10.8, -4.9, 1.4, 7.9): tutamak(o, S, am + x / 42, am + x / 42, .22, .80, h0)
    kablo(o, S, [(a0 + (a1 - a0) * q, .055) for q in np.linspace(.01, .99, 7)], .045, "bakir", h0 - .02, .9); kablo(o, S, [(a0 + (a1 - a0) * q, .085) for q in np.linspace(.01, .99, 7)], .028, "boru", h0 - .02, .9)
    for x, w, h in ((-7.9, .9, .6), (4.6, 1.1, .5), (10.8, .8, .5)): menfez(o, S, am + x / 42, r.uniform(.35, .6), w, h, h0)
    for x in (-2.3, 9.4): kapak(o, S, am + x / 42, .52, .8, 1.1, h0, False)
    for _ in range(26):
        a, v = r.uniform(a0 + .02, a1 - .02), r.uniform(.14, .88); p, n, t, u = zemin(S, a, v, h0 - .01); d = r.uniform(.05, .20); o.kutu(p + n * d / 2, (d, r.uniform(.12, .5), r.uniform(.12, .6)), r.choice(["gri_y", "beyaz_y", "titan", "koyu"]), np.array([n, u, t]), .015)
    for i, v0, v1 in ((0, .30, .70),):
        S2, L2 = serit(BLOK, i)
        for _ in range(60): a, v = r.uniform(a0 + .01, a1 - .01), r.uniform(v0, v1); p, n, t, u = zemin(S2, a, v, .18); d = r.uniform(.08, .5); o.kutu(p + n * d / 2, (d, r.uniform(.1, .7), r.uniform(.1, .9)), r.choice(["gri_y", "koyu", "titan", "folyo_g"]), np.array([n, u, t]), .02)
        for v in (.12, .20, .80, .88): kablo(o, S2, [(a0 + (a1 - a0) * q, v + r.uniform(-.01, .01)) for q in np.linspace(.01, .99, 9)], r.uniform(.025, .05), r.choice(["boru", "bakir", "titan"]), .09, 1.1)
        for k in range(5): a = a0 + (a1 - a0) * (k + .3) / 5; tutamak(o, S2, a, a + .05, .05, .05, .10); tutamak(o, S2, a + .02, a + .07, .95, .95, .10)


def makine(o, am):
    """Makine bölmesinin yakın planı: ince borular, flanşlar, hortumlar, etiketli kutular."""
    from gemi import serit, MAKINE, YM
    r = o.r; a0, a1 = am - YM, am + YM
    for i in (0, 1, 2):
        S, L = serit(MAKINE, i)
        for _ in range(150):
            a, v = r.uniform(a0 + .004, a1 - .004), r.uniform(.03, .97); p, n, t, u = zemin(S, a, v, .02); d = r.uniform(.05, .55); b = r.uniform(.05, .34), r.uniform(.05, .42); m = r.choice(["gri_y", "koyu", "titan", "beyaz_y", "boru", "bakir", "folyo_g", "kirmizi"], p=[.26, .22, .17, .15, .09, .05, .04, .02]); E = np.array([n, u, t]); o.kutu(p + n * d / 2, (d, *b), m, E, .01)
            if min(b) > .14: [civata(o, p + n * d + u * sx * (b[0] / 2 - .03) + t * sy * (b[1] / 2 - .03), n, .010, "titan") for sx in (-1, 1) for sy in (-1, 1)]
        for _ in range(9):                                                 # flanşlı ince borular
            v = r.uniform(.06, .94); q = r.uniform(.018, .055); h = r.uniform(.30, .62); m = r.choice(["boru", "bakir", "titan", "folyo_g", "celik"]); kablo(o, S, [(a0 + .002, v), (am + r.uniform(-.05, .02), v), (am + r.uniform(.03, .06), min(.97, max(.03, v + r.uniform(-.08, .08)))), (a1 - .002, min(.97, max(.03, v + r.uniform(-.08, .08))))], q, m, h, .7)
            for x in (-.06, .03): p, n, t, u = zemin(S, am + x, v, h + q); o.donel([(-.05, q), (-.05, q * 1.9), (-.012, q * 1.9), (-.012, q * 1.7), (.012, q * 1.7), (.012, q * 1.9), (.05, q * 1.9), (.05, q)], "celik", 14, p, t)
        for _ in range(7):                                                 # sarkan hortumlar
            a, b = r.uniform(a0 + .01, am), r.uniform(am, a1 - .01); v, w = r.uniform(.1, .9, 2); k = np.linspace(0, 1, 15); p, n = S(a + (b - a) * k, v + (w - v) * k); o.boru(p + n * (.12 + .42 * np.sin(np.pi * k) ** .7)[:, None], r.uniform(.012, .026), r.choice(["koyu", "kirmizi", "boru", "sari"], p=[.55, .15, .2, .1]), 7)
    S, L = serit(MAKINE, 1); tutamak(o, S, a0 + .012, a1 - .012, .5, .5, .42); S, L = serit(MAKINE, 2); tutamak(o, S, a0 + .012, a1 - .012, .10, .10, .42)


# ---------------------------------------------------------------- odalar
Y0, Y1 = -6.98, -4.35; Z0, Z1 = -2.36, -.10; XP = lambda k: yol.RT * math.radians(20.4) * (2 * k / 15 - 1); ESIK = yol.RT - 38.54      # camın içi, arka duvar; taban, tavan; k. pencere sınırı; pencere eşiği


def kedi(o, x, y, z, m="k_gri"):
    """Pencere önünde oturan kedi (kuyruğu ayrı parça)."""
    o.kure((x, y, z + .13), .105, m, 16, 12, (.82, .95, 1.30)); o.kure((x, y - .035, z + .20), .075, m, 14, 10, (.85, .85, 1.25)); c = np.array([x, y - .05, z + .325]); o.kure(c, .070, m, 16, 12, (1.05, .92, .92))
    for s in (-1, 1): o.donel([(0, .026), (.030, .017), (.055, .002)], m, 8, c + (s * .038, .005, .045), (s * .18, -.05, 1.)); o.boru([(x + s * .045, y - .075, z + .16), (x + s * .042, y - .085, z + .015)], [.024, .019], m, 7); o.kure((x + s * .042, y - .098, z + .014), .023, m, 8, 6, (1, 1.4, .7)); o.kure(c + (s * .028, -.060, .010), .0105, "sari", 8, 6)
    o.kure(c + (0, -.066, -.012), .012, "k_pembe", 7, 5)


def tuy(o, kol, n, boy, renk):
    """Nesnenin yumuşak kürelerine ve borularına kısa tüy eker (gözler, burun hariç)."""
    me = o.data; r = np.random.default_rng(3); V = np.array([v.co for v in me.vertices]); ad = [m.name for m in me.materials]; F = [p for p in me.polygons if "gri" in ad[p.material_index].lower() and len(p.vertices) == 4]; Q = np.array([list(p.vertices) for p in F]); N = np.array([p.normal for p in F]); al = np.array([p.area for p in F]); i = r.choice(len(F), n, p=al / al.sum()); a, b = r.random((2, n, 1)); P = (V[Q[i, 0]] * (1 - a) + V[Q[i, 1]] * a) * (1 - b) + (V[Q[i, 3]] * (1 - a) + V[Q[i, 2]] * a) * b; asagi = P * (0, 1, 1); asagi = asagi / np.maximum(np.linalg.norm(asagi, axis=1, keepdims=True), 1e-6) if abs(P).max() > 5 else np.tile((0, 0, -1.), (n, 1)); d_ = N[i] * .75 + asagi * .75 + r.normal(0, .22, (n, 3)); d_ /= np.linalg.norm(d_, axis=1, keepdims=True); L = boy * r.uniform(.7, 1.2, (n, 1)); S = np.stack([P + d_ * L * q + asagi * L * .35 * q * q for q in (0, .4, .75, 1.)], 1); cu = bpy.data.hair_curves.new(o.name + " tüy"); cu.add_curves([4] * n); cu.attributes["position"].data.foreach_set("vector", S.astype(np.float32).ravel()); ra = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", np.tile(np.float32([.0006, .0005, .0004, .0002]), n)); w = bpy.data.objects.new(o.name + " tüy", cu); kol.objects.link(w); w.parent = o
    m, nt, NN = bahce.malzeme.yeni(o.name + " tüyü"); nt.links.new(NN("ShaderNodeBsdfHairPrincipled", {"Color": (*renk, 1), "Roughness": .5, "Random Roughness": .2}, parametrization="COLOR").outputs[0], NN("ShaderNodeOutputMaterial").inputs[0]); cu.materials.append(m); return w


def oda_kabugu(o, x0, x1, duvar, taban):
    b = bahce.duz_kare; n = 6; b(o, x0, x1, Y0, Y1, Z0, taban, n)
    o.ekle([(x, y, z) for x in np.linspace(x0, x1, n + 1) for y, z in ((Y1, Z0), (Y1, Z1), (Y0, Z1))], [f for i in range(n) for f in ((3 * i, 3 * i + 1, 3 * i + 4, 3 * i + 3), (3 * i + 1, 3 * i + 2, 3 * i + 5, 3 * i + 4))], duvar, .5)
    for x, s in ((x0, 1), (x1, -1)): o.kutu((x + s * .03, (Y0 + Y1) / 2, (Z0 + Z1) / 2), (.06, Y1 - Y0, Z1 - Z0), duvar, None, .005)
    o.kutu(((x0 + x1) / 2, Y0 + .03, (Z0 + ESIK) / 2), (x1 - x0, .06, ESIK - Z0), duvar, None, .004); o.kutu(((x0 + x1) / 2, Y0 + .16, ESIK - .02), (x1 - x0 - .1, .36, .05), "sandik", None, .01)      # pencere altı ve eşik
    for x in np.arange(x0 + .5, x1, 1.05): o.kutu((x, (Y0 + Y1) / 2, Z1 - .05), (.09, Y1 - Y0, .09), "sandik", None, .01)                                                                            # tavan kirişleri


def saksi(o, x, y, z, q=.10, n=90, mat="yaprak", cicek=None):
    o.donel([(0, q * .72), (q * 1.45, q), (q * 1.45, q * .86), (q * 1.2, .001)], "karo", 14, (x, y, z), (0, 0, 1)); C = bahce.kume3(o.r, (x, y, z + q * 2.5), (q * 1.5, q * 1.2, q * 1.4), n, .2); bahce.yapraklar(o, C, n, q * 1.05, q * .5, mat, (-.3, 1.2))
    if cicek: [o.kure(p, q * .17, cicek, 7, 5, (1, 1, .7)) for p in bahce.kume3(o.r, (x, y - .03, z + q * 2.9), (q * 1.5, q * 1.2, q * 1.3), 11, .8)]


def perde(o, x0, x1, mat, y=Y0 + .30):
    n = max(8, int((x1 - x0) / .035)); x = np.linspace(x0, x1, n); w = .035 * np.sin(x * 46 + np.sin(x * 9)); z = np.linspace(Z1 - .10, ESIK - .32, 5); V = np.stack([np.tile(x, 5), np.concatenate([y + w * (.6 + .4 * k / 4) for k in range(5)]), np.repeat(z, n)], 1); o.ekle(V, [(k * n + i, k * n + i + 1, (k + 1) * n + i + 1, (k + 1) * n + i) for k in range(4) for i in range(n - 1)], mat, .6)


def mutfak(o, x0, x1):
    r = o.r; oda_kabugu(o, x0, x1, "duvar", "karo")
    o.ekle([(x0 + .1, Y1 - .012, Z0 + .92), (x1 - .1, Y1 - .012, Z0 + .92), (x1 - .1, Y1 - .012, Z0 + 1.42), (x0 + .1, Y1 - .012, Z0 + 1.42)], [(3, 2, 1, 0)], "cini", .5); o.kutu(((x0 + x1) / 2, Y1 - .31, Z0 + .43), (x1 - x0 - .2, .58, .86), "sandik", None, .01); o.kutu(((x0 + x1) / 2, Y1 - .32, Z0 + .885), (x1 - x0 - .15, .64, .05), "porselen", None, .01)
    for x in np.arange(x0 + .4, x1 - .3, .62): o.kutu((x, Y1 - .61, Z0 + .45), (.56, .02, .70), "tahta", None, .006); o.boru([(x - .10, Y1 - .635, Z0 + .74), (x + .10, Y1 - .635, Z0 + .74)], .008, "celik", 6)
    for z in (Z0 + 1.50, Z0 + 1.86):                                       # raflar: kavanozlar, tabaklar
        o.kutu(((x0 + x1) / 2 - .6, Y1 - .13, z), (x1 - x0 - 1.7, .24, .03), "sandik", None, .005); x = x0 + .3
        while x < x1 - 1.6: q = r.uniform(.035, .062); h = r.uniform(.10, .22); o.donel([(0, q), (h, q), (h + .012, q * .7), (h + .03, q * .7), (h + .03, .001)], r.choice(["porselen", "karo", "k_sari", "bakir", "cay", "k_kahve", "k_yesil", "sandik", "k_kirmizi", "k_beyaz", "k_firuze"], p=[.17, .15, .08, .12, .14, .09, .07, .07, .04, .04, .03]), 12, (x, Y1 - .13, z + .015), (0, 0, 1)); x += 2 * q + r.uniform(.02, .09)
    o.boru([(x1 - 1.9, Y1 - .42, Z1 - .32), (x1 - .2, Y1 - .42, Z1 - .32)], .012, "celik", 7)
    for i, x in enumerate(np.arange(x1 - 1.75, x1 - .3, .33)): q = .10 + .035 * ((i * 7) % 3) / 2; o.boru([(x, Y1 - .42, Z1 - .33), (x, Y1 - .42, Z1 - .62)], .010, "bakir", 6); o.donel([(0, .001), (.004, q), (.05, q * 1.05), (.05, q * .98), (.012, q * .9), (.010, .001)], "bakir", 20, (x, Y1 - .40, Z1 - .70), (0, 1, 0))
    c = np.array([x0 + 1.5, Y1 - .34, Z0 + .915]); o.donel([(0, .13), (.03, .15), (.12, .125), (.15, .085), (.16, .105), (.24, .088), (.28, .04), (.30, .014), (.315, .001)], "celik", 24, c, (0, 0, 1)); o.boru([c + (.12, 0, .07), c + (.21, 0, .15)], [.02, .011], "celik", 7); o.boru([c + (-.10, 0, .13), c + (-.19, 0, .11), c + (-.17, 0, .03)], .011, "siyah", 6)       # çaydanlık
    for k in range(3): p = np.array([x0 + .55 + .5 * k, Y1 - .20, Z1 - .28]); o.boru([p, p - (0, 0, .62)], .006, "k_beyaz", 5); [o.kure(p + (r.normal(0, .02), r.normal(0, .02), -.06 - .046 * i), .026, "domates" if k != 1 else "limon", 8, 6, (1, 1, 1.5)) for i in range(12)]          # kurutulmuş biber
    for x, y in ((x0 + 1.35, -5.75), (x1 - 1.95, -5.75), (x1 - 1.22, -6.62)): o.boru([(x, y, Z1), (x, y, Z1 - .24)], .006, "siyah", 5); o.donel([(.0, .15), (.05, .13), (.13, .04), (.14, .02)], "k_kirmizi", 24, (x, y, Z1 - .36), (0, 0, 1)); o.kure((x, y, Z1 - .34), .046, "ampul", 12, 8)
    c = (x0 + 2.75, -6.15, Z0 + .84); o.donel([(-.03, .48), (0, .48), (.004, .46), (.004, .001)], "tahta", 32, c, (0, 0, 1)); o.boru([(c[0], c[1], Z0), (c[0], c[1], c[2] - .03)], [.20, .05], "sandik", 10)
    for q in ((-.20, -.12), (.17, .05)): p = np.array([c[0] + q[0], c[1] + q[1], c[2] + .006]); o.donel([(0, .062), (.012, .066), (.006, .001)], "porselen", 16, p, (0, 0, 1)); o.donel([(.012, .018), (.045, .024), (.070, .018), (.100, .027), (.092, .001)], "cay", 12, p, (0, 0, 1))
    x = x1 - .068; o.ekle([(x, -6.52, -1.62), (x, -4.98, -1.62), (x, -4.98, -.52), (x, -6.52, -.52)], [(0, 1, 2, 3)], "kilim", .5, [(0, 0), (1, 0), (1, 1), (0, 1)]); o.boru([(x - .02, -6.60, -.50), (x - .02, -4.90, -.50)], .016, "sandik", 7)
    for q in np.linspace(-6.50, -5.0, 38): o.boru([(x - .002, q, -1.62), (x - .004, q + r.normal(0, .006), -1.70)], .005, "k_beyaz", 4)
    baglama(o, (x1 - .55, Y1 - .10, -1.28)); c = np.array([x1 - 1.05, Y1 - .02, -.42]); o.donel([(0, .15), (.035, .15), (.04, .135), (.028, .13), (.028, .001)], "sandik", 28, c, (0, -1, 0)); o.donel([(.030, .128), (.030, .001)], "porselen", 24, c, (0, -1, 0)); [o.boru([c + (0, -.036, 0), c + (math.sin(a) * L, -.036, math.cos(a) * L)], .004, "siyah", 4) for a, L in ((2.1, .062), (.55, .095))]
    for y, z, w, h in ((-5.95, -.36, .20, .15), (-5.55, -.33, .15, .19), (-5.18, -.37, .22, .16)): o.kutu((x - .008, y, z), (.02, w + .03, h + .03), "sandik", None, .004); o.kutu((x - .016, y, z), (.012, w, h), "k_beyaz", None, .002); [o.kure((x - .022, y + dy, z - .02 + dz), q, m, 10, 8, (.15, 1, 1.2)) for dy, dz, q, m in ((-.04, .0, .024, "ten"), (.03, .012, .024, "ten"), (-.04, -.04, .034, "k_mavi"), (.03, -.034, .036, "k_kirmizi"))]
    saksi(o, x0 + .45, Y0 + .19, ESIK, .085, 90, "yaprak", "k_kirmizi"); saksi(o, x0 + .80, Y0 + .20, ESIK, .07, 70, "yaprak2"); saksi(o, x1 - .35, Y0 + .19, ESIK, .09, 100, "yaprak", "k_pembe"); perde(o, x0 + .08, x0 + .30, "k_beyaz"); perde(o, x1 - .26, x1 - .08, "k_beyaz")


def cocuk_odasi(o, x0, x1):
    r = o.r; oda_kabugu(o, x0, x1, "k_mavi_a", "tahta")
    for k, z in enumerate((.42, 1.28)):                                    # ranza
        o.kutu((x1 - 1.05, Y1 - .48, Z0 + z), (1.75, .86, .09), "sandik", None, .01); o.kutu((x1 - 1.05, Y1 - .48, Z0 + z + .10), (1.66, .80, .13), "k_beyaz", None, .05); o.kutu((x1 - 1.30, Y1 - .48, Z0 + z + .15), (1.15, .82, .10), ("k_kirmizi", "k_firuze")[k], None, .045); o.kure((x1 - .42, Y1 - .48, Z0 + z + .20), .17, "k_sari", 14, 8, (.8, 1.35, .45))
    for x in (x1 - 1.92, x1 - .18): [o.boru([(x, y, Z0), (x, y, Z0 + 1.62)], .032, "sandik", 8) for y in (Y1 - .06, Y1 - .90)]
    o.kutu((x0 + 1.25, Y1 - .17, Z0 + .95), (2.1, .30, .03), "sandik", None, .005); o.kutu((x0 + 1.25, Y1 - .17, Z0 + 1.36), (2.1, .30, .03), "sandik", None, .005)
    for i in range(15): x = x0 + .32 + .133 * i; m = r.choice(["k_kirmizi", "k_sari", "k_firuze", "kaucuk", "k_yesil", "k_mor", "k_pembe"]); z = Z0 + (.97 if i % 2 else 1.38); (o.kure((x, Y1 - .17, z + .07), .065, m, 12, 9) if i % 3 == 0 else o.kutu((x, Y1 - .17, z + .06), (.10, .12, .12), m, None, .012))
    c = np.array([x0 + 2.15, -5.70, Z1 - .62]); o.boru([c + (0, 0, .62), c + (0, 0, .05)], .004, "k_beyaz", 4); o.kure(c, .115, "ampul_y", 20, 14)                                                                      # kâğıt gezegenler
    for k, (q, w, m, z) in enumerate(((.26, .034, "k_mavi", .05), (.40, .046, "k_kirmizi", -.06), (.56, .060, "k_sari", .03), (.72, .040, "k_firuze", -.10))): a = k * 2.2 + .6; p = c + (q * math.cos(a), q * math.sin(a), z); o.boru([p + (0, 0, .58 - z), p], .003, "k_beyaz", 4); o.kure(p, w, m, 14, 10); (o.donel([(-.003, w * 1.35), (-.003, w * 1.9), (.003, w * 1.9), (.003, w * 1.35)], "k_beyaz", 24, p, (.3, .2, 1)) if k == 2 else None)
    bahce.ampuller(o, (x0 + .1, Y0 + .34, Z1 - .14), (x1 - .1, Y0 + .34, Z1 - .14), 13, .12)
    o.kutu((4.45, -6.40, Z0 + .28), (2.0, .42, .06), "sandik", None, .01); [o.kutu((4.45 + s * .85, -6.40, Z0 + .125), (.07, .38, .25), "sandik", None, .01) for s in (-1, 1)]; o.kutu((3.86, -6.42, Z0 + .40), (.46, .36, .19), "k_firuze", None, .05)                                              # çocukların üstüne çıktığı sıra
    p = np.array([x1 - .40, Y0 + .20, ESIK + .01]); o.donel([(-.055, .100), (-.035, .118), (.035, .118), (.055, .100), (.050, .088), (-.050, .088)], "k_beyaz", 36, p + (0, 0, .135), (.42, .90, .10)); o.boru([p + (-.060, -.130, .118), p + (.060, .130, .152)], .020, "k_kirmizi", 8); [o.boru([p + (0, 0, .135), p + (a, -a * .47, .135 + b)], .007, "k_gri", 5) for a, b in ((.075, .0), (-.075, 0.), (0, .085), (0, -.085))]; o.kutu(p + (0, 0, .012), (.10, .08, .024), "sandik", None, .004)                 # oyuncak gemi: küçük bir halka
    perde(o, x0 + .08, x0 + .42, "k_sari"); perde(o, x1 - .22, x1 - .06, "k_sari"); y = Y1 - .012
    def resim(x, z, w, h, *sek):                                           # duvara iğnelenmiş çocuk resmi: (dx, dz, dış yarıçap, iç yarıçap, basıklık, renk)
        e = r.normal(0, .05); c, s = math.cos(e), math.sin(e); o.ekle([(x + a * w / 2 * c - b * h / 2 * s, y, z + a * w / 2 * s + b * h / 2 * c) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], "k_beyaz", .9)
        for i, (dx, dz, r1, r0, bs, m) in enumerate(sek): a = np.linspace(0, TAU, 25)[:-1]; ya = y - .003 - .002 * i; V = np.concatenate([np.stack([x + dx + q * np.cos(a), np.full(24, ya), z + dz + q * bs * np.sin(a)], 1) for q in (r1, max(r0, .0005))]); o.ekle(V, [(j, (j + 1) % 24, 24 + (j + 1) % 24, 24 + j) for j in range(24)], m, .5)
    resim(3.35, -.66, .56, .42, (0, 0, .165, .10, .36, "k_sari"), (0, 0, .095, 0, 1., "siyah"), (0, 0, .125, .105, 1., "kaucuk")); resim(3.98, -.70, .44, .52, (0, .04, .15, .10, 1., "k_mavi"), (0, .04, .03, 0, 1., "k_kirmizi"), (-.12, -.17, .05, 0, 1., "k_yesil")); resim(2.72, -.62, .40, .30, (.0, .0, .09, 0, 1., "k_sari"), (0, 0, .13, .115, 1., "kaucuk")); resim(4.55, -.52, .34, .42, (0, -.05, .10, 0, .7, "k_firuze"), (0, .09, .055, 0, 1., "k_pembe"), (-.02, .10, .012, 0, 1., "siyah"), (.03, .10, .012, 0, 1., "siyah"))
    for _ in range(46): x, z = r.uniform(x0 + .3, x1 - .3), r.uniform(-.55, -.14); q = r.uniform(.014, .034); a = np.arange(10) * TAU / 10 + r.random(); w = np.where(np.arange(10) % 2, .42, 1.) * q; o.ekle(np.stack([x + w * np.cos(a), np.full(10, y - .004), z + w * np.sin(a)], 1), [tuple(range(10))], "yildiz", .5)      # parlayan yıldızlar


def kitaplik(o, x0, x1):
    r = o.r; oda_kabugu(o, x0, x1, "duvar", "tahta"); ren = ["k_kirmizi", "k_kahve", "k_mavi", "k_yesil", "k_sari", "k_beyaz", "k_mor", "k_gri", "sandik", "k_firuze"]
    for z in np.arange(Z0 + .08, Z1 - .30, .36):
        o.kutu(((x0 + x1) / 2, Y1 - .14, z), (x1 - x0 - .15, .27, .03), "sandik", None, .005); x = x0 + .15
        while x < x1 - .15:
            w = r.uniform(.022, .052); h = r.uniform(.20, .30)
            if r.random() < .06: x += r.uniform(.08, .22); continue
            o.kutu((x + w / 2, Y1 - .15 - r.uniform(0, .02), z + .015 + h / 2), (w, r.uniform(.15, .20), h), r.choice(ren), None, .004); x += w + .002
    for x in np.linspace(x0 + .06, x1 - .06, 6): o.kutu((x, Y1 - .14, (Z0 + Z1) / 2), (.035, .29, Z1 - Z0), "sandik", None, .004)
    c = np.array([x0 + 1.2, -5.75, Z0]); o.kure(c + (0, 0, .40), .42, "k_yesil", 20, 12, (1, .95, .42)); o.kure(c + (0, .34, .80), .40, "k_yesil", 20, 12, (1, .36, .95)); [o.kure(c + (s * .42, 0, .56), .13, "k_yesil", 14, 10, (1, 2.6, 1)) for s in (-1, 1)]                          # koltuk
    q = np.array([x0 + .55, -5.55, Z0]); o.boru([q, q + (0, 0, 1.55)], .014, "bakir", 7); o.donel([(0, .19), (.20, .12), (.20, .11), (.0, .18)], "abajur", 24, q + (0, 0, 1.42), (0, 0, 1)); o.kure(q + (0, 0, 1.50), .05, "ampul", 10, 8)
    p = np.array([x1 - 1.2, Y0 + .20, ESIK + .01]); o.donel([(0, .075), (.012, .07), (.02, .012), (.06, .010)], "bakir", 18, p, (0, 0, 1)); o.kure(p + (0, 0, .185), .125, "dunya", 28, 18); a = np.linspace(-1.25, 1.75, 16); o.boru([p + (0, .142 * math.cos(k) * .4, .185 + .142 * math.sin(k)) + np.array([.142 * math.cos(k) * .9, 0, 0]) for k in a], .007, "bakir", 6)      # yerküre
    for i, (x, h) in enumerate(((x0 + 2.2, .20), (x0 + 2.24, .23), (x0 + 2.29, .19))): o.kutu((x, Y0 + .2, ESIK + .01 + h / 2), (.036, .16, h), ren[i], None, .004)
    saksi(o, x0 + .40, Y0 + .19, ESIK, .09, 110, "yaprak"); saksi(o, x1 - .30, Y0 + .19, ESIK, .08, 80, "yaprak2", "k_beyaz"); perde(o, x0 + .08, x0 + .24, "k_kirmizi")


def fidelik(o, x0, x1):
    r = o.r; oda_kabugu(o, x0, x1, "k_beyaz", "karo")
    for z in (.30, .92, 1.54):
        o.kutu(((x0 + x1) / 2, Y1 - .30, Z0 + z), (x1 - x0 - .3, .55, .04), "celik", None, .005); n = 420; C = np.stack([r.uniform(x0 + .2, x1 - .2, n), r.uniform(Y1 - .54, Y1 - .06, n), Z0 + z + .06 + r.uniform(0, .20, n)], 1); bahce.yapraklar(o, C, n, .13, .06, "yaprak2" if z != .92 else "yaprak", (0, 1.3)); o.kutu(((x0 + x1) / 2, Y1 - .30, Z0 + z + .05), (x1 - x0 - .4, .48, .07), "karo", None, .01)
        if z > .5: o.boru([(x0 + .25, Y1 - .34, Z0 + z - .035), (x1 - .25, Y1 - .34, Z0 + z - .035)], .012, "ampul_f", 6)
    for x in np.arange(x0 + .4, x1 - .2, .43): saksi(o, x, Y0 + .19, ESIK, r.uniform(.065, .09), 90, "yaprak2" if r.random() < .5 else "yaprak", "domates" if r.random() < .5 else None)


def kur(kol, don, MT, yazi, F):
    """Yakın plan parçalarını kurar; hareketli parçaları döndürür (3. parçadan başlayarak: çocuğun kolu, kedinin kuyruğu, baba)."""
    from gemi import serit, BLOK, BLOKLAR as BA, MAKINELER as MA
    q = Orgu(901); am = BA[ODALI]; projektorler(q, kol, don, am); [pah(q, BA[k]) for k in BLOKLAR]; [makine(q, MA[k]) for k in MAKINELER]; n = q.nesne("Yakın ayrıntı", MT, kol); n.parent = don
    S0, L = serit(BLOK, 2); S = lambda u, v: S0(u, v); Lu = -(R + 2)
    for metin, boy, x, v, m in (("KURTARMA KAPAĞI", .13, 9.55, .315, "yazi"), ("ÇEK · ÇEVİR · İT", .085, 9.55, .055, "kirmizi"), ("BASINÇ 1 ATM", .20, 3.1, .338, "yazi"), ("TUTUNMA NOKTASI", .11, -.2, .322, "yazi"), ("DİKKAT · DÖNER HALKA", .20, -4.3, .042, "kirmizi"), ("HALAT 07", .20, 7.75, .345, "yazi"), ("KURTARMA KAPAĞI", .13, -10.3, .328, "yazi"), ("BÖLME 21", .26, 11.55, .175, "yazi"), ("HAVA", .15, -12.0, .165, "yazi"), ("SU", .15, 11.6, .30, "yazi"), ("5 2", .30, -7.55, .19, "firuze")): y = yazi(metin, boy, S, am + x / 40, v, Lu, -L, m, MT, kol, "Yakın yazı " + metin, F, .1375, 1.14); y.parent = don
    OM = bahce.hepsi(); OM.update(cini=cini(), kilim=kilim(), cam_ic=bahce.malzeme.camlar("Bardak camı", (.98, .99, .98), .93), yildiz=bahce.malzeme.isima("Yıldız", (.80, 1., .45), 1.3), ak=bahce.yalin("Ak saç", (.40, .385, .36), (.30, .29, .27), 30., .7, .3, .2), k_mavi_a=bahce.yalin("Oda mavisi", (.23, .36, .47), (.20, .32, .43), .8, .8, .2, .1), abajur=bahce.yalin("Abajur", (.95, .62, .30), None, 3., .8, .1, .05, 0, 1.6), ampul_y=bahce.yalin("Kâğıt güneş", (1., .60, .20), None, 6., .8, .1, .1, 0, 3.), ampul_f=bahce.malzeme.isima("Fide lambası", (1., .72, .92), 22.), dunya=bahce.yalin("Yerküre", (.03, .16, .42), (.16, .30, .09), 11., .35, .5, .1))
    ok = bpy.data.collections.new("Odalar"); kol.children.link(ok); o = Orgu(77); fidelik(o, XP(1), XP(4)); kitaplik(o, XP(4), XP(7) + .3); cocuk_odasi(o, XP(8) - .3, XP(11)); mutfak(o, XP(11), XP(14)); b = bahce.bagla(o, "Odalar", OM, ok, am); b.parent = don; b.pass_index = 1
    import beden
    kg = Orgu(6); kedi(kg, 8.62, Y0 + .20, ESIK + .006); b = bahce.bagla(kg, "Kedi", OM, ok, am); b.parent = don; b.pass_index = 1; tuy(b, ok, 15000, .011, (.20, .185, .165)).pass_index = 1
    kedi_k = Orgu(5); q = np.linspace(0, 1, 11); kedi_k.boru(np.stack([.04 * q + .055 * np.sin(q * 4.2), .02 * q, .27 * q], 1), .021 * (1 - .35 * q), "k_gri", 8); kuyruk = bahce.bagla(kedi_k, "Kedinin kuyruğu", OM, ok); tuy(kuyruk, ok, 3500, .014, (.17, .155, .14)); K = {}
    for ad in ("cocuk", "kiz", "nine", "dede", "anne", "baba"): K[ad] = beden.yukle(ad, ok); esya(ad, K[ad]["el"], OM, ok, K[ad]["ten"])
    L_ = [K["cocuk"]["on"], kuyruk] + [K[ad]["ten"] for ad in ("cocuk", "kiz", "nine", "dede", "anne", "baba")]      # yol.matrisler_yakin ile aynı sıra
    for i, k in enumerate(L_):
        for x in [k, *k.children_recursive]: x.pass_index = 3 + i
    M = yol.yer4(am, 10.25, -6.70, -.46, 0.); q = M[:3, 3]; l = lamba(kol, don, "Pencere önü lambası", "AREA", 15., (1., .72, .42), q, yol.yer4(am, 10.62, -6.42, -.86, 0.)[:3, 3] - q, shape="DISK", size=.16); l.light_linking.receiver_collection = ok
    for ad, x0, x1, guc, renk in (("Mutfak", XP(11), XP(14), 92., (1., .70, .40)), ("Çocuk odası", XP(8), XP(11), 78., (1., .76, .50)), ("Kitaplık", XP(4), XP(7), 62., (1., .60, .30)), ("Fidelik", XP(1), XP(4), 88., (1., .80, .88))):
        x = (x0 + x1) / 2; M = yol.yer4(am, x, -5.55, Z1 - .11, 0.); l = lamba(kol, don, ad, "AREA", guc, renk, M[:3, 3], -M[:3, 2], shape="RECTANGLE", size=1.7, size_y=3.6); l.light_linking.receiver_collection = ok
        l = lamba(kol, don, ad + " yüz", "AREA", guc * .30, renk, yol.yer4(am, x, Y0 + .16, Z1 - .12, 0.)[:3, 3], -M[:3, 2] * .62 - np.array([1., 0, 0]) * .78, shape="RECTANGLE", size=.12, size_y=4.4); l.light_linking.receiver_collection = ok
        l = lamba(kol, don, ad + " taşan", "AREA", guc * .16, renk, yol.yer4(am, x, Y0 + .02, (ESIK + Z1) / 2 - .2, 0.)[:3, 3], (1., 0, 0), shape="RECTANGLE", size=1.0, size_y=4.6)      # pencereden dışarı taşan ışık
    return L_


def baglama(o, p):
    """Duvarda asılı bağlama: armut gövde, uzun sap, burgular, teller."""
    p = np.asarray(p, float); t = np.linspace(0, 1, 15); w = .118 * np.sin(np.pi * t ** .72) ** .75 * (1 - .28 * t); a = np.linspace(0, math.pi, 11); V = np.concatenate([p + np.stack([np.cos(a) * b, .02 - np.sin(a) * b * .85 * 0 + np.sin(a) * b * .75, np.full(11, .40 * q)], 1) for b, q in zip(np.maximum(w, .002), t)]); o.ekle(V, [(11 * i + j, 11 * i + j + 1, 11 * i + 12 + j, 11 * i + 11 + j) for i in range(14) for j in range(10)], "sandik", .8); V = np.concatenate([p + np.array([[s * b, .018, .40 * q] for s in (-1, 1)]) for b, q in zip(np.maximum(w, .002), t)]); o.ekle(V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(14)], "tahta", .9)
    o.boru([p + (0, .012, .36), p + (0, .012, .98)], [.016, .013], "sandik", 8); [o.boru([p + (s * .034, .012, .90 + .022 * i), p + (-s * .010, .012, .90 + .022 * i)], .005, "siyah", 5) for i in range(4) for s in (-1, 1)]; [o.boru([p + (x, -.004, .06), p + (x, -.004, .90)], .0016, "bakir", 3) for x in (-.008, 0, .008)]; o.kutu(p + (0, .004, .085), (.075, .014, .010), "sandik", None, .002)


def kilim():
    """Duvar kilimi: iç içe eşkenar dörtgenler, kenar suyu; kök boya kırmızı, lacivert, krem."""
    m, nt, N = bahce.malzeme.yeni("Kilim"); q = N("ShaderNodeSeparateXYZ", {"Vector": N("ShaderNodeAttribute", attribute_name="uv2").outputs["Vector"]}).outputs; bol = lambda v, n: N.mat("DIVIDE", N.mat("FLOOR", N.mat("MULTIPLY", v, n)), n); u, v = bol(q[0], 96.), bol(q[1], 68.); a = N.mat("ABSOLUTE", N.mat("SUBTRACT", N.mat("FRACT", N.mat("MULTIPLY", u, 3.)), .5)); b = N.mat("ABSOLUTE", N.mat("SUBTRACT", N.mat("FRACT", N.mat("ADD", N.mat("MULTIPLY", v, 2.), .0)), .5)); e = N.mat("ADD", a, b); f = N.mat("FLOOR", N.mat("MULTIPLY", e, 9.)); r = lambda s: N.mat("COMPARE", N.mat("MODULO", f, 5.), s, .1)
    c = (.33, .030, .022); c = N.karis(r(1.), c, (.60, .50, .36)); c = N.karis(r(2.), c, (.020, .035, .110)); c = N.karis(r(3.), c, (.46, .20, .035)); c = N.karis(r(4.), c, (.035, .13, .10)); ke = N.mat("MINIMUM", N.mat("MINIMUM", u, N.mat("SUBTRACT", 1., u)), N.mat("MINIMUM", v, N.mat("SUBTRACT", 1., v))); su = N.mat("GREATER_THAN", N.mat("FRACT", N.mat("MULTIPLY", N.mat("ADD", u, v), 16.)), .5); c = N.karis(N.mat("LESS_THAN", ke, .085), c, N.karis(su, (.60, .50, .36), (.33, .030, .022))); c = N.karis(N.mat("LESS_THAN", ke, .025), c, (.020, .035, .110)); n = N("ShaderNodeTexNoise", {"Vector": N("ShaderNodeAttribute", attribute_name="duz").outputs["Vector"], "Scale": 90., "Detail": 3.}).outputs["Fac"]; c = N.karis(N.mat("MULTIPLY", n, .4), c, (.10, .07, .05)); s = N("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .95, "Sheen Weight": .2, "Specular IOR Level": .1}); nt.links.new(N("ShaderNodeBump", {"Height": n, "Distance": .006, "Strength": .6}).outputs[0], s.inputs["Normal"]); nt.links.new(s.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def bardak(o, p, u=(0, 0, 1), tabak=False):
    """İnce belli çay bardağı."""
    p = np.asarray(p, float); o.donel([(.004, .001), (.004, .0185), (.014, .0205), (.036, .0150), (.058, .0185), (.070, .0215), (.070, .001)], "cay", 20, p, u); o.donel([(0, .001), (0, .021), (.014, .0225), (.036, .0168), (.060, .0205), (.088, .0265), (.0885, .0250), (.071, .0222)], "cam_ic", 20, p, u)
    if tabak: o.donel([(-.004, .001), (-.004, .030), (.004, .052), (.006, .052), (-.001, .030), (-.001, .001)], "porselen", 24, p, u)


def esya(ad, el, OM, kol, kok):
    """Ellerde tutulanlar: çaydanlık, bardak, kitap, oyuncak ayı."""
    o = Orgu(3); sg, sl = el["Right"], el["Left"]
    if ad == "nine":
        c = sg[0] + np.array([.055, .010, -.085]); o.donel([(-.075, .001), (-.075, .052), (-.05, .070), (-.01, .072), (.03, .056), (.042, .038), (.050, .040), (.062, .026), (.068, .010), (.080, .012), (.086, .001)], "porselen", 26, c, (.25, .10, 1.)); o.boru([c + (.055, .010, -.02), c + (.105, .02, .012), c + (.135, .03, .050)], [.016, .011, .008], "porselen", 9); o.boru([c + (-.055, -.012, .035), c + (-.100, -.022, .045), c + (-.105, -.022, -.01), c + (-.066, -.014, -.045)], .0085, "porselen", 8); o.kure(c + (.070, .012, .0), .010, "k_kirmizi", 8, 6); bardak(o, sl[0] + np.array([.035, .012, -.035]), tabak=True)
    elif ad == "dede": bardak(o, sg[0] + np.array([.030, .035, -.050])); o.donel([(0, .001), (0, .034), (.010, .058), (.013, .058), (.004, .032), (.004, .001)], "porselen", 26, sl[0] + np.array([.03, 0, .022]), (-.1, .05, 1))
    elif ad == "anne": bardak(o, (sg[0] + sl[0]) / 2 + np.array([.030, 0, -.050]))
    elif ad == "baba":
        c = (sg[0] + sl[0]) / 2 + np.array([.05, 0, .045])
        for s in (-1, 1): E = np.array([birim((-.55, 0, .83)), birim((0, s, .16)), birim((.83, 0, .55))]); o.kutu(c + (0, s * .078, .012), (.020, .150, .215), "k_beyaz", E, .003); o.kutu(c + (.008, s * .079, 0.), (.008, .160, .228), "k_kirmizi", E, .002)
    elif ad == "kiz":                                                      # ayıcık
        c = sl[0] + np.array([.030, -.030, .015]); o.kure(c, .062, "k_kahve", 14, 10, (.85, 1, 1.15)); o.kure(c + (.012, 0, .098), .050, "k_kahve", 14, 10); o.kure(c + (.055, 0, .088), .020, "k_beyaz", 10, 8); [o.kure(c + (.0, s * .040, .138), .019, "k_kahve", 9, 7, (.6, 1, 1)) for s in (-1, 1)]; [o.kure(c + (.055, s * .017, .108), .0055, "siyah", 6, 5) for s in (-1, 1)]; o.kure(c + (.074, 0, .092), .006, "siyah", 6, 5); [o.boru([c + (.01, s * .05, .03), c + (.045, s * .085, -.005)], [.022, .018], "k_kahve", 8, True, .5) for s in (-1, 1)]; [o.boru([c + (.01, s * .03, -.05), c + (.055, s * .05, -.085)], [.026, .022], "k_kahve", 8, True, .5) for s in (-1, 1)]
    if o.V: bahce.bagla(o, ad + " eşya", OM, kol).parent = kok


def cini():
    """Mutfak duvarındaki çini: firuze karolar, arada kobalt ve beyaz."""
    m, nt, N = bahce.malzeme.yeni("Çini"); q = N("ShaderNodeSeparateXYZ", {"Vector": N("ShaderNodeAttribute", attribute_name="duz").outputs["Vector"]}); P = N("ShaderNodeCombineXYZ", {0: q.outputs[0], 1: q.outputs[2], 2: 0.}).outputs[0]
    b = N("ShaderNodeTexBrick", {"Vector": P, "Color1": (.012, .235, .27, 1), "Color2": (.03, .36, .38, 1), "Mortar": (.62, .58, .50, 1), "Scale": 1., "Mortar Size": .006, "Mortar Smooth": .1, "Bias": 0., "Brick Width": .165, "Row Height": .165}, offset=0.); f = N.mat("FLOOR", N.mat("DIVIDE", q.outputs[0], .165)); g = N.mat("FLOOR", N.mat("DIVIDE", q.outputs[2], .165)); d = N.mat("LESS_THAN", N.mat("FRACT", N.mat("DIVIDE", N.mat("ADD", f, N.mat("MULTIPLY", g, 2.)), 5.)), .19)
    u, v = N.mat("SUBTRACT", N.mat("FRACT", N.mat("DIVIDE", q.outputs[0], .165)), .5), N.mat("SUBTRACT", N.mat("FRACT", N.mat("DIVIDE", q.outputs[2], .165)), .5); yil = N.mat("LESS_THAN", N.mat("MINIMUM", N.mat("MAXIMUM", N.mat("ABSOLUTE", u), N.mat("ABSOLUTE", v)), N.mat("MULTIPLY", N.mat("ADD", N.mat("ABSOLUTE", u), N.mat("ABSOLUTE", v)), .7071)), .27)      # sekiz köşeli yıldız
    c = N.karis(N.mat("MULTIPLY", yil, N.mat("SUBTRACT", 1., N.mat("MULTIPLY", b.outputs["Fac"], 1.))), b.outputs["Color"], N.karis(d, (.56, .53, .47), (.020, .060, .30))); nt.links.new(N("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .16, "Specular IOR Level": .5}).outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m
