# Boğaz Ejderhası

İstanbul Boğazı üzerinde ejderha sürdüğün, tarayıcıda çalışan üç boyutlu bir uçuş oyunu. Harita gerçek: kıyı çizgisi, yükseklikler ve 438.569 bina ayak izi açık verilerden, 1:1 ölçekte kuruldu.

## Oynamak

`index.html` dosyasını WebGL 2 destekleyen bir tarayıcıda aç. Tarayıcın dosyadan açmaya izin vermezse klasörde küçük bir sunucu başlat:

```
python3 -m http.server 8000
```

Sonra `http://localhost:8000` adresine git. İlk açılışta yaklaşık 12 MB veri yüklenir. Kurulum ya da derleme adımı yok.

## Oyun türleri

- **Serbest uçuş:** 24 simge yapıyı keşfet, kulelere kon.
- **Köprüaltı yarışı:** Kız Kulesi'nden Kanlıca'ya 17 halka, iki köprünün altından zamana karşı.
- **Hayalet donanma:** Karadeniz'den inen sekiz kalyonu Kız Kulesi'ne varmadan yak.

## Tuşlar

| Tuş | İşlev |
| --- | --- |
| Fare ya da W A S D | Yön ver |
| Boşluk | Kanat çırp, hızlan |
| Shift | Kanatları topla, dal |
| Sol tık ya da F | Ateş püskürt |
| E | Kon ya da havalan |
| C | Kamera: arka, binici, sinematik |
| Sağ tık basılı | Etrafa bak |
| R | Kükre |
| M / T / H | Harita / saati ilerlet / göstergeleri gizle |
| Esc ya da P | Duraklat (saat, bulut, sis, ses, görüntü kalitesi) |

Telefonda ekran çubuğu ve düğmeler, bilgisayarda oyun kolu da çalışır.

## Dosyalar

- `js/`: oyunun kodu. Her dosya tek bir işi yapar (`terrain`, `city`, `water`, `sky`, `post`, `landmarks`, `ships`, `dragon`, `effects`, `flight`, `audio`, `modes`, `ui`, `main`).
- `data/`: betiklerin ürettiği harita, uydu, bina, ejderha ve gemi rotası verileri.
- `vendor/`: three.js r159 ve yazı tipleri.
- `tools/`: verileri üreten Python betikleri. `build_map.py <ham veri> <data>` haritayı, `build_routes.py` rotaları, `build_dragon.py <data>` ejderhayı üretir. Ham harita verisi boyutu yüzünden depoda yok.

Adres satırına `?q=low`, `?q=med` ya da `?q=high` ekleyerek görüntü kalitesini, `?h=22` ile başlangıç saatini seçebilirsin.

## Gerçek olan, tahmin olan

Kıyı, tepeler, bina konumları ve büyüklükleri, köprülerin yeri ve ana ölçüleri veriye dayanır. Kat bilgisi olmayan binaların yüksekliği tahmin edildi, cephe ve çatı renkleri kodla üretildi. Simge yapılar elle modellenmiş, sadeleştirilmiş hâlleridir. Gemi trafiği, hayalet kalyonlar ve ejderha kurgudur.

## Kaynaklar ve lisanslar

- Binalar, su çokgenleri, camiler: © OpenStreetMap katkıcıları (ODbL) ve Overture Maps Foundation, 2026-12-16.0 sürümü.
- Uydu görüntüsü: değiştirilmiş Copernicus Sentinel-2 verisi içerir (3 Mayıs 2025).
- Yükseklik: Mapzen / AWS Terrain Tiles (SRTM ve diğer kaynaklar).
- three.js: MIT. Marcellus ve Barlow yazı tipleri: SIL OFL 1.1.
