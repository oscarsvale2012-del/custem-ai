// VYRON phone app ↔ VYRON on the PC: the phone finds the PC, sees its chats and games,
// and runs a short list of actions there. Same fake live service as the Stream tests.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const { Live, RemotePC, RemoteClient, slimState, slimTask, REMOTE_METHODS } = require("../renderer/stream");
const { fakeRealtime, PC } = require("./fake-realtime");

let passed = 0, failed = 0;
async function test(name, fn) {
  try { await fn(); passed++; console.log("  ✓", name); }
  catch (e) { failed++; console.log("  ✗", name, "\n     ", e.message); }
}
const tick = () => new Promise((r) => setImmediate(r));
const settle = async (n = 30) => { for (let i = 0; i < n; i++) await tick(); };
let clock = 5_000_000;
const noTimers = { setInterval: () => 0, clearInterval: () => {}, setTimeout: () => 0, clearTimeout: () => {} };
function live(rt, id, user, token, name) {
  rt.tokens.set(token, user);
  return new Live({ deviceId: id, WebSocket: rt.WS, RTCPeerConnection: PC, now: () => clock, ...noTimers,
    getAuth: async () => ({ url: "https://proj.supabase.co", key: "pk", token, userId: user, name }) });
}

/* the PC's app state (like publicState) */
const S = {
  activeProjectId: "p1", projects: [{ id: "p1", name: "Lava Pet Tycoon" }],
  claude: { running: 1, queued: 0, auth: { loggedIn: true }, tasks: [
    { id: "t1", title: "Build the shop", busy: true, at: 100, last: "Adding the buttons", count: 2, now: "Editing ShopUI", messages: [
      { role: "user", text: "[VYRON project: Lava Pet Tycoon, open in Roblox Studio]\nMake a shop", at: 1 },
      { role: "tool", text: "secret tool output", at: 2 },
      { role: "assistant", text: "Sure! Building it.", at: 3 },
    ] },
  ] },
  teams: [{ id: "team1", status: "proposed", idea: "pets and lava", plan: { title: "Lava Pets", summary: "Hatch pets, escape lava.", features: ["pets", "lava"], work: { builder: [{ title: "x".repeat(5000) }] } }, cofounderTaskId: "t9" }],
  pc: { asks: [{ id: "ask1", what: "Click Play in Roblox Studio", at: 7 }] },
};

(async () => {
  console.log("Phone remote");
  const rt = fakeRealtime();
  const pcLive = live(rt, "pcA", "u1", "tokPC", "Oscar-PC");
  const phoneLive = live(rt, "phone1", "u1", "tokPhone", "iPhone");
  const calls = [];
  const remote = new RemotePC({ live: pcLive, state: () => S, now: () => clock, call: async (m, args) => { calls.push([m, args]); if (m === "claudeStartTask") return "t2"; if (m === "teamAccept") throw new Error("There's no plan to accept yet"); return null; } });
  let changes = 0;
  const phone = new RemoteClient({ live: phoneLive, now: () => clock, onChange: () => changes++ });

  await test("the phone finds your PC and sees its chats, games and questions", async () => {
    await pcLive.start(); await phoneLive.start(); await settle();
    phone.ping(); await settle();
    const p = phone.pc();
    assert.equal(p?.name, "Oscar-PC");
    assert.equal(p.state.claude.tasks[0].title, "Build the shop");
    assert.equal(p.state.claude.tasks[0].now, "Editing ShopUI");
    assert.equal(p.state.claude.tasks[0].messages, undefined, "chats are only sent when you open one");
    assert.equal(p.state.teams[0].plan.title, "Lava Pets");
    assert.equal(p.state.teams[0].plan.work, undefined);
    assert.equal(p.state.asks[0].what, "Click Play in Roblox Studio");
    assert.equal(p.state.project, "Lava Pet Tycoon");
    assert(changes > 0);
  });

  await test("start a chat with Claude from the phone", async () => {
    const id = await phone.call("claudeStartTask", "Make a lava obby", "Make a lava obby");
    assert.equal(id, "t2");
    assert.deepEqual(calls.at(-1), ["claudeStartTask", ["Make a lava obby", "Make a lava obby"]]);
  });

  await test("open a chat: Claude's messages, without VYRON's hidden project note or tool output", async () => {
    const t = await phone.call("task", "t1");
    assert.deepEqual(t.messages.map((m) => m.role), ["user", "assistant"]);
    assert.equal(t.messages[0].text, "Make a shop");
    assert.equal(t.busy, true);
  });

  await test("Allow / Deny when Claude wants to use the PC", async () => {
    await phone.call("pcAnswer", "ask1", "allow");
    assert.deepEqual(calls.at(-1), ["pcAnswer", ["ask1", "allow"]]);
  });

  await test("the PC's error comes back to the phone", async () => {
    await assert.rejects(phone.call("teamAccept", "team1"), /no plan to accept/);
  });

  await test("the phone can only do the phone's list of things", async () => {
    const n = calls.length;
    await assert.rejects(phone.call("clearReviews"), /can't do that/);
    await assert.rejects(phone.call("removeProject", "p1"), /can't do that/);
    assert.equal(calls.length, n, "nothing ran on the PC");
    assert(!REMOTE_METHODS.includes("saveSettings") && !REMOTE_METHODS.includes("setOpenAIKey"));
  });

  await test("the PC tells an open phone when something changes (and stays quiet otherwise)", async () => {
    S.claude.tasks[0].now = "Testing the shop";
    remote.changed(); await settle();
    assert.equal(phone.pc().state.claude.tasks[0].now, "Testing the shop");
    clock += 3 * 60000; phone.pcs.get("pcA").seen = clock; // the phone was closed for 3 minutes
    const before = rt.frames.length;
    S.claude.tasks[0].now = "Done";
    remote.changed(); await settle();
    assert.equal(rt.frames.filter((f) => f.payload?.payload?.t === "pc").length, rt.frames.slice(0, before).filter((f) => f.payload?.payload?.t === "pc").length, "no update sent");
  });

  await test("PC offline: the phone says so right away", async () => {
    clock += 60000;
    assert.equal(phone.pc(), null);
    await assert.rejects(phone.call("claudeSend", "hi"), /isn't online/);
  });

  await test("a PC that stops answering gives a clear message", async () => {
    phone.ping(); await settle();
    assert(phone.pc());
    const timers = [];
    const slow = new RemoteClient({ live: phoneLive, now: () => clock, setTimeout: (f) => (timers.push(f), timers.length), clearTimeout: () => {} });
    slow.pcs = phone.pcs;
    pcLive.stop(); await settle();
    const p = slow.call("claudeSend", "hi");
    timers.forEach((f) => f());
    await assert.rejects(p, /didn't answer/);
  });

  await test("a phone on another VYRON account never finds your PC", async () => {
    const pc2 = live(rt, "pcA2", "u1", "tokPC2", "Oscar-PC"); new RemotePC({ live: pc2, state: () => S, call: async () => null });
    const other = live(rt, "stranger", "u2", "tokOther", "iPhone");
    const oc = new RemoteClient({ live: other, now: () => clock });
    await pc2.start(); await other.start(); await settle();
    oc.ping(); await settle();
    assert.equal(oc.pc(), null);
    pc2.stop(); other.stop(); await settle();
  });

  await test("big chats are cut to what fits in one message", async () => {
    const big = { claude: { tasks: [{ id: "b", title: "Big", messages: Array.from({ length: 200 }, (_, i) => ({ role: i % 2 ? "assistant" : "user", text: "y".repeat(3000) })) }] } };
    const t = slimTask(big, "b");
    assert(JSON.stringify(t).length < 80000, "small enough");
    assert(t.messages.length >= 10);
    assert.throws(() => slimTask(big, "nope"), /gone/);
    const st = slimState({ claude: { tasks: Array.from({ length: 50 }, (_, i) => ({ id: "t" + i, title: "x".repeat(500), last: "z".repeat(500) })) } }, "PC");
    assert.equal(st.claude.tasks.length, 20);
    assert(JSON.stringify(st).length < 12000);
  });

  await test("the phone app uses the same live code as VYRON on the PC", async () => {
    const a = fs.readFileSync(path.join(__dirname, "..", "renderer", "stream.js"), "utf8");
    const b = fs.readFileSync(path.join(__dirname, "..", "docs", "app", "stream.js"), "utf8");
    assert.equal(a, b, "copy renderer/stream.js to docs/app/stream.js");
  });

  await test("the phone app's version file matches the app", async () => {
    const v = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "docs", "app", "version.json"), "utf8")).version;
    const js = fs.readFileSync(path.join(__dirname, "..", "docs", "app", "app.js"), "utf8");
    assert.equal(js.match(/APP_VERSION = "([\d.]+)"/)[1], v);
  });

  pcLive.stop(); phoneLive.stop(); await settle();
  console.log(`\n${passed} passed, ${failed} failed`);
  process.exit(failed ? 1 : 0);
})();
