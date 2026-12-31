# Kesit

Kameradaki yüzünün üstüne röntgen gibi parlayan bir kafatası oturtan web uygulaması. Ellerinle havada çerçeve açar, kafatasını önden arkaya keser, beynin içine bakar, çekip eline alır, öteki avucunla ya da bir kutunun yüzleriyle istediğin yerden kesersin. Kamerasız, fareyle ve dokunarak da çalışır.

Örnek alınan video: Instagram'da @RICCARDOROSSI00. Kod, görüntü ve sesler baştan yazıldı; videodan hiçbir parça kullanılmadı.

[Tanıtım klibi (43 sn, sesli)](kesit.mp4)

## Çalıştır

```bash
npm start        # http://localhost:8000
npm test         # hareket, takip ve kesit hesaplarının sınamaları
```

Kurulum yok, derleme yok. Kamera için sayfa `https` ya da `localhost` üzerinden açılmalı.

## Hareketler

| Hareket | Ne olur |
|---|---|
| İki elle havada tut (başparmak + işaret) | Çerçeve ve sürgü açılır |
| Sürgüyü tut, yukarı çek | Kesit alından artkafaya ilerler |
| Renkli düğme | MR görünümü, beyin bölgeleri, ak ve gri madde, gerçek doku |
| Düzlemli küp | Kesit yönü: önden, yandan, üstten |
| Çeneni tutar gibi yap, çek | Kafatası eline gelir; başına götürünce oturur |
| Öteki elini düz aç | Avucun tarama düzlemi olur |
| Öteki elinle havada tut | Kesme kutusu açılır; yüzünü tutup it |
| Çarpı | Çerçeveyi ya da kutuyu kapatır |

Kamerasız: sürükleyerek çevir, tekerlekle ya da iki parmakla yaklaş, sürgüyle kes. Kesit hep bakana yakın taraftan başlar. Köşesi kesik küp kesme kutusunu açar; kenarlarından tutup içeri itersin. Klavyede oklar, `1`-`4` görünüm, `E` yön, `K` kutu, `M` ses.

## Nasıl çalışır

- **Takip:** MediaPipe el ve yüz modelleri tarayıcıda, ayrı bir iş parçacığında çalışır. Görüntü cihazdan çıkmaz. Yavaş cihazda el ve yüz sırayla aranır, görüntü akıcı kalır. Yüz matrisinden kafanın duruşu, el noktalarından elin uzaydaki yeri bulunur (`js/takip.js`). Kafatası kişinin yüz enine ve boyuna göre ölçeklenir.
- **Görüntü:** Ham WebGL2 (`js/sahne.js`, `js/golge.js`). Kafatası iki katmanlı röntgen gölgelemesiyle, kesitler 3 boyutlu dokudan okunarak çizilir. En çok 6 kesme düzlemi, duman, parlama.
- **Etkileşim:** `js/etkilesim.js` çizim bilmez, yalnız durum tutar; bu yüzden tarayıcısız sınanır.
- **Ses:** Tümü WebAudio ile üretilir (`js/ses.js`), ses dosyası yok.
- **Gösteri:** Açılıştaki çizim kullanıcı (`js/hayalet.js`) aynı etkileşim kodunu gerçek hareketlerle oynatır.

## Veri ve lisanslar

| Kaynak | Kullanım | Lisans |
|---|---|---|
| Visible Human Project (kadın), ABD Ulusal Tıp Kütüphanesi | 738 baş kesiti (0,33 mm), tomografi | Courtesy of the U.S. National Library of Medicine. Kütüphane bu uygulamayı onaylamış değildir. |
| [BodyParts3D](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/) | Kafatası yüzeyi ve dişler | © The Database Center for Life Science, CC BY 4.0. Değişiklik: kesitlere oturtuldu, çene kapatıldı, alt yüz uzatıldı. |
| [BoneHub](https://github.com/BoneHub) visible-human-3d-models (Alavi, Asseln) ve Andreassen ve ark. 2023, *Scientific Data* 10:34 | Kafatasını oturturken hedef yüzey | CC BY 4.0 |
| [BrainChop](https://github.com/neuroneural/brainchop) | Beyin bölgelerinin ayrılması | MIT |
| [MediaPipe](https://github.com/google-ai-edge/mediapipe) | El ve yüz takibi, standart yüz ağı | Apache 2.0 (`kutuphane/LICENSE-mediapipe.txt`) |
| Archivo, Martian Mono | Yazı tipleri | OFL 1.1 (`yazi/`) |

## Bilinmesi gerekenler

- Görünen beyin kullanıcının değil, bağışçınındır. Tıbbi amaçla kullanılmaz.
- "MR görünümü" gerçek MR değildir, doku fotoğraflarından hesaplandı.
- Bağışçının üst dişleri yoktu, onlar modelden geliyor. Baş, standart yüz ölçüsüne göre ölçeklendi.
- Bölge sınırları otomatik ayrıldı, yaklaşıktır.
- Claude'un telefon uygulamasında kamera çalışmaz; sayfa Safari ya da Chrome'da açılmalı.
- El hareketleri örnek videodaki gerçek ellerle ayarlandı. Benzetilmiş kamerayla hem Chromium'da hem WebKit'te (Safari'nin motoru, Linux sürümü) denendi; gerçek bir kamera ya da telefonla henüz denenmedi.
- Safari ailesinde (iPhone'daki bütün tarayıcılar) kareler takip işçisine `ImageBitmap` yerine ham piksel olarak gider, eski Safari'de takip ana iş parçacığında çalışır; orada çizim biraz daha az akıcıdır.
