"""Geminin ileti ekranı: annenin gönderdikleri. Delik yaklaştıkça iletiler gittikçe sık gelir, yanındaki yıl çemberi gittikçe hızlı döner.

python iletiler.py il --gecis yansima.png --cikti klasor [--faz 0/2] [--kareler 10,20]
"""
import math, os, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
YER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, YER)
import evsahne as E, harf
W, H, FPS = 1920, 804, 24; SURE = dict(il=22.); yay = E.yay; TW, TH = 2560, 1200
AY = "OCAK ŞUBAT MART NİSAN MAYIS HAZİRAN TEMMUZ AĞUSTOS EYLÜL EKİM KASIM ARALIK".split()
ILETI = [(1.1, 2126.78, "Gidişini izledim. Işık açık."), (4.6, 2128.34, "Ağaç çiçek açtı. Işık açık."), (7.9, 2130.96, "Bu gece kar yağdı. Işık açık."), (10.9, 2133.56, "Dizlerim ağrıyor biraz. Işık açık.")]
_t, _y = 13.3, 2134.2
for _i in range(40): ILETI.append((_t, _y, "Işık açık.")); _t += max(1.55 * .80 ** _i, .085); _y += .43 + .015 * (_i % 5)
ILETI = [q for q in ILETI if q[0] < 21.6]


def tarih(y): a = int((y % 1) * 12); return f"{int((y * 365.25) % 28) + 1:02d} {AY[a]} {int(y)}"


def yil(t):
    """Ekrandaki yılın sürekli hâli (çemberdeki nokta için)."""
    T = [0.] + [q[0] for q in ILETI]; Y = [2126.5] + [q[1] for q in ILETI]; return float(np.interp(t, T, Y))


class Ekran:
    def __init__(self, g):
        f = lambda ad, p: [ImageFont.truetype(y, p) for y in harf.TIP[ad]]; self.F = dict(b=f("bilgi2", 40), t=f("bilgi", 44), m=f("ana", 86), k=f("bilgi", 34), y=f("bilgi", 120)); self.C = {k: [set(__import__("fontTools.ttLib", fromlist=["TTFont"]).TTFont(y).getBestCmap()) for y in harf.TIP[a]] for k, a in dict(b="bilgi2", t="bilgi", m="ana", k="bilgi", y="bilgi").items()}
        y = cv2.imread(g) if g else None; self.yan = None if y is None else cv2.GaussianBlur(cv2.resize(y[..., ::-1].astype(np.float32) / 255, (W, H), interpolation=cv2.INTER_AREA), (0, 0), 7) ** 2.2
        r = np.random.default_rng(5); self.toz = np.zeros((TH, TW), np.float32); [cv2.circle(self.toz, (int(r.integers(TW)), int(r.integers(TH))), int(r.integers(1, 3)), float(r.random()), -1, cv2.LINE_AA) for _ in range(900)]; [cv2.line(self.toz, (x := int(r.integers(TW)), y_ := int(r.integers(TH))), (x + int(r.integers(-90, 90)), y_ + int(r.integers(-40, 40))), float(.35 * r.random()), 1, cv2.LINE_AA) for _ in range(60)]; self.toz = cv2.GaussianBlur(self.toz, (0, 0), 1.1)
        yy, xx = np.mgrid[0:TH, 0:TW]; self.izgara = (.80 + .20 * ((yy % 4) < 3)) * (.90 + .10 * ((xx % 4) < 3)); self.izgara = self.izgara.astype(np.float32)

    def yaz(self, d, x, y, m, k, renk, ara=0., sag=False):
        F, S = self.F[k], self.C[k]; P = [(c, next((i for i, q in enumerate(S) if ord(c) in q), 0)) for c in m]; en = lambda i: F[P[i][1]].getlength(P[i][0]) + ara if i + 1 == len(P) or P[i + 1][1] != P[i][1] else F[P[i][1]].getlength(P[i][0] + P[i + 1][0]) - F[P[i][1]].getlength(P[i + 1][0]) + ara
        if sag: x -= sum(en(i) for i in range(len(P)))
        for i, (c, j) in enumerate(P): d.text((x, y), c, font=F[j], fill=renk, anchor="ls"); x += en(i)
        return x

    def doku(self, t):
        im = Image.new("RGB", (TW, TH), (3, 7, 9)); d = ImageDraw.Draw(im); TE, SI, SO = (70, 196, 200), (255, 236, 205), (52, 92, 98); self.yaz(d, 250, 150, "GELEN İLETİLER", "b", TE, 7); self.yaz(d, 250, 206, "gönderen: anne  ·  kaynak: ev", "k", SO, 2); d.line([(250, 236), (1750, 236)], fill=(24, 62, 68), width=3)
        n = sum(1 for q in ILETI if q[0] <= t); kay = 0.; R = 178                                # yeni ileti gelince liste yukarı kayar
        for i in range(n): kay = i - max(0., 1 - (t - ILETI[i][0]) / min(.42, .8 * (ILETI[i][0] - ILETI[i - 1][0] if i else 1.))) ** 3 if i == n - 1 else kay
        for i in range(max(0, n - 7), n):
            a, y, m = ILETI[i]; yy = 1010 - (kay - i) * R
            if yy < 330 or yy > TH + 40: continue
            e = t - a; hizli = i > 5; h = len(m) if hizli else int(e * 21); p = float(yay((yy - 300) / 240)) * (1. if i == n - 1 else .50); p *= float(yay(e / .12)); q = tuple(int(3 + (c - 3) * p) for c in SI); s = tuple(int(c * p) for c in TE); self.yaz(d, 250, yy - 88, tarih(y), "t", s, 3); x = self.yaz(d, 250, yy, m[:h], "m", q, 1)
            if i == n - 1 and not hizli and (h < len(m) or (e * 1.6) % 1 < .5): d.rectangle([x + 10, yy - 62, x + 36, yy + 4], fill=tuple(int(c * p) for c in TE))
        cx, cy, r = 2120, 560, 250; Y = yil(t); v = (yil(t + .02) - yil(t - .02)) / .04; a0 = -math.pi / 2 + 2 * math.pi * (Y % 1)      # yıl çemberi
        for i in range(12): a = i * math.pi / 6; d.line([(cx + (r + 22) * math.cos(a), cy + (r + 22) * math.sin(a)), (cx + (r + 40) * math.cos(a), cy + (r + 40) * math.sin(a))], fill=(34, 84, 90), width=4)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(24, 66, 72), width=4); iz = min(.9 + abs(v) * 1.1, 6.1); m_ = 90
        for i in range(m_): u = i / m_; a = a0 - iz * (1 - u); b = a0 - iz * (1 - u - 1.2 / m_); d.line([(cx + r * math.cos(a), cy + r * math.sin(a)), (cx + r * math.cos(b), cy + r * math.sin(b))], fill=tuple(int(c * u ** 1.6) for c in (255, 190, 100)), width=9)
        d.ellipse([cx + r * math.cos(a0) - 17, cy + r * math.sin(a0) - 17, cx + r * math.cos(a0) + 17, cy + r * math.sin(a0) + 17], fill=(255, 226, 170)); g = str(int(Y)); w = sum(self.F["y"][0].getlength(c) for c in g); self.yaz(d, cx - w / 2 - 6, cy + 42, g, "y", (255, 224, 178), 4); w = self.F["k"][0].getlength("EVDE YIL") + 7 * 4; self.yaz(d, cx - w / 2, cy + 104, "EVDE YIL", "k", SO, 4)
        return (np.asarray(im, np.float32) / 255) ** 2.2

    def kare(self, ad, f):
        t = f / FPS; u = float(E.egri(t, (0, 0), (22, 1))); D = self.doku(t) * self.izgara[..., None] * 2.1; ay = float(np.clip(.0, 0, 1)); D += np.float32([.0022, .0040, .0046])
        # ekranın köşeleri: hafif perspektif, ağır ağır yaklaşan kamera
        s = 1.02 + .09 * u; ya = math.radians(-13 + 7 * u); pi = math.radians(4.5 - 1.5 * u); ro = math.radians(-1.6 + 1.2 * u); q = np.array([[-1, -.469], [1, -.469], [1, .469], [-1, .469]]) * 1.0; X = np.stack([q[:, 0], q[:, 1], np.zeros(4)], 1); cy, sy, cp, sp, cr, sr = math.cos(ya), math.sin(ya), math.cos(pi), math.sin(pi), math.cos(ro), math.sin(ro); R = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); X = X @ R.T; z = 2.9 / s + X[:, 2]; k = W * 1.36; P = np.stack([W * (.515 - .03 * u) + X[:, 0] / z * k, H * (.475 + .02 * u) + X[:, 1] / z * k], 1).astype(np.float32); M = cv2.getPerspectiveTransform(np.float32([[0, 0], [TW, 0], [TW, TH], [0, TH]]), P)
        o = cv2.warpPerspective(D, M, (W, H), flags=cv2.INTER_AREA); al = cv2.warpPerspective(np.ones((TH, TW), np.float32), M, (W, H), flags=cv2.INTER_AREA); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); net = np.clip(np.abs(xx / W - .40) * 1.5 - .42, 0, 1) + np.clip(np.abs(yy / H - .60) * 1.1 - .40, 0, 1); b = cv2.GaussianBlur(o, (0, 0), 5.5); net = np.clip(net * 1.6, 0, 1)[..., None]; o = o * (1 - net) + b * net
        cer = np.float32([.012, .014, .015]) * (1 + .9 * np.clip(1 - yy / H, 0, 1))[..., None]; ke = cv2.GaussianBlur(al, (0, 0), 7) * (1 - al); o = o * al[..., None] + cer * (1 - al)[..., None] + ke[..., None] * np.float32([.010, .030, .032]) * 2
        if self.yan is not None:                                           # camdaki yansıma: penceredeki disk, toz ve çizikler onun ışığında görünür
            M2 = np.float32([[1.25, .05, -260 - 60 * u], [-.03, 1.25, -170 + 26 * u]]); y = cv2.warpAffine(self.yan, M2, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)[:, ::-1]; fr = .030 * al[..., None]; to = cv2.warpPerspective(self.toz, M, (W, H), flags=cv2.INTER_AREA)[..., None]; o += y * fr + to * (.035 * cv2.GaussianBlur(y, (0, 0), 60) + .004)
        son = float(yay((22. - t) / .5)) if t > 21.4 else 1.; return E.bitir(np.minimum(np.maximum(o, 0) * float(yay((t + .05) / .8)) * son, 60), f, 81, .22)


if __name__ == "__main__": E.calistir(Ekran, SURE)
