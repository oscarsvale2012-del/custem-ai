"""Build the gun, unwrap it, bake the textures:  python gun.py work_dir texture_dir [size] [set,set]
COLOURS=1 in front of the command: the shape is the same as last time, only colours, roughness and metal are baked again (seconds instead of minutes)"""
import bpy, sys, os, math, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, mats
rifle = mats.SRC                                          # the gun to build: environment variable GUN = rifle (default) or deagle

NAMES = {('Gun', 'Receiver'): 'AR15_Receiver', ('DustCover', 'Receiver'): 'AR15_DustCover', ('Bolt', 'Receiver'): 'AR15_Bolt', ('Charge', 'Receiver'): 'AR15_ChargingHandle',
         ('Selector', 'Receiver'): 'AR15_Selector', ('Trigger', 'Receiver'): 'AR15_Trigger', ('MagRelease', 'Receiver'): 'AR15_MagRelease', ('BoltCatch', 'Receiver'): 'AR15_BoltCatch',
         ('Gun', 'Handguard'): 'AR15_Handguard', ('Gun', 'Furniture'): 'AR15_Furniture', ('Foregrip', 'Furniture'): 'AR15_Foregrip', ('Mag', 'Magazine'): 'AR15_Magazine', ('Gun', 'Sight'): 'AR15_Sight',
         ('Suppressor', 'Handguard'): 'AR15_Suppressor', ('Muzzle', 'Handguard'): 'AR15_FlashHider'}
COVERS = {'AR15_Suppressor': 'AR15_FlashHider'}                # comes off in the game, so what is under it needs its own share of the texture


NAMES = getattr(rifle, 'NAMES', NAMES)
SETS = getattr(rifle, 'SETS', ('Sight', 'Magazine', 'Furniture', 'Receiver', 'Handguard'))
ALONE = getattr(rifle, 'ALONE', ('Magazine',))
SIZE = getattr(rifle, 'SIZE', {'Receiver': 2})


def op(objs, active=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active or objs[0]


def make(collection=None):
    """solids -> one object per moving part, unwrapped per texture set"""
    groups = {}
    for n, m, mt, bone, tex, ang in rifle.build():
        key = {'SightLens': 'AR15_SightGlass'}.get(n) or NAMES[(bone, tex)]
        if mt not in bpy.data.materials:
            bpy.data.materials.new('glass') if mt == 'glass' else mats.surface(mt)
        o = kit.to_blender(n, m, bpy.data.materials[mt], ang=ang)
        groups.setdefault(key, []).append((o, bone, tex))
    out = {}
    for key, L in groups.items():
        obs = [o for o, _, _ in L]
        op(obs)
        if len(obs) > 1:
            bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        o.name = o.data.name = key
        o['bone'], o['set'] = {'Muzzle': 'Gun'}.get(L[0][1], L[0][1]), L[0][2] if key != 'AR15_SightGlass' else 'Glass'
        o.modifiers.new('t', 'TRIANGULATE')
        bpy.ops.object.modifier_apply(modifier='t')
        w = o.modifiers.new('w', 'WEIGHTED_NORMAL')
        w.keep_sharp = True
        bpy.ops.object.modifier_apply(modifier='w')
        out[key] = o
    everything = [o for o in out.values()]
    for s in sorted({o['set'] for o in out.values()}):
        mine = [o for o in out.values() if o['set'] == s]
        unwrap(mine, blockers=mine if s in ALONE else None if s == 'Glass' else [o for o in everything if o.name not in COVERS])
    return out


def shrink_hidden(obs, blockers):
    """surfaces nobody can see (inside the receiver, under the stock...) get only a sliver of the texture"""
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    from bpy_extras.mesh_utils import mesh_linked_uv_islands
    V, F, n = [], [], 0
    for o in blockers:
        if o.name == 'AR15_SightGlass':
            continue
        co = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get('co', co)
        V.append(co.reshape(-1, 3))
        F += [[n + i for i in p.vertices] for p in o.data.polygons]
        n += len(o.data.vertices)
    tree = BVHTree.FromPolygons(np.vstack(V).tolist(), F)
    rng = np.random.default_rng(0)
    D = rng.normal(size=(18, 3))
    D /= np.linalg.norm(D, axis=1, keepdims=True)
    D = [Vector(d) for d in D]
    small = tot = 0
    for o in obs:
        me = o.data
        uv = me.uv_layers[0].data
        for isl in mesh_linked_uv_islands(me):
            pick = sorted(isl, key=lambda i: -me.polygons[i].area)[:10]
            free = cnt = 0
            for i in pick:
                p = me.polygons[i]
                q = p.center + p.normal * 2e-5
                for d in D:
                    d = d if d.dot(p.normal) > 0 else -d
                    cnt += 1
                    free += tree.ray_cast(q, d)[0] is None
            f = free / cnt
            k = .10 if f < .012 else .45 if f < .06 else 1.0
            tot += 1
            if k < 1:
                small += 1
                L = [l for i in isl for l in me.polygons[i].loop_indices]
                for l in L:
                    uv[l].uv = uv[l].uv * k
    return small, tot


def unwrap(obs, margin=.0016, angle=58, blockers=None):
    op(obs)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0, scale_to_bounds=False, correct_aspect=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    t0 = time.time()
    n = shrink_hidden(obs, blockers) if blockers else (0, 0)
    t1 = time.time()
    op(obs)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(rotate=True, margin_method='ADD', margin=margin, shape_method='CONVEX')
    bpy.ops.object.mode_set(mode='OBJECT')
    t2 = time.time()
    # texture sharpness of what is visible: median texels per millimetre at 2048
    d = []
    for o in obs:
        me = o.data
        uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', uv)
        uv = uv.reshape(-1, 3, 2)
        e, g = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        a2 = np.abs(e[:, 0] * g[:, 1] - e[:, 1] * g[:, 0]) / 2
        a3 = np.array([p.area for p in me.polygons]) * 1e6
        d.append(np.c_[np.sqrt(a2 / np.maximum(a3, 1e-9)) * 2048, a3])
    d = np.vstack(d)
    print(f"  unwrap {obs[0]['set']}: {n[1]} islands, {n[0]} hidden ones shrunk, {np.median(np.repeat(d[:, 0], np.clip(d[:, 1], 1, 400).astype(int))):.1f} px/mm at 2048 (visibility {t1 - t0:.0f}s, packing {t2 - t1:.0f}s)", flush=True)


def bake(objs, set_, out, size, samples=8, hide=(), keep=None):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.render.bake.margin = max(4, size // 256)
    sc.render.bake.margin_type = 'EXTEND'
    ms = {s.material for o in objs for s in o.material_slots}
    under = [o for o in objs if o.name in COVERS.values()]
    groups = [([o for o in objs if o not in under], under), (under, [o for o in objs if o.name in COVERS])] if under else [(objs, [])]
    for o in hide:
        o.hide_render = True
    from PIL import Image, ImageFilter
    for ch, sp in (('mask', 2 * samples if size <= 2048 else samples), ('color', 2), ('rm', 2), ('normal', samples)):
        t = time.time()
        kept = f'{keep}/{set_}_{size}_mask.png'
        again = os.environ.get('COLOURS') and os.path.exists(kept)
        if again and ch == 'normal' and os.path.exists(f'{out}/{set_}_normal.png'):
            continue
        if again and ch == 'mask':
            mk = bpy.data.images.load(kept); mk.colorspace_settings.name = 'Non-Color'
            for m in ms: mats.use_mask(m.name, mk)
            continue
        sc.cycles.samples = sp
        i = bpy.data.images.new(f'{set_}_{ch}', size, size, alpha=False, float_buffer=False)
        i.colorspace_settings.name = 'sRGB' if ch == 'color' else 'Non-Color'
        for m in ms:
            mats.channel(m.name, ch)
            nt = m.node_tree
            n = nt.nodes.get('BAKE') or nt.nodes.new('ShaderNodeTexImage')
            n.name = 'BAKE'
            n.image = i
            nt.nodes.active = n
        for g, (mine, off) in enumerate(groups):
            for o in objs:
                o.hide_render = o in off
            op(mine)
            bpy.ops.object.bake(type='NORMAL' if ch == 'normal' else 'EMIT', use_clear=g == 0)
        p = f'{out}/{set_}_{ch}.png'
        i.filepath_raw = p
        i.file_format = 'PNG'
        i.save()
        if ch == 'mask':                                    # take the sampling grain out, then reuse
            Image.open(p).convert('RGB').filter(ImageFilter.GaussianBlur(size / 2048 * .8)).save(p)
            os.replace(p, kept); mk = bpy.data.images.load(kept)
            mk.colorspace_settings.name = 'Non-Color'
            for m in ms:
                mats.use_mask(m.name, mk)
        if ch == 'rm':                                      # split into the two grey maps the game wants
            r, g, _ = Image.open(p).convert('RGB').split()
            r.save(f'{out}/{set_}_rough.png'); g.save(f'{out}/{set_}_metal.png')
            os.remove(p)
        print(f'  {set_} {ch} {time.time() - t:.1f}s', flush=True)
    for o in [*hide, *objs]:
        o.hide_render = False


def baked_material(name, tex, folder):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    b = t.nodes['Principled BSDF']
    for k, (ch, sock) in enumerate((('color', 'Base Color'), ('rough', 'Roughness'), ('metal', 'Metallic'), ('normal', 'Normal'))):
        i = t.nodes.new('ShaderNodeTexImage')
        i.location = (-600, 300 - 280 * k)
        i.image = bpy.data.images.load(f'{folder}/{tex}_{ch}.png', check_existing=True)
        i.image.colorspace_settings.name = 'sRGB' if ch == 'color' else 'Non-Color'
        i.interpolation = 'Cubic'
        if ch == 'normal':
            n = t.nodes.new('ShaderNodeNormalMap')
            n.location = (-280, -540)
            t.links.new(i.outputs[0], n.inputs['Color'])
            t.links.new(n.outputs[0], b.inputs[sock])
        else:
            t.links.new(i.outputs[0], b.inputs[sock])
    return m


if __name__ == '__main__':
    work, tex = sys.argv[1:3]
    size = int(sys.argv[3]) if len(sys.argv) > 3 else 2048
    only = sys.argv[4].split(',') if len(sys.argv) > 4 else None
    os.makedirs(tex, exist_ok=True); os.makedirs(work + '/mask', exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats.setup(work + '/dec')
    t = time.time()
    obs = make()
    print('built', round(time.time() - t, 1), {k: len(o.data.polygons) for k, o in obs.items()}, flush=True)
    for s in SETS:
        if only and s not in only:
            continue
        mine = [o for o in obs.values() if o['set'] == s]
        hide = [o for o in obs.values() if o['set'] != s] if s in ALONE else [o for o in obs.values() if o['set'] == 'Glass']
        bake(mine, s, tex, int(size * SIZE.get(s, 1)), hide=hide, keep=work + '/mask')
    for s in SETS:
        if all(os.path.exists(f'{tex}/{s}_{c}.png') for c in ('color', 'rough', 'metal', 'normal')):
            m = baked_material(s if s.startswith('DE_') else 'AR15_' + s, s, tex)
            for o in obs.values():
                if o['set'] == s:
                    o.data.materials.clear()
                    o.data.materials.append(m)
                    o.data.polygons.foreach_set('material_index', np.zeros(len(o.data.polygons), int))
    bpy.ops.wm.save_as_mainfile(filepath=work + '/gun.blend', compress=True)
    print('saved')
