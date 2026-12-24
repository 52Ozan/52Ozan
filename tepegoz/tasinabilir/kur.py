"""tepegoz-tasinabilir.blend: eklenti ve derleme gerektirmez. blender -b --python kur.py -- gok.npz cikti.blend"""
import bpy, sys, os, math, numpy as np
from mathutils import Matrix, Vector
YER = os.path.dirname(os.path.abspath(__file__)); gok, cikti = sys.argv[sys.argv.index('--')+1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.name = 'Tepegöz (taşınabilir)'; d = np.load(gok); m = d['gok'].astype(np.float32)
# yıldızları gökyüzü resmine işle (ana motorda nokta kaynak olarak ayrıca hesaplanırlar)
H, W = m.shape[:2]; s = d['yildiz']; x = (np.arctan2(s[:, 1], s[:, 0])/(2*np.pi) % 1*W).astype(int) % W; y = np.clip((np.arccos(np.clip(s[:, 2], -1, 1))/np.pi*H).astype(int), 0, H-1); m = m.copy(); np.add.at(m, (y, x), np.minimum(s[:, 3:]*3.0, 60)/np.maximum(np.sin(np.arccos(np.clip(s[:, 2:3], -1, 1))), .1))
im = bpy.data.images.new('gok', W, H, float_buffer=True); im.colorspace_settings.name = 'Linear Rec.709'; im.pixels.foreach_set(np.concatenate([m, np.ones((H, W, 1), np.float32)], -1)[::-1].ravel().astype(np.float32)); yol = os.path.join(os.path.dirname(os.path.abspath(cikti)), 'gok.exr'); im.filepath_raw = yol; im.file_format = 'OPEN_EXR'; r = sc.render; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.image_settings.exr_codec = 'DWAA'; r.image_settings.color_mode = 'RGB'; im.save_render(yol, scene=sc); bpy.data.images.remove(im)
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=60) if False else None
import bmesh; bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=60); me = bpy.data.meshes.new('Tepegöz'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('Tepegöz', me); sc.collection.objects.link(o); o.display_type = 'WIRE'
t = bpy.data.texts.new('tepegoz.osl'); t.write(open(os.path.join(YER, 'tepegoz.osl')).read()); mt = bpy.data.materials.new('Kerr uzay-zamanı'); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); me.materials.append(mt)
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.shading_system = True; n = nt.nodes.new('ShaderNodeScript'); n.mode = 'INTERNAL'; n.script = t; n.width = 280; n.location = (-400, 0); n.update()
e = nt.nodes.new('ShaderNodeEmission'); u = nt.nodes.new('ShaderNodeOutputMaterial'); u.location = (300, 0); print('OSL girişleri:', [i.name for i in n.inputs], 'çıkış:', [i.name for i in n.outputs])
nt.links.new(n.outputs['Isik'], e.inputs[0]); nt.links.new(e.outputs[0], u.inputs[0]); n.inputs['Gok'].default_value = '//gok.exr'
dr = n.inputs['Zaman'].driver_add('default_value').driver; dr.expression = '1200+frame*0.16'
c = bpy.data.cameras.new('Kamera'); co = bpy.data.objects.new('Kamera', c); sc.collection.objects.link(co); sc.camera = co; h = bpy.data.objects.new('Hedef', None); sc.collection.objects.link(h); co.location = Vector((-6, 45, 9)); q = co.constraints.new('TRACK_TO'); q.target = h; q.track_axis = 'TRACK_NEGATIVE_Z'; q.up_axis = 'UP_Y'; c.angle = math.radians(47); c.clip_end = 1000
w = bpy.data.worlds.new('w'); sc.world = w; sc.cycles.samples = 16; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 0; r.resolution_x, r.resolution_y = 1920, 804; r.image_settings.file_format = 'PNG'; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = .7
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError: pass
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(cikti), compress=True); print('kaydedildi')
if os.environ.get('DENE'): r.resolution_percentage = 25; sc.cycles.samples = 6; r.filepath = os.environ['DENE']; import time; z = time.time(); bpy.ops.render.render(write_still=True); print('SURE', time.time()-z)
