# Tarihi Yarımada gezi haritası

İstanbul Tarihi Yarımada için kaydırılıp yakınlaştırılabilen, Türkçe bir gezi haritası:
gerçek sokaklar ve binalar, surlar, 58 önemli yer, yürüyüş rotaları, tramvay/metro durakları ve vapur iskeleleri.

- `site/` — yayınlanan sayfa (`index.html`) ve verisi (`data/map.json`, `data/places.json`)
- `tools/fetch_overture.py RAW_DIR` — Overture Maps (OpenStreetMap kökenli) verisini indirir
- `tools/build_map.py RAW_DIR site/data/map.json` — sokak, bina, kıyı ve surları sıkıştırır
- `tools/build_places.py RAW_DIR site/data/places.json` — yerler ve sokak ağı üzerinde rotalar (`tools/places.py` içerik)
- `tools/test_build.py` (pytest), `tests/smoke.cjs` (Playwright; `python3 -m http.server` ile `site/` sunulurken)

Harita verisi © OpenStreetMap katkıcıları (ODbL), Overture Maps Foundation.
