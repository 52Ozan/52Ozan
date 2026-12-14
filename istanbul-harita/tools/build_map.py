"""Turn the raw Overture extract into the compact site/data/map.json.

Usage: python3 build_map.py RAW_DIR OUT_JSON
Coordinates are integers in UNIT metres from ORIGIN, x east, y south.
Every ring/line is delta-encoded: [x0, y0, dx1, dy1, ...].
"""
import json, math, os, sys

ORIGIN = (28.95, 41.0175)
UNIT = 0.5  # metres per integer step
BBOX = (28.905, 40.990, 28.995, 41.045)
KX = math.cos(math.radians(ORIGIN[1])) * 111320.0
KY = 110574.0


def set_origin(lon, lat):
    """Move the projection origin (used by the city build)."""
    global ORIGIN, KX
    ORIGIN = (lon, lat)
    KX = math.cos(math.radians(lat)) * 111320.0


def unproject(x, y):
    return (x * UNIT / KX + ORIGIN[0], ORIGIN[1] - y * UNIT / KY)


def project(lon, lat):
    return (round((lon - ORIGIN[0]) * KX / UNIT), round((ORIGIN[1] - lat) * KY / UNIT))


def delta(pts):
    out, px, py = [], 0, 0
    for x, y in pts:
        out += [x - px, y - py]
        px, py = x, y
    return out


def undelta(arr):
    if isinstance(arr, str):   # packed as text (merge_packs.pack_nums)
        import merge_packs
        arr = merge_packs.unpack_nums(arr)
    pts, x, y = [], 0, 0
    for i in range(0, len(arr), 2):
        x += arr[i]; y += arr[i + 1]
        pts.append((x, y))
    return pts


# ---------- geometry helpers (shapely only needed for the real build) ----------

def _proj_coords(coords):
    out = []
    for c in coords:
        p = project(c[0], c[1])
        if not out or out[-1] != p:
            out.append(p)
    return out


def _clip_box():
    import shapely
    return shapely.box(*BBOX)


def _polys(g):
    t = g.geom_type
    if t == "Polygon":
        return [g]
    if t in ("MultiPolygon", "GeometryCollection"):
        return [p for x in g.geoms for p in _polys(x)]
    return []


def _lines(g):
    t = g.geom_type
    if t == "LineString":
        return [g]
    if t in ("MultiLineString", "GeometryCollection"):
        return [p for x in g.geoms for p in _lines(x)]
    if t == "Polygon":
        return [g.exterior]
    return []


def enc_poly(g, tol_deg, min_area=0.0):
    """Polygon(s) -> list of polygons, each a list of delta-encoded rings."""
    out = []
    g = g.simplify(tol_deg, preserve_topology=True)
    for p in _polys(g):
        if p.area * KX * KY < min_area:
            continue
        rings = []
        for r in [p.exterior, *p.interiors]:
            pts = _proj_coords(r.coords)
            if len(pts) >= 4:
                rings.append(delta(pts[:-1] if pts[0] == pts[-1] else pts))
        if rings:
            out.append(rings)
    return out


def enc_lines(g, tol_deg):
    out = []
    for ln in _lines(g.simplify(tol_deg)):
        pts = _proj_coords(ln.coords)
        if len(pts) >= 2:
            out.append(delta(pts))
    return out


def above_ground(g, row, field):
    """Split a line at its tunnel ranges (Overture linear refs) and keep the rest."""
    from shapely.ops import substring
    rng = [f.get("between") for f in row.get(field) or [] if "is_tunnel" in (f.get("values") or [])]
    if not rng:
        return [g]
    if any(r is None for r in rng):
        return []
    parts, pos = [], 0.0
    for a, b in sorted(rng):
        if a > pos:
            parts.append((pos, a))
        pos = max(pos, b)
    if pos < 1:
        parts.append((pos, 1.0))
    return [substring(g, a, b, normalized=True) for a, b in parts if b - a > 1e-6]


def _flag(row, field, name):
    for f in row.get(field) or []:
        if name in (f.get("values") or []) and not f.get("between"):
            return True
    return False


def _name(row):
    return (row.get("names") or {}).get("primary")


ROAD_CLASS = {
    "motorway": "a", "trunk": "a", "primary": "p", "secondary": "s", "tertiary": "t",
    "residential": "r", "unclassified": "r", "living_street": "r", "unknown": "r",
    "service": "v", "pedestrian": "z", "footway": "f", "path": "f", "cycleway": "f",
    "track": "f", "steps": "x",
}
GREEN = {"park", "grass", "garden", "recreation_ground", "nature_reserve", "meadow",
         "flowerbed", "forest", "wood", "grassland", "scrub", "playground", "pitch"}
CEMETERY = {"cemetery", "grave_yard"}
PLAZA = {"plaza", "pedestrian"}
SACRED_BUILDING = {"mosque", "church", "synagogue", "religious", "cathedral", "chapel",
                   "monastery", "shrine", "temple"}


def build(raw):
    import shapely, shapely.prepared, pyarrow.parquet as pq

    clip = _clip_box()
    deg = 1.0 / KY  # ~1 m in degrees
    names, name_ix = [], {}

    def nid(n):
        if not n:
            return -1
        if n not in name_ix:
            name_ix[n] = len(names); names.append(n)
        return name_ix[n]

    def rows(f):
        p = os.path.join(raw, f + ".parquet")
        return pq.read_table(p).to_pylist() if os.path.exists(p) else []

    def geom(r):
        g = shapely.from_wkb(r["geometry"])
        return g if g.intersects(clip) else None

    L = {k: [] for k in ["land", "water", "green", "cem", "plaza", "build", "sacred",
                         "wall", "tower", "tram", "train", "ferry", "road"]}

    land_rows = rows("land")
    land = shapely.union_all([g for r in land_rows if r["class"] == "land"
                              and (g := geom(r)) is not None]).intersection(clip.buffer(0.002))
    L["land"] += enc_poly(land, 1.5 * deg, 4)
    on_land = shapely.prepared.prep(land)

    def green(g):  # vegetation and land use never paint over the sea
        return g if on_land.contains(g) else g.intersection(land)

    for r in land_rows:
        if r["class"] in GREEN and (g := geom(r)) is not None:
            L["green"] += enc_poly(green(g.intersection(clip)), 0.8 * deg, 60)
    for r in rows("water"):
        if r["subtype"] in ("ocean", "physical"):
            continue
        if (g := geom(r)) is not None and g.geom_type in ("Polygon", "MultiPolygon"):
            L["water"] += enc_poly(g.intersection(clip.buffer(0.002)), 1.0 * deg, 20)
    for r in rows("land_use"):
        c = r["class"]
        key = "green" if c in GREEN else "cem" if c in CEMETERY else "plaza" if c in PLAZA else None
        if key and (g := geom(r)) is not None:
            L[key] += enc_poly(green(g.intersection(clip)), 0.8 * deg, 40)
    for r in rows("infrastructure"):
        c = r["class"]
        if c == "city_wall" and (g := geom(r)) is not None:
            L["wall"] += enc_lines(g.intersection(clip), 1.0 * deg)
        elif c == "defensive" and (g := geom(r)) is not None:
            p = g.representative_point()
            L["tower"].append(list(project(p.x, p.y)))
    for r in rows("segment"):
        g = geom(r)
        if g is None:
            continue
        st, c = r["subtype"], r["class"]
        if st == "water":
            L["ferry"] += enc_lines(g.intersection(clip), 2 * deg)
            continue
        field = "rail_flags" if st == "rail" else "road_flags"
        for part in above_ground(g, r, field):
            part = part.intersection(clip)
            if part.is_empty:
                continue
            if st == "rail":
                if c == "tram":
                    L["tram"] += enc_lines(part, 1 * deg)
                elif c in ("standard_gauge", "unknown"):
                    L["train"] += enc_lines(part, 1 * deg)
                continue
            rc = ROAD_CLASS.get(c)
            if rc:
                for p in enc_lines(part, 0.6 * deg):
                    L["road"].append({"c": rc, "n": nid(_name(r)), "p": p})
    for r in rows("building"):
        g = geom(r)
        if g is None:
            continue
        key = "sacred" if (r.get("class") in SACRED_BUILDING) else "build"
        L[key] += enc_poly(g.intersection(clip), 0.35 * deg, 6)

    x0, y0 = project(BBOX[0], BBOX[3])
    x1, y1 = project(BBOX[2], BBOX[1])
    return {"origin": list(ORIGIN), "unit": UNIT, "bounds": [x0, y0, x1, y1],
            "names": names, **L}


if __name__ == "__main__":
    data = build(sys.argv[1])
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print({k: len(v) for k, v in data.items() if isinstance(v, list)},
          os.path.getsize(sys.argv[2]) // 1024, "KB")
