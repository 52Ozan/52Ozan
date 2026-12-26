"""Kabindekilerin hareketi (Blender gerekmez): saatler, nazar boncuğu, çay damlası, not kâğıdı ve ekranda kapladıkları yerler. Birimler kabin.py ile aynı."""
import math
import numpy as np
import cekimler as C

TAU = 2 * math.pi
KANCA = np.array([3.25, .20, 2.36])                                                       # ipin bağlı olduğu kanca
IP = 2.62                                                                                 # ipin boyu


def _kure(n):
    th = np.linspace(0, math.pi, n + 1); ph = np.arange(2 * n) * math.pi / n; V = np.stack([np.repeat(-np.cos(th)[:, None], 2 * n, 1), np.sin(th)[:, None] * np.cos(ph), np.sin(th)[:, None] * np.sin(ph)], -1).reshape(-1, 3); m = 2 * n; F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n) for j in range(m)]; return V, F
KURE_V, KURE_F = _kure(80)


# ---------------------------------------------------------------- hareket
def saat(s):
    """İki saat: gemidekiler için saniyeler, geride kalanlar için yıllar geçer."""
    t = s["t"]
    if s["ad"] == "g": g = 3 * 3600 + 14 * 60 + 7 + t; return g, 2133.55 + t * .0016
    g = 5 * 3600 + 41 * 60 + 52 + t; return g, 2139.2 + .35 * t + 1.9 * max(0., t - 2.) ** 2.15


def saat_resmi(g, y):
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1100, 420; im = Image.new("RGB", (W, H), (2, 5, 7)); d = ImageDraw.Draw(im); f = lambda a, b: ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{a}.otf", b); ay = int((y % 1) * 12); gun = int(((y * 12) % 1) * 30) + 1
    d.rectangle([14, 14, W - 15, H - 15], outline=(20, 74, 84), width=3); d.line([(40, 210), (W - 40, 210)], fill=(20, 74, 84), width=2); d.text((48, 46), "GEMİ", font=f("SemiBold", 50), fill=(74, 196, 208)); d.text((48, 246), "DÜNYA", font=f("SemiBold", 50), fill=(255, 168, 84))
    def rakam(s, x, y0, r, b=128):                 # eşit aralıklı rakamlar
        ft = f("Light", b); e = b * .60
        for c in s: w = d.textlength(c, font=ft); q = e if c.isdigit() else e * .55; d.text((x + (q - w) / 2, y0), c, font=ft, fill=r); x += q
    rakam(f"{int(g) // 3600:02d}:{int(g) // 60 % 60:02d}:{int(g) % 60:02d}", 330, 34, (176, 240, 246)); rakam(f"{gun:02d}.{ay + 1:02d}.{int(y)}", 330, 234, (255, 208, 150)); a = np.asarray(im, np.float32); a[::4] *= .80; return a.astype(np.uint8)


def boncuk(s):
    """Boncuğun merkezi, dönüşü ve ip çizgisi."""
    t = s["t"]
    if s["ad"] == "g":
        p = np.array([2.74 + .03 * math.sin(t * .31), .60 + .035 * math.sin(t * .23 + 1.), .02 + .03 * math.sin(t * .27 + .6)]); R = C.don((0, 0, 1), .42 * math.sin(t * .22 - .5)) @ C.don((0, 1, 0), .13 * math.sin(t * .19 + .8)) @ C.don((1, 0, 0), .10 * math.sin(t * .29)); gev = 1.
    else:
        k = C.yay((t - .6) / 1.9); h = C.birim(s["h"]); sal = math.exp(-max(t - 2.5, 0) * .9) * math.sin((t - 2.5) * 7.5) * (.16 if t > 2.5 else 0); y = C.birim(np.cross((0, 0, 1), h)); tit = .010 * C.yay((t - 5) / 4) * np.array([0, math.sin(t * 61), math.sin(t * 53 + 1)])
        p0 = np.array([3.4 + .02 * t, .10, .38]); p1 = KANCA + h * (IP + .16 + .05 * C.yay((t - 4) / 7)) + y * sal + tit; o = p0 - KANCA; e = KANCA + C.birim(C.birim(o) * (1 - k) + (p1 - KANCA) / np.linalg.norm(p1 - KANCA) * k) * (np.linalg.norm(o) * (1 - k) + np.linalg.norm(p1 - KANCA) * k); p = e; gev = 1 - C.yay((t - .6) / 1.7)
        a = C.don((0, 0, 1), .5 * math.sin(t * .8) * (1 - k)); d = C.birim(KANCA - p); z = C.birim(np.array([0, 0, 1.]) * (1 - k) + d * k); v = C.birim(np.asarray(s['R']).T @ np.asarray(s['kam']) - p); x = C.birim(v - z * np.dot(v, z)); R = np.stack([x, np.cross(z, x), z], 1) @ np.diag([1, 1, 1.]) @ C.don((0, 0, 1), .28 * math.sin(t * 1.3 + 1) + .05 * math.sin(t * 9))
    ust = p + R @ np.array([0, 0, .245]); L = np.linalg.norm(KANCA - ust); u = np.linspace(0, 1, 140)[:, None]; ip = KANCA * (1 - u) + ust * u; d = C.birim(ust - KANCA); a = C.birim(np.cross(d, (1, .2, 0))); b = np.cross(d, a); z = np.sin(math.pi * u) ** .8 * gev
    ip = ip + z * (a * (.17 * np.sin(u * 7.1 + .4 * math.sin(t * .4)) + .07 * np.sin(u * 15 + t * .3)) + b * (.15 * np.cos(u * 5.7 + .3 * math.sin(t * .33) + 1.2) - .06 * np.sin(u * 13 - t * .27))); return p, R, ip


def damla(s):
    """Çay damlası: ağırlıksızken titreşen küre, sonra deliğe doğru uzayan ve kopan iplik. Döner: köşeler (N, 3)."""
    t = s["t"]; X = KURE_V
    if s["ad"] == "g":
        c = np.array([3.9, -1.56, .10]) + (t - 7) * np.array([.015, .022, .010]); x, y, z = X.T; r = .235 * (1 + .035 * math.sin(t * 2.1) * (3 * z * z - 1) * .5 + .028 * math.sin(t * 2.9 + 1) * (x * x - y * y) + .016 * math.sin(t * 4.3 + 2) * (5 * x**3 - 3 * x) + .012 * math.sin(t * 5.1) * x * y * z * 6); return X * r[:, None] + c
    h = C.birim(s["h"]); k = max(t - 2.2, 0); L = 1 + .16 * k ** 1.75; a = min(.93, .06 * k ** 1.45); s0 = .5 * .16 * max(t - 2.6, 0) ** 2; c = np.array([5.90, -.47, 1.93]) + h * s0
    y = C.birim(np.cross((0, 0, 1), h)); z = np.cross(h, y); u = X[:, 0]; r = .215 / L ** .42; n = min(4., 1 + .28 * k); bo = 1 - a * np.sin(u * math.pi * n * .5 + .6) ** 2 * (1 - u * u * .3); q = u * .215 * L * 1.05; tit = 1 + .03 * np.sin(t * 6 + u * 9); return c + q[:, None] * h + (X[:, 1:2] * y + X[:, 2:3] * z) * (r * np.clip(bo, .02, 2) * tit)[:, None]


def kagit(s):
    """Not kâğıdının yeri: önce kapağa bantlı, sonra kopup cama uçar. Döner: merkez, R (sütunlar: sağ, yukarı, yüz), kıvrım."""
    t = s["t"]; R0 = np.stack([(0, -1., 0), (0, 0, 1.), (-1., 0, 0)], 1).astype(float); R0 = R0 @ C.don((0, 0, 1), .035)
    if s["ad"] == "g": return np.array([2.640, 2.36, 0.]), R0, .10 + .012 * math.sin(t * 1.1)
    k = max(t - 5.0, 0.); h = C.birim(s["h"]); d = min(.5 * 1.15 * k * k, 14.6); vur = d >= 14.6; p = np.array([3.55, -.25, 1.93]) + h * d; w = k if not vur else math.sqrt(2 * 14.6 / 1.15)
    R = C.don((.3, .8, .5), 1.9 * w) @ C.don((0, 0, 1), .7 * w) @ R0; Rs = np.stack([(0, -1., 0), (0, 0, 1.), (-1., 0, 0)], 1).astype(float) @ C.don((0, 0, 1), .5); q = C.yay((d - 13.2) / 1.4)
    if q > 0: U, _, V = np.linalg.svd(R * (1 - q) + Rs * q); R = U @ np.diag([1, 1, np.sign(np.linalg.det(U @ V))]) @ V
    return p, R, .55 * (1 - q) + .02


def damlaciklar():
    """Havadaki 16 küçük çay damlası: (yarıçap, ilk yer, hız) listesi ve kaldığı yerden süren rastgele üreteç."""
    rr = np.random.default_rng(12); L = []
    for _ in range(16): r = float(rr.choice([.03, .045, .07, .10])); L.append((r, np.array([rr.uniform(3.4, 12.5), rr.uniform(-4.6, .8), rr.uniform(-1.4, 1.5)]), rr.normal(0, .035, 3)))
    return L, rr
DAMLACIK = damlaciklar()[0]


def cekilme(s): return .5 * .22 * max(s["t"] - 2.8, 0.) ** 2 if s["ad"] == "j" else 0.      # serbest cisimlerin deliğe doğru aldığı yol


def yerler(s):
    """Havada süzülenler: ad -> (merkez, dönüş ve uzama, gözden kayboldu mu)."""
    t = s["t"]; h = C.birim(s["h"]); cek = s["ad"] == "j"; ak = cekilme(s); y = C.birim(np.cross((0, 0, 1.), h)); F = np.stack([h, y, np.cross(h, y)], 1); o = {}
    for i, (r, q, v) in enumerate(DAMLACIK): d = q + v * t + h * ak * (1 + .06 * i); e = 1 + (.10 * max(t - 2.5, 0) ** 1.4 if cek else .04 * math.sin(t * 3 + i)); o[f"Damlacık {i}"] = d, F @ np.diag([e, e ** -.5, e ** -.5]) @ F.T, bool(d[0] > 18.9)
    o["Çay bardağı"] = np.array([7.2, -2.55, .72] if cek else [11.4, .15, -.62]) + np.array([.02, -.015, .012]) * t + h * ak * .8, C.don((.2, .6, .4), .5 + t * .13) @ C.don((0, 1, 0), -1.25), bool(cek and ak > 9.)
    o["Kaşık"] = np.array([8.4, .15, .25] if cek else [12.2, -.9, .55]) + np.array([.0, .02, -.01]) * t + h * ak * .7, C.don((.7, .1, .6), 1.1 + t * .17), bool(cek and ak > 9.); return o


def isiklar(s):
    """Alarm ve kabin lambalarının render sırasındaki gücü (0..1)."""
    t = s["t"]; return (0., 1.) if s["ad"] != "j" else ((.5 + .5 * math.sin(t * TAU / 1.15)) ** 3, (.35 + .65 * (math.sin(t * 31) * math.sin(t * 11.3) > -.3)) * (1 - .6 * C.yay((t - 7) / 4)))
def alarm(t):
    """Filmdeki alarm ışığı: siren sesiyle aynı anda yanar (ilki 0.5 s'de, sonra her 1.15 s'de)."""
    q = (t - .5) % 1.15; return 0. if t < .5 else min(1., q / .07) * (1. if q < .42 else math.exp(-(q - .42) / .15))


# ---------------------------------------------------------------- ekrandaki yerler
def perde(s, P, W, H):
    """Kabin noktaları -> ekran pikselleri, uzaklık (dm) ve odak bulanıklığının yarıçapı (piksel)."""
    q = (np.atleast_2d(P) @ np.asarray(s["R"]).T - np.asarray(s["kam"])) @ np.asarray(s["ax"]).T; z = q[:, 2]; v = np.maximum(z, .03); k = W * s["mm"] / 36; m, od = s["mm"], s["odak"] * 100
    return np.stack([W / 2 + k * q[:, 0] / v, H / 2 - k * q[:, 1] / v], 1), z, np.minimum(m * m / (s["fstop"] * max(od - m, 1.)) * np.abs(v * 100 - od) / (v * 100) / 360 * W / 2, W / 10)


_u = np.arange(16) * TAU / 16
def _cember(x, r, n=16): u = np.arange(n) * TAU / n; return np.stack([np.full(n, x), r * np.cos(u), r * np.sin(u)], 1)
_top = _kure(9)[0]
BICIM = {**{f"Damlacık {i}": _top * r * 1.03 for i, (r, _, _) in enumerate(DAMLACIK)}, "Çay bardağı": np.concatenate([_cember(x, r) for x, r in ((-.44, .24), (-.25, .19), (.10, .235), (.43, .29))]),
         "Kaşık": np.array([(1.055 + .145 * math.cos(q), .095 * math.sin(q), -.01) for q in _u]), "Sap": np.array([(0, .03, 0), (0, -.03, 0), (.5, .02, .05), (.5, -.02, .05), (.95, .02, .01), (.95, -.02, .01)]), "Boncuk": np.concatenate([_cember(q * x, r * 1.02, 40) for q in (-1, 1) for x, r in ((.0, .171), (.020, .170), (.033, .161), (.041, .148), (.047, .130), (.058, .095))]), "Turkuaz": _top * (.031, .031, .027) + (0, 0, .236), "Halka": np.array([(x, y, z) for x in (-.034, .034) for y, z in ((-.036, .172), (.036, .172), (-.036, .215), (.036, .215), (-.018, .266), (.018, .266))])}


def cisimler(s, W, H):
    """Gerçek hareketiyle taşınan cisimler: ad -> (ekran noktaları, uzaklık, bulanıklık yarıçapı, en yakın uzaklık). İp kısa parçalar hâlinde."""
    o = {}; goz = np.asarray(s["R"]).T @ np.asarray(s["kam"])
    def koy(ad, N):
        P, z, b = perde(s, N, W, H)
        if z.min() > .25 and P[:, 0].max() > -40 and P[:, 0].min() < W + 40 and P[:, 1].max() > -40 and P[:, 1].min() < H + 40: o[ad] = P, float(z.mean()), float(b.mean()), float(z.min())
    p, R, ip = boncuk(s); y = yerler(s); [koy(ad, BICIM[ad] @ np.asarray(Q).T + m) for ad, (m, Q, gizli) in {**y, "Sap": y["Kaşık"], "Boncuk": (p, R, False), "Halka": (p, R, False), "Turkuaz": (p, R, False)}.items() if not gizli]
    d = C.birim(np.gradient(ip, axis=0)); e = np.cross(d, goz - ip); e = e / (np.linalg.norm(e, axis=1)[:, None] + 1e-9) * .022; [koy(f"İp {k}", np.concatenate([(ip + e)[k:k + 10:2], (ip - e)[k:k + 10:2]])) for k in range(0, len(ip) - 6, 6)]; koy("Damla", damla(s)[::37])
    if s["ad"] == "j" and s["t"] > 5: kp, KR, kv = kagit(s); u, v = (q.ravel() for q in np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 1, 9))); b = kv * (.30 * (u - .5) ** 2 * 2 + .10 * np.sin(v * 5 + u * 3)) * .55; koy("Not", np.stack([(u - .5) * .95, (v - .5) * .75, b - b.min()], 1) @ np.asarray(KR).T + kp)
    return o


EKRAN_R = C.don((0, 0, 1), .34) @ C.don((0, 1, 0), -.16); EKRAN_M = np.array([14.6, -6.05, -1.40])
EKRAN = np.array([EKRAN_M - EKRAN_R[:, 0] * .003 + EKRAN_R[:, 1] * y + EKRAN_R[:, 2] * z for y, z in ((1.24, .475), (-1.24, .475), (-1.24, -.475), (1.24, -.475))])      # saat ekranının köşeleri: sol üst, sağ üst, sağ alt, sol alt


def not_kutusu(s, W, H, pay=14):
    """Notun ekranda kapladığı kutu (odak bulanıklığıyla birlikte) ya da None."""
    kp, KR, kv = kagit(s); u, v = np.meshgrid(np.linspace(0, 1, 64), np.linspace(0, 1, 64)); u, v = u.ravel(), v.ravel(); b = kv * (.30 * (u - .5) ** 2 * 2 + .10 * np.sin(v * 5 + u * 3)) * .55; P = np.stack([(u - .5) * .95, (v - .5) * .75, b - b.min()], 1) @ np.asarray(KR).T + kp
    q = (P @ np.asarray(s["R"]).T - np.asarray(s["kam"])) @ np.asarray(s["ax"]).T; q = q[q[:, 2] > .03]; f = W * s["mm"] / 36
    if len(q) < 4: return None
    z, m, od = q[:, 2], s["mm"], s["odak"] * 100; X, Y = W / 2 + f * q[:, 0] / z, H / 2 - f * q[:, 1] / z; c = np.minimum(m * m / (s["fstop"] * max(od - m, 1.)) * np.abs(z * 100 - od) / (z * 100) / 360 * W / 2, W / 10) + pay; i = (X > -c) & (X < W + c) & (Y > -c) & (Y < H + c)
    if i.sum() < 2: return None
    X, Y, c = X[i], Y[i], c[i]; r = max(0, int((X - c).min())), max(0, int((Y - c).min())), min(W, int((X + c).max()) + 1), min(H, int((Y + c).max()) + 1); return r if r[2] > r[0] + 2 and r[3] > r[1] + 2 else None


def damla_alani(ad, f, W, H, adim=4, pay=26):
    """Damlanın f - adim ile f + adim arasında ekranda dolaştığı alan (çift sayılı kutu) ya da None."""
    n = int(C.SURE[ad] * C.FPS); K = []
    for g in {max(0, f - adim), f, min(n - 1, f + adim)}:
        s = C.durum(ad, g / C.FPS); q = (damla(s) @ np.asarray(s["R"]).T - np.asarray(s["kam"])) @ np.asarray(s["ax"]).T; q = q[q[:, 2] > .03]
        if len(q) < 4: continue
        z, m, od = q[:, 2], s["mm"], s["odak"] * 100; k = W * m / 36; X, Y = W / 2 + k * q[:, 0] / z, H / 2 - k * q[:, 1] / z; c = np.minimum(m * m / (s["fstop"] * max(od - m, 1.)) * np.abs(z * 100 - od) / (z * 100) / 360 * W / 2, W / 10) + pay; K.append(((X - c).min(), (Y - c).min(), (X + c).max(), (Y + c).max()))
    if not K: return None
    K = np.array(K); r = max(0, int(K[:, 0].min())) // 2 * 2, max(0, int(K[:, 1].min())) // 2 * 2, min(W, int(K[:, 2].max()) // 2 * 2 + 2), min(H, int(K[:, 3].max()) // 2 * 2 + 2); return r if r[2] > r[0] + 16 and r[3] > r[1] + 16 else None


def not_alani(ad, f, W, H):
    """f karesinde notun çevresi (çift sayılı kutu) ya da None."""
    k = not_kutusu(C.durum(ad, f / C.FPS), W, H); return None if k is None else (k[0] // 2 * 2, k[1] // 2 * 2, min(W, k[2] // 2 * 2 + 2), min(H, k[3] // 2 * 2 + 2))