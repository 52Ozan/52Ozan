from build_map import project, delta, undelta

def test_origin_is_zero():
    assert project(28.95, 41.0175) == (0, 0)

def test_ayasofya_offset_in_half_metres():
    x, y = project(28.9802, 41.0086)
    assert abs(x - 2 * 2520) < 80 and abs(y - 2 * 990) < 80

def test_delta_round_trip():
    pts = [(0, 0), (10, -5), (7, 7), (-300, 12)]
    assert undelta(delta(pts)) == pts
    assert delta(pts)[:4] == [0, 0, 10, -5]


# ---- places / routes ----
from build_places import walk_graph, route
import places

def test_route_on_toy_graph_takes_shortest_way():
    segs = [[(0, 0), (100, 0), (100, 100)], [(0, 0), (0, 300), (100, 100)]]
    g = walk_graph(segs)
    path, metres = route(g, [(0, 0), (100, 100)])
    assert path[0] == (0, 0) and path[-1] == (100, 100)
    assert abs(metres - 200 * 0.5) < 1e-6  # 200 units of 0.5 m

def test_route_stops_exist():
    ids = {p[0] for p in places.POI}
    assert len(ids) == len(places.POI)
    for r in places.ROUTES:
        assert set(r[3]) <= ids, r[0]

def test_poi_inside_bbox_and_known_category():
    for p in places.POI:
        assert 40.99 < p[3] < 41.045 and 28.905 < p[4] < 28.995, p[0]
        assert p[2] in places.CATS, p[0]

import os, pytest
RAW = os.environ.get("RAW", "/tmp/claude-0/s/681120446231/scratchpad/raw")

@pytest.mark.skipif(not os.path.exists(RAW + "/segment.parquet"), reason="raw data not fetched")
def test_real_route_sultanahmet_to_ayasofya():
    from build_places import _segments
    from build_map import project
    g = walk_graph(_segments(RAW))
    _, m = route(g, [project(28.97673, 41.00535), project(28.97997, 41.00854)])
    assert 250 < m < 700


def test_above_ground_drops_tunnel_ranges():
    import shapely
    from build_map import above_ground
    g = shapely.LineString([(0, 0), (10, 0)])
    row = {"rail_flags": [{"values": ["is_tunnel"], "between": [0.2, 0.6]}]}
    parts = above_ground(g, row, "rail_flags")
    assert [round(p.length, 6) for p in parts] == [2.0, 4.0]
    assert above_ground(g, {"rail_flags": [{"values": ["is_tunnel"], "between": None}]}, "rail_flags") == []
    assert above_ground(g, {}, "rail_flags") == [g]


def test_set_origin_moves_projection_and_unproject_inverts():
    import build_map as bm
    old = bm.ORIGIN
    try:
        bm.set_origin(28.98, 41.02)
        assert bm.project(28.98, 41.02) == (0, 0)
        lon, lat = bm.unproject(*bm.project(29.03, 40.99))
        assert abs(lon - 29.03) < 1e-5 and abs(lat - 40.99) < 1e-5
    finally:
        bm.set_origin(*old)
    assert bm.project(28.95, 41.0175) == (0, 0)


def test_route_ignores_disconnected_islands_of_paths():
    from build_places import largest_component
    g = walk_graph([[(0, 0), (100, 0), (200, 0)], [(150, 30), (160, 30)]])
    g = largest_component(g)
    path, m = route(g, [(0, 0), (155, 29)])
    assert path[-1] in {(100, 0), (200, 0)} and m > 0
