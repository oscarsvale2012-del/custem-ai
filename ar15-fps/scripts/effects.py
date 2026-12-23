"""Pictures of burning gas and smoke, from a small 2D gas simulation. The previews and the game use the same sheets.
python effects.py out_dir [front|side|smoke|spark ...]
  flash_front.png  16 different flashes seen along the barrel (4 x 4)
  flash_side.png   16 different jets of fire seen from the side, muzzle at the bottom (4 x 4)
  smoke.png        one puff of smoke from birth to nothing (8 x 8 frames)
  spark.png        one glowing grain of powder"""
import sys, os, numpy as np, cv2

N = 256
Y, X = np.mgrid[0:N, 0:N].astype(np.float32)
KX = np.fft.rfftfreq(N)[None, :] * 2 * np.pi; KY = np.fft.fftfreq(N)[:, None] * 2 * np.pi
K2 = KX ** 2 + KY ** 2; K2[0, 0] = 1


def advect(f, u, v, dt):
    return cv2.remap(f, X - u * dt, Y - v * dt, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def project(u, v, div=None):
    """take the pressure out, so that the gas swirls; `div` lets hot gas push outwards"""
    a, b = np.fft.rfft2(u), np.fft.rfft2(v)
    d = 1j * KX * a + 1j * KY * b
    if div is not None:
        d = d - np.fft.rfft2(div)
    p = -d / K2
    return (np.fft.irfft2(a - 1j * KX * p, s=(N, N)).astype(np.float32), np.fft.irfft2(b - 1j * KY * p, s=(N, N)).astype(np.float32))


def swirl(u, v, amount):
    """keep the small eddies alive"""
    w = cv2.Sobel(v, cv2.CV_32F, 1, 0, scale=.125) - cv2.Sobel(u, cv2.CV_32F, 0, 1, scale=.125)
    m = np.abs(w); gx, gy = cv2.Sobel(m, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(m, cv2.CV_32F, 0, 1, scale=.125)
    l = np.sqrt(gx * gx + gy * gy) + 1e-4
    return u + amount * gy / l * w, v - amount * gx / l * w


def noise(rng, size, octaves=4):
    out = np.zeros((N, N), np.float32); a = 1
    for _ in range(octaves):
        q = max(2, int(N / size)); out += a * cv2.resize(rng.standard_normal((q, q), np.float32), (N, N), interpolation=cv2.INTER_CUBIC); a *= .55; size = max(size / 2, 2)
    return out


def burn(I, gain=1.0):
    """light of the gas -> colour and cover: dark red, orange, yellow, white"""
    I = I * gain
    r, g, b = 1 - np.exp(-3.2 * I), 1 - np.exp(-1.25 * I ** 1.15), 1 - np.exp(-.42 * I ** 1.35)
    a = 1 - np.exp(-2.3 * I)
    m = np.maximum(np.maximum(r, g), np.maximum(b, 1e-3))
    return np.dstack([b / m * np.minimum(1, .55 + b * .6), g / m, r / m, a]).clip(0, 1)


def edge(img, w=10):
    """nothing may touch the border of a sprite"""
    d = np.minimum(np.minimum(X, N - 1 - X), np.minimum(Y, N - 1 - Y))
    img[..., 3] *= np.clip(d / w, 0, 1) ** 1.5
    return img


def rays(rng, th, fine=70):
    """uneven streaks around the middle, constant along every ray"""
    q = sum(rng.uniform(.4, 1) * np.sin(th * k + rng.uniform(0, 6.28)) / (1 + k / 14) for k in rng.integers(3, fine, 16))
    return q / 2.2


def front(seed):
    rng = np.random.default_rng(seed)
    c = N / 2; dx, dy = X - c, Y - c; r = np.sqrt(dx * dx + dy * dy) + 1e-3; th = np.arctan2(dy, dx)
    # gas leaves in a handful of uneven tongues
    k = rng.integers(3, 7); lobe = np.full_like(r, .30); turn = rng.uniform(0, 6.28)
    for i in range(k):
        t0, wd, s = turn + i * 2 * np.pi / k + rng.uniform(-.4, .4), rng.uniform(.16, .40), rng.uniform(.35, 1.05)
        d = np.angle(np.exp(1j * (th - t0))); lobe += s * np.exp(-(d / wd) ** 2)
    streak = (1 + .32 * rays(rng, th)).clip(.25, 2)
    fuel = (np.exp(-(r / 17) ** 2) * (.6 + lobe) * (1 + .35 * noise(rng, 16)).clip(.1, 2)).astype(np.float32)
    speed = (7.4 * lobe * streak * np.exp(-(r / 95) ** 2) * np.minimum(1, r / 9)).astype(np.float32)
    u, v = speed * dx / r, speed * dy / r
    I = np.zeros_like(r)
    for t in range(26):
        pu, pv = project(u, v, np.clip(fuel, 0, 1.4) * .10 * np.exp(-t / 7))
        w = .10 + .012 * t                                                              # fast gas flies straight, only slow gas swirls
        u, v = u + (pu - u) * w, v + (pv - v) * w
        if t % 4 == 3:
            q = np.clip(fuel * 8, 0, 1) * .55; u, v = u + q * noise(rng, 20), v + q * noise(rng, 20)
        fuel = advect(fuel, u, v, 1.0) * .955
        u, v = advect(u, u, v, 1.0) * .93, advect(v, u, v, 1.0) * .93
        I += np.clip(fuel - .012, 0, None) ** 1.15 * np.exp(-t / 12)                      # the picture is open while the gas flies: long streaks
    I = I / 3.4 * (.82 + .18 * streak) + .75 * np.exp(-(r / 17) ** 2)
    return edge(burn(I, rng.uniform(.55, .85)))


def side(seed):
    rng = np.random.default_rng(1000 + seed)
    dx, up = X - N / 2, N - 14 - Y
    ang = np.arctan2(dx, up + 9); r = np.sqrt(dx * dx + up * up) + 1e-3
    lobe = .85 * np.exp(-(ang / rng.uniform(.13, .24)) ** 2)
    for _ in range(rng.integers(3, 6)):
        lobe += rng.uniform(.25, .75) * np.exp(-((ang - rng.uniform(-.62, .62)) / rng.uniform(.05, .14)) ** 2)
    streak = (1 + .30 * rays(rng, ang * 2.2, 60)).clip(.25, 2)
    lobe = (lobe * streak).astype(np.float32)
    u, v, fuel, I = (np.zeros((N, N), np.float32) for _ in range(4))
    for t in range(34):
        if t < 11:                                                                      # the barrel empties
            p = (1 - t / 11) ** .5 * (1 + .22 * rng.standard_normal())
            fuel += (np.exp(-(dx / 7) ** 2 - ((up - 6) / 9) ** 2) * .62 * p * (1 + .4 * noise(rng, 9, 2)).clip(0, 2)).astype(np.float32)
            near = np.exp(-(r / 30) ** 2) * (up > -4)
            want = 13.5 * p * lobe; u += near * (want * np.sin(ang) - u) * .7; v += near * (-want * np.cos(ang) - v) * .7
        pu, pv = project(u, v, np.clip(fuel, 0, 1.2) * .07)
        w = .08 + .010 * t; u, v = u + (pu - u) * w, v + (pv - v) * w
        if t % 4 == 2:
            q = np.clip(fuel * 8, 0, 1) * .62; u, v = u + q * noise(rng, 18), v + q * noise(rng, 18)
        fuel = np.clip(advect(fuel, u, v, 1.0), 0, 2.2) * .952
        u, v = advect(u, u, v, 1.0) * .975, advect(v, u, v, 1.0) * .975
        I += np.clip(fuel - .012, 0, None) ** 1.15 * (1 if t < 20 else .5)
    I = I / 4.6 + .7 * np.exp(-(dx / 9) ** 2 - ((up - 8) / 17) ** 2)
    return edge(burn(I, rng.uniform(.55, .9)), 7)


def smoke():
    rng = np.random.default_rng(7)
    c = N / 2; r = np.sqrt((X - c) ** 2 + (Y - c) ** 2)
    d = (np.exp(-(r / 30) ** 2) * (1 + .55 * noise(rng, 30)).clip(.12, 2.2)).astype(np.float32)
    s = 5.2 * np.exp(-(r / 58) ** 2) * (1 + .5 * noise(rng, 30))
    u, v = s * (X - c) / (r + 1), s * (Y - c) / (r + 1)
    out = []
    for f in range(64):
        for _ in range(2):
            u, v = swirl(u, v, .85)
            if f % 5 == 0 and f < 45:
                u, v = u + .30 * noise(rng, 52), v + .30 * noise(rng, 52)
            u, v = project(u, v, np.clip(d, 0, 1) * .016 * np.exp(-f / 12))
            d = advect(d, u, v, 1.0); u, v = advect(u, u, v, 1.0) * .982, advect(v, u, v, 1.0) * .982
        d = cv2.GaussianBlur(d, (0, 0), .5 + f * .010) * .994
        # light from above and a little from the left, thinner parts are brighter
        t = 1 - np.exp(-3.6 * d); b = cv2.GaussianBlur(d, (0, 0), 3)
        shade = .70 + 2.3 * (cv2.Sobel(b, cv2.CV_32F, 0, 1, scale=.125) * .8 + cv2.Sobel(b, cv2.CV_32F, 1, 0, scale=.125) * .35) - .13 * t
        a = t * (1 - (f / 63) ** 3) * min(1, .35 + f * .12)
        g = np.clip(shade, .25, 1)
        out.append(cv2.resize(edge(np.dstack([g, g * .985, g * .97, a.clip(0, 1)]), 16), (128, 128), interpolation=cv2.INTER_AREA))
    return out


def spark():
    y, x = np.mgrid[-1:1:64j, -1:1:64j]
    I = 2.6 * np.exp(-(x / .10) ** 2 - ((y + .1) / .55) ** 4) + .28 * np.exp(-(x / .30) ** 2 - (y / .6) ** 2)
    q = burn(I); q[..., 3] *= np.clip((1 - np.maximum(np.abs(x), np.abs(y))) * 6, 0, 1); return q


def sheet(tiles, n):
    h = tiles[0].shape[0]; s = np.zeros((h * n, h * n, 4), np.float32)
    for i, t in enumerate(tiles):
        s[i // n * h:(i // n + 1) * h, i % n * h:(i % n + 1) * h] = t
    return s


def warm(a):
    """burning powder gas is yellow to orange, never red (and a red splash is a picture nobody wants in a game). The channels are blue, green, red"""
    a = a.copy(); r = np.maximum(a[..., 2], 1e-3); q = (a[..., 1] / r).clip(0, 1); a[..., 1] = r * (.56 + .37 * q); a[..., 0] = r * (.20 + .62 * (a[..., 0] / r).clip(0, 1)); return a


def save(p, a):
    a = a.copy(); solid = a[..., 3] > .004                                              # colour also under the clear parts, or edges turn dark when made smaller
    fill = cv2.GaussianBlur(np.where(solid[..., None], a[..., :3], 0), (0, 0), 6) / np.maximum(cv2.GaussianBlur(solid.astype(np.float32), (0, 0), 6), 1e-3)[..., None]
    a[..., :3] = np.where(solid[..., None], a[..., :3], fill.clip(0, 1))
    cv2.imwrite(p, (a * 255 + .5).astype(np.uint8)); print(os.path.basename(p), a.shape, os.path.getsize(p) // 1024, 'KB', flush=True)


if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); what = sys.argv[2:] or ['front', 'side', 'smoke', 'spark']; cv2.setNumThreads(1)
    if 'front' in what: save(out + '/flash_front.png', warm(sheet([front(i) for i in range(16)], 4)))
    if 'side' in what: save(out + '/flash_side.png', warm(sheet([side(i) for i in range(16)], 4)))
    if 'smoke' in what: save(out + '/smoke.png', sheet(smoke(), 8))
    if 'spark' in what: save(out + '/spark.png', spark())
