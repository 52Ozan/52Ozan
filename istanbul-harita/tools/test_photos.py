from commons_photos import credit, strip

def test_credit_strips_html_and_talk_links():
    meta = {"Artist": {"value": '<a href="//commons.wikimedia.org/wiki/User:X">Ali Veli</a> (<a href="#">talk</a>)'},
            "LicenseShortName": {"value": "CC BY-SA 4.0"}}
    assert credit(meta) == ("Ali Veli", "CC BY-SA 4.0")

def test_credit_defaults_and_truncates():
    assert credit({}) == ("Bilinmiyor", "Commons")
    a, _ = credit({"Artist": {"value": "x" * 100}})
    assert len(a) == 58 and a.endswith("…")

def test_strip_entities():
    assert strip("Foo&nbsp;<b>bar</b>  baz") == "Foo bar baz"
