"""Uzun film: müziğin üstüne kurulmuş kesim listesi, yazı katmanı ve kodlama.

python uzun.py parca  --kare klasor --cikti klasor [--yalniz o,q] [--taslak 1]   her bölümü ayrı ayrı kodlar (paralel çalıştırılabilir)
python uzun.py birles --cikti klasor --ses ses.wav --film devran.mp4              bölümleri ve sesi birleştirir
Bir bölüm: ad, kaynak çekim, filmdeki başlangıcı ve sonu (sn), kaynaktaki başlangıcı (sn), hız, açılma ve kararma süreleri. Hız 1'den küçükse ara kareler optik akışla kurulur.
"""
import argparse, math, os, subprocess, sys, time
import numpy as np, cv2
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [YER, os.path.join(YER, "..", "blender")]
import harf
from harf import W, H, yay, satir
FPS = 24


class Kare:
    """Bir çekimin PNG karelerini kesirli kare numarasıyla okur."""
    def __init__(self, kls, ad): self.kls, self.ad, self.B, self.A = kls, ad, {}, {}; self.n = max((int(x[len(ad) + 1:-4]) for x in os.listdir(kls) if x.startswith(ad + "_") and x.endswith(".png") and x[len(ad) + 1:-4].isdigit()), default=-1)
    def oku(self, i):
        i = min(max(i, 0), self.n)
        if i not in self.B:
            if self.n < 0: raise FileNotFoundError(f"{self.kls}/{self.ad}_*.png")
            y = f"{self.kls}/{self.ad}_{i:04d}.png"
            if not os.path.exists(y) and "DEVRAN_TASLAK" not in os.environ: raise FileNotFoundError(y)      # eksik kare sessizce bir öncekiyle doldurulmaz (taslakta doldurulur)
            while not os.path.exists(y): i = i - 1 if i > 0 else self.n; y = f"{self.kls}/{self.ad}_{i:04d}.png"
            a = cv2.imread(y, cv2.IMREAD_COLOR)[..., ::-1]; a = cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC) if a.shape[1] != W else a; self.B[i] = a.astype(np.float32) / 255
            if len(self.B) > 4: self.B.pop(next(iter(self.B)))
        return self.B[i]
    def __call__(self, k):
        i = int(math.floor(k + 1e-6)); u = k - i
        if u < .03 or i >= self.n: return self.oku(i)
        if u > .97: return self.oku(i + 1)
        a, b = self.oku(i), self.oku(i + 1)
        if i not in self.A:
            g = [cv2.GaussianBlur(cv2.resize((q @ np.float32([.3, .59, .11]) * 255).astype(np.uint8), (W // 2, H // 2), interpolation=cv2.INTER_AREA), (0, 0), 1.2) for q in (a, b)]; d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); self.A = {i: [cv2.resize(d.calc(*q, None), (W, H), interpolation=cv2.INTER_LINEAR) * 2 for q in (g, g[::-1])]}
        F, G = self.A[i]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); al = lambda q, f, s: cv2.remap(q, xx - s * f[..., 0], yy - s * f[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); r = al(a, F, u) * (1 - u) + al(b, G, 1 - u) * u; gr = cv2.GaussianBlur(np.random.default_rng(int(abs(k) * 97)).normal(0, 1, (H, W)).astype(np.float32), (0, 0), .55); l = r.mean(-1); return r + (gr * (.004 + .008 * np.clip(l * (1 - l) * 4, 0, 1)) * min(1, 3 * min(u, 1 - u)))[..., None]


def bol(ad, kay, a, b, bas=0., hiz=1., ac=0., kapa=0., **k): return dict(ad=ad, kay=kay, a=a, b=b, bas=bas, hiz=hiz, ac=ac, kapa=kapa, **k)
V = 1.875                                                                  # müziğin bir ölçüsü (sn)


def konum(B, n):
    """Bölümün n. karesinin kaynaktaki yeri (kare). hiz bir sayı ya da [(sn, hız), ...] noktalarıdır; aradaki hız yumuşak değişir, yol toplanır."""
    if not isinstance(B["hiz"], (list, tuple)): return round(B["bas"] * FPS) + n * B["hiz"]
    if "yol" not in B: X = [q[0] for q in B["hiz"]]; Y = [q[1] for q in B["hiz"]]; m = round((B["b"] - B["a"]) * FPS) + 60; v = []; [v.append(next((Y[i] + (Y[i + 1] - Y[i]) * float(yay((x - X[i]) / (X[i + 1] - X[i]))) for i in range(len(X) - 1) if X[i] <= x < X[i + 1]), Y[-1] if x >= X[-1] else Y[0])) for x in ((k + .5) / FPS for k in range(m))]; B["yol"] = np.concatenate([[0.], np.cumsum(v)])
    return round(B["bas"] * FPS) + float(B["yol"][n])


# Kesim listesi. Filmin saati müziğin saatidir; kesmeler ölçü başlarına düşer. Dört perde: ev ve yolculuk, gemide yaşam, zamanın ayrılması, ufkun ötesi; sonunda ev.
KESIM = [
    bol("ev1", "ev1", 0, 22.5, 0, ac=2.2, kapa=.0, ek=(14.625,), gop=600),
    bol("dn", "dn", 22.5, 43.125, 0, gec=("ev1", 22.5, 1.4, 1.)),
    bol("b", "b", 43.125, 56.25, .55),
    bol("x", "x", 56.25, 69.375, .4),
    bol("v", "v", 69.375, 80.625, .3),
    bol("a", "a", 80.625, 97.5, .2),
    bol("c", "c", 97.5, 110.625, .5),
    bol("yp", "yp", 110.625, 122.3, 0),
    bol("o", "o", 122.3, 142.3, 0, ac=.8, kapa=1.6, baslik=1),
    bol("s1", None, 142.3, 144.375),
    bol("g", "g", 144.375, 161.25, 0, [(0, .42), (4.2, .42), (6.2, 1.)], ac=1.6),
    bol("d", "d", 161.25, 172.5, 0, .885),
    bol("e", "e", 172.5, 181.875, .3),
    bol("yd", "yd", 181.875, 193.125, 0, ac=.0),
    bol("u", "u", 193.125, 202.5, .3),
    bol("w", "w", 202.5, 211.875, .3),
    bol("f", "f", 211.875, 223.125, .4),
    bol("q", "q", 223.125, 241.9, 0, .795, kapa=2.4),
    bol("s2", None, 241.9, 243.75),
    bol("il", "il", 243.75, 265.5, 0),
    bol("st", "st", 265.5, 285.0, .4),
    bol("ev2", "ev2", 285.0, 311.25, 0, gec=("st", 19.9, 1.8, 0.), gop=600),
    bol("s3", None, 311.25, 315.0),
    bol("h", "h", 315.0, 337.5, .8, ac=1.2),
    bol("r", "r", 337.5, 352.5, .6),
    bol("s", "s", 352.5, 367.5, 0, 1.06),
    bol("i", "i", 367.5, 381.45, 0, kapa=.25),
    bol("s4", None, 381.45, 384.375),
    bol("j", "j", 384.375, 395.625, .4, ac=1.4),
    bol("k", "k", 395.625, 411.5625, 0),
    bol("l", "l", 411.5625, 429.375, 0),
    bol("p", "p", 429.375, 442.5, .5, [(0, 1.), (8.6, 1.), (13.1, .43)], yak=(10.2, 13.1, 2.0, .90, .42), kapa=.45),
    bol("t", "t", 442.5, 474.375, 0, ac=1.3),
    bol("y", "y", 474.375, 489.375, 0)]
_a = 489.375
for _i, (_ad, _bas, _k) in enumerate((("ev1", 17., {}), ("dn", 16.6, {}), ("ev2", 12., {}), ("st", 11.6, {}), ("c", 6., {}), ("y", 2.6, {}), ("o", 2.2, {}))): KESIM.append(bol(f"n{_i}", _ad, _a, _a + 1.5 * V, _bas, **_k)); _a += 1.5 * V
# hızlanan halkalar: kaynak, saniye, dairenin merkezi (x, y) ve yarıçapı (piksel) ya da kare kare izi {kare: (x, y, r)}; hepsi aynı yere, aynı büyüklüğe oturur ve aynı yöne döner
BONCUK = {130: (1166, 399, 131), 134: (1088, 403, 136), 138: (1006, 408, 141), 142: (912, 413, 146), 146: (808, 418, 150), 150: (694, 422, 155), 154: (572, 427, 160)}; SAAT = {394: (980, 403, 296), 404: (975, 402, 298), 437: (964, 402, 312), 457: (960, 402, 320), 479: (957, 402, 324)}; DAMLA = {200: (1462, 409, 216), 206: (1423, 416, 228), 212: (1420, 424, 245), 218: (1435, 436, 269)}
FOTON = {14: (1042, 393, 315), 66: (1132, 467, 382)}; YILDIZ = {588: (1027, 547, 200), 600: (966, 564, 200), 612: (898, 548, 210), 636: (830, 414, 230), 648: (861, 346, 230), 660: (933, 304, 230)}
HALKA = [("gk", 6.0, (960, 402, 250)), ("st", 18.2, SAAT), ("g", 5.5, BONCUK), ("o", 1.0, (960, 402, 153)), ("g", 8.4, DAMLA), ("y", .6, FOTON), ("r", 8.0, (969, 383, 165)), ("gk", 9.0, (960, 402, 250)), ("t", 24.5, YILDIZ), ("st", 16.4, SAAT), ("o", 3.0, (960, 402, 153)), ("h", 12., (966, 396, 215)), ("t", 27.0, YILDIZ)]
HALKA_AN = [_a]                                                            # her halkanın başladığı an
for _sure, _kac in ((V, 1), (V / 2, 3), (V / 4, 6), (V / 8, 14), (V / 16, 60)): HALKA_AN += [HALKA_AN[-1] + _sure * (_i + 1) for _i in range(_kac)]
HALKA_AN = [q for q in HALKA_AN if q <= 523.3]; KESIM.append(bol("halka", "halka", _a, 523.125, kapa=.3))
KESIM += [
    bol("s5", None, 523.125, 526.875),
    bol("m", "m", 526.875, 541.875, .8, ac=1.5, kapa=1.2),
    bol("ev3", "ev3", 541.875, 557.8, 0, ac=2.0, kapa=1.8, ek=(), gop=600),
    bol("s6", None, 557.8, 564.375)]


def _iki(a, b, m1, m2, ara=1.1, y=.80, dy=.095, px=62, **k): return [satir(m1, a, b, y=y, px=px, **k), satir(m2, a + ara, b, y=y + dy, px=px, **k)]
def _tek(a, b, m, y=.885, px=62, **k): return [satir(m, a, b, y=y, px=px, **k)]
YAZI = [
    satir("Annem derdi ki:", 3.4, 9.2, y=.80, px=46, aralik=.03), satir("Her şey *döner*.", 5.0, 9.2, y=.90, px=84), *_tek(10.2, 14.4, "Gece döner. Mevsim döner."), *_tek(15.4, 21.4, "Giden de *döner*.", px=72),
    *_iki(25.2, 31.6, "Gittiğim gece", "ışığı *açık* bıraktı."), *_iki(33.4, 41.6, "“Dönünce sen", "söndürürsün,” dedi."),
    *_tek(45.6, 49.6, "Gemiyi *dönsün* diye yaptık.", golge=1.5), *_tek(50.4, 55.6, "Döndükçe ayağımız yere bastı.", golge=1.7),
    *_iki(57.6, 62.6, "Domates ektik,", "çay demledik.", x=.850, y=.62, golge=.9), *_tek(63.8, 68.6, "Çocuklarımız *oldu*.", x=.838, y=.86, golge=1.1),
    *_iki(71.2, 79.4, "Yedi yıl boyunca", "ona doğru *düştük*.", x=.815),
    *_iki(87.6, 95.8, "Dönen her şeyin ortasında", "bir *karanlık* vardır.", golge=.9),
    satir("DEVRAN", 99.4, 106.4, y=.83, x=.045, px=44, tip="bilgi2", aralik=.30, hiza="sol"), satir("214 kişi  ·  yedinci yıl", 100.2, 106.4, y=.895, x=.045, px=32, tip="bilgi", aralik=.06, hiza="sol"),
    *_tek(111.6, 115.4, "— Orada ne var?", y=.935, px=60, golge=.9), *_tek(115.9, 121.7, "— Hiçbir şey. Ama her şey onun çevresinde *dönüyor*.", y=.935, px=60, golge=.9),
    *_iki(151.2, 159.6, "Annemin boncuğu", "hep *aşağıyı* gösterirdi.", golge=1.5),
    *_iki(163.4, 170.8, "Biz döndük, gökyüzü döndü.", "O hiç *kıpırdamadı*.", ara=2.2, golge=.9),
    *_iki(174.0, 180.8, "Çocuklarımız Dünya'yı", "yalnızca *masallardan* biliyordu.", golge=.9),
    *_iki(183.6, 191.8, "Her sabah aynı pencereden", "aynı *karanlığa* uyandılar.", x=.752, golge=1.1),
    *_iki(204.4, 210.8, "Kimse geri dönmekten", "söz etmedi.", golge=1.3),
    *_tek(214.2, 221.4, "Bir gün rota da *ona* döndü.", golge=1.2),
    *_tek(228.2, 236.4, "Işık bile burada *eğilir*.", px=72, golge=1.7),
    *_iki(267.6, 273.6, "Ona yaklaştıkça", "saatler *ayrıldı*.", golge=.95), *_iki(275.0, 281.6, "Burada bir saat,", "orada *bir yıl*.", golge=1.7),
    *_iki(289.4, 297.6, "O her gece", "ışığı *açık* bıraktı."), *_tek(307.2, 312.9, "Bir gece, ışık *yanmadı*."),
    *_iki(317.0, 322.8, "Uzayı görebilseydik,", "bir *nehir* görürdük.", golge=1.5), *_tek(323.8, 328.0, "Işık da o nehirde yüzer.", golge=1.3), *_iki(329.2, 336.2, "Ama ufkun ötesinde nehir,", "*ışıktan* hızlı akar.", golge=1.5),
    *_tek(341.0, 348.6, "Döne döne *indik*.", px=72),
    *_tek(353.6, 357.4, "Ona bir *ışık* gönderdim.", golge=1.7), *_iki(358.2, 363.2, "Her yanışı bir öncekinden", "*geç* ulaştı.", golge=1.7), *_tek(364.0, 367.3, "Sonuncusu hâlâ *yolda*.", golge=1.7),
    *_iki(369.6, 377.0, "Ayaklarımız, başımızdan", "daha hızlı *düşüyordu*.", golge=1.6),
    *_iki(386.6, 391.2, "Annemin boncuğu", "bu kez *onu* gösterdi.", golge=1.8), *_tek(391.9, 395.2, "Aşağısı artık *orasıydı*.", golge=1.8),
    *_tek(403.6, 406.0, "Ufukta bir *duvar* yok.", y=.46, x=.235, px=58), *_tek(406.5, 408.6, "Bir *ses* yok.", y=.46, x=.235, px=58), *_tek(409.0, 411.4, "Yalnızca *dönüş* yok.", y=.46, x=.235, px=58),
    *_tek(414.2, 418.0, "Arkama baktım.", golge=1.5), *_iki(418.8, 425.4, "Bütün evren", "bir *yüzük* kadar kalmıştı.", golge=1.5),
    *_tek(432.4, 439.6, "Önümdeyse yalnızca *o* vardı.", golge=1.8),
    satir("Direndikçe", 444.5, 448.3, y=.405, x=.135), satir("gökyüzü", 444.9, 448.3, y=.50, x=.135), satir("küçüldü.", 445.3, 448.3, y=.595, x=.135), *_iki(448.5, 452.1, "Bir *boncuk*", "kadar kaldı.", ara=.4, y=.455, x=.135),
    *_tek(453.8, 457.8, "Sonra direnmeyi *bıraktım*.", golge=1.8), *_iki(460.6, 467.6, "Ve bütün yıldızlar", "çembere *döndü*.", golge=1.2),
    *_tek(479.0, 487.6, "Işık bile burada *döner*.", px=72, golge=1.7)]
for _i, _m in enumerate(("Gece *döner*.", "Dünya *döner*.", "Mevsim *döner*.", "Saat *döner*.", "Gemi *döner*.", "Işık *döner*.", "Karanlık bile *döner*.")): _t = 489.375 + _i * 1.5 * V; YAZI += [satir(_m, _t + .25, _t + 1.5 * V - .12, y=.885, px=78, golge=.95, gel=.35, git=.28, adim=.018)]
YAZI += [
    *_iki(529.4, 535.0, "Dışarıdan bakan biri için", "hiç *düşmedik*.", y=.78), *_iki(535.8, 541.0, "Hâlâ oradayız.", "Ufkun *kıyısında*.", y=.78),
    *_tek(546.6, 555.6, "Hâlâ *dönüyorum*, anne.", px=74),
    satir("Devran *döner*.", 558.6, 563.7, y=.52, px=120, adim=.06, gel=1.1, git=.8), satir("müzik  ·  Hans Zimmer, Interstellar", 559.6, 563.7, y=.70, px=28, tip="bilgi", aralik=.10, renk=harf.SOLUK)]


PARCA, TAVAN = 120, 5200                                                  # bir parçanın kare sayısı; en yüksek veri hızı (kbit/sn)
def parcalar(B):
    """Bölümün ayrı ayrı kodlanan parçaları. ek: parçalar yalnız bu anlarda (bir parlamanın arkasında) başlar; ince yıldız izlerinde her anahtar kare bir titreme olarak görünür."""
    n0, n1 = round(B["a"] * FPS), round(B["b"] * FPS); m = max(1, round((n1 - n0) / PARCA)); s = [n0 + (n1 - n0) * i // m for i in range(m + 1)]
    if "ek" in B: s = [n0, *(round(e * FPS) for e in B["ek"]), n1]; m = len(s) - 1
    return [(f"{B['ad']}_{i:02d}", s[i], s[i + 1]) for i in range(m)]


class Halka:
    """Hızlanan halkalar: her kaynağın dairesi karenin ortasına, ortak yarıçapa oturur; bütün kareler tek bir hareketle döner. Kesmeler sıklaştıkça görüntüler üst üste biner, sonunda hepsi tek bir halka olur (parlaklıklar eşitlenir ki göz kırpmasın)."""
    def __init__(self, kls): self.kls, self.K = kls, {}; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); self.d = np.hypot(xx - W / 2 + .5, yy - H / 2 + .5)
    def tek(self, i, t, R, aci):
        ad, sn, iz = HALKA[i % len(HALKA)]; k = (sn + max(0., t - HALKA_AN[i])) * FPS; self.K.setdefault(ad, None); self.K[ad] = self.K[ad] or Kare(self.kls, ad); o = self.K[ad](round(k))
        if isinstance(iz, dict): X = sorted(iz); x, y, r = (float(np.interp(k, X, [iz[q][c] for q in X])) for c in range(3))
        else: x, y, r = iz
        z = R / r; M = cv2.getRotationMatrix2D((x, y), 0. if ad == "gk" else aci, z); M[:, 2] += (W / 2 - x, H / 2 - y); kay = o; o = cv2.warpAffine(kay, M, (W, H), flags=cv2.INTER_CUBIC if z > .8 else cv2.INTER_AREA, borderMode=cv2.BORDER_CONSTANT if ad == "t" else cv2.BORDER_REFLECT_101)
        if ad == "t": D = cv2.getRotationMatrix2D((x, y), aci + 90, z); D[:, 2] += (W / 2 - x, H / 2 - y); ic = cv2.warpAffine(np.ones((H, W), np.float32), M, (W, H))[..., None]; o = o * ic + cv2.warpAffine(kay, D, (W, H), flags=cv2.INTER_CUBIC) * (1 - ic)      # yıldız çemberinin kadraj dışında kalan parçası, çeyrek tur dönmüş eşiyle tamamlanır
        m = 1 - yay((self.d / R - 1.22) / .42); p = float((o.mean(-1) * m).sum() / m.sum()); return np.clip(o, 0, 1) * m[..., None] * float(np.clip((.35 / max(p, .02)) ** .6, .6, 1.9))
    def __call__(self, t):
        u = (t - HALKA_AN[0]) / (523.125 - HALKA_AN[0]); R = 250 + 75 * u; aci = -(26 * u + 150 * u * u); n = len(HALKA_AN); f = float(np.interp(t, HALKA_AN, np.arange(n))); d = V if t < HALKA_AN[1] else float(np.interp(t, HALKA_AN[:-1], np.diff(HALKA_AN))); g = min(max(.10 / d, .06), .5) + 3.4 * float(yay((u - .74) / .24)); S = lambda q: float(yay(q / g + .5)); A = {i: (S(f - i) if i else 1.) - S(f - i - 1) for i in range(max(0, int(f - g - 1)), min(n, int(f + g + 2)))}; A = {i: a for i, a in A.items() if a > .01}; T = sum(A.values()); q = 1 + 1.7 * float(yay((u - .62) / .28)); o = sum(self.tek(i, t, R, aci) ** q * (a / T) for i, a in A.items()); return o ** (1 / q)


class Ciz:
    """Bir bölümün tek karesini kurar: kaynak, hız, geçiş, kararma, başlık, yazı."""
    def __init__(self, B, kls):
        self.B, self.K, self.once, self.bas = B, Halka(kls) if B["kay"] == "halka" else Kare(kls, B["kay"]) if B["kay"] else None, Kare(kls, B["gec"][0]) if B.get("gec") else None, None
        if B.get("baslik"): self.bas = harf.Baslik()
    def __call__(self, n):
        B = self.B; m = n - round(B["a"] * FPS); t, x, k = n / FPS, m / FPS, konum(B, m); o = (self.K(t) if B["kay"] == "halka" else self.K(k)) if self.K else np.zeros((H, W, 3), np.float32)
        if "yak" in B and x > B["yak"][0]: a, b, z, cx, cy = B["yak"]; u = min((x - a) / (b - a), 1.); z = 1 + (z - 1) * u * u * (.35 + .65 * u); o = np.clip(cv2.warpAffine(o, np.float32([[z, 0, (1 - z) * cx * W], [0, z, (1 - z) * cy * H]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), 0, None)      # düşüşün sonu: çember hızlanarak kadrajdan çıkar
        if self.once and x < B["gec"][2]: u = float(yay(x / B["gec"][2])); o = self.once((B["gec"][1] + x * B["gec"][3]) * FPS) * (1 - u) + o * u      # önceki bölümle üst üste erime
        g = float(yay(x / B["ac"]) if B["ac"] and x < B["ac"] else 1.) * float(yay((B["b"] - t) / B["kapa"]) if B["kapa"] and B["b"] - t < B["kapa"] else 1.); o = o * g if g < 1 else o
        if self.bas is not None:
            import cekimler as C; f, iz, al_ = harf.baslik_faz(k / FPS)
            if al_ > .003: o = harf.baslik_bas(o, *self.bas(C.durum(B["kay"], k / FPS), f, iz), al_ * g, harf.baslik_isi(k / FPS))
        L = harf.Katman(); [L.satir(s, t) for s in YAZI]; return np.clip(L.bas(o), 0, 1)


def bolum(B, p, kls, cikti, crf=21., hiz="medium", taslak=1):
    """Bir bölümün p parçasını (ad, ilk kare, son kare) sessiz MP4 olarak kodlar."""
    ad, n0, n1 = p; yol = f"{cikti}/{ad}.mp4"; w, h = int(W / taslak), int(H / taslak) // 2 * 2; ciz = Ciz(B, kls)
    c = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", hiz, "-crf", str(crf), "-tune", "film", "-x264-params", "aq-mode=3:aq-strength=0.9", "-maxrate", f"{TAVAN}k", "-bufsize", f"{2 * TAVAN}k", "-g", str(B.get("gop", 48)), "-threads", "1", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-video_track_timescale", "12288", yol + ".tmp.mp4"]; q = subprocess.Popen(c, stdin=subprocess.PIPE)
    for n in range(n0, n1): o = ciz(n); o = cv2.resize(o, (w, h), interpolation=cv2.INTER_AREA) if taslak > 1 else o; q.stdin.write((o * 255 + np.random.default_rng(n).random((h, w, 1), np.float32) * .999).astype(np.uint8).tobytes())
    q.stdin.close(); r = q.wait(); os.replace(yol + ".tmp.mp4", yol) if r == 0 else None; print("BÖLÜM", ad, n1 - n0, "kare", "tamam" if r == 0 else r, flush=True); return r


def birles(cikti, ses, film, kesim, bas=0.):
    d = f"{cikti}/liste.txt"; open(d, "w").write("".join(f"file '{os.path.abspath(cikti)}/{p[0]}.mp4'\n" for B in kesim for p in parcalar(B))); sure = kesim[-1]["b"] - kesim[0]["a"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", d, "-ss", str(bas), "-t", str(sure), "-i", ses, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", film], check=True); print("FİLM", film, f"{os.path.getsize(film) / 1e6:.1f} MB {sure:.1f} sn")


def main():
    p = argparse.ArgumentParser(); p.add_argument("is_", choices=("parca", "birles")); p.add_argument("--kare"); p.add_argument("--cikti", required=True); p.add_argument("--yalniz", default=""); p.add_argument("--ses"); p.add_argument("--film"); p.add_argument("--crf", type=float, default=21.); p.add_argument("--hiz", default="medium"); p.add_argument("--taslak", type=int, default=1); A = p.parse_args(); os.makedirs(A.cikti, exist_ok=True); L = [B for B in KESIM if not A.yalniz or B["ad"] in A.yalniz.split(",")]
    if A.is_ == "birles": return birles(A.cikti, A.ses, A.film, L, L[0]["a"])
    for B in L:                                                           # birkaç işçi aynı anda çalışabilir: her parçayı ilk kilitleyen kodlar
        for q in parcalar(B):
            y = f"{A.cikti}/{q[0]}.mp4"
            if os.path.exists(y): continue
            try: os.mkdir(y + ".kilit")
            except FileExistsError: continue
            t0 = time.time()
            try: bolum(B, q, A.kare, A.cikti, A.crf, A.hiz, A.taslak); print(q[0], round(time.time() - t0), "sn", flush=True)
            finally: os.rmdir(y + ".kilit")


if __name__ == "__main__": main()
