"""Satellite base layer from Copernicus Sentinel-2 (true colour, 10 m), cut into the map's
2.5 km tiles, saved as mosaics OUT_DIR/b{bi}_{bj}.jpg.

Usage:
  python3 sat_tiles.py merge OVERVIEW_JSON MERGED_TIF        one local image from all SCENES
  python3 sat_tiles.py tiles OVERVIEW_JSON MERGED_TIF OUT_DIR PX BLOCK [--hi] [--keep LAND_WKB]
      PX pixels per 2.5 km tile, BLOCK tiles per mosaic side; --hi sharpens;
      --keep: only mosaics touching this polygon (WKB file, lon/lat); --only FILE: these names;
      --land WKB: pixels off this polygon become one even sea colour (SEA).
All scenes are from one clear day (22 July 2025) and share UTM zone 35N; the eastern squares
come from the second satellite's pass because the first one only clipped them.
"""
import json, math, os, sys
import numpy as np

import build_map as bm
import city_build as cb

SCENE = "S2A_35TPF_20250722_0_L2A"
SCENES = ["S2A_35TPF_20250722_0_L2A", "S2A_35TNF_20250722_0_L2A", "S2A_35TPG_20250722_0_L2A",
          "S2A_35TNG_20250722_0_L2A", "S2B_35TQF_20250722_1_L2A", "S2B_35TQG_20250722_1_L2A"]
SEA = (36, 54, 70)   # open water: one even colour instead of the scenes' glint stripes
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


def merge(overview, dest, scenes=SCENES):
    """Mosaic the scenes (first valid pixel wins) over the overview bounds into one GeoTIFF."""
    import rasterio
    from rasterio.merge import merge as rmerge
    from rasterio.warp import transform
    bm.set_origin(*cb.ORIGIN)
    x0, y0, x1, y1 = json.load(open(overview))["bounds"]
    lo0, la1 = bm.unproject(x0, y0); lo1, la0 = bm.unproject(x1, y1)
    srcs = [rasterio.open("/vsicurl/" + tci_url(s)) for s in scenes]
    xs, ys = transform("EPSG:4326", srcs[0].crs, [lo0 - .02, lo1 + .02, lo0 - .02, lo1 + .02],
                       [la0 - .02, la0 - .02, la1 + .02, la1 + .02])
    img, tr = rmerge(srcs, bounds=(min(xs), min(ys), max(xs), max(ys)), nodata=0)
    prof = dict(driver="GTiff", width=img.shape[2], height=img.shape[1], count=3, dtype="uint8",
                crs=srcs[0].crs, transform=tr, compress="deflate", tiled=True, nodata=0)
    with rasterio.open(dest, "w", **prof) as d:
        d.write(img)
    return img.shape


def build(overview, out, scene=SCENE, px=PX, sharpen=False, block=BLOCK, keep=None, land=None, only=None):
    import rasterio
    from rasterio.warp import transform
    from rasterio.windows import from_bounds
    from PIL import Image, ImageEnhance
    bm.set_origin(*cb.ORIGIN)
    ov = json.load(open(overview))
    x0, y0, x1, y1 = ov["bounds"]
    T = ov["tile"]
    lo0, la1 = bm.unproject(x0, y0); lo1, la0 = bm.unproject(x1, y1)
    src = rasterio.open(scene if os.path.exists(scene) else "/vsicurl/" + tci_url(scene))
    crs = src.crs
    os.makedirs(out, exist_ok=True)
    n, names = 0, []
    B = block * T
    for bi in range(math.floor(x0 / B), math.floor(x1 / B) + 1):
        for bj in range(math.floor(y0 / B), math.floor(y1 / B) + 1):
            if only is not None and f"b{bi}_{bj}" not in only:
                continue
            if keep is not None:
                import shapely
                a0, b1 = bm.unproject(bi * B, bj * B); a1, b0 = bm.unproject((bi + 1) * B, (bj + 1) * B)
                if not keep.intersects(shapely.box(a0, b0, a1, b1)):
                    continue
            size = block * px
            pad = 12 if sharpen else 0
            m = size + 2 * pad
            u = (np.arange(-pad, size + pad) + .5) / size * B
            gx, gy = np.meshgrid(bi * B + u, bj * B + u)
            lon = gx * bm.UNIT / bm.KX + bm.ORIGIN[0]
            lat = bm.ORIGIN[1] - gy * bm.UNIT / bm.KY
            ex, ny = transform("EPSG:4326", crs, lon.ravel().tolist(), lat.ravel().tolist())
            ex, ny = np.array(ex), np.array(ny)
            win = from_bounds(ex.min() - 30, ny.min() - 30, ex.max() + 30, ny.max() + 30,
                              src.transform).round_offsets().round_lengths()
            img = src.read(window=win, boundless=True, fill_value=0).astype(np.float32)
            tr = src.window_transform(win)
            c = (ex - tr.c) / tr.a - .5
            r = (ny - tr.f) / tr.e - .5
            rgb = bilinear(img, r, c).reshape(3, m, m).transpose(1, 2, 0)
            rgb = 255 * (rgb / 255) ** 0.85 * 1.1
            rgb = np.clip((rgb - 110) * 1.08 + 110, 0, 255).astype(np.uint8)   # fixed contrast: no seams
            im = ImageEnhance.Color(Image.fromarray(rgb)).enhance(1.15)
            if land is not None:
                import shapely
                from PIL import ImageFilter
                on = shapely.contains_xy(land, lon.ravel(), lat.ravel()).reshape(m, m)
                mask = Image.fromarray((on * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
                im = Image.composite(im, Image.new("RGB", im.size, SEA), mask)
            if sharpen:
                from PIL import ImageFilter
                im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=140, threshold=2))
            im = im.crop((pad, pad, pad + size, pad + size))
            im.save(os.path.join(out, f"b{bi}_{bj}.jpg"), "JPEG", quality=74, optimize=True, progressive=True)
            n += 1; names.append(f"b{bi}_{bj}")
    src.close()
    return names


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "merge":
        print(merge(a[1], a[2]))
    else:
        import shapely, shapely.prepared
        wkb = lambda f: shapely.prepared.prep(shapely.from_wkb(open(a[a.index(f) + 1], "rb").read())) if f in a else None
        only = set(open(a[a.index("--only") + 1]).read().split()) if "--only" in a else None
        land = shapely.from_wkb(open(a[a.index("--land") + 1], "rb").read()) if "--land" in a else None
        if land is not None:
            shapely.prepare(land)
        names = build(a[1], a[3], a[2], int(a[4]), "--hi" in a, int(a[5]), wkb("--keep"), land, only)
        d = a[3]
        print(len(names), "mosaics", sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d)) // 1024, "KB")
