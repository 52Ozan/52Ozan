"""DEVRAN'ın yazı sistemi. Yazılar karelerden ayrı bir katmandır: film kodlanırken üstüne basılır.

İki yazı tipi: Marcellus (anlatım, başlık) ve Jost (tarih, saat, ileti gibi bilgiler). Her harf kendi zamanında, bulanıktan nete ve altın renginden sıcak beyaza gelir.
satir(...) sözlük üretir, Katman onları çizer; baslik(...) ise harfleri diskin düzleminde deliğin çevresinde döndürerek yerine oturtur.
"""
import math, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
YER = os.path.dirname(os.path.abspath(__file__)); TIP = {a: [f"{YER}/yazitipi/{b}{e}.ttf" for e in ("", "-ek")] for a, b in (("ana", "marcellus"), ("bilgi", "jost400"), ("bilgi2", "jost500"))}
W, H = 1920, 804; SICAK, ALTIN, SOLUK = np.float32([.975, .950, .900]), np.float32([1., .73, .36]), np.float32([.72, .74, .76]); _f, _c, _h = {}, {}, {}


def yay(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def cik(x): x = np.clip(x, 0, 1); return 1 - (1 - x) ** 3


def tip(ad, px):
    if (ad, px) not in _f: _f[ad, px] = [ImageFont.truetype(y, px) for y in TIP[ad]]
    for y in TIP[ad]:
        if y not in _c: _c[y] = set(TTFont(y).getBestCmap())
    return _f[ad, px]


def dizi(metin, ad, px, aralik=0., ss=4):
    """Harfler ve yerleri (piksel, satırın solundan); iki yazı tipi dosyasında harfi olanı seçer, çift aralarını (kerning) uygular. *...* arası vurguludur."""
    f = tip(ad, int(round(px * ss))); T, vur = [], False
    for c in metin:
        if c == "*": vur = not vur; continue
        T.append((c, next((k for k, y in enumerate(TIP[ad]) if ord(c) in _c[y]), 0), vur))
    x, o = 0., []
    for i, (c, k, v) in enumerate(T):
        o.append((c, k, v, x / ss)); w = f[k].getlength(c)
        if i + 1 < len(T) and T[i + 1][1] == k: n = T[i + 1][0]; w = f[k].getlength(c + n) - f[k].getlength(n)
        x += w + aralik * px * ss
    return o, (x - aralik * px * ss) / ss


def harf(c, k, ad, px, ss=4):
    """Harfin 0..1 örtüsü, altı bulanıklık basamağında; (basamaklar, sol pay, taban çizgisi)."""
    q = (c, k, ad, round(px, 2))
    if q not in _h:
        p = int(px * .55) + 6; f = tip(ad, int(round(px * ss)))[k]; w = int(f.getlength(c) / ss) + 2 * p + 2; h = int(px * 1.5) + 2 * p; im = Image.new("L", (w * ss, h * ss), 0); ImageDraw.Draw(im).text((p * ss, (p + int(px * 1.05)) * ss), c, 255, font=f, anchor="ls"); m = cv2.resize(np.asarray(im, np.float32) / 255, (w, h), interpolation=cv2.INTER_AREA); _h[q] = [m] + [cv2.GaussianBlur(m, (0, 0), s * px / 66) for s in (1.2, 2.4, 4.4, 7.5, 12.)], p, p + int(px * 1.05)
    return _h[q]


def satir(metin, a, b, y=.845, x=.5, px=66, tip="ana", aralik=.012, hiza="orta", renk=None, adim=.036, gel=.75, git=.7, ac=.018, golge=.62, isi=1., vurgu=ALTIN):
    """a, b: göründüğü ve kaybolduğu an (sn). hiza: orta, sol, sag. ac: ekranda kaldığı sürede harf aralarının açılma payı."""
    return dict(metin=metin, a=a, b=b, y=y, x=x, px=px, tip=tip, aralik=aralik, hiza=hiza, renk=SICAK if renk is None else np.float32(renk), adim=adim, gel=gel, git=git, ac=ac, golge=golge, isi=isi, vurgu=vurgu)


class Katman:
    """Bir karenin yazıları: M örtü, R renk x örtü, I ışıma, G gölge. bas(kare) onları film karesine işler (0..1, ekran uzayı)."""
    def __init__(self): self.M = np.zeros((H, W), np.float32); self.R = np.zeros((H, W, 3), np.float32); self.I = np.zeros((H, W), np.float32); self.G = np.zeros((H, W), np.float32); self.dolu = False

    def damga(self, m, x, y, al, renk, isi, golge):
        """m örtüsünü sol üst köşesi (x, y) olacak biçimde, pikselden küçük kaymayla ekler."""
        x0, y0 = math.floor(x), math.floor(y); fx, fy = x - x0, y - y0; h, w = m.shape; m = cv2.warpAffine(m, np.float32([[1, 0, fx], [0, 1, fy]]), (w + 1, h + 1), flags=cv2.INTER_LINEAR); a, b, c, d = max(0, y0), min(H, y0 + h + 1), max(0, x0), min(W, x0 + w + 1)
        if b <= a or d <= c: return
        m = m[a - y0:b - y0, c - x0:d - x0] * al; self.M[a:b, c:d] += m; self.R[a:b, c:d] += m[..., None] * renk; self.I[a:b, c:d] += m * isi; self.G[a:b, c:d] += m * golge; self.dolu = True

    def satir(self, s, t):
        if not s["a"] - .05 < t < s["b"] + .05: return
        D, L = dizi(s["metin"], s["tip"], s["px"], s["aralik"]); n = max(1, len(D) - 1); u = (t - s["a"]) / (s["b"] - s["a"]); ol = 1 + s["ac"] * (u - .5); ort = L / 2; x0 = s["x"] * W - {"orta": L / 2, "sol": 0., "sag": L}[s["hiza"]]; ort = {"orta": L / 2, "sol": 0., "sag": L}[s["hiza"]]; ad = min(s["adim"], 1.5 / n)
        for i, (c, k, v, x) in enumerate(D):
            if c == " ": continue
            p = (t - s["a"] - i * ad) / s["gel"]; q = (t - (s["b"] - s["git"] - n * ad * .35) - i * ad * .35) / s["git"]; g, e = yay(p), yay(q); al = g * (1 - e)
            if al < .004: continue
            B, pay, tab = harf(c, k, s["tip"], s["px"]); bl = max(5. * (1 - cik(p)) ** 1.3, 3.2 * e * e); j = min(int(bl), 4); m = B[j] + (B[j + 1] - B[j]) * (bl - j); parla = max(0., 1 - (t - s["a"] - i * ad) / 1.5) ** 2; r = (s["vurgu"] if v else s["renk"]); r = r + (ALTIN * 1.12 - r) * parla * .85
            self.damga(m, x0 + ort + (x - ort) * ol - pay, s["y"] * H - tab + s["px"] * (.20 * (1 - cik(p)) - .10 * e), al, r, s["isi"] * (.55 + 1.9 * parla + (.5 if v else 0)), s["golge"])

    def bas(self, c):
        """c: (H, W, 3) 0..1."""
        if not self.dolu: return c
        b = lambda q, k, s: cv2.resize(cv2.GaussianBlur(cv2.resize(q, (W // k, H // k), interpolation=cv2.INTER_AREA), (0, 0), s / k), (W, H), interpolation=cv2.INTER_LINEAR)
        g = np.clip(b(self.G, 4, 11.) * 1.25 + b(self.G, 8, 46.) * 1.15, 0, .82); c = c * (1 - g)[..., None]; A = np.clip(self.M, 0, 1)[..., None]; R = self.R / np.maximum(self.M, 1e-4)[..., None]; k = b(self.I, 4, 9.) * .30 + b(self.I, 8, 38.) * .34; c = 1 - (1 - np.clip(c, 0, 1)) * (1 - np.clip(k, 0, .9)[..., None] * ALTIN * np.float32([1., .82, .62])); return c * (1 - A) + np.clip(R, 0, 1) * A


# ---------------------------------------------------------------- başlık: harfler diskin içinde döner, yerine oturur
class Baslik:
    """Harfler disk düzleminde deliğin çevresinde Kepler hızıyla dolanır (içtekiler önde): önce ışık izleridir, kilit anında okunur, sonra yine savrulur."""
    def __init__(self, metin="DEVRAN", px=190, aralik=.40, y=.835, x=.5):
        D, L = dizi(metin, "ana", px, aralik); m = np.zeros((H + 400, W), np.float32); x0 = x * W - L / 2
        for c, k, v, a in D: B, pay, tab = harf(c, k, "ana", px); h, w = B[0].shape; X, Y = int(round(x0 + a - pay)), int(round(y * H - tab)) + 200; m[Y:Y + h, X:X + w] = np.maximum(m[Y:Y + h, X:X + w], B[0])
        self.m, self.y, self.px = m, y, px

    def __call__(self, s, faz, iz, n=44):
        """s: çekim durumu (kamera). faz: yerinden açısal uzaklık (rad, metnin ortasında). iz: arkasında bıraktığı ışığın uzunluğu (rad). Döner: (keskin örtü, iz ışığı)."""
        if abs(faz) < 1e-4 and iz < 1e-4: return self.m[200:200 + H].copy(), np.zeros((H, W), np.float32)
        tx = 18 / s["mm"]; ty = tx * H / W; G = np.asarray(s["G"], float); A = np.asarray(s["ax"], float); yc = 1 - 2 * (self.y - .35 * self.px / H); d = A[2] + yc * ty * A[1]; rc = np.hypot(*(G[:2] - G[2] / d[2] * d[:2])); g2 = G[:2] / np.hypot(*G[:2])
        def izgara(k):
            w, h = W // k, H // k; X, Y = np.meshgrid((np.arange(w) + .5) / w * 2 - 1, 1 - (np.arange(h) + .5) / h * 2); D = A[2] + X[..., None] * tx * A[0] + Y[..., None] * ty * A[1]; lam = -G[2] / np.minimum(D[..., 2], -1e-4); P = G[:2] + lam[..., None] * D[..., :2]; r = np.hypot(P[..., 0], P[..., 1]); on = (D[..., 2] < -.02) & (lam < 3 * np.linalg.norm(G)); return P, np.minimum((np.maximum(r, 1.) / rc) ** -1.5, 3.2), on, yay(((P @ g2) / rc + .05) / .5).astype(np.float32)      # arka taraf (deliğin ötesi) çizilmez
        def bak(I, f, w, h):
            P, kep, on, _ = I; a = f * kep; c, si = np.cos(a), np.sin(a); x, y = c * P[..., 0] - si * P[..., 1] - G[0], si * P[..., 0] + c * P[..., 1] - G[1]; q = [x * A[i, 0] + y * A[i, 1] - G[2] * A[i, 2] for i in range(3)]; z = np.maximum(q[2], 1e-3); g = (q[2] > .5) & on; u, v = ((q[0] / z / tx + 1) / 2 * W, (1 - q[1] / z / ty) / 2 * H + 200); b = W / w; m = self.m if b < 1.5 else self.kuc; u, v = u / (1 if b < 1.5 else 2) - .5, v / (1 if b < 1.5 else 2) - .5; al = lambda e: cv2.resize(np.where(g, e, -9e3).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR); return cv2.remap(m, al(u), al(v), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        if not hasattr(self, "kuc"): self.kuc = cv2.resize(self.m, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
        I = izgara(2); K = bak(I, faz, W, H) * cv2.resize(I[3], (W, H), interpolation=cv2.INTER_LINEAR); T = np.zeros((H // 2, W // 2), np.float32)
        if iz > 1e-3:
            J = izgara(4)
            for i in range(n): u = (i + .5) / n; T += bak(J, faz + iz * u, W // 2, H // 2) * (1 - u) ** 1.3
            T *= 5.5 / n * float(yay(iz / .14)) * cv2.resize(J[3], (W // 2, H // 2), interpolation=cv2.INTER_LINEAR); T = cv2.GaussianBlur(T, (0, 0), 1.2)      # iz kısaldıkça söner; yoksa harfin üstünde birikip kilit anında sıçrar
        return K, cv2.resize(T, (W, H), interpolation=cv2.INTER_LINEAR)


def baslik_bas(c, K, T, al, isi=1., y=.835, px=190):
    """Keskin harfler ve ışık izleri: harfler üstte sıcak beyaz, altta altın; altlarındaki gazın dokusu içlerinden geçer."""
    b = lambda q, k, s: cv2.resize(cv2.GaussianBlur(cv2.resize(q, (W // k, H // k), interpolation=cv2.INTER_AREA), (0, 0), s / k), (W, H), interpolation=cv2.INTER_LINEAR)
    g = np.clip(b(K, 8, 34.) * 1.05 + b(K, 4, 9.) * .55, 0, .72) * al; l = c.mean(-1); d = l - cv2.GaussianBlur(l, (0, 0), 14); c = c * (1 - g)[..., None]; I = (b(K, 4, 7.) * .30 + b(K, 8, 40.) * .46) * al * isi + b(T, 8, 26.) * al * .5; t = (T * al * isi)[..., None]
    c = 1 - (1 - np.clip(c, 0, 1)) * (1 - np.clip(I, 0, .9)[..., None] * np.float32([1., .64, .32])) * np.exp(-t * np.float32([1.5, .86, .36])); v = np.clip((np.arange(H, dtype=np.float32) + .5 - (y * H - .72 * px)) / (.74 * px), 0, 1)[:, None, None]; R = np.float32([1., .985, .945]) * (1 - v) + np.float32([1., .80, .54]) * v; A = np.clip(K * al, 0, 1)[..., None]; return c * (1 - A) + A * np.clip(R * (.97 + np.clip(d * 1.5, -.16, .14))[..., None], 0, 1)


def baslik_faz(t, gel=(8.6, 12.7), git=(17.0, 19.4)):
    """Başlığın zaman çizelgesi: (açı, iz, örtü). gel: ilk ışıktan kilitlenmeye, git: savrulup sönme."""
    u = np.clip((t - gel[0]) / (gel[1] - gel[0]), 0, 1); v = max(0., (t - git[0]) / (git[1] - git[0])); f = 2.7 * (1 - u) ** 2.6; hiz = 2.7 * 2.6 * (1 - u) ** 1.6 / (gel[1] - gel[0]); return f - 1.5 * v ** 2.3, min(.9, .55 * hiz) + min(.7, 1.6 * v ** 1.5), float(yay((t - gel[0]) / 1.3) * (1 - yay((v - .38) / .6)))


def baslik_isi(t, kilit=12.7):
    """Kilit anında (müziğin vuruşu) harfler bir an ışır, sonra yavaşça durulur."""
    u = t - kilit; return 1 + 1.5 * (math.exp(-(u / .13) ** 2) if u < 0 else math.exp(-u / .65))
