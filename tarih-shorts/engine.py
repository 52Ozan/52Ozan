"""Belgesel tarzi dikey Shorts motoru.

Arsiv fotograflari -> Ken Burns kamera, sepya film gorunumu, gren, cizik, vinyet,
kelime kelime altyazi, tarih damgasi, alinti karti, flas ve sarsinti.
Cikti: 1080x1920, 30 fps, ham kareler ffmpeg'e borulanir.
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageEnhance

W, H, FPS = 1080, 1920, 30
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = {
    "cap": os.path.join(HERE, "fonts/Oswald-Bold.ttf"),
    "serif": os.path.join(HERE, "fonts/PlayfairDisplay-Black.ttf"),
    "italic": os.path.join(HERE, "fonts/PlayfairDisplay-BoldItalic.ttf"),
    "mono": os.path.join(HERE, "fonts/CourierPrime-Bold.ttf"),
}
GOLD = (236, 200, 120)
RED = (200, 40, 40)
_fc = {}


def font(kind, size):
    k = (kind, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONT[kind], size)
    return _fc[k]


# ------------------------------------------------------------ yardimcilar
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def grade(img, tone=(1.0, 0.86, 0.66), contrast=1.25, bright=1.0):
    """Arsiv fotografini sinematik sepya tonuna cevir."""
    g = ImageOps.grayscale(img.convert("RGB"))
    g = ImageOps.autocontrast(g, cutoff=1)
    g = ImageEnhance.Contrast(g).enhance(contrast)
    a = np.asarray(g).astype(np.float32) / 255.0
    # golgeleri hafif soguk-koyu, isiklari sicak
    sh = np.array([0.10, 0.085, 0.075], np.float32)
    hi = np.array(tone, np.float32)
    rgb = sh[None, None, :] * (1 - a[..., None]) + hi[None, None, :] * a[..., None]
    rgb = np.clip(rgb * bright, 0, 1)
    return Image.fromarray((rgb * 255).astype(np.uint8))


class Source:
    """Bir fotograf: hazirlanmis on plan + bulanik arka plan."""

    def __init__(self, path, mode="auto", crop=None, tone=(1.0, 0.86, 0.66), sharpen=True):
        im = (Image.open(path) if isinstance(path, str) else path).convert("RGB")
        if crop:  # normalize (x0,y0,x1,y1)
            w, h = im.size
            im = im.crop((int(crop[0] * w), int(crop[1] * h), int(crop[2] * w), int(crop[3] * h)))
        im = grade(im, tone)
        if sharpen:
            im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
        self.im = im
        w, h = im.size
        if mode == "auto":
            mode = "fill" if (h / w) > 1.15 else "fit"
        self.mode = mode
        # bulanik arka plan (fit modu icin)
        s = max(W * 1.15 / w, H * 1.15 / h)
        bg = im.resize((int(w * s / 8) + 1, int(h * s / 8) + 1), Image.BILINEAR)
        bg = bg.filter(ImageFilter.GaussianBlur(6))
        bg = bg.resize((int(w * s), int(h * s)), Image.BICUBIC)
        bw, bh = bg.size
        bg = bg.crop(((bw - W) // 2, (bh - H) // 2, (bw - W) // 2 + W, (bh - H) // 2 + H))
        self.bg = np.asarray(ImageEnhance.Brightness(bg).enhance(0.45)).astype(np.float32)
        # yumusak kenarli maske (fit modu)
        m = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(m)
        e = int(min(w, h) * 0.06)
        d.rectangle((e, e, w - e, h - e), fill=255)
        self.mask = m.filter(ImageFilter.GaussianBlur(e * 0.6))


def place(src, zoom, cx, cy, dx=0.0, dy=0.0, ycenter=0.45):
    """Kaynaktan bir kare (float32 HxWx3). cx,cy: normalize odak noktasi."""
    im = src.im
    w, h = im.size
    if src.mode == "fill":
        k = max(W / w, H / h) * zoom
        ox, oy = W / 2 + dx, H / 2 + dy
        # odak noktasi, kadrajin disina tasmayacak sekilde
        hx = W / 2 / k
        hy = H / 2 / k
        px = clamp(cx * w, hx, w - hx) if w > 2 * hx else w / 2
        py = clamp(cy * h, hy, h - hy) if h > 2 * hy else h / 2
        data = (1 / k, 0, px - ox / k, 0, 1 / k, py - oy / k)
        out = im.transform((W, H), Image.AFFINE, data, resample=Image.BICUBIC)
        return np.asarray(out).astype(np.float32)
    # fit: genislige oturt, arka plan bulanik
    k = (W / w) * zoom
    ox, oy = W / 2 + dx, H * ycenter + dy
    px, py = cx * w, cy * h
    data = (1 / k, 0, px - ox / k, 0, 1 / k, py - oy / k)
    fg = im.transform((W, H), Image.AFFINE, data, resample=Image.BICUBIC)
    mk = src.mask.transform((W, H), Image.AFFINE, data, resample=Image.BILINEAR)
    a = np.asarray(mk).astype(np.float32)[..., None] / 255.0
    bg = src.bg
    if dx or dy:
        bg = np.roll(bg, (int(dy * 0.3), int(dx * 0.3)), (0, 1))
    return np.asarray(fg).astype(np.float32) * a + bg * (1 - a)


# ------------------------------------------------------------ film dokusu
class Film:
    def __init__(self, seed=7):
        rng = np.random.default_rng(seed)
        self.rng = rng
        small = [rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32) for _ in range(10)]
        self.grain = [np.asarray(Image.fromarray(g).resize((W, H), Image.BILINEAR)) for g in small]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.60)) ** 2)
        self.vig = np.clip(1.08 - 0.75 * r ** 2.2, 0.18, 1.0)[..., None]
        # alt ve ust kenari altyazi okunurlugu icin hafif karart
        g = np.ones(H, np.float32)
        g[: int(H * 0.18)] *= np.linspace(0.55, 1.0, int(H * 0.18))
        g[int(H * 0.62):] *= np.linspace(1.0, 0.35, H - int(H * 0.62))
        self.grad = g[:, None, None]

    def apply(self, img, f, strength=1.0):
        rng = np.random.default_rng(f * 7919 + 13)
        flick = 1.0 + 0.025 * math.sin(f * 1.7) + rng.uniform(-0.015, 0.015)
        out = img * self.vig * self.grad * flick
        out += self.grain[f % len(self.grain)][..., None] * (9.0 * strength)
        # cizikler
        if rng.random() < 0.35:
            x = int(rng.uniform(40, W - 40))
            wv = rng.uniform(0.6, 1.8)
            col = rng.uniform(-50, 60)
            xs = slice(max(0, x - 2), x + 2)
            out[:, xs, :] += col * wv * 0.5
        # toz lekeleri
        for _ in range(rng.integers(0, 4)):
            x, y = int(rng.uniform(0, W - 8)), int(rng.uniform(0, H - 8))
            s = int(rng.uniform(2, 7))
            out[y:y + s, x:x + s, :] = rng.choice([20.0, 235.0])
        return out


# ------------------------------------------------------------ yazi katmanlari
def wrap_words(words, fnt, maxw, draw):
    lines, cur = [], []
    for wd in words:
        t = " ".join(cur + [wd])
        if cur and draw.textlength(t, font=fnt) > maxw:
            lines.append(cur)
            cur = [wd]
        else:
            cur.append(wd)
    if cur:
        lines.append(cur)
    return lines


def draw_text(layer, xy, text, fnt, fill, stroke=6, shadow=True, alpha=255, anchor="la"):
    d = ImageDraw.Draw(layer)
    if shadow:
        sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((xy[0] + 4, xy[1] + 8), text, font=fnt, fill=(0, 0, 0, int(alpha * 0.7)),
                                anchor=anchor, stroke_width=stroke + 2, stroke_fill=(0, 0, 0, int(alpha * 0.7)))
        sh = sh.filter(ImageFilter.GaussianBlur(8))
        layer.alpha_composite(sh)
        d = ImageDraw.Draw(layer)
    d.text(xy, text, font=fnt, fill=fill + (alpha,), anchor=anchor, stroke_width=stroke,
           stroke_fill=(10, 8, 6, alpha))


class Caption:
    """Kelime kelime beliren altyazi. hl: vurgulanacak kelimeler (altin)."""

    def __init__(self, t0, t1, text, y=1330, size=84, hl=(), red=(), wps=None, times=None):
        self.t0, self.t1, self.text, self.y, self.size = t0, t1, text, y, size
        self.times = times  # seslendirme: her kelimenin baslangic ani (sn)
        self.words = text.split()
        self.hl = {w.lower().strip(".,!?:;'\"") for w in hl}
        self.red = {w.lower().strip(".,!?:;'\"") for w in red}
        span = (t1 - t0) * 0.55
        self.step = min(0.15, span / max(1, len(self.words))) if wps is None else 1 / wps
        f = font("cap", size)
        d = ImageDraw.Draw(Image.new("RGBA", (W, H)))
        self.lines = wrap_words(self.words, f, W - 150, d)
        self.lh = int(size * 1.22)
        self.pos = []  # (x,y,word,idx)
        i = 0
        ytop = y - (len(self.lines) * self.lh) // 2
        for li, ln in enumerate(self.lines):
            lw = d.textlength(" ".join(ln), font=f)
            x = (W - lw) / 2
            for wd in ln:
                self.pos.append((x, ytop + li * self.lh, wd, i))
                x += d.textlength(wd + " ", font=f)
                i += 1
        self._cache = {}

    def word_layer(self, i):
        if i not in self._cache:
            x, y, wd, _ = self.pos[i]
            key = wd.lower().strip(".,!?:;'\"")
            col = GOLD if key in self.hl else (RED if key in self.red else (250, 246, 236))
            f = font("cap", self.size)
            bb = ImageDraw.Draw(Image.new("RGBA", (8, 8))).textbbox((0, 0), wd, font=f, stroke_width=6)
            lw, lh = bb[2] + 40, bb[3] + 50
            L = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
            draw_text(L, (14, 14), wd, f, col, stroke=6)
            self._cache[i] = (L, int(x) - 14, int(y) - 14)
        return self._cache[i]

    def render(self, base, t):
        if not (self.t0 <= t < self.t1):
            return
        out_a = 1.0 - ease((t - (self.t1 - 0.18)) / 0.18)
        for (x, y, wd, i) in self.pos:
            tw = self.times[i] - 0.05 if self.times else self.t0 + i * self.step
            if t < tw:
                break
            p = ease_out((t - tw) / 0.16)
            L, lx, ly = self.word_layer(i)
            a = p * out_a
            if a <= 0.01:
                continue
            s = 1.0 + 0.18 * (1 - p)
            if s != 1.0:
                L2 = L.resize((int(L.width * s), int(L.height * s)), Image.BILINEAR)
                lx2 = lx - (L2.width - L.width) // 2
                ly2 = ly - (L2.height - L.height) // 2 + int(14 * (1 - p))
            else:
                L2, lx2, ly2 = L, lx, ly
            if a < 1:
                al = L2.getchannel("A").point(lambda v: int(v * a))
                L2 = L2.copy()
                L2.putalpha(al)
            base.alpha_composite(L2, (lx2, ly2))


class Stamp:
    """Daktilo ile yazilan tarih/yer damgasi (ust bolum)."""

    def __init__(self, t0, t1, line1, line2="", y=250):
        self.t0, self.t1, self.l1, self.l2, self.y = t0, t1, line1, line2, y

    def render(self, base, t):
        if not (self.t0 <= t < self.t1):
            return
        a = 1.0 - ease((t - (self.t1 - 0.3)) / 0.3)
        n1 = int(clamp((t - self.t0) / 0.045, 0, len(self.l1)))
        n2 = int(clamp((t - self.t0 - len(self.l1) * 0.045 - 0.1) / 0.04, 0, len(self.l2)))
        L = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
        f1 = font("mono", 84)
        f2 = font("mono", 46)
        if n1:
            draw_text(L, (W // 2, 80), self.l1[:n1], f1, GOLD, stroke=5, alpha=int(255 * a), anchor="mm")
        if n1 >= len(self.l1):
            d = ImageDraw.Draw(L)
            lw = int(ease_out((t - self.t0 - len(self.l1) * 0.045) / 0.4) * 700)
            d.rectangle((W // 2 - lw // 2, 140, W // 2 + lw // 2, 145), fill=GOLD + (int(220 * a),))
        if n2:
            draw_text(L, (W // 2, 195), self.l2[:n2], f2, (240, 234, 218), stroke=4, alpha=int(255 * a), anchor="mm")
        base.alpha_composite(L, (0, self.y - 80))


class Quote:
    """Ortada buyuk, italik alinti; arkada karartma."""

    def __init__(self, t0, t1, text, by="", size=78, y=None, color=GOLD):
        self.t0, self.t1, self.text, self.by, self.size = t0, t1, text, by, size
        self.y = y if y is not None else H // 2
        self.color = color
        self._L = None

    def layer(self):
        if self._L is None:
            f = font("italic", self.size)
            d = ImageDraw.Draw(Image.new("RGBA", (W, H)))
            lines = wrap_words(self.text.split(), f, W - 170, d)
            lh = int(self.size * 1.3)
            L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            top = self.y - (len(lines) * lh) // 2
            draw_text(L, (W // 2, top - 70), "“", font("serif", 170), GOLD, stroke=0, anchor="mm")
            for i, ln in enumerate(lines):
                draw_text(L, (W // 2, top + i * lh + lh // 2), " ".join(ln), f, self.color, stroke=4, anchor="mm")
            if self.by:
                draw_text(L, (W // 2, top + len(lines) * lh + 60), "— " + self.by, font("cap", 46),
                          (230, 224, 210), stroke=3, anchor="mm")
            self._L = L
        return self._L

    def render(self, base, t):
        if not (self.t0 <= t < self.t1):
            return
        a = ease((t - self.t0) / 0.5) * (1 - ease((t - (self.t1 - 0.35)) / 0.35))
        dim = Image.new("RGBA", (W, H), (0, 0, 0, int(140 * a)))
        base.alpha_composite(dim)
        L = self.layer()
        if a < 1:
            L = L.copy()
            L.putalpha(L.getchannel("A").point(lambda v: int(v * a)))
        base.alpha_composite(L)


class Big:
    """Ekrana carpan buyuk yazi (rakam, unvan)."""

    def __init__(self, t0, t1, text, sub="", y=860, size=170, color=GOLD, kind="serif"):
        self.t0, self.t1, self.text, self.sub, self.y, self.size, self.color, self.kind = t0, t1, text, sub, y, size, color, kind
        self._L = None

    def layer(self):
        if self._L is None:
            L = Image.new("RGBA", (W, 520), (0, 0, 0, 0))
            f = font(self.kind, self.size)
            d = ImageDraw.Draw(L)
            while d.textlength(self.text, font=f) > W - 110:
                self.size -= 6
                f = font(self.kind, self.size)
            draw_text(L, (W // 2, 200), self.text, f, self.color, stroke=7, anchor="mm")
            if self.sub:
                draw_text(L, (W // 2, 200 + self.size * 0.75), self.sub, font("cap", 62), (240, 234, 220), stroke=5,
                          anchor="mm")
            self._L = L
        return self._L

    def render(self, base, t):
        if not (self.t0 <= t < self.t1):
            return
        p = ease_out((t - self.t0) / 0.28)
        a = clamp((t - self.t0) / 0.12) * (1 - ease((t - (self.t1 - 0.3)) / 0.3))
        L = self.layer()
        s = 1.0 + 0.6 * (1 - p)
        L2 = L.resize((int(W * s), int(L.height * s)), Image.BILINEAR) if s > 1.001 else L.copy()
        if a < 1:
            L2.putalpha(L2.getchannel("A").point(lambda v: int(v * a)))
        base.alpha_composite(L2, ((W - L2.width) // 2, self.y - 200 - (L2.height - L.height) // 2))


class Tag:
    """Sabit kose etiketi (seri adi)."""

    def __init__(self, text, t0=0, t1=999):
        self.text, self.t0, self.t1 = text, t0, t1
        L = Image.new("RGBA", (W, 140), (0, 0, 0, 0))
        f = font("cap", 38)
        d = ImageDraw.Draw(L)
        tw = d.textlength(text, font=f)
        d.rounded_rectangle((W // 2 - tw / 2 - 26, 40, W // 2 + tw / 2 + 26, 100), 12, fill=(150, 25, 25, 215))
        d.text((W // 2, 70), text, font=f, fill=(255, 245, 230, 255), anchor="mm")
        self.L = L

    def render(self, base, t):
        if self.t0 <= t < self.t1:
            base.alpha_composite(self.L, (0, 70))


# ------------------------------------------------------------ cekim + film
class Shot:
    def __init__(self, src, t0, t1, z0=1.0, z1=1.12, c0=(0.5, 0.5), c1=None, ycenter=0.45, xfade=0.35,
                 shake=(), flash=(), tint=None):
        self.src, self.t0, self.t1 = src, t0, t1
        self.z0, self.z1, self.c0 = z0, z1, c0
        self.c1 = c1 or c0
        self.ycenter, self.xfade = ycenter, xfade
        self.shake, self.flash = shake, flash  # [(t, amp, dur)], [(t, dur)]

    def frame(self, t):
        u = ease((t - self.t0) / max(1e-6, self.t1 - self.t0))
        z = self.z0 + (self.z1 - self.z0) * u
        cx = self.c0[0] + (self.c1[0] - self.c0[0]) * u
        cy = self.c0[1] + (self.c1[1] - self.c0[1]) * u
        dx = dy = 0.0
        for (ts, amp, dur) in self.shake:
            if ts <= t < ts + dur:
                k = amp * (1 - (t - ts) / dur) ** 2
                dx += k * math.sin(t * 97.0)
                dy += k * math.cos(t * 83.0)
        return place(self.src, z, cx, cy, dx, dy, self.ycenter)


def render_video(name, shots, overlays, duration, audio_path, out_path, flashes=(), fade_in=0.0, fade_out=0.6,
                 frames=None, stills_dir=None):
    film = Film()
    nf = int(round(duration * FPS))
    todo = frames if frames is not None else range(nf)
    proc = None
    if stills_dir is None:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r",
               str(FPS), "-i", "-", "-i", audio_path, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
               "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
               out_path]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in todo:
        t = f / FPS
        # mevcut cekim + bir sonrakine capraz gecis
        cur = None
        for s in shots:
            if s.t0 <= t < s.t1:
                cur = s
        if cur is None:
            cur = shots[-1] if t >= shots[-1].t0 else shots[0]
        img = cur.frame(t)
        idx = shots.index(cur)
        if idx + 1 < len(shots):
            nx = shots[idx + 1]
            if t > nx.t0 - nx.xfade and nx.xfade > 0:
                a = ease((t - (nx.t0 - nx.xfade)) / nx.xfade)
                img = img * (1 - a) + nx.frame(t) * a
        img = film.apply(img, f)
        # flas
        fl = 0.0
        for (ts, dur) in list(flashes) + [x for s in shots for x in s.flash]:
            if ts <= t < ts + dur:
                fl = max(fl, 1 - (t - ts) / dur)
        if fl > 0:
            img = img * (1 - fl) + 255 * fl
        # karartma
        k = 1.0
        if fade_in > 0:
            k *= ease(t / fade_in)
        if fade_out > 0:
            k *= 1 - ease((t - (duration - fade_out)) / fade_out)
        img = np.clip(img * k, 0, 255).astype(np.uint8)
        base = Image.fromarray(img).convert("RGBA")
        for o in overlays:
            o.render(base, t)
        out = base.convert("RGB")
        if stills_dir:
            out.save(os.path.join(stills_dir, f"{name}_{f:04d}.jpg"), quality=88)
        else:
            proc.stdin.write(out.tobytes())
        if f % 60 == 0:
            print(f"  {name}: kare {f}/{nf}", flush=True)
    if proc:
        proc.stdin.close()
        proc.wait()


def pocket_watch(cracked=False, size=1600):
    """Kodla cizilmis eski cep saati (sepya tonlamadan once)."""
    S = size
    im = Image.new("RGB", (S, int(S * 1.78)), (40, 32, 26))
    d = ImageDraw.Draw(im)
    cx, cy, R = S // 2, int(S * 1.0), int(S * 0.42)
    # kordon zinciri
    for i in range(14):
        x = cx + int(math.sin(i * 0.5) * 30) - i * 8
        y = cy - R - 150 - i * 38
        d.ellipse((x - 22, y - 14, x + 22, y + 14), outline=(150, 120, 70), width=8)
    # kurma kolu
    d.rounded_rectangle((cx - 45, cy - R - 120, cx + 45, cy - R + 10), 16, fill=(160, 130, 80), outline=(60, 45, 30), width=6)
    d.ellipse((cx - 80, cy - R - 190, cx + 80, cy - R - 70), outline=(170, 140, 90), width=22)
    # kasa
    for k in range(40, 0, -1):
        c = int(90 + 120 * (1 - k / 40))
        d.ellipse((cx - R - k, cy - R - k, cx + R + k, cy + R + k), fill=(c, int(c * 0.8), int(c * 0.5)))
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(236, 228, 208), outline=(70, 55, 35), width=10)
    d.ellipse((cx - R + 40, cy - R + 40, cx + R - 40, cy + R - 40), outline=(60, 50, 40), width=4)
    # dakika cizgileri + romen rakamlari
    rom = ["XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI"]
    fr = ImageFont.truetype(FONT["serif"], int(R * 0.17))
    for m in range(60):
        a = m / 60 * 2 * math.pi
        r0 = R - 48 if m % 5 else R - 70
        d.line((cx + math.sin(a) * r0, cy - math.cos(a) * r0, cx + math.sin(a) * (R - 40), cy - math.cos(a) * (R - 40)),
               fill=(40, 35, 30), width=6 if m % 5 == 0 else 3)
    for h in range(12):
        a = h / 12 * 2 * math.pi
        r1 = R - 150
        d.text((cx + math.sin(a) * r1, cy - math.cos(a) * r1), rom[h], font=fr, fill=(30, 26, 22), anchor="mm")
    # alt kadran
    d.ellipse((cx - 90, cy + R * 0.38 - 90, cx + 90, cy + R * 0.38 + 90), outline=(50, 45, 40), width=4)
    # akrep yelkovan (4:30 civari - safak taarruzu)
    def hand(a, ln, w):
        d.line((cx, cy, cx + math.sin(a) * ln, cy - math.cos(a) * ln), fill=(25, 22, 30), width=w)
    hand((4.5 / 12) * 2 * math.pi, R * 0.5, 20)
    hand((30 / 60) * 2 * math.pi + 0.02, R * 0.78, 12)
    d.ellipse((cx - 26, cy - 26, cx + 26, cy + 26), fill=(25, 22, 30))
    # cam parlamasi
    gl = Image.new("L", im.size, 0)
    ImageDraw.Draw(gl).ellipse((cx - R * 0.8, cy - R * 0.9, cx - R * 0.1, cy - R * 0.35), fill=70)
    gl = gl.filter(ImageFilter.GaussianBlur(40))
    im = Image.composite(Image.new("RGB", im.size, (255, 255, 255)), im, gl)
    if cracked:
        d = ImageDraw.Draw(im)
        rng = np.random.default_rng(4)
        ox, oy = cx + R * 0.22, cy - R * 0.18
        for k in range(16):
            a = rng.uniform(0, 2 * math.pi)
            x, y = ox, oy
            for s in range(rng.integers(3, 7)):
                ln = rng.uniform(40, 130)
                a += rng.uniform(-0.5, 0.5)
                nx, ny = x + math.cos(a) * ln, y + math.sin(a) * ln
                if (nx - cx) ** 2 + (ny - cy) ** 2 > (R - 10) ** 2:
                    break
                d.line((x, y, nx, ny), fill=(250, 250, 250), width=4)
                d.line((x + 3, y + 3, nx + 3, ny + 3), fill=(20, 18, 16), width=3)
                x, y = nx, ny
        d.ellipse((ox - 34, oy - 34, ox + 34, oy + 34), fill=(30, 26, 22))
        d.ellipse((ox - 16, oy - 16, ox + 16, oy + 16), fill=(120, 110, 100))
        # egilmis yelkovan
    return im.filter(ImageFilter.GaussianBlur(1.2))


def telegram(lines, header="TELGRAF", meta="METRİSTEPE · 1 NİSAN 1921", sign="İSMET", size=1400):
    """Kodla cizilmis eski telgraf kagidi."""
    S = size
    Hh = int(S * 1.78)
    rng = np.random.default_rng(11)
    # kagit dokusu
    base = np.full((Hh, S, 3), (226, 214, 186), np.float32)
    nz = rng.normal(0, 1, (Hh // 8, S // 8)).astype(np.float32)
    nz = np.asarray(Image.fromarray(nz).resize((S, Hh), Image.BICUBIC))
    base += nz[..., None] * 9
    yy, xx = np.mgrid[0:Hh, 0:S].astype(np.float32)
    r = np.sqrt(((xx - S / 2) / (S * 0.6)) ** 2 + ((yy - Hh / 2) / (Hh * 0.6)) ** 2)
    base *= np.clip(1.08 - 0.35 * r ** 2, 0.55, 1)[..., None]
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    m = int(S * 0.08)
    top = int(Hh * 0.22)
    d.rectangle((m, top, S - m, Hh - int(Hh * 0.18)), outline=(90, 60, 40), width=6)
    d.rectangle((m + 14, top + 14, S - m - 14, Hh - int(Hh * 0.18) - 14), outline=(90, 60, 40), width=2)
    fh = ImageFont.truetype(FONT["serif"], int(S * 0.11))
    d.text((S // 2, top + int(S * 0.13)), header, font=fh, fill=(110, 40, 30), anchor="mm")
    fm = ImageFont.truetype(FONT["mono"], int(S * 0.038))
    d.text((S // 2, top + int(S * 0.24)), meta, font=fm, fill=(60, 45, 35), anchor="mm")
    d.line((m + 60, top + int(S * 0.29), S - m - 60, top + int(S * 0.29)), fill=(90, 60, 40), width=3)
    ft = ImageFont.truetype(FONT["mono"], int(S * 0.052))
    y = top + int(S * 0.37)
    dd = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for para in lines:
        for ln in wrap_words(para.split(), ft, S - 2 * m - 140, dd):
            d.text((m + 70, y), " ".join(ln), font=ft, fill=(30, 26, 30))
            y += int(S * 0.075)
        y += int(S * 0.03)
    d.text((S - m - 80, y + int(S * 0.05)), sign, font=ImageFont.truetype(FONT["mono"], int(S * 0.06)),
           fill=(30, 26, 30), anchor="rm")
    # damga
    st = Image.new("RGBA", (420, 420), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.ellipse((10, 10, 410, 410), outline=(150, 30, 30, 170), width=14)
    sd.ellipse((50, 50, 370, 370), outline=(150, 30, 30, 150), width=5)
    sd.text((210, 210), "ANKARA", font=ImageFont.truetype(FONT["cap"], 70), fill=(150, 30, 30, 170), anchor="mm")
    st = st.rotate(-18, resample=Image.BICUBIC)
    im.paste(st, (m + 40, Hh - int(Hh * 0.18) - 470), st)
    return im.filter(ImageFilter.GaussianBlur(0.8))
