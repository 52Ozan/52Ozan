from city_build import tile_of, cluster_streets, label_of

def test_tile_of_uses_floor():
    assert tile_of(0, 0) == (0, 0)
    assert tile_of(4999, -1) == (0, -1)
    assert tile_of(-5000, 10000) == (-1, 2)

def test_same_name_far_apart_gives_two_clusters():
    pts = [("Atatürk Caddesi", 0, 0), ("Atatürk Caddesi", 300, 0),
           ("Atatürk Caddesi", 20000, 0), ("Bağdat Caddesi", 50, 50)]
    cl = cluster_streets(pts, gap=2400)
    a = sorted(c for c in cl if c[0] == "Atatürk Caddesi")
    assert len(a) == 2 and a[0][1:] == [0, 0, 300, 0]
    assert len([c for c in cl if c[0] == "Bağdat Caddesi"]) == 1

def test_label_of_longest_segment_and_upright_angle():
    n, mx, my, ang, ln = label_of([(0, 0), (10, 0), (10, -100)], 7)
    assert (n, mx, my, ln) == (7, 10, -50, 100)
    assert -1571 <= ang <= 1571

from city_build_places import line_ref, fold

def test_line_ref_from_segment_names():
    assert line_ref("M2 Yenikapı - Hacıosman Metro Hattı") == "M2"
    assert line_ref("M1A Yenikapı - Atatürk Havalimanı Metro Hattı") == "M1A"
    assert line_ref("T1 Kabataş - Bağcılar Tramvay Hattı") == "T1"
    assert line_ref("Tünel (F2)") == "F2"
    assert line_ref("Marmaray") == "Marmaray"
    assert line_ref("Sirkeci - Kazlıçeşme Raylı Sistem Hattı") == "B1"
    assert line_ref("İstanbul-Ankara demiryolu") is None

def test_fold_turkish():
    assert fold("Şemsi Paşa Camii") == "semsipasacamii"
    assert fold("İSTİKLAL") == "istiklal"

from city_build import pack_tiles

def test_pack_tiles_merges_light_blocks_and_splits_heavy_ones():
    sizes = {(0, 0): 10, (1, 0): 10, (0, 1): 10, (7, 7): 10,      # light 8x8 block -> one pack
             (8, 0): 900, (9, 0): 900, (8, 1): 50}                # heavy block -> split
    packs = pack_tiles(sizes, limit=1000)
    assert set(packs) == set(sizes)
    assert len({packs[k] for k in [(0, 0), (1, 0), (0, 1), (7, 7)]}) == 1
    assert packs[(8, 0)] != packs[(9, 0)]
    groups = {}
    for k, p in packs.items():
        groups.setdefault(p, []).append(sizes[k])
    assert all(sum(v) <= 1000 or len(v) == 1 for v in groups.values())

def test_weather_compact_rounds_and_keeps_hours():
    from weather import compact
    d = {"hourly": {"time": ["2026-12-14T00:00", "2026-12-14T01:00"], "temperature_2m": [7.24, 6.6],
                    "apparent_temperature": [4.1, None], "weather_code": [3, 61], "precipitation_probability": [10, 80],
                    "wind_speed_10m": [12.4, 15.6], "is_day": [0, 0]},
         "daily": {"time": ["2026-12-14"], "temperature_2m_max": [8.6], "temperature_2m_min": [3.2], "weather_code": [61]}}
    w = compact(d, "2026-12-14T10:00+00:00")
    assert w["t"] == [7, 7] and w["f"] == [4, None] and w["start"] == "2026-12-14T00:00"
    assert w["days"] == [{"g": "2026-12-14", "hi": 9, "lo": 3, "c": 61}]


def test_merge_packs(tmp_path):
    import json
    import merge_packs
    d = tmp_path / "t"; d.mkdir()
    # four one-tile packs in one 2x2 cell, one far away, and one too big to join anything
    mapping = {"0_0": "a", "1_0": "b", "0_1": "c", "1_1": "d", "9_9": "e", "2_0": "big"}
    for k, n in mapping.items():
        (d / (n + ".json")).write_text(json.dumps({k: {"x": "y" * (5000 if n == "big" else 100)}}))
    new = merge_packs.merge(str(d), mapping, 1000)
    assert len({new[k] for k in ("0_0", "1_0", "0_1", "1_1")}) == 1
    assert new["2_0"] == "big"
    files = {p.stem for p in d.iterdir()}
    assert files == set(new.values())
    for k, n in new.items():   # every tile is still in the pack the mapping names
        assert k in json.loads((d / (n + ".json")).read_text())


def test_pack_nums():
    import random
    import merge_packs
    a = [0, 1, -1, 15, -16, 16, 511, -512, 123456, -987654] + [random.randint(-3000, 3000) for _ in range(500)]
    s = merge_packs.pack_nums(a)
    assert set(s) <= set(merge_packs.B64) and merge_packs.unpack_nums(s) == a
    assert len(merge_packs.pack_nums([3, -4, 7, 0])) == 4   # small deltas: one character each


def test_encode_tile():
    import merge_packs
    t = {"build": [[[10, 20, 1, 0, 0, 1, -1, 0]]], "road": [{"c": "r", "p": [5, 5, 3, -2]}], "lab": [[0, 1, 2, 3, 4, 5]]}
    e = merge_packs.encode_tile(t)
    assert isinstance(e["build"][0][0], str) and merge_packs.unpack_nums(e["road"][0]["p"]) == [5, 5, 3, -2]
    assert e["lab"] == [[0, 1, 2, 3, 4, 5]]
    assert merge_packs.encode_tile(e) == e   # running twice changes nothing
