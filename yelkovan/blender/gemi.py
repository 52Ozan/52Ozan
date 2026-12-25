"""Yelkovan: özgün derin uzay mekiği. Tamamı kodla modellenir (Blender 5.3).

İleri = +X, yukarı = +Z, sol = +Y. Birim metre. Gövde boyu 22 m, burun bomuyla 28 m, kanat açıklığı 20 m.
"""
import bpy, math, random
import numpy as np
from mathutils import Matrix, Vector

RNG = np.random.default_rng(52)


def vnoise(P, octv, seed=3, gain=.6):
    """3B değer gürültüsü, 0..1"""
    R = np.random.default_rng(seed).random((64, 64, 64)); out = np.zeros(len(P)); amp, tot = 1., 0.; P = np.asarray(P, float) + 100.
    for _ in range(octv):
        i = np.floor(P).astype(int); f = P - i; f = f * f * (3 - 2 * f); i &= 63; j = (i + 1) & 63; q = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1): q = q + R[(j if a else i)[:, 0], (j if b else i)[:, 1], (j if c else i)[:, 2]] * (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
        out += amp * q; tot += amp; amp *= gain; P = P * 2.03 + 11.7
    return out / tot


# ---- ağ toplayıcı -----------------------------------------------------------
class Mesh:
    def __init__(s): s.v, s.f, s.m, s.tone, s.edge, s.n, s.sm = [], [], [], [], [], 0, []

    def add(s, v, f, mat, tone=0.5, edge=None, smooth=True):
        v = np.asarray(v, float).reshape(-1, 3); k = len(v)
        s.v.append(v); s.f += [tuple(i + s.n for i in q) for q in f]; s.m += [mat] * len(f); s.sm += [smooth] * len(f)
        s.tone.append(np.full(k, tone) if np.isscalar(tone) else tone); s.edge.append(np.zeros(k) if edge is None else np.asarray(edge, float)); s.n += k

    def build(s, name, mats, coll):
        me = bpy.data.meshes.new(name); me.from_pydata(np.concatenate(s.v).tolist(), [], s.f)
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set("material_index", np.array(s.m, np.int32)); me.polygons.foreach_set("use_smooth", np.array(s.sm, bool))
        for nm, d in (("tone", s.tone), ("edge", s.edge)):
            a = me.attributes.new(nm, "FLOAT", "POINT"); a.data.foreach_set("value", np.concatenate(d).astype(np.float32))
        P = np.concatenate(s.v); g = np.clip((vnoise(P * .55, 5) * .6 + vnoise(P * [.5, 6.5, 6.5], 4, 9) * .6 - .52) * 2.6, 0, 1)
        a = me.attributes.new("grime", "FLOAT", "POINT"); a.data.foreach_set("value", g.astype(np.float32))
        me.update(); me.validate()
        o = bpy.data.objects.new(name, me); coll.objects.link(o); return o


def pchip(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); h = np.diff(x); d = np.diff(y) / h; m = np.zeros_like(y)
    m[1:-1] = np.where(d[:-1] * d[1:] > 0, 3 * (h[:-1] + h[1:]) / np.maximum((2 * h[1:] + h[:-1]) / np.where(d[:-1] == 0, 1, d[:-1]) + (h[1:] + 2 * h[:-1]) / np.where(d[1:] == 0, 1, d[1:]), 1e-9) if False else 0, 0)
    w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    ok = d[:-1] * d[1:] > 0
    m[1:-1][ok] = ((w1 + w2)[ok]) / (w1[ok] / d[:-1][ok] + w2[ok] / d[1:][ok])
    m[0], m[-1] = d[0], d[-1]

    def f(q):
        q = np.clip(np.asarray(q, float), x[0], x[-1]); i = np.clip(np.searchsorted(x, q) - 1, 0, len(h) - 1); t = (q - x[i]) / h[i]
        return (2 * t**3 - 3 * t**2 + 1) * y[i] + (t**3 - 2 * t**2 + t) * h[i] * m[i] + (-2 * t**3 + 3 * t**2) * y[i + 1] + (t**3 - t**2) * h[i] * m[i + 1]
    return f


class Surf:
    """Parametrik yüzey: yoğun ızgara + çift doğrusal örnekleme; (u, v) -> konum, normal."""
    def __init__(s, P, flip=False):
        s.P = P; du = np.gradient(P, axis=0); dv = np.gradient(P, axis=1); n = np.cross(du, dv); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
        s.N = -n if flip else n
        s.lu = np.linalg.norm(np.diff(P, axis=0), axis=-1).sum(0).mean(); s.lv = np.linalg.norm(np.diff(P, axis=1), axis=-1).sum(1)

    def _s(s, A, u, v):
        a, b = A.shape[:2]; x = np.clip(u, 0, 1) * (a - 1); y = np.clip(v, 0, 1) * (b - 1); i = np.minimum(x.astype(int), a - 2); j = np.minimum(y.astype(int), b - 2); p = (x - i)[..., None]; q = (y - j)[..., None]
        return (A[i, j] * (1 - p) + A[i + 1, j] * p) * (1 - q) + (A[i, j + 1] * (1 - p) + A[i + 1, j + 1] * p) * q

    def pos(s, u, v): return s._s(s.P, np.asarray(u, float), np.asarray(v, float))
    def nor(s, u, v):
        n = s._s(s.N, np.asarray(u, float), np.asarray(v, float)); return n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12)

    def metric(s, u, v):
        e = 1e-3; return (np.linalg.norm(s.pos(min(u + e, 1), v) - s.pos(max(u - e, 0), v)) / (min(u + e, 1) - max(u - e, 0)) + 1e-6,
                          np.linalg.norm(s.pos(u, min(v + e, 1)) - s.pos(u, max(v - e, 0))) / (min(v + e, 1) - max(v - e, 0)) + 1e-6)


def rivets(M, S, r, h, mat, pitch=.115, inset=.034, rad=.0075, mirror=True):
    u0, u1, v0, v1 = r; mu, mv = S.metric((u0 + u1) / 2, (v0 + v1) / 2); iu, iv = inset / mu, inset / mv
    if (u1 - u0) * mu < .22 or (v1 - v0) * mv < .22: return
    nu = max(2, int((u1 - u0 - 2 * iu) * mu / pitch)); nv = max(2, int((v1 - v0 - 2 * iv) * mv / pitch)); P = []
    for a in np.linspace(u0 + iu, u1 - iu, nu + 1): P += [(a, v0 + iv), (a, v1 - iv)]
    for b in np.linspace(v0 + iv, v1 - iv, nv + 1)[1:-1]: P += [(u0 + iu, b), (u1 - iu, b)]
    P = np.array(P); c = S.pos(P[:, 0], P[:, 1]); n = S.nor(P[:, 0], P[:, 1]); t = np.cross(n, [0, 0, 1.0]); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; w = np.cross(n, t); V, f = [], []
    an = np.linspace(0, 2 * np.pi, 8, endpoint=False)
    for k in range(len(P)):
        o = len(V)
        for q, z in ((1.0, h - .001), (.8, h + .0028)): V += [c[k] + n[k] * z + rad * q * (t[k] * math.cos(x) + w[k] * math.sin(x)) for x in an]
        f += [(o + i, o + (i + 1) % 8, o + 8 + (i + 1) % 8, o + 8 + i) for i in range(8)] + [tuple(o + 8 + i for i in range(8))]
    V = np.array(V); M.add(V, f, mat, .3); mirror and M.add(V * [1, -1, 1], [q[::-1] for q in f], mat, .3)


def civata(M, S, us, vs, h, mat, rad=.0085):
    """Altıgen başlı küçük cıvatalar (iki yana birden)."""
    P, Q = S.pos(np.array(us), np.array(vs)), S.nor(np.array(us), np.array(vs)); V, f = [], []; an = np.linspace(0, 2 * np.pi, 6, endpoint=False)
    for c, n in zip(P, Q):
        t = np.cross(n, [0, 0, 1.]); t /= np.linalg.norm(t) + 1e-9; w = np.cross(n, t); o = len(V)
        for q, z in ((1.0, h - .001), (1.0, h + .0035), (.78, h + .0052)): V += [c + n * z + rad * q * (t * math.cos(x) + w * math.sin(x)) for x in an]
        f += [(o + k * 6 + i, o + k * 6 + (i + 1) % 6, o + k * 6 + 6 + (i + 1) % 6, o + k * 6 + 6 + i) for k in range(2) for i in range(6)] + [tuple(o + 12 + i for i in range(6))]
    V = np.array(V); M.add(V, f, mat, .3, smooth=False); M.add(V * [1, -1, 1], [q[::-1] for q in f], mat, .3, smooth=False)


def plate(M, S, r, mat, gap=0.010, h=0.030, bev=0.008, tone=0.5, step=0.22, mirror=False, base=-0.03):
    """(u0, u1, v0, v1) dikdörtgenine oturan, kenarı pahlı gerçek kalınlıkta panel."""
    u0, u1, v0, v1 = r; mu, mv = S.metric((u0 + u1) / 2, (v0 + v1) / 2)
    gu, gv, bu, bv = gap / mu, gap / mv, bev / mu, bev / mv
    if u1 - u0 < 3 * (gu + bu) or v1 - v0 < 3 * (gv + bv): return
    nu = max(2, int((u1 - u0) * mu / step) + 2); nv = max(2, int((v1 - v0) * mv / step) + 2)
    ua, ub, va, vb = u0 + gu + bu, u1 - gu - bu, v0 + gv + bv, v1 - gv - bv; eu, ev = min(1.1 * bu, (ub - ua) * .2), min(1.1 * bv, (vb - va) * .2)
    U, V = np.meshgrid(np.concatenate([[ua], np.linspace(ua + eu, ub - eu, nu), [ub]]), np.concatenate([[va], np.linspace(va + ev, vb - ev, nv), [vb]]), indexing="ij"); nu += 2; nv += 2
    P = S.pos(U, V) + S.nor(U, V) * h
    idx = np.arange(nu * nv).reshape(nu, nv)
    loop = np.concatenate([idx[:, 0], idx[-1, 1:], idx[-2::-1, -1], idx[0, -2:0:-1]])
    lu, lv = U.ravel()[loop], V.ravel()[loop]
    ou = np.where(np.isclose(lu, U[0, 0]), u0 + gu, np.where(np.isclose(lu, U[-1, 0]), u1 - gu, lu)); ov = np.where(np.isclose(lv, V[0, 0]), v0 + gv, np.where(np.isclose(lv, V[0, -1]), v1 - gv, lv))
    n = S.nor(ou, ov); p = S.pos(ou, ov); R1 = p + n * (h - bev * 0.8); R2 = p + n * base
    k = len(loop); a = nu * nv; b = a + k
    f = [(idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]) for i in range(nu - 1) for j in range(nv - 1)]
    for i in range(k):
        q = (i + 1) % k; f += [(loop[q], loop[i], a + i, a + q), (a + q, a + i, b + i, b + q)]
    v = np.concatenate([P.reshape(-1, 3), R1, R2]); e = np.concatenate([np.zeros(a), np.ones(k), np.ones(k)]); e[loop] = 0.55
    M.add(v, f, mat, tone, e)
    if mirror: M.add(v * [1, -1, 1], [q[::-1] for q in f], mat, tone, e)


def split(r, S, big, small, rng, bias=0.5):
    """Dikdörtgeni gerçek ölçülerine bakarak düzensiz panellere böl."""
    out, st = [], [r]
    while st:
        u0, u1, v0, v1 = st.pop(); mu, mv = S.metric((u0 + u1) / 2, (v0 + v1) / 2); a, b = (u1 - u0) * mu, (v1 - v0) * mv
        if max(a, b) < small or (max(a, b) < big and rng.random() < bias): out.append((u0, u1, v0, v1)); continue
        t = rng.choice([0.33, 0.5, 0.5, 0.62])
        if a > b * rng.uniform(0.75, 1.3): c = u0 + (u1 - u0) * t; st += [(u0, c, v0, v1), (c, u1, v0, v1)]
        else: c = v0 + (v1 - v0) * t; st += [(u0, u1, v0, c), (u0, u1, c, v1)]
    return out


def grid(S, nu, nv, u=(0, 1), v=(0, 1)):
    U, V = np.meshgrid(np.linspace(*u, nu), np.linspace(*v, nv), indexing="ij"); i = np.arange(nu * nv).reshape(nu, nv)
    return S.pos(U, V).reshape(-1, 3), [(i[a, b], i[a + 1, b], i[a + 1, b + 1], i[a, b + 1]) for a in range(nu - 1) for b in range(nv - 1)]


def revolve(M, prof, mat, T=Matrix(), seg=48, tone=0.5, smooth=True, edge=0.0):
    """prof: (x, yarıçap) dizisi, X ekseni çevresinde döndürülür."""
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False); p = np.array([[x, r * c, r * s] for x, r in prof for c, s in zip(np.cos(a), np.sin(a))]); n = len(prof)
    f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)]
    A = np.array(T); p = p @ A[:3, :3].T + A[:3, 3]; M.add(p, f, mat, tone, np.full(len(p), edge), smooth)


def tube(M, pts, r, mat, seg=10, tone=0.5):
    pts = np.asarray(pts, float); t = np.gradient(pts, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; up = np.array([0, 0, 1.0]) if abs(t[0][2]) < .9 else np.array([0, 1.0, 0]); V = []
    for p, d in zip(pts, t):
        a = np.cross(up, d); a /= np.linalg.norm(a) + 1e-9; b = np.cross(d, a); up = b
        V += [p + r * (math.cos(q) * a + math.sin(q) * b) for q in np.linspace(0, 2 * math.pi, seg, endpoint=False)]
    n = len(pts); f = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(n - 1) for j in range(seg)]
    f += [tuple(range(seg))[::-1], tuple(range((n - 1) * seg, n * seg))]; M.add(V, f, mat, tone)


def box(M, c, s, mat, R=None, bev=0.012, tone=0.5):
    s = np.asarray(s, float) / 2; b = min(bev, *(s * .45)); V, idx = [], {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                for ax in range(3):
                    p = np.array([sx, sy, sz]) * (s - b); p[ax] = [sx, sy, sz][ax] * s[ax]; idx[(sx, sy, sz, ax)] = len(V); V.append(p)
    I = idx; f = []
    for ax in range(3):
        o = [k for k in range(3) if k != ax]
        for sg in (-1, 1):
            q = []
            for a, b2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                k = [0, 0, 0]; k[ax] = sg; k[o[0]] = a; k[o[1]] = b2; q.append(I[(*k, ax)])
            f.append(tuple(q if (sg > 0) == (ax != 1) else q[::-1]))
        a, b2 = o
        for s1 in (-1, 1):
            for s2 in (-1, 1):
                def key(sg, axx): k = [0, 0, 0]; k[ax] = sg; k[a] = s1; k[b2] = s2; return I[(*k, axx)]
                f.append((key(-1, a), key(1, a), key(1, b2), key(-1, b2)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1): f.append(tuple(I[(sx, sy, sz, k)] for k in range(3)))
    V = np.array(V)
    if R is not None: V = V @ np.array(R).T
    M.add(V + np.asarray(c, float), f, mat, tone, np.full(len(V), .5), smooth=False)


# ---- malzemeler ---------------------------------------------------------------
def nodes(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); return m, nt


class NT:
    def __init__(s, nt): s.nt = nt
    def __call__(s, t, inp=None, **kw):
        n = s.nt.nodes.new(t)
        for k, v in kw.items(): setattr(n, k, v)
        for k, v in (inp or {}).items():
            sock = n.inputs[k]
            if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, sock)
            else: sock.default_value = v
        return n
    def math(s, op, a, b=0.0, c=None, clamp=False):
        n = s.nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b) if c is None else (a, b, c)):
            if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[0]
    def ramp(s, f, stops):
        n = s.nt.nodes.new("ShaderNodeValToRGB"); s.nt.links.new(f, n.inputs[0]); e = n.color_ramp.elements
        while len(e) < len(stops): e.new(0.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = (*c, 1) if len(c) == 3 else c
        return n.outputs[0]
    def mix(s, f, a, b, mode="MIX"):
        n = s.nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = mode
        for k, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, n.inputs[k])
            else: n.inputs[k].default_value = v if k == 0 else ((*v, 1) if len(v) == 3 else v)
        return n.outputs[2]


def surface_mat(name, col, rough, metal=0.0, var=0.16, wear=(0.35, 0.33, 0.31), wearamt=0.5, grime=0.5, bump=0.12, coat=0.0, streak=True, dikis=0.0, rvar=0.06):
    """Boyalı/seramik panel: panel başına ton farkı, is ve akıntı izi, aşınmış kenar, ince pürüz."""
    m, nt = nodes(name); N = NT(nt); tc = N("ShaderNodeTexCoord").outputs["Object"]
    tone = N("ShaderNodeAttribute", attribute_name="tone").outputs["Fac"]; edge = N("ShaderNodeAttribute", attribute_name="edge").outputs["Fac"]
    fine = N("ShaderNodeTexNoise", {"Vector": tc, "Scale": 24.0, "Detail": 3.0, "Roughness": 0.65}).outputs["Fac"]
    k = N.math("ADD", 1 - var / 2, N.math("MULTIPLY", tone, var))
    g0 = N("ShaderNodeAttribute", attribute_name="grime").outputs["Fac"]; g = N.math("MULTIPLY", N.math("MULTIPLY", g0, N.math("ADD", .55, N.math("MULTIPLY", fine, .9))), grime, clamp=True)
    c = N.mix(g, col, tuple(x * 0.42 for x in (col[0], col[1] * .95, col[2] * .88)))
    ew = N.math("MULTIPLY", edge, N.math("MULTIPLY", N.math("SUBTRACT", N.math("ADD", fine, N.math("MULTIPLY", g0, .25)), 0.47, clamp=True), 5.0, clamp=True), clamp=True)
    c = N.mix(N.math("MULTIPLY", ew, wearamt), c, wear)
    cv = N("ShaderNodeCombineColor", {"Red": k, "Green": k, "Blue": k}).outputs[0]; c = N.mix(1.0, c, cv, "MULTIPLY")
    r = N.math("ADD", N.math("ADD", rough - 0.10, N.math("MULTIPLY", fine, 0.12)), N.math("ADD", N.math("MULTIPLY", g, 0.18), N.math("MULTIPLY", tone, rvar)), clamp=True)
    bp = N("ShaderNodeBump", {"Strength": bump, "Distance": 0.01, "Height": fine})
    if dikis > 0:   # kapitone: 7,5 cm aralıklı dikişler, araları hafif kabarık
        sp = N("ShaderNodeSeparateXYZ", {"Vector": tc}); ac = N.math("MULTIPLY", N.math("ARCTAN2", N.math("ADD", sp.outputs[2], -.12), sp.outputs[1]), 1.95)
        d = lambda q: N.math("POWER", N.math("ABSOLUTE", N.math("SINE", N.math("MULTIPLY", q, math.pi / .075))), .42)
        hq = N.math("ADD", N.math("MULTIPLY", d(sp.outputs[0]), d(ac)), N.math("MULTIPLY", fine, .55))
        bp = N("ShaderNodeBump", {"Strength": dikis, "Distance": 0.012, "Height": hq, "Normal": bp.outputs[0]})
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": c, "Roughness": r, "Metallic": metal, "Normal": bp.outputs[0], "Coat Weight": coat, "Coat Roughness": 0.12})
    nt.links.new(b.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


def make_mats():
    M = {}
    M["beyaz"] = surface_mat("Seramik beyaz", (0.70, 0.685, 0.65), 0.40, var=0.17, wear=(0.34, 0.33, 0.31), wearamt=.45, grime=0.50, bump=.06, rvar=.20)
    M["yorgan"] = surface_mat("Isı battaniyesi", (0.68, 0.665, 0.63), 0.62, var=0.13, wear=(0.42, 0.40, 0.38), wearamt=.3, grime=0.55, bump=.05, dikis=.55, rvar=.10)
    M["gri"] = surface_mat("Kompozit gri", (0.20, 0.205, 0.215), 0.42, var=0.30, wear=(0.42, 0.41, 0.40), grime=0.4)
    M["siyah"] = surface_mat("Isı karosu", (0.022, 0.022, 0.025), 0.50, var=0.55, wear=(0.13, 0.12, 0.115), wearamt=0.6, grime=0.25, bump=0.25)
    M["alt"] = surface_mat("Alt yapı", (0.035, 0.035, 0.038), 0.55, metal=0.6, var=0.2, grime=0.2)
    M["kizil"] = surface_mat("Kızıl şerit", (0.42, 0.018, 0.012), 0.40, var=0.14, wear=(0.55, 0.52, 0.50), wearamt=0.75, grime=0.45, coat=0.15)
    M["bayrak_al"] = surface_mat("Bayrak al", (0.62, 0.008, 0.014), 0.42, var=0.0, grime=0.25); M["bayrak_ak"] = surface_mat("Bayrak ak", (0.78, 0.77, 0.74), 0.42, var=0.0, grime=0.2)
    M["metal"] = surface_mat("Titanyum", (0.42, 0.40, 0.38), 0.36, metal=1.0, var=0.2, wear=(0.7, 0.68, 0.65), grime=0.45)
    M["cerceve"] = surface_mat("Pencere çerçevesi", (0.055, 0.056, 0.060), 0.34, metal=.85, var=0.1, wear=(0.42, 0.40, 0.37), wearamt=.6, grime=0.35, bump=.05)
    # altın folyo
    m, nt = nodes("Altın folyo"); N = NT(nt); tc = N("ShaderNodeTexCoord").outputs["Object"]
    v = N("ShaderNodeTexVoronoi", {"Vector": tc, "Scale": 9.0}, feature="F1").outputs["Distance"]; q = N("ShaderNodeTexNoise", {"Vector": tc, "Scale": 14.0, "Detail": 4.0}).outputs["Fac"]
    bp = N("ShaderNodeBump", {"Strength": 0.85, "Distance": 0.05, "Height": N.math("ADD", v, N.math("MULTIPLY", q, .7))})
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": (0.85, 0.50, 0.16, 1), "Metallic": 1.0, "Roughness": 0.20, "Normal": bp.outputs[0]}); nt.links.new(b.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); M["altin"] = m
    # motor çanı: boğaza doğru ısınma renkleri
    m, nt = nodes("Motor çanı"); N = NT(nt); t = N("ShaderNodeAttribute", attribute_name="tone").outputs["Fac"]
    c = N.ramp(t, [(0.0, (0.30, 0.27, 0.25)), (0.35, (0.34, 0.22, 0.13)), (0.6, (0.20, 0.13, 0.22)), (0.85, (0.10, 0.12, 0.20)), (1.0, (0.05, 0.05, 0.06))])
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": c, "Metallic": 1.0, "Roughness": 0.30}); nt.links.new(b.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); M["can"] = m
    # cam: Fresnel yansıması + hafif füme geçirgenlik
    m, nt = nodes("Kokpit camı"); N = NT(nt); fr = N("ShaderNodeFresnel", {"IOR": 1.62}).outputs[0]
    g = N("ShaderNodeBsdfGlossy", {"Color": (1, 1, 1, 1), "Roughness": 0.012}); t = N("ShaderNodeBsdfTransparent", {"Color": (0.62, 0.66, 0.68, 1)})
    x = N("ShaderNodeMixShader", {0: N.math("MINIMUM", N.math("MULTIPLY", fr, 1.25), 1.0)}); nt.links.new(t.outputs[0], x.inputs[1]); nt.links.new(g.outputs[0], x.inputs[2]); tc = N("ShaderNodeTexCoord").outputs["Object"]; q1 = N("ShaderNodeTexNoise", {"Vector": tc, "Scale": 5.0, "Detail": 5.0, "Roughness": .7}).outputs["Fac"]; q2 = N("ShaderNodeTexNoise", {"Vector": tc, "Scale": 60.0, "Detail": 2.0}).outputs["Fac"]
    y = N("ShaderNodeMixShader", {0: N.math("MULTIPLY", N.math("MULTIPLY", N.math("SUBTRACT", q1, .42, clamp=True), q2), .22)}); nt.links.new(x.outputs[0], y.inputs[1]); nt.links.new(N("ShaderNodeBsdfDiffuse", {"Color": (.8, .78, .74, 1)}).outputs[0], y.inputs[2]); nt.links.new(y.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); M["cam"] = m
    for nm, col, ro, me_ in (("kabin_ic", (0.05, 0.052, 0.058), .6, 0.), ("giysi", (0.50, 0.47, 0.42), .7, 0.), ("kask", (0.80, 0.79, 0.76), .25, 0.), ("vizor", (0.02, 0.016, 0.010), .06, .9)):
        m, nt = nodes(nm); N = NT(nt); b = N("ShaderNodeBsdfPrincipled", {"Base Color": (*col, 1), "Roughness": ro, "Metallic": me_}); nt.links.new(b.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); M[nm] = m
    for nm, col, st in (("ekran_mavi", (0.25, 0.75, 1.0), 2.6), ("ekran_kehribar", (1.0, 0.50, 0.12), 2.8), ("ekran_yesil", (0.25, 1.0, 0.45), 1.8), ("ekran_kizil", (1.0, 0.08, 0.04), 2.6)):
        m, nt = nodes(nm); N = NT(nt); e = N("ShaderNodeEmission", {"Color": (*col, 1), "Strength": st}); nt.links.new(e.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); M[nm] = m
    # alev: kabuğun ortasından bakınca kalın, kenarında ince (hacim gibi), kuyruğa doğru söner
    m, nt = nodes("Alev"); N = NT(nt); ax = N("ShaderNodeAttribute", attribute_name="tone").outputs["Fac"]; st = N("ShaderNodeAttribute", attribute_name="edge").outputs["Fac"]; tc = N("ShaderNodeTexCoord").outputs["Object"]
    fc = N.math("SUBTRACT", 1.0, N("ShaderNodeLayerWeight", {"Blend": 0.5}).outputs["Facing"]); nz = N("ShaderNodeTexNoise", {"Vector": N("ShaderNodeMapping", {"Vector": tc, "Scale": (.5, 3, 3)}).outputs[0], "Scale": 1.2, "Detail": 3.0}).outputs["Fac"]
    k = N.math("MULTIPLY", N.math("POWER", fc, 2.2), N.math("MULTIPLY", N.math("POWER", N.math("SUBTRACT", 1.0, ax), 2.0), N.math("MULTIPLY", N.math("ADD", .5, nz), st)))
    pw = N("ShaderNodeValue"); pw.name = "Güç"; pw.outputs[0].default_value = 5.0
    c = N.ramp(ax, [(0.0, (0.62, 0.80, 1.0)), (0.35, (0.30, 0.52, 1.0)), (1.0, (0.30, 0.25, 1.0))])
    e = N("ShaderNodeEmission", {"Color": c, "Strength": N.math("MULTIPLY", k, pw.outputs[0])}); t = N("ShaderNodeBsdfTransparent"); ad = N("ShaderNodeAddShader"); nt.links.new(e.outputs[0], ad.inputs[0]); nt.links.new(t.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); M["alev"] = m
    # radyatör: ince kanatçıklar, ısıyla donuk kızıl
    m, nt = nodes("Radyatör"); N = NT(nt); tc = N("ShaderNodeTexCoord").outputs["Object"]
    w = N("ShaderNodeTexWave", {"Vector": tc, "Scale": 3.2, "Distortion": 0.0}, wave_type="BANDS", bands_direction="X").outputs["Fac"]
    bp = N("ShaderNodeBump", {"Strength": 0.5, "Distance": 0.02, "Height": w})
    b = N("ShaderNodeBsdfPrincipled", {"Base Color": (0.045, 0.045, 0.05, 1), "Metallic": 0.7, "Roughness": 0.38, "Normal": bp.outputs[0], "Emission Color": (1.0, 0.10, 0.02, 1), "Emission Strength": 0.02}); nt.links.new(b.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); M["radyator"] = m
    for nm, col, st in (("isik_kirmizi", (1, 0.03, 0.02), 40), ("isik_yesil", (0.05, 1, 0.25), 25), ("isik_beyaz", (1, 0.97, 0.92), 0.0), ("motor_isik", (0.50, 0.72, 1.0), 22.0)):
        m, nt = nodes(nm); N = NT(nt); e = N("ShaderNodeEmission", {"Color": (*col, 1), "Strength": st}); e.name = "E"; nt.links.new(e.outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); M[nm] = m
    return M


# ---- gövde ----------------------------------------------------------------------
X0, X1 = -9.8, 12.0
def fuselage():
    xs = [-9.8, -8.6, -6.0, -1.0, 4.0, 6.6, 8.0, 9.2, 10.4, 11.3, 11.8, 12.0]
    W = pchip(xs, [1.62, 1.95, 2.12, 2.12, 2.02, 1.88, 1.66, 1.38, 1.02, 0.62, 0.32, 0.12])
    T = pchip(xs, [1.45, 1.72, 1.90, 1.95, 1.95, 1.92, 1.62, 1.08, 0.60, 0.26, 0.06, -0.06])
    B = pchip(xs, [-0.70, -0.92, -1.05, -1.08, -1.08, -1.05, -1.00, -0.92, -0.78, -0.58, -0.40, -0.28])
    nu, nv = 440, 360; U = np.linspace(0, 1, nu); P = np.zeros((nu, nv, 3))
    for i, u in enumerate(U):
        x = X0 + (X1 - X0) * u; w, t, b = W(x), T(x), B(x); zc = b + (t - b) * 0.40
        th = np.linspace(-np.pi / 2, np.pi / 2, 1400); nt_, nb = 2.35, 3.6
        n = np.where(th > 0, nt_, nb); c, s = np.cos(th), np.sin(th)
        y = -w * np.abs(c) ** (2 / n); z = zc + np.where(th > 0, (t - zc), (zc - b)) * np.sign(s) * np.abs(s) ** (2 / n)
        d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(y), np.diff(z)))]); q = np.linspace(0, d[-1], nv); P[i, :, 0] = x; P[i, :, 1] = np.interp(q, d, y); P[i, :, 2] = np.interp(q, d, z)
    return Surf(P)   # sağ yarı: v=0 karın, v=1 sırt


def ux(x): return (x - X0) / (X1 - X0)


def wing(top):
    """Orak kanat: yelkovan kuşu gibi dirsekte yükselip uçta alçalır."""
    nu, nv = 160, 220; P = np.zeros((nu, nv, 3)); y0, y1 = 1.55, 10.0
    le = pchip([0, .10, .25, .5, .75, .92, 1.0], [6.3, 3.6, 1.7, -0.9, -4.2, -7.3, -9.6]); te = pchip([0, .12, .3, .55, .8, .95, 1.0], [-8.0, -7.4, -6.4, -6.3, -7.7, -9.3, -10.1])
    dz = pchip([0, .2, .45, .7, 1.0], [-0.42, -0.18, 0.12, 0.02, -0.75]); tk = pchip([0, .15, .5, 1], [0.62, 0.40, 0.24, 0.07])
    for j, s in enumerate(np.linspace(0, 1, nv)):
        c = np.linspace(0, 1, nu); x = te(s) + (le(s) - te(s)) * c; q = 1 - c
        prof = 2.6 * (0.2969 * np.sqrt(q) - 0.126 * q - 0.3516 * q**2 + 0.2843 * q**3 - 0.1036 * q**4)
        P[:, j, 0] = x; P[:, j, 1] = -(y0 + (y1 - y0) * s); P[:, j, 2] = dz(s) + tk(s) * prof * (0.62 if top else -0.38)
    return Surf(P, flip=top)


def build(coll_name="Yelkovan"):
    coll = bpy.data.collections.new(coll_name); bpy.context.scene.collection.children.link(coll)
    MT = make_mats(); names = list(MT); ID = {n: i for i, n in enumerate(names)}; mats = [MT[n] for n in names]; rng = random.Random(7)
    root = bpy.data.objects.new("Yelkovan", None); root.empty_display_size = 3; coll.objects.link(root)
    F = fuselage(); H = Mesh()
    # iç gövde
    tile = 0.355                                                     # karın karolarının bittiği v
    # pencereler: (x0, x1, v0, v1)
    WIN = [(8.02, 9.05, .845, .995), (7.86, 8.88, .700, .835), (7.45, 8.42, .570, .690), (6.55, 7.25, .585, .665)]
    def in_win(r): return any(r[0] < ux(b) - 1e-4 and r[1] > ux(a) + 1e-4 and r[2] < d - 1e-4 and r[3] > c + 1e-4 for a, b, c, d in WIN)
    fr = .075; INN = []
    for x0, x1, v0, v1 in WIN:
        mu, mv = F.metric((ux(x0) + ux(x1)) / 2, (v0 + v1) / 2); INN.append((ux(x0) + fr / mu, ux(x1) - fr / mu, v0 + fr / mv, v1 - fr / mv))
    def shell(off, mat, ur, vr, nu, nv, flip):
        U = np.unique(np.concatenate([np.linspace(*ur, nu)] + [np.array(q[:2]) for q in INN])); V = np.unique(np.concatenate([np.linspace(*vr, nv)] + [np.array(q[2:]) for q in INN]))
        U = U[(U >= ur[0]) & (U <= ur[1])]; V = V[(V >= vr[0]) & (V <= vr[1])]; A, B = np.meshgrid(U, V, indexing="ij"); p = (F.pos(A, B) + F.nor(A, B) * off).reshape(-1, 3); ix = np.arange(A.size).reshape(A.shape); f = []
        for i in range(len(U) - 1):
            for j in range(len(V) - 1):
                cu, cv = (U[i] + U[i + 1]) / 2, (V[j] + V[j + 1]) / 2
                if any(q[0] < cu < q[1] and q[2] < cv < q[3] for q in INN): continue
                f.append((ix[i, j], ix[i + 1, j], ix[i + 1, j + 1], ix[i, j + 1]))
        if flip: f = [q[::-1] for q in f]
        H.add(p, f, mat); H.add(p * [1, -1, 1], [q[::-1] for q in f], mat)
    shell(0.0, ID["alt"], (0, 1), (0, 1), 160, 90, False); shell(-.10, ID["kabin_ic"], (ux(5.9), ux(9.9)), (.42, 1.0), 40, 40, True)
    # kabin: gösterge paneli, koltuklar, iki pilot
    box(H, (6.0, 0, .52), (.06, 2.7, 1.9), ID["kabin_ic"]); box(H, (7.45, 0, -.25), (2.9, 2.5, .06), ID["kabin_ic"]); box(H, (9.02, 0, .10), (.55, 2.0, .62), ID["kabin_ic"], np.array(Matrix.Rotation(-.35, 3, "Y")), .04); box(H, (8.0, 0, .02), (1.5, .30, .50), ID["kabin_ic"], None, .03)
    for i in range(9):
        for j in range(3):
            if rng.random() < .85: box(H, (8.735 + .10 * j, -.86 + .215 * i, .16 + .105 * j), (.012, rng.uniform(.10, .19), .075), ID[rng.choice(["ekran_mavi", "ekran_mavi", "ekran_kehribar", "ekran_yesil"])], np.array(Matrix.Rotation(-.75, 3, "Y")), .004)
    for i in range(8): box(H, (7.45 + .15 * i, rng.choice([-.07, .07]), .275), (.06, .05, .006), ID[rng.choice(["ekran_kehribar", "ekran_mavi", "ekran_kizil", "ekran_yesil"])], None, .002)
    for i in range(16): box(H, (6.9 + .10 * i, rng.uniform(-.35, .35), float(F.pos(ux(6.9 + .1 * i), 1.0)[2]) - .20 - .10 * max(0, i - 8)), (.03, .03, .008), ID[rng.choice(["ekran_kehribar", "ekran_kizil", "ekran_yesil"])], None, .002)
    for s_ in (-1, 1):
        y = .60 * s_; box(H, (7.28, y, .32), (.16, .56, 1.15), ID["kabin_ic"], np.array(Matrix.Rotation(-.12, 3, "Y")), .06); box(H, (7.62, y, -.10), (.62, .54, .14), ID["kabin_ic"], None, .05)
        box(H, (7.52, y, .26), (.30, .46, .58), ID["giysi"], np.array(Matrix.Rotation(-.10, 3, "Y")), .10)
        for t_ in (-1, 1): tube(H, [(7.55, y + .25 * t_, .46), (7.72, y + .30 * t_, .22), (7.98, y + .20 * t_, .22), (8.12, y + .14 * t_, .26)], .062, ID["giysi"], 10); tube(H, [(7.58, y + .13 * t_, .02), (8.02, y + .14 * t_, .06), (8.22, y + .13 * t_, -.20)], .085, ID["giysi"], 10)
        a_ = np.linspace(0, np.pi, 18); T_ = Matrix.Translation((7.56, y, .74)) @ Matrix.Rotation(-math.pi / 2, 4, "Y"); revolve(H, [(-.175 * math.cos(t), max(1e-4, .165 * math.sin(t))) for t in a_], ID["kask"], T_, 32)
        revolve(H, [(-.13, .175), (-.10, .19), (-.06, .175)], ID["kask"], T_, 32)
        T_ = Matrix.Translation((7.575, y, .745)); a_ = np.linspace(0, 1.05, 12); revolve(H, [(.178 * math.cos(t), max(1e-4, .172 * math.sin(t))) for t in a_[::-1]], ID["vizor"], T_, 32)
    # karın: küçük ısı karoları
    nx = 74
    for i in range(nx):
        u0, u1 = i / nx, (i + 1) / nx; lim = tile + (0.17 * max(0, (u0 - ux(9.4)) / (1 - ux(9.4))) if u0 > ux(9.4) else 0)
        L = F.metric((u0 + u1) / 2, .2)[1] * lim; nv = max(3, int(L / 0.30))
        for j in range(nv):
            sh = 0.0
            plate(H, F, (u0, u1, lim * j / nv, lim * (j + 1) / nv), ID["siyah"], gap=.0032, h=.028 + rng.uniform(-.002, .002), bev=.0035, tone=rng.random(), step=.4, mirror=True)
    # yanlar ve sırt
    bands = [(tile, tile + .030, "kizil"), (tile + .030, .56, "beyaz"), (.56, .84, "beyaz"), (.84, 1.0, "beyaz")]
    frames = [X0, -8.7, -6.9, -4.6, -2.3, 0, 2.2, 4.2, 5.9, 6.5, 7.35, 7.80, 8.0, 9.1, 9.9, 10.8, 11.6, X1]
    for a, b in zip(frames[:-1], frames[1:]):
        for v0, v1, mt in bands:
            u0, u1 = ux(a), ux(b)
            if v0 >= tile and u0 >= ux(9.3): v0 = max(v0, tile + 0.17 * (u1 - ux(9.4)) / (1 - ux(9.4)))
            if v1 <= v0 + .004: continue
            if mt == "kizil":
                for k in range(2): plate(H, F, (u0 + (u1 - u0) * k / 2, u0 + (u1 - u0) * (k + 1) / 2, v0, v1), ID[mt], gap=.0035, h=.033, bev=.0045, tone=rng.random(), mirror=True)
                continue
            for r in split((u0, u1, v0, v1), F, 1.9 if a < 5.9 else 1.1, 0.62 if a < 5.9 else .36, rng, .42):
                if a >= 6.5 and b <= 9.11 and in_win(r): continue
                m = mt; q = rng.random()
                if q < .045 and a < 6: m = "gri"
                elif q < .06 and a < 6: m = "metal"
                if b > 11.5: m = "siyah"
                if v0 >= .84 and -6.9 <= a < 4.2: m = "gri" if q < .55 else "beyaz"
                if m == "beyaz" and b <= 9.95 and v0 >= .56 and rng.random() < .62: m = "yorgan"
                hh = rng.choice([.028, .030, .030, .033]); plate(H, F, r, ID[m], gap=rng.choice([.0025, .0032, .0045]), h=hh, bev=.0042, tone=rng.random(), mirror=True)
                if a >= 2.2 and b <= 11.6 and m != "yorgan": rivets(H, F, r, hh, ID["metal"], rad=.0055)
    # pencereler: kalın çerçeve + içeride cam
    for x0, x1, v0, v1 in WIN:
        r = (ux(x0), ux(x1), v0, v1); mu, mv = F.metric((r[0] + r[1]) / 2, (v0 + v1) / 2); fr = .075
        inner = (r[0] + fr / mu, r[1] - fr / mu, v0 + fr / mv, v1 - fr / mv)
        for q in ((r[0], r[1], v0, inner[2]), (r[0], r[1], inner[3], v1), (r[0], inner[0], inner[2], inner[3]), (inner[1], r[1], inner[2], inner[3])): plate(H, F, q, ID["cerceve"], gap=.0008, h=.043, bev=.0055, tone=.12, mirror=True, step=.1)
        cu_, cv_ = [], []; a0, a1, b0, b1 = r[0] + fr * .5 / mu, r[1] - fr * .5 / mu, v0 + fr * .5 / mv, v1 - fr * .5 / mv; nu_, nv_ = max(2, int((a1 - a0) * mu / .105)), max(2, int((b1 - b0) * mv / .105))
        for q in np.linspace(a0, a1, nu_ + 1): cu_ += [q, q]; cv_ += [b0, b1]
        for q in np.linspace(b0, b1, nv_ + 1)[1:-1]: cu_ += [a0, a1]; cv_ += [q, q]
        civata(H, F, cu_, cv_, .043, ID["metal"])
        plate(H, F, inner, ID["cam"], gap=.0, h=.012, bev=.002, tone=.5, mirror=True, step=.06)
    # kanatlar
    for top in (True, False):
        S = wing(top); v, f = grid(S, 50, 80); f = f if not top else [q[::-1] for q in f]; H.add(v, f, ID["alt"]); H.add(v * [1, -1, 1], [q[::-1] for q in f], ID["alt"])
        def pl(r, m, **k):
            n0 = len(H.f); plate(H, S, r, ID[m], mirror=True, **k)
            if top: H.f[n0:] = [q[::-1] for q in H.f[n0:]]
        ns = 26
        for j in range(ns):
            a, b = j / ns, (j + 1) / ns
            pl((.90, .995, a, b), "kizil" if top and j % 13 in (5, 6) else "siyah", gap=.006, h=.020, tone=rng.random(), step=.10)      # hücum kenarı karoları
            pl((.015, .10, a, b), "gri", gap=.007, h=.016, tone=rng.random(), step=.2)
        if top:
            for a, b in ((.03, .20), (.20, .40), (.40, .60), (.60, .80), (.80, .985)):
                if a in (.20, .40): # radyatör yüzeyleri
                    pl((.10, .16, a, b), "beyaz", tone=.4); pl((.84, .90, a, b), "beyaz", tone=.6)
                    for k in range(5): pl((.16 + .136 * k, .16 + .136 * (k + 1), a, b), "radyator", gap=.010, h=.018, bev=.006, tone=rng.random(), step=.15)
                    continue
                for r in split((.10, .90, a, b), S, 1.7, .6, rng, .4): pl(r, "beyaz" if rng.random() > .12 else "gri", gap=.007, h=.020, tone=rng.random())
        else:
            for i in range(14):
                for j in range(24): pl((.10 + .8 * i / 14, .10 + .8 * (i + 1) / 14, j / 24, (j + 1) / 24), "siyah", gap=.006, h=.018, bev=.005, tone=rng.random(), step=.4)
    # kanat ucu gövdecikleri
    for s in (-1, 1):
        T = Matrix.Translation((-9.2, s * 10.02, -.76)); revolve(H, [(1.55, .004), (1.45, .05), (1.1, .115), (.3, .15), (-.7, .14), (-1.1, .10), (-1.12, .0)], ID["gri"], T, 28, .4)
        revolve(H, [(1.02, .121), (1.0, .128), (.90, .134), (.88, .13)], ID["kizil"], T, 28, .5)
    # kuyruk: iki eğik radyatör yüzgeci
    for s in (-1, 1):
        for face in (1, -1):
            nu, nv = 40, 40; P = np.zeros((nu, nv, 3))
            for j, q in enumerate(np.linspace(0, 1, nv)):
                x0, x1 = -9.9 - 1.0 * q, -5.6 - 3.3 * q
                for i, c in enumerate(np.linspace(0, 1, nu)): P[i, j] = (x0 + (x1 - x0) * c, 1.15 + 1.45 * q, 1.35 + 2.55 * q)
            n = np.array([0, 2.55, -1.45]) / math.hypot(2.55, 1.45); th = (.075 * np.sin(np.linspace(0, 1, nu) * np.pi) ** .6)[:, None, None] * np.linspace(1, .45, nv)[None, :, None]; P = P + n * th * face; P[..., 1] *= s
            S = Surf(P); want = n * face * np.array([1, s, 1]); fl = float(np.dot(S.N[20, 20], want)) < 0; S.N = -S.N if fl else S.N
            n0 = len(H.f); v, f = grid(S, 20, 20); H.add(v, f, ID["alt"])
            for a, b, m in ((.0, .10, "gri"), (.10, .30, "radyator"), (.30, .50, "radyator"), (.50, .70, "radyator"), (.70, .88, "beyaz"), (.88, 1.0, "siyah")):
                for k in range(3): plate(H, S, (a, b, k / 3, (k + 1) / 3), ID["kizil" if (m == "beyaz" and k == 2) else m], gap=.007, h=.014, bev=.005, tone=rng.random(), step=.2)
            if fl: H.f[n0:] = [q[::-1] for q in H.f[n0:]]
    # burun bomu: saat ibresi
    revolve(H, [(11.7, .16), (12.05, .15), (12.1, .10), (12.9, .078), (12.92, .10), (13.02, .10), (13.04, .070), (14.9, .055), (14.92, .078), (15.0, .078), (15.02, .045), (17.2, .026), (17.22, .05), (17.42, .05), (17.44, .02), (18.1, .006)], ID["metal"], Matrix.Translation((0, 0, -.16)), 24, .5)
    revolve(H, [(13.4, .068), (13.41, .073), (13.9, .070), (13.91, .064)], ID["kizil"], Matrix.Translation((0, 0, -.16)), 24, .5)
    # motor bölmesi
    end = F.pos(np.zeros(60), np.linspace(0, 1, 60)); ring = np.concatenate([end, (end * [1, -1, 1])[-2:0:-1]]); k = len(ring); c = ring.mean(0)
    pr = [(0, 1.0), (-.18, .985), (-.20, .93), (.10, .90), (.12, .0)]; V = np.concatenate([(ring - c) * [1, s, s] + c + [d, 0, 0] for d, s in pr])
    H.add(V, [(i * k + (j + 1) % k, i * k + j, (i + 1) * k + j, (i + 1) * k + (j + 1) % k) for i in range(len(pr) - 1) for j in range(k)], ID["gri"], .3)
    ENG = [(0, .98, .56), (-.86, .02, .60), (.86, .02, .60)]
    for y, z, r in ENG:
        T = Matrix.Translation((-9.75, y, z)); L = 1.55 * r / .6
        q = np.linspace(0, 1, 26); rad = r * (.30 + .70 * np.sin(q * np.pi / 2 * .96) ** .82); prof = [(-.25 - L * a, b) for a, b in zip(q, rad)]
        a = np.linspace(0, 2 * np.pi, 72, endpoint=False)
        def bell(sc, inn):
            P = np.array([[x, R * sc * math.cos(t), R * sc * math.sin(t)] for x, R in prof for t in a]) + [-9.75, y, z]; n = len(prof)
            f = [(i * 72 + j, i * 72 + (j + 1) % 72, (i + 1) * 72 + (j + 1) % 72, (i + 1) * 72 + j) for i in range(n - 1) for j in range(72)]
            H.add(P, f if not inn else [g[::-1] for g in f], ID["can"], np.repeat(1 - q, 72) if inn else np.repeat(.55 * (1 - q), 72))
        bell(1.0, False); bell(.955, True)
        x, R = prof[-1]; revolve(H, [(x, R * .955), (x - .012, R * .985), (x, R * 1.02), (x + .05, R * 1.025), (x + .06, R)], ID["metal"], T, 72, .7)
        for g in (.12, .26, .42, .60, .80):
            i = int(g * 25); x, R = prof[i]; revolve(H, [(x + .022, R * 1.002), (x + .018, R * 1.035), (x - .018, R * 1.035), (x - .022, R * 1.002)], ID["metal"], T, 72, .5)
        revolve(H, [(.25, r * .62), (.05, r * .62), (.0, r * .52), (-.12, r * .50), (-.14, r * .40), (-.26, r * .34)], ID["metal"], T, 40, .4)
        for t in np.linspace(0, 2 * np.pi, 9)[:-1]:    # soğutma boruları
            P = [np.array([-9.75 + x + .0, y + math.cos(t + b * .35) * rr, z + math.sin(t + b * .35) * rr]) for x, rr, b in [(.02, r * .60, 0), (-.18, r * .56, .2), (-.34, r * .50, .5), (-.50, r * .60, .9), (prof[9][0], prof[9][1] * 1.03, 1.2)]]; tube(H, P, .018, ID["metal"], 8, .6)
    for i in range(70):    # motor bölmesindeki ekipman
        y, z = rng.uniform(-1.35, 1.35), rng.uniform(-.5, 1.25)
        if any(math.hypot(y - a, z - b) < c * .66 for a, b, c in ENG): continue
        s = (rng.uniform(.05, .22), rng.uniform(.06, .26), rng.uniform(.06, .22)); box(H, (-9.70 - s[0] / 2 + .05, y, z), s, ID[rng.choice(["metal", "gri", "alt", "altin", "gri"])], tone=rng.random())
    for i in range(22):
        y, z = rng.uniform(-1.2, 1.2), rng.uniform(-.45, 1.2); y2, z2 = y + rng.uniform(-.7, .7), z + rng.uniform(-.5, .5)
        tube(H, [(-9.66, y, z), (-9.80, y, z), (-9.84, (y + y2) / 2, (z + z2) / 2), (-9.80, y2, z2), (-9.66, y2, z2)], rng.uniform(.012, .028), ID[rng.choice(["metal", "alt", "kizil"])], 8, rng.random())
    # sırt ekipmanı: açık bakım kanalı, folyolu depolar, anten, kenetlenme halkası
    for i, x in enumerate(np.linspace(-6.3, 3.6, 12)):
        z = float(F.pos(ux(x), 1.0)[2]); w = .30
        box(H, (x, 0, z + .045), (.70, w * 2, .09), ID["gri"], tone=rng.random())
        for s in (-1, 1):
            if rng.random() < .75: box(H, (x + rng.uniform(-.2, .2), s * rng.uniform(.08, .2), z + .11), (rng.uniform(.12, .42), rng.uniform(.06, .16), rng.uniform(.05, .12)), ID[rng.choice(["metal", "altin", "alt", "beyaz"])], tone=rng.random())
    for s in (-1, 1):
        X = np.linspace(-7.2, 4.4, 60); P = [(x, s * .40, float(F.pos(ux(x), .985)[2]) + .055) for x in X]; tube(H, P, .032, ID["metal"], 10, .6)
        P = [(x, s * .49, float(F.pos(ux(x), .975)[2]) + .045) for x in X]; tube(H, P, .020, ID["alt"], 8, .3)
        for x in X[::4]: box(H, (x, s * .44, float(F.pos(ux(x), .98)[2]) + .05), (.05, .20, .10), ID["metal"], tone=rng.random())
    for x, r in ((-7.55, .34), (-6.85, .34)):
        for s in (-1, 1):
            z = float(F.pos(ux(x), .93)[2]); a = np.linspace(0, np.pi, 14); T = Matrix.Translation((x, s * .85, z + .04)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
            revolve(H, [(-r * math.cos(t) * .7, max(1e-3, r * math.sin(t))) for t in a], ID["altin"], T, 32, .5)
    z = float(F.pos(ux(5.2), 1.0)[2]); T = Matrix.Translation((5.2, 0, z - .06)) @ Matrix.Rotation(-math.pi / 2, 4, "Y")
    revolve(H, [(0, .74), (.10, .74), (.13, .71), (.14, .62), (.22, .60), (.24, .57), (.24, .50), (.16, .48), (.10, .46), (.10, .0)], ID["metal"], T, 64, .5)
    revolve(H, [(.105, .44), (.13, .43), (.135, .0)], ID["gri"], T, 48, .6)
    for t in np.linspace(0, 2 * np.pi, 13)[:-1]: box(H, (5.2 + .66 * math.cos(t), .66 * math.sin(t), z + .09), (.08, .08, .05), ID["kizil" if int(round(t / (math.pi / 6))) % 3 == 0 else "gri"], np.array(Matrix.Rotation(t, 3, "Z")))
    # yönelim iticileri
    for x, v in ((10.0, .62), (10.0, .80), (-8.0, .60), (-8.0, .78)):
        for s in (-1, 1):
            p = F.pos(ux(x), v) * [1, s, 1]; n = F.nor(ux(x), v) * [1, s, 1]; n = n / np.linalg.norm(n); Q = Vector(n).to_track_quat("X", "Z").to_matrix(); box(H, p + n * .03, (.09, .52, .34), ID["gri"], np.array(Q), .02, .2)
            for a, b in ((-.13, -.07), (.13, -.07), (0, .08)):
                T = Matrix.Translation(p + n * .10 + np.array(Q) @ np.array([0, a, b])) @ Q.to_4x4(); revolve(H, [(-.04, .03), (.03, .045), (.065, .062), (.065, .055), (.0, .02), (-.03, .0)], ID["can"], T, 20, .3)
    # çanak anten
    T = Matrix.Translation((2.4, 1.05, float(F.pos(ux(2.4), .86)[2]) + .62)) @ Matrix.Rotation(-1.05, 4, "Y") @ Matrix.Rotation(.35, 4, "Z"); q = np.linspace(0, 1, 12)
    revolve(H, [(.26 * a * a, .62 * a + 1e-3) for a in q] + [(.26, .635)] + [(.26 * a * a - .02, .62 * a + 1e-3) for a in q[::-1]], ID["beyaz"], T, 48, .8); revolve(H, [(0, .02), (.34, .016), (.35, .05), (.42, .05), (.43, 0)], ID["metal"], T, 16, .5)
    tube(H, [(2.4, .95, float(F.pos(ux(2.4), .88)[2]) - .1), (2.42, 1.02, float(F.pos(ux(2.4), .86)[2]) + .35), (2.4, 1.05, float(F.pos(ux(2.4), .86)[2]) + .60)], .04, ID["metal"], 12)
    # tutunma rayları
    for s in (-1, 1):
        for x0, x1, v in ((3.0, 5.4, .66), (-5.5, -3.2, .70), (-1.6, .6, .62)):
            X = np.linspace(x0, x1, 12); p = np.array([F.pos(ux(x), v) + F.nor(ux(x), v) * .11 for x in X]) * [1, s, 1]; tube(H, p, .014, ID["metal"], 8, .8)
            for x in X[::3]: a = F.pos(ux(x), v) * [1, s, 1]; b = (F.pos(ux(x), v) + F.nor(ux(x), v) * .11) * [1, s, 1]; tube(H, [a, (a + b) / 2, b], .012, ID["metal"], 6, .8)
    hull = H.build("Gövde", mats, coll); hull.parent = root
    # gövde yazıları ve bayrak
    fonts = [p for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",) if __import__("os").path.exists(p)]
    vs = np.linspace(tile, .97, 500)
    def wrap(co, s, h0, h1):
        ay = np.abs(co[:, 1]); front = ay > ay.min() + 1e-5
        for i, c in enumerate(co):
            p = F.pos(np.full(500, ux(c[0])), vs); j = int(np.argmin(np.abs(p[:, 2] - c[2]))); q = p[j] + F.nor(ux(c[0]), vs[j]) * (h1 if front[i] else h0); co[i] = (c[0], q[1] * (1 if s < 0 else -1), c[2])
        return co
    def put(me, mat, name):
        me.materials.clear(); me.materials.append(MT[mat]); me.update(); n = len(me.vertices)
        for nm, val in (("tone", .3), ("edge", 0.), ("grime", .3)): a = me.attributes.new(nm, "FLOAT", "POINT"); a.data.foreach_set("value", np.full(n, val, np.float32))
        o = bpy.data.objects.new(name, me); coll.objects.link(o); o.parent = root
    def text(body, size, x, z, s, mat="gri", space=1.35):
        cu = bpy.data.curves.new("Yazı", "FONT"); cu.body = body; cu.size = size; cu.space_character = space; cu.extrude = .003; cu.align_x = "CENTER"; cu.align_y = "CENTER"
        if fonts: cu.font = bpy.data.fonts.load(fonts[0], check_existing=True)
        o = bpy.data.objects.new("Yazı", cu); coll.objects.link(o); o.rotation_euler = (math.pi / 2, 0, 0 if s < 0 else math.pi); o.location = (x, s * 2.6, z)
        bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.transform(o.matrix_world.copy()); bpy.data.objects.remove(o)
        co = wrap(np.array([v.co for v in me.vertices]), s, .036, .043); me.vertices.foreach_set("co", co.ravel()); put(me, mat, "Yazı " + body)
    for s in (-1, 1):
        text("YELKOVAN", .60, 1.1, .66, s); text("YK-01", .26, -7.75, .30, s); text("İTİCİ  ALANI", .085, 9.55, .02, s, "kizil", 1.1); text("ÇIKIŞ", .10, 5.2, .95, s, "kizil", 1.1); text("ZİFİR SEFERİ", .14, 1.1, .24, s, "gri", 1.6)
        for yz, bo, x_, z_, rk in (("KURTARMA KAPAĞI", .052, 6.92, 1.42, "kizil"), ("BASMAYINIZ", .046, 9.75, .62, "gri"), ("KURTARMA  ▸", .055, 8.35, -.02, "kizil"), ("OKSİJEN  O₂", .050, 6.72, .30, "gri"), ("28 V  DC", .046, 6.72, .20, "gri"), ("YAKIT DOLUM", .055, 3.35, .15, "gri"), ("KALDIRMA NOKTASI", .050, 4.15, 1.10, "kizil"), ("SICAK YÜZEY", .060, -6.6, .95, "kizil")): text(yz, bo, x_, z_, s, rk, 1.12)
        # bayrak
        Lb, w = Mesh(), .52; X = lambda a, b: np.array([5.62 - a * w if s > 0 else 5.62 - 1.5 * w + a * w, 0, .66 + (b - .5) * w])   # iki yanda da düz okunur
        def poly(pts, mat, h):
            P = np.array([X(*p) for p in pts]); tris = []; me = bpy.data.meshes.new("Bayrak"); n = 26; A = np.linspace(0, 1, n)
            from mathutils.geometry import tessellate_polygon
            tris = tessellate_polygon([[Vector((p[0], p[2], 0)) for p in P]]); co = wrap(P.copy(), s, h, h); me.from_pydata(co.tolist(), [], [tuple(t) for t in tris]); put(me, mat, "Bayrak")
        for i in range(15):
            for j in range(10): poly([(.1 * i, .1 * j), (.1 * (i + 1), .1 * j), (.1 * (i + 1), .1 * (j + 1)), (.1 * i, .1 * (j + 1))], "bayrak_al", .046)
        t0 = math.acos((.0625**2 + .25**2 - .20**2) / (2 * .0625 * .25)); t1 = math.acos((.0625**2 + .20**2 - .25**2) / (2 * .0625 * .20)); O = [(.5 + .25 * math.cos(t), .5 + .25 * math.sin(t)) for t in np.linspace(t0, 2 * math.pi - t0, 40)]; I = [(.5625 + .20 * math.cos(t), .5 + .20 * math.sin(t)) for t in np.linspace(-(math.pi - t1), -(math.pi + t1) , 40)] if False else [(.5625 + .20 * math.cos(t), .5 + .20 * math.sin(t)) for t in np.linspace(2 * math.pi - (math.pi - t1), math.pi - t1, 40)]
        poly(O + I[1:-1], "bayrak_ak", .051); poly([(.8208 - (.125 if k % 2 == 0 else .0477) * math.cos(k * math.pi / 5), .5 + (.125 if k % 2 == 0 else .0477) * math.sin(k * math.pi / 5)) for k in range(10)], "bayrak_ak", .051)
    # ışıklar
    def lamp(name, p, r, m):
        L = Mesh(); a = np.linspace(0, np.pi, 9); revolve(L, [(-r * math.cos(t), max(1e-4, r * math.sin(t))) for t in a], 0, Matrix.Translation(p), 16); o = L.build(name, [MT[m]], coll); o.parent = root; return o
    lamp("Seyir ışığı sol", (-8.0, 10.17, -.72), .06, "isik_kirmizi"); lamp("Seyir ışığı sağ", (-8.0, -10.17, -.72), .06, "isik_yesil")
    lamp("Çakar", (-7.95, 0, float(F.pos(ux(-7.95), 1.0)[2]) + .10), .075, "isik_beyaz")
    G = Mesh(); Pl = Mesh()
    for y, z, r in ENG:
        L = 1.55 * r / .6; T = Matrix.Translation((0, y, z)); x0 = -9.75 - .25 - L * .06; revolve(G, [(x0, r * .36), (x0 - .02, r * .22), (x0 - .03, .0)], 0, T, 40, 1.0)
        x1 = -9.75 - .25 - L * .30
        for k, (w0, w1, ln, st) in enumerate(((.62, .20, 3.4, 1.0), (.80, .52, 6.5, .30), (.92, 1.05, 11.0, .09))):
            q = np.linspace(0, 1, 40); n0 = len(Pl.v); prof = [(x1 - ln * a, r * (w0 + (w1 - w0) * a) * (1 + (.10 * math.sin(a * 26) * (1 - a) if k == 0 else 0))) for a in q]
            revolve(Pl, prof, 0, T, 48, 0.5); Pl.tone[-1] = np.repeat(q, 48); Pl.edge[-1] = np.full(len(q) * 48, st)
    g = G.build("Motor ışığı", [MT["motor_isik"]], coll); g.parent = root
    p = Pl.build("Alev", [MT["alev"]], coll); p.parent = root; p.visible_shadow = False; p.visible_diffuse = False; p.visible_glossy = False
    for y, col in ((-.6, (1.0, .62, .32)), (.6, (.55, .80, 1.0))):
        l = bpy.data.lights.new("Kabin", "POINT"); l.energy = 45.0; l.color = col; l.shadow_soft_size = .12; o = bpy.data.objects.new("Kabin", l); o.location = (8.45, y, .62); coll.objects.link(o); o.parent = root
    for k in ("ekran_mavi", "ekran_kehribar", "ekran_yesil", "ekran_kizil", "isik_kirmizi", "isik_yesil", "alev"): MT[k].cycles.emission_sampling = "NONE"
    root["motorlar"] = [c for e in ENG for c in e]
    return root, coll, MT


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True); r, c, m = build(); o = bpy.data.objects["Gövde"]; print("köşe", len(o.data.vertices), "yüz", len(o.data.polygons))
