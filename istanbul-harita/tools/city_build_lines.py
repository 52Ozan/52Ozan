"""Build sehir/data/lines.json: rail lines (metro, tram, funicular, Marmaray, B1) with
underground parts marked and stations ordered along each line.

Usage: python3 city_build_lines.py WIDE_DIR PLACES_JSON OUT_JSON
WIDE_DIR comes from fetch_rail_wide.py; lines run end to end, beyond the map area.
Also replaces the stations in PLACES_JSON (kind-aware line matching; the M1 trunk is M1A · M1B).
"""
import json, os, re, sys
from collections import Counter, defaultdict

import build_map as bm
import city_build as cb
import cities
from city_build_places import line_ref, fold

COLORS = {  # close to the official colours, not guaranteed identical
    "M1A": "#e2231a", "M1B": "#f0646e", "M2": "#009b48", "M3": "#00a3e0", "M4": "#e5007e",
    "M5": "#7b2d8b", "M6": "#c49a6c", "M7": "#f4a6c4", "M8": "#0b5fa5", "M9": "#f2c200",
    "M11": "#8c8f92", "T1": "#0072bc", "T2": "#a0522d", "T3": "#8b5e3c", "T4": "#f7941d",
    "T5": "#8e5ba8", "F1": "#5f7f6e", "F2": "#5f7f6e", "F4": "#5f7f6e",
    "Marmaray": "#3d4f7a", "B1": "#6b7280",
}
NAMES = {"Marmaray": "Halkalı – Gebze", "B1": "Sirkeci – Kazlıçeşme", "F1": "Kabataş – Taksim",
         "F2": "Karaköy – Beyoğlu (Tünel)", "T2": "Taksim – Tünel nostaljik tramvayı",
         "T3": "Kadıköy – Moda nostaljik tramvayı", "M6": "Levent – Boğaziçi Üniversitesi/Hisarüstü",
         "M8": "Bostancı – Dudullu", "M11": "Gayrettepe – İstanbul Havalimanı – Halkalı"}
KIND = lambda r: "banliyö" if r in ("Marmaray", "B1") else "metro" if r[0] == "M" else "tramvay" if r[0] == "T" else "füniküler"
KINDS = ["metro", "tramvay", "füniküler", "banliyö"]


# London (MAP_CITY=london): ref, name, kind, colour (close to TfL's), and which segment names belong to it
LONDON = [
    ("Bakerloo", "Bakerloo", "metro", "#b36305", ("Bakerloo",)), ("Central", "Central", "metro", "#e32017", ("Central Line",)),
    ("Circle", "Circle", "metro", "#ffd300", ("Circle",)), ("District", "District", "metro", "#00782a", ("District Line",)),
    ("H&C", "Hammersmith & City", "metro", "#f3a9bb", ("Hammersmith & City", "Circle and Hammersmith")),
    ("Jubilee", "Jubilee", "metro", "#a0a5a9", ("Jubilee",)), ("Metropolitan", "Metropolitan", "metro", "#9b0056", ("Metropolitan Line",)),
    ("Northern", "Northern", "metro", "#262626", ("Northern Line",)), ("Piccadilly", "Piccadilly", "metro", "#003688", ("Piccadilly Line",)),
    ("Victoria", "Victoria", "metro", "#0098d4", ("Victoria Line",)), ("W&C", "Waterloo & City", "metro", "#6fc2b5", ("Waterloo & City",)),
    ("Elizabeth", "Elizabeth line", "banliyö", "#6950a1", ("Elizabeth Line",)), ("DLR", "Docklands Light Railway", "banliyö", "#00a4a7", ("Docklands Light Railway",)),
    ("Mildmay", "Overground: Mildmay", "banliyö", "#437ec1", ("North London line", "North London Line")),
    ("Windrush", "Overground: Windrush", "banliyö", "#ee3124", ("East London line", "East London Line")),
    ("Suffragette", "Overground: Suffragette", "banliyö", "#59c274", ("Gospel Oak to Barking",)),
    ("Lioness", "Overground: Lioness", "banliyö", "#f0a91d", ("Camden to Watford Junction",)),
    ("Tram", "London Trams", "tramvay", "#84b817", ("London Trams",)),
]
# Paris (MAP_CITY=paris): Métro by number, RER by letter (B, C, D and E partly by the name of the
# railway line they run on), trams; colours close to Île-de-France Mobilités', not guaranteed identical
PARIS = [
    ("1", "Métro 1", "metro", "#ffcd00", ("Métro 1",)), ("2", "Métro 2", "metro", "#003ca6", ("Métro 2",)),
    ("3", "Métro 3", "metro", "#837902", ("Métro 3",)), ("3bis", "Métro 3bis", "metro", "#6ec4e8", ("Métro 3bis",)),
    ("4", "Métro 4", "metro", "#cf009e", ("Métro 4",)), ("5", "Métro 5", "metro", "#ff7e2e", ("Métro 5",)),
    ("6", "Métro 6", "metro", "#6eca97", ("Métro 6",)), ("7", "Métro 7", "metro", "#fa9aba", ("Métro 7",)),
    ("7bis", "Métro 7bis", "metro", "#6eca97", ("Métro 7bis",)), ("8", "Métro 8", "metro", "#e19bdf", ("Métro 8",)),
    ("9", "Métro 9", "metro", "#b6bd00", ("Métro 9",)), ("10", "Métro 10", "metro", "#c9910d", ("Métro 10",)),
    ("11", "Métro 11", "metro", "#704b1c", ("Métro 11", "Prolongement de la ligne 11")), ("12", "Métro 12", "metro", "#007852", ("Métro 12",)),
    ("13", "Métro 13", "metro", "#6ec4e8", ("Métro 13",)), ("14", "Métro 14", "metro", "#62259d", ("Métro 14", "Prolongement de la ligne 14")),
    ("A", "RER A", "banliyö", "#e3051c", ("RER A",)), ("B", "RER B", "banliyö", "#5291ce", ("RER B", "Ligne de Sceaux")),
    ("C", "RER C", "banliyö", "#ffce00", ("RER C", "Ligne des Invalides à Versailles-Rive-Gauche", "Ligne de Quai-d'Orsay à Paris-Austerlitz",
                                          "Ligne d'Ermont - Eaubonne à Champ-de-Mars")),
    ("D", "RER D", "banliyö", "#00814f", ("RER D", "Ligne de Paris-Nord à Paris-Gare-de-Lyon")),
    ("E", "RER E", "banliyö", "#c04191", ("RER E", "Ligne de Paris-Est à Pont-Cardinet (EOLE)")),
    ("T1", "Tramvay T1", "tramvay", "#0064b0", ("Tram T1",)), ("T2", "Tramvay T2", "tramvay", "#c04191", ("Tram T2",)),
    ("T3a", "Tramvay T3a", "tramvay", "#ff7e2e", ("Tram T3a",)), ("T3b", "Tramvay T3b", "tramvay", "#00814f", ("Tram T3b",)),
    ("T6", "Tramvay T6", "tramvay", "#e3051c", ("Tram T6",)), ("T9", "Tramvay T9", "tramvay", "#5291ce", ("Tram T9",)),
    ("Funi", "Montmartre füniküleri", "füniküler", "#8b6d5c", ("Funiculaire",)),
]
# Barcelona (MAP_CITY=barcelona): TMB metro by line, FGC and Rodalies by the railway they run on,
# the two tram networks, the funiculars; colours close to the operators', not guaranteed identical
BARCELONA = [
    ("L1", "Metro L1", "metro", "#e2001a", ("L1", "Metro L1")), ("L2", "Metro L2", "metro", "#9a3b97", ("L2", "Metro L2")),
    ("L3", "Metro L3", "metro", "#2ea84f", ("L3", "Metro L3")), ("L4", "Metro L4", "metro", "#ffc20e", ("L4", "Metro L4")),
    ("L5", "Metro L5", "metro", "#0072bc", ("L5", "Metro L5")), ("L9", "Metro L9", "metro", "#f39200", ("L9", "L9/L10")),
    ("L10", "Metro L10", "metro", "#00a6d6", ("L10", "L9/L10")), ("L11", "Metro L11", "metro", "#89b94c", ("L11",)),
    ("FGC-BV", "FGC Barcelona–Vallès (L6, L7, S1, S2)", "banliyö", "#f26522", ("Línia Barcelona-Vallès", "Línia de Balmes")),
    ("FGC-LA", "FGC Llobregat–Anoia (L8, S3–S9)", "banliyö", "#a6409b", ("Línia Llobregat-Anoia", "FFCC Barcelona a Manresa i Igualada",
                                                                          "Línia Barcelona-el Port")),
    ("R", "Rodalies (R1–R4, R11, R2 Sud…)", "banliyö", "#e3051b", ("Túnel de Meridiana", "Túnel d'Aragó", "Túnel de Plaça Catalunya",
                                                                  "FFCC via Pl. Catalunya", "FFCC Barcelona - Túnel d'Aragó", "Línia el Prat-Aeroport",
                                                                  "FFCC Barcelona-Vilafranca", "FFCC Barcelona - Tarragona", "Línia Barcelona-Girona-Portbou",
                                                                  "FFCC Barcelona-Maçanet", "Línia Barcelona-Manresa-Lleida", "Túnel de l'Eixample")),
    ("TBX", "Trambaix (T1, T2, T3)", "tramvay", "#00a38e", ("T1", "T2", "T3", "Trambaix")),
    ("TBS", "Trambesòs (T4, T5, T6)", "tramvay", "#00866b", ("T4", "T5", "T6", "Trambesòs")),
    ("FMJ", "Montjuïc füniküleri", "füniküler", "#8b6d5c", ("Funicular de Montjuïc",)),
    ("FTB", "Tibidabo füniküleri", "füniküler", "#8b6d5c", ("Funicular del Tibidabo",)),
    ("FVV", "Vallvidrera füniküleri", "füniküler", "#8b6d5c", ("Funicular de Vallvidrera",)),
]
# Barcelona's L2, L4 and L11 tunnels carry no names in the data: their pieces take the line whose own
# stations they pass (stations shared by two of these lines count for neither)
BCN_STATIONS = {
    "L2": ["Paral·lel", "Sant Antoni", "Universitat", "Passeig de Gràcia", "Tetuan", "Monumental", "Sagrada Família", "Encants",
           "Clot", "Bac de Roda", "Sant Martí", "La Pau", "Verneda", "Artigues | Sant Adrià", "Sant Roc", "Gorg", "Pep Ventura",
           "Badalona Pompeu Fabra"],
    "L4": ["Trinitat Nova", "Via Júlia", "Llucmajor", "Maragall", "Guinardó | Hospital de Sant Pau", "Alfons X", "Joanic", "Verdaguer",
           "Girona", "Passeig de Gràcia", "Urquinaona", "Jaume I", "Barceloneta", "Ciutadella | Vila Olímpica", "Bogatell", "Llacuna",
           "Poblenou", "Selva de Mar", "El Maresme | Fòrum", "Besòs Mar", "Besòs", "La Pau"],
    "L11": ["Trinitat Nova", "Casa de l'Aigua", "Torre Baró | Vallbona", "Ciutat Meridiana", "Can Cuiàs"],
}
# New York (MAP_CITY=newyork): the subway by its trunk lines (the data names tracks, not services), with
# the services each carries in Manhattan and the MTA's trunk colours; PATH and the commuter railways
NEWYORK = [
    ("123", "Metro 1 2 3 (Broadway–7th Avenue)", "metro", "#ee352e", ("IRT Broadway–Seventh Avenue Line", "IRT Lenox Avenue Line")),
    ("456", "Metro 4 5 6 (Lexington Avenue)", "metro", "#00933c", ("IRT Lexington Avenue Line", "IRT Jerome Avenue Line", "IRT Pelham Line",
                                                                  "IRT Eastern Parkway Line", "IRT White Plains Road Line")),
    ("7", "Metro 7 (Flushing)", "metro", "#b933ad", ("IRT Flushing Line",)),
    ("S", "Metro S (42. Cadde mekiği)", "metro", "#808183", ("IRT 42nd Street Line",)),
    ("ACE", "Metro A C E (8th Avenue)", "metro", "#0039a6", ("IND Eighth Avenue Line", "IND Fulton Street Line")),
    ("BDFM", "Metro B D F M (6th Avenue)", "metro", "#ff6319", ("IND Sixth Avenue Line", "IND 63rd Street Line", "IND Concourse Line",
                                                              "IND Culver Line")),
    ("NQRW", "Metro N Q R W (Broadway)", "metro", "#fccc0a", ("BMT Broadway Line", "BMT Astoria Line", "BMT Brighton Line",
                                                            "BMT Fourth Avenue Line", "BMT 63rd Street Line", "IND Second Avenue Line")),
    ("JZ", "Metro J Z (Nassau Street)", "metro", "#996633", ("BMT Nassau Street Line", "BMT Jamaica Line")),
    ("L", "Metro L (14th Street–Canarsie)", "metro", "#a7a9ac", ("BMT Canarsie Line",)),
    ("PATH", "PATH (New Jersey)", "banliyö", "#0f5a9c", ("PATH", "Newark - World Trade Center")),
    ("MNR", "Metro-North (Grand Central)", "banliyö", "#1d4f91", ("Hudson Line", "Harlem Line", "Grand Central Terminal")),
    ("PENN", "Penn Station ve LIRR (Amtrak, NJ Transit, Long Island)", "banliyö", "#6a5b9a",
     ("New York Terminal District", "Northeast Corridor", "LIRR Main Line", "Grand Central Branch", "Empire Connection")),
]
LON = cities.NAME == "london"
PAR = cities.NAME == "paris"
BCN = cities.NAME == "barcelona"
NYC = cities.NAME == "newyork"
SPEC = LONDON if LON else PARIS if PAR else BARCELONA if BCN else NEWYORK if NYC else None
ONTRACK = PAR or BCN or NYC   # stations from stop points on the track, name variants merged
if SPEC:
    COLORS = {r: c for r, _, _, c, _ in SPEC}
    NAMES = {r: n for r, n, _, _, _ in SPEC}
    KIND = lambda r: next(k for x, _, k, _, _ in SPEC if x == r)
    KINDS = ["metro", "banliyö", "tramvay", "füniküler"]


def refs_of(name):
    """Line refs a segment name belongs to: London by name prefix (shared track can be two lines), else line_ref."""
    if not SPEC:
        r = line_ref(name)
        return ["M1A", "M1B"] if r == "M1" else [r] if r else []
    if not name:
        return []
    if PAR or BCN or NYC:   # "Métro 1" is not "Métro 10", "L1" is not "L10"
        return [r for r, _, _, _, keys in SPEC if any(re.match(re.escape(k) + r"(?![0-9A-Za-z])", name) for k in keys)]
    return [r for r, _, _, _, keys in LONDON if any(name.startswith(k) for k in keys)
            and not (r == "Circle" and name.startswith("Circle and Hammersmith") and False)]


def station_name(n):
    """London station names without 'Underground Station' and the like; Paris names without
    '(Métro 6)', '(RER)' and the 'Paris-' of the big stations, so the variants of one station meet."""
    if NYC:   # "Times Square–42nd Street" and "Times Square - 42nd Street" are one name
        n = re.sub(r"\s*\((?:[^)]*(?:Line|Lines|line))\)\s*$", "", n.replace("\u2013", "-").replace("\u2014", "-"))
        return re.sub(r"\s*-\s*", "-", n).strip()
    if BCN:
        n = re.sub(r"^Barcelona\s*-\s*", "", n.replace("\u2013", "-"))
        return re.sub(r"\s+-\s+", " - ", n).strip()
    if PAR:
        n = re.sub(r"\s*\([^)]*\)\s*$", "", n.replace("\u2014", "-").replace("\u2013", "-"))
        n = re.sub(r"^Paris[- ](?=Gare|Saint-Lazare|Austerlitz|Nord|Est|Montparnasse|Bercy|Lyon)", "", n)
        n = re.sub(r"\s+RER$", "", n)
        return re.sub(r"\s+-\s+", " - ", n).strip()
    if not LON:
        return n
    n = re.sub(r"\s*\((?:[^)]*(?:line|Line|DLR|Elizabeth|Overground)[^)]*)\)", "", n)
    n = re.sub(r"\s+(London Underground and DLR Station|Underground Station|Train Station|DLR Station|Rail Station|Tram Stop|Station|Underground)$", "", n)
    return re.sub(r"^London\s+(?=(Victoria|Euston|Paddington|Waterloo|King's Cross|Liverpool Street|Fenchurch|Cannon|Marylebone|St Pancras|Charing))", "", n).strip()


BOUND = re.compile(r"(?i)(north|south|east|west|sorth)bound|platform|^\d|/|\(|coach station|depot|sidings")


def allowed(kind, ref):
    """Which lines a station of this kind can serve."""
    if LON:
        return (kind == "tram") == (ref == "Tram")
    if PAR or BCN or NYC:
        return (kind == "tram") == (KIND(ref) == "tramvay")
    if kind == "tram":
        return ref.startswith("T")
    if kind == "subway":
        return ref.startswith("M") and ref != "Marmaray"
    return ref in ("Marmaray", "B1") or ref.startswith("F")


def split_tunnels(g, row):
    """[(part, underground)] following the segment's is_tunnel ranges."""
    from shapely.ops import substring
    rng = [f.get("between") for f in row.get("rail_flags") or [] if "is_tunnel" in (f.get("values") or [])]
    if not rng:
        return [(g, False)]
    if any(r is None for r in rng):
        return [(g, True)]
    out, pos = [], 0.0
    for a, b in sorted(rng):
        if a > pos:
            out.append((pos, a, False))
        out.append((max(a, pos), b, True))
        pos = max(pos, b)
    if pos < 1:
        out.append((pos, 1.0, False))
    return [(substring(g, a, b, normalized=True), u) for a, b, u in out if b - a > 1e-6]


def clean_name(ref, name):
    if ref in NAMES:
        return NAMES[ref]
    n = name[len(ref):].strip() if name.startswith(ref) else name
    n = re.sub(r"\s*(Metro Hattı|Tramvay Hattı|Tramvayı|Füniküler Hattı|Hattı)\s*$", "", n)
    return re.sub(r"\s+-\s+", " – ", n).strip()


def order_stops(lines, pts, grid=20, bridge=600, link=100):
    """lines: shapely LineStrings of one line; pts: id -> (x, y).
    Builds a graph of the track (nodes snapped to `grid` units, components joined across gaps up
    to `bridge` units), finds the station farthest along the track and orders by track distance
    from it. Double tracks, curves and short gaps don't disturb the order."""
    import heapq, math
    snap = lambda c: (round(c[0] / grid), round(c[1] / grid))
    g = defaultdict(dict)
    for ln in lines:
        cs = [snap(c) for c in ln.coords]
        for a, b in zip(cs, cs[1:]):
            if a != b:
                d = math.dist(a, b) * grid
                g[a][b] = g[b][a] = min(d, g[a].get(b, d))
    nodes = list(g)
    if not nodes or not pts:
        return list(pts)
    # tie parallel tracks / tunnels together: link nodes closer than `link` units
    cell = max(1, link // grid)
    buckets = defaultdict(list)
    for n in nodes:
        buckets[(n[0] // cell, n[1] // cell)].append(n)
    for n in nodes:
        bx, by = n[0] // cell, n[1] // cell
        for i in (bx - 1, bx, bx + 1):
            for j in (by - 1, by, by + 1):
                for m in buckets.get((i, j), ()):
                    if m != n and m not in g[n]:
                        d = math.dist(n, m) * grid
                        if d <= link:
                            g[n][m] = g[m][n] = d
    # join components across small gaps
    comp, cid = {}, 0
    for n in nodes:
        if n in comp:
            continue
        stack = [n]; comp[n] = cid
        while stack:
            u = stack.pop()
            for v in g[u]:
                if v not in comp:
                    comp[v] = cid; stack.append(v)
        cid += 1
    while cid > 1:
        best = None
        for u in nodes:
            for v in nodes:
                if comp[u] != comp[v]:
                    d = math.dist(u, v) * grid
                    if d <= bridge and (best is None or d < best[0]):
                        best = (d, u, v)
        if not best:
            break
        d, u, v = best
        g[u][v] = g[v][u] = d
        old, new = comp[v], comp[u]
        for n in nodes:
            if comp[n] == old:
                comp[n] = new
        cid -= 1
    at = {k: min(nodes, key=lambda n: math.dist(n, (x / grid, y / grid))) for k, (x, y) in pts.items()}

    def dists(src):
        dist, prev, pq = {src: 0.0}, {}, [(0.0, src)]
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            for v, w in g[u].items():
                if d + w < dist.get(v, 1e18):
                    dist[v] = d + w; prev[v] = u; heapq.heappush(pq, (d + w, v))
        return dist, prev

    d0, _ = dists(at[next(iter(pts))])
    a_end = max(pts, key=lambda k: d0.get(at[k], -1))
    d1, prev = dists(at[a_end])
    b_end = max(pts, key=lambda k: d1.get(at[k], -1))
    main, u = set(), at[b_end]
    while u in prev or u == at[a_end]:
        main.add(u)
        if u == at[a_end]:
            break
        u = prev[u]
    near_main = lambda n: n in main or any(m in main for m in g[n])

    def key(k):
        n = at[k]
        if n not in d1:
            return (1e18, 0, k)
        j = n
        while not near_main(j) and j in prev:
            j = prev[j]
        if j == n:
            return (d1[n], 0, k)
        return (d1[j], d1[n] - d1[j], k)   # branch stop: right after its junction
    return sorted(pts, key=key)


def build(wide, places_path):
    """wide: dir with rail_segment.parquet and rail_infra.parquet (whole region)."""
    import math, shapely, pyarrow.parquet as pq
    from shapely.strtree import STRtree
    bm.set_origin(*cb.ORIGIN)
    deg = 1.0 / bm.KY
    rows = [r for r in pq.read_table(os.path.join(wide, "rail_segment.parquet")).to_pylist()
            if r["subtype"] == "rail" and r["class"] != "unknown"]
    for r in rows:
        r["g"] = shapely.from_wkb(r["geometry"])
        r["ref"] = tuple(refs_of((r["names"] or {}).get("primary"))) or None
        if PAR and not r["ref"] and r["class"] == "funicular":
            r["ref"] = ("Funi",)
    if NYC:   # the station throats of Grand Central and Penn Station: dozens of short yard tracks that draw as a
        # dark blot; the long running tracks through the tunnels stay
        yard = ("Grand Central Terminal", "New York Terminal District")
        rows = [r for r in rows if (r["names"] or {}).get("primary") not in yard or r["g"].length * bm.KY >= 250]
        # and the commuter railways' bundles of parallel tracks thinned to a line or two: a track is left out
        # when most of it runs within about 15 m of a longer track of its line already kept
        kept, keep = defaultdict(list), []
        for r in sorted(rows, key=lambda r: -r["g"].length):
            ref = r["ref"][0] if r["ref"] and len(r["ref"]) == 1 and KIND(r["ref"][0]) == "banliyö" else None
            if ref in ("MNR", "PENN"):
                near = [k for k in kept[ref] if k.distance(r["g"]) < 0.00015]
                if near and r["g"].intersection(shapely.union_all(near).buffer(0.00015)).length > 0.6 * r["g"].length:
                    continue
                kept[ref].append(r["g"])
            keep.append(r)
        rows = keep
    if BCN:   # unnamed metro tunnels: vote by the stations they pass
        own = {}
        for ref, names in BCN_STATIONS.items():
            for n in names:
                own.setdefault(fold(n), set()).add(ref)
        st = [(own[fold(r["names"]["primary"])], shapely.from_wkb(r["geometry"]).centroid)
              for r in pq.read_table(os.path.join(wide, "rail_infra.parquet")).to_pylist()
              if r["class"] == "subway_station" and r["names"] and fold(r["names"]["primary"]) in own]
        for r in rows:
            if r["ref"] or r["class"] != "subway":
                continue
            votes = Counter(next(iter(refs)) for refs, p in st if len(refs) == 1 and r["g"].distance(p) < 60 * deg)
            if votes:
                (best, n), *rest = votes.most_common(2) + [(None, 0)]
                if n > rest[0][1]:
                    r["ref"] = (best,)
    key = lambda c: (round(c[0], 5), round(c[1], 5))
    tube = lambda r: not SPEC or (r["class"] == "subway" and all(KIND(x) == "metro" for x in r["ref"] or ())) or (
        ONTRACK and r["class"] == "tram" and all(KIND(x) == "tramvay" for x in r["ref"] or ()))
    for _ in range(8):   # unnamed pieces take the line of the named piece they touch (London: Tube tracks only)
        ends = defaultdict(set)
        for r in rows:
            if r["ref"] and tube(r):
                cs = r["g"].coords
                ends[key(cs[0])].add(r["ref"]); ends[key(cs[-1])].add(r["ref"])
        changed = 0
        for r in rows:
            if not r["ref"] and tube(r):
                cs = r["g"].coords
                refs = ends.get(key(cs[0]), set()) | ends.get(key(cs[-1]), set())
                if len(refs) == 1:
                    r["ref"] = next(iter(refs)); changed += 1
        if not changed:
            break
    names, geoms, parts, raw_geoms = defaultdict(Counter), defaultdict(list), defaultdict(list), defaultdict(list)
    for r in rows:
        for ref in (r["ref"] or ()):
            if ref not in COLORS:
                continue
            n = (r["names"] or {}).get("primary")
            if n and r["ref"] == (ref,):
                names[ref][n] += 1
            raw_geoms[ref].append(r["g"])
            for part, u in split_tunnels(r["g"], r):
                for ln in bm._lines(part):
                    pts = bm._proj_coords(ln.simplify(1.5 * deg).coords)
                    if len(pts) >= 2:
                        parts[ref].append({"u": int(u), "p": bm.delta(pts)})
                        geoms[ref].append(shapely.LineString(pts))
    # stations, by kind, grouped by name
    refs = sorted(raw_geoms)
    trees = {ref: STRtree(raw_geoms[ref]) for ref in refs}
    is_tram = (lambda ref: ref == "Tram") if LON else (lambda ref: KIND(ref) == "tramvay") if ONTRACK else (lambda ref: ref.startswith("T"))
    tram_geoms = [g for ref in refs if is_tram(ref) for g in raw_geoms[ref]]
    tram_tree = STRtree(tram_geoms)
    all_geoms = [g for ref in refs for g in raw_geoms[ref]]
    all_tree = STRtree(all_geoms)
    known = None
    if SPEC:   # names of real stations: a stop point on the track counts only under one of these names
        known = {fold(station_name(n)) for r in pq.read_table(os.path.join(wide, "rail_infra.parquet")).to_pylist()
                 if r["class"] in ("subway_station", "railway_station") and (n := (r.get("names") or {}).get("primary"))}
        pp = os.path.join(wide, "place.parquet")
        if os.path.exists(pp):
            known |= {fold(station_name(r["names"]["primary"])) for r in pq.read_table(pp, columns=["names", "basic_category"]).to_pylist()
                      if r["basic_category"] == "train_station" and r["names"] and r["names"].get("primary")}
    cand = []
    for r in pq.read_table(os.path.join(wide, "rail_infra.parquet")).to_pylist():
        n = (r.get("names") or {}).get("primary")
        if not n:
            continue
        g = shapely.from_wkb(r["geometry"]).centroid
        if r["class"] == "subway_station":
            cand.append(("subway", n, g))
        elif r["class"] == "railway_station":
            cand.append(("railway", n, g))
        elif ONTRACK and r["class"] == "stop_position":
            # Paris: only stop points on a track say which line stops where (bus stops sit beside the tram
            # tracks on the boulevards, and the RER A tunnel runs under Métro 1)
            if any(tram_geoms[i].distance(g) < 3 * deg for i in tram_tree.query(g.buffer(6 * deg))):
                cand.append(("tram", n, g, True))
            elif fold(station_name(n)) in known and any(all_geoms[i].distance(g) < 3 * deg for i in all_tree.query(g.buffer(6 * deg))):
                cand.append(("railway", n, g, True))
        elif ONTRACK:
            continue
        elif r["class"] in ("platform", "stop_position"):
            if any(tram_geoms[i].distance(g) < 30 * deg for i in tram_tree.query(g.buffer(40 * deg))):
                cand.append(("tram", n, g))
            elif LON and not BOUND.search(n) and fold(station_name(n)) in known and any(
                    all_geoms[i].distance(g) < (3 if r["class"] == "stop_position" else 8) * deg
                    for i in all_tree.query(g.buffer(10 * deg))):
                cand.append(("railway", n, g, True))   # London: many stations exist only as stop points on the track
    groups = []
    for c in cand:
        kind, n, g = c[:3]
        precise = len(c) > 3   # a stop point on the track: it says which line stops here
        n = station_name(n)
        x, y = bm.project(g.x, g.y)
        fn = fold(n)
        for gr in groups:
            same = ((gr["kind"] == "tram") == (kind == "tram")) if SPEC else gr["kind"] == kind
            # Paris: "Châtelet" and "Châtelet - Les Halles", "Austerlitz" and "Gare d'Austerlitz" are one station
            near_name = gr["f"] == fn or (ONTRACK and min(len(fn), len(gr["f"])) >= 5 and (fn in gr["f"] or gr["f"] in fn)
                                          and math.dist((gr["x"], gr["y"]), (x, y)) < 800)
            if same and near_name and math.dist((gr["x"], gr["y"]), (x, y)) < 1200:
                gr["pts"].append(g); gr["exact"] += [g] if precise else []; gr["names"].append((not precise, n)); break
        else:
            groups.append({"kind": kind, "f": fn, "ad": n, "x": x, "y": y, "pts": [g], "exact": [g] if precise else [],
                           "names": [(not precise, n)]})
    if ONTRACK:   # the name to show: a station's own name before a stop point's, the longer, the one with accents
        for gr in groups:
            gr["ad"] = max(gr["names"], key=lambda t: (t[0], len(t[1]), sum(ord(ch) > 127 for ch in t[1])))[1]
    stations = []
    for gr in groups:
        hats = set()
        exact = bool(SPEC) and bool(gr["exact"])
        for g in (gr["exact"] if exact else gr["pts"]):
            if ONTRACK and exact:
                dist = {ref: min((raw_geoms[ref][i].distance(g) for i in trees[ref].query(g.buffer(9 * deg))), default=1e9) / deg
                        for ref in refs if allowed(gr["kind"], ref)}
                m = min(dist.values(), default=1e9)
                hats |= {ref for ref, d in dist.items() if d < 8 and d <= m + .5}
                continue
            for ref in refs:
                near = 8 if exact else 60 if SPEC else 120
                if allowed(gr["kind"], ref) and any(raw_geoms[ref][i].distance(g) < near * deg
                                                    for i in trees[ref].query(g.buffer((near + 10) * deg))):
                    hats.add(ref)
        if not hats:
            continue
        xs = [bm.project(g.x, g.y) for g in gr["pts"]]
        stations.append({"kind": "tram" if gr["kind"] == "tram" else "rail", "ad": gr["ad"],
                         "hat": " · ".join(sorted(hats, key=lambda h: (KINDS.index(KIND(h)), len(h), h))),
                         "x": round(sum(p[0] for p in xs) / len(xs)), "y": round(sum(p[1] for p in xs) / len(xs))})
    with open(places_path, encoding="utf-8") as f:
        places = json.load(f)
    places["stations"] = stations
    lines = []
    for ref in sorted(parts, key=lambda r: (KINDS.index(KIND(r)), len(r), r)):
        idx = {i: (s["x"], s["y"]) for i, s in enumerate(stations) if ref in s["hat"].split(" · ")}
        stops = order_stops(geoms[ref], idx) if idx else []
        nm0 = names[ref].most_common(1)[0][0] if names[ref] else ref
        ad = clean_name(ref, nm0)
        first = fold(ad.split("–")[0])
        if len(stops) > 1 and first and fold(stations[stops[-1]]["ad"]).startswith(first[:6]) \
                and not fold(stations[stops[0]]["ad"]).startswith(first[:6]):
            stops.reverse()
        xs = [c for g in geoms[ref] for c in g.coords]
        lines.append({"ref": ref, "ad": ad, "tur": KIND(ref), "renk": COLORS[ref],
                      "bb": [min(x for x, _ in xs), min(y for _, y in xs), max(x for x, _ in xs), max(y for _, y in xs)],
                      "stops": stops, "parts": parts[ref]})
    return {"lines": lines}, places


if __name__ == "__main__":
    data, places = build(sys.argv[1], sys.argv[2])
    with open(sys.argv[3], "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(places, f, ensure_ascii=False, separators=(",", ":"))
    for l in data["lines"]:
        print(f'{l["ref"]:9s} {l["tur"]:9s} {l["ad"][:45]:45s} {len(l["stops"]):3d} durak {len(l["parts"]):4d} parça')
    print(os.path.getsize(sys.argv[3]) // 1024, "KB")
