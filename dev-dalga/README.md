# Dev Dalga

Tarayıcıda oynanan, gerçek kuvvetlerle çalışan büyük dalga sörf oyunu. Kurulum yok: `index.html` dosyasını aç.

| | Klavye | Dokunma | Oyun kolu |
|---|---|---|---|
| Tırman / in | ← → | sola / sağa sürükle | sol çubuk |
| Çömel, hızlan | Boşluk | Çömel | A / RT |
| Yavaşla, tüpe gömül | ↓ | Yavaşla | B / LT |
| Kamera, durdur, yeniden, ses | C, P, R, M | düğmeler | Start |

- `js/wave.js`: dalga kesiti, ışık ve normal tabloları. Fizik ve görüntü aynı tabloyu okur.
- `js/ride.js`: sörf fiziği, puanlama, dalga ayarları (`SPOTS`), otomatik sörfçü.
- `js/shaders.js`: gökyüzü, su, köpük, püskürme, son işlem.
- `js/body.js`: sörfçü, tahta, jet ski; `js/audio.js`: sentezlenen ses; `js/main.js`: sahne ve arayüz.

Test: `node --test dev-dalga/test/*.test.js`
