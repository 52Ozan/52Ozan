"""Curated places for the Barcelona map (MAP_CITY=barcelona). Same shapes as london_places.py; texts in
Turkish. Coordinates are checked against named Overture features by city_build_places.py (the lookup
text is the last field; "b:" = buildings only; "" = keep the given point)."""

CATS = {
    "kilise":  {"ad": "Kiliseler ve katedraller", "renk": "#3f5bb5"},
    "saray":   {"ad": "Saraylar ve konaklar", "renk": "#b07a12"},
    "muze":    {"ad": "Müzeler", "renk": "#c22a4e"},
    "carsi":   {"ad": "Pazarlar ve caddeler", "renk": "#d9541e"},
    "sur":     {"ad": "Kaleler", "renk": "#8a5a2b"},
    "manzara": {"ad": "Manzara noktaları", "renk": "#0b6fa8"},
    "park":    {"ad": "Parklar ve plajlar", "renk": "#3c8a3a"},
    "diger":   {"ad": "Meydan, anıt, yapı", "renk": "#4d5a66"},
}

# id, ad, cat, lat, lon, onemli, donem, metin, alternatif adlar, bölge, arama (doğrulama)
NEW = [
    # Gaudí ve modernizm
    ("sagrada-familia", "Sagrada Família", "kilise", 41.4036, 2.1744, 1, "1882'den beri · Antoni Gaudí",
     "Gaudí'nin hayatını adadığı, yapımı hâlâ süren bazilika; orman gibi yükselen sütunları ve renkli vitraylarıyla içi ışıkla dolar. Gaudí kriptasında yatar.", "Basílica de la Sagrada Família", "Eixample", "sagrada familia"),
    ("casa-batllo", "Casa Batlló", "saray", 41.3916, 2.1649, 1, "1904–1906 · Gaudí",
     "Deniz ve ejderha esinli, kemik biçimli balkonları ve pul pul çatısıyla Gaudí'nin en masalsı evi.", "", "Eixample", "casa batllo"),
    ("casa-amatller", "Casa Amatller", "saray", 41.3916, 2.1652, 0, "1898–1900 · Puig i Cadafalch",
     "Casa Batlló'nun komşusu, basamaklı Flaman cepheli ev; bir çikolata ailesi için yapıldı.", "", "Eixample", "casa amatller"),
    ("casa-mila", "Casa Milà (La Pedrera)", "saray", 41.3953, 2.1619, 1, "1906–1912 · Gaudí",
     "Dalgalı taş cephesi yüzünden 'taş ocağı' lakabı alan ev; çatısındaki savaşçı başlı bacalar gezilebilir.", "La Pedrera", "Eixample", "casa mila"),
    ("casa-punxes", "Casa de les Punxes", "saray", 41.3975, 2.1625, 0, "1905 · Puig i Cadafalch",
     "Sivri kuleleriyle bir masal şatosunu andıran apartman.", "", "Eixample", "casa de les punxes"),
    ("park-guell", "Park Güell", "park", 41.4145, 2.1527, 1, "1900–1914 · Gaudí",
     "Mozaik kertenkelesi ve dalgalı seramik bankıyla Gaudí'nin tepedeki parkı; anıtsal bölüme biletle girilir.", "", "Gràcia", "park guell"),
    ("casa-vicens", "Casa Vicens", "saray", 41.4035, 2.1508, 0, "1883–1888 · Gaudí",
     "Gaudí'nin ilk büyük eseri; Mağrip esintili, renkli çinilerle kaplı yazlık ev.", "", "Gràcia", "casa vicens"),
    ("palau-guell", "Palau Güell", "saray", 41.3790, 2.1745, 0, "1886–1890 · Gaudí",
     "Gaudí'nin Güell ailesi için yaptığı konak; çatısında renkli mozaik bacalar.", "", "Ciutat Vella", "palau guell"),
    ("palau-musica", "Katalan Müzik Sarayı", "saray", 41.3876, 2.1753, 1, "1905–1908 · Domènech i Montaner",
     "Vitray tavanlı konser salonuyla modernizmin başyapıtı; UNESCO Dünya Mirası.", "Palau de la Música Catalana", "Ciutat Vella", "palau de la musica"),
    ("sant-pau", "Sant Pau Modernist Yapıları", "saray", 41.4115, 2.1745, 0, "1902–1930 · Domènech i Montaner",
     "Bahçeli köşklerden oluşan eski hastane; çinili salonları gezilebilir.", "Recinte Modernista de Sant Pau", "Horta-Guinardó", "sant pau"),
    # Ciutat Vella
    ("placa-catalunya", "Plaça de Catalunya", "diger", 41.3870, 2.1700, 1, "",
     "Eski şehirle Eixample'ın buluştuğu ana meydan; La Rambla buradan başlar.", "", "Eixample", "placa de catalunya"),
    ("rambla", "La Rambla", "carsi", 41.3817, 2.1727, 1, "",
     "Plaça de Catalunya'dan limana inen, çiçekçi ve kafeli ağaçlı yaya bulvarı.", "Les Rambles", "Ciutat Vella", ""),
    ("boqueria", "La Boqueria", "carsi", 41.3818, 2.1717, 1, "1840",
     "La Rambla'daki, meyve suyu ve tapas tezgâhlarıyla ünlü kapalı çarşı.", "Mercat de Sant Josep de la Boqueria", "Ciutat Vella", "boqueria"),
    ("gotic", "Gotik Mahalle", "diger", 41.3833, 2.1767, 1, "",
     "Roma surlarının üstüne kurulmuş dar, taş sokaklı eski şehir.", "Barri Gòtic", "Ciutat Vella", ""),
    ("catedral", "Barselona Katedrali", "kilise", 41.3840, 2.1762, 1, "13.–15. yüzyıl",
     "Gotik Mahalle'nin kalbindeki katedral; avlusunda 13 beyaz kaz yaşar.", "Catedral de Barcelona", "Ciutat Vella", "catedral de la santa creu"),
    ("placa-reial", "Plaça Reial", "diger", 41.3801, 2.1753, 0, "1848",
     "Palmiyeli, revaklı meydan; fenerlerini genç Gaudí tasarladı.", "", "Ciutat Vella", "placa reial"),
    ("santa-maria-mar", "Santa Maria del Mar", "kilise", 41.3837, 2.1820, 1, "1329–1383",
     "Katalan gotiğinin en saf örneği sayılan bazilika; taşlarını limanın hamalları sırtlarında taşıdı.", "", "Ciutat Vella", "santa maria del mar"),
    ("picasso", "Picasso Müzesi", "muze", 41.3852, 2.1809, 1, "1963",
     "Picasso'nun gençlik yıllarına ağırlık veren koleksiyon, beş Orta Çağ konağında.", "Museu Picasso", "Ciutat Vella", "museu picasso"),
    ("santa-caterina", "Santa Caterina Pazarı", "carsi", 41.3862, 2.1785, 0, "1848, çatı 2005",
     "Dalgalı, rengârenk seramik çatısıyla mahalle pazarı.", "Mercat de Santa Caterina", "Ciutat Vella", "mercat de santa caterina"),
    ("born", "El Born Kültür Merkezi", "muze", 41.3856, 2.1838, 0, "Pazar binası 1876",
     "Eski pazar binasının altında, 1714 kuşatmasında yıkılan mahallenin kalıntıları.", "El Born Centre de Cultura i Memòria", "Ciutat Vella", "el born centre"),
    ("macba", "MACBA", "muze", 41.3833, 2.1668, 0, "1995",
     "Richard Meier'in beyaz binasında çağdaş sanat müzesi; önündeki meydan kaykaycıların buluşma yeri.", "Museu d'Art Contemporani de Barcelona", "Ciutat Vella", "macba"),
    ("colom", "Kolomb Anıtı", "manzara", 41.3758, 2.1778, 0, "1888",
     "Limanın ağzındaki 60 metrelik sütun; tepesindeki seyir yerine asansörle çıkılır.", "Mirador de Colom", "Ciutat Vella", "colom"),
    ("port-vell", "Port Vell", "diger", 41.3765, 2.1830, 0, "",
     "Eski liman; dalgalı Rambla de Mar yaya köprüsü ve Maremagnum.", "", "Ciutat Vella", ""),
    ("barceloneta", "Barceloneta Plajı", "park", 41.3784, 2.1925, 1, "",
     "Şehre en yakın kumsal; arkasındaki eski balıkçı mahallesi deniz ürünleri lokantalarıyla dolu.", "Platja de la Barceloneta", "Ciutat Vella", "platja de la barceloneta"),
    ("ciutadella", "Ciutadella Parkı", "park", 41.3881, 2.1873, 1, "1872",
     "Şehrin ilk büyük parkı; anıtsal çeşmesinde genç Gaudí de çalıştı, Katalan Parlamentosu burada.", "Parc de la Ciutadella", "Ciutat Vella", "parc de la ciutadella"),
    ("arc-triomf", "Arc de Triomf", "diger", 41.3910, 2.1806, 0, "1888",
     "1888 Dünya Sergisi'nin girişi olarak yapılmış tuğla zafer takı.", "", "Eixample", "arc de triomf"),
    # Eixample ve Sant Antoni
    ("passeig-gracia", "Passeig de Gràcia", "carsi", 41.3925, 2.1645, 1, "",
     "Gaudí ve çağdaşlarının evlerinin sıralandığı, lüks mağazalı ana cadde.", "", "Eixample", ""),
    ("sant-antoni", "Sant Antoni Pazarı", "carsi", 41.3787, 2.1617, 0, "1882",
     "Restore edilmiş demir pazar binası; pazar günleri kitap ve plak pazarı kurulur.", "Mercat de Sant Antoni", "Eixample", "mercat de sant antoni"),
    # Montjuïc
    ("placa-espanya", "Plaça d'Espanya", "diger", 41.3750, 2.1491, 0, "1929",
     "Montjuïc'e çıkan yolun başında, Venedik kuleli büyük meydan.", "", "Sants-Montjuïc", "placa d'espanya"),
    ("arenas", "Las Arenas", "carsi", 41.3760, 2.1490, 0, "Arena 1900",
     "Eski boğa güreşi arenasından dönüştürülmüş alışveriş merkezi; çatı terasından meydan manzarası.", "Arenas de Barcelona", "Sants-Montjuïc", "arenas de barcelona"),
    ("font-magica", "Sihirli Çeşme", "diger", 41.3713, 2.1517, 1, "1929",
     "1929 Dünya Sergisi için yapılan, akşamları müzik ve ışıkla dans eden çeşme.", "Font Màgica de Montjuïc", "Sants-Montjuïc", "font magica"),
    ("mies", "Barselona Pavyonu", "diger", 41.3705, 2.1500, 0, "1929 · Mies van der Rohe",
     "Modern mimarinin simgelerinden; 1929'daki yapının 1986'da aslına uygun yeniden kurulmuş hâli.", "Pavelló Mies van der Rohe", "Sants-Montjuïc", "mies van der rohe"),
    ("poble-espanyol", "Poble Espanyol", "muze", 41.3688, 2.1471, 0, "1929",
     "1929 sergisi için İspanya'nın dört bir yanındaki yapıların kopyalarıyla kurulan açık hava müzesi.", "", "Sants-Montjuïc", "poble espanyol"),
    ("mnac", "Katalonya Ulusal Sanat Müzesi", "muze", 41.3685, 2.1534, 1, "Saray 1929",
     "Montjuïc'teki Palau Nacional'de Romanesk kilise freskleri ve Katalan sanatı; önündeki merdivenlerden şehir manzarası.", "MNAC", "Sants-Montjuïc", "museu nacional d'art de catalunya"),
    ("olimpic", "Olimpiyat Halkası", "diger", 41.3647, 2.1556, 0, "1992",
     "1992 Olimpiyatları'nın stadı ve Calatrava'nın beyaz iletişim kulesi.", "Anella Olímpica", "Sants-Montjuïc", "estadi olimpic"),
    ("miro", "Joan Miró Vakfı", "muze", 41.3685, 2.1599, 0, "1975",
     "Miró'nun resim ve heykelleri, Josep Lluís Sert'in ışık dolu beyaz binasında.", "Fundació Joan Miró", "Sants-Montjuïc", "fundacio joan miro"),
    ("castell-montjuic", "Montjuïc Kalesi", "sur", 41.3638, 2.1660, 0, "17.–18. yüzyıl",
     "Tepedeki yıldız biçimli kale; surlarından liman ve deniz manzarası.", "Castell de Montjuïc", "Sants-Montjuïc", "castell de montjuic"),
    # Kuzey ve batı
    ("bunkers", "Bunkers del Carmel", "manzara", 41.4192, 2.1617, 1, "1938",
     "İç Savaş'tan kalma uçaksavar mevzileri; şehrin en geniş, 360 derecelik manzarası.", "Turó de la Rovira", "Horta-Guinardó", "turo de la rovira"),
    ("laberint", "Horta Labirenti", "park", 41.4396, 2.1466, 0, "1791",
     "Şehrin en eski bahçesi; ortasında servi ağaçlarından labirent.", "Parc del Laberint d'Horta", "Horta-Guinardó", "laberint d'horta"),
    ("tibidabo", "Tibidabo", "manzara", 41.4218, 2.1186, 1, "Lunapark 1901'den beri",
     "Şehrin en yüksek tepesi; Kutsal Kalp tapınağı ve eski bir lunapark, aşağıda bütün Barselona.", "", "Sarrià-Sant Gervasi", "tibidabo"),
    ("cosmocaixa", "CosmoCaixa", "muze", 41.4131, 2.1316, 0, "2004",
     "Canlandırılmış bir Amazon ormanını da içeren bilim müzesi.", "", "Sarrià-Sant Gervasi", "cosmocaixa"),
    ("pedralbes", "Pedralbes Manastırı", "kilise", 41.3955, 2.1124, 0, "1327",
     "Üç katlı gotik avlusuyla eski rahibe manastırı, bugün müze.", "Reial Monestir de Santa Maria de Pedralbes", "Les Corts", "monestir de pedralbes"),
    ("palau-reial", "Pedralbes Sarayı", "saray", 41.3870, 2.1176, 0, "1929",
     "Kraliyet ailesi için yapılan saray ve bahçeleri; yakınında Gaudí'nin ejderha kapılı Güell köşkleri.", "Palau Reial de Pedralbes", "Les Corts", "palau reial de pedralbes"),
    ("camp-nou", "Camp Nou", "diger", 41.3809, 2.1228, 1, "1957",
     "FC Barcelona'nın stadı; Avrupa'nın en büyük futbol stadı, 2023'ten beri yenileniyor.", "Spotify Camp Nou", "Les Corts", "camp nou"),
    # Sant Martí ve sahil
    ("torre-glories", "Torre Glòries", "manzara", 41.4034, 2.1896, 0, "2005 · Jean Nouvel",
     "Geceleri renkli ışıklarla parlayan mermi biçimli kule; tepesinde seyir katı var.", "Torre Agbar", "Sant Martí", "torre glories"),
    ("encants", "Els Encants", "carsi", 41.4024, 2.1858, 0, "14. yüzyıldan beri",
     "Aynalı tavanının altında kurulan, Avrupa'nın en eski bit pazarlarından biri.", "Mercat dels Encants", "Sant Martí", "encants"),
    ("port-olimpic", "Olimpiyat Limanı", "diger", 41.3866, 2.2010, 0, "1992",
     "Frank Gehry'nin dev bakır Balık heykelinin parladığı yat limanı.", "Port Olímpic", "Sant Martí", "port olimpic"),
    ("bogatell", "Bogatell Plajı", "park", 41.3946, 2.2060, 0, "1992",
     "Olimpiyatlar için düzenlenen sahildeki daha sakin kumsal.", "Platja del Bogatell", "Sant Martí", "platja del bogatell"),
]

FIX = {  # the lookup snapped these to a bus stop, a car park or a street: keep the place itself
    "cosmocaixa": (41.4131, 2.1316), "pedralbes": (41.3955, 2.1124), "palau-reial": (41.3870, 2.1176),
    "encants": (41.4024, 2.1858), "mnac": (41.3685, 2.1534),
}
FIX_PIERS = {}

ROUTES = [
    ("gotik", "La Rambla ve Gotik Mahalle",
     "Plaça de Catalunya'dan La Rambla boyunca Boqueria'ya ve Palau Güell'e, Plaça Reial'den katedrale ve Santa Maria del Mar'a.",
     ["placa-catalunya", "boqueria", "palau-guell", "placa-reial", "catedral", "santa-maria-mar"]),
    ("born", "Born ve Ciutadella",
     "Müzik Sarayı'ndan Santa Caterina Pazarı'na, Picasso Müzesi'nden El Born'a, Ciutadella Parkı'ndan Arc de Triomf'a.",
     ["palau-musica", "santa-caterina", "picasso", "born", "ciutadella", "arc-triomf"]),
    ("gaudi", "Gaudí'nin Barselona'sı",
     "Passeig de Gràcia'daki Casa Amatller, Casa Batlló ve La Pedrera'dan Sagrada Família'ya ve Sant Pau'ya.",
     ["placa-catalunya", "casa-amatller", "casa-batllo", "casa-mila", "casa-punxes", "sagrada-familia", "sant-pau"]),
    ("montjuic", "Montjuïc",
     "Plaça d'Espanya'dan Sihirli Çeşme ve Barselona Pavyonu'na, sanat müzesinden Olimpiyat Halkası'na, Miró'dan kaleye.",
     ["placa-espanya", "font-magica", "mies", "mnac", "olimpic", "miro", "castell-montjuic"]),
    ("sahil", "Limandan plajlara",
     "Kolomb Anıtı'ndan Port Vell'e, Barceloneta'dan Olimpiyat Limanı'na ve Bogatell Plajı'na.",
     ["colom", "port-vell", "barceloneta", "port-olimpic", "bogatell"]),
    ("guell", "Gràcia ve Park Güell",
     "Casa Vicens'ten Park Güell'e, oradan şehrin en güzel manzarası Bunkers del Carmel'e.",
     ["casa-vicens", "park-guell", "bunkers"]),
]

# Tekne iskeleleri: ad, yaklaşık lat, lon, not — konumlar verideki iskelelere oturtulur.
PIERS = [
    ("Golondrinas", 41.3752, 2.1782, "Liman turu tekneleri"),
]

# Gezginlerin bildiği semt adları
SEMT = [
    ("Gràcia", 41.4025, 2.1565), ("El Born", 41.3850, 2.1825), ("El Raval", 41.3800, 2.1680),
    ("Barceloneta", 41.3805, 2.1885), ("Poblenou", 41.4000, 2.2000), ("Sant Antoni", 41.3775, 2.1600),
    ("Poble-sec", 41.3730, 2.1620), ("Sants", 41.3760, 2.1350), ("Sarrià", 41.4000, 2.1210),
    ("Pedralbes", 41.3900, 2.1130), ("El Clot", 41.4090, 2.1870), ("Horta", 41.4310, 2.1600),
    ("Montjuïc", 41.3640, 2.1590),
]

WATER = [
    ("Akdeniz", 41.3790, 2.2330), ("Akdeniz", 41.3560, 2.1930),
]
