"""Builds the game for the tests: the place file as it is, plus the 3D file the way Roblox imports it."""
import os, re, json, struct, numpy as np, xml.etree.ElementTree as ET
from lupa.lua54 import LuaRuntime
H = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.join(H, '../roblox')


def meshes(glb):
    """name -> (middle, size, picture) of every mesh of a .glb"""
    b = open(glb, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); out = {}
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        t = nd.get('translation', [0, 0, 0]); assert 'rotation' not in nd and 'scale' not in nd, nd
        a = [j['accessors'][p['attributes']['POSITION']] for p in j['meshes'][nd['mesh']]['primitives']]
        lo, hi = np.min([q['min'] for q in a], 0) + t, np.max([q['max'] for q in a], 0) + t
        m = j['materials'][j['meshes'][nd['mesh']]['primitives'][0]['material']]; x = m['pbrMetallicRoughness'].get('baseColorTexture')
        out[nd['name']] = ((lo + hi) / 2, hi - lo, j['images'][j['textures'][x['index']]['source']]['name'] if x else '')
    return out


def world(imported=True, turned=0, scale=.28, at=(0, 4.5, -4), blood=False):
    L = LuaRuntime(unpack_returned_tuples=True); g = L.globals()
    g.apiTable = L.execute(open(H + '/roblox_api.lua').read()); L.execute(open(H + '/fake_roblox.lua').read())
    E = L.eval('function(v) return Vector3.new(v[1], v[2], v[3]) end'); C = L.eval('function(v) return rawCFrame(table.unpack(v)) end'); table = L.table_from
    scripts = []
    ENUM = {'Material': 'Material', 'shape': 'PartType', 'Face': 'NormalId', 'RunContext': 'RunContext'}

    def build(node, parent):
        cls = node.get('class'); P = {p.get('name'): p for p in node.find('Properties')}
        o = g.new(cls, P['Name'].text, parent)
        for k, p in P.items():
            t = p.tag
            if t == 'string' or t == 'ProtectedString': g.put(o, k, p.text or '')
            elif t == 'bool': g.put(o, k, p.text == 'true')
            elif t in ('float', 'int'): g.put(o, k, float(p.text))
            elif t == 'Vector3': g.put(o, {'size': 'Size'}.get(k, k), E(table([float(c.text) for c in p])))
            elif t == 'CoordinateFrame': g.put(o, k, C(table([float(c.text) for c in p])))
            elif t == 'Color3uint8': v = int(p.text); g.put(o, 'Color', g.Color3.fromRGB(v >> 16 & 255, v >> 8 & 255, v & 255))
            elif t == 'token' and k in ENUM: g.put(o, {'shape': 'Shape'}.get(k, k), g.enumOf(ENUM[k], int(p.text)))
        if cls == 'Script': scripts.append((P['Name'].text, o))
        for c in node.findall('Item'): build(c, o)
    for n in ET.parse(GAME + '/Bodycam_Range.rbxlx').getroot().findall('Item'):
        build(n, None)
    def bring(m, part=0, parts=1):
        a = np.radians(turned); R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
        for i, (n, (c, s, pic)) in enumerate(meshes(GAME + '/FPS_Models.glb').items()):   # some settings of the importer turn everything around: the mesh inside is turned, the part itself is not
            if i % parts != part: continue
            p = g.new('MeshPart', n, m); q = np.abs(R @ s); g.put(p, 'Mesh', n)
            g.put(p, 'Size', E(table([float(max(x, 1e-3) * scale) for x in q]))); g.put(p, 'CFrame', C(table([*map(float, R @ c * scale), 1, 0, 0, 0, 1, 0, 0, 0, 1])))
            if pic: g.skin(p, 'rbxassetid://' + pic)
        return m
    folder = g.game.GetService(g.game, 'ReplicatedStorage').FPS_Guns; settings = g.require(folder.Settings)
    if imported == 'cloud':                                              # uploaded with publish.py: the game loads them by itself
        settings.Models = table([101, 102, 103, 104]); g.cloud = table({101 + i: bring(g.new('Model', 'Asset', None), i, 4) for i in range(4)})
    elif imported: bring(g.new('Model', 'FPS_Models', g.workspace))
    if blood:                                                            # the 3D file has no blood pictures; the scripts can still show them, so they are tested with made-up ones
        for n in ('blood_splat1', 'blood_splat2', 'blood_splat3', 'blood_spray1', 'blood_spray2', 'blood_drip1', 'blood_pool1', 'blood_stain1', 'blood_mist', 'wound1', 'wound2'): g.skin(g.new('MeshPart', 'Pic_' + n, g.workspace), 'rbxassetid://' + n)
        settings.Blood = 'Realistic'
    g.enter(*at)
    S = dict(scripts)
    g.watchShots(folder.Shot)
    g.runScript(S['Server'], True)
    return L, g, settings, folder, lambda: g.runScript(S['Client'], False)
