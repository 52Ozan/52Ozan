"""Gözlem kubbesinin içi: nazar boncuğu, anneden not, çay damlası, çay bardağı ve iki saat.

Birim: desimetre. Eksenler: X deliğe doğru, Y sol, Z yukarı. Kara delik katmanı motordan gelir; camlar saydam çekilir.
"""
import math, os
import numpy as np
import bpy
from mathutils import Matrix
import malzeme, sahne
from orgu import Orgu, birim
import cekimler as C

TAU = 2 * math.pi; YER = os.path.dirname(os.path.abspath(__file__)); AY = -2.15            # AY: kapağın ve kubbenin ekseni (y)
KANCA = np.array([3.25, .20, 2.36])                                                       # ipin bağlı olduğu kanca
IP = 2.62                                                                                 # ipin boyu


# ---------------------------------------------------------------- hareket
def saat(s):
    """İki saat: gemidekiler için saniyeler, geride kalanlar için yıllar geçer."""
    t = s["t"]
    if s["ad"] == "g": g = 3 * 3600 + 14 * 60 + 7 + t; return g, 2133.55 + t * .0016
    g = 5 * 3600 + 41 * 60 + 52 + t; return g, 2139.2 + .35 * t + 1.9 * max(0., t - 2.) ** 2.15


def boncuk(s):
    """Boncuğun merkezi, dönüşü ve ip çizgisi."""
    t = s["t"]
    if s["ad"] == "g":
        p = np.array([2.74 + .03 * math.sin(t * .31), .60 + .035 * math.sin(t * .23 + 1.), .02 + .03 * math.sin(t * .27 + .6)]); R = C.don((0, 0, 1), .42 * math.sin(t * .22 - .5)) @ C.don((0, 1, 0), .13 * math.sin(t * .19 + .8)) @ C.don((1, 0, 0), .10 * math.sin(t * .29)); gev = 1.
    else:
        k = C.yay((t - .6) / 1.9); h = C.birim(s["h"]); sal = math.exp(-max(t - 2.5, 0) * .9) * math.sin((t - 2.5) * 7.5) * (.16 if t > 2.5 else 0); y = C.birim(np.cross((0, 0, 1), h)); tit = .010 * C.yay((t - 5) / 4) * np.array([0, math.sin(t * 61), math.sin(t * 53 + 1)])
        p0 = np.array([3.4 + .02 * t, .10, .38]); p1 = KANCA + h * (IP + .16 + .05 * C.yay((t - 4) / 7)) + y * sal + tit; o = p0 - KANCA; e = KANCA + C.birim(C.birim(o) * (1 - k) + (p1 - KANCA) / np.linalg.norm(p1 - KANCA) * k) * (np.linalg.norm(o) * (1 - k) + np.linalg.norm(p1 - KANCA) * k); p = e; gev = 1 - C.yay((t - .6) / 1.7)
        a = C.don((0, 0, 1), .5 * math.sin(t * .8) * (1 - k)); d = C.birim(KANCA - p); z = C.birim(np.array([0, 0, 1.]) * (1 - k) + d * k); v = C.birim(np.asarray(s['R']).T @ np.asarray(s['kam']) - p); x = C.birim(v - z * np.dot(v, z)); R = np.stack([x, np.cross(z, x), z], 1) @ np.diag([1, 1, 1.]) @ C.don((0, 0, 1), .28 * math.sin(t * 1.3 + 1) + .05 * math.sin(t * 9))
    ust = p + R @ np.array([0, 0, .245]); L = np.linalg.norm(KANCA - ust); u = np.linspace(0, 1, 140)[:, None]; ip = KANCA * (1 - u) + ust * u; d = C.birim(ust - KANCA); a = C.birim(np.cross(d, (1, .2, 0))); b = np.cross(d, a); z = np.sin(math.pi * u) ** .8 * gev
    ip = ip + z * (a * (.17 * np.sin(u * 7.1 + .4 * math.sin(t * .4)) + .07 * np.sin(u * 15 + t * .3)) + b * (.15 * np.cos(u * 5.7 + .3 * math.sin(t * .33) + 1.2) - .06 * np.sin(u * 13 - t * .27))); return p, R, ip


def damla(s):
    """Çay damlası: ağırlıksızken titreşen küre, sonra deliğe doğru uzayan ve kopan iplik. Döner: köşeler (N, 3)."""
    t = s["t"]; X = KURE_V
    if s["ad"] == "g":
        c = np.array([3.9, -1.56, .10]) + (t - 7) * np.array([.015, .022, .010]); x, y, z = X.T; r = .235 * (1 + .035 * math.sin(t * 2.1) * (3 * z * z - 1) * .5 + .028 * math.sin(t * 2.9 + 1) * (x * x - y * y) + .016 * math.sin(t * 4.3 + 2) * (5 * x**3 - 3 * x) + .012 * math.sin(t * 5.1) * x * y * z * 6); return X * r[:, None] + c
    h = C.birim(s["h"]); k = max(t - 2.2, 0); L = 1 + .16 * k ** 1.75; a = min(.93, .06 * k ** 1.45); s0 = .5 * .16 * max(t - 2.6, 0) ** 2; c = np.array([5.90, -.47, 1.93]) + h * s0
    y = C.birim(np.cross((0, 0, 1), h)); z = np.cross(h, y); u = X[:, 0]; r = .215 / L ** .42; n = min(4., 1 + .28 * k); bo = 1 - a * np.sin(u * math.pi * n * .5 + .6) ** 2 * (1 - u * u * .3); q = u * .215 * L * 1.05; tit = 1 + .03 * np.sin(t * 6 + u * 9); return c + q[:, None] * h + (X[:, 1:2] * y + X[:, 2:3] * z) * (r * np.clip(bo, .02, 2) * tit)[:, None]


def kagit(s):
    """Not kâğıdının yeri: önce kapağa bantlı, sonra kopup cama uçar. Döner: merkez, R (sütunlar: sağ, yukarı, yüz), kıvrım."""
    t = s["t"]; R0 = np.stack([(0, -1., 0), (0, 0, 1.), (-1., 0, 0)], 1).astype(float); R0 = R0 @ C.don((0, 0, 1), .035)
    if s["ad"] == "g": return np.array([2.640, 2.36, 0.]), R0, .10 + .012 * math.sin(t * 1.1)
    k = max(t - 5.0, 0.); h = C.birim(s["h"]); d = min(.5 * 1.15 * k * k, 14.6); vur = d >= 14.6; p = np.array([3.55, -.25, 1.93]) + h * d; w = k if not vur else math.sqrt(2 * 14.6 / 1.15)
    R = C.don((.3, .8, .5), 1.9 * w) @ C.don((0, 0, 1), .7 * w) @ R0; Rs = np.stack([(0, -1., 0), (0, 0, 1.), (-1., 0, 0)], 1).astype(float) @ C.don((0, 0, 1), .5); q = C.yay((d - 13.2) / 1.4)
    if q > 0: U, _, V = np.linalg.svd(R * (1 - q) + Rs * q); R = U @ np.diag([1, 1, np.sign(np.linalg.det(U @ V))]) @ V
    return p, R, .55 * (1 - q) + .02


def not_kutusu(s, W, H, pay=14):
    """Notun ekranda kapladığı kutu (odak bulanıklığıyla birlikte) ya da None."""
    kp, KR, kv = kagit(s); u, v = np.meshgrid(np.linspace(0, 1, 64), np.linspace(0, 1, 64)); u, v = u.ravel(), v.ravel(); b = kv * (.30 * (u - .5) ** 2 * 2 + .10 * np.sin(v * 5 + u * 3)) * .55; P = np.stack([(u - .5) * .95, (v - .5) * .75, b - b.min()], 1) @ np.asarray(KR).T + kp
    q = (P @ np.asarray(s["R"]).T - np.asarray(s["kam"])) @ np.asarray(s["ax"]).T; q = q[q[:, 2] > .03]; f = W * s["mm"] / 36
    if len(q) < 4: return None
    z, m, od = q[:, 2], s["mm"], s["odak"] * 100; X, Y = W / 2 + f * q[:, 0] / z, H / 2 - f * q[:, 1] / z; c = np.minimum(m * m / (s["fstop"] * max(od - m, 1.)) * np.abs(z * 100 - od) / (z * 100) / 36 * W / 2, W / 10) + pay; i = (X > -c) & (X < W + c) & (Y > -c) & (Y < H + c)
    if i.sum() < 2: return None
    X, Y, c = X[i], Y[i], c[i]; r = max(0, int((X - c).min())), max(0, int((Y - c).min())), min(W, int((X + c).max()) + 1), min(H, int((Y + c).max()) + 1); return r if r[2] > r[0] + 2 and r[3] > r[1] + 2 else None


def not_alani(ad, f, W, H, adim=6):
    """f karesinde yeniden çekilecek alan: notun bu karedeki ve iki yandaki anahtar karelerdeki kutularının birleşimi."""
    n = int(C.SURE[ad] * C.FPS); a = f // adim * adim; K = [k for k in (not_kutusu(C.durum(ad, g / C.FPS), W, H) for g in {a, f, min(a + adim, n - 1)}) if k]
    return (min(k[0] for k in K), min(k[1] for k in K), max(k[2] for k in K), max(k[3] for k in K)) if K else None


# ---------------------------------------------------------------- malzeme
def _bagla(nt, N, s): nt.links.new(s, N("ShaderNodeOutputMaterial").inputs[0])
def cam_mal(ad, renk, ior, puruz=0.):
    m, nt, N = malzeme.yeni(ad); b = N("ShaderNodeBsdfPrincipled", {"Base Color": (*renk, 1), "Transmission Weight": 1., "IOR": ior, "Roughness": puruz}); _bagla(nt, N, b.outputs[0]); return m
def pencere_cam(ad):
    """Kubbe camı: saydam; üstünde parmak izi, toz ve silik temizlik izleri ışığı hafifçe dağıtır."""
    m, nt, N = malzeme.yeni(ad); P = N("ShaderNodeTexCoord").outputs["Object"]; a = N("ShaderNodeTexNoise", {"Vector": P, "Scale": .35, "Detail": 4., "Roughness": .6}).outputs["Fac"]; b = N("ShaderNodeTexNoise", {"Vector": N("ShaderNodeMapping", {"Vector": P, "Scale": (1, 6., 1.2), "Rotation": (0.4, 0, 0)}).outputs[0], "Scale": 2.2, "Detail": 7., "Roughness": .75}).outputs["Fac"]
    MR = lambda v, p, q: N("ShaderNodeMapRange", {"Value": v, "From Min": p, "From Max": q}).outputs[0]; kir = N.mat("ADD", .0015, N.mat("MULTIPLY", N.mat("MULTIPLY", MR(a, .45, .75), MR(b, .45, .8)), .016))
    t = N("ShaderNodeBsdfTransparent", {"Color": (.965, .985, .98, 1)}); g = N("ShaderNodeBsdfGlossy", {"Color": (1, 1, 1, 1), "Roughness": .015}); x = N("ShaderNodeMixShader", {0: N.mat("MULTIPLY", N("ShaderNodeFresnel", {"IOR": 1.45}).outputs[0], .16)}); nt.links.new(t.outputs[0], x.inputs[1]); nt.links.new(g.outputs[0], x.inputs[2])
    d = N("ShaderNodeBsdfTranslucent", {"Color": (.9, .92, .95, 1)}); y = N("ShaderNodeMixShader", {0: kir}); nt.links.new(x.outputs[0], y.inputs[1]); nt.links.new(d.outputs[0], y.inputs[2]); _bagla(nt, N, y.outputs[0]); return m
def boncuk_mal(ad, renk, gecir=0., puruz=.06, ss=0.):
    m, nt, N = malzeme.yeni(ad); P = N("ShaderNodeTexCoord").outputs["Object"]; n = N("ShaderNodeTexNoise", {"Vector": P, "Scale": 9., "Detail": 5.}).outputs["Fac"]; bu = N("ShaderNodeBump", {"Height": n, "Distance": .012, "Strength": .30}).outputs[0]
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": (*renk, 1), "Transmission Weight": gecir, "IOR": 1.52, "Roughness": puruz, "Specular IOR Level": .6, "Normal": bu, "Subsurface Weight": ss, "Subsurface Radius": (.06, .05, .05), "Subsurface Scale": .3}); _bagla(nt, N, b.outputs[0]); return m
def ip_mal(ad, renk):
    m, nt, N = malzeme.yeni(ad); n = N("ShaderNodeTexNoise", {"Vector": N("ShaderNodeTexCoord").outputs["Object"], "Scale": 60., "Detail": 3.}).outputs["Fac"]; b = N("ShaderNodeBsdfPrincipled", {"Base Color": N.karis(n, tuple(renk), tuple(.55 * x for x in renk)), "Roughness": .92, "Sheen Weight": .5, "Normal": N("ShaderNodeBump", {"Height": n, "Distance": .02, "Strength": .7}).outputs[0]}); _bagla(nt, N, b.outputs[0]); return m
def resim(ad, a, renkuzayi="sRGB"):
    """a: (h, w, 3) 0..255 -> Blender resmi."""
    h, w = a.shape[:2]; im = bpy.data.images.new(ad, w, h, alpha=False); b = np.ones((h, w, 4), np.float32); b[..., :3] = a[::-1].astype(np.float32) / 255; im.colorspace_settings.name = renkuzayi; im.pixels.foreach_set(b.ravel()); im.update(); return im
def kagit_mal(ad, im):
    m, nt, N = malzeme.yeni(ad); uv = N("ShaderNodeUVMap").outputs[0]; t = N("ShaderNodeTexImage", {"Vector": uv}); t.image = im; n = N("ShaderNodeTexNoise", {"Vector": N("ShaderNodeTexCoord").outputs["Object"], "Scale": 26., "Detail": 6.}).outputs["Fac"]
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": t.outputs[0], "Roughness": .82, "Specular IOR Level": .25, "Normal": N("ShaderNodeBump", {"Height": n, "Distance": .012, "Strength": .35}).outputs[0]}); r = N("ShaderNodeBsdfTranslucent", {"Color": t.outputs[0]}); x = N("ShaderNodeMixShader", {0: .28}); nt.links.new(b.outputs[0], x.inputs[1]); nt.links.new(r.outputs[0], x.inputs[2]); _bagla(nt, N, x.outputs[0]); return m
def ekran_mal(ad):
    m, nt, N = malzeme.yeni(ad); t = N("ShaderNodeTexImage", {"Vector": N("ShaderNodeUVMap").outputs[0]}); t.name = "Ekran"; e = N("ShaderNodeEmission", {"Color": t.outputs[0], "Strength": kis_e(N)}); g = N("ShaderNodeBsdfGlossy", {"Color": (1, 1, 1, 1), "Roughness": .05}); x = N("ShaderNodeMixShader", {0: N("ShaderNodeFresnel", {"IOR": 1.45}).outputs[0]}); nt.links.new(e.outputs[0], x.inputs[1]); nt.links.new(g.outputs[0], x.inputs[2]); _bagla(nt, N, x.outputs[0]); return m
def kis_e(N): v = N("ShaderNodeValue"); v.name = "Güç"; v.outputs[0].default_value = 1.; return v.outputs[0]
def bant_mal(ad):
    m, nt, N = malzeme.yeni(ad); x = N("ShaderNodeMixShader", {0: .42}); nt.links.new(N("ShaderNodeBsdfTransparent", {"Color": (.98, .95, .84, 1)}).outputs[0], x.inputs[1]); nt.links.new(N("ShaderNodeBsdfPrincipled", {"Base Color": (.72, .66, .48, 1), "Roughness": .25}).outputs[0], x.inputs[2]); _bagla(nt, N, x.outputs[0]); return m


# ---------------------------------------------------------------- resimler
def not_resmi():
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    r = np.random.default_rng(3); W, H = 1520, 1200; g = np.full((H, W, 3), (236, 228, 206), np.float32); kat_ = lambda a, b: np.asarray(Image.fromarray((r.random((a, b)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255; n = kat_(300, 380); g *= (1 - .055 * kat_(5, 6) - .022 * kat_(24, 30) - .020 * n - .022 * kat_(600, 200))[..., None]; g += r.normal(0, 2.2, (H, W, 1))
    im = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for y in range(190, H, 118): d.line([(0, y + 6), (W, y)], fill=(150, 172, 196), width=2)          # çizgili defter
    d.line([(150, 0), (156, H)], fill=(206, 120, 112), width=3); f = lambda b, w=600: (lambda q: (q.set_variation_by_axes([w]), q)[1])(ImageFont.truetype(os.path.join(YER, "yazi", "Caveat.ttf"), b)); kat = Image.new("L", (W, H), 0); k = ImageDraw.Draw(kat)
    for i, (m, x) in enumerate((("Oğlum,", 200), ("boncuğu camın önüne as.", 214), ("Seni o korur.", 206), ("Yolun açık olsun.", 222))): k.text((x, 100 + i * 236), m, font=f(152 if i == 1 else 166 if i else 190), fill=235)
    k.text((990, 985), "Annen", font=f(182, 700), fill=240); kat = kat.rotate(1.1, Image.BICUBIC); a = np.asarray(kat, np.float32)[..., None] / 255 * (.82 + .18 * n[..., None]); g = np.asarray(im, np.float32) * (1 - a) + np.float32([26, 38, 92]) * a
    x = np.arange(W); yk = np.arange(H); g *= (1 - .10 * np.exp(-((x - W * .52) / 5) ** 2) + .05 * np.exp(-((x - W * .52 - 9) / 6) ** 2))[None, :, None]; g *= (1 - .08 * np.exp(-((yk - H * .49) / 5) ** 2) + .05 * np.exp(-((yk - H * .49 - 9) / 6) ** 2))[:, None, None]
    yy, xx = np.mgrid[:H, :W]; q = np.hypot(xx - 1290, yy - 640); g *= (1 - .13 * np.exp(-((q - 150) / 7) ** 2) - .035 * (q < 150))[..., None] * np.float32([1, .985, .95]) ** (.8 * np.exp(-((q - 150) / 30) ** 2))[..., None]; return np.clip(g, 0, 255).astype(np.uint8)   # çay bardağının izi


def saat_resmi(g, y):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1100, 420; im = Image.new("RGB", (W, H), (2, 5, 7)); d = ImageDraw.Draw(im); f = lambda a, b: ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{a}.otf", b); ay = int((y % 1) * 12); gun = int(((y * 12) % 1) * 30) + 1
    d.rectangle([14, 14, W - 15, H - 15], outline=(20, 74, 84), width=3); d.line([(40, 210), (W - 40, 210)], fill=(20, 74, 84), width=2); d.text((48, 46), "GEMİ", font=f("SemiBold", 50), fill=(74, 196, 208)); d.text((48, 246), "DÜNYA", font=f("SemiBold", 50), fill=(255, 168, 84))
    def rakam(s, x, y0, r, b=128):                 # eşit aralıklı rakamlar
        ft = f("Light", b); e = b * .60
        for c in s: w = d.textlength(c, font=ft); q = e if c.isdigit() else e * .55; d.text((x + (q - w) / 2, y0), c, font=ft, fill=r); x += q
    rakam(f"{int(g) // 3600:02d}:{int(g) // 60 % 60:02d}:{int(g) % 60:02d}", 330, 34, (176, 240, 246)); rakam(f"{gun:02d}.{ay + 1:02d}.{int(y)}", 330, 234, (255, 208, 150)); a = np.asarray(im, np.float32); a[::4] *= .80; return a.astype(np.uint8)


# ---------------------------------------------------------------- geometri
def _kure(n):
    th = np.linspace(0, math.pi, n + 1); ph = np.arange(2 * n) * math.pi / n; V = np.stack([np.repeat(-np.cos(th)[:, None], 2 * n, 1), np.sin(th)[:, None] * np.cos(ph), np.sin(th)[:, None] * np.sin(ph)], -1).reshape(-1, 3); m = 2 * n; F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n) for j in range(m)]; return V, F
KURE_V, KURE_F = _kure(80)


def kiris(o, P, w, h, mat, merkez):
    """Kubbe kaburgası: eğri boyunca pahlı dikdörtgen kesit. merkez: dış yönün bulunduğu eksen noktası."""
    P = np.asarray(P, float); T = birim(np.gradient(P, axis=0)); p = .07; K = [(-w + p, -h), (w - p, -h), (w, -h + p), (w, h - p), (w - p, h), (-w + p, h), (-w, h - p), (-w, -h + p)]; V = []
    for q, t in zip(P, T): d = q - merkez; d[0] = 0; d = birim(d - t * np.dot(d, t)); y = np.cross(t, d); V.append([q + y * a + d * b for a, b in K])
    n = 8; m = len(P); o.ekle(np.concatenate(V), [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple((m - 1) * n + i for i in range(n))], mat)


def civata(o, p, n, r=.12, mat="celik"):
    o.donel([(0, r * 1.35), (r * .22, r * 1.35), (r * .26, r * 1.25)], mat, 24, p, n); o.donel([(r * .22, r), (r * .82, r), (r * .95, r * .86), (r * .95, .001)], mat, 6, p, n, None, o.r.uniform(0, 1), o.r.uniform(0, 1) + TAU) if False else o.donel([(r * .22, r), (r * .82, r), (r * .95, r * .86), (r * .95, .001)], mat, 6, p, n)


class Kabin:
    def __init__(self):
        self.sc, self.cam = sahne.temiz(); sc = self.sc; c = sc.cycles; c.max_bounces = 14; c.transmission_bounces = 14; c.glossy_bounces = 5; c.diffuse_bounces = 3; c.transparent_max_bounces = 24; c.adaptive_threshold = .015; c.denoising_prefilter = "ACCURATE"; c.sample_clamp_indirect = 8
        # kırılan ışınlar deliği olduğu parlaklıkta görsün
        nt = sc.world.node_tree; N = malzeme.Dugum(nt); bg = next(n for n in nt.nodes if n.type == "BACKGROUND"); eski = bg.inputs["Strength"].links[0].from_socket; kr = N("ShaderNodeValue"); kr.name = "Kırılma"; kr.outputs[0].default_value = 1.; lp = N("ShaderNodeLightPath").outputs["Is Transmission Ray"]; nt.links.new(N.mat("ADD", N.mat("MULTIPLY", eski, N.mat("SUBTRACT", 1., lp)), N.mat("MULTIPLY", kr.outputs[0], lp)), bg.inputs["Strength"])
        b = malzeme.boya; self.MT = M = dict(boyali=b("Kabin boyası", (.50, .475, .42), .40, 0, .16, .35, .004, 2.6, ayrinti=False), koyu=b("Kabin koyu", (.030, .031, .035), .55, .1, .5, .3, .004, 4., ayrinti=False), firuze=b("Kabin firuze", (.010, .15, .175), .34, 0, .2, .3, .004, 3., ayrinti=False), celik=b("Kabin çelik", (.56, .55, .53), .26, 1., .3, .25, .002, 5., ayrinti=False), pirinc=b("Pirinç", (.76, .52, .22), .24, 1., .2, .35, .003, 6., ayrinti=False), lastik=b("Conta", (.012, .012, .013), .72, 0, .2, .1, .003, 6., ayrinti=False), kumas=b("Kumaş sargı", (.035, .075, .13), .92, 0, .3, .4, .02, 9., ayrinti=False), kablo=b("Kablo", (.07, .068, .065), .5, 0, .9, .2, .002, 4., ayrinti=False),
            cam=pencere_cam("Kubbe camı"), kobalt=boncuk_mal("Kobalt cam", (.006, .030, .42), .62, .045), opak=boncuk_mal("Beyaz cam", (.80, .83, .82), 0, .07, .4), acik=boncuk_mal("Açık mavi cam", (.055, .33, .66), .15, .06), goz=boncuk_mal("Siyah cam", (.003, .003, .005), 0, .04), tur=boncuk_mal("Turkuaz boncuk", (.02, .38, .42), .2, .10), ip_b=ip_mal("Beyaz ip", (.66, .61, .52)), ip_k=ip_mal("Kırmızı ip", (.46, .035, .025)),
            cay=cam_mal("Çay", (.975, .60, .26), 1.333), bardak=cam_mal("Bardak", (.985, .995, .99), 1.5), yaldiz=b("Yaldız", (.83, .60, .24), .22, 1., .1, .1, .001, 5., ayrinti=False), kagit=kagit_mal("Not", resim("not", not_resmi())), bant=bant_mal("Bant"), ekran=ekran_mal("Ekran"), serit=malzeme.isima("Işık şeridi", (1., .62, .34), 1.), toz=boncuk_mal("Toz", (.8, .78, .74), 0, .6))
        M["ekran"].node_tree.nodes["Güç"].outputs[0].default_value = 1.6; kol = bpy.data.collections.new("Kabin"); sc.collection.children.link(kol); self.kol = kol; self.kok = bpy.data.objects.new("Kabin", None); kol.objects.link(self.kok); self.kurma()
        self.alarm = bpy.data.objects.new("Alarm", bpy.data.lights.new("Alarm", "AREA")); self.alarm.data.color = (1., .05, .02); self.alarm.data.size = 4.; kol.objects.link(self.alarm); self.alarm.parent = self.kok; self.alarm.matrix_local = Matrix.Translation((-3., 2.5, 5.)) @ Matrix.Rotation(-.9, 4, "Y"); self.alarm.data.energy = 0; self.alarm.visible_glossy = False
        self.lamba = bpy.data.objects.new("Okuma", bpy.data.lights.new("Okuma", "AREA")); self.lamba.data.color = (1., .72, .46); self.lamba.data.size = 1.2; kol.objects.link(self.lamba); self.lamba.parent = self.kok; self.lamba.matrix_local = Matrix(((0, 0, -1, .2), (-1, 0, 0, 3.4), (0, 1, 0, 2.6), (0, 0, 0, 1))); self.lamba.data.energy = 0; self.lamba.visible_glossy = False; self.son = None

    @staticmethod
    def disa(o):
        """Kapalı bir gövdenin hacmi eksi çıkarsa yüzlerini ters çevirir (cam için şart)."""
        V = np.concatenate(o.V); h = sum(np.dot(V[f[0]], np.cross(V[f[i]], V[f[i + 1]])) for f in o.F for i in range(1, len(f) - 1)); print("hacim", h)
        if h < 0: o.F = [f[::-1] for f in o.F]

    def ekle(self, o, ad, no=1): x = o.nesne(ad, self.MT, self.kol); x.parent = self.kok; x.pass_index = no; return x

    def kurma(self):
        A = np.array([0, AY, 0]); o = Orgu(41)
        # kapak halkası
        o.donel([(3.75, 5.9), (2.72, 5.9), (2.66, 5.84), (2.66, 3.92), (2.70, 3.88), (2.70, 3.62), (2.66, 3.58), (2.66, 3.44), (2.74, 3.36), (3.70, 3.36), (3.78, 3.44), (3.78, 5.9)], "boyali", 160, A); o.donel([(2.70, 3.88), (2.63, 3.84), (2.63, 3.66), (2.70, 3.62)], "lastik", 160, A); o.donel([(2.655, 4.62), (2.645, 4.60), (2.645, 4.52), (2.655, 4.50)], "firuze", 160, A)
        for k in range(30): a = (k + .5) / 30 * TAU; civata(o, A + np.array([2.66, 5.18 * math.cos(a), 5.18 * math.sin(a)]), (-1, 0, 0), .105)
        for k in range(6): a = k / 6 * TAU + .5; e = np.array([0, math.cos(a), math.sin(a)]); t = np.cross((1, 0, 0), e); o.kutu(A + e * 3.62 + np.array([3.25, 0, 0]), (.7, .62, .34), "celik", np.array([(1, 0, 0), t, e]), .05); civata(o, A + e * 3.36 + np.array([3.25, 0, 0]), -e, .10, "pirinc")
        # kanca
        d = birim(KANCA - A - np.array([KANCA[0], 0, 0])); q = np.linspace(0, 1.55 * math.pi, 26); o.boru(np.concatenate([[KANCA + d * .62], KANCA + d * .16 + np.stack([.13 * np.sin(q), 0 * q, 0 * q], 1) + np.outer(.13 * np.cos(q), d)]), .036, "pirinc", 12); civata(o, KANCA + d * .72, -d, .12, "pirinc")
        # kubbe: taban halkası, kaburgalar, ara halka, ön pencere
        o.donel([(4.4, 12.6), (4.4, 11.3), (4.5, 11.2), (5.9, 11.2), (6.0, 11.3), (6.0, 12.6)], "boyali", 144, A); prof = [(5.2, 11.6), (8., 11.45), (11., 10.8), (14., 9.55), (16.6, 7.95), (19.2, 6.25)]; px, pr = np.array(prof).T; xs = np.linspace(5.2, 19.2, 26); rs = np.interp(xs, px, pr); rs = np.convolve(np.pad(rs, 2, "edge"), np.ones(5) / 5, "valid"); rs[0], rs[-1] = pr[0], pr[-1]
        for k in range(12):
            a = (k + .5) / 12 * TAU; e = np.array([0, math.cos(a), math.sin(a)]); P = A + np.stack([xs, 0 * xs, 0 * xs], 1) + np.outer(rs, e); kiris(o, P, .24, .34, "boyali", A.copy()); t = np.cross((1, 0, 0), e)
            for s in (-1, 1): kiris(o, P + t * s * .27 + e * .12, .05, .12, "lastik", A.copy())
            for j in range(2, 25, 3): n = birim(np.cross(np.cross(P[min(j + 1, 25)] - P[j - 1], e), P[min(j + 1, 25)] - P[j - 1])); civata(o, P[j] - n * np.sign(np.dot(n, e)) * .34, -n * np.sign(np.dot(n, e)), .075)
            if k % 2 == 0:
                for m, rr in enumerate((.065, .05, .04)): o.boru(P[:-1] - e * (.40 + .02 * m) + t * (.09 - .10 * m) + np.stack([0 * xs[:-1], .03 * np.sin(xs[:-1] * 1.3 + m), .03 * np.cos(xs[:-1] * 1.1 + k)], 1), rr, "kablo", 8)
                for j in (4, 10, 16, 22): o.kutu(P[j] - e * .42, (.16, .44, .13), "celik", np.array([(1, 0, 0), t, e]), .02)
        o.donel([(12.3, 10.6), (12.3, 10.05), (12.4, 9.95), (12.9, 9.8), (13.0, 9.85), (13., 10.4)], "boyali", 144, A)
        o.donel([(18.5, 7.3), (18.5, 6.15), (18.62, 6.0), (19.0, 5.92), (19.1, 5.85), (19.7, 5.85), (19.7, 7.3)], "boyali", 160, A); o.donel([(18.98, 6.0), (18.92, 5.86), (18.95, 5.70), (19.15, 5.66)], "lastik", 160, A); o.donel([(18.49, 6.52), (18.48, 6.50), (18.48, 6.42), (18.49, 6.40)], "firuze", 160, A)
        for k in range(36): a = k / 36 * TAU; civata(o, A + np.array([18.5, 6.80 * math.cos(a), 6.80 * math.sin(a)]), (-1, 0, 0), .11)
        o.donel([(6.02, 11.9), (6.1, 11.75), (6.1, 11.6), (6.02, 11.45)], "serit", 144, A)
        # tutamak: kumaş sarılı boru
        q = np.linspace(-.62, .62, 30); P = np.stack([np.full_like(q, 2.15), AY + 4.35 * np.cos(q + math.pi), 4.35 * np.sin(q + math.pi)], 1); o.boru(P, .17, "kumas", 20); [o.boru([P[i], P[i] + np.array([.6, 0, 0])], .13, "celik", 14) for i in (0, 14, -1)]
        self.ekle(o, "Kubbe")
        c = Orgu(42); xc = np.linspace(5.2, 19.2, 26); c.donel(np.stack([xc, rs + .12], 1), "cam", 144, A); c.donel([(19.3, 5.95), (19.3, .001)], "cam", 96, A); self.ekle(c, "Camlar").visible_shadow = False
        # ekran
        E = Orgu(43); self.eR = C.don((0, 0, 1), .34) @ C.don((0, 1, 0), -.16); ec = np.array([14.6, -6.05, -1.40]); self.eR3 = self.eR; ax = [self.eR @ v for v in ((1., 0, 0), (0, 1., 0), (0, 0, 1.))]; E.kutu(ec + ax[0] * .16, (.30, 2.95, 1.22), "koyu", np.array(ax), .06); E.kutu(ec + ax[0] * .42, (.24, 1.6, .7), "celik", np.array(ax), .05)
        for y in (-1.36, 1.36):
            for z in (-.50, .50): civata(E, ec + ax[1] * y + ax[2] * z, -ax[0], .05)
        E.boru([ec + ax[0] * .5, ec + ax[0] * 1.0 - ax[2] * .3, np.array([15.2, -8.6, -3.4]), np.array([14.6, -9.9, -4.4])], .11, "celik", 14); [E.kure(p, .19, "celik", 20, 12) for p in (ec + ax[0] * 1.0 - ax[2] * .3, np.array([15.2, -8.6, -3.4]))]; E.boru([ec + ax[0] * .5 - ax[1] * .5, ec + ax[0] * 1.3 - ax[1] * .7 - ax[2] * .9, np.array([15.6, -8.2, -4.1]), np.array([14.4, -9.8, -4.9])], .05, "kablo", 8); self.ekle(E, "Ekran kasası")
        me = bpy.data.meshes.new("Ekran"); q = [ec - ax[0] * .003 + ax[1] * y + ax[2] * z for y, z in ((1.24, -.475), (-1.24, -.475), (-1.24, .475), (1.24, .475))]; me.from_pydata([tuple(v) for v in q], [], [(0, 1, 2, 3)]); uv = me.uv_layers.new(); [setattr(uv.data[i], "uv", v) for i, v in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(self.MT["ekran"]); x = bpy.data.objects.new("Ekran", me); self.kol.objects.link(x); x.parent = self.kok
        # boncuk
        B = Orgu(44); r = .170; th = np.linspace(-math.pi / 2, math.pi / 2, 26); prof = [(.043 * math.copysign(abs(math.sin(a)) ** .75, a), r - .040 + .040 * abs(math.cos(a)) ** .8) for a in th]; prof = [(-.048, .001), (-.047, .08)] + prof + [(.047, .08), (.048, .001)]; B.donel(prof, "kobalt", 96)
        for s in (-1, 1):
            for r1, h0, h1, m in ((.112, .044, .058, "opak"), (.073, .054, .068, "acik"), (.036, .064, .078, "goz")): a = np.linspace(0, math.pi / 2, 12); B.donel([(s * (h0 + (h1 - h0) * math.sin(q)), r1 * math.cos(q) + .0005) for q in a][::s], m, 72, (0, .003 * s, -.004))
        for z, rr in ((.178, .030),): q = np.linspace(0, TAU, 33); B.boru(np.stack([.0 * q, rr * np.cos(q), z + rr * np.sin(q)], 1), .009, "pirinc", 10, False)
        B.donel([(-.012, .030), (.0, .036), (.012, .030)], "pirinc", 32, (0, 0, .150), (0, 0, 1)); B.kure((0, 0, .236), .030, "tur", 28, 18, (1, 1, .86)); V = np.concatenate(B.V); rn = np.random.default_rng(8); q = np.arctan2(V[:, 2], V[:, 1]); buz = 1 + .012 * np.sin(q * 2 + .5) + .008 * np.sin(q * 3 + 2); m = np.abs(V[:, 0]) < .1; i = 0
        for k, v in enumerate(B.V): n = len(v); s = buz[i:i + n]; i += n; B.V[k] = np.stack([v[:, 0], v[:, 1] * s, v[:, 2] * s], 1) if np.abs(v[:, 2]).max() < .172 else v
        self.disa(B); self.boncuk = self.ekle(B, "Nazar boncuğu", 2)
        self.ip = []
        for k in range(3):
            cu = bpy.data.curves.new(f"İp {k}", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .0082; cu.bevel_resolution = 2; cu.materials.append(self.MT["ip_k" if k == 0 else "ip_b"]); sp = cu.splines.new("POLY"); sp.points.add(1199); x = bpy.data.objects.new(f"İp {k}", cu); self.kol.objects.link(x); x.parent = self.kok; self.ip.append(x)
        # çay damlası
        me = bpy.data.meshes.new("Damla"); me.from_pydata([tuple(v) for v in KURE_V], [], KURE_F); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(self.MT["cay"]); self.damla = bpy.data.objects.new("Damla", me); self.kol.objects.link(self.damla); self.damla.parent = self.kok; self.damla.visible_shadow = False
        D = Orgu(45); rr = np.random.default_rng(12); self.dam2 = []
        for i in range(16): D2 = Orgu(300 + i); D2.kure((0, 0, 0), float(rr.choice([.03, .045, .07, .10])), "cay", 40, 24); x = self.ekle(D2, f"Damlacık {i}", 3); x.visible_shadow = False; self.dam2.append((x, np.array([rr.uniform(3.4, 12.5), rr.uniform(-4.6, .8), rr.uniform(-1.4, 1.5)]), rr.normal(0, .035, 3)))
        # çay bardağı ve kaşık
        g = Orgu(46); dis = [(0, .001), (0, .20), (.012, .222), (.05, .232), (.10, .225), (.16, .190), (.26, .172), (.36, .180), (.50, .215), (.62, .250), (.72, .272), (.80, .280), (.86, .282)]; ic = [(.868, .279), (.862, .270), (.80, .266), (.72, .258), (.62, .236), (.50, .201), (.36, .166), (.26, .157), (.18, .168), (.12, .180), (.09, .170), (.085, .001)]
        def yumusat(p, n=90): p = np.array(p); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; q = np.linspace(0, s[-1], n); return np.stack([np.interp(q, s, p[:, 0]), np.interp(q, s, p[:, 1])], 1)
        k = yumusat(dis + ic, 150); k2 = k.copy(); [k2.__setitem__(slice(1, -1), .25 * k2[:-2] + .5 * k2[1:-1] + .25 * k2[2:]) for _ in range(6)]; k2[0], k2[-1] = k[0], k[-1]; g.donel(k2 - [.43, 0], "bardak", 96); self.disa(g); g.donel([(.395, .2835), (.422, .2845), (.425, .2835)], "yaldiz", 96); g.donel([(.300, .2835), (.306, .284), (.312, .2838)], "yaldiz", 96); self.bardak = self.ekle(g, "Çay bardağı", 4); self.bardak.visible_shadow = False
        ks = Orgu(47); u = np.linspace(0, 1, 40); ks.boru(np.stack([.95 * u, 0 * u, .05 * np.sin(u * 3.)], 1), np.interp(u, [0, .1, .7, 1], [.030, .022, .013, .016]), "celik", 14); q, w = np.meshgrid(np.linspace(0, 1, 13), np.arange(40) * TAU / 40, indexing="ij"); kx, ky = 1.055 + .135 * q * np.cos(w), .088 * q * np.sin(w) * (1 - .12 * np.cos(w)); kf = [(a * 40 + b, a * 40 + (b + 1) % 40, (a + 1) * 40 + (b + 1) % 40, (a + 1) * 40 + b) for a in range(12) for b in range(40)]; [ks.ekle(np.stack([kx, ky, .012 - .040 * (1 - q * q) + e], -1).reshape(-1, 3), kf if e else [f[::-1] for f in kf], "celik") for e in (0, .007)]; self.kasik = self.ekle(ks, "Kaşık", 5)
        # kâğıt ve bant
        self.kagit = bpy.data.objects.new("Not", bpy.data.meshes.new("Not")); n = 24; G = [(i / n, j / n) for i in range(n + 1) for j in range(n + 1)]; self.kg = np.array(G); me = self.kagit.data; me.from_pydata([(a, b, 0) for a, b in G], [], [(i * (n + 1) + j, (i + 1) * (n + 1) + j, (i + 1) * (n + 1) + j + 1, i * (n + 1) + j + 1) for i in range(n) for j in range(n)]); uv = me.uv_layers.new()
        for p in me.polygons:
            for l in p.loop_indices: uv.data[l].uv = G[me.loops[l].vertex_index]
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.materials.append(self.MT["kagit"]); self.kol.objects.link(self.kagit); self.kagit.parent = self.kok
        T = Orgu(48)
        for y, z, a in ((2.36 + .02, .375, .06), (2.36 + .27, -.372, -.10)): e = np.array([(1, 0, 0), (0, math.cos(a), math.sin(a)), (0, -math.sin(a), math.cos(a))]); T.kutu((2.6215, y, z), (.004, .34, .13), "bant", e, .001)
        self.bant = self.ekle(T, "Bant", 1)
        # havadaki toz
        Z = Orgu(49); self.toz0 = np.stack([rr.uniform(.3, 13, 420), rr.uniform(-6, 3, 420), rr.uniform(-2.4, 2.4, 420)], 1); self.tozr = rr.uniform(.0035, .010, 420); self.tozv = rr.normal(0, .03, (420, 3)); kv, kf = _kure(4); self.kv = kv; [Z.ekle(kv * a + p, kf, "toz") for p, a in zip(self.toz0, self.tozr)]; self.toz = self.ekle(Z, "Toz", 1); self.toz.visible_shadow = False

    def kur(self, s):
        t = s["t"]; R = np.asarray(s["R"], float); self.kok.matrix_world = Matrix([[*map(float, R[i]), 0.] for i in range(3)] + [[0, 0, 0, 1]]); yer = lambda o, p, Q=np.eye(3): setattr(o, "matrix_local", Matrix([[*map(float, Q[i]), float(p[i])] for i in range(3)] + [[0, 0, 0, 1]])); h = C.birim(s["h"]); cek = s["ad"] == "j"
        p, Q, ip = boncuk(s); yer(self.boncuk, p, Q); u = np.linspace(0, 1, 1200); P = np.stack([np.interp(u, np.linspace(0, 1, len(ip)), ip[:, i]) for i in range(3)], 1); T = birim(np.gradient(P, axis=0)); a = birim(np.cross(T, (.3, 1., .1))); b = np.cross(T, a)
        for k, x in enumerate(self.ip): f = u * 92 * TAU / 3 + k * TAU / 3; q = P + .0082 * (np.cos(f)[:, None] * a + np.sin(f)[:, None] * b); x.data.splines[0].points.foreach_set("co", np.concatenate([q, np.ones((1200, 1))], 1).astype(np.float32).ravel()); x.data.update_tag()
        self.damla.data.vertices.foreach_set("co", damla(s).astype(np.float32).ravel()); self.damla.data.update()
        ak = .5 * .22 * max(t - 2.8, 0.) ** 2 if cek else 0.
        for i, (x, q, v) in enumerate(self.dam2): d = q + v * t + h * ak * (1 + .06 * i); yer(x, d); x.hide_render = bool(d[0] > 18.9); e = 1 + (.10 * max(t - 2.5, 0) ** 1.4 if cek else .04 * math.sin(t * 3 + i)); F = np.stack([h, C.birim(np.cross(Z3, h)), np.cross(h, C.birim(np.cross(Z3, h)))], 1); yer(x, d, F @ np.diag([e, e ** -.5, e ** -.5]) @ F.T)
        gb = np.array([11.4, .15, -.62]) if not cek else np.array([7.2, -2.55, .72]); yer(self.bardak, gb + np.array([.02, -.015, .012]) * t + h * ak * .8, C.don((.2, .6, .4), .5 + t * .13) @ C.don((0, 1, 0), -1.25)); yer(self.kasik, (np.array([12.2, -.9, .55]) if not cek else np.array([8.4, .15, .25])) + np.array([.0, .02, -.01]) * t + h * ak * .7, C.don((.7, .1, .6), 1.1 + t * .17)); self.bardak.hide_render = self.kasik.hide_render = cek and ak > 9.
        kp, KR, kv = kagit(s); g = self.kg; x = (g[:, 0] - .5) * .95; y = (g[:, 1] - .5) * .75; bz = kv * (.30 * (g[:, 0] - .5) ** 2 * 4 * .5 + .10 * np.sin(g[:, 1] * 5 + g[:, 0] * 3)) * .55; bz -= bz.min(); self.kagit.data.vertices.foreach_set("co", np.stack([x, y, bz], 1).astype(np.float32).ravel()); self.kagit.data.update(); yer(self.kagit, kp, KR); self.bant.hide_render = cek
        tz = self.toz0 + self.tozv * t + h * (ak * np.linspace(.7, 1.6, 420))[:, None]; tz[:, 0] = np.where(tz[:, 0] > 18.8, -50, tz[:, 0]); uz = np.linalg.norm(tz - R.T @ np.asarray(s["kam"]), axis=1); rt = np.minimum(self.tozr * .6, uz * np.linspace(.35, 1.25, 420) * 36 / (1600 * s["mm"])) * np.clip(uz - .4, 0, 1)      # toz hiç bir iki pikselden büyük görünmez
        self.toz.data.vertices.foreach_set("co", (np.repeat(tz, len(self.kv), 0) + np.tile(self.kv, (420, 1)) * np.repeat(rt, len(self.kv))[:, None]).astype(np.float32).ravel()); self.toz.data.update()
        e = self.MT["ekran"].node_tree.nodes["Ekran"]; eski = e.image; e.image = resim("saat", saat_resmi(*saat(s))); eski and bpy.data.images.remove(eski)
        al = (.5 + .5 * math.sin(t * TAU / 1.15)) ** 3 if cek else 0.; titrek = 1. if not cek else (.35 + .65 * (math.sin(t * 31) * math.sin(t * 11.3) > -.3)) * (1 - .6 * C.yay((t - 7) / 4)); self.alarm.data.energy = 2600 * al; self.lamba.data.energy = s.get("lamba", 26.) * titrek; self.MT["serit"].node_tree.nodes["Güç"].outputs[0].default_value = s.get("serit", 1.3) * titrek; self.MT["ekran"].node_tree.nodes["Güç"].outputs[0].default_value = 1.6 * (1. if titrek > .5 else .5)
        self.sc.world.node_tree.nodes["Kırılma"].outputs[0].default_value = s.get("kirilma", 1.4); sahne.kamera(self.cam, s["kam"], s["ax"], s["mm"], s["odak"], s["fstop"]); self.cam.data.dof.aperture_blades = 9; self.cam.data.clip_start = .02

    def cek(self, s, W, H, spp, tohum=0, dosya="/tmp/_k.exr", kutu=None):
        if self.son != s["ad"]:
            import cek as K; orta = C.durum(s["ad"], C.SURE[s["ad"]] * .55); self.sc.cycles.use_denoising = True; self.sc.world.cycles.sample_map_resolution = 2048; sahne.harita(self.sc, K.cevre(orta, 3072 if W > 1000 else 1536), s["isik"], s["yansi"]); self.son = s["ad"]
        self.kur(s)
        if kutu: x0, y0, x1, y1 = kutu; g, (x, y) = sahne.cek(self.sc, W, H, spp, dosya, (x0 / W, x1 / W, 1 - y1 / H, 1 - y0 / H), tohum); return g, (x, y, x + g.shape[1], y + g.shape[0])
        return sahne.cek(self.sc, W, H, spp, dosya, None, tohum)[0]


Z3 = np.array([0., 0., 1.])
