"""Çekimleri kare kare üretir: blender -b --factory-startup -P cek.py -- c1,c2 --olcek 1 --adim 1 --cikti klasor

Arka plan (kara delik) Zifir motoruyla, gemi Cycles ile aynı kameradan çekilir. Geminin ışığı, o karede
bulunduğu noktadan hesaplanan 360 derecelik Zifir haritasıdır. İki katman ayrı dosyalarda (npy, npz) saklanır; yarıda kalan çekim aynı komutla sürer.
"""
import bpy, sys, os, math, time, argparse
import numpy as np
from mathutils import Matrix, Vector
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [YER, os.path.join(YER, "..", "motor")]
import gemi, kask, zifir as Z, gokyuzu, cekimler as C

ap = argparse.ArgumentParser(); ap.add_argument("cekim"); ap.add_argument("--olcek", type=float, default=1.); ap.add_argument("--adim", type=int, default=1); ap.add_argument("--cikti", default="/tmp/yelkovan")
ap.add_argument("--spp", type=int, default=2); ap.add_argument("--ek", type=int, default=4); ap.add_argument("--oran", type=float, default=.75); ap.add_argument("--gspp", type=int, default=16); ap.add_argument("--kareler", default=""); ap.add_argument("--faz", default="0/1"); ap.add_argument("--yaz", default="")
ap.add_argument("--arka", action="store_true", help="yalnızca kara delik arka planını çek (gemi katmanı komşu karelerden kurulacak ara kareler için)")
A = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])
W, H = int(C.GENISLIK * A.olcek) // 2 * 2, int(C.YUKSEKLIK * A.olcek) // 2 * 2


def sahne_kur():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; root, coll, MT = gemi.build()
    w = bpy.data.worlds.new("Zifir ışığı"); sc.world = w; nt = w.node_tree
    if nt is None: w.use_nodes = True; nt = w.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None) or nt.nodes.new("ShaderNodeBackground"); out = next((n for n in nt.nodes if n.type == "OUTPUT_WORLD"), None) or nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(bg.outputs[0], out.inputs[0]); e = nt.nodes.new("ShaderNodeTexEnvironment"); e.name = "Harita"; nt.links.new(e.outputs[0], bg.inputs[0]); bg.name = "Güç"
    # gövdeyi aydınlatan güç ile aynada görünen parlaklık ayrı ayarlanır
    N = gemi.NT(nt); a, b = N("ShaderNodeValue"), N("ShaderNodeValue"); a.name, b.name = "Işık", "Yansı"; lp = N("ShaderNodeLightPath").outputs["Is Glossy Ray"]; nt.links.new(N.math("ADD", a.outputs[0], N.math("MULTIPLY", lp, N.math("SUBTRACT", b.outputs[0], a.outputs[0]))), bg.inputs[1])
    gemi_ic, _ = kask.build(); gemi_ic.name = "Kask"
    sc.render.engine = "CYCLES"; c = sc.cycles; c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "FAST"
    c.max_bounces = 4; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transparent_max_bounces = 16; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.sample_clamp_direct = 30
    sc.render.film_transparent = True; sc.render.use_persistent_data = True; sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.color_depth = "16"; sc.render.image_settings.exr_codec = "DWAA"
    cam = bpy.data.objects.new("Kamera", bpy.data.cameras.new("Kamera")); cam.data.sensor_width = 36; cam.data.clip_start = .1; cam.data.clip_end = 1e5; sc.collection.objects.link(cam); sc.camera = cam; root.rotation_mode = "QUATERNION"
    # ışık izi (4. çekim)
    cu = bpy.data.curves.new("İz", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 1.0; sp = cu.splines.new("POLY"); sp.points.add(59); m, mt = gemi.nodes("İz"); N = gemi.NT(mt)
    k = N.math("POWER", N("ShaderNodeSeparateXYZ", {"Vector": N("ShaderNodeTexCoord").outputs["UV"]}).outputs[0], 1.7); em = N("ShaderNodeEmission", {"Color": (.62, .88, 1, 1), "Strength": 1.6}); em.name = "E"; x = N("ShaderNodeMixShader", {0: k}); mt.links.new(N("ShaderNodeBsdfTransparent").outputs[0], x.inputs[1]); mt.links.new(em.outputs[0], x.inputs[2]); mt.links.new(x.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); cu.materials.append(m)
    o = bpy.data.objects.new("İz", cu); sc.collection.objects.link(o); o.hide_render = True
    return sc, root, cam, MT


def harita_koy(sc, a):
    e = sc.world.node_tree.nodes["Harita"]; h, w = a.shape[:2]; eski = e.image; im = bpy.data.images.new("harita", w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = "Linear Rec.709"
    b = np.ones((h, w, 4), np.float32); b[..., :3] = a[::-1, :, :3]; im.pixels.foreach_set(b.ravel()); im.update(); e.image = im
    if eski: bpy.data.images.remove(eski)


def dolgu(a, renk, yon):
    """Haritaya, 'yon' tarafından gelen geniş ve yumuşak bir dolgu ışığı ekler (ızgara sahnesinde gövde okunsun diye)."""
    h, w = a.shape[:2]; ph = -((np.arange(w) + .5) / w - .5) * 2 * np.pi; th = (.5 - (np.arange(h) + .5) / h)[:, None] * np.pi; u = np.asarray(yon, float) / np.linalg.norm(yon)
    k = np.cos(th) * (np.cos(ph) * u[0] + np.sin(ph) * u[1]) + np.sin(th) * u[2]; return a[..., :3] + (.12 + np.clip(k, 0, 1)[..., None] ** 2).astype(np.float32) * np.float32(renk)


def kur(sc, root, cam, MT, s, onceki):
    ax = s["ax"]; M = Matrix([[ax[0][i], ax[1][i], -ax[2][i], float(s["kam"][i])] for i in range(3)] + [[0, 0, 0, 1]]); cam.matrix_world = M; cam.data.lens = s["mm"]
    R = Matrix([list(map(float, r)) for r in s["R"]]); root.rotation_quaternion = R.to_quaternion(); root.location = [float(x) for x in s["gemi"]]
    n = sc.world.node_tree.nodes; n["Işık"].outputs[0].default_value = s["isik"]; n["Yansı"].outputs[0].default_value = s.get("yansi", s["isik"]); ic = bool(s.get("ic"))
    for ad, gizli in (("Yelkovan", ic), ("Kask", not ic)): bpy.data.collections[ad].hide_render = gizli
    cam.data.clip_start = .02 if ic else .1; cam.data.dof.use_dof = "fstop" in s
    if "fstop" in s: cam.data.dof.focus_distance = s["odak"]; cam.data.dof.aperture_fstop = s["fstop"]; cam.data.dof.aperture_blades = 7
    MT["isik_beyaz"].node_tree.nodes["E"].inputs[1].default_value = 900 * s["cak"] * s.get("cakk", 1.); MT["alev"].node_tree.nodes["Güç"].outputs[0].default_value = s["guc"]; MT["motor_isik"].node_tree.nodes["E"].inputs[1].default_value = 4.4 * s["guc"]
    iz = bpy.data.objects["İz"]; iz.hide_render = "iz" not in s
    if "iz" in s:
        p = iz.data.splines[0].points
        for i, x in enumerate(s["iz"]): p[i].co = (*map(float, x), 1); p[i].radius = .30 * (i / 59) ** .9 + .035
        bpy.data.materials["İz"].node_tree.nodes["E"].inputs[1].default_value = 1.35 * s["izguc"]


def sinir(sc, cam, root, s):
    """Geminin ekrandaki kutusu: yalnızca orası Cycles'a gider."""
    if s.get("ic"): return 0., 1., 0., 1.
    ax, tx = s["ax"], s["tanx"]; ty = tx * H / W; P = []
    for x in (-26., -9., 18.2):
        for y in (-10.3, 10.3):
            for z in (-1.7, 4.2):
                if x < -20: y2, z2 = y * .15, z * .4
                else: y2, z2 = y, z
                P.append(np.asarray(s["R"]) @ np.array([x, y2, z2]) + np.asarray(s["gemi"], float) - np.asarray(s["kam"], float))
    if "iz" in s: P += [np.asarray(p, float) - np.asarray(s["kam"], float) for p in s["iz"]]
    X = []
    for p in P:
        d = ax @ p
        if d[2] < 1.: return 0., 1., 0., 1.
        X.append((.5 + .5 * d[0] / d[2] / tx, .5 + .5 * d[1] / d[2] / ty))
    X = np.array(X); a, b = X.min(0) - .012, X.max(0) + .012; r = (max(0., a[0]), min(1., b[0]), max(0., a[1]), min(1., b[1]))
    return r if r[1] - r[0] > .004 and r[3] - r[2] > .004 else None


def main():
    gokyuzu.yukle(); sc, root, cam, MT = sahne_kur(); sc.render.resolution_x = W; sc.render.resolution_y = H; os.makedirs(A.cikti, exist_ok=True); fa, fb = map(int, A.faz.split("/")); say = 0
    for ad in A.cekim.split(","):
        n = int(round(C.SURE[ad] * C.FPS)); L = [int(x) for x in A.kareler.split(",")] if A.kareler else list(range(0, n, A.adim)); son = -99
        for f in L[fa::fb]:
            bz, bg = f"{A.cikti}/{ad}_{f:04d}_z.npy", f"{A.cikti}/{ad}_{f:04d}_g.npz"
            if os.path.exists(bz) and (A.arka or os.path.exists(bg)): continue
            t0 = time.time(); t = f / C.FPS; s = C.durum(ad, t); s1 = C.durum(ad, min(t + .5 / C.FPS, C.SURE[ad])); z = dict(C.DISK); z.update(s["zif"])
            if A.olcek > 1: z["stars"] = z.get("stars", 1.) * A.olcek ** 1.7; z["starpsf"] = Z.BASE["starpsf"] * A.olcek ** .8      # büyük karede yıldızlar küçülüp sönmesin
            B = np.zeros((H, W, 4), np.float32) if s.get("ic") else Z.render_hizli(W, H, s["G"], s["axG"].ravel(), oran=A.oran, pos1=s1["G"], ax1=s1["axG"].ravel(), spp=A.spp, adapt=A.ek, tanx=s["tanx"], seed=f + 1, time0=s["zaman"], time1=s1["zaman"], fall0=s["dus"], fall1=s1["dus"], **z); t1 = time.time()
            np.save(bz, B[..., :3].astype(np.float16))
            if A.arka: print(f"KARE {ad} {f}/{n} arka {t1 - t0:.1f}", flush=True); continue
            if s.get("gemisiz"): np.savez(bg, g=np.zeros((1, 1, 4), np.float16), yer=(0, 0)); print(f"KARE {ad} {f}/{n} zifir {t1 - t0:.1f}", flush=True); continue
            if f - son >= s["envher"] or f < son:
                ew = int(s.get("envw", 1024) * (max(1., A.olcek) if A.olcek > .6 else .5)); hr = Z.render(ew, ew // 2, s.get("Gisik", s["G"]), s["Rwb"].T.ravel(), proj=1, spp=s.get("envspp", 2), time0=s["zaman"], fall0=s["dus"], **dict(z, stars=0, grid=0, emis=C.DISK["emis"], dens=C.DISK["dens"])); harita_koy(sc, dolgu(hr, *s["dolgu"]) if "dolgu" in s else hr); son = f
            kur(sc, root, cam, MT, s, None); k = sinir(sc, cam, root, s); g = np.zeros((1, 1, 4), np.float16); yer = (0, 0)
            if k:
                sc.render.use_border = sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = k
                alan = (k[1] - k[0]) * (k[3] - k[2]); c = sc.cycles; c.samples = int(A.gspp * s.get("spp", 1.) * (3 if alan < .06 else 1.5 if alan < .2 else 1)); c.seed = f
                sc.render.filepath = f"{A.cikti}/_{ad}_{fa}.exr"; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(sc.render.filepath, check_existing=False); w, h = im.size; q = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(q); bpy.data.images.remove(im)
                g = q.reshape(h, w, 4)[::-1].astype(np.float16); yer = (int(k[0] * W + 1e-6), H - int(k[2] * H + 1e-6) - h)
            np.savez(bg, g=g, yer=yer); say += 1; print(f"KARE {ad} {f}/{n} zifir {t1 - t0:.1f} gemi {time.time() - t1:.1f}", flush=True)


if __name__ == "__main__": main()
