"""Draws everything that glows in the cockpit: HUD, screens, gauges. python screens.py out_dir
Every picture is drawn three times too big and made smaller, so that thin lines stay clean."""
import os, sys, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); F = H + '/../fonts/'; Q = 3
W_, G, C, Y, R, B = (240, 244, 244), (60, 235, 80), (40, 175, 230), (235, 205, 40), (235, 60, 40), (40, 50, 142)
_f = {}


def font(name, s):
    k = (name, round(s)); _f[k] = _f.get(k) or ImageFont.truetype(F + name + '.ttf', k[1]); return _f[k]


class Pic:
    """units are 0..w and 0..h of the finished picture"""
    def __init__(s, w, h, bg=(0, 0, 0), mode='RGB'):
        s.w, s.h = w, h; s.i = Image.new(mode, (w * Q, h * Q), bg); s.d = ImageDraw.Draw(s.i)

    def line(s, p, c, w=2, dash=None):
        p = [(x * Q, y * Q) for x, y in p]; w = max(1, round(w * Q))
        if dash:
            on, off = dash[0] * Q, dash[1] * Q; run = 0; draw = True
            for a, b in zip(p, p[1:]):
                l = math.dist(a, b); t = 0
                while t < l:
                    e = min(l, t + (on if draw else off) - run)
                    if draw: s.d.line([(a[0] + (b[0] - a[0]) * t / l, a[1] + (b[1] - a[1]) * t / l), (a[0] + (b[0] - a[0]) * e / l, a[1] + (b[1] - a[1]) * e / l)], fill=c, width=w)
                    run += e - t; t = e
                    if run >= (on if draw else off) - 1e-6: run = 0; draw = not draw
        else:
            s.d.line(p, fill=c, width=w, joint='curve')
            for x, y in (p[0], p[-1]): s.d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=c)

    def poly(s, p, c, w=0, fill=None):
        if fill: s.d.polygon([(x * Q, y * Q) for x, y in p], fill=fill)
        if w: s.line([*p, p[0], p[1]], c, w)

    def arc(s, x, y, r, a, b, c, w=2, dash=None, ry=None):
        n = max(8, int(abs(b - a) / 2)); ry = ry or r
        s.line([(x + r * math.cos(math.radians(a + (b - a) * i / n)), y + ry * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)], c, w, dash)

    def ring(s, x, y, r, c, w=2, dash=None, fill=None, ry=None):
        if fill: s.d.ellipse([(x - r) * Q, (y - r) * Q, (x + r) * Q, (y + r) * Q], fill=fill)
        s.arc(x, y, r, 0, 360, c, w, dash, ry)

    def text(s, x, y, t, c, h, f='Screen', a='mm', sx=1., bg=None, gap=0):
        t = t.replace('0', 'O') if f == 'Hud' else t
        """h: height of a capital letter"""
        k = {'Screen': .73, 'ScreenThin': .73, 'Hud': .70, 'Label': .70, 'LabelBold': .70, 'Seven': 1.0}[f]; q = font(f, h * Q / k)
        if gap: t = (' ' * gap).join(t)
        l, tp, r, b = q.getbbox(t, anchor='ls'); w = q.getlength(t); H_ = h * Q
        im = Image.new('L', (int(w) + 8 * Q, int(H_ * 1.9))); ImageDraw.Draw(im).text((4 * Q, H_ * 1.4), t, font=q, fill=255, anchor='ls')
        if sx != 1: im = im.resize((max(1, int(im.width * sx)), im.height), Image.LANCZOS)
        w *= sx; m = 4 * Q * sx; px = x * Q - (0 if a[0] == 'l' else w / 2 if a[0] == 'm' else w) - m; py = y * Q - H_ * 1.4 + (H_ / 2 if a[1] == 'm' else 0 if a[1] == 'b' else H_)
        if bg: p = 2.2 * Q; s.d.rectangle([px + m - p, py + H_ * .4 - p, px + m + w + p, py + H_ * 1.4 + p], fill=bg)
        s.i.paste(c if len(c) == len(s.i.getbands()) else (*c, 255), (round(px), round(py)), im)

    def column(s, x, y, t, c, h, step=None, f='Screen'):
        for i, q in enumerate(t): s.text(x, y + i * (step or h * 1.35), q, c, h, f)

    def done(s): return s.i.resize((s.w, s.h), Image.LANCZOS)


def turned(x, y, a, pts): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return [(x + p * c - q * s, y + p * s + q * c) for p, q in pts]


def seven(p, x, y, t, h, c=(70, 255, 90), a='rm'):
    p.text(x, y, t, c, h, 'Seven', a)


def mfd_left():
    """radar and tactical picture (air to air)"""
    p = Pic(1024, 1024); u = 1024 / 176.; X = lambda v: (v - 595) * 1024 / 173.; Z = lambda v: (v - 599) * 1024 / 161.
    T = lambda x, y, t, c=W_, h=24, **k: p.text(X(x), Z(y), t, c, h * 1.14, **{'sx': 1.1, **k})
    for x, t in ((627, 'AAS'), (652, 'MAN'), (678, 'NORM'), (705, 'OVRD'), (730, 'CNTL')): T(x, 604, t)
    T(605, 611.5, '07', G); T(628, 611.5, '17L'); T(651, 611.5, '160°'); T(712, 611.5, '490'); T(741, 611.5, '+850K')
    p.line([(X(612.5), Z(614)), (X(619.5), Z(732))], C, 5); p.line([(X(747), Z(614)), (X(755), Z(748))], C, 5)
    for i in range(9): y = 632 + i * 11.5; p.line([(X(609 + i * .7), Z(y)), (X(613.5 + i * .7), Z(y))], C, 4)
    p.poly([(X(603), Z(632)), (X(599), Z(637)), (X(607), Z(637))], W_, fill=W_); p.poly([(X(604.5), Z(658)), (X(600.5), Z(653.5)), (X(608.5), Z(653.5))], W_, fill=W_); T(604, 645, '80', h=26); T(609, 704, '60', h=26)
    x, y = X(609.5), Z(665); p.poly([(x, y - 22), (x + 22, y), (x, y + 22), (x - 22, y)], W_, 4); p.ring(x, y, 6, W_, 3, fill=W_); T(610.5, 672, '24', h=20)
    p.column(X(605), Z(679), 'AG', W_, 24)
    def friend(x, y, n, c=W_, a=0, half=False):
        x, y = X(x), Z(y); p.poly(turned(x, y, 45 + a, [(-19, -19), (19, -19), (19, 19), (-19, 19)]), c, 4, fill=c if half else None)
        if not half: p.ring(x, y, 5, c, 3, fill=c)
    friend(647.5, 663, 0); friend(658.5, 659.5, 0); T(647, 656, '3', h=17); T(659.5, 652.5, '4', h=17); T(648, 672, '11', h=20); T(659.5, 669, '13', h=20)
    friend(709.5, 649, 0, half=True); friend(717, 646.5, 0, half=True); T(710.5, 656, '21', h=20); T(718, 653.5, '22', h=20)
    for x in (678.5, 684.5): p.line([(X(x), Z(637)), (X(x + .6), Z(645))], W_, 4)
    T(688, 635, '59', h=20); T(689, 646, '09', C, h=20)
    x, y = X(633), Z(630); p.poly([(x - 22, y - 20), (x + 18, y - 20), (x + 18, y + 20), (x - 22, y + 20)], Y, 4); p.line([(x + 18, y), (x + 46, y - 2)], Y, 4); T(633.5, 639, '35', Y, h=20)
    x, y = X(735.5), Z(624); p.poly(turned(x, y, 45, [(-20, -20), (20, -20), (20, 20), (-20, 20)]), Y, 4); p.line([(x - 27, y - 6), (x - 44, y - 34)], Y, 4); T(735, 634, '42', Y, h=20)
    cx, cy = X(684), Z(677.5); p.ring(cx, cy, 94, W_, 5); p.ring(X(679), Z(674), 14, W_, 4); BL = (80, 74, 215)
    p.line([(X(640), Z(685)), (X(640), Z(682)), (cx - 94, Z(681.5))], BL, 5); p.line([(cx + 94, Z(681.5)), (X(728), Z(682)), (X(728), Z(686))], BL, 5)
    p.ring(X(730.5), Z(677.5), 22, C, 4); p.ring(X(730.5), Z(677.5), 10, C, 4)
    for x, y, d in ((700, 700, (8, 7)), (692.5, 710, None)):
        p.ring(X(x), Z(y), 33, W_, 5, dash=d); a, b = X(x), Z(y); p.poly([(a - 17, b), (a + 9, b - 15), (a + 9, b + 15)], R, 3, fill=R); p.line([(a + 14, b - 15), (a + 14, b + 15)], R, 5); p.line([(a + 16, b + 20), (a + 30, b + 44)], R, 4, dash=(10, 9))
    T(702.5, 712, '22', R, h=21); T(692.5, 722, '19', R, h=21)
    p.text(X(607), Z(719), '311 21', W_, 19, a='lm', f='Screen'); p.text(X(607), Z(723.5), 'BR 305 75', W_, 17, a='lm'); p.text(X(607), Z(728), '24', W_, 17, a='lm'); T(630, 731, 'ALL', h=20)
    for x, y in ((639, 731), (648, 737)): p.ring(X(x), Z(y), 25, C, 5); p.line([(X(x), Z(y) - 27), (X(x) + 8, Z(y) - 52)], C, 5); a, b = X(x), Z(y); p.poly([(a, b - 13), (a + 10, b + 12), (a - 10, b + 12)], C, 3, fill=W_)
    p.ring(X(617), Z(745), 26, C, 5); p.poly([(X(621), Z(740)), (X(624), Z(742)), (X(620), Z(743.5))], C, 2, fill=C); T(628.5, 743, '040°', C, h=20); T(629, 749, '45', C, h=20)
    T(756, 631, 'DMD', h=20); p.line([(X(751), Z(641)), (X(764), Z(641))], G, 4); x, y = X(757), Z(645.5); p.poly([(x - 14, y), (x + 9, y - 13), (x + 9, y + 13)], W_, 4)
    T(744, 648, '20', h=17); T(742, 652, '850', h=17); p.line([(X(747), Z(648.5)), (X(751), Z(652)), (X(748), Z(655.5))], W_, 4); p.ring(X(755), Z(656), 11, W_, 4); p.line([(X(755), Z(659)), (X(755.5), Z(682))], W_, 4)
    x, y = X(758.5), Z(669.5); p.poly([(x, y - 20), (x + 20, y), (x, y + 20), (x - 20, y)], W_, 4); p.ring(x, y, 6, W_, 3, fill=W_); T(759, 676.5, '24', h=19)
    p.poly([(X(755), Z(682)), (X(761), Z(682)), (X(763.5), Z(721)), (X(758), Z(721)), (X(755), Z(682))], W_, 4); p.line([(X(753), Z(682)), (X(768), Z(682))], G, 4); p.line([(X(756), Z(723)), (X(770), Z(723))], G, 4)
    T(639, 756, 'SWAP'); T(664.5, 756, 'AAR', (0, 0, 0), bg=W_); T(689, 750, 'RDY'); T(689, 757, 'TEST'); T(715, 757, 'DTE'); T(740.5, 757, 'DCLT')
    x, y = X(706), Z(753); p.poly([(x - 10, y - 10), (x + 10, y - 10), (x, y + 10)], C, 2, fill=C)
    return p.done()


def noise(w, h, f, rng, o=5):
    out = np.zeros((h, w)); a = 1
    for k in range(o):
        n = max(2, int(f * 2 ** k)); g = Image.fromarray(rng.random((max(2, n * h // w) + 1, n + 1)).astype(np.float32), 'F').resize((w, h), Image.BICUBIC); out += a * np.asarray(g); a *= .55
    out -= out.min(); return out / out.max()


def mfd_right():
    """what the targeting pod sees: a road in the hills, in infrared"""
    n = 1024; rng = np.random.default_rng(16); y, x = np.mgrid[0:n, 0:n] / n
    hill = noise(n, n, 5, rng, 7); gy, gx = np.gradient(noise(n, n, 9, rng, 8)); g = .36 + 15 * (gx * .8 - gy * .6) + .55 * (hill - .5)                   # bare ground with light from one side
    scrub = noise(n, n, 60, rng, 3); g -= .26 * np.clip((scrub - .60) * 12, 0, 1) * np.clip((hill - .40) * 8, 0, 1); g = g + sum(.30 * np.exp(-((y - (a + b * x + c * np.sin(x * f + a * 9))) / .006) ** 2) * (x > .58) for a, b, c, f in ((.62, -.42, .02, 9), (.30, .35, .03, 7), (.05, .22, .02, 11))) + sum(.22 * np.exp(-((x - (a + b * y + .02 * np.sin(y * 9))) / .007) ** 2) * (x < .34) for a, b in ((.10, .20), (.24, -.16))); g += .26 * np.clip((y - .60) * 3, 0, 1) * (x > .42) + .10 * noise(n, n, 14, rng, 4) * (y > .6)
    mid = .52 - .20 * y + .02 * np.sin(y * 5); wide = .085 + .035 * y                                                     # the road
    d = (x - mid) / wide; road = np.clip((1 - np.abs(d)) * 14, 0, 1); streak = np.asarray(Image.fromarray(rng.random((6, 260)).astype(np.float32), 'F').resize((n, n), Image.BICUBIC)); lane = np.take(streak[3], np.clip(((d + 1.5) / 3 * n).astype(int), 0, n - 1))
    g = g * (1 - road) + road * (.90 + .10 * (lane - .5) - .10 * noise(n, n, 20, rng, 4))
    for off, w, v in ((-1.18, .05, .10), (-1.42, .10, .62), (-1.62, .04, .08), (-1.80, .10, .55), (-2.05, .03, .12)): k = np.clip((w - np.abs(d - off)) * 30, 0, 1); g = g * (1 - .75 * k) + .75 * k * v
    k = np.clip((.09 - np.abs(d - 1.12)) * 26, 0, 1) * (y > .43); post = (np.sin(y * 210) > -.25); g = g * (1 - k) + k * np.where(post, .04, .5)       # posts with shadows
    def blob(cx, cy, rx, ry, v, s=8): k = np.clip((1 - np.hypot((x - cx) / rx, (y - cy) / ry)) * s, 0, 1); nonlocal_g = g * (1 - k) + k * v; return nonlocal_g
    g = blob(.76, .30, .085, .035, .04); g = blob(.745, .215, .055, .045, .80); g = blob(.76, .235, .05, .035, .55); g = blob(.735, .19, .045, .022, .95)     # a tank with its shadow
    g = blob(.63, .105, .075, .06, .05, 3); g = blob(.55, .51, .055, .036, .03, 5); g = blob(.60, .515, .055, .022, .05, 5); g = blob(.055, .55, .07, .06, .04, 2.5); g = blob(.79, .80, .05, .022, .10, 4); g = blob(.15, .26, .05, .04, .74, 2)
    g = np.clip(g, 0, 1) ** .92; g += rng.normal(0, .022, g.shape); g[::4] *= .965
    p = Pic(n, n); p.i.paste(Image.fromarray((np.clip(g, 0, 1) * 245).astype(np.uint8)).resize((n * Q, n * Q), Image.BICUBIC).convert('RGB')); X = lambda v: (v - 1146) * n / 162.; Z = lambda v: (v - 600) * n / 157.
    def T(x, y, t, h=26, c=W_, **k):
        if 'bg' not in k:
            for a, b in ((-3, 0), (3, 0), (0, 3), (0, -3), (3, 3), (-3, -3)): p.text(X(x) + a, Z(y) + b, t, (15, 15, 15), h * 1.12, **{'sx': 1.06, **k})
        p.text(X(x), Z(y), t, c, h * 1.12, **{'sx': 1.06, **k})
    for q, t in ((1181, 'A-G'), (1206, 'LSR'), (1231, 'WIDE'), (1257, 'OVRD'), (1282, 'CNTL')): T(q, 605, t, 28)
    T(1231, 612, 'ICON', 19); T(1200, 616, 'N 36 23.622', 18, a='rm'); T(1200, 622, 'W115 17.520', 18, a='rm'); T(1200, 628, '445', 18, a='rm'); T(1296, 613, '5250', 20); T(1299, 630, 'SHOT', 25)
    p.line([(X(1269), Z(618)), (X(1269), Z(608)), (X(1264), Z(613))], W_, 4); T(1262, 617, 'N', 22)
    for t, a in (('LST', 625), ('LLC', 652), ('MT', 676)): [T(1151, a + i * 6.4, q, 23) for i, q in enumerate(t)]
    for t, a in (('WT', 651), ('SP', 673.5), ('CZ', 696.5), ('TGT', 718)): [T(1303 - (a - 651) * .055, a + i * 6.7, q, 23) for i, q in enumerate(t)]
    T(1157, 653, 'VDL', 19, a='lm'); T(1157, 659, 'OFF', 19, a='lm'); T(1159, 666, '74.8 S', 16, a='lm'); T(1155, 672, 'R25 10', 16, a='lm'); T(1155, 678, '10 25', 16, a='lm')
    T(1149, 706, 'FZ', 22); T(1144.5 + 1, 726, 'CRCL', 21, a='lm'); T(1146, 733, '80', 21, a='lm'); T(1172, 733, 'ALL', 20); T(1183, 742, 'T 7.8', 18)
    T(1220, 720, 'BOM', 18); T(1220, 726, 'IR  AREA   L', 19); T(1230, 732, 'CMBT 1555', 19); T(1265, 678, '30', 22)
    c, r = X(1226), Z(683); p.ring(c, r, 288, W_, 5, ry=97)
    for sx in (-1, 1):
        p.line([(c + sx * 40, r), (c + sx * 150, r)], W_, 5); p.line([(c, r + sx * 40), (c, r + sx * 128)], W_, 5)
        for sy in (-1, 1): p.line([(c + sx * 132, r + sy * 84), (c + sx * 132, r + sy * 130), (c + sx * 86, r + sy * 130)], W_, 4)
    p.ring(c, r, 5, W_, 3, fill=W_); T(1172, 754, 'SWAP', 25); T(1195, 754, 'SMS', 25); T(1221, 753.5, 'AAR', 25); T(1245, 753, 'TGP', 25, (0, 0, 0), bg=W_); T(1272, 752.5, 'DCLT', 25)
    a, b = X(1150.5), Z(747); p.ring(a, b, 17, C, 6); p.line([(a + 12, b - 12), (a + 24, b - 20)], C, 6)
    return p.done()


def cpd():
    """the big screen: map of the situation above, weapons below"""
    w, h = 1400, 1856; p = Pic(w, h); k = w / 276.; X = lambda v: (v - 820) * k; Z = lambda v: (v - 752) * k
    a = np.linspace(0, 1, h * Q)[:, None, None]; g = np.array([[[0, 2, 6]]]) * (1 - a) + np.array([[[4, 25, 40]]]) * a; p.i.paste(Image.fromarray(np.broadcast_to(g, (h * Q, w * Q, 3)).astype(np.uint8)))
    T = lambda x, y, t, c=W_, s=27, **q: p.text(X(x), Z(y), t, c, s * 1.1, **{'sx': 1.08, **q}); ox, oy = X(957.5), Z(957)
    top = Z(1026)
    for r in (43, 88, 130, 175): p.ring(ox, oy, r * k, B, 5)
    for q in range(4): c, s = math.cos(q * math.pi / 2), math.sin(q * math.pi / 2); p.line([(ox + c * 39 * k, oy + s * 39 * k), (ox + c * 47 * k, oy + s * 47 * k)], B, 5)
    p.poly([(ox - 15, oy - 43 * k - 40), (ox + 12, oy - 43 * k - 22), (ox - 15, oy - 43 * k - 8)], B, 3, fill=B)
    p.arc(ox, oy, 88 * k, 180 + 25, 360 - 25, C, 6)
    for s in (-1, 1): p.line([(ox, oy), (ox + s * 88 * k * math.cos(math.radians(25)), oy - 88 * k * math.sin(math.radians(25)))], C, 6)
    p.line([(ox, oy - 10), (ox, oy + 34)], C, 6); p.line([(ox - 22, oy), (ox + 22, oy)], C, 6); p.line([(ox - 11, oy + 24), (ox + 11, oy + 24)], C, 6)
    P = [(934, 829), (953.5, 847), (944.5, 873), (936, 897), (926, 880), (911, 858)]; p.line([(X(a), Z(b)) for a, b in P + P[:1]], R, 6, dash=(30, 26))
    x, y = X(931.5), Z(882); p.ring(x, y, 17 * k, Y, 5); T(931.5, 881.5, 'SAM', Y, 25)
    route = [(X(820), Z(939)), (X(895), Z(896.5)), (X(957.5), Z(968.5))]; p.line(route, W_, 6); p.ring(*route[1], 14, W_, 4, fill=W_); p.ring(*route[2], 14, W_, 6, fill=(3, 18, 30))
    for x, y, n in ((966, 851, '45'), (976.5, 856, '45')):
        a, b = X(x), Z(y); p.poly([(a - 20, b - 18), (a + 20, b - 18), (a + 20, b + 18), (a - 20, b + 18)], W_, 0); p.line([(a - 20, b + 18), (a - 20, b - 18), (a + 20, b - 18), (a + 20, b + 18)], W_, 4, dash=(8, 6)); T(x, y + 6, 'T', s=22); T(x + .5, y + 13.5, n, s=22)
    for x, y, n, t in ((905, 896, '35', -25), (1005, 893, '42', -115)):
        a, b = X(x), Z(y); p.line(turned(a, b, t, [(-20, -20), (20, -20), (20, 20), (-20, 20), (-20, -20)]), Y, 5, dash=(12, 6)); p.line(turned(a, b, t, [(22, 0), (50, 0)]), Y, 6); T(x - .5, y + 11, n, Y, 22)
    for x, y, n in ((929.5, 916, '3'), (938, 914.5, '4')):
        a, b = X(x), Z(y); p.poly(turned(a, b, 45, [(-16, -16), (16, -16), (16, 16), (-16, 16)]), W_, 5, fill=(4, 14, 26)); T(x, y - 8, n, s=19)
    T(928.5, 925.5, '11', s=21); T(937, 925.5, '13', s=21)
    p.ring(X(980.5), Z(913.5), 34, C, 5); p.ring(X(980.5), Z(913.5), 20, C, 5); p.ring(X(980.5), Z(913.5), 5, C, 4, fill=C)
    for x, y, d in ((969.5, 919.5, (10, 8)), (959.5, 925, None)):
        a, b = X(x), Z(y); p.ring(a, b, 34, W_, 6, dash=d, fill=(3, 15, 26)); p.poly([(a - 17, b), (a + 8, b - 15), (a + 8, b + 15)], R, 3, fill=R); p.line([(a + 14, b - 16), (a + 14, b + 16)], R, 5)
    p.line([(X(974), Z(925)), (X(976), Z(930))], R, 5); p.line([(X(963), Z(932)), (X(965), Z(936))], R, 5); T(971.5, 934, '22', R, 24); T(959, 940.5, '19', R, 24)
    for x, y, d in ((912, 942, 1), (1010, 938, -1)):
        a, b = X(x), Z(y); p.ring(a, b, 32, W_, 4, dash=(5, 8)); p.poly(turned(a, b, 15 * d, [(-18, -18), (18, -18), (18, 18), (-18, 18)]), W_, 5); p.poly(turned(a, b, 90 * d + 90, [(-9, 0), (7, -9), (7, 9)]), W_, 2, fill=W_); T(x, y + 9.5, '24', s=25)
    p.line([(X(1000), Z(940)), (X(1005), Z(939.5))], W_, 5)
    for x, y in ((929, 939), (936.5, 943), (969.5, 965)): a, b = X(x), Z(y); p.ring(a, b, 27, C, 6); p.line([(a + 6, b - 28), (a + 14, b - 52)], C, 6); T(x, y, '2', C, 18)
    x, y = X(963.5), Z(891); [p.line([(x + a * 9, y + b * 9), (x + a * 34, y + b * 34)], W_, 6) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    for x, t in ((879, 'DEP'), (919, 'DCPL'), (957.5, 'NORM'), (1036, 'CNTL')): T(x, 758.5, t)
    x = X(832.5); p.poly([(x - 26, Z(804.5)), (x, Z(799)), (x + 26, Z(804.5))], W_, 5); p.poly([(x - 26, Z(818.5)), (x, Z(824)), (x + 26, Z(818.5))], W_, 5); T(832.5, 812, '160', s=29)
    for x, y, t, s in ((823, 872, 'TN', 27), (823, 921, 'PICT', 27), (824, 939, '340 22', 23), (824, 946, '000 00', 23), (823, 962, 'DNR', 27)): T(x, y, t, s=s, a='lm')
    for y, t, s in ((783, 'XMT', 21), (789, 'L16', 21), (795, 'INDX23', 21), (830, 'RPT', 28), (838, 'FZ', 28), (872.5, 'DEL', 28), (881, 'TKS', 28), (917, 'FR', 28), (925, 'ON', 28), (959.5, 'C', 26), (967, 'Z', 26), (979.5, '349 22', 22)): T(1093.5, y, t, s=s, a='rm')
    p.ring(X(832), Z(1003), 25, C, 6); p.poly([(X(836), Z(998)), (X(839.5), Z(1000)), (X(836.5), Z(1002))], C, 2, fill=C); T(843.5, 1000.5, '040°', C, 22); T(844, 1006.5, '45', C, 22)
    T(919.5, 1019, 'HSD', (0, 0, 0), 26, bg=W_); T(959, 1019, 'TGP'); T(997.5, 1019, 'ASR')
    p.d.rectangle([0, int(top * Q), w * Q, h * Q], fill=(2, 14, 26)); g = np.linspace(0, 1, int((h - top) * Q))[:, None, None]; p.i.paste(Image.fromarray(np.broadcast_to(np.array([[[1, 9, 20]]]) * (1 - g) + np.array([[[4, 30, 46]]]) * g, (g.shape[0], w * Q, 3)).astype(np.uint8)), (0, int(top * Q)))
    p.poly([(5, 5), (w - 5, 5), (w - 5, top - 7), (5, top - 7)], (245, 215, 40), 9); p.line([(0, top + 4), (w, top + 4)], (120, 125, 130), 8)
    cx, cy = X(962), Z(1076.5)
    p.poly([(cx, Z(1037)), (cx + 13, cy - 72), (cx - 13, cy - 72)], W_, 4, fill=(120, 126, 130)); p.ring(cx, cy, 75, W_, 9, fill=(3, 18, 30)); T(962, 1077, 'RDY', G, 29)
    for s in (-1, 1):
        p.poly([(cx + s * 78, cy - 12), (cx + s * 86 * k, cy - 2), (cx + s * 86 * k, cy + 2), (cx + s * 78, cy + 10)], W_, 3, fill=(150, 155, 158))
        def store(x, y, r, c, full=False):
            a, b = X(962 + s * x), Z(y); p.ring(a, b, r * k, c, 5, fill=c if full else (3, 18, 30)); [p.line([(a + i * r * k * .75, b + j * r * k * .75), (a + i * r * k * 1.5, b + j * r * k * 1.5)], c, 5) for i in (-1, 1) for j in (-1, 1)]
        store(88, 1076, 3.1, W_); store(73, 1084, 3.1, W_); p.line([(X(962 + s * 73), Z(1077)), (X(962 + s * 73), Z(1080))], W_, 5)
        for x, y, full in ((60, 1083, 0), (43, 1083, 0), (51.5, 1090, s < 0)): store(x, y, 3., G, full)
        T(962 + s * 51.5, 1081.5, '3', G, 22); a, b = X(962 + s * 26), Z(1088); p.line([(a, Z(1077)), (a, b - 30)], W_, 5); p.ring(a, b, 6.3 * k, (190, 194, 196), 6, fill=(26, 26, 28)); p.line([(a - 30, b), (a + 30, b)], (190, 194, 196), 5)
    T(828, 1087.5, 'MSL', s=24, a='lm'); T(828, 1095, '6  120C5', G, 24, a='lm'); T(962, 1110, '510GUN', s=24)
    for i, q in enumerate('WOV'): T(827.5, 1040 + i * 8, q, (0, 0, 0), 25, bg=W_)
    for i, q in enumerate('6X8'): T(1084, 1041 + i * 7.8, q, s=26)
    for i, q in enumerate('EFI'): T(1085.5, 1086 + i * 7.4, q, s=26)
    return p.done()


def aidews():
    """radar warning: who is looking at us"""
    n = 768; p = Pic(n, n, (3, 4, 4)); c = n / 2 + 6; o = n / 2 - 4; g = (170, 178, 178); X = lambda v: (v - 672.5) * n / 97.; Z = lambda v: (v - 469) * n / 87.5
    for r in (358, 232, 104): p.ring(c, o, r * .97, g, 4)
    p.line([(c - 350, o), (c + 350, o)], g, 3); p.line([(c, o - 350), (c, o + 350)], g, 3)
    for i in range(36): a = math.radians(i * 10); r = 347; q = 20 if i % 3 else 34; p.line([(c + r * math.cos(a), o + r * math.sin(a)), (c + (r - q) * math.cos(a), o + (r - q) * math.sin(a))], g, 4)
    O = (240, 90, 45); p.line([(c, o), (c - 130, o + 62)], O, 6)
    for x, y, t in ((c - 140, o + 68, '21'), (c + 52, o - 40, '2')): p.poly(turned(x, y, 45, [(-42, -42), (42, -42), (42, 42), (-42, 42)]), O, 5); p.poly(turned(x, y, -18 if t == '2' else -28, [(-30, -26), (30, -26), (30, 26), (-30, 26)]), O, 4); p.text(x, y, t, O, 26)
    p.line([(c, o), (c + 92, o + 170)], Y, 6); p.poly([(c + 112, o + 205), (c + 130, o + 240), (c + 94, o + 240)], Y, 3, fill=Y)
    p.line([(c - 30, o - 12), (c - 260, o - 105)], G, 5, dash=(26, 16)); p.poly(turned(c - 285, o - 112, 45, [(-22, -22), (22, -22), (22, 22), (-22, 22)]), G, 4); p.text(c - 285, o - 112, 'A', G, 22)
    p.text(24, 40, 'AUTO', W_, 32, a='lm'); p.text(24, n - 36, 'FCR', Y, 32, a='lm'); p.text(n - 20, n - 36, 'CMBT', W_, 32, a='rm')
    for i, q in enumerate('CHAF'): p.text(26, 110 + i * 40, q, G, 26)
    for i, q in enumerate('OFF1'): p.text(26, 540 + i * 38, q, G, 26)
    for i, q in enumerate('^v'): p.text(n - 24, 116 + i * 36, q, G, 28)
    for i, q in enumerate('SYS2'): p.text(n - 24, 530 + i * 38, q, G, 26)
    return p.done()


def ded():
    w, h = 1536, 504; p = Pic(w, h, (4, 26, 14)); X = lambda v: (v - 855) * w / 222.5; Z = lambda v: (v - 488) * h / 73.; c = (70, 250, 80)
    T = lambda x, y, t, a='lm': p.text(X(x), Z(y), t, c, 52, 'Hud', a, sx=1.12)
    T(862.5, 501, 'UHF'); T(895.5, 501, '375.00'); T(1070, 501, '1', 'rm'); T(1041.5, 501, 'HOME', 'rm'); T(1045, 513, '345°', 'rm'); T(1070, 513, '25', 'rm'); T(863.5, 525.5, 'VHF'); T(909, 525.5, '1'); T(1070, 525, '10:45:28', 'rm'); T(864, 538, 'KDFW'); T(864.5, 550, 'M123C45A3314'); T(1069, 549.5, 'T121X', 'rm')
    x, y = X(1046.5), Z(500.5); p.poly([(x, y - 27), (x + 11, y - 5), (x - 11, y - 5)], c, 2, fill=c); p.poly([(x, y + 27), (x + 11, y + 5), (x - 11, y + 5)], c, 2, fill=c)
    a = np.asarray(p.i).astype(np.float32); yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]; grid = np.where((yy % (5 * Q) < 1) | (xx % (5 * Q) < 1), .78, 1.); p.i = Image.fromarray((a * grid[..., None]).astype(np.uint8)); return p.done()


def attitude():
    """the small stand-by flight display"""
    w, h = 768, 768; p = Pic(w, h, (6, 6, 8)); X = lambda v: (v - 1159) * w / 95.; Z = lambda v: (v - 456) * h / 95.; WW = (245, 245, 245)
    L, R_ = X(1177), X(1233); p.d.rectangle([0, 0, w * Q, h * Q], fill=(8, 8, 10)); [p.d.rectangle([a * Q, Z(468) * Q, b * Q, Z(551) * Q], fill=(122, 126, 130)) for a, b in ((0, L), (R_, w))]
    p.d.rectangle([L * Q, Z(468.5) * Q, R_ * Q, Z(503) * Q], fill=(28, 140, 205)); p.d.rectangle([L * Q, Z(503) * Q, R_ * Q, Z(540) * Q], fill=(120, 92, 66)); c = (L + R_) / 2; T = lambda x, y, t, s=36, a='mm', **k: p.text(X(x), Z(y), t, WW, s, 'Label', a, sx=1.12, **k)
    for y, l, t in ((487, 52, '10'), (491, 18, 0), (494.5, 30, 0), (498.5, 18, 0), (510, 18, 0), (514, 30, 0), (518, 52, '10'), (522, 18, 0), (526, 30, 0), (530, 18, 0)):
        p.line([(c - l, Z(y)), (c + l, Z(y))], WW, 5)
        if t: p.text(c - l - 26, Z(y), t, WW, 26, 'Label'); p.text(c + l + 26, Z(y), t, WW, 26, 'Label')
    for a in (-60, -45, -30, -20, -10, 10, 20, 30, 45, 60): r = 250; q = math.radians(a - 90); y0 = Z(500); p.line([(c + r * math.cos(q), y0 + r * math.sin(q)), (c + (r + 30) * math.cos(q), y0 + (r + 30) * math.sin(q))], WW, 5)
    y = Z(474); p.poly([(c, y), (c + 18, y + 26), (c - 18, y + 26)], WW, 3, fill=WW); p.poly([(c - 26, y + 34), (c + 26, y + 34), (c + 20, y + 46), (c - 20, y + 46)], WW, 3, fill=WW)
    y = Z(503); [p.line([(c + s * 160, y), (c + s * 70, y), (c + s * 70, y + 18)], (10, 10, 10), 16) or p.line([(c + s * 160, y), (c + s * 70, y), (c + s * 70, y + 18)], WW, 5) for s in (-1, 1)]; p.d.rectangle([(c - 9) * Q, (y - 9) * Q, (c + 9) * Q, (y + 9) * Q], fill=WW)
    p.poly([(c - 13, Z(536)), (c + 13, Z(536)), (c, Z(541))], WW, 3, fill=WW)
    for y, t in ((473, '480'), (486.5, '460'), (527, '420'), (540.5, '400')): T(1167, y, t, 38)
    for y, t in ((484, '16200'), (519.5, '15800'), (536.5, '15600')): T(1244, y, t, 34)
    for y in range(470, 548, 7): p.line([(L - 16, Z(y)), (L - 2, Z(y))], WW, 4); p.line([(R_ + 2, Z(y)), (R_ + 14, Z(y))], WW, 4)
    for x0, x1, y0, y1, t, s in ((1159.5, 1176, 497, 508, '450', 46), (1229.5, 1253.5, 498, 508, '16000', 42)): p.d.rectangle([X(x0) * Q, Z(y0) * Q, X(x1) * Q, Z(y1) * Q], fill=(0, 0, 0), outline=WW, width=3 * Q); T((x0 + x1) / 2, (y0 + y1) / 2, t, s)
    T(1168, 513, '.82', 30, bg=(0, 0, 0)); T(1243, 513, '+8.2', 28, bg=(0, 0, 0)); [p.d.rectangle([X(a) * Q, Z(457.5) * Q, X(b) * Q, Z(467) * Q], fill=(0, 0, 0), outline=WW, width=3 * Q) for a, b in ((1162, 1183), (1203, 1253.5))]; T(1172.5, 462.3, '0.82M', 44); T(1217, 462.3, '1020mb', 40); T(1240, 462.3, '30.14in', 40)
    p.d.rectangle([L * Q, Z(541) * Q, R_ * Q, h * Q], fill=(8, 8, 10)); [T(x, 546.5, t, 42) for x, t in ((1184, '350'), (1203, '000'), (1222, '010'))]; [p.line([(X(1184 + i * 3.8), Z(541)), (X(1184 + i * 3.8), Z(543))], WW, 4) for i in range(11)]
    return p.done()


def gauge(kind):
    """engine instruments: green numbers on dark glass"""
    size = dict(oil=(31, 17), flow=(41, 18), rpm=(49, 42), temp=(49, 45), noz=(49, 43))[kind]; k = 12; w, h = size[0] * k, size[1] * k; p = Pic(w, h, (12, 26, 13)); g = (50, 245, 75); f = (30, 80, 42)
    if kind in ('oil', 'flow'): seven(p, w * .80, h * .48, dict(oil='55', flow='85')[kind], h * .56, g); return p.done()
    cx, cy, r = dict(rpm=(w * .46, h * .56, w * .41), temp=(w * .47, h * .62, w * .42), noz=(w * .48, h * .58, w * .40))[kind]
    a0, a1, v, t = dict(rpm=(-122, 0, -17, '88'), temp=(-188, -32, -44, '830'), noz=(-180, 0, -170, '19'))[kind]
    if kind == 'rpm': [p.line([(cx + r * math.cos(q), cy + r * math.sin(q)), (cx + r * .84 * math.cos(q), cy + r * .84 * math.sin(q))], g, 8) for q in (math.radians(-160),)]
    if kind == 'noz': [p.line([(cx + r * math.cos(q), cy + r * math.sin(q)), (cx + r * .82 * math.cos(q), cy + r * .82 * math.sin(q))], g, 10) for q in (math.radians(a) for a in (-180, -135, -90, -45, 0))]
    else: p.arc(cx, cy, r, a0, a1, g, 11); [p.line([(cx + r * math.cos(q), cy + r * math.sin(q)), (cx + r * .84 * math.cos(q), cy + r * .84 * math.sin(q))], g, 6) for q in (math.radians(a0), math.radians(a1))]
    q = math.radians(v); s = 1 if kind != 'noz' else .85; n = (-math.sin(q), math.cos(q)); base = (cx + r * .12 * math.cos(q), cy + r * .12 * math.sin(q)); p.poly([(base[0] + n[0] * 6, base[1] + n[1] * 6), (cx + r * s * math.cos(q), cy + r * s * math.sin(q)), (base[0] - n[0] * 6, base[1] - n[1] * 6)], g, 3, fill=g)
    seven(p, w * .80, h * .78, t, h * .19, g); p.line([(w * .06, h * .96), (w * .94, h * .96)], f, 5); return p.done()


def fuel(t, w, h):
    p = Pic(int(w * 14), int(h * 14), (12, 26, 13)); x, u = p.w * .94, p.h * .60
    for q in reversed(t.split(' ')): seven(p, x, p.h * .50, q, u, (50, 245, 75)); x -= u * (.82 * len(q) + .22)
    return p.done()


def hud(LW=.82):
    """head-up display, green light on glass. Clear where nothing is drawn. In the coordinates of the view: 760..1165, 10..390"""
    k = 5; w, h = 410 * k, 380 * k; p = Pic(w, h, (0, 0, 0)); g = (60, 255, 80); X = lambda v: (v - 755) * k; Z = lambda v: (v - 12) * k
    L = lambda q, d=None, s=1.35: p.line([(X(a), Z(b)) for a, b in q], g, s * k * LW, dash=d); T = lambda x, y, t, s=8.2, a='mm': p.text(X(x), Z(y), t, g, s * k, 'Hud', a, sx=1.05); O = lambda x, y, r, s=1.35: p.ring(X(x), Z(y), r * k, g, s * k)
    for s in (-1, 1): L([(957.5 + s * 25.5, 64), (957.5 + s * 25.5, 56), (957.5 + s * 72, 56)])
    T(877.5, 57, '5'); T(1039.5, 56, '5'); [L([(962 + a * 3, 60 + b * 3), (962 + a * 8.5, 60 + b * 8.5)]) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    L([(1000, 67.5), (1029, 67.5), (1029, 96), (1000, 96), (1000, 67.5)]); L([(1014.5, 77), (1019, 81.5), (1014.5, 86), (1010, 81.5), (1014.5, 77)], s=1.2); [L([(1014.5 + a * 5, 81.5 + b * 5), (1014.5 + a * 10, 81.5 + b * 10)], s=1.2) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    T(1037.5, 83, '26'); T(1002, 104, '19K'); T(1029, 104, '17L'); O(937, 113, 4); L([(936, 109), (933, 101)]); O(956, 118, 5.5); L([(942, 118), (950.5, 118)]); L([(961.5, 118), (970, 118)]); L([(956, 112.5), (956, 108)])
    T(867.5, 120, '1.0'); L([(798, 143.5), (929, 143.5)], s=1.7); L([(983, 143.5), (1127, 143.5)], s=1.7); O(954.5, 174, 37, 1.5); O(945, 165, 5.8); p.poly([(X(930), Z(137.5)), (X(941), Z(133)), (X(939), Z(143))], g, 2, fill=g)
    for i in range(17): y = 135 + i * 4.2; q = 6 if i in (3, 8, 13) else 3.5; L([(863.5 - q, y), (863.5, y)], s=1.1); L([(1072, y), (1072 + q, y)], s=1.1)
    T(844, 149.5, '50'); T(845, 190.5, '40'); T(832, 169.5, '450'); L([(821, 163), (844, 163), (849.5, 169.5), (844, 176), (821, 176), (821, 163)], s=1.1); T(870.5, 164, 'C'); L([(867, 170), (876, 170)], s=1.1)
    T(1094, 149.5, '16,5'); T(1093, 190.5, '15,5'); T(1107, 168.8, '16,000', s=7.4); L([(1124, 162), (1089, 162), (1082.5, 168.8), (1089, 175.5), (1124, 175.5), (1124, 162)], s=1.1)
    T(1027.5, 118.5, '20°'); T(1029.5, 129.5, '850'); L([(1041, 126), (1045, 129), (1041, 132.5)]); L([(1047, 115), (1060, 115)]); p.poly([(X(1050), Z(122)), (X(1059), Z(118.5)), (X(1059), Z(126))], g, 1.3 * k); O(1050.5, 134, 4); L([(1048, 138), (1048, 193)]); L([(1048, 159.5), (1059, 159.5), (1059, 193.5), (1048, 193.5)]); L([(1048, 200), (1061, 200)]); L([(1059, 169), (1068, 169)]); L([(1051, 137.5), (1060, 137.5)])
    for x, y, t, a in ((890.5, 208, 'ARM', 'rm'), (890.5, 219.5, '0.82', 'rm'), (890.5, 231.5, '4.1', 'rm'), (859, 243.5, '6', 'mm'), (886, 243, 'C5', 'rm'), (1031, 231, 'R', 'mm'), (1078, 243, 'AL 400', 'rm'), (1072.5, 254.5, 'F026.1', 'rm'), (1074, 266, '850', 'rm'), (1076.5, 277.5, '038>03', 'rm'), (1061.5, 231, '15.800', 'mm'), (900, 289.5, 'V055', 'rm'), (865, 289.5, 'H014', 'rm')): T(x, y, t, a=a)
    L([(1042, 225), (1081, 225), (1081, 237), (1042, 237), (1042, 225)], s=1.1)
    for s in (-1, 1): L([(957.5 + s * 25.5, 241), (957.5 + s * 25.5, 248)]); L([(957.5 + s * 25.5, 248), (957.5 + s * 70, 252)], (11 * k, 6 * k)); L([(957.5 + s * 25.5, 343), (957.5 + s * 25.5, 350)]); L([(957.5 + s * 25.5, 350), (957.5 + s * 70, 354)], (11 * k, 6 * k))
    T(889.5, 244.5, '5'); T(1022.5, 244, '5'); T(890, 346.5, '10'); T(1024.5, 346.5, '10')
    for x, q in ((905, 9), (932, 9), (959, 9), (986, 9), (1013, 9)): L([(x, 253), (x, 253 + q)])
    T(904.5, 272, '35'); T(1012, 272, '01'); T(959, 272, '001'); L([(946, 264.5), (972.5, 264.5), (972.5, 279), (946, 279), (946, 264.5)])
    a = np.asarray(p.done()).astype(np.float32) / 255; al = a.max(2); from scipy.ndimage import gaussian_filter as gf
    glow = gf(al, 6) * .5 + gf(al, 22) * .3; al = np.clip(al + glow * .22, 0, 1); return Image.fromarray((np.dstack([np.full_like(al, .16), np.ones_like(al), np.full_like(al, .28), al]) * 255).astype(np.uint8), 'RGBA')


FUEL = [('total', '12 600', 62, 21), ('lcft', '1 460', 37, 16), ('fwd', '3 100', 37, 16), ('rcft', '1 466', 37, 16), ('lwing', '500', 30, 16), ('aft', '2 800', 37, 16), ('rwing', '500', 30, 16), ('ra', '460', 30, 16), ('rf', '460', 30, 16), ('lext', '420', 37, 16), ('cext', '0', 37, 16), ('rext', '420', 37, 16)]
if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); what = sys.argv[2:]
    J = dict(mfd_left=mfd_left, mfd_right=mfd_right, cpd=cpd, aidews=aidews, ded=ded, attitude=attitude, hud=hud, **{'eng_' + k: (lambda k=k: gauge(k)) for k in ('oil', 'flow', 'rpm', 'temp', 'noz')}, **{'fuel_' + a: (lambda t=t, w=w, h=h: fuel(t, w, h)) for a, t, w, h in FUEL})
    for k, f in J.items():
        if not what or k in what: i = f(); i.save(f'{out}/{k}.png'); print(k, i.size, end=' | ', flush=True)
