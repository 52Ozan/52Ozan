"""Uc ornek Shorts: python3 make.py <saat|sakarya|taarruz> [stills|audio|full]"""
import os, sys
import engine as E
from engine import Shot, Source, Caption, Stamp, Quote, Big, Tag
import music as M

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "img")
OUT = os.path.join(HERE, "out")
CAP_Y = 1250


def S(name, **kw):
    for ext in (".jpg", ".png"):
        p = os.path.join(IMG, name + ext)
        if os.path.exists(p):
            return Source(p, **kw)
    raise FileNotFoundError(name)


# ------------------------------------------------------------------ 1) Cep saati
def v_saat():
    dur = 36.0
    tr = S("g_trenches")
    art = S("g_firing_art", mode="fill")
    mk = S("g_mk_gallipoli", mode="fill")
    w1 = Source(E.pocket_watch(False), mode="fill", sharpen=False)
    w2 = Source(E.pocket_watch(True), mode="fill", sharpen=False)
    shots = [
        Shot(tr, 0.0, 3.6, 1.55, 1.25, (0.33, 0.27), (0.36, 0.33), xfade=0),
        Shot(art, 3.6, 7.4, 1.0, 1.08, (0.25, 0.5), (0.7, 0.5)),
        Shot(mk, 7.4, 10.8, 1.05, 1.25, (0.45, 0.45), (0.45, 0.3)),
        Shot(tr, 10.8, 14.0, 1.7, 1.55, (0.8, 0.3), (0.72, 0.36), shake=[(11.6, 34, 0.7)], flash=[(11.6, 0.22)]),
        Shot(w1, 14.0, 15.6, 1.0, 1.12, (0.5, 0.58), (0.55, 0.55), xfade=0.25),
        Shot(w2, 15.6, 19.0, 1.18, 1.4, (0.55, 0.55), (0.58, 0.52), xfade=0, shake=[(15.6, 40, 0.6)],
             flash=[(15.6, 0.18)]),
        Shot(S("g_mk_during", mode="fill"), 19.0, 22.4, 1.1, 1.3, (0.42, 0.35), (0.42, 0.28)),
        Shot(S("g_commanders"), 22.4, 26.0, 1.05, 1.2, (0.5, 0.5), (0.45, 0.45)),
        Shot(S("g_mk_1915", mode="fill"), 26.0, 29.4, 1.25, 1.05, (0.5, 0.35), (0.5, 0.45)),
        Shot(w2, 29.4, 32.2, 1.45, 1.0, (0.58, 0.52), (0.5, 0.55)),
        Shot(tr, 32.2, dur, 1.1, 1.3, (0.4, 0.4), (0.33, 0.3), xfade=0, flash=[(32.2, 0.15)]),
    ]
    ov = [
        Tag("ÇANAKKALE · 1915"),
        Caption(0.15, 3.5, "Mustafa Kemal'i ölümden bir cep saati kurtardı.", y=CAP_Y, hl=["saati"]),
        Stamp(3.8, 7.3, "10 AĞUSTOS 1915", "ÇANAKKALE · CONKBAYIRI", y=330),
        Caption(5.0, 7.35, "Şafak sökmeden taarruz başlayacak.", y=CAP_Y),
        Caption(7.6, 10.75, "Taarruz işaretini bizzat kendisi verir.", y=CAP_Y, hl=["bizzat"]),
        Caption(11.8, 13.95, "Bir şarapnel parçası göğsüne isabet eder.", y=CAP_Y, red=["şarapnel"]),
        Caption(14.1, 15.55, "Ama parça kalbine ulaşamaz.", y=CAP_Y),
        Caption(15.8, 18.95, "Cebindeki saate çarpar. Saat paramparça olur.", y=CAP_Y, hl=["saate", "paramparça"]),
        Caption(19.2, 22.35, "Göğsünde sadece bir iz kalır.", y=CAP_Y),
        Caption(22.6, 25.95, "O gece kırık saati Liman von Sanders'e hatıra olarak verir.", y=CAP_Y, size=78,
                hl=["hatıra"]),
        Caption(26.2, 29.35, "Sanders de ona kendi altın saatini hediye eder.", y=CAP_Y, hl=["altın"]),
        Caption(29.6, 32.1, "Peki o kırık saat bugün nerede?", y=CAP_Y, hl=["nerede?"]),
        Big(32.25, dur, "KAYIP SAAT", "Bugün hâlâ bulunamadı.", y=900, size=150),
    ]
    mus = M.score(dur, key=45, bpm=84, pulse_from=3.6, climax=(10.0, 16.0), quiet=[(29.4, 32.2)],
                  hits=[(32.2, 1.0), (15.6, 0.9)], seed=1)
    cues = [dict(kind="heartbeat", t=0.2 + 0.85 * i, g=-6) for i in range(4)]
    cues += [dict(kind="typing", t=3.85, g=-14), dict(kind="whoosh", t=3.45, g=-14),
             dict(kind="boom", t=11.55, g=-2, seed=2, dist=0.7), dict(kind="boom", t=9.4, g=-12, seed=3, dist=2.0),
             dict(kind="boom", t=12.8, g=-10, seed=4, dist=1.6), dict(kind="whoosh", t=13.85, g=-14),
             dict(kind="impact", t=15.6, g=-3), dict(kind="glass", t=15.62, g=-8),
             dict(kind="whoosh", t=22.25, g=-16), dict(kind="whoosh", t=25.85, g=-16),
             dict(kind="sting", t=32.2, g=-6)]
    cues += [dict(kind="tick", t=14.0 + 0.25 * i, g=-14) for i in range(6)]
    cues += [dict(kind="tick", t=29.5 + 0.5 * i, g=-12) for i in range(5)]
    return dur, shots, ov, mus, cues


# ------------------------------------------------------------------ 2) Sakarya
def v_sakarya():
    dur = 43.0
    salih = S("s_mk_salih", mode="fill")
    land = S("s_greek_adv", mode="fill")
    shots = [
        Shot(salih, 0.0, 3.6, 1.5, 1.25, (0.33, 0.42), (0.36, 0.48), xfade=0),
        Shot(land, 3.6, 7.4, 1.0, 1.1, (0.2, 0.5), (0.75, 0.5)),
        Shot(S("s_commanders"), 7.4, 11.0, 1.0, 1.15, (0.5, 0.5), (0.5, 0.42)),
        Shot(S("s_visit"), 11.0, 14.6, 1.1, 1.3, (0.5, 0.5), (0.55, 0.45), shake=[(12.4, 26, 0.5)],
             flash=[(12.4, 0.15)]),
        Shot(S("s_departure"), 14.6, 18.2, 1.0, 1.2, (0.5, 0.5), (0.6, 0.5)),
        Shot(land, 18.2, 21.4, 1.3, 1.45, (0.6, 0.55), (0.5, 0.5), xfade=0.15,
             shake=[(18.3, 30, 0.6), (19.4, 24, 0.5), (20.5, 30, 0.6)], flash=[(18.3, 0.18)]),
        Shot(S("s_departure", mode="fill"), 21.4, 27.0, 1.0, 1.15, (0.45, 0.5), (0.55, 0.5)),
        Shot(S("s_ammo"), 27.0, 30.4, 1.0, 1.2, (0.4, 0.5), (0.55, 0.5)),
        Shot(land, 30.4, 34.0, 1.0, 1.12, (0.8, 0.5), (0.3, 0.5)),
        Shot(salih, 34.0, 37.6, 1.0, 1.12, (0.5, 0.5), (0.42, 0.45)),
        Shot(land, 37.6, dur, 1.2, 1.0, (0.5, 0.5), (0.5, 0.5)),
    ]
    ov = [
        Tag("SAKARYA · 1921"),
        Caption(0.15, 3.5, "Kaburgası kırıktı. Yine de cepheden ayrılmadı.", y=CAP_Y, hl=["kırıktı."]),
        Stamp(3.8, 7.3, "AĞUSTOS 1921", "SAKARYA · POLATLI", y=330),
        Caption(4.9, 7.35, "Yunan ordusu Ankara'ya doğru ilerliyor.", y=CAP_Y),
        Caption(7.6, 10.95, "Ankara'da Meclis'in Kayseri'ye taşınması bile konuşuluyor.", y=CAP_Y, size=78),
        Caption(11.2, 14.55, "Cepheyi incelerken atı ürker. Düşer, kaburgası kırılır.", y=CAP_Y, size=80,
                red=["kırılır."]),
        Caption(14.8, 18.15, "Başkomutan yaralı haliyle yeniden cepheye döner.", y=CAP_Y, hl=["Başkomutan"]),
        Big(18.3, 21.35, "23 AĞUSTOS", "Muharebe başlar", y=880, size=150),
        Quote(21.5, 26.95, "Hattı müdafaa yoktur, sathı müdafaa vardır. O satıh bütün vatandır.",
              by="Mustafa Kemal", size=76, y=900),
        Caption(27.2, 30.35, "Kadınlar sırtlarında cephane taşır.", y=CAP_Y, hl=["Kadınlar"]),
        Big(30.6, 33.95, "22 GÜN 22 GECE", "13 Eylül: düşman geri çekilir", y=880, size=130),
        Caption(34.2, 37.55, "Meclis ona Gazi unvanını ve Mareşal rütbesini verir.", y=CAP_Y, size=80,
                hl=["Gazi", "Mareşal"]),
        Caption(37.8, 40.4, "Derler ki 1683'te Viyana'da başlayan geri çekiliş...", y=CAP_Y, size=78),
        Caption(40.4, dur, "...Sakarya'da durdu.", y=CAP_Y, size=96, hl=["Sakarya'da"]),
    ]
    mus = M.score(dur, key=43, bpm=88, pulse_from=3.6, climax=(18.0, 27.0), triumph_at=33.8,
                  hits=[(18.3, 1.0), (30.6, 0.9), (40.4, 0.9)], quiet=[(11.0, 12.4)], seed=2)
    cues = [dict(kind="heartbeat", t=0.2 + 0.85 * i, g=-6) for i in range(4)]
    cues += [dict(kind="whoosh", t=3.45, g=-14), dict(kind="typing", t=3.85, g=-14),
             dict(kind="gallop", t=11.0, dur=1.4, g=-12), dict(kind="thud", t=12.4, g=-4),
             dict(kind="whoosh", t=14.45, g=-16),
             dict(kind="boom", t=18.3, g=-2, seed=5, dist=0.8), dict(kind="boom", t=19.4, g=-6, seed=6, dist=1.2),
             dict(kind="boom", t=20.5, g=-3, seed=7, dist=0.9), dict(kind="boom", t=23.5, g=-16, seed=8, dist=2.5),
             dict(kind="boom", t=26.0, g=-16, seed=9, dist=2.5),
             dict(kind="impact", t=30.6, g=-6), dict(kind="whoosh", t=33.85, g=-16),
             dict(kind="whoosh", t=37.45, g=-16), dict(kind="impact", t=40.4, g=-8)]
    return dur, shots, ov, mus, cues


# ------------------------------------------------------------------ 3) Buyuk Taarruz
def v_taarruz():
    dur = 36.0
    kv = S("b_kocatepe_v", mode="fill")
    shots = [
        Shot(kv, 0.0, 3.6, 1.5, 1.25, (0.45, 0.22), (0.45, 0.28), xfade=0),
        Shot(S("b_aksehir"), 3.6, 7.2, 1.0, 1.15, (0.5, 0.5), (0.45, 0.5)),
        Shot(S("b_officers"), 7.2, 10.6, 1.05, 1.2, (0.5, 0.5), (0.5, 0.45)),
        Shot(S("b_kocatepe2", mode="fill"), 10.6, 14.0, 1.0, 1.12, (0.45, 0.3), (0.45, 0.2)),
        Shot(S("b_artillery"), 14.0, 17.6, 1.1, 1.3, (0.5, 0.5), (0.5, 0.55), xfade=0.15,
             shake=[(14.1, 34, 0.6), (14.8, 24, 0.5), (15.5, 30, 0.55), (16.3, 24, 0.5)], flash=[(14.1, 0.2)]),
        Shot(S("b_bayonet", mode="fill"), 17.6, 21.0, 1.1, 1.3, (0.5, 0.4), (0.45, 0.3)),
        Shot(S("b_kocatepe"), 21.0, 26.6, 1.0, 1.15, (0.5, 0.5), (0.35, 0.5), flash=[(21.0, 0.15)]),
        Shot(S("b_izmir_cav"), 26.6, 30.2, 1.05, 1.3, (0.6, 0.55), (0.8, 0.6)),
        Shot(kv, 30.2, dur, 1.25, 1.0, (0.45, 0.3), (0.5, 0.45)),
    ]
    ov = [
        Tag("BÜYÜK TAARRUZ · 1922"),
        Caption(0.15, 3.5, "Herkes onu Ankara'da bir çay davetinde sanıyordu.", y=CAP_Y, hl=["çay"]),
        Stamp(3.8, 7.1, "AĞUSTOS 1922", "AKŞEHİR · BATI CEPHESİ", y=330),
        Caption(4.9, 7.15, "Oysa Mustafa Kemal gizlice cepheye gitmişti.", y=CAP_Y, hl=["gizlice"]),
        Caption(7.4, 10.55, "Taarruz kararını yalnızca üç paşa biliyordu.", y=CAP_Y, hl=["üç"]),
        Caption(10.8, 13.95, "26 Ağustos 1922, şafak. Başkomutan Kocatepe'de.", y=CAP_Y, hl=["26", "Ağustos"]),
        Caption(14.3, 17.55, "Toplar ateş açar. Büyük Taarruz başlar.", y=CAP_Y, hl=["Büyük", "Taarruz"]),
        Caption(17.8, 20.95, "30 Ağustos'ta düşman ordusu kuşatılır.", y=CAP_Y, hl=["30"]),
        Quote(21.1, 26.55, "Ordular! İlk hedefiniz Akdeniz'dir. İleri!", by="Mustafa Kemal · 1 Eylül 1922",
              size=92, y=900),
        Stamp(26.8, 30.1, "9 EYLÜL 1922", "İZMİR", y=330),
        Caption(27.9, 30.15, "Türk süvarileri İzmir'e girer.", y=CAP_Y, hl=["İzmir'e"]),
        Big(30.5, dur, "14 GÜN", "Kocatepe'den İzmir'e", y=880, size=190),
    ]
    mus = M.score(dur, key=45, bpm=96, pulse_from=3.6, climax=(14.0, 21.0), triumph_at=26.6,
                  hits=[(14.1, 1.0), (21.0, 1.0), (30.5, 1.0)], quiet=[(12.4, 14.0)], seed=3)
    cues = [dict(kind="tick", t=0.2 + 0.5 * i, g=-16) for i in range(7)]
    cues += [dict(kind="heartbeat", t=0.1 + 0.85 * i, g=-6) for i in range(4)]
    cues += [dict(kind="heartbeat", t=12.1 + 0.7 * i, g=-5) for i in range(3)]
    cues += [dict(kind="boom", t=0.3, g=-18, seed=21, dist=3.0)]
    cues += [dict(kind="whoosh", t=3.45, g=-14), dict(kind="typing", t=3.85, g=-14),
             dict(kind="whoosh", t=10.45, g=-16),
             dict(kind="boom", t=14.1, g=-1, seed=11, dist=0.7), dict(kind="boom", t=14.8, g=-5, seed=12, dist=1.0),
             dict(kind="boom", t=15.5, g=-3, seed=13, dist=0.8), dict(kind="boom", t=16.3, g=-6, seed=14, dist=1.1),
             dict(kind="boom", t=18.5, g=-14, seed=15, dist=2.2), dict(kind="boom", t=19.8, g=-14, seed=16, dist=2.2),
             dict(kind="riser", t=20.95, g=-12), dict(kind="impact", t=21.0, g=-6),
             dict(kind="whoosh", t=26.45, g=-16), dict(kind="typing", t=26.85, g=-14),
             dict(kind="gallop", t=26.7, dur=3.4, g=-8), dict(kind="impact", t=30.5, g=-6)]
    return dur, shots, ov, mus, cues


def SF(*names, **kw):
    """Ilk bulunan fotograf (indirilemeyen icin yedek)."""
    for n in names:
        for ext in (".jpg", ".png"):
            if os.path.exists(os.path.join(IMG, n + ext)):
                return S(n, **kw)
    raise FileNotFoundError(names)


# ------------------------------------------------------------------ 4) 57. Alay
def v_alay():
    dur = 42.0
    tw = SF("a_trench_wait", "a_trench_right", mode="fill")
    shots = [
        Shot(S("a_trench_right", mode="fill"), 0.0, 3.6, 1.35, 1.15, (0.3, 0.45), (0.32, 0.5), xfade=0),
        Shot(S("a_boats", mode="fill"), 3.6, 7.4, 1.0, 1.1, (0.2, 0.5), (0.6, 0.5)),
        Shot(S("g_mk_gallipoli", mode="fill"), 7.4, 10.8, 1.05, 1.25, (0.45, 0.45), (0.45, 0.3)),
        Shot(S("g_firing_art", mode="fill"), 10.8, 14.4, 1.05, 1.15, (0.7, 0.5), (0.35, 0.5)),
        Shot(tw, 14.4, 18.0, 1.25, 1.4, (0.42, 0.4), (0.45, 0.38)),
        Shot(tw, 18.0, 20.6, 1.5, 1.6, (0.65, 0.45), (0.62, 0.45), xfade=0.2),
        Shot(S("g_trenches"), 20.6, 24.6, 1.2, 1.1, (0.4, 0.4), (0.38, 0.35), flash=[(20.6, 0.2)],
             shake=[(20.6, 26, 0.5)]),
        Shot(SF("a_observing", "a_turk_soldiers", "a_trench_right", mode="fill"), 24.6, 28.0, 1.05, 1.2, (0.5, 0.5),
             (0.45, 0.5)),
        Shot(S("a_assault", mode="fill"), 28.0, 31.4, 1.05, 1.2, (0.3, 0.6), (0.55, 0.55)),
        Shot(S("g_mk_1915", mode="fill"), 31.4, 37.0, 1.0, 1.15, (0.5, 0.45), (0.5, 0.35)),
        Shot(S("a_ridge", mode="fill"), 37.0, dur, 1.15, 1.0, (0.5, 0.5), (0.5, 0.5), flash=[(37.0, 0.15)]),
    ]
    ov = [
        Tag("ÇANAKKALE · 25 NİSAN 1915"),
        Caption(0.15, 3.5, "“Cephanemiz bitti” dediler. Verdiği cevap tarihi değiştirdi.", y=CAP_Y, size=80,
                hl=["tarihi"]),
        Stamp(3.8, 7.3, "25 NİSAN 1915", "ÇANAKKALE · ARIBURNU", y=330),
        Caption(4.9, 7.35, "Şafakta Anzak askerleri Arıburnu kıyısına çıkar.", y=CAP_Y),
        Caption(7.6, 10.75, "Yarbay Mustafa Kemal, 19. Tümen'in komutanı.", y=CAP_Y, hl=["Mustafa", "Kemal,"]),
        Caption(11.0, 14.35, "Conkbayırı'na çıktığında geri çekilen askerler görür.", y=CAP_Y),
        Caption(14.6, 17.95, "“Niçin kaçıyorsunuz?” “Efendim, düşman!”", y=CAP_Y, size=88, hl=["kaçıyorsunuz?”"]),
        Caption(18.1, 20.55, "“Cephanemiz kalmadı!”", y=CAP_Y, size=100, red=["kalmadı!”"]),
        Quote(20.7, 24.55, "Cephaneniz yoksa süngünüz var!", by="Mustafa Kemal", size=96, y=880),
        Caption(24.8, 27.95, "Askerler süngü takıp yere yatar. Düşman da yere yatar.", y=CAP_Y, size=80,
                hl=["süngü"]),
        Caption(28.2, 31.35, "Kazanılan o dakikalarda 57. Alay yetişir.", y=CAP_Y, hl=["57."]),
        Quote(31.6, 36.95, "Ben size taarruzu emretmiyorum, ölmeyi emrediyorum.", by="Mustafa Kemal · 57. Alay'a",
              size=84, y=880),
        Big(37.2, dur, "57. ALAY", "Çanakkale geçilmedi.", y=880, size=180),
    ]
    mus = M.score(dur, key=45, bpm=86, pulse_from=3.6, climax=(14.4, 21.0), quiet=[(18.0, 20.6)],
                  hits=[(20.6, 1.0), (31.4, 0.8), (37.0, 1.0)], seed=4)
    cues = [dict(kind="heartbeat", t=0.2 + 0.85 * i, g=-6) for i in range(4)]
    cues += [dict(kind="whoosh", t=3.45, g=-14), dict(kind="typing", t=3.85, g=-14),
             dict(kind="boom", t=5.5, g=-14, seed=31, dist=2.4), dict(kind="boom", t=8.6, g=-16, seed=32, dist=2.8),
             dict(kind="boom", t=12.0, g=-10, seed=33, dist=1.8), dict(kind="footsteps", t=14.5, g=-10),
             dict(kind="heartbeat", t=18.2, g=-4), dict(kind="heartbeat", t=19.1, g=-4),
             dict(kind="impact", t=20.6, g=-4), dict(kind="swish", t=24.9, g=-8), dict(kind="swish", t=25.3, g=-10),
             dict(kind="boom", t=28.2, g=-6, seed=34, dist=1.0), dict(kind="boom", t=29.4, g=-10, seed=35, dist=1.4),
             dict(kind="whoosh", t=31.3, g=-16), dict(kind="sting", t=37.0, g=-6)]
    return dur, shots, ov, mus, cues


# ------------------------------------------------------------------ 5) Kara Fatma
def v_fatma():
    dur = 40.0
    kf = S("k_fatma", mode="fill")
    grp = S("k_fatma_group")
    shots = [
        Shot(kf, 0.0, 3.6, 1.45, 1.25, (0.5, 0.3), (0.5, 0.33), xfade=0),
        Shot(S("k_sivas_committee"), 3.6, 7.4, 1.0, 1.15, (0.5, 0.5), (0.45, 0.45)),
        Shot(kf, 7.4, 10.8, 1.05, 1.2, (0.5, 0.5), (0.5, 0.4)),
        Shot(grp, 10.8, 14.4, 1.0, 1.2, (0.5, 0.5), (0.45, 0.55)),
        Shot(S("b_bayonet", mode="fill"), 14.4, 17.8, 1.1, 1.3, (0.5, 0.4), (0.45, 0.3)),
        Shot(S("s_ammo"), 17.8, 21.2, 1.0, 1.2, (0.4, 0.5), (0.55, 0.5)),
        Shot(S("s_women", mode="fill"), 21.2, 24.6, 1.0, 1.1, (0.5, 0.75), (0.5, 0.8)),
        Shot(kf, 24.6, 28.6, 1.6, 1.4, (0.55, 0.82), (0.55, 0.7)),
        Shot(grp, 28.6, 32.0, 1.4, 1.6, (0.5, 0.55), (0.47, 0.55)),
        Shot(kf, 32.0, 35.6, 1.2, 1.05, (0.5, 0.35), (0.5, 0.4)),
        Shot(kf, 35.6, dur, 1.0, 1.1, (0.5, 0.45), (0.5, 0.35), xfade=0, flash=[(35.6, 0.15)]),
    ]
    ov = [
        Tag("KURTULUŞ SAVAŞI · 1919–1922"),
        Caption(0.15, 3.5, "Mustafa Kemal'in karşısına çıktı: “Ben de savaşacağım.”", y=CAP_Y, size=80,
                hl=["savaşacağım.”"]),
        Stamp(3.8, 7.3, "EYLÜL 1919", "SİVAS KONGRESİ GÜNLERİ", y=330),
        Caption(4.9, 7.35, "Erzurumlu Fatma Seher, Sivas'ta Mustafa Kemal'le görüşür.", y=CAP_Y, size=78),
        Caption(7.6, 10.75, "Tek bir isteği var: cephede savaşmak.", y=CAP_Y, hl=["cephede"]),
        Caption(11.0, 14.35, "Bir milis müfrezesinin başına geçer.", y=CAP_Y, hl=["milis"]),
        Caption(14.6, 17.75, "Cesareti dilden dile dolaşır. Adı artık: Kara Fatma.", y=CAP_Y, size=80,
                hl=["Kara", "Fatma."]),
        Caption(18.0, 21.15, "Ve yalnız değildi. Anadolu kadınları cepheye cephane taşıdı.", y=CAP_Y, size=78,
                hl=["kadınları"]),
        Caption(21.4, 24.55, "Kağnılarla, sırtlarında, karda kışta.", y=CAP_Y),
        Caption(24.8, 28.55, "Savaştan sonra İstiklal Madalyası ve üsteğmen rütbesi alır.", y=CAP_Y, size=78,
                hl=["İstiklal", "Madalyası"]),
        Caption(28.8, 31.95, "Anlatılana göre maaşını bile Kızılay'a bağışlar.", y=CAP_Y),
        Caption(32.2, 35.55, "Son yıllarını İstanbul'da, Darülaceze'de geçirir.", y=CAP_Y),
        Big(35.8, dur, "KARA FATMA", "Kurtuluş Savaşı'nın kadın kahramanı", y=1330, size=150),
    ]
    mus = M.score(dur, key=50, bpm=80, pulse_from=3.6, climax=(14.0, 21.0), triumph_at=24.0,
                  quiet=[(32.0, 35.6)], hits=[(35.6, 1.0)], seed=5)
    cues = [dict(kind="heartbeat", t=0.2 + 0.85 * i, g=-7) for i in range(4)]
    cues += [dict(kind="whoosh", t=3.45, g=-14), dict(kind="typing", t=3.85, g=-14),
             dict(kind="gallop", t=11.0, dur=3.2, g=-14), dict(kind="boom", t=14.6, g=-8, seed=41, dist=1.2),
             dict(kind="boom", t=16.0, g=-12, seed=42, dist=1.8), dict(kind="whoosh", t=17.65, g=-16),
             dict(kind="footsteps", t=21.3, g=-12), dict(kind="stamp", t=25.2, g=-8),
             dict(kind="whoosh", t=28.5, g=-16), dict(kind="sting", t=35.6, g=-8)]
    return dur, shots, ov, mus, cues


# ------------------------------------------------------------------ 6) Inonu
def v_inonu():
    dur = 41.0
    tel = Source(E.telegram(["DÜŞMAN BİNLERCE ÖLÜLERİYLE DOLDURDUĞU MUHAREBE MEYDANINI SİLAHLARIMIZA TERK ETMİŞTİR."]),
                 mode="fill", sharpen=False)
    pas = S("i_pasalar", mode="fill")
    shots = [
        Shot(S("i_konusma", mode="fill"), 0.0, 3.6, 1.35, 1.15, (0.5, 0.3), (0.5, 0.35), xfade=0),
        Shot(SF("i_greek_col", "i_greek_cav", "s_greek_adv"), 3.6, 7.4, 1.0, 1.15, (0.5, 0.5), (0.55, 0.5)),
        Shot(pas, 7.4, 10.8, 1.1, 1.3, (0.5, 0.4), (0.7, 0.3)),
        Shot(S("b_infantry", mode="fill"), 10.8, 14.4, 1.1, 1.3, (0.5, 0.5), (0.5, 0.4),
             shake=[(11.0, 28, 0.5), (12.6, 22, 0.5)], flash=[(11.0, 0.15)]),
        Shot(S("b_bayonet", mode="fill"), 14.4, 17.8, 1.05, 1.25, (0.5, 0.45), (0.45, 0.35)),
        Shot(tel, 17.8, 23.0, 1.15, 1.0, (0.5, 0.5), (0.5, 0.5)),
        Shot(S("i_teftis", mode="fill"), 23.0, 28.6, 1.0, 1.15, (0.4, 0.5), (0.6, 0.5), flash=[(23.0, 0.15)]),
        Shot(S("i_teftis"), 28.6, 32.0, 1.0, 1.15, (0.5, 0.5), (0.45, 0.5)),
        Shot(SF("i_album39", "i_album6", "k_sivas_committee", mode="fill"), 32.0, 35.4, 1.05, 1.2, (0.5, 0.4),
             (0.5, 0.35)),
        Shot(pas, 35.4, dur, 1.5, 1.2, (0.72, 0.25), (0.7, 0.35), flash=[(35.4, 0.12)]),
    ]
    ov = [
        Tag("İNÖNÜ · 1921"),
        Caption(0.15, 3.5, "Bir telgraf, tek cümleyle tarihe geçti.", y=CAP_Y, hl=["telgraf,"]),
        Stamp(3.8, 7.3, "MART 1921", "ESKİŞEHİR · İNÖNÜ", y=330),
        Caption(4.9, 7.35, "Yunan ordusu ikinci kez saldırıya geçer.", y=CAP_Y),
        Caption(7.6, 10.75, "Karşısında Batı Cephesi Komutanı İsmet Paşa.", y=CAP_Y, hl=["İsmet", "Paşa."]),
        Caption(11.0, 14.35, "Kilit nokta Metristepe. Tepe el değiştirir.", y=CAP_Y, hl=["Metristepe."]),
        Caption(14.6, 17.75, "31 Mart: takviyeler yetişir, tepe geri alınır.", y=CAP_Y, hl=["31", "Mart:"]),
        Caption(18.0, 22.95, "İsmet Paşa, Metristepe'den telgraf çeker.", y=1720, size=70),
        Quote(23.1, 28.55, "Siz orada yalnız düşmanı değil, milletin makûs talihini de yendiniz.",
              by="Mustafa Kemal · 1 Nisan 1921", size=78, y=880),
        Caption(28.8, 31.95, "Makûs talih: hep ters giden kader.", y=CAP_Y, hl=["Makûs", "talih:"]),
        Caption(32.2, 35.35, "Yıllar sonra, 1934'te Soyadı Kanunu çıkar.", y=CAP_Y, hl=["1934'te"]),
        Caption(35.6, 37.9, "Atatürk, İsmet Paşa'ya o zaferin adını verir:", y=CAP_Y, size=80),
        Big(37.9, dur, "İNÖNÜ", "Bir zaferin adı, bir soyadı oldu", y=880, size=200),
    ]
    mus = M.score(dur, key=48, bpm=88, pulse_from=3.6, climax=(10.8, 17.8), triumph_at=23.0,
                  quiet=[(17.8, 23.0)], hits=[(23.0, 0.9), (37.9, 1.0)], seed=6)
    cues = [dict(kind="tick", t=0.2 + 0.5 * i, g=-16) for i in range(7)]
    cues += [dict(kind="whoosh", t=3.45, g=-14), dict(kind="typing", t=3.85, g=-14),
             dict(kind="footsteps", t=4.0, g=-12),
             dict(kind="boom", t=11.0, g=-2, seed=51, dist=0.8), dict(kind="boom", t=12.6, g=-5, seed=52, dist=1.0),
             dict(kind="boom", t=13.6, g=-10, seed=53, dist=1.6), dict(kind="gallop", t=14.5, dur=3.2, g=-10),
             dict(kind="typing", t=18.0, g=-8), dict(kind="typing", t=19.6, g=-9), dict(kind="typing", t=21.0, g=-9),
             dict(kind="impact", t=23.0, g=-8), dict(kind="whoosh", t=28.5, g=-16),
             dict(kind="paper", t=32.1, g=-10), dict(kind="impact", t=37.9, g=-5)]
    return dur, shots, ov, mus, cues


# ------------------------------------------------------------------ 4b) 57. Alay, seslendirmeli
VO_ALAY = os.path.join(HERE, "vo/alay/voice.mp3")
# seslendirmedeki konusma parcalari (sessizlik analizi, sn) -> ekrandaki metin
SEG_ALAY = [(0.0, 1.96), (2.49, 4.61), (5.28, 7.28), (7.67, 8.25), (8.58, 9.11), (9.73, 12.73), (13.29, 14.49),
            (14.81, 16.35), (16.93, 20.0), (20.52, 21.56), (21.89, 22.94), (23.26, 24.41), (24.78, 26.78),
            (27.23, 27.99), (28.46, 30.49), (30.88, 31.99), (32.52, 35.68), (36.2, 38.35), (38.84, 40.12),
            (40.64, 41.47), (41.73, 42.74), (43.23, 44.31), (44.61, 46.29)]
SPOKEN_SYL = {"19.": 4, "57.": 4, "1915.": 7, "25": 3}


def _syl(w):
    if w in SPOKEN_SYL:
        return SPOKEN_SYL[w]
    n = sum(1 for c in w if c in "aeıioöuüAEIİOÖUÜâîû")
    return n


def word_times(text, segs):
    """Ekrandaki metnin kelimelerini, verilen konusma parcalarina hece sayisiyla dagit."""
    groups = [g.split() for g in text.split("|")]
    out = []
    for words, (s, e) in zip(groups, segs):
        sy = [_syl(w) for w in words]
        tot = max(1, sum(sy))
        acc = 0
        for w, k in zip(words, sy):
            out.append(s + (e - s) * acc / tot)
            acc += k
    return " ".join(" ".join(g) for g in groups), out


def v_alay_vo():
    dur = 47.0
    G = SEG_ALAY

    def C(t0, t1, text, segs, **kw):
        txt, tms = word_times(text, [G[i] for i in segs])
        return Caption(t0, t1, txt, times=tms, **kw)

    tw = SF("a_trench_wait", "a_trench_right", mode="fill")
    shots = [
        Shot(S("a_trench_right", mode="fill"), 0.0, 4.95, 1.4, 1.15, (0.3, 0.45), (0.32, 0.5), xfade=0),
        Shot(S("g_explaining", mode="fill"), 4.95, 9.45, 1.0, 1.12, (0.25, 0.5), (0.6, 0.5)),
        Shot(S("a_boats", mode="fill"), 9.45, 13.0, 1.05, 1.2, (0.2, 0.55), (0.45, 0.6)),
        Shot(S("g_mk_gallipoli", mode="fill"), 13.0, 16.65, 1.05, 1.25, (0.45, 0.45), (0.45, 0.3)),
        Shot(S("g_firing_art", mode="fill"), 16.65, 20.3, 1.05, 1.15, (0.7, 0.5), (0.35, 0.5)),
        Shot(tw, 20.3, 23.1, 1.25, 1.4, (0.42, 0.4), (0.45, 0.38)),
        Shot(tw, 23.1, 24.6, 1.55, 1.65, (0.65, 0.45), (0.62, 0.45), xfade=0.2),
        Shot(S("g_trenches"), 24.6, 28.3, 1.2, 1.1, (0.4, 0.4), (0.38, 0.35), flash=[(24.6, 0.2)],
             shake=[(24.6, 26, 0.5)]),
        Shot(SF("a_observing", "a_turk_soldiers", mode="fill"), 28.3, 32.3, 1.05, 1.2, (0.5, 0.5), (0.45, 0.5)),
        Shot(S("a_assault", mode="fill"), 32.3, 35.95, 1.1, 1.25, (0.3, 0.72), (0.55, 0.68),
             shake=[(32.5, 18, 0.4), (33.7, 14, 0.4)]),
        Shot(S("g_mk_1915", mode="fill"), 35.95, 40.5, 1.0, 1.15, (0.5, 0.45), (0.5, 0.35)),
        Shot(S("g_mk_gallipoli", mode="fill"), 40.5, 43.0, 1.3, 1.4, (0.45, 0.3), (0.45, 0.27)),
        Shot(S("a_ridge", mode="fill"), 43.0, dur, 1.2, 1.0, (0.5, 0.5), (0.5, 0.5),
             flash=[(43.0, 0.15)]),
    ]
    ov = [
        Tag("ÇANAKKALE · 25 NİSAN 1915"),
        C(0.0, 4.85, "“Cephanemiz bitti” dediler.|Verdiği cevap tarihi değiştirdi.", [0, 1], y=CAP_Y,
          size=80, hl=["tarihi"]),
        Stamp(5.2, 9.35, "25 NİSAN 1915", "ÇANAKKALE · ARIBURNU", y=330),
        C(9.6, 12.95, "Şafakta Anzak askerleri Arıburnu kıyısına çıkar.", [5], y=CAP_Y),
        C(13.15, 16.6, "Yarbay Mustafa Kemal,|19. Tümen'in komutanı.", [6, 7], y=CAP_Y, hl=["Mustafa", "Kemal,"]),
        C(16.8, 20.25, "Conkbayırı'na çıktığında geri çekilen askerler görür.", [8], y=CAP_Y),
        C(20.4, 23.1, "“Niçin kaçıyorsunuz?”|“Efendim, düşman!”", [9, 10], y=CAP_Y, size=88,
          hl=["kaçıyorsunuz?”"]),
        C(23.15, 24.55, "“Cephanemiz kalmadı!”", [11], y=CAP_Y, size=100, red=["kalmadı!”"]),
        Quote(24.7, 28.25, "Cephaneniz yoksa süngünüz var!", size=96, y=880),
        C(27.15, 28.2, "— Mustafa Kemal", [13], y=1080, size=52),
        C(28.35, 32.25, "Askerler süngü takıp yere yatar.|Düşman da yere yatar.", [14, 15], y=CAP_Y, size=80,
          hl=["süngü"]),
        C(32.4, 35.9, "Kazanılan o dakikalarda 57. Alay yetişir.", [16], y=CAP_Y, hl=["57."]),
        Quote(36.05, 42.95, "Ben size taarruzu emretmiyorum, ölmeyi emrediyorum.", size=84, y=860),
        C(40.55, 42.95, "— Mustafa Kemal,|57. Alay'a", [19, 20], y=1130, size=52),
        Big(43.15, dur, "57. ALAY", "", y=880, size=180),
        C(44.5, dur, "Çanakkale geçilmedi.", [22], y=1040, size=70),
    ]
    mus = M.score(dur, key=45, bpm=86, pulse_from=4.9, climax=(16.6, 24.6), quiet=[(23.1, 24.6)],
                  hits=[(24.6, 1.0), (36.0, 0.8), (43.0, 1.0)], seed=4)
    cues = [dict(kind="heartbeat", t=0.1 + 0.85 * i, g=-10) for i in range(5)]
    cues += [dict(kind="whoosh", t=4.85, g=-16), dict(kind="typing", t=5.25, g=-16),
             dict(kind="boom", t=10.2, g=-16, seed=31, dist=2.4), dict(kind="boom", t=12.1, g=-18, seed=32, dist=2.8),
             dict(kind="boom", t=17.5, g=-14, seed=33, dist=1.8), dict(kind="footsteps", t=20.35, g=-14),
             dict(kind="heartbeat", t=23.2, g=-8), dict(kind="impact", t=24.6, g=-6),
             dict(kind="swish", t=28.5, g=-10), dict(kind="swish", t=28.9, g=-12),
             dict(kind="boom", t=32.4, g=-8, seed=34, dist=1.0), dict(kind="boom", t=33.6, g=-12, seed=35, dist=1.4),
             dict(kind="whoosh", t=35.85, g=-18), dict(kind="sting", t=43.0, g=-8)]
    return dur, shots, ov, mus, cues


VIDEOS = {"saat": (v_saat, "Onu Bir Cep Saati Kurtardı"), "sakarya": (v_sakarya, "22 Gün 22 Gece Sakarya"),
          "taarruz": (v_taarruz, "Herkes Onu Çay Davetinde Sanıyordu"),
          "alay": (v_alay, "Cephaneniz Yoksa Süngünüz Var"), "fatma": (v_fatma, "Kara Fatma"),
          "inonu": (v_inonu, "Milletin Makûs Talihi"),
          "alay_vo": (v_alay_vo, "Cephaneniz Yoksa Süngünüz Var (Seslendirmeli)")}

if __name__ == "__main__":
    key = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "full"
    fn, title = VIDEOS[key]
    dur, shots, ov, mus, cues = fn()
    os.makedirs(OUT, exist_ok=True)
    wav = os.path.join(OUT, f"{key}.wav")
    if mode in ("audio", "full"):
        if key == "alay_vo":
            M.mix_voice(dur, VO_ALAY, mus, cues, wav)
        else:
            M.mix(dur, mus, cues, wav)
        print("ses:", wav)
    if mode == "stills":
        sd = os.path.join(OUT, "stills")
        os.makedirs(sd, exist_ok=True)
        fr = [int((s.t0 + s.t1) / 2 * E.FPS) for s in shots] + [int(float(x) * E.FPS) for x in sys.argv[3:]]
        E.render_video(key, shots, ov, dur, None, None, frames=sorted(fr), stills_dir=sd)
    elif mode == "full":
        mp4 = os.path.join(OUT, f"{title}.mp4")
        E.render_video(key, shots, ov, dur, wav, mp4)
        print("video:", mp4)
