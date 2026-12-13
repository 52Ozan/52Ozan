# İstanbul haritası: raylı sistem hatları — kısa tasarım

## Amaç
Kullanıcı (seçenek A): metro, tramvay, füniküler, Marmaray ve B1 hatları haritada görünsün; bir hat
seçilince öne çıksın ve istasyonları sırayla listelensin. Yolculuk planlayıcısı yok (seçenek B reddedildi).

## Hedefler
- Hatlar kendi (resmîye yakın) renkleriyle; yer altı kısmı kesikli ve ince, yer üstü düz ve kalın.
- İnşaattaki hatlar (veride class=unknown) gösterilmez.
- "Hatlar" sekmesi: türlerine göre gruplu liste → hat kartı (ad, istasyonlar sırayla, haritada göster/kapat).
- Seçili hat öne çıkar, diğerleri soluklaşır; istasyon kartında hat rozetlerine dokununca hat açılır.
- Aramada hatlar da çıkar ("m2", "marmaray").
- İstasyon işaretleri ilk hattın rengini alır. "Ulaşım" çipi hatları ve işaretleri birlikte gizler.

## Hedef dışı
Aktarma/süre hesabı, sefer saatleri, harita alanı dışındaki istasyonlar (hatlar alan sınırında kesilir).

## Yaklaşımlar
1. **Veriden hat geometrisi (seçilen):** adı hat kodu taşıyan raylı parçalar; adsız parçalar uç noktadan
   komşu adlı parçaya bağlanır; tünel aralıkları ayrı çizilir.
2. İstasyonları düz çizgiyle birleştirmek — basit ama hatların gerçek güzergâhını göstermez.

## Yapanın kararına kalan
Renkler (resmîye yakın, birebir garantisiz), hat adlarının temizlenmesi, çizgi kalınlıkları.
