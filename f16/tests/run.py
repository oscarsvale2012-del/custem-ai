"""Plays the cockpit in the stand-in for Roblox: python run.py [pose.json]
It finds script errors and wrong places; it does not replace trying it in Roblox Studio."""
import os, sys, re, json, struct, numpy as np, xml.etree.ElementTree as ET
from lupa.lua54 import LuaRuntime
H = os.path.dirname(os.path.abspath(__file__)); R = H + '/../roblox'; bad = 0
def ok(what, cond, note=''):
    global bad; bad += not cond; print('PASS' if cond else 'FAIL', what, note)


def meshes(glb):
    b = open(glb, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); out = {}
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        q = nd.get('rotation', [0, 0, 0, 1]); assert np.allclose(np.abs(q), [0, 0, 0, 1], atol=1e-4) and np.allclose(nd.get('scale', [1, 1, 1]), 1, atol=1e-4), nd
        a = [j['accessors'][p['attributes']['POSITION']] for p in j['meshes'][nd['mesh']]['primitives']]; t = nd.get('translation', [0, 0, 0]); lo, hi = np.min([q['min'] for q in a], 0) + t, np.max([q['max'] for q in a], 0) + t; out[j['meshes'][nd['mesh']]['name']] = ((lo + hi) / 2, hi - lo)
    return out, j


xyz = lambda v: np.array([v.X, v.Y, v.Z])
def yaw(a): a = np.radians(a); return np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
class World:
    def __init__(w, scale=None, turned=0, tip=0, seat=None, r15=False, inside=True):
        L = LuaRuntime(unpack_returned_tuples=True); g = w.g = L.globals(); g.apiTable = L.execute(open(H + '/roblox_api.lua').read()); L.execute(open(H + '/../../ar15-fps/tests/fake_roblox.lua').read() + '\n' + open(H + '/extra.lua').read())
        V = L.eval('function(v) return Vector3.new(v[1], v[2], v[3]) end'); C = L.eval('function(v) return rawCFrame(table.unpack(v)) end'); T = L.table_from; w.C = lambda v: C(T([float(x) for x in v])); refs, later, scripts = {}, [], {}
        def build(node, parent):
            cls = node.get('class'); P = {p.get('name'): p for p in node.find('Properties')}; o = g.new(cls, P['Name'].text, parent); refs[node.get('referent')] = o
            for k, p in P.items():
                t = p.tag; K = {'size': 'Size', 'shape': 'Shape'}.get(k, k)
                if k in ('Name', 'Source'): g.put(o, k, p.text or ''); continue
                if t == 'Ref': later.append((o, K, p.text)); continue
                if t == 'Color3uint8': v = int(p.text); g.set(o, 'Color', g.Color3.fromRGB(v >> 16 & 255, v >> 8 & 255, v & 255)); continue
                if k in ('TopSurface', 'BottomSurface', 'Technology', 'PrioritizeLightingQuality', 'LightingStyle', 'Duration', 'StreamingEnabled', 'RunContext', 'Disabled'): continue
                kind = g.typeOf(cls, K); assert kind, f'{cls} has no property {K}'; assert t != 'token' or g.apiTable.enums[kind[5:]], (cls, K, kind)
                v = p.text or '' if t == 'string' else p.text == 'true' if t == 'bool' else float(p.text) if t in ('float', 'int') else V(T([float(c.text) for c in p])) if t == 'Vector3' else w.C([c.text for c in p]) if t == 'CoordinateFrame' else g.Color3.new(*[float(c.text) for c in p]) if t == 'Color3' else g.enumOf(kind.replace('Enum.', ''), int(p.text)) if t == 'token' else None
                g.set(o, K, v)
            if cls == 'Script': scripts[P['Name'].text] = o
            for c in node.findall('Item'): build(c, o)
        for n in ET.parse(R + '/F16_Cockpit.rbxlx').getroot().findall('Item'): build(n, None)
        for o, k, r in later: g.set(o, k, refs[r])
        w.box = g.workspace.F16_Cockpit; w.seat = w.box.PilotSeat; w.rig = w.box['R6 Pilot']; w.set = g.require(w.box.Settings); w.set.StartInside = inside; w.parts = {k: xyz(v.center) for k, v in g.require(w.box.Parts).items()}; w.pose = g.require(w.box.Pose)
        if seat is not None: g.put(w.seat, 'CFrame', w.C(seat))                                          # the user moved the seat
        w.turn = yaw(turned) @ np.array([[1, 0, 0], [0, np.cos(tip), -np.sin(tip)], [0, np.sin(tip), np.cos(tip)]])
        if scale:
            m = g.new('Model', 'F16_Models', g.workspace); q = g.new('Model', 'F16', m)
            for n, (c, s) in meshes(R + '/F16_Models.glb')[0].items(): p = g.new('MeshPart', n, q); g.put(p, 'Size', V(T([float(max(x, 1e-3) * scale) for x in np.abs(w.turn @ s)]))); g.put(p, 'CFrame', w.C([*(w.turn @ c * scale + [30, 7, -80]), *np.eye(3).ravel()])); g.skin(p, 'x')
        w.char = g.newPlayer(w.rig, -22, 4, -6, r15); g.runScript(scripts['Server'], True); g.solve(); g.runScript(scripts['Client'], False); w.run(1.)
    def run(w, s):
        for _ in range(int(s * 60)): w.g.frame(1 / 60); w.g.solve()
    def at(w, o): v = np.array([*w.g.where(o).values()]); return v[:3], v[3:].reshape(3, 3)
    def eye(w): p, r = w.at(w.seat); off = xyz(w.pose.TorsoFromEye.Position); return p - r @ off, r
    def cam(w): return w.at(w.g.workspace.CurrentCamera)
    def fits(w):
        """largest distance between the parts and the places they belong to"""
        e, r = w.eye(); d = 0
        for n, c in w.parts.items(): p, q = w.at(w.g.find(n, 1)); d = max(d, np.abs(p - e - r @ c).max(), np.abs(q @ w.turn - r).max())
        return d


def limbs(w, who):
    p, r = w.at(w.seat); d = 0
    for n, c in w.pose.Limbs.items(): x, q = w.at(who[n]); want = xyz(c.Position); d = max(d, np.abs(x - p - r @ want).max(), np.abs(w.at(who.Torso)[0] - p).max(), np.abs(w.at(who.Head)[0] - p - r @ [0, 1.5, 0]).max())
    return d


M, J = meshes(R + '/F16_Models.glb'); src = open(R + '/src/Parts.lua').read(); ok('every mesh of the 3D file is in Parts.lua', set(M) == set(re.findall(r'^\t(\w+) =', src, re.M)), f'{len(M)} meshes')
tri = [sum(J['accessors'][p['indices']]['count'] // 3 for p in m['primitives']) for m in J['meshes']]; ok('every mesh has fewer than 20,000 triangles', max(tri) < 20000, f'largest {max(tri)}, all {sum(tri)}')
w = World(3.5714); g = w.g; ok('the jet fits around the pilot', w.fits() < .02, f'{w.fits():.4f} studs off'); ok('no warnings', len(list(g.warnings.values())) == 0, [*g.warnings.values()])
hrp = w.char.HumanoidRootPart; ok('you start in the seat', w.seat.Occupant is not None and np.abs(w.at(hrp)[0] - w.at(w.seat)[0]).max() < 1e-3); ok('your R6 arms and legs are in the pilot pose', limbs(w, w.char) < 1e-3, f'{limbs(w, w.char):.5f} studs off'); ok('the other rig made room', g.count('R6 Pilot') == 0)
suit = w.char.FlightSuit; d = 0
for o in suit.GetChildren(suit).values(): p, r = w.at(o); q, s = w.at(g.workspace.F16_Jet[o.Name]); d = max(d, np.abs(p - q).max(), np.abs(r - s).max())
ok('suit and helmet sit exactly on the body', d < 1e-3, f'{d:.5f}, {len(suit.GetChildren(suit))} pieces')
c, r = w.cam(); e, er = w.eye(); ok('the camera is at the pilot\'s eyes', np.abs(c - e).max() < 1e-3); ok('and looks forward', -r[:, 2] @ -er[:, 2] > .99, f'{np.degrees(np.arccos(-r[:, 2] @ -er[:, 2])):.1f} degrees down'); ok('wide view', abs(g.fov() - 80) < .1)
hid = lambda n: w.g.find(n, 1).LocalTransparencyModifier
ok('you do not see your own head, hat and helmet', w.char.Head.LocalTransparencyModifier == 1 and w.char.Hat.Handle.LocalTransparencyModifier == 1 and all(suit[n].LocalTransparencyModifier == 1 for n in ('Pilot_Helmet', 'Pilot_Visor', 'Pilot_Mask'))); ok('but you see your hands and legs', all(suit[n].LocalTransparencyModifier == 0 and suit[n].Transparency == 0 for n in ('Pilot_LeftArm', 'Pilot_RightArm', 'Pilot_LeftLeg', 'Pilot_RightLeg', 'Pilot_Torso')))
g.move(100, 0); w.run(.05); r = w.cam()[1]; f = er.T @ -r[:, 2]; ok('mouse to the right looks right', f[0] > .3); g.move(9999, 0); w.run(.05); f = er.T @ -w.cam()[1][:, 2]; ok('the head stops turning', abs(np.degrees(np.arctan2(f[0], -f[2])) - 150) < .5, f'{np.degrees(np.arctan2(f[0], -f[2])):.0f} degrees'); lean = er.T @ (w.cam()[0] - e); ok('and leans past the seat', .4 < lean[0] < .6 and abs(lean[1]) < 1e-3, lean.round(2)); g.move(-150 / .28, 0)
g.move(0, 9999); w.run(.05); f = er.T @ -w.cam()[1][:, 2]; ok('looking down stops', abs(np.degrees(np.arcsin(f[1])) + 68) < .5); g.move(0, -9999); w.run(.05); f = er.T @ -w.cam()[1][:, 2]; ok('looking up stops', abs(np.degrees(np.arcsin(f[1])) - 75) < .5)
lua = lambda s: g.load(s)(); lua('held = { MouseButton2 = true }'); w.run(1); ok('right mouse button zooms', abs(g.fov() - 38) < .5, f'{g.fov():.1f}'); lua('held = nil'); w.run(1); ok('and back', abs(g.fov() - 80) < .5)
# ---- weapons
jet = g.workspace.F16_Jet; fxbox = g.workspace.F16_Effects; angle = lambda o, r0: np.degrees(np.arccos(np.clip((np.trace(r0.T @ w.at(o)[1]) - 1) / 2, -1, 1))); gone = lambda n: jet[n].LocalTransparencyModifier == 1
h0, b0 = w.at(jet.Gun_Hatch), w.at(jet.Gun_Barrels); n0 = len(g.sounds); g.press('MouseButton1'); w.run(.12); ok('the hatch opens before the gun fires', 5 < angle(jet.Gun_Hatch, h0[1]) < 70 and len(g.sounds) == n0, f'{angle(jet.Gun_Hatch, h0[1]):.0f} degrees'); w.run(1.)
ok('hatch open, gun fires', abs(angle(jet.Gun_Hatch, h0[1]) - 70) < .5 and len(g.sounds) - n0 == 1, 'one long roar, not a bang for every round'); up = er.T @ (w.at(jet.Gun_Hatch)[0] - h0[0]); ok('the hatch swings up and out, not into the jet', up[1] > .15 and up[0] < .2, up.round(2)); ok('the barrels spin in their place', np.abs(w.at(jet.Gun_Barrels)[0] - b0[0]).max() < .02 and np.abs((w.at(jet.Gun_Barrels)[1] - b0[1])[:, 2]).max() < 1e-3)
tr = [*filter(lambda o: o.Name == 'Tracer', fxbox.GetChildren(fxbox).values())]; ok('bright streaks fly forward', len(tr) > 1 and all((er.T @ w.at(o)[1])[2, 2] > .99 for o in tr), f'{len(tr)} in the air'); g.release('MouseButton1'); w.run(2.); k = len(g.sounds); w.run(1.); ok('gun stops, hatch closes', angle(jet.Gun_Hatch, h0[1]) < .1 and len(g.sounds) == k and g.count('Tracer') == 0)
n0 = len(g.sounds); g.press('F', True); w.run(.6); m = g.find('Missile', 1); p = er.T @ (w.at(m)[0] - w.at(jet.AIM9X_L)[0]); ok('F: the first missile leaves its wing', gone('AIM9X_L') and not gone('AIM9X_R') and p[2] < -30 and abs(p[0]) < 12, p.round(0)); q = er.T @ w.at(m)[1]; path = []
for _ in range(60 * 6):
    w.run(1 / 60 + 1e-6)
    if m.Transparency == 1: break
    path.append(w.at(m)[0])
T = [t for t in g.workspace.GetDescendants(g.workspace).values() if t.Name == 'JetTarget' and t.GetAttribute(t, 'Gone')]; ok('it hits a steel box on the field', len(T) == 1 and np.linalg.norm(path[-1] - xyz(T[0].GetPivot(T[0]).Position)) < 30, f'after {len(path) / 60 + .6:.1f} s, {np.linalg.norm(path[-1] - path[0]):.0f} studs away'); ok('an explosion, and nobody loses health', g.count('Blast') == 1 and w.char.Humanoid.Health == 100)
for _ in range(5): g.press('F', True); w.run(.5)
ok('four missiles, then the wings are empty', all(gone(n) for n in ('AIM9X_R', 'AIM120_L', 'AIM120_R')) and g.count('Missile') <= 4); w.run(20); ok('new missiles and boxes come back', not any(gone(n) for n in ('AIM9X_L', 'AIM9X_R', 'AIM120_L', 'AIM120_R')) and not any(t.GetAttribute(t, 'Gone') for t in T)); ok('everything is cleaned up', g.count('Missile') == 0 and g.count('Blast') == 0)
g.press('MouseButton1'); w.run(.5)
g.jump(w.char.Humanoid); w.run(.2); ok('getting out stops the gun', (w.run(2.), k := len(g.sounds), w.run(.5), len(g.sounds) == k)[3]); ok('jump gets you out', w.seat.Occupant is None and g.workspace.CurrentCamera.CameraType.Name == 'Custom' and abs(g.fov() - 70) < 1e-6); ok('you stand beside the jet', abs((er.T @ (w.at(hrp)[0] - e))[0] + 16) < .1); ok('you look like yourself again', g.count('FlightSuit') == 1 and w.char.Head.LocalTransparencyModifier == 0 and w.char['Left Arm'].Transparency == 0 and w.char.Hat.Handle.Transparency == 0 and g.count('PilotPose') == 4)
arm = er.T @ (w.at(w.char['Left Arm'])[0] - w.at(w.char.Torso)[0]); ok('your arms hang normally', np.abs(arm - [-1.5, 0, 0]).max() < 1e-3, arm.round(3)); rig = g.find('R6 Pilot', 1); ok('the R6 rig sits in the jet again', limbs(w, rig) < 1e-3, f'{limbs(w, rig):.5f} studs off')
g.pressPrompt(w.seat.ProximityPrompt); w.run(.3); ok('E gets you in again', w.seat.Occupant is not None and np.abs(w.cam()[0] - e).max() < 1e-3 and g.count('FlightSuit') == 1); g.put(w.char.Humanoid, 'Health', 0); w.run(.1); ok('the camera lets go when the character is gone', g.workspace.CurrentCamera.CameraType.Name == 'Custom')
for name, k in (('imported 100 times smaller', dict(scale=.035)), ('imported turned around', dict(scale=1., turned=180)), ('imported on its side', dict(scale=3.57, turned=90, tip=np.pi / 2))): v = World(**k); ok(name, v.fits() < .02, f'{v.fits():.4f} studs off')
s = yaw(37); v = World(3.57, seat=[40, 60, -15, *s.ravel()], inside=False); ok('the seat can stand anywhere', v.fits() < .02, f'{v.fits():.4f} studs off'); q = v.g.find('R6 Pilot', 1); ok('the rig sits in it, you stand outside', limbs(v, q) < 1e-3 and v.seat.Occupant is None and v.g.count('FlightSuit') == 1)
v = World(); ok('without the 3D file: a hint, a plain jet and the camera', len(list(v.g.warnings.values())) == 1 and v.g.count('StandIn') == 1 and np.abs(v.cam()[0] - v.eye()[0]).max() < 1e-3)
v = World(3.57, r15=True); ok('an R15 character does not break it', v.seat.Occupant is not None and np.abs(v.cam()[0] - v.eye()[0]).max() < 1e-3)
print('all good' if not bad else f'{bad} FAILED'); sys.exit(bad > 0)
