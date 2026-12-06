// Stream remote control: a viewer asks, the streaming PC must press Allow, then mouse/keys go over the data channel.
// Fake Supabase Realtime + fake WebRTC (test/fake-realtime.js); the Windows input helper is checked without running it.
const assert = require("assert");
const { Live, cleanInput, vkFor } = require("../renderer/stream");
const { RemoteInput, linesFor, releaseLines, toPixel, HELPER } = require("../src/remote-input");
const { fakeRealtime, PC, fakeStream } = require("./fake-realtime");

let passed = 0, failed = 0;
async function test(name, fn) {
  try { await fn(); passed++; console.log("  ✓", name); }
  catch (e) { failed++; console.log("  ✗", name, "\n     ", e.message); }
}
const tick = () => new Promise((r) => setImmediate(r));
const settle = async (n = 30) => { for (let i = 0; i < n; i++) await tick(); };

let clock = 5_000_000;
function device(rt, { id, user, token, name }) {
  rt.tokens.set(token, user);
  const events = [], timers = [];
  const d = new Live({
    deviceId: id, WebSocket: rt.WS, RTCPeerConnection: PC, now: () => clock,
    setInterval: (f) => { timers.push(f); return timers.length; }, clearInterval: (n) => { if (n) timers[n - 1] = null; },
    setTimeout: (f) => { timers.push(f); return timers.length; }, clearTimeout: (n) => { if (n) timers[n - 1] = null; },
    getAuth: async () => ({ url: "https://proj.supabase.co", key: "pk", token, userId: user, name }),
    onEvent: (t, x) => events.push([t, x]),
  });
  d.events = events; d.timers = timers;
  d.fire = () => { for (const f of [...timers]) f && f(); };
  d.names = () => events.map((e) => e[0]);
  return d;
}
const inputs = (d) => d.events.filter((e) => e[0] === "input").map((e) => e[1]);

(async () => {
  console.log("Stream remote control");
  const rt = fakeRealtime();
  const A = device(rt, { id: "pcA", user: "u1", token: "tA", name: "Oscar-PC" });
  const B = device(rt, { id: "phoneB", user: "u1", token: "tB", name: "iPhone" });
  const C = device(rt, { id: "laptopC", user: "u1", token: "tC", name: "Laptop" });
  await A.start(); await B.start(); await C.start(); await settle();

  await test("a window share can't be controlled (no button, and asking is refused)", async () => {
    A.startShare(fakeStream(), "Roblox Studio"); await settle();
    B.watch("pcA"); await settle();
    assert.equal(B.watching.state, "live");
    assert.equal(B.canAskControl(), false);
    B.watching.state = "live"; B.lives.get("pcA").ctl = true; // pretend the button was there
    assert.equal(B.askControl(), true); await settle();
    assert.equal(A.control, null, "the PC never asks");
    assert.equal(B.watching.ctl, null);
    assert.match(B.watching.ctlError, /whole screen/);
    B.stopWatching(); A.stopShare(); await settle();
  });

  await test("a whole-screen share: the viewer can ask, and it shows Allow/Deny on the PC", async () => {
    A.startShare(fakeStream(), "Whole screen", "balanced", { control: true }); await settle();
    B.watch("pcA"); await settle();
    assert.equal(B.canAskControl(), true);
    assert.equal(B.watching.dc?.label, "input", "the input channel arrived");
    B.askControl(); await settle();
    assert.equal(A.control.state, "asking"); assert.equal(A.control.id, "phoneB"); assert.equal(A.control.name, "iPhone");
    assert(A.names().includes("ctl-ask"));
    assert.equal(B.watching.ctl, "asking");
  });

  await test("before Allow, nothing typed or clicked reaches the PC", async () => {
    assert.equal(B.input({ k: "move", x: 0.5, y: 0.5 }), false);
    B.watching.dc.send(JSON.stringify({ k: "down", b: "left", x: 0.5, y: 0.5 })); // even sent straight down the channel
    await settle();
    assert.equal(inputs(A).length, 0);
  });

  await test("Deny: the viewer is told no, and control stays off", async () => {
    assert.equal(A.answerControl(false), false); await settle();
    assert.equal(A.control, null);
    assert.equal(B.watching.ctl, null); assert.equal(B.watching.ctlError, "The PC said no.");
  });

  await test("Allow: mouse, wheel and keys go to the PC", async () => {
    B.askControl(); await settle();
    assert.equal(A.answerControl(true), true); await settle();
    assert.equal(A.control.state, "on");
    assert.equal(B.watching.ctl, "on");
    assert(A.names().includes("ctl-on")); assert(B.names().includes("ctl-ok"));
    assert.equal(B.input({ k: "move", x: 0.25, y: 0.75 }), true);
    B.input({ k: "down", b: "left", x: 0.25, y: 0.75 }); B.input({ k: "up", b: "left", x: 0.25, y: 0.75 });
    B.input({ k: "wheel", x: 0.5, y: 0.5, dy: 120 });
    B.input({ k: "key", vk: 65, down: true }); B.input({ k: "text", s: "hi" });
    await settle();
    assert.deepEqual(inputs(A), [
      { k: "move", x: 0.25, y: 0.75 }, { k: "down", b: "left", x: 0.25, y: 0.75 }, { k: "up", b: "left", x: 0.25, y: 0.75 },
      { k: "wheel", x: 0.5, y: 0.5, dx: 0, dy: 120 }, { k: "key", vk: 65, down: true }, { k: "text", s: "hi" }]);
  });

  await test("less delay: moves use the fast lane, clicks and keys the sure one; a backed-up line skips moves", async () => {
    const w = B.watching, lanes = [];
    assert.equal(w.mv?.label, "move", "the fast lane arrived");
    const spy = (ch, name) => { const s = ch.send; ch.send = (m) => { lanes.push(name + ":" + JSON.parse(m).k); s(m); }; return s; };
    const s1 = spy(w.mv, "move"), s2 = spy(w.dc, "input");
    B.input({ k: "move", x: 0.1, y: 0.1 }); B.input({ k: "down", b: "left", x: 0.1, y: 0.1 }); B.input({ k: "key", vk: 65, down: false });
    assert.deepEqual(lanes, ["move:move", "input:down", "input:key"]);
    w.mv.bufferedAmount = 99999; lanes.length = 0;
    assert.equal(B.input({ k: "move", x: 0.2, y: 0.2 }), true); B.input({ k: "key", vk: 66, down: true }); B.input({ k: "key", vk: 66, down: false });
    assert.deepEqual(lanes, ["input:key", "input:key"], "the move was skipped, keys still go");
    w.mv.bufferedAmount = 0; w.mv.send = s1; w.dc.send = s2;
    A.events.length = 0;
  });

  await test("only real input messages get through (no scripts, no odd keys)", async () => {
    const before = inputs(A).length;
    for (const bad of [{ k: "exec", cmd: "calc" }, { k: "key", vk: 999, down: true }, { k: "down", b: "evil", x: 0, y: 0 }, { k: "move", x: "1", y: 0 }, "not json", { k: "text", s: "" }])
      B.watching.dc.send(typeof bad === "string" ? bad : JSON.stringify(bad));
    B.watching.dc.send(JSON.stringify({ k: "move", x: 7, y: -3 })); // clamped to the screen
    await settle();
    assert.deepEqual(inputs(A).slice(before), [{ k: "move", x: 1, y: 0 }]);
    assert.equal(cleanInput({ k: "text", s: "a\u0007b\nc" }).s, "ab\nc");
    assert.equal(cleanInput({ k: "text", s: "x".repeat(500) }).s.length, 200);
  });

  await test("only one device at a time: another device's ask is refused", async () => {
    C.watch("pcA"); await settle();
    C.askControl(); await settle();
    assert.equal(A.control.id, "phoneB");
    assert.match(C.watching.ctlError, /Someone else is controlling/);
    C.stopWatching(); await settle();
    assert.equal(A.control?.state, "on", "the other viewer leaving doesn't end your control");
  });

  await test("Stop on the PC ends it at once, and later input is dropped", async () => {
    A.stopControl("stopped"); await settle();
    assert.equal(A.control, null);
    assert.equal(B.watching.ctl, null);
    assert.equal(B.watching.ctlError, "The PC stopped your control.");
    assert(A.names().includes("ctl-off")); assert(B.names().includes("ctl-end"));
    const before = inputs(A).length;
    B.watching.dc.send(JSON.stringify({ k: "move", x: 0.1, y: 0.1 })); await settle();
    assert.equal(inputs(A).length, before);
  });

  await test("Allow is needed again every time", async () => {
    B.askControl(); await settle();
    assert.equal(A.control.state, "asking", "it asks again instead of remembering");
    A.answerControl(true); await settle();
    assert.equal(B.watching.ctl, "on");
  });

  await test("the viewer can stop controlling", async () => {
    B.releaseControl(); await settle();
    assert.equal(A.control, null); assert.equal(B.watching.ctl, null);
  });

  await test("nothing coming through for a minute ends control", async () => {
    B.askControl(); await settle(); A.answerControl(true); await settle();
    clock += 30_000; A.fire(); await settle();
    assert.equal(A.control?.state, "on");
    B.fire(); await settle(); // the viewer's heartbeat keeps it alive
    clock += 50_000; A.fire(); await settle();
    assert.equal(A.control?.state, "on");
    clock += 61_000; A.fire(); await settle();
    assert.equal(A.control, null);
    assert.match(B.watching.ctlError, /nothing came through/);
  });

  await test("the viewer leaving ends control", async () => {
    B.askControl(); await settle(); A.answerControl(true); await settle();
    B.stopWatching(); await settle();
    assert.equal(A.control, null);
  });

  await test("stopping the stream ends control", async () => {
    B.watch("pcA"); await settle(); B.askControl(); await settle(); A.answerControl(true); await settle();
    A.stopShare(); await settle();
    assert.equal(A.control, null);
    assert(A.events.filter((e) => e[0] === "ctl-off").pop()[1].why === "stream");
  });

  await test("an unanswered ask runs out by itself (never allowed on its own)", async () => {
    A.startShare(fakeStream(), "Whole screen", "balanced", { control: true }); await settle();
    B.watch("pcA"); await settle(); B.askControl(); await settle();
    clock += 61_000; A.fire(); await settle();
    assert.equal(A.control, null);
    assert.equal(B.watching.ctl, null); assert.match(B.watching.ctlError, /Nobody answered/);
    assert.equal(A.answerControl(true), false, "a late Allow does nothing");
  });

  await test("another VYRON account can't ask", async () => {
    const X = device(rt, { id: "x", user: "u2", token: "tX", name: "Stranger" });
    await X.start(); await settle();
    X.send("ctl-ask", { to: "pcA", name: "Stranger" }); await settle();
    assert.equal(A.control, null);
    X.stop(); await settle();
  });

  await test("quality can change while live (no need to go live again)", async () => {
    const { QUALITY } = require("../renderer/stream");
    const scr = fakeStream(); let asked = null;
    scr.v.applyConstraints = async (c) => { asked = c; };
    A.startShare(scr, "Whole screen", "ultra", { control: true }); await settle();
    assert.equal(A.sharing.q, QUALITY.ultra);
    assert.equal(await A.setQuality("balanced"), true);
    assert.equal(A.sharing.q, QUALITY.balanced);
    assert.deepEqual(asked, { width: { max: 1920 }, height: { max: 1080 }, frameRate: { ideal: 30, max: 30 } });
    assert.equal(await A.setQuality("nope"), false);
    const st = await A.stats();
    assert.deepEqual(st, { send: null, recv: null }, "no numbers without a connected viewer");
    A.stopShare(); await settle();
  });

  await test("keys map to Windows key numbers", async () => {
    assert.equal(vkFor("KeyA"), 65); assert.equal(vkFor("Digit7"), 55); assert.equal(vkFor("F5"), 116); assert.equal(vkFor("Enter"), 13);
    assert.equal(vkFor("ControlLeft"), 162); assert.equal(vkFor("Numpad3"), 99); assert.equal(vkFor("Nope"), 0); assert.equal(vkFor("F99"), 0);
  });

  console.log("PC input helper");
  const rect = { x: -1920, y: 0, width: 3840, height: 1600 };
  await test("points map onto the shared screen in real pixels", async () => {
    assert.deepEqual(toPixel(0, 0, rect), [-1920, 0]);
    assert.deepEqual(toPixel(0.5, 0.5, rect), [0, 800]);
    assert.deepEqual(toPixel(1, 1, rect), [1920, 1600]);
  });

  await test("input becomes helper lines; scrolling down is a negative wheel", async () => {
    const held = new Set();
    assert.deepEqual(linesFor({ k: "move", x: 0.5, y: 0.5 }, rect, held), ["m 0 800"]);
    assert.deepEqual(linesFor({ k: "down", b: "right", x: 0.5, y: 0.5 }, rect, held), ["m 0 800", "b 8"]);
    assert.deepEqual(linesFor({ k: "wheel", x: 0.5, y: 0.5, dy: 100 }, rect, held), ["m 0 800", "w -120"]);
    assert.deepEqual(linesFor({ k: "key", vk: 162, down: true }, rect, held), ["k 162 1"]);
    assert.deepEqual(linesFor({ k: "text", s: "a\nb" }, rect, held), ["u 97", "k 13 1", "k 13 0", "u 98"]);
    assert.deepEqual(linesFor({ k: "exec", s: "calc" }, rect, held), []);
    assert.deepEqual(linesFor({ k: "move", x: 0.5, y: 0.5 }, null, held), [], "no screen: nothing");
    assert.deepEqual(releaseLines(held).sort(), ["b 16", "k 162 0"], "held keys and buttons are let go");
    assert.equal(held.size, 0);
  });

  await test("stopping lets go of everything and closes the helper", async () => {
    const written = []; let ended = false;
    const fake = { stdin: { write: (s) => written.push(s), end: () => { ended = true; }, on() {} }, on() {}, kill() {} };
    const R = new RemoteInput({ spawnFn: (cmd, args) => { assert.equal(cmd, "powershell.exe"); assert(args.includes("-EncodedCommand")); return fake; } });
    R.start(rect);
    R.handle({ k: "down", b: "left", x: 0, y: 0 }); R.handle({ k: "key", vk: 16, down: true });
    R.stop();
    assert.equal(R.on, false); assert(ended);
    const last = written.pop().trim().split("\n");
    assert.deepEqual(last.sort(), ["b 4", "c 0", "k 16 0", "q"]);
    assert.equal(last[last.length - 1], "q"); assert(written[0].includes("c 1"), "the PC's own pointer is hidden while controlled");
    R.handle({ k: "move", x: 0.5, y: 0.5 });
    assert.equal(written.length, 3, "nothing more after stop"); // hello + 2 inputs
  });

  await test("one shared app: the mouse stays in that app, clicks and keys bring it to the front", async () => {
    const app1 = { hwnd: "132456" }, held = new Set();
    assert.deepEqual(linesFor({ k: "move", x: 0.5, y: 0.25 }, app1, held), ["r 5000 2500"]);
    assert.deepEqual(linesFor({ k: "move", x: 1, y: 1 }, app1, held), ["r 9999 9999"], "never past the app's edge");
    assert.deepEqual(linesFor({ k: "down", b: "left", x: 0.1, y: 0.1 }, app1, held), ["f", "r 1000 1000", "b 2"]);
    assert.deepEqual(linesFor({ k: "up", b: "left", x: 0.1, y: 0.1 }, app1, held), ["r 1000 1000", "b 4"]);
    assert.deepEqual(linesFor({ k: "key", vk: 65, down: true }, app1, held), ["f", "k 65 1"]);
    assert.deepEqual(linesFor({ k: "key", vk: 65, down: false }, app1, held), ["k 65 0"]);
    assert.deepEqual(linesFor({ k: "key", vk: 91, down: true }, app1, held), [], "no Windows key when only one app is shared");
    assert.deepEqual(linesFor({ k: "text", s: "a" }, app1, held), ["f", "u 97"]);
    const written = [];
    const fake = { stdin: { write: (s) => written.push(s), end() {}, on() {} }, on() {}, kill() {} };
    const R = new RemoteInput({ spawnFn: () => fake });
    R.start(app1);
    assert.equal(written[0], "t 132456\nf\nc 1\n", "the helper is told which app");
    R.start(rect);
    assert.equal(written[1], "t 0\nc 1\n", "back to the whole screen");
    R.stop();
  });

  await test("the helper only does mouse and keys", async () => {
    assert(!/Start-Process|Invoke-Expression|iex|Process\.Start|File\.|Registry/i.test(HELPER));
    for (const fn of ["SendInput", "SetCursorPos"]) assert(HELPER.includes(fn));
  });

  for (const d of [A, B, C]) d.stop();
  await settle();
  console.log(`\n${passed} passed, ${failed} failed`);
  process.exit(failed ? 1 : 0);
})();
