from city_build_biz import pick

def test_pick_groups_filters_and_dedupes():
    rows = [("Kahve Dünyası", "coffee_shop", 0, 0, .9), ("Kahve Dünyası", "coffee_shop", 20, 0, .8),
            ("Kahve Dünyası", "coffee_shop", 5000, 0, .8), ("Avukat X", "attorney_or_law_firm", 0, 0, .9),
            ("Az Güvenli", "restaurant", 0, 0, .5), ("Eczane Y", "pharmacy_and_drug_store", 9, 9, .75)]
    out = pick(rows)
    assert [(g, n) for g, n, _, _ in out] == [("k", "Kahve Dünyası"), ("k", "Kahve Dünyası"), ("e", "Eczane Y")]
