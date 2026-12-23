#!/usr/bin/env python3
"""Köprü eksenleri (Overture infrastructure) ve gemi rotaları (en açık su yolu) -> data/routes.js"""
import sys, json, math, numpy as np, shapely, pyarrow.parquet as pq
from skimage.graph import route_through_array
from scipy import ndimage as ndi
S = sys.argv[1].rstrip('/') + '/'; OUT = sys.argv[2].rstrip('/') + '/'
LAT0, LON0 = 41.105, 29.045; MX = 111320 * math.cos(math.radians(LAT0)); MY = 111132 - 559.8 * math.cos(2 * math.radians(LAT0)); W, H, C = 28000, 33600, 25
ll = lambda la, lo: ((lo - LON0) * MX, -(la - LAT0) * MY)
sd = np.load(S + 'sd.npy'); at = lambda x, z: ndi.map_coordinates(sd, [[(z + H / 2) / C], [(x + W / 2) / C]], order=1, mode='nearest')[0]
t = pq.read_table(S + 'infra.pq'); g = shapely.from_wkb(t['geometry'].to_pylist()); n = [(x or {}).get('primary') or '' for x in t['names'].to_pylist()]; c = t['class'].to_pylist()
for i in range(len(g)):
    if c[i] in ('bridge', 'viaduct') and any(k in n[i] for k in ('Şehitler', 'Mehmet Köprü', 'Yavuz Sultan Selim', 'Galata Köprüsü', 'Atatürk Köprüsü', 'Unkapanı', 'Haliç')):
        e = shapely.transform(g[i], lambda q: np.column_stack([(q[:, 0] - LON0) * MX, -(q[:, 1] - LAT0) * MY])); r = shapely.get_coordinates(shapely.oriented_envelope(e))
        if len(r) < 5: print(n[i], g[i].geom_type, r.round().tolist()); continue
        a, b = r[1] - r[0], r[2] - r[1]; la, lb = np.linalg.norm(a), np.linalg.norm(b); m = r[:4].mean(0); u = (a / la if la > lb else b / lb); L = max(la, lb)
        print(n[i], g[i].geom_type, 'uzunluk', int(L), 'en', int(min(la, lb)), 'A', (m - u * L / 2).round().tolist(), 'B', (m + u * L / 2).round().tolist())
cost = 1 / np.clip(sd * -1, 1, 420) ** 1.6; cost = np.where(sd > -20, 1e3, cost + 2e-5)
ix = lambda p: (int(round((p[1] + H / 2) / C)), int(round((p[0] + W / 2) / C)))
def sea(p):                                                     # en yakın yeterince derin su
    i, j = ix(p); w = 40; s = sd[max(0, i - w):i + w, max(0, j - w):j + w]; k = np.argwhere(s < -45); k = k[np.argmin(((k - [min(i, w), min(j, w)]) ** 2).sum(1))]; return k[0] + max(0, i - w), k[1] + max(0, j - w)
def route(*ps):
    out = []
    for a, b in zip(ps[:-1], ps[1:]):
        q, _ = route_through_array(cost, sea(ll(*a)), sea(ll(*b)), fully_connected=True, geometric=True); out += q if not out else q[1:]
    q = np.array(out, float); q = np.column_stack([ndi.gaussian_filter1d(q[:, 0], 9, mode='nearest'), ndi.gaussian_filter1d(q[:, 1], 9, mode='nearest')]); q = np.vstack([q[::8], q[-1:]])
    r = [[int(j * C - W / 2), int(i * C - H / 2)] for i, j in q]; print(len(r), 'en dar', max(at(x, z) for x, z in r)); return r
em, us, ka, be, ku, or_, be2, kan, sar, ana = (41.0180, 28.9760), (41.0275, 29.0125), (40.9930, 29.0215), (41.0405, 29.0075), (41.0600, 29.0540), (41.0470, 29.0270), (41.0770, 29.0440), (41.1005, 29.0660), (41.1660, 29.0600), (41.1735, 29.0890)
R = dict(kanal=route((40.958, 28.985), (41.02, 29.0), (41.12, 29.075), (41.225, 29.135)), eminonu_kadikoy=route(em, ka), eminonu_uskudar=route(em, us), besiktas_kadikoy=route(be, ka), besiktas_uskudar=route(be, us), bogaz=route(em, be, or_, be2, kan, sar, ana))
json.dump(R, open(OUT + 'routes.json', 'w')); open(OUT + 'routes.js', 'w').write('BGZ.routes=' + json.dumps(R, separators=(',', ':')) + ';\n')
