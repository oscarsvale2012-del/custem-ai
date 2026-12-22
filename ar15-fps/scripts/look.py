"""quick look at the solids: python look.py out.png view[,view] samples"""
import bpy, sys, math, numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import kit, os, importlib
rifle = importlib.import_module(os.environ.get('GUN', 'rifle'))
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
COL = dict(anod=(.05, .05, .055), phos=(.09, .09, .09), poly=(.04, .042, .045), rubber=(.015, .015, .015), chrome=(.4, .4, .42), cerakote=(.12, .125, .135), mag=(.03, .03, .032), glass=(.3, .2, .6), brass=(.6, .4, .12), copper=(.6, .25, .12), follower=(.3, .3, .1), emitter=(.6, 0, 0), steel=(.55, .55, .55), blk=(.03, .03, .032), hogue=(.02, .02, .021), demag=(.04, .04, .042))
def mat(n):
    if n in bpy.data.materials: return bpy.data.materials[n]
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    c = next(v for k, v in COL.items() if n.startswith(k)); b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .42
    if n in ('chrome', 'brass', 'copper', 'steel', 'steel_frame'): b.inputs['Metallic'].default_value = 1
    bv = m.node_tree.nodes.new('ShaderNodeBevel'); bv.inputs[0].default_value = .0004; bv.samples = 4; m.node_tree.links.new(bv.outputs[0], b.inputs['Normal'])
    return m
for n, m, mt, bone, tex, ang in rifle.build():
    if bone == 'MagNew': continue
    o = kit.to_blender(n, m, mat(mt), ang=ang)
    w = o.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.8, .85, .9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
def area(loc, tgt, size, e):
    l = bpy.data.lights.new('a', 'AREA'); l.size = size; l.energy = e; o = bpy.data.objects.new('a', l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
area((.6, -.3, .9), (0, 0, 0), .5, 14); area((-.8, .1, .7), (0, 0, 0), .4, 10); area((0, -.9, .5), (0, 0, 0), .3, 6)
V = dict(right=((1.6, 0, 0), (.0, .09, -.06), 1.02, 1), left=((-1.6, 0, 0), (0, .09, -.06), 1.02, 1),
         rq=((.42, -.42, .30), (0, -.09, 0), 45, 0), lq=((-.40, -.40, .26), (0, -.09, 0), 45, 0), fq=((.55, .75, .25), (0, .12, -.03), 40, 0),
         sight=((.13, -.24, .15), (0, -.066, .05), 55, 0), sightf=((.14, .06, .13), (0, -.07, .05), 55, 0), ads=((0, -.30, rifle.sight.__globals__['AXIS_Z'] * .001) if hasattr(rifle, 'sight') else (0, -.3, .068), (0, 1, .068), 40, 0),
         mag=((.35, -.30, .1), (0, -.05, -.06), 50, 0), fore=((.32, .10, -.02), (0, .21, -.07), 45, 0), port=((.26, .04, .08), (0, -.06, 0), 45, 0))
if os.environ.get('GUN') == 'deagle':
    V = dict(left=((-1.6, 0, 0), (0, .021, -.052), .40, 1), right=((1.6, 0, 0), (0, .021, -.052), .40, 1), rq=((.28, -.26, .16), (0, -.01, -.035), 50, 0), lq=((-.28, -.24, .15), (0, -.01, -.035), 50, 0), fq=((-.24, .36, .10), (0, .02, -.03), 50, 0), ads=((0, -.36, rifle.AXIS_Z * .001), (0, 1, rifle.AXIS_Z * .001), 60, 0), top=((.02, -.02, .45), (0, .02, 0), 50, 0), low=((-.22, .12, -.22), (0, -.01, -.05), 45, 0))
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(sys.argv[3]); sc.cycles.use_denoising = True; sc.view_settings.view_transform = 'AgX'; sc.view_settings.exposure = 1.2
from PIL import Image
ims = []
for v in sys.argv[2].split(','):
    loc, tgt, f, orth = V[v]; cam = bpy.data.cameras.new(v); o = bpy.data.objects.new(v, cam); sc.collection.objects.link(o); sc.camera = o
    o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.clip_start = .005
    if orth: cam.type = 'ORTHO'; cam.ortho_scale = f; sc.render.resolution_x, sc.render.resolution_y = (1600, 480) if rifle.__name__ == 'rifle' else (1230, 810)
    else: cam.lens = f; sc.render.resolution_x, sc.render.resolution_y = 820, 540
    sc.render.filepath = f'/tmp/claude-0/s/903217257661/scratchpad/ar/v_{v}.png'; bpy.ops.render.render(write_still=True); ims.append(Image.open(sc.render.filepath).convert('RGB'))
W = max(i.size[0] for i in ims); cols = 2 if len(ims) > 2 else 1
if cols == 1: s = Image.new('RGB', (W, sum(i.size[1] for i in ims))); y = 0
if cols == 1:
    for i in ims: s.paste(i, (0, y)); y += i.size[1]
else:
    h = ims[0].size[1]; s = Image.new('RGB', (W * 2, h * ((len(ims) + 1) // 2)))
    for k, i in enumerate(ims): s.paste(i, (W * (k % 2), h * (k // 2)))
s.save(sys.argv[1])
