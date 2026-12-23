"""Procedural surfaces. Every material exposes base colour, roughness, metalness and normal so it can be baked."""
import bpy, math, os, importlib
SRC = importlib.import_module(os.environ.get('GUN', 'rifle'))
decals = importlib.import_module(getattr(SRC, 'DECALS', 'decals'))

MM = 1000.0


class N:
    def __init__(s, m):
        m.use_nodes = True
        s.m, s.t = m, m.node_tree
        s.t.nodes.clear()

    def n(s, k, **a):
        x = s.t.nodes.new('ShaderNode' + k)
        for q, v in a.items():
            setattr(x, q, v)
        return x

    def link(s, a, b):
        s.t.links.new(a, b)

    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.link(v, sock)
        elif v is not None:
            sock.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and sock.type == 'RGBA' else v

    def math(s, op, a, b=None, c=None, clamp=False):
        x = s.n('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                s.put(x.inputs[i], v)
        return x.outputs[0]

    def vec(s, op, a, b=None, scale=None):
        x = s.n('VectorMath', operation=op)
        s.put(x.inputs[0], a)
        if b is not None:
            s.put(x.inputs[1], b)
        if scale is not None:
            x.inputs['Scale'].default_value = scale
        return x.outputs['Value'] if op in ('DOT_PRODUCT', 'LENGTH') else x.outputs[0]

    def mix(s, f, a, b, mode='MIX'):
        x = s.n('Mix', data_type='RGBA', blend_type=mode, clamp_factor=True)
        s.put(x.inputs[0], f); s.put(x.inputs[6], a); s.put(x.inputs[7], b)
        return x.outputs[2]

    def mixf(s, f, a, b):
        x = s.n('Mix', data_type='FLOAT')
        s.put(x.inputs[0], f); s.put(x.inputs[2], a); s.put(x.inputs[3], b)
        return x.outputs[0]

    def ramp(s, v, lo, hi, a=0.0, b=1.0):
        x = s.n('MapRange', clamp=True, interpolation_type='SMOOTHSTEP')
        s.put(x.inputs[0], v)
        for i, q in enumerate((lo, hi, a, b)):
            s.put(x.inputs[i + 1], q)
        return x.outputs[0]

    def noise(s, vec, scale, detail=3, rough=.55, stretch=None):
        if stretch:
            vec = s.vec('MULTIPLY', vec, stretch)
        x = s.n('TexNoise')
        s.link(vec, x.inputs['Vector'])
        x.inputs['Scale'].default_value, x.inputs['Detail'].default_value, x.inputs['Roughness'].default_value = scale, detail, rough
        return x.outputs[0]


DEC = {}
SURF = dict(
    #            base colour          rough metal  worn metal colour      wear  grain(mm,depth) dust
    anod=((.0330, .0338, .0368), .43, .45, (.46, .46, .47), .95, (.16, .010), .5),          # hard anodised: a dark grey, never black
    anod_low=((.0400, .0402, .0420), .47, .40, (.46, .46, .47), .90, (.18, .014), .6),      # the lower comes from another batch, a little lighter
    anod_hg=((.0270, .0278, .0310), .39, .50, (.46, .46, .47), .95, (.16, .010), .5),
    anod_sight=((.0235, .0235, .0245), .50, .30, (.38, .38, .39), .75, (.20, .016), .55),
    phos=((.056, .054, .052), .38, .85, (.40, .39, .38), 1.0, (.12, .008), .4),
    chrome=((.33, .33, .335), .27, 1.0, (.55, .55, .55), .5, (.10, .003), .9),
    cerakote=((.118, .116, .110), .49, .35, (.38, .38, .38), .90, (.15, .014), .5),
    poly=((.0265, .0262, .0258), .58, 0.0, (.085, .084, .082), .65, (.42, .035), .8),
    rubber=((.0170, .0168, .0165), .76, 0.0, (.050, .049, .047), .4, (.6, .03), 1.0),
    mag=((.0350, .0355, .0375), .40, .50, (.44, .44, .45), 1.0, (.14, .008), .6),
    follower=((.36, .13, .02), .5, 0.0, (.4, .2, .05), .2, (.3, .01), .3),
    emitter=((.30, .010, .008), .14, 0.0, (.3, .02, .02), .1, (.3, .001), .2),
    brass=((.60, .38, .13), .27, 1.0, (.75, .52, .22), .4, (.1, .002), .3),
    steel=((.345, .340, .330), .34, 1.0, (.60, .60, .59), .85, (.10, .003), .35),            # brushed stainless
    steel_frame=((.235, .232, .226), .45, 1.0, (.56, .56, .55), .90, (.13, .013), .60),    # bead-blasted, duller and darker than the slide
    blk=((.0300, .0300, .0320), .38, .60, (.36, .36, .36), .35, (.12, .006), .45),
    hogue=((.0200, .0198, .0195), .68, 0.0, (.060, .059, .057), .40, (.45, .016), .9),
    demag=((.0360, .0360, .0380), .35, .75, (.46, .46, .46), 1.0, (.12, .006), .45),
    copper=((.58, .24, .11), .30, 1.0, (.7, .34, .18), .4, (.1, .002), .3),
)
ALIAS = dict(anod_icons='anod_sight', anod_dial='anod_sight', poly_grip='poly', poly_fore='poly')


def surface(name):
    m = bpy.data.materials.new(name)
    k = N(m)
    base, ro, me, worn, wear, (gs, gd), dust = SURF[ALIAS.get(name, name)]
    geo = k.n('NewGeometry')
    P = k.vec('SCALE', geo.outputs['Position'], scale=MM)                          # millimetres
    if name == 'poly_fore':
        r = k.n('VectorRotate', rotation_type='X_AXIS')
        rifle = SRC
        k.link(P, r.inputs['Vector'])
        r.inputs['Center'].default_value = rifle.FG
        r.inputs['Angle'].default_value = -math.radians(rifle.FORE_TILT)
        PL = k.vec('SUBTRACT', r.outputs[0], rifle.FG)
    else:
        PL = P
    # decals -> paint, cut, raised
    paint = cut = raised = None
    acc = lambda a, b: b if a is None else k.math('MAXIMUM', a, b)
    sep = k.n('SeparateXYZ'); k.link(PL, sep.inputs[0])
    X, Y, Z = sep.outputs
    nr = k.n('SeparateXYZ'); k.link(geo.outputs['True Normal'], nr.inputs[0])
    for d, u, v, face in {
        'anod_low': (('lowerR', Y, Z, ('X', 1)), ('lowerL', Y, Z, ('X', -1))),
        'anod': (('rails', X, Y, ('Z', 1)),), 'anod_hg': (('rails', X, Y, ('Z', 1)),),
        'anod_sight': (('sightR', Y, Z, ('X', 1)), ('sightL', Y, Z, ('X', -1))),
        'anod_icons': (('icons', X, k.math('SUBTRACT', Z, 28.5), ('Y', -1)),),
        'anod_dial': (('dial', k.math('MULTIPLY', k.math('ARCTAN2', X, k.math('SUBTRACT', -64.4, Y)), 14.4), Z, None),),
        'cerakote': (('supp', k.math('MULTIPLY', k.math('ARCTAN2', X, Z), 19.8), Y, None),),
        'poly_fore': (('foreR', Y, Z, ('X', 1, .12)), ('foreL', Y, Z, ('X', -1, .12))),
        'poly': (('clampR', Y, Z, ('X', 1)), ('clampL', Y, Z, ('X', -1))),
        'poly_grip': (('pgripR', Y, Z, ('X', 1, .02)), ('pgripL', Y, Z, ('X', -1, .02))),
        'steel': (('deslideR', Y, Z, ('X', 1)), ('deslideL', Y, Z, ('X', -1))),
        'steel_frame': (('deframeR', Y, Z, ('X', 1)), ('deframeL', Y, Z, ('X', -1))),
        'hogue': (('degripR', Y, Z, ('X', 1, .10)), ('degripL', Y, Z, ('X', -1, .10))),
        'demag': (('demagR', Y, Z, ('X', 1)), ('demagL', Y, Z, ('X', -1))),
        'mag': (('magR', Y, Z, ('X', 1)), ('magL', Y, Z, ('X', -1))),
    }.get(name, ()):
        u0, u1, v0, v1 = DEC[d]
        c = k.n('CombineXYZ')
        k.link(k.math('DIVIDE', k.math('SUBTRACT', u, u0), u1 - u0), c.inputs[0])
        k.link(k.math('DIVIDE', k.math('SUBTRACT', v, v0), v1 - v0), c.inputs[1])
        im = k.n('TexImage', extension='CLIP', interpolation='Cubic')
        im.image = bpy.data.images.load(f'{DECDIR}/{d}.png', check_existing=True)
        im.image.colorspace_settings.name = 'Non-Color'
        k.link(c.outputs[0], im.inputs[0])
        s3 = k.n('SeparateColor'); k.link(im.outputs[0], s3.inputs[0])
        o = list(s3.outputs)
        if face:
            f = k.ramp(k.math('MULTIPLY', nr.outputs[face[0]], face[1]), *((face[2], face[2] + .15) if len(face) > 2 else (.6, .75)))
            o = [k.math('MULTIPLY', q, f) for q in o]
        paint, cut, raised = acc(paint, o[0]), acc(cut, o[1]), acc(raised, o[2])
    # edges: rounded normal against the flat one
    bv = k.n('Bevel', samples=6); bv.inputs['Radius'].default_value = .00042
    edge = k.math('SUBTRACT', 1.0, k.vec('DOT_PRODUCT', bv.outputs[0], geo.outputs['Normal']))
    ao1 = k.n('AmbientOcclusion', samples=6, only_local=False); ao1.inputs['Distance'].default_value = .0016
    ao2 = k.n('AmbientOcclusion', samples=8, only_local=False); ao2.inputs['Distance'].default_value = .011
    convex = k.ramp(ao1.outputs['AO'], .62, .92)
    big, mid, fine = k.noise(P, .021, 4), k.noise(P, .16, 5, .62), k.noise(P, 1.5, 3)
    m0 = k.math('MULTIPLY', k.ramp(edge, .012, .10), convex)
    e_in = k.n('Math', operation='ADD'); k.link(m0, e_in.inputs[0]); e_in.inputs[1].default_value = 0
    e = e_in.outputs[0]
    brk = k.math('ADD', k.math('MULTIPLY', big, .55), k.math('ADD', k.math('MULTIPLY', mid, .55), k.math('MULTIPLY', fine, .28)))
    w = k.math('MULTIPLY', e, k.ramp(brk, .745 - .13 * wear, .90 - .10 * wear))
    # long thin handling scratches in two directions
    a = k.ramp(k.noise(P, .5, 2, .5, (1.0, .045, 1.7)), .70, .74)
    b = k.ramp(k.noise(k.vec('ADD', P, (31.0, 7.0, 11.0)), .42, 2, .5, (1.3, .9, .05)), .71, .75)
    scr = k.math('MULTIPLY', k.math('MAXIMUM', a, b), k.ramp(mid, .50, .66))
    c0 = k.math('SUBTRACT', 1.0, k.ramp(ao2.outputs['AO'], .25, .85))
    c_in = k.n('Math', operation='ADD'); k.link(c0, c_in.inputs[0]); c_in.inputs[1].default_value = 0
    cav = c_in.outputs[0]
    smudge = k.noise(P, .055, 5, .65)
    # base colour
    metalw = me > 0
    bright = name.startswith('steel')
    lo, hi = (.92, 1.07) if bright else (.82, 1.25)
    col = k.mix(k.ramp(smudge, .3, .75), tuple(q * lo for q in base), tuple(q * hi for q in base))
    brush = k.noise(P, 5.5, 4, .72, (1.0, .018, 1.0)) if name == 'steel' else None             # polishing lines along the slide
    if brush is not None:
        col = k.mix(k.ramp(brush, .25, .75, 0, .30), col, tuple(q * .72 for q in base))
    col = k.mix(k.math('MULTIPLY', scr, .22 if bright else .38 if metalw else .5), col, tuple(q * .60 for q in base) if bright else tuple(min(1, q * 2.8 + .02) for q in base))
    col = k.mix(k.math('MULTIPLY', w, .95 if metalw else .6), col, worn)
    dk = tuple(q * .45 for q in base)
    col = k.mix(k.math('MULTIPLY', cav, .55), col, dk)
    dn = k.math('MULTIPLY', k.math('MULTIPLY', cav, k.ramp(k.math('ADD', mid, k.math('MULTIPLY', fine, .3)), .55, .82)), .34 * dust)
    if name in ('chrome',):
        col = k.mix(k.ramp(k.noise(P, .11, 5, .7), .45, .72), col, (.07, .066, .06))     # carbon fouling
    col = k.mix(dn, col, (.105, .092, .074))
    if name == 'cerakote':                                                              # heat tint and soot towards the muzzle
        ht = k.math('MULTIPLY', k.ramp(Y, 540, 592), k.ramp(big, .25, .6))
        col = k.mix(k.math('MULTIPLY', ht, .55), col, (.062, .045, .040))
        col = k.mix(k.ramp(Y, 583, 588.5), col, (.020, .019, .018))
    if bright and cut is not None:                                                      # engraving holds dark residue
        col = k.mix(k.math('MULTIPLY', cut, .86), col, (.030, .028, .026))
    if paint is not None:
        pc = k.mix(k.ramp(Y, -50.5, -49.5), (.50, .012, .010), (.72, .72, .70)) if name == 'steel' else k.mix(k.ramp(X, .1, .2), (.62, .035, .028), (.62, .035, .028)) if name == 'anod_dial' else (.66, .66, .63)
        col = k.mix(k.math('MULTIPLY', paint, k.ramp(k.math('ADD', mid, k.math('MULTIPLY', fine, .35)), .40, .56, .35, .95)), col, pc)
    # roughness / metalness
    rg = k.math('ADD', ro - (.035 if bright else .07), k.math('MULTIPLY', smudge, .08 if bright else .16))
    rg = k.math('SUBTRACT', rg, k.math('MULTIPLY', k.ramp(k.noise(P, .033, 3), .52, .72), .07))            # polished by hands
    rg = k.mixf(k.math('MULTIPLY', scr, .5), rg, ro * .75)
    if brush is not None:
        rg = k.math('ADD', rg, k.math('MULTIPLY', k.math('SUBTRACT', brush, .5), .22))
    rg = k.mixf(w, rg, .24 if bright else .34 if metalw else ro * .8)
    rg = k.mixf(dn, rg, .9)
    mt = k.mixf(w, me, 1.0) if metalw else 0.0
    if metalw:
        mt = k.mixf(k.math('MULTIPLY', dn, 1.6, clamp=True), mt, 0.0)
        if paint is not None:
            mt = k.mixf(paint, mt, 0.0)
            rg = k.mixf(paint, rg, .6)
    # relief, in millimetres
    g1 = k.math('MULTIPLY', k.noise(P, 1 / gs, 2, .6), gd)
    if brush is not None:
        g1 = k.math('ADD', g1, k.math('MULTIPLY', brush, .010))
    if name.startswith('poly') or name in ('rubber', 'hogue'):
        vo = k.n('TexVoronoi', feature='SMOOTH_F1'); k.link(P, vo.inputs['Vector']); vo.inputs['Scale'].default_value = 1 / (gs * 2.0)
        g1 = k.math('SUBTRACT', g1, k.math('MULTIPLY', vo.outputs[0], gd * 1.3))
    hgt = k.math('SUBTRACT', g1, k.math('MULTIPLY', scr, .012))
    if cut is not None:
        hgt = k.math('SUBTRACT', hgt, k.math('MULTIPLY', cut, .16 if name != 'poly_grip' else .30))
        hgt = k.math('ADD', hgt, k.math('MULTIPLY', raised, .34 if name != 'hogue' else .42))
    bp = k.n('Bump'); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = .001
    k.link(hgt, bp.inputs['Height']); k.link(bv.outputs[0], bp.inputs['Normal'])
    pr = k.n('BsdfPrincipled'); out = k.n('OutputMaterial'); em = k.n('Emission')
    k.put(pr.inputs['Base Color'], col); k.put(pr.inputs['Roughness'], rg); k.put(pr.inputs['Metallic'], mt); k.link(bp.outputs[0], pr.inputs['Normal'])
    k.link(pr.outputs[0], out.inputs[0])
    mk = k.n('CombineColor'); k.link(m0, mk.inputs[0]); k.link(c0, mk.inputs[1])
    rm = k.n('CombineColor'); k.put(rm.inputs[0], rg); k.put(rm.inputs[1], mt)
    CH[name] = dict(k=k, color=col, rm=rm.outputs[0], mask=mk.outputs[0], pr=pr, out=out, em=em, e_in=e_in, c_in=c_in)
    return m


CH = {}
DECDIR = ''


def setup(d):
    global DECDIR
    DECDIR = d
    DEC.update(decals.build(d))


def channel(name, ch):
    c = CH[name]
    k = c['k']
    if ch == 'normal':
        k.link(c['pr'].outputs[0], c['out'].inputs[0])
        return
    s = c['em'].inputs[0]
    for l in list(s.links):
        k.t.links.remove(l)
    v = c[ch]
    if isinstance(v, bpy.types.NodeSocket):
        k.link(v, s)
    else:
        s.default_value = (v, v, v, 1)
    k.link(c['em'].outputs[0], c['out'].inputs[0])


def use_mask(name, img):
    """after the mask bake, read edge wear and cavities from the image instead of tracing them again"""
    c = CH[name]
    k = c['k']
    i = k.n('TexImage', interpolation='Linear')
    i.image = img
    q = k.n('SeparateColor')
    k.link(i.outputs[0], q.inputs[0])
    k.link(q.outputs[0], c['e_in'].inputs[0])
    k.link(q.outputs[1], c['c_in'].inputs[0])
