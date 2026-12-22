"""Concrete garage, lights, cameras and the control empty."""
import math, os, numpy as np, bpy
from mathutils import Vector, Matrix
from lib import *
from materials import M, N, emit, simple


def area(name, loc, tgt, sx, sy, power, col=(1, 1, 1), c='Lighting', cam=False, spread=180):
    li = bpy.data.lights.new(name, 'AREA')
    li.shape, li.size, li.size_y, li.energy, li.color = 'RECTANGLE', sx, sy, power, col
    li.spread = math.radians(spread)
    o = bpy.data.objects.new(name, li)
    coll(c).objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = cam
    return o


def strip(name, a, b, w, strength, col=(1, .98, .95), c='Lighting'):
    """LED tube you can see in shot and in the paint"""
    a, b = Vector(a), Vector(b)
    d = b - a
    ob = mesh(name, [(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)], [[0, 3, 2, 1]], emit('led %g' % strength + str(col), col, strength), c, smooth=False)
    ob.location = (a + b) / 2
    ob.rotation_euler = (0, 0, math.atan2(d.y, d.x))
    ob.scale = (d.length, w, 1)
    return ob


H = 2.72      # ceiling height, measured from the photo


def soft(name, loc, tgt, sx, sy, strength, col=(1, 1, 1), c='Lighting', edge=.5):
    """softbox whose brightness fades to the edges, so its reflection in the paint has no hard border"""
    key = 'softbox ' + name
    n = N(key)
    sp = n.n('SeparateXYZ', None, i0=n.coord('UV'))

    def fade(q):
        d = n.math('ABSOLUTE', n.math('SUBTRACT', n.math('MULTIPLY', q, 2.0), 1.0))
        nd = n.n('MapRange', {'interpolation_type': 'SMOOTHSTEP'}, i0=d, i1=1 - edge, i2=1.0, i3=1.0, i4=0.0)
        return nd.outputs[0]
    f = n.math('MULTIPLY', fade(sp.outputs[0]), fade(sp.outputs[1]))
    f = n.math('MULTIPLY', f, n.math('SUBTRACT', 1.0, n.n('NewGeometry').outputs['Backfacing']))
    mat = n.done(n.n('Emission', None, Color=(*col, 1), Strength=n.math('MULTIPLY', f, strength)))
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0)], [], [[0, 1, 2, 3]])
    uv = me.uv_layers.new(name='UVMap')
    uv.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    coll(c).objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('Z', 'Y').to_euler()
    o.visible_camera = False
    return o


def garage():
    """low concrete car park; wall, corner, ceiling and LED tube positions are measured from photo 1"""
    G = 'Garage'
    mesh('GarageFloor', [(-16, -23, 0), (26, -23, 0), (26, 16, 0), (-16, 16, 0)], [[0, 1, 2, 3]], M.floor, G, smooth=False)

    def wall_(a, b, h=H, name='GarageWall', mat=None):
        a, b = np.array(a, float), np.array(b, float)
        L_ = np.linalg.norm(b - a)
        ob = box(name, (L_, .3, h), (0, 0, 0), mat or M.wall, G, 0)
        ob.location = (*((a + b) / 2), h / 2 + .06)
        ob.rotation_euler = (0, 0, math.atan2(*(b - a)[::-1]))
        k = box(name + 'Gap', (L_, .24, .10), (0, 0, 0), M.dark, G, 0)      # shadow gap
        k.location = (*((a + b) / 2), .04)
        k.rotation_euler = ob.rotation_euler
        return ob
    c0 = np.array([13.92, -6.96])
    wall_(c0, c0 + np.array([-7.1, -3.6]) * 4.2)
    wall_(c0, c0 + np.array([6.2, -.7]) * 1.9, name='GarageWallLeft')
    wall_((25.5, -8), (25.5, 15.5), name='GarageWallEnd')
    wall_((25.5, 15.5), (-15.5, 15.5), name='GarageWallFar')
    wall_((-15.5, 15.5), (-15.5, -22), name='GarageWallNear')
    mesh('GarageCeiling', [(-16, -23, H), (26, -23, H), (26, 16, H), (-16, 16, H)], [[3, 2, 1, 0]], simple('ceiling', (.014, .0145, .015), .8, bump=(6, .4, .02)), G, smooth=False)
    for x in (7.5, 14.5, 21.0):
        for y in (6.5, 12.5):
            box('Column', (.45, .45, H), (x, y, H / 2), M.wall, G, .015)
    for x in (-8, -8.0 + 6):
        box('Column', (.45, .45, H), (x, 9.5, H / 2), M.wall, G, .015)
    for k in range(6):
        ob = box('Beam', (44, .30, .26), (5, -13 + 5.2 * k, H - .10), simple('beam', (.020, .0205, .022), .75), G, .01)
    for y in (-5.2, 2.9):
        tube('CeilingPipe', [(-15, y, H - .10), (25, y, H - .10)], .045, simple('pipe', (.10, .10, .105), .45, .4), G, 16, 5.0)


def lights():
    # the angled LED tube at the top left of the photo
    P = [(12.79, -3.71), (12.60, -4.61), (8.65, -5.02), (4.4, -5.45)]
    for i in range(3):
        strip('LED_photo%d' % i, (*P[i], H - .03), (*P[i + 1], H - .03), .055, 60)
    strip('LED_photo3', (12.79, -3.71, H - .03), (13.6, 1.5, H - .03), .055, 60)
    # LED tubes over the bay: thin bright lines in the clear coat
    strip('LED_A', (-3.0, 2.55, H - .04), (4.6, 2.55, H - .04), .06, 42)
    strip('LED_B', (-3.0, 2.55, H - .04), (-3.0, -2.9, H - .04), .06, 42)
    strip('LED_C', (-3.0, -2.9, H - .04), (4.6, -2.9, H - .04), .06, 30)
    # rows of tubes over the empty bays: crisp streaks along the shoulder and door
    for j, y in enumerate((5.6, 8.4, 11.2)):
        for i in range(5):
            x = -9.0 + 6.4 * i
            strip('LED_row%d%d' % (j, i), (x, y, H - .04), (x + 4.6, y, H - .04), .07, 34)
    # large soft sources, off camera
    soft('Key', (.9, 4.3, 2.55), (1.5, .5, .35), 7.4, 1.5, 24, (1, .985, .96), edge=.25)
    soft('Nose', (-4.4, .2, 2.45), (-.5, .1, .45), .55, 4.6, 34, (.95, .97, 1), edge=.45)
    soft('Roof', (1.6, .75, 2.60), (1.6, .75, 0), 4.6, 1.5, 3, (1, .99, .97))
    soft('Flank', (8.2, 6.6, 1.55), (1.9, .8, .7), 4.5, .30, 6, (.86, .93, 1), edge=.35)
    soft('Tail', (7.2, .8, 2.45), (3.6, 0, .6), 1.0, 3.0, 9, (1, .97, .94), edge=.9)
    soft('Rim', (1.9, -3.4, 2.5), (1.4, -.7, .8), 4.0, .12, 4, (1, .93, .84), edge=.9)
    # warm grazing wash on the concrete, teal spill from the far bay
    area('WallWash', (6.6, -7.2, 1.7), (8.6, -9.65, 1.45), 1.6, 1.6, 105, (1, .93, .84))
    area('WallWashB', (9.9, -6.6, 1.9), (11.6, -8.15, 1.4), 1.6, 1.2, 34, (1, .93, .82))
    area('WallWashC', (16.5, -5.0, 2.0), (17.5, -7.3, 1.6), 3.0, .6, 14, (1, .95, .80))
    for k, y in enumerate((5.0, -4.0, -13.0)):
        area('WallWashNear%d' % k, (-12.6, y, 1.9), (-15.3, y - .8, 1.4), 2.2, 1.2, 80, (1, .95, .87))
    area('TealBay', (16.2, -4.2, 2.3), (15.2, -5.2, 0), 1.8, .5, 26, (.40, .95, .90), spread=90)
    li = bpy.data.lights.new('CabinFill', 'POINT')
    li.energy, li.shadow_soft_size, li.color = 4.0, .12, (1, .96, .90)
    lo = bpy.data.objects.new('CabinFill', li)
    coll('Lighting').objects.link(lo)
    lo.location, lo.visible_glossy = (1.45, 0, 1.17), False
    # the wall washers light only the concrete and never show up as reflections
    rec = bpy.data.collections.new('WallWashReceivers')
    for o in bpy.data.objects:
        if o.name.startswith(('GarageWall', 'GarageFloor', 'Column')):
            rec.objects.link(o)
    for o in bpy.data.objects:
        if o.name.startswith('WallWash'):
            o.light_linking.receiver_collection = rec
            o.visible_glossy = False
    # keep the nose softbox out of the polished floor
    exc = bpy.data.collections.new('NoseLightExclude')
    exc.objects.link(bpy.data.objects['GarageFloor'])
    exc.collection_objects[0].light_linking.link_state = 'EXCLUDE'
    bpy.data.objects['Nose'].light_linking.receiver_collection = exc
    w = bpy.data.worlds.new('GarageWorld')
    bpy.context.scene.world = w
    w.use_nodes = True
    b = w.node_tree.nodes['Background']
    b.inputs[0].default_value = (.55, .62, .72, 1)
    b.inputs[1].default_value = .05


CAMS = {}


def cam(name, loc, tgt, lens=50, fstop=None, focus=None, res=(1920, 1080)):
    d = bpy.data.cameras.new(name)
    o = bpy.data.objects.new(name, d)
    coll('Cameras').objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    d.lens, d.clip_start = lens, .01
    if fstop:
        d.dof.use_dof, d.dof.aperture_fstop = True, fstop
        d.dof.focus_distance = (Vector(focus or tgt) - Vector(loc)).length
    o['res'] = res
    CAMS[name] = o
    return o


def cameras():
    c = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'photo_camera.npz'))
    o = cam('01_Hero', (0, 0, 0), (1, 0, 0))
    m = np.eye(4)
    R = c['M']
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = R[0], -R[1], -R[2], c['cam']
    o.matrix_world = Matrix(m)
    o.data.lens = float(c['f']) * 36 / 1920
    o.data.shift_x, o.data.shift_y = -float(c['cx']) / 1920, float(c['cy']) / 1920
    cam('02_Interior', (1.70, .80, 1.17), (1.06, .03, .645), 19, res=(1600, 1200))
    cam('03_EngineBay', (-1.62, 0, 1.95), (-.10, 0, .68), 34)
    cam('04_Rear', (7.9, 4.1, 1.15), (1.75, .02, .60), 62)
    cam('05_AllOpen', (-4.3, 4.6, 1.75), (.95, .12, .72), 46)
    cam('06_Engine_Close', (-.78, .42, 1.34), (-.02, -.02, .745), 36, 5.6)
    cam('07_Cockpit', (1.80, .40, 1.10), (.98, .25, .78), 24)
    cam('08_Wheel', (-.55, 3.0, .55), (.02, .80, .36), 85, 4.0)
    cam('09_Nose', (-3.3, 1.45, .62), (-.55, .20, .46), 60, 5.6, (-.75, .4, .5))
    cam('10_Tail', (5.9, 1.7, 1.05), (3.42, .05, .68), 60, 5.6)


def controls():
    """one empty with sliders that open the bonnet and doors"""
    e = bpy.data.objects.new('R34_CONTROLS', None)
    coll('Controls').objects.link(e)
    e.location = (1.3, 0, 1.75)
    e.empty_display_type, e.empty_display_size = 'CUBE', .12
    for k, d in (('bonnet_open', 'Bonnet: 0 closed, 1 open'), ('door_right_open', 'Driver door'), ('door_left_open', 'Passenger door')):
        e[k] = 0.0
        e.id_properties_ui(k).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, description=d)

    def drive(ob, axis, prop, deg):
        f = ob.driver_add('rotation_euler', axis).driver
        f.type = 'SCRIPTED'
        v = f.variables.new()
        v.name = 'v'
        v.targets[0].id = e
        v.targets[0].data_path = '["%s"]' % prop
        f.expression = 'v * %.6f' % math.radians(deg)
    O = bpy.data.objects
    drive(O['BonnetHinge'], 1, 'bonnet_open', 52)
    drive(O['DoorHinge_R'], 2, 'door_right_open', 62)
    drive(O['DoorHinge_L'], 2, 'door_left_open', -62)
    return e


def detail_lights():
    """soft lights for the cabin and engine bay; they fade in as the doors / bonnet open and touch nothing else"""
    e = bpy.data.objects['R34_CONTROLS']

    def rec(name, cols, extra=()):
        c = bpy.data.collections.new(name)
        for q in cols:
            for o in bpy.data.collections[q].objects:
                if o.type in ('MESH', 'CURVE', 'FONT'):
                    c.objects.link(o)
        for o in extra:
            if o.name not in c.objects:
                c.objects.link(o)
        return c
    cabin, bay = rec('CabinReceivers', ('Interior',)), rec('BayReceivers', ('Engine',))
    for name, loc, tgt, sx, sy, w, col, prop, rc in (
            ('CabinKey', (1.75, 2.25, 1.95), (1.25, .15, .62), 1.5, .9, 125, (1, .97, .92), 'door_right_open', cabin),
            ('CabinScreen', (.10, -.10, 1.95), (1.25, .10, .72), 1.5, .9, 85, (.86, .93, 1), 'door_right_open', cabin),
            ('CabinLeft', (1.15, -2.0, 1.75), (1.35, .1, .75), 1.3, .6, 62, (.90, .95, 1), 'door_right_open', cabin),
            ('BayKey', (-1.35, .15, 2.55), (.02, 0, .68), 2.2, .8, 62, (1, .985, .96), 'bonnet_open', bay),
            ('BayRight', (-.35, 1.75, 2.10), (.02, .05, .70), 1.0, .5, 26, (1, .97, .93), 'bonnet_open', bay),
            ('BayLeft', (-.35, -1.75, 2.10), (.02, -.05, .70), 1.0, .5, 20, (.90, .95, 1), 'bonnet_open', bay)):
        o = area(name, loc, tgt, sx, sy, w, col)
        o.light_linking.receiver_collection = rc
        f = o.data.driver_add('energy').driver
        f.type = 'SCRIPTED'
        v = f.variables.new()
        v.name = 'v'
        v.targets[0].id = e
        v.targets[0].data_path = '["%s"]' % prop
        f.expression = '%g * v' % w


def pose(bonnet=0.0, right=0.0, left=0.0):
    e = bpy.data.objects['R34_CONTROLS']
    e['bonnet_open'], e['door_right_open'], e['door_left_open'] = float(bonnet), float(right), float(left)
    e.update_tag()
    bpy.context.view_layer.update()


def bloom(s):
    """faint lens bloom around the xenons and LED tubes"""
    t = bpy.data.node_groups.new('Bloom', 'CompositorNodeTree')
    t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl, gl, out = t.nodes.new('CompositorNodeRLayers'), t.nodes.new('CompositorNodeGlare'), t.nodes.new('NodeGroupOutput')
    gl.inputs['Type'].default_value = 'Bloom'
    gl.inputs['Threshold'].default_value = 3.0
    gl.inputs['Strength'].default_value = .16
    gl.inputs['Size'].default_value = .45
    gl.inputs['Maximum'].default_value = 18
    gl.inputs['Clamp'].default_value = True
    t.links.new(rl.outputs['Image'], gl.inputs['Image'])
    t.links.new(gl.outputs['Image'], out.inputs[0])
    s.compositing_node_group = t
    s.render.use_compositing = True
    s.render.compositor_device = 'CPU'      # works with or without a graphics card


def render_settings(x=1920, y=1080, samples=128):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = .015
    s.cycles.use_denoising = True
    s.cycles.denoiser = 'OPENIMAGEDENOISE'
    s.cycles.max_bounces, s.cycles.glossy_bounces, s.cycles.transparent_max_bounces = 9, 5, 20
    s.cycles.diffuse_bounces, s.cycles.transmission_bounces = 3, 6
    s.cycles.sample_clamp_indirect = 6
    s.cycles.caustics_reflective = s.cycles.caustics_refractive = False
    s.render.resolution_x, s.render.resolution_y = x, y
    s.render.use_persistent_data = True
    s.view_settings.view_transform = 'Khronos PBR Neutral'      # keeps Bayside Blue saturated
    s.view_settings.look = 'None'
    s.view_settings.exposure = 0
    bloom(s)
