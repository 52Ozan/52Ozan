"""Tepegöz — Kerr fiziği (çift duyarlık, numpy). Birimler: G = c = M = 1, dönme ekseni +z, Kerr-Schild kartezyen."""
import numpy as np

def ufuklar(a):
    s = np.sqrt(1 - a*a); return 1 + s, 1 - s

def isco(a):
    z1 = 1 + (1-a*a)**(1/3)*((1+a)**(1/3) + (1-a)**(1/3)); z2 = np.sqrt(3*a*a + z1*z1)
    return 3 + z2 - np.sqrt((3-z1)*(3+z1+2*z2))

def ks(a, X):
    """r, f, l_mu (kovaryant, l_t = 1)"""
    x, y, z = X; b = x*x + y*y + z*z - a*a
    r = np.sqrt(0.5*(b + np.sqrt(b*b + 4*a*a*z*z)))
    f = 2*r**3/(r**4 + a*a*z*z)
    return r, f, np.array([1.0, (r*x + a*y)/(r*r+a*a), (r*y - a*x)/(r*r+a*a), z/r])

ETA = np.diag([-1.0, 1, 1, 1])
def metrik(a, X):
    _, f, l = ks(a, X); return ETA + f*np.outer(l, l)
def metrik_ters(a, X):
    _, f, l = ks(a, X); L = ETA @ l; return ETA - f*np.outer(L, L)

def dort_hiz(a, X, v):
    """Koordinat hızı v = dx/dt -> normalize 4-hız (zamansı değilse sönümler)"""
    g = metrik(a, X); v = np.array(v, float)
    for _ in range(60):
        w = np.concatenate([[1.0], v]); n = w @ g @ w
        if n < -1e-6: return w/np.sqrt(-n)
        v = 0.9*v - 0.1*ks(a, X)[2][1:]
    raise ValueError('zamansı hız bulunamadı')

def tetrad(a, X, u, sag, yukari, ileri):
    """Gram-Schmidt: e0=u, sonra ileri, yukarı, sağ. Dönüş: 4x4 satırlar e0,e1(sağ),e2(yukarı),e3(ileri)"""
    g = metrik(a, X); dot = lambda p, q: p @ g @ q
    es = []
    for v in (ileri, yukari, sag):
        w = np.concatenate([[0.0], np.array(v, float)]); w = w + u*dot(u, w)
        for e in es: w = w - e*dot(e, w)
        es.append(w/np.sqrt(dot(w, w)))
    return np.array([u, es[2], es[1], es[0]])

def hiz_tablosu(a, r0=0.3, r1=70.0, n=4096):
    """Disk gazı: ISCO dışında dairesel Kepler, içinde ISCO enerjisiyle dalış. Sütunlar u^t, u^R, u^phi (KS)"""
    r = np.linspace(r0, r1, n); out = np.zeros((n, 3)); ri = isco(a)
    def dairesel(r):
        Om = 1/(r**1.5 + a); w2 = r*r + a*a
        gtt = -1 + 2/r; gtp = -2*a/r; gpp = w2 + 2*a*a/r
        ut = 1/np.sqrt(-(gtt + 2*gtp*Om + gpp*Om*Om)); return ut, ut*Om, -(gtt+gtp*Om)*ut, (gtp+gpp*Om)*ut
    c = r >= ri
    ut, up, _, _ = dairesel(r[c]); out[c, 0] = ut; out[c, 2] = up
    _, _, E, L = dairesel(np.array(ri)); q = r[~c]
    P = E*(q*q+a*a) - a*L; K = q*q + (L-a*E)**2; D = q*q - 2*q + a*a
    R = np.sqrt(np.maximum(P*P - D*K, 0)); w2 = q*q + a*a
    ur = -R/q**2
    uph = (L - a*E + a*K/(P+R))/q**2
    utt = (a*(L-a*E) + P + 2*q*K/(P+R))/q**2
    out[~c, 0] = utt; out[~c, 1] = ur*q/np.sqrt(w2); out[~c, 2] = uph - ur*a/w2
    return out.astype(np.float32), r0, (r1-r0)/(n-1)

def geodezik_turev(a, s, pt):
    """s = (t,x,y,z,px,py,pz); H = 1/2 g^{mn}p_m p_n"""
    X = s[1:4]; p = s[4:7]; x, y, z = X; r, f, l = ks(a, X); l = l[1:]
    S = -pt + l @ p; r2 = r*r; rho2 = r2 + a*a; Sig = r2 + a*a*z*z/r2
    dr = np.array([r*x/Sig, r*y/Sig, z*rho2/(r*Sig)])
    df = f*(3/r - 4*r**3/(r**4+a*a*z*z))*dr; df[2] -= f*2*a*a*z/(r**4+a*a*z*z)
    A = (x*p[0]+y*p[1])/rho2 - 2*r*(l[0]*p[0]+l[1]*p[1])/rho2 - z*p[2]/r2
    B = np.array([(r*p[0]-a*p[1])/rho2, (a*p[0]+r*p[1])/rho2, p[2]/r])
    dp = 0.5*S*S*df + f*S*(A*dr + B)
    return np.concatenate([[-pt + f*S], p - f*S*l, dp])

def serbest_dusus(a, X0, u0, rson, tol=1e-10):
    """u0 4-hızıyla bırakılan gözlemci. Dönüş: tau, durum (t,x,y,z,px,py,pz), pt"""
    from scipy.integrate import solve_ivp
    p = metrik(a, X0) @ u0; pt = p[0]
    s0 = np.concatenate([[0.0], X0, p[1:]])
    ev = lambda tau, s: ks(a, s[1:4])[0] - rson
    ev.terminal = True
    sol = solve_ivp(lambda tau, s: geodezik_turev(a, s, pt), (0, 5000), s0, method='DOP853', rtol=tol, atol=tol, events=ev, dense_output=True)
    return sol, pt

# ---------------------------------------------------------------- kara cisim rengi
def _cie(l):
    g = lambda x, m, s1, s2: np.exp(-0.5*((x-m)/np.where(x < m, s1, s2))**2)
    return (1.056*g(l,599.8,37.9,31.0)+0.362*g(l,442.0,16.0,26.7)-0.065*g(l,501.1,20.4,26.2),
            0.821*g(l,568.8,46.9,40.5)+0.286*g(l,530.9,16.3,31.1),
            1.217*g(l,437.0,11.8,36.0)+0.681*g(l,459.0,26.0,13.8))
def kara_cisim_rgb(T):
    """Parlaklığı 1'e normalize doğrusal Rec.709"""
    T = np.atleast_1d(np.asarray(T, float)); l = np.linspace(380, 780, 201); x, y, z = _cie(l)
    B = 1/(l[None]**5)*1e13/(np.expm1(np.minimum(1.4387769e7/(l[None]*T[:, None]), 600)))
    X, Y, Z = (B*x).sum(1), (B*y).sum(1), (B*z).sum(1); X, Z = X/Y, Z/Y; Y = np.ones_like(X)
    M = np.array([[3.2406,-1.5372,-0.4986],[-0.9689,1.8758,0.0415],[0.0557,-0.2040,1.0570]])
    rgb = np.maximum((M @ np.array([X, Y, Z])).T, 0)
    return rgb/ (rgb @ np.array([0.2126,0.7152,0.0722]))[:, None]
def bb_tablosu(n=512, T0=700., T1=60000., doygunluk=1.75):
    """doygunluk > 1: film grenajı — kara cisim renginin tonu korunur, doygunluğu artar"""
    l = np.linspace(np.log(T0), np.log(T1), n); c = kara_cisim_rgb(np.exp(l))
    c = np.maximum(c, 2e-3)**doygunluk; c = c/(c @ np.array([0.2126,0.7152,0.0722]))[:, None]
    # Tepegöz paleti: soğuk gazda turuncu yerine kızıl-mor (hidrojenin H-alfa ışımasına öykünür)
    k = 1/(1+np.exp((np.exp(l)-4500)/700))[:, None]; c = c*(1-k) + k*(c*np.array([1.10, .44, .95]) + np.array([.10, .0, .34])*c[:, :1]*.42)
    c = c/(c @ np.array([0.2126,0.7152,0.0722]))[:, None]*(1-.25*k)
    # çok soğuk gaz: gamut dışı kırmızıyı yumuşat
    c = c/np.maximum(1, c.max(1, keepdims=True)/4.0)
    return np.ascontiguousarray(c, np.float32), float(l[0]), float(l[1]-l[0])
