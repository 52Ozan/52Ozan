"""DEVRAN: zırhlı halka gemi. Özgün tasarım, bütünüyle kodla.

Eksen X'tir (burun +X). Altı büyük yaşam bloğu, aralarındaki makine bölmeleri ve körüklerle kalın bir halka kurar; halka YZ düzleminde
döner. Tek bir kalın köprü halkayı sekiz köşeli yıldız göbeğe bağlar. Göbekten geçen komuta gövdesi dönmez. Birim metre.
"""
import math, os
import numpy as np
import bpy, bmesh
from mathutils import Matrix
from orgu import Orgu, birim, koni
import malzeme

R = 38.0                              # halkanın orta yarıçapı
TAU = 2 * math.pi
BLOK = [(6.2, -5.0), (6.2, 5.0), (3.7, 7.6), (-3.5, 7.6), (-5.8, 5.3), (-5.8, -5.3), (-3.5, -7.6), (3.7, -7.6)]      # kesitler: (yarıçap farkı, x)
MAKINE = [(4.5, -5.0), (4.5, 5.0), (3.3, 6.1), (-3.3, 6.1), (-4.5, 5.0), (-4.5, -5.0), (-3.3, -6.1), (3.3, -6.1)]
BOYUN = [(3.4, -3.6), (3.4, 3.6), (2.5, 4.5), (-2.5, 4.5), (-3.4, 3.6), (-3.4, -3.6), (-2.5, -4.5), (2.5, -4.5)]
BIRIM = TAU / 6; YB, YM = math.radians(20.4), math.radians(6.2)      # blok ve makine bölmesinin yarım açıları
BLOKLAR = [(k + .5) * BIRIM for k in range(6)]; MAKINELER = [k * BIRIM for k in range(6)]


def eksenler(a): e = np.array([0, math.cos(a), math.sin(a)]); t = np.array([0, -math.sin(a), math.cos(a)]); return e, t
def serit(K, i): p, q = K[i], K[(i + 1) % len(K)]; return koni((R + p[0], p[1]), (R + q[0], q[1]))
def beyaz(r): z = r.random(); return ("beyaz" if z < .90 else "fildis" if z < .97 else "gri", r.random())
def makina(r): z = r.random(); return ("gri" if z < .46 else "koyu" if z < .80 else "titan" if z < .92 else "bakir", r.random())


def halka(o, K, a, da, kat, mat):
    """Kesiti saran kuşak: (açı farkı, büyütme) basamakları."""
    n = len(K); C = np.array(K); V = []
    for d, b in kat:
        u = birim(C); P = C + u * b
        for r, x in P: V.append((x, (R + r) * math.cos(a + da * d), (R + r) * math.sin(a + da * d)))
    o.ekle(V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(kat) - 1) for j in range(n)], mat)


def kapak(o, K, a, yon, mat, b=0.):
    C = np.array(K) + birim(np.array(K)) * b; V = [(x, (R + r) * math.cos(a), (R + r) * math.sin(a)) for r, x in C]; f = tuple(range(len(K))); o.ekle(V, [f if yon < 0 else f[::-1]], mat)


def yaysal(a0, a1, r, x, n=24): a = np.linspace(a0, a1, n); return np.stack([np.full_like(a, x), r * np.cos(a), r * np.sin(a)], 1)


BAHCE = set()
def yasam(o, am, no, yakin=False):
    """Yaşam bloğu: katmanlı seramik zırh, yanlarda gömük pencere kuşağı, içte bahçeye bakan tavan camı."""
    a0, a1 = am - YB, am + YB; r = o.r; Lu = R + 2
    for i in range(8):
        S, L = serit(BLOK, i)
        if i == 4: continue
        if yakin and i == 2:                                           # yakından görülen yüz: ince plakalar, gerçek odalar
            import yakin as Y
            for c, d in (((0, .412), (.602, 1)) if no == Y.ODALI else ((0, 1),)): o.yuzey(S, a0, a1, c, d, 44, 1, "alt", -.62, .5)
            Y.yan_yuz(o, S, L, Lu, a0, a1, no); continue
        o.yuzey(S, a0, a1, 0, 1, 44, 1, "alt", -.62 if i in (2, 6) else -.10, .5)
        if i == 0:                                                     # dış yüz: ısı karoları, bakım rayları
            o.kapla(S, a0, a1, .03, .30, R + 6.2, L, "koyu", .8, 1.6, .035, (.05, .10)); o.kapla(S, a0, a1, .70, .97, R + 6.2, L, "koyu", .8, 1.6, .035, (.05, .10)); o.kapla(S, a0, a1, .32, .68, R + 6.2, L, makina, .7, 2.6, .05, (.06, .34), .04)
            for v in (-1.9, 1.9): o.boru(yaysal(a0 + .02, a1 - .02, R + 6.55, v), .10, "celik", 6)
            for k in range(9): c = r.uniform(a0 + .05, a1 - .05); e, t = eksenler(c); o.kutu(np.array([r.uniform(-1.5, 1.5), 0, 0]) + e * (R + 6.55), (r.uniform(.5, 1.6), r.uniform(.3, .8), r.uniform(.5, 2.2)), r.choice(["gri", "koyu", "titan"]), np.array([[1, 0, 0], e, t]), .07)
        elif i in (1, 7):                                              # dış pah: kalın zırh
            for a, b in ((a0, am - .17), (am - .165, am + .165), (am + .17, a1)): o.kapla(S, a, b, .02, .98, Lu + 3, L, beyaz, 1.3, 4.2, .06, (.10, .16), .05)
            for k in range(2): c = am + (-.21 if k else .13) + r.uniform(-.04, .04); o.levha(S, c, c + r.uniform(.08, .14), .12, .88, Lu + 3, L, .42, "beyaz", .02, .12, 4, r.random())
        elif i in (2, 6):                                              # yan yüz: üst zırh, pencere kuşağı, alt zırh
            v = (lambda q: q) if i == 2 else (lambda q: 1 - q); b = lambda q0, q1: tuple(sorted((v(q0), v(q1))))
            for k in range(5): o.levha(S, a0 + (a1 - a0) * k / 5, a0 + (a1 - a0) * (k + 1) / 5, *b(.01, .37), Lu, L, .12, "beyaz", .05, .05, 4, r.random(), -.64)
            for k in range(7): o.kapla(S, a0 + (a1 - a0) * k / 7, a0 + (a1 - a0) * (k + 1) / 7, *b(.80, .99), Lu, L, beyaz, 1., 3.6, .05, (.10, .15), .05)
            for k in range(4): o.levha(S, a0 + (a1 - a0) * k / 4, a0 + (a1 - a0) * (k + 1) / 4, *b(.685, .79), Lu, L, .13, "firuze" if k in (1, 2) else "beyaz", .05, .05, 4, .5)
            for k in range(6): o.levha(S, a0 + (a1 - a0) * k / 6, a0 + (a1 - a0) * (k + 1) / 6, *b(.635, .68), Lu, L, .16, "gri", .04, .04, 3, r.random(), -.64)
            n = 15; bas = lambda q: a0 + (a1 - a0) * q / n
            for k in range(n):                                         # gömük pencereler
                if k in (0, 7, 14): o.levha(S, bas(k), bas(k + 1), *b(.385, .625), Lu, L, -.30, "gri", .06, .05, 2, r.random(), -.62); continue
                o.levha(S, bas(k), bas(k + 1), *b(.385, .43), Lu, L, -.34, "koyu", .02, .03, 2, r.random(), -.62); o.levha(S, bas(k), bas(k + 1), *b(.585, .625), Lu, L, -.34, "koyu", .02, .03, 2, r.random(), -.62); o.levha(S, bas(k), bas(k + 1), *b(.44, .575), Lu, L, -.50, "pencere", .16, .02, 2, r.random(), -.62)
            s = 1 if i == 2 else -1
            for q, kal, m in ((.375, .07, "bakir"), (.63, .06, "boru")): p, _ = S(np.linspace(a0, a1, 30), np.full(30, v(q))); o.boru(p + np.array([-s * .18, 0, 0]), kal, m, 6)
            for k in (0, 1): e, t = eksenler(a0 + .035 if k else a1 - .035); o.kutu(e * (R + 1.5) + np.array([s * 7.72, 0, 0]), (.34, .5, .24), "titan", np.array([[1, 0, 0], e, t]), .05); o.kure(e * (R + 1.5) + np.array([s * 7.93, 0, 0]), .15, "isik_kirmizi" if (no + k) % 2 else "isik_firuze", 10, 6)
        else:                                                          # iç pah
            for k in range(5): o.kapla(S, a0 + (a1 - a0) * k / 5, a0 + (a1 - a0) * (k + 1) / 5, .02, .98, R - 4.5, L, beyaz, .9, 3.4, .05, (.08, .14), .05)
    S, L = serit(BLOK, 4); n = 15                                      # iç yüz: tavan camı
    for k in range(n):
        a, b = a0 + (a1 - a0) * k / n, a0 + (a1 - a0) * (k + 1) / n
        for c, d in ((0, .10), (.90, 1)): o.levha(S, a, b, c, d, R - 5.8, L, .12, "gri", .04, .04, 1, r.random(), -.3)
        if k % 5 == 0 or k == n - 1: o.levha(S, a, b, .105, .895, R - 5.8, L, .16, "beyaz", .04, .06, 1, r.random(), -.4); continue
        for c, d in ((.11, .49), (.51, .89)): o.levha(S, a, b, c, d, R - 5.8, L, -.08, "cam", .14, .01, 1, .5, -.12)
    o.boru(yaysal(a0, a1, R - 5.84, 0), .16, "titan", 8)
    for x in (-4.15, 4.15): o.boru(yaysal(a0, a1, R - 5.86, x), .13, "bakir", 8)
    if no in BAHCE: q = Orgu(1); q.r = o.r; galeri(q, a0 + .012, a1 - .012)      # bu bloğun içini bahce.py kurar
    else: galeri(o, a0 + .012, a1 - .012)
    for a, s in ((a0, -1), (a1, 1)):                                   # uç perdeleri
        halka(o, BLOK, a, .006 * s, ((-3.2, .04), (-3.0, .24), (-.6, .24), (0, .02)), "titan"); kapak(o, BLOK, a, s, "koyu", .02)
        for j in range(8):
            p, q = np.array(BLOK[j]), np.array(BLOK[(j + 1) % 8]); L = np.linalg.norm(q - p)
            for u in np.arange(.5, L, 1.1) / L: c = p + (q - p) * u; m = c * .93; e, t = eksenler(a); o.kutu(np.array([m[1], 0, 0]) + e * (R + m[0]) + t * s * .05, (.26, .26, .16), "celik", np.array([[1, 0, 0], e, t]), .04)


def galeri(o, a0, a1):
    """Bloğun içindeki yaşam alanı: yol, bahçe, havuz, masalar, insanlar. Lamba ışığı malzemeye işlenmiştir."""
    rt = R - .8; X = 4.7; n = 6; T, Lt = koni((rt, X), (rt, -X)); r = o.r
    for s in (-1, 1): D, Ld = koni((R - 5.7, s * X), (rt, s * X)) if s < 0 else koni((rt, s * X), (R - 5.7, s * X)); D2 = lambda u, v, D=D, s=s: (D(u, v)[0], np.tile([-s, 0., 0.], (len(np.atleast_1d(u)), 1))); [o.levha(D2, a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n, 0, 1, rt, Ld, .02, "ic_duvar", .0, .001, 4, r.random()) for i in range(n)]
    for a, s in ((a0, 1), (a1, -1)): e, t = eksenler(a); P = [np.array([x, 0, 0]) + e * q for x, q in ((-X, R - 5.7), (X, R - 5.7), (X, rt), (-X, rt))]; o.ekle(P, [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], "ic_duvar")
    def yer(a, x, h): return np.array([x, (rt - h) * math.cos(a), (rt - h) * math.sin(a)])
    for i in range(n):
        a, b = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n; tur = int(r.choice(4, p=[.5, .16, .2, .14])); m = (a + b) / 2; e, bo = eksenler(m); yuk = -e; E = np.array([[1, 0, 0], bo, yuk])
        o.levha(T, a, b, .30, .52, rt, Lt, .02, "ic_yol", .02, .005, 4, r.random()); o.levha(T, a, b, .53, .99, rt, Lt, .03, ("ic_cim", "ic_su", "ic_ahsap", "ic_yol")[tur], .04, .02, 4, r.random()); o.levha(T, a, b, .01, .29, rt, Lt, .03, "ic_cim" if r.random() < .7 else "ic_ahsap", .04, .02, 4, r.random())
        for u in (.25, .75): c = a + (b - a) * u; o.boru([yer(c, .55, 0), yer(c, .55, 2.2)], .03, "celik", 5); o.kure(yer(c, .55, 2.3), .14, "ic_lamba", 10, 6)
        for _ in range(6 if tur == 0 else 2):
            c, x = r.uniform(a, b), (r.uniform(-4.2, -.6) if tur == 0 and r.random() < .7 else r.uniform(2.4, 4.2)); h = r.uniform(1., 3.1); o.boru([yer(c, x, 0), yer(c, x, h)], .05, "ic_ahsap", 5)
            for _ in range(9): o.kume(yer(c, x, h) + r.normal(0, .4, 3), r.uniform(.2, .48), "ic_yaprak", var=r.random())
        for _ in range(14): o.kume(yer(r.uniform(a, b), r.choice([r.uniform(-4.4, -.4), r.uniform(2.1, 4.4)]) if tur == 0 else r.uniform(2.1, 4.4), .12), r.uniform(.14, .36), "ic_yaprak", 9, 6, var=r.random())
        if tur == 2:
            for u in (.2, .5, .8):
                for x in (-3.4, -1.4): c = yer(a + (b - a) * u, x, .72); o.donel([(0, .5), (.05, .5), (.05, .001)], "ic_kumas", 16, c, yuk); [o.kutu(c + np.array([math.cos(t) * .8, 0, 0]) + bo * math.sin(t) * .8 - yuk * .3, (.38, .38, .5), "ic_ahsap", E, .04) for t in (0, 2.1, 4.2)]
        if tur == 3:
            for _ in range(7): o.kutu(yer(r.uniform(a, b), r.uniform(-4., -.6), .5), (r.uniform(.5, 1.3), r.uniform(.4, 1.5), 1.0), r.choice(["ic_kumas", "beyaz", "ic_ekran"]), E, .04)
        for _ in range(r.integers(1, 4)):                             # insanlar
            c, x = r.uniform(a, b), r.uniform(-.1, 1.8); o.boru([yer(c, x, .0), yer(c, x, .8), yer(c, x, 1.1), yer(c, x, 1.42)], [.13, .16, .21, .15], "ic_kumas", 8, True, r.random()); o.kure(yer(c, x, 1.60), .115, "ic_ten", 10, 7)


def can(x0, L, a, b, n=14): return [(x0 - L * t, a + (b - a) * t ** .55) for t in np.linspace(0, 1, n)]


def makine(o, am, no):
    """Makine bölmesi: açıkta borular, tanklar, iticiler; arkada ana motor, önde yanaşma ağzı."""
    a0, a1 = am - YM, am + YM; r = o.r; e, t = eksenler(am); E = np.array([[1, 0, 0], e, t]); ex = np.array([1., 0, 0])
    for i in range(8): S, L = serit(MAKINE, i); o.yuzey(S, a0, a1, 0, 1, 12, 1, "alt", -.05, .5); o.kapla(S, a0, a1, 0, 1, R, L, makina, .5, 1.9, .045, (.04, .40), .045, oran=.75)
    for a, s in ((a0, -1), (a1, 1)): halka(o, MAKINE, a, .006 * s, ((-2.4, .1), (-2.1, .34), (0, .34), (.4, .02)), "titan"); kapak(o, MAKINE, a, s, "koyu", .1)
    for x in (-1, 1):                                                  # dışta iki yatık tank, içte iki küre
        c = e * (R + 5.1) + ex * x * 2.6; o.donel([(-2.9, .001), (-2.75, .55), (-2.3, .95), (-1.7, 1.08), (1.7, 1.08), (2.3, .95), (2.75, .55), (2.9, .001)], "folyo" if no % 2 else "beyaz", 32, c, t); [o.boru(c + t * u + 1.14 * (np.cos(q := np.linspace(0, TAU, 33))[:, None] * e + np.sin(q)[:, None] * ex), .07, "titan", 6, False) for u in (-1.4, 0, 1.4)]
        c = e * (R - 5.0) + ex * x * 2.5; o.kure(c, 1.25, "folyo", 28, 16); q = np.linspace(0, TAU, 33); o.boru(c + 1.3 * (np.cos(q)[:, None] * ex + np.sin(q)[:, None] * t), .07, "titan", 6, False)
    for k in range(46):                                               # kutular, borular
        i = r.integers(8); S, L = serit(MAKINE, i); u, v = r.uniform(a0 + .01, a1 - .01), r.uniform(.05, .95); p, n = S(np.array([u]), np.array([v])); n = n[0]; tt = eksenler(u)[1]; w = np.cross(n, tt); b = (r.uniform(.25, .9), r.uniform(.2, 1.1), r.uniform(.25, 1.6)); o.kutu(p[0] + n * (.2 + b[0] / 2), b, r.choice(["gri", "koyu", "titan", "boru", "folyo_g"], p=[.34, .26, .2, .14, .06]), np.array([n, w, tt]), .05)
    for i in (1, 2, 5, 6):
        for q in r.uniform(.1, .9, 3): S, L = serit(MAKINE, i); p, n = S(np.linspace(a0, a1, 10), np.full(10, q)); o.boru(p + n * r.uniform(.35, .6), r.uniform(.05, .13), r.choice(["boru", "bakir", "titan", "folyo_g"]), 7)
    # arkada motor
    c = e * (R + .0); o.donel([(-6.0, 2.9), (-6.7, 2.9), (-7.0, 2.6), (-8.6, 2.5), (-8.8, 2.2), (-9.3, 1.2)], "gri", 48, c); [o.donel([(x + .12, 2.55), (x + .1, 2.72), (x - .1, 2.72), (x - .12, 2.55)], "bakir", 48, c) for x in (-7.4, -8.2)]; o.donel(can(-8.9, 4.4, .75, 2.35) + can(-8.9, 4.4, .69, 2.28)[::-1], "titan", 48, c); o.donel([(-9.6, 1.05), (-9.6, .01)], "alev", 32, c)
    for x, q in ((-10.1, 1.62), (-11.2, 1.98), (-12.3, 2.24)): o.donel([(x + .08, q - .02), (x + .05, q + .10), (x - .05, q + .10), (x - .08, q - .02)], "bakir", 48, c)
    for k in range(8): a = k * TAU / 8; y = e * math.cos(a) + t * math.sin(a); o.boru([c + y * 2.75 - ex * 6.1, c + y * 2.75 - ex * 8.4, c + y * 1.2 - ex * 9.4], .09, "boru" if k % 2 else "celik", 6)
    # önde yanaşma ağzı
    o.donel([(6.0, 2.5), (6.6, 2.4), (6.8, 2.0), (7.5, 1.95), (7.6, 1.75), (7.4, 1.6), (7.1, 1.6), (7.1, .001)], "beyaz", 48, c); o.donel([(7.62, 1.92), (7.72, 1.9), (7.72, 1.72), (7.6, 1.7)], "bakir", 48, c); [o.kutu(c + ex * 7.72 + (e * math.cos(a) + t * math.sin(a)) * 1.3, (.24, .3, .5), "titan", E, .05) for a in np.arange(4) * TAU / 4 + .4]; o.donel([(7.16, .55), (7.16, .001)], "ic_ekran", 20, c)
    for sx in (-1, 1):                                                # yönelim iticileri
        for st in (-1, 1):
            p = e * (R + 4.9) + ex * sx * 4.9 + t * st * 2.9; o.kutu(p, (.95, .8, .95), "beyaz", E, .12)
            for y in (ex * sx, e, t * st): o.donel([(.40, .09), (.55, .12), (.95, .27), (.93, .23), (.5, .06)], "titan", 14, p, y)
    p = e * (R + 5.6); o.kutu(p, (.5, .5, .5), "titan", E, .06); o.kure(p + e * .4, .20, "isik_beyaz", 12, 8)
    if no in (1, 4): b = e * (R + 4.6) + ex * 5.2; o.boru([b, b + e * 3.2 + ex * 1.2], .14, "titan", 8); canak(o, b + e * 3.4 + ex * 1.3, birim(ex * .8 + e * .6), 1.9)


def canak(o, c, yo, r): o.donel([(.0, .12), (r * .04, r * .33), (r * .16, r * .67), (r * .36, r), (r * .33, r * 1.01), (r * .13, r * .68), (r * .01, r * .34), (-.06, .12)], "beyaz", 48, c, yo); o.boru([c, c + yo * r * .75], .045, "celik", 6); o.kutu(c + yo * r * .78, (.28, .28, .28), "gri", None, .05)


def boyun(o, a0, a1):
    """Bloklar arasındaki esnek geçit."""
    n = 5
    for i in range(8): S, L = serit(BOYUN, i); o.yuzey(S, a0, a1, 0, 1, 8, 1, "alt", -.12, .5)
    for k in range(n): halka(o, BOYUN, a0 + (a1 - a0) * (k + .5) / n, (a1 - a0) / n, ((-.44, -.10), (-.22, .16), (.22, .16), (.44, -.10)), "koyu")
    for i in range(8):
        S, L = serit(BOYUN, i)
        for q in ((.3, .7) if L > 4 else (.5,)): p, nn = S(np.linspace(a0, a1, 6), np.full(6, q)); o.boru(p + nn * .34, .12, "bakir" if i % 2 else "boru", 7)
        if i in (2, 6): p, nn = S(np.array([(a0 + a1) / 2]), np.array([.5])); e, t = eksenler((a0 + a1) / 2); o.kutu(p[0] + nn[0] * .3, (.12, .3, .9), "projektor", np.array([nn[0], e, t]), .03)


def kopru(o, am):
    """Halkayı göbeğe bağlayan kalın köprü: basınçlı tünel, çevresinde açık kafes ve yarım kalmış gibi duran zırh."""
    e, t = eksenler(am); ex = np.array([1., 0, 0]); r0, r1 = 8.4, R - 4.3; wt, wx = 5.0, 3.0; r = o.r; E = np.array([[1, 0, 0], e, t]); n = 7; L = r1 - r0; hu = np.linspace(r0, r1, n + 1)
    K = [(sx * wx, st * wt) for sx, st in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; P = lambda q, k: e * q + ex * K[k % 4][0] + t * K[k % 4][1]
    for k in range(4): o.boru([P(r0 - 1, k), P(r1 + .8, k)], .27, "titan", 10)
    for i in range(n + 1):
        for k in range(4): o.boru([P(hu[i], k), P(hu[i], k + 1)], .17, "titan", 8); o.kutu(P(hu[i], k), (.75, .6, .75), "gri", E, .1)
        if i < n:
            for k in range(4): a, b = (k, k + 1) if (i + k) % 2 else (k + 1, k); o.boru([P(hu[i], a), P(hu[i + 1], b)], .12, "celik", 6)
    c = lambda q: e * q; o.donel([(r0 - 1, 1.75), (r1 + .5, 1.75)], "alt", 40, (0, 0, 0), e)
    def T(u, v): u, v = np.asarray(u, float), np.asarray(v, float); y = np.cos(v * TAU)[:, None] * ex + np.sin(v * TAU)[:, None] * t; return e * (r0 + L * u)[:, None] + y * 1.80, y
    for k in range(6): o.kapla(T, 0, 1, k / 6, (k + 1) / 6, L, TAU * 1.8, beyaz, .8, 3.2, .04, (.03, .07), bolum=9)
    for q in hu: o.donel([(q - .2, 1.86), (q - .14, 2.06), (q + .14, 2.06), (q + .2, 1.86)], "bakir", 40, (0, 0, 0), e)
    for k in range(4):                                                 # dış zırh: her yüzde bazı gözler kapalı
        a, b = np.array([*K[k]]), np.array([*K[(k + 1) % 4]]); m = (a + b) / 2; nn = birim(ex * m[0] + t * m[1]); d = b - a; W = np.linalg.norm(d)
        def S(u, v, a=a, d=d, nn=nn): u, v = np.asarray(u, float), np.asarray(v, float); q = a + d * v[:, None]; return e * (r0 + L * u)[:, None] + ex * q[:, :1] + t * q[:, 1:] + nn * .32, np.tile(nn, (len(u), 1))
        for i in range(n):
            if r.random() < (.62 if k in (1, 3) else .5): o.kapla(S, i / n + .012, (i + 1) / n - .012, .06, .94, L, W, beyaz if r.random() < .8 else makina, 1.2, 3.6, .05, (.08, .16), .05)
            elif r.random() < .8: o.kutu(S(np.array([(i + .5) / n]), np.array([r.uniform(.3, .7)]))[0][0] - nn * .9, tuple(np.abs(E @ (nn * .9 + e * r.uniform(1., 2.4) + np.cross(nn, e) * r.uniform(1., 2.4)))), r.choice(["gri", "koyu", "folyo_g", "folyo"]), E, .1)
        for q in r.uniform(.15, .85, 2): u = np.linspace(0, 1, 5); p, _ = S(u, np.full(5, q)); o.boru(p - nn * .55, r.uniform(.07, .14), r.choice(["boru", "bakir", "folyo_g"]), 7)
    for i in range(n):
        for s in (-1, 1): p = e * (hu[i] + L / n / 2) + ex * s * 1.84; o.kutu(p, (.12, 1.1, .5), "lomboz", E, .02, r.random())


def yildiz_gobek(o):
    """Sekiz köşeli Selçuklu yıldızı biçiminde göbek."""
    ro = 10.0; ri = ro * math.cos(math.pi / 4) / math.cos(math.pi / 8); ac = [k * TAU / 16 for k in range(17)]; C = np.array([[(ro if k % 2 == 0 else ri) * math.cos(a), (ro if k % 2 == 0 else ri) * math.sin(a)] for k, a in enumerate(ac)]); X = 5.0
    for k in range(16):
        a, b = C[k], C[k + 1]; d = b - a; L = float(np.hypot(*d)); nn = np.array([d[1], -d[0]]) / L; nn = nn if np.dot(nn, a + b) > 0 else -nn
        def S(u, v, a=a, d=d, nn=nn): u, v = np.asarray(u, float), np.asarray(v, float); p = a + d * u[:, None]; return np.stack([-X + 2 * X * v, p[:, 0], p[:, 1]], -1), np.tile([0, nn[0], nn[1]], (len(u), 1))
        o.yuzey(S, 0, 1, 0, 1, 1, 1, "alt", -.02, .5); o.kapla(S, 0, 1, 0, .14, L, 2 * X, "bakir", .6, 5, .03); o.kapla(S, 0, 1, .86, 1, L, 2 * X, "bakir", .6, 5, .03); o.kapla(S, 0, 1, .14, .86, L, 2 * X, beyaz, .8, 2.8, .035, (.05, .16))
    for s in (-1, 1):                                                  # yıldızın iki yüzü: içe doğru basamaklar
        for kat, (k0, k1, x0, x1, m) in enumerate(((1., .88, X, X + .9, "beyaz"), (.88, .74, X + .9, X + .9, "firuze"), (.74, .70, X + .9, X + 1.35, "bakir"), (.70, .45, X + 1.35, X + 1.35, "beyaz"))):
            for k in range(16):
                a0, b0, a1, b1 = C[k] * k0, C[k + 1] * k0, C[k] * k1, C[k + 1] * k1; P = np.array([[s * x0, *a0], [s * x0, *b0], [s * x1, *b1], [s * x1, *a1]]); nn = birim(np.cross(P[1] - P[0], P[3] - P[0])); nn = nn if nn[0] * s >= 0 and np.dot(nn, [0, *(a0 + b0)]) >= -1e-6 or nn[0] * s > .1 else -nn
                f = lambda u, v, P=P, nn=nn: (P[0] * ((1 - u) * (1 - v))[:, None] + P[1] * (u * (1 - v))[:, None] + P[2] * (u * v)[:, None] + P[3] * ((1 - u) * v)[:, None], np.tile(nn, (len(u), 1)))
                o.yuzey(f, 0, 1, 0, 1, 1, 1, "alt", -.02, .5); o.levha(f, 0, 1, 0, 1, float(np.linalg.norm(P[1] - P[0])), float(np.linalg.norm(P[3] - P[0])), .05, m, .04, .03, 1)
        o.donel([(s * (X + 1.35), 6.6), (s * (X + 2.1), 6.2), (s * (X + 2.2), 5.6), (s * (X + 2.2), 5.0), (s * (X + 2.9), 4.9), (s * (X + 2.9), 4.2)][::s], "titan", 64)
        for k in range(16): a = (k + .5) * TAU / 16; o.kutu((s * (X + 1.5), 7.5 * math.cos(a), 7.5 * math.sin(a)), (.5, .8, .8), "titan", np.array([[1, 0, 0], [0, math.cos(a), math.sin(a)], [0, -math.sin(a), math.cos(a)]]), .1)


def silindir_yuzey(x0, x1, r0, r1=None): return koni((r0, x0), (r0 if r1 is None else r1, x1))


def govde(o):
    """Dönmeyen komuta gövdesi: burunda gözlem kubbesi, arkada tanklar, dört radyatör kanadı ve ana motor."""
    def tup(x0, x1, r0, r1, sec, enk=.6, enb=2.6, dil=8, h=-.05, kal=(.03, .10)):
        S, L = silindir_yuzey(x0, x1, r0, r1); o.yuzey(S, 0, TAU, 0, 1, 72, 1, "alt", h, .5)
        for k in range(dil): o.kapla(S, k / dil * TAU, (k + 1) / dil * TAU, 0, 1, max(r0, r1 or r0), L, sec, enk, enb, .035, kal, bolum=.7)
    B, Kk = beyaz, lambda r: ("koyu", r.random()) if r.random() < .6 else ("gri", r.random())
    tup(7.4, 10., 3.6, 3.6, Kk, kal=(.04, .3)); tup(10., 12., 3.6, 5.2, B); tup(12., 21., 5.2, 5.2, B, 1., 3.4, kal=(.05, .16)); tup(21., 22., 5.2, 5.2, "firuze", 2., 5.); tup(22., 25., 5.2, 5.2, B, .8, 3.); tup(25., 28., 5.2, 3.2, B, .8, 2.4); tup(28., 30., 3.2, 3.2, Kk, .5, 1.4, kal=(.04, .22))
    for x in (12., 16.5, 21., 22., 25.): o.donel([(x - .24, 5.22), (x - .16, 5.52), (x + .16, 5.52), (x + .24, 5.22)], "bakir" if x in (21., 22.) else "titan", 72)
    for x, n in ((14.2, 24), (18.8, 24), (23.6, 24)):
        for k in range(n): a = (k + .5) / n * TAU; e, t = eksenler(a); E = np.array([[1, 0, 0], e, t]); o.kutu(np.array([x, 0, 0]) + e * 5.28, (1.1, .22, .84), "gri", E, .06); o.kutu(np.array([x, 0, 0]) + e * 5.38, (.78, .08, .54), "lomboz", E, .02, o.r.random())
    for k in range(4):                                                  # gövdeye oturan dört uzun donanım sırtı
        a = (k + .5) * TAU / 4; e, t = eksenler(a); E = np.array([[1, 0, 0], e, t]); o.kutu(np.array([16.6, 0, 0]) + e * 5.6, (8.4, .7, 1.3), "gri", E, .16)
        for x in np.arange(13.2, 20.6, 1.05): o.kutu(np.array([x, 0, 0]) + e * 6.0, (o.r.uniform(.4, .9), o.r.uniform(.2, .5), o.r.uniform(.5, 1.1)), o.r.choice(["koyu", "titan", "beyaz", "folyo_g"]), E, .06)
    # gözlem kubbesi
    o.donel([(30., 3.2), (30.3, 3.45), (30.9, 3.45), (31.1, 3.1)], "bakir", 72); kp = [(31.1, 3.05), (32.4, 2.82), (33.5, 2.12), (34.2, 1.08), (34.35, .55)]; o.donel(kp, "kubbe", 72)
    for k in range(12): a = k / 12 * TAU; P = np.array([(x, (r + .05) * math.cos(a), (r + .05) * math.sin(a)) for x, r in kp]); o.boru(P, .085, "titan", 6)
    for x, r in kp[1:4]: a = np.linspace(0, TAU, 73); o.boru(np.stack([np.full_like(a, x), (r + .04) * np.cos(a), (r + .04) * np.sin(a)], 1), .07, "titan", 6, False)
    o.donel([(34.3, .62), (34.6, .60), (34.7, .3), (34.7, 0.001)], "titan", 24); o.kutu((31.0, 0, 0), (.12, 4.7, 4.7), "gri", None, .05); o.donel([(31.12, 2.6), (31.12, 2.0)], "ic", 48); o.kutu((31.5, 0, -1.3), (.7, 1.5, .5), "koyu"); o.kutu((31.7, .9, -.9), (.3, .5, .6), "gri")
    for a, L in ((.6, 6.5), (3.9, 5.)): e, _ = eksenler(a); p = np.array([28.9, 0, 0]) + e * 3.1; q = p + np.array([L * .93, 0, 0]) + e * L * .34; o.boru([p, q], [.16, .06], "celik", 6); o.kutu(q, (.6, .35, .35), "gri", None, .06)
    o.donel([(-8.6, 3.3), (8.6, 3.3)], "titan", 48)
    # arka: tank kümesi, kafes, radyatör, motor
    tup(-7.4, -9.6, 3.6, 3.6, Kk, kal=(.04, .3)); x0, x1 = -9.4, -33.; D = [eksenler(a)[0] * 2.5 for a in (math.pi / 4, 3 * math.pi / 4, 5 * math.pi / 4, 7 * math.pi / 4)]; X = np.linspace(x0, x1, 9)
    for d in D: o.boru([(x0, d[1], d[2]), (x1, d[1], d[2])], .24, "titan", 8)
    for i in range(8):
        for k in range(4): a, b = D[k], D[(k + 1) % 4]; o.boru([(X[i], a[1], a[2]), (X[i], b[1], b[2])], .14, "titan", 6); o.boru([(X[i], a[1], a[2]), (X[i + 1], b[1], b[2])] if i % 2 else [(X[i], b[1], b[2]), (X[i + 1], a[1], a[2])], .10, "celik", 6)
    for y, z, r, m in ((.6, .5, .5, "folyo_g"), (-.7, -.3, .36, "bakir"), (.2, -.9, .26, "boru"), (-.4, .9, .24, "boru")): o.boru([(x0, y, z), (x1, y, z)], r, m, 10)
    for i, x in enumerate((-13.4, -20.6)):
        for k in range(4):
            a = k * TAU / 4 + (math.pi / 4 if i else 0); e, t = eksenler(a); c = np.array([x, 0, 0]) + e * 5.5; o.kure(c, 3.4, "folyo", 40, 24)
            for ek in (np.array([1., 0, 0]), e): u = birim(np.cross(ek, t)); w = np.cross(ek, u); q = np.linspace(0, TAU, 49); o.boru(c + 3.45 * (np.cos(q)[:, None] * u + np.sin(q)[:, None] * w), .10, "titan", 6, False)
            for dx in (-1.2, 1.2): o.boru([c + [dx, 0, 0], np.array([x + dx * 1.6, 0, 0]) + e * 1.6], .2, "titan", 6)
    for k in range(4):                                                  # motorun çevresinde dört kısa, uzun köklü radyatör kanadı
        e, nn = eksenler((k + .5) * math.pi / 2); r0, r1, xa, xb, ok = 5.6, 15.2, -24.6, -42.6, 6.6
        P = lambda u, v: np.array([xa - ok * v + (xb - xa + ok * v) * u, (r0 + (r1 - r0) * v) * e[1], (r0 + (r1 - r0) * v) * e[2]])
        for s in (-1, 1):
            def S(u, v, s=s): u, v = np.asarray(u, float), np.asarray(v, float); rr = r0 + (r1 - r0) * v; return np.stack([xa - ok * v + (xb - xa + ok * v) * u, rr * e[1], rr * e[2]], -1), np.tile(nn * s, (len(u), 1))
            o.yuzey(S, 0, 1, 0, 1, 1, 1, "alt", .10, .5)
            for i in range(8):
                for m in range(5): o.levha(S, i / 8, (i + 1) / 8, m / 5, (m + 1) / 5, 14.6, r1 - r0, .16, "radyator", .12, .03, 1)
        for a, b, q, m in ((P(0, 0), P(0, 1), .30, "beyaz"), (P(1, 0), P(1, 1), .30, "beyaz"), (P(0, 1), P(1, 1), .26, "bakir"), (P(0, 0) - e * 3., P(0, 0), .42, "titan"), (P(.45, -.2), P(.45, 1), .24, "titan")): o.boru([a, b], q, m, 8)
        for m in (.2, .6): o.boru([P(0, m), P(1, m)], .10, "bakir", 6)
        o.kure(P(1, 1) + e * .3, .26, "isik_kirmizi" if k % 2 else "isik_firuze", 10, 6)
    tup(-33., -34., 3.6, 6.4, Kk, .6, 1.8); tup(-34., -35.4, 6.4, 6.6, "bakir", 1., 4.); tup(-35.4, -41., 6.6, 4.7, B, .8, 2.6, kal=(.05, .16)); tup(-41., -44., 4.7, 4.7, Kk, .6, 1.8, kal=(.04, .34)); o.donel([(-44., 4.7), (-44., 0.01)], "alt", 48)
    o.donel(can(-43.9, 7.0, 1.1, 3.7) + can(-43.9, 7.0, 1.02, 3.62)[::-1], "titan", 64)
    for x, r in ((-45.2, 2.15), (-46.9, 2.80), (-48.8, 3.32), (-50.7, 3.74)): o.donel([(x + .1, r), (x + .07, r + .15), (x - .07, r + .15), (x - .1, r)], "bakir", 64)
    o.donel([(-44.9, 1.6), (-44.9, .01)], "alev", 40)
    for k in range(4): c = eksenler(k * TAU / 4)[0] * 3.55; o.donel(can(-43.8, 2.5, .36, 1.12) + can(-43.8, 2.5, .31, 1.06)[::-1], "titan", 32, c); o.donel([(-44.3, .52), (-44.3, .01)], "alev", 24, c)
    for k in range(60): x = o.r.uniform(-32., -10.); e, t = eksenler(o.r.choice(4) * TAU / 4 + math.pi / 4); o.kutu(np.array([x, 0, 0]) + e * o.r.uniform(1.8, 2.8) + t * o.r.uniform(-1.5, 1.5), (o.r.uniform(.5, 2.), o.r.uniform(.4, .9), o.r.uniform(.4, .9)), o.r.choice(["gri", "koyu", "folyo_g", "boru"]), np.array([[1, 0, 0], e, t]), .06)


def huzme(o, x, r, L, c=(0, 0, 0), n=28):
    """Motor huzmesi: çıkıştan geriye açılan koni; pk = boydaki yer (0..1)."""
    for r0, r1, b in ((r * .92, r * 1.55, 1.), (r * .5, r * .75, .62)):
        t = np.linspace(0, 1, 9); a = np.arange(n) * TAU / n; V = np.stack([np.repeat((x - L * b * t)[:, None], n, 1), (r0 + (r1 - r0) * t)[:, None] * np.cos(a), (r0 + (r1 - r0) * t)[:, None] * np.sin(a)], -1).reshape(-1, 3) + np.asarray(c, float); pk = np.stack([np.repeat(t, n), np.zeros(9 * n)], 1)
        o.ekle(V, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(8) for j in range(n)], "huzme", .5, pk)


def yazi(metin, boy, S, u, v, Lu, Lv, mat, MT, kol, ad, font=None, yuk=.112, aralik=1.25):
    """Yazıyı yüzeye sarar. (u, v): orta noktanın parametreleri; boy metre."""
    cu = bpy.data.curves.new(ad, "FONT"); cu.body = metin; cu.size = boy; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.space_character = aralik; cu.resolution_u = 5; cu.extrude = 0.
    if font: cu.font = bpy.data.fonts.load(font, check_existing=True)
    ob = bpy.data.objects.new(ad, cu); bpy.context.scene.collection.objects.link(ob); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); bpy.data.objects.remove(ob); bm = bmesh.new(); bm.from_mesh(me)
    for i in range(3): bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .5], cuts=1)
    bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    p, nn = S(u + co[:, 0] / Lu, v + co[:, 1] / Lv); me.vertices.foreach_set("co", (p + nn * yuk).astype(np.float32).ravel()); me.materials.clear(); me.materials.append(MT[mat]); a = me.attributes.new("var", "FLOAT", "FACE"); a.data.foreach_set("value", np.full(len(me.polygons), .5, np.float32)); me.update(); ob = bpy.data.objects.new(ad, me); kol.objects.link(ob); return ob


def kur(tohum=52, bahceli=False, yakin=False):
    """Gemiyi kurar. Döner: (kök, döner boşluk, malzemeler[, kişiler]). Kök geminin konumu, boşluk halkanın dönüşüdür."""
    BAHCE.clear(); BAHCE.update((3, 4, 5) if bahceli else ())
    kol = bpy.data.collections.new("DEVRAN"); bpy.context.scene.collection.children.link(kol); MT = malzeme.hepsi(); MT.update(malzeme.yakinlar() if yakin else {}); kok = bpy.data.objects.new("DEVRAN", None); kol.objects.link(kok); don = bpy.data.objects.new("Halka ekseni", None); kol.objects.link(don); don.parent = kok
    F = "/usr/share/fonts/opentype/montserrat/Montserrat-SemiBold.otf"; F = F if os.path.exists(F) else None; N = [None] * 4
    o = Orgu(tohum)
    yb = []
    for k, a in enumerate(BLOKLAR):
        if yakin and k in (0, 5): q = Orgu(1); q.r = o.r; yasam(q, a, k); q = Orgu(900 + k); yasam(q, a, k, True); yb.append(q)      # öteki blokların düzeni değişmesin diye sayı dizisi aynı ilerler
        else: yasam(o, a, k)
    N[0] = o.nesne("Yaşam blokları", MT, kol); o = Orgu(tohum + 1)
    for q in yb: q.nesne("Yakın blok", MT, kol).parent = don
    for k, a in enumerate(MAKINELER): makine(o, a, k); boyun(o, a - BIRIM / 2 + YB, a - YM); boyun(o, a + YM, a + BIRIM / 2 - YB)
    N[1] = o.nesne("Makine bölmeleri", MT, kol); o = Orgu(tohum + 3); kopru(o, 0.); kopru(o, math.pi); yildiz_gobek(o); N[2] = o.nesne("Köprü ve göbek", MT, kol, 28.); o = Orgu(tohum + 2); govde(o); N[3] = o.nesne("Komuta gövdesi", MT, kol, 30.)
    for x in N[:3]: x.parent = don
    o = Orgu(5); [huzme(o, -13.2, 2.3, 30., eksenler(a)[0] * R) for a in MAKINELER]; a = o.nesne("Halka hüzmeleri", MT, kol); a.parent = don; o = Orgu(6); huzme(o, -50.8, 3.65, 58.); [huzme(o, -46.3, 1.1, 14., eksenler(k * TAU / 4)[0] * 3.55, 16) for k in range(4)]; b = o.nesne("Ana hüzme", MT, kol); b.parent = kok
    N[3].parent = kok; ust = lambda i: (lambda q: q) if i == 2 else (lambda q: 1 - q)
    def yan(i): S, L = serit(BLOK, i); return (S, -(R + 2), -L) if i == 2 else (S, R + 2, L)         # yazı iki yüzde de dışarıdan düz okunsun
    for i in (2, 6):                                                   # ad ve numara: yan yüzlerin üst zırhında
        S, Lu, Lv = yan(i)
        for k in range(6): y = yazi("DEVRAN" if k % 2 == 0 else "52", 2.5, S, BLOKLAR[k], ust(i)(.19), Lu, Lv, "yazi" if k % 2 == 0 else "firuze", MT, kol, f"Ad {i}{k}", F, .1385 if yakin and i == 2 and k in (0, 5) else .135, 1.3); y.parent = don
    r = np.random.default_rng(tohum + 9); SOZ = ["BASMA", "TUTUNMA NOKTASI", "HALAT 07", "KAPAK 12", "DİKKAT · DÖNER HALKA", "KURTARMA", "BÖLME 21", "HAT 3", "İTİCİ — UZAK DUR", "GİRİŞ 4", "BASINÇ 1 ATM", "SU", "HAVA", "BAHÇE 5"]
    for k in range(60):                                                # küçük uyarı yazıları
        i = int(r.choice([2, 6])); S, Lu, Lv = yan(i); soz, boy, b, da, v, renk = SOZ[r.integers(len(SOZ))], r.choice([.20, .26, .34]), int(r.integers(6)), r.uniform(-.3, .3), r.choice([.05, .33, .83, .96]), "yazi" if r.random() < .8 else "kirmizi"
        if yakin and i == 2 and b in (0, 5): continue                  # yakın bloğun yazıları yakin.py'de
        y = yazi(soz, boy, S, BLOKLAR[b] + da, ust(i)(v), Lu, Lv, renk, MT, kol, f"Etiket {k}", F, .17, 1.12); y.parent = don
    S, L = silindir_yuzey(12., 21., 5.2)
    for k, u in enumerate((math.pi / 2, -math.pi / 2, 0., math.pi)): y = yazi("DEVRAN", 1.7, lambda p, q, u=u: S(u + (q - .5), .5 + (p - .5)), .5, .5, L, -5.2, "yazi", MT, kol, f"Gövde adı {k}", F, .19, 1.2); y.parent = kok
    if yakin: import yakin as Y; ek = Y.kur(kol, don, MT, yazi, F)
    for x in kol.objects:
        if x.type == "MESH": x.pass_index = 1 if x.parent == don else 2
    if yakin: return kok, don, MT, ek
    if bahceli: import bahce; return kok, don, MT, bahce.kur(kol, don, [BLOKLAR[4], BLOKLAR[5], BLOKLAR[3]], BLOKLAR[4])
    return kok, don, MT
