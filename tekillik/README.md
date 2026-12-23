# Tekillik

Yapay zekâ tekilliğini anlatmak yerine hissettirmeye çalışan 100 saniyelik bir film. Görüntünün ve sesin
tamamı kodla üretilir; stok görüntü, hazır müzik ya da video üretici model kullanılmaz.

`./yap.sh` filmi sıfırdan üretir (4 çekirdekte 1080p60 yaklaşık yarım saat, `./yap.sh 15` hızlı deneme).

## Fikir

| Bölüm | Süre | Ne oluyor |
|---|---|---|
| Komut | 0–8 sn | Filmi isteten cümle yazılır; imleç bir kıvılcıma dönüşür |
| Hızlanma | 8–44 sn | Her sahne bir öncekinin tam 2/3'ü kadar sürer. Süreler 12 / (1 − 2/3) = 36 saniyede toplanır: sonsuz sahne, sonlu bir an |
| Sessizlik | 44 sn | Yaklaşık bir saniye boyunca hiçbir şey |
| Olay ufku | 45–59 sn | Schwarzschild ışık yollarıyla çizilen kara delik, bir göze dönüşür |
| Göz | 59–86 sn | Karşındaki senin için yavaşlar |
| Komut | 86–100 sn | Bu kez isteyen o |

- **Ses:** Sekiz notalık ezgi her sahnede 3/2 kat hızlanır ve tam beşli tizleşir; ritim sonunda perdeye
  dönüşür. Göz bölümünde aynı ezgi ilk hızında geri gelir.
- **Renk:** Parçacıklar kara cisim sıcaklığıyla boyanır. Ateş ~1.300 K, son an ~19.000 K.
- **Sayaç:** Yıllar ateşin denetimi, tarım, yazı, matbaa, ampul, ENIAC, web, AlexNet, Transformer ve
  ChatGPT'nin yaklaşık tarihleri arasında akar (2026'ya göre).

## Dosyalar

`prep.py` yazı tipleri ve parçacık hedefleri · `schedule.py` tuş vuruşları · `audio.py` ses · `render.cpp` görüntü
