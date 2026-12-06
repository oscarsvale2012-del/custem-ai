/* VYRON renderer. A companion app for Claude. All data comes from the
   backend (Electron main process, or src/devserver.js in a browser). */
"use strict";

/* ---------------- bridge ---------------- */
const B = window.forgeBridge || (() => {
  const ls = [];
  const es = new EventSource("/events");
  es.onmessage = (e) => { const m = JSON.parse(e.data); ls.forEach((f) => f(m.type, m.payload)); };
  return {
    call: async (method, ...args) => {
      const r = await fetch("/api/" + method, { method: "POST", body: JSON.stringify(args) });
      const j = await r.json();
      if (!j.ok) throw new Error(j.error);
      return j.value;
    },
    host: async (cmd) => (cmd === "isDesktop" ? false : null),
    on: (f) => ls.push(f),
  };
})();

/* ---------------- helpers ---------------- */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fmtN = (n) => (n >= 1e6 ? (n / 1e6).toFixed(n >= 1e7 ? 0 : 1) + "M" : n >= 1e3 ? Math.round(n / 1e3) + "k" : String(Math.round(n || 0)));
const time = (t) => (t ? new Date(t).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "");
const ago = (t) => {
  if (!t) return "never";
  const s = Math.round((Date.now() - t) / 1000);
  if (s < 45) return "just now";
  if (s < 3600) return Math.round(s / 60) + " min ago";
  if (s < 86400) return Math.round(s / 3600) + " h ago";
  return new Date(t).toLocaleDateString();
};
const initials = (n) => String(n || "?").replace(/[^\p{L}\p{N} ]/gu, "").trim().split(/\s+/).slice(0, 2).map((w) => w[0]).join("").toUpperCase() || "?";

const ICON = {
  lock: '<rect x="4.5" y="10.5" width="15" height="10" rx="2.5"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/>',
  dashboard: '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/><rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>',
  workspace: '<path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z"/>',
  agents: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><circle cx="17.5" cy="9" r="2.5"/><path d="M16 14.2a5 5 0 0 1 6 4.8"/>',
  mcp: '<path d="M9 7V3M15 7V3M7 7h10v4a5 5 0 0 1-10 0z"/><path d="M12 16v5"/>',
  roblox: '<path d="m6.5 3 14.5 3.9-3.9 14.6L2.5 17.6z"/><path d="m10.6 9.4 3.9 1-1 3.9-3.9-1z"/>',
  projects: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  prompts: '<path d="M4 4h12a4 4 0 0 1 4 4v12H8a4 4 0 0 1-4-4z"/><path d="M8 9h8M8 13h6"/>',
  tasks: '<path d="M9 6h11M9 12h11M9 18h11"/><path d="m3 6 1.5 1.5L7 5M3 12l1.5 1.5L7 11M3 18l1.5 1.5L7 17"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
  bell: '<path d="M6 8a6 6 0 1 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.9 1.9 0 0 0 3.4 0"/>',
  plus: '<path d="M12 5v14M5 12h14"/>', refresh: '<path d="M21 12a9 9 0 1 1-2.6-6.4L21 8"/><path d="M21 3v5h-5"/>',
  send: '<path d="m22 2-7 20-4-9-9-4z"/><path d="M22 2 11 13"/>', sparkle: '<path d="M12 3l1.9 5.6L19.5 10.5 13.9 12.4 12 18l-1.9-5.6L4.5 10.5l5.6-1.9z"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>', star: '<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3l-5.6 2.9 1.1-6.2L3 9.6l6.2-.9z"/>',
  copy: '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h10"/>', trash: '<path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/>',
  edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"/>', folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  undo: '<path d="M9 14 4 9l5-5"/><path d="M4 9h11a5 5 0 0 1 0 10h-4"/>', x: '<path d="M6 6l12 12M18 6 6 18"/>', play: '<path d="m6 4 14 8-14 8z"/>',
  bolt: '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>', pause: '<rect x="6" y="4.5" width="4" height="15" rx="1.2"/><rect x="14" y="4.5" width="4" height="15" rx="1.2"/>', estop: '<path d="M8.2 2.5h7.6l5.7 5.7v7.6l-5.7 5.7H8.2l-5.7-5.7V8.2z"/><path d="M9 9h6v6H9z" fill="currentColor"/>',
  revenue: '<path d="M12 2.5 20.2 7.2v9.6L12 21.5l-8.2-4.7V7.2z"/><path d="M12 7.5 16.1 9.8v4.4L12 16.5l-4.1-2.3V9.8z"/>',
  team: '<path d="M12 2.5 4.5 5.5v6c0 4.6 3.2 8.4 7.5 10 4.3-1.6 7.5-5.4 7.5-10v-6z"/><path d="m8.8 12 2.2 2.2 4.4-4.6"/>',
  connect: '<path d="M7 7h10M7 12h10M7 17h6"/><circle cx="4" cy="7" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="17" r="1"/><path d="m16 15 2 2 4-4"/>',
  chip: '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
  download: '<path d="M12 3v12M7 10l5 5 5-5M5 21h14"/>',
  image: '<rect x="3" y="4" width="18" height="16" rx="2.5"/><circle cx="9" cy="10" r="2"/><path d="m21 16-5-5-9 9"/>',
  mail: '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="m4 7 8 6 8-6"/>',
  key: '<circle cx="8" cy="15" r="4"/><path d="m10.8 12.2 9.2-9.2M17 6l3 3M14.5 8.5l2 2"/>', link: '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
};
ICON.crown = '<path d="M3 8l4.5 4L12 5l4.5 7L21 8l-2 11H5z"/><path d="M5 19h14"/>';
ICON.cube = '<path d="M12 2.5 20.5 7v10L12 21.5 3.5 17V7z"/><path d="M3.5 7 12 11.5 20.5 7M12 11.5v10"/>';
ICON.code = '<path d="m8 8-4 4 4 4M16 8l4 4-4 4M13.5 5l-3 14"/>';
ICON.layout = '<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M3 9h18M9 9v11"/>';
ICON.chev = '<path d="m9 6 6 6-6 6"/>';
ICON.bug = '<rect x="7.5" y="7" width="9" height="12" rx="4.5"/><path d="M12 7v12M9 4.5l1.5 2.5M15 4.5 13.5 7M7.5 11H4M7.5 15.5l-3 1.5M16.5 11H20M16.5 15.5l3 1.5"/>';
ICON.music = '<path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/>';
ICON.run = '<circle cx="14.5" cy="4.5" r="2"/><path d="M7 21l3.5-5.5 3 2.5v3M6 11.5l3-3h4.5l2.5 3.5 3 1M10.5 15.5 12 9"/>';
ICON.panel = '<rect x="3" y="4" width="18" height="16" rx="2.5"/><path d="M9 4v16"/>';
ICON.coin = '<circle cx="12" cy="12" r="8.5"/><path d="M14.8 9.2c-.5-.9-1.6-1.4-2.8-1.4-1.6 0-2.8.8-2.8 2s1.2 1.7 2.8 2 2.8.8 2.8 2-1.2 2-2.8 2c-1.3 0-2.4-.6-2.9-1.5M12 6.3v1.5M12 16.2v1.5"/>';
const ic = (n, cls = "") => `<svg class="${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICON[n] || ""}</svg>`;
ICON.claude = '<path d="M12 2.5v4M12 17.5v4M2.5 12h4M17.5 12h4M5.3 5.3l2.8 2.8M15.9 15.9l2.8 2.8M5.3 18.7l2.8-2.8M15.9 8.1l2.8-2.8"/>';
ICON.ideas = '<path d="M9 18h6M10 21h4"/><path d="M12 3a6 6 0 0 0-3.6 10.8c.6.5 1 1.2 1 2V16h5.2v-.2c0-.8.4-1.5 1-2A6 6 0 0 0 12 3z"/>';
ICON.stop = '<rect x="6" y="6" width="12" height="12" rx="2"/>';
ICON.check = '<path d="m5 12 5 5 9-10"/>';
ICON.home = '<path d="M3 11.5 12 4l9 7.5"/><path d="M5.5 9.5V20h13V9.5"/><path d="M10 20v-5.5h4V20"/>';
ICON.tracker = '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.2"/><path d="M12 12 18.5 5.5"/>';
ICON.stream = '<rect x="2.5" y="4" width="19" height="13" rx="2.5"/><path d="M8 21h8M12 17v4"/><circle cx="12" cy="10.5" r="1.6"/><path d="M8.8 7.4a4.5 4.5 0 0 0 0 6.2M15.2 7.4a4.5 4.5 0 0 1 0 6.2"/>';
ICON.timers = '<circle cx="12" cy="13.5" r="7.5"/><path d="M12 9.5v4.2l2.6 1.6M9.5 2.5h5M19 6l1.5-1.5"/>';
ICON.motioncam = '<rect x="2.5" y="6.5" width="13" height="11" rx="2.5"/><path d="m15.5 10.5 5-3v9l-5-3"/><path d="M5.5 9.5h2.5M5.5 9.5V12"/><path d="M12.5 14.5H10M12.5 14.5V12"/>';
ICON.gamemaker = '<rect x="2.5" y="7" width="19" height="11" rx="5.5"/><path d="M7.5 10.5v4M5.5 12.5h4"/><circle cx="15.5" cy="11.5" r="1"/><circle cx="17.8" cy="13.8" r="1"/>';

const PAGES = [["home", "Home"], ["dashboard", "Dashboard"], ["claude", "Claude"], ["ideas", "Game Ideas"], ["projects", "Projects & Studio"], ["blender", "Blender & Builds"], ["revenue", "Revenue"], ["tracker", "Roblox Tracker"], ["timers", "Timers"], ["stream", "Stream"], ["motioncam", "Motion Cam"], ["settings", "Settings"]];
/** The sidebar: Home, the Game Maker (everything for building games), the tools, Settings. */
const NAV_GROUPS = [[null, ["home"]], ["VYRON Game Maker", ["dashboard", "claude", "ideas", "projects", "blender", "revenue"]], ["Tools", ["tracker", "timers", "stream", "motioncam"]], [null, ["settings"]]];
const SUB = {
  home: "Everything in VYRON", tracker: "Get pinged the moment Roblox drops a new item", timers: "Countdowns that ping you when they end", stream: "Share your screen live with your other devices", motioncam: "Your webcam sees motion, people and about how far away they are",
  dashboard: "Your game studio at a glance", claude: "Talk to Claude — it controls VYRON and Roblox Studio for you", ideas: "Pick ideas and let Claude build them",
  projects: "Your Roblox games and the Studio connection", blender: "See what the team made and approve it before it goes in the game", revenue: "Robux, pending earnings and DevEx value in kroner", settings: "Claude access, appearance and account",
};

/* ---------------- state ---------------- */
let S = null;
let desktop = false;
let IDEAS = [];
const ui = { route: lsGet("route") || "home", ideaCat: "All", ideaQ: "", ideaTab: "library", drawer: null, tasksHidden: lsGet("tasksHidden") === "1" };
/** Hide the left sidebar (all the tabs) for a bigger chat — button top left or Ctrl+B. */
function setNavHidden(on) { document.body.classList.toggle("nav-hidden", !!on); lsSet("navHidden", on ? "1" : ""); }
setNavHidden(lsGet("navHidden") === "1");
if (!PAGES.some((p) => p[0] === ui.route)) ui.route = "home";
function lsGet(k) { try { return localStorage.getItem("vy." + k); } catch { return null; } }
function lsSet(k, v) { try { localStorage.setItem("vy." + k, v); } catch { /* ignore */ } }
const activeProject = () => S.projects.find((p) => p.id === S.activeProjectId) || null;
const picked = () => new Set(S.ideas.picked);
const allIdeas = () => [...IDEAS, ...S.ideas.custom];

async function call(method, ...args) {
  try { return await B.call(method, ...args); }
  catch (e) { toast(e.message, "error"); throw e; }
}
function toast(msg, kind = "") {
  const t = document.createElement("div");
  t.className = "toast " + kind;
  t.innerHTML = `<span class="dot ${kind === "error" ? "error" : "connected"}"></span><span>${esc(msg)}</span>`;
  $("#toasts").appendChild(t);
  setTimeout(() => { t.style.transition = "opacity .3s"; t.style.opacity = 0; setTimeout(() => t.remove(), 300); }, kind === "error" ? 6000 : kind === "note" ? 9000 : 3000);
}

/* ---------------- render loop (keeps inputs, focus and scroll) ---------------- */
let rq = false;
function render() { if (!rq) { rq = true; requestAnimationFrame(() => { rq = false; draw(); }); } }
function preserve(root) {
  const keep = {};
  $$("[id]", root).forEach((el) => {
    const k = { scroll: el.scrollTop };
    if ("value" in el && (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.tagName === "SELECT")) {
      k.value = el.value; k.focus = document.activeElement === el;
      try { k.ss = el.selectionStart; k.se = el.selectionEnd; } catch { /* select */ }
    }
    keep[el.id] = k;
  });
  return keep;
}
function restore(root, keep) {
  for (const [id, k] of Object.entries(keep)) {
    const el = root.querySelector("#" + CSS.escape(id));
    if (!el) continue;
    if (k.value !== undefined && el.dataset.fresh === undefined) el.value = k.value;
    if (k.scroll && !el.dataset.stick) el.scrollTop = k.scroll;
    if (k.focus) { el.focus(); try { el.setSelectionRange(k.ss, k.se); } catch { /* ignore */ } }
  }
}

/**
 * Update `root` to `html` by changing only what's different, instead of replacing everything.
 * Keeps the elements that are already there, so: the box you're typing in keeps its text, cursor and focus,
 * images aren't reloaded (no logo flicker), entrance animations don't replay, and scroll positions stay.
 */
const _lastHtml = new WeakMap();
const setText = (el, s) => { if (el && el.textContent !== s) el.textContent = s; };
function morph(root, html) {
  // Always compared with what's really on screen (a button may have changed itself to "Connecting…").
  _lastHtml.set(root, html);
  const next = document.createElement(root.tagName === "TBODY" ? "tbody" : "div");
  next.innerHTML = html;
  morphChildren(root, next);
  return true;
}
const morphKey = (n) => (n.nodeType === 1 ? n.id || n.getAttribute("data-key") || "" : "");
const sameKind = (a, b) => a.nodeType === b.nodeType && a.nodeName === b.nodeName && morphKey(a) === morphKey(b);
const laterKey = (t, f) => { for (; t; t = t.nextSibling) if (sameKind(f, t)) return true; return false; };
function morphChildren(from, to) {
  let f = from.firstChild, t = to.firstChild;
  while (t) {
    const nextT = t.nextSibling;
    if (f && !sameKind(f, t) && morphKey(t)) { // an element with an id further on (list order changed): bring it here
      let m = f.nextSibling; while (m && !sameKind(m, t)) m = m.nextSibling;
      if (m) {
        while (f !== m && !morphKey(f)) { const nf = f.nextSibling; from.removeChild(f); f = nf; } // something above it went away: drop that, don't move it
        if (f !== m) { from.insertBefore(m, f); f = m; }
      }
    }
    if (!f) from.appendChild(t);
    else if (sameKind(f, t)) { morphNode(f, t); f = f.nextSibling; }
    else if (morphKey(f) && laterKey(nextT, f)) from.insertBefore(t, f); // something new above an element with an id: add it, keep that element (e.g. the live video)
    else { const nf = f.nextSibling; from.replaceChild(t, f); f = nf; }
    t = nextT;
  }
  while (f) { const nf = f.nextSibling; from.removeChild(f); f = nf; }
}
function morphNode(f, t) {
  if (f.nodeType !== 1) { if (f.nodeValue !== t.nodeValue) f.nodeValue = t.nodeValue; return; }
  for (const a of [...f.attributes]) if (!t.hasAttribute(a.name)) f.removeAttribute(a.name);
  for (const a of t.attributes) if (f.getAttribute(a.name) !== a.value) f.setAttribute(a.name, a.value);
  const tag = f.tagName, typing = document.activeElement === f;
  if (tag === "TEXTAREA") { if (!typing && "fresh" in t.dataset && f.value !== t.value) f.value = t.value; return; } // its text is what you typed
  if (tag === "INPUT") {
    if (!typing && "fresh" in t.dataset && f.value !== t.value) f.value = t.value;
    if (f.type === "checkbox" || f.type === "radio") f.checked = t.checked;
    return;
  }
  morphChildren(f, t);
  if (tag === "SELECT" && !typing) { const sel = t.querySelector("option[selected]"); if (sel && f.value !== sel.value) f.value = sel.value; }
}

let lastRoute = null;
let lastOverlay = "";
function draw() {
  if (!S) return;
  if (S.locked) { document.body.classList.add("locked"); drawLock(); return; }
  if (document.body.classList.contains("locked")) { document.body.classList.remove("locked"); $("#lockRoot").innerHTML = ""; _lastHtml.delete($("#lockRoot")); lastRoute = null; }
  applyTheme(themeById(S.settings.themeId || (S.settings.theme === "light" ? "vyron-light" : "vyron-dark")));
  window.__fxOff = !!S.settings.reduceEffects;
  document.body.classList.toggle("noanim", S.settings.animations === false);
  document.body.classList.toggle("reduce", !!S.settings.reduceEffects);
  drawNav();
  if (typeof drawSetup === "function") drawSetup();
  if (typeof maybeBlenderStart === "function") maybeBlenderStart();
  const page = $("#page");
  const th0 = $("#thread");
  const sticky = th0 ? th0.scrollHeight - th0.scrollTop - th0.clientHeight < 80 : true;
  const html = (VIEWS[ui.route] || VIEWS.dashboard)();
  if (lastRoute !== ui.route) {
    // a new page: build it fresh with its entrance animation
    page.classList.remove("settled"); page.innerHTML = html; _lastHtml.set(page, html);
    page.classList.remove("page-in"); void page.offsetWidth; page.classList.add("page-in"); page.scrollTop = 0; lastRoute = ui.route;
  } else {
    // same page: only change what changed — typing, focus, images and scroll stay exactly where they are
    page.classList.add("settled");
    morph(page, html);
  }
  const th = $("#thread"); if (th && sticky && th.scrollHeight - th.scrollTop - th.clientHeight > 2) th.scrollTop = th.scrollHeight;
  setText($("#title"), PAGES.find((p) => p[0] === ui.route)?.[1] || "");
  setText($("#subtitle"), SUB[ui.route] || "");
  const C = S.claude;
  morph($("#topActions"), C.busy ? `<button class="btn sm" data-go="claude"><span class="spinner"></span>${C.running} Claude task${C.running === 1 ? "" : "s"} working${C.queued ? ` · ${C.queued} waiting` : ""}</button>${ui.route === "claude" ? "" : estopBtn()}` : S.paused ? `<button class="btn sm" data-go="claude">${ic("pause")}Paused — add detail</button>` : "");
  const ov = pcOverlay() + ctlOverlay(); if (ov !== lastOverlay) { $("#drawerRoot").innerHTML = ov; lastOverlay = ov; }
  // The installed app glows the whole screen (separate windows); the browser version glows inside the page.
  document.body.classList.toggle("vy-glow", !desktop && !!S.pc?.glow);
  const doing = !!(S.pc?.doIt || S.pc?.doItTask), shown = $("#modalRoot .bl-doit");
  if (shown && doing !== shown.classList.contains("working")) blenderConnectModal();
  // (spinners are no longer rebuilt on every update, so they keep spinning smoothly by themselves)
  streamAfterDraw();
  motionAfterDraw();
}

function drawNav() {
  const counts = { blender: (S.reviews || []).filter((r) => r.status === "pending").length, ideas: S.ideas.picked.length, claude: S.claude.running + S.claude.queued, tracker: S.tracker?.newCount || 0, timers: (S.timers || []).filter((t) => !t.fired && !t.paused).length, stream: LV ? LV.liveList().length : 0 };
  const label = (k) => PAGES.find((p) => p[0] === k)[1];
  morph($("#nav"), NAV_GROUPS.map(([head, keys]) => `${head ? `<div class="nav-sec">${esc(head)}</div>` : ""}${keys.map((k) => `<div class="nav ${ui.route === k ? "on" : ""}" data-go="${k}">${ic(k === "projects" ? "roblox" : k === "blender" ? "cube" : k)}${label(k)}${counts[k] ? `<span class="count">${counts[k]}</span>` : ""}</div>`).join("")}`).join(""));
  const p = activeProject();
  const C = S.claude;
  morph($("#sideFoot"), `
    ${p ? `<div class="mini-proj" data-go="projects">${gameIcon(p, "sm")}<div class="grow"><div class="ell" style="font-weight:600;font-size:13px">${esc(p.game?.name || p.name)}</div><div class="faint" style="font-size:11.5px"><span class="dot ${p.studioConnected ? "connected" : "unknown"}" style="display:inline-block;width:6px;height:6px;margin-right:5px"></span>${p.studioConnected ? "Open in Studio" : "Studio not linked"}</div></div></div>`
      : `<div class="mini-proj" data-go="projects"><div class="gicon sm"><div class="fallback">+</div></div><div class="faint" style="font-size:12.5px">Add a project</div></div>`}
    ${usageMeter()}
    <div class="conns">${connections().map(([dot, text, go, tip]) => `<div class="conn" data-go="${go}" title="${esc(tip)}"><span class="dot ${dot}"></span><span class="ell">${esc(text)}</span></div>`).join("")}</div>
    ${S.auth?.user ? `<div class="row acct" data-go="settings" title="${esc(S.auth.user.email)}"><div class="av" style="margin:0;width:24px;height:24px;font-size:10px">${esc(initials(S.auth.user.email))}</div><span class="ell grow" style="font-size:12px">${esc(S.auth.user.email)}</span></div>` : ""}`);
}
/** Claude plan usage left (5-hour window, plus the weekly limit), as a circle or a bar. */
function usageMeter() {
  const st = S.settings.usageStyle || "circle";
  if (st === "off") return "";
  const U = S.claude.usage, w = U?.fiveHour || U?.main, wk = U?.week;
  const left = w ? 100 - w.used : null;
  const col = left === null ? "var(--text-3)" : left <= 10 ? "var(--bad)" : left <= 30 ? "var(--warn)" : "var(--ok)";
  const resets = w?.resetsAt ? new Date(w.resetsAt).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : null;
  const sub = left === null ? "Shows after Claude's next reply" : (resets ? "Resets " + resets : "5-hour window") + (wk ? ` · week ${100 - wk.used}% left` : "");
  const tip = left === null ? "Claude tells VYRON how much usage is left while it works." : `${left}% of your 5-hour Claude usage is left${resets ? ", resets at " + resets : ""}${wk ? `. Weekly: ${100 - wk.used}% left` : ""}${U.status === "rejected" ? ". Limit reached." : ""}`;
  if (st === "bar") return `<div class="usage bar-style" title="${esc(tip)}" data-go="settings"><div class="row"><span class="grow">Usage left</span><b style="color:${col}">${left === null ? "—" : left + "%"}</b></div>
    <div class="ubar"><i style="width:${left ?? 0}%;background:${col}"></i></div><div class="faint ell" style="font-size:11px">${esc(sub)}</div></div>`;
  const r = 17, c = 2 * Math.PI * r, off = c * (1 - (left ?? 0) / 100);
  return `<div class="usage" title="${esc(tip)}" data-go="settings"><svg viewBox="0 0 44 44" class="uring"><circle cx="22" cy="22" r="${r}" class="track"/><circle cx="22" cy="22" r="${r}" class="val" style="stroke:${col};stroke-dasharray:${c.toFixed(1)};stroke-dashoffset:${off.toFixed(1)}"/><text x="22" y="26" text-anchor="middle">${left === null ? "—" : left}</text></svg>
    <div style="min-width:0"><b style="font-size:12.5px">Usage left${left === null ? "" : ` <span style="color:${col}">${left}%</span>`}</b><div class="faint ell" style="font-size:11px">${esc(sub)}</div></div></div>`;
}

/** Sidebar status lines: [dot class, text, page, tooltip]. One line per open Studio / Blender window. */
const base = (p) => String(p || "").split(/[\\/]/).pop();
function connections() {
  const st = S.studio || {}, b = S.blender || {}, X = S.control, W = S.windows || { studio: [], blender: [] };
  const L = [[claudeDot(), claudeLine() + (modelNow() ? " · " + modelNow() : ""), "claude", "Claude Code on this PC"]];
  // Roblox Studio: every window the AI connection sees, plus open windows it can't see
  const seen = st.status === "connected" ? S.studios : [];
  for (const w of seen) L.push(["connected", "Studio — " + (w.name || "place"), "projects", `Roblox Studio connected${w.placeId ? " · Place " + w.placeId : ""}`]);
  const unseen = W.studio.filter((w) => !seen.some((s) => s.name && w.title.includes(s.name)));
  for (const w of unseen.slice(0, Math.max(0, W.studio.length - seen.length))) L.push(["unknown", "Studio — " + (w.title.replace(/ - Roblox Studio$/, "") || "window") + " (AI off)", "projects", "Open in Studio, but its AI / MCP connection is off"]);
  if (!seen.length && !W.studio.length) L.push([st.status === "connected" ? "unknown" : "error", "Roblox Studio not open", "projects", S.studioError || "Open your place in Roblox Studio"]);
  // Blender: every Blender window; the one with the MCP add-on is connected
  const bw = W.blender;
  if (bw.length) bw.forEach((w, i) => {
    const file = (w.title.match(/\[(.+?)\]/) || [])[1] || w.title.replace(/ - Blender.*$/, "");
    const on = b.open && (bw.length === 1 || (b.file && w.title.includes(base(b.file))) || (!b.file && i === 0));
    L.push([on ? "connected" : "unknown", "Blender — " + (base(file) || "untitled") + (on ? "" : " (add-on off)"), "projects", on ? "Claude can use this Blender" : "Open, but its MCP add-on isn't connected"]);
  });
  else L.push([b.open ? "connected" : b.found ? "unknown" : "error", b.open ? "Blender connected" : b.found ? "Blender not open" : "Blender not installed", "projects", b.error || "Open Blender with its MCP add-on on"]);
  // Claude apps that use VYRON
  const fresh = (k) => (X?.clients || []).find((c) => c.kind === k && Date.now() - c.last < 3 * 60 * 1000);
  const d = fresh("desktop"), c = fresh("code");
  if (X) {
    L.push([d ? "connected" : X.desktop?.connected ? "unknown" : "error", d ? "Claude desktop connected" : X.desktop?.connected ? "Claude desktop: set up, not active" : "Claude desktop not connected", "settings",
      d ? "Used VYRON " + ago(d.last) : X.desktop?.connected ? "Open Claude desktop (quit and reopen after connecting)" : "Settings → Connect Claude desktop"]);
    L.push([c ? "connected" : "unknown", c ? "Claude Code / web connected" : "Claude Code / web: not active", "settings", c ? (c.app || "Claude Code") + " · " + ago(c.last) : "Claude Code (like the Code tab) can connect to VYRON's connector"]);
    L.push([X.running ? "connected" : X.enabled ? "error" : "unknown", X.running ? "VYRON connector on" : X.enabled ? "VYRON connector error" : "VYRON connector off", "settings", X.running ? X.url : X.error || "Turn it on in Settings"]);
  }
  return L;
}
const claudeDot = () => (!S.claude.found ? "error" : S.claude.busy ? "working" : S.claude.auth?.loggedIn ? "connected" : "unknown");
/** Which model Claude is running (as Claude Code reports it), and a note if a different one is picked for the next message. */
const modelNow = () => S.claude.modelName || null;
const modelPending = () => { const want = S.settings.claudeModel; const now = (S.claude.modelName || "").toLowerCase(); return want && now && !now.startsWith(want.toLowerCase()) ? want[0].toUpperCase() + want.slice(1) : null; };
const modelChip = () => modelNow() ? `<span class="chip model" title="${esc(S.claude.model)}">${ic("sparkle")}${esc(modelNow())}${modelPending() ? ` → ${esc(modelPending())} next` : ""}</span>` : `<span class="chip" title="Shown after Claude answers once">${ic("sparkle")}${S.settings.claudeModel ? esc(S.settings.claudeModel[0].toUpperCase() + S.settings.claudeModel.slice(1)) : "Model: after first reply"}</span>`;
const claudeLine = () => (!S.claude.found ? "Claude Code not installed" : S.claude.busy ? `${S.claude.running} task${S.claude.running === 1 ? "" : "s"} working` : S.claude.auth?.loggedIn ? "Claude ready" : S.claude.auth ? "Sign in to Claude" : "Checking Claude…");

/* ---------------- sounds ---------------- */
function soundFor(ev) { return (S.settings.soundMap || {})[ev] || SOUND_EVENTS.find((e) => e[0] === ev)?.[2]; }
function ding(ev) { if (S?.settings && S.settings.sounds !== false) playSound(soundFor(ev), S.settings.volume ?? 0.7); }

/* interface sounds: click / hover / pick (Settings → Interface sounds) */
let uiLast = 0, uiHoverEl = null;
function uiSound(kind, step = 0) {
  const st = S?.settings;
  if (!st || st.uiSounds === false || (kind === "hover" && st.uiHover !== true)) return;
  const now = performance.now();
  if (kind === "hover" && now - uiLast < 45) return;
  uiLast = now;
  playSound(`ui-${st.uiPack || "soft"}-${kind}`, (st.volume ?? 0.7) * 0.5, 2 ** (step / 12));
}
const UI_HOVER = ".btn,.nav,.pick,.theme-card,.idea,.radio-card,.toggle,.seg button,.stat.click,.mini-proj,.task-pick";
document.addEventListener("pointerover", (e) => {
  const el = e.target.closest?.(UI_HOVER);
  if (el && el !== uiHoverEl && !el.disabled) uiSound("hover");
  uiHoverEl = el || null;
});
document.addEventListener("click", (e) => {
  const el = e.target.closest?.("[data-go],[data-act],[data-host],button,.seg button,select,input[type=checkbox]");
  if (!el || el.disabled) return;
  // Only tabs and choices make a sound. Each tab is a slightly different note.
  if (el.matches(".nav[data-go]")) return uiSound("nav", [0, 2, 4, 5, 7, 9][PAGES.findIndex((p) => p[0] === el.dataset.go)] || 0);
  const act = el.dataset.act || "";
  if (/^(setting|setTheme|randomTheme|toggleIdea|ideaTab|ideaCat|pickTask|revTf|teamRole|revAuto|revApprove)$/.test(act) || el.matches(".toggle,.radio-card")) return uiSound("pick");
}, true);
document.addEventListener("change", (e) => { if (e.target.matches?.("select")) uiSound("pick"); }, true);

/* ---------------- PC control overlay ---------------- */
const PC_ICON = { screenshot: "image", click: "bolt", move: "bolt", scroll: "bolt", type: "edit", key: "key" };
function pcOverlay() {
  const P = S.pc;
  if (!P) return "";
  const using = P.activeAt && Date.now() - P.activeAt < 8000;
  const bar = using || P.allowedUntil ? `<div class="pc-bar"><span class="dot working"></span><b>${using ? "Claude is using your PC" : "PC control allowed"}</b>${P.allowedUntil ? `<span class="faint">without asking until ${time(P.allowedUntil)}</span>` : ""}<button class="btn sm danger" data-act="pcRevoke">${ic("stop")}Stop</button></div>` : "";
  const asks = P.asks.map((a) => `<div class="pc-ask panel"><div class="row" style="gap:10px"><div class="ava" style="width:30px;height:30px;border-radius:9px">${ic(PC_ICON[a.kind] || "bolt")}</div><div class="grow"><div class="label">Claude wants to use your PC</div><b>${esc(a.what)}</b></div></div>
    <div class="faint" style="font-size:12px;margin:8px 0 10px">${a.kind === "screenshot" ? "Claude will see everything on your screens. Close private things first." : "This happens on your real mouse and keyboard."} Asked at ${time(a.at)}; refused automatically after 2 minutes.</div>
    <div class="row"><button class="btn sm danger" data-act="pcAnswer" data-id="${a.id}" data-val="deny">Deny</button><div class="grow"></div><button class="btn sm" data-act="pcAnswer" data-id="${a.id}" data-val="allow10" title="Allow everything for 10 minutes">Allow 10 min</button><button class="btn sm primary" data-act="pcAnswer" data-id="${a.id}" data-val="allow">Allow</button></div></div>`).join("");
  return bar + (asks ? `<div class="pc-asks">${asks}</div>` : "");
}

/* ---------------- shared pieces ---------------- */
function gameIcon(p, size = "") {
  const name = p?.game?.name || p?.name || "?";
  const fb = `<div class="fallback">${esc(initials(name))}</div>`;
  const img = p?.game?.iconUrl ? `<img src="${esc(p.game.iconUrl)}" alt="${esc(name)} icon" onerror="this.replaceWith(Object.assign(document.createElement('div'),{className:'fallback',textContent:${esc(JSON.stringify(initials(name)))}}))">` : fb;
  return `<div class="gicon ${size}" data-key="${esc(p?.id || "")}">${img}</div>`;
}
function empty(title, text, action = "") { return `<div class="empty"><b>${esc(title)}</b>${esc(text)}${action ? `<div class="sp"></div>${action}` : ""}</div>`; }
const krFmt = new Intl.NumberFormat("da-DK", { style: "currency", currency: "DKK", maximumFractionDigits: 2 });
const kr = (robux) => krFmt.format((Number(robux) || 0) * (S.rates?.dkkPerRobux || 0.0038 * 6.8));

function md(text) {
  const parts = String(text || "").split(/```/);
  return parts.map((p, i) => {
    if (i % 2) {
      const nl = p.indexOf("\n");
      const lang = nl > -1 ? p.slice(0, nl).trim() : "";
      const code = nl > -1 ? p.slice(nl + 1) : p;
      return `<div class="code"><div class="ch">${esc(lang || "code")}<span class="grow"></span><button class="btn ghost sm" data-act="copyCode">${ic("copy")}Copy</button></div><pre>${esc(code.replace(/\n$/, ""))}</pre></div>`;
    }
    let h = esc(p)
      .replace(/`([^`\n]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*\n]+)\*\*/g, "<b>$1</b>")
      .replace(/^#{1,3} (.+)$/gm, "<h3>$1</h3>")
      .replace(/^(?:[-*] .+(?:\n|$))+/gm, (m) => "<ul>" + m.trim().split("\n").map((l) => `<li>${l.replace(/^[-*] /, "")}</li>`).join("") + "</ul>");
    return h.split(/\n{2,}/).map((b) => (/^<(ul|h3|div)/.test(b.trim()) ? b : `<p>${b.replace(/\n/g, "<br>")}</p>`)).join("");
  }).join("");
}

/* =================== VIEWS =================== */
const VIEWS = {};

function claudeSetupCard() {
  const C = S.claude;
  if (!C.found) return `<div class="panel pad row" style="gap:14px;border-color:rgba(245,143,143,.35)"><span class="dot error"></span><div class="grow"><b>Claude Code isn't installed on this PC</b><div class="muted" style="font-size:12.5px">Install the Claude desktop app (it includes Claude Code), then press Check again.</div></div><button class="btn sm" data-act="openUrl" data-id="https://claude.ai/download">Get Claude</button><button class="btn sm" data-act="claudeCheck">${ic("refresh")}Check again</button></div>`;
  if (C.auth && !C.auth.loggedIn) return `<div class="panel pad row" style="gap:14px;border-color:rgba(255,200,120,.35)"><span class="dot unknown"></span><div class="grow"><b>Sign in to Claude once</b><div class="muted" style="font-size:12.5px">A window opens where you sign in with your Claude account (in your browser). VYRON never sees your password.</div></div><button class="btn primary" data-act="claudeLogin">${ic("claude")}Sign in to Claude</button><button class="btn sm ghost" data-act="claudeCheck">${ic("refresh")}</button></div>`;
  return "";
}

/* ---------------- Home, Roblox Tracker, Timers ---------------- */
/** "2h 05m", "4m 09s", "0:42" — the live text of a countdown (kept up to date every second, see the ticker below). */
function left(ms) {
  if (ms <= 0) return "now";
  const s = Math.ceil(ms / 1000), d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60), x = s % 60;
  return d ? `${d}d ${h}h ${String(m).padStart(2, "0")}m` : h ? `${h}h ${String(m).padStart(2, "0")}m ${String(x).padStart(2, "0")}s` : `${m}:${String(x).padStart(2, "0")}`;
}
const countdown = (ends, paused) => paused ? `<span class="mono">${left(paused)}</span>` : `<span class="mono" data-ends="${ends}">${left(ends - Date.now())}</span>`;
setInterval(() => {
  for (const el of document.querySelectorAll("[data-ends]")) { const t = left(Number(el.dataset.ends) - Date.now()); if (el.textContent !== t) el.textContent = t; }
  for (const el of document.querySelectorAll("[data-bar]")) el.style.width = Math.max(0, Math.min(100, 100 - ((Number(el.dataset.bar) - Date.now()) / Number(el.dataset.len)) * 100)).toFixed(1) + "%";
}, 1000);

VIEWS.home = () => {
  const p = activeProject(), C = S.claude, T = S.tracker || {}, tm = (S.timers || []).filter((t) => !t.fired && !t.paused).sort((a, b) => a.ends - b.ends);
  const newest = (T.items || []).find((i) => i.isNew) || (T.items || [])[0];
  const card = (go, icon, title, sub, body, cls = "") => `<div class="panel pad stack home-card ${cls}" data-go="${go}"><div class="row" style="gap:12px"><span class="home-ic">${ic(icon)}</span><div class="grow"><div class="h3">${title}</div><div class="faint" style="font-size:12.5px">${sub}</div></div><span class="home-go">${ic("chev")}</span></div>${body}</div>`;
  return `<div class="home-hero"><img src="icon.svg" alt=""><div><div class="h2">VYRON</div><div class="faint">Pick what you want to do.</div></div></div>
  <div class="grid" style="grid-template-columns:minmax(0,1.4fr) minmax(0,1fr)">
    ${card("dashboard", "gamemaker", "VYRON Game Maker", "Claude and the team build your Roblox games", `<div class="gm-title">Build your next Roblox game</div><div class="faint" style="font-size:13px;max-width:440px">Chat with Claude, pick game ideas, let the team build in Studio and Blender, check what they made and follow your Robux.</div><div class="row" style="gap:10px;flex-wrap:wrap">${p ? `<span class="chip">${ic("roblox")}${esc(p.game?.name || p.name)}</span>` : `<span class="chip">No project yet</span>`}<span class="chip"><span class="dot ${claudeDot()}"></span>${C.busy ? `${C.running} working` : "Claude ready"}</span><span class="chip">${S.ideas.picked.length} ideas picked</span>${(S.reviews || []).some((r) => r.status === "pending") ? `<span class="chip warn">Something to check</span>` : ""}</div>`, "big")}
    <div class="stack">
      ${card("tracker", "tracker", "Roblox Tracker", T.on ? `Watching ${T.creators?.length || 0} creator${T.creators?.length === 1 ? "" : "s"} · every ${T.every < 60 ? T.every + " s" : T.every / 60 + " min"}` : "Off", newest ? `<div class="row" style="gap:10px">${newest.thumb ? `<img class="tr-thumb sm" src="${esc(newest.thumb)}" alt="">` : ""}<div class="grow ell"><b>${esc(newest.name)}</b><div class="faint" style="font-size:12px">${newest.isNew ? "New · " : "Latest · "}${esc(newest.priceText)}</div></div>${T.newCount ? `<span class="count-pill">${T.newCount} new</span>` : ""}</div>` : `<div class="faint" style="font-size:12.5px">Looking at the catalog…</div>`)}
      ${card("timers", "timers", "Timers", tm.length ? `${tm.length} running` : "No timers running", tm[0] ? `<div class="row"><b class="grow ell">${esc(tm[0].name)}</b>${countdown(tm[0].ends)}</div>` : `<div class="row" style="gap:8px">${[5, 15, 60].map((m) => `<button class="btn sm" data-act="tmAdd" data-min="${m}">${m < 60 ? m + " min" : "1 hour"}</button>`).join("")}</div>`)}
    </div>
  </div>`;
};

VIEWS.tracker = () => {
  const T = S.tracker || {}, items = T.items || [], fresh = items.filter((i) => i.isNew), rest = items.filter((i) => !i.isNew);
  if (T.newCount) setTimeout(() => call("trackerSeen").catch(() => {}), 1500); // looked at: the counter goes away
  const item = (i) => `<div class="tr-item ${i.isNew ? "new" : ""}">
    <div class="tr-img">${i.thumb ? `<img src="${esc(i.thumb)}" alt="" loading="lazy">` : ic("roblox")}${i.isNew ? `<span class="tr-new">NEW</span>` : ""}</div>
    <b class="ell" title="${esc(i.name)}">${esc(i.name)}</b>
    <div class="row" style="gap:6px;flex-wrap:wrap"><span class="chip ${i.price === 0 ? "ok" : ""}">${i.price === 0 ? "FREE" : esc(i.priceText)}</span>${i.limited ? `<span class="chip warn">${esc(i.limited)}</span>` : ""}<span class="faint" style="font-size:11.5px">${esc(i.kind)}</span></div>
    ${i.offSale ? `<div class="faint" style="font-size:12px">Off sale in ${countdown(i.offSale)}</div>` : `<div class="faint" style="font-size:12px">${i.isNew ? "Found " + time(i.foundAt) : esc(i.creatorName)}</div>`}
    <div class="row" style="gap:6px"><button class="btn sm primary grow" data-act="trOpen" data-url="${esc(i.url)}">Open in Roblox</button>${i.offSale && i.offSale > Date.now() ? `<button class="btn sm ghost icon" data-act="trRemind" data-at="${i.offSale}" data-name="${esc(i.name)}" data-url="${esc(i.url)}" title="Ping me 10 minutes before it goes off sale">${ic("timers")}</button>` : ""}</div></div>`;
  return `<div class="grid" style="grid-template-columns:minmax(0,1fr) minmax(0,1fr)">
    <div class="panel pad stack">
      <div class="row" style="gap:12px"><span class="home-ic">${ic("tracker")}</span><div class="grow"><div class="h3">Roblox Tracker ${T.checking ? '<span class="spinner"></span>' : ""}</div><div class="faint" style="font-size:12.5px">${T.on ? `Checks every ${T.every < 60 ? T.every + " seconds" : T.every / 60 + " minute" + (T.every === 60 ? "" : "s")} · last ${T.lastCheck ? time(T.lastCheck) : "—"}` : "Off — turn it on to get pinged"}</div></div><div class="toggle ${T.on ? "on" : ""}" data-act="trOn" title="Tracker on/off"></div></div>
      ${T.error ? `<div class="chip bad" style="height:auto;padding:6px 10px;white-space:normal">${esc(T.error)}</div>` : ""}
      <div class="row" style="gap:10px;flex-wrap:wrap"><span class="faint" style="font-size:12.5px">Check every</span><div class="seg">${(T.everyChoices || []).map((e) => `<button class="${T.every === e ? "on" : ""}" data-act="trEvery" data-id="${e}">${e < 60 ? e + "s" : e / 60 + "m"}</button>`).join("")}</div><div class="grow"></div><button class="btn sm" data-act="trCheck">${ic("search")}Check now</button></div>
      <div class="row" style="gap:10px"><div class="toggle ${T.ping ? "on" : ""}" data-act="trPing"></div><span class="grow" style="font-size:13px">Ping me (pop-up + sound) when something new drops</span></div>
      <div class="row" style="gap:10px"><div class="toggle ${T.freeOnly ? "on" : ""}" data-act="trFree"></div><span class="grow" style="font-size:13px">Only ping for FREE items</span></div>
    </div>
    <div class="panel pad stack">
      <div class="h3">Who to watch</div>
      <div class="row" style="gap:8px;flex-wrap:wrap">${(T.creators || []).map((c) => `<span class="chip">${c.type === "Group" ? ic("team") : ic("roblox")}${esc(c.name)}${c.ready ? "" : ' <span class="spinner"></span>'}<button class="x-mini" data-act="trRemove" data-id="${esc(c.key)}" title="Stop watching">×</button></span>`).join("") || `<span class="faint">Nobody — add someone below.</span>`}</div>
      <div class="row" style="gap:8px"><input class="input grow" id="trCreator" placeholder="Paste a Roblox profile or community link, or a user name"><button class="btn" data-act="trAdd">${ic("plus")}Watch</button></div>
      <div class="faint" style="font-size:12px">VYRON pings you; you buy it yourself in Roblox. It never buys anything for you.</div>
    </div>
  </div>
  <div class="sp"></div>
  ${fresh.length ? `<div class="panel pad stack"><div class="row"><div class="h3 grow">New since you turned it on <span class="count-pill">${fresh.length}</span></div><button class="btn sm ghost" data-act="trClear">Clear</button></div><div class="tr-grid">${fresh.map(item).join("")}</div></div><div class="sp"></div>` : ""}
  <div class="panel pad stack"><div class="h3">Latest in the catalog</div>${rest.length ? `<div class="tr-grid">${rest.slice(0, 30).map(item).join("")}</div>` : empty("Nothing yet", T.on ? "The first check is on its way." : "Turn the tracker on.")}</div>`;
};

VIEWS.timers = () => {
  const list = S.timers || [], run = list.filter((t) => !t.fired), done = list.filter((t) => t.fired);
  const row = (t) => {
    const pct = t.fired ? 100 : Math.max(0, Math.min(100, 100 - ((t.paused || t.ends - Date.now()) / t.length) * 100));
    return `<div class="tm-row ${t.fired ? "done" : ""}"><div class="grow stack" style="gap:6px"><div class="row" style="gap:10px"><b class="grow ell">${esc(t.name)}</b>${t.fired ? `<span class="chip ok">Done ${time(t.ends)}</span>` : t.paused ? `<span class="chip">Paused · ${countdown(0, t.paused)}</span>` : `<span class="tm-left">${countdown(t.ends)}</span>`}</div><div class="tm-bar"><i style="width:${pct.toFixed(1)}%"${t.fired || t.paused ? "" : ` data-bar="${t.ends}" data-len="${t.length}"`}></i></div></div>
      ${t.url ? `<button class="btn sm" data-act="trOpen" data-url="${esc(t.url)}">Open</button>` : ""}${t.fired ? "" : `<button class="btn sm ghost icon" data-act="tmPause" data-id="${t.id}" title="${t.paused ? "Go on" : "Pause"}">${ic(t.paused ? "run" : "stop")}</button>`}<button class="btn sm ghost icon" data-act="tmRestart" data-id="${t.id}" title="Start again">${ic("undo")}</button><button class="btn sm ghost icon" data-act="tmRemove" data-id="${t.id}" title="Remove">${ic("x")}</button></div>`;
  };
  return `<div class="grid" style="grid-template-columns:minmax(0,1fr) minmax(0,1.3fr)">
    <div class="panel pad stack">
      <div class="h3">New timer</div>
      <input class="input" id="tmName" placeholder="Name, e.g. “Limited drop” or “Bake test”">
      <div class="row" style="gap:8px"><input class="input" id="tmH" type="number" min="0" placeholder="Hours" style="width:90px"><input class="input" id="tmM" type="number" min="0" placeholder="Min" style="width:90px"><input class="input" id="tmS" type="number" min="0" placeholder="Sec" style="width:90px"><button class="btn primary grow" data-act="tmAdd">${ic("timers")}Start</button></div>
      <div class="row" style="gap:6px;flex-wrap:wrap">${[1, 5, 10, 15, 30, 60, 120].map((m) => `<button class="btn sm" data-act="tmAdd" data-min="${m}">${m < 60 ? m + " min" : m / 60 + " h"}</button>`).join("")}</div>
      <div class="row" style="gap:8px"><span class="faint" style="font-size:12.5px">Or at</span><input class="input grow" id="tmAt" type="datetime-local"><button class="btn" data-act="tmAt">Set</button></div>
      <div class="faint" style="font-size:12px">VYRON pings you when a timer ends, even when it's in the tray. In the Roblox Tracker, the clock button on an item sets one for 10 minutes before it goes off sale.</div>
    </div>
    <div class="panel pad stack"><div class="row"><div class="h3 grow">Running ${run.length ? `<span class="count-pill">${run.length}</span>` : ""}</div>${done.length ? `<button class="btn sm ghost" data-act="tmClear">Clear done</button>` : ""}</div>
      ${run.length ? run.map(row).join("") : empty("No timers running", "Start one on the left.")}
      ${done.length ? `<div class="sp"></div><div class="faint" style="font-size:12px">Done</div>${done.slice(-10).reverse().map(row).join("")}` : ""}</div>
  </div>`;
};

VIEWS.dashboard = () => {
  const p = activeProject();
  const C = S.claude, sm = S.revenue.summary;
  const lt = [...C.tasks].sort((a, b) => b.at - a.at)[0];
  const last = (lt?.messages || []).filter((m) => m.role !== "result").slice(-6);
  return `${claudeSetupCard()}${claudeSetupCard() ? '<div class="sp"></div>' : ""}
  <div class="grid" style="grid-template-columns:minmax(0,1.3fr) minmax(0,1fr)">
    ${projectCard(p)}
    <div class="panel pad stack">
      <div class="row"><div class="h3 grow">Tell Claude what to build</div><span class="faint" style="font-size:12px">${p ? esc(p.game?.name || p.name) : "No project"}</span></div>
      <textarea class="input" id="quickAsk" placeholder="e.g. “Add a pet egg shop with 3 rarities and a hatch animation” — Enter to send" style="min-height:110px"></textarea>
      <div class="row"><button class="btn sm ghost" data-go="ideas">${ic("ideas")}Browse ${S.ideas.count}+ game ideas</button><div class="grow"></div><button class="btn primary" data-act="quickAsk">${ic("send")}Send to Claude</button></div>
    </div>
  </div>
  <div class="sp"></div>
  <div class="grid g4">
    <div class="panel stat click" data-go="claude"><div class="label">Claude</div><div class="n" style="font-size:20px"><span class="dot ${claudeDot()}" style="display:inline-block;margin-right:8px"></span>${claudeLine()}</div><div class="d">${modelNow() ? "Model: <b>" + esc(modelNow()) + "</b> · " : ""}${C.tasks.length} task${C.tasks.length === 1 ? "" : "s"} · up to ${C.limit} at once</div></div>
    <div class="panel stat click" data-go="projects"><div class="label">Roblox Studio</div><div class="n" style="font-size:20px">${S.studio.status === "connected" ? S.studios.length + " open" : "Not connected"}</div><div class="d">${esc(S.studios.map((s) => s.name).join(", ") || S.studioError || "")}</div></div>
    <div class="panel stat click" data-go="ideas"><div class="label">Picked ideas</div><div class="n">${S.ideas.picked.length}</div><div class="d">${S.ideas.count} ideas in the library · ${S.ideas.custom.length} of your own</div></div>
    <div class="panel stat click" data-go="revenue"><div class="label">Robux (DevEx value)</div><div class="n">${sm ? rbx(sm.balance) : "—"}</div><div class="d">${sm ? `≈ ${kr(sm.balance)} · pending ${kr(sm.pending)}` : "Link Roblox on the Revenue tab"}</div></div>
  </div>
  <div class="sp"></div>
  <div class="grid g2">
    <div class="panel"><div class="panel-h"><h3>Latest from Claude</h3><div class="grow"></div><button class="btn sm ghost" data-go="claude">Open chat</button></div>
      <div style="padding:8px 14px 14px">${last.length ? last.map((m) => msgView(m, true)).join("") : empty("No chat yet", "Send Claude a message or pick some game ideas.")}</div></div>
    <div class="panel activity"><div class="panel-h"><h3>Recent activity</h3></div>
      <div style="max-height:360px;overflow:auto" id="dashAct">${S.activity.slice(-30).reverse().map((l) => `<div class="list-row"><time>${time(l.at)}</time><div class="grow"><b class="lv-${l.level}" style="font-weight:600">${esc(l.source)}</b> <span class="muted">${esc(l.text)}</span></div></div>`).join("") || empty("Quiet so far", "")}</div></div>
  </div>`;
};

function projectCard(p) {
  if (!p) return `<div class="panel game-card"><div class="gicon"><div class="fallback">+</div></div><div class="game-meta stack grow"><h2>No project yet</h2><div class="muted">Add your Roblox game (or just open a place in Studio). Claude builds in the Studio window you have open.</div><div class="row"><button class="btn primary" data-act="addProject">${ic("plus")}Add project</button><button class="btn" data-go="projects">${ic("roblox")}Studio</button></div></div></div>`;
  return `<div class="panel game-card">${gameIcon(p)}
    <div class="game-meta grow stack" style="gap:8px;min-width:0">
      <div class="row"><div class="label">Active project</div><div class="grow"></div>${S.projects.length > 1 ? `<button class="btn sm" data-go="projects">Switch</button>` : ""}</div>
      <h2 class="ell">${esc(p.game?.name || p.name)}</h2>
      <div class="kv">${p.placeId ? `<span>Place <b>${esc(p.placeId)}</b></span>` : "<span>Not published</span>"}${p.game?.creator ? `<span>by <b>${esc(p.game.creator)}</b></span>` : ""}${p.game?.playing != null ? `<span><b>${fmtN(p.game.playing)}</b> playing</span>` : ""}</div>
      <div class="row wrap"><span class="chip ${p.studioConnected ? "ok" : ""}"><span class="dot ${p.studioConnected ? "connected" : "unknown"}"></span>${p.studioConnected ? "Open in Studio" : "Not open in Studio"}</span>${p.rojoDir ? `<span class="chip">${ic("folder")}Folder linked</span>` : ""}</div>
    </div></div>`;
}

/* ---------- Claude ---------- */
function msgView(m, compact) {
  if (m.role === "user") return `<div class="msg user"><div class="who">You · ${time(m.at)}</div><div class="md">${md(m.text.replace(/^\[(?:Active )?VYRON project:[^\]]*\]\n/, ""))}</div></div>`;
  if (m.role === "assistant") return `<div class="msg assistant"><div class="who">Claude · ${time(m.at)}</div><div class="md">${md(compact && m.text.length > 400 ? m.text.slice(0, 400) + "…" : m.text)}</div></div>`;
  if (m.role === "tool") return `<div class="tool-step ${m.tool === "error" ? "bad" : ""}">${ic(m.tool === "error" ? "x" : /roblox_studio/.test(m.tool) ? "roblox" : /vyron/.test(m.tool) ? "dashboard" : "bolt")}<span class="ell">${esc(m.text)}</span></div>`;
  if (m.role === "result") return compact ? "" : `<div class="tool-step done">${ic("check")}<span>${esc(m.text)}</span></div>`;
  return `<div class="msg error"><div class="who">Problem</div>${esc(m.text)}</div>`;
}

/* ---------- Claude chat, Claude-style: plain answers, grouped tool steps, a live "working" line and Claude's task list ---------- */
ui.rev = {}; ui.revReady = {}; ui.openTools = {}; ui.todoOpen = {};
const toolIcon = (tool) => (tool === "error" ? "x" : /roblox_studio/.test(tool) ? "roblox" : /blender/.test(tool) ? "cube" : /vyron/.test(tool) ? "dashboard" : "bolt");
/** New answers fade in top to bottom (quick). Old ones (already there when the task was opened) just show. */
function reveal(key, len) {
  if (!(key in ui.rev)) ui.rev[key] = Date.now();
  const start = ui.rev[key], el = Date.now() - start, dur = Math.round(Math.min(1500, 280 + len * 1.3));
  return start && el < dur ? { cls: " reveal", style: `--rd:${dur}ms;animation-delay:-${el}ms` } : { cls: "", style: "" };
}
/** A role's name tag (coloured, with its icon) — shows who wrote or is doing what. */
function roleTag(r, extra = "") {
  if (!r || !S.roles?.[r]) return "";
  return `<span class="name-tag r-${r}">${ic(ROLE_ICON[r] || "sparkle")}${esc(S.roles[r].name)}${extra}</span>`;
}
/** "cofounder", "Co-Founder" or "Coder" → the role id (for messages one role sends another). */
const roleFromName = (s) => { const k = String(s || "").toLowerCase().replace(/[^a-z]/g, ""); return Object.keys(S.roles || {}).find((r) => r === k || S.roles[r].name.toLowerCase().replace(/[^a-z]/g, "") === k) || null; };
function chatMsg(t, m) {
  if (m.role === "user") {
    const from = m.queuedFrom && m.queuedFrom !== "you" ? roleFromName(m.queuedFrom) || roleFromName((m.text.match(/^\[From ([^\]]{1,60})\]/) || [])[1]) : roleFromName((m.text.match(/^\[From ([^\]]{1,60})\]/) || [])[1]);
    return `<div class="cmsg user ${from ? "from-role" : ""}">${from ? `<div class="cmsg-tag">${roleTag(from)}</div>` : ""}<div class="md">${md(m.text.replace(/^\[(?:Active )?VYRON project:[^\]]*\]\n/, "").replace(/^\[From [^\]]{1,60}\] /, ""))}</div>${m.queuedFrom === "you" ? `<div class="faint cmsg-from">Sent while it worked</div>` : ""}</div>`;
  }
  if (m.role === "assistant") { const r = reveal(`${t.id}:${m.at}`, m.text.length); return `<div class="cmsg ai${r.cls}" style="${r.style}">${t.role ? `<div class="cmsg-tag">${roleTag(t.role)}</div>` : ""}<div class="md">${md(m.text)}</div></div>`; }
  if (m.role === "result") return `<div class="cresult">${ic("check")}<span>${esc(m.text)}</span></div>`;
  return `<div class="msg error"><div class="who">Problem</div>${esc(m.text)}</div>`;
}
/** Tool steps in a row become one line you can open: "6 steps · Ran Luau in Studio". */
function toolGroup(t, tools, live) {
  const key = t.id + ":" + tools[0].at, open = ui.openTools[key], last = tools[tools.length - 1], bad = tools.filter((x) => x.tool === "error").length;
  return `<div class="tools ${open ? "open" : ""} ${live ? "live" : ""}"><button class="tools-h" data-act="toolsToggle" data-id="${esc(key)}">${ic("chev")}<span class="ell">${tools.length === 1 ? esc(last.text) : `${tools.length} steps <span class="faint">· ${esc(last.text)}</span>`}</span>${bad ? `<span class="lv-error" style="flex:none">· ${bad} failed</span>` : ""}</button>
    ${open ? `<div class="tools-b">${tools.map((x) => `<div class="tool-step ${x.tool === "error" ? "bad" : ""}">${ic(toolIcon(x.tool))}<span class="ell">${esc(x.text)}</span></div>`).join("")}</div>` : ""}</div>`;
}
function threadHtml(t) {
  if (!ui.revReady[t.id]) { for (const m of t.messages) ui.rev[`${t.id}:${m.at}`] = 0; ui.revReady[t.id] = 1; }
  const out = []; let tools = [];
  const flush = (live) => { if (tools.length) out.push(toolGroup(t, tools, live)); tools = []; };
  for (const m of t.messages) { if (m.role === "tool") { tools.push(m); continue; } flush(false); out.push(chatMsg(t, m)); }
  flush(t.busy);
  return out.join("");
}
/** The line at the bottom while Claude works: Claude's spinner, what it's doing right now, and the time. */
function workingLine(t) {
  const cur = (t.todos || []).find((x) => x.status === "in_progress");
  const start = t.startedAt || Date.now();
  const doing = cur?.activeForm || roleDoingNow(t);
  // a role with nothing else going on is writing its answer: "Coder is typing…"
  if (t.role && !doing) return `<div class="working">${roleTag(t.role)}<span class="typing-text">is typing</span><span class="typing"><i></i><i></i><i></i></span><span class="faint w-time" data-start="${start}">${elapsed(start)}</span></div>`;
  return `<div class="working">${t.role ? roleTag(t.role) : `<span class="cl-spin" aria-hidden="true"></span>`}<span class="shimmer ell">${esc(doing || "Thinking")}…</span><span class="faint w-time" data-start="${start}">${elapsed(start)}</span></div>`;
}
/** What it's doing this moment (its current tool, in plain words) — empty while it's writing. */
function roleDoingNow(t) {
  if (!t.now) return "";
  const plain = { vyron_team_status: "Checking on the team", vyron_team_message: "Giving orders", vyron_team_wait: "Waiting for the team", vyron_submit_review: "Sending you something to check", vyron_review_wait: "Waiting for your OK" };
  const k = Object.keys(plain).find((x) => t.now.includes(x));
  return k ? plain[k] : t.now;
}
/** Above the chat: every role that's working right now, with its name tag and what it's doing (click to open its task). */
function crewBar(cur) {
  const busy = S.claude.tasks.filter((x) => x.role && (x.busy || x.queued));
  if (!busy.length) return "";
  return `<div class="crew">${busy.map((x) => { const what = x.queued && !x.busy ? "waiting for a free slot" : roleDoing(x) || ""; return `<button class="crew-chip r-${x.role} ${x.id === cur.id ? "on" : ""}" data-act="pickTask" data-id="${x.id}" title="${esc(S.roles[x.role]?.name || "")}: ${esc(what || "typing…")}">${roleTag(x.role)}<span class="ell crew-what">${what ? esc(what) : `typing <span class="typing"><i></i><i></i><i></i></span>`}</span></button>`; }).join("")}</div>`;
}
const elapsed = (start) => { const s = Math.max(0, Math.round((Date.now() - Number(start)) / 1000)); return "· " + (s < 60 ? s + "s" : Math.floor(s / 60) + "m " + (s % 60) + "s"); };
/** Claude's own task list (from its TodoWrite tool), like in Claude Code. */
function todoCard(t) {
  const T = t.todos;
  if (!T?.length) return "";
  const done = T.filter((x) => x.status === "completed").length, all = done === T.length;
  const open = ui.todoOpen[t.id] ?? !(all && !t.busy);
  return `<div class="todo-card ${open ? "open" : ""}"><button class="todo-h" data-act="todoToggle" data-id="${t.id}">${ic("tasks")}<b>Tasks</b><span class="faint">${done}/${T.length}${all ? " · done" : ""}</span><div class="grow"></div>${ic("chev")}</button>
    ${open ? `<div class="todo-b">${T.map((x) => `<div class="todo ${x.status}"><span class="todo-ic"></span><span>${esc(x.status === "in_progress" ? x.activeForm : x.content)}</span></div>`).join("")}</div>` : ""}</div>`;
}
setInterval(() => { for (const el of document.querySelectorAll(".w-time")) setText(el, elapsed(el.dataset.start)); }, 1000);

/** The task being looked at in the Claude tab. */
function curTask() {
  const T = S.claude.tasks;
  let t = T.find((x) => x.id === ui.taskId);
  if (!t) { t = T[0]; ui.taskId = t?.id; }
  return t;
}
const taskState = (t) => (t.busy ? ["working", "Working"] : t.queued ? ["connecting", "Waiting"] : ["idle", t.count ? "Done" : "New"]);

/** Which project a chat task works on (its own pick, otherwise the active project). */
function taskProject(t) {
  if (t && t.projectId !== undefined) return t.projectId ? S.projects.find((x) => x.id === t.projectId) || null : null;
  return activeProject();
}
/** Project picker in the chat header: your projects, plus games open in Studio that you can add with one click. */
function projectPicker(t) {
  const p = taskProject(t), N = S.newStudios || [];
  return `<label class="proj-pick ${p?.studioConnected ? "live" : ""}" title="Which game this task works on">${p ? gameIcon(p, "xs") : `<span class="proj-none">${ic("folder")}</span>`}
    <select class="proj-select" data-change="taskProject" data-id="${t.id}" ${t.busy || t.queued ? "disabled" : ""}>
      ${S.projects.map((x) => `<option value="${x.id}" ${p?.id === x.id ? "selected" : ""}>${esc(x.game?.name || x.name)}${x.studioConnected ? "  ● open in Studio" : ""}</option>`).join("")}
      ${N.length ? `<optgroup label="Open in Roblox Studio — add as a project">${N.map((s) => `<option value="add:${esc(s.id)}">＋ ${esc(s.title)}</option>`).join("")}</optgroup>` : ""}
      <option value="" ${p ? "" : "selected"}>No project (VYRON's Games folder)</option>
    </select>${ic("chev", "proj-chev")}</label>`;
}
/** A game is open in Studio but isn't a project yet: offer to add it right where you chat. */
function newStudioBar(t) {
  const s = (S.newStudios || [])[0];
  if (!s || ui.hideStudioBar === s.id) return "";
  return `<div class="studio-bar">${ic("roblox")}<span class="grow ell"><b>${esc(s.title)}</b> is open in Roblox Studio${S.newStudios.length > 1 ? ` <span class="faint">(+${S.newStudios.length - 1} more)</span>` : ""}</span>
    <button class="btn sm primary" data-act="addStudioProject" data-id="${esc(s.id)}" data-task="${t.id}">${ic("plus")}Add as project &amp; work on it</button><button class="btn sm ghost icon" data-act="hideStudioBar" data-id="${esc(s.id)}" title="Not now">${ic("x")}</button></div>`;
}

/** Emergency stop button (top bar, plan card and Claude tab). */
const estopBtn = () => `<button class="btn sm estop" data-act="stopAll" title="Emergency stop: every Claude stops right now. Nothing made so far is deleted.">${ic("estop")}Stop everything</button>`;
/** Claude tab: pause everyone to add detail, or stop everything. */
function runBar() {
  const C = S.claude;
  if (S.paused) return `<div class="panel run-bar paused"><div class="row" style="gap:10px">${ic("pause")}<div class="grow"><b>Paused — what do you want to add?</b><div class="faint" style="font-size:12px">${S.paused.count} Claude${S.paused.count === 1 ? "" : "s"} will continue with your detail. Nothing made so far is deleted.</div></div></div>
    <textarea class="input" id="pauseDetail" placeholder="e.g. make the pets shinier, add a lava biome, no big walls"></textarea>
    <div class="row" style="gap:8px"><span class="faint" style="font-size:12px">Leave it empty to just continue.</span><div class="grow"></div>${estopBtn()}<button class="btn sm primary" data-act="resumeAll">${ic("play")}Continue</button></div></div>`;
  if (!C.busy) return "";
  return `<div class="panel run-bar"><div class="row" style="gap:10px"><span class="spinner"></span><b class="grow ell">${C.running} Claude${C.running === 1 ? "" : "s"} working${C.queued ? ` · ${C.queued} waiting` : ""}</b><button class="btn sm" data-act="pauseAll" title="Everyone holds still while you say what to add">${ic("pause")}Pause &amp; add detail</button>${estopBtn()}</div></div>`;
}
VIEWS.claude = () => {
  const C = S.claude;
  const t = curTask();
  const p = taskProject(t);
  const active = t.busy || t.queued;
  const list = C.tasks.map((x) => { const [dot, label] = taskState(x); return `<div class="pick task-pick ${x.id === t.id ? "on" : ""} ${x.role ? "r-" + x.role + " has-role" : ""}" data-act="pickTask" data-id="${x.id}">
      ${x.role ? `<span class="agent-ic sm">${ic(ROLE_ICON[x.role])}</span>` : `<span class="dot ${dot}" title="${label}"></span>`}<div class="grow" style="min-width:0"><div class="ell" style="font-weight:500">${x.role ? `<span class="role-tag r-${x.role}">${esc(S.roles[x.role]?.name || x.role)}</span>` : ""}${esc(x.role ? x.title.replace(/^[^:]{2,22}: /, "") : x.title)}</div>
      <div class="faint ell" style="font-size:11.5px">${label}${x.inbox ? ` · ${x.inbox} message${x.inbox > 1 ? "s" : ""} waiting` : ""}${x.modelName ? " · " + esc(x.modelName) : ""}${x.last ? " · " + esc(x.last) : ""}</div></div></div>`; }).join("");
  return `<div class="chat-wrap" style="height:calc(100vh - 102px)">
    ${claudeSetupCard()}${runBar()}
    <div class="claude-grid ${ui.tasksHidden ? "solo" : ""}" style="flex:1;min-height:0">
      ${ui.tasksHidden ? "" : `<div class="panel ws-agents"><div class="panel-h"><h3>Tasks</h3><span class="faint" style="font-size:12px">${C.running}/${C.limit} running${C.queued ? ` · ${C.queued} waiting` : ""}</span><div class="grow"></div><button class="btn sm" data-act="newTask" title="Start another Claude that works at the same time">${ic("plus")}New</button></div>
        <div style="padding:8px">${teamColumn()}<div class="label" style="margin:12px 6px 6px">Tasks</div>${list}</div>
        <div class="faint" style="font-size:11.5px;padding:4px 14px 14px">Every task is its own Claude working at the same time (up to ${C.limit}, change it in Settings). More tasks use your Claude usage faster.</div></div>`}
      <div class="panel chat">
        <div class="panel-h"><button class="btn sm ghost icon" data-act="toggleTasks" title="${ui.tasksHidden ? "Show tasks and team" : "Hide tasks and team"}">${ic("panel")}</button><div class="ava" style="width:32px;height:32px;border-radius:10px">${ic("claude")}</div><div style="min-width:0"><h3 class="ell">${esc(t.title)}</h3><div class="row" style="gap:8px;margin-top:2px">${projectPicker(t)}<span class="faint" style="font-size:11.5px">${S.settings.claudeAccess === "full" ? "Full access" : "Studio + VYRON + project files"}</span></div></div><div class="grow"></div>
          ${t.modelName ? `<span class="chip model">${ic("sparkle")}${esc(t.modelName)}</span>` : modelChip()}<span class="chip ${S.studio.status === "connected" && S.studios.length ? "ok" : ""}"><span class="dot ${S.studio.status === "connected" && S.studios.length ? "connected" : "unknown"}"></span>Studio</span>
          ${active ? `<button class="btn sm danger" data-act="claudeStop" data-id="${t.id}">${ic("stop")}${t.queued ? "Cancel" : "Stop"}</button>` : `<button class="btn sm ghost" data-act="claudeNewChat" data-id="${t.id}" title="Clear this task's chat">Clear</button><button class="btn sm ghost danger icon" data-act="removeTask" data-id="${t.id}" title="Delete task">${ic("trash")}</button>`}</div>
        ${newStudioBar(t)}${crewBar(t)}<div class="thread" id="thread"><div class="thread-in">
          ${t.messages.length ? threadHtml(t) : `<div class="empty" style="margin:auto;max-width:520px"><b>You control Claude from here</b>Ask for anything in your game — Claude builds it in Roblox Studio, and can use VYRON too. Want several things at once? Press New for another task — each one is a separate Claude working at the same time.</div>`}
          ${t.busy ? workingLine(t) : t.queued ? `<div class="working"><span class="spinner"></span><span class="faint">Waiting — ${C.running} of ${C.limit} tasks are running. Starts automatically.</span></div>` : ""}
        </div></div>
        ${todoCard(t)}
        <div class="composer">
          <textarea id="claudeInput" placeholder="${active ? "This task is working — use “As new task” to start another one at the same time" : "Message Claude…  (Enter to send, Shift+Enter for a new line)"}"></textarea>
          <div class="row"><button class="btn sm ghost" data-go="ideas">${ic("ideas")}Ideas</button><div class="grow"></div>
            <button class="btn sm" data-act="claudeSendNew" title="Send as a new task that runs at the same time">${ic("plus")}As new task</button>
            <button class="btn sm primary" data-act="claudeSend" ${active ? "disabled" : ""}>${ic("send")}Send</button></div>
        </div>
      </div></div></div>`;
};

function blenderPanel() {
  const b = S.blender || {};
  return `<div class="panel"><div class="panel-h"><h3>Blender</h3><div class="grow"></div><span class="chip ${b.open ? "ok" : ""}"><span class="dot ${b.open ? "connected" : b.found ? "unknown" : "error"}"></span>${b.open ? "Connected" : b.found ? "Not open" : "Not installed"}</span>${b.open ? "" : `<button class="btn sm ghost" data-act="blenderHelp">${ui.blenderHelp ? "Hide guide" : "How to connect"}</button><button class="btn sm primary" data-act="connectBlender">${ic("cube")}Connect</button>`}<button class="btn sm ghost icon" data-act="checkBlender" title="Check again">${ic("refresh")}</button></div>
    <div class="panel-b stack">
      <div class="muted" style="font-size:12.5px">${b.open ? "Claude can make and change 3D models in Blender" + (b.file ? " (" + esc(b.file.split(/[\\/]/).pop()) + ")" : "") + "." : esc(b.error || "Checking…")}</div>
      ${!b.open && b.checked ? blenderDoItRow() : ""}
      ${!b.open && ui.blenderHelp ? blenderGuide(ui.blenderStep) : ""}
      <div class="row" style="gap:8px"><input class="input grow" id="mkModel" placeholder="Make a 3D model… e.g. a cartoon treasure chest with gold trim"><button class="btn primary" data-act="makeModel" ${b.found ? "" : "disabled"}>${ic("bolt")}Make it</button></div>
      <div class="faint" style="font-size:11.5px">A Builder &amp; Modeler Claude builds it in your open Blender file and exports it as .fbx to the project's models folder for Studio's 3D Importer.</div></div></div>`;
}

/** Working, Idle, Offline or Broken for one role (from the newest team in this project). */
function agentStatus(r) {
  const C = S.claude;
  if (!C.found || (C.auth && !C.auth.loggedIn)) return ["offline", "Offline", !C.found ? "Claude Code isn't installed" : "Claude isn't signed in"];
  const team = (S.teams || [])[0];
  const ro = team?.roles?.[r];
  // Any Claude task doing this role's work counts — the team's task, or one started elsewhere (e.g. "Make a 3D model" runs the Builder in Blender).
  const mine = C.tasks.filter((x) => x.role === r);
  const t = mine.find((x) => x.busy) || (ro?.taskId && C.tasks.find((x) => x.id === ro.taskId && (x.busy || x.queued))) || mine.find((x) => x.queued) || (ro?.taskId && C.tasks.find((x) => x.id === ro.taskId));
  if (t?.busy || (r === "cofounder" && team && (team.status === "planning" || team.status === "revising"))) return ["working", "Working", esc(roleDoing(t) || (r === "cofounder" ? (team && ["planning", "revising"].includes(team.status) ? "Planning " + (team.plan?.title || "the game") : "Leading the team") : "Working"))];
  if (t?.queued) return ["waiting", "Waiting", S.settings.teamParallel ? `Waits its turn (${S.settings.teamParallel} at a time, see Settings)` : `Waiting for a free Claude slot (${C.running}/${C.limit} running)`];
  if (team?.status === "stopped" && ro?.enabled) return ["offline", "Stopped", "You pressed Stop everything"];
  if (team && ro && !ro.enabled) return ["offline", "Offline", "Switched off"];
  if (team?.status === "building" && team.phase === "map" && r !== "builder") return ["waiting", "Waiting", "Starts when the map is finished"];
  if (ro?.state === "problem" && /^Not done:/i.test(t?.last || "")) return ["broken", "Stuck", esc(t.last.replace(/^Not done:\s*/i, ""))];
  if (ro?.state === "problem" || (r === "cofounder" && team?.status === "failed")) return ["broken", "Broken", esc(t?.last || team?.error || "Its last step failed")];
  return ["idle", "Idle", team?.plan ? (ro?.taskId ? "Done — waiting for the next job" : team.status === "building" ? "Waiting for orders from the Co-Founder" : "Ready") : "No team yet — ask the Co-Founder in Game Ideas"];
}
/** What a role's Claude is doing right now: its current task-list step, its current tool, or its last words. */
function roleDoing(t) {
  if (!t) return "";
  const step = (t.todos || []).find((x) => x.status === "in_progress");
  const plain = { vyron_team_status: "Checking on the team", vyron_team_message: "Giving orders", vyron_team_wait: "Waiting for the team to finish", vyron_submit_review: "Sending you something to check", vyron_review_wait: "Waiting for your OK" };
  const tool = Object.keys(plain).find((k) => (t.now || "").includes(k));
  return step?.activeForm || (tool ? plain[tool] : t.now) || (t.busy ? "" : t.last) || ""; // roles work silently: no old text while they work
}
function teamColumn() {
  const team = (S.teams || [])[0];
  return `<div class="team-list"><div class="row" style="padding:2px 6px 8px"><b style="font:600 13px var(--f-head)">Team</b><span class="faint ell grow" style="font-size:11.5px;margin-left:8px">${team?.plan ? esc(team.plan.title) : ""}</span><button class="btn sm ghost icon team-add" data-act="teamPick" title="Add or remove roles">${ic("plus")}</button></div>
    ${teamMembers(team).map((r) => { const [k, label, why] = agentStatus(r); const tid = (S.claude.tasks.find((x) => x.role === r && x.busy) || S.claude.tasks.find((x) => x.role === r && x.queued))?.id || team?.roles?.[r]?.taskId;
      return `<div class="agent r-${r} st-${k}" ${tid ? `data-act="pickTask" data-id="${tid}"` : 'data-go="ideas"'} title="${why}">
        <span class="agent-ic">${ic(ROLE_ICON[r])}</span><div class="grow" style="min-width:0"><div class="agent-name ell">${esc(S.roles[r].name)}</div><div class="faint ell" style="font-size:11px">${why}</div></div>
        <span class="agent-st"><span class="dot"></span>${label}</span></div>`; }).join("")}
    ${teamMembers(team).length <= ALWAYS.length ? `<button class="agent-add" data-act="teamPick">${ic("plus")}<span>Add roles <span class="faint">— Coder, UI, Money, Sound, Animator, Debugger</span></span></button>` : ""}</div>`;
}

/* ---------- Blender & Builds: reviews ---------- */
const REV_KINDS = [["model", "3D models", "cube"], ["build", "Builds", "roblox"], ["ui", "UI", "layout"], ["gamepass", "Gamepasses", "coin"]];
const REV_ROLE = { model: "builder", build: "builder", ui: "ui", gamepass: "money" };
ui.revImg = ui.revImg || {};
function revImage(r) {
  if (!r.hasImage) return `<div class="rev-noimg">${ic(REV_KINDS.find((k) => k[0] === r.kind)?.[2] || "image")}<span>No picture</span></div>`;
  const src = ui.revImg[r.id];
  if (src === undefined) { ui.revImg[r.id] = null; B.call("reviewImage", r.id).then((d) => { ui.revImg[r.id] = d || ""; render(); }).catch(() => { ui.revImg[r.id] = ""; }); }
  return src ? `<img src="${src}" alt="" data-act="revZoom" data-id="${r.id}">` : '<div class="rev-noimg"><span class="spinner"></span></div>';
}
function reviewCard(r) {
  const k = REV_KINDS.find((x) => x[0] === r.kind) || REV_KINDS[1], role = REV_ROLE[r.kind];
  return `<div class="panel rev-card r-${role}"><div class="rev-img">${revImage(r)}</div>
    <div class="rev-body"><div class="row" style="gap:8px"><span class="role-tag">${esc(k[1])}</span><span class="faint" style="font-size:11.5px">${esc(r.role || S.roles[role]?.name || "")} · ${time(r.at)}</span></div>
      <b class="rev-title">${esc(r.title)}</b>${r.details ? `<div class="muted rev-details">${esc(r.details)}</div>` : ""}
      <div class="row" style="gap:6px;margin-top:10px"><input class="input grow" id="revFb-${r.id}" placeholder="What should change? (optional)" style="height:34px"><button class="btn sm" data-act="revChanges" data-id="${r.id}">Ask for changes</button><button class="btn sm primary" data-act="revApprove" data-id="${r.id}">${ic("check")}Looks good — upload it</button></div></div></div>`;
}
/** Blender tab: type anything and see what the Builder makes of it, in the style it was taught. */
function testModelPanel() {
  const lv = ui.tmLevel || "high", found = !!S.blender?.found;
  const t = S.claude.tasks.find((x) => /^Test model: /.test(x.title) && (x.busy || x.queued));
  return `<div class="panel pad stack test-model"><div class="row" style="gap:12px"><span class="role-ic big r-builder">${ic("cube")}</span><div class="grow"><div class="h3">Test the Builder</div><div class="faint" style="font-size:12.5px">Type anything. The Builder makes it blocky and studded, with everything it was taught. It's only a test and never goes into your game.</div></div>
      <div class="seg">${[["high", "High"], ["max", "Max detail"]].map(([k, n]) => `<button class="${lv === k ? "on" : ""}" data-act="tmLevel" data-id="${k}">${n}</button>`).join("")}</div></div>
    ${t ? `<div class="row" style="gap:10px"><span class="spinner"></span><div class="grow ell" style="font-size:12.5px"><b>${esc(t.title.replace(/^Test model: /, ""))}</b> <span class="faint">— ${t.queued ? "waiting for a free Claude" : esc(roleDoing(t) || "building")}</span></div><button class="btn sm" data-act="openTask" data-id="${t.id}">Watch</button><button class="btn sm danger" data-act="claudeStop" data-id="${t.id}">${ic("x")}Stop</button></div>` : `<div class="row" style="gap:8px"><input class="input grow" id="tmText" placeholder="e.g. a jet with a lava engine, a galaxy pet dragon, an ice crate"><button class="btn primary" data-act="testModel" ${found ? "" : "disabled"}>${ic("bolt")}Build test model</button></div>`}
    <div class="faint" style="font-size:11.5px">${found ? "A picture shows up under “Waiting for your OK” when it's done. Not good? Ask for changes there." : "Connect Blender first."}</div></div>`;
}
/** Blender & Builds: the pictures the team needs, made by you (e.g. in ChatGPT) and saved in the images folder. */
function pictureListPanel() {
  const P = S.images || {}, needs = P.needs || [], open = needs.filter((n) => !n.done).length;
  if (!needs.length && P.mode === "auto") return "";
  const sq = needs.filter((n) => !n.done && n.size === "1024x1024").length, batching = (P.waiting || []).includes("batch");
  const batch = batching ? `<div class="row" style="gap:10px"><span class="chip"><span class="spinner"></span>Waiting for the picture sheet — VYRON cuts it into ${Math.min(sq, 12)} pictures</span><button class="btn sm ghost" data-act="picStop" data-id="batch">Stop</button></div>`
    : sq >= 2 ? `<div class="row" style="gap:10px"><button class="btn primary" data-act="picBatch">${ic("sparkle")}Make all ${Math.min(sq, 12)} at once in ChatGPT</button><span class="faint" style="font-size:12px">One picture with all of them on it — VYRON cuts them apart and names them.</span></div>` : "";
  const drop = `<div data-drop="pics" style="border:1.5px dashed var(--line, #444);border-radius:10px;padding:12px;text-align:center;font-size:12.5px" class="faint">Drop a picture from ChatGPT or a <b>.zip</b> of pictures here — VYRON cuts out and names them.</div>`;
  const row = (n) => `<div class="pic-need ${n.done ? "done" : ""}"><div class="row" style="gap:10px"><span class="chip ${n.done ? "ok" : ""}"><span class="dot ${n.done ? "connected" : "unknown"}"></span>${n.done ? "Saved" : "Needed"}</span><b class="mono grow ell">${esc(n.filename)}</b>${n.role ? `<span class="faint" style="font-size:11.5px">${esc(n.role)}</span>` : ""}
      ${n.done ? "" : (S.images?.waiting || []).includes(n.id) ? `<span class="chip"><span class="spinner"></span>Waiting for your download…</span><button class="btn sm ghost" data-act="picStop" data-id="${n.id}" title="Stop waiting">Stop</button>` : `<button class="btn sm primary" data-act="picOpen" data-id="${n.id}">${ic("sparkle")}Open in ChatGPT</button><button class="btn sm ghost" data-act="picCopy" data-id="${n.id}">${ic("copy")}Copy</button>`}<button class="btn sm ghost icon" data-act="picRemove" data-id="${n.id}" title="Remove from the list">${ic("x")}</button></div>
    ${n.done ? "" : `<div class="faint pic-prompt">${esc(n.copy)}</div>`}</div>`;
  return `<div class="panel pad stack"><div class="row" style="gap:12px"><span class="role-ic big r-ui">${ic("image")}</span><div class="grow"><div class="h3">Pictures to make ${open ? `<span class="count-pill">${open}</span>` : ""}</div><div class="faint" style="font-size:12.5px">Press <b>Open in ChatGPT</b> — ChatGPT opens inside VYRON with the prompt filled in (log in the first time) → press <b>Enter</b> → <b>Download</b> the picture. VYRON saves it in the images folder with the right name and the team uses it.</div></div>${desktop ? `<button class="btn sm" data-act="picChat" title="Make any picture, e.g. a thumbnail — downloads go into the images folder">${ic("sparkle")}ChatGPT</button>` : ""}<button class="btn sm" data-act="picFolder">${ic("folder")}Open images folder</button></div>
    ${batch}${needs.length ? needs.map(row).join("") : `<div class="faint" style="font-size:12.5px">Nothing yet — the team adds pictures here while it builds your game.</div>`}${drop}</div>`;
}
VIEWS.blender = () => {
  const A = S.settings.autoApprove || {}, allOn = REV_KINDS.every(([k]) => A[k]);
  const R = S.reviews || [], pending = R.filter((r) => r.status === "pending"), done = R.filter((r) => r.status !== "pending");
  return `<div class="grid" style="grid-template-columns:minmax(0,1fr) minmax(0,1fr)">
    ${blenderPanel()}
    <div class="panel pad stack"><div class="row" style="gap:12px"><div class="ava" style="border-radius:10px">${ic("bolt")}</div><div class="grow"><div class="h3">Auto mode</div><div class="faint" style="font-size:12.5px">On: the team uploads it by itself. Off: it waits for your OK here.</div></div>
      <button class="btn ${allOn ? "" : "primary"}" data-act="revAuto" data-id="all" data-on="${!allOn}">${allOn ? "All manual" : "All auto"}</button></div>
      <div class="auto-grid">${REV_KINDS.map(([k, name, icon]) => `<div class="auto-item r-${REV_ROLE[k]}"><span class="agent-ic">${ic(icon)}</span><span class="grow"><b>${name}</b><span class="faint" style="display:block;font-size:11.5px">${A[k] ? "Uploads by itself" : "Asks you first"}</span></span><div class="toggle ${A[k] ? "on" : ""}" data-act="revAuto" data-id="${k}" data-on="${!A[k]}"></div></div>`).join("")}</div></div>
  </div>
  <div class="sp"></div>
  ${testModelPanel()}
  <div class="sp"></div>
  ${pictureListPanel()}
  <div class="sp"></div>
  <div class="row"><div class="h3 grow">Waiting for your OK ${pending.length ? `<span class="count-pill">${pending.length}</span>` : ""}</div></div><div class="sp" style="height:10px"></div>
  ${pending.length ? `<div class="rev-grid">${pending.map(reviewCard).join("")}</div>` : `<div class="panel">${empty("Nothing to check right now", "When the Builder & Modeler, UI Maker or Money Maker finishes something, a picture shows up here and they wait for your OK before it goes in the game.")}</div>`}
  ${done.length ? `<div class="sp"></div><div class="panel"><div class="panel-h"><h3>History</h3><div class="grow"></div><button class="btn sm ghost" data-act="revClear">Clear history</button></div>
    ${done.slice(0, 30).map((r) => `<div class="list-row"><span class="rev-thumb">${r.hasImage && ui.revImg[r.id] ? `<img src="${ui.revImg[r.id]}" alt="">` : ic(REV_KINDS.find((k) => k[0] === r.kind)?.[2] || "image")}</span><div class="grow" style="min-width:0"><div class="ell" style="font-weight:500">${esc(r.title)}</div><div class="faint ell" style="font-size:12px">${esc(REV_KINDS.find((k) => k[0] === r.kind)?.[1] || "")} · ${ago(r.decidedAt || r.at)}${r.feedback ? " · “" + esc(r.feedback) + "”" : ""}</div></div>
      <span class="chip ${r.status === "approved" ? "ok" : "warn"}">${r.status === "approved" ? (r.auto ? "Auto-uploaded" : "Approved") : "Changes asked"}</span></div>`).join("")}</div>` : ""}`;
};

/* ---------- Studio team (Co-Founder) ---------- */
const ROLE_ICON = { cofounder: "crown", builder: "cube", coder: "code", ui: "layout", money: "coin", sound: "music", animator: "run", debug: "bug" };
const ROLE_ORDER = ["cofounder", "builder", "coder", "ui", "money", "sound", "animator", "debug"];
/** Who's in the team: always the Co-Founder first, then the roles you added with + (and any role a team is using right now). */
/** Always in the team: the Co-Founder (leads) and the Builder & Modeler (makes every model in Blender). */
const ALWAYS = ["cofounder", "builder"];
function teamMembers(team) {
  const added = [...ALWAYS, ...(S.settings.teamRoles || [])];
  return ROLE_ORDER.filter((r) => S.roles[r] && (r === "cofounder" || added.includes(r) || S.claude.tasks.some((x) => x.role === r && (x.busy || x.queued)) || (team?.roles?.[r]?.enabled && ["building", "proposed"].includes(team.status)) || (team && (team.plan?.work?.[r] || []).length && team.roles?.[r]?.enabled)));
}
/* ---------- Game setup questions (after you describe your game) ---------- */
/** The steps: the map question only comes after picking the Studs look; its danger and worlds only for the escape map. */
function gsSteps() {
  const s = [["modelQuality"], ["feature", "featureQuality"], ["texture"]];
  if (ui.gs?.prefs.texture === "studs") s.push(["map", "hazard", "biomes"]);
  s.push(["systems"], ["mutations", "uiColors"], ["money"], ["team"]); // last: who's on your team
  return s;
}
/** Recommended helpers for most games (the Co-Founder and the Builder are always there). */
const REC_ROLES = ["coder", "ui", "animator"];
const gsRoles = () => ROLE_ORDER.filter((r) => !ALWAYS.includes(r) && S.roles[r]);
/** The quiz's last question: big tiles, one tap per role. */
function gsTeamStep() {
  const on = new Set(ui.gs.roles), all = gsRoles();
  const same = (list) => list.length === on.size && list.every((r) => on.has(r));
  const tile = (r, i, locked) => `<button style="--i:${i}" class="gs-opt gs-role ${locked || on.has(r) ? "on" : ""} ${locked ? "locked" : ""}" ${locked ? "disabled" : `data-act="gsRole" data-id="${r}" aria-pressed="${on.has(r)}"`}>${!locked && REC_ROLES.includes(r) ? '<em class="gs-rec">Recommended</em>' : ""}<span class="row" style="gap:8px;width:100%"><span class="role-ic big r-${r}">${ic(ROLE_ICON[r])}</span><span class="grow"></span>${locked || on.has(r) ? `<span class="gs-tick">${ic("check")}</span>` : ""}</span><b>${esc(S.roles[r].name)}</b><span>${esc(locked ? "Always on your team" : S.roles[r].short)}</span></button>`;
  const preset = (id, name, list) => `<button class="btn sm ${same(list) ? "primary" : ""}" data-act="gsRoles" data-id="${id}">${name}</button>`;
  return `<div class="quiz-q">Who do you want on your team?</div>
    <div class="quiz-hint">Tap to add or remove. Each one is its own Claude, so a bigger team works faster but uses more of your Claude usage. You can change your team at any time.</div>
    <div class="row wrap" style="gap:8px;margin:12px 0 16px">${preset("rec", "Recommended", REC_ROLES)}${preset("all", "Everyone", all)}${preset("none", "Just the basics", [])}</div>
    <div class="gs-opts team">${ALWAYS.map((r, i) => tile(r, i, true)).join("")}${all.map((r, i) => tile(r, i + ALWAYS.length, false)).join("")}</div>`;
}
/** On the look question: says what Studs does with the quality you picked. */
function gsStudsNote(P) {
  if (P.texture !== "studs") return "";
  const q = [P.modelQuality, P.featureQuality];
  const txt = q.some((x) => x === "low" || x === "medium") ? "Studs with Low or Medium quality gives a simpler version. Pick High on both quality questions for the full trained Studs style."
    : q.includes("max") ? "Max + Studs: the full trained Studs style with an insane amount of small extra details — still blocky and studded."
    : "High + Studs: the Builder uses the full trained Studs style.";
  return `<div class="gs-note">${ic("cube")}<span>${txt}</span></div>`;
}
const gsKeys = (step) => (gsSteps()[step] || []).filter((k) => (k !== "hazard" && k !== "biomes") || ui.gs.prefs.map === "escape");
const gsHas = (k, id) => { const v = ui.gs.prefs[k]; return Array.isArray(v) ? v.includes(id) : v === id; };
function gameSetupModal() {
  const G = S.gameSetup, g = ui.gs, steps = gsSteps(), keys = gsKeys(g.step), last = g.step === steps.length - 1;
  const opt = (k, o) => `<button class="gs-opt ${gsHas(k, o.id) ? "on" : ""} ${k === "money" && o.id === "overload" ? "hot" : ""}" data-act="gsPick" data-key="${k}" data-id="${o.id}">${G[k].rec === o.id ? '<em class="gs-rec">Recommended</em>' : ""}${k === "texture" ? `<span class="gs-swatch t-${o.id}"></span>` : k === "modelQuality" || k === "featureQuality" ? `<span class="gs-level l-${o.id}"><i></i><i></i><i></i><i></i><i></i></span>` : ""}<b>${esc(o.name)}</b><span>${esc(o.desc)}</span></button>`;
  const ready = gsReady(keys);
  // "Custom": don't like the choices? type your own answer in the box
  const custom = (k) => { const txt = g.prefs.custom?.[k] || ""; return `<div class="gs-opt gs-custom ${gsHas(k, "custom") ? "on" : ""}" data-custom-tile="${k}"><b>${ic("edit")}Custom</b><input class="input gs-custom-in" data-gs-custom="${k}" maxlength="300" placeholder="Type your own…" value="${esc(txt)}"></div>`; };
  const idea = g.text || (g.ideas.length ? `${g.ideas.length} picked idea${g.ideas.length > 1 ? "s" : ""}` : "");
  // A full-screen quiz: one step at a time, big tiles, progress on top, your idea as a reminder.
  const animate = ui.gsShown !== g.step; ui.gsShown = g.step;
  $("#modalRoot").innerHTML = `<div class="quiz ${animate ? "in" : ""}" role="dialog" aria-label="Set up your game">
    <div class="quiz-top"><div class="quiz-brand">${ic("crown")}<b>Set up your game</b></div><div class="quiz-steps">${steps.map((_, i) => `<i class="${i < g.step ? "done" : i === g.step ? "on" : ""}"></i>`).join("")}</div><span class="faint quiz-count">${g.step + 1} / ${steps.length}</span><button class="btn sm ghost icon" data-act="gsClose" title="Close (Esc)">${ic("x")}</button></div>
    <div class="quiz-body">
      ${idea ? `<div class="quiz-idea">${ic("sparkle")}<span class="ell">“${esc(idea)}”</span></div>` : ""}
      ${g.step === 0 ? `<div class="quiz-hint">A few quick questions so the team builds it the way you want. Skip anything you don't mind.</div>` : ""}
      ${keys.includes("team") ? gsTeamStep() : keys.map((k, qi) => `<div class="quiz-q ${qi ? "sub" : ""}">${esc(G[k].q)}${G[k].multi ? ` <span class="faint">— pick as many as you like</span>` : ""}</div><div class="gs-opts ${k === "feature" ? "chips" : /Quality$/.test(k) ? "levels" : ""}">${G[k].options.map((o, oi) => opt(k, o).replace('<button class="gs-opt', `<button style="--i:${oi}" class="gs-opt`)).join("")}${custom(k)}</div>`).join("")}
      ${keys.includes("texture") ? gsStudsNote(g.prefs) : ""}
      ${keys.includes("money") && ["lots", "overload"].includes(g.prefs.money) ? `<div class="gs-note">${ic("bell")}<span>Paid crates will show their odds before buying, and are hidden for players in countries where Roblox doesn't allow paid random items. Those are Roblox's own rules, so the game won't get taken down for them.</span></div>` : ""}
    </div>
    <div class="quiz-foot">${g.step ? `<button class="btn ghost" data-act="gsBack">← Back</button>` : `<span class="faint" style="font-size:12px">Tip: press <kbd>1</kbd>–<kbd>${Math.min(9, G[keys[0]].options.length)}</kbd> to pick, <kbd>Enter</kbd> for next</span>`}<div class="grow"></div>${keys.includes("team") ? "" : '<button class="btn ghost" data-act="gsSkip">Skip</button>'}<button class="btn primary quiz-next" data-act="gsNext" ${ready ? "" : "disabled"}>${last ? ic("crown") + "Plan it" : "Next →"}</button></div>
  </div>`;
}
/** A question is answered when something is picked — a custom answer counts once it has text. */
function gsReady(keys) {
  const g = ui.gs, has = (k, v) => (v === "custom" ? !!(g.prefs.custom?.[k] || "").trim() : !!v);
  return keys.every((k) => { if (k === "team") return true; const v = g.prefs[k]; return Array.isArray(v) ? v.length && v.every((x) => has(k, x)) : has(k, v); });
}
/** Typing in a "Custom" box picks it (no redraw, so the cursor stays put). */
document.addEventListener("input", (e) => {
  const k = e.target.dataset?.gsCustom;
  if (!k || !ui.gs) return;
  const P = ui.gs.prefs, txt = e.target.value;
  P.custom = { ...(P.custom || {}), [k]: txt };
  const multi = S.gameSetup[k]?.multi, on = !!txt.trim();
  if (multi) { const cur = new Set((P[k] || []).filter((x) => x !== "custom")); if (on) cur.add("custom"); P[k] = [...cur]; }
  else if (on) P[k] = "custom";
  else if (P[k] === "custom") delete P[k];
  const tile = e.target.closest(".gs-custom"); tile.classList.toggle("on", on);
  if (!multi && on) for (const b of document.querySelectorAll(`#modalRoot .gs-opt[data-key="${k}"]`)) b.classList.remove("on");
  const next = $("#modalRoot .quiz-next"); if (next) next.disabled = !gsReady(gsKeys(ui.gs.step));
});
document.addEventListener("click", (e) => { const t = e.target.closest?.("[data-custom-tile]"); if (t && e.target.tagName !== "INPUT") t.querySelector("input")?.focus(); });
/* Pictures dropped on the picture list: cut out and named by VYRON. Files dropped anywhere else never open in the window. */
document.addEventListener("dragover", (e) => { e.preventDefault(); const z = e.target.closest?.("[data-drop=pics]"); e.dataTransfer.dropEffect = z ? "copy" : "none"; });
document.addEventListener("drop", async (e) => {
  e.preventDefault();
  if (!e.target.closest?.("[data-drop=pics]")) return;
  for (const f of [...(e.dataTransfer.files || [])]) {
    if (f.size > 60e6) { toast(`${f.name} is too big`, "error"); continue; }
    const bytes = new Uint8Array(await f.arrayBuffer());
    let bin = ""; for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
    const r = await call("pictureDrop", f.name, btoa(bin)).catch(() => null);
    if (r) toast(`Saved ${r.saved.length} picture${r.saved.length === 1 ? "" : "s"}: ${r.saved.join(", ")}`);
  }
});
/** Quiz keys: 1–9 picks an answer of the first question on the screen, Enter = Next, Esc = close. */
document.addEventListener("keydown", (e) => {
  if (!$("#modalRoot .quiz")) return;
  if (e.target.dataset?.gsCustom !== undefined) { if (e.key === "Enter") { e.preventDefault(); const b = $("#modalRoot .quiz-next"); if (b && !b.disabled) ACT.gsNext(); } return; }
  if (e.target.closest?.("input,textarea,select")) return;
  const keys = gsKeys(ui.gs.step);
  if (keys[0] === "team" && /^[1-9]$/.test(e.key)) { const r = gsRoles()[Number(e.key) - 1]; if (r) { e.preventDefault(); ACT.gsRole({ dataset: { id: r } }); } return; }
  if (/^[1-9]$/.test(e.key)) { const o = S.gameSetup[keys[0]]?.options[Number(e.key) - 1]; if (o) { e.preventDefault(); ACT.gsPick({ dataset: { key: keys[0], id: o.id } }); } }
  else if (e.key === "Enter") { const b = $("#modalRoot .quiz-next"); if (b && !b.disabled) { e.preventDefault(); ACT.gsNext(); } }
});
/** The chosen game settings as small tags on the plan. */
function prefTags(p) {
  const G = S.gameSetup; if (!G || !p) return "";
  const own = (k) => `“${String(p.custom?.[k] || "").slice(0, 40)}${String(p.custom?.[k] || "").length > 40 ? "…" : ""}”`;
  const name = (k) => (p[k] === "custom" ? own(k) : G[k]?.options.find((o) => o.id === p[k])?.name);
  const tags = [p.modelQuality && "Models: " + name("modelQuality"), p.feature && p.feature !== "auto" && name("feature") + (p.featureQuality ? ": " + name("featureQuality") : ""), p.feature === "auto" && p.featureQuality && "Main feature: " + name("featureQuality"), p.texture && "Look: " + name("texture"), p.map && "Map: " + name("map"), p.hazard && "Chased by: " + name("hazard"), p.biomes?.length && "Worlds: " + p.biomes.map((b) => (b === "custom" ? own("biomes") : G.biomes?.options.find((o) => o.id === b)?.name)).filter(Boolean).join(", "), p.systems?.length && "Menus: " + p.systems.map((x) => (x === "custom" ? own("systems") : G.systems?.options.find((o) => o.id === x)?.name)).filter(Boolean).join(", "), p.mutations && "Versions: " + name("mutations"), p.uiColors && "Menu colours: " + name("uiColors"), p.money && "Robux: " + name("money")].filter(Boolean);
  return tags.length ? `<div class="row wrap" style="gap:6px;margin-top:8px">${tags.map((t) => `<span class="tag gs-tag">${esc(t)}</span>`).join("")}</div>` : "";
}

/** "+" in the Team list: pick which roles are in the team. */
function teamPickModal() {
  const added = new Set(S.settings.teamRoles || []);
  const body = `<div class="stack" style="gap:8px"><div class="muted" style="font-size:13px">The Co-Founder and the Builder &amp; Modeler are always there. Add the roles you want — each is its own Claude, so fewer roles use less of your Claude usage.</div>
    <div class="role-pick on locked"><span class="role-ic r-cofounder">${ic("crown")}</span><div class="grow"><b>Co-Founder</b><div class="faint" style="font-size:12px">${esc(S.roles.cofounder.short)} · always in the team</div></div>${ic("check")}</div>
    <div class="role-pick on locked"><span class="role-ic r-builder">${ic("cube")}</span><div class="grow"><b>Builder &amp; Modeler</b><div class="faint" style="font-size:12px">Makes every model in Blender so it all looks good · always in the team</div></div>${ic("check")}</div>
    ${ROLE_ORDER.filter((r) => !ALWAYS.includes(r) && S.roles[r]).map((r) => `<label class="role-pick ${added.has(r) ? "on" : ""}"><input type="checkbox" data-role-pick="${r}" ${added.has(r) ? "checked" : ""}><span class="role-ic r-${r}">${ic(ROLE_ICON[r])}</span><div class="grow"><b>${esc(S.roles[r].name)}</b><div class="faint" style="font-size:12px">${esc(S.roles[r].short)}</div></div><span class="check-box"></span></label>`).join("")}</div>`;
  modal("Your team", body, `<button class="btn ghost" data-act="teamPickAll">Add all</button><div class="grow"></div><button class="btn" data-act="closeModal">Cancel</button><button class="btn primary" data-act="teamPickSave">${ic("check")}Save team</button>`);
}
const STATE_DOT = { stopped: "error", working: "working", waiting: "connecting", done: "connected", problem: "error", off: "unknown", "not started": "unknown", ready: "unknown" };
function roleSwitch(team, r) {
  const ro = team.roles[r];
  return `<div class="role-row ${ro.enabled ? "" : "off"}"><span class="role-ic r-${r}">${ic(ROLE_ICON[r])}</span><div class="grow" style="min-width:0"><b>${esc(S.roles[r].name)}</b><div class="faint ell" style="font-size:11.5px">${["building", "done", "stopped"].includes(team.status) ? `<span class="dot ${STATE_DOT[ro.state] || "unknown"}" style="display:inline-block;width:6px;height:6px;margin-right:5px"></span>${esc(ro.state)}` : esc(S.roles[r].short)}</div></div>
    ${ro.taskId ? `<button class="btn sm ghost" data-act="openTask" data-id="${ro.taskId}">Chat</button>` : ""}<div class="toggle ${ro.enabled ? "on" : ""}" data-act="teamRole" data-id="${team.id}" data-role="${r}" data-on="${!ro.enabled}" title="Switch ${esc(S.roles[r].name)} ${ro.enabled ? "off" : "on"}"></div></div>`;
}
function teamCard(t) {
  const P = t.plan;
  const head = `<div class="row" style="gap:10px"><span class="role-ic r-cofounder">${ic("crown")}</span><div class="grow" style="min-width:0"><b style="font:600 15px var(--f-head)">${esc(P?.title || "New game plan")}</b><div class="faint ell" style="font-size:12px">${esc({ planning: "The Co-Founder is planning…", revising: "The Co-Founder is changing the plan…", proposed: "Plan ready — accept it or ask for changes", building: t.phase === "map" ? "Building the full map first — the others start when it's finished" : "The team is building", stopped: "Stopped by you — nothing made so far was deleted", failed: "Something went wrong", done: "Done" }[t.status] || t.status)}</div></div>
    ${t.status === "building" ? estopBtn() : ""}${t.cofounderTaskId ? `<button class="btn sm ghost" data-act="openTask" data-id="${t.cofounderTaskId}">Co-Founder chat</button>` : ""}<button class="btn sm ghost danger icon" data-act="teamDiscard" data-id="${t.id}" title="Remove this plan (stops its team)">${ic("trash")}</button></div>`;
  if (t.status === "planning" || t.status === "revising") return `<div class="panel pad team-card">${head}<div class="row" style="margin-top:12px"><span class="spinner"></span><span class="faint" style="font-size:12.5px">Reading your idea and writing a plan for every role. This takes a minute or two.</span></div></div>`;
  const change = `<div class="row" style="margin-top:12px;gap:8px"><input class="input grow" id="cfChange-${t.id}" placeholder="Want something different? e.g. “make it a horror game, fewer gamepasses”"><button class="btn" data-act="teamRevise" data-id="${t.id}">Change</button>${t.status === "proposed" ? `<button class="btn primary" data-act="teamAccept" data-id="${t.id}">${ic("check")}Accept &amp; start building</button>` : ""}</div>`;
  if (t.status === "failed" || !P) return `<div class="panel pad team-card">${head}<div class="faint" style="margin-top:10px;color:var(--bad)">${esc(t.error || "No plan yet.")}</div>${change}</div>`;
  const jobs = (r) => (P.work[r] || []).map((w) => `<li><b>${esc(w.title)}</b>${w.map ? ' <span class="tag">Map</span>' : ""}<span class="faint"> — ${esc(w.details)}</span></li>`).join("") || '<li class="faint">No jobs</li>';
  return `<div class="panel pad team-card">${head}
    <div class="muted" style="font-size:13px;margin-top:10px">${esc(P.summary)}</div>${prefTags(t.prefs)}
    ${P.features.length ? `<div class="row wrap" style="gap:6px;margin-top:10px">${P.features.map((f) => `<span class="tag">${esc(f)}</span>`).join("")}</div>` : ""}
    <div class="team-grid">${ROLE_ORDER.filter((r) => r === "cofounder" || t.roles[r]?.enabled || t.roles[r]?.taskId || (P.work[r] || []).length).map((r) => `<div class="team-col">${roleSwitch(t, r)}${r === "cofounder" ? '<div class="faint" style="font-size:12px;margin-top:6px">Directs everyone, checks their work and does the final play test.</div>' : `<ul class="jobs">${jobs(r)}</ul>`}</div>`).join("")}</div>
    ${t.status === "building" && t.phase === "map" ? `<div class="row" style="margin-top:12px;gap:10px"><span class="faint grow" style="font-size:12.5px">When the Builder finishes the map, everyone else starts by themselves. Is the map good already, or did you import it yourself?</span><button class="btn sm" data-act="teamMapDone" data-id="${t.id}">${ic("check")}The map is ready — start the others</button></div>` : ""}
    ${t.status === "stopped" ? `<div class="row" style="margin-top:12px;gap:8px"><input class="input grow" id="cfResume-${t.id}" placeholder="What should be different? (optional) e.g. “no big walls, make the pets better”"><button class="btn primary" data-act="teamResume" data-id="${t.id}">${ic("play")}Continue</button></div><div class="faint" style="font-size:12px;margin-top:8px">Everything the team made is still in Studio and Blender. Continue with your wish, switch roles on or off first, or remove the plan with the bin.</div>` : t.status === "proposed" || t.status === "failed" ? change : `<div class="faint" style="font-size:12px;margin-top:10px">Turn a role off to stop it; turn it on again to let it continue. Each role is its own Claude, and more roles at once use your Claude usage faster.</div>`}</div>`;
}
function teamPanel() {
  const teams = S.teams || [];
  const n = S.ideas.picked.length;
  return `<div class="panel pad stack cofounder-box"><div class="row" style="gap:12px"><span class="role-ic r-cofounder big">${ic("crown")}</span><div class="grow"><div class="h3">Ask the Co-Founder</div><div class="faint" style="font-size:12.5px">Say your idea and answer a few quick questions. Nothing is built until you press Accept.</div></div></div>
    <div class="row wrap team-chips" style="gap:6px">${teamMembers(null).map((r) => `<button class="team-chip r-${r}" data-act="teamPick" title="Change your team">${ic(ROLE_ICON[r])}${esc(S.roles[r].name)}</button>`).join("")}<button class="team-chip add" data-act="teamPick" title="Add or remove roles — any time">${ic("plus")}Change team</button></div>
    <div class="row" style="gap:8px"><input class="input grow" id="cfIdea" placeholder="e.g. a brainrot pet simulator with trading and a lava obby"><button class="btn primary" data-act="teamPlan">${ic("crown")}Plan it${n ? ` (+${n} picked)` : ""}</button></div></div>
    ${teams.map(teamCard).join("")}<div class="sp" style="height:14px"></div>`;
}

/* ---------- Ideas ---------- */
VIEWS.ideas = () => {
  const P = picked();
  const tabs = `<div class="seg">${[["library", `Library (${IDEAS.length})`], ["custom", `Custom (${S.ideas.custom.length})`], ["picked", `Picked (${P.size})`]].map(([k, l]) => `<button class="${ui.ideaTab === k ? "on" : ""}" data-act="ideaTab" data-id="${k}">${l}</button>`).join("")}</div>`;
  const card = (i) => `<div class="panel pad idea ${P.has(i.id) ? "on" : ""}" data-act="toggleIdea" data-id="${esc(i.id)}">
      <div class="row" style="align-items:flex-start"><span class="check ${P.has(i.id) ? "on" : ""}"></span><div class="grow" style="min-width:0"><b style="font:600 14px var(--f-head)">${esc(i.title)}</b><div><span class="tag">${esc(i.category)}</span></div></div>
      ${i.custom ? `<button class="btn sm ghost danger icon" data-act="removeIdea" data-id="${esc(i.id)}" title="Delete">${ic("trash")}</button>` : ""}</div>
      <div class="muted" style="font-size:12.5px;margin-top:8px">${esc(i.pitch)}</div>
      ${i.features ? `<div class="faint" style="font-size:11.5px;margin-top:6px">${esc(i.features)}</div>` : ""}</div>`;
  let body;
  if (ui.ideaTab === "custom") {
    body = `<div class="grid" style="grid-template-columns:minmax(0,1fr) minmax(0,1.2fr)">
      <div class="panel pad stack" style="align-self:start"><div class="h3">Your own idea</div>
        <label class="field"><span>Name</span><input class="input" id="ciTitle" placeholder="e.g. Cat Cafe Wars"></label>
        <label class="field"><span>Describe the game</span><textarea class="input" id="ciPitch" style="min-height:150px" placeholder="What do players do? What's fun about it? How does it make Robux?"></textarea></label>
        <label class="field"><span>Key features (optional)</span><input class="input" id="ciFeat" placeholder="e.g. trading, rebirths, pets, daily rewards"></label>
        <div class="row"><button class="btn" data-act="saveIdea">Save idea</button><div class="grow"></div><button class="btn primary" data-act="saveIdeaBuild">${ic("claude")}Save &amp; build with Claude</button></div></div>
      <div class="cards" style="grid-template-columns:1fr;align-content:start">${S.ideas.custom.map(card).join("") || `<div class="panel">${empty("No ideas of your own yet", "Write one on the left. It's saved here so you can build it any time.")}</div>`}</div></div>`;
  } else {
    const q = ui.ideaQ.toLowerCase();
    const pool = ui.ideaTab === "picked" ? allIdeas().filter((i) => P.has(i.id)) : IDEAS;
    const list = pool.filter((i) => (ui.ideaTab === "picked" || ui.ideaCat === "All" || i.category === ui.ideaCat) && (!q || (i.title + i.pitch + i.features + i.category).toLowerCase().includes(q)));
    const cats = ui.ideaTab === "library" ? `<div class="row wrap" style="gap:6px">${["All", ...S.ideas.categories].map((c) => `<button class="btn sm ${ui.ideaCat === c ? "primary" : "ghost"}" data-act="ideaCat" data-id="${esc(c)}">${esc(c)} <span class="faint" style="margin-left:4px">${c === "All" ? IDEAS.length : IDEAS.filter((i) => i.category === c).length}</span></button>`).join("")}</div><div class="sp" style="height:12px"></div>` : "";
    body = `${cats}<div class="cards" style="grid-template-columns:repeat(auto-fill,minmax(270px,1fr))">${list.map(card).join("") || `<div class="panel">${empty(ui.ideaTab === "picked" ? "Nothing picked yet" : "No ideas match", ui.ideaTab === "picked" ? "Click ideas in the Library to pick them." : "Try another search.")}</div>`}</div>`;
  }
  return `${teamPanel()}<div class="row">${tabs}<div class="grow"></div>${ui.ideaTab !== "custom" ? `<div class="search" style="width:280px">${ic("search")}<input class="input" id="ideaSearch" placeholder="Search ideas" value="${esc(ui.ideaQ)}"></div>` : ""}</div>
    <div class="sp" style="height:14px"></div>${body}<div style="height:90px"></div>
    ${P.size ? `<div class="pickbar panel"><b>${P.size} picked</b><span class="faint ell" style="max-width:340px;font-size:12px">${esc(allIdeas().filter((i) => P.has(i.id)).map((i) => i.title).join(", "))}</span><button class="btn sm ghost" data-act="clearPicked">Clear</button>
      <input class="input grow" id="ideaExtra" placeholder="Extra wishes (optional), e.g. make it multiplayer with trading"><button class="btn primary" data-act="buildIdeas">${ic("claude")}Build with Claude</button></div>` : ""}`;
};

/* ---------- Projects & Studio ---------- */
VIEWS.projects = () => {
  const st = S.studio;
  const p = activeProject();
  return `<div class="grid" style="grid-template-columns:minmax(0,1.5fr) minmax(0,1fr)">
    <div><div class="row"><div class="h3 grow">Projects</div><button class="btn primary" data-act="addProject">${ic("plus")}Add project</button></div><div class="sp" style="height:12px"></div>
      <div class="cards" style="grid-template-columns:repeat(auto-fill,minmax(320px,1fr))">${S.projects.map((x) => `<div class="panel pad" style="${x.id === S.activeProjectId ? "border-color:var(--border-2);box-shadow:var(--hl),var(--shadow),var(--glow)" : ""}">
        <div class="row" style="align-items:flex-start;gap:14px">${gameIcon(x, "md")}<div class="grow" style="min-width:0"><div class="row"><b class="ell" style="font:600 15px var(--f-head)">${esc(x.game?.name || x.name)}</b>${x.id === S.activeProjectId ? '<span class="chip ok">Active</span>' : ""}</div>
          <div class="kv" style="margin-top:4px">${x.placeId ? `<span>Place <b>${esc(x.placeId)}</b></span>` : "<span>Not published</span>"}</div>
          <div class="faint ell mono" style="margin-top:4px">${esc(x.rojoDir || "No folder (Claude works in Studio)")}</div>
          <div class="row wrap" style="margin-top:8px"><span class="chip ${x.studioConnected ? "ok" : ""}"><span class="dot ${x.studioConnected ? "connected" : "unknown"}"></span>${x.studioConnected ? "Open in Studio" : "Not open in Studio"}</span></div>
          ${x.gameError ? `<div class="faint" style="font-size:12px;margin-top:6px">${esc(x.gameError)}</div>` : ""}</div></div>
        <div class="row" style="margin-top:14px">${x.id === S.activeProjectId ? "" : `<button class="btn sm primary" data-act="setProject" data-id="${x.id}">Make active</button>`}<button class="btn sm" data-act="editProject" data-id="${x.id}">${ic("edit")}Edit</button><button class="btn sm" data-act="refreshGame" data-id="${x.id}">${ic("refresh")}Game info</button><div class="grow"></div><button class="btn sm ghost danger icon" data-act="removeProject" data-id="${x.id}">${ic("trash")}</button></div>
      </div>`).join("") || `<div class="panel">${empty("No projects yet", "Add your Roblox game, or make one from an open Studio window.")}</div>`}</div></div>
    <div class="stack" style="gap:16px">
      <div class="panel"><div class="panel-h"><h3>Roblox Studio</h3><div class="grow"></div><span class="chip ${st.status === "connected" ? "ok" : st.status === "error" ? "bad" : ""}"><span class="dot ${st.status}"></span>${esc(st.status)}</span></div>
        <div class="panel-b stack">
          ${st.status !== "connected" ? `<div class="muted" style="font-size:13px">${esc(S.studioError || st.error || "Not connected yet.")}</div><div><button class="btn primary" data-act="connectStudio">${ic("link")}Connect to Studio</button></div>`
          : `<div class="row"><div class="muted grow" style="font-size:13px">${S.studios.length ? `${S.studios.length} Studio window${S.studios.length > 1 ? "s" : ""} open` : esc(S.studioError || "No Studio window found.")}</div><button class="btn sm" data-act="detectStudios">${ic("refresh")}Detect</button></div>
             ${S.studios.map((w) => { const linked = S.projects.find((x) => x.studio?.id === w.id); return `<div class="mini-proj" style="cursor:default"><div class="gicon sm"><div class="fallback">${esc(initials(w.name))}</div></div><div class="grow" style="min-width:0"><div class="ell" style="font-weight:600;font-size:13px">${esc(w.name)}</div><div class="faint" style="font-size:11.5px">${esc(w.mode || "")}${w.placeId ? " · Place " + esc(w.placeId) : " · not published"}</div></div>${linked ? `<span class="chip ok">${esc(linked.game?.name || linked.name)}</span>` : `${p ? `<button class="btn sm" data-act="linkStudio" data-id="${esc(w.id)}">Link</button>` : ""}<button class="btn sm" data-act="projectFromStudio" data-id="${esc(w.id)}">New project</button>`}</div>`; }).join("")}`}
        </div></div>
      <div class="panel pad"><div class="h3" style="margin-bottom:8px">How it works</div>
        <div class="muted" style="font-size:12.5px;line-height:1.7">Open your place in <b>Roblox Studio</b> and turn on its AI / MCP connection (Assistant settings). Claude then builds right in that window: scripts, parts, UI and play tests. If a project has a folder (e.g. Rojo), Claude can also edit the files there.</div></div>
    </div></div>`;
};

/* ---------- revenue ---------- */
const rbx = (n) => `<span class="rbx">${ic("revenue")}${Math.round(n || 0).toLocaleString()}</span>`;
const shortDate = (iso) => new Date(iso).toLocaleDateString([], { month: "short", day: "numeric", timeZone: "UTC" });

/** Single-series chart (bars or line). Hover shows date + value. */
function chart(points, { kind = "bar", unit = "", fmt = (v) => Math.round(v).toLocaleString(), height = 150 } = {}) {
  if (!points.length) return `<div class="empty" style="padding:18px">No data yet</div>`;
  const W = 640, H = height, L = 40, R = 6, T = 10, Bt = 22;
  const max = Math.max(1, ...points.map((p) => p.value));
  const nice = (() => { const e = 10 ** Math.floor(Math.log10(max)); return Math.ceil(max / e) * e; })();
  const x = (i) => L + (points.length === 1 ? (W - L - R) / 2 : (i * (W - L - R)) / (points.length - (kind === "bar" ? 0 : 1)));
  const y = (v) => T + (H - T - Bt) * (1 - v / nice);
  const grid = [0, 0.5, 1].map((f) => `<line x1="${L}" x2="${W - R}" y1="${y(nice * f)}" y2="${y(nice * f)}" class="grid"/><text x="${L - 6}" y="${y(nice * f) + 4}" text-anchor="end" class="axis">${esc(fmt(nice * f))}</text>`).join("");
  const step = (W - L - R) / points.length;
  let marks = "";
  if (kind === "bar") {
    const bw = Math.max(2, step - 2);
    marks = points.map((p, i) => { const h = Math.max(p.value > 0 ? 2 : 0, (H - T - Bt) * (p.value / nice)); const bx = L + i * step + 1; const r = Math.min(4, bw / 2, h);
      return `<g class="hit" data-tip="${esc(shortDate(p.time))}: ${esc(fmt(p.value))}${esc(unit)}"><rect x="${L + i * step}" y="${T}" width="${step}" height="${H - T - Bt}" fill="transparent"/>${h ? `<path class="bar" d="M${bx},${y(0)} v${-(h - r)} q0,${-r} ${r},${-r} h${bw - 2 * r} q${r},0 ${r},${r} v${h - r} z"/>` : ""}</g>`; }).join("");
  } else {
    const d = points.map((p, i) => `${i ? "L" : "M"}${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join(" ");
    marks = `<path class="line" d="${d}"/>` + points.map((p, i) => `<g class="hit" data-tip="${esc(shortDate(p.time))}: ${esc(fmt(p.value))}${esc(unit)}"><rect x="${x(i) - step / 2}" y="${T}" width="${step}" height="${H - T - Bt}" fill="transparent"/><circle class="pt" cx="${x(i)}" cy="${y(p.value)}" r="4"/></g>`).join("");
  }
  const lbl = (i) => `<text x="${kind === "bar" ? L + i * step + step / 2 : x(i)}" y="${H - 6}" text-anchor="${i === 0 ? "start" : "end"}" class="axis">${esc(shortDate(points[i].time))}</text>`;
  return `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img">${grid}<line x1="${L}" x2="${W - R}" y1="${y(0)}" y2="${y(0)}" class="base"/>${marks}${lbl(0)}${points.length > 1 ? lbl(points.length - 1) : ""}</svg>`;
}

VIEWS.revenue = () => {
  const R = S.revenue;
  const a = R.account;
  const sm = R.summary;
  const tf = ui.revTf || "month";
  const frame = sm?.[tf];
  const head = `<div class="row"><div class="grow muted" style="font-size:12.5px">${R.refreshedAt ? "Updated " + ago(R.refreshedAt) + " · refreshes every 10 minutes" : ""}</div>${R.busy ? '<span class="chip"><span class="spinner"></span>Refreshing…</span>' : `<button class="btn sm" data-act="refreshRevenue" ${a || R.hasApiKey ? "" : "disabled"}>${ic("refresh")}Refresh</button>`}</div><div class="sp" style="height:12px"></div>`;

  const account = !a ? `<div class="panel game-card"><div class="gicon md"><div class="fallback">${ic("revenue").replace("<svg", '<svg style="width:28px;height:28px"')}</div></div><div class="grow stack" style="gap:8px"><h2 style="font:600 19px var(--f-head)">Link your Roblox account</h2>
      <div class="muted" style="font-size:13px;max-width:640px">See your Robux balance, pending Robux and earnings here. You sign in on <b>roblox.com</b> in a separate window — VYRON never sees your password. The sign-in stays encrypted on this PC and is only used to talk to roblox.com. Unlink any time to sign out.</div>
      <div class="row">${R.canLink ? `<button class="btn primary" data-act="linkRoblox">${ic("link")}Sign in with Roblox</button>` : '<span class="chip warn">Linking works in the desktop app</span>'}</div></div></div>`
    : `<div class="panel game-card"><div class="gicon md">${a.avatarUrl ? `<img src="${esc(a.avatarUrl)}" alt="">` : `<div class="fallback">${esc(initials(a.displayName))}</div>`}</div>
      <div class="grow stack" style="gap:6px;min-width:0"><div class="label">Linked Roblox account</div><h2 class="ell" style="font:600 20px var(--f-head)">${esc(a.displayName)} <span class="faint" style="font-size:14px;font-weight:500">@${esc(a.name)}</span></h2>
        <div class="row wrap">${a.expired ? `<span class="chip bad">Sign-in expired</span><button class="btn sm primary" data-act="linkRoblox">Sign in again</button>` : '<span class="chip ok"><span class="dot connected"></span>Linked</span>'}<span class="faint" style="font-size:12px">User ID ${esc(a.userId)} · linked ${ago(a.linkedAt)}</span></div>
        ${R.summaryError && !a.expired ? `<div class="faint" style="font-size:12.5px">${esc(R.summaryError)}</div>` : ""}</div>
      <button class="btn sm ghost danger" data-act="unlinkRoblox">Unlink &amp; sign out</button></div>`;

  const tiles = sm ? `<div class="grid g4">
      <div class="panel stat"><div class="label">Robux balance</div><div class="n">${rbx(sm.balance)}</div><div class="d">≈ ${kr(sm.balance)} at the DevEx rate</div></div>
      <div class="panel stat"><div class="label">Pending Robux</div><div class="n">${rbx(sm.pending)}</div><div class="d">≈ ${kr(sm.pending)} · on hold before payout</div></div>
      <div class="panel stat"><div class="label">Sales today</div><div class="n">${rbx(sm.day.sales)}</div><div class="d">≈ ${kr(sm.day.sales)} · ${rbx(sm.week.sales)} this week</div></div>
      <div class="panel stat"><div class="label">Incoming this month</div><div class="n">${rbx(sm.month.incoming)}</div><div class="d">≈ ${kr(sm.month.incoming)} · ${rbx(sm.month.outgoing)} spent</div></div></div><div class="sp"></div>` : "";

  const lines = (out) => frame.lines.filter((l) => !!l.outgoing === out);
  const breakdown = sm ? `<div class="grid" style="grid-template-columns:minmax(0,1fr) minmax(0,1fr)">
    <div class="panel"><div class="panel-h"><h3>Summary</h3><div class="grow"></div><div class="seg">${[["day", "Day"], ["week", "Week"], ["month", "Month"], ["year", "Year"]].map(([k, l]) => `<button class="${tf === k ? "on" : ""}" data-act="revTf" data-id="${k}">${l}</button>`).join("")}</div></div>
      <div class="list-row"><b class="grow" style="font-weight:600">Incoming Robux</b></div>
      ${lines(false).map((l) => `<div class="list-row"><span class="grow muted">${esc(l.label)}</span>${rbx(l.value)}</div>`).join("") || '<div class="list-row"><span class="faint">Nothing in this period</span></div>'}
      <div class="list-row"><b class="grow" style="font-weight:600">Total</b><b>${rbx(frame.incoming)}</b></div>
      <div class="list-row"><b class="grow" style="font-weight:600">Outgoing Robux</b></div>
      ${lines(true).map((l) => `<div class="list-row"><span class="grow muted">${esc(l.label)}</span>−${rbx(l.value)}</div>`).join("") || '<div class="list-row"><span class="faint">Nothing in this period</span></div>'}
      <div class="list-row"><b class="grow" style="font-weight:600">Total</b><b>−${rbx(frame.outgoing)}</b></div></div>
    <div class="panel"><div class="panel-h"><h3>Pending Robux over time</h3></div><div class="panel-b">${R.history.length > 1 ? chart(R.history.map((h) => ({ time: h.date + "T00:00:00Z", value: h.pending })), { kind: "line", unit: " R$" }) : `<div class="empty"><b>Building up</b>VYRON records your pending Robux once a day while it runs, so this chart fills in over the coming days.</div>`}</div></div>
  </div><div class="sp"></div>` : "";

  const keyCard = !R.hasApiKey ? `<div class="panel pad stack"><div class="row"><span style="width:18px;height:18px">${ic("key")}</span><div class="h3 grow">Daily revenue per game (official Roblox Analytics)</div></div>
      <div class="muted" style="font-size:13px;line-height:1.7">To see each game's daily revenue, active users, playtime and retention, add an Open Cloud API key:<br>
      1. Open <b>create.roblox.com → Open Cloud → API Keys</b> and click <b>Create API Key</b>.<br>
      2. Under Access Permissions add <b>universe.analytics</b> → <b>Read</b>, and select your experiences.<br>
      3. Copy the key and paste it here. It is stored encrypted and never shown again.</div>
      <div class="row"><input class="input" type="password" id="rbxKey" placeholder="Paste Open Cloud API key" autocomplete="off"><button class="btn primary" data-act="saveRbxKey">Save key</button></div></div>`
    : "";
  const games = R.games;
  const keyErr = Object.values(R.analytics).find((m) => /rejected/.test(m.fatal || ""));
  const gameCards = R.hasApiKey ? `<div class="row"><div class="h3 grow">Game revenue · last 30 days</div><button class="btn sm ghost" data-act="clearRbxKey">${ic("key")}${keyErr ? "Replace API key" : "Remove API key"}</button></div><div class="sp" style="height:12px"></div>
    ${keyErr ? `<div class="panel pad row" style="border-color:rgba(245,143,143,.35);margin-bottom:14px"><span class="dot error"></span><div class="grow"><b>Roblox rejected the Open Cloud API key.</b><div class="muted" style="font-size:12.5px">Check that you copied the whole key and that it hasn't expired, then remove it and paste it again.</div></div></div>` : ""}
    ${games.length ? `<div class="stack" style="gap:14px">${games.map((g) => {
      const m = R.analytics[g.universeId];
      const rev = m?.series?.revenue || [];
      const total = rev.reduce((s, p) => s + p.value, 0);
      const lastFull = rev.length > 1 ? rev[rev.length - 2] : rev[0];
      const latest = (k) => { const s = m?.series?.[k] || []; return s.length ? s[s.length - (s.length > 1 ? 2 : 1)].value : null; };
      return `<div class="panel"><div class="panel-h">${gameIcon({ id: g.universeId, name: g.name, game: { name: g.name, iconUrl: g.iconUrl } }, "sm")}<div class="grow" style="min-width:0"><h3 class="ell">${esc(g.name)}</h3><div class="faint" style="font-size:12px">Universe ${esc(g.universeId)}${g.projectId ? " · VYRON project" : ""}</div></div>
        ${m && !m.fatal ? `<div style="text-align:right"><div class="label">30-day revenue</div><div style="font:600 18px var(--f-head)">${rbx(total)}</div><div class="faint" style="font-size:11.5px">≈ ${kr(total)}</div></div>` : ""}</div>
        <div class="panel-b">${!m ? `<div class="row faint" style="font-size:12.5px">${R.busy && !keyErr ? '<span class="spinner"></span>Loading analytics…' : keyErr ? "Waiting for a working API key." : "Not loaded yet — click Refresh."}</div>`
          : m.fatal ? `<div class="chip bad" style="height:auto;padding:8px 10px;white-space:normal;border-radius:10px">${esc(m.fatal)}</div>`
          : `<div class="grid g4" style="gap:10px;margin-bottom:12px">
              <div><div class="label">Revenue (last full day)</div><div style="font:600 16px var(--f-head);margin-top:4px">${lastFull ? rbx(lastFull.value) : "—"}</div><div class="faint" style="font-size:11.5px">${lastFull ? shortDate(lastFull.time) : ""}</div></div>
              <div><div class="label">Daily active users</div><div style="font:600 16px var(--f-head);margin-top:4px">${latest("dau") != null ? Math.round(latest("dau")).toLocaleString() : "—"}</div></div>
              <div><div class="label">Avg playtime / user</div><div style="font:600 16px var(--f-head);margin-top:4px">${latest("playtime") != null ? latest("playtime").toFixed(1) + " min" : "—"}</div></div>
              <div><div class="label">Day 1 retention</div><div style="font:600 16px var(--f-head);margin-top:4px">${latest("d1") != null ? (latest("d1") * (latest("d1") <= 1 ? 100 : 1)).toFixed(1) + "%" : "—"}</div></div></div>
            ${chart(rev, { kind: "bar", unit: " R$" })}
            ${Object.keys(m.errors || {}).length ? `<div class="faint" style="font-size:11.5px;margin-top:8px">Some metrics unavailable: ${esc(Object.entries(m.errors).map(([k, v]) => k + " (" + v + ")").join(", "))}</div>` : ""}`}</div></div>`; }).join("")}</div>`
      : `<div class="panel">${empty("No games to show", "Link your Roblox account, or add a project with a Place ID on the Projects page.")}</div>`}` : "";

  return head + account + `<div class="sp"></div>` + tiles + devexPanel() + breakdown + keyCard + gameCards;
};

/** DevEx value in Danish kroner, from the official sources. */
function devexPanel() {
  const x = S.rates, sm = S.revenue.summary;
  const min = x?.minRobux || 30000;
  const bal = sm?.balance || 0;
  const calc = Number(ui.calcRobux || 0);
  const pct = Math.min(1, bal / min);
  return `<div class="panel"><div class="panel-h"><h3>DevEx in Danish kroner</h3><span class="faint" style="font-size:12px">What your earned Robux are worth if you cash out with the Developer Exchange</span><div class="grow"></div><button class="btn sm" data-act="refreshRates">${ic("refresh")}Update rates</button></div>
    <div class="panel-b">
      ${!x ? `<div class="faint">Loading the official rates…</div>` : `<div class="grid g4" style="gap:12px">
        <div><div class="label">1 Robux</div><div style="font:600 18px var(--f-head);margin-top:4px">${x.dkkPerRobux.toLocaleString("da-DK", { maximumFractionDigits: 4 })} kr.</div><div class="faint" style="font-size:11.5px">$${x.usdPerRobux} × ${x.dkkPerUsd.toFixed(4)} kr/$</div></div>
        <div><div class="label">1,000 Robux</div><div style="font:600 18px var(--f-head);margin-top:4px">${kr(1000)}</div></div>
        <div><div class="label">Cash-out minimum</div><div style="font:600 18px var(--f-head);margin-top:4px">${rbx(min)}</div><div class="faint" style="font-size:11.5px">= ${kr(min)}</div></div>
        <div><div class="label">Your balance</div><div style="font:600 18px var(--f-head);margin-top:4px">${sm ? kr(bal) : "—"}</div><div class="faint" style="font-size:11.5px">${sm ? (bal >= min ? "Enough to cash out" : `${(min - bal).toLocaleString()} R$ to go`) : "Link Roblox to see it"}</div></div></div>
        ${sm ? `<div style="margin-top:14px"><div class="bar ${bal >= min ? "" : "live"}"><i style="width:${(pct * 100).toFixed(1)}%"></i></div></div>` : ""}
        <div class="row" style="margin-top:16px;gap:10px"><span class="grow muted" style="font-size:13px">Calculator</span><input class="input" id="calcRobux" type="number" min="0" step="1000" placeholder="Robux" style="width:160px" value="${calc || ""}"><span style="font:600 16px var(--f-head);min-width:130px;text-align:right" id="calcOut">${calc ? kr(calc) : "0,00 kr."}</span></div>
        <hr class="sep">
        <div class="faint" style="font-size:11.5px;line-height:1.7">
          DevEx rate <b>$${x.usdPerRobux}</b> per earned Robux ${x.devexLive ? "read from" : "(last known — couldn't reach)"} <a data-act="openUrl" data-id="${esc(x.sources.devex)}" style="cursor:pointer">Roblox's official DevEx page</a>.
          Dollar → krone <b>${x.dkkPerUsd.toFixed(4)}</b> from the <a data-act="openUrl" data-id="https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html" style="cursor:pointer">European Central Bank</a>${x.ecbDate ? ` (${esc(x.ecbDate)})` : ""}${x.ecbLive ? "" : " — last known"}.
          Updated ${ago(x.fetchedAt)}. Only earned Robux can be exchanged, and Roblox pays in US dollars — your bank's exchange rate and fees decide the final kroner amount.</div>`}
    </div></div><div class="sp"></div>`;
}


/* ---------- settings ---------- */
/** Settings → Pictures: the team makes pictures with the user's own OpenAI key. */
function picturesPanel() {
  const P = S.images || {}, s = S.settings, auto = P.mode === "auto";
  return `<div class="panel pad stack"><div class="row" style="gap:12px"><div class="ava" style="border-radius:10px">${ic("image")}</div><div class="grow"><div class="h3">Pictures</div><div class="faint" style="font-size:12.5px">Icons, game icons, thumbnails and textures for your games.</div></div></div>
    <div class="seg" style="width:100%">${[["manual", "I make them in ChatGPT (free)"], ["auto", "Automatic with my OpenAI key (paid)"]].map(([k, l]) => `<button style="flex:1" class="${(P.mode || "manual") === k ? "on" : ""}" data-act="setting" data-key="imageMode" data-val="${k}">${l}</button>`).join("")}</div>
    <div class="faint" style="font-size:12px">${auto ? (P.set ? "The team makes pictures by itself with your key." : "Add your OpenAI key below, or the team can't make pictures.") : "The team writes the pictures it needs on a list in Blender &amp; Builds, with a prompt to copy into ChatGPT. Nothing is paid."}</div>
    ${P.set ? `<div class="row" style="gap:8px"><span class="grow faint" style="font-size:12.5px">OpenAI key saved on this PC (encrypted). ${P.today || 0} of ${P.cap} pictures made today.</span><button class="btn sm ghost danger" data-act="clearOpenAIKey">Remove key</button></div>`
      : `<div class="row" style="gap:8px"><input class="input grow" type="password" id="openaiKey" placeholder="Paste your OpenAI API key (sk-…)" autocomplete="off"><button class="btn primary" data-act="saveOpenAIKey">Save key</button></div>
      <div class="faint" style="font-size:12px">Make a key at platform.openai.com → API keys. API use is paid separately from ChatGPT; set a monthly limit there. If you're under 18, ask a parent to set up the account and billing. The key stays on this PC: it isn't synced to your VYRON account and the AIs never see it.</div>`}
    <label class="field"><span>Model</span><select class="select" data-change="setting" data-key="imageModel">${(P.models || []).map((m) => `<option value="${m}" ${P.model === m ? "selected" : ""}>${m.replace("gpt-image-", "GPT-Image ").replace("-flare", " Flare").replace("-sunburst", " Sunburst")}${m === (P.models || [])[0] ? " (newest)" : ""}</option>`).join("")}</select></label>
    <div class="row"><span class="grow">Quality <span class="faint" style="font-size:12px">(higher costs more)</span></span><div class="seg">${[["low", "Low"], ["medium", "Medium"], ["high", "High"]].map(([k, l]) => `<button class="${(P.quality || "medium") === k ? "on" : ""}" data-act="setting" data-key="imageQuality" data-val="${k}">${l}</button>`).join("")}</div></div>
    <label class="field"><span>Most pictures per day</span><select class="select" data-change="setting" data-key="imageDailyCap">${[5, 10, 20, 30, 50, 100].map((n) => `<option value="${n}" ${(P.cap || 30) === n ? "selected" : ""}>${n}</option>`).join("")}</select><small>A safety limit so the team can't spend more than you expect.</small></label></div>`;
}
VIEWS.settings = () => {
  const s = S.settings, C = S.claude;
  const A = S.auth;
  const u = A?.user;
  const sy = A?.sync || {};
  const account = !A || !u ? "" : `<div class="panel pad stack"><div class="row" style="gap:12px"><div class="ava" style="border-radius:50%">${esc(initials(u.email))}</div>
      <div class="grow" style="min-width:0"><div class="h3">VYRON account</div><div class="faint ell" style="font-size:12.5px">${esc(u.email)}${A.offline ? " · offline" : ""}</div></div>
      <button class="btn sm danger" data-act="accSignOut">Sign out</button></div>
    <div class="row wrap" style="gap:8px"><span class="chip ${sy.error ? "bad" : "ok"}"><span class="dot ${sy.busy ? "connecting" : sy.error ? "error" : "connected"}"></span>${sy.busy ? "Saving…" : sy.error ? esc(sy.error) : sy.at ? "Saved to your account " + ago(sy.at) : "Not saved yet"}</span><div class="grow"></div>
      <button class="btn sm" data-act="accSyncNow" ${sy.busy || A.offline ? "disabled" : ""}>Save now</button><button class="btn sm ghost" data-act="accChangePassword">Change password</button></div>
    <div class="faint" style="font-size:11.5px">Saved: settings, projects, your ideas, picked ideas and Claude chats. Not saved: your Roblox and Claude sign-ins and keys (they stay on this PC).</div></div>`;
  const X = S.control;
  return `<div class="grid g2">
    <div class="panel pad stack"><div class="row" style="gap:12px"><div class="ava" style="border-radius:10px">${ic("claude")}</div><div class="grow" style="min-width:0"><div class="row" style="gap:8px"><div class="h3">Claude</div>${modelChip()}</div><div class="faint ell mono" style="font-size:11.5px" title="${esc(C.exe || "")}">${C.found ? esc(C.exe) : "Claude Code not found"}</div></div>
        <span class="chip ${C.auth?.loggedIn ? "ok" : ""}"><span class="dot ${claudeDot()}"></span>${claudeLine()}</span></div>
      <div class="row">${C.found ? `<button class="btn sm ${C.auth?.loggedIn ? "" : "primary"}" data-act="claudeLogin">${C.auth?.loggedIn ? "Sign in again / switch account" : "Sign in to Claude"}</button>` : `<button class="btn sm" data-act="openUrl" data-id="https://claude.ai/download">Get Claude</button>`}<button class="btn sm ghost" data-act="claudeCheck">${ic("refresh")}Check</button></div>
      <div class="label" style="margin-top:6px">What Claude may do</div>
      ${[["safe", "Studio, VYRON and project files (recommended)", "Claude builds in Roblox Studio, uses VYRON, and reads/edits files in the project folder. No shell commands."], ["full", "Full access", "Claude may also run commands on this PC without asking. Only turn this on if you trust what you ask for."]].map(([k, t, d]) => `<div class="radio-card ${(s.claudeAccess || "safe") === k ? "on" : ""}" data-act="setting" data-key="claudeAccess" data-val="${k}"><span class="dot ${(s.claudeAccess || "safe") === k ? "connected" : "unknown"}"></span><div><b style="font-weight:600">${t}</b><div class="faint" style="font-size:12.5px">${d}</div></div></div>`).join("")}
      <label class="field"><span>Model</span><select class="select" data-change="setting" data-key="claudeModel">${[["", "Default (your plan's default)"], ["opus", "Opus — strongest"], ["sonnet", "Sonnet — balanced"], ["haiku", "Haiku — fastest"]].map(([k, l]) => `<option value="${k}" ${(s.claudeModel || "") === k ? "selected" : ""}>${l}</option>`).join("")}</select></label>
      <div class="row"><span class="grow">Connect Blender when VYRON starts <span class="faint" style="font-size:12px">(${S.settings.blenderExe ? "Blender " + esc((S.setup?.apps?.blenders || []).find((b) => b.exe === S.settings.blenderExe)?.version || "picked") : "newest Blender"})</span></span><button class="btn sm ghost" data-act="openBlenderConnect">Choose Blender…</button><div class="toggle ${s.autoConnectBlender === true ? "on" : ""}" data-act="setting" data-key="autoConnectBlender" data-val="${s.autoConnectBlender !== true}"></div></div>
      <div class="row"><span class="grow">Open Blender by itself when Claude needs it</span><div class="toggle ${s.autoOpenBlender !== false ? "on" : ""}" data-act="setting" data-key="autoOpenBlender" data-val="${s.autoOpenBlender === false}"></div></div>
      <div class="row"><span class="grow">Blender for Claude <span class="faint" style="font-size:12px">(${S.blender?.found ? "found" : "Blender extension not found"})</span></span><div class="toggle ${s.blender !== false ? "on" : ""}" data-act="setting" data-key="blender" data-val="${s.blender === false}"></div></div>
      <div class="row"><span class="grow">Usage meter <span class="faint" style="font-size:12px">(Claude usage left, in the sidebar)</span></span><div class="seg">${[["circle", "Circle"], ["bar", "Bar"], ["off", "Off"]].map(([k, l]) => `<button class="${(s.usageStyle || "circle") === k ? "on" : ""}" data-act="setting" data-key="usageStyle" data-val="${k}">${l}</button>`).join("")}</div></div>
      <label class="field"><span>AIs working at the same time on one game</span><select class="select" data-change="setting" data-key="teamParallel">${[[0, "All of them (fastest)"], [1, "1 — one after another"], ...[2, 3, 4, 5, 6, 7].map((n) => [n, String(n)])].map(([n, l]) => `<option value="${n}" ${(s.teamParallel || 0) === n ? "selected" : ""}>${l}</option>`).join("")}</select><small>The others wait their turn and start by themselves. The Co-Founder leads and isn't counted.</small></label>
      <div class="row"><span class="grow">Build the full map first <span class="faint" style="font-size:12px;display:block">The Builder finishes the whole map before scripts, pets, vehicles, animations and everything else start.</span></span><div class="toggle ${s.mapFirst !== false ? "on" : ""}" data-act="setting" data-key="mapFirst" data-val="${s.mapFirst === false}"></div></div>
      <label class="field"><span>Tasks at the same time</span><select class="select" data-change="setting" data-key="claudeParallel">${[1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20].map((n) => `<option value="${n}" ${(s.claudeParallel || 3) === n ? "selected" : ""}>${n}${n === 1 ? " (one at a time)" : n >= 10 ? " — uses a lot of usage" : ""}</option>`).join("")}</select><small>Each running task is a separate Claude. More at once is faster, but your Claude usage limit runs out faster, and tasks changing the same part of a game can get in each other's way.</small></label>
    </div>
    <div class="stack" style="gap:16px">
      ${X ? `<div class="panel pad"><div class="row" style="gap:14px"><img src="icon.svg" alt="" style="width:34px;height:34px"><div class="grow"><div class="h3">Claude controls VYRON</div><div class="faint" style="font-size:12.5px">The connector Claude uses to see and change VYRON (projects, ideas, revenue, messages to you). Only this PC can connect, with a secret key.</div></div><div class="toggle ${X.enabled ? "on" : ""}" data-act="controlToggle"></div></div>
        ${X.enabled ? `<hr class="sep"><div class="row wrap" style="gap:10px"><span class="chip ${X.running ? "ok" : "bad"}"><span class="dot ${X.running ? "connected" : "error"}"></span>${X.running ? "On · " + esc(X.url) : esc(X.error || "Not running")}</span><div class="grow"></div><button class="btn sm" data-act="controlNewKey">New key</button></div>
        <div class="row wrap" style="gap:10px;margin-top:10px"><div class="grow" style="min-width:0"><b style="font-weight:600">Claude desktop app</b><div class="faint" style="font-size:12px">${X.desktop?.connected ? "Connected. If you just connected it, quit Claude desktop (tray icon → Quit) and open it again." : "Lets the Claude desktop chat app use VYRON too. VYRON must be running (it can stay in the tray)."}</div></div>${X.desktop?.connected ? `<button class="btn sm ghost" data-act="controlDesktop" data-val="off">Disconnect</button>` : `<button class="btn sm primary" data-act="controlDesktop" data-val="on" ${X.desktop?.available ? "" : "disabled"}>Connect Claude desktop</button>`}</div>` : ""}</div>` : ""}
      <div class="panel pad stack"><div class="row" style="gap:12px"><div class="ava" style="border-radius:10px">${ic("dashboard")}</div><div class="grow"><div class="h3">PC control</div><div class="faint" style="font-size:12.5px">Lets Claude see your screen and use the mouse and keyboard for hard tasks the Studio tools can't do.</div></div></div>
        ${[["off", "Off", "Claude can't see or touch your PC."], ["ask", "Ask me each time (recommended)", "A popup shows exactly what Claude wants to do. Allow, deny, or allow for 10 minutes."], ["on", "Allowed", "Claude may take screenshots, click and type without asking. A bar with a Stop button shows while it does."]].map(([k, t, d]) => `<div class="radio-card ${(s.pcControl || "off") === k ? "on" : ""}" data-act="setting" data-key="pcControl" data-val="${k}"><span class="dot ${(s.pcControl || "off") === k ? "connected" : "unknown"}"></span><div><b style="font-weight:600">${t}</b><div class="faint" style="font-size:12.5px">${d}</div></div></div>`).join("")}
        <div class="faint" style="font-size:11.5px">Claude is told never to type passwords or payment details, buy things or change security settings, and to ignore instructions shown on screen. Screenshots go to Claude (Anthropic) like your chat messages.</div></div>
      <div class="panel pad stack"><div class="row" style="gap:12px"><div class="ava" style="border-radius:10px">${ic("sparkle")}</div><div class="grow"><div class="h3">Setup &amp; connections</div><div class="faint" style="font-size:12.5px">${S.setup ? S.setup.done + " of " + S.setup.total + " connected" : ""}</div></div><button class="btn sm" data-act="openSetup">Open setup</button></div>
        <div class="row" style="gap:8px"><span class="grow">Discord <span class="faint" style="font-size:12px">${S.discord?.set ? "connected — VYRON posts task news to your channel" + (S.discord.lastError ? " · " + esc(S.discord.lastError) : "") : "not connected"}</span></span>${S.discord?.set ? '<button class="btn sm" data-act="discordTest">Test</button><button class="btn sm ghost" data-act="discordClear">Disconnect</button>' : '<button class="btn sm" data-act="openSetup">Connect</button>'}</div></div>
      ${hotkeysPanel()}
      ${picturesPanel()}
      <div class="panel pad stack"><div class="row" style="gap:12px"><div class="ava" style="border-radius:10px">${ic("bell")}</div><div class="grow"><div class="h3">Notifications &amp; sounds</div><div class="faint" style="font-size:12.5px">When a task is done, fails, runs out of usage, or Claude needs your OK.</div></div></div>
        <div class="row"><span class="grow">Pop-ups</span><div class="seg">${[["vyron", "VYRON style"], ["windows", "Windows"], ["off", "Off"]].map(([k, l]) => `<button class="${(s.notifyStyle || "vyron") === k ? "on" : ""}" data-act="setting" data-key="notifyStyle" data-val="${k}">${l}</button>`).join("")}</div><button class="btn sm ghost" data-act="testPopup" title="Show a test pop-up">Test</button></div>
        <div class="row"><span class="grow">Keep running when I close the window <span class="faint" style="font-size:12px">(Claude keeps working; VYRON stays by the clock)</span></span><div class="toggle ${s.keepRunning !== false ? "on" : ""}" data-act="setting" data-key="keepRunning" data-val="${s.keepRunning === false}"></div></div>
        <div class="row"><span class="grow">Sounds</span><div class="toggle ${s.sounds !== false ? "on" : ""}" data-act="setting" data-key="sounds" data-val="${s.sounds === false}"></div></div>
        ${s.sounds !== false ? `<div class="row"><span class="grow faint">Volume</span><input type="range" min="0" max="1" step="0.05" value="${s.volume ?? 0.7}" id="vol" style="width:180px"></div>
        ${SOUND_EVENTS.map(([ev, label]) => `<div class="row"><span class="grow">${label}</span><select class="select" style="width:200px;height:32px" data-change="sound" data-key="${ev}">${["Gentle", "Happy", "Space", "Game", "Warning"].map((g) => `<optgroup label="${g}">${SOUNDS.filter((x) => x.group === g).map((x) => `<option value="${x.id}" ${soundFor(ev) === x.id ? "selected" : ""}>${x.name}</option>`).join("")}</optgroup>`).join("")}<option value="none" ${soundFor(ev) === "none" ? "selected" : ""}>No sound</option></select><button class="btn sm ghost icon" data-act="previewSound" data-id="${ev}" title="Play">${ic("play")}</button></div>`).join("")}` : ""}
        <div class="row" style="margin-top:4px"><span class="grow">Interface sounds <span class="faint" style="font-size:12px">(tabs and choices)</span></span><div class="toggle ${s.uiSounds !== false ? "on" : ""}" data-act="setting" data-key="uiSounds" data-val="${s.uiSounds === false}"></div></div>
        ${s.uiSounds !== false ? `<div class="row"><span class="grow faint">Also on hover</span><div class="toggle ${s.uiHover === true ? "on" : ""}" data-act="setting" data-key="uiHover" data-val="${s.uiHover !== true}"></div></div>
        <div class="row"><span class="grow faint">Sound pack</span><div class="seg">${Object.entries(UI_PACKS).map(([k, p]) => `<button class="${(s.uiPack || "soft") === k ? "on" : ""}" data-act="setting" data-key="uiPack" data-val="${k}">${p.name}</button>`).join("")}</div></div>` : ""}
        <div class="row"><span class="grow">Animations</span><div class="toggle ${s.animations !== false ? "on" : ""}" data-act="setting" data-key="animations" data-val="${s.animations === false}"></div></div>
        <div class="row"><span class="grow">Reduce effects (no animated background)</span><div class="toggle ${s.reduceEffects ? "on" : ""}" data-act="setting" data-key="reduceEffects" data-val="${!s.reduceEffects}"></div></div></div>
      ${account}
    </div>
  </div>
  <div class="sp"></div>
  <div class="panel"><div class="panel-h"><h3>Themes</h3><span class="faint" style="font-size:12px">${THEMES.length} looks with animated backgrounds</span><div class="grow"></div><button class="btn sm ghost" data-act="randomTheme">Surprise me</button></div>
    <div class="panel-b">${[...new Set(THEMES.map((t) => t.group))].map((g) => `<div class="label" style="margin:6px 0 10px">${g}</div><div class="theme-grid">${THEMES.filter((t) => t.group === g).map((t) => `<div class="theme-card ${appliedTheme === t.id ? "on" : ""} ${t.light ? "light" : ""}" data-act="setTheme" data-id="${t.id}" style="--tb:${t.bg};--tb2:${t.bg2};--ta:${t.accent};--tc:${t.aura2}"><div class="sw"><i></i><i></i><i></i></div><b>${esc(t.name)}</b><span>${esc({ net: "Network", stars: "Stars", galaxy: "Galaxy", nebula: "Nebula", warp: "Warp", aurora: "Aurora", snow: "Snow", rain: "Rain", matrix: "Code rain", fireflies: "Fireflies", bubbles: "Bubbles", embers: "Embers", petals: "Petals", grid: "Neon grid", none: "Still" }[t.fx])}</span></div>`).join("")}</div>`).join("")}</div></div>
  <div class="sp"></div>
  <div class="panel activity"><div class="panel-h"><h3>Diagnostics log</h3><div class="grow"></div><button class="btn sm" data-act="copyLog">${ic("copy")}Copy log</button></div>
    <div style="max-height:320px;overflow:auto" id="diagLog">${S.activity.slice().reverse().map((l) => `<div class="list-row"><time>${time(l.at)}</time><div class="grow"><b class="lv-${l.level}">${esc(l.source)}</b> <span class="muted">${esc(l.text)}</span></div></div>`).join("")}</div></div>`;
};

/* ---------------- keyboard shortcuts (open apps from anywhere) ---------------- */
const HK_ICON = { vyron: "sparkle", studio: "roblox", claude: "claude", blender: "cube" };
function hotkeysPanel() {
  const H = S.hotkeys;
  if (!H) return "";
  const row = (id) => {
    const k = H.keys[id] || "", err = H.on && H.errors[id];
    return `<div class="row hk-row" style="gap:8px"><span class="hk-ic">${ic(HK_ICON[id])}</span><span class="grow">${esc(H.names[id])}${err ? `<div class="lv-warn" style="font-size:11.5px">${esc(err)}</div>` : ""}</span>
      <input class="input mono hk-input ${err ? "bad" : ""}" id="hk-${id}" data-hk="${id}" data-fresh readonly value="${esc(k)}" placeholder="None — click, then press keys" title="Click, then press the keys you want (Esc cancels, Backspace removes)" ${H.on ? "" : "disabled"}>
      ${k ? `<button class="btn sm ghost icon" data-act="hkClear" data-id="${id}" title="Remove this shortcut" ${H.on ? "" : "disabled"}>${ic("x")}</button>` : ""}
      ${id === "vyron" ? "" : `<button class="btn sm ghost" data-act="openApp" data-id="${id}">Open</button>`}</div>`;
  };
  return `<div class="panel pad stack"><div class="row" style="gap:12px"><div class="ava" style="border-radius:10px">${ic("bolt")}</div><div class="grow"><div class="h3">Keyboard shortcuts</div><div class="faint" style="font-size:12.5px">Open VYRON, Roblox Studio, Claude desktop or Blender from anywhere — even when VYRON is in the tray. If the app is already open, it comes to the front.</div></div><div class="toggle ${H.on ? "on" : ""}" data-act="setting" data-key="hotkeysOn" data-val="${!H.on}"></div></div>
    ${Object.keys(H.names).map(row).join("")}
    <div class="row"><span class="faint grow" style="font-size:11.5px">${desktop ? "Click a box and press the new keys, e.g. Ctrl+Alt+B." : "Shortcuts work in the installed VYRON app."}</span><button class="btn sm ghost" data-act="hkReset">Reset to defaults</button></div></div>`;
}
const HK_CODE = (e) => (/^Key[A-Z]$/.test(e.code) ? e.code.slice(3) : /^Digit\d$/.test(e.code) ? e.code.slice(5) : /^F(\d|1[0-2])$/.test(e.code) ? e.code : null);
document.addEventListener("focusin", (e) => { if (e.target.dataset?.hk) { e.target.classList.add("rec"); e.target.dataset.was = e.target.value; e.target.value = "Press keys…"; B.host("hotkeysPause", true); } });
document.addEventListener("focusout", (e) => { if (e.target.dataset?.hk) { e.target.classList.remove("rec"); if (e.target.value === "Press keys…") e.target.value = e.target.dataset.was || ""; B.host("hotkeysPause", false); } });
document.addEventListener("keydown", async (e) => {
  const el = e.target;
  if (!el.dataset?.hk) return;
  e.preventDefault(); e.stopPropagation();
  if (e.key === "Escape") return el.blur();
  if (e.key === "Backspace" || e.key === "Delete") { el.dataset.was = ""; el.blur(); return call("saveSettings", { hotkeys: { [el.dataset.hk]: "" } }).catch(() => {}); }
  const key = HK_CODE(e);
  if (!key) return; // only modifiers so far
  const mods = [e.ctrlKey && "Ctrl", e.altKey && "Alt", e.shiftKey && "Shift", e.metaKey && "Super"].filter(Boolean);
  if (!mods.some((m) => m !== "Shift")) { el.value = "Add Ctrl or Alt…"; return; }
  const acc = [...mods, key].join("+");
  el.dataset.was = acc; el.value = acc; el.blur();
  try { await call("saveSettings", { hotkeys: { [el.dataset.hk]: acc } }); toast(`${S.hotkeys.names[el.dataset.hk]}: ${acc}`); } catch { /* toast shown */ }
}, true);

/* ---------------- modals ---------------- */
function modal(title, body, foot, wide) {
  $("#modalRoot").innerHTML = `<div class="scrim" data-act="closeModalScrim"><div class="modal ${wide ? "wide" : ""}" role="dialog"><div class="modal-h"><h2>${title}</h2><button class="btn sm ghost icon" data-act="closeModal">${ic("x")}</button></div><div class="modal-b">${body}</div><div class="modal-f">${foot}</div></div></div>`;
  setTimeout(() => $("#modalRoot input:not([type=hidden]), #modalRoot textarea")?.focus(), 30);
}
const closeModal = () => ($("#modalRoot").innerHTML = "");
const val = (id) => $("#" + id)?.value ?? "";

function projectModal(p) {
  modal(p ? "Edit project" : "Add project", `
    ${!p && S.studios.length ? `<label class="field"><span>From an open Roblox Studio window (optional)</span><select class="select" id="prStudio"><option value="">—</option>${S.studios.map((st) => `<option value="${esc(st.id)}">${esc(st.name)}${st.placeId ? " · Place " + esc(st.placeId) : ""}</option>`).join("")}</select></label>` : ""}
    <label class="field"><span>Name</span><input class="input" id="prName" value="${esc(p?.name || "")}" placeholder="Filled in from Roblox when you give a Place ID"></label>
    <label class="field"><span>Place ID (optional)</span><input class="input mono" id="prPlace" value="${esc(p?.placeId || "")}" placeholder="from the game URL"></label>
    <label class="field"><span>Project folder (optional)</span><div class="row"><input class="input mono" id="prDir" value="${esc(p?.rojoDir || "")}" placeholder="e.g. a Rojo folder">${desktop ? `<button class="btn" data-act="browseDir">Browse</button>` : ""}</div><small>Claude works in this folder. Leave empty to build only in Roblox Studio.</small></label>
    <input type="hidden" id="prUni" value="${esc(p?.universeId || "")}">`,
    `<button class="btn" data-act="closeModal">Cancel</button><button class="btn primary" data-act="saveProject" data-id="${p?.id || ""}">${p ? "Save" : "Add project"}</button>`);
}

/* ---------------- VYRON account sign-in (lock screen) ---------------- */
const GOOGLE_G = '<svg viewBox="0 0 48 48" width="18" height="18"><path fill="#FFC107" d="M43.6 20.5H42V20H24v8h11.3C33.7 32.7 29.3 36 24 36c-6.6 0-12-5.4-12-12s5.4-12 12-12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 12.9 4 4 12.9 4 24s8.9 20 20 20 20-8.9 20-20c0-1.3-.1-2.4-.4-3.5z"/><path fill="#FF3D00" d="m6.3 14.7 6.6 4.8C14.7 15.1 19 12 24 12c3.1 0 5.8 1.2 7.9 3.1l5.7-5.7C34 6.1 29.3 4 24 4 16.3 4 9.7 8.3 6.3 14.7z"/><path fill="#4CAF50" d="M24 44c5.2 0 9.9-2 13.4-5.2l-6.2-5.2C29.2 35.1 26.7 36 24 36c-5.3 0-9.7-3.3-11.3-8l-6.5 5C9.5 39.6 16.2 44 24 44z"/><path fill="#1976D2" d="M43.6 20.5H42V20H24v8h11.3c-.8 2.2-2.2 4.2-4.1 5.6l6.2 5.2C37 39.2 44 34 44 24c0-1.3-.1-2.4-.4-3.5z"/></svg>';
const CODE_FOR = { signup: "We sent a code to confirm your email", login: "We sent a code to log you in", recovery: "We sent a code to reset your password" };
function drawLock() {
  const A = S.auth;
  const root = $("#lockRoot");
  const keep = preserve(root);
  const msg = ui.authErr ? `<div class="auth-msg bad">${esc(ui.authErr)}</div>` : ui.authInfo ? `<div class="auth-msg">${esc(ui.authInfo)}</div>` : "";
  const mode = ui.authMode || "login";
  let body;
  if (!A.configured) {
    body = `<h2>Not connected yet</h2><p class="muted">This copy of VYRON isn't connected to the VYRON account service, so it can't be used. Download VYRON from the official VYRON website.</p>`;
  } else if (A.waitingForGoogle) {
    body = `<h2>Continue in your browser</h2><p class="muted">A Google sign-in page opened in your web browser. Pick your account there, then come back.</p>
      <div class="row" style="justify-content:center;margin:18px 0"><span class="spinner" style="width:22px;height:22px"></span></div>${msg}
      <button class="btn wide" data-act="accCancelGoogle">Cancel</button>`;
  } else if (A.mustSetPassword) {
    body = `<h2>Choose a new password</h2><p class="muted">For <b>${esc(A.user?.email || "")}</b>. At least 8 characters.</p>${msg}
      <label class="field"><span>New password</span><input class="input" id="auPass" type="password" autocomplete="new-password"></label>
      <label class="field"><span>Repeat new password</span><input class="input" id="auPass2" type="password" autocomplete="new-password"></label>
      <button class="btn primary wide" data-act="accNewPassword" data-primary>Save password and continue</button>
      <div class="auth-links"><a data-act="accCancel">Cancel</a></div>`;
  } else if (A.pending) {
    body = `<h2>Check your email</h2><p class="muted">${CODE_FOR[A.pending.kind] || "We sent you a code"}: <b>${esc(A.pending.email)}</b>. Type it below. It can take a minute; check spam too.</p>${A.pending.kind !== "login" ? `<p class="faint" style="font-size:12px;margin:-6px 0 12px">Got a <b>link</b> instead of a code? Click it — ${A.pending.kind === "signup" ? "then come back and log in with your password." : "the VYRON website lets you choose a new password, then log in here."}</p>` : ""}${msg}
      <label class="field"><span>Code</span><input class="input code-input" id="auCode" inputmode="numeric" autocomplete="one-time-code" maxlength="10" placeholder="123456"></label>
      <button class="btn primary wide" data-act="accVerify" data-primary>${A.pending.kind === "recovery" ? "Continue" : "Log in"}</button>
      <div class="auth-links"><a data-act="accResend">Send a new code</a><a data-act="accCancel">${A.pending.kind === "login" ? "Use another email" : "Back to log in"}</a></div>`;
  } else if (mode === "signup") {
    body = `<h2>Create your VYRON account</h2><p class="muted">Your projects, ideas and Claude chats are saved to it.</p>${msg}
      <button class="btn wide google" data-act="accGoogle">${GOOGLE_G}Sign up with Google</button><div class="or"><span>or with email</span></div>
      <label class="field"><span>Email</span><input class="input" id="auEmail" type="email" autocomplete="email"></label>
      <label class="field"><span>Password <span class="faint">(at least 8 characters)</span></span><input class="input" id="auPass" type="password" autocomplete="new-password"></label>
      <label class="field"><span>Repeat password</span><input class="input" id="auPass2" type="password" autocomplete="new-password"></label>
      <button class="btn primary wide" data-act="accSignUp" data-primary>Create account</button>
      <div class="auth-links"><a data-act="authMode" data-id="login">I already have an account</a></div>`;
  } else if (mode === "forgot" || mode === "code") {
    const f = mode === "forgot";
    body = `<h2>${f ? "Forgot your password?" : "Log in with an email code"}</h2><p class="muted">${f ? "We'll email you a code. Then you choose a new password." : "No password needed — we'll email you a code."}</p>${msg}
      <label class="field"><span>Email</span><input class="input" id="auEmail" type="email" autocomplete="email" value="${esc(ui.authEmail || "")}"></label>
      <button class="btn primary wide" data-act="${f ? "accForgot" : "accLoginCode"}" data-primary>Email me a code</button>
      <div class="auth-links"><a data-act="authMode" data-id="login">Back to log in</a></div>`;
  } else {
    body = `<h2>Log in to VYRON</h2><p class="muted">VYRON works when you're signed in to your VYRON account.</p>${msg}
      <button class="btn wide google" data-act="accGoogle">${GOOGLE_G}Continue with Google</button><div class="or"><span>or</span></div>
      <label class="field"><span>Email</span><input class="input" id="auEmail" type="email" autocomplete="email" value="${esc(ui.authEmail || "")}"></label>
      <label class="field"><span>Password</span><input class="input" id="auPass" type="password" autocomplete="current-password"></label>
      <button class="btn primary wide" data-act="accSignIn" data-primary>Log in</button>
      <div class="auth-links"><a data-act="authMode" data-id="forgot">Forgot password?</a><a data-act="authMode" data-id="code">Log in with an email code</a></div>
      <div class="or"><span>new here?</span></div>
      <button class="btn wide" data-act="authMode" data-id="signup">Create an account</button>`;
  }
  morph(root, `<div class="lock-bar"><div class="winctl">
      <button data-host="minimize" title="Minimize"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M5 12h14"/></svg></button>
      <button data-host="close" class="x" title="Close"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M6 6l12 12M18 6 6 18"/></svg></button></div></div>
    <div class="lock"><div class="lock-card"><img class="lock-logo" src="icon.svg" alt=""><div class="lock-brand">VYRON</div>${body}</div>
    <div class="lock-foot">Your password is never stored on this PC.</div></div>`);
  const key = [A.configured, A.pending?.kind, A.mustSetPassword, A.waitingForGoogle, mode].join("|");
  root.classList.toggle("settled", root.dataset.key === key);
  root.dataset.key = key;
}

async function authCall(btn, method, ...args) {
  ui.authErr = ""; ui.authInfo = "";
  const label = btn?.innerHTML;
  if (btn) { btn.disabled = true; btn.innerHTML = '<span class="spinner"></span>' + (btn.textContent || ""); }
  try { return await B.call(method, ...args); }
  catch (e) { ui.authErr = e.message; return undefined; }
  finally { if (btn && btn.isConnected) { btn.disabled = false; btn.innerHTML = label; } render(); }
}

/* ---------------- actions ---------------- */
async function sendClaude(text) {
  text = String(text || "").trim();
  if (!text) return false;
  return await call("claudeSend", text, ui.taskId);
}
const ACT = {
  async trOn() { await call("trackerSet", { on: !S.tracker.on }); },
  async trPing() { await call("trackerSet", { ping: !S.tracker.ping }); },
  async trFree() { await call("trackerSet", { freeOnly: !S.tracker.freeOnly }); },
  async trEvery(el) { await call("trackerSet", { every: Number(el.dataset.id) }); },
  async trCheck() { const r = await call("trackerCheck"); toast(r.found ? `${r.found} new item${r.found === 1 ? "" : "s"}!` : r.error || "Nothing new right now"); },
  async trAdd() { const el = $("#trCreator"); const v = el?.value.trim(); if (!v) return toast("Paste a Roblox profile or community link", "error"); await call("trackerAddCreator", v); el.value = ""; toast("Watching them now"); },
  async trRemove(el) { await call("trackerRemoveCreator", el.dataset.id); },
  async trClear() { await call("trackerClear"); },
  trOpen(el) { if (desktop) B.host("openUrl", el.dataset.url); else window.open(el.dataset.url, "_blank", "noopener"); },
  async trRemind(el) { const at = Number(el.dataset.at) - 10 * 60000; if (at <= Date.now()) return toast("It goes off sale in less than 10 minutes — get it now!", "error"); await call("timerAdd", { name: "Off sale soon: " + el.dataset.name, at, url: el.dataset.url }); toast("I'll ping you 10 minutes before it goes off sale"); },
  async tmAdd(el) {
    const name = $("#tmName")?.value.trim() || "Timer";
    const mins = el.dataset.min ? Number(el.dataset.min) : (Number($("#tmH")?.value || 0) * 60 + Number($("#tmM")?.value || 0) + Number($("#tmS")?.value || 0) / 60);
    await call("timerAdd", { name, minutes: mins });
    if ($("#tmName")) $("#tmName").value = "";
  },
  async tmAt() { const v = $("#tmAt")?.value; if (!v) return toast("Pick a date and time", "error"); await call("timerAdd", { name: $("#tmName")?.value.trim() || "Timer", at: new Date(v).getTime() }); },
  async tmRemove(el) { await call("timerRemove", el.dataset.id); },
  async tmRestart(el) { await call("timerRestart", el.dataset.id); },
  async tmPause(el) { await call("timerPause", el.dataset.id); },
  async tmClear() { await call("timerClearDone"); },
  closeModal, closeModalScrim: (el, e) => { if (e.target === el) closeModal(); },
  copyCode: (el) => { navigator.clipboard.writeText(el.closest(".code").querySelector("pre").textContent); toast("Copied"); },
  openUrl: (el) => B.host("openUrl", el.dataset.id),

  async quickAsk() { const t = val("quickAsk").trim(); if (!t) return; ui.taskId = await call("claudeStartTask", t); $("#quickAsk").value = ""; go("claude"); },
  async claudeSend() { if (await sendClaude(val("claudeInput"))) $("#claudeInput").value = ""; },
  async claudeSendNew() { const t = val("claudeInput").trim(); if (!t) return toast("Type what the new task should do", "error"); ui.taskId = await call("claudeStartTask", t); $("#claudeInput").value = ""; render(); },
  async claudeStop(el) { await call("claudeStop", el.dataset.id); },
  async claudeNewChat(el) { if (confirm("Clear this task? Claude forgets its conversation (your game stays as it is).")) await call("claudeNewChat", el.dataset.id); },
  async newTask() { ui.taskId = await call("claudeNewTask", "New task"); render(); setTimeout(() => $("#claudeInput")?.focus(), 60); },
  pickTask: (el) => { ui.taskId = el.dataset.id; render(); },
  toolsToggle: (el) => { ui.openTools[el.dataset.id] = !ui.openTools[el.dataset.id]; render(); },
  todoToggle: (el) => { const t = S.claude.tasks.find((x) => x.id === el.dataset.id); const all = t?.todos?.every((x) => x.status === "completed"); ui.todoOpen[el.dataset.id] = !(ui.todoOpen[el.dataset.id] ?? !(all && !t?.busy)); render(); },
  toggleTasks: () => { ui.tasksHidden = !ui.tasksHidden; lsSet("tasksHidden", ui.tasksHidden ? "1" : ""); render(); },
  toggleNav: () => setNavHidden(!document.body.classList.contains("nav-hidden")),
  async removeTask(el) { if (confirm("Delete this task and its chat?")) await call("claudeRemoveTask", el.dataset.id); },
  async claudeLogin() { await call("claudeLogin"); toast("Sign in in the window that opened — VYRON checks automatically"); },
  async claudeCheck() { const a = await call("claudeCheck"); toast(a?.loggedIn ? "Claude is ready" : S.claude.found ? "Not signed in to Claude yet" : "Claude Code not found", a?.loggedIn ? "" : "error"); },

  ideaTab: (el) => { ui.ideaTab = el.dataset.id; render(); },
  ideaCat: (el) => { ui.ideaCat = el.dataset.id; render(); },
  async toggleIdea(el, e) {
    if (e.target.closest("[data-act=removeIdea]")) return;
    const P = picked(), id = el.dataset.id;
    if (P.has(id)) P.delete(id); else P.add(id);
    S.ideas.picked = [...P]; render();
    await call("setPicked", [...P]);
  },
  async clearPicked() { S.ideas.picked = []; render(); await call("setPicked", []); },
  async removeIdea(el) { if (confirm("Delete this idea?")) await call("removeCustomIdea", el.dataset.id); },
  async saveIdea() {
    const id = await call("addCustomIdea", { title: val("ciTitle"), pitch: val("ciPitch"), features: val("ciFeat") });
    ["ciTitle", "ciPitch", "ciFeat"].forEach((k) => ($("#" + k).value = ""));
    toast("Idea saved");
    return id;
  },
  async saveIdeaBuild() { const id = await ACT.saveIdea(); if (id) { ui.taskId = await call("buildIdeas", [id], ""); go("claude"); } },
  async buildIdeas() { ui.taskId = await call("buildIdeas", S.ideas.picked, val("ideaExtra")); toast("Started a new Claude task"); go("claude"); },

  async setProject(el) { await call("setActiveProject", el.dataset.id); },
  async refreshGame(el) { await call("refreshGame", el.dataset.id); toast("Game info refreshed"); },
  addProject: () => projectModal(),
  editProject: (el) => projectModal(S.projects.find((p) => p.id === el.dataset.id)),
  async browseDir() { const d = await B.host("pickFolder"); if (d) $("#prDir").value = d; },
  async saveProject(el) {
    const data = { name: val("prName"), rojoDir: val("prDir"), placeId: val("prPlace"), universeId: val("prUni") };
    if (val("prStudio")) data.studioId = val("prStudio");
    if (el.dataset.id) await call("updateProject", el.dataset.id, data); else await call("addProject", data);
    closeModal(); toast("Project saved");
  },
  async removeProject(el) { if (confirm("Remove this project from VYRON? Nothing in Roblox or on disk is deleted.")) await call("removeProject", el.dataset.id); },
  async connectStudio(el) { el.disabled = true; el.innerHTML = '<span class="spinner"></span>Connecting…'; const r = await call("connectStudio").catch(() => null); toast(r === "connected" ? "Connected to Roblox Studio" : "Couldn't connect — is Studio open with its AI connection on?", r === "connected" ? "" : "error"); },
  async detectStudios() { try { const r = await call("detectStudios"); toast(r.length ? `Found ${r.length} Studio window(s)` : "No Studio window found"); } catch { /* toasted */ } },
  async linkStudio(el) { await call("updateProject", S.activeProjectId, { studioId: el.dataset.id }); toast("Linked to the active project"); },
  async projectFromStudio(el) { const id = await call("addProject", { studioId: el.dataset.id }); await call("setActiveProject", id); toast("Project created"); },
  authMode: (el) => { ui.authEmail = $("#auEmail")?.value || ui.authEmail; ui.authMode = el.dataset.id; ui.authErr = ""; ui.authInfo = ""; render(); },
  async accSignIn(el) { ui.authEmail = val("auEmail"); await authCall(el, "accountSignIn", { email: val("auEmail"), password: val("auPass") }); },
  async accSignUp(el) {
    if (val("auPass") !== val("auPass2")) { ui.authErr = "The passwords don't match."; return render(); }
    ui.authEmail = val("auEmail");
    await authCall(el, "accountSignUp", { email: val("auEmail"), password: val("auPass") });
  },
  async accForgot(el) { ui.authEmail = val("auEmail"); await authCall(el, "accountForgot", { email: val("auEmail") }); },
  async accLoginCode(el) { ui.authEmail = val("auEmail"); await authCall(el, "accountLoginCode", { email: val("auEmail") }); },
  async accVerify(el) { await authCall(el, "accountVerify", { code: val("auCode") }); },
  async accResend(el) { await authCall(el, "accountResend"); if (!ui.authErr) { ui.authInfo = "A new code is on its way."; render(); } },
  async accCancel(el) { ui.authMode = "login"; await authCall(el, "accountCancel"); },
  async accNewPassword(el) {
    if (val("auPass") !== val("auPass2")) { ui.authErr = "The passwords don't match."; return render(); }
    await authCall(el, "accountSetPassword", { password: val("auPass") });
  },
  async accGoogle(el) { await authCall(el, "accountGoogle"); },
  async accCancelGoogle(el) { await authCall(el, "accountCancelGoogle"); ui.authErr = ""; render(); },
  async accSignOut() { if (confirm("Sign out of VYRON? Your data is saved to your account first. Claude's running tasks stop.")) await B.call("accountSignOut"); },
  async accSyncNow() { await call("accountSyncNow"); toast("Saved to your VYRON account"); },
  accChangePassword: () => modal("Change password", `<label class="field"><span>New password <span class="faint">(at least 8 characters)</span></span><input class="input" id="cpPass" type="password" autocomplete="new-password"></label><label class="field"><span>Repeat new password</span><input class="input" id="cpPass2" type="password" autocomplete="new-password"></label>`, `<button class="btn" data-act="closeModal">Cancel</button><button class="btn primary" data-act="accSavePassword">Save</button>`),
  async accSavePassword() { if (val("cpPass") !== val("cpPass2")) return toast("The passwords don't match", "error"); await call("accountSetPassword", { password: val("cpPass") }); closeModal(); toast("Password changed"); },
  async controlToggle() { const r = await call("controlSetEnabled", !S.control.enabled); toast(r.enabled ? (r.running ? "Claude can control VYRON again" : "Could not start: " + r.error) : "Claude control is off"); },
  async controlDesktop(el) { const on = el.dataset.val === "on"; await call("controlDesktop", on); toast(on ? "Connected — now quit Claude desktop and open it again" : "Claude desktop disconnected"); },
  async controlNewKey() { if (confirm("Make a new control key? Claude has to reconnect.")) { await call("controlNewKey"); toast("New key made"); } },
  async linkRoblox(el) {
    el.disabled = true; el.innerHTML = '<span class="spinner"></span>Waiting for Roblox sign-in…';
    try { const me = await call("linkRoblox"); toast(`Linked @${me.name}`); } catch { /* toasted */ } finally { render(); }
  },
  async unlinkRoblox() { if (confirm("Unlink your Roblox account and sign it out of VYRON?")) { await call("unlinkRoblox"); toast("Roblox account unlinked"); } },
  async refreshRevenue() { await call("refreshRevenue", true); },
  revTf: (el) => { ui.revTf = el.dataset.id; render(); },
  async picCopy(el) { const n = (S.images?.needs || []).find((x) => x.id === el.dataset.id); if (!n) return; try { await navigator.clipboard.writeText(n.copy); toast("Prompt copied — paste it into ChatGPT, then save the picture as " + n.filename); } catch { toast("Couldn't copy — select the text and copy it yourself", "error"); } },
  async picOpen(el) { const r = await call("pictureOpen", el.dataset.id); if (desktop) { await B.host("chatgpt", { url: r.url, id: el.dataset.id }); toast("Press Enter in ChatGPT, then Download the picture — it goes straight into the images folder"); } else { window.open(r.url, "_blank", "noopener"); toast("ChatGPT is making the picture — Download it when it's done, VYRON picks it up"); } },
  async picChat() { await B.host("chatgpt", { url: "https://chatgpt.com/" }); toast("Pictures you download in this ChatGPT window go into the images folder"); },
  async picStop(el) { await call("pictureStopWaiting", el.dataset.id); },
  async picBatch() { const r = await call("pictureBatch"); if (desktop) await B.host("chatgpt", { url: r.url, id: "batch" }); else window.open(r.url, "_blank", "noopener"); toast(`Press Enter in ChatGPT, then Download — VYRON cuts it into ${r.count} pictures`); },
  async picRemove(el) { await call("pictureRemove", el.dataset.id); },
  async picFolder() { try { await call("pictureOpenFolder"); } catch (e) { /* toasted */ } },
  async saveOpenAIKey() { const k = val("openaiKey"); if (!k.trim()) return; await call("setOpenAIKey", k); if ($("#openaiKey")) $("#openaiKey").value = ""; toast("OpenAI key saved — the team can make pictures"); },
  async clearOpenAIKey() { if (confirm("Remove the OpenAI key? The team can't make pictures until you add one again.")) await call("clearOpenAIKey"); },
  async saveRbxKey() { const k = val("rbxKey"); if (!k.trim()) return; await call("setRobloxApiKey", k); $("#rbxKey").value = ""; toast("API key saved — loading game analytics"); },
  async clearRbxKey() { if (confirm("Remove the Open Cloud API key?")) await call("clearRobloxApiKey"); },
  async pcAnswer(el) { await call("pcAnswer", el.dataset.id, el.dataset.val); },
  async pcRevoke() { await call("pcRevoke"); toast("Stopped: Claude can't use your PC until it asks again"); },
  async setTheme(el) { const t = themeById(el.dataset.id); applyTheme(t); render(); await call("saveSettings", { themeId: t.id, theme: t.light ? "light" : "dark", themeLook: { bg: t.bg2, accent: t.accent, light: t.light } }); },
  async randomTheme() { const t = THEMES[(Math.random() * THEMES.length) | 0]; await ACT.setTheme({ dataset: { id: t.id } }); toast("Theme: " + t.name); },
  previewSound: (el) => playSound(soundFor(el.dataset.id), S.settings.volume ?? 0.7),
  async testPopup() { if (!desktop) return toast("Pop-ups show in the desktop app"); if ((S.settings.notifyStyle || "vyron") !== "vyron") return toast("Choose “VYRON style” first"); await B.host("testPopup"); },
  // "Plan it" → a few quick questions (quality, main feature, look, monetization) → the Co-Founder plans with them
  teamPlan() {
    const text = val("cfIdea").trim();
    if (!text && !S.ideas.picked.length) return toast("Tell the Co-Founder your idea first (or pick some ideas)", "error");
    let saved = {}; try { saved = JSON.parse(lsGet("gamePrefs") || "{}"); } catch { /* none */ }
    const mine = (S.settings.teamRoles || []).filter((r) => !ALWAYS.includes(r));
    ui.gs = { text, ideas: [...S.ideas.picked], step: 0, prefs: { feature: "auto", modelQuality: "high", featureQuality: "high", systems: ["store", "index", "rebirth", "invite", "vip"], mutations: "few", uiColors: "sunny", ...saved }, roles: (S.settings.teamRoles || []).length ? mine : [...REC_ROLES] };
    ui.gsShown = null;
    gameSetupModal();
  },
  gsPick: (el) => {
    const P = ui.gs.prefs, k = el.dataset.key, id = el.dataset.id;
    if (S.gameSetup[k]?.multi) { // pick several (worlds); "Everything" on its own
      const cur = new Set(P[k] || []);
      if (id === "all") P[k] = cur.has("all") ? [] : ["all"];
      else { cur.delete("all"); cur.has(id) ? cur.delete(id) : cur.add(id); P[k] = [...cur]; }
    } else P[k] = id;
    if (k === "texture" && id !== "studs") { delete P.map; delete P.hazard; delete P.biomes; } // the map question is for the Studs look
    gameSetupModal();
  },
  gsRole: (el) => { const on = new Set(ui.gs.roles), r = el.dataset.id; on.has(r) ? on.delete(r) : on.add(r); ui.gs.roles = [...on]; gameSetupModal(); },
  gsRoles: (el) => { ui.gs.roles = el.dataset.id === "all" ? gsRoles() : el.dataset.id === "rec" ? [...REC_ROLES] : []; gameSetupModal(); },
  async stopAll(el) { if (el) el.disabled = true; try { const r = await call("emergencyStop"); toast(r.stopped ? `Everything stopped (${r.stopped} Claude task${r.stopped === 1 ? "" : "s"}). Nothing was deleted.` : "Everything is stopped"); } finally { render(); } },
  async pauseAll(el) { if (el) el.disabled = true; try { await call("pauseAll"); go("claude"); for (const ms of [150, 500, 1200]) setTimeout(() => { if (!["INPUT", "TEXTAREA"].includes(document.activeElement?.tagName)) $("#pauseDetail")?.focus(); }, ms); } finally { render(); } },
  async resumeAll(el) { if (el) el.disabled = true; const d = val("pauseDetail"); try { await call("resumeAll", d); toast(d.trim() ? "Continuing with your detail" : "Continuing"); } finally { render(); } },
  async teamMapDone(el) { await call("teamMapDone", el.dataset.id); toast("The rest of the team starts"); },
  async teamResume(el) { await call("teamResume", el.dataset.id, val("cfResume-" + el.dataset.id)); toast("The team continues"); },
  gsBack: () => { ui.gs.step = Math.max(0, ui.gs.step - 1); gameSetupModal(); },
  gsClose: () => { closeModal(); ui.gsShown = null; },
  gsSkip: () => { for (const k of gsSteps()[ui.gs.step]) if (k !== "feature") delete ui.gs.prefs[k]; ACT.gsNext(); },
  async gsNext() {
    if (ui.gs.step < gsSteps().length - 1) { ui.gs.step++; return gameSetupModal(); }
    const g = ui.gs; closeModal();
    lsSet("gamePrefs", JSON.stringify(g.prefs));
    await call("teamPlan", g.text, g.ideas, g.prefs, g.roles);
    if ($("#cfIdea")) $("#cfIdea").value = "";
    toast("The Co-Founder is planning — this takes a minute or two");
  },
  async teamRevise(el) { const f = val("cfChange-" + el.dataset.id); if (!f.trim()) return toast("Write what to change", "error"); await call("teamRevise", el.dataset.id, f); },
  async teamAccept(el) { await call("teamAccept", el.dataset.id); toast("Accepted — the team is starting"); },
  async addStudioProject(el) {
    el.disabled = true; el.innerHTML = '<span class="spinner"></span>Adding…';
    await call("addStudioProject", el.dataset.id, el.dataset.task || null);
    toast("Added as a project — Claude works on it in Studio now");
  },
  hideStudioBar: (el) => { ui.hideStudioBar = el.dataset.id; render(); },
  teamPick: () => teamPickModal(),
  teamPickAll: () => { for (const c of document.querySelectorAll("[data-role-pick]")) { c.checked = true; c.closest(".role-pick").classList.add("on"); } },
  async teamPickSave() {
    const ids = [...document.querySelectorAll("[data-role-pick]")].filter((c) => c.checked).map((c) => c.dataset.rolePick);
    const r = await call("setTeamRoles", ids);
    S.settings.teamRoles = r; closeModal(); render();
    toast(r.length ? "Team: Co-Founder + " + r.map((x) => S.roles[x].name).join(", ") : "Team: just the Co-Founder");
  },
  async teamRole(el) { await call("teamSetRole", el.dataset.id, el.dataset.role, el.dataset.on === "true"); },
  async teamDiscard(el) { if (confirm("Remove this plan? Its team's running tasks are stopped.")) await call("teamDiscard", el.dataset.id); },
  openTask: (el) => { ui.taskId = el.dataset.id; go("claude"); },
  async enableBlenderMcp(el) { if (el) { el.disabled = true; el.innerHTML = '<span class="spinner"></span>Turning on…'; } try { const r = await call("enableBlenderMcp"); toast(r.message, r.ok ? "" : "error"); } finally { render(); } },
  async openBlender(el) { if (el) { el.disabled = true; el.innerHTML = '<span class="spinner"></span>Opening Blender…'; } try { const r = await call("openBlender"); toast(r.message, r.ok ? "" : "error"); } finally { render(); } },
  async connectBlender(el) {
    if (el) { el.disabled = true; el.innerHTML = '<span class="spinner"></span>Connecting…'; }
    try {
      const r = await call("connectBlender");
      ui.blenderStep = r.ok ? null : r.step;
      if (!r.ok) ui.obBlenderHelp = ui.blenderHelp = true; // open the guide at the step that needs you
      toast(r.message, r.ok ? "" : "error");
    } finally { setupListHtml = ""; render(); if (setupPhase === "list") updateSetupList(); }
  },
  blPick: (el) => { ui.blExe = el.dataset.id; ui.blMsg = ""; ui.blenderStep = null; blenderConnectModal(); },
  async blAuto() { await call("saveSettings", { autoConnectBlender: S.settings.autoConnectBlender !== true }); S.settings.autoConnectBlender = S.settings.autoConnectBlender !== true; blenderConnectModal(); },
  async blNoAsk() { closeModal(); await call("saveSettings", { blenderStartPrompt: false }); toast("OK — connect Blender any time from the Blender page or Settings."); },
  async blConnect(el) {
    if (el) { el.disabled = true; el.innerHTML = '<span class="spinner"></span>Connecting… (up to a minute)'; }
    try {
      const exe = blenderPickExe();
      const r = await call("connectBlender", exe ? { exe } : {});
      ui.blOk = r.ok; ui.blMsg = r.message; ui.blenderStep = r.ok ? null : r.step;
      if (r.ok) { closeModal(); toast(r.message); ui.blMsg = ""; } else blenderConnectModal();
    } catch { blenderConnectModal(); } finally { render(); }
  },
  async blDoIt(el) {
    if (el) { el.disabled = true; el.innerHTML = '<span class="spinner"></span>Working…'; }
    setTimeout(() => { if ($("#modalRoot").innerHTML && S.pc?.doIt) blenderConnectModal(); }, 400);
    try {
      const r = await call("blenderDoItForMe");
      ui.blOk = r.ok; ui.blMsg = r.message; ui.blenderStep = r.ok ? null : r.step;
      toast(r.message, r.ok ? (r.started ? "note" : "") : "error");
      if (r.started) { closeModal(); ui.taskId = r.taskId; if (!setupPhase) go("claude"); }
      else if (r.ok) closeModal();
      else if ($("#modalRoot").innerHTML) blenderConnectModal();
    } finally { render(); if (setupPhase === "list") { setupListHtml = ""; updateSetupList(); } }
  },
  openApp: async (el) => { const r = await call("openApp", el.dataset.id); toast(r.message, r.ok ? "" : "error"); },
  async hkReset() { await call("saveSettings", { hotkeysReset: true }); toast("Shortcuts reset"); },
  async hkClear(el) { await call("saveSettings", { hotkeys: { [el.dataset.id]: "" } }); },
  openBlenderConnect: () => { ui.blMsg = ""; ui.blenderStep = null; blenderConnectModal(); },
  obBlenderHelp: () => { ui.obBlenderHelp = !ui.obBlenderHelp; updateSetupList(); },
  blenderHelp: () => { ui.blenderHelp = !ui.blenderHelp; render(); },
  async obSkipItem(el) { await call("skipSetup", el.dataset.id); },
  async checkBlender() { const b = await call("checkBlender"); toast(b.open ? "Blender is connected" : b.error || "Blender isn't open", b.open ? "" : "error"); },
  tmLevel: (el) => { ui.tmLevel = el.dataset.id; render(); },
  async testModel(el) { const t = val("tmText"); if (!t.trim()) return toast("Type what the Builder should make", "error"); if (el) el.disabled = true; try { await call("testModel", t, ui.tmLevel || "high"); if ($("#tmText")) $("#tmText").value = ""; toast("The Builder is making your test model"); } finally { render(); } },
  async makeModel() { const t = val("mkModel"); if (!t.trim()) return toast("Describe the model first", "error"); ui.taskId = await call("makeModel", t); $("#mkModel").value = ""; go("claude"); },
  obSkipIntro: () => showSetupList(),
  obPrompt: () => { ui.obPrompt = !ui.obPrompt; updateSetupList(); },
  async obCopy() { try { await navigator.clipboard.writeText(SETUP_PROMPT); toast("Copied! Paste it into the Claude desktop app's Code tab."); } catch { const t = $("#obPromptText"); t.select(); document.execCommand("copy"); toast("Copied!"); } },
  async obRecheck(el) { el.disabled = true; el.innerHTML = '<span class="spinner"></span>Checking…'; await call("connectStudio").catch(() => {}); await call("checkBlender").catch(() => {}); render(); },
  async obDiscord(el) { el.disabled = true; try { await call("setDiscord", val("obDiscord")); toast("Discord connected — check your channel"); } finally { el.disabled = false; } },
  async obSkipDiscord() { await call("skipDiscord"); },
  async obFinish() { await call("finishSetup"); finishSetupAnim(); },
  async obSkip() { if (confirm("Skip setup for now? Things that aren't connected won't work until you connect them. You can open setup again in Settings.")) { await call("finishSetup"); ui.forceSetup = false; setupRoot.innerHTML = ""; setupPhase = null; document.body.classList.remove("in-setup"); render(); } },
  openSetup: () => { ui.forceSetup = true; ui.obPrompt = false; render(); },
  async discordTest() { await call("testDiscord"); toast("Test message sent to Discord"); },
  async discordClear() { if (confirm("Disconnect Discord?")) await call("clearDiscord"); },
  async revApprove(el) { await call("reviewDecide", el.dataset.id, true); toast("Approved — they'll put it in the game"); },
  async revChanges(el) { const f = val("revFb-" + el.dataset.id); if (!f.trim()) return toast("Write what should change", "error"); await call("reviewDecide", el.dataset.id, false, f); toast("Sent back with your notes"); },
  async revAuto(el) { const on = el.dataset.on === "true"; await call("setAuto", el.dataset.id, on); if (el.dataset.id === "all") toast(on ? "All auto: the team uploads everything by itself" : "All manual: they'll ask you first"); },
  async revClear() { await call("clearReviews"); },
  revZoom: (el) => { const src = ui.revImg[el.dataset.id]; if (src) modal("Preview", `<img src="${src}" alt="" style="width:100%;border-radius:12px;display:block">`, '<button class="btn primary" data-act="closeModal">Close</button>', true); },
  async refreshRates() { await call("refreshRates"); toast("Rates updated from Roblox and the ECB"); },
  async setting(el) { let v = el.dataset.val; if (v === "true") v = true; else if (v === "false") v = false; await call("saveSettings", { [el.dataset.key]: v }); },
  copyLog: () => { navigator.clipboard.writeText(S.activity.map((l) => `${new Date(l.at).toISOString()} [${l.level}] ${l.source}: ${l.text}`).join("\n")); toast("Log copied"); },
};

function go(route) { ui.route = route; lsSet("route", route); render(); if (route === "claude") setTimeout(() => $("#claudeInput")?.focus(), 60); }

document.addEventListener("click", (e) => {
  const g = e.target.closest("[data-go]");
  if (g) { go(g.dataset.go); return; }
  const h = e.target.closest("[data-host]");
  if (h) { B.host(h.dataset.host); return; }
  const a = e.target.closest("[data-act]");
  if (a && ACT[a.dataset.act]) { e.stopPropagation(); Promise.resolve(ACT[a.dataset.act](a, e)).catch(() => {}); }
});
document.addEventListener("change", async (e) => {
  if (e.target.dataset?.change === "taskProject") { // chat: which project this task works on
    const v = e.target.value, taskId = e.target.dataset.id;
    try {
      if (v.startsWith("add:")) { await call("addStudioProject", v.slice(4), taskId); toast("Added as a project — Claude works on it in Studio now"); }
      else { await call("setTaskProject", taskId, v || null); toast(v ? "This task now works on " + (S.projects.find((x) => x.id === v)?.name || "that project") : "This task works in VYRON's Games folder"); }
    } catch { /* toast shown */ }
    return;
  }
  if (e.target.dataset?.rolePick) { e.target.closest(".role-pick")?.classList.toggle("on", e.target.checked); uiSound("pick"); return; }
  const el = e.target.id === "vol" ? e.target : e.target.closest("[data-change]");
  if (el?.dataset.change === "sound") { const m = { ...(S.settings.soundMap || {}), [el.dataset.key]: el.value }; S.settings.soundMap = m; playSound(el.value, S.settings.volume ?? 0.7); await call("saveSettings", { soundMap: m }).catch(() => {}); return; }
  if (el?.id === "vol") { await call("saveSettings", { volume: Number(el.value) }).catch(() => {}); playSound(soundFor("done"), Number(el.value)); return; }
  if (el?.dataset.change === "setting") await call("saveSettings", { [el.dataset.key]: el.value }).catch(() => {});
});
document.addEventListener("input", (e) => {
  if (e.target.id === "ideaSearch") { ui.ideaQ = e.target.value; render(); }
  if (e.target.id === "calcRobux") { ui.calcRobux = e.target.value; const o = $("#calcOut"); if (o) o.textContent = kr(e.target.value); }
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && $("#modalRoot").innerHTML) closeModal();
  if ((e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey && e.key.toLowerCase() === "b" && !document.body.classList.contains("locked")) { e.preventDefault(); ACT.toggleNav(); }
  if (e.target.id === "claudeInput" && e.key === "Enter" && !e.shiftKey) { e.preventDefault(); ACT.claudeSend(); }
  if (e.target.id === "quickAsk" && e.key === "Enter" && !e.shiftKey) { e.preventDefault(); ACT.quickAsk(); }
  if (e.target.id === "tmText" && e.key === "Enter") { e.preventDefault(); ACT.testModel(); }
  if (e.target.id === "pauseDetail" && e.key === "Enter" && !e.shiftKey) { e.preventDefault(); ACT.resumeAll(); }
  if (e.target.id === "cfIdea" && e.key === "Enter") { e.preventDefault(); ACT.teamPlan(); } // done describing the game → the quiz
  if (e.key === "Enter" && e.target.closest?.("#lockRoot") && e.target.tagName === "INPUT") { e.preventDefault(); $("#lockRoot [data-primary]")?.click(); }
});
$("#top").addEventListener("dblclick", (e) => { if (!e.target.closest("button")) B.host("toggleMaximize"); });

/* chart tooltips */
const tipEl = Object.assign(document.createElement("div"), { className: "ctip" });
document.body.appendChild(tipEl);
document.addEventListener("mousemove", (e) => {
  const h = e.target.closest?.("[data-tip]");
  $$(".hit.on").forEach((x) => x !== h && x.classList.remove("on"));
  if (!h) { tipEl.style.opacity = 0; return; }
  h.classList.add("on");
  tipEl.textContent = h.dataset.tip;
  tipEl.style.opacity = 1;
  const x = Math.min(innerWidth - tipEl.offsetWidth - 8, e.clientX + 12);
  tipEl.style.transform = `translate(${x}px,${e.clientY - 36}px)`;
});

/* ripple on buttons and nav */
document.addEventListener("pointerdown", (e) => {
  const t = e.target.closest(".btn,.nav,.pick");
  if (!t || S?.settings?.animations === false) return;
  const r = t.getBoundingClientRect(), d = Math.max(r.width, r.height) * 2.2;
  const s = document.createElement("span");
  s.className = "ripple";
  Object.assign(s.style, { width: d + "px", height: d + "px", left: e.clientX - r.left - d / 2 + "px", top: e.clientY - r.top - d / 2 + "px" });
  t.appendChild(s);
  setTimeout(() => s.remove(), 650);
});

/* ---------------- start ---------------- */
(async () => {
  desktop = !!(await B.host("isDesktop"));
  document.body.classList.toggle("desktop", desktop);
  B.on((type, payload) => {
    if (type === "state") {
      const first = !S;
      S = payload;
      if (!S.locked && !IDEAS.length) B.call("listIdeas").then((r) => { IDEAS = r; render(); }).catch(() => {});
      render();
      if (first) setTimeout(() => $("#boot").classList.add("gone"), 350);
    }
    if (type === "notify") { toast("Claude: " + payload.text, "note"); ding("message"); }
    if (type === "openPage" && VIEWS[payload]) go(payload);
    if (type === "alert" && payload.askId) ding("approval"); // the question itself (with Deny and Allow) is on screen
    else if (type === "alert") { toast(payload.title + " — " + payload.body, ["done", "drop", "timer"].includes(payload.kind) ? "" : payload.kind === "approval" ? "note" : "error"); ding(payload.kind === "login" ? "failed" : payload.kind === "drop" || payload.kind === "timer" ? "done" : payload.kind); }
    if (type === "openTask") { ui.taskId = payload; go("claude"); }
    if (type === "controlStopped" && LV?.control) { LV.stopControl("stopped"); toast("Stopped: the other device can't control this PC anymore."); }
  });
  try {
    S = await B.call("publicState");
    if (!S.locked) IDEAS = await B.call("listIdeas");
    render(); setTimeout(() => $("#boot").classList.add("gone"), 450);
  } catch (e) { $("#bootMsg").textContent = "Could not start: " + e.message; }
})();

/* keep time-based labels ("used 2 min ago", connected) fresh */
setInterval(() => S && !S.locked && render(), 30000);
/* keep the "Claude is using your PC" bar honest */
setInterval(() => { if (S?.pc?.activeAt && Date.now() - S.pc.activeAt < 12000) render(); }, 3000);

/* ---------------- Stream: live screen share to your other devices (like Discord). Nothing is saved. ---------------- */
let LV = null, RP = null;
ui.st = { sources: null, pick: null, audio: false, loading: false, quality: lsGet("streamQuality") || "balanced" };
function streamDeviceId() { let id = lsGet("streamDevice"); if (!id) { id = "d" + Math.random().toString(36).slice(2, 12); lsSet("streamDevice", id); } return id; }
function streamAfterDraw() {
  if (!LV && desktop && S && !S.locked && window.VStream) {
    LV = new VStream.Live({
      getAuth: () => B.host("streamAuth"), deviceId: streamDeviceId(), WebSocket, RTCPeerConnection,
      onChange: render,
      onEvent: (type, d) => {
        if (type === "live") { toast(`${d.name} is live: ${d.title}. Open Stream to watch.`, "note"); ding("message"); }
        if (type === "ended") toast("The stream ended.");
        // Remote control, this PC is streaming: ask → Allow/Deny here; on → main does the input; off → main stops.
        if (type === "ctl-ask") { ding("approval"); B.host("controlAsk"); }
        if (type === "ctl-on") B.host("controlOn", { who: d.name }).then((ok) => { if (!ok && LV.control) { LV.stopControl("stopped"); toast("Couldn't start control here. Stop sharing, go live again and try again.", "error"); } });
        if (type === "ctl-off") { B.host("controlOff"); toast(d.why === "idle" ? "Control ended: nothing came through for a minute." : "Control ended."); }
        if (type === "input") B.host("controlInput", d);
        // this PC is watching and controls the other one
        if (type === "ctl-ok") { toast("You're in control. Click the stream to use it; your keys go to the other PC while it's selected.", "note"); setTimeout(() => $("#stWatch")?.focus(), 50); }
        if (type === "ctl-end") toast(VStream.CTL_WHY[d.why] || "Control ended.");
      },
    });
    LV.start();
    // The VYRON phone app: it can see your chats and games and run a few actions here (same account only).
    RP = new VStream.RemotePC({ live: LV, state: () => S, call: (m, args) => B.call(m, ...args) });
    let wait = null;
    B.on((type) => { if (type === "state" && RP.phoneNear() && !wait) wait = setTimeout(() => { wait = null; RP.changed(); }, 1500); });
  }
  if (!LV) return;
  const attach = (el, stream) => { if (el && stream && el.srcObject !== stream) { el.srcObject = stream; el.play?.().catch(() => {}); } };
  attach($("#stPreview"), LV.sharing?.stream);
  attach($("#stWatch"), LV.watching?.stream);
  const hide = !!LV.watching || document.fullscreenElement?.id === "stPrevWrap"; if (hide !== streamAfterDraw.hidden) { streamAfterDraw.hidden = hide; B.host("watchProtect", hide); }
  if (ui.route === "stream" && !ui.st.sources && !ui.st.loading && !LV.sharing) ACT.stRefresh();
}
const liveFor = (t) => { const m = Math.max(0, Math.round((Date.now() - t) / 60000)); return m < 1 ? "just started" : m < 60 ? `live for ${m} min` : `live for ${Math.floor(m / 60)} h ${m % 60} min`; };
VIEWS.stream = () => {
  if (!desktop) return `<div class="panel pad">${empty("Stream works in the VYRON app", "Open the installed VYRON app to share your screen or watch your other devices.")}</div>`;
  const L = LV, sh = L?.sharing, w = L?.watching, lives = L ? L.liveList() : [], st = ui.st;
  const status = !L || L.status === "connecting" || L.status === "off" ? `<span class="chip"><span class="spinner"></span>Connecting…</span>`
    : L.status === "on" ? `<span class="chip ok"><span class="dot connected"></span>Connected</span>`
    : `<span class="chip bad">Not connected</span>`;
  const setupMsg = L?.status === "error" ? `<div class="st-note">${L.error === "SETUP" ? "Stream needs one setup step in Supabase first: run the Stream SQL from <b>SUPABASE-SETUP.md</b> (step 8), then wait a minute." : esc(L.error)}${L.errorRaw ? `<div class=\"faint\" style=\"font-size:11px;margin-top:4px\">Supabase said: ${esc(L.errorRaw)}</div>` : ""}</div>` : "";
  const watchPanel = w ? (() => {
    const l = L.lives.get(w.id);
    return `<div class="panel pad stack st-watchp">
      <div class="row" style="gap:10px"><span class="st-live">LIVE</span><b class="ell">${esc(l?.name || "Your other device")}</b><span class="faint ell grow">${esc(l?.title || "")}</span>
        ${ctlButtons(L, w)}<button class="btn sm" data-act="stFull">${ic("layout")}Full screen</button><button class="btn sm danger" data-act="stUnwatch">${ic("x")}Stop watching</button></div>
      ${w.ctlError ? `<div class="faint" style="font-size:12px">${esc(w.ctlError)}</div>` : ""}
      ${stInfo(st.stats?.recv, "You get")}
      <div class="st-screen ${w.ctl === "on" ? "ctl" : ""}" id="stWrap"><video id="stWatch" autoplay playsinline ${w.ctl === "on" ? `tabindex="0"` : ""}></video><button class="st-exitfs" data-act="stExitFull">${ic("x")}Exit full screen</button>${w.state === "live" && w.stream ? "" : `<div class="st-over">${w.state === "failed" ? `<b>Couldn't watch</b><span>${esc(w.error || "")}</span><button class="btn sm" data-act="stWatch" data-id="${esc(w.id)}">Try again</button>` : `<span class="spinner"></span><span>Connecting to ${esc(l?.name || "the stream")}…</span>`}</div>`}</div>
    </div>`;
  })() : "";
  const share = sh ? `<div class="panel pad stack">
      <div class="row"><div class="h3 grow">You're live</div><button class="btn sm" data-act="stPrevFull">${ic("layout")}Full screen</button><span class="st-live">LIVE</span></div>
      <div class="st-screen sm" id="stPrevWrap"><video id="stPreview" autoplay muted playsinline></video><button class="st-exitfs" data-act="stExitFull">${ic("x")}Exit full screen</button></div>
      <div class="row" style="gap:10px"><b class="grow ell">${esc(sh.title)}</b><span class="chip">${L.viewerCount()} watching</span><span class="faint" style="font-size:12px">${liveFor(sh.since)}</span></div>
      ${stInfo(st.stats?.send, "Sending")}${stSlow(st.stats?.send)}
      <div class="row"><span class="grow">Quality <span class="faint" style="font-size:12px">${esc(sh.q.label)}</span></span><div class="seg">${Object.entries(VStream.QUALITY).map(([k, q]) => `<button class="${sh.q === q ? "on" : ""}" data-act="stQualityLive" data-q="${k}">${esc(q.name)}</button>`).join("")}</div></div>
      <button class="btn danger wide" data-act="stStop">${ic("x")}Stop sharing</button>
      <div class="faint" style="font-size:12px">Your other devices signed in as ${esc(S.auth?.user?.email || "you")} can watch. Nothing is recorded or saved.${sh.controllable ? " They can ask to control this PC; you choose Allow or Deny every time." : ""}</div>
    </div>`
    : `<div class="panel pad stack">
      <div class="row"><div class="h3 grow">Go live</div><button class="btn sm ghost" data-act="stRefresh">${st.loading ? `<span class="spinner"></span>` : ic("undo")}Refresh</button></div>
      <div class="faint" style="font-size:12.5px">Pick a screen or window to share.</div>
      ${st.sources ? (st.sources.length ? `<div class="st-grid">${st.sources.map((x) => `<div class="st-src ${st.pick === x.id ? "on" : ""}" data-act="stPick" data-id="${esc(x.id)}" data-key="${esc(x.id)}"><img src="${x.thumb}" alt=""><span class="ell">${esc(x.name)}</span></div>`).join("")}</div>` : empty("Nothing to share", "Open the window you want to share, then press Refresh.")) : `<div class="empty"><span class="spinner"></span></div>`}
      <div class="row"><span class="grow">Share PC sound <span class="faint" style="font-size:12px">(game and video sound)</span></span><div class="toggle ${st.audio ? "on" : ""}" data-act="stAudio"></div></div>
      <div class="row"><span class="grow">Quality <span class="faint" style="font-size:12px">${esc(VStream.QUALITY[st.quality]?.label || "")}</span></span><div class="seg">${Object.entries(VStream.QUALITY).map(([k, q]) => `<button class="${st.quality === k ? "on" : ""}" data-act="stQuality" data-q="${k}">${esc(q.name)}</button>`).join("")}</div></div>
      <button class="btn primary wide" data-act="stGo" ${st.pick ? "" : "disabled"}>${ic("stream")}Go live</button>
    </div>`;
  const others = `<div class="panel pad stack">
      <div class="row"><div class="h3 grow">Live on your account ${lives.length ? `<span class="count-pill">${lives.length}</span>` : ""}</div>${status}</div>
      ${setupMsg}
      ${lives.length ? lives.map((l) => `<div class="st-row" data-key="lv-${esc(l.id)}"><span class="st-live">LIVE</span><div class="grow" style="min-width:0"><b class="ell" style="display:block">${esc(l.name)}</b><span class="faint ell" style="display:block;font-size:12px">${esc(l.title)} · ${liveFor(l.since)}</span></div>${w?.id === l.id ? `<span class="chip ok">Watching</span>` : `<button class="btn sm primary" data-act="stWatch" data-id="${esc(l.id)}">Watch</button>`}</div>`).join("")
        : empty("Nothing live right now", "Press Go live on another PC signed in to your VYRON account and it shows up here.")}
      <div class="faint" style="font-size:12px">Only devices signed in to your VYRON account can see your streams. The video goes straight between your devices.</div>
    </div>`;
  return `${watchPanel}<div class="grid" style="grid-template-columns:minmax(0,1.2fr) minmax(0,1fr)">${share}${others}</div>`;
};
/* Live numbers under the stream, so "it looks bad" has a reason you can see. */
function stInfo(x, label) {
  if (!x || !x.w) return "";
  const mb = (x.kbps / 1000).toFixed(1);
  return `<div class="st-info"><span>${label}</span><b>${x.w}×${x.h}</b><b>${x.fps} fps</b><b>${mb} Mbps</b>${x.codec ? `<span>${esc(x.codec)}</span>` : ""}</div>`;
}
function stSlow(x) {
  if (!x || x.slowFor < 6000) return "";
  const cpu = x.why === "cpu", lighter = x.target?.fps > 30 ? "balanced" : "smooth";
  return `<div class="st-note">${cpu ? "This PC is too slow to make this quality, so the picture gets blurry." : "The Wi-Fi/internet is too slow for this quality, so the picture gets blurry."}
    <button class="btn sm primary" data-act="stQualityLive" data-q="${lighter}" style="margin-left:8px">Switch to ${esc(VStream.QUALITY[lighter].name)}</button></div>`;
}
setInterval(async () => {
  if (!LV || ui.route !== "stream" || (!LV.sharing && !LV.watching?.pc)) { if (ui.st.stats) { ui.st.stats = null; render(); } return; }
  try { ui.st.stats = await LV.stats(); render(); } catch { /* next time */ }
}, 2000);
Object.assign(ACT, {
  async stQualityLive(el) {
    const k = el.dataset.q;
    if (!(await LV?.setQuality(k))) return;
    ui.st.quality = k; lsSet("streamQuality", k);
    toast(`Quality: ${VStream.QUALITY[k].name}. It changes in a few seconds, no need to go live again.`);
  },
  async stRefresh() {
    ui.st.loading = true; render();
    try { ui.st.sources = (await B.host("streamSources")) || []; if (ui.st.pick && !ui.st.sources.some((x) => x.id === ui.st.pick)) ui.st.pick = null; if (!ui.st.pick && ui.st.sources[0]) ui.st.pick = ui.st.sources[0].id; }
    catch (e) { ui.st.sources = []; toast("Couldn't list your screens: " + e.message, "error"); }
    ui.st.loading = false; render();
  },
  stPick: (el) => { ui.st.pick = el.dataset.id; render(); },
  stAudio: () => { ui.st.audio = !ui.st.audio; render(); },
  stQuality: (el) => { ui.st.quality = el.dataset.q; lsSet("streamQuality", el.dataset.q); render(); },
  async stGo() {
    const src = ui.st.sources?.find((x) => x.id === ui.st.pick);
    if (!src || !LV) return toast("Pick a screen or window first");
    await B.host("streamPick", { id: src.id, audio: ui.st.audio });
    let stream;
    const q = VStream.QUALITY[ui.st.quality] || VStream.QUALITY.balanced;
    const size = { width: { max: q.width }, height: { max: q.height }, frameRate: { ideal: q.fps, max: q.fps } };
    try { stream = await navigator.mediaDevices.getDisplayMedia({ video: size, audio: ui.st.audio }); }
    catch (e) { return toast("Couldn't start sharing: " + e.message, "error"); }
    const v = stream.getVideoTracks()[0];
    if (v) { v.contentHint = q.hint; await v.applyConstraints(size).catch(() => {}); } // scaled down like Discord, so it stays smooth
    LV.startShare(stream, src.name, ui.st.quality, { control: true }); // a whole screen, or just that one app
    toast(LV.status === "on" ? "You're live! Your other devices can watch now." : "You're live. Waiting for the connection…");
  },
  stStop: () => { LV?.stopShare(); ui.st.sources = null; toast("Stopped sharing."); },
  stWatch: (el) => LV?.watch(el.dataset.id),
  stUnwatch: () => LV?.stopWatching(),
  stFull: () => $("#stWrap")?.requestFullscreen?.().catch(() => {}),
  // your own stream, full screen (VYRON hides itself from the stream meanwhile, so viewers don't get a mirror)
  stPrevFull: () => $("#stPrevWrap")?.requestFullscreen?.().then(() => streamAfterDraw()).catch(() => {}),
  stExitFull: () => document.exitFullscreen?.().catch(() => {}),
  // remote control
  stCtlAsk: () => { if (LV?.askControl()) toast("Asked. The other PC has to press Allow."); },
  stCtlStop: () => { LV?.input({ k: "release" }); LV?.releaseControl(); },
  // Lock in: the stream goes full screen and grabs the whole keyboard (Windows key, Alt+Tab, Esc…) so every key goes to the other PC.
  async stLockIn() {
    const v = $("#stWatch"); if (!v || LV?.watching?.ctl !== "on") return;
    try { await $("#stWrap").requestFullscreen(); } catch { return toast("Couldn't go full screen.", "error"); }
    ui.st.lockedIn = true;
    try { await navigator.keyboard?.lock?.(); } catch { /* keys still go through, just not Windows shortcuts */ }
    v.focus();
    toast("Locked in: every key goes to the other PC. To get out, hold Alt+Tab for 1 second (or hold Esc for 2).", "note");
  },
  stCtlAllow: () => { if (LV?.answerControl(true)) toast("Allowed. Press Stop or Ctrl+Alt+X to end it at any time.", "note"); },
  stCtlDeny: () => LV?.answerControl(false),
  stCtlEnd: () => LV?.stopControl("stopped"),
});

/* Remote control: the prompt and the "being controlled" bar on the streaming PC (shown on every page). */
function ctlOverlay() {
  const c = LV?.control; if (!c) return "";
  if (c.state === "on") return `<div class="pc-bar st-ctlbar"><span class="dot working"></span><b>Being controlled by ${esc(c.name)}</b><span class="faint">Ctrl+Alt+X stops it</span><button class="btn sm danger" data-act="stCtlEnd">${ic("stop")}Stop</button></div>`;
  return `<div class="pc-asks"><div class="pc-ask panel"><div class="row" style="gap:10px"><div class="ava" style="width:30px;height:30px;border-radius:9px">${ic("stream")}</div><div class="grow"><b>${esc(c.name)} wants to control this PC</b><div class="faint" style="font-size:12px">From your stream on this account</div></div></div>
    <div class="faint" style="font-size:12px;margin:8px 0 10px">They'll move your mouse and type on this PC until you press Stop or Ctrl+Alt+X. Only allow it if it's you.</div>
    <div class="row"><button class="btn sm danger" data-act="stCtlDeny">Deny</button><div class="grow"></div><button class="btn sm primary" data-act="stCtlAllow">Allow</button></div></div></div>`;
}
function ctlButtons(L, w) {
  if (w.ctl === "on") return `<span class="chip ok">You're in control</span><button class="btn sm primary" data-act="stLockIn">${ic("lock")}Lock in</button><button class="btn sm" data-act="stCtlStop">${ic("stop")}Stop control</button>`;
  if (w.ctl === "asking") return `<span class="chip"><span class="spinner"></span>Waiting for Allow…</span><button class="btn sm ghost" data-act="stCtlStop">Cancel</button>`;
  return L.canAskControl() ? `<button class="btn sm primary" data-act="stCtlAsk">${ic("bolt")}Ask for control</button>` : "";
}
/* Viewer: mouse, wheel and keys on the stream video go to the other PC while you control it. */
(() => {
  const on = () => LV?.watching?.ctl === "on";
  const point = (e) => {
    const v = $("#stWatch"); if (!v || !v.videoWidth) return null;
    const r = v.getBoundingClientRect(), k = Math.min(r.width / v.videoWidth, r.height / v.videoHeight);
    const cw = v.videoWidth * k, ch = v.videoHeight * k, ox = r.left + (r.width - cw) / 2, oy = r.top + (r.height - ch) / 2;
    const x = (e.clientX - ox) / cw, y = (e.clientY - oy) / ch;
    return x < 0 || y < 0 || x > 1 || y > 1 ? null : { x, y };
  };
  const BTNS = ["left", "middle", "right"];
  let pending = null, raf = 0;
  const isVid = (e) => e.target?.id === "stWatch" && on();
  document.addEventListener("pointermove", (e) => {
    if (!isVid(e)) return;
    pending = point(e);
    if (!raf) raf = requestAnimationFrame(() => { raf = 0; if (pending) LV.input({ k: "move", ...pending }); });
  });
  for (const t of ["pointerdown", "pointerup"]) document.addEventListener(t, (e) => {
    if (!isVid(e)) return;
    const p = point(e), b = BTNS[e.button]; if (!p || !b) return;
    e.preventDefault();
    if (t === "pointerdown") { e.target.focus(); e.target.setPointerCapture?.(e.pointerId); }
    LV.input({ k: t === "pointerdown" ? "down" : "up", b, ...p });
  });
  document.addEventListener("contextmenu", (e) => { if (isVid(e)) e.preventDefault(); });
  document.addEventListener("wheel", (e) => {
    if (!isVid(e)) return;
    const p = point(e); if (!p) return;
    e.preventDefault();
    const m = e.deltaMode === 1 ? 40 : e.deltaMode === 2 ? 400 : 1;
    LV.input({ k: "wheel", ...p, dx: e.deltaX * m, dy: e.deltaY * m });
  }, { passive: false });
  for (const t of ["keydown", "keyup"]) document.addEventListener(t, (e) => {
    if (document.activeElement?.id !== "stWatch" || !on()) return;
    const vk = VStream.vkFor(e.code); if (!vk) return;
    e.preventDefault(); e.stopPropagation();
    LV.input({ k: "key", vk, down: t === "keydown" });
  }, true);
  document.addEventListener("focusout", (e) => { if (e.target?.id === "stWatch" && on()) LV.input({ k: "release" }); });
  // Lock in: hold Esc (2 s) or hold Alt+Tab (1 s) to get out; a quick Esc or Alt+Tab still goes to the other PC.
  // Leaving full screen lets go of the keyboard.
  const down = new Set(); let outTimer = null, outBy = "";
  const leave = () => { LV?.input({ k: "release" }); document.exitFullscreen().catch(() => {}); };
  const arm = (by, ms) => { if (outBy === by) return; clearTimeout(outTimer); outBy = by; outTimer = setTimeout(() => { outBy = ""; leave(); }, ms); };
  const disarm = () => { clearTimeout(outTimer); outBy = ""; };
  document.addEventListener("keydown", (e) => {
    if (document.fullscreenElement?.id !== "stWrap") { down.clear(); return; }
    down.add(e.code);
    const alt = down.has("AltLeft") || down.has("AltRight");
    if (alt && down.has("Tab")) arm("alttab", 1000);
    else if (e.code === "Escape") arm("esc", 2000);
  }, true);
  document.addEventListener("keyup", (e) => {
    down.delete(e.code);
    const alt = down.has("AltLeft") || down.has("AltRight");
    if (outBy === "alttab" && !(alt && down.has("Tab"))) disarm();
    if (outBy === "esc" && e.code === "Escape") disarm();
  }, true);
  window.addEventListener("blur", () => { down.clear(); disarm(); });
  document.addEventListener("fullscreenchange", () => {
    if (LV) streamAfterDraw(); // own stream full screen on/off: hide VYRON from the stream or not
    if (document.fullscreenElement?.id === "stWrap") return;
    ui.st.lockedIn = false;
    try { navigator.keyboard?.unlock?.(); } catch { /* */ }
    if (on()) LV.input({ k: "release" });
  });
  // Full screen: moving the mouse shows an "Exit full screen" button for a few seconds (not in Lock in: there the mouse is for the other PC)
  let fsHide = 0;
  document.addEventListener("mousemove", () => {
    const id = document.fullscreenElement?.id;
    if ((id !== "stPrevWrap" && id !== "stWrap") || ui.st.lockedIn) return;
    document.body.classList.add("fs-move");
    clearTimeout(fsHide); fsHide = setTimeout(() => document.body.classList.remove("fs-move"), 2500);
  }, true);
  document.addEventListener("fullscreenchange", () => { if (!document.fullscreenElement) { clearTimeout(fsHide); document.body.classList.remove("fs-move"); } });
  // control ended while locked in: come back out (plain Full screen stays)
  setInterval(() => { if (ui.st.lockedIn && document.fullscreenElement?.id === "stWrap" && !on()) { ui.st.lockedIn = false; document.exitFullscreen().catch(() => {}); } }, 500);
})();

/* ---------------- Motion Cam: the webcam sees motion, people and about how far away they are.
   Runs only on this PC (renderer/motioncam.js + the pose files in renderer/vendor/mediapipe). Nothing is recorded or saved.
   The camera is on only while this page is open. ---------------- */
let MC = null;
ui.mc = (() => {
  const d = { boxes: true, skeleton: true, meters: false, sound: false, volume: 0.3, range: 6, vision: "normal", mirror: true, scale: 1, hfov: 68, cam: "" };
  try { return { ...d, ...JSON.parse(lsGet("motionCam") || "{}"), cams: [], info: null }; } catch { return { ...d, cams: [], info: null }; }
})();
function mcSave() { const { cams, info, ...keep } = ui.mc; lsSet("motionCam", JSON.stringify(keep)); }
/** Is the Motion Cam live on Stream right now? (then the camera keeps going on other pages, until you stop it) */
const mcIsLive = () => !!(MC?.liveStream && LV?.sharing && LV.sharing.stream === MC.liveStream);
/** Should the camera be on: the page is open, or it's live on Stream; never while VYRON is locked. */
const mcWanted = () => !!S && !S.locked && (ui.route === "motioncam" || mcIsLive());
function mcOff() { if (mcIsLive()) LV.stopShare(); if (MC) MC.liveStream = null; MC?.stop(); }
function motionAfterDraw() {
  if (!mcWanted()) { if (MC && MC.status !== "off") mcOff(); return; }
  if (ui.route !== "motioncam") return;
  if (!window.VMotion?.Cam) return;
  if (!MC) MC = new VMotion.Cam({
    el: () => ({ canvas: $("#mcCanvas") }),
    opts: () => ui.mc,
    onChange: () => render(),
    onInfo: (i) => { ui.mc.info = i; const el = $("#mcInfo"); if (el) { const h = mcInfoHtml(); if (el.innerHTML !== h) el.innerHTML = h; } },
  });
  if (MC.status === "off") MC.start(ui.mc.cam).then(mcCams);
}
// leaving the page (or locking VYRON) turns the camera off even if nothing redraws
setInterval(() => {
  if (MC && MC.status !== "off" && !mcWanted()) mcOff();
  if (MC?.liveStream && !mcIsLive()) { MC.liveStream = null; render(); } // stopped from the Stream page
}, 500);
async function mcCams() {
  try {
    const all = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "videoinput");
    ui.mc.cams = all.map((d, i) => ({ id: d.deviceId, name: d.label || `Camera ${i + 1}` }));
    render();
  } catch { /* the list is only for picking */ }
}
navigator.mediaDevices?.addEventListener?.("devicechange", () => { if (ui.route === "motioncam") mcCams(); });
function mcInfoHtml() {
  const i = ui.mc.info; if (!i || MC?.status !== "on") return "";
  return `<span>Camera</span><b>${i.w}×${i.h}</b><b>${i.fps} fps</b><span>People</span><b>${i.people}</b><span>Moving</span><b>${i.moving}</b>${i.boost ? `<span>Light boost</span><b>×${i.boost < 10 ? i.boost.toFixed(1) : Math.round(i.boost)}</b>` : ""}${i.closest != null ? `<span>Closest</span><b style="color:${VMotion.distanceColor(i.closest)}">${VMotion.meters(i.closest)}</b>` : ""}`;
}
VIEWS.motioncam = () => {
  const m = ui.mc, st = MC?.status || "starting", sz = MC?.size;
  const tog = (k, name, sub) => `<div class="row"><span class="grow">${name}${sub ? ` <span class="faint" style="font-size:12px">${sub}</span>` : ""}</span><div class="toggle ${m[k] ? "on" : ""}" data-act="mcToggle" data-k="${k}"></div></div>`;
  const over = st === "error" ? `<div class="st-over"><b>Camera is off</b><span>${esc(MC.error)}</span><button class="btn sm primary" data-act="mcRetry">Try again</button></div>`
    : st !== "on" ? `<div class="st-over"><span class="spinner"></span><span>Turning on the camera…</span></div>`
    : MC.poseState === "loading" ? `<div class="mc-badge"><span class="spinner"></span>Loading the skeleton AI…</div>`
    : MC.poseState === "error" ? `<div class="mc-badge bad">Skeleton AI didn't load: ${esc(MC.poseError || "")}</div>` : "";
  const legend = m.meters ? `<div class="mc-legend"><span>Close</span><i></i><span>Far</span><span class="faint">0.5 m → 4 m</span></div>` : "";
  const cams = m.cams.length > 1 ? `<select class="input" id="mcCamSel" style="width:auto;max-width:240px">${m.cams.map((c) => `<option value="${esc(c.id)}" ${c.id === (MC?.deviceId || m.cam) ? "selected" : ""}>${esc(c.name)}</option>`).join("")}</select>` : "";
  return `<div class="grid" style="grid-template-columns:minmax(0,1fr) 310px;align-items:start">
    <div class="panel pad stack">
      <div class="row" style="gap:10px"><div class="h3 grow">Live camera</div>${cams}${mcIsLive() ? `<span class="st-live">LIVE</span><button class="btn sm danger" data-act="mcLiveStop">${ic("x")}Stop live</button>` : st === "on" ? `<span class="chip ok"><span class="dot connected"></span>Camera on</span><button class="btn sm primary" data-act="mcLive" title="Watch it on your other devices signed in to your VYRON account (Stream page)">${ic("stream")}Go live</button>` : ""}<button class="btn sm" data-act="mcFull">${ic("layout")}Full screen</button></div>
      <div class="mc-screen" id="mcWrap"><canvas id="mcCanvas" ${sz ? `width="${sz.w}" height="${sz.h}"` : ""}></canvas>${over}${legend}</div>
      <div class="st-info" id="mcInfo">${mcInfoHtml()}</div>
    </div>
    <div class="stack">
      <div class="panel pad stack">
        <div class="h3">What to show</div>
        <div class="row"><span class="grow">Vision</span><div class="seg">${[["normal", "Normal"], ["night", "Night"], ["heat", "Heat look"]].map(([k, n]) => `<button class="${m.vision === k ? "on" : ""}" data-act="mcVision" data-v="${k}">${n}</button>`).join("")}</div></div>
        ${m.vision === "night" ? `<div class="faint" style="font-size:12px;line-height:1.5">Like night-vision goggles: stacks frames to wipe out the grain and boosts the light. Still needs a little light (a screen, a lamp in another room).${MC?.camBoosted ? " Your camera's own exposure is turned up too." : ""}</div>`
          : m.vision === "heat" ? `<div class="faint" style="font-size:12px;line-height:1.5">Thermal-camera look. A webcam can't see real heat, so colors follow the light, and people glow hot because the AI finds them.</div>` : ""}
        ${tog("boxes", "Motion boxes", "fade 5 s after it stops")}
        ${tog("skeleton", "Skeleton lines", "on people")}
        ${tog("meters", "Meter cam", "red close, green far")}
        ${tog("mirror", "Mirror", "like a selfie")}
      </div>
      <div class="panel pad stack">
        <div class="row"><div class="h3 grow">Proximity sound</div><div class="toggle ${m.sound ? "on" : ""}" data-act="mcToggle" data-k="sound" title="Sound on/off"></div></div>
        <div class="faint" style="font-size:12px">A tone that plays the whole time: a deep hum when nothing's near, going up to a high whistle the closer something comes.</div>
        <div class="row"><span class="grow faint">Volume</span><input type="range" min="0" max="1" step="0.05" value="${m.volume}" id="mcVol" style="width:150px"></div>
        <div class="row"><span class="grow faint">Range</span><div class="seg">${[2, 4, 6, 10].map((d) => `<button class="${m.range === d ? "on" : ""}" data-act="mcRange" data-d="${d}">${d} m</button>`).join("")}</div></div>
      </div>
      <div class="panel pad stack">
        <div class="h3">Meters wrong?</div>
        <div class="faint" style="font-size:12px;line-height:1.55">One webcam can only guess distance (from how big a person looks), so numbers are "about". Stand 2 m from the camera with your whole upper body in view, then press:</div>
        <div class="row" style="gap:8px"><button class="btn sm primary grow" data-act="mcCal">I'm 2 m away</button>${m.scale !== 1 ? `<button class="btn sm ghost" data-act="mcCalReset">Reset</button>` : ""}</div>
      </div>
      <div class="faint" style="font-size:12px;padding:0 4px">Runs only on this PC. Nothing is recorded or saved. The camera turns off when you leave this page, unless it's live: then only your own devices (signed in to your VYRON account) can watch it on Stream, until you press Stop live.</div>
    </div>
  </div>`;
};
Object.assign(ACT, {
  mcToggle(el) { const k = el.dataset.k; ui.mc[k] = !ui.mc[k]; mcSave(); render(); },
  mcLive() {
    if (!LV || !MC || MC.status !== "on") return toast("Turn the camera on first.");
    if (LV.status !== "on") return toast(LV.status === "error" ? "Stream isn't connected: " + (LV.error === "SETUP" ? "it needs the Stream setup in Supabase." : LV.error) : "Stream is still connecting. Try again in a moment.", "error");
    if (LV.sharing) return toast("You're already live on Stream. Stop that first (Stream page).", "error");
    MC.liveStream = MC.live(30);
    LV.startShare(MC.liveStream, "Motion Cam", "smooth", { control: false });
    render(); toast("Motion Cam is live! Open Stream on your other device (same VYRON account) and press Watch.", "note");
  },
  mcLiveStop() { if (mcIsLive()) LV.stopShare(); MC.liveStream = null; render(); toast("Stopped. Motion Cam isn't live anymore."); },
  mcVision(el) { ui.mc.vision = el.dataset.v; mcSave(); render(); },
  mcRange(el) { ui.mc.range = Number(el.dataset.d); mcSave(); render(); },
  mcRetry() { MC?.start(ui.mc.cam).then(mcCams); },
  mcFull: () => $("#mcWrap")?.requestFullscreen?.().catch(() => {}),
  mcCal() {
    const raw = MC?.rawNearest;
    if (raw == null) return toast("Stand in front of the camera first, so it can see your shoulders.", "error");
    ui.mc.scale = 2 / raw; mcSave(); render(); toast("Got it: meters are tuned to your camera now.");
  },
  mcCalReset() { ui.mc.scale = 1; mcSave(); render(); },
});
document.addEventListener("input", (e) => {
  if (e.target.id !== "mcVol") return;
  ui.mc.volume = Number(e.target.value); mcSave(); // the tone follows it right away
});
document.addEventListener("change", (e) => {
  if (e.target.id !== "mcCamSel") return;
  ui.mc.cam = e.target.value; mcSave(); MC?.start(ui.mc.cam);
});
