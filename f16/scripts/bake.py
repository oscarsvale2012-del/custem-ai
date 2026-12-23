"""python bake.py jet.blend out_dir group [group ...]    makes the light game version of one group of parts:
joins them, throws away what nobody can see, brings the triangles down and bakes colour, roughness, metal and small details into pictures"""
import bpy, sys, os, math, time, numpy as np
from mathutils import Vector as V, Matrix as Mx
from mathutils.bvhtree import BVHTree
EYE = V((0, 3.25, .82)); SKINS = ('body_l', 'body_r', 'duct', 'wing_', 'fin_r', 'fin_l', 'stab', 'ventral', 'gun_hatch'); CLEAR = {'hudglass', 'screenglass', 'smoke', 'hud', 'lensgreen'}
col = lambda n: list(bpy.data.collections[n].objects); mats = lambda o: {s.material.name for s in o.material_slots if s.material}
def lit(o): return any(s.material and s.material.node_tree and any(n.type == 'TEX_IMAGE' for n in s.material.node_tree.nodes) for s in o.material_slots)
solid = lambda L: [o for o in L if o.type in ('MESH', 'CURVE', 'FONT') and not (mats(o) & CLEAR) and not (lit(o) and o.users_collection[0].name == 'Cockpit')]
base = lambda o: o.name.split('.')[0]


def middle(o): b = [o.matrix_world @ V(c) for c in o.bound_box]; return sum(b, V()) / 8 - EYE
def cockpit(part):
    out = []
    for o in solid(col('Cockpit')):
        p = middle(o); k = 'side_l' if p.x < -.17 and p.y < .47 and p.z < -.28 else 'side_r' if p.x > .17 and p.y < .47 and p.z < -.28 else 'front' if p.y > .36 and p.z > -.75 else 'tub'
        if k == 'front': k = 'front_l' if p.x < -.10 else 'front_r' if p.x > .10 else 'front_m'
        if k == part: out.append(o)
    return out
NOZ = ('petal', 'petal_rib', 'noz_ring', 'noz_seal', 'noz_in', 'noz_back', 'flameholder')
def nozzle(o): return base(o) in NOZ or (base(o) == 'rod' and 'flameholder' in mats(o))
GROUPS = {  # name: (objects, picture size, most triangles, only what can be seen from the cockpit, search distance in metres)
    'Cockpit_FrontLeft': (lambda: cockpit('front_l'), 2048, 15000, 1, .003), 'Cockpit_FrontMiddle': (lambda: cockpit('front_m'), 2048, 17000, 1, .003), 'Cockpit_FrontRight': (lambda: cockpit('front_r'), 2048, 15000, 1, .003), 'Cockpit_SideLeft': (lambda: cockpit('side_l'), 2048, 15500, 1, .003), 'Cockpit_SideRight': (lambda: cockpit('side_r'), 2048, 15500, 1, .003), 'Cockpit_Tub': (lambda: cockpit('tub'), 2048, 15000, 1, .004),
    'Jet_Parts': (lambda: [o for o in solid(col('Jet')) if (base(o) == 'duct_in' or not base(o).startswith(SKINS)) and not nozzle(o)], 2048, 12000, 0, .014), 'Jet_Nozzle': (lambda: [o for o in solid(col('Jet')) if nozzle(o)], 1024, 6000, 0, .006),
    'Gear_Nose': (lambda: solid(col('GearNose')), 1024, 9000, 0, .006), 'Gear_Right': (lambda: solid(col('GearRight')), 1024, 9500, 0, .006), 'Gear_Left': (lambda: solid(col('GearLeft')), 1024, 9500, 0, .006), 'Gear_Wheel': (lambda: solid(col('GearWheel')), 1024, 11000, 0, .004), 'Gear_Wells': (lambda: solid(col('GearWells')), 1024, 3500, 0, .006),
    'Gun_Barrels': (lambda: [o for o in solid(col('Gun')) if o.parent], 1024, 2600, 0, .002), 'Gun_Tray': (lambda: [o for o in solid(col('Gun')) if not o.parent], 512, 800, 0, .003), 'Pilot': (lambda: solid(col('Pilot')), 2048, 9500, 0, .004),
    **{n: ((lambda k: lambda: solid(col(k)))(k), s, t, 0, .004) for n, k, s, t in (('AIM120', 'aim120', 1024, 1900), ('AIM9X', 'aim9x', 1024, 1700), ('JDAM', 'jdam', 1024, 2600), ('TANK', 'tank', 1024, 2400), ('PYLON', 'pylon', 512, 900), ('LAUNCHER', 'launcher', 512, 80), ('POD', 'pod', 1024, 900))}}


def join(L, name, keep=lambda o: True):
    """one mesh out of many (with their materials and picture coordinates)"""
    dg = bpy.context.evaluated_depsgraph_get(); D = []
    for o in L:
        if not keep(o): continue
        m = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg); m.transform(o.matrix_world)
        if o.matrix_world.determinant() < 0: m.flip_normals()
        q = bpy.data.objects.new('j', m); bpy.context.scene.collection.objects.link(q); D.append(q)
        for i, s in enumerate(o.material_slots):
            if i < len(m.materials) and m.materials[i] is None: m.materials[i] = s.material
        for l in m.uv_layers: l.name = 'UVMap'; break
    pick(D); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = name; return o


def pick(L, a=None): bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active = a or L[0]
tris = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
def edit(*ops): bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); [f() for f in ops]; bpy.ops.object.mode_set(mode='OBJECT')


def cull(o, blockers):
    """delete faces that cannot be seen by the pilot, or from outside through the glass"""
    r = np.random.default_rng(1); eyes = [EYE + V((x, y, z)) for x, y, z in [(0, 0, 0), (-.2, .05, 0), (.2, .05, 0), (0, .25, 0), (0, -.1, .1), (-.15, .25, -.1), (.15, .25, -.1), (0, .1, -.25), (-.1, -.05, -.2), (.1, -.05, -.2), (0, .3, .15), (-1.2, .3, .9), (1.2, .3, .9), (0, 1.6, .8), (0, -.9, 1.3), (-1.4, 1.2, .6), (1.4, 1.2, .6), (-.9, -.4, .7), (.9, -.4, .7)]]
    vs, fs = [], []
    for b in blockers: n = len(vs); vs += [tuple(v.co) for v in b.data.vertices]; fs += [[n + i for i in p.vertices] for p in b.data.polygons]
    T = BVHTree.FromPolygons(vs, fs, epsilon=0); keep = np.zeros(len(o.data.polygons), bool); M = o.data.vertices
    for p in o.data.polygons:
        c, n = V(p.center), V(p.normal); P = [c + n * 4e-4]
        if p.area > 4e-5: P += [c.lerp(M[i].co, .85) + n * 4e-4 for i in list(p.vertices)[::max(1, len(p.vertices) // 6)]]
        for e in eyes:
            if (e - c).dot(n) <= 0: continue
            for q in P:
                d = e - q; l = d.length; h = T.ray_cast(q, d / l, l)
                if h[0] is None: keep[p.index] = True; break
            if keep[p.index]: break
    import bmesh; b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); b.faces.ensure_lookup_table(); bmesh.ops.delete(b, geom=[f for f in b.faces if not keep[f.index]], context='FACES'); b.to_mesh(o.data); b.free(); o.data.update(); return keep.mean()


def rewire(kind, saved={}):
    """shows only one property of every material as plain light"""
    for m in bpy.data.materials:
        if not m.node_tree: continue
        t = m.node_tree; N, L = t.nodes, t.links; b = next((n for n in N if n.type == 'BSDF_PRINCIPLED'), None); out = next((n for n in N if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
        if not b or not out: continue
        e = N.get('bake_e') or N.new('ShaderNodeEmission'); e.name = 'bake_e'; [L.remove(l) for l in list(e.inputs[0].links)]
        def feed(sock, to, v=None):
            if sock.is_linked: L.new(sock.links[0].from_socket, to)
            else: x = sock.default_value; to.default_value = tuple(x) if hasattr(x, '__len__') else (x, x, x, 1)
        if kind == 'color':
            es = b.inputs['Emission Strength'].default_value
            if es > 0 and (b.inputs['Emission Color'].is_linked or sum(b.inputs['Emission Color'].default_value[:3]) > 0): q = N.get('bake_m') or N.new('ShaderNodeMix'); q.name = 'bake_m'; q.data_type = 'RGBA'; q.blend_type = 'ADD'; q.inputs[0].default_value = min(1., es); feed(b.inputs['Base Color'], q.inputs[6]); feed(b.inputs['Emission Color'], q.inputs[7]); L.new(q.outputs[2], e.inputs[0])
            else: feed(b.inputs['Base Color'], e.inputs[0])
        elif kind == 'ao': q = N.get('bake_ao') or N.new('ShaderNodeAmbientOcclusion'); q.name = 'bake_ao'; q.samples = 6; q.inputs['Distance'].default_value = AO[0]; L.new(q.outputs[1], e.inputs[0])
        else: feed(b.inputs[{'rough': 'Roughness', 'metal': 'Metallic'}[kind]], e.inputs[0])
        L.new(e.outputs[0], out.inputs[0])
AO = [.12]


def place(W, size):
    """puts boxes (width, height in pixels) into one square, always at the lowest free spot"""
    from scipy.ndimage import maximum_filter1d
    H = np.zeros(size, np.int64); out = [None] * len(W)
    for i in np.argsort(-W.max(1) * 1000 - W.min(1), kind='stable'):
        best = None
        for turn in (0, 1):
            w, h = W[i][::-1] if turn else W[i]
            if w > size or h > size: continue
            t = maximum_filter1d(H, w, origin=-(w // 2) if w % 2 else -(w // 2) + 0, mode='constant', cval=10 ** 6)[:size - w + 1] if w > 1 else H; t = t if w > 1 else H; x = int(t.argmin()); y = int(H[x:x + w].max())
            if y + h <= size and (best is None or y + h < best[0]): best = (y + h, x, y, turn, w)
        if best is None: return None
        H[best[1]:best[1] + best[4]] = best[0]; out[i] = best[1:4]
    return out


def unwrap(o, size, L, long):
    """flat map of the surface: long things in pieces, much room for parts with labels, little for big empty boards"""
    import bmesh
    if long:
        b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); ys = [v.co.y for v in b.verts]; y0, y1 = min(ys), max(ys); n = max(1, round((y1 - y0) / long))
        for i in range(1, n): g = bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], dist=1e-6, plane_co=(0, y0 + (y1 - y0) * i / n, 0), plane_no=(0, 1, 0)); bmesh.ops.split_edges(b, edges=[e for e in g['geom_cut'] if isinstance(e, bmesh.types.BMEdge)])
        bmesh.ops.triangulate(b, faces=[f for f in b.faces if len(f.verts) > 3]); b.to_mesh(o.data); b.free(); o.data.update()
    b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); b.faces.ensure_lookup_table(); uv = b.loops.layers.uv.active; I = np.full(len(b.faces), -1); isl = []; cs = math.cos(math.radians(48))                # pieces: neighbours that look the same way
    for f in sorted(b.faces, key=lambda f: -f.calc_area()):
        if I[f.index] >= 0: continue
        I[f.index] = len(isl); q = [f]; mem = []; n0 = f.normal.copy()
        while q:
            g = q.pop(); mem.append(g)
            for e in g.edges:
                if len(e.link_faces) != 2: continue
                h = e.link_faces[0] if e.link_faces[1] is g else e.link_faces[1]
                if I[h.index] < 0 and h.normal.dot(n0) > cs: I[h.index] = I[f.index]; q.append(h)
        isl.append(mem); n = sum((g.normal * g.calc_area() for g in mem), V()); n = n.normalized() if n.length > 0 else n0; e = max((e for g in mem for e in g.edges), key=lambda e: e.calc_length()); d = e.verts[1].co - e.verts[0].co; d -= n * d.dot(n); d = d.normalized() if d.length > 1e-9 else n.orthogonal().normalized(); k = n.cross(d); off = len(isl) * 7.
        for g in mem:
            for l in g.loops: l[uv].uv = (l.vert.co.dot(d) + off, l.vert.co.dot(k))                                       # true size, metres
    T = BVHTree.FromBMesh(b); info = np.zeros(len(isl)); ar = np.array([sum(f.calc_area() for f in m) for m in isl])
    for q in L:
        if q.name.startswith(('txt_', 'line', 'screw', 'railscrew')):
            c = sum((q.matrix_world @ V(k) for k in q.bound_box), V()) / 8; h = T.find_nearest(c, .006)
            if h[2] is not None: info[I[h[2]]] += 3 if q.name.startswith('txt_') else 1
    for m, a, n in zip(isl, ar, info):
        d = n / max(a, 1e-5); k = (2.1 if d > 700 else 1.6 if d > 150 else 1.) if n >= 2 else 1.
        if L and n < 2: k = min(1., (.0012 / max(a, 1e-9)) ** .32) if a > .0012 else 1.
        if k != 1.:
            for f in m:
                for l in f.loops: l[uv].uv *= k
    P = []                                                                                                               # smallest box around every piece
    for m in isl:
        q = np.array([l[uv].uv[:] for f in m for l in f.loops], float); q -= q.mean(0); best = None
        for w in np.radians(np.arange(0, 90, 7.5)):
            z = q @ np.array([[np.cos(w), -np.sin(w)], [np.sin(w), np.cos(w)]]); d = z.max(0) - z.min(0)
            if best is None or d[0] * d[1] < best[0] * .97: best = (d[0] * d[1], z - z.min(0), d)
        z, d = best[1], best[2]; P.append((z[:, ::-1] * [1, -1] + [0, d[0]], d[::-1]) if d[0] > d[1] else (z, d))
    D = np.array([p[1] for p in P]); lo, hi = 0., 1.5 * size / math.sqrt(D.prod(1).sum())
    for _ in range(11):
        k = (lo + hi) / 2; q = place(np.ceil(D * k).astype(int) + 4, size)
        if q is None: hi = k
        else: lo, got = k, q
    for m, (z, d), (x, y, turn) in zip(isl, P, got):
        z = z * lo; z = z[:, ::-1] * [1, -1] + [0, d[0] * lo] if turn else z; it = iter((z + [x + 2, y + 2]) / size)
        for f in m:
            for l in f.loops: l[uv].uv = next(it)
    b.to_mesh(o.data); b.free(); o.data.update(); pick([o])
    if long: edit(lambda: bpy.ops.mesh.remove_doubles(threshold=2e-6))
    return len(isl), ar


def make(name, outdir):
    t0 = time.time(); f, size, budget, inside, dist = GROUPS[name]; L = f(); assert L, name; high = join(L, name + '_high'); small = ('txt_', 'line', 'screw', 'railscrew', 'screwpit', 'stud', 'bolt', 'bore'); low = join(L, name, (lambda o: not o.name.startswith(small)) if inside else lambda o: True); a = tris(low); pick([low])
    edit(lambda: bpy.ops.mesh.remove_doubles(threshold=2e-6), lambda: bpy.ops.mesh.dissolve_limited(angle_limit=math.radians(1.5)), lambda: bpy.ops.mesh.quads_convert_to_tris()); b = tris(low); k = 1.
    if inside:
        rest = [o for p in ('front_l', 'front_m', 'front_r', 'side_l', 'side_r', 'tub') for o in cockpit(p) if not o.name.startswith(small) and o not in L]; near = join(rest, 'near'); k = cull(low, [low, near]); bpy.data.objects.remove(near)
    c = tris(low); pick([low])
    if c > budget: m = low.modifiers.new('d', 'DECIMATE'); m.ratio = budget / c * .985; m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d')
    while low.data.uv_layers: low.data.uv_layers.remove(low.data.uv_layers[0])
    low.data.uv_layers.new(name='UVMap'); edit(lambda: bpy.ops.mesh.delete_loose()); ni = unwrap(low, size, L if inside else [], {'AIM120': .62, 'AIM9X': .60, 'JDAM': .8, 'TANK': 1.1, 'POD': .6, 'Jet_Parts': 1.7, 'Gear_Nose': .7, 'Gear_Right': .75, 'Gear_Left': .75, 'Gear_Wells': .7, 'Gear_Wheel': .18, 'Cockpit_SideLeft': .35, 'Cockpit_SideRight': .35}.get(name, 0))[0]; u_ = np.zeros(len(low.data.loops) * 2); low.data.uv_layers.active.data.foreach_get('uv', u_); tu = u_.reshape(-1, 3, 2); pa, pb = tu[:, 1] - tu[:, 0], tu[:, 2] - tu[:, 0]; ta = np.abs(pa[:, 0] * pb[:, 1] - pa[:, 1] * pb[:, 0]).sum() / 2; print(f'{name}: {ni} islands, {ta:.0%} of the picture used')
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(38)); low.data.materials.clear(); m = bpy.data.materials.new(name); m.use_nodes = True; low.data.materials.append(m); low.data.polygons.foreach_set('material_index', np.zeros(len(low.data.polygons), np.int32)); node = m.node_tree.nodes.new('ShaderNodeTexImage'); m.node_tree.nodes.active = node
    for q in ('camera', 'diffuse', 'glossy', 'transmission', 'volume_scatter', 'shadow'): setattr(low, 'visible_' + q, False)
    print(f'{name}: {a} -> {b} -> seen {k:.0%} {c} -> {tris(low)} triangles, {time.time() - t0:.0f} s', flush=True)
    for o in bpy.data.objects:
        if o not in (low, high): o.hide_render = o in L or o.type not in ('MESH', 'CURVE', 'FONT') or not inside or o.users_collection[0].name != 'Cockpit' or bool(mats(o) & CLEAR) or o.name.startswith('txt_')
    high.hide_render = low.hide_render = False; s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.use_denoising = False; s.cycles.use_adaptive_sampling = False; s.render.bake.use_selected_to_active = True; s.render.bake.cage_extrusion = dist; s.render.bake.max_ray_distance = dist * 3; s.render.bake.margin = 6; pick([high, low], low); R = {}; AO[0] = .10 if inside else .35
    for kind, spp in (('normal', 4), ('color', 6), ('rough', 1), ('metal', 1), ('ao', 10)):
        i = bpy.data.images.new(f'{name}_{kind}', size, size, float_buffer=True); i.colorspace_settings.name = 'Non-Color'; node.image = i; s.cycles.samples = spp
        if kind != 'normal': rewire(kind)
        bpy.ops.object.bake(type='NORMAL' if kind == 'normal' else 'EMIT'); x = np.empty(size * size * 4, np.float32); i.pixels.foreach_get(x); R[kind] = np.nan_to_num(x.reshape(size, size, 4)[::-1, :, :3])
    import cv2; ao = R['ao'].mean(2, keepdims=True); ao = cv2.GaussianBlur(ao, (0, 0), 1.0)[..., None]; c_ = np.clip(R['color'] * (.22 + .78 * np.clip(ao, 0, 1) ** 1.15), 0, 1); c_ = np.where(c_ <= .0031308, c_ * 12.92, 1.055 * c_ ** (1 / 2.4) - .055); w = lambda n, x: cv2.imwrite(f'{outdir}/{name}_{n}.png', (np.clip(x[..., ::-1], 0, 1) * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 7]); w('c', c_); w('n', R['normal']); w('m', np.dstack([np.ones((size, size)), np.clip(R['rough'].mean(2), .05, 1), R['metal'].mean(2)]))
    e = np.zeros(len(low.data.vertices) * 3); low.data.vertices.foreach_get('co', e); low.data.materials.clear(); bpy.data.libraries.write(f'{outdir}/{name}.blend', {low}, fake_user=True); print(f'{name}: done after {time.time() - t0:.0f} s', flush=True)


if __name__ == '__main__':
    out = os.path.abspath(sys.argv[2]); os.makedirs(out, exist_ok=True); th = int(os.environ.get('THREADS', 0))
    for g in sys.argv[3:] or GROUPS:
        bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); s = bpy.context.scene
        if th: s.render.threads_mode = 'FIXED'; s.render.threads = th
        for c in bpy.data.collections: c.hide_render = c.hide_viewport = False
        def walk(l): l.exclude = l.hide_viewport = False; [walk(q) for q in l.children]
        walk(bpy.context.view_layer.layer_collection)
        for o in bpy.data.objects: o.hide_viewport = False; o.hide_set(False)
        bpy.context.view_layer.update(); make(g, out)
