"""Engravings and grip texture of the pistol, in millimetres. R = paint, G = cut depth, B = raised height."""
import math, os, numpy as np
from PIL import Image, ImageDraw
from decals import D, PX
from deagle import Y, Z, P
from kit import smooth


def slide(sgn):
    d = D(-95, 160, -30, 17) if sgn > 0 else D(160, -95, -30, 17)
    d.text(43, -17.6, 'LEGEND FORCE PISTOL' if sgn < 0 else 'LEGEND ARMS CO.', 4.3, (1,), 'Inter-Medium')
    d.text(43, -22.6, 'BODYCAM DIVISION' if sgn < 0 else 'CAL. .50 MAGNUM', 4.0, (1,), 'Inter-Medium')
    d.text(138.6, -18.4, '.50 LE', 4.7, (1,), 'Inter-SemiBold')
    d.text(Y(1661), Z(972), 'S', 3.4, (0, 1), 'Inter-Bold')
    d.circ(Y(1707), Z(973), 1.15, None, (0, 1))
    return d


def frame(sgn):
    d = D(-60, 60, -46, -24) if sgn > 0 else D(60, -60, -46, -24)
    if sgn > 0:
        d.text(-30, -31.6, 'SER. LGD-50-0007', 2.7, (1,), 'Inter-Medium')
    return d


def grip(sgn):
    d = D(-100, -20, -127, -24) if sgn > 0 else D(-20, -100, -127, -24)
    up = smooth(P((1548, 1232), (1640, 1216), (1742, 1218), (1786, 1262), (1832, 1352), (1880, 1450), (1912, 1548), (1880, 1552), (1800, 1492), (1748, 1440), (1690, 1392), (1622, 1368), (1572, 1330)), 8)
    lo = smooth(P((1578, 1408), (1632, 1440), (1690, 1500), (1770, 1540), (1862, 1604), (1930, 1622), (1950, 1680), (1938, 1712), (1780, 1712), (1628, 1710), (1606, 1600)), 8)
    m = Image.new('L', d.sz, 0); q = ImageDraw.Draw(m)
    for r in (up, lo):
        q.polygon([d.p(*a) for a in r], 255)
    med = (Y(1712), Z(1436))
    c = d.p(*med); R = 9.6 * PX
    q.ellipse((c[0] - R, c[1] - R, c[0] + R, c[1] + R), 0)
    # pebbles: jittered hexagonal packing, every one a slightly different blob
    rng = np.random.default_rng(3 + (sgn > 0)); M = np.asarray(m)
    for i in range(110):
        for j in range(76):
            u = -100 + (j + .5 * (i % 2)) * 1.22 + rng.normal(0, .20); v = -126 + i * 1.02 + rng.normal(0, .20)
            x, y = d.p(u, v)
            if not (0 <= x < d.sz[0] and 0 <= y < d.sz[1]) or M[int(y), int(x)] < 128:
                continue
            r = rng.uniform(.32, .56); n = 7; a0 = rng.uniform(0, 6)
            pts = [(u + r * rng.uniform(.75, 1.15) * math.cos(a0 + 6.283 * k / n), v + r * rng.uniform(.75, 1.15) * math.sin(a0 + 6.283 * k / n)) for k in range(n)]
            d.poly(pts, (2,), int(rng.uniform(150, 255)))
    for r in (up, lo):
        q_ = list(map(tuple, r)) + [tuple(r[0])]
        for e, f in zip(q_, q_[1:]):                                 # the outline stops at the medallion
            if min(math.dist(e, med), math.dist(f, med)) > 9.4:
                d.line([e, f], .30)
    d.circ(*med, 8.6, .55, (1,)); d.circ(*med, 7.3, .3, (1,))
    d.text(*med, 'LF', 7.0, (2,), 'Inter-Black')
    return d


def mag(sgn):
    d = D(-85, -15, -138, -20) if sgn > 0 else D(-15, -85, -138, -20)
    for k in range(7):
        d.text(-46.5 + (-22 - 11.4 * k) * .18, -48 - 11.4 * k, str(k + 1), 2.6, (0,), 'Inter-Bold')
    d.text(-66, -86, '.50 LE', 3.2, (1,), 'Inter-Bold', rot=0)
    return d


def build(out):
    os.makedirs(out, exist_ok=True)
    R = {}
    for g, k in ((1, 'R'), (-1, 'L')):
        for n, f in (('deslide', slide), ('deframe', frame), ('degrip', grip), ('demag', mag)):
            x = f(g); x.save(f'{out}/{n}{k}.png'); R[n + k] = x.b
    return R
