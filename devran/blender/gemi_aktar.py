"""Gemiyi motorun eğri uzay izleyicisi için dışa aktarır: üçgenler, yüz başına renk / ışıma. Kullanım: python gemi_aktar.py cikti.npz"""
import sys
import numpy as np
import bpy, sahne, gemi
# malzemelerin ortalaması: renk, ışıma, metal, pürüz
OZET = dict(Seramik=((.58, .56, .52), 0, 0, .45), Fildişi=((.44, .41, .35), 0, 0, .5), Gri=((.18, .185, .19), 0, .1, .45), Grafit=((.040, .041, .046), 0, .1, .5), Firuze=((.012, .175, .205), 0, 0, .35), Bakır=((.72, .345, .20), 0, 1, .3), Titan=((.28, .26, .235), 0, 1, .38), Çelik=((.56, .55, .53), 0, 1, .3), Alt=((.016, .016, .018), 0, .2, .6), Boru=((.30, .29, .27), 0, 0, .5), Yazı=((.022, .024, .028), 0, 0, .4), Folyo=((.88, .52, .24), 0, 1, .22), Radyatör=((.022, .023, .026), (.060, .0095, .002), .2, .4), Kırmızı=((.42, .035, .02), 0, 0, .4))
OZET.update({"Gümüş folyo": ((.70, .69, .66), 0, 1, .25), "Açık yazı": ((.70, .67, .61), 0, 0, .4), "Pencere": ((.02, .02, .02), (1.1, .62, .31), 0, .1), "Lomboz": ((.02, .02, .02), (1.3, .75, .40), 0, .1), "Kubbe camı": ((.05, .07, .08), (.05, .045, .035), 0, .05), "Beyaz çakar": ((0, 0, 0), 0, 0, .5), "Kırmızı seyir": ((0, 0, 0), (26, 1.2, .5), 0, .5), "Firuze seyir": ((0, 0, 0), (1., 17, 20), 0, .5), "Projektör": ((0, 0, 0), (34, 29, 22), 0, .5), "Motor": ((0, 0, 0), 0, 0, .5), "İç ışık": ((0, 0, 0), (3.2, 1.9, 1.), 0, .5),
             "Tavan camı": ((.02, .02, .02), (.62, .40, .19), 0, .05)})


def aktar(yol):
    sc, cam = sahne.temiz(); kok, don, MT = gemi.kur(); c = {}; bpy.context.view_layer.update()
    for k in (0, 1):
        V, F, A, n = [], [], [], 0
        for o in bpy.data.objects:
            if o.type != "MESH" or (o.parent == don) != (k == 0): continue
            me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", t); pi = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get("polygon_index", pi); mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); var = np.empty(len(me.polygons), np.float32); me.attributes["var"].data.foreach_get("value", var)
            ad = [m.name.split(".")[0] for m in me.materials]; ic = np.array([a not in OZET for a in ad]); T = np.array([[*OZET.get(a, ((0, 0, 0), 0, 0, .5))[0], *(np.zeros(3) + OZET.get(a, ((0, 0, 0), 0, 0, .5))[1]), *OZET.get(a, ((0, 0, 0), 0, 0, .5))[2:]] for a in ad], np.float32); m = mi[pi]; tut = ~ic[m]
            a = T[m]; a[:, :3] *= (.86 + .28 * var[pi])[:, None]; a[:, 3:6] *= np.where(np.isin(np.array(ad)[m], ["Pencere", "Lomboz"]), np.where(var[pi] < .2, .05, .5 + var[pi]), 1.)[:, None]; V.append(v.reshape(-1, 3)); F.append(t.reshape(-1, 3)[tut] + n); A.append(a[tut]); n += len(me.vertices)
        c.update({f"V{k}": np.concatenate(V), f"F{k}": np.concatenate(F).astype(np.uint32), f"A{k}": np.concatenate(A).astype(np.float32)}); print("parça", k, c[f"V{k}"].shape, c[f"F{k}"].shape)
    np.savez(yol, **c)


if __name__ == "__main__": aktar(sys.argv[1])
