"""Exterior panels, glass, lights, aero."""
import numpy as np, math, bpy
import shape as S
from lib import *
from materials import M, emit, simple

D_SIDE = (.0, -1, -.12)
D_WING = (.25, -1, -.95)
D_TOP = (.35, 0, -1)
D_NOSE = (1, -1, -.10)
D_MONO = (-.62, -.80, -1)
D_TAIL = (-1, -.75, -.10)


def J(*parts):
    """join 3-D polylines, dropping duplicate joints"""
    out = [np.asarray(parts[0], float)]
    for p in parts[1:]:
        p = np.asarray(p, float)
        if np.linalg.norm(p[0] - out[-1][-1]) < 2e-3:
            p = p[1:]
        out.append(p)
    r = np.vstack(out)
    if np.linalg.norm(r[0] - r[-1]) < 2e-3:
        r = r[:-1]
    return r


def line(view, pts, smooth=False, h=.005):
    p = spline(pts, h) if smooth else dense(pts, h)
    return snap(view, p)


# ---------------------------------------------------------------- shared shut lines
def shutlines():
    L = {}
    nose_top = [(0, .708), (.17, .7075), (.318, .702), (.395, .692)]
    L['nose_top'] = line('F', nose_top, True)
    L['hl_top'] = snap('T', spline([(-.755, .395), (-.735, .465), (-.695, .536), (-.639, .615), (-.575, .690)], .005))
    L['bonnet_side'] = snap('T', spline([(-.575, .690), (-.48, .674), (-.361, .661), (-.111, .650), (.201, .650), (.45, .651), (.628, .655)], .006))
    L['bonnet_rear'] = snap('T', spline([(.628, .655), (.585, .52), (.525, .30), (.500, .12), (.497, 0)], .006))
    L['door_front'] = line('S', [(.652, .912), (.612, .845), (.592, .77), (.584, .68), (.588, .55), (.602, .42), (.616, .345), (.640, .312), (.690, .303)], True)
    L['door_bottom'] = line('S', [(.690, .303), (1.62, .303)])
    L['door_rear'] = line('S', [(1.62, .303), (1.72, .318), (1.812, .385), (1.882, .50), (1.910, .64), (1.900, .76), (1.868, .85), (1.822, .908), (1.812, .924)], True)
    return L


BELT = [(.690, .908), (1.0, .911), (1.35, .915), (1.812, .924), (2.10, .933), (2.335, .941)]
DLO_TOP = [(2.335, .941), (2.352, .952), (2.335, .972), (2.260, 1.040), (2.150, 1.128), (2.03, 1.203), (1.93, 1.236), (1.80, 1.248),
           (1.60, 1.251), (1.40, 1.250), (1.27, 1.238), (1.185, 1.205), (1.07, 1.125), (.93, 1.030), (.80, .945), (.752, .911)]


def crease_rows(x0, x1):
    return [snap('S', dense([(x0, z), (x1, z)], .006)) for z in (.5095, .5110, .5125, .5140, .5155)]


def build_panels():
    L = shutlines()
    P = M.paint
    out = {}
    # --- bonnet
    loop = J(L['nose_top'], L['hl_top'], L['bonnet_side'], L['bonnet_rear'], snap('T', dense([(.497, 0), (-.757, 0)], .008)))
    loop[np.abs(loop[:, 1]) < 1e-6, 1] = 0
    out['bonnet'], _ = panel('Bonnet', loop, D_TOP, .010, mat=P, gap=.005, roll=.004, flange=.016, mirror='join')

    # --- front wing
    hl_out = snap('S', spline([(-.575, .7315), (-.553, .715), (-.545, .690), (-.548, .645), (-.560, .601)], .005))
    seam_f = snap('S', dense([(-.560, .599), (-.245, .597)], .005))
    ax, az, ar = S.ARCH_F
    a0 = math.degrees(math.atan2(.597 - az, -.245 - ax))
    af = snap('S', arc(ax, az, ar, a0, 0, 90))
    af2 = snap('S', spline([(ax + ar, az), (.386, .27), (.392, .205)], .005))
    wl = snap('S', dense([(.392, .205), (.392, .345)], .005)) if 0 else None
    bot = snap('S', dense([(ax + ar, .345), (.616, .345)], .005))
    dfr = L['door_front']
    k = np.argmin(np.abs(dfr[:, 2] - .345))
    base = snap('T', spline([(.628, .655), (.648, .690), (.655, .726)], .004))
    af_up = af[af[:, 2] >= .345]
    loop = J(L['bonnet_side'], base, np.vstack([base[-1], dfr[0]]), dfr[:k + 1], bot[::-1], af_up[::-1], seam_f[::-1], hl_out[::-1])
    mk = [snap('S', fillet([(.468, .686), (.532, .686), (.532, .716), (.468, .716)], .007))]
    out['wing'], wi = panel('FrontWing', loop, D_WING, .009, mat=P, gap=.004, holes=mk, lines=crease_rows(.38, .62))
    out['wing_marker'] = wi['rims'][1]

    # --- doors
    belt = snap('S', dense([(.690, .908), (1.0, .911), (1.35, .915), (1.812, .924)], .006))
    hd = fillet([(1.592, .776), (1.735, .772), (1.762, .800), (1.735, .826), (1.592, .826), (1.575, .800)], .016)
    loop = J(np.vstack([belt[0], dfr[0]])[:1], belt, L['door_rear'][::-1], L['door_bottom'][::-1], dfr[::-1])
    out['door'], di = panel('DoorSkin', loop, (0, -1, -.35), .009, mat=P, gap=.0045, c='Doors', holes=[snap('S', hd)], lines=crease_rows(.57, 1.90))
    out['door_hole'] = di['rims'][1]

    # --- roof + pillars + rear quarters + tail (one pressing)
    ss = np.array([(.655, .726), (.668, .700)])
    ws_side = [(.662, .706, .915), (.785, .668, 1.002), (.956, .612, 1.115), (1.075, .566, 1.193), (1.128, .530, 1.232)]
    ws_top = [(1.128, .530), (1.150, .488), (1.166, .38), (1.178, .20), (1.181, 0)]
    wsd = np.array(ws_side)[:, [1, 2]]
    A = snap('F', spline(wsd, .006), fn=S.GREEN)
    B = snap('T', spline(ws_top, .006), fn=S.GREEN)
    roofc = snap('T', dense([(1.181, 0), (2.135, 0)], .009), fn=S.GREEN)
    rs_top = [(2.135, 0), (2.142, .20), (2.168, .38), (2.205, .470), (2.250, .508)]
    rs_side = [(2.250, .508), (2.32, .527), (2.50, .556), (2.70, .580), (2.795, .590), (2.835, .584), (2.852, .560)]
    C = snap('T', spline(rs_top, .006))
    D = snap('T', spline(rs_side, .006))
    bl_side = [(2.852, .560), (2.858, .585), (2.88, .604), (3.0, .612), (3.3, .612), (3.50, .608), (3.548, .600)]
    E_ = snap('T', spline(bl_side, .006))
    # tail: down between boot lid and lamps
    t1 = snap('R', spline([(.600, .918), (.590, .896), (.560, .888), (.50, .888), (.415, .888), (.372, .876), (.356, .845), (.350, .76), (.346, .655)], .005))
    t2 = snap('R', dense([(.346, .655), (.346, .608)], .005))
    t3 = snap('R', spline([(.346, .608), (.55, .607), (.70, .603), (.765, .596)], .005))
    t4 = snap('S', spline([(3.545, .592), (3.44, .574), (3.303, .552), (3.19, .529), (3.05, .503), (2.96, .488)], .005))
    rx, rz, rr = S.ARCH_R
    a1 = math.degrees(math.atan2(.488 - rz, .31))
    ar_ = snap('S', arc(rx, rz, rr, a1, 180, 100))
    low = snap('S', dense([(rx - rr, .345), (1.757, .345)], .006))
    dr = L['door_rear']
    k2 = np.argmin(np.abs(dr[:, 2] - .345))
    ar_ = ar_[ar_[:, 2] >= .345]
    qb = snap('S', spline([(1.812, .924), (2.10, .933), (2.335, .941)], .006))
    dlo = snap('S', spline(DLO_TOP, .006))
    apil = snap('S', dense([(.752, .911), (.690, .908)], .005))
    loop = J(A, B, roofc, C, D, E_, t1, t2, t3, t4, ar_, low, dr[k2:], qb, dlo, apil, np.vstack([apil[-1], base[-1] + [.004, 0, 0]]))
    LAMPS = [(.615, .752, .083), (.452, .757, .067)]
    fuel = spline([(2.775, .853), (2.86, .860), (2.938, .857), (2.945, .835), (2.945, .812), (2.965, .785), (2.990, .755), (2.990, .725), (2.972, .706),
                   (2.90, .702), (2.835, .708), (2.828, .735), (2.822, .765), (2.785, .800), (2.765, .825)], .004, closed=True)
    lam = [snap('R', arc(y, z, r, 0, 354, 60)) for y, z, r in LAMPS]
    out['mono'], mi = panel('BodyShell', loop, D_MONO, .0095, mat=P, gap=.004, mirror='join', holes=lam, lines=crease_rows(1.87, 2.36))
    out['lamps'] = mi['rims'][1:]
    # fuel flap: a hairline groove laid over the pressing (right side only)
    fl = snap('S', fuel)
    fo, fi = panel('FuelFlap', fl, (-.2, -1, -.3), .008, mat=P, gap=0, roll=.0012, flange=0, mirror=False, offset=.0012)
    nn = S.normal(fl)
    wall('FuelGap', [fl + nn * .0006 + loop_dirs(fl, nn) * w for w in (-.0022, .0022)], M.dark, mirror=False)

    # --- boot lid
    bc = snap('T', dense([(3.60, 0), (2.905, 0)], .008))
    rb = snap('T', spline([(2.905, 0), (2.900, .2), (2.880, .42), (2.862, .52), (2.852, .560)], .006))
    tb = snap('R', dense([(.346, .655), (.330, .640), (0, .640)], .006))
    tc = snap('R', dense([(0, .640), (0, .935)], .006))
    k = np.argmin(np.abs(t1[:, 2] - .655))
    up = snap('T', dense([(3.61, 0), (2.905, 0)], .008))
    tc = tc[tc[:, 0] > 3.612]
    loop = J(rb, E_, t1[:k + 1], tb, tc, up)
    loop[np.abs(loop[:, 1]) < 1e-6, 1] = 0
    out['boot'], _ = panel('BootLid', loop, (-.8, -.25, -1), .0095, mat=P, gap=.004, mirror='join')
    # filler strip under the boot lid
    lp = snap('R', dense([(0, .634), (.352, .634), (.346, .608), (0, .608)], .006, closed=True))
    panel('TailStrip', lp, (-1, 0, -.1), .01, mat=P, gap=0, roll=.002, flange=.01, mirror='join', centre=True)

    # --- sills
    # the top edge steps down under the door, so the shut line runs all the way round it
    dfl, drl = L['door_front'], L['door_rear']
    top = J(snap('S', dense([(.40, .341), (.614, .341)], .006)), dfl[dfl[:, 2] < .339], L['door_bottom'], drl[drl[:, 2] < .339],
            snap('S', dense([(1.760, .341), (rx - rr + .010, .341)], .006)))
    s = J(top, snap('S', spline([(rx - rr + .010, .341), (2.315, .25), (2.300, .150)], .006)),
          snap('S', dense([(2.300, .150), (.415, .150)], .006)), snap('S', spline([(.415, .150), (.400, .22), (.388, .341)], .006)))
    panel('Sill', s, (0, -1, .1), .010, mat=P, gap=.003)
    out['L'] = L
    return out


def skirts():
    """Nismo side skirts: thin blade that kicks out towards the rear tyre"""
    xs = np.linspace(.395, 2.300, 90)
    rings = []
    for x in xs:
        t = (x - .395) / 1.905
        kick = .012 + .022 * S.sstep(t, .75, 1) + .010 * (1 - S.sstep(t, 0, .06))
        yb = float(S.Ys(np.array(x), np.array(.205)))
        top = .206 - .004 * t
        bot = .128 + .010 * S.sstep(t, .8, 1)
        ye = yb + kick + .012
        pr = np.array([(yb - .010, top + .002), (yb + .004, top), (ye - .006, top - .020), (ye, top - .032), (ye + .001, bot + .016), (ye - .004, bot + .003),
                       (ye - .012, bot), (yb - .06, bot + .004), (yb - .06, top - .01)])
        rings.append(np.c_[np.full(len(pr), x), pr])
    for s, n in ((1, 'R'), (-1, 'L')):
        ob = loft('SideSkirt_' + n, [r * [1, s, 1] for r in rings], M.paint, 'Body', smooth=50)
        bevel(ob, .003, 3, 40)


def plan_ring(z, x_end, off=0.0, n=160):
    """outline of the nose seen from above at height z, from the centre round to x_end on the right"""
    a = np.concatenate([np.linspace(0, 1, n)])
    # shoot rays from an inner point outwards-in
    ang = np.linspace(180, 92, n)
    c = np.array([x_end + .02, .0])
    pts = []
    d = np.stack([np.cos(np.radians(ang)), np.sin(np.radians(ang)), 0 * ang], 1)
    o = np.stack([c[0] + d[:, 0] * 1.6, c[1] + d[:, 1] * 1.6, np.full(n, z)], 1)
    P, h = S.raycast(o, -d, 1.6, step=.01)
    P[0, 1] = 0
    N_ = S.normal(P)
    N_[:, 2] = 0
    N_ /= np.linalg.norm(N_, axis=1, keepdims=True)
    return P + off * N_, N_
