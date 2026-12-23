"""The whole F-16. python jet.py out.blend skin_dir sky.hdr [cockpit.blend]
x = right, y = forward, z = up, metres. The nose tip is at y = 8, s = metres behind it."""
import kit
from kit import *
import sys, os, numpy as np, shape as F, skin as K
kit.ROOT = Matrix(); SK = [None]; TAU = math.tau
V3 = lambda x, s, z: (x, F.Y0 - s, z)


def grid(name, G, mat, uv=None, cyc=False, sharp=40, keep=None, flip=False, solid=None):
    """a sheet of points G[n][m] = (x, s, z) with picture coordinates uv[n][m]"""
    G = np.asarray(G, float); n, m = G.shape[:2]; vs = [V3(*p) for p in G.reshape(-1, 3)]; fs = []; ij = []
    for i in range(n - 1):
        for j in range(m if cyc else m - 1):
            k = (j + 1) % m
            if keep is not None and not keep(i, j): continue
            q = [(i, j), (i + 1, j), (i + 1, k), (i, k)]; q = q[::-1] if flip else q; ij.append([(a, b, (b == 0 and cyc and j == m - 1)) for a, b in q]); fs.append([a * m + b for a, b in q])
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs)
    if uv is not None:
        uv = np.asarray(uv, float); l = me.uv_layers.new(name='uv'); c = [uv[a, b] if not w or uv.shape[1] == m else uv[a, m] for q in ij for a, b, w in q]; l.data.foreach_set('uv', np.array(c).ravel())
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(sharp)); o = kit.add(name, me, mat)
    if solid: t = o.modifiers.new('t', 'SOLIDIFY'); t.thickness = solid; t.offset = -1
    return o


def skin(name, metal=.34, bump=1.0, alpha=None, dist=.0016, to=None):
    """material from the painted pictures"""
    m = bpy.data.materials.new('skin_' + name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links; b = N['Principled BSDF']; b.inputs['Metallic'].default_value = metal
    def im(x, data): i = N.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(f'{SK[0]}/{name}_{x}.png', check_existing=True); i.interpolation = 'Cubic'; i.extension = 'EXTEND'; i.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return i
    L.new(im('c', 0).outputs[0], b.inputs['Base Color']); L.new(im('r', 1).outputs[0], b.inputs['Roughness']); q = N.new('ShaderNodeBump'); q.inputs['Distance'].default_value = dist * 1.7; q.inputs['Strength'].default_value = bump; L.new(im('h', 1).outputs[0], q.inputs['Height']); L.new(q.outputs[0], b.inputs['Normal'])
    if alpha: L.new(im(alpha, 1).outputs[0], b.inputs['Alpha'])
    M[to or 's_' + name] = m; return m


def flat(name, col, rough=.5, metal=0., e=None, es=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = srgb(col); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if e: b.inputs['Emission Color'].default_value = srgb(e); b.inputs['Emission Strength'].default_value = es
    M[name] = m; return m


# ---- body ------------------------------------------------------------------------------------------------
X0, X1, Y0, Y1 = K.BODY
def buv(s, a, left): u = (s - X0) / (X1 - X0); return ((u if left else 1 - u), (a - Y0) / (Y1 - Y0))
STN = np.unique(np.r_[.16 * np.linspace(.03, 1, 9) ** 1.6, np.linspace(.2, 2.9, 46), F.C0, np.linspace(2.99, F.C1, 62), np.linspace(6.7, 13.4, 90)])


def fuselage():
    R = np.array([F.ring(s) for s in STN]); A = np.c_[np.zeros(len(STN)), np.cumsum(np.hypot(*np.diff(R, axis=1).transpose(2, 0, 1)), 1)]; A = A[:, F.M0:F.M0 + 1] - A; i0, i1 = np.searchsorted(STN, F.C0 - 1e-6), np.searchsorted(STN, F.C1 - 1e-6)
    for left in (True, False):
        g = np.stack([R[..., 0] * (-1 if left else 1), np.repeat(STN[:, None], R.shape[1], 1), R[..., 1]], -1); uv = np.stack(buv(g[..., 1], A, left), -1); grid('body_l' if left else 'body_r', g, 's_body_l' if left else 's_body_r', uv, flip=not left, sharp=50, keep=lambda i, j: not (i0 <= i < i1 and j < F.K0))
    q = np.r_[R[-1] * [-1, 1], R[-1][::-1]]; c = np.array([0, .05]); grid('aft', np.stack([np.c_[c[0] + (q[:, 0] - c[0]) * k, np.full(len(q), 13.4), c[1] + (q[:, 1] - c[1]) * k] for k in (1, .5)]), 'hotdark'); tip = R[0]; kit.mesh('tip', [V3(x * k, 0.0, z) for k in (-1, 1) for x, z in tip], [list(range(len(tip))) + list(range(2 * len(tip) - 1, len(tip) - 1, -1))], 'dark')


def surf(left, s, a):
    """point and outward direction of the body skin at (s, distance a from the side edge)"""
    def at(s, a): r = F.ring(s); d = np.r_[0, np.cumsum(np.hypot(*np.diff(r, axis=0).T))]; d = d[F.M0] - d; i = np.interp(-a, -d, np.arange(len(d))); j = np.arange(len(d)); return np.array([np.interp(i, j, r[:, 0]) * (-1 if left else 1), s, np.interp(i, j, r[:, 1])])
    p = at(s, a); u = at(s + .02, a) - at(s - .02, a); v = at(s, a + .01) - at(s, a - .01); n = np.cross(u, v); n /= np.linalg.norm(n) + 1e-9; n = n if (n[0] * p[0] > 0 or abs(p[0]) < .05 and n[2] * a > 0) else -n; return p, n


def patch(name, left, corners, n, m, off, mat=None, solid=None):
    """a piece of the skin lifted by off metres: corners (s, a) in order"""
    c = np.array(corners, float); G, U = [], []
    for i in np.linspace(0, 1, n):
        g, u = [], []
        for j in np.linspace(0, 1, m): s, a = (c[0] * (1 - j) + c[3] * j) * (1 - i) + (c[1] * (1 - j) + c[2] * j) * i; p, q = surf(left, s, a); g.append(p + q * off); u.append(buv(s, a, left))
        G.append(g); U.append(u)
    return grid(name, G, mat or ('s_body_l' if left else 's_body_r'), U, solid=solid, flip=not left)


def canopy():
    S = np.r_[np.linspace(F.C0 + .01, 3.5, 22), np.linspace(3.53, F.C1, 60)]; bow = 5.78; g = lambda ss, off=0., m=44: [F.canopy_ring(s, m, off) for s in ss]; a = [s for s in S if s < bow - .05] + [bow - .05]; b = [bow + .05] + [s for s in S if s > bow + .05]; grid('canopy', g(a), 'smoke'); grid('canopy_aft', g(b), 'smoke')
    grid('canopy_bow', g(np.linspace(bow - .075, bow + .075, 5), .007), 's_frame', solid=.02)
    T = np.r_[F.C0 + .55 * np.linspace(0, 1, 40) ** 2.4, np.linspace(F.C0 + .58, F.C1, 60)]; ft = np.array([[max(float(F.CI(s)[0]), .0), s] for s in T]); ft[0, 0] = 0; tn = np.gradient(ft, axis=0); tn /= np.linalg.norm(tn, axis=1)[:, None]; out = np.c_[tn[:, 1], -tn[:, 0]]; G = []
    for (x, s), o in zip(ft, out):                                                                                        # foot frame: outer foot on the skin, then up along the glass
        z = F.foot(max(s, F.C0 + .001)); e = lambda d: np.array([x + o[0] * d, s + o[1] * d]); k = min(1, max(0, (s - 3.2) / .35)); q = F.canopy_ring(max(s, 3.05), 200, .006); L = np.r_[0, np.cumsum(np.hypot(*np.diff(q[:, [0, 2]], axis=0).T))]; g = []
        for d, h in ((.032, -.012), (.030, .002), (.007, .010)): a_, b_ = e(d); rr = F.ring(b_); i = np.argsort(rr[:F.M0, 0]); g.append(np.array([a_, b_, np.interp(a_, rr[:F.M0, 0][i], rr[:F.M0, 1][i]) + h]))
        dd = np.linspace(.0005, .06, 60); pp = np.array([[*e(-d)[:2], F.glass_z(*e(-d)) + .006] for d in dd]); Lp = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pp, axis=0), axis=1))] + .003
        for d in np.linspace(.006, .048, 6): pl = np.array([np.interp(d, Lp, pp[:, i]) for i in range(3)]); st = np.array([np.interp(d, L, q[:, 0]), s, np.interp(d, L, q[:, 2])]); g.append(pl * (1 - k) + st * k)
        g.append(g[-1] - np.array([o[0] * .010, o[1] * .010, .006])); G.append(g)
    [grid('canopy_frame', [[p * [m, 1, 1] for p in g] for g in G], 's_frame', flip=m < 0) for m in (1, -1)]
    q = F.ring(F.C1)[:F.K0 + 2]; grid('bulkhead', [[(x * k * .985, F.C1 - .012, .60 + (z - .60) * (.97 if z > .60 else 1)) for x, z in q for k in (1,)] + [(-x * .985, F.C1 - .012, .60 + (z - .60) * (.97 if z > .60 else 1)) for x, z in q[::-1]], [(0, F.C1 - .013, .60)] * (2 * len(q))], 's_plain', sharp=20)
    H = lambda s: float(np.interp(s, [2.97, 3.2, 3.5, 3.8, 4.02], [.0, .035, .10, .175, .215])); grid('glareshield', [[(u * (float(F.CI(s)[0]) - .012), s, F.foot(s) + .004 + H(s) * (1 - abs(u) ** 2.6)) for u in np.linspace(-1, 1, 25)] for s in np.linspace(2.98, 4.02, 22)], 'velvet')
    grid('deck', [[(x * w, s, z + .012 * (1 - x * x)) for x in np.linspace(-1, 1, 9)] for s, w, z in ((5.50, .40, .40), (5.61, .41, .555), (5.75, .41, .580), (6.2, .39, .600), (6.6, .36, .640))], 'inside')


def intake():
    S = np.r_[np.linspace(4.30, 5.4, 16), np.linspace(5.5, 12.9, 60)]; m = 72; r0 = None
    def roll(q): i = int(np.argmin(np.abs(np.arctan2(q[:, 2] - q[:, 2].mean(), q[:, 0]) - np.pi / 2))); return np.roll(q, -i, 0)[np.r_[0, np.arange(m - 1, 0, -1)]]
    G = np.array([roll(F.duct(s, m)) for s in S]); d = np.concatenate([G, G[:, :1]], 1); A = np.concatenate([np.zeros((len(S), 1)), np.cumsum(np.linalg.norm(np.diff(d, axis=1), axis=2), 1)], 1); D = K.DUCT; uv = np.stack([(np.concatenate([G[..., 1], G[:, :1, 1]], 1) - D[0]) / (D[1] - D[0]), (A - D[2]) / (D[3] - D[2])], -1); grid('duct', G, 's_duct', uv, cyc=True, sharp=60)
    lip = [roll(F.duct(4.30, m)) * [1, 1, 1] - [0, d, 0] + 0 for d in (0,)]; prof = [(0, 0), (.004, -.010), (.011, -.014), (.019, -.012), (.026, 0), (.032, .05), (.040, .20), (.050, .5), (.065, 1.1), (.10, 2.0), (.16, 3.0)]; I = []
    for i, ds in prof: q = roll(F.duct(4.30 + max(ds, 0) * .6, m, inset=i)); q[:, 1] += min(ds, 0) + max(ds, 0) * .4; I.append(q)
    grid('lip', I[:6], 's_lip', cyc=True, flip=True); grid('duct_in', I[5:], 'ductwhite', cyc=True, flip=True); q = I[-1]; c = q.mean(0); grid('fan_back', [q, c + (q - c) * .02], 'black', cyc=True, flip=True)
    for k in range(26): t = k / 26 * TAU; e = lambda r, w, b: (c[0] + r * math.cos(t + w), c[1] - .25 - b, c[2] + r * math.sin(t + w)); grid('blade', [[e(r, -.07, 0), e(r, .09, .06)] for r in (.10, .25, .46)], 'steelish')
    lathe_at(('x', 0, c[1] - .24, c[2]), [(0, .22), (.05, .19), (.09, .10), (.115, 0)], 'steelish', 32, 'spinner')
    # diverter: dark wedge that carries the intake under the belly
    grid('diverter', [[(x * w, s, z) for x, z in ((-1, -.45), (-1, -.70), (1, -.70), (1, -.45))] for s, w in ((4.55, .02), (4.9, .16), (5.5, .36), (6.3, .56))], 'inside', sharp=20); [rod((x, F.Y0 - 4.62, -.60), (x * .9, F.Y0 - 4.62, -.72), [(9, 0), (9, 1)], 's_lip', 12) for x in ()]


def lathe_at(o, prof, mat, n=48, name='round', sharp=35):
    """turned part around an axis along s: prof = [(radius, distance forward)...] at (x, s, z)"""
    _, x, s, z = o; vs = []; m = len(prof)
    for i in range(n): t = i / n * TAU; vs += [V3(x + r * math.cos(t), s - d, z + r * math.sin(t)) for r, d in prof]
    return kit.mesh(name, vs, [(i * m + k, ((i + 1) % n) * m + k, ((i + 1) % n) * m + k + 1, i * m + k + 1) for i in range(n) for k in range(m - 1)], mat, None, sharp)


def panels_uv(G, box, mirror=False): G = np.asarray(G); u = (G[..., 0] - box[0]) / (box[1] - box[0]); v = (G[..., 1] - box[2]) / (box[3] - box[2]); return np.stack([1 - u if mirror else u, v], -1)


def wings():
    n = 40; W = F.wing((.80, F.LE(.80), F.TE - F.LE(.80), 0), (4.57, F.LE(4.57), F.TE - F.LE(4.57), 0), n, (.040, .040), m=40); h = W.shape[1] // 2
    for left in (True, False):
        s = -1 if left else 1; g = W * [s, 1, 1]; uv = panels_uv(W[..., [1, 0]], K.WING); q = 'l' if left else 'r'; grid('wing_t' + q, g[:, :h + 1], 's_wing_t' + q, uv[:, :h + 1], flip=not left, sharp=60); grid('wing_b' + q, g[:, h:], 's_wing_b' + q, uv[:, h:], flip=not left, sharp=60)
        # wing tip rail that carries the missile
        P = lambda s0, w, a, b: [(s * (4.60 + x * w), s0, z) for x, z in ((-1, a), (-.6, b), (.6, b), (1, a), (1, -a), (.6, -b), (-.6, -b), (-1, -a))]; grid('tiprail', [P(9.72, .004, .002, .004), P(9.85, .018, .012, .022), P(10.05, .034, .028, .045), P(11.9, .034, .028, .045), P(12.15, .030, .024, .036), P(12.32, .010, .006, .010)], 's_rail', cyc=True, sharp=25)
        for y in (3.45, 3.75, 4.05, 4.35): rod(V3(s * y, 11.26, 0), V3(s * y, 11.42, -.006), [(3, 0), (3, .3), (1.2, .35), (.8, 1)], 'dark', 8, 'discharger')


def tails():
    n = 26; Z0, Z1 = .75, 3.32; G = F.wing((Z0, 9.95, 3.43, 0), (Z1, 9.95 + (Z1 - .75) * 1.091, 13.38 + (Z1 - .75) * .33 - 9.95 - (Z1 - .75) * 1.091, 0), n, (.050, .034), m=36); h = G.shape[1] // 2; fin = np.stack([G[..., 2], G[..., 1], G[..., 0]], -1); uv = G[..., [1, 0]]
    grid('fin_r', fin[:, :h + 1], 's_fin_r', panels_uv(uv, K.FIN, True)[:, :h + 1], sharp=60, flip=True); grid('fin_l', fin[:, h:], 's_fin_l', panels_uv(uv, K.FIN)[:, h:], sharp=60, flip=True); t = fin[-1]; c = t.mean(0); grid('fin_top', [t, [(0, p[1], p[2] + .010) for p in t]], 's_cap', flip=True)
    B = [(9.55, .012, .66, .60), (9.8, .040, .72, .5), (10.2, .066, .80, .5), (10.8, .090, .90, .5), (11.6, .108, .965, .5), (12.5, .118, .985, .5), (13.2, .118, .985, .5), (13.65, .112, .98, .56), (13.92, .092, .955, .62), (14.02, .060, .92, .67), (14.05, .01, .80, .78)]
    base = [[(w * math.copysign(abs(math.cos(a)) ** .6, math.cos(a)), s, (zt + zb) / 2 + (zt - zb) / 2 * math.copysign(abs(math.sin(a)) ** .75, math.sin(a))) for a in np.linspace(0, TAU, 32, endpoint=False)] for s, w, zt, zb in B]; base = np.array(base); uvb = panels_uv(base[..., [1, 2]], K.FIN); grid('fin_base', base, 's_finbase', uvb, cyc=True, sharp=45)
    lathe_at(('x', 0, 14.06, .84), [(0, -.035), (.018, -.03), (.024, -.012), (.024, .04)], 'lens', 24, 'taillight'); q = math.tan(math.radians(10))
    for s in (-1, 1):
        T = F.wing((1.035, 12.22, 2.34, 0), (2.79, 13.70, .90, 0), 18, (.045, .034), m=30); g = np.stack([T[..., 0] * s, T[..., 1], T[..., 2] - .045 - (T[..., 0] - 1.0) * q], -1); grid('stab', g, 's_stab', panels_uv(T[..., [1, 0]], K.STAB), sharp=60, flip=s > 0); [grid('stab_end', [g[k], g[k].mean(0) * [0, 0, 1] + g[k] * [1, 1, 0]], 's_plain') for k in (0, -1)]
        U = F.wing((.0, 10.35, 1.90, 0), (.56, 10.95, 1.02, 0), 8, (.035, .03), m=20); c, d = math.cos(math.radians(15)), math.sin(math.radians(15)); f = lambda p: (s * (.40 + p[0] * d + p[2] * c), p[1], -.62 - p[0] * c + p[2] * d); g = [[f(p) for p in r] for r in U]; grid('ventral', g, 's_vent', panels_uv(U[..., [1, 0]], K.VENT), sharp=60); g = np.array(g[-1]); grid('ventral_end', [g, g.mean(0) * [0, 0, 1] + g * [1, 1, 0]], 's_plain')
        for up in (-1, 1):                                                                                               # speed brakes
            P = lambda y, t, e: [(s * x, y, .045 - .06 + up * z) for x, z in ((.655, e), (.655, t), (.70, t + .012), (.96, t * .8), (1.008, t * .5), (1.008, e))]; grid('speedbrake', [P(13.40, .085, .004), P(13.6, .075, .004), P(13.92, .022, .004), P(13.96, .008, .004)], 's_hotgrey', cyc=True, sharp=30)


def nozzle(burn=0.):
    c = .05; N = 15; r_ = [(13.36, .592), (13.55, .585), (13.75, .565), (14.0, .515), (14.2, .468), (14.38, .425)]; rr = lambda s: float(np.interp(s, [a for a, _ in r_], [b for _, b in r_]))
    lathe_at(('x', 0, 13.40, c), [(.592, .06), (.598, .02), (.598, -.05), (.586, -.055)], 'hotring', 90, 'noz_ring'); lathe_at(('x', 0, 0, c), [(rr(s) - .014, -s) for s in np.linspace(13.42, 14.34, 12)], 'nozgap', 90, 'noz_seal')
    for k in range(N):
        t0 = (k + .5) / N * TAU; hw = math.pi / N * .86; G = []
        for s in np.linspace(13.445, 14.38, 14): g = [];  [g.append((rr(s) + (.0 if abs(u) < .96 else -.012)) * 1.0) for u in ()]; w = hw * (1 - .05 * (s - 13.44)); r = rr(s); G.append([(r_u * math.cos(t0 + w * u), s, c + r_u * math.sin(t0 + w * u)) for u, r_u in ((-1, r - .016), (-.985, r - .003), (-.94, r), (-.4, r + .002), (0, r + .003), (.4, r + .002), (.94, r), (.985, r - .003), (1, r - .016))])
        grid('petal', G, 'petal', [[(i / 13, j / 8) for j in range(9)] for i in range(14)], sharp=50); G = [[((r_ + dr) * math.cos(t0 + a), s, c + (r_ + dr) * math.sin(t0 + a)) for a, dr in ((-.018, 0), (-.012, .010), (.012, .010), (.018, 0))] for s, r_ in ((s, rr(s)) for s in np.linspace(13.47, 13.95, 6))]; grid('petal_rib', G, 'hotring', sharp=20)
    lathe_at(('x', 0, 0, c), [(rr(14.38), -14.38), (rr(14.38) - .018, -14.385), (.395, -14.36), (.36, -14.1), (.325, -13.85), (.36, -13.6), (.44, -13.3), (.46, -12.9), (.46, -12.45)], 'nozin', 90, 'noz_in'); lathe_at(('x', 0, 0, c), [(.46, -12.46), (.02, -12.44)], 'nozback', 60, 'noz_back'); [lathe_at(('x', 0, 0, c), [(r - .012, -12.62), (r, -12.70), (r + .012, -12.62)], 'flameholder', 60, 'flameholder') for r in (.12, .24, .36)]
    for k in range(12): t = k / 12 * TAU; rod((.1 * math.cos(t), F.Y0 - 12.6, c + .1 * math.sin(t)), (.44 * math.cos(t), F.Y0 - 12.6, c + .44 * math.sin(t)), [(10, 0), (10, 1)], 'flameholder', 8)


def small():
    c = -.15; lathe_at(('x', 0, 0, c), [(.0165, -.05), (.0160, .02), (.0125, .06), (.0115, .36), (.0095, .40), (.0085, .60), (.0050, .625), (.0030, .625), (.0028, .60)], 'probe', 28, 'pitot')
    for s in (-1, 1):
        p, n = surf(s < 0, 1.78, .045); a = Vector(V3(*p)); d = Vector((n[0], -n[1], n[2])); rod(a - d * .004, a + d * .115, [(24, 0), (24, .06), (13, .10), (12, .55), (9, .8), (3, 1), (0, 1)], 'probe', 24, 'aoa')
        for x, st in ((.055, 2.42), (.145, 2.47)):                                                                        # bird slicer antennas
            z = F.ring(st)[np.argmin(np.abs(F.ring(st)[:F.M0, 0] - x))][1]; grid('slicer', [[(s * x + dx * (1 - .5 * h), st + e + h * .045, z - .012 + h * .088) for dx, e in ((0, -.045), (.0035, -.01), (.0035, .035), (0, .055 - .05 * h), (-.0035, .035), (-.0035, -.01))] for h in (0, .5, 1)], 's_rail', cyc=True, sharp=30)
        q, n = surf(s < 0, 11.0, 0); lz = -.92; x = float(F.DI(5.0)[0]); lathe_at(('x', s * (x + .012), 5.55, -.86), [(0, .09), (.012, .075), (.020, .03), (.020, -.03), (.010, -.07), (0, -.08)], 'navred' if s < 0 else 'navgreen', 20, 'navlight'); lathe_at(('x', s * 4.645, 11.0, 0), [(0, .07), (.010, .055), (.016, .02), (.016, -.03), (0, -.05)], 'navred' if s < 0 else 'navgreen', 20, 'navlight')
    blade = lambda x, s, z, h, c, up=1, sw=.6: grid('antenna', [[(x + dx * (1 - .4 * k), s + e * c * (1 - .45 * k) + k * h * sw, z + up * k * h) for dx, e in ((0, -.5), (.007, -.2), (.007, .2), (0, .5), (-.007, .2), (-.007, -.2))] for k in (0, .4, .8, 1)] + [[(x, s + h * sw + e * c * .3, z + up * h * 1.02) for e in (-.5, -.2, .2, .5, .2, -.2)]], 's_plain', cyc=True, sharp=30)
    blade(0, 7.95, .775, .17, .26); blade(0, 5.35, -1.215, .16, .24, -1); blade(0, 9.35, -.99, .13, .20, -1); blade(0, 2.15, -.555, .10, .16, -1)


def gun():
    """20 mm gun with six barrels behind the small hatch on the left shoulder"""
    a = lambda s, c: K.where(s, c, 'C')[1]; hs = (5.36, 5.98); hc = (.215, .345); p, n = surf(True, 5.66, a(5.66, .28)); ax = p - n * .052; r0 = .033; CUR[0] = 'Gun'
    e = bpy.data.objects.new('gun_spin', None); kit.coll(CUR[0]).objects.link(e); e.location = V3(ax[0], 5.62, ax[2]); base = set(bpy.data.objects)
    for k in range(6): t = k / 6 * TAU; lathe_at(('x', ax[0] + r0 * math.cos(t), 5.62, ax[2] + r0 * math.sin(t)), [(.0101, -.06), (.0101, .0), (.0145, .002), (.0150, -.004), (.0150, -.05), (.0132, -.056), (.0138, -.55), (.0165, -.60), (.0165, -1.4)], 'gunsteel', 24, 'barrel'); lathe_at(('x', ax[0] + r0 * math.cos(t), 5.62, ax[2] + r0 * math.sin(t)), [(.0101, -.05), (0, -.055)], 'black', 16, 'bore')
    for d in (.10, .46): lathe_at(('x', ax[0], 5.62 + d, ax[2]), [(.010, .012), (.051, .012), (.053, .008), (.053, -.012), (.051, -.016), (.010, -.016)], 'gunsteel', 40, 'clamp')
    for o in set(bpy.data.objects) - base: o.parent = e; o.matrix_parent_inverse = e.matrix_world.inverted() if 0 else Matrix.Translation(-Vector(e.location))
    # the trough: a dark tray under the hole of the skin
    G = []
    for s in np.linspace(hs[0] - .03, hs[1] + .03, 26):
        g = []; dpt = .125 * (1 - abs((s - (hs[0] + hs[1]) / 2 - .03) / ((hs[1] - hs[0]) / 2 + .06)) ** 3.5)
        for u in np.linspace(-1, 1, 15): q, m = surf(True, s, a(s, sum(hc) / 2 + u * (hc[1] - hc[0]) * .60)); g.append(q - n * (.002 + max(dpt, 0) * math.sqrt(max(0, 1 - u * u)) ** .8))
        G.append(g)
    grid('gun_tray', G, 'sootsteel', sharp=60); [grid('gun_slot', [[q - n * .0 + np.array([0, d, 0]) for q in r] for r, d in zip((G[i], G[i]), (0, .008))], 'gunsteel') for i in (18, 20, 22)]
    CUR[0] = 'GunHatch'; hinge = [surf(True, s, a(s, hc[1]))[0] for s in hs]; o = patch('gun_hatch', True, [(hs[0], a(hs[0], hc[0])), (hs[1], a(hs[1], hc[0])), (hs[1], a(hs[1], hc[1])), (hs[0], a(hs[0], hc[1]))], 26, 9, .0012, 's_hatch', solid=.004); h0, h1 = Vector(V3(*hinge[0])), Vector(V3(*hinge[1])); o['hinge0'] = list(h0); o['hinge1'] = list(h1); o['muzzle'] = list(V3(ax[0], 5.60, ax[2])); CUR[0] = 'Jet'; return o


def open_hatch(o, deg):
    h0, h1 = Vector(o['hinge0']), Vector(o['hinge1']); o.matrix_world = Matrix.Translation(h0) @ Matrix.Rotation(-math.radians(deg), 4, (h1 - h0).normalized()) @ Matrix.Translation(-h0)


def gun_mask(path):
    """the hole of the gun hatch in the left body picture"""
    import cv2
    k = K.Skin('x', *K.BODY, to=lambda s, q, c: K.where(s, q, c)); m = np.full((k.h, k.w), 255, np.uint8); q = k.round_poly([(5.37, .222, 'C'), (5.97, .222, 'C'), (5.97, .338, 'C'), (5.37, .338, 'C')], .05); cv2.fillPoly(m, [k.P(k.fine(q + [q[0]]))], 0, cv2.LINE_AA, 4); cv2.imwrite(path + '/body_l_a.png', m); cv2.imwrite(path + '/body_l_b.png', cv2.erode(255 - m, np.ones((3, 3), np.uint8)))


def materials():
    skin('body_r'); skin('body_l', alpha='a'); skin('body_l', alpha='b', to='s_hatch'); [skin(n) for n in ('duct', 'wing_tl', 'wing_tr', 'wing_bl', 'wing_br', 'fin_l', 'fin_r', 'stab', 'vent')]
    P = lambda n, c, r=.5, m=.2, **k: paint(n, c, r, float(m), bump=.05, grain=700, **k)
    P('s_frame', '#85898f', .40, wear=.25, dust=.05); P('s_lip', '#aaabab', .40, wear=.35, wearcol='#c4c3be'); P('s_plain', '#888b91', .42); P('s_rail', '#909396', .42, wear=.3); P('s_cap', '#63666b', .42); P('s_finbase', '#767a82', .42); P('s_hotgrey', '#706f6e', .42, wear=.3, scr=.2); P('inside', '#1a1b1c', .8, 0); P('velvet', '#0e0f10', .9, 0); P('dark', '#232426', .5, .1); P('black', '#070707', .7, 0); P('ductwhite', '#a9adb0', .45, .0); P('steelish', '#6c7074', .35, .8); P('hotdark', '#1f1f20', .6, .3); P('probe', '#8d9194', .35, .5)
    P('hotring', '#4c4b4a', .42, .75, wear=.3); P('nozgap', '#1b1a1a', .5, .6); P('petal', '#6a6764', .40, .8, wear=.35, scr=.4, var=.35, dust=.15); P('nozin', '#8a857c', .55, .25, var=.4); P('nozback', '#1c1b1a', .7, 0); P('flameholder', '#4a4744', .5, .6); P('gunsteel', '#4b4d50', .32, .85, wear=.4); P('sootsteel', '#2a2a2b', .55, .6, var=.3)
    glass('smoke', (.80, .84, .83, 1), .0, .040); flat('navred', '#7a1410', .12); flat('navgreen', '#0f5a2c', .12); flat('lens', '#c9ccc8', .1)


def pilot():
    """a pilot with helmet, dark visor, mask, vest and gloves; hands on the throttle and on the stick"""
    CUR[0] = 'Pilot'; E = Vector((0, F.Y0 - F.EYE_S, F.EYE_Z)); P = lambda x, y, z: E + Vector((x, y, z)); paint('suit', '#5d6656', .85, 0., bump=.5, grain=500, var=.2); paint('vest', '#454c42', .8, 0., bump=.5, grain=400); paint('helmet', '#8c9093', .35, .05, bump=.02, wear=.1); paint('rubbermask', '#1c1e1f', .55, 0., bump=.1); flat('visor', '#0c0d10', .04, .3); paint('strap', '#33382f', .8, 0., bump=.6); paint('glove', '#4e5447', .8, 0., bump=.5)
    def blob(name, rows, mat, n=36, sharp=60):
        """ovals: (centre x, y, z, half width, half depth, tilt of the oval forward in degrees, squareness)"""
        G = []
        for x, y, z, w, d, t, e in rows: c, q = math.cos(math.radians(t)), math.sin(math.radians(t)); G.append([tuple((lambda v: (v.x, F.Y0 - v.y, v.z))(P(x + w * math.copysign(abs(math.cos(a)) ** (2 / e), math.cos(a)), y + d * math.copysign(abs(math.sin(a)) ** (2 / e), math.sin(a)) * c, z + d * math.copysign(abs(math.sin(a)) ** (2 / e), math.sin(a)) * q))) for a in np.linspace(0, TAU, n, endpoint=False)])
        o = grid(name, G, mat, cyc=True, sharp=sharp); return o
    R = lambda a, f, c, r: [(c[0], c[1] + f[1] * 0, c[2] + r[2] * math.sin(t), r[0] * math.cos(t), r[1] * math.cos(t), 0, 2.15) for t in np.linspace(-a, math.pi / 2 - .01, 22)]
    blob('helmet', R(1.02, (0, 0, 0), (0, -.055, .035), (.122, .150, .142)), 'helmet'); G = []                                  # helmet, then visor in front
    for v in np.linspace(-.30, .66, 14): G.append([tuple((lambda q: (q.x, F.Y0 - q.y, q.z))(P(.1265 * math.sin(u) * math.cos(v) ** .8, -.055 + .1575 * math.cos(u) * math.cos(v) ** .8, .035 + .148 * math.sin(v)))) for u in np.linspace(-1.32, 1.32, 30)])
    grid('visor', G, 'visor', solid=.004); blob('visor_house', [(0, -.050, .035 + .150 * math.sin(v), .1295 * math.cos(v), .160 * math.cos(v), 0, 2.15) for v in np.linspace(.66, 1.0, 5)], 'helmet')
    rod(P(0, .075, -.055), P(0, .150, -.095), [(48, 0), (46, .3), (36, .65), (30, .9), (22, 1), (0, 1)], 'rubbermask', 28); [rod(P(s * .03, .088, -.075), P(s * .118, .0, -.03), [(9, 0), (9, 1)], 'strap', 12) for s in (-1, 1)]; [rod(P(s * .112, -.03, -.01), P(s * .130, -.03, -.01), [(34, 0), (32, .7), (24, 1), (0, 1)], 'helmet', 28) for s in (-1, 1)]; tube([P(0, .135, -.11), P(-.02, .15, -.20), P(-.09, .10, -.30), P(-.16, .02, -.42), P(-.20, -.06, -.50)], 15, 'rubbermask')
    blob('neck', [(0, -.075, -.17, .066, .066, 0, 2), (0, -.06, -.06, .062, .062, 0, 2)], 'suit'); T = [(-.62, .165, .115, -.08), (-.52, .160, .120, -.115), (-.40, .165, .125, -.155), (-.30, .185, .125, -.17), (-.20, .205, .112, -.165), (-.145, .165, .090, -.135), (-.115, .100, .078, -.105), (-.10, .080, .070, -.09)]
    blob('torso', [(0, y + .0, z, w, d, -22, 2.6) for z, w, d, y in T], 'suit'); blob('vest', [(0, y + .012, z, w * .96, d * 1.12, -22, 2.8) for z, w, d, y in T[1:5]], 'vest'); [blob('pocket', [(s * .075, -.035 + (-.50 + .07 * k - -.50) * -.33, -.50 + .07 * k, .045 * m, .026 * m, -20, 5) for k, m in ((0, .8), (.1, 1), (.9, 1), (1, .8))], 'vest') for s in (-1, 1)]
    [tube([P(s * .115, -.245, -.135), P(s * .105, -.150, -.125), P(s * .085, -.055, -.21), P(s * .075, -.015, -.36), P(s * .09, .02, -.50)], 15, 'strap') for s in (-1, 1)]; rod(P(-.05, -.02, -.33), P(.05, -.02, -.33), [(13, 0), (13, 1), (0, 1)], 'gunsteel', 14)
    J_ = {-1: ((-.20, -.15, -.205), (-.285, -.03, -.44), (-.235, .185, -.415)), 1: ((.20, -.15, -.205), (.300, -.06, -.40), (.245, .115, -.385))}
    for s, (a, b, c) in J_.items():
        a, b, c = P(*a), P(*b), P(*c); rod(a, b, [(0, -.12), (52, -.06), (62, .12), (55, .5), (47, .9), (44, 1.05), (0, 1.15)], 'suit', 24, 'arm', 60); rod(b, c, [(0, -.14), (42, -.05), (47, .2), (41, .6), (34, .92), (0, .95)], 'suit', 24, 'arm', 60); d = (c - b).normalized(); rod(c - d * .03, c + d * .085, [(36, 0), (37, .25), (43, .5), (44, .78), (34, .97), (0, 1.02)], 'glove', 24, 'hand', 60); [rod(c + d * (.035 + .018 * k) + Vector((0, 0, .038)), c + d * (.045 + .018 * k) + Vector((-s * .055, .012, -.01)), [(0, -.1), (11, 0), (11, .7), (8, 1), (0, 1.08)], 'glove', 12, 'finger', 60) for k in range(3)]
        h, k, f = P(s * .085, -.06, -.60), P(s * .135, .36, -.545), P(s * .125, .72, -.74); rod(h, k, [(0, -.08), (82, 0), (84, .25), (72, .7), (62, 1.), (40, 1.1), (0, 1.14)], 'suit', 28, 'leg', 60); rod(k, f, [(0, -.12), (56, -.02), (60, .25), (50, .7), (44, 1), (0, 1.04)], 'suit', 28, 'leg', 60); rod(f + Vector((0, -.03, -.03)), f + Vector((0, .10, .07)), [(48, 0), (52, .3), (50, .8), (30, 1.05), (0, 1.1)], 'rubbermask', 24, 'boot', 60); q = h.lerp(k, .62); rod(q + Vector((-.045, 0, .066)), q + Vector((.045, 0, .066)), [(0, 0), (8, .02), (8, .98), (0, 1)], 'strap', 10)
    CUR[0] = 'Jet'


def cockpit(path):
    """puts the finished cockpit into the jet"""
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(path, link=False) as (a, b): b.objects = [n for n in a.objects if not n.startswith(('sun', 'eye'))]
    c = bpy.data.collections.new('Cockpit'); bpy.context.scene.collection.children.link(c); t = Matrix.Translation((0, F.Y0 - F.EYE_S, F.EYE_Z)); w = {}
    for o in b.objects: c.objects.link(o)
    bpy.context.view_layer.update()
    for o in b.objects:
        o.matrix_world = t @ o.matrix_world
        if o.name.startswith(('rail', 'inwall')) and o.type == 'MESH':
            m = o.matrix_world; q = m.inverted()
            for v in o.data.vertices:
                p = m @ v.co
                if p.y > F.Y0 - 4.2: s = min(F.Y0 - p.y, 3.95); k = (F.CI(3.95)[0] - .012) / .427; v.co = q @ Vector((p.x * k, F.Y0 - 3.95, p.z))


def build(skins, cock=None):
    SK[0] = skins; gun_mask(skins); CUR[0] = 'Jet'; materials(); fuselage(); intake(); canopy(); wings(); tails(); nozzle(); small(); h = gun(); cock and cockpit(cock); return h


def all_(skins, sky, cock=None, hatch=0., **st):
    """jet + pilot + weapons + light"""
    import cockpit as CK, weapons as W
    h = build(skins, cock); cock and pilot(); open_hatch(h, hatch); w = W.build(); CK.stage(sky, **{'el': 48, 'az': 230, 'power': 3.0, **st}); return h, w


if __name__ == '__main__':
    sys.modules['jet'] = sys.modules['__main__']; out = os.path.abspath(sys.argv[1]); all_(os.path.abspath(sys.argv[2]), sys.argv[3], os.path.abspath(sys.argv[4]) if len(sys.argv) > 4 else None, float(os.environ.get('HATCH', 0))); bpy.ops.wm.save_as_mainfile(filepath=out); print('objects', len(bpy.data.objects))
