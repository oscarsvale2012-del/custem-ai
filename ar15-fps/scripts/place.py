"""Writes the ready-made Roblox place and the model with all scripts:
python place.py game_dir api.json      ->  Bodycam_Range.rbxlx, FPS_Guns.rbxmx
Everything stands on named blocks. The Server script puts the imported models on them when the game starts, so the place also works before the import (with plain blocks)."""
import os, sys, json, math
from xml.sax.saxutils import escape
BAY, HIGH = 13, 9.5
E = {}


def rot(ry):
    a = math.radians(ry); c, s = round(math.cos(a), 9) + 0., round(math.sin(a), 9) + 0.
    return [[c, 0, s], [0, 1, 0], [-s, 0, c]]


def mul(a, b): return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


class Out:
    def __init__(s): s.n = 0

    def item(s, cls, name, props='', kids=''):
        s.n += 1
        return f'<Item class="{cls}" referent="R{s.n}"><Properties><string name="Name">{escape(name)}</string>{props}</Properties>{kids}</Item>\n'


O = Out()
num = lambda v: f'{v:.6g}'
vec = lambda n, v: f'<Vector3 name="{n}"><X>{num(v[0])}</X><Y>{num(v[1])}</Y><Z>{num(v[2])}</Z></Vector3>'
tok = lambda n, enum, item: f'<token name="{n}">{E[enum][item]}</token>'
fl = lambda n, v: f'<float name="{n}">{num(v)}</float>'
bo = lambda n, v: f'<bool name="{n}">{"true" if v else "false"}</bool>'
col = lambda n, c: f'<Color3 name="{n}"><R>{c[0] / 255:.5f}</R><G>{c[1] / 255:.5f}</G><B>{c[2] / 255:.5f}</B></Color3>'


def cframe(p, r):
    return '<CoordinateFrame name="CFrame">' + ''.join(f'<{k}>{num(v)}</{k}>' for k, v in zip('X Y Z R00 R01 R02 R10 R11 R12 R20 R21 R22'.split(), [*p, *r[0], *r[1], *r[2]])) + '</CoordinateFrame>'


def part(name, center, size, material='Concrete', color=(160, 157, 148), at=(0, 0, 0), turn=0, extra='', kids='', shape='Block', r=None, clear=0, solid=True, query=True, cls='Part', shadow=True):
    """center: seen from the point `at`, which is turned by `turn` degrees around the upright axis"""
    R = rot(turn); p = [at[i] + sum(R[i][k] * center[k] for k in range(3)) for i in range(3)]
    if r: R = mul(R, r)
    return O.item(cls, name, bo('Anchored', True) + bo('CanCollide', solid) + bo('CanQuery', query) + bo('CastShadow', shadow) + cframe(p, R) + vec('size', size) + tok('Material', 'Material', material)
                  + f'<Color3uint8 name="Color3uint8">{0xFF000000 | color[0] << 16 | color[1] << 8 | color[2]}</Color3uint8>' + (tok('shape', 'PartType', shape) if cls == 'Part' else '') + fl('Transparency', clear)
                  + '<token name="TopSurface">0</token><token name="BottomSurface">0</token>' + extra, kids)


def span(x0, x1, y0, y1, z0, z1): return ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


STEEL, RUST, WOOD = ('Metal', (120, 124, 124)), ('CorrodedMetal', (120, 78, 56)), ('WoodPlanks', (124, 96, 66))
UPRIGHT = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]                       # a cylinder lies along x: stand it up
ALONG = [[0, 0, 1], [0, 1, 0], [-1, 0, 0]]
CON = ('Concrete', (160, 157, 148))
BLOCKS = {                                                         # the solid shape of every model of the kit: (box, look)
    'WindowWall_A': [(span(-6.4, -5.5, 0, HIGH, 0, -5.4), CON), (span(-6.4, -5.5, 0, 3.2, -5.4, -13), CON), (span(-6.4, -5.5, 7.6, HIGH, -5.4, -13), CON)],
    'Wall_A': [(span(5.5, 6.4, 0, HIGH, 0, -13), CON)],
    'DoorWall_A': [(span(5.5, 6.4, 0, HIGH, 0, -4.4), CON), (span(5.5, 6.4, 0, HIGH, -8.6, -13), CON), (span(5.5, 6.4, 7, HIGH, -4.4, -8.6), CON)],
    'DoorFrame': [(span(5.43, 6.47, 0, 7.16, -4.24, -4.4), RUST), (span(5.43, 6.47, 0, 7.16, -8.6, -8.76), RUST), (span(5.43, 6.47, 7, 7.16, -4.4, -8.6), RUST)],
    'WindowBars': [(span(-6.06, -5.92, 3.2, 7.6, -5.4 - 1.9 * i - .06, -5.4 - 1.9 * i + .06), RUST) for i in (1, 2, 3)] + [(span(-6.06, -5.92, 5.62, 5.72, -5.4, -13), RUST)],
    'Floor': [(span(-5.5, 5.5, -.6, 0, 0, -13), CON)],
    'Ceiling': [(span(-6.4, 6.4, HIGH, HIGH + .7, .36, -12.64), CON), (span(-5.5, 5.5, HIGH - .95, HIGH, .36, -.36), CON)],
    'Lamp': [(span(-.3, .3, HIGH - .66, HIGH - .4, -4.4, -8.4), STEEL)],
    'Pipes': [(((5.5 - x, HIGH - z, -6.5), (13, 2 * r, 2 * r)), STEEL) for z, r, x in ((1.32, .14, .32), (1.75, .09, .22), (1.25, .19, .82))],
    'EndWall': [(span(-5.5, -3, 0, HIGH, 0, -.9), CON), (span(3, 5.5, 0, HIGH, 0, -.9), CON), (span(-3, 3, 8, HIGH, 0, -.9), CON)],
    'Partition': [(span(a, b, 0, HIGH, 0, -.6), CON) for a, b in ((-5.5, -4.8), (4.8, 5.5), (-2.8, -2.1), (2.1, 2.8))] + [(span(-2.1, 2.1, 7, HIGH, 0, -.6), CON)] + [(span(a, b, c, d, 0, -.6), CON) for a, b in ((-4.8, -2.8), (2.8, 4.8)) for c, d in ((0, 3.2), (7.6, HIGH))],
    'Crate': [(span(-.775, .775, 0, 1.55, -.775, .775), WOOD)],
    'Barrel': [(((0, 1.36, 0), (2.72, 1.76, 1.76)), ('Metal', (60, 84, 92)))], 'BarrelRust': [(((0, 1.36, 0), (2.72, 1.76, 1.76)), RUST)],
    'Barrier': [(span(-.95, .95, 0, .5, 0, -8), CON), (span(-.40, .40, .5, 2.8, 0, -8), CON)],
    'Rubble1': [], 'Rubble2': [],
}
for k in ('WindowWall', 'Wall', 'DoorWall'):
    BLOCKS[k + '_B'] = BLOCKS[k + '_A']


def kit(name, at, turn=0, kids=''):
    """a model of the kit: the point it is built around, plus its solid blocks"""
    s = part('Spot', (0, 0, 0), (.4, .4, .4), at=at, turn=turn, clear=1, solid=False, query=False, shadow=False)
    for i, ((c, z), (m, k)) in enumerate(BLOCKS[name]):
        round_ = name.startswith('Barrel') or name == 'Pipes'
        s += part('Block', c, z, m, k, at, turn, shape='Cylinder' if round_ else 'Block', r=UPRIGHT if name.startswith('Barrel') else ALONG if name == 'Pipes' else None, kids=kids if i == 0 else '')
    return O.item('Model', name, '', s)


def light(brightness, reach, color=(214, 232, 236)):
    return O.item('SurfaceLight', 'Light', fl('Brightness', brightness) + fl('Range', reach) + fl('Angle', 130) + col('Color', color) + tok('Face', 'NormalId', 'Bottom') + bo('Shadows', True))


def pane(center, size, at=(0, 0, 0), turn=0): return part('BreakableGlass', center, size, 'SmoothPlastic', (196, 220, 214), at, turn, clear=.80, extra=fl('Reflectance', .12), shadow=False)
def door(at, turn): return part('WoodenDoor', (2.1, 3.5, 0), (4.2, 7, .22), 'WoodPlanks', (118, 88, 60), at, turn)
def dummy(at, turn): return part('TestDummy', (0, 2.5, 0), (2, 5, 1), 'Fabric', (92, 94, 70), at, turn)


def corridor():
    s = ''; doors = (2, 5)
    for i in range(8):
        z = -BAY * i; ab = 'AB'[i % 2]
        s += kit('WindowWall_' + ab, (0, 0, z)) + kit('WindowBars', (0, 0, z)) + kit(('DoorWall_' if i in doors else 'Wall_') + ab, (0, 0, z)) + kit('Floor', (0, 0, z)) + kit('Ceiling', (0, 0, z)) + kit('Pipes', (0, 0, z)) + kit('Rubble%d' % (1 + i % 2), (0, 0, z))
        if i in (1, 3, 4, 6):
            s += pane((-5.72, 5.4, -9.2), (.07, 4.4, 7.6), (0, 0, z))
        if i in (2, 5, 7):
            s += kit('Lamp', (0, 0, z), kids=light(.9, 17))
        if i in doors:                                              # a room behind the wall
            s += kit('DoorFrame', (0, 0, z)) + door((5.95, 0, z - 8.6), -90)
            s += kit('Floor', (11.9, 0, z)) + kit('Ceiling', (11.9, 0, z)) + kit('Wall_' + 'BA'[i % 2], (11.9, 0, z)) + kit('Wall_A', (6.0, 0, z - 5.5), -90) + kit('Wall_B', (19.0, 0, z - BAY + 5.5), 90) + kit('Lamp', (11.9, 0, z), kids=light(1.3, 16, (255, 226, 178)))
            s += kit('Crate', (15.6, 0, z - 2.2), 12) + kit('BarrelRust', (16.0, 0, z - 10.8)) + dummy((14.4, 0, z - 6.5), 90)
    s += kit('Wall_A', (-6.5, 0, -5.5), -90)                        # behind you
    s += kit('Partition', (0, 0, -52)) + door((-2.1, 0, -52.3), 0) + pane((-3.8, 5.4, -52.3), (2, 4.4, .07)) + pane((3.8, 5.4, -52.3), (2, 4.4, .07))
    s += kit('EndWall', (0, 0, -104))
    s += kit('Crate', (3.9, 0, -8.8), 8) + kit('Crate', (4.2, 1.55, -8.7), 31) + kit('Crate', (-4.2, 0, -47.6), -14) + kit('Barrel', (4.2, 0, -45.4)) + kit('BarrelRust', (-4.3, 0, -69.5)) + kit('Crate', (4.0, 0, -88.5), 22)
    s += dummy((-1.6, 0, -41), 180) + dummy((2.4, 0, -73), 172) + dummy((-2.2, 0, -96), 186)
    return O.item('Folder', 'Corridor', '', s)


def frame_glass(x, z, w, turn=0):                                   # a free-standing pane in a steel frame
    s = pane((0, 3.6, 0), (w, 5.6, .07), (x, 0, z), turn)
    for a in (-1, 1):
        s += part('Post', (a * (w / 2 + .1), 3.2, 0), (.2, 6.6, .2), *STEEL, (x, 0, z), turn)
    return s + part('Rail', (0, 6.5, 0), (w + .4, .2, .2), *STEEL, (x, 0, z), turn) + part('Rail', (0, .7, 0), (w, .2, .2), *STEEL, (x, 0, z), turn)


def yard():
    G, BR = ('Ground', (116, 104, 84)), ('Brick', (132, 100, 84))
    s = part('Ground', (0, -1.31, -90), (420, 2, 520), *G)          # the corridor stands a little higher
    s += part('Slab', (0, -.5, -150), (96, 1, 90), 'Concrete', (138, 136, 128)) + part('Path', (-14, -.36, -52), (12, .3, 118), 'Pebble', (128, 122, 110))
    s += part('Wall', (-46, 5, -60), (1.4, 14, 280), *CON) + part('Wall', (48.7, 5, -140), (1.4, 14, 120), *CON) + part('Wall', (0, 5, -200), (96, 14, 1.4), *CON)
    s += part('House', (-78, 13, -40), (40, 30, 70), *BR) + part('House', (-74, 10, -140), (34, 24, 60), *CON) + part('House', (30, 14, -236), (90, 32, 40), *BR) + part('House', (80, 12, -120), (36, 28, 80), *CON)
    for x, z, t in ((-14, -128, 90), (12, -140, 84), (-22, -158, 100), (20, -172, 90)):
        s += kit('Barrier', (x, 0, z), t)
    s += frame_glass(-6, -122, 6) + frame_glass(4, -134, 5, 8) + frame_glass(15, -121, 6, -15)
    s += dummy((-6, 0, -132), 180) + dummy((8, 0, -152), 176) + dummy((-18, 0, -166), 190) + dummy((22, 0, -146), 165)
    s += door((-1.1, 0, -146), 0) + part('Post', (-1.35, 3.6, -146), (.4, 7.2, .5), *WOOD) + part('Post', (3.35, 3.6, -146), (.4, 7.2, .5), *WOOD) + part('Rail', (1, 7.3, -146), (5.1, .4, .5), *WOOD)
    for x, z, t in ((-24, -136, 10), (-22.4, -135.6, 40), (27, -160, 0), (8, -113, 25)):
        s += kit('Crate', (x, 0, z), t)
    for x, z, n in ((29, -159, 'Barrel'), (30.6, -161, 'BarrelRust'), (-9, -114, 'Barrel'), (-26, -170, 'BarrelRust')):
        s += kit(n, (x, 0, z))
    return O.item('Folder', 'Yard', '', s)


def scripts(src):
    rd = lambda f: open(os.path.join(src, f)).read()
    code = lambda t: '<ProtectedString name="Source">' + escape(t) + '</ProtectedString>'
    mod = lambda f: O.item('ModuleScript', os.path.basename(f)[:-4], code(rd(f)))
    run = lambda f, ctx: O.item('Script', f, bo('Disabled', False) + tok('RunContext', 'RunContext', ctx) + code(rd(f + '.lua')))
    s = run('Client', 'Client') + run('Server', 'Server') + ''.join(mod(f) for f in sorted(os.listdir(src)) if f.endswith('.lua') and f not in ('Client.lua', 'Server.lua'))
    s += O.item('RemoteEvent', 'Fire') + O.item('RemoteEvent', 'Effects') + O.item('BindableEvent', 'Shot')
    guns = ''.join(O.item('Folder', g, '', mod(f'Weapons/{g}/Rig.lua') + O.item('Folder', 'Clips', '', ''.join(mod(f'Weapons/{g}/Clips/{c}') for c in sorted(os.listdir(os.path.join(src, 'Weapons', g, 'Clips')))))) for g in sorted(os.listdir(os.path.join(src, 'Weapons'))))
    return O.item('Folder', 'FPS_Guns', '', s + O.item('Folder', 'Weapons', '', guns))


def main():
    out = sys.argv[1]; E.update(json.load(open(sys.argv[2]))['enums']); src = os.path.join(out, 'src')
    wrap = lambda b: '<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" version="4">\n' + b + '</roblox>\n'
    open(os.path.join(out, 'FPS_Guns.rbxmx'), 'w').write(wrap(scripts(src)))
    O.n = 0
    spawn = part('Start', (0, .5, -3.5), (4, 1, 4), clear=1, solid=False, query=False, cls='SpawnLocation', shadow=False, extra='<int name="Duration">0</int>' + bo('Neutral', True))
    b = O.item('Workspace', 'Workspace', bo('StreamingEnabled', False) + fl('Gravity', 196.2) + fl('FallenPartsDestroyHeight', -200), O.item('Folder', 'Bodycam_Range', '', corridor() + yard() + spawn))
    b += O.item('Lighting', 'Lighting', col('Ambient', (44, 48, 50)) + col('OutdoorAmbient', (112, 121, 128)) + fl('Brightness', 3.4) + fl('EnvironmentDiffuseScale', 1) + fl('EnvironmentSpecularScale', 1) + fl('ExposureCompensation', .12) + bo('GlobalShadows', True) + fl('ShadowSoftness', .12)
                + tok('LightingStyle', 'LightingStyle', 'Realistic') + bo('PrioritizeLightingQuality', True) + '<token name="Technology">4</token><string name="TimeOfDay">08:40:00</string>' + fl('GeographicLatitude', 40))
    b += O.item('ReplicatedStorage', 'ReplicatedStorage', '', scripts(src))
    b += O.item('StarterPlayer', 'StarterPlayer', tok('CameraMode', 'CameraMode', 'LockFirstPerson') + fl('CharacterWalkSpeed', 15), O.item('StarterPlayerScripts', 'StarterPlayerScripts') + O.item('StarterCharacterScripts', 'StarterCharacterScripts'))
    b += O.item('SoundService', 'SoundService') + O.item('ServerScriptService', 'ServerScriptService') + O.item('ServerStorage', 'ServerStorage') + O.item('StarterGui', 'StarterGui') + O.item('Players', 'Players', bo('CharacterAutoLoads', True))
    open(os.path.join(out, 'Bodycam_Range.rbxlx'), 'w').write(wrap(b))
    print('place', O.n, 'things,', os.path.getsize(os.path.join(out, 'Bodycam_Range.rbxlx')) // 1024, 'KB; scripts', os.path.getsize(os.path.join(out, 'FPS_Guns.rbxmx')) // 1024, 'KB')


if __name__ == '__main__':
    main()
