"""python ground.py sky.hdr out_dir [spp]   the empty desert training range where the bombs land: three pictures (before, after, only the light of the fire)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit; from kit import *
import cockpit as CK, shots as X, numpy as np, cv2
kit.ROOT = Matrix(); out = os.path.abspath(sys.argv[2]); spp = int(sys.argv[3]) if len(sys.argv) > 3 else 32; rng = np.random.default_rng(5); CUR[0] = 'Ground'
def noise2(n, k, seed): r = np.random.default_rng(seed).standard_normal((k + 3, k + 3)).astype(np.float32); return cv2.resize(r, (n, n), interpolation=cv2.INTER_CUBIC)
n = 700; g = np.sign(np.linspace(-1, 1, n)) * np.abs(np.linspace(-1, 1, n)) ** 2.2 * 5200; XX, YY = np.meshgrid(g, g); u = (XX / 10400 + .5) * (n - 1); v = (YY / 10400 + .5) * (n - 1); at = lambda a: cv2.remap(a, u.astype(np.float32), v.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
f = lambda k, s: at(noise2(n, k, s)); rad = np.hypot(XX, YY); far = np.clip((rad - 900) / 2200, 0, 1) ** 1.4; Z = (f(6, 1) * 40 + f(14, 2) * 16) * far * .6 + (np.abs(f(9, 3)) * 230 + np.abs(f(20, 4)) * 110 + np.abs(f(44, 5)) * 45 + f(90, 6) * 14) * np.clip((YY - 1500) / 2400, 0, 1) ** 1.2 * (.4 + .6 * far); loc = np.clip(1 - rad / 700, 0, 1); q = np.sin(XX / 9.3 + 2 * np.sin(YY / 23)) * np.sin(YY / 7.7 + np.sin(XX / 17)) * .10 + np.sin(XX / 31 + 1) * np.sin(YY / 27) * .35; Z += q * np.clip((rad - 24) / 40, 0, 1) * loc
def terrain(name, crater):
    z = Z.copy()
    if crater:
        for cx, cy, R in ((0, 0, 7.), (34, 14, 6.)): d = np.hypot(XX - cx, YY - cy); z += np.where(d < R, -2.6 * (1 - (d / R) ** 2), 0) + .9 * np.exp(-((d - R * 1.12) / (R * .28)) ** 2)
    return kit.mesh(name, np.c_[XX.ravel(), YY.ravel(), z.ravel()], [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)], 'sand', None, 80)
def sand():
    m = bpy.data.materials.new('sand'); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links; b = N['Principled BSDF']; b.inputs['Roughness'].default_value = .95; b.inputs['Specular IOR Level'].default_value = .1; ge = N.new('ShaderNodeNewGeometry'); c = None
    def ns(s, d=8, w=.6): q = N.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value = s; q.inputs['Detail'].default_value = d; q.inputs['Roughness'].default_value = w; L.new(ge.outputs['Position'], q.inputs['Vector']); return q.outputs[0]
    def ramp(x, a, b_, c0, c1): q = N.new('ShaderNodeValToRGB'); q.color_ramp.elements[0].position = a; q.color_ramp.elements[1].position = b_; q.color_ramp.elements[0].color = srgb(c0); q.color_ramp.elements[1].color = srgb(c1); L.new(x, q.inputs[0]); return q.outputs[0]
    def mul(a, b_): q = N.new('ShaderNodeMix'); q.data_type = 'RGBA'; q.blend_type = 'MULTIPLY'; q.inputs[0].default_value = 1; L.new(a, q.inputs[6]); L.new(b_, q.inputs[7]); return q.outputs[2]
    k = mul(mul(ramp(ns(.012), .35, .65, '#a08a68', '#c2ab84'), ramp(ns(.25, 10, .7), .3, .62, '#c9c2b6', '#ffffff')), ramp(ns(5., 6, .7), .35, .5, '#b9b2a6', '#ffffff')); L.new(k, b.inputs['Base Color']); bp = N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .22; bp.inputs['Strength'].default_value = .8; L.new(ns(1.3, 12, .68), bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); M['sand'] = m
def box(x, y, z, a, b, c, mat, rot=0, tilt=0, name='box', bev=60): vs = [(i * a / 2, j * b / 2, k * c) for i in (-1, 1) for j in (-1, 1) for k in (0, 1)]; return kit.mesh(name, vs, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mat, Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ Matrix.Rotation(math.radians(tilt), 4, 'X'), bev=bev)
P = lambda k, c, r=.8, m=0., **o: paint(k, c, r, m, bump=.3, grain=20, **o)
P('concrete', '#8f8a80', var=.2, dust=.2); P('concdark', '#3a3733'); P('rust', '#7d6a55', var=.4); P('tan', '#9a8a68', var=.2); P('bluebox', '#4c6276', var=.25, dust=.3); P('greenbox', '#5c6650', var=.25, dust=.3); P('tyre', '#1d1d1d'); P('whitepaint', '#d8d4c8', var=.2); P('burnt', '#2b2826', .9, var=.4); sand(); terr = {k: terrain('ground_' + k, k == 'after') for k in ('before', 'after')}
def bunker(x, y, r, tag='tgt'):
    box(x, y, 0, 15, 10, 4.2, 'concrete', r, name=tag, bev=200); box(x, y, 4.2, 16.2, 11.2, .7, 'concrete', r, name=tag, bev=120); R = Matrix.Rotation(math.radians(r), 3, 'Z')
    for u in (-5, 0, 5): p = R @ Vector((u, -5.02, 0)); box(x + p.x, y + p.y, 2.0, 2.0, .3, 1.0, 'concdark', r, name=tag, bev=20)
    p = R @ Vector((2.6, -5.02, 0)); box(x + p.x, y + p.y, 0, 1.6, .3, 1.8, 'rust', r, name=tag, bev=20)
bunker(0, 0, 8); bunker(34, 15, -14); bunker(-44, 34, 20, 'keep')
for i, (x, y, r, m, z) in enumerate(((-17, -9, 24, 'bluebox', 0), (-17.4, -5.6, 27, 'greenbox', 0), (-17.1, -7.4, 21, 'tan', 2.6), (15, -8, -40, 'greenbox', 0), (52, -2, 80, 'bluebox', 0), (49, 6, 85, 'tan', 0), (-31, 8, 5, 'rust', 0))):
    box(x, y, z, 6.1, 2.44, 2.59, m, r, name='tgt' if i in (3,) else 'keep', bev=30); R = Matrix.Rotation(math.radians(r), 3, 'Z'); [box(*(Vector((x, y, z + .12)) + R @ Vector((-2.9 + .29 * k, -1.23, 0))), .10, .06, 2.35, m, r, name='tgt' if i == 3 else 'keep', bev=8) for k in range(21)]
def truck(x, y, r, tag):
    R = Matrix.Rotation(math.radians(r), 3, 'Z'); q = lambda a, b, c, *s: box(*(Vector((x, y, c)) + R @ Vector((a, b, 0))), *s, r, name=tag, bev=60); q(0, 0, .9, 7, 2.3, .3, 'tyre'); q(-2.6, 0, 1.1, 1.8, 2.3, 1.7, 'tan'); q(-2.75, 0, 1.95, 1.65, 2.34, .55, 'concdark'); q(1.0, 0, 1.2, 4.6, 2.4, 1.0, 'tan')
    for a in (-2.6, .9, 2.4):
        for b in (-1, 1): c = Vector((x, y, .55)) + R @ Vector((a, b * 1.05, 0)); d = R @ Vector((0, .17, 0)); rod(c - d, c + d, [(300, 0), (550, 0), (550, 1), (300, 1), (0, .9)], 'tyre', 24, tag)
truck(-9, -17, 160, 'tgt'); truck(23, -10, 195, 'tgt'); truck(-36, -4, 100, 'keep'); [box(x, y, 0, 1.1, .25, .8, 'whitepaint', r, name='keep', bev=30) for x, y, r in ((-24, -20, 0), (-20, -21, 5), (-16, -21.5, -4), (30, -20, 8), (34, -19, 3))]
for i in range(2600): a = rng.uniform(0, 6.28); d = rng.uniform(12, 420) ** 1.0; x, y = d * math.cos(a), d * math.sin(a); s = .10 * rng.pareto(2.2) + .10; (i < 900) and box(x, y, -.1 * s, s * 2.2, s * 1.7, s * 1.1, 'tan', rng.uniform(0, 180), rng.uniform(-14, 14), 'keep', 60 * min(s, 1))
base = set(bpy.data.objects)                                                                                           # after the hit: broken blocks and burnt pieces
for cx, cy in ((0, 0), (34, 14)):
    for i in range(70): a = rng.uniform(0, 6.28); d = 5 + abs(rng.normal(0, 7)); s = rng.uniform(.3, 1.7); box(cx + d * math.cos(a), cy + d * math.sin(a), rng.uniform(-.4, .3), s * 1.6, s, s * .55, 'concrete' if i % 3 else 'burnt', rng.uniform(0, 180), rng.uniform(-50, 50), 'after', 50)
CK.stage(sys.argv[1], el=46, az=230, power=3.0); s = bpy.context.scene; cam = s.camera; p = Vector((-52, -205, 11.)); cam.location = p; cam.rotation_euler = (Vector((10, 0, 19)) - p).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 60; cam.data.clip_end = 30000; r = s.render; r.engine = 'CYCLES'; c = s.cycles; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 4; r.resolution_x, r.resolution_y, r.resolution_percentage = X.W, X.H, 100; s.view_layers[0].use_pass_z = True; s.view_settings.view_transform = 'Raw'; i = r.image_settings
if hasattr(i, 'media_type'): i.media_type = 'MULTI_LAYER_IMAGE'
i.file_format = 'OPEN_EXR_MULTILAYER'; i.color_depth = '32'; lum = bpy.data.objects['sun']; l = bpy.data.lights.new('fire', 'POINT'); l.energy = 0; l.shadow_soft_size = 5; l.color = (1, .55, .2); lo = bpy.data.objects.new('fire', l); s.collection.objects.link(lo); lo.location = (6, -4, 22); bpy.context.view_layer.update()
def show(k): terr['before'].hide_render = k != 'before'; terr['after'].hide_render = k == 'before'; [setattr(o, 'hide_render', (k != 'before') if o.name.startswith('tgt') else (k == 'before')) for o in bpy.data.objects if o.name.startswith(('tgt', 'after'))]
for k in ('before', 'after', 'light'):
    show(k)
    if k == 'light': lum.hide_render = True; l.energy = 3.6e5; [setattr(n_.inputs['Strength'], 'default_value', 0) for n_ in s.world.node_tree.nodes if n_.type == 'BACKGROUND']
    r.filepath = f'{out}/ground_{k}.exr'; bpy.ops.render.render(write_still=True)
m = cam.matrix_world; np.save(f'{out}/ground.npy', np.array([*m.translation, *m.col[0][:3], *m.col[1][:3], *m.col[2][:3], cam.data.lens / 36 * X.W]))
