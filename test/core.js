// Tests for VYRON as a Claude companion: ideas, DevEx kroner, the Claude
// runner (with a fake claude.exe process) and the Claude connector.
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const EventEmitter = require("events");
const { Backend } = require("../src/core");
const { ControlServer } = require("../src/control");
const { dispatch } = require("../src/api");
const { IDEAS, CATEGORIES } = require("../src/ideas");
const DX = require("../src/devex");
const { Client } = require("@modelcontextprotocol/sdk/client/index.js");
const { StreamableHTTPClientTransport } = require("@modelcontextprotocol/sdk/client/streamableHttp.js");

let passed = 0, failed = 0;
async function test(name, fn) {
  try { await fn(); passed++; console.log("  ✓", name); }
  catch (e) { failed++; console.log("  ✗", name, "\n     ", e.message); }
}
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

// Pages as the official sites serve them (trimmed).
const DEVEX_HTML = `<html><body><h2>Exchange rate</h2><p>The standard exchange rate for the DevEx program is <strong>$0.0038</strong> USD per 1 Earned Robux.</p></body></html>`;
const ECB_XML = `<gesmes:Envelope><Cube><Cube time='2026-11-20'><Cube currency='USD' rate='1.0990'/><Cube currency='JPY' rate='170.1'/><Cube currency='DKK' rate='7.4746'/></Cube></Cube></gesmes:Envelope>`;
const fakeFetch = async (url) => {
  if (url === DX.DEVEX_URL) return new Response(DEVEX_HTML);
  if (url === DX.ECB_URL) return new Response(ECB_XML);
  return new Response("", { status: 404 });
};

// A fake claude.exe: records how it was started and answers in stream-json.
// A fake screen/mouse/keyboard that records what it was asked to do.
const pcDone = [];
const fakePc = {
  screenshot: async () => { pcDone.push("shot"); return { left: 0, top: 0, realW: 3440, realH: 1440, w: 1600, h: 670, cx: 1720, cy: 720, data: Buffer.from("JPEG").toString("base64"), mime: "image/jpeg" }; },
  click: async (x, y, b, d) => pcDone.push(`click ${x},${y},${b},${d}`), move: async () => {}, scroll: async () => {},
  type: async (t) => pcDone.push("type " + t), key: async (k) => pcDone.push("key " + k),
};
const spawned = [];
let live = 0, peak = 0;
function fakeSpawn(script, ms = 10) {
  return (exe, args, opts) => {
    live++; peak = Math.max(peak, live);
    const p = new EventEmitter();
    p.stdout = new EventEmitter(); p.stderr = new EventEmitter();
    let input = "", timer;
    p.stdin = { end: (t) => { input = t; timer = setTimeout(() => {
      spawned.push({ exe, args, opts, input });
      for (const l of script(input, args)) p.stdout.emit("data", Buffer.from(JSON.stringify(l) + "\n"));
      live--; p.emit("close", 0);
    }, ms); } };
    p.kill = () => { clearTimeout(timer); live--; p.emit("close", 1); };
    p.unref = () => {};
    return p;
  };
}
const reply = (input) => [
  { type: "system", subtype: "init", session_id: "sess-1", model: "claude-opus-5-5" },
  { type: "assistant", message: { content: [{ type: "tool_use", name: "mcp__roblox_studio__execute_luau", input: { code: "print(1)" } }] } },
  { type: "assistant", message: { content: [{ type: "text", text: "Built it: " + input.split("\n").pop().slice(0, 20) }] } },
  { type: "result", subtype: "success", is_error: false, result: "ok", session_id: "sess-1", duration_ms: 2100, num_turns: 3 },
];

(async () => {
  console.log("Game ideas");
  await test("a big library across many genres, ids unique, nothing empty", () => {
    assert(IDEAS.length >= 700, "only " + IDEAS.length);
    assert.equal(IDEAS[0].id, "idea-1"); assert.equal(IDEAS[0].title, "Brainrot Barn"); // old ids keep working
    for (const c of ["Brainrot", "Shooter", "PvP & Fighting", "Simulator", "Tycoon", "Obby & Parkour", "Horror", "Tower Defense"]) assert(CATEGORIES.includes(c), c);
    assert.equal(new Set(IDEAS.map((i) => i.id)).size, IDEAS.length);
    assert.equal(new Set(IDEAS.map((i) => i.title)).size, IDEAS.length, "duplicate titles");
    assert(IDEAS.every((i) => i.title && i.pitch.length > 20 && i.features));
  });

  console.log("DevEx kroner (official sources)");
  await test("reads the DevEx rate from the Roblox page and USD→DKK from the ECB", async () => {
    const r = await DX.fetchRates(fakeFetch);
    assert.equal(r.usdPerRobux, 0.0038);
    assert(r.devexLive && r.ecbLive && r.ecbDate === "2026-11-20");
    assert(Math.abs(r.dkkPerUsd - 7.4746 / 1.099) < 1e-9);
    assert.equal(Math.round(DX.toDkk(30000, r) * 100) / 100, Math.round(30000 * 0.0038 * (7.4746 / 1.099) * 100) / 100);
  });
  await test("offline: keeps the last known rates and says why", async () => {
    const prev = await DX.fetchRates(fakeFetch);
    const r = await DX.fetchRates(async () => { throw new Error("no internet"); }, prev);
    assert(!r.devexLive && !r.ecbLive && r.errors.length === 2);
    assert.equal(r.dkkPerRobux, prev.dkkPerRobux);
  });
  await test("a page without the rate is not trusted", () => {
    assert.throws(() => DX.parseDevex("<p>Hello</p>"), /not found/);
    assert.throws(() => DX.parseEcb("<x/>"), /not found/);
  });

  const TMP = path.join(__dirname, "..", ".testdata-core");
  fs.rmSync(TMP, { recursive: true, force: true });
  fs.mkdirSync(path.join(TMP, "game"), { recursive: true });
  const be = new Backend({ dataDir: TMP, encrypt: (s) => s, decrypt: (s) => s, studio: false, fetchImpl: fakeFetch, claude: { exe: "C:/fake/claude.exe", spawnImpl: fakeSpawn(reply) }, pc: fakePc });
  be.claude.checkAuth = async () => (be.claude.auth = { loggedIn: true });
  const control = new ControlServer({ dataDir: TMP, getCtx: () => ({ backend: be, auth: null, control }), log: () => {}, version: "test" });
  control.cfg.port = 47292;
  be.controlInfo = (k) => (k ? { ...control.status(), token: control.cfg.token } : control.status());
  await be.init();
  await control.start();
  await wait(50);
  const ctx = { backend: be, auth: null, control };

  console.log("App");
  await test("only the Claude-era methods exist (agents, providers, roles are gone)", async () => {
    for (const m of ["addAgent", "addProvider", "sendChat", "build", "scanLocal", "createTask"]) await assert.rejects(dispatch(ctx, m, []), /Unknown method/);
    await assert.rejects(dispatch(ctx, "notify", ["hi"]), /Unknown method/); // connector only
    const s = await dispatch(ctx, "publicState");
    assert(!("agents" in s) && !("providers" in s) && s.claude && s.ideas && s.rates);
    assert.equal(s.ideas.count, IDEAS.length);
  });
  await test("rates are loaded on start", () => assert(be.d.rates.devexLive && be.d.rates.ecbLive));

  console.log("Ideas tab");
  await test("pick many ideas, and unknown ids are ignored", async () => {
    await dispatch(ctx, "setPicked", [[IDEAS[0].id, IDEAS[12].id, "nope"]]);
    assert.deepEqual(be.d.picked, [IDEAS[0].id, IDEAS[12].id]);
  });
  let mine;
  await test("custom ideas are saved and can be picked", async () => {
    await assert.rejects(dispatch(ctx, "addCustomIdea", [{}]), /Write your idea/);
    mine = await dispatch(ctx, "addCustomIdea", [{ title: "Cat Cafe Wars", pitch: "Cats run rival cafes and steal each other's customers." }]);
    await dispatch(ctx, "setPicked", [[...be.d.picked, mine]]);
    assert.equal(be.publicState().ideas.picked.length, 3);
  });
  await test("several ideas become one build request", async () => {
    const t = await dispatch(ctx, "ideaPrompt", [be.d.picked, "make it multiplayer"]);
    assert(/combines these ideas/.test(t) && t.includes(IDEAS[0].title) && t.includes("Cat Cafe Wars") && /make it multiplayer/.test(t));
  });

  console.log("Claude tab");
  be.setActiveProject(await be.addProject({ name: "Test Game", rojoDir: path.join(TMP, "game") }));
  await test("sends to claude.exe headless with VYRON + Studio tools, in the project folder", async () => {
    await dispatch(ctx, "claudeSend", ["make a coin system"]);
    for (let i = 0; i < 250 && be.claude.busy; i++) await wait(20);
    const run = spawned.at(-1);
    assert(run.args.includes("-p") && run.args.includes("stream-json") && run.args.includes("--strict-mcp-config"));
    assert.equal(run.opts.cwd, path.join(TMP, "game"));
    assert(/VYRON project: Test Game/.test(run.input) && /make a coin system$/.test(run.input));
    const cfg = JSON.parse(fs.readFileSync(run.args[run.args.indexOf("--mcp-config") + 1], "utf8"));
    assert.equal(cfg.mcpServers.vyron.url, "http://127.0.0.1:47292/mcp");
    assert.equal(cfg.mcpServers.vyron.headers.Authorization, "Bearer " + control.cfg.token);
    assert(run.args.includes("acceptEdits") && run.args.includes("mcp__vyron") && !run.args.includes("--dangerously-skip-permissions"));
    assert(!run.args.includes("Bash"), "shell must not be allowed in safe mode");
  });
  await test("a game opened in Studio shows up; one click makes it a project that the chat task works on (in that Studio window)", async () => {
    for (let i = 0; i < 250 && be.claude.busy; i++) await wait(20);
    const realStudios = be.studios;
    be.studios = [
      { id: "st-lava", name: "Lava Escape (placeId 555)", placeId: "555", universeId: "", file: "", mode: "Edit" },
      { id: "st-local", name: "MyObby.rbxl", placeId: "0", universeId: "0", file: "C:\\games\\MyObby.rbxl", mode: "Edit" },
    ];
    try {
      const ns = be.publicState().newStudios;
      assert.deepEqual(ns.map((s) => s.title), ["Lava Escape", "MyObby"], "games open in Studio that aren't projects yet, with clean names");
      const taskId = await dispatch(ctx, "claudeNewTask", ["Build a tycoon"]);
      const pid = await dispatch(ctx, "addStudioProject", ["st-local", taskId]);
      const p = be.project(pid);
      assert.equal(p.name, "MyObby"); assert.equal(p.placeId, "", "unpublished place id 0 isn't kept"); assert.equal(p.file, "C:\\games\\MyObby.rbxl");
      assert.deepEqual(be.publicState().newStudios.map((s) => s.id), ["st-lava"], "it's a project now");
      assert.equal(be.claude.tasks.find((x) => x.id === taskId).projectId, pid, "this chat task works on it");
      assert.equal(await dispatch(ctx, "addStudioProject", ["st-local", null]), pid, "adding it again gives the same project");
      // Studio restarted: new window id, same file → still found
      be.studios = [{ id: "st-new-id", name: "MyObby.rbxl", placeId: "0", universeId: "0", file: "C:\\games\\MyObby.rbxl" }];
      assert.equal(be.studioFor(be.project(pid))?.id, "st-new-id", "found again after Studio restarts");
      // Claude is told exactly which Studio window to use
      await dispatch(ctx, "claudeSend", ["add checkpoints", taskId]);
      for (let i = 0; i < 250 && be.claude.busy; i++) await wait(20);
      const run = spawned.at(-1);
      assert(/VYRON project: MyObby/.test(run.input) && /studio_id "st-new-id"/.test(run.input), run.input.slice(0, 200));
      // another task can work on another project; "no project" works too
      await dispatch(ctx, "setTaskProject", [taskId, null]);
      await dispatch(ctx, "claudeSend", ["just chat", taskId]);
      for (let i = 0; i < 250 && be.claude.busy; i++) await wait(20);
      assert(!/VYRON project/.test(spawned.at(-1).input) && spawned.at(-1).opts.cwd.endsWith("Games"), "no project → VYRON's Games folder");
      await assert.rejects(dispatch(ctx, "setTaskProject", [taskId, "nope"]), /Project not found/);
      await assert.rejects(dispatch(ctx, "addStudioProject", ["gone", null]), /isn't open any more/);
      be.removeProject(pid);
      await dispatch(ctx, "claudeRemoveTask", [taskId]); // leave the chat as it was for the next tests
    } finally { be.studios = realStudios; }
  });
  await test("replies, tool steps and the session show in the chat", () => {
    const m = be.publicState().claude.tasks[0].messages.map((x) => x.role + ":" + x.text);
    assert(m.some((x) => /^tool:roblox_studio · execute_luau/.test(x)), m.join(" | "));
    assert(m.some((x) => /^assistant:Built it/.test(x)));
    assert(m.some((x) => /^result:Done in 2 s · 3 steps/.test(x)));
    assert.equal(be.claude.tasks[0].sessionId, "sess-1");
    assert.equal(be.publicState().claude.modelName, "Opus 5.5");
    assert(!JSON.stringify(be.publicState()).includes(control.cfg.token), "control key leaked to the UI");
  });
  await test("the next message continues the same Claude chat", async () => {
    await dispatch(ctx, "claudeSend", ["now add a shop"]);
    for (let i = 0; i < 250 && be.claude.busy; i++) await wait(20);
    const a = spawned.at(-1).args;
    assert.equal(a[a.indexOf("--resume") + 1], "sess-1");
  });
  await test("Build with Claude sends the picked ideas", async () => {
    await dispatch(ctx, "buildIdeas", [be.d.picked, ""]);
    for (let i = 0; i < 250 && be.claude.busy; i++) await wait(20);
    assert(spawned.at(-1).input.includes("Cat Cafe Wars"));
    assert(!spawned.at(-1).args.includes("--resume"), "a build starts a fresh Claude task");
    assert(/^Build: /.test(be.claude.tasks[0].title) && be.claude.tasks.length === 2);
  });
  await test("full access mode is a deliberate setting", async () => {
    await dispatch(ctx, "saveSettings", [{ claudeAccess: "full", claudeModel: "opus; rm -rf" }]);
    assert.equal(be.d.settings.claudeModel, "opusrm-rf");
    await dispatch(ctx, "claudeSend", ["hi"]);
    for (let i = 0; i < 250 && be.claude.busy; i++) await wait(20);
    assert(spawned.at(-1).args.includes("--dangerously-skip-permissions"));
    await dispatch(ctx, "saveSettings", [{ claudeAccess: "safe", claudeModel: "" }]);
  });
  await test("not signed in to Claude → a clear message", async () => {
    be.claude.o.spawnImpl = fakeSpawn(() => [{ type: "result", is_error: true, result: "Not logged in · Please run /login", duration_ms: 10 }]);
    await dispatch(ctx, "claudeSend", ["hello"]);
    for (let i = 0; i < 250 && be.claude.busy; i++) await wait(20);
    assert(be.claude.tasks[0].messages.some((m) => m.role === "error" && /Sign in to Claude/.test(m.text)));
    be.claude.o.spawnImpl = fakeSpawn(reply);
  });
  await test("model names read like the real ones", () => {
    const { modelName } = require("../src/claude");
    assert.deepEqual(["claude-opus-5-5", "claude-sonnet-4-5-20250929", "claude-haiku-5-5", "claude-fable-5-2", "claude-opus-5-5[1m]", "claude-3-7-sonnet-20250219"].map(modelName), ["Opus 5.5", "Sonnet 4.5", "Haiku 5.5", "Fable 5.2", "Opus 5.5", "Sonnet 3.7"]);
  });
  await test("multitask: many tasks at once, the rest wait in a queue", async () => {
    await dispatch(ctx, "saveSettings", [{ claudeParallel: 2 }]);
    be.claude.o.spawnImpl = fakeSpawn(reply, 150);
    live = 0; peak = 0;
    const ids = [];
    for (const job of ["make the map", "make the shop", "make the UI"]) ids.push(await dispatch(ctx, "claudeStartTask", [job]));
    assert.equal(new Set(ids).size, 3);
    let C = be.publicState().claude;
    assert.equal(C.running, 2); assert.equal(C.queued, 1); assert.equal(C.limit, 2);
    await assert.rejects(dispatch(ctx, "claudeSend", ["more", ids[0]]), /still working/);
    for (let i = 0; i < 100 && be.claude.busy; i++) await wait(20);
    C = be.publicState().claude;
    assert.equal(peak, 2, "never more than the limit at once");
    assert(ids.every((id) => C.tasks.find((t) => t.id === id).messages.some((m) => m.role === "assistant")), "every task finished");
    assert.equal(C.tasks.find((t) => t.id === ids[2]).title, "make the UI");
    // other running tasks are mentioned to each Claude so they don't undo each other's work
    assert(spawned.slice(-3).some((r) => /Other Claude tasks are working/.test(r.args[r.args.indexOf("--append-system-prompt") + 1])));
    await dispatch(ctx, "saveSettings", [{ claudeParallel: 99 }]);
    assert.equal(be.d.settings.claudeParallel, 20);
    be.claude.o.spawnImpl = fakeSpawn(reply);
  });
  await test("stop a queued task, delete a task", async () => {
    await dispatch(ctx, "saveSettings", [{ claudeParallel: 1 }]);
    be.claude.o.spawnImpl = fakeSpawn(reply, 120);
    const a = await dispatch(ctx, "claudeStartTask", ["one"]);
    const b = await dispatch(ctx, "claudeStartTask", ["two"]);
    assert(be.claude.task(b).queued);
    await dispatch(ctx, "claudeStop", [b]);
    assert(!be.claude.task(b).queued);
    for (let i = 0; i < 100 && be.claude.busy; i++) await wait(20);
    await dispatch(ctx, "claudeRemoveTask", [b]);
    assert(!be.claude.tasks.some((t) => t.id === b) && be.claude.tasks.some((t) => t.id === a));
    await dispatch(ctx, "saveSettings", [{ claudeParallel: 3 }]);
    be.claude.o.spawnImpl = fakeSpawn(reply);
  });
  await test("alerts: done, out of usage, failed (and nothing when you stop it)", async () => {
    const got = [];
    const on = (a) => got.push(a.kind);
    be.on("alert", on);
    const run = async (script, text) => {
      be.claude.o.spawnImpl = script;
      const id = await dispatch(ctx, "claudeStartTask", [text]);
      for (let i = 0; i < 80 && be.claude.busy; i++) await wait(20);
      return id;
    };
    await run(fakeSpawn(reply), "ok job");
    const u = await run(fakeSpawn(() => [{ type: "result", is_error: true, result: "Claude AI usage limit reached|1795400000", duration_ms: 5 }]), "big job");
    assert(be.claude.task(u).messages.some((m) => /run out of Claude usage/.test(m.text)));
    // crashes without any answer
    await run((exe, args) => { const p = new EventEmitter(); p.stdout = new EventEmitter(); p.stderr = new EventEmitter(); p.stdin = { end: () => setTimeout(() => { p.stderr.emit("data", Buffer.from("Error: something broke")); p.emit("close", 1); }, 5) }; p.kill = () => {}; return p; }, "bad job");
    be.claude.o.spawnImpl = fakeSpawn(reply, 200);
    const s = await dispatch(ctx, "claudeStartTask", ["stop me"]);
    await dispatch(ctx, "claudeStop", [s]);
    for (let i = 0; i < 80 && be.claude.busy; i++) await wait(20);
    be.off("alert", on);
    assert.deepEqual(got, ["done", "usage", "failed"]);
    be.claude.o.spawnImpl = fakeSpawn(reply);
  });
  await test("look & sound settings are checked", async () => {
    await dispatch(ctx, "saveSettings", [{ notifyStyle: "loud", volume: 5, soundMap: { done: "coin", "bad key!": "x", failed: "<script>" }, themeId: "galaxy", themeLook: { bg: "#0e0a1c", accent: "red" }, keepRunning: false }]);
    const st = be.d.settings;
    assert.equal(st.notifyStyle, "vyron"); assert.equal(st.volume, 1); assert.deepEqual(st.soundMap, { done: "coin" });
    assert.equal(st.themeId, "galaxy"); assert.equal(st.themeLook.bg, "#0e0a1c"); assert.equal(st.themeLook.accent, null); assert.equal(st.keepRunning, false);
    assert.equal(st.uiSounds, true); assert.equal(st.uiPack, "soft"); // on by default
    assert.equal(st.uiHover, false); // hover sounds off by default
    await dispatch(ctx, "saveSettings", [{ uiSounds: false, uiHover: true, uiPack: "space" }]);
    assert.equal(st.uiSounds, false); assert.equal(st.uiHover, true); assert.equal(st.uiPack, "space");
    await dispatch(ctx, "saveSettings", [{ uiPack: "<bad>" }]);
    assert.equal(st.uiPack, "soft");
    await dispatch(ctx, "saveSettings", [{ notifyStyle: "off", keepRunning: true }]);
    assert.equal(be.d.settings.notifyStyle, "off");
  });
  await test("old single chat (v1.0) becomes the first task", () => {
    const dir = path.join(TMP, "old");
    fs.mkdirSync(dir, { recursive: true });
    fs.writeFileSync(path.join(dir, "claude-chat.json"), JSON.stringify({ sessionId: "s-old", model: "claude-opus-5-5", messages: [{ role: "user", text: "hi", at: 1 }] }));
    const { ClaudeRunner } = require("../src/claude");
    const r = new ClaudeRunner({ dataDir: dir, exe: null, control: () => null, settings: () => ({}) });
    assert.equal(r.tasks.length, 1);
    assert.equal(r.tasks[0].sessionId, "s-old");
    assert.equal(r.public().tasks[0].modelName, "Opus 5.5");
  });
  await test("Claude's task list (TodoWrite) and what it's doing now come from the stream — no extra messages", () => {
    const dir = path.join(TMP, "todo"); fs.mkdirSync(dir, { recursive: true });
    const { ClaudeRunner } = require("../src/claude");
    const r = new ClaudeRunner({ dataDir: dir, exe: null, control: () => null, settings: () => ({}) });
    const t = r.tasks[0]; t.busy = true; t.startedAt = 1000;
    const line = (content) => r.onLine(t, JSON.stringify({ type: "assistant", message: { content } }), () => {});
    line([{ type: "tool_use", name: "TodoWrite", input: { todos: [{ content: "Build the map", status: "completed", activeForm: "Building the map" }, { content: "Add the shop", status: "in_progress", activeForm: "Adding the shop" }, { content: "Test it", status: "weird" }] } }]);
    let p = r.public().tasks[0];
    assert.deepEqual(p.todos.map((x) => x.status), ["completed", "in_progress", "pending"]);
    assert.equal(p.todos[1].activeForm, "Adding the shop");
    assert.equal(t.messages.length, 0, "the task list isn't shown as a tool step");
    line([{ type: "tool_use", name: "mcp__roblox_studio__execute_luau", input: { code: "print(1)" } }]);
    p = r.public().tasks[0];
    assert(p.now && t.messages.at(-1).role === "tool" && p.startedAt === 1000, "what it's doing now");
    line([{ type: "text", text: "Done!" }]);
    assert.equal(r.public().tasks[0].now, null, "an answer clears the working line");
    t.busy = false; assert.equal(r.public().tasks[0].now, null);
    assert(r.args(t).includes("TodoWrite"), "TodoWrite is allowed");
  });
  await test("new chat forgets the session", async () => {
    await dispatch(ctx, "claudeNewChat", []);
    assert.equal(be.claude.tasks[0].sessionId, null);
    assert.equal(be.publicState().claude.tasks[0].messages.length, 0);
  });

  console.log("Claude connector (MCP)");
  const client = new Client({ name: "test", version: "1" });
  await client.connect(new StreamableHTTPClientTransport(new URL("http://127.0.0.1:47292/mcp"), { requestInit: { headers: { Authorization: "Bearer " + control.cfg.token } } }));
  const callTool = async (name, args = {}) => { const r = await client.callTool({ name, arguments: args }); if (r.isError) throw new Error(r.content[0].text); return JSON.parse(r.content[0].text.startsWith("{") || r.content[0].text.startsWith("[") ? r.content[0].text : JSON.stringify(r.content[0].text)); };
  await test("only Claude-companion tools (no agents, roles or local AIs)", async () => {
    const names = (await client.listTools()).tools.map((t) => t.name);
    for (const n of ["vyron_status", "vyron_list_ideas", "vyron_pick_ideas", "vyron_add_idea", "vyron_revenue", "vyron_notify", "vyron_list_projects", "vyron_set_project"]) assert(names.includes(n), n);
    assert(!names.some((n) => /agent|role|local|model|task|chat/.test(n)), names.join(","));
  });
  await test("status shows the project, ideas and kroner", async () => {
    const s = await callTool("vyron_status");
    assert.equal(s.activeProject.name, "Test Game");
    assert.equal(s.pickedIdeas, 3);
    assert.equal(s.revenue.minRobux, 30000);
    assert(s.revenue.rate.krPerRobux > 0.02 && s.revenue.rate.krPerRobux < 0.03);
  });
  await test("Claude can list ideas by genre and pick them", async () => {
    const r = await callTool("vyron_list_ideas", { category: "brainrot" });
    assert(r.ideas.length >= 10 && r.ideas.every((i) => i.category === "Brainrot"));
    await callTool("vyron_pick_ideas", { ids: [r.ideas[1].id] });
    assert.deepEqual(be.d.picked, [r.ideas[1].id]);
  });
  await test("Claude can show a message in VYRON", async () => {
    let got = null;
    be.once("notify", (n) => (got = n));
    await callTool("vyron_notify", { message: "Your game is ready" });
    assert.equal(got.text, "Your game is ready");
  });
  console.log("PC control");
  const pcCall = (name, args = {}) => client.callTool({ name, arguments: args });
  await test("off by default: Claude can't see or touch the PC", async () => {
    assert.equal(be.publicState().pc.mode, "off");
    const r = await pcCall("vyron_pc_screenshot");
    assert(r.isError && /PC control is off/.test(r.content[0].text));
    assert.equal(pcDone.length, 0);
  });
  await test("ask mode: nothing happens until the user allows it", async () => {
    await dispatch(ctx, "saveSettings", [{ pcControl: "ask" }]);
    const p = pcCall("vyron_pc_click", { x: 100, y: 50 });
    for (let i = 0; i < 50 && !be.pcAsks.length; i++) await wait(10);
    const ask = be.publicState().pc.asks[0];
    assert.equal(ask.what, "Click at (100, 50)");
    assert.equal(pcDone.length, 0, "must wait for the OK");
    await dispatch(ctx, "pcAnswer", [ask.id, "allow"]);
    assert(!(await p).isError);
    assert.deepEqual(pcDone, ["click 100,50,left,false"]);
  });
  await test("deny is passed back to Claude, and nothing is done", async () => {
    const p = pcCall("vyron_pc_type", { text: "hello" });
    for (let i = 0; i < 50 && !be.pcAsks.length; i++) await wait(10);
    assert.equal(be.pcAsks[0].what, "Type “hello”");
    await dispatch(ctx, "pcAnswer", [be.pcAsks[0].id, "deny"]);
    const r = await p;
    assert(r.isError && /said no/.test(r.content[0].text));
    assert.equal(pcDone.length, 1);
  });
  await test("allow 10 min: later actions don't ask; Stop takes it back", async () => {
    const p = pcCall("vyron_pc_key", { keys: "ctrl+s" });
    for (let i = 0; i < 50 && !be.pcAsks.length; i++) await wait(10);
    await dispatch(ctx, "pcAnswer", [be.pcAsks[0].id, "allow10"]);
    await p;
    assert(be.publicState().pc.allowedUntil > Date.now());
    await pcCall("vyron_pc_type", { text: "hi" });
    assert.deepEqual(pcDone.slice(-2), ["key ctrl+s", "type hi"]);
    await dispatch(ctx, "pcRevoke", []);
    assert.equal(be.publicState().pc.allowedUntil, 0);
  });
  await test("PC questions: one at a time, with an id for the pop-up's buttons; nothing runs while one is open; Stop refuses the rest", async () => {
    await dispatch(ctx, "saveSettings", [{ pcControl: "ask" }]);
    const alerts = [], onA = (a) => alerts.push(a); be.on("alert", onA);
    const open = async () => { for (let i = 0; i < 100 && !be.pcAsks.length; i++) await wait(10); return be.pcAsks[0]; };
    const n = pcDone.length, a = pcCall("vyron_pc_click", { x: 5, y: 6 }), b = pcCall("vyron_pc_type", { text: "two" }), c = pcCall("vyron_pc_type", { text: "three" });
    const first = await open(); await wait(60);
    assert.equal(be.pcAsks.length, 1, "only one question at a time");
    assert(alerts.length === 1 && alerts[0].askId === first.id && alerts[0].kind === "approval" && alerts[0].body === first.what, "the alert carries what the buttons need");
    assert.equal(pcDone.length, n, "nothing has run");
    await dispatch(ctx, "pcAnswer", [first.id, "allow"]); await a;
    const second = await open();
    assert(second && second.id !== first.id && pcDone.length === n + 1, "the click ran before the next question came up");
    await dispatch(ctx, "pcAnswer", [second.id, "deny"]);
    assert((await b).isError, "denied");
    await open();
    await dispatch(ctx, "pcRevoke", []);
    assert((await c).isError && pcDone.length === n + 1, "Stop refuses what's waiting");
    const d = pcCall("vyron_pc_type", { text: "four" }), e = pcCall("vyron_pc_type", { text: "five" });
    await open(); await wait(40); await dispatch(ctx, "pcRevoke", []);
    assert((await d).isError && (await e).isError && !be.pcAsks.length, "also the ones still in line, without asking again");
    const f = pcCall("vyron_pc_type", { text: "six" }); // and it works again afterwards
    await dispatch(ctx, "pcAnswer", [(await open()).id, "allow"]);
    assert(!(await f).isError && pcDone.at(-1) === "type six");
    be.off("alert", onA);
  });
  await test("Pictures: the team makes pictures with the user's own OpenAI key — kept secret, limited per day, only in the images folder", async () => {
    const KEY = "sk-test" + "x".repeat(40), PNG = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10, 1, 2, 3]).toString("base64");
    const calls = []; let reply = { status: 200, body: { data: [{ b64_json: PNG }] } };
    const realFetch = be.fetch;
    be.fetch = async (url, o) => { calls.push({ url, o, body: JSON.parse(o.body) }); return { ok: reply.status < 300, status: reply.status, json: async () => reply.body }; };
    const tool = (name, args) => client.callTool({ name, arguments: args || {} });
    try {
      const off = await tool("vyron_image_generate", { prompt: "a crate icon" });
      assert(off.isError && /vyron_picture_request|hasn't added an OpenAI API key/.test(off.content[0].text) && !calls.length, "off without a key, nothing is sent");
      await assert.rejects(dispatch(ctx, "setOpenAIKey", ["hello"]), /doesn't look like an OpenAI API key/);
      await dispatch(ctx, "setOpenAIKey", [KEY]);
      // free by default: the team asks the user, and never pays without "automatic"
      assert.equal(be.publicState().images.mode, "manual");
      const freeTry = await tool("vyron_image_generate", { prompt: "a crate icon" });
      assert(freeTry.isError && /vyron_picture_request/.test(freeTry.content[0].text) && !calls.length, "manual mode never calls OpenAI");
      const req = await tool("vyron_picture_request", { filename: "coin_icon", prompt: "A chunky gold coin, studded toy style", transparent: true, role: "UI Maker" });
      assert(!req.isError && /Added to the user's picture list/.test(req.content[0].text));
      await tool("vyron_picture_request", { filename: "coin_icon.png", prompt: "A chunky gold coin, studded toy style, shiny", transparent: true });
      let needs = be.publicState().images.needs;
      assert(needs.length === 1 && needs[0].filename === "coin_icon.png" && /shiny/.test(needs[0].prompt) && !needs[0].done, "one entry per file name, the newest description");
      assert(/transparent background \(PNG\)/.test(needs[0].copy) && /No text, letters, logos/.test(needs[0].copy) && /square/.test(needs[0].copy), "a ready-to-paste prompt");
      assert((await tool("vyron_picture_request", { filename: "../x.png", prompt: "y" })).isError, "no paths");
      fs.writeFileSync(path.join(be.imageDir(), "coin_icon.png"), "png");
      needs = be.publicState().images.needs;
      assert(needs[0].done, "ticked off when the user saved it");
      assert.deepEqual(JSON.parse((await tool("vyron_image_list")).content[0].text).stillNeeded, []);
      // "Open in ChatGPT": the prompt goes in the link; VYRON picks the next finished download up and names it
      const DL = path.join(TMP, "Downloads"); fs.mkdirSync(DL, { recursive: true }); process.env.VYRON_DOWNLOADS = DL; be._picEvery = 40;
      fs.writeFileSync(path.join(DL, "old.png"), "x".repeat(200)); fs.utimesSync(path.join(DL, "old.png"), new Date(Date.now() - 3600e3), new Date(Date.now() - 3600e3));
      await tool("vyron_picture_request", { filename: "jet_icon.png", prompt: "A studded toy jet" });
      const jet = be.publicState().images.needs.find((x) => x.filename === "jet_icon.png");
      const open = await dispatch(ctx, "pictureOpen", [jet.id]);
      assert(open.url.startsWith("https://chatgpt.com/?q=") && decodeURIComponent(open.url.split("?q=")[1]) === jet.copy, "the full prompt is filled in");
      assert.deepEqual(be.publicState().images.waiting, [jet.id]);
      fs.writeFileSync(path.join(DL, "ChatGPT Image 28 nov 2026.png.crdownload"), "partial"); // still downloading: ignored
      await wait(150);
      assert(!be.publicState().images.needs.find((x) => x.id === jet.id).done, "nothing taken yet");
      fs.renameSync(path.join(DL, "ChatGPT Image 28 nov 2026.png.crdownload"), path.join(DL, "ChatGPT Image 28 nov 2026.webp"));
      fs.writeFileSync(path.join(DL, "ChatGPT Image 28 nov 2026.webp"), "W".repeat(500));
      for (let i = 0; i < 50 && be.publicState().images.waiting.length; i++) await wait(40);
      assert(fs.readFileSync(path.join(be.imageDir(), "jet_icon.webp"), "utf8") === "W".repeat(500), "saved under the right name, keeping its kind");
      assert(be.publicState().images.needs.find((x) => x.id === jet.id).done && !be.publicState().images.waiting.length, "ticked off, done waiting");
      assert(!fs.existsSync(path.join(be.imageDir(), "old.png")) && fs.existsSync(path.join(DL, "old.png")), "older downloads are left alone, and nothing is deleted from Downloads");
      // VYRON's own ChatGPT window: downloads go straight into images, under the list name or a safe unique name
      await tool("vyron_picture_request", { filename: "thumb.png", prompt: "A game thumbnail" });
      const th = be.publicState().images.needs.find((x) => x.filename === "thumb.png");
      be.pictureOpen(th.id);
      assert.equal(be.picturePathFor(th.id, "ChatGPT Image.webp"), path.join(be.imageDir(), "thumb.webp"));
      assert.equal(be.picturePathFor(th.id, "weird.exe"), path.join(be.imageDir(), "thumb.png"), "only picture endings");
      fs.writeFileSync(be.picturePathFor(th.id, "x.png"), "P".repeat(300)); be.pictureGot(th.id, path.join(be.imageDir(), "thumb.png"));
      assert(be.publicState().images.needs.find((x) => x.id === th.id).done && !be.publicState().images.waiting.includes(th.id), "ticked off, done waiting");
      const free = be.picturePathFor(null, "../ChatGPT Image 28. nov.png");
      assert.equal(path.dirname(free), be.imageDir()); assert.equal(path.basename(free), "ChatGPT_Image_28._nov.png");
      fs.writeFileSync(free, "x"); assert.equal(path.basename(be.picturePathFor(null, "ChatGPT Image 28. nov.png")), "ChatGPT_Image_28._nov_2.png", "never overwrites");
      await dispatch(ctx, "pictureRemove", [th.id]);
      await dispatch(ctx, "pictureRemove", [jet.id]);

      // Many at once: one ChatGPT sheet, cut apart in reading order and named; a zip works too
      const { readZip, findPieces } = require("../src/sheet");
      const enc = (p) => Buffer.concat([Buffer.from(JSON.stringify([p.width, p.height]) + "\n"), p.data]);
      const dec = (b) => { const i = b.indexOf(10); if (i < 0 || b[0] !== 91) return null; const [width, height] = JSON.parse(b.subarray(0, i)); return { width, height, data: b.subarray(i + 1) }; };
      be.host.decodeImage = dec; be.host.encodePng = enc;
      const W = 600, H = 400, px = Buffer.alloc(W * H * 4, 255); // white sheet, 3 × 2 pictures
      const box = (x0, y0, w, h, c) => { for (let y = y0; y < y0 + h; y++) for (let x = x0; x < x0 + w; x++) { const k = (y * W + x) * 4; px[k] = c[0]; px[k + 1] = c[1]; px[k + 2] = c[2]; px[k + 3] = 255; } };
      const cols = [[200, 30, 30], [30, 160, 30], [30, 30, 200], [200, 200, 30], [160, 30, 160], [30, 160, 160]];
      cols.forEach((c, i) => { const x = 40 + (i % 3) * 200, y = 40 + Math.floor(i / 3) * 200 + (i === 1 ? 12 : 0); box(x, y, 110, 110, [0, 0, 0]); box(x + 8, y + 8, 94, 94, c); box(x + 40, y + 40, 20, 20, [255, 255, 255]); });
      box(160, 45, 8, 8, [255, 220, 0]); // a sparkle next to the first picture
      const names = ["gem_icon", "cash_icon", "luck_icon", "speed_icon", "rebirth_icon", "index_icon"];
      for (const f of names) await tool("vyron_picture_request", { filename: f, prompt: `A studded ${f.replace("_icon", "")} icon`, transparent: true });
      await tool("vyron_picture_request", { filename: "wide_thumb", prompt: "A wide thumbnail", size: "1536x1024" });
      const b = await dispatch(ctx, "pictureBatch", []);
      assert.equal(b.count, 6, "square pictures only");
      const q = decodeURIComponent(b.url.split("?q=")[1]);
      assert(/ONE square picture/.test(q) && /3 columns and 2 rows/.test(q) && /1\. A studded gem icon\n2\. A studded cash icon/.test(q) && !/wide thumbnail/.test(q), "one sheet prompt, numbered in order");
      assert(be.publicState().images.waiting.includes("batch"));
      const pieces = findPieces({ width: W, height: H, data: px }, 6);
      assert.equal(pieces.length, 6, "six pieces");
      assert(pieces[0].x < 50 && pieces[0].x + pieces[0].width >= 168, "the sparkle belongs to the first picture");
      const dropR = await dispatch(ctx, "pictureDrop", ["ChatGPT Image.png", enc({ width: W, height: H, data: px }).toString("base64")]);
      assert.deepEqual(dropR.saved, names.map((n) => n + ".png"));
      const cash = dec(fs.readFileSync(path.join(be.imageDir(), "cash_icon.png"))), mid = ((cash.height >> 1) * cash.width + (cash.width >> 1)) * 4;
      assert(cash.data[mid - 100 + 1] === 160 && cash.data[mid - 100] === 30 && cash.data[mid + 3] === 255 && cash.data[3] === 0, "the green one, cut out, background made clear");
      assert(cash.data[mid] === 255 && cash.data[mid + 1] === 255, "white inside the picture stays white");
      assert(!be.publicState().images.waiting.includes("batch") && fs.readdirSync(path.join(be.imageDir(), "sheets")).length === 1, "done waiting; the sheet is kept");
      assert(be.publicState().images.needs.filter((n) => names.includes(n.filename.replace(".png", ""))).every((n) => n.done));
      // a zip: matching names go in under them, others keep a safe name of their own
      const zipOf = (files) => { const parts = [], cd = []; let off = 0; for (const [name, data] of files) { const n = Buffer.from(name), raw = require("zlib").deflateRawSync(data), h = Buffer.alloc(30); h.writeUInt32LE(0x04034b50, 0); h.writeUInt16LE(8, 8); h.writeUInt32LE(raw.length, 18); h.writeUInt32LE(data.length, 22); h.writeUInt16LE(n.length, 26); const c = Buffer.alloc(46); c.writeUInt32LE(0x02014b50, 0); c.writeUInt16LE(8, 10); c.writeUInt32LE(raw.length, 20); c.writeUInt32LE(data.length, 24); c.writeUInt16LE(n.length, 28); c.writeUInt32LE(off, 42); parts.push(h, n, raw); cd.push(c, n); off += 30 + n.length + raw.length; } const cdb = Buffer.concat(cd), e = Buffer.alloc(22); e.writeUInt32LE(0x06054b50, 0); e.writeUInt16LE(files.length, 8); e.writeUInt16LE(files.length, 10); e.writeUInt32LE(cdb.length, 12); e.writeUInt32LE(off, 16); return Buffer.concat([...parts, cdb, e]); };
      const z = zipOf([["pics/wide_thumb.png", Buffer.from("THUMB")], ["extra art.webp", Buffer.from("EXTRA")], ["__MACOSX/._x.png", Buffer.from("junk")]]);
      assert.equal(readZip(z).length, 3);
      const zr = await dispatch(ctx, "pictureDrop", ["pictures.zip", z.toString("base64")]);
      assert.deepEqual(zr.saved, ["wide_thumb.png", "extra_art.webp"]);
      assert.equal(fs.readFileSync(path.join(be.imageDir(), "wide_thumb.png"), "utf8"), "THUMB");
      assert(fs.existsSync(path.join(be.imageDir(), "extra_art.webp")) && !fs.existsSync(path.join(be.imageDir(), "_x.png")), "junk from Macs is left out");
      await assert.rejects(dispatch(ctx, "pictureDrop", ["notes.txt", Buffer.from("hi").toString("base64")]), /Drop a picture/);
      for (const n of be.publicState().images.needs) await dispatch(ctx, "pictureRemove", [n.id]);
      await dispatch(ctx, "pictureRemove", [needs[0].id]);
      assert.equal(be.publicState().images.needs.length, 0);
      await dispatch(ctx, "saveSettings", [{ imageMode: "auto" }]);
      const st = JSON.stringify(be.publicState()) + JSON.stringify(be.exportForAccount());
      assert(be.publicState().images.set && !st.includes(KEY), "the key never reaches the app's screen or the account sync");
      const r = await tool("vyron_image_generate", { prompt: "a blocky red crate icon", filename: "crate_icon.png", transparent: true });
      assert(!r.isError && r.content[0].type === "image" && r.content[0].data === PNG && r.content[0].mimeType === "image/png", "Claude sees the picture");
      const c = calls.at(-1);
      assert.equal(c.url, "https://api.openai.com/v1/images/generations");
      assert.equal(c.o.headers.Authorization, "Bearer " + KEY);
      assert.deepEqual(c.body, { model: "gpt-image-2.6-flare", prompt: "a blocky red crate icon", n: 1, size: "1024x1024", quality: "medium", background: "transparent", output_format: "png" });
      const saved = path.join(be.imageDir(), "crate_icon.png");
      assert(fs.existsSync(saved) && fs.readFileSync(saved).toString("base64") === PNG, "saved in the project's images folder");
      await tool("vyron_image_generate", { prompt: "again", filename: "crate_icon.png" });
      assert(fs.existsSync(path.join(be.imageDir(), "crate_icon_2.png")), "never overwrites");
      assert((await tool("vyron_image_generate", { prompt: "x", filename: "../evil.png" })).isError, "no paths in file names");
      assert((await tool("vyron_image_edit", { image: "../../secret.png", prompt: "x" })).isError, "only pictures from the images folder");
      const e = await tool("vyron_image_edit", { image: "crate_icon.png", prompt: "make it gold", filename: "crate_gold.png" });
      assert(!e.isError && calls.at(-1).url.endsWith("/images/edits") && calls.at(-1).body.images[0].image_url === "data:image/png;base64," + PNG, "edit sends the picture itself");
      assert(fs.readFileSync(saved).toString("base64") === PNG, "the original is untouched");
      await dispatch(ctx, "saveSettings", [{ imageModel: "gpt-image-2.5-sunburst", imageQuality: "high", imageDailyCap: "4" }]);
      await tool("vyron_image_generate", { prompt: "y" });
      assert(calls.at(-1).body.model === "gpt-image-2.5-sunburst" && calls.at(-1).body.quality === "high", "the user's settings");
      assert.equal(be.publicState().images.today, 4);
      const n = calls.length, capped = await tool("vyron_image_generate", { prompt: "z" });
      assert(capped.isError && /picture limit \(4\)/.test(capped.content[0].text) && calls.length === n, "the daily limit stops it before anything is paid");
      await dispatch(ctx, "saveSettings", [{ imageDailyCap: 50, imageModel: "gpt-image-9", imageQuality: "ultra" }]);
      assert(be.d.settings.imageModel === "gpt-image-2.6-flare" && be.d.settings.imageQuality === "medium", "unknown settings fall back");
      reply = { status: 401, body: { error: { message: "Incorrect API key provided: " + KEY } } };
      const bad = await tool("vyron_image_generate", { prompt: "w" });
      assert(bad.isError && /key is wrong or was revoked/.test(bad.content[0].text) && !bad.content[0].text.includes(KEY));
      reply = { status: 400, body: { error: { message: "Your request was rejected by the safety system. key " + KEY } } };
      const mod = await tool("vyron_image_generate", { prompt: "w" });
      assert(/safety system/.test(mod.content[0].text) && !mod.content[0].text.includes(KEY), "OpenAI's reason, without the key");
      const list = JSON.parse((await tool("vyron_image_list")).content[0].text);
      assert(list.pictures.includes("crate_gold.png"));
      await dispatch(ctx, "clearOpenAIKey", []);
      assert(!be.publicState().images.set && !be.d.secrets.openaiKey);
    } finally { be.fetch = realFetch; delete be.d.secrets.openaiKey; }
  });
  await test("screenshots reach Claude as an image with the mouse position", async () => {
    await dispatch(ctx, "saveSettings", [{ pcControl: "on" }]);
    const r = await pcCall("vyron_pc_screenshot");
    assert.equal(r.content[0].type, "image");
    assert.equal(r.content[0].mimeType, "image/jpeg");
    assert(/1600×670 \(real screen 3440×1440\)\. Mouse is at \(800, 335\)/.test(r.content[1].text), r.content[1].text);
    assert(be.publicState().pc.activeAt > 0);
  });
  await test("Claude is told the PC rules only when PC control is on", async () => {
    await dispatch(ctx, "claudeSend", ["hi", be.claude.tasks.at(-1).id]);
    for (let i = 0; i < 250 && be.claude.busy; i++) await wait(20);
    const sys = (r) => r.args[r.args.indexOf("--append-system-prompt") + 1];
    assert(/Never type passwords/.test(sys(spawned.at(-1))));
    await dispatch(ctx, "saveSettings", [{ pcControl: "off" }]);
    await dispatch(ctx, "claudeSend", ["hi", be.claude.tasks.at(-1).id]);
    for (let i = 0; i < 250 && be.claude.busy; i++) await wait(20);
    assert(!/PC control is on/.test(sys(spawned.at(-1))));
  });
  await test("key combos and typed text can't break out", () => {
    const { keyCombo, sendKeysText } = require("../src/pc");
    assert.equal(keyCombo("ctrl+shift+s"), "^+s");
    assert.equal(keyCombo("alt+f4"), "%{F4}");
    assert.throws(() => keyCombo("win+r"), /Unsupported modifier/);
    assert.equal(sendKeysText("a+b {x} 100%"), "a{+}b {{}x{}} 100{%}");
  });
  await test("wrong key is refused", async () => {
    const r = await fetch("http://127.0.0.1:47292/rpc/vyron_status", { method: "POST", headers: { Authorization: "Bearer nope" } });
    assert.equal(r.status, 401);
  });
  await client.close();

  await control.stop();
  await be.shutdown();
  fs.rmSync(TMP, { recursive: true, force: true });
  console.log(`\n${passed} passed, ${failed} failed`);
  process.exit(failed ? 1 : 0);
})();
