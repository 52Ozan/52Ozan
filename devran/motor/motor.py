"""DEVRAN motorunun Python arayüzü."""
import ctypes, math, os, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OFF, N = {}, 0
for ad, k in re.findall(r"P\((\w+),(\d+)\)", open(os.path.join(HERE, "params.def")).read()):
    OFF[ad] = (N, int(k)); N += int(k)
lib = ctypes.CDLL(os.path.join(HERE, "libdevran.so")); V, I, D = ctypes.c_void_p, ctypes.c_int, ctypes.c_double
for ad, tur in dict(dv_render=[V, V], dv_buyut=[V, I, I, V, I, I], dv_disk=[V, I, I, I, I], dv_yakin=[D, D, D, D, I, I, I, I, D, D], dv_disk_kaydet=[V], dv_disk_yukle=[V, V, I, I, I],
                    dv_gurultu=[V, ctypes.c_long, I, ctypes.c_float, ctypes.c_float, I, I, V], dv_gok=[V, I, I], dv_gal=[V], dv_yildiz_ekle=[V, I], dv_init=[I], dv_gemi_yukle=[I, V, I, V, I, V], dv_gemi_isik=[V, I, I]).items(): getattr(lib, ad).argtypes = tur; getattr(lib, ad).restype = None
lib.dv_disk_kaydet.restype = ctypes.c_long; lib.dv_isco.restype = D; lib.dv_isco.argtypes = [D]
assert lib.dv_nparam() == N, "params.def ile kütüphane uyuşmuyor: derle.sh"

DISK = dict(spin=.6, rin=6.2, rout=27., hr=.026, flare=.35, yas=450., gird=.05, bukum=1.5, karsit=2.5, toz=1.0, tohum=7, kgaz=2.2, ktoz=2.8)
SIRA = ("spin", "rin", "rout", "hr", "flare", "yas", "gird", "bukum", "karsit", "toz", "tohum", "kgaz", "ktoz")
BASE = dict(
    spp=2, seed=1, proj=0, spin=.6, fall0=0, fall1=0, vel0=(0, 0, 0), vel1=(0, 0, 0), tanx=math.tan(math.radians(20)), shx=0, shy=0, time0=0, time1=0,
    disc=1, dens=5.0, emis=3.0, tin=5400, pT=.50, pB=2.7, beam=1.5, gsh=.7, sac=2.0, sacT=4700, tozk=1.0, orta=1.4, gazsac=.55,
    haze=.0009, hazeT=4600, hazeh=.45, samp=.30, gecik=1., ince=1., serit=1., sky=.05, stars=.5, starpsf=.62, skygsh=1.,
    grid=0, gdepth=9., gcell=2 * math.pi / 60, gwidth=.095, grmax=60, gtwist=3., gphase=0, gflow=0, gcol=(.22, .72, 1.), gcol2=(1., .42, .12), gopac=0, gz0=-1.2,
    eta=.13, maxit=420, resc=260., adapt=0, yumusak=1., gemi=0, gemip=(0, 0, 0), gemiR=np.eye(3), gemia=0, gemis=.02, gemiisik=(1, 1, 1), gemiort=1, gemipar=1,
    nehir=0, nehirt=0, nehirr=60, nehirs=1.2, nehirop=0, nehircol=(.10, .55, .72), nehircol2=(.75, .95, 1.))


def disk_kur(nu=2048, nv=640, nw=40, adim=18, saklama=None, **kw):
    """Diski pişirir; 'saklama' klasörü verilirse sonucu dosyada tutup sonraki açılışta doğrudan yükler."""
    d = dict(DISK); d.update(kw); a = np.array([d[k] for k in SIRA], float)
    if saklama:
        import hashlib
        kim = hashlib.sha1(repr((sorted(d.items()), nu, nv, nw, adim, os.path.getmtime(os.path.join(HERE, "disk.h")))).encode()).hexdigest()[:12]; yol = os.path.join(saklama, f"disk_{kim}.raw")
        if os.path.exists(yol): m = np.memmap(yol, np.uint32, "r"); lib.dv_disk_yukle(a.ctypes.data, m.ctypes.data, nu, nv, nw); return d
    lib.dv_disk(a.ctypes.data, nu, nv, nw, adim)
    if saklama: b = np.empty(lib.dv_disk_kaydet(None) // 4, np.uint32); lib.dv_disk_kaydet(b.ctypes.data); b.tofile(yol + f".{os.getpid()}"); os.replace(yol + f".{os.getpid()}", yol)
    return d


def yakin_kur(fi0, fi1, r0, r1, nu, nv, nw, adim=20, kgaz=DISK["kgaz"], ktoz=DISK["ktoz"]): lib.dv_yakin(fi0, fi1, r0, r1, nu, nv, nw, adim, kgaz, ktoz)


def gemi_yukle(yol):
    """gemi_aktar.py'nin yazdığı örgüyü eğri uzay izleyicisine verir."""
    z = np.load(yol)
    for k in (0, 1): v, f, a = (np.ascontiguousarray(z[f"{h}{k}"]) for h in "VFA"); lib.dv_gemi_yukle(k, v.ctypes.data, len(v), f.ctypes.data, len(f), a.ctypes.data)


def gemi_isik(e): e = np.ascontiguousarray(e, np.float32); assert e.shape[2] == 4; lib.dv_gemi_isik(e.ctypes.data, e.shape[1], e.shape[0])


def duz_kur(U, F):
    """Duran üçgen ağı (köşeler, yüzler): düz uzayda derinlik için. Döner: sahne numarası."""
    U, F = np.ascontiguousarray(U, np.float32), np.ascontiguousarray(F, np.int32); lib.dv_duz_kur.argtypes = [V, I, V, I]; return lib.dv_duz_kur(U.ctypes.data, len(U), F.ctypes.data, len(F))
def duz_derinlik(no, goz, ax, k, w, h):
    """Her pikselin ileri doğrultudaki uzaklığı. ax satırları: sağ, yukarı, ileri; k: odak uzaklığı (piksel)."""
    o, x, Z = np.ascontiguousarray(goz, np.float64), np.ascontiguousarray(ax, np.float64), np.empty((h, w), np.float32); lib.dv_duz_derinlik.argtypes = [I, V, V, D, I, I, V]; lib.dv_duz_derinlik.restype = None; lib.dv_duz_derinlik(no, o.ctypes.data, x.ctypes.data, float(k), w, h, Z.ctypes.data); return Z


def look(pos, target, up=(0, 0, 1), roll=0.0):
    """Kamera eksenleri: sağ, yukarı, ileri (satırlar)."""
    f = np.asarray(target, float) - np.asarray(pos, float); f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f); c, s = math.cos(roll), math.sin(roll)
    return np.array([c * r + s * u, c * u - s * r, f]).ravel()


def render(w, h, pos, ax, pos1=None, ax1=None, crop=None, taban=None, **kw):
    p = np.zeros(N); d = dict(BASE); d.update(kw); d.update(w=w, h=h, pos0=pos, ax0=ax, pos1=pos if pos1 is None else pos1, ax1=ax if ax1 is None else ax1)
    for a in ("time", "fall", "vel"):
        if a + "1" not in kw: d[a + "1"] = d[a + "0"]
    x0, y0, x1, y1 = crop or (0, 0, w, h); d.update(x0=x0, y0=y0, x1=x1, y1=y1)
    for k, v in d.items(): o, n = OFF[k]; p[o:o + n] = np.ravel(v)
    out = np.zeros((y1 - y0, x1 - x0, 4), np.float32) if taban is None else np.ascontiguousarray(taban, np.float32).copy()
    assert out.shape == (y1 - y0, x1 - x0, 4); lib.dv_render(p.ctypes.data, out.ctypes.data); return out


def buyut(a, w, h):
    a = np.ascontiguousarray(a, np.float32); o = np.zeros((h, w, 4), np.float32); lib.dv_buyut(a.ctypes.data, a.shape[1], a.shape[0], o.ctypes.data, w, h); return o


def render_hizli(w, h, pos, ax, oran=.75, stars=1., **kw):
    """Gaz ve gökyüzü 'oran' ölçeğinde, yıldızlar tam çözünürlükte."""
    a = buyut(render(int(round(w * oran)), int(round(h * oran)), pos, ax, stars=0, **kw), w, h); kw["spp"] = 0; return render(w, h, pos, ax, stars=stars, taban=a, **kw)
