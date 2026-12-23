"""The paint of the F-16: panel lines, screws, hatches, markings, dirt. Drawn with numbers, no photo is used.
python skin.py out_dir [names]  -> for every part: *_c.png (colour), *_h.png (height), *_r.png (roughness)"""
import numpy as np, cv2, sys, os
from PIL import Image, ImageDraw, ImageFont
import shape as F
HERE = os.path.dirname(os.path.abspath(__file__)); PPM = 585                                                    # pixels per metre
UP, LOW, RAD = np.array([113, 117, 125.]), np.array([156, 158, 161.]), np.array([157, 151, 144.])            # darker grey in the middle, light grey, warm nose cone
PRI = np.array([192, 191, 186.])                                                                               # bare edge: paint rubbed off by the wind
rng = np.random.default_rng(16)


def noise(h, w, sx, sy, seed):
    """soft random clouds, sx and sy in pixels"""
    r = np.random.default_rng(seed); q = r.standard_normal((max(3, int(h / sy) + 3), max(3, int(w / sx) + 3))).astype(np.float32); q = cv2.resize(q, (w, h), interpolation=cv2.INTER_CUBIC); return q / (q.std() + 1e-6)


class Skin:
    def __init__(s, name, x0, x1, y0, y1, mirror=False, base=UP, ppm=PPM, to=None):
        s.name, s.x0, s.x1, s.y0, s.y1, s.mir, s.p = name, x0, x1, y0, y1, mirror, ppm; s.w, s.h = round((x1 - x0) * ppm), round((y1 - y0) * ppm); s.to = to
        s.lines = np.zeros((s.h, s.w), np.uint8); s.dots = np.zeros_like(s.lines); s.col = np.ones((s.h, s.w, 3), np.float32) * np.array(base, np.float32); s.tone = np.ones((s.h, s.w), np.float32); s.up = np.zeros((s.h, s.w), np.float32); s.rough = np.full((s.h, s.w), .42, np.float32); s.edge = np.zeros((s.h, s.w), np.float32); s.ink = np.zeros((s.h, s.w), np.float32); s.inkcol = np.zeros((s.h, s.w, 3), np.float32); s.dirt = np.zeros((s.h, s.w), np.float32); s.n = 0; s.flip = False; s.wrap = False

    def px(s, x, y): return ((s.x1 - x) if s.mir else (x - s.x0)) * s.p, (s.y1 - y) * s.p
    def P(s, pts): q = [s.px(*(s.to(*a) if s.to else a)) for a in pts]; return np.round(np.array(q) * 16).astype(np.int32)

    def fine(s, pts, step=.06):
        """more points along a line, so that it follows the curved body"""
        o = [];
        for a, b in zip(pts[:-1], pts[1:]): n = max(1, min(400, int(np.hypot(b[0] - a[0], b[1] - a[1]) / step))); o += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, *a[2:]) for i in range(n)]
        return o + [pts[-1]]

    def line(s, pts, mm=2.4, v=255, cyc=False, on=None):
        pts = list(pts) + ([pts[0]] if cyc else []); q = s.P(s.fine(pts)); cv2.polylines(s.lines if on is None else on, [q], False, int(v), max(1, round(mm / 1000 * s.p)), cv2.LINE_AA, 4)

    def rivets(s, pts, gap=.034, r=2.6, off=0., v=150):
        q = [a[:2] for a in s.fine(pts, .02)]; q = np.array([s.px(*(s.to(*a, *pts[0][2:]) if s.to else a)) for a in q]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; n = max(1, int(d[-1] / (gap * s.p)))
        if off: t = np.gradient(q, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; q = q + np.c_[-t[:, 1], t[:, 0]] * off * s.p
        for i in range(n + 1): u = d[-1] * i / n; x, y = np.interp(u, d, q[:, 0]), np.interp(u, d, q[:, 1]); cv2.circle(s.dots, (round(x * 16), round(y * 16)), round(r / 1000 * s.p * 16), int(v), -1, cv2.LINE_AA, 4)

    def round_poly(s, pts, r):
        """corner points -> outline with round corners"""
        o = []; n = len(pts); e = pts[0][2:]
        for i in range(n):
            a, b, c = (np.array(pts[(i + k) % n][:2], float) for k in (-1, 0, 1)); u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); q = min(r, lu * .45, lv * .45); u, v = b + u / lu * q, b + v / lv * q
            for t in np.linspace(0, 1, 6): w = (1 - t) ** 2 * u + 2 * t * (1 - t) * b + t * t * v; o.append((w[0], w[1], *e))
        return o

    def panel(s, pts, r=.03, screws=.045, tone=None, mm=2.4, inset=.014, col=None, raised=0., rough=None, seed=None):
        """a hatch or skin panel: seam, screws inside the edge, its own slightly different grey"""
        o = s.round_poly(pts, r) if r else list(pts); s.line(o, mm, cyc=True); s.n += 1; m = np.zeros((s.h, s.w), np.uint8); q = s.P(s.fine(o + [o[0]])); cv2.fillPoly(m, [q], 255, cv2.LINE_AA, 4); k = m.astype(np.float32) / 255
        t = tone if tone is not None else 1 + np.random.default_rng(s.n * 7 + s.w).uniform(-.05, .05); s.tone *= 1 - k + k * t
        if col is not None: s.col[:] = s.col * (1 - k[..., None]) + np.array(col, np.float32) * k[..., None]
        if rough is not None: s.rough[:] = s.rough * (1 - k) + rough * k
        if raised: s.up += k * raised
        if screws:
            d = cv2.distanceTransform(m, cv2.DIST_L2, 5); cs, _ = cv2.findContours((d > inset * s.p).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            for c in cs:
                c = c[:, 0].astype(float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(np.r_[c, c[:1]], axis=0).T))]; n = max(3, int(L[-1] / (screws * s.p)))
                for i in range(n): u = L[-1] * i / n; x, y = np.interp(u, L, np.r_[c[:, 0], c[0, 0]]), np.interp(u, L, np.r_[c[:, 1], c[0, 1]]); cv2.circle(s.dots, (round(x * 16), round(y * 16)), round(3.4 / 1000 * s.p * 16), 215, -1, cv2.LINE_AA, 4)
        return k

    def box(s, x0, y0, x1, y1, *e, **k): return s.panel([(x0, y0, *e), (x1, y0, *e), (x1, y1, *e), (x0, y1, *e)], **k)

    def fill(s, pts, col, a=1.):
        m = np.zeros((s.h, s.w), np.uint8); cv2.fillPoly(m, [s.P(pts)], 255, cv2.LINE_AA, 4); s.stamp(m.astype(np.float32) / 255, col, a)

    def stamp(s, k, col, a=1.): k = k * a; s.inkcol[:] = s.inkcol * (1 - k[..., None]) + np.array(col, np.float32) * k[..., None]; s.ink[:] = np.maximum(s.ink * (1 - k), 0) + k

    def text(s, x, y, t, h, col=(48, 51, 54), rot=0, font='LabelBold', a=.9, e=(), stretch=1.):
        """h: height of capital letters in metres. Letters stay readable on both sides of the jet"""
        f = ImageFont.truetype(HERE + '/../fonts/' + font + '.ttf', max(8, int(h * s.p / .70 * 2))); l, tp, r, b = f.getbbox(t); im = Image.new('L', (r - l + 8, b - tp + 8)); ImageDraw.Draw(im).text((4 - l, 4 - tp), t, 255, f); im = im.resize((max(1, int(im.width / 2 * stretch)), max(1, im.height // 2)), Image.LANCZOS)
        if rot: im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
        cx, cy = s.px(*(s.to(x, y, *e) if s.to else (x, y))); s.paste(np.asarray(im, np.float32) / 255, cx, cy, col, a)

    def paste(s, k, cx, cy, col, a):
        x0, y0 = int(cx - k.shape[1] / 2), int(cy - k.shape[0] / 2); X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(s.w, x0 + k.shape[1]), min(s.h, y0 + k.shape[0])
        if X1 <= X0 or Y1 <= Y0: return
        if s.flip: k = k[::-1]
        if s.wrap: k = k[:, ::-1] if cy > s.h / 2 else k[::-1]
        q = np.zeros((s.h, s.w), np.float32); q[Y0:Y1, X0:X1] = k[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; s.stamp(q, col, a)

    def star(s, x, y, r, rot=0, e=(), col=(50, 53, 56), gap=None):
        """low visibility star and bars"""
        N = int(r * 5.2 * s.p) | 1; k = np.zeros((N, N), np.uint8); c = N / 2; R = r * s.p; S = lambda q: np.round(np.array(q) * 16).astype(np.int32); hb = R * .52
        cv2.rectangle(k, tuple(S((c - 2.02 * R, c - hb))), tuple(S((c + 2.02 * R, c + hb))), 255, -1, cv2.LINE_AA, 4); cv2.circle(k, tuple(S((c, c))), int(R * 1.10 * 16), 255, -1, cv2.LINE_AA, 4); w = R * .11
        for g in (-1, 1): a, b = sorted((c + g * 1.13 * R, c + g * 1.91 * R)); cv2.rectangle(k, tuple(S((a, c - hb + w))), tuple(S((b, c + hb - w))), 0, -1, cv2.LINE_AA, 4); cv2.rectangle(k, tuple(S((a, c - hb * .30))), tuple(S((b, c + hb * .30))), 255, -1, cv2.LINE_AA, 4)
        q = [(c + R * .99 * (1 if i % 2 == 0 else .382) * np.sin(i * np.pi / 5), c - R * .99 * (1 if i % 2 == 0 else .382) * np.cos(i * np.pi / 5)) for i in range(10)]; cv2.fillPoly(k, [S(q)], 0, cv2.LINE_AA, 4)
        if rot: k = cv2.warpAffine(k, cv2.getRotationMatrix2D((c, c), rot, 1), (N, N))
        cx, cy = s.px(*(s.to(x, y, *e) if s.to else (x, y))); s.paste(k.astype(np.float32) / 255, cx, cy, col, .85)

    def smudge(s, x, y, lx, ly, a, e=()):
        """soft dirt or soot, drawn out along the wind"""
        cx, cy = s.px(*(s.to(x, y, *e) if s.to else (x, y))); X, Y = np.meshgrid(np.arange(s.w), np.arange(s.h)); d = (X - cx) * (-1 if s.mir else 1) / s.p; q = np.where(d < 0, d / (lx * .15), d / lx); s.dirt += a * np.exp(-q ** 2 - ((Y - cy) / s.p / ly) ** 2).astype(np.float32)

    def save(s, out, streak=1., sz=1.):
        h, w, p = s.h, s.w, s.p; L = s.lines.astype(np.float32) / 255; D = s.dots.astype(np.float32) / 255; B = lambda a, r: cv2.GaussianBlur(a, (0, 0), r * p)
        halo = np.clip(B(L, .010) * 5.0, 0, 1); wide = np.clip(B(L, .055) * 9, 0, 1); n1 = noise(h, w, .55 * p, .35 * p, 1 + w % 97) * .6 + noise(h, w, .14 * p, .09 * p, 2) * .4; n2 = noise(h, w, .03 * p, .022 * p, 3); n3 = noise(h, w, 3, 3, 4); st = noise(h, w, .9 * p, .007 * p, 5) * .6 + noise(h, w, .35 * p, .004 * p, 6) * .4; st *= np.clip(.5 + .6 * noise(h, w, .5 * p, .3 * p, 7), 0, 1.6)
        patch = np.clip(noise(h, w, .10 * p, .07 * p, 8) - 1.35, 0, 1) * np.clip(noise(h, w, .5 * p, .4 * p, 9) * .5 + .5, 0, 1); big = noise(h, w, 1.5 * p, .8 * p, 11)
        # the wind pulls dirt and oil out of every gap: soft trails behind lines and screws
        q = 4; z = cv2.resize(np.maximum(L, .55 * D), (w // q, h // q), interpolation=cv2.INTER_AREA); N = int(.55 * p / q); K = np.exp(-np.arange(N) / (.13 * p / q)); K = np.r_[np.zeros(N - 1), K][None].astype(np.float32); K = K if s.mir else K[:, ::-1]; tr = cv2.resize(cv2.filter2D(z, cv2.CV_32F, K, borderType=cv2.BORDER_CONSTANT), (w, h), interpolation=cv2.INTER_LINEAR); thin = np.clip(.45 + .75 * noise(h, w, .5 * p, .012 * p, 12), 0, 1.7); trail = 1 - np.exp(-tr * thin * .55)
        sh = max(1, round(.0035 * p)); lip = np.roll(L, -sh if s.mir else sh, 1) * (1 - L)                                    # light catches the edge behind a gap
        t = s.tone * (1 + .026 * big + .020 * n1 + .010 * n2 + .009 * n3 + .011 * streak * st + .04 * patch) * (1 - .15 * halo * np.clip(.8 + .5 * n1, 0, 1.5) - .075 * wide * np.clip(.5 + .7 * n1, 0, 1.4) - .17 * trail) * (1 + .10 * lip); c = s.col * t[..., None]
        chip = np.clip(s.edge * 1.25 + .16 * n2 + .10 * n3 - .38, 0, 1) * np.clip(s.edge * 3, 0, 1); c = c * (1 - .85 * chip[..., None]) + PRI * (1 + .03 * n2[..., None]) * .85 * chip[..., None]
        worn = np.clip(1 - .16 * np.clip(n2 + .6 * n3 - .6, 0, 2) - .06 * st * streak, .35, 1); k = np.clip(s.ink * worn, 0, 1)[..., None]; c = c * (1 - k) + s.inkcol / np.maximum(s.ink, 1e-3)[..., None] * k * (1 + .02 * n1[..., None])
        d = np.clip(s.dirt * (1 + .35 * n1 + .30 * st), 0, .92)[..., None]; c = c * (1 - d) + np.array([50, 49, 49.]) * d; c *= (1 - .70 * L - .26 * D * (1 - L))[..., None]; hg = 1 - np.clip(B(L, .0022) * 1.0, 0, 1) - .34 * np.clip(D, 0, 1) + .55 * s.up
        r = np.clip(s.rough + .025 * big + .022 * n1 + .012 * n2 - .008 * st * streak + .16 * d[..., 0] + .12 * L + .07 * trail - .12 * chip, .12, .95)
        for q, a in (('c', np.clip(c, 0, 255)[..., ::-1]), ('h', np.clip(hg / 1.7, 0, 1) * 255), ('r', r * 255)):
            a = a.astype(np.uint8); a = cv2.resize(a, None, fx=sz, fy=sz, interpolation=cv2.INTER_AREA) if sz != 1 else a; cv2.imwrite(f'{out}/{s.name}_{q}.png', a, [cv2.IMWRITE_PNG_COMPRESSION, 2])
        print(s.name, w, h)


# ---- where a point of the body lies on the unrolled skin -------------------------------------------------
ST = np.r_[np.linspace(.002, .5, 14)[:-1], np.linspace(.5, 13.4, 173)]; RG = None


def rings():
    global RG
    if RG is None:
        r = np.array([F.ring(s) for s in ST]); d = np.r_['1', np.zeros((len(ST), 1)), np.cumsum(np.hypot(*np.diff(r, axis=1).transpose(2, 0, 1)), 1)]; RG = r, d[:, F.M0:F.M0 + 1] - d                          # outline points, distance from the side edge (up +, down -)
    return RG


def where(s, q, k):
    """k: 'T' top view (q = x), 'B' seen from below (q = x), 'S' upper side (q = z), 'L' lower side (q = z), 'A' distance from the side edge, 'C' share of the way from the edge to the top (0..1) or bottom (0..-1)"""
    r, a = rings(); i = np.clip(np.interp(s, ST, np.arange(len(ST))), 0, len(ST) - 1.001); j = int(i); f = i - j; o = 0.
    if k == 'A': return s, q
    for n, w in ((j, 1 - f), (j + 1, f)):
        R, A = r[n], a[n]; M = F.M0
        if k == 'T': v = np.interp(q, np.maximum.accumulate(R[:M + 1, 0]), A[:M + 1])
        elif k == 'B': v = np.interp(q, np.maximum.accumulate(R[M:, 0][::-1]), A[M:][::-1])
        elif k == 'S': v = np.interp(q, np.maximum.accumulate(R[:M + 1, 1][::-1]), A[:M + 1][::-1])
        elif k == 'L': v = np.interp(q, np.maximum.accumulate(R[M:, 1][::-1]), A[M:][::-1])
        else: v = q * (A[0] if q >= 0 else -A[-1])
        o += w * v
    return s, float(o)


BODY = (-.06, 13.44, -2.05, 2.65)


def mixed(m): m = np.clip(m, 0, 1)[..., None]; return LOW * (1 - m) + UP * m
def camo(s, y):
    """how the two greys lie on the body: s = metres behind the nose, y = distance above the side edge"""
    f = 4.52 - .34 * np.clip(y, 0, 1.3) + .10 * np.sin(y * 5.2 + .6) + .32 * np.exp(-((y - .02) / .10) ** 2); b = 11.35 + .22 * np.sin(y * 4 + 1) - .3 * y; return mixed(np.clip((s - f) / .05 + .5, 0, 1) * np.clip((b - s) / .06 + .5, 0, 1) * np.clip((y - .012) / .02 + .5, 0, 1))


def rescue(k, s0, c, e='C'):
    """the black arrow to the handle that opens the canopy, with its small print"""
    D = (30, 31, 33); y0 = where(s0 + .3, c, e)[1]; a = lambda s, q: (s, y0 + q, 'A'); h, l = .034, .40; o = [a(s0, -h), a(s0 + l, -h), a(s0 + l, -2.1 * h), a(s0 + l + .13, 0), a(s0 + l, 2.1 * h), a(s0 + l, h), a(s0, h)]; m = np.zeros((k.h, k.w), np.uint8); k.line(o, 5, 255, cyc=True, on=m); k.stamp(m.astype(np.float32) / 255, D, .92); k.text(s0 + .20, a(s0 + .2, 0)[1], 'RESCUE', .040, D, e=('A',)); m[:] = 0; k.line(k.round_poly([a(s0 + .56, -.05), a(s0 + .66, -.05), a(s0 + .66, .05), a(s0 + .56, .05)], .012), 4, 255, cyc=True, on=m); k.stamp(m.astype(np.float32) / 255, D, .9)
    for i, t in enumerate(('PUSH BUTTON TO OPEN DOOR', 'PULL HANDLE OUT 6 FEET', 'TO JETTISON CANOPY', '', 'NORMAL CANOPY CONTROL', 'TURN HANDLE CLOCKWISE')): t and k.text(s0 + .84, a(s0, .062 - i * .024)[1], t, .0125, D, e=('A',))
    m[:] = 0; y = a(s0 + 1.12, .10)[1]; k.line([(s0 + 1.04, y + .07, 'A'), (s0 + 1.20, y + .07, 'A'), (s0 + 1.12, y - .07, 'A')], 5, 255, cyc=True, on=m); k.fill([(s0 + 1.04, y + .07, 'A'), (s0 + 1.20, y + .07, 'A'), (s0 + 1.12, y - .07, 'A')], (186, 187, 186), .8); k.stamp(m.astype(np.float32) / 255, (120, 44, 40), .9); k.text(s0 + 1.12, y + .042, 'DANGER', .013, (120, 44, 40), e=('A',)); k.text(s0 + 1.12, y + .018, 'EJECTION', .009, D, e=('A',)); k.text(s0 + 1.12, y + .002, 'SEAT', .009, D, e=('A',))


def body(side):
    """side: 'l' or 'r'"""
    left = side == 'l'; k = Skin('body_' + side, *BODY, mirror=not left, to=lambda s, q, k: where(s, q, k)); r, a = rings(); X = np.arange(k.w) / k.p + BODY[0]; X = X if left else X[::-1]; Y = BODY[3] - np.arange(k.h) / k.p; z0 = np.interp(X, ST, a[:, -1]); n = noise(k.h, k.w, 400, 60, 41) * .004
    # light front and belly, darker middle with a soft wavy edge, warm nose cone
    k.col[:] = camo(X[None], Y[:, None] + n); m = np.clip((1.62 - X) / .004, 0, 1)[None, :, None]; k.col[:] = k.col * (1 - m) + RAD * m; k.rough -= m[..., 0] * .06; m = (np.clip((X - 1.622) / .003, 0, 1) * np.clip((1.668 - X) / .003, 0, 1))[None, :, None]; k.col[:] = k.col * (1 - m) + np.array([172, 171, 167.]) * m; k.edge += np.exp(-(Y[:, None] / .012) ** 2) * np.clip((X - 3.9) / .5, 0, 1)[None] * .62
    ln = lambda *p, **o: k.line(p, **o); hoop = lambda s, c0=-1, c1=1, rv=1, **o: (k.line([(s, c0 + (c1 - c0) * i / 40, 'C') for i in range(41)], **o), rv and [k.rivets([(s + d, c0 + (c1 - c0) * i / 40, 'C') for i in range(41)], .036) for d in ((-.014, .014) if rv == 2 else (.014,))])
    hoop(1.62, mm=4.5, rv=1); [ln((.07, c, 'C'), (.52 + .3 * (i % 2), c, 'C'), mm=3.6, v=235) for i, c in enumerate((-.8, -.45, -.1, .25, .6, .92))]; hoop(2.02, rv=2); hoop(3.38, -1, .55); hoop(4.28, -1, .42); hoop(5.18, -1, .40, 2); hoop(5.95, -1, .38); hoop(6.62, -.98, 1); hoop(7.38, -.98, .98, 2); [hoop(s, rv=1 + i % 2) for i, s in enumerate((8.22, 9.06, 9.92, 10.78, 11.62, 12.42, 13.02))]
    for c0 in ((2.02, 3.38, .0, 'C'), (6.62, 13.0, .22, 'T'), (6.62, 13.0, .60, 'T'), (6.9, 13.3, 1.0, 'T'), (3.38, 6.62, -.42, 'L'), (6.62, 13.3, .62, 'B'), (7.0, 13.3, .98, 'B')): ln((c0[0], *c0[2:]), (c0[1], *c0[2:])); k.rivets([(c0[0], *c0[2:]), (c0[1], *c0[2:])], .036, off=.013)
    # equipment bays beside the nose, with quick locks
    k.box(2.10, .10, 2.70, -.34, 'L' if 0 else 'S', r=.04) if 0 else None
    for s0, s1, c0, c1 in ((2.10, 2.70, -.52, -.06), (2.76, 3.32, -.52, -.06), (2.10, 2.70, .06, .46), (2.76, 3.32, .06, .46), (2.12, 2.60, -.92, -.60), (2.68, 3.30, -.92, -.60)): k.box(s0, c0, s1, c1, 'C', r=.045, screws=.05)
    for s0, s1, c0, c1 in ((3.46, 4.20, -.30, -.06), (4.36, 4.76, -.30, -.08), (4.84, 5.12, -.30, -.08), (5.26, 5.88, -.34, -.08), (4.78, 5.12, .07, .30), (6.02, 6.52, -.40, -.1)): k.box(s0, c0, s1, c1, 'C', r=.035)
    if left:                                                                                                          # gun: steel plates around the muzzle, ammunition hatches behind
        g = k.panel([(5.24, .16, 'C'), (6.52, .16, 'C'), (6.52, .43, 'C'), (5.60, .40, 'C'), (5.24, .36, 'C')], r=.05, screws=.04, tone=1., col=(92, 93, 94), rough=.40, mm=3); [k.box(6.70 + i * .34, .30, 7.00 + i * .34, .56, 'C', r=.03, screws=.04) for i in range(2)]; k.smudge(5.95, .30, .85, .10, .60, ('C',)); k.smudge(6.3, .27, 1.7, .16, .30, ('C',)); k.smudge(5.5, .33, .25, .06, .35, ('C',))
    else: k.box(5.26, .12, 5.88, .36, 'C', r=.05); k.box(6.02, .12, 6.55, .40, 'C', r=.05); [k.box(6.70 + i * .34, .30, 7.00 + i * .34, .56, 'C', r=.03) for i in range(2)]
    for i, (s0, s1) in enumerate(((7.46, 8.14), (8.30, 8.98), (9.14, 9.84), (10.0, 10.7), (10.86, 11.54), (11.70, 12.34))): k.box(s0, .28, s1, .55, 'T', r=.05); k.box(s0 + .05 * (i % 2), .66, s1, .94, 'T', r=.05); k.box(s0, .70, s1 - .06, .94, 'B', r=.05); (i % 2) and k.box(s0 + .2, .09, s1 - .1, .17, 'T', r=.02, screws=.03)
    # tanker door on the spine with its guide marks
    k.panel([(6.98, .0, 'T'), (7.62, .0, 'T'), (7.62, .115, 'T'), (6.98, .115, 'T')], r=0, screws=.03, mm=3); W = (176, 180, 182); [ln((s0, x, 'T'), (s1, x, 'T'), mm=0.1, v=0) for s0, s1, x in ()]; k.fill([(6.66, .135, 'T'), (7.70, .135, 'T'), (7.70, .150, 'T'), (6.66, .150, 'T')], W, .8); k.fill([(7.70, .0, 'T'), (7.715, .0, 'T'), (7.715, .150, 'T'), (7.70, .150, 'T')], W, .8)
    # hot part: bare metal look near the nozzle
    k.panel([(13.06, -1, 'C'), (13.06, 1, 'C'), (13.43, 1, 'C'), (13.43, -1, 'C')], r=0, screws=.03, tone=.86, rough=.42)
    k.smudge(12.9, .1, .8, 1.6, .16, ('C',)); [k.smudge(s, x, 1.2, .05, .20, ('T',)) for s, x in ((8.3, .4), (10.2, .75), (9.1, .16))]; [k.smudge(s, x, 1.0, .06, .22, ('B',)) for s, x in ((8.0, .8), (9.4, .72))]
    # letters and signs
    D = (47, 50, 53); k.star(8.62 if not left else 8.62, -.62 if 0 else .62, .0001, e=('B',)) if 0 else None; Y1 = (196, 160, 52)
    q = 1 if left else -1; rescue(k, 3.42, .22)
    k.text(3.78, .42, 'CAPT  A. FALCON', .036, D, e=('C',)); k.text(3.78, .355, 'CREW CHIEF  SSGT  J. HAWK', .016, D, e=('C',)); k.text(2.40, -.30, 'NO STEP', .022, D, e=('C',)); k.text(3.02, .22, 'EQUIP COOLING', .018, D, e=('C',)); k.text(2.40, .22, 'BATTERY', .020, D, e=('C',)); [k.text(s, c, t, h, D, e=('C',)) for s, c, t, h in ((1.86, .10, 'DO NOT PAINT', .016), (1.86, -.16, 'NO PUSH', .020), (5.55, -.22, 'GROUND HERE', .018), (3.86, -.16, 'EXTERNAL CANOPY JETTISON', .016), (6.27, -.25, 'HYDRAULIC', .020), (4.56, -.20, 'LOX', .026), (4.98, -.20, 'EMER PWR', .015))]
    for s0, x in ((7.0, .82), (8.1, .82), (9.3, .82), (10.6, .82), (8.0, .40), (9.6, .40)): k.text(s0, x, 'NO STEP', .024, D, e=('T',))
    W1 = lambda x: k.line([(7.05, x, 'T'), (12.9, x, 'T')], 5, 255, on=mk); mk = np.zeros((k.h, k.w), np.uint8); W1(.985); k.stamp(mk.astype(np.float32) / 255, D, .7)                                    # walkway line
    [k.text(a, b, t, h, D, e=('C',)) for a, b, t, h in ((2.42, -.42, 'GROUND HERE', .016), (3.02, -.30, 'PITOT STATIC', .014), (5.62, .47, 'M61A1  20 MM', .018), (6.85, .60, 'AMMO DRUM', .018), (4.0, -.20, 'ECS ACCESS', .016))]
    return k


DUCT = (4.1, 13.0, 0., 4.9)


def duct():
    """intake and belly, unrolled: y = distance around, from the top middle over the right side"""
    k = Skin('duct', *DUCT, base=LOW); n = 40; S = np.linspace(4.3, 12.9, n); Lp = []
    for s in S: q = F.duct(s); q = q[:, [0, 2]]; q = np.roll(q, -int(np.argmin(np.abs(np.arctan2(q[:, 1] - q[:, 1].mean(), q[:, 0]) - np.pi / 2))), 0); Lp.append(np.hypot(*np.diff(np.r_[q, q[:1]], axis=0).T).sum())
    at = lambda s, c: (s, float(np.interp(s, S, Lp)) * c); k.to = at; R = lambda s, a=.0, b=1., rv=1: (k.line([(s, a + (b - a) * i / 50) for i in range(51)]), rv and k.rivets([(s + .014, a + (b - a) * i / 50) for i in range(51)], .036))
    R(4.44); R(5.05); R(5.70); R(6.35); [R(s) for s in (8.95, 9.75, 10.5, 11.3, 12.1)]; [k.line([(4.44, c), (12.9, c)]) or k.rivets([(4.44, c), (12.9, c)], .036, off=.013) for c in (.27, .73)]; k.line([(4.44, .5), (6.35, .5)])
    k.box(6.42, .505, 7.05, .575, r=.02, screws=0, mm=3.5); k.box(6.42, .425, 7.05, .495, r=.02, screws=0, mm=3.5)                                                                                                             # nose wheel door halves
    for g in (0, 1): f = (lambda c: c) if g else (lambda c: 1 - c); a, b = sorted((f(.53), f(.70))); k.box(7.30, a, 8.78, b, r=.05, screws=0, mm=4); k.box(7.40, a + .02, 8.68, b - .02, r=.05, screws=.05); [k.box(s0, min(f(.60), f(.70)), s1, max(f(.60), f(.70)), r=.04) for s0, s1 in ((5.1, 5.65), (5.75, 6.3), (9.02, 9.68), (9.82, 10.4))]; [k.box(s0, min(f(.76), f(.86)), s1, max(f(.76), f(.86)), r=.04) for s0, s1 in ((4.5, 5.0), (5.12, 5.62), (6.45, 7.2), (7.35, 8.1), (8.2, 8.9))]
    k.box(9.85, .44, 10.45, .56, r=.05); k.box(10.6, .43, 11.25, .57, r=.05); D = (47, 50, 53)
    for g, c in ((1, .735), (0, .265)):
        k.text(4.78, c, 'DANGER', .05, (120, 44, 40), rot=0 if g else 180); k.text(4.78, c - .018 * (1 if g else -1), 'JET INTAKE', .03, (120, 44, 40), rot=0 if g else 180)
    k.smudge(8.9, .5, 2.4, .5, .20); k.smudge(9.0, .62, 1.8, .10, .26); k.smudge(9.0, .38, 1.8, .10, .26); k.smudge(10.5, .5, 2.6, .09, .30); return k


# ---- wings and tails: seen from above / from the side
WING = (6.6, 11.42, .80, 4.62)


def wing(name, top, star, right):
    """x of the picture = s, y = span"""
    k = Skin(name, *WING, base=LOW, mirror=False); X, Y = np.meshgrid(np.arange(k.w) / k.p + k.x0, k.y1 - np.arange(k.h) / k.p); top and k.col.__setitem__(slice(None), mixed((1.38 + .15 * (X - 7.6) + .07 * np.sin(X * 2.6) - Y) / .05 + .5)); k.edge += np.clip(1 - np.abs(X - F.LE(Y) - .006) / .034, 0, 1) * 1.1; k.flip = name in ('wing_tl', 'wing_br'); LE, TE = F.LE, F.TE; D = (47, 50, 53); L = lambda *p, **o: (k.line(p, **o), k.rivets(p, .034, off=.013))
    hinge = lambda y: LE(y) + .285 + (4.57 - y) * .055; fl = lambda y: TE - .27 - (4.57 - y) * .222; k.line([(hinge(y), y) for y in (1.36, 4.57)], 5.5); k.rivets([(hinge(y), y) for y in (1.36, 4.57)], .03, off=.014); k.rivets([(hinge(y), y) for y in (1.36, 4.57)], .03, off=-.014); k.line([(fl(1.10), 1.10), (fl(3.30), 3.30)], 6); k.line([(fl(3.30), 3.30), (TE, 3.30)], 6); k.line([(fl(1.10), 1.10), (TE, 1.10)], 6); [k.rivets([(fl(1.10), 1.10), (fl(3.30), 3.30)], .034, off=o) for o in (-.014, .014)]; L((fl(3.30), 3.30), (fl(4.57), 4.57))
    for y in (1.78, 2.36, 3.02, 3.60, 4.18): L((hinge(y), y), (fl(y), y))
    for t in (.30, .62): L(*[(hinge(y) * (1 - t) + fl(y) * t, y) for y in (1.0, 4.57)])
    Q = lambda t, y: (hinge(y) * (1 - t) + fl(y) * t, y)
    for i, (t0, t1, y0, y1) in enumerate(((.06, .26, 1.86, 2.28), (.34, .58, 1.86, 2.28), (.66, .94, 1.86, 2.28), (.34, .58, 1.2, 1.70), (.66, .94, 1.2, 1.70), (.10, .26, 2.46, 2.9), (.36, .58, 2.46, 2.9), (.68, .92, 2.46, 2.9), (.36, .58, 3.10, 3.5), (.68, .92, 3.10, 3.5), (.1, .9, 4.24, 4.50))): k.panel([Q(t0, y0), Q(t1, y0), Q(t1, y1), Q(t0, y1)], r=.05, screws=.045)
    for y in (1.8, 2.5, 3.2, 3.9): k.box(LE(y) + .09, y, LE(y) + .20, y + .12, r=.03, screws=.04)
    [k.panel([(fl(y) + .06, y), (TE - .06, y), (TE - .06, y + .28), (fl(y + .28) + .06, y + .28)], r=.03, screws=0, mm=1.8) for y in (1.3, 1.9, 2.5)]; k.rivets([(TE - .035, 1.12), (TE - .035, 4.55)], .03)
    if top:
        for y in (2.02, 3.0): k.text(TE - .33, y, 'NO STEP', .035, D, rot=0)
        mk = np.zeros((k.h, k.w), np.uint8); k.line([Q(.10, 1.0), Q(.10, 2.6), Q(.96, 2.6), Q(.96, 1.0)], 6, 255, on=mk); k.stamp(mk.astype(np.float32) / 255, D, .6)
    if top:                                                                                                              # small dark covers of the bolts and hinges, each with its oil trail
        for t, y in ((.06, 1.72), (.38, 1.78), (.62, 1.75), (.40, 2.24), (.80, 2.30), (.12, 3.0), (.62, 3.55), (.86, 1.55)): x, y = Q(t, y); k.fill([(x + .058 * np.cos(a), y + .026 * np.sin(a)) for a in np.linspace(0, 6.28, 30)], (98, 100, 105), .9); k.smudge(x + .05, y, .32, .022, .22)
    if star: q = Q(.50, 3.05); k.star(q[0], q[1], .27, rot=90)
    [k.smudge(fl(y), y, .5, .04, .16) for y in (1.5, 2.0, 2.4, 2.9, 3.5, 4.1)]; [k.smudge(hinge(y), y, .9, .03, .14) for y in (1.7, 2.3, 2.8, 3.4)]; return k


FIN = (9.6, 14.45, .55, 3.42)


def fin(side):
    left = side == 'l'; k = Skin('fin_' + side, *FIN, mirror=not left, base=UP); le = lambda z: 9.95 + (z - .75) * 1.091; te = lambda z: 13.38 + (z - .75) * .33; rl = lambda z: te(z) - .60 + (z - .75) * .085; D = (47, 50, 53); L = lambda *p, **o: (k.line(p, **o), k.rivets(p, .034, off=.013))
    L((le(.98), .98), (te(.98) - .1, .98), mm=4); L((rl(1.0), 1.0), (rl(2.98), 2.98), mm=5.5); k.line([(rl(2.98), 2.98), (te(2.98), 2.98)], 5); L((le(2.98), 2.98), (rl(2.98), 2.98), mm=4); L(*[(le(z) + .17, z) for z in (.98, 2.98)]); [L((le(z) + .17, z), (rl(z), z)) for z in (1.5, 2.02, 2.52)]; L(*[(le(z) * .48 + rl(z) * .52, z) for z in (.98, 2.98)]); [k.box(rl(z) + .08, z, te(z) - .10, z + .34, r=.03, screws=0, mm=1.8) for z in (1.15, 1.75, 2.35)]
    k.box(10.9, .66, 11.8, .92, r=.04); k.box(12.0, .66, 12.8, .92, r=.04); k.box(12.95, .62, 13.35, .94, r=.05, screws=.03)
    k.col[:round((k.y1 - 3.05) * k.p)] *= 0; k.col[:round((k.y1 - 3.05) * k.p)] += np.array([97, 100, 106.]); X, Y = np.meshgrid(np.arange(k.w) / k.p, k.y1 - np.arange(k.h) / k.p); X = k.x0 + X if left else k.x1 - X; k.edge += np.clip(1 - np.abs(X - le(Y) - .006) / .034, 0, 1) * 1.1                                                                                      # dark cap
    mk = np.zeros((k.h, k.w), np.uint8); cv2.fillPoly(mk, [k.P([(12.0, 2.62), (14.3, 2.62), (14.3, 2.84), (12.0, 2.84)])], 255, cv2.LINE_AA, 4); mk[:, :] = np.where(((np.arange(k.w)[None] + np.arange(k.h)[:, None] * (1 if left else -1)) // round(.11 * k.p)) % 2 == 0, mk, 0); k.stamp(mk.astype(np.float32) / 255, D, .55); [k.fill([(12.0, z), (14.3, z), (14.3, z + .012), (12.0, z + .012)], D, .8) for z in (2.60, 2.848)]
    k.text(12.55, 1.92, 'SK', .50, D, a=.92, stretch=1.06); k.text(12.38, 1.40, '96', .10, D); k.text(12.75, 1.42, '712', .20, D); k.text(12.38, 1.52, 'AF', .10, D); k.text(13.2, 1.10, 'NO PUSH', .022, D); k.smudge(13.3, 1.0, .5, .3, .15); return k


STAB = (12.1, 14.75, .95, 2.90)


def stab():
    k = Skin('stab', *STAB, base=UP * .55 + LOW * .45); le = lambda y: 12.22 + (y - 1.02) * .839; L = lambda *p, **o: (k.line(p, **o), k.rivets(p, .034, off=.013)); L((le(1.05) + .14, 1.05), (le(2.79) + .10, 2.79)); L((14.36, 1.05), (14.36, 2.79)); [L((le(y) + .12, y), (14.36, y)) for y in (1.5, 2.0, 2.42)]; k.box(13.1, 1.04, 13.9, 1.32, r=.05); k.box(12.95, 1.08, 13.05, 1.3, r=.02, screws=0); X, Y = np.meshgrid(np.arange(k.w) / k.p + k.x0, k.y1 - np.arange(k.h) / k.p); k.edge += np.clip(1 - np.abs(X - le(Y) - .006) / .032, 0, 1) * 1.1; k.smudge(13.4, 1.2, 1., .1, .2); k.smudge(14.2, 1.1, .5, .2, .22); return k


VENT = (10.2, 12.4, 0., .8)


def vent(): k = Skin('vent', *VENT, base=LOW); k.line([(10.3, .12), (12.3, .12)], 4); k.rivets([(10.3, .10), (12.3, .10)], .034); k.box(10.95, .2, 11.8, .5, r=.04); return k


# ---- weapons, unrolled: x = metres from the tip, y = distance around the body (0 = bottom)
BOD = (150, 153, 155.); INK = (38, 40, 42)


def around(name, L, r, base, ppm): k = Skin(name, 0, L, 0, 2 * np.pi * r, base=base, ppm=ppm); k.wrap = True; return k


def ringline(k, x, r, mm=2., screws=.03): c = 2 * np.pi * r; k.line([(x, 0), (x, c)], mm); screws and k.rivets([(x + .012, 0), (x + .012, c)], screws, 2.4)


def band(k, x0, x1, col): k.fill([(x0, 0), (x1, 0), (x1, k.y1), (x0, k.y1)], col, .92)


def w120():
    r = .089; k = around('w120', 3.66, r, BOD, 1100); c = 2 * np.pi * r; k.col[:, :round(.50 * k.p)] = (168, 168, 160); [ringline(k, x, r) for x in (.50, .98, 1.36, 1.72, 2.36, 3.10, 3.24, 3.60)]; band(k, 1.42, 1.48, (186, 150, 48)); band(k, 2.42, 2.48, (92, 74, 56))
    for y in (.25, .75): k.text(1.10, c * y, 'AIM-120C', .030, INK); k.text(1.10, c * y - .032, 'GUIDED MISSILE, INTERCEPT-AERIAL', .009, INK); k.text(2.72, c * y, 'ROCKET MOTOR', .018, INK); k.text(2.72, c * y - .024, 'WPU-6/B   LOT 0412', .010, INK); k.text(1.58, c * y, 'WARHEAD', .014, INK); k.text(.74, c * y, 'NO STEP - NO LIFT', .010, INK)
    [k.box(x, c * y - .03, x + .12, c * y + .03, r=.012, screws=.03) for x in (.56, 2.88) for y in (.12, .62)]; k.box(2.0, c * .47, 2.32, c * .53, r=.008, screws=.03); k.smudge(3.2, 0, .4, 1., .12); return k


def w9x():
    r = .0635; k = around('w9x', 3.02, r, BOD, 1200); c = 2 * np.pi * r; k.col[:, :round(.16 * k.p)] = (70, 72, 74); [ringline(k, x, r, screws=.026) for x in (.16, .42, .70, .98, 1.18, 2.62, 2.80)]; band(k, 1.02, 1.07, (186, 150, 48)); band(k, 1.24, 1.29, (92, 74, 56))
    for y in (.25, .75): k.text(.84, c * y, 'AIM-9X', .026, INK); k.text(1.75, c * y, 'ROCKET MOTOR  MK 139', .014, INK); k.text(1.75, c * y - .020, 'DO NOT LIFT HERE', .008, INK); k.text(.56, c * y, 'GCS', .012, INK)
    k.box(.5, c * .45, .64, c * .55, r=.008, screws=.025); return k


def wjdam():
    r = .229; k = around('wjdam', 3.88, r, (80, 76, 63.), 800); c = 2 * np.pi * r; k.col[:, round(2.62 * k.p):] = (140, 143, 145); [ringline(k, x, r, 3, s) for x, s in ((.30, 0), (2.62, .04), (3.10, .04), (3.70, .04))]; k.col[:, :round(.30 * k.p)] = (122, 123, 122); band(k, .16, .22, (206, 168, 40)); band(k, .50, .57, (206, 168, 40))
    for y in (.25, .75): k.text(1.61, c * y, 'MK-84', .070, (168, 170, 160)); k.text(1.61, c * y - .065, '2000 LB  GP BOMB', .030, (168, 170, 160)); k.text(1.0, c * y, 'LOT 07-316', .024, (168, 170, 160)); k.text(2.86, c * y, 'GBU-31', .040, INK); k.text(2.86, c * y - .045, 'KMU-556/B', .018, INK)
    k.box(3.18, c * .44, 3.6, c * .56, r=.02); k.rough += .12; return k


def wtank():
    r = .33; k = around('wtank', 5.6, r, (108, 105, 103.), 520); k.col[:, :round(.90 * k.p)] = (134, 129, 122); k.rough -= .07; c = 2 * np.pi * r; [ringline(k, x, r, 3, .045) for x in (.9, 1.75, 2.8, 3.85, 4.75)]; k.line([(.2, c * .25), (5.4, c * .25)], 2); k.line([(.2, c * .75), (5.4, c * .75)], 2); k.box(1.95, c * .45, 2.4, c * .55, r=.03); k.box(3.1, c * .46, 3.5, c * .54, r=.03)
    for y in (.32, .68): k.text(2.28, c * y, '370 GAL', .055, INK); k.text(2.28, c * y - .06, 'NO STEP', .026, INK); k.text(4.3, c * y, 'JP-8 FUEL', .035, INK); [k.fill([(x, c * y + .10), (x + .10, c * y + .10), (x + .13, c * y + .20), (x + .03, c * y + .20)], (150, 40, 36), .85) for x in (1.30, 1.52)]
    k.smudge(2.1, c * .5, 1.8, .05, .3); k.smudge(3.3, c * .02, 1.5, .08, .25); return k


def wpod(): r = .152; k = around('wpod', 2.42, r, (120, 121, 124.), 900); c = 2 * np.pi * r; [ringline(k, x, r, 2.4, .034) for x in (.46, .62, 1.10, 1.62, 2.05, 2.28)]; [k.box(1.16, c * y - .06, 1.56, c * y + .06, r=.02) for y in (.25, .75)]; [k.text(.86, c * y, 'AN/AAQ-33', .030, INK) or k.text(.86, c * y - .035, 'LASER - DO NOT LOOK INTO WINDOW', .009, INK) for y in (.25, .75)]; return k


ALL = {'body_l': lambda: body('l'), 'body_r': lambda: body('r'), 'duct': duct, 'wing_tl': lambda: wing('wing_tl', 1, 1, 0), 'wing_tr': lambda: wing('wing_tr', 1, 0, 1), 'wing_bl': lambda: wing('wing_bl', 0, 0, 0), 'wing_br': lambda: wing('wing_br', 0, 1, 1), 'fin_l': lambda: fin('l'), 'fin_r': lambda: fin('r'), 'stab': stab, 'vent': vent, 'w120': w120, 'w9x': w9x, 'wjdam': wjdam, 'wtank': wtank, 'wpod': wpod}


def go(q, out): cv2.setNumThreads(1); ALL[q]().save(out)


if __name__ == '__main__':
    from multiprocessing import get_context
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); rings()
    with get_context('fork').Pool(3) as p: [r.get() for r in [p.apply_async(go, (q, out)) for q in sys.argv[2:] or list(ALL)]]
