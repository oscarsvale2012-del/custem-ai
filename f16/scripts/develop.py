"""Turns linear light into a photo: python develop.py in.exr out.png [exposure]"""
import sys, cv2, numpy as np, OpenEXR
def load(p): c = OpenEXR.File(p).channels(); k = 'RGB' if 'RGB' in c else 'RGBA'; return c[k].pixels[..., 2::-1].astype(np.float32)          # blue, green, red
def develop(x, ev=1., sat=1.06):
    x = np.clip(x[..., :3], 0, None) * ev; L = x.max(2, keepdims=True) + 1e-6; T = L / (1 + np.maximum(L - .55, 0) * .75); T = np.where(L < .55, L, .55 + (1 - .55) * (1 - np.exp(-(L - .55) / .55))); y = x / L * T; w = np.clip((L - .9) / 3.5, 0, .75); y = y * (1 - w) + T * w; g = (y @ [.0722, .7152, .2126])[..., None]; y = np.clip(g + (y - g) * sat, 0, 1); y = np.where(y <= .0031308, y * 12.92, 1.055 * y ** (1 / 2.4) - .055); return y
if __name__ == '__main__': i = load(sys.argv[1]); cv2.imwrite(sys.argv[2], (develop(i, float(sys.argv[3]) if len(sys.argv) > 3 else 1.) * 255 + .5).astype(np.uint8))
