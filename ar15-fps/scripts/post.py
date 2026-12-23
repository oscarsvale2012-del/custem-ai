"""bodycam finish: python post.py frames_dir scene.blend.json out.mp4 [size WxH]     or     python post.py --still in.png out.png [seconds]"""
import sys, os, json, glob, subprocess, numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont
_map = {}


def lens(h, w, k=.10, chroma=.0016):
    if (h, w) not in _map:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        u, v = (x - w / 2) / (w / 2), (y - h / 2) / (w / 2)
        r2 = u * u + v * v; R2 = 1 + (h / w) ** 2
        out = []
        for c in (-chroma, 0, chroma):                          # b g r
            s = (1 + k * r2) / (1 + k * R2) * (1 + c * r2)
            out.append(((u * s * w / 2 + w / 2).astype(np.float32), (v * s * w / 2 + h / 2).astype(np.float32)))
        vig = 1 - .46 * np.clip((r2 / R2 - .18) / .82, 0, 1) ** 1.25
        _map[(h, w)] = out, vig[..., None].astype(np.float32)
    return _map[(h, w)]


_grain = {}


def grain(h, w, s, rng):
    """film grain: a few big sheets made once, then a random piece of one for every frame"""
    if (h, w) not in _grain:
        H, W = h + 256, w + 256
        _grain[(h, w)] = [(cv2.GaussianBlur(rng.standard_normal((H, W), np.float32), (0, 0), .7 * s), cv2.resize(rng.standard_normal((H // 3, W // 3, 3), np.float32), (W, H))) for _ in range(3)]
    n, c = _grain[(h, w)][rng.integers(3)]
    y, x, v, u = rng.integers(0, 256, 4)
    return n[y:y + h, x:x + w], c[v:v + h, u:u + w]


def finish(img, t, rng, hud=True):
    """img: float32 bgr 0..1"""
    h, w = img.shape[:2]
    maps, vig = lens(h, w)
    a = np.dstack([cv2.remap(img[..., c], *maps[c], cv2.INTER_LINEAR if w > img.shape[1] else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT) for c in range(3)])
    a = np.clip(a, 0, 1)
    hot = np.clip(a - .74, 0, 1) / .26
    s = w / 1280
    low = cv2.resize(hot, (w // 4, h // 4), interpolation=cv2.INTER_AREA)                     # wide glows need no detail
    a += cv2.resize(.16 * cv2.GaussianBlur(low, (0, 0), 7 * s / 4) + .13 * cv2.GaussianBlur(low, (0, 0), 34 * s / 4), (w, h), interpolation=cv2.INTER_LINEAR)
    a = a + .35 * (a - cv2.GaussianBlur(a, (0, 0), 1.3 * s))       # in-camera sharpening
    a *= vig
    g = a @ np.array([.11, .59, .30], np.float32)
    a = g[..., None] + (a - g[..., None]) * .88
    a = a * np.array([.985, 1.012, .992], np.float32) + np.array([.012, .009, .006], np.float32) * (1 - a)
    a = np.clip(a, 0, 1)
    n, c = grain(h, w, s, rng)
    a = a + (n[..., None] * .026 + c * .007) * (1.15 - .8 * g[..., None])
    a = (np.clip(a, 0, 1) * 255).astype(np.uint8)
    if hud:
        im = Image.fromarray(a[..., ::-1]); d = ImageDraw.Draw(im, 'RGBA')
        f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', int(17 * s))
        T = 14 * 3600 + 7 * 60 + 31 + t
        l1 = f'REC  {int(T // 3600):02d}:{int(T // 60) % 60:02d}:{int(T) % 60:02d}:{int(t * 30) % 30:02d}'
        for i, q in enumerate((l1, 'BODYCAM  UNIT 07')):
            tw = d.textlength(q, font=f); x, y = w - tw - 30 * s, (24 + 23 * i) * s
            d.text((x + 1.3 * s, y + 1.3 * s), q, font=f, fill=(0, 0, 0, 130)); d.text((x, y), q, font=f, fill=(232, 238, 232, 215))
            if i == 0 and int(t * 1.6) % 2 == 0:
                d.ellipse((x - 20 * s, y + 4 * s, x - 8 * s, y + 16 * s), fill=(225, 40, 34, 230))
        a = np.asarray(im)[..., ::-1]
    return a


if __name__ == '__main__':
    rng = np.random.default_rng(1)
    if sys.argv[1] == '--still':
        i = cv2.imread(sys.argv[2]).astype(np.float32) / 255
        cv2.imwrite(sys.argv[3], finish(i, float(sys.argv[4]) if len(sys.argv) > 4 else 3.2, rng)); sys.exit()
    import sounds
    J = json.load(open(sys.argv[2])); fs = sorted(glob.glob(os.path.join(sys.argv[1], '*.png')))
    W, H = map(int, (sys.argv[4] if len(sys.argv) > 4 else '1280x720').split('x'))
    wav = sys.argv[3] + '.wav'; sounds.save(wav, sounds.track(J['events'], J['segs'], J['n'] / J['fps'], sounds.PISTOL if J.get('gun') == 'Deagle' else sounds.SOUNDS))
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', sys.argv[3]], stdin=subprocess.PIPE)
    for f in fs:
        i = cv2.imread(f).astype(np.float32) / 255
        if i.shape[1] != W:
            i = cv2.resize(i, (W, H), interpolation=cv2.INTER_CUBIC)
        fr = int(os.path.splitext(os.path.basename(f))[0])
        p.stdin.write(finish(i, fr / J['fps'], rng).tobytes())
    p.stdin.close(); p.wait(); os.remove(wav); print('video', len(fs), 'frames', os.path.getsize(sys.argv[3]) // 1024, 'KB')
