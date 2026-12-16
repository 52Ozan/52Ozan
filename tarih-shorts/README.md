# Tarih Shorts: Atatürk dönemi savaşları

Arşiv fotoğraflarıyla belgesel tarzında, dikey (1080x1920, 30 fps) YouTube Shorts videoları.
Hazır videolar `final/` klasöründe:

| Video | Süre | Konu |
|---|---|---|
| Onu Bir Cep Saati Kurtardı | 36 sn | Çanakkale, Conkbayırı, 10 Ağustos 1915 |
| 22 Gün 22 Gece Sakarya | 43 sn | Sakarya Meydan Muharebesi, 1921 |
| Herkes Onu Çay Davetinde Sanıyordu | 36 sn | Büyük Taarruz, 1922 |

## Yeniden üretmek

```bash
python3 make.py saat stills      # çekim ortalarından önizleme kareleri (out/stills)
python3 make.py saat full        # ses + video (out/)
```
Sonra `final/` için sıkıştırma ve -14 LUFS ses normalizasyonu ffmpeg ile yapılır (bkz. commit geçmişi).

- `engine.py`: Ken Burns kamera, sepya film görünümü, gren, çizik, vinyet, kelime kelime altyazı, damga, alıntı, flaş/sarsıntı.
- `music.py`: tamamen kodla sentezlenen sinematik müzik, top atışı, kalp atışı, saat tıkırtısı, at nalı ve film cızırtısı
  (cizgi-short kitinin ses yardımcılarını kullanır).
- `make.py`: üç videonun senaryosu, çekim planı ve ses efekti zamanlaması.

## Kaynaklar

Fotoğraflar (hepsi Wikimedia Commons'ta kamu malı olarak işaretli):
- `img/g_mk_gallipoli` — [Mustafa Kemal in Gallipoli.jpg](https://commons.wikimedia.org/wiki/File:Mustafa_Kemal_in_Gallipoli.jpg) (Wikimedia Commons, kamu malı)
- `img/g_mk_1915` — [Mustafa Kemal, Gelibolu, Çanakkale’de, 16 Temmuz 1915.png](https://commons.wikimedia.org/wiki/File:Mustafa_Kemal,_Gelibolu,_Çanakkale’de,_16_Temmuz_1915.png) (Wikimedia Commons, kamu malı)
- `img/g_mk_during` — [Mustafa Kemal during the Gallipoli Campaign.jpg](https://commons.wikimedia.org/wiki/File:Mustafa_Kemal_during_the_Gallipoli_Campaign.jpg) (Wikimedia Commons, kamu malı)
- `img/g_trenches` — [Turkish trenches at Gallipoli.jpg](https://commons.wikimedia.org/wiki/File:Turkish_trenches_at_Gallipoli.jpg) (Wikimedia Commons, kamu malı)
- `img/g_commanders` — [Commanders of the Ottoman III Corps at the Gallipoli Front.jpg](https://commons.wikimedia.org/wiki/File:Commanders_of_the_Ottoman_III_Corps_at_the_Gallipoli_Front.jpg) (Wikimedia Commons, kamu malı)
- `img/g_firing_art` — [In the Firing Line, Anzac - Chunuk Bahr and Walker's Ridge in the background Art.IWMART267.jpg](https://commons.wikimedia.org/wiki/File:In_the_Firing_Line,_Anzac_-_Chunuk_Bahr_and_Walker's_Ridge_in_the_background_Art.IWMART267.jpg) (Wikimedia Commons, kamu malı)
- `img/g_explaining` — [Mustafa Kemal explaining the battlefield to a delegation of writers from Istanbul.jpg](https://commons.wikimedia.org/wiki/File:Mustafa_Kemal_explaining_the_battlefield_to_a_delegation_of_writers_from_Istanbul.jpg) (Wikimedia Commons, kamu malı)
- `img/s_departure` — [Atatürk Sakarya Muharebesi öncesinde cepheye hareket ederken, Ankara, 12 Ağustos 1921.png](https://commons.wikimedia.org/wiki/File:Atatürk_Sakarya_Muharebesi_öncesinde_cepheye_hareket_ederken,_Ankara,_12_Ağustos_1921.png) (Wikimedia Commons, kamu malı)
- `img/s_rest` — [Atatürk cephede istirahat ederken.jpg](https://commons.wikimedia.org/wiki/File:Atatürk_cephede_istirahat_ederken.jpg) (Wikimedia Commons, kamu malı)
- `img/s_map` — [Battle of Sangarios 1921.png](https://commons.wikimedia.org/wiki/File:Battle_of_Sangarios_1921.png) (Wikimedia Commons, kamu malı)
- `img/s_mk_salih` — [Mustafa Kemal & Salih.jpg](https://commons.wikimedia.org/wiki/File:Mustafa_Kemal_&_Salih.jpg) (Wikimedia Commons, kamu malı)
- `img/s_visit` — [Mustafa Kemal visit the front.jpg](https://commons.wikimedia.org/wiki/File:Mustafa_Kemal_visit_the_front.jpg) (Wikimedia Commons, kamu malı)
- `img/s_ammo` — [Kurtuluş savaşında mermi taşıyanlar.jpg](https://commons.wikimedia.org/wiki/File:Kurtuluş_savaşında_mermi_taşıyanlar.jpg) (Wikimedia Commons, kamu malı)
- `img/s_women` — ["Gazi Anadolu Kadınları".jpg](https://commons.wikimedia.org/wiki/File:"Gazi_Anadolu_Kadınları".jpg) (Wikimedia Commons, kamu malı)
- `img/s_greek_adv` — [GreekAdvancePolatli.jpg](https://commons.wikimedia.org/wiki/File:GreekAdvancePolatli.jpg) (Wikimedia Commons, kamu malı)
- `img/s_commanders` — [Commanders of the Turkish War of Independence.jpg](https://commons.wikimedia.org/wiki/File:Commanders_of_the_Turkish_War_of_Independence.jpg) (Wikimedia Commons, kamu malı)
- `img/b_kocatepe_v` — [Atatürk in Kocatepe before the start of the Great Offensive, August 30, 1922.jpg](https://commons.wikimedia.org/wiki/File:Atatürk_in_Kocatepe_before_the_start_of_the_Great_Offensive,_August_30,_1922.jpg) (Wikimedia Commons, kamu malı)
- `img/b_kocatepe` — [Kocatepe1922.jpg](https://commons.wikimedia.org/wiki/File:Kocatepe1922.jpg) (Wikimedia Commons, kamu malı)
- `img/b_kocatepe_png` — [Kocatepe, Afyonkarahisar, 26 Ağustos 1922.png](https://commons.wikimedia.org/wiki/File:Kocatepe,_Afyonkarahisar,_26_Ağustos_1922.png) (Wikimedia Commons, kamu malı)
- `img/b_kocatepe2` — [Atatürk Kocatepe'de.jpg](https://commons.wikimedia.org/wiki/File:Atatürk_Kocatepe'de.jpg) (Wikimedia Commons, kamu malı)
- `img/b_artillery` — [Turkish artillerymen before the Great Offensive.jpg](https://commons.wikimedia.org/wiki/File:Turkish_artillerymen_before_the_Great_Offensive.jpg) (Wikimedia Commons, kamu malı)
- `img/b_officers` — [Turkish officers before the Great Offensive.jpg](https://commons.wikimedia.org/wiki/File:Turkish_officers_before_the_Great_Offensive.jpg) (Wikimedia Commons, kamu malı)
- `img/b_infantry` — [Turkish infantry in trench.jpg](https://commons.wikimedia.org/wiki/File:Turkish_infantry_in_trench.jpg) (Wikimedia Commons, kamu malı)
- `img/b_bayonet` — [Turkish soldiers & bayonet.jpg](https://commons.wikimedia.org/wiki/File:Turkish_soldiers_&_bayonet.jpg) (Wikimedia Commons, kamu malı)
- `img/b_aksehir` — [Akshehir Station before the Great Offensive.jpg](https://commons.wikimedia.org/wiki/File:Akshehir_Station_before_the_Great_Offensive.jpg) (Wikimedia Commons, kamu malı)
- `img/b_izmir_cav` — [Türk süvari birliklerinin İzmire girişi.jpg](https://commons.wikimedia.org/wiki/File:Türk_süvari_birliklerinin_İzmire_girişi.jpg) (Wikimedia Commons, kamu malı)
- `img/b_cavcorps` — [Turkish V Cavalry Corps.jpg](https://commons.wikimedia.org/wiki/File:Turkish_V_Cavalry_Corps.jpg) (Wikimedia Commons, kamu malı)
- `img/b_target` — [Atatürk in target practice, 1922.jpg](https://commons.wikimedia.org/wiki/File:Atatürk_in_target_practice,_1922.jpg) (Wikimedia Commons, kamu malı)
Fontlar: Oswald, Playfair Display, Courier Prime (Google Fonts, SIL Open Font License).
Cep saati görseli kodla çizilmiştir (`engine.pocket_watch`).
