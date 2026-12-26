"""Anatomik insanlar. Gövde ağı, yaş/kilo hedefleri ve iskelet ağırlıkları MakeHuman'ın CC0 verisidir (anny 0.6.2 paketinin içinden okunur);
duruş, giysi, saç ve malzeme burada kurulur. Yerel çerçeve: +X ön, +Y sol, +Z yukarı, metre.

Üretim:  ANNY=anny-0.6.2-py3-none-any.whl python beden.py      -> veri/insanlar.npz
"""
import gzip, json, math, os, sys, zipfile
import numpy as np

KOK = os.path.dirname(os.path.abspath(__file__)); DOSYA = os.path.join(KOK, "veri", "insanlar.npz"); YOL = "anny/data/mpfb2/"
birim = lambda v: np.asarray(v, float) / np.linalg.norm(v)


def dondur(a, b):
    """a yönünü b yönüne götüren en kısa dönüş."""
    a, b = birim(a), birim(b); v = np.cross(a, b); c = float(a @ b)
    if c < -.99999: e = birim(np.cross(a, (1, 0, 0) if abs(a[0]) < .9 else (0, 1, 0))); return 2 * np.outer(e, e) - np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)


def eks(e, a): e = birim(e); K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


# ---------------------------------------------------------------- veri
class Veri:
    def __init__(self, yol):
        self.z = zipfile.ZipFile(yol); self.ad = set(self.z.namelist()); V, F, G, g = [], [], [], ""
        for l in self.z.read(YOL + "3dobjs/base.obj").decode().split("\n"):
            if l.startswith("v "): V.append([float(x) for x in l.split()[1:4]])
            elif l.startswith("g "): g = l[2:].strip()
            elif l.startswith("f "): F.append([int(x.split("/")[0]) - 1 for x in l.split()[1:]]); G.append(g)
        self.V = np.array(V); self.F = [tuple(dict.fromkeys(f)) for f in F]; self.G = np.array(G); self.H = {}; n = len(V)
        d = json.loads(self.z.read(YOL + "rigs/standard/rig.mixamo.json"))["bones"]; w = json.loads(self.z.read(YOL + "rigs/standard/weights.mixamo.json"))["weights"]; vg = json.loads(self.z.read(YOL + "mesh_metadata/basemesh_vertex_groups.json")); k = lambda s: s.split(":")[-1]
        def uc(q): return np.array(q["vertex_indices"]) if q["strategy"] == "MEAN" else np.concatenate([np.arange(a, b + 1) for a, b in vg[q["cube_name"]]])
        self.kemik = [k(b) for b in d]; self.ata = {k(b): k(v["parent"]) for b, v in d.items()}; self.bas = {k(b): uc(v["head"]) for b, v in d.items()}; self.son = {k(b): uc(v["tail"]) for b, v in d.items()}; self.W = np.zeros((len(d), n))
        for i, b in enumerate(d):
            q = w.get(b, [])
            if len(q): q = np.array(q); self.W[i, q[:, 0].astype(int)] = q[:, 1]
        self.W /= np.maximum(self.W.sum(0), 1e-9)

    def hedef(self, ad):
        if ad not in self.H:
            p = [q for q in (YOL + "targets/" + ad + ".target.gz", YOL + "targets/" + ad + ".target", "anny/data/faceunits01/targets/" + ad + ".target", "anny/data/faceunits01/targets/" + ad + ".target.gz") if q in self.ad]; assert p, ad; b = self.z.read(p[0]); b = gzip.decompress(b) if p[0].endswith("gz") else b; q = np.array([[float(x) for x in l.split()] for l in b.decode().split("\n") if l.strip() and l[0] not in "#\""]).reshape(-1, 4); self.H[ad] = q[:, 0].astype(int), q[:, 1:]
        return self.H[ad]


def bicim(D, erkek, yas, kas=.5, kilo=.5, boy=1.7, irk=(.78, .22), ek={}):
    """Yaş, cinsiyet, kas ve kiloya göre gövde (metre, yerel çerçeve)."""
    a = (yas - 1) / 48 if yas < 25 else .5 + (yas - 25) / 130; genc = max(0, (a - .1875) * 3.2) if a < .5 else 1 - max(0, a * 2 - 1); Y = dict(baby=max(0, 1 - a * 5.3333), old=max(0, a * 2 - 1), young=genc); Y["child"] = max(0, min(1, 5.3333 * a) - genc) if a < .5 else 0; C = dict(male=erkek, female=1 - erkek)
    uc = lambda x, ad: {"max" + ad: max(0, 2 * x - 1), "min" + ad: max(0, 1 - 2 * x), "average" + ad: 1 - abs(2 * x - 1)}; V = D.V.copy(); T = {}
    for c, wc in C.items():
        for y, wy in Y.items():
            for r, wr in zip(("caucasian", "asian"), irk): T[f"macrodetails/{r}-{c}-{y}"] = wc * wy * wr
            for m, wm in uc(kas, "muscle").items():
                for k, wk in uc(kilo, "weight").items(): T[f"macrodetails/universal-{c}-{y}-{m}-{k}"] = wc * wy * wm * wk
    T.update(ek)
    for ad, w in T.items():
        if w > 1e-4: i, d = D.hedef(ad); V[i] += w * d
    V = np.stack([V[:, 2], V[:, 0], V[:, 1]], 1) * .1; g = V[:13380]; V[:, 2] -= g[:, 2].min(); return V * (boy / np.ptp(g[:, 2]))


def durus(D, V, P, kok=np.eye(3), kay=np.zeros(3)):
    """P: kemik -> (yön, burulma) ya da 3x3 ek dönüş (üst kemiğin çerçevesine göre). Köşeleri ve kemik dönüşümlerini döndürür."""
    G, B = {}, {}; bas = {k: V[i].mean(0) for k, i in D.bas.items()}; son = {k: V[i].mean(0) for k, i in D.son.items()}; sira = []
    while len(sira) < len(D.kemik): sira += [k for k in D.kemik if k not in sira and (not D.ata[k] or D.ata[k] in sira)]
    for k in sira:
        u = D.ata[k]; g = G[u] if u else kok; b = B[u] + g @ (bas[k] - bas[u]) if u else bas[k] + kay; q = P.get(k)
        if q is not None:
            if isinstance(q, np.ndarray): g = q @ g
            else: y = birim(q[0]); g = eks(y, q[1] if len(q) > 1 else 0) @ dondur(g @ (son[k] - bas[k]), y) @ g
        G[k], B[k] = g, b
    Y = np.zeros_like(V)
    for i, k in enumerate(D.kemik):
        j = np.flatnonzero(D.W[i]); Y[j] += D.W[i, j, None] * ((V[j] - bas[k]) @ G[k].T + B[k])
    return Y, G, B


# ---------------------------------------------------------------- kişiler
def el(D, P, yan, kivrim, bas=.35):
    """Parmak kıvrımı (radyan): avuca doğru; yan 'Left' / 'Right'."""
    s = 1 if yan == "Left" else -1
    for p, w in (("Index", .85), ("Middle", 1.), ("Ring", 1.05), ("Pinky", 1.1)):
        for j, q in ((1, .8), (2, 1.), (3, .7)): P[f"{yan}Hand{p}{j}"] = ("k", s, kivrim * w * q)
    for j in (1, 2, 3): P[f"{yan}HandThumb{j}"] = ("b", s, bas * (.5 if j == 1 else .8))
    return P


def parmakli(D, V, P, kok=np.eye(3), kay=np.zeros(3)):
    """Parmak kıvrımları el çerçevesinde verildiği için duruş iki adımda çözülür."""
    Q = {k: v for k, v in P.items() if not (isinstance(v, tuple) and isinstance(v[0], str)) and k[:5] != "avuc_"}; Y, G, B = durus(D, V, Q, kok, kay); bas = {k: V[i].mean(0) for k, i in D.bas.items()}
    for yan in ("Left", "Right"):                                          # avucun bakacağı yön: ön kol ve bilek birlikte burulur
        if "avuc_" + yan in P:
            g = G[yan + "Hand"]; u = birim(bas[yan + "HandMiddle1"] - bas[yan + "Hand"]); y = birim(bas[yan + "HandIndex1"] - bas[yan + "HandPinky1"]); y = birim(y - u * (u @ y)); av = np.cross(u, y); av = av if av[2] < 0 else -av; e = birim(g @ u); n = g @ av; h = np.asarray(P["avuc_" + yan], float); h = birim(h - e * (e @ h)); a = math.atan2(float(e @ np.cross(n, h)), float(n @ h)); Q[yan + "ForeArm"] = (Q[yan + "ForeArm"][0], a * .62); Q[yan + "Hand"] = (Q[yan + "Hand"][0], a * .38)
    Y, G, B = durus(D, V, Q, kok, kay)
    for k, v in P.items():
        if isinstance(v, tuple) and isinstance(v[0], str):
            yan = "Left" if k.startswith("Left") else "Right"; g = G[yan + "Hand"]; u = birim(bas[yan + "HandMiddle1"] - bas[yan + "Hand"]); y = birim(bas[yan + "HandIndex1"] - bas[yan + "HandPinky1"]); y = birim(y - u * (u @ y)); av = np.cross(u, y) * (-1 if yan == "Left" else 1)            # avuç yönü (dinlenmede aşağı bakar)
            if av[2] > 0: av = -av
            e = np.cross(u, av) if v[0] == "k" else np.cross(u, -y) * .55 + np.cross(u, av) * .45; Q[k] = eks(g @ e, v[2])
    return durus(D, V, Q, kok, kay)


def yumusat(V, F, n, sabit=None):
    m = len(V); a = np.concatenate([[(f[i], f[(i + 1) % len(f)]) for i in range(len(f))] for f in F]); a = np.concatenate([a, a[:, ::-1]]); c = np.bincount(a[:, 0], minlength=m); V = V.copy()
    for _ in range(n):
        o = np.stack([np.bincount(a[:, 0], V[a[:, 1], k], m) for k in range(3)], 1) / np.maximum(c, 1)[:, None]; y = V + .6 * (o - V)
        if sabit is not None: y[sabit] = V[sabit]
        V = np.where(c[:, None] > 0, y, V)
    return V


def normal(V, F):
    N = np.zeros_like(V)
    for m in (3, 4):
        q = np.array([f for f in F if len(f) == m])
        if len(q): n = np.cross(V[q[:, 2]] - V[q[:, 0]], V[q[:, -1]] - V[q[:, 1]]); [np.add.at(N, q[:, k], n) for k in range(m)]
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]


def sikistir(V, F):
    i = np.unique(np.concatenate([np.array(f) for f in F])); y = np.full(len(V), -1); y[i] = np.arange(len(i)); return V[i], [tuple(int(y[k]) for k in f) for f in F], i


def ac_kenar(F):
    """Açık kenarların köşeleri (kıvrım payı için)."""
    from collections import Counter
    c = Counter(tuple(sorted((f[i], f[(i + 1) % len(f)]))) for f in F for i in range(len(f))); return np.unique([k for e, n in c.items() if n == 1 for k in e]).astype(int)


def kisi(D, ad, erkek, yas, boy, P, kas=.5, kilo=.5, ek={}, kok=np.eye(3), ust=None, alt=None, sac=None, tohum=0, kol=1., ayir=(), kay=np.zeros(3)):
    """Bir insanın bütün yüzeyleri: {ad: dict(V, F, renk)}; ayrıca eller, baş ve kemik dönüşümleri."""
    r = np.random.default_rng(tohum); V0 = bicim(D, erkek, yas, kas, kilo, boy, ek=ek); V, G, B = parmakli(D, V0, P, kok, kay); T = lambda k: D.G == k; F = np.empty(len(D.F), object); F[:] = D.F; O = {}; W = {k: D.W[i] for i, k in enumerate(D.kemik)}; bas = lambda k: V0[D.bas[k]].mean(0); olc = boy / 1.7; hs = bas_olcusu(D, V0)
    # ten: giysinin altında kalan yüzler atılır
    f = list(F[T("body")]); N0 = normal(V0, D.F); O["ten"] = dict(V=V[:13380], F=f); dud = np.zeros(13380)
    for h in ("mouth/mouth-lowerlip-volume-incr", "mouth/mouth-upperlip-volume-incr"): i, d = D.hedef(h); q = np.linalg.norm(d, axis=1); i, q = i[i < 13380], q[i < 13380]; dud[i] = np.maximum(dud[i], np.clip(q / q.max() * 1.6 - .25, 0, 1))
    kas_ = np.zeros(13380)
    for s in ("left", "right"): i, d = D.hedef(f"expression/units/caucasian/eyebrows-{s}-up"); q = np.linalg.norm(d, axis=1); kas_[i[i < 13380]] = np.maximum(kas_[i[i < 13380]], (q / q.max())[i < 13380])
    O["ten"].update(dudak=dud, kas=kas_ * 0)
    for s in "lr": i = np.unique(np.concatenate(list(F[T(f"helper-{s}-eye")]))); c = V[i].mean(0); O["goz_" + s] = dict(c=c, r=float(np.linalg.norm(V[i] - c, axis=1).mean()), yon=G["Head"] @ np.array([1., 0, 0]))
    O["dis"] = dict(V=V, F=list(F[T("helper-upper-teeth")]))
    # giysi: 'helper-tights' yüzeyi, bölgelere kesilip dışarı itilir
    t = list(F[T("helper-tights")]); m = np.array([V0[list(q)].mean(0) for q in t]); wk = lambda ks, q: np.mean([W[k][list(q)].sum() / len(q) for k in ks]) * len(ks); omz, dir_, bil = (abs(bas(k)[1]) for k in ("LeftArm", "LeftForeArm", "LeftHand")); bel = bas("Spine")[2]; boyun = bas("Neck")[2]
    if ust: O["ust"] = giysi(V0, V, D, G, B, [q for q, c in zip(t, m) if c[2] > bel - ust.get("boyu", .13) * olc and c[2] < boyun - ust.get("yaka", .0) * olc and abs(c[1]) < omz + (bil - omz) * ust.get("kol", .98)], (lambda X: ust.get("bol", .012) * olc * (1 - ust["dar"] * np.clip((X[:, 2] - boyun + .055 * olc) / (.05 * olc), 0, 1) * np.clip((.13 * olc - np.abs(X[:, 1])) / (.05 * olc), 0, 1))) if ust.get("dar") else ust.get("bol", .012) * olc, r, ust.get("kivrim", .006) * olc, ust.get("yum", 3), [("z", bel - ust.get("boyu", .13) * olc, .05 * olc), ("y", omz + (bil - omz) * ust.get("kol", .98), .05 * olc), ("z", boyun - ust.get("yaka", .0) * olc, .035 * olc)])
    if alt and alt.get("etek"): O["alt"] = giysi(V0, V, D, G, B, [q for q in F[T("helper-skirt")] if V0[list(q)][:, 2].mean() < bel - ((ust or {}).get("boyu", .13) - .045) * olc], alt.get("bol", .01) * olc, r, .010 * olc, 2)
    elif alt: O["alt"] = giysi(V0, V, D, G, B, [q for q, c in zip(t, m) if c[2] < bel - ((ust or {}).get("boyu", .13) - alt.get("pay", .05)) * olc and c[2] > .055 * olc and (abs(c[1]) < omz * 1.35 or c[2] < bel - .25 * olc)], alt.get("bol", .010) * olc, r, .008 * olc, 3)
    ka = np.zeros(13380, bool)                                             # giysinin iyice altında kalan ten yüzleri
    if ust: q = V0[:13380]; ka |= (q[:, 2] > bel - (ust.get("boyu", .13) - .03) * olc) & (q[:, 2] < boyun - (ust.get("yaka", .0) + .028) * olc) & (np.abs(q[:, 1]) < omz + (bil - omz) * (ust.get("kol", .98) - .06))
    if alt and not alt.get("etek"): q = V0[:13380]; ka |= (q[:, 2] < bel - .05 * olc) & (q[:, 2] > .10 * olc) & ((np.abs(q[:, 1]) < omz * 1.35) | (q[:, 2] < bel - .25 * olc))
    O["ten"]["F"] = [q for q in f if not ka[list(q)].all()]
    # baş çerçevesi ve saç
    g = G["Head"]; hb = B["Head"]; bsk = V0[:13380]; wh = W["Head"][:13380] > .6; k = bsk[wh]; mer = np.array([(k[:, 0].min() + k[:, 0].max()) / 2 - .008 * hs, 0, k[:, 2].max() - .098 * hs]); O["bas"] = dict(g=g, b=hb, m=(mer - bas("Head")) @ g.T + hb, boy=hs); O["kas"] = kaslar(D, V0, N0, G, B, bas, r, hs)
    if sac: O["sac"] = saclar(V0, V, f, N0, W, bas, mer, G, B, sac, r, hs)
    for h in ("Left", "Right"): g = G[h + "Hand"]; b0 = bas(h + "Hand"); u = birim(bas(h + "HandMiddle1") - b0); y = birim(bas(h + "HandIndex1") - bas(h + "HandPinky1")); y = birim(y - u * (u @ y)); O["el_" + h] = dict(p=(bas(h + "HandMiddle1") * .8 + b0 * .2 - b0) @ g.T + B[h + "Hand"], u=g @ u, y=g @ y, g=g)
    O["ayir"] = {k: (B[k], G[k]) for k in ayir}; O["W_on"] = W["RightForeArm"] + sum(W[k] for k in D.kemik if k.startswith("RightHand")); return O


def duzle(X, f, kes):
    """Açık kenarı düz kesim çizgilerine oturtur: kes = [(eksen, değer, yarım bant)]; eksen 'y' iki yanlı."""
    k = ac_kenar(f)
    for e, v, b in kes:
        if e == "yaka":                                                    # önü açık giysinin ön kenarı
            by, o = v; i = k[(X[k, 0] > 0) & (np.abs(X[k, 1]) < .11 * o) & (X[k, 2] < by - .03 * o)]; X[i, 1] = np.where(X[i, 1] >= 0, 1, -1) * (.075 - .045 * np.clip((by - X[i, 2]) / (.26 * o), 0, 1)) * o; continue
        q = np.abs(X[k, 1]) if e == "y" else X[k, 2]; i = k[np.abs(q - v) < b]
        if e == "y": X[i, 1] = np.sign(X[i, 1]) * v
        else: X[i, 2] = v
    return X


def giysi(V0, V, D, G, B, F, bol, r, kiv, yum, kes=(), kay=None):
    """Yüzleri dinlenme duruşunda dışarı iter, düzleştirir, iskeletle taşır, sonra kıvrımlandırır."""
    X, f, i = sikistir(V0, F); X = duzle(X, f, kes); X = yumusat(X, f, yum, ac_kenar(f)); X = X + normal(X, f) * (bol(X)[:, None] if callable(bol) else bol); duz = X.copy(); bas = {k: V0[q].mean(0) for k, q in D.bas.items()}; Y = np.zeros_like(X)
    for a, k in enumerate(D.kemik): w = D.W[a, i]; j = np.flatnonzero(w); Y[j] += w[j, None] * ((X[j] - bas[k]) @ G[k].T + B[k])
    Y = yumusat(Y, f, 2, ac_kenar(f)); N = normal(Y, f); fz = r.uniform(0, 6, (6, 3)); q = np.zeros(len(Y))
    for a in range(6): d = birim(r.normal(0, 1, 3)); q += np.sin(Y @ d * r.uniform(30, 75) + fz[a, 0] + 1.6 * np.sin(Y @ birim(r.normal(0, 1, 3)) * 24 + fz[a, 1])) / 6
    return dict(V=Y + N * (q * kiv)[:, None], F=f, i=i, D=duz)                  # D: dinlenme duruşu; doku ona yapışır, yürürken kumaşın üstünde kaymaz


def bas_olcusu(D, V0): w = D.W[D.kemik.index("Head")][:13380] > .6; return float(np.ptp(V0[:13380][w][:, 1]) / .168)


def kaslar(D, V0, N0, G, B, bas, r, hs):
    """Kaş telleri: gözün üstündeki yay, yüzeye oturtulmuş."""
    from scipy.spatial import cKDTree
    q = V0[:13380]; on = np.flatnonzero((D.W[D.kemik.index("Head")][:13380] > .6) & (N0[:13380, 0] > .15)); A = cKDTree(q[on][:, 1:]); S = []
    for s in "lr":
        c = V0[np.unique(np.concatenate([np.array(f) for f, g in zip(D.F, D.G) if g == f"helper-{s}-eye"]))].mean(0); y = np.sign(c[1]); n = 260; t = r.random(n); h = r.normal(0, .0016, n) * (1.15 - .7 * t); Y = c[1] + y * (-.0185 + .043 * t) * hs; Z = c[2] + (.0185 + .0085 * np.sin(math.pi * (.08 + .74 * t)) + h) * hs; ds, i = A.query(np.stack([Y, Z], 1), 5); w = 1 / (ds + 1e-4); w /= w.sum(1, keepdims=True); X = (q[on][i, 0] * w).sum(1); N = birim_((N0[on][i] * w[..., None]).sum(1)); P = np.stack([X, Y, Z], 1) + N * .0004; d = birim_(np.stack([0 * t, y * (.55 + .5 * t), .75 - 1.15 * t], 1) + r.normal(0, .16, (n, 3)) + N * .30); S.append(np.stack([P + d * (.0072 * hs * j) + N * (.0012 * math.sin(math.pi * j) * hs) for j in (0, .35, .7, 1.)], 1))
    return dict(S=(np.concatenate(S) - bas("Head")) @ G["Head"].T + B["Head"], renk="")


def saclar(V0, V, F, N0, W, bas, mer, G, B, sac, r, olc):
    """Saç telleri: kafa derisinden çıkar, taranma yönüne ve aşağıya döner, başın içine girmez."""
    tur, n, uz = sac["tur"], sac.get("n", 9000), sac.get("uz", .03) * olc; q = V0[:13380]; g, hb = G["Head"], B["Head"]; k = (q - mer) / olc; yuz = k[:, 0] > .02; alin = .052 + sac.get("alin", 0.); ust = np.where(k[:, 0] > .03, k[:, 2] > alin - np.clip(np.abs(k[:, 1]) - .035, 0, .1) * 1.9, np.where(k[:, 0] > -.035, k[:, 2] > -.012 - .35 * np.clip(k[:, 0] + .035, -.1, .03) + .0, k[:, 2] > -.075 + sac.get("ense", 0.))) & (W["Head"][:13380] > .5) & (np.linalg.norm(k * (1, 1.12, .92), axis=1) > .072)
    kul = (np.abs(k[:, 1]) > .060) & (np.abs(k[:, 0] + .012) < .034) & (k[:, 2] < .012); ust &= ~kul; f = np.array([t for t in F if len(t) == 4 and ust[list(t)].all()])
    if tur == "sakal": s = (k[:, 2] < -.052 - .0 * k[:, 0]) & (k[:, 2] > -.150) & (k[:, 0] > -.02) & (W["Head"][:13380] > .5); by = (k[:, 2] > -.068) & (k[:, 2] < -.046) & (np.abs(k[:, 1]) < .034) & (k[:, 0] > .05); s |= by; f = np.array([t for t in F if len(t) == 4 and s[list(t)].all()])
    al = .5 * np.linalg.norm(np.cross(q[f[:, 2]] - q[f[:, 0]], q[f[:, 3]] - q[f[:, 1]]), axis=1); i = r.choice(len(f), n, p=al / al.sum()); a, b = r.random((2, n, 1)); P = (q[f[i, 0]] * (1 - a) + q[f[i, 1]] * a) * (1 - b) + (q[f[i, 3]] * (1 - a) + q[f[i, 2]] * a) * b; N = birim_(N0[f[i]].mean(1)); u = (P - mer) / olc
    if tur in ("kisa", "yasli", "sakal"):
        tep = np.array([-.045, .02, .10]); d = birim_(np.stack([u[:, 0] - tep[0], u[:, 1] - tep[1], (u[:, 2] - tep[2]) * .9], 1)); d = birim_(d - N * (d * N).sum(1, keepdims=True)) + N * sac.get("kabar", .55) + r.normal(0, sac.get("dagin", .30), (n, 3)); d = birim_(d if tur != "sakal" else N * .5 + (0, 0, -.9) + r.normal(0, .25, (n, 3))); L = uz * r.uniform(.6, 1.15, (n, 1)) * (1. if tur == "sakal" else .55 + .45 * np.clip(u[:, 2:3] / .10 + .5, 0, 1)); S = [P]
        if tur == "yasli": tut = r.random(n) < np.clip(1.25 - np.clip((u[:, 2] - .03) / .05, 0, 1) * np.clip((u[:, 0] + .07) / .06, 0, 1) * 1.2, .06, 1); P, N, d, L, u = P[tut], N[tut], d[tut], L[tut], u[tut]; S = [P]
        for j in range(1, 6): d = birim_(d + (0, 0, -.13) + N * -.05); S.append(S[-1] + d * L / 5)
        S = np.stack(S, 1)
    elif tur == "kuyruk":                                                  # at kuyruğu: başın arkasında bağlı, dalgalı tutamlar sırta iner. sal: yürürken sallanma (m)
        from scipy.spatial import cKDTree                                    # teller gerçek kafa derisinin üstünden, kat kat (her telin kendi yüksekliği) bağa toplanır
        cz = -.004 - .071 * np.clip((-.030 - u[:, 0]) / .048, 0, 1); tut = (u[:, 0] > .0) | (u[:, 2] - cz > .020 * r.random(n) ** 1.5); P, N, u = P[tut], N[tut], u[tut]; n = len(P)       # saç çizgisi: kulağın arkasından enseye eğik iner, kenarda seyrelir
        bg = np.array([-.121, 0, .034]) * olc + mer; m = 14; bs = np.flatnonzero((W["Head"][:13380] > .30) & ~((np.abs(k[:, 1]) > .060) & (np.abs(k[:, 0] + .012) < .040) & (k[:, 2] < .016))); A = cKDTree(q[bs]); kt = np.arange(n) % 90; a_ = r.uniform(0, TAU_, 90); m_ = np.sqrt(r.random(90)) * .85; ku = np.stack([np.cos(a_) * m_, np.sin(a_) * m_], 1)[kt] + r.normal(0, .16, (n, 2)); yb = r.random(n) < .035; kat = r.random(n) ** 1.2; S = [P]; dal = r.uniform(0, TAU_, n); da = birim_(np.cross(N, bg - P))

        def ust_ten(y, h):                                                 # noktayı deriden en az h kadar dışarı taşır
            ds, i = A.query(y, 6); w = 1 / (ds + 2e-3) ** 2; w /= w.sum(1, keepdims=True); Y = (q[bs[i]] * w[..., None]).sum(1); M = birim_((N0[bs[i]] * w[..., None]).sum(1)); return y + M * np.maximum(h - ((y - Y) * M).sum(1), 0)[:, None]
        for j in range(1, m): t = j / (m - 1); p = S[-1]; he = bg + np.stack([.004 * ku[:, 1], ku[:, 0] * .0095, ku[:, 1] * .0095], 1) * olc; y = p + (he - p) * (1 / (m - j)) ** .92; h = (.0012 + (.0052 + .0060 * yb) * kat) * olc * min(1., 3.2 * t) + .0016 * olc * np.sin(3 * math.pi * t + dal) * math.sin(math.pi * t); S.append(ust_ten(y + da * (.0011 * olc * np.sin(5 * t + dal) * math.sin(math.pi * t))[:, None], h) if j < m - 1 else y)
        on = (np.abs(V0[:13380, 1] - mer[1]) < .035) & (V0[:13380, 0] < mer[0]); zz = np.linspace(mer[2] - .60, mer[2] + .1, 36); sirt = np.array([V0[:13380][on & (np.abs(V0[:13380, 2] - z) < .03), 0].min(initial=mer[0] - .02) for z in zz]) - .026; Li = uz * (1.14 - .52 * r.beta(2.1, 2.4, n)); w1, f1, f2 = r.uniform(.004, .010, 90)[kt], r.uniform(0, TAU_, 90)[kt], r.uniform(1.5, 2.4, 90)[kt]
        for t in np.linspace(0, 1, 19)[1:]:                                 # bağdan sonra önce geriye kabarır, sonra düşer
            ra = np.interp(t, (0, .05, .14, .40, .78, 1.), (.0095, .013, .020, .027, .019, .004)) * olc; z = bg[2] + .016 * math.sin(math.pi * min(1., 3.4 * t)) - Li * t ** 1.2; x = np.minimum(bg[0] - .040 * (1 - math.exp(-9 * t)) + .022 * t, np.interp(z, zz, sirt) - ra); wv = w1 * t ** .6 * (1 - .75 * t ** 4); S.append(np.stack([x + ku[:, 1] * ra * .8 + wv * np.sin(f1 + f2 * TAU_ * t) + .3 * r.normal(0, .004, n) * yb, mer[1] + ku[:, 0] * ra + wv * np.cos(1.3 * f1 + f2 * TAU_ * t) + .006 * math.sin(5.2 * t) + sac.get("sal", 0.) * t ** 1.5 + r.normal(0, .005, n) * yb * t, z], 1))
        S = np.stack(S, 1)
    else:                                                                  # uzun / örgülü: arkaya ve aşağı
        orta = np.sign(u[:, 1] + 1e-6) if tur == "orgu" else np.sign(u[:, 1] - .012); d = birim_(N * .55 + np.stack([-.55 + 0 * u[:, 0], orta * .45, .10 + 0 * u[:, 0]], 1) + r.normal(0, .10, (n, 3))); S = [P]; m = 16; R0 = .094 * olc
        hed = np.stack([np.full(n, -.055), orta * .070, np.full(n, -.055)], 1) * olc + mer
        L = uz * r.uniform(.82, 1.05, (n, 1)) if tur == "uzun" else None
        for j in range(1, m):
            p = S[-1]
            if tur == "uzun": d = birim_(d * .62 + (0, 0, -.44) + r.normal(0, .035, (n, 3))); y = p + d * L / (m - 1)
            else: y = p + (hed - p) * (1 / (m - j)) ** .8 + N * .010 * olc * math.sin(math.pi * j / (m - 1)) * (j < m - 1)
            c = (y - mer) * (1.03, 1.16, .90); l = np.linalg.norm(c, axis=1, keepdims=True); ic = l < R0 * 1.06; y = np.where(ic & (y[:, 2:3] > mer[2] - .10 * olc), mer + (y - mer) * R0 * 1.06 / np.maximum(l, 1e-6), y)
            if tur == "uzun": bo = y - (np.array([-.012, 0, 0]) * olc + mer); rr = np.linalg.norm(bo[:, :2], axis=1, keepdims=True); sin = np.where(y[:, 2:3] < mer[2] - .08 * olc, .066 * olc + np.clip(mer[2] - .20 * olc - y[:, 2:3], 0, .5) * .50, 0); y[:, :2] = np.where(rr < sin, y[:, :2] + bo[:, :2] * (sin / np.maximum(rr, 1e-6) - 1), y[:, :2])
            S.append(y)
        S = np.stack(S, 1)
    b0 = bas("Head"); o = dict(S=(S - b0) @ g.T + hb, renk=sac["renk"], kalin=sac.get("kalin", .00055))
    if tur == "orgu": o["bag"] = np.stack([(np.array([-.055, s * .070, -.055]) * olc + mer - b0) @ g.T + hb for s in (-1, 1)])
    return o


def birim_(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def yazma(D, V0, V, G, B, mer, olc, r):
    """Başörtüsü: yüz oyuğu dışında başı ve boynu saran, düzleştirilmiş kumaş; çene altında bağlanıp göğse iner."""
    k = (V0[:13380] - mer) / olc; w = D.W[D.kemik.index("Head")] + D.W[D.kemik.index("Neck")]; ov = (k[:, 1] / .064) ** 2 + ((k[:, 2] + .020) / .083) ** 2; ic = (w[:13380] > .45) & ~((ov < 1) & (k[:, 0] > -.02)) & (k[:, 2] > -.235); F = [f for f, g in zip(D.F, D.G) if g == "body" and ic[list(f)].all()]
    X, f, i = sikistir(V0, F); X = yumusat(X, f, 2); X0 = X.copy(); X = yumusat(X, f, 26, ac_kenar(f)); X = yumusat(X, f, 3); kf = lambda a: (a - mer) / olc; q0 = kf(X0); ub = np.linalg.norm(q0, axis=1); q = kf(X); q = np.where((q[:, 2:3] > -.045), q * np.maximum(1, (ub + .004) / np.linalg.norm(q, axis=1))[:, None], q); X = yumusat(q * olc + mer, f, 3); q = kf(X); q = np.where((q[:, 2:3] > -.045), q * np.maximum(1, (ub - .002) / np.linalg.norm(q, axis=1))[:, None], q); X = q * olc + mer; X = X + normal(X, f) * (.013 + .010 * np.clip((-.03 - q[:, 2:3]) / .08, 0, 1)) * olc; bas = {a: V0[j].mean(0) for a, j in D.bas.items()}; Y = np.zeros_like(X)
    for a, b in enumerate(D.kemik): j = np.flatnonzero(D.W[a, i]); Y[j] += D.W[a, i][j, None] * ((X[j] - bas[b]) @ G[b].T + B[b])
    N = normal(Y, f); s = np.arctan2(q[:, 1], q[:, 0]); Y = Y + N * (np.sin(s * 17 + q[:, 2] * 60) * .0022 * np.clip((-.02 - q[:, 2]) / .08, 0, 1) * olc)[:, None]; g, h = G["Head"], B["Head"]; dun = lambda p: (np.asarray(p) * olc + mer - bas["Head"]) @ g.T + h; P, Q = [Y], list(f); n = len(Y)
    for s in (-1, 1):                                                      # bağın iki ucu
        a = np.linspace(0, 1, 9); b = np.linspace(-1, 1, 7); A, Bb = np.meshgrid(a, b, indexing="ij"); ge = .010 + .040 * A ** .8; X = np.stack([.062 - .012 * A + .012 * np.sin(Bb * 5 + A * 2) * A + .025 * np.sin(math.pi * A * .5), s * (.006 + .034 * A) + Bb * ge, -.132 - .125 * A - .030 * A * np.abs(Bb)], -1).reshape(-1, 3); P.append(dun(X)); Q += [(n + 7 * i + j, n + 7 * i + j + 1, n + 7 * i + j + 8, n + 7 * i + j + 7) for i in range(8) for j in range(6)]; n += 63
    t = np.linspace(0, TAU_, 9)[:-1]; X = np.stack([.064 + .013 * np.cos(t)[None] * np.array([.3, 1, 1, .3])[:, None], .015 * np.sin(t)[None] * np.array([.3, 1, 1, .3])[:, None], np.repeat(-.128 + np.array([.012, .006, -.006, -.012])[:, None], 8, 1)], -1).reshape(-1, 3); P.append(dun(X)); Q += [(n + 8 * i + j, n + 8 * i + (j + 1) % 8, n + 8 * i + 8 + (j + 1) % 8, n + 8 * i + 8 + j) for i in range(3) for j in range(8)]; return dict(V=np.concatenate(P), F=Q)


TAU_ = 2 * math.pi
_g = lambda s, *u: {f"{y}{k}": v for y in ("Left", "Right") for k, v in s.items()}


def KISILER():
    """Kişiler: (cinsiyet 0 kadın 1 erkek, yaş, boy, duruş, ...)."""
    gul = lambda q: {"faceunits/mouthSmileLeft": q, "faceunits/mouthSmileRight": q, "faceunits/cheekSquintLeft": q * .7, "faceunits/cheekSquintRight": q * .7}
    def kol(ls, us, el_, bur, eb=None): return {ls + "Arm": (us,), ls + "ForeArm": (el_, 0.), ls + "Hand": (eb or el_, 0.), "avuc_" + ls: bur}
    bas = lambda e, a: eks(e, a); K = {}
    K["nine"] = dict(erkek=0, yas=76, boy=1.56, kas=.35, kilo=.74, ek={**gul(.75), "head/head-round": .5}, ust=dict(bol=.016, boyu=.20, kivrim=.008), hirka=dict(bol=.030, boyu=.22, kol=.90, kivrim=.009), alt=dict(etek=True), yazma=True, P={**kol("Right", (.42, -.30, -.86), (.84, .22, .30), (0, 1, .1)), **kol("Left", (.34, .30, -.89), (.80, -.42, .16), (.2, -.8, .6)), "Spine1": eks((0, 1, 0), .10), "Neck": eks((0, 1, 0), .16), "Head": eks((0, 1, 0), .16) @ eks((0, 0, 1), .10)}, eller=(1.05, .95))
    K["dede"] = dict(erkek=1, yas=80, boy=1.71, kas=.42, kilo=.60, ek={**gul(.55), "nose/nose-hump-incr": .6, "head/head-rectangular": .4}, ust=dict(bol=.013, boyu=.16), hirka=dict(bol=.024, boyu=.17, kol=.02, kivrim=.005), alt=dict(bol=.014), sac=dict(tur="yasli", n=9000, uz=.026, renk="ak", kabar=.35, dagin=.2), biyik=dict(tur="sakal", n=2600, uz=.017, renk="ak"), P={**kol("Right", (.22, -.34, -.91), (.66, .34, .66), (-.3, 1, 0)), **kol("Left", (.20, .30, -.93), (.86, -.40, .28), (0, -.2, 1)), "Spine1": eks((0, 1, 0), .07), "Neck": eks((0, 1, 0), .05), "Head": eks((0, 0, 1), .30) @ eks((0, 1, 0), .06)}, eller=(1.0, .7))
    K["cocuk"] = dict(erkek=1, yas=8, boy=1.25, kas=.5, kilo=.48, ek=gul(1.), ust=dict(bol=.013, boyu=.16, kivrim=.006), alt=dict(bol=.012), sac=dict(tur="kisa", n=13000, uz=.045, renk="koyu", kabar=.42, dagin=.30), P={**kol("Right", (.30, -.80, .34), (.10, -.10, .99), (1, 0, 0)), **kol("Left", (.60, .30, -.74), (.84, .05, .55), (1, 0, 0), (.30, .05, 1.)), "Neck": eks((1, 0, 0), .06), "Head": eks((1, 0, 0), .10) @ eks((0, 0, 1), -.10)}, eller=(.10, .12), ayir=("RightForeArm",))
    K["kiz"] = dict(erkek=0, yas=5.5, boy=1.08, kas=.5, kilo=.55, ek=gul(.9), ust=dict(bol=.013, boyu=.20, kivrim=.006), alt=dict(etek=True), sac=dict(tur="orgu", n=12000, renk="kestane"), P={**kol("Right", (.62, -.28, -.72), (.80, -.02, .60), (1, 0, 0), (.25, -.05, 1.)), **kol("Left", (.42, .34, -.84), (.80, -.52, .28), (-.2, -1, .1)), "Head": eks((0, 1, 0), -.10) @ eks((1, 0, 0), -.10)}, eller=(.10, .9))
    K["anne"] = dict(erkek=0, yas=33, boy=1.67, kas=.5, kilo=.46, ek={**gul(.22), "head/head-oval": .5}, ust=dict(bol=.017, boyu=.17, kivrim=.008), alt=dict(bol=.010), sac=dict(tur="uzun", n=15000, uz=.42, renk="siyah"), P={**kol("Right", (.26, -.34, -.90), (.70, .46, .54), (-.5, .9, 0)), **kol("Left", (.24, .34, -.91), (.70, -.50, .50), (-.5, -.9, 0)), "Spine1": eks((0, 1, 0), .03), "Neck": eks((1, 0, 0), .06), "Head": eks((1, 0, 0), .12) @ eks((0, 1, 0), -.03)}, eller=(1.0, .95))
    K["baba"] = dict(erkek=1, yas=39, boy=1.81, kas=.62, kilo=.56, ek={**gul(.3), "head/head-square": .3}, ust=dict(bol=.016, boyu=.18), alt=dict(bol=.013), sac=dict(tur="kisa", n=13000, uz=.032, renk="siyah", kabar=.40, dagin=.22), biyik=dict(tur="sakal", n=7000, uz=.011, renk="siyah"), P={**kol("Right", (.34, -.30, -.89), (.84, .26, .42), (-.2, .5, .9)), **kol("Left", (.34, .30, -.89), (.84, -.26, .42), (-.2, -.5, .9)), "Neck": eks((0, 1, 0), .16), "Head": eks((0, 1, 0), .20)}, eller=(.6, .6))
    return K


def KISILER_E():
    """Bahçedekiler: penceredekilerle aynı aile, başka duruşlarla. yere: ayak ya da oturak yüksekliği."""
    A = KISILER(); K = {}; kol = lambda ls, us, el_, bur, eb=None: {ls + "Arm": (us,), ls + "ForeArm": (el_, 0.), ls + "Hand": (eb or el_, 0.), "avuc_" + ls: bur}; bagdas = {"LeftUpLeg": ((.66, .74, .06),), "LeftLeg": ((.12, -.97, -.12),), "LeftFoot": ((.45, -.88, -.15),), "RightUpLeg": ((.70, -.70, .06),), "RightLeg": ((.02, .98, -.16),), "RightFoot": ((.40, .90, -.15),)}
    az = lambda q, n: {**q, "sac": {**q["sac"], "n": n}} if "sac" in q else q; yur = {"RightUpLeg": ((.40, -.02, -.92),), "RightLeg": ((.16, 0, -.98),), "RightFoot": ((.92, -.08, -.20),), "LeftUpLeg": ((-.20, .02, -.98),), "LeftLeg": ((-.62, 0, -.78),), "LeftFoot": ((.42, .05, -.90),)}
    K["bahcivan_e"] = dict(erkek=1, yas=52, boy=1.75, kas=.55, kilo=.60, yere=0., ek={"head/head-square": .5}, ust=dict(bol=.015, boyu=.17), alt=dict(bol=.014), sac=dict(tur="kisa", n=5000, uz=.028, renk="koyu", kabar=.3), biyik=dict(tur="sakal", n=2500, uz=.012, renk="koyu"), P={"Hips": eks((0, 1, 0), .50), "Spine": eks((0, 1, 0), .16), "Spine1": eks((0, 1, 0), .14), "LeftUpLeg": ((.84, .46, .12),), "LeftLeg": ((-.40, -.03, -.92),), "LeftFoot": ((.96, .20, -.22),), "RightUpLeg": ((.80, -.50, -.06),), "RightLeg": ((-.55, .02, -.84),), "RightFoot": ((.94, -.20, -.30),), **kol("Right", (.72, -.20, -.66), (.80, .20, -.56), (0, 1, -.2)), **kol("Left", (.66, .26, -.70), (.86, -.18, -.48), (0, -1, -.2)), "Neck": eks((0, 1, 0), -.20), "Head": eks((0, 1, 0), -.10)}, eller=(.7, .7))
    q = az(A["anne"], 6000); K["sepetli_e"] = {**q, "yere": 0., "ust": dict(bol=.021, boyu=.17, kivrim=.012, dar=.72), "alt": {**q["alt"], "pay": .015}, "sac": dict(tur="kuyruk", n=16000, uz=.38, renk="koyu", tel=.00036), "ek": {**A["cocuk"]["ek"], "head/head-oval": .4}, "yas": 24, "P": {**yur, **kol("Right", (.30, -.30, -.90), (.86, .22, .16), (0, .6, .8)), **kol("Left", (.30, .30, -.90), (.86, -.22, .16), (0, -.6, .8)), "Head": eks((0, 0, 1), .12)}, "eller": (.7, .7)}
    K["anne_e"] = {**az(A["anne"], 6000), "yere": .0, "ayakkabi": False, "P": {**A["anne"]["P"], **bagdas, "Spine1": eks((0, 1, 0), .10), "Head": eks((0, 0, 1), .35)}}
    K["dede_e"] = {**az(A["dede"], 5000), "yere": .0, "ayakkabi": False, "P": {**A["dede"]["P"], **bagdas, "Spine1": eks((0, 1, 0), .16)}}
    K["nine_e"] = {**A["nine"], "yere": .0, "ayakkabi": False, "P": {**A["nine"]["P"], "LeftUpLeg": ((.86, .42, -.10),), "LeftLeg": ((-.60, .30, -.50),), "RightUpLeg": ((.86, -.34, -.10),), "RightLeg": ((-.60, .35, -.50),), "LeftFoot": ((-.7, .5, -.3),), "RightFoot": ((-.7, .5, -.3),)}}
    K["kiz_e"] = {**az(A["cocuk"], 6000), "erkek": 0, "yas": 9, "boy": 1.30, "yere": 0., "ayir": (), "sac": dict(tur="orgu", n=7000, renk="koyu"), "P": {"LeftUpLeg": ((.10, .02, -.99),), "LeftLeg": ((-.12, 0, -.99),), "LeftFoot": ((.80, .05, -.60),), "RightUpLeg": ((.52, -.06, -.85),), "RightLeg": ((-.70, 0, -.71),), "RightFoot": ((-.10, 0, -.99),), **kol("Right", (.12, -.90, .10), (.20, -.78, .55), (0, .2, -1)), **kol("Left", (.12, .90, .10), (.20, .78, .55), (0, -.2, -1)), "Head": eks((0, 1, 0), .14)}, "eller": (.2, .2)}
    K["oglan_e"] = {**az(A["cocuk"], 6000), "yere": 0., "ayir": (), "P": {**kol("Right", (.30, -.45, .84), (.12, .10, .99), (1, 0, 0)), **kol("Left", (.30, .45, .84), (.12, -.10, .99), (1, 0, 0)), "LeftUpLeg": ((.05, .10, -.99),), "RightUpLeg": ((.02, -.10, -.99),), "Head": eks((0, 1, 0), -.12)}, "eller": (.2, .2)}
    K["ucak_e"] = {**az(A["kiz"], 6000), "yere": 0., "alt": dict(etek=True), "P": {**yur, **kol("Right", (.05, -.99, .12), (.05, -.99, .16), (0, 0, -1)), **kol("Left", (.05, .99, -.05), (.05, .99, -.02), (0, 0, -1)), "Spine1": eks((0, 1, 0), .15), "Neck": eks((0, 1, 0), -.15)}, "eller": (.05, .05)}
    K["baba_e"] = {**az(A["baba"], 6000), "yere": 0., "P": {**kol("Right", (-.12, -.62, -.77), (.42, .66, -.62), (0, .8, .6)), **kol("Left", (.02, .24, -.97), (.16, .10, -.98), (0, -1, 0)), "LeftUpLeg": ((.04, .10, -.99),), "RightUpLeg": ((.04, -.12, -.99),), "Head": eks((0, 1, 0), .18) @ eks((0, 0, 1), .15)}, "eller": (.5, .4)}
    return K


def HEPSI(): return {**KISILER(), **KISILER_E()}


def hazirla(D, ad, q):
    """Bir kişinin bütün parçaları (düz diziler)."""
    P = dict(q["P"]); el(D, P, "Right", q["eller"][0]); el(D, P, "Left", q["eller"][1]); s = q.get("sac"); ek = q.get("ek", {}); t = sum(map(ord, ad)); V0 = bicim(D, q["erkek"], q["yas"], q["kas"], q["kilo"], q["boy"], ek=ek); kay = np.zeros(3)
    if q.get("yere") is not None: kay = np.array([0, 0, q["yere"] - parmakli(D, V0, P)[0][:13380, 2].min()])
    V, G, B = parmakli(D, V0, P, kay=kay); O = kisi(D, ad, q["erkek"], q["yas"], q["boy"], P, q["kas"], q["kilo"], ek, ust=q.get("ust"), alt=q.get("alt"), sac=s, tohum=t, ayir=q.get("ayir", ()), kay=kay); r = np.random.default_rng(t + 1); olc = q["boy"] / 1.7; bk = {k: V0[i].mean(0) for k, i in D.bas.items()}; mer = (O["bas"]["m"] - B["Head"]) @ G["Head"] + bk["Head"]; W = {k: D.W[i] for i, k in enumerate(D.kemik)}; f = [t_ for t_, g in zip(D.F, D.G) if g == "body"]
    if q.get("biyik"):
        b = dict(q["biyik"])
        hs = O["bas"]["boy"]; O["biyik"] = saclar(V0, V, [x for x in f if ad != "dede" or (((V0[list(x)] - mer) / hs)[:, 2] > -.080).all()], normal(V0, D.F), W, lambda k: bk[k], mer, G, B, b, r, hs)
    if q.get("ayakkabi", True) and q.get("yere") is not None: ft = sum(D.W[D.kemik.index(a)] for a in ("LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"))[:13380]; O["ayak"] = giysi(V0, V, D, G, B, [x for x in f if ft[list(x)].min() > .35 and V0[list(x)][:, 2].mean() < .095 * olc], .008 * olc, r, .0005, 6, (), kay)
    if q.get("yazma"): O["yazma"] = yazma(D, V0, V, G, B, mer, O["bas"]["boy"], r)
    if q.get("hirka"):
        h = q["hirka"]; tt = [x for x, g in zip(D.F, D.G) if g == "helper-tights"]; m = np.array([V0[list(x)].mean(0) for x in tt]); omz, bil = abs(bk["LeftArm"][1]), abs(bk["LeftHand"][1]); bel, boyun = bk["Spine"][2], bk["Neck"][2]; ac = np.clip((boyun - m[:, 2]) / (.26 * olc), 0, 1)
        O["hirka"] = giysi(V0, V, D, G, B, [x for x, c, a in zip(tt, m, ac) if c[2] > bel - h["boyu"] * olc and c[2] < boyun - .012 * olc and abs(c[1]) < omz + (bil - omz) * h["kol"] and not (c[0] > 0 and abs(c[1]) < (.075 - .045 * a) * olc)], h["bol"] * olc, r, h["kivrim"] * olc, 4, [("z", bel - h["boyu"] * olc, .045 * olc), ("y", omz + (bil - omz) * h["kol"], .04 * olc), ("yaka", (boyun, olc), 0)])
    return O


def diz(C, ad, q, O):
    """Kişinin parçalarını kaydedilecek düz dizilere çevirir."""
    ks = lambda F: np.array([tuple(f) + (-1,) * (4 - len(f)) for f in F], np.int32).reshape(-1, 4)
    for k, v in O.items():
        if k == "W_on": continue
        if isinstance(v, dict) and "F" in v:
            X, F, i = sikistir(v["V"], v["F"]); C[f"{ad}/{k}/V"] = X.astype(np.float32); C[f"{ad}/{k}/F"] = ks(F)
            if "D" in v: C[f"{ad}/{k}/D"] = v["D"][i].astype(np.float32)
            if q.get("ayir") and k in ("ten", "ust"): C[f"{ad}/{k}/on"] = O["W_on"][v["i"] if k == "ust" else i][... if k == "ten" else i].astype(np.float16)
            if k == "ten": C[f"{ad}/ten/dudak"] = v["dudak"][i].astype(np.float16); C[f"{ad}/ten/kas"] = v["kas"][i].astype(np.float16)
        elif isinstance(v, dict) and "S" in v: C[f"{ad}/{k}/S"] = np.round(v["S"] * 16000).astype(np.int16); [C.__setitem__(f"{ad}/{k}/bag", v["bag"]) for _ in (1,) if "bag" in v]
        elif k.startswith("goz_"): C[f"{ad}/{k}"] = np.r_[v["c"], v["r"], v["yon"]]
        elif k.startswith("el_"): C[f"{ad}/{k}"] = np.stack([v["p"], v["u"], v["y"]])
        elif k == "bas": C[f"{ad}/bas"] = np.concatenate([v["m"][None], v["g"]])
        elif k == "ayir": [C.__setitem__(f"{ad}/ayir/{a}", np.asarray(b[0])) for a, b in v.items()]


def yaz(anny, dosya=DOSYA):
    D = Veri(anny); C = {}
    for ad, q in HEPSI().items():
        diz(C, ad, q, hazirla(D, ad, q))
        print(ad, {k: len(C[f"{ad}/{k}/V"]) for k in ("ten", "ust", "alt", "hirka", "yazma") if f"{ad}/{k}/V" in C}, flush=True)
    os.makedirs(os.path.dirname(dosya), exist_ok=True); np.savez_compressed(dosya, **C); print(dosya, round(os.path.getsize(dosya) / 1e6, 2), "MB")


# ---------------------------------------------------------------- Blender
TEN = dict(bahcivan=(.46, .27, .17), sepetli=(.60, .37, .26), oglan=(.62, .38, .26), ucak=(.66, .42, .30), nine=(.60, .37, .26), dede=(.56, .33, .22), cocuk=(.62, .38, .26), kiz=(.66, .42, .30), anne=(.60, .37, .26), baba=(.50, .30, .20))
SAC = dict(ak=(.62, .60, .56), koyu=(.045, .026, .016), kestane=(.13, .062, .028), siyah=(.022, .014, .010))


def ten_mat(ad, c, sac):
    import malzeme
    m, nt, N = malzeme.yeni("Ten " + ad); P = N("ShaderNodeTexCoord").outputs["Object"]; q = lambda a: N("ShaderNodeAttribute", attribute_name=a).outputs["Fac"]; MR = lambda v, a, b, x=0., y=1.: N("ShaderNodeMapRange", {"Value": v, "From Min": a, "From Max": b, "To Min": x, "To Max": y}).outputs[0]; n = N("ShaderNodeTexNoise", {"Vector": P, "Scale": 26., "Detail": 5.}).outputs["Fac"]; r = N.karis(MR(n, .35, .68, 0, .55), c, (c[0] * .94, c[1] * .70, c[2] * .66)); r = N.karis(N.mat("MULTIPLY", MR(q("dudak"), .15, .8), .75), r, (c[0] * .72, c[1] * .42, c[2] * .46)); k = N("ShaderNodeTexNoise", {"Vector": P, "Scale": 320., "Detail": 2.}).outputs["Fac"]; r = N.karis(N.mat("MULTIPLY", MR(N.mat("ADD", q("kas"), N.mat("MULTIPLY", N.mat("SUBTRACT", k, .5), .5)), .62, .84), .85), r, tuple(sac))
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": r, "Roughness": .46, "Subsurface Weight": .16, "Subsurface Radius": (1., .32, .16), "Subsurface Scale": .010, "Specular IOR Level": .42}); nt.links.new(N("ShaderNodeBump", {"Height": n, "Distance": .0012, "Strength": .5}).outputs[0], b.inputs["Normal"]); nt.links.new(b.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def kumas(ad, c, c2=None, desen=None, sik=22., puruz=.88, orgu=False):
    """Kumaş: kıvrım kabartısı, dokuma, desen (cizgi, cicek, ekose, benek)."""
    import malzeme
    m, nt, N = malzeme.yeni("Kumaş " + ad); P = N("ShaderNodeAttribute", attribute_name="duz").outputs["Vector"]; x = N("ShaderNodeSeparateXYZ", {"Vector": P}).outputs; MR = lambda v, a, b, p=0., q=1.: N("ShaderNodeMapRange", {"Value": v, "From Min": a, "From Max": b, "To Min": p, "To Max": q}).outputs[0]; r = tuple(c); c2 = tuple(c2 or [v * .5 for v in c])
    if desen == "cizgi": r = N.karis(N.mat("GREATER_THAN", N.mat("FRACT", N.mat("MULTIPLY", x[2], sik)), .56), c, c2)
    elif desen == "ekose": a = N.mat("ADD", N.mat("GREATER_THAN", N.mat("FRACT", N.mat("MULTIPLY", x[2], sik)), .55), N.mat("GREATER_THAN", N.mat("FRACT", N.mat("MULTIPLY", x[1], sik)), .55)); r = N.karis(N.mat("MULTIPLY", a, .5), c, c2)
    elif desen in ("cicek", "benek"):
        v = N("ShaderNodeTexVoronoi", {"Vector": P, "Scale": sik}); d = v.outputs["Distance"]; rk = N("ShaderNodeSeparateColor", {0: v.outputs["Color"]}).outputs; r = N.karis(MR(d, .26 if desen == "benek" else .33, .24 if desen == "benek" else .29), c, c2)
        if desen == "cicek": r = N.karis(MR(d, .13, .10), r, (.75, .55, .10)); r = N.karis(N.mat("MULTIPLY", N.mat("LESS_THAN", rk[1], .38), MR(d, .33, .29)), r, (.07, .20, .09))
    k = N("ShaderNodeTexNoise", {"Vector": N("ShaderNodeMapping", {"Vector": P, "Scale": (1., 1., .55)}).outputs[0], "Scale": 11., "Detail": 4., "Distortion": 1.1}).outputs["Fac"]; r = N.karis(MR(k, .30, .72, .34, 0.), r, tuple(v * .45 for v in c)); y = k
    if orgu: w = N("ShaderNodeTexWave", {"Vector": P, "Scale": 26., "Distortion": .6}, bands_direction="Z").outputs["Fac"]; y = N.mat("ADD", k, N.mat("ADD", N.mat("MULTIPLY", w, .042), N.mat("MULTIPLY", N("ShaderNodeTexNoise", {"Vector": P, "Scale": 34., "Detail": 3., "Distortion": .8}).outputs["Fac"], .24)))
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": r, "Roughness": puruz, "Sheen Weight": .25, "Sheen Roughness": .5, "Specular IOR Level": .2}); nt.links.new(N("ShaderNodeBump", {"Height": y, "Distance": .016, "Strength": .75}).outputs[0], b.inputs["Normal"]); nt.links.new(b.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def goz_mat():
    import malzeme
    m, nt, N = malzeme.yeni("Göz"); d = N("ShaderNodeAttribute", attribute_name="aci").outputs["Fac"]; r = N.karis(N.mat("LESS_THAN", d, .50), (.62, .58, .54), (.085, .038, .016)); r = N.karis(N.mat("LESS_THAN", d, .21), r, (.004, .004, .004)); nt.links.new(N("ShaderNodeBsdfPrincipled", {"Base Color": r, "Roughness": .06, "Coat Weight": .6, "Coat Roughness": .03}).outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def sac_mat(ad, c):
    import malzeme
    m, nt, N = malzeme.yeni("Saç " + ad); h = N("ShaderNodeBsdfHairPrincipled", {"Color": (*c, 1), "Roughness": .34, "Radial Roughness": .42, "Random Roughness": .2}, parametrization="COLOR"); nt.links.new(h.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


KUMAS = dict(
    nine=dict(ust=("nine elbise", (.16, .035, .055), (.70, .42, .40), "cicek", 26.), hirka=("nine hırka", (.30, .33, .22), None, None, 22., .95, True), alt=("nine etek", (.05, .05, .075)), yazma=("yazma", (.80, .77, .70), (.62, .05, .05), "cicek", 30.)),
    dede=dict(ust=("dede gömlek", (.62, .60, .55), (.30, .36, .48), "ekose", 30.), hirka=("dede yelek", (.20, .115, .06), None, None, 22., .95, True), alt=("dede pantolon", (.06, .06, .065))),
    cocuk=dict(ust=("çocuk kazak", (.78, .47, .04), (.80, .76, .68), "cizgi", 13.), alt=("çocuk pantolon", (.05, .09, .19))),
    kiz=dict(ust=("kız elbise", (.62, .06, .065), (.85, .80, .74), "benek", 24.), alt=("kız etek", (.62, .06, .065), (.85, .80, .74), "benek", 24.)),
    anne=dict(ust=("anne kazak", (.66, .60, .50), None, None, 22., .95, True), alt=("anne kot", (.035, .06, .12))),
    bahcivan=dict(ust=("bahçıvan gömlek", (.08, .20, .42), (.05, .12, .28), "ekose", 26.), alt=("bahçıvan pantolon", (.13, .11, .08))),
    sepetli=dict(ust=("sepetli kazak", (.80, .46, .05), None, None, 22., .95, True), alt=("sepetli kot", (.04, .07, .15))),
    oglan=dict(ust=("oğlan kazak", (.06, .24, .45), (.80, .76, .68), "cizgi", 13.), alt=("oğlan pantolon", (.16, .13, .10))),
    ucak=dict(ust=("uçak elbise", (.70, .10, .07), (.85, .80, .74), "benek", 24.), alt=("uçak etek", (.70, .10, .07), (.85, .80, .74), "benek", 24.)),
    baba=dict(ust=("baba gömlek", (.06, .13, .22), (.10, .19, .30), "ekose", 20.), alt=("baba kot", (.05, .05, .06))))


def yukle(ad, kol, on=None, bas=False):
    """Kişiyi Blender'da kurar; bütün parçalar ilk nesnenin (ten) çocuğudur. on: ayrı hareket eden ön kol nesnelerini de döndürür. bas: baş (saç, göz, yazma ile) ayrı nesne olur; boyunda iki parça üst üste biner."""
    import bpy
    C = np.load(DOSYA); T = {k.split("/", 1)[1]: C[k] for k in C.files if k.startswith(ad + "/")}; R = {}; sk = HEPSI()[ad]; km_ = ad.removesuffix("_e"); sr = SAC[(sk.get("sac") or sk.get("biyik") or {"renk": "ak"})["renk"]]
    def bol(k, F):
        """Dirsekten sonrası ayrı nesne: iki parça dirsekte üst üste biner (mafsal gibi)."""
        if k + "/on" not in T: return F, None
        w = np.array([np.mean([T[k + "/on"][i] for i in f if i >= 0]) for f in F]); return F[w < .90], F[w > .12]
    def ag(isim, V, F, m, alt=1, kal=0., oz={}, duz=None):
        me = bpy.data.meshes.new(isim); me.from_pydata(V.tolist(), [], [tuple(int(x) for x in f if x >= 0) for f in F]); me.shade_smooth(); me.materials.append(m); a = me.attributes.new("duz", "FLOAT_VECTOR", "POINT"); a.data.foreach_set("vector", (V if duz is None else duz).astype(np.float32).ravel())
        for k, v in oz.items(): a = me.attributes.new(k, "FLOAT", "POINT"); a.data.foreach_set("value", v.astype(np.float32))
        o = bpy.data.objects.new(isim, me); kol.objects.link(o)
        if kal: s = o.modifiers.new("kal", "SOLIDIFY"); s.thickness = kal; s.offset = -1.
        if alt: s = o.modifiers.new("alt", "SUBSURF"); s.levels = s.render_levels = alt; s.boundary_smooth = "PRESERVE_CORNERS"
        return o
    F, K_ = bol("ten", T["ten/F"]); oz = dict(dudak=T["ten/dudak"], kas=T["ten/kas"]); tm = ten_mat(ad, TEN[km_], sr); kf = None
    if bas: q = (T["ten/V"] - T["bas"][0]) @ T["bas"][1:]; ic = (np.abs(q[:, 1]) < .108) & (np.abs(q[:, 0]) < .16); tam = np.array([all(ic[i] and q[i, 2] > -.128 for i in f if i >= 0) for f in F]); ust_ = np.array([all(ic[i] and q[i, 2] > -.096 for i in f if i >= 0) for f in F]); KF, F = F[tam], F[~ust_]
    kok = R["ten"] = ag(ad, T["ten/V"], F, tm, 1, 0, oz)
    if bas: kf = R["kafa"] = ag(ad + " baş", T["ten/V"], KF, tm, 1, 0, oz); kok["kafa"] = kf.name
    kf = kf or kok
    if K_ is not None: R["on"] = ag(ad + " ön kol", T["ten/V"], K_, tm, 1, 0, oz)
    for k in ("ust", "hirka", "alt", "yazma", "ayak"):
        if k + "/V" in T:
            F, K_ = bol(k, T[k + "/F"]); km = kumas(*KUMAS[km_].get(k, ("ayakkabı", (.07, .045, .03)))); o = R[k] = ag(f"{ad} {k}", T[k + "/V"], F, km, 1, .004 if k != "ust" else .003, duz=T.get(k + "/D")); o.parent = kf if k == "yazma" else kok
            if K_ is not None: ag(f"{ad} {k} ön kol", T[k + "/V"], K_, km, 1, .003).parent = R["on"]
    gm = bpy.data.materials.get("Göz") or goz_mat(); u, v = np.meshgrid(np.linspace(0, TAU_, 25)[:-1], np.linspace(0, math.pi, 15)); K = np.stack([np.cos(v), np.sin(v) * np.cos(u), np.sin(v) * np.sin(u)], -1).reshape(-1, 3); F = np.array([(24 * i + j, 24 * i + (j + 1) % 24, 24 * i + 24 + (j + 1) % 24, 24 * i + 24 + j) for i in range(14) for j in range(24)])
    for s in "lr": q = T["goz_" + s]; o = ag(f"{ad} göz {s}", q[:3] + (K * q[3]) @ dondur((1, 0, 0), q[4:]).T, F, gm, 0, 0, dict(aci=v.ravel())); o.parent = kf; R["goz" + s] = o
    if "dis/V" in T: o = ag(ad + " diş", T["dis/V"], T["dis/F"], bpy.data.materials.get("porselen") or kumas("diş", (.75, .72, .64), None, None, 22., .3), 0); o.parent = kf
    for k in ("sac", "biyik", "kas"):
        if k + "/S" in T:
            S = T[k + "/S"].astype(np.float32) / 16000; n, m = S.shape[:2]; cu = bpy.data.hair_curves.new(f"{ad} {k}"); cu.add_curves([m] * n); cu.attributes["position"].data.foreach_set("vector", S.astype(np.float32).ravel()); ra = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", np.tile(np.linspace(1., .35, m) * ((sk.get("sac") or {}).get("tel", .00062) if k == "sac" else .0005 if k == "biyik" else .0004), n).astype(np.float32)); o = bpy.data.objects.new(f"{ad} {k}", cu); kol.objects.link(o); rn = ((sk.get(k) if k != "kas" else 0) or sk.get("sac") or sk.get("biyik") or {"renk": "ak"})["renk"]; cu.materials.append(bpy.data.materials.get("Saç " + rn) or sac_mat(rn, SAC[rn])); o.parent = kf; R[k] = o
            if k + "/bag" in T:                                            # örgüler
                for s, b in zip((-1, 1), T[k + "/bag"]): R["orgu%d" % s] = orgu_yap(f"{ad} örgü {s}", b, s, .86, kol, cu.materials[0], kumas("kurdele", (.80, .10, .10)) if s < 0 else bpy.data.materials["Kumaş kurdele"], kok)
    R["el"] = {k: T["el_" + k] for k in ("Left", "Right")}; R["bas"] = T["bas"]; R["ayir"] = {k.split("/")[1]: T[k] for k in T if k.startswith("ayir/")}; return R


def orgu_yap(isim, b, s, olc, kol, m, mk, kok):
    """Üç tutamlı örgü: tellerden; ucunda kurdele."""
    import bpy
    r = np.random.default_rng(5); n, u = 900, 26; t = np.linspace(0, 1, u); L = .19 * olc; S = []; i = np.arange(n) % 3; o1, o2 = r.normal(0, .0042, (2, n)) * olc
    for j, q in enumerate(t):
        f = q * TAU_ * 3.2 + i * TAU_ / 3; ge = (.0105 * (1 - .35 * q)) * olc; x = np.sin(f) * ge; y = np.sin(2 * f) * ge * .55; mer = b + np.array([.010 * math.sin(q * 2.2), s * (.016 * q ** .6), -L * q]) * (1, 1, 1); S.append(mer + np.stack([y + o1 * (1 - .4 * q), x * 1. + o2 * (1 - .4 * q), 0 * x], 1))
    S = np.stack(S, 1).astype(np.float32); cu = bpy.data.hair_curves.new(isim); cu.add_curves([u] * n); cu.attributes["position"].data.foreach_set("vector", S.ravel()); ra = cu.attributes.get("radius") or cu.attributes.new("radius", "FLOAT", "POINT"); ra.data.foreach_set("value", np.full(n * u, .0007, np.float32)); o = bpy.data.objects.new(isim, cu); kol.objects.link(o); cu.materials.append(m); o.parent = kok
    for q in (.02, .90):
        c = b + np.array([.010 * math.sin(q * 2.2), s * (.016 * q ** .6), -L * q]); a = np.linspace(0, TAU_, 13)[:-1]; me = bpy.data.meshes.new(isim + "k"); V = np.concatenate([c + np.stack([np.cos(a) * .0125 * w, np.sin(a) * .0135 * w, 0 * a + z], 1) * olc for z, w in ((-.007, .8), (-.004, 1.15), (.004, 1.15), (.007, .8))]); F = [(12 * k + j, 12 * k + (j + 1) % 12, 12 * k + 12 + (j + 1) % 12, 12 * k + 12 + j) for k in range(3) for j in range(12)]; me.from_pydata(V.tolist(), [], F); me.shade_smooth(); me.materials.append(mk); p = bpy.data.objects.new(isim + "k", me); kol.objects.link(p); p.parent = kok
    return o


if __name__ == "__main__": yaz(os.environ["ANNY"])
