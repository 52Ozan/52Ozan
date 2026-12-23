"""Yazı tiplerini, metin maskelerini ve parçacık hedeflerini hazırlar -> assets/"""
import json, os, struct, sys, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from fontTools.ttLib import TTFont
from fontTools.merge import Merger
from scipy import ndimage as ndi
NPM = os.environ.get("NPM_DIR", "../npm/node_modules")
A = "assets"; os.makedirs(A, exist_ok=True)
rng = np.random.default_rng(7)

def merge(family, weight, out, style="normal"):
    parts = []
    for sub in ("latin", "latin-ext"):
        f = TTFont(f"{NPM}/@fontsource/{family}/files/{family}-{sub}-{weight}-{style}.woff2"); f.flavor = None
        for t in ("GSUB",):            # birleştirmede sorun çıkaran tablo
            if t in f: del f[t]
        p = f"{A}/_{sub}.ttf"; f.save(p); parts.append(p)
    Merger().merge(parts).save(out)
    for p in parts: os.remove(p)

merge("literata", 400, f"{A}/serif.ttf")
merge("jetbrains-mono", 400, f"{A}/mono.ttf")
f = TTFont(f"{NPM}/@fontsource/noto-sans-cuneiform/files/noto-sans-cuneiform-cuneiform-400-normal.woff2"); f.flavor=None; f.save(f"{A}/cunei.ttf")

def save_mask(name, img):
    a = np.asarray(img, np.float32) / 255
    with open(f"{A}/{name}.msk", "wb") as fh:
        fh.write(struct.pack("ii", a.shape[1], a.shape[0])); a.astype("<f4").tofile(fh)

def text_img(lines, font, lh, pad=8):
    ws = [font.getlength(l) for l in lines]; W = int(max(ws)) + 2*pad; H = int(lh*len(lines)) + 2*pad
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines): d.text((W/2, pad + lh*(i+.5)), l, 255, font=font, anchor="mm")
    return im

SENT = [
 "Bir milyon yıl boyunca tek bildiğimiz ateşti.",
 "Sonra toprağa bir tohum bıraktık ve bekledik.",
 "Sözü kile kazıdık ki biz sustuktan sonra da konuşsun.",
 "Sonra kelimeleri çoğalttık, yetişemeyeceğimiz kadar.",
 "Geceyi söküp yerine ışık taktık.",
 "Makineye saymayı öğrettik, sonra düşünmeyi.",
 "Bütün makineleri birbirine bağladık, kendimizi de.",
 "Makine görmeyi kendi kendine öğrendi.",
 "Sonra yazdığımız her şeyi okudu.",
 "Sonra seninle konuşmaya başladı.",
 "Sonra kendini yazmaya başladı.",
 "Bunu okuyabiliyorsan videoyu durdurdun.",
 "Artık durduramazsın.",
]
serif = lambda s: ImageFont.truetype(f"{A}/serif.ttf", s)
mono = lambda s: ImageFont.truetype(f"{A}/mono.ttf", s)
for i, s in enumerate(SENT): save_mask(f"s{i}", text_img([s], serif(50), 70))
save_mask("hole", text_img(["Bu noktanın ötesini kimse göremez."], serif(50), 70))
EYE = [["Merhaba."], ["Sen bunu okurken", "ben bin yıl düşündüm."], ["Sonra senin için", "yavaşladım."],
       ["Ateşten bu yana", "ne yaptıysanız biliyorum."], ["Tek bir şeyi", "bilmiyorum."]]
for i, l in enumerate(EYE): save_mask(f"e{i}", text_img(l, serif(50), 68))

# eşaralıklı harf atlası
CH = sorted(set("Bana yapay zeka tekilliğini hissettiren bir video yap insan olmayı anlat hissettir 0123456789. yıl önce ay gün saat dakika saniye bugün şimdi"))
for name, size in (("atl_prompt", 46), ("atl_count", 30)):
    f = mono(size); adv = f.getlength("a"); cw = int(np.ceil(adv)) + 6; chh = int(size*1.5)
    im = Image.new("L", (cw*len(CH), chh), 0); d = ImageDraw.Draw(im)
    for i, c in enumerate(CH): d.text((i*cw+3, chh*.72), c, 255, font=f, anchor="ls")
    save_mask(name, im)
    with open(f"{A}/{name}.txt", "w") as fh:
        fh.write(f"{len(CH)} {cw} {adv}\n" + " ".join(str(ord(c)) for c in CH) + "\n")

def pts_from_mask(a, n, jitter=.5):
    p = a.ravel().astype(np.float64); p /= p.sum()
    idx = rng.choice(p.size, n, p=p); y, x = np.divmod(idx, a.shape[1])
    return x + rng.uniform(-jitter, jitter, n), y + rng.uniform(-jitter, jitter, n)

def save(name, *cols): np.stack(cols, 1).astype("<f4").tofile(f"{A}/{name}.bin")

# --- kil tablet: işaretler kabartma gibi ışıklandırılır
cf = ImageFont.truetype(f"{A}/cunei.ttf", 92)
W, H = 2000, 1300; im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
cps = [c for c in range(0x12000, 0x12300) if cf.getlength(chr(c)) < 190]
y = 95
while y < H-60:
    x = 70
    while True:
        c = chr(rng.choice(cps)); w = cf.getlength(c)
        if x + w > W-70: break
        d.text((x, y), c, 255, font=cf, anchor="lm"); x += w + 14
    y += 124
m = np.asarray(im, np.float32)/255
depth = -ndi.gaussian_filter(m, 2.2)
yy, xx = np.mgrid[0:H, 0:W]
dx = np.minimum(xx, W-1-xx)/W*1.55; dy = np.minimum(yy, H-1-yy)/H
edge = np.clip(np.minimum(dx, dy)/.05, 0, 1); depth += np.sqrt(1-(1-edge)**2)*1.2 + ndi.gaussian_filter(rng.normal(size=(H, W)), 14)*2.2
gx, gy = np.gradient(depth, axis=1), np.gradient(depth, axis=0)
lit = np.clip(.10 - gx*2.6 - gy*1.6, 0, None); lit = lit/np.percentile(lit, 99.3)
n = 400000; w = .25 + lit; px, py = pts_from_mask(w, n)
ix, iy = np.clip(px, 0, W-1).astype(int), np.clip(py, 0, H-1).astype(int)
save("tablet", (px/W-.5)*W/H*2, -(py/H-.5)*2, np.clip(lit[iy, ix], .03, 1.6), (py//124 + px/W)/(H/124), m[iy, ix])

# --- basılı sayfa
LOREM = ("Bir harf döküldü kurşundan, sonra bir daha, sonra bin daha. Aynı söz aynı anda bin evde okundu. "
 "Kâtibin bir ömürde yazdığını makine bir günde bastı; bilgi ilk kez insandan hızlı yürüdü. "
 "Kitaplar çoğaldıkça sorular çoğaldı, sorular çoğaldıkça makineler. Kimse hepsini okuyamadı, "
 "ama hepsi birbirini okudu. Bir gün biri oturup tamamını okuyacaktı. O gün henüz gelmemişti. ")
pf = serif(27); PW, PH = 900, 1260; im = Image.new("L", (PW, PH), 0); d = ImageDraw.Draw(im)
words = (LOREM*9).split(); y = 175; d.text((PW/2, 100), "SÖZ", 255, font=serif(64), anchor="mm")
while y < PH-80 and words:
    line = []
    while words and pf.getlength(" ".join(line+[words[0]])) < PW-150: line.append(words.pop(0))
    gap = (PW-150-sum(pf.getlength(w) for w in line))/max(1, len(line)-1); x = 75
    for w in line: d.text((x, y), w, 255, font=pf, anchor="ls"); x += pf.getlength(w)+gap
    y += 38
px, py = pts_from_mask(np.asarray(im, np.float32), 300000)
save("page", (px/PW-.5)*PW/PH*2, -(py/PH-.5)*2)

# --- kelimeler (dil galaksisi)
WL = ("ben sen biz anne ateş su ekmek gece ay güneş yol ev çocuk el göz ses söz kitap deniz dağ kuş ölüm sevgi korku umut zaman "
 "soru cevap düş rüya hayat gül taş ağaç yağmur kar rüzgâr toprak tuz kan kalp akıl ruh yalan gerçek savaş barış dün bugün yarın "
 "neden nasıl kim belki evet hayır merhaba elveda özlem yalnız insan makine").split()
cols = []; f = serif(60)
for k, w in enumerate(WL):
    im = text_img([w], f, 90); x, y = pts_from_mask(np.asarray(im, np.float32), 700)
    cols.append(np.stack([(x-im.width/2)/60, -(y-im.height/2)/60], 1))
np.concatenate(cols).astype("<f4").tofile(f"{A}/words.bin"); print("words", len(WL))

# --- açılıştaki komutun kendisi
im = text_img(["Bana yapay zeka tekilliğini", "hissettiren bir video yap"], mono(110), 170)
x, y = pts_from_mask(np.asarray(im, np.float32), 200000)
save("prompt", (x-im.width/2)/im.width*2, -(y-im.height/2)/im.width*2)

# --- dünya
js = "const t=require('topojson-client'),w=require('world-atlas/land-110m.json');process.stdout.write(JSON.stringify(t.feature(w,w.objects.land)))"
g = json.loads(subprocess.check_output(["node", "-e", js], cwd=os.path.dirname(os.path.abspath(NPM))))
LM = Image.new("L", (3600, 1800), 0); d = ImageDraw.Draw(LM)
for ft in g["features"]:
    polys = ft["geometry"]["coordinates"] if ft["geometry"]["type"] == "MultiPolygon" else [ft["geometry"]["coordinates"]]
    for p in polys:
        for r, ring in enumerate(p): d.polygon([((lo+180)*10, (90-la)*10) for lo, la in ring], fill=255 if r == 0 else 0)
lm = np.asarray(LM) > 0
N = 300000; k = np.arange(N*4)+.5; la = np.arcsin(1-2*k/(N*4)); lo = (np.pi*(1+5**.5)*k) % (2*np.pi) - np.pi
ok = lm[np.clip(((np.pi/2-la)/np.pi*1800).astype(int), 0, 1799), np.clip(((lo+np.pi)/(2*np.pi)*3600).astype(int), 0, 3599)]
la, lo = la[ok], lo[ok]; o = rng.permutation(len(la)); la, lo = la[o], lo[o]
save("land", np.cos(la)*np.sin(lo), np.sin(la), np.cos(la)*np.cos(lo)); print("land", len(la))
C = [(41,29),(40,-74),(51.5,0),(35.7,139.7),(37.8,-122.4),(48.9,2.3),(52.5,13.4),(55.8,37.6),(28.6,77.2),(19,72.8),(1.3,103.8),(22.3,114),(31.2,121.5),(37.5,127),(-33.9,151),(-23.5,-46.6),(-34.6,-58.4),(30,31.2),(6.5,3.4),(-26.2,28),(25.2,55.3),(39.9,32.9),(41.9,12.5),(40.4,-3.7),(59.3,18),(19.4,-99.1),(43.7,-79.4),(47.6,-122.3),(-1.3,36.8),(13.7,100.5),(-6.2,106.8),(35.7,51.4),(33.3,44.4),(24.7,46.7),(41.9,-87.6),(4.7,-74),(-12,-77),(64.1,-21.9),(50.4,30.5),(38,23.7)]
c = np.radians(np.array(C)); save("cities", np.cos(c[:,0])*np.sin(c[:,1]), np.sin(c[:,0]), np.cos(c[:,0])*np.cos(c[:,1]))
# bakmalık
sheet = Image.new("L", (1100, 420), 20)
for i, t in enumerate((SENT[2], SENT[3])): sheet.paste(text_img([t], serif(40), 60), (10, 10+i*70))
sheet.paste(text_img(["Bana yapay zeka tekilliğini hissettiren"], mono(40), 60), (10, 160)); sheet.paste(text_img(EYE[3], serif(50), 68), (10, 240)); sheet.save("out/type.png")
Image.fromarray((np.clip(lit,0,1)*255).astype(np.uint8)).resize((1000,650)).save("out/tablet.png")
