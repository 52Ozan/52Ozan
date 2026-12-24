"""Render. blender -b --python render.py -- <asama> <sahne.blend> <klasor> [ilk son [adim]]
asama: ham (Kerr, HDR EXR) | basat (Cycles, EXR) | son (kompozit + renk, PNG). Var olan kareler atlanır; yarıda kesilirse kaldığı yerden sürer."""
import bpy, sys, os, time
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [YER, os.path.join(YER, 'motor')]
import tepegoz_eklenti as T
a = sys.argv[sys.argv.index('--')+1:]; asama, blend, K = a[0], os.path.abspath(a[1]), os.path.abspath(a[2])
T.register(); bpy.ops.wm.open_mainfile(filepath=blend); sc = bpy.data.scenes['Tepegöz']; bs = bpy.data.scenes['Basat']; r = sc.render
ilk, son = (int(a[3]), int(a[4])) if len(a) > 4 else (sc.frame_start, sc.frame_end); adim = int(a[5]) if len(a) > 5 else 1; yol = lambda d, i, u: os.path.join(K, d, f'{i:05d}.{u}')
if os.environ.get('ORNEK'): sc.kerr_sahne.aa = int(os.environ['ORNEK'])
if os.environ.get('YUZDE'): r.resolution_percentage = bs.render.resolution_percentage = int(os.environ['YUZDE'])
for d in ('ham', 'basat', 'son'): os.makedirs(os.path.join(K, d), exist_ok=True)
def exr(r, mod): s = r.image_settings; s.file_format = 'OPEN_EXR'; s.color_mode = mod; s.color_depth = '16'; s.exr_codec = 'ZIP' if mod == 'RGBA' else 'DWAA'
if asama == 'ham': r.use_compositing = False; exr(r, 'RGB')
if asama == 'basat': ilk, son = max(ilk, bs.frame_start), min(son, bs.frame_end); exr(bs.render, 'RGBA')
if asama == 'son':
    ng = sc.compositing_node_group; rl = next(n for n in ng.nodes if n.bl_idname == 'CompositorNodeRLayers'); im = ng.nodes.new('CompositorNodeImage')
    for l in [l for l in ng.links if l.from_node == rl]: t = l.to_socket; ng.links.remove(l); ng.links.new(im.outputs[0], t)
    ng.nodes.remove(rl); r.engine = 'BLENDER_WORKBENCH'; ba, ust = ng.nodes['Basat katmanı'], ng.nodes['Basat üstte']; r.image_settings.color_depth = '8'; r.image_settings.compression = 15; r.use_motion_blur = False
    for v in sc.view_layers: v.use = False
    sc.view_layers[0].use = True
    for o in sc.objects: o.hide_render = True
for i in range(ilk, son+1, adim):
    d, u = (asama, 'exr') if asama != 'son' else ('son', 'png'); c = yol(d, i, u)
    if os.path.exists(c): continue
    t = time.time(); gec = c[:-4]+'.gecici.'+u
    if asama == 'basat': bs.frame_set(i); bs.render.filepath = gec; bpy.ops.render.render(write_still=True, scene='Basat')
    else:
        if asama == 'son':
            g = bpy.data.images.load(yol('ham', i, 'exr')); im.image = g; b = yol('basat', i, 'exr'); v = os.path.exists(b); ust.mute = not v; h = None
            if v: h = bpy.data.images.load(b); ba.image = h
        sc.frame_set(i); r.filepath = gec; bpy.ops.render.render(write_still=True, scene=sc.name)
        if asama == 'son': bpy.data.images.remove(g); [bpy.data.images.remove(h)] if h else None
    os.rename(gec, c); print(f'BITTI {asama} {i} {time.time()-t:.1f}s', flush=True)
