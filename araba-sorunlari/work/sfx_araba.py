

# ---- araba efektleri (bu proje için) ----
def sfx_tikrole(sd):
    n = int(.13 * SR); t = tt(n)
    y = np.sin(2 * np.pi * 900 * t) * np.exp(-t / .006) + .8 * hpf(nz(n, sd), 1800) * np.exp(-t / .004) + .7 * np.sin(2 * np.pi * 180 * t) * np.exp(-t / .03)
    m = int(.045 * SR); y[m:] += .5 * y[:-m]
    return y, 0


def sfx_squeal(sd):
    n = int(1.25 * SR); t = tt(n); u = t / 1.25
    f = 2350 + 260 * np.sin(np.pi * u) + 45 * np.sin(2 * np.pi * 27 * t) - 500 * np.maximum(0, u - .75)
    ph = np.cumsum(2 * np.pi * f / SR); a = np.minimum(t / .06, 1) * (1 - u) ** .5 * (1 + .35 * np.sin(2 * np.pi * 31 * t))
    y = (np.sin(ph) + .45 * np.sin(1.502 * ph) + .25 * np.sin(2.01 * ph)) * a
    y += .35 * svf(nz(n, sd), 3200 * np.ones(n), .3) * a
    return edges(lp1(y, 5200), .01, .08), 0


def sfx_engine(sd):
    n = int(1.7 * SR); t = tt(n); f = 26 + 30 * np.minimum(t / .5, 1) * np.exp(-np.maximum(0, t - .5) / .9) + 8
    ph = np.cumsum(2 * np.pi * f / SR); y = sum(np.sin(k * ph + k) / k ** .8 for k in range(1, 9))
    y = np.tanh(1.6 * y) + .35 * lp1(nz(n, sd), 900) * (1 + np.sin(ph))
    return edges(lp1(y, 1500) * np.minimum(t / .08, 1) * np.minimum((1.7 - t) / .5, 1), .01, .05), 0


def sfx_crank(sd):
    n = int(1.25 * SR); t = tt(n); r = 6.2 - 2.2 * t
    ph = np.cumsum(2 * np.pi * r / SR); g = np.maximum(0, np.sin(ph)) ** 2; p2 = np.cumsum(2 * np.pi * (70 + 75 * g) / SR)
    y = np.tanh(1.5 * (np.sin(p2) + .6 * np.sin(2 * p2) + .4 * np.sin(3 * p2))) * (.35 + .65 * g) + .3 * lp1(nz(n, sd), 1500) * g
    return edges(y * np.minimum((1.25 - t) / .35, 1), .01, .05), 0


def sfx_steam(sd):
    n = int(1.5 * SR); t = tt(n)
    y = hpf(nz(n, sd), 2200) * np.minimum(t / .12, 1) * np.minimum((1.5 - t) / .7, 1) * (1 + .2 * np.sin(2 * np.pi * 9 * t))
    return edges(y, .01, .05), 0


def sfx_geyser(sd):
    n = int(1.7 * SR); t = tt(n)
    y = svf(nz(n, sd), 500 + 2600 * np.minimum(t / .15, 1), .5) + .8 * lp1(nz(n, sd + 1), 500)
    y = y * np.minimum(t / .03, 1) * np.minimum((1.7 - t) / .9, 1) + .8 * np.sin(np.cumsum(2 * np.pi * (45 + 90 * np.exp(-t / .1)) / SR)) * np.exp(-t / .3)
    return y, 0


def sfx_rattle(sd):
    n = int(1.3 * SR); y = np.zeros(n); m = int(.07 * SR); tm = tt(m); k = 0; ti = 0.
    while ti < 1.2:
        y2 = (np.sin(2 * np.pi * (240 + 60 * (k % 3)) * tm) + .5 * nz(m, sd + k)) * np.exp(-tm / .014)
        put(y, y2, int(ti * SR), .7 + .3 * (k % 2)); ti += .062; k += 1
    return edges(y, .005, .1), 0


def sfx_scrape(sd):
    n = int(.7 * SR); t = tt(n)
    y = svf(nz(n, sd), 1400 + 500 * np.sin(2 * np.pi * 14 * t), .25) * (1 + .7 * np.sin(2 * np.pi * 43 * t)) * np.minimum(t / .02, 1) * np.minimum((.7 - t) / .3, 1)
    return y, 0


def sfx_horn(sd):
    n = int(.55 * SR); t = tt(n); y = np.zeros(n)
    for a, b in ((0, .16), (.24, .53)):
        e = np.clip((t - a) / .012, 0, 1) * np.clip((b - t) / .03, 0, 1)
        for f in (415, 523): y += e * np.tanh(2 * np.sin(2 * np.pi * f * t))
    return lp1(y, 2800), 0


SFX_FUNCS.update(tik=sfx_tikrole, squeal=sfx_squeal, engine=sfx_engine, crank=sfx_crank, steam=sfx_steam, geyser=sfx_geyser, rattle=sfx_rattle, scrape=sfx_scrape, horn=sfx_horn)
STEREO_KINDS |= {"steam", "geyser"}
