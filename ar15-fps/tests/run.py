"""Runs the Roblox scripts against a small stand-in for the Roblox API and compares part positions with Blender's.
This finds script errors and wrong maths; it is not a replacement for trying it in Roblox Studio.   python run.py"""
import os, sys, numpy as np
from scipy.spatial.transform import Rotation as Ro
from lupa.lua54 import LuaRuntime
H = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(H, '../roblox/src')
sys.path.insert(0, os.path.join(H, '../scripts'))
L = LuaRuntime(unpack_returned_tuples=True)
L.execute(open(os.path.join(H, 'fake_roblox.lua')).read())
g = L.globals()
rd = lambda p: open(os.path.join(SRC, p)).read()
mods = {n: rd(n + '.lua') for n in ('Settings', 'Sampler', 'Rig')}
for n, s in mods.items():
    g.addModule(n, s, False)
for f in sorted(os.listdir(os.path.join(SRC, 'Clips'))):
    g.addModule(f[:-4], rd('Clips/' + f), True)
g.buildModel()
g.runClient(rd('Client.lua'))

import anim, export_game as ex
lib = anim.library()
want = {n: anim.solve(lib[n]) for n in ('Equip', 'Idle', 'Reload', 'AimIdle')}
bad = 0


def ok(what, cond, note=''):
    global bad
    bad += not cond
    print('PASS' if cond else 'FAIL', what, note)


def part(name):
    r = [*g.partPose(name).values()]
    return np.array(r[:3]), np.array(r[3:]).reshape(3, 3)


def expect(clip, t, name, bone):
    """same part from Blender's matrices, relative to the camera base"""
    m = want[clip]; i = int(round(t * anim.FPS))
    x = ex.to_roblox(m[bone][i:i + 1])[0]
    c = [*g.Rig.Parts[name].center.values()]
    return x[:3, :3] @ c + x[:3, 3], x[:3, :3]


def base():
    r = [*g.basePose().values()]
    return np.array(r[:3]), np.array(r[3:]).reshape(3, 3)


def compare(clip, t, names, tol=.004):
    b0, B = base(); w = 0
    for n, b in names:
        p, R = part(n); q, Q = expect(clip, t, n, b)
        w = max(w, np.abs(B.T @ (p - b0) - q).max(), np.abs(B.T @ R - Q).max())
    ok(f'{clip} at {t:.2f}s matches Blender', w < tol, f'largest difference {w:.5f} studs')


P = [('AR15_Receiver', 'Gun'), ('AR15_Magazine', 'Mag'), ('AR15_Foregrip', 'Foregrip'), ('AR15_Bolt', 'Bolt'), ('Left Arm', 'Left Arm'), ('Right Arm', 'Right Arm')]
dt = 1 / 60
run = lambda s, dt=dt: [g.frame(dt) for _ in range(int(round(s / dt)))]
t = 0
for stop in (.5, 1.0, 1.5, 2.0):
    run(stop - t); t = stop; compare('Equip', t, P)
run(1.0)
cam0 = [*g.cameraPose().values()]
run(8)
ok('camera shake does not add up', np.abs(np.array([*g.cameraPose().values()]) - cam0).max() < .05)
# reload after one shot
g.press('MouseButton1'); run(.02); g.release('MouseButton1'); ok('one shot fired', g.shots == 1, f'{g.shots}')
run(.5); g.press('R'); t = 0
for stop in (.5, .8, 1.2, 1.7, 2.0, 2.5):
    run(stop - t); t = stop; compare('Reload', t, P, .006)
run(1.2)
# aim: the dot must be on the line of the gun, whatever the eye does
g.press('MouseButton2'); run(1.2)
d = [*g.dotState().values()]
ok('aiming: dot visible and centred in the glass', d[0] and abs(d[1] - .5) < .06 and abs(d[2] - .5) < .22, str([round(float(x), 3) for x in d]))
ok('aiming: field of view and blur', abs(g.fov() - 34) < .2 and abs(g.blur() - .4) < .01, f'{g.fov():.1f} deg, blur {g.blur():.2f}')
n = g.shots; g.press('MouseButton1'); run(.8); g.release('MouseButton1'); ok('automatic fire at 750 rounds per minute', 9 <= g.shots - n <= 11, f'{g.shots - n} rounds in 0.8 s')
ok('bullets fly to the red dot', (g.aimedShots or 0) >= 8 and g.dirError < 1e-4, f'{g.aimedShots} aimed rounds, error {g.dirError:.1e}')
g.release('MouseButton2'); run(.8); ok('aim released', abs(g.fov() - 54) < .3, f'{g.fov():.1f}')
g.press('MouseButton1'); run(3); g.release('MouseButton1'); run(4); ok('empty magazine reloads by itself', g.shots > 30, f'{g.shots} shots')
for sp, key in ((8, 'LeftControl'), (15, None), (24, 'LeftShift')):
    if key: g.press(key)
    g.setSpeed(sp); run(1.5); ok(f'moving at {sp}', g.walkSpeed() == sp, f'{g.walkSpeed()}')
    if key: g.release(key)
g.setSpeed(0); g.turn(3.0); run(.4); g.turn(0); run(.5)
for h in (1 / 240, 1 / 30, .25):
    run(1.5, h)
ok('steady at 240, 30 and 4 frames per second', np.isfinite(part('AR15_Receiver')[0]).all())
g.press('One'); run(.2); ok('rifle put away', not g.shown()); g.press('One'); run(.2); ok('rifle pulled out again', g.shown())
g.kill(); run(.2); ok('hidden after death', not g.shown())
print('all good' if not bad else f'{bad} FAILED'); sys.exit(bad > 0)
