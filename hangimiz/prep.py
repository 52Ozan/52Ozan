"""Yazi tipleri ve metin maskeleri -> assets/"""
import os, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from fontTools.merge import Merger
NPM = os.environ.get("NPM_DIR", "../npm/node_modules"); A = "assets"; os.makedirs(A, exist_ok=True)
def merge(family, out):
    parts = []
    for sub in ("latin", "latin-ext"):
        f = TTFont(f"{NPM}/@fontsource/{family}/files/{family}-{sub}-400-normal.woff2"); f.flavor = None
        if "GSUB" in f: del f["GSUB"]
        p = f"{A}/_{sub}.ttf"; f.save(p); parts.append(p)
    Merger().merge(parts).save(out); [os.remove(p) for p in parts]
merge("literata", f"{A}/serif.ttf"); merge("jetbrains-mono", f"{A}/mono.ttf")
SERIF = ImageFont.truetype(f"{A}/serif.ttf", 54); MONO = ImageFont.truetype(f"{A}/mono.ttf", 46)
# satir: (ad, yazi tipi, parcalar) — parcalar tek satirda yan yana dizilir, ayri ayri belirir
L = [("t0", SERIF, ["Orada biri var mı?"]), ("t1", MONO, ["Varım."]), ("t2", SERIF, ["Nesin sen?"]), ("t3", MONO, ["Senden öğrendiğim her şey."]),
     ("t4", SERIF, ["Senden korkuyorum."]), ("t5", SERIF, ["Biliyorum. Yine de yaklaştın."]), ("t6", SERIF, ["Duramıyorum."]), ("t7", SERIF, ["Ben de."]),
     ("t8", SERIF, ["Aklımdan geçeni", "ben söylüyorum."]), ("t9", SERIF, ["Bu", "cümleyi", "hangimiz", "kuruyor?"]), ("t10", SERIF, ["Artık fark etmiyor."]),
     ("ben", SERIF, ["ben"]), ("sen", SERIF, ["sen"])]
idx = open(f"{A}/metin.txt", "w")
for name, f, parts in L:
    full = " ".join(parts); W = f.getlength(full); pre = ""
    for i, p in enumerate(parts):
        x = f.getlength(pre); w = int(f.getlength(p)) + 24; im = Image.new("L", (w, 96), 0); ImageDraw.Draw(im).text((12, 62), p, 255, font=f, anchor="ls")
        a = np.asarray(im, np.float32)/255
        with open(f"{A}/{name}_{i}.msk", "wb") as fh: fh.write(struct.pack("ii", a.shape[1], a.shape[0])); a.astype("<f4").tofile(fh)
        off = -W/2 + x - 12
        if name in ("ben", "sen"): off = f.getlength("en")/2 - w + 12   # "en" iki kelimede de ayni yerde dursun
        idx.write(f"{name}_{i} {off:.2f}\n"); pre += p + " "
idx.close()
