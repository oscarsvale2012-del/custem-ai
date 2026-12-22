"""short clip of the doors and bonnet opening
usage:  python animate.py car.blend frame_dir samples scale     (then join the frames with ffmpeg)"""
import sys, os, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1]))
import scene
out, smp, sc = os.path.abspath(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
os.makedirs(out, exist_ok=True)
s = bpy.context.scene
s.camera = next(o for o in bpy.data.objects if o.type == 'CAMERA' and '05_' in o.name)
s.cycles.samples = smp
s.render.resolution_x, s.render.resolution_y = int(1920 * sc), int(1080 * sc)
ease = lambda t: (lambda u: u * u * (3 - 2 * u))(min(max(t, 0), 1))
N = 44
for i in range(N):
    p = os.path.join(out, '%03d.png' % i)
    if os.path.exists(p):
        continue
    # bonnet first, then the doors
    scene.pose(ease(i / 26), ease((i - 17) / 24), ease((i - 20) / 23))
    s.render.filepath = p
    bpy.ops.render.render(write_still=True)
