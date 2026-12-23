"""Everything that stands around in the shooting range, as one 3D file for Roblox (1 unit = 1 stud):
python world_kit.py texture_dir picture_dir out.blend [game_dir]
Names: W_... = models, Pic_... = little cards that only carry a picture (this way all pictures arrive with one import)."""
import bpy, bmesh, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K, kit_textures as T
from manifold3d import Manifold as M, CrossSection as C
from mats import N
BAY, WIDE, HIGH, THICK = 13, 11, 9.5, .9
X = WIDE / 2
SILL, LINTEL, PIER = 3.2, 7.6, 5.4                   # windows
DOOR = (4.4, 8.6, 7.0)                               # opening for a door in a bay: from, to, height
PX = 2048
OBJ = {}


class Piece:
    def __init__(s, name, sheet):
        s.name, s.sheet, s.v, s.f, s.uv, s.smooth = 'W_' + name, sheet, [], [], [], []

    def quad(s, pts, uv, smooth=False):
        n = len(s.v); s.v += [tuple(p) for p in pts]; s.f.append(tuple(range(n, n + len(pts)))); s.uv += [tuple(q) for q in uv]; s.smooth.append(smooth)

    def make(s):
        me = bpy.data.meshes.new(s.name); me.from_pydata(s.v, [], s.f); u = me.uv_layers.new(name='UVMap')
        u.data.foreach_set('uv', np.array(s.uv, np.float32).ravel()); me.polygons.foreach_set('use_smooth', s.smooth)
        o = bpy.data.objects.new(s.name, me); bpy.context.scene.collection.objects.link(o); o['sheet'] = s.sheet
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.validate(); OBJ[s.name] = o
        return o


def wall_uv(along, z):
    return along / BAY, (z / HIGH * T.WALL[3]) / PX


def plain_uv(along, h):
    return along / BAY + .37, 1 - (T.PLAIN[3] - (.12 + np.clip(h, 0, 3.2)) / 3.5 * T.PLAIN[3]) / PX


def swatch(name, a, b, size=1.94):
    """a, b in studs on a sample of the prop sheet (1.94 studs wide)"""
    x, y, w, h = T.PROPS[name]
    f = lambda q: .02 + .96 * np.clip(q / size, 0, 1)
    return (x + f(a) * w) / PX, 1 - (y + (1 - f(b)) * h) / PX


def block(p, x0, x1, y0, y1, z0, z1, big='x', skip='', mat=None, off=(0, 0)):
    """box; the two faces across the axis `big` carry the wall picture, the others plain concrete. mat: a sample of the prop sheet instead"""
    c = lambda i, j, k: ((x0, x1)[i], (y0, y1)[j], (z0, z1)[k])
    F = {'-x': [c(0, 1, 0), c(0, 0, 0), c(0, 0, 1), c(0, 1, 1)], '+x': [c(1, 0, 0), c(1, 1, 0), c(1, 1, 1), c(1, 0, 1)], '-y': [c(0, 0, 0), c(1, 0, 0), c(1, 0, 1), c(0, 0, 1)],
         '+y': [c(1, 1, 0), c(0, 1, 0), c(0, 1, 1), c(1, 1, 1)], '-z': [c(0, 1, 0), c(1, 1, 0), c(1, 0, 0), c(0, 0, 0)], '+z': [c(0, 0, 1), c(1, 0, 1), c(1, 1, 1), c(0, 1, 1)]}
    for n, q in F.items():
        if n in skip.split():
            continue
        ax = n[1]; a, b = {'x': (1, 2), 'y': (0, 2), 'z': (1, 0)}[ax]
        if mat:
            uv = [swatch(mat, abs(w[a] - (x0, y0, z0)[a]) + off[0], abs(w[b] - (x0, y0, z0)[b]) + off[1], max(1.94, *(abs(q[2][i] - q[0][i]) for i in range(3)))) for w in q]
        elif ax == big:
            uv = [wall_uv(w[a] + off[0], w[2]) for w in q]
        elif ax == 'z' or big == 'x' and ax == 'y' or big == 'y' and ax == 'x':
            long_ = a if (abs(q[2][a] - q[0][a]) >= abs(q[2][b] - q[0][b])) else b; short = b if long_ == a else a
            uv = [plain_uv(w[long_], abs(w[short] - (x0, y0, z0)[short])) for w in q]
        p.quad(q, uv)


def corridor():
    for s in 'AB':
        p = Piece('WindowWall_' + s, 'Wall' + s); a, b = -X - THICK, -X
        block(p, a, b, 0, PIER, 0, HIGH, skip='-y +y'); block(p, a, b, PIER, BAY, 0, SILL, skip='-y +y'); block(p, a, b, PIER, BAY, LINTEL, HIGH, skip='-y +y')
        for y, d in ((PIER, 1), (BAY, -1)):                                          # sides of the opening
            q = [(a, y, SILL), (b, y, SILL), (b, y, LINTEL), (a, y, LINTEL)]; q = q if d < 0 else q[::-1]
            p.quad(q, [plain_uv(w[2], w[0] - a) for w in q])
        block(p, b - .02, b + .22, PIER - .15, BAY + .15, SILL - .10, SILL + .05); p.make()
        p = Piece('Wall_' + s, 'Wall' + s); block(p, X, X + THICK, 0, BAY, 0, HIGH, skip='-y +y'); p.make()
        p = Piece('DoorWall_' + s, 'Wall' + s); d0, d1, dh = DOOR
        block(p, X, X + THICK, 0, d0, 0, HIGH, skip='-y'); block(p, X, X + THICK, d1, BAY, 0, HIGH, skip='+y'); block(p, X, X + THICK, d0, d1, dh, HIGH, skip='-y +y'); p.make()
    p = Piece('DoorFrame', 'Props'); d0, d1, dh = DOOR
    for a in ((d0 - .16, d0, 0, dh + .16), (d1, d1 + .16, 0, dh + .16), (d0, d1, dh, dh + .16)):
        block(p, X - .07, X + THICK + .07, *a, mat='rust')
    p.make()
    p = Piece('WindowBars', 'Props')
    for y in np.linspace(PIER, BAY, 5)[1:-1]:
        block(p, -X - .56, -X - .42, y - .06, y + .06, SILL, LINTEL, mat='rust')
    block(p, -X - .56, -X - .42, PIER, BAY, 5.62, 5.72, mat='rust'); p.make()
    p = Piece('Floor', 'Floor'); q = [(-X, 0, 0), (X, 0, 0), (X, BAY, 0), (-X, BAY, 0)]; p.quad(q, [((w[0] + X) / WIDE, w[1] / BAY) for w in q])
    q = [(-X, BAY, -.6), (X, BAY, -.6), (X, 0, -.6), (-X, 0, -.6)]; p.quad(q, [((w[0] + X) / WIDE, w[1] / BAY) for w in q]); p.make()
    p = Piece('Ceiling', 'Ceiling'); cu = lambda w: ((w[0] + X) / WIDE, w[1] / BAY); h = HIGH - .95
    for y0, y1, z in ((-.36, .36, h), (.36, BAY - .36, HIGH)):
        q = [(-X, y1, z), (X, y1, z), (X, y0, z), (-X, y0, z)]; p.quad(q, [cu(w) for w in q])
    for y, d in ((-.36, -1), (.36, 1)):
        q = [(-X, y, h), (X, y, h), (X, y, HIGH), (-X, y, HIGH)]; q = q if d < 0 else q[::-1]; p.quad(q, [((w[0] + X) / WIDE, .3 + (w[2] - h) / BAY) for w in q])
    q = [(-X - THICK, -.36, HIGH + .7), (X + THICK, -.36, HIGH + .7), (X + THICK, BAY - .36, HIGH + .7), (-X - THICK, BAY - .36, HIGH + .7)]; p.quad(q, [cu(w) for w in q]); p.make()
    p = Piece('Lamp', 'Props'); block(p, -.30, .30, 4.4, 8.4, HIGH - .62, HIGH - .40, mat='steel'); block(p, -.22, .22, 4.5, 8.3, HIGH - .66, HIGH - .60, mat='lamp', skip='+z')
    for y in (5.0, 7.8):
        block(p, -.03, .03, y - .03, y + .03, HIGH - .40, HIGH, mat='dark', skip='+z -z')
    p.make()
    p = Piece('Pipes', 'Props')
    for z, r, x, m in ((HIGH - 1.32, .14, X - .32, 'steel'), (HIGH - 1.75, .09, X - .22, 'rust'), (HIGH - 1.25, .19, X - .82, 'steel')):
        n = 12
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            for j in range(4):
                y0, y1 = BAY * j / 4, BAY * (j + 1) / 4
                q = [(x + r * math.cos(t), y, z + r * math.sin(t)) for t, y in ((a, y1), (a, y0), (b, y0), (b, y1))]
                p.quad(q, [swatch(m, (w[1] - y0) / 3.25 * 1.94, (.3 * j + t) % 1.6) for w, t in zip(q, (i * .1, i * .1, (i + 1) * .1, (i + 1) * .1))], True)
        for y in (3.0, 9.5):
            block(p, x - r - .03, x + r + .03, y - .06, y + .06, z - r - .03, z + r + .03, mat='rust')
    p.make()
    # end wall with a wide opening to the yard; wall across the corridor with a door and two windows
    p = Piece('EndWall', 'WallB'); w = 3.0
    block(p, -X, -w, 0, THICK, 0, HIGH, 'y', '-x', off=(X, 0)); block(p, w, X, 0, THICK, 0, HIGH, 'y', '+x', off=(X, 0)); block(p, -w, w, 0, THICK, 8, HIGH, 'y', '-x +x', off=(X, 0)); p.make()
    p = Piece('Partition', 'WallA'); d = 2.1; t = .6
    block(p, -X, -X + .7, 0, t, 0, HIGH, 'y', '-x', off=(X, 0)); block(p, X - .7, X, 0, t, 0, HIGH, 'y', '+x', off=(X, 0)); block(p, -d - .7, -d, 0, t, 0, HIGH, 'y', off=(X, 0)); block(p, d, d + .7, 0, t, 0, HIGH, 'y', off=(X, 0))
    block(p, -d, d, 0, t, 7, HIGH, 'y', '-x +x', off=(X, 0))
    for a, b in ((-X + .7, -d - .7), (d + .7, X - .7)):
        block(p, a, b, 0, t, 0, SILL, 'y', '-x +x', off=(X, 0)); block(p, a, b, 0, t, LINTEL, HIGH, 'y', '-x +x', off=(X, 0))
    p.make()


def turned(p, pts, uv, about, ang):
    c, s = math.cos(ang), math.sin(ang)
    p.quad([((x - about[0]) * c - (y - about[1]) * s + about[0], (x - about[0]) * s + (y - about[1]) * c + about[1], z) for x, y, z in pts], uv)


def props():
    p = Piece('Crate', 'Props'); s = 1.55; f = .16
    block(p, -s / 2 + .05, s / 2 - .05, -s / 2 + .05, s / 2 - .05, .05, s - .05, mat='crate')
    for a in (-1, 1):                                               # frame of battens
        for b in (-1, 1):
            block(p, *sorted((a * s / 2, a * (s / 2 - f))), *sorted((b * s / 2, b * (s / 2 - f))), 0, s, mat='crate2', off=(.3, 0))
            for z in (0, s - f):
                block(p, *sorted((a * s / 2, a * (s / 2 - f))), -s / 2 + f, s / 2 - f, z, z + f, mat='crate2'); block(p, -s / 2 + f, s / 2 - f, *sorted((b * s / 2, b * (s / 2 - f))), z, z + f, mat='crate2')
    p.make()
    for name, m in (('Barrel', 'barrel'), ('BarrelRust', 'barrel2')):
        p = Piece(name, 'Props'); n = 28
        prof = [(.0, 2.62), (.80, 2.62), (.82, 2.72), (.88, 2.72), (.88, 2.64), (.85, 2.60), (.85, 1.86), (.90, 1.82), (.85, 1.78), (.85, .92), (.90, .88), (.85, .84), (.85, .10), (.88, .06), (.88, 0), (.0, 0)]
        L = np.cumsum([0] + [math.dist(a, b) for a, b in zip(prof, prof[1:])]); L = L / L[-1] * 1.9
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            for j in range(len(prof) - 1):
                (r0, z0), (r1, z1) = prof[j], prof[j + 1]
                q = [(r0 * math.cos(a), r0 * math.sin(a), z0), (r1 * math.cos(a), r1 * math.sin(a), z1), (r1 * math.cos(b), r1 * math.sin(b), z1), (r0 * math.cos(b), r0 * math.sin(b), z0)]
                uv = [swatch(m, (i + e) / n * 1.9, g) for e, g in ((0, L[j]), (0, L[j + 1]), (1, L[j + 1]), (1, L[j]))]
                if r0 < 1e-6: q, uv = q[:3], uv[:3]
                elif r1 < 1e-6: q, uv = [q[0], q[1], q[3]], [uv[0], uv[1], uv[3]]
                p.quad(q, uv, 5 <= j <= 12)
        p.make()
    rng = np.random.default_rng(12)
    for k in (1, 2):                                                # one bay of broken stone and paper along the walls
        p = Piece(f'Rubble{k}', 'Props')
        for i in range(34):
            s = rng.uniform(.05, .22) * (1.6 if rng.random() < .08 else 1); sx = rng.choice([-1, 1]); c = (sx * (X - .25 - abs(rng.normal(0, .7))), rng.uniform(.4, BAY - .4)); h = s * rng.uniform(.5, 1.0)
            th = np.sort(rng.uniform(0, 2 * math.pi, 6)); r = s * rng.uniform(.6, 1.1, 6); top = [(c[0] + .62 * q * math.cos(t), c[1] + .62 * q * math.sin(t), h * rng.uniform(.7, 1.1)) for q, t in zip(r, th)]; bot = [(c[0] + q * math.cos(t), c[1] + q * math.sin(t), -.01) for q, t in zip(r, th)]
            o = rng.uniform(0, 1.3, 2); p.quad(top, [swatch('concrete', o[0] + w[0] - c[0] + .25, o[1] + w[1] - c[1] + .25) for w in top])
            for j in range(6):
                q = [bot[j], bot[(j + 1) % 6], top[(j + 1) % 6], top[j]]; p.quad(q, [swatch('concrete', o[0] + a, o[1] + b) for a, b in ((0, 0), (.25, 0), (.25, h), (0, h))])
        for i in range(7):
            c = (rng.uniform(-X + .6, X - .6), rng.uniform(.6, BAY - .6)); q = [(c[0] + a, c[1] + b, .015 + .012 * rng.random()) for a, b in ((-.33, -.46), (.33, -.46), (.33, .46), (-.33, .46))]
            turned(p, q, [swatch('paper', .2 + a, .2 + b) for a, b in ((0, 0), (.66, 0), (.66, .92), (0, .92))], c, rng.uniform(0, 6))
        p.make()
    p = Piece('Barrier', 'WallB')                                   # concrete road barrier for the yard
    prof = [(-.95, 0), (.95, 0), (.95, .25), (.45, 1.0), (.28, 2.8), (-.28, 2.8), (-.45, 1.0), (-.95, .25)]; l = 8; L = np.cumsum([0] + [math.dist(a, b) for a, b in zip(prof, prof[1:] + prof[:1])])
    for j in range(1, len(prof)):
        a, b = prof[j], prof[(j + 1) % len(prof)]
        q = [(a[0], 0, a[1]), (a[0], l, a[1]), (b[0], l, b[1]), (b[0], 0, b[1])]; p.quad(q, [plain_uv(w[1], g) for w, g in zip(q, (L[j] % 3, L[j] % 3, L[j] % 3 + math.dist(a, b), L[j] % 3 + math.dist(a, b)))])
    for y, s in ((0, 1), (l, -1)):
        q = [(a, y, z) for a, z in prof][::s]; p.quad(q, [plain_uv(w[0] + 1, w[2]) for w in q])
    p.make()


def door():
    """an old door of six boards, already torn into pieces along the grain. x from the hinge, z up; the ledges are on the back (+y).
    Returns rows of pieces; each knows its neighbours"""
    rng = np.random.default_rng(77); W, H, n, t = 4.2, 7.0, 6, .22; w = W / n; pieces = []
    for c in range(n):
        x0, x1 = c * w, (c + 1) * w; cuts = [0.0]
        z = .0
        while H - z > 1.75:
            z += rng.uniform(.80, 1.25); cuts.append(z)
        cuts.append(H); lines = []
        for z in cuts[1:-1]:                                                                 # a tear: long uneven teeth
            m = rng.integers(5, 8); xs = np.r_[x0, np.sort(rng.uniform(x0 + .04, x1 - .04, m)), x1]; zs = z + rng.uniform(.06, .36, m + 2) * np.where(np.arange(m + 2) % 2, 1, -1); lines.append(list(zip(xs, zs)))
        lines = [[(x0, 0), (x1, 0)]] + lines + [[(x0, H), (x1, H)]]
        for r in range(len(lines) - 1):
            poly = lines[r] + lines[r + 1][::-1]; g = K.cs(poly); s = M.extrude(g, t).transform([[1, 0, 0, 0], [0, 0, 1, -t / 2], [0, 1, 0, 0]])
            for z in (1.2, 3.55, 5.9):                                                        # ledges
                e = g ^ K.cs([(.12, z - .32), (W - .12, z - .32), (W - .12, z + .32), (.12, z + .32)])
                if not e.is_empty():
                    s += M.extrude(e, .16).transform([[1, 0, 0, 0], [0, 0, 1, t / 2 - .01], [0, 1, 0, 0]])
            me = s.to_mesh(); v = np.asarray(me.vert_properties)[:, :3]; f = np.asarray(me.tri_verts)
            p = Piece(f'Door_{c + 1}_{r + 1}', 'Door')
            for tri in f:
                q = v[tri]; nr = np.cross(q[1] - q[0], q[2] - q[0]); l = np.linalg.norm(nr)
                if l < 1e-9: continue
                nr /= l
                if abs(nr[1]) > .7:
                    R = T.DOOR_F if nr[1] < 0 else T.DOOR_B
                    uv = [((R[0] + a[0] / W * R[2]) / PX, 1 - (R[1] + (1 - a[2] / H) * R[3]) / PX) for a in q] if q[:, 1].max() < t / 2 + .01 else [((R[0] + (.004 + (a[2] - min((.88, 3.23, 5.58), key=lambda l: abs(l + .32 - q[:, 2].mean()))) / W) * R[2]) / PX, 1 - (R[1] + (.04 + a[0] / H) * R[3]) / PX) for a in q]
                else:                                                                       # torn edges show raw wood
                    al = q[:, 2] if abs(nr[0]) > .5 else q[:, 0]
                    uv = [((.1 + (a % 3.6) / 4.4), 1 - (30 + (d + .3) / .7 * 300) / PX) for a, d in zip(al, q[:, 1])]
                p.quad(q, uv)
            p.make(); pieces.append((c + 1, r + 1))
    p = Piece('DoorIron', 'Props')                                                          # handle and hinges
    for y0, y1 in ((-.36, -.11), (.11, .40)):
        block(p, W - .48, W - .40, y0, y1, 3.42, 3.50, mat='steel')
    for y in (-.40, .34):
        block(p, W - 1.02, W - .40, y, y + .07, 3.41, 3.51, mat='steel')
    for y0, y1 in ((-.13, -.11), (.11, .13)):
        block(p, W - .56, W - .30, y0, y1, 3.0, 3.78, mat='dark')
    p.make()
    return pieces


def pictures(pic):
    """one small card per picture"""
    for i, f in enumerate(sorted(q[:-4] for q in os.listdir(pic) if q.endswith('.png'))):
        me = bpy.data.meshes.new('Pic_' + f); x, y = 30 + i % 10 * 1.2, i // 10 * 1.2
        me.from_pydata([(x, y, 0), (x + 1, y, 0), (x + 1, y, 1), (x, y, 1)], [], [(0, 1, 2), (0, 2, 3)]); u = me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1])
        o = bpy.data.objects.new('Pic_' + f, me); bpy.context.scene.collection.objects.link(o); o['picture'] = f; OBJ[o.name] = o


def materials(tex, pic):
    import tempfile, cv2
    tmp = tempfile.mkdtemp(); done = {}
    for o in OBJ.values():
        key = o.get('sheet') or o['picture']
        if key not in done:
            m = bpy.data.materials.new('Kit_' + key); m.use_nodes = True; t = m.node_tree; p = t.nodes['Principled BSDF']; p.inputs['Roughness'].default_value = .8
            def im(path, cs):
                if not o.get('picture') or key.endswith('_n'):                          # jpg keeps the file small; only pictures with see-through edges stay png
                    j = f'{tmp}/{os.path.basename(path)[:-4]}.jpg'; cv2.imwrite(j, cv2.imread(path), [cv2.IMWRITE_JPEG_QUALITY, 86]); path = j
                q = t.nodes.new('ShaderNodeTexImage'); q.image = bpy.data.images.load(path, check_existing=True); q.image.colorspace_settings.name = cs; return q
            if o.get('picture'):
                q = im(f'{pic}/{key}.png', 'sRGB'); t.links.new(q.outputs[0], p.inputs['Base Color'])
                if not key.endswith('_n'):
                    t.links.new(q.outputs[1], p.inputs['Alpha'])
            else:
                t.links.new(im(f'{tex}/{key}_color.png', 'sRGB').outputs[0], p.inputs['Base Color']); t.links.new(im(f'{tex}/{key}_rough.png', 'Non-Color').outputs[0], p.inputs['Roughness'])
                if os.path.exists(f'{tex}/{key}_metal.png'):
                    t.links.new(im(f'{tex}/{key}_metal.png', 'Non-Color').outputs[0], p.inputs['Metallic'])
                n = t.nodes.new('ShaderNodeNormalMap'); t.links.new(im(f'{tex}/{key}_normal.png', 'Non-Color').outputs[0], n.inputs['Color']); t.links.new(n.outputs[0], p.inputs['Normal'])
            done[key] = m
        o.data.materials.clear(); o.data.materials.append(done[key]); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))


def export(path):
    bpy.ops.object.select_all(action='DESELECT')
    for o in OBJ.values():
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_apply=True, export_tangents=True, export_image_format='AUTO', export_animations=False, export_yup=True)
    print('world kit', round(os.path.getsize(path) / 1e6, 1), 'MB')


def data():
    """sizes and centres for the game: Roblox axes (right, up, back)"""
    t = '-- made by scripts/world_kit.py, do not edit. Size and centre of every model in studs, measured from the corner or joint it is placed by.\nreturn {\n'
    f = lambda v: ', '.join(f'{x:.4f}' for x in v); far = 0
    for n, o in sorted(OBJ.items()):
        co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); q = co.reshape(-1, 3)[:, [0, 2, 1]] * [1, 1, -1]; a, b = q.min(0), q.max(0)
        if n.startswith('W_'):
            t += f'\t["{n}"] = {{ size = {{ {f(b - a)} }}, center = {{ {f((a + b) / 2)} }} }},\n'
    return t + '}\n'


def main():
    tex, pic, blend = sys.argv[1:4]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    corridor(); props(); pieces = door(); pictures(pic); materials(tex, pic)
    big = max(OBJ.values(), key=lambda o: len(o.data.polygons)); print('models', len(OBJ), 'triangles', sum(len(p.vertices) - 2 for o in OBJ.values() for p in o.data.polygons), 'biggest', big.name, len(big.data.polygons), 'door pieces', len(pieces))
    bpy.ops.wm.save_as_mainfile(filepath=blend, compress=True)
    if len(sys.argv) > 4:
        game = sys.argv[4]; os.makedirs(game + '/src', exist_ok=True); open(game + '/src/Kit.lua', 'w').write(data()); export(game + '/World_Kit.glb')


if __name__ == '__main__':
    main()
