# Araban seninle konuşuyor — 4 arıza, 4 çözüm

Dikey (1080x1920, 30 fps), yaklaşık 44 saniyelik çizgi film Reels. Görüntünün, müziğin ve efektlerin tamamı kodla üretildi.

- `araba-sorunlari.mp4`: bitmiş video
- `script.txt`: okunan metin
- `story.js`, `car.js`: çekimler ve yüzü olan araba
- `sound.json`, `work/sfx_araba.py`: ses planı ve araba efektleri
- `work/voice.wav`: bitmiş seslendirme (Supertonic 3, M4 sesi, yapay ses); `work/words.json`: kelime zamanlaması
- `work/take.py`, `work/voice.py`: seslendirmeyi üreten betikler

## Yeniden üretme

1. `cizgi-short` kitiyle yeni proje kur (`new_project.py`), bu klasördeki dosyaları üstüne kopyala.
2. `work/sfx_araba.py` içeriğini `tools/audio.py` dosyasında `_sfx_cache = {}` satırının altına ekle.
3. Seslendirmeyi değiştirmek istersen: `pip install supertonic faster-whisper scipy`, sonra `python work/take.py a b c d e f` ve `python work/voice.py`. Mevcut sesle bu adım gerekmez.
4. `python work/gensound.py && python tools/audio.py .`
5. `node work/render.mjs frames all 4 1`, sonra `python tools/finish.py . araba-sorunlari`

Animasyon kiti: cizgi-short, Burak Özer (@burakozerweb).
