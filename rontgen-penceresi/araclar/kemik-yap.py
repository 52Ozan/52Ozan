"""kemikler.txt dosyasını üretir: kafatası, alt çene, boyun omurları ve bir el.

Kaynak: BodyParts3D 4.0, © The Database Center for Life Science, CC BY 4.0
(npm: @dagno/anatomy-model). Kullanım:

    npm pack @dagno/anatomy-model && tar -xzf dagno-anatomy-model-*.tgz
    python3 kemik-yap.py package/model ../model/kemikler.txt

Kafa, MediaPipe'ın ölçü yüzüne (cm; x ekranda sağa, y yukarı, z kameraya) hizalanır.
El, avucun kendi eksenlerinde durur: x başparmak yanına, y parmak uçlarına, z elin sırtına.
"""
import base64, gzip, json, re, sys
import numpy as np

kok, cikti = sys.argv[1], sys.argv[2]
atlas = json.load(open(f'{kok}/atlas.json'))
_parca = {}


def oku(p):
    i = p['chunk']
    if i not in _parca:
        _parca[i] = gzip.open(f"{kok}/{atlas['chunks'][i]['gzip']}").read()
    b, n = _parca[i], p['vertexCount']
    v = np.frombuffer(b, '<f4', n * 3, p['positions']).reshape(-1, 3).astype(float) * 100
    t = np.frombuffer(b, '<u4', p['indexCount'], p['indices']).reshape(-1, 3).astype(np.int64)
    return kaynat(v, t)


def kaynat(v, t, pay=2e-4):
    """Aynı yerdeki köşeleri birleştirir ki kenarlar pürüzsüz gölgelensin."""
    _, i, ters = np.unique(np.round(v / pay).astype(np.int64), axis=0, return_index=True, return_inverse=True)
    v, t = v[i], ters.reshape(-1)[t]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    kalan, t = np.unique(t, return_inverse=True)  # hiçbir üçgende geçmeyen köşeler atılır
    return v[kalan], t.reshape(-1, 3)


def bul(desen, *sistem):
    d = re.compile(desen, re.I)
    return [p for p in atlas['parts'] if d.search(p['name']) and (not sistem or p['system'] in sistem)]


# ---------------------------------------------------------------- kafa

# Aynı modelin derisi yüz takibine gösterilip 466 noktadan bulundu (ortalama sapma 5 mm).
OLCEK, EGIM = 1.061019, 0.03969
KAY = np.array([0.052, -166.5155, -10.243])
_c, _s = np.cos(EGIM), np.sin(EGIM)
DONUS = np.array([[1, 0, 0], [0, _c, -_s], [0, _s, _c]])


def kafaya(v):
    return OLCEK * v @ DONUS.T + KAY


parcalar = []  # (ad, köşeler, üçgenler)

KEMIK = r'^(frontal bone|(left|right) (parietal|temporal|zygomatic|nasal) bone|occipital bone|(left|right) maxilla)$'
IC_KEMIK = r'^((left|right) (lacrimal|palatine) bone|sphenoid bone|ethmoid|vomer|(left|right) inferior nasal concha.*)$'


def duzlestir(v, t, tekrar=3):
    """Taubin yumuşatması: tarama basamaklarını siler, boyu küçültmez."""
    k = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    k = np.unique(np.sort(k, 1), axis=0)
    say = np.bincount(k.ravel(), minlength=len(v))[:, None]
    for _ in range(tekrar):
        for g in (0.5, -0.53):
            o = np.zeros_like(v)
            np.add.at(o, k[:, 0], v[k[:, 1]])
            np.add.at(o, k[:, 1], v[k[:, 0]])
            v = v + g * (o / np.maximum(say, 1) - v)
    return v


def topla(ad, liste, donustur):
    V, T, n = [], [], 0
    for p in liste:
        v, t = oku(p)
        if ad in ('kafa', 'ickafa'):
            v = duzlestir(v, t)
        V.append(donustur(v))
        T.append(t + n)
        n += len(v)
    parcalar.append((ad, np.concatenate(V), np.concatenate(T)))


topla('kafa', bul(KEMIK), kafaya)
topla('ickafa', bul(IC_KEMIK), kafaya)  # derindeki ince kemikler: daha soluk çizilir
topla('ustdis', bul(r'upper .*tooth$'), kafaya)
topla('cene', bul(r'^mandible$'), kafaya)
topla('altdis', bul(r'lower .*tooth$'), kafaya)
OMUR = ['Atlas', 'Axis', 'Third cervical vertebra', 'Fourth cervical vertebra', 'Fifth cervical vertebra', 'Sixth cervical vertebra', 'Seventh cervical vertebra']
omur = []
for i, ad in enumerate(OMUR):
    topla(f'c{i + 1}', bul(f'^{ad}$', 'skeletal'), kafaya)
    v = parcalar[-1][1]
    omur.append(((v.min(0) + v.max(0)) / 2).round(3).tolist())

# Çene ekleminin ekseni: alt çenenin arka üst başlarının (kondil) ortası
v = next(v for ad, v, _ in parcalar if ad == 'cene')
bas = v[(v[:, 1] > v[:, 1].max() - 1.2) & (v[:, 2] < v[:, 2].min() + 2.2)]
eksen = [round(float(bas[:, 1].mean()), 3), round(float(bas[:, 2].mean()), 3)]
print('çene ekseni y,z', eksen, 'çene ucu', v[v[:, 1].argmin()].round(2))

# ---------------------------------------------------------------- el

PARMAK = ['thumb', 'index finger', 'middle finger', 'ring finger', 'little finger']
SIRA = ['first', 'second', 'third', 'fourth', 'fifth']
el = {}
for i, f in enumerate(PARMAK):
    el[f'm{i}'] = bul(f'^left {SIRA[i]} metacarpal bone$')[0]
    el[f'p{i}'] = bul(f'^proximal phalanx of left {f}$')[0]
    if i:
        el[f'o{i}'] = bul(f'^middle phalanx of left {f}$')[0]
    el[f'd{i}'] = bul(f'^distal phalanx of left {f}$')[0]
BILEK = ['scaphoid', 'lunate', 'triquetral', 'pisiform', 'trapezium', 'trapezoid', 'capitate', 'hamate']
for b in BILEK:
    el[b] = bul(f'^left {b}$')[0]
el = {k: oku(p) for k, p in el.items()}

bilek = el['lunate'][0].mean(0)
uc = {}
for k, (v, _) in el.items():
    if k in BILEK:
        continue
    m = v.mean(0)
    a = np.linalg.svd(v - m, full_matrices=False)[2][0]
    a = a if a @ (m - bilek) > 0 else -a
    h = (v - m) @ a
    L = h.max() - h.min()

    def yuz(sec, sinir):
        q = v[sec]
        c = (q.min(0) + q.max(0)) / 2
        return c + a * (sinir - (c - m) @ a)

    uc[k] = (yuz(h < h.min() + 0.12 * L, h.min()), yuz(h > h.max() - 0.12 * L, h.max()))

J = np.zeros((21, 3))
J[0] = bilek + (bilek - el['capitate'][0].mean(0)) * 0.25  # takip noktası bilek çizgisinde durur
J[1], J[2], J[3], J[4] = uc['m0'][0], (uc['m0'][1] + uc['p0'][0]) / 2, (uc['p0'][1] + uc['d0'][0]) / 2, uc['d0'][1]
kok_eklem = [J[1]]
for i in range(1, 5):
    o = 1 + 4 * i
    zincir = [uc[f'{h}{i}'] for h in 'mpod']
    for k in range(3):
        J[o + k] = (zincir[k][1] + zincir[k + 1][0]) / 2
    J[o + 3] = zincir[3][1]
    kok_eklem.append(zincir[0][0])

Y = J[9] - J[0]
Y /= np.linalg.norm(Y)
X = J[5] - J[17]
X -= Y * (X @ Y)
X /= np.linalg.norm(X)
Z = np.cross(X, Y)
A = np.stack([X, Y, Z])  # satırlar: avuç eksenleri


def avuca(v):
    return (v - J[0]) @ A.T


for k in BILEK + [f'{h}{i}' for i in range(5) for h in 'mpod' if f'{h}{i}' in el]:
    v, t = el[k]
    parcalar.append((k, avuca(v), t))

# ---------------------------------------------------------------- yazma

bas, govde, yer = [], [], 0
for ad, v, t in parcalar:
    alt, ust = v.min(0), v.max(0)
    q = np.round((v - alt) / (ust - alt) * 65535).astype('<u2').tobytes()
    s = t.astype('<u2' if len(v) < 65536 else '<u4').tobytes()
    s += b'\0' * (-(len(q) + len(s)) % 4)
    bas.append({'ad': ad, 'kose': len(v), 'ucgen': len(t), 'yer': yer, 'alt': alt.round(4).tolist(), 'ust': ust.round(4).tolist()})
    govde.append(q + s)
    yer += len(q) + len(s)
    print(f'{ad:12s} {len(v):6d} köşe {len(t):6d} üçgen', alt.round(2), ust.round(2))

ust_bilgi = {
    'kaynak': 'BodyParts3D 4.0, (c) The Database Center for Life Science, CC BY 4.0',
    'cene': eksen,
    'omur': omur,
    'eklem': avuca(J).round(3).tolist(),
    'kok': avuca(np.array(kok_eklem)).round(3).tolist(),
    'parca': bas,
}
j = json.dumps(ust_bilgi, ensure_ascii=True, separators=(',', ':')).encode()
j += b' ' * (-len(j) % 4)
veri = len(j).to_bytes(4, 'little') + j + b''.join(govde)
open(cikti, 'wb').write(base64.b64encode(veri))
print('toplam', len(veri), 'bayt; base64', len(base64.b64encode(veri)))
