"""Download Overture Maps features inside the Historic Peninsula bbox.

Usage: python3 fetch_overture.py OUT_DIR [XMIN YMIN XMAX YMAX] [--no-places]
Writes one parquet file per Overture type into OUT_DIR.
"""
import os, sys, time
import pyarrow.fs as fs, pyarrow.dataset as ds, pyarrow.compute as pc, pyarrow.parquet as pq

RELEASE = "2026-11-18.0"
BBOX = (28.905, 40.990, 28.995, 41.045)  # xmin, ymin, xmax, ymax
TYPES = [
    "base/land", "base/water", "base/land_use", "base/infrastructure",
    "divisions/division", "places/place", "transportation/segment",
    "buildings/building",
]

COLUMNS = {  # keep downloads small for large areas
    "building": ["geometry", "names", "class", "bbox"],
    "segment": ["geometry", "names", "subtype", "class", "road_flags", "rail_flags", "bbox"],
}


def main(out, bbox=BBOX, types=TYPES):
    os.makedirs(out, exist_ok=True)
    proxy = os.environ.get("HTTPS_PROXY") or None
    s3 = fs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=proxy)
    xmin, ymin, xmax, ymax = bbox
    flt = ((pc.field("bbox", "xmin") < xmax) & (pc.field("bbox", "xmax") > xmin)
           & (pc.field("bbox", "ymin") < ymax) & (pc.field("bbox", "ymax") > ymin))
    for t in types:
        theme, typ = t.split("/")
        dest = os.path.join(out, f"{typ}.parquet")
        if os.path.exists(dest):
            print("skip", dest); continue
        t0 = time.time()
        d = ds.dataset(f"overturemaps-us-west-2/release/{RELEASE}/theme={theme}/type={typ}",
                       filesystem=s3, format="parquet")
        tbl = d.to_table(filter=flt, columns=COLUMNS.get(typ))
        pq.write_table(tbl, dest)
        print(t, tbl.num_rows, "rows", round(time.time() - t0), "s", flush=True)

if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    types = [t for t in TYPES if not ("--no-places" in sys.argv and t == "places/place")]
    main(args[0], tuple(map(float, args[1:5])) if len(args) >= 5 else BBOX, types)
