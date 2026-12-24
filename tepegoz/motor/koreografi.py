"""Çekimler. Her çekim, kare başına: konum, (sağ, yukarı, ileri), koordinat hızı, koordinat zamanı, görüş açısı, pozlama (EV)."""
import os, numpy as np, fizik as F
A = 0.9; FPS = 24
def yum(x): x = np.clip(x, 0, 1); return x*x*(3-2*x)
def yum5(x): x = np.clip(x, 0, 1); return x**3*(x*(6*x-15)+10)
def kur(r, th, ph): return r*np.array([np.sin(th)*np.cos(ph), np.sin(th)*np.sin(ph), np.cos(th)])
def eksen(ileri, roll=0.0, yuk=(0, 0, 1)):
    f = ileri/np.linalg.norm(ileri); s = np.cross(f, yuk); s /= np.linalg.norm(s); u = np.cross(s, f); c, k = np.cos(roll), np.sin(roll)
    return np.array([c*s+k*u, c*u-k*s, f])
def nisan(X, dx, dy, roll):
    """Kara deliğe bak, sonra yerel olarak dx (sağa) dy (yukarı) radyan kaydır"""
    R = eksen(-X); f = R[2]*np.cos(dx)*np.cos(dy)+R[0]*np.sin(dx)*np.cos(dy)+R[1]*np.sin(dy); return eksen(f, roll)

class Cekim:
    def __init__(s, ad, sure): s.ad, s.n = ad, int(round(sure*FPS))
    def kare(s, i): raise NotImplementedError
def D(x): return np.radians(x)

class Uzak(Cekim):
    """Karanlıkta bir göz: çok uzaktan yaklaşma"""
    def kare(s, i):
        u = i/s.n; e = u; r = 165*(1-e)+112*e; X = kur(r, D(79-3*e), D(62+5*e))
        return X, nisan(X, D(3.0*(1-yum(u*.9))), D(-0.6), D(-14)), (0,0,0), 900+4.0*i/FPS, 30., 1.1
class Genis(Cekim):
    """Büyük plan: yörüngede ağır dönüş"""
    def kare(s, i):
        u = i/s.n; r = 50-9*u; X = kur(r, D(82.5-9*yum(u)), D(96+20*u))
        return X, nisan(X, D(-1.5+3*u), D(0.4), D(8-5*u)), (0,0,0), 1200+4.0*i/FPS, 47., 0.0
class Sonda(Cekim):
    """Basat: sonda ön planda (Cycles), arkada Tepegöz"""
    def kare(s, i):
        u = i/s.n; r = 38-2.0*u; X = kur(r, D(70-1.5*u), D(150+3*u))
        return X, nisan(X, D(5.5-1.5*u), D(-1.5), D(-5)), (0,0,0), 1500+3.0*i/FPS, 40., 0.1
class Siyirma(Cekim):
    """Diskin üstünü sıyıran alçak uçuş"""
    def kare(s, i):
        u = i/s.n; r = 16.0-5.0*u; ph = D(212+30*u); th = D(83-3*u); X = kur(r, th, ph)
        return X, nisan(X, D(17-9*u), D(-1.5), D(-10+5*u)), (0,0,0), 1800+2.6*i/FPS, 62., -1.0
class Dusus(Cekim):
    """Gerçek serbest düşüş: tek kesintisiz çekim, r = 26M -> iç ufuk"""
    def __init__(s, ad, sure):
        super().__init__(ad, sure); X = kur(27., D(69), D(262)); er = X/np.linalg.norm(X); ep = np.array([-np.sin(D(262)), np.cos(D(262)), 0])
        s.sol, s.pt = F.serbest_dusus(A, X, F.dort_hiz(A, X, -.17*er+.012*ep), .585); s.T = s.sol.t[-1]
        s.ufuk = F.ufuklar(A)[0]; s.nisan = None
    def kalan(s, i):
        """film zamanı -> yutulmaya kalan öz zaman (üstel: her saniye aynı oranda yaklaşır)"""
        u = np.clip(i/s.n, 0, 1); L0, L1 = np.log(s.T), np.log(0.042)
        return np.exp(L0+(L1-L0)*(0.86*u+0.14*u*u)) if u < 1 else 0.042
    def durum(s, i):
        tau = max(s.T-s.kalan(i), 0.0); y = s.sol.sol(tau); d = F.geodezik_turev(A, y, s.pt); return tau, y, d
    def kare(s, i):
        tau, y, d = s.durum(i); X = y[1:4]; r = F.ks(A, X)[0]; v = d[1:4]/d[0]; u = i/s.n
        fov = np.interp(np.log(r), np.log([.6, s.ufuk, 3, 8, 27]), [118, 104, 82, 62, 50])
        R = eksen(-X); m = s.nisan[int(np.clip(i, 0, s.n))] if s.nisan is not None else np.array([0, 0, 1.])
        # kadraj: önce gölge üstte ve solda, içeri girerken tam ortada
        k = yum(u/0.62); hx, hy = D(3.0)*(1-k), D(-4.5)*(1-k)
        f = m[0]*R[0]+m[1]*R[1]+m[2]*R[2]; B = eksen(f, 0.0); f = B[2]+np.tan(hx)*B[0]+np.tan(hy)*B[1]
        return X, eksen(f, D(-7+9*np.sin(2.2*u)+26*yum((u-.45)/.55))), v, 2100+y[0], fov, 0.0
def beyaz(r):  # kamera beyaz dengesi: düşerken mavi kaymayı kısmen dengeler
    return float(np.interp(np.log(r), np.log([.6, 1.44, 2.2, 4, 8, 16, 27]), [.50, .40, .36, .42, .56, .78, 1.0]))
CEKIMLER = [Uzak('uzak', 11), Genis('genis', 13), Sonda('sonda', 10), Siyirma('siyirma', 9), Dusus('dusus', 28)]
