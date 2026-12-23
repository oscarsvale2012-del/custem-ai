"""python api_table.py api.json tests/roblox_api.lua   (api.json: classes and enums taken from the npm package @rbxts/types)
Every class the scripts and the place use, with all its real properties, methods and events, for the tests."""
import json, sys, re, glob, os
D = json.load(open(sys.argv[1])); D['enums']['KeyCode'].setdefault('Unknown', 0); C = D['classes']; H = os.path.dirname(os.path.abspath(__file__))
src = ''.join(open(f).read() for f in glob.glob(H + '/../roblox/src/*.lua')) + open(H + '/place.py').read() + ' InsertService Folder ModuleScript MeshPart Shirt Player Players Camera Terrain RunService UserInputService CollectionService PhysicsService TweenService Debris ContentProvider SurfaceAppearance Workspace Tween Script '
used = {c for c in re.findall(r'[A-Z]\w+', src) if c in C}
todo = list(used)
while todo:
    b = C[todo.pop()]['base']
    if b and b in C and b not in used: used.add(b); todo.append(b)
o = ['-- made by scripts/api_table.py from the public Roblox API: class = { parent, properties a script may set, properties it may only read, methods, events }', 'return { classes = {']
for c in sorted(used):
    d = C[c]; w = {k: v['t'] for k, v in d['p'].items() if v['w'] == 'none' and v['sec'] == 'none'}; r = [k for k, v in d['p'].items() if k not in w and v['sec'] == 'none']
    q = lambda L: ' '.join(sorted(set(L)))
    o.append(f'{c} = {{ "{d["base"] or ""}", "{" ".join(f"{k}:{re.sub("[^A-Za-z0-9.]", "", t.split("|")[0])}" for k, t in sorted(w.items()))}", "{q(r)}", "{q(d["m"])}", "{q(d["e"])}" }},')
o.append('}, enums = {'); used_e = set(re.findall(r'Enum\.(\w+)', src)) | {'Material', 'KeyCode', 'UserInputType', 'RunContext', 'PartType', 'NormalId'}
o += [f'{e} = {{ {", ".join(f"{k} = {v}" for k, v in D["enums"][e].items())} }},' for e in sorted(used_e) if e in D['enums']]
print('missing enums', [e for e in used_e if e not in D['enums']])
open(sys.argv[2], 'w').write('\n'.join(o) + '\n} }\n'); print(len(used), 'classes')
