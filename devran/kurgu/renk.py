"""Mercek ışıması ve film eğrisi (AgX benzeri: parlaklar renk değiştirmeden beyaza akar)."""
import math
import numpy as np, cv2
from numba import njit, prange
_M = np.array([[.842479062253094, .0423282422610123, .0423756549057051], [.0784335999999992, .878468636469772, .0784336], [.0792237451477643, .0791661274605434, .879142973793104]], np.float32)
_Mi = np.array([[1.19687900512017, -.0528968517574562, -.0529716355144438], [-.0980208811401368, 1.15190312990417, -.0980434501171241], [-.0990297440797205, -.0989611768448433, 1.15107367264116]], np.float32)


def isima(img, k=.12):
    h, w = img.shape[:2]; s = w / 1920; acc = np.zeros_like(img)
    for sig, a in ((2.5, .30), (9, .26), (30, .22), (100, .22)):
        f = max(1, int(sig * s / 3)); sm = cv2.resize(img, (max(1, w // f), max(1, h // f)), interpolation=cv2.INTER_AREA); sm = cv2.GaussianBlur(sm, (0, 0), max(.3, sig * s / f)); acc += a * cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR)
    return img * (1 - k) + acc * k


def _egri(v): v2 = v * v; v4 = v2 * v2; return 15.5 * v4 * v2 - 40.14 * v4 * v + 31.96 * v4 - 6.868 * v2 * v + .4298 * v2 + .1191 * v - .00232
_LUT = _egri(np.linspace(0, 1, 16385, dtype=np.float64)).astype(np.float32); _GAMA = (np.linspace(0, 1.2, 16385) ** 1.22).astype(np.float32)


@njit(cache=True, fastmath=True, parallel=True)
def _film(x, M, Mi, LUT, GAMA, doygun):
    h, w, _ = x.shape; o = np.empty((h, w, 3), np.float32); a = np.float32(16384 / (4.026069 + 12.47393)); g = np.float32(16384 / 1.2)
    for j in prange(h):
        for i in range(w):
            r, y, b = max(x[j, i, 0], np.float32(1e-10)), max(x[j, i, 1], np.float32(1e-10)), max(x[j, i, 2], np.float32(1e-10)); c0 = r * M[0, 0] + y * M[1, 0] + b * M[2, 0]; c1 = r * M[0, 1] + y * M[1, 1] + b * M[2, 1]; c2 = r * M[0, 2] + y * M[1, 2] + b * M[2, 2]
            v0 = LUT[int(min(max((math.log2(c0) + np.float32(12.47393)) * a, np.float32(0)), np.float32(16384)) + np.float32(.5))]; v1 = LUT[int(min(max((math.log2(c1) + np.float32(12.47393)) * a, np.float32(0)), np.float32(16384)) + np.float32(.5))]; v2 = LUT[int(min(max((math.log2(c2) + np.float32(12.47393)) * a, np.float32(0)), np.float32(16384)) + np.float32(.5))]
            l = np.float32(.2126) * v0 + np.float32(.7152) * v1 + np.float32(.0722) * v2; v0 = l + (v0 - l) * doygun; v1 = l + (v1 - l) * doygun; v2 = l + (v2 - l) * doygun
            v0 = GAMA[int(min(max(v0, np.float32(0)), np.float32(1.2)) * g + np.float32(.5))]; v1 = GAMA[int(min(max(v1, np.float32(0)), np.float32(1.2)) * g + np.float32(.5))]; v2 = GAMA[int(min(max(v2, np.float32(0)), np.float32(1.2)) * g + np.float32(.5))]
            for k in range(3): o[j, i, k] = min(max(v0 * Mi[0, k] + v1 * Mi[1, k] + v2 * Mi[2, k], np.float32(0)), np.float32(1))
    return o


def film(x, doygun=1.25): return _film(np.ascontiguousarray(x, np.float32), _M, _Mi, _LUT, _GAMA, np.float32(doygun))
