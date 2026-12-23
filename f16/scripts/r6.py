"""python r6.py jet.blend out.blend     puts a Roblox R6 rig in the seat (real R6 sizes and joints, 5 studs = 1 metre), in a painted flight suit, hands on the stick and on the throttle.
The pose is written to roblox/src/Pose.lua, so the game uses the same numbers."""
import sys, os, math, numpy as np, cv2
H = os.path.dirname(os.path.abspath(__file__)); K = 5.                                   # studs per metre
from PIL import Image, ImageDraw, ImageFont
EYE = np.array([0, 3.25, .82])                                                          # the pilot's eye in the jet (metres: right, forward, up)
HRP = np.array([0, -1.5, .32])                                                          # middle of the torso seen from the eye (studs: right, up, back)
# joint on the torso, joint on the limb, turn of the limb (degrees): the normal R6 numbers, the shoulders a little forward because he reaches for the controls
AIM = {'Right Arm': ((1, .5, -.42), (-.5, .5, 0)), 'Left Arm': ((-1, .5, -.42), (.5, .5, 0)), 'Right Leg': ((1, -1, 0), (.5, 1, 0)), 'Left Leg': ((-1, -1, 0), (-.5, 1, 0))}
SIZE = {'Torso': (2, 2, 1), 'Left Arm': (1, 2, 1), 'Right Arm': (1, 2, 1), 'Left Leg': (1, 2, 1), 'Right Leg': (1, 2, 1)}
GRIP = {'Right Arm': (.212, .262, -.385), 'Left Arm': (-.215, .210, -.405)}              # stick and throttle seen from the eye (metres: right, forward, up)


def rot(ax, deg): a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array({'x': [[1, 0, 0], [0, c, -s], [0, s, c]], 'y': [[c, 0, s], [0, 1, 0], [-s, 0, c]], 'z': [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


def pose():
    """limb -> (turn, middle) seen from the middle of the torso, in studs (Roblox directions)"""
    out = {'Torso': (np.eye(3), np.zeros(3))}
    for n, (a, b) in AIM.items():
        a, b = np.array(a, float), np.array(b, float)
        if 'Leg' in n: R = rot('y', -5 if a[0] > 0 else 5) @ rot('x', 90)
        else:
            g = GRIP[n]; t = np.array([g[0], g[2], -g[1]]) * K - HRP - a; best = None                                       # looks for the turn that brings the hand closest to the control
            for up in np.arange(20, 100, 1.):
                for side in np.arange(-40, 41, 1.):
                    q = rot('y', side) @ rot('x', up); d = np.linalg.norm(q @ (np.array([0, -1.03, 0]) - b) - t)
                    if best is None or d < best[0]: best = (d, q)
            R = best[1]; print(n, 'hand to control', round(best[0], 2), 'studs')
        out[n] = (R, a - R @ b)
    return out


def lua(P):
    f = lambda v: ', '.join(f'{x:.5f}'.rstrip('0').rstrip('.').replace('-0,', '0,') if abs(x) > 5e-6 else '0' for x in v); L = ['-- made by scripts/r6.py: how the R6 rig sits in the jet, in studs, seen from the middle of the torso', 'return {', f'\tStudsPerMetre = {K:g},', f'\tTorsoFromEye = CFrame.new({f(HRP)}),', '\tLimbs = {']
    for n in AIM: L.append(f'\t\t["{n}"] = CFrame.new({f([*P[n][1], *P[n][0].ravel()])}),')
    os.makedirs(H + '/../roblox/src', exist_ok=True); open(H + '/../roblox/src/Pose.lua', 'w').write('\n'.join(L + ['\t},', '}']) + '\n')


# ------------------------------------------------------------------ the painted suit: one 2048 picture, 240 pixels per stud
Q = 240; SPOT = {'Torso': (0, 0), 'Left Arm': (0, 480), 'Right Arm': (960, 480), 'Left Leg': (0, 960), 'Right Leg': (960, 960)}; CAPS = {'Torso': ((1440, 0), (1440, 240)), 'Left Arm': ((0, 1440), (240, 1440)), 'Right Arm': ((480, 1440), (720, 1440)), 'Left Leg': ((960, 1440), (1200, 1440)), 'Right Leg': ((1440, 1440), (1680, 1440))}
FONT = os.path.join(H, '../fonts'); hexc = lambda s: np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], np.float32)
SUIT, DARK, GLOVE, PALM, BOOT, STRAP, STEEL = [hexc(c) for c in ('#5f6552', '#484e40', '#35362f', '#22221f', '#1d1c1b', '#34382e', '#8f9290')]
class Cloth:
    def __init__(k, w, h, seed): k.w, k.h = w, h; k.rng = np.random.default_rng(seed); k.C = np.zeros((h, w, 3), np.float32) + SUIT; k.Z = np.zeros((h, w), np.float32); k.R = np.full((h, w), .86, np.float32); k.M = np.zeros((h, w), np.float32); k.yy, k.xx = np.mgrid[0:h, 0:w].astype(np.float32)
    def noise(k, sx, sy, turn=0.):
        f = np.fft.fft2(k.rng.normal(size=(k.h, k.w))); v, u = np.meshgrid(np.fft.fftfreq(k.h), np.fft.fftfreq(k.w), indexing='ij'); c, s = math.cos(turn), math.sin(turn); a, b = u * c + v * s, v * c - u * s; n = np.fft.ifft2(f * np.exp(-2 * np.pi ** 2 * ((a * sx) ** 2 + (b * sy) ** 2))).real; return (n / n.std()).astype(np.float32)
    def mask(k, draw, soft=.7):
        """draws on a picture three times as wide, so things may go around the corner"""
        i = Image.new('L', (k.w * 2, k.h * 2), 0); draw(ImageDraw.Draw(i)); return cv2.GaussianBlur(cv2.resize(np.array(i, np.float32) / 255, (k.w, k.h), interpolation=cv2.INTER_AREA), (0, 0), soft)
    def lay(k, m, col=None, high=0., rough=None, metal=None):
        if col is not None: k.C += (np.array(col, np.float32) - k.C) * m[..., None]
        k.Z += high * m
        if rough is not None: k.R += (rough - k.R) * m
        if metal is not None: k.M += (metal - k.M) * m
    def box(k, x0, y0, x1, y1, r=.03): q = [v * 2 for v in (x0, y0, x1, y1)]; return k.mask(lambda d: d.rounded_rectangle([v * Q for v in q], r * 2 * Q, fill=255))
    def line(k, P, w=.012, dash=0):
        def f(d):
            for (a, b), (c, e) in zip(P, P[1:]):
                n = max(1, int(math.hypot(c - a, e - b) / dash)) if dash else 1
                for i in range(n): u, v = i / n, (i + (.6 if dash else 1)) / n; d.line([(a + (c - a) * u) * 2 * Q, (b + (e - b) * u) * 2 * Q, (a + (c - a) * v) * 2 * Q, (b + (e - b) * v) * 2 * Q], fill=255, width=max(1, int(w * 2 * Q)))
        return k.mask(f, .6)
    def seam(k, P, two=True): k.lay(k.line(P, .012), k.C * .72, -1.6); [k.lay(k.line([(x + a, y + b) for x, y in P], .007, .022), k.C * 1.16, .5) for a, b in (((.022, 0), (-.022, 0)) if abs(P[0][0] - P[-1][0]) < abs(P[0][1] - P[-1][1]) else ((0, .022), (0, -.022)))[:2 if two else 1]]
    def patch(k, x0, y0, x1, y1, col=None, high=2.2, r=.03, flap=0.):
        m = k.box(x0, y0, x1, y1, r); s = cv2.GaussianBlur(m, (0, 0), 7); k.C *= (1 - .38 * np.clip(s - m, 0, 1))[..., None]; k.lay(m, col if col is not None else k.C * .95, high); e = .022; k.lay(k.line([(x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e), (x0 + e, y0 + e)], .007, .022), k.C * 1.2, .4)
        if flap: k.lay(k.box(x0 - .012, y0 - .012, x1 + .012, y0 + flap, r), k.C * .93, 1.6); k.lay(k.line([(x0, y0 + flap), (x1, y0 + flap)], .012), k.C * .55, -.8)
    def zip(k, a, b): k.lay(k.line([a, b], .05), k.C * .8, .8); k.lay(k.line([a, b], .018, .013), STEEL * .8, .9, .4, .9); k.lay(k.line([b, (b[0], b[1] + .07)], .022), STEEL * .9, 1.4, .35, .9)
    def belt(k, P, w=.12, col=STRAP):
        m = k.line(P, w); s = cv2.GaussianBlur(m, (0, 0), 6); k.C *= (1 - .42 * np.clip(s - m, 0, 1))[..., None]; k.lay(m, col, 3.4, .75); k.C *= (1 + .06 * m * np.sign(np.sin((k.xx + k.yy) * 1.1)))[..., None]
        for s in (-1, 1): L = []; [L.append((x + s * w * .36 * (-(d[1])), y + s * w * .36 * d[0])) for (x, y), d in zip(P, k.dirs(P))]; k.lay(k.line(L, .007, .02), col * 1.5, .4)
    @staticmethod
    def dirs(P): D = [np.subtract(b, a) / max(1e-6, np.hypot(*np.subtract(b, a))) for a, b in zip(P, P[1:])]; return D + [D[-1]]
    def buckle(k, x, y, w=.17, h=.10): m = k.box(x - w / 2, y - h / 2, x + w / 2, y + h / 2, .015); k.C *= (1 - .4 * np.clip(cv2.GaussianBlur(m, (0, 0), 5) - m, 0, 1))[..., None]; k.lay(m, STEEL * .72, 5, .32, .9); k.lay(k.box(x - w * .3, y - h * .22, x + w * .3, y + h * .22, .008), STEEL * .28, -3)
    def text(k, x, y, t, size, col, font='LabelBold.ttf'):
        fs = [f for f in os.listdir(FONT) if f.endswith('.ttf')]; f = ImageFont.truetype(os.path.join(FONT, font if font in fs else fs[0]), int(size * 2 * Q)); k.lay(k.mask(lambda d: d.text((x * 2 * Q, y * 2 * Q), t, font=f, fill=255, anchor='mm'), .5), col, .6)
    def folds(k, amount):
        """soft creases, stronger where `amount` is high"""
        n = .60 * k.noise(46, 15, .28) + .55 * k.noise(38, 12, -.34) + .12 * k.noise(12, 6); k.Z += amount * 4.2 * np.tanh(n * .8); k.C *= (1 + .035 * k.noise(38, 38) + .012 * k.noise(5, 5))[..., None]
    def done(k):
        w = np.sin(k.xx * 2.1) * np.sin(k.yy * 2.1); k.Z += .16 * w * (k.M < .3); low = cv2.GaussianBlur(k.Z, (0, 0), 9, borderType=cv2.BORDER_REFLECT); k.C *= np.clip(1 + .055 * (k.Z - low), .62, 1.25)[..., None]; k.C *= (1 + .025 * k.rng.normal(size=k.Z.shape))[..., None]; return k


def arm(right):
    k = Cloth(960, 480, 5 + right); k.folds(.55 + .5 * np.exp(-((k.yy / Q - .92) / .26) ** 2) + .35 * np.exp(-(k.yy / Q / .2) ** 2)); out = 3 if right else 1; inn = 4 - out; X = lambda f, u: f + u       # faces: 0 front, 1 his left, 2 back, 3 his right
    k.seam([(X(inn, .5), 0), (X(inn, .5), 1.4)]); k.seam([(0, .10), (4, .10)])
    if right: k.patch(X(out, .24), .28, X(out, .76), .80, hexc('#23324a'), r=.10); k.text(X(out, .5), .42, 'F-16', .17, hexc('#d9d6c8')); k.text(X(out, .5), .57, 'FALCON', .10, hexc('#c8a24a')); k.lay(k.line([(X(out, .32), .68), (X(out, .5), .73), (X(out, .68), .68)], .02), hexc('#c8a24a'), .6)
    else: k.patch(X(out, .20), .30, X(out, .80), 1.0, r=.03); k.zip((X(out, .28), .42), (X(out, .72), .42)); [k.lay(k.line([(X(out, u), .52), (X(out, u), .96)], .008), k.C * .7, -1) for u in (.40, .60)]
    k.belt([(0, 1.36), (4, 1.36)], .10, DARK * .9); k.lay(k.box(X(out, .30), 1.30, X(out, .62), 1.42, .02), DARK * 1.12, 1.6)
    g = np.clip((k.yy / Q - 1.44) / .008, 0, 1); k.C += (GLOVE - k.C) * g[..., None]; k.Z += g * 2.0; k.C *= (1 - .35 * np.exp(-((k.yy / Q - 1.445) / .02) ** 2))[..., None]; k.lay(k.line([(0, 1.49), (4, 1.49)], .007, .022), GLOVE * 1.25, .5)
    n = 2 if False else 0                                                                                            # back of the hand: the front side of the arm lies on top when he sits
    for f in (inn, 2): k.lay(k.box(f + .02, 1.52, f + .98, 2.1, .02), PALM, .6, .55)
    for i in range(4): k.lay(k.box(n + .10 + .21 * i, 1.70, n + .27 + .21 * i, 1.80, .04), GLOVE * .7, 3.4, .45)                                    # knuckles
    for f in (0, out, inn, 2): [k.lay(k.line([(f + .25 * i + (.0 if i else .01), 1.84), (f + .25 * i + (.0 if i else .01), 2.02)], .016), k.C * .5, -3) for i in range(1, 4)]                 # fingers
    k.seam([(out + .5, 1.46), (out + .5, 1.84)], False); return k.done()


def leg(right):
    k = Cloth(960, 480, 15 + right); k.folds(.6 + .4 * np.exp(-((k.yy / Q - .15) / .2) ** 2) + .5 * np.exp(-((k.yy / Q - 1.1) / .2) ** 2)); out = 3 if right else 1; inn = 4 - out
    k.seam([(inn + .5, 0), (inn + .5, 1.45)]); k.zip((out + .5, .12), (out + .5, 1.30)); [k.lay(k.line([(out + .5 + s * .12, .2 + .09 * i), (out + .5 + s * .19, .245 + .09 * i), (out + .5 + s * .12, .29 + .09 * i)], .012), k.C * .6, 1) for i in range(11) for s in (-1, 1)]
    if right:                                                                                                         # knee board with the flight plan
        k.belt([(0, .42), (4, .42)], .11); k.belt([(0, .98), (4, .98)], .11); k.patch(.14, .26, .86, 1.16, hexc('#22241f'), 6, .03); k.lay(k.box(.20, .36, .80, 1.10, .008), hexc('#d8d6cb') * .9, 1, .8); k.lay(k.box(.36, .28, .64, .38, .01), STEEL * .7, 4, .35, .9); k.text(.5, .43, 'FLIGHT PLAN', .075, hexc('#26282a')); k.text(.5, .50, 'VIPER 1   RANGE 7', .052, hexc('#8c2a22'))
        for i in range(7): y = .56 + .062 * i; k.lay(k.line([(.24, y + .024), (.76, y + .024)], .003), hexc('#8d8d86')); [k.text(x, y, t, .046, hexc('#34373a'), 'Label.ttf') for x, t in zip((.255, .37, .52, .68), ((str(i + 1), ('030', '047', '090', '121', '180', '244', '300')[i], ('12.5', '18.0', '9.4', '22.1', '15.0', '30.2', '8.8')[i], ('FL200', 'FL240', 'FL240', '9500', '8000', 'FL180', '3000')[i])))]
        k.lay(k.line([(.83, .40), (.83, .92)], .035), hexc('#23427a'), 4, .35)
    else: k.patch(.16, .30, .84, 1.02, r=.03, flap=.16); k.lay(k.box(.24, .53, .76, .95, .01), hexc('#a9b08f'), .8, .22); [k.lay(k.line([(.27, .60 + .07 * i), (.73 - .1 * (i % 3), .60 + .07 * i)], .006), hexc('#4b5240')) for i in range(5)]; k.lay(k.box(.46, .40, .54, .44, .01), STEEL * .5, 2, .4, .9)
    g = np.clip((k.yy / Q - 1.40) / .008, 0, 1); k.C += (BOOT - k.C) * g[..., None]; k.Z += g * 3; k.R += (.42 - k.R) * g; k.C *= (1 - .5 * np.exp(-((k.yy / Q - 1.392) / .02) ** 2))[..., None]; k.lay(k.box(.30, 1.42, .70, 1.80, .03), BOOT * .8, -1.5, .6)
    for i in range(6): y = 1.45 + .055 * i; k.lay(k.line([(.28, y), (.72, y + .045)], .018), hexc('#3a3835'), 3, .8); k.lay(k.line([(.72, y), (.28, y + .045)], .018), hexc('#3a3835'), 3, .8)
    s = np.clip((k.yy / Q - 1.88) / .006, 0, 1); k.C += (hexc('#121212') - k.C) * s[..., None]; k.R += (.8 - k.R) * s; k.Z += s * 2.5; k.lay(k.line([(0, 1.87), (4, 1.87)], .007, .02), hexc('#57524a'), .5); return k.done()


def torso():
    k = Cloth(1440, 480, 3); k.folds(.55 + .35 * np.exp(-((k.yy / Q - 1.6) / .3) ** 2)); L, B, R_ = 2, 3, 5                                    # front 0..2, his left 2..3, back 3..5, his right 5..6
    v = k.box(.12, .55, 1.88, 1.72, .06) + k.box(3.1, .5, 4.9, 1.6, .06); v = np.clip(v, 0, 1); k.C *= (1 - .3 * np.clip(cv2.GaussianBlur(v, (0, 0), 7) - v, 0, 1))[..., None]; k.lay(v, DARK, 2.2); k.zip((1, .10), (1, 1.75)); k.seam([(L + .5, 0), (L + .5, 2)]); k.seam([(R_ + .5, 0), (R_ + .5, 2)])
    k.patch(.07, .22, .55, .46, hexc('#23251f'), 1.6, .015); k.text(.31, .30, 'FALCON', .11, hexc('#c9b36b')); k.text(.31, .40, 'CAPT   F-16', .06, hexc('#c9b36b')); k.patch(1.50, .18, 1.86, .50, hexc('#23324a'), 1.6, .10); k.text(1.68, .30, 'SK', .16, hexc('#d9d3c0')); k.text(1.68, .42, '712', .08, hexc('#c8a24a'))
    [k.patch(x, y, x + w, y + h, DARK * .96, 4.5, .03, .13) for x, y, w, h in ((.17, 1.20, .42, .46), (1.41, 1.20, .42, .46), (.17, .66, .42, .44), (1.41, .66, .42, .44))]; [k.lay(k.box(x, 1.30, x + .05, 1.33, .008), STEEL * .5, 2, .4, .9) for x in (.355, 1.595)]
    [k.belt([(a, -.05), (b, .75), (c, 2.05)], .15) for a, b, c in ((.68, .70, .72), (1.32, 1.30, 1.28))]; k.belt([(.70, .90), (1.30, .90)], .11); k.buckle(1, .90, .24, .15); [k.buckle(x, .30, .20, .10) for x in (.685, 1.315)]; [k.buckle(x, 1.12, .20, .10) for x in (.705, 1.295)]; k.belt([(-.05, 1.84), (6.05, 1.84)], .13); k.buckle(1, 1.84, .26, .17)
    [k.belt([(a, -.05), (b, 2.05)], .15) for a, b in ((3.55, 4.35), (4.45, 3.65))]; k.buckle(4., .98, .3, .2); k.lay(k.box(1.02, .56, 1.20, .74, .09), hexc('#171817'), 7, .5); return k.done()                                                 # the hose plugs in here


def caps(n, k):
    """top and bottom of a block, from its own colours"""
    w = 480 if n == 'Torso' else 240; R = []
    for b in (0, 1):
        c = Cloth(w, 240, 30 + b); c.folds(np.full((240, w), .5, np.float32))
        if b and 'Arm' in n: c.C[:] = GLOVE; c.lay(c.box(0, .5, 1, 1, .01), PALM, .4, .55); [c.lay(c.line([(.25 * i, 0), (.25 * i, 1)], .018), GLOVE * .4, -4) for i in range(1, 4)]; c.lay(c.line([(0, .52), (1, .52)], .016), GLOVE * .45, -3)
        if b and 'Leg' in n: c.C[:] = hexc('#141414'); c.R[:] = .85; [c.lay(c.line([(0, .08 + .12 * i), (.5, .02 + .12 * i), (1, .08 + .12 * i)], .05), hexc('#1d1d1d'), 4) for i in range(9)]
        R.append(c.done())
    return R


def picture(out):
    W = 2048; C = np.zeros((W, W, 3), np.float32) + SUIT; Z = np.zeros((W, W), np.float32); R = np.full((W, W), .86, np.float32); M = Z.copy()
    def put(k, x, y): s = np.s_[y:y + k.h, x:x + k.w]; C[s], Z[s], R[s], M[s] = k.C, k.Z, k.R, k.M
    for n, f in (('Torso', torso), ('Left Arm', lambda: arm(0)), ('Right Arm', lambda: arm(1)), ('Left Leg', lambda: leg(0)), ('Right Leg', lambda: leg(1))): k = f(); put(k, *SPOT[n]); [put(c, *p) for c, p in zip(caps(n, k), CAPS[n])]
    dx = cv2.Sobel(Z, cv2.CV_32F, 1, 0, ksize=3) / 8; dy = -cv2.Sobel(Z, cv2.CV_32F, 0, 1, ksize=3) / 8; N = np.dstack([-dx * .55, -dy * .55, np.ones_like(Z)]); N /= np.linalg.norm(N, axis=2, keepdims=True); os.makedirs(out, exist_ok=True)
    cv2.imwrite(out + '/Suit_c.png', np.clip(C, 0, 255)[..., ::-1].astype(np.uint8)); cv2.imwrite(out + '/Suit_n.png', ((N * .5 + .5) * 255 + .5)[..., ::-1].clip(0, 255).astype(np.uint8)); cv2.imwrite(out + '/Suit_m.png', (np.dstack([M, R, np.ones_like(M)]) * 255).clip(0, 255).astype(np.uint8))


def block(n, r=.05):
    """a block with slightly round edges; every face lies on its own part of the picture. Gives points, normals, faces, uv (studs, Roblox directions)"""
    h = np.array(SIZE[n]) / 2; P, N, F, U = [], [], [], []; ox, oy = SPOT[n]; cu = lambda a: np.unique(np.r_[-a, -a + r * .3, -a + r, np.linspace(-a + r, a - r, 5), a - r, a - r * .3, a].round(6))
    x0 = {'front': 0, 'left': 2 * h[0], 'back': 2 * h[0] + 1, 'right': 4 * h[0] + 1}
    for f in ('front', 'left', 'back', 'right', 'top', 'bottom'):
        w = h[0] if f in ('front', 'back', 'top', 'bottom') else h[2]; v_ = h[1] if f not in ('top', 'bottom') else h[2]; us, vs = cu(w), cu(v_); k = len(P)
        for v in vs:
            for u in us:
                p = np.array({'front': (-u, v, -h[2]), 'left': (-h[0], v, u), 'back': (u, v, h[2]), 'right': (h[0], v, -u), 'top': (-u, h[1], v * -1), 'bottom': (-u, -h[1], v)}[f]); q = np.clip(p, -(h - r), h - r); d = p - q; d = d / np.linalg.norm(d); P.append(q + d * r); N.append(d)
                px, py = (ox + (x0[f] + u + w) * Q, oy + (h[1] - v) * Q) if f in x0 else (lambda c: (c[0] + (u + w) * Q, c[1] + (v_ - v) * Q))(CAPS[n][f == 'bottom']); e = 1.; U.append((np.clip(px, 0, 2047.5) / 2048, 1 - py / 2048))
        a, b = len(us), len(vs); F += [(k + i * a + j, k + i * a + j + 1, k + i * a + a + j + 1, k + i * a + a + j) for i in range(b - 1) for j in range(a - 1)]
    P, N = np.array(P), np.array(N); F = [q if np.dot(np.cross(P[q[1]] - P[q[0]], P[q[2]] - P[q[0]]), N[q[0]]) > 0 else q[::-1] for q in F]; return P, N, F, np.array(U)


def main():
    import bpy; from mathutils import Matrix as Mx, Vector as V
    src, dst = [os.path.abspath(p) for p in sys.argv[1:3]]; T = os.path.join(H, '../textures/suit'); P = pose(); lua(P); picture(T); bpy.ops.wm.open_mainfile(filepath=src); D = bpy.data; col = D.collections['Pilot']; torso_ = EYE + np.array([HRP[0], -HRP[2], HRP[1]]) / K; to = lambda q: torso_ + np.c_[q[:, 0], -q[:, 2], q[:, 1]] / K
    keep = [o for o in col.objects if o.name.split('.')[0] in ('helmet', 'visor', 'visor_house') or (o.name.split('.')[0] == 'rod' and o.matrix_world is not None and min((o.matrix_world @ v.co).z for v in o.data.vertices) > EYE[2] - .16)]; [D.objects.remove(o) for o in list(col.objects) if o not in keep]
    m = D.materials.new('Suit'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; im = {}
    for k in 'cnm': i = t.nodes.new('ShaderNodeTexImage'); i.image = D.images.load(f'{T}/Suit_{k}.png'); i.image.colorspace_settings.name = 'sRGB' if k == 'c' else 'Non-Color'; im[k] = i
    t.links.new(im['c'].outputs[0], b.inputs['Base Color']); s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(im['m'].outputs[0], s.inputs[0]); t.links.new(s.outputs[1], b.inputs['Roughness']); t.links.new(s.outputs[2], b.inputs['Metallic']); n = t.nodes.new('ShaderNodeNormalMap'); t.links.new(im['n'].outputs[0], n.inputs[1]); t.links.new(n.outputs[0], b.inputs['Normal'])
    for name in SIZE:
        R, c = P[name]; p, no, F, U = block(name); me = D.meshes.new(name); w = to((R @ p.T).T + c); me.from_pydata(w.tolist(), [], F); nn = (R @ no.T).T; nn = np.c_[nn[:, 0], -nn[:, 2], nn[:, 1]]; l = me.uv_layers.new(name='UVMap'); ix = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', ix); l.data.foreach_set('uv', U[ix].ravel()); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.normals_split_custom_set([tuple(x) for x in nn[ix]]); me.materials.append(m); o = D.objects.new('R6_' + name.replace(' ', ''), me); col.objects.link(o)
    skin = D.materials.new('Skin'); skin.use_nodes = True; skin.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.58, .36, .24, 1); skin.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .55
    hc = torso_ + np.array([0, 0, 1.5 / K]); prof = [(0, -.6), (.42, -.6), (.53, -.57), (.60, -.46), (.60, .46), (.53, .57), (.42, .6), (0, .6)]; vs = [(hc[0] + r * math.cos(a) / K, hc[1] + r * math.sin(a) / K, hc[2] + z / K) for r, z in prof for a in np.linspace(0, 2 * math.pi, 32, endpoint=False)]; me = D.meshes.new('head'); me.from_pydata(vs, [], [(i * 32 + j, i * 32 + (j + 1) % 32, i * 32 + 32 + (j + 1) % 32, i * 32 + 32 + j) for i in range(7) for j in range(32)]); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.materials.append(skin); col.objects.link(D.objects.new('R6_Head', me))
    old = V((0, EYE[1] - .055, EYE[2] + .035)); g = Mx.Translation(V(hc) + V((0, -.004, .012))) @ Mx.Scale(1.17, 4) @ Mx.Translation(-old)                    # the helmet fits around the R6 head
    for o in keep: o.matrix_world = g @ o.matrix_world
    # the hose from the mask to the plug on the chest
    a = g @ V((0, EYE[1] + .135, EYE[2] - .11)); e = V(to(np.array([[-.11, .35, -.50]]))[0]); pts = [a, a + V((-.01, .035, -.05)), e + V((-.03, .10, -.02)), e + V((0, .035, 0)), e]; cu = D.curves.new('hose', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .013; cu.bevel_resolution = 4; sp = cu.splines.new('NURBS'); sp.points.add(4); [setattr(q, 'co', (*p, 1)) for q, p in zip(sp.points, pts)]; sp.use_endpoint_u = True; sp.order_u = 4; sp.resolution_u = 14; h = D.objects.new('hose', cu); col.objects.link(h); bpy.context.view_layer.update(); me = D.meshes.new_from_object(h.evaluated_get(bpy.context.evaluated_depsgraph_get())); D.objects.remove(h); h = D.objects.new('R6_Hose', me); mat = next((x for x in D.materials if x.name.startswith('rubbermask')), None); me.materials.clear(); me.materials.append(mat); col.objects.link(h)
    bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True); print('R6 pilot', [o.name for o in col.objects])


if __name__ == '__main__': main()
