"""quick studio preview:  python preview.py out.png view module-list"""
import sys, bpy, math, numpy as np, time
from mathutils import Vector


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def cam(loc, tgt, lens=60, res=(1200, 675)):
    s = bpy.context.scene
    c = bpy.data.objects.get('Cam')
    if not c:
        c = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))
        s.collection.objects.link(c)
    c.location = loc
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    c.data.lens = lens
    c.data.clip_start = .01
    s.camera = c
    s.render.resolution_x, s.render.resolution_y = res


def studio():
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    w = bpy.data.worlds.new('w')
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.35, .37, .40, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .5
    for i, (l, sx, sy, e) in enumerate([((-1, 0, 4), 6, .5, 260), ((3, 0, 4), 6, .5, 260), ((1, 5, 3), 5, 1.2, 260), ((-5, -1, 2.5), 1.0, 5, 200), ((1, -5, 3), 5, 1.2, 200), ((7, 0, 2.5), 1, 5, 200)]):
        li = bpy.data.lights.new('a%d' % i, 'AREA')
        li.shape, li.size, li.size_y, li.energy = 'RECTANGLE', sx, sy, e
        o = bpy.data.objects.new('a%d' % i, li)
        o.location = l
        o.rotation_euler = (Vector((1.3, 0, .6)) - Vector(l)).to_track_quat('-Z', 'Y').to_euler()
        s.collection.objects.link(o)
    me = bpy.data.meshes.new('g')
    me.from_pydata([(-12, -12, 0), (14, -12, 0), (14, 12, 0), (-12, 12, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new('g', me)
    m = bpy.data.materials.new('g')
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.18, .18, .18, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .35
    me.materials.append(m)
    s.collection.objects.link(g)


def render(path, samples=24):
    s = bpy.context.scene
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 8
    s.cycles.transparent_max_bounces = 16
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print('render', path, round(time.time() - t, 1))


VIEWS = dict(
    fq=((-5.28, 5.25, .95), (1.35, 0, .62), 70), side=((1.4, 9, .8), (1.4, 0, .65), 62), front=((-7.5, .01, .8), (0, 0, .55), 85),
    rq=((7.6, 4.8, 1.3), (1.6, 0, .6), 62), rear=((9.5, .01, .9), (2, 0, .6), 85), top=((1.4, .01, 9), (1.4, 0, 0), 60),
    nose=((-3.0, 1.7, .75), (-.5, .35, .45), 60), fq2=((-4.6, 2.4, 1.5), (.6, 0, .55), 50), hl=((-1.9, 1.35, .85), (-.55, .55, .60), 70),
    tail=((5.6, 1.5, 1.0), (3.4, .1, .65), 60), wheel=((-.35, 3.2, .55), (.02, .80, .34), 95), rwheel=((2.4, 3.2, .55), (2.665, .80, .34), 95),
    dbg=((1.33, 2.2, 1.05), (1.33, .82, .88), 140), roof=((-.6, 2.4, 1.75), (1.1, .3, 1.15), 75), belt=((1.9, 3.4, 1.2), (1.5, .8, .8), 55), wing=((5.0, 2.2, 1.5), (3.3, .2, 1.05), 70))


def photo_cam(res=1200):
    """same camera as the user's reference photo"""
    import shape as S, os
    from mathutils import Matrix
    c = np.load(os.path.join(os.path.dirname(__file__), 'photo_camera.npz'))
    cam((0, 0, 0), (1, 0, 0))
    o = bpy.context.scene.camera
    R = c['M']
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = R[0], -R[1], -R[2], c['cam']
    o.matrix_world = Matrix(m)
    o.data.lens = float(c['f']) * 36 / 1920
    o.data.shift_x, o.data.shift_y = -float(c['cx']) / 1920, float(c['cy']) / 1920
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = res, res * 9 // 16
