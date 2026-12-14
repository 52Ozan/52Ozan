# Bütün İstanbul (il geneli) — tasarım notu

İstek: "İstanbulun tamamını yap." Şehir merkezi haritası, il sınırının tamamına (39 ilçe,
Silivri'den Şile'ye, kara + karasuları) genişletildi.

## Veri
- Overture 2026-11-18.0, kutu 27.95–29.95 D / 40.78–41.60 K. Alan: `division_area` içindeki
  İstanbul bölgesinin karasularıyla birlikte poligonu (`city_build.province`). Komşu illerin
  ilçeleri, işletmeleri ve etiketleri bu poligonla süzülür.
- 2,5 km'lik ayrıntı karoları değişmedi. Bunlar dörtlü ağaç yöntemiyle paketleniyor: 8×8 karoluk
  bloklar 1,4 MB'ı aşarsa bölünür (`pack_tiles`). Sonuç 1.007 karo, 137 dosya, 69 MB.
  İşletmeler de aynı yöntemle paketleniyor (en fazla 500 KB, 38 dosya).
- Genel görünümdeki yollar sınıf ve ad başına birleştirildi. Büyük yeşil alanlar 2,5 m
  toleransla sadeleştirildi. Genel görünüm dosyası 3,9 MB.

## Uydu
- Sentinel-2 L2A, 22 Temmuz 2025: S2A için NF, PF, NG ve PG kareleri, S2B ikinci geçişi için QF
  ve QG kareleri (ilk geçişte doğu kesilmişti). Hepsi UTM 35K'da tek bir GeoTIFF'te birleştirildi.
- Üç seviye var:
  - `s0`: 40 km, piksel başına yaklaşık 39 m, her zaman altta.
  - `s`: 10 km, 10 m.
  - `s2`: merkez için keskinleştirilmiş 5 m.
  `data/sat.json` hangi mozaiklerin bulunduğunu listeler.
- Açık deniz tek renge (SEA) boyandı. Böylece sahnelerdeki yansıma şeritleri görünmez.

## Sayfa
- `getPack` en son kullanılan 6 paketi önbellekte tutar. Uydu bitmap'leri en fazla 40 adet
  tutulur, gerisi `close()` ile serbest bırakılır.
- En düşük ölçek .0008. `#zfit` önce merkezi, merkezdeyken tekrar basılırsa bütün ili gösterir.
  Açılış, bütün ilden merkeze uçarak başlar.
- Harita modunda, ölçek .013'ün altında hareket sırasında ilin önceden çizilmiş tek bir resmi
  gösterilir (`lowPic`). Durunca vektör çizim geri gelir. Yazılımla çizen tarayıcıda sürükleme
  ölçümü: hareket başına 390 ms'den 53 ms'ye indi.
- Eklenenler: 17 yer (havalimanları, fenerler, Yoros, Polonezköy, Sinan kemerleri ve köprüsü,
  Ağva …), göl ve baraj adları, Şile rotası. 39 ilçenin adı da çok uzaktan görünür.

## Sınırlar
- Artifact sürümü en fazla 512 dosya alabiliyor, bir çağrı en fazla 256 yol ve 64 MiB taşıyor.
  Bu yüzden yayın birkaç parti halinde yapılır.
