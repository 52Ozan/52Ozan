"""Kareleri, bitiş kartını ve sesi tek filmde birleştirir.
   python3 film.py KLASOR SES.wav CIKTI.mp4 [--cekim a1,c1] [--adim 6] [--crf 16] [--hiz 24M] [--is 4] [--onbellek KLASOR]   (önbellek: birleştirilmiş kareler saklanır, ikinci film hızlı çıkar)"""
import os, sys, argparse, subprocess, multiprocessing as mp
import numpy as np, cv2
import birlestir as B
C = B.C


def kare(q):
    kls, ad, f, W, H, on = q; cv2.setNumThreads(1); p = on and f"{on}/{ad}_{f:04d}.png"
    if p and os.path.exists(p): return cv2.imread(p)[..., ::-1]
    im = ((B.son_kart(f / C.FPS, W, H) if ad == "son" else B.birlestir(kls, ad, f)) * 255 + .5).astype(np.uint8)
    if p: cv2.imwrite(p + ".yarim.png", im[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1]); os.replace(p + ".yarim.png", p)
    return im


def ara_kare(a, b, n):
    """Taslak için: iki kare arasını optik akışla doldurur."""
    ga, gb = (cv2.cvtColor(x, cv2.COLOR_RGB2GRAY) for x in (a, b)); d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); F, G = d.calc(ga, gb, None), d.calc(gb, ga, None); h, w = ga.shape; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for k in range(1, n):
        u = k / n; p = cv2.remap(a, xx - u * F[..., 0], yy - u * F[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); q = cv2.remap(b, xx - (1 - u) * G[..., 0], yy - (1 - u) * G[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        yield cv2.addWeighted(p, 1 - u, q, u, 0)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("kls"); ap.add_argument("ses"); ap.add_argument("cikti"); ap.add_argument("--cekim"); ap.add_argument("--adim", type=int, default=1); ap.add_argument("--crf", type=float, default=16); ap.add_argument("--hiz"); ap.add_argument("--is", type=int, default=4, dest="n"); ap.add_argument("--preset", default="slow"); ap.add_argument("--onbellek"); ap.add_argument("--en", type=int, default=0, help="çıktı genişliği"); ap.add_argument("--sonsuz", action="store_true", help="bitiş kartı olmasın"); A = ap.parse_args()
    sec = A.cekim.split(",") if A.cekim else [n for n, _, _ in C.CEKIM]; L = []; t0 = 0; bas = None
    for n, _, d in C.CEKIM:
        if n in sec:
            bas = t0 if bas is None else bas; N = int(round(d * C.FPS)); var = [f for f in range(0, N, A.adim) if B.var_mi(A.kls, n, f)]
            if len(var) < len(range(0, N, A.adim)): print("eksik kare:", n, len(range(0, N, A.adim)) - len(var), "/", N)
            L.append((n, N, var))
        t0 += d
    n, N, var = next(x for x in L if x[2]); H, W = np.load(f"{A.kls}/{n}_{var[0]:04d}_z.npy", mmap_mode="r").shape[:2]; W2, H2 = W // 2 * 2, H // 2 * 2
    ek = [] if (A.sonsuz or A.cekim) else [("son", int(B.SON * C.FPS), list(range(0, int(B.SON * C.FPS))))]
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W2}x{H2}", "-r", str(C.FPS), "-i", "-"]
    if A.ses != "-": cmd += ["-ss", str(bas), "-i", A.ses, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k", "-shortest"]
    cmd += ["-vf", (f"scale={A.en}:-2:flags=lanczos," if A.en else "") + "scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p", "-c:v", "libx264", "-preset", A.preset, "-profile:v", "high"] + (["-b:v", A.hiz, "-maxrate", str(int(float(A.hiz[:-1]) * 1.8)) + "M", "-bufsize", str(int(float(A.hiz[:-1]) * 3)) + "M"] if A.hiz else ["-crf", str(A.crf)]) + ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", A.cikti]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE); yaz = lambda im: ff.stdin.write(np.ascontiguousarray(im[:H2, :W2]).tobytes())
    with mp.get_context("spawn").Pool(A.n) as P:
        for n, N, var in L + ek:
            onceki = None
            for f, im in zip(var, P.imap(kare, [(A.kls, n, f, W, H, A.onbellek) for f in var], chunksize=2)):
                if onceki is not None:
                    for x in ara_kare(onceki[1], im, f - onceki[0]) if f - onceki[0] > 1 else (): yaz(x)
                yaz(im); onceki = (f, im)
            for _ in range(N - 1 - onceki[0] if onceki else 0): yaz(onceki[1])
            print(n, "tamam", flush=True)
    ff.stdin.close(); assert ff.wait() == 0; print(A.cikti)


if __name__ == "__main__": main()
