"""Uploads the 3D files to Roblox and puts the finished place into a game that already exists, over Roblox Open Cloud:
python publish.py game_dir place_id [saved|published] [--sounds]
The key (Creator Dashboard > API keys; rights: assets read + write, universe-places write for this one game) is sent in the header x-api-key: from ROBLOX_KEY if it is set,
otherwise something in front of this script has to add it. What is uploaded already is remembered in <game_dir>/uploaded.json and not sent twice."""
import sys, os, json, time, uuid, struct, tempfile, hashlib, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import merge_glb
API = os.environ.get('ROBLOX_API', 'https://apis.roblox.com'); LIMIT = 19_000_000                       # Roblox takes 20 MB per file


PAUSE = float(os.environ.get('ROBLOX_PAUSE', 1))                       # only the test makes this shorter


def call(method, path, body=None, kind=None):
    h = {'User-Agent': 'publish.py'}
    if kind: h['Content-Type'] = kind
    if os.environ.get('ROBLOX_KEY'): h['x-api-key'] = os.environ['ROBLOX_KEY']
    for t in (2, 5, 12, 25, 0):
        try:
            with urllib.request.urlopen(urllib.request.Request(API + path, body, h, method=method), timeout=180) as r: return json.loads(r.read() or b'{}')
        except urllib.error.HTTPError as e:
            text = e.read().decode(errors='replace')[:600]
            if e.code not in (429, 500, 502, 503, 504) or not t or (method == 'POST' and e.code != 429): raise SystemExit(f'{method} {path}: HTTP {e.code} {text}')
        time.sleep(t * PAUSE)


def upload(path, name, sort, mime, creator):
    """one file -> its number"""
    b = uuid.uuid4().hex; q = json.dumps(dict(assetType=sort, displayName=name[:50], description='Made for the bodycam range', creationContext=dict(creator=creator)))
    body = (f'--{b}\r\nContent-Disposition: form-data; name="request"\r\nContent-Type: application/json\r\n\r\n{q}\r\n--{b}\r\nContent-Disposition: form-data; name="fileContent"; filename="{os.path.basename(path)}"\r\n'
            f'Content-Type: {mime}\r\n\r\n').encode() + open(path, 'rb').read() + f'\r\n--{b}--\r\n'.encode()
    op = call('POST', '/assets/v1/assets', body, f'multipart/form-data; boundary={b}')
    for i in range(90):
        if op.get('done'): break
        time.sleep(min(2 + i, 6) * PAUSE); op = call('GET', '/assets/v1/operations/' + (op.get('operationId') or op['path'].split('/')[-1]))
    if 'response' not in op: raise SystemExit(f'{name}: {json.dumps(op)[:500]}')
    r = op['response']; print(f'  {name} -> {r["assetId"]}', (r.get('moderationResult') or {}).get('moderationState', ''), flush=True); return int(r['assetId'])


def split(glb, out, name='FPS_Models', skip='-'):
    """parts of the 3D file below the limit; meshes that share pictures stay together. skip = names that start like this stay at home"""
    j, _ = merge_glb.read(glb); size = lambda v: j['bufferViews'][v]['byteLength']; groups = {}
    for n in j['nodes']:
        if n['name'].startswith(skip): continue
        pics, geo = set(), 0
        for p in j['meshes'][n['mesh']]['primitives']:
            geo += sum(size(j['accessors'][a]['bufferView']) for a in (*p['attributes'].values(), p['indices'])); stack = [j['materials'][p['material']]]
            while stack:
                d = stack.pop()
                if 'index' in d: pics.add(j['textures'][d['index']]['source'])
                stack += [v for v in d.values() if isinstance(v, dict)]
        g = groups.setdefault(frozenset(pics), [0, []]); g[0] += geo; g[1].append(n['name'])
    bins = []
    for pics, (geo, names) in sorted(groups.items(), key=lambda q: -(q[1][0] + sum(size(j['images'][i]['bufferView']) for i in q[0]))):
        w = geo + sum(size(j['images'][i]['bufferView']) for i in pics) + 1500 * len(names)
        b = next((b for b in bins if b[0] + w < LIMIT), None)
        if not b: b = [0, []]; bins.append(b)
        b[0] += w; b[1] += names
    files = []
    for i, (_, names) in enumerate(bins):
        f = os.path.join(out, f'{name}_{i + 1}.glb'); merge_glb.merge(f, [glb], set(names)); assert os.path.getsize(f) < 20_000_000, f; files.append(f)
    return files


def main():
    game, place = sys.argv[1], int(sys.argv[2]); mode = 'Published' if 'published' in sys.argv[3:] else 'Saved'
    memo = os.path.join(game, 'uploaded.json'); done = json.load(open(memo)) if os.path.exists(memo) else {}
    universe = call('GET', f'/universes/v1/places/{place}/universe')['universeId']; u = call('GET', f'/cloud/v2/universes/{universe}')
    creator = dict(userId=u['user'].split('/')[1]) if u.get('user') else dict(groupId=u['group'].split('/')[1])
    print('game', u.get('displayName'), '| owner', *creator, '| visible:', u.get('visibility'))

    def once(path, name, sort, mime):
        k = sort + ' ' + name; h = hashlib.sha1(open(path, 'rb').read()).hexdigest()[:12] + ' ' + '.'.join(creator.values())
        if done.get(k, [0, 0])[1] != h: done[k] = [upload(path, name, sort, mime, creator), h]; json.dump(done, open(memo, 'w'), indent=1)
        return done[k][0]
    with tempfile.TemporaryDirectory() as tmp:
        ids = [once(f, os.path.basename(f)[:-4], 'Model', 'model/gltf-binary') for f in split(os.path.join(game, 'FPS_Models.glb'), tmp)]
    x = open(os.path.join(game, 'Bodycam_Range.rbxlx')).read(); assert x.count('Models = {},') == 1
    x = x.replace('Models = {},', 'Models = { ' + ', '.join(map(str, ids)) + ' },')
    if '--sounds' in sys.argv:                                                   # fills only the empty lines of Settings.Sounds
        for f in sorted(os.listdir(os.path.join(game, 'sounds/World'))):
            n = f[:-4]; assert x.count(f'\t{n} = 0,') == 1, n
            x = x.replace(f'\t{n} = 0,', f'\t{n} = {once(os.path.join(game, "sounds/World", f), n, "Audio", "audio/wav")},')
    v = call('POST', f'/universes/v1/{universe}/places/{place}/versions?versionType={mode}', x.encode(), 'application/xml')
    print(mode, 'version', v.get('versionNumber'), f'https://www.roblox.com/games/{place}')


if __name__ == '__main__':
    main()
