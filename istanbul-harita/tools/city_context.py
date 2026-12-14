"""Add the surroundings of a city to its overview.json as "ctx": the land (coastal cities), forests
and parks, lakes and rivers, main roads, railways and towns outside the city's boundary. The page
draws them under the city, veiled, so the map does not end in a flat grey at the boundary.

Usage: MAP_CITY=paris python3 city_context.py CTX_DIR OVERVIEW_JSON [MERGED_TIF]
MERGED_TIF (from sat_tiles.py merge): where the satellite picture has real data ("sat"), so the page
shows the picture outside the city only there, not the black corners of the mosaics.
CTX_DIR comes from fetch_context.py. Everything inside the city's area is left out (the city's own
layers cover it). Numbers are packed as text like the detail tiles (merge_packs.pack_nums).
"""
import json, os, sys
import numpy as np
import pyarrow.parquet as pq
import shapely, shapely.geometry

import build_map as bm
import city_build as cb
from merge_packs import pack_nums

GREEN_MIN = 100_000     # m²: forests and parks smaller than this are left out
WATER_MIN = 20_000      # m²
POLY_TOL, LINE_TOL = 30, 16   # map units (0.5 m)


def area_of(ov):
    """The city's map area (units) from overview.json "area": rings, filled even-odd."""
    g = shapely.Polygon()
    for r in ov["area"]:
        pts = bm.undelta(r)
        if len(pts) >= 3:
            g = g.symmetric_difference(shapely.Polygon(pts).buffer(0))
    return g


def to_units(g):
    lon0, lat0 = bm.ORIGIN
    return shapely.transform(g, lambda c: np.column_stack(((c[:, 0] - lon0) * bm.KX / bm.UNIT, (lat0 - c[:, 1]) * bm.KY / bm.UNIT)))


def ring_text(coords):
    pts = [(round(x), round(y)) for x, y in coords]
    if pts and pts[0] == pts[-1]:
        pts = pts[:-1]
    out = []
    for p in pts:
        if not out or out[-1] != p:
            out.append(p)
    return pack_nums(bm.delta(out)) if len(out) >= 3 else None


def enc_polys(g):
    out = []
    for p in bm._polys(g.simplify(POLY_TOL)):
        rings = [t for t in (ring_text(r.coords) for r in [p.exterior, *p.interiors]) if t]
        if rings:
            out.append(rings)
    return out


def enc_lines(g):
    out = []
    for ln in bm._lines(g.simplify(LINE_TOL)):
        pts = []
        for x, y in ln.coords:
            q = (round(x), round(y))
            if not pts or pts[-1] != q:
                pts.append(q)
        if len(pts) >= 2:
            out.append(pack_nums(bm.delta(pts)))
    return out


def sat_cover(tif, f=8):
    """Polygon (lon/lat) of the pixels with data in the merged satellite picture, read at 1/f size,
    pulled 60 m inside its edge."""
    import rasterio, rasterio.features, rasterio.warp
    from rasterio.enums import Resampling
    with rasterio.open(tif) as src:
        h, w = src.height // f, src.width // f
        band = src.read(1, out_shape=(h, w), resampling=Resampling.nearest)
        tr = src.transform * src.transform.scale(src.width / w, src.height / h)
        ok = (band > 0).astype("uint8")
        polys = [shapely.geometry.shape(g) for g, v in rasterio.features.shapes(ok, mask=ok.astype(bool), transform=tr) if v]
        g = shapely.union_all(polys).buffer(-60).simplify(80)
        return shapely.geometry.shape(rasterio.warp.transform_geom(src.crs, "EPSG:4326", shapely.geometry.mapping(g)))


def build(ctx_dir, overview, tif=None):
    bm.set_origin(*cb.ORIGIN)
    ov = json.load(open(overview, encoding="utf-8"))
    area = area_of(ov)
    lon0, la0, lon1, la1 = json.load(open(os.path.join(ctx_dir, "box.json")))["box"]
    box = to_units(shapely.box(lon0, la0, lon1, la1))
    m2 = (bm.UNIT ** 2)   # unit² -> m²
    rd = lambda f, cols=None: pq.read_table(os.path.join(ctx_dir, f + ".parquet"), columns=cols).to_pylist()
    geo = lambda r: to_units(shapely.from_wkb(r["geometry"]))
    out = {}
    land_rows = [r for r in rd("land") if r["subtype"] == "land"]
    edge = area.boundary
    if land_rows:   # a coastal city: the land outside, the sea is the background
        land = shapely.union_all([geo(r) for r in land_rows]).intersection(box)
        out["land"] = enc_polys(land.difference(area))
        edge = edge.intersection(land.buffer(20))   # the boundary on land only, not across the sea
    out["edge"] = enc_lines(edge)
    green = [g for r in rd("land") if r["subtype"] == "forest" for g in [geo(r)] if g.area * m2 >= GREEN_MIN]
    green += [g for r in rd("land_use") for g in [geo(r)] if g.area * m2 >= GREEN_MIN]
    if green:
        out["green"] = enc_polys(shapely.union_all(green).intersection(box).difference(area))
    water = [g for r in rd("water") if r["subtype"] != "ocean" for g in [geo(r)]
             if g.geom_type in ("Polygon", "MultiPolygon") and g.area * m2 >= WATER_MIN]
    if water:
        out["water"] = enc_polys(shapely.union_all(water).intersection(box).difference(area))
    roads = {"a": [], "p": []}
    for r in rd("roads"):
        roads["a" if r["class"] in ("motorway", "trunk") else "p"].append(geo(r))
    out["road"] = [{"c": c, "p": p} for c, gs in roads.items() if gs
                   for p in enc_lines(shapely.union_all(gs).intersection(box).difference(area))]
    rails = [geo(r) for r in rd("rail") if not any("is_tunnel" in (f.get("values") or []) for f in r.get("rail_flags") or [])]
    if rails:
        out["rail"] = enc_lines(shapely.union_all(rails).intersection(box).difference(area))
    towns = []
    for r in rd("towns", ["geometry", "names", "population"]):
        n = (r["names"] or {}).get("primary")
        g = geo(r)
        if n and g.geom_type == "Point" and not area.contains(g) and box.contains(g):
            towns.append([n, round(g.x), round(g.y), r["population"] or 0])
    towns.sort(key=lambda t: -t[3])
    out["town"] = towns[:400]
    out["box"] = [round(v) for v in box.bounds]   # the page keeps the view inside this
    if tif:
        out["sat"] = enc_polys(to_units(sat_cover(tif)).intersection(box))
    ov["ctx"] = out
    with open(overview, "w", encoding="utf-8") as f:
        json.dump(ov, f, ensure_ascii=False, separators=(",", ":"))
    return {k: len(v) for k, v in out.items()}


if __name__ == "__main__":
    print(build(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None), os.path.getsize(sys.argv[2]) // 1024, "KB")
