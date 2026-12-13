import shapely
from city_build_lines import split_tunnels, clean_name, order_stops

def test_split_tunnels_marks_underground_parts():
    g = shapely.LineString([(0, 0), (10, 0)])
    row = {"rail_flags": [{"values": ["is_tunnel"], "between": [0.2, 0.6]}]}
    parts = [(round(p.length, 6), u) for p, u in split_tunnels(g, row)]
    assert parts == [(2.0, False), (4.0, True), (4.0, False)]
    assert [u for _, u in split_tunnels(g, {"rail_flags": [{"values": ["is_tunnel"], "between": None}]})] == [True]
    assert [u for _, u in split_tunnels(g, {})] == [False]

def test_clean_name_strips_ref_and_kind():
    assert clean_name("M2", "M2 Yenikapı - Hacıosman Metro Hattı") == "Yenikapı – Hacıosman"
    assert clean_name("T1", "T1 Kabataş - Bağcılar Tramvay Hattı") == "Kabataş – Bağcılar"
    assert clean_name("T5", "T5 Eminönü - Alibeyköy Cep Otogarı Tramvayı") == "Eminönü – Alibeyköy Cep Otogarı"

def test_order_stops_follows_main_line_and_inserts_branch_stop():
    main = [shapely.LineString([(0, 0), (500, 0)]), shapely.LineString([(500, 0), (1000, 0)])]
    branch = shapely.LineString([(500, 0), (500, 300)])
    pts = {"a": (900, 1), "b": (10, -1), "c": (500, 280), "d": (450, 0)}
    assert order_stops(main + [branch], pts) in (["b", "d", "c", "a"], ["a", "d", "c", "b"])

def test_order_stops_bridges_small_gaps():
    parts = [shapely.LineString([(0, 0), (400, 0)]), shapely.LineString([(430, 0), (900, 0)])]
    pts = {"x": (800, 5), "y": (100, 5), "z": (420, 5)}
    assert order_stops(parts, pts) in (["y", "z", "x"], ["x", "z", "y"])

def test_order_stops_double_track_curve():
    import math
    arc = lambda r: shapely.LineString([(r * math.cos(t / 20 * math.pi), r * math.sin(t / 20 * math.pi)) for t in range(21)])
    pts = {k: (1000 * math.cos(a), 1000 * math.sin(a)) for k, a in [("p", .1), ("q", 1.5), ("r", 3.0)]}
    assert order_stops([arc(1000), arc(1008)], pts) in (["p", "q", "r"], ["r", "q", "p"])


def test_order_stops_parallel_tunnels_not_joined():
    t1 = shapely.segmentize(shapely.LineString([(0, 0), (3000, 0)]), 50)
    t2 = shapely.segmentize(shapely.LineString([(3000, 40), (0, 40)]), 50)
    pts = {"a": (100, 45), "b": (1500, -5), "c": (2900, 42), "d": (2000, 3)}
    assert order_stops([t1, t2], pts) in (["a", "b", "d", "c"], ["c", "d", "b", "a"])


def test_branch_stop_follows_its_junction():
    trunk = shapely.segmentize(shapely.LineString([(0, 0), (4000, 0)]), 50)
    branch = shapely.segmentize(shapely.LineString([(2000, 0), (2000, 1500)]), 50)
    pts = {"a": (100, 0), "b": (1800, 0), "br": (2000, 1400), "c": (2300, 0), "d": (3900, 0)}
    assert order_stops([trunk, branch], pts) in (["a", "b", "br", "c", "d"], ["d", "c", "br", "b", "a"])


def test_station_lines_respect_station_kind():
    from city_build_lines import allowed
    assert allowed("subway", "M2") and not allowed("subway", "F2") and not allowed("subway", "Marmaray")
    assert allowed("railway", "F2") and allowed("railway", "Marmaray") and not allowed("railway", "M2")
    assert allowed("tram", "T1") and not allowed("tram", "M1A")
