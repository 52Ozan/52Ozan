"""Bahçedeki insanların yolu: çekimin saniyesinden halkanın içindeki konuma. (Blender gerektirmez; kurgu da kullanır.)"""
import math
import numpy as np

RT = 37.2                              # zemin yarıçapı
ANA = 4.5 * math.pi / 3               # ana bloğun orta açısı


def yer4(am, x, y, z, yon):
    """Düz zemindeki (x, y, z) noktasında, yon açısına bakan yerel çerçevenin halka içindeki 4x4 matrisi."""
    a = am + x / RT; t = np.array([0, -math.sin(a), math.cos(a)]); s = np.array([-1., 0, 0]); u = np.array([0, -math.cos(a), -math.sin(a)]); M = np.eye(4); c, d = math.cos(yon), math.sin(yon); M[:3, 0] = c * t + d * s; M[:3, 1] = -d * t + c * s; M[:3, 2] = u; M[:3, 3] = np.array([-y, 0, 0]) - (RT - z) * u; return M


# yer(t) -> x, y, z, yön (düz zeminde). Kamera bloğu +X ucundan -X ucuna doğru tarar.
def _sabit(x, y, yon, z=0.): return lambda t: (x, y, z + .004 * math.sin(t * 1.7 + x), yon + .05 * math.sin(t * .9 + y * 3))
def _yuru(x0, y0, x1, y1, v, t0=0.):
    d = math.hypot(x1 - x0, y1 - y0); yon = math.atan2(y1 - y0, x1 - x0)
    return lambda t: (x0 + (x1 - x0) * v * (t - t0) / d, y0 + (y1 - y0) * v * (t - t0) / d, .018 * abs(math.sin(v * (t - t0) * 4.4)), yon + .06 * math.sin(v * (t - t0) * 4.4))
def _seksek(t):
    q = max(0., t - 4.6) / .62; i = min(int(q), 7); u = min(q - i, 1.) if i < 7 else 0.; ad = .427; z = .30 * 4 * u * (1 - u) if q > 0 else 0.; return -9.98 + ad * (i + u), .62, z + .02, .0
def _ucak(t): a = 1.05 * t + 1.2; return -6.0 + 1.25 * math.cos(a), -2.35 + 1.05 * math.sin(a), .03 * abs(math.sin(t * 9)), a + math.pi / 2 + .05


YOL = dict(bahcivan=_sabit(9.3, 1.52, math.pi * .5), sepetli=_yuru(10.4, .42, 2., .55, .75), anne=_sabit(1.95, -1.55, math.pi), dede=_sabit(-.55, -2.55, .75), nine=_sabit(1.05, -3.25, 1.9), kiz=_seksek, oglan=_sabit(-10.75, 1.15, -.2), ucak=_ucak, baba=_sabit(-7.4, 2.05, -2.0))


def matrisler(t, am=ANA):
    """Kişilerin o andaki matrisleri (halka çerçevesinde)."""
    return [yer4(am, *f(t)) for f in YOL.values()]
