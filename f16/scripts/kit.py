"""Building tools for the cockpit. Everything is placed by "where it is in the picture" (u, v in a 1920 x 1126 view)
plus how far away it is (mm), so every part sits exactly where the real one is, but is true 3D."""
import bpy, math, os
from mathutils import Matrix, Vector, Euler
H = os.path.dirname(os.path.abspath(__file__)); TEX = H + '/../textures/'; FONT = H + '/../fonts/'
W, HH, CX, CY, F = 1920, 1126, 960., 563., 1233.
PITCH = 18.8
ROOT = Euler((math.radians(90 - PITCH), 0, 0)).to_matrix().to_4x4()     # the pilot's eye is the zero point; x right, y forward, z up
M = {}
COL = {}


def ray(u, v): return Vector(((u - CX) / F, -(v - CY) / F, -1.))


def P(u, v, d): return ray(u, v) * d / 1000.


def coll(n):
    if n not in COL: COL[n] = bpy.data.collections.new(n); bpy.context.scene.collection.children.link(COL[n])
    return COL[n]


CUR = ['Front']


def add(name, data, mat=None, mw=None):
    o = bpy.data.objects.new(name, data); coll(CUR[0]).objects.link(o); o.matrix_world = ROOT @ (mw or Matrix())
    if mat: (data.materials.append(M[mat]) if not len(data.materials) else None)
    return o


class Pl:
    """a flat panel: goes through (u, v) at distance d; yaw turns it to the right, pitch turns its face up"""
    def __init__(s, u, v, d, yaw=0, pitch=0):
        s.o = P(u, v, d); r = (Matrix.Rotation(math.radians(yaw), 3, 'Y') @ Matrix.Rotation(math.radians(-pitch), 3, 'X')); s.r = r; s.ex, s.ey, s.n = r.col[0].copy(), r.col[1].copy(), r.col[2].copy()
        s.m = Matrix.Translation(s.o) @ r.to_4x4()

    def at(s, u, v, z=0):
        """local place (m) of picture point u, v at height z (mm) above the panel"""
        q = ray(u, v); o = s.o + s.n * z / 1000; t = o.dot(s.n) / q.dot(s.n); p = q * t - o; return Vector((p.dot(s.ex), p.dot(s.ey)))

    def world(s, u, v, z=0): p = s.at(u, v, z); return s.o + s.ex * p.x + s.ey * p.y + s.n * z / 1000

    def k(s, u, v, z=0): return (s.at(u + .5, v, z) - s.at(u - .5, v, z)).length                                   # metres per pixel


def rounded(p, r, n=5):
    """round the corners of a polygon. r: one number or one per corner"""
    if not r: return [Vector(q) for q in p]
    out = []; N = len(p); p = [Vector(q[:2]) for q in p]
    for i in range(N):
        a, b, c = p[i - 1], p[i], p[(i + 1) % N]; q = r[i] if isinstance(r, (list, tuple)) else r
        if q <= 0: out.append(b); continue
        e, f = (a - b), (c - b); le, lf = e.length, f.length; e, f = e / le, f / lf; ang = e.angle(f, math.pi)
        if ang > math.radians(174): out.append(b); continue
        t = min(q / math.tan(ang / 2), le * .49, lf * .49); q = t * math.tan(ang / 2); m = (e + f).normalized(); ce = b + m * (q / math.sin(ang / 2)); s, z = b + e * t - ce, b + f * t - ce; w = s.angle_signed(z, 0) if s.length and z.length else 0
        for j in range(n + 1): g = -w * j / n; out.append(ce + Vector((s.x * math.cos(g) - s.y * math.sin(g), s.x * math.sin(g) + s.y * math.cos(g))))
    return out


def plate(pl, pts, z0, z1, mat, r=0, b=.5, holes=(), name='plate', px=True):
    """flat piece with outline pts (picture coordinates of its front edge), from height z0 to z1 (mm), edge rounding b (mm). holes: lists of points or (points, radius)"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; t = z1 - z0; b = min(b, t * .49); cu.bevel_depth = b / 1000; cu.offset = -b / 1000; cu.bevel_resolution = 2; cu.extrude = max(0, t / 2 - b) / 1000
    for i, h in enumerate([(pts, r), *[(h if isinstance(h, tuple) else (h, 0)) for h in holes]]):
        q = rounded(*h); q = [pl.at(a.x, a.y, z1) if px else Vector((a.x / 1000, a.y / 1000)) for a in q]
        s = cu.splines.new('POLY'); s.points.add(len(q) - 1); s.use_cyclic_u = True
        for a, c in zip(s.points, q): a.co = (c.x, c.y, 0, 1)
    o = add(name, cu, mat, pl.m @ Matrix.Translation((0, 0, (z0 + z1) / 2000)))
    if holes: check(o, cu)
    return o


def area(p): return abs(sum(a.co.x * b.co.y - b.co.x * a.co.y for a, b in zip(p, [*p[1:], p[0]]))) / 2


def check(o, cu):
    """Blender sometimes fills a hole by mistake: measure the front, and turn the start of the hole until it is open"""
    want = area(cu.splines[0].points) - sum(area(s.points) for s in list(cu.splines)[1:])
    for t in range(8):
        bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); z = max(v.co.z for v in m.vertices); got = sum(f.area for f in m.polygons if all(m.vertices[i].co.z > z - 1e-6 for i in f.vertices)); e.to_mesh_clear()
        if got < want * 1.12 + 1e-7: return
        for s in list(cu.splines)[1:]:
            c = [tuple(q.co) for q in s.points]; c = c[::-1] if t % 2 == 0 else c[1:] + c[:1]
            for q, x in zip(s.points, c): q.co = (x[0] * (1 + .004 * t) + (t > 2) * 2e-5, x[1] * (1 + .004 * t), 0, 1)
    print('hole stays closed:', o.name, cu.name, got / want)


def rect(u0, v0, u1, v1): return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def turned(u, v, w, h, a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return [(u + x * c - y * s, v + x * s + y * c) for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]


def circ(u, v, r, n=32, a0=0, ry=None): return [(u + r * math.cos(a0 + i * math.tau / n), v + (ry or r) * math.sin(a0 + i * math.tau / n)) for i in range(n)]


def mesh(name, vs, fs, mat, mw=None, sharp=35, smooth=True, solid=None, bev=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in vs], [], fs); me.validate(); o = add(name, me, mat, mw)
    import bmesh
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-7); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free()
    if smooth: me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp))
    if solid: m = o.modifiers.new('t', 'SOLIDIFY'); m.thickness = solid / 1000; m.offset = -1
    if bev: m = o.modifiers.new('b', 'BEVEL'); m.width = bev / 1000; m.segments = 2; m.limit_method = 'ANGLE'; m.angle_limit = math.radians(40)
    return o


def lathe_mesh(prof, n=40, cap=True):
    vs, fs = [], []; m = len(prof)
    for i in range(n): a = math.tau * i / n; vs += [(r * math.cos(a), r * math.sin(a), z) for r, z in prof]
    for i in range(n): j = (i + 1) % n; fs += [(i * m + k, j * m + k, j * m + k + 1, i * m + k + 1) for k in range(m - 1)]
    if cap and prof[-1][0] > 0: fs.append([i * m + m - 1 for i in range(n)])
    return vs, fs


def lathe(pl, u, v, prof, mat, n=40, name='round', z=0, sharp=35):
    """turned part standing on the panel: prof = [(radius in picture points, height mm)...] from the bottom to the top"""
    top = z + max(h for _, h in prof); k = pl.k(u, v, top); c = pl.at(u, v, top); vs, fs = lathe_mesh([(r * k, (z + h) / 1000) for r, h in prof], n); return mesh(name, vs, fs, mat, pl.m @ Matrix.Translation((c.x, c.y, 0)), sharp)


def rod(a, b, prof, mat, n=28, name='rod', sharp=35):
    """turned part from point a to point b (both in the pilot's view space): prof = [(radius mm, 0..1 along)...]"""
    a, b = Vector(a), Vector(b); L = (b - a).length; q = (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4(); vs, fs = lathe_mesh([(r / 1000, t * L) for r, t in prof], n); return mesh(name, vs, fs, mat, Matrix.Translation(a) @ q, sharp)


def tube(pts, r, mat, name='tube', cyc=False, res=6, smooth=True):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r / 1000; cu.bevel_resolution = 4; cu.resolution_u = res; cu.use_fill_caps = True
    if smooth:
        s = cu.splines.new('BEZIER'); s.bezier_points.add(len(pts) - 1)
        for q, p in zip(s.bezier_points, pts): q.co = p; q.handle_left_type = q.handle_right_type = 'AUTO'
    else:
        s = cu.splines.new('POLY'); s.points.add(len(pts) - 1)
        for q, p in zip(s.points, pts): q.co = (*p, 1)
    s.use_cyclic_u = cyc; return add(name, cu, mat)


def strip(pl, pts, w, z, mat, name='line', cyc=False):
    """painted line: pts in picture coordinates, w in picture points"""
    k = pl.k(*pts[0], z); cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; s = cu.splines.new('POLY'); s.points.add(len(pts) - 1); s.use_cyclic_u = cyc
    vs, fs = [], []; q = [pl.at(*p, z) for p in pts]; n = len(q)
    for i, p in enumerate(q):
        a = q[i - 1] if i or cyc else None; b = q[(i + 1) % n] if i < n - 1 or cyc else None; e = (p - a).normalized() if a else None; f = (b - p).normalized() if b else None; t = ((e or f) + (f or e)).normalized(); m = Vector((-t.y, t.x)); c = max(.35, m.dot(Vector((-(e or f).y, (e or f).x)))); m *= w * k / 2 / c; vs += [(p + m).to_3d(), (p - m).to_3d()]
    for i in range(n if cyc else n - 1): j = (i + 1) % n; fs.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j))
    bpy.data.curves.remove(cu); return mesh(name, vs, fs, mat, pl.m @ Matrix.Translation((0, 0, z / 1000)), smooth=False)


_font = {}


def fnt(n):
    if n not in _font:
        f = bpy.data.fonts.load(os.path.abspath(FONT + n + '.ttf')); c = bpy.data.curves.new('m', 'FONT'); c.font = f; c.body = 'H'; o = bpy.data.objects.new('m', c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); h = max(v[1] for v in o.bound_box); bpy.data.objects.remove(o); bpy.data.curves.remove(c); _font[n] = (f, h)
    return _font[n]


def text(pl, u, v, t, h, mat='white', a=0, z=.06, f='LabelBold', al='CENTER', sx=1., gap=1.):
    """painted letters. h: height of a capital in picture points, a: turned clockwise by a degrees"""
    q, c = fnt(f); k = pl.k(u, v, z); cu = bpy.data.curves.new('txt', 'FONT'); cu.font = q; cu.body = t; cu.size = h * k / c; cu.align_x = al; cu.align_y = 'TOP_BASELINE'; cu.fill_mode = 'FRONT'; cu.space_character = gap; cu.resolution_u = 4
    p = pl.at(u, v, z); return add('txt_' + t[:12], cu, mat, pl.m @ Matrix.Translation((p.x, p.y, z / 1000)) @ Matrix.Rotation(math.radians(-a), 4, 'Z') @ Matrix.Scale(sx, 4, (1, 0, 0)) @ Matrix.Translation((0, -h * k / 2, 0)))


_screw = {}


def screw(pl, u, v, r, z=0, mat='screw', a=None, kind='x', h=1.):
    """screw with a real cross cut into it"""
    key = (kind, mat)
    if key not in _screw:
        cu = bpy.data.curves.new('screw_' + kind, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.bevel_depth = .09; cu.offset = -.09; cu.bevel_resolution = 2; cu.extrude = .10
        g = .13; w = .62; hole = dict(x=[(g, g), (w, g * .7), (w, -g * .7), (g, -g), (g * .7, -w), (-g * .7, -w), (-g, -g), (-w, -g * .7), (-w, g * .7), (-g, g), (-g * .7, w), (g * .7, w)], hex=[(.42 * math.cos(i * math.pi / 3), .42 * math.sin(i * math.pi / 3)) for i in range(6)], slot=[(.75, .11), (.75, -.11), (-.75, -.11), (-.75, .11)])[kind]
        for pts, cyc in (([(math.cos(i * math.tau / 28), math.sin(i * math.tau / 28)) for i in range(28)], 1), (hole, 1)):
            s = cu.splines.new('POLY'); s.points.add(len(pts) - 1); s.use_cyclic_u = True
            for q, p in zip(s.points, pts): q.co = (*p, 0, 1)
        cu.materials.append(M[mat]); me = bpy.data.meshes.new('screwpit'); vs = [(math.cos(i * math.tau / 16) * .9, math.sin(i * math.tau / 16) * .9, -.12) for i in range(16)]; me.from_pydata(vs, [], [list(range(16))]); me.materials.append(M['black']); _screw[key] = (cu, me)
    p = pl.at(u, v, z + h); k = pl.k(u, v, z + h) * r; import random; a = random.Random(int(u * 7 + v * 13)).uniform(0, 90) if a is None else a
    m = pl.m @ Matrix.Translation((p.x, p.y, (z + h * .5) / 1000)) @ Matrix.Rotation(math.radians(a), 4, 'Z') @ Matrix.Diagonal((k, k, h / 400., 1)); add('screw', _screw[key][0], None, m); add('screwpit', _screw[key][1], None, m)


def picture(pl, quad, z, mat, name='screen'):
    """flat picture on four corners (picture coordinates: top left, top right, bottom right, bottom left)"""
    me = bpy.data.meshes.new(name); q = [pl.at(*p, z) for p in quad]; n = 8; vs, uv = [], []                   # many small squares keep the picture straight
    for j in range(n + 1):
        for i in range(n + 1): s, t = i / n, j / n; a = q[0].lerp(q[1], s); b = q[3].lerp(q[2], s); vs.append(a.lerp(b, t).to_3d()); uv.append((s, 1 - t))
    fs = [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for j in range(n) for i in range(n)]; me.from_pydata(vs, [], fs); l = me.uv_layers.new()
    for p in me.loops: l.data[p.index].uv = uv[p.vertex_index]
    return add(name, me, mat, pl.m @ Matrix.Translation((0, 0, z / 1000)))


# ---------------------------------------------------------------- materials
def srgb(h): h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]; return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1.,)


def paint(name, col, rough=.55, metal=0., bump=.15, grain=1500., wear=0., wearcol='#8d8f90', var=.12, dust=0., spec=.5, coat=0., scr=.0):
    """painted or bare surface: fine grain, slightly uneven colour, bright worn edges, dust, small scratches"""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links; b = N['Principled BSDF']; co = N.new('ShaderNodeTexCoord'); ge = N.new('ShaderNodeNewGeometry')
    def noise(s, d=6, r=.6): q = N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = s; q.inputs['Detail'].default_value = d; q.inputs['Roughness'].default_value = r; L.new(ge.outputs['Position'], q.inputs['Vector']); return q.outputs[0]
    def ma(op, a, b_=None, c=None):
        q = N.new('ShaderNodeMath'); q.operation = op
        for i, x in enumerate((a, b_, c)):
            if x is None: continue
            if isinstance(x, (int, float)): q.inputs[i].default_value = x
            else: L.new(x, q.inputs[i])
        return q.outputs[0]
    def ramp(x, a, b_): q = N.new('ShaderNodeMapRange'); L.new(x, q.inputs[0]); q.inputs[1].default_value = a; q.inputs[2].default_value = b_; q.clamp = True; return q.outputs[0]
    def mix(f, a, b_):
        q = N.new('ShaderNodeMix'); q.data_type = 'RGBA'; (L.new(f, q.inputs[0]) if not isinstance(f, (int, float)) else setattr(q.inputs[0], 'default_value', f))
        for i, x in ((6, a), (7, b_)): (setattr(q.inputs[i], 'default_value', x) if isinstance(x, tuple) else L.new(x, q.inputs[i]))
        return q.outputs[2]
    c = srgb(col) if isinstance(col, str) else col; big = noise(38, 5); f = ma('MULTIPLY_ADD', big, 2 * var, 1 - var); hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Color'].default_value = c; L.new(f, hs.inputs['Value']); C = hs.outputs[0]; R = ma('MULTIPLY_ADD', noise(90, 4), .22, rough - .11); Mt = metal
    if dust: fa = N.new('ShaderNodeSeparateXYZ'); L.new(ge.outputs['Normal'], fa.inputs[0]); d = ma('MULTIPLY', ma('MULTIPLY', ramp(fa.outputs[2], -.1, 1), ramp(noise(55, 8, .75), .35, .75)), dust); C = mix(d, C, srgb('#8f8a80')); R = ma('MULTIPLY_ADD', d, .3, R)
    if scr:
        q = N.new('ShaderNodeTexNoise'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (900, 26, 26); mp.inputs['Rotation'].default_value = (.3, .5, .9); L.new(ge.outputs['Position'], mp.inputs[0]); L.new(mp.outputs[0], q.inputs['Vector']); q.inputs['Detail'].default_value = 3; s = ma('MULTIPLY', ma('MULTIPLY', ramp(q.outputs[0], .70, .73), ramp(noise(30, 3), .5, .6)), scr); C = mix(s, C, srgb(wearcol)); R = ma('MULTIPLY_ADD', s, -.15, R)
    if wear:
        be = N.new('ShaderNodeBevel'); be.samples = 3; be.inputs[0].default_value = .0007; dot = N.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'; L.new(be.outputs[0], dot.inputs[0]); L.new(ge.outputs['Normal'], dot.inputs[1]); e = ma('MULTIPLY', ma('MULTIPLY', ramp(dot.outputs['Value'], .985, .86), ramp(noise(210, 6, .7), .42, .62)), wear); C = mix(e, C, srgb(wearcol)); Mt = ma('MAXIMUM', e, metal) if metal < 1 else 1.; R = ma('MULTIPLY_ADD', e, -.15, R)
    L.new(C, b.inputs['Base Color']); L.new(R, b.inputs['Roughness']); (L.new(Mt, b.inputs['Metallic']) if not isinstance(Mt, float) else setattr(b.inputs['Metallic'], 'default_value', Mt)); b.inputs['Specular IOR Level'].default_value = spec; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .12
    if bump: bu = N.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = bump; bu.inputs['Distance'].default_value = .0004; L.new(noise(grain, 4, .6), bu.inputs['Height']); L.new(bu.outputs[0], b.inputs['Normal'])
    M[name] = m; return m


def glow(name, img, e=1., gloss=.35, alpha=False, col=None, bg=.003):
    """a lit screen behind glass"""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links; b = N['Principled BSDF']; b.inputs['Base Color'].default_value = (bg, bg, bg, 1); b.inputs['Roughness'].default_value = gloss; b.inputs['Emission Strength'].default_value = e; b.inputs['Specular IOR Level'].default_value = .06
    if img: i = N.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.abspath(TEX + img + '.png'), check_existing=True); i.interpolation = 'Cubic'; i.extension = 'EXTEND'; L.new(i.outputs[0], b.inputs['Emission Color'])
    else: b.inputs['Emission Color'].default_value = col
    if alpha: b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Specular IOR Level'].default_value = 0; L.new(i.outputs[1], b.inputs['Alpha'])
    M[name] = m; return m


def glass(name, tint=(.93, .97, .96, 1), rough=0., a=.12):
    """thin clear glass: lets light straight through and mirrors a little"""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links; N.remove(N['Principled BSDF']); tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = tint; g = N.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = rough; fr = N.new('ShaderNodeFresnel'); fr.inputs[0].default_value = 1.45; mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = a / .034; mu.use_clamp = True; L.new(fr.outputs[0], mu.inputs[0]); mx = N.new('ShaderNodeMixShader'); ge = N.new('ShaderNodeNewGeometry'); fb = N.new('ShaderNodeMath'); fb.operation = 'MULTIPLY_ADD'; fb.inputs[1].default_value = -1.; fb.inputs[2].default_value = 1.; L.new(ge.outputs['Backfacing'], fb.inputs[0]); m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; L.new(mu.outputs[0], m2.inputs[0]); L.new(fb.outputs[0], m2.inputs[1]); L.new(m2.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(g.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], N['Material Output'].inputs[0]); M[name] = m; return m
