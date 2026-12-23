"""The combined place in the stand-in for Roblox, ready to play. Used by test.py and photo.py"""
import os, sys, re, json, struct, tempfile, numpy as np, xml.etree.ElementTree as ET
from lupa.lua54 import LuaRuntime
H = os.path.dirname(os.path.abspath(__file__)); A = H + '/../ar15-fps'; F = H + '/../f16'; sys.path[:0] = [H, A + '/tests']; import game as guns, upload; publish = upload.P
HAND = 'hand' in sys.argv; STRANGE = {'Wheel_Left': 'Gear_Wheel.002', 'Wheel_Nose': 'Gear_Wheel.003', 'Wheel_Right': 'Gear_Wheel.001', 'JDAM_L': 'JDAM.001', 'JDAM_R': 'JDAM.002', 'Gun_Hatch': 'Gun_Hatch.001', 'AIM9X_L': 'Part', 'AIM9X_R': 'Part'} if 'names' in sys.argv else None      # Roblox gives some parts other names


L = LuaRuntime(unpack_returned_tuples=True); g = L.globals(); T = L.table_from; lua = lambda s: g.load(s)()
api = L.execute(open(A + '/tests/roblox_api.lua').read()); more = L.execute(open(F + '/tests/roblox_api.lua').read())
for k in ('classes', 'enums'): [api[k].__setitem__(n, v) for n, v in more[k].items() if api[k][n] is None]
g.apiTable = api; L.execute(open(A + '/tests/fake_roblox.lua').read() + '\n' + open(F + '/tests/extra.lua').read())
V = L.eval('function(v) return Vector3.new(v[1], v[2], v[3]) end'); C = L.eval('function(v) return rawCFrame(table.unpack(v)) end'); refs, later, S = {}, [], []; ENUM = {'Material': 'Material', 'shape': 'PartType', 'Face': 'NormalId', 'RunContext': 'RunContext', 'MeshType': 'MeshType', 'RigType': 'HumanoidRigType'}
def build(node, parent):
    cls = node.get('class'); P = {p.get('name'): p for p in node.find('Properties')}; o = g.new(cls, P['Name'].text, parent); refs[node.get('referent')] = o
    for k, p in P.items():
        t = p.tag; K = {'size': 'Size', 'shape': 'Shape'}.get(k, k)
        if t in ('string', 'ProtectedString'): g.put(o, K, p.text or '')
        elif t == 'Ref': later.append((o, K, p.text))
        elif t == 'bool': g.put(o, K, p.text == 'true')
        elif t in ('float', 'int'): g.put(o, K, float(p.text))
        elif t == 'Vector3': g.put(o, K, V(T([float(c.text) for c in p])))
        elif t == 'CoordinateFrame': g.put(o, K, C(T([float(c.text) for c in p])))
        elif t == 'Color3uint8': v = int(p.text); g.put(o, 'Color', g.Color3.fromRGB(v >> 16 & 255, v >> 8 & 255, v & 255))
        elif t == 'token' and k in ENUM: g.put(o, K, g.enumOf(ENUM[k], int(p.text)))
    if cls == 'Script': S.append(o)
    for c in node.findall('Item'): build(c, o)
for n in ET.parse(H + '/Bodycam_and_F16.rbxlx').getroot().findall('Item'): build(n, None)
MOLD = next(n for n in ET.parse(F + '/roblox/F16_Cockpit.rbxlx').getroot().iter('Item') if n.get('class') == 'Model' and n.find('Properties')[0].text == 'R6 Pilot'); pre = lambda n: [(q.set('referent', 'M' + q.get('referent')), [setattr(r, 'text', 'M' + r.text) for r in q.find('Properties').findall('Ref')]) for q in n.iter('Item')]; pre(MOLD)
shelf = g.new('Folder', 'Shelf', None); build(MOLD, shelf); MOLD = shelf['R6 Pilot']                 # an R6 character to make the player from; the game itself has no pilot
for o, k, r in later: g.put(o, k, refs[r])


def bring(glb, m, scale, at=(0, 0, 0)):
    for n, (c, s, pic) in guns.meshes(glb).items():
        p = g.new('MeshPart', n, m); g.put(p, 'Size', V(T([float(max(x, 1e-3) * scale) for x in s]))); g.put(p, 'CFrame', C(T([*(float(x) for x in c * scale + at), 1, 0, 0, 0, 1, 0, 0, 0, 1])))
        g.put(p, 'Mesh', n)
        if STRANGE and n in STRANGE: g.put(p, 'Name', STRANGE[n])
        if pic: g.skin(p, 'rbxassetid://' + pic)
    return m
jet = g.workspace.F16_Cockpit; seat = jet.PilotSeat; fps = g.game.GetService(g.game, 'ReplicatedStorage').FPS_Guns; set_g, set_j = g.require(fps.Settings), g.require(jet.Settings)
if HAND: bring(A + '/roblox/FPS_Models.glb', g.new('Model', 'FPS_Models', g.workspace), .28); bring(F + '/roblox/F16_Models.glb', g.new('Model', 'F16_Models', g.workspace), 3.57, (300, 5, 8))
else:
    with tempfile.TemporaryDirectory() as t:
        a, b = publish.split(A + '/roblox/FPS_Models.glb', t, 'FPS_Models'), publish.split(F + '/roblox/F16_Models.glb', t, 'F16_Models', 'Pilot_'); cloud = {}
        for i, f in enumerate(a + b): m = g.new('Model', 'Asset', None) if 0 else g.Instance.new('Model'); q = g.Instance.new('Model'); q.Name = 'Scene'; q.Parent = m; bring(f, q, .28 if f in a else 1. + .3 * i, (11. * i, 3, 0)); cloud[101 + i] = m
        g.cloud = T(cloud); set_g.Models = T([101 + i for i in range(len(a))]); set_j.Models = T([101 + len(a) + i for i in range(len(b))]); print('files:', len(a), 'guns,', len(b), 'jet', [round(os.path.getsize(f) / 1e6, 1) for f in a + b], 'MB')
g.char_ = g.newPlayer(MOLD, 20, 3, 105, False); char = g.char_; hum = char.Humanoid; root = char.HumanoidRootPart; g.put(hum, 'FloorMaterial', g.Enum.Material.Concrete); g.put(hum, 'RigType', g.Enum.HumanoidRigType.R6); g.put(root, 'AssemblyLinearVelocity', V(T([0., 0., 0.]))); g.put(g.workspace.CurrentCamera, 'ViewportSize', g.Vector2.new(1280, 720))
xyz = lambda v: np.array([v.X, v.Y, v.Z])
def at(o): v = np.array([*g.where(o).values()]); return v[:3], v[3:].reshape(3, 3)
def run(s):
    for _ in range(int(round(s * 60))): g.frame(1 / 60); g.solve()
ctx = lambda o: o.RunContext.Name
for o in S: (ctx(o) == 'Server') and g.runScript(o, True)
g.solve(); [g.runScript(o, False) for o in S if ctx(o) == 'Client']; cam = g.workspace.CurrentCamera; run(8)
LOOK = L.eval('function(x, y, z, a) return CFrame.new(x, y, z) * CFrame.Angles(0, a, 0) end')
def stand(x, y, z, yaw=0): root.CFrame = C(T([float(x), 3., float(z), 1, 0, 0, 0, 1, 0, 0, 0, 1])); cam.CFrame = LOOK(x, y, z, yaw); run(.1)
