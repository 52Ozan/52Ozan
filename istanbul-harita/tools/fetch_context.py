"""Download the surroundings of a city for the map's context layer (what lies outside the city's
boundary): coast land, forests, parks, lakes and rivers, main roads, railways and towns.

Usage: MAP_CITY=paris python3 fetch_context.py OVERVIEW_JSON OUT_DIR MARGIN_KM
The box is the city's map bounds (from OVERVIEW_JSON) grown by MARGIN_KM on every side.
"""
import json, math, os, sys, time
import pyarrow.fs as fs, pyarrow.dataset as ds, pyarrow.compute as pc, pyarrow.parquet as pq

import build_map as bm
import city_build as cb

R = "overturemaps-us-west-2/release/2026-11-18.0"


def ctx_box(overview, margin_km):
    bm.set_origin(*cb.ORIGIN)
    x0, y0, x1, y1 = json.load(open(overview))["bounds"]
    lo0, la1 = bm.unproject(x0, y0)
    lo1, la0 = bm.unproject(x1, y1)
    dla = margin_km / 110.574
    dlo = margin_km / (111.32 * math.cos(math.radians((la0 + la1) / 2)))
    return (lo0 - dlo, la0 - dla, lo1 + dlo, la1 + dla)


def main(overview, out, margin_km):
    os.makedirs(out, exist_ok=True)
    b = ctx_box(overview, margin_km)
    json.dump({"box": b}, open(os.path.join(out, "box.json"), "w"))
    s3 = fs.S3FileSystem(anonymous=True, region="us-west-2", proxy_options=os.environ.get("HTTPS_PROXY"))
    x0, y0, x1, y1 = b
    box = ((pc.field("bbox", "xmin") < x1) & (pc.field("bbox", "xmax") > x0)
           & (pc.field("bbox", "ymin") < y1) & (pc.field("bbox", "ymax") > y0))
    jobs = [
        ("land", "theme=base/type=land", box & pc.field("subtype").isin(["land", "forest"]), ["geometry", "subtype", "class"]),
        ("land_use", "theme=base/type=land_use", box & pc.field("subtype").isin(["park"]), ["geometry", "subtype", "class"]),
        ("water", "theme=base/type=water", box & pc.field("subtype").isin(["lake", "river", "reservoir", "canal", "water", "ocean"]),
         ["geometry", "subtype", "class"]),
        ("roads", "theme=transportation/type=segment",
         box & (pc.field("subtype") == "road") & pc.field("class").isin(["motorway", "trunk", "primary"]), ["geometry", "class"]),
        ("rail", "theme=transportation/type=segment",
         box & (pc.field("subtype") == "rail") & (pc.field("class") == "standard_gauge"), ["geometry", "class", "rail_flags"]),
        ("towns", "theme=divisions/type=division", box & pc.field("subtype").isin(["locality"]),
         ["geometry", "names", "subtype", "population"]),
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
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]))
