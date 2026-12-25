"""Katmanları birleştirir: kara delik + gemi, mercek ışıması, renk (Blender'ın AgX'i), yazı, gren."""
import os, sys, math
import numpy as np, cv2
import PyOpenColorIO as O
from PIL import Image, ImageDraw, ImageFont
YER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(YER, "..", "blender"))
import cekimler as C
BLENDER = os.environ.get("BLENDER_VERI", "/opt/blender/5.3"); FONT = os.path.join(YER, "font")
CFG = O.Config.CreateFromFile(f"{BLENDER}/datafiles/colormanagement/config.ocio")
_t = O.DisplayViewTransform(src="Linear Rec.709", display="sRGB", view="AgX"); _v = O.LegacyViewingPipeline(); _v.setDisplayViewTransform(_t); _v.setLooksOverrideEnabled(True); _v.setLooksOverride("AgX - High Contrast")
AGX = _v.getProcessor(CFG, CFG.getCurrentContext()).getDefaultCPUProcessor()


def agx(a): b = np.ascontiguousarray(a, np.float32).copy(); AGX.applyRGB(b); return np.clip(b, 0, 1)


def isima(img, mik=.12, serit=.012, dikey=1.4):
    """Mercek ışıması: geniş ölçekli saçılma + çok hafif yatay (anamorfik) çizgi."""
    h, w = img.shape[:2]; s = w / 1920; acc = np.zeros_like(img)
    for sig, k in ((3, .34), (10, .26), (34, .2), (110, .2)):
        f = max(1, int(sig * s / 3)); sm = cv2.resize(img, (max(1, w // f), max(1, h // f)), interpolation=cv2.INTER_AREA); sm = cv2.GaussianBlur(sm, (0, 0), max(.3, sig * s / f)); acc += k * cv2.resize(sm, (w, h), interpolation=cv2.INTER_CUBIC)
    o = img * (1 - mik) + acc * mik
    if serit > 0:
        f = 4; sm = cv2.resize(np.maximum(img - 2.5, 0), (w // f, h // f), interpolation=cv2.INTER_AREA); sm = cv2.GaussianBlur(sm, (0, 0), sigmaX=150 * s / f, sigmaY=max(.35, dikey * s / f))
        o += serit * 6 * cv2.resize(sm, (w, h), interpolation=cv2.INTER_LINEAR) * np.array([.55, .8, 1.25], np.float32)
    return np.maximum(o, 0)


_f = {}
def _font(px, kal=300):
    if (px, kal) not in _f: _f[(px, kal)] = [ImageFont.truetype(f"{FONT}/jost-{s}-{kal}-normal.woff", px) for s in ("latin", "latin-ext")]
    return _f[(px, kal)]
def yazi(W, H, metin, px, x, y, aralik=.0, kal=300, hiza="orta"):
    """Harf harf dizilmiş yazının 0..1 maskesi (x, y: ekran oranı; taban çizgisi ortalı)."""
    ss = 3; px = max(6, int(round(px * W / 1920 * ss))); L, X = _font(px, kal); im = Image.new("L", (W * ss, int(px * 2)), 0); d = ImageDraw.Draw(im); gen = []
    for c in metin: f = X if c in "ğĞşŞİ" else L; gen.append((c, f, f.getlength(c)))
    top = sum(g for *_, g in gen) + aralik * px * (len(gen) - 1); q = x * W * ss - (top / 2 if hiza == "orta" else top if hiza == "sag" else 0)
    for c, f, g in gen: d.text((q, px * 1.35), c, 255, font=f, anchor="ls"); q += g + aralik * px
    m = np.asarray(im.resize((W, im.height // ss), Image.LANCZOS), np.float32) / 255; o = np.zeros((H, W), np.float32); y0 = int(y * H - m.shape[0] * .62); a, b = max(0, y0), min(H, y0 + m.shape[0]); o[a:b] = m[a - y0:b - y0]; return o
def belir(t, a, b, g=.7, c=.7): return C.yay((t - a) / g) * (1 - C.yay((t - b + c) / c))

SOL = (30, .055, .90, .02, 300, "sol")
YAZI = {"a1": [(3.4, 8.6, "Önce yalnızca yıldızlar büküldü.") + SOL],
        "c1": [(2.2, 8.6, "YELKOVAN", 74, .225, .285, .42, 300), (3.1, 8.6, "OLAY UFKUNA DÜŞÜŞ", 19, .225, .372, .50, 400)],
        "c4": [(4.6, 11.2, m, 30, .5335, lambda t, d=d: .338 - .0083 * (t - 4.5) + d, .02, 300, "orta") for m, d in (("Derinlik,", -.028), ("zamanın yavaşlamasıdır.", .028))],
        "a3": [(1.8, 7.0, "Işık burada kendi çevresinde döner.", 30, .945, .90, .02, 300, "sag")],
        "c6": [(3.2, 9.8, "Dışarıdan bakan için bu düşüş hiç bitmez.", 30, .595, .27, .02, 300, "orta")],
        "c7": [(7.5, 11.5, "Ufkun kıyısında bütün evren tek bir noktaya sığar.") + SOL],
        "a4": [(2.2, 7.6, "Ötesinde yön yok, yalnızca zaman var.", 30, .5, .90, .02, 300, "orta")]}


def bulanik(g, x0, y0, s, s1, W):
    """Uzaktaki geminin deklanşör açıkken (yarım kare) ekranda aldığı yol kadar bulanıklığı."""
    def p(s): d = s["ax"] @ (np.asarray(s["gemi"], float) - np.asarray(s["kam"], float)); return np.array([d[0], -d[1]]) / d[2] / s["tanx"] * W / 2, d[2]
    (a, d), (b, _) = p(s), p(s1); v = b - a; L = float(np.hypot(*v))
    if s.get("ic") or d < 45 or L < .6: return g, x0, y0
    m = int(math.ceil(L)) + 2; g = cv2.copyMakeBorder(g, m, m, m, m, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0)); n = min(24, int(math.ceil(L * 1.5)) + 1); o = np.zeros_like(g); h, w = g.shape[:2]
    for k in range(n): u = k / (n - 1); o += cv2.warpAffine(g, np.float32([[1, 0, v[0] * u], [0, 1, v[1] * u]]), (w, h), flags=cv2.INTER_LINEAR)
    return o / n, x0 - m, y0 - m


def var_mi(kls, ad, f):
    """Kare çekilmiş mi, ya da yakın komşularından üretilebilir mi (seyrek çekilen kabin çekimleri)?"""
    v = lambda k: os.path.exists(f"{kls}/{ad}_{k:04d}_g.npz"); return v(f) or (any(v(f - k) for k in range(1, 5)) and any(v(f + k) for k in range(1, 5)))


def katman(kls, ad, f):
    p = lambda k: f"{kls}/{ad}_{k:04d}_g.npz"
    if os.path.exists(p(f)): q = np.load(p(f)); return np.nan_to_num(q["g"].astype(np.float32)), int(q["yer"][0]), int(q["yer"][1])
    i = next(k for k in range(f - 1, f - 9, -1) if os.path.exists(p(k))); j = next(k for k in range(f + 1, f + 9) if os.path.exists(p(k))); u = (f - i) / (j - i)
    (a, ax, ay), (b, bx, by) = katman(kls, ad, i), katman(kls, ad, j); x0, y0 = min(ax, bx), min(ay, by); h, w = max(ay + a.shape[0], by + b.shape[0]) - y0, max(ax + a.shape[1], bx + b.shape[1]) - x0      # eksik kare: çekilmiş en yakın iki kare, aradaki konumuna göre
    A, B = np.zeros((h, w, 4), np.float32), np.zeros((h, w, 4), np.float32); A[ay - y0:ay - y0 + a.shape[0], ax - x0:ax - x0 + a.shape[1]] = a; B[by - y0:by - y0 + b.shape[0], bx - x0:bx - x0 + b.shape[1]] = b
    T = lambda q: np.dstack([np.log1p(np.maximum(q[..., :3], 0) * 4), q[..., 3]]); A, B = T(A), T(B); gri = lambda t: np.clip((t[..., :3] @ np.float32([.3, .59, .11])) * 95 + t[..., 3] * 24, 0, 255).astype(np.uint8); d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); F, G = d.calc(gri(A), gri(B), None), d.calc(gri(B), gri(A), None)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); o = (1 - u) * cv2.remap(A, xx - u * F[..., 0], yy - u * F[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE) + u * cv2.remap(B, xx - (1 - u) * G[..., 0], yy - (1 - u) * G[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    o[..., :3] = np.expm1(np.maximum(o[..., :3], 0)) * .25; o[..., 3] = np.clip(o[..., 3], 0, 1); return o, x0, y0


def duragan(kls, ad, f, R=2):
    """Az örnekli gemi katmanının kareler arası titremesini giderir: komşu kareler optik akışla bu kareye taşınıp, uyuştukları yerde ortalanır."""
    g, x0, y0 = katman(kls, ad, f); var = lambda k: f + k >= 0 and os.path.exists(f"{kls}/{ad}_{f + k:04d}_g.npz"); K = [(k, *katman(kls, ad, f + k)) for yon in (-1, 1) for k in [yon * m for m in range(1, 5) if var(yon * m)][:R]] if R else []; K = [q for q in K if q[1].shape[0] > 1]
    if g.shape[0] < 2 or not K: return g, x0, y0
    h, w = g.shape[:2]; T = lambda a: np.log1p(np.maximum(a[..., :3], 0) * 4); gri = lambda t, a: np.clip((t @ np.float32([.3, .59, .11])) * 95 + a * 24, 0, 255).astype(np.uint8); t0 = T(g); g0 = gri(t0, g[..., 3]); A = np.dstack([t0, g[..., 3]]); top, agir = A * 1.0, np.ones((h, w, 1), np.float32)
    akis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for k, b, bx, by in K:
        c = np.zeros((h, w, 4), np.float32); ox, oy = bx - x0, by - y0; X0, Y0, X1, Y1 = max(0, ox), max(0, oy), min(w, ox + b.shape[1]), min(h, oy + b.shape[0])
        if X1 - X0 < 8 or Y1 - Y0 < 8: continue
        p = b[Y0 - oy:Y1 - oy, X0 - ox:X1 - ox]; c[Y0:Y1, X0:X1, :3] = T(p); c[Y0:Y1, X0:X1, 3] = p[..., 3]; F = akis.calc(g0, gri(c[..., :3], c[..., 3]), None); c = cv2.remap(c, xx + F[..., 0], yy + F[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
        fark = cv2.GaussianBlur(np.abs(c - A).max(-1), (0, 0), 1.2); u = (np.exp(-(fark / .17) ** 2) * (.9 if abs(k) == 1 else .7))[..., None]; top += c * u; agir += u
    o = top / agir; o[..., :3] = np.expm1(np.maximum(o[..., :3], 0)) * .25; o[..., 3] = np.clip(o[..., 3], 0, 1); return o, x0, y0


def birlestir(kls, ad, f, W=None, ham=False, yazili=True, durult=2):
    yol = f"{kls}/{ad}_{f:04d}_z.npy"; z = np.load(next(y for y in [f"{kls}/{ad}_{f - k:04d}_z.npy" for k in range(9)] if os.path.exists(y))).astype(np.float32); g, x0, y0 = duragan(kls, ad, f, durult); h, w = z.shape[:2]; t = f / C.FPS; s = C.durum(ad, t)
    if not os.path.exists(yol): assert s.get("ic"), f"arka plan karesi yok: {yol}"
    z = np.nan_to_num(z, nan=0, posinf=60, neginf=0)
    if g.shape[0] > 1:
        g, x0, y0 = bulanik(g, x0, y0, s, C.durum(ad, min(t + .5 / C.FPS, C.SURE[ad])), w)
        if "kay" in s:       # gemi katmanını karede kaydır (piksel, 1920'ye göre; kesirli kısmı da uygulanır)
            k = np.asarray(s["kay"], float) * w / 1920; n = np.floor(k).astype(int); k = k - n; g = cv2.warpAffine(cv2.copyMakeBorder(g, 0, 1, 0, 1, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0)), np.float32([[1, 0, k[0]], [0, 1, k[1]]]), (g.shape[1] + 1, g.shape[0] + 1), flags=cv2.INTER_LINEAR); x0 += int(n[0]); y0 += int(n[1])
        g = g[max(0, -y0):, max(0, -x0):]; x0, y0 = max(0, x0), max(0, y0); gh, gw = min(g.shape[0], h - y0), min(g.shape[1], w - x0); g = g[:gh, :gw]; rgb, a = g[..., :3], np.clip(g[..., 3:4], 0, 1)
        if "kizar" in s:   # kütleçekimsel kırmızıya kayma: mavi önce söner, sonra yeşil, en son kırmızı
            k = s["kizar"]; rgb = rgb * np.array([min(1.25, 1.35 / k ** .55), 1 / k ** 1.05, 1 / k ** 1.55], np.float32)
        z[y0:y0 + gh, x0:x0 + gw] = z[y0:y0 + gh, x0:x0 + gw] * (1 - a) + rgb
    z = np.minimum(z * s["poz"], 40.)
    if ham: return z
    o = isima(z, s.get("mercek", .12), dikey=s.get("dikey", 1.4))
    if s.get("parla", 0) > 0:       # iç ufuk: ışık halkadan taşar, bütün kareyi yutar
        k = s["parla"]; sm = cv2.GaussianBlur(cv2.resize(z, (w // 16, h // 16), interpolation=cv2.INTER_AREA), (0, 0), (40 + 260 * k) * w / 1920 / 16); o += cv2.resize(sm, (w, h), interpolation=cv2.INTER_CUBIC) * (7 * k ** 2) + 14 * k ** 5 * np.array([.42, .72, 1.3], np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); r2 = ((xx / w - .5) ** 2 + ((yy / h - .5) * h / w) ** 2) * 4; o *= (1 - .20 * r2)[..., None]
    c = agx(o); b = c.copy()     # belli belirsiz renk sapması (kenarlarda)
    for k, m in ((0, 1.0006), (2, .9994)): M = np.float32([[m, 0, w / 2 * (1 - m)], [0, m, h / 2 * (1 - m)]]); b[..., k] = cv2.warpAffine(c[..., k], M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    c = b; D = C.SURE[ad]
    for y in YAZI.get(ad, []) if yazili else ():
        a, e, m, px, X, Y, ar, kal = y[:8]; A = belir(t, a, e); Y = Y(t) if callable(Y) else Y
        if A > 0:
            M = yazi(w, h, m, px, X, Y, ar + (.05 * (t - a) / (e - a) if px > 60 else 0), kal, y[8] if len(y) > 8 else "orta"); gol = cv2.GaussianBlur(M, (0, 0), (9 if px > 60 else 15) * w / 1920); c = c * (1 - (.55 if px > 60 else .80) * A * np.clip(gol * (1.6 if px > 60 else 3.2), 0, 1))[..., None]; c = c * (1 - M * A)[..., None] + np.array([.97, .95, .91], np.float32) * (M * A)[..., None]
    gr = np.random.default_rng(f * 7 + ord(ad[0]) * 100003 + ord(ad[1])).normal(0, 1, (h, w)).astype(np.float32); gr = cv2.GaussianBlur(gr, (0, 0), .55); l = c.mean(-1); c = c + (gr * (.010 + .016 * np.clip(l * (1 - l) * 4, 0, 1)))[..., None]
    k = 1.
    if ad == "a1": k = C.yay(t / 3.2)
    if ad == "c7": k = 1 - C.yay((t - D + .75) / .7)
    if ad == "a4": k = C.yay((t - .15) / 1.6)
    c = c * k
    if s.get("parla", 0) > .8: c = c + (np.array([1., .995, .985], np.float32) - c) * C.yay((s["parla"] - .8) / .2)
    return np.clip(c, 0, 1)


SON = 10.0
def son_kart(t, W=1920, H=804):
    """Bitiş: beyaz söner, ad ve künye belirir."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r2 = ((xx / W - .5) ** 2 + ((yy / H - .5) * H / W) ** 2) * 4; L = 60 * np.exp(-t * (6.2 + 9 * r2)); c = np.stack([1 - np.exp(-L * k) for k in (1., .92, .84)], -1) if t < 3 else np.zeros((H, W, 3), np.float32)     # gözde kalan ışık: kenarlardan içeri söner
    for a, e, m, px, X, Y, ar, kal in ((1.6, 9.4, "YELKOVAN", 74, .5, .47, .42, 300), (2.7, 9.4, "ZİFİR KARA DELİK MOTORU VE BLENDER İLE YAPILDI", 17, .5, .565, .42, 400), (3.4, 9.4, "HER KAREDE IŞIĞIN YOLU EINSTEIN DENKLEMLERİYLE HESAPLANDI", 13, .5, .62, .36, 400)):
        A = belir(t, a, e, 1.1, 1.3)
        if A > 0: M = yazi(W, H, m, px, X, Y, ar + (.05 * (t - a) / (e - a) if px > 60 else 0), kal); c = c * (1 - M * A)[..., None] + np.array([.97, .95, .91], np.float32) * (M * A)[..., None] * (.82 if px < 60 else 1)
    f = int(t * C.FPS); gr = cv2.GaussianBlur(np.random.default_rng(90000 + f).normal(0, 1, (H, W)).astype(np.float32), (0, 0), .55); return np.clip(c + (gr * .008)[..., None] * (1 - C.yay((t - SON + 1.) / .9)), 0, 1)


if __name__ == "__main__":
    kls, cik = sys.argv[1], sys.argv[2]; L = sorted({(p[:2], int(p[3:7])) for p in os.listdir(kls) if p.endswith("_g.npz")}); os.makedirs(cik, exist_ok=True); fa, fb = map(int, (sys.argv[3] if len(sys.argv) > 3 else "0/1").split("/")); cv2.setNumThreads(1)
    for ad, f in L[fa::fb]:
        p = f"{cik}/{ad}_{f:04d}.png"
        if not os.path.exists(p): cv2.imwrite(p, (birlestir(kls, ad, f)[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
