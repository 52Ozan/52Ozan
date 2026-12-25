"""Samanyolu haritası: yıldız bulutları, ipliksi toz şeritleri, bulutsular (tamamı üretilir, fotoğraf kullanılmaz).
   python3 gokyuzu.py [genişlik]  ->  gok_8192.npy (yarım duyarlık); motor bunu zifir_gok ile yükler."""
import ctypes, math, os, sys, tempfile, time
import numpy as np
import zifir as Z
HERE = os.path.dirname(os.path.abspath(__file__)); L = Z.lib
L.zifir_gurultu.argtypes = [ctypes.c_void_p, ctypes.c_long, ctypes.c_int, ctypes.c_float, ctypes.c_float, ctypes.c_int, ctypes.c_int, ctypes.c_void_p]; L.zifir_gurultu.restype = None
L.zifir_gok.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]; L.zifir_gok.restype = None; L.zifir_gal.argtypes = [ctypes.c_void_p]; L.zifir_gal.restype = None; L.zifir_yildiz_ekle.argtypes = [ctypes.c_void_p, ctypes.c_int]; L.zifir_yildiz_ekle.restype = None
def gur(p, okt, kaz=.55, tohum=1, tur=0, kat=2.03): p = np.ascontiguousarray(p, np.float32); o = np.empty(p.shape[:-1], np.float32); L.zifir_gurultu(p.ctypes.data, o.size, okt, kaz, kat, tur, tohum, o.ctypes.data); return o
def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)
def taban(): g = np.zeros(9); L.zifir_gal(g.ctypes.data); n, c, e = g.reshape(3, 3); return np.array([c, e, n], np.float32)

def bulutsular():
    r = np.random.default_rng(77); o = []
    for k in range(64):
        l = r.normal(0, .9) if r.random() < .55 else r.uniform(-math.pi, math.pi); b = r.normal(0, .035); q = .004 + .020 * r.random() ** 2.2
        o.append((l, b, q, r.uniform(.5, 1.) * (.012 / q) ** .45, r.random() < .22, int(r.integers(1, 9999))))
    return o

def samanyolu(d):
    """d: (..., 3) birim yön. Döner: doğrusal RGB ışınım."""
    p = d @ taban().T; x, y, z = p[..., 0], p[..., 1], p[..., 2]; S = lambda a, b, c, ox=0.: np.stack([x * a + ox, y * b, z * c], -1)
    b = np.arcsin(np.clip(z, -1, 1)); l = np.arctan2(y, x); cl = np.cos(l)
    w1 = gur(S(2.2, 2.2, 2.2), 5, .55, 11); w2 = gur(S(5, 5, 9, 3.), 11, .60, 57)
    buk = np.stack([gur(p * 4.3 + k * 9.1, 4, .5, 900 + k) for k in range(3)], -1) * np.float32(.045)
    pb = p + buk; w3 = gur(pb * np.float32([3.1, 3.1, 5.5]) - np.float32([7, 0, 0]), 11, .62, 211)
    ip = gur((pb + buk) * np.float32([5.5, 5.5, 11]) + 4, 9, .60, 331, tur=1); ince = gur(p * 210., 4, .72, 611); tane = gur(p * 900., 2, .8, 733)
    bb = b + .05 * w1; en = .105 + .09 * np.clip(.5 + .5 * cl, 0, None) ** 3; serit = np.exp(-np.abs(bb) / en) * (.26 + .74 * (.5 + .5 * cl) ** 1.6)
    sis = np.exp(-(b * b / .040 + l * l / .15)); bulut = np.exp(1.25 * w2 + .35 * w1 - .28); I = serit * bulut + 1.25 * sis * np.exp(.55 * w2 - .05)
    I = I * np.exp(.42 * ince + .30 * tane - .10)                                                           # tek tek seçilemeyen yıldızların tanesi
    yol = np.exp(-((bb + .012) / (.050 + .028 * np.clip(w1, -1, 1))) ** 2); genis = np.exp(-(bb / .15) ** 2)
    w4 = gur(pb * np.float32([1.7, 1.7, 3.6]) + 15, 10, .63, 977); t1 = ss(-.25, .60, w3 + .40 * yol - .12) * (.10 + .95 * yol); t2 = ss(.30, 1.35, ip) * genis; t3 = ss(.05, .62, w4) * np.exp(-(bb / .115) ** 2)
    tau = 2.7 * t1 + 1.1 * t2 * (.45 + .55 * yol) + 1.9 * t3 * (.55 + .75 * t2)
    sicak = np.clip(.18 + .95 * sis + .30 * (.5 + .5 * cl) + .25 * w1, 0, 1)[..., None]; renk = (1 - sicak) * np.float32([.50, .80, 1.28]) + sicak * np.float32([1.17, .84, .48])
    o = I[..., None] * renk * np.exp(-tau[..., None] * np.float32([.80, 1.0, 1.30]))
    ha = np.clip(gur(S(7, 7, 12, 20.), 9, .58, 401) - .34, 0, None) * serit * np.exp(-1.0 * tau); o += (ha * .55)[..., None] * np.float32([1., .16, .30])
    for lo, bo, r, g, mavi, t in bulutsular():
        dl = (l - lo + math.pi) % (2 * math.pi) - math.pi; m = (np.abs(dl) < 4 * r) & (np.abs(b - bo) < 4 * r)
        if not m.any(): continue
        u, v = dl[m] / r, (b[m] - bo) / r; q = np.stack([u, v, np.full_like(u, t % 50)], -1); f = gur(q * 1.3, 8, .58, t); s = gur(q * 1.9 + 7, 7, .6, t + 5, tur=1); e = np.exp(-(u * u + v * v) * (.75 - .5 * np.clip(f, -.8, .8)))
        k = e * np.clip(.45 + 1.1 * f, 0, None) * (1 - .75 * ss(.6, 1.5, s)) + .55 * e ** 5; a = np.float32([.22, .50, 1.05]) if mavi else np.float32([1.15, .20, .36]); o[m] += (k * g * .9)[:, None] * (a + .35 * (e ** 4)[:, None])
    for lo, bo, r, g in ((1.35, -.62, .055, .30), (1.72, -.80, .034, .22)):      # iki küçük uydu gökada
        dl = (l - lo) * np.cos(bo); q = (dl * dl + 1.8 * (b - bo) ** 2) / (r * r); m = q < 14
        if m.any(): o[m] += (g * np.exp(-q[m] * .8) * np.exp(1.1 * gur(p[m] * 26., 8, .62, 555) + .4 * tane[m]))[:, None] * np.float32([.86, .92, 1.05])
    o = np.maximum(o, 0); o[..., 1] -= .12 * np.clip(np.minimum(o[..., 0], o[..., 1]) - o[..., 2], 0, None)      # sarılar yeşile değil altına kaysın
    o *= (np.clip((o @ np.float32([.3, .6, .1])) / .42, .02, 4.) ** .42)[..., None]      # uzun pozlu gökyüzü fotoğrafının karşıtlığı
    return o + np.float32([.0030, .0033, .0050])

def harita(w=8192, blok=128):
    h = w // 2; o = np.empty((h, w, 3), np.float16); ph = (np.arange(w, dtype=np.float32) + .5) * 2 * np.pi / w; cp, sp = np.cos(ph), np.sin(ph)
    for a in range(0, h, blok): th = (np.arange(a, min(a + blok, h), dtype=np.float32) + .5) * np.pi / h; s = np.sin(th)[:, None]; o[a:a + blok] = samanyolu(np.stack([s * cp, s * sp, np.repeat(np.cos(th)[:, None], w, 1)], -1).astype(np.float32))
    return o

def yildizlar(m, n, tohum=5):
    """Sönük yıldızlar haritadaki yıldız bulutlarına göre serpilir; toz şeritlerinin üstü bu yüzden seyrek kalır."""
    h, w = m.shape[0] // 4, m.shape[1] // 4; k = m[:h * 4, :w * 4].reshape(h, 4, w, 4, 3).mean((1, 3)) @ np.float32([.3, .6, .1]); th = (np.arange(h) + .5) * np.pi / h
    r = np.random.default_rng(tohum); c = np.cumsum((np.clip(k - .012, 0, 1.2) * np.sin(th)[:, None]).ravel().astype(np.float64)); i = np.searchsorted(c, r.random(n) * c[-1]); j, i = np.divmod(np.minimum(i, h * w - 1), w)
    T = (j + r.random(n)) * np.pi / h; F = (i + r.random(n)) * 2 * np.pi / w; o = np.empty((n, 7), np.float32); o[:, 0], o[:, 1], o[:, 2] = np.sin(T) * np.cos(F), np.sin(T) * np.sin(F), np.cos(T)
    o[:, 3] = np.minimum(.0075 * (1 - r.random(n)) ** (-1 / 1.10), 2.); q = np.clip(r.normal(.45, .28, n), 0, 1)[:, None]; o[:, 4:] = q * np.float32([.80, .90, 1.08]) + (1 - q) * np.float32([1.12, .93, .70]); return o


def yukle(w=8192, yildiz=420000, ek=900000, yol=None):
    """Haritayı (yoksa üretip saklayarak) ve yıldızları motora yükler; motorun ilk kullanımından önce çağrılır."""
    yol = yol or os.path.join(HERE if os.access(HERE, os.W_OK) else tempfile.gettempdir(), f"gok_{w}.npy")
    if not os.path.exists(yol): g = yol + f".{os.getpid()}.npy"; np.save(g, harita(w)); os.replace(g, yol)
    m = np.ascontiguousarray(np.load(yol), np.float32); L.zifir_gok(m.ctypes.data, m.shape[1], m.shape[0]); L.zifir_init(yildiz)
    if ek: s = yildizlar(m, ek); L.zifir_yildiz_ekle(s.ctypes.data, len(s))
    return m


if __name__ == "__main__": t = time.time(); w = int(sys.argv[1]) if len(sys.argv) > 1 else 8192; m = yukle(w); print("harita", m.shape, "ortalama", m.mean((0, 1)).round(4), round(time.time() - t, 1), "sn")
