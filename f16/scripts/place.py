"""python place.py out_dir api.json      ->  F16_R6.rbxmx (seat, R6 rig, camera, scripts) and F16_Cockpit.rbxlx (the same in a ready place with a small airfield)
The jet itself comes from F16_Models.glb: the Server script fits it to the seat when the game starts."""
import os, sys, re, json, importlib.util
H = os.path.dirname(os.path.abspath(__file__)); sp = importlib.util.spec_from_file_location('guns_place', H + '/../../ar15-fps/scripts/place.py'); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
from xml.sax.saxutils import escape
O, part, bo, fl, tok, col, vec = P.O, P.part, P.bo, P.fl, P.tok, P.col, P.vec
SRC = H + '/../roblox/src'; I3 = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
ref = lambda s: re.match(r'<Item class="\w+" referent="(R\d+)"', s).group(1)
cf = lambda name, v: P.cframe(v[:3], [v[3:6], v[6:9], v[9:12]]).replace('name="CFrame"', f'name="{name}"')
nums = lambda t: [float(x) for x in re.findall(r'-?\d+\.?\d*', t)]
pose = open(SRC + '/Pose.lua').read(); HRP = nums(re.search(r'TorsoFromEye = CFrame.new\(([^)]*)', pose).group(1)); LIMB = {n: nums(v) for n, v in re.findall(r'\["(\w+ \w+)"\] = CFrame.new\(([^)]*)\)', pose)}
parts = {n: (nums(a), nums(b)) for n, a, b in re.findall(r'(\w+) = \{ center = Vector3.new\(([^)]*)\), size = Vector3.new\(([^)]*)\)', open(SRC + '/Parts.lua').read())}
LOW = min(c[1] - s[1] / 2 for c, s in parts.values()); LIFT = 4.; EYE = (0, LIFT - LOW, 0)                                      # the lowest part of the jet hangs 4 studs above the ground
at = lambda p: [EYE[i] + p[i] for i in range(3)]
OLIVE, SKIN, GREY, DARK = (95, 101, 82), (204, 160, 128), (150, 153, 157), (52, 54, 57)


def rig():
    """a normal R6 rig with all its joints, already sitting: the joints rest and a fixed weld holds every limb"""
    c = at(HRP); one = [1., 0, 0, 0, 1, 0, 0, 0, 1]; A = [-1., 0, 0, 0, 0, 1, 0, 1, 0]; R_ = [0., 0, 1, 0, 1, 0, -1, 0, 0]; L_ = [0., 0, -1, 0, 1, 0, 1, 0, 0]; kids = {}
    def body(n, size, place, color, clear=0, extra='', more='', solid=False): return part(n, [c[i] + place[i] for i in range(3)], size, 'SmoothPlastic', color, r=[place[3:6], place[6:9], place[9:12]], clear=clear, solid=solid, query=False, extra=extra, kids=more).replace('<bool name="Anchored">true</bool>', f'<bool name="Anchored">{"true" if n == "HumanoidRootPart" else "false"}</bool>')
    head = O.item('SpecialMesh', 'Mesh', tok('MeshType', 'MeshType', 'Head') + vec('Scale', (1.25, 1.25, 1.25)))
    kids['Head'] = body('Head', (2, 1, 1), [0, 1.5, 0, *one], SKIN, more=head)
    for n in LIMB: kids[n] = body(n, (1, 2, 1), LIMB[n], OLIVE)
    motor = lambda n, a, b, c0, c1, r, on: lambda: O.item('Motor6D', n, bo('Enabled', on) + f'<Ref name="Part0">{a}</Ref><Ref name="Part1">{b}</Ref>' + cf('C0', [*c0, *r]) + cf('C1', [*c1, *r]) + fl('MaxVelocity', .1))
    T = 'TORSO'; j = [motor('Neck', T, ref(kids['Head']), (0, 1, 0), (0, -.5, 0), A, True)] + [motor(n, T, ref(kids[l]), c0, c1, r, False) for n, l, c0, c1, r in (('Right Shoulder', 'Right Arm', (1, .5, 0), (-.5, .5, 0), R_), ('Left Shoulder', 'Left Arm', (-1, .5, 0), (.5, .5, 0), L_), ('Right Hip', 'Right Leg', (1, -1, 0), (.5, 1, 0), R_), ('Left Hip', 'Left Leg', (-1, -1, 0), (-.5, 1, 0), L_))]
    s = ''.join(f() for f in j) + ''.join(O.item('Weld', 'PilotPose', f'<Ref name="Part0">{T}</Ref><Ref name="Part1">{ref(kids[n])}</Ref>' + cf('C0', LIMB[n]) + cf('C1', [0, 0, 0, *one])) for n in LIMB)
    torso = body('Torso', (2, 2, 1), [0, 0, 0, *one], OLIVE, more=s); torso = torso.replace('TORSO', ref(torso))
    root = body('HumanoidRootPart', (2, 2, 1), [0, 0, 0, *one], GREY, 1, more='@'); rj = O.item('Motor6D', 'RootJoint', f'<Ref name="Part0">{ref(root)}</Ref><Ref name="Part1">{ref(torso)}</Ref>' + cf('C0', [0, 0, 0, *A]) + cf('C1', [0, 0, 0, *A]) + fl('MaxVelocity', .1)); root = root.replace('@', rj)
    hum = O.item('Humanoid', 'Humanoid', tok('RigType', 'HumanoidRigType', 'R6') + tok('DisplayDistanceType', 'HumanoidDisplayDistanceType', 'None') + bo('EvaluateStateMachine', False))
    return O.item('Model', 'R6 Pilot', f'<Ref name="PrimaryPart">{ref(root)}</Ref>', root + torso + ''.join(kids.values()) + hum)


def plain():
    """a simple jet of blocks, only until the real one is imported"""
    G, D = ('Metal', GREY), ('Metal', DARK); wedge = lambda n, c, s, look, r=I3: part(n, at(c), s, *look, r=r, cls='WedgePart', solid=False); b = lambda n, c, s, look, **k: part(n, at(c), s, *look, solid=False, **k); s = ''
    s += b('Floor', (0, -4.1, -1), (4, .2, 14), D) + b('SideL', (-2.2, -3.1, -1), (.4, 2.2, 14), G) + b('SideR', (2.2, -3.1, -1), (.4, 2.2, 14), G) + b('Panel', (0, -2.4, -5), (4, 2.2, .4), D) + b('SeatBack', (0, -1.5, 1.5), (1.9, 4.4, .4), D) + b('SeatPan', (0, -3.3, .2), (1.9, .5, 2.4), D)
    s += b('Nose', (0, -2.7, -13), (3.8, 2.8, 10), G) + b('Tip', (0, -2.9, -20.5), (2.2, 1.8, 5), D) + b('Body', (0, -3, 22), (6, 5.6, 32), G) + b('Intake', (0, -6.2, 4), (4.4, 2.4, 14), G) + b('Nozzle', (0, -2.8, 42), (4.6, 4.6, 8), D, r=P.ALONG, shape='Cylinder')
    s += b('WingL', (-12, -3.9, 24), (18, .5, 12), G) + b('WingR', (12, -3.9, 24), (18, .5, 12), G) + b('StabL', (-8, -3.9, 45), (10, .4, 7), G) + b('StabR', (8, -3.9, 45), (10, .4, 7), G) + wedge('Fin', (0, 6, 37), (.5, 14, 13), G, [[-1, 0, 0], [0, 1, 0], [0, 0, -1]]); return O.item('Model', 'StandIn', '', s)


def cockpit():
    code = lambda f: '<ProtectedString name="Source">' + escape(open(f'{SRC}/{f}.lua').read()) + '</ProtectedString>'; run = lambda f, c: O.item('Script', f, bo('Disabled', False) + tok('RunContext', 'RunContext', c) + code(f))
    seat = part('PilotSeat', at(HRP), (2, 2, 1), clear=1, solid=False, query=False, shadow=False, cls='Seat', extra=bo('CanTouch', False))
    return O.item('Model', 'F16_Cockpit', tok('ModelStreamingMode', 'ModelStreamingMode', 'Persistent'), seat + rig() + plain() + ''.join(O.item('ModuleScript', f, code(f)) for f in ('Settings', 'Pose', 'Parts', 'Jet', 'Rig')) + run('Server', 'Server') + run('Client', 'Client'))


def field():
    """a concrete apron with lines; the jet stands on three yellow jacks, the way real ones do for repairs"""
    y0 = 0; s = part('Grass', (0, -1.2, 0), (900, 2, 900), 'Grass', (92, 112, 66)) + part('Apron', (0, -.6, 10), (260, 1.2, 260), 'Concrete', (158, 157, 150)) + ''.join(part('Joint', (x, .01, 10), (.18, .03, 260), 'Concrete', (120, 119, 114), solid=False) + part('Joint', (0, .012, 10 + x), (260, .03, .18), 'Concrete', (120, 119, 114), solid=False) for x in range(-120, 121, 40))
    s += part('Line', (0, .03, 10), (.8, .05, 180), 'SmoothPlastic', (226, 178, 42), solid=False) + part('Stop', (0, .035, -34), (14, .05, .8), 'SmoothPlastic', (226, 178, 42), solid=False)
    Y = ('Metal', (214, 160, 34)); S = ('Metal', (150, 152, 155))
    for x, y, z in JACKS:
        top = EYE[1] + y; s += part('Jack', (x, top / 2 - .3, z), (top - .6, .55, .55), *S, r=P.UPRIGHT, shape='Cylinder') + part('JackBody', (x, top * .3, z), (top * .6, 1.1, 1.1), *Y, r=P.UPRIGHT, shape='Cylinder') + part('JackPad', (x, top - .25, z), (.5, 1.0, 1.0), *S, r=P.UPRIGHT, shape='Cylinder')
        for a in (90, 210, 330):
            import math; q = math.radians(a); d = (math.cos(q), math.sin(q)); L = 3.; h = top * .5; n = math.hypot(L, h); u = [-d[0] * L / n, h / n, -d[1] * L / n]; w = [-d[1], 0, d[0]]; v = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
            s += part('JackLeg', (x + d[0] * L / 2, h / 2, z + d[1] * L / 2), (.35, n, .35), *Y, r=[[w[i], u[i], v[i]] for i in range(3)]) + part('JackFoot', (x + d[0] * L, .1, z + d[1] * L), (.2, 1.1, 1.1), *S, r=P.UPRIGHT, shape='Cylinder')
    return O.item('Folder', 'Airfield', '', s + part('Start', (-22, .5, -6), (6, 1, 6), clear=1, solid=False, query=False, cls='SpawnLocation', shadow=False, extra='<int name="Duration">0</int>' + bo('Neutral', True)))


JACKS = [(0, -4.4, -11.), (-6.2, -4.45, 26.), (6.2, -4.45, 26.)]                       # where the jacks touch the jet, seen from the eye


def main():
    out = sys.argv[1]; P.E.update(json.load(open(sys.argv[2]))['enums']); wrap = lambda b: '<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" version="4">\n' + b + '</roblox>\n'
    open(out + '/F16_R6.rbxmx', 'w').write(wrap(cockpit())); O.n = 0; b = O.item('Workspace', 'Workspace', bo('StreamingEnabled', False) + fl('Gravity', 196.2) + fl('FallenPartsDestroyHeight', -200), cockpit() + field())
    sky = O.item('Atmosphere', 'Atmosphere', fl('Density', .28) + fl('Offset', .1) + fl('Haze', 1.2) + fl('Glare', .2) + col('Color', (199, 210, 222)) + col('Decay', (106, 122, 140))) + O.item('Sky', 'Sky') + O.item('BloomEffect', 'Bloom', fl('Intensity', .35) + fl('Size', 20) + fl('Threshold', 1.6)) + O.item('SunRaysEffect', 'SunRays', fl('Intensity', .06) + fl('Spread', .7))
    b += O.item('Lighting', 'Lighting', col('Ambient', (52, 56, 62)) + col('OutdoorAmbient', (118, 128, 140)) + fl('Brightness', 3) + fl('EnvironmentDiffuseScale', 1) + fl('EnvironmentSpecularScale', 1) + bo('GlobalShadows', True) + tok('LightingStyle', 'LightingStyle', 'Realistic') + bo('PrioritizeLightingQuality', True) + '<token name="Technology">4</token><string name="TimeOfDay">10:20:00</string>' + fl('GeographicLatitude', 34), sky)
    b += O.item('ReplicatedStorage', 'ReplicatedStorage') + O.item('StarterPlayer', 'StarterPlayer', '', O.item('StarterPlayerScripts', 'StarterPlayerScripts') + O.item('StarterCharacterScripts', 'StarterCharacterScripts')) + O.item('ServerScriptService', 'ServerScriptService') + O.item('ServerStorage', 'ServerStorage') + O.item('StarterGui', 'StarterGui') + O.item('SoundService', 'SoundService')
    open(out + '/F16_Cockpit.rbxlx', 'w').write(wrap(b)); print('place', O.n, 'things; eye', [round(v, 2) for v in EYE], [(f, os.path.getsize(f'{out}/{f}') // 1024) for f in ('F16_R6.rbxmx', 'F16_Cockpit.rbxlx')], 'KB')


if __name__ == '__main__': main()
