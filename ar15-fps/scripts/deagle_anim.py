"""First-person motion of the pistol. Uses the machinery of anim.py with its own poses, recoil, draw and reloads."""
import importlib.util, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_s = importlib.util.spec_from_file_location('anim_deagle_base', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'anim.py'))
A = importlib.util.module_from_spec(_s); _s.loader.exec_module(A)
import r6arms

v = lambda *q: np.array(q, float)
mm = lambda *q: np.array(q, float) * .001
Y = lambda px: (1355 - px) / (6.85 if px < 1355 else 6.5)
Z = lambda py: (908 - py) / 6.75
TRAVEL = .047
REAR, FRONT = (-73.0, 18.7), (152.0, 21.4)                              # notch and front blade, as in deagle.py
TH = math.atan2(FRONT[1] - REAR[1], FRONT[0] - REAR[0])
A.PIV = mm(0, -52, -62)
eye = (REAR[1] + 62) * math.cos(TH) - (REAR[0] + 52) * math.sin(TH)
A.HIP = v(.046, .334, -.112, 1.8, -1.8, 3.2)                             # both arms out, gun almost in the middle
A.ADS = v(0, .285, -eye * .001, -math.degrees(TH), 0, 0)
A.RUN = v(.048, .312, -.128, 10.0, 6.0, 13.0)
A.SPRINT = v(.060, .296, -.118, 27.0, 14.0, 27.0)                        # close to the chest, muzzle up and to the left
A.TILT = v(.098, .378, -.066, 21.0, 46.0, 20.0)                          # turned in the wrist: the bottom of the grip looks at the left hand
A.STOW = v(.250, .130, -.540, -78.0, 6.0, 10.0)
RK = v(.066, .352, -.088, 7.0, -13.0, 9.0)                               # in front of the chest, top turned to the left hand
A.FORE, A.MAGP, A.CATCH, A.R_HAND = mm(-27, -52, -112), mm(-8, -80, -166), mm(-60, -46, -30), mm(21, -84, -99)
RACK = mm(-58, -74, -42)                                                # fingers low on the slide, so that the slide stays in view
A.SHO_R, A.REF_R = v(.190, -.090, -.420), v(.068, .300, -.152)           # the arms come from the chest and meet at the grip
A.SHO_L, A.REF_L = v(-.215, -.075, -.420), v(.020, .330, -.162)
A.HEFT = dict(f=3.1, z=.32, pitch=.30, yaw=.24, roll=.26, head=.9)
A.LOOSE = dict(Mag=(.0005, .25))
A.MOVING = ('Mag', 'Bolt', 'Hammer', 'Trigger', 'MagRelease', 'BoltCatch')
A.MC = mm(0, -52, -78)
A.TRIGGER = (mm(0, Y(1432), Z(1150)), -11.0)
A.HAMMER_AT, A.HAMMER_DEG = mm(0, Y(1905), Z(1112)), 34.0
A.CATCH_AT, A.REL_X = mm(0, Y(1425), Z(1140)), .0018
A.catch_matrix = lambda c: A.about(A.CATCH_AT, A.R3(-4.5 * c, 0, 0))
A.PIVOT = {'CameraBone': (0, 0, 0), 'Gun': A.PIV, 'Right Arm': (0, r6arms.L * .00025, 0), 'Left Arm': (0, r6arms.L * .00025, 0), 'Mag': A.MC, 'Bolt': (0, -.04, 0), 'Hammer': A.HAMMER_AT, 'Trigger': A.TRIGGER[0],
           'MagRelease': mm(0, Y(1477), Z(1318)), 'BoltCatch': A.CATCH_AT}
A.PREFIX, A.FLASH_PART, A.PORT, A.CASE = 'DE_', 'DE_Barrel', (.006, .012, .014), (1.45, .74)
# no suppressor here: a big ball of fire, and the slots on top of the barrel blow two more flames up and out
A.EFFECT = dict(light=4.5, power=3.4, front=.32, jets=[((0, 0, 0), (0, 1, 0), .56), ((-.013, -.016, .012), (-.6, .3, 1), .23), ((.013, -.016, .012), (.6, .3, 1), .23)],
                smoke=8, port_smoke=2, sparks=(9, 18), spark_power=60, wisps=9, cover=.85, smoke_colour=(.74, .75, .76))
del A.BARE_PART, A.BARE_EFFECT                                           # that is the rifle's
A.FIRE = .92
A.WEAPON, A.AIM_DIR = 'Deagle', (0, math.cos(TH), math.sin(TH))
A.FOCUS = (14.0, .62)                                                   # iron sights: the eye is on the front blade
A.CLIMB, A.CLIMB_TIME = (1.9, .38), (17.0, .60)
A.PLAN = [('Equip', None), ('Idle', .9), ('Walk', 1.6), ('Run', 1.8), ('Sprint', 2.6), ('Idle', .5), ('Burst', 1.15), ('AimIn', None), ('AimIdle', 1.0), ('AimBurst', 2.75), ('AimOut', None), ('ReloadEmpty', None), ('Idle', .8)]
A.GUNS = dict(Burst=[0, .42], AimBurst=[0, .72, 1.34, 1.62, 1.90])
gam, hit, mj, keys, spring, human, Clip = A.gam, A.hit, A.mj, A.keys, A.spring, A.human, A.Clip


def shot_delta(t, aim):
    """a magnum: a slap into the palms, then the whole gun flips up around the wrists and rises, hangs there for a moment, and the arms haul it back down,
    a little too far. On top of that the slide: it bangs against its stop, and slams shut while the gun is still up"""
    s, h = (.74, .85) if aim else (1.0, 1.0)
    g = gam(t, .018) * v(.0008, -.0200, .0010, 1.2, -.6, .2) + gam(t, .092) * v(.0040, -.0300, .0330, 20.0, -4.2, 2.6)
    g += hit(t, .036, v(0, -.0045, .0016, 1.7, .6, .3), 8.5, 12, .006) + hit(t, .112, v(0, .0065, -.0022, -1.9, -.5, -.2), 7.5, 11, .006)
    g += hit(t, 0, v(.0008, 0, -.0022, .55, 3.4, .8), 9.5, 10) + hit(t, .36, v(-.0010, .0050, -.0085, -5.2, 1.8, -1.0), 1.9, 5.6, .06)
    c = gam(t, .055) * v(0, -.0080, .0018, 2.3, .60, -.40) + hit(t, 0, v(.0006, 0, .0012, .70, 1.70, .60), 11.5, 11) + hit(t, .24, v(0, 0, -.0014, -.85, -.40, .25), 2.2, 6, .05)
    w = (1 - mj((t - A.FIRE * .58) / (A.FIRE * .42)))[:, None] * (t >= 0)[:, None]
    return g * s * w, c * h * w


def cycle(t):
    b = TRAVEL * np.interp(t, [0, .008, .034, .056, .104, .112, .125, 1], [0, .06, 1, 1, .02, .05, 0, 0])
    return b * (t >= 0), np.interp(t, [-.05, 0, .13, .22], [0, 1, 1, 0]), np.interp(t, [-.012, 0, .010, .030, .070, 1], [0, 1, 1, -.12, 0, 0])


A.shot_delta, A.cycle = shot_delta, cycle


def sprint():
    """both hands stay on the gun: pulled in to the chest, muzzle up and across, and the whole triangle of the arms swings with the shoulders"""
    f = 1.62
    return A.loop_clip('Sprint', 4 / f, A.SPRINT, 1.2, 1.8, f, (.0260, .0110, .0190, 3.6, 6.2, 5.6), (.015, 0, .0250, 1.05, 1.55, 1.05), 31, 1.6, .75)


A.sprint = sprint


def idle():
    """held steady in both hands: he breathes, but the gun hardly wanders"""
    k = A.loop_clip('Idle', 8.0, A.HIP, .62, .8, seed=3)
    bump = lambda c, w: np.exp(-((k.t - c) / w) ** 2)[:, None]
    k.g += bump(3.0, .75) * v(-.0026, 0, -.0032, -.7, 1.1, .7) + bump(5.9, .50) * v(.0012, -.0040, .0022, .9, -.8, -.3)
    k.g += hit(k.t, 5.45, v(.0004, -.0010, .0012, .55, -.9, .3), 5.5, 7)                    # the fingers close again
    k.c += bump(3.1, .9) * v(-.004, 0, -.002, -.3, .8, .5)
    k.g[-1], k.c[-1] = k.g[0], k.c[0]
    return k


A.idle = idle


def equip():
    """draw: the gun leaves the holster muzzle down and swings up in one hand, the left hand meets it, racks the slide and closes around the grip,
    then both arms push it out"""
    k = Clip('Equip', 2.75)
    t = k.t
    H, S = A.HIP, A.STOW
    chest = v(.052, .270, -.146, 5.0, -2.0, 5.0)
    tgt = keys(t, [(0, S), (.07, S), (.17, S + v(-.02, .02, .15, 5, -3, 0)), (.30, v(.165, .230, -.225, -34, -2, 12)), (.44, v(.098, .325, -.078, 16, -10, 10)), (.60, RK + v(.002, .002, .008, 4, 2, 1)), (.80, RK), (1.00, RK + v(.004, -.022, -.004, 5, 4, 2.5)),
                   (1.12, RK + v(.004, -.021, -.002, 5, -4, 1)), (1.21, RK + v(-.001, .014, .001, -4, 1, 0)), (1.34, RK + v(-.004, -.004, -.006, -1, 5, -1)), (1.56, chest), (1.70, chest + v(0, .006, .002, 1, 0, 0)), (1.94, H + v(0, .010, .002, -1, 0, 0)), (2.12, H), (2.75, H)])
    g, c = human(t, 1.0, 2.0, 171)
    one = keys(t, [(0, 1.5), (.75, 1.4), (1.5, .9), (2.1, .62), (2.75, .62)])
    k.g = spring(tgt, 4.8, .52, .5) + g * one * mj(t / .3)[:, None]
    grab, pull, fly, wrap = .78, .84, 1.135, 1.54
    k.g += hit(t, .10, v(-.002, 0, .003, 2.0, 2.0, -1.0), 3.4, 6)                               # it comes free of the holster
    k.g += hit(t, .43, v(.001, -.002, .006, 3.2, -2.8, 1.2), 4.4, 6.5)
    k.g += hit(t, grab, v(.002, -.002, -.003, -.9, 2.2, -.9), 8, 11)
    k.g += hit(t, pull + .13, v(0, -.004, .001, 1.6, 1.0, .5), 8, 11)
    k.g += hit(t, fly + .028, v(0, .0075, .002, -3.6, -1.8, .8), 8.2, 8.5)                      # the slide slams shut
    k.g += hit(t, wrap, v(.0016, .001, .002, .9, -1.7, -.8), 7.5, 10)                           # the left hand closes around the right
    k.g += hit(t, 1.95, v(0, -.003, .0018, 1.0, .7, -.3), 5.0, 7)                               # elbows lock
    look = keys(t, [(0, np.zeros(6)), (.20, v(0, 0, -.003, -3.6, 2.0, -3.8)), (.50, v(0, 0, 0, -1.6, 1.0, -1.2)), (.95, v(.001, .003, 0, -3.0, -1.4, .2)), (1.10, v(.001, .004, 0, -3.6, -1.8, .3)), (1.55, v(0, 0, 0, -2.0, .4, .3)), (2.0, np.zeros(6)), (2.75, np.zeros(6))])
    k.c = spring(look, 2.6, .68) + c + hit(t, .43, v(0, 0, .0012, .6, .8, .25), 4.8, 6.5) + hit(t, fly + .028, v(0, 0, .0004, -.6, .5, .15), 9, 10) + hit(t, 1.95, v(0, .001, 0, .35, -.25, .1), 6, 8)
    k.bolt = TRAVEL * keys(t, [(0, 0), (pull, 0), (pull + .16, 1), (fly, 1), (fly + .030, 0), (2.75, 0)])[:, 0]
    k.ham = keys(t, [(0, 1), (pull + .02, 1), (pull + .11, 0), (2.75, 0)])[:, 0]                # carried with the hammer down
    k.left = [(0, 'cam', (-.30, .18, -.60), 0), (.38, 'cam', (-.20, .30, -.46), 0), (grab - .02, 'bolt', RACK + mm(-3, 4, -3), .5), (grab + .03, 'bolt', RACK, 0), (fly, 'bolt', RACK, 0), (fly + .09, 'gun', RACK + mm(-26, -76, -16), 0),
              (wrap, 'gun', A.FORE, .8), (2.75, 'gun', A.FORE, 0)]
    k.events = dict(cloth=.06, grab=grab, slide_back=pull + .02, slide_forward=fly + .018, shoulder=wrap)
    return A.weigh(k, .8, 172)


def reload(empty=False):
    """the wrist turns the grip towards the left hand; the thumb drops the old magazine; a fresh one comes up from the belt, finds the well, goes home under the palm;
    the left hand moves up to the slide, racks it and closes around the grip again. Empty: first a glance at the slide that stayed open"""
    late = .30 if empty else 0.0
    dur = 3.00 + late
    k = Clip('ReloadEmpty' if empty else 'Reload', dur)
    U = k.t
    t = np.maximum(U - late, 0)
    end = dur - late
    H, T = A.HIP, A.TILT
    B = T + v(.002, -.004, .008, 2.5, 5, 2)
    start = H + (v(.008, -.022, .026, 9, -17, 4) if empty else np.zeros(6))
    ks = [(0, start), (.05, start + v(0, 0, -.003, -1, 1, 0)), (.30, T), (.40, T + v(-.002, 0, .010, 4, -4, -1)), (.62, B), (.98, B + v(0, .002, .002, 0, 1, .5)), (1.16, T + v(0, 0, .002, 0, 1, 0)), (1.30, T + v(.001, 0, -.004, -1.5, 0, 0)), (1.40, T + v(-.001, 0, .009, 2.5, -1, 0)), (1.52, T + v(-.002, 0, .002, 0, -4, -1)),
          (1.80, RK), (1.88, RK), (2.04, RK + v(.004, -.022, -.004, 5, 4, 2.5)), (2.09, RK + v(.004, -.022, -.003, 5, 3, 2)), (2.17, RK + v(-.001, .014, .001, -4, 1, 0)), (2.30, RK + v(-.006, .002, -.012, -2, 6, -2)), (2.54, H + v(0, -.012, -.002, .5, 1, .3)), (2.70, H + v(0, .003, 0, -.6, 0, 0)), (end, H)]
    tgt = keys(t, ks)
    if empty:
        w = mj(U / .19)[:, None]
        tgt = np.where((U < late)[:, None], H * (1 - w) + start * w, tgt)
    g, c = human(U, 1.15, 1.8, 181)
    one = keys(t, [(0, .62), (.3, 1.3), (1.9, 1.3), (2.5, .7), (end, .62)])
    k.g = spring(tgt, 4.6, .56, .4) + g * one * mj(U / .15)[:, None]
    rel, touch, seat, grab, pull, fly, wrap = .355, 1.150, 1.375, 1.80, 1.87, 2.105, 2.50
    D = lambda x, y, z, p=0, r=0, w=0: np.array([x * .001, y * .001, z * .001, p, r, w])
    lean = .18
    # the old one: slides down the well, then falls freely (straight down for the player, not for the tilted gun)
    ax = v(0, -lean, -1) / math.hypot(1, lean); down = A.R3(*T[3:]).T @ v(0, 0, -1)
    f = np.maximum(t - rel - .015, 0); along = .55 * f + .5 * 7.0 * f * f
    te = (-.55 + math.sqrt(.55 ** 2 + 2 * 7.0 * .118)) / 7.0; ve = .55 + 7.0 * te; fr = np.maximum(f - te, 0)[:, None]
    pos = np.minimum(along, .118)[:, None] * ax + fr * ve * ax + .5 * 9.81 * fr ** 2 * down
    old = np.c_[pos, -70 * fr, 55 * fr, 20 * fr]
    new = keys(t, [(0, D(-210, -130, -470, -30, 24, 14)), (.80, D(-210, -130, -470, -30, 24, 14)), (.98, D(-74, -62, -250, -14, 13, 7)), (1.08, D(-14, -27, -146, -5, 5, 2)), (touch, D(-2, -20.5, -119, 2.5, -2, -1)), (1.215, D(0, -17.6, -98, 0, 0, 0)), (1.31, D(0, -3.6, -20)), (1.345, D(0, -2.3, -13)), (seat, D(0, 0, 0)), (end, D(0, 0, 0))])
    k.mag = np.where((t < .78)[:, None], old, new)                                               # both are out of the picture when they swap
    free = ((t > .85) & (t < 1.14)).astype(float)
    from scipy.ndimage import gaussian_filter1d as gf
    k.mag += A.drift(U, [.0013, .0011, .0011, 1.0, 1.4, 1.0], ((1.5, 4, .5), (7, 11, .22)), 191) * gf(free, 3)[:, None]
    P = lambda t0, amp, f_, d: hit(U, t0 + late, amp, f_, d)
    k.g += P(.28, v(0, 0, .003, 1.4, 1.6, .6), 4.5, 7) + P(rel, v(.0006, 0, .0006, .5, -1.0, -.4), 9, 12) + P(rel + .16, v(0, 0, .0026, 1.3, -.8, .2), 4.8, 7.5)
    k.g += P(touch, v(-.0012, .0006, .0014, .8, -1.3, -.8), 9, 12) + P(seat - .008, v(-.0010, .001, .0098, 3.4, -2.0, .7), 6.4, 8)
    k.g += P(grab, v(.002, -.002, -.003, -.9, 2.0, -.8), 8, 11) + P(pull + .13, v(0, -.004, .001, 1.6, 1.0, .5), 8, 11) + P(fly + .028, v(0, .0075, .002, -3.6, -1.8, .8), 8.2, 8.5) + P(wrap, v(.0016, .001, .002, .9, -1.6, -.8), 7.5, 10)
    left = [(0, 'gun', A.FORE, 0), (.12, 'gun', A.FORE, 0), (.52, 'cam', (-.24, .26, -.46), .4), (.78, 'cam', (-.24, .26, -.50), 0), (.84, 'mag', A.MAGP, 0), (seat, 'mag', A.MAGP, 0), (seat + .07, 'mag', A.MAGP, 0),
            (grab - .02, 'bolt', RACK + mm(-3, 4, -3), .6), (grab + .03, 'bolt', RACK, 0), (fly, 'bolt', RACK, 0), (fly + .09, 'gun', RACK + mm(-26, -76, -16), 0), (wrap, 'gun', A.FORE, .8), (end, 'gun', A.FORE, 0)]
    k.left = [(a + late if a else 0, *r) for a, *r in left]
    look = keys(t, [(0, v(0, 0, 0, -2.0, -1.4, .4) if empty else np.zeros(6)), (.34, v(0, 0, 0, -1.8, 1.8, 1.0)), (.75, v(0, 0, 0, -3.0, 1.4, 2.2)), (1.12, v(0, 0, 0, -4.0, 1.8, 1.8)), (1.45, v(0, 0, 0, -2.6, 1.0, .9)), (1.95, v(.001, .003, 0, -3.0, -1.2, .2)), (2.12, v(.001, .003, 0, -2.6, -1.2, .1)), (2.55, v(0, 0, 0, -.4, 0, 0)), (2.75, np.zeros(6)), (end, np.zeros(6))])
    if empty:
        look = np.where((U < late)[:, None], look[0] * mj(U / .22)[:, None], look)
    k.c = spring(look, 2.4, .70) + c * mj(U / .15)[:, None] + P(seat, v(0, 0, .0010, .9, -.5, .15), 7.2, 8.8) + P(fly + .028, v(0, 0, .0004, -.6, .5, .15), 9, 10)
    k.bolt = TRAVEL * keys(t, [(0, 0), (pull, 0), (pull + .16, 1), (fly, 1), (fly + .030, 0), (end, 0)])[:, 0]
    if empty:
        k.bolt = np.where(t <= fly, TRAVEL + .0022 * keys(t, [(0, 0), (pull, 0), (pull + .12, 1), (end, 1)])[:, 0], k.bolt)        # it is open already: a short tug lets go of the catch
        k.catch = np.interp(t, [0, pull + .08, pull + .13, end], [1, 1, 0, 0])
    k.events = {e: q + late for e, q in dict(mag_release=rel, mag_out=rel + .03, mag_touch=touch, mag_seat=seat - .028, slide_back=pull + .02, slide_forward=fly + .018, grab=wrap).items()}
    k.rel = np.interp(t, [0, rel - .04, rel, rel + .12, rel + .18, end], [0, 0, 1, 1, 0, 0])
    return A.weigh(k, .6, 182)


A.equip, A.reload = equip, reload
_show = A.showreel


def showreel():
    k = _show()
    last = max(t for t, e in k.ev if e == 'shot')
    back = next(t for n, t, d in k.segs if n == 'ReloadEmpty')
    i = (k.t >= last + .034) & (k.t <= back + .02)                         # the last round leaves the slide locked open
    k.bolt[i], k.catch[i] = TRAVEL, 1
    return k


A.showreel = showreel
A.__name__ = 'deagle_anim'
sys.modules[__name__] = A
if __name__ == '__main__':
    A.report()
