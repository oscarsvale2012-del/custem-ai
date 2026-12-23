"""Draws the state of the stand-in game with Blender. Everything stands exactly where the scripts have put it.
The light is Blender's, set up to follow what Roblox does: sun and lamps with shadows, no light that bounces around by itself, a flat rest of light in the corners.
It is a good look at the scene, but not a picture from Roblox. Used by film.py."""
import bpy, os, math, numpy as np
from mathutils import Matrix, Vector
H = os.path.dirname(os.path.abspath(__file__))
Q = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))                    # Roblox (x, y up, z back) -> Blender
kit, pics, mats = {}, {}, {}
SUN = 6.5; BRIGHT = SUN / 3.8                                      # Blender's sun, and what one unit of Roblox brightness is next to it


def start(width, height, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=H + '/../roblox/FPS_Models.glb')
    sc = bpy.context.scene
    for o in list(sc.objects):
        if o.name.startswith('Pic_'):
            t = [n for n in o.data.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE' and n.outputs[0].links and n.outputs[0].links[0].to_socket.name == 'Base Color']; pics[o.name[4:]] = t[0].image if t else None
        else:
            me = o.data; me.transform(o.matrix_world); c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3); kit[o.name] = (me, c.min(0), c.max(0))
        bpy.data.objects.remove(o)
    r = sc.render; r.engine = 'CYCLES'; c = sc.cycles; c.samples = samples; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.use_adaptive_sampling = True; c.adaptive_threshold = .03
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 3, 0, 1, 2, 12; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False
    r.resolution_x, r.resolution_y, r.use_persistent_data, r.image_settings.file_format = width, height, True, 'PNG'
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (.60, .74, .90, 1); bg.inputs[1].default_value = 2.2
    w.cycles_visibility.diffuse = False                             # the sky does not light the rooms by itself, the lamps in the windows do
    c.use_fast_gi = True; c.fast_gi_method = 'ADD'; w.light_settings.ao_factor = .085; w.light_settings.distance = 7
    return sc


def matrix(cf, size=None):
    R = Matrix([cf[3 + 3 * i:6 + 3 * i] for i in range(3)])
    return Matrix.Translation(Q @ Vector(cf[:3])) @ (Q @ (R @ Matrix.Diagonal(size) if size else R)).to_4x4()


def flat(name, color, rough=.8, metal=0., alpha=1., image=None, glow=0., tint=(1, 1, 1)):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value = (*[c ** 2.2 for c in color], 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal; p.inputs['Alpha'].default_value = alpha
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = image; t.extension = 'CLIP'; x = m.node_tree.nodes.new('ShaderNodeVectorMath'); x.operation = 'MULTIPLY'; x.inputs[1].default_value = tint; m.node_tree.links.new(t.outputs[0], x.inputs[0]); m.node_tree.links.new(x.outputs[0], p.inputs['Base Color']); m.node_tree.links.new(t.outputs[1], p.inputs['Alpha'])
        if glow:                                                         # a screen cannot get brighter than white: that is what turns a bright orange into yellow
            y = m.node_tree.nodes.new('ShaderNodeVectorMath'); y.name = 'glow'; y.operation = 'SCALE'; y.inputs['Scale'].default_value = glow; z = m.node_tree.nodes.new('ShaderNodeVectorMath'); z.operation = 'MINIMUM'; z.inputs[1].default_value = (2.4, 2.0, 1.4)
            m.node_tree.links.new(x.outputs[0], y.inputs[0]); m.node_tree.links.new(y.outputs[0], z.inputs[0]); m.node_tree.links.new(z.outputs[0], p.inputs['Emission Color']); p.inputs['Emission Strength'].default_value = 1; p.inputs['Base Color'].default_value = (0, 0, 0, 1)
            for l in list(p.inputs['Base Color'].links): m.node_tree.links.remove(l)
    return m


def card(name, x, y, w, h, z, m, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    q = [(x - w / 2, y - h / 2, z), (x + w / 2, y - h / 2, z), (x + w / 2, y + h / 2, z), (x - w / 2, y + h / 2, z)]
    o = bpy.data.objects.new(name, mesh(name, q, [(0, 1, 2, 3)], uv)); o.data.materials.append(m); o.visible_shadow = False; bpy.context.scene.collection.objects.link(o); return o


def mesh(name, v, f, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f)
    if uv: u = me.uv_layers.new(); [setattr(u.data[i], 'uv', q) for i, q in enumerate(uv)]
    return me


b = [(x, y, z) for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]
BOX = (b, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
WEDGE = ([(x, y, z) for x in (-.5, .5) for y, z in ((-.5, -.5), (-.5, .5), (.5, .5))], [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)])
n = 24; CYL = ([(x, .5 * math.cos(2 * math.pi * i / n), .5 * math.sin(2 * math.pi * i / n)) for x in (-.5, .5) for i in range(n)], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])


def fit(src, cf, size):
    """where a model of the 3D file has to go so that it fills this part"""
    me, lo, hi = kit[src]; have = np.maximum(hi - lo, 1e-6); k = [size[0] / have[0], size[2] / have[1], size[1] / have[2]]
    R = Matrix([cf[3 + 3 * i:6 + 3 * i] for i in range(3)])
    return Matrix.Translation(Q @ Vector(cf[:3])) @ (Q @ R @ Q.transposed()).to_4x4() @ Matrix.Diagonal((*k, 1)) @ Matrix.Translation(-Vector((lo + hi) / 2))


def thing(part):
    """one part of the game"""
    name, cls, size, cf, decal, color, clear, shape, src, material = part
    if src:
        o = bpy.data.objects.new(name, kit[src][0]); o.matrix_world = fit(src, cf, size)
        if src == 'AR15_SightGlass': o.data = o.data.copy(); o.data.materials.clear(); o.data.materials.append(flat('sight', color, .02, 0, 1 - clear))
    elif decal:
        im = pics.get(decal.split('//')[1]); tint = [c ** 2.2 for c in color]; q = [(.5, -.5, -.5), (-.5, -.5, -.5), (-.5, .5, -.5), (.5, .5, -.5)]              # the front face, seen from outside
        o = bpy.data.objects.new(name, mesh(name, q, [(0, 1, 2, 3)], [(0, 0), (1, 0), (1, 1), (0, 1)])); o.matrix_world = matrix(cf, size)
        if decal not in mats: mats[decal] = flat(decal, (1, 1, 1), .85, 0, 1, im, 0, tint)
        o.data.materials.append(mats[decal])
    else:
        v, f = WEDGE if cls == 'WedgePart' else CYL if shape == 'Cylinder' else BOX
        o = bpy.data.objects.new(name, mesh(name, v, f)); o.matrix_world = matrix(cf, size); key = (material, *map(round, [c * 255 for c in color]), round(clear, 2))
        if key not in mats: mats[key] = flat(str(key), color, .05 if clear > .2 else .3 if name == 'Case' else .85, .9 if name == 'Case' else .8 if 'Metal' in material else 0, 1 - clear)
        o.data.materials.append(mats[key])
    if src.startswith(('W_Door', 'W_Crate', 'W_Barrel')) or name.startswith(('W_Door', 'W_Crate')): o.visible_glossy = False      # Roblox mirrors only the sky: a brown door in the floor would look like a stain
    bpy.context.scene.collection.objects.link(o); return o


FACE = {'Right': ((1, 0, 0), 2, 1), 'Left': ((-1, 0, 0), 2, 1), 'Top': ((0, 1, 0), 0, 2), 'Bottom': ((0, -1, 0), 0, 2), 'Front': ((0, 0, -1), 0, 1), 'Back': ((0, 0, 1), 0, 1)}


def lamp(cf, size, face, bright, reach, color, shadows):
    """a SurfaceLight. Half of its brightness arrives a quarter of its range away"""
    way, a, b_ = FACE[face]; w, h = max(size[a], .3), max(size[b_], .3); d = reach / 4
    l = bpy.data.lights.new('lamp', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = w, h; l.energy = .5 * bright * BRIGHT * math.pi * (d * d + w * h / math.pi); l.color = [c ** 2.2 for c in color]; l.use_shadow = bool(shadows)
    o = bpy.data.objects.new('lamp', l); o.visible_camera = False
    M = matrix(cf).to_3x3(); z = -(M @ Vector(way)); x = M @ Vector([1. if i == a else 0. for i in range(3)]); y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = Q @ (Vector(cf[:3])) + (M @ Vector(way)) * (size[{'R': 0, 'L': 0, 'T': 1, 'B': 1, 'F': 2}[face[0]] if face != 'Back' else 2] / 2 + .02)
    o.matrix_world = m; bpy.context.scene.collection.objects.link(o)


def sun(way):
    L = bpy.data.lights.new('sun', 'SUN'); L.energy = SUN; L.angle = .012; L.color = (1, .90, .74); o = bpy.data.objects.new('sun', L); o.matrix_world = (Q @ Vector(way)).to_track_quat('Z', 'Y').to_matrix().to_4x4(); bpy.context.scene.collection.objects.link(o)


def camera():
    cam = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', cam); bpy.context.scene.collection.objects.link(o); bpy.context.scene.camera = o; cam.sensor_fit = 'VERTICAL'; cam.clip_start, cam.clip_end = .02, 3000
    return o
