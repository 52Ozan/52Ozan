"""Kareleri sırayla birleştirip sesle MP4'e çevirir. python film.py kare_klasoru ses.wav cikti.mp4 [--adim 2] [--crf 17] [--bas a --son c]"""
import argparse, os, subprocess, sys
import numpy as np
from PIL import Image
YER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(YER, "..", "blender"))
import cekimler as C


def main():
    p = argparse.ArgumentParser(); p.add_argument("kls"); p.add_argument("ses"); p.add_argument("cikti"); p.add_argument("--adim", type=int, default=1); p.add_argument("--crf", type=float, default=17); p.add_argument("--hiz", default="slow"); p.add_argument("--cekim", default="".join(C.SURE)); p.add_argument("--kuyruk", type=float, default=3.); p.add_argument("--maxrate", default="40M"); A = p.parse_args()
    T, x = {}, 0.
    for ad, d in C.SURE.items(): T[ad] = x; x += d
    L = [(ad, f) for ad in A.cekim for f in range(0, int(round(C.SURE[ad] * C.FPS)), A.adim)]; yol = lambda ad, f: f"{A.kls}/{ad}_{f:04d}.png"; ek = [l for l in L if not os.path.exists(yol(*l))]
    if ek: print("eksik kare:", len(ek), ek[:6])
    ilk = next(l for l in L if os.path.exists(yol(*l))); W, H = Image.open(yol(*ilk)).size; bas = T[A.cekim[0]]; son = A.cekim[-1] == list(C.SURE)[-1]; kuy = int(A.kuyruk * C.FPS / A.adim) if son else 0; sure = (len(L) + kuy) * A.adim / C.FPS; H2 = H // 2 * 2; W2 = W // 2 * 2
    c = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", f"{C.FPS / A.adim}", "-i", "-", "-ss", f"{bas}", "-t", f"{sure}", "-i", A.ses, "-map", "0:v", "-map", "1:a", "-vf", f"crop={W2}:{H2}:0:0,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", A.hiz, "-crf", f"{A.crf}", "-maxrate", A.maxrate, "-bufsize", "60M", "-profile:v", "high", "-level", "4.2", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-r", f"{C.FPS}" if A.adim == 1 else f"{C.FPS / A.adim}", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-metadata", "title=DEVRAN", A.cikti]
    q = subprocess.Popen(c, stdin=subprocess.PIPE); once = np.zeros((H, W, 3), np.uint8)
    for l in L:
        if os.path.exists(yol(*l)): once = np.asarray(Image.open(yol(*l)).convert("RGB"))
        q.stdin.write(once.tobytes())
    for _ in range(kuy): q.stdin.write(bytes(W * H * 3))
    q.stdin.close(); r = q.wait(); print("bitti" if r == 0 else f"ffmpeg hatası {r}", A.cikti, f"{os.path.getsize(A.cikti) / 1e6:.1f} MB, {sure:.1f} sn"); sys.exit(r)


if __name__ == "__main__": main()
