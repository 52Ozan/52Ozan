"""Basat — özgün derin uzay sondası (tamamı kodla modellendi). +X: ileri (kara deliğe doğru)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
def mat(ad, renk, metal=0., puruz=.5, bump=None, isik=None, guc=0., coat=0.):
    m = bpy.data.materials.new(ad); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*renk, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = puruz; b.inputs['Coat Weight'].default_value = coat
    if isik: b.inputs['Emission Color'].default_value = (*isik, 1); b.inputs['Emission Strength'].default_value = guc
    if bump:
        tur, olcek, kuvvet = bump; tc = nt.nodes.new('ShaderNodeTexCoord'); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = kuvvet; bp.inputs['Distance'].default_value = .02
        if tur == 'folyo':
            t = nt.nodes.new('ShaderNodeTexVoronoi'); t.feature = 'F1'; t.inputs['Scale'].default_value = olcek; n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = olcek*.6; n.inputs['Detail'].default_value = 5
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'VECTOR'; mx.inputs[0].default_value = .35; nt.links.new(tc.outputs['Object'], n.inputs['Vector']); nt.links.new(tc.outputs['Object'], mx.inputs[4]); nt.links.new(n.outputs['Color'], mx.inputs[5]); nt.links.new(mx.outputs[1], t.inputs['Vector']); nt.links.new(t.outputs['Distance'], bp.inputs['Height'])
        else:
            t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = olcek; t.inputs['Detail'].default_value = 8; nt.links.new(tc.outputs['Object'], t.inputs['Vector']); nt.links.new(t.outputs[0], bp.inputs['Height'])
            r = nt.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = puruz*.7; r.inputs['To Max'].default_value = min(1, puruz*1.35); nt.links.new(t.outputs[0], r.inputs['Value']); nt.links.new(r.outputs[0], b.inputs['Roughness'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
class Kur:
    def __init__(s, kol, kok): s.k, s.kok = kol, kok
    def ekle(s, ad, bm, m, duz=True, pah=0.):
        me = bpy.data.meshes.new(ad); bm.normal_update(); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(ad, me); s.k.objects.link(o); o.parent = s.kok; me.materials.append(m)
        if duz:
            for p in me.polygons: p.use_smooth = True
            me.set_sharp_from_angle(angle=math.radians(32))
        if pah: q = o.modifiers.new('pah', 'BEVEL'); q.width = pah; q.segments = 2; q.limit_method = 'ANGLE'
        return o
    def silindir(s, ad, a, b, r1, m, r2=None, n=32, kapak=True, pah=0.):
        a, b = Vector(a), Vector(b); d = b-a; bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=kapak, segments=n, radius1=r1, radius2=r1 if r2 is None else r2, depth=d.length)
        bm.transform(Matrix.Translation((a+b)/2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()); return s.ekle(ad, bm, m, pah=pah)
    def kutu(s, ad, c, boy, m, R=None, pah=.012):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bm.transform(Matrix.Translation(c) @ (R.to_4x4() if R else Matrix()) @ Matrix.Diagonal((*boy, 1))); return s.ekle(ad, bm, m, duz=False, pah=pah)
    def donel(s, ad, prof, m, n=96, a0=0., a1=2*math.pi):
        """(x, r) profilini X ekseni etrafında döndür"""
        bm = bmesh.new(); tam = abs(a1-a0-2*math.pi) < 1e-6; k = n if tam else n+1
        v = [[bm.verts.new((x, r*math.cos(a0+(a1-a0)*i/n), r*math.sin(a0+(a1-a0)*i/n))) for x, r in prof] for i in range(k)]
        for i in range(n):
            for j in range(len(prof)-1): bm.faces.new((v[i][j], v[i][j+1], v[(i+1) % k][j+1], v[(i+1) % k][j]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return s.ekle(ad, bm, m)
    def kafes(s, ad, a, b, g, m, n=10, r=.014):
        a, b = Vector(a), Vector(b); d = (b-a); L = d.length; Q = d.to_track_quat('X', 'Z').to_matrix(); ks = [Vector((0, g*math.cos(t), g*math.sin(t))) for t in (math.pi/2, math.pi*7/6, math.pi*11/6)]
        bm = bmesh.new()
        def cubuk(p, q, rr):
            dd = q-p; t = bmesh.new(); bmesh.ops.create_cone(t, cap_ends=True, segments=8, radius1=rr, radius2=rr, depth=dd.length); t.transform(Matrix.Translation((p+q)/2) @ dd.to_track_quat('Z', 'Y').to_matrix().to_4x4()); me = bpy.data.meshes.new('t'); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
        P = lambda i, k: a+Q @ (Vector((L*i/n, 0, 0))+ks[k])
        for k in range(3):
            cubuk(P(0, k), P(n, k), r)
            for i in range(n): cubuk(P(i, k), P(i+1, (k+1) % 3), r*.6); cubuk(P(i, k), P(i, (k+1) % 3), r*.6)
        return s.ekle(ad, bm, m)
def kur(kol):
    random.seed(7); kok = bpy.data.objects.new('Basat', None); kol.objects.link(kok); K = Kur(kol, kok)
    koyu = mat('Grafit gövde', (.045, .048, .055), .35, .42, ('noise', 14, .15)); bakir = mat('Bakır folyo (MLI)', (.83, .40, .20), 1., .24, ('folyo', 15, .85)); gumus = mat('Gümüş folyo', (.80, .82, .86), 1., .20, ('folyo', 20, .7))
    seramik = mat('Seramik kalkan', (.62, .60, .57), 0., .75, ('noise', 30, .3)); metal = mat('Titanyum', (.52, .53, .56), 1., .33, ('noise', 40, .06)); beyaz = mat('Beyaz boya', (.78, .79, .80), 0., .45, ('noise', 25, .05), coat=.2)
    lac = mat('Nazar lacivert', (.012, .06, .50), 0., .22, coat=.8); acik = mat('Nazar açık mavi', (.12, .45, .80), 0., .25, coat=.8); siyah = mat('Siyah', (.004, .004, .006), 0., .25, coat=.8)
    kirm = mat('Seyir ışığı', (1, .1, .05), isik=(1, .05, .02), guc=60.); lamba = mat('Çalışma ışığı', (1, 1, 1), isik=(1, .86, .68), guc=26.); cam = mat('Mercek', (.02, .03, .05), .0, .05, coat=1.)
    # gövde: altıgen prizma, folyo paneller
    K.silindir('Gövde', (-1.25, 0, 0), (1.15, 0, 0), 1.0, koyu, n=6, pah=.03)
    for i in range(6):
        t = math.radians(60*i+30); R = Matrix.Rotation(t, 3, 'X'); n = R @ Vector((0, 0, 1)); ap = math.cos(math.pi/6)
        for j, (x, b) in enumerate(((-.78, .78), (.02, .70), (.74, .62))):
            K.kutu(f'Panel {i}{j}', Vector((x, 0, 0))+n*(ap+.018), (b, .80, .035), [bakir, bakir, gumus, koyu, beyaz][(i*2+j*3) % 5] if (i+j) % 4 else bakir, R)
        for j in range(4):
            y = random.uniform(-.3, .3); x = random.uniform(-1, .9); h = random.uniform(.04, .13); K.kutu(f'Donanım {i}{j}', Vector((x, 0, 0))+R @ Vector((0, y, ap+.035+h/2)), (random.uniform(.08, .26), random.uniform(.07, .2), h), random.choice((metal, koyu, beyaz)), R)
    for x in (-1.25, -.36, .40, 1.15): K.donel(f'Çember {x}', [(x-.035, 1.02), (x-.035, 1.075), (x+.035, 1.075), (x+.035, 1.02)], metal, n=6)
    # kalkan: 16 petal, arkasında kaburgalar
    for i in range(16):
        a0 = 2*math.pi*i/16+.012; a1 = 2*math.pi*(i+1)/16-.012; pr = [(2.35, .35), (2.31, .9), (2.18, 1.5), (1.98, 2.02), (1.92, 2.03), (2.11, 1.5), (2.24, .9), (2.28, .35), (2.35, .35)]
        K.donel(f'Petal {i}', pr, seramik, n=8, a0=a0, a1=a1); t = (a0+a1)/2; u = Vector((0, math.cos(t), math.sin(t)))
        K.silindir(f'Kaburga {i}', Vector((2.20, 0, 0))+u*.4, Vector((1.93, 0, 0))+u*1.98, .022, metal, n=8)
        if i % 2 == 0: K.silindir(f'Payanda {i}', Vector((1.15, 0, 0))+u*.9, Vector((2.08, 0, 0))+u*1.52, .026, metal, n=10)
    K.donel('Kalkan çemberi', [(1.90+.03*math.cos(q), 2.0+.035*math.sin(q)) for q in [i*math.pi/6 for i in range(13)]], metal); K.donel('Kalkan göbeği', [(1.15, .55), (1.6, .42), (2.3, .40), (2.3, 0)], gumus)
    # çanak: nazar boncuğu
    f = lambda r: -2.35+.30*(1-(r/1.45)**2)*1.0
    def halka(ad, r0, r1, m, e=0.): K.donel(ad, [(f(r)-e, r) for r in [r0+(r1-r0)*i/10 for i in range(11)]], m)
    halka('Çanak dış', .98, 1.45, lac); halka('Çanak beyaz', .60, .98, beyaz); halka('Çanak mavi', .27, .60, acik); halka('Çanak göz', 0, .27, siyah)
    K.donel('Çanak arka', [(f(r)+.045, r) for r in [1.45*i/14 for i in range(15)]]+[(f(1.45), 1.45)], beyaz); K.donel('Çanak kenarı', [(f(1.45)+.02*math.cos(q), 1.455+.024*math.sin(q)) for q in [i*math.pi/6 for i in range(13)]], metal)
    for i in range(3):
        t = 2*math.pi*i/3+.5; K.silindir(f'Besleme ayağı {i}', (f(1.2), 1.2*math.cos(t), 1.2*math.sin(t)), (-3.12, .06*math.cos(t), .06*math.sin(t)), .014, metal, n=8)
    K.silindir('Besleme', (-3.02, 0, 0), (-3.24, 0, 0), .10, koyu, .07); K.silindir('Çanak direği', (-1.25, 0, 0), (-2.05, 0, 0), .16, metal); K.donel('Çanak göbek', [(-1.95, .38), (-2.06, .30), (-2.06, 0)], koyu)
    # iticiler
    for i in range(6):
        t = math.radians(60*i); c = Vector((-1.3, .72*math.cos(t), .72*math.sin(t))); K.silindir(f'İtici {i}', c, c+Vector((-.26, 0, 0)), .055, koyu, .12, n=24, kapak=False); K.silindir(f'İtici boğaz {i}', c+Vector((.05, 0, 0)), c, .075, metal, n=16)
    # kollar
    K.kafes('Manyetometre kolu', (.1, .95, 0), (.5, 7.6, .7), .13, metal, n=22); K.silindir('Manyetometre', (.5, 7.55, .68), (.53, 8.0, .73), .11, bakir); K.kutu('Manyetometre 2', (.30, 4.4, .36), (.2, .28, .2), beyaz)
    K.kafes('RTG kolu', (.1, -.55, .78), (-.5, -3.0, 3.3), .15, metal, n=12)
    d = Vector((-.6, -2.45, 2.52)).normalized(); o = Vector((-.5, -3.0, 3.3)); K.silindir('RTG', o, o+d*1.35, .20, koyu, n=24)
    yan = d.orthogonal().normalized()
    for i in range(8):
        q = Matrix.Rotation(2*math.pi*i/8, 3, d) @ yan; R = Matrix((d, q, d.cross(q))).transposed(); K.kutu(f'RTG kanat {i}', o+d*.68+q*.36, (1.22, .34, .014), koyu, R, pah=0)
    K.kafes('Kamera kolu', (.3, -.45, -.82), (.7, -2.1, -3.0), .11, metal, n=9); K.kutu('Tarama platformu', (.75, -2.2, -3.12), (.55, .38, .34), beyaz); K.silindir('Teleskop', (.85, -2.2, -3.12), (1.42, -2.2, -3.12), .14, koyu); K.silindir('Mercek', (1.38, -2.2, -3.12), (1.425, -2.2, -3.12), .115, cam)
    for y, z, L in ((.7, -.7, 5.2), (-.25, 1.0, 4.4)): K.silindir('Anten', (-.9, y, z), (-2.4, y*L, z*L*.8), .009, metal, n=6)
    # ışıklar
    kr = [K.silindir(f'Seyir {i}', p, Vector(p)+Vector((0, 0, .05)), .035, kirm, n=12) for i, p in enumerate(((.53, 8.02, .75), tuple(o+d*1.38), (.75, -2.2, -2.92)))]
    for i, (p, h) in enumerate((((-1.12, .9, .72), (-2.2, .2, .2)), ((-1.12, -.9, -.6), (-2.2, -.3, -.2)), ((1.0, .2, 1.12), (2.0, .4, 1.9)))):
        K.kutu(f'Lamba {i}', p, (.07, .1, .07), lamba); L = bpy.data.lights.new(f'Lamba {i}', 'SPOT'); L.energy = 60; L.color = (1, .85, .66); L.spot_size = 1.7; L.spot_blend = .7; L.shadow_soft_size = .05; lo = bpy.data.objects.new(f'Lamba ışığı {i}', L); kol.objects.link(lo); lo.parent = kok; lo.location = p; lo.rotation_mode = 'QUATERNION'; lo.rotation_quaternion = (Vector(h)-Vector(p)).to_track_quat('-Z', 'Y')
    c = bpy.data.curves.new('BASAT', 'FONT'); c.body = 'BASAT'; c.size = .30; c.extrude = .004; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.materials.append(beyaz)
    t = bpy.data.objects.new('Yazı', c); kol.objects.link(t); t.parent = kok; R = Matrix.Rotation(math.radians(30), 3, 'X'); t.matrix_local = Matrix.Translation(R @ Vector((0, 0, math.cos(math.pi/6)+.045))) @ (R @ Matrix(((-1, 0, 0), (0, -1, 0), (0, 0, 1)))).to_4x4()
    return kok, kirm
