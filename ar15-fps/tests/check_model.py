"""opens an exported 3D file again and compares it with the Rig module:  python check_model.py ../roblox AR15"""
import bpy, sys, os, re, numpy as np
out, name = sys.argv[1], sys.argv[2]
rig = open(f'{out}/src/Weapons/{name}/Rig.lua').read()
want = {m[0]: np.array([float(q) for q in m[1].split(',')]) for m in re.findall(r'\["([^"]+)"\] = \{ bone = "[^"]+", size = \{ ([^}]+) \}', rig)}
bad = 0
for ext in ('glb', 'fbx'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    f = f'{out}/{name}_Viewmodel.{ext}'
    (bpy.ops.import_scene.gltf if ext == 'glb' else bpy.ops.import_scene.fbx)(filepath=f)
    ob = {o.name: o for o in bpy.data.objects if o.type == 'MESH'}
    miss = set(want) ^ set(ob); big = 0; w = 0; tri = 0
    for n in set(want) & set(ob):
        o = ob[n]; me = o.data; me.calc_loop_triangles(); t = len(me.loop_triangles); tri += t; big = max(big, t)
        p = np.array([o.matrix_world @ v.co for v in me.vertices]); d = (p.max(0) - p.min(0))[[0, 2, 1]]
        k = d.max() / want[n].max(); w = max(w, np.abs(d / k - want[n]).max()) if ext == 'fbx' else max(w, np.abs(d - want[n]).max())
    im = [i for i in bpy.data.images if i.size[0]]
    good = not miss and big < 20000 and w < .002 and (ext == 'fbx' or len(im) >= 10)
    bad += not good
    print('PASS' if good else 'FAIL', os.path.basename(f), f'{os.path.getsize(f) / 1e6:.1f} MB, {len(ob)} parts, {tri} triangles, largest {big}, sizes off by {w:.4f} studs, {len(im)} pictures {sorted({i.size[0] for i in im})}', 'missing: ' + str(miss) if miss else '')
sys.exit(bad > 0)
