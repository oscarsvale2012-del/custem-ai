"""python photo.py jet.blend work_dir out.png width spp bank pitch height_km "from to lens" [roll] [burner 0..1]   a big photo of the banked jet above the clouds (needs SKY and PUFFS)"""
import bpy, sys, os, math, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector as V, Matrix as M
import shots as X, film as FM, fx
from develop import develop
blend, work, out, W, spp, bank, pitch, hk, look = sys.argv[1:10]; W, spp = int(W), int(spp); H = W * 9 // 16; roll = float(sys.argv[10]) if len(sys.argv) > 10 else 0; burn = float(sys.argv[11]) if len(sys.argv) > 11 else 0; g = [float(v) for v in look.split()]; X.W, X.H = FM.W, FM.H = W, H
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend)); s = bpy.context.scene; r = s.render; r.engine = 'CYCLES'; c = s.cycles; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .015; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transparent_max_bounces = 16; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4
r.film_transparent = True; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100; s.view_layers[0].use_pass_z = True; s.view_settings.view_transform = 'Raw'; i = r.image_settings
if hasattr(i, 'media_type'): i.media_type = 'MULTI_LAYER_IMAGE'
i.file_format = 'OPEN_EXR_MULTILAYER'; i.color_depth = '16'; p, q = V(g[:3]), V(g[3:6]); m = (q - p).to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ M.Rotation(math.radians(roll), 4, 'Z'); m.translation = p; s.camera.matrix_world = m; s.camera.data.clip_start = .02; me = (p - V((0, 3.25, .82))).length < .08
if me: [setattr(o, 'hide_render', True) for o in bpy.data.collections['Pilot'].objects if not o.name.startswith(('R6_Torso', 'R6_Left', 'R6_Right'))]                    # he does not see his own head
s.camera.data.lens = g[6]; t = os.path.abspath(f'{work}/photo_{W}.exr'); r.filepath = t; os.environ.get('REUSE') and os.path.exists(t) or bpy.ops.render.render(write_still=True)
cam = np.array([*m.translation, *m.col[0][:3], *m.col[1][:3], *m.col[2][:3], g[6] / 36 * W]); R = FM.rot('x', float(pitch)) @ FM.rot('y', float(bank)); a = np.radians(128 - FM.AZ); mp = lambda v: (v[0] * np.cos(a) + v[1] * np.sin(a), v[2], -v[0] * np.sin(a) + v[1] * np.cos(a))
row = [*(np.array(mp(R @ cam[:3] / 1000)) + [0, float(hk), 0]), *mp(R @ cam[3:6]), *mp(R @ cam[6:9]), *mp(R @ cam[9:12]), cam[12]]; open(f'{work}/photo.txt', 'w').write(' '.join('%.7f' % v for v in row) + '\n'); subprocess.run([os.environ['SKY'], f'{work}/photo.bin', str(W), '6' if W > 1500 else '2', '4.9', '1', f'{work}/photo.txt', str(H)], check=True)
sky = np.fromfile(f'{work}/photo.bin', np.float32)\
    .reshape(H, W, 3); sky = cv2.GaussianBlur(sky, (0, 0), 1.6 * W / 1280)                                             # the background is a little out of focus
C, A, Z = FM.load(t); Z = np.where((Z > 1e4) | (A[..., 0] < .35), 1e6, Z).astype(np.float32); v = fx.View((C + sky * (1 - A)).astype(np.float32), Z, (cam[:3], cam[3:6], cam[6:9], cam[9:12], cam[12]), FM.SUN)
if burn: fx.afterburner(v, np.array([0, 8 - 14.38, .05]), np.array([0, -1., 0]), 3, burn)
v.paint(); I = np.nan_to_num(v.I); y, x = np.mgrid[0:H, 0:W]; k = W / 1280; I = fx.finish(I, .07, (3 * k, 9 * k, 30 * k)); I *= (1 - .14 * (((x / W - .5) * 1.7) ** 2 + ((y / H - .5) * 1.4) ** 2))[..., None].astype(np.float32); o = np.clip(develop(I[..., ::-1].astype(np.float32).copy(), 1.), 0, 1); b = cv2.GaussianBlur(o, (0, 0), 1.1); o = np.clip(o + (o - b) * .45, 0, 1); cv2.imwrite(out, (o * 255 + .5).astype(np.uint8)); os.remove(f'{work}/photo.bin'); print('photo', out)
