"""Fetch rail segments and transit stations for the wider Istanbul region (full lines),
and named places for the city bbox (coordinate checks).

Usage: python3 fetch_rail_wide.py OUT_DIR
"""
import os, sys, time
import pyarrow.fs as fs, pyarrow.dataset as ds, pyarrow.compute as pc, pyarrow.parquet as pq

R = "overturemaps-us-west-2/release/2026-11-18.0"
WIDE = (28.55, 40.78, 29.45, 41.30)
CITY = (28.84, 40.84, 29.15, 41.19)


def box(b):
    x0, y0, x1, y1 = b
    return ((pc.field("bbox", "xmin") < x1) & (pc.field("bbox", "xmax") > x0)
            & (pc.field("bbox", "ymin") < y1) & (pc.field("bbox", "ymax") > y0))


def main(out):
    os.makedirs(out, exist_ok=True)
    s3 = fs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=os.environ.get("HTTPS_PROXY"))
    jobs = [
        ("rail_segment", "theme=transportation/type=segment", box(WIDE) & (pc.field("subtype") == "rail"),
         ["geometry", "names", "subtype", "class", "rail_flags", "bbox"]),
        ("rail_infra", "theme=base/type=infrastructure",
         box(WIDE) & pc.field("class").isin(["subway_station", "railway_station", "platform", "stop_position"]),
         ["geometry", "names", "subtype", "class", "bbox"]),
        ("place", "theme=places/type=place", box(CITY), ["geometry", "names", "basic_category", "confidence", "bbox"]),
    ]
    for name, path, flt, cols in jobs:
        dest = os.path.join(out, name + ".parquet")
        if os.path.exists(dest):
            continue
        t0 = time.time()
        tbl = ds.dataset(f"{R}/{path}", filesystem=s3, format="parquet").to_table(filter=flt, columns=cols)
        pq.write_table(tbl, dest)
        print(name, tbl.num_rows, "rows", round(time.time() - t0), "s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
