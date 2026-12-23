"""python gear.py in.blend out.blend      puts the F-16 on its wheels: cuts the three wheel wells into the belly, turns the cut-out skin into open doors, and builds
the nose gear, both main gears and the wheels. Metres, x = right, y = forward, z = up. The ground is at GROUND."""
import sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, bmesh
from kit import *
kit.ROOT = Matrix(); GROUND = -2.14; MAIN = (1.12, -1.02, -1.80); NOSE = (0., 2.90, -1.921); R = .350; SMALL = .229 / R          # middle of the wheels; the nose wheel is the same wheel, smaller
NOSEWELL = (-.170, .170, 1.36, 2.74, -.95); MAINWELL = (.115, -.80, .72, -.62, -.645)                                      # x, x, y, y, ceiling | inner x, y, y, upper edge on the side, ceiling


def paints():
    paint('gearwhite', '#cfd1ce', .38, 0., bump=.06, wear=.35, wearcol='#7d7f80', dust=.22, var=.10); paint('wellwhite', '#b4b8b2', .55, 0., bump=.1, dust=.3, var=.2); paint('gearsteel', '#7b7e80', .34, .85, bump=.05, wear=.4); paint('chrome', '#c4c7ca', .10, 1., bump=0., var=.03); paint('tyre', '#161718', .82, 0., bump=.35, grain=900, dust=.25, var=.25)
    paint('hose', '#121314', .5, 0., bump=.1); paint('pipe', '#9a9c98', .3, .8, bump=.02); paint('brake', '#4a4541', .5, .7, bump=.2, var=.3); paint('wellbox', '#2a2c2e', .5, .1, wear=.3); paint('brass', '#a88a4a', .35, .8); paint('geardark', '#0b0b0c', .8, 0.)
    m = bpy.data.materials.new('lamp'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (.80, .82, .80, 1); b.inputs['Roughness'].default_value = .06; b.inputs['Metallic'].default_value = .5; kit.M['lamp'] = m


def cyl(a, b, prof, mat, n=28, name='leg'): return rod(a, b, [(0, prof[0][1])] + prof + [(0, prof[-1][1])], mat, n, name)
def pin(a, b, r, mat='gearsteel', n=20): return cyl(a, b, [(r * .8, 0), (r, .04), (r, .96), (r * .8, 1)], mat, n, 'pin')
def bar(a, b, w, t, mat, side=(1, 0, 0), w1=None, name='bar', bev=4):
    """a flat arm from a to b: w wide, t thick along `side`"""
    a, b, s = Vector(a), Vector(b), Vector(side).normalized(); d = (b - a).normalized(); s = (s - d * s.dot(d)).normalized(); u = d.cross(s); v = []
    for p, k in ((a, w), (b, w1 or w)): v += [p + s * t / 2 * x + u * k / 2 * y for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return kit.mesh(name, v, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)], mat, bev=bev)
def box(c, s, mat, bev=4, name='box'): x, y, z = c; return bar((x, y - s[1] / 2, z), (x, y + s[1] / 2, z), s[2], s[0], mat, name=name, bev=bev)
def mix(a, b, t): return tuple(p * (1 - t) + q * t for p, q in zip(a, b))
def bolts(c, axis, r, n, size, mat='gearsteel', h=.008):
    a = Vector(axis).normalized(); u = a.orthogonal().normalized(); v = a.cross(u)
    for i in range(n): t = math.tau * i / n; p = Vector(c) + (u * math.cos(t) + v * math.sin(t)) * r; cyl(p, p + a * h, [(size, 0), (size, 1)], mat, 6, 'nut')


# ---- holes, wells, doors -------------------------------------------------------------------------------------
def carve(o, planes, near, inside):
    """cuts along the planes and takes the faces out that are `inside`; returns them, and the edge of the hole"""
    b = bmesh.new(); b.from_mesh(o.data)
    for co, no in planes:
        f = [q for q in b.faces if near(q.calc_center_median())]; e = {x for q in f for x in q.edges}; v = {x for q in f for x in q.verts}; bmesh.ops.bisect_plane(b, geom=[*v, *e, *f], dist=1e-5, plane_co=co, plane_no=no)
    b.faces.ensure_lookup_table(); cut = {f.index for f in b.faces if inside(f.calc_center_median())}; assert cut; d = b.copy(); d.faces.ensure_lookup_table(); bmesh.ops.delete(d, geom=[f for f in d.faces if f.index not in cut], context='FACES')
    rim = [(e.verts[0].co.copy(), e.verts[1].co.copy()) for e in d.edges if len(e.link_faces) == 1]; bmesh.ops.delete(b, geom=[f for f in b.faces if f.index in cut], context='FACES'); b.to_mesh(o.data); b.free(); o.data.update(); return d, rim


def well(rim, top, name):
    """walls from the edge of the hole up to the ceiling"""
    v, f = [], []
    for a, c in rim: k = len(v); v += [a, c, Vector((c.x, c.y, top)), Vector((a.x, a.y, top))]; f.append((k, k + 1, k + 2, k + 3))
    kit.mesh(name, v, f, 'wellwhite', smooth=False, solid=None); x = [q.x for q in v]; y = [q.y for q in v]; x0, x1, y0, y1 = min(x), max(x), min(y), max(y); kit.mesh(name + '_top', [(x0, y0, top), (x1, y0, top), (x1, y1, top), (x0, y1, top)], [(0, 1, 2, 3)], 'wellwhite', smooth=False); return x0, x1, y0, y1


def piece(b, name, planes=(), keep=None):
    """a copy of the cut-out skin, or of a band of it"""
    c = b.copy(); [bmesh.ops.bisect_plane(c, geom=c.verts[:] + c.edges[:] + c.faces[:], dist=1e-5, plane_co=p, plane_no=n) for p, n in planes]
    if keep: bmesh.ops.delete(c, geom=[f for f in c.faces if not keep(f.calc_center_median())], context='FACES')
    me = bpy.data.meshes.new(name); c.to_mesh(me); c.free(); return me


def door(b, name, line, angle, ribs, long=(), thick=.022):
    """the skin piece b as an open door: turned by angle around the hinge line, white inside, with stiffeners"""
    a, c = Vector(line[0]), Vector(line[1]); T = Matrix.Translation(a) @ Matrix.Rotation(math.radians(angle), 4, (c - a).normalized()) @ Matrix.Translation(-a); out = []
    def put(me, first, second, depth, start=0.):
        if start:
            for v, n in [(v, v.normal.copy()) for v in me.vertices]: v.co -= n * start
        o = kit.add(name, me, first, T)
        if len(me.materials) < 2: me.materials.append(kit.M[second])
        me.polygons.foreach_set('material_index', [0] * len(me.polygons)); m = o.modifiers.new('t', 'SOLIDIFY'); m.thickness = depth; m.offset = -1; m.use_even_offset = False; m.material_offset = m.material_offset_rim = 1; out.append(o)
    put(piece(b, name), 's_duct', 'gearwhite', thick)
    q = [v.co for v in b.verts]; y0, y1 = min(v.y for v in q), max(v.y for v in q); w = .016
    for t in ribs: y = y0 + (y1 - y0) * t; put(piece(b, name + '_rib', [((0, y - w, 0), (0, 1, 0)), ((0, y + w, 0), (0, 1, 0))], lambda p: abs(p.y - y) < w), 'gearwhite', 'gearwhite', .020, thick - .001)
    for ax, at in long: co = [0, 0, 0]; co[ax] = at; no = [0, 0, 0]; no[ax] = 1; lo, hi = list(co), list(co); lo[ax] -= w; hi[ax] += w; put(piece(b, name + '_rib', [(lo, no), (hi, no)], lambda p: abs(p[ax] - at) < w), 'gearwhite', 'gearwhite', .016, thick - .001)
    for t in (.12, .5, .88): p = a.lerp(c, t); d = (c - a).normalized() * .035; pin(p - d, p + d, 11)
    return T


# ---- wheel: the axle is x, the outer side is +x --------------------------------------------------------------
def wheel():
    kit.CUR[0] = 'GearWheel'; ax = Matrix.Rotation(math.pi / 2, 4, 'Y')                                                        # lathe axis z -> x
    turn = lambda name, prof, mat, n=64, sharp=30: kit.mesh(name, *lathe_mesh(prof, n, False), mat, ax, sharp)
    half = [(.200, .082), (.208, .098), (.222, .104), (.240, .1085), (.262, .1110), (.285, .1105), (.305, .1060), (.322, .0970), (.335, .0840), (.343, .0700)]; tread = [(.3468, .062)]
    for g in (.050, .018): tread += [(.3490 if g < .03 else .3480, g + .0055), (.3400, g + .0040), (.3400, g - .0040), (.3495, g - .0055)]
    p = half + tread; prof = [(r, -x) for r, x in p] + [(r, x) for r, x in p[::-1]]; turn('tyre', prof, 'tyre', 96, 24)
    for r, x in ((.262, .1114), (.300, .1078)): [turn('ring', [(r - .002, s * (x - .0015)), (r, s * (x + .0012)), (r + .002, s * (x - .0015))], 'tyre', 96) for s in (-1, 1)]
    turn('rim', [(.196, .030), (.196, .070), (.200, .084), (.212, .088), (.214, .094), (.206, .099), (.192, .092), (.186, .078), (.178, .050), (.170, .044)], 'gearwhite'); turn('rim', [(.196, .030), (.196, -.070), (.200, -.084), (.212, -.088), (.214, -.094), (.206, -.099), (.190, -.092), (.186, -.02), (.180, .02)], 'gearwhite')
    rr, xx = [.050, .078, .088, .118, .148, .158, .172], [.062, .056, .052, .044, .041, .043, .047]; v, f = [], []; X = lambda r: float(np.interp(r, rr, xx)); n = 9; m = 40          # the outer face with nine oval windows
    P = lambda r, t: v.append((X(r), r * math.cos(t), r * math.sin(t))) or len(v) - 1
    for i in range(n):
        c = math.tau * (i + .5) / n; h = math.pi / n; ring = [[], [], []]
        for k in range(m):
            q = math.tau * k / m; a, b = math.cos(q), math.sin(q); e = max(abs(a), abs(b)); ro, to = .118 + .040 * a / e, h * b / e; ri, ti = .121 + .0235 * a, .235 * b * (1 + .10 * a)
            for g, w in zip(ring, (0., .55, 1.)): g.append(P(ro * (1 - w) + ri * w, c + to * (1 - w) + ti * w))
        for g, g2 in zip(ring, ring[1:]): f += [(g[k], g[(k + 1) % m], g2[(k + 1) % m], g2[k]) for k in range(m)]
        T = [c + h * math.tan(math.radians(9 * k)) for k in range(-5, 6)]                                              # the same steps as the edge of the window field: no gaps
        for r0, r1 in ((.050, .078), (.158, .172)):
            for t0, t1 in zip(T, T[1:]): f.append((P(r0, t0), P(r1, t0), P(r1, t1), P(r0, t1)))
    o = kit.mesh('hub', v, f, 'gearwhite', solid=12)
    if sum(p.normal.x for p in o.data.polygons) < 0: o.data.flip_normals()
    turn('hubback', [(.050, .010), (.176, .006)], 'geardark', 48)
    turn('cap', [(.060, .050), (.060, .078), (.055, .086), (.036, .090), (.034, .098), (.018, .100), (.0001, .100)], 'gearsteel', 40); bolts((.058, 0, 0), (1, 0, 0), .067, 9, 5.5, h=.010); bolts((.046, 0, 0), (1, 0, 0), .164, 18, 5., h=.010); cyl((.090, 0, .150), (.100, 0, .176), [(4, 0), (4, .6), (3, 1)], 'brass', 12, 'valve')
    for k in range(5): x = -.022 - .017 * k; turn('disc', [(.060, x), (.168 if k % 2 else .176, x), (.168 if k % 2 else .176, x - .010), (.060, x - .010)], 'brake', 64)
    turn('piston_ring', [(.045, -.104), (.150, -.104), (.158, -.110), (.158, -.122), (.150, -.128), (.048, -.128)], 'gearsteel', 64)
    for k in range(8): t = math.tau * k / 8; c = (0, .118 * math.cos(t), .118 * math.sin(t)); cyl((-.126, c[1], c[2]), (-.150, c[1], c[2]), [(19, 0), (19, .8), (15, 1)], 'gearsteel', 20, 'brakepiston')
    L = list(kit.coll('GearWheel').objects); base = bpy.data.objects.new('wheel_right', None); kit.coll('GearWheel').objects.link(base)
    for o in L: o.parent = base
    base.location = MAIN; spots = [('wheel_left', (-MAIN[0], *MAIN[1:]), math.pi, 1.), ('wheel_nose', NOSE, 0., SMALL)]; kit.CUR[0] = 'GearWheels2'
    for n, p, a, k in spots:
        e = bpy.data.objects.new(n, None); kit.coll('GearWheels2').objects.link(e); e.location = p; e.rotation_euler = (0, 0, a); e.scale = (k,) * 3
        for o in L: c = o.copy(); [q.objects.unlink(c) for q in list(c.users_collection)]; kit.coll('GearWheels2').objects.link(c); c.parent = e


# ---- nose gear -----------------------------------------------------------------------------------------------
def nose(duct):
    x0, x1, y0, y1, top = NOSEWELL; low = lambda p: p.z < -1.0; b, rim = carve(duct, [((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0))], lambda p: low(p) and y0 - .3 < p.y < y1 + .3, lambda p: low(p) and x0 < p.x < x1 and y0 < p.y < y1)
    kit.CUR[0] = 'GearWells'; well(rim, top, 'nosewell')
    for y in np.linspace(y0 + .12, y1 - .10, 7): box((0, y, top - .012), (.33, .018, .024), 'wellwhite', 2); [box((s * .158, y, -1.08), (.022, .018, .22), 'wellwhite', 2) for s in (-1, 1)]
    for x, r, m in ((-.12, 6, 'pipe'), (-.10, 4, 'pipe'), (.115, 8, 'hose'), (.09, 4, 'pipe')): tube([(x, y0 + .02, top - .035), (x, 1.9, top - .035), (x * .9, 2.2, top - .045), (x, y1 - .02, top - .035)], r, m)
    box((.09, 1.62, top - .06), (.10, .20, .07), 'wellbox', 4); box((-.06, 1.52, top - .05), (.09, .12, .06), 'wellbox', 4)
    kit.CUR[0] = 'GearNose'; z = lambda y: min(v.co.z for v in b.verts if abs(v.co.y - y) < .08 and v.co.x < x0 + .02); T = door(b, 'nose_door', ((x0, y0, z(y0)), (x0, y1, z(y1))), 96, (.05, .23, .41, .59, .77, .95), ((0, x1 - .04), (0, 0.)))
    for t in (.62, .80):                                                                                              # two landing lights on the front of the door
        p = Vector((-.170 - .075, 2.56, -1.22 - .34 * (t - .42))); cyl(p + Vector((0, -.055, 0)), p + Vector((0, .03, 0)), [(22, 0), (40, .35), (52, .7), (55, .9), (55, 1)], 'gearsteel', 36, 'lampbody'); cyl(p + Vector((0, .024, 0)), p + Vector((0, .040, 0)), [(50, 0), (47, .6), (30, .9), (12, 1)], 'lamp', 36, 'lampglass'); box((p.x + .045, p.y - .03, p.z), (.05, .04, .05), 'gearwhite')
    bar((-.02, 1.95, -1.0), (-.172, 1.98, -1.36), .022, .022, 'gearwhite', bev=3); pin((-.20, 1.98, -1.36), (-.15, 1.98, -1.36), 14)
    a, c, k = (0, 2.60, -1.00), (0, 2.728, -1.56), (0, 2.755, -1.678); pin((-.166, 2.60, -1.02), (.166, 2.60, -1.02), 30); [box((s * .135, 2.60, -1.0), (.05, .12, .11), 'gearwhite', 6) for s in (-1, 1)]
    cyl(a, c, [(54, 0), (54, .07), (45, .10), (45, .40), (53, .42), (53, .50), (45, .52), (45, .80), (56, .82), (56, .97), (50, 1)], 'gearwhite', 40); cyl(mix(a, c, .985), k, [(41, 0), (41, .12), (33, .14), (33, 1)], 'chrome', 36)
    pin((-.122, *k[1:]), (.122, *k[1:]), 38, 'gearwhite', 28)
    for s in (-1, 1):
        q = (s * .106, 2.900, -1.921); bar((s * .106, 2.752, -1.672), q, .076, .030, 'gearwhite', w1=.062, bev=6); cyl((s * .088, *q[1:]), (s * .126, *q[1:]), [(40, 0), (40, .8), (34, 1)], 'gearwhite', 32); cyl((s * .126, *q[1:]), (s * .146, *q[1:]), [(23, 0), (23, .5), (13, .55), (13, 1)], 'gearsteel', 6, 'axlenut')
        n = [(s * .036, 2.672, -1.520), (s * .014, 2.545, -1.610), (s * .036, 2.722, -1.672)]; bar(n[0], n[1], .034, .014, 'gearwhite', w1=.022, bev=3); bar(n[1], n[2], .022, .014, 'gearwhite', w1=.034, bev=3)
        g = (s * .040, 2.655, -1.262), (s * .125, 1.96, -1.005); cyl(*g, [(16, 0), (19, .04), (19, .46), (25, .47), (25, .53), (19, .54), (19, .96), (16, 1)], 'gearwhite', 24, 'brace'); box((s * .125, 1.95, -.99), (.05, .08, .07), 'gearwhite', 5); cyl((s * .080, 2.752, -1.45), (s * .035, 2.752, -1.45), [(27, 0), (27, 1)], 'gearsteel', 24, 'steer')
    pin((-.030, 2.545, -1.610), (.030, 2.545, -1.610), 11); pin((-.05, 2.672, -1.520), (.05, 2.672, -1.520), 12); pin((-.060, 2.655, -1.262), (.060, 2.655, -1.262), 17); pin((-.10, 2.307, -1.133), (.10, 2.307, -1.133), 13, 'gearwhite')
    cyl((0, 2.752, -1.45), (0, 2.700, -1.45), [(40, 0), (40, 1)], 'gearwhite', 28, 'steer'); cyl((-.10, 2.752, -1.45), (.10, 2.752, -1.45), [(12, 0), (12, 1)], 'chrome', 16, 'steer'); box((0, 2.785, -1.36), (.075, .05, .085), 'wellbox', 5); cyl((0, 2.60, -1.10), (0, 2.05, -.985), [(20, 0), (20, .62), (11, .63), (11, 1)], 'gearsteel', 24, 'jack')
    for x, r, m, p in ((.056, 5, 'hose', [(.09, 2.45, -.99), (.075, 2.58, -1.10), (.058, 2.66, -1.30), (.060, 2.70, -1.42), (.045, 2.752, -1.43)]), (-.056, 5, 'hose', [(-.09, 2.42, -.99), (-.078, 2.57, -1.12), (-.056, 2.67, -1.34), (-.064, 2.745, -1.52), (-.082, 2.770, -1.64), (-.121, 2.82, -1.75), (-.124, 2.88, -1.86)]), (.02, 4, 'pipe', [(.02, 2.66, -1.06), (.022, 2.698, -1.22), (.022, 2.725, -1.33), (.02, 2.752, -1.34)])): tube(p, r, m)
    for t in (.24, .62, .74): p = mix(a, c, t); d = Vector((0, .128, -.56)).normalized() * .008; cyl(Vector(p) - d, Vector(p) + d, [(50, 0), (50, 1)], 'gearsteel', 40, 'clamp')
    [cyl((s * .055, 2.775, -1.640), (s * .055, 2.805, -1.640), [(13, 0), (13, 1)], 'gearsteel', 16, 'tow') for s in (-1, 1)]


# ---- main gear -----------------------------------------------------------------------------------------------
def main_gear(duct, s):
    x0, y0, y1, zs, top = MAINWELL; side = lambda p: p.x * s; ins = lambda p: side(p) > x0 and p.z < zs and y0 < p.y < y1; XS = .600
    b, rim = carve(duct, [((s * x0, 0, 0), (1, 0, 0)), ((s * XS, 0, 0), (1, 0, 0)), ((0, 0, zs), (0, 0, 1)), ((0, y0, 0), (0, 1, 0)), ((0, y1, 0), (0, 1, 0))], lambda p: side(p) > 0 and p.z < zs + .2 and y0 - .3 < p.y < y1 + .3, ins); X = lambda x, y, z: (s * x, y, z)
    kit.CUR[0] = 'GearWells'; well(rim, top, 'mainwell')
    for y in np.linspace(y0 + .10, y1 - .10, 8): box(X(.41, y, top - .014), (.56, .020, .028), 'wellwhite', 2); box(X(.128, y, -.86), (.026, .020, .40), 'wellwhite', 2)
    for z in (-.78, -.94): box(X(.126, -.04, z), (.022, 1.48, .016), 'wellwhite', 2)
    for x, z, r, m in ((.17, -.70, 9, 'pipe'), (.195, -.70, 6, 'pipe'), (.60, -.675, 8, 'hose'), (.30, -.69, 5, 'pipe'), (.50, -.685, 6, 'pipe')): tube([X(x, y0 + .02, z), X(x, -.3, z), X(x + .02, 0, z - .015), X(x, .3, z), X(x, y1 - .02, z)], r, m)
    box(X(.34, .56, -.74), (.24, .16, .15), 'wellbox', 5); box(X(.24, .12, -.72), (.12, .22, .09), 'wellbox', 5); cyl(X(.52, .60, -.74), X(.52, .28, -.74), [(40, 0), (52, .08), (52, .92), (40, 1)], 'gearsteel', 28, 'bottle')
    kit.CUR[0] = 'GearRight' if s > 0 else 'GearLeft'; name = 'main'; lo = b.copy(); hi = b.copy(); bmesh.ops.delete(lo, geom=[f for f in lo.faces if side(f.calc_center_median()) > XS], context='FACES'); bmesh.ops.delete(hi, geom=[f for f in hi.faces if side(f.calc_center_median()) < XS], context='FACES')
    e = sorted([v.co.copy() for v in lo.verts if abs(side(v.co) - x0) < 1e-3], key=lambda v: v.y); door(lo, 'main_door_low', (e[0], e[-1]), 91 * s, (.03, .22, .41, .60, .79, .97), ((0, s * .565), (0, s * .34)))
    e = sorted([v.co.copy() for v in hi.verts if abs(v.co.z - zs) < 1e-3], key=lambda v: v.y); door(hi, 'main_door_side', (e[0], e[-1]), -74 * s, (.03, .26, .50, .74, .97), ((2, -.80),))
    cyl(X(.60, .40, -.70), X(1.00, .40, -.66), [(12, 0), (12, .5), (8, .52), (8, 1)], 'gearsteel', 16, 'doorjack'); cyl(X(.22, .40, -.84), X(.128, .40, -1.36), [(12, 0), (12, .5), (8, .52), (8, 1)], 'gearsteel', 16, 'doorjack')
    W = MAIN; U, K = X(.31, -.655, -.775), X(.905, -1.000, -1.700)                                                     # the shock strut
    cyl(U, K, [(50, 0), (62, .02), (62, .10), (55, .12), (55, .50), (66, .52), (66, .60), (60, .62)], 'gearwhite', 44); cyl(mix(U, K, .61), K, [(41, 0), (41, .94), (50, .95), (50, 1)], 'chrome', 40); d = (Vector(K) - Vector(U)).normalized(); side_ = d.cross(Vector((0, 0, 1))).normalized()
    pin(Vector(U) - side_ * .10, Vector(U) + side_ * .10, 34); box(X(.31, -.70, -.72), (.16, .16, .12), 'gearwhite', 8)
    cyl(X(.925, -1.02, -1.655), X(.925, -1.02, -1.900), [(46, 0), (58, .08), (62, .30), (62, .75), (54, .92), (40, 1)], 'gearwhite', 36, 'knuckle'); cyl(X(.86, *W[1:]), X(1.235, *W[1:]), [(48, 0), (58, .05), (58, .16), (44, .2), (44, 1)], 'gearsteel', 36, 'axle'); bolts(X(.93, *W[1:]), (s, 0, 0), .078, 8, 6., h=.03)
    pin(X(.905, -1.09, -1.70), X(.905, -.93, -1.70), 24)
    L0, L1 = X(.205, -.700, -1.000), X(.885, -1.030, -1.870); cyl(L0, L1, [(24, 0), (34, .03), (34, .10), (29, .13), (29, .86), (35, .89), (35, .97), (26, 1)], 'gearwhite', 32, 'brace'); pin(X(.205, -.79, -1.0), X(.205, -.61, -1.0), 25); box(X(.18, -.70, -.96), (.09, .16, .10), 'gearwhite', 6); pin(X(.885, -1.10, -1.87), X(.885, -.95, -1.87), 22)
    D0, D1 = X(.44, .36, -.80), X(.900, -.945, -1.745); m = mix(D0, D1, .46); cyl(D0, m, [(24, 0), (32, .05), (26, .12), (26, .9), (34, .96), (34, 1)], 'gearwhite', 28, 'brace'); cyl(m, D1, [(34, 0), (34, .05), (26, .11), (26, .88), (33, .94), (24, 1)], 'gearwhite', 28, 'brace'); v = Vector((0, 0, 1)).cross(Vector(D1) - Vector(D0)).normalized() * .05; pin(Vector(m) - v, Vector(m) + v, 22); pin(Vector(D0) - v * 1.7, Vector(D0) + v * 1.7, 24); box(X(.44, .39, -.745), (.14, .12, .12), 'gearwhite', 6)
    cyl(X(.36, .02, -.70), m, [(26, 0), (26, .58), (14, .60), (14, 1)], 'gearsteel', 26, 'jack')
    n = -side_ if side_.y < 0 else side_; g0, g2 = Vector(mix(U, K, .57)) + n * .060, Vector(mix(U, K, .97)) + n * .050; g1 = (g0 + g2) / 2 + n * .115          # torque links in front of the strut
    for t in (-1, 1): w = d.cross(n).normalized() * t; bar(g0 + w * .038, g1 + w * .013, .036, .014, 'gearwhite', side=w, w1=.022, bev=3); bar(g1 + w * .013, g2 + w * .038, .022, .014, 'gearwhite', side=w, w1=.036, bev=3)
    w = d.cross(n).normalized(); [pin(p - w * .05, p + w * .05, 12) for p in (g0, g2)]; pin(g1 - w * .03, g1 + w * .03, 11)
    u = Vector((0, 0, 1)); off = lambda t, a, b_: tuple(Vector(mix(U, K, t)) - n * a + w * b_)
    for q, r in ((.030, 6), (-.016, 5)): tube([off(.02, .055, q), off(.20, .062, q), off(.45, .066, q), off(.60, .078, q), off(.80, .085, q * 1.6), off(1.0, .080, q), X(.955, -1.10 + q, -1.76), X(.985, -1.09, -1.80 + q)], r, 'hose')
    for t in (.17, .33, .47): p = Vector(mix(U, K, t)); cyl(p - d * .009, p + d * .009, [(61, 0), (61, 1)], 'gearsteel', 40, 'clamp')
    box(tuple(Vector(mix(U, K, .28)) - n * .066), (.07, .016, .05), 'brass', 2); cyl(X(.925, -1.02, -1.900), X(.925, -1.02, -1.925), [(24, 0), (24, 1)], 'gearsteel', 20, 'jackpoint')


def main():
    src, dst = [os.path.abspath(p) for p in sys.argv[1:3]]; bpy.ops.wm.open_mainfile(filepath=src); D = bpy.data; kit.M['s_duct'] = next(m for m in D.objects['duct'].data.materials); paints(); old = set(D.objects); duct = D.objects['duct']; assert duct.matrix_world == Matrix()
    for o in D.objects:                                                                                                  # the antenna under the belly moves out of the way of the nose gear
        if o.name.startswith('antenna') and abs((o.matrix_world @ o.data.vertices[0].co).y - 2.77) < .1: o.location.y -= 1.80; o.location.z += .035
    for n in ('duct_in', 'fan_back'):                                                                                     # the air duct rises above the nose wheel well, like in the real one
        m = D.objects[n].data
        for v in m.vertices: f = np.interp(v.co.y, [.95, 1.30, 2.80, 3.30], [-1.17, -.925, -.925, -1.17]); v.co.z = max(v.co.z, f) if n == 'duct_in' else v.co.z
        m.update()
    nose(duct); main_gear(duct, 1); main_gear(duct, -1); wheel(); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); done = {}
    for o in [o for o in D.objects if o not in old and o.type in ('MESH', 'CURVE') and (o.modifiers or o.type == 'CURVE')]:                 # everything becomes a plain mesh, the way it looks
        if o.data in done and o.type == 'MESH': o.modifiers.clear(); o.data = done[o.data]; continue
        me = D.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        if o.type == 'CURVE': q = D.objects.new(o.name, me); o.users_collection[0].objects.link(q); q.matrix_world = o.matrix_world; D.objects.remove(o)
        else: old_ = o.data; o.modifiers.clear(); o.data = me; done[old_] = me
    bpy.ops.wm.save_as_mainfile(filepath=dst); n = [o for o in D.objects if o not in old and o.type == 'MESH']; print('landing gear:', len(n), 'pieces,', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in n), 'triangles; ground at', GROUND)


if __name__ == '__main__': main()
