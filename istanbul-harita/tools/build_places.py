"""Build site/data/places.json: landmarks, stops, piers, area labels and
walking routes computed on the real footway/street graph.

Usage: python3 build_places.py RAW_DIR OUT_JSON
"""
import heapq, json, math, os, sys

from build_map import project, delta, UNIT
import places

WALKABLE = {"primary", "secondary", "tertiary", "residential", "unclassified",
            "living_street", "unknown", "service", "pedestrian", "footway", "path",
            "steps", "cycleway", "track"}


def walk_graph(lines):
    """lines: iterable of point lists in map units -> adjacency dict."""
    g = {}
    for pts in lines:
        for a, b in zip(pts, pts[1:]):
            if a == b:
                continue
            d = math.dist(a, b)
            g.setdefault(a, {})[b] = d
            g.setdefault(b, {})[a] = d
    return g


def largest_component(g):
    """Keep only the biggest connected part, so every snapped stop is reachable."""
    seen, best = set(), set()
    for n in g:
        if n in seen:
            continue
        comp, stack = {n}, [n]
        while stack:
            u = stack.pop()
            for v in g[u]:
                if v not in comp:
                    comp.add(v); stack.append(v)
        seen |= comp
        if len(comp) > len(best):
            best = comp
    return {u: {v: w for v, w in g[u].items() if v in best} for u in best}


def _nearest(g, p, grid):
    cx, cy = int(p[0] // 200), int(p[1] // 200)
    best, bd = None, float("inf")
    for r in range(0, 6):
        for i in range(cx - r, cx + r + 1):
            for j in range(cy - r, cy + r + 1):
                if max(abs(i - cx), abs(j - cy)) != r:
                    continue
                for n in grid.get((i, j), ()):
                    d = math.dist(n, p)
                    if d < bd:
                        best, bd = n, d
        if best is not None and bd < r * 200:
            break
    return best


def _grid(g):
    grid = {}
    for n in g:
        grid.setdefault((int(n[0] // 200), int(n[1] // 200)), []).append(n)
    return grid


def _dijkstra(g, s, t):
    dist, prev, pq = {s: 0.0}, {}, [(0.0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == t:
            break
        if d > dist.get(u, float("inf")):
            continue
        for v, w in g[u].items():
            nd = d + w
            if nd < dist.get(v, float("inf")):
                dist[v], prev[v] = nd, u
                heapq.heappush(pq, (nd, v))
    path, u = [t], t
    while u != s:
        u = prev[u]
        path.append(u)
    return path[::-1], dist[t]


def route(g, pts, grid=None):
    """Shortest walk through waypoints (map units). Returns (path, metres)."""
    grid = grid or _grid(g)
    nodes = [_nearest(g, p, grid) for p in pts]
    path, total = [nodes[0]], 0.0
    for a, b in zip(nodes, nodes[1:]):
        seg, d = _dijkstra(g, a, b)
        path += seg[1:]
        total += d
    return path, total * UNIT


def _segments(raw):
    import shapely, pyarrow.parquet as pq
    t = pq.read_table(os.path.join(raw, "segment.parquet"),
                      columns=["geometry", "subtype", "class"]).to_pylist()
    for r in t:
        if r["subtype"] == "road" and r["class"] in WALKABLE:
            g = shapely.from_wkb(r["geometry"])
            yield [project(x, y) for x, y in g.coords]


def _simplify(path, tol=2):
    import shapely
    ls = shapely.LineString(path).simplify(tol)
    return [(int(x), int(y)) for x, y in ls.coords]


def build(raw):
    g = walk_graph(_segments(raw))
    grid = _grid(g)
    poi = {}
    out_poi = []
    for pid, ad, cat, lat, lon, onemli, donem, metin, alt in places.POI:
        x, y = project(lon, lat)
        poi[pid] = (x, y)
        out_poi.append({"id": pid, "ad": ad, "cat": cat, "x": x, "y": y, "o": onemli,
                        "donem": donem, "metin": metin, "alt": alt})
    routes = []
    for rid, ad, ozet, stops in places.ROUTES:
        path, metres = route(g, [poi[s] for s in stops], grid)
        routes.append({"id": rid, "ad": ad, "ozet": ozet, "stops": stops,
                       "p": delta(_simplify(path)), "m": round(metres),
                       "dk": round(metres / 1000 / 4.0 * 60 / 5) * 5})
    xy = lambda lat, lon: dict(zip("xy", project(lon, lat)))
    return {
        "cats": places.CATS,
        "poi": out_poi,
        "tram": [{"hat": h, "ad": a, **xy(la, lo)} for h, a, la, lo in places.TRAM],
        "rail": [{"hat": h, "ad": a, **xy(la, lo)} for h, a, la, lo in places.RAIL],
        "pier": [{"ad": a, "not": n, **xy(la, lo)} for a, la, lo, n in places.PIERS],
        "areas": [{"ad": a, "s": s, **xy(la, lo)} for a, la, lo, s in places.AREAS],
        "routes": routes,
    }


if __name__ == "__main__":
    data = build(sys.argv[1])
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    for r in data["routes"]:
        print(r["id"], r["m"], "m", r["dk"], "dk")
    print(os.path.getsize(sys.argv[2]) // 1024, "KB")
