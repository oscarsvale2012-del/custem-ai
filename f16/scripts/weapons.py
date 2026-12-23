"""Missiles, bombs, fuel tanks and pod of the F-16. Every one is built once with its nose at the origin and then hung under the wing."""
from jet import *
import jet as J


def body(name, prof, n=56, L=None, sharp=28):
    """turned body with painted skin: prof = [(s, radius)...]"""
    p = np.array(prof, float); L = L or p[-1, 0]; t = np.linspace(-math.pi / 2, math.pi * 1.5, n, endpoint=False); G = [[(r * math.cos(a), s, r * math.sin(a)) for a in t] for s, r in p]; grid(name, G, 's_' + name, [[(s / L, j / n) for j in range(n + 1)] for s, _ in p], cyc=True, sharp=sharp)


def ogive(L, r, n=22, tip=.004, p=.62): return [(L * (i / n) ** 1.5, max(tip, r * (1 - (1 - (i / n) ** 1.5) ** 2) ** p)) for i in range(n + 1)]


def fin(a, r0, s0, c0, r1, s1, c1, t=.012, mat='finlight', dx=0., tip=.4):
    """one wing: from radius r0 (front edge s0, length c0) out to r1, at angle a in degrees"""
    a = math.radians(a); ca, sa = math.cos(a), math.sin(a); G = []
    for r, s, c, k in ((r0, s0, c0, 1), (r1, s1, c1, tip)): G.append([(r * ca - (e * t * k / 2 + dx) * sa, s + u * c, r * sa + (e * t * k / 2 + dx) * ca) for u, e in ((0, .12), (.14, 1), (.80, 1), (1, .16), (1, -.16), (.80, -1), (.14, -1), (0, -.12))])
    g = np.array(G[-1]); G.append(list(g.mean(0) + (g - g.mean(0)) * .02 + 0)); grid('fin', G, mat, cyc=True, sharp=15)


def aim120():
    r = .089; body('w120', ogive(.56, r) + [(.98, r), (1.36, r), (2.36, r), (3.24, r), (3.60, r), (3.64, r * .97)], L=3.66); lathe_at(('x', 0, 0, 0), [(r * .97, -3.64), (r * .80, -3.645), (r * .62, -3.60), (r * .35, -3.50), (0, -3.49)], 'sooty', 48, 'motor'); [fin(a, r * .98, 1.80, .36, .222, 2.05, .11, .011) or fin(a, r * .98, 3.27, .27, .222, 3.36, .155, .012, 'fingrey') for a in (45, 135, 225, 315)]; [rod(V3(0, s, r - .002), V3(0, s, r + .020), [(14, 0), (14, .5), (22, .55), (22, 1), (0, 1)], 'gunsteel', 20, 'lug') for s in (1.62, 2.60)]


def aim9x():
    r = .0635; body('w9x', [(.030, .032), (.05, .040), (.10, .052), (.16, .0605), (.24, r), (.42, r), (.98, r), (1.18, r), (2.62, r), (2.98, r), (3.0, r * .96)], L=3.02); lathe_at(('x', 0, 0, 0), [(.0, .010), (.012, .008), (.022, -.002), (.029, -.016), (.032, -.030)], 'seeker', 40, 'dome'); lathe_at(('x', 0, 0, 0), [(r * .96, -3.0), (r * .74, -3.0), (r * .5, -2.92), (0, -2.90)], 'sooty', 40, 'motor'); [fin(a, r * .97, .52, .20, .155, .62, .085, .009) or fin(a, r * .97, 2.62, .36, .180, 2.74, .235, .011, 'fingrey') for a in (45, 135, 225, 315)]; [rod(V3(0, s, r - .002), V3(0, s, r + .018), [(12, 0), (12, .5), (19, .55), (19, 1), (0, 1)], 'gunsteel', 20, 'lug') for s in (1.3, 2.3)]
    tube([Vector(V3(0, s, z)) for s, z in ((.40, r), (.46, r + .012), (1.0, r + .012), (1.06, r))], 9, 'finlight')


def jdam():
    r = .229; body('wjdam', [(.0, .030), (.02, .042), (.06, .060)] + [(.06 + 1.05 * u, .060 + (r - .060) * (1 - (1 - u) ** 2.1) ** .80) for u in np.linspace(.06, 1, 20)] + [(1.7, r), (2.2, r * .985), (2.62, .200), (2.64, .195), (3.10, .165), (3.70, .128), (3.84, .120)], L=3.88); lathe_at(('x', 0, 0, 0), [(.118, -3.84), (.10, -3.845), (.095, -3.80), (0, -3.80)], 'dark', 40, 'tailend'); lathe_at(('x', 0, 0, 0), [(0, -.004), (.014, -.004), (.016, -.008), (.027, -.008), (.0312, -.001)], 'finlight', 40, 'noseplug')
    for a in (45, 135, 225, 315): fin(a, .130, 3.12, .70, .32, 3.44, .36, .016, 'fingrey'); fin(a, r * .97, 1.15, .95, r + .055, 1.27, .76, .016, 'finlight')
    grid('strakeband', [[((r + .006) * math.cos(t), s, (r + .006) * math.sin(t)) for t in np.linspace(0, TAU, 56, endpoint=False)] for s in (1.30, 1.36)], 'finlight', cyc=True); grid('strakeband', [[((r + .006) * math.cos(t), s, (r + .006) * math.sin(t)) for t in np.linspace(0, TAU, 56, endpoint=False)] for s in (1.86, 1.92)], 'finlight', cyc=True); [tube([Vector(V3(0, s + .05 * math.cos(q), r - .004 + .045 * math.sin(q))) for q in np.linspace(0, math.pi, 7)], 11, 'gunsteel') for s in (1.42, 2.18)]


def tank():
    r = .33; body('wtank', ogive(1.9, r, 30, p=.60) + [(2.8, r), (3.6, r)] + [(3.6 + 2.0 * u, max(.012, r * (1 - u ** 2.1) ** .85)) for u in np.linspace(.05, 1, 22)], 72, 5.6)
    for a in (-18, 198): fin(a, .16, 4.72, .62, .46, 5.02, .32, .016, 'finlight')
    P = lambda z, a, b, w: [(w * x, a + (b - a) * u, z) for x, u in ((0, 0), (.6, .05), (1, .18), (1, .75), (.5, .94), (0, 1), (-.5, .94), (-1, .75), (-1, .18), (-.6, .05))]; grid('tankpylon', [P(.29, 1.25, 4.05, .060), P(.42, 1.45, 4.3, .055), P(.60, 1.85, 4.75, .062), P(.70, 2.0, 4.85, .070)], 's_rail', cyc=True, sharp=30); [rod(V3(q * .058, s, .47), V3(q * .064, s, .47), [(9, 0), (9, 1), (0, 1)], 'dark', 16, 'bolt') for q in (-1, 1) for s in (2.0, 2.4, 3.2, 3.8)]


def pylon():
    """weapon pylon with the bomb rack; origin = middle of its upper front"""
    P = lambda z, a, b, w: [(w * x, a + (b - a) * u, z) for x, u in ((0, 0), (.55, .03), (1, .14), (1, .80), (.5, .95), (0, 1), (-.5, .95), (-1, .80), (-1, .14), (-.55, .03))]; grid('pylon', [P(.05, .0, 1.95, .055), P(-.10, -.10, 1.88, .055), P(-.25, -.24, 1.78, .055), P(-.30, -.20, 1.72, .048), P(-.302, -.1, 1.6, .01)], 's_rail', cyc=True, sharp=30)
    for q in (-1, 1): [rod(V3(q * .05, s, -.27), V3(q * .125, s, -.345), [(9, 0), (9, .75), (17, .76), (17, 1), (0, 1)], 'gunsteel', 18, 'swaybrace') for s in (.55, .72, 1.14, 1.31)]; [rod(V3(q * .054, s, -.12), V3(q * .0585, s, -.12), [(8, 0), (8, 1), (0, 1)], 'dark', 16, 'bolt') for s in (.2, .6, 1.0, 1.4)]
    lathe_at(('x', 0, 0, 0), [(0, 0)], 'dark') if 0 else None


def launcher():
    """missile rail with its adapter; origin = under the wing"""
    P = lambda s, w, a, b: [(x * w, s, z) for x, z in ((-1, a), (-1, b), (-.55, b - .012), (.55, b - .012), (1, b), (1, a))]; grid('rail', [P(-.62, .004, -.14, -.15), P(-.50, .022, -.125, -.165), P(-.30, .034, -.115, -.180), P(1.75, .034, -.115, -.180), P(1.95, .020, -.12, -.165), P(2.0, .006, -.13, -.15)], 'finlight', cyc=True, sharp=25); Q = lambda z, a, b, w: [(w * x, a + (b - a) * u, z) for x, u in ((0, 0), (1, .12), (1, .85), (0, 1), (-1, .85), (-1, .12))]; grid('adapter', [Q(.04, .1, 1.35, .045), Q(-.13, -.02, 1.3, .045)], 's_rail', cyc=True, sharp=30)


def pod():
    """targeting pod with a cut glass head"""
    r = .152; body('wpod', [(.30, .118), (.40, .140), (.46, r), (1.1, r), (2.05, r), (2.28, .135), (2.36, .11), (2.40, .05), (2.41, .004)], L=2.42)
    f = [(-.35, .0), (-.35, -.9), (.35, -.9), (.35, 0), (.35, .9), (-.35, .9)]; b = [(math.cos(t), math.sin(t)) for t in np.radians([210, 250, 290, 330, 50, 130])]; b = [(-.95, .0), (-.45, -.95), (.45, -.95), (.95, 0), (.5, .85), (-.5, .85)]; f = [(-.10, .0), (-.10, -.15), (.10, -.15), (.10, 0), (.10, .10), (-.10, .10)]; F0 = [(x * r, .0 + .02 * (z > 0), z * r) for x, z in f]; B0 = [(x * r * .80, .30, z * r * .80) for x, z in b]; grid('podhead', [F0, B0], 'podglass', cyc=True, sharp=5); grid('podnose', [[(0, .004, 0)] * 6, F0], 'dark', cyc=True, sharp=5); q = [(*[p * 1.03 for p in x[:1]], x[1], x[2] * 1.03) for x in B0]; [rod(V3(*F0[i]), V3(*B0[i]), [(4, 0), (4, 1)], 's_rail', 8, 'podedge') for i in range(6)]; lathe_at(('x', 0, 0, 0), [(.095, -.285), (.118, -.30), (.121, -.31)], 's_rail', 40, 'podcollar')
    P = lambda z, a, b_, w: [(w * x, a + (b_ - a) * u, z) for x, u in ((0, 0), (1, .1), (1, .9), (0, 1), (-1, .9), (-1, .1))]; grid('podpylon', [P(.12, .85, 1.85, .06), P(.34, .75, 1.95, .06)], 's_rail', cyc=True, sharp=30)


def unit(name, f):
    """builds a weapon and ties all its parts to one empty at its nose"""
    CUR[0] = name; old = set(bpy.data.objects); f(); e = bpy.data.objects.new(name, None); kit.coll(name).objects.link(e); e.empty_display_size = .3
    for o in set(bpy.data.objects) - old - {e}: o.parent = e; o.matrix_parent_inverse = Matrix.Translation((0, -F.Y0, 0))
    return e


def hang(src, name, x, s, z, roll=0., col='Stores'):
    """a copy of a weapon with its nose at (x, s, z)"""
    e = src.copy(); e.name = name; kit.coll(col).objects.link(e); e.location = V3(x, s, z); e.rotation_euler = (0, math.radians(roll), 0)
    for c in src.children: o = c.copy(); kit.coll(col).objects.link(o); o.parent = e; o.matrix_parent_inverse = c.matrix_parent_inverse
    return e


SPOTS = {}                                      # name -> (what, x, s, z, roll)
for s, q in ((-1, 'L'), (1, 'R')):
    SPOTS['AIM120_' + q] = ('aim120', s * 4.752, 8.90, 0, 90 * s); SPOTS['AIM9X_' + q] = ('aim9x', s * 3.99, 8.98, -.264, 0); SPOTS['LAUNCHER_' + q] = ('launcher', s * 3.99, 9.72, -.015, 0); SPOTS['JDAM_' + q] = ('jdam', s * 3.05, 7.92, -.575, 0); SPOTS['PYLON_' + q] = ('pylon', s * 3.05, 9.05, -.030, 0); SPOTS['TANK_' + q] = ('tank', s * 1.80, 6.35, -.690, 0)
SPOTS['POD'] = ('pod', .62, 4.75, -1.42, 0)


def build(skip=()):
    [skin(n, **k) for n, k in (('w120', dict(metal=.1)), ('w9x', dict(metal=.1)), ('wjdam', dict(metal=.05)), ('wtank', {}), ('wpod', {}))]; P = lambda n, c, r=.5, m=.1, **k: paint(n, c, r, float(m), bump=.05, grain=700, **k); P('finlight', '#a4a7a9', .5, wear=.25); P('fingrey', '#74777b', .5, wear=.25); P('sooty', '#1b1b1b', .8, 0); flat('seeker', '#1d232b', .04); flat('podglass', '#1a1512', .03, .6)
    for f in (aim120, aim9x, jdam, tank, pylon, launcher, pod): UNITS[f.__name__] = unit(f.__name__, f)
    out = {n: hang(UNITS[w], n, x, s, z, a) for n, (w, x, s, z, a) in SPOTS.items() if n not in skip}
    for n in UNITS: c = bpy.data.collections[n]; c.hide_render = c.hide_viewport = True
    return out


UNITS = {}
