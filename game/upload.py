"""Uploads the 3D files of the guns and the jet to Roblox and puts the finished place into a game that already exists, over Roblox Open Cloud:
python upload.py place_id [saved|published]        saved = only you see it in Studio (File > version history), published = players get it
The key (Creator Dashboard > API keys; assets: read + write, universe-places: write for this one game) goes in the header x-api-key: from ROBLOX_KEY, or added by the network in front of this script.
What is uploaded already is remembered in uploaded.json and not sent twice. Sounds are not uploaded."""
import sys, os, time, json, tempfile, hashlib, importlib.util
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../ar15-fps/scripts'); sp = importlib.util.spec_from_file_location('guns_publish', H + '/../ar15-fps/scripts/publish.py'); P = importlib.util.module_from_spec(sp); sp.loader.exec_module(P)
FILES = {'FPS_Models': H + '/../ar15-fps/roblox/FPS_Models.glb', 'F16_Models': H + '/../f16/roblox/F16_Models.glb'}


def filled(x, name, ids):
    """writes the numbers of the uploaded files into the right Settings of the place"""
    a = f'imported {name}.glb by hand\n\tModels = {{}},'; assert x.count(a) == 1, name; return x.replace(a, f'imported {name}.glb by hand\n\tModels = {{ {", ".join(map(str, ids))} }},')


def again(f, k, creator):
    """Roblox sometimes answers `Unknown Error` for a file that goes in fine a moment later"""
    for t in (10, 30, 60, 0):
        try: return P.upload(f, k, 'Model', 'model/gltf-binary', creator)
        except SystemExit as e:
            if 'Unknown Error' not in str(e) or not t: raise
            print('  ', k, 'did not go in, next try in', t, 's', flush=True); time.sleep(t * P.PAUSE)


def post(path, x):
    """`Server is busy`: the game may still be open in Studio; wait and ask again, about 5 minutes long"""
    for t in (45,) * 7 + (0,):
        try: return P.call('POST', path, x, 'application/xml')
        except SystemExit as e:
            if not any(q in str(e) for q in ('Server is busy', 'HTTP 500', 'HTTP 502', 'HTTP 503', 'HTTP 504')) or not t: raise
            print('   Roblox is busy (is the game open in Studio? close it), next try in', t, 's |', str(e)[-90:], flush=True); time.sleep(t * P.PAUSE)


def main():
    place = int(sys.argv[1]); mode = 'Published' if 'published' in sys.argv[2:] else 'Saved'; memo = os.environ.get('MEMO', H + '/uploaded.json'); done = json.load(open(memo)) if os.path.exists(memo) else {}
    universe = P.call('GET', f'/universes/v1/places/{place}/universe')['universeId']; u = P.call('GET', f'/cloud/v2/universes/{universe}'); creator = dict(userId=u['user'].split('/')[1]) if u.get('user') else dict(groupId=u['group'].split('/')[1])
    print('game', u.get('displayName'), '| owner', *creator, '| visible:', u.get('visibility'), flush=True); x = open(H + '/Bodycam_and_F16.rbxlx').read()
    with tempfile.TemporaryDirectory() as tmp:
        for name, glb in FILES.items():
            ids = []
            for f in P.split(glb, tmp, name, 'Pilot_'):
                k = os.path.basename(f)[:-4]; h = hashlib.sha1(open(f, 'rb').read()).hexdigest()[:12] + ' ' + '.'.join(creator.values())
                if done.get(k, [0, 0])[1] != h: done[k] = [again(f, k, creator), h]; json.dump(done, open(memo, 'w'), indent=1)
                ids.append(done[k][0])
            x = filled(x, name, ids)
    v = post(f'/universes/v1/{universe}/places/{place}/versions?versionType={mode}', x.encode()); print(mode, 'version', v.get('versionNumber'), f'https://www.roblox.com/games/{place}')


if __name__ == '__main__': main()
