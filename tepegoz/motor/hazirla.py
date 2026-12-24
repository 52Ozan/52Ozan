"""Ön hesap (scipy ister): düşüş yörüngesi, gölgenin görünür merkezi, otomatik pozlama ve iç ufuk parlaması.
Çıktı kareler.npz: her çekim için konum, eksenler, hız, zaman, fov, ev, wb, flash. Blender yalnızca bu dosyayı okur."""
import numpy as np, sys, kerr as K, fizik as F, koreografi as Q
from scipy.ndimage import gaussian_filter1d
def golge_merkezi(M, d):
    W, H = 192, 96
    lon = ((np.arange(W)+.5)/W-.5)*2*np.pi; lat = (.5-(np.arange(H)+.5)/H)*np.pi; LO, LA = np.meshgrid(lon, lat)
    N = np.stack([np.cos(LA)*np.sin(LO), np.sin(LA), np.cos(LA)*np.cos(LO)], -1); w = np.cos(LA); idx = np.arange(0, d.n+1, 6); m = []
    for i in idx:
        tau, y, dd = d.durum(i); X = y[1:4]; v = dd[1:4]/dd[0]; T = F.tetrad(Q.A, X, F.dort_hiz(Q.A, X, v), *Q.eksen(-X))
        im, ax = M.ciz(W, H, (X, T, 0.), (X, T, 0.), 1, 1, pano=True, aa=0, stargain=0, aux=True, disk=dict(rout=.01, stream=0., jet=0.))
        c = (N*(w*(ax[..., 3] < 0))[..., None]).sum((0, 1)); m.append(c/np.linalg.norm(c))
    m = np.array(m); m = np.stack([np.interp(np.arange(d.n+1), idx, m[:, k]) for k in range(3)], -1); m = gaussian_filter1d(m, 14, axis=0, mode='nearest'); return m/np.linalg.norm(m, axis=1, keepdims=True)
def yumusak(x): x = np.clip(x, 0, 1); return x*x*(3-2*x)
def olc(im):
    """pozlama: orta tonlar ile parlakların dengesi"""
    L = im[..., :3] @ [.2126, .7152, .0722]; p, q = np.percentile(L, 80)+1e-3, np.percentile(L, 97)+1e-3; return .5*np.log2(.30/p)+.5*np.log2(2.0/q)
def main(lib, gok, cikti):
    M = K.Motor(lib, gok); d = Q.CEKIMLER[-1]; d.nisan = golge_merkezi(M, d); o = {}
    for c in Q.CEKIMLER:
        A = {k: [] for k in ('X','R','v','t','fov','ev','wb','flash','flashw','flashd')}; mev = []; idx = list(range(0, c.n+1, 12))
        for i in range(c.n+1):
            X, R, v, t, fov, ev = c.kare(i); r = F.ks(Q.A, X)[0]; ds = isinstance(c, Q.Dusus); wb = Q.beyaz(r) if ds else 1.0
            if i in idx:
                tx = np.tan(np.radians(fov/2)); T = F.tetrad(Q.A, X, F.dort_hiz(Q.A, X, v), *R); mev.append(olc(M.ciz(240, 100, (X, T, t), (X, T, t), tx, tx*100/240, aa=0, stargain=0, disk=dict(wb=wb))))
            fl, fw, fd = 0., .3, (0., 0., 1.)
            if ds:   # iç ufuk: son 2,6 saniyede gölgenin içi mavi kaymış ışıkla dolar
                k = np.clip((i-(c.n-2.6*Q.FPS))/(2.6*Q.FPS), 0, 1); fl = k; fw = .006*np.exp(5.8*k)
                g = c.nisan[i]; B = Q.eksen(-X); w = g @ B; fd = tuple(R @ w)
            for k_, val in zip(A, (X, R, v, t, fov, ev, wb, fl, fw, fd)): A[k_].append(val)
        e = np.interp(np.arange(c.n+1), idx, gaussian_filter1d(np.array(mev), 2.2, mode='nearest')); e = np.minimum(e, .75)
        A = {k: np.array(x, float) for k, x in A.items()}; A['ev'] = A['ev']+e
        if A['flash'].any():
            g = A['flash']; A['flash'] = np.where(g > 0, 5*yumusak(g/.12)*(1+9*g**2), 0)*2.0**(-A['ev'])
        for k, x in A.items(): o[f'{c.ad}_{k}'] = x.astype(np.float64)
        print(f"{c.ad}: {c.n} kare, EV {A['ev'][0]:.2f} .. {A['ev'].min():.2f} .. {A['ev'][-1]:.2f}, r son {F.ks(Q.A, A['X'][-1])[0]:.3f}")
    # telemetri: ufka / iç ufka kalan öz zaman (M birimi)
    tk = []; import scipy.optimize as so
    th = so.brentq(lambda q: F.ks(Q.A, d.sol.sol(q)[1:4])[0]-d.ufuk, 0, d.T)
    for i in range(d.n+1): tk.append((th-d.durum(i)[0], F.ks(Q.A, d.durum(i)[1][1:4])[0]))
    o['telemetri'] = np.array(tk); o['adlar'] = np.array([c.ad for c in Q.CEKIMLER]); o['n'] = np.array([c.n for c in Q.CEKIMLER]); i = int(np.argmin(np.abs(o['telemetri'][:, 0]))); print('ufuk geçişi: çekim karesi', i, f'({i/Q.FPS:.1f}. sn)')
    np.savez(cikti, **o)
if __name__ == '__main__': main(*sys.argv[1:4])
