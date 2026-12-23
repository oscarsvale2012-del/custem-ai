"""Surfaces of the shooting range, baked flat so that they tile:  python kit_textures.py out_dir [walls,floor,ceiling,door,props]
1 stud = 0.32 m. One bay of the corridor is 13 studs long, 11 wide and 9.5 high."""
import bpy, sys, os, time, math, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import world
from mats import N
U = .32
BAY, WIDE, HIGH = 13, 11, 9.5
SIZE = 2048


def flat(mat, o, u, v, w, h, metal=0.0):
    """bake a rectangle of a material: o corner, u and v = its two sides (metres). Returns colour (sRGB), roughness, normal as float images, first row = top"""
    me = bpy.data.meshes.new('flat'); o, u, v = (np.array(q, float) for q in (o, u, v))
    me.from_pydata([o, o + u, o + u + v, o + v], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = q
    ob = bpy.data.objects.new('flat', me); bpy.context.scene.collection.objects.link(ob); me.materials.append(mat)
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    n = mat.node_tree.nodes.new('ShaderNodeTexImage'); mat.node_tree.nodes.active = n
    b = bpy.context.scene.render.bake; b.use_pass_direct = b.use_pass_indirect = False; b.use_pass_color = True; b.margin = 0
    out = []
    # no metalness while the colour is baked: metals have no diffuse colour
    pr = next(q for q in mat.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'); keep = pr.inputs['Metallic'].default_value; pr.inputs['Metallic'].default_value = 0
    for ch, ty in (('color', 'DIFFUSE'), ('rough', 'ROUGHNESS'), ('normal', 'NORMAL')):
        i = bpy.data.images.new(ch, w, h, alpha=False, float_buffer=True); i.colorspace_settings.name = 'Non-Color'; n.image = i
        bpy.ops.object.bake(type=ty, use_clear=True)
        a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1, :, :3]
        if ch == 'color':
            a = np.where(a < .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-6) ** (1 / 2.4) - .055)
        out.append(np.clip(a, 0, 1)); bpy.data.images.remove(i)
    pr.inputs['Metallic'].default_value = keep
    mat.node_tree.nodes.remove(n); bpy.data.objects.remove(ob)
    out[1] = out[1][..., :1]
    out.append(np.full((h, w, 1), metal, np.float32))
    return out


def tile_x(maps, over):
    """let the picture run into its own beginning"""
    r = []
    for a in maps:
        w = a.shape[1] - over; k = np.linspace(0, 1, over, dtype=np.float32); k = (k * k * (3 - 2 * k))[None, :, None]
        b = a[:, :w].copy(); b[:, :over] = a[:, w:] * (1 - k) + a[:, :over] * k; r.append(b)
    return r


def tile_y(maps, over):
    return [q.transpose(1, 0, 2) for q in tile_x([a.transpose(1, 0, 2) for a in maps], over)]


class Sheet:
    def __init__(s, name, size=SIZE):
        s.name, s.size = name, size
        s.m = [np.zeros((size, size, 3), np.float32), np.full((size, size, 1), .8, np.float32), np.tile(np.array([.5, .5, 1], np.float32), (size, size, 1)), np.zeros((size, size, 1), np.float32)]

    def put(s, maps, x, y):
        """x, y = top left pixel"""
        for a, b in zip(s.m, maps):
            a[y:y + b.shape[0], x:x + b.shape[1]] = b

    def save(s, out):
        for a, ch in zip(s.m, ('color', 'rough', 'normal', 'metal')):
            q = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
            if q.shape[2] == 3:
                q = q[..., ::-1]
            if ch == 'metal' and q.max() == 0:
                continue
            cv2.imwrite(f'{out}/{s.name}_{ch}.png', q)
        print('  sheet', s.name, flush=True)


def shiny(name, col, rough, scale=6, noise=.35, bump=.0006, scratch=0):
    """painted or bare metal, paper, rubber: colour with dirt, a little relief"""
    m = bpy.data.materials.new(name); k = N(m); P = k.n('NewGeometry').outputs['Position']
    a, b = k.noise(P, scale, 7, .65), k.noise(P, scale * 9, 4, .6)
    c = k.mix(k.ramp(a, .32, .70), tuple(q * (1 - noise) for q in col), col)
    if scratch:
        c = k.mix(k.math('MULTIPLY', k.ramp(k.noise(P, scale * 1.6, 8, .7), .60, .64), scratch), c, (.17, .062, .026))
    pr, out, bp = k.n('BsdfPrincipled'), k.n('OutputMaterial'), k.n('Bump')
    k.put(pr.inputs['Base Color'], c); k.put(pr.inputs['Roughness'], k.mixf(k.ramp(a, .3, .7), min(1, rough + .18), rough))
    bp.inputs['Distance'].default_value = bump; k.link(k.math('ADD', a, k.math('MULTIPLY', b, .4)), bp.inputs['Height']); k.link(bp.outputs[0], pr.inputs['Normal']); k.link(pr.outputs[0], out.inputs[0])
    return m


def wood(name, board, light, dark, gap=.0035, varnish=0.0, nails=(), rough=.62, raw=0.0):
    """boards that stand upright (grain along z), board = width in metres. raw: freshly torn wood"""
    m = bpy.data.materials.new(name); k = N(m); P = k.n('NewGeometry').outputs['Position']
    s = k.n('SeparateXYZ'); k.link(P, s.inputs[0]); X, Y, Z = s.outputs
    H = k.math('ADD', X, Y)                                              # across the grain, on whichever wall
    f = k.math('DIVIDE', H, board); no = k.math('FLOOR', f); e = k.math('MULTIPLY', k.math('ABSOLUTE', k.math('SUBTRACT', k.math('FRACT', f), .5)), board)      # distance from the middle of the board
    shift = k.n('CombineXYZ'); k.link(H, shift.inputs[0]); k.link(k.math('MULTIPLY', no, 7.31), shift.inputs[1]); k.link(k.math('ADD', Z, k.math('MULTIPLY', no, 3.17)), shift.inputs[2]); Q = shift.outputs[0]
    warp = k.noise(Q, 3.2, 3, .5, (1, 1, .30))                              # growth rings bend around knots
    ring = k.math('SINE', k.math('MULTIPLY', k.math('ADD', H, k.math('MULTIPLY', warp, .16)), 300))
    fib = k.noise(Q, 210, 4, .7, (1, 1, .018)); fib2 = k.noise(Q, 60, 5, .65, (1, 1, .03)); big = k.noise(P, 1.4, 5, .6)
    g = k.math('ADD', k.math('MULTIPLY', k.ramp(ring, -1, 1), .17), k.math('MULTIPLY', fib2, .95))
    c = k.mix(k.ramp(g, .28, .86), dark, light)
    tone = k.n('TexWhiteNoise', noise_dimensions='1D'); k.link(no, tone.inputs['W'])
    c = k.mix(k.math('MULTIPLY', tone.outputs[0], .45), c, tuple(q * .55 for q in dark))
    kn = k.n('TexVoronoi'); kn.inputs['Scale'].default_value = 1.0; k.link(k.vec('MULTIPLY', Q, (7.5, 1, 1.7)), kn.inputs['Vector'])
    knot = k.ramp(kn.outputs[0], .16, .06)
    c = k.mix(k.math('MULTIPLY', knot, .85), c, tuple(q * .30 for q in dark))
    c = k.mix(k.math('MULTIPLY', k.ramp(fib, .54, .74), .55), c, tuple(q * .35 for q in dark))
    hgt = k.math('ADD', k.math('MULTIPLY', fib, .0010 + .003 * raw), k.math('ADD', k.math('MULTIPLY', g, .0006), k.math('MULTIPLY', knot, -.0006)))
    ro = k.mixf(k.ramp(fib2, .3, .7), rough + .14, rough)
    if varnish:                                                          # worn varnish: gone where hands and boots touched it
        on = k.math('MULTIPLY', k.ramp(k.math('ADD', k.noise(P, 2.3, 7, .62), k.math('MULTIPLY', fib2, .22)), .60, .52), varnish)
        c = k.mix(on, c, k.mix(.62, c, (.105, .040, .014))); ro = k.mixf(on, ro, .30)
    if gap:
        gp = k.ramp(e, board / 2 - gap * 1.4, board / 2 - gap * .5); c = k.mix(gp, c, (.006, .004, .003)); hgt = k.math('SUBTRACT', hgt, k.math('MULTIPLY', gp, .006)); ro = k.mixf(gp, ro, .95)
    for z in nails:
        d = k.math('SQRT', k.math('ADD', k.math('POWER', e, 2), k.math('POWER', k.math('SUBTRACT', Z, z), 2)))
        for off in (.045,):
            d = k.math('SQRT', k.math('ADD', k.math('POWER', k.math('SUBTRACT', e, off), 2), k.math('POWER', k.math('SUBTRACT', Z, z), 2)))
            n_ = k.ramp(d, .0052, .0044); st = k.math('MULTIPLY', k.ramp(d, .022, .004), .55)
            c = k.mix(st, c, (.025, .013, .008)); c = k.mix(n_, c, (.060, .045, .036)); hgt = k.math('SUBTRACT', hgt, k.math('MULTIPLY', n_, .0008)); ro = k.mixf(n_, ro, .5)
    c = k.mix(k.math('MULTIPLY', k.math('MULTIPLY', k.ramp(Z, .42, .0), k.ramp(big, .3, .6)), .7 if not raw else 0), c, (.022, .016, .010))
    pr, out, bp = k.n('BsdfPrincipled'), k.n('OutputMaterial'), k.n('Bump')
    bp.inputs['Distance'].default_value = 1.0; bp.inputs['Strength'].default_value = .9
    k.link(hgt, bp.inputs['Height']); k.put(pr.inputs['Base Color'], c); k.put(pr.inputs['Roughness'], ro); k.link(bp.outputs[0], pr.inputs['Normal']); k.link(pr.outputs[0], out.inputs[0])
    return m


# where things are on the sheets, in pixels from the top left: (x, y, w, h) and the size they stand for in studs
WALL = (0, 551, 2048, 1497)
PLAIN = (0, 0, 2048, 551)
DOOR_F, DOOR_B, RAW = (0, 380, 1000, 1668), (1024, 380, 1000, 1668), (0, 0, 2048, 370)
PROPS = {n: (512 * (i % 4), 512 * (i // 4), 512, 512) for i, n in enumerate(('rust', 'steel', 'dark', 'paper', 'crate', 'crate2', 'barrel', 'barrel2', 'lamp', 'concrete', 'brass', 'rubber'))}


def main():
    out = sys.argv[1]; what = sys.argv[2].split(',') if len(sys.argv) > 2 else ['walls', 'floor', 'ceiling', 'door', 'props']
    os.makedirs(out, exist_ok=True); t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.use_denoising = False
    m = BAY * U
    if 'walls' in what:
        mat = world.stone('Wall', (.33, .315, .28), dado=(.075, .135, .125))
        pw, ph, ov = 4096, WALL[3], 300
        a = tile_x(flat(mat, (0, 0, 0), (0, 2 * m * (pw + ov) / pw, 0), (0, 0, HIGH * U), pw + ov, ph), ov)
        mat2 = world.stone('Plain', (.34, .325, .295), dirt=.5)
        b = tile_x(flat(mat2, (0, 0, .8), (0, 2 * m * (pw + ov) / pw, 0), (0, 0, HIGH * U * PLAIN[3] / WALL[3]), pw + ov, PLAIN[3]), ov)
        for i, n in enumerate('AB'):
            s = Sheet('Wall' + n); s.put([q[:, 2048 * i:2048 * i + 2048] for q in a], *WALL[:2]); s.put([q[:, 2048 * i:2048 * i + 2048] for q in b], *PLAIN[:2]); s.save(out)
    for n, on in (('Floor', 'floor'), ('Ceiling', 'ceiling')):
        if on in what:
            mat = world.stone('Floor', (.17, .165, .155), wet=1) if n == 'Floor' else world.stone('Ceiling', (.36, .35, .32), dirt=.8)
            ov = 200; z = 0 if n == 'Floor' else HIGH * U
            a = tile_y(flat(mat, (0, 0, z), (WIDE * U, 0, 0), (0, m * (SIZE + ov) / SIZE, 0), SIZE, SIZE + ov), ov)
            s = Sheet(n); s.put(a, 0, 0); s.save(out)
    if 'door' in what:
        w, h = 4.2 * U, 7.0 * U
        s = Sheet('Door')
        L, D = (.30, .165, .080), (.105, .050, .022)
        f = wood('DoorFront', w / 6, L, D, varnish=.95, nails=[q * U for q in (1.2, 3.55, 5.9)])
        s.put(flat(f, (0, 0, 0), (w, 0, 0), (0, 0, h), DOOR_F[2], DOOR_F[3]), *DOOR_F[:2])
        b = wood('DoorBack', w / 6, tuple(q * .92 for q in L), D, varnish=.55)
        s.put(flat(b, (4, 0, 0), (w, 0, 0), (0, 0, h), DOOR_B[2], DOOR_B[3]), *DOOR_B[:2])
        r = wood('Raw', 3.0, (.56, .37, .20), (.33, .19, .090), gap=0, rough=.86, raw=1)
        q = flat(r, (0, 0, 0), (RAW[3] * w / 1000, 0, 0), (0, 0, RAW[2] * w / 1000), RAW[3], RAW[2])
        s.put([np.rot90(a, axes=(0, 1)).copy() for a in q], *RAW[:2]); s.save(out)
    if 'props' in what:
        s = Sheet('Props'); d = .62
        cr = wood('Crate', .125, (.27, .17, .085), (.12, .065, .030), gap=.005, rough=.7, nails=(.06, .56))
        sw = dict(rust=(shiny('Rust', (.16, .065, .030), .78, 7, .5, .0012), .35), steel=(shiny('Steel', (.13, .15, .145), .45, 3, .4, .0004, .8), .4), dark=(shiny('Dark', (.012, .012, .012), .6), .2), paper=(shiny('Paper', (.55, .53, .46), .9, 5, .3, .0004), 0),
                  crate=(cr, 0), crate2=(cr, 0), barrel=(shiny('Barrel', (.028, .060, .085), .42, 3, .45, .0006, .95), .25), barrel2=(shiny('Barrel2', (.17, .070, .034), .7, 5, .5, .0014), .4), lamp=(shiny('Lamp', (.62, .60, .54), .5, 3, .2, .0003), 0),
                  concrete=(world.stone('Rubble', (.34, .325, .295), scale=2.0), 0), brass=(shiny('Brass', (.60, .38, .13), .3, 8, .2, .0001), 1), rubber=(shiny('Rubber', (.014, .014, .014), .8, 9, .3), 0))
        for i, (n, (x, y, w, h)) in enumerate(PROPS.items()):
            s.put(flat(sw[n][0], (1.3 * i, 0, 0), (d, 0, 0), (0, 0, d), w, h, sw[n][1]), x, y)
        s.save(out)
    print('textures', round(time.time() - t0, 1), 's')


if __name__ == '__main__':
    main()
