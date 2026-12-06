// Stream: live screen share between devices on the same VYRON account.
// A fake Supabase Realtime (same Phoenix messages and the same "only your own channel" rule as the SQL policy)
// and a fake WebRTC stand in for the network, so two "PCs" can go live, watch, stop and leave.
const assert = require("assert");
const { Live, joinError } = require("../renderer/stream");

let passed = 0, failed = 0;
async function test(name, fn) {
  try { await fn(); passed++; console.log("  ✓", name); }
  catch (e) { failed++; console.log("  ✗", name, "\n     ", e.message); }
}
const tick = () => new Promise((r) => setImmediate(r));
const settle = async (n = 30) => { for (let i = 0; i < n; i++) await tick(); };

const { fakeRealtime, PC, fakeStream } = require("./fake-realtime");

/* ---------- devices ---------- */
let clock = 1_000_000;
const noTimers = { setInterval: () => 0, clearInterval: () => {}, setTimeout: () => 0, clearTimeout: () => {} };
function device(rt, { id, user, token, name }) {
  rt.tokens.set(token, user);
  const events = [];
  const d = new Live({
    deviceId: id, WebSocket: rt.WS, RTCPeerConnection: PC, now: () => clock, ...noTimers,
    getAuth: async () => ({ url: "https://proj.supabase.co", key: "pk", token, userId: user, name }),
    onEvent: (t, x) => events.push([t, x]),
  });
  d.events = events;
  return d;
}

(async () => {
  console.log("Stream");
  const rt = fakeRealtime();
  const A = device(rt, { id: "pcA", user: "u1", token: "tokA", name: "Oscar-PC" });
  const B = device(rt, { id: "laptopB", user: "u1", token: "tokB", name: "Oscar-Laptop" });
  const C = device(rt, { id: "otherC", user: "u2", token: "tokC", name: "Someone else" });

  await test("devices join their own private live channel", async () => {
    await A.start(); await B.start(); await C.start(); await settle();
    assert.equal(A.status, "on"); assert.equal(B.status, "on"); assert.equal(C.status, "on");
    const join = rt.frames.find((f) => f.event === "phx_join" && f.payload.access_token === "tokA");
    assert.equal(join.topic, "realtime:vyron-stream:u1");
    assert.equal(join.payload.config.private, true);
    assert.equal(join.payload.config.broadcast.self, false);
    assert.match([...rt.sockets][0].url, /^wss:\/\/proj\.supabase\.co\/realtime\/v1\/websocket\?apikey=pk&vsn=1\.0\.0$/);
  });

  const scr = fakeStream();
  await test("going live shows on your other device (and pings you)", async () => {
    A.startShare(scr, "Roblox Studio"); await settle();
    const l = B.liveList();
    assert.equal(l.length, 1);
    assert.equal(l[0].name, "Oscar-PC"); assert.equal(l[0].title, "Roblox Studio"); assert.equal(l[0].id, "pcA");
    assert.deepEqual(B.events.map((e) => e[0]), ["live"]);
    assert.equal(A.liveList().length, 0, "you don't see your own stream in the list");
  });

  await test("a different VYRON account never sees it", async () => {
    assert.equal(C.liveList().length, 0);
    assert.equal(C.events.length, 0);
  });

  await test("a device that opens VYRON later still finds the live stream", async () => {
    const D = device(rt, { id: "pcD", user: "u1", token: "tokD", name: "Oscar-Tablet" });
    await D.start(); await settle();
    assert.equal(D.liveList()[0]?.id, "pcA");
    D.stop(); await settle();
  });

  await test("click Watch: the video arrives on the other device", async () => {
    B.watch("pcA"); await settle();
    assert.equal(B.watching.state, "live");
    assert.equal(B.watching.stream, scr, "the viewer plays the shared screen");
    assert.equal(A.viewerCount(), 1);
    const viewerPc = B.watching.pc, sharerPc = [...A.sharing.viewers.values()][0].pc;
    assert(sharerPc.cands.length >= 1 && viewerPc.cands.length >= 1, "connection details were swapped both ways");
    assert.deepEqual(sharerPc.tracks, [scr.v]);
  });

  await test("Stop watching frees the sharer's connection", async () => {
    B.stopWatching(); await settle();
    assert.equal(B.watching, null);
    assert.equal(A.viewerCount(), 0);
    assert.equal(A.sharing.viewers.size, 0);
    B.watch("pcA"); await settle();
    assert.equal(B.watching.state, "live");
  });

  await test("Stop sharing: the screen capture stops and the viewer is told", async () => {
    A.stopShare(); await settle();
    assert.equal(A.sharing, null);
    assert.equal(scr.v.stopped, true);
    assert.equal(B.watching, null);
    assert.equal(B.liveList().length, 0);
    assert(B.events.some((e) => e[0] === "ended"));
  });

  await test("stopping from Windows (track ended) also ends the stream", async () => {
    const s2 = fakeStream();
    A.startShare(s2, "Whole screen"); await settle();
    assert.equal(B.liveList().length, 1);
    s2.v.onended(); await settle();
    assert.equal(A.sharing, null);
    assert.equal(B.liveList().length, 0);
  });

  await test("a PC that vanished (crash, no internet) drops off the list", async () => {
    A.startShare(fakeStream(), "Screen"); await settle();
    assert.equal(B.liveList().length, 1);
    clock += 31000;
    assert.equal(B.liveList().length, 0);
    A.announce(); await settle(); // it comes back
    assert.equal(B.liveList().length, 1);
    A.stopShare(); await settle();
  });

  await test("watching a device that isn't there gives a clear message", async () => {
    const timers = [];
    const E = new Live({ deviceId: "e", WebSocket: rt.WS, RTCPeerConnection: PC, ...noTimers, setTimeout: (f) => timers.push(f),
      getAuth: async () => ({ url: "https://proj.supabase.co", key: "pk", token: "tokB", userId: "u1", name: "x" }) });
    await E.start(); await settle();
    E.watch("ghost"); await settle();
    assert.equal(E.watching.state, "connecting");
    timers.forEach((f) => f());
    assert.equal(E.watching.state, "failed");
    assert.match(E.watching.error, /didn't answer/);
    E.stop(); await settle();
  });

  await test("a slow connection isn't called \"didn't answer\" once the PC has answered", async () => {
    const timers = [];
    const F = new Live({ deviceId: "f", WebSocket: rt.WS, RTCPeerConnection: PC, now: () => clock, ...noTimers, setTimeout: (f) => timers.push(f),
      getAuth: async () => ({ url: "https://proj.supabase.co", key: "pk", token: "tokB", userId: "u1", name: "f" }) });
    await F.start(); await settle();
    A.startShare(fakeStream(), "Screen"); await settle();
    F.watch("pcA"); await settle();
    timers.forEach((f) => f()); // the 15 seconds pass
    assert.equal(F.watching.state, "live");
    assert.equal(F.watching.error, null);
    A.stopShare(); F.stop(); await settle();
  });

  await test("without the Supabase setup step, Stream says what to do", async () => {
    const rt2 = fakeRealtime({ policy: false });
    const X = device(rt2, { id: "x", user: "u1", token: "t", name: "x" });
    await X.start(); await settle();
    assert.equal(X.status, "error");
    assert.equal(X.error, "SETUP");
    assert.equal(joinError({ reason: "Unauthorized: You do not have permissions" }), "SETUP");
    assert.equal(joinError({ reason: "boom" }), "boom");
    X.stop(); await settle();
  });

  await test("2K 60 quality: 1440p at 60 fps with a high bitrate cap", async () => {
    const { QUALITY } = require("../renderer/stream");
    assert.deepEqual([QUALITY.ultra.width, QUALITY.ultra.height, QUALITY.ultra.fps], [2560, 1440, 60]);
    assert(QUALITY.ultra.kbps > QUALITY.sharp.kbps * 2);
    assert.equal(QUALITY.ultra.hint, "motion", "keeps the frame rate up when the network struggles");
  });

  await test("the video starts fast (start bitrate only on video lines)", async () => {
    const { boostSdp } = require("../renderer/stream");
    const sdp = ["v=0", "m=audio 9 UDP 111", "a=fmtp:111 minptime=10", "m=video 9 UDP 96 97", "a=fmtp:96 profile-level-id=42e01f", "a=fmtp:97 apt=96", ""].join("\r\n");
    const out = boostSdp(sdp, 16000);
    assert.match(out, /a=fmtp:96 profile-level-id=42e01f;x-google-start-bitrate=9600\r\n/);
    assert.match(out, /a=fmtp:111 minptime=10\r\n/, "audio untouched");
    assert.equal(boostSdp(out, 16000), out, "not added twice");
  });

  await test("signed out: no connection", async () => {
    const Y = new Live({ deviceId: "y", WebSocket: rt.WS, RTCPeerConnection: PC, ...noTimers, getAuth: async () => null });
    await Y.start();
    assert.equal(Y.status, "error");
    assert.match(Y.error, /Sign in/);
  });

  await test("nothing is sent before the channel is joined", async () => {
    const Z = device(rt, { id: "z", user: "u1", token: "tokZ", name: "z" });
    assert.equal(Z.send("ask"), false);
  });

  for (const d of [A, B, C]) d.stop();
  await settle();
  console.log(`\n${passed} passed, ${failed} failed`);
  process.exit(failed ? 1 : 0);
})();
