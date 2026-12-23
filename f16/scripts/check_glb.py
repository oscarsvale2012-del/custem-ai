"""python check_glb.py F16_Models.glb jet.blend out.blend    the game file in the light of the film, back sides invisible like in Roblox; then look at it with views.py"""
import bpy, sys, os
glb, blend, out = [os.path.abspath(p) for p in sys.argv[1:4]]; bpy.ops.wm.open_mainfile(filepath=blend); D = bpy.data; [D.objects.remove(o) for o in list(D.objects) if o.type not in ('CAMERA', 'LIGHT')]; old = set(D.objects); bpy.ops.import_scene.gltf(filepath=glb); c = D.collections.get('Pilot') or D.collections.new('Pilot')
for o in set(D.objects) - old:
    if o.name.startswith('Pilot_'): [q.objects.unlink(o) for q in list(o.users_collection)]; c.objects.link(o); o.name = o.name.replace('Pilot_L', 'R6_L').replace('Pilot_R', 'R6_R').replace('Pilot_T', 'R6_T')
for m in {s.material for o in set(D.objects) - old if o.type == 'MESH' for s in o.material_slots}:
    if m.name.startswith(('Glass', 'HUD', 'Screens')): continue
    t = m.node_tree; N, L = t.nodes, t.links; u = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); a = u.inputs[0].links[0].from_socket; x = N.new('ShaderNodeMixShader'); g = N.new('ShaderNodeNewGeometry'); L.new(g.outputs['Backfacing'], x.inputs[0]); L.new(a, x.inputs[1]); L.new(N.new('ShaderNodeBsdfTransparent').outputs[0], x.inputs[2]); L.new(x.outputs[0], u.inputs[0])
bpy.ops.wm.save_as_mainfile(filepath=out)
