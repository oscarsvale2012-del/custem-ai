"""Plays the guns in the real place inside the stand-in for Roblox (fake_roblox.lua) and compares every part with Blender's.
This finds script errors and wrong maths; it is not a replacement for trying it in Roblox Studio.
python run.py AR15 | python run.py Deagle | python run.py both"""
import os, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__))
WHICH = sys.argv[1] if len(sys.argv) > 1 else 'both'
if WHICH == 'Deagle':
    os.environ['GUN'] = 'deagle'
sys.path[:0] = [H, os.path.join(H, '../scripts')]
import game as world
L, g, S, folder, client = world.world(turned=0 if WHICH == 'AR15' else 180)          # one run with the 3D file imported straight, the other turned around
S.StartWith = WHICH if WHICH != 'both' else 'AR15'
Rigs = {w: g.require(folder.Weapons[w].Rig) for w in ('AR15', 'Deagle')}
client()
K = S.GunScale                                        # the gun stands in the world in its real size, the animations are bigger numbers
bad = 0
now = [0.0]


def ok(what, cond, note=''):
    global bad
    bad += not cond
    print('PASS' if cond else 'FAIL', what, note)


def run(s, dt=1 / 60, watch=None):
    out = []
    for _ in range(int(round(s / dt))):
        g.frame(dt); now[0] += dt
        if watch:
            out.append(watch())
    return np.array(out)


def pose(name):
    r = [*g.partPose(name).values()]
    turned = WHICH != 'AR15' and name in Rigs[WHICH if WHICH != 'both' else 'Deagle'].Parts          # the mesh came in the wrong way round, so the part is turned back
    return np.array(r[:3]), np.array(r[3:]).reshape(3, 3) @ (np.diag([-1, 1, -1]) if turned else np.eye(3))


def base():
    r = [*g.basePose().values()]
    return np.array(r[:3]), np.array(r[3:]).reshape(3, 3)


def tap(key):
    g.press(key); run(1 / 60); g.release(key)


def one_gun():
    import rig
    import export_game as ex
    anim = rig.anim; cfg = S.Weapons[WHICH]
    lib = anim.library(); want = {n: anim.solve(k) for n, k in lib.items()}
    R4 = lambda m: ex.to_roblox(m[None])[0]
    parts = [(n, i.bone) for n, i in Rigs[WHICH].Parts.items()]
    centre = {n: np.array([*Rigs[WHICH].Parts[n].center.values()]) for n, _ in parts}

    def diff(mats, only=None):
        """largest difference in studs between what is on screen and the given matrices (bone -> 4x4)"""
        b0, B = base(); w = 0
        for n, b in parts:
            x = mats[b]; p, R = pose(n)
            w = max(w, np.abs(B.T @ (p - b0) / K - x[:3, :3] @ centre[n] - x[:3, 3]).max(), np.abs(B.T @ R - x[:3, :3]).max())
        return w

    def at(clip, t):
        k = min(int(round(t * anim.FPS)), lib[clip].n - 1)
        return {b: R4(m[k]) for b, m in want[clip].items()}

    def follow(clip, times, tol=.006):
        t = 0; w = 0
        for stop in times:
            run(stop - t); t = stop; w = max(w, diff(at(clip, t)))
        ok(f'{clip}: every part where Blender has it', w < tol, f'largest difference {w:.5f} studs at {len(times)} moments')
    S.SwayAmount = S.JiggleAmount = 0
    follow('Equip', [.2, .4, .6, .8, 1.0, 1.2, 1.5, 2.0])
    run(1.0)
    cam0 = np.array([*g.cameraPose().values()]); run(8)
    ok('camera shake does not add up', np.abs(np.array([*g.cameraPose().values()]) - cam0).max() < .05)

    # one round from the hip: the kick from Blender, on top of the idle that happens to be playing
    cfg.RecoilVariation = 0; keep = cfg.ViewReturn; cfg.ViewReturn = 1
    p0 = None

    def expected(fire, loop, t, clock):
        f, i = at(fire, t), {b: R4(m[0]) for b, m in want[fire].items()}
        q = (clock % lib[loop].dur) * anim.FPS
        a = at(loop, q / anim.FPS)
        out = {}
        for b in a:
            if b in ('Gun', 'Left Arm', 'Right Arm'):
                out[b] = f[b] @ np.linalg.inv(i[b]) @ a[b]
        for b in anim.MOVING:                                   # slide, hammer and so on ride on the kicked gun
            r = np.linalg.inv(f['Gun']) @ f[b]; s = np.linalg.inv(a['Gun']) @ a[b]
            out[b] = out['Gun'] @ (r if np.abs(r - np.eye(4)).sum() > np.abs(s - np.eye(4)).sum() else s)
        return out
    g.press('MouseButton1'); w = 0; up = []
    p0 = g.pitch()
    for n in range(1, int(anim.FIRE * 60) - 1):
        run(1 / 60); up.append(g.pitch() - p0)
        w = max(w, diff(expected('Fire', 'Idle', n / 60, now[0])))
        g.release('MouseButton1')
    ok('hip shot: kick, slide and hands match Blender on every frame', w < .012, f'largest difference {w:.5f} studs')
    ok('one shot fired, one case ejected, flash and smoke', g.shots == 1 and g.cases == 1 and g.emitted > 3, f'{g.shots} shot, {g.cases} case, {g.emitted} particles')
    run(4)
    e = anim.view_climb(np.arange(1, len(up) + 1) / 60, cfg.ViewKick)[:, 3]
    ok('the aim climbs and comes back', abs(max(up) - e.max()) < .12 * e.max() and abs(g.pitch() - p0) < .02, f'up {max(up):.2f} deg (Blender {e.max():.2f}), rest {g.pitch() - p0:+.3f}')
    # reload with rounds left
    tap('R'); t = 1 / 60; w = 0
    for stop in np.arange(.2, lib['Reload'].dur - .15, .2):
        run(stop - t); t = stop
        if stop > .15:
            w = max(w, diff(at('Reload', t)))
    ok('Reload: every part where Blender has it', w < .02, f'largest difference {w:.5f} studs')
    run(1.0)
    # aiming
    g.press('MouseButton2'); run(1.6)
    ok('aiming: field of view', abs(g.fov() - cfg.AimFov) < .2, f'{g.fov():.1f} deg, blur {g.blur():.2f}')
    if WHICH == 'AR15':
        d = [*g.dotState().values()]
        ok('aiming: dot visible and centred in the glass', d[0] and abs(d[1] - .5) < .06 and abs(d[2] - .5) < .22, str([round(float(x), 3) for x in d]))
    n = g.shots; tap('MouseButton1')
    d = np.array([*g.lastDir.values()]); look = base()[1] @ [0, 0, -1]
    ok('aimed round flies where the sights point', g.shots == n + 1 and np.degrees(np.arccos(min(1, d @ look))) < .6, f'{np.degrees(np.arccos(min(1, d @ look))):.2f} deg from the middle of the screen')
    run(2)
    # pulling the mouse down against the climb must not leave the aim too low
    p0 = g.pitch(); tap('MouseButton1'); run(.1); g.tilt(-np.radians(.5 * cfg.ViewKick) / .1); run(.1); g.tilt(0); run(4)
    ok('pulling down against the recoil does not overshoot', abs(g.pitch() - p0) < .12 * cfg.ViewKick, f'{g.pitch() - p0:+.3f} deg')
    g.release('MouseButton2'); run(1)
    cfg.ViewReturn = keep; cfg.RecoilVariation = .14
    # rapid fire looks smooth: at 240 frames a second no jump between frames, and the kick builds up instead of restarting
    for _ in range(3):
        tap('R'); run(3.2)
    gunpart = {'AR15': 'AR15_Receiver', 'Deagle': 'DE_Frame'}[WHICH]          # always the same part, whatever order the table comes in

    def ang():
        R = base()[1].T @ pose(gunpart)[1]
        return np.degrees(np.arctan2(-R[1, 2], R[2, 2]))
    y0 = run(.2, 1 / 240, ang).mean(); n = g.shots
    if cfg.Automatic:
        g.press('MouseButton1'); a = run(.8, 1 / 240, ang); g.release('MouseButton1')
        ok('automatic fire at 750 rounds per minute', 10 <= g.shots - n <= 11, f'{g.shots - n} rounds in 0.8 s')
    else:
        a = []
        for _ in range(3):
            g.press('MouseButton1'); a.append(run(.3, 1 / 240, ang)); g.release('MouseButton1')
        a = np.concatenate(a); ok('one round per click', g.shots - n == 3, f'{g.shots - n} rounds')
    b = run(1.6, 1 / 240, ang); a = np.r_[a, b] - y0
    st = np.abs(np.diff(a)); lim = 1.3 * a.max() / 5
    ok('rapid fire is smooth', st.max() < lim and abs(a[-1]) < .8, f'muzzle rises {a.max():.1f} deg, biggest step in 1/240 s {st.max():.2f} deg, ends {a[-1]:+.2f}')
    # empty magazine
    for _ in range(200):
        if g.shots - n >= cfg.MagazineSize:
            break
        g.press('MouseButton1'); run(.05); g.release('MouseButton1'); run(.02)
    run(.3 if WHICH == 'AR15' else .9)
    ok('magazine holds the right number', g.shots - n == cfg.MagazineSize, f'{g.shots - n} rounds')
    slide = [n_ for n_, b in parts if b == 'Bolt'][0]
    rel = lambda A, B: A[1].T @ (B[0] - A[0]) / K
    o = {b: x for b, x in at('ReloadEmpty', 0).items()}
    e = np.linalg.inv(o['Gun']) @ np.r_[o['Bolt'][:3, :3] @ centre[slide] + o['Bolt'][:3, 3], 1]
    r = rel(pose(gunpart), pose(slide)) + centre[gunpart]
    ok('locked open after the last round', np.abs(r - e[:3]).max() < .003, f'{abs(r[2] - centre[slide][2]) * 104:.0f} mm back')
    n = g.shots; tap('MouseButton1'); t = 1 / 60; w = 0
    for stop in np.arange(.35, lib['ReloadEmpty'].dur - .15, .15):                  # the first moments belong to the hand-over: the hands flow out of the last shot
        run(stop - t); t = stop; w = max(w, diff(at('ReloadEmpty', t)))
    ok('ReloadEmpty: every part where Blender has it', w < .02 and g.shots == n, f'largest difference {w:.5f} studs')
    run(1)
    S.SwayAmount = S.JiggleAmount = 1
    flow(gunpart); character(anim); effects(); jiggle(gunpart, anim)
    if WHICH == 'AR15':
        suppressor(at, diff, lib)


def flow(gunpart):
    """wild clicking on the aim key, starting and stopping: speed never jumps, only the hands push it. And a wall in front of the muzzle"""
    h = 1 / 240; S.SwayAmount = S.JiggleAmount = 0
    def where():
        b0, B = base(); return B.T @ (pose(gunpart)[0] - b0) / K
    a = []
    for hold, rest in ((.08, .10), (.17, .06), (.30, .12), (.05, .05), (.5, .5)):
        g.press('MouseButton2'); a.append(run(hold, h, where)); g.release('MouseButton2'); a.append(run(rest, h, where))
    g.setSpeed(15); a.append(run(.5, h, where)); g.press('LeftShift'); g.setSpeed(24); a.append(run(.4, h, where)); g.press('MouseButton2'); a.append(run(.4, h, where)); g.release('MouseButton2'); g.release('LeftShift'); g.setSpeed(0); a.append(run(1, h, where))
    a = np.concatenate(a); v = np.diff(a, axis=0) / h; st = np.abs(np.diff(v, axis=0)).max()
    ok('changing your mind all the time: no jump, no kink', np.abs(v).max() < 18 and st < 2.5, f'fastest {np.abs(v).max():.1f} studs/s, biggest change of speed in 1/240 s {st:.2f}')
    away = lambda: np.linalg.norm(np.array([*g.partPose('Muzzle').values()][:3]) - base()[0]); at = base()[0].copy(); far = away()
    ok('the gun is as long as a real one', .6 < far < 4.2, f'the muzzle is {far:.2f} studs from the eye')
    if WHICH == 'AR15':
        g.stand(at[0], at[1], -4, 0, 0); g.lookAt(-20, at[1], -3); g.stand(-3.9, at[1], -3, np.pi / 2, 0); run(1.5); m = np.array([*g.partPose('Muzzle').values()][:3])
        ok('close to a wall the muzzle stays out of it', m[0] > -5.5 and abs(g.pitch()) < .5, f'wall at -5.50, muzzle at {m[0]:.2f}, height {m[1] - at[1]:+.2f}')
    g.stand(*map(float, at), 0, 0); run(1.5); S.SwayAmount = S.JiggleAmount = 1


def character(anim):
    """what makes the two guns feel different: the rifle shoves and is quiet again, the pistol flips up and comes back slowly"""
    t = np.arange(0, 1, 1 / 240); d, _ = anim.shot_delta(t, False); up, back = d[:, 3], -d[:, 1]; top = up.argmax()
    calm = t[np.nonzero(up > .2 * up.max())[0][-1]]; good = up.max() < 5 and calm < .22 if WHICH == 'AR15' else up.max() > 17 and calm > .25
    ok('recoil: ' + ('a shove, quiet again before you notice' if WHICH == 'AR15' else 'the muzzle flips up and takes its time to come down'), good and .02 < back.max() < .06, f'{back.max() * 1000:.0f} mm back, {up.max():.1f} deg up after {t[top] * 1000:.0f} ms, down again after {calm * 1000:.0f} ms')


def effects(Effect='Effect', Muzzle='Muzzle'):
    """two frames of fire, two of dying gas, different every time, at the muzzle, turned to the eye, then smoke from the barrel"""
    fl = lambda: [[*q.values()] for q in g.flames().values()]
    E = Rigs[WHICH][Effect]; tiles = []; sizes = []; n0 = g.emitted
    run(1.5); idle = g.emitted - n0
    for i in range(4):
        g.press('MouseButton1'); seen = []
        for k in range(8):
            run(1 / 60); f = fl(); seen.append(bool(f)); 
            if k == 0:
                g.release('MouseButton1')
                m = np.array([*g.partPose(Muzzle).values()][:3]); eye = np.array([*g.cameraPose().values()][:3])
                far = max(np.linalg.norm(np.array(q[:3]) - m) / q[6] for q in f)
                star = np.array(f[0][3:6]) @ (eye - m) / np.linalg.norm(eye - m)
                tiles.append(f[0][7]); sizes.append(f[0][6]); lit = g.muzzleLight(); count = len(f)
        run(.5)
    ok('flames: four frames long, at the muzzle, facing the eye', seen == [True] * 4 + [False] * 4 and far < .6 and star > .99 and count == 1 + len(E.jets), f'{sum(seen)} frames, {count} pictures, light {lit:.1f}')
    ok('no two flames alike', len(set(tiles)) > 1 and len({round(x, 7) for x in sizes}) == 4, f'pictures {[int(t) for t in tiles]}, sizes {[round(x, 2) for x in sizes]}')
    ok('light is out again, nothing smokes for ever', g.muzzleLight() == 0 and idle == 0 and (run(2) is not None) and (lambda a: (run(1), g.emitted - a)[1])(g.emitted) == 0)
    ok('pictures are loaded before the first shot', g.preloaded == sum(n.startswith('Pic_') for n in world.meshes(world.GAME + '/FPS_Models.glb')) > 0, f'{g.preloaded} pictures')


def suppressor(at, diff, lib):
    """off and on again: the part, the muzzle, the flash and the sound"""
    S.SwayAmount = S.JiggleAmount = 0; vis = lambda: g.partClear('AR15_Suppressor') == 0
    sound = lambda: (g.press('MouseButton1'), run(1 / 60), g.release('MouseButton1'), [q for q in ([*x.values()] for x in g.sounds.values()) if '136180792124884' in str(q[1])][-1], run(.5))[3]
    run(2); a = sound(); before = vis()
    for clip, change in (('SuppressorOff', 1.98), ('SuppressorOn', .32)):
        tap('T'); t = 1 / 60; w = 0; n = g.shots; seen = []
        g.press('MouseButton1')
        for stop in np.arange(.2, lib[clip].dur - .15, .15):
            run(stop - t); t = stop; w = max(w, diff(at(clip, t))); seen.append((t, vis()))
        g.release('MouseButton1')
        ok(f'{clip}: every part where Blender has it, no shots meanwhile', w < .02 and g.shots == n, f'largest difference {w:.5f} studs')
        ok('  it disappears and appears out of sight', all(v == ((q < change) == (clip == 'SuppressorOff')) for q, v in seen if abs(q - change) > .05), f'at {change} s')
        run(1.2)
        if clip == 'SuppressorOff':
            b = sound(); g.press('MouseButton2'); run(1.5); g.release('MouseButton2'); run(1); S.SwayAmount = S.JiggleAmount = 1; effects('BareEffect', 'MuzzleBare'); S.SwayAmount = S.JiggleAmount = 0; run(1)
    c = sound()
    ok('with the suppressor quiet, without it loud', before and vis() and a[2] == c[2] and b[2] > 2 * a[2], f'volume {a[2]} / {b[2]}, sounds {a[1]} / {b[1]}')


def jiggle(gunpart, anim):
    """the live weight: start, stop, jump, land"""
    def off():
        b0, B = base(); p, R = pose(gunpart); return np.r_[B.T @ (p - b0) / K, np.degrees(np.arctan2(-(B.T @ R)[1, 2], (B.T @ R)[2, 2]))]
    # the same movements with the jiggle off, so that only the weight remains
    def take(j, h, what):
        S.JiggleAmount = j; run(3); run(-now[0] % 8)                 # every take starts at the same moment of the idle
        return what(h)

    def land(h):
        g.air(True, 45); a = run(.25, h, off); g.air(True, -45); b = run(.25, h, off); g.air(False, 0); return np.concatenate([a, b, run(1.6, h, off)])
    top = {}
    for h in (1 / 240, 1 / 60, 1 / 30):
        d = take(1, h, land) - take(0, h, land); top[round(1 / h)] = d[:, 1].min(); last = np.abs(d[-1, :3]).max(); st = np.abs(np.diff(d[:, 1])).max() if h < 1 / 200 else st
    v = np.array([*top.values()]); ok('landing pushes the gun down and it swings back', -.65 < v.min() and v.max() < -.2 and last < .01 and st < .04, f'{v.min():.3f} studs, rest {last:.4f}, biggest step in 1/240 s {st:.4f}')
    ok('  the same at 240, 60 and 30 frames per second', v.min() / v.max() < 1.25, str({k: round(float(x), 3) for k, x in top.items()}))
    def go(h):
        g.setSpeed(15); a = run(.6, h, off); g.setSpeed(0); return np.concatenate([a, run(2.5, h, off)])
    d = (take(1, 1 / 240, go) - take(0, 1 / 240, go))[:, 2]; k = int(.6 * 240)
    ok('starting to run holds the gun back, stopping throws it forward', .03 < d[:k].max() < .4 and -.4 < d[k:].min() < -.03 and abs(d[-1]) < .01 and np.abs(np.diff(d)).max() < .02, f'{d[:k].max():.3f} back, {-d[k:].min():.3f} forward, rest {d[-1]:+.4f} studs')
    # raising the sights in the middle of a strafe: nothing jumps
    S.JiggleAmount = 1; g.setSpeed(15); run(.15, 1 / 240); g.press('MouseButton2'); a = run(.7, 1 / 240, off); g.release('MouseButton2'); g.setSpeed(0); run(1.5)
    ok('aiming while running does not make it jump', np.abs(np.diff(a[:, :3], axis=0)).max() < .06, f'biggest step in 1/240 s {np.abs(np.diff(a[:, :3], axis=0)).max():.3f} studs')


def both():
    run(3)
    for sp, key in ((8, 'LeftControl'), (15, None), (24, 'LeftShift')):
        if key: g.press(key)
        g.setSpeed(sp); run(1.5); ok(f'moving at {sp}', g.walkSpeed() == sp, f'{g.walkSpeed()}')
        n = g.shots
        g.press('MouseButton1'); run(.3); g.release('MouseButton1')
        ok('  and shooting while moving', g.shots > n, f'{g.shots - n} rounds')
        if key: g.release(key)
    g.setSpeed(0); g.turn(3.0); run(.4); g.turn(0); run(.5)
    g.press('Two'); run(.10); ok('old gun is still being lowered', g.shown()); run(2.8)
    n = g.shots; tap('MouseButton1'); ok('key 2: the Deagle is in your hands', g.shots == n + 1 and g.lastGun == 'Deagle', g.lastGun)
    run(1)
    peak = {}
    for h in (1 / 240, 1 / 60, 1 / 30):
        p0 = g.pitch(); g.press('MouseButton1'); a = run(1.0, h, g.pitch); g.release('MouseButton1'); peak[round(1 / h)] = a.max() - p0; run(3, h)
    S.Weapons.Deagle.RecoilVariation = 0
    v = np.array([*peak.values()]); ok('recoil is the same at 240, 60 and 30 frames per second', v.max() / v.min() < 1.4, str({k: round(float(x), 2) for k, x in peak.items()}) + ' deg, random part included')
    run(1.5, .25); ok('steady at 4 frames per second', np.isfinite(pose('DE_Slide')[0]).all())
    g.press('Two'); run(.5); ok('same key again: hands empty', not g.shown())
    n = g.shots; tap('MouseButton1'); ok('no gun, no shot', g.shots == n)
    g.press('One'); run(.1); g.press('Two'); g.press('One'); run(3.3); ok('key 1: the rifle again, even after wild key presses', g.shown())
    n = g.shots; tap('MouseButton1'); ok('it fires', g.shots == n + 1 and g.lastGun == 'AR15', g.lastGun)
    g.kill(); run(.2); ok('hidden after death', not g.shown())


(both if WHICH == 'both' else one_gun)()
print(WHICH, 'all good' if not bad else f'{bad} FAILED'); sys.exit(bad > 0)
