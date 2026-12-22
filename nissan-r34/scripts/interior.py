"""Right-hand-drive cabin matched to the reference photo."""
import os
from body import *
from materials import image_mat, fabric, leather, plastic
from shapely.geometry import Polygon as Pg
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures')
I = 'Interior'
DY = .37          # driver centre line


def tex(n):
    return os.path.join(TEX, n + '.png')


def quad(name, c, w, h, xd, yd, mat, cl=I, off=0.0):
    """textured rectangle"""
    x, y = np.asarray(xd, float), np.asarray(yd, float)
    x, y = x / np.linalg.norm(x), y / np.linalg.norm(y)
    n = np.cross(x, y)
    c = np.asarray(c, float) + n * off
    V = [c - x * w / 2 - y * h / 2, c + x * w / 2 - y * h / 2, c + x * w / 2 + y * h / 2, c - x * w / 2 + y * h / 2]
    return mesh(name, V, [[0, 1, 2, 3]], mat, cl, uv=[(0, 0), (1, 0), (1, 1), (0, 1)], smooth=False)


def disk(name, c, r, xd, yd, mat, cl=I, n=72):
    x, y = np.asarray(xd, float), np.asarray(yd, float)
    x, y = x / np.linalg.norm(x), y / np.linalg.norm(y)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    V = np.asarray(c) + r * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y)
    return mesh(name, V, [list(range(n))], mat, cl, uv=np.c_[.5 + .49 * np.cos(a), .5 + .49 * np.sin(a)], smooth=False)


def rbox(name, c, w, h, d, r, xd, yd, mat, bev=.003, cl=I, seg=3):
    """rounded-corner slab; (w,h) in the xd/yd plane, d along the normal"""
    o = fillet([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], r)
    return prism(name, o, d, mat, cl, place(c, xd, yd), bev, seg=seg)


# rear-facing surfaces of the dash: x axis = car's right, y axis = up, normal = +x (towards the seats)
XR, UP = (0, 1, 0), (0, 0, 1)


def tilt(a):
    a = math.radians(a)
    return (-math.sin(a), 0, math.cos(a))


def dash():
    D = M.dash
    pas = [(.585, .902), (.70, .925), (.82, .930), (.915, .918), (.978, .884), (1.008, .832), (1.012, .765), (.992, .690), (.957, .620), (.900, .560), (.80, .530), (.62, .52)]
    drv = [(.585, .902), (.70, .925), (.78, .926), (.815, .900), (.832, .860), (.840, .805), (.852, .752), (.905, .728), (.948, .690), (.940, .625), (.890, .560), (.80, .535), (.62, .52)][:12]
    ctr = [(.585, .902), (.70, .925), (.82, .930), (.900, .925), (.930, .900), (.945, .850), (.950, .780), (.950, .700), (.940, .620), (.900, .560), (.80, .530), (.62, .52)]
    end = [(.585, .902), (.70, .920), (.80, .923), (.880, .908), (.938, .872), (.965, .825), (.972, .765), (.955, .690), (.920, .620), (.870, .560), (.78, .530), (.62, .52)]
    pas, drv, ctr, end = map(np.array, (pas, drv, ctr, end))
    rows = []
    for y in np.concatenate([np.linspace(-.735, -.14, 40), np.linspace(-.13, .19, 26), np.linspace(.20, .56, 26), np.linspace(.57, .735, 14)]):
        wd = S.sstep(y, .150, .205) * (1 - S.sstep(y, .545, .60))
        wc = S.sstep(y, -.145, -.105) * (1 - S.sstep(y, .150, .205))
        we = S.sstep(y, .545, .60) + (1 - S.sstep(y, -.74, -.52))
        p = pas * max(0, 1 - wd - wc - we) + drv * wd + ctr * wc + end * we
        # lip along the passenger side: soft shelf line
        q = spline(p, .012)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        t = np.linspace(0, L[-1], 60)
        q = np.c_[np.interp(t, L, q[:, 0]), np.interp(t, L, q[:, 1])]
        lim = float(S.Yg(np.array(.85), np.array(.93))) if False else .735
        rows.append(np.c_[q[:, 0], np.full(60, y), q[:, 1]])
    # keep the front corners of the dash behind the foot of the windscreen
    for r in rows:
        lim = .600 + np.clip(np.abs(r[:, 1]) - .42, 0, 1) * .62
        up = S.sstep(r[:, 2], .74, .82)
        r[:, 0] = np.maximum(r[:, 0], lim * up + r[:, 0].min() * (1 - up))
    loft('DashMain', rows, D, I, closed=False, caps=False, smooth=60)
    for r, k in ((rows[0], -1), (rows[-1], 1)):
        c = r.mean(0)
        e = [r, r + [0, .010 * k, 0] + (c - r) * .015, c + (r - c) * .80 + [0, .022 * k, 0], c + (r - c) * .02 + [0, .024 * k, 0]]
        loft('DashEnd', e, D, I, closed=True, caps=False, smooth=60)
    # shut line of the glovebox and airbag
    def on(y, z0):
        i = np.argmin([abs(r[0, 1] - y) for r in rows])
        r = rows[i]
        k = np.argmin(np.abs(r[14:, 2] - z0)) + 14
        return r[k] + [.0004, 0, 0]
    gl = [on(y, .735) for y in np.linspace(-.63, -.19, 30)]
    tube('GloveGapTop', gl, .0022, M.dark, I, 6, .02, smooth_path=False)
    tube('AirbagGap', [on(y, .872) for y in np.linspace(-.62, -.17, 30)], .0012, M.dark, I, 6, .02, smooth_path=False)
    tube('GloveGapL', [on(-.63, z) for z in np.linspace(.735, .60, 10)], .0022, M.dark, I, 6, .02, smooth_path=False)
    # defroster slot and speaker grille lines on the top pad
    for y0, y1, x in ((-.55, .62, .655),):
        ys = np.linspace(y0, y1, 40)
        tube('DefrostSlot', np.c_[np.full(40, x), ys, np.full(40, .9195)], .0035, M.dark, I, 6, .04, smooth_path=False)

    # --- instrument hood: one sweeping arch from the centre stack to the right-hand vent
    arch_ = [(.158, .770), (.163, .845), (.190, .905), (.245, .940), (.325, .954), (.410, .948), (.490, .918), (.548, .866), (.580, .795), (.592, .720)]
    a0 = spline(arch_, .012)
    cen = np.array([.375, .80])
    rr = []
    for x, g, lift in ((.70, .90, -.030), (.80, .965, -.008), (.90, .995, 0), (.965, 1.0, 0), (.990, .998, -.001), (1.000, .985, -.003), (.998, .965, -.006), (.985, .950, -.009), (.93, .945, -.010), (.845, .940, -.012)):
        q = cen + (a0 - cen) * g + [0, lift]
        # the hood rakes back towards the bottom
        rr.append(np.c_[x - .10 * np.clip((.93 - q[:, 1]) / .2, 0, 1) ** 1.4 * (x > .82), q])
    ob = loft('GaugeHood', rr, D, I, closed=False, caps=False, smooth=60)
    # inner cowl behind the dials
    fr = np.array([(.862, .172, .752), (.862, .578, .738), (.838, .560, .880), (.832, .480, .925), (.830, .330, .945), (.832, .230, .930), (.838, .180, .870)])
    mesh('ClusterBack', fr, [list(range(7))], M.dark, I, smooth=False)
    nrm = np.array([math.cos(math.radians(17)), 0, math.sin(math.radians(17))])
    up = np.array([-nrm[2], 0, nrm[0]])
    names = [('temp', .222, .800, .0345, 215), ('tach', .312, .822, .0580, 205), ('speedo', .432, .822, .0610, 208), ('fuel', .531, .792, .0345, 100)]
    dn = {}
    for n, y, z, r, ang in names:
        c = np.array([.882 - (z - .80) * .30, y, z])
        dn[n] = c
        disk('Dial_' + n, c, r, XR, up, image_mat('dial_' + n, tex(n), emission=.55, rough=.5))
        lathe('DialRing_' + n, [(r * .985, .001), (r * 1.0, .006), (r * 1.05, .0065), (r * 1.10, .001), (r * 1.10, -.012)], M.blacksatin, I, 96, 'x', loc=c, rot=(0, -math.radians(17), 0))
        a = math.radians(ang)
        d = math.cos(a) * np.array(XR) + math.sin(a) * up
        L_ = r * .80
        pr = np.cross(nrm, d)
        base = c + nrm * .0045
        w = r * .030
        V = [base - d * r * .16 - pr * w, base - d * r * .16 + pr * w, base + d * L_ + pr * w * .3, base + d * L_ - pr * w * .3]
        mesh('Needle_' + n, V, [[0, 1, 2, 3]], emit('needle', (1, .035, .015), 2.2), I, smooth=False)
        lathe('NeedleCap_' + n, [(0, .0095), (r * .11, .0088), (r * .135, .004), (r * .135, 0)], M.blacksatin, I, 32, 'x', loc=c, rot=(0, -math.radians(17), 0))
    # boost needle and telltales
    b = dn['tach'] + up * (-.0335) + nrm * .0045
    mesh('Needle_boost', [b - np.array(XR) * .0008, b + np.array(XR) * .0008, b + up * .017 + np.array([0, -.004, 0])], [[0, 1, 2]], emit('needle', (1, .035, .015), 2.2), I, smooth=False)
    for y, z, col in ((.272, .872, (1, .06, .03)), (.268, .860, (1, .06, .03)), (.371, .876, (1, .06, .03)), (.373, .862, (.05, .9, .2)), (.498, .862, (1, .06, .03))):
        disk('Telltale', (.866 - (z - .80) * .30 + .012, y, z), .0032, XR, up, emit('tell' + str(col), col, 3.0), n=12)

    # --- display pod on top of the centre stack
    pc = np.array([.985, .003, .930])
    pu = tilt(10)
    w, h = .245, .112
    rr = []
    for dx, sc, dz, rad in ((-.26, .72, -.020, .03), (-.18, .90, -.006, .025), (-.08, .985, 0, .020), (-.010, 1.0, 0, .018), (0, .985, 0, .017), (.002, .955, 0, .016), (-.004, .935, 0, .015), (-.022, .915, 0, .012)):
        o = fillet([(-w / 2 * sc, -h / 2 * sc), (w / 2 * sc, -h / 2 * sc), (w / 2 * sc * .96, h / 2 * sc), (-w / 2 * sc * .96, h / 2 * sc)], rad)
        rr.append(pc + [dx, 0, dz] + o[:, :1] * np.array(XR) + o[:, 1:] * np.array(pu))
    loft('DisplayPod', rr, D, I, caps=True, smooth=50)
    nn = np.cross(XR, pu)
    rbox('DisplayBezel', pc + nn * -.020, w * .905, h * .885, .004, .008, XR, pu, M.blackgloss, .001)
    quad('DisplayScreen', pc + nn * -.0145 + np.array([0, -.022, 0]), .138, .080, XR, pu, image_mat('mfd screen', tex('mfd'), emission=1.25, rough=.2))
    for k in range(4):
        rbox('DisplayKey', pc + nn * -.0155 + np.array([0, .082, 0]) + np.array(pu) * (.027 - .018 * k), .020, .010, .003, .002, XR, pu, M.blackplastic, .0006)

    # --- centre stack panel
    cu = tilt(9)
    cn = np.cross(XR, cu)
    c0 = np.array([.968, .008, .715])
    P_ = lambda y, v, d=0.0: c0 + np.array(XR) * y + np.array(cu) * v + cn * d
    rbox('StackPanel', P_(0, 0, -.03), .232, .330, .034, .014, XR, cu, M.blacksatin, .005)

    def vent(name, c, w, h, xd, yd, slats=5, vert=1):
        n = np.cross(xd, yd)
        n = n / np.linalg.norm(n)
        xd, yd = np.asarray(xd, float), np.asarray(yd, float)
        o = fillet([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .006)
        i = o * [1 - .012 / w, 1 - .012 / h]
        prism(name + '_frame', o, .008, M.blacksatin, I, place(np.asarray(c), xd, yd), .002, holes=[i])
        mesh(name + '_back', [np.asarray(c) - n * .012 + xd * a * w / 2 + yd * b * h / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [[0, 1, 2, 3]], M.dark, I, smooth=False)
        for k in range(slats):
            v = (k + .5) / slats * (h - .012) - (h - .012) / 2
            ob = prism(name + '_slat', [(-.008, -.0011), (.008, -.0008), (.008, .0008), (-.008, .0011)], w - .013, M.blackplastic, I,
                       place(np.asarray(c) + yd * v + xd * (w - .013) / 2 + n * .0005, n * .92 + yd * .38, -n * .38 + yd * .92), .0004)
        for k in range(vert):
            u = ((k + 1) / (vert + 1) - .5) * w
            mesh(name + '_rib', [np.asarray(c) - n * .009 + xd * u + yd * b * h / 2 + xd * e for b, e in ((-1, -.001), (1, -.001), (1, .001), (-1, .001))], [[0, 1, 2, 3]], M.blackplastic, I)
        rbox(name + '_tab', np.asarray(c) + n * .006, .014, .006, .006, .002, xd, yd, M.blackplastic, .001)
    cu_ = np.array(cu)
    vent('VentCL', P_(-.066, .118, .003), .080, .062, XR, cu, 5)
    vent('VentCR', P_(.016, .118, .003), .080, .062, XR, cu, 5)
    rbox('HazardPanel', P_(.082, .118, .002), .038, .062, .006, .005, XR, cu, M.blackplastic, .002)
    rbox('HazardKey', P_(.082, .128, .006), .026, .026, .005, .004, XR, cu, M.blackgloss, .0015)
    tri = np.array([(0, .008), (-.0085, -.006), (.0085, -.006)])
    prism('HazardSign', tri, .0006, emit('hazard', (1, .03, .02), 1.6), I, place(P_(.082, .128, .0112), XR, cu), 0, holes=[tri * .52])
    # climate control
    rbox('Climate', P_(-.006, .058, .002), .196, .046, .008, .005, XR, cu, M.blackplastic, .002)
    quad('ClimateLCD', P_(.006, .0695, .0104), .090, .013, XR, cu, image_mat('climate lcd', tex('climate'), emission=.9))
    for k in range(6):
        rbox('ClimateKey', P_(-.078 + .0285 * k, .0475, .009), .022, .011, .004, .002, XR, cu, M.blackgloss, .001)
        quad('ClimateMark', P_(-.078 + .0285 * k, .0475, .0134), .009, .0022, XR, cu, emit('switch amber', (1, .45, .10), 1.4))
    # stereo
    rbox('Stereo', P_(-.006, -.030, .002), .190, .114, .007, .004, XR, cu, M.blackgloss, .0015)
    quad('StereoScreen', P_(-.006, -.0265, .0094), .172, .092, XR, cu, image_mat('stereo screen', tex('stereo'), emission=1.5, rough=.15))
    # cubby with the blue footlight
    rbox('CubbyFrame', P_(-.006, -.122, .002), .190, .056, .006, .008, XR, cu, M.blackplastic, .002)
    rbox('CubbyHole', P_(.022, -.122, .0081), .118, .040, .0006, .006, XR, cu, M.dark, 0)
    quad('CubbyGlow', P_(.030, -.128, .0092), .060, .012, XR, cu, emit('blue glow', (.05, .22, 1.0), 9))
    lathe('Lighter', [(0, .008), (.009, .008), (.0095, .012), (.012, .013), (.013, .009), (.013, 0)], M.chrome, I, 32, 'x', loc=P_(-.070, -.122, .002), rot=(0, -math.radians(9), 0))
    li = bpy.data.lights.new('CubbyLight', 'POINT')
    li.energy, li.color, li.shadow_soft_size = .55, (.10, .30, 1), .015
    lo = bpy.data.objects.new('CubbyLight', li)
    coll(I).objects.link(lo)
    lo.location = P_(.030, -.128, .040)
    # gloss side blades running from the pod down to the console
    for sy, nm in ((-1, 'L'), (1, 'R')):
        y = sy * .124 + .008
        path = np.array([(.968, y, .905), (.984, y, .860), (.992, y, .800), (1.004, y, .715), (1.022, y, .630), (1.052, y * 1.0, .562), (1.105, y, .520), (1.20, y, .500)])
        tube('StackBlade_' + nm, path, [.010, .0125, .014, .014, .014, .014, .013, .010], M.blackgloss, I, 20, .01, flat=1.0)

    # --- right-hand end: tall vent, demister and aftermarket gauge
    ex, eu = np.array([.24, .97, 0]), np.array([-.17, .042, .985])
    ex /= np.linalg.norm(ex)
    rbox('SidePod', (.934, .652, .800), .100, .205, .034, .022, ex * [-1, 1, 1], eu, D, .009, seg=4)
    vent('VentR', np.array([.9715, .660, .776]), .066, .112, ex * [-1, 1, 1], eu, 7, 0)
    vent('Demist', np.array([.952, .656, .872]), .050, .026, ex * [-1, 1, 1], eu, 3, 1)
    vent('VentL', np.array([.988, -.655, .808]), .064, .090, (-.20, .98, 0), eu * [1, -1, 1], 6, 0)
    g = np.array([.905, .690, .945])
    gn = np.array([.86, -.46, .20])
    gn /= np.linalg.norm(gn)
    gx = np.cross((0, 0, 1), gn)
    gx /= np.linalg.norm(gx)
    gu = np.cross(gn, gx)
    ob = lathe('PillarGauge', [(0, -.030), (.024, -.030), (.0275, -.020), (.0275, .006), (.0265, .009), (.0245, .009), (.0240, .002)], M.blackplastic, I, 48, 'z')
    ob.matrix_world = Matrix(place(g, gx, gu))
    disk('PillarDial', g + gn * .003, .0242, gx, gu, image_mat('pillar dial', tex('pillar_gauge'), emission=.6))
    tip = g + gn * .0055
    dd = gx * -.62 + gu * .4
    pr = np.cross(gn, dd)
    mesh('PillarNeedle', [tip - pr * .0008 - dd * .004, tip + pr * .0008 - dd * .004, tip + dd * .026], [[0, 1, 2]], emit('needle', (1, .035, .015), 2.2), I, smooth=False)
    tube('PillarStalk', [g - gn * .02, g - gn * .03 + [0, 0, -.03]], .008, M.blackplastic, I, 12)

    # switches under the driver's side
    for k, y in enumerate((.455, .505, .560)):
        rbox('LowSwitch', (.952, y, .640), .034, .024, .006, .004, XR, tilt(-10), M.blackplastic, .0015)
        disk('LowSwitchIcon', (.9592, y, .640), .0042, XR, tilt(-10), M.sticker, n=16)


def steering():
    """GT-R three-spoke wheel"""
    c = np.array([1.158, DY, .762])
    n = np.array([math.cos(math.radians(23)), 0, math.sin(math.radians(23))])
    u = np.array([-n[2], 0, n[0]])
    R_ = np.array(XR, float)
    LR = leather('wheel leather', (.010, .010, .011, 1), .30, 1200)
    # rim with thumb rests
    a = np.linspace(0, 2 * np.pi, 144, endpoint=False)
    thumb = np.exp(-((np.abs(np.degrees(np.arctan2(np.sin(a), np.cos(a)))) - 18) / 9) ** 2) + np.exp(-((np.abs(np.degrees(np.arctan2(np.sin(a), np.cos(a)))) - 162) / 9) ** 2)
    b = np.linspace(0, 2 * np.pi, 22, endpoint=False)
    V = []
    for ai, th in zip(a, thumb):
        rd = math.cos(ai) * R_ + math.sin(ai) * u
        r = .0162 + .0022 * th
        for bi in b:
            V.append(c + rd * (.1815 + r * math.cos(bi) * .92) + n * (r * math.sin(bi) + .001 * th))
    m = 22
    F_ = [[i * m + j, ((i + 1) % 144) * m + j, ((i + 1) % 144) * m + (j + 1) % m, i * m + (j + 1) % m] for i in range(144) for j in range(m)]
    mesh('WheelRim', V, F_, LR, I)
    # joints in the leather where the grips change
    for deg in (52, 128, -38, -142, -70, -110):
        ai = math.radians(deg)
        rd = math.cos(ai) * R_ + math.sin(ai) * u
        pts = [c + rd * (.1815 + .0163 * math.cos(q) * .92) + n * .0166 * math.sin(q) for q in np.linspace(0, 2 * np.pi, 20, endpoint=False)]
        tube('RimSeam', pts, .0008, M.dark, I, 5, .005, closed=True, smooth_path=False)
    # spokes and pad share one height field so they flow together
    N_ = 150
    th = np.linspace(0, 2 * np.pi, N_, endpoint=False)
    deg = np.degrees(th)

    def lobe(d0, w):
        q = (deg - d0 + 180) % 360 - 180
        return np.exp(-(np.abs(q) / w) ** 2.6)
    pad = .072 + .022 * lobe(4, 26) + .022 * lobe(176, 26) + .026 * lobe(270, 24) - .004 * lobe(90, 45)
    rows = []
    for k, z in ((1.03, -.030), (1.03, -.012), (1.0, .004), (.95, .013), (.85, .0205), (.68, .0265), (.45, .0300), (.20, .0315), (.02, .0318)):
        rows.append(c + (k * pad)[:, None] * (np.cos(th)[:, None] * R_ + np.sin(th)[:, None] * u) + n * (z - .016))
    loft('WheelPad', rows, plastic('airbag skin', (.011, .011, .012, 1), .50, 1500, .30), I, smooth=60)

    def spoke(d0, d1, w0, w1, name):
        rr = []
        for t in np.linspace(0, 1, 12):
            d = math.radians(d0 + (d1 - d0) * t)
            r = .060 + (.176 - .060) * t
            p = c + r * (math.cos(d) * R_ + math.sin(d) * u) + n * (-.004 - .016 * math.sin(math.pi * t * .5) + .013 * t ** 3)
            tx = -math.sin(d) * R_ + math.cos(d) * u
            w = w0 + (w1 - w0) * t + .010 * t ** 6
            h = .0125 - .003 * t
            q = np.linspace(0, 2 * np.pi, 28, endpoint=False)
            sg = lambda v, e: np.sign(v) * np.abs(v) ** e
            rr.append(p + (w * sg(np.cos(q), .75))[:, None] * tx + (h * sg(np.sin(q), .8))[:, None] * n)
        loft(name, rr, LR, I, smooth=60)
    spoke(5, 4, .034, .021, 'SpokeR')
    spoke(175, 176, .034, .021, 'SpokeL')
    spoke(270, 270, .030, .023, 'SpokeB')
    # emblem
    ob = lathe('WheelBadgeRing', [(.0205, .000), (.0210, .0032), (.0235, .0038), (.0252, .0024), (.0255, 0)], M.chrome, I, 72, 'z')
    e = c + n * .0148 + u * .012
    ob.matrix_world = Matrix(place(e, R_, u))
    disk('WheelBadgeFace', e + n * .0014, .0208, R_, u, M.blackgloss)
    from front import gtr_badge
    gtr_badge(e + n * .0016, R_, u, .42, I, 'WheelGTR')
    text('SRS', 'SRS', .013, .0003, plastic('airbag text', (.03, .03, .032, 1), .4), place(c - u * .074 + n * .0065 + R_ * .000, R_, u + n * .18), I, 'Inter-Bold.otf')
    # column shroud, stalks, ignition key
    rr = []
    for t in np.linspace(0, 1, 6):
        p = c - n * (.040 + .22 * t)
        o = fillet([(-.055, -.062 - .02 * t), (.055, -.062 - .02 * t), (.060, .038), (-.060, .038)], .022)
        rr.append(p + o[:, :1] * R_ + o[:, 1:] * u)
    loft('ColumnShroud', rr, M.blackplastic, I, smooth=50)
    for s in (1, -1):
        q = c - n * .070 + u * .004
        tube('Stalk', [q + R_ * .05 * s, q + R_ * .11 * s + n * .010, q + R_ * .165 * s + n * .022], [.0065, .0075, .0105], M.blackplastic, I, 16)
        tube('StalkTip', [q + R_ * .150 * s + n * .0185, q + R_ * .190 * s + n * .027], .0122, M.blacksatin, I, 18)
        for k in range(3):
            pp = q + R_ * (.152 + .010 * k) * s + n * (.0195 + .002 * k)
            tube('StalkMark', [pp, pp + R_ * .003 * s], .01235, M.sticker, I, 18, caps=False)
    k = c - n * .085 + R_ * .062 - u * .048
    lathe('KeyBarrel', [(0, .012), (.010, .012), (.013, .008), (.014, -.02)], M.steel, I, 24, 'x', loc=k)
    box('KeyBow', (.030, .004, .022), k + [.030, 0, 0], M.blackplastic, I, .003)
    ring = [k + np.array([.044, .013 * math.cos(q), -.012 + .013 * math.sin(q)]) for q in np.linspace(0, 2 * np.pi, 24, endpoint=False)]
    tube('KeyRing', ring, .0011, M.chrome, I, 8, .004, closed=True, smooth_path=False)
    rbox('KeyFob', k + [.046, 0, -.058], .020, .055, .006, .007, (0, 1, 0), (.1, 0, 1), M.leather, .002)


def pedals():
    al = M.alu

    def pad(name, c, w, h, tiltd, yaw=0, cols=3, rws=4, taper=0.0):
        u = np.array(tilt(tiltd))
        o = fillet([(-w / 2 * (1 - taper), -h / 2), (w / 2 * (1 - taper), -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .009)
        hs = []
        for i in range(rws):
            nc = cols - (i % 2)
            for j in range(nc):
                y = (j - (nc - 1) / 2) * w / (cols + .35)
                z = (i - (rws - 1) / 2) * h / (rws + .55)
                hs.append(arc(y, z, .0062, 0, 340, 14))
        prism(name, o, .005, al, I, place(c, (math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), 0), u), .0012, holes=hs)
        rbox(name + 'Rubber', np.asarray(c) - np.cross(XR, u) * .004, w * .95, h * .95, .003, .008, (math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), 0), u, M.rubber, 0)
        t = np.asarray(c) + u * h * .42 - np.cross(XR, u) * .012
        tube(name + 'Arm', [t - u * .03, t, t + [-.045, 0, .06], t + [-.085, 0, .20]], .007, M.blacksatin, I, 12)
    pad('Footrest', (.735, .185, .335), .058, .150, 38, 0, 2, 6)
    pad('Clutch', (.800, .275, .385), .066, .062, 28, 0, 3, 3, .12)
    pad('Brake', (.800, .395, .385), .070, .062, 28, 0, 3, 3, .12)
    pad('Accel', (.775, .515, .330), .056, .165, 36, 4, 3, 7, .08)


def console():
    D = M.dash
    G = M.blackgloss
    rr = []
    xs = [.94, 1.02, 1.10, 1.20, 1.32, 1.45, 1.60, 1.75, 1.88, 1.96]
    zt = [.560, .545, .520, .503, .492, .482, .478, .500, .520, .512]
    w = [.118, .120, .120, .118, .112, .106, .100, .096, .092, .085]
    for x, z, k in zip(xs, zt, w):
        o = fillet([(-k - .012, .19), (k + .012, .19), (k, z), (-k, z)], [.004, .004, .020, .020])
        rr.append(np.c_[np.full(len(o), x), o[:, 0] + .005, o[:, 1]])
    loft('Console', rr, D, I, smooth=50)
    # carbon and gloss inlays around the shifter
    P = lambda x, y, dz=0.0: np.array([x, y + .005, np.interp(x, xs, zt) + dz])
    sl = lambda x: np.array([1, 0, np.interp(x + .05, xs, zt) * 10 - np.interp(x - .05, xs, zt) * 10])
    o = fillet([(1.045, -.095), (1.385, -.088), (1.385, .088), (1.045, .095)], .020)
    i = fillet([(1.135, -.062), (1.300, -.058), (1.300, .058), (1.135, .062)], .024)
    c = P(1.20, 0, .0015)
    prism('ShiftPlate', (o - [1.20, 0]) * [1, 1], .005, M.carbon, I, place(c, sl(1.2), (0, 1, 0)), .0015, holes=[i - [1.20, 0]])
    prism('ShiftRing', (i - [1.2175, 0]) * 1.07 + [.0175, 0], .008, G, I, place(c, sl(1.2), (0, 1, 0)), .002, holes=[(i - [1.2175, 0]) * .97 + [.0175, 0]])
    # leather gaiter with folds
    s0 = P(1.215, -.002, .004)
    top = s0 + np.array([-.012, 0, .092])
    rr = []
    for k, t in enumerate(np.linspace(0, 1, 26)):
        a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        r = .061 * (1 - t) ** 1.15 + .0125
        f = 1 + .11 * math.sin(t * 17) * (1 - t) + .035 * np.sin(a * 4 + t * 5) * (1 - t)
        sg = lambda v, e: np.sign(v) * np.abs(v) ** e
        e = .62 + .38 * t
        ctr = s0 * (1 - t) + top * t
        rr.append(np.stack([ctr[0] + r * 1.12 * f * sg(np.cos(a), e), ctr[1] + r * .92 * f * sg(np.sin(a), e), np.full(48, ctr[2])], 1))
    loft('ShiftGaiter', rr, M.leather, I, smooth=70)
    lathe('ShiftCollar', [(.013, 0), (.015, .002), (.015, .012), (.0115, .015)], M.chrome, I, 36, 'z', loc=top - [0, 0, .004])
    lathe('ShiftKnob', [(.0085, 0), (.0110, .004), (.0135, .016), (.0165, .034), (.0195, .050), (.0205, .062), (.0185, .072), (.0120, .078), (0, .0795)], M.blackgloss, I, 48, 'z', loc=top + [0, 0, .010])
    lathe('ShiftCap', [(0, .0808), (.0125, .0795), (.0140, .0765)], M.chrome, I, 40, 'z', loc=top + [0, 0, .010])
    text('ShiftPattern', '1 3 5\n2 4 6', .0085, .0002, M.blackgloss, place(top + [0, 0, .0912], (0, 1, 0), (-1, 0, 0)), I, 'Inter-Bold.otf')
    # handbrake: leather grip, chrome button, stitched boot
    h0, h1 = P(1.66, .036, .012), P(1.395, .036, .160)
    dv = (h1 - h0) / np.linalg.norm(h1 - h0)
    tube('HandbrakeLever', [h0, h0 + (h1 - h0) * .55], .0085, M.steel, I, 16)
    tube('HandbrakeGrip', [h0 + (h1 - h0) * .36, h0 + (h1 - h0) * .55, h0 + (h1 - h0) * .78, h1], [.0150, .0180, .0170, .0165], leather('wheel leather', (.010, .010, .011, 1), .30, 1200), I, 24, .006)
    tube('HandbrakeCollar', [h0 + (h1 - h0) * .335, h0 + (h1 - h0) * .37], .0175, M.chrome, I, 28, .004)
    tube('HandbrakeButton', [h1, h1 + dv * .020], .0085, M.chrome, I, 24, .004)
    tube('HandbrakeEnd', [h1 - dv * .002, h1 + dv * .006], .0168, M.chrome, I, 28, .004)
    seam = [h0 + (h1 - h0) * t - np.cross(dv, (0, 1, 0)) * .0172 for t in np.linspace(.40, .97, 24)]
    tube('GripStitch', seam, .0009, M.stitch, I, 6, .006, smooth_path=False)
    rr = []
    b0 = P(1.575, .036, .002)
    b1 = h0 + (h1 - h0) * .33
    for t in np.linspace(0, 1, 18):
        a = np.linspace(0, 2 * np.pi, 36, endpoint=False)
        ctr = b0 * (1 - t) + b1 * t + [0, 0, .010 * math.sin(math.pi * t)]
        k = 1 + .09 * math.sin(t * 14) * (1 - t)
        rr.append(np.stack([ctr[0] + (.085 * (1 - t) ** .9 + .017) * k * np.cos(a), ctr[1] + (.034 * (1 - t) + .016) * k * np.sin(a), ctr[2] + .012 * np.cos(a) * t], 1))
    loft('HandbrakeBoot', rr, M.leather, I, smooth=70)
    rbox('ConsoleTray', P(1.47, -.045, .0012), .06, .13, .004, .012, (0, 1, 0), (-1, 0, .03), M.blackplastic, .0015)
    rr = []
    for x, z in ((1.74, .505), (1.76, .545), (1.84, .556), (1.94, .552), (1.965, .52)):
        o = fillet([(-.088, .45), (.088, .45), (.086, z), (-.086, z)], .016)
        rr.append(np.c_[np.full(len(o), x), o[:, 0] + .005, o[:, 1]])
    loft('ArmrestLid', rr, M.leather, I, smooth=50)


def seat(y0, name, x_off=0.0):
    """bucket seat: cushion and backrest as depth fields with raised bolsters and stitched seams"""
    L_, C_ = M.leather, M.seat_center
    sp = lambda a, b, v: S.sstep(v, a, b)

    def pad(nm, org, ud, vd, nd, hw, length, th, bol, chan, cushion):
        """org: rear/bottom centre; ud across; vd along; nd outward; hw(v) half width; th thickness"""
        nu, nv = 64, 60
        rings, mats = [], []
        vs = np.linspace(0, 1, nv)
        for v in vs:
            w = hw(v)
            u = np.linspace(-1, 1, nu)
            au = np.abs(u)
            d = bol(v) * np.exp(-((au - .80) / .17) ** 2)                   # side bolster
            d = d + .010 * np.cos(np.clip(au / .60, 0, 1) * math.pi / 2)     # crown of the centre
            for s0 in (.56,):                                                # vertical seam
                d = d - .0065 * np.exp(-((au - s0) / .018) ** 2)
            for s1 in chan:                                                  # cross seams
                d = d - .0060 * np.exp(-((v - s1) * length / .009) ** 2) * (au < .57)
            rim = 1 - np.clip((au - .86) / .14, 0, 1) ** 2.6
            endr = (1 - np.clip((v - .90) / .10, 0, 1) ** 2.4) * (1 - np.clip((.09 - v) / .09, 0, 1) ** 2.4)
            d = (d + th * .5) * np.sqrt(np.clip(rim, 0, 1)) * np.sqrt(np.clip(endr, .0, 1))
            wk = .0012 * np.sin(u * 9 + v * 13) * np.sin(v * 21 - u * 5) + .0008 * np.sin(u * 23 - v * 9)
            top = org + u[:, None] * w * ud + v * length * vd + (d + wk)[:, None] * nd
            bk = u[::-1][1:-1]
            db = -th * .5 * np.sqrt(np.clip(1 - np.clip((np.abs(bk) - .80) / .20, 0, 1) ** 2.4, 0, 1)) * math.sqrt(max(endr, 0))
            bot = org + bk[:, None] * w * ud + v * length * vd + db[:, None] * nd
            rings.append(np.vstack([top, bot]))
        n = len(rings[0])
        V = np.vstack(rings)
        F_, mi = [], []
        uu = np.linspace(-1, 1, nu)
        for i in range(nv - 1):
            for j in range(n):
                k = (j + 1) % n
                F_.append([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j])
                cen = j < nu - 1 and abs((uu[j] + uu[min(j + 1, nu - 1)]) / 2) < .56 and chan[0] < (vs[i] + vs[i + 1]) / 2 < chan[-1]
                mi.append(1 if cen else 0)
        F_ += [list(range(n))[::-1], list(range((nv - 1) * n, nv * n))]
        mi += [0, 0]
        ob = mesh(nm, V, F_, [L_, C_], I, matidx=mi)
        fix_normals(ob)
        autosmooth(ob, 70)
        subsurf(ob, 1)
        # twin stitching beside the seams
        for sgn in (-1, 1):
            for off in (.535, .585):
                j = int(round((sgn * off + 1) / 2 * (nu - 1)))
                q = np.array([rings[i][j] for i in range(5, nv - 4)]) + nd * .0006
                tube(nm + 'Stitch', q, .00075, M.stitch, I, 5, .012, smooth_path=False)
            j = int(round((sgn * .985 + 1) / 2 * (nu - 1)))
            q = np.array([rings[i][j] for i in range(4, nv - 3)])
            tube(nm + 'Piping', q, .0032, L_, I, 8, .012, smooth_path=False)
        return rings
    ud = np.array([0, 1.0, 0])
    # cushion
    a = math.radians(11)
    vd = np.array([-math.cos(a), 0, math.sin(a)])
    nd = np.array([math.sin(a), 0, math.cos(a)])
    hw = lambda v: .262 - .010 * S.sstep(v, .7, 1) - .02 * (1 - S.sstep(v, 0, .2))
    pad(name + 'Cushion', np.array([1.845 + x_off, y0, .400]), ud, vd, nd, hw, .535, .130, lambda v: .056 * (1 - .40 * S.sstep(v, .55, 1)), (.12, .62), True)
    # backrest
    b = math.radians(21)
    vd = np.array([math.sin(b), 0, math.cos(b)])
    nd = np.array([-math.cos(b), 0, math.sin(b)])
    hw = lambda v: .235 + .030 * np.exp(-((v - .52) / .22) ** 2) - .085 * S.sstep(v, .72, 1.0)
    pad(name + 'Back', np.array([1.830 + x_off, y0, .425]), ud, vd, nd, hw, .640, .120, lambda v: .058 * np.exp(-((v - .42) / .34) ** 2) + .010, (.16, .66), False)
    # headrest
    hc = np.array([1.830 + x_off, y0, .425]) + vd * .715
    rr = []
    for t in np.linspace(-1, 1, 15):
        k = max(0.0, 1 - abs(t) ** 3.2) ** .42
        a_ = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        sg = lambda v, e: np.sign(v) * np.abs(v) ** e
        rr.append(hc + ud * (t * .132) + (sg(np.sin(a_), .72) * (.078 * (.35 + .65 * k)))[:, None] * vd + (sg(np.cos(a_), .72) * (.046 * max(k, .12)))[:, None] * nd)
    subsurf(loft(name + 'Headrest', rr, L_, I, smooth=80), 1)
    for s in (-1, 1):
        tube(name + 'Post', [hc - vd * .115 + ud * .045 * s, hc - vd * .03 + ud * .045 * s], .0055, M.chrome, I, 12)
    # base, runners, recliner
    box(name + 'Base', (.44, .40, .10), (1.60 + x_off, y0, .285), M.blackplastic, I, .02)
    for s in (-1, 1):
        box(name + 'Rail', (.62, .035, .03), (1.60 + x_off, y0 + .17 * s, .215), M.steel, I, .004)
        rr = [np.array([(1.40 + x_off, y0 + s * q, .300), (1.86 + x_off, y0 + s * q, .300), (1.90 + x_off, y0 + s * q, .425), (1.80 + x_off, y0 + s * q, .435), (1.40 + x_off, y0 + s * q, .370)]) for q in (.243, .268)]
        ob = loft(name + 'SideCover', rr, M.blackplastic, I)
        bevel(ob, .008, 3)
    text(name + 'GTR', 'GT-R', .040, .0006, leather('embossed', (.016, .016, .018, 1), .34), place(np.array([1.845 + x_off, y0, .400]) + np.array([-math.cos(a), 0, math.sin(a)]) * .425 + np.array([math.sin(a), 0, math.cos(a)]) * .0765, (0, 1, 0), (-math.cos(a), 0, math.sin(a))), I, 'Inter-BlackItalic.otf')


def shell():
    """floor, tunnel, mats, headlining, pillars, parcel shelf, rear bench"""
    C = M.carpet
    V, F_ = [], []
    xs = np.linspace(.60, 2.05, 30)
    ys = np.linspace(-.70, .70, 57)
    for x in xs:
        for y in ys:
            tun = .20 * np.exp(-(abs(y) / .125) ** 4)
            z = .195 + tun + .20 * S.sstep(x, .82, .60) if False else .195 + tun + .22 * (1 - S.sstep(x, .60, .86)) + .10 * S.sstep(abs(y), .62, .70)
            V.append((x, y, z + .0025 * math.sin(x * 40 + y * 13)))
    n = len(ys)
    F_ = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(len(xs) - 1) for j in range(n - 1)]
    mesh('Carpet', V, F_, C, I)
    box('RearFloor', (.60, 1.36, .02), (2.35, 0, .33), C, I, 0)
    for s in (1, -1):
        o = fillet([(.80, .165), (1.36, .150), (1.36, .600), (1.02, .610), (.80, .585)], .03)
        prism('FloorMat', o * [1, s], .006, fabric('mat', (.0095, .0095, .011, 1), 1300, .10, 1.0, 1.0, .003), I, place((0, 0, .204), (1, 0, 0), (0, 1, 0)), .002)
        e = dense(o * [1, s], .012, True)
        tube('MatEdge', np.c_[e, np.full(len(e), .209)], .0032, M.leather, I, 8, .012, closed=True, smooth_path=False)
        text('Mat_nism', 'nism', .058, .0008, M.white, place((1.285, .505 * s - .030, .2115), (0, 1, 0), (-1, 0, 0)), I, 'InterDisplay-Bold.otf', sx=1.1)
        text('Mat_o', 'o', .058, .0008, M.badge_red, place((1.285, .505 * s + .062, .2115), (0, 1, 0), (-1, 0, 0)), I, 'InterDisplay-Black.otf', sx=1.1)
    for s in (1, -1):
        mesh('KickPanel', np.array([(.60, .705, .20), (.98, .700, .20), (.98, .715, .60), (.60, .720, .92)]) * [1, s, 1], [[0, 1, 2, 3]], M.dash, I)
    box('FirewallIn', (.02, 1.30, .54), (.60, 0, .60), M.under, I, 0)
    # headlining follows the roof 28 mm below it
    g = []
    ys = np.linspace(-.50, .50, 31)
    xs = np.linspace(1.215, 2.12, 26)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    z = S.G_roof(X, Y, 0 * X) * -1
    V = np.stack([X, Y, z - .030 - .03 * np.clip((np.abs(Y) - .40) / .1, 0, 1) ** 2], -1).reshape(-1, 3)
    n = len(ys)
    mesh('Headliner', V, [[i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1] for i in range(len(xs) - 1) for j in range(n - 1)], M.headliner, I)
    # pillar trims
    tr = plastic('pillar trim', (.016, .016, .017, 1), .6)
    for s in (1, -1):
        q = snap('S', spline([(.755, .925), (.93, 1.030), (1.07, 1.122), (1.185, 1.200), (1.27, 1.232), (1.45, 1.243), (1.70, 1.243)], .02))
        n_ = S.normal(q)
        tube('APillarTrim', (q - n_ * .042) * [1, s, 1], .026, tr, I, 20, .02, smooth_path=False)
        q = np.array([(1.915, .728, .92), (1.885, .684, 1.02), (1.848, .634, 1.12), (1.808, .570, 1.225)])
        rr = [np.array([[x - .060, y + .012, z], [x + .060, y + .012, z], [x + .070, y - .012, z], [x + .035, y - .030, z], [x - .035, y - .030, z], [x - .066, y - .010, z]]) * [1, s, 1] for x, y, z in spline(q, .03)]
        bevel(loft('BPillarTrim', rr, tr, I, smooth=60), .006, 3)
        # quarter trim
        V = [(1.84, .69, .36), (2.55, .66, .36), (2.62, .66, .93), (1.82, .72, .93)]
        mesh('QuarterTrim', np.array(V) * [1, s, 1], [[0, 1, 2, 3]], M.dash, I)
        mesh('CPillarTrim', np.array([(2.02, .60, 1.20), (2.36, .62, .93), (2.80, .56, .955), (2.30, .47, 1.235)]) * [1, s, 1], [[0, 1, 2, 3]], M.headliner, I)
        # belts
        q = np.array([(1.835, .560, 1.165), (1.885, .655, .95), (1.880, .664, .60), (1.850, .660, .30)])
        rr = [np.array([p + [dx, 0, 0] + [0, dy, 0] for dx, dy in ((-.023, 0), (.023, 0), (.023, -.0015), (-.023, -.0015))]) * [1, s, 1] for p in spline(q, .03)]
        loft('SeatBelt', rr, fabric('belt', (.012, .012, .013, 1), 3000, .2), I)
    box('ParcelShelf', (.36, 1.16, .02), (2.70, 0, .925), M.carpet, I, .005)
    # rear seats
    for s in (1, -1):
        rr = []
        for x, z in ((2.00, .36), (2.005, .47), (2.06, .495), (2.25, .475), (2.42, .455), (2.47, .44), (2.47, .34)):
            o = np.linspace(-.27, .27, 24)
            rr.append(np.c_[np.full(24, x), o + .32 * s, z + .020 * np.abs(o / .27) ** 3])
        loft('RearCushion', rr, M.leather, I, closed=False, caps=False, smooth=80)
        rr = []
        for x, z in ((2.42, .42), (2.36, .52), (2.40, .66), (2.47, .82), (2.53, .915), (2.58, .930), (2.63, .90)):
            o = np.linspace(-.27, .27, 24)
            rr.append(np.c_[x - .022 * np.abs(o / .27) ** 3, o + .32 * s, np.full(24, z)])
        loft('RearBack', rr, M.leather, I, closed=False, caps=False, smooth=80)
    # rear-view mirror and visors
    m = np.array([1.175, .02, 1.205])
    rr = []
    for t in np.linspace(-1, 1, 11):
        k = max(1 - abs(t) ** 6, .05) ** .5
        a = np.linspace(0, 2 * np.pi, 24, endpoint=False)
        rr.append(m + np.c_[.014 * k * np.cos(a), np.full(24, t * .122), .034 * k * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .6])
    loft('RearViewMirror', rr, M.blackplastic, I, smooth=70)
    rbox('RearViewGlass', m + [.0125, 0, 0], .225, .050, .002, .020, XR, UP, M.chrome, .0005)
    tube('RearViewStem', [m + [-.01, 0, 0], m + [-.04, 0, .035], m + [-.045, 0, .060]], .007, M.blackplastic, I, 12)
    for s in (1, -1):
        rbox('SunVisor', (1.262, .30 * s, 1.262), .34, .150, .014, .03, XR, (1, 0, .12), M.headliner, .005)


def door_cards(door_rim=None):
    """inner door skins, one height field with armrest, cloth insert, grab handle"""
    nx, nz = 110, 90
    xs, zs = np.linspace(.690, 1.850, nx), np.linspace(.335, .905, nz)
    X, Z = np.meshgrid(xs, zs, indexing='ij')
    Y0 = .742 - .020 * np.clip((.60 - Z) / .3, 0, 1) - .016 * S.sstep(Z, .80, .90)
    arm = np.interp(X, [.72, .84, 1.00, 1.30, 1.60, 1.72, 1.80], [.0, .012, .050, .060, .056, .030, .0])
    zc = np.interp(X, [.70, .90, 1.10, 1.70], [.700, .625, .600, .605])
    d = arm * np.exp(-(np.abs(Z - zc) / .046) ** 3.2)
    ins = S.sstep(X, .84, .90) * (1 - S.sstep(X, 1.74, 1.79)) * S.sstep(Z, zc + .050, zc + .062) * (1 - S.sstep(Z, .800, .812))
    d = d - .008 * ins
    pk = S.sstep(X, .82, .86) * (1 - S.sstep(X, 1.42, 1.47)) * S.sstep(Z, .385, .395) * (1 - S.sstep(Z, .485, .495))
    d = d + .030 * pk
    Y = Y0 - d
    edge = np.maximum(np.clip((.715 - X) / .025, 0, 1), np.clip((X - 1.825) / .025, 0, 1))
    Y = Y + .020 * edge ** 2
    # follow the curved rear corner of the door
    lim = np.interp(Z, [.303, .318, .385, .50, .60], [1.62, 1.72, 1.812, 1.880, 1.90]) - .036
    X = np.where(X > 1.50, 1.50 + (X - 1.50) * np.minimum((lim - 1.50) / .35, 1), X)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    F_, mi = [], []
    for i in range(nx - 1):
        for j in range(nz - 1):
            F_.append([i * nz + j, (i + 1) * nz + j, (i + 1) * nz + j + 1, i * nz + j + 1])
            mi.append(1 if ins[i, j] + ins[i + 1, j + 1] > 1.0 else 0)
    for s, nm in ((1, 'R'), (-1, 'L')):
        W = V * [1, s, 1]
        G_ = F_ if s < 0 else [f[::-1] for f in F_]
        mesh('DoorCard_' + nm, W, G_, [M.dash, M.grey_cloth], 'Doors', matidx=mi)
        # latch cup, lever, grab handle
        rbox('LatchCup_' + nm, (.905, s * .7325, .755) if s > 0 else (.905, s * .7265, .755), .110, .062, .006, .016, (s * -1.0, 0, 0), UP, M.blacksatin, .003, 'Doors')
        rbox('LatchLever_' + nm, (.915, s * (.7255 if s > 0 else .7205), .752), .072, .020, .010, .008, (s * -1.0, 0, 0), UP, M.steel, .003, 'Doors')
        q = np.array([(.985, .728, .800), (.998, .700, .780), (.995, .684, .730), (.965, .676, .672), (.915, .682, .634), (.850, .705, .628), (.800, .735, .640)])
        tube('GrabHandle_' + nm, q * [1, s, 1], [.013, .016, .018, .019, .019, .017, .013], M.dash, 'Doors', 20, .01)
        rbox('WindowSwitch_' + nm, (1.34, s * .690, .6445), .16, .036, .005, .006, (1, 0, 0), (0, 1, 0), M.blackgloss, .0015, 'Doors')
        for k in range(3):
            rbox('WindowKey_' + nm, (1.30 + .038 * k, s * .690, .649), .024, .018, .005, .003, (1, 0, 0), (0, 1, 0), M.blackplastic, .001, 'Doors')
        lathe('DoorSpeaker_' + nm, [(0, -.010), (.02, -.012), (.062, -.004), (.072, -.008), (.080, -.004), (.082, .004)], M.mesh, 'Doors', 64, 'y', loc=(.80, s * .709, .460), rot=(0, 0, 0 if s < 0 else math.pi))


def jambs(L):
    """painted door apertures, sill plates, seals, hinges; painted inner edge of each door"""
    belt = snap('S', dense([(.690, .908), (1.0, .911), (1.35, .915), (1.812, .924)], .012))
    ap = J(L['door_front'], L['door_bottom'], L['door_rear'])
    n_ = S.normal(ap)
    ap = ap[::3]
    n_ = n_[::3]
    P = M.paint
    y_ = lambda q, d: q * [1, 1, 1] - [0, d, 0]
    inn = np.array([1.20, 0, .62])
    sh = lambda q, k: q + (inn - q) * [k, 0, k]
    for s, nm in ((1, 'R'), (-1, 'L')):
        a0 = ap - n_ * .010
        rows = [a0, y_(a0, .035), y_(sh(a0, .025), .050), y_(sh(a0, .032), .105), y_(sh(a0, .06), .130)]
        V = [r * [1, s, 1] for r in rows]
        loft('DoorJamb_' + nm, V, P, 'Body', closed=False, caps=False, smooth=40)
        q = y_(sh(a0, .034), .078) * [1, s, 1]
        tube('DoorSeal_' + nm, q, .0085, M.rubber, 'Body', 12, .02, smooth_path=False)
        # carbon sill plate and scuff strip
        o = fillet([(.74, .612), (1.70, .612), (1.70, .742), (.74, .742)], .012)
        prism('SillBase_' + nm, o * [1, s], .030, P, 'Body', place((0, 0, .284), (1, 0, 0), (0, 1, 0)), .008)
        o = fillet([(.80, .640), (1.66, .640), (1.66, .734), (.80, .734)], .008)
        prism('SillPlate_' + nm, o * [1, s], .0035, M.carbon, 'Body', place((0, 0, .3142), (1, 0, 0), (0, 1, 0)), .001)
        # rockers down to the carpet
        mesh('SillInner_' + nm, np.array([(.70, .612, .312), (1.80, .612, .312), (1.80, .600, .20), (.70, .600, .20)]) * [1, s, 1], [[0, 1, 2, 3]], M.carpet, I)
        # hinges and check strap
        for z in (.45, .76):
            box('Hinge_' + nm, (.050, .030, .034), (.640, s * .765, z), P, 'Body', .005)
            lathe('HingePin_' + nm, [(0, .022), (.006, .021), (.0065, -.021), (0, -.022)], M.steel, 'Body', 16, 'z', loc=(.630, s * .785, z))
        tube('CheckStrap_' + nm, [(.650, s * .735, .60), (.74, s * .770, .60)], .007, M.steel, 'Body', 10)
        lathe('Striker_' + nm, [(0, .01), (.006, .01), (.006, -.012), (.014, -.013), (.014, -.018)], M.steel, 'Body', 20, 'x', loc=(1.845, s * .755, .58))
    # door shell edge
    dl = J(L['door_front'], L['door_bottom'], L['door_rear'])[::3]
    dn = S.normal(dl)
    c = np.array([1.23, 0, .62])
    a = dl + (c - dl) * [.0065, 0, .012] - dn * .010
    b = a - [0, .045, 0]
    b2 = b + (c - b) * [.02, 0, .03]
    e = b2 - [0, .035, 0]
    for s, nm in ((1, 'R'), (-1, 'L')):
        loft('DoorEdge_' + nm, [q * [1, s, 1] for q in (a, b, b2, e)], P, 'Doors', closed=False, caps=False, smooth=35)
        # closing top rail
        t = [(x, .775 - .0 * x, np.interp(x, [.69, 1.812], [.900, .915])) for x in np.linspace(.70, 1.81, 12)]
        t = np.array(t)
        loft('DoorTopRail_' + nm, [np.array([p + [0, .0, 0], p + [0, -.060, .002], p + [0, -.066, -.012], p + [0, -.03, -.02]]) * [1, s, 1] for p in t], M.dash, 'Doors', closed=False, caps=False)


def build(L):
    dash()
    steering()
    pedals()
    console()
    seat(DY, 'SeatDriver')
    seat(-DY, 'SeatPassenger')
    shell()
    door_cards()
    jambs(L)


def rig_doors():
    """hinge empties; angle in degrees through the custom property door_open"""
    out = {}
    for s, nm in ((1, 'R'), (-1, 'L')):
        e = bpy.data.objects.new('DoorHinge_' + nm, None)
        coll('Doors').objects.link(e)
        e.location = (.630, s * .800, .60)
        e.empty_display_size = .15
        out[nm] = e
    bpy.context.view_layer.update()
    for o in list(coll('Doors').objects):
        if o.name.startswith('DoorHinge') or o.parent:
            continue
        bb = [o.matrix_world @ Vector(v) for v in o.bound_box]
        y = sum(v.y for v in bb) / 8
        e = out['R' if y > 0 else 'L']
        o.parent = e
        o.matrix_parent_inverse = e.matrix_world.inverted()
    return out
