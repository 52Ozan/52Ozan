"""Kurgu: kareler + yazılar + gren + ses -> MP4.  montaj.py <kare klasörü> <ses.wav> <font> <font_mono> <cikti.mp4> [adım [ilk son]]"""
import numpy as np, cv2, sys, os, subprocess
from PIL import Image, ImageDraw, ImageFont
Z = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'motor', 'kareler.npz')); FPS = 24; W, H = 1920, 804; n = Z['n']; b = np.concatenate([[0], np.cumsum(n)]); N = int(b[-1]); KUYRUK = 8*FPS
tk = Z['telemetri'][:, 0]; ufuk = int(b[4]+np.argmin(np.abs(tk))); MSN = 4.925e-6*1e8      # 1 GM/c³ = 492,5 s (100 milyon Güneş)
yum = lambda a, c, x: (lambda q: q*q*(3-2*q))(min(max((x-a)/(c-a), 0), 1))
def main(kl, ses, fy, fm, cikti, adim=1, ilk=1, bit=N+KUYRUK):
    F = {}
    def font(y, b_, kal=400):
        if (y, b_, kal) not in F:
            f = ImageFont.truetype(y, b_)
            try: f.set_variation_by_axes([kal] if len(f.get_variation_axes()) == 1 else [ {'Weight': kal}.get((a['name'].decode() if isinstance(a['name'], bytes) else a['name']), a['default']) for a in f.get_variation_axes()])
            except Exception: pass
            F[(y, b_, kal)] = f
        return F[(y, b_, kal)]
    def yaz(D, x, y, s, f, ara, orta=False, sag=False):
        """harf aralıklı yazı"""
        w = sum(f.getlength(c)+ara for c in s)-ara; x = x-w/2 if orta else x-w if sag else x
        for c in s: D.text((x, y), c, font=f, fill=255); x += f.getlength(c)+ara
    hz = {}
    def katman(anahtar, ciz):
        if anahtar not in hz:
            if len(hz) > 40: hz.clear()
            m = Image.new('L', (W, H), 0); ciz(ImageDraw.Draw(m)); a = np.asarray(m, np.float32)/255; hz[anahtar] = np.clip(a+.35*cv2.GaussianBlur(a, (0, 0), 7), 0, 1), np.clip(2.2*cv2.GaussianBlur(a, (0, 0), 16), 0, .55)
        return hz[anahtar]
    kf = lambda i, a, c, g=18, d=18: yum(a, a+g, i)*(1-yum(c-d, c, i))
    def yazilar(i):
        o = []
        e = kf(i, 60, 218, 30, 30)
        if e: o.append((e, katman('t', lambda D: (yaz(D, W-96, H-126, 'TEPEGÖZ', font(fy, 27, 500), 9, sag=True), yaz(D, W-96, H-84, '100 milyon Güneş kütlesinde, dönen bir kara delik', font(fy, 19, 300), 1.2, sag=True)))))
        e = kf(i, b[2]+40, b[2]+175, 20, 24)
        if e: o.append((e, katman('b', lambda D: (yaz(D, 96, H-126, 'BASAT', font(fy, 27, 500), 9), yaz(D, 97, H-84, 'geri dönmeyecek bir sonda', font(fy, 19, 300), 1.2)))))
        e = kf(i, b[4]+20, ufuk, 24, 6)
        if e:
            s = max(tk[min(i-b[4], n[4])]*MSN, 0); z = f'{int(s//3600):02d}:{int(s%3600//60):02d}:{int(s%60):02d}'
            o.append((e*.92, katman(z, lambda D: (yaz(D, W-96, H-122, 'OLAY UFKUNA KALAN', font(fy, 16, 500), 4, sag=True), yaz(D, W-96, H-96, z, font(fm, 30), 2, sag=True)))))
        e = kf(i, ufuk, ufuk+84, 3, 30)
        if e: o.append((e, katman('u', lambda D: (yaz(D, W/2, 196, 'OLAY UFKU', font(fy, 34, 500), 14, True), yaz(D, W/2, 252, 'buradan ışık bile geri dönemez', font(fy, 21, 300), 1.6, True)))))
        if i >= N:
            j = i-N; e = kf(j, 48, KUYRUK, 36, 34)
            if e: o.append((e, katman('s', lambda D: (yaz(D, W/2, H/2-62, 'TEPEGÖZ', font(fy, 76, 300), 40, True), yaz(D, W/2, H/2+48, 'Blender ile, gerçek Kerr denklemlerinden hesaplandı', font(fy, 20, 300), 2, True)))))
        return o
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-ss', str((ilk-1)/FPS), '-i', ses, '-c:v', 'libx264', '-preset', 'slow' if adim == 1 else 'veryfast', '-crf', '18.5', '-tune', 'grain' if adim == 1 else 'film', '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:flags=bicubic+accurate_rnd+full_chroma_int', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', cikti], stdin=subprocess.PIPE)
    r = np.random.default_rng(1); G = [cv2.GaussianBlur(r.standard_normal((H+128, W+128)).astype(np.float32), (0, 0), .75) for _ in range(6)]; G = [g/g.std() for g in G]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vin = 1-.20*(((xx/W-.5)*2)**2*.6+((yy/H-.5)*2)**2*.4)**1.3
    son = None
    for i in range(ilk-1, bit):
        if i < N:
            y = os.path.join(kl, f'{(i//adim)*adim+1:05d}.png'); im = cv2.imread(y)
            if im is None: raise SystemExit('eksik kare '+y)
            if im.shape[1] != W: im = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
            f = im.astype(np.float32)/255; son = f
            if i < 48: f = f*yum(0, 48, i)
        else: f = son+(1-son)*yum(0, 3, i-N) if i-N < 4 else np.ones_like(son)*np.exp(-(i-N-4)/5.0); f = f if i-N < 60 else np.zeros_like(son)
        f = f*vin[..., None]; L = f.mean(-1); g = G[i % 6][(i*37) % 128:(i*37) % 128+H, (i*53) % 128:(i*53) % 128+W]
        f = f+(g*(.004+.011*np.sqrt(np.clip(L, 0, 1))*(1-.75*L)))[..., None]
        for e, (m, k) in yazilar(i): m, k = (m*e)[..., None], (k*e)[..., None]; f = f*(1-k)*(1-m*.95)+m*np.array([.97, .95, .93], np.float32)*.93   # k: yazının arkasında yumuşak gölge
        ff.stdin.write((np.clip(f, 0, 1)*255+.5).astype(np.uint8).tobytes())
    ff.stdin.close(); sys.exit(ff.wait())
if __name__ == '__main__': a = sys.argv; main(*a[1:6], *map(int, a[6:9]))
