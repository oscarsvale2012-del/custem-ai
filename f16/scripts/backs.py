"""python backs.py file.blend     which pieces show their back side to somebody who looks at the jet from outside or from the pilot's eye (Roblox does not draw back sides)"""
import bpy, sys, os, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
GLASS = ('canopy', 'glass', 'hudglass', 'hudpicture', 'combiner', 'Glass', 'HUD_Symbols', 'burner', 'flame', 'plume', 'visor'); WEAPONS = ('aim120', 'aim9x', 'jdam', 'tank', 'pylon', 'pod', 'launcher')
is_glass = lambda o: o.name.startswith(GLASS) and not o.name.startswith('canopy_')


def look(L, small=False, rays=2600):
    """{name: [times seen, times the back was seen, one place]} for the objects of the list L"""
    d = bpy.context.evaluated_depsgraph_get(); vs, fs, own, names, n = [], [], [], [], 0
    for o in L:
        if is_glass(o) or not len(o.data.polygons): continue
        m = o.evaluated_get(d).to_mesh(); M = o.matrix_world; flip = M.determinant() < 0; p = np.array([(M @ v.co)[:] for v in m.vertices])
        for f in m.polygons: q = [i + n for i in f.vertices]; fs.append(q[::-1] if flip else q)
        own += [len(names)] * len(m.polygons); names.append(o.name); vs.append(p); n += len(p); o.evaluated_get(d).to_mesh_clear()
    if not vs: return {}
    P = np.vstack(vs); T = BVHTree.FromPolygons(P.tolist(), fs, epsilon=0.); rng = np.random.default_rng(3); R = {}; lo, hi = P.min(0), P.max(0); mid = (lo + hi) / 2; far = np.linalg.norm(hi - lo)
    def ray(p, r):
        h = T.ray_cast(p, r)
        if h[0] is None: return
        q = R.setdefault(names[own[h[2]]], [0, 0, None]); q[0] += 1
        if h[1].dot(r) > .02: q[1] += 1; q[2] = [round(c, 2) for c in h[0]]
    for i in range(90):                                                                                                  # all around
        z = 1 - 2 * (i + .5) / 90; a = i * 2.39996; w = (1 - z * z) ** .5; u = np.array([w * np.cos(a), w * np.sin(a), z]); e = V(mid + u * far) if small else V((0, .5, 0)) + V(u * [11, 13, 9])
        for k in range(rays // 4 if small else rays): t = V(rng.uniform(lo, hi)) if small or k % 2 else V((rng.uniform(-.7, .7), rng.uniform(1.5, 5.5), rng.uniform(-1.1, 1.3))); ray(e, (t - e).normalized())
    if not small:
        for k in range(60000): ray(V((0, 3.25, .82)), V(rng.normal(size=3)).normalized())                                 # the pilot's eye
    return R


def groups():
    """the jet with everything on it, and every weapon alone (in the file they lie in the middle of the jet)"""
    O = [o for o in bpy.data.objects if o.type == 'MESH' and len(o.data.polygons)]; home = lambda o: o.users_collection[0].name
    yield 'all', [o for o in O if home(o) not in WEAPONS + ('Stores',) and not o.name.startswith(('R6_Head', 'helmet', 'mask'))], False
    for w in WEAPONS: yield w, [o for o in O if home(o) == w], True


if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); total = 0
    for g, L, small in groups():
        R = look(L, small)
        for k, (n, b, e) in sorted(R.items(), key=lambda x: -x[1][1]):
            if b > max(5, .01 * n): total += 1; print(f'{g:9s}{k:24s} back seen {b:5d} of {n:6d}   e.g. {e}')
    print('pieces that show their back:', total)
