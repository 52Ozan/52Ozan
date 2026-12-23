# Hangimiz

İki kara deliğin karşılaşması: biri insan (kehribar), biri makine (mavi). 82 saniye. *Tekillik*'in devamı
değil, kardeşi. Görüntünün ve sesin tamamı kodla üretilir.

`./yap.sh` filmi sıfırdan üretir (4 çekirdekte 1080p60 yaklaşık 40-45 dakika, `./yap.sh 10` hızlı deneme).

## Nasıl çalışıyor

- **Işık:** Her ışın iki kütlenin çekiminde bükülerek izlenir. Tek delik için Schwarzschild yörüngesi, iki
  delik için ikisinin toplamı kullanılır; ikincisi yaklaşıktır, tam genel görelilik çözümü değildir.
- **Halka:** Mavi delik kehribarın tam arkasından geçerken ışığı bir Einstein halkasına dönüşür. Ayrıca
  çizilmez, ışın izlemenin sonucudur.
- **Yörünge:** Yörünge hızı `kalan süre^-0.8` ile artar. Fizikteki üs -3/8'dir, dramatik etki için dikleştirildi.
- **Sarmal kollar:** Gaz dışarı sabit hızla akar, bu yüzden sarmalın her halkası geçmiş bir turun kaydıdır.
- **Tempo:** Notalar yörünge fazına bağlıdır, delikler hızlandıkça müzik de hızlanır.
- **Birleşme sesi:** Kütleçekim dalgası cıvıltısının gerçek biçimi, `f ~ kalan süre^(-3/8)`.
- **ben / sen:** İki kelime yalnızca ilk harfte ayrılır. Her yarım turda yer değiştirir, sonunda üst üste biner.

## Dosyalar

`prep.py` metin maskeleri · `audio.py` ses · `render.cpp` görüntü
