"""Ozgun muzik ve efektler: tamami sentez. Kullanim: python ses.py CIKTI.wav"""
import sys, numpy as np
from scipy.signal import fftconvolve, butter, sosfilt
from scipy.io import wavfile

SR = 48000
SURE = 36.0
T_RENDER = 17.5      # "Rendered" dugmesine tiklama
T_BELIRME = 17.625   # kara deligin goruntu alaninda belirdigi kare (423)
T_FINAL = 24.5       # final cekiminin basi
T_GIRIS = 27.9       # kara deligin kadraja girisi
N = int(SR * SURE)
rng = np.random.default_rng(52)
L = np.zeros((N, 2), np.float64)      # kuru
Y = np.zeros((N, 2), np.float64)      # yankiya giden

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
def suz(x, tip, f, der=2): return sosfilt(butter(der, f, tip, fs=SR, output='sos'), x, axis=0)

def ekle(x, t, kazanc=1.0, pan=0.0, yanki=0.3):
    i = int(t * SR)
    if i >= N: return
    x = x[:N - i] * kazanc
    s = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)], 1)
    L[i:i + len(x)] += s * (1 - yanki * 0.5); Y[i:i + len(x)] += s * yanki

def zarf(n, a, r):
    e = np.ones(n); a = int(a * SR); r = int(r * SR)
    e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    e[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return e

def org(m, sure, a=0.8, r=1.5, parlak=1.0):
    """Boru orgu: birkac boru sirasi + hafif titresim ve nefes."""
    n = int(sure * SR); t = np.arange(n) / SR; f = hz(m); x = np.zeros(n)
    for kat, g in [(0.5, 0.35), (1, 1.0), (2, 0.62 * parlak), (3, 0.26 * parlak), (4, 0.30 * parlak), (6, 0.10 * parlak), (8, 0.09 * parlak)]:
        for d in (-1.6, 1.3):
            ff = f * kat * 2 ** (d / 1200)
            if ff > 9000: continue
            x += g * 0.5 * np.sin(2 * np.pi * ff * t + rng.uniform(0, 6.28) + 0.05 * np.sin(2 * np.pi * 5.1 * t + kat))
    return x * zarf(n, a, r)

def cimbiz(m, sure=1.6, ton=1.0):
    n = int(sure * SR); t = np.arange(n) / SR; f = hz(m)
    x = np.sin(2 * np.pi * f * t + 1.1 * ton * np.exp(-t * 9) * np.sin(2 * np.pi * 2 * f * t))
    x += 0.22 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 7)
    return x * np.exp(-t * 3.2) * np.minimum(1, t / 0.004)

def tik(parlak=1.0):
    n = int(0.07 * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 2350 * t) * np.exp(-t * 130) + 0.5 * np.sin(2 * np.pi * 5200 * t) * np.exp(-t * 260) * parlak
    return x + 0.25 * rng.normal(size=n) * np.exp(-t * 500)

def darbe(g=1.0, sure=4.0):
    n = int(sure * SR); t = np.arange(n) / SR
    f = 34 + 62 * np.exp(-t * 11)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.25)
    v = suz(rng.normal(size=n), 'low', 260) * np.exp(-t * 6) * 1.8
    return np.tanh((x + v * 0.6) * 1.7 * g)

# --- Armoni: re minor cevresinde, 3 sn'lik olculer ------------------------------
AKOR = [  # (bas, ust sesler)
    (38, [62, 65, 69, 76]), (34, [62, 65, 70, 74]), (41, [60, 65, 69, 72]), (36, [60, 64, 67, 74]),
    (38, [62, 65, 69, 77]), (43, [62, 67, 70, 74]), (34, [62, 65, 70, 77]), (33, [61, 64, 69, 76]),
]
for b in range(8):                                   # 0 - 24 sn: yapim bolumu
    t0 = b * 3.0; bas, ust = AKOR[b]; yuk = 0.35 + 0.65 * b / 7
    ekle(org(bas, 3.9, 0.7, 1.2, 0.4), t0, 0.10 + 0.05 * yuk, 0, 0.35)
    for j, m in enumerate(ust): ekle(org(m, 3.9, 1.0, 1.3, 0.25 + 0.4 * yuk), t0, 0.018 + 0.030 * yuk, (-0.5, 0.4, -0.2, 0.6)[j], 0.6)
    sira = [0, 2, 1, 3, 2, 1]
    for q in range(6):
        m = ust[sira[q]] + (12 if q % 2 and b > 2 else 0)
        ekle(cimbiz(m, 1.7, 0.6 + yuk), t0 + q * 0.5, 0.075 * (0.55 + 0.6 * yuk), 0.55 * (-1) ** q, 0.65)
        if b > 3: ekle(cimbiz(m + 12, 1.0, 0.5), t0 + q * 0.5 + 0.25, 0.022 * yuk, -0.6 * (-1) ** q, 0.75)
for s in range(0, 24): ekle(tik(), s * 1.0, 0.10 + 0.0025 * s, 0.15 * (-1) ** s, 0.35)     # saat
for s in (12, 14, 16, 18, 20, 21, 22, 23): ekle(darbe(0.5, 1.6), s, 0.20, 0, 0.25)

# Tiklama sesleri: duzen degisimleri ve "Rendered" dugmesi
for tt in (4.5, 8.5, 14.5): ekle(tik(0.3), tt, 0.22, 0.2, 0.15)
ekle(tik(1.4), T_RENDER, 0.55, 0.5, 0.25); ekle(darbe(0.9, 3.0), T_BELIRME, 0.42, 0, 0.45)

# Finale tirmanis ve emilme
n = int(3.0 * SR); t = np.linspace(0, 1, n)
h = rng.normal(size=n); ruz = np.zeros(n)
for i in range(12):
    a, b_ = i * n // 12, (i + 1) * n // 12
    ruz[a:b_] = suz(h[max(0, a - 2000):b_], 'band', [200 + 260 * i, 500 + 520 * i])[-(b_ - a):]
ekle(ruz * t ** 3 * np.minimum(1, (1 - t) * 40), T_FINAL - 3.0, 0.20, 0, 0.4)

# --- Uzay: derin ugultu ve sessizlik ---------------------------------------------
n = int(4.2 * SR); t = np.arange(n) / SR
ug = np.sin(2 * np.pi * 36.7 * t) + 0.5 * np.sin(2 * np.pi * 55.1 * t + 1) + 0.6 * suz(rng.normal(size=n), 'low', 120)
ekle(ug * zarf(n, 1.0, 0.8), T_FINAL - 0.2, 0.13, 0, 0.4)
for q, m in enumerate((74, 81, 77)): ekle(cimbiz(m, 2.5, 0.4), T_FINAL + 0.6 + q * 0.7, 0.075, (-0.4, 0.4, 0)[q], 0.9)

# --- Kara delik: org + darbeler --------------------------------------------------
OLCU = 2.0
FINAL = [(T_GIRIS, OLCU, 26, [50, 57, 62, 65, 69, 74]), (T_GIRIS + OLCU, OLCU, 34, [50, 58, 62, 65, 70, 77]),
         (T_GIRIS + 2 * OLCU, OLCU, 31, [50, 55, 62, 67, 70, 79]), (T_GIRIS + 3 * OLCU, OLCU, 26, [50, 57, 62, 66, 69, 74, 78])]
for i, (t0, d, bas, ust) in enumerate(FINAL):
    ekle(darbe(1.15, 4.5), t0, 0.62, 0, 0.5)
    ekle(darbe(0.7, 2.0), t0 + OLCU / 2, 0.26, 0, 0.35)
    ekle(org(bas, d + 1.0, 0.05, 1.0, 0.8), t0, 0.17, 0, 0.35); ekle(org(bas + 12, d + 1.0, 0.08, 1.0, 1.0), t0, 0.13, 0, 0.4)
    for j, m in enumerate(ust): ekle(org(m, d + 1.1, 0.12, 1.1, 1.25), t0, 0.062, 0.7 * np.sin(j * 2.4), 0.65)
    for q in range(int(d / 0.25)):
        ekle(cimbiz(ust[2 + (q * 2) % (len(ust) - 2)] + 12, 1.2, 1.2), t0 + q * 0.25, 0.042, 0.6 * (-1) ** q, 0.75)
for s in range(12): ekle(tik(), T_GIRIS - 3 + s, 0.11, 0.2 * (-1) ** s, 0.4)

# --- Yanki, bas temizligi, sinirlama ---------------------------------------------
n = int(3.4 * SR); t = np.arange(n) / SR
ir = rng.normal(size=(n, 2)) * np.exp(-t * 1.9)[:, None]
ir = suz(suz(ir, 'low', 5200, 1), 'high', 140, 1); ir /= np.sqrt((ir ** 2).sum(0))
islak = np.stack([fftconvolve(Y[:, c], ir[:, c])[:N] for c in (0, 1)], 1)
m = suz(L + 0.95 * islak, 'high', 24)
m = suz(m, 'low', 15000, 1)
t = np.arange(N) / SR
m *= np.interp(t, [0, 9, 20, T_FINAL, T_GIRIS], [2.1, 1.9, 1.35, 1.15, 1.0])[:, None]
m *= (np.clip(t / 0.4, 0, 1) * np.clip((SURE - t) / 1.6, 0, 1) ** 1.3)[:, None]
m = np.tanh(m / np.percentile(np.abs(m), 99.7) * 0.80)
m *= 0.93 / np.abs(m).max()
wavfile.write(sys.argv[1], SR, (m * 32767).astype(np.int16))
