/* VYRON Motion Cam: the PC's webcam with
   - motion boxes (anything that moves gets a box; when it stops, the box fades out over 5 seconds),
   - skeleton lines on people (MediaPipe Pose, shipped inside VYRON in renderer/vendor/mediapipe, runs on this PC),
   - Meter cam: about how far people/things are (red = close, green = far),
   - a proximity beep that gets higher and faster the closer something comes.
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

  /** Background model on a small gray picture: each frame gives a mask of pixels that differ from the background.
      The background slowly follows the picture, so things that stop moving melt into it after a second or so. */
  class MotionGrid {
    constructor(w, h, { threshold = 26, follow = 0.12 } = {}) {
      this.w = w; this.h = h; this.threshold = threshold; this.follow = follow;
      this.bg = null; this.mask = new Uint8Array(w * h);
    }
    /** gray: Uint8Array/Float32Array of w*h brightness values. Returns { mask, changed (0..1), light (true = whole picture changed) }. */
    update(gray) {
      const n = this.w * this.h, m = this.mask;
      if (!this.bg) { this.bg = Float32Array.from(gray); m.fill(0); return { mask: m, changed: 0, light: false }; }
      let c = 0;
      for (let i = 0; i < n; i++) { const on = Math.abs(gray[i] - this.bg[i]) > this.threshold; m[i] = on ? 1 : 0; c += m[i]; }
      const changed = c / n, light = changed > 0.55; // lights on/off or the camera re-exposing: not motion
      const a = light ? 0.6 : this.follow;
      for (let i = 0; i < n; i++) this.bg[i] += (gray[i] - this.bg[i]) * a;
      if (light) m.fill(0);
      return { mask: m, changed, light };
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
    // grow the mask by `gap` so nearby bits join (separable box dilation)
    const row = new Uint8Array(w * h), grown = new Uint8Array(w * h);
    for (let y = 0; y < h; y++) {
      let run = -1e9;
      for (let x = 0; x < w; x++) { if (mask[y * w + x]) run = x; if (x - run <= gap) row[y * w + x] = 1; }
      run = 1e9;
      for (let x = w - 1; x >= 0; x--) { if (mask[y * w + x]) run = x; if (run - x <= gap) row[y * w + x] = 1; }
    }
    for (let x = 0; x < w; x++) {
      let run = -1e9;
      for (let y = 0; y < h; y++) { if (row[y * w + x]) run = y; if (y - run <= gap) grown[y * w + x] = 1; }
      run = 1e9;
      for (let y = h - 1; y >= 0; y--) { if (row[y * w + x]) run = y; if (run - y <= gap) grown[y * w + x] = 1; }
    }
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

  /** Keeps a box on each moving thing across frames. Moving → full box; stopped → it fades out over fadeMs and goes away. */
  class MotionTracker {
    constructor({ fadeMs = FADE_MS, stillMs = STILL_MS, smooth = 0.6 } = {}) { this.fadeMs = fadeMs; this.stillMs = stillMs; this.smooth = smooth; this.tracks = []; this.n = 0; }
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
      this.tracks = this.tracks.filter((t) => !t.dead && this.alpha(t, now) > 0);
      return this.visible(now);
    }
    visible(now) { return this.tracks.map((t) => ({ id: t.id, box: t.box, alpha: this.alpha(t, now), moving: now - t.last <= this.stillMs })).filter((x) => x.alpha > 0); }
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

  /** Proximity beep: nothing past maxM; closer → higher pitch and faster beeps. */
  function beepFor(d, maxM = 2) {
    if (d == null || !(d <= maxM)) return null;
    const t = clamp((d - 0.3) / Math.max(0.1, maxM - 0.3)); // 0 = right in front, 1 = at the edge
    return { freq: Math.round(2800 - 1700 * t), every: Math.round(90 + 810 * t) };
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

  const api = { FADE_MS, STILL_MS, MotionGrid, toGray, findBlobs, MotionTracker, iou, inside, focalPx, personDistance, groundDistance, personBox, distanceRgb, distanceColor, meters, beepFor, PeopleSmoother, SKELETON, NEAR_M, FAR_M };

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

    const GW = 160; // motion is found on a 160-pixel-wide copy of the picture (fast, and ignores tiny noise)
    class Cam {
      /** el(): { video, canvas } currently on the page. opts(): the toggles. onInfo(info) a few times a second; onChange() when status changes. */
      constructor({ el, opts, onInfo, onChange }) {
        this.el = el; this.opts = opts; this.onInfo = onInfo || (() => {}); this.onChange = onChange || (() => {});
        this.status = "off"; this.error = ""; this.stream = null; this.raf = 0; this.pose = null; this.poseState = "off";
        this.tracker = new MotionTracker(); this.people = new PeopleSmoother(); this.small = document.createElement("canvas"); this.maskCv = document.createElement("canvas");
        this.lastBeep = 0; this.audio = null; this.fps = 0; this.frames = 0; this.fpsAt = 0; this.infoAt = 0; this.closest = null; this.rawNearest = null;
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
        this.grid = null; this.tracker.clear(); this.set("on");
        try { this.audio = new AudioContext(); } catch { this.audio = null; }
        if (!this.pose) {
          this.poseState = "loading"; this.onChange();
          loadPose().then((p) => { this.pose = p; this.poseState = "on"; this.onChange(); }).catch((e) => { this.poseState = "error"; this.poseError = e.message; this.onChange(); });
        }
        const loop = () => { if (this.run !== my) return; this.raf = requestAnimationFrame(loop); try { this.frame(); } catch (e) { console.warn("motion cam frame", e); } };
        loop();
      }
      /** Camera off: nothing keeps running and the camera light goes out. */
      stop(quiet) {
        this.run = null; cancelAnimationFrame(this.raf); this.raf = 0;
        if (this.stream) { this.stream.getTracks().forEach((t) => t.stop()); this.stream = null; }
        const { video } = this.el() || {}; if (video && video.srcObject) video.srcObject = null;
        if (this.audio) { this.audio.close().catch(() => {}); this.audio = null; }
        this.tracker.clear(); this.closest = null;
        if (!quiet) this.set("off");
      }
      frame() {
        const { video, canvas } = this.el() || {};
        if (!video || !canvas) return;
        if (video.srcObject !== this.stream) { video.srcObject = this.stream; video.play?.().catch(() => {}); }
        const W = video.videoWidth, H = video.videoHeight;
        if (!W || !H || video.readyState < 2) return;
        if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; this.size = { w: W, h: H }; this.onChange(); }
        const o = this.opts(), now = performance.now(), ctx = canvas.getContext("2d");
        // 1) motion
        const gh = Math.round((GW * H) / W), sc = W / GW;
        if (!this.grid || this.grid.h !== gh) { this.grid = new MotionGrid(GW, gh); this.small.width = GW; this.small.height = gh; }
        const sctx = this.small.getContext("2d", { willReadFrequently: true });
        sctx.drawImage(video, 0, 0, GW, gh);
        const g = this.grid.update(toGray(sctx.getImageData(0, 0, GW, gh).data, GW * gh));
        const blobs = findBlobs(g.mask, GW, gh, { gap: 2, minArea: 8 }).map((b) => ({ x: b.x * sc, y: b.y * sc, w: b.w * sc, h: b.h * sc }));
        const boxes = this.tracker.update(blobs, now);
        // 2) people
        let res = null;
        if (this.pose && (o.skeleton || o.meters || o.sound)) {
          try { res = this.pose.detectForVideo(video, now); } catch (e) { console.warn("pose", e); }
        }
        const lms = res?.landmarks || [];
        const people = this.people.update(lms.map((lm) => {
          const raw = personDistance(lm, W, H, { hfov: o.hfov });
          const box = personBox(lm, W, H);
          return { lm, box, raw, d: raw == null ? null : raw * (o.scale || 1), cx: box ? (box.x + box.w / 2) / W : 0, cy: box ? (box.y + box.h / 2) / H : 0 };
        }));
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
        // 4) beep
        const ds = people.map((p) => p.d).concat(boxes.filter((b) => b.moving).map((b) => b.d)).filter((d) => d != null);
        this.closest = ds.length ? Math.min(...ds) : null;
        const nearest = people.filter((p) => p.raw != null).sort((a, b) => a.raw - b.raw)[0]; this.rawNearest = nearest ? nearest.raw : null;
        const beep = o.sound ? beepFor(this.closest, o.beepFrom) : null;
        if (beep && this.audio && now - this.lastBeep >= beep.every) { this.lastBeep = now; this.beep(beep.freq, o.volume); }
        // 5) numbers
        this.frames++;
        if (now - this.fpsAt >= 1000) { this.fps = Math.round((this.frames * 1000) / (now - this.fpsAt)); this.frames = 0; this.fpsAt = now; }
        if (now - this.infoAt > 400) { this.infoAt = now; this.onInfo({ fps: this.fps, people: people.length, moving: boxes.filter((b) => b.moving).length, closest: this.closest, w: W, h: H }); }
      }
      /** Meter cam: people glow in their distance color (red close, green far). */
      heat(ctx, masks, people, W, H) {
        const m0 = masks[0], mw = m0.width, mh = m0.height, step = 2, ow = Math.ceil(mw / step), oh = Math.ceil(mh / step);
        if (this.maskCv.width !== ow || this.maskCv.height !== oh) { this.maskCv.width = ow; this.maskCv.height = oh; }
        const mctx = this.maskCv.getContext("2d"), img = mctx.createImageData(ow, oh), px = img.data;
        masks.forEach((m, k) => {
          const d = people[k]?.d; if (d == null) return;
          const [r, g, b] = distanceRgb(d), a = m.getAsFloat32Array();
          for (let y = 0, j = 0; y < oh; y++) for (let x = 0; x < ow; x++, j += 4) {
            const v = a[y * step * mw + x * step]; if (v < 0.35 || px[j + 3] > v * 200) continue;
            px[j] = r; px[j + 1] = g; px[j + 2] = b; px[j + 3] = v * 200;
          }
        });
        mctx.putImageData(img, 0, 0);
        ctx.imageSmoothingEnabled = true; ctx.drawImage(this.maskCv, 0, 0, W, H);
      }
      beep(freq, volume = 0.3) {
        const a = this.audio; if (!a || volume <= 0) return;
        if (a.state === "suspended") a.resume().catch(() => {});
        const t = a.currentTime, o = a.createOscillator(), g = a.createGain();
        o.type = "sine"; o.frequency.value = freq;
        g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(Math.max(0.0002, volume * 0.35), t + 0.008); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.07);
        o.connect(g).connect(a.destination); o.start(t); o.stop(t + 0.08);
      }
    }
    api.Cam = Cam; api.loadPose = loadPose;
  }

  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.VMotion = api;
})(typeof window !== "undefined" ? window : globalThis);
