"""Tail: bumper, quad lamps, wing, badges, exhaust, diffuser."""
from body import *
from front import gtr_badge, match


def tail_ring(z, x_start, n=100, off=0.0):
    ang = np.linspace(0, 88, n)
    c = np.array([x_start - .02, 0.0])
    d = np.stack([np.cos(np.radians(ang)), np.sin(np.radians(ang)), 0 * ang], 1)
    o = np.stack([c[0] + d[:, 0] * 1.8, c[1] + d[:, 1] * 1.8, np.full(n, z)], 1)
    P, h = S.raycast(o, -d, 1.8, step=.01)
    P[0, 1] = 0
    N_ = S.normal(P)
    N_[:, 2] = 0
    N_ /= np.linalg.norm(N_, axis=1, keepdims=True)
    return P + off * N_, N_


def align(ob, p, n):
    """turn an x-axis lathe so its -x end looks along n"""
    q = Vector(np.asarray(-n, float)).to_track_quat('X', 'Z')
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = q
    ob.location = p


def bumper():
    P = M.paint
    top = snap('R', spline([(0, .6045), (.346, .6045), (.55, .6035), (.70, .5995), (.765, .5925)], .005))
    side = snap('S', spline([(3.545, .5885), (3.44, .5705), (3.303, .5485), (3.19, .5255), (3.05, .4995), (2.965, .4845)], .005))
    rx, rz, rr = S.ARCH_R
    a1 = math.degrees(math.atan2(.4845 - rz, .315))
    arch = snap('S', arc(rx, rz, rr, a1, -17, 40))
    br, _ = tail_ring(.232, arch[-1][0])
    c0 = snap('R', dense([(0, .232), (0, .392)], .005))
    rec = fillet([(0, .392), (.176, .392), (.190, .404), (.196, .566), (.184, .578), (0, .578)], [0, .008, .008, .008, .008, 0])
    r3 = snap('R', dense(rec, .005))
    c1 = snap('R', dense([(0, .578), (0, .6045)], .005))
    loop = J(top, side, arch, br[::-1], c0, r3, c1)
    loop[np.abs(loop[:, 1]) < 2e-3, 1] = 0
    rf = snap('R', dense(fillet([(.500, .322), (.680, .325), (.680, .351), (.500, .349)], .006), .004, True))
    ob, info = panel('RearBumper', loop, D_TAIL, .0075, mat=P, gap=.004, flange=.016, mirror='join', holes=[rf], edge_h=.005,
                     lines=[tail_ring(z, 2.98, 240)[0] for z in (.2995, .3015, .3035)])
    b, nn, O, _ = info['rims'][1]
    panel('RearReflector', rf, D_TAIL, .008, mat=simple_red(), gap=.001, roll=.002, flange=.01, offset=-.001)
    # plate recess
    rf_ = np.vstack([r3, (r3 * [1, -1, 1])[::-1][1:-1]])
    t = rf_ * [0, .97, 1] + [3.690, 0, 0]
    wall('PlateRecess', [rf_, rf_ - [.004, 0, 0], t], P, mirror=False, cap=True)
    pl = fillet([(-.165, -.0825), (.165, -.0825), (.165, .0825), (-.165, .0825)], .010)
    prism('PlateRear', pl, .0016, M.white, 'Rear', place((3.6925, 0, .484), (0, 1, 0), (0, 0, 1)), .0006)
    g = simple_green()
    text('PlateNo', 'BNR 34', .098, .0008, g, place((3.6942, 0, .468), (0, 1, 0), (0, 0, 1)), 'Rear', 'InterDisplay-Bold.otf', bev=.0004, sx=.80)
    text('PlateTop', 'SKYLINE', .024, .0008, g, place((3.6942, 0, .542), (0, 1, 0), (0, 0, 1)), 'Rear', 'Inter-Bold.otf', spacing=1.3)
    for y in (-.115, .115):
        lathe('PlateBolt', [(0, .004), (.005, .003), (.006, 0)], M.steel, 'Rear', 16, 'x', loc=(3.694, y, .545))
    for y in (-.06, .06):
        box('PlateLamp', (.016, .040, .008), (3.704, y, .574), M.blacksatin, 'Rear', .003)


def simple_red():
    from materials import simple
    return simple('red reflector', (.45, .003, .004), .12, Coat_Weight=1.0)


def simple_green():
    from materials import simple
    return simple('plate green', (.004, .09, .035), .4)


def lamps(rims):
    """quad round lamps: chrome ring, red dome, bright outer annulus and a second inner ring"""
    glow = emit('tail glow', (1.0, .012, .008), 2.6)
    dim = emit('tail glow dim', (1.0, .010, .006), .8)
    for (b, nn, O, _), (r, amber) in zip(rims, ((.083, False), (.067, True))):
        c = b.mean(0)
        n = nn.mean(0)
        n /= np.linalg.norm(n)
        for s, nm in ((1, 'R'), (-1, 'L')):
            mir = np.array([1, s, 1])
            wl = [b * mir, (b - nn * .010) * mir, (c + (b - c) * .985 - n * .046) * mir]
            wall('LampWell', wl, M.blackgloss, 'Rear', mirror=False, cap=True, capmat=M.dark)
            R = r - .004
            q = c * mir
            m = n * mir

            def L(name, prof, mat, seg=72, **k):
                ob = lathe(f'{name}_{nm}', prof, mat, 'Rear', seg, 'x', **k)
                align(ob, q, m)
                return ob
            L('LampRing', [(R - .008, .010), (R - .007, .0015), (R - .004, -.0010), (R - .001, .0015), (R, .010)], M.chrome)
            L('LampLens', [(0, -.0045), (.4 * R, -.0040), (.8 * R, -.0010), (R - .0085, .0028), (R - .0075, .010)], M.redlens)
            L('LampBowl', [(R - .010, .012), (R - .016, .026), (.70 * R, .030), (.62 * R, .016), (.60 * R, .016), (.55 * R, .028), (.30 * R, .034), (0, .036)], M.reflector)
            L('LampGlow', [(.66 * R, .0245), (.86 * R, .0245)], glow)
            L('LampSep', [(.60 * R, .004), (.625 * R, .003), (.64 * R, .004), (.64 * R, .018), (.60 * R, .018)], M.blackgloss)
            if amber:
                L('LampInner', [(0, .012), (.56 * R, .014)], M.reflector)
                L('LampAmber', [(0, .004), (.3 * R, .005), (.585 * R, .009)], M.amberlens)
            else:
                L('LampInner', [(0, .0265), (.50 * R, .0265)], dim)
            for k in range(20):
                a = 2 * math.pi * k / 20
                # LED-style optics in the outer annulus
            L('LampLogo', [(0, -.0050), (.0035, -.0049)], M.reflector, 16)


def wing():
    """boot-mounted GT-R wing with bulb end plates"""
    P = M.paint
    z0, xc = 1.088, 3.300

    def foil(x0, chord, z, th, y):
        t = np.linspace(0, np.pi, 18)
        u = .5 * (1 - np.cos(t))
        yt = 5 * th * (.2969 * np.sqrt(u) - .126 * u - .3516 * u ** 2 + .2843 * u ** 3 - .1015 * u ** 4) + .0012 * u
        cam = -.018 * np.sin(np.pi * u) + .030 * u ** 2
        up = np.c_[x0 + chord * u, z + chord * (cam + yt)]
        lo = np.c_[x0 + chord * u, z + chord * (cam - yt)]
        r = np.vstack([up, lo[::-1][1:-1]])
        return np.stack([r[:, 0], np.full(len(r), y), r[:, 1]], 1)
    ys = np.linspace(-.645, .645, 41)
    rings = [foil(3.205 + .016 * (y / .645) ** 2, .185 - .008 * (y / .645) ** 2, z0 + .006 * math.cos(y * 2.2), .085, y) for y in ys]
    loft('WingBlade', rings, P, 'Rear', smooth=50)
    for s, nm in ((1, 'R'), (-1, 'L')):
        # end plate: teardrop seen from the side, swelling outwards
        rr = []
        t = np.linspace(0, 2 * np.pi, 56, endpoint=False)
        for dy, sc in [(-.016, .05), (-.0155, .45), (-.012, .74), (-.005, .90), (.004, .985), (.013, 1.0), (.022, .985), (.031, .93), (.039, .82), (.0455, .62), (.0495, .34), (.0505, .05)]:
            # nose (front, -x) tapers to a point, tail is a fat round bulb kicked upwards
            u = .5 * (1 - np.cos(t))
            half = .0475 * (np.sin(np.clip(u, 0, 1) ** 1.25 * np.pi) ** .62) * (.30 + .70 * u ** .8)
            half = np.maximum(half, .0075 * np.sin(u * np.pi) ** .25)
            mid = .004 + .010 * u
            x = 3.196 + .259 * u
            z = z0 + mid + np.where(np.sin(t) >= 0, 1, -1) * half
            cx, cz = 3.355, z0 + .012
            rr.append(np.stack([cx + (x - cx) * sc, np.full(56, s * (.650 + dy)), cz + (z - cz) * sc ** .9], 1))
        subsurf(loft('WingEnd_' + nm, rr, P, 'Rear', smooth=180), 1)
        # stand
        st = []
        for h in np.linspace(0, 1, 14):
            z = .945 + h * (z0 - .945 + .002)
            flare = .020 * (1 - h) ** 5 + .020 * h ** 7
            c0 = 3.105 + .085 * h ** 1.3
            c1 = 3.285 + .045 * h ** 1.6
            w = .019 + flare
            t = np.linspace(0, 2 * np.pi, 36, endpoint=False)
            cx, hx = (c0 + c1) / 2, (c1 - c0) / 2 + flare
            sg = lambda q, e: np.sign(q) * np.abs(q) ** e
            st.append(np.stack([cx + hx * sg(np.cos(t), .75), s * (.455 + .012 * h) + w * sg(np.sin(t), .9), np.full(36, z)], 1))
        loft('WingStand_' + nm, st, P, 'Rear', smooth=80)
    # third brake light on the parcel shelf edge of the wing
    box('HighBrakeLens', (.010, .30, .012), (3.372, 0, z0 + .004), simple_red(), 'Rear', .003)


def details():
    Xt = lambda y, z: snap('R', [(y, z)])[0]
    # boot badges
    p = Xt(-.225, .800)
    n = S.normal(p[None])[0]
    up = np.array([0, 0, 1.0]) - n[2] * n
    text('Badge_SKYLINE', 'SKYLINE', .046, .0018, M.chrome, place(p + n * .0012, np.cross(up, n), up), 'Rear', 'InterDisplay-BlackItalic.otf', bev=.0002, sx=1.08, spacing=1.05)
    p = Xt(.225, .800)
    n = S.normal(p[None])[0]
    up = np.array([0, 0, 1.0]) - n[2] * n
    xd = np.cross(up, n)
    xd /= np.linalg.norm(xd)
    gtr = text('Badge_GT', 'GT', .054, .0018, M.chrome, place(p + n * .0012 - xd * .028, xd, up), 'Rear', 'Inter-BlackItalic.otf', bev=.0006, sx=1.05)
    text('Badge_R', 'R', .054, .0018, M.badge_red, place(p + n * .0012 + xd * .038, xd, up), 'Rear', 'Inter-BlackItalic.otf', bev=.0006, sx=1.05)
    prism('Badge_dash', [(-.0060, -.0042), (.0048, -.0042), (.0062, .0042), (-.0046, .0042)], .0022, M.badge_red, 'Rear', place(p + n * .0012 + xd * .0125, xd, up), .0004)
    # key barrel
    p = Xt(0, .700)
    ob = lathe('BootLock', [(0, -.003), (.007, -.003), (.0085, -.004), (.012, -.0025), (.013, .004)], M.chrome, 'Rear', 32, 'x')
    align(ob, p, S.normal(p[None])[0])
    # exhaust: big single outlet on the right
    c = (3.60, .455, .222)
    lathe('ExhaustTip', [(.050, -.42), (.050, .085), (.0535, .098), (.0570, .100), (.0575, .094), (.0545, .080), (.0545, -.42)], M.steel, 'Rear', 64, 'x', loc=c)
    lathe('ExhaustInside', [(.0495, .060), (.040, -.05), (.0, -.06)], M.dark, 'Rear', 48, 'x', loc=c)
    lathe('ExhaustCan', [(0, -.52), (.085, -.52), (.095, -.50), (.095, -.06), (.085, -.04), (.052, -.03)], M.steel, 'Rear', 48, 'x', loc=c)
    # carbon diffuser with fins
    xs = np.linspace(2.98, 3.655, 14)
    V, F_ = [], []
    for i, x in enumerate(xs):
        t = (x - 2.98) / .675
        z = .150 + .085 * t ** 1.5
        for y in (-.34, .34):
            V.append((x, y, z))
    F_ = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(len(xs) - 1)]
    ob = mesh('Diffuser', V, F_, M.carbon, 'Rear')
    m = ob.modifiers.new('s', 'SOLIDIFY')
    m.thickness = .004
    for y in (-.34, -.205, -.07, .07, .205, .34):
        o = [(2.98, .148), (3.655, .238), (3.672, .215), (3.655, .165), (3.55, .138), (3.0, .128)]
        prism('DiffuserFin', fillet(o, .010), .0045, M.carbon, 'Rear', place((0, y + .002, 0), (1, 0, 0), (0, 0, 1)), .001)
