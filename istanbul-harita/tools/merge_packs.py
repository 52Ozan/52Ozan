"""Merge neighbouring pack files so a city's site has fewer files.

An artifact holds at most 512 files, and both cities share one artifact. Detail tiles (data/t)
and businesses (data/p) come in packs: JSON objects {tile_key: tile_data}. overview.json
("tiles") and biz.json map each tile key to its pack. This joins packs that lie in the same
quadtree cell, growing the cell step by step, while a merged file stays under LIMIT bytes, so
a merged pack still holds nearby tiles.

Usage: python3 merge_packs.py DATA_DIR [T_LIMIT] [P_LIMIT]
"""
import json, os, sys
from collections import defaultdict


def plan(mapping, sizes, limit, steps=7):
    """mapping: tile key 'i_j' -> pack name; sizes: pack name -> bytes.
    Returns a list of groups (lists of pack names), each under limit unless it is a single pack."""
    tiles = defaultdict(list)
    for k, n in mapping.items():
        i, j = map(int, k.split("_"))
        tiles[n].append((i, j))
    groups = [{"m": [n], "b": sizes[n], "i": min(t[0] for t in ts), "j": min(t[1] for t in ts)}
              for n, ts in sorted(tiles.items())]
    for k in range(1, steps + 1):
        cell = defaultdict(list)
        for g in groups:
            cell[(g["i"] >> k, g["j"] >> k)].append(g)
        out = []
        for key in sorted(cell):
            bins = []
            for g in sorted(cell[key], key=lambda g: (-g["b"], g["m"])):
                for b in bins:
                    if b["b"] + g["b"] <= limit:
                        b["b"] += g["b"]; b["m"] += g["m"]
                        b["i"] = min(b["i"], g["i"]); b["j"] = min(b["j"], g["j"])
                        break
                else:
                    bins.append({"m": list(g["m"]), "b": g["b"], "i": g["i"], "j": g["j"]})
            out += bins
        groups = out
    return [sorted(g["m"]) for g in groups]


def merge(folder, mapping, limit):
    """Rewrite the packs in folder; returns the new mapping (tile key -> pack name)."""
    names = sorted(set(mapping.values()))
    sizes = {n: os.path.getsize(os.path.join(folder, n + ".json")) for n in names}   
    groups = plan(mapping, sizes, limit)
    rename, data = {}, {}
    for g in groups:
        if len(g) == 1:
            rename[g[0]] = g[0]
            continue
        new = "m" + g[0]
        while new in sizes:
            new = "m" + new
        merged = {}
        for n in g:
            with open(os.path.join(folder, n + ".json"), encoding="utf-8") as f:
                merged.update(json.load(f))
            rename[n] = new
        data[new] = merged
    for new, merged in data.items():
        with open(os.path.join(folder, new + ".json"), "w", encoding="utf-8") as f:
            json.dump(merged, f, ensure_ascii=False, separators=(",", ":"))
    for n in names:
        if rename[n] != n:
            os.remove(os.path.join(folder, n + ".json"))
    return {k: rename[n] for k, n in mapping.items()}


B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"


def pack_nums(a):
    """Integers -> short text: zigzag, then 5 bits a character with a 'more' bit (like Google's
    polyline code, but only letters, digits, - and _, so JSON never escapes them). Building and
    road deltas are mostly small, so this takes about half the room of a JSON number list."""
    out = []
    for v in a:
        z = (v << 1) ^ (v >> 63)
        while z >= 32:
            out.append(B64[32 | (z & 31)])
            z >>= 5
        out.append(B64[z])
    return "".join(out)


def unpack_nums(s):
    out, v, sh = [], 0, 0
    for ch in s:
        c = B64.index(ch)
        v |= (c & 31) << sh
        if c & 32:
            sh += 5
        else:
            out.append(-((v + 1) >> 1) if v & 1 else v >> 1)
            v = sh = 0
    return out


GEOM = ("build", "sacred", "green", "cem", "plaza", "water")


def encode_tile(t):
    """Write a detail tile's shapes and roads as packed text (the page reads both forms)."""
    for k in GEOM:
        if k in t:
            t[k] = [[r if isinstance(r, str) else pack_nums(r) for r in g] for g in t[k]]
    for r in t.get("road", []):
        if not isinstance(r["p"], str):
            r["p"] = pack_nums(r["p"])
    return t


def encode_packs(folder):
    """One version of an artifact holds at most 256 MiB, and both cities' detail tiles as JSON
    number lists are most of that: store their numbers packed (see pack_nums)."""
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".json"):
            continue
        path = os.path.join(folder, f)
        with open(path, encoding="utf-8") as fi:
            d = json.load(fi)
        for t in d.values():
            encode_tile(t)
        with open(path, "w", encoding="utf-8") as fo:
            json.dump(d, fo, ensure_ascii=False, separators=(",", ":"))


def pack_overview(ov):
    """The overview's shapes as text too (the page's undelta reads both): roads, areas, lines."""
    pk = lambda a: pack_nums(a) if isinstance(a, list) else a
    for r in ov.get("road", []):
        r["p"] = pk(r["p"])
    for k in ("land", "water", "green", "cem", "plaza"):
        ov[k] = [[pk(r) for r in g] for g in ov.get(k, [])]
    for k in ("area", "train", "tram", "ferry", "wall"):
        if k in ov:
            ov[k] = [pk(r) for r in ov[k]]
    return ov


def pack_streets_file(sp):
    """streets.json [[name, x0, y0, x1, y1], ...] -> [[name, text], ...]: one row a name, its
    pieces as x0, y0, width, height packed (the page reads both forms)."""
    with open(sp, encoding="utf-8") as f:
        rows = json.load(f)
    if rows and isinstance(rows[0][1], str):
        return
    by = defaultdict(list)
    for n, x0, y0, x1, y1 in rows:
        by[n] += [x0, y0, x1 - x0, y1 - y0]
    before = os.path.getsize(sp)
    with open(sp, "w", encoding="utf-8") as f:
        json.dump([[n, pack_nums(v)] for n, v in by.items()], f, ensure_ascii=False, separators=(",", ":"))
    print(sp, before // 1024, "->", os.path.getsize(sp) // 1024, "KB")


def pack_overview_file(ovp):
    with open(ovp, encoding="utf-8") as f:
        ov = json.load(f)
    before = os.path.getsize(ovp)
    with open(ovp, "w", encoding="utf-8") as f:
        json.dump(pack_overview(ov), f, ensure_ascii=False, separators=(",", ":"))
    print(ovp, before // 1024, "->", os.path.getsize(ovp) // 1024, "KB")


def main(d, t_limit=1_500_000, p_limit=600_000):
    ovp = os.path.join(d, "overview.json")
    with open(ovp, encoding="utf-8") as f:
        ov = json.load(f)
    before = len(set(ov["tiles"].values()))
    ov["tiles"] = merge(os.path.join(d, "t"), ov["tiles"], t_limit)
    with open(ovp, "w", encoding="utf-8") as f:
        json.dump(ov, f, ensure_ascii=False, separators=(",", ":"))
    print("t:", before, "->", len(set(ov["tiles"].values())))
    encode_packs(os.path.join(d, "t"))
    bp = os.path.join(d, "biz.json")
    if os.path.exists(bp):
        with open(bp, encoding="utf-8") as f:
            biz = json.load(f)
        before = len(set(biz.values()))
        biz = merge(os.path.join(d, "p"), biz, p_limit)
        with open(bp, "w", encoding="utf-8") as f:
            json.dump(biz, f, ensure_ascii=False, separators=(",", ":"))
        print("p:", before, "->", len(set(biz.values())))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "ov":   # ov OVERVIEW_JSON ...: pack the overview's shapes as text
        for p in a[1:]:
            pack_overview_file(p)
    elif a[0] == "st":   # st STREETS_JSON ...
        for p in a[1:]:
            pack_streets_file(p)
    else:
        main(a[0], *(int(x) for x in a[1:3]))
