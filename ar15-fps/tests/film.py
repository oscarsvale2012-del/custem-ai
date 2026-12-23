"""Films the real game scripts: they run in the stand-in for Roblox and Blender draws what they do.
python film.py record NAME take.json            NAME: rifle, pistol, move (see below)
python film.py render take.json frames_dir width height samples [first last step]
python film.py cut out.mp4 WxH take.json frames_dir first last [take.json frames_dir first last ...]
The sounds are the ones from scripts/sounds.py, not the ones the game plays from Roblox. Smoke is left out: Roblox draws that by itself."""
import sys, os, re, json, math, subprocess, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + '/../scripts']
FPS, SUB = 30, 4

SNAP = r'''
local function rgb(c) return c and { c[1], c[2], c[3] } or { 0.88, 0.95, 1 } end
local function flat(c) local o = { c.Position.X, c.Position.Y, c.Position.Z } for i = 1, 9 do o[3 + i] = c.r[i] end return o end
function carryOn(x, y, z) -- the body has to come along, or the server refuses the shots
	local c = workspace.CurrentCamera
	local way = Vector3.new(x, y, z) - c.CFrame.Position
	c.CFrame = c.CFrame + way
	for _, p in ipairs(player.Character:GetDescendants()) do if p:IsA("BasePart") then p.CFrame = p.CFrame + way end end
end
function walkWith(x, z) player.Character.HumanoidRootPart.AssemblyLinearVelocity = Vector3.new(x, 0, z) end
function snap()
	local cam = workspace.CurrentCamera
	local s = { camera = flat(cam.CFrame), fov = cam.FieldOfView, parts = {}, flames = {}, light = {}, cases = {} }
	local vm = cam:FindFirstChild("Viewmodel")
	for _, p in ipairs(vm and vm:GetChildren() or {}) do
		if p.ClassName == "MeshPart" then s.parts[p.Name] = { flat(p.CFrame), { p.Size.X, p.Size.Y, p.Size.Z }, p.Transparency }
		elseif p.Name == "Flame" then
			local g = p:FindFirstChildOfClass("SurfaceGui") local im = g:FindFirstChildOfClass("ImageLabel")
			if g.Enabled then s.flames[#s.flames + 1] = { flat(p.CFrame), p.Size.X, im.Image, im.ImageRectOffset.X / 1024, im.ImageRectOffset.Y / 1024, rgb(im.ImageColor3), im.ImageTransparency, g.Brightness } end
		elseif p.Name == "Muzzle" or p.Name == "MuzzleBare" then
			local l = p:FindFirstChildOfClass("PointLight") if l and l.Brightness > 0 then s.light = { p.Position.X, p.Position.Y, p.Position.Z, l.Brightness, rgb(l.Color) } end
		end
	end
	for _, d in ipairs(workspace:GetChildren()) do if d.Name == "Case" then s.cases[#s.cases + 1] = { flat(d.CFrame), { d.Size.X, d.Size.Y, d.Size.Z } } end end
	return s
end
local known, count = {}, 0
-- what has become different in the range since the last time: { number, thing } is new, { number, place, clearness } has moved, { number } is gone
function changes()
	local seen, out = {}, {}
	for _, d in ipairs(workspace:GetDescendants()) do
		if d:IsA("BasePart") and d.Name ~= "Case" and not d:IsDescendantOf(player.Character) and not d:IsDescendantOf(workspace.CurrentCamera) then
			local at, clear = flat(d.CFrame), d.Transparency
			local key, k = table.concat(at, " ") .. " " .. clear, known[d]
			seen[d] = true
			if not k then
				local dec, s = d:FindFirstChildOfClass("Decal"), d.Size
				count = count + 1
				known[d] = { count, key }
				out[#out + 1] = { count, { d.Name, d.ClassName, { s.X, s.Y, s.Z }, at, dec and dec.Texture or "", dec and rgb(dec._p.Color3 or { 1, 1, 1 }) or rgb(d.Color), clear, d._p.Shape and d._p.Shape.Name or "Block", d._p.Mesh or "", d.Material.Name } }
			elseif k[2] ~= key then
				k[2] = key
				out[#out + 1] = { k[1], at, clear }
			end
		end
	end
	for d, k in pairs(known) do if not seen[d] then known[d] = nil out[#out + 1] = { k[1] } end end
	return out
end
function lampsOf() local o = {} for _, d in ipairs(workspace:GetDescendants()) do if d.ClassName == "SurfaceLight" then local p = d.Parent
	o[#o + 1] = { flat(p.CFrame), { p.Size.X, p.Size.Y, p.Size.Z }, d.Face.Name, d.Brightness, d.Range, rgb(d.Color), d.Shadows } end end return o end
'''


def py(v):
    if v is None or isinstance(v, (str, bool, int, float)): return v
    if hasattr(v, 'items'):
        k = [*v.keys()]
        return [py(v[i + 1]) for i in range(len(k))] if k and all(isinstance(q, int) for q in k) else {str(q): py(v[q]) for q in k} if k else []
    return str(v)


# a take: length, start (x, z, look left in degrees), and what happens: (second, what, ...)
#   'press' / 'release' key, 'look' (degrees left, degrees up, seconds), 'go' (speed, to the side)
TAKES = {
    'rifle': (13.2, (.6, -8, 3), 'AR15', [(3.3, 'press', 'MouseButton1'), (3.36, 'release', 'MouseButton1'), (4.0, 'press', 'MouseButton2'), (4.9, 'press', 'MouseButton1'), (4.95, 'release', 'MouseButton1'), (5.5, 'press', 'MouseButton1'), (6.35, 'release', 'MouseButton1'), (7.2, 'release', 'MouseButton2'),
                                              (7.8, 'press', 'R'), (7.85, 'release', 'R'), (4.2, 'look', -3, 0, .5), (7.4, 'look', 6, 0, .6), (11.6, 'look', -22, 0, .40), (12.3, 'look', 24, 0, .45)]),
    'pistol': (11.0, (.6, -21, 2), 'Deagle', [(2.9, 'press', 'MouseButton1'), (2.95, 'release', 'MouseButton1'), (3.9, 'press', 'MouseButton2'), (4.8, 'press', 'MouseButton1'), (4.85, 'release', 'MouseButton1'), (5.7, 'press', 'MouseButton1'), (5.75, 'release', 'MouseButton1'), (6.0, 'press', 'MouseButton1'), (6.05, 'release', 'MouseButton1'),
                                                (7.0, 'release', 'MouseButton2'), (7.6, 'press', 'R'), (7.65, 'release', 'R')]),
    'glass': (4.2, (-1.6, -44, 15), 'Deagle', [(.5, 'look', 0, 5, .6), (1.9, 'press', 'MouseButton2'), (2.6, 'press', 'MouseButton1'), (2.65, 'release', 'MouseButton1'), (3.1, 'press', 'MouseButton1'), (3.15, 'release', 'MouseButton1')]),
    'move': (8.4, (0, -2.4, 0), 'AR15', [(2.8, 'go', 8, 0), (3.9, 'go', 15, 0), (4.9, 'press', 'LeftShift'), (4.9, 'go', 24, 0), (5.55, 'release', 'LeftShift'), (5.55, 'go', 0, 0), (6.2, 'press', 'MouseButton2'), (7.0, 'press', 'MouseButton1'), (7.4, 'release', 'MouseButton1'), (7.7, 'look', 14, 0, .5)]),
}


def record(name, out):
    import game
    long, (x, z, turned), gun, plan = TAKES[name]
    L, g, S, folder, client = game.world(at=(x, 4.5, z)); L.execute(SNAP); L.execute('math.randomseed(7)')
    S.StartWith = gun; client(); g.stand(x, 4.5, z, math.radians(turned), 0); g.gravity = True
    J = dict(fps=FPS, gun=gun, sun=[g.sunAt()[k] for k in 'XYZ'], things={}, lamps=py(g.lampsOf()), frames=[], shots=[]); plan = sorted(plan, key=lambda q: q[0]); looks = []; t = 0; vel = np.zeros(2); want = np.zeros(2); shots = 0
    for f in range(int(long * FPS)):
        for _ in range(SUB):
            while plan and plan[0][0] <= t + 1e-9:
                _, what, *q = plan.pop(0)
                if what == 'look': looks.append((t, *q))
                elif what == 'go': want = np.array(q, float)
                else: getattr(g, what)(*q)
            h = 1 / FPS / SUB; bell = lambda s: 30 * s * s * (1 - s) ** 2 if 0 <= s < 1 else 0
            g.turn(sum(math.radians(a) / d * bell((t - t0) / d) for t0, a, b, d in looks)); g.tilt(sum(math.radians(b) / d * bell((t - t0) / d) for t0, a, b, d in looks))
            vel += np.clip(want - vel, -70 * h, 70 * h); cf = [*g.basePose().values()] if t else [0] * 3 + [math.cos(math.radians(turned)), 0, math.sin(math.radians(turned)), 0, 1, 0, -math.sin(math.radians(turned)), 0, math.cos(math.radians(turned))]
            ahead = np.array([-cf[5], -cf[11]]); ahead /= np.linalg.norm(ahead); go = ahead * vel[0] + np.array([-ahead[1], ahead[0]]) * vel[1]
            x += go[0] * h; z += go[1] * h; g.walkWith(float(go[0]), float(go[1])); g.carryOn(float(x), 4.5, float(z)); g.frame(h); t += h
            if g.shots > shots: J['shots'].append(t); shots = g.shots
        s = py(g.snap()); s['glass'] = py(g.sightGlass()) if gun == 'AR15' else None; J['frames'].append(s)
        for i, *q in py(g.changes()):
            if not q: J['things'][i]['gone'] = f                                    # [number]
            elif len(q) == 1: J['things'][i] = dict(new=q[0], born=f, moves=[], gone=None)
            else: J['things'][i]['moves'].append([f, *q])
    json.dump(J, open(out, 'w')); print(name, len(J['frames']), 'frames,', len(J['shots']), 'shots,', sum(q['born'] > 0 for q in J['things'].values()), 'new things,', sum(q['gone'] is not None for q in J['things'].values()), 'gone,', len(J['things']), 'things,', len(J['lamps']), 'lamps')


def render(take, out, w, h, spp, first=0, last=None, step=1):
    import bpy, view
    from mathutils import Matrix, Vector
    J = json.load(open(take)); F = J['frames']; last = len(F) if last is None else min(last, len(F)); os.makedirs(out, exist_ok=True)
    sc = view.start(w, h, spp); sc.render.fps = FPS; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = .45
    things = [(view.thing(q['new']), q) for q in J['things'].values() if not (q['new'][6] >= 1 and not q['moves']) and not q['new'][8].startswith('Pic_')]
    for l in J['lamps']: view.lamp(*l)
    view.sun(J['sun']); cam = view.camera(); moving = [cam]
    names = {n for s in F for n in s['parts']}; parts = {}
    for n in names:
        s = next(q['parts'][n] for q in F if n in q['parts']); parts[n] = view.thing([n, 'MeshPart', s[1], s[0], '', [.1, .11, .12], s[2] if 'Glass' in n else 0, 'Block', n, 'SmoothPlastic']); parts[n].visible_shadow = False
    glass = {}
    if J['gun'] == 'AR15':
        sx, sy = next(q['glass'][1] for q in F if q['glass']); k = sx / .3577; glass = dict(lens=view.card('lens', 0, 0, sx, sy, .0002, view.flat('lens', (1, 1, 1), .4, 0, 1, view.pics['lens'], .5)),
            dot=view.card('dot', 0, 0, .066 * k, .066 * k, .0004, view.flat('dot', (1, .1, .07), 1, 0, 1, view.pics['dot'], 6, (1, .012, .008))))
    cards = []
    for i in range(max((len(s['flames']) for s in F), default=0)):
        o = view.card('fire%d' % i, 0, 0, 1, 1, 0, view.flat('fire%d' % i, (1, 1, 1), 1, 0, 1, view.pics['flash_front'], 8)); cards.append(o)
    pl = bpy.data.lights.new('muzzle', 'POINT'); pl.shadow_soft_size = .12; lo = bpy.data.objects.new('muzzle', pl); sc.collection.objects.link(lo); pl.use_nodes = True
    fo = pl.node_tree.nodes.new('ShaderNodeLightFalloff'); fo.inputs['Smooth'].default_value = 2; fo.inputs['Strength'].default_value = 1; pl.node_tree.links.new(fo.outputs['Linear'], pl.node_tree.nodes['Emission'].inputs['Strength'])
    most = max((len(s['cases']) for s in F), default=0); cases = []
    for i in range(most):
        s = next(q['cases'][i] for q in F if len(q['cases']) > i); cases.append(view.thing(['Case', 'Part', s[1], s[0], '', [.77, .59, .29], 0, 'Cylinder', '', 'Metal'])); cases[-1].visible_shadow = True
    # keys for everything that moves, so that quick movements blur
    def put(o, M, f):
        o.matrix_world = M; o.rotation_mode = 'QUATERNION'
        q = o.rotation_quaternion.copy(); p = o.get('q')
        if p is not None and sum(a * b for a, b in zip(q, p)) < 0: o.rotation_quaternion = -q
        o['q'] = [*o.rotation_quaternion]
        for c in ('location', 'rotation_quaternion', 'scale'): o.keyframe_insert(c, frame=f)
    lo_, hi_ = max(0, first - 1), min(len(F), last + 1)
    for o, q in things:                                             # planks and splinters that fall, doors that swing
        was = (q['born'], q['new'][3])
        for f, at, _ in q['moves']:
            if q['new'][8]: a, b = view.fit(q['new'][8], was[1], q['new'][2]), view.fit(q['new'][8], at, q['new'][2])
            else: a, b = view.matrix(was[1], q['new'][2]), view.matrix(at, q['new'][2])
            if f - was[0] > 1 or was[0] == q['born']: put(o, a, f - 1)
            put(o, b, f); was = (f, at)
    for f in range(lo_, hi_):
        s = F[f]; put(cam, view.matrix(s['camera']), f)
        for n, o in parts.items():
            if n in s['parts']: put(o, view.fit(n, *s['parts'][n][:2]), f)
        if glass and s['glass']: put(glass['lens'], view.matrix(s['glass'][0]), f); put(glass['dot'], view.matrix(s['glass'][0]) @ Matrix.Translation(((s['glass'][3] - .5) * sx, (.5 - s['glass'][4]) * sy, 0)), f)
        for i, o in enumerate(cases):
            if i < len(s['cases']): put(o, view.matrix(s['cases'][i][0], s['cases'][i][1]), f)
    exposure = 1.7
    for f in range(first, last, step):
        s = F[f]; sc.frame_set(f); cam.data.angle = math.radians(s['fov'])
        for n, o in parts.items(): o.hide_render = n not in s['parts'] or ('Glass' not in n and s['parts'][n][2] > .9)
        if glass: glass['lens'].hide_render = not s['glass']; glass['dot'].hide_render = not (s['glass'] and s['glass'][2])
        for i, o in enumerate(cases): o.hide_render = i >= len(s['cases'])
        for o, q in things:
            clear = next((c for g, _, c in reversed(q['moves']) if g <= f), q['new'][6]); o.hide_render = f < q['born'] or (q['gone'] is not None and f >= q['gone']) or clear >= 1 or q['new'][0] in ('Muzzle', 'MuzzleBare')
        for i, o in enumerate(cards):
            o.hide_render = i >= len(s['flames'])
            if not o.hide_render:
                cf, size, im, u, v, col, clear, glow = s['flames'][i]; o.matrix_world = view.matrix(cf, (size, size, 1)); m = o.data.materials[0].node_tree.nodes; name = im.split('//')[1]
                for q in m:
                    if q.type == 'TEX_IMAGE': q.image = view.pics[name]
                    if q.type == 'VECT_MATH' and q.operation == 'MULTIPLY': q.inputs[1].default_value = [c ** 2.2 for c in col]
                m['glow'].inputs['Scale'].default_value = 1.6 * glow
                for k_, (a, b) in enumerate(((u, 1 - v - .25), (u + .25, 1 - v - .25), (u + .25, 1 - v), (u, 1 - v))): o.data.uv_layers[0].data[k_].uv = (a, b)
        lo.hide_render = not s['light']
        if s['light']: lo.location = view.Q @ Vector(s['light'][:3]); pl.energy = 240 * s['light'][3]; pl.color = [c ** 2.2 for c in s['light'][4]]
        aim = max(0, min(1, (54 - s['fov']) / 20)) if J['gun'] == 'AR15' else 0; cam.data.dof.use_dof = aim > .1; cam.data.dof.focus_distance = 30; cam.data.dof.aperture_fstop = 16 / max(.1, aim)
        sc.view_settings.exposure = exposure; sc.render.filepath = f'{out}/{f:04d}.png'; bpy.ops.render.render(write_still=True)


def heard(name, J):
    """when what can be heard in a take: the shots, what the hands do (the times stand in the clips), the steps"""
    plan, clips = TAKES[name][3], H + '/../roblox/src/Weapons/%s/Clips/' % J['gun']; out = [(t, 'shot') for t in J['shots']]
    for clip, t0 in [('Equip', 0)] + [('Reload', q[0]) for q in plan if q[1:3] == ('press', 'R')]:
        out += [(t0 + float(t), e) for e, t in re.findall(r'(\w+) = ([\d.]+)', re.search(r'events = \{(.*?)\}', open(clips + clip + '.lua').read())[1])]
    go = [(q[0], q[2]) for q in plan if q[1] == 'go'] + [(TAKES[name][0], 0)]
    return out, [('Walk' if v < 12 else 'Run' if v < 20 else 'Sprint', t, t1 - t) for (t, v), (t1, _) in zip(go, go[1:]) if v]


def cut(out, size, *q):
    import cv2, post, sounds
    W, Hh = map(int, size.split('x')); rng = np.random.default_rng(1); events, segs, k = [], [], 0; takes = []
    for take, d, a, b in zip(q[::4], q[1::4], map(int, q[2::4]), map(int, q[3::4])):
        J = json.load(open(take)); e, s = heard(os.path.basename(take)[:-5], J); at = k / FPS - a / FPS; end = (k + b - a) / FPS
        events += [(t + at, n, ) for t, n in e if k / FPS <= t + at < end]; segs += [(n, max(t + at, k / FPS), t + at + l - max(t + at, k / FPS)) for n, t, l in s if t + at + l > k / FPS]; takes.append((J['gun'], k / FPS, end, d, a, b)); k += b - a
    one = lambda gun: [(t, n) for t, n in events if any(g == gun and a <= t < b for g, a, b, *_ in takes)]
    x = sounds.track(one('AR15'), segs, k / FPS) + sounds.track(one('Deagle'), [], k / FPS, sounds.PISTOL); wav = out + '.wav'; sounds.save(wav, x / max(1, abs(x).max()))
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', size, '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE); n = 0
    for *_, d, a, b in takes:
        for f in range(a, b):
            i = cv2.imread(f'{d}/{f:04d}.png').astype(np.float32) / 255; i = i if i.shape[1] == W else cv2.resize(i, (W, Hh), interpolation=cv2.INTER_CUBIC); p.stdin.write(post.finish(i, n / FPS, rng).tobytes()); n += 1
    p.stdin.close(); p.wait(); os.remove(wav); print('film', n, 'frames', os.path.getsize(out) // 1024, 'KB')


if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'record': record(a[2], a[3])
    elif a[1] == 'render': render(a[2], a[3], *map(int, a[4:]))
    else: cut(*a[2:])
