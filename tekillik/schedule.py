"""Tuş vuruşlarının zaman çizelgesi: hem görüntü hem ses bunu okur."""
import numpy as np
rng = np.random.default_rng(11)
def typing(t, base, text, cps, jit=.45):
    out = []
    for i, c in enumerate(text):
        dt = 1/cps*(1+jit*rng.uniform(-1, 1)) * (1.55 if i and text[i-1] == " " else 1)
        t += dt; out.append((t, base+text[:i+1]))
    return t, out
def write(fn, ev):
    with open(fn, "w") as f:
        for t, s in ev: f.write(f"{t:.4f}\t{s}\n")
t, ev = typing(1.35, "", "Bana yapay zeka tekilliğini hissettiren bir video yap", 13.5)
write("assets/keys1.txt", ev); print("prompt1 biter", t)
t, ev = typing(87.4, "", "Bana insan olmayı anlat", 11)
print("anlat", t); t += 1.5
s = "Bana insan olmayı anlat"
for i in range(5): t += .13; s = s[:-1]; ev.append((t, s))
t += .75; t, e2 = typing(t, s, "hissettir", 6.2, .3); ev += e2
write("assets/keys2.txt", ev); print("prompt2 biter", t)
