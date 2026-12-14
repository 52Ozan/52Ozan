"""Write sehir/data/photos.json from the Commons caches for the images that exist so far.
Usage: python3 photos_index.py WORK_DIR IMG_DIR OUT_JSON"""
import json, os, sys
work, img, out = sys.argv[1:4]
files = json.load(open(os.path.join(work, "files.json"), encoding="utf-8"))
meta = json.load(open(os.path.join(work, "meta.json"), encoding="utf-8"))
res = {}
for k, v in files.items():
    if v and v["file"] in meta and os.path.exists(os.path.join(img, k + ".jpg")) and os.path.exists(os.path.join(img, "k", k + ".jpg")):
        m = meta[v["file"]]
        res[k] = {"author": m["author"].split(" This ")[0].strip(), "license": m["license"], "page": m["page"]}
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(len(res), "photos")
