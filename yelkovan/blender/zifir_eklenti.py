"""Zifir: Blender için kara delik render motoru.

Kurulum: önce motor/derle.sh ile C++ motorunu derleyin, sonra Blender'da
Edit > Preferences > Add-ons > Install from Disk ile bu dosyayı seçin (motor klasörünün yolu eklenti ayarlarında sorulur)
ya da komut satırından: blender --python zifir_eklenti.py

Render motoru listesinde "Zifir (kara delik)" görünür. Kara delik, sahnedeki "Zifir" adlı boş nesnenin yerinde durur
(yoksa dünyanın merkezinde); diskin ekseni o nesnenin Z eksenidir. Kamera, odak uzaklığı ve animasyon Blender'dan gelir.
"""
bl_info = {"name": "Zifir: kara delik render motoru", "author": "Yelkovan projesi", "version": (1, 0, 0), "blender": (4, 2, 0), "location": "Render Properties", "category": "Render",
           "description": "Dönen (Kerr) kara deliğin çevresinde ışığın izlediği bükülmüş yolları hesaplayarak render eder"}
import bpy, os, sys, math, importlib
import numpy as np
from bpy.props import BoolProperty, FloatProperty, IntProperty, PointerProperty, StringProperty, FloatVectorProperty

_Z = None
def _yer():
    try: return os.path.dirname(os.path.abspath(__file__))
    except NameError: return os.getcwd()
def motor(context=None):
    """C++ motorunu (motor/zifir.py + libzifir.so) bir kez yükler."""
    global _Z
    if _Z: return _Z
    adaylar = [os.environ.get("ZIFIR_MOTOR", ""), os.path.join(_yer(), "..", "motor"), os.path.join(_yer(), "motor")]
    ek = bpy.context.preferences.addons.get(__name__) if hasattr(bpy.context, "preferences") else None
    if ek and getattr(ek.preferences, "yol", ""): adaylar.insert(0, bpy.path.abspath(ek.preferences.yol))
    for y in adaylar:
        if y and os.path.exists(os.path.join(y, "zifir.py")):
            if not os.path.exists(os.path.join(y, "libzifir.so")): raise RuntimeError(f"Motor derlenmemiş: önce {os.path.join(y, 'derle.sh')} çalıştırılmalı")
            sys.path.insert(0, os.path.abspath(y)); _Z = importlib.import_module("zifir"); importlib.import_module("gokyuzu").yukle(4096, ek=500000); return _Z      # gökyüzü haritası ilk kullanımda üretilip saklanır
    raise RuntimeError("motor/zifir.py bulunamadı; eklenti ayarlarından motor klasörünü gösterin")


class ZifirTercih(bpy.types.AddonPreferences):
    bl_idname = __name__
    yol: StringProperty(name="Motor klasörü", subtype="DIR_PATH", description="zifir.py ve libzifir.so dosyalarının bulunduğu klasör")
    def draw(self, context): self.layout.prop(self, "yol")


class ZifirAyar(bpy.types.PropertyGroup):
    birim: FloatProperty(name="1 M kaç birim", default=1., min=1e-6, description="Kara deliğin yarım Schwarzschild yarıçapı (GM/c²) kaç Blender birimi")
    donme: FloatProperty(name="Dönme (a/M)", default=.90, min=0, max=.998, description="0: dönmeyen delik, 1'e yakın: en hızlı dönen delik")
    ornek: IntProperty(name="Örnek", default=4, min=1, max=64); ek: IntProperty(name="Ayrıntı için ek örnek", default=8, min=0, max=64)
    disk: BoolProperty(name="Yığılma diski", default=True); ic: FloatProperty(name="İç yarıçap", default=2.9, min=1.2, max=50); dis: FloatProperty(name="Dış yarıçap", default=19., min=3, max=200)
    parlaklik: FloatProperty(name="Parlaklık", default=3., min=0); yogunluk: FloatProperty(name="Yoğunluk", default=.95, min=0); karsitlik: FloatProperty(name="Doku karşıtlığı", default=1.75, min=0, max=5); sicaklik: FloatProperty(name="Sıcaklık (K)", default=8600, min=1000, max=60000)
    kayma: FloatProperty(name="Doppler ve kırmızıya kayma", default=1.45, min=0, max=4, description="1: fiziksel renk kayması"); hizlanma: FloatProperty(name="Işıma üssü", default=1.8, min=0, max=4, description="Yaklaşan tarafın parlaması (fiziksel değer 4)")
    zaman_hizi: FloatProperty(name="Zaman hızı (M/sn)", default=1.6, description="Bir saniyelik animasyonda diskin kaç M zaman ilerlediği"); zaman: FloatProperty(name="Zaman kayması (M)", default=0.)
    yildiz: FloatProperty(name="Yıldızlar", default=.5, min=0); gok: FloatProperty(name="Samanyolu", default=.05, min=0)
    izgara: BoolProperty(name="Uzay-zaman ızgarası", default=False); izgara_guc: FloatProperty(name="Izgara parlaklığı", default=1.15, min=0); derinlik: FloatProperty(name="Huni derinliği", default=9., min=0, max=40); opak: FloatProperty(name="Izgara yüzeyi", default=.6, min=0, max=1)
    dusus: FloatProperty(name="Düşen gözlemci", default=0., min=0, max=1, description="0: kamera asılı durur, 1: kamera serbest düşer")


def parametre(a, sahne):
    fps = sahne.render.fps / sahne.render.fps_base; t = a.zaman + a.zaman_hizi * (sahne.frame_current_final / fps); p = .5 * a.zaman_hizi / fps if sahne.render.use_motion_blur else 0.
    d = dict(spin=a.donme, disc=1 if a.disk else 0, rin=a.ic, rout=a.dis, emis=a.parlaklik, dens=a.yogunluk, contrast=a.karsitlik, tin=a.sicaklik, gsh=a.kayma, beam=a.hizlanma, yumusak=1., stars=a.yildiz, sky=a.gok, pB=1.8, pT=.85, hr=.017, flare=.15, ncell=6, kcell=5, spiral=8, dust=1.1, yarik=1.7, age0=-32., time0=t, time1=t + p, fall0=a.dusus)
    if a.izgara: d.update(grid=a.izgara_guc, gdepth=a.derinlik, gopac=a.opak, gcell=2 * math.pi / 60, gwidth=.095, gz0=-1.2, gtwist=3., grmax=75., gcol=(.22, .72, 1.), gcol2=(1., .42, .12), emis=a.parlaklik * .12, dens=a.yogunluk * .12)
    return d
def delik(sahne, dg=None):
    """Deliğin konumu ve eksenleri (satırlar: x, y, z)."""
    o = sahne.objects.get("Zifir")
    if o is None: return np.zeros(3), np.eye(3)
    M = np.array((o.evaluated_get(dg) if dg else o).matrix_world); R = M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0); return M[:3, 3], R.T
def bakis(sahne, dg=None):
    """Kameranın kara delik koordinatlarındaki yeri ve eksenleri."""
    k = sahne.camera.evaluated_get(dg) if dg else sahne.camera; M = np.array(k.matrix_world); R = M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0); c, D = delik(sahne, dg)
    return D @ (M[:3, 3] - c) / sahne.zifir.birim, np.array([D @ R[:, 0], D @ R[:, 1], D @ -R[:, 2]]), k.data


class ZifirMotoru(bpy.types.RenderEngine):
    bl_idname = "ZIFIR_GR"; bl_label = "Zifir (kara delik)"; bl_use_preview = False; bl_use_shading_nodes_custom = False
    def update_render_passes(self, scene=None, renderlayer=None): self.register_pass(scene, renderlayer, "Combined", 4, "RGBA", "COLOR")
    def render(self, dg):
        s = dg.scene; o = s.render.resolution_percentage / 100; W, H = max(4, int(s.render.resolution_x * o)), max(4, int(s.render.resolution_y * o))
        try: Z = motor()
        except RuntimeError as e: self.report({"ERROR"}, str(e)); return
        p, ax, kam = bakis(s, dg); gen = max(W, H * 1.) if kam.sensor_fit != "VERTICAL" else W; tx = kam.sensor_width / (2 * kam.lens)
        if kam.sensor_fit == "VERTICAL": tx = kam.sensor_height / (2 * kam.lens) * W / H
        elif kam.sensor_fit == "AUTO" and H > W: tx *= W / H
        a = s.zifir; A = np.zeros((H, W, 4), np.float32); ad = max(16, H // 16 // 4 * 4)
        for y in range(0, H, ad):            # şerit şerit: ilerleme çubuğu ve iptal çalışsın
            if self.test_break(): return
            y1 = min(H, y + ad); A[y:y1] = Z.render(W, H, p, ax.ravel(), crop=(0, y, W, y1), spp=a.ornek, adapt=a.ek, seed=s.frame_current + 1, tanx=tx, shx=2 * kam.shift_x * (gen / W), shy=2 * kam.shift_y * (gen / H), **parametre(a, s)); self.update_progress(y1 / H)
        A[..., 3] = 1 - A[..., 3] if s.render.film_transparent else 1.; r = self.begin_result(0, 0, W, H); r.layers[0].passes["Combined"].rect.foreach_set(np.ascontiguousarray(A[::-1]).ravel()) if hasattr(r.layers[0].passes["Combined"].rect, "foreach_set") else r.layers[0].passes["Combined"].rect.__setitem__(slice(None), A[::-1].reshape(-1, 4).tolist()); self.end_result(r)


def isik_haritasi(sahne, konum, en=2048, ornek=4):
    """Kara deliğin verilen noktadan görünüşünü dünya ışığı yapar (Cycles ve Eevee ile çalışır)."""
    Z = motor(); c, D = delik(sahne); p = D @ (np.array(konum) - c) / sahne.zifir.birim; A = Z.render(en, en // 2, p, D.T.ravel(), proj=1, spp=ornek, **dict(parametre(sahne.zifir, sahne), stars=0, grid=0))
    im = bpy.data.images.get("Zifir ışık haritası")
    if im: bpy.data.images.remove(im)
    im = bpy.data.images.new("Zifir ışık haritası", en, en // 2, float_buffer=True, alpha=False); im.colorspace_settings.name = "Linear Rec.709"; b = np.ones((en // 2, en, 4), np.float32); b[..., :3] = A[::-1, :, :3]; im.pixels.foreach_set(b.ravel()); im.update(); im.pack()
    w = sahne.world or bpy.data.worlds.new("Zifir"); sahne.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); e = nt.nodes.new("ShaderNodeTexEnvironment"); e.image = im; g = nt.nodes.new("ShaderNodeBackground"); g.inputs[1].default_value = 6.; o = nt.nodes.new("ShaderNodeOutputWorld"); nt.links.new(e.outputs[0], g.inputs[0]); nt.links.new(g.outputs[0], o.inputs[0]); return im


class ZIFIR_OT_isik(bpy.types.Operator):
    bl_idname = "zifir.isik"; bl_label = "Sahneyi kara delikle aydınlat"; bl_description = "Etkin nesnenin (yoksa kameranın) bulunduğu yerden 360 derece ışık haritası hesaplar ve dünya ışığı yapar"; bl_options = {"REGISTER", "UNDO"}
    en: IntProperty(name="Genişlik", default=2048, min=128, max=8192)
    def execute(self, c):
        o = c.object or c.scene.camera
        try: isik_haritasi(c.scene, o.matrix_world.translation if o else (20, 0, 4), self.en)
        except RuntimeError as e: self.report({"ERROR"}, str(e)); return {"CANCELLED"}
        return {"FINISHED"}
class ZIFIR_OT_kur(bpy.types.Operator):
    bl_idname = "zifir.kur"; bl_label = "Örnek kamera kur"; bl_description = "Kara deliği gösteren boş nesneyi ve ona bakan bir kamerayı ekler"; bl_options = {"REGISTER", "UNDO"}
    def execute(self, c):
        s = c.scene; ornek_sahne(s); return {"FINISHED"}


def ornek_sahne(s):
    from mathutils import Vector
    o = s.objects.get("Zifir") or bpy.data.objects.new("Zifir", None); o.empty_display_type = "SPHERE"; o.empty_display_size = 1.436 * s.zifir.birim
    if o.name not in s.collection.objects and o.name not in s.objects: s.collection.objects.link(o)
    k = bpy.data.objects.new("Zifir kamerası", bpy.data.cameras.new("Zifir kamerası")); s.collection.objects.link(k); k.location = Vector((-34., 3., 4.2)) * s.zifir.birim; k.rotation_mode = "QUATERNION"; k.rotation_quaternion = (Vector((0, 0, .6)) * s.zifir.birim - k.location).to_track_quat("-Z", "Y"); k.data.lens = 40; k.data.clip_end = 1e6; s.camera = k; s.render.engine = "ZIFIR_GR"; return k


class ZIFIR_PT_panel(bpy.types.Panel):
    bl_label = "Zifir"; bl_space_type = "PROPERTIES"; bl_region_type = "WINDOW"; bl_context = "render"
    @classmethod
    def poll(cls, c): return True
    def draw(self, c):
        a, L = c.scene.zifir, self.layout; L.use_property_split = True
        L.operator("zifir.kur", icon="CAMERA_DATA"); L.operator("zifir.isik", icon="WORLD")
        for bas, k in (("Kara delik", ("birim", "donme", "dusus")), ("Disk", ("disk", "ic", "dis", "parlaklik", "yogunluk", "karsitlik", "sicaklik", "kayma", "hizlanma", "zaman_hizi", "zaman")), ("Gökyüzü", ("yildiz", "gok")), ("Uzay-zaman ızgarası", ("izgara", "izgara_guc", "derinlik", "opak")), ("Örnekleme", ("ornek", "ek"))):
            b = L.box(); b.label(text=bas)
            for x in k: b.prop(a, x)


SINIF = (ZifirTercih, ZifirAyar, ZifirMotoru, ZIFIR_OT_isik, ZIFIR_OT_kur, ZIFIR_PT_panel)
def _panel_uyumu(ekle):
    """Blender'ın kendi çözünürlük, çıktı ve kamera panelleri bu motorla da görünsün."""
    for p in bpy.types.Panel.__subclasses__():
        e = getattr(p, "COMPAT_ENGINES", None)
        if e and "BLENDER_RENDER" in e: (e.add if ekle else e.discard)("ZIFIR_GR")
def register():
    for k in SINIF: bpy.utils.register_class(k)
    bpy.types.Scene.zifir = PointerProperty(type=ZifirAyar); _panel_uyumu(True)
def unregister():
    _panel_uyumu(False); del bpy.types.Scene.zifir
    for k in reversed(SINIF): bpy.utils.unregister_class(k)
if __name__ == "__main__": register()
