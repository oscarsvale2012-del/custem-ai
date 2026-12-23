"""Every animation of a gun, one after another, through the first-person camera.
python gallery.py render scene.blend frames_dir [width] [samples]        (can run several times side by side)
python gallery.py film   frames_dir scene.blend.json out.mp4             (names, sound and bodycam finish)"""
import sys, os, json, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# label, action, seconds (None = all of it), times shown, metres per second
PLAN = [('PULL OUT', 'Equip', None, 1, 0), ('IDLE', 'Idle', 2.0, 1, 0), ('WALK', 'Walk', 2.3, 1, 1.35), ('RUN', 'Run', 2.2, 1, 3.1), ('SPRINT', 'Sprint', 2.47, 1, 5.2),
        ('FIRE + RECOIL', 'Fire', None, 3, 0), ('AIM IN', 'AimIn', None, 1, 0), ('AIMING', 'AimIdle', 1.0, 1, 0), ('AIMED SHOT + RECOIL', 'AimFire', None, 3, 0), ('AIM OUT', 'AimOut', None, 1, 0),
        ('RELOAD', 'Reload', None, 1, 0), ('RELOAD, EMPTY MAGAZINE', 'ReloadEmpty', None, 1, 0)]


def render():
    import bpy, time, rig
    out = sys.argv[3]; w = int(sys.argv[4]) if len(sys.argv) > 4 else 640; s = int(sys.argv[5]) if len(sys.argv) > 5 else 5
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=sys.argv[2])
    sc = bpy.context.scene; ob = bpy.data.objects['Viewmodel']; r = sc.render
    r.resolution_x, r.resolution_y = w, w * 9 // 16; sc.cycles.samples = s; sc.cycles.denoising_quality = 'FAST'; r.motion_blur_shutter = 1.0
    r.image_settings.file_format, r.image_settings.color_mode = 'PNG', 'RGB'
    # the flashes in the file belong to the preview take; here a shot is always frame 0 of its clip
    fo, lo = bpy.data.objects['FlashMesh'], bpy.data.objects['MuzzleFlash']
    glow = [m.node_tree for m in bpy.data.materials if m.node_tree and m.node_tree.nodes.get('Flash')]
    for q in (fo, lo.data, *glow):
        q.animation_data_clear()
    for q in [o for o in bpy.data.objects if o.name.startswith('Case')]:
        q.hide_render = True
    info = {}
    for label, name, sec, rep, v in PLAN:
        act = bpy.data.actions[name]; n = int(round(rig.anim.library()[name].dur * 60)) if not info.get(name) else info[name]
        n = min(n, int(sec * 60)) if sec else n
        info[name] = n
        rig.assign(ob, act)
        if v:
            rig.curve(act, ob, 'location', 1, [0., 600.], [0., v * 10])
        for f in range(0, n + 1, 2):
            p = os.path.join(out, f'{name}_{f:04d}.png')
            if os.path.exists(p):
                continue
            open(p, 'w').close()
            on = 1.0 if 'Fire' in name and f == 0 else 0.0
            fo.scale = (on,) * 3; lo.data.energy = 14 * rig.anim.FLASH * on
            for g in glow:
                g.nodes['Flash'].outputs[0].default_value = 14 * rig.anim.FLASH * .025 * on
            t = time.time(); sc.frame_set(f); r.filepath = p; bpy.ops.render.render(write_still=True); print('FRAME', name, f, f'{time.time() - t:.1f}s', flush=True)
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
        for k in range(rep):
            t0 = len(seq) / 30
            ev += [(t0 + t, e) for e, t in lib[name].events.items() if t < len(fs) / 30]
            segs.append((name if v else 'Idle', t0, len(fs) / 30))
            seq += [(f, label) for f in fs]
        hold = 8 if name in ('Equip', 'Reload', 'ReloadEmpty', 'Fire') else 0                 # a breath before the next one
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
