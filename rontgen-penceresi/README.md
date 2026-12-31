# Röntgen Penceresi

Kameranın önünde baş ve işaret parmağını birleştirip havada bir pencere çizersin. Pencerenin arkasına giren
yüz kafatasıyla, el kemikleriyle görünür. Kafatası başınla döner, ağzını açınca çenesi açılır; parmak
kemikleri parmaklarınla bükülür.

Her şey tarayıcıda, cihazın kendisinde çalışır; kamera görüntüsü hiçbir yere gönderilmez. Kemikler hazır bir
anatomi modelidir, tıbbi görüntü değildir.

## Çalıştırma

```bash
npm start        # http://localhost:8000
npm test
```

Kamera yalnız `https` ya da `localhost` adresinde açılır. Derleme adımı ve indirilecek paket yoktur.

## Kullanım

| Ne | Elle | Fareyle, parmakla | Tuş |
| --- | --- | --- | --- |
| Pencere aç | Boş yerde kıstır, sürükle, aç | Boş yerden sürükle | |
| Taşı | İçinde kıstırıp sürükle | İçinden sürükle | |
| Boyunu değiştir | İki elle birden tut | Köşesinden çek | |
| Sil | Ekranın dışına at | Ekranın dışına at | `C` hepsini siler |
| Görünüm: Röntgen, Film, Negatif | | Alt çubuk | `G` |
| Video, fotoğraf | | Alt çubuk | `R`, `F` |
| Ses, tam ekran, kamera, yardım | | Alt çubuk | `S`, `T`, `K`, `?` |

## Nasıl çalışıyor

- `js/takip.js`, `js/takip-isci.js`: MediaPipe el ve yüz takibi, iki ayrı işçide yan yana. Ham noktalar burada
  kimlikli, süzülmüş ellere ve kıstırma hareketine dönüşür.
- `js/pencere.js`: pencerelerin geometrisi. El, fare ve dokunma aynı üç işle gelir: başla, sürdür, bitir.
- `js/iskelet.js`: kemikleri kişiye oturtan hesaplar. Kafatası, ağız kapalıyken düz bakılan ilk saniyelerde yüzün
  oranlarına uydurulur; çene ekleminden döner ve öne kayar. Elde her kemik kendi eklemlerine göre yerleşir.
- `js/kemik.js`, `js/cizim.js`: modelin çizime hazırlanması ve WebGL2 çizimi. Yüzeyler bakışa yandan geldikçe
  parlar ve üst üste toplanır.
- `js/isaret.js`: çerçeve, ölçü paneli, yüz işaretleri, kıstırma imleci.
- `js/kayit.js`, `js/ses.js`: video ve fotoğraf; arayüz sesleri (hepsi kodla üretilir).
- `js/ornek.js`, `ornek/`: kamerasız deneme. Videodaki kişi bilgisayar çizimidir; el ve yüz noktaları önceden
  aynı takiple çıkarılmıştır.
- `js/ana.js`: ekranlar ve çizim döngüsü.

Ekranda hep takip edilen kare gösterilir; bu yüzden kemikler hızlı harekette de elden ve yüzden kaymaz.

## Sınırlar

- UZAKLIK, kameranın görüş açısı 75° varsayılarak hesaplanır; başka açıda sayı kayar, kemiklerin yeri değişmez.
- Aynı anda en çok iki el ve bir yüz izlenir.
- Claude'un telefon uygulamasının içinde kamera açılmaz; sayfa tarayıcıda açılmalıdır.

## Kaynaklar

- Kemik modeli: **BodyParts3D, © The Database Center for Life Science, CC BY 4.0**
  (<https://creativecommons.org/licenses/by/4.0/>). `@dagno/anatomy-model` paketindeki dosyalardan
  `araclar/kemik-yap.py` ile ayıklandı, hizalandı, hafifçe yumuşatıldı ve `model/kemikler.txt` dosyasına yazıldı.
  Kaynak zinciri ve bütün değişiklikler: `model/ATTRIBUTION.txt`.
- El ve yüz takibi: MediaPipe Tasks Vision 0.10.21, Apache 2.0 (`kutuphane/LICENSE-mediapipe.txt`).
- Örnek kayıttaki kişi: MakeHuman / MPFB modeli, CC0; Blender'da çizildi.
- Yazı tipleri: Big Shoulders Stencil, Martian Mono, Sofia Sans Semi Condensed; SIL Open Font License
  (`yazi/LICENSE-*.txt`).
