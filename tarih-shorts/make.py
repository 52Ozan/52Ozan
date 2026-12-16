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


VIDEOS = {"saat": (v_saat, "Onu Bir Cep Saati Kurtardı"), "sakarya": (v_sakarya, "22 Gün 22 Gece Sakarya"),
          "taarruz": (v_taarruz, "Herkes Onu Çay Davetinde Sanıyordu")}

if __name__ == "__main__":
    key = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "full"
    fn, title = VIDEOS[key]
    dur, shots, ov, mus, cues = fn()
    os.makedirs(OUT, exist_ok=True)
    wav = os.path.join(OUT, f"{key}.wav")
    if mode in ("audio", "full"):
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
