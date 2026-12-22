"""Nismo-style front bumper with its ducts, intercooler, grille, headlamps, carbon splitter."""
from body import *
from shapely.geometry import Polygon as Pg


def inner(rim, target_pts, normal_dir):
    return target_pts


def match(loop3, tgt2, x_of, view='F'):
    """map every rim point to the nearest fraction round a target outline (y,z) at depth x_of"""
    q = loop3[:, [1, 2]] if view == 'F' else loop3[:, [0, 2]]
    c = q.mean(0)
    t = np.asarray(tgt2, float)
    td = dense(t, .002, closed=True)
    tc = td.mean(0)
    # scale both to unit boxes, match by angle
    s1 = np.ptp(q, 0) / 2
    s2 = np.ptp(td, 0) / 2
    m1 = (q.max(0) + q.min(0)) / 2
    m2 = (td.max(0) + td.min(0)) / 2
    a1 = np.arctan2((q[:, 1] - m1[1]) / s1[1], (q[:, 0] - m1[0]) / s1[0])
    a2 = np.arctan2((td[:, 1] - m2[1]) / s2[1], (td[:, 0] - m2[0]) / s2[0])
    o = np.argsort(a2)
    a2, td = a2[o], td[o]
    a2 = np.r_[a2 - 2 * np.pi, a2, a2 + 2 * np.pi]
    td = np.vstack([td] * 3)
    y = np.interp(a1, a2, td[:, 0])
    z = np.interp(a1, a2, td[:, 1])
    return np.stack([np.full(len(y), x_of) if np.isscalar(x_of) else x_of(y, z), y, z], 1)


def grid_mesh(name, outline_yz, xf, pitch=.0085, wire=.0011, mat=None, dirn=None, c='Body', mirror=True, shearz=.62):
    """expanded-metal mesh: two families of crossing wires clipped to an outline"""
    from shapely.geometry import LineString as LS
    pg = Pg(outline_yz)
    x0, z0, x1, z1 = pg.bounds
    V, F_ = [], []
    for sgn in (1, -1):
        for k in np.arange(x0 - (z1 - z0) * 2, x1 + (z1 - z0) * 2, pitch):
            a = (k, z0 - .002)
            b = (k + sgn * (z1 - z0 + .004) / shearz, z1 + .002)
            g = LS([a, b]).intersection(pg)
            for s in getattr(g, 'geoms', [g]):
                if s.is_empty or s.length < .002:
                    continue
                p = np.array(s.coords)
                n = max(2, int(s.length / .03) + 1)
                q = p[0] + (p[-1] - p[0]) * np.linspace(0, 1, n)[:, None]
                P = np.stack([xf(q[:, 0], q[:, 1]) + sgn * wire * .5, q[:, 0], q[:, 1]], 1)
                T, U, W = frames(P, (1, 0, 0))
                b0 = len(V)
                for i in range(n):
                    for an in (45, 135, 225, 315):
                        r = math.radians(an)
                        V.append(P[i] + wire * (math.cos(r) * U[i] + math.sin(r) * W[i] * 1.2))
                for i in range(n - 1):
                    for j in range(4):
                        m = (j + 1) % 4
                        F_.append([b0 + i * 4 + j, b0 + i * 4 + m, b0 + i * 4 + 4 + m, b0 + i * 4 + 4 + j])
    V = np.array(V)
    if dirn is not None:
        V = dirn(V)
    mesh(name + ('_R' if mirror else ''), V, F_, mat or M.mesh, c, smooth=False)
    if mirror:
        mesh(name + '_L', V * [1, -1, 1], [f[::-1] for f in F_], mat or M.mesh, c, smooth=False)


def build_front(L):
    P = M.paint
    hl_in = snap('F', spline([(.395, .692), (.398, .680), (.393, .640), (.386, .603), (.390, .592), (.402, .588)], .004))
    hl_bot = snap('F', spline([(.402, .588), (.478, .589), (.626, .5925), (.744, .595), (.790, .5965)], .005))
    hb2 = snap('S', spline([(-.590, .5965), (-.572, .597), (-.560, .598)], .004))
    seam = snap('S', dense([(-.560, .598), (-.245, .596)], .005))
    ax, az, ar = S.ARCH_F
    a0 = math.degrees(math.atan2(.596 - az, -.245 - ax))
    arch = snap('S', arc(ax, az, ar, a0, 186, 50))
    arch2 = snap('S', spline([arch[-1][[0, 2]], (-.338, .24), (-.328, .150)], .005))
    n = 90
    pr, _ = plan_ring(.150, -.328, n=n)
    bot = pr[::-1]
    # centre openings
    cz0, cz1 = .272, .456
    op = np.array([(0, cz0), (.318, cz0 + .003), (.338, cz0 + .024), (.334, .376), (.312, .444), (.296, cz1), (0, cz1)])
    opn = fillet(op, [0, .0, .02, .10, .02, .012, 0])
    go = np.array([(0, .564), (.312, .564), (.327, .574), (.336, .620), (.350, .672), (.342, .680), (0, .684)])
    gon = fillet(go, [0, .008, .012, .06, .010, .010, 0])
    centre_up = lambda a, b: snap('F', dense([(0, a), (0, b)], .005))
    loop = J(L['nose_top'], hl_in, hl_bot, hb2, seam, arch, arch2, bot, centre_up(.150, cz0), snap('F', dense(opn, .005)),
             centre_up(cz1, .564), snap('F', dense(gon, .005)), centre_up(.684, .708))
    loop[np.abs(loop[:, 1]) < 2e-3, 1] = 0
    H = {
        'ind': snap('F', dense(fillet([(.624, .438), (.722, .435), (.722, .503), (.624, .505)], .010), .004, True)),
        'duct': snap('F', dense(fillet([(.484, .439), (.602, .436), (.602, .505), (.484, .506)], .012), .004, True)),
        'low': snap('F', dense(fillet([(.398, .277), (.722, .272), (.727, .318), (.716, .381), (.500, .387), (.470, .372)], [.018, .016, .03, .016, .016, .05]), .004, True)),
        'slot': snap('F', dense(fillet([(.375, .190), (.722, .193), (.733, .243), (.420, .240)], [.010, .008, .008, .02]), .004, True)),
        'vent': snap('S', dense(fillet([(-.338, .274), (-.512, .278), (-.486, .425), (-.440, .490), (-.318, .492)], [.014, .016, .06, .03, .014]), .004, True)),
    }
    keys = list(H)
    ob, info = panel('FrontBumper', loop, D_NOSE, .0065, holes=[H[k] for k in keys], mat=P, gap=.003, roll=.004, flange=.004, mirror='join', edge_h=.005,
                     lines=[plan_ring(z, -.31, n=260)[0] for z in (.2445, .2475, .3905, .3930, .3965, .5345, .5385, .5425)])
    rims = info['rims']
    hole = {k: rims[i + 1] for i, k in enumerate(keys)}

    # --- indicator lamp
    b, nn, O, _ = hole['ind']
    fr = b - nn * .010
    back = match(b, fillet([(.630, .441), (.716, .439), (.716, .499), (.630, .501)], .008), -.70)
    back[:, 0] = b[:, 0] + .040
    wall('IndicatorBowl', [b, b - nn * .004, back], simple('lamp white', (.90, .90, .91), .30), cap=True, smooth=False)
    # fluted clear lens
    q = b - nn * .004 - O * .0015
    ys = np.linspace(q[:, 1].min(), q[:, 1].max(), 60)
    lens_fn = lambda p: S.F(p + S.normal(p) * 0)
    lo, _ = panel('IndicatorLens', snap('F', dense(fillet([(.6265, .4405), (.7195, .4375), (.7195, .5005), (.6265, .5025)], .009), .004, True)), D_NOSE, .006,
                  mat=M.lens, gap=0, roll=.0015, flange=0, offset=-.004)
    for i in range(22):
        y = .632 + i * .0040
        P0 = snap('F', dense([(y, .443), (y, .498)], .012))
        N0 = S.normal(P0)
        for s, nm in ((1, 'R'), (-1, 'L')):
            tube(f'IndFlute_{nm}{i}', (P0 - N0 * .0075) * [1, s, 1], .0017, M.lens, 'Lights', 8, .012, smooth_path=False, caps=False)
    for s, nm in ((1, 'R'), (-1, 'L')):
        ob = lathe('IndicatorBulb_' + nm, [(0, -.012), (.006, -.010), (.008, 0), (.008, .010)], M.amberlens, 'Lights', 24, 'x', loc=(-.725, .672 * s, .470))

    # --- brake duct beside it
    b, nn, O, _ = hole['duct']
    t = match(b, fillet([(.520, .446), (.594, .444), (.594, .496), (.520, .497)], .010), -.70)
    mid = b * .5 + t * .5 + [-.010, 0, 0]
    wall('UpperDuct', [b, b - nn * .004, mid, t], M.ductpaint, cap=True, capmat=M.dark, smooth=True)

    # --- lower oil-cooler duct with its painted scoop and mesh
    b, nn, O, _ = hole['low']
    tg = fillet([(.500, .312), (.690, .310), (.690, .374), (.505, .378)], .012)
    xt = lambda y, z: -.752 + .30 * np.clip(y - .50, 0, .3)
    t = match(b, tg, xt)
    m1 = b * .55 + t * .45 + [-.006, 0, 0]
    wall('LowerDuct', [b, b - nn * .004, m1, t], M.ductpaint)
    wall('LowerDuctBack', [t, t + [.09, 0, 0]], M.dark, cap=True)
    grid_mesh('LowerDuctMesh', tg, lambda y, z: xt(y, z) + .010, .0095, .0012)
    for s in (1, -1):
        lathe('DuctBolt', [(0, -.004), (.005, -.004), (.006, 0)], M.steel, 'Body', 6, 'x', loc=(-.742, .585 * s, .368))

    # --- slot in the bottom lip, one vertical strut
    b, nn, O, _ = hole['slot']
    tg = fillet([(.440, .198), (.700, .200), (.704, .234), (.450, .232)], .008)
    t = match(b, tg, lambda y, z: -.752 + .45 * np.clip(y - .5, 0, .3))
    wall('LipSlot', [b, b - nn * .004, b * .5 + t * .5 + [-.004, 0, 0], t], M.ductpaint)
    wall('LipSlotBack', [t, t + [.06, 0, 0]], M.dark, cap=True)
    p = snap('F', [(.592, .215)])[0]
    for s in (1, -1):
        box('LipStrut', (.050, .010, .056), p * [1, s, 1] + [.036, 0, .001], P, 'Body', .003, rot=(0, 0, .3 * s))

    # --- corner vent behind the arch
    b, nn, O, _ = hole['vent']
    tg = fillet([(-.402, .284), (-.500, .284), (-.476, .415), (-.432, .474), (-.352, .476), (-.376, .400)], [.010, .010, .05, .02, .010, .06])
    t = match(b, tg, 0, 'S')
    t = np.stack([t[:, 1], np.interp(t[:, 1], [-.51, -.33], [.795, .832]), t[:, 2]], 1)
    wall('CornerVent', [b, b - nn * .003, b * .5 + t * .5 + [0, .004, 0], t], M.ductpaint)
    wall('CornerVentBack', [t, t - [0, .05, 0]], M.dark, cap=True)
    grid_mesh('CornerVentMesh', tg, lambda u, z: 0 * u, .0080, .0011, dirn=lambda V: np.stack([V[:, 1], np.interp(V[:, 1], [-.51, -.33], [.792, .829]) + V[:, 0], V[:, 2]], 1))

    # --- central opening: painted return and dark tunnel
    def full(pts):
        r = np.asarray(pts, float)
        r = r[r[:, 0] >= 0]
        return np.vstack([r, (r * [-1, 1])[::-1]])
    o3 = snap('F', dense(fillet(op, [0, 0, .02, .10, .02, .012, 0]), .005))
    o3f = np.vstack([o3, (o3 * [1, -1, 1])[::-1][1:-1]])
    nn = S.normal(o3f)
    xb = np.maximum(-.790, o3f[:, 0] + .030)      # painted return is at least 30 mm deep, also where the nose curves back
    wall('CentreDuct', [o3f + 0 * nn, o3f - nn * .004, np.c_[xb, o3f[:, 1] + np.sign(o3f[:, 1]) * .004, o3f[:, 2]]], M.ductpaint, mirror=False, smooth=40)
    wall('CentreTunnel', [np.c_[xb, o3f[:, 1:]], o3f * [0, 1.02, 1.03] + [-.62, 0, -.01]], M.dark, mirror=False, cap=True)

    # --- upper grille
    g3 = snap('F', dense(gon, .005))
    g3f = np.vstack([g3, (g3 * [1, -1, 1])[::-1][1:-1]])
    nn = S.normal(g3f)
    tg = fillet([(-.284, .584), (.284, .584), (.291, .664), (-.291, .664)], .006)
    t = match(g3f, tg, -.752)
    wall('GrilleSurround', [g3f, g3f - nn * .004, g3f * .4 + t * .6 + [-.006, 0, 0], t], P, mirror=False)
    wall('GrilleBack', [t, t + [.05, 0, 0]], M.dark, mirror=False, cap=True)
    grid_mesh('GrilleMesh', tg, lambda y, z: -.746 + 0 * y, .0078, .0011, mirror=False)
    return hole


def intercooler():
    """bar-and-plate core with TURBONETICS lettering, end tanks behind the duct"""
    x, w, z0, z1 = -.775, .315, .268, .462
    box('IC_core', (.060, 2 * w, z1 - z0), (x + .036, 0, (z0 + z1) / 2), M.mesh, 'Front', 0)
    n = 11
    p = (z1 - z0) / n
    for i in range(n + 1):
        box(f'IC_bar{i}', (.064, 2 * w, .0072), (x + .034, 0, z0 + i * p), M.ic, 'Front', .0028)
    # turbulator fins between the bars
    V, F_ = [], []
    ys = np.arange(-w, w, .0042)
    for i in range(n):
        za, zb = z0 + i * p + .0036, z0 + (i + 1) * p - .0036
        b0 = len(V)
        for k, y in enumerate(ys):
            V += [(x + .0035, y, za if k % 2 else zb), (x + .055, y, za if k % 2 else zb)]
        for k in range(len(ys) - 1):
            F_.append([b0 + 2 * k, b0 + 2 * k + 1, b0 + 2 * k + 3, b0 + 2 * k + 2])
    mesh('IC_fins', V, F_, M.ic, 'Front', smooth=False)
    for s in (1, -1):
        rings = []
        for t in np.linspace(0, 1, 8):
            hh = (z1 - z0) / 2 * (1 - .45 * t ** 2)
            dd = .034 * (1 - .2 * t)
            r = fillet([(-dd, -hh), (dd, -hh), (dd, hh), (-dd, hh)], .016)
            rings.append(np.stack([x + .036 + r[:, 0], np.full(len(r), s * (w + .085 * t)), (z0 + z1) / 2 + r[:, 1]], 1))
        loft('IC_tank', rings, M.cast, 'Front', smooth=50)
        tube('IC_pipe', [(x + .036, s * (w + .08), .365), (x + .06, s * (w + .15), .37), (x + .16, s * (w + .19), .40), (x + .27, s * (w + .19), .46)], .032, M.ic, 'Front', 24, .012)
    T = place((x + .0005, -.012, .366), (0, -1, 0), (0, 0, 1))
    text('IC_logo', 'TURBONETICS', .062, .0006, M.blackgloss, T, 'Front', 'Inter-BlackItalic.otf', shear=.12, sx=.86, spacing=.94)
    star = []
    for k in range(8):
        r = (.040 if k % 4 == 0 else .024) if k % 2 == 0 else .0065
        a = k * math.pi / 4
        star.append((r * math.sin(a) * (.75 if k % 4 else 1), r * math.cos(a)))
    prism('IC_star', star, .0006, M.blackgloss, 'Front', place((x + .0005, .198, .392), (0, -1, 0), (.0, .15, 1)), bev=0)
    # blue plinth for the number plate
    pl = fillet([(-.165, -.030), (-.125, -.052), (.125, -.052), (.165, -.030), (.165, .030), (-.165, .030)], .010)
    c = S.raycast(np.array([[-1.4, 0, .492]]), (1, 0, 0), 2)[0][0]
    prism('PlatePlinth', pl, .010, M.paint, 'Body', place(c + [-.001, -.02, -.012], (0, -1, 0), (0, 0, 1)), .003, seg=3)
    for y in (-.11, .11):
        lathe('PlinthBolt', [(0, -.006), (.005, -.005), (.0065, 0)], M.chrome, 'Body', 16, 'x', loc=c + [-.010, -.02 + y, -.034])


def gtr_badge(loc, xdir, ydir, s=1.0, c='Trim', name='GTR'):
    """stacked GT over a red R"""
    o = np.asarray(loc, float)
    x = np.asarray(xdir, float) / np.linalg.norm(xdir)
    y = np.asarray(ydir, float) / np.linalg.norm(ydir)
    z = np.cross(x, y)
    for dep, dz, mat, mr, grow in ((.0016, 0, M.chrome, M.chrome, .0011), (.0008, .0022, M.blackgloss, M.badge_red, 0)):
        text(name + '_GT', 'GT', .040 * s, dep * s, mat if grow else M.steel, place(o + y * .0215 * s + z * dz * s, x, y), c, 'DejaVuSerif-Bold.ttf', bev=grow * s, sx=1.02, spacing=.92)
        text(name + '_R', 'R', .050 * s, dep * s, mr, place(o - y * .0165 * s + x * .004 * s + z * dz * s, x, y), c, 'DejaVuSerif-Bold.ttf', bev=grow * s, sx=1.30)


def headlamps():
    """xenon projector, high-beam bowl, clear indicator, dark bezel, moulded lens"""
    o = [(.395, .690), (.399, .678), (.394, .640), (.388, .604), (.392, .5945), (.404, .5905)]
    pts = np.vstack([
        snap('F', spline(o, .004)),
        snap('F', spline([(.404, .5905), (.478, .591), (.626, .5945), (.744, .5975), (.786, .5985)], .005))[1:],
        snap('S', spline([(-.592, .5985), (-.572, .5990), (-.560, .605), (-.551, .645), (-.548, .690), (-.556, .713), (-.578, .7285)], .004)),
        snap('T', spline([(-.578, .686), (-.639, .613), (-.695, .534), (-.735, .463), (-.7545, .397)], .005))])
    pts = resample(pts, .004)
    ob, info = panel('HeadlampLens', pts, (1, -.9, -.25), .007, mat=[M.lens, M.frit], gap=.002, roll=.003, flange=.006, c='Lights', band=(.0045, 1))
    b, nn, O, _ = info['rims'][0]
    # bowl: shrink inward and push back
    c = b.mean(0)
    ax_ = np.array([1, -.35, .02]) / np.linalg.norm([1, -.35, .02])
    r1 = b - nn * .010
    r2 = c + (b - c) * [.96, .955, .90] + ax_ * .040
    r3 = c + (b - c) * [.85, .93, .86] + ax_ * .105
    for r in (r2, r3):      # stay under the carbon panel behind the lamp
        r[:, 2] = np.minimum(r[:, 2], S.Zt(r[:, 0], np.abs(r[:, 1])) - .066)
    wall('HeadlampBowl', [r1, r2, r3], M.bezel, 'Lights', cap=True, capmat=M.bezel)
    for s, nm in ((1, 'R'), (-1, 'L')):
        fwd = np.array([-1, .10 * s, 0.0])

        def ring(name, y, z, prof, mat, x, seg=48, **k):
            ob = lathe(name + '_' + nm, prof, mat, 'Lights', seg, 'x', loc=(x, y * s, z), **k)
            return ob
        # inner: high beam reflector
        ring('HB_bowl', .455, .637, [(.006, .044), (.018, .038), (.030, .024), (.0385, .0), (.0405, -.004), (.0425, -.002), (.0425, .02)], M.reflector, -.712)
        ring('HB_bulb', .455, .637, [(0, -.010), (.0055, -.008), (.006, .035)], M.chrome, -.708, 20)
        # centre: xenon projector
        ring('LB_shroud', .567, .646, [(.0445, -.008), (.0425, -.010), (.040, .000), (.0365, .022), (.0365, .06)], M.reflector, -.655)
        ring('LB_lens', .567, .646, [(0, -.018), (.012, -.0165), (.024, -.011), (.033, -.002), (.036, .008), (.036, .02)], M.lens, -.640)
        ring('LB_glow', .567, .646, [(0, 0), (.031, 0)], emit('xenon', (.86, .93, 1.0), 130), -.628)
        ring('LB_ring', .567, .646, [(.036, .0), (.041, -.004), (.043, .004)], M.chrome, -.640)
        # outer: clear indicator
        ring('IN_bowl', .702, .652, [(.004, .040), (.018, .034), (.030, .018), (.0375, -.004), (.040, -.002), (.040, .02)], M.reflector, -.562)
        ring('IN_bulb', .702, .652, [(0, -.012), (.007, -.008), (.0085, .004), (.0085, .03)], M.lens, -.548, 20)
        li = bpy.data.lights.new('XenonBeam_' + nm, 'SPOT')
        li.energy, li.color, li.spot_size, li.spot_blend, li.shadow_soft_size = 24, (.88, .94, 1), math.radians(70), .7, .03
        lo = bpy.data.objects.new('XenonBeam_' + nm, li)
        coll('Lights').objects.link(lo)
        lo.location = (-.80, .565 * s, .640)
        lo.rotation_euler = (0, math.radians(86), 0)
        # light spilling inside the lamp so the bowls read bright when lit
        pl = bpy.data.lights.new('LampSpill_' + nm, 'POINT')
        pl.energy, pl.color, pl.shadow_soft_size = 1.5, (.90, .95, 1), .012
        po = bpy.data.objects.new('LampSpill_' + nm, pl)
        coll('Lights').objects.link(po)
        po.location = (-.668, .512 * s, .672)
        # divider wall between the lamps
        box('HL_div_' + nm, (.05, .006, .085), (-.665, .508 * s, .645), M.bezel, 'Lights', .002, rot=(0, 0, -.2 * s))
        box('HL_div2_' + nm, (.05, .006, .085), (-.610, .640 * s, .650), M.bezel, 'Lights', .002, rot=(0, 0, -.5 * s))


def splitter():
    """carbon under-lip following the bumper"""
    P, N_ = plan_ring(.165, -.328, n=150)
    prof = [(-.05, .150), (.004, .150), (.012, .1485), (.034, .1440), (.040, .1395), (.0395, .1355), (.034, .1330), (-.02, .1345), (-.09, .1345)]
    rings = []
    s = np.linspace(0, 1, len(P))
    for i in range(len(P)):
        grow = 1 - .35 * S.sstep(s[i], .86, 1)
        rings.append(np.array([P[i] * [1, 1, 0] + N_[i] * o * (grow if o > 0 else 1) + [0, 0, z + .006 * S.sstep(s[i], .5, 1)] for o, z in prof]))
    full = [r * [1, -1, 1] for r in rings[::-1]] + rings[1:]
    ob = loft('CarbonSplitter', full, M.carbon, 'Body', smooth=50)
    bevel(ob, .0012, 2, 50)
    for y in (-.32, -.11, .11, .32):
        i = np.argmin(np.abs(P[:, 1] - abs(y)))
        p = P[i] * [1, math.copysign(1, y), 1]
        lathe('SplitterBolt', [(0, .004), (.004, .004), (.0065, .002), (.0085, 0), (.010, 0)], M.chrome, 'Body', 20, 'z', loc=(p[0] - .020, p[1], .1485))
