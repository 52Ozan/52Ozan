"""Binici ve eyer: build_dragon.py tarafından çalıştırılır; seat merkezli yerel koordinatlar."""
import numpy as np, fast_simplification
from skimage.measure import marching_cubes
V = lambda *a: np.array(a, 'float32')
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def cap(p, a, b, ra, rb): ba = b - a; t = np.clip(((p - a) @ ba) / (ba @ ba), 0, 1); return np.linalg.norm(p - a - t[:, None] * ba, axis=1) - (ra + (rb - ra) * t)
def ell(p, c, r): q = (p - c) / r; k0 = np.linalg.norm(q, axis=1); k1 = np.linalg.norm(q / r, axis=1); return k0 * (k0 - 1) / np.maximum(k1, 1e-5)
def parts(p0):
    p = p0.copy(); p[:, 0] = np.abs(p[:, 0])
    tor = cap(p, V(0, .18, .04), V(0, .62, -.13), .155, .185); tor = smin(tor, ell(p, V(.15, .66, -.14), V(.12, .10, .12)), .08)
    arm = cap(p, V(.22, .68, -.13), V(.31, .43, -.24), .072, .058); arm = smin(arm, cap(p, V(.31, .43, -.24), V(.13, .33, -.56), .058, .042), .03)
    hand = ell(p, V(.12, .33, -.60), V(.05, .055, .07))
    leg = cap(p, V(.12, .14, .02), V(.50, .02, -.36), .115, .085); boot = cap(p, V(.50, .02, -.36), V(.62, -.42, -.05), .078, .062); boot = smin(boot, cap(p, V(.62, -.44, -.03), V(.62, -.50, -.24), .06, .045), .04)
    hood = ell(p, V(0, .96, -.20), V(.145, .175, .165)); hood = smin(hood, cap(p, V(0, .74, -.12), V(0, .82, -.15), .16, .12), .08); hood = smin(hood, ell(p, V(0, 1.03, -.08), V(.09, .11, .14)), .08)
    face = -ell(p, V(0, .945, -.345), V(.092, .118, .10)); hood = np.maximum(hood, face); head = ell(p, V(0, .945, -.235), V(.088, .115, .095))
    sad = ell(p, V(0, -.02, .02), V(.36, .13, .52)); sad = smin(sad, cap(p, V(0, .06, -.44), V(0, .30, -.52), .07, .05), .08); sad = smin(sad, cap(p, V(.02, .12, .44), V(.2, .10, .42), .08, .06), .08)
    flap = ell(p, V(.44, -.20, -.02), V(.09, .30, .30)); sad = smin(sad, flap, .12)
    return [tor, arm, hand, leg, boot, hood, head, sad]
COL = [(.16, .05, .045), (.10, .075, .06), (.30, .17, .10), (.075, .065, .06), (.12, .065, .035), (.24, .045, .04), (.42, .26, .18), (.17, .085, .04)]
def build():
    R = .018; lo, hi = V(-.8, -.66, -.8), V(.8, 1.28, .7); n = np.ceil((hi - lo) / R).astype(int)
    g = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * R for i in range(3)], indexing='ij'), -1).reshape(-1, 3).astype('float32')
    D = lambda p: np.minimum.reduce(parts(p)); v, f, _, _ = marching_cubes(D(g).reshape(n), 0); v = (v * R + lo).astype('float32')
    v, f = fast_simplification.simplify(v, f[:, ::-1].astype('int32').copy(), target_count=9000); e = .006
    N = np.stack([D(v + V(*(e * (i == j) for j in range(3)))) - D(v - V(*(e * (i == j) for j in range(3)))) for i in range(3)], -1); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-6)[:, None]
    t = v[f]
    if (np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) * N[f[:, 0]]).sum() < 0: f = f[:, ::-1]
    ao = np.ones(len(v))
    for s, w in ((.04, .4), (.12, .35), (.3, .25)): ao -= w * np.clip(1 - D(v + N * s) / s, 0, 1)
    c = np.array(COL)[np.argmin(np.stack(parts(v)), 0)] * (.35 + .65 * np.clip(ao, 0, 1))[:, None]
    return v, N, c, f
