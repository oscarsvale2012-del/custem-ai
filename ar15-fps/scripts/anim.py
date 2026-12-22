"""All first-person motion, computed frame by frame. Camera space: eye at the origin, +y forward, +z up, metres.
Every action returns, per frame, the gun pose, the head/camera motion, where the left hand is, and the moving parts.
Layers: posed keys -> weight and overshoot (springs) -> hits (damped shocks) -> breathing, sway and muscle tremor."""
import math, numpy as np
import r6arms
from sight import AXIS_Z

FG_, FORE_TILT = (0, 214, -45.5), 11                     # hinge of the folding grip, as in rifle.py
MM = .001

FPS = 60
PIV = np.array([0, -150, -40.]) * .001                    # the gun turns about the right hand
SEAT = np.zeros(6)
#              x      y      z      pitch  roll   yaw     (position of the pivot; pitch up +, roll top-to-right +, yaw to the left +)
HIP = np.array([.094, .305, -.134, 1.0, -2.5, 3.8])
ADS = np.array([0, .066, -(AXIS_Z + 40) * .001, 0, 0, 0])
RUN = np.array([.086, .325, -.146, -2.5, 9.0, 14.0])
SPRINT = np.array([.085, .315, -.158, 10.0, 24.0, 44.0])
TILT = np.array([.112, .345, -.070, 13.0, 31.0, 23.0])      # rifle lifted by one hand, magazine well turned to the left hand
STOW = np.array([.260, .110, -.520, 62.0, 30.0, 26.0])

FORE = np.array([0, 238, -120.]) * .001                   # points the left hand holds, in gun space
MAGP = np.array([-3, -30, -168.]) * .001
CATCH = np.array([-30, -78, -26.]) * .001
R_HAND = np.array([15, -186, -114.]) * .001
SHO_R, SHO_L = np.array([.215, .02, -.42]), np.array([-.105, .50, -.860])
REF_R, REF_L = np.array([.105, .30, -.195]), np.array([.045, .69, -.225])       # where the hands are at rest


TRIGGER = (np.array([0, -112, -46]) * .001, -9.0)
REL_X = -.0032
CATCH_AT = np.array([-17, -77, -29]) * .001
LENS = (20.0, 33.0)                                      # hip / aiming on a 36 mm sensor: about 84 and 57 degrees wide


# ------------------------------------------------------------------ small maths
def R3(p, r, y):
    """pitch about x, roll about y (forward), yaw about z; degrees"""
    p, r, y = np.radians([p, r, y])
    cx, sx, cy, sy, cz, sz = math.cos(p), math.sin(p), math.cos(r), math.sin(r), math.cos(y), math.sin(y)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Z @ X @ Y


def M4(R=np.eye(3), t=(0, 0, 0)):
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = R, t
    return m


def gun_matrix(g):
    return M4(R3(*g[3:]), g[:3]) @ M4(t=-PIV)


def mj(x):
    x = np.clip(x, 0, 1)
    return x * x * x * (10 - 15 * x + 6 * x * x)


def keys(t, ks):
    """monotone cubic through [(time, value-vector)]; flat at repeated values, no wobble between keys"""
    from scipy.interpolate import PchipInterpolator
    T = np.array([k[0] for k in ks], float)
    V = np.array([np.atleast_1d(k[1]) for k in ks], float)
    return PchipInterpolator(T, V, axis=0)(np.clip(t, T[0], T[-1]))


def spring(x, f=3.2, z=.55, r=.0):
    """second-order follow: gives the pose mass, so it lags, overshoots and settles"""
    k1, k2, k3 = z / (math.pi * f), 1 / (2 * math.pi * f) ** 2, r * z / (2 * math.pi * f)
    y, v, out, px = x[0].copy(), np.zeros_like(x[0]), [], x[0]
    sub = 4
    h = 1 / FPS / sub
    for q in x:
        for s in range(sub):
            c = px + (q - px) * (s + 1) / sub
            dx = (q - px) * FPS
            y = y + h * v
            v = v + h * (c + k3 * dx - y - k1 * v) / k2
        px = q
        out.append(y.copy())
    return np.array(out)


def hit(t, t0, amp, f=7.0, d=9.0, rise=.012):
    """damped shock starting at t0"""
    s = np.maximum(t - t0, 0)
    return (np.sin(2 * math.pi * f * s) * np.exp(-d * s) * (1 - np.exp(-s / rise)))[:, None] * np.asarray(amp, float)


def drift(t, amps, bands, seed, loop=None):
    """slow organic wander: a few sines per channel; on loops every one fits a whole number of times"""
    rng = np.random.default_rng(seed)
    out = np.zeros((len(t), len(amps)))
    for c, a in enumerate(amps):
        for lo, hi, w in bands:
            for _ in range(3):
                f = rng.uniform(lo, hi)
                if loop:
                    f = max(1, round(f * loop)) / loop
                out[:, c] += a * w * rng.uniform(.6, 1) * np.sin(2 * math.pi * (f * t + rng.uniform()))
    return out


BREATH, SWAY, TREM = (.0, .0), ((.12, .5, .42), (.5, 1.1, .16)), ((7.5, 11.5, .4),)


def human(t, s=1.0, trem=1.0, seed=1, loop=None):
    """breathing + sway + tremor for the gun (6 channels) and the head (6 channels)"""
    f = .27 if not loop else max(1, round(.27 * loop)) / loop
    b = np.sin(2 * math.pi * f * t) + .25 * np.sin(4 * math.pi * f * t + .8)
    g = np.outer(b, [.0004, .0007, .0021, .30, .10, .06]) * s
    g += drift(t, np.array([.0021, .0012, .0017, .34, .50, .42]) * s, SWAY, seed, loop)
    g += drift(t, np.array([.00016, .0001, .00016, .045, .06, .045]) * trem, TREM, seed + 1, loop)
    c = np.outer(b, [0, 0, .0010, -.16, .03, .02]) * s
    c += drift(t, np.array([.0012, .0008, .0010, .22, .26, .26]) * s, SWAY, seed + 2, loop)
    c += drift(t, np.array([0, 0, 0, .018, .02, .018]) * trem, TREM, seed + 3, loop)
    return g, c


def steps(t, f, gun, cam, sharp=.35):
    """two footfalls per cycle; the drop after each footfall is quicker than the rise"""
    p = 2 * math.pi * f * t
    side_, up = np.sin(p + .25 * np.sin(p)), np.cos(2 * p + .55 * np.sin(2 * p)) + sharp * np.cos(4 * p + .7)
    fwd, tw = np.sin(2 * p + 1.1), np.sin(p - .9)
    B = np.stack([side_, fwd, up, np.sin(2 * p + .5), np.sin(p - .5), tw], -1)
    H = np.stack([np.sin(p + .5), 0 * p, np.cos(2 * p + .5 * np.sin(2 * p) - .5) + sharp * np.cos(4 * p + .2), np.sin(2 * p + 1.4), np.sin(p + .2), np.sin(p - .3)], -1)
    return B * gun, H * cam


# ------------------------------------------------------------------ actions
class Clip:
    def __init__(s, name, dur, loop=False):
        s.name, s.dur, s.loop = name, dur, loop
        s.n = int(round(dur * FPS)) + 1
        s.t = np.arange(s.n) / FPS
        s.g = np.tile(HIP, (s.n, 1))
        s.c = np.zeros((s.n, 6))
        s.left = None                          # [(time, space, point, arc)]
        s.sh_l = None                          # moving shoulder for the left arm
        s.mag = np.zeros((s.n, 6))             # magazine offset from seated, gun space (m, deg)
        s.fold = np.zeros(s.n)                 # 1 = folding grip closed
        s.bolt = np.zeros(s.n)                 # metres back
        s.trig = np.zeros(s.n)
        s.rel = np.zeros(s.n)                  # magazine-release press
        s.catch = np.zeros(s.n)
        s.events = {}
        s.ads = np.zeros(s.n)                  # 0..1, drives depth of field
        s.lfree, s.lcam = np.zeros(s.n), np.tile([-.22, .40, -.30], (s.n, 1))      # left hand off the gun, swinging freely in camera space
        if 'Hammer' in MOVING:
            s.ham = np.zeros(s.n)


def loop_clip(name, dur, pose, s=1, trem=1, f=None, gun=None, cam=None, seed=1, wob=0):
    k = Clip(name, dur, True)
    g, c = human(k.t, s, trem, seed, dur)
    k.g = pose + g
    k.c = c
    if f:
        a, b = steps(k.t, f, np.array(gun), np.array(cam))
        w = 1 + .16 * np.sin(2 * math.pi * k.t / dur + 1)[:, None]              # no two strides alike
        k.g += a * w
        k.c += b * w
        for i in range(int(round(dur * f * 2))):                                # each footfall jolts the rifle
            t0 = (i + .62) / (2 * f)
            for sh in (-dur, 0, dur):
                k.g += hit(k.t, t0 + sh, np.array([.0012, .001, -.0028, -.55, .5 * (-1) ** i, .25 * (-1) ** i]) * wob, 8.5, 11)
                k.c += hit(k.t, t0 + sh, np.array([0, 0, -.0012, .16, .10 * (-1) ** i, .05]) * wob, 9, 12)
    k.g[-1], k.c[-1] = k.g[0], k.c[0]
    return k


def idle():
    return loop_clip('Idle', 8.0, HIP, 1.0, 1.0, seed=3)


def walk():
    f = .92
    return loop_clip('Walk', 4 / f, HIP + [0, 0, -.004, -.6, 1, .6], .8, 1, f, (.0052, .0022, .0046, .45, 1.0, .75), (.004, 0, .0060, .22, .32, .26), 11, .35)


def run():
    f = 1.36
    return loop_clip('Run', 4 / f, RUN, 1.0, 1.4, f, (.0150, .0060, .0125, 1.7, 3.4, 2.5), (.010, 0, .0160, .62, .85, .60), 21, 1.0)


def sprint():
    f = 1.62
    return loop_clip('Sprint', 4 / f, SPRINT, 1.2, 1.8, f, (.0270, .0110, .0190, 3.0, 6.2, 4.8), (.015, 0, .0250, 1.05, 1.55, 1.05), 31, 1.5)


def aim_idle():
    k = loop_clip('AimIdle', 8.0, ADS, .34, .8, seed=41)
    k.g[:, :3] = ADS[:3] + (k.g[:, :3] - ADS[:3]) * .5
    k.ads[:] = 1
    return k


def aim_in():
    k = Clip('AimIn', .62)
    t = k.t
    mid = HIP * .45 + ADS * .55 + [.004, .012, .006, 1.6, -5.5, .8]
    tgt = keys(t, [(0, HIP), (.05, HIP + [0, -.002, -.004, -.5, -.6, 0]), (.17, mid), (.29, ADS), (.62, ADS)])
    g, c = human(t, .5, 1, 51)
    fade = mj((t - .3) / .3)[:, None]
    k.g = spring(tgt, 6.4, .62, .3) + g * (1 - fade * .5) * mj(t / .1)[:, None] + hit(t, .27, [.0004, -.0022, .0016, .55, .9, -.35], 6.5, 11)
    k.c = c * mj(t / .1)[:, None] + hit(t, .03, [0, 0, 0, -.35, .9, .3], 2.6, 6)
    k.ads = mj((t - .08) / .26)
    return k


def aim_out():
    k = Clip('AimOut', .60)
    t = k.t
    mid = HIP * .5 + ADS * .5 + [.002, -.006, -.006, -1.4, 4.0, -.6]
    tgt = keys(t, [(0, ADS), (.15, mid), (.28, HIP), (.60, HIP)])
    g, c = human(t, .8, 1, 61)
    k.g = spring(tgt, 5.4, .58, .3) + g * mj(t / .15)[:, None] + hit(t, .26, [.0008, 0, -.0030, -.7, -.8, .4], 5, 9)
    k.c = c * mj(t / .1)[:, None] + hit(t, .05, [0, 0, 0, .3, -.7, -.25], 2.6, 6)
    k.ads = 1 - mj(t / .22)
    return k


def gam(t, tau):
    """smooth push: 0 -> 1 at t = tau -> 0"""
    x = np.maximum(t, 0) / tau
    return (x * np.exp(1 - x))[:, None]


FIRE = .52                                                # one shot from bang to rest


def shot_delta(t, aim):
    """recoil of one round, starting at t = 0: what it adds to the gun and to the head.
    Straight back into the shoulder first, then the muzzle rises, dips a little under and settles. Shots simply add up."""
    s, h = (.60, .80) if aim else (1.0, 1.0)
    g = gam(t, .024) * np.array([.0006, -.034, .0010, .5, -.6, .1]) * s + gam(t, .056) * np.array([.0008, -.008, .0052, 3.3, -1.6, .75]) * s
    g += hit(t, 0, np.array([.0005, 0, -.0014, .30, 2.1, .45]) * s, 12.5, 13) + hit(t, .125, np.array([0, .0030, -.0022, -1.1, .7, -.35]) * s, 2.7, 7.5, .03)
    c = gam(t, .046) * np.array([0, -.0030, .0006, 1.05, .30, -.18]) * h + hit(t, 0, np.array([.0002, 0, .0004, .22, .75, .26]) * h, 14, 14) + hit(t, .12, np.array([0, 0, -.0005, -.32, -.15, .08]) * h, 2.8, 7, .03)
    w = (1 - mj((t - FIRE * .62) / (FIRE * .38)))[:, None] * (t >= 0)[:, None]
    return g * w, c * w


def cycle(t):
    """bolt travel and trigger for one round"""
    b = .064 * np.interp(t, [0, .010, .036, .050, .088, 1], [0, .10, 1, 1, 0, 0])
    return b * (t >= 0), np.interp(t, [-.03, 0, .09, .17], [0, 1, 1, 0])


CLIMB = (.34, .10)


def view_climb(t, up=.34, side=0.0):
    """how far one round pushes the aim itself up; most of it comes back"""
    x = np.maximum(t, 0)
    e = (1 - np.exp(-x / .045)) * np.exp(-x / .55)
    return np.stack([0 * t, 0 * t, 0 * t, up * e, 0 * t, side * e], -1)


def fire(aim=False):
    k = Clip('AimFire' if aim else 'Fire', FIRE)
    base = LIB['AimIdle' if aim else 'Idle']
    g, c = shot_delta(k.t, aim)
    k.g, k.c = base.g[0] + g, base.c[0] + c
    r = cycle(k.t)
    k.bolt, k.trig = r[:2]
    if len(r) > 2:
        k.ham = r[2]
    k.ads[:] = aim
    k.events = dict(shot=0.0)
    return k


def equip():
    """pull-out: one hand swings it up from the hip, the left hand flips the folding grip down, both pull it into the shoulder"""
    k = Clip('Equip', 2.35)
    t = k.t
    up = np.array([.108, .315, -.080, 21.0, -15.0, 11.0])
    present = np.array([.084, .335, -.165, -2.5, 13.0, 9.0])
    tgt = keys(t, [(0, STOW), (.06, STOW), (.24, STOW * .55 + up * .45 + [.015, 0, .02, 6, -10, 5]), (.40, up), (.52, up + [-.004, .006, -.004, -4, 5, 0]), (.76, present), (1.10, present + [0, .004, .002, 1, 2, .5]),
                   (1.22, present + [0, .012, .004, 1.5, 0, 0]), (1.38, HIP + [0, -.010, -.004, -.8, 1, 0]), (1.60, HIP), (2.35, HIP)])
    g, c = human(t, 1.0, 2.0, 71)
    ramp = mj(t / .3)[:, None]
    k.g = spring(tgt, 4.4, .50, .55) + g * ramp
    snap, grab, pull = .985, 1.12, 1.36
    k.g += hit(t, .40, [.002, -.003, .005, 1.9, -2.6, 1.2], 4.6, 6.5)
    k.g += hit(t, .80, [-.002, 0, -.003, -.8, 1.6, .6], 7, 10)
    k.g += hit(t, snap, [.001, .002, -.005, -1.8, 2.3, -.9], 8.5, 10)
    k.g += hit(t, grab, [0, .002, .002, .6, -1.5, .5], 9, 12)
    k.g += hit(t, pull, [.001, -.007, .003, 1.4, 1.5, -.7], 6.0, 8)
    k.g += hit(t, 1.62, [0, 0, -.0022, -.5, .8, .3], 3.4, 5)
    look = keys(t, [(0, [0, 0, 0, 0, 0, 0]), (.30, [0, 0, 0, -2.2, 1.6, -2.8]), (.80, [0, 0, 0, -1.8, .6, -1.0]), (1.15, [0, 0, 0, -1.0, -.6, .6]), (1.55, np.zeros(6)), (2.35, np.zeros(6))])
    k.c = spring(look, 2.6, .7) + c + hit(t, .40, [0, 0, .001, .5, .7, .2], 5, 7) + hit(t, snap, [0, 0, 0, -.35, .4, .1], 9, 11) + hit(t, pull, [0, .001, 0, .45, -.45, .15], 7, 8)
    k.fold = 1 - keys(t, [(0, 0), (.86, 0), (.93, .28), (.985, 1), (2.35, 1)])[:, 0]
    k.fold = np.clip(k.fold + hit(t, snap, [.07], 11, 14)[:, 0], 0, 1.05)
    k.left = [(0, 'cam', (-.32, .20, -.62), 0), (.42, 'cam', (-.21, .38, -.72), 0), (.80, 'fold', (0, .004, -.088), .4), (.985, 'fold', (0, .012, -.080), 0), (1.12, 'gun', FORE, 0), (2.35, 'gun', FORE, 0)]
    k.events = dict(cloth=.05, grip_snap=snap, grab=grab, shoulder=pull)
    return k


def reload(empty=False):
    """the right hand lifts and tilts the rifle alone; the left hand strips the magazine, brings a fresh one up, feels for the well, seats it and gives it a slap"""
    dur = 3.55 if empty else 3.05
    k = Clip('ReloadEmpty' if empty else 'Reload', dur)
    t = k.t
    A, B = TILT, TILT + [-.004, .004, .010, 2.0, 4.0, 1.5]
    ks = [(0, HIP), (.07, HIP + [0, 0, -.004, -.8, 1.5, 0]), (.38, A), (.60, A), (.70, A + [0, 0, -.004, -1.5, 1, 0]), (.86, B + [0, 0, .006, 2.2, 2, 0]), (1.10, B), (1.42, A + [0, .002, .004, 1, 3, 1]), (1.66, A + [0, 0, .002, .4, 1, .6]),
          (1.86, A + [0, 0, -.002, -.6, 0, 0]), (2.02, A + [0, 0, -.004, -1.0, -1, 0])]
    if empty:
        ks += [(2.20, A + [0, 0, 0, 0, -8, -1]), (2.36, A + [.002, 0, 0, 0, -12, -2]), (2.52, A + [.004, 0, -.004, -.6, -10, -1.5]), (2.92, HIP), (dur, HIP)]
    else:
        ks += [(2.16, A + [0, 0, .002, .6, 0, 0]), (2.50, HIP), (dur, HIP)]
    g, c = human(t, 1.25, 2.1, 81)                                    # one-handed: more sway and shake
    one = (keys(t, [(0, .8), (.35, 1.45), (1.6, 1.45), (dur - .5, .9), (dur, .8)]))
    k.g = spring(keys(t, ks), 3.9, .52, .4) + g * one * mj(t / .15)[:, None] * mj((dur - t) / .001 + 1)[:, None]
    # magazine relative to the well: straight out, away and down; back up, a miss of a few millimetres, then home
    D = lambda x, y, z, p=0, r=0, w=0: np.array([x * .001, y * .001, z * .001, p, r, w])
    k.mag = keys(t, [(0, D(0, 0, 0)), (.660, D(0, 0, 0)), (.715, D(0, 0, -14)), (.775, D(0, -2, -62)), (.830, D(-4, -10, -112, -4, 4)), (.93, D(-50, -46, -235, -12, 16, 6)), (1.06, D(-135, -95, -430, -20, 28, 12)), (1.15, D(-150, -110, -500, -20, 28, 12)),
                     (1.24, D(-140, -96, -455, -16, 24, 10)), (1.42, D(-46, -34, -196, -9, 13, 5)), (1.545, D(-9, -9, -96, -6, 5, 2)), (1.605, D(-3, 5, -77, 4, -2, -1)), (1.665, D(1, -1.5, -72, -2, 1, 0)), (1.725, D(0, 0, -60, 0, 0, 0)), (1.81, D(0, 0, -13)), (1.855, D(0, 0, -11)), (1.905, D(0, 0, 0)), (dur, D(0, 0, 0))])
    free = ((t > .85) & (t < 1.6)).astype(float)
    from scipy.ndimage import gaussian_filter1d as gf
    k.mag += drift(t, [.0014, .0012, .0012, 1.0, 1.4, 1.0], ((1.5, 4, .5), (7, 11, .2)), 91) * gf(free, 5)[:, None]
    rel, out, touch, seat, slap = .635, .80, 1.60, 1.905, 2.085
    k.g += hit(t, .37, [0, 0, .003, 1.2, 1.6, .5], 4, 6)
    k.g += hit(t, .585, [-.002, .001, -.002, -.7, 1.4, .9], 8, 11)                # hand closes on the magazine
    k.g += hit(t, .70, [0, 0, -.003, -1.3, .6, 0], 7, 9)                          # tug
    k.g += hit(t, out, [0, 0, .0045, 1.7, -1.4, .4], 5.0, 6.5)                    # weight comes off
    k.g += hit(t, touch, [-.0012, .0008, .0016, .7, -1.1, -.7], 9, 12)
    k.g += hit(t, touch + .07, [.001, -.0006, .001, .4, .9, .5], 10, 12)
    k.g += hit(t, seat, [-.0008, .001, .0075, 2.7, -1.8, .5], 7.0, 8.5)
    k.g += hit(t, slap, [0, 0, .0048, 1.8, 1.5, -.4], 8.0, 10)
    end = 2.52 if empty else 2.40
    k.left = [(0, 'gun', FORE, 0), (.10, 'gun', FORE, 0), (.44, 'mag', MAGP + [-.034, -.012, -.030], 1), (.585, 'mag', MAGP, 0), (1.905, 'mag', MAGP, 0), (1.955, 'mag', MAGP, 0), (2.03, 'gun', MAGP + [.002, -.004, -.075], 0), (2.085, 'gun', MAGP + [0, 0, -.044], 0)]
    if empty:
        cl = 2.40
        k.left += [(2.26, 'gun', CATCH + [-.070, -.030, -.060], 1), (cl, 'gun', CATCH + [-.022, 0, -.004], 0), (2.45, 'gun', CATCH + [-.026, 0, -.004], 0), (2.80, 'gun', FORE, 1), (dur, 'gun', FORE, 0)]
        k.bolt = .066 * np.interp(t, [0, cl, cl + .035, dur], [1, 1, 0, 0])
        k.catch = np.interp(t, [0, cl - .02, cl + .02, dur], [1, 1, 0, 0])
        k.g += hit(t, cl, [.004, .002, 0, -.8, -2.6, -1.8], 8, 10) + hit(t, cl + .035, [0, .005, 0, -1.2, .8, 0], 10, 11)
        k.g += hit(t, 2.80, [0, .002, .002, .7, -1.2, .4], 8, 11)
        k.events = dict(mag_release=rel, mag_out=out, mag_touch=touch, mag_seat=seat, slap=slap, bolt_release=cl)
    else:
        k.left += [(2.14, 'gun', MAGP + [-.004, .004, -.060], 0), (2.44, 'gun', FORE, 1), (dur, 'gun', FORE, 0)]
        k.g += hit(t, 2.44, [0, .002, .002, .8, -1.4, .5], 8, 11)
        k.events = dict(mag_release=rel, mag_out=out, mag_touch=touch, mag_seat=seat, slap=slap)
    k.rel = np.interp(t, [0, .60, .635, .74, .80, dur], [0, 0, 1, 1, 0, 0])
    k.trig[:] = 0
    look = keys(t, [(0, np.zeros(6)), (.40, [0, 0, 0, -2.4, 2.2, .8]), (.75, [0, 0, 0, -3.6, 1.8, 1.6]), (1.10, [0, 0, 0, -2.0, .6, .4]), (1.50, [0, 0, 0, -4.4, 2.0, 1.6]), (1.92, [0, 0, 0, -3.2, 1.4, 1.0]), (end - .22, [0, 0, 0, -.2, -.3, 0]), (dur, np.zeros(6))])
    k.c = spring(look, 2.2, .72) + c * mj(t / .15)[:, None] + hit(t, out, [0, 0, 0, .25, -.35, .1], 6, 8) + hit(t, seat, [0, 0, .0010, .75, -.5, .15], 7.5, 9) + hit(t, slap, [0, 0, .0006, .5, .4, -.1], 8.5, 10)
    if empty:
        k.c += hit(t, 2.40, [0, 0, 0, -.2, -.6, -.35], 8.5, 10)
    return k


def finish(k):
    """actions that hand over to Idle or AimIdle start and end exactly on its first frame"""
    if k.loop or k.name.endswith('Fire'):
        return k
    I = {False: LIB['Idle'], True: LIB['AimIdle']}
    a, b = {'AimIn': (False, True), 'AimOut': (True, False), 'Equip': (None, False)}.get(k.name, (False, False))
    t = k.t
    if a is not None:
        w = (1 - mj(t / .12))[:, None]
        k.g += (I[a].g[0] - k.g[0]) * w
        k.c += (I[a].c[0] - k.c[0]) * w
    w = mj((t - (k.dur - .22)) / .22)[:, None]
    k.g = k.g * (1 - w) + I[b].g[0] * w
    k.c = k.c * (1 - w) + I[b].c[0] * w
    return k


LIB = {}


def library():
    LIB.clear()
    for f in (idle, aim_idle, walk, run, sprint):
        k = f()
        LIB[k.name] = k
    for k in (equip(), aim_in(), aim_out(), fire(), fire(True), reload(), reload(True)):
        LIB[k.name] = finish(k)
    return LIB


# ------------------------------------------------------------------ poses -> bone matrices
FOLD_DEG = -(90 + FORE_TILT)
FG = np.array(FG_) * .001


MOVING = ('Mag', 'Bolt', 'Charge', 'Trigger', 'Selector', 'MagRelease', 'BoltCatch', 'DustCover', 'Foregrip')      # parts that ride on the gun


def catch_matrix(c):
    return about(CATCH_AT, R3(0, -7 * c, 0))


def about(p, R):
    return M4(t=p) @ M4(R) @ M4(t=-np.asarray(p))


def fold_matrix(f):
    return about(FG, R3(FOLD_DEG * f, 0, 0))


def left_point(k, i, G):
    t = k.t[i]
    Mg = G @ mag_matrix(k.mag[i])
    sp = {'gun': G, 'bolt': G @ M4(t=(0, -k.bolt[i], 0)), 'mag': Mg, 'cam': np.eye(4)}
    if 'Foregrip' in MOVING:
        sp['fold'] = G @ fold_matrix(k.fold[i]) @ M4(t=FG)
    P = lambda q: (sp[q[1]] @ np.r_[q[2], 1])[:3]
    L = k.left or [(0, 'gun', FORE, 0)]
    if t <= L[0][0]:
        return P(L[0])
    for a, b in zip(L, L[1:]):
        if t <= b[0]:
            u = mj((t - a[0]) / (b[0] - a[0]))
            pa, pb = P(a), P(b)
            arc = np.array([-.35, -.10, -.55]) * np.linalg.norm(pb - pa) * .30 * b[3] * math.sin(math.pi * u)      # hands travel in arcs
            return pa + (pb - pa) * u + arc
    return P(L[-1])


MC = np.array([0, -45, -80.]) * .001


def mag_matrix(m):
    return M4(t=m[:3]) @ about(MC, R3(m[3], m[4], m[5]))


# joints for the armature
PIVOT = {'CameraBone': (0, 0, 0), 'Gun': PIV, 'Right Arm': (0, r6arms.L * .00025, 0), 'Left Arm': (0, r6arms.L * .00025, 0), 'Mag': MC, 'Bolt': (0, -.09, 0), 'Charge': (0, -.185, .019), 'Trigger': (0, -.112, -.046),
         'Selector': (0, -.1475, -.0366), 'MagRelease': (0, -.084, -.040), 'BoltCatch': (-.017, -.077, -.029), 'DustCover': (.0174, -.052, -.0086), 'Foregrip': FG}
PREFIX, FLASH_PART, PORT, CASE = 'AR15_', 'AR15_Suppressor', (.018, -.052, -.008), (1.0, 1.0)      # case size against 5.56
FLASH, JETS = 1.0, [((0, 0, 0), (0, 1, 0), 1.0)]          # brightness of the shot; tongues of fire: position from the muzzle, direction, size
WEAPON, AIM_DIR = 'AR15', (0, 1, 0)                   # the line of sight in gun space
FOCUS = (14.0, 14.0)                                    # metres, from the hip and aiming


def arm(hand_pt, shoulder, up, reach=.36):
    """rigid R6 arm: the block points from the shoulder to the hand; its end wraps the thing it holds"""
    y = hand_pt - shoulder
    y /= np.linalg.norm(y)
    z = up - (up @ y) * y
    z /= np.linalg.norm(z)
    R = np.c_[np.cross(y, z), y, z]
    return M4(R, hand_pt - y * (r6arms.L - r6arms.W * reach) * .001)


def smooth_left(k, Gs):
    P = np.array([left_point(k, i, Gs[i]) for i in range(k.n)])
    return P * (1 - k.lfree[:, None]) + k.lcam * k.lfree[:, None]


def solve(k):
    """bone name -> (n, 4, 4) in camera-neutral space (the head bone carries the camera shake)"""
    n = k.n
    out = {b: np.tile(np.eye(4), (n, 1, 1)) for b in ('CameraBone', 'Gun', 'Right Arm', 'Left Arm') + MOVING}
    G = np.array([gun_matrix(g) for g in k.g])
    LP = smooth_left(k, G)
    lag = np.array([.0, .0, .0])
    for i in range(n):
        g = G[i]
        out['Gun'][i] = g
        out['CameraBone'][i] = M4(R3(*k.c[i, 3:]), k.c[i, :3])
        out['Mag'][i] = g @ mag_matrix(k.mag[i])
        out['Bolt'][i] = g @ M4(t=(0, -k.bolt[i], 0))
        out['Trigger'][i] = g @ about(TRIGGER[0], R3(TRIGGER[1] * k.trig[i], 0, 0))
        out['MagRelease'][i] = g @ M4(t=(REL_X * k.rel[i], 0, 0))
        out['BoltCatch'][i] = g @ catch_matrix(k.catch[i])
        for b in ('Charge', 'Selector', 'DustCover'):
            if b in out:
                out[b][i] = g
        if 'Foregrip' in out:
            out['Foregrip'][i] = g @ fold_matrix(k.fold[i])
        if hasattr(k, 'ham'):
            out['Hammer'][i] = g @ about(HAMMER_AT, R3(-HAMMER_DEG * k.ham[i], 0, 0))
        gr = g[:3, :3]
        rp = (g @ np.r_[R_HAND, 1])[:3]
        shr = SHO_R + (rp - REF_R) * .55                       # the shoulder gives a little
        out['Right Arm'][i] = arm(rp, shr, gr @ np.array([.55, -.10, .80]))
    # left arm: steepen it just enough, and smoothly, that its shoulder end never peeks into the frame
    def left(i, w):
        lp = LP[i] - np.array([0, 0, .085]) * max(0, w - 1)                          # still showing: hold it a little lower
        w = min(w, 1)
        a = SHO_L + (lp - REF_L) * np.array([.50, .62, .62]) - lp
        a /= np.linalg.norm(a)
        q = lp / np.linalg.norm(lp)
        b = np.array([0, 0, -1.0]) - (np.array([0, 0, -1.0]) @ q) * q               # straight down across the line of sight
        d = a * (1 - w) + b / np.linalg.norm(b) * w
        return arm(lp, lp + d, np.array([-.45, -.35, .80]) * .75 + G[i][:3, :3] @ np.array([-.45, -.2, .8]) * .25)

    def shows(i, w):
        lens = LENS[0] + (LENS[1] - LENS[0]) * k.ads[i]
        X = np.linalg.inv(out['CameraBone'][i]) @ left(i, w)
        h = r6arms.W * .0005
        for cx in (-h, h):
            for cz in (-h, h):
                p = X @ np.array([cx, 0, cz, 1])
                if p[1] > .01 and abs(p[0]) < p[1] * 18 / lens and abs(p[2]) < p[1] * (10.125 / lens + .012):
                    return True
        return False
    from scipy.ndimage import maximum_filter1d, gaussian_filter1d
    need = np.array([next((w for w in np.arange(0, 3.01, .1) if not shows(i, w)), 3.0) for i in range(n)])
    md = 'wrap' if k.loop else 'nearest'
    need = gaussian_filter1d(maximum_filter1d(need, 17, mode=md), 5, mode=md)
    for i in range(n):
        out['Left Arm'][i] = left(i, need[i])
    if k.loop:
        out['Left Arm'][-1] = out['Left Arm'][0]
    return out


# ------------------------------------------------------------------ one continuous take for the preview
PLAN = GUNS = None


def showreel():
    """blend the library into one shot. Returns a Clip plus the walking path of the player"""
    L = library()
    plan = PLAN or [('Equip', None), ('Idle', 1.3), ('Walk', 1.7), ('Run', 2.0), ('Sprint', 2.7), ('Idle', .55), ('Burst', .85), ('AimIn', None), ('AimIdle', 1.25), ('AimBurst', 2.15), ('AimOut', None), ('Reload', None), ('Idle', .8)]
    guns = GUNS or dict(Burst=[0, .08, .16], AimBurst=[0, .30, .60, 1.0, 1.08, 1.16, 1.24, 1.32])        # seconds: a short burst from the hip; three aimed shots and full auto
    xf = {('Idle', 'Walk'): .30, ('Walk', 'Run'): .34, ('Run', 'Sprint'): .36, ('Sprint', 'Idle'): .42}
    speed = dict(Idle=0, Walk=1.35, Run=3.1, Sprint=5.2)
    segs, t = [], 0.0
    for name, d in plan:
        d = d or L[name].dur
        segs.append((name, t, d))
        t += d
    k = Clip('Showreel', t)
    fields = ('g', 'c', 'mag', 'fold', 'bolt', 'trig', 'rel', 'catch', 'ads', 'lfree', 'lcam') + (('ham',) if 'Hammer' in MOVING else ())
    data = {f: np.zeros_like(getattr(k, f), float) for f in fields}
    v = np.zeros(k.n)
    lp = np.zeros((k.n, 3))
    lkeys, ev, extra = [], [], []
    prev = None
    for j, (name, t0, d) in enumerate(segs):
        s = L[name] if name in L else L['AimIdle' if 'Aim' in name else 'Idle']
        i0, i1 = int(round(t0 * FPS)), min(k.n, int(round((t0 + d) * FPS)) + 1)
        h = xf.get((segs[j - 1][0], name), .0) if j else 0
        for i in range(i0, i1):
            u = (i - i0)
            q = (i if name in ('Idle', 'AimIdle', 'Burst', 'AimBurst') else u) % (s.n - 1) if s.loop else min(u, s.n - 1)
            w = mj((i - i0) / (h * FPS)) if h else 1.0
            for f in fields:
                val = getattr(s, f)[q]
                if w < 1:
                    p = L[segs[j - 1][0]]
                    pq = (i - int(round(segs[j - 1][1] * FPS))) % (p.n - 1)
                    val = getattr(p, f)[pq] * (1 - w) + val * w
                data[f][i] = val
            v[i] = speed.get(name, 0) * w + (speed.get(segs[j - 1][0], 0) * (1 - w) if j else 0)
        for n_, a in enumerate(guns.get(name, ())):
            ts = t0 + a
            tt = k.t - ts
            g_, c_ = shot_delta(tt, 'Aim' in name)
            v_ = .88 + .24 * ((n_ * 7 + 3) % 5) / 4                                    # no two rounds alike
            extra.append((g_ * v_ * [1, 1, 1, 1, 1 - .5 * (n_ % 2), 1 - 1.3 * (n_ % 2)], c_ * v_ + view_climb(tt, CLIMB[0], CLIMB[1] * (-1) ** n_), *cycle(tt)))
            ev.append((ts, 'shot'))
        if s.left:
            lkeys += [(a + t0, *r) for a, *r in s.left]
        ev += [(t0 + a, e) for e, a in s.events.items()]
    for f in fields:
        setattr(k, f, data[f])
    for g_, c_, b_, t_, *h_ in extra:
        k.g += g_
        k.c += c_
        k.bolt, k.trig = np.maximum(k.bolt, b_), np.maximum(k.trig, t_)
        if h_:
            k.ham = np.maximum(k.ham, h_[0])
    k.left = lkeys
    from scipy.ndimage import gaussian_filter1d as gf
    k.path = np.cumsum(gf(v, 7)) / FPS
    k.speed = gf(v, 7)
    stop = next(s for s in segs[5:] if s[0] == 'Idle')[1]
    k.g += hit(k.t, stop + .16, [.003, .010, -.007, -2.0, 1.8, 1.2], 2.6, 4.2)                # body weight arrives when the feet stop
    k.c += hit(k.t, stop + .12, [0, .004, -.004, -1.3, .7, .2], 2.3, 4.0)
    k.segs, k.ev = segs, sorted(ev)
    return k


def report():
    import time
    t = time.time()
    L = library()
    S = showreel()
    for k in [*L.values(), S]:
        m = solve(k)
        # how far each part travels per frame, measured at its own joint
        J_ = {'Foregrip': FG, 'Gun': PIV, 'Mag': MC}
        st = {b: np.abs(np.diff((m[b] @ np.r_[J_.get(b, np.zeros(3)), 1])[:, :3], axis=0)).max(1) for b in m}
        wb = max(st, key=lambda b: st[b].max())
        jump = st[wb].max() * 1000
        seam = max(np.abs(m[b][0] - m[b][-1]).max() for b in m) if k.loop else 0
        # do the shoulder ends of the R6 arms ever show? (real lens per frame, 16:9)
        lens = LENS[0] + (LENS[1] - LENS[0]) * k.ads
        hx, hz = 18 / lens, 10.125 / lens
        vis = {}
        for a in ('Right Arm', 'Left Arm'):
            for cx in (-.5, .5):
                for cz in (-.5, .5):
                    p = np.einsum('nij,j->ni', np.linalg.inv(m['CameraBone']) @ m[a], np.array([cx * r6arms.W * .001, 0, cz * r6arms.W * .001, 1]))
                    vis[a[0]] = max(vis.get(a[0], 0), int(((p[:, 1] > .01) & (np.abs(p[:, 0]) < p[:, 1] * hx) & (np.abs(p[:, 2]) < p[:, 1] * hz)).sum()))
        print(f'{k.name:12s} {k.dur:5.2f}s frames {k.n:4d}  biggest step {jump:5.1f} mm {wb} @{st[wb].argmax() / FPS:.2f}s  loop gap {seam:.1e}  arm-end visible in {vis} frames')
    print('showreel', [(a, round(b, 2)) for a, b, c in S.segs], 'distance', round(S.path[-1], 1), 'm', round(time.time() - t, 1), 's')


if __name__ == '__main__':
    report()
