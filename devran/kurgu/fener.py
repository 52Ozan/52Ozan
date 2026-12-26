"""Deliğe gönderilen fener (s çekimi). Kendi saatiyle her saniye bir kez yanar; ufka yaklaştıkça ışığı kızarır, yanışları seyrekleşir, sonuncusu hiç gelmez.

Fener kamera ile delik arasında düşer. Ekrandaki yeri, ışığın bükülmesini hesaba katan 1 - cos(a) = (1 - cos(p)) (1 - 2/r) yaklaşımıyla bulunur; ufka varan bir cismin görüntüsü gölgenin içinde donar.
"""
import math
import numpy as np, cv2

YANIS = [1.0, 2.0, 3.05, 4.2, 5.5, 7.05, 9.0, 11.6]                       # bize ulaşma anları (sn)
def yaricap(t): return 2.0 + 13.2 * math.exp(-(max(t + .6, 0.) / 4.0) ** 1.35) + .004      # M
def kizil(t): return math.sqrt(max(1 - 2. / yaricap(t), 0.))                # ışığın geliş rengi (1: özgün, 0: ufuk)


def yer(t, s, W, H):
    """Ekrandaki yeri (piksel) ve büyüklüğü."""
    G = np.asarray(s["G"], float); ax = np.asarray(s["ax"], float); rc = np.linalg.norm(G); n = -G / rc; r = yaricap(t); p = math.radians(34. + 5. * math.exp(-t / 5.)); x = (1 - math.cos(p)) * (1 - 2 / r); b = r * math.sqrt(max(2 * x - x * x, 0.)) / math.sqrt(1 - 2 / r); sa = min(b * math.sqrt(1 - 2 / rc) / rc, 1.); a = math.asin(sa)
    Z = np.array([0, 0, 1.]); g = np.cross(n, Z); g /= np.linalg.norm(g); u = np.cross(g, n); h = math.radians(62. - 34. * math.exp(-t / 4.)); d = n * math.cos(a) + (g * math.cos(h) + u * math.sin(h)) * math.sin(a); q = ax @ d; k = W / 2 * s["mm"] / 18; return W / 2 + q[0] / q[2] * k, H / 2 - q[1] / q[2] * k, 1 / max(rc - r, 1.)


def guc(t):
    """Yanış zarfı 0..1: aralık uzadıkça her yanış da uzar."""
    o = 0.
    for i, a in enumerate(YANIS):
        ar = (YANIS[i + 1] - a) if i + 1 < len(YANIS) else 4.2; e = (t - a) / ar
        if 0 <= e < 1: o = max(o, min(e / .06, 1.) * math.exp(-max(e - .06, 0.) / .17))
    return o


def renk(k):
    """Kızıla kayma: beyaz, sarı, turuncu, koyu kırmızı."""
    return np.array([1., np.clip(.97 * k ** 1.35, 0, .90), np.clip(1.08 * k ** 2.3, 0, .92)], np.float32)


def ciz(o, t, s, poz=1.):
    H, W = o.shape[:2]; x, y, b = yer(t, s, W, H); k = kizil(t); sol = float(np.clip((16.6 - t) / 3.5, 0, 1)); g = guc(t) * (.10 + .90 * k ** 1.3) * sol; dip = .030 * k ** 1.5 * sol
    if not (-200 < x < W + 200 and -200 < y < H + 200): return o
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); dx, dy = xx - x, yy - y; r = np.sqrt(dx * dx + dy * dy); R = 1.6 + 5. * b * 6; c = renk(k); uz = 240 * g ** .5 + 1
    q = np.exp(-(r / R) ** 2) * (26. * g + 9. * dip) + g * (1.5 * np.exp(-r / 7.) + .30 * np.exp(-r / 34.) + .055 * np.exp(-r / 150.)) + g * (.55 * np.exp(-np.abs(dx) / uz - np.abs(dy) / 1.1) + .22 * np.exp(-np.abs(dy) / (uz * .4) - np.abs(dx) / 1.0)); ic = np.exp(-(r / (R * .8)) ** 2) * 16. * g
    return o + (q[..., None] * c + ic[..., None] * np.float32([1., 1., 1.]) * k) / poz
