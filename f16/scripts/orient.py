"""python orient.py in.blend out.blend    Roblox only draws the front of every triangle. This finds the outside of every piece (the side from which test rays reach the open sky) and turns the wrong ones around."""
import bpy, bmesh, sys, os, math, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
src, dst = [os.path.abspath(p) for p in sys.argv[1:3]]; bpy.ops.wm.open_mainfile(filepath=src); D = bpy.data
clear = lambda o: any(s.material and any(k in s.material.name.lower() for k in ('glass', 'canopy', 'lens', 'hud')) and not 'frame' in s.material.name.lower() for s in o.material_slots)
O = [o for o in D.objects if o.type == 'MESH' and len(o.data.polygons)]; vs, fs, n = [], [], 0
for o in O:
    if clear(o): continue
    m = o.data; p = np.zeros(len(m.vertices) * 3); m.vertices.foreach_get('co', p); M = np.array(o.matrix_world); p = p.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; vs.append(p); fs += [[i + n for i in f.vertices] for f in m.polygons]; n += len(p)
T = BVHTree.FromPolygons(np.vstack(vs).tolist(), fs, epsilon=0.); rng = np.random.default_rng(1); W = rng.normal(size=(14, 3)); W /= np.linalg.norm(W, axis=1, keepdims=True); done, turned, bad = set(), 0, []
def sky(p, n):
    """how many rays reach the sky on this side"""
    k = 0
    for w in W: d = V(w); d = d if d.dot(n) > 0 else -d; h = T.ray_cast(p + n * 4e-4, d, 60.); k += 1 if h[0] is None else .02 * min(h[3], .5)          # hidden pieces: the side with more free space
    return k
for o in O:
    if o.data in done or o.users_collection[0].name == 'Cockpit' or clear(o): continue
    m = o.data; done.add(m); R = o.matrix_world; N = R.to_3x3().inverted().transposed(); old = np.array([c.vector[:] for c in m.corner_normals]); custom = m.has_custom_normals; b = bmesh.new(); b.from_mesh(m); b.faces.ensure_lookup_table(); left = set(b.faces); flip = []
    while left:                                                                                   # one connected piece after the other
        f0 = left.pop(); piece = {f0: 1}; q = [f0]
        while q:
            f = q.pop()
            for l in f.loops:
                for l2 in l.edge.link_loops:
                    g = l2.face
                    if g is not f and g not in piece and len(l.edge.link_faces) == 2: piece[g] = piece[f] * (-1 if l2.vert == l.vert else 1); left.discard(g); q.append(g)          # neighbours must run the other way along the shared edge
        F = sorted(piece, key=lambda f: -f.calc_area())[:400]; F = F[::max(1, len(F) // 28)]; v = 0.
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
wrong = 0
for o in O:
    if o.users_collection[0].name == 'Cockpit' or clear(o): continue
    m = o.data; c = np.array([x.vector[:] for x in m.corner_normals]); k = sum(1 for p in m.polygons if np.dot(c[p.loop_indices[0]:p.loop_indices[0] + p.loop_total].mean(0), p.normal) < 0); wrong += k
    if k > 3: print('normals against the face', o.name, k, len(m.polygons), m.has_custom_normals)
bpy.ops.wm.save_as_mainfile(filepath=dst); print('pieces turned in', turned, 'of', len(done), 'objects; undecided', bad[:20], len(bad), 'corner normals against their face', wrong)
