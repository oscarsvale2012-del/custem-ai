"""Procedural Cycles materials."""
import bpy, warnings
warnings.filterwarnings('ignore')
_C = {}


def srgb(r, g, b):
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
    return (f(r / 255), f(g / 255), f(b / 255), 1)


class N:
    """tiny node-tree builder"""

    def __init__(s, name):
        s.m = bpy.data.materials.new(name)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        s.t.nodes.clear()
        s.out = s.t.nodes.new('ShaderNodeOutputMaterial')
        s.k = 0

    def n(s, typ, props=None, **inp):
        nd = s.t.nodes.new('ShaderNode' + typ)
        s.k += 1
        nd.location = (-220 * s.k, 0)
        for k, v in (props or {}).items():
            setattr(nd, k, v)
        for k, v in inp.items():
            s.set(nd, k, v)
        return nd

    def set(s, nd, k, v):
        key = int(k[1:]) if k[0] == 'i' and k[1:].isdigit() else k.replace('_', ' ')
        sock = nd.inputs[key]
        if isinstance(v, bpy.types.Node):
            v = v.outputs[0]
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, sock)
        else:
            sock.default_value = v

    def math(s, op, a, b=0.0, c=None):
        nd = s.n('Math', {'operation': op}, i0=a, i1=b)
        if c is not None:
            s.set(nd, 'i2', c)
        return nd.outputs[0]

    def mix(s, f, a, b):
        nd = s.n('Mix', {'data_type': 'RGBA'})
        s.set(nd, 'i0', f)
        s.set(nd, 'i6', a)
        s.set(nd, 'i7', b)
        return nd.outputs[2]

    def ramp(s, f, stops):
        nd = s.n('ValToRGB', i0=f)
        e = nd.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for q, (p, c) in zip(e, stops):
            q.position = p
            q.color = c if len(c) == 4 else (*c, 1)
        return nd.outputs[0]

    def coord(s, kind='Object'):
        return s.n('TexCoord').outputs[kind]

    def noise(s, scale, detail=4, rough=.55, vec=None, dist=0.0):
        return s.n('TexNoise', None, Vector=vec if vec is not None else s.coord(), Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)

    def bump(s, h, strength=.2, dist=.001, normal=None):
        nd = s.n('Bump', None, Height=h, Strength=strength, Distance=dist)
        if normal is not None:
            s.set(nd, 'Normal', normal)
        return nd.outputs[0]

    def bsdf(s, **k):
        nd = s.n('BsdfPrincipled')
        for a, v in k.items():
            s.set(nd, a, v)
        return nd

    def done(s, sh, disp=None):
        s.t.links.new(sh.outputs[0] if isinstance(sh, bpy.types.Node) else sh, s.out.inputs[0])
        return s.m


def simple(name, col, rough=.5, metal=0.0, bump=None, **k):
    if name in _C:
        return _C[name]
    n = N(name)
    kw = dict(Base_Color=col if len(col) == 4 else (*col, 1), Roughness=rough, Metallic=metal, **k)
    if bump:
        kw['Normal'] = n.bump(n.noise(bump[0], 3), bump[1], bump[2] if len(bump) > 2 else .0005)
    _C[name] = n.done(n.bsdf(**kw))
    v = _C[name]
    v.diffuse_color = kw['Base_Color']
    return v


def paint():
    if 'paint' in _C:
        return _C['paint']
    n = N('Bayside Blue TV2')
    co = n.coord()
    v = n.n('TexVoronoi', {'feature': 'F1'}, Vector=co, Scale=1500.0)
    fl = n.n('VectorMath', {'operation': 'SUBTRACT'}, i0=v.outputs['Color'], i1=(.5, .5, .5))
    fl = n.n('VectorMath', {'operation': 'SCALE'}, i0=fl.outputs[0], Scale=.16)
    geo = n.n('NewGeometry')
    nn = n.n('VectorMath', {'operation': 'ADD'}, i0=geo.outputs['Normal'], i1=fl.outputs[0])
    nn = n.n('VectorMath', {'operation': 'NORMALIZE'}, i0=nn.outputs[0])
    lw = n.n('LayerWeight', None, Blend=.45)
    col = n.mix(lw.outputs['Facing'], (.0005, .062, .60, 1), (.0004, .020, .30, 1))
    b = n.bsdf(Base_Color=col, Metallic=.70, Roughness=.42, Normal=nn.outputs[0], Coat_Weight=1.0, Coat_Roughness=.008, Coat_IOR=1.50, Coat_Normal=geo.outputs['Normal'])
    _C['paint'] = n.done(b)
    _C['paint'].diffuse_color = (.0, .1, .7, 1)
    return _C['paint']


def glass(name='glass', tint=(.62, .70, .68, 1), rough=0.0, boost=1.0):
    """thin automotive glass: clean straight-through view plus Fresnel reflection"""
    if name in _C:
        return _C[name]
    n = N(name)
    # Schlick on |cos|: the same from inside and outside (the Fresnel node would mirror from inside a single sheet)
    lw = n.n('LayerWeight', None, Blend=.5)
    f = n.math('ADD', .075 * boost, n.math('MULTIPLY', .90 * boost, n.math('POWER', lw.outputs['Facing'], 4.6)))
    f = n.math('MINIMUM', f, 1.0)
    t = n.n('BsdfTransparent', None, Color=tint)
    g = n.n('BsdfAnisotropic', None, Color=(1, 1, 1, 1), Roughness=rough)
    _C[name] = n.done(n.n('MixShader', None, i0=f, i1=t, i2=g))
    _C[name].diffuse_color = (.1, .12, .13, .4)
    return _C[name]


def emit(name, col, strength):
    if name in _C:
        return _C[name]
    n = N(name)
    _C[name] = n.done(n.n('Emission', None, Color=(*col[:3], 1), Strength=strength))
    return _C[name]


def carbon(name='carbon', scale=420.0, coat=1.0):
    if name in _C:
        return _C[name]
    n = N(name)
    sep = n.n('SeparateXYZ', None, i0=n.coord())
    x = n.math('MULTIPLY', n.math('ADD', sep.outputs[0], n.math('MULTIPLY', sep.outputs[2], .6)), scale)
    y = n.math('MULTIPLY', n.math('ADD', sep.outputs[1], n.math('MULTIPLY', sep.outputs[2], .6)), scale)
    fx, fy = n.math('FLOOR', x), n.math('FLOOR', y)
    m = n.math('PINGPONG', n.math('ADD', fx, fy), 2.0)
    tw = n.math('GREATER_THAN', n.math('FLOORED_MODULO', n.math('ADD', fx, fy), 4.0), 1.5)
    # cylinder-like height of each tow
    hx = n.math('SINE', n.math('MULTIPLY', n.math('FRACT', x), 3.14159))
    hy = n.math('SINE', n.math('MULTIPLY', n.math('FRACT', y), 3.14159))
    h = n.n('Mix', None, i0=tw, i2=hx, i3=hy).outputs[0]
    col = n.mix(tw, (.012, .012, .013, 1), (.055, .056, .060, 1))
    col = n.mix(n.math('MULTIPLY', h, .5), (.004, .004, .004, 1), col)
    b = n.bsdf(Base_Color=col, Roughness=.36, Metallic=.35, Normal=n.bump(h, .5, .0006), Coat_Weight=coat, Coat_Roughness=.03, Coat_Normal=n.n('NewGeometry').outputs['Normal'])
    _C[name] = n.done(b)
    _C[name].diffuse_color = (.03, .03, .03, 1)
    return _C[name]


def leather(name='leather', col=(.016, .016, .0185, 1), rough=.38, scale=900.0):
    if name in _C:
        return _C[name]
    n = N(name)
    v = n.n('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, Vector=n.coord(), Scale=scale * .55)
    big = n.noise(14.0, 3)
    cr = n.ramp(v.outputs[0], [(0, (0, 0, 0)), (.12, (1, 1, 1))])
    nb = n.bump(cr, .28, .0004)
    nb = n.bump(big, .25, .004, nb)
    r = n.math('ADD', rough - .06, n.math('MULTIPLY', n.noise(40.0).outputs[0], .14))
    _C[name] = n.done(n.bsdf(Base_Color=col, Roughness=r, Normal=nb, Specular_IOR_Level=.5))
    _C[name].diffuse_color = col
    return _C[name]


def fabric(name, col, scale=2500.0, sheen=.6, rough=.95, strength=.7, dist=.0015):
    if name in _C:
        return _C[name]
    n = N(name)
    ns = n.noise(scale, 2)
    c = n.mix(n.noise(60.0, 5).outputs[0], tuple(x * .6 for x in col[:3]) + (1,), tuple(x * 1.4 for x in col[:3]) + (1,))
    _C[name] = n.done(n.bsdf(Base_Color=c, Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=.4, Specular_IOR_Level=.12, Normal=n.bump(ns, strength, dist)))
    return _C[name]


def plastic(name='dash_plastic', col=(.021, .0215, .023, 1), rough=.50, scale=1400.0, strength=.22):
    if name in _C:
        return _C[name]
    n = N(name)
    v = n.noise(scale, 2)
    _C[name] = n.done(n.bsdf(Base_Color=col, Roughness=rough, Normal=n.bump(v, strength, .0004)))
    _C[name].diffuse_color = col
    return _C[name]


def image_mat(name, path, emission=0.0, rough=.35, alpha=False, uvmap=True, coat=0.0, metal=0.0):
    if name in _C:
        return _C[name]
    n = N(name)
    im = bpy.data.images.load(path)
    im.pack()
    tx = n.n('TexImage', None, Vector=n.coord('UV'))
    tx.image = im
    k = dict(Base_Color=tx.outputs[0], Roughness=rough, Coat_Weight=coat, Metallic=metal)
    if emission:
        k.update(Emission_Color=tx.outputs[0], Emission_Strength=emission)
    b = n.bsdf(**k)
    if alpha:
        t = n.n('BsdfTransparent')
        n.done(n.n('MixShader', None, i0=tx.outputs[1], i1=t, i2=b))
    else:
        n.done(b)
    _C[name] = n.m
    return n.m


def dirt(n, col, amt=.8, dist=.045, dust=(.045, .037, .028, 1)):
    """dust and grease that settles in the corners (ambient occlusion x noise)"""
    ao = n.n('AmbientOcclusion', {'samples': 3}, Distance=dist)
    ns = n.noise(16.0, 7, .7).outputs[0]
    occ = n.math('SUBTRACT', 1.0, ao.outputs['AO'])
    f = n.math('ADD', n.math('MULTIPLY', occ, n.math('ADD', ns, .45)), n.math('MULTIPLY', n.math('POWER', ns, 4.0), .55))
    f = n.math('MINIMUM', n.math('MULTIPLY', f, amt), .92)
    return n.mix(f, col, dust), f


def used(name, col, rough, metal=0.0, bump=None, amt=.8, dust=(.045, .037, .028, 1), **k):
    """engine-bay finish: base colour plus settled dirt that also dulls the shine"""
    if name in _C:
        return _C[name]
    n = N(name)
    c, f = dirt(n, (*col, 1), amt, dust=dust)
    kw = dict(Base_Color=c, Metallic=n.math('MULTIPLY', metal, n.math('SUBTRACT', 1.0, f)) if metal else 0.0,
              Roughness=n.math('ADD', rough, n.math('MULTIPLY', f, .45)), **k)
    if bump:
        kw['Normal'] = n.bump(n.noise(bump[0], 3), bump[1], bump[2] if len(bump) > 2 else .0005)
    _C[name] = n.done(n.bsdf(**kw))
    _C[name].diffuse_color = (*col, 1)
    return _C[name]


def disc():
    if 'disc' in _C:
        return _C['disc']
    n = N('brake disc')
    co = n.coord()
    sp = n.n('SeparateXYZ', None, i0=co)
    r = n.math('SQRT', n.math('ADD', n.math('POWER', sp.outputs[0], 2.0), n.math('POWER', sp.outputs[2], 2.0)))
    comb = n.n('CombineXYZ', None, i0=n.math('MULTIPLY', r, 900.0))
    ring = n.noise(1.0, 3, vec=comb.outputs[0])
    _C['disc'] = n.done(n.bsdf(Base_Color=(.30, .29, .28, 1), Metallic=1.0, Roughness=n.math('ADD', .24, n.math('MULTIPLY', ring.outputs[0], .2)), Normal=n.bump(ring, .15, .0003)))
    return _C['disc']


def wheel_metal():
    if 'wheel' in _C:
        return _C['wheel']
    n = N('Volk forged gunmetal')
    v = n.noise(1800.0, 2)
    _C['wheel'] = n.done(n.bsdf(Base_Color=(.235, .228, .222, 1), Metallic=1.0, Roughness=.27, Normal=n.bump(v, .05, .0002), Coat_Weight=.6, Coat_Roughness=.05))
    _C['wheel'].diffuse_color = (.2, .2, .2, 1)
    return _C['wheel']


def brushed(name='brushed_alu', col=(.72, .73, .74, 1), rough=.24, axis=0):
    if name in _C:
        return _C[name]
    n = N(name)
    mp = n.n('Mapping', None, Vector=n.coord())
    sc = [1200.0, 1200.0, 1200.0]
    sc[axis] = 14.0
    mp.inputs['Scale'].default_value = sc
    ns = n.noise(1.0, 3, vec=mp.outputs[0])
    _C[name] = n.done(n.bsdf(Base_Color=col, Metallic=1.0, Roughness=n.math('ADD', rough - .06, n.math('MULTIPLY', ns.outputs[0], .16)), Normal=n.bump(ns, .08, .0002)))
    _C[name].diffuse_color = col
    return _C[name]


def concrete_floor():
    if 'floor' in _C:
        return _C['floor']
    n = N('polished concrete floor')
    co = n.coord()
    a = n.noise(.55, 8, .62, co)
    b = n.noise(5.0, 10, .7, co)
    c = n.noise(90.0, 3, .6, co)
    mix = n.math('ADD', n.math('MULTIPLY', a.outputs[0], .6), n.math('MULTIPLY', b.outputs[0], .4))
    col = n.ramp(mix, [(.30, (.16, .155, .155)), (.48, (.30, .292, .298)), (.70, (.47, .462, .475))])
    col = n.mix(n.math('MULTIPLY', c.outputs[0], .25), col, (.10, .098, .095, 1))
    # hairline cracks
    dv = n.n('VectorMath', {'operation': 'ADD'}, i0=co, i1=n.n('VectorMath', {'operation': 'SCALE'}, i0=n.noise(1.6, 6, vec=co).outputs[1], Scale=.55).outputs[0])
    v = n.n('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, Vector=dv.outputs[0], Scale=.32)
    ck = n.ramp(v.outputs[0], [(0, (1, 1, 1)), (.0022, (0, 0, 0))])
    msk = n.ramp(n.noise(.8, 2, vec=co).outputs[0], [(.5, (0, 0, 0)), (.62, (1, 1, 1))])
    ck = n.math('MULTIPLY', n.math('MULTIPLY', ck, msk), .55)
    col = n.mix(ck, col, (.03, .03, .03, 1))
    r = n.ramp(n.math('ADD', n.math('MULTIPLY', b.outputs[0], .5), n.math('MULTIPLY', a.outputs[0], .5)), [(.35, (.10, .10, .10)), (.65, (.30, .30, .30))])
    bp = n.bump(b, .05, .004)
    bp = n.bump(c, .035, .0008, bp)
    _C['floor'] = n.done(n.bsdf(Base_Color=col, Roughness=r, Normal=bp, Specular_IOR_Level=.55, Coat_Weight=.25, Coat_Roughness=.10))
    return _C['floor']


def concrete_wall():
    if 'wall' in _C:
        return _C['wall']
    n = N('aged board-marked concrete')
    co = n.coord()

    def noise(sx, sz, sc, det, ro, d=0.0):
        mp = n.n('Mapping', None, Vector=co)
        mp.inputs['Scale'].default_value = (sx, sx, sz)
        return n.noise(sc, det, ro, mp.outputs[0], d).outputs[0]
    patch = noise(1, .8, .62, 5, .55, .6)          # big damp patches
    mott = noise(1, 1, 3.4, 12, .74, .3)           # mottling
    board = noise(.5, 9, 2.2, 10, .74)             # horizontal board marks
    run = noise(4.5, .5, 1.0, 9, .7)               # rain runs
    f = n.math('ADD', n.math('ADD', n.math('MULTIPLY', patch, .42), n.math('MULTIPLY', mott, .26)), n.math('ADD', n.math('MULTIPLY', board, .17), n.math('MULTIPLY', run, .15)))
    col = n.ramp(f, [(.38, (.016, .013, .0095)), (.465, (.060, .051, .040)), (.53, (.160, .143, .118)), (.62, (.40, .375, .325))])
    v = n.n('TexVoronoi', {'feature': 'F1'}, Vector=co, Scale=22.0)
    sz = n.n('SeparateColor', None, i0=v.outputs['Color'])
    pit = n.math('LESS_THAN', v.outputs['Distance'], n.math('MULTIPLY', n.math('POWER', sz.outputs[0], 4.0), .20))
    v2 = n.n('TexVoronoi', {'feature': 'F1'}, Vector=co, Scale=60.0)
    s2 = n.n('SeparateColor', None, i0=v2.outputs['Color'])
    pit2 = n.math('LESS_THAN', v2.outputs['Distance'], n.math('MULTIPLY', n.math('POWER', s2.outputs[1], 3.0), .22))
    pits = n.math('MAXIMUM', pit, n.math('MULTIPLY', pit2, .7))
    col = n.mix(n.math('MULTIPLY', pits, .8), col, (.010, .008, .006, 1))
    fine = noise(1, 1, 45.0, 8, .72)
    h = n.math('SUBTRACT', n.math('ADD', n.math('MULTIPLY', board, .6), n.math('MULTIPLY', fine, .30)), n.math('MULTIPLY', pits, .5))
    _C['wall'] = n.done(n.bsdf(Base_Color=col, Roughness=.74, Normal=n.bump(h, .6, .02)))
    return _C['wall']


def tyre():
    if 'tyre' in _C:
        return _C['tyre']
    n = N('tyre rubber')
    d = n.noise(26.0, 7, .65)
    f = n.noise(900.0, 2)
    col = n.mix(d.outputs[0], (.0055, .0055, .0058, 1), (.015, .0145, .014, 1))
    _C['tyre'] = n.done(n.bsdf(Base_Color=col, Roughness=.58, Normal=n.bump(f, .15, .0004), Specular_IOR_Level=.4))
    _C['tyre'].diffuse_color = (.02, .02, .02, 1)
    return _C['tyre']


def crackle_red():
    """RB26 cam covers: deep gloss red over a fine casting texture"""
    if 'camred' in _C:
        return _C['camred']
    n = N('RB26 red cam cover')
    a = n.noise(420.0, 4)
    _C['camred'] = n.done(n.bsdf(Base_Color=(.27, .0025, .005, 1), Metallic=.45, Roughness=.32, Normal=n.bump(a, .05, .0006), Coat_Weight=1.0, Coat_Roughness=.05))
    _C['camred'].diffuse_color = (.5, .01, .01, 1)
    return _C['camred']


class Lib:
    def __getattr__(s, k):
        B = (.010, .010, .011)
        table = dict(
            paint=paint, tyre=tyre, wheel=wheel_metal, disc=disc, carbon=carbon, floor=concrete_floor, wall=concrete_wall,
            camred=crackle_red, leather=leather, dash=plastic, alu=brushed, glass=glass,
            seat_center=lambda: fabric('alcantara', (.010, .010, .013, 1), 3200, .35),
            grey_cloth=lambda: fabric('door cloth', (.055, .058, .064, 1), 2200, .3),
            carpet=lambda: fabric('carpet', (.0070, .0070, .0082, 1), 900, .10, 1.0, 1.0, .004),
            headliner=lambda: fabric('headliner', (.16, .16, .155, 1), 1600, .2),
            chrome=lambda: simple('chrome', (.86, .87, .88), .045, 1.0),
            steel=lambda: simple('steel', (.52, .52, .53), .28, 1.0, bump=(300, .08)),
            cast=lambda: used('cast alloy', (.46, .46, .47), .42, .9, bump=(700, .5, .0008), amt=.9),
            iron=lambda: simple('cast iron', (.10, .085, .075), .62, .8, bump=(500, .5, .0008)),
            zinc=lambda: simple('zinc gold plating', (.76, .50, .15), .30, 1.0, bump=(300, .08)),
            blackgloss=lambda: simple('black gloss', (.004, .004, .0045), .10, Coat_Weight=1.0, Coat_Roughness=.02),
            blacksatin=lambda: simple('black satin', B, .38),
            blackplastic=lambda: simple('black plastic', (.014, .014, .015), .48, bump=(900, .2, .0004)),
            moulded=lambda: used('moulded airbox plastic', (.017, .017, .018), .34, bump=(1200, .25, .0004), amt=.6, dust=(.050, .045, .038, 1)),
            rubber=lambda: simple('rubber', (.009, .009, .0095), .62, bump=(700, .12)),
            hose=lambda: used('hose', (.011, .011, .012), .36, bump=(500, .10), amt=.55, dust=(.040, .036, .031, 1)),
            foam=lambda: simple('foam seal', (.055, .055, .058), .95, bump=(900, 1.0, .002)),
            ductpaint=lambda: simple('Bayside Blue solid', (.0006, .050, .46), .38, .45, Coat_Weight=1.0, Coat_Roughness=.03),
            baypaint=lambda: used('engine bay blue', (.0012, .070, .56), .26, .25, bump=(260, .06, .0008), amt=1.0, dust=(.012, .016, .030, 1), Coat_Weight=.5, Coat_Roughness=.10),
            radalu=lambda: used('radiator aluminium', (.72, .73, .74), .32, .55, bump=(300, .10), amt=.7),
            dark=lambda: simple('void', (.0025, .0025, .003), .9),
            under=lambda: simple('underbody', (.006, .006, .006), .85),
            caliper=lambda: simple('Brembo red', (.62, .006, .008), .28, Coat_Weight=1.0, Coat_Roughness=.05),
            badge_red=lambda: simple('badge red', (.60, .004, .012), .22, Coat_Weight=1.0),
            badge_blue=lambda: simple('badge blue', (.01, .05, .35), .2, Coat_Weight=1.0),
            white=lambda: simple('white', (.80, .80, .80), .4),
            sticker=lambda: simple('sticker white', (.75, .76, .78), .5),
            tank=lambda: simple('white reservoir plastic', (.74, .76, .70), .42, Subsurface_Weight=.35, Subsurface_Scale=.02),
            yellow=lambda: simple('yellow cap', (.80, .56, .01), .38),
            bluehose=lambda: simple('light blue silicone hose', (.16, .47, .66), .34, Subsurface_Weight=.2, Subsurface_Scale=.01),
            lens=lambda: glass('clear lens', (.93, .95, .96, 1)),
            tint=lambda: glass('rear tint', (.20, .22, .23, 1), 0.0, 1.0),
            sideglass=lambda: glass('side glass', (.60, .65, .63, 1)),
            screen=lambda: glass('windscreen glass', (.84, .90, .87, 1)),
            redlens=lambda: glass('red lens', (.70, .012, .010, 1), .02, .8),
            amberlens=lambda: glass('amber lens', (.95, .32, .02, 1), .02, .8),
            reflector=lambda: simple('reflector', (.88, .89, .90), .08, 1.0),
            bezel=lambda: simple('headlamp bezel', (.085, .088, .095), .20, .75, Coat_Weight=.6),
            ic=lambda: simple('intercooler alloy', (.84, .85, .86), .38, .30, bump=(220, .12)),
            mesh=lambda: simple('mesh black', (.010, .010, .011), .35, .3),
            frit=lambda: simple('glass frit', (.004, .004, .005), .16, Coat_Weight=1.0),
            stitch=lambda: simple('stitching', (.010, .018, .055), .7),
            gold=lambda: simple('gold text', (.72, .46, .10), .3, 1.0),
        )
        if k not in table:
            raise AttributeError(k)
        m = table[k]()
        s.__dict__[k] = m
        return m


M = Lib()
