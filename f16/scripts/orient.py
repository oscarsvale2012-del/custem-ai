"""python orient.py in.blend out.blend    Roblox only draws the front of every triangle. This finds the outside of every piece (the side from which test rays reach the open sky) and turns the wrong ones around."""
import bpy, bmesh, sys, os, math, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
src, dst = [os.path.abspath(p) for p in sys.argv[1:3]]; bpy.ops.wm.open_mainfile(filepath=src); D = bpy.data
clear = lambda o: any(s.material and any(k in s.material.name.lower() for k in ('glass', 'canopy', 'lens', 'hud')) and not 'frame' in s.material.name.lower() for s in o.material_slots)
O = [o for o in D.objects if o.type == 'MESH' and len(o.data.polygons)]; ALONE = {'aim120', 'aim9x', 'jdam', 'tank', 'pylon', 'pod', 'launcher'}; home = lambda o: o.users_collection[0].name
def tree(which): 
  vs, fs, n = [], [], 0
  for o in O:
    if clear(o) or not which(home(o)): continue
    m = o.data; p = np.zeros(len(m.vertices) * 3); m.vertices.foreach_get('co', p); M = np.array(o.matrix_world); p = p.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; vs.append(p); fs += [[i + n for i in f.vertices] for f in m.polygons]; n += len(p)
  return BVHTree.FromPolygons(np.vstack(vs).tolist(), fs, epsilon=0.) if vs else None
TREE = {k: tree(lambda c, k=k: c == k) for k in ALONE}; TREE['all'] = tree(lambda c: c not in ALONE); T = None          # the weapons lie on top of each other in the file: each one is tested alone
rng = np.random.default_rng(1); W = rng.normal(size=(24, 3)); W /= np.linalg.norm(W, axis=1, keepdims=True); done, turned, bad = set(), 0, []
def sky(p, n):
    """how many rays reach the sky on this side"""
    k = 0
    for w in W: d = V(w); d = d if d.dot(n) > 0 else -d; h = T.ray_cast(p + n * 4e-4, d, 60.); k += 1 if h[0] is None else .02 * min(h[3], .5)          # hidden pieces: the side with more free space
    return k
for o in O:
    if o.data in done or home(o) == 'Cockpit' or clear(o) or o.name.startswith('R6_'): continue
    T = TREE.get(home(o)) or TREE['all']; m = o.data; done.add(m); R = o.matrix_world; N = R.to_3x3().inverted().transposed(); old = np.array([c.vector[:] for c in m.corner_normals]); custom = m.has_custom_normals; b = bmesh.new(); b.from_mesh(m); b.faces.ensure_lookup_table(); left = set(b.faces); flip = []
    while left:                                                                                   # one connected piece after the other
        f0 = left.pop(); piece = {f0: 1}; q = [f0]
        while q:
            f = q.pop()
            for l in f.loops:
                for l2 in l.edge.link_loops:
                    g = l2.face
                    if g is not f and g not in piece and len(l.edge.link_faces) == 2: piece[g] = piece[f] * (-1 if l2.vert == l.vert else 1); left.discard(g); q.append(g)          # neighbours must run the other way along the shared edge
        F = sorted(piece, key=lambda f: -f.calc_area())[:400]; F = F[::max(1, len(F) // 40)]; v = 0.
        for f in F: c = R @ f.calc_center_median(); n = (N @ f.normal).normalized() * piece[f]; v += (sky(c, n) - sky(c, -n)) * f.calc_area()
        if v == 0: bad.append((o.name, len(piece)))
        flip += [f for f, s in piece.items() if s * (1 if v >= 0 else -1) < 0]
    if flip:
        turned += 1; idx = {f.index for f in flip}; bmesh.ops.reverse_faces(b, faces=flip); b.to_mesh(m); m.update()
        if custom:                                                                                 # the smooth look stays, on the right side
            new = np.zeros_like(old)
            for p in m.polygons:
                li = list(p.loop_indices); o_ = old[li]
                if p.index in idx: o_ = -o_[[0] + list(range(len(li) - 1, 0, -1))]                    # reversed corners: the first one stays first
                new[li] = o_
            m.normals_split_custom_set([tuple(x) for x in new])
    b.free()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import backs                                             # second test: what does somebody really see from outside and from the seat?
both, wrong_way = {}, set()
for round_ in range(2):
    for g, L, small in backs.groups():
        for k, (n, b, e) in backs.look(L, small).items():
            o = D.objects[k]
            if home(o) == 'Pilot' or k.startswith('canopy_frame') or b <= 5 or b <= .045 * n or o.data in both or o.data in wrong_way and round_ == 0: continue
            if round_ == 0 and b > .6 * n: wrong_way.add(o.data); o.data.flip_normals()                                    # nearly always the back: turn it
            elif round_ == 1:                                                                                             # a thin wall that is seen from both sides: give it a second side
                both[o.data] = 1; m = o.data; b_ = bmesh.new(); b_.from_mesh(m); b_.normal_update(); F = b_.faces[:]; k2 = bmesh.ops.duplicate(b_, geom=F)['geom']; F2 = [x for x in k2 if isinstance(x, bmesh.types.BMFace)]; V2 = [x for x in k2 if isinstance(x, bmesh.types.BMVert)]; N2 = [x.normal.copy() for x in V2]
                for v, q in zip(V2, N2): v.co -= q * .0015
                bmesh.ops.reverse_faces(b_, faces=F2); b_.to_mesh(m); b_.free(); m.update()
print('turned after looking:', sorted(m.name for m in wrong_way), '; got a second side:', sorted(m.name for m in both))
wrong = 0
for o in O:
    if o.users_collection[0].name == 'Cockpit' or clear(o): continue
    m = o.data; c = np.array([x.vector[:] for x in m.corner_normals]); k = sum(1 for p in m.polygons if np.dot(c[p.loop_indices[0]:p.loop_indices[0] + p.loop_total].mean(0), p.normal) < 0); wrong += k
    if k > 3: print('normals against the face', o.name, k, len(m.polygons), m.has_custom_normals)
bpy.ops.wm.save_as_mainfile(filepath=dst); print('pieces turned in', turned, 'of', len(done), 'objects; undecided', bad[:20], len(bad), 'corner normals against their face', wrong)
