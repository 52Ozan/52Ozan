#!/usr/bin/env python3
"""Boğaz haritasını gerçek verilerden üretir -> data/map.js, data/sat.js, data/buildings.js

Girdi klasörü (argüman 1) şunları içermeli:
  tiles/{x}_{y}.png   AWS "elevation-tiles-prod" terrarium z13 karoları
  water.pq, bld.pq, infra.pq   Overture Maps 2026-12-16.0 (© OpenStreetMap katkıcıları, ODbL)
  sat.npy             Sentinel-2 L2A 2025-05-03, B04 B03 B02 B08, 8 m (Copernicus)
"""
import sys, json, base64, io, math, time
import numpy as np, shapely, pyarrow.parquet as pq
from scipy import ndimage as ndi
from rasterio.features import rasterize
from rasterio.transform import from_origin
from skimage.measure import find_contours, approximate_polygon
from PIL import Image
S = sys.argv[1].rstrip('/') + '/'; OUT = sys.argv[2].rstrip('/') + '/'
T0 = time.time(); log = lambda *a: print(f'{time.time()-T0:6.1f}s', *a, flush=True)
LAT0, LON0 = 41.105, 29.045
MX = 111320 * math.cos(math.radians(LAT0)); MY = 111132 - 559.8 * math.cos(2 * math.radians(LAT0))
W, H, CELL = 28000, 33600, 25
NX, NZ = W // CELL + 1, H // CELL + 1
def ll(lat, lon): return (lon - LON0) * MX, -(lat - LAT0) * MY
def proj(g): return shapely.transform(g, lambda c: np.column_stack([(c[:, 0] - LON0) * MX, -(c[:, 1] - LAT0) * MY]))
b64 = lambda b: base64.b64encode(b).decode()

# ---------- su maskesi (5 m) ----------
w = pq.read_table(S + 'water.pq')
g = shapely.from_wkb(w['geometry'].to_pylist()); sub = w['subtype'].to_pylist(); cl = w['class'].to_pylist()
keep = [i for i in range(len(g)) if shapely.get_dimensions(g[i]) == 2 and sub[i] not in ('human_made', 'physical', 'pond') and cl[i] not in ('wastewater', 'basin', 'swimming_pool', 'drain', 'ditch')]
R = 5; mw, mh = W // R, H // R
tr = from_origin(-W / 2, H / 2, R, R)            # y = -z
flip = lambda g: shapely.transform(g, lambda c: c * [1, -1])
wm = rasterize(list(flip(proj(g[keep]))), out_shape=(mh, mw), transform=tr, fill=0, default_value=1, dtype='uint8')
inf = pq.read_table(S + 'infra.pq'); ig = shapely.from_wkb(inf['geometry'].to_pylist()); ic = inf['class'].to_pylist()
piers = [i for i in range(len(ig)) if ic[i] in ('pier', 'breakwater', 'quay') and shapely.get_dimensions(ig[i]) == 2]
if piers: wm[rasterize(list(flip(proj(ig[piers]))), out_shape=(mh, mw), transform=tr, dtype='uint8') > 0] = 0
lab, n = ndi.label(wm); sizes = ndi.sum_labels(wm, lab, range(1, n + 1)); order = np.argsort(-sizes)
log('su bileşenleri', n, (sizes[order[:6]] * R * R / 1e6).round(2))
cz = int((H / 2 + ll(41.09, 29.062)[1]) / R); cx = int((W / 2 + ll(41.09, 29.062)[0]) / R)
sea = lab == lab[cz, cx]
for o in order[:12]:                              # denize ait büyük parçalar (Karadeniz/Marmara kenarı)
    m = lab == o + 1
    if sizes[o] * R * R > 3e5 and (m[0].any() or m[-1].any()): sea |= m
isl, ni = ndi.label(~sea); isz = ndi.sum_labels(np.ones_like(isl), isl, range(1, ni + 1))
for o in np.where(isz < 14)[0]: sea[isl == o + 1] = True
sdf = ndi.distance_transform_edt(~sea) * R - ndi.distance_transform_edt(sea) * R
sdf = np.where(sdf > 0, sdf - R / 2, sdf + R / 2); sdf = ndi.gaussian_filter(sdf, .7)
log('deniz km2', sea.sum() * R * R / 1e6)
def samp(a, x, z, res, order=1):                  # hücre-merkezli raster örnekleme
    return ndi.map_coordinates(a, [(np.asarray(z) + H / 2) / res - .5, (np.asarray(x) + W / 2) / res - .5], order=order, mode='nearest')
gx, gz = np.meshgrid(np.arange(NX) * CELL - W / 2, np.arange(NZ) * CELL - H / 2)
sd = samp(sdf, gx, gz, R)

# ---------- yükseklik ----------
import glob, re
Z = 13; N = 2 ** Z; tl = {}
for f in glob.glob(S + 'tiles/*.png'):
    x, y = map(int, re.findall(r'(\d+)_(\d+)\.png', f)[0]); a = np.asarray(Image.open(f).convert('RGB')).astype('float32')
    tl[x, y] = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
x0, x1 = min(k[0] for k in tl), max(k[0] for k in tl); y0, y1 = min(k[1] for k in tl), max(k[1] for k in tl)
dem = np.block([[tl[x, y] for x in range(x0, x1 + 1)] for y in range(y0, y1 + 1)])
lat = LAT0 - gz / MY; lon = LON0 + gx / MX
px = ((lon + 180) / 360 * N - x0) * 256 - .5; py = ((1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2 * N - y0) * 256 - .5
h = ndi.map_coordinates(ndi.gaussian_filter(dem, 1.0), [py, px], order=1, mode='nearest')
h = ndi.gaussian_filter(.5 * ndi.grey_opening(h, 3) + .5 * h, .9)
k = np.clip((sd - 12) / 60, 0, 1); k = k * k * (3 - 2 * k)
h = np.where(sd > 12, np.maximum(1.5, 1.7 + (h - 1.7) * k), np.clip(sd * .25 - 8, -40, -8))
log('yükseklik', h.min(), h.max())

# ---------- uydu ----------
sat = np.load(S + 'sat.npy'); SR = 8.0
r, gr, bl, nir = sat; ndvi = (nir - r) / np.maximum(nir + r, 1)
sw, sh = r.shape[1], r.shape[0]
sx, sz = np.meshgrid((np.arange(sw) + .5) * SR - W / 2, (np.arange(sh) + .5) * SR - H / 2)
ss = samp(sdf, sx, sz, R); land = ss > 9
rgb = np.stack([r - 0, gr - 110, bl - 130], -1) / 10000
idx = ndi.distance_transform_edt(~land, return_distances=False, return_indices=True)
rgb = rgb[idx[0], idx[1]]
far = np.clip((-ss - 60) / 60, 0, 1)[..., None]; rgb = rgb * (1 - far) + np.array([.09, .10, .09]) * far
lum = rgb @ [.3, .59, .11]; rgb = lum[..., None] + (rgb - lum[..., None]) * 1.18
bl2 = ndi.gaussian_filter(rgb, (1.3, 1.3, 0)); rgb = np.clip(rgb + (rgb - bl2) * .7, 0, 1)
srgb = np.clip(rgb * 1.8, 0, 1) ** (1 / 2.2)
im = Image.fromarray((srgb * 255).astype('uint8')).resize((W // 10, H // 10), Image.LANCZOS)
buf = io.BytesIO(); im.save(buf, 'JPEG', quality=80, optimize=True); im.resize((700, 840)).save(S + 'sat_small.jpg')
open(OUT + 'sat.js', 'w').write('// Copernicus Sentinel-2 (2025-05-03) değiştirilmiş verisi\nBGZ.satJPG="data:image/jpeg;base64,' + b64(buf.getvalue()) + '";\n')
log('uydu', len(buf.getvalue()) // 1024, 'KB')
tree = np.clip((ndvi - .55) / .22, 0, 1) * np.clip((900 - r) / 500, 0, 1) * land
tree = samp(ndi.gaussian_filter(tree, 1.0), gx, gz, SR) * (sd > 14)

# ---------- harita PNG: RG=yükseklik(0.1 m, +50), B=kıyı mesafesi(3 m) ; ikinci PNG gri=ağaç ----------
q = np.clip(np.round((h + 50) * 5) * 2, 0, 65535).astype('uint16')
png = np.stack([q >> 8, q & 255, np.clip(np.round(sd / 3) + 128, 0, 255)], -1).astype('uint8')
def P(a):
    f = io.BytesIO(); Image.fromarray(a).save(f, 'PNG', optimize=True); return f.getvalue()
p1, p2 = P(png), P((np.round(tree * 31) * 8).clip(0, 255).astype('uint8')); log('png', len(p1) // 1024, len(p2) // 1024, 'KB')

# ---------- kıyı çizgileri ----------
sm = ndi.gaussian_filter(np.pad((~sea).astype('float32'), 1, mode='edge'), .8); lines = []; npt = 0
for c in find_contours(sm, .5):
    c = approximate_polygon(c, .32)
    if len(c) < 4: continue
    X = (c[:, 1] - 1 + .5) * R - W / 2; Zz = (c[:, 0] - 1 + .5) * R - H / 2
    lines.append(np.column_stack([X, Zz])); npt += len(c)
co = []                                            # her nokta: x,z, içeri nokta x,z
for L in lines:
    d = np.gradient(L, axis=0); nrm = np.column_stack([-d[:, 1], d[:, 0]]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-6)[:, None]
    t = samp(sdf, *(L + nrm * 4).T, R) < samp(sdf, *(L - nrm * 4).T, R)
    if t.mean() > .5: nrm = -nrm
    best = np.zeros(len(L)); prev = np.zeros(len(L)); ok = np.ones(len(L), bool)
    for s in np.arange(3, 43, 3.):
        v = samp(sdf, *(L + nrm * s).T, R); ok &= (v > prev + .4); best = np.where(ok, s, best); prev = v
    I = L + nrm * np.maximum(best, 1.5)[:, None]; co.append(np.column_stack([L, I]))
cb = np.concatenate(co); clen = [len(c) for c in co]
cq = np.clip(np.round((cb + [W / 2, H / 2, W / 2, H / 2]) * 1.9), 0, 65535).astype('<u2'); log('kıyı', len(co), npt)

# ---------- binalar ----------
b = pq.read_table(S + 'bld.pq'); G = proj(shapely.from_wkb(b['geometry'].to_pylist())); log('bina', len(G))
cls = np.array([c or '' for c in b['class'].to_pylist()]); nm = [(x or {}).get('primary') or '' for x in b['names'].to_pylist()]
hh = np.array([x if x else np.nan for x in b['height'].to_pylist()], float); fl = np.array([x if x else np.nan for x in b['num_floors'].to_pylist()], float)
C = shapely.centroid(G); bx, bz = shapely.get_x(C), shapely.get_y(C); A = shapely.area(G)
bs = samp(sdf, bx, bz, R)
inb = (abs(bx) < W / 2 - 60) & (abs(bz) < H / 2 - 60) & (bs > 0)
isM = (cls == 'mosque') & inb & (A > 60)
# elle modellenen yapıların yerleri boş bırakılır
EXC = json.load(open(OUT + '../tools/landmark_zones.json'))
free = np.ones(len(G), bool)
for name, la, lo, rad in EXC:
    ex, ez = ll(la, lo); free &= np.hypot(bx - ex, bz - ez) > rad
use = inb & ~isM & free & (A > 28) & ~np.isin(cls, ['roof', 'greenhouse', 'shed', 'shelter', 'carport', 'bridge', 'stadium', 'grandstand']) & ~((A < 45) & (bs > 2500))
rng = np.random.default_rng(1453)
no = ndi.gaussian_filter(rng.standard_normal((NZ, NX)), 5); no /= no.std()
nz = ndi.map_coordinates(no, [(bz + H / 2) / CELL, (bx + W / 2) / CELL], order=1)
u = rng.random(len(G))
f = np.select([A < 60, A < 120, A < 400, A < 1500], [1.6 + u, 3.0 + 1.3 * u + .5 * nz, 4.6 + 1.6 * u + .8 * nz, 5 + 3 * u + nz], 3.2 + 1.5 * u)
f += (cls == 'apartments') * 1.0
near = np.clip((420 - bs) / 300, 0, 1)
f = f * (1 - near) + np.minimum(f, 2.2 + 1.1 * u) * near
f = np.where(np.isin(cls, ['house', 'detached', 'bungalow', 'terrace']), np.minimum(f, 1.6 + 1.2 * u), f)
ht = np.maximum(f, 1) * 3.05 + .8
la = LAT0 - bz / MY; lo = LON0 + bx / MX
biz = (lo > 28.985) & (lo < 29.032) & (la > 41.06) & (la < 41.118) & (A > 450) & (A < 3200) & (bs > 900) & np.isin(cls, ['', 'office', 'commercial', 'hotel'])
ht = np.where(biz & (u < .10), 60 + 900 * u, ht)
at = (lo > 29.09) & (lo < 29.13) & (la > 40.985) & (la < 41.005) & (A > 450) & (A < 3200) & (cls != 'school'); ht = np.where(at & (u < .16), 60 + 700 * u, ht)
ht = np.where(np.isfinite(fl), fl * 3.15 + 1, ht); ht = np.where(np.isfinite(hh), hh, ht)
EXTRA = []
for name, la_, lo_, hv in [('Sapphire', 41.08505, 29.00655, 261), ('İş Kule 1', 41.0826, 29.0109, 181), ('Kule 2', 41.0833, 29.0117, 118), ('Kule 3', 41.0820, 29.0118, 118), ('Metrocity', 41.0765, 29.0128, 143),
        ('Kanyon', 41.0785, 29.0107, 120), ('Zorlu', 41.0668, 29.0168, 112), ('Süzer', 41.0408, 28.9905, 154), ('Trump', 41.0675, 28.9925, 155), ('Diamond', 41.1117, 29.0217, 220), ('Tekstilkent', 41.1065, 29.0195, 125), ('Marmara Taksim', 41.0364, 28.9862, 76), ('Conrad', 41.0487, 29.0105, 50)]:
    ex, ez = ll(la_, lo_); d = np.hypot(bx - ex, bz - ez) - np.sqrt(np.minimum(A, 2500)) * 1.2; d[~use | (A > 3300) | (A < 350)] = 1e9; j = d.argmin()
    if d[j] < 20: ht[j] = hv
    else: EXTRA.append([ex, ez, 40, 34, .5, hv])
ht = np.clip(ht, 3, 255)
# ayak izi -> dikdörtgen(ler)
ui = np.where(use)[0]; polys = list(G[ui]); own = list(ui); out = []; pend = np.array(polys, dtype=object); po = np.array(own)
for depth in range(4):
    env = shapely.oriented_envelope(pend); a1 = shapely.area(pend); a2 = np.maximum(shapely.area(env), .1); ratio = a1 / a2
    cr = shapely.get_coordinates(shapely.get_exterior_ring(env)).reshape(-1, 5, 2)
    e1 = cr[:, 1] - cr[:, 0]; e2 = cr[:, 2] - cr[:, 1]; l1 = np.linalg.norm(e1, axis=1); l2 = np.linalg.norm(e2, axis=1)
    sw_ = l2 > l1; ax = np.where(sw_[:, None], e2, e1); L = np.where(sw_, l2, l1); Wd = np.where(sw_, l1, l2); mid = cr[:, :4].mean(1)
    split = (ratio < .8) & (a1 > 260) & (depth < 3)
    s = np.sqrt(np.clip(ratio, .3, 1)); d_ = ~split
    out.append(np.column_stack([mid[d_], (L * s)[d_], (Wd * s)[d_], np.arctan2(ax[d_, 1], ax[d_, 0]), po[d_]]))
    if depth == 3 or not split.any(): break
    np_, no_ = [], []
    for p, o, m, a_, l_, w_ in zip(pend[split], po[split], mid[split], ax[split], L[split], Wd[split]):
        d1 = a_ / max(l_, .01); d2 = np.array([-d1[1], d1[0]]); big = l_ + w_
        for sg in (1, -1):
            box = shapely.polygons([m + d2 * big, m - d2 * big, m - d2 * big + d1 * big * sg, m + d2 * big + d1 * big * sg])
            q_ = shapely.intersection(shapely.make_valid(p), box)
            for part in shapely.get_parts(q_):
                if part.geom_type == 'Polygon' and part.area > 30: np_.append(part); no_.append(o)
    pend = np.array(np_, dtype=object); po = np.array(no_)
B = np.concatenate(out); oi = B[:, 5].astype(int); log('kutu', len(B))
# çok uzun kutuları böl (l,w tek bayta sığsın)
rows = []
big = (B[:, 2] > 120) | (B[:, 3] > 120)
for r_ in B[big]:
    nx, ny = int(np.ceil(r_[2] / 110)), int(np.ceil(r_[3] / 110)); c, s_ = math.cos(r_[4]), math.sin(r_[4])
    for i in range(nx):
        for j in range(ny):
            a_ = ((i + .5) / nx - .5) * r_[2]; b_ = ((j + .5) / ny - .5) * r_[3]
            rows.append([r_[0] + a_ * c - b_ * s_, r_[1] + a_ * s_ + b_ * c, r_[2] / nx, r_[3] / ny, r_[4], r_[5]])
B = np.concatenate([B[~big], np.array(rows).reshape(-1, 6)]); oi = B[:, 5].astype(int); BH = ht[oi]
for e_ in EXTRA: B = np.vstack([B, e_[:5] + [oi[0]]]); BH = np.append(BH, e_[5])
oi = B[:, 5].astype(int); log('ek kule', len(EXTRA))
# tip + renk
px_ = ((B[:, 0] + W / 2) / SR).astype(int).clip(0, sw - 1); pz_ = ((B[:, 1] + H / 2) / SR).astype(int).clip(0, sh - 1)
red = (r - bl)[pz_, px_]; brt = lum[pz_, px_]; fa = B[:, 2] * B[:, 3]; bss = bs[oi]; uu = rng.random(len(B))
tile_ = (BH < 24) & (fa < 900) & ((red > np.percentile(red, 38)) | (uu < .25))
ty = np.where(BH > 48, 3, np.where((bss < 75) & (BH < 17) & (fa < 1400), 2, np.where(tile_, 0, 1)))
tone = np.clip(((brt - .06) / .16 * .7 + uu * .3) * 63, 0, 63).astype(int)
CH = 500; cxi = ((B[:, 0] + W / 2) // CH).astype(int); czi = ((B[:, 1] + H / 2) // CH).astype(int); CN = W // CH; CM = math.ceil(H / CH)
o = np.lexsort((-(np.sqrt(fa) * BH), czi * CN + cxi)); cnt = np.bincount(czi * CN + cxi, minlength=CN * CM)
arr = [np.round((B[o, 0] + W / 2) * 2.3).astype('<u2').tobytes(), np.round((B[o, 1] + H / 2) * 1.9).astype('<u2').tobytes(), np.clip(np.round(B[o, 2] * 2), 4, 255).astype('u1').tobytes(),
       np.clip(np.round(B[o, 3] * 2), 4, 255).astype('u1').tobytes(), (np.round(B[o, 4] / math.pi * 256).astype(int) % 256).astype('u1').tobytes(), np.round(BH[o]).astype('u1').tobytes(), (ty[o] * 64 + tone[o]).astype('u1').tobytes()]
open(OUT + 'buildings.js', 'w').write('// © OpenStreetMap katkıcıları (ODbL), Overture Maps\nBGZ.bld={n:%d,chunk:%d,cx:%d,cz:%d,cnt:%s,b64:"%s"};\n' % (len(o), CH, CN, CM, json.dumps(cnt.tolist(), separators=(',', ':')), b64(b''.join(arr))))
log('bina bayt', sum(map(len, arr)) // 1024, 'KB', 'tip', np.bincount(ty))
# ---------- camiler ----------
mi = [i for i in range(len(ig)) if ic[i] == 'minaret']; mc = shapely.centroid(proj(ig[mi])); mxz = np.column_stack([shapely.get_x(mc), shapely.get_y(mc)]) if mi else np.zeros((0, 2))
mos = []
for i in np.where(isM & free)[0]:
    e = shapely.get_coordinates(shapely.oriented_envelope(G[i]))[:4]; v1 = e[1] - e[0]; a0 = math.atan2(v1[1], v1[0]); q0 = math.atan2(-math.cos(math.radians(151.5)), math.sin(math.radians(151.5)))
    a0 += round((q0 - a0) / (math.pi / 2)) * math.pi / 2
    nmin = int((np.hypot(*(mxz - [bx[i], bz[i]]).T) < math.sqrt(A[i]) * .9 + 14).sum()) if len(mxz) else 0
    mos.append([round(bx[i]), round(bz[i]), round(math.sqrt(min(A[i], 5200)), 1), round(a0, 2), nmin or (2 if A[i] > 1100 else 1), nm[i] if A[i] > 1000 else ''])
mos.sort(key=lambda m: -m[2]); log('cami', len(mos), mos[:12])
open(OUT + 'map.js', 'w').write('// Yükseklik: Mapzen/AWS Terrain Tiles (SRTM) · Kıyı: © OpenStreetMap katkıcıları (ODbL), Overture Maps\nBGZ.map={W:%d,H:%d,cell:%d,nx:%d,nz:%d,lat0:%r,lon0:%r,mx:%.4f,my:%.4f,\npng:"data:image/png;base64,%s",\ntree:"data:image/png;base64,%s",\ncoastLen:%s,\ncoast:"%s",\nmosques:%s};\n' % (
    W, H, CELL, NX, NZ, LAT0, LON0, MX, MY, b64(p1), b64(p2), json.dumps(clen, separators=(',', ':')), b64(cq.tobytes()), json.dumps(mos, ensure_ascii=False, separators=(',', ':'))))
np.save(S + 'h.npy', h); np.save(S + 'sd.npy', sd)
Image.fromarray(np.clip(np.where(sd > 0, 90 + h * .6, 20), 0, 255).astype('uint8')).save(S + 'h_prev.png')
log('bitti')
