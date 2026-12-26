"""Filmin müziği: Re Kürdi, 7/8 (devr-i hindi: 3+2+2), ölçü 2 saniye; halka 16 ölçüde bir tur atar.

Bütün armoni tek bir Re sesinin çevresinde döner. Ana ezgi bir ninni: önce ney, sonra yaylılar, müzik kutusu ve koro söyler.
Notalar MIDI olarak yazılır, orkestra sesleri MuseScore General ses bankasından okunur. python muzik.py klasor
"""
import math, os, subprocess, sys
import mido, numpy as np
SR, OL, E = 48000, 2.0, 2.0 / 7                                            # örnekleme, ölçü ve sekizlik (sn)
BANKA = os.environ.get("DEVRAN_SF", "/usr/share/sounds/sf3/MuseScore_General_Full.sf3"); FILM = 210.
D2, D3, D4, D5 = 38, 50, 62, 74
CAL = dict(keman=(17, 49), keman_h=(17, 48), tremolo=(17, 44), celli=(17, 42), bas=(17, 43), viyola=(17, 41), solo=(8, 40), pizz=(0, 45), korno=(17, 60), trombon=(17, 57), tuba=(17, 58), aah=(17, 52), ooh=(17, 53), arp=(0, 46), celesta=(0, 8), kutu=(0, 10), piyano=(8, 0), can=(0, 14), taiko=(0, 116), timpani=(0, 47), davul=(8, 116), cello_solo=(0, 42), ingiliz=(17, 69), vib=(0, 11))


class Dosya:
    """Bir çalgı grubunun MIDI dosyaları; olaylar saniye cinsinden. Kanal sayısı 15'i aşınca yeni dosyaya geçer."""
    def __init__(self, ad): self.ad, self.O, self.k, self.N = ad, [], {}, []
    def kanal(self, c):
        if c not in self.k:
            no, m = divmod(len(self.k), 15); n = [x for x in range(16) if x != 9][m]; self.k[c] = (no, n); b, p = CAL[c.split(".")[0]]
            while len(self.O) <= no: self.O.append([])
            self.O[no] += [(0., 0, mido.Message("control_change", channel=n, control=0, value=b)), (0., 1, mido.Message("program_change", channel=n, program=p)), (0., 2, mido.Message("control_change", channel=n, control=91, value=0)), (0., 2, mido.Message("control_change", channel=n, control=2, value=70))]
        return self.k[c]
    def nota(self, c, t, d, p, v=80): no, n = self.kanal(c); v = int(max(1, min(127, v))); self.N.append((no, n, int(p), t, t + max(d, .03), v))
    def akor(self, c, t, d, P, v=80, kay=0.):
        for i, p in enumerate(P): self.nota(c, t + kay * i, d - kay * i, p, v)
    def nuans(self, c, *N, no=2, adim=.04):
        """(zaman, 0..127) noktaları arasında şiddet eğrisi."""
        dn, n = self.kanal(c); T = [a for a, _ in N]; V = [b for _, b in N]; son = -1
        for t in np.arange(T[0], T[-1] + adim, adim):
            v = int(np.clip(np.interp(t, T, V), 1, 127))
            if v != son: self.O[dn].append((float(t), 3, mido.Message("control_change", channel=n, control=no, value=v))); son = v
    def bukum(self, c, t, yari): no, n = self.kanal(c); self.O[no].append((t, 3, mido.Message("pitchwheel", channel=n, pitch=int(max(-8191, min(8191, yari / 2 * 8191))))))
    def yaz(self, kls):
        Y, once = [], {}
        for no, n, p, a, b, v in sorted(self.N, key=lambda q: q[3]):       # aynı ses yeniden çalınırken öncekinin bitişi yenisini susturmasın
            k = (no, n, p); e = once.get(k)
            if e and e[4] > a - .012: e[4] = max(e[3] + .02, a - .012)
            once[k] = q = [no, n, p, a, b, v]; self.O[no].append(q)
        for no, O in enumerate(self.O):
            E_ = []
            for q in O:
                if isinstance(q, list): E_ += [(q[3], 5, mido.Message("note_on", channel=q[1], note=q[2], velocity=q[5])), (q[4], 4, mido.Message("note_off", channel=q[1], note=q[2], velocity=0))]
                else: E_.append(q)
            O = E_
            m = mido.MidiFile(ticks_per_beat=960); tr = mido.MidiTrack(); m.tracks.append(tr); tr.append(mido.MetaMessage("set_tempo", tempo=960000)); son = 0
            for t, _, o in sorted(O, key=lambda q: (q[0], q[1])): k = int(round(max(t, 0) * 1000)); tr.append(o.copy(time=k - son)); son = k
            tr.append(mido.Message("note_off", channel=15, note=1, time=max(0, int(FILM * 1000) - son))); y = f"{kls}/{self.ad}_{no}.mid"; m.save(y); Y.append(y)
        return Y


# ---------------------------------------------------------------- malzeme
NINNI = [[(69, 3), (70, 2), (69, 2)], [(67, 3), (65, 2), (67, 2)], [(69, 7)], [(74, 3), (72, 2), (70, 2)], [(69, 3), (67, 2), (65, 2)], [(67, 3), (65, 2), (63, 2)], [(65, 3), (63, 4)], [(62, 7)]]
Dm, Bb, Gm, Eb, Cm, F, C = (62, 65, 69), (58, 62, 65), (55, 58, 62), (63, 67, 70), (60, 63, 67), (65, 69, 72), (60, 64, 67)
DON = (0, 2, 3, 4, 3, 2, 1)                                                # dönen motif: arpejin basamakları


def arpej(P, n=6):
    """Akorun seslerini Re3'ten yukarı dizer."""
    s = sorted({p % 12 for p in P}); o = []; q = 50 + (P[0] - 50) % 12 if (P[0] - 50) % 12 < 8 else 38 + (P[0] - 38) % 12
    while len(o) < n:
        if q % 12 in s: o.append(q)
        q += 1
    return o


def dongu(D, c, o0, akorlar, v=60, sekiz=7, okt=0, uz=1.6, kay=1):
    """Dönen motif: her ölçüde bir basamak kayar; aynı yedi ses hiç aynı yerden başlamaz."""
    for i, P in enumerate(akorlar):
        a = arpej(P)
        for k in range(sekiz): d = DON[(k + i * kay) % 7]; D.nota(c, (o0 + i) * OL + k * OL / sekiz, uz * OL / sekiz, a[d] + okt, v + (12 if k == 0 else 6 if k * 7 // sekiz in (3, 5) else 0) + (k * 5 + i * 3) % 7 - 3)


def ezgi(D, c, o0, olculer, v=84, okt=0, kat=1., bag=1.02):
    t = o0 * OL
    for m in olculer:
        for p, s in m: D.nota(c, t, s * E * kat * bag, p + okt, v); t += s * E * kat


def yaz(kls):
    Y, K, N, A, V, Q = Dosya("yayli"), Dosya("koro"), Dosya("nefesli"), Dosya("arp"), Dosya("vurmali"), Dosya("kutu")
    # --- a (0-8): karanlık, göz açılır
    K.akor("ooh", 4.6, 14., (50, 57), 60); K.akor("ooh", 8.0, 10.4, (62,), 56); K.akor("aah", 11.4, 6.8, (53, 57, 62, 65), 66); K.nuans("ooh", (4.6, 1), (8, 40), (12, 70), (15, 52), (18.2, 12)); K.nuans("aah", (11.4, 1), (13.0, 74), (15., 58), (18.2, 6))
    Y.akor("bas", 9.4, 9.0, (26, 38), 80); Y.nuans("bas", (9.4, 1), (12., 96), (14, 62), (18.4, 20)); Y.akor("keman", 10.6, 7.6, (69, 74, 77), 70); Y.nuans("keman", (10.6, 1), (12.4, 70), (15, 46), (18.2, 8)); Y.akor("celli.a", 10.8, 7.4, (45, 50), 70); Y.nuans("celli.a", (10.8, 1), (12.2, 84), (18.2, 14))
    # --- b (9-15): gemi, dönen motif başlar
    H = (Dm, Dm, Bb, Gm, Bb, Cm, Eb); dongu(A, "arp", 9, H, 58); dongu(Y, "pizz", 11, H[2:], 46, okt=0); [A.akor("piyano", (9 + i) * OL, OL * 1.4, (38, 26) if i % 2 == 0 else (45,), 44 + 3 * i) for i in range(7)]
    for i, P in enumerate(H[2:]): Y.akor("keman", (11 + i) * OL, OL * 1.06, [p + 12 for p in P], 72); Y.akor("celli", (11 + i) * OL, OL * 1.06, (50, 57 if P in (Dm, Bb, F) else 55), 72)
    Y.nuans("keman", (22, 1), (25, 34), (28.4, 60), (31.4, 104), (32.05, 88)); Y.nuans("celli", (22, 1), (26, 46), (31.4, 108), (32.05, 96)); [N.nota("korno", 26. + i * OL * .5 * 2, OL * 1.02, p, 78) for i, p in enumerate((57, 58, 60))]; N.nuans("korno", (26, 1), (28, 42), (31.6, 104), (32., 84))
    # --- c (16-22): ezgi bütün orkestrada; son sesi bir sonraki çekime düşer
    H = (Dm, Gm, Dm, Bb, Dm, Eb, Eb); Bs = (38, 38, 38, 34, 38, 39, 39)
    for o, v in ((0, 92), (12, 84)): ezgi(Y, "keman.c", 16, NINNI[:7], v, o)
    Y.nuans("keman.c", (32, 86), (34, 98), (37, 92), (38.2, 118), (42, 108), (45.9, 112)); ezgi(N, "korno.c", 16, NINNI[:7], 80, -12); N.nuans("korno.c", (32, 60), (38, 104), (45.9, 96))
    for i, P in enumerate(H): t = (16 + i) * OL; Y.akor("viyola", t, OL * 1.03, [p for p in P], 78); Y.akor("celli.c", t, OL * 1.03, (Bs[i] + 12, Bs[i] + 19 if P not in (Eb,) else Bs[i] + 19), 86); Y.akor("bas.c", t, OL * 1.02, (Bs[i], Bs[i] - 12 if Bs[i] > 36 else Bs[i]), 92); K.akor("aah.c", t, OL * 1.04, [p for p in P] + [P[0] - 12], 70); N.akor("trombon", t, OL * .98, (Bs[i] + 12, Bs[i] + 19), 66)
    for c, D in (("viyola", Y), ("celli.c", Y), ("bas.c", Y), ("aah.c", K), ("trombon", N)): D.nuans(c, (32, 74), (37, 80), (38.4, 104), (43, 88), (45.9, 104))
    dongu(A, "arp", 16, H, 70); dongu(A, "piyano", 16, H, 48, okt=12); dongu(Y, "pizz", 16, H, 62); dongu(Y, "keman_h", 16, H, 52, sekiz=14, okt=12, uz=.7); Y.nuans("keman_h", (32, 46), (38, 78), (46, 66))
    # --- d (23-27): boşluk
    Y.akor("keman.d", 46., 9.6, (74, 86), 60); Y.nuans("keman.d", (46, 74), (47.5, 26), (53, 34), (55.8, 4)); Y.akor("bas.d", 46., 9.4, (26, 38), 96); Y.nuans("bas.d", (46, 118), (48, 60), (55.6, 10)); K.akor("ooh.d", 46.2, 9.2, (50, 57, 62), 56); K.nuans("ooh.d", (46.2, 52), (49, 26), (55.4, 3))
    for t, p, v in ((46., 74, 66), (47.14, 81, 44), (48.86, 77, 48), (50., 74, 40), (51.14, 69, 52), (52.86, 70, 44), (53.72, 69, 40), (54.86, 62, 48)): A.nota("piyano", t, 3.2, p, v); Q.nota("celesta", t + .02, 2.5, p + 12, v * .5)
    # --- e (28-32): bahçeler, ılık majör
    H = (F, C, Dm, Bb, C); dongu(A, "arp", 28, H, 60, okt=0, kay=2); L = [[(69, 3), (72, 4)], [(67, 3), (64, 2), (67, 2)], [(65, 3), (69, 2), (74, 2)], [(74, 3), (72, 2), (70, 2)], [(67, 7)]]; ezgi(Y, "solo", 28, L, 74, 0); ezgi(N, "ingiliz", 28, L, 62, -12); N.nuans("ingiliz", (56, 20), (60, 60), (64, 66), (66, 20))
    for i, (P, b) in enumerate(zip(H, (41, 40, 38, 34, 36))): Y.akor("keman.e", (28 + i) * OL, OL * 1.05, P, 64); Y.nota("celli.e", (28 + i) * OL, OL * 1.05, b, 70); Y.nota("pizz", (28 + i) * OL, .5, b, 62)
    Y.nuans("keman.e", (56, 10), (58, 44), (63, 58), (66, 24)); Y.nuans("celli.e", (56, 16), (60, 60), (66, 40))
    # --- f (33-38): alçak uçuş, alçak yaylılar ve davullar
    alt = ((38, 38, 38, 39, 38, 38, 36), (38, 38, 41, 39, 38, 36, 38), (39, 39, 39, 41, 39, 39, 38), (39, 39, 43, 41, 39, 38, 39), (36, 36, 36, 38, 36, 36, 34), (39, 39, 39, 41, 43, 45, 46)); H = (Dm, Dm, Eb, Eb, Cm, Eb)
    for i, q in enumerate(alt):
        t = (33 + i) * OL
        for k, p in enumerate(q): v = 96 if k in (0, 3, 5) else 70; Y.nota("celli.f", t + k * E, E * .62, p + 12, v); Y.nota("bas.f", t + k * E, E * .62, p, v); Y.nota("keman_h", t + k * E, E * .5, p + 24, v - 22); Y.nota("keman_h", t + (k + .5) * E, E * .4, p + 24, v - 34)
        Y.akor("tremolo", t, OL * 1.04, [p + 12 for p in H[i]], 70); N.akor("korno.f", t, OL * 1.0, [p - (12 if p > 64 else 0) for p in H[i]][:2] + [H[i][0] - 12], 84); N.akor("trombon", t, OL * .9, (q[0] + 12, q[0] + 19), 80)
    Y.nuans("celli.f", (66, 86), (74, 104), (77.9, 122)); Y.nuans("bas.f", (66, 90), (77.9, 122)); Y.nuans("keman_h", (66, 60), (72, 84), (77.9, 112)); Y.nuans("tremolo", (66, 18), (70, 50), (77.4, 116), (78, 100)); N.nuans("korno.f", (66, 30), (70, 70), (72, 60), (77.6, 120), (78, 90)); N.nuans("trombon", (66, 40), (74, 80), (77.6, 114), (78, 60))
    # --- g (39-45): müzik kutusunda ninni
    t = 79.2
    for i, m in enumerate(NINNI[:6]):
        for p, s in m: Q.nota("kutu", t, 2.6, p + 12, 62 - 2 * i); (s >= 3) and Q.nota("kutu", t + .015, 2.2, (50, 55, 50, 58, 50, 51)[i] + 12, 38); t += s * E * (1.02 + .035 * i)
    K.akor("ooh.g", 84., 8.4, (50, 57), 46); K.nuans("ooh.g", (84, 1), (88, 26), (92, 44)); Y.akor("celli.g", 86.5, 5.6, (38, 51), 70); Y.nuans("celli.g", (86.5, 1), (91.4, 66), (92, 40))
    # --- h (46-57): nehir; koro ezgiyi yarı hızda söyler, halka kapanınca Re majör
    Dj = (62, 66, 69); H = (Dm, Dm, Bb, Bb, F, F, Gm, Gm, Eb, Dj, Dj, Dj); dongu(A, "arp", 46, H, 58, sekiz=14, uz=2.6); dongu(Q, "celesta", 48, H[2:], 34, okt=24); dongu(Q, "vib", 50, H[4:], 34, okt=12, uz=2.4)
    B = (38, 38, 34, 34, 41, 41, 43, 43, 39, 38, 38, 38); X = [(69, 74), (69, 77), (70, 74), (65, 74), (69, 77), (72, 77), (70, 79), (74, 79), (75, 79), (78, 86), (81, 86), (78, 86)]
    for i, P in enumerate(H): t = (46 + i) * OL; Y.akor("keman.h", t, OL * 1.06, X[i], 78); Y.akor("viyola", t, OL * 1.05, P, 70); Y.akor("celli.h", t, OL * 1.05, (B[i], B[i] + 12), 80); Y.nota("bas.h", t, OL * 1.05, 38 if i not in (2, 3) else 34, 84); K.akor("aah.h", t, OL * 1.05, [p for p in P] + ([p + 12 for p in P[1:]] if i >= 9 else []), 72)
    u = [(69, 6), (70, 4), (69, 4), (67, 6), (65, 4), (67, 4), (69, 14), (74, 6), (72, 4), (70, 4), (69, 7), (67, 7)]; t = 94.
    for p, s in u:
        if t < 109.9: K.nota("ooh.h", t, s * E * 1.03, p, 86); N.nota("korno.h", t, s * E * 1.03, p - 12, 64)
        t += s * E
    N.akor("korno.h", 110., 5.6, (50, 57, 62, 66), 92); N.akor("trombon", 110., 5.4, (38, 45, 50), 80); [A.nota("arp", 110. + k * .055, 4., p, 78 - k) for k, p in enumerate((38, 45, 50, 57, 62, 66, 69, 74, 78, 81, 86, 90, 93))]; Q.akor("can", 110., 5., (62, 74), 54)
    env = lambda a, b, c, d: ((92, a), (98, b), (104, b + 8), (108, c), (110.05, d), (112.6, d - 10), (116.1, 6))
    for c, q in (("keman.h", (8, 38, 74, 116)), ("viyola", (8, 40, 70, 104)), ("celli.h", (16, 50, 78, 112)), ("bas.h", (20, 52, 80, 116))): Y.nuans(c, *env(*q))
    K.nuans("aah.h", *env(4, 26, 64, 120)); K.nuans("ooh.h", (93.9, 20), (97, 70), (104, 78), (109.9, 96)); N.nuans("korno.h", (93.9, 6), (100, 38), (108, 70), (110.05, 116), (113, 90), (116, 10)); N.nuans("trombon", (109.8, 40), (110.1, 104), (116, 8))
    # --- i (58-64): gelgit; yarım ses yarım ses gerilir
    kok = (38, 38, 39, 39, 41, 42, 43)
    for i, q in enumerate(kok):
        t = (58 + i) * OL; Y.akor("tremolo", t, OL * 1.05, (q + 24, q + 25, q + 31, q + 36), 82); Y.akor("bas.i", t, OL * 1.02, (q, q - 12 if q > 40 else q), 96); N.akor("trombon", t, OL * .96, (q + 1, q + 12), 92); N.akor("tuba", t, OL * .96, (q,), 92); N.akor("korno.i", t + 3 * E, OL - 3 * E, (q + 24, q + 25), 88)
        for k in range(7): Y.nota("celli.f", t + k * E, E * .6, q + 12 + (1 if k in (3, 6) else 0), 104 if k in (0, 3, 5) else 78); Y.nota("keman_h", t + k * E, E * .5, q + 24 + (0, 1, 0, 6, 1, 0, 1)[k], 80); Y.nota("keman_h", t + (k + .5) * E, E * .4, q + 25, 64)
        K.akor("aah.i", t, OL * 1.04, (q + 24, q + 25, q + 30), 84)
    for c, D, a, b in (("tremolo", Y, 40, 122), ("bas.i", Y, 70, 124), ("celli.f", Y, 80, 124), ("keman_h", Y, 50, 118), ("trombon", N, 40, 122), ("tuba", N, 60, 120), ("korno.i", N, 40, 124), ("aah.i", K, 14, 110)): D.nuans(c, (116, a), (122, (a + b) * .5), (129.7, b), (130, b * .6))
    # --- j (65-70): müzik kutusu bozulur
    t = 130.6; v = 58
    for i, m in enumerate(NINNI[:4]):
        for p, s in m: Q.nota("kutu.j", t, 2.4, p + 12, v); Q.nota("kutu.k", t + .03, 2.4, p + 11 + (i > 1), 22 + 5 * i); t += s * E * (1.12 + .10 * i); v -= 1
    [Q.bukum("kutu.j", x, -.05 - 1.7 * ((x - 130) / 12) ** 2 + .12 * math.sin(x * 3.1)) for x in np.arange(130.5, 142, .05)]; Y.akor("tremolo", 134., 8.0, (62, 63, 68), 74); Y.nuans("tremolo", (134, 1), (138, 34), (141.8, 112), (142, 90)); Y.akor("bas.j", 130., 12., (26, 38), 90); Y.nuans("bas.j", (130, 60), (136, 54), (141.8, 118)); K.akor("aah.j", 136., 6.0, (50, 51, 57, 63), 70); K.nuans("aah.j", (136, 1), (141.8, 98), (142, 70))
    # --- k (71-78): düşüş; motorlar susunca her şey susar (148,57)
    H = (Dm, Bb, Eb); B = (38, 34, 39); son = 148.0 + 2 * E
    for i, P in enumerate(H):
        t = (71 + i) * OL; Y.akor("keman.k", t, OL * 1.03, [p + 12 for p in P], 98); Y.akor("viyola", t, OL * 1.03, P, 90); Y.akor("bas.k", t, OL, (B[i], B[i] - 12 if B[i] > 37 else B[i]), 110); N.akor("korno.k", t, OL * .98, [p for p in P], 104); N.akor("trombon", t, OL * .96, (B[i], B[i] + 7, B[i] + 12), 104); N.akor("tuba", t, OL * .96, (B[i],), 100); K.akor("aah.k", t, OL * 1.03, [p for p in P] + [P[0] + 12], 96)
        for k in range(7): q = B[i] + 12 + (1 if k == 3 else 0); Y.nota("celli.f", t + k * E, E * .6, q, 110 if k in (0, 3, 5) else 84); Y.nota("keman_h", t + k * E, E * .5, q + 12, 86); Y.nota("keman_h", t + (k + .5) * E, E * .4, q + 12, 70)
    for k in range(3): Y.akor("celli.f", 148. + k * E, E * (.6 if k < 2 else .35), (50, 38), 118); N.akor("korno.k", 148. + k * E, E * .5, (62, 65, 69), 116); N.akor("trombon", 148. + k * E, E * .5, (38, 45, 50), 116); Y.akor("bas.k", 148. + k * E, E * .5, (26, 38), 120); Y.akor("keman_h", 148 + k * E, E * .4, (74, 77, 81), 100)
    for c, D in (("keman.k", Y), ("viyola", Y), ("bas.k", Y), ("celli.f", Y), ("keman_h", Y), ("korno.k", N), ("trombon", N), ("tuba", N), ("aah.k", K)): D.nuans(c, (142, 104), (145, 112), (147.9, 126), (148.6, 126))
    Y.akor("keman.k2", 153., 5.4, (86, 93), 50); Y.nuans("keman.k2", (153, 1), (157, 30), (158.4, 16))
    # --- l (79-87): evren kapanır; sesler iki uçtan orta Re'ye yürür
    S = [(26, 38, 50, 57, 62, 69, 77, 86), (34, 41, 50, 58, 65, 70, 77, 86), (41, 48, 53, 60, 65, 69, 77, 84), (43, 50, 55, 58, 62, 70, 74, 82), (45, 50, 57, 62, 65, 69, 74, 81), (51, 55, 58, 63, 67, 70, 75, 79), (55, 57, 62, 65, 69, 74, 77), (62, 69, 74), (74,)]
    for i, P in enumerate(S): t = (79 + i) * OL; L_ = OL * (1.08 if i < 8 else .72); K.akor("aah.l", t, L_, [p for p in P if 48 <= p <= 82], 84); Y.akor("keman.l", t, L_, [p for p in P if p >= 60], 78); Y.akor("celli.l", t, L_, [p for p in P if 36 <= p < 60], 80); [Y.nota("bas.l", t, L_, p, 84) for p in P if p < 46]
    for c, D, a, b in (("aah.l", K, 34, 108), ("keman.l", Y, 30, 100), ("celli.l", Y, 40, 104), ("bas.l", Y, 50, 108)): D.nuans(c, (158, 6), (160, a), (165, b), (169, b * .8), (172.5, b * .42), (174.6, 12), (175.5, 1))
    # --- m (88-95): dışarıdan; motif yavaşlar, pesleşir, söner
    x, d = 177.2, .30; a = arpej(Dm)
    for k in range(26):
        if x > 191: break
        A.nota("arp.m", x, 3.5, a[DON[k % 7]] + 12, 70 - k * 1.6); A.nota("piyano.m", x, 3.5, a[DON[k % 7]], 46 - k); x += d; d *= 1.125
    for c in ("arp.m", "piyano.m"): [A.bukum(c, q, -1.95 * ((q - 177) / 14.5) ** 1.5) for q in np.arange(177, 191.6, .05)]
    Y.akor("bas.m", 176.4, 15.6, (26, 38), 80); Y.nuans("bas.m", (176.4, 1), (179, 60), (186, 44), (192, 14)); K.akor("ooh.m", 179., 13., (50, 57), 50); K.nuans("ooh.m", (179, 1), (183, 40), (192.4, 4)); Y.akor("keman.m", 180., 11.6, (81, 86), 46); Y.nuans("keman.m", (180, 1), (185, 26), (191.6, 2))
    # --- n (96-101): göz kapanır
    Y.akor("celli.n", 192.4, 11.6, (38, 50, 57), 74); Y.nuans("celli.n", (192.4, 1), (195, 56), (199, 44), (204, 1)); K.akor("ooh.n", 193., 10.6, (50, 57, 62), 54); K.nuans("ooh.n", (193, 1), (196.5, 46), (200, 32), (203.6, 1)); [A.nota("arp.n", t, 5., p, v) for t, p, v in ((196., 50, 52), (196.29, 57, 44), (196.57, 62, 46), (200., 38, 60), (200.02, 26, 50), (200.29, 50, 40))]; Q.nota("kutu.n", 201.72, 4., 86, 34)
    # --- vurmalılar
    def usul(o0, n, v, dolu=False, son_=None):
        for i in range(n):
            for k, (p, g) in {0: (38, 1.), 3: (38, .82), 5: (43, .66), **({1: (45, .34), 2: (45, .40), 4: (45, .44), 6: (45, .5)} if dolu else {})}.items():
                t = (o0 + i) * OL + k * E
                if son_ is None or t < son_ - .01: V.nota("taiko", t, 1.5, p, v * g); (k == 0) and V.nota("davul", t, 2., 36, v * .95)
    usul(16, 7, 78); usul(33, 3, 84, True); usul(36, 3, 100, True); usul(58, 4, 92, True); usul(62, 3, 112, True); usul(71, 4, 118, True, son); [V.nota("davul", t, 3., 36, v) for t, v in ((12., 90), (32., 112), (46., 100), (110., 118), (116., 104), (148. + 2 * E, 124))]; V.nota("taiko", 148. + 2 * E, 2., 36, 124)
    for t0, t1, v0, v1, p in ((29.4, 32., 20, 92, 38), (75.6, 78., 20, 104, 38), (107.4, 110., 14, 96, 38), (126., 130., 20, 112, 39), (139.6, 142., 16, 110, 38)):
        q = t0
        while q < t1 - .03: V.nota("timpani", q, .3, p, v0 + (v1 - v0) * ((q - t0) / (t1 - t0)) ** 1.6); q += .078
    for t, p, v in ((32., 38, 104), (46., 38, 88), (110., 38, 112), (116., 39, 104), (142., 38, 116), (144., 34 + 12, 110), (146., 39, 112)): V.nota("timpani", t, 2.4, p, v)
    return [y for d in (Y, K, N, A, V, Q) for y in d.yaz(kls)]


def seslendir(mid):
    wav = mid[:-4] + ".wav"; subprocess.run(["fluidsynth", "-q", "-n", "-i", "-R", "0", "-C", "0", "-g", "0.5", "-r", str(SR), "-O", "float", "-o", "synth.polyphony=512", "-o", "synth.cpu-cores=2", "-F", wav, BANKA, mid], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return wav


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    kls = sys.argv[1]; os.makedirs(kls, exist_ok=True); M = yaz(kls)
    with ThreadPoolExecutor(3) as p: print(list(p.map(seslendir, M)))
