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
