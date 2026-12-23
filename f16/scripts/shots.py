"""The scenes of the film: where the camera is, what moves and when. One place for the 3D pictures (film_render.py) and the effects (film.py).
Metres in the frame of the jet: x right, y forward, z up. 24 pictures per second."""
import numpy as np
FPS, W, H, SPEED = 24, 1280, 720, 240.
ss = lambda a, b, t: (lambda x: x * x * (3 - 2 * x))(np.clip((t - a) / (b - a), 0, 1))
def path(f, keys):
    """soft line through (frame, x, y, z)"""
    from scipy.interpolate import PchipInterpolator as P
    k = np.array(keys, float); return P(k[:, 0], k[:, 1:])(np.clip(f, k[0, 0], k[-1, 0]))
def shake(f, a, seed=0): t = f / FPS; return a * np.array([np.sin(t * 11.3 + seed) * .6 + np.sin(t * 23.1 + seed * 2) * .4, np.sin(t * 9.1 + 2 + seed) * .5 + np.sin(t * 19.7 + 1) * .5, np.sin(t * 12.7 + 4 + seed) * .6 + np.sin(t * 27.9 + 3) * .4])


def camera(shot, f):
    """position, look at, lens (mm on 36 mm film), roll of the camera in degrees"""
    if shot == 'A': return path(f, [(0, -7.5, 25, 1.6), (26, -10.5, 11, 2.6), (50, -11, -4, 3.8), (75, -7.5, -19, 4.2)]) + shake(f, .03), path(f, [(0, 0, 6.0, .2), (26, 0, 1.6, .1), (50, 0, -.5, .2), (75, 0, -5.5, .4)]), 38, -8 + 14 * ss(0, 72, f)
    if shot == 'B': k = 1 if 16 <= f < 54 else .12; return path(f, [(0, -3.9, 5.3, 1.75), (60, -3.45, 5.9, 1.45)]) + shake(f, .010 * k), np.array([-.85, 2.75, .20]) + shake(f, .012 * k, 5), 40, -3
    if shot == 'C': return np.array([0, 3.25, .82]), np.array([0, 3.25 + np.cos(np.radians(11)), .82 - np.sin(np.radians(11))]), 23.1, 0
    if shot == 'D': return path(f, [(0, -10.2, -9.0, -1.9), (84, -9.6, -10.5, -1.5)]) + shake(f, .015 + .05 * np.exp(-((f - 13) / 4) ** 2)), path(f, [(0, -3.4, -.8, -.45), (8, -3.4, -.6, -.45), (22, -5.2, 12, .3), (36, -8.0, 22, 1.4), (84, -8.4, 22, 1.7)]), 36, -4
    if shot == 'E': b = bomb('L', f); m = ss(12, 34, f) * .85; return path(f, [(0, -7.6, 5.2, -2.6), (60, -8.4, 3.6, -4.4)]) + shake(f, .02), np.array([-2.7, -1.2, -.7]) * (1 - m) + np.array(b[0]) * m, 36, 5


def bomb(side, f):
    """place of the bomb nose and its nose-down angle"""
    t = max(0, (f - (9 if side == 'L' else 24)) / FPS); x = -3.05 if side == 'L' else 3.05; return (x - .25 * t * (1 if side == 'L' else -1), .08 - 2.2 * t * t, -.575 - 2.6 * t - 4.3 * t * t), 9 * t + 5 * t * t


FIRE = 9                                                                                                          # frame of the missile launch
def missile(f):
    """nose of the AIM-9X in the frame of the jet, and its direction"""
    def p(t): y = 130 * t * t if t < 2 else 520 + 520 * (t - 2); k = max(0, t - .22); return np.array([-3.99 - .3 * k - 9.5 * k ** 2.0, -.98 + y, -.264 + .6 * k + 12 * k ** 2])
    t = max(0, (f - FIRE) / FPS); a, b = p(t), p(t + .02); d = b - a if t > .05 else np.array([0, 1., 0]); return a, d / np.linalg.norm(d)


hatch = lambda f: 72 * ss(1, 11, f)
spin = lambda f: 25 * max(0, f - 8) ** 1.6 if f < 18 else 25 * 10 ** 1.6 + 97 * (f - 18)
firing = lambda f: 17 <= f < 54
LEN = {'A': 72, 'B': 62, 'C': 66, 'D': 84, 'E': 58, 'F': 104}
