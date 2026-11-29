/* VYRON Stream: live screen share to your other devices on the same VYRON account (like Discord screen share).
   - Video goes straight between the devices (WebRTC). Nothing is saved anywhere.
   - The devices find each other through Supabase Realtime (the account service VYRON already uses):
     a private channel "vyron-stream:<your account id>" that only your own account can join.
   Works in the renderer (window.VStream) and in Node for tests (module.exports). */
(function (root) {
  "use strict";
  const ICE = [{ urls: ["stun:stun.l.google.com:19302", "stun:stun1.l.google.com:19302"] }];
  /* Like Discord's stream quality: smaller pictures and capped bitrate keep it smooth. */
  const QUALITY = {
    smooth: { name: "Smooth", label: "720p · 30 fps", width: 1280, height: 720, fps: 30, kbps: 2500, hint: "motion" },
    balanced: { name: "Balanced", label: "1080p · 30 fps", width: 1920, height: 1080, fps: 30, kbps: 4500, hint: "motion" },
    sharp: { name: "Sharp text", label: "1440p · 15 fps", width: 2560, height: 1440, fps: 15, kbps: 6000, hint: "detail" },
  };
  const LIVE_EVERY = 10000, LIVE_GONE = 30000, WATCH_WAIT = 15000, HEARTBEAT = 25000;

  /** Friendly text for a channel join that was refused. */
  function joinError(resp) {
    const r = String(resp?.reason || resp?.message || resp || "");
    if (/unauthori[sz]ed|permission|not allowed|rls|policy/i.test(r)) return "SETUP";
    if (/jwt|token|expired/i.test(r)) return "Couldn't sign in to the live service. VYRON tries again by itself.";
    return r || "The live service didn't answer.";
  }

  class Live {
    /**
     * opts: { getAuth: async () => ({ url, key, token, userId, name }), deviceId, WebSocket, RTCPeerConnection,
     *         onChange(), onEvent(type, data), now(), setTimeout, clearTimeout, setInterval, clearInterval }
     */
    constructor(o) {
      this.o = o;
      this.me = o.deviceId;
      this.WS = o.WebSocket; this.PC = o.RTCPeerConnection;
      this.now = o.now || Date.now;
      this.T = { // called as plain functions (the browser's timers break when called on another object)
        st: o.setTimeout || ((f, ms) => setTimeout(f, ms)), ct: o.clearTimeout || ((t) => clearTimeout(t)),
        si: o.setInterval || ((f, ms) => setInterval(f, ms)), ci: o.clearInterval || ((t) => clearInterval(t)) };
      this.status = "off"; this.error = null;
      this.lives = new Map(); // deviceId -> { id, name, title, since, seen }
      this.sharing = null; // { stream, title, since, viewers: Map(deviceId -> { pc, state }) }
      this.watching = null; // { id, pc, stream, state, error }
      this.ref = 0; this.joinRef = null; this.joined = false; this.ws = null; this.tries = 0; this.closed = false;
      this.name = "This PC";
    }

    changed() { try { this.o.onChange?.(); } catch { /* ui */ } }
    emit(type, data) { try { this.o.onEvent?.(type, data); } catch { /* ui */ } }

    /* ---------- channel (Supabase Realtime, Phoenix protocol vsn 1.0.0) ---------- */
    async start() {
      this.closed = false;
      if (this.ws) return;
      this.status = "connecting"; this.changed();
      let a;
      try { a = await this.o.getAuth(); } catch (e) { return this.fail(e.message || "Sign in first"); }
      if (!a?.url || !a?.token) return this.fail("Sign in to your VYRON account first.");
      this.auth = a; this.name = a.name || this.name;
      this.topic = "realtime:vyron-stream:" + a.userId;
      const ws = new this.WS(String(a.url).replace(/^http/, "ws").replace(/\/+$/, "") + "/realtime/v1/websocket?apikey=" + encodeURIComponent(a.key) + "&vsn=1.0.0");
      this.ws = ws;
      ws.onopen = () => {
        this.joinRef = String(++this.ref);
        this.raw({ topic: this.topic, event: "phx_join", ref: this.joinRef, join_ref: this.joinRef,
          payload: { config: { broadcast: { self: false, ack: false }, private: true }, access_token: a.token } });
        this.beat = this.T.si(() => { this.raw({ topic: "phoenix", event: "heartbeat", payload: {}, ref: String(++this.ref) }); this.sweep(); }, HEARTBEAT);
      };
      ws.onmessage = (e) => { let m; try { m = JSON.parse(e.data); } catch { return; } this.onMsg(m); };
      ws.onclose = () => this.dropped();
      ws.onerror = () => { /* onclose follows */ };
    }
    raw(m) { if (this.ws && this.ws.readyState === 1) this.ws.send(JSON.stringify(m)); }
    send(t, data = {}) {
      if (!this.joined) return false;
      this.raw({ topic: this.topic, event: "broadcast", ref: String(++this.ref), join_ref: this.joinRef, payload: { type: "broadcast", event: "s", payload: { ...data, t, from: this.me } } });
      return true;
    }
    fail(msg) {
      this.status = "error"; this.error = msg; this.changed();
    }
    dropped() {
      this.T.ci(this.beat); this.T.ci(this.liveTimer); this.T.ci(this.tokenTimer);
      this.ws = null; this.joined = false;
      if (this.closed) return;
      if (this.status !== "error") { this.status = "connecting"; this.changed(); }
      const wait = [2000, 5000, 10000, 30000][Math.min(this.tries++, 3)];
      this.retry = this.T.st(() => this.start(), this.status === "error" && this.error === "SETUP" ? 60000 : wait);
    }
    stop() {
      this.closed = true;
      this.stopShare(); this.stopWatching();
      this.T.ct(this.retry);
      if (this.ws) { try { this.ws.close(); } catch { /* gone */ } }
      this.dropped();
      this.status = "off"; this.lives.clear(); this.changed();
    }

    onMsg(m) {
      if (m.topic !== this.topic) return;
      if (m.event === "phx_reply" && m.ref === this.joinRef) {
        if (m.payload?.status !== "ok") {
          const err = joinError(m.payload?.response);
          this.errorRaw = String(m.payload?.response?.reason || m.payload?.response?.message || JSON.stringify(m.payload?.response || "")).slice(0, 300);
          this.fail(err); try { this.ws.close(); } catch { /* */ }
          return;
        }
        this.joined = true; this.tries = 0; this.status = "on"; this.error = null; this.errorRaw = null;
        this.send("ask");
        if (this.sharing) this.announce();
        this.liveTimer = this.T.si(() => this.sharing && this.announce(), LIVE_EVERY);
        // keep the channel's sign-in fresh (access tokens last an hour)
        this.tokenTimer = this.T.si(async () => { try { const a = await this.o.getAuth(); if (a?.token) this.raw({ topic: this.topic, event: "access_token", ref: String(++this.ref), join_ref: this.joinRef, payload: { access_token: a.token } }); } catch { /* next time */ } }, 20 * 60000);
        this.changed();
        return;
      }
      if (m.event === "system" && m.payload?.status === "error") { this.errorRaw = String(m.payload?.message || "").slice(0, 300); this.fail(joinError(m.payload)); return; }
      if (m.event === "phx_error" || m.event === "phx_close") { try { this.ws.close(); } catch { /* */ } return; }
      if (m.event === "broadcast" && m.payload?.event === "s") this.onSignal(m.payload.payload || {});
    }

    /* ---------- who's live ---------- */
    announce() { const s = this.sharing; this.send("live", { name: this.name, title: s.title, since: s.since }); }
    sweep() {
      const t = this.now(); let any = false;
      for (const [id, l] of this.lives) if (t - l.seen > LIVE_GONE) { this.lives.delete(id); any = true; }
      if (any) this.changed();
    }
    liveList() { this.sweep(); return [...this.lives.values()].sort((a, b) => b.since - a.since); }
    /** Messages that aren't about the video go to whoever listens (the phone remote). */
    other(s, from) { for (const f of this.listeners || []) { try { f(s, from); } catch { /* listener */ } } }
    listen(f) { (this.listeners = this.listeners || []).push(f); }

    async onSignal(s) {
      const from = String(s.from || "");
      if (!from || from === this.me) return;
      if (s.to && s.to !== this.me) return;
      switch (s.t) {
        case "ask": if (this.sharing) this.announce(); return this.other(s, from);
        default: return this.other(s, from); // the phone remote (see RemotePC / RemoteClient below)
        case "live": {
          const isNew = !this.lives.has(from);
          this.lives.set(from, { id: from, name: String(s.name || "Another device").slice(0, 80), title: String(s.title || "Screen").slice(0, 120), since: +s.since || this.now(), seen: this.now() });
          if (isNew) this.emit("live", this.lives.get(from));
          this.changed(); return;
        }
        case "ended": {
          this.lives.delete(from);
          if (this.watching?.id === from) { this.closeWatch(); this.emit("ended", { id: from }); }
          this.changed(); return;
        }
        case "watch": return this.sharing && this.addViewer(from);
        case "leave": return this.dropViewer(from);
        case "offer": return this.gotOffer(from, s.sdp);
        case "answer": {
          const v = this.sharing?.viewers.get(from); if (!v) return;
          await v.pc.setRemoteDescription(s.sdp); v.ready = true;
          for (const c of v.queue.splice(0)) await v.pc.addIceCandidate(c).catch(() => {});
          return;
        }
        case "ice": {
          const p = this.sharing?.viewers.get(from) || (this.watching?.id === from ? this.watching : null);
          if (!p?.pc || !s.c) return;
          if (!p.ready) { p.queue.push(s.c); return; }
          await p.pc.addIceCandidate(s.c).catch(() => {});
          return;
        }
      }
    }

    makePC(peer, onState) {
      const pc = new this.PC({ iceServers: ICE });
      pc.onicecandidate = (e) => { if (e.candidate) this.send("ice", { to: peer, c: e.candidate.toJSON ? e.candidate.toJSON() : e.candidate }); };
      pc.onconnectionstatechange = () => onState(pc.connectionState);
      return pc;
    }

    /* ---------- sharing (this device goes live) ---------- */
    startShare(stream, title, quality) {
      if (this.sharing) this.stopShare();
      this.sharing = { stream, title: title || "Screen", since: this.now(), viewers: new Map(), q: QUALITY[quality] || QUALITY.balanced };
      const v = stream.getVideoTracks?.()[0];
      if (v) v.onended = () => this.stopShare(); // stopped from Windows ("Stop sharing")
      this.announce();
      this.changed();
    }
    stopShare() {
      const s = this.sharing; if (!s) return;
      this.sharing = null;
      for (const v of s.viewers.values()) { try { v.pc.close(); } catch { /* */ } }
      for (const t of s.stream.getTracks?.() || []) { try { t.stop(); } catch { /* */ } }
      this.send("ended");
      this.changed();
    }
    viewerCount() { return this.sharing ? [...this.sharing.viewers.values()].filter((v) => v.state === "connected").length : 0; }
    async addViewer(id) {
      const s = this.sharing;
      this.dropViewer(id, true);
      const v = { pc: null, state: "connecting", ready: false, queue: [] };
      v.pc = this.makePC(id, (st) => { v.state = st; if (st === "failed" || st === "closed") this.dropViewer(id, true); this.changed(); });
      s.viewers.set(id, v);
      for (const t of s.stream.getTracks()) {
        const sender = v.pc.addTrack(t, s.stream);
        if (t.kind === "video" && sender?.setParameters) { // cap the bitrate and frame rate so it stays smooth
          try {
            const p = sender.getParameters(); p.encodings = p.encodings?.length ? p.encodings : [{}];
            p.encodings[0].maxBitrate = s.q.kbps * 1000; p.encodings[0].maxFramerate = s.q.fps;
            p.degradationPreference = s.q.hint === "motion" ? "maintain-framerate" : "maintain-resolution";
            await sender.setParameters(p);
          } catch { /* the browser picks */ }
        }
      }
      const offer = await v.pc.createOffer();
      await v.pc.setLocalDescription(offer);
      this.send("offer", { to: id, sdp: { type: offer.type, sdp: offer.sdp } });
      this.changed();
    }
    dropViewer(id, quiet) {
      const v = this.sharing?.viewers.get(id); if (!v) return;
      this.sharing.viewers.delete(id);
      try { v.pc.close(); } catch { /* */ }
      if (!quiet) this.changed();
    }

    /* ---------- watching another device ---------- */
    watch(id) {
      if (this.watching) this.stopWatching();
      this.watching = { id, pc: null, stream: null, state: "connecting", error: null, ready: false, queue: [] };
      if (!this.send("watch", { to: id })) { this.watching.state = "failed"; this.watching.error = "Not connected to the live service yet."; }
      const w = this.watching;
      w.timer = this.T.st(() => { if (this.watching === w && w.state === "connecting" && !w.pc) { w.state = "failed"; w.error = "That device didn't answer. Is VYRON still open there?"; this.changed(); } }, WATCH_WAIT);
      this.changed();
    }
    async gotOffer(from, sdp) {
      const w = this.watching;
      if (!w || w.id !== from || !sdp) return;
      if (w.pc) { try { w.pc.close(); } catch { /* */ } }
      w.ready = false; w.queue = [];
      w.pc = this.makePC(from, (st) => {
        if (this.watching !== w) return;
        if (st === "connected") { w.state = "live"; w.error = null; }
        if (st === "failed") { w.state = "failed"; w.error = "Couldn't connect. The two networks may block direct connections (school/work Wi-Fi). Try both on the same Wi-Fi."; }
        this.changed();
      });
      w.pc.ontrack = (e) => { w.stream = e.streams?.[0] || w.stream; if (w.state !== "live") { w.state = "live"; w.error = null; } this.changed(); };
      await w.pc.setRemoteDescription(sdp); w.ready = true;
      for (const c of w.queue.splice(0)) await w.pc.addIceCandidate(c).catch(() => {});
      const ans = await w.pc.createAnswer();
      await w.pc.setLocalDescription(ans);
      this.send("answer", { to: from, sdp: { type: ans.type, sdp: ans.sdp } });
    }
    closeWatch() {
      const w = this.watching; if (!w) return;
      this.watching = null;
      this.T.ct(w.timer);
      if (w.pc) { try { w.pc.close(); } catch { /* */ } }
    }
    stopWatching() {
      const w = this.watching; if (!w) return;
      this.send("leave", { to: w.id });
      this.closeWatch();
      this.changed();
    }
  }

  /* ================= Phone remote =================
     The VYRON phone app talks to VYRON on your PC over the same private channel:
     the phone asks ("ask"), the PC answers with a small picture of its state ("pc"),
     and the phone runs a short list of actions on the PC ("rpc" → "rpc-r"). */
  const REMOTE_METHODS = ["claudeSend", "claudeStop", "claudeNewTask", "claudeStartTask", "claudeNewChat", "pcAnswer", "teamPlan", "teamRevise", "teamAccept", "task"];
  const PHONE_AWAY = 120000, PC_GONE = 40000, RPC_WAIT = 20000, TASK_BUDGET = 60000;
  const clip = (s, n) => { s = String(s ?? ""); return s.length > n ? s.slice(0, n - 1) + "…" : s; };
  const noContext = (t) => String(t || "").replace(/^\[VYRON project:[^\n]*\]\n/, "");

  /** The PC's state, made small enough to send to the phone often. */
  function slimState(S, name) {
    const C = S?.claude || {};
    return {
      name,
      claude: { running: C.running || 0, queued: C.queued || 0, loggedIn: C.auth ? !!C.auth.loggedIn : null,
        tasks: (C.tasks || []).slice(0, 20).map((t) => ({ id: t.id, title: clip(t.title, 80), role: t.role || null, busy: !!t.busy, queued: !!t.queued, at: t.at || 0, last: clip(t.last, 120), count: t.count || 0, now: t.now ? clip(t.now, 120) : null })) },
      teams: (S?.teams || []).slice(-6).reverse().map((t) => ({ id: t.id, status: t.status, phase: t.phase || null, error: t.error ? clip(t.error, 300) : null, createdAt: t.createdAt || 0, idea: clip(t.idea, 200),
        plan: t.plan ? { title: clip(t.plan.title, 120), summary: clip(t.plan.summary, 600), features: (t.plan.features || []).slice(0, 12).map((f) => clip(f, 120)) } : null,
        cofounderTaskId: t.cofounderTaskId || null })),
      asks: (S?.pc?.asks || []).map((a) => ({ id: a.id, what: clip(a.what, 300), at: a.at })),
      project: (S?.projects || []).find((p) => p.id === S?.activeProjectId)?.name || null,
    };
  }
  /** One chat for the phone: the newest messages that fit. */
  function slimTask(S, id) {
    const t = (S?.claude?.tasks || []).find((x) => x.id === id);
    if (!t) throw new Error("That chat is gone.");
    const out = []; let size = 0;
    for (const m of [...(t.messages || [])].reverse()) {
      if (!["user", "assistant", "error"].includes(m.role)) continue;
      const text = clip(m.role === "user" ? noContext(m.text) : m.text, 4000);
      size += text.length; if (size > TASK_BUDGET && out.length) break;
      out.unshift({ role: m.role, text, at: m.at || 0 });
      if (out.length >= 60) break;
    }
    return { id: t.id, title: t.title, busy: !!t.busy, now: t.now || null, todos: t.todos || null, messages: out };
  }

  /** PC side: answers the phone. call(method, args) runs a VYRON action; state() is the app's state. */
  class RemotePC {
    constructor({ live, call, state, name, now }) {
      this.live = live; this.call = call; this.state = state; this.name = name || null; this.now = now || Date.now;
      this.phoneAt = 0;
      live.listen((s, from) => this.onMsg(s, from));
    }
    phoneNear() { return this.now() - this.phoneAt < PHONE_AWAY; }
    announce() { const n = this.name || this.live.name || "PC"; return this.live.send("pc", { name: n, state: slimState(this.state(), n) }); }
    /** The PC's state changed: tell the phone (only when one is open). */
    changed() { if (this.phoneNear()) this.announce(); }
    async onMsg(s, from) {
      if (s.t === "ask") { if (s.phone) this.phoneAt = this.now(); this.announce(); return; }
      if (s.t !== "rpc") return;
      this.phoneAt = this.now();
      const reply = (ok, v) => this.live.send("rpc-r", { to: from, id: s.id, ok, ...(ok ? { value: v === undefined ? null : v } : { error: String(v?.message || v) }) });
      if (!REMOTE_METHODS.includes(s.method)) return reply(false, "The phone can't do that.");
      try {
        if (s.method === "task") return reply(true, slimTask(this.state(), (s.args || [])[0]));
        const v = await this.call(s.method, Array.isArray(s.args) ? s.args : []);
        reply(true, v);
        this.announce();
      } catch (e) { reply(false, e); }
    }
  }

  /** Phone side: finds your PC and runs actions on it. */
  class RemoteClient {
    constructor({ live, now, setTimeout: st, clearTimeout: ct, onChange }) {
      this.live = live; this.now = now || Date.now; this.onChange = onChange;
      this.st = st || ((f, ms) => setTimeout(f, ms)); this.ct = ct || ((t) => clearTimeout(t));
      this.pcs = new Map(); this.waiting = new Map(); this.n = 0; this.want = null;
      live.listen((s, from) => this.onMsg(s, from));
    }
    ping() { return this.live.send("ask", { phone: true }); }
    onMsg(s, from) {
      if (s.t === "pc") { this.pcs.set(from, { id: from, name: clip(s.name || "PC", 80), state: s.state || {}, seen: this.now() }); this.onChange?.(); return; }
      if (s.t === "rpc-r") {
        const w = this.waiting.get(s.id); if (!w) return;
        this.waiting.delete(s.id); this.ct(w.timer);
        s.ok ? w.resolve(s.value) : w.reject(new Error(s.error || "Your PC said no."));
      }
    }
    pcList() { const t = this.now(); return [...this.pcs.values()].filter((p) => t - p.seen < PC_GONE).sort((a, b) => b.seen - a.seen); }
    /** The PC you picked (or the newest one that's online). */
    pc() { const l = this.pcList(); return l.find((p) => p.id === this.want) || l[0] || null; }
    call(method, ...args) {
      const pc = this.pc();
      if (!pc) return Promise.reject(new Error("Your PC isn't online. Open VYRON on your PC."));
      const id = "r" + ++this.n + "-" + Math.random().toString(36).slice(2, 7);
      return new Promise((resolve, reject) => {
        if (!this.live.send("rpc", { to: pc.id, id, method, args })) return reject(new Error("Not connected yet. Try again in a moment."));
        const timer = this.st(() => { if (this.waiting.delete(id)) reject(new Error("Your PC didn't answer. Is VYRON still open there?")); }, RPC_WAIT);
        this.waiting.set(id, { resolve, reject, timer });
      });
    }
  }

  const api = { Live, joinError, ICE, QUALITY, RemotePC, RemoteClient, slimState, slimTask, REMOTE_METHODS };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.VStream = api;
})(typeof window !== "undefined" ? window : globalThis);
