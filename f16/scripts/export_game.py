"""python export_game.py jet.blend skin_dir bake_dir out.glb    puts the light game version together: every part below 20,000 triangles, every picture at most 2048 x 2048"""
import bpy, bmesh, sys, os, math, shutil, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector as V, Matrix as Mx
import bake as B, r6 as R6
HERE = os.path.dirname(os.path.abspath(__file__)); JET, SK, BK, OUT = [os.path.abspath(p) for p in sys.argv[1:5]]; TMP = BK + '/final'; os.makedirs(TMP, exist_ok=True); TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures'); PNG = [cv2.IMWRITE_PNG_COMPRESSION, 7]; JPG = [cv2.IMWRITE_JPEG_QUALITY, 93, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, 0x111111, cv2.IMWRITE_JPEG_OPTIMIZE, 1]
rd = lambda p, f=cv2.IMREAD_COLOR: cv2.imread(p, f)


def arr(o): m = o.data; uv = np.zeros(len(m.loops) * 2); m.uv_layers.active.data.foreach_get('uv', uv); return uv.reshape(-1, 2)
def setuv(o, uv): o.data.uv_layers.active.data.foreach_set('uv', uv.ravel()); o.data.update()
def shift(o, x, y, w, h): setuv(o, arr(o) * [w, h] + [x, y])
def tidy(o):
    while len(o.data.uv_layers) > 1: o.data.uv_layers.remove(next(l for l in o.data.uv_layers if not l.active))
    if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')                          # glass has no picture
    o.data.uv_layers[0].name = 'UVMap'; [o.data.color_attributes.remove(c) for c in list(o.data.color_attributes)]; o.data.name = o.name


def cut_uv(o, poly, inside=False):
    """cuts a rounded hole (picture coordinates 0..1) into a mesh, exactly along its edge"""
    P = np.array(poly, float); ar = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); P = P if ar > 0 else P[::-1]; m = o.data; uv = arr(o); no = np.array([c.vector[:] for c in m.corner_normals]); vs, fs, U, NN = [], [], [], []
    def add(T): k = len(vs); vs.extend(t[:3] for t in T); U.extend(t[3:5] for t in T); NN.extend(t[5:8] for t in T); fs.append(list(range(k, k + len(T))))
    def half(T, a, b, side):
        d = [side * ((b[0] - a[0]) * (t[4] - a[1]) - (b[1] - a[1]) * (t[3] - a[0])) for t in T]; R = []
        for i in range(len(T)):
            j = (i + 1) % len(T)
            if d[i] >= 0: R.append(T[i])
            if (d[i] > 0 > d[j]) or (d[i] < 0 < d[j]): k = d[i] / (d[i] - d[j]); R.append(T[i] * (1 - k) + T[j] * k)
        return R if len(R) > 2 else []
    lo, hi = P.min(0), P.max(0)
    for p in m.polygons:
        L = list(p.loop_indices); T = [np.r_[m.vertices[m.loops[l].vertex_index].co[:], uv[l], no[l]] for l in L]; q = uv[L]
        if (q.max(0) < lo).any() or (q.min(0) > hi).any(): (not inside) and add(T); continue
        for a, b in zip(P, np.roll(P, -1, 0)):
            out = half(T, a, b, -1); (out and not inside) and add(out); T = half(T, a, b, 1)
            if not T: break
        (T and inside) and add(T)
    n = bpy.data.meshes.new(m.name); n.from_pydata(vs, [], fs); l = n.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', np.array(U).ravel()); n.normals_split_custom_set([tuple(x / np.linalg.norm(x)) for x in NN]); o.data = n; return o


def grab(names, name, budget, cut=None):
    """a painted part of the jet with fewer triangles but the smooth look of the original"""
    hi = B.join([o for o in bpy.data.objects if o.name in names], name + '_h'); hi.data.materials.clear(); B.pick([hi]); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.object.mode_set(mode='OBJECT'); o = hi.copy(); o.data = hi.data.copy(); bpy.context.scene.collection.objects.link(o); o.name = name; t = B.tris(o); B.pick([o])
    if t > budget: m = o.modifiers.new('d', 'DECIMATE'); m.ratio = budget / t; m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d')
    m = o.modifiers.new('n', 'DATA_TRANSFER'); m.object = hi; m.use_loop_data = True; m.data_types_loops = {'CUSTOM_NORMAL'}; m.loop_mapping = 'POLYINTERP_NEAREST'; bpy.ops.object.modifier_apply(modifier='n'); bpy.data.objects.remove(hi); tidy(o); return o


def split_x(o, u):
    """two halves of the long body: front and back, cut at the picture column u"""
    R = []
    for side in (0, 1):
        q = o.copy(); q.data = o.data.copy(); bpy.context.scene.collection.objects.link(q); x0, x1 = (-1, u) if side == 0 else (u, 2); cut_uv(q, [(x0, -1), (x1, -1), (x1, 2), (x0, 2)], True); a = arr(q); a[:, 0] = (a[:, 0] - (0 if side == 0 else u)) / (u if side == 0 else 1 - u); setuv(q, a); R.append(q)
    bpy.data.objects.remove(o); return R


def relief(h, r, pitch, depth=2.7, metal=.34):
    """height picture -> normal picture, rough picture -> metal and rough picture"""
    h = h.astype(np.float32) / 255 * depth / pitch; dx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8; dy = -cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8; n = np.dstack([-dx, -dy, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2, keepdims=True), np.dstack([np.ones_like(h), r.astype(np.float32) / 255, np.full_like(h, metal)])


def sheet(name, W, H, items, metal=.34):
    """several skins side by side in one picture. items: (skin, x, y, w, h, crop)"""
    C = np.zeros((H, W, 3), np.uint8); N = np.zeros((H, W, 3), np.float32) + [0, 0, 1]; M = np.zeros((H, W, 3), np.float32) + [1, .5, metal]
    for s, x, y, w, h, (a, b, c, d) in items:
        c_ = rd(f'{SK}/{s}_c.png'); hh, ww = c_.shape[:2]; q = lambda i: i[int(c * hh):int(d * hh), int(a * ww):int(b * ww)]; n, m = relief(q(rd(f'{SK}/{s}_h.png', 0)), q(rd(f'{SK}/{s}_r.png', 0)), 2.0, metal=metal); z = lambda i: cv2.resize(i, (w, h), interpolation=cv2.INTER_AREA); n = z(n); C[y:y + h, x:x + w] = z(q(c_)); N[y:y + h, x:x + w] = n / np.linalg.norm(n, axis=2, keepdims=True); M[y:y + h, x:x + w] = z(m)
    save(name, C, N, M)
def save(name, C, N, M): cv2.imwrite(f'{TMP}/{name}_c.jpg', C, JPG); cv2.imwrite(f'{TMP}/{name}_n.jpg', ((N * .5 + .5)[..., ::-1] * 255 + .5).clip(0, 255).astype(np.uint8), JPG); cv2.imwrite(f'{TMP}/{name}_m.jpg', (M[..., ::-1] * 255 + .5).clip(0, 255).astype(np.uint8), JPG)


def material(name, pic=None, col=(1, 1, 1, 1), rough=.5, metal=0., emit=False, alpha=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; N, L = t.nodes, t.links; b = N['Principled BSDF']; b.inputs['Base Color'].default_value = col; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    def im(k, data): i = N.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(f'{TMP}/{pic}_{k}.' + ('png' if alpha == 'pic' else 'jpg')); i.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return i
    if pic:
        c = im('c', 0); L.new(c.outputs[0], b.inputs['Base Color'])
        if emit: L.new(c.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.
        elif emit is not None: n = N.new('ShaderNodeNormalMap'); L.new(im('n', 1).outputs[0], n.inputs[1]); L.new(n.outputs[0], b.inputs['Normal']); s = N.new('ShaderNodeSeparateColor'); L.new(im('m', 1).outputs[0], s.inputs[0]); L.new(s.outputs[1], b.inputs['Roughness']); L.new(s.outputs[2], b.inputs['Metallic'])
        if alpha == 'pic': L.new(c.outputs[1], b.inputs['Alpha'])
    if isinstance(alpha, float): b.inputs['Alpha'].default_value = alpha
    return m


def give(o, m): o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set('material_index', np.zeros(len(o.data.polygons), np.int32)); return o
def baked(n):
    with bpy.data.libraries.load(f'{BK}/{n}.blend') as (a, b): b.objects = [next(q for q in a.objects if q.split('.')[0] == n)]
    o = b.objects[0]; bpy.context.scene.collection.objects.link(o); o.fake_user_clear() if hasattr(o, 'fake_user_clear') else None; o.use_fake_user = False; o.data.use_fake_user = False; o.parent = None; tidy(o); [setattr(o, 'visible_' + q, True) for q in ('camera', 'diffuse', 'glossy', 'transmission', 'volume_scatter', 'shadow')]; return o
def atlas(name, size, items):
    """baked parts that share one picture. items: (part, x, y, size) in pixels from the top left"""
    P = {k: np.zeros((size, size, 3), np.uint8) + np.array(v, np.uint8) for k, v in (('c', (0, 0, 0)), ('n', (255, 128, 128)), ('m', (0, 128, 255)))}; R = {}; m = None
    for n, x, y, s in items:
        for k in 'cnm': P[k][y:y + s, x:x + s] = cv2.resize(rd(f'{BK}/{n}_{k}.png'), (s, s), interpolation=cv2.INTER_AREA)
        R[n] = baked(n); shift(R[n], x / size, 1 - (y + s) / size, s / size, s / size)
    for k in 'cnm': cv2.imwrite(f'{TMP}/{name}_{k}.jpg', P[k], JPG)
    m = material(name, name); [give(o, m) for o in R.values()]; return R


def pilot(old):
    """the R6 pilot: one block per limb with the painted suit, and the helmet parts in plain colours"""
    P = [o for o in bpy.data.collections['Pilot'].objects if o in old and o.type == 'MESH']; suit = material('Suit', 'Suit') if [cv2.imwrite(f'{TMP}/Suit_{k}.jpg', rd(f'{TEX}/suit/Suit_{k}.png'), JPG) for k in 'cnm'] else None; R = []
    for n in ('Torso', 'LeftArm', 'RightArm', 'LeftLeg', 'RightLeg'): R.append(give(grab(['R6_' + n], 'Pilot_' + n, 3000), suit))
    look = {'Pilot_Head': (lambda m: m.startswith('Skin'), (.58, .36, .24, 1), .55, 0), 'Pilot_Helmet': (lambda m: m.startswith('helmet'), (.27, .29, .30, 1), .35, .05), 'Pilot_Visor': (lambda m: m.startswith('visor'), (.006, .006, .008, 1), .06, .3), 'Pilot_Mask': (lambda m: m.startswith(('rubbermask', 'strap')), (.015, .016, .017, 1), .55, 0)}
    for n, (f, c, ro, me) in look.items():
        q = [o.name for o in P if any(s.material and f(s.material.name) for s in o.material_slots)]; assert q, n; R.append(give(grab(q, n, 3500), material(n, None, c, ro, me)))
    return R


def main():
    import logging; logging.disable(logging.INFO); bpy.ops.wm.open_mainfile(filepath=JET); D = bpy.data
    for c in D.collections: c.hide_render = c.hide_viewport = False
    def walk(l): l.exclude = l.hide_viewport = False; [walk(q) for q in l.children]
    walk(bpy.context.view_layer.layer_collection); [(setattr(o, 'hide_viewport', False), o.hide_set(False)) for o in D.objects]; bpy.context.view_layer.update(); jet = [o for o in D.collections['Jet'].objects]; old = list(D.objects); spots = {o.name: o.matrix_world.copy() for o in D.objects if o.type == 'EMPTY' and o.name.split('_')[0] in ('AIM120', 'AIM9X', 'LAUNCHER', 'JDAM', 'PYLON', 'TANK', 'POD')}; h = D.objects['gun_hatch']; hinge = V(h['hinge0']), V(h['hinge1']); muz = V(h['muzzle']); pick = lambda *k: [o.name for o in jet if o.name.split('.')[0] in k]; one = lambda *k: list(k); new = []
    # ---- painted skins
    a = 255 - rd(SK + '/body_l_a.png', 0); hole = max(cv2.findContours((a > 127).astype(np.uint8), 0, 2)[0], key=cv2.contourArea); hole = cv2.convexHull(cv2.approxPolyDP(hole, 1.2, True))[:, 0].astype(float); hh, ww = a.shape; hole = np.c_[(hole[:, 0] + .5) / ww, 1 - (hole[:, 1] + .5) / hh]; U = .5
    for s in 'lr':
        o = grab([f'body_{s}'], f'Body_{s}', 17000)
        if s == 'l': cut_uv(o, hole)
        for q, k, x in zip(split_x(o, U), ('Front', 'Back') if s == 'l' else ('Back', 'Front'), ((0, U), (U, 1))): q.name = f'Body_{k}{s.upper()}'; tidy(q); sheet(q.name, 2048, 1424, [(f'body_{s}', 0, 0, 2048, 1424, (*x, 0, 1))]); new.append(give(q, material(q.name, q.name)))
    x0, y0 = hole.min(0) - .004; x1, y1 = hole.max(0) + .004; y1 += .004; D.objects['gun_hatch'].modifiers.clear(); o = grab(['gun_hatch'], 'Gun_Hatch', 900); cut_uv(o, hole, True); a = arr(o); setuv(o, (a - [x0, y0]) / [x1 - x0, y1 - y0]); sheet('Gun_Hatch', 512, 192, [('body_l', 0, 0, 512, 192, (x0, x1, 1 - y1, 1 - y0))]); mid = (hinge[0] + hinge[1]) / 2; o.data.transform(Mx.Translation(-mid)); o.location = mid; B.pick([o]); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .004; m.offset = -1; bpy.ops.object.modifier_apply(modifier='s'); tidy(o); new.append(give(o, material('Gun_Hatch', 'Gun_Hatch')))
    f = (0, 1, 0, 1); sheet('Skin_WingsTop', 2048, 2048, [('wing_tl', 0, 0, 2048, 1024, f), ('wing_tr', 0, 1024, 2048, 1024, f)]); sheet('Skin_WingsBottom', 2048, 2048, [('wing_bl', 0, 0, 2048, 1024, f), ('wing_br', 0, 1024, 2048, 1024, f)]); sheet('Skin_Tail', 2048, 2048, [('fin_l', 0, 0, 2048, 1024, f), ('fin_r', 0, 1024, 2048, 1024, f)]); sheet('Skin_Intake', 2048, 2048, [('duct', 0, 0, 2048, 1088, f), ('stab', 0, 1088, 1280, 960, f), ('vent', 1280, 1088, 768, 288, f)]); M = {n: material(n, n) for n in ('Skin_WingsTop', 'Skin_WingsBottom', 'Skin_Tail', 'Skin_Intake')}
    def put(names, name, n, mat, x, y, w, h, H=2048): o = grab(names, name, n); shift(o, x / 2048, 1 - (y + h) / H, w / 2048, h / H); new.append(give(o, M[mat]))
    put(['wing_tl'], 'Wing_TopL', 2200, 'Skin_WingsTop', 0, 0, 2048, 1024); put(['wing_tr'], 'Wing_TopR', 2200, 'Skin_WingsTop', 0, 1024, 2048, 1024); put(['wing_bl'], 'Wing_BottomL', 2200, 'Skin_WingsBottom', 0, 0, 2048, 1024); put(['wing_br'], 'Wing_BottomR', 2200, 'Skin_WingsBottom', 0, 1024, 2048, 1024); put(['fin_l'], 'Tail_FinL', 1500, 'Skin_Tail', 0, 0, 2048, 1024); put(['fin_r'], 'Tail_FinR', 1500, 'Skin_Tail', 0, 1024, 2048, 1024); put(['duct'], 'Intake', 7500, 'Skin_Intake', 0, 0, 2048, 1088)
    [put([n], 'Tail_Stab' + s, 1600, 'Skin_Intake', 0, 1088, 1280, 960) for n, s in (('stab', 'L'), ('stab.001', 'R')) if n in D.objects]; put(pick('ventral'), 'Tail_Ventral', 1000, 'Skin_Intake', 1280, 1088, 768, 288)
    # ---- a dark lining: between the rails and the side panels you would look through the skin from inside
    ln = grab(['body_l', 'body_r'], 'Cockpit_Liner', 3500); b = bmesh.new(); b.from_mesh(ln.data); bmesh.ops.delete(b, geom=[f for f in b.faces if not 1. < f.calc_center_median().y < 6.4], context='FACES'); b.normal_update()
    for v, n in [(v, v.normal.copy()) for v in b.verts]: v.co -= n * .008
    bmesh.ops.reverse_faces(b, faces=b.faces[:]); b.to_mesh(ln.data); b.free(); [ln.data.attributes.remove(a) for a in list(ln.data.attributes) if a.name == 'custom_normal']; ln.data.update(); new.append(give(ln, material('Cockpit_Liner', None, (.012, .012, .014, 1), .9, 0)))
    # ---- glass
    g = grab(pick('canopy', 'canopy_aft'), 'Glass_Canopy', 4200); new.append(give(g, material('Glass_Canopy', None, (.42, .40, .33, 1), .03, 0, alpha=.12))); hg = [o.name for o in old if o.type == 'MESH' and B.mats(o) & {'hudglass', 'lensgreen'}]
    if hg: new.append(give(grab(hg, 'Glass_HUD', 2500), material('Glass_HUD', None, (.35, .55, .45, 1), .03, 0, alpha=.10)))
    # ---- lit screens, one picture for all
    S = [o for o in D.collections['Cockpit'].objects if o in old and B.lit(o)]; hud = [o for o in S if 'hud' in B.mats(o)]; S = [o for o in S if o not in hud]; tex = {}
    for o in S: n = next(n.image for n in o.material_slots[0].material.node_tree.nodes if n.type == 'TEX_IMAGE'); tex.setdefault(os.path.basename(n.filepath) or n.name, []).append(o)
    I = {k: rd(f'{TEX}/{k}') for k in tex}; ks = list(I); k = 1.; pos = None
    while pos is None: W = np.array([[math.ceil(I[q].shape[1] * k) + 4, math.ceil(I[q].shape[0] * k) + 4] for q in ks]); pos = B.place(W, 2048); k *= .985
    C = np.zeros((2048, 2048, 3), np.uint8); P = []
    for q, (x, y, turn), (w, h_) in zip(ks, pos, W):
        i = cv2.resize(I[q], (int(w) - 4, int(h_) - 4), interpolation=cv2.INTER_AREA); i = cv2.copyMakeBorder(i, 2, 2, 2, 2, cv2.BORDER_REPLICATE); i = cv2.rotate(i, cv2.ROTATE_90_CLOCKWISE) if turn else i; a_, b_ = i.shape[:2]; C[y:y + a_, x:x + b_] = i
        for o in tex[q]:
            e = grab([o.name], 's', 10 ** 6); u = arr(e); u = np.c_[(u[:, 0] * (w - 4) + 2), ((1 - u[:, 1]) * (h_ - 4) + 2)]; u = np.c_[h_ - u[:, 1], u[:, 0]] if turn else u; setuv(e, np.c_[(x + u[:, 0]) / 2048, 1 - (y + u[:, 1]) / 2048]); P.append(e)
    cv2.imwrite(f'{TMP}/Screens_c.jpg', C, JPG); B.pick(P); bpy.ops.object.join(); o = P[0]; o.name = 'Cockpit_Screens'; tidy(o); new.append(give(o, material('Screens', 'Screens', rough=.35, emit=True)))
    if hud: cv2.imwrite(f'{TMP}/HUD_c.png', cv2.resize(rd(TEX + '/hud.png', -1), (1024, 1024), interpolation=cv2.INTER_AREA), PNG); new.append(give(grab([o.name for o in hud], 'HUD_Symbols', 10 ** 6), material('HUD', 'HUD', emit=True, alpha='pic')))
    # ---- baked parts
    for n in ('Cockpit_FrontLeft', 'Cockpit_FrontMiddle', 'Cockpit_FrontRight', 'Cockpit_SideLeft', 'Cockpit_SideRight', 'Cockpit_Tub', 'Jet_Parts'): new.append(atlas(n, 2048, [(n, 0, 0, 2048)])[n])
    new += pilot(old)
    W1 = atlas('Weapons', 2048, [('AIM120', 0, 0, 1024), ('AIM9X', 1024, 0, 1024), ('JDAM', 0, 1024, 1024), ('TANK', 1024, 1024, 1024)]); W2 = atlas('Gear', 2048, [('Jet_Nozzle', 0, 0, 1024), ('Gun_Barrels', 1024, 0, 1024), ('POD', 0, 1024, 1024), ('PYLON', 1024, 1024, 512), ('LAUNCHER', 1536, 1024, 512), ('Gun_Tray', 1024, 1536, 512), ('Gear_Wells', 1536, 1536, 512)]); new += [W2['Jet_Nozzle'], W2['Gun_Tray'], W2['Gear_Wells']]; gb = W2['Gun_Barrels']; ax = D.objects['gun_spin'].matrix_world.translation.copy(); gb.data.transform(Mx.Translation(-ax)); gb.location = ax; new.append(gb)
    W3 = atlas('Landing', 2048, [('Gear_Nose', 0, 0, 1024), ('Gear_Right', 1024, 0, 1024), ('Gear_Left', 0, 1024, 1024), ('Gear_Wheel', 1024, 1024, 1024)]); new += [W3[k] for k in ('Gear_Nose', 'Gear_Right', 'Gear_Left')]; w = W3['Gear_Wheel']; w.data.transform(D.objects['wheel_right'].matrix_world.inverted())          # one wheel, used three times
    for n, e in (('Wheel_Right', 'wheel_right'), ('Wheel_Left', 'wheel_left'), ('Wheel_Nose', 'wheel_nose')): mw = D.objects[e].matrix_world.copy(); q = D.objects.new(n, w.data.copy()); q.data.transform(mw.to_3x3().to_4x4()); bpy.context.scene.collection.objects.link(q); q.matrix_world = Mx.Translation(mw.translation); new.append(q)
    for n, mw in spots.items(): u = {**W1, **W2}[n.split('_')[0]]; q = bpy.data.objects.new(n, u.data.copy()); q.data.transform(mw.to_3x3().to_4x4()); bpy.context.scene.collection.objects.link(q); q.matrix_world = Mx.Translation(mw.translation); new.append(q)                       # every part stands straight, the turn is in the mesh
    # ---- the moving effect pictures: small cards inside the jet, the game script only takes their pictures
    for i, n in enumerate(('Explosion_8x8', 'GroundBlast_8x8', 'GunFlash_4x4', 'RocketFire_4x4', 'Smoke_8x8')):
        k = 'Fx_' + n.split('_')[0]; shutil.copy(f'{HERE}/../effects/{n}.png', f'{TMP}/{k}_c.png'); m = D.meshes.new(k); x, r = -.2 + .1 * i, .04; m.from_pydata([(x - r, 0, -r), (x + r, 0, -r), (x + r, 0, r), (x - r, 0, r)], [], [(0, 1, 2, 3)]); m.uv_layers.new(name='UVMap').data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1]); q = D.objects.new(k, m); bpy.context.scene.collection.objects.link(q); q.location = (0, -1, 0); new.append(give(q, material(k, k, emit=None, alpha='pic')))
    bpy.context.view_layer.update()                                                                                       # otherwise parts that were just put somewhere jump back to the middle
    [D.objects.remove(o) for o in list(D.objects) if o not in new]; [setattr(o, 'name', o.name.split('.')[0]) for o in new]; root = D.objects.new('F16', None); bpy.context.scene.collection.objects.link(root); tot = 0; bad = 0
    for o in new: mw = o.matrix_world.copy(); o.parent = root; o.matrix_world = mw; n = B.tris(o); tot += n; bad += n >= 20000; o.hide_render = False; print(f'{o.name:22s} {n:6d} triangles  {o.material_slots[0].material.name}')
    print('parts', len(new), 'triangles', tot, 'too big', bad); print('gun: axis', [round(x, 3) for x in ax], 'muzzle', [round(x, 3) for x in muz], 'hatch hinge', [[round(x, 3) for x in q] for q in hinge]); assert not bad
    # where every part belongs, in studs seen from the pilot's eye: the game script uses it to fit the imported jet to the seat
    L = ['-- made by scripts/export_game.py: the middle and the size of every part, in studs, seen from the eye of the pilot', 'return {']
    for o in new: q = np.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]) - R6.EYE; q = np.c_[q[:, 0], q[:, 2], -q[:, 1]] * R6.K; a, b = q.min(0), q.max(0); L.append(f"\t{o.name} = {{ center = Vector3.new({', '.join('%.4f' % x for x in (a + b) / 2)}), size = Vector3.new({', '.join('%.4f' % x for x in b - a)}) }},")
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../roblox/src/Parts.lua'), 'w').write('\n'.join(L + ['}']) + '\n')
    st = lambda p: 'Vector3.new(' + ', '.join('%.4f' % x for x in ((p[0] - R6.EYE[0]) * R6.K, (p[2] - R6.EYE[2]) * R6.K, -(p[1] - R6.EYE[1]) * R6.K)) + ')'
    open(HERE + '/../roblox/src/Gun.lua', 'w').write(f'-- made by scripts/export_game.py: where the gun shoots, the axis its barrels spin around, and the hinge of the hatch (studs, seen from the eye of the pilot)\nreturn {{\n\tMuzzle = {st(muz)},\n\tAxis = {st(ax)},\n\tHinge = {{ {st(hinge[0])}, {st(hinge[1])} }},\n}}\n')
    B.pick(new + [root]); bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_apply=True, export_tangents=False, export_image_format='AUTO', export_animations=False, export_yup=True, export_cameras=False, export_lights=False)
    sys.path.insert(0, HERE + '/../../ar15-fps/scripts'); import merge_glb                                                # no bright red data pictures (their red is not used) and no empty parent
    j, _ = merge_glb.read(OUT); names = {n['name'] for n in j['nodes'] if 'mesh' in n}; tmp = TMP + '/F16_Models.glb'; merge_glb.merge(tmp, [OUT], names); shutil.move(tmp, OUT); print('file', round(os.path.getsize(OUT) / 1e6, 1), 'MB')


if __name__ == '__main__': main()
