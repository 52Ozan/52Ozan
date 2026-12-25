"""Blender arayüzünü açıp sahneleri ve eklentiyi dener, ekran görüntüsü alır (ekransız makinede sanal ekranla):
   Xvfb :77 -screen 0 1920x1080x24 & DISPLAY=:77 blender --gpu-backend opengl --factory-startup -p 0 0 1920 1080 Yelkovan.blend --python arayuz_dene.py -- KLASOR"""
import bpy, sys, os, subprocess, time, traceback
YER = os.path.dirname(os.path.abspath(__file__)); CIKTI = sys.argv[sys.argv.index("--") + 1]; os.makedirs(CIKTI, exist_ok=True); sys.path.insert(0, YER)
p = bpy.context.preferences; p.view.show_splash = False; p.view.show_tooltips = False; p.view.ui_scale = 1.15; p.filepaths.use_auto_save_temporary_files = False
def pencere(): return bpy.context.window_manager.windows[0]
def alan(t): return max((a for a in pencere().screen.areas if a.type == t), key=lambda a: a.width * a.height, default=None)
def cek(ad): bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1); time.sleep(.3); subprocess.run(["import", "-window", "root", f"{CIKTI}/{ad}.png"], check=True); print("EKRAN", ad, flush=True)


def s1(): v = alan("VIEW_3D"); sp = v.spaces.active; print("SAHNE", pencere().scene.name, sp.region_3d.view_perspective, sp.shading.type); sp.shading.type = "MATERIAL"
def s2(): cek("1_yelkovan")
def s3(): pencere().scene = bpy.data.scenes["Uzay-zaman"]; r = alan("VIEW_3D").spaces.active; r.region_3d.view_perspective = "CAMERA"
def s4(): cek("2_uzay_zaman")
def s5():
    import zifir_eklenti as E; E.register(); s = bpy.data.scenes.new("Zifir denemesi"); pencere().scene = s; E.ornek_sahne(s); s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 960, 402, 100; s.zifir.ornek, s.zifir.ek = 2, 3
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - High Contrast"
    a = alan("PROPERTIES"); a.spaces.active.context = "RENDER"; bpy.ops.render.render(); v = alan("VIEW_3D"); v.type = "IMAGE_EDITOR"; v.spaces.active.image = bpy.data.images["Render Result"]
def s6():
    v = alan("IMAGE_EDITOR")
    with bpy.context.temp_override(window=pencere(), area=v, region=next(r for r in v.regions if r.type == "WINDOW")): bpy.ops.image.view_all(fit_view=True)
def s7(): cek("3_eklenti")
ADIM = [(s1, 25.), (s2, 1.), (s3, 12.), (s4, 1.), (s5, 2.), (s6, 1.), (s7, 1.)]      # adım ve ardından beklenecek süre (gölgelendiriciler derlensin)
if len(sys.argv) > sys.argv.index("--") + 2: ADIM = [a for a in ADIM if a[0].__name__ in sys.argv[-1].split(",")]
def tik():
    if not ADIM: bpy.ops.wm.quit_blender(); return None
    f, bekle = ADIM.pop(0)
    try: f()
    except Exception: traceback.print_exc(); print("HATA", f.__name__, flush=True)
    return bekle
bpy.app.timers.register(tik, first_interval=4.)
