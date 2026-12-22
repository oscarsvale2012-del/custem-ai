"""Everything the game needs:  python export_game.py gun.blend texture_dir out_dir [data|all]
  data : Rig + animation clips as Roblox modules, bundled with the scripts into AR15_FPS.rbxmx
  all  : the same plus AR15_Viewmodel.glb / .fbx, AR15_Rig_Animated.fbx and the textures"""
import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Matrix
from xml.sax.saxutils import escape
import anim, r6arms, gun, glass, rig, sight

S = 1000 / r6arms.STUD                                   # metres -> studs
C3 = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)   # Blender (right, forward, up) -> Roblox (right, up, back)
C4 = np.eye(4); C4[:3, :3] = C3
REL = ('Mag', 'Bolt', 'Charge', 'Trigger', 'Selector', 'MagRelease', 'BoltCatch', 'DustCover', 'Foregrip')


def to_roblox(m):
    r = C4 @ m @ C4.T
    r[:, :3, 3] *= S
    return r


def clip_module(k):
    m = anim.solve(k)
    step = 2 if k.loop else 1
    idx = np.arange(0, k.n, step)
    if idx[-1] != k.n - 1:                              # loops with an odd length: resample so that the last frame is the first
        idx = np.linspace(0, k.n - 1, len(idx))
    fps = (len(idx) - 1) / k.dur
    out = []
    Gi = np.linalg.inv(m['Gun'])
    for b in ('CameraBone', 'Gun', 'Right Arm', 'Left Arm') + REL:
        x = to_roblox(m[b] if b not in REL else Gi @ m[b])
        if b in REL and np.abs(x - np.eye(4)).max() < 1e-6:
            continue
        q = np.roll(rig.quats(x[:, :3, :3]), -1, 1)       # x y z w
        v = np.c_[x[:, :3, 3], q]
        if not np.allclose(idx, idx.astype(int)):
            i = np.minimum(idx.astype(int), k.n - 2); f = (idx - i)[:, None]
            v = v[i] * (1 - f) + v[i + 1] * f
            v[:, 3:] /= np.linalg.norm(v[:, 3:], axis=1, keepdims=True)
        else:
            v = v[idx.astype(int)]
        out.append((b, ','.join(str(int(a)) for a in np.round(v * 1e5).ravel())))
    ev = ', '.join(f'{e} = {t:.3f}' for e, t in k.events.items())
    s = f'-- made by scripts/export_game.py, do not edit\nreturn {{\n\tfps = {fps:.6f},\n\tframes = {len(idx)},\n\tloop = {str(k.loop).lower()},\n\tevents = {{ {ev} }},\n\tbones = {{\n'
    return s + ''.join(f'\t\t["{b}"] = "{t}",\n' for b, t in out) + '\t},\n}\n'


def load(gun_blend):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(gun_blend) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith('AR15_')]
    obs = [o for o in dst.objects if o]
    for o in obs:
        bpy.context.scene.collection.objects.link(o)
    ra = r6arms.mesh('Right Arm'); ra['bone'] = 'Right Arm'
    la = ra.copy(); la.data = ra.data.copy(); la.name = 'Left Arm'; la['bone'] = 'Left Arm'
    bpy.context.scene.collection.objects.link(la)
    for o in obs + [ra, la]:
        o.data.name = o.name
    return obs, ra, la


def rig_module(obs):
    t = '-- made by scripts/export_game.py, do not edit. Sizes and centres in studs, in the space of the bone that carries the part.\nreturn {\n\tParts = {\n'
    for o in obs:
        co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co)
        p = co.reshape(-1, 3) @ C3.T * S
        a, b = p.min(0), p.max(0)
        f = lambda v: ', '.join(f'{x:.5f}' for x in v)
        t += f'\t\t["{o.name}"] = {{ bone = "{o["bone"]}", size = {{ {f(b - a)} }}, center = {{ {f((a + b) / 2)} }} }},\n'
    wx, wz = 37.2, 26.4                                  # the clear window of the hood
    c = C3 @ np.array([0, sight.LENS_Y - 3.2, sight.S0[2] + 38.8]) * S / 1000
    return t + f'\t}},\n\tLens = {{ width = {wx * S / 1000:.5f}, height = {wz * S / 1000:.5f}, center = {{ {c[0]:.5f}, {c[1]:.5f}, {c[2]:.5f} }} }},\n}}\n'


def rbxmx(out, src, modules, clips):
    n = [0]

    def item(cls, name, body='', source=None, extra=''):
        n[0] += 1
        s = f'<Item class="{cls}" referent="R{n[0]}"><Properties><string name="Name">{escape(name)}</string>{extra}'
        if source is not None:
            s += '<ProtectedString name="Source">' + escape(source) + '</ProtectedString>'
        return s + '</Properties>' + body + '</Item>'
    rd = lambda f: open(os.path.join(src, f + '.lua')).read()
    body = item('Script', 'Client', source=rd('Client'), extra='<bool name="Disabled">false</bool><token name="RunContext">2</token>')
    body += item('ModuleScript', 'Settings', source=rd('Settings')) + item('ModuleScript', 'Sampler', source=rd('Sampler')) + item('ModuleScript', 'Rig', source=modules['Rig'])
    body += item('BindableEvent', 'Shot') + item('Folder', 'Clips', ''.join(item('ModuleScript', a, source=b) for a, b in clips.items()))
    x = '<roblox version="4">' + item('Folder', 'AR15_FPS', body) + '</roblox>\n'
    open(os.path.join(out, 'AR15_FPS.rbxmx'), 'w').write(x)
    return len(x)


def game_material(name, s, tex):
    """plain Principled + image textures, which is what importers understand"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    t = m.node_tree; p = t.nodes['Principled BSDF']; L = t.links.new
    def im(ch, cs):
        q = t.nodes.new('ShaderNodeTexImage'); q.image = bpy.data.images.load(os.path.join(tex, f'{s}_{ch}.png'), check_existing=True); q.image.colorspace_settings.name = cs; return q.outputs[0]
    L(im('color', 'sRGB'), p.inputs['Base Color']); L(im('rough', 'Non-Color'), p.inputs['Roughness']); L(im('metal', 'Non-Color'), p.inputs['Metallic'])
    nm = t.nodes.new('ShaderNodeNormalMap'); L(im('normal', 'Non-Color'), nm.inputs['Color']); L(nm.outputs[0], p.inputs['Normal'])
    return m


def scaled(o, k):
    o.data.transform(Matrix.Scale(k, 4)); o.data.update()


def main():
    gb, tex, out, mode = sys.argv[1], sys.argv[2], sys.argv[3], (sys.argv[4] if len(sys.argv) > 4 else 'all')
    src = os.path.join(out, 'src'); os.makedirs(os.path.join(src, 'Clips'), exist_ok=True)
    obs, ra, la = load(gb)
    R = rig_module(obs + [ra, la]); open(os.path.join(src, 'Rig.lua'), 'w').write(R)
    lib = anim.library(); clips = {}
    for k in lib.values():
        clips[k.name] = clip_module(k); open(os.path.join(src, 'Clips', k.name + '.lua'), 'w').write(clips[k.name])
    size = rbxmx(out, src, dict(Rig=R), clips)
    big = max(clips, key=lambda a: len(clips[a]))
    print('rbxmx', size // 1024, 'KB, longest clip module', big, len(clips[big]), 'characters')
    if mode != 'all':
        return
    import tempfile
    small = tempfile.mkdtemp()
    td = os.path.join(out, 'textures'); os.makedirs(td, exist_ok=True)
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    for s in ('Receiver', 'Handguard', 'Furniture', 'Magazine', 'Sight', 'Arms'):
        for ch in ('color', 'rough', 'metal', 'normal'):
            i = Image.open(os.path.join(tex, f'{s}_{ch}.png')); i = i.convert('L' if ch in ('rough', 'metal') else 'RGB')
            i.save(os.path.join(td, f'{s}_{ch}.png'), optimize=True)
            if i.width > 2048:                         # the receiver is 4096; the 3D file carries it at 2048
                i = i.resize((2048, 2048), Image.LANCZOS)
            i.save(os.path.join(small, f'{s}_{ch}.png'))
    mats = {}
    for o in obs + [ra, la]:
        s = o.get('set') if o['bone'] not in ('Right Arm', 'Left Arm') else 'Arms'
        o.data.materials.clear()
        if o.name == 'AR15_SightGlass':
            g = bpy.data.materials.new('AR15_Glass_Game'); g.use_nodes = True; p = g.node_tree.nodes['Principled BSDF']
            p.inputs['Base Color'].default_value, p.inputs['Roughness'].default_value, p.inputs['Alpha'].default_value = (.35, .62, .52, 1), .03, .2
            o.data.materials.append(g)
        else:
            if s not in mats:
                mats[s] = game_material('AR15_' + s, s, small)
            o.data.materials.append(mats[s])
        scaled(o, S)                                   # one unit = one stud
    ra.location, la.location = (1.6, 0, -1), (-1.6, 0, -1)
    bpy.context.view_layer.update()
    gun.op(obs + [ra, la])
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, 'AR15_Viewmodel.glb'), use_selection=True, export_apply=True, export_tangents=True, export_image_format='JPEG', export_image_quality=95, export_animations=False, export_yup=True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, 'AR15_Viewmodel.fbx'), use_selection=True, axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True, use_tspace=True, path_mode='STRIP', bake_anim=False, object_types={'MESH'})
    # skinned version with every clip as a take, for Blender, Unity, Unreal or Roblox's own animation importer
    ob, cam, lib, _ = rig.assemble(gb, tex, showreel=False)
    keep = [o for o in bpy.data.objects if o.type == 'MESH']
    ob.scale = (S,) * 3
    bpy.context.view_layer.update()
    gun.op([*keep, ob])
    bpy.ops.export_scene.fbx(filepath=os.path.join(out, 'AR15_Rig_Animated.fbx'), use_selection=True, axis_forward='-Z', axis_up='Y', add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_simplify_factor=.05, use_tspace=True, object_types={'MESH', 'ARMATURE'}, path_mode='STRIP')
    for f in sorted(os.listdir(out)):
        q = os.path.join(out, f)
        if os.path.isfile(q):
            print(f'  {f} {os.path.getsize(q) / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
