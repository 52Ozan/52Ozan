"""Halkanın içindeki hayat: domates bahçesi, çay sofrası, seksek çizgileri, insanlar. Yalnız yakından görülen blokların içi bununla kurulur.

Her şey önce düz bir zeminde kurulur (X: halka boyunca metre, Y: enine, Z: yukarı), sonra halkanın yarıçapına bükülür. Işık gerçektir:
her bloğun kendi "akşam güneşi" ve yumuşak dolgu ışığı vardır, yalnız o bloğun içini aydınlatır.
"""
import math, os
import numpy as np
import bpy
from mathutils import Matrix
from orgu import Orgu, birim
import malzeme, yol

RT = yol.RT; YARIM = 12.7; EN = 4.68; TAV = 4.95                         # zemin yarıçapı, blok yarı boyu, yarı en, tavan yüksekliği


# ---------------------------------------------------------------- malzemeler
def yalin(ad, renk, renk2=None, olcek=3., puruz=.7, ozgul=.25, oyna=.5, kabarti=0., isi=0., gecir=0., metal=0.):
    """Gölgeyi gerçekten alan sade yüzey; doku düz zemin koordinatından okunur. gecir: yaprağın arkadan aydınlanma payı."""
    m, nt, N = malzeme.yeni(ad); P = N("ShaderNodeAttribute", attribute_name="duz").outputs["Vector"]; var = N("ShaderNodeAttribute", attribute_name="var").outputs["Fac"]; n = N("ShaderNodeTexNoise", {"Vector": P, "Scale": olcek, "Detail": 4., "Roughness": .62}).outputs["Fac"]; k = N("ShaderNodeMapRange", {"Value": n, "From Min": .34, "From Max": .66}).outputs[0]; c = N.karis(k, tuple(renk), tuple(renk2 or [x * .6 for x in renk])); t = N.mat("ADD", 1 - oyna / 2, N.mat("MULTIPLY", var, oyna)); c = N.karis(1., c, N("ShaderNodeCombineColor", {0: t, 1: t, 2: t}).outputs[0], "MULTIPLY")
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": puruz, "Specular IOR Level": ozgul, "Metallic": metal})
    if kabarti: nt.links.new(N("ShaderNodeBump", {"Height": n, "Distance": kabarti, "Strength": .6}).outputs[0], b.inputs["Normal"])
    if isi: nt.links.new(c, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = isi; m.cycles.emission_sampling = "NONE"
    s = b.outputs[0]
    if gecir: x = N("ShaderNodeMixShader", {0: gecir}); nt.links.new(s, x.inputs[1]); nt.links.new(N("ShaderNodeBsdfTranslucent", {"Color": N.karis(1., c, (1.25, 1.35, .55), "MULTIPLY")}).outputs[0], x.inputs[2]); s = x.outputs[0]
    nt.links.new(s, N("ShaderNodeOutputMaterial").inputs[0]); return m


def doseme(ad, renk, derz, w, h, puruz=.6, kayma=.5, oyna=.35, kal=.018, cevir=False):
    """Karo ya da tahta döşeme."""
    m, nt, N = malzeme.yeni(ad); P = N("ShaderNodeAttribute", attribute_name="duz").outputs["Vector"]
    if cevir: P = N("ShaderNodeMapping", {"Vector": P, "Rotation": (0, 0, math.pi / 2)}).outputs[0]
    b = N("ShaderNodeTexBrick", {"Vector": P, "Color1": (*renk, 1), "Color2": (*[x * (1 - oyna) for x in renk], 1), "Mortar": (*derz, 1), "Scale": 1., "Mortar Size": kal, "Mortar Smooth": .1, "Bias": 0., "Brick Width": w, "Row Height": h}, offset=kayma); n = N("ShaderNodeTexNoise", {"Vector": P, "Scale": 5., "Detail": 5., "Roughness": .65}).outputs["Fac"]; t = N.mat("ADD", .62, N.mat("MULTIPLY", n, .76)); c = N.karis(1., b.outputs["Color"], N("ShaderNodeCombineColor", {0: t, 1: t, 2: t}).outputs[0], "MULTIPLY")
    q = N("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": puruz, "Specular IOR Level": .3, "Normal": N("ShaderNodeBump", {"Height": b.outputs["Fac"], "Distance": -.01, "Strength": .7}).outputs[0]}); nt.links.new(q.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def resimli(ad, a, puruz=.85):
    """a: (h, w, 4) 0..1 resim; UV'siz, 'uv2' özniteliğiyle okunur. Alfa saydamlıktır."""
    h, w = a.shape[:2]; im = bpy.data.images.new(ad, w, h, alpha=True, float_buffer=False); im.pixels.foreach_set(np.ascontiguousarray(a[::-1], np.float32).ravel()); im.update(); m, nt, N = malzeme.yeni(ad); t = N("ShaderNodeTexImage", {"Vector": N("ShaderNodeAttribute", attribute_name="uv2").outputs["Vector"]}, extension="CLIP"); t.image = im
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": t.outputs[0], "Roughness": puruz, "Specular IOR Level": .1}); x = N("ShaderNodeMixShader", {0: t.outputs[1]}); nt.links.new(N("ShaderNodeBsdfTransparent").outputs[0], x.inputs[1]); nt.links.new(b.outputs[0], x.inputs[2]); nt.links.new(x.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def kilim_resmi(W=360, H=230):
    """Anadolu kilimi: kenar suyu, eli belinde benzeri basamaklı baklavalar, püskül."""
    y, x = np.mgrid[0:H, 0:W]; u, v = (x - W / 2 + .5), (y - H / 2 + .5); K, L, B, S, Y = (np.array(c) for c in ((.46, .045, .030), (.045, .070, .16), (.80, .70, .52), (.72, .38, .06), (.05, .17, .10))); im = np.tile(K, (H, W, 1)); kos = lambda q, n: np.floor(q / n) * n
    ic = (np.abs(u) < W / 2 - 46) & (np.abs(v) < H / 2 - 42)
    for c in (-90, 0, 90):                                             # göbekler
        d = kos(np.abs(u - c), 5) / 42 + kos(np.abs(v), 5) / 66
        for e, r in ((1., B), (.88, L), (.66, S), (.50, K), (.34, B), (.20, Y)): im[ic & (d < e)] = r
        for sx in (-1, 1):
            for sy in (-1, 1): q = kos(np.abs(u - c - sx * 34), 4) + kos(np.abs(v - sy * 54), 4); im[ic & (q < 14)] = S; im[ic & (q < 7)] = L
    for kal, r in ((42, B), (39, L), (30, L), (12, B), (9, K)): im[(np.abs(u) > W / 2 - kal - 4) | (np.abs(v) > H / 2 - kal)] = r
    ks = ((np.abs(u) > W / 2 - 40) & (np.abs(u) < W / 2 - 17)) | ((np.abs(v) > H / 2 - 36) & (np.abs(v) < H / 2 - 13)); z = np.abs(((np.where(np.abs(v) > H / 2 - 38, u, v)) % 24) - 12); w_ = np.where(np.abs(v) > H / 2 - 38, np.abs(np.abs(v) - (H / 2 - 24)), np.abs(np.abs(u) - (W / 2 - 28))); im[ks & (kos(z, 3) + kos(w_, 3) < 9)] = B; im[ks & (kos(z, 3) + kos(w_, 3) < 4)] = K
    a = np.ones((H, W)); uc = np.abs(u) > W / 2 - 9; a[uc] = (np.sin(y[uc] * 1.9) > -.1); im[uc] = B; n = np.random.default_rng(4).normal(1, .07, (H, W, 1)); im = im * n * (1 - .12 * ((y % 3) == 0))[..., None]; return np.dstack([np.clip(im, 0, 1), a])


def seksek_resmi(W=900, H=300):
    """Tebeşirle çizilmiş seksek: 1, 2, 3, 4-5, 6, 7-8. X sağa doğru ilerler; rakamlar kameraya düz bakar."""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    S = 3; im = Image.new("L", (W * S, H * S), 0); d = ImageDraw.Draw(im); r = np.random.default_rng(8); f = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), "yazi", "Caveat.ttf"), 92 * S); k = 104 * S; y0 = H * S // 2; x = 24 * S; n = 1
    def kare(x, y, m):
        P = [(x + r.normal(0, 3 * S), y + r.normal(0, 3 * S)), (x + k + r.normal(0, 3 * S), y + r.normal(0, 3 * S)), (x + k + r.normal(0, 3 * S), y + k + r.normal(0, 3 * S)), (x + r.normal(0, 3 * S), y + k + r.normal(0, 3 * S))]; [d.line([P[i], P[(i + 1) % 4]], fill=235, width=int(6.5 * S)) for i in range(4)]
        t = Image.new("L", (k, k), 0); ImageDraw.Draw(t).text((k // 2, k // 2), str(m), fill=240, font=f, anchor="mm"); t = t.rotate(90); im.paste(255, (int(x), int(y)), t)
    for cift in (0, 0, 0, 1, 0, 1):
        if cift: kare(x, y0 - k, n + 1); kare(x, y0, n); n += 2
        else: kare(x, y0 - k // 2, n); n += 1
        x += k + 5 * S
    d.arc([x - k // 2, y0 - k, x + k * 1.1, y0 + k], -90, 90, fill=235, width=int(6.5 * S)); a = np.asarray(im.filter(ImageFilter.GaussianBlur(S)).resize((W, H), Image.LANCZOS), np.float32) / 255; a *= .45 + .55 * (r.random((H, W)) > .28); return np.dstack([np.full((H, W, 3), (.86, .88, .90)), np.clip(a * 1.1, 0, .92)])


def hepsi():
    k = dict(cim=yalin("B çim", (.075, .150, .026), (.030, .075, .012), 6., .9, .05, .5, .03), toprak=yalin("B toprak", (.060, .036, .021), (.026, .015, .009), 9., .95, .05, .4, .04), yaprak=yalin("B yaprak", (.070, .165, .028), (.034, .095, .014), 9., .5, .3, .9, 0, 0, .34), yaprak2=yalin("B açık yaprak", (.20, .33, .055), (.12, .24, .03), 9., .5, .3, .7, 0, 0, .34), mor=yalin("B mor marul", (.14, .035, .060), (.06, .09, .025), 9., .5, .3, .6, 0, 0, .25), sari=yalin("B ayçiçeği", (.95, .52, .025), (.85, .38, .01), 6., .6, .2, .3, 0, 0, .3), cekirdek=yalin("B çekirdek", (.045, .022, .010), None, 30.),
             domates=yalin("B domates", (.74, .035, .012), (.60, .022, .008), 3., .22, .5, .25), yesil=yalin("B ham", (.36, .40, .06), (.55, .22, .03), 3., .25, .5, .4), limon=yalin("B limon", (.92, .70, .05), None, 3., .35, .4, .2), dal=yalin("B dal", (.16, .095, .050), (.09, .05, .028), 8.), tahta=doseme("B tahta", (.36, .205, .105), (.045, .026, .016), 2.4, .16, .55, .37, .42, .010), karo=doseme("B karo", (.40, .235, .165), (.20, .17, .145), .42, .42, .6, .5, .28, .012), yol=doseme("B yol", (.345, .285, .215), (.16, .13, .10), .62, .31, .75, .5, .30, .014), sandik=yalin("B sandık", (.46, .30, .155), (.33, .20, .10), 7., .7, .2, .5), duvar=yalin("B duvar", (.40, .315, .225), (.33, .25, .175), .8, .75, .2, .1), ampul=malzeme.isima("B ampul", (1., .66, .32), 45.), celik=yalin("B çelik", (.60, .60, .60), None, 4., .3, .5, .2, 0, 0, 0, 1.), bakir=yalin("B bakır", (.80, .40, .22), (.62, .28, .14), 8., .28, .5, .2, 0, 0, 0, 1.), porselen=yalin("B porselen", (.82, .81, .78), None, 2., .25, .5, .05), cay=yalin("B çay", (.55, .085, .012), None, 2., .1, .5, .1, 0, .10),
             ten=yalin("B ten", (.52, .315, .215), (.47, .27, .18), 6., .55, .3, .25), siyah=yalin("B siyah saç", (.018, .013, .010), None, 20., .45, .4, .4), kahve=yalin("B kahve saç", (.105, .052, .024), None, 20., .5, .4, .4), kir=yalin("B kır saç", (.52, .51, .49), None, 20., .6, .3, .2), hasir=yalin("B hasır", (.70, .52, .27), (.55, .38, .18), 24., .8, .1, .2), kaucuk=yalin("B top", (.90, .24, .03), None, 2., .4, .4, .0))
    for ad, c in dict(k_beyaz=(.80, .78, .73), k_kirmizi=(.62, .035, .030), k_sari=(.86, .50, .045), k_mavi=(.045, .15, .42), k_firuze=(.020, .33, .36), k_kot=(.055, .085, .17), k_yesil=(.09, .20, .075), k_gri=(.23, .23, .24), k_pembe=(.78, .24, .30), k_mor=(.21, .07, .26), k_kahve=(.20, .115, .065)).items(): k[ad] = yalin("B " + ad, c, tuple(.8 * x for x in c), 5., .85, .1, .12)
    k["ampul"].cycles.emission_sampling = "NONE"; k["kilim"] = resimli("B kilim", kilim_resmi()); k["seksek"] = resimli("B seksek", seksek_resmi()); return k


# ---------------------------------------------------------------- yardımcılar
def bagla(o, ad, MT, kol, am=None, aci=38.):
    """Orgu'yu nesneye çevirir; am verilirse halkaya büker (düz x -> yay, y -> -eksen, z -> içe)."""
    V = np.concatenate(o.V); n = o.nesne(ad, MT, kol, aci); me = n.data; a = me.attributes.new("duz", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", V.astype(np.float32).ravel()); pk = np.concatenate(o.PK); a = me.attributes.new("uv2", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.concatenate([pk, np.zeros((len(pk), 1))], 1).astype(np.float32).ravel())
    if am is not None: a = am + V[:, 0] / RT; r = RT - V[:, 2]; me.vertices.foreach_set("co", np.stack([-V[:, 1], r * np.cos(a), r * np.sin(a)], 1).astype(np.float32).ravel()); me.update()
    return n


def duz_kare(o, x0, x1, y0, y1, z, mat, nx=1, uv=None):
    x, y = np.meshgrid(np.linspace(x0, x1, nx + 1), (y0, y1), indexing="ij"); V = np.stack([x.ravel(), y.ravel(), np.full(x.size, z)], 1); pk = np.stack([(x.ravel() - x0) / (x1 - x0), (y.ravel() - y0) / (y1 - y0)], 1); o.ekle(V, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(nx)], mat, .5, pk)


def yapraklar(o, C, n, boy, en, mat, egim=(.2, 1.2), r=None):
    """C merkezlerinin çevresine saçılmış, uçları sarkık yaprak dörtgenleri."""
    r = o.r if r is None else r; m = len(C); az = r.random(m) * 2 * math.pi; e = r.uniform(*egim, m); L = boy * r.uniform(.6, 1.3, m); G = en * r.uniform(.7, 1.25, m); y = np.stack([np.cos(az) * np.cos(e), np.sin(az) * np.cos(e), np.sin(e)], 1); s = np.stack([-np.sin(az), np.cos(az), np.zeros(m)], 1); u = np.cross(y, s); ro = r.normal(0, .5, m); s = s * np.cos(ro)[:, None] + u * np.sin(ro)[:, None]; A = C; B = C + y * (L * .5)[:, None]; D = C + y * L[:, None] - np.array([0, 0, 1.]) * (L * .28)[:, None]
    V = np.stack([A, B - s * (G / 2)[:, None], D, B + s * (G / 2)[:, None]], 1).reshape(-1, 3); K = r.random(m); mi = o.mat(mat); o.PK.append(np.zeros((len(V), 2))); o.V.append(V); o.F += [(4 * i + o.n, 4 * i + 1 + o.n, 4 * i + 2 + o.n, 4 * i + 3 + o.n) for i in range(m)]; o.M += [mi] * m; o.K += K.tolist(); o.WH += [(0., 0., .5)] * m; o.n += len(V)


def kume3(r, c, q, n, kabuk=.55):
    """Yumrulu bir hacmin içine (daha çok kabuğuna) saçılmış noktalar."""
    d = birim(r.normal(0, 1, (n, 3))); k = r.uniform(kabuk, 1, n) * (1 + .22 * np.sin(d[:, 0] * 5 + c[0] * 7) * np.sin(d[:, 1] * 4 + c[1] * 5)); return np.asarray(c, float) + d * k[:, None] * np.asarray(q, float)


def domates(o, x, y, h=1.5):
    r = o.r; o.boru([(x, y, 0), (x, y, h + .15)], .014, "dal", 5); n = 150; z = r.uniform(.12, 1, n) ** .8 * h; w = .30 * (1 - .45 * z / h); a = r.random(n) * 6.28; q = r.uniform(.2, 1, n); yapraklar(o, np.stack([x + np.cos(a) * w * q, y + np.sin(a) * w * q, z + .06], 1), n, .20, .11, "yaprak", (-.1, .8))
    for _ in range(r.integers(7, 13)): z = r.uniform(.25, .9) * h; a = r.random() * 6.28; w = .33 * (1 - .4 * z / h); o.kure((x + math.cos(a) * w, y + math.sin(a) * w, z), r.uniform(.040, .062), "domates" if r.random() < .8 else "yesil", 9, 6, (1, 1, .85))


def marul(o, x, y, q, mat):
    r = o.r
    for k, (n, L, e) in enumerate(((8, .17, .25), (7, .14, .7), (5, .10, 1.15))): a = np.arange(n) * 2 * math.pi / n + r.random() * 6; C = np.stack([x + np.cos(a) * .02, y + np.sin(a) * .02, np.full(n, .10 + .03 * k)], 1); yapraklar(o, C, n, L * q, .13 * q, mat, (e - .12, e + .12))


def yatak(o, x0, x1, y0, y1, h=.24):
    """Ahşap kenarlı ekim yatağı."""
    for a, b, c, d in ((x0, x1, y0, y0 + .06), (x0, x1, y1 - .06, y1), (x0, x0 + .06, y0, y1), (x1 - .06, x1, y0, y1)): o.kutu(((a + b) / 2, (c + d) / 2, h / 2), (b - a, d - c, h), "sandik", None, .01)
    n = 12; m = 4; x, y = np.meshgrid(np.linspace(x0 + .06, x1 - .06, n + 1), np.linspace(y0 + .06, y1 - .06, m + 1), indexing="ij"); V = np.stack([x.ravel(), y.ravel(), h - .05 + o.r.uniform(-.018, .018, x.size)], 1); o.ekle(V, [(i * (m + 1) + j, (i + 1) * (m + 1) + j, (i + 1) * (m + 1) + j + 1, i * (m + 1) + j + 1) for i in range(n) for j in range(m)], "toprak", .5)


def agac(o, x, y, h=2.7, q=1.15, meyve=0, mat="yaprak", n=2600):
    r = o.r; o.boru([(x, y, 0), (x + .06, y - .04, h * .35), (x + .02, y + .03, h * .62)], [.085, .065, .045], "dal", 7)
    for k in range(5): a = k * 1.26 + r.random(); o.boru([(x + .02, y + .03, h * .52), (x + math.cos(a) * q * .55, y + math.sin(a) * q * .55, h * .82)], [.035, .015], "dal", 5)
    P = np.concatenate([kume3(r, (x + r.normal(0, q * .42), y + r.normal(0, q * .42), h * .84 + r.normal(0, .22)), (q * .62, q * .62, q * .48), n // 6) for _ in range(6)]); yapraklar(o, P, len(P), .15, .075, mat, (-.6, .6))
    for _ in range(meyve): d = birim(r.normal(0, 1, 3) + (0, 0, .5)); o.kure(np.array([x, y, h * .84]) + d * (q * .92, q * .92, q * .72), .048, "limon", 8, 6, (1, 1, 1.2))


def aycicegi(o, x, y, h, e=(.35, -.3)):
    r = o.r; o.boru([(x, y, 0), (x + .02, y, h * .6), (x + e[0] * .1, y + e[1] * .1, h)], .016, "yaprak", 5); n = birim(np.array([-e[0], -e[1], .8])); a1 = birim(np.cross(n, (0, 1, 0))); a2 = np.cross(n, a1); c = np.array([x + e[0] * .1, y + e[1] * .1, h]); o.donel([(-.02, .001), (-.02, .11), (.012, .09), (.022, .001)], "cekirdek", 14, c, n); m = 18; V, F = [], []
    for k in range(m): a = k * 6.283 / m; b = a + .17; d = a - .17; p = lambda q, w, z: c + (a1 * math.cos(q) + a2 * math.sin(q)) * w + n * z; V += [p(a, .09, 0), p(d, .17, .012), p(a, .27, -.012), p(b, .17, .012)]; F.append((4 * k, 4 * k + 1, 4 * k + 2, 4 * k + 3))
    o.ekle(np.array(V), F, "sari"); C = np.array([[x, y, h * u] for u in (.3, .45, .6, .75) for _ in (0, 1)]); yapraklar(o, C, len(C), .30, .18, "yaprak", (.0, .5))


# ---------------------------------------------------------------- insanlar
def _govde(o, P, rx, ry, mat, n=14):
    P = np.asarray(P, float); T = birim(np.gradient(P, axis=0)); sol = np.array([0, 1., 0]); V = []; ph = np.arange(n) * 2 * math.pi / n
    for p, t, a, b in zip(P, T, rx, ry): f = birim(np.cross(sol, t)); V.append(p + a * np.cos(ph)[:, None] * f + b * np.sin(ph)[:, None] * sol)
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(P) - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple((len(P) - 1) * n + i for i in range(n))]; o.ekle(np.concatenate(V), F, mat, .5)


def insan(poz, boy, ust, alt, sac, cocuk=False, elbise=False, ek=(), tohum=1):
    """Yerel çerçevede (+X öne, +Z yukarı) sade ama orantılı bir insan."""
    o = Orgu(tohum); k = boy / 1.72; A = lambda *p: np.array(p, float); B = 1.22 if cocuk else 1.; eg = 0.
    if poz in ("ayakta", "yuruyor", "zipliyor", "ucak"):
        pel = A(0, 0, .93); fr = dict(ayakta=((.02, .03), (.0, .0)), yuruyor=((.20, .33), (-.06, -.36)), zipliyor=((.06, .02), (.16, -.24)), ucak=((.20, .30), (-.08, -.38)))[poz]; kz = dict(zipliyor=((.50, .06), (.58, .44))).get(poz, ((.50, .06), (.49, .10))); bac = [(A(0, s * .09, .90), A(f[0], s * .105, z[0]), A(f[1], s * .11, z[1])) for s, f, z in zip((1, -1), fr, kz)]; eg = dict(yuruyor=.05, ucak=.16).get(poz, 0.)
        kol = {"ayakta": [(A(-.02, s * .27, 1.16), A(.10, s * .24, .95)) for s in (1, -1)], "yuruyor": [(A(-.12, .26, 1.16), A(-.10, .25, .92)), (A(.08, -.26, 1.17), A(.24, -.22, 1.0))], "zipliyor": [(A(.04, s * .40, 1.30), A(.10, s * .58, 1.44)) for s in (1, -1)], "ucak": [(A(.0, s * .46, 1.42), A(.0, s * .70, 1.44)) for s in (1, -1)]}[poz]; ust0 = 0.
    elif poz == "oturan": pel = A(0, 0, .17); bac = [(A(.02, s * .10, .17), A(.33, s * .30, .20), A(.34, -s * .06, .08)) for s in (1, -1)]; kol = [(A(.10, s * .27, .44), A(.30, s * .15, .36)) for s in (1, -1)]; ust0 = -.76; eg = .10
    elif poz == "comelen": pel = A(-.10, 0, .36); bac = [(A(-.06, s * .11, .36), A(.30, s * .16, .50), A(.05, s * .14, .06)) for s in (1, -1)]; kol = [(A(.34, s * .24, .60), A(.56, s * .12, .48)) for s in (1, -1)]; ust0 = -.57; eg = .60
    don = lambda p: pel + A((p[0]) * math.cos(eg) + (p[2] - .93) * math.sin(eg), p[1], (p[2] - .93) * math.cos(eg) - p[0] * math.sin(eg)); ayak = "k_kahve"
    if not elbise:
        for a, b, c in bac: o.boru([a, (a + b) / 2, b, (b + c) / 2, c], [.088, .076, .058, .054, .040], alt, 9, True, .5)
    else:
        for a, b, c in bac: o.boru([b, (b + c) / 2, c], [.050, .046, .034], "ten", 8, True, .5)
        if poz in ("oturan", "comelen"): o.kure(pel + A(.16, 0, .02), .36, alt, 18, 10, (1, 1.05, .42), .5)
        else: _govde(o, [don(A(0, 0, z)) for z in (1.08, .95, .75, .52)], (.105, .14, .20, .26), (.135, .175, .23, .29), alt)
    for a, b, c in bac: d = c - b; o.kutu(c + A(.05, 0, -.02), (.25, .095, .08), ayak, None, .03)
    _govde(o, [don(A(x, 0, z)) for x, z in ((0, .90), (0, 1.02), (.0, 1.14), (.012, 1.30), (.0, 1.42), (-.01, 1.50))], (.115, .110, .105, .122, .095, .045), (.155, .145, .138, .178, .165, .055), ust)
    for s, (e, h) in zip((1, -1), kol):
        w = don(A(0, s * .185, 1.415)); e, h = (don(e), don(h)) if poz in ("ayakta", "yuruyor", "zipliyor", "ucak") else (e, h); o.boru([w, (w + e) / 2, e], [.058, .052, .043], ust, 8, True, .5); o.boru([e, (e + h) / 2, h], [.040, .036, .028], "ten", 8, True, .5); o.kure(h, .042, "ten", 8, 6, (1, 1, 1), .5)
    b0 = don(A(.02, 0, 1.63)); o.boru([don(A(-.005, 0, 1.46)), don(A(.005, 0, 1.56))], .048, "ten", 8, True, .5); o.kure(b0, .104 * B, "ten", 16, 12, (1.0, .84, 1.14), .5)
    if "yazma" in ek: o.kure(b0 + A(-.022, 0, .014), .125 * B, "k_beyaz", 16, 12, (1.02, .92, 1.12), .5); _govde(o, [don(A(-.03, 0, z)) for z in (1.60, 1.50, 1.38)], (.09, .12, .15), (.09, .16, .21), "k_beyaz")
    elif "sapka" in ek: o.donel([(.05, .27), (.062, .27), (.075, .13), (.16, .11), (.17, .001)], "hasir", 22, b0 + A(0, 0, .0), (.12, 0, 1.)); o.kure(b0 + A(-.02, 0, .0), .108 * B, sac, 14, 10, (1, .9, 1.08), .5)
    else: o.kure(b0 + A(-.022, 0, .026), .112 * B, sac, 16, 12, (1.0, .92, 1.08), .5)
    if "orgu" in ek:
        for s in (1, -1): o.boru([b0 + A(-.06, s * .08, -.02), b0 + A(-.13, s * .13, -.10), b0 + A(-.15, s * .13, -.26)], [.028, .024, .012], sac, 7, True, .5); o.kure(b0 + A(-.13, s * .13, -.10), .024, "k_kirmizi", 7, 5)
    if "sac_uzun" in ek: _govde(o, [don(A(-.055, 0, z)) for z in (1.66, 1.52, 1.34)], (.085, .065, .035), (.095, .115, .09), sac)
    if "sepet" in ek:
        c = A(.36, 0, 1.02 if poz != "comelen" else .20); o.donel([(-.10, .001), (-.10, .15), (.06, .21), (.06, .19), (-.06, .13), (-.06, .001)], "hasir", 18, c, (0, 0, 1)); [o.kure(c + A(q * .11 * math.cos(w), q * .11 * math.sin(w), .02 + .03 * (q < .6)), .05, "domates", 9, 6) for q, w in [(1, i * .9) for i in range(7)] + [(.45, i * 2.1) for i in range(3)]]
    if "cay" in ek: h = kol[1][1]; o.kure(h + A(.03, 0, .05), .032, "cay", 9, 7, (1, 1, 1.4))
    for i in range(len(o.V)): o.V[i] = o.V[i] * (k * (1.0 if not cocuk else 1.02), k * (1.0 if not cocuk else 1.06), k)
    return o


def kisiler():
    return [("bahcivan", insan("comelen", 1.74, "k_mavi", "k_kot", "siyah", ek=("sapka", "sepet"), tohum=3)), ("sepetli", insan("yuruyor", 1.66, "k_sari", "k_kot", "kahve", ek=("sac_uzun", "sepet"), tohum=4)),
            ("anne", insan("oturan", 1.66, "k_firuze", "k_mor", "kahve", elbise=True, ek=("sac_uzun", "cay"), tohum=5)), ("dede", insan("oturan", 1.72, "k_gri", "k_kahve", "kir", ek=("cay",), tohum=6)), ("nine", insan("oturan", 1.58, "k_yesil", "k_kirmizi", "kir", elbise=True, ek=("yazma",), tohum=7)),
            ("kiz", insan("zipliyor", 1.22, "k_sari", "k_kirmizi", "siyah", True, True, ("orgu",), 8)), ("oglan", insan("ayakta", 1.16, "k_mavi", "k_gri", "kahve", True, tohum=9)), ("ucak", insan("ucak", 1.05, "k_kirmizi", "k_kot", "siyah", True, tohum=10)), ("baba", insan("ayakta", 1.80, "k_beyaz", "k_kot", "siyah", tohum=11))]


# ---------------------------------------------------------------- blok
def kabuk(o):
    """Zemin, duvarlar."""
    X = YARIM
    n = 40
    for s in (-1, 1):
        x = np.linspace(-X, X, n + 1); V = np.stack([np.repeat(x, 2), np.full(2 * n + 2, s * EN), np.tile((0., TAV), n + 1)], 1); F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]; o.ekle(V, F if s > 0 else [f[::-1] for f in F], "duvar", .5); x = s * X; o.ekle([(x, -EN, 0), (x, EN, 0), (x, EN, TAV), (x, -EN, TAV)], [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)], "duvar", .5)
    duz_kare(o, -X, X, -EN, EN, -.012, "toprak", n); duz_kare(o, -X, X, .02, 1.22, .0, "yol", n)                   # yürüyüş yolu bloğun ortasından geçer


def ot(o, x0, x1, y0, y1, n):
    r = o.r; duz_kare(o, x0, x1, y0, y1, .004, "cim", max(2, int((x1 - x0) / .6))); C = np.stack([r.uniform(x0, x1, n), r.uniform(y0, y1, n), np.zeros(n)], 1); yapraklar(o, C, n, .10, .030, "yaprak2", (.7, 1.4))


def sarmasik(o, x0, x1, yan, n, tohum=0.):
    """Duvarı saran yeşillik: yoğunluk yumuşak bir dalgayla değişir, aralarından duvar görünür."""
    r = o.r; m = n * 3; x = r.uniform(x0, x1, m); z = r.uniform(.15, TAV - .3, m); q = np.sin(x * .9 + tohum) + .8 * np.sin(x * 2.3 + z * 1.1 + 2 * tohum) + .5 * np.sin(z * 2.9 - x * 1.7) + .5 * (1.8 - z); k = np.flatnonzero(q > r.uniform(-.6, 1.3, m))[:n]; C = np.stack([x[k], np.full(len(k), yan * (EN - .02)) - yan * r.uniform(0, .16, len(k)), z[k]], 1); yapraklar(o, C, len(C), .17, .13, "yaprak", (-.9, .3))


def ampuller(o, P0, P1, n, sark=.5):
    """İki nokta arasında sarkan ampul dizisi."""
    u = np.linspace(0, 1, n * 3 + 1)[:, None]; P = np.asarray(P0, float) * (1 - u) + np.asarray(P1, float) * u; P[:, 2] -= (4 * u * (1 - u))[:, 0] * sark; o.boru(P, .010, "siyah", 4); [o.kure(p + (0, 0, -.05), .042, "ampul", 8, 6) for p in P[1::3]]


def ana_blok(o):
    """Kamera sırayla bahçeyi, sofrayı ve çocukları görür."""
    r = o.r
    sarmasik(o, 4.6, 12.6, 1, 2600, .4); sarmasik(o, -3.4, 4.6, 1, 1500, 2.2); sarmasik(o, -12.6, -3.4, 1, 3000, 4.); sarmasik(o, -12.6, 12.6, -1, 5200, 1.)
    for x0, x1 in ((-2.6, 1.2), (.9, 4.4)): ampuller(o, (x0, -EN + .05, 4.3), (x1, EN - .05, 4.3), 11, .7)
    ampuller(o, (4.4, -EN + .05, 4.3), (-2.6, EN - .05, 4.3), 13, .8); ampuller(o, (-11.5, -EN + .05, 4.4), (-5., EN - .05, 4.4), 13, .8)
    # 1) domates bahçesi (x 5.6 .. 12)
    duz_kare(o, 4.9, 12.6, -EN, 0., .003, "karo", 14); duz_kare(o, 4.9, 12.6, 1.22, EN, .003, "karo", 14)
    for y in (-1.05, -2.35, -3.65):
        yatak(o, 5.5, 12.3, y - .42, y + .42)
        for x in np.arange(5.85, 12.2, .52): domates(o, x + r.normal(0, .03), y + r.normal(0, .03), r.uniform(1.15, 1.6)) if y != -2.35 else [marul(o, x + dx, y + dy, r.uniform(.9, 1.25), "yaprak2" if (int(x * 2) % 3) else "mor") for dx in (0, .26) for dy in (-.24, .0, .24)]
    yatak(o, 5.5, 12.3, 2.25, 3.05); [domates(o, x, 2.65, r.uniform(1.2, 1.6)) for x in np.arange(5.85, 12.2, .55)]; [aycicegi(o, x, 4.15 + r.normal(0, .08), r.uniform(1.6, 2.1)) for x in np.arange(5.6, 12.4, .62)]
    for x, y in ((7.9, 1.62), (8.5, 1.66), (10.4, 1.6)):               # kasalar dolusu domates
        o.kutu((x, y, .03), (.52, .36, .03), "sandik", None, .005); [o.kutu((x + a * .25, y, .12), (.02, .36, .18), "sandik", None, .004) for a in (-1, 1)]; [o.kutu((x, y + a * .175, .12), (.52, .02, .18), "sandik", None, .004) for a in (-1, 1)]; [o.kure((x + a * .088 - .20, y + b * .088 - .13, .15 + r.uniform(0, .05)), .047, "domates", 9, 6) for a in range(5) for b in range(4)]
    # 2) çay sofrası (x -2.8 .. 4.5)
    duz_kare(o, -3.4, 4.9, -EN, 0., .006, "tahta", 14); duz_kare(o, -3.4, 4.9, 1.22, EN, .006, "tahta", 14); V = [(-.95, -3.55, .02), (2.65, -3.55, .02), (2.65, -1.25, .02), (-.95, -1.25, .02)]; o.ekle(V, [(0, 1, 2, 3)], "kilim", .5, np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)); c = np.array([.85, -2.35, 0.])
    o.donel([(.26, .001), (.26, .46), (.285, .48), (.285, .45), (.27, .001)], "bakir", 40, c, (0, 0, 1)); o.boru([c + (0, 0, .02), c + (0, 0, .26)], [.22, .10], "sandik", 10)
    for k in range(6): a = k * 1.047 + .3; q = c + (.31 * math.cos(a), .31 * math.sin(a), .275); o.donel([(0, .062), (.012, .066), (.006, .001)], "porselen", 16, q, (0, 0, 1)); o.donel([(.012, .018), (.045, .024), (.070, .018), (.100, .027), (.092, .001)], "cay", 12, q, (0, 0, 1))
    q = c + (.02, .03, .27); o.donel([(0, .10), (.03, .115), (.11, .095), (.13, .06), (.14, .085), (.20, .070), (.235, .03), (.25, .012), (.26, .001)], "celik", 22, q, (0, 0, 1)); o.boru([q + (.09, 0, .06), q + (.17, 0, .13)], [.018, .010], "celik", 7); o.donel([(0, .10), (.025, .115), (.01, .001)], "porselen", 20, c + (-.16, .15, .275), (0, 0, 1)); [o.kure(c + (-.16 + .045 * math.cos(i * 1.6), .15 + .045 * math.sin(i * 1.6), .305), .030, "hasir", 8, 5) for i in range(4)]
    for x, y, m in ((1.95, -1.55, "k_sari"), (-.55, -2.55, "k_kirmizi"), (1.05, -3.25, "k_firuze"), (-.25, -1.45, "k_mor"), (2.35, -2.9, "k_kirmizi")): o.kure((x, y, .075), .31, m, 16, 8, (1, 1, .30))
    o.kure((2.25, -3.95, .11), .17, "k_gri", 14, 9, (1.35, 1, .62)); o.kure((2.42, -3.82, .17), .075, "k_gri", 10, 8); [o.kure((2.42 + .02, -3.82 + s * .045, .24), .022, "k_gri", 6, 5, (1, .7, 1.5)) for s in (-1, 1)]; o.boru([(2.03, -3.98, .06), (1.95, -3.80, .05), (2.10, -3.68, .05)], [.03, .026, .016], "k_gri", 7)      # kedi
    agac(o, -2.55, -3.6, 2.8, 1.15, 34); agac(o, 4.0, -3.95, 2.5, .95, 26); agac(o, 3.6, 3.6, 2.7, 1.05, 30)
    for x, m in ((-2.4, "k_beyaz"), (-1.45, "k_mavi"), (-.75, "k_beyaz"), (.35, "k_sari"), (.95, "k_kirmizi"), (1.6, "k_beyaz")):          # çamaşır ipi
        w = .85 if m == "k_beyaz" else .48; h = 1.15 if m == "k_beyaz" else .62; n = 9; u = np.linspace(0, 1, n); a = np.stack([x + u * w, 3.55 + .035 * np.sin(u * 9 + x), np.full(n, 1.86)], 1); b = a.copy(); b[:, 2] -= h; b[:, 1] += .07 * np.sin(u * 7 + x * 2) + .05; o.ekle(np.concatenate([a, b]), [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], m, .6)
    o.boru([(-2.6, 3.55, 1.90), (-.4, 3.55, 1.85), (2.5, 3.55, 1.90)], .008, "k_beyaz", 5); [o.boru([(x, 3.55, 0), (x, 3.55, 1.95)], .03, "sandik", 7) for x in (-2.65, 2.55)]
    for x in (-3.1, -2.7, 3.2, 3.6, 4.4): o.donel([(0, .13), (.24, .17), (.24, .15), (.2, .001)], "karo", 16, (x, 1.55, 0), (0, 0, 1)); yapraklar(o, kume3(r, (x, 1.55, .42), (.22, .22, .20), 130, .3), 130, .13, .06, "yaprak2" if r.random() < .5 else "yaprak", (0, 1.2))
    # 3) çocuklar (x -12.6 .. -3.4)
    ot(o, -12.6, -3.4, -EN, 0., 9000); ot(o, -12.6, -3.4, 1.22, EN, 7000); V = [(-10.28, -.02, .012), (-5.98, -.02, .012), (-5.98, 1.41, .012), (-10.28, 1.41, .012)]; o.ekle(V, [(0, 1, 2, 3)], "seksek", .5, np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float))
    x, y = -8.9, 3.3                                                   # salıncak
    for s in (-1, 1): o.boru([(x + s * 1.2, y - .75, 0), (x + s * 1.1, y, 2.25)], .04, "k_firuze", 8); o.boru([(x + s * 1.2, y + .75, 0), (x + s * 1.1, y, 2.25)], .04, "k_firuze", 8)
    o.boru([(x - 1.15, y, 2.25), (x + 1.15, y, 2.25)], .045, "k_firuze", 8)
    for k, d in ((-.5, .32), (.5, -.12)): [o.boru([(x + k + s * .2, y, 2.22), (x + k + s * .2, y + d, .50)], .008, "k_beyaz", 5) for s in (-1, 1)]; o.kutu((x + k, y + d, .48), (.46, .20, .035), "k_kirmizi", None, .01)
    o.kure((-4.6, -1.1, .13), .13, "kaucuk", 18, 12); o.kutu((-5.0, 3.9, .24), (1.7, .42, .05), "sandik", None, .01); [o.kutu((-5.0 + s * .7, 3.9, .11), (.08, .38, .22), "celik", None, .01) for s in (-1, 1)]
    agac(o, -11.6, -3.6, 2.9, 1.2, 0, "yaprak", 3000); agac(o, -11.7, 3.7, 2.8, 1.1, 0, "yaprak2", 2600); agac(o, -4.2, -3.9, 2.6, 1.0, 26)
    for k in range(70): a = r.uniform(-12, -3.8); b = r.choice([r.uniform(-4.4, -3.2), r.uniform(-1., -.1)]); o.kure((a, b, .07), .022, ("k_beyaz", "sari", "k_pembe")[k % 3], 6, 4)


def yan_blok(o, uc):
    """Yalnız ucu görünen komşu blok: meyvelik."""
    r = o.r; ot(o, -12.6, 12.6, -EN, 0., 9000); ot(o, -12.6, 12.6, 1.22, EN, 7000)
    for x in np.arange(-11.4, 12, 2.6): agac(o, x + r.normal(0, .2), -2.2 + r.normal(0, .5), r.uniform(2.4, 3.), r.uniform(.95, 1.3), 24 if r.random() < .6 else 0, "yaprak" if r.random() < .6 else "yaprak2"); agac(o, x + 1.2, 3.1 + r.normal(0, .3), r.uniform(2.3, 2.8), r.uniform(.8, 1.05), 0)


def kur(kol0, don, acilar, ana):
    """acilar: içi yeniden kurulacak blokların orta açıları; ana: ana bloğun açısı. Döner: hareketli kişilerin nesneleri."""
    MT = hepsi(); L = []
    for k, am in enumerate(acilar):
        kol = bpy.data.collections.new(f"Bahçe {k}"); kol0.children.link(kol); o = Orgu(40 + k); kabuk(o); ana_blok(o) if am == ana else yan_blok(o, 0); n = bagla(o, f"Bahçe {k}", MT, kol, am); n.parent = don; n.pass_index = 1
        if am == ana:
            for i, (ad, q) in enumerate(kisiler()): p = bagla(q, "Kişi " + ad, MT, kol); p.pass_index = 3 + i; L.append(p)
        t = np.array([0, -math.sin(am), math.cos(am)]); s = np.array([-1., 0, 0]); u = np.array([0, -math.cos(am), -math.sin(am)])
        def isik(ad, tip, guc, renk, d, yer=(0, 0, 0), **oz):          # d: düz çerçevede ışığın gidiş yönü
            l = bpy.data.lights.new(ad, tip); l.energy = guc; l.color = renk; [setattr(l, a, b) for a, b in oz.items()]; w = bpy.data.objects.new(ad, l); kol0.objects.link(w); w.parent = don; z = -birim(t * d[0] + s * d[1] + u * d[2]); x = birim(np.cross(t if abs(z @ t) < .9 else s, z)); y = np.cross(z, x); p = t * yer[0] + s * yer[1] - u * (RT - yer[2]); w.matrix_local = Matrix([[float(v) for v in (x[i], y[i], z[i], p[i])] for i in range(3)] + [[0, 0, 0, 1]]); w.light_linking.receiver_collection = kol; w.light_linking.blocker_collection = kol; return w
        isik(f"Akşam güneşi {k}", "SUN", 15., (1., .74, .47), (.50, .62, -.50), angle=math.radians(2.2)); isik(f"Dolgu {k}", "AREA", 430., (.62, .82, 1.), (0, 0, -1), (0, 0, TAV - .1), shape="RECTANGLE", size=8., size_y=24.)
    return L
