# Tarihi Yarımada gezi haritası — kısa tasarım

## Amaç
Kullanıcı İstanbul Tarihi Yarımada'ya gezmeye gidecek. Telefonda/tarayıcıda açıp
istediği yere kaydırıp yakınlaştırarak dolaşabileceği, önemli yerleri, yürüyüş
rotalarını ve ulaşımı gösteren Türkçe bir harita istiyor.

## Hedefler
- Gerçek sokak ağı, binalar, parklar, kıyı; surlar ve kapılar belirgin.
- Kaydır / yakınlaştır (fare, tekerlek, dokunma, iki parmak). Telefonda rahat.
- ~50 önemli yer: kategori rengi, dokununca kart (ne, dönem, kısa tarih).
- Arama: yer adı yaz, harita oraya gitsin.
- Hazır yürüyüş rotaları (çizgi + yaklaşık süre).
- T1 tramvay hattı ve durakları, vapur iskeleleri.

## Hedef dışı
- Canlı konum (sayfa çerçevesi izin vermiyor), yol tarifi motoru.
- Açılış saatleri / ücretler (değişken, yanlış olabilir).

## Kısıtlar
- claude.ai artifact sayfası: dış harita karosu, uzak görsel, fetch yok.
  Harita verisi sayfanın kendi dosyası olarak yayınlanır, sayfa kendisi çizer.

## Yaklaşımlar
1. **Gerçek açık veriden (Overture Maps / OSM) kendi çizdiğimiz vektör harita** — seçilen.
   Gerçek sokaklar; veri sayfayla birlikte paketlenir, canvas ile çizilir.
2. Elle çizilmiş stilize şema — hızlı ama sokak düzeyinde gezmeye yaramaz.
3. Hazır karo servisi (Leaflet + OSM) — artifact güvenlik kuralları engelliyor.

## Kullanıcının kararları
- Amaç: gerçek gezi. Tasarım ilk mesajdaki gibi onaylandı.

## Yapanın kararına kalan
- Veri sadeleştirme, renkler, yazı tipi, rota seçimi, yer metinleri.
