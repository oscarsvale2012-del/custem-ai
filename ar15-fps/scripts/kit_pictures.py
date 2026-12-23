"""Pictures with see-through edges: bullet holes, cracks, blood, red dot, lens, dust.  python kit_pictures.py out_dir [name,...]
Every hole also gets a relief picture (<name>_n) so that light and shadow fall into it."""
import sys, os, math, numpy as np, cv2
S = 512


def fbm(rng, w=S, h=S, base=4, octaves=6, gain=.55):
    out, a, t = np.zeros((h, w), np.float32), 1.0, 0
    for o in range(octaves):
        n = base * 2 ** o
        g = rng.standard_normal((int(n * h / w) + 3, n + 3), np.float32)
        out += a * cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC); t += a; a *= gain
    return out / t


def grid(w=S, h=S):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    return (x - w / 2) / (w / 2), (h / 2 - y) / (h / 2)


def step(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def ring_noise(rng, th, n, amp, sharp=False):
    """a wobbly radius all the way around"""
    k = np.arange(n); p = rng.uniform(-1, 1, n) * amp
    f = (th / (2 * np.pi) % 1) * n; i = np.floor(f).astype(int); t = f - i
    if not sharp:
        t = t * t * (3 - 2 * t)
    return p[i % n] * (1 - t) + p[(i + 1) % n] * t


def normal(h, strength):
    """relief (0..1 = up) -> normal map, green up"""
    gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8
    n = np.dstack([-gx * strength, gy * strength, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * .5 + .5


def srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)


def save(out, name, rgb, a, linear=True):
    """rgb x alpha. The colour runs on under the clear part, so no dark fringe shows"""
    rgb = np.broadcast_to(np.asarray(rgb, np.float32), (*a.shape, 3)).copy()
    q = np.dstack([(srgb(rgb) if linear else np.clip(rgb, 0, 1))[..., ::-1], np.clip(a, 0, 1)])
    cv2.imwrite(f'{out}/{name}.png', (q * 255 + .5).astype(np.uint8))


def save_n(out, name, h, k):
    cv2.imwrite(f'{out}/{name}_n.png', (normal(h.astype(np.float32), k)[..., ::-1] * 255 + .5).astype(np.uint8))


def fade(a, w=.06):
    """nothing may touch the rim of the picture"""
    x, y = grid(a.shape[1], a.shape[0])
    return a * step(1 - np.maximum(abs(x), abs(y)), .01, w)


def concrete(out, i):
    """crater: dark hole, broken light stone around it in chipped facets, hairline cracks, dust"""
    rng = np.random.default_rng(100 + i); x, y = grid(); r, th = np.hypot(x, y), np.arctan2(y, x)
    R = .40 + ring_noise(rng, th, 9, .10, True) + ring_noise(rng, th, 26, .045, True) + .02 * fbm(rng, base=20)
    inner = .115 + ring_noise(rng, th, 7, .025)
    fac = sum(np.abs(((x * math.cos(a) + y * math.sin(a)) * f + p) % 1 - .5) for a, f, p in zip(rng.uniform(0, 3, 4), rng.uniform(3, 7, 4), rng.uniform(0, 1, 4))) / 4        # broken faces
    n = fbm(rng, base=8); fine = fbm(rng, base=60, octaves=3)
    bowl = step(r / R, .16, 1.0)
    h = bowl * .75 + .20 * fac + .06 * n + .03 * fine
    h = np.where(r < R, np.minimum(h, 1), 1.0); h = np.where(r < inner, .0, h)
    h = cv2.GaussianBlur(h.astype(np.float32), (0, 0), 1.0)
    stone = np.array([.40, .385, .355]) * (.62 + .55 * fac + .20 * n + .12 * fine)[..., None]
    stone *= (.42 + .58 * step(r, inner, inner + .18))[..., None]
    grit = (fbm(rng, base=90, octaves=2) > .55) & (r < R)
    stone = np.where(grit[..., None], stone * [.62, .60, .58], stone)
    core = step(inner - r, -.02, .02); stone = stone * (1 - core[..., None]) + np.array([.010, .0095, .009]) * core[..., None]
    a = step(R - r, -.004, .012)
    # thin cracks run out from the crater
    cr = np.zeros((S, S), np.float32)
    for q in rng.uniform(0, 2 * np.pi, rng.integers(4, 7)):
        p = np.array([math.cos(q), math.sin(q)]) * .3; d = q; pts = [p]
        for _ in range(rng.integers(5, 13)):
            d += rng.normal(0, .42); p = p + np.array([math.cos(d), math.sin(d)]) * .062; pts.append(p)
        P = np.array([[(p[0] + 1) * S / 2, (1 - p[1]) * S / 2] for p in pts])
        for j in range(len(P) - 1):
            cv2.line(cr, tuple(map(int, P[j] * 16)), tuple(map(int, P[j + 1] * 16)), float(1 - .7 * j / len(P)), 2 if j < 3 else 1, cv2.LINE_AA, 4)
    dust = step(.86 - r + .22 * n + ring_noise(rng, th, 17, .12), 0, .55) * .42
    a2 = np.maximum(a, np.maximum(cr * .85 * (r > R * .9), dust * (1 - a)))
    dustc = np.array([.46, .44, .41]) * (1 + .2 * n[..., None])
    rgb = np.where((r < R)[..., None], stone, np.where((cr > .25)[..., None], [.030, .028, .026], dustc))
    rim = step(.03 - abs(r - R), 0, .03) * (fine > -.2); rgb = rgb * (1 - .35 * rim[..., None]) + np.array([.62, .60, .56]) * .35 * rim[..., None]
    save(out, f'hole_concrete{i}', rgb, fade(a2)); save_n(out, f'hole_concrete{i}', np.where(a > .5, h, 1) - .25 * cr, 26)


def woodhole(out, i, back=False):
    """small round hole on the front; on the back the fibres are torn out in long splinters. The grain runs up and down"""
    rng = np.random.default_rng((300 if back else 200) + i); x, y = grid(); r, th = np.hypot(x, y), np.arctan2(y, x)
    fib = fbm(rng, base=90, octaves=3, h=S)[:, :]; col = cv2.resize(rng.standard_normal((9, 170), np.float32), (S, S), interpolation=cv2.INTER_CUBIC)
    fine = cv2.resize(rng.standard_normal((5, 420), np.float32), (S, S), interpolation=cv2.INTER_LINEAR)
    # how far every fibre is torn up and down
    k = S; t1, t2 = (cv2.resize(rng.exponential(1, (1, 46)).astype(np.float32), (k, 1), interpolation=cv2.INTER_NEAREST)[0] for _ in range(2))
    w = .27 if back else .17; reach = .60 if back else .26
    env = np.exp(-(x[0] / w) ** 2 * 1.6)
    up, dn = env * (.10 + reach * np.minimum(t1, 1.9) * .62), env * (.10 + reach * np.minimum(t2, 1.9) * .62)
    torn = step(np.where(y > 0, up[None] - y, dn[None] + y), -.006, .02) * (abs(x) < w * 1.25)
    R = (.125 if back else .098) + ring_noise(rng, th, 11, .016, True)
    hole = step(R - r, -.012, .012)
    raw = np.array([.52, .34, .18]) * (.72 + .22 * col + .22 * fine)[..., None]
    raw *= (.40 + .60 * step(r, R, R + .16))[..., None]
    cr = np.zeros((S, S), np.float32)                                           # it splits along the grain
    for _ in range(3 if back else 2):
        cx = rng.normal(0, .045); s = rng.choice([-1, 1]); q = np.array([cx, s * .05]); L = rng.uniform(.5, .88)
        n = 16; pts = [q + [0, 0]]
        for _ in range(n):
            pts.append(pts[-1] + np.array([rng.normal(0, .006), s * L / n]))
        P = np.array([[(p[0] + 1) * S / 2, (1 - p[1]) * S / 2] for p in pts])
        for j in range(n):
            cv2.line(cr, tuple(map(int, P[j] * 16)), tuple(map(int, P[j + 1] * 16)), float(1 - .75 * j / n), 3 if j < 5 else 2 if j < 10 else 1, cv2.LINE_AA, 4)
    bruise = step(.24 - r, 0, .16) * (.0 if back else .55)
    a = np.maximum.reduce([torn, hole, cr * .95, bruise])
    rgb = np.where((torn > .4)[..., None], raw, np.where((cr > .2)[..., None], [.022, .013, .008], [.060, .034, .018]))
    rgb = rgb * (1 - hole[..., None]) + np.array([.006, .004, .003]) * hole[..., None]
    h = 1 - .45 * torn * (.6 + .4 * np.clip(fine, -1, 1)) - .35 * cr; h = np.where(hole > .5, 0, h)
    nm = f'{"exit" if back else "hole"}_wood{i}'
    save(out, nm, rgb, fade(a)); save_n(out, nm, cv2.GaussianBlur(h.astype(np.float32), (0, 0), 1.1), 20)


def metal(out, i=1):
    rng = np.random.default_rng(400 + i); x, y = grid(); r, th = np.hypot(x, y), np.arctan2(y, x)
    R = .17 + ring_noise(rng, th, 8, .015); lip = .30 + ring_noise(rng, th, 12, .05, True)
    hole = step(R - r, -.012, .012); bare = step(lip - r, -.01, .03); dent = step(.78 - r, 0, .6)
    n = fbm(rng, base=30); streak = ring_noise(rng, th, 90, .5)
    rgb = np.array([.50, .49, .47]) * (.75 + .3 * n + .3 * streak)[..., None]; rgb = np.where((bare > .5)[..., None], rgb, [.03, .028, .026]); rgb = rgb * (1 - hole[..., None]) + .004 * hole[..., None]
    a = np.maximum.reduce([bare, hole, dent * .45 * np.clip(.7 + .5 * n, 0, 1)])
    h = .5 + .5 * step(r, .2, .85) + .30 * np.exp(-((r - .22) / .06) ** 2); h = np.where(hole > .5, 0, h)
    save(out, f'hole_metal{i}', rgb, fade(a)); save_n(out, f'hole_metal{i}', cv2.GaussianBlur(h.astype(np.float32), (0, 0), 1.5), 26)


def glass(out, i):
    """hole in a pane: crushed white rim, straight cracks outwards, a few joined in rings"""
    rng = np.random.default_rng(500 + i); x, y = grid(); r, th = np.hypot(x, y), np.arctan2(y, x)
    a = np.zeros((S * 2, S * 2), np.float32); c = S
    N = rng.integers(13, 19); ang = np.sort((np.arange(N) + rng.uniform(-.35, .35, N)) * 2 * np.pi / N); L = rng.uniform(.45, .99, N)
    for q, l in zip(ang, L):
        p, d = np.array([math.cos(q), math.sin(q)]) * .06, q
        m = 14
        for j in range(m):
            d = q + rng.normal(0, .07); e = p + np.array([math.cos(d), math.sin(d)]) * l / m
            cv2.line(a, (int((c + p[0] * c) * 16), int((c - p[1] * c) * 16)), (int((c + e[0] * c) * 16), int((c - e[1] * c) * 16)), float(1 - .55 * j / m), 3 if j < 3 else 2 if j < 8 else 1, cv2.LINE_AA, 4); p = e
    for rr in (.17, .31, .52):
        for j in range(N):
            if rng.random() < .62 and min(L[j], L[(j + 1) % N]) > rr:
                q0, q1 = ang[j], ang[(j + 1) % N] + (2 * np.pi if j == N - 1 else 0); r0, r1 = rr * rng.uniform(.88, 1.12, 2)
                cv2.line(a, (int((c + r0 * math.cos(q0) * c) * 16), int((c - r0 * math.sin(q0) * c) * 16)), (int((c + r1 * math.cos(q1) * c) * 16), int((c - r1 * math.sin(q1) * c) * 16)), .75, 2, cv2.LINE_AA, 4)
    a = cv2.resize(a, (S, S), interpolation=cv2.INTER_AREA)
    n = fbm(rng, base=50, octaves=3)
    crush = step(.115 + ring_noise(rng, th, 20, .03, True) - r, -.01, .03) * np.clip(.80 + .35 * n, 0, 1)
    hole = step(.050 + ring_noise(rng, th, 9, .008, True) - r, -.004, .008)
    al = np.maximum(a * .9, crush); rgb = np.full((S, S, 3), .82, np.float32) * (.85 + .2 * n)[..., None]
    rgb = np.where((hole > .5)[..., None], [.02, .025, .024], rgb); al = np.maximum(al, hole * .92)
    save(out, f'hole_glass{i}', rgb, fade(al)); save_n(out, f'hole_glass{i}', cv2.GaussianBlur((1 - .5 * al).astype(np.float32), (0, 0), 1), 14)


def drops(rng, m, spots):
    """soft round heights that melt into each other"""
    f = np.zeros((S, S), np.float32); x, y = grid()
    for cx, cy, r, ax, an in spots:
        c, s = math.cos(an), math.sin(an); u, v = (x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c
        f = np.maximum(f, 1 - np.hypot(u / (r * ax), v / r)) if m == 'max' else f + np.exp(-(np.hypot(u / (r * ax), v / r) * 1.35) ** 2)
    return f


BLOOD = np.array([.145, .0045, .0040])


def blood(out, name, seed, kind):
    """thick in the middle, dried and darker at the rim, thrown out in rays with small drops that fly on"""
    rng = np.random.default_rng(seed); x, y = grid(); r, th = np.hypot(x, y), np.arctan2(y, x)
    n = fbm(rng, base=6)
    if kind == 'splat':
        body = 1 - np.hypot(x - .03 * n, y + .03 * n) / (.30 + ring_noise(rng, th, 7, .035) + ring_noise(rng, th, 23, .028) + .09 * n)
        sp = []
        for _ in range(130):
            q, d = rng.uniform(0, 2 * np.pi), .30 + .62 * rng.beta(1.3, 2.4); s = rng.uniform(.006, .040) ** 1.15 * (1.35 - d) * 1.5
            sp.append((d * math.cos(q), d * math.sin(q), s, rng.uniform(1.2, 3.6), q))
        f = np.maximum(body * 1.6, drops(rng, 'max', sp) * .9)
    elif kind == 'spray':                                             # seen from the side of the shot: a cone of drops that grows thinner
        sp = []
        for _ in range(230):
            d = rng.beta(1.2, 1.8) * 1.8; q = rng.normal(0, .26 + .10 * d)
            px, py = -.92 + d * math.cos(q), d * math.sin(q); s = rng.uniform(.006, .038) * (1.15 - .42 * d)
            sp.append((px, py, max(s, .005), rng.uniform(1.1, 3.4), q))
        f = np.maximum(drops(rng, 'max', sp), (1 - np.hypot((x + .72) / .24, y / .15)) * 1.2 + .25 * n)
    elif kind == 'drip':                                              # runs down the wall
        f = np.full((S, S), -1.0, np.float32)
        for cx, w, l in ((-.10, .040, 1.45), (.07, .050, 1.62), (.21, .028, .9), (-.25, .024, .70), (.0, .032, 1.15)):
            cx = cx + rng.normal(0, .02); wob = .018 * np.sin(y * 9 + cx * 40) + .010 * np.sin(y * 23)
            tail = step(y - (.86 - l), -.02, .05); ww = w * (1.0 - .35 * step(.9 - y, 0, l)) + .4 * w * np.exp(-((y - (.86 - l + .05)) / .05) ** 2)
            f = np.maximum(f, np.where((y < .8) & (tail > 0), 1 - abs(x - cx - wob) / np.maximum(ww, 1e-3), -1))
        f = np.maximum(f, 1.2 * (1 - np.hypot(x / (.34 + .06 * n), (y - .74) / .17)) + .3 * n)
    elif kind == 'pool':
        f = 2.4 * (1 - r / (.74 + ring_noise(rng, th, 7, .09) + ring_noise(rng, th, 15, .035) + .02 * n))
    elif kind == 'wound':
        f = 1.5 * (1 - r / (.40 + ring_noise(rng, th, 5, .09) + ring_noise(rng, th, 31, .035) + .16 * n))
    elif kind == 'stain':                                              # soaks into cloth: no sharp rim
        f = 1.1 * (1 - r / (.74 + ring_noise(rng, th, 5, .13) + .22 * n)) + .05 * fbm(rng, base=60, octaves=3)          # the threads draw it outwards
    soft = .16 if kind == 'stain' else .035
    a = step(f, 0, soft)
    thick = np.clip(f, 0, 1) ** .6
    k = (1.15 - .62 * thick + .10 * n)[..., None]                       # thin blood is brighter red, thick blood nearly black
    rgb = BLOOD * k
    if kind != 'stain':
        rgb = rgb * (1 - .45 * np.exp(-(f / .10) ** 2) * (f > 0))[..., None]                         # dry rim
    else:
        rgb = rgb * .40 + .0035; a = a * (.80 + .16 * np.clip(f * 2, 0, 1))
    if kind == 'wound':
        R = .11 + ring_noise(rng, th, 9, .035, True); core = step(R - r, -.02, .03)
        meat = step(.17 + ring_noise(rng, th, 11, .045, True) - r, -.02, .04)
        rgb = rgb * (1 - meat[..., None]) + np.array([.095, .010, .009]) * (.6 + .5 * n[..., None]) * meat[..., None]
        rgb = rgb * (1 - core[..., None]) + np.array([.012, .001, .001]) * core[..., None]
        h = thick * .5; h = h - .6 * core + .25 * np.exp(-((r - .2) / .05) ** 2)
    else:
        h = np.minimum(thick, .8) + .03 * n * (kind == 'pool')
    save(out, name, rgb, fade(a * (.97 if kind != 'splat' else .95)))
    if kind != 'stain':
        save_n(out, name, cv2.GaussianBlur(h.astype(np.float32), (0, 0), 2.0), 13)


def mist(out):
    """one soft cloud of fine drops, for the air"""
    rng = np.random.default_rng(700); x, y = grid(256, 256); r = np.hypot(x, y); n = fbm(rng, 256, 256, 5, 5)
    a = step(.95 - r + .55 * n, 0, .95) * .8; fine = (fbm(rng, 256, 256, 70, 2) > .62) * step(.9 - r, 0, .3)
    save(out, 'blood_mist', np.array([.20, .008, .007]) * (1 + .3 * n[..., None]), np.clip(a * .75 + fine * .8, 0, 1) * step(1 - r, .02, .25))


def dust(out):
    rng = np.random.default_rng(710); x, y = grid(256, 256); r = np.hypot(x, y); n = fbm(rng, 256, 256, 4, 6)
    a = step(.92 - r + .60 * n, .0, 1.0) * step(1 - r, .02, .35)
    save(out, 'dust', np.clip(.80 + .22 * n, .4, 1)[..., None] * np.ones(3), a * .85)
    x, y = grid(64, 64); save(out, 'mote', np.ones(3), np.exp(-(np.hypot(x, y) * 2.6) ** 2))


def dot(out):
    """the red dot as the camera sees it: burnt-out core, red halo, a short sparkle"""
    x, y = grid(256, 256); r = np.hypot(x, y); core = step(.150 - r, -.03, .03); halo = np.exp(-(r / .20) ** 1.35)
    star = (np.exp(-(abs(x) / .018)) * np.exp(-(abs(y) / .28)) + np.exp(-(abs(y) / .018)) * np.exp(-(abs(x) / .28))) * .30
    rgb = np.array([1, .055, .035]) * np.ones((256, 256, 1)); hot = step(.105 - r, -.05, .05)[..., None]
    rgb = rgb * (1 - hot * .75) + np.array([1, .58, .50]) * hot * .75
    save(out, 'dot', rgb, np.clip(core + .62 * halo + star, 0, 1) * step(1 - r, 0, .2), linear=False)


def lens(out):
    """glass of the sight: clear, only a little dark like smoked glass, darker towards the black rounded edge of the housing, a faint reflection. 37.2 x 26.4 mm"""
    w, h = 720, 512; rng = np.random.default_rng(720); x, y = grid(w, h); X, Y = x * w / h, y
    cx, cy, rr = w / h - .30, 1 - .30, .30
    d = np.hypot(np.maximum(abs(X) - cx, 0), np.maximum(abs(Y) - cy, 0)) - rr                 # distance to the rounded rim
    edge = step(d, -.42, 0.0); rim = step(d, -.055, -.005); n = fbm(rng, w, h, 3, 6)
    col = np.array([.010, .011, .012]) * np.ones((h, w, 1)); al = .20 + .012 * n + .10 * edge + .30 * edge ** 3
    gl = np.exp(-(((X + .55) * .8 + (Y - .55) * .6) / .16) ** 2) * step(Y, -.35, .9) * .16 * np.clip(.8 + .6 * n, 0, 1)                    # the window on the left, mirrored
    col = col * (1 - gl[..., None]) + np.array([.55, .58, .60]) * gl[..., None]
    col = col * (1 - rim[..., None]) + np.array([.004, .004, .004]) * rim[..., None]; al = np.maximum(al, rim * .95)
    save(out, 'lens', col, np.where(d > .0, .0, al))


def screen(out):
    """bodycam: film grain tile and dark corners"""
    rng = np.random.default_rng(730); g = cv2.GaussianBlur(np.tile(rng.standard_normal((256, 256), np.float32), (3, 3)), (0, 0), .8)[256:512, 256:512]; g /= g.std()
    save(out, 'grain', (g > 0)[..., None] * np.ones(3), np.clip(abs(g) * .22, 0, 1), linear=False)
    x, y = grid(512, 288); r2 = (x * x + (y * 9 / 16) ** 2) / (1 + (9 / 16) ** 2)
    save(out, 'vignette', np.zeros(3), np.clip((r2 - .18) / .82, 0, 1) ** 1.25 * .62)
    x, y = grid(256, 256); save(out, 'beam', np.ones(3), step(1 - abs(x), 0, .55) * step(1 - abs(y), 0, .35) * np.clip(.85 + .3 * fbm(rng, 256, 256, 3, 4), 0, 1))


ALL = {**{f'hole_concrete{i}': (concrete, i) for i in (1, 2, 3)}, **{f'hole_wood{i}': (woodhole, i) for i in (1, 2, 3)}, **{f'exit_wood{i}': (woodhole, i, True) for i in (1, 2)}, 'hole_metal1': (metal,), **{f'hole_glass{i}': (glass, i) for i in (1, 2)},
       **{f'blood_splat{i}': (blood, f'blood_splat{i}', 600 + i, 'splat') for i in (1, 2, 3)}, **{f'blood_spray{i}': (blood, f'blood_spray{i}', 610 + i, 'spray') for i in (1, 2)}, 'blood_drip1': (blood, 'blood_drip1', 621, 'drip'), 'blood_pool1': (blood, 'blood_pool1', 631, 'pool'),
       **{f'wound{i}': (blood, f'wound{i}', 640 + i, 'wound') for i in (1, 2)}, 'blood_stain1': (blood, 'blood_stain1', 651, 'stain'), 'blood_mist': (mist,), 'dust': (dust,), 'dot': (dot,), 'lens': (lens,), 'screen': (screen,)}

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for n in (sys.argv[2].split(',') if len(sys.argv) > 2 else ALL):
        f, *a = ALL[n]; f(out, *a)
    print('pictures', len(os.listdir(out)))
