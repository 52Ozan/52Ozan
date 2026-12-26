"""Eğri uzaydaki küçük geminin çevresini her karede tam boyda yeniden izler (seyrek karelerin arasında gemi akışla değil, gerçekten döner).

python yama.py d,m --cikti klasor [--faz 0/2] [--kareler 10,20]      ->  {çekim}_{kare}_y.npz: a (RGBA), kutu (x0, y0, x1, y1)
"""
import argparse, os, time
import numpy as np
from scipy import ndimage
import cek, cekimler as C, motor as M
W, H = 1920, 804


def kutu(s, pay=.22):
    """Geminin ekrandaki kutusu: gaz ve gökyüzü kapalı, yalnız gemi görünür."""
    z = dict(s["mot"]); z.update(cek.ortak(s)); a = M.render(480, 201, s["G"], s["ax"], tanx=18 / s["mm"], spp=2, stars=0, **{**z, "disc": 0, "haze": 0, "sky": 0})[..., :3].sum(-1); e, _ = ndimage.label(ndimage.binary_dilation(a > .02 * np.sort(a.ravel())[-6], iterations=2)); g = ndimage.sum(a, e, range(1, e.max() + 1)); y, x = np.nonzero((e == int(np.argmax(g)) + 1) & (a > .02 * np.sort(a.ravel())[-6])); x0, x1, y0, y1 = x.min() * 4 - 2., x.max() * 4 + 6., y.min() * 4 - 2., y.max() * 4 + 6.      # en parlak görüntü (deliğin öte yanındaki soluk ikinci görüntü değil)
    b = max(x1 - x0, y1 - y0) * pay + 16; return np.array([x0 - b, y0 - b, x1 + b, y1 + b])


def main():
    p = argparse.ArgumentParser(); p.add_argument("cekim"); p.add_argument("--cikti", required=True); p.add_argument("--faz", default="0/1"); p.add_argument("--kareler", default=""); p.add_argument("--spp", type=int, default=9); A = p.parse_args(); os.makedirs(A.cikti, exist_ok=True); cek.motor_kur(); fa, fb = map(int, A.faz.split("/")); AD = 12
    for ad in A.cekim.split(","):
        n = int(round(C.SURE[ad] * C.FPS)); L = [int(x) for x in A.kareler.split(",")] if A.kareler else list(range(n)); m = (len(L) + fb - 1) // fb; L = L[fa * m:(fa + 1) * m]; K, E = {}, {}
        for f in L:
            yol = f"{A.cikti}/{ad}_{f:04d}_y.npz"
            if os.path.exists(yol): continue
            t0 = time.time(); i = f // AD * AD; u = (f - i) / AD
            for k in (i, i + AD):                                          # kutu ve ışık haritası seyrek hesaplanır, arası karıştırılır
                if k not in K: s = C.durum(ad, min(k / C.FPS, C.SURE[ad])); E[k] = cek.harita_uzak(s); M.gemi_isik(E[k]); K[k] = kutu(s)
            for k in [k for k in K if k < i]: K.pop(k); E.pop(k)
            q = K[i] * (1 - u) + K[i + AD] * u; q = np.array([max(0, np.floor(q[0])), max(0, np.floor(q[1])), min(W, np.ceil(q[2])), min(H, np.ceil(q[3]))], int); M.gemi_isik(E[i] * (1 - u) + E[i + AD] * u); s, s1 = C.durum(ad, f / C.FPS), C.durum(ad, min((f + .5) / C.FPS, C.SURE[ad])); z = dict(s["mot"]); z.update(cek.ortak(s)); z.update(time1=s1["zaman"], fall1=s1["dus"], stars=0)
            a = M.render(W, H, s["G"], s["ax"], pos1=s1["G"], ax1=s1["ax"], tanx=18 / s["mm"], spp=A.spp, adapt=3, seed=f + 1, crop=tuple(int(v) for v in q), **z); np.savez(yol[:-4] + ".g.npz", a=np.minimum(np.nan_to_num(a), 1e4).astype(np.float16), kutu=q); os.replace(yol[:-4] + ".g.npz", yol); print(f"KARE {ad} {f}/{n} yama {q[2] - q[0]}x{q[3] - q[1]} {time.time() - t0:.2f}", flush=True)


if __name__ == "__main__": main()
