"""python render.py file.blend out.exr [--size 1] [--spp 48] [--part u0 v0 u1 v1] [--cam x y z rx ry rz lens] [--look from to lens] [--res w h] [--frame n]   (renders in linear light)"""
import bpy, sys, os, argparse
a = argparse.ArgumentParser(); a.add_argument('blend'); a.add_argument('out'); a.add_argument('--size', type=float, default=1); a.add_argument('--spp', type=int, default=48); a.add_argument('--part', type=float, nargs=4); a.add_argument('--cam', type=float, nargs=7); a.add_argument('--look', type=float, nargs=7, help='from x y z, to x y z, lens'); a.add_argument('--res', type=int, nargs=2); a.add_argument('--frame', type=int); a = a.parse_args()
bpy.ops.wm.open_mainfile(filepath=a.blend); s = bpy.context.scene; r = s.render; r.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = a.spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 7; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.transparent_max_bounces = 10; c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 4; s.view_settings.view_transform = 'Raw' if 'Raw' in [x.identifier for x in s.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'

if a.res: r.resolution_x, r.resolution_y = a.res
if a.frame is not None: s.frame_set(a.frame)
r.resolution_percentage = round(100 * a.size); r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.filepath = os.path.abspath(a.out); r.threads_mode = 'AUTO'; r.use_persistent_data = False
if a.part: u0, v0, u1, v1 = a.part; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = u0 / r.resolution_x, u1 / r.resolution_x, 1 - v1 / r.resolution_y, 1 - v0 / r.resolution_y
if a.cam:
    from math import radians as R
    s.camera.location = a.cam[:3]; s.camera.rotation_euler = [R(x) for x in a.cam[3:6]]; s.camera.data.lens = a.cam[6]
if a.look:
    from mathutils import Vector as V
    p, q = V(a.look[:3]), V(a.look[3:6]); s.camera.matrix_world.identity(); s.camera.rotation_euler = (q - p).to_track_quat('-Z', 'Y').to_euler(); s.camera.location = p; s.camera.data.lens = a.look[6]
bpy.ops.render.render(write_still=True)
