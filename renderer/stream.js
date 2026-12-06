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
    ultra: { name: "2K 60", label: "1440p · 60 fps (needs a fast PC and internet)", width: 2560, height: 1440, fps: 60, kbps: 16000, hint: "motion", pref: "balanced" },
  };
  const LIVE_EVERY = 10000, LIVE_GONE = 30000, WATCH_WAIT = 15000, HEARTBEAT = 25000;
  /* Remote control: the viewer asks, the streaming PC must press Allow every time. */
  const CTL_IDLE = 60000, CTL_HB = 5000, CTL_ASK_WAIT = 60000;
  const CTL_WHY = {
    stopped: "The PC stopped your control.", stream: "The stream ended, so control ended.", left: "Control ended.",
    idle: "Control ended: nothing came through for a minute.", viewer: "You stopped controlling.", locked: "VYRON on the PC was locked, so control ended.",
  };

  /* Keyboard: KeyboardEvent.code → Windows virtual-key number (the PC types with its own keyboard layout). */
  const VK = { Enter: 13, NumpadEnter: 13, Backspace: 8, Tab: 9, Escape: 27, Space: 32, ArrowLeft: 37, ArrowUp: 38, ArrowRight: 39, ArrowDown: 40,
    ShiftLeft: 160, ShiftRight: 161, ControlLeft: 162, ControlRight: 163, AltLeft: 164, AltRight: 165, MetaLeft: 91, MetaRight: 92,
    CapsLock: 20, Delete: 46, Insert: 45, Home: 36, End: 35, PageUp: 33, PageDown: 34, Minus: 189, Equal: 187, BracketLeft: 219, BracketRight: 221,
    Backslash: 220, Semicolon: 186, Quote: 222, Comma: 188, Period: 190, Slash: 191, Backquote: 192, IntlBackslash: 226, ContextMenu: 93,
    NumpadMultiply: 106, NumpadAdd: 107, NumpadSubtract: 109, NumpadDecimal: 110, NumpadDivide: 111, PrintScreen: 44, ScrollLock: 145, Pause: 19, NumLock: 144 };
  function vkFor(code) {
    code = String(code || "");
    if (VK[code]) return VK[code];
    let m;
    if ((m = /^Key([A-Z])$/.exec(code))) return m[1].charCodeAt(0);
    if ((m = /^Digit([0-9])$/.exec(code))) return 48 + +m[1];
    if ((m = /^Numpad([0-9])$/.exec(code))) return 96 + +m[1];
    if ((m = /^F([0-9]{1,2})$/.exec(code)) && +m[1] >= 1 && +m[1] <= 24) return 111 + +m[1];
    return 0;
  }
  /** Only these input messages exist; anything else is dropped. x/y are 0..1 of the shared screen. */
  function cleanInput(ev) {
    if (!ev || typeof ev !== "object") return null;
    const p = (n) => (typeof n === "number" && isFinite(n) ? Math.min(1, Math.max(0, n)) : null);
    const x = p(ev.x), y = p(ev.y);
    switch (ev.k) {
      case "hb": case "release": return { k: ev.k };
      case "move": return x === null || y === null ? null : { k: "move", x, y };
      case "down": case "up": return x === null || y === null || !["left", "right", "middle"].includes(ev.b) ? null : { k: ev.k, b: ev.b, x, y };
      case "wheel": {
        const w = (n) => (typeof n === "number" && isFinite(n) ? Math.max(-2400, Math.min(2400, Math.round(n))) : 0);
        const dx = w(ev.dx), dy = w(ev.dy);
        return x === null || y === null || (!dx && !dy) ? null : { k: "wheel", x, y, dx, dy };
      }
      case "key": return Number.isInteger(ev.vk) && ev.vk > 0 && ev.vk < 255 ? { k: "key", vk: ev.vk, down: !!ev.down } : null;
      case "text": {
        const s = typeof ev.s === "string" ? ev.s.replace(/[\u0000-\u0009\u000b-\u001f\u007f]/g, "").slice(0, 200) : "";
        return s ? { k: "text", s } : null;
      }
    }
    return null;
  }

  /** Lets the video start fast instead of creeping up from a blurry start (WebRTC starts at ~0.3 Mbps). */
  function boostSdp(sdp, kbps) {
    const start = Math.round(kbps * 0.6);
    return String(sdp).split(/(?=^m=)/m).map((sec) => (sec.startsWith("m=video")
      ? sec.replace(/^(a=fmtp:\d+ (?!.*x-google-start-bitrate).*?)(\r?)$/gm, `$1;x-google-start-bitrate=${start}$2`) : sec)).join("");
  }
  /** H.264 first: measured 1080p55 where VP8 gave 720p at the same speed, uses the graphics card when it can,
      and it's what iPhones play best. (Must be the receiver's codec list, or Chrome refuses it.) */
  function codecOrder(Receiver) {
    const all = Receiver?.getCapabilities?.("video")?.codecs || [];
    if (!all.some((c) => /h264/i.test(c.mimeType))) return [];
    const rank = (c) => (/h264/i.test(c.mimeType) ? 0 : 1);
    return [...all].sort((a, b) => rank(a) - rank(b));
  }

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
      this.watching = null; // { id, pc, stream, state, error, dc, ctl: null|"asking"|"on", ctlError }
      this.control = null; // streamer: { id, name, state: "asking"|"on", at, since, last }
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
    announce() { const s = this.sharing; this.send("live", { name: this.name, title: s.title, since: s.since, ctl: !!s.controllable }); }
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
          this.lives.set(from, { id: from, name: String(s.name || "Another device").slice(0, 80), title: String(s.title || "Screen").slice(0, 120), since: +s.since || this.now(), seen: this.now(), ctl: !!s.ctl });
          if (isNew) this.emit("live", this.lives.get(from));
          this.changed(); return;
        }
        case "ended": {
          this.lives.delete(from);
          if (this.watching?.id === from) { this.closeWatch(); this.emit("ended", { id: from }); }
          this.changed(); return;
        }
        case "ctl-ask": return this.ctlAsk(from, s);
        case "ctl-stop": return this.control?.id === from && this.stopControl("viewer");
        case "ctl-ok": case "ctl-no": case "ctl-end": return this.ctlReply(from, s);
        case "watch": return this.sharing && this.addViewer(from);
        case "leave": return this.dropViewer(from);
        case "offer": return this.gotOffer(from, s.sdp);
        case "answer": {
          const v = this.sharing?.viewers.get(from); if (!v) return;
          await v.pc.setRemoteDescription({ type: s.sdp.type, sdp: boostSdp(s.sdp.sdp, this.sharing.q.kbps) }); v.ready = true;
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
    /** opts.control: a whole screen is shared, so viewers may ask for control (the PC still has to press Allow). */
    startShare(stream, title, quality, opts = {}) {
      if (this.sharing) this.stopShare();
      this.sharing = { stream, title: title || "Screen", since: this.now(), viewers: new Map(), q: QUALITY[quality] || QUALITY.balanced, controllable: !!opts.control };
      const v = stream.getVideoTracks?.()[0];
      if (v) v.onended = () => this.stopShare(); // stopped from Windows ("Stop sharing")
      this.announce();
      this.changed();
    }
    stopShare() {
      const s = this.sharing; if (!s) return;
      this.stopControl("stream");
      this.sharing = null;
      for (const v of s.viewers.values()) { try { v.pc.close(); } catch { /* */ } }
      for (const t of s.stream.getTracks?.() || []) { try { t.stop(); } catch { /* */ } }
      this.send("ended");
      this.changed();
    }
    /** Bitrate/fps cap and what to give up first when the PC or network can't keep up. */
    async tune(sender, q) {
      try {
        const p = sender.getParameters(); p.encodings = p.encodings?.length ? p.encodings : [{}];
        p.encodings[0].maxBitrate = q.kbps * 1000; p.encodings[0].maxFramerate = q.fps;
        p.encodings[0].priority = "high"; p.encodings[0].networkPriority = "high";
        p.degradationPreference = q.pref || (q.hint === "motion" ? "maintain-framerate" : "maintain-resolution");
        await sender.setParameters(p);
      } catch { /* the browser picks */ }
    }
    /** Change quality while live: no need to stop and go live again. */
    async setQuality(key) {
      const s = this.sharing, q = QUALITY[key]; if (!s || !q) return false;
      s.q = q; s.slowSince = 0;
      const t = s.stream.getVideoTracks?.()[0];
      if (t) {
        try { t.contentHint = q.hint; } catch { /* */ }
        try { await t.applyConstraints({ width: { max: q.width }, height: { max: q.height }, frameRate: { ideal: q.fps, max: q.fps } }); } catch { /* keeps the old size */ }
      }
      for (const v of s.viewers.values()) if (v.sender) await this.tune(v.sender, q);
      this.changed(); return true;
    }
    /** Live numbers for the screen: what is sent (when live) and what arrives (when watching). */
    async stats() {
      const out = { send: null, recv: null }, now = this.now();
      const read = async (pc, type, mem) => {
        if (!pc?.getStats) return null;
        let r = null, rep;
        try { rep = await pc.getStats(); } catch { return null; }
        rep.forEach((x) => { if (x.type === type && x.kind === "video") r = x; });
        if (!r) return null;
        const bytes = r.bytesSent ?? r.bytesReceived ?? 0;
        const kbps = mem.at && now > mem.at ? Math.round(((bytes - mem.bytes) * 8) / (now - mem.at)) : 0;
        mem.at = now; mem.bytes = bytes;
        let codec = ""; try { codec = String(rep.get(r.codecId)?.mimeType || "").replace(/^video\//, ""); } catch { /* */ }
        return { w: r.frameWidth || 0, h: r.frameHeight || 0, fps: Math.round(r.framesPerSecond || 0), kbps: Math.max(0, kbps), codec, why: r.qualityLimitationReason || "none" };
      };
      const s = this.sharing;
      if (s) {
        const v = [...s.viewers.values()].find((x) => x.state === "connected");
        if (v) {
          out.send = await read(v.pc, "outbound-rtp", v.mem = v.mem || {});
          if (out.send) {
            const slow = out.send.why === "cpu" || out.send.why === "bandwidth";
            s.slowSince = slow ? s.slowSince || now : 0;
            out.send.slowFor = slow ? now - s.slowSince : 0;
            out.send.target = s.q;
          }
        }
      }
      const w = this.watching;
      if (w?.pc) out.recv = await read(w.pc, "inbound-rtp", w.mem = w.mem || {});
      return out;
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
          v.sender = sender;
          await this.tune(sender, s.q);
          try {
            const order = codecOrder(this.o.RTCRtpReceiver || root.RTCRtpReceiver);
            const tr = order.length && v.pc.getTransceivers?.().find((x) => x.sender === sender);
            if (tr?.setCodecPreferences) tr.setCodecPreferences(order);
          } catch { /* keep the default codec */ }
        }
      }
      // Remote control input comes back on this channel (used only after the PC presses Allow).
      if (s.controllable && v.pc.createDataChannel) {
        try { v.dc = v.pc.createDataChannel("input", { ordered: true }); v.dc.onmessage = (e) => this.gotInput(id, e.data); } catch { /* no control */ }
        // Mouse moves get their own fast lane: never resent, never waits behind a lost packet (the next move replaces it).
        try { v.mv = v.pc.createDataChannel("move", { ordered: false, maxRetransmits: 0 }); v.mv.onmessage = (e) => this.gotInput(id, e.data); } catch { /* moves use "input" */ }
      }
      const offer = await v.pc.createOffer();
      offer.sdp = boostSdp(offer.sdp, s.q.kbps);
      await v.pc.setLocalDescription(offer);
      this.send("offer", { to: id, sdp: { type: offer.type, sdp: offer.sdp } });
      this.changed();
    }
    dropViewer(id, quiet) {
      const v = this.sharing?.viewers.get(id); if (!v) return;
      if (this.control?.id === id) this.stopControl("left");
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
      w.pc.ondatachannel = (e) => {
        if (this.watching !== w) return;
        if (e.channel?.label === "input") { w.dc = e.channel; this.changed(); }
        if (e.channel?.label === "move") w.mv = e.channel;
      };
      w.pc.ontrack = (e) => {
        // Show each picture as soon as it arrives (no extra waiting buffer): less delay when you control the PC.
        try { if (e.receiver) { if ("jitterBufferTarget" in e.receiver) e.receiver.jitterBufferTarget = 0; e.receiver.playoutDelayHint = 0; } } catch { /* older browser */ }
        w.stream = e.streams?.[0] || w.stream; if (w.state !== "live") { w.state = "live"; w.error = null; } this.changed(); };
      await w.pc.setRemoteDescription(sdp); w.ready = true;
      for (const c of w.queue.splice(0)) await w.pc.addIceCandidate(c).catch(() => {});
      const ans = await w.pc.createAnswer();
      await w.pc.setLocalDescription(ans);
      this.send("answer", { to: from, sdp: { type: ans.type, sdp: ans.sdp } });
    }
    closeWatch() {
      const w = this.watching; if (!w) return;
      this.watching = null;
      this.T.ct(w.timer); this.T.ct(w.ctlAskTimer); this.T.ci(w.hb);
      if (w.pc) { try { w.pc.close(); } catch { /* */ } }
    }
    stopWatching() {
      const w = this.watching; if (!w) return;
      this.send("leave", { to: w.id });
      this.closeWatch();
      this.changed();
    }

    /* ---------- remote control: streaming PC side ---------- */
    ctlAsk(from, s) {
      const sh = this.sharing;
      const no = (why) => this.send("ctl-no", { to: from, why });
      if (!sh || !sh.controllable) return no("This stream can't be controlled. The PC has to share a whole screen.");
      if (!sh.viewers.has(from)) return no("Watch the stream first.");
      if (this.control && this.control.id !== from) return no(this.control.state === "on" ? "Someone else is controlling this PC right now." : "Someone else is asking right now. Try again in a moment.");
      if (this.control?.state === "on") return this.send("ctl-ok", { to: from }); // asked again while already allowed
      this.T.ct(this.ctlAskTimer);
      const c = this.control = { id: from, name: String(s.name || "Another device").slice(0, 60), state: "asking", at: this.now() };
      this.ctlAskTimer = this.T.st(() => { if (this.control === c && c.state === "asking") this.answerControl(false, "Nobody answered on the PC."); }, CTL_ASK_WAIT);
      this.emit("ctl-ask", c);
      this.changed();
    }
    /** The person at the PC pressed Allow (yes) or Deny. Never called by itself. */
    answerControl(yes, why) {
      const c = this.control; if (!c || c.state !== "asking") return false;
      this.T.ct(this.ctlAskTimer);
      if (!yes || !this.sharing?.viewers.has(c.id)) {
        this.control = null;
        this.send("ctl-no", { to: c.id, why: why || "The PC said no." });
        this.changed(); return false;
      }
      c.state = "on"; c.since = c.last = this.now();
      this.send("ctl-ok", { to: c.id });
      this.ctlTimer = this.T.si(() => { if (this.control === c && this.now() - c.last > CTL_IDLE) this.stopControl("idle"); }, CTL_HB);
      this.emit("ctl-on", c);
      this.changed(); return true;
    }
    /** Ends control right away (Stop button, panic key, stream stopped, viewer left, idle, locked). */
    stopControl(why = "stopped") {
      const c = this.control; if (!c) return;
      this.control = null;
      this.T.ct(this.ctlAskTimer); this.T.ci(this.ctlTimer);
      this.send(c.state === "on" ? "ctl-end" : "ctl-no", { to: c.id, why });
      if (c.state === "on") this.emit("ctl-off", { id: c.id, name: c.name, why });
      this.changed();
    }
    gotInput(from, data) {
      const c = this.control;
      if (!c || c.state !== "on" || c.id !== from || typeof data !== "string" || data.length > 2000) return;
      let ev; try { ev = cleanInput(JSON.parse(data)); } catch { return; }
      if (!ev) return;
      c.last = this.now();
      if (ev.k !== "hb") this.emit("input", ev);
    }

    /* ---------- remote control: viewer side ---------- */
    canAskControl() { const w = this.watching; return !!(w && w.state === "live" && this.lives.get(w.id)?.ctl); }
    askControl(name) {
      const w = this.watching; if (!w || w.state !== "live" || w.ctl) return false;
      w.ctl = "asking"; w.ctlError = null;
      if (!this.send("ctl-ask", { to: w.id, name: name || this.name })) { w.ctl = null; w.ctlError = "Not connected to the live service yet."; this.changed(); return false; }
      w.ctlAskTimer = this.T.st(() => { if (this.watching === w && w.ctl === "asking") { w.ctl = null; w.ctlError = "The PC didn't answer."; this.changed(); } }, CTL_ASK_WAIT + 5000);
      this.changed(); return true;
    }
    ctlReply(from, s) {
      const w = this.watching; if (!w || w.id !== from) return;
      this.T.ct(w.ctlAskTimer);
      if (s.t === "ctl-ok") {
        if (w.ctl !== "on") { w.ctl = "on"; w.ctlError = null; this.T.ci(w.hb); w.hb = this.T.si(() => this.input({ k: "hb" }), CTL_HB); this.emit("ctl-ok", { id: from }); }
      } else {
        const was = w.ctl; w.ctl = null; this.T.ci(w.hb);
        w.ctlError = s.t === "ctl-no" ? String(s.why || "The PC said no.").slice(0, 160) : CTL_WHY[s.why] || CTL_WHY.left;
        if (was === "on") this.emit("ctl-end", { id: from, why: s.why });
      }
      this.changed();
    }
    releaseControl() {
      const w = this.watching; if (!w?.ctl) return;
      this.send("ctl-stop", { to: w.id });
      w.ctl = null; w.ctlError = null; this.T.ci(w.hb); this.T.ct(w.ctlAskTimer);
      this.changed();
    }
    /** Send one input to the PC you control. Returns false when it can't. */
    input(ev) {
      const w = this.watching;
      if (!w || w.ctl !== "on" || !w.dc || w.dc.readyState !== "open") return false;
      const e = cleanInput(ev); if (!e) return false;
      // Moves: fast lane, and skipped while the line is backed up (the next move is newer anyway).
      const ch = e.k === "move" && w.mv?.readyState === "open" ? w.mv : w.dc;
      if (e.k === "move" && ch.bufferedAmount > 16384) return true;
      try { ch.send(JSON.stringify(e)); return true; } catch { return false; }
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

  const api = { Live, joinError, ICE, QUALITY, RemotePC, RemoteClient, slimState, slimTask, REMOTE_METHODS, vkFor, cleanInput, CTL_WHY, boostSdp };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.VStream = api;
})(typeof window !== "undefined" ? window : globalThis);
