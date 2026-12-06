/* VYRON Motion Cam: the PC's webcam with
   - motion boxes (anything that moves gets a box; when it stops, the box fades out over 5 seconds),
   - skeleton lines on people (MediaPipe Pose, shipped inside VYRON in renderer/vendor/mediapipe, runs on this PC),
   - Meter cam: about how far people/things are (red = close, green = far),
   - a proximity tone that plays the whole time and goes higher the closer something comes (6 octaves, up to 10 m).
   Everything runs locally. Nothing is recorded, saved or uploaded. The camera is only on while the page is open.
   One webcam can't really measure distance, so meters are an estimate from how big a person looks
   (shoulders, hips, body, head) or, for other things, from where they touch the floor.
   Works in the renderer (window.VMotion) and in Node for tests (module.exports). */
(function (root) {
  "use strict";
  const FADE_MS = 5000; // a stopped thing's box fades out over this long
  const STILL_MS = 250; // no motion for this long = it stopped
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));

  /* ---------------- motion: changed pixels → blobs → boxes ---------------- */

  /** Grow a w*h mask by r pixels (separable box dilation). */
  function grow(mask, w, h, r) {
    const row = new Uint8Array(w * h), out = new Uint8Array(w * h);
    for (let y = 0; y < h; y++) {
      let run = -1e9;
      for (let x = 0; x < w; x++) { if (mask[y * w + x]) run = x; if (x - run <= r) row[y * w + x] = 1; }
      run = 1e9;
      for (let x = w - 1; x >= 0; x--) { if (mask[y * w + x]) run = x; if (run - x <= r) row[y * w + x] = 1; }
    }
    for (let x = 0; x < w; x++) {
      let run = -1e9;
      for (let y = 0; y < h; y++) { if (row[y * w + x]) run = y; if (y - run <= r) out[y * w + x] = 1; }
      run = 1e9;
      for (let y = h - 1; y >= 0; y--) { if (row[y * w + x]) run = y; if (run - y <= r) out[y * w + x] = 1; }
    }
    return out;
  }
  /** Drop "on" pixels with fewer than 2 "on" neighbours (random noise specks), in place. */
  function despeckle(m, w, h) {
    const keep = new Uint8Array(w * h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const i = y * w + x; if (!m[i]) continue;
      let c = 0;
      for (let j = Math.max(0, y - 1); j <= Math.min(h - 1, y + 1); j++) for (let k = Math.max(0, x - 1); k <= Math.min(w - 1, x + 1); k++) c += m[j * w + k];
      keep[i] = c >= 3 ? 1 : 0; // itself + 2 neighbours
    }
    m.set(keep);
  }
  /** 3×3 blur: camera noise (single flickering pixels) stops looking like motion. */
  function blur3(g, w, h) {
    const o = new Float32Array(w * h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      let s = 0, n = 0;
      for (let j = Math.max(0, y - 1); j <= Math.min(h - 1, y + 1); j++) for (let i = Math.max(0, x - 1); i <= Math.min(w - 1, x + 1); i++) { s += g[j * w + i]; n++; }
      o[y * w + x] = s / n;
    }
    return o;
  }

  /** Finds what moves on a small gray picture. Two checks together:
      - "changed since a moment ago" (frame to frame) says something IS moving right now,
      - "different from the background" fills in the whole moving thing, not just its edges.
      So a moving thing gets one solid shape, and a thing that stops stops counting at once.
      The noise level is measured all the time, so a grainy (dark room) camera doesn't see motion everywhere,
      and the whole picture getting brighter/darker (camera re-exposing, lights) is cancelled out. */
  class MotionGrid {
    constructor(w, h, { minThreshold = 12, follow = 0.05, fill = 4 } = {}) {
      this.w = w; this.h = h; this.minThreshold = minThreshold; this.follow = follow; this.fill = fill;
      this.bg = null; this.prev = []; this.noise = 4; this.mask = new Uint8Array(w * h);
    }
    get threshold() { return Math.max(this.minThreshold, this.noise * 3.5); }
    /** gray: w*h brightness values. Returns { mask, changed (0..1), light (true = whole picture changed) }. */
    update(gray) {
      const { w, h } = this, n = w * h, m = this.mask, g = blur3(gray, w, h);
      if (!this.bg) { this.bg = Float32Array.from(g); this.prev = [g]; m.fill(0); return { mask: m, changed: 0, light: false }; }
      const mean = (a) => { let s = 0; for (let i = 0; i < n; i++) s += a[i]; return s / n; };
      const gm = mean(g), old = this.prev[0], shiftF = gm - mean(old), shiftB = gm - mean(this.bg);
      const T = this.threshold, fd = new Uint8Array(n);
      let quiet = 0, quietN = 0, fc = 0;
      for (let i = 0; i < n; i++) {
        const d = Math.abs(g[i] - old[i] - shiftF);
        if (d > T) { fd[i] = 1; fc++; } else { quiet += d; quietN++; }
      }
      if (quietN) this.noise += (quiet / quietN - this.noise) * 0.05; // how grainy the camera is
      const light = fc / n > 0.5; // the whole picture changed: lights, or the camera moved
      despeckle(fd, w, h); // single flickering pixels aren't things
      const near = grow(fd, w, h, this.fill);
      let c = 0;
      for (let i = 0; i < n; i++) {
        const bd = Math.abs(g[i] - this.bg[i] - shiftB) > T;
        m[i] = !light && (fd[i] || (bd && near[i])) ? 1 : 0; c += m[i];
        // the background learns the picture, but much slower where something is moving
        this.bg[i] += (g[i] - shiftB - this.bg[i]) * (light ? 0.5 : m[i] ? this.follow * 0.1 : this.follow);
      }
      if (light) for (let i = 0; i < n; i++) this.bg[i] = g[i];
      this.prev.push(g); if (this.prev.length > 2) this.prev.shift(); // compare with 2 frames back: slow things show up too
      return { mask: m, changed: c / n, light };
    }
  }
  /** RGBA pixels → gray (0..255). */
  function toGray(rgba, n) {
    const g = new Uint8Array(n);
    for (let i = 0, j = 0; i < n; i++, j += 4) g[i] = (rgba[j] * 77 + rgba[j + 1] * 150 + rgba[j + 2] * 29) >> 8;
    return g;
  }

  /** Connected groups of "on" pixels in a w*h mask → boxes { x, y, w, h, area } (in mask pixels).
      gap: pixels this close count as one thing (a moving arm with a few still pixels inside is still one blob). */
  function findBlobs(mask, w, h, { gap = 2, minArea = 6 } = {}) {
    const grown = grow(mask, w, h, gap);
    const seen = new Uint8Array(w * h), out = [], stack = [];
    for (let s = 0; s < w * h; s++) {
      if (!grown[s] || seen[s]) continue;
      let x0 = w, y0 = h, x1 = -1, y1 = -1, area = 0;
      seen[s] = 1; stack.push(s);
      while (stack.length) {
        const i = stack.pop(), x = i % w, y = (i - x) / w;
        if (mask[i]) { area++; if (x < x0) x0 = x; if (y < y0) y0 = y; if (x > x1) x1 = x; if (y > y1) y1 = y; }
        if (x > 0 && grown[i - 1] && !seen[i - 1]) { seen[i - 1] = 1; stack.push(i - 1); }
        if (x < w - 1 && grown[i + 1] && !seen[i + 1]) { seen[i + 1] = 1; stack.push(i + 1); }
        if (y > 0 && grown[i - w] && !seen[i - w]) { seen[i - w] = 1; stack.push(i - w); }
        if (y < h - 1 && grown[i + w] && !seen[i + w]) { seen[i + w] = 1; stack.push(i + w); }
      }
      if (area >= minArea) out.push({ x: x0, y: y0, w: x1 - x0 + 1, h: y1 - y0 + 1, area });
    }
    return out;
  }

  const iou = (a, b) => {
    const ix = Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)), iy = Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
    const i = ix * iy; return i ? i / (a.w * a.h + b.w * b.h - i) : 0;
  };
  /** How much of a is inside b (0..1). */
  const inside = (a, b) => {
    const ix = Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)), iy = Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));
    return a.w * a.h ? (ix * iy) / (a.w * a.h) : 0;
  };
  const near = (a, b) => { // centers close compared with their size
    const dx = a.x + a.w / 2 - (b.x + b.w / 2), dy = a.y + a.h / 2 - (b.y + b.h / 2);
    return Math.hypot(dx, dy) < 0.5 * Math.max(Math.hypot(a.w, a.h), Math.hypot(b.w, b.h));
  };
  const lerpBox = (a, b, k) => ({ x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k, w: a.w + (b.w - a.w) * k, h: a.h + (b.h - a.h) * k });
  const union = (a, b) => { const x = Math.min(a.x, b.x), y = Math.min(a.y, b.y); return { x, y, w: Math.max(a.x + a.w, b.x + b.w) - x, h: Math.max(a.y + a.h, b.y + b.h) - y }; };

  /** Boxes that touch or almost touch (margin, same units) become one box: one thing, one box. */
  function mergeBoxes(boxes, margin = 0) {
    const out = boxes.map((b) => ({ x: b.x, y: b.y, w: b.w, h: b.h }));
    for (let again = true; again;) {
      again = false;
      for (let i = 0; i < out.length && !again; i++) for (let j = i + 1; j < out.length; j++) {
        const a = out[i], b = out[j];
        if (a.x - margin <= b.x + b.w && b.x - margin <= a.x + a.w && a.y - margin <= b.y + b.h && b.y - margin <= a.y + a.h) { out[i] = union(a, b); out.splice(j, 1); again = true; break; }
      }
    }
    return out;
  }
  /** A moving bit on a person (an arm, a head) → the box goes around the whole person. pad: extra room (share of size). */
  function snapToPeople(boxes, people, pad = 0.08) {
    const out = [], hit = new Set();
    for (const b of boxes) {
      const k = people.findIndex((p) => p && inside(b, p) > 0.5);
      if (k < 0) out.push(b); else hit.add(k);
    }
    for (const k of hit) { const p = people[k], dx = p.w * pad, dy = p.h * pad; out.push({ x: p.x - dx, y: p.y - dy, w: p.w + 2 * dx, h: p.h + 2 * dy, person: k }); }
    return out;
  }

  /** Keeps a box on each moving thing across frames. Moving → full box; stopped → it fades out over fadeMs and goes away. */
  class MotionTracker {
    constructor({ fadeMs = FADE_MS, stillMs = STILL_MS, smooth = 0.6, minHits = 2 } = {}) { this.fadeMs = fadeMs; this.stillMs = stillMs; this.smooth = smooth; this.minHits = minHits; this.tracks = []; this.n = 0; }
    alpha(t, now) { const still = now - t.last - this.stillMs; return still <= 0 ? 1 : clamp(1 - still / this.fadeMs); }
    /** boxes: this frame's moving blobs (any units). Returns the boxes to draw: [{ id, box, alpha, moving }]. */
    update(boxes, now) {
      const used = new Set();
      for (const b of boxes) {
        let best = null, score = 0;
        for (const t of this.tracks) {
          const s = iou(t.box, b) + (near(t.box, b) ? 0.2 : 0) + (inside(b, t.box) > 0.6 ? 0.2 : 0);
          if (s > score && s >= 0.15) { score = s; best = t; }
        }
        if (best && !used.has(best)) { best.box = lerpBox(best.box, b, best.hits ? this.smooth : 1); best.last = now; best.hits++; used.add(best); }
        else if (best) best.box = union(best.box, b); // two blobs of the same thing this frame
        else { const t = { id: ++this.n, box: { x: b.x, y: b.y, w: b.w, h: b.h }, born: now, last: now, hits: 1 }; this.tracks.push(t); used.add(t); }
      }
      // two boxes that grew into each other are one thing now: keep the older one
      for (let i = 0; i < this.tracks.length; i++) for (let j = i + 1; j < this.tracks.length; j++) {
        const a = this.tracks[i], b = this.tracks[j];
        if (a.dead || b.dead || iou(a.box, b.box) < 0.45) continue;
        a.box = union(a.box, b.box); a.last = Math.max(a.last, b.last); a.hits += b.hits; b.dead = true;
      }
      this.tracks = this.tracks.filter((t) => !t.dead && this.alpha(t, now) > 0 && (t.hits >= this.minHits || now - t.last < 400));
      return this.visible(now);
    }
    visible(now) { return this.tracks.filter((t) => t.hits >= this.minHits).map((t) => ({ id: t.id, box: t.box, alpha: this.alpha(t, now), moving: now - t.last <= this.stillMs })).filter((x) => x.alpha > 0); }
    clear() { this.tracks = []; }
  }

  /* ---------------- distance (meters) ---------------- */

  /** Focal length in pixels from the camera's horizontal field of view (most webcams: 60–78°). */
  const focalPx = (width, hfovDeg = 68) => width / 2 / Math.tan((hfovDeg * Math.PI) / 360);
  /** Real sizes of an average teen/adult, meters. Pairs of MediaPipe pose points. */
  const BODY = [
    { a: [11, 12], m: 0.36, name: "shoulders" },
    { a: [23, 24], m: 0.26, name: "hips" },
    { a: [[11, 12], [23, 24]], m: 0.48, name: "body" }, // middle of shoulders → middle of hips
    { a: [7, 8], m: 0.15, name: "head" }, // ear to ear
  ];
  const pt = (lm, i) => (Array.isArray(i) ? { x: (lm[i[0]].x + lm[i[1]].x) / 2, y: (lm[i[0]].y + lm[i[1]].y) / 2, visibility: Math.min(lm[i[0]].visibility ?? 1, lm[i[1]].visibility ?? 1) } : lm[i]);
  /** About how far a person is, from how big they look. lm: 33 points with x,y in 0..1. Turning sideways only makes
      a part look smaller (→ farther), so the closest of the estimates is the best one. */
  function personDistance(lm, W, H, { hfov = 68, scale = 1, minVis = 0.5 } = {}) {
    if (!lm || lm.length < 25) return null;
    const f = focalPx(W, hfov); let best = null;
    for (const b of BODY) {
      const p = pt(lm, b.a[0]), q = pt(lm, b.a[1]);
      if (!p || !q || (p.visibility ?? 1) < minVis || (q.visibility ?? 1) < minVis) continue;
      const px = Math.hypot((p.x - q.x) * W, (p.y - q.y) * H);
      if (px < 4) continue;
      const d = (f * b.m) / px;
      if (best == null || d < best) best = d;
    }
    return best == null ? null : clamp(best * scale, 0.2, 25);
  }
  /** About how far something is from where its bottom touches the floor (the webcam is about camHeight m up and looks straight ahead).
      Only works for things standing on the floor below the middle of the picture. */
  function groundDistance(bottomPx, W, H, { hfov = 68, camHeight = 1.0, scale = 1 } = {}) {
    const dy = bottomPx - H / 2;
    if (dy < H * 0.06 || bottomPx > H * 0.985) return null; // above the horizon, or cut off by the bottom edge
    return clamp(((camHeight * focalPx(W, hfov)) / dy) * scale, 0.3, 15);
  }
  /** Bounding box of a person's points (pixels). */
  function personBox(lm, W, H, minVis = 0.3) {
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (const p of lm) { if ((p.visibility ?? 1) < minVis) continue; x0 = Math.min(x0, p.x * W); y0 = Math.min(y0, p.y * H); x1 = Math.max(x1, p.x * W); y1 = Math.max(y1, p.y * H); }
    return x1 < x0 ? null : { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
  }
  const NEAR_M = 0.5, FAR_M = 4;
  /** Red (close) → yellow → green (far). Returns [r, g, b]. */
  function distanceRgb(d, near = NEAR_M, far = FAR_M) {
    const t = clamp((d - near) / (far - near)), hue = 120 * t; // 0 = red, 60 = yellow, 120 = green
    return hslRgb(hue, 0.9, 0.5);
  }
  const distanceColor = (d, near, far) => { const [r, g, b] = distanceRgb(d, near, far); return `rgb(${r},${g},${b})`; };
  function hslRgb(h, s, l) {
    const k = (n) => (n + h / 30) % 12, a = s * Math.min(l, 1 - l);
    const f = (n) => Math.round(255 * (l - a * Math.max(-1, Math.min(k(n) - 3, 9 - k(n), 1))));
    return [f(0), f(8), f(4)];
  }
  /** "about 2.3 m" — never pretends to be exact. */
  const meters = (d) => (d == null ? "" : d < 10 ? `about ${d.toFixed(1)} m` : `about ${Math.round(d)} m`);

  /** Proximity tone (plays the whole time): the closer something is, the higher it goes.
      Very wide: from a deep hum (low Hz) when nothing is near to a high whistle (high Hz) right in front.
      Musical (log) steps, so every meter closer sounds like the same jump up. Nothing within range = the low hum. */
  const TONE_LOW = 55, TONE_HIGH = 3520; // 6 octaves (A1 → A7)
  function pitchFor(d, rangeM = 6, low = TONE_LOW, high = TONE_HIGH) {
    if (d == null || !(d < rangeM)) return low;
    const t = clamp((d - 0.2) / Math.max(0.1, rangeM - 0.2)); // 0 = right in front, 1 = at the edge of the range
    return high * Math.pow(low / high, t);
  }

  /** Same people from frame to frame: smooths their meters (keeps the number from jumping around). */
  class PeopleSmoother {
    constructor(k = 0.3) { this.k = k; this.prev = []; }
    update(people) { // people: [{ cx, cy, d }]
      const out = people.map((p) => {
        let best = null, bd = Infinity;
        for (const q of this.prev) { const dd = Math.hypot(p.cx - q.cx, p.cy - q.cy); if (dd < bd) { bd = dd; best = q; } }
        const d = p.d == null ? null : best && best.d != null && bd < 0.25 ? best.d + (p.d - best.d) * this.k : p.d;
        return { ...p, d };
      });
      this.prev = out; return out;
    }
  }

  /* MediaPipe pose: which points join into the stick figure. */
  const SKELETON = [[11, 12], [11, 13], [13, 15], [12, 14], [14, 16], [11, 23], [12, 24], [23, 24], [23, 25], [25, 27], [24, 26], [26, 28], [27, 31], [28, 32], [27, 29], [28, 30], [29, 31], [30, 32], [15, 19], [16, 20], [9, 10]];

  /* ---------------- night vision ---------------- */
  /* How real night vision works: goggles collect the little light there is and amplify it thousands of times
     (an image-intensifier tube, green phosphor screen), often helped by an invisible infrared lamp. Thermal cameras
     see heat with a special sensor. A normal webcam has neither (and blocks infrared), so this does what software can:
     - stacks frames over time (like a long-exposure photo): grain averages away, real detail stays,
       but where something moves, the new picture wins, so moving things don't smear;
     - stretches the darkest-to-brightest range to the whole screen (light boost, up to MAX_GAIN×) and lifts shadows;
     - colors it like goggles (green phosphor) or like a thermal camera (black → purple → red → yellow → white). */
  const MAX_GAIN = 24;
  function palette(stops) {
    const lut = new Uint8Array(256 * 3);
    for (let i = 0; i < 256; i++) {
      const t = i / 255; let k = 0; while (k < stops.length - 2 && t > stops[k + 1][0]) k++;
      const [t0, c0] = stops[k], [t1, c1] = stops[k + 1], f = clamp((t - t0) / (t1 - t0 || 1));
      for (let j = 0; j < 3; j++) lut[i * 3 + j] = Math.round(c0[j] + (c1[j] - c0[j]) * f);
    }
    return lut;
  }
  const HEAT_LUT = palette([[0, [0, 0, 16]], [0.2, [42, 10, 106]], [0.4, [160, 21, 122]], [0.6, [224, 69, 26]], [0.8, [255, 165, 0]], [0.92, [255, 224, 96]], [1, [255, 255, 255]]]);
  const NIGHT_LUT = palette([[0, [0, 6, 0]], [0.55, [40, 200, 70]], [0.85, [150, 255, 160]], [1, [235, 255, 235]]]);
  class NightVision {
    constructor({ stack = 0.15, gamma = 0.6 } = {}) { this.stack = stack; this.gamma = gamma; this.acc = null; this.lo = 0; this.hi = 255; this.gain = 1; this.noise = 3; }
    /** rgba: the camera picture (changed in place). mode: "night" or "heat". Returns { gain, light (0..255 average before the boost) }. */
    process(rgba, n, mode = "night") {
      if (!this.acc || this.acc.length !== n) { this.acc = new Float32Array(n); for (let i = 0, j = 0; i < n; i++, j += 4) this.acc[i] = (rgba[j] * 77 + rgba[j + 1] * 150 + rgba[j + 2] * 29) / 256; }
      const acc = this.acc, hist = new Uint32Array(256), T = Math.max(10, this.noise * 3);
      let sum = 0, nsum = 0, nn = 0;
      for (let i = 0, j = 0; i < n; i++, j += 4) {
        const L = (rgba[j] * 77 + rgba[j + 1] * 150 + rgba[j + 2] * 29) / 256, d = Math.abs(L - acc[i]);
        acc[i] += (L - acc[i]) * (d > T ? 0.7 : this.stack); // stack still parts, follow moving parts
        if (d <= T) { nsum += d; nn++; }
        sum += L; hist[acc[i] | 0]++;
      }
      if (nn) this.noise += (nsum / nn - this.noise) * 0.05;
      const pct = (p) => { let c = 0, lim = n * p; for (let v = 0; v < 256; v++) { c += hist[v]; if (c >= lim) return v; } return 255; };
      let lo = pct(0.01), hi = pct(0.995);
      if (hi - lo < 255 / MAX_GAIN) hi = lo + 255 / MAX_GAIN;
      this.lo += (lo - this.lo) * 0.15; this.hi += (hi - this.hi) * 0.15; // no flicker
      this.gain = 255 / (this.hi - this.lo);
      const g = new Uint8Array(256); // brightness → boosted brightness (with shadows lifted)
      const lut = mode === "heat" ? HEAT_LUT : NIGHT_LUT;
      for (let v = 0; v < 256; v++) g[v] = Math.round(255 * Math.pow(clamp((v - this.lo) * this.gain / 255), this.gamma));
      for (let i = 0, j = 0; i < n; i++, j += 4) { const k = g[acc[i] | 0] * 3; rgba[j] = lut[k]; rgba[j + 1] = lut[k + 1]; rgba[j + 2] = lut[k + 2]; }
      return { gain: this.gain, light: sum / n };
    }
    reset() { this.acc = null; }
  }

  const api = { NightVision, HEAT_LUT, NIGHT_LUT, MAX_GAIN, FADE_MS, STILL_MS, MotionGrid, toGray, findBlobs, MotionTracker, iou, inside, focalPx, personDistance, groundDistance, personBox, distanceRgb, distanceColor, meters, pitchFor, TONE_LOW, TONE_HIGH, mergeBoxes, snapToPeople, grow, PeopleSmoother, SKELETON, NEAR_M, FAR_M };

  /* ---------------- the live camera (renderer only) ---------------- */
  if (typeof window !== "undefined" && typeof document !== "undefined") {
    const BASE = new URL("vendor/mediapipe/", document.baseURI).href;
    let poseP = null;
    function loadPose() {
      if (poseP) return poseP;
      poseP = (async () => {
        if (!window.MPVision) await new Promise((ok, bad) => { const s = document.createElement("script"); s.src = BASE + "vision_bundle.js"; s.onload = ok; s.onerror = () => bad(new Error("Couldn't load the pose files")); document.head.appendChild(s); });
        const files = { wasmLoaderPath: BASE + "vision_wasm_internal.js", wasmBinaryPath: BASE + "vision_wasm_internal.wasm" };
        const opts = (delegate) => ({ baseOptions: { modelAssetPath: BASE + "pose_landmarker_lite.task", delegate }, runningMode: "VIDEO", numPoses: 4, outputSegmentationMasks: true, minPoseDetectionConfidence: 0.5, minTrackingConfidence: 0.5 });
        try { return await window.MPVision.PoseLandmarker.createFromOptions(files, opts("GPU")); }
        catch { return await window.MPVision.PoseLandmarker.createFromOptions(files, opts("CPU")); }
      })();
      poseP.catch(() => { poseP = null; });
      return poseP;
    }

    const GW = 192; // motion is found on a 192-pixel-wide copy of the picture (fast, and ignores tiny noise)
    class Cam {
      /** The camera picture is drawn on the Cam's own canvas (this.out), so it can also go live on Stream (live()) and keeps
          running while live even on another page. el(): { canvas } on the page (a copy of this.out), or nothing. opts(): the toggles. onInfo(info) a few times a second; onChange() when status changes. */
      constructor({ el, opts, onInfo, onChange }) {
        this.el = el; this.opts = opts; this.onInfo = onInfo || (() => {}); this.onChange = onChange || (() => {});
        this.status = "off"; this.error = ""; this.stream = null; this.raf = 0; this.pose = null; this.poseState = "off";
        this.tracker = new MotionTracker(); this.nv = new NightVision(); this.people = new PeopleSmoother(); this.small = document.createElement("canvas"); this.maskCv = document.createElement("canvas");
        this.out = document.createElement("canvas"); this.out.width = 640; this.out.height = 480;
        this.video = Object.assign(document.createElement("video"), { muted: true, playsInline: true, autoplay: true });
        this.tone = null; this.audio = null; this.fps = 0; this.frames = 0; this.fpsAt = 0; this.infoAt = 0; this.closest = null; this.rawNearest = null;
      }
      set(status, error = "") { this.status = status; this.error = error; this.onChange(); }
      async start(deviceId) {
        this.stop(true);
        const my = (this.run = {}); this.set("starting");
        let stream;
        try {
          stream = await navigator.mediaDevices.getUserMedia({ audio: false, video: { deviceId: deviceId ? { exact: deviceId } : undefined, width: { ideal: 640 }, height: { ideal: 480 }, frameRate: { ideal: 30 } } });
        } catch (e) {
          if (this.run !== my) return;
          const why = { NotAllowedError: "VYRON isn't allowed to use the camera. Check Windows Settings → Privacy → Camera.", NotFoundError: "No camera found. Plug one in and press Try again.", NotReadableError: "This camera won't start: another app may be using it, or it's a virtual camera (OBS, Discord…) that isn't on. Pick another camera above, or close the other app and press Try again.", OverconstrainedError: "That camera isn't there anymore." }[e.name];
          return this.set("error", why || "Couldn't start the camera: " + e.message);
        }
        if (this.run !== my) { stream.getTracks().forEach((t) => t.stop()); return; }
        this.stream = stream; this.deviceId = stream.getVideoTracks()[0]?.getSettings?.().deviceId || deviceId || "";
        stream.getVideoTracks()[0]?.addEventListener("ended", () => { if (this.stream === stream) this.set("error", "The camera was unplugged or turned off."); });
        this.grid = null; this.tracker.clear(); this.boosted = false; this.camBoosted = false; this.set("on");
        try { this.audio = new AudioContext(); } catch { this.audio = null; }
        if (!this.pose) {
          this.poseState = "loading"; this.onChange();
          loadPose().then((p) => { this.pose = p; this.poseState = "on"; this.onChange(); }).catch((e) => { this.poseState = "error"; this.poseError = e.message; this.onChange(); });
        }
        this.video.srcObject = stream; this.video.play().catch(() => {});
        // animation frames pause while the window is hidden; then a timer keeps it going (needed while live)
        const loop = () => { if (this.run !== my) return; this.raf = document.hidden ? -setTimeout(loop, 33) : requestAnimationFrame(loop); try { this.frame(); } catch (e) { console.warn("motion cam frame", e); } };
        loop();
      }
      /** Camera off: nothing keeps running and the camera light goes out. */
      stop(quiet) {
        this.run = null; if (this.raf < 0) clearTimeout(-this.raf); else cancelAnimationFrame(this.raf); this.raf = 0;
        if (this.stream) { this.stream.getTracks().forEach((t) => t.stop()); this.stream = null; }
        this.video.srcObject = null;
        this.toneOff();
        if (this.audio) { this.audio.close().catch(() => {}); this.audio = null; }
        this.tracker.clear(); this.closest = null;
        if (!quiet) this.set("off");
      }
      frame() {
        const video = this.video, page = (this.el() || {}).canvas, canvas = this.out;
        const W = video.videoWidth, H = video.videoHeight;
        if (!W || !H || video.readyState < 2) return;
        if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; this.size = { w: W, h: H }; this.onChange(); }
        if (video.currentTime === this.lastT) return; // no new camera picture yet (the screen refreshes faster than the camera)
        this.lastT = video.currentTime;
        try { this.draw(video, canvas, W, H); } finally {
          if (page) { if (page.width !== W || page.height !== H) { page.width = W; page.height = H; } page.getContext("2d").drawImage(canvas, 0, 0); }
        }
      }
      /** A live video of the Motion Cam picture (boxes, skeletons and all) for Stream. */
      live(fps = 30) { return this.out.captureStream(fps); }
      /** Night / Heat: the boosted picture (on its own canvas) is what everything else sees: motion, skeletons and the screen. */
      enhance(video, W, H, mode) {
        const c = this.enh || (this.enh = document.createElement("canvas")), x = c.getContext("2d", { willReadFrequently: true });
        if (c.width !== W || c.height !== H) { c.width = W; c.height = H; this.nv.reset(); }
        x.drawImage(video, 0, 0, W, H);
        const img = x.getImageData(0, 0, W, H);
        this.nvInfo = this.nv.process(img.data, W * H, mode);
        x.putImageData(img, 0, 0);
        return c;
      }
      /** Ask the webcam itself for more light (longer exposure / brighter) when the camera allows it; put it back after. */
      async camBoost(on) {
        const t = this.stream?.getVideoTracks()[0]; if (!t || !t.getCapabilities) return;
        if (on === this.boosted) return; this.boosted = on;
        try {
          const cap = t.getCapabilities(), set = t.getSettings();
          if (on) {
            this.camBefore = {}; const want = {};
            if (cap.exposureCompensation) { this.camBefore.exposureCompensation = set.exposureCompensation; want.exposureCompensation = cap.exposureCompensation.max; }
            if (cap.exposureMode?.includes("manual") && cap.exposureTime) { this.camBefore.exposureMode = set.exposureMode; this.camBefore.exposureTime = set.exposureTime; want.exposureMode = "manual"; want.exposureTime = Math.min(cap.exposureTime.max, 667); } // ~1/15 s
            if (cap.brightness) { this.camBefore.brightness = set.brightness; want.brightness = cap.brightness.min + (cap.brightness.max - cap.brightness.min) * 0.7; }
            if (Object.keys(want).length) { await t.applyConstraints({ advanced: [want] }); this.camBoosted = true; } else this.camBoosted = false;
          } else if (this.camBefore) {
            const back = Object.fromEntries(Object.entries(this.camBefore).filter(([, v]) => v !== undefined));
            if (Object.keys(back).length) await t.applyConstraints({ advanced: [back] });
            this.camBoosted = false;
          }
        } catch { this.camBoosted = false; }
        this.onChange();
      }
      draw(video, canvas, W, H) {
        const o = this.opts(), now = performance.now(), ctx = canvas.getContext("2d");
        const vision = o.vision === "night" || o.vision === "heat" ? o.vision : "";
        if (!!vision !== !!this.boosted) this.camBoost(!!vision);
        if (vision) video = this.enhance(video, W, H, vision); else this.nvInfo = null;
        // 1) people (first, so a moving arm can get a box around the whole person)
        let res = null;
        if (this.pose && (o.skeleton || o.meters || o.sound || o.boxes)) {
          try { res = this.pose.detectForVideo(video, now); } catch (e) { console.warn("pose", e); }
        }
        const lms = res?.landmarks || [];
        const people = this.people.update(lms.map((lm) => {
          const raw = personDistance(lm, W, H, { hfov: o.hfov });
          const box = personBox(lm, W, H);
          return { lm, box, raw, d: raw == null ? null : raw * (o.scale || 1), cx: box ? (box.x + box.w / 2) / W : 0, cy: box ? (box.y + box.h / 2) / H : 0 };
        }));
        // 2) motion
        const gh = Math.round((GW * H) / W), sc = W / GW;
        if (!this.grid || this.grid.h !== gh) { this.grid = new MotionGrid(GW, gh); this.small.width = GW; this.small.height = gh; }
        const sctx = this.small.getContext("2d", { willReadFrequently: true });
        sctx.drawImage(video, 0, 0, GW, gh);
        const g = this.grid.update(toGray(sctx.getImageData(0, 0, GW, gh).data, GW * gh));
        const blobs = mergeBoxes(findBlobs(g.mask, GW, gh, { gap: 3, minArea: 10 }), 3).map((b) => ({ x: b.x * sc, y: b.y * sc, w: b.w * sc, h: b.h * sc }));
        const boxes = this.tracker.update(snapToPeople(blobs, people.map((p) => p.box)), now);
        // meters for boxes: a person's, or from the floor
        for (const b of boxes) {
          const p = people.find((x) => x.box && inside(b.box, x.box) > 0.3);
          b.d = p ? p.d : groundDistance(b.box.y + b.box.h, W, H, { hfov: o.hfov, scale: o.scale || 1 });
        }
        // 3) draw
        const mx = (x) => (o.mirror ? W - x : x);
        ctx.save();
        if (o.mirror) { ctx.translate(W, 0); ctx.scale(-1, 1); }
        if (o.meters) { ctx.filter = "grayscale(1) brightness(0.5)"; ctx.drawImage(video, 0, 0, W, H); ctx.filter = "none"; }
        else ctx.drawImage(video, 0, 0, W, H);
        if (o.meters && res?.segmentationMasks?.length) this.heat(ctx, res.segmentationMasks, people, W, H);
        else if (vision === "heat" && res?.segmentationMasks?.length) this.heat(ctx, res.segmentationMasks, people, W, H, () => [255, 236, 170]); // people glow hot
        ctx.restore();
        res?.segmentationMasks?.forEach((m) => m.close?.());
        const label = (text, x, y, color) => {
          ctx.font = "600 14px Inter, system-ui, sans-serif";
          const w = ctx.measureText(text).width + 12;
          x = clamp(x, 2, W - w - 2); y = clamp(y, 20, H - 2);
          ctx.fillStyle = "rgba(0,0,0,.7)"; ctx.beginPath(); if (ctx.roundRect) ctx.roundRect(x, y - 19, w, 20, 6); else ctx.rect(x, y - 19, w, 20); ctx.fill();
          ctx.fillStyle = color; ctx.fillText(text, x + 6, y - 5);
        };
        if (o.boxes) for (const b of boxes) {
          const c = o.meters && b.d != null ? distanceColor(b.d) : "#22d3ee", { x, y, w, h } = b.box, X = o.mirror ? W - x - w : x;
          ctx.globalAlpha = b.alpha;
          if (o.meters && b.d != null) { ctx.fillStyle = c; ctx.globalAlpha = b.alpha * 0.18; ctx.fillRect(X, y, w, h); ctx.globalAlpha = b.alpha; }
          ctx.strokeStyle = c; ctx.lineWidth = 2.5; ctx.shadowColor = c; ctx.shadowBlur = 8;
          ctx.strokeRect(X, y, w, h); ctx.shadowBlur = 0;
          if (o.meters && b.d != null && !people.some((p) => p.box && inside(b.box, p.box) > 0.3)) label(meters(b.d), X, y - 4, c);
          ctx.globalAlpha = 1;
        }
        for (const p of people) {
          const c = o.meters && p.d != null ? distanceColor(p.d) : "#ffffff";
          if (o.skeleton) {
            const v = (i) => (p.lm[i].visibility ?? 1) > 0.45, P = (i) => [mx(p.lm[i].x * W), p.lm[i].y * H];
            ctx.lineCap = "round"; ctx.strokeStyle = c; ctx.lineWidth = 4; ctx.shadowColor = o.meters ? c : "#22d3ee"; ctx.shadowBlur = 10;
            ctx.beginPath();
            for (const [a, b] of SKELETON) if (v(a) && v(b)) { ctx.moveTo(...P(a)); ctx.lineTo(...P(b)); }
            ctx.stroke(); ctx.shadowBlur = 0;
            if (v(7) && v(8)) { // head circle
              const [ax, ay] = P(7), [bx, by] = P(8), r = Math.hypot(ax - bx, ay - by) * 0.62;
              ctx.beginPath(); ctx.arc((ax + bx) / 2, (ay + by) / 2, Math.max(6, r), 0, Math.PI * 2); ctx.stroke();
            }
            ctx.fillStyle = c;
            for (const i of [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]) if (v(i)) { const [x, y] = P(i); ctx.beginPath(); ctx.arc(x, y, 4, 0, Math.PI * 2); ctx.fill(); }
          }
          if (o.meters && p.d != null && p.box) label(meters(p.d), o.mirror ? W - p.box.x - p.box.w : p.box.x, p.box.y - 6, c);
        }
        // 4) proximity tone: plays the whole time, higher the closer the closest thing is
        const ds = people.map((p) => p.d).concat(boxes.filter((b) => b.moving).map((b) => b.d)).filter((d) => d != null);
        this.closest = ds.length ? Math.min(...ds) : null;
        const nearest = people.filter((p) => p.raw != null).sort((a, b) => a.raw - b.raw)[0]; this.rawNearest = nearest ? nearest.raw : null;
        if (o.sound) this.toneSet(pitchFor(this.closest, o.range), o.volume, this.closest != null && this.closest < o.range); else this.toneOff();
        // 5) numbers
        this.frames++;
        if (now - this.fpsAt >= 1000) { this.fps = Math.round((this.frames * 1000) / (now - this.fpsAt)); this.frames = 0; this.fpsAt = now; }
        if (now - this.infoAt > 400) { this.infoAt = now; this.onInfo({ fps: this.fps, people: people.length, moving: boxes.filter((b) => b.moving).length, closest: this.closest, w: W, h: H, boost: this.nvInfo ? this.nvInfo.gain : null, camBoost: !!this.camBoosted }); }
      }
      /** Meter cam: people glow in their distance color (red close, green far). */
      heat(ctx, masks, people, W, H, color) {
        const m0 = masks[0], mw = m0.width, mh = m0.height, step = 2, ow = Math.ceil(mw / step), oh = Math.ceil(mh / step);
        if (this.maskCv.width !== ow || this.maskCv.height !== oh) { this.maskCv.width = ow; this.maskCv.height = oh; }
        const mctx = this.maskCv.getContext("2d"), img = mctx.createImageData(ow, oh), px = img.data;
        masks.forEach((m, k) => {
          const d = people[k]?.d; if (d == null && !color) return;
          const [r, g, b] = color ? color(people[k]) : distanceRgb(d), a = m.getAsFloat32Array();
          for (let y = 0, j = 0; y < oh; y++) for (let x = 0; x < ow; x++, j += 4) {
            const v = a[y * step * mw + x * step]; if (v < 0.35 || px[j + 3] > v * 200) continue;
            px[j] = r; px[j + 1] = g; px[j + 2] = b; px[j + 3] = v * 200;
          }
        });
        mctx.putImageData(img, 0, 0);
        ctx.imageSmoothingEnabled = true; ctx.drawImage(this.maskCv, 0, 0, W, H);
      }
      /** The looping tone: one oscillator that never stops while sound is on; its pitch glides to the new distance. */
      toneSet(freq, volume = 0.3, near = true) {
        const a = this.audio; if (!a) return;
        if (a.state === "suspended") a.resume().catch(() => {});
        if (!this.tone) {
          const osc = a.createOscillator(), gain = a.createGain();
          osc.type = "sine"; osc.frequency.value = freq; gain.gain.value = 0;
          osc.connect(gain).connect(a.destination); osc.start();
          this.tone = { osc, gain };
        }
        const t = a.currentTime;
        this.tone.osc.frequency.setTargetAtTime(freq, t, 0.06);
        this.tone.gain.gain.setTargetAtTime(Math.max(0, volume) * (near ? 0.3 : 0.12), t, 0.08); // softer hum when nothing is near
      }
      toneOff() {
        if (!this.tone || !this.audio) { this.tone = null; return; }
        const { osc, gain } = this.tone, t = this.audio.currentTime;
        gain.gain.setTargetAtTime(0, t, 0.03); try { osc.stop(t + 0.2); } catch { /* */ }
        this.tone = null;
      }
    }
    api.Cam = Cam; api.loadPose = loadPose;
  }

  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.VMotion = api;
})(typeof window !== "undefined" ? window : globalThis);
