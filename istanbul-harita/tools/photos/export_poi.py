"""Place photos for the menus and cards: each city's photos cropped to 3:2, W x H, stacked eight to a
sheet (data/ph<n>.jpg); photos.json gets each one's sheet, rectangle and credit."""
import json, os, sys
from PIL import Image
cand = json.load(open(sys.argv[1])); src = sys.argv[2]; sehir = sys.argv[3]; W, H, Q = int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
PICK = {
 '': {'sultanahmet': 2, 'gulhane': 2, 'misir': 3, 'yeni-cami': 0, 'kapalicarsi': 1, 'beyazit': 2, 'suleymaniye': 1, 'galata-kulesi': 1,
      'istiklal': 2, 'taksim': 4, 'pera-muzesi': 0, 'dolmabahce': 0, 'ortakoy-camii': 0, 'eyup-sultan': 1, 'haydarpasa': 0, 'buyukada': 0},
 'lon/': {'big-ben': 4, 'westminster-abbey': 1, 'buckingham': 1, 'trafalgar': 0, 'national-gallery': 4, 'covent-garden': 4, 'london-eye': 3,
          'british-museum': 1, 'st-pauls': 2, 'tower-of-london': 4, 'tower-bridge': 2, 'borough-market': 0, 'natural-history': 3, 'va': 4,
          'camden-market': 4, 'greenwich-observatory': 3, 'hampton-court': 0, 'kew-gardens': 2},
 'par/': {'louvre': 0, 'tuileries': 3, 'notre-dame': 0, 'sainte-chapelle': 3, 'pompidou': 3, 'vosges': 2, 'pantheon': 5, 'luxembourg': 4,
          'eiffel': 3, 'orsay': 3, 'invalides': 0, 'arc-triomphe': 2, 'champs-elysees': 0, 'concorde': 5, 'opera': 5, 'sacre-coeur': 4,
          'pere-lachaise': 2, 'catacombes': 1, 'trocadero': 2},
 'bcn/': {'sagrada-familia': 4, 'casa-batllo': 2, 'casa-mila': 2, 'park-guell': 5, 'palau-musica': 3, 'placa-catalunya': 4, 'rambla': 2,
          'boqueria': 2, 'gotic': 1, 'catedral': 5, 'santa-maria-mar': 1, 'barceloneta': 0, 'ciutadella': 5, 'font-magica': 0, 'mnac': 1,
          'tibidabo': 3, 'camp-nou': 2},
 'nyc/': {'statue-liberty': 1, 'wall-street': 5, 'one-wtc': 0, 'brooklyn-bridge': 3, 'washington-sq': 3, 'high-line': 1, 'flatiron': 0,
          'empire-state': 1, 'grand-central': 0, 'chrysler': 3, 'times-square': 1, 'rockefeller': 5, 'st-patrick': 4, 'moma': 4,
          'central-park': 1, 'met': 5, 'guggenheim': 3, 'amnh': 3, 'cloisters': 1},
}
tot = 0
for base, picks in PICK.items():
    d = os.path.join(sehir, base, 'data'); pp = os.path.join(d, 'photos.json')
    ph = {k: v for k, v in json.load(open(pp)).items() if 'r' not in v}   # İstanbul's own files stay
    ids = list(picks); sheets = [ids[i:i + 8] for i in range(0, len(ids), 8)]
    for n, grp in enumerate(sheets):
        sh = Image.new('RGB', (W, H * len(grp)))
        for j, pid in enumerate(grp):
            r = cand[pid][picks[pid]]
            im = Image.open(os.path.join(src, r['ImageID'] + '.jpg')).convert('RGB'); rot = int(float(r['Rotation'] or 0))
            if rot: im = im.rotate(-rot, expand=True)
            s = max(W / im.width, H / im.height); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
            x0, y0 = (im.width - W) // 2, (im.height - H) // 2
            sh.paste(im.crop((x0, y0, x0 + W, y0 + H)), (0, j * H))
            ph[pid] = {'author': r['Author'].replace('&amp;', '&'), 'license': 'CC BY 2.0', 'page': r['OriginalLandingURL'], 'src': 'Flickr', 's': n, 'r': [0, j * H, W, H]}
        p = os.path.join(d, f'ph{n}.jpg'); sh.save(p, 'JPEG', quality=Q, optimize=True, progressive=True); tot += os.path.getsize(p)
    json.dump(ph, open(pp, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(base or 'ist', len(ids), 'photos', len(sheets), 'sheets')
print(round(tot / 2**20, 2), 'MiB')
