"""Satellite base layer from Copernicus Sentinel-2 (true colour, 10 m), cut into the map's
2.5 km tiles, saved as mosaics OUT_DIR/b{bi}_{bj}.jpg.

Usage:
  python3 sat_tiles.py merge OVERVIEW_JSON MERGED_TIF        one local image from all SCENES
  python3 sat_tiles.py tiles OVERVIEW_JSON MERGED_TIF OUT_DIR PX BLOCK [--hi] [--keep LAND_WKB]
      PX pixels per 2.5 km tile, BLOCK tiles per mosaic side; --hi sharpens;
      --keep: only mosaics touching this polygon (WKB file, lon/lat); --only FILE: these names;
      --land WKB: pixels off this polygon are water; --dist NPZ (from "dist"): water keeps the real
      image near the coast and fades to an even tone with the real waves out at sea (sea_blend),
      without --dist water is one even colour (SEA).
  python3 sat_tiles.py dist LAND_WKB OUT_NPZ LON0 LAT0 LON1 LAT1   distance-to-coast grid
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
SEA = (36, 54, 70)   # open water far from the coast: one even tone under the real waves and ships
NEAR, FAR = 600, 2500   # metres from the coast: the real image up to NEAR, the even tone from FAR


def sea_blend(arr, sea, dist, mpp, near=NEAR, far=FAR, keep=.9):
    """Water pixels: keep the real image's detail (waves, wakes, ships, shallows) but replace its
    broad brightness, which carries the detector stripes and sun glint, by an even tone out at sea.
    arr: (h, w, 3) float; sea: (h, w) bool; dist: (h, w) metres to the coast; mpp: metres a pixel;
    keep: share of the detail kept out at sea (less on coarse mosaics, where it is mostly stripe edges)."""
    from scipy.ndimage import gaussian_filter
    sig = max(1.5, 250 / mpp)
    m = sea.astype(np.float32)
    w = np.maximum(gaussian_filter(m, sig), 1e-3)[..., None]
    mean = gaussian_filter(arr * m[..., None], (sig, sig, 0)) / w
    detail = arr - mean
    t = np.clip((dist - near) / (far - near), 0, 1)
    t = (t * t * (3 - 2 * t))[..., None]
    return mean * (1 - t) + np.array(SEA, np.float32) * t + detail * (1 - (1 - keep) * t)


def coast_distance(land, bounds, step=0.0004):
    """Distance in metres from every point of a lon/lat grid to the nearest land: (grid, lon0, lat1, step)."""
    from rasterio import features, transform as rt
    from scipy.ndimage import distance_transform_edt
    lo0, la0, lo1, la1 = bounds
    w, h = int((lo1 - lo0) / step) + 1, int((la1 - la0) / step) + 1
    tr = rt.from_origin(lo0, la1, step, step)
    on = features.rasterize([land], out_shape=(h, w), transform=tr, fill=0, default_value=1, dtype="uint8")
    lat = (la0 + la1) / 2
    d = distance_transform_edt(on == 0, sampling=(step * 110574, step * 111320 * math.cos(math.radians(lat))))
    return d.astype(np.float32), lo0, la1, step


def dist_lookup(npz):
    g = np.load(npz)
    d, lo0, la1, step = g["d"], float(g["lo0"]), float(g["la1"]), float(g["step"])
    def f(lon, lat):
        i = np.clip(((la1 - lat) / step).astype(int), 0, d.shape[0] - 1)
        j = np.clip(((lon - lo0) / step).astype(int), 0, d.shape[1] - 1)
        return d[i, j]
    return f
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


def build(overview, out, scene=SCENE, px=PX, sharpen=False, block=BLOCK, keep=None, land=None, only=None, dist=None):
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
            mpp = B * bm.UNIT / size
            pad = (12 if sharpen else 0) + (int(3 * max(1.5, 250 / mpp)) + 2 if dist else 0)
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
                if dist:
                    water = sea_blend(np.asarray(im, np.float32), ~on, dist(lon, lat), mpp, keep=.9 if mpp < 20 else .25)
                    water = Image.fromarray(np.clip(water, 0, 255).astype(np.uint8))
                else:
                    water = Image.new("RGB", im.size, SEA)
                im = Image.composite(im, water, mask)
            if sharpen:
                from PIL import ImageFilter
                im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=140, threshold=2))
            im = im.crop((pad, pad, pad + size, pad + size))
            im.save(os.path.join(out, f"b{bi}_{bj}.jpg"), "JPEG", quality=74, optimize=True, progressive=True)
            n += 1; names.append(f"b{bi}_{bj}")
    src.close()
    return names


def ring(box, out, scenes, maxpx=3072, land=None, dist=None):
    """One picture of a city's whole surroundings box (lon/lat), for the far views and for the land
    outside the city: every scene read at a reduced size (the COGs' own overviews, so little is
    downloaded), the first valid pixel wins in the order given, the same colour treatment as the
    mosaics. Returns the picture's bounds in map units."""
    import rasterio, shapely
    from affine import Affine
    from rasterio.warp import transform
    from rasterio.windows import from_bounds, Window
    from rasterio.enums import Resampling
    from PIL import Image, ImageEnhance, ImageFilter
    from scipy import ndimage
    BAND = 48   # px of feathering between scenes
    bm.set_origin(*cb.ORIGIN)
    lo0, la0, lo1, la1 = box
    X0, Y0 = bm.project(lo0, la1)
    X1, Y1 = bm.project(lo1, la0)
    sc = maxpx / max(X1 - X0, Y1 - Y0)
    w, h = round((X1 - X0) * sc), round((Y1 - Y0) * sc)
    mpp = bm.UNIT / sc
    gx, gy = np.meshgrid(X0 + (np.arange(w) + .5) / sc, Y0 + (np.arange(h) + .5) / sc)
    lon = (gx * bm.UNIT / bm.KX + bm.ORIGIN[0]).ravel()
    lat = (bm.ORIGIN[1] - gy * bm.UNIT / bm.KY).ravel()
    rgb = np.zeros((h * w, 3), np.float32)
    got = np.zeros(h * w, bool)
    f = max(1, int(mpp / 15))   # scene pixels per output pixel ~1.5
    for sc_name in scenes:
        if got.all():
            break
        src = rasterio.open("/vsicurl/" + tci_url(sc_name))
        # the pixels still empty, and a sample of filled ones to match this scene's colours to them
        # (scenes of different days meet with no visible seam)
        rng = np.random.default_rng(0)
        done = np.flatnonzero(got)
        probe = rng.choice(done, min(len(done), 400_000), replace=False) if len(done) else done
        if len(done) and not got.all():   # and every filled pixel near the empty ones, to feather the join
            near = np.flatnonzero((ndimage.distance_transform_edt(got.reshape(h, w)) < BAND).ravel() & got)
            probe = np.union1d(probe, near)
        idx = np.concatenate([np.flatnonzero(~got), probe])
        n_new = len(idx) - len(probe)
        ex, ny = np.empty(len(idx)), np.empty(len(idx))
        for k in range(0, len(idx), 2_000_000):
            a, b = transform("EPSG:4326", src.crs, lon[idx[k:k + 2_000_000]], lat[idx[k:k + 2_000_000]])
            ex[k:k + len(a)], ny[k:k + len(b)] = a, b
        L, B, R, T = src.bounds
        inside = (ex > L) & (ex < R) & (ny > B) & (ny < T)
        if not inside.any():
            src.close(); continue
        win = from_bounds(ex[inside].min() - 50, ny[inside].min() - 50, ex[inside].max() + 50, ny[inside].max() + 50, src.transform)
        win = win.round_offsets().round_lengths().intersection(Window(0, 0, src.width, src.height))
        oh, ow = max(2, int(win.height // f)), max(2, int(win.width // f))
        img = src.read(window=win, out_shape=(3, oh, ow), resampling=Resampling.average).astype(np.float32)
        tr = src.window_transform(win) * Affine.scale(win.width / ow, win.height / oh)
        c = (ex[inside] - tr.c) / tr.a - .5
        r = (ny[inside] - tr.f) / tr.e - .5
        vals = bilinear(img, r, c)
        ok = (vals > 6).all(0)
        pos = np.flatnonzero(inside)
        is_new = pos < n_new
        ov = ok & ~is_new   # overlap with what is already there
        if ov.sum() > 2000:
            have = rgb[idx[pos[ov]]]
            mine = vals[:, ov].T
            gain = np.clip(have.std(0) / np.maximum(mine.std(0), 1), .75, 1.33)
            vals = (vals - mine.mean(0)[:, None]) * gain[:, None] + have.mean(0)[:, None]
            print("  match", sc_name, np.round(gain, 2), int(ov.sum()), "px", flush=True)
        use = ok & is_new
        tgt = idx[pos[use]]
        rgb[tgt] = vals[:, use].T
        got[tgt] = True
        if len(tgt):   # old pixels within BAND of the new ones fade toward this scene: no hard edge
            newm = np.zeros(h * w, bool); newm[tgt] = True
            d = ndimage.distance_transform_edt(~newm.reshape(h, w)).ravel()
            bl = ov & (d[idx[pos]] < BAND)
            t = idx[pos[bl]]
            a = (1 - d[t] / BAND)[:, None]
            rgb[t] = rgb[t] * (1 - a) + vals[:, bl].T * a
        src.close()
        print(sc_name, "->", round(100 * got.mean(), 1), "% filled", flush=True)
    rgb = 255 * (rgb / 255) ** 0.85 * 1.1
    rgb = np.clip((rgb - 110) * 1.08 + 110, 0, 255)
    rgb[~got] = SEA
    im = ImageEnhance.Color(Image.fromarray(rgb.reshape(h, w, 3).astype(np.uint8))).enhance(1.15)
    if land is not None:
        on = shapely.contains_xy(land, lon, lat).reshape(h, w)
        mask = Image.fromarray((on * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
        if dist:
            water = sea_blend(np.asarray(im, np.float32), ~on, dist(lon.reshape(h, w), lat.reshape(h, w)), mpp, keep=.25)
            water = Image.fromarray(np.clip(water, 0, 255).astype(np.uint8))
        else:
            water = Image.new("RGB", im.size, SEA)
        im = Image.composite(im, water, mask)
    im.save(out, "JPEG", quality=76, optimize=True, progressive=True)
    return [X0, Y0, round(X0 + w / sc), round(Y0 + h / sc)]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "merge":   # merge OVERVIEW_JSON OUT_TIF [SCENE ...]  (first valid pixel wins, in this order)
        print(merge(a[1], a[2], a[3:] or SCENES))
    elif a[0] == "ring":   # ring BOX_JSON OUT_JPG SCENES_JSON [--px N] [--land WKB --dist NPZ]
        import shapely
        land = shapely.from_wkb(open(a[a.index("--land") + 1], "rb").read()) if "--land" in a else None
        if land is not None:
            shapely.prepare(land)
        dist = dist_lookup(a[a.index("--dist") + 1]) if "--dist" in a else None
        px = int(a[a.index("--px") + 1]) if "--px" in a else 3072
        b = ring(json.load(open(a[1]))["box"], a[2], json.load(open(a[3])), px, land, dist)
        print(json.dumps({"ring": b}), os.path.getsize(a[2]) // 1024, "KB")
    elif a[0] == "dist":   # dist LAND_WKB OUT_NPZ LON0 LAT0 LON1 LAT1
        import shapely
        d, lo0, la1, step = coast_distance(shapely.from_wkb(open(a[1], "rb").read()), tuple(map(float, a[3:7])))
        np.savez_compressed(a[2], d=d, lo0=lo0, la1=la1, step=step)
        print(d.shape, float(d.max()))
    else:
        import shapely, shapely.prepared
        wkb = lambda f: shapely.prepared.prep(shapely.from_wkb(open(a[a.index(f) + 1], "rb").read())) if f in a else None
        only = set(open(a[a.index("--only") + 1]).read().split()) if "--only" in a else None
        land = shapely.from_wkb(open(a[a.index("--land") + 1], "rb").read()) if "--land" in a else None
        if land is not None:
            shapely.prepare(land)
        dist = dist_lookup(a[a.index("--dist") + 1]) if "--dist" in a else None
        names = build(a[1], a[3], a[2], int(a[4]), "--hi" in a, int(a[5]), wkb("--keep"), land, only, dist)
        d = a[3]
        print(len(names), "mosaics", sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d)) // 1024, "KB")
