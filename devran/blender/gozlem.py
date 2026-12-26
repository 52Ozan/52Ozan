"""Gözlem penceresi: anneyle kızı arkadan, camın önünde. Üç ayrı resim: oda (cam saydam), anne, kız. Hareket ve arkadaki kara delik kurguda eklenir (kurgu/pencere.py).

python gozlem.py --cikti klasor [--en 2112] [--spp 48] [--yalniz oda,anne,kiz]
"""
import argparse, math, os, sys, time
YER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, YER)
import bpy, numpy as np
from mathutils import Matrix
import malzeme, sahne, beden
from orgu import Orgu

KAM, MM, EGIM = np.array([.10, -4.35, 1.42]), 32., math.radians(-.6); PW, PZ0, PZ1 = 2.35, .62, 2.52         # pencere: yarı en, alt ve üst


POZ, BOYUN, KADEME = dict(anne=(.72, .42, .050), kiz=(-.80, -.46, -.045)), dict(anne=.845, kiz=.800), 8      # başın dönüşü, öne eğilmesi, gövdenin yana eğilmesi (radyan); boynun yüksekliği (boya oranı); ara duruş sayısı
KALKIK = dict(anne=.17, kiz=.150)                                        # boyun ekseninden bu kadar uzaktakiler (kalkmış el) başla dönmez


KUTU = dict(anne=(.470, .665, 0., .700), kiz=(.350, .500, 0., .390))         # kişinin karede kapladığı yer (oran; y alttan)


def isik(ad, renk, guc):
    m, nt, N = malzeme.yeni(ad); nt.links.new(N("ShaderNodeEmission", {"Color": (*renk, 1), "Strength": guc}).outputs[0], N("ShaderNodeOutputMaterial").inputs[0]); return m


class Oda:
    def __init__(self):
        self.sc, self.cam = sahne.temiz(); sahne.katmanli(self.sc); sahne.harita(self.sc, np.ones((8, 16, 3), np.float32) * np.float32([.55, .75, 1.]), .016, .016); k = self.kol = bpy.data.collections.new("Oda"); self.sc.collection.children.link(k); B = malzeme.boya
        MT = dict(duvar=B("Duvar", (.30, .31, .32), .55, kir=.45, asinma=.3), cerceve=B("Çerçeve", (.12, .125, .13), .42, metal=.6, asinma=.5), yesil=B("Yeşil", (.02, .20, .19), .5), yer=B("Yer", (.085, .080, .075), .30, kir=.5), ahsap=B("Küpeşte", (.20, .10, .045), .38), lastik=B("Lastik", (.02, .02, .02), .7), teal=isik("Teal", (.10, .95, .85), 5.), amber=isik("Amber", (1., .50, .12), 6.), serit=isik("Şerit", (1., .62, .30), 1.1))
        o = Orgu(4); y0 = .25; L = 7.
        for x0, x1, z0, z1 in ((-L, -PW, -.2, 3.2), (PW, L, -.2, 3.2), (-PW, PW, -.2, PZ0), (-PW, PW, PZ1, 3.2)): o.kutu(((x0 + x1) / 2, y0 + .22, (z0 + z1) / 2), (x1 - x0, .44, z1 - z0), "duvar", None, .02)
        o.kapla(lambda u, v: (np.stack([u, np.full_like(u, y0 - .002), v], 1), np.tile([[0, -1., 0]], (len(u), 1))), -L, -PW - .22, 0, 3.1, 1, 1, "duvar", .5, 1.3, .012, (.015, .03), .01); o.kapla(lambda u, v: (np.stack([u, np.full_like(u, y0 - .002), v], 1), np.tile([[0, -1., 0]], (len(u), 1))), PW + .22, L, 0, 3.1, 1, 1, "duvar", .5, 1.3, .012, (.015, .03), .01); o.kapla(lambda u, v: (np.stack([u, np.full_like(u, y0 - .002), v], 1), np.tile([[0, -1., 0]], (len(u), 1))), -PW - .2, PW + .2, 0, PZ0 - .2, 1, 1, "duvar", .4, 1.3, .012, (.015, .03), .01)
        r = .38; P = []                                                     # köşeleri yuvarlak pencere çerçevesi
        for cx, cz, a0 in ((PW - r, PZ1 - r, 0), (-PW + r, PZ1 - r, 90), (-PW + r, PZ0 + r, 180), (PW - r, PZ0 + r, 270)): P += [(cx + r * math.cos(math.radians(a0 + q)), cz + r * math.sin(math.radians(a0 + q))) for q in np.linspace(0, 90, 12)]
        P = np.array(P + P[:1]); n = len(P); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; d = np.stack([t[:, 1], -t[:, 0]], 1); d[0] = d[-1] = (1, 0)
        for w0, w1, ya, yb, m in ((0., .17, y0 - .05, y0 - .05, "cerceve"), (.0, .0, y0 - .05, y0 + .50, "cerceve"), (.17, .17, y0 - .05, y0 + .02, "cerceve"), (-.035, 0., y0 + .16, y0 + .16, "lastik"), (.045, .06, y0 - .058, y0 - .058, "yesil")): A, C = P + d * w0, P + d * w1; V = np.concatenate([np.stack([A[:, 0], np.full(n, ya), A[:, 1]], 1), np.stack([C[:, 0], np.full(n, yb), C[:, 1]], 1)]); o.ekle(V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], m, .5)
        for (cx, cz), (ax, az) in zip(((PW, PZ1), (-PW, PZ1), (-PW, PZ0), (PW, PZ0)), ((-1, -1), (1, -1), (1, 1), (-1, 1))): q = [(cx, cz)] + [(cx + ax * r * (1 - math.cos(a)), cz + az * r * (1 - math.sin(a))) for a in np.linspace(0, math.pi / 2, 10)]; o.ekle(np.array([(x, y0 + .01, z) for x, z in q]), [(0, i, i + 1) for i in range(1, 10)], "cerceve", .5)      # yuvarlak köşenin ardı
        for i in range(0, n - 1, 2): x, z = P[i] + d[i] * .115; o.donel([(0, .001), (0, .013), (.010, .011), (.012, .001)], "cerceve", 8, (x, y0 - .05, z), (0, -1, 0))
        for x in (-.80, .80): o.kutu((x, y0 + .22, (PZ0 + PZ1) / 2), (.085, .22, PZ1 - PZ0 + .1), "cerceve", None, .02); o.kutu((x, y0 + .10, (PZ0 + PZ1) / 2), (.022, .03, PZ1 - PZ0), "yesil", None, .004)
        o.boru([(x, y0 - .30, .98) for x in np.linspace(-PW - .1, PW + .1, 12)], .026, "ahsap", 14)
        for x in (-2.1, -.80, .80, 2.1): o.boru([(x, y0 - .30, .98), (x, y0 - .24, .90), (x, y0 - .05, .86)], .014, "cerceve", 8)
        o.ekle(np.array([(-L, -8, 0), (L, -8, 0), (L, y0 + .1, 0), (-L, y0 + .1, 0)]), [(0, 1, 2, 3)], "yer", .5); o.ekle(np.array([(-L, -8, 3.05), (L, -8, 3.05), (L, y0 + .1, 3.05), (-L, y0 + .1, 3.05)]), [(3, 2, 1, 0)], "duvar", .5)
        for x in (-PW - .52, PW + .52): o.kutu((x, y0 - .05, 1.62), (.34, .06, .46), "cerceve", None, .012); [o.kutu((x + dx, y0 - .085, 1.62 + dz), (.05, .012, .016), m, None, .003) for dx, dz, m in ((-.09, .13, "teal"), (.0, .13, "teal"), (.09, .13, "amber"), (-.09, .07, "teal"), (.09, -.12, "teal"))]
        o.kutu((0, y0 - .02, PZ1 + .33), (2 * PW, .03, .018), "serit", None, .003); self.oda = o.nesne("Oda", MT, k, 40.); self.kisi, self.ilk = {}, {}
        for ad, x, y, yon in (("anne", .42, -.42, math.pi / 2 + .10), ("kiz", -.26, -.36, math.pi / 2 - .16)): p = beden.yukle(ad, k)["ten"]; c, s = math.cos(yon), math.sin(yon); p.matrix_world = Matrix(((c, -s, 0, x), (s, c, 0, y), (0, 0, 1, 0), (0, 0, 0, 1))); self.kisi[ad] = [p, *p.children_recursive]
        for ad, yer, boy, renk, guc in (("Disk", (-.5, 3.4, 1.55), (6.4, .9), (1., .70, .40), 170.), ("Kemer", (-.2, 3.6, 3.0), (3.2, .5), (1., .80, .58), 60.), ("Dolgu", (0, -3.6, 2.9), (3., 1.5), (.45, .62, 1.), 2.2)):
            l = bpy.data.lights.new(ad, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = boy; l.color = renk; l.energy = guc; w = bpy.data.objects.new(ad, l); k.objects.link(w); w.visible_camera = False; z = np.array(yer) - np.array((0, -.5 if ad != "Dolgu" else 0., 1.3)); z = z / np.linalg.norm(z); x = np.cross((0, 0, 1.), z); x /= np.linalg.norm(x); y = np.cross(z, x); w.matrix_world = Matrix([[float(v) for v in (x[i], y[i], z[i], yer[i])] for i in range(3)] + [[0, 0, 0, 1]])
        c, s = math.cos(EGIM), math.sin(EGIM); sahne.kamera(self.cam, KAM, [(1, 0, 0), (0, -s, c), (0, c, s)], MM); self.sc.cycles.max_bounces = 6

    def poz(self, ad, p):
        """Baş çevirme: p=0 camdan bakar, p=1 ötekine bakar. Boyundan yukarısı yumuşak ağırlıkla döner, gövde hafifçe eğilir (saç ve yaka da aynı kuralla)."""
        don, ege, yan = POZ[ad]; k = self.kisi[ad]
        if ad not in self.ilk:
            L = []
            for o in k: a = o.data.attributes["position"].data if o.type == "CURVES" else o.data.vertices; v = np.zeros(len(a) * 3, np.float32); a.foreach_get("vector" if o.type == "CURVES" else "co", v); L.append(v.reshape(-1, 3))
            self.ilk[ad] = L; T = L[0]; self.boy = {**getattr(self, "boy", {}), ad: float(T[:, 2].max())}
        h = self.boy[ad]; V0 = self.ilk[ad][0]; b = V0[np.abs(V0[:, 2] - BOYUN[ad] * h) < .012 * h]; b = b[np.abs(b[:, 1]) < .06 * h]; m = np.array([b[:, 0].mean(), 0., BOYUN[ad] * h]); yum = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
        for o, v in zip(k, self.ilk[ad]):
            q = v - m; w = yum(q[:, 2] / (.052 * h) + .35) * (1 - yum((np.hypot(q[:, 0], q[:, 1]) / h - KALKIK[ad]) / .04)) * p; a, e = don * w, ege * w; x, z = q[:, 0] * np.cos(e) + q[:, 2] * np.sin(e), -q[:, 0] * np.sin(e) + q[:, 2] * np.cos(e); q = np.stack([x * np.cos(a) - q[:, 1] * np.sin(a), x * np.sin(a) + q[:, 1] * np.cos(a), z], 1) + m; g = yan * p * yum((q[:, 2] / h - .48) / .4); q[:, 1], q[:, 2] = q[:, 1] * np.cos(g) + (q[:, 2] - .5 * h) * np.sin(g), .5 * h + (q[:, 2] - .5 * h) * np.cos(g) - q[:, 1] * np.sin(g)
            a = o.data.attributes["position"].data if o.type == "CURVES" else o.data.vertices; a.foreach_set("vector" if o.type == "CURVES" else "co", q.astype(np.float32).ravel()); o.data.update_tag() if o.type == "CURVES" else o.data.update()

    def cek(self, ad, W, H, spp, sinir=None):
        self.oda.visible_camera = ad == "oda"
        for k, L in self.kisi.items():
            for o in L: o.visible_camera = k == ad; o.hide_render = False
        g, z, _, yer = sahne.cek_kat(self.sc, W, H, spp, f"/tmp/_oda{os.getpid()}.exr", sinir, 1); return g if sinir is None else (g, yer)


def main():
    a = argparse.ArgumentParser(); a.add_argument("--cikti", required=True); a.add_argument("--en", type=int, default=2112); a.add_argument("--spp", type=int, default=48); a.add_argument("--yalniz", default="oda,anne,kiz"); A = a.parse_args(); A.cikti = os.path.abspath(A.cikti); os.makedirs(A.cikti, exist_ok=True); W, H = A.en, round(A.en * 804 / 1920); t = time.time(); O = Oda(); print("kuruldu", round(time.time() - t, 1), flush=True)
    for ad in A.yalniz.split(","):
        t = time.time()
        if ad[-1].isdigit():                                               # ara duruş: anne3 = annenin başı 3/8 dönmüş; yalnız çevresi çekilir
            k = ad[:-1]; O.poz(k, int(ad[-1]) / KADEME); x0, x1, y0, y1 = KUTU[k]; g, yer = O.cek(k, W, H, A.spp, (x0, x1, y0, y1)); np.savez(f"{A.cikti}/{ad}.npz", g=g.astype(np.float16), yer=yer, boy=(W, H))
        else: np.savez(f"{A.cikti}/{ad}.npz", g=O.cek(ad, W, H, A.spp).astype(np.float16))
        print("ODA", ad, round(time.time() - t, 1), flush=True)


if __name__ == "__main__": main()
