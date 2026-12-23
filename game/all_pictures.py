"""python all_pictures.py file.glb out.jpg [cell]     one sheet with every picture that is inside a 3D file, to look at before it is uploaded"""
import sys, json, struct, numpy as np, cv2
b = open(sys.argv[1], 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); at = 28 + n; C = int(sys.argv[3]) if len(sys.argv) > 3 else 300; cells = []
use = {}
for m in j['materials']:
    p = m.get('pbrMetallicRoughness', {})
    for k, t in (('color', p.get('baseColorTexture')), ('rough', p.get('metallicRoughnessTexture')), ('bumps', m.get('normalTexture')), ('glow', m.get('emissiveTexture'))):
        if t: use.setdefault(j['textures'][t['index']]['source'], f"{m['name']} {k}")
for i, im in enumerate(j['images']):
    v = j['bufferViews'][im['bufferView']]; o = at + v.get('byteOffset', 0); a = cv2.imdecode(np.frombuffer(b[o:o + v['byteLength']], np.uint8), cv2.IMREAD_UNCHANGED); a = a if a.ndim == 3 else cv2.cvtColor(a, cv2.COLOR_GRAY2BGR); h, w = a.shape[:2]
    a = a.astype(np.float32); a = a[..., :3] * (a[..., 3:] / 255) + 90 * (1 - a[..., 3:] / 255) if a.shape[2] == 4 else a
    f = C / max(h, w); a = cv2.resize(a, (max(1, round(w * f)), max(1, round(h * f))), interpolation=cv2.INTER_AREA); c = np.full((C + 22, C + 6, 3), 40, np.uint8); c[:a.shape[0], :a.shape[1]] = a.clip(0, 255); cv2.putText(c, f'{i + 1} {use.get(i, im.get("name", "?"))} {w}'[:44], (3, C + 15), 0, .38, (255, 255, 255), 1, cv2.LINE_AA); cells.append(c)
k = int(np.ceil(np.sqrt(len(cells) * 1.5))); cells += [np.full_like(cells[0], 40)] * (-len(cells) % k); cv2.imwrite(sys.argv[2], np.vstack([np.hstack(cells[r:r + k]) for r in range(0, len(cells), k)]), [1, 88]); print(len(j['images']), 'pictures')
