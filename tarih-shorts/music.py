"""Belgesel muzigi + efektler (tamamen kodla sentezlenir).

Kitin ses yardimcilarini (timpani, reverb, sfx) kullanir; kit yoksa calismaz.
"""
import glob, os, sys
import numpy as np

KIT = glob.glob("/root/.claude/plugins/**/cizgi-short/kit/tools", recursive=True)
if KIT:
    sys.path.insert(0, KIT[0])
import audio as A  # noqa: E402

SR = A.SR


def mtof(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def env_adsr(n, att, rel):
    t = np.arange(n) / SR
    e = np.minimum(t / max(att, 1e-3), 1.0)
    r = int(rel * SR)
    if r > 0 and r < n:
        e[-r:] *= np.linspace(1, 0, r)
    return e


def add(buf, sig, t, g=1.0):
    i = int(t * SR)
    if i >= buf.shape[-1]:
        return
    if sig.ndim == 1:
        sig = np.stack([sig, sig])
    k = min(sig.shape[-1], buf.shape[-1] - i)
    buf[:, i:i + k] += sig[:, :k] * g


def strings(freqs, dur, att=1.2, rel=1.5, fc=900, seed=0):
    """Kalin, dalgalanan yayli/pad sesi."""
    n = int(dur * SR)
    out = np.zeros(n)
    rng = np.random.default_rng(seed)
    t = np.arange(n) / SR
    for f in freqs:
        for c in (-9, -3, 4, 10):
            vib = 1 + 0.0025 * np.sin(2 * np.pi * (4.8 + rng.uniform(-.4, .4)) * t + rng.uniform(0, 6))
            ph = np.cumsum(2 * np.pi * f * 2 ** (c / 1200) * vib / SR) + rng.uniform(0, 6)
            out += (2 * ((ph / (2 * np.pi)) % 1.0) - 1)
    out = A.lp1(A.lp1(out, fc), fc)
    return out * env_adsr(n, att, rel) / (len(freqs) * 4)


def pulse_note(f, dur=0.16, fc=700):
    n = int(dur * SR)
    t = np.arange(n) / SR
    ph = 2 * np.pi * f * t
    s = (2 * ((f * t) % 1.0) - 1) + 0.6 * (2 * ((f * 1.004 * t) % 1.0) - 1)
    s = A.lp1(s, fc) * np.exp(-t / (dur * 0.45))
    s[:64] *= np.linspace(0, 1, 64)
    return s


def boom(seed=1, dist=1.0):
    """Uzak top atisi."""
    n = int(3.0 * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(seed)
    nz = rng.normal(0, 1, n)
    body = A.lp1(A.lp1(nz, 180 / dist), 180 / dist) * np.exp(-t / (0.5 * dist))
    thump = np.sin(2 * np.pi * (48 * (1 + 1.5 * np.exp(-t / 0.04))) * t) * np.exp(-t / 0.35)
    crack = A.lp1(nz, 2500) * np.exp(-t / 0.02) * (0.6 / dist)
    s = body * 3.0 + thump * 0.9 + crack
    L, R = A.reverb(s, s * 0.98, 0.45, 2.2)
    return A.peak_norm(np.stack([L, R]), 1.0)


def heartbeat():
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for t0, g in ((0.0, 1.0), (0.22, 0.7)):
        tt = np.clip(t - t0, 0, None)
        s += g * np.sin(2 * np.pi * 52 * tt) * np.exp(-tt / 0.09) * (t >= t0)
    return A.lp1(s, 200)


def tick():
    n = int(0.05 * SR)
    t = np.arange(n) / SR
    rng = np.random.default_rng(3)
    s = A.bpf(rng.normal(0, 1, n), 2500, 6000) * np.exp(-t / 0.004)
    s += 0.5 * np.sin(2 * np.pi * 3200 * t) * np.exp(-t / 0.006)
    return s


def gallop(dur, seed=5):
    """Uzaktan dortnala at sesi."""
    n = int(dur * SR)
    out = np.zeros(n)
    rng = np.random.default_rng(seed)
    hit_n = int(0.06 * SR)
    th = np.arange(hit_n) / SR
    t = 0.0
    while t < dur - 0.1:
        for off in (0.0, 0.09, 0.17):
            i = int((t + off + rng.uniform(-.01, .01)) * SR)
            h = A.lp1(rng.normal(0, 1, hit_n), 900) * np.exp(-th / 0.012) + \
                np.sin(2 * np.pi * 110 * th) * np.exp(-th / 0.02) * 0.5
            k = min(hit_n, n - i)
            if k > 0:
                out[i:i + k] += h[:k] * rng.uniform(.6, 1)
        t += 0.42
    return out


def crackle(dur, seed=9):
    n = int(dur * SR)
    rng = np.random.default_rng(seed)
    s = np.zeros(n)
    idx = rng.integers(0, n, int(dur * 25))
    s[idx] = rng.uniform(-1, 1, len(idx))
    s = A.hpf(s, 1500)
    hiss = A.bpf(rng.normal(0, 1, n), 1500, 7000) * 0.02
    return s + hiss


def score(dur, key=45, bpm=92, pulse_from=3.0, climax=None, triumph_at=None, end_major=False, seed=1,
          hits=(), quiet=()):
    """Sinematik yatak. key: MIDI kok (45=A2). climax: (t0,t1) riser+yogunluk. triumph_at: majore donus."""
    N = int((dur + 2.5) * SR)
    pad = np.zeros((2, N))
    perc = np.zeros((2, N))
    beat = 60.0 / bpm
    bar = beat * 4
    minor = [(0, 3, 7), (8, 12, 15), (3, 7, 10), (10, 14, 17)]  # i VI III VII
    major = [(0, 4, 7), (5, 9, 12), (7, 11, 14), (0, 4, 7)]
    nb = int(dur / bar) + 2
    for b in range(nb):
        t0 = b * bar
        tri = triumph_at is not None and t0 >= triumph_at - 0.01
        ch = (major if tri else minor)[b % 4]
        root = key + ch[0]
        fr = [mtof(root - 12), mtof(key + 12 + ch[0]), mtof(key + 12 + ch[1]), mtof(key + 12 + ch[2])]
        if tri:
            fr += [mtof(key + 24 + ch[1]), mtof(key + 24 + ch[2])]
        s = strings(fr, bar + 1.4, att=0.9 if b else 2.0, rel=1.3, fc=1300 if tri else 850, seed=b)
        add(pad, s, t0, 1.0)
        # ostinato
        if t0 >= pulse_from:
            inten = 1.0
            if climax and climax[0] <= t0 < climax[1]:
                inten = 1.4
            for k in range(8):
                tt = t0 + k * beat / 2
                if tt > dur:
                    break
                note = mtof(root - 12 + (12 if k % 4 == 2 else 0))
                add(pad, pulse_note(note, 0.18, 600 + 300 * inten), tt, 0.5 * inten)
            # davul
            tf = mtof(root - 12 if root - 12 > 36 else root)
            add(perc, A.timpani(tf, 1.6), t0, 0.9)
            add(perc, A.timpani(tf, 1.0), t0 + beat * 2.5, 0.45)
            if climax and climax[0] <= t0 < climax[1]:
                for k, bb in enumerate((2.0, 2.5, 3.0, 3.25, 3.5, 3.75)):
                    add(perc, A.timpani(tf, 0.7), t0 + bb * beat, 0.35 + 0.08 * k)
    for (t, g) in hits:
        add(perc, A.timpani(mtof(key - 12), 2.0), t, g)
    mix = pad + perc * 0.8
    L, R = A.reverb(mix[0], mix[1], 0.35, 2.4)
    X = np.stack([L, R])[:, :int(dur * SR)]
    # sessiz anlar (ters kose oncesi kesinti)
    for (a, b) in quiet:
        ia, ib = int(a * SR), int(b * SR)
        ramp = int(0.08 * SR)
        X[:, ia:ib] *= 0.08
        X[:, max(0, ia - ramp):ia] *= np.linspace(1, 0.08, min(ramp, ia))
    X = A.hpf(X[0], 35), A.hpf(X[1], 35)
    X = np.stack(X)
    X /= max(np.abs(X).max(), 1e-9)
    return X * 0.8


def sfx(kind, **kw):
    if kind == "boom":
        return boom(kw.get("seed", 1), kw.get("dist", 1.0))
    if kind == "heartbeat":
        return heartbeat()
    if kind == "tick":
        return tick()
    if kind == "gallop":
        return gallop(kw.get("dur", 3.0))
    snd, anchor = A.get_sfx(kind)
    return np.roll(snd, -anchor, axis=1) if anchor else snd


def mix(dur, music, cues, out, music_db=-6.0, crackle_db=-30.0):
    N = int(dur * SR)
    bus = np.zeros((2, N))
    m = np.zeros((2, N))
    m[:, :min(N, music.shape[1])] = music[:, :N]
    bus += m * 10 ** (music_db / 20)
    for c in cues:
        s = sfx(c["kind"], **{k: v for k, v in c.items() if k not in ("kind", "t", "g")})
        s = s / max(np.abs(s).max(), 1e-9)
        add(bus, s, c["t"], 10 ** (c.get("g", -8) / 20))
    cr = crackle(dur)
    add(bus, cr / max(np.abs(cr).max(), 1e-9), 0, 10 ** (crackle_db / 20))
    # bitis
    fo = int(1.2 * SR)
    bus[:, -fo:] *= np.linspace(1, 0, fo)
    fi = int(0.05 * SR)
    bus[:, :fi] *= np.linspace(0, 1, fi)
    bus = np.tanh(bus * 1.1) / np.tanh(1.1)
    bus /= max(np.abs(bus).max(), 1e-9)
    bus *= 10 ** (-1.0 / 20)
    A.write_wav(out, bus)


def mix_voice(dur, voice_path, music, cues, out, music_rel_db=-16.0, crackle_db=-34.0):
    """Seslendirme + muzik (sesin ~16 dB alti) + efektler. Ses kesilmez, hizlandirilmaz."""
    import subprocess, tempfile
    tmp = tempfile.mktemp(suffix=".wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", voice_path, "-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le",
                    tmp], check=True)
    import wave
    w = wave.open(tmp)
    v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64).reshape(-1, 2).T / 32768
    os.remove(tmp)
    N = int(dur * SR)
    voice = np.zeros((2, N))
    voice[:, :min(N, v.shape[1])] = v[:, :N]
    vr = A.rms_gated(voice)
    vp = float(np.abs(voice).max())
    m = np.zeros((2, N))
    m[:, :min(N, music.shape[1])] = music[:, :N]
    m *= vr * 10 ** (music_rel_db / 20) / max(A.rms_gated(m), 1e-9)
    fx = np.zeros((2, N))
    for c in cues:
        s = sfx(c["kind"], **{k: v for k, v in c.items() if k not in ("kind", "t", "g")})
        s = s / max(np.abs(s).max(), 1e-9) * vp * 0.6
        add(fx, s, c["t"], 10 ** (c.get("g", -8) / 20))
    cr = crackle(dur)
    add(fx, cr / max(np.abs(cr).max(), 1e-9) * vp, 0, 10 ** (crackle_db / 20))
    if np.abs(fx).max() > 0.7 * vp:
        fx *= 0.7 * vp / np.abs(fx).max()
    bus = voice + m + fx
    fo = int(0.8 * SR)
    bus[:, -fo:] *= np.linspace(1, 0, fo)
    bus *= 10 ** (-1.0 / 20) / max(np.abs(bus).max(), 1e-9)
    A.write_wav(out, bus)
    print("ses RMS %.1f dBFS, muzik %+.1f dB (sese gore)" % (A.lin2db(vr), A.lin2db(A.rms_gated(m)) - A.lin2db(vr)))
