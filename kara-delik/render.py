"""Kullanim: python render.py CIKTI_KLASORU GENISLIK YUKSEKLIK ORNEK [ilk son adim]"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from sahne import *
arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
cikti, W, H, spp = arg[0], int(arg[1]), int(arg[2]), int(arg[3])
ilk, son, adim = (int(q) for q in arg[4:7]) if len(arg) > 4 else (1, KARE, 1)
s, mercek, kam, m, w = kur((W, H), spp)
osl_derle(m[1]); osl_derle(w[1]); bagla(m, w)
canlandir(s, kam, m[1])
s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'; s.cycles.denoising_input_passes = 'RGB'
s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '16'
os.makedirs(cikti, exist_ok=True)
for k in range(ilk, son + 1, adim):
    yol = os.path.join(cikti, f"k{k:04d}.exr")
    if os.path.exists(yol): continue
    t = time.time()
    s.frame_set(k); s.cycles.seed = k
    s.render.filepath = yol + ".tmp.exr"
    bpy.ops.render.render(write_still=True)
    os.replace(yol + ".tmp.exr", yol)
    with open(os.path.join(cikti, "sure.txt"), "a") as f: f.write(f"{k} {time.time()-t:.2f}\n")
