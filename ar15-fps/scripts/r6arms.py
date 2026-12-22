"""Roblox R6 arms: one solid block each, exactly 1 x 2 x 1 studs, named "Left Arm" / "Right Arm".
Sleeve, glove, seams and folds are only texture.   python r6arms.py work_dir texture_dir [size]"""
import bpy, sys, os, math, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mats
from mats import N

STUD = 104.0                    # millimetres per stud at the scale of the rifle
W, L = STUD, 2 * STUD           # arm frame: y from the shoulder end (0) to the hand end (L), +z = back of the hand


def material():
    m = bpy.data.materials.new('arm_src')
    k = N(m)
    geo = k.n('NewGeometry')
    P = k.vec('SCALE', geo.outputs['Position'], scale=1000.0)
    s = k.n('SeparateXYZ'); k.link(P, s.inputs[0]); X, Y, Z = s.outputs
    sv = k.math('SUBTRACT', L, Y)                                       # distance from the hand end
    su = k.math('ADD', X, Z)
    A = lambda a: k.math('ABSOLUTE', a)
    band = lambda v, c, w, e=.25: k.ramp(A(k.math('SUBTRACT', v, c)), w + e, w - e)
    tri = lambda v, per: k.math('PINGPONG', k.math('DIVIDE', v, per / 2), 1.0)
    big, mid, fine = k.noise(P, .018, 4), k.noise(P, .10, 5, .62), k.noise(P, 1.1, 3)
    glove = k.ramp(sv, 73.5, 72.5)
    strap = band(sv, 60, 8.5)
    nz = k.n('SeparateXYZ'); k.link(geo.outputs['Normal'], nz.inputs[0])
    topf = k.ramp(nz.outputs[2], .5, .8)
    under = k.ramp(nz.outputs[2], -.2, -.5)
    # moulded guard across the back of the hand, in four pads
    gu = k.math('MULTIPLY', k.math('MULTIPLY', band(sv, 25, 11.5, .5), k.ramp(A(X), 43, 42)), topf)
    gaps = k.math('MAXIMUM', band(A(X), 0, 1.0), band(A(X), 21, 1.0))
    gu = k.math('MULTIPLY', gu, k.math('SUBTRACT', 1.0, gaps))
    leather = k.math('MAXIMUM', under, k.ramp(sv, 6.5, 5.5))
    blob = lambda sc, off, lo, hi: k.ramp(k.noise(k.vec('ADD', k.vec('MULTIPLY', P, (1.0, .62, 1.0)), off), sc, 3, .5), lo, hi)
    camo = k.mix(blob(.022, (3, 9, 1), .47, .53), (.060, .066, .038), (.112, .096, .058))
    camo = k.mix(blob(.033, (31, 5, 17), .54, .58), camo, (.036, .042, .023))
    camo = k.mix(blob(.048, (7, 41, 23), .62, .65), camo, (.040, .026, .015))
    camo = k.mix(blob(.064, (57, 11, 3), .67, .69), camo, (.160, .145, .102))
    rip = k.math('MAXIMUM', k.ramp(tri(su, 5.6), .86, 1.0), k.ramp(tri(sv, 5.6), .86, 1.0))
    # cloth folds bunching towards the cuff
    warp = k.math('ADD', k.math('MULTIPLY', k.noise(P, .020, 3), 95.0), k.math('MULTIPLY', su, .16))
    f = k.math('SINE', k.math('MULTIPLY', k.math('ADD', sv, warp), .205))
    f2 = k.math('SINE', k.math('MULTIPLY', k.math('ADD', sv, k.math('MULTIPLY', warp, -1.3)), .118))
    folds = k.math('ADD', k.math('MULTIPLY', k.math('SUBTRACT', 1.0, k.math('POWER', A(f), .7)), 1.25), k.math('MULTIPLY', k.math('SUBTRACT', 1.0, k.math('POWER', A(f2), .8)), 1.5))
    folds = k.math('MULTIPLY', folds, k.ramp(sv, 84, 96))
    stv = k.math('MAXIMUM', band(sv, 79.5, .35, .15), band(sv, 84, .35, .15))
    st = k.math('MULTIPLY', stv, k.ramp(tri(su, 3.0), .30, .45))
    hs = k.math('ADD', folds, k.math('ADD', k.math('MULTIPLY', tri(k.math('ADD', su, sv), 1.0), .05), k.math('ADD', k.math('MULTIPLY', rip, .09), k.math('MULTIPLY', st, .3))))
    hs = k.math('SUBTRACT', hs, k.math('MULTIPLY', band(sv, 77, .6), .6))
    # glove: knit back, grained leather, guard, strap with a pull tab
    vo = k.n('TexVoronoi', feature='DISTANCE_TO_EDGE'); k.link(P, vo.inputs['Vector']); vo.inputs['Scale'].default_value = .55
    hg = k.mixf(leather, k.math('MULTIPLY', k.math('MULTIPLY', tri(su, 1.5), tri(sv, 1.2)), .16), k.math('MULTIPLY', k.ramp(vo.outputs[0], 0, .16), .10))
    hg = k.math('ADD', hg, k.math('MULTIPLY', k.noise(P, .045, 4), 1.4))
    seam = k.math('MULTIPLY', band(sv, 44, .7), k.math('SUBTRACT', 1.0, under))
    ss = k.math('MULTIPLY', k.math('MULTIPLY', k.math('MAXIMUM', band(sv, 41.4, .33, .15), band(sv, 46.6, .33, .15)), k.ramp(tri(su, 3.0), .3, .45)), k.math('SUBTRACT', 1.0, under))
    hg = k.math('ADD', k.math('SUBTRACT', hg, k.math('MULTIPLY', seam, .6)), k.math('MULTIPLY', ss, .28))
    hg = k.math('ADD', hg, k.math('MULTIPLY', gu, 2.4))
    tab = k.math('MULTIPLY', k.math('MULTIPLY', band(sv, 60, 6.6), k.ramp(A(k.math('SUBTRACT', X, 12)), 21, 20.4)), topf)
    hg = k.math('ADD', hg, k.math('ADD', k.math('MULTIPLY', strap, k.math('ADD', 1.3, k.math('MULTIPLY', tri(su, 1.3), .15))), k.math('MULTIPLY', tab, 1.0)))
    h = k.mixf(glove, k.math('ADD', hs, 2.2), hg)
    # colour
    back = k.mix(k.ramp(mid, .3, .75), (.100, .077, .050), (.150, .117, .078))
    lea = k.mix(k.ramp(mid, .35, .8), (.017, .0165, .016), (.042, .039, .036))
    guC = k.mix(k.ramp(k.math('ADD', k.math('MULTIPLY', mid, .8), k.math('MULTIPLY', fine, .3)), .58, .74), (.0125, .0125, .0128), (.046, .046, .046))
    c = k.mix(leather, back, lea); c = k.mix(ss, c, (.20, .17, .12)); c = k.mix(strap, c, (.021, .021, .021)); c = k.mix(gu, c, guC)
    cs = k.mix(k.math('MULTIPLY', rip, .22), camo, (.15, .14, .10)); cs = k.mix(k.math('MULTIPLY', st, .7), cs, (.15, .14, .10))
    cs = k.mix(k.math('MULTIPLY', k.ramp(folds, .9, .1), .42), cs, (.018, .018, .012))
    c = k.mix(glove, cs, c)
    crease = k.math('MAXIMUM', band(sv, 73, 1.6, 1.4), k.math('MULTIPLY', seam, .7))
    c = k.mix(k.math('MULTIPLY', crease, .8), c, (.006, .006, .005))
    dirt = k.math('MULTIPLY', k.ramp(k.math('ADD', big, k.math('MULTIPLY', mid, .5)), .72, .95), .45)
    c = k.mix(dirt, c, (.070, .054, .038))
    r = k.mixf(leather, .86, k.mixf(k.ramp(mid, .4, .7), .60, .42)); r = k.mixf(strap, r, .74); r = k.mixf(gu, r, k.mixf(mid, .34, .52)); r = k.mixf(glove, .88, r); r = k.mixf(dirt, r, .9)
    bv = k.n('Bevel', samples=6); bv.inputs['Radius'].default_value = .004
    bp = k.n('Bump'); bp.inputs['Strength'].default_value = 1; bp.inputs['Distance'].default_value = .001
    k.link(h, bp.inputs['Height']); k.link(bv.outputs[0], bp.inputs['Normal'])
    pr, out, em = k.n('BsdfPrincipled'), k.n('OutputMaterial'), k.n('Emission')
    k.put(pr.inputs['Base Color'], c); k.put(pr.inputs['Roughness'], r); k.link(bp.outputs[0], pr.inputs['Normal']); k.link(pr.outputs[0], out.inputs[0])
    mats.CH['arm_src'] = dict(k=k, color=c, rough=r, pr=pr, out=out, em=em)
    return m


def mesh(name):
    """block with a hairline bevel; every face is its own clean UV sheet"""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = (v.co.x * W, (v.co.y + .5) * L, v.co.z * W)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=3.2, segments=3, profile=.5, affect='EDGES')
    bmesh.ops.triangulate(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new('UVMap')
    # sheet layout in mm: four long sides next to each other, both ends above
    cell = {(0, 1): (0, 0), (0, -1): (1, 0), (1, 1): (2, 0), (1, -1): (3, 0), (2, 1): (0, 1), (2, -1): (1, 1)}
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]) + (1e-3 if i == 0 else 0))
        sg = 1 if n[ax] > 0 else -1
        key = {2: 0, 0: 1, 1: 2}[ax]
        cu, cv = cell[(key, sg)]
        for l in f.loops:
            x, y, z = l.vert.co
            if key == 0:
                u, v = x * sg + W / 2, y
            elif key == 1:
                u, v = -z * sg + W / 2, y
            else:
                u, v = -x * sg + W / 2, z + W / 2
            l[uv].uv = ((cu * (W + 8) + u + 4) / 452, (cv * (L + 8) + v + 4) / 452)
    for v in bm.verts:
        v.co *= .001
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


if __name__ == '__main__':
    work, tex = sys.argv[1:3]
    size = int(sys.argv[3]) if len(sys.argv) > 3 else 1024
    bpy.ops.wm.read_factory_settings(use_empty=True)
    o = mesh('Right Arm')
    m = material()
    o.data.materials.append(m)
    w = o.modifiers.new('w', 'WEIGHTED_NORMAL'); w.keep_sharp = False
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.modifier_apply(modifier='w')
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = False; sc.render.bake.margin = 10
    n = m.node_tree.nodes.new('ShaderNodeTexImage'); m.node_tree.nodes.active = n
    for ch, sp in (('color', 6), ('rough', 3), ('normal', 6)):
        t = time.time(); sc.cycles.samples = sp
        i = bpy.data.images.new('Arms_' + ch, size, size); i.colorspace_settings.name = 'sRGB' if ch == 'color' else 'Non-Color'
        n.image = i; mats.channel('arm_src', ch)
        bpy.ops.object.bake(type='NORMAL' if ch == 'normal' else 'EMIT', use_clear=True)
        i.filepath_raw = f'{tex}/Arms_{ch}.png'; i.file_format = 'PNG'; i.save()
        print('Arms', ch, round(time.time() - t, 1), 's', len(o.data.polygons), 'triangles', flush=True)
    from PIL import Image
    Image.new('L', (64, 64), 0).save(f'{tex}/Arms_metal.png')
