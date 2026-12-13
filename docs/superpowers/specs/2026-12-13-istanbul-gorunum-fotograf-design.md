# İstanbul haritası: yeni görünüm, fotoğraflar, düzeltmeler — kısa tasarım

## Amaç
Kullanıcı: "sorunları ortadan kaldır, haritayı Apple Maps'teki gibi daha güzel yap, işaretli yerlere
tıklayınca gerçek resimler ve bilgiler çıksın". Onaylanan tasarım aşağıda. Kapsam: İstanbul haritası
(Tarihi Yarımada sayfası değişmez).

## Hedefler
- Fotoğraf: her yer için Wikimedia Commons'tan temsil fotoğrafı (kategori sayfa görseli), küçültülüp
  sayfanın kendi dosyası olarak; altında yazar ve lisans. Listede küçük önizleme.
- Bilgi: kartta Dönem, Mimar/Yaptıran, Bugün, Bölge satırları; "Vikipedi'de oku", Apple ve Google
  Haritalar'da yol tarifi bağlantıları. Vikipedi metni çekilemiyor (erişim yok).
- Görünüm: Apple Haritalar'ın sade havasından esinlenen özgün stil — yumuşak renkler, yakında 3B
  binalar, kategori simgeli yuvarlak işaretler, buzlu cam paneller, kartta büyük fotoğraf. Apple'ın
  simge ya da varlıkları kullanılmaz.
- Düzeltmeler: hatlar ve istasyonlar uçtan uca (alan dışı dahil); istasyon türüne göre hat eşleme
  (metro/füniküler/tramvay) ve daha dar mesafe; M2 kolu doğru yerde; tahmini 7 konum doğrulanır,
  çıkarılan 2 yer bulunursa geri eklenir; hat renkleri resmî simgelerden alınabilirse alınır.

## Kısıtlar
Artifact CSP: uzak görsel yüklenemez → görseller artifact dosyası. Commons hız sınırı → yavaş,
yeniden denemeli indirme; bazı yerlerde fotoğraf eksik kalabilir.

## Yaklaşımlar
1. Commons kategori görselleri, dosya olarak gömülü (seçilen).
2. Görselleri data: URI olarak gömmek — dosya başına yüzlerce data URI sınırı ve dev HTML; elendi.
3. Fotoğrafsız — isteği karşılamıyor.
