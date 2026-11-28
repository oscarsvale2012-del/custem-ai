"use strict";
/*
 * VYRON's tools next to the Game Maker:
 *  - Roblox Tracker: watches the Roblox catalog for new items from creators you pick (Roblox itself by default)
 *    and pings you the moment one shows up, so you can buy it before it's gone. VYRON never buys anything.
 *  - Timers: countdowns that ping you when they end (also "remind me before this item goes off sale").
 */
const now = () => Date.now();
const uid = (p) => p + "_" + Math.random().toString(36).slice(2, 10);
const ROBLOX = { type: "User", id: 1, name: "Roblox" };
const EVERY = [30, 60, 120, 300, 600];
const ASSET_KIND = { 2: "T-Shirt", 8: "Hat", 11: "Shirt", 12: "Pants", 18: "Face", 19: "Gear", 41: "Hair", 42: "Face accessory", 43: "Neck", 44: "Shoulder", 45: "Front", 46: "Back", 47: "Waist", 64: "T-Shirt", 65: "Shirt", 66: "Pants", 67: "Jacket", 68: "Sweater", 69: "Shorts", 70: "Left shoe", 71: "Right shoe", 72: "Dress/skirt", 76: "Eyebrows", 77: "Eyelashes", 78: "Animation", 79: "Emote", 88: "Face makeup", 89: "Lip makeup", 90: "Eye makeup", 92: "Skybox" };
const clip = (s, n) => (s.length > n ? s.slice(0, n - 1) + "…" : s);

/** "https://www.roblox.com/users/1/profile", ".../communities/123/...", "group 123" or "156" → a creator to watch. */
function parseCreator(text) {
  const t = String(text || "").trim();
  let m = t.match(/roblox\.com\/(?:[a-z-]+\/)?(?:groups|communities)\/(\d+)/i) || t.match(/^(?:group|community)\s*:?\s*(\d+)$/i);
  if (m) return { type: "Group", id: Number(m[1]) };
  m = t.match(/roblox\.com\/(?:[a-z-]+\/)?users\/(\d+)/i) || t.match(/^(?:user\s*:?\s*)?(\d+)$/i);
  if (m) return { type: "User", id: Number(m[1]) };
  if (/^[A-Za-z0-9_]{3,20}$/.test(t)) return { type: "User", name: t };
  return null;
}
const ckey = (c) => `${c.type}:${c.id}`;

function install(Backend) {
  const P = Backend.prototype;

  P._tr = function () {
    const t = (this.d.tracker = this.d.tracker || {});
    if (!Array.isArray(t.creators)) t.creators = [{ ...ROBLOX }];
    if (!t.seen || typeof t.seen !== "object") t.seen = {};
    if (!Array.isArray(t.items)) t.items = [];
    if (t.on === undefined) t.on = true;
    if (!EVERY.includes(t.every)) t.every = 60;
    if (t.ping === undefined) t.ping = true;
    return t;
  };
  P.trackerPublic = function () {
    const t = this._tr();
    return { on: t.on, every: t.every, everyChoices: EVERY, ping: t.ping, freeOnly: !!t.freeOnly, creators: t.creators.map((c) => ({ ...c, key: ckey(c), ready: !!t.seen[ckey(c)] })), items: t.items.slice(0, 60), lastCheck: t.lastCheck || 0, error: this._trErr || null, checking: !!this._trBusy, newCount: t.items.filter((i) => i.isNew && !i.seenByUser).length };
  };
  P.trackerStart = function () {
    clearInterval(this._trTimer); this._trTimer = null;
    const t = this._tr();
    if (!t.on) return;
    this._trTimer = setInterval(() => this.trackerCheck().catch(() => {}), t.every * 1000);
    setTimeout(() => this.trackerCheck().catch(() => {}), this._trFirst ?? 4000);
  };
  P.trackerSet = function (patch = {}) {
    const t = this._tr();
    if (patch.on !== undefined) t.on = !!patch.on;
    if (patch.ping !== undefined) t.ping = !!patch.ping;
    if (patch.freeOnly !== undefined) t.freeOnly = !!patch.freeOnly;
    if (patch.every !== undefined) { const e = Number(patch.every); if (!EVERY.includes(e)) throw new Error("Pick how often to check: " + EVERY.join(", ") + " seconds."); t.every = e; }
    this.save(); this.trackerStart();
    return this.trackerPublic();
  };
  P.trackerAddCreator = async function (text) {
    const c = parseCreator(text);
    if (!c) throw new Error("Paste a Roblox profile or community link, or a user id.");
    const t = this._tr();
    if (c.name && !c.id) { // a user name: look up the id
      const r = await this.fetch("https://users.roblox.com/v1/usernames/users", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ usernames: [c.name], excludeBannedUsers: true }) }).catch(() => null);
      const u = r && r.ok ? (await r.json()).data?.[0] : null;
      if (!u) throw new Error(`Couldn't find the Roblox user “${c.name}”.`);
      c.id = u.id; c.name = u.name;
    } else {
      const r = await this.fetch(c.type === "Group" ? `https://groups.roblox.com/v1/groups/${c.id}` : `https://users.roblox.com/v1/users/${c.id}`).catch(() => null);
      const j = r && r.ok ? await r.json() : null;
      if (!j) throw new Error(`Couldn't find that Roblox ${c.type === "Group" ? "community" : "user"}.`);
      c.name = j.name;
    }
    if (t.creators.some((x) => ckey(x) === ckey(c))) throw new Error(`${c.name} is already on the list.`);
    if (t.creators.length >= 15) throw new Error("Watch up to 15 creators at once.");
    t.creators.push({ type: c.type, id: c.id, name: c.name });
    this.save();
    this.trackerCheck().catch(() => {});
    return this.trackerPublic();
  };
  P.trackerRemoveCreator = function (key) {
    const t = this._tr();
    t.creators = t.creators.filter((c) => ckey(c) !== key);
    delete t.seen[key];
    t.items = t.items.filter((i) => i.creatorKey !== key);
    this.save();
    return this.trackerPublic();
  };
  P.trackerSeen = function () { for (const i of this._tr().items) i.seenByUser = true; this.save(); };
  P.trackerClear = function () { const t = this._tr(); t.items = t.items.filter((i) => !i.isNew); this.save(); };

  /** One look at the newest items of every creator. The first look only learns what's there already. */
  P.trackerCheck = async function () {
    if (this._trBusy) return this.trackerPublic();
    const t = this._tr();
    this._trBusy = true; this.changed();
    const found = [];
    try {
      this._trErr = null;
      for (const c of t.creators) {
        const key = ckey(c);
        const url = `https://catalog.roblox.com/v1/search/items/details?Category=1&CreatorType=${c.type}&CreatorTargetId=${c.id}&SortType=3&Limit=30`;
        const r = await this.fetch(url, { headers: { Accept: "application/json" } }).catch(() => null);
        if (!r || !r.ok) { this._trErr = r?.status === 429 ? "Roblox says: too many checks — VYRON tries again next time." : `Couldn't reach the Roblox catalog${r ? ` (${r.status})` : ""}.`; continue; }
        const list = ((await r.json()).data || []).filter((x) => x && x.id);
        const first = !t.seen[key], seen = new Set(t.seen[key] || []);
        for (const x of list) {
          const id = `${x.itemType}:${x.id}`;
          if (seen.has(id)) { const old = t.items.find((i) => i.key === id); if (old) Object.assign(old, this._trItem(x, c, old)); continue; }
          seen.add(id);
          const item = this._trItem(x, c, { isNew: !first, foundAt: now() });
          t.items = t.items.filter((i) => i.key !== id);
          t.items.push(item);
          if (!first) found.push(item);
        }
        t.seen[key] = [...seen].slice(-600);
      }
      t.items.sort((a, b) => (!!b.isNew - !!a.isNew) || (a.isNew ? (b.foundAt || 0) - (a.foundAt || 0) : 0) || (b.created || "").localeCompare(a.created || ""));
      t.items = t.items.slice(0, 120);
      t.lastCheck = now();
      await this._trThumbs(t.items.filter((i) => !i.thumb).slice(0, 30));
      for (const it of found) {
        if (t.freeOnly && it.price !== 0) continue;
        this.log(`New Roblox item from ${it.creatorName}: ${it.name} (${it.priceText})`, "ok", "Tracker");
        if (t.ping) this.emit("alert", { kind: "drop", page: "tracker", title: `New item: ${it.name}`, body: [it.creatorName, it.priceText, it.limited, it.offSale ? "goes off sale " + new Date(it.offSale).toLocaleString() : ""].filter(Boolean).join(" · ") + " — open VYRON to get it.", at: now() });
      }
      this.store.save();
    } finally { this._trBusy = false; this.changed(); }
    return { ...this.trackerPublic(), found: found.length };
  };
  P._trItem = function (x, c, base = {}) {
    const free = x.price === 0 || x.priceStatus === "Free";
    const lim = (x.itemRestrictions || []).find((r) => /Limited|Collectible/i.test(r));
    const left = x.unitsAvailableForConsumption, total = x.totalQuantity;
    return {
      ...base, key: `${x.itemType}:${x.id}`, id: x.id, itemType: x.itemType, name: clip(String(x.name || "Item"), 80),
      kind: x.itemType === "Bundle" ? "Bundle" : ASSET_KIND[x.assetType] || "Item",
      price: free ? 0 : typeof x.price === "number" ? x.price : null,
      priceText: free ? "FREE" : typeof x.price === "number" ? `${x.price.toLocaleString("en-US")} Robux` : x.priceStatus || "Off sale",
      limited: lim ? (total ? (left === 0 ? `Limited · sold out (${total})` : `Limited · ${left ?? "?"} of ${total} left`) : "Limited") : "",
      offSale: x.offSaleDeadline ? Date.parse(x.offSaleDeadline) || null : null,
      created: x.itemCreatedUtc || "", creatorName: c.name, creatorKey: ckey(c),
      url: `https://www.roblox.com/${x.itemType === "Bundle" ? "bundles" : "catalog"}/${x.id}`,
    };
  };
  P._trThumbs = async function (items) {
    for (const [type, path, param] of [["Asset", "assets", "assetIds"], ["Bundle", "bundles/thumbnails", "bundleIds"]]) {
      const ids = items.filter((i) => i.itemType === type).map((i) => i.id);
      if (!ids.length) continue;
      const r = await this.fetch(`https://thumbnails.roblox.com/v1/${path}?${param}=${ids.join(",")}&size=150x150&format=Png&isCircular=false`).catch(() => null);
      const data = r && r.ok ? (await r.json()).data || [] : [];
      for (const d of data) { const it = items.find((i) => i.itemType === type && i.id === d.targetId); if (it && d.state === "Completed" && /^https:\/\/[a-z0-9.-]+\.rbxcdn\.com\//.test(d.imageUrl || "")) it.thumb = d.imageUrl; }
    }
  };

  /* ---------------- Timers ---------------- */
  P._timers = function () { return (this.d.timers = Array.isArray(this.d.timers) ? this.d.timers : []); };
  P.timersPublic = function () { return this._timers().slice().sort((a, b) => (a.fired - b.fired) || (a.paused ? 1 : 0) - (b.paused ? 1 : 0) || (a.ends - b.ends)); };
  /** A countdown: minutes from now, or a moment (at). url: something to open when it rings (e.g. an item). */
  P.timerAdd = function (o = {}) {
    const name = clip(String(o.name || "").trim() || "Timer", 60);
    let ends;
    if (o.at) { ends = typeof o.at === "number" ? o.at : Date.parse(o.at); if (!ends || ends <= now()) throw new Error("Pick a time in the future."); }
    else { const m = Number(o.minutes); if (!(m > 0) || m > 60 * 24 * 60) throw new Error("Set how many minutes (up to 60 days)."); ends = now() + Math.round(m * 60000); }
    const list = this._timers();
    if (list.length >= 50) throw new Error("Up to 50 timers. Remove some first.");
    const t = { id: uid("tmr"), name, ends, length: ends - now(), fired: false, url: /^https:\/\/www\.roblox\.com\//.test(o.url || "") ? o.url : null, at: now() };
    list.push(t);
    this.save(); this._timerTick();
    return t;
  };
  P.timerRemove = function (id) { this.d.timers = this._timers().filter((t) => t.id !== id); this.save(); };
  P.timerRestart = function (id) { const t = this._timers().find((x) => x.id === id); if (!t) throw new Error("That timer is gone."); t.ends = now() + t.length; t.fired = false; t.paused = null; this.save(); this._timerTick(); };
  P.timerPause = function (id) {
    const t = this._timers().find((x) => x.id === id); if (!t || t.fired) return;
    if (t.paused) { t.ends = now() + t.paused; t.paused = null; } else t.paused = Math.max(0, t.ends - now());
    this.save(); this._timerTick();
  };
  P.timerClearDone = function () { this.d.timers = this._timers().filter((t) => !t.fired); this.save(); };
  /** Rings what's due and sleeps until the next one (no ticking every second). */
  P._timerTick = function () {
    clearTimeout(this._tmrT); this._tmrT = null;
    let next = Infinity, rang = false;
    for (const t of this._timers()) {
      if (t.fired || t.paused) continue;
      if (t.ends <= now() + 250) {
        t.fired = true; rang = true;
        this.log(`Timer done: ${t.name}`, "ok", "Timers");
        this.emit("alert", { kind: "timer", page: "timers", title: `⏰ ${t.name}`, body: t.url ? "Time's up — open VYRON to get to the item." : "Time's up!", at: now() });
      } else next = Math.min(next, t.ends);
    }
    if (rang) this.save();
    if (next < Infinity) this._tmrT = setTimeout(() => this._timerTick(), Math.min(next - now(), 2 ** 31 - 1));
  };
  P.toolsStop = function () { clearInterval(this._trTimer); this._trTimer = null; clearTimeout(this._tmrT); this._tmrT = null; };
}

module.exports = { install, parseCreator, EVERY };
