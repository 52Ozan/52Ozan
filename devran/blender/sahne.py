"""Ortak sahne: gemi, motordan gelen 360 derece ışık haritası, kamera ve Cycles ayarları."""
import math, os, sys
import numpy as np
import bpy
from mathutils import Matrix
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [YER, os.path.join(YER, "..", "motor")]
import malzeme


def temiz():
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    sc.render.engine = "CYCLES"; c = sc.cycles; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "FAST"
    c.max_bounces = 4; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 5; c.sample_clamp_direct = 40; c.use_light_tree = True
    r = sc.render; r.film_transparent = True; r.use_persistent_data = True; r.image_settings.file_format = "OPEN_EXR"; r.image_settings.color_mode = "RGBA"; r.image_settings.color_depth = "16"; r.image_settings.exr_codec = "DWAA"; r.threads_mode = "AUTO"
    w = bpy.data.worlds.new("Kara delik ışığı"); sc.world = w; nt = w.node_tree
    if nt is None: w.use_nodes = True; nt = w.node_tree
    nt.nodes.clear(); N = malzeme.Dugum(nt); e = N("ShaderNodeTexEnvironment"); e.name = "Harita"; a, b = N("ShaderNodeValue"), N("ShaderNodeValue"); a.name, b.name = "Işık", "Yansı"; a.outputs[0].default_value = b.outputs[0].default_value = 1.
    lp = N("ShaderNodeLightPath").outputs["Is Glossy Ray"]; g = N.mat("ADD", a.outputs[0], N.mat("MULTIPLY", lp, N.mat("SUBTRACT", b.outputs[0], a.outputs[0]))); bg = N("ShaderNodeBackground", {"Color": e.outputs[0], "Strength": g}); nt.links.new(bg.outputs[0], N("ShaderNodeOutputWorld").inputs[0])
    w.cycles.sampling_method = "MANUAL"; w.cycles.sample_map_resolution = 1024
    cam = bpy.data.objects.new("Kamera", bpy.data.cameras.new("Kamera")); cam.data.sensor_width = 36; cam.data.clip_start = .05; cam.data.clip_end = 1e5; sc.collection.objects.link(cam); sc.camera = cam; return sc, cam


def harita(sc, a, isik=1., yansi=None):
    """a: (h, w, 3+) doğrusal eşdikdörtgen harita, üst satır +Z."""
    n = sc.world.node_tree.nodes; e = n["Harita"]; h, w = a.shape[:2]; eski = e.image; im = bpy.data.images.new("harita", w, h, float_buffer=True, alpha=False); im.colorspace_settings.name = "Linear Rec.709"
    b = np.ones((h, w, 4), np.float32); b[..., :3] = np.nan_to_num(a[::-1, :, :3]); im.pixels.foreach_set(b.ravel()); im.update(); e.image = im
    if eski: bpy.data.images.remove(eski)
    n["Işık"].outputs[0].default_value = isik; n["Yansı"].outputs[0].default_value = isik if yansi is None else yansi


def kamera(cam, pos, ax, mm, odak=None, fstop=None):
    ax = np.asarray(ax, float).reshape(3, 3); cam.matrix_world = Matrix([[ax[0][i], ax[1][i], -ax[2][i], float(pos[i])] for i in range(3)] + [[0, 0, 0, 1]]); cam.data.lens = mm; cam.data.dof.use_dof = fstop is not None
    if fstop is not None: cam.data.dof.focus_distance = odak; cam.data.dof.aperture_fstop = fstop; cam.data.dof.aperture_blades = 9


def yerlestir(o, pos=(0, 0, 0), R=np.eye(3)):
    R = np.asarray(R, float); o.matrix_world = Matrix([[*map(float, R[i]), float(pos[i])] for i in range(3)] + [[0, 0, 0, 1]])


def cek(sc, w, h, spp, dosya, sinir=None, tohum=0):
    """Cycles karesi. sinir: (x0, x1, y0, y1), 0..1, y aşağıdan yukarı. Döner: rgba (üst satır önce), sol üst köşe pikseli."""
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; k = sinir or (0., 1., 0., 1.); r.use_border = r.use_crop_to_border = sinir is not None; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = k
    sc.cycles.samples = spp; sc.cycles.seed = tohum; r.filepath = dosya; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(dosya, check_existing=False); W, H = im.size; q = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(q); bpy.data.images.remove(im); return q.reshape(H, W, 4)[::-1].copy(), (int(k[0] * w + 1e-6), h - int(k[2] * h + 1e-6) - H)


def katmanli(sc):
    """Renkle birlikte derinlik ve parça numarasını da yazdır: ara kareler bunlardan, her noktanın gerçek hareketiyle kurulur."""
    vl = sc.view_layers[0]; vl.use_pass_z = True; vl.use_pass_object_index = True; i = sc.render.image_settings; i.media_type = "MULTI_LAYER_IMAGE"; i.file_format = "OPEN_EXR_MULTILAYER"; i.color_depth = "32"; i.exr_codec = "NONE"


def cek_kat(sc, w, h, spp, dosya, sinir=None, tohum=0):
    import OpenEXR
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; k = sinir or (0., 1., 0., 1.); r.use_border = r.use_crop_to_border = sinir is not None; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = k
    sc.cycles.samples = spp; sc.cycles.seed = tohum; r.filepath = dosya; bpy.ops.render.render(write_still=True); P = {p.name().split(".")[-1]: p.channels for p in OpenEXR.File(dosya, separate_channels=True).parts}; al = lambda ad: next(iter(ad.values())).pixels
    c = P["Combined"]; g = np.stack([next(v.pixels for a, v in c.items() if a.endswith("." + b) or a == b) for b in "RGBA"], -1); z = al(P["Depth"]); n = al(P["Object Index"]); H = g.shape[0]; return np.nan_to_num(g), z, np.round(n).astype(np.uint8), (int(k[0] * w + 1e-6), h - int(k[2] * h + 1e-6) - H)


def z_kodla(z): return np.where(z > 5e4, 65535, np.clip(np.log(np.maximum(z, .02) / .02) / math.log(2.5e6) * 65000, 0, 65000)).astype(np.uint16)
