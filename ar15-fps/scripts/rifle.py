"""The rifle, suppressor, folding foregrip and magazine. Outlines are traced from the photo (4.22 px per mm)."""
from kit import *

ZR = 28.5                                    # top of the rail
UP_SLOTS = [-14 - 10.008 * k for k in range(13)]
HG_SLOTS = [7.2 + 10.008 * k for k in range(37)]


def upper():
    half = [(7.8, 23), (10.5, 21.8), (14.2, 17.5), (16.3, 9.5), (16.3, -6), (15.2, -11.8)]
    body = front(rnd([(-x, z) for x, z in half[::-1]] + half, 1.2, 1.5), -180, 0)
    body += rail(-180, 0, UP_SLOTS, depth=7)
    body += side(rnd(rrect(-95, -9, -9.5, 13.5), 2.2), 12, 17.6)                       # raised port frame
    body += side(rnd([(-180, 6), (-128, 6), (-118, 0), (-118, -9), (-180, -10)], 3), 12, 17.0)
    # shell deflector
    d = M.hull_points(np.array([(15, -117, 18.5), (15, -117, 1), (17, -116, 17), (17, -116, 2), (26.5, -99, 14.5), (26.5, -99, 3.5),
                                (26.5, -94.5, 14.5), (26.5, -94.5, 3.5), (18, -90.5, 18), (18, -90.5, 1.5), (14, -90.5, 19), (14, -90.5, 0)], np.float64))
    body += d
    # forward-assist housing
    a, b = np.array([13., -124, 1]), np.array([24.5, -173, -2])
    body += M.hull(rod(a, b, 6.6, 8.2, 32) + M.sphere(5, 20).translate((12, -121, 1)))
    # rear lugs, barrel flange
    body += box(-9, 9, -190, -170, 0, 10) - cy(11.2, -195, -165, 0, 2)
    body += cy(17.2, -9, 0)
    # hollow: carrier bore, charging-handle channel, gas key slot, port
    body -= cy(12.9, -200, -6) + cy(9, -10, 5)
    body -= box(-6.4, 6.4, -200, -26, 0, 20.5) + box(-9.5, 9.5, -200, -168, 14, 20.5)
    body -= side(rrect(-90.5, -14.5, -6.4, 9.8, 2.4), 5, 30)
    body -= rev([(0, 0), (6.7, 0), (6.7, 60), (0, 60)], 'y').transform(_frame(b, b - a)[:3])
    add('Upper', body, 'anod')
    n = (b - a) / np.linalg.norm(b - a)
    btn = rev([(0, -30), (6.2, -30), (6.2, 8), (7.6, 9), (7.6, 12.5), (6.8, 13.6), (3.5, 12.6), (0, 12.2)], 'y', seg=40)
    btn -= union([box(-8, 8, 13.0, 15, z - .35, z + .35) for z in np.arange(-6, 7, 1.5)])
    add('ForwardAssist', btn.transform(_frame(b, n)[:3]), 'phos')
    # dust cover, hanging open
    dc = side(rrect(-91.5, -13.5, -29, -9.6, 2.5), 17.2, 18.6)
    dc += side(rrect(-89, -57.5, -26, -12.5, 2), 18.3, 19.7) + side(rrect(-45, -15.5, -26, -12.5, 2), 18.3, 19.7)
    dc += side(rrect(-54.5, -49.5, -26.6, -13.5, 1.2), 18, 20.6) + cx(1.6, 15.4, 17.6, -52, -24.5)
    dc += union([cy(2.1, a_, b_, 17.4, -8.6, seg=20) for a_, b_ in ((-91, -79), (-66, -40), (-28, -14))])
    add('DustCover', rot(dc, (17.4, 0, -8.6), 'y', -9), 'anod', 'DustCover')
    rodm = cy(1.15, -96, -7, 17.4, -8.6, seg=16)
    t = np.linspace(0, 7 * 2 * np.pi, 110)
    rodm += chain(np.c_[17.4 + 1.75 * np.cos(t), -78 + t / t[-1] * 11, -8.6 + 1.75 * np.sin(t)], .42, 6)
    rodm += side(rrect(-98, -94, -12, -5.5, 1), 14, 19.2) + side(rrect(-10, -6, -12, -5.5, 1), 14, 19.2)
    add('DustRod', rodm, 'phos')


def _frame(o, d):
    d = np.asarray(d, float) / np.linalg.norm(d)
    u = np.cross(d, [0, 0, 1.0])
    u /= np.linalg.norm(u)
    v = np.cross(u, d)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = u, d, v, o
    return m


def bolt():
    b = cy(12.5, -168, -34) + cy(9.4, -34, -22, seg=48)
    b += box(-4.2, 4.2, -112, -70, 8, 17.6)                                       # gas key
    b += cy(3.4, -72, -56, 0, 14.6, seg=24)
    b -= box(9.6, 14, -104, -60, -8, -3)                                          # carrier flats seen through the port
    b -= union([box(11.2, 14, y - 1.1, y + 1.1, -4, 9) for y in np.arange(-108, -92, 3.4)])   # forward-assist notches
    b -= box(8.4, 14, -57, -38, -1.8, 5.6)                                        # cam slot
    b += cx(3.3, 6, 10.6, -48, 2, seg=24)
    b += box(5, 9.8, -34, -22.4, -3, 3)                                           # extractor
    b -= union([rod((0, -30, 0), (14 * math.cos(q), -30, 14 * math.sin(q)), 1.0) for q in ()] or [cy(3, -23, -20, 0, 0)])
    add('BoltCarrier', b, 'chrome', 'Bolt')
    c = box(-5.6, 5.6, -182, -28, 10.8, 19.6) - box(-3.4, 3.4, -176, -20, 9, 16.2)
    wing = [(-5.6, -178), (-9, -180.5), (-24, -180.8), (-26.5, -183), (-26.5, -188.5), (-24.5, -191), (-9, -191), (-6, -189.4), (6, -189.4), (9, -191), (24.5, -191), (26.5, -188.5), (26.5, -183), (24, -180.8), (9, -180.5), (5.6, -178)]
    w = top(rnd(wing, 1.4, 1), 14.4, 25.2)
    w -= box(-4.6, 4.6, -193, -186.5, 21.5, 27)
    w -= union([box(s * x - .55, s * x + .55, -192.5, -189.9, 13, 27) for s in (1, -1) for x in np.arange(11, 25, 2.1)])
    w -= union([box(s * x - .55, s * x + .55, -182, -180, 13, 27) for s in (1, -1) for x in np.arange(11, 25, 2.1)])
    add('ChargingHandle', c + w, 'anod', 'Charge')
    l = top(rnd([(-8.5, -181.6), (-12, -177), (-15, -176.4), (-16.5, -178.4), (-22, -180.2), (-26.8, -183.6), (-26.8, -188), (-22, -187.6), (-9, -187.6)], .8), 16.2, 23.4)
    add('ChargingLatch', l + cz(1.7, 14, 25.6, -11, -184.5, seg=20), 'phos', 'Charge')


def lower():
    prof = rnd([(-14.8, -11.9), (14.8, -11.9), (14.8, -17.5), (11.4, -21.8), (11.2, -56), (-11.2, -56), (-11.4, -21.8), (-14.8, -17.5)], .8, 1)
    out = rnd([(-197, -11.9), (-74, -11.9), (-74, -51), (-138, -51.6), (-168, -52), (-171.5, -45), (-178, -38.5), (-186, -34.8), (-197, -34)], .6)
    b = front(prof, -200, -70) ^ side(out, -20, 20)
    # magazine well with the raised lip of the photo
    mw = side(rnd([(-79, -11.9), (-11, -11.9), (-11, -68.6), (-79, -80.4)], .8), -15.2, 15.2)
    lip = side(cs([(-79.4, -76.4), (-10.4, -64.4), (-10.4, -69), (-79.4, -81)]), -16.3, 16.3)
    b += M.batch_hull([(mw ^ box(-20, 20, -85, 0, -90, -10)).trim_by_plane((0, 0, -1), 9)]) ^ side(cs([(-79, -11.9), (-11, -11.9), (-11, -68.6), (-79, -80.4)]), -15.2, 15.2)
    b += lip
    b += cx(6.4, -14.2, 14.2, -5, -21.4) + side(rnd([(-14, -11.9), (-1, -11.9), (1.4, -21.4), (-5, -27.8), (-14, -36)], 1), -12.8, 12.8)
    # rear tower
    tower = M.hull(cy(17.2, -198, -184, 0, -1) + box(-13.2, 13.2, -198, -184, -31, -12))
    b += tower - box(-10.5, 10.5, -200, -183, 12.5, 30)
    b += M.batch_hull([box(-13.2, 13.2, -186, -184, -31, -12), box(-11.2, 11.2, -176, -174, -31, -12)])
    # hollows
    b -= cy(13.2, -200, -178, 0, -1) + box(-8.6, 8.6, -182, -92, -46, -8)
    b -= side(cs([(-75.6, 0), (-14, 0), (-14, -90), (-75.6, -90)]), -11.75, 11.75)
    b -= M.batch_hull([side(cs([(-76.6, -83), (-13, -72), (-13, -66), (-76.6, -76)]), -12.9, 12.9), side(cs([(-75.6, -78), (-14, -67), (-14, -60), (-75.6, -70)]), -11.75, 11.75)])
    # trigger guard
    hole = smooth([(-121, -51.5), (-106, -51.2), (-92, -51.5), (-84.5, -55.5), (-81.2, -62), (-81.4, -69), (-85, -76), (-90, -79.2), (-106, -79.7), (-120, -79.4), (-127, -73), (-130.6, -65), (-130, -58), (-126, -53)], 5)
    g = rnd([(-140, -50), (-76, -50), (-76, -82.4), (-86, -82.6), (-124, -82.8), (-140, -83.5)], .6) - cs(hole)
    b += side(g, -6.6, 6.6)
    # right side: magazine-release fence, rib, bolt-stop boss; left side: boss and recess
    b += side(rnd([(-94, -30), (-73.5, -30), (-73.5, -48), (-77.5, -52.4), (-94, -52.4)], 2.4) - rnd([(-91.6, -31), (-77.4, -31), (-77.4, -46.8), (-79.4, -49.8), (-91.6, -49.8)], 1.6), 10, 16.4)
    b += side(rrect(-72, -65.6, -61, -30, 3), 14, 16.9)
    b += both(cx(5.6, 10, 12.1, -147.5, -36.6)) + both(cx(5.4, 10, 13.2, -168, -23.4)) + both(cx(6.4, 12, 15.4, -5, -21.4))
    b += side(rrect(-92, -72, -47, -36, 4), -14.2, -10) - side(rrect(-89.5, -75, -44.4, -38.6, 2.4), -15, -12)
    b += side(rnd([(-84, -13), (-70, -13), (-70, -26), (-84, -26)], 2), -17.6, -13)
    b -= side(cs([(-80.6, -10), (-73.4, -10), (-73.4, -40), (-80.6, -40)]), -18, -15.9)
    b -= side(rrect(-92, -76, -48, -31, 1), 11.9, 20)
    add('Lower', b, 'anod_low')
    # pins and controls
    pins = [both(rev([(0, 0), (3.7, 0), (3.7, 13.9), (3.1, 14.5), (1.6, 14.5), (1.2, 13.6), (0, 13.6)], 'x', (0, -168, -23.4), 32)),
            both(rev([(0, 0), (4.3, 0), (4.3, 15.9), (3.6, 16.6), (1.8, 16.6), (1.4, 15.7), (0, 15.7)], 'x', (0, -5, -21.4), 32))]
    pins += [both(rev([(0, 0), (1.95, 0), (1.95, 11.35), (1.5, 11.75), (0, 11.75)], 'x', (0, y, z), 24)) for y, z in ((-107.5, -30.8), (-121.5, -38.2))]
    pins += [cx(1.25, -17.8, -10, -77, -29, seg=16)]
    add('Pins', pins, 'phos')
    sel = cx(4.7, -13.4, 13.3, -147.5, -36.6) - side(cs([(-148, -33.5), (-147, -33.5), (-147, -39.7), (-148, -39.7)]), 12.6, 14)
    lev = M.batch_hull([cx(5.2, -16.4, -13, -147.5, -36.6), cx(2.7, -17.2, -13.2, -147.5, -20.4, seg=32)])
    lev -= union([box(-20, -16.6, -152, -143, z - .4, z + .4) for z in np.arange(-22.5, -18, 1.4)])
    add('Selector', sel + lev, 'phos', 'Selector')
    tr = smooth([(-114, -46), (-117.4, -54), (-118.6, -61), (-117.6, -68), (-114.6, -74), (-110.2, -78.4), (-109, -77.2), (-111.8, -72), (-113.4, -66), (-113.4, -60), (-111.4, -54), (-107, -46)], 5)
    add('Trigger', side(tr, -3.7, 3.7), 'phos', 'Trigger')
    mr = side(rrect(-90.4, -78.4, -48.2, -32, 2.2), 10, 17.2)
    mr -= union([side(rrect(-88.6, -80.2, z - .45, z + .45, .3), 16.4, 18) for z in np.arange(-46, -33, 1.9)])
    add('MagRelease', mr, 'phos', 'MagRelease')
    add('MagCatch', side(rrect(-89, -75.5, -44, -39, 2), -14.9, -10), 'phos', 'MagRelease')
    bc = side(rnd([(-83.6, -11.5), (-70.6, -11.5), (-69.8, -22), (-74, -27), (-73.6, -35), (-76, -38.4), (-79.4, -38.4), (-81, -35), (-80.4, -27), (-84.4, -22)], 1.6, 1.4), -20.6, -16.9)
    bc -= union([side(cs([(-85, z - .4), (-69, z - .4), (-69, z + .4), (-85, z + .4)]), -22, -19.9) for z in np.arange(-20.4, -12.4, 1.7)])
    bc += box(-17.5, -15, -80, -74, -34, -22)
    add('BoltCatch', bc, 'phos', 'BoltCatch')


def buffer_stock():
    e = side(rrect(-200.6, -198, -20, 16.2, 2), -17.8, 17.8) ^ cy(18.4, -205, -190, 0, -1.5)
    n = cy(17.6, -208.6, -200.6, 0, -1) - union([rot(box(-2.2, 2.2, -210, -204.4, 15.6, 20), (0, 0, -1), 'y', a) for a in range(0, 360, 45)])
    n -= rev([(17.0, -204.2), (19, -204.2), (19, -203.6), (17.0, -203.6)], 'y', (0, 0, -1))
    add('CastleNut', e + n, 'phos')
    t = cy(14.55, -390, -200, 0, -1)
    t += front(rnd([(-6.4, -10), (6.4, -10), (6.4, -20), (-6.4, -20)], 1), -384, -209)
    t -= union([rev([(13.95, y - .5), (16, y - .5), (16, y + .5), (13.95, y + .5)], 'y', (0, 0, -1)) for y in (-213, -216, -219)])
    t -= union([cz(3.6, -24, -15, 0, y, seg=24) for y in np.arange(-370, -220, 19)])
    add('BufferTube', t, 'anod')
    # stock: cheek body
    p = [(-28.4, -16), (-24.6, -7), (-19.6, 3.5), (-13.4, 10.4), (-6, 13.3), (6, 13.3), (13.4, 10.4), (19.6, 3.5), (24.6, -7), (28.4, -16), (27.2, -21), (15.2, -28.6), (-15.2, -28.6), (-27.2, -21)]
    ch = front(rnd(p, 3.2), -397, -221)
    ch ^= side(rnd([(-398, 14), (-221, 14), (-221, -17), (-229.6, -30), (-398, -30)], 2), -40, 40)
    ch += front(rnd(p, 3.2).scale((1.035, 1.03)), -397, -390) ^ box(-40, 40, -398, -389, -24, 20)
    ch -= cy(15.0, -386, -200, 0, -1) + front(rrect(-7, 7, -21, -5), -386, -200)
    ch -= both(side(rrect(-383.8, -381, -5, 3, 1.3), 18, 40))
    ch -= both(cy(5.4, -400, -388, 21.4, -15, seg=32))
    # lower frame with the sling slots, triangular recess and QD socket
    fr = rnd([(-396, -24), (-226, -24), (-228, -29), (-236.5, -49.8), (-252, -50), (-262, -44), (-300, -44), (-330, -74), (-376, -110.5), (-393, -110.5)], 2.5, 3)
    f = side(fr, -13.4, 13.4)
    tri = rnd([(-381.5, -36), (-339, -71), (-374, -101), (-381, -101)], 2)
    f -= both(side(tri, 5.4, 20)) + both(side(rnd([(-352, -39), (-306, -39), (-334, -65.5)], 2.5), 9.6, 20))
    f -= side(rrect(-366.5, -330, -36.4, -31, 2.4), -20, 20)
    sl = M.batch_hull([cx(2.5, -20, 20, -369, -94), cx(2.5, -20, 20, -345.5, -72.5)])
    f -= sl
    f += cx(10.2, -13.9, 13.9, -357.3, -51)
    f -= cx(4.75, -20, 20, -357.3, -51) + both(cx(8.2, 13.2, 20, -357.3, -51))
    f -= both(side(rrect(-276.5, -272.6, -39, -29, .6), 11.8, 20)) + both(side(rrect(-265.8, -262, -39, -29, .6), 11.8, 20))
    f -= both(side(rnd([(-258, -31), (-233, -31), (-239, -45), (-252, -45)], 1.4), 12.7, 20))
    s = ch + f
    s -= cy(15.0, -386, -200, 0, -1) + front(rrect(-7, 7, -21, -5), -386, -200)
    add('Stock', s, 'poly', tex='Furniture')
    lv = rnd([(-251.6, -47), (-255, -43.5), (-264, -39.6), (-306, -39.6), (-330, -66), (-329, -78.6), (-324, -82), (-319.5, -80), (-300, -59), (-292, -54), (-253, -54)], 2)
    lv = side(lv, -10.4, 10.4)
    lv = lv - both(side(rnd([(-322, -76), (-326, -68), (-306, -45), (-268, -45), (-262, -49.5), (-294, -49.5), (-303, -55)], 1.5), 9.4, 12))
    add('StockLever', lv, 'poly', tex='Furniture')
    pin = cz(4.6, -62.6, -50, 0, -270) - union([box(-6, 6, -270 + d - .4, -270 + d + .4, -64, -62) for d in (-2.6, -.9, .9, 2.6)])
    add('StockPin', pin + union([cz(5.2, z, z + 1.1, 0, -270) for z in (-61, -58.6, -56.2)]), 'phos', tex='Furniture')
    bp = rnd([(-396.6, 11.2), (-401, 9.6), (-404.6, 5), (-406.4, -4), (-405.6, -24), (-402, -60), (-397.4, -92), (-394, -109), (-391, -113), (-379.5, -113), (-379.5, -109), (-385.5, -80), (-389.4, -40), (-390.6, -20), (-392, 9)], 1.6)
    pad = side(bp, -30, 30)
    pw = rnd([(-11, 12), (11, 12), (18.5, 4), (24, -10), (25.6, -18), (21, -26), (16.6, -34), (15.4, -70), (14.6, -106), (11, -114), (-11, -114), (-14.6, -106), (-15.4, -70), (-16.6, -34), (-21, -26), (-25.6, -18), (-24, -10), (-18.5, 4)], 3)
    pad ^= front(pw, -410, -370)
    yb = lambda z: np.interp(z, [-109, -92, -60, -24, -4, 5], [-394, -397.4, -402, -405.6, -406.4, -404.6])
    pad -= union([box(-13.5, 13.5, yb(z) - 3, yb(z) + 1.1, z - 1.0, z + 1.0) for z in np.arange(-104, 4, 5.2)])
    add('ButtPad', pad, 'rubber', tex='Furniture')


def grip():
    zf = np.array([-52, -83, -90, -105, -120, -135, -150, -174])
    yf = np.array([-139.4, -139.8, -142.6, -146, -150, -153.4, -156.4, -161.5])
    zr = np.array([-34, -48, -51.6, -54, -58, -64, -69, -74, -82, -100, -115, -130, -145, -160, -170])
    yr = np.array([-197, -196.2, -193.4, -189.4, -184.8, -181, -180.2, -180.8, -183.4, -190, -195.6, -200.2, -204.2, -207.6, -209.4])
    f = lambda z: np.interp(z, zf[::-1], yf[::-1])
    r = lambda z: np.interp(z, zr[::-1], yr[::-1])
    w = lambda z: np.interp(z, [-174, -150, -120, -90, -70, -52], [13.6, 14.2, 14.6, 13.6, 12.2, 11.4])
    R = []
    for z in np.r_[-52, np.arange(-56, -170, -4), -171.4, -173, -174]:
        k = np.interp(z, [-174, -173, -171.4], [.93, .975, 1])
        yc, hb = (f(z) + r(z)) / 2, (f(z) - r(z)) / 2
        n = np.interp(z, [-90, -60], [2.7, 3.4])
        e = superell(0, yc, w(z) * k, hb * k, n, 56)
        zz = z + (e[:, 1] - yc) * np.interp(z, [-172, -150], [-.09, 0])          # the base slopes with the photo
        R.append(np.c_[e, zz])
    g = loft(R)
    cu = lambda z: np.interp(z, [-52, -45, -38.5, -34.8], [-168.4, -171.6, -178.2, -186])
    R = []
    for z in np.arange(-54, -34, 1.5):
        yc, hb = (cu(z) + r(z)) / 2 + (-3 if z < -51 else 0), max((cu(z) - r(z)) / 2, .5)
        R.append(np.c_[superell(0, yc, 11.2, hb, 5, 56), np.full(56, z)])
    g += loft(R)
    pan = rnd([(-176.4, -88), (-150.4, -88), (-166.8, -168), (-201.4, -163)], 3)       # textured side panels, slightly proud
    g += (loft([np.c_[q[:, 0] * 1.035, q[:, 1:]] for q in [np.c_[superell(0, (f(z) + r(z)) / 2, w(z), (f(z) - r(z)) / 2, 2.7, 56), np.full(56, z)] for z in np.arange(-86, -170, -4)]]) ^ side(pan, -30, 30))
    g -= box(-9, 9, -200, -160, -180, -171)
    add('PistolGrip', g, 'poly_grip', tex='Furniture')


def handguard():
    H = [(7.8, 23), (9.4, 21), (9.4, 18.6), (20.6, 7.2), (20.6, -9.2), (9.8, -20.6)]
    full = [(-x, z) for x, z in H[::-1]] + H
    wall = 2.5
    m = front(rnd(full, .8, .6), 0, 386) + rail(0, 386, HG_SLOTS, depth=6)
    # rear block with the lower lug
    m += side(rnd([(3, -18), (92, -18), (80, -20.6), (52, -33.2), (5, -33.2), (3, -31)], 1), -9.6, 9.6)
    # front: side and bottom rails, flared nose
    m += side(cs([(326, 8), (386, 8), (386, -10), (326, -10)]), -23.4, 23.4) - union([box(-30, 30, y - 2.6, y + 2.6, -11, 9).trim_by_plane((1, 0, 0), 20.6) + box(-30, 30, y - 2.6, y + 2.6, -11, 9).trim_by_plane((-1, 0, 0), 20.6) for y in 334.6 + 10.008 * np.arange(5)])
    br = front(cs([(-7.8, 0), (-10.6, -2.8), (-10.6, -3.2), (-7.8, -6), (7.8, -6), (10.6, -3.2), (10.6, -2.8), (7.8, 0)]).translate((0, -21.8)), 308, 386)
    br += front(rrect(-7.8, 7.8, -23, -18), 308, 386)
    br ^= side(cs([(306, -17), (390, -17), (390, -30), (322, -30)]), -20, 20)
    m += br - union([box(-12, 12, y - 2.62, y + 2.62, -30, -24.8) for y in 329 + 10.008 * np.arange(6)])
    nose = [(386, 28.5), (386, 19), (388.6, 9), (388.6, -11), (386, -19), (386, -27.8), (376, -27.8), (376, 28.5)]
    m += (front(rnd(full, .8, .6), 370, 392) + front(rrect(-22.6, 22.6, -10, 8, 1), 370, 392)) ^ side(cs(nose), -40, 40)
    # hollow
    inner = rnd(full, .8).offset(-wall, J.Miter).translate((0, -.8)) ^ rrect(-30, 30, -30, 19.2)
    m -= front(inner, -1, 395)
    m -= front(rrect(-6.0, 6.0, 10, 21.6, 1), -1, 380)
    # windows: under-rail, upper diagonal, lower diagonal
    cut = []
    ys = 63 + 16.7 * np.arange(19)
    for i, y in enumerate(np.r_[13.4 + 16.4 * np.arange(3), ys]):
        cut.append(side(rnd([(y, 23.4), (y + 14.2, 23.4), (y + 14.2, 19.6), (y, 19.6)], .8, seg=12), -12, 12))
    n1, n2 = np.array([.713, .701]), np.array([.726, -.688])                       # outward normals of the two diagonals
    for y in ys:
        for (c0, n, sl) in (((15.0, 12.9), n1, 3.2), ((15.2, -14.9), n2, 3.2)):
            L = 13.6
            q = rnd([(y, -4.0), (y + L - sl, -4.0), (y + L, 4.0), (y + sl, 4.0)], .9, seg=12)
            w = M.extrude(q, 16)
            t = np.array([-n[1], n[0]]) * (1 if n[1] > 0 else -1)                    # along the diagonal, towards the side face
            t = -t if t[0] > 0 else t
            # local (u=y, v=along diagonal, w=normal)
            X = np.array([[0, t[0], n[0], c0[0] - n[0] * 8], [1, 0, 0, 0], [0, t[1], n[1], c0[1] - n[1] * 8]])
            if np.linalg.det(X[:, :3]) < 0:
                X[:, 1] *= -1
            cut.append(both(w.transform(X)))
    mlok = [(59.4 + 40.35 * k, 91.4 + 40.35 * k) for k in range(6)]
    for a, b in mlok:
        cut.append(both(side(rrect(a, b, -4.4, 2.8, 1.7, 16), 14, 30)))
        if a > 95:
            cut.append(top(rrect(-3.6, 3.6, a, b, 1.7, 16), -26, -15))
    m -= union(cut)
    m -= both(side(rrect(8, 40, -28.6, -25.4, 1.4), 8.9, 12))
    m -= both(cx(3.4, 8.4, 14, 47, -26.6))
    m -= both(side(rnd([(6, 3.4), (54, 3.4), (50, -5.4), (6, -5.4)], 1.2), 20.1, 25))
    m -= cy(15.5, 370, 400)
    add('Handguard', m, 'anod_hg', tex='Handguard')
    sc = []
    for s in (1, -1):
        for y in (14, 47):
            r_ = rev([(0, 7), (3.2, 7), (3.2, 10.4), (2.6, 11), (0, 11)], 'x', (0, y, -26.6), 28)
            hexa = T(M.extrude(C([[(1.7 * math.cos(a), 1.7 * math.sin(a)) for a in np.arange(6) * math.pi / 3]]), 3), [[0, 0, 1, 9.6], [1, 0, 0, y], [0, 1, 0, -26.6]])
            q = r_ - hexa
            sc.append(q if s > 0 else mx(q))
    add('HandguardScrews', sc, 'phos', tex='Handguard')
    b = cy(12.6, 0, 26) + cy(9.6, 0, 190) + cy(8.2, 190, 398)
    b += M.hull(cy(11.4, 186, 214) + box(-6, 6, 186, 214, 12, 20.4)) - union([cz(2, -14, -8, 0, y, seg=20) for y in (192, 208)])
    b += cy(2.35, 0, 190, 0, 16.2, seg=20)
    b -= rev([(12.0, 4), (14, 4), (14, 22), (12.0, 22)], 'y') ^ union([rot(box(-1.2, 1.2, 3, 23, 5, 16), (0, 0, 0), 'y', a) for a in range(0, 360, 20)])
    add('Barrel', b, 'phos', tex='Handguard')


def suppressor():
    y0 = 392
    p = [(0, 0), (12.6, 0), (12.6, 5), (17.4, 5), (18.6, 6.4), (18.6, 21.6), (19.0, 22.0), (19.0, 22.8), (19.8, 23.6), (19.8, 89.4), (19.35, 89.8), (19.35, 90.8), (19.8, 91.2),
         (19.8, 165.0), (19.35, 165.4), (19.35, 166.4), (19.8, 166.8), (19.8, 194.4), (18.4, 196), (8.4, 196), (6.4, 193), (4.4, 193), (4.4, 150), (0, 150)]
    s = rev([(r, y0 + a) for r, a in p], 'y', seg=96)
    fl = []
    for k in range(12):
        t = np.linspace(0, 1, 9)
        a = k * 2 * np.pi / 12 + t * .92
        R = 21.0
        fl.append(chain(np.c_[R * np.cos(a), y0 + 31 + 51 * t, R * np.sin(a)], 2.75, 14))
    s -= union(fl)
    s -= union([rot(box(-14, 14, y0 - 1, y0 + 5, 11.1, 16), (0, 0, 0), 'y', a) for a in range(0, 360, 60)])
    s -= union([cy(1.5, y0 + 193.4, y0 + 200, 13.4 * math.cos(a), 13.4 * math.sin(a), seg=20) for a in np.arange(6) * math.pi / 3])
    # hollow at the back: it slides over the flash hider and locks with three lugs
    s -= rev([(0, y0 - 1), (10.6, y0 - 1), (10.1, y0 + 1.2), (10.1, y0 + 9), (12.6, y0 + 11), (12.6, y0 + 54), (4.4, y0 + 58), (0, y0 + 58)], 'y', seg=48)
    s += union([rot(box(-2.2, 2.2, y0 + 4.5, y0 + 7.5, 9.2, 11.0), (0, 0, 0), 'y', a) for a in (0, 120, 240)])
    s -= cy(4.4, y0 + 40, y0 + 160)
    add('Suppressor', s, 'cerakote', 'Suppressor', 'Handguard')


def muzzle():
    """flash hider under the suppressor: collar with lug grooves, wrench flats, five long slots, open cone at the front"""
    y0 = 391
    h = rev([(0, y0), (9.0, y0), (9.0, y0 + 1), (9.6, y0 + 1.6), (9.6, y0 + 4.2), (8.5, y0 + 5.0), (8.5, y0 + 9.4), (9.6, y0 + 10.4), (9.6, y0 + 48.6), (9.0, y0 + 49.6), (7.6, y0 + 49.6), (3.4, y0 + 16), (3.4, y0 + 8), (0, y0 + 8)], 'y', seg=60)
    h -= union([rot(side(rrect(y0 + 19, y0 + 44, -1.75, 1.75, 1.7, 16), 4, 12), (0, 0, 0), 'y', a) for a in (0, -45, -90, -135, -180)])     # closed underneath, so that it does not stir up dust
    h -= both(box(8.6, 12, y0 + 11.5, y0 + 17, -12, 12))
    h -= union([rot(box(-2.4, 2.4, y0 - 1, y0 + 5.4, 8.4, 11), (0, 0, 0), 'y', a) for a in (0, 120, 240)])
    add('FlashHider', h, 'phos', 'Muzzle', 'Handguard')


FG = (0, 214, -45.5)                    # hinge of the folding grip


def foregrip():
    # M-LOK rail section under the handguard
    r = front(cs([(-7.8, 0), (-10.6, -2.8), (-10.6, -3.2), (-7.8, -6), (7.8, -6), (10.6, -3.2), (10.6, -2.8), (7.8, 0)]).translate((0, -23.2)), 176, 257)
    r += front(rrect(-7.8, 7.8, -24, -20.4), 176, 257)
    r -= union([box(-12, 12, y - 2.62, y + 2.62, -30, -26.2) for y in 181.5 + 10.008 * np.arange(8)])
    add('GripRail', r, 'anod', tex='Handguard')
    # clamp
    c = side(rnd([(186, -24.4), (243, -24.4), (243, -31), (238, -36.5), (228, -39.4), (200, -39.4), (191, -36.5), (186, -31)], 2), -18.4, 18.4)
    c = c ^ front(rnd([(-18.4, -30), (-15.4, -24.4), (15.4, -24.4), (18.4, -30), (17.4, -36), (13, -39.4), (-13, -39.4), (-17.4, -36)], 1.2), 180, 250)
    c -= front(cs([(-7.9, 0), (-10.8, -2.8), (-10.8, -3.3), (-7.9, -6.2), (7.9, -6.2), (10.8, -3.3), (10.8, -2.8), (7.9, 0)]).translate((0, -23.1)), 170, 260) + box(-7.9, 7.9, 170, 260, -26, -20)
    c -= both(side(rnd([(190, -27.4), (239, -27.4), (239, -30.8), (235.4, -34.6), (194, -34.6), (190, -31)], 1), 17.9, 20))
    c += M.batch_hull([box(-9.4, 9.4, 200, 228, -40, -38), cx(9, -9.4, 9.4, FG[1], FG[2])])
    c += both(cx(5.6, 14, 19.4, 214.5, -31.2, seg=36))
    add('GripClamp', c, 'poly', tex='Furniture')
    hx = lambda r_, x0, x1, y, z: T(M.extrude(C([[(r_ * math.cos(a), r_ * math.sin(a)) for a in np.arange(6) * math.pi / 3 + .3]]), x1 - x0), [[0, 0, 1, x0], [1, 0, 0, y], [0, 1, 0, z]])
    add('GripBolt', both(hx(4.2, 14, 21.2, 214.5, -31.2) + cx(2.2, 14, 22.4, 214.5, -31.2, seg=24)), 'phos', tex='Furniture')
    # folding body, built straight down from the hinge then tilted like the photo
    zs = np.r_[-4, np.arange(-8, -104, -2.0)]
    R = []
    for z in zs:
        a = np.interp(z, [-104, -60, -20, -4], [15.6, 16.0, 15.4, 14.6])
        b = np.interp(z, [-104, -60, -20, -4], [16.8, 17.6, 17.6, 13.5])
        w = 1.5 * abs(math.sin(math.pi * (z + 20) / 21.5)) ** .7 if -106 < z < -20 else 0             # finger waves on the front
        e = superell(0, 0, a, b, 2.4, 60)
        e[:, 1] += np.where(e[:, 1] > 0, (e[:, 1] / b) ** 2 * (w - 1.0), 0)
        R.append(np.c_[e, np.full(len(e), z)])
    g = loft(R)
    g += cx(14.2, -14.9, 14.9, 0, 0)
    g -= box(-9.8, 9.8, -20, 20, -11.5, 20)
    g += both(rev([(0, 14.4), (10.4, 14.4), (10.4, 15.5), (9.6, 16.0), (6.4, 16.0), (5.6, 15.2), (0, 15.2)], 'x', seg=48) - union([cx(1.0, 14.9, 17, 8.4 * math.cos(a), 8.4 * math.sin(a), seg=10) for a in np.arange(18) * math.pi / 9]))
    cap = rev([(0, -122), (15.6, -122), (17.8, -120), (18.2, -106.4), (17.4, -104), (0, -104)], 'z', seg=72)
    cap -= union([cz(5.2, -124, -109, 21.4 * math.cos(a), 21.4 * math.sin(a), seg=28) for a in np.arange(10) * math.pi / 5])
    cap = cap.scale((.93, 1, 1))
    neck = cz(15.4, -105, -103, seg=48).scale((.95, 1, 1))
    pl = lambda m: m.rotate((FORE_TILT, 0, 0)).translate(FG)
    add('Foregrip', pl(g + neck), 'poly_fore', 'Foregrip', 'Furniture')
    add('ForegripCap', pl(cap), 'poly', 'Foregrip', 'Furniture')
    add('ForegripPivot', pl(both(hx(4.4, 12, 16.9, 0, 0)) + cx(3.2, -17.6, 17.6, seg=28)), 'phos', 'Foregrip', 'Furniture')


FORE_TILT = 11          # degrees, bottom of the grip leaning forward
MAG_F = np.array([(-14.6, -19), (-14.6, -45), (-14.5, -72), (-13.8, -90), (-11.6, -106), (-8.6, -120), (-5.4, -133), (-1.2, -148), (2.6, -160), (5.8, -170)])
MAG_R = np.array([(-75, -19), (-75.4, -48), (-75.6, -82), (-74.6, -100), (-72.8, -115), (-70, -130), (-66.4, -145), (-62.2, -160), (-57.4, -175), (-54.2, -185)])


def magazine():
    f, r = smooth(MAG_F, 5, False), smooth(MAG_R, 5, False)

    def body(half, inset, i0=0, i1=None):
        R = []
        for a, b in list(zip(r, f))[i0:i1]:
            d = b - a
            L = np.linalg.norm(d)
            u = d / L
            q = np.array([(-half + 1.6, 0), (half - 1.6, 0), (half, 1.6), (half, L - 9), (half - 2.2, L - 6.6), (half - 2.2, L - 1.6), (half - 3.8, L), (-half + 3.8, L), (-half + 2.2, L - 1.6), (-half + 2.2, L - 6.6), (-half, L - 9), (-half, 1.6)])
            q[:, 1] = np.clip(q[:, 1], inset, L - inset)
            R.append(np.c_[q[:, 0], a[0] + u[0] * q[:, 1], a[1] + u[1] * q[:, 1]])
        return loft(R)
    b = body(11.0, 0)
    b -= (body(10.1, 1.0)) ^ box(-20, 20, -100, 0, -29, 0)
    # pressed ribs that follow the curve (photo: three pairs of vertical lines)
    n = len(f)
    for a0, a1, dep in ((.085, .165, .55), (.215, .30, -.7), (.47, .55, -.7), (.76, .80, .55), (.835, .865, .55)):
        R = []
        for i in range(8, n - 1):
            p0, p1 = r[i] + (f[i] - r[i]) * a0, r[i] + (f[i] - r[i]) * a1
            x0, x1 = (10.4, 11.0 + dep) if dep > 0 else (11.0 + dep, 12.5)
            R.append([(x0, *p0), (x1, *(p0 + (p1 - p0) * .22)), (x1, *(p0 + (p1 - p0) * .78)), (x0, *p1)] if dep > 0 else [(x1, *p0), (x0, *(p0 + (p1 - p0) * .22)), (x0, *(p0 + (p1 - p0) * .78)), (x1, *p1)])
        w = loft(R)
        b = b + both(w) if dep > 0 else b - both(w)
    # feed lips
    b += both(side(rnd([(-75, -21), (-24, -21), (-28, -17.6), (-72, -17.6)], 1.5), 9.4, 11))
    b += both(M.batch_hull([side(cs([(-71, -18.6), (-29, -18.6), (-29, -17.4), (-71, -17.4)]), 8.8, 11), side(cs([(-69, -15.6), (-31, -15.6), (-31, -14.8), (-69, -14.8)]), 6.0, 7.4)]))
    b -= side(rrect(-88.6, -76, -44, -39, 1), -30, -9.9) + side(rrect(-74, -66, -44, -39, 1), -30, -10.2)
    u = (f[-1] - r[-1]) / np.linalg.norm(f[-1] - r[-1])
    nrm = np.array([u[1], -u[0]])
    fp = np.array([r[-1] - u * 1.6, f[-1] + u * 1.6, f[-1] + u * 1.6 + nrm * 3.2, r[-1] - u * 1.6 + nrm * 3.2])
    plate = side(rnd(fp, .8), -12.2, 12.2)
    mid = (r[-1] + f[-1]) / 2 + nrm * 3
    plate += side(rnd(np.array([mid - u * 21, mid + u * 21, mid + u * 21 + nrm * .7, mid - u * 21 + nrm * .7]), .2), -7, 7)
    for nm, bn in (('Mag', 'Mag'),):
        add(nm + 'Body', b, 'mag', bn, 'Magazine')
        add(nm + 'Plate', plate, 'mag', bn, 'Magazine')
        add(nm + 'Follower', side(rnd([(-72, -30), (-18, -30), (-18, -24), (-30, -22), (-72, -22)], 1), -8.4, 8.4), 'follower', bn, 'Magazine')
    # rounds (cosmetic, only the top two are ever seen)
    case = [(0, 0), (4.6, 0), (4.8, .4), (4.8, 1.2), (4.2, 1.6), (4.2, 2.4), (4.78, 3), (4.5, 36), (3.2, 39), (3.2, 44.6), (0, 44.6)]
    tip = [(0, 44), (2.84, 44), (2.84, 47), (2.3, 52), (1.2, 56), (0, 57.4)]
    for nm, bn in (('Mag', 'Mag'),):
        for i, (x, z) in enumerate(((2.4, -17.4), (-2.9, -24.4))):
            add(f'{nm}Case{i}', rev(case, 'y', (x, -73.4, z), 28), 'brass', bn, 'Magazine')
            add(f'{nm}Tip{i}', rev(tip, 'y', (x, -73.4, z), 28), 'copper', bn, 'Magazine')


def build():
    PARTS.clear()
    from sight import sight
    for f in (upper, bolt, lower, buffer_stock, grip, handguard, suppressor, foregrip, magazine, sight, muzzle):
        f()
    return PARTS


if __name__ == '__main__':
    tot = 0
    for p in build():
        b = p[1].bounding_box()
        print(f'{p[0]:16s} {p[1].num_tri():6d} {p[2]:10s} {p[3]:10s} {p[4]:10s} ' + ' '.join(f'{q:7.1f}' for q in b))
        tot += p[1].num_tri()
    print('triangles', tot)
