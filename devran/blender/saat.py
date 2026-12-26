"""İki saat: GEMİ ve EV. Pirinç çerçeveli, emaye kadranlı iki duvar saati, akrep ve yelkovan olmadan; kollar kurguda çizilir (kurgu/saatler.py), çünkü evdeki saat gittikçe hızlanıp bir ışık halkasına dönüşür.

python saat.py --cikti klasor [--en 2112] [--spp 48]
"""
import argparse, math, os, sys, time
YER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, YER)
import bpy, numpy as np
from mathutils import Matrix
from PIL import Image, ImageDraw, ImageFont
import malzeme, sahne
from orgu import Orgu
MM, KAM, HED = 50., np.array([-.10, -2.34, .06]), np.array([.02, 0., -.005]); SAATLER = dict(gemi=(-.40, 0., 0.), ev=(.40, 0., 0.)); YC = .29; ZK = -.034      # kadran yarıçapı, kadran düzleminin derinliği (y)
YT = os.path.join(YER, "..", "kurgu", "yazitipi")


def kadran(ad, n=2048):
    """Emaye kadran: taksimat, rakamlar, ince çatlaklar ve yıl penceresi."""
    f = lambda y, p: ImageFont.truetype(f"{YT}/{y}.ttf", int(p * n)); koyu = (24, 23, 22); im = Image.new("RGB", (n * 2, n * 2), (236, 228, 208)); d = ImageDraw.Draw(im); c = n; R = n * .985
    for i in range(60):
        a = math.radians(i * 6 - 90); b = i % 5 == 0; r0, r1, w = (R * .885, R * .955, 17) if b else (R * .925, R * .955, 6); d.line([(c + r0 * math.cos(a), c + r0 * math.sin(a)), (c + r1 * math.cos(a), c + r1 * math.sin(a))], fill=koyu, width=int(w * n / 1024))
    for r, w in ((.968, 4), (.912, 0)):
        if w: d.ellipse([c - R * r, c - R * r, c + R * r, c + R * r], outline=koyu, width=int(w * n / 1024))
    for i in range(1, 13): a = math.radians(i * 30 - 90); d.text((c + R * .745 * math.cos(a), c + R * .745 * math.sin(a)), str(i), font=f("marcellus", .150), fill=koyu, anchor="mm")
    k = "marcellus-ek" if ad == "GEMİ" else "marcellus"; x = c; parca = [(h, "marcellus-ek" if h in "İ" else "marcellus") for h in ad]; F = {y: f(y, .098) for y in ("marcellus", "marcellus-ek")}; ara = .030 * n; G = sum(F[y].getlength(h) for h, y in parca) + ara * (len(parca) - 1); x = c - G / 2
    for h, y in parca: d.text((x, c - R * .335), h, font=F[y], fill=koyu, anchor="ls"); x += F[y].getlength(h) + ara
    im = im.resize((n, n), Image.LANCZOS); a = np.asarray(im, np.float32) / 255; r = np.random.default_rng(len(ad)); g = np.zeros((n, n), np.float32)
    import cv2
    for o in range(6): m = 4 * 2 ** o; g += cv2.resize(r.normal(0, 1, (m, m)).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC) * .55 ** o
    a = a * (1 + .022 * g[..., None]); yy, xx = np.mgrid[0:n, 0:n]; q = np.hypot(xx - n / 2, yy - n / 2) / (n / 2); a *= (1 - .16 * np.clip((q - .55) / .45, 0, 1)[..., None] ** 2 * np.float32([.7, 1., 1.5])); return np.clip(a, 0, 1) ** 2.2


def doku(a, ad): h, w = a.shape[:2]; im = bpy.data.images.new(ad, w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = "Linear Rec.709"; b = np.ones((h, w, 4), np.float32); b[..., :3] = a[::-1]; im.pixels.foreach_set(b.ravel()); im.update(); im.pack(); return im


def kur():
    sc, cam = sahne.temiz(); sahne.katmanli(sc); k = bpy.data.collections.new("Saatler"); sc.collection.children.link(k); B = malzeme.boya; m0 = lambda ad, yol: B(ad, *yol)
    gok = np.zeros((128, 256, 3), np.float32); yy, xx = np.mgrid[0:128, 0:256]; gok += np.float32([.010, .013, .018]); al = lambda x0, y0, sx, sy: np.exp(-((xx - x0) / sx) ** 4 - ((yy - y0) / sy) ** 4)[..., None]
    gok += al(22, 46, 13, 9) * np.float32([9., 6.6, 4.2]); gok += al(70, 40, 6, 22) * np.float32([1.6, 2.1, 2.9]); gok += al(236, 58, 22, 4) * np.float32([5., 3.0, 1.5]); sahne.harita(sc, gok, 1., 1.25)
    MT = dict(duvar=B("Duvar", (.060, .066, .070), .48, kir=.45, asinma=.35, kabarti=.004, olcek=3.), levha=B("Levha", (.018, .075, .078), .42, kir=.35, asinma=.5, olcek=3.), pirinc=B("Pirinç", (.62, .40, .16), .24, metal=1., oyna=.12, kir=.35, asinma=.25, olcek=4.), celik=B("Çelik", (.34, .34, .35), .28, metal=1., kir=.3, asinma=.3, olcek=4.), govde=B("Gövde", (.030, .032, .034), .35, metal=.4, asinma=.5, olcek=4.))
    o = Orgu(8); o.kapla(lambda u, v: (np.stack([u, np.full_like(u, .012), v], 1), np.tile([[0, -1., 0]], (len(u), 1))), -2.2, 2.2, -1.1, 1.1, 1, 1, "duvar", .42, 1.5, .006, (.006, .014), .004); o.kutu((0, .001, 0), (1.62, .024, .80), "levha", None, .010)
    for x in (-.785, .785):
        for z in (-.375, .375): o.donel([(0, .001), (0, .011), (.006, .0095), (.0085, .001)], "celik", 24, (x, -.011, z), (0, -1, 0))
    for ad, (x, _, z) in SAATLER.items(): m = "celik" if ad == "gemi" else "pirinc"; R = YC; o.donel([(0, R + .052), (.030, R + .054), (.050, R + .047), (.062, R + .034), (.064, R + .022), (.060, R + .013), (.048, R + .006), (.030, R + .002), (.018, R)], m, 160, (x, -.010, z), (0, -1, 0)); o.donel([(.0, R + .058), (.014, R + .058), (.018, R + .052)], "govde", 160, (x, -.010, z), (0, -1, 0))
    n = o.nesne("Pano", MT, k, 40.)
    for ad, (x, _, z) in SAATLER.items():
        im = doku(kadran("GEMİ" if ad == "gemi" else "EV"), "Kadran " + ad); m, nt, N = malzeme.yeni("Emaye " + ad); t = N("ShaderNodeTexImage"); t.image = im; t.interpolation = "Cubic"; g = N("ShaderNodeTexNoise", {"Scale": 7., "Detail": 5.}).outputs["Fac"]; p = N("ShaderNodeBsdfPrincipled", {"Base Color": t.outputs[0], "Roughness": .26, "Coat Weight": .55, "Coat Roughness": .05, "Specular IOR Level": .5}); u = N("ShaderNodeBump", {"Strength": .05, "Distance": .004, "Height": g}); nt.links.new(u.outputs[0], p.inputs["Normal"]); nt.links.new(p.outputs[0], N("ShaderNodeOutputMaterial").inputs[0])
        n_ = 96; a = np.linspace(0, 2 * math.pi, n_, endpoint=False); V = np.concatenate([[[x, ZK, z]], np.stack([x + (YC + .003) * np.cos(a), np.full(n_, ZK), z + (YC + .003) * np.sin(a)], 1)]); F = [(0, 1 + i, 1 + (i + 1) % n_) for i in range(n_)]; me = bpy.data.meshes.new("Kadran"); me.from_pydata(V.tolist(), [], F); me.materials.append(m); uv = me.uv_layers.new(name="uv"); co = np.array([V[l.vertex_index] for l in me.loops]); uv.data.foreach_set("uv", np.stack([(co[:, 0] - x) / (2 * YC) + .5, (co[:, 2] - z) / (2 * YC) + .5], 1).astype(np.float32).ravel()); q = bpy.data.objects.new("Kadran " + ad, me); k.objects.link(q)
    for ad, yer, boy, renk, guc in (("Delik", (-1.3, -1.35, .95), (.9, .30), (1., .74, .46), 34.), ("Karşı", (1.7, -1.1, -.4), (.25, 1.0), (.50, .70, 1.), 5.)):
        l = bpy.data.lights.new(ad, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = boy; l.color = renk; l.energy = guc; w = bpy.data.objects.new(ad, l); k.objects.link(w); w.visible_camera = False; z = np.array(yer) / np.linalg.norm(yer); x = np.cross((0, 0, 1.), z); x /= np.linalg.norm(x); y = np.cross(z, x); w.matrix_world = Matrix([[float(v) for v in (x[i], y[i], z[i], yer[i])] for i in range(3)] + [[0, 0, 0, 1]])
    f = HED - KAM; f /= np.linalg.norm(f); s = np.cross(f, (0, 0, 1.)); s /= np.linalg.norm(s); u = np.cross(s, f); sahne.kamera(cam, KAM, [s, u, f], MM); return sc, np.array([s, u, f])


def izdus(p, W, H):
    """Dünya noktası -> piksel (kurgu, kolları kadran düzlemine bununla oturtur)."""
    f = HED - KAM; f /= np.linalg.norm(f); s = np.cross(f, (0, 0, 1.)); s /= np.linalg.norm(s); u = np.cross(s, f); q = (np.asarray(p, float) - KAM) @ np.array([s, u, f]).T; k = W / 2 * MM / 18; return np.stack([W / 2 + q[..., 0] / q[..., 2] * k, H / 2 - q[..., 1] / q[..., 2] * k], -1)


def main():
    a = argparse.ArgumentParser(); a.add_argument("--cikti", required=True); a.add_argument("--en", type=int, default=2112); a.add_argument("--spp", type=int, default=48); A = a.parse_args(); A.cikti = os.path.abspath(A.cikti); os.makedirs(A.cikti, exist_ok=True); W, H = A.en, round(A.en * 804 / 1920); t = time.time(); sc, _ = kur(); print("kuruldu", round(time.time() - t, 1), flush=True); g, _, _, _ = sahne.cek_kat(sc, W, H, A.spp, f"/tmp/_saat{os.getpid()}.exr", None, 1); np.savez(f"{A.cikti}/saat.npz", g=g.astype(np.float16)); print("SAAT", round(time.time() - t, 1), flush=True)


if __name__ == "__main__": main()
