"""Make another city's page from the İstanbul page: same code, the city's own fixed texts.

Usage: python3 make_city_page.py SRC_INDEX OUT_INDEX CITY_JSON
Everything that changes at run time comes from data/city.json; this only rewrites the words the
page shows before that file loads (title, loading screen, header) and its search description.
"""
import json, sys

src, out, cj = sys.argv[1:4]
c = json.load(open(cj, encoding="utf-8"))
s = open(src, encoding="utf-8").read()
ad, sub = c["ad"], c["sub"]
pairs = [
    ("<title>İstanbul gezi haritası</title>", f"<title>{ad} gezi haritası</title>"),
    ('<span id="cityn">İstanbul</span>', f'<span id="cityn">{ad}</span>'),
    ('<p class="sub">39 ilçesiyle bütün İstanbul gezi haritası</p>', f'<p class="sub">{sub}</p>'),
    ('<b>İstanbul</b><span class="ls">39 ilçesiyle bütün İstanbul</span>', f'<b>{ad}</b><span class="ls">{c.get("load", sub)}</span>'),
    ('aria-label="İstanbul haritası:', f'aria-label="{ad} haritası:'),
    ('aria-label="Şehir merkezi ya da bütün İstanbul" title="Şehir merkezi / bütün İstanbul"',
     f'aria-label="Şehir merkezi ya da bütün {ad}" title="Şehir merkezi / bütün {ad}"'),
    ('aria-label="İstanbul hava durumu"', f'aria-label="{ad} hava durumu"'),
]
for a, b in pairs:
    assert s.count(a) == 1, a
    s = s.replace(a, b)
i = s.index('<meta name="claude:search" content="')
j = s.index('">', i)
s = s[:i] + f'<meta name="claude:search" content="{c["search"]}' + s[j:]
open(out, "w", encoding="utf-8").write(s)
print("wrote", out)
