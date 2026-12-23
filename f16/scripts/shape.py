"""The shape of the F-16 in numbers. s = metres behind the nose tip, x = right, z = up (0 = height of the wing).
Every part is a grid of points, so that it can be unrolled flat for painting. In Blender y = Y0 - s (forward)."""
import numpy as np
from scipy.interpolate import PchipInterpolator as PC
Y0 = 8.0; EYE_S, EYE_Z = 4.75, .82
T = np.array([  # s     z0    w     hu    hl    nu   nl   chine  zc     tc    spine_w spine_top
    [0.00, -.150, .004, .004, .004, 2.0, 2.0, .000, -.150, .000, .00, -.15],
    [0.04, -.151, .040, .036, .036, 2.0, 2.0, .000, -.150, .000, .00, -.12],
    [0.15, -.152, .098, .086, .088, 2.0, 2.0, .000, -.150, .000, .00, -.07],
    [0.50, -.150, .222, .200, .200, 2.0, 2.0, .000, -.150, .000, .00, .05],
    [1.00, -.140, .345, .318, .316, 2.0, 2.0, .000, -.140, .000, .00, .17],
    [1.65, -.120, .458, .420, .418, 2.05, 2.05, .000, -.120, .000, .00, .30],
    [2.30, -.095, .530, .490, .490, 2.12, 2.1, .000, -.095, .000, .00, .39],
    [3.00, -.070, .585, .520, .540, 2.25, 2.15, .000, -.070, .000, .00, .45],
    [3.60, -.050, .615, .500, .570, 2.5, 2.2, .560, -.030, .050, .00, .45],
    [4.00, -.035, .630, .475, .590, 2.7, 2.2, .665, -.018, .062, .00, .44],
    [4.60, -.018, .640, .455, .605, 2.9, 2.25, .770, -.008, .075, .00, .43],
    [5.20, -.008, .645, .450, .615, 2.9, 2.3, .900, -.002, .085, .20, .50],
    [5.80, -.002, .645, .470, .620, 2.7, 2.3, 1.050, .000, .095, .30, .74],
    [6.40, .000, .640, .520, .620, 2.4, 2.3, 1.215, .000, .105, .34, .845],
    [7.00, .000, .635, .560, .620, 2.25, 2.3, 1.400, .000, .110, .34, .835],
    [7.60, .000, .630, .580, .620, 2.15, 2.3, 1.480, .000, .112, .33, .805],
    [8.50, .000, .628, .590, .620, 2.1, 2.25, 1.440, .000, .112, .30, .775],
    [9.50, .005, .626, .598, .620, 2.05, 2.2, 1.360, .000, .110, .26, .750],
    [10.5, .015, .624, .604, .620, 2.0, 2.1, 1.260, -.005, .108, .22, .720],
    [11.3, .025, .622, .606, .620, 2.0, 2.05, 1.190, -.010, .105, .18, .690],
    [12.0, .035, .618, .604, .616, 2.0, 2.0, 1.130, -.015, .102, .14, .660],
    [12.8, .045, .606, .596, .604, 2.0, 2.0, 1.060, -.015, .095, .10, .640],
    [13.4, .050, .592, .588, .590, 2.0, 2.0, 1.010, -.015, .060, .05, .636]])
TI = PC(T[:, 0], T[:, 1:])


def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)


def body_f(s, x, z):
    z0, w, hu, hl, nu, nl, yc, zc, tc, sw, st = TI(s); up = z >= z0; h = np.where(up, hu, hl); n = np.where(up, nu, nl); x = np.abs(x)
    r = ((x / w) ** n + (np.abs(z - z0) / h) ** n) ** (1 / n); f = (r - 1) * min(w, hu, hl)
    if sw > .02: hs = (st - .25); q = ((x / sw) ** 2.0 + (np.abs(z - .25) / hs) ** 2.0) ** .5; f = smin(f, (q - 1) * min(sw, hs), .16)
    if yc > w * .9: t = tc * np.clip(1 - x / yc, 0, 1) ** .8 + .004; f = smin(f, np.maximum(np.abs(z - zc) - t, x - yc), .13 * np.clip((yc - w) / .38, 0, 1) + .003)
    return f


def polar(f, s, c, th, R=2.2, n=700):
    """outline of f(s, x, z) < 0 around the centre c, along the directions th"""
    r = np.linspace(0, R, n)[None]; X = np.cos(th)[:, None] * r; Z = c + np.sin(th)[:, None] * r; v = f(s, X, Z); neg = v < 0; i = n - 1 - np.argmax(neg[:, ::-1], 1); i = np.clip(i, 0, n - 2); a = v[np.arange(len(th)), i]; b = v[np.arange(len(th)), i + 1]; t = np.clip(a / (a - b + 1e-12), 0, 1); q = r[0, i] + t * (r[0, 1] - r[0, 0]); return np.stack([np.cos(th) * q, c + np.sin(th) * q], 1)


K0, M0 = 16, 60                                   # point numbers on the half outline: K0 = edge of the canopy opening, M0 = sharp side edge


def ring(s, m=M0):
    """half outline from the top middle to the bottom middle (2 m + 1 points)"""
    p = TI(s); c = p[0]; yc, zc, w, hu, nu = p[6], p[7], p[1], p[2], p[4]; e = np.arctan2(zc - c, max(yc, w)); g = np.clip((yc / w - .86) / .20, 0, 1); g = 1.15 + .75 * g * g * (3 - 2 * g)
    x = max(float(CI(np.clip(s, C0, C1))[0]) + .010, .025) if s > C0 else min(.025 + (C0 - s) * .5, .26); x = min(x, .80 * w); z = c + hu * (1 - (x / w) ** nu) ** (1 / nu); k = np.arctan2(z - c, x)
    t = np.linspace(0, 1, K0 + 1); u1 = np.pi / 2 - (np.pi / 2 - k) * t; t = np.linspace(0, 1, m - K0 + 1)[1:]; u2 = k + (e - k) * (1 - (1 - t) ** g); t = np.linspace(0, 1, m + 1)[1:]; dn = e - (e + np.pi / 2) * t ** g; return polar(body_f, s, c, np.r_[u1, u2, dn])


def full(half): return np.concatenate([half[::-1] * [-1, 1], half[1:]])                                           # left bottom -> top -> right bottom


def body(s0, s1, n):
    S = np.linspace(s0, s1, n) if s0 > .2 else s1 * np.linspace(0, 1, n) ** 1.6; g = []
    for s in S: q = full(ring(max(s, .002))); g.append(np.c_[q[:, 0], np.full(len(q), s), q[:, 1]])
    return np.array(g)


# ---- intake and belly: from the lip under the pilot to the engine
D = np.array([[4.30, .600, -.665, -1.165, 2.7], [4.60, .640, -.60, -1.205, 2.8], [5.2, .665, -.45, -1.225, 2.9], [6.0, .690, -.35, -1.225, 3.0], [7.0, .710, -.30, -1.19, 3.1], [8.0, .715, -.30, -1.13, 3.0], [9.0, .705, -.30, -1.035, 2.8], [10.0, .690, -.30, -.92, 2.5], [11.0, .665, -.30, -.80, 2.3], [12.0, .635, -.30, -.69, 2.1], [12.9, .600, -.30, -.60, 2.0]]); DI = PC(D[:, 0], D[:, 1:])


def duct(s, m=72, inset=0., rake=.16):
    """closed outline of the intake at station s. The upper side follows the round belly with a small gap"""
    w, zt, zb, n = DI(np.clip(s, 4.30, 12.9)); w -= inset; zb += inset; a = np.linspace(-np.pi, np.pi, m, endpoint=False) - np.pi / 2; c = (zt + zb) / 2; h = (zt - zb) / 2 - 0; x = w * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / n); z = c + h * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (2 / n)
    top = -.02 - .640 * np.sqrt(np.clip(1 - (x / .86) ** 2, 0, 1)) - .035 - inset; k = np.clip((6.2 - s) / 1.4, 0, 1); z = np.where(z > top, z * (1 - k) + np.minimum(z, top) * k, z); st = s - rake * np.clip((z + .6) / .6, -1, .4) * np.clip((5.4 - s) / 1.0, 0, 1); return np.c_[x, st, z]


# ---- wings, tails: airfoil between a root and a tip
def foil(c, t, n=34, sharp=.0012, camber=0.):
    """thin symmetric profile (like NACA 64A204): from the trailing edge over the top to the leading edge and back below"""
    x = .5 - .5 * np.cos(np.linspace(0, np.pi, n)); x = x ** 1.15; y = t * (1.36 * np.sqrt(x) * (1 - x) ** .92 * (1 - .18 * x) * (1 + .55 * x)); y *= .5 * t / max(y.max(), 1e-9); cm = camber * 4 * x * (1 - x); X = np.r_[x[::-1], x[1:]]; Z = np.r_[(cm + y)[::-1], (cm - y)[1:]]; Z[0] += sharp / c; Z[-1] -= sharp / c; return X * c, Z * c


def wing(root, tip, n, thick=(.04, .04), camber=.0, bow=None, m=34, cap=True):
    """root, tip: (span position, s of the leading edge, chord, z). Returns grid span x profile"""
    g = []
    for i, t in enumerate(np.linspace(0, 1, n)):
        y, s, c, z = (np.array(root) * (1 - t) + np.array(tip) * t); X, Z = foil(c, thick[0] * (1 - t) + thick[1] * t, m, camber=camber); g.append(np.c_[np.full(len(X), y), s + X, z + Z])
    return np.array(g)


SWEEP = np.tan(np.radians(40)); LE = lambda y: 6.30 + SWEEP * y; TE = 11.27


# ---- canopy: s, half width of its foot, height of its top line
C = np.array([[2.95, .015, .432], [2.99, .105, .452], [3.06, .165, .492], [3.20, .238, .568], [3.40, .300, .668], [3.70, .360, .800], [4.00, .398, .910], [4.35, .425, 1.010], [4.75, .438, 1.072], [5.15, .440, 1.086], [5.55, .436, 1.062], [5.95, .424, 1.006], [6.30, .402, .930], [6.62, .372, .850]]); CI = PC(C[:, 0], C[:, 1:]); C0, C1 = 2.95, 6.62


def canopy_ring(s, m=36, off=0., a0=0.):
    """glass outline at station s from the right foot over the top to the left foot"""
    w, zt = CI(s); z0 = foot(s); a = np.linspace(a0, np.pi - a0, m); q = np.clip((s - 3.1) / .9, 0, 1); x = (w + off) * np.cos(a) * (1 + .045 * q * np.sin(a) ** .8); return np.c_[x, np.full(m, s), z0 + (max(zt - z0, .004) + off) * np.sin(a) ** (.94)]


def foot(s): return ring(s)[K0][1]


def glass_z(x, s): w, zt = CI(np.clip(s, C0, C1)); z0 = foot(np.clip(s, C0, C1)); return z0 + max(zt - z0, 0) * max(0, 1 - (x / max(w, 1e-4)) ** 2) ** .47
