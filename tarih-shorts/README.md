# Tarih Shorts: Atatürk dönemi savaşları

Arşiv fotoğraflarıyla belgesel tarzında, dikey (1080x1920, 30 fps) YouTube Shorts videoları.
Hazır videolar `final/` klasöründe:

| Video | Süre | Konu |
|---|---|---|
| Onu Bir Cep Saati Kurtardı | 36 sn | Çanakkale, Conkbayırı, 10 Ağustos 1915 |
| 22 Gün 22 Gece Sakarya | 43 sn | Sakarya Meydan Muharebesi, 1921 |
| Herkes Onu Çay Davetinde Sanıyordu | 36 sn | Büyük Taarruz, 1922 |
| Cephaneniz Yoksa Süngünüz Var | 42 sn | Çanakkale, Arıburnu/Conkbayırı, 25 Nisan 1915, 57. Alay |
| Kara Fatma | 40 sn | Fatma Seher Erden ve Kurtuluş Savaşı'nın kadınları |
| Milletin Makûs Talihi | 41 sn | İkinci İnönü, Metristepe telgrafı, 1921 |

## Yeniden üretmek

```bash
python3 make.py saat stills      # çekim ortalarından önizleme kareleri (out/stills)
python3 make.py saat full        # ses + video (out/)
./finish.sh saat "Onu Bir Cep Saati Kurtardı"   # final/ : sıkıştırma + -14 LUFS ses
```
Video anahtarları: `saat`, `sakarya`, `taarruz`, `alay`, `fatma`, `inonu`.

- `engine.py`: Ken Burns kamera, sepya film görünümü, gren, çizik, vinyet, kelime kelime altyazı, damga, alıntı, flaş/sarsıntı.
- `music.py`: tamamen kodla sentezlenen sinematik müzik, top atışı, kalp atışı, saat tıkırtısı, at nalı ve film cızırtısı
  (cizgi-short kitinin ses yardımcılarını kullanır).
- `make.py`: videoların senaryosu, çekim planı ve ses efekti zamanlaması.

## Kaynaklar

Fotoğraflar (Wikimedia Commons; biri dışında hepsi kamu malı olarak işaretli):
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
- `img/a_boats` — [Troops row to the beach, 25 April 1915 (3462270214).jpg](https://commons.wikimedia.org/wiki/File:Troops_row_to_the_beach,_25_April_1915_(3462270214).jpg) (Wikimedia Commons, telif kısıtlaması bilinmiyor (AWM / Flickr Commons))
- `img/a_trench_wait` — [Ottoman soldiers waiting in trench.jpg](https://commons.wikimedia.org/wiki/File:Ottoman_soldiers_waiting_in_trench.jpg) (Wikimedia Commons, kamu malı)
- `img/a_observing` — [Ottoman soldiers observing.jpg](https://commons.wikimedia.org/wiki/File:Ottoman_soldiers_observing.jpg) (Wikimedia Commons, kamu malı)
- `img/a_turk_soldiers` — [Turk soldiers, Gallipoli LCCN2014700276.jpg](https://commons.wikimedia.org/wiki/File:Turk_soldiers,_Gallipoli_LCCN2014700276.jpg) (Wikimedia Commons, kamu malı)
- `img/a_assault` — [Assault of Ottoman soldiers.jpg](https://commons.wikimedia.org/wiki/File:Assault_of_Ottoman_soldiers.jpg) (Wikimedia Commons, kamu malı)
- `img/a_ridge` — [Ridge held by Ottoman soldiers.jpg](https://commons.wikimedia.org/wiki/File:Ridge_held_by_Ottoman_soldiers.jpg) (Wikimedia Commons, kamu malı)
- `img/a_trench_right` — [Ottoman soldiers in a trench of the Right-wing of the Sourthern Group.jpg](https://commons.wikimedia.org/wiki/File:Ottoman_soldiers_in_a_trench_of_the_Right-wing_of_the_Sourthern_Group.jpg) (Wikimedia Commons, kamu malı)
- `img/a_sunrise` — [Sunrise over Chunuk Bair 25 April 1915.jpg](https://commons.wikimedia.org/wiki/File:Sunrise_over_Chunuk_Bair_25_April_1915.jpg) (Wikimedia Commons, kamu malı)
- `img/k_fatma` — [Kara Fatma.jpg](https://commons.wikimedia.org/wiki/File:Kara_Fatma.jpg) (Wikimedia Commons, kamu malı)
- `img/k_fatma_group` — [Kara Fatma and her colleagues.jpg](https://commons.wikimedia.org/wiki/File:Kara_Fatma_and_her_colleagues.jpg) (Wikimedia Commons, kamu malı)
- `img/k_sivas` — [Sivas Congress September 1919.jpg](https://commons.wikimedia.org/wiki/File:Sivas_Congress_September_1919.jpg) (Wikimedia Commons, kamu malı)
- `img/k_sivas_committee` — [Mustapha Kemal Pasha & members of his Nationalist Committee, Sivas, 1919.jpg](https://commons.wikimedia.org/wiki/File:Mustapha_Kemal_Pasha_&_members_of_his_Nationalist_Committee,_Sivas,_1919.jpg) (Wikimedia Commons, kamu malı)
- `img/i_teftis` — [Kemal Paşa ve İsmet Paşa II. İnönü Muharebesi'nden sonra askerleri teftişte.png](https://commons.wikimedia.org/wiki/File:Kemal_Paşa_ve_İsmet_Paşa_II._İnönü_Muharebesi'nden_sonra_askerleri_teftişte.png) (Wikimedia Commons, kamu malı)
- `img/i_konusma` — [İsmet Paşa Mustafa Kemal Paşa ile konuşurken (1920).jpg](https://commons.wikimedia.org/wiki/File:İsmet_Paşa_Mustafa_Kemal_Paşa_ile_konuşurken_(1920).jpg) (Wikimedia Commons, kamu malı)
- `img/i_pasalar` — [Kemal ve İsmet paşalar.jpg](https://commons.wikimedia.org/wiki/File:Kemal_ve_İsmet_paşalar.jpg) (Wikimedia Commons, kamu malı)
- `img/i_greek_cav` — [Greek Cavalry Asia Minor 1921.jpg](https://commons.wikimedia.org/wiki/File:Greek_Cavalry_Asia_Minor_1921.jpg) (Wikimedia Commons, kamu malı)
- `img/i_greek_col` — [Eski-Séhir. Une filée du 3ime Corps d' Armée.jpg](https://commons.wikimedia.org/wiki/File:Eski-Séhir._Une_filée_du_3ime_Corps_d'_Armée.jpg) (Wikimedia Commons, kamu malı)
- `img/i_album39` — [Anadolu hediyesi - Mücahede-i Milliye zamanına ait albüm (page 39 cropp).jpg](https://commons.wikimedia.org/wiki/File:Anadolu_hediyesi_-_Mücahede-i_Milliye_zamanına_ait_albüm_(page_39_cropp).jpg) (Wikimedia Commons, kamu malı)
- `img/i_album6` — [Anadolu hediyesi - Mücahede-i Milliye zamanına ait albüm (page 6 crop).jpg](https://commons.wikimedia.org/wiki/File:Anadolu_hediyesi_-_Mücahede-i_Milliye_zamanına_ait_albüm_(page_6_crop).jpg) (Wikimedia Commons, kamu malı)

Fontlar: Oswald, Playfair Display, Courier Prime (Google Fonts, SIL Open Font License).
Cep saati ve telgraf görselleri kodla çizilmiştir (`engine.pocket_watch`, `engine.telegram`).
