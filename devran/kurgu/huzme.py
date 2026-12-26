"""Motor huzmeleri: geminin eksenlerinde tanımlı ışıyan hacimler; her karede ışın boyunca toplanır, geminin arkasında kalan yer örtülür."""
import math, os, sys
import numpy as np, cv2
from numba import njit, prange
YER = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(YER, "..", "blender")]
import cekimler as C

R0, TAU = 38., 2 * math.pi
MAKINE = [k * TAU / 6 for k in range(6)]                                  # makine bölmelerinin açıları (gemi.py: MAKINELER)
ANA = [(-50.6, 3.3, 64., 0., 0., 1.0)] + [(-46.2, 1.0, 15., 3.55 * math.cos(k * TAU / 4), 3.55 * math.sin(k * TAU / 4), .8) for k in range(4)]      # x, yarıçap, boy, y, z, güç
HALKA = lambda: [(-13.1, 1.9, 27., R0 * math.cos(a), R0 * math.sin(a), 1.) for a in MAKINE]


@njit(cache=True, fastmath=True, parallel=True)
def _topla(out, Z, P, M, o, W, H, tx, ty, zam, x0, y0, x1, y1, n):
    """P: huzmeler; M: kamera -> parça ekseni (3x3), o: kameranın parça eksenindeki yeri. Z: düzlemsel derinlik."""
    for j in prange(y0, y1):
        for i in range(x0, x1):
            a = (2 * (i + .5) / W - 1) * tx; b = (1 - 2 * (j + .5) / H) * ty; dx = M[0, 0] * a + M[0, 1] * b + M[0, 2]; dy = M[1, 0] * a + M[1, 1] * b + M[1, 2]; dz = M[2, 0] * a + M[2, 1] * b + M[2, 2]; boy = math.sqrt(dx * dx + dy * dy + dz * dz); zz = Z[j, i]
            for k in range(P.shape[0]):
                xb, r, L, cy, cz, g = P[k]; rm = r * 2.5; oy = o[1] - cy; oz = o[2] - cz; A = dy * dy + dz * dz; B = oy * dy + oz * dz; Cc = oy * oy + oz * oz - rm * rm; t0 = .5; t1 = zz
                if A > 1e-9:
                    D = B * B - A * Cc
                    if D <= 0: continue
                    D = math.sqrt(D); t0 = max(t0, (-B - D) / A); t1 = min(t1, (-B + D) / A)
                elif Cc > 0: continue
                if abs(dx) > 1e-9: u = (xb - o[0]) / dx; v = (xb - L - o[0]) / dx; t0 = max(t0, min(u, v)); t1 = min(t1, max(u, v))
                if t1 <= t0: continue
                h = (t1 - t0) / n; q0 = q1 = q2 = 0.; kay = ((i * 7 + j * 13) % 16) / 16. + .03
                for m in range(n):
                    t = t0 + (m + kay) * h; x = o[0] + dx * t; y = oy + dy * t; z = oz + dz * t; s = (xb - x) / L
                    if s < 0 or s > 1: continue
                    rho = math.sqrt(y * y + z * z); w = r * (.74 + .62 * s ** .8); e = rho / w; dis = math.exp(-e * e * 1.9); ic = math.exp(-e * e * 9.); fa = math.atan2(z, y); lif = 1 + .22 * math.sin(fa * 7 + 3.1 * math.sin(x * .35 / r + zam * 9.) + k) * min(1., e * 1.4)
                    elmas = 1 + .85 * math.exp(-s * 5.5) * math.cos(TAU * (xb - x) / (r * 2.35)) * math.exp(-e * e * 2.5); son = (1 - s) ** 2.1; bas = min(1., s * 26.); E = son * bas * (r / w) ** 1.1 / r; d = E * dis * lif * .30; c = E * ic * elmas * 2.5 * math.exp(-s * 1.9)
                    q0 += .15 * d + .74 * c; q1 += .46 * d + .90 * c; q2 += 1.00 * d + 1.08 * c
                f = h * boy * g; out[j, i, 0] += q0 * f; out[j, i, 1] += q1 * f; out[j, i, 2] += q2 * f


def ekle(img, s, Z, guc=1., oran=2):
    """Huzmeleri img'nin (doğrusal, W x H x 3) üstüne toplar. Z: gemi katmanının derinliği (boş yer 1e9)."""
    if s["guc"] < .004: return img
    H, W = img.shape[:2]; w, h = W // oran, H // oran; z = cv2.resize(np.minimum(Z, 1e6), (w, h), interpolation=cv2.INTER_NEAREST).astype(np.float64) if oran > 1 else np.minimum(Z, 1e6).astype(np.float64); tx = 18 / s["mm"]; ty = tx * H / W; ax = np.asarray(s["ax"], float); kam = np.asarray(s["kam"], float); L = C.dunya(s); o = np.zeros((h, w, 3)); tit = 1 + .05 * math.sin(s["t"] * 41) + .04 * math.sin(s["t"] * 67.3 + 1)
    for no, P in ((1, HALKA()), (2, ANA)):
        T = np.linalg.inv(np.asarray(L[no])); M = T[:3, :3] @ ax.T; k = T[:3, :3] @ kam + T[:3, 3]; U = []
        for x, r, b, y, z0, g in P:                                       # ekrandaki kutu
            for u in (0, 1):
                for a in range(8): U.append((x - b * u, y + 2.5 * r * math.cos(a * TAU / 8), z0 + 2.5 * r * math.sin(a * TAU / 8)))
        d = (np.array(U) - k) @ np.linalg.inv(M).T; on = d[:, 2] > 1.
        if not on.any(): continue
        if not on.all(): bx = (0, 0, w, h)
        else: X, Y = (d[:, 0] / d[:, 2] / tx * .5 + .5) * w, (.5 - .5 * d[:, 1] / d[:, 2] / ty) * h; bx = (int(max(0, X.min() - 2)), int(max(0, Y.min() - 2)), int(min(w, X.max() + 3)), int(min(h, Y.max() + 3)))
        if bx[2] > bx[0] and bx[3] > bx[1]: _topla(o, z, np.array(P, float), M, k, w, h, tx, ty, s["t"], *bx, 40)
    o = o.astype(np.float32) * guc * s["guc"] * tit; o = cv2.GaussianBlur(o, (0, 0), .8)
    if oran > 1:                                                          # örtme kenarı keskin kalsın: tam çözünürlükteki gemi örtüsüyle büyüt
        o = cv2.resize(o, (W, H), interpolation=cv2.INTER_LINEAR)
    return img + o
