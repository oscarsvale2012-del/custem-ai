"""Open reflex sight from the photo: hood with coated lens at the front, brightness dial in the middle,
emitter housing with the reticle selector (four reticles + lever) at the back, clamp base with two hex bolts."""
from kit import *

S0 = np.array([0, -66.0, 28.5])                 # middle of the base, on top of the rail
AXIS_Z = 28.5 + 40.5                            # height of the red dot / aiming line
LENS_Y = -66 + 30.5
LENS_TILT = 9                                   # degrees, top of the lens leaning forward


def window(grow=0.0):
    """the D-shaped window of the photo: straight sides, big round top corners, pinched bottom"""
    c = rnd([(-17.0, 25.6), (17.0, 25.6), (18.6, 34), (18.6, 52), (-18.6, 52), (-18.6, 34)], 7.6, seg=72)
    return c.offset(grow, J.Round, 2, 72) if grow else c


def sight():
    P = lambda m: m.translate(tuple(S0))
    A = lambda n, m, mat, ang=32: add(n, P(union(m) if isinstance(m, list) else m), mat, 'Gun', 'Sight', ang)
    # clamp base
    b = side(rnd([(-40, -3.4), (36, -3.4), (38, -1), (38, 9.4), (36, 11.6), (-38, 11.6), (-40, 9.4)], 1), -16.5, 16.5)
    b = b ^ front(rnd([(-16.5, -1.6), (-14.4, -6.2), (14.4, -6.2), (16.5, -1.6), (16.5, 9.6), (13.6, 11.8), (-13.6, 11.8), (-16.5, 9.6)], .8), -60, 60)
    b += (side(rrect(-40, 38, -6.2, 0, 1.6), -14.6, 14.6)) ^ front(cs([(-16.5, -1.6), (-14.4, -6.2), (14.4, -6.2), (16.5, -1.6), (16.5, 3), (-16.5, 3)]), -60, 60)
    b -= front(cs([(-8.0, 0), (-10.9, -2.8), (-10.9, -3.3), (-8.0, -6.0), (-8.0, -9), (8.0, -9), (8.0, -6.0), (10.9, -3.3), (10.9, -2.8), (8.0, 0)]).translate((0, .2)), -60, 60)
    b -= side(rnd([(-24, -7), (24, -7), (24, -3.4), (20, -.6), (-20, -.6), (-24, -3.4)], 1), 11.4, 20) + side(rnd([(-24, -7), (24, -7), (24, -3.4), (20, -.6), (-20, -.6), (-24, -3.4)], 1), -20, -11.4)
    b -= both(cx(3.5, 14.4, 20, -28, 3.4, seg=36)) + both(cx(3.5, 14.4, 20, 26, 3.4, seg=36))
    A('SightBase', b, 'anod_sight')
    hx = lambda r_: C([[(r_ * math.cos(a), r_ * math.sin(a)) for a in np.arange(6) * math.pi / 3]])
    bolt = lambda y, z, x0, x1, r_=3.1, h=1.5: T(M.extrude(C.circle(r_, 32) - hx(h), x1 - x0), [[0, 0, 1, x0], [1, 0, 0, y], [0, 1, 0, z]]) + cx(r_, x0 - 1, x0, y, z, seg=32)
    A('SightBolts', both(bolt(-28, 3.4, 13, 15.6)) + both(bolt(26, 3.4, 13, 15.6)), 'phos')
    # lower deck
    d = side(rnd([(-39, 13.2), (37.5, 13.2), (37.5, 20), (34, 22.2), (8, 22.2), (5, 20.6), (-12, 20.6), (-14, 22.6), (-39, 22.6)], .8), -16.6, 16.6)
    d = d ^ front(rnd([(-16.6, 14.4), (-15, 12.8), (15, 12.8), (16.6, 14.4), (16.6, 20), (14.8, 22.8), (-14.8, 22.8), (-16.6, 20)], .6), -60, 60)
    d += box(-11, 11, -34, 32, 10, 14) + cz(4, 10, 14, 0, 0)
    d -= both(cx(3.9, 15.2, 20, 2, 17.0, seg=36))
    A('SightDeck', d, 'anod_sight')
    A('SightWindage', cx(3.3, 12, 16.9, 2, 17.0, seg=36) - T(M.extrude(hx(1.75), 5), [[0, 0, 1, 14.6], [1, 0, 0, 2], [0, 1, 0, 17]]) + (cx(3.3, -16.9, -12, 2, 17.0, seg=36) - T(M.extrude(hx(1.75), 5), [[0, 0, 1, -19], [1, 0, 0, 2], [0, 1, 0, 17]])), 'phos')
    # hood: swept back towards the shooter at the bottom, slightly leaning forward at the top
    ho = side(rnd([(16.5, 20), (37.4, 20), (40.6, 56), (28, 56), (24.6, 44), (19, 30)], 1.2, 2), -25, 25)
    outer = rnd(window(2.9) + rnd([(-16.6, 18), (16.6, 18), (19.2, 32), (-19.2, 32)], 1), 0, 1.5)
    ho ^= front(outer, 0, 60)
    ho -= front(window(), 0, 60)
    ho -= side(cs([(20, 22.2), (60, 22.2), (60, 24.6), (20, 24.6)]), -14, 14) ^ front(rrect(-14, 14, 20, 24.6), 34, 60)
    A('SightHood', ho, 'anod_sight', 38)
    # lens seat ring inside the hood
    seat = T(M.extrude(window(.25) - window(-1.0), 1.0), [[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]])
    tilt = lambda m: rot(m.translate((0, LENS_Y - S0[1] + 1.1, 0)), (0, LENS_Y - S0[1], AXIS_Z - S0[2]), 'x', -LENS_TILT)
    A('SightLensRing', tilt(seat), 'phos')
    lens = T(M.extrude(window(-.35), .9), [[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]])
    A('SightLens', tilt(lens.translate((0, -.9, 0))), 'glass')
    # brightness dial (numbers R 1-11 on the rim)
    k = rev([(0, 0), (14.4, 0), (14.4, 6.6), (13.8, 7.2), (12.6, 7.4), (12.2, 6.9), (10.6, 6.9), (10.2, 7.4), (0, 7.4)], 'z', (0, 1.6, 20.0), 96)
    k -= union([cz(1.5, 19, 29, 15.2 * math.cos(a), 1.6 + 15.2 * math.sin(a), seg=16) for a in np.arange(12) * math.pi / 6 + math.pi / 12])
    k -= union([rot(box(-.35, .35, 12.4, 14.6, 26.6, 29), (0, 0, 0), 'z', a).translate((0, 1.6, 0)) for a in np.arange(0, 360, 5)])
    k -= box(-7, 7, .9, 2.3, 26.6, 28)
    A('SightDial', k, 'anod_dial')
    # emitter housing: chamfered block
    e0, e1, z0, z1 = -41.5, -13.2, 20.8, 30.6
    h = M.batch_hull([rbox(-16.4, 16.4, e0 + 1, e1, z0, 25.4, .8), rbox(-12.8, 12.8, e0 + 5.5, e1 - 1.4, z0, z1, .8)])
    h -= M.batch_hull([box(-5, 5, e1 - 4.2, e1 + 4, 24.6, 28.6), box(-6.6, 6.6, e1 + .5, e1 + 4, 23.6, 30.2)])
    A('SightHousing', h, 'anod_sight')
    A('SightEmitter', box(-4.4, 4.4, e1 - 4.4, e1 - 3.6, 24.9, 28.3), 'emitter')
    # reticle selector drum and lever at the back
    dr = rev([(0, -45.6), (10.2, -45.6), (11.4, -44.4), (11.4, -38), (0, -38)], 'y', (0, 0, 14.4), 72)
    dr = dr ^ box(-20, 20, -50, -30, 2.6, 24)
    dr += box(-14.6, 14.6, -41, -37, 13, 22)
    A('SightSelector', dr, 'anod_icons')
    lv = M.batch_hull([rbox(-2.3, 2.3, -48.6, -44, 11.6, 16.6, .7), rbox(-1.7, 1.7, -48.2, -44.4, 1.8, 5, .7)]) + cy(4.2, -47.0, -45, 0, 14.4, seg=36)
    lv = rot(lv, (0, 0, 14.4), 'y', 38)
    lv -= union([rot(box(-3, 3, -49.4, -48.2, z - .3, z + .3), (0, 0, 14.4), 'y', 38) for z in (3.4, 4.6, 5.8, 7, 8.2)])
    A('SightLever', lv, 'phos')
