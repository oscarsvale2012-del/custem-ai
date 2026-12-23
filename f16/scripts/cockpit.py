"""Builds the F-16V cockpit. python cockpit.py out.blend"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

bpy.ops.wm.read_factory_settings(use_empty=True)
MIR = lambda u: 1912 - u


def materials():
    paint('panel', '#434446', .52, bump=.22, wear=.55, dust=.16, scr=.25); paint('panel2', '#393a3c', .55, bump=.22, wear=.5, dust=.16, scr=.2); paint('dark', '#2a2b2d', .62, bump=.25, wear=.35, dust=.14); paint('black', '#101011', .6, bump=.2, dust=.08); paint('gloss', '#0e0e0f', .5, bump=.02, dust=.05)
    paint('hood', '#37393b', .70, bump=.5, grain=2600, wear=.25, dust=.22); paint('lip', '#66696b', .55, bump=.35, grain=2200, wear=.5, dust=.15); paint('grey', '#7f8284', .48, bump=.15, wear=.5, dust=.2, scr=.5); paint('lightgrey', '#a9acac', .5, bump=.12, wear=.4, dust=.25, scr=.6); paint('steel', '#a39d92', .36, 1., bump=.05, scr=.4); paint('chrome', '#b9ab93', .27, 1., bump=.02, scr=.3); paint('screw', '#4c4d4f', .38, .85, bump=.08, wear=.8)
    paint('key', '#a5b1b1', .45, bump=.06, wear=.2, dust=.1, var=.05); paint('keyin', '#7b8785', .5, bump=.06, dust=.12, var=.05); paint('cap', '#2c2d2f', .42, bump=.08, dust=.1); paint('ring', '#94969a', .42, .25, bump=.05, wear=.5, scr=.3); paint('cream', '#cdc0a2', .5, bump=.1, dust=.3, var=.08); paint('white', '#e9e9e4', .6, bump=0, var=.06); paint('dim', '#8d9092', .6, bump=0); paint('grid', '#b9bcb9', .5, bump=0)
    paint('redplastic', '#c43c1c', .36, bump=.04, wear=.15, wearcol='#e06a50', dust=.15, coat=.3); paint('stripe', '#e0a02c', .5, bump=.08, dust=.15, scr=.3); paint('blackpaint', '#161616', .5, bump=.05); paint('rubber', '#1c1c1d', .75, bump=.4, dust=.2); paint('gold', '#bfa06a', .34, .75, bump=.03); paint('olive', '#5c5636', .6, bump=.3, dust=.3, var=.25); paint('brown', '#6b4a35', .45, bump=.1, wear=.3); paint('sill', '#a6a7a3', .55, bump=.2, wear=.4, dust=.25, scr=.5); paint('silldark', '#777a79', .55, bump=.2, dust=.25, scr=.5); paint('slate', '#6d7882', .4, bump=.05, dust=.1); paint('slatelight', '#8f9ca6', .4, bump=.05, dust=.1); paint('lampface', '#505152', .5, bump=.5, grain=3500, dust=.08); paint('frame', '#8e8f8e', .4, .3, bump=.05, wear=.4); paint('bone', '#b8b29f', .4, bump=.05, dust=.2, wear=.2); paint('lensgreen', '#0d3a18', .15, bump=0); paint('floor', '#4e4f51', .5, bump=.25, dust=.4, scr=.8); paint('bezel', '#1f2022', .5, bump=.15, wear=.3, dust=.1); paint('hudblack', '#1b1b1d', .5, bump=.15, wear=.5, dust=.1); paint('clamp', '#77776f', .55, .35, bump=.05, scr=.6); paint('vent', '#5a5c5e', .5, bump=.1, dust=.2); paint('ledoff', '#6a3a22', .3, bump=0); paint('lamporange', '#a8481a', .2, bump=0, coat=1.); paint('lampgreen', '#0c4a22', .2, bump=0, coat=1.); paint('kneegrey', '#737577', .5, bump=.15, wear=.6, dust=.2, scr=.5); paint('cpdkey', '#838a89', .5, bump=.05, dust=.1); paint('inner', '#141415', .75, bump=.4, dust=.08); paint('wall', '#606263', .55, bump=.25, dust=.3, scr=.4); paint('tubegrey', '#84808a', .42, .2, bump=.06, dust=.2)
    for n in ('mfd_left', 'mfd_right', 'cpd', 'aidews', 'ded', 'attitude'): glow(n, n, 1.05)
    for n in os.listdir(TEX):
        if n.startswith(('eng_', 'fuel_')): glow(n[:-4], n[:-4], .95)
    glow('hud', 'hud', 1.35, alpha=True); glow('green', None, .9, col=(.03, .75, .10, 1)); glow('greendim', None, .12, col=(.03, .5, .10, 1)); glow('amber', None, .15, col=(1, .45, .05, 1)); glow('redsym', None, .16, col=(.9, .06, .03, 1)); glow('greensym', None, .2, col=(.05, .8, .15, 1)); glow('yellowsym', None, .24, col=(.9, .6, .05, 1)); glow('bluesym', None, .2, col=(.15, .25, .6, 1))
    glass('hudglass', (.60, .67, .72, 1), 0, .05); glass('screenglass', (.99, .99, .99, 1), .0, .006); glass('canopy', (.95, .97, .98, 1), 0, .03)
    m = M['lensgreen'].node_tree.nodes['Principled BSDF']; m.inputs['Emission Color'].default_value = (.003, .30, .03, 1); m.inputs['Emission Strength'].default_value = .32; m.inputs['Coat Weight'].default_value = 1; m.inputs['Coat Roughness'].default_value = .03


def osb(pl, u, v, w=16.4, h=16.4, z=8, a=0):
    """a display button: pale frame, darker sunk cap"""
    q = turned(u, v, w, h, a); plate(pl, [(x, y) for x, y in turned(u, v, w + 3.4, h + 3.4, a)], z - 1.2, z + .15, 'black', r=1.2, b=.1); plate(pl, q, z - 1, z + 2.6, 'key', r=1.4, b=.35, holes=[(turned(u, v, w * .62, h * .62, a), .5)]); plate(pl, turned(u, v, w * .60, h * .60, a), z - 1, z + 1.7, 'keyin', r=.6, b=.2)


def rocker(pl, u, v, z=8, a=0, w=16, h=13, s=''):
    for i, m, t in ((-1, 'keyin', '↑'), (1, 'key', '↓')):
        q = turned(u - i * math.sin(math.radians(a)) * h * .5, v + i * h * .5, w, h - .6, a); plate(pl, q, z - 1, z + 2.4, m, r=1.2, b=.35); c = 'white' if i > 0 else 'dim'; x, y = u, v + i * h * .5; k = i
        strip(pl, [(x, y + 3.4 * k * -1), (x, y + 1 * k)], 1.1, z + 2.46, c); plate(pl, [(x, y + 4 * k), (x + 2.4, y + .8 * k), (x - 2.4, y + .8 * k)], z + 2.3, z + 2.48, c, b=0)


def mfd(right=False):
    p = Pl(1240 if right else 680, 690, 692, yaw=-3 if right else 3); z = 9; Q = [(561, 578), (790, 574), (791, 796), (601, 797), (597, 793), (588, 793.5), (581, 787), (580, 777), (574.5, 771)]
    scr = [(596, 600), (762, 600), (770, 759.5), (606, 761)]; top = [(621.3, 586), (648, 585.5), (676, 585.5), (703.8, 585.5), (730.8, 585.5)]; col = [(577.5, 638), (580.7, 662.5), (583, 687), (585, 710.5), (587.5, 735.5)]; oth = [(782, 637), (784.5, 661), (786, 686), (788, 710), (790, 735)]; bot = [(637.5, 783), (664, 783), (690.5, 782.5), (717, 782), (744, 782)]; ro = [(574.5, 611.3, 2), (587.4, 762.5, 2), (779.5, 609, 2)]; ears = [(590, 785)]; xs = [(568.7, 584.5), (780, 581.5), (608.7, 788), (771.5, 788)]; vents = [(597.5, 598.2), (598, 762)]
    if right:
        scr = [(1152, 600), (1312.5, 600), (1302.5, 757.5), (1141, 757.5)]; Q = [(1352, 571.5), (1130, 575), (1128, 797), (1310, 797), (1314, 792.5), (1323, 793), (1331, 786), (1331.5, 777), (1337.5, 770)]
        top = [(1178, 585.5), (1206, 585), (1234, 585), (1261, 584.5), (1290, 584)]; col = [(1334.7, 635.5), (1333, 660), (1330.7, 684.5), (1328.7, 709), (1326.7, 733)]; oth = [(1131, 637), (1129, 661), (1127, 685), (1125, 709), (1123.5, 688)][:4]; bot = [(1168, 782), (1194.5, 782), (1221, 781.5), (1247.5, 781.5), (1273.7, 781)]; ro = [(1338, 609, -2), (1324.5, 762.5, -2)]; ears = [(1322.5, 784)]; xs = [(1343, 580.5), (1138, 787), (1303, 786.5)]
    r = [9, 9, 15, 15]; big = [(scr[0][0] - 4, scr[0][1] - 5), (scr[1][0] + 4, scr[1][1] - 5), (scr[2][0] + 4, scr[2][1] + 7), (scr[3][0] - 4, scr[3][1] + 7)]
    plate(p, Q, -30, z, 'panel', r=2, b=.8, holes=[(big, [12, 12, 18, 18])], name='mfd'); plate(p, big, -6, z - 1.2, 'gloss', r=[12, 12, 18, 18], b=1.6, holes=[(scr, r)], name='mfd_bezel')
    picture(p, scr, 6.0, 'mfd_right' if right else 'mfd_left'); plate(p, [(a + (-3 if i in (0, 3) else 3), b + (-3 if i < 2 else 3)) for i, (a, b) in enumerate(scr)], 6.5, 6.7, 'screenglass', r=8, b=0)
    for a, b in top + bot: osb(p, a, b, z=z)
    for a, b in col + oth: osb(p, a, b, z=z, w=16.4)
    for u, v, a in ro: rocker(p, u, v, z, 0)
    for row in (top, bot):
        d = row[1][0] - row[0][0]
        for a, b in row: plate(p, rect(a + d / 2 - 1.3, b - 9.5, a + d / 2 + 1.3, b + 9.5), z - 1, z + 2.0, 'panel2', r=1, b=.5)
    for c in (col, oth):
        for (a, b), (e, f) in zip(c, c[1:]): plate(p, rect((a + e) / 2 - 9.5, (b + f) / 2 - 1.3, (a + e) / 2 + 9.5, (b + f) / 2 + 1.3), z - 1, z + 2.0, 'panel2', r=1, b=.5)
    for u, v in ears: screw(p, u, v, 6.6, z, h=1.6)
    for u, v in xs: screw(p, u, v, 4.2, z - .4, h=.7, mat='screw')


def ufc():
    p = Pl(966, 555, 660, pitch=0); z = 0
    low = [(786, 469), (797, 441), (824, 435), (870, 426), (1057, 426), (1111, 433), (1143, 441), (1150, 466), (1150, 560), (1143, 567), (1136, 662), (1131, 686), (802, 688), (797, 662), (790, 567), (784, 562)]
    body = [(806, 470), (822, 470), (824, 437), (870, 428), (1057, 428), (1111, 435), (1113, 467), (1127, 466), (1125.5, 480), (1123, 567), (1118, 584), (1118, 660), (1133.5, 660), (1129, 684), (803, 686), (799, 661), (816, 661), (813, 584), (809, 567), (806, 482)]; dh = [(851, 486), (1082, 484), (1078, 564), (856, 565)]
    plate(p, low, -45, -7, 'panel2', r=4, b=1); plate(p, body, -8, z, 'panel', r=3, b=.9, holes=[(dh, 1)], name='ufc')
    for q in ([(784, 470), (807, 470), (808, 487), (784, 487)], [(1125, 466), (1150, 466), (1150, 483), (1125, 483)], [(789, 565), (812, 565), (813, 586), (790, 586)], [(1120, 565), (1143, 565), (1142, 586), (1119, 586)]): plate(p, q, -8, -.5, 'panel', r=2, b=.8)
    g = [p.world(*q) for q in ((794, 468, 2), (794, 447, 9), (801, 439, 11), (885, 419.5, 11), (1051, 418, 11), (1133, 434.5, 11), (1140.5, 442, 9), (1141, 464, 2))]; tube(g, 1.15, 'steel', 'guard', smooth=False)
    for u, v, t in ((851.5, 460, 'COM/1'), (897.5, 459.7, 'COM/2'), (943, 459.7, 'LIST'), (988, 459.5, 'IFF'), (1033.7, 459, 'FMS'), (1079.5, 458.7, 'ATK/NAV'), (1072, 587.5, 'F-/ACK'), (1072, 626.5, 'INTG'), (1071.7, 664.5, 'DVR')):
        r = 15.2 if v < 500 else 15.8; lathe(p, u, v, [(r + 1.8, 0), (r + 1.8, .3), (r + .6, .5)], 'black', 48); lathe(p, u, v, [(r, 0), (r, 5.2), (r - .8, 6.4), (r - 2.4, 6.6), (r - 3.5, 5.6), (r - 3.6, 4.2)], 'ring', 56); lathe(p, u, v, [(r - 3.5, 0), (r - 3.5, 4.8), (r - 4.2, 5.2)], 'cap', 48); t = t.split('/')
        if len(t) == 1: text(p, u, v, t[0], 7.2 if len(t[0]) < 4 else 6.8, z=5.26, sx=.92)
        else: text(p, u, v - 5, t[0], 6.6, z=5.26, sx=.92); text(p, u, v + 5.4, t[1], 6.6, z=5.26, sx=.92)
    out = [(849, 484.5), (1084, 482), (1080, 566), (854, 567)]; scr = [(855, 489.5), (1077, 487.5), (1075, 558), (858, 560)]; plate(p, out, -3, 2.2, 'dark', r=2, b=.9, holes=[(scr, 1)]); picture(p, scr, .9, 'ded'); plate(p, [(854, 488), (1079, 486), (1077, 560), (857, 562)], 1.4, 1.6, 'screenglass', b=0)
    plate(p, rect(884, 569, 1046, 680), -3, .12, 'dark', r=2, b=.05)
    for v in (603.7, 643.7): plate(p, rect(884, v - 1.5, 1046, v + 1.5), 0, 4.4, 'black', r=1.4, b=.8)
    for u, b in ((917.5, 679), (958.7, 679), (1006, 643)): plate(p, rect(u - 1.5, 568, u + 1.5, b), 0, 4.4, 'black', r=1.4, b=.8)
    plate(p, rect(1000, 645, 1002.5, 679), 0, 4.4, 'black', r=1.2, b=.8)
    for u in (917.5, 958.7, 1006):
        for v in (603.7, 643.7): lathe(p, u, v, [(3.2, 0), (3.2, 4.2), (2, 5), (0, 5)], 'black', 8)
    K = [(896, 583.7, 'V-ILS', '1', ''), (937, 583.7, 'ALT', '2', 'N'), (978.7, 583.7, 'BNGO', '3', ''), (897.7, 624.5, 'STPT', '4', 'W'), (938.7, 624.5, 'CRUS', '5', ''), (979.7, 624.5, 'TIME', '6', 'E'), (899.5, 665.5, 'MARK', '7', ''), (940.5, 665.5, 'LSR', '8', 'S'), (981, 665.5, 'HUD', '9', ''), (1021.7, 665.5, 'M-SEL', '0', '-')]
    for u, v, a, b, c in K:
        plate(p, turned(u, v, 27, 26.5, 0), 0, 5.2, 'cap', r=1.6, b=.5, name='key'); strip(p, rounded([Vector(q) for q in turned(u, v, 24, 23.5, 0)], 1.2, 3), 1.25, 5.26, 'grid', cyc=True); text(p, u, v - 5.6, a, 6.2, z=5.26, sx=.84); text(p, u, v + 5.6, b, 8.2, z=5.26)
        if c: text(p, u + 7.4, v + 6.6, c, 4.6, 'dim' if c != '-' else 'white', z=5.26)
    for u, v, t in ((1031.7, 583, 'RST//CLR'), (1032.5, 624, 'ENTR')):
        plate(p, turned(u, v, 26.5, 26.5, 0), 0, 5.2, 'keyin', r=1.6, b=.5, name='key'); t = t.split('//')
        if len(t) > 1: text(p, u, v - 6, 'RST/', 6.4, z=5.26, sx=.9); text(p, u, v + 6.5, 'CLR', 6.4, z=5.26, sx=.9)
        else: text(p, u, v, t[0], 6.6, z=5.26, sx=.9)
    plate(p, rect(831, 571, 879, 619), -1, .12, 'panel2', r=1, b=.04); lathe(p, 853.7, 590, [(11.5, 0), (11.5, 3), (10.4, 4.2), (7.5, 4.6), (6.8, 8), (5.6, 8.6), (0, 8.6)], 'ring', 40); q = Pl(853.7, 590, 652, pitch=16); plate(q, [(849.5, 583), (858, 583), (856, 611), (845.5, 611)], -1, 6.5, 'grey', r=2, b=1.4, name='lever')
    plate(p, [(854, 572), (857.4, 577.5), (855, 577.5), (855, 582), (853, 582), (853, 577.5), (850.6, 577.5)], 0, .16, 'white', b=0); text(p, 836, 594.3, 'RTN', 5, sx=.9, z=.16); text(p, 873.3, 594.3, 'SEQ', 5, sx=.9, z=.16)
    plate(p, rect(842.5, 629.5, 865, 672.5), -2, .5, 'black', r=1.5, b=.3); q = Pl(853.7, 640.5, 657, pitch=-13); plate(q, rect(844, 631, 863.5, 650.6), -4, 1, 'slate', r=1, b=.7); q2 = Pl(853.7, 661, 656, pitch=9); plate(q2, rect(844, 650.6, 863.5, 671), -4, 1, 'slatelight', r=1, b=.7); plate(q, [(853.7, 640.5), (857.2, 648), (850.2, 648)], .9, 1.07, 'dim', b=0); plate(q2, [(850.2, 654), (857.2, 654), (853.7, 662)], .9, 1.07, 'white', b=0)
    for r_ in ((811, 493, 823.5, 566.5), (818.5, 602, 830.5, 661), (1110, 489, 1122, 565), (1101, 602, 1113, 660)): plate(p, rect(*r_), -1, .1, 'panel2', r=.5, b=.04)
    for u, vs, t in ((817.5, (516, 528, 539.5), 'SEL'), (824.3, (609, 619.3, 629.5, 640), 'SYMB'), (1107.3, (613, 623.3, 633.7), 'BRT')): [text(p, u, v, c, 7.4, z=.16) for v, c in zip(vs, t)]
    for i, c in enumerate('CONT/DEP'): text(p, 1116.2 - .35 * i, 496.5 + i * 8.6, c, 6.6, z=.16)
    text(p, 826.5, 655.8, 'OFF', 5, sx=.9, z=.16); text(p, 1105.5, 656, 'OFF', 5, sx=.9, z=.16)
    for u, v in ((815.5, 474), (1117.5, 470.7), (828, 675), (1103.7, 675.7)): lathe(p, u, v, [(7.8, 0), (7.8, .25), (7, .3)], 'black', 32); screw(p, u, v, 6.2, .2, kind='hex', h=1.8)
    for u, v, w, h, y in ((791, 526, 21, 76, 10), (797.5, 624.5, 21, 70, 10), (1143.3, 522.5, 21, 77, -10), (1137, 624.5, 21, 70, -10)):            # thumb wheels with ribs
        k = p.k(u, v); R = h * k * .60; dz = math.sqrt(max(0, R * R - (h * k / 2) ** 2)); c = p.o + p.ex * p.at(u, v, 6).x + p.ey * p.at(u, v, 6).y + p.n * (.003 - dz); n = 46; vs, fs = [], []; b = w * k / 2
        prof = [(-b, .86), (-b, .945), (-b * .84, 1.), (b * .84, 1.), (b, .945), (b, .86)]
        for i in range(n * 4):
            a = math.tau * i / (n * 4); g = (1, 1, .935, .935)[i % 4]
            for x, r in prof: rr = R * min(r, g if abs(x) < b * .99 else r); vs.append((x, rr * math.cos(a), rr * math.sin(a)))
        m = len(prof); N = n * 4
        for i in range(N): j = (i + 1) % N; fs += [(i * m + q, i * m + q + 1, j * m + q + 1, j * m + q) for q in range(m - 1)]
        fs += [[i * m for i in range(N)], [i * m + m - 1 for i in range(N)]]; mesh('wheel', vs, fs, 'cream', Matrix.Translation(c) @ p.r.to_4x4() @ Matrix.Rotation(math.radians(y), 4, 'Y'), 25); plate(p, rect(u - w / 2 - 2, v - h / 2 - 2, u + w / 2 + 2, v + h / 2 + 2), -8.5, -6.9, 'black', r=2, b=.2)


def cpd():
    p = Pl(958, 920, 640, pitch=9); body = [(800, 712), (1116, 712), (1118, 1160), (801, 1160)]; scr = [(821.7, 752.5), (1095.5, 752.5), (1095, 1116), (822.5, 1115.5)]
    plate(p, body, -40, 0, 'bezel', r=6, b=1, holes=[([(819, 750), (1098, 750), (1097.5, 1119), (820, 1118.5)], 1.5)], name='cpd'); plate(p, [(818.5, 749.5), (1098.5, 749.5), (1098, 1119.5), (819.5, 1119)], -3, .9, 'bezel', r=2, b=.4, holes=[(scr, .5)]); picture(p, scr, -1.6, 'cpd'); plate(p, scr, -.7, -.5, 'screenglass', b=0)
    plate(p, [(835, 716), (1081, 716), (1068, 727.5), (850, 727.5)], -1, .8, 'black', r=1, b=.3)
    rim = [(803, 925), (787, 856), (788, 770), (790, 718), (795, 703), (808, 694), (960, 692.5), (1110, 694), (1123, 703), (1128, 718), (1131, 770), (1133, 856), (1115, 918)]; n = []                         # the visor around it
    q = [p.world(u, v, 24) for u, v in rim]; q = [Vector(a) for a in q]; c = p.world(958, 850, 24); rows = []
    import mathutils
    pts = [q[0]] + [mathutils.geometry.interpolate_bezier(q[i], q[i] + (q[i + 1] - q[max(0, i - 1)]) / 6, q[i + 1] - (q[min(len(q) - 1, i + 2)] - q[i]) / 6, q[i + 1], 7)[j] for i in range(len(q) - 1) for j in range(1, 7)]
    N = len(pts); vs, fs = [], []
    for i, a in enumerate(pts):
        t = (pts[min(N - 1, i + 1)] - pts[max(0, i - 1)]).normalized(); o = t.cross(p.n).normalized(); o = o if o.dot(a - c) > 0 else -o
        for x, h in ((2.6, -64), (2.6, -2.5), (2.1, -.6), (1.3, 0), (.5, -.6), (0, -2.5), (0, -30)): vs.append(a + o * x / 1000 + p.n * h / 1000)
    fs = [(i * 7 + k, (i + 1) * 7 + k, (i + 1) * 7 + k + 1, i * 7 + k + 1) for i in range(N - 1) for k in range(6)]; o = mesh('visor', vs, fs, 'frame', None, 50); o.data.materials.append(M['hood']); o.data.materials.append(M['black'])
    for q in o.data.polygons: k = {w % 7 for w in q.vertices}; q.material_index = 1 if k == {0, 1} else 2 if k == {5, 6} else 0
    plate(p, [(787, 702), (800, 692), (1118, 692), (1131, 702), (1133, 856), (1118, 925), (1118, 930), (801, 930), (801, 925), (784, 856)], -26, -8, 'black', r=4, b=.5, holes=[rect(802, 716, 1114, 929)])
    osz = lambda u, v, w=10.5, h=16.5, m='cpdkey': (plate(p, turned(u, v, w + 2.4, h + 2.4, 0), -.6, .1, 'black', r=1, b=.05), plate(p, turned(u, v, w, h, 0), -1, 2.2, m, r=1, b=.5))
    for u in (877.5, 918, 958, 998.7, 1039):
        osz(u, 738.7, 17.5, 9.5); osz(u, 1129, 17.5, 9.5)
        if u < 1030: strip(p, [(u + 20, 732), (u + 20, 744)], .9, .06, 'dim')
    for s, X in ((0, lambda v: 809 + (v - 750) * .0065), (1, lambda v: 1107.6 - (v - 750) * .0045)):
        for v in (791.7, 835.5, 879, 922.5, 965.7, 1051.7, 1095): osz(X(v), v)
        for v, t in ((754.5, ('GAIN', 'SYM')[s]), (1009, ('BRT', 'CONT')[s])): osz(X(v), v, 10.8, 31); [text(p, X(v), v + (i - (len(t) - 1) / 2) * 7, c, 5, 'grid', z=2.26) for i, c in enumerate(t)]
        for a in (775.5, 813.5, 857, 901, 944, 987, 1034, 1073.5): strip(p, [(X(a) - 6, a), (X(a) + 6, a)], .9, .06, 'dim')
        for a in (813.5, 901, 944, 1034): lathe(p, X(a) + (-3 if s == 0 else 3), a - .4, [(2.7, 0), (2.7, .8), (1.7, 1.1), (1.6, .3), (0, .3)], 'bezel', 20)
    for u, v in ((812, 723.7), (1104, 725)): lathe(p, u, v, [(7.5, 0), (7.5, 1.2), (6.5, 1.9), (3.8, 1.9), (3.5, .4), (0, .4)], 'panel2', 32)
    for u in (860, 979.5, 1057.5): lathe(p, u, 731.5, [(2.6, 0), (2.6, 1), (1.6, 1.3), (1.5, .4), (0, .4)], 'dark', 20)


def aidews():
    p = Pl(716, 512, 694); plate(p, [(654, 454), (780, 453), (783, 571), (664.5, 572.5)], -30, 6, 'panel2', r=3, b=.9, holes=[([(668.5, 465.5), (772, 465), (776, 560), (673.5, 560.5)], 2)]); scr = [(671, 468), (766.5, 467.5), (771, 557.5), (676, 558)]; plate(p, [(662, 463.5), (775, 463), (778, 562), (668, 562.5)], 4, 7.6, 'dark', r=4, b=1, holes=[(scr, 2)]); picture(p, scr, 6.0, 'aidews'); plate(p, [(670, 467), (769, 466), (773, 559), (675, 559.5)], 6.6, 6.8, 'screenglass', b=0)
    text(p, 716, 458.6, 'AIDEWS', 7.2, z=6.06, sx=1.25)
    for u, v in ((660.7, 494), (664, 533)): plate(p, turned(u, v, 6, 19, 0), 5, 6.6, 'black', r=1, b=.3); strip(p, [(u, v - 7), (u + .4, v + 7)], 1.8, 6.66, 'white')
    for u, w in ((690, 18), (717.5, 9), (731, 9), (760, 18)): plate(p, turned(u, 568.4, w, 6, 0), 5, 6.6, 'black', r=1, b=.3)
    for u, s in ((690, -1), (760, 1)): strip(p, [(u - 6 * s, 568.4), (u + 3 * s, 568.4)], 1.2, 6.66, 'white'); plate(p, [(u + 7 * s, 568.4), (u + 2 * s, 565.6), (u + 2 * s, 571.2)], 6.5, 6.67, 'white', b=0)
    strip(p, [(715, 568.4), (720, 568.4)], 1.3, 6.66, 'white'); strip(p, [(728.4, 568.4), (733.6, 568.4)], 1.3, 6.66, 'white'); strip(p, [(731, 565.8), (731, 571)], 1.3, 6.66, 'white')
    for u, v in ((659.5, 459.5), (668, 568)): screw(p, u, v, 2.8, 5.8, h=.6)


def standby():
    p = Pl(1210, 505, 694); plate(p, [(1150, 436), (1276.5, 435), (1272.5, 573), (1143, 571)], -30, 6, 'panel2', r=2, b=.9, holes=[(rect(1157, 453, 1257, 555), 1)]); scr = [(1161, 456), (1255, 456), (1251, 551), (1157.5, 552)]; plate(p, [(1155.5, 450), (1262, 449.5), (1257.5, 556), (1152, 557)], 3, 8, 'dark', r=4, b=1.2, holes=[(scr, 1)]); picture(p, scr, 6.4, 'attitude'); plate(p, [(1160, 455), (1256, 455), (1252, 552), (1157, 553)], 7.0, 7.2, 'screenglass', b=0)
    for u, t in ((1181, 'ALIGN'), (1214.5, 'BRT')): plate(p, turned(u, 561.4, 24, 13.5, 0), 5, 8.6, 'keyin', r=1.4, b=.5); text(p, u, 561.4, t, 5, z=8.66)
    screw(p, 1270, 440.5, 4, 5.8, h=.7); q = Pl(1262, 556, 690, yaw=15, pitch=-6); lathe(q, 1262, 556, [(17, 0), (17, 2), (15.5, 3), (13.2, 3.4), (13.2, 25), (12.2, 26.6), (0, 26.9)], 'grey', 48, sharp=40)
    p = Pl(1306, 537, 696); plate(p, [(1277.5, 507.5), (1335, 507), (1333, 566), (1275.5, 566)], -12, 5, 'panel2', r=1.5, b=.8); plate(p, turned(1308.7, 537, 37, 37.5, 0), 4, 7, 'dark', r=2, b=.7); plate(p, turned(1308.7, 537, 31.5, 32, 0), 6, 9.4, 'cap', r=1.5, b=.6); strip(p, rounded([Vector(a) for a in turned(1308.7, 537, 28.5, 29, 0)], 1, 3), 1.1, 9.46, 'dim', cyc=True); text(p, 1308.7, 537, 'PARS', 6.6, 'dim', z=9.46)
    screw(p, 1285, 514, 4.6, 4.8, h=.8); screw(p, 1325, 559, 4.2, 4.8, h=.8)


def lamp(p, q, z, t=(), split=None, frame='frame', a=0, h=6, depth=16, face='lampface'):
    """a warning light: frame, pale face, engraved letters. q: four corners"""
    c = sum((Vector(x) for x in q), Vector((0, 0))) / 4; inn = [Vector(x) + (c - Vector(x)).normalized() * 2.6 for x in q]; plate(p, q, z - depth, z, frame, r=1, b=.4, holes=[([tuple(x) for x in inn], .4)])
    parts = [inn]
    if split is not None: i = split; A, B, C, D = (inn[(k + i) % 4] for k in range(4)); m, n = (A + D) / 2, (B + C) / 2; g = (D - A).normalized() * .55; parts = [[A, B, n - g, m - g], [m + g, n + g, C, D]]
    for x in parts: plate(p, [tuple(k) for k in x], z - depth, z - .5, face, r=.4, b=.35)
    for u, v, s, hh in t: text(p, u, v, s, hh, 'dim' if frame == 'frame' else 'grid', a, z=z - .44, sx=.95)


def lights():
    p = Pl(500, 540, 588, yaw=10, pitch=2); B = lambda q, z0, z1, g=5, m='dark': plate(p, q, z0, z1, m, r=2, b=.8)
    mc = [(541, 450), (574, 476), (526, 531), (497, 502.5)]; c2 = [(473, 536), (495.5, 559.5), (455, 610), (430, 587)]
    B([(539, 444), (581, 475), (527, 538), (491, 503)], -46, -2.5); B([(473, 530), (502, 559), (456, 617), (423, 587)], -24, -2.5); B([(500, 512), (526, 540), (510, 552), (480, 530)], -70, -12, m='panel2')
    lamp(p, mc, 0, [(528.5, 484.5, 'MASTER', 8.4), (536, 491.5, 'CAUTION', 8.4), (544, 498.5, 'PRESS TO RESET', 4)], a=-49)
    A, Bc, C, D = [Vector(x) for x in c2]; m, n = (A + D) / 2, (Bc + C) / 2; e = (D - A).normalized() * .7
    for q, s, tt in (([A, Bc, n - e, m - e], 1, ('T/F', 'FAIL')), ([m + e, n + e, C, D], 1, ('WPN', 'REL'))): lamp(p, [tuple(x) for x in q], 0, split=1, a=-49); k = sum(q, Vector((0, 0))) / 4; dx = Vector((.7, .72)) * 5.6; text(p, k.x - dx.x, k.y - dx.y, tt[0], 4.2, 'dim', -49, z=-.4); text(p, k.x + dx.x, k.y + dx.y, tt[1], 4.2, 'dim', -49, z=-.4)
    plate(p, [(427, 602), (453, 622), (417, 667), (408, 684), (412, 722), (414, 752), (405, 761), (367, 766), (359, 730), (357, 690), (365, 655)], -60, -9, 'dark', r=[4, 4, 20, 12, 8, 4, 3, 3, 6, 10, 10], b=1.2, name='bracket')
    lamp(p, [(406, 615.5), (427.5, 634), (412.5, 649.5), (392, 632.5)], 2, [(407, 629.5, 'WARN', 5), (412.6, 635.8, 'RESET', 5)], a=-47, frame='bone', face='cap', depth=12); lamp(p, [(384.5, 643), (405, 660), (390, 676), (370.5, 659.5)], 2, frame='bone', depth=12); lamp(p, [(363.4, 700.6), (389.7, 697.3), (392.3, 720.8), (367.2, 723.6)], 2, frame='bone', depth=12); lamp(p, [(368, 734), (395, 730), (399, 756), (371, 759)], 2, [(382.6, 740.5, 'IFF', 5.2), (383.8, 749, 'IDENT', 5.2)], a=-7, frame='bone', face='cap', depth=12)
    screw(p, 513, 528, 5, -13, h=1); strip(p, [(369, 729), (396, 725.5)], .8, -8.9, 'black')
    p = Pl(1455, 570, 588, yaw=-10, pitch=2); mod = [[(1419, 495), (1439, 517.5), (1412.5, 544), (1390, 516)], [(1440, 520), (1460.5, 545), (1436, 572), (1414, 545.5)], [(1462, 547), (1482.5, 573), (1457.5, 600), (1437, 573.5)], [(1484, 575), (1504.5, 601), (1479, 627), (1459, 601.5)], [(1505.5, 602.5), (1525.5, 630), (1500, 654), (1480, 628.5)]]
    plate(p, [(1419, 489), (1531, 630), (1500, 660), (1383, 516)], -80, -2.5, 'dark', r=2, b=.8)
    for i, (q, t) in enumerate(zip(mod, (('ENG FIRE', 'ENGINE'), ('HYD/OIL', 'PRESS'), ('FLCS', 'DBU ON'), ('TO/LDG', 'CONFIG'), ('CANOPY', 'OXY LOW')))):
        lamp(p, q, 0, split=None if i == 3 else 0, a=51); k = sum((Vector(x) for x in q), Vector((0, 0))) / 4; d = Vector((.76, -.65)) * (6.2 if i != 3 else 4.4); text(p, k.x + d.x, k.y + d.y, t[0], 4.2 if i != 3 else 5, 'dim', 51, z=-.4); text(p, k.x - d.x, k.y - d.y, t[1], 4.2 if i != 3 else 5, 'dim', 51, z=-.4)
    plate(p, [(1386, 458), (1428, 482), (1394, 512), (1382, 498), (1381, 472)], -70, -34, 'panel2', r=8, b=2); strip(p, [(1531, 672), (1551, 654)], 4, -8, 'grid')
    for u, v, s, r in ((607, 462, 1, 11), (1360, 489, -1, 18)):                                                         # small lamps on a joint
        q = Pl(u, v, 640, pitch=10); lathe(q, u, v, [(r, -14), (r, 0), (r * .9, 3), (r * .72, 4), (r * .70, -2), (0, -2)], 'black', 40); lathe(q, u, v, [(r * .66, -2), (r * .5, 3), (r * .3, 5), (0, 5.6)], 'screenglass', 32); lathe(q, u, v, [(2.4, -2), (2.2, 2), (0, 3)], 'amber', 16); a = q.world(u - r * 1.25, v, 1); b = q.world(u + r * 1.25, v, 1); rod(a, b, [(1.6, 0), (2.2, 0), (2.2, .06), (1.1, .06), (1.1, .94), (2.2, .94), (2.2, 1), (0, 1)], 'steel', 16)


def toggle(p, u, v, to, z=0, ball=6.2, flat=False, lift=20, r=8.6, mat='chrome', core='redplastic'):
    """toggle switch: six-sided nut, threaded collar, polished lever. to: where the tip is in the picture"""
    plate(p, circ(u, v, r, 6, .26), z, z + 2.0, 'steel', r=.6, b=.35, holes=[(circ(u, v, r * .62, 20), 0)]); lathe(p, u, v, [(r * .74, 0), (r * .74, .5), (r * .7, .5)], 'steel', 24, z=z); prof = [(r * .62, 0)]
    for i in range(5): prof += [(r * .62, 1.8 + i * .5), (r * .56, 2.05 + i * .5)]
    lathe(p, u, v, prof + [(r * .56, 4.4), (r * .42, 4.4), (r * .40, 2.2), (0, 2.2)], 'steel', 28, z=z); lathe(p, u, v, [(r * .40, 2.2), (r * .40, 2.6), (0, 2.8)], core, 20, z=z); ball *= 1.1; a = p.world(u, v, z + 1.6); b = p.world(to[0], to[1], z + lift); k = p.k(u, v) * 1000; B = ball * k; s = 2.0
    pr = [(s * .8, 0), (s, .15), (s * 1.15, .62), (B * .72, .80), (B * .96, .88), (B, .93), (B * .9, .975), (B * .55, .998), (0, 1)] if not flat else [(s, 0), (s, .15), (s * 1.6, .80), (s * 1.8, .86), (B, .875), (B, .975), (B * .9, 1), (0, 1)]
    rod(a, b, pr, mat, 32)


def stripes(p, q, z, n=5, w=.33):
    """yellow plate with black slanted stripes"""
    from shapely.geometry import Polygon
    plate(p, q, z - .6, z, 'stripe', r=1, b=.15); Q = Polygon(q).buffer(-.7); x0, y0, x1, y1 = Q.bounds; s = (x1 - x0 + y1 - y0) / n
    for i in range(-1, n + 1):
        a = x0 + y0 + i * s + s * .5; b = a + s * w; g = Q.intersection(Polygon([(a - y0 + 9, y0 - 9), (b - y0 + 9, y0 - 9), (b - y1 - 9, y1 + 9), (a - y1 - 9, y1 + 9)]))
        if not g.is_empty and g.geom_type == 'Polygon': plate(p, list(g.exterior.coords)[:-1], z - .02, z + .05, 'blackpaint', b=0)


def misc():
    p = Pl(490, 750, 655, yaw=7, pitch=2); z = 0; T = lambda u, v, t, h=6.6, **k: text(p, u, v, t, h, **k)
    plate(p, [(446, 600), (521, 599), (526, 604), (543, 780), (549, 850), (541, 878), (538, 917), (434, 912), (438, 868), (446, 846), (447, 820), (445, 690)], -45, z, 'panel', r=[4, 4, 3, 5, 14, 8, 2, 2, 8, 10, 4, 3], b=.9, name='misc')
    T(498.5, 612, 'DRAG CHUTE', a=-1); T(499, 621, 'DEPLOY', a=-1); T(506, 687, 'NORM/REL', a=1.5); T(470.5, 690.5, 'LASER'); T(471.5, 700, 'ARM'); T(474, 736.5, 'OFF', 5.6); T(507, 731, 'ALT REL'); T(496.5, 778.5, 'MASTER ARM'); T(518.8, 796.5, 'OFF', 5.6); T(497, 814.5, 'SIMULATE', 5.6); strip(p, [(457, 821.7), (531, 822)], 1, .06, 'white'); T(487, 857.7, 'AUTO PILOT')
    for i, c in enumerate('MISC'): T(439.8 + i * 1.1, 870.5 + i * 9.7, c, 7.6)
    lathe(p, 474.5, 756.3, [(1.3, 0), (1.3, .08), (0, .08)], 'white', 14)
    # guarded switch: red cover, open at the bottom
    q = Pl(500, 655, 645, yaw=7, pitch=9); G = [(482, 628), (514.5, 627), (518, 678.5), (513, 680), (512.5, 668), (489, 669), (488.5, 681), (484.5, 679)]; plate(q, G, -3, 1.5, 'redplastic', r=[4, 4, 1.5, 1.5, 4, 4, 1.5, 1.5], b=.7, name='guard'); [plate(q, a, -9, 5, 'redplastic', r=1.6, b=.8) for a in ([(481, 627), (485.5, 627), (489, 681), (484, 681)], [(511.5, 626.5), (516, 626.5), (520, 680), (514.5, 680)])]; plate(q, [(481, 626.5), (516, 626), (516.2, 632), (481.4, 632.5)], -9, 4.2, 'redplastic', r=2, b=1); plate(q, [(487, 636), (512, 635.5), (514, 662), (489, 663)], 1.2, 2.3, 'redplastic', r=3, b=.6); rod(q.world(479.5, 630, 1), q.world(518, 629.5, 1), [(1.2, 0), (1.2, 1), (0, 1)], 'steel', 14)
    [lathe(q, a, b, [(1.9, 0), (1.9, 6), (0, 6.3)], 'steel', 12) for a, b in ((486, 659), (517, 657))]; toggle(p, 499, 672, (498.8, 675.5), 0, ball=4.8, lift=23, r=7.4)
    toggle(p, 470, 718, (459.5, 739), 0, ball=8.4, flat=True, lift=24, r=9.6); toggle(p, 495.5, 796, (486.5, 814), 0, ball=6.4, lift=25, r=9.2)
    lathe(p, 505, 749, [(13, 0), (13, 2.4), (12, 3.4), (10.8, 3.4), (10.6, 1.5), (0, 1.5)], 'steel', 40); lathe(p, 505, 749, [(9.7, 0), (9.7, 6.4), (8.6, 7.6), (0, 7.9)], 'redplastic', 40)
    for u, v in ((458, 658), (523, 848)): screw(p, u, v, 5.2, 0, h=1)
    plate(p, turned(487, 881, 28, 28.5, 0), -1, 1.4, 'dark', r=1, b=.4); [(plate(p, turned(487, 881 + s * 6.4, 23, 11.6, 0), 0, 2.4, 'cap', r=.8, b=.3), text(p, 487, 881 + s * 6.4, t, 5.4, 'dim', z=2.46)) for s, t in ((-1, 'TEST'), (1, 'HOLD'))]
    for r in (0, 1):                                                                                                   # slanted side walls with vents
        X = MIR if r else (lambda u: u); w = Pl(X(556), 700, 700, yaw=-32 if r else 32); a = [(X(526), 588), (X(566), 566), (X(578), 797), (X(545), 838)]; plate(w, a, -14, 0, 'panel2', r=1, b=.5, name='sidewall')
        for u, v in ((544.5, 629), (545.7, 651), (548, 674.5), (551, 699), (552.5, 722), (555.5, 745.5), (560, 779)): c = turned(X(u + (3 if v < 640 else 0)), v, 10, 13, 0); plate(w, c, -.6, .7, 'dark', r=3, b=.5); plate(w, turned(X(u + (3 if v < 640 else 0)), v, 7.5, 10.5, 0), 0, .9, 'vent', r=2.6, b=.35)


def engine():
    p = Pl(1432, 775, 655, yaw=-7, pitch=2); T = lambda u, v, t, h=6.4, **k: text(p, u, v, t, h, **k)
    plate(p, [(1390, 640), (1411, 640), (1413, 630), (1421, 626.5), (1429, 630), (1431, 640), (1455, 640), (1458, 672), (1465, 780), (1478, 885), (1475, 901), (1466, 906), (1385, 908), (1384, 900), (1388, 760)], -45, 0, 'panel', r=[3, 3, 5, 7, 5, 3, 3, 4, 6, 6, 6, 4, 2, 3, 6], b=.9, holes=[(rect(1405.7, 668.7, 1437, 686.7), .6), (rect(1404.5, 703, 1445.7, 721), .6), (rect(1401, 735.5, 1449.5, 777.5), .6), (rect(1399.3, 790, 1448.3, 831.7), .6), (rect(1396.7, 842.3, 1445.7, 885), .6)], name='engine')
    for r, n in (((1405.7, 668.7, 1437, 686.7), 'eng_oil'), ((1404.5, 703, 1445.7, 721), 'eng_flow'), ((1401, 735.5, 1449.5, 777.5), 'eng_rpm'), ((1399.3, 790, 1448.3, 831.7), 'eng_temp'), ((1396.7, 842.3, 1445.7, 885), 'eng_noz')): R = (r[0] - .8, r[1] - .8, r[2] + .8, r[3] + .8); picture(p, rect(*R), -2.2, n); plate(p, rect(*R), -1, -.8, 'screenglass', b=0)
    T(1408, 663.7, 'OIL-PSI'); T(1413, 697.3, 'FLOW-PPM'); T(1406.7, 730.3, 'RPM-%'); T(1406.3, 784.8, 'TEMP-°C'); T(1403, 837.9, 'NOZ-%')
    for a, b, v in ((1431.5, 1453, 694), (1420, 1454.5, 727), (1424, 1459, 781.7), (1416, 1466, 835)): strip(p, [(a, v), (b, v - .4)], 1, .06, 'white')
    screw(p, 1421, 635.5, 6.2, 0, h=1.2); screw(p, 1470, 894, 6.2, 0, h=1.2); [screw(p, u, v, 4.8, 0, kind='hex', h=1) for u, v in ((1401.7, 651.7), (1446, 651), (1455.5, 792.5), (1411, 896), (1449, 895))]; [lathe(p, u, v, [(2.2, 0), (2.2, .5), (0, 1)], 'ledoff', 14) for u, v in ((1448, 677.5), (1456.7, 770.5))]


def fuel():
    p = Pl(1470, 1000, 630, yaw=-7, pitch=8); T = lambda u, v, t, h=4.9: text(p, u, v, t, h, a=2.5)
    plate(p, [(1376, 904), (1561, 919), (1556, 1200), (1360, 1200)], -40, -7, 'panel2', r=2, b=.8, name='fuel_base'); plate(p, [(1378, 907), (1560, 920.5), (1550, 1091), (1375, 1082)], -8, -5.5, 'black', r=2, b=.4)
    D = dict(total=(1470.7, 949, 62, 21), lcft=(1428.3, 971, 37, 16), fwd=(1469.3, 979.3, 37, 16), rcft=(1510, 976.3, 37, 16), lwing=(1429.3, 1002.3, 30, 16), aft=(1467.3, 1004.7, 37, 16), rwing=(1505, 1007.3, 30, 16), ra=(1449.3, 1027.3, 28, 16), rf=(1482, 1028.7, 28, 16), lext=(1423.3, 1049.3, 37, 16), cext=(1464, 1058.3, 37, 16), rext=(1505, 1055, 37, 16)); q = lambda x, e=0: turned(x[0], x[1], x[2] + e, x[3] + e, 2.5)
    plate(p, [(1406.7, 917.3), (1535, 926.7), (1536.7, 941), (1550, 942.3), (1543.3, 1070), (1528.3, 1070.7), (1527.3, 1084), (1399.3, 1076.7), (1398.3, 1061.7), (1385, 1060), (1392.7, 933.3), (1406, 932.7)], -8, 0, 'panel', r=[2, 2, 3, 2] * 3, b=.8, holes=[(q(x), .5) for x in D.values()], name='fuel')
    for k, x in D.items(): picture(p, q(x, 1.4), -1.8, 'fuel_' + k); plate(p, q(x, 1.4), -.9, -.7, 'screenglass', b=0)
    for u, v, t in ((1471, 936.4, 'TOTAL'), (1418.7, 960.2, 'LCFT'), (1518.3, 965.6, 'RCFT'), (1469, 969.4, 'FWD'), (1426.7, 992, 'LWING'), (1467.3, 994.5, 'AFT'), (1508.3, 997.2, 'RWING'), (1445, 1017, 'A'), (1465.7, 1018, 'RSVR'), (1487.7, 1019, 'F'), (1413.3, 1038.5, 'LEXT'), (1464.3, 1047.6, 'CEXT'), (1514, 1044.4, 'REXT'), (1541.7, 952, 'F'), (1535.3, 1058.3, 'A')): T(u, v, t)
    T(1437.7, 927.3, 'AR   STATUS', 5.6)
    strip(p, [(1454.3, 960.7), (1449, 971.7), (1447.7, 982.3), (1408.3, 989.3), (1406, 1013.3), (1434, 1017.3), (1433.3, 1038.3), (1498.3, 1043.3), (1500, 1020.7), (1526.7, 1022.3), (1528.7, 996.7), (1489.3, 988.3), (1490.7, 976.7), (1486, 962.7)], 1.3, .06, 'white'); strip(p, [(1535, 983.5), (1531.3, 983.3), (1529, 1026.6), (1533, 1026.8)], 1.1, .06, 'white'); plate(p, turned(1539, 1002.3, 6, 4.6, 2.5), 0, .3, 'green', b=0)
    for u, v in ((1400, 924.5), (1543, 933.5), (1391, 1067), (1535, 1077)): screw(p, u, v, 5.4, -5.5, h=2.4)
    for u, v in ((1413.3, 938.7), (1528.3, 946), (1417.3, 1068.3), (1507.3, 1074)): screw(p, u, v, 4.6, 0, kind='hex', h=1)
    for u, v in ((1414, 1109), (1525, 1108)): lathe(p, u, v, [(6, 0), (5.6, 1.6), (3.6, 3), (0, 3.4)], 'dark', 28, z=-7)
    for a in range(5): plate(p, rect(1374 + a * 44, 1121, 1416 + a * 44, 1190), -7, -5, 'panel', r=1, b=.4)
    w = Pl(1600, 1120, 560, pitch=30, yaw=-10); plate(w, [(1528, 1126), (1534, 1104), (1552, 1097), (1626, 1095), (1662, 1112), (1674, 1160), (1520, 1160)], -30, 0, 'black', r=[6, 10, 10, 10, 12, 4, 4], b=1.5); plate(w, [(1552, 1140), (1558, 1110), (1626, 1098), (1660, 1118), (1666, 1160), (1552, 1160)], 0, 5, 'rubber', r=9, b=1.5); lathe(w, 1578, 1127, [(11, 5), (11, 10), (9, 12), (0, 12.6)], 'redplastic', 36); lathe(w, 1639, 1126, [(29, 5), (29, 9), (27, 16), (23, 17), (22, 15.5), (0, 15.5)], 'steel', 56)


def gear():
    p = Pl(420, 1030, 610, yaw=8, pitch=8); T = lambda u, v, t, h=6.6, **k: text(p, u, v, t, h, **k)
    plate(p, [(317, 957), (522, 928), (523, 1044), (511, 1047), (511, 1200), (200, 1200), (236, 1116), (252, 1070), (283, 1035), (312, 1030)], -40, 0, 'panel', r=2, b=.8, name='gear'); plate(p, [(312, 948), (344, 902), (434, 911), (545, 916), (549, 1160), (300, 1160)], -46, -9, 'panel2', r=2, b=1, name='gear_base'); plate(p, [(468, 933), (524, 927), (523.5, 1045), (476, 1043)], -4, .7, 'panel', r=2, b=.5)
    T(358, 965.7, 'EMER STORES'); T(357, 975.2, 'JETTISON'); stripes(p, [(328.5, 982), (386.5, 982), (386.5, 1038.5), (328.5, 1038.5)], 1.2, 5); lathe(p, 357.3, 1008.5, [(24.6, 1), (24.6, 5), (23.6, 6), (21, 6), (20, 5), (19.5, 2)], 'lightgrey', 64); lathe(p, 357.3, 1008.5, [(19.5, 1), (19.5, 3.8), (18, 4.4), (12, 3.4), (7, 3.2), (6.4, 5), (0, 5.2)], 'grey', 56)
    for u, v in ((321.7, 975.7), (510, 936.7)): lathe(p, u, v, [(8.2, 0), (8.2, 1.4), (7, 2), (5.4, 2), (5.2, .6)], 'ring', 36, z=.6); screw(p, u, v, 5, .8, kind='slot', h=1.2)
    screw(p, 401.7, 967.7, 4.6, 0, h=.9); Z = .1
    for q in ([(422, 976), (419.5, 990), (419.8, 1018.3), (390, 1018.3), (390, 1014.6), (406, 1004.5)], [(439.5, 976), (442, 990), (441.7, 1018.3), (471.5, 1018.3), (471.5, 1013.3), (456, 1003)], [(420, 1024), (420, 1028.5), (404.6, 1040), (404.6, 1044.3), (422, 1044.3), (426, 1047), (436, 1047), (440, 1044.3), (457, 1044.3), (457, 1040), (441.7, 1028.5), (441.7, 1024)]): strip(p, q, 1.3, Z, 'white')
    plate(p, [(431.3, 947), (434, 955.5), (428.6, 955.5)], 0, .1, 'white', b=0)
    for i, c in enumerate('WHEELS'): T(430.7, 988.5 + i * 7.9, c, 6.4)
    for u, v in ((426, 966), (405.7, 995), (447.7, 995)): lathe(p, u, v, [(10.2, 0), (10.2, 3), (9.2, 4), (7.4, 4), (7, 2.4)], 'ring', 40, z=.4); lathe(p, u, v, [(7, 0), (7, 2.2), (5, 3.2), (0, 3.8)], 'lampgreen', 32, z=.4)
    stripes(p, [(473, 950), (510, 950), (510, 968.5), (473, 968.5)], .9, 4); T(498, 959, 'HOOK', 5.6, z=1); T(510.3, 974, 'UP', 6, z=.76); T(510, 999.5, 'DN', 6, z=.76); toggle(p, 493, 983, (484, 972), .7, core='brown', ball=6, lift=17, r=9.6); a, b = p.world(490, 978, 12), p.world(483, 950, 34); rod(a, b, [(4.6, 0), (6.4, .1), (6.8, .5), (6.4, .95), (5.2, 1), (0, 1)], 'brown', 20)
    # landing gear handle: a small wheel, with a lamp in it
    a, b = p.world(486, 1100, 14), p.world(485.5, 1034, 26); rod(a, b, [(5.5, 0), (5.5, .97), (4.5, 1), (0, 1)], 'dark', 24); plate(Pl(486, 1060, 588, yaw=8, pitch=8), [(477, 1030), (495, 1030), (495, 1092), (477, 1092)], -6, 0, 'dark', r=4, b=2); a, b = p.world(484.5, 1036, 26), p.world(484, 1019, 28); rod(a, b, [(3.2, 0), (3.2, .4), (4.4, .45), (4.4, .62), (3, .68), (4.6, .74), (4.6, .95), (3.6, 1), (0, 1)], 'chrome', 28)
    c = p.world(453, 1050, 40); R = .0148; n = 72; prof = []
    for i in range(41): t = i / 40 * 2 - 1; g = .93 if abs(abs(t) - .22) < .045 or abs(abs(t) - .50) < .045 or abs(t) < .03 else 1.; prof.append((R * math.sqrt(max(0, 1 - abs(t) ** 4.2)) * g if abs(t) < .999 else 0, t * .0112))
    vs, fs = lathe_mesh(prof, n, False); mesh('gearwheel', vs, fs, 'rubber', Matrix.Translation(c) @ p.r.to_4x4() @ Matrix.Rotation(math.radians(58), 4, 'Y') @ Matrix.Rotation(math.radians(14), 4, 'X'), 40); rod(p.world(458, 1056, 40), p.world(486, 1058, 30), [(4, 0), (4, 1), (0, 1)], 'steel', 20); lathe(Pl(449, 1076, 574, yaw=8, pitch=-34), 449, 1078, [(9, -6), (9, 1), (6, 3.6), (0, 4.4)], 'lamporange', 32)
    for u, v, t, h in ((291, 1053.4, 'PITOT', 6.4), (291, 1062.7, 'HEAT', 6.4), (311.5, 1082.7, 'OFF', 6), (292, 1101, 'TEST', 6), (333, 1052.7, 'BRAKES', 6.4), (333, 1062.5, 'CHAN 1', 5.4), (331.7, 1100, 'CHAN 2', 5.4), (376.7, 1049.3, 'PARKING', 6.4), (376.7, 1058.7, 'BRAKE', 6.4), (410.7, 1080, 'ANTI-SKID', 6), (374.7, 1102, 'OFF', 6)): T(u, v, t, h)
    toggle(p, 291.7, 1081.7, (282, 1095), 0, core='brown', ball=8, lift=24, r=10); toggle(p, 333.7, 1081.5, (329, 1074), 0, core='brown', ball=4.6, lift=22, r=10.5); toggle(p, 379, 1080.5, (371.5, 1086), 0, core='brown', ball=8.4, lift=26, r=10.5)
    T(450, 1094.8, 'DN LOCK'); T(450, 1104.2, 'REL'); stripes(p, [(428.5, 1110.5), (473, 1110.5), (473, 1150), (428.5, 1150)], 1, 5); lathe(p, 457, 1131, [(17, 1), (17, 5), (15, 8), (9, 9.5), (0, 10)], 'stripe', 44); lathe(p, 359, 1129, [(5, 0), (4.6, 1.6), (0, 2.6)], 'white', 20)


def hud():
    d = 722; p = Pl(960, 230, d)
    for r in (0, 1):
        q = [(733.5, 66), (765, 65), (769, 152), (787, 380), (791, 408), (758, 410), (745, 205)] if not r else [(1161, 64), (1193.5, 66), (1185, 205), (1169, 408), (1134, 406), (1133, 380), (1157, 152)]
        plate(p, q, -34, 0, 'hudblack', r=2.5, b=1.4, name='hudframe'); c = [(742.5, 154.5), (768.5, 154), (770.5, 194), (744, 194.5)] if not r else [(1158.5, 152.5), (1186.5, 152), (1185, 192.5), (1158, 193)]; plate(p, c, -36, 5, 'clamp', r=2.5, b=1.4); h = (753.5, 161) if not r else (1173, 160); lathe(p, *h, [(6.6, 5), (6.6, 5.6), (5.2, 6), (4.6, 5.8), (4.4, 5.1), (0, 5.1)], 'black', 30); text(p, h[0] + (3 if not r else -1), h[1] + 20, 'HUD', .01) if 0 else None
        cc = [(757, 60), (775, 57), (788, 60), (790, 66), (779, 74), (766, 76)] if not r else [(1140, 54), (1152, 50), (1163, 54), (1160, 72), (1149, 68), (1140, 60)]; plate(p, cc, -10, -6, 'sill', r=4, b=1); tube([p.world(*x) for x in (((788, 50, -4), (791, 60, -4), (788, 66, -4)) if not r else ((1133, 44, -4), (1136, 56, -4), (1140, 65, -4)))], .5, 'gold')
        plate(p, [(735, 68), (764, 66.5), (764, 71), (735.3, 74)] if not r else [(1161.5, 66), (1193, 68), (1192.6, 74), (1161.8, 71)], 0, 1, 'lip', r=1.5, b=.5)
        k = (777, 407) if not r else (1150, 408); lathe(Pl(*k, 700, pitch=30), *k, [(7.5, -24), (7.5, 0), (6.6, 3), (4, 5), (0, 5.6)], 'lip', 32)
        for v in (100, 250, 330): x = (753 + (v - 66) * .07 if v < 210 else 756 + (v - 205) * .1) if not r else (1177 - (v - 66) * .07 if v < 210 else 1168 - (v - 205) * .1); lathe(p, x, v, [(2.6, 0), (2.3, .7), (0, 1)], 'dark', 16)
    arc = [(741.8 + (1184.6 - 741.8) * i / 40, 0) for i in range(41)]; Y = lambda u, top: top + 48.3 * abs((u - 963.2) / 221.4) ** 2.05; a = [(u, Y(u, 10.7)) for u, _ in arc]; b = [(u, Y(u, 27)) for u, _ in arc]; vs, fs = [], []
    for (u, v), (u2, v2) in zip(a, b):                                                                                 # gold rim on top of the glass
        for t, z in ((0, -14), (0, -4), (.12, 0), (.34, 2.2), (.55, 2.6), (.78, 1.4), (.95, 0), (1, -3), (1, -14)): vs.append(p.world(u + (u2 - u) * t, v + (v2 - v) * t, z))
    m = 9; fs = [(i * m + k, i * m + (k + 1) % m, (i + 1) * m + (k + 1) % m, (i + 1) * m + k) for i in range(40) for k in range(m)] + [list(range(m)), [40 * m + k for k in range(m)]]; mesh('hudrim', vs, fs, 'gold', None, 60)
    plate(p, [(u, v - 3) for u, v in b[2:-2]] + [(1161, 66), (1134, 380), (786, 380), (765, 66)], -9, -5, 'hudglass', b=0, name='hudglass'); picture(p, [(755, 12), (1165, 12), (1165, 392), (755, 392)], -4.2, 'hud', 'hudpicture')
    f = Pl(960, 378, 800); plate(f, [(829, 379), (846, 371), (862, 366), (877, 364), (884, 356.5), (893, 355), (901, 363), (922, 361), (929, 352), (937, 349), (977, 349), (985, 352), (992, 361), (1012, 363), (1022, 356), (1031, 355), (1039, 364), (1056, 367), (1068, 371), (1083, 379), (1083, 384), (829, 384)], -40, 0, 'rubber', r=4, b=2.5); rod(P(956.5, 382, 792), P(956.5, 320, 792), [(12.6, 0), (12.6, .72), (11.8, .82), (9.6, .92), (5.5, .98), (0, 1)], 'dark', 48); lathe(Pl(956.5, 346, 778), 956.5, 346, [(9.5, -4), (9.5, 0), (8, .8), (7.2, 0), (0, -.6)], 'gloss', 40); plate(f, [(937, 340), (976, 340), (976, 380), (937, 380)], -30, 6, 'black', r=0, b=1.5)
    # lens that throws the picture on the glass
    L = Pl(960, 440, 775, pitch=62.5); k = 1; vs, fs = lathe_mesh([(.1085, -.03), (.1085, 0), (.1070, .0016), (.1030, .0016), (.1020, .0002)], 96, False); mesh('lensring', vs, fs, 'dark', L.m); vs, fs = lathe_mesh([(.1022, 0), (.1022, .0018), (.1012, .0020), (.1004, .0008)], 96, False); mesh('lensgold', vs, fs, 'gold', L.m); vs, fs = lathe_mesh([(.1006, -.001)] + [(.1006 * math.cos(t / 12 * math.pi / 2), -.001 + .010 * math.sin(t / 12 * math.pi / 2)) for t in range(1, 12)] + [(0, .009)], 96, False); mesh('lens', vs, fs, 'lensgreen', L.m, 60)
    for r in (0, 1): X = (lambda u: u) if not r else (lambda u: 1920 - u); plate(Pl(X(820), 392, 770), [(X(787), 380), (X(842), 380), (X(842), 402), (X(812), 414), (X(787), 414)], -8, 0, 'rubber', r=2, b=1); plate(Pl(X(815), 388, 762), [(X(789), 383), (X(838), 383), (X(838), 396), (X(789), 402)], 0, 3, 'dark', r=2, b=.8)


def indexers():
    for r in (0, 1):
        d = 660; p = Pl(1228 if r else 687, 340, d, yaw=-6 if r else 6); u0, u1, v0, v1 = (1208.6, 1246.5, 288, 389) if r else (668.5, 706, 293, 391)
        plate(p, rect(u0, v0, u1, v1), -34, -10, 'dark', r=3, b=1); plate(p, rect(u0, v0, u1, v1), -11, 0, 'dark', r=4, b=1, holes=[([(u0 + 3, v0 + 4), (u1 - 3, v0 + 4), (u1 - 3, v1 - 3), (u0 + 3, v1 - 3)], 1.5)], name='indexer'); q = Pl((u0 + u1) / 2, 340, d + 8, yaw=-6 if r else 6, pitch=2); plate(q, rect(u0 + 4, v0 + 5, u1 - 4, v1 - 4), -2, 0, 'panel', r=1, b=.3)
        if not r:
            strip(q, [(685.5, 309), (691.5, 327), (697.5, 309)], 2.2, .1, 'redsym'); strip(q, circ(691.8, 342, 7.6, 32), 2.2, .1, 'greensym', cyc=True); strip(q, [(686, 376), (691.8, 358), (697.6, 376)], 2.2, .1, 'yellowsym'); screw(q, 679.5, 381, 4.6, 0, h=1); tube([p.world(*x) for x in ((649, 304.6, -14), (666, 305, -12), (668, 312, -12), (666, 343, -12), (668, 369, -12))], .8, 'steel'); rod(p.world(664, 343, -16), p.world(671, 343, -8), [(2.4, 0), (2.4, 1), (0, 1)], 'steel', 16)
        else:
            for v, t, m in ((314, ('RDY',), 'bluesym'), (337.5, ('AR/', 'NWS'), 'greensym'), (361.4, ('DISC',), 'redsym')): plate(q, turned(1229.5, v, 16, 17, 0), -1, .8, 'cap', r=2, b=.4); [text(q, 1229.5, v + (i - (len(t) - 1) / 2) * 7, s, 5, m, z=.86) for i, s in enumerate(t)]
            screw(q, 1221.4, 377.5, 4.6, 0, h=1); tube([p.world(*x) for x in ((1247.5, 328, -10), (1249, 300, -9), (1251.4, 276, -8), (1256, 270, -6), (1262, 268.5, -4))], .8, 'steel'); plate(p, [(1254, 268), (1267, 265), (1268, 269), (1258, 273.5)], -6, -4, 'steel', r=1.5, b=.5)
        b = [(672, 389), (705, 389), (706, 414), (671, 414)] if not r else [(1211, 388), (1247, 388), (1249, 412), (1210, 412)]; plate(p, b, -26, -4, 'panel2', r=2, b=1.2); c = ((704, 369, -10), (714, 379, -14), (730, 384, -20), (757, 385, -30)) if not r else ((1210, 379, -10), (1200, 385, -14), (1184, 390, -20), (1160, 391, -30)); tube([p.world(*x) for x in c], 1.9, 'rubber'); tube([p.world(x[0], x[1] + 3, x[2] - 3) for x in c], 1.4, 'rubber')


def hood():
    C = [(770, 425, 6), (660, 426.5, 7), (560, 428, 8), (547, 430, 8), (538, 435, 8.4), (531, 443, 9), (489, 496, 9), (446, 549, 9), (408, 595, 8.6), (374, 636, 8.2), (363, 652, 8.2), (357, 669, 8.6), (355, 690, 9), (355.5, 715, 8.6), (357, 742, 8), (360.5, 765, 7), (365.5, 784, 6), (372.5, 797, 5), (381, 804, 4.6), (392, 807, 4.4), (406, 807, 4.4), (417, 810.5, 4.4), (423, 819, 4.4), (427, 834, 4.4), (426.5, 852, 4.4), (423, 868, 4.4), (417, 880.5, 4.4), (409, 887.5, 4.4), (396, 890.5, 4.4), (360, 892, 4.4), (326, 893, 4.4)]
    import mathutils
    def smooth(c, n=4): return [mathutils.geometry.interpolate_bezier(c[i], c[i] + (c[i + 1] - c[max(0, i - 1)]) / 6, c[i + 1] - (c[min(len(c) - 1, i + 2)] - c[i]) / 6, c[i + 1], n + 1)[j] for i in range(len(c) - 1) for j in range(n)] + [c[-1]]
    c = smooth([Vector(x) for x in C]); N = len(c); d0 = 606.
    for r in (0, 1):
        vs, fs = [], []
        for i, a in enumerate(c):
            t = c[min(N - 1, i + 1)] - c[max(0, i - 1)]; t = Vector((t.x, t.y)).normalized(); n = Vector((t.y, -t.x))                                # n: outwards (left / up)
            back = 9 if a.y > 800 else 9 + (800 - a.y) * 1.2 if a.y > 720 else 105
            for o, z in ((1, -back), (1, -min(back * .8, 30)), (1, -5), (.82, -1.6), (.45, 0), (-.45, 0), (-.82, -1.6), (-1, -5), (-1, -min(back * .8, 30)), (-1, -back)):
                u, v = a.x + n.x * a.z * o, a.y + n.y * a.z * o; u = MIR(u) if r else u; q = P(u, v, d0); q = q + Vector((0, .0 if a.y > 470 else -z / 1000 * .22, z / 1000)); vs.append(q)
        m = 10; fs = [(i * m + k, (i + 1) * m + k, (i + 1) * m + k + 1, i * m + k + 1) for i in range(N - 1) for k in range(m - 1)] + [list(range(m)), [(N - 1) * m + k for k in range(m)]]; o = mesh('hoodlip', vs, fs, 'lip', None, 60); o.data.materials.append(M['inner'])
        for q in o.data.polygons:
            if sum(1 for w in q.vertices if w % m in (8, 9)) == 4 or (sum(1 for w in q.vertices if w % m in (7, 8)) == 4): q.material_index = 1
        X = MIR if r else (lambda u: u); f = [(772, 419.5, 604), (660, 420, 604), (560, 420.5, 604), (546, 423, 604), (535, 428.5, 604)]; b = [(772, 379, 860), (660, 394, 850), (612, 404, 840), (578, 412, 830), (556, 418, 820)]; vs = []
        for s in range(9): t = s / 8; vs += [P(X(u + (u2 - u) * t), v + (v2 - v) * t - math.sin(t * math.pi) * 2.5, e + (e2 - e) * t) for (u, v, e), (u2, v2, e2) in zip(f, b)]
        fs = [(s * 5 + k, s * 5 + k + 1, (s + 1) * 5 + k + 1, (s + 1) * 5 + k) for s in range(8) for k in range(4)]; mesh('hoodtop', vs, fs, 'hood', None, 60, solid=3)
    vs = [P(u, v, d) for u, v, d in ((768, 420, 610), (1144, 420, 610), (1144, 379, 860), (768, 379, 860), (768, 425, 625), (1144, 425, 625))]; mesh('hoodmid2', [P(u, v, d) for u, v, d in ((735, 383, 880), (1185, 383, 880), (1185, 475, 830), (735, 475, 830))], [(0, 1, 2, 3)], 'black'); mesh('hoodmid', [P(u, v, d) for u, v, d in ((768, 384.5, 862), (1150, 384.5, 862), (1150, 377, 905), (768, 377, 905))], [(0, 1, 2, 3)], 'hood', solid=2); w = 1024
    # back wall behind everything
    b = Pl(960, 640, 735); plate(b, [(548, 440), (566, 424), (1346, 424), (1364, 440), (1530, 668), (1530, 800), (1330, 802), (585, 802), (382, 800), (382, 668)], -6, 0, 'black', r=0, b=.5, name='mainpanel')
    for r in (0, 1):
        X = MIR if r else (lambda u: u); vs = [P(X(u), v, d) for u, v, d in ((376, 806, 640), (420, 812, 640), (426, 850, 640), (412, 886, 640), (326, 892, 600))]; mesh('olive', vs, [list(range(5))], 'olive'); vs = [P(X(u), v, d) for u, v, d in ((372, 700, 712), (560, 640, 733), (560, 930, 733), (440, 930, 680), (432, 850, 660), (410, 806, 660), (380, 795, 660))]; mesh('inside', vs, [tuple(range(7))], 'inner')


def world_box(x0, x1, y0, y1, z0, z1, mat, b=2, name='box'):
    """a box in the real world: x right, y forward, z up, metres from the pilot's eye"""
    vs = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]; fs = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; return mesh(name, vs, fs, mat, ROOT.inverted(), bev=b)


def side(u, v, x):
    """point of the picture that lies on the upright wall x metres to the side"""
    q = ray(u, v); return q * (x / q.x)


def tub():
    """the lower part: foot wells, knee panels, canopy rails"""
    I = ROOT.inverted(); world_box(-.345, .345, -.95, 1.22, -.84, -.80, 'floor'); [mesh('wellwall', [(s * .312, y, z) for y, z in ((.60, -.36), (1.22, -.69), (1.22, -.81), (.45, -.81))], [(0, 1, 2, 3)], 'wall', I) for s in (-1, 1)]; mesh('wellroof', [(-.312, .72, -.394), (.312, .72, -.394), (.312, 1.22, -.684), (-.312, 1.22, -.684)], [(0, 1, 2, 3)], 'inner', I); mesh('wellend', [(-.312, 1.22, -.68), (.312, 1.22, -.68), (.312, 1.22, -.81), (-.312, 1.22, -.81)], [(0, 1, 2, 3)], 'wall', I)
    for r in (0, 1):
        s = 1 if r else -1; X = MIR if r else (lambda u: u); world_box(*sorted((s * .275, s * .305)), 1.00, 1.215, -.80, -.788, 'dark', 2)
        for i in range(6): mesh('rivet', *lathe_mesh([(.004, 0), (.0034, .0014), (0, .002)], 14), 'steel', I @ Matrix.Translation((s * .29, 1.02 + i * .037, -.788)))
        vs, fs = [], []; n = 60; y, z = .669, -.393; xs = (.06, .08, .0802, .158, .1585, .176, .177); R = (.0098, .0098, .0106, .0106, .0116, .0116, .009)                                             # ribbed air pipe
        for i in range(n): a = math.tau * i / n; vs += [(s * x, y + q * math.cos(a) * (1 - (.07 if 1 < k < 4 and i % 5 < 2 else 0)), z + q * math.sin(a) * (1 - (.07 if 1 < k < 4 and i % 5 < 2 else 0))) for k, (x, q) in enumerate(zip(xs, R))]
        fs = [(i * 7 + k, i * 7 + k + 1, ((i + 1) % n) * 7 + k + 1, ((i + 1) % n) * 7 + k) for i in range(n) for k in range(6)] + [[i * 7 + 6 for i in range(n)]]; mesh('airpipe', vs, fs, 'tubegrey', I, 30)
        A = lambda pts, m, t=2.5, nme='knee': mesh(nme, [side(X(u), v, s * x) for u, v, x in pts], [list(range(len(pts)))], m, None, solid=t, bev=.6)
        A([(581, 905, .212), (586, 893, .214), (592.5, 878, .216), (594, 893, .220), (622.5, 1097, .228), (640, 1150, .236), (577.5, 1150, .212)], 'kneegrey'); A([(532.5, 1025, .222), (577.5, 908, .222), (580, 906, .222), (577.5, 1150, .222), (530, 1150, .222)], 'panel'); A([(545, 870, .225), (578, 838, .235), (589, 890, .225), (580, 906, .222), (548, 985, .225)], 'dark')
        A([(557.5, 1037, .186), (602.5, 1075, .180), (657.5, 1126, .176), (680, 1150, .174), (536, 1150, .186), (547, 1080, .186)], 'panel2'); tube([side(X(u), v, s * x) for u, v, x in ((604, 1078, .1805), (558, 1036, .1855), (553, 1042, .1865), (546, 1080, .1865), (540, 1126, .1865), (534, 1170, .1865))], 1.5, 'lightgrey', smooth=False); tube([side(X(u), v, s * x) for u, v, x in ((602.5, 1075, .179), (606, 1085, .1785), (604, 1105, .1785), (601, 1130, .1785), (598, 1170, .1785))], 1.1, 'lightgrey', smooth=False); tube([side(X(u), v, s * x) for u, v, x in ((592, 880, .2155), (586, 894, .2135), (581, 905, .2115), (578, 960, .2115), (577.5, 1055, .2115), (577, 1090, .2115))], .9, 'lightgrey', smooth=False)
        l = bpy.data.lights.new('well', 'AREA'); l.energy = 1.0; l.size = .10; l.color = (1, .96, .90); o = bpy.data.objects.new('well', l); coll(CUR[0]).objects.link(o); o.location = (s * .19, .76, -.43); o.rotation_euler = (math.radians(6), 0, 0)
        for u, v, x in ((590, 910, .2175), (589, 1059, .2175), (541, 1017, .222)): c = side(X(u), v, s * (x - .001)); q = Matrix.Translation(c) @ (I.to_3x3() @ Matrix.Rotation(-s * math.pi / 2, 3, 'Y')).to_4x4(); mesh('stud', *lathe_mesh([(.0042, -.001), (.0042, .0006), (.003, .0018), (0, .002)], 24), 'dark', q)
        # canopy rail: long pieces beside the pilot
        def bar(prof, mat, y0=-.95, y1=1.25, name='rail', bv=1.2): n = len(prof); vs = [(s * x, y, z) for y in (y0, y1) for x, z in prof]; mesh(name, vs, [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)] + [list(range(n)), list(range(n, 2 * n))], mat, I, bev=bv)
        bar([(.427, -.426), (.411, -.4235), (.411, -.46), (.427, -.47)], 'sill'); bar([(.411, -.4240), (.402, -.4235), (.402, -.46), (.411, -.46)], 'silldark'); bar([(.402, -.4275), (.386, -.433), (.386, -.47), (.402, -.47)], 'olive'); bar([(.386, -.426), (.379, -.4255), (.379, -.47), (.386, -.47)], 'rubber'); bar([(.3785, -.430), (.350, -.437), (.350, -.48), (.3785, -.48)], 'bezel', name='rail_in'); bar([(.350, -.442), (.346, -.443), (.346, -.49), (.350, -.49)], 'silldark', name='rail_edge'); bar([(.346, -.452), (.318, -.500), (.300, -.80), (.346, -.80)], 'inner', y0=.425, name='inwall'); bar([(.346, -.452), (.3445, -.49), (.3445, -.80), (.350, -.80)], 'inner', y1=.426, name='inwall')
        for i in range(14): mesh('railscrew', *lathe_mesh([(.0042, -.001), (.0042, .0003), (.003, .0006), (0, .0002)], 20), 'silldark', I @ Matrix.Translation((s * .419, .38 + i * .058, -.4247)) @ Matrix.Rotation(s * .15, 4, 'Y'))
    p = Pl(210, 1090, 560, pitch=30, yaw=12); plate(p, [(150, 1130), (204, 1044), (218, 1042), (226, 1063), (214, 1090), (186, 1160), (140, 1160)], -8, 0, 'lightgrey', r=3, b=1); plate(p, [(214, 1091), (263, 1095), (262, 1160), (175, 1160)], -30, 3, 'lightgrey', r=2, b=1); lathe(p, 204, 1072, [(6, 0), (6, 1.4), (4.4, 2.2), (0, 2.2)], 'dark', 28)


def build():
    materials()
    for n, f in (('MFD', lambda: (mfd(), mfd(True))), ('UFC', ufc), ('CPD', cpd), ('AIDEWS', aidews), ('Standby', standby), ('Lights', lights), ('Misc', misc), ('Engine', engine), ('Fuel', fuel), ('Gear', gear), ('HUD', hud), ('Indexers', indexers), ('Hood', hood), ('Tub', tub)): CUR[0] = n; f()
    sys.modules['cockpit'] = sys.modules[__name__]; import sides; sides.build()


def stage(sky, el=44, az=208, power=2.6, view=None):
    """sky, sun and the pilot's eye"""
    s = bpy.context.scene; w = bpy.data.worlds.new('sky'); s.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; e = N.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(os.path.abspath(sky)); e.interpolation = 'Cubic'; t = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(52 - (90 - az))); L.new(t.outputs['Generated'], mp.inputs[0]); L.new(mp.outputs[0], e.inputs[0]); hs = N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = .30; hs.inputs['Value'].default_value = .92; L.new(e.outputs[0], hs.inputs['Color']); lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; L.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); L.new(hs.outputs[0], mx.inputs[6]); L.new(e.outputs[0], mx.inputs[7]); L.new(mx.outputs[2], N['Background'].inputs[0]); N['Background'].inputs[1].default_value = 1.
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = power; l.angle = math.radians(2.5); l.color = (1, .95, .87); o = bpy.data.objects.new('sun', l); s.collection.objects.link(o); a, b = math.radians(el), math.radians(90 - az); d = Vector((math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a))); o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    c = bpy.data.cameras.new('eye'); c.sensor_width = 36; c.lens = F / W * 36; c.clip_start = .01; o = bpy.data.objects.new('eye', c); s.collection.objects.link(o); o.matrix_world = ROOT; s.camera = o; s.render.resolution_x, s.render.resolution_y = W, HH


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[1]); build(); stage(sys.argv[2]); bpy.ops.wm.save_as_mainfile(filepath=out); print('objects', len(bpy.data.objects))
