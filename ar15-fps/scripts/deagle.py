"""The big stainless pistol from the photo, traced from it (6.75 px per mm). Same space as the rifle:
x right, y forward, z up, millimetres; origin = bore line at the breech."""
from kit import *

REAR, FRONT = (-73.0, 18.7), (152.0, 21.4)       # (y, z) of the notch and of the top of the front blade
SIGHT_PITCH = math.degrees(math.atan2(FRONT[1] - REAR[1], FRONT[0] - REAR[0]))
AXIS_Z = 18.0                                    # preview camera only
TRAVEL = 47.0                                    # slide travel
NAMES = {('Gun', 'DE_Slide'): 'DE_Barrel', ('Bolt', 'DE_Slide'): 'DE_Slide', ('Hammer', 'DE_Slide'): 'DE_Hammer', ('Gun', 'DE_Frame'): 'DE_Frame', ('Trigger', 'DE_Frame'): 'DE_Trigger',
         ('MagRelease', 'DE_Frame'): 'DE_MagRelease', ('BoltCatch', 'DE_Frame'): 'DE_SlideStop', ('Gun', 'DE_Grip'): 'DE_Grip', ('Mag', 'DE_Mag'): 'DE_Magazine'}
DECALS = 'deagle_decals'
SIZE = {'DE_Mag': .5}
SETS = ('DE_Mag', 'DE_Grip', 'DE_Slide', 'DE_Frame')
ALONE = ('DE_Mag',)                              # baked without its neighbours: it leaves the gun during the reload
Y = lambda px: (1355 - px) / (6.85 if px < 1355 else 6.5)
Z = lambda py: (908 - py) / 6.75
P = lambda *q: [(Y(a), Z(b)) for a, b in q]
HAMMER = (0, Y(1905), Z(1112))
TRIG = (0, Y(1432), Z(1150))
STOP = (0, Y(1425), Z(1140))
TILT = math.tan(math.radians(10.2))              # the grip leans back


def env(d=0.0):
    """shared outside shape of slide and barrel: flat top, leaning sides, upright lower faces"""
    return rnd([(-9.4, 15.4), (9.4, 15.4), (15.9, -13.6), (15.9, -29), (-15.9, -29), (-15.9, -13.6)], .5).offset(-d, J.Miter, 3) if d else rnd([(-9.4, 15.4), (9.4, 15.4), (15.9, -13.6), (15.9, -29), (-15.9, -29), (-15.9, -13.6)], .5)


def slide():
    A = lambda n, m, mat, bone='Bolt', ang=30: add(n, m, mat, bone, 'DE_Slide', ang)
    a = np.radians(np.linspace(-90, -180, 10))
    curve = [(1.5 + 6 + 6 * math.cos(q), .8 + 6 * math.sin(q)) for q in a]                                  # soft corner between arm and breech block
    o = [(126.3, -5.2)] + curve + [(1.5, 14.2), (.6, 15.3), (-39.2, 14.7), (-47.4, 10.2), (-74.4, 9.6), (-75.8, 8.6), (-83.9, .9), (-87.6, -12), (-90.2, -21.5), (-91.4, -25.9), (126.3, -25.9)]
    s = side(o, -20, 20) ^ front(env(), -100, 130)
    s -= box(-11.2, 11.2, 1.4, 140, -30, 20) + cy(12.75, 1.4, 33)
    s -= cy(9.4, -46, 3, seg=48) + box(-10.6, 10.6, -80, 3, -30, -11.5) + box(-4.4, 4.4, -100, -62, -30, 2.4)
    # slanted serrations
    reg = cs(P((1400, 903), (1846, 903), (1893, 1089), (1400, 1089))) - rnd(P((1622, 850), (1856, 850), (1856, 992), (1800, 992), (1655, 1010), (1636, 965)), 2)
    st = [cs(P((1405 + 34.6 * k, 899), (1429 + 34.6 * k, 899), (1477 + 34.6 * k, 1091), (1453 + 34.6 * k, 1091))) for k in range(-1, 14)]
    band = C.batch_boolean(st, m3.OpType.Add) ^ reg
    s -= side(band, -20, 20) - front(env(.95), -100, 130)
    s -= side(rnd(P((1630, 866), (1849, 866), (1849, 985), (1796, 988), (1657, 1004), (1643, 965)), 2), -20, 20) - front(env(.35), -100, 130)
    s -= both(cx(3.4, 11, 20, Y(1790), Z(924)))
    A('DeSlide', s, 'steel')
    # bolt with its locking lugs
    b = cy(8.6, -45, .4) + union([rot(rbox(-2.6, 2.6, -3.2, .4, 6, 9.9, .3, 8), (0, 0, 0), 'y', 45 + 90 * k) for k in range(4)])
    b -= cy(7.3, -1.2, 2) + cy(1.1, -4, 2)
    b += rbox(6.0, 9.6, -16, .8, -2.2, 2.2, .3, 8)
    A('DeBolt', b, 'chrome')
    # safety, both sides
    lev = C.batch_hull([C.circle(7.9, 64).translate((Y(1790), Z(925))), C.circle(4.3, 40).translate((Y(1664), Z(899)))])
    l = side(lev, 11.6, 15.5) - side(lev.offset(-1.0, J.Round, 2, 48), 14.9, 16)
    l += side(lev.offset(-1.5, J.Round, 2, 48), 14.6, 15.2)
    pad = M.batch_hull([M.sphere(r, 20).translate((x, Y(q), Z(w))) for x, r in ((15.6, 2.3), (17.1, 1.5)) for q, w in ((1664, 893), (1690, 896), (1712, 905))])
    pad -= union([box(17.2, 20, Y(1660 + 11 * k) - .3, Y(1660 + 11 * k) + .3, -4, 6) for k in range(6)])
    scr = cx(3.7, 14, 16.3, Y(1790), Z(922)) - box(15.6, 18, Y(1790) - 5, Y(1790) + 5, Z(922) - .55, Z(922) + .55)
    A('DeSafety', both(l + pad + scr), 'blk')
    # rear sight in its dovetail
    r = side(rnd([(Y(1716), 8.6), (Y(1756), 13.2), (Y(1795), 18.6), (Y(1830), 19.6), (Y(1834), 8.6)], .5), -10.2, 10.2)
    r += front(cs([(-9.6, 8.2), (9.6, 8.2), (8.6, 10.6), (-8.6, 10.6)]), Y(1824), Y(1762))
    r -= box(-1.8, 1.8, -90, -40, 16.2, 30)
    r -= union([box(-11, 11, Y(1835) - .4, Y(1835) + .45, 11.5 + .95 * k, 11.95 + .95 * k) for k in range(8)])
    r -= cx(1.5, 9.4, 12, Y(1812), 13.6) - box(9, 12, Y(1812) - 3, Y(1812) + 3, 13.3, 13.9)
    A('DeRearSight', r, 'blk')
    # hammer
    h = side(rnd(P((1893, 912), (1912, 903), (1946, 899), (1972, 884), (1988, 888), (1990, 903), (1968, 934), (1952, 978), (1946, 1040), (1932, 1100), (1905, 1128), (1880, 1105), (1888, 1010)), .8, 2), -3.9, 3.9)
    h -= union([rot(box(-5, 5, Y(1972 - 7 * k) - .25, Y(1972 - 7 * k) + .25, Z(892) - .2 + .15 * k, Z(870)), (0, Y(1972), Z(890)), 'x', -18) for k in range(6)])
    A('DeHammer', h, 'blk', 'Hammer')


def barrel():
    A = lambda n, m, mat, ang=30: add(n, m, mat, 'Gun', 'DE_Slide', ang)
    y0 = Y(1145)
    # front block with the brake, then the long flat-sided part above the slide arms, ending in a rounded nose
    f = side([(157, 15.4), (157, -6), (153.8, -13.6), (149.2, -27.9), (138.3, -27.9), (138.3, -25.6), (126.7, -25.6), (126.7, 13.8), (135, 13.8), (140.5, 15.4)], -20, 20)
    nose = P((1100, 818), (1128, 826), (1144, 850), (1148, 876), (1140, 905), (1118, 928), (1085, 942), (1040, 945))
    f += side([(127, 13.8)] + [(127, -4.95)] + [q for q in nose[::-1]] , -20, 20)
    f = f ^ front(env(), 20, 160)
    f -= both(box(7.7, 30, 33, 133, 10.3, 20) + box(6.4, 30, 36, 132, 8.7, 10.6)) + both(box(9.9, 30, 36, 131, 7.6, 9))
    f -= union([box(-20, 20, 122.6 - 10.85 * k - 2.7, 122.6 - 10.85 * k + 2.7, 10.7, 20) for k in range(9)])
    b = f + cy(12.45, 1.6, 45, seg=96) + rbox(-10.7, 10.7, 1.8, 127.5, -25, -3, 1, 12)
    b += side(P((1060, 822), (1128, 822), (1165, 838), (1165, 880), (1060, 880)), -7.6, 7.6) ^ cy(13.9, 0, 60, seg=96)
    b -= cy(6.4, 0, 170, seg=64) + cy(7.2, 0, 33, seg=48) + cy(7.2, 0, 4, r2=6.9, seg=48).translate((0, .5, 0)) + cy(8.6, 156.2, 160)
    b -= cy(6.4, 154.6, 156.3, r2=7.6)
    for px in (312, 354, 396, 440):                                      # the four ports go straight through
        b -= M.batch_hull([cx(1.9, -20, 20, Y(px), 2.6, seg=32), cx(1.9, -20, 20, Y(px), 10.1, seg=32)])
    A('DeBarrel', b, 'steel')
    s = side(rnd([(Y(312), 13), (Y(312), 21.6), (Y(327), 21.6), (Y(392), 16.6), (Y(390), 13)], .35), -1.6, 1.6)
    s += side(rnd([(Y(310), 13), (Y(310), 16.5), (Y(392), 16.5), (Y(392), 13)], .3), -3.8, 3.8)
    s -= union([box(-3, 3, Y(330 + 7 * k) - .22, Y(330 + 7 * k) + .22, 21.1 - .56 * k, 24) for k in range(8)])
    A('DeFrontSight', s, 'blk')


def frame():
    A = lambda n, m, mat, bone='Gun', ang=30: add(n, m, mat, bone, 'DE_Frame', ang)
    sm = lambda q, r=1.2, ri=2: rnd(P(*q), r, ri)
    # accessory rail under the barrel
    pr = [(-13.4, -26.1), (13.4, -26.1), (13.4, -28.6), (12.2, -29.8), (9.0, -29.8), (9.0, -31.0), (10.9, -32.2), (10.9, -34.0), (8.0, -37.3), (-8.0, -37.3), (-10.9, -34.0), (-10.9, -32.2), (-9.0, -31.0), (-9.0, -29.8), (-12.2, -29.8), (-13.4, -28.6)]
    f = front(cs(pr[::-1]), Y(1128), Y(405))
    f -= union([box(-20, 20, 130.5 - 10.01 * k - 2.65, 130.5 - 10.01 * k + 2.65, -40, -34.3) for k in range(10)])
    f -= box(-9.2, 9.2, 0, 136, -28.2, -20)
    # beam under the slide with the tang
    beam = sm([(1066, 1084), (1945, 1093), (1945, 1160), (1860, 1230), (1845, 1314), (1600, 1312), (1600, 1172), (1420, 1168), (1370, 1160), (1260, 1159), (1200, 1207), (1165, 1207), (1150, 1195), (1120, 1172), (1085, 1160), (1124, 1118)], .8, 1.5)
    f += side(beam, -20, 20) ^ front(rnd([(-14.9, -24), (14.9, -24), (14.9, -38), (12.4, -62), (-12.4, -62), (-14.9, -38)], .6), -74, 60)
    ip = lambda x, xs, ys: float(np.interp(x, xs, ys))
    from scipy.interpolate import PchipInterpolator as PC
    zt, zb, wd = (PC(np.array(a_)[::-1], np.array(b_)[::-1]) for a_, b_ in (
        ((-66, -84, -92, -98, -105.5, -112, -115.6, -117.4), (-26.4, -26.6, -27.0, -26.7, -27.4, -30.4, -32.8, -34.6)),
        ((-66, -84, -92, -98, -105.5, -112, -115.6, -117.4), (-42, -40.5, -38.2, -37.4, -37.1, -37.1, -36.8, -35.6)),
        ((-66, -84, -92, -98, -105.5, -112, -115.6, -117.4), (14.9, 14.6, 13.4, 11.8, 9.3, 6.4, 3.9, 1.2))))
    ys = [-66, -75, -84, -88, -92, -95, -98, -101, -104, -107, -110, -112.5, -114.5, -116, -117.4]
    f += loft([[(x, y, z) for x, z in superell(0, (zt(y) + zb(y)) / 2, wd(y), (zt(y) - zb(y)) / 2, 2.7 if y < -84 else 4.5, 48)] for y in ys])
    yb = PC(np.array([-62, -60, -54, -49, -43, -40, -37, -33]), np.array([-77.6, -77.7, -78.0, -78.9, -83, -86.5, -91, -94]))
    f += loft([[(x, y, z) for x, y in superell(0, (yb(z) - 52) / 2, w, (-52 - yb(z)) / 2, 2.8, 48)] for z, w in ((-61.5, 12.4), (-58, 12.6), (-54, 12.9), (-49, 13.3), (-45, 13.7), (-42, 14.0), (-39, 14.2), (-36, 13.6))])
    # trigger guard
    go = sm([(1118, 1172), (1150, 1195), (1166, 1240), (1172, 1300), (1163, 1346), (1180, 1361), (1370, 1370), (1420, 1386), (1470, 1414), (1520, 1420), (1530, 1300), (1500, 1150), (1260, 1120), (1130, 1120)], 1, 3)
    gi = sm([(1201, 1207), (1232, 1172), (1262, 1159), (1370, 1160), (1420, 1168), (1460, 1181), (1485, 1206), (1493, 1242), (1482, 1290), (1445, 1318), (1380, 1337), (1212, 1340), (1202, 1325)], 2.2, 0)
    g = side(go, -20, 20) ^ front(rnd([(-7.0, -20), (7.0, -20), (7.0, -70), (6, -72), (-6, -72), (-7.0, -70)], .8), -40, 60)
    f += g - side(gi, -20, 20)
    f -= side(gi, -20, 20) ^ box(-20, 20, -30, 60, -80, -33)
    # grip frame: front strap, core, flared foot
    st = sm([(1395, 1330), (1440, 1386), (1480, 1420), (1500, 1470), (1520, 1600), (1535, 1700), (1530, 1745), (1508, 1797), (1908, 1800), (1980, 1764), (1981, 1741), (1700, 1735), (1660, 1500), (1610, 1180), (1500, 1120)], .8, 2)
    rings = []
    for z, h in ((-24, 13.6), (-40, 12.8), (-60, 11.8), (-85, 11.8), (-108, 12.2), (-121, 13.4), (-126, 15.4), (-133, 15.7)):
        yc = -44 + (z + 26) * TILT
        rings.append([(x, y, z) for x, y in superell(0, yc, h, 36 if z > -121 else 37.5, 3.4, 56)])
    f += side(st, -20, 20) ^ loft(rings)
    # magazine well, opening on top, hammer slot
    yw = lambda z: (z + 26) * TILT
    well = lambda x, a, b_, z0, z1: loft([[(u, v + yw(z), z) for u, v in ((-x, a), (x, a), (x, b_ - 7), (x - 4.6, b_), (4.6 - x, b_), (-x, b_ - 7))] for z in (z0, z1)])
    f -= well(11.0, -62.0, -20.6, -140, -20)
    f -= box(-10.8, 10.8, -58, 34, -30, -20) + box(-4.6, 4.6, -100, -56, -46, -20)
    f -= side(rnd(P((1606, 1080), (1684, 1080), (1684, 1172), (1606, 1172)), .5), -20, -11.6)           # window behind the slide stop
    hole = cx(4.9, 12.6, 20, Y(1195), Z(1103))
    f -= both(hole) + both(cx(3.9, 13.9, 20, Y(1196), Z(1168)))
    A('DeFrame', f, 'steel_frame')
    A('DePins', both(cx(4.7, 8, 13.4, Y(1195), Z(1103)) + rev([(0, 0), (3.75, 0), (3.75, 1.9), (3.2, 2.6), (1.8, 3.1), (0, 3.2)], 'x', (12.6, Y(1196), Z(1168)))) + cx(3.2, 5, 7.6, Y(1477), Z(1318)), 'blk')
    A('DeMagButton', cx(3.3, -8.9, -4, Y(1477), Z(1318)) - union([box(-10, -8.5, Y(1477) - 4, Y(1477) + 4, Z(1318) - .25 + q, Z(1318) + .25 + q) for q in (-1.6, 0, 1.6)]), 'blk', 'MagRelease')
    # slide stop with its three ridges
    ss = side(sm([(1405, 1124), (1428, 1118), (1600, 1124), (1676, 1127), (1684, 1133), (1677, 1159), (1520, 1161), (1500, 1147), (1448, 1144), (1434, 1160), (1408, 1157)], .8, 1.5), -17.0, -14.7)
    ss += side(sm([(1524, 1127), (1680, 1130), (1675, 1157), (1530, 1158)], .8), -18.6, -16)
    ss -= union([box(-20, -17.7, Y(1690), Y(1512), Z(1135.5 + 8 * k) - .33, Z(1135.5 + 8 * k) + .33) for k in range(3)])
    ss += cx(3.1, -17.9, -11, Y(1425), Z(1140)) + side(sm([(1610, 1096), (1676, 1096), (1676, 1130), (1610, 1130)], .4), -14.8, -12)
    A('DeSlideStop', ss, 'blk', 'BoltCatch')
    t = side(sm([(1390, 1150), (1404, 1215), (1401, 1262), (1386, 1298), (1358, 1330), (1372, 1339), (1412, 1319), (1446, 1286), (1463, 1240), (1457, 1190), (1452, 1150)], .6, 3), -4.6, 4.6)
    t -= union([box(q - .3, q + .3, Y(1400), Y(1340), Z(1330), Z(1180)) for q in ()] or [box(30, 31, 0, 1, 0, 1)])
    A('DeTrigger', t, 'blk', 'Trigger')


def grip():
    A = lambda n, m, mat, bone='Gun', ang=36, tex='DE_Grip': add(n, m, mat, bone, tex, ang)
    G = rnd(P((1500, 1174), (1692, 1174), (1692, 1094), (1764, 1096), (1788, 1130), (1811, 1200), (1838, 1296), (1852, 1304), (1880, 1350), (1920, 1420), (1951, 1500), (1975, 1580), (1983, 1690), (1978, 1740), (1609, 1745), (1600, 1700), (1565, 1550), (1540, 1400), (1512, 1210)), .8, 1)
    back = [(-24, 1766), (-34, 1792), (-43, 1812), (-57, 1840), (-65, 1880), (-76, 1920), (-88, 1951), (-100, 1975), (-116, 1983), (-126, 1978)]
    rings = []
    for z in np.linspace(-24, -126, 22):
        yb = Y(np.interp(-z, [-a for a, _ in back], [b for _, b in back]))
        yf = -20 + (z + 26) * TILT
        w = np.interp(z, [-126, -112, -90, -66, -44, -24], [16.0, 16.6, 17.4, 17.1, 16.2, 15.6])
        c, a = (yb + yf) / 2, (yf - yb) / 2
        rings.append([(x, y, z) for x, y in superell(0, c, w, a + .2, 2.9, 64)])
    g = side(G, -20, 20) ^ loft(rings)
    g -= loft([[(-10.9, -62 + (z + 26) * TILT, z), (10.9, -62 + (z + 26) * TILT, z), (10.9, -15 + (z + 26) * TILT, z), (-10.9, -15 + (z + 26) * TILT, z)] for z in (-140, -10)])
    g -= both(cx(2.75, 12, 20, Y(1905), Z(1582)))
    A('DeGrip', g, 'hogue')
    A('DeGripScrews', both(rev([(0, 0), (2.6, 0), (2.6, 1.2), (1.9, 1.9), (0, 2.2)], 'x', (13.9, Y(1905), Z(1582))) - T(M.extrude(C.circle(1.2, 6), 3), [[0, 0, 1, 15.3], [1, 0, 0, Y(1905)], [0, 1, 0, Z(1582)]])), 'blk')
    # magazine: single stack, witness holes, floor plate, one round on top
    yw = lambda z: (z + 26) * TILT
    ring = lambda z, d=0.0: [(x, y + yw(z), z) for x, y in np.array(rnd([(-10.4, -61.2), (10.4, -61.2), (10.4, -27), (6.8, -21.6), (-6.8, -21.6), (-10.4, -27)], 2).offset(-d, J.Round, 2, 16).to_polygons()[0])]
    b = loft([ring(-134), ring(-17.0)]) - loft([ring(-130, 1.0), ring(-10, 1.0)])
    b -= side([(-10, -30), (-10, 0), (-66, 0), (-66, -14.2), (-48, -15.2), (-26, -22)], -20, 20)
    for k in range(7):
        z = -48 - 11.4 * k
        b -= cx(2.1, -20, 20, -54 + yw(z), z, seg=28)
    fp = side(rnd(P((1506, 1800), (1873, 1800), (1874, 1813), (1882, 1816), (1881, 1831), (1612, 1834), (1556, 1826), (1506, 1808)), .5), -20, 20) ^ top(rnd([(-12.8, -90), (12.8, -90), (12.8, -30), (8.5, -21.5), (-8.5, -21.5), (-12.8, -30)], 2), -140, -120)
    A('DeMagBody', b + fp, 'demag', 'Mag', tex='DE_Mag')
    A('DeFollower', well_box(9.0, -59.0, -25.0, -34, -29, yw), 'blk', 'Mag', tex='DE_Mag')
    rz, tilt = -19.6, 4
    case = rev([(0, -62.0), (6.45, -62.0), (6.45, -60.8), (5.6, -60.4), (5.6, -59.2), (6.95, -58.6), (6.85, -31.6), (6.3, -31.6), (0, -32)], 'y', (0, 4, rz), 48)
    bul = rev([(0, -38), (6.32, -38), (6.32, -31), (5.7, -25.6), (4.2, -22.4), (3.0, -22.0), (2.1, -25.5), (0, -26)], 'y', (0, 4, rz), 48)
    A('DeRoundCase', rot(case, (0, -40, rz), 'x', tilt), 'brass', 'Mag', tex='DE_Mag'); A('DeRoundBullet', rot(bul, (0, -40, rz), 'x', tilt), 'copper', 'Mag', tex='DE_Mag')


def well_box(x, a, b, z0, z1, yw):
    return loft([[(-x, a + yw(z), z), (x, a + yw(z), z), (x, b + yw(z), z), (-x, b + yw(z), z)] for z in (z0, z1)])


def build():
    if not PARTS:
        slide(); barrel(); frame(); grip()
    return PARTS


if __name__ == '__main__':
    n = 0
    for a, m, mt, bone, t, _ in build():
        q = m.bounding_box(); n += m.num_tri(); print(f'{a:14s} {m.num_tri():6d} {bone:10s} {t:9s} vol {m.volume() / 1000:7.1f} cm3  y {q[1]:7.1f}..{q[4]:7.1f}  z {q[2]:7.1f}..{q[5]:7.1f}  x {q[0]:6.1f}..{q[3]:6.1f}')
    print('triangles', n)
