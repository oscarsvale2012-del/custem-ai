"""Bake the preview corridor, light included, so that every film frame is fast:
python bake_world.py work_dir [size] [samples]   ->  work_dir/corridor_raw.blend + c_<A|B>_{light_dn.exr,albedo,normal,wet}"""
import bpy, sys, os, time, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import world

REACH = 25.0                                             # how far the player gets


def op(o):
    bpy.ops.object.select_all(action='DESELECT')
    for q in o:
        q.select_set(True)
    bpy.context.view_layer.objects.active = o[0]


def main():
    work = sys.argv[1]; size = int(sys.argv[2]) if len(sys.argv) > 2 else 4096; spp = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    col = world.build()
    obs = [o for o in col.objects if o.type == 'MESH']
    for o in obs:
        if o.modifiers:
            op([o]); bpy.ops.object.modifier_apply(modifier=o.modifiers[0].name)
    op(obs); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.name = o.data.name = 'Corridor'
    me = o.data
    # which faces can the player ever see, and from how near?
    tree = BVHTree.FromPolygons([v.co[:] for v in me.vertices], [p.vertices[:] for p in me.polygons])
    eyes = [Vector((x, y, world.EYE)) for y in np.arange(-.2, REACH, 1.3) for x in (-.15, .15)]
    near = np.full(len(me.polygons), 1e9)
    for p in me.polygons:
        vs = [me.vertices[i].co for i in p.vertices]
        pts = [p.center] + [p.center.lerp(v, .9) for v in vs] + [p.center.lerp(v, .45) for v in vs]
        for q in pts:
            a = q + p.normal * 1e-3
            for e in eyes:
                d = e - a
                if d.dot(p.normal) <= 0:
                    continue
                l = d.length
                if l < near[p.index] and tree.ray_cast(a, d / l, l)[0] is None:
                    near[p.index] = l
    seen = near < 1e8
    print('faces', len(near), 'visible', int(seen.sum()), round(time.time() - t0, 1), 's', flush=True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0, scale_to_bounds=False, correct_aspect=False)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
    from bpy_extras.mesh_utils import mesh_linked_uv_islands
    uv = me.uv_layers[0].data
    isl = mesh_linked_uv_islands(me)
    for s in isl:
        d = near[s].min(); k = min(1.0, max(.12, 2.6 / d)) if d < 1e8 else .004
        for l in [l for i in s for l in me.polygons[i].loop_indices]:
            uv[l].uv = uv[l].uv * k
    # two sheets: floor and right wall / everything else, split so that both fill up equally
    ar = np.array([p.area for p in me.polygons]); w = np.where(seen, np.clip(2.6 / near, .12, 1) ** 2, 0) * ar
    c = np.array([p.center[:] for p in me.polygons]); side_ = np.zeros(len(isl), int); order = sorted(range(len(isl)), key=lambda i: c[isl[i], 0].mean() - 3 * (c[isl[i], 2].mean() < .05)); tot = 0
    for i in order:
        side_[i] = tot > w.sum() / 2; tot += w[isl[i]].sum()
    sheet = np.zeros(len(me.polygons), int)
    for i, s in enumerate(isl):
        sheet[s] = side_[i]
    slots = [m for m in me.materials]
    mi = np.empty(len(me.polygons), int); me.polygons.foreach_get('material_index', mi)
    parts = []
    for k in (0, 1):
        q = o.copy(); q.data = me.copy(); q.name = q.data.name = 'Corridor' + 'AB'[k]; sc.collection.objects.link(q)
        import bmesh
        bm = bmesh.new(); bm.from_mesh(q.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if sheet[f.index] != k], context='FACES'); bm.to_mesh(q.data); bm.free()
        op([q]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.pack_islands(rotate=True, margin_method='ADD', margin=.0006, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
        parts.append(q)
    bpy.data.objects.remove(o)
    print('unwrapped', round(time.time() - t0, 1), 's', flush=True)
    sc.render.engine = 'CYCLES'; cy = sc.cycles
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.sample_clamp_indirect, cy.use_light_tree = 5, 4, 1, 3, True
    sc.render.bake.margin = 6
    b = sc.render.bake
    res = {}
    for q, n in zip(parts, 'AB'):
        for ch, typ, sp in (('light', 'DIFFUSE', spp), ('albedo', 'DIFFUSE', 1), ('normal', 'NORMAL', 1), ('wet', 'ROUGHNESS', 1)):
            t = time.time(); cy.samples = sp
            im = bpy.data.images.new(f'{n}_{ch}', size, size, alpha=False, float_buffer=ch == 'light'); im.colorspace_settings.name = 'Non-Color' if ch != 'albedo' else 'sRGB'
            for m in q.data.materials:
                nt = m.node_tree; x = nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage'); x.name = 'BAKE'; x.image = im; nt.nodes.active = x
            b.use_pass_direct = b.use_pass_indirect = ch == 'light'; b.use_pass_color = ch == 'albedo'
            op([q]); bpy.ops.object.bake(type=typ, use_clear=True, normal_space='OBJECT')
            im.filepath_raw = f'{work}/c_{n}_{ch}.' + ('exr' if ch == 'light' else 'png'); im.file_format = 'OPEN_EXR' if ch == 'light' else 'PNG'; im.save(); res[n, ch] = im
            print(' ', n, ch, round(time.time() - t, 1), 's', flush=True)
    for q in 'AB':
        world.denoise(f'{work}/c_{q}_light.exr', f'{work}/c_{q}_light_dn.exr')
    bpy.ops.wm.save_as_mainfile(filepath=f'{work}/corridor_raw.blend', compress=True)
    print('baked', round(time.time() - t0, 1), 's')


main()
