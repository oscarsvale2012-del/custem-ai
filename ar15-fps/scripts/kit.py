"""Solid-modelling helpers. Everything is in millimetres, in gun space:
x = right, y = forward (muzzle), z = up; origin = bore line at the front face of the receiver."""
import math, numpy as np, manifold3d as m3
from manifold3d import Manifold as M, CrossSection as C, JoinType as J

PARTS = []          # (name, manifold, material, bone, texture set, smooth angle)


def add(name, m, mat, bone='Gun', tex='Receiver', ang=32):
    if isinstance(m, (list, tuple)):
        m = union(m)
    assert not m.is_empty(), name
    PARTS.append((name, m, mat, bone, tex, ang))
    return m


def union(ms):
    return M.batch_boolean(list(ms), m3.OpType.Add)


def cs(p):
    p = np.asarray(p, float)
    a = np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return C([p if a > 0 else p[::-1]])


def rnd(c, r=0, ri=0, seg=32):
    """round convex corners by r and concave ones by ri"""
    if not isinstance(c, C):
        c = cs(c)
    if r:
        c = c.offset(-r, J.Round, 2, seg).offset(r, J.Round, 2, seg)
    if ri:
        c = c.offset(ri, J.Round, 2, seg).offset(-ri, J.Round, 2, seg)
    return c.simplify(.01)


def rrect(x0, x1, y0, y1, r=0, seg=32):
    return rnd(cs([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), r, seg=seg)


def smooth(pts, n=6, closed=True):
    """Catmull-Rom through pts"""
    P = np.asarray(pts, float)
    N = len(P)
    out = []
    for i in range(N if closed else N - 1):
        g = (lambda k: P[k % N]) if closed else (lambda k: P[min(max(k, 0), N - 1)])
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for t in np.arange(n) / n:
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(P[-1])
    return np.array(out)


def T(m, R):
    return m.transform(np.asarray(R, float)[:3, :4])


def side(c, x0, x1):
    """(y, z) outline extruded from x0 to x1"""
    c = c if isinstance(c, C) else cs(c)
    return T(M.extrude(c, x1 - x0), [[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]])


def front(c, y0, y1):
    """(x, z) outline extruded from y0 to y1"""
    c = c if isinstance(c, C) else cs(c)
    return T(M.extrude(c, y1 - y0), [[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]])


def top(c, z0, z1):
    c = c if isinstance(c, C) else cs(c)
    return M.extrude(c, z1 - z0).translate((0, 0, z0))


def box(x0, x1, y0, y1, z0, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def rbox(x0, x1, y0, y1, z0, z1, r=1.0, seg=12):
    """box with rounded edges"""
    s = M.sphere(r, seg)
    return M.batch_hull([s.translate((x, y, z)) for x in (x0 + r, x1 - r) for y in (y0 + r, y1 - r) for z in (z0 + r, z1 - r)])


def cy(r, y0, y1, x=0, z=0, r2=None, seg=64):
    m = M.cylinder(y1 - y0, r, r if r2 is None else r2, seg)
    return T(m, [[1, 0, 0, x], [0, 0, 1, y0], [0, -1, 0, z]])


def cx(r, x0, x1, y=0, z=0, r2=None, seg=48):
    m = M.cylinder(x1 - x0, r, r if r2 is None else r2, seg)
    return T(m, [[0, 0, 1, x0], [1, 0, 0, y], [0, 1, 0, z]])


def cz(r, z0, z1, x=0, y=0, r2=None, seg=48):
    return M.cylinder(z1 - z0, r, r if r2 is None else r2, seg).translate((x, y, z0))


def rev(prof, axis='y', at=(0, 0, 0), seg=72):
    """revolve [(radius, along)]"""
    m = M.revolve(cs(prof), seg)
    m = {'y': T(m, [[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]]), 'x': T(m, [[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]]), 'z': m}[axis]
    return m.translate(at)


def rod(a, b, r, r2=None, seg=20):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.linalg.norm(d)
    w = d / L
    u = np.cross(w, [0, 0, 1.0] if abs(w[2]) < .9 else [1.0, 0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(w, u)
    return T(M.cylinder(L, r, r if r2 is None else r2, seg), np.c_[u, v, w, a])


def chain(pts, r, seg=12):
    """round-ended tube through pts"""
    s = [M.sphere(ri, seg).translate(tuple(p)) for p, ri in zip(np.asarray(pts, float), np.broadcast_to(r, len(pts)))]
    return union([M.batch_hull(s[i:i + 2]) for i in range(len(s) - 1)])


def loft(rings):
    """closed solid through convex-ish rings with the same point count"""
    R = np.asarray(rings, float)
    k, n, _ = R.shape
    V = np.vstack([R.reshape(-1, 3), R[0].mean(0), R[-1].mean(0)])
    F = []
    for a in range(k - 1):
        for i in range(n):
            j = (i + 1) % n
            F += [(a * n + i, a * n + j, (a + 1) * n + j), (a * n + i, (a + 1) * n + j, (a + 1) * n + i)]
    for i in range(n):
        j = (i + 1) % n
        F += [(k * n, j, i), (k * n + 1, (k - 1) * n + i, (k - 1) * n + j)]
    F = np.array(F)
    vol = np.einsum('ij,ij->i', V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum()
    if vol < 0:
        F = F[:, ::-1]
    m = M(m3.Mesh(V.astype(np.float32), F.astype(np.uint32)))
    assert m.status() == m3.Error.NoError, m.status()
    return m


def superell(cx_, cy_, a, b, n=3, seg=48):
    t = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    return np.c_[cx_ + a * np.sign(c) * np.abs(c) ** (2 / n), cy_ + b * np.sign(s) * np.abs(s) ** (2 / n)]


def mx(m):
    return m.mirror((1, 0, 0))


def both(m):
    return m + mx(m)


def rot(m, about, axis, deg):
    a = np.asarray(about, float)
    k = {'x': (deg, 0, 0), 'y': (0, deg, 0), 'z': (0, 0, deg)}[axis]
    return m.translate(tuple(-a)).rotate(k).translate(tuple(a))


RAIL = [(-7.8, 0), (7.8, 0), (10.6, -2.8), (10.6, -3.2), (7.8, -6), (7.8, -9.4), (-7.8, -9.4), (-7.8, -6), (-10.6, -3.2), (-10.6, -2.8)]


def rail(y0, y1, slots, ztop=28.5, depth=9.4):
    p = np.array(RAIL)
    p[p[:, 1] == -9.4, 1] = -depth
    m = front(cs(p + [0, ztop]), y0, y1)
    return m - union([box(-12, 12, s - 2.62, s + 2.62, ztop - 3, ztop + 1) for s in slots])


def to_blender(name, m, mat, scale=.001, ang=32, collection=None):
    import bpy
    me_ = m.to_mesh()
    V, F = np.asarray(me_.vert_properties)[:, :3] * scale, np.asarray(me_.tri_verts)
    me = bpy.data.meshes.new(name)
    me.from_pydata(V, [], F)
    me.update()
    ob = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(ob)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-6)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=2e-6)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.set_sharp_from_angle(angle=math.radians(ang))
    if mat:
        me.materials.append(mat)
    return ob
