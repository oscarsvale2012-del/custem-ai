"""Assemble the first-person rig: python rig.py gun.blend texture_dir out.blend
Armature "Viewmodel" with R6 names (HumanoidRootPart, Torso, Head, Right Arm, Left Arm) + CameraBone + one bone per moving gun part."""
import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix
import anim, r6arms, gun, glass, rifle

W, L = r6arms.W * .001, r6arms.L * .001
PIVOT = {'CameraBone': (0, 0, 0), 'Gun': anim.PIV, 'Right Arm': (0, .25 * L, 0), 'Left Arm': (0, .25 * L, 0), 'Mag': anim.MC, 'Bolt': (0, -.09, 0), 'Charge': (0, -.185, .019), 'Trigger': (0, -.112, -.046),
         'Selector': (0, -.1475, -.0366), 'MagRelease': (0, -.084, -.040), 'BoltCatch': (-.017, -.077, -.029), 'DustCover': (.0174, -.052, -.0086), 'Foregrip': anim.FG}
PARENT = {'Torso': 'HumanoidRootPart', 'Head': 'Torso', 'CameraBone': 'HumanoidRootPart', 'Right Arm': 'Torso', 'Left Arm': 'Torso', 'Gun': 'HumanoidRootPart',
          **{b: 'Gun' for b in ('Mag', 'Bolt', 'Charge', 'Trigger', 'Selector', 'MagRelease', 'BoltCatch', 'DustCover', 'Foregrip')}}
LEN = {'CameraBone': .06, 'Gun': .30, 'Right Arm': L * .75, 'Left Arm': L * .75, 'Mag': .05, 'Bolt': .06, 'Foregrip': .05}
STATIC = {'HumanoidRootPart': np.array([0, 0, -.45]), 'Torso': np.array([0, -.03, -.36]), 'Head': np.array([0, -.03, -.06])}
LENS = anim.LENS


def T4(t):
    return anim.M4(t=t)


def bone_mats(m):
    """solve() output -> posed bone matrices with the bone head on the joint"""
    n = len(m['Gun'])
    out = {b: m[b] @ T4(PIVOT[b]) for b in m}
    up = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)          # static body bones point up
    for b, p in STATIC.items():
        out[b] = np.tile(anim.M4(up, p), (n, 1, 1))
    return out


def armature(rest):
    a = bpy.data.armatures.new('Viewmodel')
    o = bpy.data.objects.new('Viewmodel', a)
    bpy.context.scene.collection.objects.link(o)
    gun.op([o])
    bpy.ops.object.mode_set(mode='EDIT')
    for b in ['HumanoidRootPart', 'Torso', 'Head', 'CameraBone', 'Right Arm', 'Left Arm', 'Gun', 'Mag', 'Bolt', 'Charge', 'Trigger', 'Selector', 'MagRelease', 'BoltCatch', 'DustCover', 'Foregrip']:
        e = a.edit_bones.new(b)
        e.head, e.tail = (0, 0, 0), (0, LEN.get(b, .03 if b not in STATIC else .1), 0)
        e.matrix = Matrix(rest[b])
        if b in PARENT:
            e.parent = a.edit_bones[PARENT[b]]
    bpy.ops.object.mode_set(mode='OBJECT')
    for p in o.pose.bones:
        p.rotation_mode = 'QUATERNION'
    a.display_type = 'STICK'
    o.show_in_front = True
    o['aim'] = 0.0
    return o


def quats(R):
    q = np.array([Matrix(r).to_quaternion()[:] for r in R])
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] = -q[i]
    return q


def curve(act, ob, path, idx, t, v, group=None):
    f = act.fcurve_ensure_for_datablock(ob, path, index=idx) if idx is not None else act.fcurve_ensure_for_datablock(ob, path)
    f.keyframe_points.clear()
    f.keyframe_points.add(len(t))
    co = np.empty(2 * len(t))
    co[0::2], co[1::2] = t, v
    f.keyframe_points.foreach_set('co', co)
    f.keyframe_points.foreach_set('interpolation', np.ones(len(t), int))      # linear
    f.update()
    return f


def action(ob, k, rest, name=None):
    act = bpy.data.actions.new(name or k.name)
    act.use_fake_user = True
    ob.animation_data_create()
    ob.animation_data.action = act
    P = bone_mats(anim.solve(k))
    fr = np.arange(k.n, dtype=float)
    for b in P:
        par = PARENT.get(b)
        if par:
            loc = np.linalg.inv(rest[par]) @ rest[b]
            basis = np.linalg.inv(loc)[None] @ np.linalg.inv(P[par]) @ P[b]
        else:
            basis = np.linalg.inv(rest[b])[None] @ P[b]
        t, q = basis[:, :3, 3], quats(basis[:, :3, :3])
        if b in STATIC or (np.abs(t).max() < 1e-7 and np.abs(q[:, 1:]).max() < 1e-7):
            fr_, t, q = fr[[0, -1]], t[[0, -1]], q[[0, -1]]
        else:
            fr_ = fr
        for i in range(3):
            curve(act, ob, f'pose.bones["{b}"].location', i, fr_, t[:, i])
        for i in range(4):
            curve(act, ob, f'pose.bones["{b}"].rotation_quaternion', i, fr_, q[:, i])
    curve(act, ob, '["aim"]', None, fr, k.ads)
    act.use_cyclic = k.loop
    act.frame_start, act.frame_end, act.use_frame_range = 0, k.n - 1, True
    for e, tt in k.events.items():
        act.pose_markers.new(e).frame = int(round(tt * anim.FPS))
    return act


def assign(ob, act):
    ob.animation_data_create()
    ob.animation_data.action = act
    if act.slots:
        ob.animation_data.action_slot = act.slots[0]


def camera(ob):
    c = bpy.data.cameras.new('FirstPersonCamera')
    o = bpy.data.objects.new('FirstPersonCamera', c)
    bpy.context.scene.collection.objects.link(o)
    o.parent, o.parent_type, o.parent_bone = ob, 'BONE', 'CameraBone'
    o.matrix_parent_inverse = Matrix.Translation((0, -LEN['CameraBone'], 0))       # bone parenting works from the tail
    o.rotation_euler = (math.pi / 2, 0, 0)
    c.clip_start, c.clip_end = .01, 200
    c.dof.use_dof = True
    c.dof.focus_distance = 14
    for tgt, prop, ex in ((c, 'lens', f'{LENS[0]}+({LENS[1] - LENS[0]})*a'), (c.dof, 'aperture_fstop', '22/(1+a*a*1.2)')):
        d = tgt.driver_add(prop).driver
        v = d.variables.new()
        v.name = 'a'
        v.targets[0].id, v.targets[0].data_path = ob, '["aim"]'
        d.expression = ex
    bpy.context.scene.camera = o
    return o


def assemble(gun_blend, tex, showreel=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(gun_blend) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith('AR15_')]
    parts = [o for o in dst.objects if o]
    sc = bpy.context.scene
    sc.render.fps = anim.FPS
    lib = anim.library()
    rest = {b: m[0] for b, m in bone_mats(anim.solve(lib['Idle'])).items()}
    solved = {b: m[0] for b, m in anim.solve(lib['Idle']).items()}
    ob = armature(rest)
    ra = r6arms.mesh('Right Arm')
    w = ra.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = False
    gun.op([ra]); bpy.ops.object.modifier_apply(modifier='w')
    la = ra.copy(); la.data = ra.data.copy(); la.name = la.data.name = 'Left Arm'
    sc.collection.objects.link(la)
    am = gun.baked_material('VM_Arms', 'Arms', tex)
    for a in (ra, la):
        a.data.materials.append(am)
        a['bone'] = a.name
    gl = glass.material()
    for o in parts:
        sc.collection.objects.link(o)
        if o.name == 'AR15_SightGlass':
            o.data.materials.clear(); o.data.materials.append(gl)
    for o in [*parts, ra, la]:
        b = o['bone']
        o.matrix_world = Matrix(solved[b])
        gun.op([o]); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        g = o.vertex_groups.new(name=b)
        g.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')
        o.parent = ob
        md = o.modifiers.new('Viewmodel', 'ARMATURE')
        md.object = ob
    glass.anchor(ob)
    for k in lib.values():
        action(ob, k, rest)
    reel = None
    if showreel:
        reel = anim.showreel()
        action(ob, reel, rest)
    cam = camera(ob)
    assign(ob, bpy.data.actions['Idle'])
    sc.frame_start, sc.frame_end = 0, lib['Idle'].n - 1
    return ob, cam, lib, reel


if __name__ == '__main__':
    ob, cam, lib, reel = assemble(sys.argv[1], sys.argv[2])
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[3], compress=True)
    print('rig saved', len(ob.data.bones), 'bones', len(bpy.data.actions), 'actions')
