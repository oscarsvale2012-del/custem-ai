"use strict";
/*
 * Picture sheets: ChatGPT makes many game pictures on one picture, VYRON finds each one and cuts it out.
 * Pictures are { width, height, data } with 4 bytes per pixel (alpha last), as Electron's nativeImage gives them.
 */
const zlib = require("zlib");

/** The files in a .zip (stored or deflated), with size limits. */
function readZip(buf) {
  let e = buf.length - 22;
  while (e >= 0 && buf.readUInt32LE(e) !== 0x06054b50) e--;
  if (e < 0) throw new Error("That isn't a zip file.");
  const count = buf.readUInt16LE(e + 10);
  let p = buf.readUInt32LE(e + 16), total = 0;
  const out = [];
  for (let i = 0; i < count && p + 46 <= buf.length; i++) {
    if (buf.readUInt32LE(p) !== 0x02014b50) break;
    const method = buf.readUInt16LE(p + 10), csize = buf.readUInt32LE(p + 20), size = buf.readUInt32LE(p + 24);
    const nl = buf.readUInt16LE(p + 28), xl = buf.readUInt16LE(p + 30), cl = buf.readUInt16LE(p + 32), off = buf.readUInt32LE(p + 42);
    const name = buf.toString("utf8", p + 46, p + 46 + nl);
    p += 46 + nl + xl + cl;
    if (name.endsWith("/") || size > 40e6 || (total += size) > 200e6 || off + 30 > buf.length) continue;
    const start = off + 30 + buf.readUInt16LE(off + 26) + buf.readUInt16LE(off + 28), raw = buf.subarray(start, start + csize);
    let data = null;
    try { data = method === 0 ? Buffer.from(raw) : method === 8 ? zlib.inflateRawSync(raw, { maxOutputLength: 40e6 }) : null; } catch { data = null; }
    if (data) out.push({ name, data });
  }
  return out;
}

/** What counts as empty background: transparent, or the colour of the corners. */
function background(img) {
  const { width: W, height: H, data: D } = img, at = (x, y) => (y * W + x) * 4;
  const cs = [at(1, 1), at(W - 2, 1), at(1, H - 2), at(W - 2, H - 2)];
  const clear = cs.filter((i) => D[i + 3] < 24).length >= 3;
  const bg = [0, 1, 2].map((c) => Math.round(cs.reduce((s, i) => s + D[i + c], 0) / 4));
  return { clear, isBg: (i) => D[i + 3] < 24 || (!clear && Math.abs(D[i] - bg[0]) + Math.abs(D[i + 1] - bg[1]) + Math.abs(D[i + 2] - bg[2]) < 54) };
}

/**
 * Finds the separate pictures on a sheet, in reading order (rows top to bottom, each row left to right).
 * Small bits close to a picture (sparkles, shines) count as part of it; `want` is how many there should be.
 */
function findPieces(img, want) {
  const { width: W, height: H } = img, { isBg } = background(img);
  const S = Math.max(2, Math.round(Math.min(W, H) / 200)), GW = Math.ceil(W / S), GH = Math.ceil(H / S);
  const cnt = new Uint16Array(GW * GH);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (!isBg((y * W + x) * 4)) cnt[((y / S) | 0) * GW + ((x / S) | 0)]++;
  const on = new Uint8Array(GW * GH);
  for (let i = 0; i < on.length; i++) on[i] = cnt[i] >= 2 ? 1 : 0;
  const seen = new Uint8Array(GW * GH), R = 2;
  let boxes = [];
  for (let s = 0; s < on.length; s++) {
    if (!on[s] || seen[s]) continue;
    const b = { x0: GW, y0: GH, x1: 0, y1: 0, n: 0 }, stack = [s];
    seen[s] = 1;
    while (stack.length) {
      const c = stack.pop(), cx = c % GW, cy = (c / GW) | 0;
      b.n++; if (cx < b.x0) b.x0 = cx; if (cx > b.x1) b.x1 = cx; if (cy < b.y0) b.y0 = cy; if (cy > b.y1) b.y1 = cy;
      for (let dy = -R; dy <= R; dy++) for (let dx = -R; dx <= R; dx++) {
        const nx = cx + dx, ny = cy + dy, k = ny * GW + nx;
        if (nx >= 0 && ny >= 0 && nx < GW && ny < GH && on[k] && !seen[k]) { seen[k] = 1; stack.push(k); }
      }
    }
    boxes.push(b);
  }
  const total = boxes.reduce((s, b) => s + b.n, 0);
  boxes = boxes.filter((b) => b.n >= Math.max(3, total * 0.0005)); // specks
  const gap = (a, b) => Math.max(0, Math.max(a.x0, b.x0) - Math.min(a.x1, b.x1)) + Math.max(0, Math.max(a.y0, b.y0) - Math.min(a.y1, b.y1));
  const join = (a, b) => ({ x0: Math.min(a.x0, b.x0), y0: Math.min(a.y0, b.y0), x1: Math.max(a.x1, b.x1), y1: Math.max(a.y1, b.y1), n: a.n + b.n });
  const near = Math.max(2, Math.round(Math.min(GW, GH) * 0.02));
  for (let again = true; again; ) { // touching or overlapping: one picture
    again = false;
    for (let i = 0; i < boxes.length && !again; i++) for (let j = i + 1; j < boxes.length; j++) if (gap(boxes[i], boxes[j]) <= near) { boxes[i] = join(boxes[i], boxes[j]); boxes.splice(j, 1); again = true; break; }
  }
  while (want && boxes.length > want) { // too many: the smallest bit belongs to the picture nearest to it
    let si = 0; boxes.forEach((b, i) => { if (b.n < boxes[si].n) si = i; });
    const small = boxes.splice(si, 1)[0];
    let bi = 0; boxes.forEach((b, i) => { if (gap(small, b) < gap(small, boxes[bi])) bi = i; });
    boxes[bi] = join(boxes[bi], small);
  }
  boxes.sort((a, b) => a.y0 + a.y1 - (b.y0 + b.y1));
  const rows = [];
  for (const b of boxes) { const r = rows.find((r) => b.y0 <= r.y1 && b.y1 >= r.y0); if (r) { r.items.push(b); r.y0 = Math.min(r.y0, b.y0); r.y1 = Math.max(r.y1, b.y1); } else rows.push({ y0: b.y0, y1: b.y1, items: [b] }); }
  rows.sort((a, b) => a.y0 - b.y0);
  return rows.flatMap((r) => r.items.sort((a, b) => a.x0 - b.x0)).map((b) => {
    const x = b.x0 * S, y = b.y0 * S, w = Math.min(W, (b.x1 + 1) * S) - x, h = Math.min(H, (b.y1 + 1) * S) - y, pad = Math.round(Math.max(w, h) * 0.04);
    const x0 = Math.max(0, x - pad), y0 = Math.max(0, y - pad);
    return { x: x0, y: y0, width: Math.min(W, x + w + pad) - x0, height: Math.min(H, y + h + pad) - y0 };
  });
}

/** One piece as its own picture. `clear`: the background around it becomes transparent (inside colours stay). */
function cropPiece(img, r, clear) {
  const { width: W, data: D } = img, out = Buffer.alloc(r.width * r.height * 4);
  for (let y = 0; y < r.height; y++) D.copy(out, y * r.width * 4, ((r.y + y) * W + r.x) * 4, ((r.y + y) * W + r.x + r.width) * 4);
  const piece = { width: r.width, height: r.height, data: out };
  if (clear) {
    const { isBg } = background(img), w = r.width, h = r.height, seen = new Uint8Array(w * h), stack = [];
    const push = (x, y) => { const k = y * w + x; if (!seen[k] && isBgAt(k)) { seen[k] = 1; stack.push(k); } };
    const isBgAt = (k) => isBg(((r.y + ((k / w) | 0)) * W + r.x + (k % w)) * 4);
    for (let x = 0; x < w; x++) { push(x, 0); push(x, h - 1); }
    for (let y = 0; y < h; y++) { push(0, y); push(w - 1, y); }
    while (stack.length) {
      const k = stack.pop(), x = k % w, y = (k / w) | 0;
      out[k * 4 + 3] = 0;
      if (x > 0) push(x - 1, y); if (x < w - 1) push(x + 1, y); if (y > 0) push(x, y - 1); if (y < h - 1) push(x, y + 1);
    }
  }
  return piece;
}

module.exports = { readZip, findPieces, cropPiece };
