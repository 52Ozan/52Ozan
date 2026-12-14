"""Build sehir/data/places.json for the city map.

Usage: python3 city_build_places.py RAW_DIR OUT_JSON REPORT_TXT
Checks curated coordinates against named Overture features, derives stations
(with line names from nearby rail segments), area labels from divisions,
and walking routes on the street graph around each route.
"""
import json, math, os, re, sys, unicodedata
from collections import defaultdict

import build_map as bm
import city_build as cb
import cities
if cities.NAME != "istanbul":   # every other city has its own <name>_places.py
    cp = __import__(cities.NAME + "_places")
    class yp:   # no Historic Peninsula set outside İstanbul
        POI, AREAS = [], []
else:
    import city_places as cp
    import places as yp
from build_places import walk_graph, route, _simplify, WALKABLE, largest_component


def fold(s):
    s = s.replace("İ", "i").replace("I", "ı").lower().replace("ı", "i")
    s = "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s)


def line_ref(name):
    if not name:
        return None
    if name.startswith("Marmaray"):
        return "Marmaray"
    if "Kazlıçeşme Raylı" in name:
        return "B1"
    m = re.search(r"\(?\b([MTF]\d{1,2}[AB]?)\b\)?", name)
    if m and (name.startswith(m.group(1)) or "(" + m.group(1) + ")" in name):
        return m.group(1)
    return None


def build(raw, report):
    import shapely, pyarrow.parquet as pq
    from shapely.strtree import STRtree

    bm.set_origin(*cb.ORIGIN)
    P = lambda lon, lat: bm.project(lon, lat)
    rd = lambda f, cols: pq.read_table(os.path.join(raw, f + ".parquet"), columns=cols).to_pylist()
    rep = []

    # ---- named features for coordinate checks
    named = []
    for f, cols in [("building", ["names", "geometry"]), ("infrastructure", ["names", "geometry", "class"]),
                    ("land_use", ["names", "geometry"])]:
        for r in rd(f, cols):
            n = (r.get("names") or {}).get("primary")
            if n:
                c = shapely.from_wkb(r["geometry"]).centroid
                named.append((fold(n), n, c.x, c.y, f))

    def find(q, lat, lon, maxd=2500):
        only = "building" if q.startswith("b:") else None
        fq, best = fold(q[2:] if only else q), None
        for fn, n, x, y, f in named:
            if fq in fn and (only is None or f == only):
                d = math.dist(P(x, y), P(lon, lat)) * bm.UNIT
                if d < maxd and (best is None or d < best[0]):
                    best = (d, n, x, y, f)
        return best

    poi = []
    for t in yp.POI:
        pid, ad, cat, lat, lon, o, donem, metin, alt = t
        bolge = "Beyoğlu" if pid == "galata-kulesi" else "Fatih"
        poi.append((pid, ad, cat, lat, lon, o, donem, metin, alt, bolge))
    for t in cp.NEW:
        pid, ad, cat, lat, lon, o, donem, metin, alt, bolge, q = t
        if q:
            b = find(q, lat, lon)
            if b:
                rep.append(f"{pid:22s} {b[0]:6.0f} m -> {b[1]} [{b[4]}]")
                if b[0] > 25:
                    lat, lon = b[3], b[2]
            else:
                rep.append(f"{pid:22s}   YOK  '{q}'")
        if pid in cp.FIX:
            lat, lon = cp.FIX[pid]
        poi.append((pid, ad, cat, lat, lon, o, donem, metin, alt, bolge))

    # ---- stations
    seg = rd("segment", ["geometry", "subtype", "class", "names"])
    rails = [(shapely.from_wkb(r["geometry"]), line_ref((r["names"] or {}).get("primary")), r["class"])
             for r in seg if r["subtype"] == "rail" and r["class"] != "unknown"]
    tree = STRtree([g for g, _, _ in rails])
    tram_geoms = [g for g, _, c in rails if c == "tram"]
    tram_tree = STRtree(tram_geoms)
    deg = 1 / bm.KY

    def lines_near(pt, r=150):
        out = set()
        for i in tree.query(pt.buffer(r * deg)):
            if rails[i][1] and rails[i][0].distance(pt) < r * deg:
                out.add(rails[i][1])
        order = lambda s: (s[0] != "M", s[0] != "T", s)
        return sorted(out, key=order)

    inf = rd("infrastructure", ["names", "geometry", "class"])
    cand = []
    for r in inf:
        n = (r.get("names") or {}).get("primary")
        if not n:
            continue
        g = shapely.from_wkb(r["geometry"]).centroid
        if r["class"] in ("subway_station", "railway_station"):
            cand.append(("rail", n, g))
        elif r["class"] in ("platform", "stop_position"):
            near = tram_tree.query(g.buffer(40 * deg))
            if any(tram_geoms[i].distance(g) < 30 * deg for i in near):
                cand.append(("tram", n, g))
    groups = []
    for kind, n, g in cand:
        x, y = P(g.x, g.y)
        for gr in groups:
            if gr["kind"] == kind and gr["f"] == fold(n) and math.dist((gr["x"], gr["y"]), (x, y)) < 600:
                gr["pts"].append((x, y, g)); break
        else:
            groups.append({"kind": kind, "f": fold(n), "ad": n, "x": x, "y": y, "pts": [(x, y, g)]})
    stations = []
    for gr in groups:
        x = round(sum(p[0] for p in gr["pts"]) / len(gr["pts"]))
        y = round(sum(p[1] for p in gr["pts"]) / len(gr["pts"]))
        hats = set()
        for _, _, g in gr["pts"]:
            hats |= set(lines_near(g))
        hats = [h for h in hats if (h[0] == "T") == (gr["kind"] == "tram")]
        if not hats:
            continue
        hats.sort(key=lambda s: (s[0] not in "MT", s))
        stations.append({"kind": gr["kind"], "ad": gr["ad"], "hat": " · ".join(hats), "x": x, "y": y})

    # ---- piers
    ferries = [(fold((r["names"] or {}).get("primary")), shapely.from_wkb(r["geometry"]).centroid)
               for r in inf if r["class"] == "ferry_terminal" and (r.get("names") or {}).get("primary")]
    piers = []
    for ad, lat, lon, note in cp.PIERS:
        if ad in cp.FIX_PIERS:
            lat, lon = cp.FIX_PIERS[ad]
            x, y = P(lon, lat)
            piers.append({"ad": ad, "not": note, "x": x, "y": y}); continue
        fa, best = fold(ad), None
        for fn, g in ferries:
            if fa in fn:
                d = math.dist(P(g.x, g.y), P(lon, lat)) * bm.UNIT
                if d < 1500 and (best is None or d < best[0]):
                    best = (d, g)
        if best:
            lon, lat = best[1].x, best[1].y
        else:
            rep.append(f"iskele {ad}: veride bulunamadı, yaklaşık konum")
        x, y = P(lon, lat)
        piers.append({"ad": ad, "not": note, "x": x, "y": y})

    # ---- areas
    areas = [{"ad": n, "s": 3, **dict(zip("xy", P(lo, la)))} for n, la, lo in cp.WATER]
    seen = []
    curated = [(n, la, lo, 2) for n, la, lo in cp.SEMT] + [(n, la, lo, s) for n, la, lo, s in yp.AREAS if s < 3]
    for n, la, lo, s in curated:
        x, y = P(lo, la)
        if any(fold(n) == f and math.dist((x, y), q) < 1600 for f, q in seen):
            continue
        seen.append((fold(n), (x, y)))
        areas.append({"ad": n, "s": s, "k": "semt", "x": x, "y": y})
    pv = cb.province(raw)
    for r in rd("division", ["names", "geometry", "subtype"]):
        n = (r.get("names") or {}).get("primary")
        if not n or r["subtype"] not in ("county", "macrohood"):
            continue
        if pv and not pv[1].contains(shapely.from_wkb(r["geometry"])):
            continue
        if r["subtype"] == "macrohood" and n.endswith("Mahallesi"):
            continue
        g = shapely.from_wkb(r["geometry"]).centroid
        x, y = P(g.x, g.y)
        s = 2 if r["subtype"] == "county" else 1
        if any(fold(n) == f and math.dist((x, y), q) < 1600 for f, q in seen):
            continue
        seen.append((fold(n), (x, y)))
        areas.append({"ad": n, "s": s, "k": "ilçe" if r["subtype"] == "county" else "semt", "x": x, "y": y})

    # ---- routes
    walk = []
    for r in seg:
        if r["subtype"] == "road" and r["class"] in WALKABLE:
            g = shapely.from_wkb(r["geometry"])
            pts = [P(x, y) for x, y in g.coords]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            walk.append((min(xs), min(ys), max(xs), max(ys), pts))
    by_id = {p[0]: P(p[4], p[3]) for p in poi}
    routes = []
    for rid, ad, ozet, stops in cp.ROUTES:
        pts = [by_id[s] for s in stops]
        m = 3000
        x0, y0 = min(p[0] for p in pts) - m, min(p[1] for p in pts) - m
        x1, y1 = max(p[0] for p in pts) + m, max(p[1] for p in pts) + m
        g = largest_component(walk_graph(w[4] for w in walk if w[0] < x1 and w[2] > x0 and w[1] < y1 and w[3] > y0))
        path, metres = route(g, pts)
        routes.append({"id": rid, "ad": ad, "ozet": ozet, "stops": stops, "p": bm.delta(_simplify(path)),
                       "m": round(metres), "dk": round(metres / 1000 / 4.0 * 60 / 5) * 5})
        rep.append(f"rota {rid}: {round(metres)} m")

    out_poi = [{"id": pid, "ad": ad, "cat": cat, **dict(zip("xy", P(lon, lat))), "la": round(lat, 5), "lo": round(lon, 5), "o": o, "donem": donem,
                "metin": metin, "alt": alt, "bolge": bolge}
               for pid, ad, cat, lat, lon, o, donem, metin, alt, bolge in poi]
    with open(report, "w", encoding="utf-8") as f:
        f.write("\n".join(rep))
    return {"cats": cp.CATS, "poi": out_poi, "stations": stations, "pier": piers,
            "areas": areas, "routes": routes}


if __name__ == "__main__":
    data = build(sys.argv[1], sys.argv[3])
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    print({k: len(v) for k, v in data.items()}, os.path.getsize(sys.argv[2]) // 1024, "KB")
