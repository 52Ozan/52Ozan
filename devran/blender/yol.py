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
    q = max(0., t - 5.4) / .62; i = min(int(q), 7); u = min(q - i, 1.) if i < 7 else 0.; ad = .427; z = .30 * 4 * u * (1 - u) if q > 0 else 0.; return -9.98 + ad * (i + u), .62, z + .02, .0
def _ucak(t): a = 1.05 * t + 1.2; return -6.0 + 1.25 * math.cos(a), -2.35 + 1.05 * math.sin(a), .03 * abs(math.sin(t * 9)), a + math.pi / 2 + .05


YOL = dict(bahcivan=_sabit(8.3, 1.60, math.pi * .5), sepetli=_yuru(9.5, .42, 2., .55, .75), anne=_sabit(1.95, -.70, -2.5), dede=_sabit(-.55, -1.70, .15), nine=_sabit(1.05, -2.40, 1.8), kiz=_seksek, oglan=_sabit(-10.75, 1.15, -.2), ucak=_ucak, baba=_sabit(-7.4, 2.05, -2.0))


def matrisler(t, am=ANA):
    """Kişilerin o andaki matrisleri (halka çerçevesinde)."""
    return [yer4(am, *f(t)) for f in YOL.values()]


# ---------------------------------------------------------------- pencerelerdeki hareket (gövde yakın planı)
def _T(p): M = np.eye(4); M[:3, 3] = p; return M
def _D(eks, a): x, y, z = eks; K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0.]]); M = np.eye(4); M[:3, :3] = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K; return M


def matrisler_yakin(t, am=.5 * math.pi / 3):
    """Çocuğun sallanan ön kolu, kedinin kuyruğu; çocuk, kız, nine, dede, anne, baba (yakin.kur ile aynı sıra)."""
    z0, esik = -2.36, RT - 38.54
    def s(x, y, z, yon, f, g=1.): return yer4(am, x, y, z0 + z, yon + .045 * g * math.sin(t * .83 + f)) @ _D((1., 0, 0), .012 * g * math.sin(t * 1.07 + 2 * f)) @ _D((0, 1., 0), .016 * g * math.sin(t * .71 + 3 * f))
    c = s(5.02, -6.44, .31, -math.pi / 2 + .10, .4, 1.4); e = (.067, -.280, 1.023); K = [c, s(3.86, -6.42, .50 + .022 * abs(math.sin(2.9 * t)), -math.pi / 2 - .12, 2., 1.5), s(9.58, -5.98, 0., -2.42, 1.1), s(8.02, -5.90, 0., -.62, 3.2), s(10.62, -6.42, 0., -math.pi / 2 - .22, 4.4, .8), s(1.95, -5.62, 0., -math.pi / 2 + .55, 5.3)]
    return [c @ _T(e) @ _D((1., 0, 0), .03 + .36 * math.sin(2 * math.pi * 1.12 * t)) @ _T([-q for q in e]), yer4(am, 8.62, -6.98 + .20, esik + .006, 0.) @ _T((.07, .06, .03)) @ _D((0, 1., 0), .16 * math.sin(t * 1.9) + .07 * math.sin(t * 4.3)), *K]
