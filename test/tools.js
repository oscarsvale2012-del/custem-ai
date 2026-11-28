// Tests for VYRON's tools next to the Game Maker: the Roblox Tracker (with a fake Roblox catalog) and Timers.
const assert = require("assert");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { Backend } = require("../src/core");
const { dispatch } = require("../src/api");
const { parseCreator } = require("../src/extras");

let passed = 0, failed = 0;
async function test(name, fn) {
  try { await fn(); passed++; console.log("  ✓", name); }
  catch (e) { failed++; console.log("  ✗", name, "\n     ", e.message); }
}
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const json = (o, status = 200) => new Response(JSON.stringify(o), { status, headers: { "Content-Type": "application/json" } });

// A fake Roblox: the catalog lists `catalog[creator]`, newest first.
const catalog = { "User:1": [], "Group:7": [] };
let calls = [], busy = false;
const item = (id, name, extra = {}) => ({ id, itemType: "Asset", assetType: 8, name, price: 100, itemRestrictions: [], offSaleDeadline: null, totalQuantity: 0, unitsAvailableForConsumption: 0, itemCreatedUtc: "2026-11-28T10:00:00Z", ...extra });
const fakeFetch = async (url, opt = {}) => {
  calls.push(url);
  const u = new URL(url);
  if (u.hostname === "catalog.roblox.com") {
    if (busy) return json({ errors: [{ message: "Too many requests" }] }, 429);
    return json({ data: catalog[`${u.searchParams.get("CreatorType")}:${u.searchParams.get("CreatorTargetId")}`] || [] });
  }
  if (u.hostname === "thumbnails.roblox.com") return json({ data: (u.searchParams.get("assetIds") || "").split(",").map((id) => ({ targetId: Number(id), state: "Completed", imageUrl: `https://tr.rbxcdn.com/${id}/150/150/Png` })) });
  if (url === "https://groups.roblox.com/v1/groups/7") return json({ id: 7, name: "Cool Group" });
  if (url === "https://users.roblox.com/v1/users/156") return json({ id: 156, name: "builderman" });
  if (url === "https://users.roblox.com/v1/usernames/users") { const n = JSON.parse(opt.body).usernames[0]; return json({ data: n === "Stickmasterluke" ? [{ id: 80254, name: "Stickmasterluke" }] : [] }); }
  return new Response("", { status: 404 });
};

(async () => {
  const TMP = fs.mkdtempSync(path.join(os.tmpdir(), "vyron-tools-"));
  const be = new Backend({ dataDir: TMP, encrypt: (s) => s, decrypt: (s) => s, studio: false, fetchImpl: fakeFetch, claude: { exe: "C:/fake/claude.exe" } });
  const ctx = { backend: be };
  const alerts = []; be.on("alert", (a) => alerts.push(a));

  console.log("Roblox Tracker");
  await test("links, ids and names become creators to watch", () => {
    assert.deepEqual(parseCreator("https://www.roblox.com/users/1/profile"), { type: "User", id: 1 });
    assert.deepEqual(parseCreator("https://www.roblox.com/da/communities/7/Cool-Group#!/about"), { type: "Group", id: 7 });
    assert.deepEqual(parseCreator("https://www.roblox.com/groups/7/x"), { type: "Group", id: 7 });
    assert.deepEqual(parseCreator("156"), { type: "User", id: 156 });
    assert.deepEqual(parseCreator("Stickmasterluke"), { type: "User", name: "Stickmasterluke" });
    assert.equal(parseCreator("not a link at all!"), null);
  });
  await test("watches Roblox by default; the first look only learns what's already there", async () => {
    catalog["User:1"] = [item(11, "Old Hat"), item(12, "Old Back Thing", { assetType: 46 })];
    const s = be.publicState().tracker;
    assert(s.on && s.every === 60 && s.ping && s.creators.length === 1 && s.creators[0].name === "Roblox" && s.creators[0].key === "User:1");
    const r = await dispatch(ctx, "trackerCheck", []);
    assert.equal(r.found, 0); assert.equal(alerts.length, 0, "no ping for old items");
    assert.equal(r.items.length, 2); assert(r.items.every((i) => !i.isNew && i.thumb && i.thumb.startsWith("https://tr.rbxcdn.com/")));
    assert.equal(r.items.find((i) => i.id === 12).kind, "Back");
  });
  await test("a new item pings with its price, stock and off-sale time; you open it yourself", async () => {
    const off = new Date(Date.now() + 3 * 3600e3).toISOString();
    catalog["User:1"] = [item(13, "Shiny Limited", { price: 500, itemRestrictions: ["Collectible"], totalQuantity: 5000, unitsAvailableForConsumption: 1234, offSaleDeadline: off }), item(14, "Free Crown", { price: 0, priceStatus: "Free" }), ...catalog["User:1"]];
    const r = await dispatch(ctx, "trackerCheck", []);
    assert.equal(r.found, 2);
    const lim = r.items.find((i) => i.id === 13);
    assert(lim.isNew && lim.priceText === "500 Robux" && lim.limited === "Limited · 1234 of 5000 left" && lim.offSale === Date.parse(off));
    assert.equal(lim.url, "https://www.roblox.com/catalog/13");
    assert.equal(r.items.find((i) => i.id === 14).priceText, "FREE");
    assert.equal(alerts.length, 2);
    assert(alerts.every((a) => a.kind === "drop" && a.page === "tracker"));
    assert(/Shiny Limited/.test(alerts[0].title) && /500 Robux · Limited · 1234 of 5000 left · goes off sale/.test(alerts[0].body));
    assert(r.items[0].isNew && r.items[1].isNew && !r.items[2].isNew, "new ones first");
    assert.equal(be.publicState().tracker.newCount, 2);
    await dispatch(ctx, "trackerSeen", []);
    assert.equal(be.publicState().tracker.newCount, 0, "seen: the counter goes away");
    assert.equal((await dispatch(ctx, "trackerCheck", [])).found, 0, "never pinged twice for the same item");
  });
  await test("'only free' and 'ping me' settings; sold out limited", async () => {
    await dispatch(ctx, "trackerSet", [{ freeOnly: true }]);
    catalog["User:1"] = [item(15, "Paid Wings", { price: 75 }), item(16, "Sold Out", { itemRestrictions: ["LimitedUnique"], totalQuantity: 20, unitsAvailableForConsumption: 0 }), ...catalog["User:1"]];
    alerts.length = 0;
    const r = await dispatch(ctx, "trackerCheck", []);
    assert.equal(r.found, 2); assert.equal(alerts.length, 0, "free only: paid items don't ping (they're still listed)");
    assert.equal(r.items.find((i) => i.id === 16).limited, "Limited · sold out (20)");
    await dispatch(ctx, "trackerSet", [{ freeOnly: false, ping: false }]);
    catalog["User:1"] = [item(17, "Quiet Hat"), ...catalog["User:1"]];
    await dispatch(ctx, "trackerCheck", []);
    assert.equal(alerts.length, 0, "ping off");
    await dispatch(ctx, "trackerSet", [{ ping: true }]);
    await assert.rejects(dispatch(ctx, "trackerSet", [{ every: 5 }]), /how often/);
  });
  await test("watch more creators (link or user name); remove them again", async () => {
    catalog["Group:7"] = [item(21, "Group Shirt", { assetType: 11 })];
    let s = await dispatch(ctx, "trackerAddCreator", ["https://www.roblox.com/communities/7/Cool-Group"]);
    assert.deepEqual(s.creators.map((c) => c.name), ["Roblox", "Cool Group"]);
    await wait(30);
    assert(be.publicState().tracker.creators[1].ready, "learned what the group already has");
    s = await dispatch(ctx, "trackerAddCreator", ["Stickmasterluke"]);
    assert.equal(s.creators[2].id, 80254);
    await assert.rejects(dispatch(ctx, "trackerAddCreator", ["https://www.roblox.com/communities/7/again"]), /already on the list/);
    await assert.rejects(dispatch(ctx, "trackerAddCreator", ["NoSuchUser123"]), /Couldn't find/);
    await assert.rejects(dispatch(ctx, "trackerAddCreator", ["???"]), /Paste a Roblox profile/);
    catalog["Group:7"] = [item(22, "Group Pants", { assetType: 12 }), ...catalog["Group:7"]];
    alerts.length = 0;
    await dispatch(ctx, "trackerCheck", []);
    assert(alerts.length === 1 && /Group Pants/.test(alerts[0].title) && /Cool Group/.test(alerts[0].body));
    s = await dispatch(ctx, "trackerRemoveCreator", ["Group:7"]);
    assert(!s.creators.some((c) => c.key === "Group:7") && !s.items.some((i) => i.creatorKey === "Group:7"));
  });
  await test("Roblox busy (429): says so, tries again next time", async () => {
    busy = true;
    const r = await dispatch(ctx, "trackerCheck", []);
    assert(/too many checks/.test(r.error));
    busy = false;
    assert.equal((await dispatch(ctx, "trackerCheck", [])).error, null);
  });
  await test("checks by itself on the chosen interval, and stops when turned off", async () => {
    be._trFirst = 0; calls = [];
    be.trackerStart();
    await wait(60);
    assert(calls.some((u) => u.includes("catalog.roblox.com")), "first check right away");
    await dispatch(ctx, "trackerSet", [{ on: false }]);
    assert.equal(be._trTimer, null);
  });

  console.log("Timers");
  await test("a timer rings when it ends (pop-up + Timers page), once", async () => {
    alerts.length = 0;
    const t = await dispatch(ctx, "timerAdd", [{ name: "Quick test", minutes: 0.01 }]);
    assert(t.ends > Date.now() && !t.fired);
    assert.equal(be.publicState().timers[0].name, "Quick test");
    assert.equal(alerts.length, 0);
    await wait(900);
    assert.equal(alerts.length, 1); assert(alerts[0].kind === "timer" && alerts[0].page === "timers" && /Quick test/.test(alerts[0].title));
    assert(be.publicState().timers.find((x) => x.id === t.id).fired);
    await wait(50); assert.equal(alerts.length, 1, "only once");
  });
  await test("pause, go on, start again, remove, clear done", async () => {
    const t = await dispatch(ctx, "timerAdd", [{ name: "Long", minutes: 30 }]);
    await dispatch(ctx, "timerPause", [t.id]);
    let x = be.publicState().timers.find((y) => y.id === t.id);
    assert(x.paused > 29 * 60000 && x.paused <= 30 * 60000);
    await dispatch(ctx, "timerPause", [t.id]);
    x = be.publicState().timers.find((y) => y.id === t.id);
    assert(!x.paused && x.ends - Date.now() > 29 * 60000);
    const done = be.publicState().timers.find((y) => y.fired);
    await dispatch(ctx, "timerRestart", [done.id]);
    assert(!be.publicState().timers.find((y) => y.id === done.id).fired, "a done timer can run again");
    await dispatch(ctx, "timerRemove", [done.id]);
    await dispatch(ctx, "timerRemove", [t.id]);
    assert.equal(be.publicState().timers.length, 0);
  });
  await test("'remind me before it goes off sale': a timer at a moment, with the item's link", async () => {
    const at = Date.now() + 3600e3;
    const t = await dispatch(ctx, "timerAdd", [{ name: "Off sale soon: Shiny Limited", at, url: "https://www.roblox.com/catalog/13" }]);
    assert(t.ends === at && t.url === "https://www.roblox.com/catalog/13");
    const bad = await dispatch(ctx, "timerAdd", [{ name: "x", minutes: 1, url: "https://evil.example/" }]);
    assert.equal(bad.url, null, "only Roblox links");
    await assert.rejects(dispatch(ctx, "timerAdd", [{ name: "past", at: Date.now() - 1000 }]), /future/);
    await assert.rejects(dispatch(ctx, "timerAdd", [{ name: "zero", minutes: 0 }]), /how many minutes/);
    await dispatch(ctx, "timerClearDone", []);
  });
  await test("timers and the tracker survive a restart", async () => {
    be.toolsStop(); be.store.saveNow();
    const be2 = new Backend({ dataDir: TMP, encrypt: (s) => s, decrypt: (s) => s, studio: false, fetchImpl: fakeFetch, claude: { exe: "C:/fake/claude.exe" } });
    const s = be2.publicState();
    assert.equal(s.timers.length, 2); assert(!s.tracker.on && s.tracker.creators.length === 2 && s.tracker.items.length > 3);
    be2._timerTick(); assert(be2._tmrT, "timers are scheduled again");
    be2.toolsStop();
  });

  be.toolsStop();
  console.log(`\n${passed} passed, ${failed} failed`);
  process.exit(failed ? 1 : 0);
})();
