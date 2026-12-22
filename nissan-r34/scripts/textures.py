"""Draws the gauge faces, multi-function display, stereo screen and labels with PIL."""
import math, os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures')
os.makedirs(OUT, exist_ok=True)
_fc = [x.split(':')[0].strip() for x in subprocess.run(['fc-list'], capture_output=True, text=True).stdout.splitlines()]


def F(name, size):
    return ImageFont.truetype(next(p for p in _fc if p.endswith(name)), size)


OR = (255, 176, 52)
RED = (255, 48, 30)


def polar(c, r, deg):
    a = math.radians(deg)
    return c[0] + r * math.cos(a), c[1] - r * math.sin(a)


def dial(n, start, end, majors, minors, labels, rl=None, face=(128, 134, 148), lab_r=.70, fs=.105, title=None, extra=None, name='dial'):
    S = n
    im = Image.new('RGB', (S, S), (4, 4, 5))
    d = ImageDraw.Draw(im)
    c = (S / 2, S / 2)
    R = S * .49
    for k in range(60):
        t = k / 60
        v = 1 - .38 * (1 - t)
        r = R * (1 - .9 * t)
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=tuple(int(f * v) for f in face))
    glow = Image.new('RGB', (S, S), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    for k in range(majors * minors + 1):
        a = start + (end - start) * k / (majors * minors)
        big = k % minors == 0
        col = RED if rl is not None and k / (majors * minors) >= rl else OR
        p0, p1 = polar(c, R * .965, a), polar(c, R * (.855 if big else .905), a)
        for q in (g, d):
            q.line([p0, p1], fill=col, width=int(S * (.011 if big else .0055)))
    f = F('InterDisplay-BoldItalic.otf' if 'InterDisplay-BoldItalic.otf' in ' '.join(_fc) else 'Inter-BoldItalic.otf', int(S * fs))
    for k, s in enumerate(labels):
        if s is None:
            continue
        a = start + (end - start) * k / (len(labels) - 1)
        p = polar(c, R * lab_r, a)
        for q in (g, d):
            q.text(p, s, font=f, fill=OR, anchor='mm')
    if extra:
        extra(d, g, c, R, S)
    b = glow.filter(ImageFilter.GaussianBlur(S * .010))
    from PIL import ImageChops
    im = ImageChops.add(im, b.point(lambda v: int(v * .55)))
    im.save(os.path.join(OUT, name + '.png'))


def build():
    def tach(d, g, c, R, S):
        d.text((c[0], c[1] - R * .30), 'x1000r/min', font=F('Inter-SemiBoldItalic.otf', int(S * .042)), fill=(30, 32, 38), anchor='mm')
        # boost meter in the lower third
        b = (c[0], c[1] + R * .56)
        r = R * .50
        d.pieslice([b[0] - r, b[1] - r * .62, b[0] + r, b[1] + r * 1.1], 180, 360, fill=(12, 12, 14))
        d.rectangle([b[0] - r, b[1] + r * .20, b[0] + r, b[1] + r * .32], fill=(12, 12, 14))
        for k in range(13):
            a = 172 - 164 * k / 12
            p0 = (b[0] + r * .92 * math.cos(math.radians(a)), b[1] + r * .24 - r * .80 * math.sin(math.radians(a)))
            p1 = (b[0] + r * .78 * math.cos(math.radians(a)), b[1] + r * .24 - r * .66 * math.sin(math.radians(a)))
            for q in (d, g):
                q.line([p0, p1], fill=OR, width=int(S * (.009 if k % 3 == 0 else .005)))
        f = F('Inter-BoldItalic.otf', int(S * .052))
        for s, x, y in (('-7', -.60, .06), ('0', -.02, -.30), ('+14', .58, .06)):
            for q in (d, g):
                q.text((b[0] + r * x, b[1] + r * y), s, font=f, fill=OR, anchor='mm')
        d.text((b[0], b[1] + r * .04), 'x100kPa', font=F('Inter-Medium.otf', int(S * .028)), fill=(230, 160, 60), anchor='mm')

    def speed(d, g, c, R, S):
        f1, f2 = F('DejaVuSerif-Bold.ttf', int(S * .070)), F('DejaVuSerif-Bold.ttf', int(S * .095))
        d.text((c[0], c[1] - R * .47), 'GT', font=f1, fill=(200, 30, 24), anchor='mm')
        d.text((c[0] + S * .008, c[1] - R * .33), 'R', font=f2, fill=(220, 24, 20), anchor='mm')
        d.text((c[0], c[1] + R * .33), 'km/h', font=F('Inter-SemiBoldItalic.otf', int(S * .052)), fill=(34, 36, 42), anchor='mm')
        w, h = R * .40, R * .115
        y = c[1] + R * .62
        for q, col in ((d, (250, 244, 226)), (g, (150, 140, 118))):
            q.rounded_rectangle([c[0] - w, y - h, c[0] + w, y + h], h * .5, fill=col)
        d.text((c[0] + w * .85, y), '18110', font=F('DejaVuSansMono-Bold.ttf', int(S * .072)), fill=(24, 24, 28), anchor='rm')
        d.text((c[0] - w * .88, y + h * .3), 'ODO', font=F('Inter-Bold.otf', int(S * .032)), fill=(24, 24, 28), anchor='lm')

    dial(1400, 222, -42, 10, 5, [str(i) for i in range(11)], .8, name='tach', extra=tach, fs=.115)
    dial(1400, 226, -46, 16, 2, ['0', '20', '40', '60', '80', '100', '120', '140', '160', '180', '200', '220', '240', '260', '280', '300', '320'], None, name='speedo', extra=speed, fs=.056, lab_r=.755)

    def temp(d, g, c, R, S):
        f = F('Inter-BlackItalic.otf', int(S * .15))
        for s, a in (('C', 205), ('H', 25)):
            for q in (d, g):
                q.text(polar(c, R * .58, a), s, font=f, fill=OR, anchor='mm')
        x, y = c[0], c[1] - R * .48
        for q in (d, g):
            q.line([(x, y - S * .08), (x, y + S * .05)], fill=OR, width=int(S * .02))
            q.ellipse([x - S * .028, y + S * .03, x + S * .028, y + S * .086], fill=OR)
            for k in (-.06, -.03):
                q.line([(x, y + k * S), (x + S * .04, y + k * S)], fill=OR, width=int(S * .012))

    def fuel(d, g, c, R, S):
        f = F('Inter-BlackItalic.otf', int(S * .15))
        for s, a in (('E', 238), ('F', 62)):
            for q in (d, g):
                q.text(polar(c, R * .58, a), s, font=f, fill=OR, anchor='mm')
        x, y = c[0] + R * .42, c[1] + R * .02
        for q in (d, g):
            q.rounded_rectangle([x - S * .045, y - S * .055, x + S * .030, y + S * .06], S * .01, fill=OR)
        d.rectangle([x - S * .032, y - S * .040, x + S * .017, y - S * .008], fill=(110, 116, 130))
    dial(700, 200, 20, 4, 1, [None] * 5, None, name='temp', extra=temp)
    dial(700, 250, 70, 4, 2, [None] * 5, None, name='fuel', extra=fuel)

    # aftermarket pillar gauge
    def aux(d, g, c, R, S):
        d.text((c[0], c[1] + R * .30), 'TURBO', font=F('Inter-Bold.otf', int(S * .085)), fill=(230, 232, 240), anchor='mm')
        d.text((c[0], c[1] + R * .50), 'x100kPa', font=F('Inter-Medium.otf', int(S * .055)), fill=(200, 204, 214), anchor='mm')
    dial(700, 225, -45, 9, 5, ['-1', None, '0', None, '.5', None, '1.0', None, '1.5', '2.0'], None, face=(10, 10, 12), name='pillar_gauge', extra=aux, fs=.10, lab_r=.66)

    # multi-function display: boost page on the pale LCD
    W, H = 1600, 900
    im = Image.new('RGB', (W, H), (236, 242, 214))
    d = ImageDraw.Draw(im)
    blue, dk = (26, 60, 150), (24, 30, 40)
    d.rectangle([0, 0, W, 104], fill=(30, 62, 140))
    d.text((40, 52), 'GT-R  MULTI FUNCTION DISPLAY', font=F('Inter-BoldItalic.otf', 50), fill=(255, 255, 255), anchor='lm')
    rows = [('BOOST', 'x100kPa', .62, '+0.72'), ('THROTTLE', '%', .38, '38'), ('INJECTOR', '%', .45, '45'), ('WATER TEMP', '°C', .56, '84'), ('OIL TEMP', '°C', .60, '92'), ('EXHAUST', '°C', .52, '610')]
    for i, (n, u, v, t) in enumerate(rows):
        y = 170 + i * 118
        d.text((50, y + 30), n, font=F('Inter-ExtraBold.otf', 44), fill=dk, anchor='lm')
        d.rounded_rectangle([440, y, 1180, y + 60], 8, fill=(190, 200, 176), outline=dk, width=3)
        for k in range(37):
            if k / 37 < v:
                x = 448 + k * 19.8
                d.rectangle([x, y + 8, x + 14, y + 52], fill=(214, 46, 30) if k > 29 else blue)
        d.text((1400, y + 30), t, font=F('InterDisplay-Bold.otf', 66), fill=dk, anchor='rm')
        d.text((1420, y + 34), u, font=F('Inter-Medium.otf', 34), fill=dk, anchor='lm')
    im.save(os.path.join(OUT, 'mfd.png'))

    # double-DIN stereo
    W, H = 1600, 900
    im = Image.new('RGB', (W, H))
    p = im.load()
    for y in range(H):
        for x in range(0, W):
            t = y / H
            s = .5 + .5 * math.sin(x * .004 + y * .003)
            p[x, y] = (int(60 + 60 * s * (1 - t)), int(74 + 70 * (1 - t) * s), int(150 + 80 * (1 - t)))
    d = ImageDraw.Draw(im)
    d.text((70, 90), 'iPod', font=F('InterDisplay-Bold.otf', 130), fill=(250, 250, 255), anchor='lm')
    d.text((1530, 80), '18:52', font=F('Inter-SemiBold.otf', 70), fill=(235, 238, 255), anchor='rm')
    d.rounded_rectangle([70, 210, 470, 610], 20, fill=(24, 26, 60), outline=(220, 224, 255), width=4)
    d.text((270, 410), '♪', font=F('DejaVuSans.ttf', 260), fill=(160, 170, 255), anchor='mm')
    for i, s in enumerate(('Night Expressway', 'Bayside Line', 'R34 Mix')):
        d.text((540, 270 + i * 110), s, font=F('Inter-SemiBold.otf', 76 if i == 0 else 58), fill=(255, 255, 255) if i == 0 else (206, 212, 246), anchor='lm')
    d.rounded_rectangle([540, 600, 1500, 616], 8, fill=(120, 126, 190))
    d.rounded_rectangle([540, 600, 930, 616], 8, fill=(255, 255, 255))
    d.rectangle([0, 720, W, H], fill=(18, 18, 40))
    for i, s in enumerate(('|◀', '▶', '▶|', '≡', '☰')):
        d.text((180 + i * 310, 810), s, font=F('DejaVuSans.ttf', 92), fill=(226, 230, 255), anchor='mm')
    im.save(os.path.join(OUT, 'stereo.png'))

    # climate LCD
    im = Image.new('RGB', (1200, 160), (214, 236, 214))
    d = ImageDraw.Draw(im)
    d.text((60, 84), 'AUTO', font=F('Inter-Bold.otf', 72), fill=(30, 40, 30), anchor='lm')
    d.text((620, 84), '22.0°C', font=F('DejaVuSansMono-Bold.ttf', 112), fill=(20, 30, 20), anchor='mm')
    for i in range(6):
        d.rectangle([900 + i * 36, 118 - i * 14, 924 + i * 36, 126], fill=(20, 30, 20) if i < 3 else (170, 190, 170))
    im.save(os.path.join(OUT, 'climate.png'))


def engine_labels():
    # battery cover
    W, H = 1200, 860
    im = Image.new('RGB', (W, H), (10, 10, 11))
    d = ImageDraw.Draw(im)
    Y, R_ = (236, 150, 26), (214, 40, 24)
    jp = next((p for p in _fc if 'CJK' in p or 'cjk' in p.lower() or 'JP' in p), None)
    J = (lambda s: ImageFont.truetype(jp, s)) if jp else (lambda s: F('DejaVuSans.ttf', s))
    d.text((60, 70), 'L', font=F('Inter-Bold.otf', 80), fill=Y, anchor='lm')
    d.ellipse([360, 20, 470, 110], outline=Y, width=7)
    d.line([385, 65, 445, 65], fill=Y, width=10)
    d.text((1140, 70), 'GT-R', font=F('Inter-BlackItalic.otf', 96), fill=Y, anchor='rm')
    d.line([40, 135, 1160, 135], fill=Y, width=6)
    for i, t in enumerate(('1.バッテリーの取扱いに注意してください。', '  火気を近づけないでください。')):
        d.text((60, 180 + i * 56), t, font=J(40), fill=Y, anchor='lm')
    d.polygon([(330, 330), (560, 330), (560, 300), (640, 360), (560, 420), (560, 390), (400, 390), (400, 520), (330, 520)], outline=Y, width=7)
    d.polygon([(470, 460), (820, 460), (900, 400), (900, 600), (470, 600)], outline=Y, width=7)
    d.ellipse([520, 480, 640, 580], outline=Y, width=7)
    d.line([40, 640, 1160, 640], fill=Y, width=5)
    for i, t in enumerate(('2.＋端子を先に外さないでください。', '3.エンジン停止後に点検してください。')):
        d.text((60, 690 + i * 62), t, font=J(40), fill=Y, anchor='lm')
    d.ellipse([1010, 660, 1140, 790], fill=R_)
    d.line([1040, 725, 1110, 725], fill=(10, 10, 11), width=14)
    d.line([1075, 690, 1075, 760], fill=(10, 10, 11), width=14)
    im.save(os.path.join(OUT, 'battery.png'))
    # cooling panel plate
    im = Image.new('RGB', (1000, 270), (16, 17, 19))
    d = ImageDraw.Draw(im)
    S = (196, 204, 208)
    d.rounded_rectangle([14, 14, 986, 256], 26, outline=S, width=9)
    d.text((60, 140), 'GT', font=F('Inter-BlackItalic.otf', 200), fill=S, anchor='lm')
    d.text((330, 78), 'GARAGE DEFEND', font=F('Inter-Bold.otf', 52), fill=S, anchor='lm')
    d.text((330, 172), 'COOLING PANEL', font=F('Inter-Black.otf', 82), fill=S, anchor='lm')
    im.save(os.path.join(OUT, 'cooling_panel.png'))
    # paper data labels
    im = Image.new('RGB', (700, 260), (232, 234, 230))
    d = ImageDraw.Draw(im)
    for i in range(7):
        d.rectangle([30, 26 + i * 32, 30 + 610 * (.55 + .45 * abs(math.sin(i * 2.3))), 40 + i * 32], fill=(90, 96, 104))
    d.rectangle([10, 10, 690, 250], outline=(60, 80, 130), width=6)
    im.save(os.path.join(OUT, 'label.png'))


if __name__ == '__main__':
    engine_labels()
    build()
