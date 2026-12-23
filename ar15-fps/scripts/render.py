"""python render.py scene.blend out_dir first last step width samples   (skips frames that exist, so it can be stopped and resumed, or run twice side by side)"""
import bpy, sys, os, time
bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
out = sys.argv[2]; a, b, st, w, s = map(int, sys.argv[3:8]); os.makedirs(out, exist_ok=True)
sc = bpy.context.scene; r = sc.render
r.resolution_x, r.resolution_y, r.resolution_percentage = w, w * 9 // 16, 100
sc.cycles.samples = s
sc.cycles.denoising_quality = 'BALANCED'
r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.compression = 'PNG', 'RGB', 30
r.motion_blur_shutter = .5 * min(st, 2)                # half of the time between two film frames
for f in range(a, b + 1, st):
    p = os.path.join(out, f'{f:05d}.png')
    if os.path.exists(p):
        continue
    open(p, 'w').close()                                   # claim it
    t = time.time(); sc.frame_set(f); r.filepath = p; bpy.ops.render.render(write_still=True)
    print('FRAME', f, f'{time.time() - t:.1f}s', flush=True)
