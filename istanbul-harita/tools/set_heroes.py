"""Loading-screen photos: copy each city's landscape (hero-h) and portrait (hero-v) photo into its
data folder and write the credits into every city.json's list of cities, so the page can show the
next city's photo before loading it.
Usage: python3 set_heroes.py PHOTO_DIR SEHIR_DIR
PHOTO_DIR holds credits.json ({city_id: {h: [...], v: [...]}}) and <city_id>/hero-h.jpg, <city_id>/hero-v.jpg:
each file a sheet of photos stacked top to bottom, each credit {by, url, lic, licUrl, r: [x, y, w, h]}
naming its photo's rectangle on the sheet (one photo: a credit object without r, the whole file)."""
import json, os, shutil, sys


def main(photos, sehir):
    credits = json.load(open(os.path.join(photos, "credits.json"), encoding="utf-8"))
    first = json.load(open(os.path.join(sehir, "data", "city.json"), encoding="utf-8"))
    bases = {c["id"]: c["base"] for c in first["cities"] if c.get("base") is not None}
    for cid, base in bases.items():
        if cid not in credits:
            continue
        for k in ("h", "v"):
            src = os.path.join(photos, cid, f"hero-{k}.jpg")
            if os.path.exists(src):
                shutil.copyfile(src, os.path.join(sehir, base, "data", f"hero-{k}.jpg"))
    for base in bases.values():
        p = os.path.join(sehir, base, "data", "city.json")
        c = json.load(open(p, encoding="utf-8"))
        for e in c.get("cities", []):
            if e["id"] in credits:
                keep = lambda v: {f: v[f] for f in ("by", "url", "lic", "licUrl", "r") if f in v}
                e["hero"] = {k: [keep(x) for x in v] if isinstance(v, list) else keep(v) for k, v in credits[e["id"]].items()}
        with open(p, "w", encoding="utf-8") as f:
            json.dump(c, f, ensure_ascii=False, separators=(",", ":"))
        print(p, "ok")


if __name__ == "__main__":
    main(*sys.argv[1:3])
