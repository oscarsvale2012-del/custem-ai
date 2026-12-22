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
A.HIP = v(.070, .314, -.116, 1.6, -2.5, 4.5)
A.ADS = v(0, .285, -eye * .001, -math.degrees(TH), 0, 0)
A.RUN = v(.070, .300, -.150, 7.0, 7.0, 15.0)
A.SPRINT = v(.132, .290, -.150, 38.0, 8.0, 12.0)
A.TILT = v(.066, .315, -.064, 17.0, 27.0, 17.0)
A.STOW = v(.235, .110, -.520, -72.0, 8.0, 6.0)
A.FORE, A.MAGP, A.CATCH, A.R_HAND = mm(-52, -34, -104), mm(-6, -76, -158), mm(-60, -46, -30), mm(16, -70, -96)
RACK = mm(-56, -62, -44)                                                # fingers low on the slide, so that the slide stays in view
A.SHO_R, A.REF_R = v(.215, .02, -.47), v(.086, .300, -.158)
A.SHO_L, A.REF_L = v(-.13, .20, -.80), v(.018, .340, -.166)
A.MOVING = ('Mag', 'Bolt', 'Hammer', 'Trigger', 'MagRelease', 'BoltCatch')
A.MC = mm(0, -52, -78)
A.TRIGGER = (mm(0, Y(1432), Z(1150)), -11.0)
A.HAMMER_AT, A.HAMMER_DEG = mm(0, Y(1905), Z(1112)), 34.0
A.CATCH_AT, A.REL_X = mm(0, Y(1425), Z(1140)), .0018
A.catch_matrix = lambda c: A.about(A.CATCH_AT, A.R3(-4.5 * c, 0, 0))
A.PIVOT = {'CameraBone': (0, 0, 0), 'Gun': A.PIV, 'Right Arm': (0, r6arms.L * .00025, 0), 'Left Arm': (0, r6arms.L * .00025, 0), 'Mag': A.MC, 'Bolt': (0, -.04, 0), 'Hammer': A.HAMMER_AT, 'Trigger': A.TRIGGER[0],
           'MagRelease': mm(0, Y(1477), Z(1318)), 'BoltCatch': A.CATCH_AT}
A.PREFIX, A.FLASH_PART, A.PORT, A.CASE, A.FLASH = 'DE_', 'DE_Barrel', (.006, .012, .014), (1.45, .74), 4.5
A.JETS = [((0, 0, 0), (0, 1, 0), 2.4), ((-.013, -.016, .012), (-.6, .3, 1), .95), ((.013, -.016, .012), (.6, .3, 1), .95)]
A.FIRE = .84
A.WEAPON, A.AIM_DIR = 'Deagle', (0, math.cos(TH), math.sin(TH))
A.FOCUS = (14.0, .62)                                                   # iron sights: the eye is on the front blade
A.CLIMB = (1.25, .28)
A.PLAN = [('Equip', None), ('Idle', .9), ('Walk', 1.6), ('Run', 1.8), ('Sprint', 2.6), ('Idle', .5), ('Burst', 1.15), ('AimIn', None), ('AimIdle', 1.0), ('AimBurst', 2.75), ('AimOut', None), ('ReloadEmpty', None), ('Idle', .8)]
A.GUNS = dict(Burst=[0, .42], AimBurst=[0, .72, 1.34, 1.62, 1.90])
gam, hit, mj, keys, spring, human, Clip = A.gam, A.hit, A.mj, A.keys, A.spring, A.human, A.Clip


def shot_delta(t, aim):
    """a magnum: hard push into the palms, then the muzzle flips up, hangs for a moment, and the arms bring it back down through a small dip"""
    s, h = (.72, .85) if aim else (1.0, 1.0)
    g = gam(t, .022) * v(.0010, -.026, .0020, 2.2, -1.2, .3) * s + gam(t, .078) * v(.0030, -.020, .0230, 12.5, -3.6, 2.2) * s
    g += hit(t, 0, v(.0008, 0, -.0022, .55, 3.4, .8) * s, 9.5, 10) + hit(t, .23, v(-.0010, .0050, -.0075, -3.4, 1.6, -.9) * s, 2.0, 6.2, .05)
    c = gam(t, .060) * v(0, -.0060, .0014, 1.9, .55, -.35) * h + hit(t, 0, v(.0005, 0, .0010, .50, 1.35, .5) * h, 11.5, 11) + hit(t, .20, v(0, 0, -.0012, -.7, -.35, .2) * h, 2.2, 6, .05)
    w = (1 - mj((t - A.FIRE * .60) / (A.FIRE * .40)))[:, None] * (t >= 0)[:, None]
    return g * w, c * w


def cycle(t):
    b = TRAVEL * np.interp(t, [0, .008, .034, .056, .104, .112, .125, 1], [0, .06, 1, 1, .02, .05, 0, 0])
    return b * (t >= 0), np.interp(t, [-.05, 0, .13, .22], [0, 1, 1, 0]), np.interp(t, [-.012, 0, .010, .030, .070, 1], [0, 1, 1, -.12, 0, 0])


A.shot_delta, A.cycle = shot_delta, cycle


def sprint():
    """one hand on the gun, muzzle up; the left arm pumps against it"""
    f = 1.62
    k = A.loop_clip('Sprint', 4 / f, A.SPRINT, 1.2, 1.8, f, (.0220, .0200, .0240, 6.0, 5.0, 5.0), (.015, 0, .0250, 1.05, 1.55, 1.05), 31, 1.5)
    p = 2 * math.pi * f * k.t
    k.lfree[:] = 1
    s = np.sin(p + .35 + .25 * np.sin(p))
    k.lcam = np.c_[-.185 + .050 * s, .400 + .085 * s, -.235 + .080 * s + .012 * np.cos(2 * p)]
    k.lcam[-1] = k.lcam[0]
    return k


A.sprint = sprint


def equip():
    """draw from the holster, left hand meets it, rack the slide, settle"""
    k = Clip('Equip', 2.30)
    t = k.t
    H, S = A.HIP, A.STOW
    up = v(.076, .305, -.070, 15.0, -9.0, 7.0)
    rk = v(.084, .300, -.072, 8.0, 10.0, 13.0)
    tgt = keys(t, [(0, S), (.07, S), (.20, S + v(-.02, .03, .13, 6, -4, 0)), (.33, v(.140, .240, -.190, -16, 2, 7)), (.46, up), (.62, rk), (.80, rk), (.98, rk + v(.004, -.016, -.004, 3.5, 3, 1.5)), (1.06, rk + v(0, .006, 0, -1.5, -1, 0)), (1.20, rk + v(0, 0, 0, 0, -3, -2)), (1.50, H), (2.30, H)])
    g, c = human(t, 1.0, 2.0, 171)
    k.g = spring(tgt, 4.6, .52, .5) + g * mj(t / .3)[:, None]
    grab, rel = .72, 1.025
    k.g += hit(t, .43, v(.001, -.002, .005, 2.6, -2.2, 1.0), 4.8, 7)
    k.g += hit(t, grab, v(.002, -.002, -.003, -.9, 2.2, -.9), 8, 11)
    k.g += hit(t, rel + .025, v(0, .006, .002, -3.2, -1.8, .8), 8.5, 9)
    k.g += hit(t, 1.42, v(.002, .001, .002, .8, -1.5, -.8), 7, 10)
    look = keys(t, [(0, np.zeros(6)), (.22, v(0, 0, 0, -2.4, 1.4, -2.6)), (.55, v(0, 0, 0, -1.6, .8, -.8)), (.95, v(0, 0, 0, -2.2, 1.2, .8)), (1.45, np.zeros(6)), (2.30, np.zeros(6))])
    k.c = spring(look, 2.6, .7) + c + hit(t, .43, v(0, 0, .001, .5, .6, .2), 5, 7) + hit(t, rel + .025, v(0, 0, .0004, -.5, .5, .15), 9, 10)
    k.bolt = TRAVEL * keys(t, [(0, 0), (.78, 0), (.955, 1), (rel, 1), (rel + .030, 0), (2.3, 0)])[:, 0]
    k.ham = keys(t, [(0, 1), (.80, 1), (.90, 0), (2.3, 0)])[:, 0]                  # carried with the hammer down
    k.left = [(0, 'cam', (-.30, .20, -.62), 0), (.40, 'cam', (-.17, .36, -.58), 0), (grab, 'bolt', RACK, .5), (rel, 'bolt', RACK, 0), (rel + .08, 'gun', RACK + mm(-16, -62, -10), 0), (1.44, 'gun', A.FORE, 1), (2.30, 'gun', A.FORE, 0)]
    k.events = dict(cloth=.06, grab=grab, slide_back=.82, slide_forward=rel + .02, shoulder=1.42)
    return k


def reload(empty=False):
    """thumb the button, the old magazine drops free; a fresh one comes up from the belt, palm drives it home"""
    dur = 2.65 if empty else 2.35
    k = Clip('ReloadEmpty' if empty else 'Reload', dur)
    t = k.t
    H, T = A.HIP, A.TILT
    B = T + v(-.004, 0, .008, 3, 5, 3)
    ks = [(0, H), (.05, H + v(0, 0, -.003, -1, 1, 0)), (.30, T), (.38, T + v(0, 0, .010, 4, -3, 0)), (.60, B), (.95, B + v(.002, .002, .002, 0, 2, 1)), (1.18, T), (1.36, T + v(0, 0, -.003, -1, 0, 0))]
    ks += [(1.60, T + v(.002, .006, -.012, -7, -8, -4)), (1.70, T + v(.002, .006, -.016, -8, -10, -5)), (2.06, H), (dur, H)] if empty else [(1.48, T), (1.86, H), (dur, H)]
    g, c = human(t, 1.25, 2.1, 181)
    one = keys(t, [(0, .8), (.3, 1.4), (1.3, 1.4), (dur - .5, .9), (dur, .8)])
    k.g = spring(keys(t, ks), 4.2, .54, .4) + g * one * mj(t / .15)[:, None]
    rel, touch, seat = .335, 1.165, 1.375
    D = lambda x, y, z, p=0, r=0, w=0: np.array([x * .001, y * .001, z * .001, p, r, w])
    lean = .18
    fall = np.maximum(t - rel - .015, 0)
    dz = -(0.5 * 9.81 * fall ** 2 * 1000 * .82 + 260 * fall)
    old = np.stack([-.16 * np.maximum(-dz - 118, 0), dz * lean * np.minimum(1, 118 / np.maximum(-dz, 1)), dz, np.maximum(-dz - 118, 0) * .10, np.maximum(-dz - 118, 0) * .05, 0 * t], -1) * [.001, .001, .001, 1, 1, 1]
    new = keys(t, [(0, D(-150, -130, -560, -24, 22, 10)), (.86, D(-150, -130, -560, -24, 22, 10)), (1.02, D(-60, -62, -250, -12, 13, 6)), (1.11, D(-13, -26, -138, -5, 5, 2)), (touch, D(-2, -19.5, -116, 2, -2, -1)), (1.215, D(0, -17.6, -98, 0, 0, 0)), (1.32, D(0, -2.9, -16)), (1.345, D(0, -2.2, -12)), (seat, D(0, 0, 0)), (dur, D(0, 0, 0))])
    sw = (t < .80)[:, None]                                   # both are far below the picture when they swap
    k.mag = np.where(sw, old, new)
    free = ((t > .9) & (t < 1.15)).astype(float)
    from scipy.ndimage import gaussian_filter1d as gf
    k.mag += A.drift(t, [.0012, .0010, .0010, .9, 1.2, .8], ((1.5, 4, .5), (7, 11, .2)), 191) * gf(free, 3)[:, None]
    k.g += hit(t, .28, v(0, 0, .003, 1.4, 1.4, .5), 4.5, 7) + hit(t, rel, v(.0006, 0, .0006, .5, -.9, -.4), 9, 12) + hit(t, rel + .10, v(0, 0, .0022, 1.1, -.6, .2), 5, 8)
    k.g += hit(t, touch, v(-.001, .0006, .0014, .8, -1.2, -.7), 9, 12) + hit(t, seat - .008, v(-.0006, .001, .0105, 3.8, -1.9, .6), 6.8, 8.5)
    k.left = [(0, 'gun', A.FORE, 0), (.10, 'gun', A.FORE, 0), (.60, 'cam', (-.20, .36, -.55), .5), (.80, 'mag', A.MAGP, 0), (seat, 'mag', A.MAGP, 0), (seat + .05, 'mag', A.MAGP, 0)]
    look = keys(t, [(0, np.zeros(6)), (.32, v(0, 0, 0, -2.0, 1.8, 1.0)), (.75, v(0, 0, 0, -2.6, 1.2, .8)), (1.12, v(0, 0, 0, -4.2, 1.8, 1.5)), (1.42, v(0, 0, 0, -2.6, 1.0, .8)), (dur - .55, v(0, 0, 0, -.3, -.2, 0)), (dur, np.zeros(6))])
    k.c = spring(look, 2.4, .72) + c * mj(t / .15)[:, None] + hit(t, seat, v(0, 0, .0010, .9, -.5, .15), 7.5, 9)
    k.events = dict(mag_release=rel, mag_out=rel + .02, mag_touch=touch, mag_seat=seat - .028)
    if empty:
        cl = 1.62                                              # the right thumb drops the slide while the left hand comes back to the grip
        k.left += [(1.86, 'gun', A.FORE, .8), (dur, 'gun', A.FORE, 0)]
        k.bolt = TRAVEL * np.interp(t, [0, cl, cl + .032, dur], [1, 1, 0, 0])
        k.catch = np.interp(t, [0, cl - .02, cl + .015, dur], [1, 1, 0, 0])
        k.g += hit(t, cl, v(.002, .001, -.001, -.8, -1.8, -1.0), 9, 11) + hit(t, cl + .03, v(0, .007, .001, -3.4, .9, .3), 8, 9) + hit(t, 1.86, v(.002, 0, .001, .7, -1.4, -.7), 7, 10)
        k.c += hit(t, cl + .03, v(0, 0, .0004, -.45, -.4, -.2), 8.5, 10)
        k.events['slide_forward'] = cl
    else:
        k.left += [(1.80, 'gun', A.FORE, .8), (dur, 'gun', A.FORE, 0)]
        k.g += hit(t, 1.80, v(.002, 0, .001, .7, -1.4, -.7), 7, 10)
    k.rel = np.interp(t, [0, rel - .04, rel, rel + .12, rel + .18, dur], [0, 0, 1, 1, 0, 0])
    return k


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
