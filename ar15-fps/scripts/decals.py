"""Engravings, white fills and grip patterns, drawn in millimetres. R = paint, G = cut depth, B = raised height."""
import math, os, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
PX = 24
_f = {}


def font(name, mm):
    if name not in _f:
        hit = [l.split(':')[0] for l in subprocess.run(['fc-list'], capture_output=True, text=True).stdout.splitlines() if name.lower() in l.lower()]
        _f[name] = hit[0] if hit else None
    return ImageFont.truetype(_f[name], int(mm * PX)) if _f[name] else ImageFont.load_default(int(mm * PX))


class D:
    """canvas over u0..u1 (left to right as seen from outside), v0..v1 (bottom to top)"""
    def __init__(s, u0, u1, v0, v1):
        s.b = (u0, u1, v0, v1)
        s.sz = (int(abs(u1 - u0) * PX), int((v1 - v0) * PX))
        s.ch = [Image.new('L', s.sz, 0) for _ in range(3)]
        s.d = [ImageDraw.Draw(c) for c in s.ch]

    def p(s, u, v):
        u0, u1, v0, v1 = s.b
        return ((u - u0) / (u1 - u0) * s.sz[0], (v1 - v) / (v1 - v0) * s.sz[1])

    def text(s, u, v, t, mm, chs=(0, 1), fnt='Inter-Bold', anchor='mm', rot=0):
        f = font(fnt, mm)
        for c in chs:
            if rot:
                w, h = int(f.getlength(t)) + 8, int(mm * PX * 1.5)
                im = Image.new('L', (w, h), 0)
                ImageDraw.Draw(im).text((w / 2, h / 2), t, 255, f, 'mm')
                im = im.rotate(rot, expand=True, resample=3)
                x, y = s.p(u, v)
                s.ch[c].paste(255, (int(x - im.size[0] / 2), int(y - im.size[1] / 2)), im)
            else:
                s.d[c].text(s.p(u, v), t, 255, f, anchor)

    def line(s, pts, mm, chs=(1,), val=255):
        for c in chs:
            s.d[c].line([s.p(*q) for q in pts], val, max(1, int(mm * PX)), joint='curve')

    def circ(s, u, v, r, mm=None, chs=(0,), val=255):
        a, b = s.p(u, v)
        R = r * PX
        for c in chs:
            s.d[c].ellipse((a - R, b - R, a + R, b + R), fill=None if mm else val, outline=val if mm else None, width=int((mm or 0) * PX))

    def poly(s, pts, chs=(1,), val=255):
        for c in chs:
            s.d[c].polygon([s.p(*q) for q in pts], val)

    def save(s, path, blur=.045):
        Image.merge('RGB', [c.filter(ImageFilter.GaussianBlur(blur * PX)) for c in s.ch]).save(path)


def lower(sgn):
    """right side: u = y forwards; left side: u runs backwards"""
    d = D(-200, 5, -85, -8) if sgn > 0 else D(5, -200, -85, -8)
    if sgn > 0:
        for z, t, h in ((-37.0, 'LEGEND ARMS CO.', 3.1), (-41.4, 'BODYCAM DIVISION', 2.2), (-52.6, 'MODEL  AR-15', 2.7), (-56.6, 'CAL. 5.56 MM', 2.7), (-60.6, 'SER. LGD-00034', 2.7)):
            d.text(-46 if z > -45 else -48, z, t, h, (1,))
        d.text(-137, -37.4, 'SAFE', 2.6)
        d.text(-147.5, -27.8, 'FIRE', 2.6)
    else:
        c = (-44, -46)
        d.circ(*c, 13.2, .7, (1,))
        d.circ(*c, 11.6, .35, (1,))
        d.text(*c, 'AR', 10.5, (1,), 'Inter-Black')
        d.text(c[0], c[1] - 7.4, 'LEGENDARY', 2.0, (1,))
        d.text(-133, -37.4, 'SAFE', 2.6)
        d.text(-147.5, -13.9, 'FIRE', 2.6)
    return d


def rails():
    """top view, u = x, v = y"""
    d = D(-12, 12, -180, 392)
    for k in range(13):
        d.text(4.6, -19 - 10.008 * k, f'T{13 - k}', 2.5, rot=0)
    for k in range(37):
        if k % 2 == 0:
            d.text(4.6, 12.2 + 10.008 * k, f'{k + 14}', 2.5)
    return d


def icons():
    """back of the reticle selector: seen from behind, u = x, v = z above the rail"""
    d = D(-12, 12, 2, 26)
    c0, R = (0, 14.4), 8.1
    for i, a in enumerate((205, 155, 105, 55)):
        u, v = c0[0] + R * math.cos(math.radians(a)), c0[1] + R * math.sin(math.radians(a))
        if i == 0:
            d.circ(u, v, 1.35, .25)
            d.circ(u, v, .35)
            for q in range(4):
                e = (math.cos(q * math.pi / 2), math.sin(q * math.pi / 2))
                d.line([(u + e[0] * 1.35, v + e[1] * 1.35), (u + e[0] * 2.1, v + e[1] * 2.1)], .25, (0,))
        elif i == 1:
            d.circ(u, v, .6)
        elif i == 2:
            for q in range(4):
                e = (math.cos(q * math.pi / 2), math.sin(q * math.pi / 2))
                d.line([(u + e[0] * .6, v + e[1] * .6), (u + e[0] * 1.9, v + e[1] * 1.9)], .28, (0,))
        else:
            d.circ(u, v, 1.5, .28)
            d.circ(u, v, .45)
    return d


def sight_side(sgn):
    d = D(-110, -24, 20, 88) if sgn > 0 else D(-24, -110, 20, 88)
    d.text(-57.4, 45.6, 'R' if sgn > 0 else 'L', 3.6, (0, 1), 'Inter-Bold')
    a = np.radians(np.linspace(-40, 40, 14))
    d.line([(-64 + 5.6 * math.cos(q) * (1 if sgn > 0 else -1) * -1, 45.5 + 5.6 * math.sin(q)) for q in a], .35, (0,))
    d.circ(-52, 47.4, .6)
    d.circ(-86, 46.8, .7)
    d.text(-66, 34.6, 'REFLEX  1X', 2.4, (0, 1))
    return d


def dial():
    """rim of the brightness dial, u = angle * 14.4 mm"""
    U = 14.4 * math.pi
    d = D(-U, U, 48, 56)
    for k in range(12):
        a = (k + .5 - 6) * 2 * U / 12
        d.text(a, 51.6, ['R', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11'][(k + 6) % 12], 3.9, (0, 1), 'Inter-Bold')
    return d


def supp():
    """cylinder around the bore, u = angle * 19.8, v = y"""
    U = 19.8 * math.pi
    d = D(-U, U, 480, 590)
    for off in (0, U):
        for t, h, dv in (('LEGEND  SILENT-7', 3.4, 0), ('5.56 MM   SER. S7-0034', 2.4, 5.2)):
            for s in (-1, 1):
                d.text(off * s + dv, 520, t, h, (1,), rot=90)
    return d


def fore(sgn):
    """grip pattern of the folding grip in its own frame: u = y, v = z below the hinge"""
    d = D(-22, 22, -126, 22) if sgn > 0 else D(22, -22, -126, 22)
    # gear outline round the hinge
    a = np.linspace(0, 2 * np.pi, 18 * 12, endpoint=False)
    r = 12.2 + .75 * np.sign(np.sin(18 * a))
    pts = np.c_[r * np.cos(a), r * np.sin(a)]
    d.line(list(map(tuple, pts)) + [tuple(pts[0])], .42)
    # wavy border down the back
    z = np.linspace(-15, -100, 160)
    d.line([(-9.4 + 1.0 * math.sin(q * 1.15) + (q + 15) * -.004, q) for q in z], .5)
    # four finger pads of small rounded blocks, bent like fingerprints
    for k in range(4):
        zc = -30.5 - 21.5 * k
        for i in range(-6, 14):
            for j in range(-6, 16):
                u = -5.2 + (i + 6) * 1.95
                v = zc + j * 1.75 + .055 * (u + 1) ** 2 * (-1 if k % 2 else -1) * .5
                rr = math.hypot((u + 1.5) / 8.0, (v - zc) / 9.4)
                if u < -1.5 and rr > 1 or abs(v - zc) > 8.9:
                    continue
                s = .68
                q = [d.p(u - .8, v + s), d.p(u + .8, v - s)]
                x0, x1 = sorted((q[0][0], q[1][0]))
                y0, y1 = sorted((q[0][1], q[1][1]))
                d.d[2].rounded_rectangle((x0, y0, x1, y1), 7, 255)
        t = np.radians(np.linspace(90, 270, 40))
        for m, w in ((9.4, .5), (10.6, .4)):
            d.line([(-1.2 + (m - .8) * math.cos(q), zc + m * math.sin(q)) for q in t], w)
    return d


def clamp(sgn):
    d = D(180, 250, -42, -20) if sgn > 0 else D(250, 180, -42, -20)
    d.text(200.5, -31, 'TAC-FOLD', 3.4, (2,), 'Inter-Black')
    d.text(228.5, -31, 'LEGEND', 3.0, (2,), 'Inter-Black')
    return d


def pgrip(sgn):
    d = D(-215, -135, -178, -30) if sgn > 0 else D(-135, -215, -178, -30)
    pan = np.array([(-175.6, -90), (-151.6, -90), (-167, -166), (-200, -161)])
    m = Image.new('L', d.sz, 0)
    ImageDraw.Draw(m).polygon([d.p(*q) for q in pan], 255)
    for i in range(-90, 90):
        d.line([(-240 + i * 1.7 + 60, -200), (-240 + i * 1.7 + 170, -30)], .5, (1,))
        d.line([(-240 + i * 1.7 + 170, -200), (-240 + i * 1.7 + 60, -30)], .5, (1,))
    d.ch[1] = Image.composite(d.ch[1], Image.new('L', d.sz, 0), m)
    d.d[1] = ImageDraw.Draw(d.ch[1])
    cen = pan.mean(0)
    e = cen + (pan - cen) * 1.05
    d.line(list(map(tuple, e)) + [tuple(e[0])], .5)
    d.d[1].ellipse((*[q - 5.4 * PX for q in d.p(-176, -147)], *[q + 5.4 * PX for q in d.p(-176, -147)]), 0)
    d.circ(-176, -147, 5.4, .45, (1,))
    d.text(-176, -147, 'AR', 5, (1,), 'Inter-Black')
    for z in np.arange(-150, -100, 3.2):                                # front-strap grooves
        u = np.interp(z, [-174, -150, -135, -120, -105, -90], [-161.5, -156.4, -153.4, -150, -146, -142.6])
        d.line([(u - 5.5, z), (u + 3, z)], .9)
    return d


def mag(sgn):
    d = D(-80, 12, -190, -70) if sgn > 0 else D(12, -80, -190, -70)
    d.text(-34, -128, '5.56 x 45', 3.0, (1,), rot=-17 * sgn)
    d.text(-30, -139, '30 RD', 2.6, (1,), rot=-17 * sgn)
    return d


def build(out):
    os.makedirs(out, exist_ok=True)
    R = {}
    def s(n, d):
        d.save(f'{out}/{n}.png')
        R[n] = d.b
    for g, k in ((1, 'R'), (-1, 'L')):
        for n, f in (('lower', lower), ('sight', sight_side), ('fore', fore), ('clamp', clamp), ('pgrip', pgrip), ('mag', mag)):
            s(n + k, f(g))
    s('rails', rails()); s('icons', icons()); s('dial', dial()); s('supp', supp())
    return R
