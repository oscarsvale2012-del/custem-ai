"""Plays Roblox's upload service on this computer and lets publish.py talk to it."""
import http.server, threading, json, re, os, sys, subprocess, tempfile, shutil, struct
H = os.path.dirname(os.path.abspath(__file__)); G = H + '/../roblox'; got = []; polls = {}


class Roblox(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass

    def say(s, d, code=200): b = json.dumps(d).encode(); s.send_response(code); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)

    def do_GET(s):
        assert s.headers['x-api-key'] == 'test'
        if s.path == '/universes/v1/places/77/universe': return s.say(dict(universeId=55))
        if s.path == '/cloud/v2/universes/55': return s.say(dict(user='users/9', displayName='Test', visibility='PRIVATE'))
        i = s.path.split('/')[-1]; polls[i] = polls.get(i, 0) + 1
        if polls[i] == 1: return s.say({}, 503)
        s.say(dict(done=True, response=dict(assetId=str(1000 + int(i)))) if polls[i] > 2 else dict(path='operations/' + i))

    def do_POST(s):
        b = s.rfile.read(int(s.headers['Content-Length'])); got.append((s.path, s.headers['Content-Type'], b))
        s.say(dict(path=f'operations/{len(got)}', operationId=str(len(got))) if 'assets' in s.path else dict(versionNumber=3))


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Roblox); threading.Thread(target=srv.serve_forever, daemon=True).start()
t = tempfile.mkdtemp()
for f in ('FPS_Models.glb', 'Bodycam_Range.rbxlx'): shutil.copy(f'{G}/{f}', t)
shutil.copytree(f'{G}/sounds/World', f'{t}/sounds/World')
run = lambda *a: subprocess.run([sys.executable, H + '/../scripts/publish.py', t, '77', *a], env={**os.environ, 'ROBLOX_API': f'http://127.0.0.1:{srv.server_port}', 'ROBLOX_KEY': 'test', 'ROBLOX_PAUSE': '.01', 'no_proxy': '*'}, capture_output=True, text=True)
r = run('saved'); print(r.stdout, r.stderr[-600:]); names = []; bad = 0


def ok(what, c, note=''):
    global bad
    bad += not c; print('PASS' if c else 'FAIL', what, note)


for path, kind, b in got[:-1]:
    glb = b[b.index(b'glTF'):b.rindex(b'\r\n--')]; n = struct.unpack('<I', glb[12:16])[0]; assert struct.unpack('<I', glb[8:12])[0] == len(glb); names += [q['name'] for q in json.loads(glb[20:20 + n])['nodes']]
    assert len(b) < 20e6 and b'"userId": "9"' in b[:900] and b'"assetType": "Model"' in b[:900]
b = open(t + '/FPS_Models.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; want = [q['name'] for q in json.loads(b[20:20 + n])['nodes']]
ok('every model is uploaded exactly once', sorted(names) == sorted(want), f'{len(names)} models in {len(got) - 1} files of {[round(len(q[2]) / 1e6, 1) for q in got[:-1]]} MB')
ids = [1000 + i + 1 for i in range(len(got) - 1)]; ok('the place knows the new numbers and is only saved', got[-1][0].endswith('/55/places/77/versions?versionType=Saved') and f'Models = {{ {", ".join(map(str, ids))} }},'.encode() in got[-1][2])
k = len(got); r = run('published', '--sounds'); ok('second time: only the sounds are new, then it is published', len(got) - k == 14 and got[-1][0].endswith('Published') and b'GlassCrack = 10' in got[-1][2], r.stderr[-300:])
sys.exit(bad > 0)
