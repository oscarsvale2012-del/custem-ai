"""python views.py file.blend out.png size spp "from to lens" "from to lens" ...   several views of the jet in one sheet (the file is loaded only once)"""
import bpy, sys, os, numpy as np, cv2, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from develop import develop, load
from mathutils import Vector as V
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); s = bpy.context.scene; r = s.render; r.engine = 'CYCLES'; c = s.cycles; c.samples = int(sys.argv[4]); c.use_adaptive_sampling = True; c.adaptive_threshold = .03; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transparent_max_bounces = 16; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
s.view_settings.view_transform = 'Raw'; r.resolution_x, r.resolution_y = 1600, 900; r.resolution_percentage = round(100 * float(sys.argv[3])); r.image_settings.file_format = 'OPEN_EXR'; r.use_persistent_data = True; t = sys.argv[2] + '.exr'; o = []
own = [ob for ob in bpy.data.objects if ob.users_collection and ob.users_collection[0].name == 'Pilot' and not ob.name.startswith(('R6_Torso', 'R6_Left', 'R6_Right'))]      # head and helmet: the pilot does not see his own
for v in sys.argv[5:]:
    f = [float(x) for x in v.split()]; p, q = V(f[:3]), V(f[3:6]); me = (p - V((0, 3.25, .82))).length < .08; [setattr(ob, 'hide_render', me) for ob in own]; s.camera.data.clip_start = .02; s.camera.rotation_euler = (q - p).to_track_quat('-Z', 'Y').to_euler(); s.camera.location = p; s.camera.data.lens = f[6]; r.filepath = os.path.abspath(t); bpy.ops.render.render(write_still=True); o.append((np.clip(develop(load(t), 1.), 0, 1) * 255 + .5).astype(np.uint8))
k = 2 if len(o) > 1 else 1; o += [o[0] * 0] * (-len(o) % k); cv2.imwrite(sys.argv[2], np.vstack([np.hstack(o[i:i + k]) for i in range(0, len(o), k)])); os.remove(t)
