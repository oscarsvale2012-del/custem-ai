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
ADS = np.array([0, .118, -(AXIS_Z + 40) * .001, 0, 0, 0])
RUN = np.array([.086, .325, -.146, -2.5, 9.0, 14.0])
SPRINT = np.array([.085, .315, -.158, 10.0, 24.0, 44.0])
TILT = np.array([.112, .345, -.070, 13.0, 31.0, 23.0])      # rifle lifted by one hand, magazine well turned to the left hand
STOW = np.array([.300, .160, -.560, -62.0, -16.0, 34.0])   # hanging on the sling, muzzle down
CHARGE = np.array([.076, .400, -.112, 17.0, -50.0, -5.0])   # held out, muzzle up and rolled over: the handle is next to the left hand, the port faces the eye

FORE = np.array([0, 238, -120.]) * .001                   # points the left hand holds, in gun space
MAGP = np.array([-3, -30, -168.]) * .001
HANDLE = np.array([-50, -204, 30.]) * .001               # left side of the charging handle
SUPP = np.array([.235, .105, -.300, 24.0, -24.0, 54.0])     # held close, the end of the barrel brought back to the left hand
SUPG = np.array([-16, 486, -24.]) * .001                   # where the hand closes around the suppressor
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


def steps(t, f, gun, cam, air=.0, sharp=.35):
    """two footfalls per cycle. air: 0 = a soft walking wave, 1 = every step is a flight that ends in a hard landing"""
    def wave(t):
        p = 2 * math.pi * f * t
        s = (2 * f * t) % 1
        soft = np.cos(2 * p + .55 * np.sin(2 * p)) + sharp * np.cos(4 * p + .7)
        fly = (1 - (2 * s - 1) ** 2 - .667) * 1.75
        return p, soft * (1 - air) + fly * air
    p, up = wave(t - .030)                                                  # the arms follow the body a moment later
    side_ = np.sin(p + .25 * np.sin(p)) + .16 * np.sin(3 * p + .6)
    fwd, tw = np.sin(2 * p + 1.1), np.sin(p - .9) + .14 * np.sin(3 * p)
    B = np.stack([side_, fwd, up, np.sin(2 * p + .5) + .3 * np.sin(4 * p + 1.2), np.sin(p - .5) + .18 * np.sin(2 * p + 2), tw], -1)
    p, up = wave(t)
    H = np.stack([np.sin(p + .5), 0 * p, up, np.sin(2 * p + 1.4) + .25 * np.sin(4 * p), np.sin(p + .2), np.sin(p - .3)], -1)
    return B * gun, H * cam


HEFT = dict(f=2.2, z=.36, pitch=.39, yaw=.30, roll=.33, head=1.0)           # how much the gun hangs behind the hand: degrees per m/s2


def weigh(k, amount=1.0, seed=5):
    """what the mass does by itself: when the hand speeds up, the muzzle stays behind, swings past and settles;
    the head is tugged along, and the hands tremble more while they work hard"""
    from scipy.ndimage import gaussian_filter1d as gf
    n = k.n - 1 if k.loop else k.n
    p = np.concatenate([k.g[:n, :3]] * 3) if k.loop else k.g[:, :3]
    md = 'wrap' if k.loop else 'nearest'
    v = np.gradient(gf(p, 2.0, axis=0, mode='nearest'), axis=0) * FPS
    a = np.gradient(gf(v, 2.0, axis=0, mode='nearest'), axis=0) * FPS
    H = HEFT
    want = np.stack([-a[:, 2] * H['pitch'] + a[:, 1] * H['pitch'] * .3, -a[:, 0] * H['roll'], a[:, 0] * H['yaw']], -1)
    want = 7 * np.tanh(want / 7)                                            # hands hold on: never more than a few degrees
    y, u, w, out = np.zeros(3), np.zeros(3), 2 * math.pi * H['f'], []
    for q in want:
        for _ in range(4):
            u = u + (w * w * (q - y) - 2 * H['z'] * w * u) / FPS / 4
            y = y + u / FPS / 4
        out.append(y.copy())
    out = np.array(out)
    hv = spring(v, 2.2, .8) @ np.array([[0, .9, -1.1], [0, 0, 0], [1.3, 0, 0]]) * H['head']
    sp = np.minimum(np.linalg.norm(gf(v, 5, axis=0, mode='nearest'), axis=1), 1.4)
    if k.loop:
        out, hv, sp = out[n:2 * n], hv[n:2 * n], sp[n:2 * n]
        out, hv, sp = (np.concatenate([q, q[:1]]) for q in (out, hv, sp))
    k.g[:, 3:] += out * amount
    k.c[:, 3:] += np.clip(hv, -2.2, 2.2) * amount
    k.g += drift(k.t, [.00045, .0003, .00045, .16, .24, .16], ((7, 10, .6), (11, 14, .35)), seed, k.dur if k.loop else None) * sp[:, None] * amount
    return k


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
        s.sup = np.zeros((s.n, 6))             # suppressor offset from its place on the barrel; the middle angle is how far it is turned
        s.fold = np.zeros(s.n)                 # 1 = folding grip closed
        s.bolt = np.zeros(s.n)                 # metres back
        s.charge = np.zeros(s.n)               # charging handle, metres back
        s.trig = np.zeros(s.n)
        s.rel = np.zeros(s.n)                  # magazine-release press
        s.catch = np.zeros(s.n)
        s.events = {}
        s.ads = np.zeros(s.n)                  # 0..1, drives depth of field
        s.lfree, s.lcam = np.zeros(s.n), np.tile([-.22, .40, -.30], (s.n, 1))      # left hand off the gun, swinging freely in camera space
        if 'Hammer' in MOVING:
            s.ham = np.zeros(s.n)


def loop_clip(name, dur, pose, s=1, trem=1, f=None, gun=None, cam=None, seed=1, wob=0, air=.0):
    k = Clip(name, dur, True)
    g, c = human(k.t, s, trem, seed, dur)
    k.g = pose + g
    k.c = c
    if f:
        a, b = steps(k.t, f, np.array(gun), np.array(cam), air)
        w = 1 + (.15 * np.sin(2 * math.pi * k.t / dur + 1) + .10 * np.sin(4 * math.pi * k.t / dur + 2.2))[:, None]              # no two strides alike
        k.g += a * w
        k.c += b * w
        for i in range(int(round(dur * f * 2))):                                # each footfall jolts the rifle
            t0, e = (i + (.62 * (1 - air) + .02 * air)) / (2 * f), 1 + .22 * math.sin(i * 2.4 + 1)
            for sh in (-dur, 0, dur):
                k.g += hit(k.t, t0 + sh, np.array([.0012, .001, -.0028, -.55, .5 * (-1) ** i, .25 * (-1) ** i]) * wob * e, 7.5, 9.5)
                k.c += hit(k.t, t0 + sh, np.array([0, 0, -.0012, .16, .10 * (-1) ** i, .05]) * wob * e, 8, 10)
        weigh(k, .55, seed)
    k.g[-1], k.c[-1] = k.g[0], k.c[0]
    return k


def idle():
    k = loop_clip('Idle', 8.0, HIP, 1.0, 1.0, seed=3)
    # small things a person does while waiting: the weight goes to the other foot, the hand takes a better grip
    bump = lambda c, w: np.exp(-((k.t - c) / w) ** 2)[:, None]
    k.g += bump(3.0, .75) * np.array([-.0040, 0, -.0045, -.8, 1.7, 1.0]) + bump(5.9, .55) * np.array([.0020, -.0030, .0030, 1.0, -1.4, -.5])
    k.g += hit(k.t, 5.45, [.0006, -.0012, .0016, .55, -1.3, .45], 5.5, 7)
    k.c += bump(3.1, .9) * np.array([-.004, 0, -.002, -.3, .8, .5])
    k.g[-1], k.c[-1] = k.g[0], k.c[0]
    return k


def walk():
    f = .92
    return loop_clip('Walk', 4 / f, HIP + [0, 0, -.004, -.6, 1, .6], .8, 1, f, (.0052, .0022, .0046, .45, 1.0, .75), (.004, 0, .0060, .22, .32, .26), 11, .55, .12)


def run():
    f = 1.36
    return loop_clip('Run', 4 / f, RUN, 1.0, 1.4, f, (.0150, .0060, .0125, 1.7, 3.4, 2.5), (.010, 0, .0170, .62, .85, .60), 21, 1.25, .62)


def sprint():
    f = 1.62
    return loop_clip('Sprint', 4 / f, SPRINT, 1.2, 1.8, f, (.0290, .0120, .0215, 3.2, 6.4, 5.2), (.015, 0, .0270, 1.05, 1.60, 1.10), 31, 1.9, .80)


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
    return weigh(k, .5, 52)


def aim_out():
    k = Clip('AimOut', .60)
    t = k.t
    mid = HIP * .5 + ADS * .5 + [.002, -.006, -.006, -1.4, 4.0, -.6]
    tgt = keys(t, [(0, ADS), (.15, mid), (.28, HIP), (.60, HIP)])
    g, c = human(t, .8, 1, 61)
    k.g = spring(tgt, 5.4, .58, .3) + g * mj(t / .15)[:, None] + hit(t, .26, [.0008, 0, -.0030, -.7, -.8, .4], 5, 9)
    k.c = c * mj(t / .1)[:, None] + hit(t, .05, [0, 0, 0, .3, -.7, -.25], 2.6, 6)
    k.ads = 1 - mj(t / .22)
    return weigh(k, .7, 62)


def gam(t, tau):
    """smooth push: 0 -> 1 at t = tau -> 0"""
    x = np.maximum(t, 0) / tau
    return (x * np.exp(1 - x))[:, None]


FIRE = .52                                                # one shot from bang to rest


def shot_delta(t, aim):
    """recoil of one round, starting at t = 0: what it adds to the gun and to the head. A rifle does not flip, it shoves, and in three beats:
    the bullet leaves (straight back into the shoulder), the bolt carrier hits the buffer (second shove, the muzzle rises),
    the carrier slams home again (the whole gun is pulled forward and nods). Shots simply add up."""
    s, h = (.72, .80) if aim else (1.0, 1.0)
    v = lambda *q: np.array(q, float)
    g = gam(t, .017) * v(.0003, -.0190, .0004, .35, -.30, .05) + gam(t - .034, .021) * v(.0004, -.0165, .0012, .95, -.50, .15) + gam(t, .058) * v(.0008, -.0060, .0046, 2.45, -1.10, .60)
    g += hit(t, .088, v(0, .0050, -.0014, -1.35, .45, -.22), 6.5, 13, .006)
    g += hit(t, 0, v(.0005, 0, -.0012, .28, 2.10, .44), 12.5, 13) + hit(t, .150, v(0, .0016, -.0014, -.60, .45, -.22), 2.9, 8, .03)
    c = gam(t, .040) * v(0, -.0032, .0006, .95, .26, -.16) + hit(t, 0, v(.0003, 0, .0005, .30, .85, .30), 15, 15) + hit(t, .036, v(0, -.0007, .0003, .26, -.22, .10), 17, 20, .006) + hit(t, .13, v(0, 0, -.0005, -.32, -.15, .08), 2.8, 7, .03)
    w = (1 - mj((t - FIRE * .62) / (FIRE * .38)))[:, None] * (t >= 0)[:, None]
    return g * s * w, c * h * w


def cycle(t):
    """bolt travel and trigger for one round"""
    b = .064 * np.interp(t, [0, .010, .036, .050, .088, 1], [0, .10, 1, 1, 0, 0])
    return b * (t >= 0), np.interp(t, [-.03, 0, .09, .17], [0, 1, 1, 0])


CLIMB = (.36, .11)                                        # degrees one round pushes the aim up, and to the side
CLIMB_TIME = (28.0, .40)                                  # how fast that happens (per second), how long it takes to come back (seconds)


def view_climb(t, up=.36, side=0.0):
    """how far one round pushes the aim itself up; most of it comes back"""
    x = np.maximum(t, 0); a, f = CLIMB_TIME
    e = a / (a - 1 / f) * (np.exp(-x / f) - np.exp(-a * x))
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
    """pull-out. The rifle hangs on its sling. The right hand hauls it up, the muzzle drags behind and swings through; the left hand
    rips the charging handle back and lets it fly, slaps the folding grip down, and both pull the stock into the shoulder"""
    k = Clip('Equip', 3.10)
    t = k.t
    C = CHARGE
    low = np.array([.070, .350, -.196, -7.0, 15.0, 11.0])
    tgt = keys(t, [(0, STOW), (.08, STOW), (.24, [.215, .235, -.330, -44, -12, 30]), (.40, [.140, .325, -.165, -8, -26, 18]), (.54, [.100, .370, -.092, 22, -44, 4]), (.72, C + [0, 0, .008, 3, -3, 0]), (.90, C),
                   (1.10, C + [.002, -.034, -.004, 5, 5, 4]), (1.17, C + [.002, -.034, -.004, 5, 5, 4]), (1.25, C + [0, .018, .002, -4, -3, -2]), (1.36, C + [-.002, 0, -.006, -2, 12, 1]), (1.56, low), (1.72, low + [0, .004, .004, 1, -2, 0]), (1.88, low + [.004, .012, .012, 3, -5, -1]),
                   (2.06, HIP + [0, -.016, -.002, .6, 2, .5]), (2.24, HIP + [0, .002, -.004, -.8, 0, 0]), (2.50, HIP), (3.10, HIP)])
    g, c = human(t, 1.1, 2.2, 71)
    one = keys(t, [(0, 1.5), (.85, 1.5), (1.9, 1.3), (2.4, 1), (3.1, 1)])                       # one hand carries it all: more shake
    k.g = spring(tgt, 4.6, .50, .5) + g * one * mj(t / .25)[:, None]
    grab, pull, fly, snap, hold, pocket = .90, .96, 1.185, 1.65, 1.82, 2.05
    k.g += hit(t, .10, [-.003, .002, .004, 2.2, 2.5, -1.5], 3.2, 6)                             # the sling comes tight
    k.g += hit(t, .52, [.002, -.003, .006, 2.4, -3.0, 1.4], 4.2, 6)                             # the muzzle swings past and back
    k.g += hit(t, grab, [.003, .001, -.002, -1.0, 2.6, -1.2], 8, 11)                            # the palm hits the handle
    k.g += hit(t, pull + .14, [0, -.006, .002, 1.8, 1.4, .8], 7, 10)                            # end of its travel
    k.g += hit(t, fly + .032, [-.001, .0085, .001, -2.8, -2.4, -.9], 8.5, 9)                    # the bolt slams home
    k.g += hit(t, snap, [.001, .002, -.006, -2.2, 2.8, -1.1], 8.5, 9.5)
    k.g += hit(t, hold, [0, .003, .002, .9, -1.9, .7], 8.5, 11)
    k.g += hit(t, pocket, [.001, -.010, .004, 1.9, 1.8, -.8], 5.6, 7.5)                         # stock into the shoulder
    k.g += hit(t, 2.36, [.0006, 0, -.0022, -.6, 1.2, .4], 3.2, 5)
    look = keys(t, [(0, np.zeros(6)), (.20, [0, 0, -.004, -4.2, 3.0, -4.6]), (.52, [0, 0, -.002, -1.5, 1.6, -2.2]), (.90, [.002, .004, 0, -3.4, -1.8, -1.6]), (1.24, [0, .002, 0, -2.6, -1.4, -1.0]),
                    (1.60, [0, .002, -.002, -3.6, 1.2, 1.0]), (1.95, [0, 0, 0, -1.4, .8, .4]), (2.35, np.zeros(6)), (3.10, np.zeros(6))])
    k.c = spring(look, 2.5, .68) + c * 1.2 + hit(t, .50, [0, 0, .0014, .7, .9, .3], 4.5, 6.5) + hit(t, fly + .032, [0, .0005, 0, -.55, -.6, -.2], 9, 10) + hit(t, snap, [0, 0, 0, -.45, .5, .15], 9, 11) + hit(t, pocket, [0, .0016, .0006, .75, -.65, .2], 6.5, 7.5)
    k.charge = .072 * keys(t, [(0, 0), (pull, 0), (pull + .15, 1), (fly, 1), (fly + .036, 0), (3.1, 0)])[:, 0]
    k.bolt = np.maximum(k.charge - .003, 0)
    k.fold = 1 - keys(t, [(0, 0), (1.52, 0), (1.595, .30), (snap, 1), (3.10, 1)])[:, 0]
    k.fold = np.clip(k.fold + hit(t, snap, [.08], 11, 13)[:, 0], 0, 1.05)
    k.left = [(0, 'cam', (-.34, .22, -.66), 0), (.36, 'cam', (-.24, .34, -.62), 0), (grab - .03, 'charge', HANDLE + [-.004, .010, .006], .8), (grab + .03, 'charge', HANDLE, 0), (fly, 'charge', HANDLE, 0), (fly + .10, 'gun', HANDLE + [-.050, -.135, -.030], 0),
              (1.50, 'fold', (0, .000, -.090), 1), (snap, 'fold', (0, .014, -.080), 0), (snap + .05, 'gun', FORE + [-.004, .012, -.022], 0), (hold, 'gun', FORE, 0), (3.10, 'gun', FORE, 0)]
    k.events = dict(cloth=.06, charge_back=pull + .02, bolt_release=fly - .002, grip_snap=snap, grab=hold, shoulder=pocket)
    return weigh(k, .8, 72)


def reload(empty=False):
    """the right hand lifts and tilts the rifle alone; the left hand strips the magazine, brings a fresh one up, feels for the well, seats it and
    slaps it, then reaches over, rips the charging handle back and lets it fly. Empty: first a glance at the open bolt"""
    late = .40 if empty else 0.0
    dur = 3.90 + late
    k = Clip('ReloadEmpty' if empty else 'Reload', dur)
    T = k.t
    t = np.maximum(T - late, 0)
    end = dur - late
    A, B, C = TILT, TILT + [-.004, .004, .010, 2.0, 4.0, 1.5], CHARGE
    start = HIP + ([-.012, .036, .020, 11.0, -38.0, -5.0] if empty else np.zeros(6))
    ks = [(0, start), (.07, start + [0, 0, -.004, -.8, 1.5, 0]), (.36, A + [0, 0, .006, 2, 2, 0]), (.60, A), (.70, A + [0, 0, -.006, -2.0, 1.5, 0]), (.86, B + [0, 0, .008, 3.0, 2.5, 0]), (1.10, B), (1.42, A + [0, .002, .004, 1, 3, 1]), (1.66, A + [0, 0, .002, .4, 1, .6]),
          (1.86, A + [0, 0, -.004, -1.2, 0, 0]), (2.02, A + [0, 0, -.002, -.8, -2, 0]), (2.12, A + [.002, .010, .002, .5, -8, -2]), (2.42, C + [0, 0, .006, 2, -3, 0]), (2.52, C), (2.70, C + [.002, -.034, -.004, 5, 5, 4]), (2.77, C + [.002, -.034, -.004, 5, 5, 4]), (2.85, C + [0, .018, .002, -4, -3, -2]),
          (2.96, C + [-.004, .002, -.008, -3, 14, 1]), (3.24, HIP + [0, -.014, -.004, .4, 3, .5]), (3.42, HIP + [0, .002, -.003, -.8, 0, 0]), (end, HIP)]
    tgt = keys(t, ks)
    if empty:                                                                                   # the rifle stops: roll it over and look into the port
        w = mj(T / .22)[:, None]
        tgt = np.where((T < late)[:, None], HIP * (1 - w) + start * w, tgt)
    g, c = human(T, 1.25, 2.1, 81)                                    # one-handed: more sway and shake
    one = keys(t, [(0, .8), (.35, 1.5), (2.8, 1.5), (end - .4, .9), (end, .8)])
    k.g = spring(tgt, 4.1, .50, .45) + g * one * mj(T / .15)[:, None]
    # magazine relative to the well: straight out, away and down; back up, a miss of a few millimetres, then home
    D = lambda x, y, z, p=0, r=0, w=0: np.array([x * .001, y * .001, z * .001, p, r, w])
    k.mag = keys(t, [(0, D(0, 0, 0)), (.660, D(0, 0, 0)), (.705, D(0, 0, -14)), (.760, D(0, -2, -62)), (.815, D(-4, -10, -116, -5, 5)), (.91, D(-54, -48, -245, -14, 20, 8)), (1.05, D(-140, -98, -440, -24, 34, 14)), (1.15, D(-150, -110, -500, -24, 34, 14)),
                     (1.24, D(-140, -96, -455, -18, 26, 10)), (1.42, D(-46, -34, -196, -9, 13, 5)), (1.545, D(-9, -9, -96, -6, 5, 2)), (1.605, D(-3, 5, -77, 4, -2, -1)), (1.665, D(1, -1.5, -72, -2, 1, 0)), (1.725, D(0, 0, -60, 0, 0, 0)), (1.81, D(0, 0, -13)), (1.855, D(0, 0, -11)), (1.905, D(0, 0, 0)), (end, D(0, 0, 0))])
    free = ((t > .85) & (t < 1.6)).astype(float)
    from scipy.ndimage import gaussian_filter1d as gf
    k.mag += drift(T, [.0016, .0014, .0014, 1.2, 1.7, 1.2], ((1.5, 4, .5), (7, 11, .22)), 91) * gf(free, 5)[:, None]
    rel, out, touch, seat, slap = .635, .785, 1.60, 1.905, 2.085
    grab, pull, fly, hold, pocket = 2.48, 2.56, 2.785, 3.12, 3.23
    H = lambda t0, amp, f, d: hit(T, t0 + late, amp, f, d)
    k.g += H(.35, [0, 0, .003, 1.4, 1.8, .6], 4, 6)
    k.g += H(.585, [-.002, .001, -.002, -.7, 1.6, 1.0], 8, 11)                # hand closes on the magazine
    k.g += H(.69, [0, 0, -.004, -1.7, .8, 0], 7, 9)                           # tug
    k.g += H(out, [0, 0, .0055, 2.2, -1.8, .5], 4.6, 6)                       # weight comes off
    k.g += H(touch, [-.0014, .0008, .0018, .8, -1.3, -.8], 9, 12)
    k.g += H(touch + .07, [.0012, -.0006, .001, .5, 1.1, .6], 10, 12)
    k.g += H(seat, [-.0008, .001, .0085, 3.1, -2.1, .6], 6.6, 8)
    k.g += H(slap, [0, 0, .0060, 2.3, 1.9, -.5], 7.5, 9)
    k.g += H(grab, [.003, .001, -.002, -.9, 2.4, -1.1], 8, 11)                # the hand lands on the charging handle
    k.g += H(pull + .14, [0, -.006, .002, 1.8, 1.4, .8], 7, 10)
    k.g += H(fly + .032, [-.001, .0085, .001, -2.8, -2.4, -.9], 8.5, 9)       # the bolt slams home
    k.g += H(hold, [0, .003, .002, .9, -1.8, .6], 8, 11)
    k.g += H(pocket, [.001, -.007, .003, 1.4, 1.4, -.6], 5.8, 8)
    if empty:
        k.g += hit(T, .03, [0, .001, .003, .8, -2.0, .5], 5, 8)
    left = [(0, 'gun', FORE, 0), (.10, 'gun', FORE, 0), (.44, 'mag', MAGP + [-.034, -.012, -.030], 1), (.585, 'mag', MAGP, 0), (1.905, 'mag', MAGP, 0), (1.955, 'mag', MAGP, 0), (2.03, 'gun', MAGP + [.002, -.004, -.080], 0), (slap, 'gun', MAGP + [0, 0, -.044], 0), (2.12, 'gun', MAGP + [-.004, 0, -.056], 0),
            (grab - .03, 'charge', HANDLE + [-.004, .010, .006], 1), (grab + .03, 'charge', HANDLE, 0), (fly, 'charge', HANDLE, 0), (fly + .10, 'gun', HANDLE + [-.050, -.135, -.030], 0), (hold, 'gun', FORE, 1), (end, 'gun', FORE, 0)]
    k.left = [(a + late if a else 0, *r) for a, *r in left]
    k.charge = .072 * keys(t, [(0, 0), (pull, 0), (pull + .15, 1), (fly, 1), (fly + .036, 0), (end, 0)])[:, 0]
    k.bolt = np.maximum(k.charge - .003, 0)
    if empty:                                                                                   # it stands open until the handle is let go
        k.bolt = np.where(t < fly, np.maximum(k.bolt, .066), k.bolt)
        k.catch = np.interp(t, [0, pull + .06, pull + .10, end], [1, 1, 0, 0])
    k.events = {e: q + late for e, q in dict(mag_release=rel, mag_out=out, mag_touch=touch, mag_seat=seat, slap=slap, charge_back=pull + .02, bolt_release=fly - .002, grab=hold, shoulder=pocket).items()}
    k.rel = np.interp(t, [0, .60, .635, .74, .80, end], [0, 0, 1, 1, 0, 0])
    look = keys(t, [(0, [0, 0, 0, -2.6, -2.2, -1.8] if empty else np.zeros(6)), (.40, [0, 0, 0, -2.6, 2.4, .8]), (.75, [0, 0, 0, -4.2, 2.0, 1.8]), (1.10, [0, 0, 0, -2.0, .6, .4]), (1.50, [0, 0, 0, -4.8, 2.2, 1.8]), (1.92, [0, 0, 0, -3.4, 1.4, 1.0]), (2.45, [.002, .004, 0, -3.2, -1.8, -1.4]), (2.84, [0, .002, 0, -2.4, -1.2, -.8]), (3.25, [0, 0, 0, -.6, .3, .2]), (3.5, np.zeros(6)), (end, np.zeros(6))])
    if empty:
        look = np.where((T < late)[:, None], look[0] * mj(T / .24)[:, None], look)
    k.c = spring(look, 2.3, .70) + c * mj(T / .15)[:, None] + H(out, [0, 0, 0, .3, -.4, .1], 6, 8) + H(seat, [0, 0, .0012, .9, -.6, .15], 7.2, 8.5) + H(slap, [0, 0, .0008, .65, .5, -.1], 8, 9.5) + H(fly + .032, [0, .0005, 0, -.55, -.6, -.2], 9, 10) + H(pocket, [0, .001, .0004, .5, -.45, .15], 6.5, 8)
    return weigh(k, .7, 82)


D3 = lambda x, y, z, p=0, r=0, w=0: np.array([x * .001, y * .001, z * .001, p, r, w])


def suppressor(on):
    """the right hand pulls the rifle in and brings the muzzle back; the left hand turns the suppressor in two pulls and draws it off, or
    fetches it from the belt, feels for the end of the barrel, pushes it home and turns it tight"""
    k = Clip('SuppressorOn' if on else 'SuppressorOff', 3.20 if on else 2.95)
    t, end = k.t, k.dur
    S = SUPP
    g, c = human(t, 1.2, 2.1, 105 if on else 101)
    H = lambda t0, amp, f, d: hit(t, t0, amp, f, d)
    if not on:
        grab, one, two, off, away, back = .56, .66, 1.06, 1.46, 1.98, 2.46
        tgt = keys(t, [(0, HIP), (.08, HIP + [0, .002, -.005, -.8, 1.5, 0]), (.46, S + [0, 0, .006, 2, 2, 0]), (.62, S), (.84, S + [.004, .004, .002, .5, -3.5, -1]), (1.02, S), (1.24, S + [.004, .004, .002, .5, -3.0, -1]), (1.42, S), (1.60, S + [.004, -.014, .002, 1.5, 2, 1.5]), (1.86, S + [0, -.004, .004, 1, 1, .5]),
                       (2.36, HIP + [0, -.012, -.004, .5, 3, .8]), (2.56, HIP + [0, .002, -.003, -.7, 0, 0]), (end, HIP)])
        k.sup = keys(t, [(0, D3(0, 0, 0)), (one, D3(0, 0, 0)), (one + .20, D3(0, 0, 0, 0, -100)), (two, D3(0, 0, 0, 0, -100)), (two + .20, D3(0, 0, 0, 0, -200)), (off - .06, D3(0, 0, 0, 0, -200)), (off + .02, D3(0, 24, 0, 0, -200)), (off + .11, D3(0, 72, -3, 0, -204)),
                         (off + .24, D3(-50, 84, -90, -14, -212, 10)), (off + .42, D3(-190, 0, -330, -42, -226, 26)), (away, D3(-250, -80, -560, -60, -236, 34)), (end, D3(-250, -80, -560, -60, -236, 34))])
        turn = lambda a: SUPG + [.010 * a, 0, -.004 * a]                                             # the fist rolls around the tube while it turns
        k.left = [(0, 'gun', FORE, 0), (.10, 'gun', FORE, 0), (grab - .05, 'gun', turn(-1) + [-.010, .004, -.010], .8), (grab, 'gun', turn(-1), 0), (one, 'gun', turn(-1), 0), (one + .20, 'gun', turn(1), 0), (one + .27, 'gun', turn(1) + [-.004, 0, -.016], 0),
                  (two - .06, 'gun', turn(-1) + [-.006, 0, -.012], 0), (two, 'gun', turn(-1), 0), (two + .20, 'gun', turn(1), 0), (off - .06, 'gun', turn(1), 0), (off - .02, 'supp', turn(1), 0), (away, 'supp', turn(1), 0), (away + .20, "cam", (-.30, .30, -.62), 0), (back, 'gun', FORE, .6), (end, 'gun', FORE, 0)]
        k.g = spring(tgt, 4.3, .50, .45) + g * keys(t, [(0, .8), (.35, 1.4), (2.0, 1.5), (end - .3, .9), (end, .8)]) * mj(t / .15)[:, None]
        k.g += H(grab, [.002, .001, -.003, -1.2, 1.6, -.9], 7, 10) + H(one + .02, [.001, 0, .002, .6, -2.4, .7], 8, 11) + H(two + .02, [.001, 0, .001, .4, -1.8, .5], 8, 11)
        k.g += H(off + .03, [0, -.006, .005, 2.2, 1.0, .6], 4.2, 6) + H(back, [0, .003, .002, .9, -1.7, .6], 8, 11) + H(back + .10, [.001, -.006, .003, 1.2, 1.2, -.5], 5.6, 8)
        k.events = dict(cloth=.10, sup_grab=grab, sup_turn=one, sup_turn2=two, sup_off=off, sup_away=away, grab=back)
        look = [(0, np.zeros(6)), (.42, [0, 0, 0, -1.8, 2.0, 3.6]), (1.45, [0, 0, 0, -2.2, 1.6, 3.8]), (1.90, [0, 0, -.002, -3.4, 1.0, 2.2]), (2.45, [0, 0, 0, -.6, .3, .2]), (2.70, np.zeros(6)), (end, np.zeros(6))]
    else:
        show, touch, home, one, two, back = .66, 1.02, 1.24, 1.40, 1.80, 2.70
        tgt = keys(t, [(0, HIP), (.08, HIP + [0, .002, -.005, -.8, 1.5, 0]), (.50, S + [0, 0, .006, 2, 2, 0]), (.78, S), (1.10, S + [0, -.003, .001, .4, .5, .5]), (home, S + [.002, -.012, .002, .8, 1, .8]), (1.38, S), (1.60, S + [-.003, .002, .003, .6, 3.5, .6]), (1.78, S), (2.00, S + [-.003, .002, .003, .6, 3.0, .6]), (2.16, S), (2.28, S + [0, .010, 0, -.6, -.5, -.5]),
                       (2.62, HIP + [0, -.012, -.004, .5, 3, .8]), (2.82, HIP + [0, .002, -.003, -.7, 0, 0]), (end, HIP)])
        k.sup = keys(t, [(0, D3(-250, -80, -560, -60, -236, 34)), (.30, D3(-250, -80, -560, -60, -236, 34)), (show, D3(-150, 30, -260, -34, -222, 22)), (.86, D3(-34, 98, -44, -8, -208, 6)), (touch - .03, D3(-5, 60, -4, -3, -203, 2)), (touch + .05, D3(3, 62, 3, 2, -201, -1)), (touch + .12, D3(0, 52, 0, 0, -200)),
                         (home, D3(0, 0, 0, 0, -200)), (one, D3(0, 0, 0, 0, -200)), (one + .20, D3(0, 0, 0, 0, -100)), (two, D3(0, 0, 0, 0, -100)), (two + .20, D3(0, 0, 0)), (end, D3(0, 0, 0))])
        free = ((t > show - .1) & (t < touch)).astype(float)
        from scipy.ndimage import gaussian_filter1d as gf
        k.sup += drift(t, [.0018, .0014, .0018, 1.4, .8, 1.4], ((1.5, 4, .5), (7, 11, .22)), 107) * gf(free, 5)[:, None]
        turn = lambda a: SUPG + [.010 * a, 0, -.004 * a]
        k.left = [(0, 'gun', FORE, 0), (.08, 'gun', FORE, 0), (.34, 'cam', (-.30, .30, -.62), 0), (.44, 'supp', turn(1), 0), (home, 'supp', turn(1), 0), (home + .06, 'gun', turn(1), 0), (one, 'gun', turn(1), 0), (one + .20, 'gun', turn(-1), 0), (one + .27, 'gun', turn(-1) + [-.006, 0, -.016], 0),
                  (two - .06, 'gun', turn(1) + [-.004, 0, -.012], 0), (two, 'gun', turn(1), 0), (two + .20, 'gun', turn(-1), 0), (2.26, 'gun', turn(-1), 0), (back, 'gun', FORE, .6), (end, 'gun', FORE, 0)]
        k.g = spring(tgt, 4.3, .50, .45) + g * keys(t, [(0, .8), (.35, 1.5), (2.2, 1.3), (end - .3, .9), (end, .8)]) * mj(t / .15)[:, None]
        k.g += H(touch, [.0012, -.002, .0010, .6, 1.2, -.8], 9, 12) + H(home, [0, -.007, .003, 1.6, 1.2, .8], 6.5, 9) + H(one + .02, [-.001, 0, .002, .5, 2.2, -.6], 8, 11) + H(two + .16, [-.001, 0, .003, .9, 2.8, -.8], 8, 11)
        k.g += H(2.24, [0, .005, 0, -.8, -.6, 0], 7, 10) + H(back, [0, .003, .002, .9, -1.7, .6], 8, 11) + H(back + .10, [.001, -.006, .003, 1.2, 1.2, -.5], 5.6, 8)
        k.events = dict(cloth=.10, sup_show=.32, sup_touch=touch, sup_seat=home, sup_turn=one, sup_turn2=two, grab=back)
        look = [(0, np.zeros(6)), (.40, [0, 0, -.002, -3.2, 1.0, 1.6]), (.80, [0, 0, 0, -2.2, 1.6, 3.6]), (2.10, [0, 0, 0, -1.9, 1.8, 3.8]), (2.70, [0, 0, 0, -.5, .3, .2]), (2.95, np.zeros(6)), (end, np.zeros(6))]
    k.c = spring(keys(t, look), 2.3, .70) + c * mj(t / .15)[:, None] + H(back + .10, [0, .001, .0004, .5, -.45, .15], 6.5, 8)
    return weigh(k, .7, 102)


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
    for k in (equip(), aim_in(), aim_out(), fire(), fire(True), reload(), reload(True), *((suppressor(False), suppressor(True)) if 'Suppressor' in MOVING else ())):
        LIB[k.name] = finish(k)
    return LIB


# ------------------------------------------------------------------ poses -> bone matrices
FOLD_DEG = -(90 + FORE_TILT)
FG = np.array(FG_) * .001


MOVING = ('Mag', 'Bolt', 'Charge', 'Trigger', 'Selector', 'MagRelease', 'BoltCatch', 'DustCover', 'Foregrip', 'Suppressor')      # parts that ride on the gun


def catch_matrix(c):
    return about(CATCH_AT, R3(0, -7 * c, 0))


def about(p, R):
    return M4(t=p) @ M4(R) @ M4(t=-np.asarray(p))


def fold_matrix(f):
    return about(FG, R3(FOLD_DEG * f, 0, 0))


def left_point(k, i, G):
    t = k.t[i]
    Mg = G @ mag_matrix(k.mag[i])
    sp = {'gun': G, 'bolt': G @ M4(t=(0, -k.bolt[i], 0)), 'charge': G @ M4(t=(0, -k.charge[i], 0)), 'mag': Mg, 'cam': np.eye(4)}
    if 'Foregrip' in MOVING:
        sp['fold'] = G @ fold_matrix(k.fold[i]) @ M4(t=FG)
    if 'Suppressor' in MOVING:                                                                   # the hand carries it but does not turn with it
        sp['supp'] = G @ sup_matrix(k.sup[i] * [1, 1, 1, 1, 0, 1])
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


SC = np.array([0, 490, 0.]) * .001


def sup_matrix(m):
    return M4(t=m[:3]) @ about(SC, R3(m[3], m[4], m[5]))


def mag_matrix(m):
    return M4(t=m[:3]) @ about(MC, R3(m[3], m[4], m[5]))


# joints for the armature
PIVOT = {'CameraBone': (0, 0, 0), 'Gun': PIV, 'Right Arm': (0, r6arms.L * .00025, 0), 'Left Arm': (0, r6arms.L * .00025, 0), 'Mag': MC, 'Bolt': (0, -.09, 0), 'Charge': (0, -.185, .019), 'Trigger': (0, -.112, -.046),
         'Selector': (0, -.1475, -.0366), 'MagRelease': (0, -.084, -.040), 'BoltCatch': (-.017, -.077, -.029), 'DustCover': (.0174, -.052, -.0086), 'Foregrip': FG, 'Suppressor': SC}
PREFIX, FLASH_PART, PORT, CASE = 'AR15_', 'AR15_Suppressor', (.018, -.052, -.008), (1.0, 1.0)      # case size against 5.56
# what a shot gives off (sizes in metres). front: the star around the muzzle, jets: tongues of fire (place from the muzzle, direction, length of the picture),
# cover: how thick the smoke is, wisps: smoke that keeps rising from the barrel after the last shot
EFFECT = dict(light=2.0, power=4.5, front=.20, jets=[((0, 0, 0), (0, 1, 0), .34)], smoke=4, port_smoke=1, sparks=(2, 6), spark_power=60, wisps=9, cover=.80, smoke_colour=(.74, .75, .76))
# without the suppressor: a big star, a long tongue ahead and three through the slots of the flash hider
BARE_PART = 'AR15_FlashHider'
BARE_EFFECT = dict(light=4.2, power=11.0, front=.36, jets=[((0, -.01, 0), (0, 1, 0), .52), ((.004, -.018, .004), (.80, .42, .30), .24), ((-.004, -.018, .004), (-.80, .42, .30), .24), ((0, -.018, .006), (0, .45, .85), .22)], smoke=4, port_smoke=1, sparks=(6, 14), wisps=6, cover=.62)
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


LOOSE = dict(Mag=(.0011, .55), Foregrip=(0, 1.3), Charge=(.0009, 0))            # parts with some play: how far they rattle (metres, degrees)


def rattle(k):
    """loose parts and heavy sleeves do not follow at once. Returns the play of the parts (-1..1, n x 3) and the swing of the elbows (n x 3, metres)"""
    from scipy.ndimage import gaussian_filter1d as gf
    n = k.n - 1 if k.loop else k.n
    p = np.array([(gun_matrix(g) @ np.array([0, .10, -.06, 1]))[:3] for g in k.g[:n]])
    if k.loop:
        p = np.concatenate([p] * 3)
    v = np.gradient(gf(p, .8, axis=0, mode='nearest'), axis=0) * FPS
    a = np.gradient(gf(v, .8, axis=0, mode='nearest'), axis=0) * FPS
    y, u, w, out = np.zeros(3), np.zeros(3), 2 * math.pi * 8.5, []
    for q in np.tanh(a / 14):
        for _ in range(6):
            u = u + (w * w * (-q - y) - 2 * .16 * w * u) / FPS / 6
            y = y + u / FPS / 6
        out.append(y.copy())
    el = spring(np.clip(-gf(v, 1.5, axis=0, mode='nearest') * .075, -.05, .05), 3.4, .32)
    out = np.clip(out, -1.6, 1.6)
    if k.loop:
        out, el = (np.concatenate([q[n:2 * n], q[n:n + 1]]) for q in (out, el))
    calm = k.name in ('Idle', 'AimIdle') or k.name.endswith('Fire')
    return out * (0 if calm else 1), el * (0 if calm else 1)


def solve(k):
    """bone name -> (n, 4, 4) in camera-neutral space (the head bone carries the camera shake)"""
    n = k.n
    play, elbow = rattle(k)
    seated = np.clip(1 - np.abs(k.mag).max(1) / .001, 0, 1)
    out = {b: np.tile(np.eye(4), (n, 1, 1)) for b in ('CameraBone', 'Gun', 'Right Arm', 'Left Arm') + MOVING}
    G = np.array([gun_matrix(g) for g in k.g])
    LP = smooth_left(k, G)
    lag = np.array([.0, .0, .0])
    for i in range(n):
        g = G[i]
        out['Gun'][i] = g
        out['CameraBone'][i] = M4(R3(*k.c[i, 3:]), k.c[i, :3])
        m_, d_ = LOOSE['Mag']
        out['Mag'][i] = g @ mag_matrix(k.mag[i] + seated[i] * np.array([0, 0, -abs(play[i, 2]) * m_, play[i, 1] * d_, play[i, 0] * d_, 0]))
        out['Bolt'][i] = g @ M4(t=(0, -k.bolt[i], 0))
        out['Trigger'][i] = g @ about(TRIGGER[0], R3(TRIGGER[1] * k.trig[i], 0, 0))
        out['MagRelease'][i] = g @ M4(t=(REL_X * k.rel[i], 0, 0))
        out['BoltCatch'][i] = g @ catch_matrix(k.catch[i])
        if 'Charge' in out:
            out['Charge'][i] = g @ M4(t=(0, -k.charge[i] - (abs(play[i, 1]) * LOOSE['Charge'][0] if k.charge[i] < 1e-4 else 0), 0))
        for b in ('Selector', 'DustCover'):
            if b in out:
                out[b][i] = g
        if 'Foregrip' in out:
            out['Foregrip'][i] = g @ fold_matrix(k.fold[i]) @ about(FG, R3(play[i, 1] * LOOSE['Foregrip'][1], play[i, 0] * LOOSE['Foregrip'][1] * .6, 0))
        if 'Suppressor' in out:
            out['Suppressor'][i] = g @ sup_matrix(k.sup[i])
        if hasattr(k, 'ham'):
            out['Hammer'][i] = g @ about(HAMMER_AT, R3(-HAMMER_DEG * k.ham[i], 0, 0))
        gr = g[:3, :3]
        rp = (g @ np.r_[R_HAND, 1])[:3]
        shr = SHO_R + (rp - REF_R) * .55 + elbow[i]                       # the shoulder gives a little
        out['Right Arm'][i] = arm(rp, shr, gr @ np.array([.55, -.10, .80]))
    # left arm: steepen it just enough, and smoothly, that its shoulder end never peeks into the frame
    def left(i, w):
        lp = LP[i] - np.array([0, 0, .085]) * max(0, w - 1)                          # still showing: hold it a little lower
        w = min(w, 1)
        a = SHO_L + (lp - REF_L) * np.array([.50, .62, .62]) - lp + elbow[i]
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
    fields = ('g', 'c', 'mag', 'sup', 'fold', 'bolt', 'charge', 'trig', 'rel', 'catch', 'ads', 'lfree', 'lcam') + (('ham',) if 'Hammer' in MOVING else ())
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
        J_ = {'Foregrip': FG, 'Gun': PIV, 'Mag': MC, 'Suppressor': SC}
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
