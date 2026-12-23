"""All sounds are made from scratch (noise and ringing metal), so there is nothing to license.
python sounds.py out_dir            -> one wav per event and gun, for the game
track(events, segs, duration)       -> the sound track of the preview"""
import numpy as np, sys, os, wave
from scipy.signal import butter, sosfilt, fftconvolve
SR = 44100
rng = np.random.default_rng(5)


def band(x, lo, hi, o=2):
    s = butter(o, [max(lo, 10) / SR * 2, min(hi, SR * .49) / SR * 2], 'band', output='sos')
    return sosfilt(s, x)


def env(n, a, d):
    t = np.arange(n) / SR
    return (1 - np.exp(-t / a)) * np.exp(-t / d)


def noise(d, lo, hi, a=.0006, dec=.02):
    n = int(d * SR)
    x = band(rng.normal(size=n), lo, hi) * env(n, a, dec)
    return x / (np.abs(x).max() + 1e-9)


def ring(d, fs, dec, a=.0004):
    n = int(d * SR); t = np.arange(n) / SR
    x = sum(w * np.sin(6.2832 * f * t + p) * np.exp(-t / (dec * k)) for (f, w, k), p in zip(fs, rng.uniform(0, 6, len(fs))))
    return x * (1 - np.exp(-t / a)) / sum(w for _, w, _ in fs)


def mixd(d, *layers):
    out = np.zeros(int(d * SR))
    for t, g, x in layers:
        i = int(t * SR); n = min(len(x), len(out) - i)
        out[i:i + n] += g * x[:n]
    return out


M1 = [(1830, 1, 1), (2710, .8, .8), (4120, .6, .6), (6350, .4, .4), (8900, .2, .3)]      # aluminium receiver
M2 = [(940, 1, 1), (1560, .7, .8), (2480, .5, .6), (3900, .3, .4)]                          # polymer magazine
clack = lambda g=1, dec=.018: mixd(.25, (0, .6 * g, noise(.12, 1200, 9000, dec=.006)), (0, .5 * g, ring(.2, M1, dec)), (0, .5 * g, noise(.12, 180, 900, dec=.014)))


def shot():
    return mixd(.6, (0, 1.0, noise(.4, 350, 5200, .0003, .020)), (0, .9, noise(.4, 60, 420, .0008, .038)), (.002, .35, noise(.5, 1500, 7500, .004, .07)), (.030, .28, clack()), (.062, .34, clack(1, .022)))


SOUNDS = {
    'shot': shot,
    'mag_release': lambda: mixd(.3, (0, .5, clack(.6, .008)), (.012, .25, noise(.1, 2500, 9000, dec=.005))),
    'mag_out': lambda: mixd(.5, (0, .5, noise(.35, 700, 4200, .03, .055)), (.02, .30, ring(.2, M2, .02)), (.09, .25, noise(.2, 1800, 6500, .02, .03))),
    'mag_touch': lambda: mixd(.3, (0, .45, noise(.1, 900, 5000, dec=.008)), (0, .4, ring(.15, M2, .016)), (.07, .30, noise(.1, 1100, 5200, dec=.010))),
    'mag_seat': lambda: mixd(.5, (0, .35, noise(.12, 900, 4200, .02, .03)), (.028, .9, clack(1, .022)), (.028, .6, noise(.2, 90, 500, dec=.03)), (.050, .3, ring(.2, M1, .03))),
    'slap': lambda: mixd(.4, (0, .8, noise(.2, 120, 1400, dec=.022)), (0, .35, noise(.1, 1500, 6000, dec=.006)), (.004, .25, ring(.2, M2, .02))),
    'charge_back': lambda: mixd(.45, (0, .45, noise(.25, 1100, 6500, .05, .06)), (.02, .30, ring(.2, M2, .02)), (.13, .8, clack(.9, .02)), (.13, .4, noise(.15, 150, 900, dec=.02))),
    'bolt_release': lambda: mixd(.5, (0, .4, clack(.7, .01)), (.034, 1.0, clack(1.2, .03)), (.034, .5, noise(.2, 120, 700, dec=.025))),
    'cloth': lambda: mixd(.8, (0, .5, noise(.6, 500, 5200, .09, .12)), (.18, .3, noise(.5, 800, 6500, .06, .08)), (.30, .22, ring(.2, M1, .012))),
    'grip_snap': lambda: mixd(.4, (0, .8, clack(1, .014)), (0, .4, noise(.1, 2500, 9500, dec=.005)), (.004, .35, ring(.2, M2, .014))),
    'grab': lambda: mixd(.3, (0, .6, noise(.15, 200, 2200, .003, .018)), (.01, .2, ring(.1, M2, .010))),
    'shoulder': lambda: mixd(.4, (0, .7, noise(.25, 90, 900, .006, .035)), (.02, .3, noise(.3, 900, 4500, .02, .04)), (.03, .16, ring(.2, M1, .014))),
}
M3 = [(2350, 1, 1), (3480, .8, .8), (5230, .6, .6), (7900, .3, .4)]                         # steel slide


def magnum():
    """unsuppressed .50: a crack that overloads, a long low push, the slide on top"""
    x = mixd(1.1, (0, 1.6, noise(.5, 700, 9500, .0002, .016)), (0, 1.8, noise(.6, 45, 330, .0012, .075)), (.004, .9, noise(.9, 250, 3200, .006, .13)), (.034, .22, clack(1, .02)), (.104, .30, clack(1.1, .03)))
    return np.tanh(x * 1.6)


PISTOL = dict(SOUNDS, shot=magnum,
              slide_back=lambda: mixd(.4, (0, .45, noise(.2, 900, 6000, .05, .05)), (.10, .8, clack(1.1, .02)), (.10, .3, ring(.2, M3, .03))),
              slide_forward=lambda: mixd(.5, (0, 1.0, clack(1.3, .03)), (0, .5, noise(.2, 110, 650, dec=.03)), (.003, .35, ring(.3, M3, .045))))
for k_ in ('slap', 'charge_back', 'bolt_release', 'grip_snap'):
    del PISTOL[k_]
LOUD = dict(charge_back=.50, slide_back=.42, slide_forward=.62, shot=1.0, mag_release=.30, mag_out=.34, mag_touch=.28, mag_seat=.55, slap=.42, bolt_release=.6, cloth=.24, grip_snap=.42, grab=.26, shoulder=.28)


def step(hard):
    return mixd(.4, (0, .9, noise(.2, 55, 320, .002, .028 + .01 * hard)), (.004, .30 + .25 * hard, noise(.2, 900, 5200, .003, .016)), (.055, .20, noise(.25, 1500, 7000, .015, .035)))


def save(p, x):
    x = np.clip(x, -1, 1)
    with wave.open(p, 'wb') as w:
        w.setnchannels(1 if x.ndim == 1 else 2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32000).astype('<i2').tobytes())


def track(events, segs, dur, bank=SOUNDS):
    n = int((dur + .6) * SR)
    dry, near = np.zeros(n), np.zeros(n)

    def put(t, x, g, bus):
        i = int(t * SR); k = min(len(x), n - i)
        if k > 0:
            bus[i:i + k] += g * x[:k]
    for t, e in events:
        if e in bank:
            put(t, bank[e](), LOUD[e], dry)
    for t in [t for t, e in events if e == 'shot']:            # brass on concrete
        for k, q in enumerate((.62, .80, .93, 1.01)):
            put(t + q + rng.uniform(-.04, .04), ring(.3, [(5200 + 300 * k, 1, 1), (7400, .6, .7), (9800, .4, .5)], .035), .09 * .6 ** k, dry)
    f = dict(Walk=(.92, .30, .1), Run=(1.36, .52, .5), Sprint=(1.62, .75, 1))
    for name, t0, d in segs:
        if name in f:
            hz, g, h = f[name]; i = 0
            while (i + .62) / (2 * hz) < d:
                put(t0 + (i + .62) / (2 * hz), step(h), g * rng.uniform(.8, 1.1), dry)
                put(t0 + (i + .62) / (2 * hz) + .02, noise(.3, 900, 5000, .03, .05), g * .16, near)          # gear rattles along
                i += 1
    # the corridor: early reflections and a dull tail
    m = int(1.3 * SR); t = np.arange(m) / SR
    ir = band(rng.normal(size=m), 120, 3600) * np.exp(-t / .26) * (1 - np.exp(-t / .012)); ir /= np.sqrt((ir ** 2).sum())
    L_ = dry + .30 * fftconvolve(dry, ir)[:n]; ir2 = np.roll(ir, 311)
    R_ = dry + .30 * fftconvolve(dry, ir2)[:n]
    # breathing gets heavier with the running
    tt = np.arange(n) / SR
    eff = np.zeros(n)
    for name, t0, d in segs:
        eff[int(t0 * SR):int((t0 + d) * SR)] = dict(Run=.6, Sprint=1).get(name, .12)
    a = np.exp(-1 / (1.6 * SR)); from scipy.signal import lfilter
    eff = lfilter([1 - a], [1, -a], eff)
    ph = np.cumsum(.30 + .55 * eff) / SR
    br = band(rng.normal(size=n), 500, 2600) * np.clip(np.sin(6.2832 * ph), 0, 1) ** 1.5 + .7 * band(rng.normal(size=n), 900, 3800) * np.clip(-np.sin(6.2832 * ph), 0, 1) ** 2
    near += br * (.010 + .055 * eff)
    amb = band(rng.normal(size=n), 40, 260) * .035 * (1 + .4 * np.sin(6.2832 * .13 * tt)) + band(rng.normal(size=n), 300, 1500) * .004
    x = np.stack([L_ + near + amb, R_ + near + np.roll(amb, 900)], -1)
    x = band(x.T, 70, 11000, 1).T                               # small microphone
    x = np.tanh(x * 1.5) / 1.1                                 # and it overloads a little on the shots
    return x / np.abs(x).max() * .92


if __name__ == '__main__':
    for name, bank in (('AR15', SOUNDS), ('Deagle', PISTOL)):
        os.makedirs(os.path.join(sys.argv[1], name), exist_ok=True)
        for k, f in bank.items():
            x = f(); save(os.path.join(sys.argv[1], name, k + '.wav'), x / np.abs(x).max() * .9)
    print(len(SOUNDS), '+', len(PISTOL), 'sounds')
