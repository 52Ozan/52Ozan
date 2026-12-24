"""Gökyüzü: gerçek yıldız kataloğu (d3-celestial / Hipparcos-Tycho, BSD-3) + prosedürel sönük yıldızlar ve gaz bulutları."""
import numpy as np, json, sys
from scipy.ndimage import gaussian_filter, map_coordinates
import fizik as F
W, H = 4096, 2048
rng = np.random.default_rng(52)

def kure_fbm(D, f0, okt, seed, ridge=False, pers=0.55):
    """Küre üstünde dikişsiz 3B gürültü (rastgele ızgara + kübik ara değer)"""
    r = np.random.default_rng(seed); n = 64; out = np.zeros(D.shape[:-1], np.float32); amp = 1; tot = 0
    for o in range(okt):
        g = r.standard_normal((n,n,n)).astype(np.float32); q = (D*f0*2**o + r.uniform(0,n,3)).reshape(-1,3).T % n
        v = map_coordinates(g, q, order=1, mode='grid-wrap').reshape(out.shape)
        v = (1.2-2*np.abs(v)) if ridge else v
        out += amp*v; tot += amp*amp; amp *= pers
    return out/np.sqrt(tot)
def donme(ax, an):
    ax = np.array(ax,float)/np.linalg.norm(ax); K = np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+np.sin(an)*K+(1-np.cos(an))*K@K

def main(cel, cikti):
    # ekvator -> galaktik
    G = np.array([[-0.0548755604,-0.8734370902,-0.4838350155],[0.4941094279,-0.4448296300,0.7469822445],[-0.8676661490,-0.1980763734,0.4559837762]])
    # galaksi düzlemini kara deliğin arkasına, diske eğik yerleştir (galaksi merkezi -y yönünde)
    Rg = donme((0,1,0), np.radians(38)) @ donme((0,0,1), np.radians(-90))
    v, u = np.mgrid[0:H//2, 0:W//2]; lon = (u+.5)/(W//2)*2*np.pi; th = (v+.5)/(H//2)*np.pi
    D = np.stack([np.sin(th)*np.cos(lon), np.sin(th)*np.sin(lon), np.cos(th)], -1)
    g = D @ Rg                                      # galaktik yön (satır vektörü: Rg^T g)
    b = np.arcsin(np.clip(g[...,2],-1,1)); l = np.arctan2(g[...,1], g[...,0])
    w1 = kure_fbm(g, 2.2, 5, 1); w2 = kure_fbm(g, 5, 6, 2); dust = kure_fbm(g, 3.2, 8, 3, ridge=True, pers=.62); clumps = kure_fbm(g, 9, 7, 4)
    bb = b + 0.05*w1
    bulge = np.exp(-(l/0.42)**2-(bb/0.20)**2)
    disk = np.exp(-np.abs(bb)/(0.085+0.05*np.exp(-(l/0.9)**2)))*(0.32+0.68*np.exp(-(l/1.3)**2))
    lum = (disk*(1+0.30*w2+.25*clumps)+1.5*bulge*(1+.12*clumps)).clip(0)
    ext = np.exp(-np.maximum(0, 1.15*dust+0.35*w2+0.55)*2.3*np.exp(-(np.abs(bb-0.012)/0.075)**1.4))
    warm = np.array([1.0,0.80,0.58]); cool = np.array([0.66,0.80,1.0]); mix = np.clip(0.30+0.9*np.exp(-(l/0.7)**2-(bb/.2)**2),0,1)[...,None]
    sky = (lum*1.0)[...,None]*(warm*mix+cool*(1-mix)); e = ext[...,None]; sky = sky*np.concatenate([e**0.75,e,e**1.35],-1)
    # salma bulutsuları: zümrüt ve mor (özgün palet)
    neb = np.exp(-(np.abs(bb)/0.16)**1.5)*np.clip(kure_fbm(g,4.0,7,7)-1.15,0,None)**1.4; neb2 = np.exp(-(np.abs(bb)/0.22)**1.5)*np.clip(kure_fbm(g,3.0,7,11)-1.25,0,None)**1.4
    sky += neb[...,None]*np.array([.85,.20,.34])*.55+neb2[...,None]*np.array([.12,.50,.52])*.5
    sky = sky**1.25*1.15; sky += 0.004*(1+.5*w1[...,None])*np.array([.55,.72,1.0])
    sky = sky.astype(np.float32); sky = np.repeat(np.repeat(sky,2,0),2,1); sky = np.stack([gaussian_filter(sky[...,c],1.0,mode=('nearest','wrap')) for c in range(3)],-1)
    # yıldızlar
    d = json.load(open(cel))['features']; mag = np.array([float(x['properties']['mag']) for x in d]); bv = np.array([float(x['properties']['bv'] or 0.6) for x in d])
    ll = np.radians(np.array([x['geometry']['coordinates'][:2] for x in d],float)); eq = np.stack([np.cos(ll[:,1])*np.cos(ll[:,0]),np.cos(ll[:,1])*np.sin(ll[:,0]),np.sin(ll[:,1])],-1)
    dirs = (eq @ G.T) @ Rg.T; bv = np.clip(bv,-.35,2.0); T = 4600*(1/(0.92*bv+1.7)+1/(0.92*bv+0.62)); fl = 10**(-0.4*(np.maximum(mag,-1)-6.0))
    # sönük yıldızlar: samanyolu yoğunluğuyla
    N = 1500000; q = rng.standard_normal((N,3)); q /= np.linalg.norm(q,axis=1,keepdims=True)
    iv = np.clip((np.arccos(q[:,2])/np.pi*(H//2)).astype(int),0,H//2-1); iu = ((np.arctan2(q[:,1],q[:,0])/(2*np.pi)%1)*(W//2)).astype(int)%(W//2)
    pr = np.clip(0.10+0.9*(lum*ext)[iv,iu]/0.8,0,1); q = q[rng.random(N)<pr]; m2 = 8.3+np.log10(rng.random(len(q))*(10**(0.42*4.2)-1)+1)/0.42; T2 = np.exp(rng.normal(np.log(5600),.33,len(q))).clip(2800,22000)
    dirs = np.concatenate([dirs,q]); fl = np.concatenate([fl,10**(-0.4*(m2-6.0))]); T = np.concatenate([T,T2])
    col = F.kara_cisim_rgb(np.round(T,-2)) if len(T) < 2000 else None
    tt = np.arange(2000,45001,50.); ct = F.kara_cisim_rgb(tt); col = ct[np.clip(((T-2000)/50).astype(int),0,len(tt)-1)]
    col = 0.35+0.65*col if False else col**1.0
    yild = np.concatenate([dirs,col*fl[:,None]],1).astype(np.float32)
    np.savez(cikti, gok=sky.astype(np.float16), yildiz=yild); print('gökyüzü', sky.shape, 'en yüksek', sky.max(), 'yıldız', len(yild))
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
