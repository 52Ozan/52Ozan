"""Fizik doğrulaması: çözümler bilinen formüllerle karşılaştırılır."""
import numpy as np, sys, os
import fizik as F, kerr as K
os.environ.setdefault('KERR_LIB', '')
def bos_gok(p):
    np.savez(p, gok=np.ones((512,1024,3),np.float32), yildiz=np.array([[1,0,0,0,0,0]],np.float32))
def main(lib, tmp):
    g = os.path.join(tmp, 'bos.npz'); bos_gok(g); M = K.Motor(lib, g); ok = True
    def kontrol(ad, olc, bek, tol):
        nonlocal ok; h = abs(olc-bek)/max(abs(bek),1e-9); ok &= h < tol; print(f"{'GECTI' if h<tol else 'KALDI'}  {ad}: ölçülen {olc:.5f}, beklenen {bek:.5f} (hata %{100*h:.3f})")
    nd = dict(rin=60., rout=0.01, stream=0., jet=0.)   # disksiz
    R = 400.0
    def golge(a, inc, W=2400):
        X = np.array([R*np.sin(inc), 0, R*np.cos(inc)]); c = K.gozlemci(a, X, (0,0,0)); t = 8.0/R
        _, ax = M.ciz(W, 8, c, c, t, t*8/W, aa=0, stargain=0, aux=True, disk=dict(nd, a=a, resc=3000.)); s = ax[4,:,3] < 0
        x = (np.arange(W)+.5)/W*2-1; e = x[s]; 
        # yerel açı -> etki parametresi b = L/E: statik gözlemcide sin(açı)*r/sqrt(1-2/r)
        b = lambda th: np.sin(np.arctan(th*t))*R/np.sqrt(1-2/R)
        return b(e.min()-1/W), b(e.max()+1/W)
    lo, hi = golge(1e-4, np.pi/2); kontrol('Dönmeyen gölge yarıçapı (3√3)', (hi-lo)/2, 3*np.sqrt(3), 2e-3)
    for a in (0.6, 0.9):
        lo, hi = golge(a, np.pi/2)
        rp = [2*(1+np.cos(2/3*np.arccos(s*a))) for s in (-1, 1)]     # ileri, geri foton yörüngeleri
        b = [ (-(r**3-3*r*r+a*a*r+a*a)/(a*(r-1))) + 0 for r in rp]
        kontrol(f'a={a} gölge ileri kenarı', min(abs(lo),abs(hi)), min(abs(b[0]),abs(b[1])), 4e-3); kontrol(f'a={a} gölge geri kenarı', max(abs(lo),abs(hi)), max(abs(b[0]),abs(b[1])), 4e-3)
    # tetrad ortonormal (dışarıda ve ufkun içinde)
    for X, r in (((8.,3,2),0), ((0.9,0.6,0.5),1)):
        X = np.array(X); u = F.dort_hiz(.9, X, (0,0,0) if not r else (-.6,-.4,-.3)); T = F.tetrad(.9, X, u, (0,1,0),(0,0,1),(-1,0,0)); e = np.abs(T @ F.metrik(.9,X) @ T.T - F.ETA).max()
        ok &= e < 1e-9; print(f"{'GECTI' if e<1e-9 else 'KALDI'}  Gözlemci çerçevesi (r={F.ks(.9,X)[0]:.2f}) en büyük hata {e:.1e}")
    # gaz hızları normalize mi, ufuktan geçerken düzgün mü
    v, r0, dr = F.hiz_tablosu(.9); r = r0+dr*np.arange(len(v)); m = 0
    for k in range(20, len(v), 37):
        w = np.sqrt(r[k]**2+.81); u = np.array([v[k,0], v[k,1], w*v[k,2], 0.]); m = max(m, abs(u @ F.metrik(.9, np.array([w,0,0.])) @ u + 1))
    ok &= m < 1e-3; print(f"{'GECTI' if m<1e-3 else 'KALDI'}  Disk gazı 4-hızı normu, en büyük hata {m:.1e}")
    # düşüş: süre, dönmeyen halde analitik tau = 2/3 (r^1.5)/sqrt2
    X = np.array([0,0.,30.]); a = 1e-6; u = None; g = F.metrik(a, X)
    v = np.sqrt(2/30.); l = F.ks(a,X)[2]; ut = 1/(1-2/30.); ur = -v; ut_ks = (1 + 2/30/(1-2/30.)*ur/1.0/1.0*1.0)  # t_KS = t + 2 ln|r/2-1|
    ut_ks = ut + (2/30.)/(1-2/30.)*ur; u = np.array([ut_ks, 0, 0, ur]); sol, pt = F.serbest_dusus(a, X, u, 2.0)
    kontrol('Serbest düşüş süresi 30M → ufuk', sol.t[-1], 2/3*(30**1.5-2**1.5)/np.sqrt(2), 1e-4); kontrol('Düşen gözlemcinin enerjisi', -pt, 1.0, 1e-6)
    # ufuk geçişinde kum: aynı kare iki ayrı rastgele tohumla aynı çıkmalı (örnek aralığı gaz ayrıntısından kaba kalırsa fark büyür)
    Z = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kareler.npz')); g = lambda n: Z['dusus_'+n][460]; X = g('X'); c = (X, F.tetrad(.9, X, F.dort_hiz(.9, X, g('v')), *g('R')), g('t')); t = np.tan(np.radians(g('fov')/2)); s = 780/1920
    im = [255*(1-np.exp(-1.1*np.maximum(M.ciz(780, 380, c, c, t*s, t*s*380/780, (690/1920*2-1)*t, (1-610/804*2)*t*804/1920, aa=6, seed=q, disk=dict(wb=g('wb')))[..., :3]*2.0**g('ev'), 0)))**(1/2.2) for q in (1, 2)]
    e = np.sqrt(np.mean((im[0]-im[1])**2)/2); ok &= e < 3; print(f"{'GECTI' if e<3 else 'KALDI'}  Ufuk geçişinde görüntü gürültüsü {e:.2f}/255 (sınır 3)")
    print('SONUÇ:', 'hepsi geçti' if ok else 'HATA VAR'); return 0 if ok else 1
if __name__ == '__main__': sys.exit(main(sys.argv[1], sys.argv[2]))
