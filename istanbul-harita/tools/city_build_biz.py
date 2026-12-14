"""Businesses for the city map from Overture places: data/p/{i}_{j}.json per 2.5 km tile.

Usage: python3 city_build_biz.py PLACE_PARQUET OUT_DIR
Tile format: {"n": [names], "c": "category letters", "p": [x0, y0, x1, y1, ...]} (absolute units),
best-known places first.
"""
import json, math, os, sys
from collections import defaultdict

import build_map as bm
import city_build as cb

GROUPS = {
    "r": ["restaurant", "casual_eatery", "fast_food_restaurant", "food_court"],
    "k": ["cafe", "coffee_shop", "bakery", "dessert_shop", "tea_room"],
    "b": ["bar", "pub", "nightclub", "music_venue", "wine_bar"],
    "m": ["food_and_beverage_store", "supermarket", "grocery_store", "convenience_store"],
    "s": ["fashion_and_apparel_store", "shopping_mall", "shopping", "books_music_and_video_store",
          "flowers_and_gifts_store", "personal_care_and_beauty_store", "electronics_store",
          "arts_crafts_and_hobby_store", "sporting_goods_store", "second_hand_store"],
    "o": ["hotel", "lodging", "hostel", "guest_house"],
    "e": ["pharmacy_and_drug_store", "pharmacy"],
    "h": ["hospital"],
    "a": ["atm", "bank_or_credit_union"],
    "i": ["muslim_place_of_worship", "christian_place_of_worship", "jewish_place_of_worship"],
    "g": ["museum", "art_gallery"],
}
CAT = {c: g for g, cs in GROUPS.items() for c in cs}


def pick(rows, min_conf=0.7, near=60):
    """rows: (name, category, x, y, conf) -> kept (letter, name, x, y), duplicates within `near` units dropped."""
    out, seen = [], defaultdict(list)
    for n, c, x, y, cf in sorted(rows, key=lambda r: -(r[4] or 0)):
        g = CAT.get(c)
        if not g or not n or (cf or 0) < min_conf:
            continue
        k = n.strip().lower()
        if any(math.dist((x, y), q) < near for q in seen[k]):
            continue
        seen[k].append((x, y))
        out.append((g, n.strip(), x, y))
    return out


def build(path, out):
    import shapely, pyarrow.parquet as pq
    bm.set_origin(*cb.ORIGIN)
    rows = []
    for r in pq.read_table(path, columns=["names", "geometry", "basic_category", "confidence"]).to_pylist():
        n = (r.get("names") or {}).get("primary")
        if not n:
            continue
        g = shapely.from_wkb(r["geometry"])
        x, y = bm.project(g.x, g.y)
        rows.append((n, r["basic_category"], x, y, r["confidence"]))
    kept = pick(rows)
    tiles = defaultdict(list)
    for g, n, x, y in kept:
        tiles[cb.tile_of(x, y)].append((g, n, x, y))
    os.makedirs(os.path.join(out, "p"), exist_ok=True)
    for (i, j), items in tiles.items():
        d = {"n": [n for _, n, _, _ in items], "c": "".join(g for g, _, _, _ in items),
             "p": [v for _, _, x, y in items for v in (x, y)]}
        with open(os.path.join(out, "p", f"{i}_{j}.json"), "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(out, "biz.json"), "w") as f:
        json.dump(sorted(f"{i}_{j}" for i, j in tiles), f)
    return len(kept), len(tiles)


if __name__ == "__main__":
    n, t = build(sys.argv[1], sys.argv[2])
    tot = sum(os.path.getsize(os.path.join(sys.argv[2], "p", f)) for f in os.listdir(os.path.join(sys.argv[2], "p")))
    print(n, "businesses in", t, "tiles,", tot // 1024, "KB")
