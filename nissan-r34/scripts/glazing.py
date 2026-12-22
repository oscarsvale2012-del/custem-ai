"""Glass, seals, cowl, wipers, mirrors, handles, badges on the flanks."""
from body import *
from front import match
from rear import align


def glass(L):
    G = S.GREEN
    # windscreen
    ws_side = [(.706, .915), (.668, 1.002), (.612, 1.115), (.566, 1.193), (.530, 1.232)]
    A = snap('F', spline(ws_side, .006), fn=G)
    B = snap('T', spline([(1.128, .530), (1.150, .488), (1.166, .38), (1.178, .20), (1.181, 0)], .006), fn=G)
    cc = snap('T', dense([(1.181, 0), (.500, 0)], .008), fn=G)
    bt = snap('F', spline([(0, .9195), (.35, .917), (.60, .911), (.706, .905)], .006), fn=G)
    cc = cc[cc[:, 0] > bt[0][0]]
    loop = J(A, B, cc, bt)
    loop[np.abs(loop[:, 1]) < 1e-6, 1] = 0
    panel('Windscreen', loop, (.6, -.25, -1), .012, mat=[M.screen, M.frit], gap=.001, roll=.001, flange=.004, fn=G, offset=-.0045, mirror='join', c='Glass', band=(.030, 1))
    # rubber round the windscreen
    e = np.vstack([A, B])
    e = e - S.normal(e, fn=G) * .0025
    f = np.vstack([e, (e * [1, -1, 1])[::-1][1:]])
    tube('WindscreenSeal', f, .0052, M.rubber, 'Glass', 10, .01, smooth_path=False)
    # rear screen
    rs_top = [(2.135, 0), (2.142, .20), (2.168, .38), (2.205, .470), (2.250, .508)]
    rs_side = [(2.250, .508), (2.32, .527), (2.50, .556), (2.70, .580), (2.795, .590), (2.835, .584), (2.852, .560)]
    C, D = snap('T', spline(rs_top, .006)), snap('T', spline(rs_side, .006))
    rb = snap('T', spline([(2.905, 0), (2.900, .2), (2.880, .42), (2.862, .52), (2.852, .560)], .006))
    cc = snap('T', dense([(2.905, 0), (2.135, 0)], .008))
    loop = J(C, D, rb[::-1], cc)
    loop[np.abs(loop[:, 1]) < 1e-6, 1] = 0
    panel('RearScreen', loop, (-.6, -.25, -1), .012, mat=[M.tint, M.frit], gap=.001, roll=.001, flange=.004, offset=-.0045, mirror='join', c='Glass', band=(.030, 1))
    e = np.vstack([C, D, rb[::-1]])
    e = e - S.normal(e) * .0025
    f = np.vstack([e, (e * [1, -1, 1])[::-1][1:]])
    tube('RearScreenSeal', f, .0052, M.rubber, 'Glass', 10, .01, smooth_path=False)
    # heater lines
    for k in range(9):
        x = 2.30 + k * .058
        p = snap('T', dense([(x, -.44), (x + .01, 0), (x, .44)], .03))
        tube('HeaterLine', p - S.normal(p) * .0065, .0005, M.gold, 'Glass', 4, .04, smooth_path=False, caps=False)
    # side windows
    BE = [(.756, .911), (1.0, .9125), (1.35, .9165), (1.812, .9250), (2.10, .934), (2.335, .942)]
    top = snap('S', spline(DLO_TOP, .006))
    bs = spline(BE, .006)
    bot = snap('S', bs)
    xb = lambda z: np.interp(z, [.92, 1.25], [1.838, 1.716])
    xq = lambda z: np.interp(z, [.92, 1.25], [1.908, 1.790])
    tz, tx = top[:, 2], top[:, 0]
    td = top[tx < xb(tz)]
    tq = top[tx > xq(tz)]
    bd = bot[bot[:, 0] < 1.836]
    bq = bot[bot[:, 0] > 1.906]
    lb = snap('S', dense([(xb(.926), .926), (xb(1.249), 1.249)], .006))
    lq = snap('S', dense([(xq(.929), .929), (xq(1.247), 1.247)], .006))
    panel('DoorGlass', J(bd, lb, td), (0, -1, -.3), .012, mat=[M.sideglass], gap=.004, roll=.001, flange=.003, offset=-.007, c='Doors')
    panel('QuarterGlass', J(bq, tq, lq[::-1]), (0, -1, -.3), .012, mat=[M.tint, M.frit], gap=.003, roll=.001, flange=.003, offset=-.005, c='Glass', band=(.014, 1))
    # B-pillar trim
    bp = J(snap('S', dense([(xb(.926) + .003, .926), (xq(.929) - .002, .929)], .006)), lq, snap('S', dense([(xq(1.247) - .002, 1.247), (xb(1.249) + .003, 1.249)], .006)), lb[::-1])
    panel('BPillarTrim', bp, (0, -1, -.3), .010, mat=M.blackgloss, gap=.002, roll=.0015, flange=.006, offset=-.003, c='Glass')
    # seals: belt line and roof rail
    for s, nm in ((1, 'R'), (-1, 'L')):
        for q, r, m, cn in ((td, .0062, M.rubber, 'Glass'), (tq, .0055, M.rubber, 'Glass'), (bd, .0058, M.rubber, 'Doors'), (bq, .0052, M.rubber, 'Glass')):
            q = q - S.normal(q) * .0015
            tube('WindowSeal_' + nm, q * [1, s, 1], r, m, cn, 10, .012, smooth_path=False)
        # bright edge at the back of the door glass
        q = lb[2:-2] - S.normal(lb[2:-2]) * .0035
        tube('GlassEdge_' + nm, q * [1, s, 1], .0032, M.steel, 'Doors', 8, .012, smooth_path=False)
    # OMP and JDM CONNECT stickers
    for s, nm in ((1, 'R'), (-1, 'L')):
        p = snap('S', [(1.335, 1.055)])[0]
        n = S.normal(p[None])[0]
        up = np.array([0, 0, 1]) - n[2] * n
        xd = np.array([-1.0, 0, 0])
        q, nn, u2 = p * [1, s, 1], n * [1, s, 1], up * [1, s, 1]
        xd = np.cross(u2, nn)
        prism('OMP_' + nm, fillet([(-.036, -.014), (.036, -.014), (.036, .014), (-.036, .014)], .004), .0004, M.sticker, 'Doors', place(q - nn * .0066, xd, u2), 0)
        text('OMPt_' + nm, 'OMP', .024, .0003, M.blackgloss, place(q - nn * .0058, xd, u2), 'Doors', 'Inter-Black.otf', sx=1.05)
    p = snap('S', [(2.055, .962)])[0]
    n = S.normal(p[None])[0]
    up = np.array([0, 0, 1]) - n[2] * n
    xd = np.cross(up, n)
    text('JDMCONNECT', 'JDM CONNECT', .020, .0003, M.sticker, place(p - n * .0040, xd, up), 'Glass', 'Inter-Black.otf', sx=.9)
    q = snap('F', [(.20, .985)], fn=G)[0]
    n = S.normal(q[None], fn=G)[0]


def cowl(L):
    r = L['bonnet_rear']
    r = r[np.argsort(-r[:, 1])]
    a = r + [.006, 0, -.004]
    b = r + [.004, 0, -.030]
    y = a[:, 1]
    w = snap('F', np.c_[y * 1.03, np.interp(y, [0, .35, .60, .69], [.914, .912, .907, .902])], fn=S.GREEN)
    m = a * .5 + w * .5
    m[:, 2] = np.minimum(a[:, 2], w[:, 2]) - .010
    rows = [b, a, m, w - [.002, 0, 0]]
    V = np.vstack(rows)
    n = len(y)
    F_ = [[k * n + i, k * n + i + 1, (k + 1) * n + i + 1, (k + 1) * n + i] for k in range(3) for i in range(n - 1)]
    for s in (1, -1):
        # painted where it meets the wing and the pillar, black plastic in between
        mi = [int(y[i] > .575) for k in range(3) for i in range(n - 1)]
        mesh('Cowl', V * [1, s, 1], F_, [M.blackplastic, M.paint], 'Body', matidx=mi)
    # wipers parked low on the glass (right-hand drive sweep)
    for y0, y1, piv in ((.60, .06, .50), (-.02, -.55, -.12)):
        ys = np.linspace(y0, y1, 18)
        q = snap('F', np.c_[ys, np.linspace(.930, .946, 18)], fn=S.GREEN)
        nn = S.normal(q, fn=S.GREEN)
        tube('WiperBlade', q + nn * .006, .0045, M.rubber, 'Body', 8, .02, smooth_path=False)
        tube('WiperSpine', q[2:-2] + nn[2:-2] * .015, .0035, M.blacksatin, 'Body', 8, .02, smooth_path=False)
        e = q[9] + nn[9] * .018
        p0 = np.array([.525, piv, .914])
        tube('WiperArm', [p0, p0 * .5 + e * .5 + [-.004, 0, .010], e], [.0085, .006, .0045], M.blacksatin, 'Body', 10, .02)
        lathe('WiperPivot', [(0, .012), (.010, .011), (.013, .004), (.013, -.01)], M.blacksatin, 'Body', 20, 'z', loc=p0)


def mirrors():
    sg = lambda q, e: np.sign(q) * np.abs(q) ** e
    for s, nm in ((1, 'R'), (-1, 'L')):
        rings = []
        for y, hx, hz, dx, dz in [(.792, .012, .012, .012, -.006), (.796, .034, .036, .008, -.003), (.806, .046, .050, .004, 0), (.825, .054, .058, 0, 0), (.860, .059, .0635, -.004, .002),
                                  (.900, .058, .0645, -.002, .003), (.935, .053, .0610, .004, .003), (.962, .044, .053, .012, .002), (.980, .031, .040, .020, .001), (.989, .012, .018, .026, 0)]:
            t = np.linspace(0, 2 * np.pi, 40, endpoint=False)
            c, q = np.cos(t), np.sin(t)
            # flat towards the driver (rear, +x), domed towards the front
            x = np.where(c > 0, sg(c, .28) * hx * .62, sg(c, .80) * hx * 1.25)
            z = sg(q, .62) * hz
            rings.append(np.stack([.862 + dx + x, np.full(40, s * y), .982 + dz + z], 1))
        subsurf(loft('MirrorShell_' + nm, rings, M.paint, 'Doors', smooth=70), 1)
        # glass and its black surround
        o = np.stack([(np.linspace(0, 2 * np.pi, 48, endpoint=False))], 1)
        t = o[:, 0]
        g = np.c_[sg(np.cos(t), .55) * .078, sg(np.sin(t), .60) * .050]
        prism('MirrorBezel_' + nm, g * 1.07, .006, M.blackplastic, 'Doors', place((.8965, s * .885, .985), (0, 1, 0), (0, 0, 1)), .002)
        prism('MirrorGlass_' + nm, g, .002, M.chrome, 'Doors', place((.9025, s * .885, .985), (0, 1, 0), (0, 0, 1)), .0006)
        # foot and sail panel
        ft = []
        for k, (x, y, z, a, b) in enumerate([(.800, .742, .925, .050, .012), (.812, .768, .927, .046, .013), (.832, .800, .932, .042, .015), (.850, .835, .938, .036, .017), (.858, .862, .945, .030, .016)]):
            t = np.linspace(0, 2 * np.pi, 24, endpoint=False)
            ft.append(np.stack([x + a * sg(np.cos(t), .8), np.full(24, s * y), z + b * sg(np.sin(t), .8)], 1))
        loft('MirrorFoot_' + nm, ft, M.paint, 'Doors', smooth=70)
    sail = snap('S', fillet([(.735, .914), (.905, .917), (.842, .974)], [.004, .008, .012]))
    panel('MirrorSail', dense(sail, .006, True), (0, -1, -.3), .008, mat=M.paint, gap=.002, roll=.002, flange=.010, offset=.004, c='Doors')


def handles(rim):
    b, nn, O, _ = rim
    t = b.copy()
    c = b.mean(0)
    t = c + (b - c) * [.90, 1, .82] + [0, -.024, -.001]
    wall('HandleCup', [b, b - nn * .004, b * .4 + t * .6 - [0, .004, 0], t], M.paint, 'Doors', cap=True)
    hp = fillet([(1.577, .7955), (1.735, .7955), (1.760, .806), (1.738, .828), (1.592, .828), (1.574, .812)], .010)
    H = snap('S', dense(hp, .004, True))
    panel('HandleLever', H, (0, -1, -.3), .005, mat=M.paint, gap=.001, roll=.004, flange=.012, offset=.0045, c='Doors')
    k = snap('S', [(1.594, .812)])[0]
    for s, nm in ((1, 'R'), (-1, 'L')):
        ob = lathe('DoorLock_' + nm, [(0, -.002), (.0075, -.0020), (.0095, -.0005), (.0100, .004)], M.chrome, 'Doors', 24, 'x')
        n = S.normal(k[None])[0] * [1, s, 1]
        align(ob, (k * [1, s, 1]) + n * .0050, n)


def flank(marker_rim):
    # clear repeater
    lp = snap('S', dense(fillet([(.4695, .6875), (.5305, .6875), (.5305, .7145), (.4695, .7145)], .006), .004, True))
    from materials import simple
    panel('SideRepeater', lp, (0, -1, -.2), .004, mat=simple('repeater', (.80, .80, .74), .18, Coat_Weight=1.0), gap=.001, roll=.003, flange=.010, offset=.002, c='Body')
    p = snap('S', [(.530, .445)])[0]
    n = S.normal(p[None])[0]
    for s, nm in ((1, 'R'), (-1, 'L')):
        nn = n * [1, s, 1]
        q = p * [1, s, 1]
        up = np.array([0, 0, 1]) - nn[2] * nn
        xd = np.cross(up, nn)
        sh = fillet([(-.021, .026), (.021, .026), (.022, -.002), (.012, -.020), (0, -.030), (-.012, -.020), (-.022, -.002)], .003)
        prism('GTshield_' + nm, sh, .0030, M.chrome, 'Body', place(q, xd, up), .0012)
        prism('GTshieldFace_' + nm, sh * .86, .0034, M.badge_blue, 'Body', place(q, xd, up), .0004)
        text('GTshieldT_' + nm, 'GT', .026, .0007, M.white, place(q + nn * .0038 + up * .002, xd, up), 'Body', 'DejaVuSerif-Bold.ttf', sx=.95)


def understructure():
    """dark tub, floor and wheel housings so nothing shows through the shut lines"""
    U = M.under
    box('Floor', (3.0, 1.30, .03), (1.32, 0, .165), U, 'Under', 0)
    box('FloorRear', (.62, 1.15, .03), (3.28, 0, .30), U, 'Under', 0)
    box('TailBacking', (.05, 1.30, .50), (3.52, 0, .46), U, 'Under', 0)
    for s in (1, -1):
        box('SillBox', (1.86, .10, .16), (1.34, s * .775, .245), U, 'Under', 0)
        for (cx, cz, r), y0 in ((S.ARCH_F, .50), (S.ARCH_R, .48)):
            a = np.radians(np.linspace(-22, 202, 40))
            R = r + .018
            ring = lambda y, k=1.0: np.stack([cx + R * k * np.cos(a), np.full(40, s * y), cz + R * k * np.sin(a)], 1)
            rows = [ring(.868, .995), ring(.84), ring(.70), ring(y0)]
            V = np.vstack(rows)
            F_ = [[k * 40 + i, k * 40 + i + 1, (k + 1) * 40 + i + 1, (k + 1) * 40 + i] for k in range(3) for i in range(39)]
            F_.append(list(range(120, 160)))
            mesh('WheelHouse', V, F_, U, 'Under')
