"""Arayuz sahnesini kurar: blender --python arayuz.py -- [blend_yolu]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from sahne import *

def rehberler(s):
    """Katı görünümde diski ve ufku gösteren kılavuz nesneler; kameraya görünmezler."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1.0)
    ufuk = bpy.context.object; ufuk.name = "Olay ufku"; bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=13.0, depth=0.5)
    disk = bpy.context.object; disk.name = "Toplanma diski"
    for o in (ufuk, disk):
        o.visible_camera = False
        o.hide_render = True
    return ufuk, disk

def kur_arayuz():
    s, mercek, kam, m, w = kur((1920, 1080), 4)
    osl_derle(m[1]); osl_derle(w[1]); bagla(m, w)
    canlandir(s, kam, m[1])
    s.cycles.use_denoising = True
    s.render.image_settings.file_format = 'OPEN_EXR'
    s.render.filepath = "//render/"
    ufuk, disk = rehberler(s)
    m[1].width = 300; m[2].location = (420, 0); m[3].location = (660, 0)
    return s, mercek, kam, m, w, ufuk, disk

if __name__ == "__main__":
    kur_arayuz()
    arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if arg: bpy.ops.wm.save_as_mainfile(filepath=arg[0], compress=True)
