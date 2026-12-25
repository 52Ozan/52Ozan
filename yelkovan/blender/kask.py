"""Pilotun kaskı ve kabinin içi: kara deliği vizörünün aynasında taşıyan yakın plan.

Kask merkezi orijinde, yüzü +X'e bakar, yukarı +Z. Birim metre.
"""
import bpy, math, random
import numpy as np
from mathutils import Matrix, Vector
import gemi
from gemi import Mesh, NT, nodes, revolve, box, tube, surface_mat, vnoise

AX, AY, AZ = .138, .160, .152           # vizör elipsoidinin yarı eksenleri


def yon(al, ps): return np.stack([np.cos(al), np.sin(al) * np.cos(ps), np.sin(al) * np.sin(ps)], -1)
def elips(d, ek=0.):
    """d yönünde elipsoid yüzeyi + dışa doğru ek kalınlık; arkaya doğru kask uzar."""
    a = np.where(d[..., 0] > 0, AX, .172); r = 1 / np.sqrt((d[..., 0] / a) ** 2 + (d[..., 1] / AY) ** 2 + (d[..., 2] / np.where(d[..., 2] > 0, AZ * 1.03, AZ)) ** 2); return d * (r + ek)[..., None]
def agiz(ps):
    """Vizör açıklığının sınırı: X ekseninden açı."""
    y, z = np.abs(np.cos(ps)) / math.radians(82), np.abs(np.sin(ps)) / np.where(np.sin(ps) > 0, math.radians(50), math.radians(47)); return (y ** 2.9 + z ** 2.9) ** (-1 / 2.9)


def ekran_dokusu(h=256):
    """Yedi göstergenin çizimi (yalnızca numpy): yörünge, zaman oranı, ufuk, spektrum..."""
    R = np.random.default_rng(4); W = h * 7; A = np.zeros((h, W, 3), np.float32); Y, X = np.mgrid[0:h, 0:h].astype(np.float32) / h; kc = np.array([(.25, .75, 1.), (1., .52, .14), (.3, 1., .55)], np.float32)
    ciz = lambda d, w=.006: np.exp(-(d / w) ** 2)
    for i in range(7):
        c = kc[(0, 1, 0, 0, 2, 0, 1)[i]]; g = .05 * (ciz((X * 8) % 1 - .5, .03) + ciz((Y * 8) % 1 - .5, .03)); k = np.zeros((h, h, 3), np.float32) + (.012 + g)[..., None] * c
        if i in (1, 3):   # yörünge haritası: ufuk, foton halkası, düşüş sarmalı
            r, a = np.hypot(X - .5, Y - .5), np.arctan2(Y - .5, X - .5); k += (ciz(r - .10, .008) * 1.5)[..., None] * np.array([1, .45, .12]) + sum(ciz(r - q, .003) for q in (.2, .3, .4))[..., None] * c * .5
            for t in np.linspace(0, 1, 700): rr = .44 * (1 - t) ** .6 + .10; an = 2.2 + 9 * t ** 2; y, x = int((.5 + rr * math.sin(an)) * h), int((.5 + rr * math.cos(an)) * h); k[max(0, y - 1):y + 2, max(0, x - 1):x + 2] = (1, .95, .8)
        elif i in (0, 4):  # eğriler
            for q in range(3): k += ciz(Y - (.75 - .5 * np.exp(-((X - .2 * q) * 2.2)) * (1 + .12 * np.sin(X * 40 + q * 2) * (q == 1))), .006)[..., None] * kc[q]
        elif i in (2, 5):  # yapay ufuk / çubuklar
            if i == 2: k[Y > .5 + .12 * (X - .5)] += np.array([.35, .16, .03]); k[Y <= .5 + .12 * (X - .5)] += np.array([.02, .10, .22]); k += (ciz(Y - .5 - .12 * (X - .5), .006))[..., None]
            else:
                for q in range(12): v = R.random() * .7 + .1; k[(X > .06 + q * .075) & (X < .115 + q * .075) & (Y > .92 - v) & (Y < .92)] = c * (.9 if q % 4 else 1.) if q % 4 else np.array([1, .3, .1])
        else:
            for q in range(13): y = int((.1 + .065 * q) * h); x = 20; n = R.integers(3, 9); 
            for q in range(13):
                y = int((.1 + .065 * q) * h); x = 20
                while x < h * R.uniform(.5, .92): w = int(R.integers(5, 26)); k[y:y + 7, x:x + w] = c * R.uniform(.5, 1.); x += w + 6
        k[:3] = k[-3:] = 0; k[:, :3] = k[:, -3:] = 0; A[:, i * h:(i + 1) * h] = k
    im = bpy.data.images.new("ekranlar", W, h, float_buffer=True, alpha=False); im.colorspace_settings.name = "Linear Rec.709"; b = np.ones((h, W, 4), np.float32); b[..., :3] = A[::-1]; im.pixels.foreach_set(b.ravel()); im.update(); im.pack(); return im


def halka(M, dizi, mat, tone=.5, edge=None, kapali=False):
    """Eş uzunlukta kapalı halkalardan yüzey."""
    n, k = len(dizi), len(dizi[0]); f = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)]
    M.add(np.concatenate(dizi), f, mat, tone, None if edge is None else np.repeat(edge, k))


def build(coll_name="Kask"):
    coll = bpy.data.collections.new(coll_name); bpy.context.scene.collection.children.link(coll); rng = random.Random(11); MT = {}
    MT["kabuk"] = surface_mat("Kask kabuğu", (.74, .73, .70), .30, var=.04, wear=(.20, .19, .18), wearamt=.7, grime=.55, bump=.05, coat=.35)
    MT["lastik"] = surface_mat("Conta", (.018, .018, .02), .62, var=.1, grime=.2, bump=.15); MT["metal"] = surface_mat("Kask metali", (.46, .45, .43), .28, metal=1., var=.1, grime=.4, bump=.08); MT["kizil"] = surface_mat("Kask kızıl", (.45, .018, .012), .35, var=.05, grime=.4, coat=.2)
    MT["koyu"] = surface_mat("Kabin koyu", (.045, .047, .052), .5, var=.3, grime=.3); MT["gri"] = surface_mat("Kabin gri", (.16, .165, .175), .45, var=.3, grime=.4)
    # kumaş: dokuma + kırışık
    m, nt = nodes("Uçuş giysisi"); N = NT(nt); tc = N("ShaderNodeTexCoord").outputs["Object"]; sp = N("ShaderNodeSeparateXYZ", {"Vector": tc}); w = lambda o, f: N.math("SINE", N.math("MULTIPLY", o, f))
    dk = N.math("MULTIPLY", w(N.math("ADD", sp.outputs[1], N.math("MULTIPLY", sp.outputs[0], .7)), 2600.), w(N.math("ADD", sp.outputs[2], N.math("MULTIPLY", sp.outputs[0], .7)), 2600.)); nz = N("ShaderNodeTexNoise", {"Vector": tc, "Scale": 28., "Detail": 5.}).outputs["Fac"]
    bp = N("ShaderNodeBump", {"Strength": .5, "Distance": .0012, "Height": dk}); bp = N("ShaderNodeBump", {"Strength": .5, "Distance": .008, "Height": nz, "Normal": bp.outputs[0]})
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": N.mix(nz, (.50, .47, .42), (.60, .575, .53)), "Roughness": .82, "Normal": bp.outputs[0], "Sheen Weight": .25}); nt.links.new(b.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); MT["kumas"] = m
    # vizör: altın kaplı ayna + kılcal çizik + toz
    m, nt = nodes("Vizör"); N = NT(nt); tc = N("ShaderNodeTexCoord").outputs["Object"]
    ciz = N("ShaderNodeTexNoise", {"Vector": N("ShaderNodeMapping", {"Vector": tc, "Scale": (40, 900, 60), "Rotation": (.4, .2, .9)}).outputs[0], "Scale": 1., "Detail": 1.5}).outputs["Fac"]; ciz2 = N("ShaderNodeTexNoise", {"Vector": N("ShaderNodeMapping", {"Vector": tc, "Scale": (60, 50, 800), "Rotation": (-.7, .1, .3)}).outputs[0], "Scale": 1., "Detail": 1.5}).outputs["Fac"]
    ks = N.math("MULTIPLY", N.math("SUBTRACT", N.math("MAXIMUM", ciz, ciz2), .70, clamp=True), 4., clamp=True); toz = N("ShaderNodeTexNoise", {"Vector": tc, "Scale": 9., "Detail": 6., "Roughness": .72}).outputs["Fac"]; ben = N("ShaderNodeTexNoise", {"Vector": tc, "Scale": 420., "Detail": 1.}).outputs["Fac"]
    g = N("ShaderNodeBsdfPrincipled", {"Base Color": (.78, .66, .50, 1), "Metallic": 1., "Roughness": N.math("ADD", .018, N.math("ADD", N.math("MULTIPLY", ks, .22), N.math("MULTIPLY", N.math("SUBTRACT", toz, .55, clamp=True), .25)))}); df = N("ShaderNodeBsdfDiffuse", {"Color": (.7, .68, .64, 1)})
    x = N("ShaderNodeMixShader", {0: N.math("ADD", N.math("MULTIPLY", N.math("SUBTRACT", ben, .74, clamp=True), .7), N.math("ADD", N.math("MULTIPLY", N.math("SUBTRACT", toz, .48, clamp=True), .055), N.math("MULTIPLY", ks, .05)), clamp=True)}); nt.links.new(g.outputs[0], x.inputs[1]); nt.links.new(df.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); MT["vizor"] = m
    for nm, col, st in (("e_mavi", (.25, .72, 1.), 5.), ("e_kehribar", (1., .48, .10), 6.), ("e_yesil", (.25, 1., .45), 4.), ("e_kizil", (1., .06, .03), 6.), ("e_beyaz", (.9, .95, 1.), 9.)):
        m, nt = nodes(nm); N = NT(nt); e = N("ShaderNodeEmission", {"Color": (*col, 1), "Strength": st}); nt.links.new(e.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); MT[nm] = m
    ad = list(MT); ID = {n: i for i, n in enumerate(ad)}; mats = [MT[n] for n in ad]
    K = Mesh(); ps = np.linspace(0, 2 * np.pi, 360, endpoint=False); a0 = agiz(ps)
    # vizör
    halka(K, [elips(yon(np.maximum(a0 * q, 1e-4), ps)) for q in np.linspace(0, 1.03, 90)], ID["vizor"])
    # kabuk: ağız kenarından dönüp arkaya
    Q = [(1.000, .001, 1.), (1.000, .0075, 1.), (1.006, .0105, 1.), (1.018, .0118, .8), (1.035, .0122, .2)]; R = [elips(yon(a0 * q, ps), e) for q, e, _ in Q]; E = [e for *_, e in Q]
    for q in np.linspace(0, 1, 60)[1:]: al = a0 * 1.035 + (np.pi - 1e-3 - a0 * 1.035) * q; R.append(elips(yon(al, ps), .0122)); E.append(0.)
    halka(K, R, ID["kabuk"], .5, E)
    def serit(q, e, r, mat, seg=12):   # açıklığı izleyen fitil
        c = elips(yon(a0 * q, ps), e); t = np.roll(c, -1, 0) - np.roll(c, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = c / np.linalg.norm(c, axis=1, keepdims=True); n -= t * (n * t).sum(1, keepdims=True); n /= np.linalg.norm(n, axis=1, keepdims=True); b = np.cross(t, n)
        halka(K, [c + r * (math.cos(u) * n + math.sin(u) * b) for u in np.linspace(0, 2 * np.pi, seg + 1)], ID[mat])
    serit(.985, .0012, .0042, "lastik"); serit(1.075, .0125, .0016, "lastik"); serit(1.045, .0128, .0022, "metal")
    for u in np.linspace(0, 2 * np.pi, 33)[:-1]:    # çerçeve vidaları
        a = float(agiz(np.array(u))) * 1.115; d = yon(np.array(a), np.array(u)); p = elips(d, .0122); n = Vector(d); T = Matrix.Translation(p) @ n.to_track_quat("X", "Z").to_matrix().to_4x4(); revolve(K, [(-.001, .0036), (.0008, .0036), (.0013, .0030), (.0013, .0014), (.0004, .0012), (.0004, 0.)], ID["metal"], T, 14, .5)
    # yan menteşe kapakları, tepe şeridi, kask lambası
    for s in (-1, 1):
        d = np.array([-.10, s, .02]); d /= np.linalg.norm(d); p = elips(d, .010); T = Matrix.Translation(p) @ Vector(d).to_track_quat("X", "Z").to_matrix().to_4x4()
        revolve(K, [(-.01, .036), (.008, .036), (.0105, .034), (.0105, .027), (.0085, .026), (.0085, .012), (.012, .011), (.012, .0)], ID["metal"], T, 56, .5); revolve(K, [(.0086, .0255), (.0092, .025), (.0092, .013), (.0086, .0125)], ID["kizil"], T, 48, .5)
        for q in np.linspace(0, 2 * np.pi, 7)[:-1]: revolve(K, [(.0105, .0022), (.0118, .0020), (.0118, .0)], ID["lastik"], T @ Matrix.Translation((0, .0305 * math.cos(q), .0305 * math.sin(q))), 10)
        # lamba kutusu
        d = np.array([.10, s * .86, .56]); d /= np.linalg.norm(d); p = elips(d, .021); B = Vector((1, s * .25, .05)).normalized().to_track_quat("X", "Z").to_matrix(); box(K, p, (.060, .028, .025), ID["gri"], np.array(B), .005, .3)
        T = Matrix.Translation(p + np.array(B) @ np.array([.030, 0, 0])) @ B.to_4x4(); revolve(K, [(0, .0105), (.004, .0105), (.004, .0090), (-.004, .0072), (-.004, 0)], ID["metal"], T, 28); revolve(K, [(-.002, .0068), (-.0015, .0)], ID["e_beyaz"], T, 20)
    al = np.linspace(math.radians(62), math.radians(150), 40)
    for k, mt in ((-1, "kizil"), (0, "kabuk"), (1, "kizil")):
        L = [elips(yon(al, np.full(40, math.pi / 2 + (k * .13 + o) / 1.0)), .0127) for o in (-.05, .05)] if k else None
        if L: K.add(np.concatenate(L), [(i, i + 1, 41 + i, 40 + i) for i in range(39)], ID[mt], .5)
    # boyun halkası + yaka
    T = Matrix.Translation((-.018, 0, -.150)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    revolve(K, [(-.02, .118), (.0, .126), (.004, .133), (.016, .135), (.020, .131), (.024, .137), (.040, .139), (.044, .134), (.060, .131)], ID["metal"], T, 120, .5); revolve(K, [(.0245, .1375), (.0265, .1395), (.0375, .1410), (.0395, .1395)], ID["kizil"], T, 120, .5)
    for q in np.linspace(0, 2 * np.pi, 9)[:-1]: c, s = math.cos(q + .2), math.sin(q + .2); box(K, (-.018 + .141 * c, .141 * s, -.182), (.012, .034, .024), ID["gri"], np.array(Matrix.Rotation(q + .2, 3, "Z")), .003, .4)
    # gövde: omuzlar (kırışık kumaş)
    nu, nv = 150, 220; U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 2 * np.pi, nv, endpoint=False), indexing="ij"); om = .145 + .20 * U ** .55; y = om * np.cos(V) * (1 + .42 * U ** .8); x = om * np.sin(V) * (.80 - .1 * U) - .02; z = -.205 - .02 * U - .40 * U ** 2.1 - .05 * np.abs(np.cos(V)) * U
    P = np.stack([x, y, z], -1).reshape(-1, 3); kr = vnoise(P * [16, 11, 30], 4, 21) - .5; kr2 = 1 - np.abs(vnoise(P * [9, 14, 22] + 7, 3, 33) - .5) * 4; r = np.stack([P[:, 0], P[:, 1], np.zeros(len(P))], -1); r /= np.linalg.norm(r, axis=1, keepdims=True); amp = np.clip(U.ravel() * 6, 0, 1); P += (r + [0, 0, .8]) * ((kr * .022 + np.maximum(kr2, 0) ** 2 * .012) * amp)[:, None]
    ix = np.arange(nu * nv).reshape(nu, nv); K.add(P, [(ix[i, j], ix[i + 1, j], ix[i + 1, (j + 1) % nv], ix[i, (j + 1) % nv]) for i in range(nu - 1) for j in range(nv)], ID["kumas"])
    for s in (-1, 1):   # omuz kemerleri
        X = np.linspace(0, 1, 26); pts = np.stack([.155 - .02 * X ** 2 - .33 * X, s * (.125 + .045 * X), -.36 + .175 * np.sin(np.pi * np.clip(X * .95 + .05, 0, 1)) ** .8], -1)
        for o in range(-3, 4): tube(K, pts + [0, o * .0062, 0], .0036, ID["koyu"], 6, .5)
        box(K, (.142, s * .131, -.262), (.014, .058, .034), ID["metal"], np.array(Matrix.Rotation(.5, 3, "Y")), .003, .5)
    kask = K.build("Kask", mats, coll)
    # koltuk başlığı ve kabin
    C = Mesh(); box(C, (-.265, 0, -.03), (.10, .40, .40), ID["koyu"], None, .035, .5); box(C, (-.30, 0, -.42), (.14, .62, .55), ID["koyu"], None, .05, .4)
    for s in (-1, 1): box(C, (-.215, s * .165, -.02), (.09, .06, .24), ID["gri"], np.array(Matrix.Rotation(s * .3, 3, "Z")), .02, .4)
    n = 64
    for i in range(n):          # arka duvar: kavisli, cihaz dolu
        q = math.pi * (.5 + (i + .5) / n); R_ = 1.45
        for j in range(9):
            z = -.95 + .24 * j; d = rng.uniform(.03, .16); mt = rng.choice(["koyu", "koyu", "gri", "koyu", "metal"]); box(C, ((R_ - d / 2) * math.cos(q) - .15, (R_ - d / 2) * math.sin(q), z), (d, math.pi * R_ / n * .94, .225), ID[mt], np.array(Matrix.Rotation(q, 3, "Z")), .008, rng.random())
            if rng.random() < .30: box(C, ((R_ - d - .006) * math.cos(q) - .15, (R_ - d - .006) * math.sin(q), z + rng.uniform(-.07, .07)), (.004, rng.uniform(.008, .03), rng.uniform(.006, .012)), ID[rng.choice(["e_mavi", "e_kehribar", "e_kehribar", "e_yesil", "e_kizil", "e_mavi"])], np.array(Matrix.Rotation(q, 3, "Z")), .001)
    for z, b in ((1.72, .1), (-1.25, .1)): box(C, (-.2, 0, z), (3.2, 4.4, b), ID["koyu"])
    for s in (-1, 1): box(C, (.42, s * 2.15, .2), (1.6, .10, 3.0), ID["koyu"])
    # ön taraf: ön cam çerçevesi (vizörde yansır) ve gösterge paneli
    for y0, y1, z0, z1 in ((-2.2, 2.2, 1.22, 1.7), (-2.2, 2.2, -1.3, -.40), (-2.2, -1.86, -1.3, 1.7), (1.86, 2.2, -1.3, 1.7)): box(C, (1.12, (y0 + y1) / 2, (z0 + z1) / 2), (.06, y1 - y0, z1 - z0), ID["koyu"])
    for s in (-1, 1): box(C, (1.10, s * .74, .42), (.05, .034, 1.75), ID["gri"], np.array(Matrix.Rotation(s * .20, 3, "X")), .008)
    Rm = np.array(Matrix.Rotation(.75, 3, "Y")); box(C, (.90, 0, -.50), (.05, 2.6, .40), ID["koyu"], Rm, .01)
    kabin = C.build("Kabin", mats, coll)
    # ekranlar: tek dokuda yedi gösterge
    im = ekran_dokusu(); m, nt = nodes("Ekran"); N = NT(nt); tx = N("ShaderNodeTexImage", image=im, extension="CLIP"); e = N("ShaderNodeEmission", {"Color": tx.outputs[0], "Strength": 7.}); nt.links.new(N("ShaderNodeUVMap", uv_map="uv").outputs[0], tx.inputs[0]); nt.links.new(e.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); MT["ekran"] = m
    V, F = [], []
    for i in range(7):
        c = np.array([.885, -.96 + .32 * i, -.475]); y, z = np.array([0, .145, 0]), Rm @ np.array([0, 0, .150]); V += [c - y - z, c + y - z, c + y + z, c - y + z]; F.append((4 * i + 3, 4 * i + 2, 4 * i + 1, 4 * i))
    me = bpy.data.meshes.new("Ekranlar"); me.from_pydata([tuple(v) for v in V], [], F); uv = me.uv_layers.new(name="uv")
    for i in range(7):   # pilot +X'e bakar: ekranın solu +Y
        for l, (a, b) in zip(range(4 * i, 4 * i + 4), ((0, 1), (1, 1), (1, 0), (0, 0))): uv.data[l].uv = ((6 - i + (1 - a if False else a)) / 7, b)
    me.materials.append(m); o = bpy.data.objects.new("Ekranlar", me); coll.objects.link(o)
    for q in MT.values(): q.cycles.emission_sampling = "NONE"       # minik lambalar ışık örneklemesini yavaşlatmasın
    # kask yazıları
    def yaz(body, size, al, ps, mat):
        cu = bpy.data.curves.new("Yazı", "FONT"); cu.body = body; cu.size = size; cu.space_character = 1.2; cu.align_x = "CENTER"; cu.align_y = "CENTER"; f = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        if __import__("os").path.exists(f): cu.font = bpy.data.fonts.load(f, check_existing=True)
        o = bpy.data.objects.new("Yazı", cu); coll.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
        co = np.array([v.co for v in me.vertices]); R_ = .165; P = elips(np.array([Matrix.Rotation(0, 3, "Z") @ Vector((math.cos(al - c[1] / R_) , math.sin(c[0] / R_), math.sin(al - c[1] / R_) * 1.0)) for c in co]) if False else np.stack([np.cos(al + co[:, 1] / R_) * np.cos(co[:, 0] / R_), np.cos(al + co[:, 1] / R_) * np.sin(co[:, 0] / R_), np.sin(al + co[:, 1] / R_)], -1), .0130)
        me.vertices.foreach_set("co", P.ravel()); me.materials.clear(); me.materials.append(MT[mat]); me.update(); n = len(me.vertices)
        for nm, val in (("tone", .3), ("edge", 0.), ("grime", .3)): a = me.attributes.new(nm, "FLOAT", "POINT"); a.data.foreach_set("value", np.full(n, val, np.float32))
        o = bpy.data.objects.new("Kask yazısı " + body, me); coll.objects.link(o)
    yaz("YELKOVAN", .0165, math.radians(61), 0, "lastik")
    return coll, MT
