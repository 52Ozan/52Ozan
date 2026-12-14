"""Satellite base layer from Copernicus Sentinel-2 (true colour, 10 m), cut into the map's
2.5 km tiles, saved as 4x4-tile mosaics: OUT_DIR/b{bi}_{bj}.jpg (10 km a side).

Usage: python3 sat_tiles.py OVERVIEW_JSON OUT_DIR [--hi]   (--hi: 512 px, sharpened, for close zoom)
"""
import json, math, os, sys
import numpy as np

import build_map as bm
import city_build as cb

SCENE = "S2A_35TPF_20250722_0_L2A"
PX = 256
BLOCK = 4   # tiles per mosaic side: few files, no seams inside a mosaic


def tci_url(scene):
    _, tile, date, _, _ = scene.split("_")
    y, m = date[:4], int(date[4:6])
    return (f"https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/"
            f"{tile[:2]}/{tile[2]}/{tile[3:]}/{y}/{m}/{scene}/TCI.tif")


def bilinear(img, r, c):
    h, w = img.shape[1:]
    r = np.clip(r, 0, h - 1.001); c = np.clip(c, 0, w - 1.001)
    r0, c0 = r.astype(int), c.astype(int); fr, fc = r - r0, c - c0
    a = img[:, r0, c0] * (1 - fr) * (1 - fc) + img[:, r0, c0 + 1] * (1 - fr) * fc
    b = img[:, r0 + 1, c0] * fr * (1 - fc) + img[:, r0 + 1, c0 + 1] * fr * fc
    return a + b


def build(overview, out, scene=SCENE, px=PX, sharpen=False):
    import rasterio
    from rasterio.warp import transform
    from rasterio.windows import from_bounds
    from PIL import Image, ImageEnhance
    bm.set_origin(*cb.ORIGIN)
    ov = json.load(open(overview))
    x0, y0, x1, y1 = ov["bounds"]
    T = ov["tile"]
    lo0, la1 = bm.unproject(x0, y0); lo1, la0 = bm.unproject(x1, y1)
    with rasterio.open("/vsicurl/" + tci_url(scene)) as src:
        xs, ys = transform("EPSG:4326", src.crs, [lo0 - .01, lo1 + .01], [la0 - .01, la1 + .01])
        win = from_bounds(min(xs), min(ys), max(xs), max(ys), src.transform).round_offsets().round_lengths()
        img = src.read(window=win).astype(np.float32)
        tr = src.window_transform(win)
        crs = src.crs
    os.makedirs(out, exist_ok=True)
    n = 0
    B = BLOCK * T
    for bi in range(math.floor(x0 / B), math.floor(x1 / B) + 1):
        for bj in range(math.floor(y0 / B), math.floor(y1 / B) + 1):
            size = BLOCK * px
            pad = 12 if sharpen else 0
            m = size + 2 * pad
            u = (np.arange(-pad, size + pad) + .5) / size * B
            gx, gy = np.meshgrid(bi * B + u, bj * B + u)
            lon = gx * bm.UNIT / bm.KX + bm.ORIGIN[0]
            lat = bm.ORIGIN[1] - gy * bm.UNIT / bm.KY
            ex, ny = transform("EPSG:4326", crs, lon.ravel().tolist(), lat.ravel().tolist())
            c = (np.array(ex) - tr.c) / tr.a - .5
            r = (np.array(ny) - tr.f) / tr.e - .5
            rgb = bilinear(img, r, c).reshape(3, m, m).transpose(1, 2, 0)
            rgb = 255 * (rgb / 255) ** 0.85 * 1.1
            rgb = np.clip((rgb - 110) * 1.08 + 110, 0, 255).astype(np.uint8)   # fixed contrast: no seams
            im = ImageEnhance.Color(Image.fromarray(rgb)).enhance(1.15)
            if sharpen:
                from PIL import ImageFilter
                im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=140, threshold=2))
            im = im.crop((pad, pad, pad + size, pad + size))
            im.save(os.path.join(out, f"b{bi}_{bj}.jpg"), "JPEG", quality=74, optimize=True, progressive=True)
            n += 1
    return n


if __name__ == "__main__":
    hi = "--hi" in sys.argv
    args = [a for a in sys.argv[1:] if a != "--hi"]
    n = build(args[0], args[1], SCENE, 512 if hi else PX, hi)
    d = args[1]
    print(n, "tiles", sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d)) // 1024, "KB")
