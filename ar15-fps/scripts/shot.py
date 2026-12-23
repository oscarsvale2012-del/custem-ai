"""look at the textured gun: python shot.py gun.blend out.png views samples"""
import bpy, sys, math
from mathutils import Vector
from PIL import Image
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); sc = bpy.context.scene
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import glass
for o in bpy.data.objects:
    if o.name == 'AR15_SightGlass': o.data.materials.clear(); o.data.materials.append(glass.material())
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; b = w.node_tree.nodes['Background']; b.inputs[0].default_value = (.35, .42, .55, 1); b.inputs[1].default_value = .35
def area(loc, tgt, sx, sy, e, c=(1, 1, 1)):
    l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = sx, sy; l.energy = e; l.color = c; o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((.7, -.2, .9), (0, .05, 0), .9, .25, 26, (1, .95, .88)); area((-.9, .2, .6), (0, .05, 0), .8, .3, 20, (.85, .92, 1)); area((0, -.9, .7), (0, 0, 0), .5, .2, 9); area((0, 1.3, .5), (0, .1, 0), .5, .5, 14)
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, -.21)); p = bpy.data.materials.new('fl'); p.use_nodes = True; p.node_tree.nodes['Principled BSDF'].inputs[0].default_value = (.09, .09, .095, 1); bpy.context.object.data.materials.append(p)
V = dict(right=((1.7, 0, .12), (0, .09, -.05), 62), left=((-1.7, 0, .12), (0, .09, -.05), 62), rq=((.42, -.42, .30), (0, -.09, 0), 45), lq=((-.40, -.40, .26), (0, -.09, 0), 45), fq=((.55, .75, .25), (0, .12, -.03), 40),
         sight=((.13, -.24, .15), (0, -.066, .05), 55), sightf=((.14, .06, .13), (0, -.07, .05), 55), ads=((0, -.30, .069), (0, 1, .069), 40), back=((.02, -.25, .085), (0, -.1, .05), 60), mag=((.30, -.22, .02), (0, -.05, -.07), 50), fore=((.32, .12, -.02), (0, .21, -.08), 50), port=((.24, .02, .06), (0, -.06, 0), 50), low=((-.24, -.12, .02), (0, -.1, -.03), 50), supp=((.3, .45, .12), (0, .46, 0), 45), hg=((.16, .02, .16), (0, .16, 0), 40))
if os.environ.get('GUN') == 'deagle':
    V = dict(left=((-.62, .02, -.03), (0, .021, -.052), 55), right=((.62, .02, -.03), (0, .021, -.052), 55), rq=((.30, -.28, .16), (0, -.01, -.035), 52), lq=((-.30, -.26, .15), (0, -.01, -.035), 52), fq=((-.26, .40, .10), (0, .02, -.03), 52), ads=((0, -.36, .0155), (0, 1, .030), 60), brake=((-.17, .24, .05), (0, .12, -.004), 50), rear=((-.15, -.20, .08), (0, -.055, -.004), 50), grip=((-.24, -.10, -.06), (0, -.055, -.075), 52), text=((-.20, .05, .01), (0, .045, -.015), 45), muz=((-.13, .165, .0), (0, .135, -.012), 50))
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(sys.argv[4]); sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(sys.argv[5]) if len(sys.argv) > 5 else .3
sc.render.resolution_x, sc.render.resolution_y = 820, 540; ims = []
for v in sys.argv[3].split(','):
    loc, tgt, f = V[v]; cam = bpy.data.cameras.new(v); o = bpy.data.objects.new(v, cam); sc.collection.objects.link(o); sc.camera = o
    o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.clip_start = .005; cam.lens = f
    sc.render.filepath = sys.argv[2] + '.tmp.png'; bpy.ops.render.render(write_still=True); ims.append(Image.open(sc.render.filepath).convert('RGB'))
s = Image.new('RGB', (1640 if len(ims) > 1 else 820, 540 * ((len(ims) + 1) // 2)))
for k, i in enumerate(ims): s.paste(i, (820 * (k % 2), 540 * (k // 2)))
s.save(sys.argv[2])
