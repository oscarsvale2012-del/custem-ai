"""Beauty shots on a dark set (GUN=deagle for the pistol):  python studio.py gun.blend out_dir name[,name] width samples"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import glass
from mats import N
# name: camera position, target (metres, gun space), lens, f-stop, grip folded?
V = dict(
    Rifle=((1.02, 1.02, .30), (0, -.005, -.045), 50, 11),
    Side=((2.30, .02, .06), (0, .02, -.055), 72, 16),
    Sight=((.21, -.36, .20), (0, -.045, .045), 62, 6.3),
    Suppressor=((.36, .86, .10), (0, .41, -.01), 60, 7),
    Receiver=((.44, .06, .07), (0, -.075, -.035), 58, 8),
    Foregrip=((-.38, .42, -.01), (0, .222, -.062), 58, 7),
)

FLOOR = -.262
if os.environ.get('GUN') == 'deagle':
    FLOOR = -.150
    V = dict(
        Deagle=((-.50, .34, .13), (0, .018, -.050), 62, 11),
        DeagleSide=((-.86, .021, .01), (0, .021, -.052), 74, 16),
        DeagleRear=((-.20, -.27, .13), (0, -.030, -.014), 56, 9),
        DeagleGrip=((-.30, -.13, -.05), (0, -.052, -.066), 66, 9),
        DeagleMuzzle=((-.17, .30, .055), (0, .105, -.004), 54, 8),
    )


def main():
    gb, out, names, w, s = sys.argv[1], sys.argv[2], sys.argv[3].split(','), int(sys.argv[4]), int(sys.argv[5])
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=gb)
    sc = bpy.context.scene
    g = bpy.data.objects.get('AR15_SightGlass')
    if g:
        g.data.materials.clear(); g.data.materials.append(glass.material())
    col = sc.collection
    # rough dark stone under the rifle, a wall that falls off into black
    m = bpy.data.materials.new('Slab'); k = N(m); P = k.n('NewGeometry').outputs['Position']
    a, b = k.noise(P, 3.0, 8, .62), k.noise(P, 60, 5, .6)
    pr, o_, bp = k.n('BsdfPrincipled'), k.n('OutputMaterial'), k.n('Bump')
    k.put(pr.inputs['Base Color'], k.mix(k.ramp(a, .3, .7), (.012, .013, .015), (.034, .035, .038))); k.put(pr.inputs['Roughness'], k.mixf(k.ramp(a, .35, .65), .28, .62))
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = .5, .0008; k.link(b, bp.inputs['Height']); k.link(bp.outputs[0], pr.inputs['Normal']); k.link(pr.outputs[0], o_.inputs[0])
    me = bpy.data.meshes.new('Slab'); z = FLOOR; me.from_pydata([(-6, -6, z), (6, -6, z), (6, 6, z), (-6, 6, z)], [], [(0, 1, 2, 3)]); me.materials.append(m); col.objects.link(bpy.data.objects.new('Slab', me))
    wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (.010, .012, .016, 1)

    def light(loc, tgt, sx, sy, e, c):
        l = bpy.data.lights.new('L', 'AREA'); l.shape, l.size, l.size_y, l.energy, l.color = 'RECTANGLE', sx, sy, e, c
        o = bpy.data.objects.new('L', l); col.objects.link(o); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = False
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); col.objects.link(cam); sc.camera = cam
    r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = s; sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .02
    r.resolution_x, r.resolution_y = w, w * 9 // 16; sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = 'AgX', 'AgX - High Contrast', .9
    for n in names:
        for o in [o for o in bpy.data.objects if o.type == 'LIGHT']:
            bpy.data.objects.remove(o)
        p, t, f, fs = V[n]; sx = 1 if p[0] > 0 else -1
        light((sx * .7, .1, 1.5), (0, 0, -.03), 1.7, .35, 42, (1, .97, .93))          # long strip above, draws the edges
        light((sx * 1.8, -.9, .35), (0, 0, -.05), .5, 1.1, 16, (.74, .86, 1))           # cool side
        light((-sx * 1.2, .6, .55), (0, 0, 0), .35, 1.3, 26, (1, .66, .38))            # warm rim from behind
        light((sx * .4, 1.7, .2), (0, .3, 0), .5, .5, 7, (.85, .92, 1))
        cam.location = p; cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = f; cam.data.clip_start = .01
        cam.data.dof.use_dof, cam.data.dof.focus_distance, cam.data.dof.aperture_fstop = True, (Vector(t) - Vector(p)).length, fs * 2.2
        r.filepath = os.path.join(out, n + '.png'); bpy.ops.render.render(write_still=True); print('STILL', n, flush=True)


main()
