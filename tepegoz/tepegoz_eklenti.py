"""Tepegöz Kerr render motoru — Blender eklentisi.
Kara delik sahnede bir nesnedir (nesne.kerr.aktif). Konumu, dönüşü ve ölçeği Blender'daki gibi değiştirilebilir; 1 yerel birim = 1 GM/c²."""
bl_info = {"name": "Tepegöz (Kerr kara delik render motoru)", "author": "52Ozan", "version": (1, 0), "blender": (5, 0, 0), "category": "Render"}
import bpy, sys, os, time, numpy as np
from bpy.props import FloatProperty, IntProperty, BoolProperty, StringProperty, FloatVectorProperty, PointerProperty

DISK = [('a','Dönme (0–0,998)',0.9,0,.998),('rin','Disk iç yarıçapı',3.7,1.2,60),('rout','Disk dış yarıçapı',24,.01,90),('h0','Kalınlık H/R',.022,.002,.2),('kappa','Opaklık',3.0,0,20),
 ('Tin','İç sıcaklık (K)',11500,1000,60000),('tslope','Sıcaklık eğimi',.92,0,3),('gain','Parlaklık',.8,0,100),('beta','Doppler parlaması üssü',3,0,4),('contrast','Türbülans karşıtlığı',3.2,0,8),
 ('stream','İç akıntılar',.3,0,4),('jet','Kutup jeti',.30,0,4),('warp','Dış disk eğimi',.26,0,1),('warpr','Bükülme başlangıcı',7,2,60),('arms','Sarmal kollar',.9,0,1.6),('tvar','Sıcaklık dalgalanması',.95,0,2),('ipow','Işıma üssü',2.9,.5,4),
 ('skygain','Gökyüzü parlaklığı',.06,0,10),('eps','Adım ölçeği',.075,.01,.2)]
class KerrNesne(bpy.types.PropertyGroup):
    aktif: BoolProperty(name="Kara delik", default=False)
    __annotations__.update({k: FloatProperty(name=n, default=d, min=lo, max=hi, precision=4) for k, n, d, lo, hi in DISK})
class KerrKamera(bpy.types.PropertyGroup):
    hiz: FloatVectorProperty(name="Hız dx/dt (c)", size=3, default=(0, 0, 0), precision=6, description="Kara delik koordinatlarında kamera hızı; ışık sapması ve Doppler buradan gelir")
    zaman: FloatProperty(name="Zaman (GM/c³)", default=0, precision=5)
    ev: FloatProperty(name="Pozlama (EV)", default=0)
    wb: FloatProperty(name="Beyaz dengesi", default=1, min=.05, max=10, precision=4)
    flash: FloatProperty(name="İç ufuk parlaması", default=0, min=0, precision=4)
    flashw: FloatProperty(name="Parlama genişliği", default=.3, min=.001)
    flashd: FloatVectorProperty(name="Parlama yönü", size=3, default=(0, 0, 1))
class KerrSahne(bpy.types.PropertyGroup):
    motor: StringProperty(name="Motor klasörü", subtype='DIR_PATH', default="//motor")
    gok: StringProperty(name="Gökyüzü (.npz)", subtype='FILE_PATH', default="//motor/gok.npz")
    aa: IntProperty(name="Ek örnek", default=6, min=0, max=64); esik: FloatProperty(name="AA eşiği", default=.018, min=0, precision=4)
    yildiz: FloatProperty(name="Yıldız parlaklığı", default=.3, min=0)
    panorama: BoolProperty(name="360° panorama", default=False)
_M = {}
def motor(sc):
    k = sc.kerr_sahne; d = os.path.abspath(os.environ.get('KERR_DIR') or bpy.path.abspath(k.motor)); g = os.environ.get('KERR_GOK') or bpy.path.abspath(k.gok)
    if (d, g) not in _M:
        if d not in sys.path: sys.path.insert(0, d)
        import kerr; _M[(d, g)] = kerr.Motor(os.environ.get('KERR_LIB') or os.path.join(d, 'libkerr.so'), g)
    return _M[(d, g)]

class KerrMotoru(bpy.types.RenderEngine):
    bl_idname = 'TEPEGOZ_KERR'; bl_label = "Tepegöz (Kerr)"; bl_use_preview = False; bl_use_postprocess = True; bl_use_eevee_viewport = True
    def _durum(self, dg):
        sc = dg.scene_eval; cam = sc.camera.evaluated_get(dg); bh = next((o for o in dg.objects if o.type == 'EMPTY' and o.kerr.aktif), None)
        if bh is None: raise RuntimeError("Sahnede 'Kara delik' işaretli nesne yok")
        import fizik as F
        m = np.array(bh.matrix_world.inverted() @ cam.matrix_world); R = m[:3, :3]/np.linalg.norm(m[:3, :3], axis=0); X = m[:3, 3].astype(float); k = cam.data.kerr_kamera; a = float(np.float32(bh.kerr.a))
        u = F.dort_hiz(a, X, k.hiz); return (X, F.tetrad(a, X, u, R[:, 0], R[:, 1], -R[:, 2]), k.zaman), bh, cam, k
    def render(self, depsgraph):
        sc = depsgraph.scene; s = sc.render.resolution_percentage/100; W, H = int(sc.render.resolution_x*s), int(sc.render.resolution_y*s); ks = sc.kerr_sahne; M = motor(sc); t0 = time.time()
        f = sc.frame_current
        if sc.render.use_motion_blur:
            h = sc.render.motion_blur_shutter/2
            self.frame_set(f-1, 1-h); A, *_ = self._durum(depsgraph); self.frame_set(f, h); B, *_ = self._durum(depsgraph); self.frame_set(f, 0.0)
            C0, bh, cam, k = self._durum(depsgraph)
            if np.linalg.norm(A[0]-C0[0]) > .25*np.linalg.norm(C0[0]) or np.linalg.norm(B[0]-C0[0]) > .25*np.linalg.norm(C0[0]): A = B = C0
        else: A, bh, cam, k = self._durum(depsgraph); B = A
        disk = {q[0]: getattr(bh.kerr, q[0]) for q in DISK}; disk.update(wb=k.wb, flash=k.flash, flashw=k.flashw, flashd=tuple(k.flashd))
        tx = np.tan(cam.data.angle_x/2); im = M.ciz(W, H, A, B, tx, tx*H/W, 2*tx*cam.data.shift_x, 2*tx*cam.data.shift_y, pano=ks.panorama, aa=ks.aa, aathr=ks.esik, seed=f, stargain=0 if ks.panorama else ks.yildiz, disk=disk)
        im[..., :3] *= 2.0**k.ev
        res = self.begin_result(0, 0, W, H); p = res.layers[0].passes["Combined"]; p.rect.foreach_set(np.ascontiguousarray(im[::-1]).ravel()) if hasattr(p.rect, 'foreach_set') else setattr(p, 'rect', im[::-1].reshape(-1, 4)); self.end_result(res)
        self.update_stats("", f"Kerr: {time.time()-t0:.1f} s, ek örneklenen piksel {M.stat[0]}, ortalama adım {M.stat[1]}")
        print(f"KERR kare {f} {W}x{H} {time.time()-t0:.2f}s", flush=True)

class _Panel: bl_space_type = 'PROPERTIES'; bl_region_type = 'WINDOW'
class KERR_PT_nesne(_Panel, bpy.types.Panel):
    bl_label = "Tepegöz: kara delik ve disk"; bl_context = 'object'
    @classmethod
    def poll(cls, c): return c.object and c.object.type == 'EMPTY'
    def draw(self, c):
        l = self.layout; l.use_property_split = True; k = c.object.kerr; l.prop(k, 'aktif')
        if k.aktif: [l.prop(k, q[0]) for q in DISK]
class KERR_PT_kamera(_Panel, bpy.types.Panel):
    bl_label = "Tepegöz: gözlemci"; bl_context = 'data'
    @classmethod
    def poll(cls, c): return c.object and c.object.type == 'CAMERA'
    def draw(self, c): l = self.layout; l.use_property_split = True; [l.prop(c.object.data.kerr_kamera, n) for n in ('hiz','zaman','ev','wb','flash','flashw','flashd')]
class KERR_PT_sahne(_Panel, bpy.types.Panel):
    bl_label = "Tepegöz (Kerr)"; bl_context = 'render'; COMPAT_ENGINES = {'TEPEGOZ_KERR'}
    @classmethod
    def poll(cls, c): return c.scene.render.engine == 'TEPEGOZ_KERR'
    def draw(self, c): l = self.layout; l.use_property_split = True; [l.prop(c.scene.kerr_sahne, n) for n in ('motor','gok','aa','esik','yildiz','panorama')]
SINIF = (KerrNesne, KerrKamera, KerrSahne, KerrMotoru, KERR_PT_nesne, KERR_PT_kamera, KERR_PT_sahne)
def register():
    for c in SINIF: bpy.utils.register_class(c)
    bpy.types.Object.kerr = PointerProperty(type=KerrNesne); bpy.types.Camera.kerr_kamera = PointerProperty(type=KerrKamera); bpy.types.Scene.kerr_sahne = PointerProperty(type=KerrSahne)
def unregister():
    del bpy.types.Object.kerr, bpy.types.Camera.kerr_kamera, bpy.types.Scene.kerr_sahne
    for c in reversed(SINIF): bpy.utils.unregister_class(c)
if __name__ == "__main__": register()
