"""Master surface of the R34 GT-R body as an implicit function (metres).

x = rearward (0 at the front axle, 2.665 at the rear axle), y = car's right, z = up.
F(p) < 0 inside the car.  Every body panel is trimmed out of this one surface, so
reflections run smoothly across the panel gaps like they do on the real car.
"""
import numpy as np
from scipy.interpolate import RectBivariateSpline, PchipInterpolator, CubicSpline
from scipy.ndimage import gaussian_filter1d

FRONT_AXLE, REAR_AXLE = 0.0, 2.665
WHEEL_R = 0.334


def sstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)


def smax(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k
    return np.maximum(a, b) + h * h * h * k / 6.0


def smin(a, b, k):
    return -smax(-a, -b, k)


def lut(pts, sigma, lo=-1.5, hi=4.5, n=12001):
    """piecewise-linear profile with every corner rounded by `sigma` metres"""
    pts = np.array(pts, float)
    g = np.linspace(lo, hi, n)
    v = gaussian_filter1d(np.interp(g, pts[:, 0], pts[:, 1]), sigma / (g[1] - g[0]), mode='nearest')
    return lambda q: np.interp(q, g, v)


# --------------------------------------------------------------- body side
_SX = np.array([-.60, -.30, 0, .35, .60, 1.2, 1.8, 2.2, 2.65, 3.1, 3.5, 3.75])
_SZ = np.array([.10, .20, .32, .45, .58, .70, .80, .88, .96])
_SY = np.array([
    [.800, .822, .832, .838, .838, .828, .806, .778, .742],
    [.802, .833, .848, .856, .857, .847, .822, .790, .752],
    [.804, .838, .855, .864, .867, .858, .832, .799, .758],
    [.800, .838, .856, .866, .869, .861, .838, .806, .765],
    [.796, .836, .854, .864, .868, .861, .840, .811, .772],
    [.796, .836, .854, .864, .868, .862, .843, .815, .777],
    [.796, .836, .854, .864, .868, .863, .846, .819, .781],
    [.800, .838, .856, .867, .871, .866, .849, .822, .785],
    [.800, .840, .858, .869, .873, .868, .851, .824, .787],
    [.790, .830, .850, .861, .865, .860, .842, .815, .778],
    [.762, .806, .828, .839, .843, .837, .818, .790, .754],
    [.720, .775, .800, .812, .816, .808, .788, .760, .724]])
_side = RectBivariateSpline(_SX, _SZ, _SY, kx=3, ky=3)

ARCH_F = (0.018, 0.338, 0.363)   # centre x, centre z, radius
ARCH_R = (2.650, 0.330, 0.345)


def Ys(x, z):
    y = _side.ev(x, z)
    # flared front wing and the rear haunch
    y = y + .0225 * np.exp(-((x - .02) / .33) ** 2) * np.exp(-((z - .54) / .20) ** 2)
    y = y + .0205 * np.exp(-(np.where(x < 2.62, (x - 2.62) / .33, (x - 2.62) / .42)) ** 2) * np.exp(-((z - .56) / .21) ** 2)
    # pressed line along the doors
    f = sstep(x, .40, .52) * (1 - sstep(x, 2.14, 2.36))
    y = y - .0055 * sstep(z, .5095, .5155) * (1 - sstep(z, .52, .66)) * f
    # rolled lips round both arches
    for cx, cz, r in (ARCH_F, ARCH_R):
        d = np.hypot(x - cx, z - cz) - r
        y = y + .0045 * np.exp(-np.clip(d, 0, 1) / .016) * (z > .10)
    return y


# --------------------------------------------------------------- bonnet, wing tops, boot deck
_zc = PchipInterpolator(
    [-1.0, -.90, -.80, -.72, -.60, -.40, -.10, .20, .45, .70, 1.2, 2.2, 2.7, 3.0, 3.25, 3.45, 3.60, 3.68, 3.80, 4.2],
    [.620, .660, .701, .729, .761, .803, .851, .893, .923, .944, .955, .966, .968, .966, .963, .962, .958, .945, .905, .74])


def Zt(x, y):
    a = np.abs(y)
    z = _zc(x)
    crown = .040 - .010 * sstep(x, .9, 2.3)
    z = z - crown * (a / .72) ** 2.4
    # raised centre section of the bonnet
    edge = .425 + .10 * sstep(x, -.80, .55)
    f = sstep(x, -.83, -.35) * (1 - sstep(x, .9, 1.2))
    z = z + (.014 * f) * (1 - sstep(a, edge - .085, edge + .03))
    return z


# --------------------------------------------------------------- nose
_nose_z = lut([(-1, -.820), (.12, -.836), (.165, -.850), (.2450, -.8605), (.2475, -.868), (.392, -.8765),
               (.3965, -.8695), (.50, -.8695), (.535, -.868), (.5415, -.862), (.560, -.835), (.575, -.822),
               (.64, -.812), (.69, -.796), (.74, -.768), (.80, -.71), (.95, -.5)], .0024)
_nose_y = CubicSpline([0, .15, .30, .45, .58, .68, .76, .83, .92, 1.1],
                      [0, .0045, .017, .043, .083, .133, .200, .290, .46, .9], bc_type=((1, 0.0), 'not-a-knot'))


def Xf(y, z):
    return _nose_z(z) + _nose_y(np.minimum(np.abs(y), 1.1))


# --------------------------------------------------------------- tail
_tail_z = lut([(-1, 3.65), (.12, 3.660), (.22, 3.680), (.300, 3.700), (.3030, 3.7105), (.40, 3.724), (.50, 3.731), (.578, 3.729),
               (.590, 3.716), (.604, 3.698), (.625, 3.688), (.66, 3.682), (.80, 3.670), (.90, 3.655), (.95, 3.640), (1.1, 3.56)], .0032)
_tail_y = CubicSpline([0, .20, .40, .55, .65, .74, .82, .92, 1.1],
                      [0, .006, .027, .070, .116, .190, .295, .48, .95], bc_type=((1, 0.0), 'not-a-knot'))


def Xr(y, z):
    return _tail_z(z) - _tail_y(np.minimum(np.abs(y), 1.1))


# --------------------------------------------------------------- greenhouse
_gy = CubicSpline([.80, .93, 1.02, 1.12, 1.22, 1.30, 1.42], [.788, .748, .708, .656, .594, .536, .43])
_gx = PchipInterpolator([.3, .75, 1.3, 1.9, 2.4, 2.9, 3.3], [-.010, 0, .004, .000, -.016, -.045, -.08])
_roof = CubicSpline([.6, 1.0, 1.30, 1.60, 1.90, 2.15, 2.5], [1.205, 1.282, 1.317, 1.333, 1.329, 1.306, 1.243])


def Yg(x, z):
    return _gy(np.clip(z, .7, 1.5)) + _gx(np.clip(x, .3, 3.3))


def G_side(x, y, z):
    return (np.abs(y) - Yg(x, z)) * .86


def G_screen(x, y, z):
    a = np.abs(y) / .687
    X = .548 + 1.69 * (z - .95) + .16 * a ** 2 - .22 * (z - 1.12) * (1.30 - z) * 0
    return (X - x) * .51


def G_roof(x, y, z):
    a = np.abs(y)
    return (z - (_roof(np.clip(x, .6, 2.5)) - .036 * (a / .50) ** 2.2))


def G_back(x, y, z):
    a = np.abs(y) / .6
    X = 2.905 - 2.28 * (z - .960) - .085 * a ** 2 - .55 * (z - .96) * (1.31 - z)
    return (x - X) * .40


def green(x, y, z):
    s = G_side(x, y, z)
    r = smax(G_roof(x, y, z), G_screen(x, y, z), .035)
    r = smax(r, G_back(x, y, z), .06)
    return np.maximum(smax(r, s, .060), .87 - z)


def lower(x, y, z):
    a = np.abs(y)
    s = a - Ys(x, z)
    t = z - Zt(x, a)
    kt = .11 - .035 * sstep(x, .3, .7) * (1 - sstep(x, 2.2, 2.6))
    b = smax(s, t, kt)
    f = Xf(a, z) - x
    b = smax(b, f, .085)
    return smax(b, x - Xr(a, z), .10)


def F(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    k = .012 + .075 * sstep(x, 2.15, 2.75)
    return smin(lower(x, y, z), green(x, y, z), k)


def normal(p, e=.0012, fn=None):
    fn = fn or F
    g = np.empty_like(p)
    for i in range(3):
        d = np.zeros(3)
        d[i] = e
        g[..., i] = fn(p + d) - fn(p - d)
    return g / (np.linalg.norm(g, axis=-1, keepdims=True) + 1e-12)


def raycast(o, d, tmax, step=.02, fn=None, it=22):
    """first outside->inside crossing along o + t d ; returns points and hit mask"""
    fn = fn or F
    o = np.asarray(o, float)
    d = np.broadcast_to(np.asarray(d, float), o.shape)
    n = len(o)
    t0 = np.zeros(n)
    hit = np.zeros(n, bool)
    lo, hi = np.zeros(n), np.zeros(n)
    prev = fn(o)
    act = np.arange(n)
    t = 0.0
    while t < tmax and len(act):
        t += step
        v = fn(o[act] + t * d[act])
        c = (v <= 0) & (prev[act] > 0)
        idx = act[c]
        lo[idx], hi[idx], hit[idx] = t - step, t, True
        prev[act] = v
        act = act[~c]
    h = np.where(hit)[0]
    a, b = lo[h], hi[h]
    for _ in range(it):
        m = .5 * (a + b)
        v = fn(o[h] + m[:, None] * d[h]) > 0
        a, b = np.where(v, m, a), np.where(v, b, m)
    t0[h] = .5 * (a + b)
    return o + t0[:, None] * d, hit


# --------------------------------------------------------------- the reference photo's camera
class Photo:
    def __init__(self, path):
        c = np.load(path)
        self.cam, self.M, self.f = c['cam'], c['M'], float(c['f'])
        self.cx, self.cy = float(c['cx']), float(c['cy'])

    def ray(self, px):
        px = np.atleast_2d(np.asarray(px, float))
        d = np.stack([(px[:, 0] - 960 - self.cx) / self.f, (px[:, 1] - 540 - self.cy) / self.f,
                      np.ones(len(px))], 1) @ self.M
        return d / np.linalg.norm(d, axis=1, keepdims=True)

    def project(self, P):
        q = (np.atleast_2d(P) - self.cam) @ self.M.T
        return np.stack([960 + self.cx + self.f * q[:, 0] / q[:, 2], 540 + self.cy + self.f * q[:, 1] / q[:, 2]], 1)

    def cast(self, px, start=4.0, fn=None):
        d = self.ray(px)
        return raycast(self.cam + start * d, d, 8.0, step=.02, fn=fn)


def GREEN(p):
    return green(p[..., 0], p[..., 1], p[..., 2])


def LOWER(p):
    return lower(p[..., 0], p[..., 1], p[..., 2])
