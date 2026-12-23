"""Pixel detail looker. python pixel_look.py reference.png mine.png out_dir [part ...]
Cuts both pictures into the same parts, blows them up, and measures for every part:
 off   how many pixels my edges sit beside the edges of the reference (small squares, found by shifting them)
 sharp how fine my picture is compared with the reference (1 = same, more = finer)
 text  contrast of small bright letters compared with the reference
 light brightness of mine minus the reference (0-255)
Sheet: reference | mine | edges on top of each other (blue = reference, orange = mine, white = both)."""
import sys, os, cv2, numpy as np
PARTS = dict(hud=(730, 5, 1200, 290), hudbase=(640, 280, 1280, 440), icp=(780, 430, 1155, 690), keys=(825, 565, 1100, 685), ded=(845, 478, 1088, 570), aidews=(645, 445, 785, 578), standby=(1140, 430, 1345, 575), mfd_left=(555, 570, 800, 800), mfd_right=(1115, 570, 1360, 800), cpd_top=(780, 690, 1140, 910), cpd_low=(780, 900, 1140, 1126), lights_left=(340, 420, 640, 780), lights_right=(1340, 440, 1590, 780), misc=(430, 590, 570, 925), engine=(1370, 615, 1490, 915), fuel=(1370, 895, 1570, 1126), gear=(230, 900, 560, 1126), feet_left=(520, 780, 800, 1126), feet_right=(1115, 780, 1400, 1126), rail_left=(30, 740, 440, 1126), rail_right=(1480, 740, 1890, 1126))


def edges(g): g = cv2.GaussianBlur(g, (0, 0), 1.0); x, y = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1); m = np.hypot(x, y); loc = cv2.GaussianBlur(m, (0, 0), 12) + 6; return np.clip(m / loc / 2.2, 0, 1)


def off(a, b, n=40):
    """shift of small squares of b against a, only where there is something to see"""
    out = []
    for y in range(0, a.shape[0] - n + 1, n // 2):
        for x in range(0, a.shape[1] - n + 1, n // 2):
            t = a[y:y + n, x:x + n]
            if t.std() < .12: continue
            r = 7; Y0, X0 = max(0, y - r), max(0, x - r); R = b[Y0:y + n + r, X0:x + n + r]
            if R.std() < .02: continue
            c = cv2.matchTemplate(R, t, cv2.TM_CCOEFF_NORMED); _, v, _, p = cv2.minMaxLoc(c)
            out.append((x + n // 2, y + n // 2, p[0] + X0 - x, p[1] + Y0 - y, v))
    return out


def main():
    A, B = cv2.imread(sys.argv[1]), cv2.imread(sys.argv[2]); O = sys.argv[3]; os.makedirs(O, exist_ok=True); want = sys.argv[4:] or list(PARTS); k = B.shape[1] / A.shape[1]; b1 = cv2.resize(B, (A.shape[1], A.shape[0]), interpolation=cv2.INTER_AREA); ga, gb = (cv2.cvtColor(i, cv2.COLOR_BGR2GRAY).astype(np.float32) for i in (A, b1)); ea, eb = edges(ga), edges(gb); print(f"{'part':12} {'off':>5} {'match':>6} {'sharp':>6} {'text':>5} {'light':>6}   worst places (u, v: shift)")
    for n in want:
        u0, v0, u1, v1 = PARTS[n]; s = np.s_[v0:v1, u0:u1]; o = off(ea[s], eb[s]); good = [q for q in o if q[4] > .35]; d = np.median([np.hypot(q[2], q[3]) for q in good]) if good else np.nan; m = np.mean([q[4] for q in o]) if o else np.nan; L = lambda g: cv2.Laplacian(g, cv2.CV_32F).std(); P = lambda g: (g - cv2.GaussianBlur(g, (0, 0), 4)).clip(0).mean(); w = sorted(good, key=lambda q: -np.hypot(q[2], q[3]))[:4]
        print(f"{n:12} {d:5.1f} {m:6.2f} {L(gb[s]) / L(ga[s]):6.2f} {P(gb[s]) / P(ga[s]):5.2f} {gb[s].mean() - ga[s].mean():6.1f}   " + ' '.join(f"({q[0] + u0},{q[1] + v0}: {q[2]:+d},{q[3]:+d})" for q in w))
        z = max(2, min(5, int(950 / (u1 - u0)))); size = ((u1 - u0) * z, (v1 - v0) * z); a = cv2.resize(A[s], size, interpolation=cv2.INTER_CUBIC); c = B[int(v0 * k):int(v1 * k), int(u0 * k):int(u1 * k)]; c = cv2.resize(c, size, interpolation=cv2.INTER_CUBIC if k < z else cv2.INTER_AREA); e = np.dstack([ea[s] * 255, ea[s] * 130 + eb[s] * 125, eb[s] * 255]).clip(0, 255).astype(np.uint8); e = cv2.resize(e, size, interpolation=cv2.INTER_LINEAR); g = np.full((size[1], 8, 3), 255, np.uint8); wide = size[0] > size[1] * 1.3
        im = np.hstack([a, g, c]) if '--edges' not in sys.argv else np.hstack([a, g, c, g, e]); cv2.imwrite(f'{O}/{n}.png', np.vstack([a, np.full((8, size[0], 3), 255, np.uint8), c]) if wide else im); cv2.imwrite(f'{O}/{n}_edges.png', e)


if __name__ == '__main__': main()
