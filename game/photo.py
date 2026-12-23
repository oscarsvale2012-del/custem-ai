"""python photo.py out_dir width samples [names]     pictures of the combined game: the scripts run in the stand-in for Roblox, Blender draws everything where they have put it. Not a picture from Roblox itself."""
import sys, os, math, pickle
out, W, SPP = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]); want = sys.argv[4:]; os.makedirs(out, exist_ok=True); sys.argv = sys.argv[:1] + ['hand']
from world import *
S_ = {}; num = lambda t: [float(x) for x in t.values()]
def keep(name, cam_=None, fov=None):
    c = num(g.where(cam)); fv = cam.FieldOfView
    P = [(q[1], q[2], num(q[3]), num(q[4]), q[5], tuple(q[6][i] for i in (1, 2, 3)), q[7], q[8], q[9], q[10]) for q in g.dump().values()]
    F_ = [(num(g.where(b.Adornee)), b.Size[1], b.StudsOffset.Z, b.ImageLabel.Image, b.ImageLabel.ImageRectOffset.X, b.ImageLabel.ImageRectOffset.Y, b.ImageLabel.ImageTransparency) for b in g.workspace.GetDescendants(g.workspace).values() if b.Name == 'Film']
    G_ = [(num(g.where(o)), (o.Size.X, o.Size.Y), o.SurfaceGui.Frame.ImageLabel.Image, [*o.SurfaceGui.Frame.ImageLabel.Position.values()], o.SurfaceGui.CanvasSize.X, o.SurfaceGui.CanvasSize.Y, o.SurfaceGui.Frame.ImageLabel.Size.values()) for o in g.workspace.GetDescendants(g.workspace).values() if o.Name in ('ScreenPicture', 'HudPicture')]; G_ = [(*q[:6], [*q[6]][1]) for q in G_]
    S_[name] = dict(parts=P, films=F_, screens=G_, cam=cam_ or c, fov=fov or fv, eye=cam_ is None)
def aim(p, q): return num(g.where(T({'CFrame': L.eval('function(a, b, c, d, e, f) return CFrame.lookAt(Vector3.new(a, b, c), Vector3.new(d, e, f)) end')(*p, *q)})))
r = root; r.CFrame = C(T([20., 3., 105., 1, 0, 0, 0, 1, 0, 0, 0, 1])); cam.CFrame = LOOK(20, 4.5, 105, -math.radians(24)); run(2); keep('start')
stand(84, 4.5, 60); g.pressPrompt(seat.ProximityPrompt); run(1.); keep('seat'); keep('gear', aim((85, 4.2, 66), (99.5, 5.2, 48)), 50); keep('outside', aim((70, 7, 96), (99, 10, 58)), 46)
g.press('F', True); run(2.55); keep('missile'); g.press('MouseButton1'); run(1.2); keep('field', aim((70, 24, 20), (100, 6, 300)), 40)
sys.path.insert(0, A + '/tests'); import bpy, view; from mathutils import Matrix, Vector
sunway = [g.sunAt().X, g.sunAt().Y, g.sunAt().Z]
for name, s in S_.items():
    if want and name not in want: continue
    view.mats.clear(); view.kit.clear(); view.pics.clear(); sc = view.start(W, W * 9 // 16, SPP); bpy.ops.import_scene.gltf(filepath=F + '/roblox/F16_Models.glb'); fx = {}
    for o in [o for o in sc.objects if o.type == 'MESH' and o.name not in view.kit]:
        me = o.data; me.transform(o.matrix_world); c = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3); view.kit[o.name] = (me, c.min(0), c.max(0))
        if o.name.startswith('Fx_'): fx[o.name] = next(n.image for n in me.materials[0].node_tree.nodes if n.type == 'TEX_IMAGE')
        bpy.data.objects.remove(o)
    w = sc.world; w.cycles_visibility.diffuse = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1.15; w.light_settings.ao_factor = .0; sc.cycles.diffuse_bounces = 1; hide = s['eye'] and name in ('seat', 'missile')
    for p in s['parts']:
        if p[6] >= 1 or p[0].startswith(('Fx_', 'HumanoidRoot')) or (hide and p[0] in ('Head', 'Handle', 'Pilot_Head', 'Pilot_Helmet', 'Pilot_Visor', 'Pilot_Mask')) or (p[0] in ('Torso', 'Head', 'Left Arm', 'Right Arm', 'Left Leg', 'Right Leg', 'Handle') and p[1] == 'Part'): continue
        view.thing(p)
    cm = view.camera(); cm.matrix_world = view.matrix(s['cam']); cm.data.angle = math.radians(s['fov']); M = view.matrix(s['cam']).to_3x3()
    for cf, size, z, im, x, y, clear in s['films']:
        i = next(v for k, v in fx.items() if k in im or v.name.split('.')[0] in im); m = view.flat('film', (1, 1, 1), 1, 0, 1, i, 1.); q = [(-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0)]; u, v = x / 1024, 1 - y / 1024
        o = bpy.data.objects.new('film', view.mesh('film', q, [(0, 1, 2, 3)], [(u, v - .125), (u + .125, v - .125), (u + .125, v), (u, v)])); o.data.materials.append(m); o.visible_shadow = False; mm = M.to_4x4(); mm.translation = view.Q @ Vector(cf[:3]) + M @ Vector((0, 0, z)); o.matrix_world = mm @ Matrix.Scale(size, 4); sc.collection.objects.link(o)
    for cf, (w_, h_), im, at_, cw, ch, big in s['screens']:                                        # the lit screens: pictures without light, on flat parts
        i = next(v for k, v in fx.items() if k in im or v.name.split('.')[0] in im); m = view.flat('screen', (1, 1, 1), 1, 0, 1, i, 1.); u, v = -at_[1] / big, 1 + at_[3] / big; du, dv = cw / big, ch / big
        o = bpy.data.objects.new('screen', view.mesh('screen', [(-w_ / 2, -h_ / 2, 0), (w_ / 2, -h_ / 2, 0), (w_ / 2, h_ / 2, 0), (-w_ / 2, h_ / 2, 0)], [(0, 1, 2, 3)], [(u, v - dv), (u + du, v - dv), (u + du, v), (u, v)])); o.data.materials.append(m); o.visible_shadow = False; o.matrix_world = view.matrix(cf); sc.collection.objects.link(o)
    view.sun(sunway); sc.view_settings.exposure = .3; sc.render.filepath = f'{out}/{name}.png'; bpy.ops.render.render(write_still=True); print('drawn', name, len(s['parts']), 'parts', len(s['films']), 'films', flush=True)
