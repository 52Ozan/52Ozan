"""Zifir motorunun Python arayüzü (Blender eklentisi ve denemeler bunu kullanır)."""
import ctypes, math, os, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OFF, N = {}, 0
for name, cnt in re.findall(r"P\((\w+),(\d+)\)", open(os.path.join(HERE, "params.def")).read()):
    OFF[name] = (N, int(cnt)); N += int(cnt)
lib = ctypes.CDLL(os.path.join(HERE, "libzifir.so"))
lib.zifir_render.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
lib.zifir_buyut.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]; lib.zifir_buyut.restype = None
lib.zifir_isco.restype = ctypes.c_double; lib.zifir_isco.argtypes = [ctypes.c_double]
assert lib.zifir_nparam() == N

BASE = dict(
    spp=4, seed=1, proj=0, spin=0.90, fall0=0, fall1=0, vel0=(0, 0, 0), vel1=(0, 0, 0),
    tanx=math.tan(math.radians(20)), shx=0, shy=0, time0=0, time1=0,
    disc=1, rin=2.9, rout=19.0, hr=0.022, flare=0.10, dens=1.0, emis=1.0, tin=7200, pT=0.62, pB=1.35,
    beam=2.2, gsh=1.0, dust=1.3, yarik=0.0, ncell=9, kcell=3.2, spiral=5.0, age0=8.0, period=0, contrast=1.0, samp=0.42, haze=0.02,
    sky=0.10, stars=1.0, starpsf=0.62, skygsh=1.0,
    grid=0, gdepth=5.0, gcell=2 * math.pi / 48, gwidth=0.10, grmax=60, gtwist=0.0, gphase=0, gflow=0,
    gcol=(0.25, 0.75, 1.0), gcol2=(1.0, 0.35, 0.10), gopac=0.0, gz0=0.0,
    eta=0.10, maxit=420, resc=260.0, adapt=0, yumusak=0)


def look(pos, target, up=(0, 0, 1), roll=0.0):
    """Kamera eksenleri: sağ, yukarı, ileri (satırlar)."""
    f = np.asarray(target, float) - np.asarray(pos, float); f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
    c, s = math.cos(roll), math.sin(roll)
    return np.array([c * r + s * u, c * u - s * r, f]).ravel()


def render(w, h, pos, ax, pos1=None, ax1=None, crop=None, taban=None, **kw):
    p = np.zeros(N)
    d = dict(BASE); d.update(kw)
    d.update(w=w, h=h, pos0=pos, ax0=ax, pos1=pos if pos1 is None else pos1, ax1=ax if ax1 is None else ax1)
    if "time1" not in kw: d["time1"] = d["time0"]
    if "fall1" not in kw: d["fall1"] = d["fall0"]
    if "vel1" not in kw: d["vel1"] = d["vel0"]
    x0, y0, x1, y1 = crop or (0, 0, w, h)
    d.update(x0=x0, y0=y0, x1=x1, y1=y1)
    for k, v in d.items():
        o, n = OFF[k]; p[o:o + n] = v
    out = np.zeros((y1 - y0, x1 - x0, 4), np.float32) if taban is None else np.ascontiguousarray(taban, np.float32).copy()
    assert out.shape == (y1 - y0, x1 - x0, 4), "hazır görüntü kareyle aynı boyda olmalı"
    lib.zifir_render(p.ctypes.data, out.ctypes.data)
    return out


def buyut(a, w, h):
    a = np.ascontiguousarray(a, np.float32); o = np.zeros((h, w, 4), np.float32); lib.zifir_buyut(a.ctypes.data, a.shape[1], a.shape[0], o.ctypes.data, w, h); return o


def render_hizli(w, h, pos, ax, oran=.75, stars=1., **kw):
    """Gaz ve gökyüzü 'oran' ölçeğinde, yıldızlar tam çözünürlükte."""
    a = buyut(render(int(round(w * oran)), int(round(h * oran)), pos, ax, stars=0, **kw), w, h); kw["spp"] = 0; return render(w, h, pos, ax, stars=stars, taban=a, **kw)


def dondur(pos, ax, R, spin=BASE["spin"], fall=0.):
    """Aynı gözlemcinin çerçevesini döndürür: R'nin satırları, 'ax' çerçevesindeki yeni sağ, yukarı ve ileri yönlerdir.

    Bükülmüş uzayda "dik" olmak metriğe bağlıdır: yönleri koordinatlarda döndürmek az da olsa kayma yapar.
    Birbirine eklenecek görüntüler (küp yüzleri) bu yüzden tek bir yerel çerçeveden türetilir.
    """
    x, y, z = map(float, pos); a = spin; b = x * x + y * y + z * z - a * a; r2 = .5 * (b + math.sqrt(b * b + 4 * a * a * z * z)); r = math.sqrt(r2)
    f = 2 * r / (r2 + a * a * z * z / r2); l = np.array([1, (r * x + a * y) / (r2 + a * a), (r * y - a * x) / (r2 + a * a), z / r]); g = np.diag([-1., 1, 1, 1]) + f * np.outer(l, l)
    al = 1 / math.sqrt(1 + f); un = np.array([al * (1 + f), *(-al * f * l[1:])]); us = np.array([1 / math.sqrt(-g[0, 0]), 0, 0, 0]) if g[0, 0] < -1e-6 else un
    u = (1 - fall) * us + fall * un; u /= math.sqrt(-u @ g @ u); E = np.zeros((3, 4)); E[:, 1:] = np.reshape(ax, (3, 3)); yapilan = []
    for k in (2, 1, 0):
        v = E[k] + (E[k] @ g @ u) * u
        for j in yapilan: v = v - (v @ g @ E[j]) * E[j]
        E[k] = v / math.sqrt(v @ g @ v); yapilan.append(k)
    V = np.reshape(R, (3, 3)) @ E; return (V[:, 1:] - V[:, :1] / u[0] * u[1:]).ravel()
