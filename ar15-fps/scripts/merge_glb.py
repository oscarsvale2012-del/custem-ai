"""python merge_glb.py out.glb a.glb b.glb ...   puts several 3D files into one, so that there is only one import. A name that is already there is left out (both guns share the same arms).
Roughness and metal travel together in one picture, in its green and blue. Blender fills the unused red with white, which makes bright red pictures: here red becomes a copy of green."""
import sys, os, io, json, struct


def read(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return json.loads(b[20:20 + n]), b[28 + n:]


def neutral(j, data, swap=None):
    """no red data pictures. swap = { name: file } puts another picture in the place of one that is there. Returns the bytes of every picture that changes: { bufferView: bytes }"""
    from PIL import Image, ImageChops, ImageStat
    new = {}
    for m in j.get('materials', []):
        t = m.get('pbrMetallicRoughness', {}).get('metallicRoughnessTexture')
        if t is None: continue
        assert 'occlusionTexture' not in m, m['name']                      # that one would need the red
        v = j['images'][j['textures'][t['index']]['source']]['bufferView']
        if v in new: continue
        b = j['bufferViews'][v]; a = b.get('byteOffset', 0); p = Image.open(io.BytesIO(data[a:a + b['byteLength']])); kind = p.format; r, g, b_ = p.convert('RGB').split()
        if ImageStat.Stat(ImageChops.difference(r, g)).mean[0] < 4: continue                                                     # done before
        o = io.BytesIO(); Image.merge('RGB', (g, g, b_)).save(o, kind, **(dict(quality=93, subsampling=0) if kind == 'JPEG' else dict(optimize=True))); new[v] = o.getvalue()
    for i in j.get('images', []):
        f = (swap or {}).get(i['name'].replace('.png', ''))
        if f: assert f.endswith('.png') and i['mimeType'] == 'image/png', f; new[i['bufferView']] = open(f, 'rb').read()
    return new


def merge(target, files, want=None, swap=None):
    """want = only these names"""
    out = {'asset': {'version': '2.0', 'generator': 'custem-ai'}, 'scene': 0, 'scenes': [{'name': os.path.basename(target)[:-4], 'nodes': []}], 'buffers': [{}]}; blob = bytearray(); names = set(); ext = set()
    keys = ('bufferViews', 'accessors', 'images', 'samplers', 'textures', 'materials', 'meshes', 'nodes')
    for k in keys: out[k] = []
    for f in files:
        j, data = read(f); o = {}; new = neutral(j, data, swap)
        ext |= set(j.get('extensionsUsed', []))
        used = {k: set() for k in keys}                                   # copy only what the kept nodes need
        nodes = [i for i, n in enumerate(j['nodes']) if n['name'] not in names and (want is None or n['name'] in want)]; assert not any('children' in j['nodes'][i] for i in nodes); used['nodes'] = set(nodes)

        def tex(d):
            for k, v in d.items():
                if isinstance(v, dict): (used['textures'].add(v['index']) if 'index' in v else None); tex(v)
        for i in nodes: used['meshes'].add(j['nodes'][i]['mesh'])
        for i in used['meshes']:
            for p in j['meshes'][i]['primitives']: used['accessors'] |= {*p['attributes'].values(), p['indices']}; used['materials'].add(p['material'])
        for i in used['materials']: tex(j['materials'][i])
        for i in used['textures']: used['images'].add(j['textures'][i]['source']); used['samplers'].add(j['textures'][i]['sampler'])
        used['bufferViews'] = {j['accessors'][i]['bufferView'] for i in used['accessors']} | {j['images'][i]['bufferView'] for i in used['images']}
        for k in keys: o[k] = {i: len(out[k]) + n for n, i in enumerate(sorted(used[k]))}

        def retex(d):
            return {k: (lambda w: {**w, 'index': o['textures'][w['index']]} if 'index' in w else w)(retex(v)) if isinstance(v, dict) else v for k, v in d.items()}
        for i in sorted(used['bufferViews']):
            v = dict(j['bufferViews'][i]); a = v.get('byteOffset', 0)
            while len(blob) % 4: blob.append(0)
            b = new.get(i) or data[a:a + v['byteLength']]; v['byteOffset'], v['buffer'], v['byteLength'] = len(blob), 0, len(b); blob += b; out['bufferViews'].append(v)
        for i in sorted(used['accessors']): out['accessors'].append({**j['accessors'][i], 'bufferView': o['bufferViews'][j['accessors'][i]['bufferView']]})
        for i in sorted(used['images']): out['images'].append({**j['images'][i], 'bufferView': o['bufferViews'][j['images'][i]['bufferView']]})
        for i in sorted(used['samplers']): out['samplers'].append(j['samplers'][i])
        for i in sorted(used['textures']): out['textures'].append({**j['textures'][i], 'source': o['images'][j['textures'][i]['source']], 'sampler': o['samplers'][j['textures'][i]['sampler']]})
        for i in sorted(used['materials']): out['materials'].append(retex(j['materials'][i]))
        for i in sorted(used['meshes']):
            m = json.loads(json.dumps(j['meshes'][i]))
            for p in m['primitives']: p['attributes'] = {k: o['accessors'][v] for k, v in p['attributes'].items()}; p['indices'] = o['accessors'][p['indices']]; p['material'] = o['materials'][p['material']]
            out['meshes'].append(m)
        for i in nodes: out['scenes'][0]['nodes'].append(len(out['nodes'])); out['nodes'].append({**j['nodes'][i], 'mesh': o['meshes'][j['nodes'][i]['mesh']]}); names.add(j['nodes'][i]['name'])
    if ext: out['extensionsUsed'] = sorted(ext)
    while len(blob) % 4: blob.append(0)
    out['buffers'][0]['byteLength'] = len(blob); t = json.dumps(out, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
    with open(target, 'wb') as w: w.write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(blob)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(blob), 0x004E4942) + blob)
    print(target, len(out['nodes']), 'models', len(out['images']), 'pictures', round((28 + len(t) + len(blob)) / 1e6, 1), 'MB')


if __name__ == '__main__':
    merge(sys.argv[1], sys.argv[2:])
