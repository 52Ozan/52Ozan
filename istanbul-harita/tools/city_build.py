"""Build the map of the whole province: data/overview.json, packed detail tiles
data/t/{pack}.json, data/streets.json.

Usage: python3 city_build.py RAW_DIR OUT_DIR
The area is İstanbul's province polygon with its waters (division_area.parquet in RAW_DIR);
without that file the old city-centre boxes are used.
Same encoding as build_map: integers in 0.5 m units from ORIGIN, rings/lines delta-encoded.
Detail tiles are 2.5 km squares; neighbouring tiles are packed into one file (quadtree,
at most PACK_LIMIT bytes) so the whole province stays within the artifact's file limit.
"""
import json, math, os, sys
from collections import defaultdict

import build_map as bm
import cities

ORIGIN = cities.CITY["origin"]   # MAP_CITY picks the city (tools/cities.py)
BBOX = (28.84, 40.84, 29.15, 41.19)   # overall bounds
AREAS = [(28.84, 40.84, 29.12, 41.19), (29.12, 40.84, 29.15, 40.89)]  # city + Büyükada strip
TILE = 5000          # 2.5 km
BIG = 50000.0        # m²: parks larger than this go to the overview
PACK_LIMIT = 1_400_000
PACK_TOP = 8         # tiles per side of the largest pack


def pack_tiles(sizes, limit=PACK_LIMIT, top=PACK_TOP):
    """sizes: {(i, j): bytes} -> {(i, j): pack name}. Quadtree from top x top blocks; a block is
    split in four while its tiles weigh more than `limit` (single tiles are never split)."""
    out = {}

    def go(n, bi, bj, keys):
        if n == 1 or sum(sizes[k] for k in keys) <= limit:
            name = f"{n}_{bi}_{bj}"
            for k in keys:
                out[k] = name
            return
        h = n // 2
        for di in (0, 1):
            for dj in (0, 1):
                sub = [k for k in keys if math.floor(k[0] / h) == bi * 2 + di and math.floor(k[1] / h) == bj * 2 + dj]
                if sub:
                    go(h, bi * 2 + di, bj * 2 + dj, sub)

    blocks = defaultdict(list)
    for k in sizes:
        blocks[(math.floor(k[0] / top), math.floor(k[1] / top))].append(k)
    for (bi, bj), keys in blocks.items():
        go(top, bi, bj, keys)
    return out


def province(raw):
    """(map area polygon, land-only polygon) of the city (cities.CITY["area"]), or None."""
    import shapely, pyarrow.parquet as pq
    p = os.path.join(raw, "division_area.parquet")
    if not os.path.exists(p):
        return None
    sea = land = None
    spec = cities.CITY["area"]
    rows = pq.read_table(p, columns=["geometry", "subtype", "names", "is_land", "is_territorial"]).to_pylist()
    if "locality" in spec:   # a coastal city: its land, and the sea off it out to spec["sea"] degrees
        land = next(shapely.from_wkb(r["geometry"]) for r in rows if r["subtype"] == "locality" and r["is_land"]
                    and (r["names"] or {}).get("primary") == spec["locality"])
        reach = land.buffer(spec["sea"])
        country = shapely.union_all([shapely.clip_by_rect(shapely.from_wkb(r["geometry"]), *reach.bounds) for r in rows
                                     if r["subtype"] == "country" and r["is_land"] and (r["names"] or {}).get("primary") == spec["country"]])
        area = shapely.union_all([land, reach.difference(country)]).buffer(0.0005).buffer(-0.0005)
        return area.simplify(0.0002), land.simplify(0.0002)
    if "county" in spec:   # a county whose outline takes in its waters (Manhattan): that is the area, its land
        # is the part on the country's land
        area = next(shapely.from_wkb(r["geometry"]) for r in rows if r["subtype"] == "county" and r["is_land"]
                    and (r["names"] or {}).get("primary") == spec["county"])
        country = shapely.union_all([shapely.clip_by_rect(shapely.from_wkb(r["geometry"]), *area.buffer(0.01).bounds) for r in rows
                                     if r["subtype"] == "country" and r["is_land"] and (r["names"] or {}).get("primary") == spec["country"]])
        return area.simplify(0.0002), area.intersection(country).simplify(0.0002)
    if "counties" in spec:   # a city made of districts and no sea of its own: the union is both
        u = shapely.union_all([shapely.from_wkb(r["geometry"]) for r in rows if r["subtype"] == "county" and r["is_land"]
                               and (r["names"] or {}).get("primary") in spec["counties"]])
        area = u.buffer(0.008).buffer(-0.008)   # close the river between boroughs whose edges stop at the banks
        return area.simplify(0.0002), u.simplify(0.0002)
    for r in rows:
        if r["subtype"] == "region" and (r["names"] or {}).get("primary") == spec["region"]:
            g = shapely.from_wkb(r["geometry"])
            if r["is_land"]:
                land = g
            elif r["is_territorial"]:
                sea = g
    return sea.simplify(0.0004), land.simplify(0.0002)


def tile_of(x, y):
    return (math.floor(x / TILE), math.floor(y / TILE))


def label_of(pts, name_ix):
    """Longest straight piece of a line -> (name, mid x, mid y, angle*1000 upright, length)."""
    best, bi = -1, 0
    for i in range(len(pts) - 1):
        d = math.dist(pts[i], pts[i + 1])
        if d > best:
            best, bi = d, i
    (x1, y1), (x2, y2) = pts[bi], pts[bi + 1]
    ang = math.atan2(y2 - y1, x2 - x1)
    if ang > math.pi / 2:
        ang -= math.pi
    if ang < -math.pi / 2:
        ang += math.pi
    return (name_ix, round((x1 + x2) / 2), round((y1 + y2) / 2), round(ang * 1000), round(best))


def cluster_streets(points, gap=2400):
    """points: (name, x, y). Same name within `gap` units joins one cluster.
    Returns [name, x0, y0, x1, y1]."""
    by = defaultdict(list)
    for n, x, y in points:
        by[n].append((x, y))
    out = []
    for n, ps in by.items():
        cl = []
        for x, y in sorted(ps):
            for c in cl:
                if c[0] - gap <= x <= c[2] + gap and c[1] - gap <= y <= c[3] + gap:
                    c[0], c[1], c[2], c[3] = min(c[0], x), min(c[1], y), max(c[2], x), max(c[3], y)
                    break
            else:
                cl.append([x, y, x, y])
        out += [[n, *c] for c in cl]
    return out


def build(raw, out):
    import shapely, shapely.prepared, pyarrow.parquet as pq

    bm.set_origin(*ORIGIN)
    deg = 1.0 / bm.KY
    pv = province(raw)
    clip = pv[0] if pv else shapely.union_all([shapely.box(*b) for b in AREAS]).simplify(0)
    bbox = clip.bounds
    pclip = shapely.prepared.prep(clip)
    os.makedirs(os.path.join(out, "t"), exist_ok=True)

    def rows(f, cols=None):
        p = os.path.join(raw, f + ".parquet")
        return pq.read_table(p, columns=cols).to_pylist() if os.path.exists(p) else []

    def geom(r):
        g = shapely.from_wkb(r["geometry"])
        return g if pclip.intersects(g) else None

    def area_m2(g):
        return g.area * bm.KX * bm.KY

    O = defaultdict(list)                       # overview layers
    T = defaultdict(lambda: defaultdict(list))  # tiles -> layers
    tnames = defaultdict(dict)                  # tile -> name -> local index

    def tname(t, n):
        d = tnames[t]
        if n not in d:
            d[n] = len(d)
        return d[n]

    def centre_tile(g):
        c = g.centroid
        return tile_of(*bm.project(c.x, c.y))

    # land & coast
    land = shapely.union_all([g for r in rows("land") if r["class"] == "land"
                              and (g := geom(r)) is not None]).intersection(clip.buffer(0.003))
    O["land"] = bm.enc_poly(land, 4 * deg, 400)
    on_land = shapely.prepared.prep(land)

    def onland(g):
        return g if on_land.contains(g) else g.intersection(land)

    def area_feature(key, g, tol=0.8):
        g = onland(g.intersection(clip))
        if g.is_empty:
            return
        if area_m2(g) > BIG:
            O[key] += bm.enc_poly(g, 5 * deg, 200)
        else:
            T[centre_tile(g)][key] += bm.enc_poly(g, tol * deg, 40)

    for r in rows("land"):
        if r["class"] in bm.GREEN and (g := geom(r)) is not None:
            area_feature("green", g)
    for r in rows("water"):
        if r["subtype"] in ("ocean", "physical"):
            continue
        g = geom(r)
        if g is None or g.geom_type not in ("Polygon", "MultiPolygon"):
            continue
        g = g.intersection(clip)
        if area_m2(g) > 2000:
            O["water"] += bm.enc_poly(g, 2 * deg, 200)
        else:
            T[centre_tile(g)]["water"] += bm.enc_poly(g, 0.8 * deg, 20)
    for r in rows("land_use"):
        c = r["class"]
        key = "green" if c in bm.GREEN else "cem" if c in bm.CEMETERY else "plaza" if c in bm.PLAZA else None
        if key and (g := geom(r)) is not None:
            area_feature(key, g)
    for r in rows("infrastructure"):
        c = r["class"]
        if c == "city_wall" and (g := geom(r)) is not None:
            O["wall"] += bm.enc_lines(g.intersection(clip), 1.0 * deg)
        elif c == "defensive" and (g := geom(r)) is not None:
            p = g.representative_point()
            O["tower"].append(list(bm.project(p.x, p.y)))

    # roads, rail, ferries
    street_pts = []
    names, name_ix = [], {}

    def gname(n):
        if n not in name_ix:
            name_ix[n] = len(names); names.append(n)
        return name_ix[n]

    ov_roads = defaultdict(list)   # overview roads, merged per (class, name) below
    for r in rows("segment"):
        g = geom(r)
        if g is None:
            continue
        st, c = r["subtype"], r["class"]
        if st == "water":
            O["ferry"] += bm.enc_lines(g.intersection(clip), 3 * deg)
            continue
        field = "rail_flags" if st == "rail" else "road_flags"
        name = bm._name(r)
        for part in bm.above_ground(g, r, field):
            part = part if pclip.contains(part) else part.intersection(clip)
            if part.is_empty:
                continue
            if st == "rail":
                if c == "tram":
                    O["tram"] += bm.enc_lines(part, 1 * deg)
                elif c in ("standard_gauge", "subway", "light_rail", "narrow_gauge"):
                    O["train"] += bm.enc_lines(part, 1 * deg)
                continue
            rc = bm.ROAD_CLASS.get(c)
            if not rc:
                continue
            if rc in "apst":
                ov_roads[(rc, name)].append(part)
            x0, y0 = bm.project(part.bounds[0], part.bounds[3])
            x1, y1 = bm.project(part.bounds[2], part.bounds[1])
            for i in range(math.floor(x0 / TILE), math.floor(x1 / TILE) + 1):
                for j in range(math.floor(y0 / TILE), math.floor(y1 / TILE) + 1):
                    lo0, la1 = bm.unproject(i * TILE, j * TILE)
                    lo1, la0 = bm.unproject((i + 1) * TILE, (j + 1) * TILE)
                    piece = shapely.clip_by_rect(part, lo0, la0, lo1, la1)
                    if piece.is_empty:
                        continue
                    for ln in bm._lines(piece.simplify(0.6 * deg)):
                        pts = bm._proj_coords(ln.coords)
                        if len(pts) < 2:
                            continue
                        if rc not in "apst":
                            T[(i, j)]["road"].append({"c": rc, "p": bm.delta(pts),
                                                      **({"n": tname((i, j), name)} if name else {})})
                        if name:
                            lab = label_of(pts, tname((i, j), name))
                            if lab[4] >= 30:
                                T[(i, j)]["lab"].append(list(lab[:4]) + [lab[4], rc])
                            street_pts.append((name, lab[1], lab[2]))

    for (rc, name), parts in ov_roads.items():
        merged = shapely.line_merge(shapely.union_all([p for g in parts for p in bm._lines(g)]))
        for p in bm.enc_lines(merged, 1.6 * deg):
            O["road"].append({"c": rc, "p": p, **({"n": gname(name)} if name else {})})

    for r in rows("building", ["geometry", "class"]):
        g = shapely.from_wkb(r["geometry"])
        c = g.centroid
        if not pclip.contains(c):
            continue
        key = "sacred" if r.get("class") in bm.SACRED_BUILDING else "build"
        T[centre_tile(g)][key] += bm.enc_poly(g, 0.35 * deg, 6)

    # write tiles, packed
    enc = {}
    for t, lay in T.items():
        if not any(lay.values()):
            continue
        d = {k: v for k, v in lay.items() if v}
        d["names"] = sorted(tnames[t], key=tnames[t].get)
        enc[t] = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
    packs = pack_tiles({t: len(v.encode()) for t, v in enc.items()})
    files = defaultdict(list)
    for t, name in packs.items():
        files[name].append(f'"{t[0]}_{t[1]}":{enc[t]}')
    for name, parts in files.items():
        with open(os.path.join(out, "t", name + ".json"), "w", encoding="utf-8") as f:
            f.write("{" + ",".join(parts) + "}")
    index = {f"{t[0]}_{t[1]}": name for t, name in packs.items()}

    x0, y0 = bm.project(bbox[0], bbox[3])
    x1, y1 = bm.project(bbox[2], bbox[1])
    rings = [bm.delta(bm._proj_coords(g.exterior.coords)) for g in getattr(clip, "geoms", [clip])]
    overview = {"origin": list(ORIGIN), "unit": bm.UNIT, "tile": TILE, "bounds": [x0, y0, x1, y1],
                "tiles": index, "names": names, "area": rings, **O}
    with open(os.path.join(out, "overview.json"), "w", encoding="utf-8") as f:
        json.dump(overview, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(out, "streets.json"), "w", encoding="utf-8") as f:
        json.dump(cluster_streets(street_pts), f, ensure_ascii=False, separators=(",", ":"))
    return overview


if __name__ == "__main__":
    ov = build(sys.argv[1], sys.argv[2])
    sz = lambda f: os.path.getsize(os.path.join(sys.argv[2], f)) // 1024
    print({k: len(v) for k, v in ov.items() if isinstance(v, (list, dict))})
    td = os.path.join(sys.argv[2], "t")
    ps = [os.path.getsize(os.path.join(td, f)) for f in os.listdir(td)]
    print("overview", sz("overview.json"), "KB; streets", sz("streets.json"), "KB; tiles",
          len(ov["tiles"]), "in", len(ps), "packs,", sum(ps) // 1048576, "MB, largest", max(ps) // 1024, "KB")
