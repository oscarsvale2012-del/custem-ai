"""python film.py work_dir shot first last step out_dir    puts together: moving clouds + jet + effects.   Needs the pictures of film_render.py"""
import sys, os, subprocess, numpy as np, cv2, OpenEXR
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots as X, fx
from develop import develop
W, H = X.W, X.H; AZ, EL = 230., 48.; SUN = np.array([np.cos(np.radians(EL)) * np.sin(np.radians(AZ)), np.cos(np.radians(EL)) * np.cos(np.radians(AZ)), np.sin(np.radians(EL))])


def load(p):
    c = {}; [c.update({k: v.pixels for k, v in q.channels.items()}) for q in OpenEXR.File(p).parts]; a = c['ViewLayer.Combined'].astype(np.float32); return a[..., :3], np.clip(a[..., 3:4], 0, 1), c['ViewLayer.Depth.Z'].astype(np.float32)


def rot(ax, d): c, s = np.cos(np.radians(d)), np.sin(np.radians(d)); return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), 'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[ax]
def attitude(shot, f): t = f / X.FPS; bank = {'A': 10 - 9 * t, 'B': 6 + 2 * t, 'C': -5 + 3.5 * t, 'D': 3 + t, 'E': -6 + 2 * t}[shot]; return rot('z', 0) @ rot('x', {'C': -1.5}.get(shot, 1.)) @ rot('y', bank + .6 * np.sin(t * 2.2))


def clouds(work, shot, fr, cams):
    """the sky behind every picture, seen by a camera that really flies over the clouds"""
    q = np.radians(128 - AZ); rows = []; D = {'A': 0, 'B': 40, 'C': 70, 'D': 20, 'E': 55}[shot]; hd = np.radians({'A': 0, 'B': 0, 'C': 0, 'D': 0, 'E': 0}[shot])
    def m(v): x, y, z = v; return (x * np.cos(q) + y * np.sin(q), z, -x * np.sin(q) + y * np.cos(q))
    for f, c in zip(fr, cams):
        R = attitude(shot, f); p = (R @ c[:3] + np.array([0, X.SPEED * f / X.FPS, 0])) / 1000 + np.array([D * .13, D * .1, 0]); rows.append([*(np.array(m(p)) + [0, {'A': 4.6, 'B': 4.9, 'C': 4.6, 'D': 4.7, 'E': 4.8}[shot], 0]), *m(R @ c[3:6]), *m(R @ c[6:9]), *m(R @ c[9:12]), c[12]])
    l = f'{work}/cam_{shot}_{fr[0]}.txt'; o = f'{work}/sky_{shot}_{fr[0]}.bin'; open(l, 'w').write('\n'.join(' '.join('%.7f' % v for v in r) for r in rows)); subprocess.run([os.environ['SKY'], o, str(W), '2', '4.9', '1', l, str(H)], check=True); return np.memmap(o, np.float32, 'r').reshape(-1, H, W, 3)


def tracers(v, f, muz, aim, f0=17, f1=54, speed=1050., wide=.045, near=0., ln=.011):
    """glowing 20 mm rounds; five start in every picture"""
    d = fx.unit(np.asarray(aim) - muz)
    for g in range(f0, min(f1, f + 1)):
        for k in range(5):
            r = fx.nr('tc', g, k); t = (f - g + 1 - (k + r.uniform()) / 5) / X.FPS; e = fx.unit(d + r.normal(0, .0022, 3))
            if 0 < t < 1.5 and speed * t > near: q = lambda x: muz + e * speed * x * (1 - .16 * x) - np.array([0, 0, 4.9]) * x * x; v.streak(q(max(near / speed, t - ln)), q(t), wide, (1., .60, .16), 7, .7)


def gun_smoke(v, f, muz, f0=17, f1=54):
    """thin grey gas that the wind pulls back along the body"""
    for g in range(max(f0, f - 8), min(f1, f + 1)):
        for k in range(9):
            r = fx.nr('gs', g, k); t = (f - g + (k + r.uniform()) / 9) / X.FPS; y = 1.0 + r.uniform(-.2, .5) - 9 * t - 45 * t * t; s = .06 + .95 * t; p = muz + np.array([-.10 - 1.0 * t + r.normal(0, .04 + .3 * t), y, .06 + .45 * t + r.normal(0, .04 + .3 * t)]); a = .13 * np.clip(1 - t / .34, 0, 1) ** 1.2 * min(1, t * 26)
            if a > .003: v.add(p, s, a, (.66, .66, .67), 0, 0, r.integers(99), r.uniform(0, 6.28), 1., np.array([0, .25 + 3.2 * t, 0]))


MUZ = np.array([-.7625, 2.40, .1972])
def scene(shot, f, I, Z, cam, work):
    v = fx.View(I, Z, (cam[:3], cam[3:6], cam[6:9], cam[9:12], cam[12]), SUN); noz = np.array([0, 8 - 14.38, .05]); back = np.array([0, -1., 0])
    if shot in 'ADE': fx.afterburner(v, noz, back, f, 1.0 if shot == 'A' else .8)
    if shot == 'B' and X.firing(f): fx.gun_flash(v, MUZ, (0, 1, 0), f, size=.95); tracers(v, f, MUZ, MUZ + np.array([0, 1000., 0]), wide=.03)
    if shot == 'B': gun_smoke(v, f, MUZ)
    if shot == 'D' and f >= X.FIRE:
        n, k = X.missile(f); tl = n - k * 3.02; P, A, d = [], [], []
        for g in np.arange(X.FIRE, f + .001, .05 if f < X.FIRE + 12 else .11):
            m, q = X.missile(g); a = (f - g) / X.FPS; p = m - q * 3.02 - np.array([0, X.SPEED * a, 0]) + np.array([-.5, 0, -.3]) * a
            if p[1] > -70 and g < X.FIRE + 44: P.append(p); A.append(a)
        fx.burn_trail(v, P, A, .085, .75, 2.6, .55, (.86, .87, .885), 5, .30, lambda a: max(0, .75 - a * 16))
        if f < X.FIRE + 44: fx.rocket(v, tl, -k, f, .85)
        hit = X.FIRE + 47; e, _ = X.missile(hit); fx.blast(v, e, (f - hit) / X.FPS, 15., 4, wind=(0, -60, 0), n=120)
    v.paint(); return v


def frame(shot, f, J, sky, cam, work):
    c, a, z = J; z = np.where(z > 1e4, 1e6, z); z = np.where(a[..., 0] < .35, 1e6, z); sky = sky.copy()
    if shot == 'C': return cockpit(f, c, a, z, sky, cam)
    I = c + sky * (1 - a); v = scene(shot, f, I, z.astype(np.float32), cam, work); I = v.I
    if shot in 'AD':                                                                                                     # hot air behind the engine bends the light
        P = [v.proj((0, -6.6 - k, .05)) for k in np.linspace(0, 16, 12)]; m = np.zeros((H, W), np.float32)
        for i, (x, y, d) in enumerate(P):
            if d > .5: cv2.circle(m, (int(np.clip(x, -9999, 9999)), int(np.clip(y, -9999, 9999))), max(1, int(min(900, (.45 + .05 * i) * v.f / d))), float(1 - i / 12), -1)
        m = cv2.GaussianBlur(m, (0, 0), 7) * (z > 1e5); r = np.random.default_rng(f); q = [cv2.GaussianBlur(cv2.resize(r.standard_normal((H // 10, W // 10)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 2) for _ in 'xy']; X_, Y_ = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)); I = cv2.remap(I, X_ + q[0] * m * 1.7, Y_ + q[1] * m * 1.7, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return I


def cockpit(f, c, a, z, sky, cam):
    """seen by the pilot: the cockpit is one picture that shakes, the world outside moves"""
    on = X.firing(f); s = X.shake(f, 1.) * (3.2 if on else .8); v = fx.View(sky, np.full((H, W), 1e6, np.float32), (cam[:3], cam[3:6], cam[6:9], cam[9:12], cam[12]), SUN); tg = np.array([14 - f * .20, 760., 10 + f * .05]); hit = 40; aim = np.array([14 - hit * .20, 760, 10 + hit * .05 + 2.2]); tracers(v, f, MUZ, aim, wide=.05, near=5., ln=.0035)
    if f < hit + 2: [v.streak(tg + np.array(p), tg + np.array(q), w, (1, 1, 1), 0) for p, q, w in ()]; drone(v, tg)
    fx.blast(v, tg if f < hit else np.array([14 - hit * .2, 760 - (f - hit) * 1.5, 10 + hit * .05]), (f - hit) / X.FPS, 17., 9, wind=(0, 0, 0), n=130)
    if on: r = fx.nr('cf', f); [v.add((-1.25 + r.normal(0, .12), 4.6 + r.uniform(0, 2), .42 + r.normal(0, .1)), .35, .10, (.7, .7, .7), 0, 0, r.integers(99), r.uniform(0, 6)) for _ in range(5)]
    v.paint(); g = fx.nr('cl', f).uniform(.5, 1.) if on else 0
    if on: v.glow((-1.1, 4.9, .10), .55, fx.ORANGE, .42 * g, 1, .4)
    M = np.array([[1.012, 0, s[0] - .006 * W], [0, 1.012, s[1] - .006 * H]], np.float32); c, a = cv2.warpAffine(c, M, (W, H), borderMode=cv2.BORDER_REPLICATE), cv2.warpAffine(a[..., 0], M, (W, H), borderMode=cv2.BORDER_REPLICATE)[..., None]; lx = np.clip(1 - np.arange(W) / (W * .75), 0, 1)[None, :, None] ** 1.5; return c * (1 + np.array([1., .62, .28]) * .30 * g * lx) + v.I * (1 - a)


def drone(v, p):
    """small target drone, far away: a dark arrow shape with a thin trail"""
    x, y, z = v.proj(p); k = v.f / z; q = np.array([[0, 1.0], [.5, .25], [5.2, -.4], [5.2, -.75], [.6, -.6], [.35, -.95], [-.35, -.95], [-.6, -.6], [-5.2, -.75], [-5.2, -.4], [-.5, .25]]) * k * 1.25 * [1, .45]; m = np.zeros((H * 1, W), np.uint8); cv2.fillPoly(m, [np.round((q * [1, -1] + [x, y]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); m = (m / 255.)[..., None]; v.I[:] = v.I * (1 - m * .85) + np.array([.10, .11, .13]) * m * .85; [v.add(p + np.array([0, 9. * i, .2]) * [0, -1, 1] * -1, .4 + .10 * i, .16 * (1 - i / 26), (.9, .9, .92), 0, 0, i, i * 1.7) for i in range(26)]


def lens(I, f, k=1.):
    """film look: bloom, darker corners, fine grain"""
    I = fx.finish(np.nan_to_num(I)); y, x = np.mgrid[0:H, 0:W]; I *= (1 - .20 * (((x / W - .5) * 1.7) ** 2 + ((y / H - .5) * 1.4) ** 2))[..., None].astype(np.float32); o = np.clip(develop(I[..., ::-1].astype(np.float32).copy(), k), 0, 1); r = np.random.default_rng(f); g = cv2.GaussianBlur(r.standard_normal((H, W)).astype(np.float32), (0, 0), .7) * .011; return (np.clip(o + g[..., None] * (1 - o * .5), 0, 1) * 255 + .5).astype(np.uint8)


def ground(work, a, b, st, out):
    """two bombs hit an empty training target in the desert"""
    D = {k: load(f'{work}/ground_{k}.exr') for k in ('before', 'after', 'light')}; cam = np.load(f'{work}/ground.npy'); hits = [(18, np.array([0, 0, 0.]), 17., 21), (37, np.array([34, 14, 0.]), 15., 22)]; Z0 = np.where(D['before'][2] > 1e4, 1e6, D['before'][2]).astype(np.float32); Z1 = np.where(D['after'][2] > 1e4, 1e6, D['after'][2]).astype(np.float32); sun = np.array([-.55, -.45, .70])
    v0 = fx.View(D['before'][0], Z0, (cam[:3], cam[3:6], cam[6:9], cam[9:12], cam[12])); SL = np.repeat(np.clip((v0.proj((17, 4, 0))[0] - np.arange(W)) / 30 + .5, 0, 1)[None].astype(np.float32), H, 0)
    def do(f):
        t = [(f - h[0]) / X.FPS for h in hits]; m = (np.clip(t[0] * 6, 0, 1) * SL + np.clip(t[1] * 6, 0, 1) * (1 - SL))[..., None]; L = sum(2.2 * np.exp(-max(0, x) * 2.6) * (x >= 0) * (.85 + .15 * np.sin(f * 2.1)) for x in t); I = (D['before'][0] * (1 - m) + D['after'][0] * m) + D['light'][0] * L; hz_ = (1 - np.exp(-np.where(Z0 > 5e5, 0, Z0) / 7500.))[..., None]; I = I * (1 - hz_) + np.array([.62, .70, .80]) * hz_; v = fx.View(I.astype(np.float32), np.where(m[..., 0] < .5, Z0, Z1), (cam[:3], cam[3:6], cam[6:9], cam[9:12], cam[12]), sun, (.30, .36, .46), (3.0, 2.75, 2.35))
        for (h, c, R, sd), x in zip(hits, t):
            if -.55 < x < 0:                                                                                              # the falling bomb: a short dark line
                q = lambda y: c + np.array([38., 25, 235]) * -y; (xa, ya, _), (xb, yb, _) = v.proj(q(min(0, x + .006))), v.proj(q(x - .012)); k = np.zeros((H, W), np.uint8); cv2.line(k, (int(xa * 16), int(ya * 16)), (int(xb * 16), int(yb * 16)), 255, 2, cv2.LINE_AA, 4); k = cv2.GaussianBlur(k / 255., (0, 0), .8)[..., None]; v.I[:] = v.I * (1 - k * .8) + np.array([.05, .055, .05]) * k * .8
            fx.blast(v, c + np.array([0, 0, 1.5]), x, R, sd, True, (.15, .145, .14), (3.2, -.5, 0), (.55, .44, .31), 150, 5.2)
            if 0 < x < .75: rr = 340 * x; [v.add(c + np.array([np.cos(a_) * rr, np.sin(a_) * rr, .5]), 1.2 + 2.2 * x, .11 * (1 - x / .75), (.62, .52, .40), 0, 0, i, i, .6) for i, a_ in enumerate(np.linspace(0, 6.283, 420))]
        v.paint(); hz = np.zeros((H, W), np.float32); I = v.I; k = sum(np.exp(-max(0, x - .62) * 5) * (x > .62) for x in t); s = X.shake(f, 1.) * (.5 + 9 * k); M = np.array([[1.025, 0, s[0] - .0125 * W], [0, 1.025, s[1] - .0125 * H]], np.float32); I = cv2.warpAffine(I, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); cv2.imwrite(f'{out}/F_{f:04d}.jpg', lens(np.maximum(I, 0), f, .95), [1, 97])
    fx.puffs(); [do(f) for f in range(a, b, st)]


if __name__ == '__main__':
    if sys.argv[2] == 'F': os.makedirs(sys.argv[6], exist_ok=True); ground(sys.argv[1], *map(int, sys.argv[3:6]), sys.argv[6]); sys.exit()
    work, shot, a, b, st, out = sys.argv[1:7]; a, b, st = int(a), int(b), int(st); os.makedirs(out, exist_ok=True); cv2.setNumThreads(1); fr = list(range(a, b, st)); one = shot == 'C'; p = lambda f: f'{work}/{shot}_{0 if one else f:04d}'; cams = [np.load(p(f) + '.npy') for f in fr]; sky = clouds(work, shot, fr, cams); J0 = load(p(0) + '.exr') if one else None
    def do(i): f = fr[i]; I = frame(shot, f, J0 or load(p(f) + '.exr'), sky[i], cams[i], work); cv2.imwrite(f'{out}/{shot}_{f:04d}.jpg', lens(I, f), [1, 97]); return f
    from multiprocessing import get_context
    fx.puffs()
    with get_context('fork').Pool(3) as P: [None for _ in P.imap_unordered(do, range(len(fr)))]
    os.remove(sky.filename)
