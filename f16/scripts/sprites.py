"""python sprites.py out_dir     moving effect pictures for Roblox particles (flipbooks: 8 x 8 or 4 x 4 small pictures in one see-through 1024 x 1024 picture). Needs PUFFS"""
import sys, os, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fx
from develop import develop
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
def cell(draw, n, dist, focal=2.2, look=(0, 0, 0), side=(0, -1, 0), up=(0, 0, 1)):
    """one small picture with see-through background: drawn on black and on white, the difference is what covers the background"""
    m = n * 2; R = []; b = fx.unit(np.array(side, float)); r = fx.unit(np.cross(up, b)); u = np.cross(b, r); p = np.array(look, float) + b * dist
    for g in (0., 1.): I = np.full((m, m, 3), g, np.float32); v = fx.View(I, np.full((m, m), 1e6, np.float32), (p, r, u, b, focal * m), (-.45, -.55, .70), (.34, .38, .46), (2.9, 2.75, 2.5)); draw(v); v.paint(); R.append(np.nan_to_num(v.I).copy())
    k, w = R; a = 1 - np.clip((w - k).mean(2), 0, 1); c = np.clip(develop(np.maximum(k, 0)[..., ::-1].astype(np.float32).copy(), 1.), 0, 1); a = np.maximum(a, np.clip(c.max(2) * 1.05 * (k.max(2) > .004), 0, 1)); y, x = np.mgrid[0:m, 0:m] / (m - 1) * 2 - 1; e = np.maximum(np.abs(x), np.abs(y)); a = np.clip(a * 1.06 - .06 * np.clip(np.hypot(x, y) * 2, 0, 1), 0, 1) * np.clip((1 - np.maximum(e, np.hypot(x, y) * .86)) / .16, 0, 1)
    c = np.clip(c / np.maximum(a, .02)[..., None], 0, 1); q = cv2.resize(np.dstack([c * a[..., None], a]).astype(np.float32), (n, n), interpolation=cv2.INTER_AREA); al = q[..., 3:]; rgb = np.where(al > .004, q[..., :3] / np.maximum(al, .004), 0); return np.dstack([np.clip(rgb, 0, 1), al[..., 0]])
def book(name, k, f, size=1024):
    n = size // k; S = np.zeros((size, size, 4), np.float32)
    for i in range(k * k): S[i // k * n:i // k * n + n, i % k * n:i % k * n + n] = f(i, i / (k * k - 1), n)
    bad = S[..., 3] < .01; col = S[..., :3].copy(); col[bad] = 0; w = (~bad).astype(np.float32); s = 6; fill = cv2.GaussianBlur(col, (0, 0), s) / np.maximum(cv2.GaussianBlur(w, (0, 0), s), 1e-3)[..., None]; S[..., :3] = np.where(bad[..., None], np.clip(fill, 0, 1), S[..., :3]); cv2.imwrite(f'{out}/{name}.png', (S * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(name, k, 'x', k, flush=True)
O = np.zeros(3)
J = {
    'Explosion_8x8': lambda: book('Explosion_8x8', 8, lambda i, t, n: cell(lambda v: fx.blast(v, O, .02 + 3.0 * t ** 1.35, 6., 4, n=90, life=3.1, fire=1.), n, 55)),
    'GroundBlast_8x8': lambda: book('GroundBlast_8x8', 8, lambda i, t, n: cell(lambda v: fx.blast(v, (0, 0, 0), .02 + 4.2 * t ** 1.35, 6., 21, True, (.15, .145, .14), (0, 0, 0), (.55, .44, .31), 90, 4.4), n, 96, look=(0, 0, 13.), side=(0, -1, .06))),
    'GunFlash_4x4': lambda: book('GunFlash_4x4', 4, lambda i, t, n: cell(lambda v: fx.gun_flash(v, (-.55, 0, 0), (1, 0, 0), i * 3 + 1, size=.95), n, 5.0, side=(0, -1, 0))),
    'Smoke_8x8': lambda: book('Smoke_8x8', 8, lambda i, t, n: cell(lambda v: [v.add((np.array(fx.nr('sm', j).normal(0, .30, 3)) * (.5 + .8 * t)), .55 + .55 * t * fx.nr('sr', j).uniform(.7, 1.3), .62 * np.clip(1.15 - 1.1 * t, 0, 1) * min(1, t * 10 + .35), (.80, .80, .81), 0, 0, j, j * 1.7 + t * (.7 if j % 2 else -.7)) for j in range(12)], n, 6.6)),
    'RocketFire_4x4': lambda: book('RocketFire_4x4', 4, lambda i, t, n: cell(lambda v: fx.rocket(v, (0, 0, 1.0), (0, 0, -1), i * 2 + 1, 1.), n, 9.5))}
if __name__ == '__main__':
    fx.puffs(); [J[q]() for q in (sys.argv[2:] or J)]
