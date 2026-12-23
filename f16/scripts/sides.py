"""Left and right side of the cockpit: switch panels, throttle, side stick, ejection seat.
Panels are laid out in millimetres: u to the right, v towards the pilot's back."""
from kit import *
import cockpit as K
I = ROOT.inverted()


class Flat(Pl):
    """a panel in the real world: origin o (metres from the pilot's eye), tilted by roll (right side up) and nose (front side up), u and v in mm"""
    def __init__(s, o, roll=0, nose=0, yaw=0):
        r = Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Matrix.Rotation(math.radians(nose), 3, 'X') @ Matrix.Rotation(math.radians(-roll), 3, 'Y'); s.m = I @ Matrix.Translation(o) @ r.to_4x4(); s.o = s.m.translation.copy(); q = s.m.to_3x3(); s.ex, s.ey, s.n = q.col[0].copy(), q.col[1].copy(), q.col[2].copy()

    def at(s, u, v, z=0): return Vector((u / 1000, -v / 1000))
    def k(s, u, v, z=0): return .001


def box(p, u0, v0, u1, v1, title='', mat='panel', fast=4):
    """one switch panel with turn-lock screws in the corners"""
    plate(p, rect(u0 + .5, v0 + .5, u1 - .5, v1 - .5), -14, 0, mat, r=2, b=.8, name='sidepanel'); d = 5.5
    for a, b in ((u0 + d, v0 + d), (u1 - d, v0 + d), (u1 - d, v1 - d), (u0 + d, v1 - d))[:fast]: lathe(p, a, b, [(3.4, 0), (3.4, .4), (2.8, .7), (2.6, .2), (0, .2)], 'dark', 20); screw(p, a, b, 2.4, 0, kind='slot', h=.7)
    if title: w = len(title) * 1.15 + 4; m = (u0 + u1) / 2; strip(p, [(u0 + 11, v0 + 5), (m - w, v0 + 5)], .5, .06, 'mark'); strip(p, [(m + w, v0 + 5), (u1 - 11, v0 + 5)], .5, .06, 'mark'); text(p, m, v0 + 5, title, 3.8, z=.08)


def tog(p, u, v, name='', up='', dn='', mid='', d=1, lift=15, side=0, guard=None, s=1.):
    """toggle switch with its words. d: 1 up, -1 down, 0 middle"""
    T = lambda a, b, t, h=2.6: t and text(p, a, b, t, h, z=.08)
    n = name.split('/'); [T(u, v - 14.2 * s - (len(n) - 1 - i) * 3.3 - (3.3 if up else 0), q, 2.9) for i, q in enumerate(n)] if name else None; T(u, v - 13.6 * s, up); T(u, v + 11.5 * s, dn); T(u + 9.5 * s, v, mid)
    if guard: plate(p, rect(u - 6.5, v - 9, u + 6.5, v + 7), 0, 4.5, guard, r=1.2, b=.8, holes=[(rect(u - 4.4, v - 5, u + 4.4, v + 6.0), 1)]); plate(p, rect(u - 6.5, v - 9, u + 6.5, v - 4), 3, 14, guard, r=1.2, b=1.); K.toggle(p, u, v, (u + side, v + 5), 0, ball=2.6, lift=15, r=4.2, core='brown')
    else: K.toggle(p, u, v, (u + side, v - 6.5 * d), 0, ball=2.7 * s, lift=lift * s, r=4.6 * s, core='brown')


def knob(p, u, v, r=8, name='', marks=(), a=0, h=11, mat='dark', span=(-130, 130), cap=None, size=2.6):
    """turning knob with grip ribs, white line, and words around it"""
    n = 40; vs, fs = [], []; prof = [(1.35, 0), (1.35, .10), (1.12, .18), (1., .26), (1., .92), (.90, 1.), (0, 1.)]; c = p.at(u, v)
    for i in range(n):
        t = math.tau * i / n
        for j, (q, z) in enumerate(prof): w = q * r * (.93 if 3 <= j <= 4 and i % 4 < 2 else 1) / 1000; vs.append((w * math.cos(t), w * math.sin(t), z * h / 1000))
    m = len(prof); fs = [(i * m + k, ((i + 1) % n) * m + k, ((i + 1) % n) * m + k + 1, i * m + k + 1) for i in range(n) for k in range(m - 1)]; mesh('knob', vs, fs, mat, p.m @ Matrix.Translation((c.x, c.y, 0)), 30)
    if cap: lathe(p, u, v, [(r * .62, 0), (r * .62, .5), (0, .9)], cap, 28, z=h)
    q = math.radians(a); dx, dy = math.sin(q), -math.cos(q); strip(p, [(u + dx * r * .25, v + dy * r * .25), (u + dx * r * .88, v + dy * r * .88)], 1.1, h + (1 if cap else .1), 'mark')
    if name: text(p, u, v - r * 1.35 - (6.8 if marks else 3.8), name, 3.0, z=.08)
    for i, t in enumerate(marks): b = math.radians(span[0] + (span[1] - span[0]) * i / max(1, len(marks) - 1)); x, y = math.sin(b), -math.cos(b); strip(p, [(u + x * r * 1.42, v + y * r * 1.42), (u + x * r * 1.62, v + y * r * 1.62)], .5, .06, 'mark'); t and text(p, u + x * (r * 1.7 + 1.1 + len(t) * .62 * abs(x)), v + y * (r * 1.7 + 1.9), t, size, z=.08)


def push(p, u, v, t, w=13, h=10, mat='cap', lit=None):
    plate(p, turned(u, v, w + 2, h + 2, 0), -1, 1, 'black', r=1.2, b=.3); plate(p, turned(u, v, w, h, 0), 0, 4, mat, r=1, b=.5); t = t.split('/'); [text(p, u, v + (i - (len(t) - 1) / 2) * 3.4, q, 2.7, lit or 'mark', z=4.06) for i, q in enumerate(t)]


def dot(p, u, v, t='', mat='lampgreen', r=2.6): lathe(p, u, v, [(r * 1.4, 0), (r * 1.4, 1.2), (r * 1.1, 1.8), (r, 1.4), (r * .7, 2.4), (0, 2.8)], mat, 20); t and text(p, u, v + 6, t, 2.5, z=.08)


def left():
    p = Flat((-.2915, .19, -.492), roll=-10, nose=2); L, R = -50, 40                                                       # outer strip beside the throttle
    box(p, L, -200, R, -122, 'ELEC'); tog(p, -30, -160, 'MAIN PWR', 'MAIN', 'OFF', 'BATT'); [dot(p, -2 + i % 3 * 14, -182 + i // 3 * 17, t, 'lampgreen' if i < 3 else 'amberoff') for i, t in enumerate(('FLCS', 'EPU', 'PMG', 'MAIN', 'STBY', 'TO'))]; push(p, 12, -139, 'CAUTION/RESET', 22, 10)
    box(p, L, -121, R, -66, 'EPU'); tog(p, -28, -92, '', 'ON', 'OFF', 'NORM', guard='redplastic'); dot(p, 2, -100, 'AIR'); dot(p, 20, -100, 'HYDRAZN', 'amberoff'); push(p, 11, -80, 'EPU/GEN', 18, 9)
    box(p, L, -65, R, 12, 'ENG & JET START'); tog(p, -30, -30, 'JFS', 'START 1', 'START 2', 'OFF', d=0); tog(p, -4, -30, 'AB RESET', 'ENG DATA', 'NORM', '', d=-1); tog(p, 22, -30, 'ENG CONT', 'PRI', 'SEC', '', guard='panel2'); dot(p, -30, 2, ''); text(p, -20, 2, 'RUN', 2.3, z=.08); tog(p, 14, 0, '', '', '', 'MAX PWR', d=-1, s=.8)
    box(p, L, 13, R, 106, 'AUDIO 1'); [knob(p, u, v, 6.2, t, ('', '', '', '', ''), a, 10) for u, v, t, a in ((-32, 42, 'COMM 1', -40), (-4, 42, 'COMM 2', 20), (24, 42, 'SECURE', 70), (-32, 76, 'MSL', -90), (-4, 76, 'TF', 0), (24, 76, 'THREAT', 120))]; tog(p, -32, 96, '', '', '', 'HOT MIC', d=1, s=.6); tog(p, 10, 96, '', '', '', 'CIPHER', d=-1, s=.6)
    box(p, L, 107, R, 200, 'TEST'); [push(p, u, v, t, 22, 11) for u, v, t in ((-30, 126, 'FIRE/OHEAT'), (-3, 126, 'OXY/QTY'), (24, 126, 'MAL &/IND LTS'))]; tog(p, -30, 166, 'PROBE HEAT', 'ON', 'TEST', 'OFF', d=1); tog(p, -2, 166, 'EPU/GEN', '', 'OFF', '', d=-1); tog(p, 24, 166, 'FLCS PWR', 'TEST', 'NORM', '', d=-1); [dot(p, -34 + i * 14, 187, t) for i, t in enumerate('ABCD')]
    p = Flat((-.262, .008, -.500), roll=-7, nose=1); L, R = -80, 70                                                       # behind the throttle: full width
    box(p, L, 20, R, 106, 'FUEL'); tog(p, -58, 62, 'FUEL', 'MASTER', 'OFF', '', guard='redplastic'); tog(p, -30, 62, 'TANK INERTING', 'TANK', 'OFF', ''); knob(p, 4, 66, 9, 'ENG FEED', ('OFF', 'NORM', 'AFT', 'FWD'), -45, 13, span=(-90, 90)); tog(p, 44, 62, 'AIR REFUEL', 'OPEN', 'CLOSE', '', d=-1); [text(p, u, 96, t, 2.2, 'markdim', z=.08) for u, t in ((-58, 'GUARDED'), (44, 'DOOR'))]
    box(p, L, 107, R, 200, 'FLT CONTROL'); tog(p, -62, 146, 'DIGITAL', 'BACKUP', 'OFF'); tog(p, -36, 146, 'ALT FLAPS', 'EXTEND', 'NORM', d=-1); tog(p, -8, 146, 'MANUAL TF', 'ENABLE', 'DISABLE', d=-1); tog(p, 20, 146, 'LE FLAPS', 'AUTO', 'LOCK'); push(p, 50, 142, 'FLCS/RESET', 18, 11); knob(p, -56, 182, 7, 'ROLL TRIM', ('L', '', 'R'), 0, 9, span=(-60, 60)); knob(p, -12, 182, 7, 'YAW TRIM', ('L', '', 'R'), 10, 9, span=(-60, 60)); knob(p, 32, 182, 7, 'PITCH TRIM', ('ND', '', 'NU'), -8, 9, span=(-60, 60))
    box(p, L, 201, R, 300, 'UHF RADIO'); plate(p, rect(-60, 214, 44, 232), 0, 1.6, 'gloss', r=1.5, b=.5); [text(p, -48 + i * 16, 223, c, 8.5, 'greenglow', z=1.66, f='Seven') for i, c in enumerate('225.750')]; [knob(p, -60 + i * 26, 254, 6.5, '', (), i * 70 - 80, 10) for i in range(5)]; knob(p, -48, 282, 8, 'FUNCTION', ('OFF', 'MAIN', 'BOTH', 'ADF'), -30, 11); knob(p, 0, 282, 8, 'MODE', ('MNL', 'PRE', 'GRD'), 0, 11, span=(-70, 70)); knob(p, 44, 282, 7, 'VOL', ('', '', '', ''), 60, 10)
    # throttle: slot with steps, arm, big grip across, switches on its face
    q = Flat((-.216, .19, -.492), roll=-3, nose=2); plate(q, rect(-32, -196, 28, 200), -14, 0, 'panel2', r=3, b=1, holes=[(rect(-6, -160, 6, 120), 5)]); plate(q, rect(-10, -168, 10, 128), -10, -5, 'rubber', r=6, b=1); [strip(q, [(-6 + .2, v), (-14, v)], .7, .08, 'mark') or text(q, -21, v, t, 2.8, z=.08) for v, t in ((-150, 'MAX AB'), (-104, 'MIL'), (60, 'IDLE'), (108, 'OFF'))]; [strip(q, [(-6, v), (-9, v)], .5, .08, 'mark') for v in range(-90, 60, 15)]; text(q, 18, -20, 'THROTTLE', 3.4, a=90, z=.08); text(q, 18, 60, 'FRICTION', 2.8, a=90, z=.08); [screw(q, u, v, 3, 0) for u in (-27, 23) for v in (-188, 192)]; lathe(q, 17, 100, [(8, 0), (8, 5), (7, 7), (0, 7.4)], 'panel', 24)
    def g(u, v, z): return q.world(u, v, z)
    rod(g(0, 5, -8), g(-4, -16, 62), [(10, 0), (9, .3), (9.5, .8), (15, 1), (0, 1)], 'dark', 28); ax0, ax1 = Vector(g(-52, -22, 78)), Vector(g(44, -22, 86)); d = (ax1 - ax0).normalized()
    rod(ax0, ax1, [(0, 0), (17, .0), (21.5, .03), (24, .09), (25.5, .3), (25.5, .62), (24.6, .635), (24.6, .65), (26, .665), (27.5, .8), (27.5, .94), (25, .985), (22, 1), (0, 1)], 'throttle', 56, sharp=30)
    f = Pl.__new__(Pl); zx = d; up = (q.n - d * q.n.dot(d)).normalized(); rx = up.cross(zx); f.m = Matrix((tuple(rx) + (0,), tuple(up) + (0,), tuple(zx) + (0,), (0, 0, 0, 1))).transposed(); f.m.translation = ax1; f.o = ax1.copy(); f.ex, f.ey, f.n = rx, up, zx; f.at = lambda u, v, z=0: Vector((u / 1000, -v / 1000)); f.k = lambda u, v, z=0: .001
    lathe(f, 7, -10, [(6.4, 0), (6.4, 4), (5.4, 6), (0, 6.4)], 'grey', 32); lathe(f, 7, -10, [(3, 6), (2.6, 9), (3.4, 10), (0, 11)], 'dark', 20); lathe(f, -9, -7, [(5, 0), (5, 5), (4, 6.4), (0, 6.8)], 'grey', 28); lathe(f, 9, 9, [(4.8, 0), (4.8, 4), (4, 5.4), (0, 5.6)], 'grey', 28); lathe(f, -7, 10, [(5.6, 0), (5.6, 3), (4.2, 3.4), (2.4, 7), (4, 8), (0, 9)], 'dark', 24)
    for t, w in ((.18, 9), (.40, 13)):                                                                                   # range and antenna wheels on the grip
        c = ax0.lerp(ax1, t) + up * .0245 - rx * .006; ribbed(c - d * w / 2000, c + d * w / 2000, 9.6, 'grey')
    c = ax0.lerp(ax1, .74) + up * .026; rod(c, c + up * .010, [(5, 0), (5, .5), (6.5, .6), (6.5, .9), (0, 1)], 'grey', 24)
    # canopy jettison pull and warning tab at the front
    t = Flat((-.205, .398, -.505), roll=0, nose=68); K.stripes(t, rect(-9, -34, 9, 28), 2.2, 6); plate(t, rect(-6, -29, 6, 23), 2, 2.6, 'black', r=.6, b=.1); [text(t, 0, -23 + i * 6.8, c, 4.2, 'yellow', z=2.7) for i, c in enumerate('CANOPY')]; rod(t.world(0, 32, 4), t.world(0, 52, 9), [(3, 0), (5, .2), (6, .6), (4, 1), (0, 1)], 'redplastic', 20)


def ribbed(a, b, r, mat, n=30):
    """thumb wheel with ribs from point a to point b"""
    a, b = Vector(a), Vector(b); L = (b - a).length; q = (b - a).to_track_quat('Z', 'Y').to_matrix().to_4x4(); vs = []; N = n * 4
    for z, k in ((0, .86), (.1, 1), (.9, 1), (1, .86)): vs += [(r * k * (1 if i % 4 < 2 else .9) * math.cos(i / N * math.tau) / 1000, r * k * (1 if i % 4 < 2 else .9) * math.sin(i / N * math.tau) / 1000, z * L) for i in range(N)]
    mesh('ribbed', vs, [(j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i) for j in range(3) for i in range(N)] + [list(range(N)), list(range(3 * N, 4 * N))], mat, Matrix.Translation(a) @ q, 25)


def grip(p, c, h, secs, mat, n=40, tilt=(0, 0), fingers=0):
    """hand grip: ovals (height mm, half width, half depth, shift right, shift forward, squareness) stacked on top of each other"""
    from scipy.interpolate import PchipInterpolator as PC; import numpy as np
    a = np.array(secs, float); f = PC(a[:, 0], a[:, 1:]); hs = np.linspace(a[0, 0], a[-1, 0], h); vs = []
    for z in hs:
        w, d, x, y, e = f(z); t = np.linspace(0, math.tau, n, endpoint=False); vs += [(c[0] + x + w * abs(math.cos(q)) ** (2 / e) * (1 if math.cos(q) > 0 else -1), c[1] + y + d * abs(math.sin(q)) ** (2 / e) * (1 if math.sin(q) > 0 else -1) + (fingers * max(0, math.sin(q)) * abs(math.sin((z - 58) / 21 * math.pi)) if 58 < z < 121 else 0), z) for q in t]
    vs = [(x / 1000, y / 1000, (z + tilt[1] * (y - c[1]) * max(0, z - 95) / 60) / 1000) for x, y, z in vs]; fs = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(h - 1) for k in range(n)] + [list(range(n)), [(h - 1) * n + k for k in range(n)]]; return mesh('grip', vs, fs, mat, p.m, 55)


def right():
    p = Flat((.3045, .19, -.492), roll=10, nose=2); L, R = -28, 38
    box(p, L, -200, R, -128, 'SNSR PWR'); [tog(p, -16 + i * 14.5, -160, t, 'ON', 'OFF', d=d, s=.85) for i, (t, d) in enumerate((('LEFT/HDPT', 1), ('RIGHT/HDPT', 1), ('FCR', 1), ('RDR/ALT', 1)))]
    box(p, L, -127, R, -36, 'HUD'); [tog(p, -14 + i % 3 * 19, -98 + i // 3 * 40, t, a, b, d=d, s=.8) for i, (t, a, b, d) in enumerate((('SCALES', 'VV/VAH', 'OFF', 1), ('FPM', 'ATT', 'OFF', 1), ('DED', 'DATA', 'OFF', 1), ('DEPR RET', 'STBY', 'OFF', -1), ('SPEED', 'CAS', 'TAS', 1), ('ALT', 'RADAR', 'BARO', -1)))]
    box(p, L, -35, R, 74, 'LIGHTING'); [knob(p, u, v, 6.4, t, ('OFF', '', '', '', 'BRT'), a, 10, size=2.3) for u, v, t, a in ((-11, -4, 'CONSOLES', 30), (21, -4, 'INST PNL', 60), (-11, 32, 'DED', -20), (21, 32, 'FLOOD', -110))]; push(p, 5, 60, 'MAL & IND/LTS TEST', 34, 10)
    q = Flat((.262, -.02, -.500), roll=7, nose=1); L, R = -70, 80
    box(q, L, -132, R, -52, 'AIR COND'); knob(q, 52, -88, 10, 'TEMP', ('MAN', 'COLD', '', 'AUTO', '', 'HOT'), 20, 13); knob(q, 4, -88, 10, 'AIR SOURCE', ('OFF', 'NORM', 'DUMP', 'RAM'), -40, 13, span=(-90, 90))
    box(q, L, -51, R, 40, 'AVIONICS POWER'); [tog(q, -56 + i % 4 * 21, -20 + i // 4 * 38, t, '', 'OFF', s=.8) for i, t in enumerate(('MMC', 'ST STA', 'MFD', 'UFC', 'MAP', 'GPS', 'DL', 'MIDS'))]; knob(q, 52, 2, 10, 'INS', ('OFF', 'STOR', 'NORM', 'NAV', 'CAL'), 0, 13, cap='grey')
    box(q, L, 118, R, 236, 'OXYGEN REGULATOR', 'panel2'); lathe(q, -36, 160, [(20, 0), (20, 4), (18, 5), (17, 4), (0, 4)], 'dark', 48); [strip(q, [(-36 + 15 * math.sin(a), 160 - 15 * math.cos(a)), (-36 + 11 * math.sin(a), 160 - 11 * math.cos(a))], .7, 4.1, 'mark') for a in (math.radians(-130 + i * 26) for i in range(11))]; strip(q, [(-36, 160), (-27, 151)], 1, 4.3, 'yellow'); text(q, -36, 168, 'PSI', 3, z=4.1); [plate(q, rect(8 + i * 22, 146, 24 + i * 22, 192), 0, 3, m, r=2, b=.8) or rod(q.world(16 + i * 22, 169, 0), q.world(16 + i * 22, 158 + 6 * i, 22), [(3, 0), (3, .5), (5.4, .8), (4.6, 1), (0, 1)], m, 20) for i, m in enumerate(('lampgreen', 'grid', 'redplastic'))]; [text(q, 16 + i * 22, 140, t, 2.3, z=.08) for i, t in enumerate(('SUPPLY', 'DILUTER', 'EMER'))]; [text(q, 16 + i * 22, 198, t, 2.3, z=.08) for i, t in enumerate(('OFF', 'NORM', 'NORM'))]; plate(q, rect(-60, 192, -12, 210), 0, 1.4, 'gloss', r=1, b=.4); text(q, -36, 188, 'FLOW', 2.8, z=.08); [plate(q, rect(-56 + i * 10, 195, -49 + i * 10, 207), 1.2, 1.7, 'grid', b=.1) for i in range(4)]
    box(q, L, 41, R, 117, 'VOICE / ZEROIZE'); tog(q, -46, 76, 'VOICE', 'MSG', 'INHIBIT'); tog(q, -10, 76, 'ZEROIZE', 'OFP', 'DATA', guard='stripe'); tog(q, 24, 76, 'NUC CONSENT', 'ARM', 'OFF', guard='redplastic', d=-1); tog(q, 60, 76, 'ANTI ICE', 'ON', 'AUTO', 'OFF', d=0)
    # side stick
    b = Flat((.226, .19, -.492), roll=3, nose=2); plate(b, rect(-40, -196, 47, 76), -14, 0, 'panel2', r=3, b=1); [screw(b, u, v, 3, 0) for u in (-34,) for v in (-188, -60, 68)]; c = (-4, 70); q = b; lathe(q, c[0], -c[1], [(33, 0), (33, 4), (30, 6), (27, 6)], 'dark', 56)
    plate(q, rect(-26, -12, 34, 58), 0, 1.6, 'panel', r=2, b=.6, holes=[(rect(-3, 0, 3, 40), 3)]); plate(q, rect(-6, -2, 6, 44), -4, -1, 'rubber', b=.2); lathe(q, 0, 26, [(4, -2), (4, 5), (9, 5.4), (9, 12), (7.5, 13), (0, 13)], 'grey', 36); text(q, 0, -6, 'ARM REST', 3.4, 'mark', z=1.68); [strip(q, [(6, v), (10, v)], .5, 1.66, 'mark') for v in range(4, 41, 6)]; text(q, 18, 4, 'FWD', 2.6, 'mark', z=1.68); text(q, 18, 40, 'AFT', 2.6, 'mark', z=1.68); [screw(q, u, v, 2.6, 1.6) for u in (-21, 29) for v in (-7, 53)]
    lathe(q, c[0], -c[1], [(28, 4)] + [((28 - i * .9) * (1 if i % 2 == 0 else .88), 6 + i * 2.6) for i in range(9)] + [(19, 30), (0, 30)], 'rubber', 56, sharp=70); lathe(q, c[0], -c[1], [(17, 28), (19, 31), (19, 35), (15, 37), (0, 37)], 'grey', 40)
    grip(q, c, 12, [(33, 17, 20, 0, 0, 2.2), (36, 30, 32, 2, -5, 2.4), (39, 34, 36, 3, -7, 2.4), (43, 33, 35, 3, -7, 2.4), (46, 22, 26, 1, -2, 2.2), (50, 15.5, 21, 0, 0, 2.2)], 'throttle')                                                             # hand rest
    grip(q, c, 46, [(46, 15.5, 21, 0, 0, 2.3), (60, 15, 21.5, 0, 1, 2.3), (80, 15.5, 22, 0, 2, 2.3), (100, 16, 22, 0, 3, 2.4), (118, 17, 21, -1, 4, 2.5), (130, 21, 22, -2, 6, 2.7), (142, 25, 23, -3, 7, 2.8), (152, 26, 22, -3, 7, 2.8), (157, 23.5, 19.5, -3, 7, 2.7), (158.6, 20, 16, -3, 7, 2.6)], 'throttle', tilt=(0, .55), fingers=2.4)
    W = lambda x, y, z: q.world(c[0] + x, -(c[1] + y), z); zt = lambda y: 158.4 + .55 * y * .92
    def hat(x, y, r, mat, h=9, kind=0): a, e = W(x, y, zt(y) - 1), W(x, y - h * .35, zt(y) + h); rod(a, e, [(r * 1.25, 0), (r * 1.25, .22), (r * .62, .3), (r * .62, .55), (r, .68), (r, .94), (r * .8, 1), (0, .93 if kind else 1.02)], mat, 28)
    hat(9, 13, 6.4, 'grey', 11, 1); hat(-13, 14, 5.6, 'grey', 9, 1); hat(-1, 1, 5.6, 'grey', 8, 1); hat(-14, -3, 4.6, 'redplastic', 5)
    a = W(-21, 2, 146); rod(a, W(-32, -1, 147), [(5.4, 0), (5.4, .4), (4.4, .6), (5.8, .8), (4.8, 1), (0, 1)], 'grey', 24); rod(W(0, 22, 122), W(0, 35, 116), [(4.6, 0), (4.2, .5), (3.4, 1), (0, 1)], 'dark', 20); tube([W(0, 24, 128), W(0, 38, 124), W(0, 40, 114), W(0, 33, 104)], 3.2, 'grey'); rod(W(-10, -20, 104), W(-13, -27, 103), [(5, 0), (5, .7), (4, 1), (0, 1)], 'stripe', 24); plate(q, [(c[0] - 6, -c[1] - 47), (c[0] + 9, -c[1] - 47), (c[0] + 8, -c[1] - 40), (c[0] - 5, -c[1] - 40)], 58, 100, 'grey', r=2, b=1.2)
    # arm rest
    r = Flat((.272, -.075, -.405), roll=4, nose=-4); plate(r, rect(-34, -72, 38, 74), 0, 9, 'dark', r=24, b=3); plate(r, rect(-31, -69, 35, 71), 6, 30, 'pad', r=26, b=11, name='armrest'); rod(r.world(0, 20, 2), r.world(4, 16, -96), [(9, 0), (9, 1), (0, 1)], 'dark', 24)


def placards():
    for s in (-1, 1):
        for y, tt in ((.335, ('CANOPY', 'CLOSE BEFORE', 'TAXI', 'LOCK LIGHT', 'OUT') if s < 0 else ('G LIMITS', 'CAT I     9.0', 'CAT III    5.5', 'CHECK', 'STORES')), (-.02, ('NO STEP',) if s < 0 else ('NO HAND', 'HOLD'))):
            h = 5 + len(tt) * 3.0; p = Flat((s * .3643, y, -.4333), roll=s * 13.8); plate(p, rect(-13, -h, 13, h), 0, .5, 'grid', r=2.5, b=.1); plate(p, rect(-12, -h + 1, 12, h - 1), .4, .7, 'black', r=2, b=.05); [text(p, 0, (i - (len(tt) - 1) / 2) * 5.4, t, 3.7, z=.76) for i, t in enumerate(tt)]


def seat():
    """ACES II ejection seat, leaning back 30 degrees"""
    o = Vector((0, -.30, -.66)); a = math.radians(30)
    def S(name, pts, mat, bev=6, x=None): return mesh(name, [(px, py, pz) for px, py, pz in pts], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, I, bev=bev)
    def back(x0, x1, h0, h1, t0, t1, mat, bev=8, name='seatback'):                                                      # h: up along the back, t: thickness forward
        f = lambda x, h, t: (x, -.245 - h * math.sin(a) + t * math.cos(a), -.60 + h * math.cos(a) + t * math.sin(a)); return S(name, [f(x, h, t) for x in (x0, x1) for h in (h0, h1) for t in (t0, t1)], mat, bev)
    world = lambda *q, mat='dark', b=6: K.world_box(*q, mat, b, 'seatpan')
    world(-.175, .175, -.30, .10, -.80, -.655, mat='seatgrey', b=12); world(-.185, -.165, -.32, .11, -.80, -.585, mat='seatgrey'); world(.165, .185, -.32, .11, -.80, -.585, mat='seatgrey')
    o2 = K.world_box(-.160, .160, -.26, .085, -.665, -.610, 'pad', 22, 'cushion'); back(-.17, .17, -.08, .56, -.075, -.015, 'seatgrey'); back(-.155, .155, .0, .50, -.02, .035, 'pad', 20, 'cushion'); back(-.02, .02, .02, .49, .03, .038, 'panel2', 4); back(-.135, .135, .56, .80, -.10, -.01, 'seatgrey', 16); back(-.11, .11, .58, .77, -.02, .035, 'pad', 18, 'headrest'); [back(s * .19 - .022, s * .19 + .022, .20, .82, -.12, -.06, 'panel2', 8) for s in (-1, 1)]; [back(s * .165 - .02, s * .165 + .02, .78, .96, -.09, -.05, 'grey', 8) for s in (-1, 1)]
    for s in (-1, 1):                                                                                                   # belts
        f = lambda h, t: Vector((0, -.245 - h * math.sin(a) + t * math.cos(a), -.60 + h * math.cos(a) + t * math.sin(a)))
        for w, pts in ((.022, [(s * .05, .57, .012), (s * .055, .50, .044), (s * .075, .30, .046), (s * .095, .12, .050), (s * .115, .04, .075)]),):
            vs = [];
            for x, h, t in pts: q = f(h, t); vs += [(x - w, q.y, q.z), (x + w, q.y, q.z)]
            mesh('belt', vs, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)], 'belt', I, 60, solid=2.5)
        vs = []; pts = [(s * .165, -.18, -.60), (s * .12, -.13, -.596), (s * .06, -.09, -.594), (s * .02, -.075, -.592)]
        for x, y, z in pts: vs += [(x, y - .022, z), (x, y + .022, z)]
        mesh('belt', vs, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(3)], 'belt', I, 60, solid=2.5)
    K.world_box(-.028, .028, -.10, -.05, -.592, -.580, 'steel', 3, 'buckle')
    # the yellow handle between the knees
    c = Vector((0, .128, -.640)); tilt = math.radians(-28); path = []
    for t in [i / 48 * math.tau for i in range(48)]:
        x = .046 * math.copysign(abs(math.cos(t)) ** .75, math.cos(t)); z = .040 * math.copysign(abs(math.sin(t)) ** .75, math.sin(t)); x *= 1.0 + .18 * (z / .040); path.append(I @ Vector((c.x + x, c.y - z * math.sin(tilt), c.z + z * math.cos(tilt))))
    n = 48; r = .0088; vs, fs = [], []; m = 14
    for i in range(n):
        t = (path[(i + 1) % n] - path[i - 1]).normalized(); u = I.to_3x3() @ Vector((0, math.cos(tilt), math.sin(tilt))); w = t.cross(u).normalized(); u = w.cross(t); vs += [path[i] + (w * math.cos(k / m * math.tau) + u * math.sin(k / m * math.tau) * .8) * r for k in range(m)]
    fs = [(i * m + k, ((i + 1) % n) * m + k, ((i + 1) % n) * m + (k + 1) % m, i * m + (k + 1) % m) for i in range(n) for k in range(m)]; o = mesh('ejecthandle', vs, fs, 'handle', None, 80); o.data.materials.append(M['blackpaint'])
    for q in o.data.polygons: q.material_index = 1 if (min(v // m for v in q.vertices) if max(v // m for v in q.vertices) - min(v // m for v in q.vertices) < 5 else n - 1) % 6 < 2 else 0
    p = Flat((0, .112, -.688), nose=78); plate(p, rect(-36, -12, 36, 12), -2, 1.6, 'handle', r=3, b=.8); text(p, 0, -4, 'PULL TO', 6, 'blackpaint', z=1.7); text(p, 0, 5, 'EJECT', 6, 'blackpaint', z=1.7); K.world_box(-.05, .05, .098, .108, -.72, -.655, 'seatgrey', 4)


def fittings():
    """floor carpet, side walls down to the floor, canopy hooks, cables"""
    K.world_box(-.187, .187, -.40, .70, -.803, -.796, 'carpet', 2, 'carpet')
    mesh('aftwall', [(-.345, -.62, -.80), (.345, -.62, -.80), (.345, -.86, -.26), (-.345, -.86, -.26)], [(0, 1, 2, 3)], 'inner', I, solid=4); [mesh('aftrib', [(x - .006, -.612, -.80), (x + .006, -.612, -.80), (x + .006, -.852, -.26), (x - .006, -.852, -.26)], [(0, 1, 2, 3)], 'panel2', I, solid=8) for x in (-.27, .27)]
    for s in (-1, 1):
        K.world_box(*sorted((s * .183, s * .348)), -.78, .40, -.80, -.506, 'dark', 3, 'console'); K.world_box(*sorted((s * .176, s * .186)), -.78, .405, -.80, -.488, 'panel2', 3, 'consoleside')
        for y in (.17, -.30):                                                                                            # canopy hooks: a foot with two screws and an upright ear
            f = Flat((s * .3945, y, -.4315), roll=s * 14); plate(f, rect(-7.5, -24, 7.5, 24), -1, 3, 'grey', r=3, b=.8); [screw(f, 0, v, 4, 3, kind='slot', h=.9) for v in (-18, 18)]; e = Flat((s * .3945 - .002, y, -.429), roll=90); plate(e, [(0, -12), (9, -11), (17, -7), (20, 0), (17, 7), (9, 11), (0, 12)], -2.5, 2.5, 'grey', r=4, b=.9, holes=[(circ(11, 0, 4.6, 28), 0)])
        tube([I @ Vector(q) for q in ((s * .340, .30, -.52), (s * .338, .36, -.50), (s * .332, .41, -.49), (s * .318, .44, -.50))], 4, 'rubber')


def build():
    glow('mark', None, .16, col=(.9, .9, .88, 1), bg=.78); glow('markdim', None, .06, col=(.8, .8, .78, 1), bg=.45)
    paint('throttle', '#2b2c2e', .45, bump=.25, grain=1800, wear=.35, dust=.12); paint('pad', '#4a4f47', .85, bump=.6, grain=900, dust=.15); paint('seatgrey', '#46484a', .5, bump=.15, wear=.6, dust=.2, scr=.4); paint('belt', '#6f7f78', .8, bump=.8, grain=2200, dust=.2); paint('handle', '#f0b81e', .4, bump=.05, wear=.15, wearcol='#a08030', dust=.1); paint('yellow', '#f2c02a', .5, bump=0); paint('carpet', '#17181a', .95, bump=1.2, grain=1300, dust=.25, var=.3); paint('amberoff', '#7a5a1c', .25, bump=0, coat=1.); glow('greenglow', None, .8, col=(.05, .9, .15, 1))
    for n, f in (('Left', left), ('Right', right), ('Placards', placards), ('Seat', seat), ('Fittings', fittings)): CUR[0] = n; f()
