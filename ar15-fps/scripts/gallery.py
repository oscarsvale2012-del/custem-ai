"""Every animation of a gun, one after another, through the first-person camera.
python gallery.py render scene.blend frames_dir [width] [samples]        (can run several times side by side)
python gallery.py film   frames_dir scene.blend.json out.mp4             (names, sound and bodycam finish)"""
import sys, os, json, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# label, action, seconds (None = all of it), times shown, metres per second
PLAN = [('PULL OUT', 'Equip', None, 1, 0), ('IDLE', 'Idle', 2.0, 1, 0), ('WALK', 'Walk', 2.3, 1, 1.35), ('RUN', 'Run', 2.2, 1, 3.1), ('SPRINT', 'Sprint', 2.47, 1, 5.2),
        ('FIRE + RECOIL', 'Fire', None, 3, 0), ('AIM IN', 'AimIn', None, 1, 0), ('AIMING', 'AimIdle', 1.0, 1, 0), ('AIMED SHOT + RECOIL', 'AimFire', None, 3, 0), ('AIM OUT', 'AimOut', None, 1, 0),
        ('RELOAD', 'Reload', None, 1, 0), ('RELOAD, EMPTY MAGAZINE', 'ReloadEmpty', None, 1, 0)]
if os.environ.get('GUN') != 'deagle':
    PLAN += [('SUPPRESSOR OFF', 'SuppressorOff', None, 1, 0), ('SUPPRESSOR ON', 'SuppressorOn', None, 1, 0)]
if os.environ.get('ONLY'):                 # only these clips, in this order: ONLY=AimIn,AimIdle
    PLAN = [next(p for p in PLAN if p[1] == q) for q in os.environ['ONLY'].split(',')]


LEAD, TAIL = 10, 56      # frames before the first and after the third shot


def rig_curves(act):
    return [f for la in act.layers for st in la.strips for cb in st.channelbags for f in cb.fcurves]


def render():
    import bpy, time, rig, world
    out = sys.argv[3]; w = int(sys.argv[4]) if len(sys.argv) > 4 else 640; s = int(sys.argv[5]) if len(sys.argv) > 5 else 5
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=sys.argv[2])
    sc = bpy.context.scene; ob = bpy.data.objects['Viewmodel']; r = sc.render
    r.resolution_x, r.resolution_y = w, w * 9 // 16; sc.cycles.samples = s; sc.cycles.denoising_quality = 'FAST'; r.motion_blur_shutter = 1.0
    r.image_settings.file_format, r.image_settings.color_mode = 'PNG', 'RGB'
    # the shots in the file belong to the preview take; here come new ones: three in a row, then a moment for the smoke
    lib = rig.anim.library()
    for o in [o for o in bpy.data.objects if o.name.startswith(('FX ', 'Case', 'MuzzleFlash', 'Tip', 'PortPoint'))]:
        bpy.data.objects.remove(o)
    for g in [m.node_tree for m in bpy.data.materials if m.node_tree and m.node_tree.nodes.get('Flash')]:
        g.animation_data_clear(); g.nodes['Flash'].outputs[0].default_value = 0
    seq, at, when = bpy.data.actions['Fire'].copy(), {}, []
    seq.name = 'Shots'; rig.assign(ob, seq); base = 1000      # far behind the last frame of every other clip, or their pictures would show these flashes
    for q in ('Fire', 'AimFire'):
        n = int(round(lib[q].dur * 60 / 2)) * 2; at[q] = (base, LEAD + 3 * n + TAIL); when += [base + LEAD + j * n for j in range(3)]; base += 1000
    parts = {q: {(c.data_path, c.array_index): c for c in rig_curves(bpy.data.actions[q])} for q in at}
    for c in rig_curves(seq):
        t, v = [], []
        for q, (b, ln) in at.items():
            f = parts[q][(c.data_path, c.array_index)]; n = (ln - TAIL - LEAD) // 3
            for i in range(ln + 1):
                j = i - LEAD; t.append(float(b + i)); v.append(f.evaluate(n if j < 0 or j >= 3 * n else j % n))
        c.keyframe_points.clear(); c.keyframe_points.add(len(t)); c.keyframe_points.foreach_set('co', [x for p in zip(t, v) for x in p])
        c.keyframe_points.foreach_set('interpolation', [1] * len(t)); c.update()
    sc.frame_end = base; world.effects(ob, when, base); world.cases(ob, when)
    info = {}
    for label, name, sec, rep, v in PLAN:
        shot = name in at
        act = seq if shot else bpy.data.actions[name]; n = at[name][1] if shot else int(round(lib[name].dur * 60))
        n = min(n, int(sec * 60)) if sec else n; b0 = at[name][0] if shot else 0
        info[name] = n
        rig.assign(ob, act)
        if v:
            rig.curve(act, ob, 'location', 1, [0., 600.], [0., v * 10])
        for f in range(0, n + 1, 2):
            p = os.path.join(out, f'{name}_{f:04d}.png')
            if os.path.exists(p):
                continue
            open(p, 'w').close()
            t = time.time(); sc.frame_set(b0 + f); r.filepath = p; bpy.ops.render.render(write_still=True); print('FRAME', name, f, f'{time.time() - t:.1f}s', flush=True)
    json.dump(info, open(os.path.join(out, 'info.json'), 'w'))
    print('DONE')


def film():
    import subprocess, numpy as np, cv2, sounds, post, importlib
    from PIL import Image, ImageDraw, ImageFont
    src, J, out = sys.argv[2], json.load(open(sys.argv[3])), sys.argv[4]
    os.environ['GUN'] = 'deagle' if J['gun'] == 'Deagle' else 'rifle'
    lib = importlib.import_module('deagle_anim' if J['gun'] == 'Deagle' else 'anim').library()
    W, H = 1280, 720; rng = np.random.default_rng(1)
    seq, ev, segs = [], [], []
    for label, name, sec, rep, v in PLAN:
        fs = sorted(glob.glob(os.path.join(src, f'{name}_*.png')))
        for k in range(1):
            t0 = len(seq) / 30
            if rep > 1:                                          # three shots in one piece
                n = int(round(lib[name].dur * 60 / 2)) * 2; ev += [(t0 + (LEAD + j * n) / 60 + t, e) for j in range(rep) for e, t in lib[name].events.items()]
            else: ev += [(t0 + t, e) for e, t in lib[name].events.items() if t < len(fs) / 30]
            segs.append((name if v else 'Idle', t0, len(fs) / 30))
            seq += [(f, label) for f in fs]
        hold = 8 if name in ('Equip', 'Reload', 'ReloadEmpty', 'SuppressorOff', 'SuppressorOn') else 0                 # a breath before the next one
        seq += [(fs[-1], label)] * hold
    dur = len(seq) / 30
    wav = out + '.wav'; sounds.save(wav, sounds.track(sorted(ev), segs, dur, sounds.PISTOL if J['gun'] == 'Deagle' else sounds.SOUNDS))
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    big, small = (ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', q) for q in (30, 17))
    names = list(dict.fromkeys(l for _, l in seq))
    for i, (f, label) in enumerate(seq):
        a = cv2.resize(cv2.imread(f).astype(np.float32) / 255, (W, H), interpolation=cv2.INTER_CUBIC)
        a = post.finish(np.clip(a, 0, 1), i / 30, rng)
        im = Image.fromarray(a[..., ::-1]); d = ImageDraw.Draw(im, 'RGBA')
        gun = 'DEAGLE' if J['gun'] == 'Deagle' else 'AR-15'
        d.text((32, 24), f'{gun}  {names.index(label) + 1}/{len(names)}', font=small, fill=(232, 238, 232, 215)); d.text((33, 47), label, font=big, fill=(0, 0, 0, 150)); d.text((31, 45), label, font=big, fill=(255, 255, 255, 240))
        p.stdin.write(np.asarray(im)[..., ::-1].tobytes())
    p.stdin.close(); p.wait(); os.remove(wav); print('film', len(seq), 'frames', f'{dur:.1f} s', os.path.getsize(out) // 1024, 'KB')


render() if sys.argv[1] == 'render' else film()
