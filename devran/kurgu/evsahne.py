"""Annenin evi sahneleri: ev.py'nin ışık geçişleri + kutup çevresinde dönen gökyüzü. Kamera kıpırdamaz, gök döner.

python evsahne.py ev1,ev2,ev3 --gecis klasor --cikti klasor [--faz 0/4] [--kareler 10,20]
ev1: ilk gece, yıldız izleri uzar, biri gider. ev2: gemiden bakınca geçen yıllar; lamba her gece yanar, sonra bir gece yanmaz. ev3: lamba yine yanar.
"""
import argparse, math, os, sys, time
import numpy as np, cv2
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [YER, os.path.join(YER, "..", "blender")]
import renk
W, H, FPS = 1920, 804, 24; SURE = dict(ev1=24., ev2=26., ev3=16., gk=12.); MM, EGIM = 25., math.radians(9.2); KUTUP = math.radians(-10.5), math.radians(20.5); NT, NP = 2112, 8192; DT = .045
def yay(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def egri(t, *k): X, Y = zip(*k); i = min(max(int(np.searchsorted(X, t, "right")) - 1, 0), len(X) - 2); return Y[i] + (Y[i + 1] - Y[i]) * float(yay((t - X[i]) / (X[i + 1] - X[i])))


class Gok:
    """Gökyüzü kutup çevresindeki (açı, dönüş) düzleminde saklanır: iz, dönüş boyunca biriken ışıktır."""
    def __init__(self, tohum=5):
        r = np.random.default_rng(tohum); n = 30000; z = 1 - (1 - math.cos(math.radians(NT * DT))) * r.random(n); th = np.degrees(np.arccos(z)); ph = r.random(n) * NP; F = np.minimum(.030 * (1 - r.random(n)) ** -.78, 2.2); T = r.normal(0, 1, n); C = np.stack([1 + .34 * np.clip(-T, -1, 1.6), .96 + 0 * T, 1 + .42 * np.clip(T, -1.1, 1.5)], 1)
        n2 = 110000; b = r.normal(0, 7.5, n2) + 4 * np.sin(np.arange(n2)); a = r.uniform(0, 360, n2); e = np.radians(62.); x, y, zz = np.cos(np.radians(a)) * np.cos(np.radians(b)), np.sin(np.radians(a)) * np.cos(np.radians(b)), np.sin(np.radians(b)); y, zz = y * math.cos(e) - zz * math.sin(e), y * math.sin(e) + zz * math.cos(e); t2 = np.degrees(np.arccos(np.clip(zz, -1, 1))); p2 = (np.degrees(np.arctan2(y, x)) % 360) / 360 * NP; k = t2 < NT * DT - .3; th, ph = np.r_[th, t2[k]], np.r_[ph, p2[k]]; N1 = n; F = np.r_[F, np.minimum(.010 * (1 - r.random(k.sum())) ** -.7, .5)]; C = np.r_[C, np.tile(np.float64([[1.02, .97, 1.]]), (k.sum(), 1))]
        M, B = np.zeros((NT, NP, 3), np.float32), np.zeros((NT, NP, 3), np.float32);      # M: yıldızların küpü (izler üst üste gelince parlamasın, en parlağı kalsın), B: samanyolunun puslu ışığı
        y = th / DT - .5; sc = np.minimum(.72 / np.maximum(np.sin(np.radians(th)), .06), 9.); nx = np.ceil(sc * 2.6).astype(int)
        for w in np.unique(nx):
            k = nx == w; Y, X, S, Q, mw = y[k], ph[k], sc[k], (F[k, None] * C[k]).astype(np.float32), np.flatnonzero(k) >= N1; dx = np.arange(-w, w + 1); i0, j0 = np.round(X).astype(int), np.round(Y).astype(int); gx = np.exp(-(i0[:, None] + dx - X[:, None]) ** 2 / (2 * S[:, None] ** 2)); ga = gx / gx.sum(1, keepdims=True); gx = gx ** 3; gx /= gx.sum(1, keepdims=True)
            for dy in range(-2, 3):
                j = j0 + dy; gy = np.exp(-(j - Y) ** 2 / (2 * .72 ** 2)); ok = (j >= 0) & (j < NT); a_, b_ = ok & ~mw, ok & mw
                for q, d in enumerate(dx): np.add.at(M, (j[a_], (i0[a_] + d) % NP), Q[a_] ** 3 * (gx[a_, q] * gy[a_] ** 3)[:, None].astype(np.float32)); np.add.at(B, (j[b_], (i0[b_] + d) % NP), Q[b_] * (ga[b_, q] * gy[b_])[:, None].astype(np.float32))
        self.S = np.concatenate([np.zeros((NT, 1, 3), np.float32), np.cumsum(M, 1, dtype=np.float64).astype(np.float32)], 1); g = cv2.GaussianBlur(cv2.resize(np.concatenate([B, B, B], 1), (3 * 1024, NT // 8), interpolation=cv2.INTER_AREA), (0, 0), 9)[:, 1024:2048]; self.sis = g.astype(np.float32)
        tx = 18 / MM; ty = tx * H / W; X, Y = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2); c, s = math.cos(EGIM), math.sin(EGIM); D = np.stack([X * tx, c - s * Y * ty, s + c * Y * ty], -1); D /= np.linalg.norm(D, axis=-1, keepdims=True); a, e = KUTUP; p = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)]); u = np.cross(p, (0, 0, 1.)); u /= np.linalg.norm(u); v = np.cross(p, u); self.th = (np.degrees(np.arccos(np.clip(D @ p, -1, 1))) / DT - .5).astype(np.float32); self.ph = (np.arctan2(D @ v, D @ u) / (2 * math.pi) * NP).astype(np.float32); self.yuk = np.degrees(np.arcsin(D[..., 2])).astype(np.float32); self.az = np.degrees(np.arctan2(D[..., 0], D[..., 1])).astype(np.float32)

    def __call__(self, don, iz):
        """don: dönüş (derece), iz: izin uzunluğu (derece)."""
        L = max(3, int(round(iz / 360 * NP))); L = min(L, NP - 1); A = self.S; T = np.empty((NT, NP, 3), np.float32); T[:, :NP - L] = A[:, L:NP] - A[:, :NP - L]; T[:, NP - L:] = A[:, NP:] - A[:, NP - L:NP] + A[:, 1:L + 1] - A[:, :1]; x = (self.ph + don / 360 * NP) % NP; y = np.cbrt(np.maximum(cv2.remap(T, x, self.th, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP), 0)); s = cv2.remap(self.sis, (x + .5) / NP * 1024 - .5, (self.th + .5) / 8 - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); return y, s


class Sahne:
    def __init__(self, kls): self.kls, self.P, self.A, self.Z = kls, {}, {}, None; self.gok = Gok()
    def al(self, ad):
        """Işık geçişi, tam boy; yoksa en yakın mevsim."""
        if ad not in self.P:
            y = f"{self.kls}/{ad}.npz"
            if not os.path.exists(y): m, *k = ad.split("_"); y = next((q for q in (f"{self.kls}/yaz_{'_'.join(k)}.npz", f"{self.kls}/{m}_gok.npz", f"{self.kls}/yaz_gok.npz") if os.path.exists(q)), None)
            q = np.load(y); g = np.nan_to_num(q["g"].astype(np.float32)); g = cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC) if g.shape[1] != W else g; self.P[ad] = np.maximum(g[..., :3], 0); m = ad.split("_")[0]
            if m not in self.A:                                                # çatı kiremitlerinin arasından gök görünmesin
                a = np.clip(g[..., 3], 0, 1); a[215:700, 1010:1730] = np.maximum(a, cv2.morphologyEx(a, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))))[215:700, 1010:1730]; self.A[m] = a
            if self.Z is None: self.Z = cv2.resize(q["z"].astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
        return self.P[ad]

    def kare(self, ad, f):
        if ad == "gk":                                                     # yalnız gökyüzü, kutup karenin tam ortasında (hızlanan halkalar için)
            t = f / FPS; G = self.gok; eski = G.th, G.ph; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); dx, dy = xx - W / 2, yy - H / 2; G.th, G.ph = (np.hypot(dx, dy) / 1040 * 64 / DT - .5).astype(np.float32), ((np.arctan2(dy, dx) / (2 * math.pi)) % 1 * NP).astype(np.float32); y, s = G(40 + 20 * t, 52.); G.th, G.ph = eski; return bitir(np.minimum((y * 1.35 + s * .9 + np.float32([.0034, .0056, .0120])) * 3.3, 60), f, 77)
        t = f / FPS; D = SURE[ad]; r = np.random.default_rng(900 + f); G = self.gok; tit = 1 + .05 * math.sin(t * 9.1) * math.sin(t * 5.3 + 1) + .03 * math.sin(t * 23.)
        yuk = np.clip(G.yuk / 28, 0, 1)[..., None]; gun = 0.; ay = .10; mev = dict(yaz=1.); lam, kisi, kac = 1.35, "anne", None; firla = None
        if ad == "ev1":
            u = max(0., t - 2.6); don = .55 * u ** 1.62 + .10 * t; iz = .86 * max(0., don - .10 * 2.6); yo = 1.06; zoom = 1.0 + .055 * t / D; firla = t - 14.6
        elif ad == "ev2":                                                     # günler hızlanır, sonunda tek bir alacakaranlığa karışır; sonra bir gece lamba yanmaz
            son = 20.4; a = min(t, son); gunler = .42 * a + .0052 * a ** 3; don = 40 + 13 * a + .55 * a ** 2 + .35 * max(0., t - son); iz = float(np.interp(t, [0, 3, 14, son, son + 2.5], [10, 26, 60, 60, 4])); faz = gunler % 1.; hizi = .42 + .0156 * a * a; ka = float(yay((hizi - 1.7) / 1.6)); ga = float(yay((.5 - abs(faz - .5)) * 3.6 - .55)); gun = (ga * (1 - ka) + .46 * ka) * (1 if t < son else float(1 - yay((t - son) / 1.6))) * .80; ay = .10 + .10 * math.sin(faz * 6.283) ** 2 * (1 - ka); yil = .085 * a + .0016 * a ** 2.55 + .12; q = (yil % 1.) * 4; S = ("yaz", "guz", "kis", "bahar"); i = int(q) % 4; g = float(yay((q % 1. - .55) / .45)); mev = {S[i]: 1 - g, S[(i + 1) % 4]: g}
            if t > son - 1.2: k = float(yay((t - son + 1.2) / 1.2)); mev = {m: v * (1 - k) for m, v in mev.items()}; mev["kis"] = mev.get("kis", 0) + k
            kisi = "anne" if a < 9.5 else "nine"; lam = 1.35 * (1 - gun / .80 * .95) if t < son - .4 else 1.35 * float(1 - yay((t - son + .4) / .5)); zoom = 1.055 + .05 * t / D; yo = 1.; lam *= 1 if t < son + .1 else 0
        else: don = 200 + 1.1 * t; iz = 1.5 + 2.4 * t; mev = dict(bahar=1.); kisi = "kiz"; lam = 1.35 * float(yay((t - 3.2) / .8)) * (1 + .5 * math.exp(-((t - 3.7) / .35) ** 2)); zoom = 1.16 - .11 * float(yay(t / D)); yo = 1.
        # gök
        y, s = G(don, iz); gece = np.float32([.0034, .0056, .0120]) * yuk + np.float32([.015, .018, .024]) * (1 - yuk) ** 2.2; alt = np.exp(-((G.yuk - 1.) / 5.5) ** 2)[..., None] * np.exp(-((G.az + 30) / 26) ** 2)[..., None]; gunduz = np.float32([.13, .25, .50]) * yuk + np.float32([.52, .60, .66]) * (1 - yuk) ** 1.6; ufuk = np.exp(-(G.yuk / 7.) ** 2)[..., None] * np.float32([.55, .24, .08]); al = 4 * gun * (.80 - gun) / .64
        o = (y * 1.25 * (1 - .92 * gun / .8) + s * .9 * (1 - gun)) * np.clip(G.yuk / 9 + .15, 0, 1)[..., None] + gece + alt * np.float32([.030, .019, .011]) + gunduz * gun * .9 + ufuk * al * .8
        # yer
        R, A = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32)
        for m, v in mev.items():
            if v < .004: continue
            g = self.al(f"{m}_gok"); k = np.float32([.42, .62, 1.05]) * (.058 if m != "kis" else .050) * (1 - gun) + np.float32([.80, .90, 1.05]) * gun * 1.15; R += v * g * k + v * self.al(f"{m}_aksam") * (np.float32([.52, .72, 1.05]) * ay * 1.15 * (1 - gun) + np.float32([1.5, .92, .52]) * gun * (.35 + .9 * al)); A += v * self.A[m]
            if lam > .003: l = self.al(f"{m}_lamba_{kisi}"); R += v * l * (3.4 / (1 + .55 * l.max(-1, keepdims=True))) * lam * tit
        h = 1 - np.exp(-np.maximum(self.Z - 40, 0) / 2600.); h = np.where(self.Z > 5e4, 0, h)[..., None]; sis = gece * .9 + np.float32([.010, .013, .020]) + gunduz * gun * .55 + ufuk * al * .25; R = R * (1 - h) + sis * h * A[..., None]; v = (np.exp(-((G.yuk + 1.3) / 1.5) ** 2) * (self.Z > 60) * A)[..., None]; R = R * (1 - .55 * v) + v * .55 * (sis * 1.5 + ay * np.float32([.05, .06, .075])); o = o * (1 - A[..., None]) + R
        if firla is not None and firla > 0:                                   # giden: ufkun ardından yükselen tek ışık
            n = 160; u = np.linspace(0, 1, n) * float(1 - (1 - np.clip(firla / 8.6, 0, 1)) ** 1.5); X, Y = 236 + 330 * u ** 1.65, 590 - 690 * u ** .86; k = np.exp(-(u[-1] - u) * 2.6) * (1 - .75 * float(yay((firla - 6.5) / 2.6))); L = np.zeros((H, W), np.float32)
            for i in range(n - 1): cv2.line(L, (int(X[i] * 16), int(Y[i] * 16)), (int(X[i + 1] * 16), int(Y[i + 1] * 16)), float(k[i]), 2, cv2.LINE_AA, 4)
            L = cv2.GaussianBlur(L, (0, 0), .9); b = np.zeros((H, W), np.float32); x0, y0 = int(X[-1]), int(Y[-1]); (cv2.circle(b, (x0, y0), 3, 1., -1, cv2.LINE_AA) if 0 <= y0 < H else None); b = cv2.GaussianBlur(b, (0, 0), 1.6); hl = cv2.resize(cv2.GaussianBlur(cv2.resize(L + 3 * b, (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 7), (W, H), interpolation=cv2.INTER_LINEAR); w = (1 - A)[..., None]; o = o + w * (L[..., None] * np.float32([1.5, .82, .40]) + b[..., None] * np.float32([26., 20., 13.]) + hl[..., None] * np.float32([1.5, .85, .42])); o += (R * float(np.exp(-((firla - 1.2) / 1.3) ** 2)) * .7) * np.float32([1.3, .85, .55])
        M = np.float32([[zoom, 0, 0], [0, zoom, 0]]); cx, cy = (1180, 330) if ad != "ev1" else (1120, 360); M[0, 2], M[1, 2] = cx * (1 - zoom), cy * (1 - zoom); o = cv2.warpAffine(o.astype(np.float32), M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); o = np.minimum(np.maximum(o, 0) * 3.1 * yo * (1 - .45 * gun), 60)
        return bitir(o, f, 77)


def bitir(o, f, tohum, isima=.12, gren=1.):
    """Filmin öteki kareleriyle aynı son: mercek ışıması, köşe kararması, film eğrisi, gren."""
    o = renk.isima(o.astype(np.float32), isima); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r2 = ((xx / W - .5) ** 2 + ((yy / H - .5) * H / W) ** 2) * 4; o *= (1 - .17 * r2)[..., None]; c = renk.film(o.astype(np.float32)); gr = cv2.GaussianBlur(np.random.default_rng(f * 7 + tohum * 100003).normal(0, 1, (H, W)).astype(np.float32), (0, 0), .55); l = c.mean(-1); c = c + (gr * (.0065 + .013 * np.clip(l * (1 - l) * 4, 0, 1)) * gren)[..., None]; return np.minimum(np.clip(c, 0, 1) * 255 + np.random.default_rng(f).random((H, W, 1), np.float32), 255).astype(np.uint8)


def calistir(sahne, sure):
    p = argparse.ArgumentParser(); p.add_argument("cekim"); p.add_argument("--gecis", default=""); p.add_argument("--cikti", required=True); p.add_argument("--faz", default="0/1"); p.add_argument("--kareler", default=""); A = p.parse_args(); os.makedirs(A.cikti, exist_ok=True); S = sahne(A.gecis); a, b = map(int, A.faz.split("/")); cv2.setNumThreads(1)
    for ad in A.cekim.split(","):
        n = int(round(sure[ad] * FPS)); L = [int(x) for x in A.kareler.split(",")] if A.kareler else range(n)[a::b]
        for f in L:
            y = f"{A.cikti}/{ad}_{f:04d}.png"
            if os.path.exists(y) and not A.kareler: continue
            t0 = time.time(); cv2.imwrite(y + ".tmp.png", S.kare(ad, f)[..., ::-1], [16, 1]); os.replace(y + ".tmp.png", y); print(f"EV {ad} {f}/{n} {time.time() - t0:.2f}", flush=True)


if __name__ == "__main__": calistir(Sahne, SURE)
