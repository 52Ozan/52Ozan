"""Blender arayuzunde yapim sahnelerini kare kare oynatir ve sanal ekrandan yakalar.
Her sahne (A 0-108, B 108-204, C 204-348, D 348-420, E 420-588) ayri oturumda cekilir.
DISPLAY=:77 blender --gpu-backend opengl --factory-startup -p 0 0 1920 1080 sahne.blend --python arayuz_cek.py -- CIKTI [ilk son adim]"""
import sys, os, math, subprocess, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Quaternion, Vector

arg = sys.argv[sys.argv.index("--") + 1:]
CIKTI = arg[0]; os.makedirs(CIKTI, exist_ok=True)
FPS = 24
A, B, C, D, E = 0, 108, 204, 348, 420          # sahne baslangiclari (kare)
SON = 588
liste = list(range(int(arg[1]), int(arg[2]), int(arg[3]))) if len(arg) > 3 else list(range(SON))

p = bpy.context.preferences
p.view.show_splash = False; p.view.ui_scale = 1.2; p.view.show_developer_ui = False
p.view.show_tooltips = False; p.view.smooth_view = 0
p.filepaths.use_auto_save_temporary_files = False

def yumusak(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def arala(a, b, x): return a + (b - a) * x

def pencere(): return bpy.context.window_manager.windows[0]
def alan(tip):
    k = [a for a in pencere().screen.areas if a.type == tip]
    return max(k, key=lambda a: a.width * a.height) if k else None

def bakis(r3, az, el, uzak, hedef=(0, 0, 0), yatis=0):
    el, az = math.radians(el), math.radians(az)
    y = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    r3.view_perspective = 'PERSP'
    r3.view_rotation = (-y).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(yatis))
    r3.view_distance = uzak; r3.view_location = hedef

durum = {"sahne": None}
def sahne_kur(ad):
    if durum["sahne"] == ad: return False
    durum["sahne"] = ad
    w = pencere()
    v = durum["alan"]
    if ad in "ADE":
        sp = v.spaces.active
        sp.shading.type = 'RENDERED' if ad == "E" else 'SOLID'
        sp.shading.light = 'STUDIO'
        sp.overlay.show_overlays = True; sp.clip_end = 2000; sp.lens = 50
        mercek.hide_set(ad != "E")
        for o in bpy.context.scene.objects: o.select_set(False)
        disk.select_set(True); bpy.context.view_layer.objects.active = disk
    elif ad == "B":
        with bpy.context.temp_override(window=w, area=v, region=v.regions[-1]):
            bpy.ops.screen.area_split(direction='HORIZONTAL', factor=0.5)
        dug = [a for a in w.screen.areas if a.type == 'VIEW_3D' and a != v]
        ust, alt = v, dug[0]            # bolme sonrasi asil alan ustte kalir
        durum["alan"] = ust; durum["alt"] = alt
        mercek.hide_set(False)
        for o in bpy.context.scene.objects: o.select_set(False)
        mercek.select_set(True); bpy.context.view_layer.objects.active = mercek
        alt.ui_type = 'ShaderNodeTree'
        alt.spaces.active.show_region_ui = False
    elif ad == "C":
        v.ui_type = 'TEXT_EDITOR'
        t = v.spaces.active; t.text = bpy.data.texts["kara_delik.osl"]
        t.show_line_numbers = True; t.show_syntax_highlight = True; t.font_size = 15; t.show_word_wrap = False
        t.show_line_highlight = False
    return True

def uygula(k):
    t = k / FPS
    ad = "A" if k < B else "B" if k < C else "C" if k < D else "D" if k < E else "E"
    yeni = sahne_kur(ad)
    v = durum["alan"]
    bekle = 0.05
    if ad == "A":
        x = k / (B - A)
        bakis(v.spaces.active.region_3d, arala(-112, -62, yumusak(x)), arala(24, 15, yumusak(x)), arala(24, 19, yumusak(x)), (0, 0, 0))
    elif ad == "B":
        x = (k - B) / (C - B)
        bakis(v.spaces.active.region_3d, arala(-62, -30, yumusak(x)), arala(15, 11, x), 17)
        if yeni: return 0.8
        alt = durum["alt"]
        if k <= B + 3:
            r = [r for r in alt.regions if r.type == 'WINDOW'][0]
            with bpy.context.temp_override(window=pencere(), area=alt, region=r): bpy.ops.node.view_all()
            return 0.4
    elif ad == "C":
        x = (k - C) / (D - C)
        s = durum["alan"].spaces.active
        n = len(s.text.lines)
        # once disk dokusu, sonra geodezik dongusu
        s.top = int(round(arala(38, n - 62, yumusak(x))))
    elif ad == "D":
        x = (k - D) / (E - D)
        bakis(v.spaces.active.region_3d, arala(-70, -78, yumusak(x)), arala(16, 18, yumusak(x)), arala(24, 30, yumusak(x)))
    else:
        x = (k - E) / (SON - E); sn = (k - E) / FPS
        sp = v.spaces.active
        sp.overlay.show_overlays = sn < 1.1
        bpy.context.scene.cycles.preview_samples = 24
        # 0-1.4 dur (render netlesir), 1.4-3.6 yaklas, 3.6-4.3 dur, 4.3-7 cevril
        a = yumusak((sn - 1.4) / 2.2); b = yumusak((sn - 4.2) / 2.8)
        bakis(sp.region_3d, -78 + 14 * a + 46 * b, 18 - 7 * a + 3 * b, arala(30, 15, a) + 2.5 * b, (0, 0, 0), -9 * a)
        hareket = 0 < a < 1 or 0 < b < 1
        onceki = durum.get("harek")
        durum["harek"] = hareket
        s = bpy.context.scene
        ps = '2' if hareket else '1'
        if s.render.preview_pixel_size != ps: s.render.preview_pixel_size = ps
        # dururken ornekler birikir; ilk karelerde pikselden netlesme gorunsun diye sik cekilir
        bekle = 2.0 if hareket else 0.22 if k < E + 16 else 0.55
    v.tag_redraw()
    if durum.get("alt") and ad == "B": durum["alt"].tag_redraw()
    return bekle

def yakala(k):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "x11grab", "-draw_mouse", "0", "-video_size", "1920x1080",
                    "-i", os.environ["DISPLAY"], "-frames:v", "1", os.path.join(CIKTI, f"u{k:04d}.png")], check=True)

ic = {"i": 0, "asama": 0}
def adim():
    try:
        if ic["i"] >= len(liste): os._exit(0)
        k = liste[ic["i"]]
        if ic["asama"] == 0:
            ic["asama"] = 1
            return uygula(k)
        yakala(k); ic["asama"] = 0; ic["i"] += 1
        return 0.01
    except Exception:
        import traceback; traceback.print_exc(); sys.stdout.flush(); os._exit(1)

def basla():
    global mercek, disk
    mercek, disk = (bpy.data.objects[a] for a in ('Mercek', 'Toplanma diski'))
    durum["alan"] = alan('VIEW_3D')
    bpy.context.scene.frame_set(1)
    for a in pencere().screen.areas:
        if a.type == 'PROPERTIES': a.spaces.active.context = 'OUTPUT'
    bpy.app.timers.register(adim, first_interval=1.5)
bpy.app.timers.register(basla, first_interval=1.0)
