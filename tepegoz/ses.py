"""Özgün ses kuşağı — tamamı numpy ile sentezlenir. Kullanım: ses.py kareler.npz cikti.wav"""
import numpy as np, sys, wave
from scipy.signal import fftconvolve, butter, sosfilt
SR = 48000; rng = np.random.default_rng(3)
def main(npz, cikti, kuyruk=8.0):
    Z = np.load(npz); n = Z['n']/24.; b = np.concatenate([[0], np.cumsum(n)]); T = b[-1]+kuyruk; N = int(T*SR); t = np.arange(N)/SR
    L = np.zeros(N); R = np.zeros(N); tk = Z['telemetri'][:, 0]; ufuk = b[4]+np.argmin(np.abs(tk))/24.; son = b[5]
    yum = lambda a, c, x: (lambda q: q*q*(3-2*q))(np.clip((x-a)/(c-a), 0, 1))
    def zarf(a, c, g, d): return yum(a, a+g, t)*(1-yum(c-d, c, t))
    def gurultu(lo, hi, der=4): return sosfilt(butter(der, [lo, hi], 'band', fs=SR, output='sos'), rng.standard_normal(N))
    def ekle(x, pan=0., k=1.):
        nonlocal L, R; L += k*x*np.cos((pan+1)*np.pi/4); R += k*x*np.sin((pan+1)*np.pi/4)
    # 1) zemin uğultusu: yarıçapa göre güçlenen kütleçekim "ağırlığı"
    r = np.concatenate([np.linalg.norm(Z[f'{a}_X'][:-1], axis=1) for a in Z['adlar']]); rt = np.interp(t, np.arange(len(r))/24., r); yak = np.clip(np.log(170/rt)/np.log(170/.9), 0, 1)
    icerde = yum(ufuk-.05, ufuk+.15, t); canli = 1-yum(son-.02, son+.03, t)
    lfo = 1+.35*np.sin(2*np.pi*.07*t)+.2*np.sin(2*np.pi*.113*t+1)
    g = gurultu(22, 70); g /= g.std(); ekle(g*(.02+.075*yak**1.6)*lfo*canli*(1-.75*icerde))
    for f0, p, k in ((36.7, -.3, .045), (55.0, .3, .038), (73.6, 0, .026)):
        ph = 2*np.pi*np.cumsum(f0*(1-.35*yum(b[4]+4, ufuk, t))*(1+.002*np.sin(2*np.pi*.21*t+f0)))/SR; ekle(np.tanh(1.8*(np.sin(ph+.6*np.sin(ph*.5))+.55*np.sin(2*ph+.4)+.38*np.sin(3*ph+.9*np.sin(2*np.pi*.05*t))+.22*np.sin(5*ph)))*(.35+.9*yak)*canli*zarf(.3, son+.05, 5, .05)*(1-.6*icerde), p, k)
    # 2) uzak, cam gibi katman: seyrek açık beşliler
    def ped(a, c, fs, k, ata=3.5, sal=4.):
        for i, f in enumerate(fs):
            for d in (-.13, .11): x = sum(np.sin(2*np.pi*(f*h+d*h)*t+rng.uniform(0, 6.28))/h**2.1 for h in (1, 2, 3, 4)); ekle(x*zarf(a, c, ata, sal)*(1+.25*np.sin(2*np.pi*(.09+.03*i)*t+i)), np.clip((i-1.5)*.45+d*2, -1, 1), k)
    ped(1.0, b[1]+3, (146.83, 220.0, 329.63), .060); ped(b[1]-1.0, b[2]+2.5, (116.54, 174.61, 261.63, 349.23), .062); ped(b[2]-.5, b[3]+2, (98.0, 146.83, 220.0, 293.66), .058); ped(b[3]-.5, b[4]+3, (92.5, 138.59, 207.65, 311.13), .052)
    # 3) bas vuruşlar: kesmelerde
    for tv, k in ((b[1], .36), (b[2], .27), (b[3], .34), (b[4], .42)):
        q = np.clip(t-tv, 0, None); a = (t >= tv); ekle(a*np.sin(2*np.pi*(27*q+34*(1-np.exp(-q*5))/5))*np.exp(-q*1.05)*np.minimum(q*120, 1), 0, k); ekle(a*sosfilt(butter(2, 260, fs=SR, output='sos'), rng.standard_normal(N))*np.exp(-q*3.0)*np.minimum(q*200, 1), 0, k*.45)
    # 4) sondanın telemetri sinyali: düşerken kırmızıya kayar ve seyrelir, ufukta susar
    tp = b[2]+1.0; s0 = b[4]
    while tp < ufuk-.05:
        x = max(tp-s0, 0)/(ufuk-s0); z = (1-x)**.8*.98+.02; f = 1480*z; dur = .055/np.sqrt(z); i0 = int(tp*SR); m = int(min(dur*6, 1.2)*SR); q = np.arange(m)/SR; e = np.minimum(q*400, 1)*np.exp(-np.maximum(q-dur, 0)*30/np.sqrt(1/z)); p = np.sin(2*np.pi*f*q)*e*.030
        i1 = min(i0+m, N); L[i0:i1] += p[:i1-i0]*.8; R[i0:i1] += p[:i1-i0]*.55; tp += .93/np.maximum(z, .05)**.62
    # 5) düşüş: sürekli alçalan Shepard tonu + rüzgâr gibi gaz
    w = zarf(b[4]+1, ufuk+.06, 9, .08); ph0 = (t-b[4])/5.5
    for k in range(9):
        o = (k-ph0) % 9; f = 24*2**o; ekle(np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-((o-3.4)/1.7)**2)*w, (-1)**k*.35, .085)
    g = gurultu(180, 1400, 2); g /= g.std(); g2 = gurultu(1500, 6000, 2); g2 /= g2.std(); hz = np.exp(-((rt-12)/9)**2)*zarf(b[3], ufuk, 2, 1.0)
    ekle(g*hz*(1+.5*np.sin(2*np.pi*.31*t)), -.4, .055); ekle(g2*hz*(1+.5*np.sin(2*np.pi*.23*t+2)), .5, .016)
    # 6) ufkun içi: neredeyse sessizlik, kalp gibi iki vuruş, ince ışık tınısı ve son parlama
    tb = ufuk+1.6; ara = 1.25
    while tb < son-1.6:
        for d, k in ((0, .40), (.23, .27)): q = np.clip(t-tb-d, 0, None); ekle((t >= tb+d)*np.sin(2*np.pi*(46*q+4*(1-np.exp(-q*18))))*np.exp(-q*11)*np.minimum(q*200, 1), 0, k)
        tb += ara; ara *= .955
    ic = zarf(ufuk+.4, son+.02, 6, .02)
    for i, f in enumerate((1244.5, 1661.2, 1864.7, 2489.0)): ekle(np.sin(2*np.pi*f*(1+.0006*np.sin(2*np.pi*(.4+.1*i)*t))*t)*ic*(.5+.5*np.sin(2*np.pi*(.13+.05*i)*t+i)), (i-1.5)*.5, .013)
    y = yum(son-3.0, son, t)*canli; f = 60*2**(6.2*np.clip((t-son+3)/3, 0, 1)**1.7); g = gurultu(400, 9000, 2); g /= g.std(); ekle(g*y**2.4, 0, .30); ekle(np.sin(2*np.pi*np.cumsum(f)/SR)*y**1.6, 0, .30); ekle(np.sin(2*np.pi*np.cumsum(f*1.498)/SR)*y**2, .2, .15)
    # yankı (beyaz perde öncesi büyük boşluk; ufkun içinde kısılır)
    m = int(5.5*SR); q = np.arange(m)/SR; ir = np.stack([rng.standard_normal(m), rng.standard_normal(m)])*np.exp(-q*1.35); ir = np.stack([sosfilt(butter(1, 3200, fs=SR, output='sos'), x) for x in ir]); ir /= np.sqrt((ir**2).sum(1, keepdims=True)); ku = 1-.55*icerde
    yL = fftconvolve(L*ku, ir[0])[:N]; yR = fftconvolve(R*ku, ir[1])[:N]
    kes = 1-yum(son+.0, son+.06, t)*.93*(1-yum(son+1.2, son+2.5, t))      # parlamadan sonra gerçek sessizlik
    L = L+.30*yL*kes; R = R+.30*yR*kes
    # kapanış tınısı (başlık)
    for i, f in enumerate((73.42, 110.0, 146.83, 220.0)): x = np.sin(2*np.pi*f*t)*zarf(son+1.5, T, 2.2, 3.5); x = x+.35*np.sin(4*np.pi*f*t+i)*zarf(son+1.5, T, 2.2, 3.5); L += x*.05*(1-.15*i); R += x*.05*(.6+.12*i)
    S = np.stack([L, R], 1); S = np.tanh(S/np.percentile(np.abs(S), 99.95)*.95)*.89; fs = int(.4*SR); S[-fs:] *= np.linspace(1, 0, fs)[:, None]
    with wave.open(cikti, 'wb') as h: h.setnchannels(2); h.setsampwidth(2); h.setframerate(SR); h.writeframes((S*32767).astype('<i2').tobytes())
    print('ses', round(T, 2), 's; ufuk', round(ufuk, 2), 'son', round(son, 2), 'tepe', np.abs(S).max().round(3))
if __name__ == '__main__': main(sys.argv[1], sys.argv[2])
