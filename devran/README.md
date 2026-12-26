# DEVRAN

Halka biçimli bir uzay gemisinin dönen bir kara deliğe girişini anlatan, 3 dakika 26 saniyelik kısa film.
Görüntünün, müziğin ve seslerin tamamı bu klasördeki kodla üretilir. Hazır video, stok görüntü ya da yapay zekâ görseli yoktur.

Bitmiş film: [`devran.mp4`](devran.mp4) (1920×804, 24 kare/sn, 83 MB)

*"Her şey döner. Dönen her şeyin ortasında bir karanlık vardır."*

![Açılış](gorseller/01_kara_delik.jpg)

## Hikâye

DEVRAN, içinde bahçeleri olan dev bir halkadır; döndükçe içindekilerin ayağı yere basar. Yedi yıl boyunca bir kara deliğe doğru
düşer. İçeride domates ekilir, çay demlenir, çocuklar olur. Sonra ufuk gelir. Dışarıdan bakan biri için gemi hiç düşmez: ufkun
kıyısında donar, kızarır, söner.

| Çekim | Süre | Ne görülür |
|---|---|---|
| a | 0:00 | Karanlıkta bir çizgi; çizgi bir göze dönüşür, başlık gölgenin içine oturur |
| b, c | 0:18 | Pencerelerin ardında hayat: çay içen nine ve dede, el sallayan çocuklar. Kamera yarım tur döner, geminin adı düzelir, delik gövdenin ufkundan doğar |
| d | 0:46 | Dev deliğin önünde minicik gemi |
| e | 0:56 | Tavan camının altında bahçe: domatesler, çay sofrası, seksek oynayan çocuk |
| f | 1:06 | Diskin üstünde alçak uçuş |
| g | 1:18 | Annenin notu, nazar boncuğu, içinde deliği baş aşağı gösteren çay damlası; gemi saati saniyeleri, dışarının takvimi günleri sayar |
| h | 1:32 | Uzayın bir nehir gibi deliğe akışı; gemi tam arkaya geçince görüntüsü Einstein halkasına açılır |
| i, j | 1:56 | Gelgit: zırh kopar, ip gerilir, damla uzar |
| k | 2:22 | Motorlar susar, düşüş |
| l | 2:38 | Geriye bakış: bütün evren bir çembere, sonra bir noktaya sığar |
| m | 2:56 | Dışarıdan: gemi ufukta donar ve kızararak söner |
| n | 3:12 | Göz kapanır |

## Nasıl yapıldı

**Kara delik.** `motor/motor.cpp` dönen (Kerr) bir kara deliğin çevresinde ışığın gerçek yolunu piksel piksel hesaplar.
Diskin üstten ve alttan görünen kemerleri, ince ışık halkası ve gölgenin yassı kenarı elle çizilmedi; denklemlerden kendiliğinden çıkar.
Disk hacimlidir: gaz bulutları hesaplanır, kendi ışığını verir ve birbirini gölgeler.

**Uzay-zamanın bükülmesi.** "Uzay nehri" çekimindeki çizgiler, serbest düşen uzayın kara deliğe akış hızını gösterir. Geminin
kendisi de aynı bükük uzayda izlenir; deliğin arkasına geçince görüntüsünün çembere açılması bu yüzden gerçektir.

**Gemi.** `blender/gemi.py` gemiyi Blender 5.3 içinde sıfırdan kurar: altı yaşam bloğu, zırh levhaları, borular, motorlar, köprü ve
gözlem kubbesi. `blender/yakin.py` gövdenin yakından görülen yüzünü (ince plakalar, cıvatalar, kapaklar) ve pencerelerin ardındaki odaları,
`blender/bahce.py` tavan camının altındaki bahçeyi, `blender/kabin.py` kubbenin içini kurar. Cycles ile render edilir; ışığı, o anda geminin
bulunduğu yerden görünen kara delik gökyüzünden gelir.

![Pencereler](gorseller/12_pencerede_hayat.jpg)

**İnsanlar.** `blender/beden.py` anatomik bir gövde ağını yaşa, boya ve kiloya göre biçimlendirir, duruş verir, giydirir, saçını tel tel çıkarır.
Pencerelerdeki aile ile bahçedeki aile aynı kişilerdir. Bahçede sepetiyle yürüyen kız, uçak olup koşan çocuk ve seksek oynayan kız gerçekten
adım atar: `blender/yuru.py` basan ayağı yerde tutar, dizi ona göre büker; `kurgu/canli.py` onları gölgeleriyle bahçeye yerleştirir.

**Kurgu.** `kurgu/birlestir.py` gökyüzünü, gemiyi, alevleri ve kopan parçaları birleştirir, renkleri film eğrisinden geçirir, anlatımı yazar.
Her karenin tamamı yeniden hesaplanmaz: aradaki kareler geminin bilinen hareketiyle ve optik akışla kurulur (`kurgu/ara.py`).
Kabinde her pikselin gerçek yeri ışın izlenerek bulunur ve rengi en yakın iki kareden alınır; boncuk, ip, damlacıklar ve uçan not
kendi hareketleriyle taşınır (`blender/kabin_yol.py`). Alarmın yanıp sönmesi siren sesine göre verilir.

![Gelgit](gorseller/17_parcalaniyor.jpg)

**Ses.** `kurgu/muzik.py` müziği notalarıyla yazar (yaylılar, koro, arp, nefesliler), ney ve bütün efektler `kurgu/ses.py` içinde sentezlenir.

### Bilimden nerede ayrıldım

- Gerçekte diskin deliğe doğru dönen yanı çok daha parlak ve mavi görünür. Bu fark filmde bilerek azaltıldı.
- Renkler gerçek sıcaklığa göre değil, göze göre seçildi. Gerçek bir disk çok daha parlak olurdu.
- Düşüş sahnelerinde bakış açısı, delikten sabit uzaklıkta duran bir gözlemcininkine yakındır; ufkun içi siyah bırakıldı.
- Gelgitin gemiyi germesi, görülebilsin diye abartıldı.

## Yeniden üretmek

Gerekenler: Python 3.13 (`bpy` 5.3, numpy, scipy, numba, opencv, soundfile, mido, pyloudnorm), g++, Embree, ffmpeg, fluidsynth.
Film, dört çekirdekli ve ekran kartsız bir makinede, kodun yazılması dahil yaklaşık 9 saatte bitti.

```bash
sh motor/derle.sh                                                  # ışın izleyiciyi derler
cd blender
python cek.py a,b,c --katman arka --olcek .8333 --cikti ../kare     # gökyüzü
python cek.py b,c --katman gemi --cikti ../kare_gemi                # gemi
python kabin_cek.py g j --cikti ../kare_gemi                        # kabin
python yama.py m,d --cikti ../kare                                  # uzaktaki küçük gemi, tam çözünürlükte
ANNY=anny-0.6.2-py3-none-any.whl python yuru.py --cikti ../kare_gemi_e   # bahçede yürüyen, koşan, seksek oynayanlar
cd ../kurgu
python canli.py ../kare_gemi ../kare_gemi_e                          # bahçe karelerini onlara hazırlar
python muzik.py ../ses && python ses.py ../ses ../ses/karisim.wav
OMP_NUM_THREADS=1 python birlestir.py a,b,c --arka ../kare --gemi ../kare_gemi --cikti ../film --faz 0/4   # dört işlemle: 0/4 .. 3/4
python film.py ../film ../ses/karisim.wav ../devran.mp4 --parca ../parca --crf 23.4 --hiz faster
```

Çekim listesi ve kamera hareketleri: `blender/cekimler.py`.

## Kaynaklar ve lisanslar

- Kerr uzayında ışın izleme için yöntem: James, von Tunzelmann, Franklin, Thorne (2015), *Gravitational lensing by spinning black holes*.
- Uzayın nehir benzetmesi: Hamilton ve Lisle (2008), *The river model of black holes*.
- Orkestra sesleri: MuseScore General ses bankası (MIT). Yazı tipleri: EB Garamond, Montserrat ve Caveat (SIL Open Font License).
- İnsan gövde ağı, yaş hedefleri ve iskelet ağırlıkları: MakeHuman (CC0), `anny` 0.6.2 paketinden (Apache 2.0). Kurulmuş hâli `blender/veri/insanlar.npz`.
- Gemi, hikâye, çekimler ve müzik özgündür.
