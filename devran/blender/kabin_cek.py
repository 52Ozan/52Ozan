"""Kabin çekimlerinin (g, j) Cycles kareleri. Sahne bir kez kurulur, eksik dosyalar sırayla çekilir.

python kabin_cek.py g j --cikti klasor [--spp 12]
Aradaki kareler kurgu/birlestir.py içinde gerçek geometriyle kurulur; onun için şunlar yazılır:
  {cekim}_{kare}_g.npz   anahtar kare (24 karede bir; kapaktan geçerken 12)
  {cekim}_{kare}_d.npz   büyük çay damlasının çevresi (4 karede bir): içindeki yansıma taşınarak kurulamaz
  j_{kare}_n.npz         uçan not (hızlıyken her karede, sonra 2 karede bir)
  {cekim}_{kare}_c.npz   havada uçan hiçbir şey olmadan temiz kabin
  j_{kare}_a.npz, _p.npz yalnız alarm ışığı ve yalnız kabin lambaları: yanıp sönme kurguda siren sesine göre verilir
  kabin_ag.npz           duran parçaların üçgenleri (derinlik haritası için)
"""
import argparse, os, sys, time
sec = argparse.ArgumentParser(); sec.add_argument("cekim", nargs="+"); sec.add_argument("--cikti", required=True); sec.add_argument("--spp", type=int, default=12); sec.add_argument("--en", type=int, default=1600); A = sec.parse_args(); A.cikti = os.path.abspath(A.cikti); sys.argv = ["cek.py", "x"]
YER = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, YER); os.chdir(YER)
import bpy, numpy as np
import cek, cekimler as C, kabin, kabin_yol as Y, sahne

ANAHTAR = dict(g=[*range(0, 193, 24), 204, 216, 228, 240, 264, 288, 312, 335], j=[*range(0, 265, 24), 287]); DAMLA = dict(g=[*range(174, 216, 6), *range(220, 264, 4)], j=range(76, 284, 4)); NOT = dict(g=(), j=[*range(151, 183), *range(184, 252, 2)]); TEMIZ = dict(g=(162,), j=(60, 180)); ISIK = dict(g=(), j=(0, 48, 96, 144, 192, 240, 287))
W, H = A.en, int(A.en * C.H0 / C.W0); EXR = f"/tmp/_{os.getpid()}.exr"


def ag(G):
    """Duran parçaların üçgenleri, kabin eksenlerinde."""
    G.kur(C.durum("g", 4.)); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); K = np.array(G.kok.matrix_world.inverted()); V, F, N, ad, n = [], [], [], [], 0
    for o in G.kol.objects:
        if o.type != "MESH" or o.name.split()[0] in ("Nazar", "Damla", "Damlacık", "Çay", "Kaşık", "Toz", "Boncuk"): continue
        m = o.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); v = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", v); f = np.empty(len(m.loop_triangles) * 3, np.int32); m.loop_triangles.foreach_get("vertices", f)
        M = K @ np.array(o.matrix_world); v = v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; V.append(v.astype(np.float32)); F.append(f.reshape(-1, 3) + n); N.append(np.full(len(f) // 3, len(ad), np.int32)); n += len(v); ad.append(o.name)
    return dict(V=np.concatenate(V), F=np.concatenate(F), N=np.concatenate(N), ad=np.array(ad))


def isik(G, s, alarm, f):
    """Tek ışık geçişi (yarı boy): kara deliğin ışığı kapalı, yalnız alarm ya da yalnız kabin lambaları açık."""
    n = [G.sc.world.node_tree.nodes[x].outputs[0] for x in ("Işık", "Yansı", "Kırılma")]; eski = [x.default_value for x in n]; G.kur(s)
    for x in n: x.default_value = 0.
    G.alarm.data.energy = 2600. if alarm else 0.; G.lamba.data.energy = 0. if alarm else s.get("lamba", 26.); G.MT["serit"].node_tree.nodes["Güç"].outputs[0].default_value = 0. if alarm else s.get("serit", 1.3); G.MT["ekran"].node_tree.nodes["Güç"].outputs[0].default_value = 0. if alarm else 1.6
    G.sc.cycles.use_denoising = True; g = sahne.cek(G.sc, W // 2, H // 2, 10, EXR, None, f)[0]
    for x, v in zip(n, eski): x.default_value = v
    return dict(g=g.astype(np.float16))


def temiz(G, s, f, b):
    G.cek(s, W, H, 1, f, EXR, (0, 0, 32, 32)); X = [G.boncuk, *G.ip, G.damla, *G.ucan.values(), G.toz] + ([G.kagit] if s["ad"] == "j" else []); eski = [x.hide_render for x in X]
    for x in X: x.hide_render = True
    g = sahne.cek(G.sc, W // b, H // b, A.spp, EXR, None, f)[0]
    for x, v in zip(X, eski): x.hide_render = v
    return dict(g=g.astype(np.float16))


def yama(G, s, f, k): g, k = G.cek(s, W, H, A.spp, f, EXR, k); return dict(g=g.astype(np.float16), kutu=np.array(k))


def main():
    os.makedirs(A.cikti, exist_ok=True); cek.motor_kur(); G = kabin.Kabin(); IS = [("kabin_ag", lambda: ag(G))]
    for ad in A.cekim:
        s = lambda f, ad=ad: C.durum(ad, f / C.FPS); IS += [(f"{ad}_{f:04d}_g", lambda f=f, s=s: dict(g=G.cek(s(f), W, H, A.spp, f, EXR).astype(np.float16))) for f in ANAHTAR[ad]] + [(f"{ad}_{f:04d}_c", lambda f=f, s=s, b=1 if ad == "g" else 2: temiz(G, s(f), f, b)) for f in TEMIZ[ad]]
        IS += [(f"{ad}_{f:04d}_{e}", lambda f=f, s=s, e=e: isik(G, s(f), e == "a", f)) for f in ISIK[ad] for e in "ap"]
        IS += [(f"{ad}_{f:04d}_d", lambda f=f, s=s, k=k: yama(G, s(f), f, k)) for f in DAMLA[ad] if f not in ANAHTAR[ad] and (k := Y.damla_alani(ad, f, W, H))] + [(f"{ad}_{f:04d}_n", lambda f=f, s=s, k=k: yama(G, s(f), f, k)) for f in NOT[ad] if f not in ANAHTAR[ad] and (k := Y.not_alani(ad, f, W, H))]
    for ad, yap in IS:
        y = f"{A.cikti}/{ad}.npz"
        if os.path.exists(y): continue
        t = time.time(); np.savez(y[:-4] + "_.npz", **yap()); os.replace(y[:-4] + "_.npz", y); print(f"KABIN {ad} {time.time() - t:.1f}", flush=True)


if __name__ == "__main__": main()
