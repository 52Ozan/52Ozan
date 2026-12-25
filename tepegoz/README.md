# Tepegöz

Dönen bir kara deliğin ve içine düşüşün kısa filmi. Işık bükülmesi, gölge, Doppler parlaması ve ufkun içi elle çizilmedi;
Kerr denklemlerinden hesaplandı. Render'ı Blender 5.3 yapıyor.

Özgün bir tasarımdır: adı Dede Korkut'un tek gözlü devinden, sondanın adı **Basat** onu yenen kahramandan gelir.
Herhangi bir filmin sahnesini, gemisini ya da karakterini kopyalamaz.

## Blender'da açmak

**Kolay yol:** `tasinabilir/tepegoz-tasinabilir.blend` — eklenti ve derleme istemez. `tasinabilir/gok.exr` aynı klasörde kalsın.
Cycles seçili, *Open Shading Language* açık, aygıt **CPU** (NVIDIA kartta OptiX de olur). Kamerayı istediğin yere götür, F12.
Ayarlar `Tepegöz` nesnesinin malzemesindeki **Script** düğümünde. Kamera uzak ve durağan varsayılır; ufka giriş için ana motor gerekir.

**Filmin kendi motoru:** `tepegoz_eklenti.py` Blender'a "Tepegöz (Kerr)" adlı bir render motoru ekler. AVX-512'li Linux'ta
`motor/derle.sh` ile derlenir (ISPC ve g++ ister; başka işlemci için `HEDEF=avx2-i32x8`).
`tepegoz.blend` filmin sahnesidir: 1704 kare, dört kamera hareketi ve ufuktan geçen düşüş. İçindeki **Basat** sahnesi (sonda)
ana motor olmadan da, düz Cycles ile açılır.

## Baştan üretmek

```
python3 motor/gokyuzu.py stars.14.json motor/gok.npz        # d3-celestial (npm) yıldız kataloğu
python3 motor/hazirla.py motor/libkerr.so motor/gok.npz motor/kareler.npz
blender -b --python sahne.py -- tepegoz.blend
blender -b --python render.py -- ham   tepegoz.blend kareler    # Kerr, HDR
blender -b --python render.py -- basat tepegoz.blend kareler    # sonda, Cycles
blender -b --python render.py -- son   tepegoz.blend kareler    # parıltı ve renk
python3 ses.py motor/kareler.npz ses.wav && python3 montaj.py kareler/son ses.wav Inter.woff2 DejaVuSansMono.woff2 tepegoz.mp4
```

`motor/test_fizik.py` sonuçları bilinen formüllerle karşılaştırır (gölge boyutu, düşüş süresi, gözlemci çerçevesi).

## Gerçek olan ve olmayan

Gerçek: Kerr uzay-zamanı (dönme 0,9), ışığın ve düşen kameranın yolu, ışık sapması, gecikmesi, Doppler ve kütleçekimsel kayma,
yıldızların merceklenmesi ve ekrandaki geri sayım (100 milyon Güneş kütlesi için düşenin kendi saati).

Sanatsal tercih: diskin türbülansı akışkan simülasyonu değil, Kepler hızıyla dönen gürültüdür. Soğuk gaz kızıla boyandı,
parlaklık farkları sıkıştırıldı (gerçekte `g⁴`, burada `g³`), kameranın pozlaması ve beyaz dengesi otomatik. Jet temsilîdir.
Sondaki parlama iç ufuktaki sonsuz maviye kaymaya göndermedir; orada gerçekte ne olduğunu kimse bilmiyor.

## Kaynaklar

Yıldızlar: [d3-celestial](https://github.com/ofrohn/d3-celestial) (BSD-3), Hipparcos/Tycho verisi. Sönük yıldızlar, gaz bulutları, model, ses ve müzik bu klasördeki kodla üretildi.
