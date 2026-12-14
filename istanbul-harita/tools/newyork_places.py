"""Curated places for the New York (Manhattan) map (MAP_CITY=newyork). Same shapes as london_places.py;
texts in Turkish. Coordinates are checked against named Overture features by city_build_places.py (the
lookup text is the last field; "b:" = buildings only; "" = keep the given point)."""

CATS = {
    "manzara": {"ad": "Gökdelenler ve seyir terasları", "renk": "#0b6fa8"},
    "muze":    {"ad": "Müzeler", "renk": "#c22a4e"},
    "park":    {"ad": "Parklar", "renk": "#3c8a3a"},
    "diger":   {"ad": "Anıt, köprü, yapı", "renk": "#4d5a66"},
    "carsi":   {"ad": "Caddeler ve pazarlar", "renk": "#d9541e"},
    "kilise":  {"ad": "Kiliseler ve katedraller", "renk": "#3f5bb5"},
}

# id, ad, cat, lat, lon, onemli, donem, metin, alternatif adlar, bölge, arama (doğrulama)
NEW = [
    # Liman ve Aşağı Manhattan
    ("statue-liberty", "Özgürlük Heykeli", "diger", 40.6892, -74.0445, 1, "1886 · Bartholdi ve Eiffel",
     "Fransa'nın armağanı, meşalesini yükselten bakır kadın; gemiyle gelen milyonlarca göçmeni karşıladı. Battery Park'tan feribotla gidilir.", "Statue of Liberty", "Liman", "statue of liberty"),
    ("ellis-island", "Ellis Adası Göç Müzesi", "muze", 40.6995, -74.0396, 0, "1892–1954 göç kapısı",
     "12 milyon göçmenin Amerika'ya ilk adım attığı ada; büyük kayıt salonu bugün göç müzesi.", "Ellis Island", "Liman", "ellis island"),
    ("governors", "Governors Island", "park", 40.6894, -74.0168, 0, "",
     "Arabasız ada; yazın feribotla gidilir, tepelerinden Özgürlük Heykeli ve silüet görünür.", "", "Liman", "governors island"),
    ("battery", "Battery Park", "park", 40.7033, -74.0170, 0, "",
     "Manhattan'ın güney ucunda liman manzaralı park; Özgürlük Heykeli feribotları eski Castle Clinton kalesinden kalkar.", "The Battery", "Aşağı Manhattan", "the battery"),
    ("charging-bull", "Hücum Eden Boğa", "diger", 40.7056, -74.0134, 0, "1989 · Arturo Di Modica",
     "Bowling Green'deki üç tonluk bronz boğa; sanatçı onu gece habersizce borsanın önüne bırakmıştı.", "Charging Bull", "Aşağı Manhattan", "charging bull"),
    ("wall-street", "Wall Street ve Borsa", "diger", 40.7069, -74.0113, 1, "1792'den beri",
     "Dünya finansının simgesi sokak; New York Borsası'nın sütunlu cephesi ve Washington'ın yemin ettiği Federal Hall burada.", "New York Stock Exchange", "Aşağı Manhattan", "new york stock exchange"),
    ("trinity", "Trinity Kilisesi", "kilise", 40.7081, -74.0120, 0, "1846",
     "Wall Street'in ucundaki neo-gotik kilise; mezarlığında Alexander Hamilton yatar.", "Trinity Church", "Aşağı Manhattan", "trinity church"),
    ("memorial-911", "11 Eylül Anıtı ve Müzesi", "muze", 40.7115, -74.0134, 1, "2011",
     "İkiz Kuleler'in yerindeki iki dev havuz; kenarlarında hayatını kaybedenlerin adları yazılı, müze yer altında.", "National September 11 Memorial & Museum", "Aşağı Manhattan", "september 11 memorial"),
    ("one-wtc", "One World Trade Center", "manzara", 40.7127, -74.0134, 1, "2014 · 541 m",
     "Batı yarımkürenin en yüksek binası; 100. kattaki One World Observatory'den bütün şehir ve liman görünür.", "One World Observatory", "Aşağı Manhattan", "one world trade center"),
    ("oculus", "Oculus", "diger", 40.7116, -74.0110, 0, "2016 · Santiago Calatrava",
     "Kanat açmış bir kuşu andıran beyaz kaburgalı istasyon ve alışveriş holü.", "World Trade Center Transportation Hub", "Aşağı Manhattan", "oculus"),
    ("brooklyn-bridge", "Brooklyn Köprüsü", "diger", 40.7061, -73.9969, 1, "1883",
     "Taş kuleli, çelik halatlı ilk büyük asma köprü; ahşap yaya yolundan Manhattan silüeti en güzel görünür.", "Brooklyn Bridge", "Aşağı Manhattan", "brooklyn bridge"),
    ("seaport", "South Street Seaport", "carsi", 40.7069, -74.0033, 0, "19. yüzyıl limanı",
     "Arnavut kaldırımlı sokaklar, eski liman binaları, tarihi yelkenliler ve Pier 17'nin çatı terası.", "South Street Seaport", "Aşağı Manhattan", "south street seaport"),
    ("chinatown", "Chinatown", "carsi", 40.7158, -73.9970, 0, "",
     "Balık ve meyve tezgâhları, çay evleri ve köfte lokantalarıyla şehrin en canlı mahallelerinden.", "", "Aşağı Manhattan", ""),
    ("tenement", "Tenement Müzesi", "muze", 40.7188, -73.9900, 0, "1863 yapımı bina",
     "Lower East Side'da göçmen ailelerin dar apartman dairelerini, yaşadıkları gibi gezdiren müze.", "Tenement Museum", "Lower East Side", "tenement museum"),
    ("soho", "SoHo", "carsi", 40.7233, -74.0030, 0, "",
     "Dökme demir cepheli binaları, galerileri ve mağazalarıyla alışveriş semti.", "", "SoHo", ""),
    # Village ve Chelsea
    ("washington-sq", "Washington Square Park", "park", 40.7308, -73.9973, 1, "Kemer 1892",
     "Mermer zafer kemeri ve çeşmesiyle Greenwich Village'ın kalbi; sokak müzisyenleri ve satranççılar eksik olmaz.", "Washington Square Park", "Greenwich Village", "washington square park"),
    ("whitney", "Whitney Müzesi", "muze", 40.7396, -74.0089, 0, "2015 binası · Renzo Piano",
     "Amerikan sanatı müzesi; açık terasları Hudson'a ve High Line'a bakar.", "Whitney Museum of American Art", "Chelsea", "whitney museum"),
    ("little-island", "Little Island", "park", 40.7420, -74.0101, 0, "2021",
     "Hudson'un üstünde lale biçimli beton ayaklara oturan küçük tepeli park.", "", "Chelsea", "little island"),
    ("chelsea-market", "Chelsea Market", "carsi", 40.7424, -74.0060, 0, "Eski bisküvi fabrikası",
     "Oreo'nun doğduğu fabrikada tuğla koridorlu yemek çarşısı.", "", "Chelsea", "chelsea market"),
    ("high-line", "High Line", "park", 40.7480, -74.0048, 1, "2009",
     "Eski yük demiryolunun üstüne kurulmuş 2,3 km'lik havada park; yabani otlar, banklar ve şehir manzarası.", "The High Line", "Chelsea", "high line"),
    ("vessel", "Hudson Yards ve Vessel", "manzara", 40.7538, -74.0021, 0, "2019",
     "Bal peteği gibi iç içe merdivenlerden oluşan Vessel ve camdan zeminli Edge seyir terası.", "Vessel", "Chelsea", "vessel"),
    ("flatiron", "Flatiron Binası", "manzara", 40.7411, -73.9897, 1, "1902",
     "Üçgen parsele oturan ütü biçimli gökdelen; önündeki Madison Square Park'tan en iyi görünür.", "Flatiron Building", "Midtown", "flatiron building"),
    ("union-square", "Union Square", "carsi", 40.7359, -73.9906, 0, "",
     "Haftada dört gün çiftçi pazarı (Greenmarket) kurulan canlı meydan.", "", "Greenwich Village", "union square"),
    # Midtown
    ("empire-state", "Empire State Binası", "manzara", 40.7484, -73.9857, 1, "1931 · 443 m",
     "Art Deco'nun simgesi; bir yılı aşkın sürede yükseldi. 86. kattaki açık terastan Manhattan dört yönde.", "Empire State Building", "Midtown", "empire state building"),
    ("nypl", "New York Halk Kütüphanesi", "muze", 40.7532, -73.9822, 0, "1911",
     "Sabır ve Metanet adlı aslanların beklediği beaux-arts kütüphane; boyalı tavanlı ana okuma salonu görülmeye değer.", "New York Public Library", "Midtown", "stephen a. schwarzman building"),
    ("bryant-park", "Bryant Park", "park", 40.7536, -73.9832, 0, "",
     "Kütüphanenin arkasındaki çimenli park; kışın buz pisti ve Noel pazarı kurulur.", "", "Midtown", "bryant park"),
    ("grand-central", "Grand Central Terminali", "diger", 40.7527, -73.9772, 1, "1913",
     "Burç yıldızlarıyla boyalı tavanlı ana salonu ve fısıltı galerisiyle dünyanın en ünlü garı.", "Grand Central Terminal", "Midtown", "grand central terminal"),
    ("chrysler", "Chrysler Binası", "manzara", 40.7516, -73.9755, 1, "1930",
     "Paslanmaz çelik tepesi ve kartal başlı süsleriyle Art Deco'nun en zarif gökdeleni.", "Chrysler Building", "Midtown", "chrysler building"),
    ("un", "Birleşmiş Milletler Merkezi", "diger", 40.7489, -73.9680, 0, "1952",
     "East River kıyısında BM Genel Kurulu'nun binası; rehberli turlarla içi gezilebilir.", "United Nations Headquarters", "Midtown", "united nations"),
    ("times-square", "Times Square", "carsi", 40.7580, -73.9855, 1, "",
     "Dev ekranların gece gündüz ışıldadığı kavşak; Broadway tiyatroları çevresinde sıralanır.", "", "Midtown", "times square"),
    ("rockefeller", "Rockefeller Center ve Top of the Rock", "manzara", 40.7587, -73.9787, 1, "1930'lar",
     "Kışın buz pisti ve dev çam ağacı; 70. kattaki terastan Central Park ile Empire State bir arada görünür.", "Top of the Rock", "Midtown", "rockefeller center"),
    ("st-patrick", "St. Patrick Katedrali", "kilise", 40.7585, -73.9760, 1, "1878",
     "Beşinci Cadde'deki beyaz mermer neo-gotik katedral; gökdelenlerin arasında bir sessizlik adası.", "St. Patrick's Cathedral", "Midtown", "st. patrick's cathedral"),
    ("moma", "MoMA", "muze", 40.7614, -73.9776, 1, "1929",
     "Van Gogh'un Yıldızlı Gece'si, Monet'nin nilüferleri ve Warhol'la modern sanatın en önemli müzelerinden.", "Museum of Modern Art", "Midtown", "museum of modern art"),
    ("fifth-ave", "Beşinci Cadde", "carsi", 40.7625, -73.9740, 0, "",
     "Lüks mağazaları ve vitrinleriyle ünlü cadde; Noel'de süslemeleriyle görülmeye değer.", "Fifth Avenue", "Midtown", ""),
    ("carnegie", "Carnegie Hall", "diger", 40.7651, -73.9799, 0, "1891",
     "Çaykovski'nin açılışını yönettiği, akustiğiyle ünlü konser salonu.", "", "Midtown", "carnegie hall"),
    ("intrepid", "Intrepid Müzesi", "muze", 40.7645, -73.9996, 0, "",
     "Hudson'da demirli bir uçak gemisi; güvertesinde Concorde ve uzay mekiği Enterprise.", "Intrepid Museum", "Midtown", "intrepid museum"),
    # Central Park ve çevresi
    ("central-park", "Central Park", "park", 40.7812, -73.9665, 1, "1858–1876 · Olmsted ve Vaux",
     "Manhattan'ın ortasında 341 hektarlık park; göller, taş köprüler, çayırlar ve hayvanat bahçesi.", "", "Central Park", "central park"),
    ("bethesda", "Bethesda Terası", "park", 40.7740, -73.9708, 0, "1873",
     "Central Park'ın kalbinde melek heykelli çeşme; önündeki gölde kayık kiralanır.", "Bethesda Fountain", "Central Park", "bethesda fountain"),
    ("strawberry", "Strawberry Fields", "park", 40.7757, -73.9750, 0, "1985",
     "John Lennon'ın anısına ayrılan köşe; yerdeki 'Imagine' mozaiğinin başında hep çiçek vardır.", "", "Central Park", "strawberry fields"),
    ("met", "Metropolitan Sanat Müzesi", "muze", 40.7794, -73.9632, 1, "1870",
     "Mısır tapınağından Rembrandt'a beş bin yıllık sanatıyla Amerika'nın en büyük müzesi; yazın çatı bahçesinden park manzarası.", "The Metropolitan Museum of Art", "Upper East Side", "metropolitan museum of art"),
    ("guggenheim", "Guggenheim Müzesi", "muze", 40.7830, -73.9590, 1, "1959 · Frank Lloyd Wright",
     "Yukarı doğru genişleyen spiral rampalı beyaz binası başlı başına bir eser.", "Solomon R. Guggenheim Museum", "Upper East Side", "guggenheim museum"),
    ("frick", "Frick Koleksiyonu", "muze", 40.7712, -73.9672, 0, "1935",
     "Bir çelik zengininin konağında Vermeer'ler, Rembrandt'lar ve sessiz bir iç avlu.", "The Frick Collection", "Upper East Side", "frick collection"),
    ("roosevelt-tram", "Roosevelt Adası Teleferiği", "manzara", 40.7612, -73.9643, 0, "1976",
     "East River'ın üstünden metro kartıyla binilen teleferik; Queensboro Köprüsü'nün yanından süzülür.", "Roosevelt Island Tramway", "Upper East Side", "roosevelt island tramway"),
    ("amnh", "Amerikan Doğa Tarihi Müzesi", "muze", 40.7813, -73.9740, 1, "1869",
     "Dinozor iskeletleri, tavandan sarkan mavi balina ve planetaryumuyla dev doğa müzesi.", "American Museum of Natural History", "Upper West Side", "american museum of natural history"),
    ("lincoln", "Lincoln Center", "diger", 40.7725, -73.9835, 0, "1960'lar",
     "Metropolitan Operası, New York Filarmonisi ve bale topluluğunun evi; meydanındaki çeşme geceleri ışıklanır.", "Lincoln Center for the Performing Arts", "Upper West Side", "lincoln center"),
    # Yukarı Manhattan
    ("st-john-divine", "St. John the Divine Katedrali", "kilise", 40.8038, -73.9619, 0, "1892'den beri, hâlâ bitmedi",
     "Dünyanın en büyük katedrallerinden; romanesk başlayıp gotik süren, yapımı hâlâ tamamlanmamış dev bina.", "Cathedral of St. John the Divine", "Harlem", "cathedral of saint john the divine"),
    ("columbia", "Columbia Üniversitesi", "diger", 40.8075, -73.9626, 0, "1754 (kuruluş)",
     "Kubbeli Low Kütüphanesi ve geniş merdivenleriyle Ivy League kampüsü.", "Columbia University", "Harlem", "columbia university"),
    ("apollo", "Apollo Tiyatrosu", "diger", 40.8100, -73.9500, 0, "1914",
     "Harlem'in caz ve soul sahnesi; Ella Fitzgerald ilk kez burada amatör gecesinde şarkı söyledi.", "Apollo Theater", "Harlem", "apollo theater"),
    ("cloisters", "The Cloisters", "muze", 40.8649, -73.9319, 1, "1938",
     "Avrupa'dan taşınıp yeniden kurulan manastır avlularında Orta Çağ sanatı; Hudson'a bakan Fort Tryon Parkı'nda.", "The Met Cloisters", "Washington Heights", "met cloisters"),
]

FIX = {  # the lookup snapped these to a YMCA and a car park: keep the place itself
    "governors": (40.6894, -74.0168), "lincoln": (40.7725, -73.9835),
}
FIX_PIERS = {}

ROUTES = [
    ("asagi", "Aşağı Manhattan",
     "Battery Park'tan Hücum Eden Boğa'ya, Wall Street ve Trinity Kilisesi'nden 11 Eylül Anıtı'na, Oculus'a ve One World'e.",
     ["battery", "charging-bull", "wall-street", "trinity", "memorial-911", "oculus", "one-wtc"]),
    ("kopru", "Seaport'tan Village'a",
     "South Street Seaport'tan Brooklyn Köprüsü'ne, Chinatown ve Lower East Side'dan SoHo'ya ve Washington Square'e.",
     ["seaport", "brooklyn-bridge", "chinatown", "tenement", "soho", "washington-sq"]),
    ("highline", "High Line boyunca",
     "Whitney Müzesi'nden Little Island'a, Chelsea Market'ten havadaki parkla Hudson Yards'a.",
     ["whitney", "little-island", "chelsea-market", "high-line", "vessel"]),
    ("midtown", "Midtown'ın gökdelenleri",
     "Flatiron'dan Empire State'e, kütüphane ve Bryant Park'tan Grand Central'a, Chrysler'e ve BM'ye.",
     ["flatiron", "empire-state", "nypl", "bryant-park", "grand-central", "chrysler", "un"]),
    ("broadway", "Times Square ve Beşinci Cadde",
     "Times Square'den Rockefeller Center'a, St. Patrick Katedrali'nden MoMA'ya, Beşinci Cadde'den Carnegie Hall'a.",
     ["times-square", "rockefeller", "st-patrick", "moma", "fifth-ave", "carnegie"]),
    ("park", "Central Park ve müzeler",
     "Frick'ten Met'e ve Guggenheim'a, parkın içinden Bethesda'ya ve Strawberry Fields'a, oradan doğa tarihi müzesine.",
     ["frick", "met", "guggenheim", "bethesda", "strawberry", "amnh"]),
]

# Tekne iskeleleri: ad, yaklaşık lat, lon, not — konumlar verideki iskelelere oturtulur.
PIERS = [
    ("Whitehall", 40.7013, -74.0131, "Staten Island feribotu (ücretsiz)"),
    ("Battery Park", 40.7016, -74.0160, "Özgürlük Heykeli ve Ellis Adası feribotu"),
    ("Pier 11 / Wall St", 40.7032, -74.0062, "NYC Ferry hatları"),
    ("East 34th Street", 40.7430, -73.9715, "NYC Ferry hatları"),
    ("Pier 83", 40.7625, -74.0010, "Circle Line liman turu"),
]

# Gezginlerin bildiği semt adları
SEMT = [
    ("Harlem", 40.8116, -73.9465), ("Upper West Side", 40.7870, -73.9754), ("Upper East Side", 40.7736, -73.9566),
    ("Midtown", 40.7549, -73.9840), ("Hell's Kitchen", 40.7638, -73.9918), ("Murray Hill", 40.7479, -73.9757),
    ("Chelsea", 40.7465, -74.0014), ("Greenwich Village", 40.7336, -74.0027), ("East Village", 40.7265, -73.9815),
    ("SoHo", 40.7233, -74.0030), ("Tribeca", 40.7163, -74.0086), ("Lower East Side", 40.7150, -73.9843),
    ("Financial District", 40.7075, -74.0113), ("Washington Heights", 40.8417, -73.9394), ("Inwood", 40.8677, -73.9212),
]

WATER = [
    ("Hudson Nehri", 40.7600, -74.0090), ("Hudson Nehri", 40.8300, -73.9600), ("East River", 40.7350, -73.9680),
    ("Harlem Nehri", 40.8250, -73.9330), ("Upper New York Bay", 40.6800, -74.0300),
]
