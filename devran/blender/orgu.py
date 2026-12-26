"""Örgü kurucu: paneller, borular, dönel gövdeler. Hepsi tek bir numpy havuzunda toplanıp Blender örgüsüne çevrilir."""
import math
import numpy as np
import bpy


def birim(v):
    v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Orgu:
    """Yüz başına malzeme (ad) ve 0..1 arası bir 'var' sayısı (ton oynaması) taşır."""

    def __init__(self, tohum=1):
        self.V, self.F, self.M, self.K, self.n, self.r, self.mats, self.PK, self.WH = [], [], [], [], 0, np.random.default_rng(tohum), [], [], []

    def mat(self, ad):
        if ad not in self.mats: self.mats.append(ad)
        return self.mats.index(ad)

    def ekle(self, v, f, mat, var=None, pk=None, wh=(0., 0.)):
        """pk: köşe başına panel içi konum (m), wh: panelin boyu (m); gölgelendirici kenar aşınması ve perçinleri bunlardan çizer."""
        v = np.asarray(v, float).reshape(-1, 3); m = self.mat(mat); k = self.r.random() if var is None else var; self.PK.append(np.zeros((len(v), 2)) if pk is None else pk); self.WH += [(*wh, self.r.random())] * len(f)
        self.V.append(v); self.F += [tuple(int(i) + self.n for i in q) for q in f]; self.M += [m] * len(f); self.K += [k] * len(f); self.n += len(v)

    # ---- temel biçimler ----
    def kutu(self, c, b, mat, E=None, pah=.06, var=None):
        """Pahlı kutu. c: merkez, b: boyutlar, E: satırları kutunun x, y, z eksenleri."""
        E = np.eye(3) if E is None else np.asarray(E, float); h = np.asarray(b, float) / 2; p = min(pah, *(h * .8)); P = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    P += [(sx * h[0], sy * (h[1] - p), sz * (h[2] - p)), (sx * (h[0] - p), sy * h[1], sz * (h[2] - p)), (sx * (h[0] - p), sy * (h[1] - p), sz * h[2])]
        i = lambda sx, sy, sz, k: (sx * 4 + sy * 2 + sz) * 3 + k; F = []
        for s in (0, 1):
            F += [(i(s, 0, 0, 0), i(s, 1, 0, 0), i(s, 1, 1, 0), i(s, 0, 1, 0)), (i(0, s, 0, 1), i(1, s, 0, 1), i(1, s, 1, 1), i(0, s, 1, 1)), (i(0, 0, s, 2), i(1, 0, s, 2), i(1, 1, s, 2), i(0, 1, s, 2))]
            for t in (0, 1):
                F += [(i(s, t, 0, 0), i(s, t, 1, 0), i(s, t, 1, 1), i(s, t, 0, 1)), (i(0, s, t, 1), i(1, s, t, 1), i(1, s, t, 2), i(0, s, t, 2)), (i(s, 0, t, 0), i(s, 1, t, 0), i(s, 1, t, 2), i(s, 0, t, 2))]
                for u in (0, 1): F.append((i(s, t, u, 0), i(s, t, u, 1), i(s, t, u, 2)))
        self.ekle(np.asarray(P) @ E + np.asarray(c, float), self._dis(np.asarray(P), F), mat, var)

    @staticmethod
    def _dis(P, F):     # yüzleri dışa baktır (dışbükey, merkezi başlangıçta olan biçimler)
        o = []
        for f in F: a, b, c = P[f[0]], P[f[1]], P[f[2]]; o.append(f if np.dot(np.cross(b - a, c - a), P[list(f)].mean(0)) > 0 else f[::-1])
        return o

    def boru(self, P, r, mat, n=8, kapak=True, var=None):
        """Çoklu çizgi boyunca boru; r tek sayı ya da nokta başına."""
        P = np.asarray(P, float); m = len(P); T = birim(np.gradient(P, axis=0)); a = np.array([1., 0, 0]) if abs(T[0][0]) < .9 else np.array([0, 1., 0]); u = birim(np.cross(T[0], a)); V = []; r = np.broadcast_to(np.asarray(r, float), (m,)); ph = np.arange(n) * 2 * math.pi / n
        for k in range(m): u = birim(u - T[k] * np.dot(u, T[k])); w = np.cross(T[k], u); V.append(P[k] + r[k] * (np.cos(ph)[:, None] * u + np.sin(ph)[:, None] * w))
        F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(m - 1) for i in range(n)]
        if kapak: F += [tuple(range(n))[::-1], tuple((m - 1) * n + i for i in range(n))]
        self.ekle(np.concatenate(V), F, mat, var)

    def donel(self, prof, mat, n=64, o=(0, 0, 0), eksen=(1, 0, 0), var=None, a0=0., a1=2 * math.pi):
        """Profil [(x, r)] eksen çevresinde döndürülür."""
        prof = np.asarray(prof, float); e = birim(eksen); y = birim(np.cross(e, (0, 0, 1.) if abs(e[2]) < .9 else (0, 1., 0))); z = np.cross(e, y); tam = abs(a1 - a0 - 2 * math.pi) < 1e-6; k = n if tam else n + 1; ph = a0 + (a1 - a0) * np.arange(k) / n
        V = np.asarray(o, float) + prof[:, None, :1] * e + prof[:, None, 1:] * (np.cos(ph)[:, None] * y + np.sin(ph)[:, None] * z)
        F = [(i * k + j, (i + 1) * k + j, (i + 1) * k + (j + 1) % k, i * k + (j + 1) % k) for i in range(len(prof) - 1) for j in range(n if tam else k - 1)]
        self.ekle(V.reshape(-1, 3), F, mat, var)

    def kume(self, c, r, mat, nu=11, nv=8, puruz=.32, var=None):
        """Yaprak kümesi: yüzeyi rastgele girintili küre."""
        th = np.linspace(0, math.pi, nv + 1); ph = np.arange(nu) * 2 * math.pi / nu; V = np.stack([np.sin(th)[:, None] * np.cos(ph), np.sin(th)[:, None] * np.sin(ph), np.repeat(np.cos(th)[:, None], nu, 1)], -1); V = V * (r * (1 + puruz * self.r.uniform(-1, 1, (nv + 1, nu, 1))))
        self.ekle(V.reshape(-1, 3) + np.asarray(c, float), [(i * nu + j, (i + 1) * nu + j, (i + 1) * nu + (j + 1) % nu, i * nu + (j + 1) % nu) for i in range(nv) for j in range(nu)], mat, var)

    def kure(self, c, r, mat, nu=32, nv=16, olcek=(1, 1, 1), var=None):
        th = np.linspace(0, math.pi, nv + 1); ph = np.arange(nu) * 2 * math.pi / nu; V = np.stack([np.sin(th)[:, None] * np.cos(ph), np.sin(th)[:, None] * np.sin(ph), np.repeat(np.cos(th)[:, None], nu, 1)], -1) * r * np.asarray(olcek)
        self.ekle(V.reshape(-1, 3) + np.asarray(c, float), [(i * nu + j, (i + 1) * nu + j, (i + 1) * nu + (j + 1) % nu, i * nu + (j + 1) % nu) for i in range(nv) for j in range(nu)], mat, var)

    # ---- yüzey kaplama ----
    def yuzey(self, S, u0, u1, v0, v1, nu, nv, mat, h=0., var=None):
        """S(u, v) -> konum, dış normal. Düz bir örtü."""
        u, v = np.meshgrid(np.linspace(u0, u1, nu + 1), np.linspace(v0, v1, nv + 1), indexing="ij"); p, n = S(u.ravel(), v.ravel()); F = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]; self.ekle(p + n * h, self._yon(p, n, F), mat, var)

    @staticmethod
    def _yon(p, n, F): a, b, c = p[F[0][0]], p[F[0][1]], p[F[0][2]]; return F if np.dot(np.cross(b - a, c - a), n[F[0][0]]) > 0 else [f[::-1] for f in F]

    def levha(self, S, u0, u1, v0, v1, Lu, Lv, h, mat, bos=.035, pah=.03, bol=1, var=None, taban=-.02):
        """Tek panel: aralık bırakır, kenarı pahlı. Lu, Lv: parametre başına metre."""
        gu, gv, pu, pv = bos / Lu / 2, bos / Lv / 2, pah / Lu, pah / Lv; a, b, c, d = u0 + gu, u1 - gu, v0 + gv, v1 - gv
        if b - a < 3 * pu or d - c < 3 * pv: return
        U = np.linspace(a, b, bol + 1); Ui = np.linspace(a + pu, b - pu, bol + 1); m = bol + 1
        kat = [(U, c, taban), (U, d, taban), (U, c, h - pah * .8), (U, d, h - pah * .8), (Ui, c + pv, h), (Ui, d - pv, h)]; P, Nn, Q = [], [], []; La, Lb = abs(Lu), abs(Lv)
        for uu, vv, hh in kat: p, n = S(uu, np.full(m, vv)); P.append(p + n * hh); Nn.append(n); Q.append(np.stack([(uu - a) * La, np.full(m, (vv - c) * Lb)], 1))
        g = lambda k, i: k * m + i; F = []
        for i in range(bol): F += [(g(4, i), g(4, i + 1), g(5, i + 1), g(5, i)), (g(2, i), g(2, i + 1), g(4, i + 1), g(4, i)), (g(5, i), g(5, i + 1), g(3, i + 1), g(3, i)), (g(0, i), g(0, i + 1), g(2, i + 1), g(2, i)), (g(3, i), g(3, i + 1), g(1, i + 1), g(1, i))]
        F += [(g(2, 0), g(4, 0), g(5, 0), g(3, 0)), (g(4, bol), g(2, bol), g(3, bol), g(5, bol)), (g(0, 0), g(2, 0), g(3, 0), g(1, 0)), (g(2, bol), g(0, bol), g(1, bol), g(3, bol))]
        p = np.concatenate(P); self.ekle(p, self._yon(p, np.concatenate(Nn), F[:1]) and (F if np.dot(np.cross(p[F[0][1]] - p[F[0][0]], p[F[0][2]] - p[F[0][0]]), Nn[4][0]) > 0 else [f[::-1] for f in F]), mat, var, np.concatenate(Q), ((b - a) * La, (d - c) * Lb))

    def bolme(self, u0, u1, v0, v1, Lu, Lv, enk, enb, oran=.5):
        """Dikdörtgeni rastgele panellere böler (metre cinsinden en küçük / en büyük kenar)."""
        S, o = [(u0, u1, v0, v1)], []
        while S:
            a, b, c, d = S.pop(); w, h = (b - a) * Lu, (d - c) * Lv; uzun = max(w, h)
            if uzun > enb or (uzun > 2.05 * enk and self.r.random() < oran):
                t = self.r.uniform(.32, .68) if uzun < 3 * enk else self.r.choice([.333, .5, .667])
                if w >= h and w > 2 * enk: m = a + (b - a) * t; S += [(a, m, c, d), (m, b, c, d)]; continue
                if h > 2 * enk: m = c + (d - c) * t; S += [(a, b, c, m), (a, b, m, d)]; continue
                if w > 2 * enk: m = a + (b - a) * t; S += [(a, m, c, d), (m, b, c, d)]; continue
            o.append((a, b, c, d))
        return o

    def kapla(self, S, u0, u1, v0, v1, Lu, Lv, sec, enk=.5, enb=2.2, bos=.035, kalin=(.03, .08), pah=.025, bolum=2.2, oran=.5):
        """Yüzeyi panellerle örter. sec: malzeme adı ya da rng -> (malzeme, var)."""
        for a, b, c, d in self.bolme(u0, u1, v0, v1, Lu, Lv, enk, enb, oran):
            m, k = sec(self.r) if callable(sec) else (sec, None); self.levha(S, a, b, c, d, Lu, Lv, self.r.uniform(*kalin), m, bos, pah, max(1, int(math.ceil((b - a) * Lu / bolum))), k)

    # ---- Blender'a aktarım ----
    def nesne(self, ad, MT, koleksiyon, aci=32.):
        me = bpy.data.meshes.new(ad); me.from_pydata(np.concatenate(self.V).tolist(), [], self.F); me.update()
        for m in self.mats: me.materials.append(MT[m])
        me.polygons.foreach_set("material_index", np.asarray(self.M, np.int32)); a = me.attributes.new("var", "FLOAT", "FACE"); a.data.foreach_set("value", np.asarray(self.K, np.float32))
        pk = np.concatenate(self.PK); a = me.attributes.new("pk", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", np.concatenate([pk, np.zeros((len(pk), 1))], 1).astype(np.float32).ravel()); a = me.attributes.new("wh", "FLOAT_VECTOR", "FACE"); a.data.foreach_set("vector", np.asarray(self.WH, np.float32).ravel())
        me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(aci)); o = bpy.data.objects.new(ad, me); koleksiyon.objects.link(o); return o


def koni(p0, p1, eksen_r=True):
    """Çemberin bir şeridi: (r0, x0) -> (r1, x1), u: açı (rad), v: 0..1. Dış normal, u yönü ile şerit yönünün çarpımıdır."""
    (r0, x0), (r1, x1) = p0, p1; L = math.hypot(r1 - r0, x1 - x0); nr, nx = (x1 - x0) / L, -(r1 - r0) / L
    def S(u, v):
        u, v = np.asarray(u, float), np.asarray(v, float); r = r0 + (r1 - r0) * v; x = x0 + (x1 - x0) * v; c, s = np.cos(u), np.sin(u)
        return np.stack([x, r * c, r * s], -1), np.stack([np.full_like(c, nx), nr * c, nr * s], -1)
    return S, L
