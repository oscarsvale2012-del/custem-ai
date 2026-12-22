"""RB26DETT and everything around it, laid out from the engine-bay photo; hinged bonnet."""
from body import *
from materials import image_mat, brushed
from interior import quad, rbox, disk, tex, tilt
E_ = 'Engine'
CY = -.045            # crank centre line


def Zb(x, y, d=0.0):
    """underside of the bonnet"""
    return S.Zt(np.asarray(x, float), np.asarray(y, float)) - d


def bolt(p, r=.006, n=(0, 0, 1), mat=None, washer=True, c=E_):
    ob = lathe('Bolt', ([(0, .0062), (r * .82, .0062), (r, .0050), (r, .0012)] + ([(r * 1.55, .0012), (r * 1.6, 0)] if washer else [(r, 0)])), mat or M.steel, c, 6 if not washer else 24, 'z', sharp=25)
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = Vector(n).to_track_quat('Z', 'Y')
    ob.location = p
    return ob


def clamp(p, d, r, w=.010, mat=None):
    """worm-drive hose clamp"""
    ob = lathe('HoseClamp', [(r, -w / 2), (r + .0012, -w / 2), (r + .0018, 0), (r + .0012, w / 2), (r, w / 2)], mat or M.chrome, E_, 48, 'z')
    q = Vector(d).to_track_quat('Z', 'Y')
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = q
    ob.location = p
    off = q @ Vector((r + .005, 0, 0))
    b = box('ClampScrew', (.009, .016, .010), Vector(p) + off, mat or M.chrome, E_, .002)
    b.rotation_mode = 'QUATERNION'
    b.rotation_quaternion = q
    return ob


def bay():
    P = M.baypaint
    U = M.under
    # inner wings, following the bonnet shut line
    xs = np.linspace(-.545, .575, 60)
    ye = np.interp(xs, [-.575, -.48, -.361, -.111, .201, .45, .628], [.690, .674, .661, .650, .650, .651, .655])
    prof = [(-.002, -.006), (-.008, -.018), (-.013, -.022), (-.032, -.022), (-.040, -.030), (-.055, -.075), (-.085, -.110), (-.120, -.140), (-.130, -.20), (-.130, -.46)]
    prof = spline(prof, .012)
    for s, nm in ((1, 'R'), (-1, 'L')):
        rows = []
        for x, y in zip(xs, ye):
            z = float(Zb(x, y))
            k = .45 + .55 * S.sstep(x, -.03, .07)        # narrow rail ahead of the towers, so battery and tanks have room
            q = np.where(prof[:, 0] < -.032, -.032 + (prof[:, 0] + .032) * k, prof[:, 0])
            rows.append(np.stack([np.full(len(prof), x), s * (y + q), z + prof[:, 1]], 1))
        loft('InnerWing_' + nm, rows, P, E_, closed=False, caps=False, smooth=70)
        # black underseal on the wheel side
        j = int(np.argmin(np.abs(prof[:, 1] + .12)))
        loft('WingUnderseal_' + nm, [r[j:] + [0, .004 * s, 0] for r in rows], U, E_, closed=False, caps=False, smooth=70)
        a = np.linspace(-.12 * math.pi, 1.12 * math.pi, 40) * s
        ring = lambda z, r: np.stack([.165 + r * np.cos(a), s * .560 + r * np.sin(a), np.full(40, z)], 1)
        loft('TowerUnderseal_' + nm, [ring(.50, .139), ring(.70, .135), ring(.765, .128)], U, E_, closed=False, caps=False, smooth=70)
        for x in (-.40, -.18, .06, .30, .48):
            y = np.interp(x, xs, ye)
            bolt((x, s * (y - .022), float(Zb(x, y)) - .0215), .0052, mat=P)
        # strut tower
        lathe('StrutTower_' + nm, [(.135, -.30), (.130, -.10), (.122, -.030), (.108, -.008), (.090, 0), (.052, .001), (.050, -.006), (.030, -.008), (0, -.008)], P, E_, 72, 'z', loc=(.165, s * .560, .800))
        lathe('StrutMount_' + nm, [(.047, -.008), (.044, .006), (.034, .012), (.024, .013), (.022, .010), (0, .010)], M.iron, E_, 48, 'z', loc=(.165, s * .560, .800))
        for k in range(3):
            a = 2 * math.pi * k / 3 + .5
            bolt((.165 + .070 * math.cos(a), s * .560 + .070 * math.sin(a), .8065), .0075)
        box('DamperBox_' + nm, (.050, .058, .040), (.150, s * .575, .836), M.blackplastic, E_, .005)
        tube('DamperWire_' + nm, [(.17, s * .575, .830), (.24, s * .60, .82), (.33, s * .585, .76)], .003, M.hose, E_, 8)
        # lower blanking so the floor does not show
    box('BayFloor', (1.35, 1.10, .02), (-.08, 0, .24), U, E_, 0)
    # firewall with stepped ledge
    V = [(.505, .905), (.480, .895), (.470, .870), (.470, .800), (.500, .770), (.505, .30)]
    rows = [np.array([(x, y, z) for x, z in V]) for y in np.linspace(-.62, .62, 30)]
    loft('Firewall', rows, P, E_, closed=False, caps=False, smooth=35)
    box('CowlSeal', (.022, 1.20, .016), (.488, 0, .908), M.rubber, E_, .006)
    # brake and clutch lines, heater hoses, harness along the bulkhead
    for k in range(4):
        z = .885 - .016 * k
        tube('HardLine', [(.462, .46, z), (.460, .20, z), (.462, -.12, z + .003), (.460, -.34, z - .004), (.44, -.45, z - .02)], .0030, M.steel if k % 2 else M.blacksatin, E_, 8, .02)
    for y in (.21, -.17):
        box('LineClip', (.012, .010, .065), (.456, y, .866), M.white, E_, .002)
    tube('Harness', [(.445, .58, .80), (.450, .35, .818), (.446, .05, .812), (.450, -.25, .820), (.43, -.50, .80), (.33, -.585, .78)], .0125, M.hose, E_, 14, .006, ribs=(.007, .0008))
    tube('HeaterHoseA', [(.462, .06, .775), (.42, .07, .800), (.36, .13, .800), (.28, .175, .775), (.20, .185, .74)], .0125, M.hose, E_, 18)
    tube('HeaterHoseB', [(.462, -.02, .775), (.40, -.01, .815), (.37, .05, .838), (.375, .14, .832), (.40, .22, .80)], .0125, M.hose, E_, 18)
    clamp((.445, .064, .786), (-.7, .2, .5), .0127, .008)
    # brake booster, master cylinder, reservoir with yellow cap (right-hand drive)
    lathe('Booster', [(0, -.110), (.045, -.108), (.060, -.095), (.105, -.085), (.118, -.070), (.122, -.055), (.118, -.040), (.112, -.020), (.112, 0)], M.blackgloss, E_, 72, 'x', loc=(.480, .400, .745))
    lathe('MasterCyl', [(0, -.155), (.017, -.155), (.021, -.148), (.021, -.045), (.030, -.040), (.030, 0)], M.cast, E_, 32, 'x', loc=(.375, .400, .735))
    o = fillet([(-.058, -.030), (.058, -.030), (.058, .030), (-.058, .030)], .014)
    prism('BrakeReservoir', o, .062, M.tank, E_, place((.300, .400, .758), (1, 0, 0), (0, 1, 0)), .006, seg=3)
    lathe('ReservoirCap', [(0, .030), (.026, .030), (.030, .026), (.031, .004), (.0315, 0)], M.yellow, E_, 40, 'z', loc=(.285, .400, .818))
    for k in range(20):
        a = 2 * math.pi * k / 20
        box('CapRib', (.003, .003, .020), (.285 + .0305 * math.cos(a), .400 + .0305 * math.sin(a), .832), M.yellow, E_, .0008)
    tube('VacuumHose', [(.400, .455, .815), (.36, .49, .835), (.28, .46, .800), (.21, .36, .785), (.17, .28, .765)], .0095, M.hose, E_, 14)
    for k in range(2):
        tube('BrakeLine', [(.24 + .05 * k, .385, .733), (.24 + .05 * k, .34, .74), (.30, .33, .79 - .02 * k), (.44, .36, .82), (.455, .42, .86)], .0028, M.steel, E_, 8)
    # clutch master
    lathe('ClutchRes', [(0, .048), (.017, .048), (.019, .042), (.019, .034), (.0165, .033), (.0165, 0)], M.blackplastic, E_, 28, 'z', loc=(.39, .565, .775))


def brace():
    """aluminium strut-tower bar with its centre turnbuckle"""
    A = brushed('brace alu', (.80, .81, .82, 1), .38, 1)
    zt = .836
    path = [(.205, .520, zt - .008), (.245, .440, zt + .012), (.275, .340, zt + .026), (.283, .18, zt + .030), (.283, 0, zt + .030), (.283, -.18, zt + .030), (.275, -.340, zt + .026), (.245, -.440, zt + .012), (.205, -.520, zt - .008)]
    for a, b in ((0, 5), (4, 9)):
        p = path[a:b]
        tube('BraceBar', spline(p, .01)[(6 if a else 0):(None if a else -6)], .0145, A, E_, 28, .008, smooth_path=False, flat=.92)
    for y, r, m in ((.038, .0205, A), (-.038, .0205, A), (0, .0190, M.steel)):
        lathe('BraceNut', [(0, -.011), (r * .92, -.011), (r, -.008), (r, .008), (r * .92, .011), (0, .011)], m, E_, 6, 'y', loc=(.283, y, zt + .030), sharp=20)
    tube('BraceThread', [(.283, .06, zt + .030), (.283, 0, zt + .030), (.283, -.06, zt + .030)], .010, M.zinc, E_, 20, .004, ribs=(.003, .0006), smooth_path=False)
    for s in (1, -1):
        # cast foot hugging the tower
        rr = []
        for t in np.linspace(0, 1, 12):
            c = np.array([.232, .455, zt + .006]) * (1 - t) + np.array([.150, .610, zt - .018]) * t
            w = .020 + .046 * S.sstep(t, .1, .9)
            h = .017 * (1 - .62 * t)
            o = fillet([(-w, -h), (w, -h), (w, h), (-w, h)], min(.010, h * .8))
            dx = np.array([1, .50, 0]) / math.hypot(1, .5)
            rr.append((c + o[:, :1] * dx + o[:, 1:] * np.array([0, 0, 1])) * [1, s, 1])
        loft('BraceFoot', rr, A, E_, smooth=50)
        for x, y in ((.100, .565), (.215, .600)):
            bolt((x, s * y, zt - .004), .0085)


def motor():
    R = M.camred
    Rb = simple('timing cover red', (.56, .004, .005), .24, Coat_Weight=1.0, Coat_Roughness=.03)
    # block and head
    box('Block', (.62, .26, .30), (.03, CY, .44), M.iron, E_, .01)
    box('Head', (.64, .33, .13), (.045, CY, .650), M.cast, E_, .012)
    sg = lambda v, e: np.sign(v) * np.abs(v) ** e

    def cover(name, y0, hw, x0, x1, z0, hh, mat, rnd=.030):
        rr = []
        for t in np.linspace(0, 1, 30):
            x = x0 + (x1 - x0) * t
            e = min(t, 1 - t) * (x1 - x0)
            k = 1 - .5 * np.clip(1 - e / rnd, 0, 1) ** 2.2
            kw = 1 - .10 * np.clip(1 - e / rnd, 0, 1) ** 2.2
            a = np.linspace(0, np.pi, 30)
            yy = y0 + hw * kw * sg(np.cos(a), .42)
            zz = z0 + hh * k * sg(np.sin(a), .42)
            rr.append(np.vstack([np.stack([np.full(30, x), yy, zz], 1), [(x, y0 - hw * kw, z0 - .02), (x, y0 + hw * kw, z0 - .02)]]))
        return loft(name, rr, mat, E_, smooth=50)
    slope = .000
    ti, te = CY + .098, CY - .098
    cover('CamCoverIn', ti, .062, -.245, .365, .715, .096, R)
    cover('CamCoverEx', te, .062, -.245, .365, .715, .096, R)
    # step rails and bolts along both covers
    for y0 in (ti, te):
        for sd in (1, -1):
            q = y0 + sd * .066
            prism('CoverFlange', fillet([(-.245, -.009), (.365, -.009), (.365, .009), (-.245, .009)], .006), .010, R, E_, place((0, q, .706), (1, 0, 0), (0, 1, 0)), .002)
            for x in np.linspace(-.215, .335, 6):
                bolt((x, q, .716), .0050)
    # coil cover with the nameplate
    cover('CoilCover', CY, .034, -.235, .350, .735, .079, R, .02)
    prism('NamePlate', fillet([(-.170, -.0185), (.300, -.0185), (.300, .0185), (-.170, .0185)], .004), .0022, M.blackgloss, E_, place((0, CY, .8138), (1, 0, 0), (0, 1, 0)), .0006)
    # reads from the car's left, like the photo: baseline along +x
    tx, ty = (1, 0, 0), (0, 1, 0)
    text('NP_SKYLINE', 'SKYLINE', .0195, .0004, M.white, place((-.105, CY - .001, .8162), tx, ty), E_, 'Inter-Bold.otf', sx=1.15)
    text('NP_GT', 'GT', .038, .0004, M.white, place((.012, CY, .8162), tx, ty), E_, 'Inter-BlackItalic.otf', sx=1.15)
    text('NP_R', '-R', .038, .0004, M.badge_red, place((.080, CY, .8162), tx, ty), E_, 'Inter-BlackItalic.otf', sx=1.15)
    text('NP_NISSAN', 'NISSAN', .0140, .0004, M.white, place((.225, CY - .001, .8162), tx, ty), E_, 'Inter-Bold.otf', sx=1.15)
    for x in (-.205, .325):
        bolt((x, CY, .8145), .0055)
    # oil cap
    o = [(.027 * math.cos(k * math.pi / 4 + .39), .027 * math.sin(k * math.pi / 4 + .39)) for k in range(8)]
    prism('OilCap', o, .024, M.chrome, E_, place((-.190, ti, .806), (1, 0, 0), (0, 1, 0)), .003, seg=3)
    text('OilCapT', 'NISMO', .0105, .0003, M.badge_red, place((-.190, ti, .8304), (0, -1, 0), (1, 0, 0)), E_, 'Inter-BlackItalic.otf')
    lathe('OilNeck', [(.030, -.006), (.030, .004), (.026, .008), (.024, .012)], M.cast, E_, 40, 'z', loc=(-.190, ti, .800))
    # timing cover
    y0, y1 = CY - .168, CY + .168
    prof = [(y1, .560), (y1 + .004, .690), (y1 - .006, .740), (y1 - .040, .768), (CY + .05, .776), (CY - .05, .776), (y0 + .040, .768), (y0 + .006, .740), (y0 - .004, .690), (y0, .560)]
    prof = np.vstack([spline(prof, .010)])
    cc = np.array([CY, .66])
    rr = []
    for x, k in ((-.248, 1.0), (-.300, .998), (-.313, .985), (-.321, .955), (-.325, .90), (-.326, .80)):
        q = cc + (prof - cc) * k
        rr.append(np.c_[np.full(len(q), x), q])
    ob = loft('TimingCover', rr, Rb, E_, closed=True, caps=True, smooth=50)
    text('RB26', 'RB26', .043, .0030, Rb, place((-.3262, CY + .048, .702), (0, -1, 0), (.0, 0, 1)), E_, 'Inter-ExtraBold.otf', bev=.0012, sx=1.25, spacing=1.05)
    for y, z in ((y1 - .020, .735), (y0 + .020, .735), (y1 - .018, .60), (y0 + .018, .60)):
        bolt((-.3255, y, z), .0065, (-1, 0, 0))
    # crank pulley, belts, viscous fan
    for y, z, r in ((CY, .40, .075), (.13, .52, .040), (-.20, .50, .045)):
        lathe('Pulley', [(0, -.012), (r * .5, -.012), (r * .55, -.004), (r * .9, -.004), (r, -.012), (r, .012)], M.steel, E_, 48, 'x', loc=(-.345, y, z))
    lathe('FanClutch', [(0, -.040), (.045, -.036), (.060, -.020), (.062, .010)], M.cast, E_, 48, 'x', loc=(-.350, CY, .550))
    for k in range(7):
        a = 2 * math.pi * k / 7
        d = np.array([0, math.cos(a), math.sin(a)])
        t = np.array([0, -math.sin(a), math.cos(a)])
        c0 = np.array([-.362, CY, .550])
        V = [c0 + d * .055 - t * .022 + [.012, 0, 0], c0 + d * .055 + t * .022 - [.012, 0, 0], c0 + d * .185 + t * .045 - [.012, 0, 0], c0 + d * .185 - t * .030 + [.012, 0, 0]]
        ob = mesh('FanBlade', V, [[0, 1, 2, 3]], M.blackplastic, E_)
        m = ob.modifiers.new('s', 'SOLIDIFY')
        m.thickness = .003
    # cam angle sensor
    lathe('CAS', [(0, -.030), (.024, -.030), (.030, -.024), (.030, 0)], M.blackplastic, E_, 40, 'x', loc=(-.326, te + .004, .722))


def intake():
    W = simple('wrinkle black', (.0095, .0095, .010), .42, .2, bump=(520, .55, .0012))
    A = M.cast
    # collector: fat at the front, tapering to the back
    rr = []
    sg = lambda v, e: np.sign(v) * np.abs(v) ** e
    for x, y, z, w, h in ((-.262, .318, .715, .043, .043), (-.250, .318, .716, .046, .046), (-.222, .314, .722, .062, .052), (-.18, .307, .728, .074, .055), (-.10, .300, .732, .074, .055), (.00, .292, .734, .068, .054),
                          (.10, .284, .735, .062, .052), (.20, .276, .735, .055, .050), (.262, .271, .734, .048, .046), (.285, .270, .733, .036, .036), (.292, .270, .733, .014, .014)):
        a = np.linspace(0, 2 * np.pi, 44, endpoint=False)
        e = .62 if x > -.24 else .95
        rr.append(np.stack([np.full(44, x), y + w * sg(np.cos(a), e), z + h * sg(np.sin(a), e)], 1))
    loft('IntakePlenum', rr, W, E_, smooth=70)
    # six throttles and runners
    for k in range(6):
        x = -.175 + k * .092
        tube('Runner', [(x, .262, .728), (x, .222, .718), (x, .175, .700), (x, .130, .680)], [.024, .0225, .0225, .024], A, E_, 24)
        for y in (.226, .206):
            ob = lathe('ThrottleFlange', [(.0225, -.004), (.030, -.004), (.031, -.002), (.031, .002), (.030, .004), (.0225, .004)], A, E_, 28, 'y', loc=(x, y, .7165))
        # injector and connector
        tube('Injector', [(x + .020, .166, .752), (x + .020, .150, .722)], .0075, M.blackplastic, E_, 16)
        lathe('InjectorRing', [(.0076, -.002), (.0092, 0), (.0076, .002)], simple('o-ring orange', (.75, .13, .02), .5), E_, 20, 'z', loc=(x + .020, .160, .742))
        box('InjPlug', (.016, .022, .014), (x + .020, .183, .752), simple('connector grey', (.16, .16, .17), .5), E_, .002)
        tube('InjWire', [(x + .020, .192, .752), (x + .028, .200, .770), (x + .046, .188, .776)], .0022, M.hose, E_, 6)
    tube('ThrottleShaft', [(-.21, .214, .752), (.33, .214, .752)], .004, M.steel, E_, 10, .03, smooth_path=False)
    tube('FuelRail', [(-.215, .158, .764), (.345, .158, .764)], .0090, A, E_, 18, .02, smooth_path=False)
    tube('InjLoom', [(-.22, .190, .778), (-.05, .188, .780), (.15, .190, .779), (.34, .200, .785), (.43, .26, .81)], .0085, M.hose, E_, 14, .005, ribs=(.006, .0006))
    # front harness sweeping round the timing cover
    tube('LoomFront', [(-.12, .165, .790), (-.18, .155, .792), (-.235, .170, .770), (-.262, .200, .735), (-.268, .245, .705), (-.262, .285, .690)], .0095, M.hose, E_, 14, .005, ribs=(.006, .0007))
    # pressure regulator, water neck, solenoids
    lathe('FPR', [(0, .040), (.004, .040), (.005, .030), (.012, .028), (.019, .022), (.020, .012), (.015, .006), (.008, .004), (.008, -.020)], M.zinc, E_, 36, 'z', loc=(-.205, .226, .752))
    tube('FPRline', [(-.205, .226, .792), (-.19, .235, .806), (-.12, .240, .800), (-.08, .262, .790)], .0032, M.hose, E_, 8)
    for x, y in ((-.232, .196), (.03, .236), (.18, .232)):
        box('Solenoid', (.030, .020, .020), (x, y, .774), M.blackplastic, E_, .003)
        box('SolPlug', (.014, .016, .014), (x - .018, y, .776), simple('connector grey', (.16, .16, .17), .5), E_, .002)
    box('TPSplug', (.052, .028, .024), (-.130, .222, .794), simple('connector pale', (.42, .44, .45), .45), E_, .004, rot=(0, 0, -.5))
    # throttle bracket and linkage, bare alloy
    br = fillet([(-.085, -.012), (.085, -.016), (.085, .016), (-.085, .012)], .008)
    prism('LinkBracket', br, .010, A, E_, place((.075, .232, .800), (1, -.10, .12), (0, 1, 0)), .002)
    prism('LinkBell', fillet([(-.030, -.018), (.006, -.022), (.034, .004), (.004, .022), (-.026, .014)], .008), .006, M.steel, E_, place((-.045, .246, .792), (1, .3, 0), (-.3, 1, 0)), .0015)
    for x, y, z in ((-.045, .246, .798), (.0, .238, .806), (.145, .228, .822)):
        bolt((x, y, z), .0070, mat=M.zinc)
    tube('LinkRod', [(-.045, .262, .800), (-.10, .245, .790), (-.15, .228, .768)], .0030, M.zinc, E_, 8)
    lathe('LinkSpring', [(.009, -.012), (.0105, -.010), (.0105, .010), (.009, .012)], M.steel, E_, 24, 'z', loc=(-.018, .270, .795))
    # vacuum lines
    rng = np.random.default_rng(4)
    for k in range(7):
        x = -.16 + k * .075
        tube('VacLine', [(x, .262, .775), (x + .01, .240, .800 + .006 * rng.random()), (x + .03, .205, .792), (x + .04, .182, .770)], .0036, M.hose, E_, 8)
    # polished clamp and rubber elbow down to the intercooler pipe
    d0 = np.array([-.262, .318, .715])
    lathe('PlenumRing', [(.043, .010), (.048, .010), (.049, .006), (.049, -.030), (.048, -.034), (.043, -.034)], M.steel, E_, 56, 'x', loc=d0)
    clamp(d0 + [-.026, 0, 0], (1, 0, 0), .0495, .012)
    tube('IntakeElbow', [(-.285, .318, .715), (-.325, .322, .708), (-.365, .336, .680), (-.388, .352, .630), (-.392, .362, .560), (-.392, .365, .48)], .0465, M.hose, E_, 36, .008)
    clamp((-.300, .319, .713), (1, 0, .12), .047, .012)
    box('AirTempSensor', (.032, .018, .018), (-.225, .275, .760), simple('connector pale', (.42, .44, .45), .45), E_, .003, rot=(0, 0, .5))
    # idle valve and power-steering reservoir on the right wing
    lathe('IdleValve', [(0, .034), (.020, .034), (.024, .028), (.024, .010), (.030, .008), (.030, 0), (.018, -.010)], A, E_, 40, 'z', loc=(.02, .430, .738))
    tube('IdleHose', [(.02, .40, .735), (.02, .37, .725), (.03, .34, .705)], .013, M.hose, E_, 18)
    for k, (y, z) in enumerate(((.470, .79), (.495, .785))):
        tube('FuelHose', [(.06, y, z + .004), (.035, y - .008, z), (-.01, y - .045, z - .025), (-.08, .398 + .021 * k, z - .055), (-.19, .398 + .021 * k, z - .085), (-.27, .392 + .02 * k, z - .15)], .0095, M.hose, E_, 16)
        clamp((.045, y + .006, z + .002), (1, -.4, .1), .0098, .007)
    lathe('FuelFilter', [(0, .055), (.005, .055), (.006, .040), (.022, .036), (.024, .030), (.024, -.030), (.022, -.036), (.006, -.040)], M.steel, E_, 40, 'x', loc=(.085, .480, .796), rot=(0, 0, -.35))


def cold_side():
    """radiator, fan shroud, twin-intake hoses, air-flow meters, airbox and its foam-sealed snorkel"""
    Al = M.radalu
    x = -.452
    o = fillet([(-.032, -.026), (.032, -.026), (.032, .026), (-.032, .026)], .008)
    prism('RadTank', o, .76, Al, E_, place((x, .385, .702), (1, 0, 0), (0, 0, 1)), .002)
    box('RadCore', (.050, .74, .40), (x, 0, .475), M.ic, E_, .002)
    for y in np.linspace(-.36, .37, 60):
        box('RadFin', (.052, .0016, .398), (x, y, .475), M.steel, E_, 0)
    for s in (1, -1):
        box('RadSide', (.060, .010, .41), (x, s * .372, .478), Al, E_, .002)
    lathe('RadNeck', [(.020, -.012), (.020, .002), (.024, .004), (.024, .007)], Al, E_, 40, 'z', loc=(x + .002, .005, .728))
    lathe('RadCap', [(0, .0170), (.012, .0168), (.020, .0150), (.0245, .0110), (.0270, .0090), (.0275, .0030), (.0265, .0020)], M.chrome, E_, 56, 'z', loc=(x + .002, .005, .7335))
    lathe('RadCapLabel', [(0, .0177), (.0165, .0170), (.0172, .0158)], M.badge_red, E_, 40, 'z', loc=(x + .002, .005, .7335))
    for s in (1, -1):
        box('RadCapTab', (.014, .010, .004), (x + .002, .005 + s * .031, .7395), M.chrome, E_, .0015)
    rbox('RadSticker', (x, .225, .7285), .120, .026, .0004, .003, (0, -1, 0), (1, 0, 0), M.sticker, 0, E_)
    text('RadStickerT', 'KOYORAD RACING', .0125, .0003, M.blackgloss, place((x, .225, .7292), (0, -1, 0), (1, 0, 0)), E_, 'Inter-BlackItalic.otf')
    tube('OverflowHose', [(x + .004, .035, .738), (x - .010, .10, .752), (x - .020, .20, .754), (x - .030, .32, .744), (x - .042, .42, .728), (x - .035, .50, .716), (x - .01, .56, .70)], .0078, M.bluehose, E_, 18)
    # shroud: black arch behind the tank
    rr = []
    for dx, k in ((-.030, 1.0), (-.012, .995), (0, .97), (.010, .90), (.030, .84)):
        a = np.linspace(math.radians(158), math.radians(22), 40)
        rr.append(np.stack([np.full(40, x + .072 + dx), .115 + .265 * k * np.cos(a) - .02, .555 + (.175 * k) * np.sin(a) ** .55], 1))
    loft('FanShroud', rr, M.moulded, E_, closed=False, caps=False, smooth=60)
    mesh('ShroudFace', np.vstack([rr[0], [(x + .042, -.20, .45), (x + .042, .36, .45)]]), [list(range(42))], M.moulded, E_, smooth=False)
    # upper radiator hose
    tube('RadHose', [(x + .010, .315, .690), (x + .07, .300, .690), (x + .12, .260, .672), (-.31, .200, .650)], .0195, M.hose, E_, 24)
    clamp((x + .038, .312, .691), (1, -.1, 0), .020, .010)

    # --- airbox
    ylo, yhi = -.625, -.255
    rr = []
    for z, dx, dy in ((.500, .0, 0), (.660, 0, 0), (.672, .006, .006), (.684, .006, .006), (.690, 0, 0), (.722, -.004, -.004), (.738, -.014, -.014), (.744, -.030, -.030)):
        o = fillet([(-.315 - dx, ylo - dy), (-.055 + dx, ylo - dy), (-.055 + dx, yhi + dy), (-.265, yhi + dy), (-.315 - dx, yhi - .05 + dy)], [.030, .030, .040, .02, .02])
        rr.append(np.c_[o, z + (.018 * (o[:, 0] + .315) / .26)])
    ob = loft('Airbox', rr, M.moulded, E_, smooth=40)
    for k in range(3):
        y = -.345 - .040 * k
        rr = []
        for t in np.linspace(0, 1, 9):
            px = -.290 + .195 * t
            h = .010 * math.sin(math.pi * t) ** .4 + .0005
            a = np.linspace(0, np.pi, 10)
            rr.append(np.stack([np.full(10, px), y + .009 * np.cos(a), .7435 + .018 * (px + .315) / .26 + h * np.sin(a)], 1))
        loft('AirboxRib', rr, M.moulded, E_, closed=False, caps=False, smooth=70)
    # resonator lid with the foam face on the outside
    prism('AirboxFoam', fillet([(-.070, -.050), (.070, -.050), (.070, .050), (-.070, .050)], .008), .014, M.foam, E_, place((-.165, -.570, .756), (1, 0, .07), (0, 1, -.10)), .004)
    for q in ((-.32, -.50), (-.32, -.40), (-.055, -.52), (-.055, -.36)):
        box('AirboxClip', (.010, .022, .034), (q[0], q[1], .690), M.steel, E_, .002)

    # --- two big intake hoses
    K = M.hose
    tube('IntakeHoseA', [(-.120, -.300, .742), (-.085, -.285, .772), (-.020, -.262, .792), (.060, -.262, .797), (.125, -.285, .788), (.170, -.315, .760), (.195, -.335, .700)], .0385, K, E_, 36, .0022, ribs=(.0105, .0022))
    for p, d in (((-.108, -.294, .755), (.8, .3, .6)), ((.150, -.302, .775), (.7, -.5, -.45)), ((.166, -.313, .764), (.7, -.5, -.6))):
        clamp(p, d, .0400, .010)
    lathe('AFMring', [(.038, -.016), (.044, -.016), (.045, -.012), (.045, .012), (.044, .016), (.038, .016)], M.cast, E_, 56, 'x', loc=(-.036, -.408, .728))
    clamp((-.022, -.408, .728), (1, 0, 0), .0455, .010)
    box('AFMbody', (.060, .085, .058), (-.010, -.435, .752), M.blackgloss, E_, .006, rot=(0, 0, .25))
    box('AFMplug', (.034, .040, .026), (.026, -.480, .772), simple('connector grey', (.16, .16, .17), .5), E_, .004, rot=(0, 0, .25))
    tube('IntakeHoseB', [(-.030, -.408, .728), (.030, -.405, .735), (.085, -.392, .742), (.125, -.380, .728), (.145, -.375, .670)], .0400, K, E_, 36, .0022, ribs=(.0125, .0035))
    clamp((.012, -.406, .732), (1, 0, .1), .0420, .010)
    tube('AFMwire', [(.040, -.490, .775), (.080, -.520, .790), (.14, -.505, .79), (.24, -.50, .775)], .0050, M.hose, E_, 10)
    lathe('CharcoalCap', [(0, .020), (.030, .020), (.034, .016), (.035, -.050)], M.blackplastic, E_, 48, 'z', loc=(.045, -.555, .765))
    # turbos and their heat shields underneath
    for x0 in (-.12, .14):
        lathe('TurboCold', [(0, -.022), (.022, -.020), (.030, -.010), (.052, -.006), (.056, .010), (.050, .024), (0, .026)], M.cast, E_, 56, 'x', loc=(x0 + .05, -.300, .600))
        lathe('TurboHot', [(0, -.024), (.046, -.022), (.054, 0), (.046, .022), (0, .024)], M.iron, E_, 48, 'x', loc=(x0 - .02, -.300, .600))
        tube('TurboSpout', [(x0 + .05, -.300, .600), (x0 + .07, -.310, .660), (x0 + .08, -.325, .700)], .032, M.cast, E_, 28)
    V = [(-.24, -.215, .690), (.33, -.215, .690), (.33, -.275, .672), (-.24, -.275, .672), (-.24, -.300, .620), (.33, -.300, .620)]
    ob = mesh('HeatShield', V, [[0, 1, 2, 3], [3, 2, 5, 4]], M.steel, E_)
    ob.modifiers.new('s', 'SOLIDIFY').thickness = .0015
    bevel(ob, .008, 3)

    # --- cold-air snorkel: moulded trough with a foam seal against the bonnet
    top = [(-.545, -.075), (-.470, -.078), (-.395, -.092), (-.352, -.140), (-.346, -.240), (-.350, -.340), (-.356, -.440), (-.385, -.505), (-.455, -.525), (-.535, -.530)]
    t = spline(top, .010)
    zt = Zb(t[:, 0], np.abs(t[:, 1])) - .016
    foam = np.c_[t, zt - .006]
    rr = []
    T, U_, W_ = frames(foam)
    for i in range(len(foam)):
        o = fillet([(-.013, -.013), (.013, -.013), (.013, .013), (-.013, .013)], .003, 4)
        sd = np.array([-T[i][1], T[i][0], 0])
        sd = sd / np.linalg.norm(sd)
        rr.append(foam[i] + o[:, :1] * sd + o[:, 1:] * np.array([0, 0, 1.0]))
    loft('SnorkelFoam', rr, M.foam, E_, smooth=40)
    c = np.array([-.47, -.300])
    lo = []
    for k, dz in ((1.0, -.018), (.985, -.050), (.96, -.085), (.90, -.105)):
        q = c + (t - c) * k
        lo.append(np.c_[q, zt + dz])
    loft('SnorkelWall', lo, M.moulded, E_, closed=False, caps=False, smooth=60)
    # floor pan
    u, v = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 1, 30), indexing='ij')
    X = -.350 - .205 * u
    Yv = -.095 - .415 * v
    Z = float(Zb(-.35, .3)) - .120 + .012 * u + .012 * np.sin(v * np.pi) - .010 * u ** 2
    # moulded rib, dome and square boss
    Z = Z + .026 * np.exp(-(((X + .420) / .026) ** 2 + ((Yv + .225) / .024) ** 2) ** 1.5) + .024 * np.exp(-(((X + .455) / .040) ** 6 + ((Yv + .420) / .038) ** 6)) + .007 * np.exp(-((X + .50) / .006) ** 2)
    n = 30
    mesh('SnorkelFloor', np.stack([X, Yv, Z], -1).reshape(-1, 3), [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(25) for j in range(n - 1)], M.moulded, E_)
    bolt((-.462, -.420, float(Zb(-.35, .3)) - .092), .0085, mat=M.zinc)


def tanks():
    """battery and washer bottle on the right, small parts on the left"""
    box('Battery', (.215, .150, .185), (-.140, .512, .645), M.blackplastic, E_, .006)
    box('BatteryLid', (.222, .157, .022), (-.140, .512, .745), M.blackplastic, E_, .005)
    quad('BatteryLabel', (-.140, .512, .7566), .148, .205, (0, -1, 0), (1, 0, 0), image_mat('battery label', tex('battery'), rough=.35, coat=.5), E_)
    for y in (.565, .455):
        lathe('BatteryPost', [(0, .016), (.007, .016), (.0085, 0)], M.steel, E_, 24, 'z', loc=(-.045, y, .756))
        box('BatteryClamp', (.034, .022, .010), (-.043, y, .763), M.zinc, E_, .003)
    tube('BatteryCable', [(-.04, .455, .763), (-.01, .445, .770), (.03, .455, .745), (.06, .47, .66)], .0065, simple('red cable', (.42, .01, .01), .45), E_, 12)
    # washer bottle, two chambers and two yellow caps
    o = np.array([(-.500, .430), (-.330, .425), (-.275, .455), (-.275, .590), (-.360, .612), (-.500, .618)])
    rr = []
    for z, k in ((.44, .92), (.45, .97), (.52, 1.0), (.640, 1.0), (.664, .985), (.676, .94), (.679, .85)):
        c = o.mean(0)
        rr.append(np.c_[c + (fillet(o, .035) - c) * k, np.full(len(fillet(o, .035)), z)])
    loft('WasherTank', rr, M.tank, E_, smooth=60)
    for x, y, r in ((-.395, .515, .026), (-.312, .560, .018)):
        lathe('TankNeck', [(r * .80, -.01), (r * .80, .012)], M.tank, E_, 32, 'z', loc=(x, y, .680))
        lathe('TankCap', [(0, .022), (r * .8, .021), (r, .017), (r * 1.03, .004), (r * 1.03, 0)], M.yellow, E_, 40, 'z', loc=(x, y, .688))
        box('TankCapTab', (.012, r * 1.9, .007), (x, y, .711), M.yellow, E_, .002)
    # labels
    def on(ob, x, y, w, h, xd, mat, name):
        """lay a sticker on whatever part of ob lies under x, y"""
        _, p, n, _ = ob.ray_cast(Vector((x, y, 1.5)), Vector((0, 0, -1)))
        n = n if n.z > 0 else -n
        xd = Vector(xd)
        xd = (xd - n * xd.dot(n)).normalized()
        yd = n.cross(xd)
        quad(name, np.array(p + n * .0012), w, h, tuple(xd), tuple(yd), mat, E_)
    bpy.context.view_layer.update()
    W_ = {s: bpy.data.objects['InnerWing_' + s] for s in 'RL'}
    lab = image_mat('paper label', tex('label'), rough=.5)
    on(W_['R'], .300, .555, .070, .022, (0, -1, 0), lab, 'DataLabel')
    on(W_['R'], .335, .555, .070, .018, (0, -1, 0), lab, 'DataLabel')
    on(W_['L'], .315, -.560, .070, .026, (0, -1, 0), simple('teal label', (.03, .42, .36), .45), 'DataLabel')
    # left-hand side: ABS block, relay boxes, coolant bottle
    box('ABSblock', (.085, .105, .075), (.375, -.420, .765), M.cast, E_, .004)
    for k in range(6):
        lathe('ABSunion', [(0, .012), (.005, .012), (.006, .008), (.006, 0)], M.zinc, E_, 6, 'z', loc=(.350 + .026 * (k % 3), -.445 + .045 * (k // 3), .802))
        tube('ABSline', [(.350 + .026 * (k % 3), -.445 + .045 * (k // 3), .812), (.36 + .02 * (k % 3), -.45 + .04 * (k // 3), .842), (.43, -.40 + .03 * (k // 3), .846 - .004 * k), (.455, -.30, .845 - .006 * k)], .0027, M.steel, E_, 8)
    box('RelayBox', (.075, .11, .06), (.395, -.555, .805), M.blackplastic, E_, .006)
    box('RelayLid', (.080, .115, .012), (.395, -.555, .838), M.blackplastic, E_, .003)
    box('RelayBrown', (.030, .026, .034), (.310, -.610, .795), simple('brown relay', (.16, .045, .02), .4), E_, .003)
    lathe('HornL', [(0, -.012), (.032, -.010), (.036, 0), (.030, .010), (0, .012)], M.blacksatin, E_, 40, 'x', loc=(-.58, -.40, .52))


def slam_panel():
    """woven carbon cooling panel between the headlamps, latch, brackets, name plate"""
    h = lambda x, y: float(Zb(x, abs(y))) - .040
    fr = snap('T', spline([(-.728, 0), (-.726, .17), (-.724, .318), (-.722, .395), (-.700, .462), (-.660, .532), (-.605, .608), (-.556, .655)], .008))
    ft = np.vstack([(fr * [1, -1, 1])[::-1][:-1], fr])
    n = len(ft)
    rows = []
    for k in np.linspace(0, 1, 26):
        xr = -.490 + 0 * ft[:, 1]
        yb = ft[:, 1] * (1 - .02 * k)
        X = ft[:, 0] * (1 - k) + np.maximum(xr, ft[:, 0] + .012) * k
        base = Zb(X, np.abs(yb)) - .036
        Z = base - .022 * math.sin(math.pi * k) * (1 - (np.abs(yb) / .70) ** 4) - .010 * k + .004 * (k < .04)
        rows.append(np.stack([X, yb, Z], 1))
    V = np.vstack(rows)
    F_ = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(25) for j in range(n - 1)]
    # latch window
    keep = []
    for f in F_:
        c = V[f].mean(0)
        if -.672 < c[0] < -.632 and abs(c[1] - .010) < .052:
            continue
        keep.append(f)
    ob = mesh('CoolingPanel', V, keep, M.carbon, E_)
    ob.modifiers.new('s', 'SOLIDIFY').thickness = -.0018
    zl = h(-.65, 0)
    box('LatchPit', (.060, .120, .004), (-.652, .010, zl - .055), M.dark, E_, 0)
    for y in (-.025, .010, .044):
        box('LatchPart', (.034, .020, .030), (-.652, y, zl - .040), M.zinc if y == .010 else M.steel, E_, .004)
    tube('LatchHook', [(-.652, -.035, zl - .025), (-.655, .0, zl - .018), (-.652, .05, zl - .025)], .004, M.steel, E_, 10)
    box('SafetyCatch', (.050, .030, .018), (-.628, -.080, zl - .012), M.blacksatin, E_, .006, rot=(.0, -.2, 0))
    rn = np.array([0, 0, 1.0])
    pz = h(-.525, .23) - .012
    rbox('PanelPlate', (-.522, .235, pz + .001), .118, .030, .0025, .003, (0, -1, 0), (1, 0, .12), M.blackgloss, .0008, E_)
    quad('PanelPlateT', (-.522, .235, pz + .0038), .116, .029, (0, -1, 0), (1, 0, .12), image_mat('cooling plate', tex('cooling_panel'), rough=.25, metal=.6), E_)
    # brackets and bolts across the panel
    for y in (.520, .420, -.225, -.400, -.510):
        x = -.545
        z = h(x, y) - .012
        prism('PanelBracket', fillet([(-.026, -.018), (.026, -.022), (.026, .022), (-.026, .018)], .007), .005, M.steel if abs(y) > .45 else M.cast, E_, place((x, y, z), (1, 0, .10), (0, 1, 0)), .0015)
        bolt((x, y, z + .006), .0085, mat=M.blacksatin if abs(y) > .45 else M.steel)
    for y in (.20, -.02, .08, -.12):
        bolt((-.560, y, h(-.56, y) - .016), .0065, mat=M.badge_blue)
    # gold radiator bracket with its rubber bush
    prism('RadBracket', fillet([(-.052, -.018), (.030, -.026), (.052, -.020), (.052, .020), (.030, .026), (-.052, .018)], .010), .005, M.zinc, E_, place((-.470, .420, .7365), (1, 0, .02), (0, 1, 0)), .0015)
    lathe('RadBush', [(.0080, .012), (.020, .012), (.0225, .009), (.0225, 0)], M.rubber, E_, 40, 'z', loc=(-.448, .420, .7415))
    bolt((-.502, .420, .7405), .0070, mat=M.zinc)
    # rubber lip along the nose, bump stops, headlamp backs
    q = np.c_[ft[:, 0] + .006, ft[:, 1], Zb(ft[:, 0] + .006, np.abs(ft[:, 1])) - .026]
    tube('NoseSeal', q, .0085, M.rubber, E_, 12, .01, smooth_path=False)
    for s in (1, -1):
        lathe('BumpStop', [(0, .022), (.010, .021), (.0125, .016), (.0135, 0)], M.rubber, E_, 28, 'z', loc=(-.585, s * .565, h(-.585, .565) - .002))
        box('LampBack', (.115, .23, .07), (-.560, s * .560, .590), M.blackplastic, E_, .02, rot=(0, 0, -.45 * s))
        _, p, nn, _ = ob.ray_cast(Vector((-.548, s * .590, 1.5)), Vector((0, 0, -1)))
        rbox('LampTag', np.array(p) + [0, 0, .0022], .050, .036, .0005, .002, (.35 * s, -1, 0), (1, .35 * s, .1), M.yellow, 0, E_)


def bonnet_inner(L):
    """pressed inner frame for the bonnet with lightening holes, latch striker, insulation"""
    lp = snap('T', dense(fillet([(-.722, -.0), (-.715, .36), (-.655, .505), (-.545, .640), (-.10, .620), (.560, .620), (.520, .50), (.470, .0)], [0, .02, .04, .04, .06, .05, .05, 0]), .008))
    cl = snap('T', dense([(.470, 0), (-.722, 0)], .008))
    loop = J(lp, cl)
    loop[np.abs(loop[:, 1]) < 1e-6, 1] = 0
    hs = [fillet([(-.600, .065), (-.600, .330), (-.500, .490), (-.420, .065)], .035),
          fillet([(-.350, .065), (-.435, .500), (-.12, .530), (-.12, .065)], .035),
          fillet([(-.050, .065), (-.050, .535), (.18, .535), (.18, .065)], .035),
          fillet([(.245, .065), (.245, .535), (.475, .535), (.415, .065)], .035)]
    ob, info = panel('BonnetFrame', loop, D_TOP, .013, holes=[snap('T', dense(q, .008, True)) for q in hs], mat=M.paint, gap=0, roll=.006, flange=.010, offset=-.024, mirror='join', under=True, c='Bonnet')
    lp2 = snap('T', dense(fillet([(-.735, 0), (-.728, .375), (-.665, .520), (-.560, .668), (-.10, .637), (.600, .637), (.545, .50), (.478, 0)], .02), .010))
    cl = snap('T', dense([(.478, 0), (-.735, 0)], .010))
    loop = J(lp2, cl)
    loop[np.abs(loop[:, 1]) < 1e-2, 1] = 0
    panel('BonnetUnderside', loop, D_TOP, .016, mat=M.paint, gap=0, roll=.001, flange=0, offset=-.0085, mirror='join', under=True, c='Bonnet')
    z = float(Zb(-.66, 0)) - .024
    tube('BonnetStriker', [(-.655, .035, z), (-.655, .030, z - .034), (-.655, -.010, z - .036), (-.655, -.015, z)], .005, M.steel, 'Bonnet', 12)


def build(L):
    bay()
    brace()
    motor()
    intake()
    cold_side()
    tanks()
    slam_panel()
    bonnet_inner(L)


def rig_bonnet():
    """hinge empty at the back edge plus a prop rod that swings up with it"""
    h = bpy.data.objects.new('BonnetHinge', None)
    coll('Bonnet').objects.link(h)
    h.location = (.600, 0, .895)
    h.empty_display_size = .2
    bpy.context.view_layer.update()
    for o in list(coll('Bonnet').objects) + [bpy.data.objects.get('Bonnet')]:
        if o is None or o is h or o.parent:
            continue
        o.parent = h
        o.matrix_parent_inverse = h.matrix_world.inverted()
    # prop rod: stretches between a bush on the slam panel and a catch in the bonnet frame
    a = np.array([-.500, -.600, float(Zb(-.50, .60)) - .034])
    c = bpy.data.objects.new('PropRodCatch', None)
    coll('Bonnet').objects.link(c)
    c.empty_display_size = .03
    c.location = (-.160, -.585, float(Zb(-.16, .585)) - .030)
    c.parent = h
    c.matrix_parent_inverse = h.matrix_world.inverted()
    # modelled along +y at unit length so a Stretch To constraint can aim it
    rod = tube('PropRod', [(0, 0, 0), (0, 1, 0)], .0045, M.blacksatin, 'Bonnet', 12, .05, smooth_path=False)
    rod.location = a
    k = rod.constraints.new('STRETCH_TO')
    k.target, k.rest_length, k.volume = c, 1.0, 'NO_VOLUME'
    lathe('PropRodBush', [(0, .010), (.007, .009), (.009, 0), (.009, -.010)], M.rubber, E_, 20, 'z', loc=a)
    return h
