"""Effects of the F-16: smoke that is lit by the sun, fire, gun flash, tracers, missile trail, explosions, afterburner.
Everything is made from numbers. Fire is white-yellow-orange. Pictures are linear light, colours in the order red, green, blue."""
import numpy as np, cv2, os, zlib
S = 176                                                                                                            # size of one smoke puff


def cloud_noise(n, seed, a=1.9, lo=1.5):
    """soft 3D noise with details of all sizes"""
    r = np.random.default_rng(seed); f = np.fft.fftfreq(n) * n; z = np.fft.rfftfreq(n) * n; k = np.sqrt(f[:, None, None] ** 2 + f[None, :, None] ** 2 + z[None, None] ** 2); q = np.fft.irfftn(np.fft.rfftn(r.standard_normal((n, n, n))) * np.where(k < lo, 0, 1 / np.maximum(k, 1) ** a) * np.exp(-(k / (n * .38)) ** 4), (n, n, n)); return (q / q.std()).astype(np.float32)


def puff(seed, n=96, dens=9., lump=.34):
    """one smoke puff, looked at along z: [see-through, light from +x -x +y -y front back, heat]"""
    g = (np.arange(n) + .5) / n * 2 - 1; X, Y, Z = np.meshgrid(g, g, g, indexing='ij'); q = cloud_noise(n, seed, 1.75); b = cloud_noise(n, seed + 500, 1.6, 2.5); r = np.sqrt(X ** 2 + Y ** 2 + Z ** 2); bil = 1 - np.abs(b) * .9
    d = np.clip((.66 - r + lump * (.20 * q + .34 * bil)) * 3.4, 0, 1) * np.clip((1.0 - r) * 5, 0, 1); d *= np.clip(.75 + .25 * q, .1, 1.5); s = d * dens * 2 / n; cum = lambda a, ax, rev: (np.flip(np.cumsum(np.flip(a, ax), ax), ax) if rev else np.cumsum(a, ax)) - a * .5
    lit = lambda t: .62 * np.exp(-t * .9) + .26 * np.exp(-t * .28) + .12 * np.exp(-t * .08); L = [lit(cum(s, 0, True)), lit(cum(s, 0, False)), lit(cum(s, 1, True)), lit(cum(s, 1, False)), lit(cum(s, 2, False)), lit(cum(s, 2, True))]
    T = np.exp(-cum(s, 2, False)); w = T * (1 - np.exp(-s)); A = w.sum(2); o = [A] + [(w * l).sum(2) / np.maximum(A, 1e-4) for l in L] + [(w * np.clip(1.12 - r * 1.25 + .16 * q + .15 * bil, 0, 1)).sum(2) / np.maximum(A, 1e-4)]
    o = np.stack([cv2.resize(cv2.GaussianBlur(np.flipud(x.T).astype(np.float32), (0, 0), .6), (S, S), interpolation=cv2.INTER_CUBIC) for x in o], -1); o[..., 0] = np.clip(o[..., 0], 0, 1); return o.astype(np.float32)


_P = {}


def puffs(path=None, k=14):
    if 'a' not in _P:
        f = path or os.environ.get('PUFFS', '/tmp/puffs.npy')
        if os.path.exists(f): _P['a'] = np.load(f)
        else: _P['a'] = np.stack([puff(i * 11 + 3) for i in range(k)]); np.save(f, _P['a'])
    return _P['a']


def heat(h):
    """glow colour of fire: h = 0 cold ... 1 very hot"""
    h = np.clip(h, 0, 1.2)[..., None]; k = np.clip(h * 1.25 - .25, 0, 1); c = np.array([1., .36, .030]) * (1 - k) + np.array([1., .66, .16]) * k; return c * np.clip(h, 0, 1.2) ** 2.6


class View:
    """one picture to paint effects on. depth = distance of what is already there (metres, big = sky)"""
    def __init__(s, img, depth, cam, sun=(.4, -.5, .75), sky=(.30, .38, .50), sunc=(3.0, 2.8, 2.5)):
        s.I, s.Z = img, depth; s.h, s.w = img.shape[:2]; s.p, s.r, s.u, s.b, s.f = [np.asarray(x, float) for x in cam]; d = np.asarray(sun, float); s.sun = d / np.linalg.norm(d); s.sky, s.sunc = np.array(sky), np.array(sunc); s.ls = np.array([s.sun @ s.r, s.sun @ s.u, s.sun @ s.b]); s.L = []

    def proj(s, P): q = np.asarray(P, float) - s.p; x, y, z = q @ s.r, q @ s.u, -(q @ s.b); k = s.f / np.maximum(z, 1e-3); return s.w / 2 + x * k, s.h / 2 - y * k, z
    def add(s, P, r, op=1., col=(.8, .8, .8), hot=0., gain=6., k=0, rot=0., soft=1., stretch=None, amb=1.): s.L.append((np.asarray(P, float), float(r), float(op), np.asarray(col, float), float(hot), float(gain), int(k), float(rot), soft, stretch, amb))

    def paint(s):
        """draws all puffs from far to near"""
        A = puffs(); q = []
        for t in s.L: x, y, z = s.proj(t[0]); q.append((z, x, y, t))
        for z, x, y, (P, r, op, col, hot, gain, k, rot, soft, st, amb) in sorted(q, key=lambda a: -a[0]):
            if z < .15 or op < .004: continue
            R = r * s.f / z; ang = rot; sx = sy = 1.
            if st is not None: a, b, _ = s.proj(P + np.asarray(st, float)); v = np.array([a - x, b - y]); l = np.hypot(*v); ang = -np.arctan2(v[1], v[0]); sx = 1 + l / max(R, 1e-3)
            R2 = R * max(sx, sy); x0, x1, y0, y1 = int(max(0, x - R2 - 1)), int(min(s.w, x + R2 + 2)), int(max(0, y - R2 - 1)), int(min(s.h, y + R2 + 2))
            if x1 - x0 < 1 or y1 - y0 < 1: continue
            if R < .7: op *= (R / .7) ** 2; R = .7
            c, w = np.cos(ang), np.sin(ang); m = S / 2 / R; M = np.array([[c * m / sx, -w * m / sx, 0], [w * m / sy, c * m / sy, 0]]); M[:, 2] = S / 2 - M[:, :2] @ np.array([x - x0, y - y0]); T = cv2.warpAffine(A[k % len(A)][..., :4], M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=0); U = cv2.warpAffine(A[k % len(A)][..., 4:], M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderValue=0)
            a = T[..., 0]; a = 1 - (1 - np.clip(a, 0, .999)) ** op if op > 1 else a * op; Z = s.Z[y0:y1, x0:x1]; a = a * np.clip((Z - z + r * .5 * soft) / (r * soft + 1e-6), 0, 1)
            lx, ly, lz = s.ls[0] * c - s.ls[1] * w, s.ls[0] * w + s.ls[1] * c, s.ls[2]; l = (T[..., 1] * max(lx, 0) ** 2 + T[..., 2] * max(-lx, 0) ** 2 + T[..., 3] * max(ly, 0) ** 2 + U[..., 0] * max(-ly, 0) ** 2 + U[..., 1] * max(lz, 0) ** 2 + U[..., 2] * max(-lz, 0) ** 2)
            C = col * (l[..., None] * s.sunc * .92 + s.sky * amb * (.55 + .45 * U[..., 1:2])); e = 0.
            if hot > 0: hh = np.clip(U[..., 3] * 1.5 * hot + (hot - .85) * .7, 0, 1.2); e = heat(hh) * gain; C = C * (1 - .80 * np.clip(hh * 1.6, 0, 1))[..., None]
            J = s.I[y0:y1, x0:x1]; J *= (1 - a)[..., None]; J += a[..., None] * (C + e)
        s.L = []

    def glow(s, P, r, col, e, hide=.4, core=.18):
        """soft light ball (added on top)"""
        x, y, z = s.proj(P)
        if z < .1: return
        R = r * s.f / z; q = 3.2; x0, x1, y0, y1 = int(max(0, x - q * R)), int(min(s.w, x + q * R + 1)), int(max(0, y - q * R)), int(min(s.h, y + q * R + 1))
        if x1 <= x0 or y1 <= y0: return
        X, Y = np.meshgrid(np.arange(x0, x1) - x, np.arange(y0, y1) - y); d = np.sqrt(X * X + Y * Y) / max(R, .5); g = np.exp(-d * d / (2 * core * core)) + .16 * np.exp(-d * 2.2) * np.clip(1 - d / q, 0, 1); i, j = int(np.clip(x, 0, s.w - 1)), int(np.clip(y, 0, s.h - 1)); v = np.clip((s.Z[y0:y1, x0:x1] - z + r * .3) / (r * .6), hide, 1); s.I[y0:y1, x0:x1] += (g * v * e)[..., None] * np.asarray(col, float)

    def streak(s, a, b, wide, col, e, tail=1.):
        """bright line from a (tail) to b (head), wide in metres: tracers, sparks, bits that fly off"""
        n = max(np.linalg.norm(np.asarray(b, float) - a), 1e-6); (xa, ya, za), (xb, yb, zb) = s.proj(a), s.proj(b)
        if za < .2 and zb < .2: return
        if za < .2 or zb < .2:
            t = np.clip((.25 - za) / (zb - za), 0, 1); m = np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t
            if za < .2: xa, ya, za = s.proj(m)
            else: xb, yb, zb = s.proj(m)
        if max(xa, xb) < -50 or min(xa, xb) > s.w + 50 or max(ya, yb) < -50 or min(ya, yb) > s.h + 50: return
        w = max(.55, wide * s.f / max(min(za, zb), .3)); k = min(1., wide * s.f / max(min(za, zb), .3) / .55) ** .5; pad = w * 4 + 2; x0, x1, y0, y1 = int(max(0, min(xa, xb) - pad)), int(min(s.w, max(xa, xb) + pad)), int(max(0, min(ya, yb) - pad)), int(min(s.h, max(ya, yb) + pad))
        if x1 <= x0 or y1 <= y0: return
        X, Y = np.meshgrid(np.arange(x0, x1).astype(np.float32), np.arange(y0, y1).astype(np.float32)); vx, vy = xb - xa, yb - ya; L = vx * vx + vy * vy + 1e-6; t = np.clip(((X - xa) * vx + (Y - ya) * vy) / L, 0, 1); d = np.hypot(X - xa - vx * t, Y - ya - vy * t) / w; z = 1 / ((1 - t) / za + t / zb); v = (s.Z[y0:y1, x0:x1] > z).astype(np.float32); g = (np.exp(-d * d * 1.6) + .10 * np.exp(-d * .9)) * (t ** tail) * v * e * k; s.I[y0:y1, x0:x1] += g[..., None] * np.asarray(col, float)


ORANGE, YELLOW, WHITE = (1., .52, .14), (1., .74, .34), (1., .90, .70)
nr = lambda *k: np.random.default_rng(zlib.crc32(repr(k).encode()))
unit = lambda v: np.asarray(v, float) / (np.linalg.norm(v) + 1e-9)


def gun_flash(v, muzzle, fwd, f, right=(1, 0, 0), up=(0, 0, 1), size=1.):
    """flash of one film frame in front of the six barrels: a gas ball, a long tongue and side jets"""
    r = nr('gun', f); m, d = np.asarray(muzzle, float), unit(fwd); right, up = unit(right), unit(up); s = size * r.uniform(.8, 1.2)
    v.glow(m + d * .12 * s, .34 * s, ORANGE, .9, .25, .30)
    for i in range(16): t = i / 15; q = r.normal(0, .020 + .055 * np.sin(t * 3.1), 2) * s; v.add(m + d * (.02 + 1.05 * t ** 1.25 * s) + right * q[0] + up * q[1], (.045 + .15 * np.sin(np.pi * min(1, t * .85 + .12)) ** 1.2) * s, .55 * (1 - t * .75), (.25, .22, .2), 1.08 - .42 * t, 7 * (1 - .5 * t), r.integers(99), r.uniform(0, 6.28), stretch=d * (.08 + .22 * t) * s)
    for a in np.linspace(0, 6.28, 6)[:-1] + r.uniform(0, 1.2): e = right * np.cos(a) + up * np.sin(a); [v.add(m + d * (.06 + .10 * t) + e * (.04 + .22 * t) * s, .05 * (1 + t) * s, .30 * (1 - t), (.25, .22, .2), .95 - .3 * t, 5, r.integers(99), r.uniform(0, 6.28), stretch=e * .10 * s) for t in (.2, .6)]
    v.glow(m + d * .05, .085 * s, WHITE, 6, 0, .4); [v.streak(m + d * .1, m + d * r.uniform(.8, 2.4) + (right * r.normal() + up * r.normal()) * .16, .0035, YELLOW, r.uniform(6, 16), .3) for _ in range(9)]


def burn_trail(v, pts, ages, r0, grow, life, op, col=(.86, .87, .88), seed=0, jit=.25, hot=None, soft=1.):
    """smoke trail through the points pts (n x 3) with the age of every point in seconds"""
    pts = [np.asarray(p, float) for p in pts]
    for i, (p, a) in enumerate(zip(pts, ages)):
        if a < 0 or a > life: continue
        q = nr('tr', seed, i); rad = r0 + grow * (1 - np.exp(-a * 1.6)) * (1 + .35 * q.normal() * .6); d = q.normal(0, 1, 3) * jit * rad; h = hot(a) if hot else 0; v.add(np.asarray(p) + d, rad, op * (1 - a / life) ** .8 * min(1., .35 + a * 9), col, h, 16, q.integers(99), q.uniform(0, 6.28) + a * .3 * q.choice([-1, 1]), soft, (pts[i + 1] - p) * 1.1 if i + 1 < len(pts) and np.linalg.norm(pts[i + 1] - p) > rad * .7 else None)


def rocket(v, tail, back, f, size=1.):
    """burning rocket motor: white hot jet with bright knots"""
    r = nr('rk', f); t0, b = np.asarray(tail, float), unit(back); v.glow(t0 + b * .25 * size, 1.5 * size, ORANGE, .9, .15, .20); v.glow(t0 + b * .10 * size, .26 * size, WHITE, 9, 0, .36)
    for i in range(20): t = i / 19; v.add(t0 + b * (.04 + 2.5 * t ** 1.2) * size + r.normal(0, .018 * (1 + 2 * t), 3) * size, (.055 + .13 * np.sin(np.pi * min(1, .10 + t * .7))) * size, .75 * (1 - t * .7), (.4, .38, .35), 1.15 - .5 * t, 9 * (1 - .6 * t), r.integers(99), r.uniform(0, 6.28), stretch=b * .16 * size)
    [v.streak(t0 + b * r.uniform(1, 4) * size + r.normal(0, .14, 3) * size, t0 + b * r.uniform(.4, .9) * size, .006 * size, YELLOW, r.uniform(3, 9), .5) for _ in range(8)]


def afterburner(v, nozzle, back, f, power=1., r0=.36, n=34):
    """long blue-orange flame with standing knots"""
    r = nr('ab', f); p, b = np.asarray(nozzle, float), unit(back); fl = r.uniform(.92, 1.08); L = 5.2 * power * fl
    for i in range(n): t = (i + r.uniform(0, 1)) / n; k = .5 + .5 * np.cos(t * L / .62 * 2 * np.pi); R = r0 * (1.0 - .55 * t) * (.86 + .14 * k); c = np.array([.20, .30, 1.]) * (1 - t) ** 4 * .22 + np.array([1., .47, .12]) * (.36 + 1.0 * t * (1 - t)); v.glow(p + b * (t * L - .1), R * 1.5, c, (.62 * (1 - t) ** 1.2 + .5 * k * (1 - t) ** 2) * power * .85, 0, .42)
    [v.glow(p + b * (.36 + .62 * i), .30 * (1 - .10 * i), (1., .76, .40), 1.7 * .74 ** i * power * fl, 0, .30) for i in range(6)]; v.glow(p + b * .8, 2.6, (1., .55, .22), .22 * power, .2, .5)


def blast(v, c, t, R=6., seed=0, ground=False, smoke=(.20, .195, .19), wind=(0, 0, 0), dust=(.52, .45, .36), n=110, life=5., fire=1.):
    """explosion at the point c, t seconds after it started. R = size of the fire ball in metres"""
    if t < 0: return
    c, wind = np.asarray(c, float), np.asarray(wind, float); r = nr('bl', seed); T = (R / 6) ** .5; up = np.array([0, 0, 1.])
    if t < .16 * T:                                                                                                     # first flash: small hot core and uneven rays, no plain ball
        k = 1 - t / (.16 * T); v.glow(c, R * (1.0 + 5 * t / T), WHITE, 3.2 * k, .5, .10); rf = nr('fl', seed)
        for i in range(34): d = unit(rf.normal(size=3) + (up * .8 if ground else 0)); l = R * rf.uniform(.35, 1.25) * (.55 + 4 * t / T); v.streak(c + d * l, c + d * l * .05, R * rf.uniform(.03, .10), YELLOW, 2.6 * k, .8)
    if t < 1.1 * T: v.glow(c + up * t * R * .5, R * 2.4, ORANGE, .55 * (1 - t / (1.1 * T)) ** 1.5, .45, .30)
    D = r.normal(size=(n, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; sp = r.uniform(.25, 1., n) ** .55; tw = r.uniform(-1, 1, n); K = r.integers(0, 99, n); cool = r.uniform(.65, 1.5, n) * T * (1.35 if ground else 1); rad = r.uniform(.24, .46, n) * R; q = 1 - np.exp(-(t + .035 * T) / (.15 * T))
    if ground: D[:, 2] = np.abs(D[:, 2]) * 1.15 + .06
    for i in range(n):
        p = c + D[i] * sp[i] * R * 1.02 * (q + .16 * t / T) + wind * t + up * (R * .20 * t / T if ground else R * .06 * t / T) * (1.6 - sp[i]); g = rad[i] * (.40 + .75 * q + .24 * t / T); h = (1.12 - t / cool[i] * .95) * fire; a = np.clip((1 - t / (life * T * r.uniform(.8, 1.1))) * 2.0, 0, 1); v.add(p, g, .92 * a, np.array(smoke) * (.8 + .4 * r.uniform()), max(0, h), 4.6, K[i], tw[i] * (3 + t * .25), .7)
    for i in range(int(26 * fire)):                                                                                        # glowing bits with little smoke tails
        d = unit(r.normal(size=3) + (up * .9 if ground else 0)); s0 = R * r.uniform(3.0, 7.) / T; w = np.exp(-t * 1.5 / T); pos = lambda x: c + d * s0 * (1 - np.exp(-x * 1.5 / T)) / 1.5 * T + wind * x - up * 4.9 * x * x * .8; e = 1 - t / (1.6 * T)
        if e > 0: v.streak(pos(max(0, t - .05)), pos(t), .012 * R / 3, YELLOW, 9 * e, .6)
        if i % 3 == 0: [v.add(pos(x), R * (.030 + .075 * (t - x) / T) * (.8 + .4 * ((j * 37 + i * 11) % 10) / 10), .42 * np.clip(1 - (t - x) / (1.5 * T), 0, 1), np.array(smoke) * 1.7, max(0, .8 - (t - x) * 4), 5, K[(i + j) % n], tw[j % n] * 3) for j, x in enumerate(np.linspace(max(0, t - 1.5 * T), t, 30)) if t - x < 1.5 * T]
    if ground:                                                                                                       # ring of dust along the ground, dirt column
        for i in range(170):
            a = r.uniform(0, 6.283); e = np.array([np.cos(a), np.sin(a), 0]); s1 = r.uniform(.25, 1.) ** .8; x = R * 3.6 * s1 * (1 - np.exp(-t / (.42 * T))); g = R * r.uniform(.09, .34) * (.35 + 1.0 * (1 - np.exp(-t / (.5 * T))) + .16 * t / T); v.add(c + e * x + up * g * r.uniform(.2, 1.5) * (1.1 - s1 * .6) + wind * t, g, .60 * np.clip(1.25 - t / (life * 1.2 * T), 0, 1) * min(1, t * 12 / T), np.array(dust) * r.uniform(.85, 1.1), 0, 0, K[i % n], tw[i % n] * 3, .9)
        for i in range(17):                                                                                                # fingers of dirt that shoot up and fall back
            a = r.uniform(0, 6.283); l = r.uniform(0, .75) ** 1.3; d = unit([np.cos(a) * l, np.sin(a) * l, 1]); s0 = R * r.uniform(1.5, 4.6) * (1.15 - .5 * l) / T; dark = r.uniform(.42, .85)
            for j in range(11): u = (j + .6) / 11; te = t * (.35 + .65 * u); z = s0 * u * (1 - np.exp(-te * 1.5 / T)) / 1.5 * T; q_ = c + d * z + wind * t - up * 2.2 * (t * u) ** 2; g = R * (.17 - .105 * u) * (.55 + .8 * min(1, t / T) + .10 * t / T) * (.8 + .4 * ((i * 7 + j * 5) % 10) / 10); v.add(q_, g, .62 * np.clip(1.5 - t / (.75 * T), 0, 1) * min(1, t * 14 / T) * (1 - .45 * u), np.array(dust) * dark, max(0, .75 - t * 2.4 / T) * (1 - u) * fire, 4.5, K[(i * 3 + j) % n], tw[(i + j) % n] * 3, .8, stretch=d * g * 1.1)


def finish(I, bloom=.10, sigma=(3, 9, 30)):
    """camera lens: bright light spreads softly"""
    b = np.clip(I - 1.0, 0, 30); o = I.copy(); h, w = I.shape[:2]
    for s, k in zip(sigma, (.5, .32, .18)): q = cv2.resize(b, (w // 4, h // 4), interpolation=cv2.INTER_AREA) if s > 6 else b; q = cv2.GaussianBlur(q.astype(np.float32), (0, 0), s * w / 1280 / (4 if s > 6 else 1)); o += (cv2.resize(q, (w, h)) if s > 6 else q) * k * bloom * 4
    return o


if __name__ == '__main__':                                                                                          # test sheet
    import sys; from develop import develop; cv2.setNumThreads(4); W, H = 640, 400; cam = ((0, -30, 4), (1, 0, 0), (0, 0, 1), (0, -1, 0), 800.); O = []
    def shot(f, bg=(.36, .52, .80), z=1e5): I = np.ones((H, W, 3), np.float32) * np.array(bg, np.float32); Z = np.full((H, W), z, np.float32); v = View(I, Z, cam); f(v); v.paint(); O.append((np.clip(develop(finish(v.I)[..., ::-1].astype(np.float32).copy(), 1.), 0, 1) * 255).astype(np.uint8))
    c = (0, 0, 4)
    for t in (.03, .12, .4, 1.2): shot(lambda v: blast(v, c, t, 5.))
    G = lambda v: v.Z.__setitem__(slice(None), 1e5)
    for t in (.06, .3, 1.0, 2.6): shot(lambda v: blast(v, (0, 30, -2), t, 9., ground=True))
    def g(v): v.p = np.array([-2.2, -2.4, .9]); b = unit(v.p - np.array([0, 1.1, .1])); v.r = unit(np.cross([0, 0, 1], b)); v.u = np.cross(b, v.r); v.b = b; v.ls = np.array([v.sun @ v.r, v.sun @ v.u, v.sun @ v.b]); gun_flash(v, (0, 0, 0), (0, 1, 0), 3)
    shot(g); 
    def m(v): p = np.array([[-14 + i * .25, 0, 4 + .3 * np.sin(i * .05)] for i in range(100)]); burn_trail(v, p, [(100 - i) * .02 for i in range(100)], .12, .55, 3., .6); rocket(v, p[-1], (-1, 0, 0), 2, 1.)
    shot(m); shot(lambda v: afterburner(v, (-6, -12, 4), (1, 0, 0), 1), (.2, .3, .5)); shot(lambda v: [v.add((-8 + i * 5.4, 0, 4), 2.6, 1, (.85,) * 3, 0, 0, i, 0) for i in range(4)])
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(O[i:i + 4]) for i in range(0, 12, 4)]))
