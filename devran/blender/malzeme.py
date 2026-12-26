"""DEVRAN'ın malzemeleri: hepsi düğümle üretilir, resim dosyası yok."""
import math
import bpy


LAMBA = math.radians(2 * 20.4 - 2 * .012 * 180 / math.pi) / 12          # galeri lambalarının açısal aralığı


class Dugum:
    """Kısa düğüm kurucu: N("ShaderNodeX", {giriş: değer ya da çıkış}, özellik=değer)."""
    def __init__(self, nt): self.nt = nt
    def __call__(self, tip, gir=None, **oz):
        n = self.nt.nodes.new(tip)
        for k, v in oz.items(): setattr(n, k, v)
        for k, v in (gir or {}).items():
            s = n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): self.nt.links.new(v, s)
            else: s.default_value = v
        return n
    def mat(self, op, a, b=0., c=None):
        n = self.nt.nodes.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, bpy.types.NodeSocket): self.nt.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[0]
    def rampa(self, f, *k):
        n = self.nt.nodes.new("ShaderNodeValToRGB"); self.nt.links.new(f, n.inputs[0]); e = n.color_ramp.elements
        while len(e) < len(k): e.new(.5)
        for q, (p, c) in zip(e, k): q.position = p; q.color = (*c, 1) if len(c) == 3 else c
        return n.outputs[0]
    def karis(self, f, a, b, tip="MIX"):
        n = self.nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = tip
        for s, v in ((n.inputs[0], f), (n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, bpy.types.NodeSocket): self.nt.links.new(v, s)
            else: s.default_value = v if not isinstance(v, tuple) or len(v) == 4 else (*v, 1)
        return n.outputs[2]


def kis(N, x):
    """Işıma gücünü malzemenin 'IŞIK' düğümüyle çarpar; isiklar(k) hepsini birden kısar."""
    v = N("ShaderNodeValue"); v.name = "IŞIK"; v.outputs[0].default_value = 1.; return N.mat("MULTIPLY", x, v.outputs[0])


def isiklar(MT, k, kume=None):
    for ad, m in MT.items():
        n = m.node_tree.nodes.get("IŞIK")
        if n and (kume is None or ad in kume): n.outputs[0].default_value = k


def yeni(ad):
    m = bpy.data.materials.new(ad); nt = m.node_tree
    if nt is None: m.use_nodes = True; nt = m.node_tree
    nt.nodes.clear(); return m, nt, Dugum(nt)


def mikro(N, P):
    """Panel içi ayrıntı (m): kenara uzaklık, perçin sırası, ince ek yerleri. Paneli olmayan yüzeylerde etkisizdir."""
    nt = N.nt; q = N("ShaderNodeSeparateXYZ", {"Vector": N("ShaderNodeAttribute", attribute_name="pk").outputs["Vector"]}); w = N("ShaderNodeSeparateXYZ", {"Vector": N("ShaderNodeAttribute", attribute_name="wh").outputs["Vector"]}); x, y, W, H, rs = q.outputs[0], q.outputs[1], w.outputs[0], w.outputs[1], w.outputs[2]
    var = N.mat("GREATER_THAN", W, .001); dx, dy = N.mat("MINIMUM", x, N.mat("SUBTRACT", W, x)), N.mat("MINIMUM", y, N.mat("SUBTRACT", H, y)); d = N.mat("ADD", N.mat("MINIMUM", dx, dy), N.mat("MULTIPLY", N.mat("SUBTRACT", 1., var), 9.))
    def sira(t, L, u, ar=.17, ic=.075, r=.013):       # kenardan 'ic' içeride, 'ar' aralıklı perçinler
        n = N.mat("MAXIMUM", N.mat("ROUND", N.mat("DIVIDE", N.mat("SUBTRACT", L, 2 * ic), ar)), 1.); a = N.mat("DIVIDE", N.mat("SUBTRACT", L, 2 * ic), n); k = N.mat("DIVIDE", N.mat("SUBTRACT", t, ic), a); e = N.mat("MULTIPLY", N.mat("SUBTRACT", k, N.mat("ROUND", k)), a); f = N.mat("SUBTRACT", u, ic)
        return N("ShaderNodeMapRange", {"Value": N.mat("SQRT", N.mat("ADD", N.mat("MULTIPLY", e, e), N.mat("MULTIPLY", f, f))), "From Min": r * .72, "From Max": r * 1.25, "To Min": 1., "To Max": 0.}).outputs[0]
    pr = N.mat("MULTIPLY", N.mat("MAXIMUM", sira(x, W, dy), sira(y, H, dx)), N.mat("MULTIPLY", var, N.mat("GREATER_THAN", rs, .35)))
    # ince ek yerleri: panel başına farklı ölçekte tuğla düzeni
    v = N("ShaderNodeCombineXYZ", {0: N.mat("ADD", x, N.mat("MULTIPLY", rs, 7.3)), 1: N.mat("ADD", y, N.mat("MULTIPLY", rs, 3.1)), 2: 0.}).outputs[0]; br = N("ShaderNodeTexBrick", {"Vector": v, "Color1": (0, 0, 0, 1), "Color2": (1, 1, 1, 1), "Mortar": (.5, .5, .5, 1), "Scale": 1., "Mortar Size": .006, "Mortar Smooth": .2, "Bias": 0., "Brick Width": .82, "Row Height": .47}, offset=.37, squash=1.6, squash_frequency=3)
    ek = N.mat("MULTIPLY", br.outputs["Fac"], N.mat("MULTIPLY", var, N.mat("GREATER_THAN", rs, .55))); parca = N.mat("MULTIPLY", N("ShaderNodeSeparateColor", {0: br.outputs["Color"]}).outputs[0], N.mat("MULTIPLY", var, N.mat("GREATER_THAN", rs, .55)))
    return d, pr, ek, parca, y


def boya(ad, renk, puruz=.45, metal=0., oyna=.25, kir=.35, kabarti=.006, olcek=1., kaplama=0., puruz_oyna=.14, isi=None, ozgul=.5, ayrinti=True, asinma=.55, yakin=0.):
    """Boyalı / metal yüzey: panel başına ton farkı, lekeler, akıntı izleri, kenar aşınması, perçin ve ek yerleri. yakin: çizik, isabet izi ve merkezkaç akıntılarının gücü."""
    m, nt, N = yeni(ad); P = N("ShaderNodeTexCoord").outputs["Object"]; var = N("ShaderNodeAttribute", attribute_name="var").outputs["Fac"]; MR = lambda v, a, b, c=0., d=1.: N("ShaderNodeMapRange", {"Value": v, "From Min": a, "From Max": b, "To Min": c, "To Max": d}).outputs[0]
    leke = N("ShaderNodeTexNoise", {"Vector": P, "Scale": .55 * olcek, "Detail": 8., "Roughness": .64}).outputs["Fac"]; ince = N("ShaderNodeTexNoise", {"Vector": P, "Scale": 7. * olcek, "Detail": 7., "Roughness": .7}).outputs["Fac"]
    G = N("ShaderNodeMapping", {"Vector": P, "Scale": (1.2 * olcek, 9. * olcek, 9. * olcek)}).outputs[0]; ciz = N("ShaderNodeTexNoise", {"Vector": G, "Scale": 2.2, "Detail": 7., "Roughness": .7}).outputs["Fac"]
    ton = N.mat("ADD", 1 - oyna / 2, N.mat("MULTIPLY", var, oyna)); h = N.mat("MULTIPLY", leke, 1.6)
    c = N.karis(1., tuple(renk), N("ShaderNodeCombineColor", {0: ton, 1: ton, 2: ton}).outputs[0], "MULTIPLY"); kirli = tuple(x * y for x, y in zip(renk, (.40, .34, .29)))
    c = N.karis(N.mat("MULTIPLY", MR(leke, .42, .74), kir), c, kirli); c = N.karis(N.mat("MULTIPLY", MR(ciz, .56, .78), kir * .8), c, tuple(x * .55 for x in renk)); c = N.karis(N.mat("MULTIPLY", MR(ince, .60, .74), kir * .55), c, tuple(x * .62 for x in renk)); pek = 0.
    if ayrinti:
        d, pr, ek, parca, y = mikro(N, P); bas = N.mat("SUBTRACT", d, N.mat("MULTIPLY", N.mat("SUBTRACT", ince, .5), .16))
        c = N.karis(N.mat("MULTIPLY", parca, .16), c, tuple(x * .72 for x in renk)); c = N.karis(MR(bas, .0, .16, .42 * kir / .35, 0.), c, kirli)                   # kenarda biriken kir
        c = N.karis(N.mat("MULTIPLY", MR(bas, -.012, .012, 1., 0.), asinma), c, (.36, .345, .33) if max(renk) < .3 else (.20, .195, .19)); c = N.karis(N.mat("MULTIPLY", ek, .75), c, tuple(x * .22 for x in renk)); c = N.karis(N.mat("MULTIPLY", pr, .6), c, (.16, .155, .15))
        h2 = N.mat("SUBTRACT", N.mat("MULTIPLY", pr, .8), N.mat("MULTIPLY", ek, 1.1)); pek = N.mat("MULTIPLY", MR(bas, -.012, .012, 1., 0.), -.12)
    ycz = 0.
    if yakin:                                                          # yalnız birkaç metreden görülen izler
        q = N("ShaderNodeSeparateXYZ", {"Vector": P}); yc = N.mat("SQRT", N.mat("ADD", N.mat("MULTIPLY", q.outputs[1], q.outputs[1]), N.mat("MULTIPLY", q.outputs[2], q.outputs[2]))); s = N.mat("MULTIPLY", N.mat("ARCTAN2", q.outputs[2], q.outputs[1]), 38.); ks = lambda a, b, c_: N("ShaderNodeCombineXYZ", {0: a, 1: b, 2: c_}).outputs[0]
        ak = N("ShaderNodeTexNoise", {"Vector": ks(N.mat("MULTIPLY", s, 9.), N.mat("MULTIPLY", yc, .42), N.mat("MULTIPLY", q.outputs[0], .8)), "Scale": 1., "Detail": 5., "Roughness": .62}).outputs["Fac"]; ge = N("ShaderNodeTexNoise", {"Vector": P, "Scale": .8, "Detail": 2.}).outputs["Fac"]
        c = N.karis(N.mat("MULTIPLY", N.mat("MULTIPLY", MR(ak, .54, .72), MR(ge, .40, .62)), .50 * yakin), c, tuple(x * y for x, y in zip(renk, (.34, .27, .21))))                                     # dışa doğru savrulan akıntılar
        cz = N("ShaderNodeTexNoise", {"Vector": N("ShaderNodeMapping", {"Vector": ks(s, yc, q.outputs[0]), "Rotation": (0, 0, .62), "Scale": (1.1, 34., 34.)}).outputs[0], "Scale": 1., "Detail": 3., "Roughness": .55}).outputs["Fac"]; cz = N.mat("MULTIPLY", MR(cz, .660, .690), MR(ge, .47, .60)); c = N.karis(N.mat("MULTIPLY", cz, .42 * yakin), c, tuple(min(1., x * 1.35) for x in renk) if max(renk) > .3 else (.30, .30, .30))      # çizikler
        v = N("ShaderNodeTexVoronoi", {"Vector": ks(s, yc, N.mat("MULTIPLY", q.outputs[0], .5)), "Scale": 3.6}, feature="F1"); rk = N("ShaderNodeSeparateColor", {0: v.outputs["Color"]}).outputs[0]; ya = N.mat("MULTIPLY", N.mat("POWER", rk, 5.), .085); iz = N("ShaderNodeMapRange", {"Value": v.outputs["Distance"], "From Min": N.mat("MULTIPLY", ya, .62), "From Max": N.mat("ADD", ya, .001), "To Min": 1., "To Max": 0.}).outputs[0]; hale = N("ShaderNodeMapRange", {"Value": v.outputs["Distance"], "From Min": ya, "From Max": N.mat("ADD", N.mat("MULTIPLY", ya, 2.4), .002), "To Min": 1., "To Max": 0.}).outputs[0]
        c = N.karis(N.mat("MULTIPLY", hale, .20 * yakin), c, tuple(x * .45 for x in renk)); c = N.karis(N.mat("MULTIPLY", iz, .80 * yakin), c, (.05, .047, .045)); ycz = N.mat("SUBTRACT", N.mat("MULTIPLY", cz, -.10), N.mat("MULTIPLY", iz, -.2))                          # göktaşı tozu isabetleri
    pz = N.mat("ADD", puruz - puruz_oyna / 2, N.mat("ADD", N.mat("MULTIPLY", var, puruz_oyna), N.mat("ADD", N.mat("MULTIPLY", N.mat("SUBTRACT", leke, .5), puruz_oyna * 2), N.mat("MULTIPLY", N.mat("SUBTRACT", ince, .5), puruz_oyna * 1.6))))
    if ayrinti: pz = N.mat("ADD", pz, pek)
    if yakin: pz = N.mat("ADD", pz, ycz)
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": c, "Metallic": metal, "Roughness": N.mat("MINIMUM", N.mat("MAXIMUM", pz, .07), .95), "Coat Weight": kaplama, "Coat Roughness": .12, "Specular IOR Level": ozgul})
    if kabarti > 0:
        n1 = N("ShaderNodeBump", {"Height": N.mat("ADD", h, N.mat("MULTIPLY", ince, .35)), "Distance": kabarti * 4, "Strength": .35}).outputs[0]
        if ayrinti: n1 = N("ShaderNodeBump", {"Height": h2, "Distance": .012, "Strength": .8, "Normal": n1}).outputs[0]
        nt.links.new(n1, b.inputs["Normal"])
    if isi: b.inputs["Emission Color"].default_value = (*isi, 1); b.inputs["Emission Strength"].default_value = 1.
    nt.links.new(b.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def yakinlar():
    """Birkaç metreden görülen gövdenin malzemeleri."""
    m, nt, N = yeni("Uyarı şeridi"); q = N("ShaderNodeSeparateXYZ", {"Vector": N("ShaderNodeAttribute", attribute_name="pk").outputs["Vector"]}); f = N.mat("GREATER_THAN", N.mat("FRACT", N.mat("DIVIDE", N.mat("ADD", q.outputs[0], q.outputs[1]), .11)), .5); k = N("ShaderNodeTexNoise", {"Vector": N("ShaderNodeTexCoord").outputs["Object"], "Scale": 14., "Detail": 5.}).outputs["Fac"]; k = N("ShaderNodeMapRange", {"Value": k, "From Min": .50, "From Max": .66}).outputs[0]; c = N.karis(N.mat("MULTIPLY", k, .55), N.karis(f, (.72, .40, .02), (.028, .028, .030)), (.42, .40, .37)); nt.links.new(N("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .5}).outputs[0], N("ShaderNodeOutputMaterial").inputs[0])
    return dict(beyaz_y=boya("Seramik yakın", (.63, .61, .57), .42, 0, .26, .42, puruz_oyna=.20, asinma=.75, yakin=1.), fildis_y=boya("Fildişi yakın", (.50, .455, .385), .46, 0, .28, .42, asinma=.75, yakin=1.), gri_y=boya("Gri yakın", (.20, .205, .21), .42, .15, .45, .4, asinma=.8, yakin=.8), sari=boya("Tutamak sarısı", (.70, .39, .035), .38, 0, .12, .30, kaplama=.2, ayrinti=False, yakin=.7), uyari=m, cam_y=camlar("Oda camı", (.97, .985, .98), .97), lomboz_y=isima("Kapak penceresi", (1., .62, .30), 1.5))


def folyo(ad, renk, puruz=.16):
    """Buruşuk yalıtım folyosu."""
    m, nt, N = yeni(ad); P = N("ShaderNodeTexCoord").outputs["Object"]; v = N("ShaderNodeTexVoronoi", {"Vector": P, "Scale": 1.5}, feature="F1"); v2 = N("ShaderNodeTexVoronoi", {"Vector": P, "Scale": 4.2}, feature="F1"); n = N("ShaderNodeTexNoise", {"Vector": P, "Scale": 2.6, "Detail": 5.}).outputs["Fac"]
    h = N.mat("ADD", N.mat("ADD", N.mat("MULTIPLY", v.outputs["Distance"], .8), N.mat("MULTIPLY", v2.outputs["Distance"], .32)), N.mat("MULTIPLY", n, .7)); var = N("ShaderNodeAttribute", attribute_name="var").outputs["Fac"]; t = N.mat("ADD", .82, N.mat("MULTIPLY", var, .3))
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": N.karis(1., tuple(renk), N("ShaderNodeCombineColor", {0: t, 1: t, 2: t}).outputs[0], "MULTIPLY"), "Metallic": 1., "Roughness": puruz, "Normal": N("ShaderNodeBump", {"Height": h, "Distance": .22, "Strength": .75}).outputs[0]}); nt.links.new(b.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def lomboz(ad, guc=2.2):
    """Küçük pencere: ortası parlak, kenarı sönük sıcak ışık; bazıları karanlık."""
    m, nt, N = yeni(ad); P = N("ShaderNodeTexCoord").outputs["Object"]; var = N("ShaderNodeAttribute", attribute_name="var").outputs["Fac"]; n = N("ShaderNodeTexNoise", {"Vector": P, "Scale": .9, "Detail": 1.}).outputs["Fac"]
    ac = N("ShaderNodeMapRange", {"Value": var, "From Min": .20, "From Max": .30, "To Min": .03, "To Max": 1.}).outputs[0]; renk = N.rampa(var, (0., (1., .50, .20)), (.72, (1., .60, .30)), (.90, (1., .78, .55)), (.965, (.42, .80, 1.)))
    e = N("ShaderNodeEmission", {"Color": renk, "Strength": kis(N, N.mat("MULTIPLY", N.mat("MULTIPLY", ac, N.mat("ADD", .55, N.mat("MULTIPLY", n, .8))), guc))}); x = N("ShaderNodeMixShader", {0: N("ShaderNodeFresnel", {"IOR": 1.5}).outputs[0]}); nt.links.new(e.outputs[0], x.inputs[1]); nt.links.new(N("ShaderNodeBsdfGlossy", {"Color": (1, 1, 1, 1), "Roughness": .03}).outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def pencere(ad, guc=1.15, R=38., derin=2.4):
    """Halka penceresi: bakış yönüne göre kayan gerçek derinlikli oda (arka duvar, raflar, kapılar, tavan ışığı, ayakta duran insanlar)."""
    m, nt, N = yeni(ad); mat = N.mat; MR = lambda v, a, b, c=0., d=1.: N("ShaderNodeMapRange", {"Value": v, "From Min": a, "From Max": b, "To Min": c, "To Max": d}).outputs[0]
    P = N("ShaderNodeTexCoord").outputs["Object"]; g = N("ShaderNodeNewGeometry"); vt = lambda v: N("ShaderNodeVectorTransform", {"Vector": v}, vector_type="VECTOR", convert_from="WORLD", convert_to="OBJECT").outputs[0]; I, Nn = vt(g.outputs["Incoming"]), vt(g.outputs["Normal"])
    vm = lambda op, *a, **k: N("ShaderNodeVectorMath", {i: v for i, v in enumerate(a)}, operation=op); co = mat("MAXIMUM", vm("DOT_PRODUCT", I, Nn).outputs["Value"], .12); sc = N("ShaderNodeVectorMath", {0: I}, operation="SCALE"); nt.links.new(mat("DIVIDE", -derin, co), sc.inputs["Scale"]); Q = N("ShaderNodeSeparateXYZ", {"Vector": vm("ADD", P, sc.outputs[0]).outputs[0]})
    r = mat("SQRT", mat("ADD", mat("MULTIPLY", Q.outputs[1], Q.outputs[1]), mat("MULTIPLY", Q.outputs[2], Q.outputs[2]))); s = mat("MULTIPLY", mat("ADD", mat("ARCTAN2", Q.outputs[2], Q.outputs[1]), 7.), R); h = mat("SUBTRACT", R + 1.35, r)          # s: duvar boyunca, h: yerden yükseklik (m)
    oda = mat("FLOOR", mat("DIVIDE", s, 4.6)); so = mat("SUBTRACT", s, mat("MULTIPLY", oda, 4.6)); rs = lambda x, k: mat("FRACT", mat("MULTIPLY", mat("SINE", mat("ADD", mat("MULTIPLY", x, 12.9898 + k), k * 3.7)), 43758.5))
    ton = N.rampa(rs(oda, 1.), (0., (1., .52, .22)), (.55, (1., .62, .33)), (.80, (1., .80, .60)), (.93, (.50, .82, 1.))); ac = MR(rs(oda, 2.), .16, .20, .05, 1.)
    raf = N("ShaderNodeTexBrick", {"Vector": N("ShaderNodeCombineXYZ", {0: s, 1: h, 2: 0.}).outputs[0], "Color1": (.10, .10, .10, 1), "Color2": (.85, .85, .85, 1), "Mortar": (.42, .42, .42, 1), "Scale": 1., "Mortar Size": .012, "Mortar Smooth": .3, "Bias": -.15, "Brick Width": .34, "Row Height": .46}, offset=.27); rf = N("ShaderNodeSeparateColor", {0: raf.outputs["Color"]}).outputs[0]
    duvar = mat("MULTIPLY", N.karis(mat("GREATER_THAN", rs(oda, 3.), .55), (.62, .62, .62), raf.outputs["Color"]), MR(h, .2, 2.7, .34, 1.15)); kapi = mat("MULTIPLY", mat("LESS_THAN", mat("ABSOLUTE", mat("SUBTRACT", so, .9)), .46), mat("LESS_THAN", h, 2.05)); duvar = mat("MULTIPLY", duvar, mat("SUBTRACT", 1., mat("MULTIPLY", kapi, .62)))
    bol = mat("LESS_THAN", mat("MINIMUM", so, mat("SUBTRACT", 4.6, so)), .10); duvar = mat("MULTIPLY", duvar, mat("SUBTRACT", 1., mat("MULTIPLY", bol, .8)))
    for k in (4., 5.):                                                # insanlar: başı ve gövdesi seçilen koyu siluetler
        x = mat("SUBTRACT", so, mat("ADD", 1.4, mat("MULTIPLY", rs(oda, k), 2.9))); d1 = mat("ADD", mat("POWER", mat("ABSOLUTE", mat("DIVIDE", x, .23)), 2.6), mat("POWER", mat("ABSOLUTE", mat("DIVIDE", mat("SUBTRACT", h, .72), .78)), 4.)); d2 = mat("ADD", mat("POWER", mat("DIVIDE", x, .105), 2.), mat("POWER", mat("DIVIDE", mat("SUBTRACT", h, 1.64), .14), 2.)); var2 = mat("GREATER_THAN", rs(oda, k + 2.), .3); duvar = mat("MULTIPLY", duvar, mat("SUBTRACT", 1., mat("MULTIPLY", mat("MULTIPLY", mat("LESS_THAN", mat("MINIMUM", d1, d2), 1.), var2), .90)))
    tavan = mat("GREATER_THAN", h, 2.75); isikli = mat("LESS_THAN", mat("ABSOLUTE", mat("SUBTRACT", mat("FRACT", mat("DIVIDE", s, 1.15)), .5)), .30); p = mat("ADD", mat("MULTIPLY", mat("SUBTRACT", 1., tavan), duvar), mat("MULTIPLY", tavan, mat("ADD", .5, mat("MULTIPLY", isikli, 2.6)))); p = mat("MULTIPLY", p, mat("SUBTRACT", 1., mat("MULTIPLY", mat("LESS_THAN", h, 0.), .7)))
    e = N("ShaderNodeEmission", {"Color": ton, "Strength": kis(N, mat("MULTIPLY", mat("MULTIPLY", p, ac), guc))}); x = N("ShaderNodeMixShader", {0: N("ShaderNodeFresnel", {"IOR": 1.5}).outputs[0]}); nt.links.new(e.outputs[0], x.inputs[1]); nt.links.new(N("ShaderNodeBsdfGlossy", {"Color": (1, 1, 1, 1), "Roughness": .02}).outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); m.cycles.emission_sampling = "NONE"; return m


def isima(ad, renk, guc=1.):
    m, nt, N = yeni(ad); g = N("ShaderNodeValue"); g.name = "Güç"; g.outputs[0].default_value = guc; e = N("ShaderNodeEmission", {"Color": (*renk, 1), "Strength": kis(N, g.outputs[0])}); nt.links.new(e.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def radyator(ad):
    m, nt, N = yeni(ad); P = N("ShaderNodeSeparateXYZ", {"Vector": N("ShaderNodeTexCoord").outputs["Object"]}); r = N.mat("SQRT", N.mat("ADD", N.mat("MULTIPLY", P.outputs[1], P.outputs[1]), N.mat("MULTIPLY", P.outputs[2], P.outputs[2])))
    k = N.mat("POWER", N("ShaderNodeMapRange", {"Value": r, "From Min": 4., "From Max": 21., "To Min": 1., "To Max": 0.}).outputs[0], 2.2); var = N("ShaderNodeAttribute", attribute_name="var").outputs["Fac"]; g = N("ShaderNodeValue"); g.name = "Güç"; g.outputs[0].default_value = .16
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": (.022, .023, .026, 1), "Roughness": .38, "Metallic": .2, "Emission Color": (1., .16, .035, 1), "Emission Strength": N.mat("MULTIPLY", N.mat("MULTIPLY", k, N.mat("ADD", .55, N.mat("MULTIPLY", var, .9))), g.outputs[0])}); nt.links.new(b.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def alev(ad, renk=(.16, .42, 1.), cekirdek=(.75, .88, 1.)):
    """Motor ışığı: çıkışta parlak, uzadıkça sönen, kenarı yumuşak mavi koni (toplamalı)."""
    m, nt, N = yeni(ad); q = N("ShaderNodeSeparateXYZ", {"Vector": N("ShaderNodeAttribute", attribute_name="pk").outputs["Vector"]}); v = q.outputs[0]; y = N.mat("SUBTRACT", 1., N("ShaderNodeLayerWeight", {"Blend": .5}).outputs["Facing"]); g = N("ShaderNodeValue"); g.name = "Güç"; g.outputs[0].default_value = 0.
    s = N.mat("MULTIPLY", N.mat("POWER", N.mat("MAXIMUM", N.mat("SUBTRACT", 1., v), 0.), 2.6), N.mat("POWER", y, 2.2)); n = N("ShaderNodeTexNoise", {"Vector": N("ShaderNodeTexCoord").outputs["Object"], "Scale": .7, "Detail": 3.}).outputs["Fac"]; s = N.mat("MULTIPLY", s, N.mat("ADD", .55, n)); k = N.mat("POWER", N.mat("MAXIMUM", N.mat("SUBTRACT", 1., N.mat("MULTIPLY", v, 3.2)), 0.), 2.)
    e = N("ShaderNodeEmission", {"Color": N.karis(k, renk, cekirdek), "Strength": N.mat("MULTIPLY", N.mat("MULTIPLY", s, N.mat("ADD", .7, N.mat("MULTIPLY", k, 3.))), g.outputs[0])}); a = N("ShaderNodeAddShader"); nt.links.new(e.outputs[0], a.inputs[0]); nt.links.new(N("ShaderNodeBsdfTransparent").outputs[0], a.inputs[1]); nt.links.new(a.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); m.cycles.emission_sampling = "NONE"; return m


def camlar(ad, renk=(.55, .78, .82), saydam=.72):
    """Gözlem kubbesi: ince cam."""
    m, nt, N = yeni(ad); fr = N.mat("ADD", N("ShaderNodeFresnel", {"IOR": 1.52}).outputs[0], .02); t = N("ShaderNodeBsdfTransparent", {"Color": (*[saydam * c for c in renk], 1)}); g = N("ShaderNodeBsdfGlossy", {"Color": (1, 1, 1, 1), "Roughness": .02}); x = N("ShaderNodeMixShader", {0: fr}); nt.links.new(t.outputs[0], x.inputs[1]); nt.links.new(g.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def icerisi(ad, renk, renk2=None, guc=1., olcek=3., ozgul=.2, havuz=1.):
    """Galeri içi yüzey: lambaların havuz havuz düşen sıcak ışığı malzemeye işlenmiştir (gürültüsüz ve ucuz)."""
    m, nt, N = yeni(ad); P = N("ShaderNodeTexCoord").outputs["Object"]; q = N("ShaderNodeSeparateXYZ", {"Vector": P}); var = N("ShaderNodeAttribute", attribute_name="var").outputs["Fac"]
    a = N.mat("DIVIDE", N.mat("SUBTRACT", N.mat("MODULO", N.mat("ADD", N.mat("ARCTAN2", q.outputs[2], q.outputs[1]), 2 * math.pi), math.pi / 3), math.pi / 6), LAMBA); u = N.mat("MULTIPLY", N.mat("SUBTRACT", N.mat("FRACT", N.mat("ADD", a, 100.)), .5), 3.4); dx = N.mat("SUBTRACT", q.outputs[0], .55); r = N.mat("SQRT", N.mat("ADD", N.mat("MULTIPLY", q.outputs[1], q.outputs[1]), N.mat("MULTIPLY", q.outputs[2], q.outputs[2]))); dh = N.mat("SUBTRACT", r, 34.9)
    d2 = N.mat("ADD", N.mat("ADD", N.mat("MULTIPLY", u, u), N.mat("MULTIPLY", dx, dx)), N.mat("MULTIPLY", dh, dh)); isik = N.mat("ADD", .16, N.mat("DIVIDE", 3.0 * havuz, N.mat("ADD", d2, 1.1)))
    n = N("ShaderNodeTexNoise", {"Vector": P, "Scale": olcek, "Detail": 5., "Roughness": .65}).outputs["Fac"]; k = N("ShaderNodeMapRange", {"Value": n, "From Min": .35, "From Max": .68}).outputs[0]; c = N.karis(k, tuple(renk), tuple(renk2 or [x * .45 for x in renk])); t = N.mat("ADD", .62, N.mat("MULTIPLY", var, .75)); c = N.karis(1., c, N("ShaderNodeCombineColor", {0: t, 1: t, 2: t}).outputs[0], "MULTIPLY")
    e = N.karis(1., c, (1., .67, .37), "MULTIPLY"); b = N("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": .5, "Specular IOR Level": ozgul, "Emission Color": e, "Emission Strength": kis(N, N.mat("MULTIPLY", isik, guc))}); nt.links.new(b.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); m.cycles.emission_sampling = "NONE"; return m


def hepsi():
    ic = dict(ic_duvar=icerisi("İç duvar", (.72, .66, .58), (.60, .53, .45), .8, 1.), ic_yol=icerisi("Yol", (.46, .37, .28), (.30, .24, .18), 1., 2.), ic_cim=icerisi("Çim", (.085, .135, .032), (.022, .048, .012), 1.6, 9.), ic_yaprak=icerisi("Yaprak", (.105, .165, .040), (.010, .026, .006), 1.9, 13.),
              ic_su=icerisi("Havuz", (.02, .22, .25), (.03, .34, .36), 1.3, 1.2, 1.), ic_ahsap=icerisi("Ahşap", (.34, .17, .07), (.20, .09, .035), 1.1, 2.), ic_kumas=icerisi("Kumaş", (.55, .42, .34), (.10, .16, .22), 1.2, .45), ic_ten=icerisi("Ten", (.52, .32, .22), None, 1.2, 1.), ic_lamba=isima("Lamba", (1., .70, .38), 16.), ic_ekran=isima("Ekran", (.30, .75, 1.), 2.2), cam=camlar("Tavan camı", (.92, .96, .97), .86))
    ic["ic_ekran"].cycles.emission_sampling = "NONE"; ic["ic_lamba"].cycles.emission_sampling = "NONE"
    return dict(ic,
        kirmizi=boya("Kırmızı", (.42, .035, .02), .42, 0, .15, .3), beyaz=boya("Seramik", (.63, .61, .57), .44, 0, .17, .30), fildis=boya("Fildişi", (.47, .435, .375), .50, 0, .30, .35), gri=boya("Gri", (.20, .205, .21), .44, .1, .5, .35), koyu=boya("Grafit", (.040, .041, .046), .50, .1, .95, .3, .008, 1.4),
        firuze=boya("Firuze", (.012, .175, .205), .34, 0, .22, .30, kaplama=.25), bakir=boya("Bakır", (.72, .345, .20), .30, 1., .25, .35), titan=boya("Titan", (.30, .275, .25), .36, 1., .4, .3), celik=boya("Çelik", (.58, .57, .55), .28, 1., .3, .25), alt=boya("Alt", (.016, .016, .018), .62, .2, .6, .1, 0),
        boru=boya("Boru", (.33, .32, .30), .52, 0, .7, .3), yazi=boya("Yazı", (.022, .024, .028), .42, 0, .1, .35), yazi_ac=boya("Açık yazı", (.70, .67, .61), .42, 0, .1, .25), folyo=folyo("Folyo", (.88, .52, .24)), folyo_g=folyo("Gümüş folyo", (.70, .69, .66), .2), pencere=pencere("Pencere"), lomboz=lomboz("Lomboz"), kubbe=camlar("Kubbe camı"), radyator=radyator("Radyatör"),
        isik_beyaz=isima("Beyaz çakar", (1., .97, .92), 0.), isik_kirmizi=isima("Kırmızı seyir", (1., .045, .02), 26.), isik_firuze=isima("Firuze seyir", (.05, .85, 1.), 20.), projektor=isima("Projektör", (1., .86, .66), 34.), alev=isima("Motor", (.45, .74, 1.), 0.), huzme=alev("Hüzme"), kor=isima("Kor", (1., .22, .04), 5.), ic=isima("İç ışık", (1., .60, .30), 3.2))
