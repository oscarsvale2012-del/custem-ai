"""contact sheet through the first-person camera: python sheet.py rig.blend out.png Action:frame,frame Action:... [samples] [width]"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig
from mathutils import Vector
from PIL import Image, ImageDraw
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); sc = bpy.context.scene; ob = bpy.data.objects['Viewmodel']
sp = [a for a in sys.argv[3:] if ':' in a]; num = [int(a) for a in sys.argv[3:] if ':' not in a]; S = num[0] if num else 6; W = num[1] if len(num) > 1 else 480
if sc.world is None:
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.5, .56, .66, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
    for loc, s, e in (((1.0, -.4, 1.6), .7, 45), ((-1.2, .6, .9), .8, 28), ((0, 2.2, 1.0), 1.2, 40)):
        l = bpy.data.lights.new('a', 'AREA'); l.size = s; l.energy = e; o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, .3, -.1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = S; sc.cycles.use_denoising = True; sc.render.use_persistent_data = True; sc.render.resolution_x, sc.render.resolution_y = W, W * 9 // 16; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
ims = []
for a in sp:
    n, fr = a.split(':'); rig.assign(ob, bpy.data.actions[n])
    for f in fr.split(','):
        sc.frame_set(int(f)); sc.render.filepath = sys.argv[2] + '.t.png'; bpy.ops.render.render(write_still=True); i = Image.open(sc.render.filepath).convert('RGB'); ImageDraw.Draw(i).text((6, 4), f'{n} {int(f) / 60:.2f}s', (255, 230, 60)); ims.append(i)
c = 4 if len(ims) > 6 else 3 if len(ims) > 4 else 2 if len(ims) > 1 else 1; h = W * 9 // 16
s = Image.new('RGB', (W * c, h * ((len(ims) + c - 1) // c))); [s.paste(i, (W * (k % c), h * (k // c))) for k, i in enumerate(ims)]; s.save(sys.argv[2])
