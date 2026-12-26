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
def yalin(ad, renk, renk2=None, olcek=3., puruz=.7, ozgul=.25, oyna=.5, kabarti=0., isi=0., gecir=0., metal=0., damar=0.):
    """Gölgeyi gerçekten alan sade yüzey; doku düz zemin koordinatından okunur. gecir: yaprağın arkadan aydınlanma payı. damar: yaprak damarlarının gücü (uv2: x sapta 0, uçta 1; y orta damardan kenara -1..1)."""
    m, nt, N = malzeme.yeni(ad); P = N("ShaderNodeAttribute", attribute_name="duz").outputs["Vector"]; var = N("ShaderNodeAttribute", attribute_name="var").outputs["Fac"]; n = N("ShaderNodeTexNoise", {"Vector": P, "Scale": olcek, "Detail": 4., "Roughness": .62}).outputs["Fac"]; k = N("ShaderNodeMapRange", {"Value": n, "From Min": .34, "From Max": .66}).outputs[0]; c = N.karis(k, tuple(renk), tuple(renk2 or [x * .6 for x in renk])); t = N.mat("ADD", 1 - oyna / 2, N.mat("MULTIPLY", var, oyna)); c = N.karis(1., c, N("ShaderNodeCombineColor", {0: t, 1: t, 2: t}).outputs[0], "MULTIPLY")
    if damar:
        q = N("ShaderNodeSeparateXYZ", {"Vector": N("ShaderNodeAttribute", attribute_name="uv2").outputs["Vector"]}); k_ = N.mat("ABSOLUTE", q.outputs[1], 0.); MR = lambda v, a, b: N("ShaderNodeMapRange", {"Value": v, "From Min": a, "From Max": b, "To Min": 1., "To Max": 0.}).outputs[0]
        yan = MR(N.mat("PINGPONG", N.mat("SUBTRACT", N.mat("MULTIPLY", q.outputs[0], 7.), N.mat("MULTIPLY", k_, 1.7)), .5), .03, .13); v = N.mat("MULTIPLY", N.mat("MAXIMUM", MR(k_, .03, .12), N.mat("MULTIPLY", yan, .55)), N.mat("LESS_THAN", k_, 1.5)); c = N.karis(N.mat("MULTIPLY", v, damar), c, N.karis(1., c, (2.1, 1.75, 2.0), "MULTIPLY"))
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": puruz, "Specular IOR Level": ozgul, "Metallic": metal})
    if damar: nt.links.new(N("ShaderNodeBump", {"Height": N.mat("SUBTRACT", 1., v), "Distance": .0012, "Strength": .7}).outputs[0], b.inputs["Normal"])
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
    k = dict(cim=yalin("B çim", (.075, .150, .026), (.030, .075, .012), 6., .9, .05, .5, .03), toprak=yalin("B toprak", (.060, .036, .021), (.026, .015, .009), 9., .95, .05, .4, .04), yaprak=yalin("B yaprak", (.070, .165, .028), (.034, .095, .014), 9., .5, .3, .9, 0, 0, .34, 0, .5), yaprak2=yalin("B açık yaprak", (.20, .33, .055), (.12, .24, .03), 9., .5, .3, .7, 0, 0, .34, 0, .35), mor=yalin("B mor marul", (.14, .035, .060), (.06, .09, .025), 9., .5, .3, .6, 0, 0, .25), sari=yalin("B ayçiçeği", (.95, .52, .025), (.85, .38, .01), 6., .6, .2, .3, 0, 0, .3), cekirdek=yalin("B çekirdek", (.045, .022, .010), None, 30.),
             domates=yalin("B domates", (.74, .035, .012), (.60, .022, .008), 3., .22, .5, .25), yesil=yalin("B ham", (.36, .40, .06), (.55, .22, .03), 3., .25, .5, .4), limon=yalin("B limon", (.92, .70, .05), None, 3., .35, .4, .2), dal=yalin("B dal", (.16, .095, .050), (.09, .05, .028), 8.), tahta=doseme("B tahta", (.36, .205, .105), (.045, .026, .016), 2.4, .16, .55, .37, .42, .010), karo=doseme("B karo", (.40, .235, .165), (.20, .17, .145), .42, .42, .6, .5, .28, .012), yol=doseme("B yol", (.345, .285, .215), (.16, .13, .10), .62, .31, .75, .5, .30, .014), sandik=yalin("B sandık", (.46, .30, .155), (.33, .20, .10), 7., .7, .2, .5), duvar=yalin("B duvar", (.40, .315, .225), (.33, .25, .175), .8, .75, .2, .1), ampul=malzeme.isima("B ampul", (1., .66, .32), 45.), celik=yalin("B çelik", (.60, .60, .60), None, 4., .3, .5, .2, 0, 0, 0, 1.), bakir=yalin("B bakır", (.80, .40, .22), (.62, .28, .14), 8., .28, .5, .2, 0, 0, 0, 1.), porselen=yalin("B porselen", (.82, .81, .78), None, 2., .25, .5, .05), cay=yalin("B çay", (.55, .085, .012), None, 2., .1, .5, .1, 0, .10),
             ten=yalin("B ten", (.52, .315, .215), (.47, .27, .18), 6., .55, .3, .25), siyah=yalin("B siyah saç", (.018, .013, .010), None, 20., .45, .4, .4), kahve=yalin("B kahve saç", (.105, .052, .024), None, 20., .5, .4, .4), kir=yalin("B kır saç", (.52, .51, .49), None, 20., .6, .3, .2), hasir=yalin("B hasır", (.70, .52, .27), (.55, .38, .18), 24., .8, .1, .2), kaucuk=yalin("B top", (.90, .24, .03), None, 2., .4, .4, .0))
    for ad, c in dict(k_beyaz=(.80, .78, .73), k_kirmizi=(.62, .035, .030), k_sari=(.86, .50, .045), k_mavi=(.045, .15, .42), k_firuze=(.020, .33, .36), k_kot=(.055, .085, .17), k_yesil=(.09, .20, .075), k_gri=(.23, .23, .24), k_pembe=(.78, .24, .30), k_mor=(.21, .07, .26), k_kahve=(.20, .115, .065)).items(): k[ad] = yalin("B " + ad, c, tuple(.8 * x for x in c), 5., .85, .1, .12)
    k["begonvil"] = yalin("B begonvil", (.78, .070, .30), (.60, .030, .22), 9., .6, .2, .7, 0, 0, .34); k["pencere"] = yalin("B pencere", (.95, .60, .27), (.80, .42, .15), 1.6, .25, .5, .3, 0, 1.5); k["pencere"].cycles.emission_sampling = "NONE"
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
    if getattr(o, "ince", False): return yaprak_bas(o, A, y, s, L, G, mat)
    V = np.stack([A, B - s * (G / 2)[:, None], D, B + s * (G / 2)[:, None]], 1).reshape(-1, 3); K = r.random(m); mi = o.mat(mat); o.PK.append(np.tile((.5, 9.), (len(V), 1))); o.V.append(V); o.F += [(4 * i + o.n, 4 * i + 1 + o.n, 4 * i + 2 + o.n, 4 * i + 3 + o.n) for i in range(m)]; o.M += [mi] * m; o.K += K.tolist(); o.WH += [(0., 0., .5)] * m; o.n += len(V)


def yaprak_bas(o, A, y, s, L, G, mat, sark=.28, kat=.20):
    """Yakından da yaprak gibi duran yapraklar: orta damardan hafif katlı, kenarı dalgalı, ucu sivri. A: sap ucu, y: boy, s: en yönü, L, G: boy ve en."""
    r = o.r; m = len(A); u = np.cross(y, s); u *= np.where(u[:, 2:] < 0, -1., 1.); T = np.array([.13, .34, .60, .84]); w = np.array([.58, 1., .80, .38]); z = np.array([0, 0, 1.]); yan = r.normal(0, .10, m)
    orta = lambda t: A + y * (L * t)[:, None] - z * (L * sark * t * t)[:, None] + s * (L * yan * t * t)[:, None]; V, P = [A], [(0., 0.)]
    for t, g in zip(T, w):
        c = orta(t)
        for k in (-1, 0, 1): e = (G * .5 * g * abs(k))[:, None]; V.append(c + s * k * e + u * e * kat + u * (abs(k) * G * .06 * r.normal(0, 1, m))[:, None]); P.append((t, float(k)))
    V.append(orta(1.) - z * (L * .04)[:, None]); P.append((1., 0.)); n = len(V); F = [(0, 1, 2), (0, 2, 3)] + [q for k in (1, 4, 7) for q in ((k, k + 3, k + 4, k + 1), (k + 1, k + 4, k + 5, k + 2))] + [(10, 13, 11), (11, 13, 12)]
    b = np.arange(m)[:, None] * n + o.n; mi = o.mat(mat); K = r.random(m); o.V.append(np.stack(V, 1).reshape(-1, 3)); o.PK.append(np.tile(np.array(P), (m, 1))); o.F += [tuple(int(j) + i for j in f) for i in b[:, 0].tolist() for f in F]; o.M += [mi] * (m * len(F)); o.K += np.repeat(K, len(F)).tolist(); o.WH += [(0., 0., .5)] * (m * len(F)); o.n += m * n


def bilesik(o, C, boy, mat, egim=(-.1, .8), dis=None):
    """Domates yaprağı: bir sap üstünde iki çift ve bir uç yaprakçık. dis: sapların baktığı açılar (radyan)."""
    r = o.r; m = len(C); az = r.random(m) * 2 * math.pi if dis is None else dis; e = r.uniform(*egim, m); L = boy * r.uniform(.7, 1.25, m); y = np.stack([np.cos(az) * np.cos(e), np.sin(az) * np.cos(e), np.sin(e)], 1); s = np.stack([-np.sin(az), np.cos(az), np.zeros(m)], 1); u = np.cross(y, s); ro = r.normal(0, .35, m); s = s * np.cos(ro)[:, None] + u * np.sin(ro)[:, None]; z = np.array([0, 0, 1.])
    yer = lambda t: C + y * (L * t)[:, None] - z * (L * .30 * t * t)[:, None]; yaprak_bas(o, C, y, s, L * 1.02, np.full(m, .007), mat, .30, .1)
    for t, q, k in ((.40, .40, -1), (.44, .40, 1), (.70, .46, -1), (.74, .46, 1), (.98, .62, 0)):
        a = k * r.uniform(.75, 1.15, m); y2 = birim(y * np.cos(a)[:, None] + s * np.sin(a)[:, None] - z * r.uniform(.05, .45, m)[:, None]); s2 = birim(np.cross(np.cross(y2, s) if k == 0 else np.cross(y2, y) * k, y2) + r.normal(0, .25, (m, 3))); s2 = birim(s2 - y2 * (s2 * y2).sum(1, keepdims=True)); l = L * q * r.uniform(.8, 1.2, m); yaprak_bas(o, yer(t), y2, s2, l, l * r.uniform(.50, .62, m), mat, .34, .22)


def meyve(o, c, q, mat, dal=(0, 0, 1.)):
    """Domates: dilimli, sapı çukurda, beş çanak yapraklı."""
    r = o.r; c = np.asarray(c, float); nu, nv = 22, 13; th = np.linspace(0, math.pi, nv + 1)[:, None]; ph = np.arange(nu) * 2 * math.pi / nu; f = r.random() * 6; R = q * (1 + .030 * np.cos(5 * ph + f) * np.sin(th) + .012 * np.cos(3 * ph + 2 * f)); V = np.stack([R * np.sin(th) * np.cos(ph), R * np.sin(th) * np.sin(ph), np.broadcast_to(q * (.86 * np.cos(th) - .17 * np.exp(-(th / .40) ** 2)), R.shape)], -1); e = birim(np.asarray(dal, float) + r.normal(0, .22, 3)); a = birim(np.cross(e, (.3, 1., .1))); b = np.cross(e, a); V = V.reshape(-1, 3) @ np.stack([a, b, e])
    o.ekle(V + c, [(i * nu + j, (i + 1) * nu + j, (i + 1) * nu + (j + 1) % nu, i * nu + (j + 1) % nu) for i in range(nv) for j in range(nu)], mat); az = np.arange(5) * 2 * math.pi / 5 + f; t = c + e * q * .72; y = birim(np.cos(az)[:, None] * a + np.sin(az)[:, None] * b + e * .35); yaprak_bas(o, np.repeat(t[None], 5, 0), y, birim(np.cross(np.tile(e, (5, 1)), y)), np.full(5, q * r.uniform(.8, 1.1)), np.full(5, q * .27), "yaprak", .5, .1); return t


def kume3(r, c, q, n, kabuk=.55):
    """Yumrulu bir hacmin içine (daha çok kabuğuna) saçılmış noktalar."""
    d = birim(r.normal(0, 1, (n, 3))); k = r.uniform(kabuk, 1, n) * (1 + .22 * np.sin(d[:, 0] * 5 + c[0] * 7) * np.sin(d[:, 1] * 4 + c[1] * 5)); return np.asarray(c, float) + d * k[:, None] * np.asarray(q, float)


def salkim(o, p0, a, m, g, ham):
    """Domates salkımı: p0'dan a yönüne sarkan sapta m meyve; ham: sapın neresinden sonrası ham."""
    r = o.r; e = np.array([math.cos(a), math.sin(a), 0]); L = np.linspace(0, 1, 7); K = np.array([np.asarray(p0) + e * g * t ** .7 - np.array([0, 0, .24 * t ** 1.8]) for t in L]); o.boru(K, .0035, "yaprak", 5); s = np.array([-e[1], e[0], 0])
    for i in range(m):
        t = .34 + .66 * i / max(m - 1, 1); p = np.array([np.interp(t, L, K[:, c]) for c in range(3)]); q = r.uniform(.034, .050) * (1.12 - .25 * t); c = p + s * (.95 * q * (-1) ** i) + e * q * .25 - np.array([0, 0, q * .95]); u = meyve(o, c, q, "domates" if t < ham else "yesil", (p - c) * .6 + np.array([0, 0, q])); o.boru([u, (u + p) / 2 + s * .004, p], .0022, "yaprak", 4)


def domates(o, x, y, h=1.5):
    """Sırığa bağlı domates: dış yüzeyde bileşik yapraklar, salkımlar halinde meyve (dipte olgun, uçta ham)."""
    r = o.r; o.boru([(x, y, 0), (x + r.normal(0, .01), y, h + .15)], .013, "dal", 7); P = np.array([(x + .018 * math.cos(k * 1.9), y + .018 * math.sin(k * 1.9), k * h / 9) for k in range(10)]); o.boru(P, np.linspace(.009, .004, 10), "yaprak", 6)
    n = 58; z = r.uniform(.10, 1, n) ** .85 * h; w = .16 * (1 - .4 * z / h) * r.uniform(.1, 1., n); a = r.random(n) * 6.28; bilesik(o, np.stack([x + np.cos(a) * w, y + np.sin(a) * w, z + .05], 1), .25, "yaprak", (-.25, .75), a + r.normal(0, .35, n))
    for k in range(r.integers(3, 5)):
        salkim(o, (x, y, (.24 + .19 * k + r.uniform(-.05, .05)) * h), r.random() * 6.28, int(r.integers(3, 6)), (.17 - .03 * k) * r.uniform(.9, 1.2), r.uniform(.45, 1.15))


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
    for _ in range(meyve): d = birim(r.normal(0, 1, 3) + (0, 0, .5)); o.kure(np.array([x, y, h * .84]) + d * (q * .92, q * .92, q * .72), .048, "limon", 18, 12, (1, 1, 1.2))


def aycicegi(o, x, y, h, e=(.35, -.3)):
    r = o.r; o.boru([(x, y, 0), (x + .02, y, h * .6), (x + e[0] * .1, y + e[1] * .1, h)], .016, "yaprak", 5); n = birim(np.array([-e[0], -e[1], .8])); a1 = birim(np.cross(n, (0, 1, 0))); a2 = np.cross(n, a1); c = np.array([x + e[0] * .1, y + e[1] * .1, h]); o.donel([(-.02, .001), (-.02, .11), (.012, .09), (.022, .001)], "cekirdek", 14, c, n); m = 18; V, F = [], []
    for k in range(m): a = k * 6.283 / m; b = a + .17; d = a - .17; p = lambda q, w, z: c + (a1 * math.cos(q) + a2 * math.sin(q)) * w + n * z; V += [p(a, .09, 0), p(d, .17, .012), p(a, .27, -.012), p(b, .17, .012)]; F.append((4 * k, 4 * k + 1, 4 * k + 2, 4 * k + 3))
    o.ekle(np.array(V), F, "sari"); C = np.array([[x, y, h * u] for u in (.3, .45, .6, .75) for _ in (0, 1)]); yapraklar(o, C, len(C), .30, .18, "yaprak", (.0, .5))


# ---------------------------------------------------------------- insanlar
def kisi_kur(ad, MT, kol):
    """Bahçedeki kişi: beden.py'nin gövdesi, elindekiler ve şapkası."""
    import beden, yakin
    K = beden.yukle(ad + "_e", kol, bas=ad in yol.BAS); kok, sg, sl = K["ten"], K["el"]["Right"], K["el"]["Left"]
    if ad in ("nine", "dede", "anne"): yakin.esya(ad, K["el"], MT, kol, kok)
    o = Orgu(12)
    if ad == "sepetli" or ad == "bahcivan":
        c = (sg[0] + sl[0]) / 2 + np.array([.13, 0, .055]) if ad == "sepetli" else np.array([.62, -.34, .11]); o.donel([(-.10, .001), (-.10, .15), (-.02, .185), (.06, .21), (.068, .205), (.06, .19), (-.06, .13), (-.06, .001)], "hasir", 26, c, (0, 0, 1)); [o.kure(c + np.array([q * .11 * math.cos(w), q * .11 * math.sin(w), .02 + .035 * (q < .6)]), .046 + .008 * math.sin(w * 3), "domates", 12, 9, (1, 1, .86)) for q, w in [(1, i * .9) for i in range(7)] + [(.45, i * 2.1) for i in range(3)]]
    if ad == "sepetli": m, g = K["bas"][0], K["bas"][1:]; o.donel([(-.009, .0120), (-.006, .0165), (.006, .0175), (.009, .0130)], "k_kirmizi", 18, m - g[:, 0] * .117 + g[:, 2] * .028, -g[:, 0] * .8 - g[:, 2] * .45)
    if ad == "bahcivan": m, g = K["bas"][0], K["bas"][1:]; o.donel([(.030, .25), (.040, .255), (.050, .215), (.062, .118), (.090, .112), (.150, .098), (.165, .070), (.170, .001)], "hasir", 34, m - g[:, 0] * .012 + g[:, 2] * .010, g[:, 2] + g[:, 0] * .10); o.donel([(.060, .1195), (.082, .1165)], "k_kirmizi", 34, m - g[:, 0] * .012 + g[:, 2] * .010, g[:, 2] + g[:, 0] * .10)
    if o.V: bagla(o, ad + " eşya", MT, kol).parent = kok
    return kok


# ---------------------------------------------------------------- blok
def kabuk(o):
    """Zemin, duvarlar."""
    X = YARIM
    n = 40
    for s in (-1, 1):
        x = np.linspace(-X, X, n + 1); V = np.stack([np.repeat(x, 2), np.full(2 * n + 2, s * EN), np.tile((0., TAV), n + 1)], 1); F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)]; o.ekle(V, F if s > 0 else [f[::-1] for f in F], "duvar", .5); x = s * X; o.ekle([(x, -EN, 0), (x, EN, 0), (x, EN, TAV), (x, -EN, TAV)], [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)], "duvar", .5)
    duz_kare(o, -X, X, -EN, EN, -.012, "toprak", n); duz_kare(o, -X, X, .02, 1.22, .0, "yol", n)                   # yürüyüş yolu bloğun ortasından geçer


def ot(o, x0, x1, y0, y1, n):
    r = o.r; duz_kare(o, x0, x1, y0, y1, .004, "cim", max(2, int((x1 - x0) / .6))); C = np.stack([r.uniform(x0, x1, n), r.uniform(y0, y1, n), np.zeros(n)], 1); e, o.ince = getattr(o, "ince", False), False; yapraklar(o, C, n, .10, .030, "yaprak2", (.7, 1.4)); o.ince = e


def sarmasik(o, x0, x1, yan, n, tohum=0.):
    """Duvarı saran yeşillik: yoğunluk yumuşak bir dalgayla değişir, aralarından duvar görünür."""
    r = o.r; m = n * 3; x = r.uniform(x0, x1, m); z = r.uniform(.15, TAV - .3, m); q = np.sin(x * .9 + tohum) + .8 * np.sin(x * 2.3 + z * 1.1 + 2 * tohum) + .5 * np.sin(z * 2.9 - x * 1.7) + .5 * (1.8 - z); k = np.flatnonzero(q > r.uniform(-.6, 1.3, m))[:n]; C = np.stack([x[k], np.full(len(k), yan * (EN - .02)) - yan * r.uniform(0, .16, len(k)), z[k]], 1); yapraklar(o, C, len(C), .125, .105, "yaprak", (-.9, .3))


def cephe(o, x, yon=1.):
    """Bloğun ucundaki ev: ahşap kapı, perdesinin ardında ışık yanan pencereler, panjurlar, çiçeklikler, kapının üstünde begonvil."""
    r = np.random.default_rng(23); k = lambda y, z, b, h, d, m, der=0.: o.kutu((x + yon * (der + d / 2), y, z), (d, b, h), m, None, .006, .5)
    k(.62, 1.10, 1.16, 2.20, .06, "k_beyaz"); k(.62, 1.05, .96, 2.06, .05, "dal", .03); [k(.62 + a, b, .34, h, .022, "sandik", .078) for a in (-.22, .22) for b, h in ((.48, .72), (1.42, .92))]; o.kure((x + yon * .12, 1.00, 1.02), .028, "bakir", 14, 10); k(.62, .05, 1.5, .10, .42, "karo"); k(.62, 2.30, 1.5, .07, .34, "sandik")
    for y, b in ((-2.75, 1.0), (-1.10, .86), (2.75, 1.0)):
        k(y, 1.72, b + .14, 1.36, .05, "k_beyaz"); [k(y + a * b * .25, 1.72, b * .5 - .05, 1.22, .015, "pencere", .044) for a in (-1, 1)]; k(y, 1.72, .05, 1.24, .03, "k_beyaz", .045); k(y, 1.95, b, .035, .03, "k_beyaz", .045)
        for a in (-1, 1): c = y + a * (b * .5 + .30); k(c, 1.72, .44, 1.36, .035, "k_firuze", .02); [k(c, 1.14 + .083 * i, .36, .050, .022, "k_firuze", .05) for i in range(15)]
        k(y, .95, b + .22, .20, .24, "sandik", .02); C = np.stack([x + yon * r.uniform(.04, .26, 260), r.uniform(y - b * .55, y + b * .55, 260), r.uniform(1.02, 1.16, 260)], 1); yapraklar(o, C, 260, .085, .055, "yaprak2", (.1, 1.2), r); C = np.stack([x + yon * r.uniform(.05, .32, 90), r.uniform(y - b * .55, y + b * .55, 90), r.uniform(1.10, 1.28, 90)], 1); yapraklar(o, C, 90, .040, .034, "k_kirmizi" if y != -1.10 else "begonvil", (-.3, 1.2), r)
    for q, n, m, e in ((.10, 1500, "yaprak", .085), (.17, 2300, "begonvil", .048)):
        t = r.random(n); a = t * 3.0 - .12; C = np.stack([x + yon * (q + r.normal(0, .06, n)).clip(.03), .62 - np.cos(a) * (1.02 + r.normal(0, .15, n)), 1.62 + np.sin(a) * (1.10 + r.normal(0, .16, n)) - .5 * (t > .82) * (t - .82) / .18], 1); yapraklar(o, C, n, e, e * .8, m, (-1., .5), r)


def ampuller(o, P0, P1, n, sark=.5):
    """İki nokta arasında sarkan ampul dizisi."""
    u = np.linspace(0, 1, n * 3 + 1)[:, None]; P = np.asarray(P0, float) * (1 - u) + np.asarray(P1, float) * u; P[:, 2] -= (4 * u * (1 - u))[:, 0] * sark; o.boru(P, .010, "siyah", 4); [o.kure(p + (0, 0, -.05), .042, "ampul", 8, 6) for p in P[1::3]]


def ana_blok(o):
    """Kamera sırayla bahçeyi, sofrayı ve çocukları görür."""
    r = o.r; o.ince = True
    sarmasik(o, 4.6, 12.6, 1, 4000, .4); sarmasik(o, -3.4, 4.6, 1, 2500, 2.2); sarmasik(o, -12.6, -3.4, 1, 4800, 4.); sarmasik(o, -12.6, 12.6, -1, 8600, 1.); cephe(o, -YARIM)
    for x0, x1 in ((-2.6, 1.2), (.9, 4.4)): ampuller(o, (x0, -EN + .05, 4.3), (x1, EN - .05, 4.3), 11, .7)
    ampuller(o, (4.4, -EN + .05, 4.3), (-2.6, EN - .05, 4.3), 13, .8); ampuller(o, (-11.5, -EN + .05, 4.4), (-5., EN - .05, 4.4), 13, .8)
    # 1) domates bahçesi (x 5.6 .. 12)
    duz_kare(o, 4.9, 12.6, -EN, 0., .003, "karo", 14); duz_kare(o, 4.9, 12.6, 1.22, EN, .003, "karo", 14)
    for y in (-1.05, -2.35, -3.65):
        yatak(o, 5.5, 12.3, y - .42, y + .42)
        for x in np.arange(5.85, 12.2, .52): domates(o, x + r.normal(0, .03), y + r.normal(0, .03), r.uniform(1.15, 1.6)) if y != -2.35 else [marul(o, x + dx, y + dy, r.uniform(.9, 1.25), "yaprak2" if (int(x * 2) % 3) else "mor") for dx in (0, .26) for dy in (-.24, .0, .24)]
    yatak(o, 5.5, 12.3, 2.25, 3.05); [domates(o, x, 2.65, r.uniform(1.2, 1.6)) for x in np.arange(5.85, 12.2, .55)]; [aycicegi(o, x, 4.15 + r.normal(0, .08), r.uniform(1.6, 2.1)) for x in np.arange(5.6, 12.4, .62)]
    r_, o.r = o.r, np.random.default_rng(77)                               # yoldan geçene (ve kameraya) bakan yandaki olgun salkımlar
    for x, z, m in ((8.32, 1.04, 5), (8.02, .80, 5), (7.70, 1.12, 5), (7.36, .84, 5), (7.05, 1.10, 5), (6.72, .88, 5), (6.40, 1.08, 4), (6.08, .84, 4)): salkim(o, (x, -.88, z), .88 + .2 * o.r.normal(), m, .22, .97)
    o.r = r_
    for x, y in ((7.9, 1.62), (8.5, 1.66), (10.4, 1.6)):               # kasalar dolusu domates
        o.kutu((x, y, .03), (.52, .36, .03), "sandik", None, .005); [o.kutu((x + a * .25, y, .12), (.02, .36, .18), "sandik", None, .004) for a in (-1, 1)]; [o.kutu((x, y + a * .175, .12), (.52, .02, .18), "sandik", None, .004) for a in (-1, 1)]; [meyve(o, (x + a * .088 - .20, y + b * .088 - .13, .15 + r.uniform(0, .05)), .047, "domates", r.normal(0, .6, 3) + (0, 0, 1)) for a in range(5) for b in range(4)]
    # 2) çay sofrası (x -2.8 .. 4.5)
    duz_kare(o, -3.4, 4.9, -EN, 0., .006, "tahta", 14); duz_kare(o, -3.4, 4.9, 1.22, EN, .006, "tahta", 14); V = [(-.95, -2.70, .02), (2.65, -2.70, .02), (2.65, -.40, .02), (-.95, -.40, .02)]; o.ekle(V, [(0, 1, 2, 3)], "kilim", .5, np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)); c = np.array([.85, -1.50, 0.])
    o.donel([(.26, .001), (.26, .46), (.285, .48), (.285, .45), (.27, .001)], "bakir", 40, c, (0, 0, 1)); o.boru([c + (0, 0, .02), c + (0, 0, .26)], [.22, .10], "sandik", 10)
    for k in range(6): a = k * 1.047 + .3; q = c + (.31 * math.cos(a), .31 * math.sin(a), .275); o.donel([(0, .062), (.012, .066), (.006, .001)], "porselen", 16, q, (0, 0, 1)); o.donel([(.012, .018), (.045, .024), (.070, .018), (.100, .027), (.092, .001)], "cay", 12, q, (0, 0, 1))
    q = c + (.02, .03, .27); o.donel([(0, .10), (.03, .115), (.11, .095), (.13, .06), (.14, .085), (.20, .070), (.235, .03), (.25, .012), (.26, .001)], "celik", 22, q, (0, 0, 1)); o.boru([q + (.09, 0, .06), q + (.17, 0, .13)], [.018, .010], "celik", 7); o.donel([(0, .10), (.025, .115), (.01, .001)], "porselen", 20, c + (-.16, .15, .275), (0, 0, 1)); [o.kure(c + (-.16 + .045 * math.cos(i * 1.6), .15 + .045 * math.sin(i * 1.6), .305), .030, "hasir", 8, 5) for i in range(4)]
    for x, y, m in ((1.95, -.70, "k_sari"), (-.55, -1.70, "k_kirmizi"), (1.05, -2.40, "k_firuze"), (-.25, -.62, "k_mor"), (2.35, -2.05, "k_kirmizi")): o.kure((x, y, .075), .31, m, 16, 8, (1, 1, .30))
    o.kure((2.25, -3.10, .11), .17, "k_gri", 14, 9, (1.35, 1, .62)); o.kure((2.42, -2.97, .17), .075, "k_gri", 10, 8); [o.kure((2.42 + .02, -2.97 + s * .045, .24), .022, "k_gri", 6, 5, (1, .7, 1.5)) for s in (-1, 1)]; o.boru([(2.03, -3.13, .06), (1.95, -2.95, .05), (2.10, -2.83, .05)], [.03, .026, .016], "k_gri", 7)      # kedi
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
    MT = hepsi(); MT["cam_ic"] = malzeme.camlar("Bardak camı", (.98, .99, .98), .93); L = []
    for k, am in enumerate(acilar):
        kol = bpy.data.collections.new(f"Bahçe {k}"); kol0.children.link(kol); o = Orgu(40 + k); kabuk(o); ana_blok(o) if am == ana else yan_blok(o, 0); n = bagla(o, f"Bahçe {k}", MT, kol, am); n.parent = don; n.pass_index = 1
        if am == ana:
            for i, ad in enumerate(yol.YOL):
                p = kisi_kur(ad, MT, kol); L.append(p)
                for q in [p, *p.children_recursive]: q.pass_index = 3 + i
            for i, ad in enumerate(yol.BAS):                               # ayrı dönen başlar: kişilerden sonraki parçalar
                p = bpy.data.objects[L[list(yol.YOL).index(ad)]["kafa"]]; L.append(p)
                for q in [p, *p.children_recursive]: q.pass_index = 3 + len(yol.YOL) + i
        t = np.array([0, -math.sin(am), math.cos(am)]); s = np.array([-1., 0, 0]); u = np.array([0, -math.cos(am), -math.sin(am)])
        def isik(ad, tip, guc, renk, d, yer=(0, 0, 0), **oz):          # d: düz çerçevede ışığın gidiş yönü
            l = bpy.data.lights.new(ad, tip); l.energy = guc; l.color = renk; [setattr(l, a, b) for a, b in oz.items()]; w = bpy.data.objects.new(ad, l); kol0.objects.link(w); w.parent = don; z = -birim(t * d[0] + s * d[1] + u * d[2]); x = birim(np.cross(t if abs(z @ t) < .9 else s, z)); y = np.cross(z, x); p = t * yer[0] + s * yer[1] - u * (RT - yer[2]); w.matrix_local = Matrix([[float(v) for v in (x[i], y[i], z[i], p[i])] for i in range(3)] + [[0, 0, 0, 1]]); w.light_linking.receiver_collection = kol; w.light_linking.blocker_collection = kol; return w
        isik(f"Akşam güneşi {k}", "SUN", 15., (1., .74, .47), (.46, .40, -.79), angle=math.radians(2.2)); isik(f"Dolgu {k}", "AREA", 430., (.62, .82, 1.), (0, 0, -1), (0, 0, TAV - .1), shape="RECTANGLE", size=8., size_y=24.)
    return L
