"""Sahneyi kurar. Hem arayuzlu Blender 4.0+ hem de `bpy` modulu ile calisir."""
import bpy, os, re, math
from mathutils import Vector, Matrix, Quaternion

KLASOR = os.path.dirname(os.path.abspath(__file__))

def osl_metni(ad):
    kod = open(os.path.join(KLASOR, "kara_delik.osl"), encoding="utf-8").read()
    if ad == "yildizlar.osl":
        # Dunya arka plani, mercegin icindeki gokyuzu fonksiyonunun aynisini kullanir
        govde = kod[:kod.index("// Disk yoğunluğu")]
        kod = govde + "shader yildizlar(output color Renk = 0)\n{\n    Renk = gokyuzu(-I);\n}\n"
    m = bpy.data.texts.get(ad) or bpy.data.texts.new(ad)
    m.clear(); m.write(kod)
    return m

def script_dugumu(agac, metin, konum):
    d = agac.nodes.new("ShaderNodeScript")
    d.mode = 'INTERNAL'; d.script = metin; d.location = konum; d.width = 260
    return d

def kur(cozunurluk=(1920, 1080), ornek=8):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.shading_system = True
    s.cycles.samples = ornek
    s.cycles.use_adaptive_sampling = False
    s.cycles.max_bounces = 0
    s.cycles.pixel_filter_type = 'BLACKMAN_HARRIS'
    s.render.resolution_x, s.render.resolution_y = cozunurluk
    s.render.fps = 24
    s.view_settings.view_transform = 'Filmic'
    s.view_settings.look = 'Medium High Contrast'
    s.render.use_persistent_data = True

    # Mercek: icinde geodezik hesaplanan kure
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=30)
    mercek = bpy.context.object; mercek.name = "Mercek"
    bpy.ops.object.shade_smooth()
    mat = bpy.data.materials.new("Kara delik"); mat.use_nodes = True
    a = mat.node_tree; a.nodes.clear()
    sc = script_dugumu(a, osl_metni("kara_delik.osl"), (0, 0))
    em = a.nodes.new("ShaderNodeEmission"); em.location = (340, 0)
    ck = a.nodes.new("ShaderNodeOutputMaterial"); ck.location = (560, 0)
    mercek.data.materials.append(mat)

    w = bpy.data.worlds.new("Uzay"); s.world = w; w.use_nodes = True
    wa = w.node_tree; wa.nodes.clear()
    ws = script_dugumu(wa, osl_metni("yildizlar.osl"), (0, 0))
    bg = wa.nodes.new("ShaderNodeBackground"); bg.location = (340, 0)
    wo = wa.nodes.new("ShaderNodeOutputWorld"); wo.location = (560, 0)

    kam = bpy.data.objects.new("Kamera", bpy.data.cameras.new("Kamera"))
    s.collection.objects.link(kam); s.camera = kam
    kam.data.clip_end = 1000
    return s, mercek, kam, (a, sc, em, ck), (wa, ws, bg, wo)

def bagla(m, w):
    """Script derlendikten sonra soketleri baglar."""
    a, sc, em, ck = m
    a.links.new(sc.outputs["Renk"], em.inputs["Color"])
    a.links.new(em.outputs[0], ck.inputs["Surface"])
    wa, ws, bg, wo = w
    wa.links.new(ws.outputs["Renk"], bg.inputs["Color"])
    wa.links.new(bg.outputs[0], wo.inputs["Surface"])

SOKET = {"float": "NodeSocketFloat", "int": "NodeSocketInt", "color": "NodeSocketColor", "vector": "NodeSocketVector"}

def osl_derle(dugum):
    """OSL derler. Blender 4.x bunu kendi yapar; `bpy` modulunde oslquery
    paketi bulunmadigi icin bayt kodu ve soketler elle yerlestirilir."""
    from cycles import osl
    rapor = lambda tur, mesaj: print("OSL:", mesaj)
    try:
        return osl.update_script_node(dugum, rapor)
    except ImportError:
        pass
    tamam, _, kod, ozet = osl.update_internal_script(rapor, dugum.script)
    if not tamam:
        raise RuntimeError("OSL derlenemedi")
    dugum.bytecode, dugum.bytecode_hash = kod, ozet
    metin = re.sub(r"//.*", "", dugum.script.as_string())
    imza = re.search(r"shader\s+\w+\((.*?)\)\s*\{", metin, re.S).group(1)
    for cikti, tip, ad, deger in re.findall(
            r"(output\s+)?(float|int|color|vector)\s+(\w+)\s*=\s*(color\([^)]*\)|[-\d.]+)", imza):
        yer = dugum.outputs if cikti else dugum.inputs
        so = yer.new(SOKET[tip], ad)
        if not cikti:
            if tip == "color":
                r = [float(q) for q in re.findall(r"[-\d.]+", deger)]
                so.default_value = (*r, 1.0) if len(r) == 3 else (r[0],) * 3 + (1.0,)
            else:
                so.default_value = int(deger) if tip == "int" else float(deger)
    return True

def bak(kam, konum, hedef, yatis=0.0):
    y = (Vector(hedef) - Vector(konum)).normalized()
    q = y.to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), yatis)
    kam.rotation_mode = 'QUATERNION'
    kam.location = konum; kam.rotation_quaternion = q

# --- Final cekimi: 11,5 sn hareket + 1,5 sn bekleme, 24 kare/sn -------------------------------------
# sn, uzaklik, yukseklik(der), cevrim(der), yatis(der), ekranda yer x, y (kare genisligi = 1)
CEKIM = [
    (0.0, 27.0, 4.6,  0.0,  -9,  1.35, -0.95),
    (2.2, 26.0, 4.2,  4.0, -10,  1.02, -0.72),
    (4.6, 22.0, 3.4, 12.0, -13,  0.33, -0.17),
    (7.2, 15.5, 2.6, 24.0, -15,  0.20, -0.02),
    (9.2, 18.5, 3.8, 33.0, -14,  0.07,  0.00),
    (11.5, 28.0, 6.8, 42.0, -13,  0.00,  0.01),
]
KARE = 312
LENS = 46

def ara(t):
    """Anahtarlar arasi duzgun (monoton Hermite) gecis."""
    k = CEKIM; n = len(k)
    t = min(max(t, k[0][0]), k[-1][0])
    i = max(j for j in range(n - 1) if k[j][0] <= t)
    def egim(j, c):
        if j == 0 or j == n - 1: return 0.0
        a = (k[j][c] - k[j-1][c]) / (k[j][0] - k[j-1][0])
        b = (k[j+1][c] - k[j][c]) / (k[j+1][0] - k[j][0])
        return 0.0 if a * b <= 0 else 2 * a * b / (a + b)
    h = k[i+1][0] - k[i][0]; u = (t - k[i][0]) / h
    r = []
    for c in range(1, 7):
        r.append((2*u**3 - 3*u*u + 1) * k[i][c] + (u**3 - 2*u*u + u) * h * egim(i, c)
                 + (-2*u**3 + 3*u*u) * k[i+1][c] + (u**3 - u*u) * h * egim(i+1, c))
    return r

def cekim_kamerasi(kam, kare):
    D, el, az, yatis, sx, sy = ara((kare - 1) / 24)
    el, az = math.radians(el), math.radians(az - 90)
    konum = Vector((D * math.cos(el) * math.cos(az), D * math.cos(el) * math.sin(az), D * math.sin(el)))
    f = LENS / 36.0
    yon = Vector((sx, sy, -f)).normalized()                   # kara deligin kamera uzayindaki yonu
    q = (-konum).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), math.radians(yatis))
    kam.rotation_mode = 'QUATERNION'
    kam.location = konum
    kam.rotation_quaternion = q @ yon.rotation_difference(Vector((0, 0, -1))) 

def canlandir(s, kam, dugum):
    kam.data.lens = LENS
    s.frame_start, s.frame_end = 1, KARE
    onceki = None
    for k in range(1, KARE + 1):
        cekim_kamerasi(kam, k)
        if onceki and onceki.dot(kam.rotation_quaternion) < 0: kam.rotation_quaternion.negate()
        onceki = kam.rotation_quaternion.copy()
        kam.keyframe_insert("location", frame=k); kam.keyframe_insert("rotation_quaternion", frame=k)
    z = dugum.inputs["Zaman"]
    # Diskin donusu dogrusal: ifade yerine surucu, .blend tek basina calissin
    d = z.driver_add("default_value").driver
    d.type = 'SCRIPTED'; d.expression = "frame/48 - 3.0"
