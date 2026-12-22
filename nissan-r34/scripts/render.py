"""render stills from the saved file
usage:  python render.py car.blend outdir samples scale camera[:bonnet:right:left] ..."""
import sys, os, time, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1]))
import scene
out, smp, sc = sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
for a in sys.argv[5:]:
    n, *p = a.split(':')
    p = [float(x) for x in p] + [0] * 3
    ob = next(o for o in bpy.data.objects if o.type == 'CAMERA' and n in o.name)
    scene.pose(*p[:3])
    s = bpy.context.scene
    s.camera = ob
    s.cycles.samples = smp
    s.render.resolution_x, s.render.resolution_y = (int(v * sc) for v in ob['res'])
    s.render.filepath = os.path.join(os.path.abspath(out), ob.name + '.png')
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(ob.name, round(time.time() - t, 1), 's')
