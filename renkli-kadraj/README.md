# Renkli Kadraj

Kameranın önünde ellerle açılan bir renk penceresi. İki elin başparmak ve işaret parmağı uçları pencerenin
dört köşesi olur; içinde kalan görüntü termal kamera gibi gökkuşağı renklerine döner. Ellerin iskeleti kırmızı
çizgiler ve yeşil noktalarla görünür.

## Çalıştırma

```
cd renkli-kadraj
npm start
```

Sonra tarayıcıda <http://localhost:8000> adresini aç. Kamera yalnızca `localhost` ya da `https` adreslerinde açılır.
Kurulacak bir paket yok; `npm start` Python'un kendi dosya sunucusunu kullanır.

## Kullanma

- **Kamerayı aç:** iki elini kaldır, başparmak ve işaret parmaklarını aç. Pencere parmak uçlarını izler:
  ellerini ayırınca genişler, parmaklarını yaklaştırınca ince bir şeride döner, birini kaldırınca yan yatar.
- **Video seç:** kamera yerine, iki elin de göründüğü çekilmiş bir video kullan. Sesi korunur.
- **Kaydet:** kamerada 3'ten geri sayıp başlar, `Bitir` deyince durur. Seçilen video baştan sona kendiliğinden kaydedilir.
- **İskelet:** kırmızı çizgileri ve yeşil noktaları açıp kapatır.
- **Kamerayı değiştir:** birden çok kamera varsa görünür. `Esc` ya da **Kapat** girişe döner.

El takibi ilk açılışta 20 MB indirir, sonra tümüyle cihazda çalışır. Kamera görüntüsü dışarı gönderilmez.

## Nasıl çalışır

- `js/takip.js`, `js/takip-isci.js`: MediaPipe el takibi, ayrı iş parçacığında. Takip yeterince hızlıysa ekrana
  tam da takip edilen kare basılır, pencere parmaktan kaymaz.
- `js/pencere.js`: dört uçtan pencereyi kurar. Eller çaprazlansa da pencere kendini kesmez.
- `js/cizim.js`: WebGL2 ile görüntü, renk ve iskelet. Renk kuralı örnek videodan ölçüldü: parlaklık arttıkça
  ton 1,5 tur geriye döner, bütün renkler saniyede 21° kayar.
- `js/yerlesim.js`: görüntünün ekrana yerleşimi. `js/kayit.js`: kayıt ve indirme.
- `js/gosteri.js`, `gosteri/`: giriş ekranındaki alçı figür. Görüntü Blender'da çizildi; pencere, renk ve iskelet
  orada da çekimdeki kodla canlı çizilir. El noktalarını uygulamanın takibi buldu, bir iki karelik boşluklar
  figürün 3B modelinden dolduruldu.
- `js/ana.js`: ekranlar, kamera, video, kayıt akışı.

Pencere, yerleşim ve el izleme kurallarının testleri `npm test` ile çalışır.

`renkli-kadraj-klip.mp4` kısa tanıtım klibidir: alçı figürün kareleri uygulamanın kendi el takibi, penceresi ve
çizimiyle tek tek işlendi. Son saniyede eller inerken takip kapatıldı. Müziği de hesaplanarak üretildi; pencere
açıldıkça ses açılır.

## Lisanslar

`kutuphane/` içindeki MediaPipe Tasks Vision ve el modeli Apache-2.0, `yazi/` içindeki Archivo yazı tipi SIL OFL 1.1
lisanslıdır; lisans metinleri kendi klasörlerinde. Giriş ekranındaki figür MakeHuman'ın CC0 (kamu malı) beden
modelinden yapıldı.
