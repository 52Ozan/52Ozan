"""Download Overture Maps features inside the Historic Peninsula bbox.

Usage: python3 fetch_overture.py OUT_DIR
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

def main(out):
    os.makedirs(out, exist_ok=True)
    proxy = os.environ.get("HTTPS_PROXY") or None
    s3 = fs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=proxy)
    xmin, ymin, xmax, ymax = BBOX
    flt = ((pc.field("bbox", "xmin") < xmax) & (pc.field("bbox", "xmax") > xmin)
           & (pc.field("bbox", "ymin") < ymax) & (pc.field("bbox", "ymax") > ymin))
    for t in TYPES:
        theme, typ = t.split("/")
        dest = os.path.join(out, f"{typ}.parquet")
        if os.path.exists(dest):
            print("skip", dest); continue
        t0 = time.time()
        d = ds.dataset(f"overturemaps-us-west-2/release/{RELEASE}/theme={theme}/type={typ}",
                       filesystem=s3, format="parquet")
        tbl = d.to_table(filter=flt)
        pq.write_table(tbl, dest)
        print(t, tbl.num_rows, "rows", round(time.time() - t0), "s", flush=True)

if __name__ == "__main__":
    main(sys.argv[1])
