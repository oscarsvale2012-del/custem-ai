"""python scene.py gun.blend texture_dir out.blend [baked corridor folder]  ->  rig + actions + preview corridor + bodycam camera"""
import bpy, sys, os, math, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig, world
anim = rig.anim


def main(gun_blend, tex, out, baked=None):
    ob, cam, lib, reel = rig.assemble(gun_blend, tex)
    sc = bpy.context.scene
    if baked:
        world.load(baked)
    else:
        world.build()
        world.haze()
    P, yaw = world.path(reel)
    act = bpy.data.actions['Showreel']
    rig.assign(ob, act)
    fr = np.arange(reel.n, dtype=float)
    for i in range(3):
        rig.curve(act, ob, 'location', i, fr, P[:, i])
        rig.curve(act, ob, 'rotation_euler', i, fr, np.radians(yaw) if i == 2 else np.zeros(reel.n))
    for a in bpy.data.actions:                                   # single actions play on the spot
        if a.name != 'Showreel':
            rig.assign(ob, a)
            for i in range(3):
                rig.curve(a, ob, 'location', i, [0.], [(0, 0, world.EYE)[i]])
                rig.curve(a, ob, 'rotation_euler', i, [0.], [0.])
    rig.assign(ob, act)
    world.fill(ob)
    world.shots(ob, reel, P, yaw)
    sc.frame_start, sc.frame_end = 0, reel.n - 1
    r, c = sc.render, sc.cycles
    r.engine = 'CYCLES'
    c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 24, True, .04
    c.use_denoising = True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transparent_max_bounces, c.volume_bounces = 5, 3, 3, 8, 0
    c.sample_clamp_indirect = 4
    c.volume_step_rate = 4
    c.use_light_tree = True
    r.use_persistent_data = True
    r.use_motion_blur, r.motion_blur_shutter = True, .9
    r.resolution_x, r.resolution_y, r.fps = 1280, 720, anim.FPS
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = 'AgX', 'AgX - Medium High Contrast', .95
    sc.frame_set(0)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    import json
    json.dump(dict(events=reel.ev, segs=reel.segs, n=reel.n, fps=anim.FPS, gun=anim.WEAPON), open(out + '.json', 'w'))
    print('scene saved', reel.n, 'frames')


if __name__ == '__main__':
    main(*sys.argv[1:5])
