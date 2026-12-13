# Tarihi Yarımada gezi haritası

İstanbul Tarihi Yarımada için kaydırılıp yakınlaştırılabilen, Türkçe bir gezi haritası:
gerçek sokaklar ve binalar, surlar, 58 önemli yer, yürüyüş rotaları, tramvay/metro durakları ve vapur iskeleleri.

- `site/` — yayınlanan sayfa (`index.html`) ve verisi (`data/map.json`, `data/places.json`)
- `tools/fetch_overture.py RAW_DIR` — Overture Maps (OpenStreetMap kökenli) verisini indirir
- `tools/build_map.py RAW_DIR site/data/map.json` — sokak, bina, kıyı ve surları sıkıştırır
- `tools/build_places.py RAW_DIR site/data/places.json` — yerler ve sokak ağı üzerinde rotalar (`tools/places.py` içerik)
- `tools/test_build.py` (pytest), `tests/smoke.cjs` (Playwright; `python3 -m http.server` ile `site/` sunulurken)

## İstanbul şehir merkezi (`sehir/`)

Aynı harita, Eyüp–Sarıyer'den Bakırköy'e, Üsküdar–Kadıköy–Bostancı ve Adalar için.
Genel görünüm (`data/overview.json`) hemen yüklenir; sokak ve binalar 2,5 km'lik parçalar
(`data/t/{i}_{j}.json`) halinde yaklaşınca iner; sokak araması `data/streets.json`'u ilk aramada yükler.

- `tools/fetch_overture.py RAW 28.84 40.84 29.12 41.19 --no-places` (+ Büyükada şeridi 29.12 40.84 29.15 40.89)
- `tools/city_build.py RAW sehir/data` — genel görünüm, parçalar, sokak dizini
- `tools/city_build_places.py RAW sehir/data/places.json RAPOR.txt` — yerler (`tools/city_places.py`), istasyonlar, semtler, rotalar
- `tools/city_build_lines.py RAW sehir/data/places.json sehir/data/lines.json` — raylı sistem hatları (tüneller kesikli), istasyon sırası
- `tools/test_city.py`, `tools/test_lines.py` (pytest), `tests/smoke_city.cjs` (Playwright; `sehir/` sunulurken)

Harita verisi © OpenStreetMap katkıcıları (ODbL), Overture Maps Foundation.
