"""Mercek ışıması ve film eğrisi (AgX benzeri: parlaklar renk değiştirmeden beyaza akar)."""
import numpy as np, cv2
_M = np.array([[.842479062253094, .0423282422610123, .0423756549057051], [.0784335999999992, .878468636469772, .0784336], [.0792237451477643, .0791661274605434, .879142973793104]], np.float32)
_Mi = np.array([[1.19687900512017, -.0528968517574562, -.0529716355144438], [-.0980208811401368, 1.15190312990417, -.0980434501171241], [-.0990297440797205, -.0989611768448433, 1.15107367264116]], np.float32)


def isima(img, k=.12):
    h, w = img.shape[:2]; s = w / 1920; acc = np.zeros_like(img)
    for sig, a in ((2.5, .30), (9, .26), (30, .22), (100, .22)):
        f = max(1, int(sig * s / 3)); sm = cv2.resize(img, (max(1, w // f), max(1, h // f)), interpolation=cv2.INTER_AREA); sm = cv2.GaussianBlur(sm, (0, 0), max(.3, sig * s / f)); acc += a * cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR)
    return img * (1 - k) + acc * k


def _egri(v): v2 = v * v; v4 = v2 * v2; return 15.5 * v4 * v2 - 40.14 * v4 * v + 31.96 * v4 - 6.868 * v2 * v + .4298 * v2 + .1191 * v - .00232
_LUT = _egri(np.linspace(0, 1, 16385, dtype=np.float64)).astype(np.float32); _GAMA = (np.linspace(0, 1.2, 16385) ** 1.22).astype(np.float32)


def film(x, doygun=1.25):
    h, w = x.shape[:2]; v = np.maximum(x.reshape(-1, 3), 1e-10) @ _M; v = np.clip((np.log2(np.maximum(v, 1e-10)) + 12.47393) / (4.026069 + 12.47393), 0, 1); o = _LUT[(v * 16384 + .5).astype(np.int32)]
    l = o @ np.array([.2126, .7152, .0722], np.float32); o = l[:, None] + (o - l[:, None]) * doygun; o = np.clip(o, 0, 1.2); o = _GAMA[(o * (16384 / 1.2) + .5).astype(np.int32)]; return np.clip(o @ _Mi, 0, 1).reshape(h, w, 3)
