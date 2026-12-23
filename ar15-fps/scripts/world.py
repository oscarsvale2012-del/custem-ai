"""Preview set: an abandoned concrete corridor with daylight through broken windows. The player walks along +y.
Only for the preview clips; the game files do not include it."""
import bpy, math, numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mats import N

W, H, L = 3.3, 2.95, 46.0          # corridor width, height, length
EYE = 1.68


def stone(name, base, scale=1.0, wet=0.0, dado=None, dirt=.6, tiles=None):
    m = bpy.data.materials.new(name)
    k = N(m)
    P = k.n('NewGeometry').outputs['Position']
    s = k.n('SeparateXYZ'); k.link(P, s.inputs[0]); X, Y, Z = s.outputs
    big, mid, fine = k.noise(P, .55 * scale, 6, .6), k.noise(P, 3.2 * scale, 8, .65), k.noise(P, 38 * scale, 5, .6)
    streak = k.noise(P, 1.4, 6, .6, (2.6, 2.6, .16))
    c = k.mix(k.ramp(mid, .3, .7), tuple(q * .72 for q in base), tuple(min(1, q * 1.18) for q in base))
    rough, h = k.mixf(big, .92, .62), k.math('ADD', k.math('MULTIPLY', mid, .010), k.math('MULTIPLY', fine, .0022))
    if dado:                                                    # old paint up to shoulder height, flaking off
        fl = k.math('ADD', k.math('MULTIPLY', mid, .75), k.math('MULTIPLY', big, .5))
        on = k.math('MULTIPLY', k.ramp(Z, 1.335, 1.325), k.ramp(fl, .70, .685))
        pc = k.mix(k.ramp(streak, .35, .75), dado, tuple(q * .55 for q in dado))
        c = k.mix(on, c, pc)
        c = k.mix(k.math('MULTIPLY', k.ramp(k.math('ABSOLUTE', k.math('SUBTRACT', Z, 1.36)), .026, .022), k.ramp(fl, .72, .70)), c, (.055, .015, .012))
        rough = k.mixf(on, rough, k.mixf(mid, .30, .62))
        h = k.math('ADD', h, k.math('MULTIPLY', on, .0016))
    c = k.mix(k.math('MULTIPLY', k.ramp(streak, .52, .78), dirt), c, (.030, .024, .017))
    if name != 'Ceiling':
        low = k.math('MULTIPLY', k.ramp(Z, .38, .0), k.ramp(mid, .25, .6)) if name == 'Wall' else k.ramp(big, .55, .72)
        c = k.mix(k.math('MULTIPLY', low, .75), c, (.022, .018, .013))
    if wet:
        w = k.ramp(k.math('ADD', big, k.math('MULTIPLY', mid, .18)), .60, .70)
        c = k.mix(k.math('MULTIPLY', w, .62), c, (.012, .011, .010))
        rough = k.mixf(w, k.mixf(mid, .55, .9), .045)
        h = k.math('MULTIPLY', h, k.math('SUBTRACT', 1.0, k.math('MULTIPLY', w, .97)))
    vo = k.n('TexVoronoi', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = .42
    k.link(k.vec('ADD', P, k.vec('SCALE', k.n('TexNoise').outputs[1], scale=.35)), vo.inputs['Vector'])
    cr = k.math('MULTIPLY', k.ramp(vo.outputs[0], .012, .002), k.ramp(big, .48, .6))
    c = k.mix(cr, c, (.008, .007, .006)); h = k.math('SUBTRACT', h, k.math('MULTIPLY', cr, .006))
    pr, out, bp = k.n('BsdfPrincipled'), k.n('OutputMaterial'), k.n('Bump')
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = .9, 1.0
    k.link(h, bp.inputs['Height']); k.put(pr.inputs['Base Color'], c); k.put(pr.inputs['Roughness'], rough); k.link(bp.outputs[0], pr.inputs['Normal']); k.link(pr.outputs[0], out.inputs[0])
    return m


def plain(name, col, rough=.6, metal=0, noise=.35, emit=None):
    m = bpy.data.materials.new(name)
    k = N(m)
    P = k.n('NewGeometry').outputs['Position']
    pr, out = k.n('BsdfPrincipled'), k.n('OutputMaterial')
    k.put(pr.inputs['Base Color'], k.mix(k.ramp(k.noise(P, 6, 6, .65), .35, .7), tuple(q * (1 - noise) for q in col), col))
    k.put(pr.inputs['Roughness'], rough); k.put(pr.inputs['Metallic'], metal)
    if emit:
        k.put(pr.inputs['Emission Color'], col); k.put(pr.inputs['Emission Strength'], emit)
    k.link(pr.outputs[0], out.inputs[0])
    return m


def box(name, x0, x1, y0, y1, z0, z1, mat, col, rot=0, bev=0):
    me = bpy.data.meshes.new(name)
    c = np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    v = [(x - c[0], y - c[1], z - c[2]) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location, o.rotation_euler = c, (0, 0, rot)
    col.objects.link(o)
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 2
    return o


def build(start=-1.0):
    col = bpy.data.collections.new('Preview Set')
    bpy.context.scene.collection.children.link(col)
    wall, floor, ceil = stone('Wall', (.33, .315, .28), dado=(.075, .135, .125)), stone('Floor', (.17, .165, .155), wet=1), stone('Ceiling', (.36, .35, .32), dirt=.8)
    metal, rust, dark, wood, paper = plain('PaintedSteel', (.16, .18, .17), .45, .5), plain('Rust', (.16, .065, .030), .8, .3), plain('Dark', (.012, .012, .012), .7), plain('Wood', (.20, .12, .062), .7), plain('Paper', (.55, .53, .46), .9)
    y0, y1 = start - 3, start - 3 + L
    B = lambda n, *a, **k: box(n, *a, col, **k)
    B('Floor', -W, W, y0, y1, -.2, 0, floor)
    B('Ceiling', -W, W, y0, y1, H, H + .25, ceil)
    # right wall: solid, with doorways; left wall: window openings that let the sun in
    x = W / 2
    pitch = 4.2
    n = int(L / pitch)
    for i in range(n):
        a = y0 + i * pitch
        # left: sill, lintel, pier
        B('Sill', -x - .28, -x, a, a + pitch, 0, 1.02, wall); B('Lintel', -x - .28, -x, a, a + pitch, 2.42, H, wall); B('Pier', -x - .28, -x, a, a + 1.75, 1.02, 2.42, wall)
        w0, w1 = a + 1.75, a + pitch
        for q in np.linspace(w0, w1, 5)[1:-1]:
            B('Mullion', -x - .17, -x - .13, q - .018, q + .018, 1.02, 2.42, rust)
        B('Transom', -x - .17, -x - .13, w0, w1, 1.78, 1.81, rust)
        B('SillBoard', -x - .03, -x + .07, w0 - .05, w1 + .05, 1.00, 1.04, ceil)
        # right: wall with a recessed steel door in every second bay
        if i % 2 == 1:
            d = a + 2.0
            B('WallR', x, x + .28, a, d, 0, H, wall); B('WallR', x, x + .28, d + 1.05, a + pitch, 0, H, wall); B('Head', x, x + .28, d, d + 1.05, 2.12, H, wall)
            B('Door', x + .13, x + .18, d, d + 1.05, 0, 2.12, metal); B('Frame', x - .02, x + .2, d - .05, d, 0, 2.17, rust); B('Frame', x - .02, x + .2, d + 1.05, d + 1.10, 0, 2.17, rust); B('Frame', x - .02, x + .2, d - .05, d + 1.10, 2.12, 2.17, rust)
            B('Handle', x + .07, x + .13, d + .10, d + .22, 1.02, 1.05, dark); B('Kick', x + .12, x + .131, d + .05, d + 1.0, .05, .32, rust)
        else:
            B('WallR', x, x + .28, a, a + pitch, 0, H, wall)
        B('Beam', -x, x, a - .11, a + .11, H - .30, H, ceil, bev=.01)
        if i % 2 == 0:
            B('Lamp', -.09, .09, a + 1.4, a + 2.6, H - .20, H - .13, dark)
    B('End', -W, W, y1, y1 + .2, 0, H, wall)
    B('Start', -W, W, y0 - .2, y0, 0, H, wall)
    # pipes and cable tray
    for z, r, xx in ((H - .42, .045, x - .10), (H - .56, .028, x - .07), (H - .40, .060, x - .26)):
        me = bpy.data.meshes.new('Pipe'); t = np.linspace(0, 2 * np.pi, 14, endpoint=False)
        v = [(xx + r * math.cos(q), yy, z + r * math.sin(q)) for yy in (y0, y1) for q in t]
        me.from_pydata(v, [], [(j, (j + 1) % 14, 14 + (j + 1) % 14, 14 + j) for j in range(14)]); me.materials.append(rust if r < .04 else metal); me.polygons.foreach_set('use_smooth', [True] * 14)
        col.objects.link(bpy.data.objects.new('Pipe', me))
    # clutter along the edges
    rng = np.random.default_rng(12)
    for i in range(170):
        s = rng.uniform(.012, .075) * (1 if rng.random() < .9 else 1.7)
        sx = rng.choice([-1, 1])
        px, py = sx * (x - abs(rng.normal(0, .22)) - .06), rng.uniform(y0 + 2, y1 - 1)
        B('Rubble', px - s, px + s, py - s * .8, py + s * .8, 0, s * rng.uniform(.5, 1.1), [wall, ceil, floor][rng.integers(3)], rot=rng.uniform(0, 3), bev=s * .25)
    for i in range(60):
        px, py = rng.uniform(-x + .1, x - .1), rng.uniform(y0 + 2, y1 - 1)
        B('Sheet', px - .10, px + .10, py - .145, py + .145, .001, .0025, paper, rot=rng.uniform(0, 3))
    for py, sx in ((start + 6.5, 1), (start + 15.0, -1), (start + 24.5, 1), (start + 29.0, -1)):
        px = sx * (x - .34)
        for a, (dx, z) in enumerate(((0, 0), (.02 * sx, .42))):
            B('Crate', px - .26 + dx, px + .26 + dx, py - .30, py + .30, z, z + .41, wood, rot=.12 * (a + 1) * sx, bev=.008)
        B('Barrel', px - .25, px + .25, py + .9, py + 1.35, 0, .82, rust, rot=.4, bev=.10)
    # light: low sun through the windows, sky, a weak working lamp, and dusty air
    w = bpy.data.worlds.new('Preview Sky'); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value, bg.inputs[1].default_value = (.50, .66, .95, 1), 1.15
    s = bpy.data.lights.new('Sun', 'SUN'); s.energy, s.angle, s.color = 15.0, .010, (1, .83, .62)
    so = bpy.data.objects.new('Sun', s); col.objects.link(so)
    from mathutils import Vector
    so.rotation_euler = Vector((.80, .34, -.50)).to_track_quat('-Z', 'Y').to_euler()
    for i in range(n):                                         # sky portals keep the noise down
        a = y0 + i * pitch
        l = bpy.data.lights.new('Portal', 'AREA'); l.shape, l.size, l.size_y, l.energy, l.color = 'RECTANGLE', pitch - 1.75, 1.4, 34, (.72, .84, 1)
        o = bpy.data.objects.new('Portal', l); col.objects.link(o); o.location = (-x - .30, a + 1.75 + (pitch - 1.75) / 2, 1.72); o.rotation_euler = Vector((1, 0, -.12)).to_track_quat('-Z', 'Y').to_euler()
    return col


def haze(density=.012):
    """thin dust so the sun draws shafts"""
    m = bpy.data.materials.new('Haze'); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    v = t.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Density'].default_value = density; v.inputs['Anisotropy'].default_value = .5
    o = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(v.outputs[0], o.inputs['Volume'])
    b = box('Air', -W / 2 - .2, W / 2, -4, -4 + L, 0, H, m, bpy.data.collections['Preview Set'])
    return b


def denoise(src, dst):
    """clean a baked light map with Open Image Denoise: photograph it flat, one sample, with the denoiser on"""
    sc = bpy.data.scenes.new('dn')
    im = bpy.data.images.load(src); im.colorspace_settings.name = 'Non-Color'
    n = im.size[0]
    me = bpy.data.meshes.new('dn'); me.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(); uv.data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1])
    m = bpy.data.materials.new('dn'); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    i, e, o = t.nodes.new('ShaderNodeTexImage'), t.nodes.new('ShaderNodeEmission'), t.nodes.new('ShaderNodeOutputMaterial')
    i.image, i.interpolation = im, 'Closest'; t.links.new(i.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], o.inputs[0]); me.materials.append(m)
    q = bpy.data.objects.new('dn', me); sc.collection.objects.link(q)
    c = bpy.data.cameras.new('dn'); c.type, c.ortho_scale = 'ORTHO', 1.0
    k = bpy.data.objects.new('dn', c); k.location = (.5, .5, 1); sc.collection.objects.link(k); sc.camera = k
    r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage, r.filter_size = n, n, 100, .01
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.use_adaptive_sampling, sc.cycles.pixel_filter_type = 1, True, False, 'BOX'
    sc.cycles.filter_width = .01
    sc.view_settings.view_transform = 'Raw'
    f = r.image_settings; f.file_format, f.color_mode, f.color_depth = 'OPEN_EXR', 'RGB', '16'
    r.filepath = dst
    bpy.ops.render.render(write_still=True, scene=sc.name)
    bpy.data.scenes.remove(sc); bpy.data.objects.remove(q); bpy.data.objects.remove(k); bpy.data.images.remove(im)


def load(work):
    """the corridor with its light baked in (bake_world.py): walls glow with what they reflect, puddles still mirror, the lamps still light the gun"""
    with bpy.data.libraries.load(f'{work}/corridor_raw.blend') as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith(('Corridor', 'Sun', 'Portal'))]; dst.worlds = src.worlds
    col = bpy.data.collections.new('Preview Set'); bpy.context.scene.collection.children.link(col)
    bpy.context.scene.world = dst.worlds[0]
    for o in dst.objects:
        col.objects.link(o)
        if o.type != 'MESH':
            continue
        k = o.name[8]
        m = bpy.data.materials.new('Baked' + k); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); m.cycles.emission_sampling = 'NONE'
        def tex(ch, data):
            n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f'{work}/c_{k}_{ch}'); n.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return n.outputs[0]
        def node(kind, *inp, **kw):
            n = t.nodes.new(kind)
            for a, b in kw.items():
                setattr(n, a, b)
            for q, a in zip(n.inputs, inp):
                if a is not None:
                    t.links.new(a, q) if hasattr(a, 'node') else setattr(q, 'default_value', a)
            return n
        mul = node('ShaderNodeVectorMath', tex('light_dn.exr', True), tex('albedo.png', False), operation='MULTIPLY').outputs[0]
        # thin dust: measured from a render with real volume scattering, which takes three times as long
        far = node('ShaderNodeMath', node('ShaderNodeCameraData').outputs['View Distance'], -.006, operation='MULTIPLY').outputs[0]
        clear = node('ShaderNodeMath', far, operation='EXPONENT').outputs[0]
        air = node('ShaderNodeEmission', (.321, .415, .576, 1), 1.0).outputs[0]
        em = node('ShaderNodeEmission', mul, 1.0, name='Lit').outputs[0]
        rough = tex('wet.png', True)
        nm = node('ShaderNodeNormalMap', 1.0, tex('normal.png', True), space='OBJECT').outputs[0]
        gl = node('ShaderNodeBsdfAnisotropic', (1, 1, 1, 1), rough); t.links.new(nm, gl.inputs['Normal'])
        fr = node('ShaderNodeFresnel', 1.36, nm).outputs[0]
        wet = node('ShaderNodeMapRange', rough, .16, .42, 1.0, 0.0).outputs[0]
        mix = node('ShaderNodeMixShader', node('ShaderNodeMath', fr, wet, operation='MULTIPLY').outputs[0], em, gl.outputs[0])
        body = node('ShaderNodeMixShader', clear, air, mix.outputs[0]).outputs[0]
        t.links.new(node('ShaderNodeAddShader', body, node('ShaderNodeEmission', (1, .83, .62, 1), beams(node)).outputs[0]).outputs[0], node('ShaderNodeOutputMaterial').inputs[0])
        o.data.materials.clear(); o.data.materials.append(m)
        o.data.polygons.foreach_set('material_index', np.zeros(len(o.data.polygons), int))
    return col


def beams(node, start=-1.0, steps=9, strength=.017):
    """sunlight hanging in the dust: walk from the wall back to the eye and count how much of the way lies in the light of a window"""
    P, I = (node('ShaderNodeNewGeometry').outputs[q] for q in ('Position', 'Incoming'))
    D = node('ShaderNodeCameraData').outputs['View Distance']
    jit = node('ShaderNodeTexWhiteNoise', P, noise_dimensions='3D').outputs[0]
    M = lambda op, a, b=None, c=None: node('ShaderNodeMath', a, b, c, operation=op).outputs[0]
    sx, sy, sz = .80, .34, -.50; pitch = 4.2; total = None
    for i in range(steps):
        far = M('MULTIPLY', D, M('MULTIPLY_ADD', jit, 1 / steps, i / steps))
        q = node('ShaderNodeVectorMath', I, None, P, None, operation='MULTIPLY_ADD'); node_scale = node('ShaderNodeCombineXYZ', far, far, far).outputs[0]
        q.id_data.links.new(node_scale, q.inputs[1]); q = q.outputs[0]
        y = node('ShaderNodeVectorMath', q, (-sy / sx, 1, 0), operation='DOT_PRODUCT').outputs['Value']        # slide back along the sun to the window wall
        z = node('ShaderNodeVectorMath', q, (-sz / sx, 0, 1), operation='DOT_PRODUCT').outputs['Value']
        inside = M('MULTIPLY', M('GREATER_THAN', M('FRACT', M('MULTIPLY_ADD', y, 1 / pitch, (-(start - 3) - W / 2 * sy / sx) / pitch + 100)), 1.75 / pitch), M('COMPARE', z, 1.72 + W / 2 * sz / sx, .68))
        total = inside if total is None else M('ADD', total, inside)
    return M('MULTIPLY', M('MULTIPLY', total, D), strength / steps)


def path(reel):
    """put the player in the corridor: walk forward, drift a little sideways, turn the head a touch"""
    n, t = reel.n, reel.t
    d = reel.path
    x = .12 * np.sin(d * .32) + .05 * np.sin(d * .9 + 1)
    yaw = np.degrees(np.arctan(np.gradient(x, t[1])) * .10) * -1
    yaw += 2.4 * np.sin(t * .55 + .5) * np.clip(1 - reel.ads, 0, 1) * .8
    return np.c_[x, d, np.full(n, EYE)], yaw


def on_bone(o, rig, bone, col):
    from mathutils import Matrix
    col.objects.link(o)
    o.parent, o.parent_type, o.parent_bone = rig, 'BONE', bone
    o.matrix_parent_inverse = Matrix.Translation((0, -rig.data.bones[bone].length, 0))


def fill(rig):
    """soft light that travels with the player, so the rifle never sinks into the dark"""
    from mathutils import Vector
    col = bpy.data.collections['Preview Set']
    for n, p, e, s, c in (('FillKey', (-.55, -.10, .55), 3.2, .7, (.80, .90, 1)), ('FillRim', (.70, .55, .60), 1.6, .5, (1, .86, .70))):
        l = bpy.data.lights.new(n, 'AREA'); l.size, l.energy, l.color = s, e, c
        o = bpy.data.objects.new(n, l)
        on_bone(o, rig, 'CameraBone', col)
        o.location = p
        o.rotation_euler = (Vector((.07, .42, -.12)) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
        o.visible_camera = False


def shots(rig, reel, P, yaw):
    """muzzle flash and ejected cases for every shot in the take"""
    from rig import PIVOT, anim
    col = bpy.data.collections['Preview Set']
    tip = max(v.co.y for v in _rest(rig, anim.FLASH_PART)) + .004
    times = [t for t, e in reel.ev if e == 'shot']
    l = bpy.data.lights.new('MuzzleFlash', 'POINT'); l.color, l.shadow_soft_size, l.volume_factor = (1, .62, .28), .02, .12
    lo = bpy.data.objects.new('MuzzleFlash', l); on_bone(lo, rig, 'Gun', col)
    lo.location = np.array([0, tip + .03, 0]) - PIVOT['Gun']
    em = bpy.data.materials.new('Flash'); em.use_nodes = True
    t = em.node_tree; t.nodes.clear(); a, o_ = t.nodes.new('ShaderNodeEmission'), t.nodes.new('ShaderNodeOutputMaterial')
    a.inputs[0].default_value, a.inputs[1].default_value = (1, .50, .16, 1), 42
    at, tr, mx_, pw = t.nodes.new('ShaderNodeAttribute'), t.nodes.new('ShaderNodeBsdfTransparent'), t.nodes.new('ShaderNodeMixShader'), t.nodes.new('ShaderNodeMath')
    at.attribute_name = 'gas'; pw.operation = 'POWER'; pw.inputs[1].default_value = 1.9; t.links.new(at.outputs['Fac'], pw.inputs[0])       # hot at the muzzle, gone at the tips
    t.links.new(pw.outputs[0], mx_.inputs[0]); t.links.new(tr.outputs[0], mx_.inputs[1]); t.links.new(a.outputs[0], mx_.inputs[2]); t.links.new(mx_.outputs[0], o_.inputs[0])
    rng = np.random.default_rng(4)
    v, f, gas = [], [], []
    for pos, way, size in anim.JETS:                          # a few short tongues of gas out of the muzzle, and out of the ports on top
        way = np.array(way, float) / np.linalg.norm(way); e1 = np.cross(way, [.3, .1, .9]); e1 /= np.linalg.norm(e1); e2 = np.cross(way, e1)
        for q in range(16):
            an, ln, r = rng.uniform(0, 6.28), rng.uniform(.03, .085) * size, rng.uniform(.005, .012) * size ** .6
            d = way + (e1 * math.cos(an) + e2 * math.sin(an)) * rng.uniform(.05, .55); d /= np.linalg.norm(d)
            s_ = np.cross(d, e1); s_ /= np.linalg.norm(s_); u = np.cross(s_, d); o0 = np.array(pos, float)
            b = len(v); v += [tuple(o0 + s_ * r), tuple(o0 - s_ * r * .5 + u * r), tuple(o0 - s_ * r * .5 - u * r), tuple(o0 + d * ln)]; gas += [.75, .75, .75, 0]
            f += [(b, b + 1, b + 3), (b + 1, b + 2, b + 3), (b + 2, b, b + 3)]
    me = bpy.data.meshes.new('FlashMesh'); me.from_pydata(v, [], f); me.materials.append(em); me.attributes.new('gas', 'FLOAT', 'POINT').data.foreach_set('value', gas)
    fo = bpy.data.objects.new('FlashMesh', me); on_bone(fo, rig, 'Gun', col); fo.location = np.array([0, tip, 0]) - PIVOT['Gun']; fo.visible_shadow = False
    # the baked walls cannot be lit any more, so their material is told about the flash
    glow = []
    for m in [m for m in bpy.data.materials if m.name.startswith('Baked')]:
        n = m.node_tree; N = n.nodes.new; lk = n.links.new
        em_ = n.nodes['Lit']; albedo = next(q for q in n.nodes if q.type == 'TEX_IMAGE' and 'albedo' in q.image.filepath)
        co, ln_, sq, ad, dv, sc_, mx, su = N('ShaderNodeTexCoord'), N('ShaderNodeVectorMath'), N('ShaderNodeMath'), N('ShaderNodeMath'), N('ShaderNodeMath'), N('ShaderNodeVectorMath'), N('ShaderNodeVectorMath'), N('ShaderNodeVectorMath')
        co.object = lo; ln_.operation = 'LENGTH'; lk(co.outputs['Object'], ln_.inputs[0])
        sq.operation = 'POWER'; sq.inputs[1].default_value = 2; lk(ln_.outputs['Value'], sq.inputs[0])
        ad.operation = 'ADD'; ad.inputs[1].default_value = .12; lk(sq.outputs[0], ad.inputs[0])
        va = N('ShaderNodeValue'); va.name = 'Flash'; dv.operation = 'DIVIDE'; lk(va.outputs[0], dv.inputs[0]); lk(ad.outputs[0], dv.inputs[1])
        sc_.operation = 'SCALE'; sc_.inputs[0].default_value = (1, .62, .28); lk(dv.outputs[0], sc_.inputs['Scale'])
        mx.operation = 'MULTIPLY'; lk(sc_.outputs[0], mx.inputs[0]); lk(albedo.outputs[0], mx.inputs[1])
        su.operation = 'ADD'; lk(em_.inputs[0].links[0].from_socket, su.inputs[0]); lk(mx.outputs[0], su.inputs[1]); lk(su.outputs[0], em_.inputs[0])
        glow.append(va.outputs[0]); va.outputs[0].default_value = 0; va.outputs[0].keyframe_insert('default_value', frame=0)
    lo.data.energy = 0; lo.data.keyframe_insert('energy', frame=0)
    fo.scale = (0, 0, 0); fo.keyframe_insert('scale', frame=0)
    for tm in times:
        k = int(round(tm * anim.FPS)); k += k % 2                # the 30 fps preview sees even frames
        for fr, e in ((k - 1, 0), (k, 14), (k + 1, 5), (k + 2, 0)):
            lo.data.energy = e * anim.FLASH; lo.data.keyframe_insert('energy', frame=fr)
            for q in glow:
                q.default_value = e * anim.FLASH * .025; q.keyframe_insert('default_value', frame=fr)
            fo.scale = (e / 14,) * 3; fo.keyframe_insert('scale', frame=fr)
    # brass
    br = plain('Brass', (.78, .50, .20), .24, 1, .15)
    S = anim.solve(reel)['Gun']
    prof = [(0, 4.6), (1.2, 4.75), (1.3, 4.2), (2.6, 4.2), (3, 4.75), (36, 4.5), (39, 3.15), (45, 3.15), (45, 2.8), (30, 2.8)]
    seg = 14
    vv = [(r * anim.CASE[0] * math.cos(6.2832 * j / seg) * .001, (y - 22) * anim.CASE[1] * .001, r * anim.CASE[0] * math.sin(6.2832 * j / seg) * .001) for y, r in prof for j in range(seg)]
    ff = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(len(prof) - 1) for j in range(seg)] + [tuple(range(seg))[::-1]]
    cm = bpy.data.meshes.new('Case'); cm.from_pydata(vv, [], ff); cm.materials.append(br); cm.polygons.foreach_set('use_smooth', [True] * len(ff))
    for q, tm in enumerate(times):
        k = int(round((tm + .040) * anim.FPS))
        y = math.radians(yaw[k]); Rz = np.array([[math.cos(y), -math.sin(y), 0], [math.sin(y), math.cos(y), 0], [0, 0, 1]])
        G = np.eye(4); G[:3, :3] = Rz; G[:3, 3] = P[k]; G = G @ S[k]
        p0, vel = (G @ np.array([*anim.PORT, 1]))[:3], G[:3, :3] @ np.array([2.3 + .3 * (q % 3), -.55 + .2 * (q % 2), 1.25 - .15 * (q % 3)])
        o = bpy.data.objects.new(f'Case{q}', cm); col.objects.link(o)
        o.rotation_mode = 'XYZ'
        o.scale = (0, 0, 0); o.keyframe_insert('scale', frame=k - 1); o.scale = (1, 1, 1); o.keyframe_insert('scale', frame=k)
        z, pos, dt = 0, p0.copy(), 1 / anim.FPS
        for i in range(60):
            o.location = pos; o.rotation_euler = (i * .55 + q, i * .23, math.pi / 2 + i * .41)
            o.keyframe_insert('location', frame=k + i); o.keyframe_insert('rotation_euler', frame=k + i)
            vel[2] -= 9.81 * dt; pos = pos + vel * dt
            if pos[0] > W / 2 - .01: vel[0] *= -.35; pos[0] = W / 2 - .01
            if pos[2] < .006: vel *= [.5, .5, -.35]; pos[2] = .006


def _rest(rig, name):
    """vertices of a gun part in gun space (undo the rest pose it was bound in)"""
    from mathutils import Matrix
    from rig import PIVOT
    M_ = (rig.data.bones['Gun'].matrix_local @ Matrix.Translation(tuple(-np.asarray(PIVOT['Gun'])))).inverted()
    me = bpy.data.objects[name].data.copy(); me.transform(M_)
    return me.vertices
