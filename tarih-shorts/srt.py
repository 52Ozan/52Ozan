"""Videolarin ekran yazilarindan SRT altyazi dosyasi uretir: python3 srt.py <anahtar> ..."""
import os, sys
import make
from engine import Caption, Stamp, Quote, Big


def ts(t):
    ms = int(round(t * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def items(ov):
    out = []
    for o in ov:
        if isinstance(o, Caption):
            out.append((o.t0, o.t1, o.text))
        elif isinstance(o, Stamp):
            out.append((o.t0, o.t1, o.l1 + (" · " + o.l2 if o.l2 else "")))
        elif isinstance(o, Quote):
            out.append((o.t0, o.t1, "“" + o.text + "”" + ("\n— " + o.by if o.by else "")))
        elif isinstance(o, Big):
            out.append((o.t0, o.t1, o.text + ("\n" + o.sub if o.sub else "")))
    return sorted(out)


for key in sys.argv[1:]:
    fn, title = make.VIDEOS[key]
    dur, shots, ov, mus, cues = fn()
    its = items(ov)
    # ust uste binenleri (damga + altyazi) tek blokta birlestir
    merged = []
    for t0, t1, tx in its:
        if merged and t0 < merged[-1][1] - 0.05:
            p0, p1, ptx = merged[-1]
            merged[-1] = (p0, t0, ptx)
            merged.append((t0, max(p1, t1), ptx + "\n" + tx if p1 > t1 else tx))
        else:
            merged.append((t0, t1, tx))
    os.makedirs("altyazi", exist_ok=True)
    p = os.path.join("altyazi", title + ".srt")
    with open(p, "w", encoding="utf-8") as f:
        for i, (t0, t1, tx) in enumerate(merged, 1):
            f.write(f"{i}\n{ts(t0)} --> {ts(t1)}\n{tx}\n\n")
    print(p)
