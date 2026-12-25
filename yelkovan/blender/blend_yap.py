"""Yelkovan.blend dosyasını üretir: blender -b --factory-startup -P blend_yap.py -- CIKTI.blend [harita genişliği]

Dosya hiçbir eklenti istemeden açılır. Kara delik, gemiyi saran 360 derecelik (yıldızlı, HDR) bir harita olarak dosyanın içindedir;
sahneyi hem aydınlatır hem arka planı olur. Üç sahne vardır: Yelkovan, Vizör, Uzay-zaman.
"""
import bpy, sys, os, math, time, tempfile
import numpy as np
from mathutils import Matrix, Vector
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [YER, os.path.join(YER, "..", "motor")]
import gemi, kask, zifir as Z, cekimler as C
ARG = sys.argv[sys.argv.index("--") + 1:]; CIKTI = os.path.abspath(ARG[0]); EN = int(ARG[1]) if len(ARG) > 1 else 8192
GECICI = tempfile.mkdtemp(prefix="yelkovan_")


def kure_harita(s, en, spp=2, ek=2):
    """Yıldızlı 360 derece harita: altı küp yüzü motorla çekilir, eşdikdörtgene çevrilir (Blender'ın düzeni)."""
    n = int(en / 4 * 1.12) // 4 * 4; E = np.eye(3); yuz = []; z = dict(C.DISK); z.update(s.get("zif", {})); R = np.asarray(s["Rwb"], float)
    for ek3 in range(3):
        for isr in (1, -1):
            f = isr * E[ek3]; u = E[2] if ek3 < 2 else E[0]; r = np.cross(f, u); A = Z.dondur(s["G"], R.T, np.array([r, u, f]), fall=s["dus"])      # yüzler tek yerel çerçeveden: ek yeri olmaz
            yuz.append((r, u, f, Z.render(n, n, s["G"], A, spp=spp, adapt=ek, tanx=1.02, time0=s["zaman"], fall0=s["dus"], **z)[..., :3])); print("yüz", len(yuz), flush=True)
    o = np.zeros((en // 2, en, 3), np.float32); ph = -((np.arange(en) + .5) / en - .5) * 2 * np.pi
    for a in range(0, en // 2, 256):
        th = (.5 - (np.arange(a, min(a + 256, en // 2)) + .5) / (en // 2)) * np.pi; c = np.cos(th)[:, None]; D = np.stack([c * np.cos(ph), c * np.sin(ph), np.repeat(np.sin(th)[:, None], en, 1)], -1); b = np.abs(D).argmax(-1); par = np.zeros((*b.shape, 3), np.float32)
        for k, (r, u, f, im) in enumerate(yuz):
            m = (b == k // 2) & ((D[..., k // 2] > 0) == (k % 2 == 0))
            if not m.any(): continue
            d = D[m]; w = d @ f; x = (d @ r / w / 1.02 + 1) * n / 2 - .5; y = (1 - d @ u / w / 1.02) * n / 2 - .5; i, j = np.clip(np.floor(x).astype(int), 0, n - 2), np.clip(np.floor(y).astype(int), 0, n - 2); p, q = (x - i)[:, None], (y - j)[:, None]
            par[m] = (im[j, i] * (1 - p) + im[j, i + 1] * p) * (1 - q) + (im[j + 1, i] * (1 - p) + im[j + 1, i + 1] * p) * q
        o[a:a + 256] = par
    return np.minimum(o, 400.)


def goruntu(ad, a):
    """Diziyi yarım duyarlıklı DWAA EXR olarak dosyaya gömer."""
    h, w = a.shape[:2]; t = bpy.data.images.new("gecici", w, h, float_buffer=True, alpha=False); t.colorspace_settings.name = "Linear Rec.709"; b = np.ones((h, w, 4), np.float32); b[..., :3] = a[::-1]; t.pixels.foreach_set(b.ravel()); t.update()
    sc = bpy.data.scenes.new("gecici"); v = sc.render.image_settings; v.file_format = "OPEN_EXR"; v.color_mode = "RGB"; v.color_depth = "16"; v.exr_codec = "DWAA"; yol = os.path.join(GECICI, ad + ".exr"); t.save_render(yol, scene=sc); bpy.data.scenes.remove(sc); bpy.data.images.remove(t)
    im = bpy.data.images.load(yol); im.name = ad; im.colorspace_settings.name = "Linear Rec.709"; im.pack(); im.filepath = f"//{ad}.exr"; print(ad, w, h, round(os.path.getsize(yol) / 1e6, 1), "MB", flush=True); return im


def dunya(ad, im, isik, kamera, yansi=None, gok=None):
    """Kameranın gördüğü parlaklık ile gövdeyi aydınlatan güç ayrı ayarlanır (sinema pozlaması). gok: yalnızca kameranın gördüğü yıldızlı harita."""
    w = bpy.data.worlds.new(ad)
    if w.node_tree is None: w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear(); N = gemi.NT(nt); e = nt.nodes.new("ShaderNodeTexEnvironment"); e.image = im; g = nt.nodes.new("ShaderNodeBackground"); o = nt.nodes.new("ShaderNodeOutputWorld"); lp = N("ShaderNodeLightPath")
    v = []
    for n_, d in (("Gövde ışığı", isik), ("Arka plan", kamera), ("Yansıma", isik if yansi is None else yansi)): k = N("ShaderNodeValue"); k.name = k.label = n_; k.outputs[0].default_value = d; v.append(k.outputs[0])
    def sec(t, a, b): return N.math("ADD", N.math("MULTIPLY", t, b), N.math("MULTIPLY", N.math("SUBTRACT", 1., t), a))
    renk = e.outputs[0]
    if gok: e2 = nt.nodes.new("ShaderNodeTexEnvironment"); e2.image = gok; renk = N.mix(lp.outputs["Is Camera Ray"], renk, e2.outputs[0])
    nt.links.new(renk, g.inputs[0]); nt.links.new(sec(lp.outputs["Is Camera Ray"], sec(lp.outputs["Is Glossy Ray"], v[0], v[2]), v[1]), g.inputs[1]); nt.links.new(g.outputs[0], o.inputs[0]); return w


def ayar(sc, w, ornek=128):
    sc.world = w; r = sc.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y = C.GENISLIK, C.YUKSEKLIK; r.fps = C.FPS; c = sc.cycles; c.samples = ornek; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.sample_clamp_indirect = 4; c.max_bounces = 6; c.transparent_max_bounces = 16
    v = sc.view_settings; v.view_transform = "AgX"
    try: v.look = "AgX - High Contrast"
    except TypeError: pass


def kamera(sc, ad, s):
    k = bpy.data.objects.new(ad, bpy.data.cameras.new(ad)); sc.collection.objects.link(k); sc.camera = k; d = k.data; d.sensor_width = 36; d.clip_start = .02 if s.get("ic") else .1; d.clip_end = 1e5; k.rotation_mode = "QUATERNION"; return k
def kamera_koy(k, s, f=None):
    ax = s["ax"]; M = Matrix([[ax[0][i], ax[1][i], -ax[2][i]] for i in range(3)]); q = M.to_quaternion()
    if f is not None and k.get("_q"): q.make_compatible(k.rotation_quaternion)
    k["_q"] = 1; k.location = [float(x) for x in s["kam"]]; k.rotation_quaternion = q; k.data.lens = s["mm"]
    if "fstop" in s: d = k.data.dof; d.use_dof = True; d.focus_distance = s["odak"]; d.aperture_fstop = s["fstop"]; d.aperture_blades = 7
    if f is not None: k.keyframe_insert("location", frame=f); k.keyframe_insert("rotation_quaternion", frame=f); k.data.keyframe_insert("lens", frame=f)


def huni(sc, kol, O=15.):
    """Uzay-zaman hunisi: derinlik = zamanın yavaşlama oranının logaritması; çizgiler deliğin dönüşüyle burulur."""
    G = C.IZGARA; rh = 1 + math.sqrt(1 - C.DISK["spin"] ** 2); F = lambda r: G["gz0"] + .5 * G["gdepth"] * np.log(np.maximum(1 - rh / r, 1e-6)); m, nt = gemi.nodes("Uzay-zaman"); N = gemi.NT(nt)
    z = N("ShaderNodeSeparateXYZ", {"Vector": N("ShaderNodeNewGeometry").outputs["Position"]}).outputs["Z"]; k = N.math("DIVIDE", N.math("SUBTRACT", -20., z), 330.); rmp = N("ShaderNodeValToRGB", {0: k}); el = rmp.color_ramp.elements; el[0].color = (.02, .30, 1., 1); el[1].color = (1., .10, .01, 1); el[1].position = .55; e2 = el.new(.22); e2.color = (.30, .34, .95, 1)
    e = N("ShaderNodeEmission", {"Color": rmp.outputs[0], "Strength": .85}); nt.links.new(e.outputs[0], N("ShaderNodeOutputMaterial").inputs[0])
    cu = bpy.data.curves.new("Uzay-zaman ızgarası", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = .75; cu.bevel_resolution = 1; cu.materials.append(m); tw = lambda r: G["gtwist"] / r ** 1.5 * 2.
    def cizgi(P, kapali, w):
        s = cu.splines.new("POLY"); s.points.add(len(P) - 1); s.points.foreach_set("co", np.c_[P * O, np.ones(len(P))].astype(np.float32).ravel()); s.points.foreach_set("radius", np.broadcast_to(np.asarray(w, np.float32), len(P)).copy()); s.use_cyclic_u = kapali
    R = [rh * (1 + 2e-4)]; q = 2 * math.pi / 60 * 1.6
    while R[-1] < 62: r = R[-1]; R.append(r + max(.035, min(q * r * .8, .5 * (r - rh) + .05)))
    for r in R[1:]: a = np.linspace(0, 2 * np.pi, 180, endpoint=False) ; cizgi(np.stack([r * np.cos(a), r * np.sin(a), np.full(180, F(r))], -1), True, min(1., .25 + (r - rh) * .35))
    rr = rh * (1 + np.geomspace(1e-3, 42, 160))
    for i in range(48): a = i / 48 * 2 * np.pi + tw(rr); cizgi(np.stack([rr * np.cos(a), rr * np.sin(a), F(rr)], -1), False, np.minimum(1., .25 + (rr - rh) * .35))
    o = bpy.data.objects.new("Uzay-zaman ızgarası", cu); kol.objects.link(o)
    # ızgaranın altındaki koyu yüzey
    n1, n2 = 120, 180; a = np.linspace(0, 2 * np.pi, n2, endpoint=False); r = rh * (1 + np.geomspace(1e-3, 42, n1)); V = np.stack([np.outer(r, np.cos(a)), np.outer(r, np.sin(a)), np.repeat(F(r)[:, None], n2, 1) - .05], -1).reshape(-1, 3) * O; I = np.arange(n1 * n2).reshape(n1, n2); Q = np.stack([I[:-1], I[1:], np.roll(I, -1, 1)[1:], np.roll(I, -1, 1)[:-1]], -1).reshape(-1, 4)
    me = bpy.data.meshes.new("Uzay-zaman yüzeyi"); me.from_pydata(V.tolist(), [], Q.tolist()); me.shade_smooth(); y, yt = gemi.nodes("Uzay-zaman yüzeyi"); b = yt.nodes.new("ShaderNodeBsdfPrincipled"); yt.links.new(b.outputs[0], yt.nodes.new("ShaderNodeOutputMaterial").inputs[0]); b.inputs["Base Color"].default_value = (.004, .007, .012, 1); b.inputs["Roughness"].default_value = 1.; b.inputs["Specular IOR Level"].default_value = 0.; me.materials.append(y); o = bpy.data.objects.new("Uzay-zaman yüzeyi", me); kol.objects.link(o)


OKU = """YELKOVAN: OLAY UFKUNA DÜŞÜŞ

Bu dosya üç sahne içerir (pencerenin sağ üstündeki sahne listesinden seçilir):

1. Yelkovan    Mekik, dönen bir kara deliğin 21 M uzağında. Oynat tuşu kamerayı geminin çevresinde dolaştırır.
2. Vizör       Pilotun kaskı; vizörde kara deliğin yansıması.
3. Uzay-zaman  Huni: derinlik, zamanın o noktada ne kadar yavaşladığını gösterir. Çizgiler deliğin dönüşüyle burulur.

Render: F12. Görüntüyü canlı görmek için 3B görünümde Z > Rendered.

Kara delik burada hazır bir 360 derece ışık haritasıdır ("Zifir" görüntüleri, dosyaya gömülü). Harita, Einstein
denklemlerini her ışın için çözen kendi motorumuzla (Zifir) hesaplandı: her piksel, ışığın bükülmüş yoludur.
Haritanın gücü dünya (World) düğümlerinden ayarlanır: Gövde ışığı, Arka plan, Yansıma.

Kameranın kara deliğe göre yerini değiştirmek (yaklaşmak, içeri düşmek) için haritanın yeniden hesaplanması gerekir;
bunu zifir_eklenti.py yapar. Motor C++ ile yazılmıştır, Linux ve AVX-512 destekli bir işlemci ister.

Uzunluklar metre. Gemi 44 m. Çekimlerin tamamı: yelkovan/blender/cekimler.py
"""


def main():
    t0 = time.time(); Z.lib.zifir_init(420000); bpy.ops.wm.read_factory_settings(use_empty=False)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for k in list(bpy.data.collections): bpy.data.collections.remove(k)
    A = bpy.context.scene; A.name = "Yelkovan"; root, kol, MT = gemi.build(); root.rotation_mode = "QUATERNION"; D = C.SURE["c2"]; s = C.durum("c2", D * .55)
    ew = 2048 if EN > 4000 else 1024; isik = lambda s: Z.render(ew, ew // 2, s["G"], np.asarray(s["Rwb"]).T.ravel(), proj=1, spp=4, time0=s["zaman"], fall0=s["dus"], **dict(C.DISK, **dict(s["zif"], stars=0)))[..., :3]
    gok = goruntu("Zifir gökyüzü", kure_harita(s, EN)); ayar(A, dunya("Zifir (Yelkovan)", goruntu("Zifir ışığı", isik(s)), s["isik"], s["poz"], gok=gok)); k = kamera(A, "Kamera", s); A.frame_start, A.frame_end = 1, int(D * C.FPS)
    MT["alev"].node_tree.nodes["Güç"].outputs[0].default_value = s["guc"]; MT["motor_isik"].node_tree.nodes["E"].inputs[1].default_value = 4.4 * s["guc"]
    for f in list(range(0, A.frame_end, 12)) + [A.frame_end - 1]:
        s = C.durum("c2", f / C.FPS); kamera_koy(k, s, f + 1); root.location = [float(x) for x in s["gemi"]]; q = Matrix([list(map(float, r)) for r in s["R"]]).to_quaternion(); q.make_compatible(root.rotation_quaternion) if f else None; root.rotation_quaternion = q; root.keyframe_insert("location", frame=f + 1); root.keyframe_insert("rotation_quaternion", frame=f + 1)
    e = MT["isik_beyaz"].node_tree.nodes["E"].inputs[1]
    for f in range(0, A.frame_end): 
        v = 900 * C.cakar(f / C.FPS)
        if v > 1 or f % 32 == 0: e.default_value = v; e.keyframe_insert("default_value", frame=f + 1)
    A.frame_set(int(D * .55 * C.FPS)); print("sahne 1", round(time.time() - t0), "sn", flush=True)

    B = bpy.data.scenes.new("Vizör"); kk, _ = kask.build(); kk.name = "Kask"; B.collection.children.link(kk); A.collection.children.unlink(kk); s = C.durum("cv", C.SURE["cv"] * .62); ayar(B, dunya("Zifir (Vizör)", goruntu("Zifir vizör", isik(s)), s["isik"], 0., s["yansi"]), 192); k = kamera(B, "Vizör kamerası", s); kamera_koy(k, s)
    print("sahne 2", round(time.time() - t0), "sn", flush=True)

    U = bpy.data.scenes.new("Uzay-zaman"); kh = bpy.data.collections.new("Huni"); U.collection.children.link(kh); huni(U, kh); g = bpy.data.objects.new("Yelkovan (kopya)", None); g.instance_type = "COLLECTION"; g.instance_collection = kol; kh.objects.link(g); s = C.durum("c4", 9.0); s0 = C.durum("c2", D * .55)
    # kopya, kahraman sahnedeki duruşun tersiyle düzeltilir ki huninin üstünde doğru yöne baksın
    M0 = Matrix([list(map(float, r)) for r in s0["R"]]).to_4x4(); M0.translation = Vector([float(x) for x in s0["gemi"]]); M = Matrix([list(map(float, r)) for r in s["R"]]).to_4x4(); M.translation = Vector([float(x) for x in s["gemi"]]); g.matrix_world = M @ M0.inverted()
    w = bpy.data.worlds.new("Boşluk"); setattr(w, "use_nodes", True) if w.node_tree is None else None; b = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); b.inputs[0].default_value = (.05, .09, .16, 1); b.inputs[1].default_value = .02; ayar(U, w, 96); k = kamera(U, "Huni kamerası", s); kamera_koy(k, s); k.data.lens *= .92
    L = bpy.data.lights.new("Disk ışığı", "AREA"); L.energy = 1.6e6; L.color = (1., .62, .32); L.size = 60; o = bpy.data.objects.new("Disk ışığı", L); kh.objects.link(o); o.location = (0, 0, 60); o.rotation_euler = (Vector((0, 0, 60)) - g.matrix_world.translation).to_track_quat("Z", "Y").to_euler()

    t = bpy.data.texts.new("OKU BENİ"); t.write(OKU)
    for ek in (bpy.data.screens): 
        for a in ek.areas:
            if a.type == "VIEW_3D":
                for sp in a.spaces:
                    if sp.type == "VIEW_3D": sp.region_3d.view_perspective = "CAMERA"; sp.shading.type = "MATERIAL"; sp.shading.use_scene_world = True; sp.shading.use_scene_lights = True; sp.clip_end = 1e5; sp.overlay.show_overlays = False
    for wn in bpy.context.window_manager.windows: wn.scene = A
    for x in list(bpy.data.images):
        if x.users == 0 and not x.use_fake_user: bpy.data.images.remove(x)
    bpy.ops.outliner.orphans_purge(do_recursive=True); os.makedirs(os.path.dirname(CIKTI), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=CIKTI, compress=True, relative_remap=False); print("KAYDEDİLDİ", CIKTI, round(os.path.getsize(CIKTI) / 1e6, 1), "MB", round(time.time() - t0), "sn", flush=True)


if __name__ == "__main__": main()
