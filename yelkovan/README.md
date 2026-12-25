# Yelkovan: Olay Ufkuna Düşüş

Bir mekiğin dönen bir kara deliğe girişini anlatan, bütünüyle kodla üretilmiş kısa film (2 dk 11 sn, 1920x804, 24 kare/sn).
Gemi, kask ve huni Blender'da kodla modellendi. Kara deliğin kendisi hazır bir efekt değil: her ışının yolu
Einstein denklemleriyle hesaplanıyor. Müzik ve sesler de kodla sentezlendi.

## Ne nerede

| Klasör | İçerik |
| --- | --- |
| `motor/` | **Zifir**, kara delik render motoru (C++, AVX-512, OpenMP) ve Python arayüzü |
| `motor/gokyuzu.py` | Samanyolu haritası: yıldız bulutları, toz şeritleri, bulutsular (fotoğraf değil, üretim) |
| `blender/gemi.py` | **Yelkovan** mekiği: gövde, kanatlar, ısı karoları, motorlar, kokpit |
| `blender/kask.py` | Pilotun kaskı ve kabin; vizörde kara deliğin yansıması |
| `blender/cekimler.py` | On iki çekimin kamerası, geminin yolu, ışığı ve zamanı |
| `blender/cek.py` | Kareleri üretir: arka plan Zifir'le, gemi Cycles'la aynı kameradan |
| `blender/zifir_eklenti.py` | Zifir'i Blender'ın render motoru listesine ekleyen eklenti |
| `blender/blend_yap.py` | Elle açılıp incelenebilen `.blend` dosyasını üretir |
| `blender/arayuz_dene.py` | Dosyayı ve eklentiyi Blender arayüzünde açıp dener, ekran görüntüsü alır |
| `kurgu/birlestir.py` | Katmanları birleştirir: titreme giderme, seyrek çekilen kokpit karelerinin arasını doldurma, deklanşör bulanıklığı, mercek ışıması, renk, yazılar, gren |
| `kurgu/ses.py` | Müzik ve ses efektlerinin sentezi |
| `kurgu/film.py` | Kareleri ve sesi filme çevirir |

## Çalıştırma

```sh
./yap.sh taslak     # küçük, hızlı taslak
./yap.sh film       # tam film (4 çekirdekte saatler sürer, yarıda kalırsa kaldığı yerden sürer)
./yap.sh blend      # Yelkovan.blend
```

Gerekenler: Linux, AVX-512 destekli işlemci, g++, ffmpeg, Blender 5.3 ve Python 3 (numpy, scipy, opencv-python,
soundfile, pillow, opencolorio). Blender'ın yeri `BLENDER` değişkeniyle verilir (varsayılan `/opt/blender/blender`).

## Eklenti

Motor derlendikten sonra Blender'da *Preferences > Add-ons > Install from Disk* ile `blender/zifir_eklenti.py` seçilir ve
eklentinin ayarlarında `motor` klasörü gösterilir. Render motoru listesinde **Zifir (kara delik)** belirir. Kamera ve
animasyon Blender'dan gelir; diskin, ızgaranın ve gökyüzünün ayarları render sekmesindeki Zifir panelindedir.
*Sahneyi kara delikle aydınlat* düğmesi, seçili nesnenin durduğu yerden 360 derecelik bir ışık haritası hesaplar;
Cycles ve Eevee sahneyi bu ışıkla aydınlatır.

## Gerçek olan, sinema için değiştirilen

Hesaplanan:

- Kerr metriği (dönme 0,90) içinde ışığın geodezikleri; kamera gözlemcinin kendi çerçevesinden bakar (asılı duran, ufkun içindeyse düşen).
- Açılışta delik galaksi merkezinin önüne geçince Samanyolu'nun ikiye bölünüp tam bir halkaya (Einstein halkası) bükülmesi.
- Diskin üst ve alt yüzünün deliğin arkasından bükülüp görünmesi, iç içe geçen ışık halkaları, gölgenin yamuk biçimi.
- Doppler ve kütleçekimsel kayma: yaklaşan taraf parlak ve mavi, uzaklaşan taraf sönük ve kırmızı.
- Uzay-zaman hunisinin derinliği: her noktada zamanın yavaşlama oranının logaritması.
- Ufka yaklaşan geminin dışarıdan görünüşü: ışığı üstel olarak kızarır, seyir çakarlarının arası açılır, gemi ufku hiç geçmez.
- Ufkun hemen dışında duran göz için evrenin tepede küçücük bir daireye sıkışması.

Sinema için değiştirilen:

- Gemi deliğe göre çok büyük çizildi. Gerçekte bu manzaranın yanında görünmez kalırdı.
- Diskin parlaması yumuşatıldı (gerçek oran, uzaklaşan tarafı neredeyse karartırdı); gövdeye düşen ışık pozlama için artırıldı.
- Diskin sıcaklığı ve dokusu seçildi; gaz akışının simülasyonu değildir.
- Çekim içindeki zaman akışı ve kamera hareketleri anlatıma göre ayarlandı.
- Kokpit ve vizör çekimlerinde karelerin bir kısmı render edildi; aradakiler komşularından optik akışla kuruldu.
- Ufkun içindeki görüntü, dönen boş kara delik çözümüne dayanır; iç ufkun yakınında gerçekte ne olduğu bilinmiyor.

## Özgünlük

Gemi, isimler, öykü, yazılar ve müzik bu film için yapıldı; başka bir filmin modeli, karesi ya da müziği kullanılmadı.
Yazı tipi Jost, SIL Open Font License ile dağıtılır (`kurgu/font/LICENSE-Jost.txt`).
