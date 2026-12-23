"""python finish.py F16_Models.glb      the last step after export_game.py: makes the 3D file the way real Roblox wants it. Running it twice changes nothing.
1. Roblox names a part after its mesh, not after its node: both get the same name. (Before, Roblox called the wheels Gear_Wheel.001 and so on, and the game did not find them.)
2. No glow pictures: Roblox shows such a part without any picture. The game lights the screens itself, see Jet.lua; for that the pictures of the screens and of the HUD come along on two small cards.
3. Painted skin is paint: with metal in it, Roblox mirrors the blue sky and the grey jet turns blue.
Writes src/Screens.lua: where every screen is, and its piece of the picture."""
import sys, os, io, re, json, struct, numpy as np
from PIL import Image
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../../ar15-fps/scripts'); import merge_glb
SKIN = re.compile(r'^(Body_|Skin_).*_m$'); METAL = 20


def array(j, data, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]
    return np.frombuffer(data, {5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']], a['count'] * n, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, n)


def islands(j, data, name):
    """the flat pieces of a mesh: corners and picture places"""
    nd = next(n for n in j['nodes'] if n['name'] == name); p = j['meshes'][nd['mesh']]['primitives'][0]; P = array(j, data, p['attributes']['POSITION']).astype(float) + nd.get('translation', [0, 0, 0]); U = array(j, data, p['attributes']['TEXCOORD_0']).astype(float); I = array(j, data, p['indices']).reshape(-1, 3).astype(int)
    key = np.unique(P.round(5), axis=0, return_inverse=True)[1].ravel(); up = np.arange(key.max() + 1)
    def top(x):
        while up[x] != x: x = up[x]
        return x
    for a, b, c in key[I]: r = top(a); up[top(b)] = r; up[top(c)] = r
    lab = np.array([top(x) for x in key]); return [(P[lab == l], U[lab == l]) for l in np.unique(lab)]


def main():
    f = sys.argv[1]; j, data = merge_glb.read(f); src = H + '/../roblox/src'; mats = {m['name']: m for m in j['materials']}
    for n in j['nodes']: j['meshes'][n['mesh']]['name'] = n['name']
    assert len({n['mesh'] for n in j['nodes']}) == len(j['nodes'])
    for m in ('Screens', 'HUD'): mats[m].pop('emissiveFactor', None); mats[m].pop('emissiveTexture', None)
    old = {n['name']: n for n in j['nodes']}; smoke = old['Fx_Smoke']; index = {m['name']: i for i, m in enumerate(j['materials'])}
    for i, (card, m) in enumerate((('Fx_Screens', 'Screens'), ('Fx_HUD', 'HUD'))):
        if card in old: continue
        p = j['meshes'][smoke['mesh']]['primitives'][0]; j['meshes'].append({'name': card, 'primitives': [{**p, 'material': index[m]}]}); t = smoke.get('translation', [0, 0, 0]); j['nodes'].append({'name': card, 'mesh': len(j['meshes']) - 1, 'translation': [t[0] + .1 * (i + 1), t[1], t[2]]})
    swap = {}
    for im in j['images']:
        if not SKIN.match(im['name']): continue
        v = j['bufferViews'][im['bufferView']]; a = v.get('byteOffset', 0); r, g, b = Image.open(io.BytesIO(data[a:a + v['byteLength']])).convert('RGB').split(); q = np.asarray(b)
        if np.median(q) <= METAL + 6: continue
        q = np.where(q < 150, np.minimum(q, METAL), q).astype(np.uint8); o = io.BytesIO(); Image.merge('RGB', (r, g, Image.fromarray(q))).save(o, 'JPEG', quality=93, subsampling=0); swap[im['bufferView']] = o.getvalue(); print('paint, not metal:', im['name'])
    # ---- write it again
    blob = bytearray()
    for i, v in enumerate(j['bufferViews']):
        while len(blob) % 4: blob.append(0)
        a = v.get('byteOffset', 0); b = swap.get(i) or data[a:a + v['byteLength']]; v['byteOffset'], v['byteLength'] = len(blob), len(b); blob += b
    while len(blob) % 4: blob.append(0)
    j['scenes'][0]['nodes'] = list(range(len(j['nodes']))); j['buffers'] = [{'byteLength': len(blob)}]; head = json.dumps(j, separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4)
    open(f, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(head) + len(blob)) + struct.pack('<I4s', len(head), b'JSON') + head + struct.pack('<I4s', len(blob), b'BIN\0') + blob); data = bytes(blob)
    # ---- from the file to studs seen from the eye: the plan of a part that is far away and one that is near gives scale and place
    text = open(src + '/Parts.lua').read(); plan = {n: np.array([float(x) for x in c.split(',')]) for n, c in re.findall(r'^\t(\w+) = \{ center = Vector3.new\(([^)]*)\)', text, re.M)}
    def middle(n): nd = next(q for q in j['nodes'] if q['name'] == n); a = j['accessors'][j['meshes'][nd['mesh']]['primitives'][0]['attributes']['POSITION']]; return (np.array(a['min']) + a['max']) / 2 + nd.get('translation', [0, 0, 0])
    A, B = 'Body_FrontL', 'Tail_FinR'; k = np.linalg.norm(plan[A] - plan[B]) / np.linalg.norm(middle(A) - middle(B)); off = plan[A] - middle(A) * k; assert max(np.abs(middle(n) * k + off - c).max() for n, c in plan.items()) < .02
    for card in ('Fx_Screens', 'Fx_HUD'):
        if card not in plan: c = middle(card) * k + off; text = text.rstrip()[:-1] + f"\t{card} = {{ center = Vector3.new({', '.join('%.4f' % x for x in c)}), size = Vector3.new(0.4000, 0.4000, 0.0000) }},\n}}\n"
    open(src + '/Parts.lua', 'w').write(text); rows = []
    for mesh, card in (('Cockpit_Screens', 'Fx_Screens'), ('HUD_Symbols', 'Fx_HUD')):
        for P, U in islands(j, data, mesh):
            P = P * k + off; M = np.c_[U, np.ones(len(U))]; X = np.linalg.lstsq(M, P, rcond=None)[0]; assert np.abs(M @ X - P).max() < .02, (mesh, np.abs(M @ X - P).max())        # flat, and the picture lies on it (a few screens lean a little: at most 0.02 studs)
            (u0, v0), (u1, v1) = U.min(0), U.max(0); right, down = X[0] * (u1 - u0), X[1] * (v1 - v0); w, h = np.linalg.norm(right), np.linalg.norm(down); assert abs(right @ down) / w / h < .12; c = np.array([(u0 + u1) / 2, (v0 + v1) / 2, 1]) @ X
            r = right / w; u = -down / h; u -= r * (u @ r); u /= np.linalg.norm(u); assert np.cross(r, u) @ -c > 0, 'mirrored'                                                                                           # it looks at the pilot
            rows.append((w * h, card, c, r, u, (w, h), (u0, v0, u1, v1)))
    st = lambda v: ', '.join('%.4f' % x for x in v); L = ['-- made by scripts/finish.py: every screen: its middle, its right and its up (studs, seen from the eye of the pilot), its size, and its piece of the picture (left, top, right, bottom)', 'return {']
    for _, card, c, r, u, s, uv in sorted(rows, key=lambda q: -q[0]): L.append(f'\t{{ picture = "{card}", at = Vector3.new({st(c)}), right = Vector3.new({st(r)}), up = Vector3.new({st(u)}), size = Vector2.new({st(s)}), from = Vector2.new({st(uv[:2])}), to = Vector2.new({st(uv[2:])}) }},')
    open(src + '/Screens.lua', 'w').write('\n'.join(L + ['}']) + '\n'); print(len(rows), 'screens,', len(j['nodes']), 'parts,', round(os.path.getsize(f) / 1e6, 1), 'MB')


if __name__ == '__main__': main()
