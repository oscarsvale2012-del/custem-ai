"""python test.py [hand]     plays the combined place in the stand-in for Roblox: walk, shoot the guns, get into the jet, fire its weapons, get out, shoot again.
Without `hand` the 3D files arrive in pieces, the way publish.py uploads them; with `hand` they were imported in Studio."""
import sys
from world import *
bad = 0
def ok(what, cond, note=''):
    global bad; bad += not cond; print('PASS' if cond else 'FAIL', what, note, flush=True)


w = [str(x) for x in g.warnings.values()]; ok('no warnings except the first tries that failed', all('did not load (try 1)' in x for x in w), [x[:90] for x in w[:4]])
view = lambda: g.count('Viewmodel') > 0; parts = {k: xyz(v.center) for k, v in g.require(jet.Parts).items()}; pose = g.require(jet.Pose)
sp, sr = at(seat); eye = sp - sr @ xyz(pose.TorsoFromEye.Position); J = g.workspace.F16_Jet
d = max(np.abs(at(J[n])[0] - eye - sr @ c).max() for n, c in parts.items() if g.count(n)); ok('the whole jet is there and every part is in its place', d < .02 and len(J.GetChildren(J)) == len(parts), f'{len(J.GetChildren(J))} parts, {d:.4f} studs off'); ok('the jet looks away from the range', (sr @ [0, 0, -1])[2] > .99)
low = min((at(J[n])[0] - xyz(J[n].Size) / 2)[1] for n in parts); ok('it stands on its three wheels', all(abs((at(J[n])[0] - xyz(J[n].Size) / 2)[1] + .04) < .06 for n in ('Wheel_Nose', 'Wheel_Left', 'Wheel_Right')) and min((at(J[n])[0] - xyz(J[n].Size) / 2)[1] for n in parts if not n.startswith(('Wheel', 'Gear'))) > 1.5, f'{low:.2f} studs')
ok('you start on foot, with the rifle', hum.SeatPart is None and view()); shots = lambda: g.shots
g.watchShots(fps.Shot) if 0 else None
def fire(s=.5): n = len(g.sounds); g.press('MouseButton1'); run(s); g.release('MouseButton1'); run(.3); return len(g.sounds) - n
stand(0, 4.5, -4); run(3); ok('inside the range the rifle shoots', fire() > 3); g.press('Two', True); run(3); ok('the Deagle too', fire(.1) >= 1); n = g.count('Shard'); stand(0, 4.5, -20, np.pi / 2); g.lookAt(-5.72, 5.5, -22); g.frame(1 / 60); fire(.1); ok('glass still breaks', g.count('Shard') > n + 20, g.count('Shard') - n)
stand(84, 4.5, 60); ok('beside the jet there is a prompt', seat.ProximityPrompt.Enabled); g.pressPrompt(seat.ProximityPrompt); run(.6); ok('E: you sit in the jet, first person', hum.SeatPart is not None and np.abs(at(cam)[0] - eye).max() < .05 and abs(cam.FieldOfView - 80) < .5); ok('the Deagle is put away', not view())
k = len(g.sent) if g.sent else 0; h0 = at(J.Gun_Hatch)[1]; n = len(g.sounds); g.press('MouseButton1'); run(1); a = np.degrees(np.arccos(np.clip((np.trace(h0.T @ at(J.Gun_Hatch)[1]) - 1) / 2, -1, 1))); ok('left mouse: only the jet gun fires', a > 60 and len(g.sounds) - n > 12 and not view(), f'hatch {a:.0f} degrees'); g.release('MouseButton1'); run(1)
g.press('F', True); run(4); hit = [t for t in g.workspace.GetDescendants(g.workspace).values() if t.Name == 'JetTarget' and t.GetAttribute(t, 'Gone')]; ok('F: a missile hits a box on the field', len(hit) == 1 and xyz(hit[0].GetPivot(hit[0]).Position)[2] > 400); g.lua_ = None
g.press('R', True); g.press('One', True); run(1); ok('gun keys do nothing in the seat', not view()); g.jump(hum); run(1.2); ok('jump: you are out and hold a gun again', hum.SeatPart is None and view() and cam.CameraType.Name == 'Custom'); stand(0, 4.5, -4); run(3); ok('and it shoots', fire() >= 1)
words = ('blood', 'gore', 'wound', 'bleed', 'corpse'); src = open(H + '/Bodycam_and_F16.rbxlx').read().lower(); ok('no blood words, nothing that hurts in the jet', not any(x in src for x in words) and 'takedamage' not in open(F + '/roblox/src/Weapons.lua').read().lower() and set_g.HurtPlayers is False, set_g.HurtPlayers)
print('all good' if not bad else f'{bad} FAILED'); sys.exit(bad > 0)
