"""Photos for the map's places from Wikimedia Commons.

Usage: python3 commons_photos.py WORK_DIR OUT_IMG_DIR OUT_JSON
Stage 1: Commons category -> page image (Wikidata P18 shown by the category infobox), or the first
         suitable photo in the category. Stage 2: licence/author metadata. Stage 3: 960 px thumbnail
         download, resized to 720 px (card) and 120 px (list). Every stage caches in WORK_DIR, so a
         rerun continues where a rate limit stopped it. One request at a time, spaced out.
"""
import html, io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

UA = "istanbul-gezi-haritasi/1.0 (static map build; one request at a time)"
GAP = 1.5
_last = [0.0]

CATS = {
    "ayasofya": ["Hagia Sophia"], "sultanahmet": ["Sultan Ahmed Mosque"], "topkapi": ["Topkapı Palace"],
    "yerebatan": ["Basilica Cistern"], "hipodrom": ["Hippodrome of Constantinople"],
    "alman-cesmesi": ["German Fountain"], "tiem": ["Museum of Turkish and Islamic Arts", "Pargalı İbrahim Pasha Palace"],
    "kucuk-ayasofya": ["Little Hagia Sophia"], "sokollu": ["Sokollu Mehmed Pasha Mosque (Kadırga)", "Sokollu Mehmed Pasha Mosque"],
    "arasta": ["Arasta Bazaar"], "mozaik": ["Great Palace Mosaic Museum"],
    "hurrem-hamami": ["Haseki Hürrem Sultan Hamamı", "Hürrem Sultan Bathhouse"], "serefiye": ["Theodosius Cistern", "Şerefiye Cistern"],
    "binbirdirek": ["Cistern of Philoxenos", "Binbirdirek Cistern"], "aya-irini": ["Hagia Irene"],
    "ahmed3-cesme": ["Fountain of Ahmed III (Istanbul)", "Fountain of Sultan Ahmed III"], "sogukcesme": ["Soğukçeşme Sokağı"],
    "arkeoloji": ["Istanbul Archaeology Museums"], "gulhane": ["Gülhane Park"], "sarayburnu": ["Sarayburnu", "Seraglio Point"],
    "sirkeci": ["Sirkeci railway station", "Sirkeci Station"], "misir": ["Spice Bazaar"], "yeni-cami": ["New Mosque (Istanbul)", "Yeni Cami"],
    "rustem-pasa": ["Rüstem Pasha Mosque"], "kapalicarsi": ["Grand Bazaar, Istanbul", "Grand Bazaar (Istanbul)"],
    "nuruosmaniye": ["Nuruosmaniye Mosque"], "cemberlitas": ["Column of Constantine"],
    "beyazit": ["Bayezid II Mosque, Istanbul", "Beyazıt Mosque"], "sahaflar": ["Sahaflar Çarşısı"], "beyazit-kulesi": ["Beyazıt Tower"],
    "suleymaniye": ["Süleymaniye Mosque"], "sinan-turbe": ["Tomb of Mimar Sinan"], "kalenderhane": ["Kalenderhane Mosque"],
    "sehzade": ["Şehzade Mosque"], "bozdogan": ["Valens Aqueduct", "Aqueduct of Valens"], "laleli": ["Laleli Mosque"],
    "zeyrek": ["Zeyrek Mosque", "Pantokrator Monastery"], "fatih-camii": ["Fatih Mosque"], "yavuz-selim": ["Yavuz Selim Mosque"],
    "patrikhane": ["Church of St. George (Istanbul)", "Ecumenical Patriarchate of Constantinople"],
    "bulgar": ["Bulgarian St. Stephen Church"], "kirmizi-mektep": ["Phanar Greek Orthodox College"], "balat-evler": ["Balat"],
    "fethiye": ["Pammakaristos Church"], "ahrida": ["Ahrida Synagogue"], "tekfur": ["Palace of the Porphyrogenitus"],
    "kariye": ["Chora Church"], "mihrimah": ["Mihrimah Sultan Mosque (Edirnekapı)"], "edirnekapi": ["Gate of Charisius"],
    "topkapi-kapi": ["Gate of St. Romanus"], "mevlanakapi": ["Gate of Rhegion"], "silivrikapi": ["Gate of the Spring"],
    "yedikule": ["Yedikule Fortress"], "bukoleon": ["Palace of Boukoleon", "Boukoleon Palace"], "kumkapi": ["Kumkapı"],
    "cagaloglu": ["Cağaloğlu Hamamı"], "galata-koprusu": ["Galata Bridge"], "galata-kulesi": ["Galata Tower"],
    "istiklal": ["İstiklal Avenue"], "taksim": ["Republic Monument (Istanbul)", "Taksim Square"],
    "akm": ["Atatürk Cultural Center"], "tunel": ["Tünel"], "mevlevihane": ["Galata Mevlevi House Museum", "Galata Mevlevihanesi"],
    "pera-muzesi": ["Pera Museum"], "istanbul-modern": ["Istanbul Modern"], "salt-galata": ["SALT Galata"],
    "cicek-pasaji": ["Çiçek Pasajı"], "galatasaray-lisesi": ["Galatasaray High School"],
    "aya-triada": ["Hagia Triada Greek Orthodox Church (Taksim)", "Hagia Triada Church, Istanbul"],
    "sent-antuan": ["St. Anthony of Padua Church, Istanbul"], "neve-salom": ["Neve Shalom Synagogue"],
    "kamondo": ["Camondo Stairs"], "kilic-ali-pasa": ["Kılıç Ali Pasha Mosque"], "nusretiye": ["Nusretiye Mosque"],
    "arap-camii": ["Arap Mosque"], "azapkapi": ["Azapkapı Sokollu Mehmet Pasha Mosque", "Azapkapı Sokollu Mosque"],
    "pera-palas": ["Pera Palace Hotel"], "masumiyet": ["Museum of Innocence"], "galataport": ["Galataport"],
    "rmk": ["Rahmi M. Koç Museum"], "aynalikavak": ["Aynalıkavak Pavilion"], "dolmabahce": ["Dolmabahçe Palace"],
    "dolmabahce-camii": ["Dolmabahçe Mosque"], "deniz-muzesi": ["Istanbul Naval Museum"], "besiktas-carsi": ["Beşiktaş Çarşı", "Beşiktaş"],
    "yildiz-parki": ["Yıldız Park"], "yildiz-sarayi": ["Yıldız Palace"], "yildiz-hamidiye": ["Yıldız Hamidiye Mosque"],
    "ciragan": ["Çırağan Palace"], "ortakoy-camii": ["Ortaköy Mosque"], "sehitler-koprusu": ["Bosphorus Bridge"],
    "arnavutkoy": ["Arnavutköy"], "bebek": ["Bebek, Beşiktaş", "Bebek"], "bogazici-uni": ["Boğaziçi University"],
    "asiyan": ["Aşiyan Museum"], "rumeli-hisari": ["Rumelihisarı"], "fsm-koprusu": ["Fatih Sultan Mehmet Bridge"],
    "emirgan": ["Emirgan Park"], "sakip-sabanci": ["Sakıp Sabancı Museum"], "sadberk": ["Sadberk Hanım Museum"],
    "macka": ["Maçka Park"], "ihlamur": ["Ihlamur Pavilion"], "askeri-muze": ["Istanbul Military Museum"],
    "gezi": ["Gezi Park"], "ataturk-muzesi": ["Atatürk Museum, Şişli", "Atatürk Museum (Istanbul)"],
    "eyup-sultan": ["Eyüp Sultan Mosque"], "pierre-loti": ["Pierre Loti Hill", "Pierre Loti Café"],
    "zal-mahmud": ["Zal Mahmud Pasha Mosque"], "miniaturk": ["Miniatürk"], "santral": ["SantralIstanbul", "santralistanbul"],
    "panorama-1453": ["Panorama 1453 History Museum"], "kiz-kulesi": ["Maiden's Tower"], "salacak": ["Salacak"],
    "mihrimah-uskudar": ["Mihrimah Sultan Mosque (Üsküdar)"], "semsi-pasa": ["Şemsi Pasha Mosque"],
    "yeni-valide": ["Yeni Valide Mosque"], "atik-valide": ["Atik Valide Mosque"], "cinili-cami": ["Çinili Mosque"],
    "kuzguncuk": ["Kuzguncuk"], "fethi-pasa": ["Fethi Paşa Korusu", "Fethi Pasha Grove"], "beylerbeyi": ["Beylerbeyi Palace"],
    "kuleli": ["Kuleli Military High School"], "anadolu-hisari": ["Anadoluhisarı"], "kucuksu": ["Küçüksu Pavilion"],
    "hidiv": ["Khedive Palace", "Hıdiv Kasrı"], "buyuk-camlica": ["Büyük Çamlıca", "Büyük Çamlıca Hill"],
    "camlica-camii": ["Çamlıca Mosque"], "kucuk-camlica": ["Küçük Çamlıca"], "selimiye": ["Selimiye Barracks"],
    "karacaahmet": ["Karacaahmet Cemetery"], "haydarpasa": ["Haydarpaşa railway station", "Haydarpaşa Terminal"],
    "kadikoy-carsi": ["Kadıköy Bazaar", "Kadıköy"], "sureyya": ["Süreyya Opera House"],
    "baris-manco": ["Barış Manço House", "Barış Manço Museum"], "moda": ["Moda, Kadıköy", "Moda"],
    "bagdat": ["Bağdat Avenue"], "fenerbahce-parki": ["Fenerbahçe Lighthouse", "Fenerbahçe Park"],
    "kinaliada": ["Kınalıada"], "heybeliada": ["Heybeliada"], "heybeliada-ruhban": ["Halki seminary", "Theological School of Halki"],
    "buyukada": ["Büyükada"], "aya-yorgi-buyukada": ["Monastery of Saint George (Büyükada)", "Aya Yorgi Church, Büyükada"],
    "balikli": ["Church of St. Mary of the Spring", "Zoodochos Pege (Balıklı)"],
    "sait-faik": ["Sait Faik Abasıyanık Museum"],
}


def get(url, binary=False):
    for i in range(8):
        wait = GAP - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90) as r:
                data = r.read()
                return data if binary else json.loads(data)
        except urllib.error.HTTPError as e:
            if e.code in (429, 503):
                ra = e.headers.get("Retry-After")
                time.sleep(min(300, int(ra) if ra and ra.isdigit() else 20 * (i + 1)))
                continue
            if e.code == 404:
                return None
            time.sleep(10)
        except Exception:
            time.sleep(10)
    return None


def api(**p):
    p.update(format="json", formatversion="2")
    return get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(p))


def strip(s):
    s = html.unescape(re.sub(r"<[^>]+>", "", s or ""))
    return re.sub(r"\s+", " ", s).strip()


def credit(meta):
    """extmetadata -> (author, licence) short strings."""
    a = strip(meta.get("Artist", {}).get("value"))
    a = re.sub(r"\s*\(talk\)|\s*\(discussion\)", "", a)
    if len(a) > 60:
        a = a[:57].rstrip() + "…"
    lic = strip(meta.get("LicenseShortName", {}).get("value")) or "Commons"
    return a or "Bilinmiyor", lic


def cache(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=0)


def stage_files(work):
    """id -> {file, cat, qid}. Category page images are asked 50 at a time; categories without
    one fall back to their first suitable photo."""
    p = os.path.join(work, "files.json")
    got = {k: v for k, v in cache(p, {}).items() if v}
    for rnd in range(3):  # candidate rounds: first names, then alternates
        todo = {k: CATS[k][rnd] for k in CATS if k not in got and len(CATS[k]) > rnd}
        keys = list(todo)
        for i in range(0, len(keys), 50):
            chunk = keys[i:i + 50]
            d = api(action="query", titles="|".join("Category:" + todo[k] for k in chunk), prop="pageprops", redirects="1")
            if not d:
                continue
            q = d.get("query", {})
            alias = {x["to"]: x["from"] for x in q.get("normalized", []) + q.get("redirects", [])}
            pages = {}
            for pg in q.get("pages", []):
                t = pg["title"]
                while t in alias:
                    t = alias[t]
                pages[t.replace("_", " ")] = pg
            for k in chunk:
                pg = pages.get(("Category:" + todo[k]).replace("_", " "))
                if not pg or pg.get("missing"):
                    continue
                pp = pg.get("pageprops", {})
                f = pp.get("page_image_free")
                if not f:
                    f = first_member(pg["title"])
                if f:
                    got[k] = {"file": f, "cat": todo[k], "qid": pp.get("wikibase_item")}
            save(p, got)
            print("files", rnd, i + len(chunk), "/", len(keys), "found", len(got), flush=True)
    return got


def first_member(cat_title):
    m = api(action="query", list="categorymembers", cmtitle=cat_title, cmtype="file", cmlimit=30)
    names = [x["title"] for x in (m or {}).get("query", {}).get("categorymembers", [])
             if re.search(r"\.jpe?g$", x["title"], re.I)]
    if not names:
        return None
    ii = api(action="query", titles="|".join(names[:20]), prop="imageinfo", iiprop="size")
    cand = []
    for q in (ii or {}).get("query", {}).get("pages", []):
        i = (q.get("imageinfo") or [{}])[0]
        w, h = i.get("width", 0), i.get("height", 0)
        if w >= 1200 and 1.2 <= w / max(h, 1) <= 1.9:
            cand.append((w * h, q["title"][5:]))
    return max(cand)[1] if cand else None


def stage_meta(work, files):
    p = os.path.join(work, "meta.json")
    got = cache(p, {})
    names = sorted({v["file"] for v in files.values() if v and v["file"] not in got})
    for i in range(0, len(names), 40):
        chunk = names[i:i + 40]
        d = api(action="query", titles="|".join("File:" + n for n in chunk), prop="imageinfo",
                iiprop="url|size|extmetadata", iiurlwidth="960",
                iiextmetadatafilter="Artist|LicenseShortName|LicenseUrl")
        norm = {x["to"]: x["from"] for x in (d or {}).get("query", {}).get("normalized", [])}
        for q in (d or {}).get("query", {}).get("pages", []):
            i0 = (q.get("imageinfo") or [None])[0]
            if not i0:
                continue
            title = norm.get(q["title"], q["title"])[5:]
            for n in chunk:
                if n.replace("_", " ") == title.replace("_", " "):
                    a, lic = credit(i0.get("extmetadata", {}))
                    got[n] = {"thumb": i0.get("thumburl"), "page": i0.get("descriptionurl"),
                              "author": a, "license": lic, "w": i0.get("width"), "h": i0.get("height")}
        save(p, got)
        print("meta", min(i + 40, len(names)), "/", len(names), flush=True)
    return got


def stage_images(files, meta, img_dir):
    from PIL import Image, ImageOps
    os.makedirs(os.path.join(img_dir, "k"), exist_ok=True)
    for k, v in files.items():
        if not v or v["file"] not in meta:
            continue
        out = os.path.join(img_dir, k + ".jpg")
        if os.path.exists(out):
            continue
        url = meta[v["file"]]["thumb"].split("?")[0].replace("//thumb.wikimedia.org/", "//upload.wikimedia.org/")
        raw = get(url, binary=True)
        if not raw:
            print("img FAIL", k, flush=True); continue
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB")
        im.thumbnail((720, 720 * 3), Image.LANCZOS)
        im.save(out, "JPEG", quality=74, optimize=True, progressive=True)
        sm = ImageOps.fit(im, (120, 120), Image.LANCZOS)
        sm.save(os.path.join(img_dir, "k", k + ".jpg"), "JPEG", quality=72, optimize=True)
        print("img", k, os.path.getsize(out) // 1024, "KB", flush=True)


def main(work, img_dir, out_json):
    os.makedirs(work, exist_ok=True)
    files = stage_files(work)
    meta = stage_meta(work, files)
    stage_images(files, meta, img_dir)
    res = {}
    for k, v in files.items():
        if v and v["file"] in meta and os.path.exists(os.path.join(img_dir, k + ".jpg")):
            m = meta[v["file"]]
            res[k] = {"author": m["author"], "license": m["license"], "page": m["page"], "qid": v.get("qid")}
    save(out_json, res)
    print("photos", len(res), "/", len(CATS))


if __name__ == "__main__":
    main(*sys.argv[1:4])
