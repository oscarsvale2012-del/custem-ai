"""python sound.py out.wav    sound of the film, made from numbers (only for the video, not for Roblox)"""
import numpy as np, sys, wave
from scipy.signal import butter, sosfilt, fftconvolve
from shots import LEN, FPS, spin, FIRE
SR = 44100; ORDER = 'ABCDEF'; ST = {k: sum(LEN[j] for j in ORDER[:i]) / FPS for i, k in enumerate(ORDER)}; N = int(SR * (sum(LEN.values()) / FPS + .2)); r = np.random.default_rng(3); out = np.zeros((N, 2))
def flt(x, kind, f, o=2): return sosfilt(butter(o, np.array(f) / (SR / 2), kind, output='sos'), x)
def noise(t): return r.standard_normal(int(SR * t))
def brown(t): x = np.cumsum(noise(t)); x = flt(x, 'highpass', 22); return x / np.abs(x).max()
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def put(x, t, g=1., pan=0.): i = int(t * SR); x = x[:max(0, N - i)]; out[i:i + len(x), 0] += x * g * (1 - max(0, pan)); out[i:i + len(x), 1] += x * g * (1 + min(0, pan))
def fade(x, a=.03, b=.05): n, m = int(a * SR), int(b * SR); x = x.copy(); x[:n] *= np.linspace(0, 1, n); x[-m:] *= np.linspace(1, 0, m); return x
def norm(x): return x / (np.abs(x).max() + 1e-9)
def roar(t, lo=70, hi=900, crack=.5): x = norm(flt(brown(t), 'lowpass', hi)) * .8 + norm(flt(noise(t), 'bandpass', (lo, hi))) * .5; k = np.maximum(0, flt(noise(t), 'lowpass', 90)); k = norm(k) ** 1.5; return norm(x * (1 - crack + crack * 2.2 * k))
def tone(t, f, a=.1): n = int(SR * t); return sum(np.sin(2 * np.pi * np.cumsum(np.full(n, q) * (1 + .002 * flt(noise(t), 'lowpass', 6)[:n])) / SR) * w for q, w in f) * a
def boom(t, size=1., near=1.): x = norm(flt(noise(t), 'lowpass', 130 / size)) * env(int(SR * t), .006, .55 * size) + norm(flt(brown(t), 'lowpass', 420)) * env(int(SR * t), .02, .9 * size) * .8 + norm(flt(noise(t), 'bandpass', (300, 3500))) * env(int(SR * t), .002, .10 * size) * .5 * near; q = np.arange(int(SR * t)) / SR; x += np.sin(2 * np.pi * (38 / size * q + 26 * (1 - np.exp(-q * 9)) / 9)) * np.exp(-q / (.5 * size)) * .9; return norm(np.tanh(x * 1.8))
def brrrt(t, rate=100):
    n = int(SR * t); x = np.zeros(n + SR); s0 = norm(flt(noise(.05), 'bandpass', (90, 5200))) * env(int(SR * .05), .0004, .0065) + norm(flt(noise(.05), 'lowpass', 240)) * env(int(SR * .05), .001, .013) * .9
    for i in range(int(t * rate)): p = int((i + r.normal(0, .03)) / rate * SR); p = max(0, p); x[p:p + len(s0)] += s0 * r.uniform(.8, 1.15)
    x = x[:n + int(.3 * SR)]; rv = noise(.35) * env(int(SR * .35), .001, .07); x = x + fftconvolve(x, rv)[:len(x)] * .035; return norm(np.tanh(norm(x) * 2.4))
# A: fly-by
t = LEN['A'] / FPS; q = np.linspace(0, t, int(SR * t)); g = .22 + .78 * np.exp(-((q - 1.95) / .95) ** 2) + .25 * (q > 1.95) * np.exp(-(q - 1.95) / 2); put(fade(roar(t, 60, 1500) * g), ST['A'], .85, .1); put(fade(tone(t, ((2350, 1), (3120, .5), (4700, .3))) * np.exp(-((q - 1.35) / .6) ** 2)), ST['A'], .5)
# B: gun close
t = LEN['B'] / FPS; put(fade(roar(t, 60, 700, .3)), ST['B'], .30); put(norm(flt(noise(.09), 'bandpass', (300, 2600))) * env(int(SR * .09), .001, .02), ST['B'] + 1 / FPS, .35); put(norm(flt(noise(.07), 'lowpass', 900)) * env(int(SR * .07), .001, .015), ST['B'] + 11 / FPS, .4)
n = int(SR * 2.3); f_ = np.interp(np.arange(n) / SR, [0, .4, 1.9, 2.3], [90, 640, 640, 240]); w = np.sin(2 * np.pi * np.cumsum(f_) / SR) * .6 + np.sin(4 * np.pi * np.cumsum(f_) / SR) * .3; put(fade(w, .05, .3), ST['B'] + 8 / FPS, .10); put(brrrt((54 - 17) / FPS), ST['B'] + 17 / FPS, .95)
# C: inside the cockpit: everything duller
t = LEN['C'] / FPS; put(fade(flt(roar(t, 50, 420, .2), 'lowpass', 500)), ST['C'], .42); put(flt(brrrt((54 - 17) / FPS), 'lowpass', 900), ST['C'] + 17 / FPS, 1.0); put(boom(1.4, 1.1, .2), ST['C'] + 41 / FPS, .45)
for a in (.05, 1.95): x = norm(flt(noise(.62), 'bandpass', (420, 1900))) * np.sin(np.linspace(0, np.pi, int(SR * .62))) ** 1.5; put(x, ST['C'] + a, .10)
# D: missile
t = LEN['D'] / FPS; put(fade(roar(t, 60, 800, .3)), ST['D'], .30); x = (norm(flt(noise(2.9), 'bandpass', (160, 6500))) * .8 + norm(flt(brown(2.9), 'lowpass', 500)) * .7) * env(int(SR * 2.9), .012, .62); k = norm(np.maximum(0, flt(noise(2.9), 'lowpass', 140))); put(norm(x * (.5 + k)), ST['D'] + FIRE / FPS, .95, -.1); put(boom(.5, .5), ST['D'] + FIRE / FPS, .55); put(boom(1.5, 1.3, .1), ST['D'] + (FIRE + 50) / FPS, .5)
# E: bombs let go
t = LEN['E'] / FPS; put(fade(roar(t, 60, 900, .35)), ST['E'], .42)
for f, p in ((9, -.2), (24, .2)): c = norm(flt(noise(.16), 'bandpass', (120, 1800))) * env(int(SR * .16), .001, .03) + np.sin(2 * np.pi * 95 * np.arange(int(SR * .16)) / SR) * env(int(SR * .16), .001, .05); put(norm(c), ST['E'] + f / FPS, .75, p)
q = np.arange(int(SR * 1.6)) / SR; put(np.sin(2 * np.pi * np.cumsum(1500 - 420 * q) / SR) * np.minimum(1, q) * .5, ST['E'] + .7, .05)
# F: ground, the sound needs time to get here
t = LEN['F'] / FPS; put(fade(flt(brown(t), 'lowpass', 300)), ST['F'], .10); put(boom(3.4, 1.9), ST['F'] + 33 / FPS, 1.); put(boom(2.6, 1.8), ST['F'] + 52 / FPS, .95)
for i in range(40): put(norm(flt(noise(.05), 'bandpass', (500, 4200))) * env(int(SR * .05), .001, .008), ST['F'] + r.uniform(2.2, 4.1), r.uniform(.01, .05), r.uniform(-.7, .7))
out = np.tanh(out * 1.15) * .92; w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(out, -1, 1) * 32700).astype('<i2').tobytes()); w.close(); print('seconds', N / SR, {k: round(v, 2) for k, v in ST.items()})
