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
