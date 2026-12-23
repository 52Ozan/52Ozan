#!/usr/bin/env python3
"""Ejderhayı yontar: işaretli uzaklık alanı -> marching cubes -> sadeleştirme -> kemik ağırlıkları -> data/dragon.js
Eksenler: ileri = -Z, yukarı = +Y, sağ = +X. Birim metre."""
import sys, json, base64, math, time
import numpy as np
from skimage.measure import marching_cubes
import fast_simplification
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import rider_part
OUT = sys.argv[1]; T0 = time.time(); log = lambda *a: print(f'{time.time()-T0:5.1f}s', *a, flush=True)
V = lambda *a: np.array(a, 'float32')
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
def cone(p, a, b, ra, rb, sx=1., sy=1.):
    s = V(sx, sy, 1); p = p * s; a = a * s; b = b * s; ba = b - a; t = np.clip(((p - a) @ ba) / (ba @ ba), 0, 1)
    return (np.linalg.norm(p - a - t[:, None] * ba, axis=1) - (ra + (rb - ra) * t)) / max(sx, sy)
def ell(p, c, r):
    q = (p - c) / r; k0 = np.linalg.norm(q, axis=1); k1 = np.linalg.norm(q / r, axis=1); return k0 * (k0 - 1) / np.maximum(k1, 1e-5)
def sph(p, c, r): return np.linalg.norm(p - c, axis=1) - r

SP = [  # omurga: z, y, yarıçap x, yarıçap y
 (14.4, .25, .03, .04), (12.5, .12, .10, .12), (10.5, .02, .17, .20), (8.5, -.02, .25, .30), (6.6, 0, .35, .42), (5.0, .04, .50, .58), (3.6, .08, .72, .78),
 (2.2, .08, .92, .96), (.8, .02, .90, .98), (-.6, 0, 1.06, 1.20), (-1.9, .12, 1.08, 1.22), (-3.0, .42, .78, .90), (-4.0, .78, .56, .66), (-5.0, 1.12, .46, .55), (-6.0, 1.42, .40, .48), (-6.9, 1.62, .38, .44)]
HO = V(0, 1.70, -7.0)                          # baş eklemi
HS = 1.24                                      # baş ölçeği
def H(x, y, f): return V(x, HO[1] + y, HO[2] - f)
def HW(x, y, f): return V(x * HS, HO[1] + y * HS, HO[2] - f * HS)
S_, E_, W_ = V(.95, .72, -1.55), V(4.1, 1.0, .35), V(7.6, 1.0, -2.55)     # omuz, dirsek, bilek
HIP, KN, AN, FT = V(.62, -.25, 2.25), V(1.32, -1.15, 1.25), V(1.42, -1.75, 3.0), V(1.45, -2.65, 2.55)

def body(p):
    ax = p.copy(); ax[:, 0] = np.abs(ax[:, 0]); d = None
    for (z0, y0, a0, b0), (z1, y1, a1, b1) in zip(SP[:-1], SP[1:]):
        r0, r1 = b0, b1; asp = (b0 / a0 + b1 / a1) / 2
        e = cone(ax, V(0, y0, z0), V(0, y1, z1), r0, r1, sx=asp); d = e if d is None else smin(d, e, .22)
    d = smin(d, cone(ax, V(0, -.85, -2.1), V(0, -.62, .6), .34, .22), .5)                          # göğüs kemiği
    d = smin(d, ell(ax, V(.62, -.25, -1.35), V(.62, .82, 1.15)), .3)                               # göğüs kası
    d = smin(d, ell(ax, V(.72, .62, -1.2), V(.46, .44, 1.15)), .3)                                 # kürek
    for i in range(6):                                                                             # kaburgalar
        z = -1.2 + i * .42; d = smin(d, cone(ax, V(.92 - i * .02, .35, z), V(.70, -.65, z + .32), .055, .04), .16)
    d = smin(d, cone(ax, V(0, .95, -2.6), V(0, .86, 2.6), .14, .12), .3)                           # sırt
    d = smin(d, cone(ax, V(.22, .30, -3.1), V(.26, 1.18, -5.6), .30, .17), .25)                    # boyun kasları
    # kol
    d = smin(d, cone(ax, S_, S_ + (E_ - S_) * .55, .50, .34), .45)
    d = smin(d, cone(ax, S_ + (E_ - S_) * .4, E_, .36, .20), .25)
    d = smin(d, cone(ax, S_ + V(.4, -.12, .35), S_ + (E_ - S_) * .62 + V(0, -.12, .1), .30, .18), .25)
    d = smin(d, sph(ax, E_, .25), .15)
    d = smin(d, cone(ax, E_, E_ + (W_ - E_) * .5, .27, .22), .18); d = smin(d, cone(ax, E_ + (W_ - E_) * .4, W_, .22, .13), .18)
    d = smin(d, ell(ax, W_, V(.24, .17, .26)), .15)
    # bacak
    d = smin(d, ell(ax, V(.66, -.22, 2.15), V(.52, .82, .95)), .35)
    d = smin(d, cone(ax, HIP, KN, .56, .30), .3); d = smin(d, sph(ax, KN, .28), .15)
    d = smin(d, cone(ax, KN, KN + (AN - KN) * .45, .31, .27), .2); d = smin(d, cone(ax, KN + (AN - KN) * .4, AN, .25, .13), .2)
    d = smin(d, cone(ax, AN, FT, .15, .15), .12)
    for a, l in ((-.55, .85), (0, 1.0), (.55, .85)):
        t = FT + V(math.sin(a) * l, -.12, -math.cos(a) * l); m = (FT + t) / 2 + V(0, .10, 0)
        d = smin(d, cone(ax, FT, m, .15, .11), .08); d = smin(d, cone(ax, m, t, .11, .075), .06)
    d = smin(d, cone(ax, FT, FT + V(0, -.08, .55), .13, .07), .08)
    return d
def upper(p):
    ax = p.copy(); ax[:, 0] = np.abs(ax[:, 0])
    d = ell(ax, H(0, .08, .30), V(.43, .42, .64))
    d = smin(d, ell(ax, H(.25, -.10, .30), V(.19, .34, .46)), .15)
    sn = cone(ax, H(0, .07, .55), H(0, -.01, 2.2), .37, .22, sx=.94, sy=1.06); sn = smin(sn, ell(ax, H(0, -.02, 2.18), V(.225, .19, .26)), .12)
    d = smin(d, sn, .2)
    d = smin(d, cone(ax, H(.09, .27, .75), H(.085, .13, 2.15), .075, .05), .1)                     # burun kemeri
    d = smin(d, cone(ax, H(.33, .37, -.10), H(.29, .30, 1.06), .13, .07), .08)                    # kaş
    d = smin(d, cone(ax, H(.37, .02, .25), H(.23, -.04, 1.55), .085, .05), .1)                     # elmacık
    d = smin(d, cone(ax, H(.26, -.13, .95), H(.13, -.15, 2.25), .055, .045), .06)                  # dudak
    d = smin(d, sph(ax, H(.115, .10, 2.22), .085), .06)
    d = smax(d, -sph(ax, H(.415, .16, .80), .135), .05)                                             # göz çukuru
    d = smax(d, -cone(ax, H(.17, .13, 2.36), H(.13, .10, 2.20), .045, .03), .03)                   # burun deliği
    f = -(ax[:, 2] - HO[2]); y = ax[:, 1] - HO[1]
    cut = -(y + .165 - .02 * np.clip(f - 1.9, 0, 1)); m = np.clip((f - .55) / .12, 0, 1)
    d = np.where(m > 0, smax(d, cut * m - (1 - m) * .5, .05), d)
    pal = ell(ax, H(0, -.20, 1.45), V(.17, .10, .85)); return smax(d, -pal, .04)
def lower(p):
    ax = p.copy(); ax[:, 0] = np.abs(ax[:, 0])
    d = cone(ax, H(.27, -.24, .28), H(.21, -.36, 1.1), .13, .10); d = smin(d, cone(ax, H(.21, -.36, 1.1), H(.07, -.40, 2.12), .10, .075), .06)
    d = smin(d, cone(ax, H(0, -.40, .55), H(0, -.43, 1.95), .17, .10, sy=1.5), .12)
    d = smin(d, sph(ax, H(0, -.44, 2.08), .10), .08)
    tg = cone(ax, H(0, -.33, .6), H(0, -.30, 1.8), .10, .05, sy=1.6); return smin(d, tg, .02)
def full(p):
    b = body(p); near = p[:, 2] < -6.0; u = np.full(len(p), 9., 'float32'); l = u.copy()
    if near.any(): q = HO + (p[near] - HO) / HS; u[near] = upper(q) * HS; l[near] = lower(q) * HS
    return smin(b, u, .22), l
# ---- örnekleme ----
R = .036; lo, hi = V(0, -3.05, -10.6), V(8.0, 2.5, 14.7); n = np.ceil((hi - lo) / R).astype(int); C = 5
cn = n // C + 2; cg = np.stack(np.meshgrid(*[lo[i] + np.arange(cn[i]) * R * C for i in range(3)], indexing='ij'), -1).reshape(-1, 3).astype('float32')
u, l = full(cg); cd = np.minimum(u, l).reshape(cn); near = np.abs(cd) < R * C * 1.5
vol = np.repeat(np.repeat(np.repeat(np.where(near, 0, np.sign(cd)).astype('int8'), C, 0), C, 1), C, 2)
h = C // 2; vol = np.pad(vol, ((h, 0),) * 3, mode='edge')[:n[0], :n[1], :n[2]].astype('float32')      # hücre merkezine kaydır
idx = np.argwhere(vol == 0); log('ızgara', n, 'nokta', len(idx)); pts = (lo + idx * R).astype('float32')
val = np.empty(len(pts), 'float32')
from concurrent.futures import ThreadPoolExecutor
def job(i): u, l = full(pts[i:i + 200000]); val[i:i + 200000] = np.minimum(u, l)
with ThreadPoolExecutor(4) as ex: list(ex.map(job, range(0, len(pts), 200000)))
vol[tuple(idx.T)] = np.where(val == 0, 1e-6, val); log('sdf')
full_vol = np.concatenate([vol[:0:-1], vol], 0); vs, fs, _, _ = marching_cubes(full_vol, 0); vs = vs * R + lo - V((n[0] - 1) * R, 0, 0)
log('yüzey', len(vs), len(fs))
vs, fs = fast_simplification.simplify(vs.astype('float32'), fs[:, ::-1].astype('int32').copy(), target_count=46000, agg=3); log('sade', len(vs), len(fs))
def grad(p):
    e = .012; g = np.stack([np.minimum(*full(p + V(*(e if i == j else 0 for j in range(3))))) - np.minimum(*full(p - V(*(e if i == j else 0 for j in range(3))))) for i in range(3)], -1)
    return g / np.maximum(np.linalg.norm(g, axis=1), 1e-6)[:, None]
N = grad(vs)
t = vs[fs]; fnm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
if (fnm * N[fs[:, 0]]).sum() < 0: fs = fs[:, ::-1]
# ---- örtülme + bölge rengi ----
ao = np.ones(len(vs))
for s, w in ((.08, .35), (.2, .3), (.45, .22), (.9, .13)): ao -= w * np.clip(1 - np.minimum(*full(vs + N * s)) / s, 0, 1)
ao = np.clip(ao, 0, 1); du, dl = full(vs); isJaw = dl < du
f_ = -(vs[:, 2] - HO[2]) / HS; hy = (vs[:, 1] - HO[1]) / HS
spine_y = np.interp(vs[:, 2], [s[0] for s in SP][::-1], [s[1] for s in SP][::-1]); belly = np.clip(-(N[:, 1]) * .9 - .1, 0, 1) * (np.abs(vs[:, 0]) < 1.3) * (vs[:, 1] < spine_y + .1)
mouth = ((f_ > .5) & (f_ < 2.2) & (((~isJaw) & (hy < -.13) & (N[:, 1] < -.5)) | (isJaw & (hy > -.40) & (N[:, 1] > .45))) & (np.abs(vs[:, 0]) < .20 * HS)) * 1.
# ---- kemikler ----
B = []; ID = {}
def bone(name, parent, a, b, r): ID[name] = len(B); B.append(dict(n=name, p=ID.get(parent, -1), a=np.array(a, float), b=np.array(b, float), r=r))
yy = lambda z: float(np.interp(z, [s[0] for s in SP][::-1], [s[1] for s in SP][::-1]))
bone('chest', '', (0, .1, .4), (0, .15, -2.0), 1.1); bone('pelvis', 'chest', (0, .06, .9), (0, .08, 2.9), .95)
zt = [3.1, 4.3, 5.6, 6.9, 8.2, 9.5, 10.8, 12.0, 14.4]
for i in range(8): bone(f'tail{i}', f'tail{i-1}' if i else 'pelvis', (0, yy(zt[i]), zt[i]), (0, yy(zt[i + 1]), zt[i + 1]), .55 * (1 - i / 9))
zn = [-2.7, -3.6, -4.5, -5.4, -6.25, -7.0]
for i in range(5): bone(f'neck{i}', f'neck{i-1}' if i else 'chest', (0, yy(zn[i]), zn[i]), (0, yy(zn[i + 1]), zn[i + 1]), .62 - .06 * i)
bone('head', 'neck4', HO, HW(0, 0, 2.3), .42); bone('jaw', 'head', HW(0, -.22, .30), HW(0, -.40, 2.1), .18)
FTIP = [(V(15.6, .95, -.6), V(11.8, 1.0, -2.15)), (V(14.2, .85, 4.1), V(11.2, 1.0, .35)), (V(10.9, .8, 6.5), V(9.6, .95, 1.9)), (V(7.2, .75, 6.4), V(7.7, .95, 1.8))]   # uç, orta eklem
for sd, sg in (('R', 1), ('L', -1)):
    m = V(sg, 1, 1); bone('hum' + sd, 'chest', S_ * m, E_ * m, .38); bone('rad' + sd, 'hum' + sd, E_ * m, W_ * m, .22); bone('hand' + sd, 'rad' + sd, W_ * m, (W_ + V(.4, 0, 0)) * m, .16)
    for k, (tp, md) in enumerate(FTIP): bone(f'f{k}a{sd}', 'hand' + sd, W_ * m, md * m, .07); bone(f'f{k}b{sd}', f'f{k}a{sd}', md * m, tp * m, .05)
    bone('thigh' + sd, 'pelvis', HIP * m, KN * m, .45); bone('shin' + sd, 'thigh' + sd, KN * m, AN * m, .25); bone('foot' + sd, 'shin' + sd, AN * m, FT * m, .15); bone('toes' + sd, 'foot' + sd, FT * m, (FT + V(0, -.1, -.9)) * m, .16)
nb = len(B); log('kemik', nb)
def segd(p, a, b): ba = b - a; t = np.clip(((p - a) @ ba) / (ba @ ba), 0, 1); return np.linalg.norm(p - a - t[:, None] * ba, axis=1)
def skin(p, allowed=None, jaw=None):
    w = np.zeros((len(p), nb))
    for i, b in enumerate(B):
        if b['n'][0] == 'f' and b['n'][1].isdigit(): continue
        if allowed is not None and b['n'] not in allowed: continue
        s = 1 if b['n'][-1] == 'R' else -1 if b['n'][-1] == 'L' else 0
        d = segd(p, b['a'], b['b']) / b['r']; w[:, i] = 1 / np.maximum(d, .05) ** 5
        if s: w[p[:, 0] * s < .12, i] = 0
    if jaw is not None: w[~jaw, ID['jaw']] = 0; w[jaw] = 0; w[jaw, ID['jaw']] = 1; q = (~jaw) & (p[:, 2] < HO[2] - .5); w[q] = 0; w[q, ID['head']] = 1
    foot = np.clip((-2.36 - p[:, 1]) / .12, 0, 1)[:, None]; tw = np.zeros_like(w); tw[p[:, 0] > 0, ID['toesR']] = 1; tw[p[:, 0] <= 0, ID['toesL']] = 1
    w = w / np.maximum(w.sum(1, keepdims=True), 1e-9); w = w * (1 - foot) + tw * foot
    return w
def top4(w):
    o = np.argsort(-w, 1)[:, :4]; ww = np.take_along_axis(w, o, 1); ww[ww < ww[:, :1] * .02] = 0; ww /= ww.sum(1, keepdims=True); q = np.round(ww * 255).astype(int); q[:, 0] += 255 - q.sum(1); return o, q
P, NN, CC, F, SI, SW = [], [], [], [], [], []; base = 0
def add(p, n_, c, f, si, sw):
    global base
    P.append(p); NN.append(n_); CC.append(c); F.append(np.asarray(f) + base); SI.append(si); SW.append(sw); base += len(p)
o, q = top4(skin(vs, jaw=isJaw & (vs[:, 2] < HO[2] - .1)))
# renk kanalları: R=örtülme, G=karın, B=ağız içi, A=malzeme (0 deri, 1 boynuz/pençe/diş)
add(vs, N, np.column_stack([ao, belly, mouth, np.zeros(len(vs))]), fs, o, q)
nbody = len(vs)
def spike(a, d, L, r, bend, seg=7, ring=7, flat=1., bone_w=None, mat=1., side=None):
    a = np.array(a, float); d = np.array(d, float) / np.linalg.norm(d); bend = np.array(bend, float); ps, ns = [], []
    s0 = np.cross(d, [0, 1, 0.01]) if side is None else np.array(side, float); s0 /= np.linalg.norm(s0); c = a.copy(); 
    for i in range(seg + 1):
        t = i / seg; dd = d + bend * t; dd /= np.linalg.norm(dd); u_ = s0 - dd * (s0 @ dd); u_ /= np.linalg.norm(u_); v_ = np.cross(dd, u_); rr = r * (1 - t) ** .85 + .004
        for j in range(ring): a_ = j / ring * 2 * math.pi; e = u_ * math.cos(a_) * flat + v_ * math.sin(a_); ps.append(c + e * rr); ns.append(e / np.linalg.norm(e))
        c = c + dd * L / seg
    fc = []
    for i in range(seg):
        for j in range(ring): a0, b0 = i * ring + j, i * ring + (j + 1) % ring; fc += [[a0, a0 + ring, b0], [b0, a0 + ring, b0 + ring]]
    ps, ns = np.array(ps, 'float32'), np.array(ns, 'float32'); tt = np.repeat(np.arange(seg + 1) / seg, ring)
    fc = np.array(fc); t_ = ps[fc]; 
    if (np.cross(t_[:, 1] - t_[:, 0], t_[:, 2] - t_[:, 0]) * ns[fc[:, 0]]).sum() < 0: fc = fc[:, ::-1]
    if bone_w is None: o_, q_ = top4(np.repeat(skin(np.array([a], 'float32'), allowed={b['n'] for b in B if b['n'][:4] in ('ches', 'pelv', 'tail', 'neck', 'head')}), len(ps), 0))
    else: o_ = np.zeros((len(ps), 4), int); o_[:, 0] = ID[bone_w]; q_ = np.zeros((len(ps), 4), int); q_[:, 0] = 255
    add(ps, ns, np.column_stack([.35 + .65 * tt, tt, np.zeros(len(ps)), np.full(len(ps), mat)]), fc, o_, q_)
for sg in (1, -1):
    m = V(sg, 1, 1)
    spike(HW(.25, .30, .02) * m, V(.35, .45, 1) * m, 2.170, 0.155, V(-.25, .55, .1) * m, 12, 9, bone_w='head')
    spike(HW(.36, .06, .0) * m, V(.55, .05, 1) * m, 1.178, 0.105, V(-.25, .4, 0) * m, 9, 8, bone_w='head')
    spike(HW(.35, -.18, .1) * m, V(.6, -.35, 1) * m, 0.744, 0.081, V(-.2, .3, 0) * m, 7, 7, bone_w='head')
    spike(HW(.29, .36, .75) * m, V(.25, .8, .8) * m, 0.322, 0.062, V(0, .1, .4) * m, 5, 7, bone_w='head')
    spike(HW(.31, .40, .42) * m, V(.25, .8, .8) * m, 0.422, 0.074, V(0, .1, .4) * m, 5, 7, bone_w='head')
    for i in range(11):                                                                            # üst dişler
        f = .95 + i * .122; x = np.interp(f, [.9, 1.6, 2.3], [.25, .185, .115]); L = (.20 if i in (8, 9) else .11 + .035 * (i % 2)); spike(HW(x, -.135, f) * m, V(.12, -1, .12) * m, L * HS, .040, V(-.1, 0, .35) * m, 4, 6, bone_w='head')
    for i in range(10):
        f = .95 + i * .125; x = np.interp(f, [.9, 1.6, 2.2], [.215, .155, .08]); L = (.19 if i in (8, 9) else .10 + .03 * (i % 2)); spike(HW(x, -.31 - .035 * (f - .9), f) * m, V(.10, 1, .12) * m, L * HS, .035, V(-.1, 0, .35) * m, 4, 6, bone_w='jaw')
    for i in range(3): spike(HW((.27, .235, .195)[i], (-.35, -.40, -.42)[i], .45 + i * .4) * m, V(.35, -1, .7) * m, .24 - .03 * i, .055, V(0, .3, .4) * m, 4, 6, bone_w='jaw')
    sd = 'R' if sg > 0 else 'L'
    spike((W_ + V(.05, .08, -.2)) * m, V(.35, .25, -1) * m, .62, .085, V(-.2, -.7, .2) * m, 7, 7, bone_w='hand' + sd)
    spike((E_ + V(.05, .1, .15)) * m, V(.1, .35, 1) * m, .55, .10, V(0, .2, .1) * m, 6, 7, bone_w='rad' + sd)
    for a, l in ((-.55, .85), (0, 1.0), (.55, .85)): spike((FT + V(math.sin(a) * l * .97, -.10, -math.cos(a) * l * .97)) * m, V(math.sin(a), .05, -math.cos(a)) * m, .42, .075, V(0, -1.0, 0), 6, 7, bone_w='toes' + sd)
    spike((FT + V(0, -.08, .5)) * m, V(0, 0, 1), .34, .06, V(0, -1, 0), 5, 6, bone_w='toes' + sd)
zz = -6.7; k = 0
while zz < 13.6:                                                                                    # sırt dikenleri
    ry = np.interp(zz, [s[0] for s in SP][::-1], [s[3] for s in SP][::-1]); c = yy(zz) + ry
    if -3.0 < zz < -1.0: zz += .5; continue                                                         # binici yeri
    if -2.6 < zz < 2.6: c = max(c, 1.04)
    s = np.interp(zz, [-6.7, -4.5, -3, -1, 1, 4, 9, 13.6], [.30, .50, .42, .50, .72, .66, .40, .20]) * (1 if k % 2 == 0 else .72)
    spike((0, c - .07, zz), (0, 1, .75), s, s * .24, (0, -.25, .55), 6, 7, flat=.38, side=(1, 0, 0)); zz += s * .62 + .12; k += 1
for sg in (1, -1):                                                                                  # kuyruk ucu kanatçıkları
    spike((0, .2, 13.7), (sg * .8, .1, 1), .9, .16, (-sg * .4, 0, .4), 7, 7, flat=1, side=(0, 1, 0), bone_w='tail7')
# ---- parmaklar ----
def tube(pts, rad, wts, ring=8, mat=0.):
    pts = np.array(pts, float); ps, ns, oo, qq = [], [], [], []
    for i in range(len(pts)):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d /= np.linalg.norm(d); u_ = np.cross(d, [0, 1, 0]); u_ /= np.linalg.norm(u_); v_ = np.cross(u_, d)
        for j in range(ring): a_ = j / ring * 2 * math.pi; e = u_ * math.cos(a_) + v_ * math.sin(a_); ps.append(pts[i] + e * rad[i]); ns.append(e); oo.append(wts[i][0]); qq.append(wts[i][1])
    fc = [[i * ring + j, (i + 1) * ring + j, i * ring + (j + 1) % ring] for i in range(len(pts) - 1) for j in range(ring)] + [[i * ring + (j + 1) % ring, (i + 1) * ring + j, (i + 1) * ring + (j + 1) % ring] for i in range(len(pts) - 1) for j in range(ring)]
    ps, ns, fc = np.array(ps, 'float32'), np.array(ns, 'float32'), np.array(fc); t_ = ps[fc]
    if (np.cross(t_[:, 1] - t_[:, 0], t_[:, 2] - t_[:, 0]) * ns[fc[:, 0]]).sum() < 0: fc = fc[:, ::-1]
    add(ps, ns, np.column_stack([np.full(len(ps), .85), np.zeros(len(ps)), np.zeros(len(ps)), np.full(len(ps), mat)]), fc, np.array(oo), np.array(qq))
def finger(k, t):                                                                                  # t 0..1 -> nokta (hafif kavisli)
    tp, md = FTIP[k]; a, b = W_, tp; c = 2 * md - (a + b) / 2; return a * (1 - t) ** 2 + 2 * c * t * (1 - t) + b * t * t
def fw(k, t, sd):
    w = np.clip((t - .38) / .24, 0, 1); w = w * w * (3 - 2 * w); q1 = int(round(255 * w)); return [ID[f'f{k}a{sd}'], ID[f'f{k}b{sd}'], 0, 0], [255 - q1, q1, 0, 0]
for sg, sd in ((1, 'R'), (-1, 'L')):
    m = V(sg, 1, 1)
    for k in range(4):
        ts = np.linspace(0, 1, 15); r = [(.105, .10, .09, .085)[k] * (1 - .78 * t) + .035 * math.exp(-((t - .5) / .05) ** 2) + .05 * math.exp(-(t / .05) ** 2) for t in ts]
        tube([finger(k, t) * m for t in ts], r, [fw(k, t, sd) for t in ts])
nsolid = sum(map(len, P)); fsolid = sum(map(len, F))
# ---- zar ----
def patch(fn, wf, nu, nv, sg):
    ps, oo, qq, cc = [], [], [], []
    for i in range(nu + 1):
        for j in range(nv + 1): s, t = i / nu, j / nv; p, c = fn(s, t); ps.append(p * V(sg, 1, 1)); o_, q_ = wf(s, t); oo.append(o_); qq.append(q_); cc.append(c)
    g = lambda i, j: i * (nv + 1) + j
    fc = [f for i in range(nu) for j in range(nv) for f in ([g(i, j), g(i + 1, j), g(i, j + 1)], [g(i, j + 1), g(i + 1, j), g(i + 1, j + 1)])]
    ps = np.array(ps, 'float32'); fc = np.array(fc); t_ = ps[fc]
    if np.cross(t_[:, 1] - t_[:, 0], t_[:, 2] - t_[:, 0])[:, 1].sum() < 0: fc = fc[:, ::-1]
    add(ps, np.tile(V(0, 1, 0), (len(ps), 1)), np.array(cc), fc, np.array(oo), np.array(qq))
def mix(a, b, w):                                                                                  # iki ağırlık listesini harmanla
    d = {}
    for (o_, q_), k_ in ((a, 1 - w), (b, w)):
        for i, v in zip(o_, q_): d[i] = d.get(i, 0) + v * k_
    it = sorted(d.items(), key=lambda t: -t[1])[:4]; it += [(0, 0)] * (4 - len(it)); s = sum(v for _, v in it) or 1; q_ = [int(round(v / s * 255)) for _, v in it]; q_[0] += 255 - sum(q_); return [i for i, _ in it], q_
one = lambda n_: ([ID[n_], 0, 0, 0], [255, 0, 0, 0])
HP = V(.62, .30, 3.5)
def arm(s):
    if s < .5: return W_ + (E_ - W_) * s * 2
    return E_ + (S_ - E_) * (s - .5) * 2
for sg, sd in ((1, 'R'), (-1, 'L')):
    # renk: R = kenar yıpranması/uç, G = kabarma miktarı, B = damar koordinatı, A = 0
    for k in range(3):
        def fn(s, t, k=k):
            sc = 1 - (.20 + .04 * k) * math.sin(math.pi * s) * (t ** 1.5); te = t * sc; a, b = finger(k, te), finger(k + 1, te); return a + (b - a) * s, [t, math.sin(math.pi * s) * math.sin(math.pi * min(1, t * .85)) * (.4 + .6 * t), s, 0]
        def wf(s, t, k=k): sc = 1 - (.20 + .04 * k) * math.sin(math.pi * s) * (t ** 1.5); return mix(fw(k, t * sc, sd), fw(k + 1, t * sc, sd), s)
        patch(fn, wf, 10, 18, sg)
    def trail(s): a, b = finger(3, 1.), HP; p = a + (b - a) * s; return p + V(-.0, .0, -1.75) * math.sin(math.pi * s) ** .9
    def fn(s, t):
        a, b = arm(s), trail(s); q_ = a + (b - a) * t
        if s < .22: q_ = q_ * (s / .22) + finger(3, t) * (1 - s / .22)
        return q_ + V(0, -.02, 0), [t, math.sin(math.pi * s) * math.sin(math.pi * min(1, t * .8)), s, 0]
    def wf(s, t):
        a = one('rad' + sd) if s < .5 else one('hum' + sd); 
        if .4 < s < .6: a = mix(one('rad' + sd), one('hum' + sd), (s - .4) / .2)
        if s > .85: a = mix(one('hum' + sd), one('chest'), (s - .85) / .15 * .7)
        b = mix(fw(3, 1, sd), one('pelvis'), s); r_ = mix(a, b, t)
        return mix(fw(3, t, sd), r_, min(1, s / .22)) if s < .22 else r_
    patch(fn, wf, 22, 14, sg)
    def fn2(s, t): a = arm(s); b = W_ + (S_ + V(-.2, 0, -.5) - W_) * s; q_ = a + (b - a) * t * .86; return q_, [.3, .3 * math.sin(math.pi * s) * t, s, 0]
    def wf2(s, t): r_ = mix(one('rad' + sd), one('hum' + sd), s); return mix(one('rad' + sd) if s < .5 else one('hum' + sd), mix(one('hand' + sd), one('chest'), s), t * .5)
    patch(fn2, wf2, 14, 5, sg)
P = np.concatenate(P); NN = np.concatenate(NN); CC = np.concatenate(CC); F = np.concatenate(F); SI = np.concatenate(SI); SW = np.concatenate(SW)
log('toplam nokta', len(P), 'üçgen', len(F), 'katı', nsolid, 'gövde', nbody); assert len(P) < 65536
lo_, hi_ = P.min(0), P.max(0); q = np.round((P - lo_) / (hi_ - lo_) * 65535).astype('<u2')
blob = q.tobytes() + np.round(NN * 127).astype('i1').tobytes() + np.round(np.clip(CC, 0, 1) * 255).astype('u1').tobytes() + SI.astype('u1').tobytes() + SW.astype('u1').tobytes()
if len(blob) % 2: blob += b'\0'
io_ = len(blob); blob += F.astype('<u2').tobytes()
meta = dict(nv=len(P), nf=len(F), fsolid=fsolid, io=io_, lo=[round(float(x), 5) for x in lo_], hi=[round(float(x), 5) for x in hi_], eye=[.300 * HS, float(HO[1] + .165 * HS), float(HO[2] - .80 * HS), .118 * HS],
            bones=[[b['n'], b['p'], *[round(float(x), 3) for x in b['a']], *[round(float(x), 3) for x in b['b']]] for b in B])
rv, rn, rc, rf = rider_part.build(); rs = 1.12
rb = np.round(rv * rs * 10000).astype('<i2').tobytes() + np.round(rn * 127).astype('i1').tobytes() + np.round(np.sqrt(rc) * 255).astype('u1').tobytes()
if len(rb) % 2: rb += b'\0'
meta['rider'] = dict(nv=len(rv), nf=len(rf), io=len(rb), b64=base64.b64encode(rb + rf.astype('<u2').tobytes()).decode()); log('binici', len(rv), len(rf))
open(OUT, 'w').write('// tools/build_dragon.py çıktısı\nBGZ.dragonData=' + json.dumps(meta, separators=(',', ':'))[:-1] + ',b64:"' + base64.b64encode(blob).decode() + '"};\n'); log('yazıldı', len(blob) // 1024, 'KB')
