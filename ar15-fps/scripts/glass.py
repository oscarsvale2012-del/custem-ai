"""Coated lens with a true reflex dot: the dot is drawn from the viewing angle against the sight axis,
so it stays on the aim point when the eye moves and disappears when the eye leaves the axis, like the real thing."""
import bpy, math


def material(dot_moa=5.0, power=9.0, name='AR15_Glass'):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    L = t.links.new

    def mt(op, a, b=None, clamp=False):
        x = _n(t, 'Math', dict(operation=op, use_clamp=clamp))
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                L(v, x.inputs[i])
            else:
                x.inputs[i].default_value = v
        return x.outputs[0]
    geo = _n(t, 'NewGeometry')
    # viewing ray in the gun's own space (the aiming line is the object's +Y axis)
    # the three axes of the gun in world space, kept up to date by drivers that read an empty riding on the Gun bone
    ax_ = [_n(t, 'CombineXYZ') for _ in range(3)]
    for i, q in enumerate(ax_):
        q.name = 'Axis' + 'XYZ'[i]
        for j in range(3):
            q.inputs[j].default_value = float(i == j)
    s = _n(t, 'CombineXYZ')
    for i, q in enumerate(ax_):
        d = _n(t, 'VectorMath', dict(operation='DOT_PRODUCT'))
        L(geo.outputs['Incoming'], d.inputs[0])
        L(q.outputs[0], d.inputs[1])
        L(d.outputs['Value'], s.inputs[i])
    s2 = _n(t, 'SeparateXYZ')
    L(s.outputs[0], s2.inputs[0])
    s = s2
    ax, az = mt('DIVIDE', s.outputs[0], s.outputs[1]), mt('DIVIDE', s.outputs[2], s.outputs[1])
    r = mt('SQRT', mt('ADD', mt('MULTIPLY', ax, ax), mt('MULTIPLY', az, az)))
    r = mt('ADD', r, mt('MULTIPLY', mt('GREATER_THAN', s.outputs[1], 0.0), 9.0))          # only from behind the sight
    R = math.radians(dot_moa / 60) / 2 * 2.2                                               # slightly bloomed, as the eye and a camera see it
    core = _n(t, 'MapRange', dict(clamp=True, interpolation_type='SMOOTHSTEP'))
    L(r, core.inputs[0])
    for i, v in enumerate((R * .75, R * 1.15, 1, 0)):
        core.inputs[i + 1].default_value = v
    halo = _n(t, 'MapRange', dict(clamp=True, interpolation_type='SMOOTHERSTEP'))
    L(r, halo.inputs[0])
    for i, v in enumerate((R * .9, R * 5.5, .018, 0)):
        halo.inputs[i + 1].default_value = v
    dot = _n(t, 'Emission')
    dot.inputs[0].default_value = (1, .004, .003, 1)
    L(mt('MULTIPLY', mt('ADD', core.outputs[0], halo.outputs[0]), power), dot.inputs[1])
    # coating: a little warm-green in transmission, violet-blue in reflection, stronger at grazing angles
    fr = _n(t, 'LayerWeight')
    fr.inputs[0].default_value = .35
    tr = _n(t, 'BsdfTransparent')
    tc = _n(t, 'Mix', dict(data_type='RGBA'))
    L(fr.outputs['Facing'], tc.inputs[0])
    tc.inputs[6].default_value, tc.inputs[7].default_value = (.80, .93, .86, 1), (.86, .84, .55, 1)
    L(tc.outputs[2], tr.inputs[0])
    gl = _n(t, 'BsdfAnisotropic')
    gl.inputs['Roughness'].default_value = .015
    gc = _n(t, 'Mix', dict(data_type='RGBA'))
    L(fr.outputs['Facing'], gc.inputs[0])
    gc.inputs[6].default_value, gc.inputs[7].default_value = (.42, .30, 1, 1), (.95, .85, .55, 1)
    L(gc.outputs[2], gl.inputs[0])
    # smears and dust that catch the light
    tcord = _n(t, 'TexCoord')
    ns = _n(t, 'TexNoise')
    ns.inputs['Scale'].default_value, ns.inputs['Detail'].default_value = 140, 6
    L(tcord.outputs['Object'], ns.inputs['Vector'])
    df = _n(t, 'BsdfDiffuse')
    df.inputs[0].default_value = (.55, .56, .6, 1)
    sm = _n(t, 'MapRange', dict(clamp=True))
    L(ns.outputs[0], sm.inputs[0])
    for i, v in enumerate((.48, .80, .004, .055)):
        sm.inputs[i + 1].default_value = v
    f = _n(t, 'MapRange', dict(clamp=True))
    L(fr.outputs['Facing'], f.inputs[0])
    for i, v in enumerate((0, 1, .075, .62)):
        f.inputs[i + 1].default_value = v
    m1, m2, ad, out = _n(t, 'MixShader'), _n(t, 'MixShader'), _n(t, 'AddShader'), _n(t, 'OutputMaterial')
    L(f.outputs[0], m1.inputs[0]); L(tr.outputs[0], m1.inputs[1]); L(gl.outputs[0], m1.inputs[2])
    L(sm.outputs[0], m2.inputs[0]); L(m1.outputs[0], m2.inputs[1]); L(df.outputs[0], m2.inputs[2])
    L(m2.outputs[0], ad.inputs[0]); L(dot.outputs[0], ad.inputs[1]); L(ad.outputs[0], out.inputs[0])
    return m


def anchor(rig, name='AR15_Glass'):
    """an empty on the Gun bone; its world rotation feeds the aiming axes of the lens material"""
    from mathutils import Matrix
    e = bpy.data.objects.new('SightAxis', None)
    e.empty_display_size = .03
    e.empty_display_type = 'ARROWS'
    bpy.context.scene.collection.objects.link(e)
    e.parent, e.parent_type, e.parent_bone = rig, 'BONE', 'Gun'
    e.matrix_parent_inverse = Matrix.Translation((0, -rig.data.bones['Gun'].length, 0))
    t = bpy.data.materials[name].node_tree
    for i, a in enumerate('XYZ'):
        for j in range(3):
            d = t.nodes['Axis' + a].inputs[j].driver_add('default_value').driver
            for q in 'xyz':
                v = d.variables.new()
                v.name, v.type = q, 'TRANSFORMS'
                v.targets[0].id = e
                v.targets[0].transform_type = 'ROT_' + q.upper()
                v.targets[0].rotation_mode = 'XYZ'
                v.targets[0].transform_space = 'WORLD_SPACE'
            # columns of Rz * Ry * Rx (Blender's XYZ order)
            d.expression = [['cos(z)*cos(y)', 'sin(z)*cos(y)', '-sin(y)'],
                            ['cos(z)*sin(y)*sin(x)-sin(z)*cos(x)', 'sin(z)*sin(y)*sin(x)+cos(z)*cos(x)', 'cos(y)*sin(x)'],
                            ['cos(z)*sin(y)*cos(x)+sin(z)*sin(x)', 'sin(z)*sin(y)*cos(x)-cos(z)*sin(x)', 'cos(y)*cos(x)']][i][j]
    return e


def _n(t, k, a=None):
    x = t.nodes.new('ShaderNode' + k)
    for q, v in (a or {}).items():
        setattr(x, q, v)
    return x
