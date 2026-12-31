# Işık Telleri

Kameranın önünde ellerle çalınan bir çalgı. İki elinle havada bir şey tutar gibi yapınca arada ışıklı bir tel gerilir.
Telin boyu notasını belirler, parmağın telin üstünden hızlıca geçince çalar.

## Çalıştırma

```
cd isik-telleri
npm start
```

Sonra tarayıcıda <http://localhost:8000> adresini aç. Kamera yalnızca `localhost` ya da `https` adreslerinde açılır.
Kurulacak bir paket yok; `npm start` Python'un kendi dosya sunucusunu kullanır.

## Çalma

| Ne yapmak istiyorsun | Kamerayla | Kamerasız |
| --- | --- | --- |
| Yeni tel | İki elde başparmak ile işaret parmağını birleştir, ellerini ayır, parmaklarını aç | Boş bir yere bas ve sürükle; telefonda iki parmakla dokunup ayır |
| Çalma | Parmağını telin üstünden hızlıca geçir | İmleci ya da parmağını telin üstünden geçir |
| Notayı değiştirme | Telin ucundan tutup çek | Telin ucunu sürükle |
| Taşıma | Telin ortasını tutup kısa süre bekle, sonra taşı | Telin ortasını sürükle |
| Silme | Telin iki ucunu birleştir | Aynı |

Yalnız işaret parmağını uzatırsan avuca kıvrılmış öteki parmaklar tellere değse de çalmaz.

Klavye: `1`–`9` telleri çalar, `Z` geri alır, `C` temizler, `A` ayarları açar, `H` düğmeleri gizler.

Ayarlarda hazır tel takımları, dört tını (tel, bağlama, piyano, kristal), oktav, dizi ve kök, nota adları
(C D E ya da Do Re Mi) ve kamera görüntüsünün parlaklığı var. Teller ve ayarlar bu tarayıcıda saklanır.

## Nasıl çalışır

- `js/takip.js`, `js/takip-isci.js`: MediaPipe el takibi, ayrı iş parçacığında ve tümüyle cihazda. Kamera görüntüsü dışarı gönderilmez.
- `js/teller.js`: tel kurma, akort, çalma ve silme kuralları. Ekrandan bağımsızdır, testleri `npm test` ile çalışır.
- `js/cizim.js`, `js/efekt.js`: WebGL2 ışık çizimi; WebGL2 yoksa sade 2B çizim.
- `js/ses.js`, `js/tini.js`: ses kayıttan gelmez, her nota hesaplanarak üretilir.
- `js/ana.js`: ekranlar, kamera, dokunma, ayarlar.

`isik-telleri-klip.mp4` kısa tanıtım klibidir: görüntü ve ses uygulamanın kendisinden, eller bilgisayar çizimi, ezgi geleneksel "Auld Lang Syne".

## Lisanslar

`kutuphane/` içindeki MediaPipe Tasks Vision ve el modeli Apache-2.0, `yazi/` içindeki Newsreader yazı tipi SIL OFL 1.1 lisanslıdır.
Lisans metinleri kendi klasörlerinde.
