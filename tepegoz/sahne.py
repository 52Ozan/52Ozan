"""Tepegöz sahnesini sıfırdan kurar ve .blend olarak kaydeder.
blender -b --python sahne.py -- cikti.blend"""
import bpy, sys, os, math, numpy as np
from mathutils import Matrix, Vector, Quaternion
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [YER, os.path.join(YER, 'motor')]
import tepegoz_eklenti as T, basat, fizik as F
W, H, FPS = 1920, 804, 24
def ag_ekle(ad, v, f, kol, m=None):
    me = bpy.data.meshes.new(ad); me.from_pydata(v, [], f); o = bpy.data.objects.new(ad, me); kol.objects.link(o); [me.materials.append(m)] if m else None
    for p in me.polygons: p.use_smooth = True
    return o
def kompozit(sc, ad):
    """Mercek: parıltı (kamera içi saçılma), hafif renk ayrışması. Basat katmanı varsa altta birleştirilir."""
    ng = bpy.data.node_groups.new(ad, type='CompositorNodeTree'); sc.compositing_node_group = ng; ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    N = ng.nodes.new; L = ng.links.new; rl = N('CompositorNodeRLayers'); rl.location = (-900, 0); go = N('NodeGroupOutput'); go.location = (700, 0)
    im = N('CompositorNodeImage'); im.name = im.label = 'Basat katmanı'; im.location = (-900, -350); ao = N('CompositorNodeAlphaOver'); ao.name = 'Basat üstte'; ao.location = (-600, 0); ao.mute = True
    s = [i for i in ao.inputs if i.type == 'RGBA']; L(rl.outputs['Image'], s[0]); L(im.outputs[0], s[1])
    son = ao.outputs[0]
    for i, (boy, guc, esik) in enumerate(((.35, .065, 1.2), (.85, .042, 1.6))):
        g = N('CompositorNodeGlare'); g.location = (-350+230*i, 0); g.inputs['Type'].default_value = 'Bloom' if i == 0 else 'Fog Glow'; g.inputs['Quality'].default_value = 'Medium'; g.inputs['Threshold'].default_value = esik; g.inputs['Smoothness'].default_value = .6; g.inputs['Strength'].default_value = guc; g.inputs['Size'].default_value = boy; g.inputs['Clamp'].default_value = True; g.inputs['Maximum'].default_value = 8.
        L(son, g.inputs['Image']); son = g.outputs['Image']
    d = N('CompositorNodeLensdist'); d.location = (300, 0); d.inputs['Dispersion'].default_value = .006; L(son, d.inputs['Image'])
    h = N('CompositorNodeHueSat'); h.location = (500, 0); h.inputs['Saturation'].default_value = 1.26; L(d.outputs['Image'], h.inputs['Image']); L(h.outputs[0], go.inputs[0]); return ng   # AgX doygunluğu kırar; geri verilir
def renk(sc, look='AgX - High Contrast'):
    sc.view_settings.view_transform = 'AgX'
    try: sc.view_settings.look = look
    except TypeError: print('görünüm bulunamadı', look)
    sc.render.dither_intensity = 1.0
def basat_yolu(u):
    """u: 0..1 — Basat kameranın sağından girer, deliğe doğru süzülür. Eksenler: +X ileri, +Y sol, +Z yukarı"""
    e = u; d = 11.5*math.exp(2.25*e**1.15); yan = -.30*(1-u)**1.3-.055; dus = -.10*(1-u)**1.5+.012
    return Vector((d, yan*d, dus*d)), (math.radians(28+40*u), math.radians(-9+7*u), math.radians(24-20*u))
def main(cikti):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not hasattr(bpy.types.Object, 'kerr'): T.register()
    Z = np.load(os.path.join(YER, 'motor', 'kareler.npz')); sc = bpy.context.scene; sc.name = 'Tepegöz'; r = sc.render
    r.engine = 'TEPEGOZ_KERR'; r.resolution_x, r.resolution_y, r.fps = W, H, FPS; r.use_motion_blur = True; r.motion_blur_shutter = .5; r.compositor_device = 'CPU'; r.image_settings.file_format = 'PNG'; r.image_settings.color_depth = '16'; r.filepath = '//kareler/'; renk(sc); kompozit(sc, 'Mercek')
    # kara delik ve görünüm penceresi için kılavuz modeller
    kd = bpy.data.collections.new('Kara delik'); sc.collection.children.link(kd); bh = bpy.data.objects.new('Tepegöz', None); bh.empty_display_type = 'SPHERE'; bh.empty_display_size = 1.436; kd.objects.link(bh); bh.kerr.aktif = True
    a = .9; rp = F.ufuklar(a)[0]; mk = bpy.data.materials.new('Olay ufku'); mk.diffuse_color = (0, 0, 0, 1); md = bpy.data.materials.new('Disk'); md.diffuse_color = (1, .45, .18, 1)
    v, f = [], []; n, m = 64, 32
    for j in range(m+1):
        for i in range(n): t, p = math.pi*j/m, 2*math.pi*i/n; v.append((math.sqrt(rp*rp+a*a)*math.sin(t)*math.cos(p), math.sqrt(rp*rp+a*a)*math.sin(t)*math.sin(p), rp*math.cos(t)))
    for j in range(m):
        for i in range(n): f.append((j*n+i, (j+1)*n+i, (j+1)*n+(i+1) % n, j*n+(i+1) % n))
    o = ag_ekle('Olay ufku (kılavuz)', v, f, kd, mk); o.parent = bh; o.hide_render = True
    st = lambda e0, e1, x: (lambda t: t*t*(3-2*t))(min(max((x-e0)/(e1-e0), 0), 1)); v, f = [], []; n, m = 180, 40
    for j in range(m+1):
        w = 3.7+(24-3.7)*(j/m)**1.4; k = .26*st(7, 24*1.05, w); tw = .55*math.log(w*.1)
        for i in range(n): p = 2*math.pi*i/n; x, y = w*math.cos(p), w*math.sin(p); v.append((x, y, k*(y*math.cos(tw)-x*math.sin(tw))))
    for j in range(m):
        for i in range(n): f.append((j*n+i, (j+1)*n+i, (j+1)*n+(i+1) % n, j*n+(i+1) % n))
    o = ag_ekle('Toplanma diski (kılavuz)', v, f, kd, md); o.parent = bh; o.hide_render = True
    # kameralar
    kk = bpy.data.collections.new('Kameralar'); sc.collection.children.link(kk); bas = 1
    X = Z['dusus_X']; cu = bpy.data.curves.new('Düşüş yörüngesi', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); sp.points.add(len(X)-1); [setattr(sp.points[i], 'co', (*X[i], 1)) for i in range(len(X))]; o = bpy.data.objects.new('Düşüş yörüngesi (geodezik)', cu); kd.objects.link(o); o.hide_render = True
    for ad, n in zip(Z['adlar'], Z['n']):
        ad = str(ad); cd = bpy.data.cameras.new(ad); co = bpy.data.objects.new(ad, cd); kk.objects.link(co); cd.sensor_width = 36; cd.clip_end = 5000; co.rotation_mode = 'QUATERNION'; q0 = None; k = cd.kerr_kamera; z = lambda s: Z[f'{ad}_{s}']
        for i in range(int(n)+1):
            fr = bas+i; R = z('R')[i]; q = Matrix((R[0], R[1], -R[2])).transposed().to_quaternion()
            if q0 and q.dot(q0) < 0: q.negate()
            q0 = q.copy(); co.location = z('X')[i]; co.rotation_quaternion = q; cd.lens = 18/math.tan(math.radians(z('fov')[i])/2); k.hiz = z('v')[i]; k.zaman = z('t')[i]; k.ev = z('ev')[i]; k.wb = z('wb')[i]
            co.keyframe_insert('location', frame=fr); co.keyframe_insert('rotation_quaternion', frame=fr); cd.keyframe_insert('lens', frame=fr)
            for p in ('hiz', 'zaman', 'ev', 'wb'): cd.keyframe_insert('kerr_kamera.'+p, frame=fr)
            if ad == 'dusus' and i > n-3*FPS:
                k.flash = z('flash')[i]; k.flashw = z('flashw')[i]; k.flashd = z('flashd')[i]; [cd.keyframe_insert('kerr_kamera.'+p, frame=fr) for p in ('flash', 'flashw', 'flashd')]
        mk = sc.timeline_markers.new(ad, frame=bas); mk.camera = co
        if ad == 'sonda': b0, bn = bas, int(n)
        bas += int(n)
    sc.frame_start, sc.frame_end = 1, bas-1; sc.camera = sc.timeline_markers[0].camera; sc.frame_set(1)
    # ---- Basat (Cycles), ışığı kara deliğin kendi 360° panoramasından
    s2 = bpy.data.scenes.new('Basat'); r2 = s2.render; r2.engine = 'CYCLES'; r2.resolution_x, r2.resolution_y, r2.fps = W, H, FPS; s2.cycles.samples = 24; s2.cycles.use_adaptive_sampling = True; s2.cycles.adaptive_threshold = .04; s2.cycles.use_denoising = True; s2.cycles.max_bounces = 4; s2.cycles.device = 'CPU'; r2.film_transparent = True; r2.use_persistent_data = True; r2.use_motion_blur = True; r2.motion_blur_shutter = .5; r2.compositor_device = 'CPU'; r2.image_settings.file_format = 'OPEN_EXR'; r2.image_settings.color_mode = 'RGBA'; r2.filepath = '//basat/'; renk(s2)
    kol = bpy.data.collections.new('Basat'); s2.collection.children.link(kol); kok, kr = basat.kur(kol); i = bn//2
    import kerr as K; M = T.motor(sc); zz = lambda s: Z['sonda_'+s][i]; te = F.tetrad(a, zz('X'), F.dort_hiz(a, zz('X'), zz('v')), *zz('R')); g = (zz('X'), te, zz('t')); im = M.ciz(1024, 512, g, g, 1, 1, pano=True, aa=3, stargain=0)
    b = bpy.data.images.new('Tepegöz 360', 1024, 512, float_buffer=True); b.colorspace_settings.name = 'Linear Rec.709'; b.pixels.foreach_set(np.ascontiguousarray(im[::-1]).ravel()); b.pack()
    w = bpy.data.worlds.new('Tepegöz ışığı'); s2.world = w; w.use_nodes = True; nt = w.node_tree; e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = b; nt.links.new(e.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 2**zz('ev')
    cd = bpy.data.cameras.new('Basat kamerası'); co = bpy.data.objects.new('Basat kamerası', cd); s2.collection.objects.link(co); s2.camera = co; cd.angle = math.radians(zz('fov')); co.matrix_world = Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    for ad, p, boy, gu, c in (('Dolgu (soğuk)', (-6, 12, 9), 9, 2600, (.62, .75, 1)), ('Kenar (sıcak)', (30, -26, 10), 8, 5200, (1, .62, .36))):
        L = bpy.data.lights.new(ad, 'AREA'); L.energy = gu; L.size = boy; L.color = c; lo = bpy.data.objects.new(ad, L); s2.collection.objects.link(lo); lo.location = p; lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = (Vector((22, -3, 0))-Vector(p)).to_track_quat('-Z', 'Y')
    s2.frame_start, s2.frame_end = b0, b0+bn-1
    for i in range(bn+1):
        kok.location, kok.rotation_euler = basat_yolu(i/bn); kok.keyframe_insert('location', frame=b0+i); kok.keyframe_insert('rotation_euler', frame=b0+i)
    em = kr.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
    for i in range(0, bn, 2): t = (i/FPS) % 1.4; em.default_value = 160*math.exp(-((t-.2)/.09)**2)+110*math.exp(-((t-.45)/.09)**2)+.5; em.keyframe_insert('default_value', frame=b0+i)
    s2.frame_set(b0)
    bpy.context.window.scene = sc if bpy.context.window else None; bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(cikti), compress=True); print('kaydedildi', cikti, 'kare', sc.frame_start, sc.frame_end, 'Basat', b0, b0+bn-1)
if __name__ == '__main__': main(sys.argv[sys.argv.index('--')+1])
