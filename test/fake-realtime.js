// Dev/test only: a fake Supabase Realtime (same Phoenix messages and the same "only your own channel" rule
// as the Stream SQL policy) and a fake WebRTC, so devices can talk without a network.
/* ---------- fake Supabase Realtime ---------- */
function fakeRealtime({ policy = true } = {}) {
  const tokens = new Map(); // access token -> user id
  const sockets = new Set();
  const frames = [];
  class WS {
    constructor(url) {
      this.url = url; this.readyState = 0; this.topics = new Set(); sockets.add(this);
      setImmediate(() => { this.readyState = 1; this.onopen?.(); });
    }
    send(text) {
      const m = JSON.parse(text); frames.push(m);
      setImmediate(() => hub(this, m));
    }
    close() { if (this.readyState === 3) return; this.readyState = 3; sockets.delete(this); setImmediate(() => this.onclose?.()); }
    deliver(m) { if (this.readyState === 1) this.onmessage?.({ data: JSON.stringify(m) }); }
  }
  function hub(ws, m) {
    if (m.event === "phx_join") {
      const uid = tokens.get(m.payload?.access_token);
      const sub = m.topic.replace(/^realtime:/, "");
      const ok = policy && uid && m.payload.config?.private === true && sub === "vyron-stream:" + uid;
      if (ok) ws.topics.add(m.topic);
      return ws.deliver({ topic: m.topic, event: "phx_reply", ref: m.ref, payload: ok ? { status: "ok", response: {} } : { status: "error", response: { reason: "Unauthorized: You do not have permissions to read from this Channel topic: " + sub } } });
    }
    if (m.event === "broadcast" && ws.topics.has(m.topic)) {
      for (const o of sockets) if (o !== ws && o.topics.has(m.topic)) o.deliver({ topic: m.topic, event: "broadcast", payload: m.payload });
    }
  }
  return { WS, tokens, frames, sockets };
}

/* ---------- fake WebRTC (pairs the two ends through the SDP text) ---------- */
const pcs = new Map();
let pcN = 0;
class PC {
  constructor() { this.id = "pc" + ++pcN; pcs.set(this.id, this); this.tracks = []; this.connectionState = "new"; this.cands = []; }
  addTrack(t, s) { this.tracks.push(t); this.stream = s; }
  async createOffer() { return { type: "offer", sdp: "offer-from:" + this.id }; }
  async createAnswer() { return { type: "answer", sdp: "answer-from:" + this.id }; }
  async setLocalDescription(d) { this.local = d; setImmediate(() => this.onicecandidate?.({ candidate: { candidate: "cand-" + this.id, toJSON() { return { candidate: this.candidate }; } } })); }
  async setRemoteDescription(d) {
    this.remoteDescription = d;
    this.peer = pcs.get(d.sdp.split(":")[1]);
    if (d.type === "answer") { // the sharer got the answer: both ends connect, the viewer gets the video
      for (const p of [this, this.peer]) { p.connectionState = "connected"; p.onconnectionstatechange?.(); }
      this.peer.ontrack?.({ streams: [this.stream] });
    }
  }
  async addIceCandidate(c) { this.cands.push(c); }
  close() { this.connectionState = "closed"; this.closed = true; }
}
function fakeStream() {
  const v = { kind: "video", stopped: false, stop() { this.stopped = true; } };
  return { v, getTracks: () => [v], getVideoTracks: () => [v] };
}

module.exports = { fakeRealtime, PC, fakeStream };
