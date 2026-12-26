"""Kareleri sırayla birleştirip sesle MP4'e çevirir.

python film.py kare_klasoru ses.wav cikti.mp4 --parca klasor [--crf 23.5] [--hiz faster]
Her çekim biter bitmez ayrı kodlanır (hazır parçalar atlanır), hepsi tamamsa yeniden kodlamadan uç uca eklenip ses konur.

python film.py kare_klasoru ses.wav cikti.mp4 [--mb 92] [--crf 17] [--cekim dm] [--adim 2]
--mb verilirse iki geçişle o boyuta sığdırılır, yoksa sabit kalite (crf) kullanılır.
"""
import argparse, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image
YER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(YER, "..", "blender"))
import cekimler as C


def parcali(A):
    """Çekimleri ayrı ayrı kodlar, sonra uç uca ekler."""
    os.makedirs(A.parca, exist_ok=True); L = list(C.SURE); renk = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]; tamam = []
    for ad in L:
        n = int(round(C.SURE[ad] * C.FPS)); y = f"{A.parca}/{ad}.mp4"; tamam.append(os.path.exists(y))
        if tamam[-1] or ad not in A.cekim or any(not os.path.exists(f"{A.kls}/{ad}_{f:04d}.png") for f in range(n)): continue
        kuy = A.kuyruk if ad == L[-1] else 0
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{C.FPS}", "-i", f"{A.kls}/{ad}_%04d.png", "-vf", (f"tpad=stop_mode=add:stop_duration={kuy}:color=black," if kuy else "") + "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", A.hiz, "-profile:v", "high", "-level", "4.2", "-crf", f"{A.crf}", "-maxrate", A.maxrate, "-bufsize", "48M", "-tune", "film", "-x264-params", "aq-mode=3", "-r", f"{C.FPS}", *renk, "-video_track_timescale", "24000", y[:-4] + "_.mp4"], check=True); os.replace(y[:-4] + "_.mp4", y); tamam[-1] = True; print(ad, n, f"{os.path.getsize(y) / 1e6:.1f} MB", flush=True)
    if not all(tamam): print("eksik parça:", [a for a, b in zip(L, tamam) if not b]); return 1
    open(A.parca + "/liste.txt", "w").write("".join(f"file '{os.path.abspath(A.parca)}/{a}.mp4'\n" for a in L)); r = subprocess.call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", A.parca + "/liste.txt", "-i", A.ses, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-metadata", "title=DEVRAN", A.cikti])
    print("bitti" if r == 0 else f"ffmpeg hatası {r}", A.cikti, f"{os.path.getsize(A.cikti) / 1e6:.1f} MB"); return r


def main():
    p = argparse.ArgumentParser(); p.add_argument("kls"); p.add_argument("ses"); p.add_argument("cikti"); p.add_argument("--adim", type=int, default=1); p.add_argument("--crf", type=float, default=17); p.add_argument("--mb", type=float, default=0); p.add_argument("--hiz", default="slow"); p.add_argument("--parca", default=""); p.add_argument("--ayar", default=""); p.add_argument("--cekim", default="".join(C.SURE)); p.add_argument("--kuyruk", type=float, default=3.); p.add_argument("--maxrate", default="40M"); p.add_argument("--kesit", action="store_true", help="tanıtım parçası: ses yumuşak girer ve çıkar"); A = p.parse_args()
    if A.parca: sys.exit(parcali(A))
    T, x = {}, 0.
    for ad, d in C.SURE.items(): T[ad] = x; x += d
    L = [(ad, f) for ad in A.cekim for f in range(0, int(round(C.SURE[ad] * C.FPS)), A.adim)]; yol = lambda ad, f: f"{A.kls}/{ad}_{f:04d}.png"; ek = [l for l in L if not os.path.exists(yol(*l))]
    if ek: print("eksik kare:", len(ek), ek[:6])
    ilk = next(l for l in L if os.path.exists(yol(*l))); W, H = Image.open(yol(*ilk)).size; bas = T[A.cekim[0]]; son = A.cekim[-1] == list(C.SURE)[-1]; kuy = int(A.kuyruk * C.FPS / A.adim) if son else 0; sure = (len(L) + kuy) * A.adim / C.FPS; H2, W2 = H // 2 * 2, W // 2 * 2
    hiz = f"{C.FPS / A.adim}"; renk = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]; gecici = tempfile.mkdtemp()
    giris = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", hiz, "-i", "-"]; sesli = ["-ss", f"{bas}", "-t", f"{sure}", "-i", A.ses, "-map", "0:v", "-map", "1:a", *(["-af", f"afade=t=in:d=0.05,afade=t=out:st={sure - .8:.2f}:d=0.8"] if A.kesit else [])]
    video = ["-vf", f"crop={W2}:{H2}:0:0,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", A.hiz, "-profile:v", "high", "-level", "4.2", "-r", hiz, *(["-tune", A.ayar] if A.ayar else []), *renk]
    son_ = ["-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-metadata", "title=DEVRAN", A.cikti]
    if A.mb: kb = int((A.mb * 8e3 - 262 * sure) / sure * .992); oran = ["-b:v", f"{kb}k", "-maxrate", f"{min(kb * 4, 24000)}k", "-bufsize", f"{min(kb * 8, 48000)}k", "-passlogfile", gecici + "/g"]; G = [giris + video + oran + ["-pass", "1", "-an", "-f", "null", "-"], giris + sesli + video + oran + ["-pass", "2"] + son_]; print("ortalama", kb, "kb/s")
    else: G = [giris + sesli + video + ["-crf", f"{A.crf}", "-maxrate", A.maxrate, "-bufsize", "60M"] + son_]
    for c in G:
        q = subprocess.Popen(c, stdin=subprocess.PIPE); once = np.zeros((H, W, 3), np.uint8)
        for l in L:
            if os.path.exists(yol(*l)): once = np.asarray(Image.open(yol(*l)).convert("RGB"))
            q.stdin.write(once.tobytes())
        for _ in range(kuy): q.stdin.write(bytes(W * H * 3))
        q.stdin.close(); r = q.wait()
        if r: break
    print("bitti" if r == 0 else f"ffmpeg hatası {r}", A.cikti, f"{os.path.getsize(A.cikti) / 1e6:.1f} MB, {sure:.1f} sn"); sys.exit(r)


if __name__ == "__main__": main()
