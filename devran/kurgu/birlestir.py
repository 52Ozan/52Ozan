"""Katmanları birleştirir: gaz ve gökyüzü + yıldızlar + gemi ya da kabin + motor huzmesi; mercek ışıması, film eğrisi, yazı, gren.

python birlestir.py a,b --arka klasor --gemi klasor --cikti klasor [--faz 0/2] [--kareler 10,20] [--adim 1]
"""
import argparse, math, os, sys, time
import numpy as np, cv2
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [YER, os.path.join(YER, "..", "blender"), os.path.join(YER, "..", "motor")]
import cekimler as C, ara, canli, fener, renk, huzme
W, H = C.W0, C.H0
yay = C.yay


def buyut(a, w, h):
    """Kara delik karesini tam boya getirir; parlak kenarlarda taşma olmasın diye logaritmik uzayda."""
    if a.shape[1] == w: return a
    t = np.dstack([np.log1p(np.maximum(a[..., :3], 0) * 3), a[..., 3]]); t = cv2.resize(t, (w, h), interpolation=cv2.INTER_CUBIC); y = cv2.GaussianBlur(t[..., :3], (0, 0), 1.1); t[..., :3] = np.maximum(t[..., :3] + (t[..., :3] - y) * .38, 0); return np.dstack([np.expm1(t[..., :3]) / 3, np.clip(t[..., 3], 0, 1)]).astype(np.float32)


def odak_disi(a, d):
    """Dokuz bıçaklı diyaframın odak dışı lekesi, çapı d piksel."""
    if d < 1.2: return a
    k = max(1, int(d / 22)); b = cv2.resize(a, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA) if k > 1 else a; r = d / 2 / k; n = int(math.ceil(r)) + 1; y, x = np.mgrid[-n:n + 1, -n:n + 1]; p = np.arctan2(y, x) + .2; q = np.hypot(x, y) * np.cos((p % (2 * np.pi / 9)) - np.pi / 9) / np.cos(np.pi / 9)
    K = np.clip(r - q + .5, 0, 1).astype(np.float32); K *= 1 + .25 * np.clip(q / max(r, 1), 0, 1) ** 4; K /= K.sum(); b = cv2.filter2D(b, -1, K, borderType=cv2.BORDER_REPLICATE); return cv2.resize(b, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC) if k > 1 else b


def alan(b, Z, zf, A):
    """Alan derinliği: zf (m) uzaklığına odaklı merceğin bulanıklığı; sonsuzdaki leke A piksel. Uzaktan yakına katman katman: her katman kendi rengiyle çevresine taşar, arkadakiler öndekinin altında da sürer.
    Bir katmanın örtmesi, bulanık payının kendisi ile arkasında kalanların toplamına oranıdır: boş katman hiçbir şey örtmez, kesintisiz yüzeyde ise dikiş kalmaz."""
    c = (A * (1 - zf / np.clip(Z, .15, 1e4))).astype(np.float32); K = [k for k in (13., 9., 6.5, 4.5, 3., 1.8, 0., -1.8, -3., -4.5, -6.5, -9., -12.5, -17., -23.) if c.min() - 4 < k < c.max() + 4 or k == 0]; o = np.zeros_like(b); D = lambda q, k: odak_disi(q, abs(k)) if abs(k) >= 1.2 else q; h, w = c.shape
    ort = lambda i: np.clip((K[i - 1] - c) / (K[i - 1] - K[i]), 0, 1) if 0 < i < len(K) else np.full(c.shape, float(i == 0), np.float32)       # i. katmanda ya da daha yakında olan pay
    def genis(q):                                                          # renkler öndeki nesnenin altına doğru sürer
        r = cv2.resize(q, (w // 4, h // 4), interpolation=cv2.INTER_AREA); return cv2.resize(.01 * cv2.GaussianBlur(r, (0, 0), 1.8) + 1e-4 * cv2.GaussianBlur(r, (0, 0), 9.), (w, h), interpolation=cv2.INTER_LINEAR)
    for i, k in enumerate(K):
        C_ = ort(i); m = C_ - ort(i + 1)
        if m.max() <= 0: continue
        bm = b * m[..., None]; t = np.maximum(D(m, k) + genis(m), 0); u = np.maximum(D(1 - C_, k) + genis(1 - C_), 0); r = (D(bm, k) + genis(bm)) / np.maximum(t, 1e-9)[..., None]; a = (t / np.maximum(t + u, 1e-9) * np.clip(t * 1e6, 0, 1))[..., None]; o = o * (1 - a) + r * a
    return o.astype(np.float32)


def ortu(g):
    """Örtü kanalı gürültüsü giderilmeden gelir: odak dışı (geniş) kenarlarda yumuşatılır."""
    g = np.nan_to_num(g.astype(np.float32)); a = g[..., 3]; w = cv2.boxFilter(((a > .03) & (a < .97)).astype(np.float32), -1, (13, 13)); w = np.clip((w - .30) / .30, 0, 1); g[..., 3] = a * (1 - w) + cv2.GaussianBlur(cv2.medianBlur(a, 5), (0, 0), 2.0) * w; return g


def _doldur(F, m):
    """m (0..1) olan yerleri güvenilir çevresinden tamamlar."""
    h, w = m.shape; k = (max(2, w // 8), max(2, h // 8)); a = 1 - m; bl = lambda q: (lambda r: cv2.GaussianBlur(r, (0, 0), 7) + .02 * cv2.GaussianBlur(r, (0, 0), 30))(cv2.resize(q, k, interpolation=cv2.INTER_AREA)); return F * a[..., None] + cv2.resize(bl(F * a[..., None]) / (bl(a) + 1e-6)[..., None], (w, h), interpolation=cv2.INTER_LINEAR) * m[..., None]


def akis(A, B, u):
    """A ile B arasındaki u anı, optik akışla."""
    gri = lambda t: np.clip((t[..., :3] @ np.float32([.3, .59, .11])) * 110 + t[..., 3] * 45, 0, 255).astype(np.uint8); d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(1); a, b = gri(A), gri(B); F, G = d.calc(a, b, None), d.calc(b, a, None); h, w = a.shape; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    P = cv2.remap(A, xx - u * F[..., 0], yy - u * F[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); Q = cv2.remap(B, xx - (1 - u) * G[..., 0], yy - (1 - u) * G[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); return (1 - u) * P + u * Q


def zarf_maskesi(m, P, pay, deger=1., duz=False):
    """Noktaların dışbükey sınırını pay kadar genişletip m'ye doldurur."""
    q = np.round(cv2.convexHull(np.asarray(P, np.float32)).reshape(-1, 2) * 16 - 8).clip(-2 ** 24, 2 ** 24).astype(np.int32); tip = cv2.LINE_8 if duz else cv2.LINE_AA; cv2.fillPoly(m, [q], deger, tip, 4); cv2.polylines(m, [q], True, deger, max(1, int(2 * pay + 1)), tip, 4); return m


def _icerde(x, y, w, h, pay=1.): return np.clip((np.minimum(x, w - 1 - x) + 1) / pay, 0, 1) * np.clip((np.minimum(y, h - 1 - y) + 1) / pay, 0, 1)      # kadrajın içi; kenarına pay piksel kala azalır


def _ice_cek(x, y, P, pay):
    """(x, y) noktalarını P'nin dışbükey sınırının pay kadar içine çeker: cismin kenarından taşıp arkasındaki rengi örnek almasın."""
    q = cv2.convexHull(np.asarray(P, np.float32)).reshape(-1, 2); o = q.mean(0); e = np.roll(q, -1, 0) - q; L = np.hypot(e[:, 0], e[:, 1]); k = L > .05; n = np.stack([e[k, 1], -e[k, 0]], 1) / L[k, None]; d = ((q[k] - o) * n).sum(1); s = np.sign(np.median(d)); n, d = n * s, d * s; d = np.maximum(d - np.minimum(pay, d * .3), .4)
    X, Y = x - o[0], y - o[1]; t = np.ones_like(X)
    for (a, b), c in zip(n / d[:, None], d): np.maximum(t, X * a + Y * b, out=t)
    return o[0] + X / t, o[1] + Y / t


def cisim_ciz(g, Z, cF, adlar, kaynak):
    """Cisimleri uzaktan yakına gerçek yerlerine çizer; duran kabinin (Z) arkasında kalan yerleri çizilmez.
    kaynak(ad): [(görüntü, sol üst köşesi, o karedeki cisimler, kabinin derinliği, cisimlerin derinliği, ağırlık)]; görüntü, cismin kendi hareketiyle taşınır."""
    h, w = g.shape[:2]
    for ad in sorted(adlar, key=lambda a: -cF[a][1]):
        P, z, r, zy = cF[ad]; pay = r + 2.5; a, b = P.min(0) - pay - 5, P.max(0) + pay + 6; x0, y0, x1, y1 = max(int(a[0]), 0), max(int(a[1]), 0), min(int(b[0]), w), min(int(b[1]), h); S = [q for q in kaynak(ad) if ad in q[2]]
        if x1 - x0 < 3 or y1 - y0 < 3 or not S: continue
        siki = ad not in ("Not", "Damla"); m = cv2.GaussianBlur(zarf_maskesi(np.zeros((y1 - y0, x1 - x0), np.float32), P - (x0, y0), 0 if siki else pay), (0, 0), max(.6, r * .5) if siki else 1.2) * cv2.GaussianBlur((Z[y0:y1, x0:x1] > zy - .04).astype(np.float32), (0, 0), .8); yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32) + .5; T, n = np.zeros((y1 - y0, x1 - x0, 4), np.float32), np.zeros((y1 - y0, x1 - x0), np.float32)
        for q, (ox, oy), c, Zk, Ok, v in S:
            if ad == "Not":                                                # kâğıt: düzlem dönüşümü; öteki yüzünü gösteren kare kullanılmaz
                al = lambda q: float((q[8] - q[0])[0] * (q[72] - q[0])[1] - (q[8] - q[0])[1] * (q[72] - q[0])[0]); f0, f1 = al(P), al(c[ad][0])
                if f0 * f1 <= 0 or min(abs(f0), abs(f1)) < 60: continue
                M = cv2.findHomography(P, c[ad][0], 0)[0].astype(np.float32); b = xx * M[2, 0] + yy * M[2, 1] + M[2, 2]; x, y = ((xx * M[k, 0] + yy * M[k, 1] + M[k, 2]) / b - .5 for k in (0, 1))
            else: M = np.linalg.lstsq(np.c_[P, np.ones(len(P))], c[ad][0], rcond=None)[0].astype(np.float32); x, y = (xx * M[0, k] + yy * M[1, k] + M[2, k] - .5 for k in (0, 1))
            if siki: x, y = (v - .5 for v in _ice_cek(x + .5, y + .5, c[ad][0], c[ad][2] + 1.3))
            pz = c[ad][1] - c[ad][3] + (.35 if ad[:2] == "İp" or ad in ("Halka", "Turkuaz", "Boncuk", "Kaşık", "Sap") else .04); al = lambda t: cv2.remap(t, x, y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE); gor = (al(Ok) > c[ad][1] - pz) & (al(Zk) > c[ad][3] - .04) if Zk is not None else al(Ok) > c[ad][1] - pz
            x, y = x - ox, y - oy; hq, wq = q.shape[:2]; v = v * (_icerde(x, y, wq, hq, 24.) * gor + 1e-4); T += cv2.remap(q, x, y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE) * v[..., None]; n += v
        m = (m * np.clip(n * 50, 0, 1))[..., None]; g[y0:y1, x0:x1] = g[y0:y1, x0:x1] * (1 - m) + T / n[..., None] * m
    return g


class Kabin:
    """Kabinin ara kareleri gerçek geometriyle kurulur: duran parçaların her pikseli ışın izlenerek bulunan kendi yerinden, boncuk, ip, damlacıklar, bardak ve kaşık
    kendi hareketleriyle taşınarak. Büyük çay damlası ile uçan not sık çekilir; saatin rakamları her karede yeniden yazılır; alarm ve lambalar ayrı çekilen ışık geçişleriyle yanıp söner."""
    def __init__(self, kls, ad):
        bul = lambda e: sorted(int(x.split("_")[1]) for x in os.listdir(kls) if x.startswith(ad + "_") and x.endswith(e)); self.kls, self.ad = kls, ad; self.K, self.D, self.N, self.I, self.T = (bul(f"_{e}.npz") for e in "gdnac"); self.bel, self.isi, self.yuz, self.der, self.dur, self.cis, self.mas = ({} for _ in range(7))
        self.h, self.w = self.oku(self.K[0])[0].shape[:2]
        import motor as M; q = np.load(f"{kls}/kabin_ag.npz"); self.M = M; self.ag = M.duz_kur(q["V"], q["F"][~np.isin(q["N"], [i for i, a in enumerate(q["ad"]) if ad == "j" and a in ("Not", "Bant")])])      # duran parçalar; j'de not uçuyor
    def _yan(self, K, f): return K[max(0, int(np.searchsorted(K, f, "right")) - 1)], K[min(len(K) - 1, int(np.searchsorted(K, f)))]
    def oku(self, k, e="g"):
        """(doğrusal kare, ekrandaki kutusu); e: g anahtar, d damla yaması, n not yaması."""
        if (k, e) not in self.bel:
            q = np.load(f"{self.kls}/{self.ad}_{k:04d}_{e}.npz"); g = ortu(q["g"]); g = cv2.resize(g, (self.w, self.h), interpolation=cv2.INTER_CUBIC) if e == "c" and g.shape[1] < self.w else g; self.bel[k, e] = g, tuple(int(v) for v in q["kutu"]) if "kutu" in q else (0, 0, g.shape[1], g.shape[0])
            if len(self.bel) > 14: self.bel.pop(next(iter(self.bel)))
        return self.bel[k, e]
    def isik(self, k):
        """k karesinde alarmın ve lambaların tek başına verdiği ışık (yarı boy)."""
        if k not in self.isi:
            i, j = self._yan(self.I, k); al = lambda n, e: ara._T(np.nan_to_num(np.load(f"{self.kls}/{self.ad}_{n:04d}_{e}.npz")["g"].astype(np.float32))); self.isi[k] = [ara._iT(al(i, e) if i == j else akis(al(i, e), al(j, e), (k - i) / (j - i)))[..., :3] for e in "ap"]
            if len(self.isi) > 6: self.isi.pop(next(iter(self.isi)))
        return self.isi[k]
    def kaynak(self, k, f, e="g"):
        """k karesinde çekilmiş görüntü, f karesinin ışığıyla ve akış uzayında; yanında kutusu."""
        import kabin_yol as Y
        q, (x0, y0, x1, y1) = self.oku(k, e)
        if self.I and e == "g":
            (a0, l0), l1 = Y.isiklar(self.durum(k)), Y.isiklar(self.durum(f))[1]; a0, l0 = Y.alarm(f / C.FPS) - a0, l1 - l0
            if abs(a0) + abs(l0) > .01:
                A, L = self.isik(k); h, w = q.shape[:2]; n = (max(1, w // 2), max(1, h // 2)); c = lambda v: cv2.GaussianBlur(cv2.resize(v, n, interpolation=cv2.INTER_AREA), (0, 0), 1.2); d = a0 * A + l0 * L; o = d.shape[1] / self.w; d = c(d[int(y0 * o):max(int(y1 * o + .99), int(y0 * o) + 1), int(x0 * o):max(int(x1 * o + .99), int(x0 * o) + 1)]); b = c(q[..., :3]); d = d * c(q[..., 3])[..., None] ** 2; q = np.dstack([q[..., :3] * cv2.resize(np.clip((b + d + 3e-4) / (b + 3e-4), .02, 14.), (w, h), interpolation=cv2.INTER_LINEAR), q[..., 3]])
        return ara._T(q).astype(np.float32), (x0, y0, x1, y1)
    def saat_yaz(self, g, i, j, f):
        """Saat ekranında iki yandaki karelerden farklı olan rakamları bu karenin gerçek ekran görüntüsüyle yazar."""
        import kabin_yol as Y
        def yuz(k):
            n = Y.saat(self.durum(k)); n = int(n[0]), int(n[1] * 360)
            if n not in self.yuz: v = Y.saat_resmi(*Y.saat(self.durum(k))).astype(np.float32) / 255; self.yuz = {**({} if len(self.yuz) > 6 else self.yuz), n: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).astype(np.float32)}
            return self.yuz[n]
        h, w = g.shape[:2]; E, z, r = Y.perde(self.durum(f), Y.EKRAN, w, h); r = float(r.mean()); x0, y0 = np.maximum(E.min(0) - r - 6, 0).astype(int); x1, y1 = np.minimum(E.max(0) + r + 7, (w, h)).astype(int)
        if z.min() < .3 or x1 - x0 < 8 or y1 - y0 < 8: return g
        T, a, b = yuz(f), yuz(i), yuz(j); d = (np.maximum(np.abs(T - a), np.abs(T - b)).max(-1) > .02).astype(np.uint8)
        if not d.any(): return g
        q = np.dstack([T, cv2.GaussianBlur(cv2.dilate(d, np.ones((35, 27), np.uint8)).astype(np.float32), (0, 0), 4)]); q = cv2.GaussianBlur(q, (0, 0), max(.42 * T.shape[1] / np.linalg.norm(E[1] - E[0]), .3)); q = cv2.warpPerspective(q, cv2.getPerspectiveTransform(np.float32([[0, 0], [T.shape[1], 0], [T.shape[1], T.shape[0]], [0, T.shape[0]]]), (E - (x0, y0)).astype(np.float32)), (int(x1 - x0), int(y1 - y0)), flags=cv2.INTER_LINEAR)
        if r > .5: n = int(math.ceil(r)) + 1; v, u = np.mgrid[-n:n + 1, -n:n + 1]; k = np.clip(r + .5 - np.hypot(u, v), 0, 1).astype(np.float32); q = cv2.filter2D(q, -1, k / k.sum(), borderType=cv2.BORDER_REPLICATE)
        m = q[..., 3:]; g[y0:y1, x0:x1] = g[y0:y1, x0:x1] * (1 - m) + np.dstack([np.log1p(np.maximum(q[..., :3], 0) * 1.6 * .966 * 3), np.ones(q.shape[:2], np.float32)]) * m; return g
    def derin(self, f, hepsi=False):
        """Duran kabinin f karesindeki derinliği (dm); hepsi: (derinlik, 3x3 en az, 3x3 en çok, 15x15 en az)."""
        if f not in self.der:
            s = self.durum(f); R, ax = np.asarray(s["R"], float), np.asarray(s["ax"], float); self.der[f] = [np.minimum(self.M.duz_derinlik(self.ag, np.asarray(s["kam"]) @ R, ax @ R, self.w * s["mm"] / 36, self.w, self.h), 60.)]
            if len(self.der) > 12: self.der.pop(next(iter(self.der)))
        d = self.der[f]
        if hepsi and len(d) == 1: k = np.ones((3, 3), np.uint8); d += [cv2.erode(d[0], k), cv2.dilate(d[0], k), cv2.erode(d[0], np.ones((15, 15), np.uint8))]
        return d if hepsi else d[0]
    def ornek(self, no, q, m, P, sekil):
        """Duran kabinin P noktaları no karesinde nereye düşüyorsa oranın rengi ve güveni; orada görünmüyorsa güven 0."""
        import kabin_yol as Y
        h, w = self.h, self.w; X, z, _ = Y.perde(self.durum(no), P, w, h); x, y, z = (v.reshape(sekil).astype(np.float32) for v in (X[:, 0] - .5, X[:, 1] - .5, z)); al = lambda t, e=cv2.INTER_NEAREST: cv2.remap(t, x, y, e, borderMode=cv2.BORDER_REPLICATE); D, az, cok, yakin = self.derin(no, True); p = .012 * z + .04; yon = 1.
        if len(x) == h: d = np.diff(x, axis=1); a, b = np.pad(d, ((0, 0), (1, 0)), "edge"), np.pad(d, ((0, 0), (0, 1)), "edge"); yon = np.clip((np.where(np.abs(a) < np.abs(b), a, b) - .12) / .2, 0, 1)      # o kareden sırtı dönük ya da çok yatık görünen yüzey
        return al(q, cv2.INTER_CUBIC), yon * _icerde(x, y, w, h, 48.) * ((z > .05) & (al(az) - p < z) & (z < al(cok) + p)) * (.02 + .98 * (al(yakin) > z * .96 - .06)) * np.clip(1 - al(m, cv2.INTER_LINEAR) * 3, 0, 1)
    def zemin(self, f, S):
        """Duran kabin: f karesindeki her pikselin gerçek yeri bulunur, rengi iki yandaki karelerde o yerin düştüğü pikselden alınır; ikisinde de
        görünmeyen yerler daha uzaktaki anahtar karelerden, onlarda da yoksa aynı uzaklıktaki çevresinden tamamlanır. S: (kare no, görüntü, cisim maskesi, ağırlık)."""
        s = self.durum(f); Z = self.derin(f); h, w = Z.shape; k = w * s["mm"] / 36; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); P = ((np.stack([(xx + .5 - w / 2) / k * Z, (h / 2 - yy - .5) / k * Z, Z], -1).reshape(-1, 3) @ np.asarray(s["ax"], np.float32) + np.asarray(s["kam"], np.float32)) @ np.asarray(s["R"], np.float32)); T, n = np.zeros((h, w, 4), np.float32), np.zeros((h, w), np.float32)
        for no, q, m, v in S: q, g = self.ornek(no, q, m, P, (h, w)); g = g * v; T += q * g[..., None]; n += g
        bos = n < .012
        for no, e in [(k, "c") for k in sorted(self.T, key=lambda k: abs(k - f)) if self.ad == "j" or abs(k - f) < 30] + [(k, "g") for k in sorted((k for k in self.K if k not in [q[0] for q in S]), key=lambda k: abs(k - f))[:4 if self.ad == "g" else 0]]:
            i = np.flatnonzero(bos)
            if len(i) < 40: break
            i = np.concatenate([i, np.repeat(i[-1:], -len(i) % 512)]); q, g = self.ornek(no, self.kaynak(no, f, e)[0], self.maske(no) if e == "g" else np.zeros((h, w), np.float32), P[i], (-1, 512)); g = (g * .05).ravel(); v = np.zeros(h * w, np.float32); v[i] = g; r = np.zeros((h * w, 4), np.float32); r[i] = q.reshape(-1, 4) * g[:, None]; T += r.reshape(h, w, 4); n += v.reshape(h, w); bos = n < .012
        g = T / np.maximum(n, 1e-6)[..., None]; m = 1 - np.clip(n / .012, 0, 1); self.bos = m
        if m.max() > 0:
            on = (P[:, 0].reshape(h, w) < 3.9).astype(np.float32)             # kapak ile ötesi birbirine karışmasın
            A, B = (_doldur(g, 1 - (1 - m) * e) for e in (on, 1 - on)); g = g * (1 - m[..., None]) + (A * on[..., None] + B * (1 - on[..., None])) * m[..., None]
        if self.ad == "g" and 60 < f < 192:                                # kapağın kenarından kalan kıl gibi dikey izler camın önünden silinir
            q = cv2.morphologyEx(g, cv2.MORPH_OPEN, np.ones((1, 11), np.uint8)); d = cv2.blur((g - q).max(-1), (1, 13)); m = cv2.dilate(((d > .018) & (q[..., 3] < .4)).astype(np.float32), np.ones((9, 5), np.uint8)); m = cv2.GaussianBlur(m, (0, 0), 1.)[..., None]; g = g * (1 - m) + q * m
        return g
    def durum(self, f):
        if f not in self.dur: self.dur[f] = C.durum(self.ad, f / C.FPS)
        return self.dur[f]
    def cisim(self, f):
        """f karesindeki cisimler ve ekrandaki derinlikleri: hangisi hangisinin önünde."""
        import kabin_yol as Y
        if f not in self.cis:
            c = Y.cisimler(self.durum(f), self.w, self.h); O = np.full((self.h, self.w), 1e6, np.float32); [zarf_maskesi(O, v[0], v[2] + 1, v[1], True) for v in sorted(c.values(), key=lambda v: -v[1])]; self.cis[f] = c, O
            if len(self.cis) > 9: self.cis.pop(next(iter(self.cis)))
        return self.cis[f]
    def maske(self, f):
        """Zeminin görünmediği, cisimlerin kapladığı yerler."""
        if f not in self.mas:
            m = np.zeros((self.h, self.w), np.float32); [zarf_maskesi(m, q[0], q[2] + 6) for q in self.cisim(f)[0].values()]; self.mas[f] = cv2.GaussianBlur(m, (0, 0), 3)
            if len(self.mas) > 6: self.mas.pop(next(iter(self.mas)))
        return self.mas[f]
    def kare(self, f):
        ad = self.ad; i, j = self._yan(self.K, f)
        if i == j: return ara._iT(self.kaynak(i, f)[0]).astype(np.float32)
        u = (f - i) / (j - i); S = [(k, self.kaynak(k, f)[0], v) for k, v in ((i, 1 - u), (j, u))]; E = [(q, (0, 0), self.cisim(k)[0], self.derin(k), self.cisim(k)[1], v) for k, q, v in S]; c = self.cisim(f)[0]
        def yama(K, e, en):                                                # sık çekilen cisimler (d: damla, n: not): en yakın iki yama
            a, b = self._yan(sorted({*K, *self.K}), f)
            if b - a > en or (a, b) == (i, j): return E
            v = (f - a) / (b - a) if b > a else 0.; return [(q, k[:2], self.cisim(p)[0], None, self.cisim(p)[1], v) for p, v in ((a, 1 - v), (b, v)) if v > 0 for q, k in [self.kaynak(p, f, e if p in K else "g")]]
        D = {"Damla": yama(self.D, "d", 6), "Not": yama(self.N, "n", 3)}; g = self.zemin(f, [(k, q, self.maske(k), v) for k, q, v in S]); g = self.saat_yaz(g, i, j, f) if ad == "g" else g; return ara._iT(cisim_ciz(g, self.derin(f), c, list(c), lambda n: D.get(n, E))).astype(np.float32)


# ---------------------------------------------------------------- yazı
_f = {}
def yazi(metin, px, x, y, font, aralik=0., ss=3):
    """Harf harf dizilmiş yazının 0..1 maskesi; (x, y): orta nokta, ekran oranı; aralik: harf arası (boyun katı)."""
    from PIL import Image, ImageDraw, ImageFont
    px = px * W / C.W0; k = (font, px)
    if k not in _f: _f[k] = ImageFont.truetype(font, int(px * ss))
    F = _f[k]; g = [F.getlength(c) for c in metin]; top = sum(g) + aralik * px * ss * (len(g) - 1); im = Image.new("L", (W * ss, int(px * ss * 2)), 0); d = ImageDraw.Draw(im); q = x * W * ss - top / 2
    for c, w in zip(metin, g): d.text((q, px * ss * 1.35), c, 255, font=F, anchor="ls"); q += w + aralik * px * ss
    m = np.asarray(im.resize((W, im.height // ss), Image.LANCZOS), np.float32) / 255; o = np.zeros((H, W), np.float32); y0 = int(y * H - m.shape[0] * .55); a, b = max(0, y0), min(H, y0 + m.shape[0]); o[a:b] = m[a - y0:b - y0]; return o
def delik(s, dx, dy):
    """Deliğin ekrandaki merkezine göre konum: başlık delikle birlikte kayar."""
    q = np.asarray(s["ax"]) @ -np.asarray(s["G"], float); tx = 18 / s["mm"]; return .5 + .5 * q[0] / q[2] / tx + dx, .5 - .5 * q[1] / q[2] / (tx * H / W) + dy
def belir(t, a, b, g=1., c=1.): return yay((t - a) / g) * (1 - yay((t - b + c) / c))
INCE = "/usr/share/fonts/truetype/montserrat/Montserrat-ExtraLight.ttf"; INCE = INCE if os.path.exists(INCE) else "/usr/share/fonts/opentype/inter/Inter-ExtraLight.otf"
SERIF = "/usr/share/fonts/opentype/ebgaramond/EBGaramond12-Italic.otf"


# ---------------------------------------------------------------- kırıntılar (gelgit sahnesi)
class Kirinti:
    """Zırh koparken saçılan küçük parçalar: her biri kapalı formülle hareket eder, dönerken ışığı yakalar."""
    def __init__(self, n=2600):
        r = np.random.default_rng(77); self.t0 = 1.6 + 11.5 * r.random(n) ** .8; a = r.random(n) * 2 * math.pi; self.a = a; self.p = np.stack([r.uniform(-7, 7, n), (38 + r.uniform(-5, 7, n)) * np.cos(a), (38 + r.uniform(-5, 7, n)) * np.sin(a)], 1); self.v = r.normal(0, 1.5, (n, 3)); self.b = np.exp(r.normal(0, .7, n)); self.w = r.uniform(2, 14, n); self.f = r.random(n) * 7; self.iv = r.uniform(.6, 1.5, n)
    def ciz(self, img, s, Z):
        t = s["t"]; k = t > self.t0; dt = (t - self.t0)[k]; R = np.asarray(s["R"]); f = C.birim(s["gelgit"][0]); s0 = np.array([1.1 + C.SPIN * q * (1 - .3 * q / 14) for q in self.t0[k]]); P = self.p[k]; c, si = np.cos(s0), np.sin(s0); P = np.stack([P[:, 0], c * P[:, 1] - si * P[:, 2], si * P[:, 1] + c * P[:, 2]], 1) @ R.T; V = self.v[k] @ R.T; ax = np.asarray(s["ax"]); m = W / 2 * s["mm"] / 18
        def yer(d): q = P + V * d[:, None] + f * (.5 * 3.4 * self.iv[k] * d * d)[:, None] * np.sign((P @ f) + 6)[:, None]; c = (q - np.asarray(s["kam"])) @ ax.T; return W / 2 + c[:, 0] / c[:, 2] * m, H / 2 - c[:, 1] / c[:, 2] * m, c[:, 2]
        x0, y0, z = yer(dt); x1, y1, _ = yer(np.maximum(dt - .5 / C.FPS, 0)); par = np.abs(np.sin(self.w[k] * t + self.f[k])) ** 6 * 2.2 + .12; kt = np.zeros((H, W), np.float32)
        for a, b, a1, b1, d, e, w in zip(x0, y0, x1, y1, z, par, self.b[k]):
            if not (2 < a < W - 3 and 2 < b < H - 3 and d > 2) or Z[int(b), int(a)] < d: continue
            L = max(1., math.hypot(a - a1, b - b1)); r = w * .12 / d * m * .5; g = e * min(1.6, r) ** 2 / L; n = int(min(40, L)) + 1
            for q in range(n): u = q / n; X, Y = a + (a1 - a) * u, b + (b1 - b) * u; i, j = int(X), int(Y); fx, fy = X - i, Y - j; g1 = g; kt[j:j + 2, i:i + 2] += g1 * np.float32([[(1 - fx) * (1 - fy), fx * (1 - fy)], [(1 - fx) * fy, fx * fy]]) if 0 <= j < H - 2 and 0 <= i < W - 2 else 0
        return img + kt[..., None] * np.float32([1.9, 1.55, 1.2]) * 1.4


# ---------------------------------------------------------------- birleştirme
class Kurgu:
    def __init__(self, arka, gemi): self.a, self.g = arka, gemi; self.A, self.G = {}, {}; self.kir = None; self.motor = None

    def yildiz(self, s, a):
        import cek
        if self.motor is None: import motor as M; M.disk_kur(256, 72, 8, 2) if False else None; self.motor = cek
        return self.motor.yildizlar(s, W, H, a)

    def ham(self, ad, f):
        """Doğrusal ışık: bütün katmanlar."""
        t = f / C.FPS; s = C.durum(ad, t)
        if ad not in self.A: self.A = {ad: ara.Arka(self.a, ad)}
        b = buyut(self.A[ad].kare(f), W, H); y = f"{self.a}/{ad}_{f:04d}_y.npz"
        if W == C.W0 and os.path.exists(y):                                # küçük geminin her karede yeniden izlenen çevresi
            q = np.load(y); x0, y0, x1, y1 = q["kutu"]; h_, w_ = y1 - y0, x1 - x0; m = np.minimum(np.minimum(np.arange(w_)[None] + .5, w_ - .5 - np.arange(w_)[None]), np.minimum(np.arange(h_)[:, None] + .5, h_ - .5 - np.arange(h_)[:, None])); m = np.clip(m / 12., 0, 1); m = (m * m * (3 - 2 * m))[..., None].astype(np.float32); b[y0:y1, x0:x1] = b[y0:y1, x0:x1] * (1 - m) + q["a"].astype(np.float32) * m
        def gok(g, r):                                                     # yıldızlar; önündeki gemi ya da kabin yüzünden görünmeyenler izlenmez
            a = b if g is None else np.dstack([b[..., :3], np.where(cv2.erode((g[..., 3] > .995).astype(np.uint8), np.ones((r, r), np.uint8)) > 0, 0, b[..., 3])]).astype(np.float32); return np.nan_to_num(self.yildiz(s, a), posinf=200.)[..., :3]
        if ad in C.KABIN:
            if ad not in self.G: self.G = {ad: Kabin(self.g, ad)}
            g = self.G[ad].kare(f)
            g = buyut(g, W, H); b = odak_disi(gok(g, 41), C.bulanik(s) * W / C.W0); b = b * (1 - g[..., 3:4]) + g[..., :3]
        elif ad in C.GEMILI:
            canli_ = ad in "ex" and os.path.isdir(self.g + "_" + ad)          # bahçede adım atanlar ayrı çekildi (canli.py)
            if ad not in self.G: self.G = {ad: ara.Gemi(self.g + "_e" * (canli_ and ad == "e"), ad, W, H)}
            g, Z, NO, P1, L1 = self.G[ad].kare(f)
            if canli_: g, Z, NO = canli.yerlestir(self.g + "_" + ad, f, g, Z, NO, P1, L1, ad)
            v = ara.hiz(Z, NO, ad, f, P1, L1, W, H); g = ara.suzdur(g, v); b = gok(g, 9) * (1 - np.clip(g[..., 3:4], 0, 1)) + g[..., :3]
            if "alan" in s: b = alan(b, Z, s["alan"][0], s["alan"][1] * W / C.W0)
            if s["guc"] > .004: b = huzme.ekle(b, s, Z)
            if "kopma" in s: self.kir = self.kir or Kirinti(); b = self.kir.ciz(b, s, Z)
        else: b = gok(None, 0)
        return b, s

    def kare(self, ad, f, yazili=True):
        b, s = self.ham(ad, f); t = s["t"]; D = C.SURE[ad]; o = np.minimum(b * s["poz"], 60.); o = fener.ciz(o, t, s).astype(np.float32) if ad == "s" else o; o = renk.isima(o, s.get("mercek", .12)); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r2 = ((xx / W - .5) ** 2 + ((yy / H - .5) * H / W) ** 2) * 4; o *= (1 - .17 * r2)[..., None]
        if "sars" in s:                                                   # kamera sarsıntısı (dönüş): bütün katmanlar birlikte
            dx, dy, a = s["sars"]; M = cv2.getRotationMatrix2D((W / 2, H / 2), math.degrees(a), 1.012); M[:, 2] += (dx * W / C.W0, dy * W / C.W0); o = cv2.warpAffine(o, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); o = np.maximum(o, 0)
        c = renk.film(o.astype(np.float32)); d = c.copy()
        for k, m in ((0, 1.0005), (2, .9995)): d[..., k] = cv2.warpAffine(c[..., k], np.float32([[m, 0, W / 2 * (1 - m)], [0, m, H / 2 * (1 - m)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        c = d; k = 1.
        if ad == "a": k = yay((t - .4) / 3.2) * (1 - yay((t - D + .9) / .85))
        if ad == "b": k = yay(t / .9)
        if ad == "l": k = 1 - yay((t - D + .5) / .45)
        if ad == "m": k = yay((t - .2) / 2.2) * (1 - yay((t - D + 1.) / .95))
        if ad == "n": k = yay(t / 1.8) * (1 - yay((t - D + 2.4) / 2.2))
        c = c * k
        if yazili:
            for m, px, x, y, fo, ar, a, e, g1, g2, gu in YAZI.get(ad, ()):
                A = belir(t, a, e, g1, g2)
                if isinstance(x, tuple): x, y = delik(s, x[1], y)
                if A > 0: M = yazi(m, px, x, y, fo, ar + (.05 if fo == INCE else .006) * (t - a) / (e - a)); gol = np.clip(cv2.GaussianBlur(cv2.resize(M, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 4.5 * W / C.W0) * 3.4, 0, 1); c = c * (1 - (.62 if fo != INCE else .3) * A * cv2.resize(gol, (W, H), interpolation=cv2.INTER_LINEAR))[..., None]; c = c * (1 - .95 * A * gu * M[..., None]) + (M * A * gu)[..., None] * np.float32([.97, .95, .91])
        gr = np.random.default_rng(f * 7 + ord(ad) * 100003).normal(0, 1, (H, W)).astype(np.float32); gr = cv2.GaussianBlur(gr, (0, 0), .55); l = c.mean(-1); c = c + (gr * (.0065 + .013 * np.clip(l * (1 - l) * 4, 0, 1)))[..., None]; return np.minimum(np.clip(c, 0, 1) * 255 + np.random.default_rng(f).random((H, W, 1), np.float32), 255).astype(np.uint8)


# (metin, punto, x, y, yazı tipi, harf arası, başlangıç, bitiş, belirme, sönme, güç); süreler çekimin kendi saniyesiyle
def _s(m, a, b, x=.5, y=.905, px=37): return (m, px, x, y, SERIF, .018, a, b, .9, .8, .94)
YAZI = dict(
    a=[_s("Her şey döner.", 3.6, 7.0), _s("Dönen her şeyin ortasında bir karanlık vardır.", 7.5, 11.6), ("DEVRAN", 40, ("delik", .0248), -.1177, INCE, .42, 11.9, 17.3, 1.6, 1.2, 1.)],
    b=[_s("Gemiyi dönsün diye yaptık.", 5.9, 9.0), _s("Döndükçe ayağımız yere bastı.", 9.3, 12.9)],
    d=[_s("Yedi yıl ona doğru düştük.", 1.2, 4.9), _s("O hiç kıpırdamadı.", 5.4, 9.2)],
    e=[_s("İçeride domates ektik,", 1.0, 5.0, x=.135, y=.80), _s("çay demledik.", 1.5, 5.0, x=.135, y=.872), _s("Çocuklarımız oldu.", 5.5, 9.3, x=.135, y=.836)],
    h=[_s("Uzayı görebilseydik, bir nehir görürdük.", 1.6, 6.0), _s("Işık da o nehirde yüzer.", 6.6, 10.4), _s("Ama ufkun ötesinde nehir, ışıktan hızlı akar.", 11.0, 15.8), _s("Bir an için gemi, çemberin kendisi oldu.", 18.3, 23.2)],
    i=[_s("Ayaklarımız, başımızdan daha hızlı düşüyor.", 3.0, 7.6)],
    j=[_s("Annemin boncuğu artık aşağıyı gösteriyor.", 1.3, 5.4), _s("Oysa burada aşağı diye bir şey yoktu.", 6.2, 10.6)],
    k=[_s("Ufukta bir duvar yok.", 7.9, 10.4, x=.235, y=.40), _s("Bir ses yok.", 10.7, 12.9, x=.235, y=.40), _s("Yalnızca geri dönüş yok.", 13.2, 15.9, x=.235, y=.40)],
    l=[_s("Arkama baktım.", 2.6, 5.8), _s("Bütün evren bir yüzük kadar kalmıştı.", 6.6, 11.8)],
    m=[_s("Dışarıdan bakan biri için hiç düşmedik.", 2.8, 7.4, y=.79), _s("Hâlâ oradayız. Ufkun kıyısında, dönüyoruz.", 8.0, 13.6, y=.79)],
    n=[_s("Devran döner.", 4.4, 9.2, x=.5225, y=.665, px=40)])


def main():
    from PIL import Image
    p = argparse.ArgumentParser(); p.add_argument("cekim"); p.add_argument("--arka", required=True); p.add_argument("--gemi", required=True); p.add_argument("--cikti", required=True); p.add_argument("--faz", default="0/1"); p.add_argument("--kareler", default=""); p.add_argument("--adim", type=int, default=1); p.add_argument("--bol", type=int, default=1, help="taslak: boyu böl"); A = p.parse_args(); globals().update(W=C.W0 // A.bol, H=C.H0 // A.bol); os.makedirs(A.cikti, exist_ok=True); K = Kurgu(A.arka, A.gemi); fa, fb = map(int, A.faz.split("/")); cv2.setNumThreads(2)
    for ad in A.cekim.split(","):
        n = int(round(C.SURE[ad] * C.FPS)); L = [int(x) for x in A.kareler.split(",")] if A.kareler else list(range(0, n, A.adim)); m = (len(L) + fb - 1) // fb; L = L[fa * m:(fa + 1) * m]                 # ardışık parçalar: anahtar kareler bellekte kalsın
        for f in L:
            yol = f"{A.cikti}/{ad}_{f:04d}.png"
            if os.path.exists(yol): continue
            t0 = time.time(); Image.fromarray(K.kare(ad, f)).save(yol + ".tmp", format="PNG", compress_level=1); os.replace(yol + ".tmp", yol); print(f"BIRLES {ad} {f}/{n} {time.time() - t0:.2f}", flush=True)


if __name__ == "__main__": main()
