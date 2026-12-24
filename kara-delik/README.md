# Kara delik

"I made Black hole in Blender" reels'inin aynısı, sıfırdan: 37,5 saniyelik yapım videosu ve final çekimi.
Görüntüdeki arayüz gerçek Blender 5.3.1, kara delik gerçek Cycles render'ı, müzik sentez.

`./yap.sh` videoyu baştan üretir (4 çekirdekte, ekran kartı olmadan 1,5–2 saat; `./yap.sh 480` hızlı deneme).

## Blender'da açmak

`kara-delik.blend` dosyasını Blender 5.3 ya da üstüyle aç, `Z` tuşuna basıp **Rendered**'ı seç.

- Shader OSL ile yazıldı: *Render > Device* **CPU** kalmalı (NVIDIA kartta OptiX de olur).
- Ayarlar `Mercek` nesnesinin malzemesindeki **Script** düğümünde: disk yarıçapı, kalınlık, opaklık, renkler, Doppler.
- `Olay ufku` ve `Toplanma diski` yalnızca kılavuzdur; render'da görünmezler. Gördüğün her şeyi `Mercek` küresi hesaplar.
- Parıltı ve renk düzeltmesi Blender'da değil, sonradan `isle.py` ile eklenir.

## Referanstan farkı

Referansta ışığı, sahnedeki "Lens" nesnesinden anlaşıldığı kadarıyla kırılma ayarlı bir mercek büküyor; disk de onlarca düğümle kurulmuş. Burada her ışın
Schwarzschild uzay-zamanındaki yolunu adım adım yürüyor: `x'' = -3/2 · h² · x / r⁵`. Üstteki ve alttaki kemerler, ince foton
halkası ve kenarda çizgileşen yıldızlar ayrıca çizilmedi, bu denklemden kendiliğinden çıkıyor.

Bilerek gerçekten saptığı yerler: kara delik dönmüyor ama diskin iç kenarı, dönmeyen bir kara delikteki en içteki kararlı
yörüngeden (3 rs) daha içeride (2,15 rs); Doppler parlaması da kısıldı. İkisi de *Interstellar* görünümü için.

## Akış

| Süre | Ne oluyor |
|---|---|
| 0–4,5 sn | Katı görünüm: disk ve olay ufku |
| 4,5–8,5 sn | Malzeme düğümleri |
| 8,5–14,5 sn | Işığı büken OSL kodu |
| 14,5–24,5 sn | "Rendered" moduna geçiş, Cycles canlı hesaplıyor |
| 24,5–37,5 sn | Final çekimi: 312 kare, 1080p |

## Dosyalar

`kara_delik.osl` shader · `sahne.py` sahne ve kamera · `render.py` final kareleri · `arayuz.py`, `arayuz_cek.py` arayüz çekimi ·
`isle.py` parıltı ve renk · `ses.py` müzik · `montaj.py` kurgu
