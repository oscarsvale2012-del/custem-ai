// Motion Cam: finding moving things, boxes that fade 5 s after they stop, meters from a person's size, colors and the beep.
const assert = require("assert");
const M = require("../renderer/motioncam");

let passed = 0, failed = 0;
function test(name, fn) {
  try { fn(); passed++; console.log("  ✓", name); }
  catch (e) { failed++; console.log("  ✗", name, "\n     ", e.message); }
}
const W = 40, H = 30;
const frame = (rects, bg = 50, fg = 200) => { // gray picture with bright squares
  const g = new Uint8Array(W * H).fill(bg);
  for (const [x, y, w, h] of rects) for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) g[j * W + i] = fg;
  return g;
};

console.log("Motion Cam");

test("a still picture has no motion; a square that appears is one blob", () => {
  const grid = new M.MotionGrid(W, H);
  grid.update(frame([])); assert.equal(M.findBlobs(grid.update(frame([])).mask, W, H).length, 0);
  const blobs = M.findBlobs(grid.update(frame([[10, 5, 6, 8]])).mask, W, H);
  assert.equal(blobs.length, 1);
  const b = blobs[0];
  assert(Math.abs(b.x - 10) <= 1 && Math.abs(b.y - 5) <= 1 && Math.abs(b.w - 6) <= 2 && Math.abs(b.h - 8) <= 2, JSON.stringify(b));
});

test("grainy camera noise everywhere is not motion, but a real thing in the noise is", () => {
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const noisy = (rects) => { const g = frame(rects); for (let i = 0; i < g.length; i++) g[i] = Math.max(0, Math.min(255, g[i] + (rnd() - 0.5) * 30)); return g; };
  const grid = new M.MotionGrid(W, H);
  let n = 0; for (let i = 0; i < 40; i++) n += M.findBlobs(grid.update(noisy([])).mask, W, H, { minArea: 6 }).length;
  assert(n <= 2, `noise made ${n} blobs`);
  const b = M.findBlobs(grid.update(noisy([[15, 10, 8, 8]])).mask, W, H, { minArea: 6 });
  assert.equal(b.length, 1);
});

test("a slow thing is still found, and the whole moving thing is filled in", () => {
  const grid = new M.MotionGrid(W, H); grid.update(frame([])); grid.update(frame([]));
  let r; for (let x = 5; x < 12; x++) r = grid.update(frame([[x, 8, 10, 10]]));
  const b = M.findBlobs(r.mask, W, H);
  assert.equal(b.length, 1); assert(b[0].w >= 8 && b[0].h >= 9, JSON.stringify(b[0]));
});

test("two things far apart are two blobs, a thing with a gap is one", () => {
  const mask = new Uint8Array(W * H);
  const put = (x, y, w, h) => { for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) mask[j * W + i] = 1; };
  put(2, 2, 4, 4); put(30, 20, 5, 5);
  assert.equal(M.findBlobs(mask, W, H).length, 2);
  put(7, 2, 4, 4); // 1 pixel gap from the first one
  const b = M.findBlobs(mask, W, H, { gap: 2 });
  assert.equal(b.length, 2); assert(b.some((x) => x.x === 2 && x.w === 9));
});

test("tiny specks (camera noise) are ignored", () => {
  const mask = new Uint8Array(W * H); mask[5 * W + 5] = 1; mask[20 * W + 33] = 1;
  assert.equal(M.findBlobs(mask, W, H, { minArea: 6 }).length, 0);
});

test("lights turning on / the camera re-exposing (the whole picture changes) isn't motion", () => {
  const grid = new M.MotionGrid(W, H); grid.update(frame([])); grid.update(frame([]));
  assert.equal(M.findBlobs(grid.update(frame([], 180)).mask, W, H).length, 0, "brighter");
  const mixed = frame([]); for (let i = 0; i < mixed.length; i++) mixed[i] = i % 3 ? 220 : 10; // everything changes differently
  assert.equal(M.findBlobs(grid.update(mixed).mask, W, H).length, 0, "everything at once");
});

test("a thing that stops stops counting as moving right away", () => {
  const grid = new M.MotionGrid(W, H); grid.update(frame([])); grid.update(frame([]));
  for (let x = 5; x < 10; x++) grid.update(frame([[x, 5, 6, 8]]));
  const n = [0, 1, 2].map(() => M.findBlobs(grid.update(frame([[9, 5, 6, 8]])).mask, W, H).length);
  assert.equal(n[2], 0, "still after 3 frames: " + n);
});

test("a moving thing keeps the same box while it moves", () => {
  const t = new M.MotionTracker();
  let out;
  for (let i = 0; i < 10; i++) out = t.update([{ x: 100 + i * 8, y: 50, w: 60, h: 120 }], i * 33);
  assert.equal(out.length, 1); assert.equal(out[0].id, 1); assert.equal(out[0].alpha, 1); assert(out[0].moving);
  assert(out[0].box.x > 150, "the box followed it");
});

test("when it stops, the box fades out over 5 seconds and then goes away", () => {
  const t = new M.MotionTracker();
  t.update([{ x: 10, y: 10, w: 50, h: 50 }], -33); t.update([{ x: 10, y: 10, w: 50, h: 50 }], 0);
  const at = (ms) => t.update([], ms)[0];
  assert.equal(at(200).alpha, 1, "still counts as moving for a moment");
  assert.equal(at(300).moving, false);
  const a1 = at(1250).alpha, a2 = at(2750).alpha, a3 = at(4750).alpha;
  assert(a1 < 1 && a1 > a2 && a2 > a3 && a3 > 0, `fading: ${a1} ${a2} ${a3}`);
  assert(Math.abs(at(2750).alpha - 0.5) < 0.01, "half way at 2.5 s");
  assert.equal(t.update([], 5300).length, 0, "gone after 5 s");
});

test("if it moves again while fading, the box comes back", () => {
  const t = new M.MotionTracker();
  t.update([{ x: 10, y: 10, w: 50, h: 50 }], -33); t.update([{ x: 10, y: 10, w: 50, h: 50 }], 0);
  assert(t.update([], 3000)[0].alpha < 1);
  const out = t.update([{ x: 14, y: 10, w: 50, h: 50 }], 3100);
  assert.equal(out.length, 1); assert.equal(out[0].id, 1); assert.equal(out[0].alpha, 1);
});

test("two things get two boxes; boxes that grow into each other become one", () => {
  const t = new M.MotionTracker();
  t.update([{ x: 0, y: 0, w: 40, h: 40 }, { x: 200, y: 0, w: 40, h: 40 }], -33);
  let out = t.update([{ x: 0, y: 0, w: 40, h: 40 }, { x: 200, y: 0, w: 40, h: 40 }], 0);
  assert.equal(out.length, 2);
  out = t.update([{ x: 0, y: 0, w: 40, h: 40 }, { x: 30, y: 0, w: 40, h: 40 }], 33); // the second one came close
  out = t.update([{ x: 0, y: 0, w: 40, h: 40 }, { x: 30, y: 0, w: 40, h: 40 }], 50);
  for (let i = 2; i < 6; i++) out = t.update([{ x: 0, y: 0, w: 70, h: 40 }], i * 33); // now they move as one
  assert.equal(out.length, 2, "the far one's old box is still fading");
  const near = out.filter((b) => b.box.x < 100);
  assert.equal(near.length, 1, "one box for the joined thing"); assert(near[0].box.w > 60);
});

test("a one-frame flicker never gets a box", () => {
  const t = new M.MotionTracker();
  assert.equal(t.update([{ x: 10, y: 10, w: 20, h: 20 }], 0).length, 0);
  assert.equal(t.update([], 33).length, 0); assert.equal(t.update([], 600).length, 0); assert.equal(t.tracks.length, 0);
});

test("boxes that touch become one; a moving arm gets a box around the whole person", () => {
  const m = M.mergeBoxes([{ x: 0, y: 0, w: 10, h: 10 }, { x: 12, y: 0, w: 10, h: 10 }, { x: 100, y: 100, w: 5, h: 5 }], 3);
  assert.equal(m.length, 2); assert(m.some((b) => b.x === 0 && b.w === 22));
  const person = { x: 100, y: 50, w: 120, h: 300 };
  const s = M.snapToPeople([{ x: 190, y: 120, w: 25, h: 40 }, { x: 400, y: 10, w: 30, h: 30 }], [person]);
  assert.equal(s.length, 2);
  const pb = s.find((b) => b.person === 0); assert(pb && pb.w > 120 && pb.h > 300 && pb.x < 100);
  assert(s.some((b) => b.x === 400), "the thing not on a person keeps its own box");
});

// a person: shoulders 0.36 m, hips 0.26 m, body 0.48 m, ears 0.15 m — placed so that at 640 px / 68° they're `d` meters away
function person(d, { W = 640, H = 480, hfov = 68, turned = 1 } = {}) {
  const f = M.focalPx(W, hfov), px = (m) => (f * m) / d, lm = Array.from({ length: 33 }, () => ({ x: 0.5, y: 0.5, visibility: 0.99 }));
  const cx = 0.5, sy = 0.4;
  const set = (i, x, y) => { lm[i] = { x, y, visibility: 0.99 }; };
  set(11, cx - (px(0.36) * turned) / 2 / W, sy); set(12, cx + (px(0.36) * turned) / 2 / W, sy);
  set(23, cx - (px(0.26) * turned) / 2 / W, sy + px(0.48) / H); set(24, cx + (px(0.26) * turned) / 2 / W, sy + px(0.48) / H);
  set(7, cx - (px(0.15) * turned) / 2 / W, sy - px(0.25) / H); set(8, cx + (px(0.15) * turned) / 2 / W, sy - px(0.25) / H);
  return lm;
}

test("meters from a person's size (and turning sideways doesn't make them look farther)", () => {
  for (const d of [0.8, 2, 3.5]) {
    assert(Math.abs(M.personDistance(person(d), 640, 480) - d) < 0.05, `at ${d} m`);
    assert(Math.abs(M.personDistance(person(d, { turned: 0.4 }), 640, 480) - d) < 0.05, `turned at ${d} m`);
  }
  assert(M.personDistance(person(2), 640, 480) < M.personDistance(person(3), 640, 480));
});

test("calibration scale, unknown when the body isn't visible", () => {
  assert(Math.abs(M.personDistance(person(2), 640, 480, { scale: 1.25 }) - 2.5) < 0.06);
  const hidden = person(2).map((p) => ({ ...p, visibility: 0.1 }));
  assert.equal(M.personDistance(hidden, 640, 480), null);
  assert.equal(M.personDistance(null, 640, 480), null);
});

test("floor guess: lower in the picture = closer; above the middle = unknown", () => {
  const a = M.groundDistance(400, 640, 480), b = M.groundDistance(300, 640, 480);
  assert(a < b, `${a} < ${b}`);
  assert.equal(M.groundDistance(200, 640, 480), null);
  assert.equal(M.groundDistance(479, 640, 480), null, "cut off at the bottom edge");
});

test("colors: red when close, yellow in the middle, green when far", () => {
  const [r1, g1] = M.distanceRgb(0.3), [r2, g2] = M.distanceRgb(2.25), [r3, g3] = M.distanceRgb(6);
  assert(r1 > 200 && g1 < 40, "close is red"); assert(r2 > 200 && g2 > 200, "middle is yellow"); assert(r3 < 40 && g3 > 200, "far is green");
  assert.match(M.distanceColor(1), /^rgb\(\d+,\d+,\d+\)$/);
  assert.equal(M.meters(2.34), "about 2.3 m"); assert.equal(M.meters(12.4), "about 12 m"); assert.equal(M.meters(null), "");
});

test("tone: low hum when nothing's near, higher and higher the closer it gets, over a huge range", () => {
  assert.equal(M.pitchFor(null, 6), M.TONE_LOW); assert.equal(M.pitchFor(7, 6), M.TONE_LOW);
  const f = [9, 6, 4, 2, 1, 0.5, 0.2].map((d) => M.pitchFor(d, 10));
  for (let i = 1; i < f.length; i++) assert(f[i] > f[i - 1], "goes up: " + f.map(Math.round));
  assert(Math.abs(M.pitchFor(0.2, 10) - M.TONE_HIGH) < 1, "top at right in front");
  assert(M.TONE_HIGH / M.TONE_LOW >= 32, "at least 5 octaves of range");
  // musical steps: the same distance step closer is the same jump up (ratio)
  const r1 = M.pitchFor(4, 10) / M.pitchFor(5, 10), r2 = M.pitchFor(2, 10) / M.pitchFor(3, 10);
  assert(Math.abs(r1 - r2) < 1e-9);
});

test("people's meters are smoothed between frames", () => {
  const s = new M.PeopleSmoother(0.3);
  s.update([{ cx: 0.5, cy: 0.5, d: 2 }]);
  const out = s.update([{ cx: 0.52, cy: 0.5, d: 3 }]);
  assert(Math.abs(out[0].d - 2.3) < 1e-9);
  assert.equal(s.update([{ cx: 0.1, cy: 0.1, d: 4 }])[0].d, 4, "someone new isn't mixed with someone else");
});

/* night vision */
const dark = (n, base, noise, rnd, spot) => { // a dark grainy picture (rgba), with an optional slightly brighter spot
  const px = new Uint8ClampedArray(n * 4);
  for (let i = 0; i < n; i++) { const v = base + (spot && spot(i) ? 6 : 0) + (rnd() - 0.5) * noise; px[i * 4] = px[i * 4 + 1] = px[i * 4 + 2] = v; px[i * 4 + 3] = 255; }
  return px;
};
const lum = (px, i) => (px[i * 4] * 77 + px[i * 4 + 1] * 150 + px[i * 4 + 2] * 29) / 256;

test("night: a very dark picture is boosted so you can see it", () => {
  let seed = 3; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const nv = new M.NightVision(), n = 40 * 30, spot = (i) => i % 40 < 20;
  let px, r; for (let k = 0; k < 20; k++) { px = dark(n, 8, 4, rnd, spot); r = nv.process(px, n, "night"); }
  assert(r.gain > 5 && r.gain <= M.MAX_GAIN + 0.01, "gain " + r.gain); assert(r.light < 15);
  let a = 0, b = 0; for (let i = 0; i < n; i++) (spot(i) ? (a += lum(px, i)) : (b += lum(px, i)));
  assert(a / (n / 2) - b / (n / 2) > 60, "the slightly brighter half now clearly stands out: " + Math.round(a / (n / 2)) + " vs " + Math.round(b / (n / 2)));
  assert(px[1] >= px[0] && px[1] >= px[2], "green like goggles");
});

test("night: stacking frames wipes out the grain", () => {
  let seed = 5; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const n = 40 * 30, spread = (px) => { let m = 0, v = 0; for (let i = 0; i < n; i++) m += lum(px, i); m /= n; for (let i = 0; i < n; i++) v += (lum(px, i) - m) ** 2; return Math.sqrt(v / n); };
  const nv1 = new M.NightVision({ stack: 1 }), nv2 = new M.NightVision();
  let p1, p2;
  for (let k = 0; k < 30; k++) { seed = 5 + k; p1 = dark(n, 60, 16, rnd); nv1.process(p1, n, "night"); seed = 5 + k; p2 = dark(n, 60, 16, rnd); nv2.process(p2, n, "night"); }
  const s1 = spread(p1), s2 = spread(p2);
  assert(s2 < s1 * 0.6, "grain " + s2.toFixed(1) + " vs " + s1.toFixed(1));
});

test("heat look: black → purple → red → yellow → white", () => {
  const L = M.HEAT_LUT, c = (v) => [L[v * 3], L[v * 3 + 1], L[v * 3 + 2]];
  assert(c(0).every((x) => x < 20)); assert.deepEqual(c(255), [255, 255, 255]);
  const sum = (v) => c(v).reduce((a, b) => a + b, 0);
  for (let v = 10; v < 256; v += 10) assert(sum(v) >= sum(v - 10) - 30, "gets brighter at " + v);
  const [r, g, b] = c(Math.round(0.2 * 255)); assert(b > g && r > g, "purple low");
});

console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
