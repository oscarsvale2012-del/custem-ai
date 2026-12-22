"""19-inch forged 14-spoke wheels (seven pairs), tyres, drilled discs, red calipers."""
from lib import *
from materials import M, simple
import shape as S

RIM = .2413


def _spoke_wheel():
    """one wheel, axis = y, face towards +y, centre at the hub"""
    W = M.wheel
    lip = simple('machined lip', (.60, .60, .61), .16, 1.0, Coat_Weight=.5)
    # barrel and deep stepped lip  (radius, y)
    prof = [(.2585, .118), (.2590, .1215), (.2575, .1240), (.2545, .1240), (.2525, .1215), (.2500, .1140), (.2440, .1080), (.2405, .1000), (.2390, .088),
            (.2375, .060), (.2340, .048), (.2235, .044), (.2205, .040), (.2200, .030), (.2230, .010), (.2240, -.06), (.2300, -.10), (.2440, -.118), (.2570, -.120),
            (.2585, -.125), (.2560, -.128), (.2500, -.122), (.2360, -.108), (.2290, -.06), (.2285, .02), (.2330, .040), (.2440, .070), (.2470, .104), (.2540, .112)]
    mi = [1 if i < 8 else 0 for i in range(len(prof))]
    barrel = lathe('RimBarrel', prof, [W, lip], 'Wheels', 128, 'y', sharp=28, closed_prof=True, matidx=mi)
    parts = [barrel]
    # spoke pair -> 7x around
    V, F_ = [], []
    for k in range(7):
        base = 2 * math.pi * k / 7 + math.pi / 2
        for sgn in (-1, 1):
            rows = []
            for t in np.linspace(0, 1, 15):
                r = .066 + (.2275 - .066) * t
                ang = base + sgn * (.2360 * (1 - t) + .1600 * t)
                # width narrows to mid-spoke, swells to the root and the rim
                w = .0082 + .0125 * (1 - t) ** 3.0 + .0040 * t ** 5
                y = .058 - .010 * t + .012 * math.sin(math.pi * min(t * 1.0, 1)) * .4 - .006 * t ** 4
                d = .026 - .006 * t
                c, s = math.cos(ang), math.sin(ang)
                rad, tan = np.array([c, 0, s]), np.array([-s, 0, c])
                sec = [(-w, y - d), (-w * 1.12, y - .010), (-w * .98, y - .0022), (-w * .80, y), (w * .80, y), (w * .98, y - .0022), (w * 1.12, y - .010), (w, y - d)]
                rows.append([rad * r + tan * a + np.array([0, b, 0]) for a, b in sec])
            b0 = len(V)
            for q in rows:
                V += q
            for i in range(len(rows) - 1):
                for j in range(8):
                    m = (j + 1) % 8
                    F_.append([b0 + i * 8 + j, b0 + i * 8 + m, b0 + i * 8 + 8 + m, b0 + i * 8 + 8 + j])
            # foot pad on the rim step
            e = rows[-1]
    sp = mesh('Spokes', V, F_, W, 'Wheels')
    fix_normals(sp)
    autosmooth(sp, 40)
    bevel(sp, .0012, 2, 40)
    parts.append(sp)
    # hub disc with scalloped edge flowing into the spokes
    n = 280
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ph = (a - math.pi / 2) * 14 / (2 * np.pi)
    # spokes are nearly evenly spaced; scallops sit between them
    rr = .0905
    spk = []
    for k in range(7):
        for sgn in (-1, 1):
            spk.append(2 * math.pi * k / 7 + math.pi / 2 + sgn * .228)
    spk = np.array(spk)
    dd = np.min(np.abs((a[:, None] - spk[None] + np.pi) % (2 * np.pi) - np.pi), 1)
    rr = .086 + .020 * np.exp(-(dd / .100) ** 2)
    out = np.c_[rr * np.cos(a), rr * np.sin(a)]
    h0 = np.c_[.0585 * np.cos(a), .0585 * np.sin(a)]
    rows = []
    for (R, y) in ((out * .985, .030), (out, .046), (out * .995, .0565), (out * .975, .0585), (h0 * 1.06, .0600), (h0, .0592), (h0 * .975, .056), (h0 * .96, .034), (h0 * .5, .034)):
        rows.append(np.stack([R[:, 0], np.full(n, y), R[:, 1]], 1))
    hub = loft('Hub', rows, W, 'Wheels', smooth=32)
    parts.append(hub)
    lug = []
    for k in range(5):
        an = 2 * math.pi * k / 5 + math.pi / 2 + .3
        x, z = .0455 * math.cos(an), .0455 * math.sin(an)
        lug.append(lathe('LugSeat', [(.0135, .0345), (.0130, .0375), (.0108, .0380), (.0100, .0345)], W, 'Wheels', 24, 'y', loc=(x, 0, z)))
        lug.append(lathe('LugNut', [(0, .047), (.0055, .047), (.0060, .0485), (.0078, .0485), (.0088, .0465), (.0092, .034)], M.zinc, 'Wheels', 6, 'y', loc=(x, 0, z), sharp=20))
        a2 = an + math.pi / 5
        lug.append(lathe('HubPocket', [(.0062, .0350), (.0060, .0346), (0, .0346)], M.dark, 'Wheels', 20, 'y', loc=(.047 * math.cos(a2), 0, .047 * math.sin(a2))))
    parts += lug
    cap = lathe('CentreCap', [(.0335, .034), (.0335, .049), (.0320, .0520), (.0285, .0530), (.0275, .0505), (.0240, .0500), (.0235, .0525), (.0220, .0530), (.0212, .0515), (0, .0515)],
                M.chrome, 'Wheels', 72, 'y', sharp=25)
    parts.append(cap)
    parts.append(lathe('CapFace', [(0, .0518), (.0208, .0518)], M.blackgloss, 'Wheels', 48, 'y'))
    parts.append(text('CapVOLK', 'VOLK', .0150, .0003, M.gold, place((0, .0521, .0050), (-1, 0, 0), (0, 0, 1)), 'Wheels', 'Inter-BlackItalic.otf', sx=.95))
    parts.append(text('CapRACING', 'RACING', .0098, .0003, M.gold, place((0, .0521, -.0065), (-1, 0, 0), (0, 0, 1)), 'Wheels', 'Inter-BlackItalic.otf', sx=.95))
    # rivet-like pads where the spokes land on the lip step + rim lettering
    for ang in [2 * math.pi * k / 7 + math.pi / 2 + q * .160 for k in range(7) for q in (-1, 1)]:
        x, z = math.cos(ang), math.sin(ang)
        p = np.array([x * .2290, .0465, z * .2290])
        parts.append(box('SpokePad', (.020, .010, .0105), p, W, 'Wheels', .003, rot=(0, -(ang - math.pi / 2), 0)))
    for k, (tx, a0) in enumerate((('VOLK RACING', 128), ('RAYS ENGINEERING', 52), ('FORGED', 232), ('VOLK RACING', 308))):
        for i, ch in enumerate(tx):
            if ch == ' ':
                continue
            an = math.radians(a0 + (i - len(tx) / 2) * 2.35)
            rd = np.array([math.cos(an), 0, math.sin(an)])
            parts.append(text('RimText', ch, .0098, .0003, M.white, place(rd * .2290 + [0, .0468, 0], np.array([-rd[2], 0, rd[0]]), rd * .90 + np.array([0, .42, 0])), 'Wheels', 'Inter-Bold.otf'))
    return parts


def _tyre(width=.265, R=.334, rim=.2560):
    w = width / 2
    # one half section, bead -> tread centre
    half = [(rim - .004, w - .018), (rim + .002, w - .0095), (rim + .006, w - .0065), (rim + .010, w - .0085), (rim + .020, w - .0025), (rim + .034, w + .0015), (rim + .046, w + .0005),
            (rim + .056, w - .0030), (rim + .0655, w - .0095), (R - .0070, w - .0165), (R - .0030, w - .026), (R - .0012, w - .045), (R, 0)]
    pr = np.array(half + [(r, -y) for r, y in half[::-1][1:]])
    pr = spline(pr, .006)
    seg = 360
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    r = pr[:, 0][:, None] * np.ones(seg)
    y = pr[:, 1][:, None] * np.ones(seg)
    A = np.broadcast_to(a, r.shape)
    deep = np.zeros_like(r)
    crown = pr[:, 0] > R - .016
    v = y / w
    # circumferential grooves
    for g in (-.36, -.10, .16, .46):
        deep = np.maximum(deep, 1.0 * (np.abs(v - g) < .040))
    # directional diagonal sipes and shoulder blocks
    P = 60
    ph = (A * P / (2 * np.pi) + np.abs(v) * 2.4) % 1.0
    deep = np.maximum(deep, (ph < .17) * (np.abs(v) > .50))
    ph2 = (A * P / 2 / (2 * np.pi) - v * 2.0) % 1.0
    deep = np.maximum(deep, .8 * (ph2 < .09) * (np.abs(v) <= .46))
    fade = np.clip((pr[:, 0] - (R - .016)) / .006, 0, 1)[:, None] * crown[:, None]
    r = r - .0065 * deep * fade
    # sidewall ribs near the rim
    rr = pr[:, 0][:, None]
    r = r + 0
    V = np.stack([r * np.cos(A), y, r * np.sin(A)], -1).reshape(-1, 3)
    n = len(pr)
    F_ = [[i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j] for i in range(n - 1) for j in range(seg)]
    ob = mesh('Tyre', V, F_, M.tyre, 'Wheels')
    fix_normals(ob)
    autosmooth(ob, 32)
    parts = [ob]
    # raised sidewall lettering and rings
    sg = simple('tyre lettering', (.030, .030, .031), .5)
    for rr_, h in ((rim + .013, .0009), (rim + .052, .0008)):
        yy = np.interp(rr_, [q[0] for q in half[2:9]], [q[1] for q in half[2:9]])
        parts.append(lathe('TyreRing', [(rr_ - .0010, yy - .001), (rr_ - .0005, yy + h), (rr_ + .0005, yy + h), (rr_ + .0010, yy - .001)], sg, 'Wheels', 160, 'y'))
    for tx, a0, st in (('BRIDGESTONE', 125, 3.4), ('POTENZA', 305, 4.1), ('265/35ZR19', 215, 2.5), ('RE-71', 35, 3.8)):
        for i, ch in enumerate(tx):
            an = math.radians(a0 + (i - len(tx) / 2) * st)
            rd = np.array([math.cos(an), 0, math.sin(an)])
            rt = rim + .032
            parts.append(text('TyreText', ch, .017 if st > 3 else .012, .0006, sg, place(rd * rt + [0, w + .0012, 0], np.array([-rd[2], 0, rd[0]]), rd), 'Wheels', 'Inter-Black.otf', sx=1.15))
    return parts


def _brake(front=True):
    parts = []
    R = .1775 if front else .165
    hat = .098
    # drilled, slotted rotor: triangulated annulus with real holes
    n = 180
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    o = np.c_[R * np.cos(a), R * np.sin(a)]
    hi = np.c_[hat * np.cos(a), hat * np.sin(a)]
    hs = [hi]
    for k in range(36):
        for j, rr in enumerate(np.linspace(hat + .014, R - .012, 4)):
            if (k + j) % 2 == 0:
                an = 2 * np.pi * (k + j * .42) / 36
                b = np.linspace(0, 2 * np.pi, 9, endpoint=False)
                hs.append(np.c_[rr * math.cos(an) + .0036 * np.cos(b), rr * math.sin(an) + .0036 * np.sin(b)])
    M1 = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0], [0, 0, 0, 1.0]])
    for y in (-.004, -.026):
        T = M1.copy()
        T[1, 3] = y
        parts.append(prism('Rotor', o, .008, M.disc, 'Wheels', T, .0006, holes=hs))
    parts.append(lathe('RotorVane', [(R - .004, -.012), (R - .004, -.026)], M.iron, 'Wheels', 90, 'y'))
    parts.append(lathe('RotorHat', [(0, .022), (.066, .022), (.072, .019), (.076, .012), (.080, -.004), (.100, -.006), (.100, -.030)], M.cast, 'Wheels', 72, 'y'))
    return parts


def _caliper(front=True):
    """four-pot fixed caliper, sits behind the spokes"""
    parts = []
    R = .1775 if front else .165
    half = math.radians(34 if front else 27)
    r0, r1 = R - .062, R + .022
    rows = []
    for y, sc in ((.034, .90), (.031, .97), (.024, 1.0), (-.030, 1.0), (-.046, .98), (-.054, .9)):
        an = np.linspace(-half * sc, half * sc, 18)
        ro = r1 - (1 - sc) * .03
        ri = r0 + (1 - sc) * .03
        bump_ = .004 * np.cos(an / half * math.pi * 2)
        outer = np.c_[(ro + bump_) * np.cos(an), (ro + bump_) * np.sin(an)]
        inn = np.c_[ri * np.cos(an), ri * np.sin(an)]
        q = np.vstack([outer, inn[::-1]])
        rows.append(np.stack([q[:, 0], np.full(len(q), y), q[:, 1]], 1))
    ob = loft('CaliperBody', rows, M.caliper, 'Wheels', smooth=40)
    bevel(ob, .003, 3, 40)
    parts.append(ob)
    for an in (-.55, -.18, .18, .55) if front else (-.35, .35):
        rr = R - .018
        parts.append(lathe('CaliperPot', [(0, .0385), (.013, .0385), (.0155, .036), (.0160, .031)], M.caliper, 'Wheels', 32, 'y', loc=(rr * math.cos(an * .75), 0, rr * math.sin(an * .75))))
    for an in (-half * .86, half * .86):
        for rr in (r0 + .012, r1 - .010):
            parts.append(lathe('CaliperBolt', [(0, .037), (.005, .037), (.006, .035), (.006, .03)], M.steel, 'Wheels', 6, 'y', loc=(rr * math.cos(an), 0, rr * math.sin(an))))
    tx = 'brembo'
    for i, ch in enumerate(tx):
        an = (i - len(tx) / 2 + .5) * .112
        rd = np.array([math.cos(an), 0, math.sin(an)])
        parts.append(text('CaliperText', ch, .024, .0005, M.white, place(rd * (R - .018) + [0, .0392, 0], np.array([-rd[2], 0, rd[0]]), rd), 'Wheels', 'Inter-Bold.otf'))
    tube_ = tube('BrakeLine', [(r0 * .9, -.05, .10), (.10, -.07, .13), (.02, -.10, .16)], .005, M.hose, 'Wheels', 10)
    parts.append(tube_)
    return parts


def group(name, parts, c='Wheels'):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = .1
    coll(c).objects.link(e)
    for p in parts:
        p.parent = e
    return e


def join(parts, name):
    """bake modifiers and merge into one object so the four corners can share it"""
    dg = bpy.context.evaluated_depsgraph_get()
    import bmesh
    mats, bm = [], bmesh.new()
    for p in parts:
        ev = p.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev)
        me.transform(p.matrix_world)
        rem = []
        for m in p.data.materials:
            if m not in mats:
                mats.append(m)
            rem.append(mats.index(m))
        ix = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get('material_index', ix)
        if rem:
            ix = np.array(rem, np.int32)[np.clip(ix, 0, len(rem) - 1)]
        me.polygons.foreach_set('material_index', ix)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    out = bpy.data.meshes.new(name)
    bm.to_mesh(out)
    bm.free()
    for m in mats:
        out.materials.append(m)
    for p in parts:
        bpy.data.objects.remove(p, do_unlink=True)
    ob = bpy.data.objects.new(name, out)
    coll('Wheels').objects.link(ob)
    return ob


def build(steer=14.0):
    bpy.context.view_layer.update()
    whl = _spoke_wheel()
    ty = _tyre()
    bpy.context.view_layer.update()
    wheel = join(whl + ty, 'Wheel_FR')
    bf, cf = _brake(True), _caliper(True)
    br, cr = _brake(False), _caliper(False)
    bpy.context.view_layer.update()
    discF, calF, discR, calR = join(bf, 'Disc_FR'), join(cf, 'Caliper_FR'), join(br, 'Disc_RR'), join(cr, 'Caliper_RR')
    out = {}
    for nm, x, s, d, c, st, ca in (('FR', 0, 1, discF, calF, steer, 160), ('FL', 0, -1, discF, calF, steer, 160), ('RR', S.REAR_AXLE, 1, discR, calR, 0, 8), ('RL', S.REAR_AXLE, -1, discR, calR, 0, 8)):
        e = bpy.data.objects.new('Corner_' + nm, None)
        coll('Wheels').objects.link(e)
        # face plane: lip outer edge sits at y = .124 from the hub datum
        e.location = (x, s * (.742 if x == 0 else .752), S.WHEEL_R)
        e.rotation_euler = (0, 0, math.radians(st) + (0 if s > 0 else math.pi))
        for src, nmn, ry in ((wheel, 'Wheel_', math.radians({'FR': 0, 'FL': 23, 'RR': 14, 'RL': 37}.get(nm, 9))), (d, 'Disc_', 0), (c, 'Caliper_', None)):
            o = bpy.data.objects.new(nmn + nm, src.data)
            coll('Wheels').objects.link(o)
            o.parent = e
            if ry is None:
                # keep the caliper on the same side of the axle on both sides of the car
                ang = ca if s > 0 else 180 - ca
                o.rotation_euler = (0, -math.radians(ang), 0)
            else:
                o.rotation_euler = (0, ry, 0)
        out[nm] = e
    for o in (wheel, discF, calF, discR, calR):
        bpy.data.objects.remove(o, do_unlink=True)
    return out
