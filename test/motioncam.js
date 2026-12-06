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
  assert.deepEqual([blobs[0].x, blobs[0].y, blobs[0].w, blobs[0].h], [10, 5, 6, 8]);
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

test("lights turning on (the whole picture changes) isn't motion", () => {
  const grid = new M.MotionGrid(W, H); grid.update(frame([]));
  const r = grid.update(frame([], 180));
  assert(r.light); assert.equal(M.findBlobs(r.mask, W, H).length, 0);
});

test("a thing that stops melts into the background", () => {
  const grid = new M.MotionGrid(W, H); grid.update(frame([]));
  let n = 0; for (let i = 0; i < 60; i++) n = M.findBlobs(grid.update(frame([[10, 5, 6, 8]])).mask, W, H).length;
  assert.equal(n, 0);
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
  t.update([{ x: 10, y: 10, w: 50, h: 50 }], 0);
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
  t.update([{ x: 10, y: 10, w: 50, h: 50 }], 0);
  assert(t.update([], 3000)[0].alpha < 1);
  const out = t.update([{ x: 14, y: 10, w: 50, h: 50 }], 3100);
  assert.equal(out.length, 1); assert.equal(out[0].id, 1); assert.equal(out[0].alpha, 1);
});

test("two things get two boxes; boxes that grow into each other become one", () => {
  const t = new M.MotionTracker();
  let out = t.update([{ x: 0, y: 0, w: 40, h: 40 }, { x: 200, y: 0, w: 40, h: 40 }], 0);
  assert.equal(out.length, 2);
  out = t.update([{ x: 0, y: 0, w: 40, h: 40 }, { x: 30, y: 0, w: 40, h: 40 }], 33); // the second one came close
  for (let i = 2; i < 6; i++) out = t.update([{ x: 0, y: 0, w: 70, h: 40 }], i * 33); // now they move as one
  assert.equal(out.length, 2, "the far one's old box is still fading");
  const near = out.filter((b) => b.box.x < 100);
  assert.equal(near.length, 1, "one box for the joined thing"); assert(near[0].box.w > 60);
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

test("beep: silent far away, higher and faster the closer it gets", () => {
  assert.equal(M.beepFor(2.5, 2), null); assert.equal(M.beepFor(null, 2), null);
  const far = M.beepFor(1.9, 2), mid = M.beepFor(1, 2), close = M.beepFor(0.4, 2);
  assert(close.freq > mid.freq && mid.freq > far.freq, "pitch goes up");
  assert(close.every < mid.every && mid.every < far.every, "beeps come faster");
  assert(close.freq <= 2800 && far.freq >= 1000 && close.every >= 90, "stays in a sane range");
});

test("people's meters are smoothed between frames", () => {
  const s = new M.PeopleSmoother(0.3);
  s.update([{ cx: 0.5, cy: 0.5, d: 2 }]);
  const out = s.update([{ cx: 0.52, cy: 0.5, d: 3 }]);
  assert(Math.abs(out[0].d - 2.3) < 1e-9);
  assert.equal(s.update([{ cx: 0.1, cy: 0.1, d: 4 }])[0].d, 4, "someone new isn't mixed with someone else");
});

console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
