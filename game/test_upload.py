"""Plays Roblox's upload service on this computer and lets upload.py talk to it: nothing leaves this machine."""
import http.server, threading, json, os, sys, subprocess, tempfile, struct
H = os.path.dirname(os.path.abspath(__file__)); got = []; said = []; bad = 0
class Roblox(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def say(s, d, code=200): b = json.dumps(d).encode(); s.send_response(code); s.send_header('Content-Length', str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        assert s.headers['x-api-key'] == 'test'
        if s.path == '/universes/v1/places/77/universe': return s.say(dict(universeId=55))
        if s.path == '/cloud/v2/universes/55': return s.say(dict(user='users/9', displayName='Test', visibility='PRIVATE'))
        s.say(dict(done=True, response=dict(assetId=str(1000 + int(s.path.split('/')[-1])))))
    def do_POST(s):
        b = s.rfile.read(int(s.headers['Content-Length'])); k = 'place' if 'versions' in s.path else 'file'
        if k not in said:      # the first file and the first place are refused once, the way Roblox does it now and then
            said.append(k)
            if k == 'place': return s.say(dict(code='InvalidRequest', message='Save failed. Server is busy and unable to process your upload request.'), 400)
            return s.say(dict(path='operations/0', operationId='0', done=True, error=dict(code='Unknown', message='Unknown Error')))
        got.append((s.path, b)); s.say(dict(path=f'operations/{len(got)}', operationId=str(len(got))) if 'assets' in s.path else dict(versionNumber=3))
def ok(what, c, note=''):
    global bad; bad += not c; print('PASS' if c else 'FAIL', what, note)
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Roblox); threading.Thread(target=srv.serve_forever, daemon=True).start(); t = tempfile.mkdtemp()
run = lambda *a: subprocess.run([sys.executable, H + '/upload.py', '77', *a], env={**os.environ, 'MEMO': t + '/m.json', 'ROBLOX_API': f'http://127.0.0.1:{srv.server_port}', 'ROBLOX_KEY': 'test', 'ROBLOX_PAUSE': '.01', 'no_proxy': '*'}, capture_output=True, text=True)
r = run('saved'); print(r.stdout[-400:], r.stderr[-600:]); names = []; F = got[:-1]
for path, b in F: glb = b[b.index(b'glTF'):b.rindex(b'\r\n--')]; n = struct.unpack('<I', glb[12:16])[0]; names += [q['name'] for q in json.loads(glb[20:20 + n])['nodes']]; assert len(b) < 20e6
def all_(p): b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; return [q['name'] for q in json.loads(b[20:20 + n])['nodes'] if 'mesh' in q]
want = all_(H + '/../ar15-fps/roblox/FPS_Models.glb') + [n for n in all_(H + '/../f16/roblox/F16_Models.glb') if not n.startswith('Pilot_')]; ok('every model of the guns and the jet goes up exactly once, without the pilot', sorted(names) == sorted(want), f'{len(names)} models in {len(F)} files')
x = got[-1][1].decode(); a = [k for k, (p, b) in enumerate(F) if b'"displayName": "FPS_Models' in b[:900]]; ids = lambda q: ', '.join(str(1001 + k) for k in q); rest = [k for k in range(len(F)) if k not in a]
ok('a file and a place that Roblox refuses once are sent again', said == ['file', 'place'] and 'did not go in' in r.stdout and 'Roblox is busy' in r.stdout)
ok('the place knows all numbers and is only saved', got[-1][0].endswith('versionType=Saved') and f'FPS_Models.glb by hand\n\tModels = {{ {ids(a)} }},' in x and f'F16_Models.glb by hand\n\tModels = {{ {ids(rest)} }},' in x); k = len(got); r = run('published'); ok('the second time only the place is sent', len(got) == k + 1 and got[-1][0].endswith('Published'), r.stderr[-300:]); sys.exit(bad > 0)
