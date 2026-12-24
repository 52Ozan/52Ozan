"""EXR karelerine parilti (bloom), pus, renk ve kumlama uygular."""
import numpy as np, cv2, OpenEXR

def oku(yol):
    with OpenEXR.File(yol) as f:
        k = f.channels()
        a = k["RGBA"].pixels if "RGBA" in k else k["RGB"].pixels
    return np.asarray(a[..., :3], np.float32)

def bulanik(im, sigma):
    h, w = im.shape[:2]
    o = max(1, int(sigma / 4))
    k = cv2.resize(im, (max(8, w // o), max(8, h // o)), interpolation=cv2.INTER_AREA)
    k = cv2.GaussianBlur(k, (0, 0), sigma / o, borderType=cv2.BORDER_REPLICATE)
    return cv2.resize(k, (w, h), interpolation=cv2.INTER_CUBIC)

def film(x):
    # Hable benzeri yumusak omuz: parlaklar beyaza yaklasir, golgeler korunur
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)

def grade(im, poz=1.0, pus=1.0, kare=0):
    h, w = im.shape[:2]
    im = np.minimum(im, 12.0)
    b = 0.30 * bulanik(im, w * 0.004) + 0.22 * bulanik(im, w * 0.014) + 0.16 * bulanik(im, w * 0.05)
    p = bulanik(im, w * 0.16) * np.array([1.0, 0.62, 0.48], np.float32)
    x = im * 0.85 + b * 0.62 + p * 0.13 * pus
    x = film(x * poz * 0.72)
    x = np.power(np.clip(x, 0, 1), 1 / 2.2)
    x = x * np.array([1.0, 0.955, 0.945], np.float32)
    x = np.clip(x + 0.10 * (x - 0.42) * (1 - np.abs(2 * x - 1)), 0, 1)
    r = np.random.default_rng(kare)
    x += r.normal(0, 0.006, (h, w, 1)).astype(np.float32)
    return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)
