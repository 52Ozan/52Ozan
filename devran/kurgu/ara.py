"""Seyrek karelerden akıcı görüntü.

Gemi: her pikselin hangi parçaya ait olduğu ve derinliği bilinir; parça matrisleriyle noktalar istenen ana taşınır (tahmin değil, gerçek hareket).
Gaz: kameranın dönüşü çıkarılır, kalan akış optik akışla bulunur.
"""
import math, os, sys
import numpy as np, cv2
from numba import njit, prange
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(YER, "..", "blender"), os.path.join(YER, "..", "motor")]
import cekimler as C


def kamera(s, W, H):
    """Dünya noktası -> (x, y, derinlik) için 3x4 matris. Piksel merkezleri tam sayılarda."""
    f = W / 2 * s["mm"] / 18; ax = np.asarray(s["ax"], float); K = np.array([[f, 0, (W - 1) / 2], [0, -f, (H - 1) / 2], [0, 0, 1.]]); return K @ np.concatenate([ax, -(ax @ np.asarray(s["kam"], float))[:, None]], 1)


@njit(cache=True, fastmath=True, parallel=True)
def _tara(z, no, M, W, H, x0, y0, serit):
    """Anahtar karenin pikselleri 3x4'lük M[no] ile yeni kareye taşınır, dörtgenler derinlik sınamasıyla doldurulur. Döner: derinlik ve kaynak konumu."""
    h, w = z.shape; X = np.empty((h, w), np.float32); Y = np.empty((h, w), np.float32); D = np.empty((h, w), np.float32)
    for j in prange(h):
        for i in range(w):
            n = no[j, i]; d = z[j, i]
            if d > 5e4: D[j, i] = -1; continue
            m = M[n]; a = i + x0; b = j + y0; q = m[2, 0] * a * d + m[2, 1] * b * d + m[2, 2] * d + m[2, 3]
            if q < .05: D[j, i] = -1; continue
            X[j, i] = (m[0, 0] * a * d + m[0, 1] * b * d + m[0, 2] * d + m[0, 3]) / q; Y[j, i] = (m[1, 0] * a * d + m[1, 1] * b * d + m[1, 2] * d + m[1, 3]) / q; D[j, i] = q
    ZT = np.full((H, W), np.float32(1e9)); U = np.full((H, W), np.float32(-1)); V = np.full((H, W), np.float32(-1)); N = np.zeros((H, W), np.uint8); ZY = np.full((H, W), np.float32(1e9)); UY = np.full((H, W), np.float32(-1)); VY = np.full((H, W), np.float32(-1))
    for t in prange(serit):                                            # her iş parçacığı kendi satır şeridini doldurur
        ya, yb = H * t // serit, H * (t + 1) // serit
        for j in range(h - 1):
            for i in range(w - 1):
                n = no[j, i]
                if D[j, i] < 0 or D[j, i + 1] < 0 or D[j + 1, i] < 0 or D[j + 1, i + 1] < 0: continue
                karma = no[j, i + 1] != n or no[j + 1, i] != n or no[j + 1, i + 1] != n                      # ayrı hareket eden iki parçanın sınırı
                y1 = min(Y[j, i], Y[j, i + 1], Y[j + 1, i], Y[j + 1, i + 1]); y2 = max(Y[j, i], Y[j, i + 1], Y[j + 1, i], Y[j + 1, i + 1])
                if y2 < ya - 1 or y1 > yb: continue
                x1 = min(X[j, i], X[j, i + 1], X[j + 1, i], X[j + 1, i + 1]); x2 = max(X[j, i], X[j, i + 1], X[j + 1, i], X[j + 1, i + 1]); dm = min(D[j, i], D[j, i + 1], D[j + 1, i], D[j + 1, i + 1]); dM = max(D[j, i], D[j, i + 1], D[j + 1, i], D[j + 1, i + 1])
                if x2 < 0 or x1 > W - 1 or x2 - x1 > 24 or y2 - y1 > 24: continue
                if karma or dM > dm * 1.06 + .02 and (x2 - x1 > 1.8 or y2 - y1 > 1.8):                               # derinlik uçurumu: açılan yarık, uzaktaki yüzeyin rengiyle yedeğe yazılır
                    if D[j, i] == dM: fu, fv = i, j
                    elif D[j, i + 1] == dM: fu, fv = i + 1, j
                    elif D[j + 1, i] == dM: fu, fv = i, j + 1
                    else: fu, fv = i + 1, j + 1
                    for py in range(max(ya, int(math.ceil(y1 - .3))), min(yb - 1, int(math.floor(y2 + .3))) + 1):
                        for px in range(max(0, int(math.ceil(x1 - .3))), min(W - 1, int(math.floor(x2 + .3))) + 1):
                            if dM < ZY[py, px]: ZY[py, px] = dM; UY[py, px] = fu; VY[py, px] = fv
                    continue
                for tri in range(2):
                    if tri == 0: ax, ay, ad, au, av = X[j, i], Y[j, i], D[j, i], 0., 0.; bx, by, bd, bu, bv = X[j, i + 1], Y[j, i + 1], D[j, i + 1], 1., 0.; cx, cy, cd, cu, cv = X[j + 1, i], Y[j + 1, i], D[j + 1, i], 0., 1.
                    else: ax, ay, ad, au, av = X[j + 1, i + 1], Y[j + 1, i + 1], D[j + 1, i + 1], 1., 1.; bx, by, bd, bu, bv = X[j + 1, i], Y[j + 1, i], D[j + 1, i], 0., 1.; cx, cy, cd, cu, cv = X[j, i + 1], Y[j, i + 1], D[j, i + 1], 1., 0.
                    ar = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
                    if abs(ar) < 1e-7: continue
                    for py in range(max(ya, int(math.ceil(min(ay, by, cy) - 1e-4))), min(yb - 1, int(math.floor(max(ay, by, cy) + 1e-4))) + 1):
                        for px in range(max(0, int(math.ceil(min(ax, bx, cx) - 1e-4))), min(W - 1, int(math.floor(max(ax, bx, cx) + 1e-4))) + 1):
                            s = ((px - ax) * (cy - ay) - (py - ay) * (cx - ax)) / ar; r = ((bx - ax) * (py - ay) - (by - ay) * (px - ax)) / ar
                            if s < -1e-3 or r < -1e-3 or s + r > 1.001: continue
                            d = ad + s * (bd - ad) + r * (cd - ad)
                            if d < ZT[py, px]: ZT[py, px] = d; U[py, px] = i + au + s * (bu - au) + r * (cu - au); V[py, px] = j + av + s * (bv - av) + r * (cv - av); N[py, px] = n
    return ZT, U, V, N, ZY, UY, VY


@njit(parallel=True, cache=True)
def cam_ayikla(z, no):
    """Pencere camı bazı piksellerde kendi derinliğini yazar (yansıyan örnek). 5x5 çevresinde yalnız kalan böyle pikseller arkadaki yüzeyin derinliğini alır."""
    h, w = z.shape; zo = z.copy(); mo = no.copy(); say = np.zeros(h, np.int64)
    for j in prange(2, h - 2):
        for i in range(2, w - 2):
            d = z[j, i]
            if d > 5e4: continue
            ayni = 0; uzak = 0; yakin = 99; bz = d; bn = no[j, i]
            for b in range(-2, 3):
                for a in range(-2, 3):
                    q = z[j + b, i + a]
                    if q < d * 1.012: ayni += 1
                    elif q < 5e4:
                        uzak += 1; u = a * a + b * b
                        if u < yakin: yakin = u; bz = q; bn = no[j + b, i + a]
            if ayni <= 4 and uzak >= 15: zo[j, i] = bz; mo[j, i] = bn; say[j] += 1
    return zo, mo, say.sum()


def doldur(g, z, no, tur=3):
    """Kenar piksellerinde (kısmi örtme) derinlik yoksa en yakın komşudan alınır: kenar yumuşatması taşınırken kaybolmasın."""
    for _ in range(tur):
        bos = (z > 5e4) & ((g[..., 3] > .004) | (g[..., :3].max(-1) > .01))
        if not bos.any(): break
        zi = np.where(z > 5e4, 0, z); e = zi * 0; m = no * 0
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            q = np.roll(zi, (dy, dx), (0, 1)); k = (e == 0) & (q > 0); e = np.where(k, q, e); m = np.where(k, np.roll(no, (dy, dx), (0, 1)), m)
        k = bos & (e > 0); z = np.where(k, e, z); no = np.where(k, m, no)
    # bir piksellik dış kuşak: dörtgenler kenarın dışına kadar uzansın (orada saydamlık sıfırdır)
    zi = np.where(z > 5e4, 0, z); e = cv2.dilate(zi.astype(np.float32), np.ones((3, 3), np.uint8)); m = cv2.dilate(no, np.ones((3, 3), np.uint8)); k = (z > 5e4) & (e > 0); return np.where(k, e, z).astype(np.float32), np.where(k, m, no)


def arka_ayikla(g, z):
    """Önündeki cismin kenarına bitişik arka pikseller iki rengin karışımıdır; arka yüzeyle taşınınca siluetin yanında benek bırakır. Renkleri aynı yüzeyin temiz komşularından alınır."""
    zi = np.minimum(z, 5e4).astype(np.float32); m = (zi > cv2.erode(zi, np.ones((3, 3), np.uint8)) * 1.012 + .015) & (zi < 4.9e4); y, x = np.nonzero(m)
    if not len(y): return g
    h, w = z.shape; z0 = zi[y, x]; top = np.zeros((len(y), 4), np.float32); ag = np.zeros(len(y), np.float32)
    for b in range(-3, 4):
        for a in range(-3, 4):
            r = a * a + b * b
            if r == 0 or r > 10: continue
            j, i = np.clip(y + b, 0, h - 1), np.clip(x + a, 0, w - 1); q = (~m[j, i] & (np.abs(zi[j, i] - z0) < .025 * z0 + .05)).astype(np.float32) / r; top += g[j, i] * q[:, None]; ag += q
    k = ag > 0; g = g.copy(); g[y[k], x[k]] = top[k] / ag[k, None]; return g


def beneksiz(o, Z):
    """Siluetlerde taşımadan kalan tek piksellik benekler komşuların ortancasıyla kapanır. Benzer komşusu olan ince çizgilere (ip, tutamak) dokunulmaz."""
    k = np.ones((3, 3), np.uint8); z = np.minimum(Z, 5e4).astype(np.float32); m = cv2.dilate(z, k) > cv2.erode(z, k) * 1.02 + .02; m = cv2.dilate(m.astype(np.uint8), k) > 0; g = np.log1p(np.maximum(o[..., :3], 0).mean(-1) * 8); say = np.zeros(g.shape, np.uint8)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)): say += np.abs(g - np.roll(g, (dy, dx), (0, 1))) < .12
    b = m & (say <= 1); o = np.where(b[..., None], np.dstack([cv2.medianBlur(np.ascontiguousarray(o[..., c], np.float32), 3) for c in range(4)]), o).astype(np.float32) if b.any() else o
    e = cv2.dilate(z, k) > cv2.erode(z, k) * 1.012 + .015; e = cv2.GaussianBlur(e.astype(np.float32), (3, 3), .7)[..., None]; return o * (1 - e) + cv2.GaussianBlur(o, (3, 3), .62) * e


def yapistir(Z):
    """Kenarda iki yüzey arasında gerilen piksellerin ara derinliği, yakın olan yüzeye yapıştırılır; yoksa odak bulanıklığında olmayan bir katman doğar."""
    k = np.ones((3, 3), np.uint8); q = np.minimum(Z, 5e4).astype(np.float32); a, b = cv2.erode(q, k), cv2.dilate(q, k); u = np.log(np.maximum(q, 1e-3) / a) / np.log(np.maximum(b / a, 1.0001)); return np.where((b > a * 1.03 + .02) & (Z < 5e4), np.where(u < .5, a, b), Z).astype(np.float32)


def yama(o, Z, m):
    """Hiçbir anahtar karede görünmeyen küçük alanlar (m), kenarlarındaki uzak yüzeyin ayna görüntüsüyle kapanır."""
    h, w = Z.shape; n, et, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8)); gec = ~m & (o[..., 3] > .5) & (Z < 1e8); kay = np.zeros((h, w), bool); k5 = np.ones((5, 5), np.uint8)
    for c in range(1, n):
        x, y, a, b, _ = st[c]; dl = np.s_[max(0, y - 4):y + b + 4, max(0, x - 4):x + a + 4]; e = et[dl] == c; q = (cv2.dilate(e.astype(np.uint8), k5) > 0) & gec[dl]
        if not q.any(): continue
        z = Z[dl][q]; u, v = np.percentile(z, (4, 96)); kay[dl] |= q & (Z[dl] > (math.sqrt(u * v) if v > u * 1.06 else 0))       # önde duran direk değil, arkadaki duvar örnek alınır
    if not kay.any(): return o, Z
    _, l = cv2.distanceTransformWithLabels((~kay).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); yer = np.zeros(int(l.max()) + 1, np.int64); yer[l[kay]] = np.flatnonzero(kay); y, x = np.nonzero(m); s = yer[l[y, x]]; sy, sx = s // w, s % w; ay, ax = np.clip(2 * sy - y, 0, h - 1), np.clip(2 * sx - x, 0, w - 1); iyi = gec[ay, ax] & (np.abs(Z[ay, ax] - Z[sy, sx]) < .12 * Z[sy, sx]); ay, ax = np.where(iyi, ay, sy), np.where(iyi, ax, sx)
    o = o.copy(); Z = Z.copy(); o[y, x] = o[ay, ax]; Z[y, x] = Z[sy, sx]; g = cv2.GaussianBlur(o, (0, 0), 1.6); e = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.2)[..., None]; return np.where(m[..., None], g, o * (1 - e) + g * e).astype(np.float32), Z


YAMALI = ("b", "x")                                                            # ardında gökyüzü değil oda ya da bahçe olan çekimler: açılan delik siyah kalamaz


class Gemi:
    """Bir çekimin Cycles anahtar karelerinden istenen kareyi kurar. Anahtarlar film boyundan küçük çekilmiş olabilir (boy); taşıma sırasında büyür."""
    def __init__(self, kls, ad, W=1920, H=804):
        self.kls, self.ad, self.W, self.H = kls, ad, W, H; self.K = sorted(int(x.split("_")[1]) for x in os.listdir(kls) if x.startswith(ad + "_") and x.endswith("_g.npz")); self.bel = {}; self.boy = {}

    def anahtar(self, k):
        if k not in self.bel:
            q = np.load(f"{self.kls}/{self.ad}_{k:04d}_g.npz"); g = np.nan_to_num(q["g"].astype(np.float32)); zk = q["z"]; z = np.where(zk == 65535, np.float32(1e10), .02 * np.exp(zk.astype(np.float32) / 65000 * math.log(2.5e6))).astype(np.float32); no0 = q["i"]; yer = [int(v) for v in q["yer"]]; b = (int(q["boy"]) if "boy" in q else C.W0) // self.W
            if b > 1 and g.shape[0] > 2:                               # taslak boyu: anahtarlar küçültülür
                x, y = -yer[0] % b, -yer[1] % b; g = g[y:, x:]; h_, w_ = g.shape[0] // b, g.shape[1] // b; g = cv2.resize(g[:h_ * b, :w_ * b], (w_, h_), interpolation=cv2.INTER_AREA); z = z[y + b // 2::b, x + b // 2::b][:h_, :w_].copy(); no0 = no0[y + b // 2::b, x + b // 2::b][:h_, :w_].copy(); yer = [(yer[0] + x) // b, (yer[1] + y) // b]
            for _ in range(2):
                if min(z.shape) > 8: z, no0, _s = cam_ayikla(z, no0)
            z, no = doldur(g, z, no0); g = arka_ayikla(g, z); s = C.durum(self.ad, k / C.FPS); bw = int(q["boy"]) // max(b, 1) if "boy" in q else self.W; self.boy[k] = bw, round(bw * self.H / self.W); P = kamera(s, *self.boy[k]); self.bel[k] = (g, z, no, tuple(yer), P, C.dunya(s))
            if len(self.bel) > 5: self.bel.pop(min(self.bel, key=lambda a: abs(a - k) if a != k else -1) if False else max(self.bel, key=lambda a: abs(a - k)))
        return self.bel[k]

    def tasi(self, k, s1, P1, L1):
        """k anahtar karesini s1 anına taşır: derinlik, RGBA, parça numarası."""
        g, z, no, (x0, y0), P0, L0 = self.anahtar(k)
        if g.shape[0] < 2: return None
        ters = np.linalg.inv(np.concatenate([P0, [[0, 0, 0, 1]]])); n = max(max(L0), int(no.max())) + 1; M = np.zeros((n, 3, 4))
        for i in range(n):
            if i in L0 and i in L1: M[i] = P1 @ (np.asarray(L1[i]) @ np.linalg.inv(np.asarray(L0[i]))) @ ters
        Z, U, V, N, ZY, UY, VY = _tara(z, no, M, self.W, self.H, x0, y0, 16); r = cv2.remap(g, U, V, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT); r[U < 0] = 0; y = cv2.remap(g, UY, VY, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT); return Z, np.maximum(r, 0), N, np.where((UY >= 0) & (y[..., 3] > .98), ZY, 1e9).astype(np.float32), y

    def gok(self, k, s1):
        """k anahtar karesinde gökyüzünün görüldüğü yönler, s1'in bakışıyla."""
        g, _, _, (x0, y0), _, _ = self.anahtar(k); s0 = C.durum(self.ad, k / C.FPS); kw, kh = self.boy.get(k, (self.W, self.H)); A = lambda s, w, h: kamera({**s, "kam": (0, 0, 0)}, w, h)[:, :3]; h, w = g.shape[:2]; p = max(0, -x0); q = np.ones((kh, kw + 2 * p), np.uint8); q[y0:y0 + h, x0 + p:x0 + p + w] = g[..., 3] < .5
        return cv2.warpPerspective(q, np.array([[1, 0, p], [0, 1, 0], [0, 0, 1.]]) @ A(s0, kw, kh) @ np.linalg.inv(A(s1, self.W, self.H)), (self.W, self.H), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP) > 0

    def kare(self, f):
        """f karesi: RGBA (önceden çarpılmış), derinlik, parça numarası."""
        W, H = self.W, self.H; s1 = C.durum(self.ad, f / C.FPS); P1 = kamera(s1, W, H); L1 = C.dunya(s1); K = self.K; j = int(np.searchsorted(K, f)); yak = [k for k in K[max(0, j - 2):j + 2]]; ad = np.median(np.diff(K)) if len(K) > 1 else 8; L = []
        for k in yak:
            u = abs(k - f) / (1.5 * ad)
            if u < 1 or len(L) == 0 and k == yak[-1]: L.append((math.cos(u * math.pi / 2) ** 2 + 1e-3, k))
        T = [(w, k, self.tasi(k, s1, P1, L1)) for w, k in L]; T = [t for t in T if t[2] is not None]
        if not T: return np.zeros((H, W, 4), np.float32), np.full((H, W), 1e9, np.float32), np.zeros((H, W), np.uint8), P1, L1
        ZM = np.min([t[2][0] for t in T], 0)
        # yalnız bir uzak karede görünen "ön" yüzey güvenilmez: en yakın iki karenin derinliği esas alınır
        top = np.zeros((H, W, 4), np.float32); ag = np.zeros((H, W), np.float32); NO = np.zeros((H, W), np.uint8)
        for w, k, (Z, r, N, _, _) in sorted(T, key=lambda t: t[0]):
            m = (Z < ZM * (1.0035 if self.ad == "e" else 1.012) + .06); top += r * (w * m)[..., None]; ag += w * m; NO = np.where(m & (Z < 1e8), N, NO)
        o = top / np.maximum(ag, 1e-6)[..., None]; bos = (ZM > 1e8) | (o[..., 3] < .5)
        if self.ad not in "ck" and bos.any():                              # direklerin arkasında açılan yerler daha uzak anahtarlarda görünüyorsa oradan alınır
            gk = np.zeros((H, W), bool); b0 = bos.copy()
            for k in K[max(0, j - 1):j + 1]: gk |= self.gok(k, s1)
            bos &= ~cv2.dilate(gk.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
            for k in sorted((k for k in K[max(0, j - 3):j + 3] if k not in [t[1] for t in T]), key=lambda k: abs(k - f)):
                if bos.sum() < (40 if self.ad in YAMALI else 250): break
                t = self.tasi(k, s1, P1, L1)
                if t is None: continue
                m = bos & (t[0] < 1e8) & (t[1][..., 3] > .9); o = np.where(m[..., None], t[1], o); ZM = np.where(m, t[0], ZM); NO = np.where(m, t[2], NO); bos &= ~m; b0 &= ~m
            bos = bos if self.ad in YAMALI else b0
        for w, k, (Z, r, N, ZY, y) in sorted(T, key=lambda t: t[0]):       # hiçbir karede görünmeyen yarıklar
            m = bos & (ZY < 1e8); o = np.where(m[..., None], y, o); ZM = np.where(m, ZY, ZM); bos = bos & ~m if self.ad in YAMALI else bos
        if self.ad in YAMALI and bos.any(): o, ZM = yama(o, ZM, bos); self.delik = int(bos.sum())
        dolu = (o[..., 3] > .9).astype(np.float32); n8 = cv2.boxFilter(dolu, -1, (3, 3), normalize=False); m = (o[..., 3] < .5) & (n8 >= 6)      # tek piksellik delikler komşulardan kapanır
        if m.any(): q = cv2.boxFilter(o * dolu[..., None], -1, (3, 3), normalize=False) / np.maximum(n8, 1)[..., None]; zq = cv2.boxFilter(np.where(dolu > 0, np.minimum(ZM, 5e4), 0).astype(np.float32), -1, (3, 3), normalize=False) / np.maximum(n8, 1); o = np.where(m[..., None], q, o).astype(np.float32); ZM = np.where(m, zq, ZM).astype(np.float32)
        return beneksiz(o, ZM), yapistir(ZM) if self.ad == "x" else ZM, NO, P1, L1


def hiz(Z, NO, ad, f, P1, L1, W, H, sure=.5):
    """Deklanşör süresince (kare cinsinden) her pikselin ekrandaki yolu."""
    s2 = C.durum(ad, min(f + sure, C.SURE[ad] * C.FPS) / C.FPS); P2 = kamera(s2, W, H); L2 = C.dunya(s2); ters = np.linalg.inv(np.concatenate([P1, [[0, 0, 0, 1]]])); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); d = np.where(Z > 1e8, 0, Z); vx, vy = xx * 0, xx * 0
    for i in np.unique(NO):
        if i == 0 or i not in L1: continue
        M = P2 @ (np.asarray(L2[i]) @ np.linalg.inv(np.asarray(L1[i]))) @ ters; m = (NO == i) & (d > 0); a, b, c = xx[m], yy[m], d[m]; q = (M[2, 0] * a + M[2, 1] * b + M[2, 2]) * c + M[2, 3]; vx[m] = ((M[0, 0] * a + M[0, 1] * b + M[0, 2]) * c + M[0, 3]) / q - a; vy[m] = ((M[1, 0] * a + M[1, 1] * b + M[1, 2]) * c + M[1, 3]) / q - b
    return np.dstack([np.clip(vx, -90, 90), np.clip(vy, -90, 90)]).astype(np.float32)


def suzdur(g, v):
    """Hareket bulanıklığı: v boyunca ortalama. Hız alanı hareketli parçanın dışına taşırılır ki kenar da bulansın."""
    L = np.hypot(v[..., 0], v[..., 1]); m = float(L.max())
    if m < 1.2: return g
    h, w = L.shape; q = 8; r = int(m / q) + 2; kl = cv2.resize(np.dstack([v, L]), (w // q, h // q), interpolation=cv2.INTER_AREA); b = cv2.dilate(kl[..., 2], np.ones((2 * r + 1, 2 * r + 1), np.uint8)); top = cv2.boxFilter(kl[..., :2] * kl[..., 2:3], -1, (2 * r + 1, 2 * r + 1)); yon = top / np.maximum(np.hypot(top[..., 0], top[..., 1]), 1e-6)[..., None]; V = cv2.resize(yon * b[..., None], (w, h), interpolation=cv2.INTER_LINEAR); V = np.where((L > .3)[..., None], v, V)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); n = int(min(16, max(4, math.ceil(m / 2.2)))); o = np.zeros_like(g)
    for k in range(n): u = (k + .5) / n - .5; o += cv2.remap(g, xx + V[..., 0] * u, yy + V[..., 1] * u, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return o / n


# ---------------------------------------------------------------- gaz ve gökyüzü
def _T(a): return np.dstack([np.log1p(np.maximum(a[..., :3], 0) * 3), a[..., 3]])
def _iT(a): return np.dstack([np.expm1(np.maximum(a[..., :3], 0)) / 3, np.clip(a[..., 3], 0, 1)])
_dis = [None]


def halka(t, yari=6., n=13):
    """Işık halkasının iç kenarında bir pikselden ince olan üçüncü görüntü örneklemede noktalanır; doku yönünde ortalayınca kesintisiz ince çizgiye döner. t: _T uzayında kare."""
    yari = yari * t.shape[1] / 1600; g = t[..., :3].mean(-1); y = cv2.GaussianBlur(g, (0, 0), 1.); gx, gy = cv2.Sobel(y, cv2.CV_32F, 1, 0), cv2.Sobel(y, cv2.CV_32F, 0, 1); J = cv2.GaussianBlur(np.dstack([gx * gx, gy * gy, gx * gy]), (0, 0), 3.2); koh = np.sqrt((J[..., 0] - J[..., 1]) ** 2 + 4 * J[..., 2] ** 2) / (J[..., 0] + J[..., 1] + 1e-6)
    K = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)); ac = cv2.morphologyEx(g, cv2.MORPH_OPEN, K); hk = cv2.boxFilter((ac < .12).astype(np.float32), -1, (15, 15)); m = ((g - ac > .10) & (ac < .12)).astype(np.float32); m = cv2.GaussianBlur(cv2.dilate(m, K), (0, 0), 1.5) * np.clip((koh - .55) / .25, 0, 1) * np.clip(hk * 3 - 1, 0, 1)      # karanlığın içindeki ince parlak çizginin çevresi
    if m.max() < .01: return t
    aci = .5 * np.arctan2(2 * J[..., 2], J[..., 0] - J[..., 1]) + np.pi / 2; ux, uy = np.cos(aci).astype(np.float32), np.sin(aci).astype(np.float32); yy, xx = np.mgrid[0:g.shape[0], 0:g.shape[1]].astype(np.float32); o = np.zeros_like(t); ag = 0.
    for k in np.linspace(-yari, yari, n): w = float(np.exp(-(k / yari * 1.5) ** 2)); o += np.float32(w) * cv2.remap(t, xx + ux * np.float32(k), yy + uy * np.float32(k), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); ag += w
    return t * (1 - m[..., None]) + o * np.float32(1 / ag) * m[..., None]


def noktasiz(t, r=2, e=.0007):
    """Işın adımlarının serpilmesinden kalan ince nokta dokusu: rehberli süzgeç. Bulut kenarı, halka, parlak lif gibi büyük farklar olduğu gibi kalır. t: _T uzayında kare."""
    k = lambda q: cv2.GaussianBlur(q, (2 * r + 1, 2 * r + 1), 1.05); Y = t[..., :3] @ np.float32([.3, .59, .11]); m = k(Y); v = k(Y * Y) - m * m; ort = k(t); A = (k(t * Y[..., None]) - ort * m[..., None]) / (v + np.float32(e))[..., None]; return k(A) * Y[..., None] + k(ort - A * m[..., None])


DURAN = ("w", "s")                                                             # ışık halkasının kadrajda yerinden oynamadığı çekimler: orada parlak çizgi hiç taşınmamalı


def aykiri(F):
    """Karanlıkta eşleşme belirsizdir; akış orada tek başına sıçrayıp komşudaki ince halkayı boşluğa kopyalar. Çevresinin ortancasından kopan yamalar ortancaya çekilir."""
    h, w = F.shape[:2]; q = 4; k = cv2.resize(F, (w // q, h // q), interpolation=cv2.INTER_NEAREST); m = cv2.resize(np.dstack([cv2.medianBlur(np.clip(k[..., c] * 4 + 128, 0, 255).astype(np.uint8), 15).astype(np.float32) / 4 - 32 for c in (0, 1)]), (w, h), interpolation=cv2.INTER_LINEAR); d = np.hypot(F[..., 0] - m[..., 0], F[..., 1] - m[..., 1]); s = np.clip((d - (2.5 + .8 * np.hypot(m[..., 0], m[..., 1]))) / 2., 0, 1).astype(np.float32); s = np.where(np.abs(m).max(-1) > 30, 0, s)[..., None]; return F * (1 - s) + m * s


class Arka:
    """Bir çekimin seyrek kara delik karelerinden istenen kareyi kurar (RGB + yıldız geçirgenliği)."""
    def __init__(self, kls, ad):
        self.kls, self.ad = kls, ad; self.K = sorted(int(x.split("_")[1]) for x in os.listdir(kls) if x.startswith(ad + "_") and x.endswith("_a.npz")); self.bel = {}

    def oku(self, k):
        if k not in self.bel:
            t = _T(np.minimum(np.nan_to_num(np.load(f"{self.kls}/{self.ad}_{k:04d}_a.npz")["a"].astype(np.float32), posinf=200), 200)); self.bel[k] = halka(t if self.ad == "k" else noktasiz(t), 3. if self.ad == "h" else 6.)
            if len(self.bel) > 3: self.bel.pop(min(self.bel))
        return self.bel[k]

    def dondur(self, a, k, s1):
        """Kamera dönüşünü ve odak değişimini çıkarır: k karesi s1'in bakışıyla."""
        h, w = a.shape[:2]; s0 = C.durum(self.ad, k / C.FPS)
        if s1["mot"].get("proj") == 2:                                     # ufkun içi: bakış bir düzlem değil, bütün gökyüzü; gözlemci sürüklendikçe görüntü merkezin çevresinde döner
            pay = float(np.interp((s0["t"] + s1["t"]) / 2, (19, 22, 25, 30), (.40, .58, .80, 1.02))); M = np.eye(3); M[:2] = cv2.getRotationMatrix2D(((w - 1) / 2, (h - 1) / 2), -(s1["donus"] - s0["donus"]) * pay, s1["mm"] / s0["mm"]); H = np.linalg.inv(M); return cv2.warpPerspective(a, H, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE), H
        K = lambda s: np.array([[w / 2 * s["mm"] / 18, 0, (w - 1) / 2], [0, -w / 2 * s["mm"] / 18, (h - 1) / 2], [0, 0, 1.]]); H = K(s0) @ np.asarray(s0["ax"]) @ np.asarray(s1["ax"]).T @ np.linalg.inv(K(s1)); return cv2.warpPerspective(a, H, (w, h), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE), H

    def kare(self, f):
        K = self.K; i = K[max(0, int(np.searchsorted(K, f, "right")) - 1)]; j = K[min(len(K) - 1, int(np.searchsorted(K, f)))]
        if i == j or f >= K[-1]: return _iT(self.oku(i if i <= f else j))
        u = (f - i) / (j - i); s1 = C.durum(self.ad, f / C.FPS); (A, HA), (B, HB) = self.dondur(self.oku(i), i, s1), self.dondur(self.oku(j), j, s1); gri = lambda t: np.clip((t[..., :3] @ np.float32([.3, .59, .11])) * 105 + (1 - t[..., 3]) * 18, 0, 255).astype(np.uint8); h, w = A.shape[:2]
        if _dis[0] is None: d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(1); d.setPatchSize(12); d.setPatchStride(5); _dis[0] = d
        a, b = gri(A), gri(B); F, G = _dis[0].calc(a, b, None), _dis[0].calc(b, a, None); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        if self.ad in DURAN: F, G = aykiri(F), aykiri(G)
        def kay(x, y, M): q = M[2, 0] * x + M[2, 1] * y + M[2, 2]; return ((M[0, 0] * x + M[0, 1] * y + M[0, 2]) / q).astype(np.float32), ((M[1, 0] * x + M[1, 1] * y + M[1, 2]) / q).astype(np.float32)
        def pay(sx, sy): return np.minimum(np.minimum(sx, w - 1 - sx), np.minimum(sy, h - 1 - sy))       # kaynak karenin kenarına uzaklık (piksel)
        ic = np.minimum(pay(*kay(xx, yy, HA)), pay(*kay(xx, yy, HB))); e = int(.045 * w)         # kadraja yeni giren (ya da çıkan) şeritte eşleşme yoktur: genişliği içerideki akıştan ölçülür
        def bant(q): return 14 + 1.25 * float(np.percentile(np.abs(q), 92))
        pay4 = [max(bant(F[s_ + (c,)]), bant(G[s_ + (c,)])) for s_, c in (((slice(None), slice(e, 2 * e)), 0), ((slice(None), slice(-2 * e, -e)), 0), ((slice(e, 2 * e), slice(None)), 1), ((slice(-2 * e, -e), slice(None)), 1))]
        sol, sag, ust, alt = (int(min(v, .2 * w)) if v > 15.5 else 0 for v in pay4); m = ic > (14 if np.abs(HA - np.eye(3)).max() > .05 else -9); m[:, :sol] = False; m[:, w - sag:] = False; m[:ust] = False; m[h - alt:] = False
        if not m.all() and m.any():                                        # orada akış içeriden uzatılır, renk yalnız o kenarı gören kareden alınır
            _, e = cv2.distanceTransformWithLabels((~m).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); yer = np.zeros(int(e.max()) + 1, np.int64); yer[e[m]] = np.flatnonzero(m); e = yer[e]; F, G = (q.reshape(-1, 2)[e] for q in (F, G))
        xa, ya = kay(xx - u * F[..., 0], yy - u * F[..., 1], HA); xb, yb = kay(xx - (1 - u) * G[..., 0], yy - (1 - u) * G[..., 1], HB); kes = lambda q: np.clip((q + 1.) / 10, 0, 1).astype(np.float32) + 1e-4       # özgün kareden tek adımda okunur: hem keskin kalır hem kadraj dışı da bulunur
        wa, wb = (1 - u) * kes(pay(xa, ya)), u * kes(pay(xb, yb)); wa = (wa / (wa + wb))[..., None]; a, b = cv2.remap(self.oku(i), xa, ya, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), cv2.remap(self.oku(j), xb, yb, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); o = wa * a + (1 - wa) * b
        if self.ad not in DURAN: return _iT(o)
        fark = lambda p, q: cv2.GaussianBlur(np.abs(p - q).max(-1), (0, 0), 2.); s = np.clip((fark(a, b) - fark(A, B) - .02) / .06, 0, 1)                      # taşınan iki kare birbirini tutmuyor, duran iki kare tutuyorsa orada hareket yoktur
        if np.abs(HA - np.eye(3)).max() > .05: s *= np.clip((ic - 3) / 20, 0, 1)      # kadraj kenarında iki kareden biri orayı görmez
        if s.max() > 0: s = cv2.GaussianBlur(cv2.dilate(s, np.ones((5, 5), np.uint8)), (0, 0), 1.6)[..., None]; wa, wb = (1 - u) * kes(pay(*kay(xx, yy, HA))), u * kes(pay(*kay(xx, yy, HB))); wa = (wa / (wa + wb))[..., None]; o = o * (1 - s) + (wa * A + (1 - wa) * B) * s
        return _iT(o)
