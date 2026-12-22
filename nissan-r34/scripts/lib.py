"""Mesh helpers: trimmed CAD-style panels, tubes, lathes, bevelled boxes, text."""
import bpy, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt
import shapely
from shapely.geometry import Polygon, LineString
import shape as S

COLL = {}


def coll(name, parent=None):
    if name not in COLL:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
        COLL[name] = c
    return COLL[name]


def mesh(name, v, f, mat=None, c='Body', normals=None, smooth=True, matidx=None, uv=None):
    me = bpy.data.meshes.new(name)
    v = np.asarray(v, float)
    if isinstance(f, np.ndarray):
        f = f.tolist()
    me.from_pydata(v.tolist(), [], f)
    me.update()
    ob = bpy.data.objects.new(name, me)
    coll(c).objects.link(ob)
    for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
        if m is not None:
            me.materials.append(m)
    if matidx is not None:
        me.polygons.foreach_set('material_index', np.asarray(matidx, np.int32))
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if uv is not None:
        l = me.uv_layers.new(name='UVMap')
        li = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get('vertex_index', li)
        l.data.foreach_set('uv', np.asarray(uv, np.float32)[li].ravel())
    if normals is not None:
        me.normals_split_custom_set_from_vertices(np.asarray(normals, float).tolist())
    return ob


def bevel(ob, w=.002, seg=2, angle=35):
    m = ob.modifiers.new('Bevel', 'BEVEL')
    m.width, m.segments, m.limit_method, m.angle_limit = w, seg, 'ANGLE', math.radians(angle)
    m.harden_normals = False
    n = ob.modifiers.new('WN', 'WEIGHTED_NORMAL')
    n.keep_sharp = True
    return ob


def subsurf(ob, lv=2):
    m = ob.modifiers.new('Subd', 'SUBSURF')
    m.levels = m.render_levels = lv
    return ob


# ----------------------------------------------------------------- 2-D outlines
def dense(p, h=.005, closed=False):
    p = np.asarray(p, float)
    if closed:
        p = np.vstack([p, p[:1]])
    out = []
    for a, b in zip(p[:-1], p[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / h)))
        out.append(a + (b - a) * np.linspace(0, 1, n, endpoint=False)[:, None])
    if not closed:
        out.append(p[-1:])
    return np.vstack(out)


def spline(p, h=.005, closed=False, alpha=.5):
    """centripetal Catmull-Rom through the points, resampled at about h"""
    p = np.asarray(p, float)
    q = np.vstack([p[-1:], p, p[:2]]) if closed else np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        t0 = 0
        t1 = t0 + max(np.linalg.norm(b - a), 1e-9) ** alpha
        t2 = t1 + max(np.linalg.norm(c - b), 1e-9) ** alpha
        t3 = t2 + max(np.linalg.norm(d - c), 1e-9) ** alpha
        n = max(2, int(np.ceil(np.linalg.norm(c - b) / h)))
        t = np.linspace(t1, t2, n, endpoint=False)[:, None]
        A1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b
        A2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c
        A3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
        B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2
        B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3
        out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    if not closed:
        out.append(p[-1:])
    return np.vstack(out)


def fillet(p, r, n=7):
    """closed polygon with its corners rounded; r is a number or one per corner"""
    p = np.asarray(p, float)
    N = len(p)
    r = np.broadcast_to(np.asarray(r, float), (N,))
    out = []
    for i in range(N):
        a, b, c = p[i - 1], p[i], p[(i + 1) % N]
        u, w = a - b, c - b
        lu, lw = np.linalg.norm(u), np.linalg.norm(w)
        u, w = u / lu, w / lw
        ang = math.acos(np.clip(u @ w, -1, 1))
        if ang > math.pi - .05 or r[i] <= 0:
            out.append(b[None])
            continue
        t = min(r[i] / math.tan(ang / 2), .49 * lu, .49 * lw)
        s, e = b + u * t, b + w * t
        k = np.linspace(0, 1, n)[:, None]
        # conic arc close to a circle
        m = math.sin(ang / 2)
        w0 = (1 - k) ** 2 + 2 * m * k * (1 - k) + k ** 2
        out.append(((1 - k) ** 2 * s + 2 * m * k * (1 - k) * b + k ** 2 * e) / w0)
    return np.vstack(out)


def arc(cx, cy, r, a0, a1, n=40):
    a = np.radians(np.linspace(a0, a1, n))
    return np.stack([cx + r * np.cos(a), cy + r * np.sin(a)], 1)


def snap(view, p, fn=None, side=1):
    """drop a 2-D outline onto the body. S: (x,z) T: (x,y) F: (y,z) nose  R: (y,z) tail"""
    p = np.asarray(p, float)
    if p.shape[1] == 3:
        return p.copy()
    n = len(p)
    c = np.zeros((n, 3))
    if view == 'S':
        c[:, 0], c[:, 2], c[:, 1] = p[:, 0], p[:, 1], 1.2
        d = (0, -1, 0)
    elif view == 'T':
        c[:, 0], c[:, 1], c[:, 2] = p[:, 0], p[:, 1], 1.7
        d = (0, 0, -1)
    elif view == 'F':
        c[:, 1], c[:, 2], c[:, 0] = p[:, 0], p[:, 1], -1.4
        d = (1, 0, 0)
    elif view == 'R':
        c[:, 1], c[:, 2], c[:, 0] = p[:, 0], p[:, 1], 4.3
        d = (-1, 0, 0)
    P, h = S.raycast(c, d, 3.2, step=.012, fn=fn)
    if not h.all():
        print('snap miss', view, p[~h][:4])
        g = np.where(h)[0]
        for i in np.where(~h)[0]:
            P[i] = P[g[np.argmin(abs(g - i))]]
    return P


def loop_dirs(P, nn, closed=True):
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    O = np.cross(T, nn)
    return O / (np.linalg.norm(O, axis=1, keepdims=True) + 1e-12)


def resample(P, h):
    """even spacing along a closed 3-D loop, corners kept"""
    Q = np.vstack([P, P[:1]])
    keep = [Q[0]]
    acc = 0
    n = len(P)
    for i in range(1, n + 1):
        a = np.linalg.norm(Q[i] - keep[-1])
        prv, cur = Q[i] - Q[i - 1], Q[(i + 1) % (n + 1) if i < n else 1] - Q[i]
        c = prv @ cur / (np.linalg.norm(prv) * np.linalg.norm(cur) + 1e-12)
        if a >= h * .75 or c < .9:
            if a > 1e-4:
                keep.append(Q[i])
    K = np.array(keep)
    if np.linalg.norm(K[-1] - K[0]) < h * .4:
        K = K[:-1]
    return K


def resample_open(P, h):
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, L[-1], max(2, int(L[-1] / h) + 1))
    return np.stack([np.interp(t, L, P[:, k]) for k in range(P.shape[1])], 1)


def panel(name, loop, d, h=.009, holes=(), mat=None, c='Body', gap=.0035, roll=.0025, flange=.012,
          fn=None, offset=0.0, mirror=True, edge_h=None, band=None, centre=True, tilt_flange=None, lines=(), under=False):
    """Trim a panel out of the master surface.
    loop / holes: 3-D closed outlines lying on the surface.  d: projection direction.
    band=(width, idx): faces nearer than width to the outline get material idx.
    Returns (objects, info) where info['holes'] holds the finished rim of every hole."""
    fn = fn or S.F
    d = np.asarray(d, float)
    d = d / np.linalg.norm(d)
    a = np.cross(d, [0, 0, 1.0]) if abs(d[2]) < .9 else np.cross(d, [0, 1.0, 0])
    a /= np.linalg.norm(a)
    b = np.cross(a, d)
    eh = edge_h or h * .6
    loops, flags = [], []
    for k, L in enumerate([loop, *holes]):
        L = resample(np.asarray(L, float), eh)
        q = np.stack([L @ a, L @ b], 1)
        ar = .5 * np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1])
        if (ar > 0) != (k == 0):
            L, q = L[::-1], q[::-1]
        cen = (np.abs(L[:, 1]) < 1e-4) & centre
        # shrink by half the shut line plus the edge radius (interior lies on the left)
        e = np.roll(q, -1, 0) - q
        e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-12
        nrm = np.stack([-e[:, 1], e[:, 0]], 1)
        cedge = cen & np.roll(cen, -1)
        n0, n1 = np.roll(nrm, 1, 0), nrm
        w0, w1 = ~np.roll(cedge, 1), ~cedge
        nn = n0 * w0[:, None] + n1 * w1[:, None]
        ln = np.linalg.norm(nn, axis=1)
        both = w0 & w1
        nn = np.where(ln[:, None] > 1e-6, nn / (ln[:, None] + 1e-12), 0)
        mit = np.where(both, 1 / np.clip(np.sum(nn * n1, 1), .5, 1), 1.0)
        q = q + nn * (mit * (gap / 2 + roll))[:, None]
        loops.append(q)
        flags.append(cedge)
    poly = Polygon(loops[0], [l for l in loops[1:]])
    if not poly.is_valid:
        poly = poly.buffer(0)
    x0, y0, x1, y1 = poly.bounds
    gx, gy = np.meshgrid(np.arange(x0, x1, h), np.arange(y0, y1, h * .87))
    gx[1::2] += h / 2
    g = np.stack([gx.ravel(), gy.ravel()], 1)
    shapely.prepare(poly)
    g = g[shapely.contains_xy(poly, g[:, 0], g[:, 1])]
    g = g[shapely.distance(shapely.points(g), poly.boundary) > .55 * h]
    # feature lines: rows of vertices exactly along the pressed creases
    fl_pts, fl_edges = [], []
    for Lq in lines:
        q = resample_open(np.asarray(Lq, float), eh)
        q = np.stack([q @ a, q @ b], 1)
        ok = shapely.contains_xy(poly, q[:, 0], q[:, 1]) & (shapely.distance(shapely.points(q), poly.boundary) > .3 * h)
        b0 = sum(len(x) for x in fl_pts)
        ii = np.cumsum(ok) - 1
        fl_edges += [(b0 + ii[i], b0 + ii[i + 1]) for i in range(len(q) - 1) if ok[i] and ok[i + 1]]
        fl_pts.append(q[ok])
    if band:
        # a crisp inner edge for the frit band
        bb = poly.buffer(-band[0])
        for gg in getattr(bb, 'geoms', [bb]):
            q = np.array(gg.exterior.coords)[:-1]
            q = resample(np.c_[q, 0 * q[:, 0]], eh)[:, :2]
            b0 = sum(len(x) for x in fl_pts)
            fl_edges += [(b0 + i, b0 + (i + 1) % len(q)) for i in range(len(q))]
            fl_pts.append(q)
    if fl_pts and sum(len(x) for x in fl_pts):
        from scipy.spatial import cKDTree
        fp = np.vstack(fl_pts)
        g = g[cKDTree(fp).query(g)[0] > .42 * eh]
    else:
        fp = np.zeros((0, 2))
    bp = np.vstack(loops)
    pts = np.vstack([bp, fp, g])
    edges, s = [], 0
    for l in loops:
        n = len(l)
        edges += [(s + i, s + (i + 1) % n) for i in range(n)]
        s += n
    edges += [(s + int(i), s + int(j)) for i, j in fl_edges]
    vv, _, ff, ov, _, _ = delaunay_2d_cdt([Vector(p) for p in pts], edges, [], 0, 1e-7)
    vv = np.array([tuple(v) for v in vv])
    back = {o: i for i, os in enumerate(ov) for o in os}
    ff = np.array([f[:3] for f in ff])
    cen2 = vv[ff].mean(1)
    ff = ff[shapely.contains_xy(poly, cen2[:, 0], cen2[:, 1])]
    base = np.array([loop.mean(0) @ d]) if isinstance(loop, np.ndarray) else np.array([0.0])
    o = vv[:, :1] * a + vv[:, 1:] * b + (base[0] - 2.6) * d
    P, hit = S.raycast(o, d, 5.2, step=.012, fn=fn)
    if not hit.all():
        bad = ~hit
        print(name, 'missed', bad.sum(), 'of', len(hit))
        G = np.where(hit)[0]
        for i in np.where(bad)[0]:
            P[i] = P[G[np.argmin(np.sum((vv[G] - vv[i]) ** 2, 1))]]
    isc = np.zeros(len(P), bool)
    s = 0
    for fl, l in zip(flags, loops):
        for i in range(len(l)):
            if fl[i] or fl[i - 1]:
                isc[back.get(s + i, 0)] = True
        s += len(l)
    P[isc, 1] = 0
    N = S.normal(P, fn=fn)
    N[isc, 1] = 0
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    # orient triangles outwards
    t = np.cross(P[ff[:, 1]] - P[ff[:, 0]], P[ff[:, 2]] - P[ff[:, 0]])
    fl = np.sum(t * N[ff[:, 0]], 1) < 0
    ff[fl] = ff[fl][:, ::-1]
    P = P + offset * N
    if under:
        N, ff = -N, ff[:, ::-1]
    V, NN, FF = [P], [N], [ff.tolist()]
    midx = np.zeros(len(ff), int)
    if band:
        c3 = vv[ff].mean(1)
        midx[shapely.distance(shapely.points(c3), poly.boundary) < band[0]] = band[1]
    midx = midx.tolist()
    cnt = len(P)
    s, rims = 0, []
    for k, l in enumerate(loops):
        n = len(l)
        idx = np.array([back[s + i] for i in range(n)])
        s += n
        pb, nb = P[idx], N[idx]
        O = loop_dirs(pb, nb)
        # outward = away from interior
        q3 = np.stack([O @ a, O @ b], 1)
        e = np.roll(l, -1, 0) - np.roll(l, 1, 0)
        inn = np.stack([-e[:, 1], e[:, 0]], 1)
        O[np.sum(q3 * inn, 1) > 0] *= -1
        ce = flags[k]
        cv = ce | np.roll(ce, 1)
        O[cv, 1] = 0
        rows, prev = [], idx
        fd = -nb if tilt_flange is None else (-nb + np.asarray(tilt_flange))
        fd = fd / np.linalg.norm(fd, axis=1, keepdims=True)
        spec = [(math.radians(t), 0) for t in (30, 60, 90)] + ([(math.pi / 2, flange)] if flange else [])
        for th, dep in spec:
            p = pb + roll * math.sin(th) * O - roll * (1 - math.cos(th)) * nb + dep * fd
            nr = math.cos(th) * nb + math.sin(th) * O
            V.append(p)
            NN.append(nr)
            cur = np.arange(cnt, cnt + n)
            cnt += n
            for i in range(n):
                if ce[i]:
                    continue
                j = (i + 1) % n
                FF[0].append([int(prev[i]), int(prev[j]), int(cur[j]), int(cur[i])])
                midx.append(band[1] if band else 0)
            prev = cur
        rims.append((pb + roll * O - roll * nb, nb.copy(), O.copy(), ce))
    V, NN, FF = np.vstack(V), np.vstack(NN), FF[0]
    # fix winding of the edge quads
    for i in range(len(ff), len(FF)):
        q = FF[i]
        nn = np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]])
        if nn @ (NN[q[0]] + NN[q[2]]) < 0:
            FF[i] = q[::-1]
    obs = []
    if mirror == 'join':
        m = len(V)
        V2 = V * [1, -1, 1]
        N2 = NN * [1, -1, 1]
        FF = FF + [[i + m for i in f[::-1]] for f in FF]
        V, NN, midx = np.vstack([V, V2]), np.vstack([NN, N2]), midx + midx
        obs.append(mesh(name, V, FF, mat, c, NN, matidx=midx))
    else:
        obs.append(mesh(name + ('_R' if mirror else ''), V, FF, mat, c, NN, matidx=midx))
        if mirror:
            obs.append(mesh(name + '_L', V * [1, -1, 1], [f[::-1] for f in FF], mat, c, NN * [1, -1, 1], matidx=midx))
    return obs, {'rims': rims}


def wall(name, rings, mat, c='Body', closed=True, skip=None, mirror=True, cap=False, flip=False, smooth=True, capmat=None):
    """skin a list of equal-length rings (duct walls, seals ...)"""
    rings = [np.asarray(r, float) for r in rings]
    n = len(rings[0])
    V = np.vstack(rings)
    F_ = []
    for k in range(len(rings) - 1):
        for i in range(n if closed else n - 1):
            if skip is not None and skip[i]:
                continue
            j = (i + 1) % n
            q = [k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i]
            F_.append(q[::-1] if flip else q)
    mi = [0] * len(F_)
    if cap:
        F_.append(list(range((len(rings) - 1) * n, len(rings) * n)))
        mi.append(1 if capmat else 0)
    mats = [mat] + ([capmat] if capmat else [])
    out = [mesh(name + ('_R' if mirror else ''), V, F_, mats, c, smooth=smooth, matidx=mi)]
    if mirror:
        out.append(mesh(name + '_L', V * [1, -1, 1], [f[::-1] for f in F_], mats, c, smooth=smooth, matidx=mi))
    return out


# ----------------------------------------------------------------- generic parts
def frames(P, up=(0, 0, 1), closed=False):
    P = np.asarray(P, float)
    if closed:
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
    else:
        T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    u = np.asarray(up, float)
    if abs(T[0] @ u) > .95:
        u = np.array([1.0, 0, 0]) if abs(T[0][0]) < .9 else np.array([0, 1.0, 0])
    U = np.zeros_like(P)
    v = u - (u @ T[0]) * T[0]
    U[0] = v / np.linalg.norm(v)
    for i in range(1, len(P)):
        v = U[i - 1] - (U[i - 1] @ T[i]) * T[i]
        U[i] = v / (np.linalg.norm(v) + 1e-12)
    return T, U, np.cross(T, U)


def tube(name, pts, r, mat, c='Engine', seg=20, h=.008, ribs=None, smooth_path=True, caps=True, closed=False, up=(0, 0, 1), flat=1.0):
    """hose or pipe through pts; ribs=(pitch, depth) makes a corrugated duct; r may vary per point"""
    pts = np.asarray(pts, float)
    P = spline(pts, h, closed) if smooth_path else dense(pts, h, closed)
    if closed is False and len(P) < 3:
        P = np.vstack([P[0], P.mean(0), P[-1]])
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    if np.ndim(r):
        lp = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        R = np.interp(L / L[-1], lp / lp[-1], r)
    else:
        R = np.full(len(P), float(r))
    if ribs:
        R = R + ribs[1] * (np.abs(((L / ribs[0]) % 1) - .5) * 2 - .5) * 2
    T, U, W = frames(P, up, closed)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    V = P[:, None] + R[:, None, None] * (np.cos(a)[None, :, None] * U[:, None] * flat + np.sin(a)[None, :, None] * W[:, None])
    n, F_ = len(P), []
    for i in range(n if closed else n - 1):
        k = (i + 1) % n
        for j in range(seg):
            m = (j + 1) % seg
            F_.append([i * seg + j, i * seg + m, k * seg + m, k * seg + j])
    V = V.reshape(-1, 3)
    if caps and not closed:
        F_.append(list(range(seg))[::-1])
        F_.append(list(range((n - 1) * seg, n * seg)))
    ob = mesh(name, V, F_, mat, c)
    if caps and not closed:
        for p in ob.data.polygons[-2:]:
            p.use_smooth = False
    return ob


def lathe(name, prof, mat, c='Wheels', seg=64, axis='y', loc=(0, 0, 0), sharp=30, matidx=None, rot=None, closed_prof=False):
    """revolve (radius, along-axis) profile"""
    prof = np.asarray(prof, float)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    r, t = prof[:, 0][:, None], prof[:, 1][:, None]
    cs, sn, tt = r * np.cos(a), r * np.sin(a), np.broadcast_to(t, (len(prof), seg))
    V = {'y': np.stack([cs, tt, sn], -1), 'x': np.stack([tt, cs, sn], -1), 'z': np.stack([cs, sn, tt], -1)}[axis].reshape(-1, 3)
    F_, mi = [], []
    n = len(prof)
    for i in range(n if closed_prof else n - 1):
        k = (i + 1) % n
        for j in range(seg):
            m = (j + 1) % seg
            F_.append([i * seg + j, k * seg + j, k * seg + m, i * seg + m])
            mi.append(matidx[i] if matidx else 0)
    ob = mesh(name, V, F_, mat, c, matidx=mi)
    fix_normals(ob)
    autosmooth(ob, sharp)
    if rot is not None:
        ob.rotation_euler = rot
    ob.location = loc
    return ob


def fix_normals(ob):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def autosmooth(ob, deg=30):
    me = ob.data
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.set_sharp_from_angle(angle=math.radians(deg))
    return ob


def box(name, size, loc, mat, c='Engine', bev=.003, rot=(0, 0, 0), seg=3, taper=None):
    x, y, z = np.asarray(size, float) / 2
    V = np.array([[-x, -y, -z], [x, -y, -z], [x, y, -z], [-x, y, -z], [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]])
    if taper is not None:
        V[4:, 0] *= taper[0]
        V[4:, 1] *= taper[1]
    F_ = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    ob = mesh(name, V, F_, mat, c)
    ob.location, ob.rotation_euler = loc, rot
    if bev:
        bevel(ob, min(bev, .45 * min(size)), seg)
    return ob


def prism(name, outline, depth, mat, c='Engine', M=None, bev=.002, holes=(), seg=2, angle=35):
    """extrude a 2-D outline (local xy) by depth along local z; M places it"""
    p = [np.asarray(outline, float)] + [np.asarray(q, float) for q in holes]
    pts = np.vstack(p)
    edges, s = [], 0
    for l in p:
        edges += [(s + i, s + (i + 1) % len(l)) for i in range(len(l))]
        s += len(l)
    poly = Polygon(p[0], p[1:])
    vv, _, ff, ov, _, _ = delaunay_2d_cdt([Vector(q) for q in pts], edges, [], 0, 1e-7)
    vv = np.array([tuple(v) for v in vv])
    ff = np.array([f[:3] for f in ff])
    ff = ff[shapely.contains_xy(poly.buffer(0), *vv[ff].mean(1).T)]
    back = {o: i for i, os in enumerate(ov) for o in os}
    n = len(vv)
    V = np.vstack([np.c_[vv, np.zeros(n)], np.c_[vv, np.full(n, depth)]])
    F_ = [list(f[::-1]) for f in ff.tolist()] + [[i + n for i in f] for f in ff.tolist()]
    for i, j in edges:
        i, j = back[i], back[j]
        F_.append([i, j, j + n, i + n])
    ob = mesh(name, V, F_, mat, c)
    fix_normals(ob)
    autosmooth(ob, 30)
    if M is not None:
        ob.matrix_world = Matrix(M)
    if bev:
        bevel(ob, bev, seg, angle)
    return ob


def place(origin, xaxis, yaxis):
    """4x4 whose local x,y follow the given directions"""
    x = np.asarray(xaxis, float)
    x = x / np.linalg.norm(x)
    y = np.asarray(yaxis, float)
    z = np.cross(x, y)
    z /= np.linalg.norm(z)
    y = np.cross(z, x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, origin
    return M


def loft(name, rings, mat, c='Interior', closed=True, caps=True, smooth=35, sub=0):
    rings = [np.asarray(r, float) for r in rings]
    n = len(rings[0])
    V = np.vstack(rings)
    F_ = []
    for k in range(len(rings) - 1):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            F_.append([k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i])
    if caps and closed:
        F_.append(list(range(n))[::-1])
        F_.append(list(range((len(rings) - 1) * n, len(rings) * n)))
    ob = mesh(name, V, F_, mat, c)
    fix_normals(ob)
    autosmooth(ob, smooth)
    if sub:
        subsurf(ob, sub)
    return ob


FONTS = {}


def font(name):
    if name not in FONTS:
        import subprocess, glob
        hit = [p for p in subprocess.run(['fc-list', ':', 'file'], capture_output=True, text=True).stdout.split(':') if name in p]
        FONTS[name] = bpy.data.fonts.load(hit[0].strip()) if hit else None
    return FONTS[name]


def text(name, s, size, depth, mat, M, c='Trim', fnt='Inter-Black.otf', bev=0.0, shear=0, spacing=1.0, align='CENTER', to_mesh=True, sx=1.0):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body, cu.size, cu.extrude = s, size, depth
    cu.bevel_depth, cu.shear, cu.space_character = bev, shear, spacing
    cu.align_x, cu.align_y = align, 'CENTER'
    cu.resolution_u = 4
    f = font(fnt)
    if f:
        cu.font = f
    ob = bpy.data.objects.new(name, cu)
    coll(c).objects.link(ob)
    if to_mesh:
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        coll(c).objects.unlink(ob)
        bpy.data.objects.remove(ob)
        ob = bpy.data.objects.new(name, me)
        coll(c).objects.link(ob)
    if sx != 1.0:
        for v in ob.data.vertices:
            v.co.x *= sx
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.matrix_world = Matrix(M)
    return ob


def dup(ob, name, loc=None, rot=None, scale=None, matrix=None, c=None):
    n = ob.copy()
    n.name = name
    for cc in ob.users_collection:
        if c is None:
            cc.objects.link(n)
    if c:
        coll(c).objects.link(n)
    if matrix is not None:
        n.matrix_world = matrix
    if loc is not None:
        n.location = loc
    if rot is not None:
        n.rotation_euler = rot
    if scale is not None:
        n.scale = scale
    return n
