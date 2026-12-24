"""Arayuz kareleri + final render'i + yazilar + ses -> MP4.
Kullanim: python montaj.py ARAYUZ_KLASORU EXR_KLASORU SES.wav CIKTI.mp4 [ilk son adim onizleme_klasoru]"""
import sys, os, subprocess, functools
from multiprocessing import Pool
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from isle import oku, grade

W, H, FPS = 1920, 1080, 24
UI, FIN = 588, 276
F = "/usr/share/fonts/truetype/montserrat/Montserrat-%s.ttf"
for kok in ("/usr/share/fonts/opentype/montserrat/Montserrat-%s.otf", F):
    if os.path.exists(kok % "Medium"): F = kok; break
LOGO = os.environ.get("BLENDER_LOGO", "")

YAZI = [  # bas, son (sn), x, y, metin
    (0.45, 3.9, 960, 540, "Blender'da\nbir kara delik"),
    (4.85, 8.3, 960, 400, "Ekran kartı olmadan\nrender'ı {SURE} sürdü"),
    (8.95, 14.1, 1215, 540, "Işığı büken şey:\nEinstein'ın denklemleri"),
    (14.85, 17.3, 960, 540, "Interstellar'a selam olsun"),
    (20.2, 23.4, 960, 860, "sonucu bekle!"),
]
SURE_METNI = os.environ.get("SURE_METNI", "saatler")
IMLEC = [  # sn, x, y
    (0.0, 1010, 640), (0.8, 1000, 620), (3.4, 560, 560), (4.3, 600, 520),
    (4.6, 640, 700), (6.2, 880, 830), (7.6, 1130, 800), (8.4, 1180, 760),
    (8.7, 1290, 760), (11.4, 1380, 690), (14.4, 1240, 720),
    (14.6, 980, 640), (15.8, 1060, 520), (17.1, 1527, 52), (17.7, 1528, 53),
    (18.7, 1290, 300), (19.0, 1080, 470), (21.1, 900, 520), (21.7, 880, 540), (24.5, 480, 470),
]

def yumusak(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)

@functools.lru_cache(None)
def yazi_katmani(metin, x, y, punto=50):
    f = ImageFont.truetype(F % "Medium", punto)
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    d.multiline_text((x, y), metin, font=f, fill=255, anchor="mm", align="center", spacing=12)
    a = np.asarray(im, np.float32) / 255
    g = np.asarray(im.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    g2 = np.asarray(im.filter(ImageFilter.GaussianBlur(26)), np.float32) / 255
    golge = np.clip(g * 0.9 + g2 * 1.5, 0, 0.80)
    return a[..., None], golge[..., None]

def yaz(im, metin, x, y, op):
    if op <= 0: return im
    a, g = yazi_katmani(metin, x, y)
    im = im * (1 - g * op)
    return im * (1 - a * op) + 255 * a * op

@functools.lru_cache(None)
def imlec_resmi():
    s = 8; b = 30
    p = [(0, 0), (0, 17), (4, 13.4), (6.6, 19.4), (9.2, 18.3), (6.7, 12.4), (12, 12)]
    im = Image.new("RGBA", (b * s, b * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    q = [((x * 1.25 + 2) * s, (y * 1.25 + 2) * s) for x, y in p]
    d.line(q + [q[0], q[1]], fill=(0, 0, 0, 255), width=int(3.2 * s), joint="curve"); d.polygon(q, fill=(255, 255, 255, 255))
    return np.asarray(im.resize((b, b), Image.LANCZOS), np.float32)

def imlec(im, t):
    k = max(i for i in range(len(IMLEC)) if IMLEC[i][0] <= t); a = IMLEC[k]; b = IMLEC[min(k + 1, len(IMLEC) - 1)]
    u = yumusak((t - a[0]) / max(b[0] - a[0], 1e-6))
    x, y = a[1] + (b[1] - a[1]) * u - 2, a[2] + (b[2] - a[2]) * u - 2
    r = imlec_resmi()
    M = np.float32([[1, 0, x - int(x)], [0, 1, y - int(y)]])
    r = cv2.warpAffine(r, M, (r.shape[1] + 1, r.shape[0] + 1))
    x, y = int(x), int(y); h, w = min(r.shape[0], H - y), min(r.shape[1], W - x)
    al = r[:h, :w, 3:] / 255
    im[y:y + h, x:x + w] = im[y:y + h, x:x + w] * (1 - al) + r[:h, :w, :3] * al
    return im

@functools.lru_cache(None)
def logo_katmani():
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(F % "SemiBold", 46); metin = "Blender ile yapıldı"
    g = d.textlength(metin, font=f)
    L = Image.open(LOGO).convert("RGBA") if LOGO else None
    lw = 0
    if L: L = L.resize((int(74 * L.width / L.height), 74), Image.LANCZOS); lw = L.width + 22
    x = (W - g - lw) / 2
    if L: im.paste(L.getchannel("A"), (int(x), H // 2 - 41))
    d.text((x + lw, H / 2), metin, font=f, fill=255, anchor="lm")
    return (np.asarray(im, np.float32) / 255)[..., None]

def kare(i):
    t = i / FPS
    if i < UI:
        im = cv2.imread(os.path.join(ARG[0], f"u{i:04d}.png"))[..., ::-1].astype(np.float32)
        im = imlec(im, t)
        for a, b, x, y, m in YAZI:
            if a <= t <= b: im = yaz(im, m.replace("{SURE}", SURE_METNI), x, y, yumusak((t - a) / 0.35) * yumusak((b - t) / 0.35))
        im *= yumusak(t / 0.3) * yumusak((UI / FPS - t) / 0.8)
    else:
        k = i - UI + 1; tf = (k - 1) / FPS
        im = oku(os.path.join(ARG[1], f"k{k:04d}.exr"))
        if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)      # hizli deneme
        im = grade(im, 0.9, kare=k).astype(np.float32)
        op = yumusak((tf - 0.55) / 0.5) * yumusak((3.1 - tf) / 0.5)
        if op > 0: a = logo_katmani(); im = im * (1 - a * op) + 245 * a * op
        im *= yumusak((tf + 0.05) / 0.6) * yumusak((FIN / FPS - tf - 0.04) / 0.8)
    return np.clip(im + 0.5, 0, 255).astype(np.uint8)

ARG = sys.argv[1:]
if __name__ == "__main__":
    if len(ARG) > 4:
        for i in range(int(ARG[4]), int(ARG[5]), int(ARG[6])):
            cv2.imwrite(os.path.join(ARG[7], f"o{i:04d}.png"), kare(i)[..., ::-1])
        sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", ARG[2], "-c:v", "libx264", "-preset", os.environ.get("X264", "slow"), "-crf", os.environ.get("CRF", "16"), "-pix_fmt", "yuv420p", "-profile:v", "high",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", ARG[3]], stdin=subprocess.PIPE)
    with Pool(4) as p:
        for im in p.imap(kare, range(UI + FIN), chunksize=4): ff.stdin.write(im.tobytes())
    ff.stdin.close(); sys.exit(ff.wait())
