"""The range in the stand-in for Roblox: glass, doors, sounds, no echo, light, bodycam text.
python play.py glass|door|server|calm|look|plain|cloud        (every part runs on its own)"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import game as world
PART = sys.argv[1]; bad = 0
L, g, S, folder, client = world.world(imported={'plain': False, 'cloud': 'cloud'}.get(PART, True), turned=180 if PART == 'door' else 0)
warned = [*g.warnings.values()]
plain_ = (S.BodycamText, S.Grain); S.BodycamText, S.Grain = 'BODYCAM  UNIT 07', 1      # the text and the static are off in the game; here they are switched on to see that they still work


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


def server():
    """cheating: too far away, too fast, rubbish. And other players are not hurt unless the owner of the game wants it"""
    F = folder.Fire; k = len(sent()); V = g.Vector3.new; far = V(0, 4, -100); F.FireServer(F, far, V(0, 0, -1), 'AR15', True); F.FireServer(F, V(float('nan'), 0, 0), V(0, 0, -1), 'AR15', True); F.FireServer(F, 'x', None, 5, True); ok('the server ignores impossible shots', len(sent()) == k)
    g.stand(0, 4.5, -85, 0, 0); eye = V(0, 4.5, -85); run(1); k = len(sent())
    for _ in range(40): F.FireServer(F, eye, V(1, 0, 0), 'AR15', True)
    n = sum(q[0] == 'shot' for q in sent()[k:]); ok('and more shots than the gun can fire', n < 8, f'{n} of 40')
    make = L.eval("""function() local m = Instance.new("Model") m.Name = "Other" local h = Instance.new("Humanoid") h.Health = 100 h.Parent = m
        local p = Instance.new("Part") p.Name = "Torso" p.Anchored = true p.Size = Vector3.new(2, 2, 1) p.CFrame = CFrame.new(0, 4.5, -90) p.Parent = m m.Parent = workspace return h end""")
    h = make(); run(2); m = shoot((0, 4.5, -90)); ok('other players are safe', h.Health == 100 and 'body' not in kinds(m), f'health {h.Health:.0f}, {kinds(m)}')
    S.HurtPlayers = True; m = shoot((0, 4.5, -90)); ok('HurtPlayers: they lose health, nothing is drawn on them', h.Health == 66 and 'body' not in kinds(m) and all(q[2].part.Name != 'Torso' for q in m if q[0] == 'static'), f'health {h.Health:.0f}')


def calm():
    """nothing cruel anywhere: not in the scripts, not in the place, not in the names and not in the colours of the pictures"""
    import re, io, json, struct, glob
    from PIL import Image
    bad_ = re.compile('blo' + 'od|wou' + 'nd|ble' + 'ed|splat|gor' + 'e|corpse|dummy|dummies', re.I)
    top = os.path.join(world.H, '..'); files = [f for p in ('roblox/src/**/*.lua', 'roblox/*.rbxlx', 'roblox/*.rbxmx', 'scripts/*.py') for f in glob.glob(os.path.join(top, p), recursive=True)]
    found = {os.path.basename(f): m.group() for f in files if (m := bad_.search(open(f).read()))}; ok('no such word in any script or in the place', not found and len(files) > 60, f'{len(files)} files {found}')
    b = open(world.GAME + '/FPS_Models.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); names = [q['name'] for q in j['nodes'] + j['images'] + j['materials'] + j['meshes']]
    ok('nor in the 3D file, everything else is there', not [q for q in names if bad_.search(q)] and len(j['nodes']) == 120, f'{len(j["nodes"])} models, {len(j["images"])} pictures')
    red = {}
    for im in j['images']:                                               # how much of a picture is dark or strong red?
        if im['name'].endswith(('_n', '_normal')): continue
        v = j['bufferViews'][im['bufferView']]; a = v.get('byteOffset', 0); p = Image.open(io.BytesIO(b[28 + n:][a:a + v['byteLength']])).convert('RGBA').resize((128, 128)); q = np.asarray(p, float).reshape(-1, 4)
        R, G, B, A = q.T; red[im['name']] = float(((R > 45) & (R > 2.2 * G) & (R > 2.2 * B) & (A > 40)).mean())
    much = {k: round(v, 3) for k, v in red.items() if v > .012}; ok('no red pictures at all', not much, f'{len(red)} looked at, {much}')


def look():
    sun = np.array([g.sunAt()[k] for k in 'XYZ']); want = np.array([-.80, .50, .34]); ok('the sun stands on the window side', sun @ want / np.linalg.norm(want) > .999, str(sun.round(2)))
    ok('text and static are switched off in the settings', plain_ == ('', 0), plain_)
    P = g.player.PlayerGui.Bodycam; run(.1); t0 = P.Line1.Text; run(10); t1 = P.Line1.Text
    sec = lambda t: sum(int(a) * b for a, b in zip(t.split()[1].split(':'), (3600, 60, 1, 1 / 30)))
    ok('bodycam text like in the video', t0.startswith('REC  14:07:3') and abs(sec(t1) - sec(t0) - 10) < .1 and P.Line2.Text == 'BODYCAM  UNIT 07', f'"{t0}" -> "{t1}" / "{P.Line2.Text}"')
    ok('  same size and place as in the video (17 px, 30 from the right, 24 and 47 from the top)', P.Line1.TextSize == 17 and [*P.Line1.Position.values()] == [1, -30, 0, 24] and [*P.Line2.Position.values()] == [1, -30, 0, 47])
    seen = []
    for _ in range(60): g.frame(1 / 30); seen.append(P.Dot.Visible)
    ok('the red dot blinks', 25 < sum(seen) < 40 and sum(a != b for a, b in zip(seen, seen[1:])) in (3, 4))
    ok('grain and dark corners are there', P.Corners.Image.endswith('vignette') and P.Grain.Image.endswith('grain'))
    B = L.eval('function() local n = 0 for _, d in ipairs(workspace:GetDescendants()) do if d.ClassName == "Beam" then n = n + 1 end end return n end')(); ok('light beams behind the windows', B == 16, f'{B}')
    sky, warm = [[g.find(n, i + 1) for i in range(g.count(n))] for n in ('SkyLight', 'BounceLight')]; way = lambda o, k: at(o) @ np.array(k)
    ok('soft sky light at every window, warm light from every sunny patch', len(sky) == len(warm) == 8 and all(abs(way(o, (1, 0, 0)) + 5.3) < .01 and o.SurfaceLight.Shadows and o.SurfaceLight.Face.Name == 'Right' for o in sky)
       and all(-2 < way(o, (1, 0, 0)) < 5.5 and o.SurfaceLight.Face.Name == 'Top' for o in warm), f'{len(sky)} and {len(warm)}, warm ones at x = {way(warm[0], (1, 0, 0)):.1f}')
    M = L.eval('function() local n = 0 for _, d in ipairs(workspace:GetDescendants()) do if d.ClassName == "PointLight" and d.Shadows then n = n + 1 end end return n end')(); ok('the muzzle flash casts shadows', M >= 1, f'{M} lights')
    V = g.game.GetService(g.game, 'SoundService'); res = {}
    for name, p in (('corridor', (0, 4.5, -40)), ('side room', (12, 4.5, -32)), ('yard', (0, 4.5, -160))): g.stand(*p, 0, 0); run(3); res[name] = round(volume(), 2)
    print('     ', res); ok('outside it is louder than inside', res['yard'] > 1.6 * res['corridor'] and res['yard'] > 1.4 * res['side room'])
    ring = L.eval('function() local n, all = 0, {} for _, place in ipairs({ workspace, game:GetService("SoundService"), game:GetService("ReplicatedStorage"), game:GetService("Players").LocalPlayer }) do for _, d in ipairs(place:GetDescendants()) do table.insert(all, d) end end for _, d in ipairs(all) do local c = d.ClassName if c:find("Reverb") or c:find("Echo") or c:find("Chorus") or c:find("Flange") then n = n + 1 end end return n end')()
    ok('no echo and no reverb anywhere', ring == 0 and V.AmbientReverb.Name == 'NoReverb' and V.AcousticSimulationEnabled is False and V.ReverbEnabled is False, f'{ring} effects')
    X = g.game.GetService(g.game, 'Lighting'); g.stand(0, 4.5, -160, 0, 0); run(4); out = X.ExposureCompensation; g.stand(0, 4.5, -40, 0, 0); run(.25); mid = X.ExposureCompensation; run(4); ins = X.ExposureCompensation
    ok('the camera adapts to the light, not at once', abs(out + .35) < .02 and abs(ins - .22) < .03 and out < mid < ins - .2, f'outside {out:.2f}, just inside {mid:.2f}, inside {ins:.2f}')
    # every movement has its own sound, at the very moment it happens
    g.stand(0, 4.5, -4, 0, 0); H_ = S.Handling; num = lambda e: f'rbxassetid://{e[1]:.0f}'; heard = lambda n: [(q[1], str(q[2])) for q in [*g.sounds.values()][n:]]
    def timed(gun, clip, key, extra=()):
        n = len(g.sounds); d = folder.Weapons[gun].Clips[clip]; ev = L.eval('require')(d).events; g.press(key); g.release(key); run(1 / 60); long = max(ev.values()); got = []; k = n; t = 1 / 60; now = []
        while t < long + .3:
            for q in heard(k): now.append((t, q[1]))
            k = len(g.sounds); run(1 / 60); t += 1 / 60
        want = [(ev[e], num(H_[gun][e])) for e in ev if H_[gun][e] is not None]; miss = [w for w in want if not any(abs(w[0] - q[0]) < .035 and w[1] == q[1] for q in now)]
        ok(f'{gun} {clip}: every sound fits its movement', len(want) >= 6 and not miss and len(now) == len(want) + len(extra), f'{len(want)} sounds, {len(now)} heard, wrong {miss}')
    shoot((0, 4, -50)); run(1); timed('AR15', 'Reload', 'R'); run(1.5); timed('AR15', 'SuppressorOff', 'T'); run(1); timed('AR15', 'SuppressorOn', 'T'); run(1); g.press('Two'); g.release('Two'); run(3); shoot((0, 4, -50)); run(1.5); timed('Deagle', 'Reload', 'R'); run(1)
    ids = [str(q[2]) for q in g.sounds.values()]; ok('pulling out a gun does not sound like a shot', num(H_.AR15.pull_out) in ids and 'rbxassetid://9114696540' in ids and '6808988331' not in ' '.join(ids) and num(H_.AR15.pull_out) != 'rbxassetid://136180792124884')
    # bullets: silent on the ground, out of the barrel, into the hole
    g.press('One'); g.release('One'); run(3); quiet = lambda n: {i for _, i in heard(n)} - {'rbxassetid://136180792124884'} - {f'rbxassetid://{x:.0f}' for x in S.Sounds.CaseDrop.values()}
    n = len(g.sounds); m = shoot((1.5, 0, -14), (0, 4.5, -4), n=4); run(1.5); ok('a bullet that hits the floor makes no sound', kinds(m).count('concrete') == 4 and not quiet(n), f'{kinds(m)} {quiet(n)}')
    g.stand(0, 4.5, -4, 0, 0); run(5); g.lookAt(-3.5, 5.2, -40); run(.5); k = len(sent()); g.press('MouseButton1'); g.frame(1 / 60); g.release('MouseButton1'); last = lambda n: [o for o in g.workspace.GetDescendants(g.workspace).values() if o.Name == n][-1]; b, c, z = last('Bullet'), last('Case'), last('Muzzle'); hit = sent()[k:][0]; print(hit[0]); hit = hit[2].position if hit[0] == 'static' else [q for q in sent()[k:] if q[0] == 'static'][0][2].position; hit = np.array([hit.X, hit.Y, hit.Z]); w = np.array([*g.where(b).values()]); way = -w[3:].reshape(3, 3)[:, 2]; mz = at(z)
    off = np.linalg.norm(np.cross(hit - mz, way)); ok('the bullet leaves the end of the barrel and flies to the hole', off < .06 and way @ (hit - mz) > 0 and np.linalg.norm(np.cross(w[:3] - mz, way)) < .06, f'{off:.3f} studs beside it; muzzle {mz.round(2)} bullet {w[:3].round(2)} way {way.round(3)} hit {hit.round(2)} eye {at(g.workspace.CurrentCamera).round(2)}')
    v = c.AssemblyLinearVelocity; R = np.array([*g.where(g.workspace.CurrentCamera).values()][3:]).reshape(3, 3); v = R.T @ np.array([v.X, v.Y, v.Z]); ok('the empty case flies to the right, up and a little back, and not against your own body', v[0] > 8 and v[1] > 3 and 0 < v[2] < 7 and c.CollisionGroup == 'FPS_Debris', v.round(1))

def plain():
    """the place before the 3D file is imported"""
    ok('it says what is missing', any('Import 3D' in w for w in warned), warned[0][:70] if warned else '')
    ok('plain blocks stand there instead', g.count('Block') > 150 and g.find('Block', 1).Transparency == 0)
    run(2); ok('no gun, no error', not g.shown())
    F = folder.Fire; V = g.Vector3.new; g.stand(0, 4.5, -31, 0, 0); g.frame(1 / 60); F.FireServer(F, V(0, 4.5, -31), V(5.9, .6, .1).Unit, 'AR15', True); run(1); ok('doors of plain boards work too', 'door' in kinds(sent()), str(kinds(sent())))


def cloud():
    """the published game: nothing was imported by hand, the server loads the uploaded files"""
    ok('all models came in, a failed download was tried again', g.count('AR15_Receiver') + len([*world.meshes(world.GAME + '/FPS_Models.glb')]) > 100 and len(warned) == 2 and all('try 1' in w for w in warned), str(warned)[:150])
    ok('the gun is there with its colours', bool(g.shown()) and g.partClear('AR15_Receiver') == 0)
    m = shoot((-5.72, 5.5, -22), (0, 4.5, -20)); ok('and it shoots', kinds(m)[1] == 'glass', str(kinds(m)))


client(); run(6 if PART == 'cloud' else 3); warned = [*g.warnings.values()]
globals()[PART]()
if PART not in ('plain', 'cloud'): ok('no warnings', not warned and not [*g.warnings.values()], str(warned)[:200])
print(PART, 'all good' if not bad else f'{bad} FAILED'); sys.exit(bad > 0)
