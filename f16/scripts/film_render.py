"""python film_render.py jet.blend out_dir shot first last step [spp]   renders the jet of one scene on a see-through background, with depth"""
import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector as V, Matrix as M
import shots as X
blend, out, shot, a, b, st = sys.argv[1:7]; a, b, st = int(a), int(b), int(st); os.makedirs(out, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend)); s = bpy.context.scene; r = s.render; r.engine = 'CYCLES'; c = s.cycles; c.samples = int(sys.argv[7]) if len(sys.argv) > 7 else 10; c.use_adaptive_sampling = True; c.adaptive_threshold = .04; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 2; c.transparent_max_bounces = 16; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 3
r.film_transparent = True; r.use_persistent_data = True; r.resolution_x, r.resolution_y, r.resolution_percentage = X.W, X.H, 100; s.view_layers[0].use_pass_z = True; s.view_settings.view_transform = 'Raw'; i = r.image_settings
if hasattr(i, 'media_type'): i.media_type = 'MULTI_LAYER_IMAGE'
i.file_format = 'OPEN_EXR_MULTILAYER'; i.color_depth = '16'
import types; h = bpy.data.objects['gun_hatch']; g = bpy.data.objects['gun_spin']; F_ = lambda n: bpy.data.objects[n]
def lamp(name, e, size=.1, col=(1, .62, .25)): l = bpy.data.lights.new(name, 'POINT'); l.energy = e; l.shadow_soft_size = size; l.color = col; o = bpy.data.objects.new(name, l); s.collection.objects.link(o); return o
def hatch(deg): h0, h1 = V(h['hinge0']), V(h['hinge1']); h.matrix_world = M.Translation(h0) @ M.Rotation(-math.radians(deg), 4, (h1 - h0).normalized()) @ M.Translation(-h0)
def show(prefix, on): [setattr(o, 'hide_render', not on) for o in bpy.data.objects if o.name.startswith(prefix)]
def stores(name, on): e = F_(name); [setattr(o, 'hide_render', not on) for o in e.children]
hatch(0); L = lamp('flash', 0); L2 = lamp('flash2', 0, .3)
if shot == 'C': [setattr(o, 'hide_render', True) for o in bpy.data.collections['Pilot'].objects]
if shot == 'B': r.use_motion_blur = True; r.motion_blur_shutter = .5
if shot == 'E': stores('AIM9X_L', False)
MUZ = V(h['muzzle'])
def pose(f):
    p, q, lens, roll = X.camera(shot, f); d = V(q) - V(p); m = d.to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ M.Rotation(math.radians(roll), 4, 'Z'); m.translation = V(p); s.camera.matrix_world = m; s.camera.data.lens = lens
    if shot == 'B': hatch(X.hatch(f)); g.rotation_euler = (0, math.radians(X.spin(f)), 0)
    if shot == 'D': n, k = X.missile(f); e = F_('AIM9X_L'); e.location = V(n); e.rotation_euler = V(k).to_track_quat('Y', 'Z').to_euler(); t = V(n) - V(k) * 3.4; L.location = t; L.data.energy = 0 if f < X.FIRE else 420 * (.8 + .4 * math.sin(f * 2.3)) if f < X.FIRE + 14 else 0; stores('AIM9X_L', f < X.FIRE + 34)
    if shot == 'E':
        for q_ in 'LR': n, k = X.bomb(q_, f); e = F_('JDAM_' + q_); e.location = V(n); e.rotation_euler = (-math.radians(k), 0, math.radians(3) * (f > 9))
for f in range(a, b, st):
    if shot == 'B':
        s.frame_start, s.frame_end = 0, 999                                                                              # keys around the picture, for the blur of the barrels
        for o in (g, s.camera): o.animation_data_clear()
        for d in (-1, 0, 1): pose(f + d); [o.keyframe_insert('rotation_euler', frame=f + d) for o in (g, s.camera)]; s.camera.keyframe_insert('location', frame=f + d)
        for o in (g, s.camera):
            for q in (getattr(o.animation_data.action, 'fcurves', None) or [fc for l in o.animation_data.action.layers for t in l.strips for b_ in t.channelbags for fc in b_.fcurves]):
                for k in q.keyframe_points: k.interpolation = 'LINEAR'
        s.frame_set(f); hatch(X.hatch(f)); on = X.firing(f); rr = np.random.default_rng(f); L.location = MUZ + V((-.10, .38, .10)); L.data.energy = 26 * rr.uniform(.5, 1.3) if on else 0; L2.location = MUZ + V((-.35, 1.0, .35)); L2.data.energy = 40 * rr.uniform(.4, 1.2) if on else 0
    else: pose(f)
    if shot == 'C': L.location = MUZ + V((-.2, .9, .25)); L.data.energy = 0
    r.filepath = os.path.abspath(f'{out}/{shot}_{f:04d}.exr'); bpy.ops.render.render(write_still=True)
    c_ = s.camera.matrix_world; np.save(f'{out}/{shot}_{f:04d}.npy', np.array([*c_.translation, *c_.col[0][:3], *c_.col[1][:3], *c_.col[2][:3], s.camera.data.lens / 36 * X.W]))
    if shot == 'C': break
