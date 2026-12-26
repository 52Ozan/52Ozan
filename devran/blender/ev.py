"""Annenin evi: tepede taş temelli, ahşap karkaslı bir Anadolu evi; yanında ulu bir ağaç. Kamera hiç kıpırdamaz, yıllar geçer.

python ev.py --cikti klasor [--spp 40] [--en 1920] [--yalniz ad,ad]
Her mevsim için ayrı ışık geçişleri çekilir (hepsi doğrusal, birbirine toplanır): gok (beyaz gök kubbe), sabah, ogle, aksam (güneş ya da ay), lamba (penceredeki ışık).
Gece, gündüz, ay ışığı ve lamba bu geçişlerin renkli toplamıyla kurguda kurulur (kurgu/evsahne.py). Metre; kamera +y yönüne bakar.
"""
import argparse, math, os, sys, time
YER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, YER)
import bpy, numpy as np
from mathutils import Matrix
import malzeme, sahne
from orgu import Orgu, birim

KAM = np.array([0., -17.5, 1.55]); EGIM = math.radians(9.2); MM = 25.
PEN = np.array([5.35, 4.42, 4.35])                                       # ışıklı pencerenin ortası (dış yüz)


def zemin(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); z = .16 * np.sin(x * .31 + 1.) * np.sin(y * .27) + .07 * np.sin(x * .9 + y * .7) + .035 * np.sin(x * 2.3 - y * 1.9 + 1.7) - .018 * np.maximum(np.abs(x) - 9, 0) ** 1.35 - .010 * np.maximum(y - 12, 0) ** 1.5
    d = np.hypot((x - 5.8) / 6.5, (y - 8) / 5.); return z * np.clip(d - .55, 0, 1)


def yol_mu(x, y):
    """Kapıya giden patika: 0 çimen, 1 toprak."""
    xc = 1.1 + .16 * (y + 17) + .9 * np.sin((y + 6) * .24); return np.clip(1.25 - np.abs(x - xc) / (.62 + .012 * np.abs(y)), 0, 1) * (np.asarray(y) < 4.2)


# ---------------------------------------------------------------- malzemeler
KAR = []
def mal(ad, renk, renk2=None, olcek=3., puruz=.8, kabarti=0., kar=1., gecir=0., ozgul=.25, renk3=None, iso=None, metal=0.):
    """Sade yüzey: iki tonlu gürültü, kabartı, yukarı bakan yerlerde kar (0..1 'Kar' düğümü)."""
    m, nt, N = malzeme.yeni(ad); g = N("ShaderNodeNewGeometry"); P = g.outputs["Position"]; var = N("ShaderNodeAttribute", attribute_name="var").outputs["Fac"]
    if iso: P = N("ShaderNodeMapping", {"Vector": P, "Scale": iso}).outputs[0]
    n = N("ShaderNodeTexNoise", {"Vector": P, "Scale": olcek, "Detail": 6., "Roughness": .65}).outputs["Fac"]; k = N("ShaderNodeMapRange", {"Value": n, "From Min": .36, "From Max": .66}).outputs[0]; c = N.karis(k, tuple(renk), tuple(renk2 or [x * .6 for x in renk]))
    if renk3: q = N("ShaderNodeTexNoise", {"Vector": P, "Scale": olcek * .23, "Detail": 3.}).outputs["Fac"]; c = N.karis(N("ShaderNodeMapRange", {"Value": q, "From Min": .52, "From Max": .64}).outputs[0], c, tuple(renk3))
    c = N.karis(.55, c, N("ShaderNodeCombineColor", {i: N.mat("ADD", .55, N.mat("MULTIPLY", var, .9)) for i in range(3)}).outputs[0], "MULTIPLY"); b = N("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": puruz, "Specular IOR Level": ozgul, "Metallic": metal})
    if kabarti: nt.links.new(N("ShaderNodeBump", {"Height": n, "Distance": kabarti, "Strength": .9}).outputs[0], b.inputs["Normal"])
    s = b.outputs[0]
    if gecir: x = N("ShaderNodeMixShader", {0: gecir}); nt.links.new(s, x.inputs[1]); nt.links.new(N("ShaderNodeBsdfTranslucent", {"Color": N.karis(1., c, (1.3, 1.3, .7), "MULTIPLY")}).outputs[0], x.inputs[2]); s = x.outputs[0]
    if kar:
        v = N("ShaderNodeValue"); v.name = "Kar"; v.outputs[0].default_value = 0.; KAR.append(v.outputs[0]); u = N("ShaderNodeSeparateXYZ", {"Vector": g.outputs["Normal"]}).outputs[2]; w = N("ShaderNodeTexNoise", {"Vector": g.outputs["Position"], "Scale": 2.1, "Detail": 5.}).outputs["Fac"]
        f = N("ShaderNodeMapRange", {"Value": N.mat("ADD", u, N.mat("MULTIPLY", N.mat("SUBTRACT", w, .5), .9)), "From Min": .42, "From Max": .60}).outputs[0]; kb = N("ShaderNodeBsdfPrincipled", {"Base Color": (.86, .89, .94, 1), "Roughness": .55, "Specular IOR Level": .3, "Normal": N("ShaderNodeBump", {"Height": w, "Distance": .05, "Strength": .35}).outputs[0]}); x = N("ShaderNodeMixShader", {0: N.mat("MULTIPLY", N.mat("MULTIPLY", f, v.outputs[0]), kar)}); nt.links.new(s, x.inputs[1]); nt.links.new(kb.outputs[0], x.inputs[2]); s = x.outputs[0]
    nt.links.new(s, N("ShaderNodeOutputMaterial").inputs[0]); return m


def isik_mal(ad, renk, guc):
    m, nt, N = malzeme.yeni(ad); v = N("ShaderNodeValue"); v.name = "Güç"; v.outputs[0].default_value = guc; nt.links.new(N("ShaderNodeEmission", {"Color": (*renk, 1), "Strength": v.outputs[0]}).outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def cam_mal():
    m, nt, N = malzeme.yeni("Cam"); x = N("ShaderNodeMixShader", {0: N.mat("MULTIPLY", N("ShaderNodeFresnel", {"IOR": 1.5}).outputs[0], 1.)}); nt.links.new(N("ShaderNodeBsdfTransparent", {"Color": (.93, .95, .94, 1)}).outputs[0], x.inputs[1]); nt.links.new(N("ShaderNodeBsdfGlossy", {"Roughness": .02}).outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def perde_mal():
    m, nt, N = malzeme.yeni("Perde"); x = N("ShaderNodeMixShader", {0: .62}); nt.links.new(N("ShaderNodeBsdfDiffuse", {"Color": (.86, .82, .74, 1)}).outputs[0], x.inputs[1]); nt.links.new(N("ShaderNodeBsdfTranslucent", {"Color": (.92, .86, .74, 1)}).outputs[0], x.inputs[2]); y = N("ShaderNodeMixShader", {0: .22}); nt.links.new(x.outputs[0], y.inputs[1]); nt.links.new(N("ShaderNodeBsdfTransparent").outputs[0], y.inputs[2]); nt.links.new(y.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def malzemeler():
    M = dict(tas=mal("Taş", (.27, .245, .21), (.145, .13, .115), 5., .9, .012, .75, renk3=(.19, .21, .15)), harc=mal("Harç", (.21, .185, .155), None, 9., .95, .01), siva=mal("Sıva", (.62, .57, .48), (.50, .44, .35), 1.6, .9, .006, .15, renk3=(.40, .33, .25)), ahsap=mal("Ahşap", (.095, .055, .032), (.045, .026, .016), 4., .75, .006, .5, iso=(1., 1., .25)), ahsap2=mal("Ahşap açık", (.21, .13, .075), (.11, .066, .036), 6., .7, .005, .5), kiremit=mal("Kiremit", (.40, .145, .070), (.22, .080, .045), 2.2, .82, .006, 1., renk3=(.15, .11, .085)), toprak=mal("Toprak", (.20, .135, .085), (.12, .080, .050), 3., .95, .03),
             cimen=mal("Çimen zemin", (.060, .085, .024), (.085, .075, .032), 1.4, .95, .03), dag=mal("Dağ", (.16, .17, .15), (.10, .115, .10), .004, .95, 0., .8), govde=mal("Ağaç gövdesi", (.120, .088, .062), (.050, .037, .027), 7., .9, .03, .5, iso=(1., 1., .22)), ic=mal("Oda", (.52, .36, .22), (.44, .30, .18), 1., .9, 0., 0.), siyah=mal("Karanlık oda", (.012, .011, .010), None, 1., .9, 0., 0.), metal=mal("Pirinç", (.60, .42, .18), (.40, .27, .11), 8., .35, 0., 0., ozgul=.5, metal=1.), kumas=mal("Çamaşır", (.70, .68, .64), (.60, .58, .54), 3., .9, 0., .2, gecir=.35), cam=cam_mal(), perde=perde_mal(), lamba=isik_mal("Lamba", (1., .56, .20), 55.))
    for ad, a, b in (("yaz", (.060, .120, .022), (.095, .150, .030)), ("guz", (.46, .185, .030), (.36, .090, .022)), ("bahar", (.80, .56, .60), (.72, .62, .60))): M["yaprak_" + ad] = mal("Yaprak " + ad, a, b, 1.1, .6, 0., .0, .45, .3)
    for ad, a, b in (("yaz", (.105, .150, .034), (.190, .185, .070)), ("guz", (.26, .19, .075), (.17, .135, .055)), ("kis", (.16, .125, .07), (.24, .20, .13))): M["ot_" + ad] = mal("Ot " + ad, a, b, .7, .8, 0., .0 if ad != "kis" else .15, .35, .2)
    return M


# ---------------------------------------------------------------- yapı
def tas_duvar(o, a, b, z0, z1, kal=.16, enk=.24, enb=.62, boy=(.17, .30), bosluk=()):
    """a'dan b'ye (yer düzleminde) moloz taş duvar; boşluk: (u0, u1, z0, z1) dikdörtgenler."""
    r = o.r; a, b = np.asarray(a, float), np.asarray(b, float); L = float(np.hypot(*(b - a))); t = (b - a) / L; n = np.array([t[1], -t[0]]); E = np.array([[t[0], t[1], 0], [n[0], n[1], 0], [0, 0, 1.]]); z = z0
    while z < z1 - .05:
        h = min(r.uniform(*boy), z1 - z); u = -r.uniform(0, .2)
        while u < L:
            w = r.uniform(enk, enb); u1 = min(u + w, L + .04); m = (max(u, -.04) + u1) / 2
            if not any(p < m < q and c < z + h / 2 < d for p, q, c, d in bosluk) and u1 - u > .08: p = a + t * m; o.kutu((*(p + n * r.uniform(-.02, .03)), z + h / 2), (u1 - max(u, -.04) - .018, kal * 2 + r.uniform(-.03, .05), h - .018), "tas", E, .045, r.random())
            u = u1
        z += h
    p = (a + b) / 2; o.kutu((*(p - n * .02), (z0 + z1) / 2), (L, kal * 1.7, z1 - z0 - .02), "harc", E, .01) if not bosluk else None


def cati(o, x0, x1, y0, y1, z, h):
    """Dört yöne eğimli alaturka kiremit çatı: her kiremit dizisi gerçek oluklu yüzey."""
    ym = (y0 + y1) / 2; d = (y1 - y0) / 2; A, B = np.array([x0 + d, ym, z + h]), np.array([x1 - d, ym, z + h]); K = [np.array(q, float) for q in ((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))]; r = o.r
    for p, q, s, t in ((K[0], K[1], B, A), (K[1], K[2], B, B), (K[2], K[3], A, B), (K[3], K[0], A, A)):
        L = np.linalg.norm(q - p); e = (q - p) / L; tepe = (s + t) / 2; f = tepe - p; f = birim(f - e * (f @ e)); n = np.cross(e, f); S = np.linalg.norm((tepe - p) - e * ((tepe - p) @ e)); nu = int(L / .19); per = 9; U = np.linspace(0, L, nu * per + 1); nv = int(S / .34); V, F = [], []; m = len(U); jit = r.normal(0, .006, (2 * nv, nu + 1)); us, ut = (t - p) @ e, (s - p) @ e
        for j in range(nv):
            for k, (v, kot) in enumerate(((j * S / nv, .045), ((j + 1) * S / nv + .02, .012))):
                sol, sag = us * v / S, L - (L - ut) * v / S; u = np.clip(U, sol, sag); i = np.minimum((U / L * nu).astype(int), nu); w = np.abs(np.sin(np.pi * U / L * nu)); V.append(p + e * u[:, None] + f * min(v, S)[..., None] if False else p + np.outer(u, e) + f * min(v, S) + np.outer(.075 * w ** .8 + kot + jit[2 * j + 0, i], n))
            F += [(2 * j * m + i, 2 * j * m + i + 1, (2 * j + 1) * m + i + 1, (2 * j + 1) * m + i) for i in range(m - 1)]
        o.ekle(np.concatenate(V), F, "kiremit"); o.kutu((p + q) / 2 + (s + t) / 2 * 0 - np.array([0, 0, .06]), (L, .10, .16), "ahsap", np.array([e, np.cross((0, 0, 1.), e), (0, 0, 1.)]), .01)
    for a, b in ((K[0], A), (K[1], B), (K[2], B), (K[3], A), (A, B)):       # mahya kiremitleri
        L = np.linalg.norm(b - a); n = int(L / .30)
        for k in range(n): c, e = a + (b - a) * k / n, a + (b - a) * (k + 1.12) / n; o.boru([c + (0, 0, .075), e + (0, 0, .105)], [.115, .095], "kiremit", 10)


def pencere(o, c, w, h, isikli=False, kapali=False):
    """Çift kanatlı ahşap pencere, -y yüzünde. c: ortası."""
    c = np.asarray(c, float); k = .075
    for s in (-1, 1): o.kutu(c + (s * (w / 2 + k / 2), -.03, 0), (k, .12, h + 2 * k), "ahsap2", None, .01); o.kutu(c + (0, -.03, s * (h / 2 + k / 2)), (w, .12, k), "ahsap2", None, .01)
    o.kutu(c + (0, -.07, -h / 2 - .09), (w + .34, .26, .055), "ahsap", None, .01); o.kutu(c, (.055, .06, h), "ahsap2", None, .008); [o.kutu(c + (0, 0, z), (w, .045, .040), "ahsap2", None, .006) for z in (h * .17,)]
    if not kapali: o.ekle(c + np.array([(-w / 2, .01, -h / 2), (w / 2, .01, -h / 2), (w / 2, .01, h / 2), (-w / 2, .01, h / 2)]), [(0, 1, 2, 3)], "cam")
    for s in (-1, 1):                                                      # açık kepenkler
        E = np.array([[math.cos(.16), -s * math.sin(.16), 0], [s * math.sin(.16), math.cos(.16), 0], [0, 0, 1.]]); q = c + (s * (w * .76 + k), -.07, 0); o.kutu(q, (w * .47, .04, h + .06), "ahsap2", E, .008); [o.kutu(q + (0, -.03, z), (w * .40, .022, .05), "ahsap", E, .005) for z in np.linspace(-h * .4, h * .4, 7)]
    if isikli:
        P = [(-1, 0), (1, 0)]
        for s in (-1, 1): u = np.linspace(0, 1, 15); x = c[0] + s * (w / 2 - u * w * .30); y = c[1] + .10 + .022 * np.sin(u * 31); V = np.concatenate([np.stack([x, y, np.full(15, c[2] - h / 2)], 1), np.stack([c[0] + s * (w / 2 - u * w * .36), y, np.full(15, c[2] + h / 2)], 1)]); o.ekle(V, [(i, i + 1, 15 + i + 1, 15 + i) for i in range(14)], "perde")
    else: o.kutu(c + (0, .55, 0), (w + .3, .9, h + .3), "siyah", None, .01) if False else o.ekle(c + np.array([(-w / 2, .22, -h / 2), (w / 2, .22, -h / 2), (w / 2, .22, h / 2), (-w / 2, .22, h / 2)]), [(0, 1, 2, 3)], "siyah")


def ev(o):
    x0, x1, y0, y1 = 2.6, 10.4, 4.9, 10.6; k = 2.75; r = o.r                    # zemin kat taş, üst kat ahşap karkas (çıkmalı)
    tas_duvar(o, (x0, y0), (x1, y0), -.3, k, bosluk=[(1.25, 2.35, -.4, 2.15), (4.6, 5.4, 1.05, 1.95)]); tas_duvar(o, (x0, y1), (x0, y0), -.3, k); tas_duvar(o, (x1, y0), (x1, y1), -.3, k); o.kutu(((x0 + x1) / 2, y1, k / 2), (x1 - x0, .3, k), "harc"); o.kutu(((x0 + x1) / 2, y0 + .42, k / 2), (x1 - x0 - .1, .3, k), "siyah")
    o.kutu((x0 + 1.8, y0 + .02, 1.02), (1.0, .08, 2.1), "ahsap2", None, .01); [o.kutu((x0 + 1.8 + d, y0 - .03, 1.02), (.10, .05, 2.05), "ahsap", None, .01) for d in (-.45, -.15, .15, .45)]; o.kutu((x0 + 1.8, y0 - .06, 2.22), (1.42, .34, .16), "ahsap", None, .02); o.kutu((x0 + 1.8, y0 - .55, -.03), (1.7, 1.1, .22), "tas", None, .05); o.kutu((x0 + 1.8, y0 - 1.25, -.13), (1.9, .5, .18), "tas", None, .05); pencere(o, (x0 + 5., y0 - .06, 1.5), .72, .84)
    c0, c1, q0, q1 = x0 - .45, x1 + .45, y0 - .55, y1 + .1; z0, z1 = k + .18, 5.75
    for y in (q0 + .06, y0 + .3): o.kutu(((c0 + c1) / 2, y, k + .06), (c1 - c0 + .1, .20, .22), "ahsap", None, .015)
    for x in np.arange(c0 + .1, c1, .62): o.boru([(x, q0 - .18, k + .02), (x, y0 + .5, k + .02)], .075, "ahsap", 8)
    for x in (x0 + .1, x0 + 3.2, x1 - .1): o.boru([(x, y0 - .05, k - 1.05), (x, q0 + .10, k - .06)], .085, "ahsap", 8)                 # eli böğründe
    P = [(c0 + 1.35, 4.35), (PEN[0], 4.35), (c0 + 5.55, 4.35), (c0 + 7.25, 4.35)]; w, h = .92, 1.36; X = [c0] + [v for x, _ in P for v in (x - w / 2 - .07, x + w / 2 + .07)] + [c1]
    for i in range(0, len(X), 2): o.kutu(((X[i] + X[i + 1]) / 2, q0 + .10, (z0 + z1) / 2), (X[i + 1] - X[i], .16, z1 - z0), "siva", None, .01)
    for x, z in P: o.kutu((x, q0 + .10, (z0 + z - h / 2 - .07) / 2), (w + .14, .16, z - h / 2 - .07 - z0), "siva", None, .01); o.kutu((x, q0 + .10, (z1 + z + h / 2 + .07) / 2), (w + .14, .16, z1 - z - h / 2 - .07), "siva", None, .01)
    o.kutu((c0 + .08, (q0 + q1) / 2, (z0 + z1) / 2), (.16, q1 - q0, z1 - z0), "siva"); o.kutu((c1 - .08, (q0 + q1) / 2, (z0 + z1) / 2), (.16, q1 - q0, z1 - z0), "siva"); o.kutu(((c0 + c1) / 2, q1, (z0 + z1) / 2), (c1 - c0, .16, z1 - z0), "siva")
    for x in [c0 + .07, *[v for x, _ in P for v in (x - w / 2 - .15, x + w / 2 + .15)], c1 - .07]: o.kutu((x, q0 + .005, (z0 + z1) / 2), (.13, .06, z1 - z0), "ahsap", None, .01)
    for z in (z0 + .07, P[0][1] - h / 2 - .20, z1 - .10): o.kutu(((c0 + c1) / 2, q0, z), (c1 - c0, .07, .13), "ahsap", None, .01)
    for i in range(2, len(X) - 2, 2): a, b = X[i] + .1, X[i + 1] - .1; o.boru([(a, q0 + .015, z0 + .15), (b, q0 + .015, P[0][1] - h / 2 - .28)], .045, "ahsap", 6)
    for i, (x, z) in enumerate(P): pencere(o, (x, q0 + .06, z), w, h, isikli=i == 1)
    X0, X1, Y0, Y1, Z0, Z1 = PEN[0] - 1.6, PEN[0] + 1.7, q0 + .20, q0 + 3.4, z0 + .1, z1 - .1            # ışıklı oda
    for v, m in (([(X0, Y1, Z0), (X1, Y1, Z0), (X1, Y1, Z1), (X0, Y1, Z1)], "ic"), ([(X0, Y0, Z0), (X0, Y1, Z0), (X0, Y1, Z1), (X0, Y0, Z1)], "ic"), ([(X1, Y0, Z0), (X1, Y1, Z0), (X1, Y1, Z1), (X1, Y0, Z1)], "ic"), ([(X0, Y0, Z0), (X1, Y0, Z0), (X1, Y1, Z0), (X0, Y1, Z0)], "ahsap2"), ([(X0, Y0, Z1), (X1, Y0, Z1), (X1, Y1, Z1), (X0, Y1, Z1)], "ic")): o.ekle(np.array(v), [(0, 1, 2, 3)], m, .6)
    o.kutu((PEN[0] + .55, Y1 - .06, 4.45), (.62, .04, .46), "ahsap", None, .01); o.kutu((PEN[0] + .55, Y1 - .085, 4.45), (.50, .02, .34), "siva"); o.kutu((PEN[0] - .75, Y1 - .25, 3.7), (.9, .4, 1.3), "ahsap2", None, .02)
    g = np.array([PEN[0] + .27, q0 + .26, PEN[2] - h / 2 + .01]); o.donel([(0, .055), (.012, .058), (.05, .045), (.09, .02), (.10, .024), (.105, .001)], "metal", 20, g, (0, 0, 1)); o.kure(g + (0, 0, .155), .030, "lamba", 14, 10, (1, 1, 1.75)); o.boru([g + (-.02, 0, .10), g + (-.02, 0, .27)], .004, "metal", 5)            # gaz lambası
    cati(o, c0 - .75, c1 + .75, q0 - .75, q1 + .75, z1 + .02, 2.05); o.kutu(((c0 + c1) / 2, (q0 + q1) / 2, z1 + .0), (c1 - c0 + 1.3, q1 - q0 + 1.3, .05), "ahsap2")
    tas_duvar(o, (8.35, 7.15), (9.15, 7.15), z1 + .6, 8.35, .30, .2, .4); o.kutu((8.75, 7.15, 8.40), (1.0, .82, .10), "tas", None, .03); [o.kutu((8.75 + s * .3, 7.15, 8.55), (.12, .6, .22), "tas", None, .03) for s in (-1, 1)]; o.kutu((8.75, 7.15, 8.70), (1.0, .82, .08), "tas", None, .03)
    o.boru([(x1 + .3, q0 - .3, 0), (x1 + .3, q0 - .3, 2.5)], .06, "ahsap", 8)
    for i in range(26): a = r.uniform(x1 + .45, x1 + 1.6); b = r.uniform(5.2, 7.4); z = .10 + .19 * r.integers(0, 6); o.boru([(a, b, z), (a + .1, b + .02, z)] if False else [(x1 + .35, b, z), (x1 + 1.05, b + r.normal(0, .02), z)], r.uniform(.06, .095), "ahsap2", 8)      # odun yığını
    o.kutu((x0 + .55, y0 - .45, .42), (1.15, .38, .06), "ahsap2", None, .01); [o.kutu((x0 + .55 + s * .45, y0 - .45, .2), (.07, .34, .42), "ahsap", None, .01) for s in (-1, 1)]


def agac_iskelet(r, kok, boy, kalin, tur=6):
    """Dallanan ağaç: (boru listesi, uç noktaları)."""
    B, U = [], []
    def dal(p, d, L, q, k):
        n = 5; P = [p]; e = d
        for i in range(n): e = birim(e + r.normal(0, .10 + .035 * k, 3) + np.array([0, 0, .035 if k < 3 else -.015])); P.append(P[-1] + e * L / n)
        P = np.array(P); B.append((P, np.linspace(q, q * .66, n + 1)))
        if k >= tur - 2: U.extend(P[2:]); 
        if k == tur: return
        m = 2 if k < 1 else r.choice([2, 3, 3]); az = r.random() * 6.28
        for i in range(m):
            a = az + i * 6.283 / m + r.normal(0, .3); y = birim(np.cross(e, (0.3, .2, 1.))); z = np.cross(e, y); ac = r.uniform(.42, .80) if k else r.uniform(.35, .55); dal(P[-1] if i < 2 else P[r.integers(2, n)], birim(e * math.cos(ac) + (y * math.cos(a) + z * math.sin(a)) * math.sin(ac)), L * r.uniform(.66, .84), q * .66 * (.72 if i else .82), k + 1)
    dal(np.asarray(kok, float), birim((.06, 0, 1.)), boy, kalin, 0); return B, np.array(U)


def yapraklar(r, C, n, boy, en):
    """n yaprak dörtgeni: köşeler (4n, 3)."""
    c = C[r.integers(len(C), size=n)] + r.normal(0, .17, (n, 3)); y = birim(r.normal(0, 1, (n, 3)) + (0, 0, -.25)); s = birim(np.cross(y, r.normal(0, 1, (n, 3)))); L, G = boy * r.uniform(.6, 1.35, n)[:, None], en * r.uniform(.7, 1.3, n)[:, None]; return np.stack([c, c + y * L * .5 - s * G / 2, c + y * L, c + y * L * .5 + s * G / 2], 1).reshape(-1, 3)


def hizli(ad, V, mat, kol, n=4, var=None):
    """Bağımsız çokgenlerden (köşe sayısı n) hızlı örgü."""
    k = len(V) // n; me = bpy.data.meshes.new(ad); me.vertices.add(len(V)); me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel()); me.loops.add(len(V)); me.loops.foreach_set("vertex_index", np.arange(len(V), dtype=np.int32)); me.polygons.add(k); me.polygons.foreach_set("loop_start", np.arange(k, dtype=np.int32) * n); me.update(calc_edges=True); me.materials.append(mat); a = me.attributes.new("var", "FLOAT", "FACE"); a.data.foreach_set("value", (np.random.default_rng(3).random(k) if var is None else var).astype(np.float32)); o = bpy.data.objects.new(ad, me); kol.objects.link(o); return o


def otlar(r, n, yakin):
    """Çimen tutamları: her sap iki parçalı, uca doğru incelen eğri."""
    y = -17.2 + (4.4 + 17.2) * r.random(n) ** (1.9 if yakin else 1.0) + (.9 if yakin else 0); x = r.uniform(-1, 1, n) * (2.2 + (y + 17.5) * .86); k = (yol_mu(x, y) < r.uniform(.1, .7, n)) & ~((x > 1.9) & (y > 3.2)); x, y = x[k], y[k]; q = .5 + .5 * np.sin(x * 1.7 + 2.) * np.sin(y * 1.3 + 1.); q = np.clip(q + r.normal(0, .2, len(x)), .15, 1.2); h = (.07 + .20 * q) * r.uniform(.5, 1.3, len(x)); a = r.random(len(x)) * 6.283; d = np.stack([np.cos(a), np.sin(a), 0 * a], 1); e = np.stack([-np.sin(a), np.cos(a), 0 * a], 1); w = (r.uniform(.0035, .0075, len(x)) * (1 + (y + 17) * .05))[:, None]; b = np.stack([x, y, zemin(x, y) - .02], 1); g = (h * r.uniform(.15, .8, len(x)))[:, None]; m = b + d * g * .3 + np.outer(h * .6, (0, 0, 1.)); u = b + d * g + np.outer(h, (0, 0, 1.))
    return np.stack([b - e * w, b + e * w, m + e * w * .7, m - e * w * .7, m - e * w * .7, m + e * w * .7, u + e * w * .08, u - e * w * .08], 1).reshape(-1, 3)


class Ev:
    def __init__(self):
        self.sc, self.cam = sahne.temiz(); sc = self.sc; sahne.katmanli(sc); self.MT = MT = malzemeler(); self.kol = kol = bpy.data.collections.new("Ev"); sc.collection.children.link(kol); r = np.random.default_rng(11)
        o = Orgu(21); ev(o); o.nesne("Ev", MT, kol, 40.)
        xs, ys = np.concatenate([np.linspace(-60, -14, 30)[:-1], np.linspace(-14, 14, 200), np.linspace(14, 60, 30)[1:]]), np.concatenate([np.linspace(-18, 6, 200), np.linspace(6, 70, 60)[1:]]); X, Y = np.meshgrid(xs, ys, indexing="ij"); Z = zemin(X, Y); m = len(ys); V = np.stack([X, Y, Z], -1).reshape(-1, 3); F = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(len(xs) - 1) for j in range(m - 1)]; yo = yol_mu(X, Y).ravel(); y2 = np.array([yo[list(f)].mean() for f in F]) + r.normal(0, .12, len(F)); q = Orgu(3); A = [f for f, v in zip(F, y2) if v < .5]; B = [f for f, v in zip(F, y2) if v >= .5]; q.ekle(V, A, "cimen", .5); q.ekle(V, B, "toprak", .5); q.nesne("Yer", MT, kol, 80.)
        o = Orgu(8); r8 = o.r
        for x in np.arange(-13., -1.6, .02):                                # kuru taş bahçe duvarı
            if r8.random() < .30: h = r8.integers(0, 4); o.kutu((x, -1.4 + .9 * math.sin(x * .23) + r8.normal(0, .05), float(zemin(x, -1.4)) + .10 + h * .19), (r8.uniform(.22, .5), r8.uniform(.28, .42), r8.uniform(.15, .22)), "tas", np.array([[math.cos(q_), math.sin(q_), 0], [-math.sin(q_), math.cos(q_), 0], [0, 0, 1.]]) if (q_ := r8.normal(.15, .2)) or True else None, .05)
        for k, (x, y) in enumerate(((-1.45, -1.0), (-.1, -1.05))): o.boru([(x, y, -.2), (x + .03, y, 1.25)], .07, "ahsap", 8)
        for k in range(14): a = r8.uniform(-12, 12); b = r8.uniform(-14.5, 0.); s = r8.uniform(.06, .26); (o.kume((a, b, float(zemin(a, b)) + s * .25), s, "tas", 9, 6, .28) if yol_mu(a, b) < .3 else None)
        for x in (-19.5, -17.9, 12.8, 14.1, 15.6): h = r8.uniform(6.5, 9.5); y = r8.uniform(17, 26); o.boru([(x, y, float(zemin(x, y)) - .5), (x + .1, y, h * .9)], [.14, .03], "govde", 7)
        o.nesne("Bahçe", MT, kol, 45.)
        B, U = agac_iskelet(np.random.default_rng(5), (-5.9, 5.6, float(zemin(-5.9, 5.6)) - .1), 2.62, .44); U = U[U[:, 2] > 3.1]; o = Orgu(9); [o.boru(P, q, "govde", 12 if q[0] > .12 else 7 if q[0] > .03 else 4, False) for P, q in B]; [o.boru([(-5.9, 5.6, .35), (-5.9 + 1.2 * math.cos(a), 5.6 + 1.0 * math.sin(a), float(zemin(-5.9 + 1.2 * math.cos(a), 5.6 + math.sin(a))) - .06)], [.24, .05], "govde", 8) for a in np.arange(5) * 1.3]; o.nesne("Ağaç", MT, kol, 60.)
        self.yap = {ad: hizli("Yaprak " + ad, yapraklar(r, U, n, b, e), MT["yaprak_" + ad], kol) for ad, n, b, e in (("yaz", 88000, .135, .068), ("guz", 42000, .13, .068), ("bahar", 70000, .080, .060))}; self.yap["guz"].data.materials[0] = MT["yaprak_guz"]
        P = []
        for x, y, h in ((-19.5, 22, 8.4), (-17.9, 25, 7.6), (12.8, 21, 8.8), (14.1, 24, 9.2), (15.6, 19, 7.2)): v = r.random(1400); P.append(np.stack([x + r.normal(0, .55, 1400) * (1.05 - v * .8), y + r.normal(0, .5, 1400) * (1.05 - v * .8), .8 + v * h], 1))
        self.kavak = hizli("Kavak", yapraklar(r, np.concatenate(P), 26000, .16, .11), MT["yaprak_yaz"], kol); gr = np.random.default_rng(12); Vy, Vu = otlar(gr, 90000, True), otlar(gr, 70000, False); self.ot = {ad: hizli("Ot " + ad, np.concatenate([Vy, Vu]) if ad != "kis" else np.concatenate([Vy, Vu]).reshape(-1, 8, 3)[::4].reshape(-1, 3), MT["ot_" + ad], kol) for ad in ("yaz", "guz", "kis")}
        o = Orgu(14); yv = np.concatenate([[66.], np.geomspace(72, 3200, 40)]); xv = np.linspace(-1.15, 1.15, 60); Xv, Yv = np.meshgrid(xv, yv, indexing='ij'); Zv = -4.6 - .0062 * (Yv - 66) + 1.6 * np.sin(Xv * 9 + Yv * .013) * np.clip((Yv - 90) / 200, 0, 1); mv = len(yv); o.ekle(np.stack([Xv * np.maximum(Yv, 90), Yv, Zv], -1).reshape(-1, 3), [(i * mv + j, (i + 1) * mv + j, (i + 1) * mv + j + 1, i * mv + j + 1) for i in range(len(xv) - 1) for j in range(mv - 1)], "dag", .25)
        for kat, (y, h, a) in enumerate(((420., 46., .010), (1100., 150., .0045), (2600., 430., .0021))):           # uzak sırtlar
            x = np.linspace(-y * 1.1, y * 1.1, 500); z = h * (.45 + .33 * np.sin(x * a + kat * 2.1) + .20 * np.sin(x * a * 2.7 + 1 + kat) + .10 * np.sin(x * a * 6.1 + kat * 3) + .05 * np.sin(x * a * 14.3) + .025 * np.sin(x * a * 31.)); n = 6; V = np.concatenate([np.stack([x, np.full(500, y + (n - 1 - j) * h * .30), z * (1 - (j / (n - 1)) ** 1.3) - (j / (n - 1)) * (6 + .008 * y) + r.normal(0, h * .012, 500)], 1) for j in range(n)]); o.ekle(V, [(j * 500 + i, (j + 1) * 500 + i, (j + 1) * 500 + i + 1, j * 500 + i + 1) for j in range(n - 1) for i in range(499)], "dag", .3 + .2 * kat)
        o.nesne("Sırtlar", MT, kol, 60.)
        self.kisi = {}
        try:
            import beden
            for ad, yer, yon in (("anne", (PEN[0] - .20, 5.02, 2.93 + .06), -math.pi / 2 + .12), ("nine", (PEN[0] - .20, 5.02, 2.93 + .10), -math.pi / 2 + .10), ("kiz", (PEN[0] - .16, 4.95, 2.93 + .62), -math.pi / 2 + .10)): p = beden.yukle(ad, kol)["ten"]; c, s = math.cos(yon), math.sin(yon); p.matrix_world = Matrix(((c, -s, 0, yer[0]), (s, c, 0, yer[1]), (0, 0, 1, yer[2]), (0, 0, 0, 1))); self.kisi[ad] = [p, *p.children_recursive]
        except Exception as e: print("kişiler yüklenemedi:", e)
        self.gunes = {}
        for ad, yon, renk, g, ac in (("sabah", (.80, .30, -.36), (1., 1., 1.), 3.2, 1.2), ("ogle", (.36, .52, -.95), (1., 1., 1.), 3.2, .8), ("aksam", (-.86, .06, -.30), (1., 1., 1.), 3.2, 1.2)):
            l = bpy.data.lights.new(ad, "SUN"); l.energy = g; l.angle = math.radians(ac); w = bpy.data.objects.new(ad, l); kol.objects.link(w); z = -birim(yon); x = birim(np.cross((0, 0, 1.), z)); y = np.cross(z, x); w.matrix_world = Matrix([[float(v) for v in (x[i], y[i], z[i], 0)] for i in range(3)] + [[0, 0, 0, 1]]); self.gunes[ad] = w
        l = bpy.data.lights.new("Lamba", "POINT"); l.energy = 150.; l.color = (1., .55, .21); l.shadow_soft_size = .035; w = bpy.data.objects.new("Lamba", l); w.location = (PEN[0] + .27, q0_() + .30, PEN[2] - .68 + .20); kol.objects.link(w); self.lamba = w
        w = sc.world.node_tree; w.nodes.clear(); N = malzeme.Dugum(w); u = N("ShaderNodeSeparateXYZ", {"Vector": N("ShaderNodeTexCoord").outputs["Generated"]}).outputs[2]; v = N("ShaderNodeValue"); v.name = "Gök"; self.gok = v.outputs[0]; w.links.new(N("ShaderNodeBackground", {"Color": N.rampa(N.mat("ADD", N.mat("MULTIPLY", u, .5), .5), (.0, (.10, .10, .10)), (.5, (.55, .55, .55)), (.56, (1.1, 1.1, 1.1)), (1., (.75, .75, .75))), "Strength": self.gok}).outputs[0], N("ShaderNodeOutputWorld").inputs[0])
        c, s = math.cos(EGIM), math.sin(EGIM); sahne.kamera(self.cam, KAM, [(1, 0, 0), (0, -s, c), (0, c, s)], MM); sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.transparent_max_bounces = 16; sc.cycles.sample_clamp_indirect = 4

    def kur(self, mevsim, isik, kisi=None):
        for k in KAR: k.default_value = 1. if mevsim == "kis" else 0.
        for ad, o in self.yap.items(): o.hide_render = ad != mevsim
        self.kavak.hide_render = mevsim == "kis"; self.kavak.data.materials[0] = self.MT["yaprak_guz" if mevsim == "guz" else "yaprak_yaz"]
        for ad, o in self.ot.items(): o.hide_render = ad != {"bahar": "yaz"}.get(mevsim, mevsim)
        for ad, L in self.kisi.items():
            for o in L: o.hide_render = ad != kisi
        for ad, o in self.gunes.items(): o.hide_render = ad != isik
        self.gok.default_value = 1. if isik == "gok" else 0.; self.lamba.hide_render = isik != "lamba"; self.MT["lamba"].node_tree.nodes["Güç"].outputs[0].default_value = 55. if isik == "lamba" else 0.


def q0_(): return 4.9 - .55


ISLER = [("yaz", "gok", None), ("yaz", "aksam", None), ("yaz", "lamba", "anne"), ("kis", "gok", None), ("kis", "aksam", None), ("kis", "lamba", "nine"), ("guz", "gok", None), ("guz", "aksam", None), ("guz", "lamba", "anne"), ("bahar", "gok", None), ("bahar", "aksam", None), ("bahar", "lamba", "kiz"), ("kis", "lamba", "anne"), ("guz", "lamba", "nine"), ("bahar", "lamba", "anne")]


def main():
    a = argparse.ArgumentParser(); a.add_argument("--cikti", required=True); a.add_argument("--spp", type=int, default=40); a.add_argument("--en", type=int, default=1920); a.add_argument("--yalniz", default=""); a.add_argument("--kaydet", default=""); A = a.parse_args(); A.cikti = os.path.abspath(A.cikti); os.makedirs(A.cikti, exist_ok=True); W, H = A.en, round(A.en * 804 / 1920); E = None; t0 = time.time()
    for m, i, k in ISLER:
        ad = f"{m}_{i}" + (f"_{k}" if k else ""); y = f"{A.cikti}/{ad}.npz"
        if os.path.exists(y) or A.yalniz and ad not in A.yalniz.split(","): continue
        if E is None: E = Ev(); print("kuruldu", round(time.time() - t0, 1), flush=True)
        t = time.time(); E.kur(m, i, k); g, z, _, _ = sahne.cek_kat(E.sc, W, H, A.spp, f"/tmp/_ev{os.getpid()}.exr", None, 1); np.savez(y[:-4] + "_.npz", g=g.astype(np.float16), z=np.minimum(z, 6e4).astype(np.float32)); os.replace(y[:-4] + "_.npz", y); print("EV", ad, round(time.time() - t, 1), flush=True)


if __name__ == "__main__": main()
