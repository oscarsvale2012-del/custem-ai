"""Shows the state of the stand-in game as a picture: python view.py dump.json out.png [samples] [width]
dump.json: { parts, camera, fov, sun } written by a test. Everything stands exactly where the scripts have put it; the light is Blender's, not Roblox's."""
import bpy, sys, json, os, math, numpy as np
from mathutils import Matrix, Vector
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../scripts')
D = json.load(open(sys.argv[1])); out = sys.argv[2]; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 24; W = int(sys.argv[4]) if len(sys.argv) > 4 else 960
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=H + '/../roblox/FPS_Models.glb')
Q = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))                    # Roblox (x, y up, z back) -> Blender
sc = bpy.context.scene; kit = {}; pics = {}
for o in list(sc.objects):
    if o.name.startswith('Pic_'):
        t = [n for n in o.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.outputs[0].links and n.outputs[0].links[0].to_socket.name == 'Base Color']; pics[o.name[4:]] = t[0].image if t else None
    else:
        me = o.data; me.transform(o.matrix_world); c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3); kit[o.name] = (me, c.min(0), c.max(0))
    bpy.data.objects.remove(o)


def flat(name, color, rough=.8, metal=0., alpha=1., image=None, glow=0., tint=(1, 1, 1)):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*[c ** 2.2 for c in color], 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal; p.inputs['Alpha'].default_value = alpha
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = image; t.extension = 'CLIP'; x = m.node_tree.nodes.new('ShaderNodeVectorMath'); x.operation = 'MULTIPLY'; x.inputs[1].default_value = tint; m.node_tree.links.new(t.outputs[0], x.inputs[0]); m.node_tree.links.new(x.outputs[0], p.inputs['Base Color']); m.node_tree.links.new(t.outputs[1], p.inputs['Alpha'])
        if glow: m.node_tree.links.new(t.outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = glow
    return m


def mesh(name, v, f, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f)
    if uv: u = me.uv_layers.new(); [setattr(u.data[i], 'uv', q) for i, q in enumerate(uv)]
    return me


b = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
BOX = (b, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
WEDGE = ([(x, y, z) for x in (-.5, .5) for y, z in ((-.5, -.5), (-.5, .5), (.5, .5))], [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)])
n = 24; CYL = ([(x, .5 * math.cos(2 * math.pi * i / n), .5 * math.sin(2 * math.pi * i / n)) for x in (-.5, .5) for i in range(n)], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
mats = {}; back = 0
for name, cls, size, cf, decal, color, clear, shape, src, material in D['parts']:
    R = Matrix([cf[3 + 3 * i:6 + 3 * i] for i in range(3)]); P = Vector(cf[:3]); S = Matrix.Diagonal(size)
    if src:
        me, lo, hi = kit[src]; me = me.copy(); c = (lo + hi) / 2; have = np.maximum(hi - lo, 1e-6)
        k = [size[0] / have[0], size[2] / have[1], size[1] / have[2]]                    # same axes in Blender
        T = Matrix.Translation(Q @ P) @ (Q @ R @ Q.transposed()).to_4x4() @ Matrix.Diagonal((*k, 1)) @ Matrix.Translation(-Vector(c))
        o = bpy.data.objects.new(name, me); o.matrix_world = T
        if src == 'AR15_SightGlass': o.data.materials.clear(); o.data.materials.append(flat('sight', color, .02, 0, 1 - clear))
    elif decal:
        im = pics.get(decal.split('//')[1]); tint = [c ** 2.2 for c in color]; q = [(.5, -.5, -.5), (-.5, -.5, -.5), (-.5, .5, -.5), (.5, .5, -.5)]              # the front face, seen from outside
        o = bpy.data.objects.new(name, mesh(name, q, [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)])); o.matrix_world = Matrix.Translation(Q @ P) @ (Q @ R @ S).to_4x4()
        mats.setdefault(decal, flat(decal, (1, 1, 1), .35 if 'blood' in decal or 'wound' in decal else .85, 0, 1, im, 0, tint)); o.data.materials.append(mats[decal])
    else:
        v, f = WEDGE if cls == 'WedgePart' else CYL if shape == 'Cylinder' else BOX
        o = bpy.data.objects.new(name, mesh(name, v, f)); o.matrix_world = Matrix.Translation(Q @ P) @ (Q @ R @ S).to_4x4(); key = (material, *map(round, [c * 255 for c in color]), round(clear, 2))
        if key not in mats: mats[key] = flat(str(key), color, .05 if clear > .2 else .85, .8 if 'Metal' in material else 0, 1 - clear)
        o.data.materials.append(mats[key])
    sc.collection.objects.link(o)
for at, r_, power, color in D.get('lights', []):                                                                       # the lamps
    l = bpy.data.lights.new('l', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = .5, 3.8; l.energy = power; l.color = color; o = bpy.data.objects.new('l', l); o.location = Q @ (Vector(at) - Vector((0, .4, 0))); sc.collection.objects.link(o)
if D.get('sight'):                                                                                                     # the pictures on the glass: coating and dot, as the SurfaceGuis show them
    cf, (sx, sy), on, u, v = D['sight']; B = Matrix.Translation(Q @ Vector(cf[:3])) @ (Q @ Matrix([cf[3 + 3 * i:6 + 3 * i] for i in range(3)])).to_4x4()
    def card(n, x, y, w_, h_, z, m):
        q = [(x - w_ / 2, y - h_ / 2, z), (x + w_ / 2, y - h_ / 2, z), (x + w_ / 2, y + h_ / 2, z), (x - w_ / 2, y + h_ / 2, z)]; o = bpy.data.objects.new(n, mesh(n, q, [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)])); o.matrix_world = B; o.data.materials.append(m); o.visible_shadow = False; sc.collection.objects.link(o)
    card('lens', 0, 0, sx, sy, .0005, flat('lens', (1, 1, 1), .4, 0, 1, pics['lens'], .5))
    if on: card('dot', (u - .5) * sx, (.5 - v) * sy, .066, .066, .001, flat('dot', (1, 1, 1), 1, 0, 1, pics['dot'], 6)); card('core', (u - .5) * sx, (.5 - v) * sy, .009, .009, .0015, (lambda m: (setattr(m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 'default_value', 9), m)[1])(flat('core', (1, .1, .07))))
cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cf = D['camera']
R = Matrix([cf[3 + 3 * i:6 + 3 * i] for i in range(3)]); co.matrix_world = Matrix.Translation(Q @ Vector(cf[:3])) @ (Q @ R).to_4x4()
cam.sensor_fit = 'VERTICAL'; cam.angle = math.radians(D['fov']); cam.clip_start = .02; cam.clip_end = 3000
s = Vector(D['sun']); L = bpy.data.lights.new('sun', 'SUN'); L.energy = 6.5; L.angle = .012; L.color = (1, .93, .80); lo = bpy.data.objects.new('sun', L); lo.matrix_world = (Q @ s).to_track_quat('Z', 'Y').to_matrix().to_4x4(); sc.collection.objects.link(lo)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.60, .74, .90, 1); bg.inputs[1].default_value = 2.6
r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.samples = spp; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 8; c.use_fast_gi = True; c.fast_gi_method = 'ADD'; w.light_settings.ao_factor = .16; w.light_settings.distance = 6; c.transparent_max_bounces = 16; r.resolution_x, r.resolution_y = W, W * 9 // 16
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = D.get('exposure', .9); r.filepath = out; bpy.ops.render.render(write_still=True)
