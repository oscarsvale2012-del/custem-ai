"""The range in the stand-in for Roblox: glass, doors, dummies, blood, sounds, echo, light, bodycam text.
python play.py glass|door|dummy|calm|look|plain|cloud        (every part runs on its own)"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game as world
PART = sys.argv[1]; bad = 0
L, g, S, folder, client = world.world(imported={'plain': False, 'cloud': 'cloud'}.get(PART, True), turned=180 if PART == 'door' else 0, blood=PART == 'dummy')
warned = [*g.warnings.values()]


def ok(what, cond, note=''):
    global bad
    bad += not cond; print('PASS' if cond else 'FAIL', what, note)


def run(s, dt=1 / 60):
    for _ in range(int(round(s / dt))): g.frame(dt)


sent = lambda: [[*m.values()] for m in g.sent.values()] if g.sent else []
at = lambda o: np.array([*g.where(o).values()][:3])


def shoot(target, frm=None, n=1, gap=.35):
    """returns what the server told everybody"""
    if frm: g.stand(*frm, 0, 0)
    out = []
    for _ in range(n):
        g.lookAt(*target); g.frame(1 / 60); k = len(sent()); g.press('MouseButton1'); g.frame(1 / 60); g.release('MouseButton1'); out += sent()[k:]; run(gap)
    return out


kinds = lambda m: [q[0] if q[0] != 'static' else q[2].kind for q in m]
volume = lambda: g.game.GetService(g.game, 'SoundService').FPS_Sounds.Volume


def glass():
    m = shoot((-5.72, 5.5, -22), (0, 4.5, -20)); pane = m[1][1]
    ok('first bullet: the pane cracks and stays', kinds(m)[1] == 'glass' and not pane.GetAttribute(pane, 'Broken') and g.count('Shard') > 80, f'{g.count("Shard")} pieces, {kinds(m)}')
    # the shards fill the pane without gaps: same area as the pane
    f = L.eval('''function(w, h, x, y, seed, n) local G = require(game:GetService("ReplicatedStorage").FPS_Guns.Glass) local s, big, tri = 0, 0, 0
        for _, q in ipairs(G.fracture(w, h, x, y, seed, n)) do s = s + q.area for i = 2, #q.points - 1 do local a = 0 for _, k in ipairs(G.wedges(q.points[1], q.points[i], q.points[i + 1], .05)) do a = a + k[1].Y * k[1].Z / 2 end tri = tri + a end big = big + 1 end return s, tri, big end''')
    r = [f(7.6, 4.4, x, y, s, 90) for x, y, s in ((0, 0, 1), (3.5, 2, 2), (-3.7, -2.1, 3), (1, -1, 99))]
    ok('the shards fill the whole pane', all(abs(a / 33.44 - 1) < .002 and abs(b / 33.44 - 1) < .02 for a, b, _ in r), str([(round(a / 33.44, 4), round(b / 33.44, 4), n) for a, b, n in r]))
    shoot((-5.72, 4.6, -21), n=1); m = shoot((-5.72, 5.0, -23), n=1); run(.5)
    ok('third bullet: it comes down', pane.GetAttribute(pane, 'Broken') and not pane.CanQuery and not pane.CanCollide)
    run(13); left = g.count('Shard'); ok('some teeth stay in the frame, the rest is cleared away', 0 < left < 90, f'{left} pieces')
    ok('later bullets fly through', 'glass' not in kinds(shoot((-5.72, 5.5, -22))))
    run(S.RepairAfter); ok('whole again after a while', pane.CanQuery and not pane.GetAttribute(pane, 'Seed') and g.count('Shard') == 0 and pane.LocalTransparencyModifier == 0)


def door():
    m = shoot((5.9, 5.2, -30.8), (0, 4.5, -31)); piece = m[1][1]; mid = tuple(at(piece))          # aim at the middle of a piece: in here pieces are boxes that overlap where they are torn
    ok('a bullet goes through the wood and into the wall behind', kinds(m)[1:3] == ['door', 'concrete'], str(kinds(m)))
    ok('a small hole in front, a torn one behind', m[1][4] is not None and len([*m[1][7].values()]) == 0)
    m += shoot(mid, n=2); broken = [q for q in m if q[0] == 'door' and len([*q[7].values()])]
    ok('three hits break a piece out', len(broken) == 1 and piece.CollisionGroup == 'FPS_Debris', f'{len(broken)} pieces')
    m = shoot(mid); ok('then you can shoot through the hole', kinds(m)[1:] == ['concrete'], f'{kinds(m)}, broken: {piece}, now {[str(q[1]) for q in m if q[0] == "door"]}')
    n = 0                                                                # shoot the hinge side to pieces: everything has to come down
    for y in np.arange(.5, 7, .45): shoot((5.9, y, -34.35), n=3, gap=.12); n += 1; (g.press('R'), g.release('R'), run(4.2)) if n % 4 == 0 else None
    door_ = [q[1] for q in sent() if q[0] == 'door']; fell = {str(p) for q in sent() if q[0] == 'door' for p in q[7].values()}
    ok('without its hinges the whole door falls', len(fell) >= 39, f'{len(fell)} pieces')
    run(S.RepairAfter); ok('a new door after a while', kinds(shoot((5.9, 5.2, -30.8)))[1] == 'door')


def dummy():
    m = shoot((-1.6, 3.2, -41), (0, 4.5, -30)); b = [q for q in m if q[0] == 'body'][0]; model = b[1]; hum = model.Humanoid
    ok('hit in the chest: wounded, not dead', 0 < hum.Health < 100 and b[3].Parent.Name == 'Torso', f'health {hum.Health:.0f}')
    marks = g.count('Mark'); run(4); ok('it bleeds: drops, stains, less and less health', g.count('Mark') > marks and hum.Health < 60, f'{marks} -> {g.count("Mark")} marks, health {hum.Health:.0f}')
    g.stand(0, 4.5, -30, 0, 0); shoot((-1.6, 3.0, -41), n=2); torso = model.Torso
    ok('dead: the joints are loose, nothing breaks off', hum.Health == 0 and not torso.Neck.Enabled and L.eval('function(t) local n = 0 for _, d in ipairs(t:GetChildren()) do if d.ClassName == "BallSocketConstraint" then n = n + 1 end end return n end')(torso) == 5)
    fr = lambda: L.eval('function(t) for _, d in ipairs(t:GetChildren()) do if d.ClassName == "BallSocketConstraint" then return d.MaxFrictionTorque end end end')(torso)
    a = fr(); up = torso.FindFirstChild(torso, 'AlignOrientation') is not None; run(.8); b_ = fr(); run(2)
    ok('it goes limp slowly', up and a > b_ > fr() == 12 and torso.FindFirstChild(torso, 'AlignOrientation') is None, f'friction {a:.0f} -> {b_:.0f} -> {fr():.0f}')
    g.put(torso, 'AssemblyLinearVelocity', g.Vector3.new(0, 0, 0)); run(1); ok('a pool grows under the body', any(True for d in L.eval('function() local o = {} for _, d in ipairs(workspace.FPS_Effects:GetDescendants()) do if d.ClassName == "Decal" and d.Texture:find("pool") then o[#o + 1] = d end end return o end')().values()))
    n = g.count('Skin'); run(S.RespawnDummies); ok('a new dummy stands up', g.count('Skin') == n and model.Parent is None)
    m = shoot((2.4, 4.7, -73), (1.2, 4.5, -60)); b = [q for q in m if q[0] == 'body'][0]; ok('one shot in the head is enough', b[1].Humanoid.Health == 0 and b[-1] is True)
    run(3); S.Blood = 'Off'; k = g.count('Mark'); shoot((-2.2, 3.2, -96), (-1, 4.5, -85)); run(2); ok('blood can be switched off', g.count('Mark') - k < 3, f'{g.count("Mark") - k} new marks')
    # cheating: too far away, too fast, rubbish
    F = folder.Fire; k = len(sent()); V = g.Vector3.new; far = V(0, 4, -100); F.FireServer(F, far, V(0, 0, -1), 'AR15', True); F.FireServer(F, V(float('nan'), 0, 0), V(0, 0, -1), 'AR15', True); F.FireServer(F, 'x', None, 5, True); ok('the server ignores impossible shots', len(sent()) == k)
    eye = V(-1, 4.5, -85); run(1); k = len(sent())
    for _ in range(40): F.FireServer(F, eye, V(1, 0, 0), 'AR15', True)
    n = sum(q[0] == 'shot' for q in sent()[k:]); ok('and more shots than the gun can fire', n < 8, f'{n} of 40')


def calm():
    """the game as it is delivered: no blood anywhere"""
    names = [*world.meshes(world.GAME + '/FPS_Models.glb')]; ok('no blood pictures in the 3D file, everything else is there', not [n for n in names if 'blood' in n or 'wound' in n] and len(names) == 126, f'{len(names)} models')
    ok('blood is off', S.Blood == 'Off')
    red = L.eval('function() local n = 0 for _, d in ipairs(workspace.FPS_Effects:GetDescendants()) do if d.Name == "Drop" or d.ClassName == "Decal" and (d.Texture:find("blood") or d.Texture:find("wound")) then n = n + 1 end end return n end')
    for mode in ('Off', 'Realistic'):                                    # even if somebody switches it on: without pictures there is none
        S.Blood = mode; z, at_ = ((-41, -30) if mode == 'Off' else (-96, -85)); x = -1.6 if mode == 'Off' else -2.2; k = g.count('Mark')
        m = shoot((x, 3.2, z), (0, 4.5, at_)); hum = [q for q in m if q[0] == 'body'][0][1].Humanoid; run(1); a = hum.Health
        ok(f'{mode}: the dummy is hurt, no blood', 0 < a < 100 and red() == 0 and g.count('Mark') - k < 3, f'health {a:.0f}, {g.count("Mark") - k} new marks')
        shoot((x, 3.0, z), n=3); run(3); ok(f'{mode}: it falls, no blood', hum.Health == 0 and red() == 0, f'health {hum.Health:.0f}')


def look():
    sun = np.array([g.sunAt()[k] for k in 'XYZ']); want = np.array([-.80, .50, .34]); ok('the sun stands on the window side', sun @ want / np.linalg.norm(want) > .999, str(sun.round(2)))
    P = g.player.PlayerGui.Bodycam; run(.1); t0 = P.Line1.Text; run(10); t1 = P.Line1.Text
    sec = lambda t: sum(int(a) * b for a, b in zip(t.split()[1].split(':'), (3600, 60, 1, 1 / 30)))
    ok('bodycam text like in the video', t0.startswith('REC  14:07:3') and abs(sec(t1) - sec(t0) - 10) < .1 and P.Line2.Text == 'BODYCAM  UNIT 07', f'"{t0}" -> "{t1}" / "{P.Line2.Text}"')
    ok('  same size and place as in the video (17 px, 30 from the right, 24 and 47 from the top)', P.Line1.TextSize == 17 and [*P.Line1.Position.values()] == [1, -30, 0, 24] and [*P.Line2.Position.values()] == [1, -30, 0, 47])
    seen = []
    for _ in range(60): g.frame(1 / 30); seen.append(P.Dot.Visible)
    ok('the red dot blinks', 25 < sum(seen) < 40 and sum(a != b for a, b in zip(seen, seen[1:])) in (3, 4))
    ok('grain and dark corners are there', P.Corners.Image.endswith('vignette') and P.Grain.Image.endswith('grain'))
    B = L.eval('function() local n = 0 for _, d in ipairs(workspace:GetDescendants()) do if d.ClassName == "Beam" then n = n + 1 end end return n end')(); ok('light beams behind the windows', B == 16, f'{B}')
    SS = g.game.GetService(g.game, 'SoundService').FPS_Sounds; R, E = SS.ReverbSoundEffect, SS.EchoSoundEffect; res = {}
    for name, p in (('corridor', (0, 4.5, -40)), ('side room', (12, 4.5, -32)), ('yard', (0, 4.5, -160))):
        g.stand(*p, 0, 0); run(3); res[name] = (round(SS.Volume, 2), round(R.WetLevel, 1), round(R.DecayTime, 2), round(E.Delay, 2), round(E.WetLevel, 1))
    print('     ', res); ok('inside it echoes, outside it is much louder', res['yard'][0] > 1.6 * res['corridor'][0] and res['corridor'][1] > res['yard'][1] + 8 and res['side room'][1] > res['yard'][1] + 8)
    ok('  the small room sounds smaller than the corridor', res['side room'][2] < res['corridor'][2])
    X = g.game.GetService(g.game, 'Lighting'); g.stand(0, 4.5, -160, 0, 0); run(4); out = X.ExposureCompensation; g.stand(0, 4.5, -40, 0, 0); run(.25); mid = X.ExposureCompensation; run(4); ins = X.ExposureCompensation
    ok('the camera adapts to the light, not at once', abs(out + .35) < .02 and abs(ins - .12) < .03 and out < mid < ins - .2, f'outside {out:.2f}, just inside {mid:.2f}, inside {ins:.2f}')
    # his sounds
    ids = [str(q[2]) for q in g.sounds.values()]; have = lambda n: f'rbxassetid://{n}' in ids; g.stand(0, 4.5, -4, 0, 0)
    ok('sounds: pull-out and folding grip', have(136180792124884) and have(81825247415045))
    g.press('MouseButton2'); run(.5); g.release('MouseButton2'); run(.5); shoot((0, 4, -50)); g.press('R'); g.release('R'); run(4.5); ids += [str(q[2]) for q in g.sounds.values()]
    ok('sounds: aim in, aim out, reload and bolt', have(117859315924080) and have(131579078619787) and ids[len(ids) // 2:].count('rbxassetid://6808988331') >= 2)


def plain():
    """the place before the 3D file is imported"""
    ok('it says what is missing', any('Import 3D' in w for w in warned), warned[0][:70] if warned else '')
    ok('plain blocks stand there instead', g.count('Block') > 150 and g.find('Block', 1).Transparency == 0)
    run(2); ok('no gun, no error', not g.shown())
    F = folder.Fire; V = g.Vector3.new; g.stand(0, 4.5, -31, 0, 0); g.frame(1 / 60); F.FireServer(F, V(0, 4.5, -31), V(5.9, .6, .1).Unit, 'AR15', True); run(1); ok('doors of plain boards work too', 'door' in kinds(sent()), str(kinds(sent())))


def cloud():
    """the published game: nothing was imported by hand, the server loads the uploaded files"""
    ok('all models came in, a failed download was tried again', g.count('Skin') > 40 and len(warned) == 2 and all('try 1' in w for w in warned), str(warned)[:150])
    ok('the gun is there with its colours', bool(g.shown()) and g.partClear('AR15_Receiver') == 0)
    m = shoot((-5.72, 5.5, -22), (0, 4.5, -20)); ok('and it shoots', kinds(m)[1] == 'glass', str(kinds(m)))


client(); run(6 if PART == 'cloud' else 3); warned = [*g.warnings.values()]
globals()[PART]()
if PART not in ('plain', 'cloud'): ok('no warnings', not warned and not [*g.warnings.values()], str(warned)[:200])
print(PART, 'all good' if not bad else f'{bad} FAILED'); sys.exit(bad > 0)
