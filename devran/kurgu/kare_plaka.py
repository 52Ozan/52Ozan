"""Pencerenin ardı için kare plakalar (z çekimi). python kare_plaka.py --cikti klasor [--en 1500] [--adim 9]"""
import argparse, math, os, sys, time
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [YER, os.path.join(YER, "..", "blender"), os.path.join(YER, "..", "motor")]
import numpy as np, cek, cekimler as C
p = argparse.ArgumentParser(); p.add_argument("--cikti", required=True); p.add_argument("--en", type=int, default=1500); p.add_argument("--adim", type=int, default=9); p.add_argument("--kareler", default=""); A = p.parse_args(); os.makedirs(A.cikti, exist_ok=True); cek.motor_kur()
for f in [int(x) for x in A.kareler.split(",")] if A.kareler else range(0, int(C.SURE["z"] * C.FPS) + A.adim, A.adim):
    y = f"{A.cikti}/z_{f:04d}.npz"
    if os.path.exists(y): continue
    t0 = time.time(); s = C.durum("z", f / C.FPS); a = np.nan_to_num(cek.arka(s, s, A.en, A.en, 2, 3, f + 1, yildiz=True)[..., :3]) * s["poz"]; np.savez(y[:-4] + "_.npz", a=np.minimum(a, 60).astype(np.float16)); os.replace(y[:-4] + "_.npz", y); print("PLAKA", f, round(time.time() - t0, 1), flush=True)
