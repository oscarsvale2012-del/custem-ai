"""Builds the whole car and saves the .blend
usage:  python build.py out.blend"""
import sys, os, time, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
t = time.time()
import textures
textures.build()
textures.engine_labels()
import body, front, rear, glazing, wheels, interior, engine, scene
o = body.build_panels()
L = o['L']
body.skirts()
front.build_front(L)
front.intercooler()
front.headlamps()
front.splitter()
front.gtr_badge((-.752, -.01, .624), (0, -1, 0), (0, 0, 1), 1.12)
rear.bumper()
rear.lamps(o['lamps'])
rear.wing()
rear.details()
glazing.glass(L)
glazing.cowl(L)
glazing.mirrors()
glazing.handles(o['door_hole'])
glazing.flank(o['wing_marker'])
glazing.understructure()
print('exterior', round(time.time() - t, 1))
wheels.build()
interior.build(L)
engine.build(L)
interior.rig_doors()
engine.rig_bonnet()
scene.controls()
scene.garage()
scene.lights()
scene.detail_lights()
scene.cameras()
scene.render_settings()
bpy.context.scene.camera = scene.CAMS['01_Hero']
s = bpy.context.scene
s.unit_settings.system = 'METRIC'
print('built', round(time.time() - t, 1), 's; objects', len(bpy.data.objects), 'faces', sum(len(m.polygons) for m in bpy.data.meshes))
out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else 'nissan_skyline_r34.blend')
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('saved', out, round(os.path.getsize(out) / 1e6, 1), 'MB')
