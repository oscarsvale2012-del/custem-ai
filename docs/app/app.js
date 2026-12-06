/* VYRON phone app: log in with your VYRON account, control Claude on your PC, make a game, watch your PC's stream.
   It talks to VYRON on your PC through your account's private live channel (see renderer/stream.js). */
"use strict";
const APP_VERSION = "1.1.0";
const C = window.VYRON_CONFIG || {};
const URL0 = String(C.supabaseUrl || "").replace(/\/+$/, "");
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const ago = (t) => { if (!t) return ""; const s = Math.max(0, Math.round((Date.now() - t) / 1000)); return s < 60 ? "now" : s < 3600 ? Math.floor(s / 60) + " min" : s < 86400 ? Math.floor(s / 3600) + " h" : Math.floor(s / 86400) + " d"; };
const IC = {
  claude: '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M5.6 5.6l2.8 2.8M15.6 15.6l2.8 2.8M18.4 5.6l-2.8 2.8M8.4 15.6l-2.8 2.8"/>',
  game: '<rect x="2.5" y="7" width="19" height="11" rx="4"/><path d="M7 11v3M5.5 12.5h3M15.5 12h.01M18 13.5h.01"/>',
  stream: '<rect x="2.5" y="4" width="19" height="13" rx="2.5"/><path d="M8 21h8M12 17v4"/><circle cx="12" cy="10.5" r="1.6"/>',
  me: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
  back: '<path d="m15 5-7 7 7 7"/>', stop: '<rect x="6" y="6" width="12" height="12" rx="2"/>', x: '<path d="M6 6l12 12M18 6 6 18"/>',
  plus: '<path d="M12 5v14M5 12h14"/>', mouse: '<rect x="6" y="3" width="12" height="18" rx="6"/><path d="M12 7v4"/>',
  kbd: '<rect x="2.5" y="6" width="19" height="12" rx="2.5"/><path d="M6 10h.01M10 10h.01M14 10h.01M18 10h.01M8 14h8"/>', full: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
};
const ic = (n) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">${IC[n] || ""}</svg>`;

/* Some in-app browsers block saved data: then VYRON still opens and says to use Safari. */
const LS = {
  ok: (() => { try { localStorage.setItem("vyron.t", "1"); localStorage.removeItem("vyron.t"); return true; } catch { return false; } })(),
  get(k) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch { /* blocked */ } },
};
const MEM = {};

/* ---------------- account (Supabase Auth over REST, same as the website) ---------------- */
/* The login is saved twice: localStorage, and IndexedDB, which the iPhone writes to disk right away
   (localStorage can be lost when the app is closed straight after logging in). */
const IDB = {
  db: null,
  open() {
    if (this.db) return this.db;
    this.db = new Promise((ok, no) => { try { const r = indexedDB.open("vyron-app", 1); r.onupgradeneeded = () => r.result.createObjectStore("kv"); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); } catch (e) { no(e); } });
    return this.db;
  },
  async get(k) { try { const db = await this.open(); return await new Promise((ok) => { const q = db.transaction("kv").objectStore("kv").get(k); q.onsuccess = () => ok(q.result ?? null); q.onerror = () => ok(null); }); } catch { return null; } },
  async set(k, v) { try { const db = await this.open(); await new Promise((ok) => { const t = db.transaction("kv", "readwrite"); v == null ? t.objectStore("kv").delete(k) : t.objectStore("kv").put(v, k); t.oncomplete = ok; t.onerror = ok; t.onabort = ok; }); } catch { /* not available */ } },
};
const store = {
  get() { try { return JSON.parse(LS.get("vyron.app.session") || MEM.session || "null"); } catch { return null; } },
  set(s) {
    MEM.session = s ? JSON.stringify(s) : null;
    try { s ? localStorage.setItem("vyron.app.session", JSON.stringify(s)) : localStorage.removeItem("vyron.app.session"); } catch { /* blocked */ }
    IDB.set("session", MEM.session);
  },
};
let session = store.get();
/** Why the login screen is showing (a small line on it, to find problems). */
const why = { start: session ? "saved" : "none", idb: "?", out: LS.get("vyron.lastOut") || "" };
function friendly(status, j) {
  const raw = String(j?.msg || j?.error_description || j?.message || j?.error || "").trim(), r = (raw + " " + (j?.error_code || "")).toLowerCase();
  if (status === 429 || /rate limit|too many/.test(r)) return "Too many tries or emails. Wait a few minutes and try again.";
  if (/invalid login credentials|invalid_credentials/.test(r)) return "Wrong email or password.";
  if (/email not confirmed/.test(r)) return "Confirm your email first: log in with a code instead.";
  if (/already registered|user_already_exists/.test(r)) return "There's already an account with this email. Log in instead.";
  if (/refresh token/.test(r)) return "Your sign-in has expired. Log in again.";
  if (/token has expired or is invalid|otp_expired|invalid otp/.test(r)) return "That code is wrong or has expired. Ask for a new one.";
  if (/user not found|otp_disabled|signups not allowed for otp/.test(r)) return "No account with this email. Create one first.";
  return raw || `Something went wrong (${status}).`;
}
async function api(method, path, body, tok) {
  if (!URL0 || !C.supabaseKey) throw new Error("The VYRON account service isn't connected yet.");
  let r;
  try { r = await fetch(URL0 + path, { method, headers: { apikey: C.supabaseKey, "Content-Type": "application/json", Authorization: "Bearer " + (tok || C.supabaseKey) }, body: body === undefined ? undefined : JSON.stringify(body) }); }
  catch { throw new Error("Can't reach the VYRON account service. Check your internet."); }
  const t = await r.text(); let j = null; try { j = t ? JSON.parse(t) : null; } catch { /* */ }
  if (!r.ok) { const e = new Error(friendly(r.status, j)); e.status = r.status; throw e; }
  return j;
}
function keep(j) {
  session = { access: j.access_token, refresh: j.refresh_token, exp: Date.now() + (j.expires_in || 3600) * 1000, email: j.user?.email || session?.email || "", id: j.user?.id || session?.id || "" };
  store.set(session);
}
let refreshing = null;
async function token() {
  if (!session) throw new Error("Log in first.");
  if (Date.now() > session.exp - 60000) {
    refreshing = refreshing || api("POST", "/auth/v1/token?grant_type=refresh_token", { refresh_token: session.refresh }).then(keep).finally(() => { refreshing = null; });
    try { await refreshing; } catch (e) { if ((e.status === 400 || e.status === 401) && /expired/.test(e.message)) signOut(true, e.status + " " + e.message); throw e; }
  }
  return session.access;
}
const validEmail = (e) => /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(e);

/* ---------------- toasts ---------------- */
function toast(msg, bad) {
  const t = document.createElement("div");
  t.className = "toast" + (bad ? " bad" : "");
  t.textContent = msg;
  $("#toasts").appendChild(t);
  setTimeout(() => { t.classList.add("out"); setTimeout(() => t.remove(), 300); }, bad ? 5000 : 2600);
}

/* ---------------- the link to your PC ---------------- */
const ui = { tab: LS.get("vyron.tab") || "claude", task: null, taskData: null, taskLoading: false, revise: null, busy: false, auth: { mode: "login", pending: null, msg: "", bad: false }, update: null };
let LV = null, RC = null, pinger = null;
function deviceId() { let id = LS.get("vyron.phoneId") || MEM.phoneId; if (!id) { id = "p" + Math.random().toString(36).slice(2, 12); MEM.phoneId = id; LS.set("vyron.phoneId", id); } return id; }
function phoneName() { const u = navigator.userAgent; return /iPad/.test(u) ? "iPad" : /iPhone/.test(u) ? "iPhone" : /Android/.test(u) ? "Phone" : "VYRON app"; }
function connect() {
  if (LV || !session) return;
  LV = new VStream.Live({
    getAuth: async () => ({ url: URL0, key: C.supabaseKey, token: await token(), userId: session.id, name: phoneName() }),
    deviceId: deviceId(), WebSocket, RTCPeerConnection: window.RTCPeerConnection,
    onChange: () => { if (LV.status === "on" && !LV.__pinged) { LV.__pinged = true; RC.ping(); } if (LV.status !== "on") LV.__pinged = false; draw(); },
    onEvent: (type, d) => {
      if (type === "live") toast(`${d.name} is live: ${d.title}`);
      if (type === "ended") { toast("The stream ended."); closeWatch(); }
      if (type === "ctl-ok") toast("You're in control. Tap = click, drag = drag, hold = right-click, two fingers = scroll.");
      if (type === "ctl-end") { toast(VStream.CTL_WHY[d.why] || "Control ended."); $("#kbd")?.blur(); }
    },
  });
  RC = new VStream.RemoteClient({ live: LV, onChange: () => { draw(); syncTask(); } });
  LV.start();
  pinger = setInterval(() => { if (document.visibilityState === "visible") RC.ping(); draw(); }, 15000);
}
function disconnect() { clearInterval(pinger); try { LV?.stop(); } catch { /* */ } LV = null; RC = null; }
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState !== "visible" || !session) return;
  if (LV && !LV.ws && LV.status !== "error") LV.start(); // iPhone closes connections while the app is in the background
  else if (LV && LV.status === "error") { disconnect(); connect(); }
  RC?.ping(); checkUpdate(false);
});
const pc = () => RC?.pc() || null;
async function act(method, ...args) {
  try { return await RC.call(method, ...args); }
  catch (e) { toast(e.message, true); throw e; }
}

/* the chat you have open: fetched again when the PC says it changed */
async function syncTask(force) {
  if (!ui.task || ui.tab !== "claude" || ui.taskLoading || !pc()) return;
  const t = pc().state?.claude?.tasks?.find((x) => x.id === ui.task);
  const stamp = t ? t.at + ":" + t.busy + ":" + (t.now || "") : "gone";
  if (!force && ui.taskData && ui.taskData.stamp === stamp) return;
  ui.taskLoading = true;
  try { const d = await RC.call("task", ui.task); d.stamp = stamp; ui.taskData = d; }
  catch (e) { if (!ui.taskData) ui.taskData = { error: e.message, messages: [] }; }
  ui.taskLoading = false; draw(true);
}

/* ---------------- drawing ---------------- */
let lastContent = "";
function draw(scrollEnd) {
  if (!session) return drawAuth();
  document.body.classList.remove("auth");
  const p = pc(), S = p?.state || {};
  const status = !LV || LV.status === "connecting" || LV.status === "off" ? `<span class="pill"><i class="spin"></i>Connecting</span>`
    : LV.status === "error" ? `<span class="pill bad">${LV.error === "SETUP" ? "Setup missing" : "Offline"}</span>`
    : p ? `<span class="pill ok"><i class="dot"></i>${esc(p.name)}</span>` : `<span class="pill warn">PC offline</span>`;
  setHtml($("#top"), `<img src="icon.png" alt=""><b>VYRON</b><div class="grow"></div>${status}`);
  // Claude wants to use your PC / an update is ready
  const ask = (S.asks || [])[0];
  setHtml($("#banner"), (ui.update ? `<button class="bar upd" data-a="update">Update ready (${esc(ui.update.version)}). Tap to update</button>` : "")
    + (ask ? `<div class="bar ask"><div><b>Claude wants to use your PC</b><span>${esc(ask.what)}</span></div><div class="row"><button class="btn sm" data-a="ask" data-id="${esc(ask.id)}" data-v="deny">Deny</button><button class="btn sm pri" data-a="ask" data-id="${esc(ask.id)}" data-v="allow">Allow</button></div></div>` : ""));
  const tabs = [["claude", "Claude"], ["game", "Make a game"], ["stream", "Stream"], ["me", "Me"]];
  const liveN = LV ? LV.liveList().length : 0;
  setHtml($("#tabs"), tabs.map(([k, n]) => `<button class="${ui.tab === k ? "on" : ""}" data-a="tab" data-t="${k}">${ic(k)}<span>${n}</span>${k === "stream" && liveN ? `<i class="badge">${liveN}</i>` : ""}${k === "claude" && S.claude?.running ? `<i class="badge g">${S.claude.running}</i>` : ""}</button>`).join(""));
  const el = $("#content");
  const near = el.scrollHeight - el.scrollTop - el.clientHeight < 120;
  const html = VIEW[ui.tab](p, S);
  if (html !== lastContent) { el.innerHTML = html; lastContent = html; }
  if (scrollEnd === true && near || scrollEnd === "jump") el.scrollTop = el.scrollHeight;
  // the message box at the bottom
  const comp = $("#composer"), input = $("#input");
  const place = ui.tab === "claude" ? (ui.task ? "Message Claude…" : "Start a new chat with Claude…") : ui.tab === "game" ? (ui.revise ? "What should change in the plan?" : "Describe your game idea…") : null;
  comp.hidden = !place || !p;
  if (place && input.placeholder !== place) input.placeholder = place;
  $("#send").disabled = ui.busy;
}
function setHtml(el, h) { if (el.__h !== h) { el.innerHTML = h; el.__h = h; } }
const empty = (t, s) => `<div class="empty"><b>${esc(t)}</b><span>${esc(s)}</span></div>`;
const offline = () => !LV || LV.status === "connecting" ? empty("Connecting…", "Finding VYRON on your PC.")
  : LV.status === "error" ? empty(LV.error === "SETUP" ? "One setup step is missing" : "Can't connect", LV.error === "SETUP" ? "Run the Stream SQL in Supabase (SUPABASE-SETUP.md, step 8)." : LV.error)
  : empty("Your PC is offline", "Open VYRON on your PC (it can stay in the tray), signed in to the same account.");

const VIEW = {};
VIEW.claude = (p, S) => {
  if (!p) return offline();
  if (ui.task) {
    const d = ui.taskData, t = (S.claude?.tasks || []).find((x) => x.id === ui.task);
    const msgs = d?.messages || [];
    return `<div class="chathead"><button class="btn icon" data-a="back">${ic("back")}</button><b class="ell grow">${esc(t?.title || d?.title || "Chat")}</b>${t?.busy ? `<button class="btn sm bad" data-a="stop">${ic("stop")}Stop</button>` : ""}</div>
      <div class="msgs">${!d ? `<div class="empty"><i class="spin"></i></div>` : d.error ? empty("Couldn't load this chat", d.error) : msgs.length ? msgs.map((m) => `<div class="msg ${m.role}">${fmt(m.text)}</div>`).join("") : empty("No messages yet", "Write to Claude below.")}
      ${t?.busy ? `<div class="msg working"><i class="spin"></i>${esc(t.now || "Claude is working…")}</div>` : t?.queued ? `<div class="msg working">Waiting for a free Claude slot…</div>` : ""}</div>`;
  }
  const tasks = S.claude?.tasks || [];
  return `${S.claude?.loggedIn === false ? `<div class="note bad">Claude isn't signed in on your PC. Sign in to Claude in VYRON on your PC.</div>` : ""}
    <div class="sec">Chats ${S.project ? `<span class="faint">· ${esc(S.project)}</span>` : ""}</div>
    ${tasks.length ? tasks.map((t) => `<button class="card task" data-a="open" data-id="${esc(t.id)}"><div class="row"><b class="ell grow">${esc(t.title)}</b>${t.busy ? `<i class="spin"></i>` : t.queued ? `<span class="faint">waiting</span>` : `<span class="faint">${ago(t.at)}</span>`}</div><span class="ell2">${esc(t.busy && t.now ? t.now : t.last || "No answer yet")}</span></button>`).join("")
      : empty("No chats yet", "Write below to start one. Claude works on your PC.")}`;
};
VIEW.game = (p, S) => {
  if (!p) return offline();
  const teams = S.teams || [];
  const card = (t) => {
    const head = t.plan ? esc(t.plan.title) : esc(t.idea || "New game");
    const state = { planning: ["Planning…", ""], revising: ["Changing the plan…", ""], proposed: ["Plan ready", "ok"], building: [t.phase === "map" ? "Building the map" : "Building", "ok"], failed: ["Needs a change", "bad"], done: ["Done", "ok"], stopped: ["Stopped", ""] }[t.status] || [t.status, ""];
    return `<div class="card"><div class="row"><b class="grow">${head}</b><span class="pill ${state[1]}">${/ing…$/.test(state[0]) ? `<i class="spin"></i>` : ""}${esc(state[0])}</span></div>
      ${t.plan ? `<p>${esc(t.plan.summary)}</p>${t.plan.features?.length ? `<ul>${t.plan.features.map((f) => `<li>${esc(f)}</li>`).join("")}</ul>` : ""}` : ""}
      ${t.error ? `<div class="note bad">${esc(t.error)}</div>` : ""}
      <div class="row gap">${t.status === "proposed" ? `<button class="btn pri grow" data-a="accept" data-id="${esc(t.id)}">Accept and build</button>` : ""}
        ${["proposed", "failed"].includes(t.status) ? `<button class="btn ${ui.revise === t.id ? "pri" : ""}" data-a="revise" data-id="${esc(t.id)}">${ui.revise === t.id ? "Cancel change" : "Change"}</button>` : ""}
        ${t.cofounderTaskId ? `<button class="btn" data-a="openTask" data-id="${esc(t.cofounderTaskId)}">Co-Founder chat</button>` : ""}</div></div>`;
  };
  return `<div class="hero"><b>Make a Roblox game</b><span>Tell the Co-Founder your idea below. It makes a plan, you accept it, and the team builds it in Roblox Studio on your PC.</span></div>
    ${teams.length ? `<div class="sec">Your games</div>${teams.map(card).join("")}` : ""}`;
};
VIEW.stream = () => {
  const lives = LV ? LV.liveList() : [];
  return `<div class="sec">Live on your account</div>
    ${lives.length ? lives.map((l) => `<div class="card row"><span class="live">LIVE</span><div class="grow" style="min-width:0"><b class="ell">${esc(l.name)}</b><span class="faint ell">${esc(l.title)}</span></div><button class="btn pri" data-a="watch" data-id="${esc(l.id)}">Watch</button></div>`).join("")
      : !LV || LV.status !== "on" ? offline() : empty("Nothing live right now", "On your PC, open VYRON → Stream → Go live. It shows up here.")}`;
};
VIEW.me = () => {
  const pcs = RC ? RC.pcList() : [];
  return `<div class="card"><div class="sec" style="margin:0 0 6px">Account</div><b>${esc(session.email || "Signed in")}</b></div>
    <div class="card"><div class="sec" style="margin:0 0 6px">Your PCs</div>${pcs.length ? pcs.map((x) => `<button class="pc ${pc()?.id === x.id ? "on" : ""}" data-a="pickPc" data-id="${esc(x.id)}"><i class="dot"></i>${esc(x.name)}</button>`).join("") : `<span class="faint">No PC online. Open VYRON on your PC.</span>`}</div>
    <div class="card"><div class="sec" style="margin:0 0 6px">App</div><div class="row"><span class="grow">VYRON app ${APP_VERSION}${ui.update ? ` · <b class="okc">${esc(ui.update.version)} ready</b>` : ""}</span><button class="btn pri" data-a="update">${ui.update ? "Update now" : "Check for update"}</button></div></div>
    <button class="btn wide bad" data-a="signOut">Sign out</button>`;
};
/** Claude's text: keeps line breaks, shows `code` and **bold**. */
function fmt(t) {
  return esc(t).replace(/```[\w-]*\n?([\s\S]*?)```/g, (_m, c) => `<pre>${c}</pre>`).replace(/`([^`\n]+)`/g, "<code>$1</code>").replace(/\*\*([^*\n]+)\*\*/g, "<b>$1</b>").replace(/\n/g, "<br>");
}

/* ---------------- sign in ---------------- */
function drawAuth() {
  document.body.classList.add("auth");
  $("#composer").hidden = true; $("#tabs").innerHTML = ""; $("#top").innerHTML = ""; $("#banner").innerHTML = ""; $("#top").__h = $("#tabs").__h = $("#banner").__h = "";
  const A = ui.auth, standalone = navigator.standalone || matchMedia("(display-mode: standalone)").matches;
  const msg = A.msg ? `<div class="note ${A.bad ? "bad" : ""}">${esc(A.msg)}</div>` : "";
  let form;
  if (A.pending) form = `<p class="faint">We emailed a code to <b>${esc(A.pending.email)}</b>.</p><input id="code" inputmode="numeric" autocomplete="one-time-code" placeholder="Code from the email">${msg}<button class="btn pri wide" data-a="verify">Continue</button><button class="link" data-a="authMode" data-m="${A.mode}">Use another email</button>`;
  else if (A.mode === "code") form = `<input id="email" type="email" autocomplete="email" placeholder="Email">${msg}<button class="btn pri wide" data-a="sendCode">Email me a code</button><button class="link" data-a="authMode" data-m="login">Log in with password</button>`;
  else if (A.mode === "signup") form = `<input id="email" type="email" autocomplete="email" placeholder="Email"><input id="pw" type="password" autocomplete="new-password" placeholder="Password (8+ characters)">${msg}<button class="btn pri wide" data-a="signUp">Create account</button><button class="link" data-a="authMode" data-m="login">I already have an account</button>`;
  else form = `<input id="email" type="email" autocomplete="email" placeholder="Email"><input id="pw" type="password" autocomplete="current-password" placeholder="Password">${msg}<button class="btn pri wide" data-a="signIn">Log in</button><button class="link" data-a="authMode" data-m="code">Log in with an email code</button><button class="link" data-a="authMode" data-m="signup">Create an account</button>`;
  const blocked = !LS.ok ? `<div class="note bad" style="text-align:left"><b>Your iPhone blocks saved data</b>, so VYRON forgets your login when it closes. Fix: <b>Settings → Apps → Safari</b> → turn off <b>Block All Cookies</b>. Then open VYRON again.</div>` : "";
  const info = `<div class="faint" style="font-size:10.5px;margin-top:10px">v${APP_VERSION} · storage ${LS.ok ? "ok" : "blocked"} · saved login: ${why.start}/${why.idb}${why.out ? " · last logout: " + esc(why.out) : ""}</div>`;
  const html = `<div class="login"><img src="icon.png" alt="">${blocked}<h1>VYRON</h1><p class="faint">Log in with your VYRON account to control Claude on your PC.</p>${form}${info}
    ${standalone ? "" : `<div class="install"><b>Put VYRON on your Home Screen</b><span>${inApp() ? "You're in another app's browser. Open this page in <b>Safari</b> first (the compass or “Open in Safari” button), then tap" : "In Safari, tap"} <b>Share</b> → <b>Add to Home Screen</b>. VYRON then opens like a normal app.</span></div>`}</div>`;
  if (html !== lastContent) { $("#content").innerHTML = html; lastContent = html; }
}
const val = (id) => ($("#" + id)?.value || "").trim();
/** Not Safari itself (an app's built-in browser, Chrome…): Add to Home Screen only works from Safari. */
function inApp() { const u = navigator.userAgent; return !LS.ok || !/Safari\//.test(u) || /CriOS|FxiOS|EdgiOS|GSA\//.test(u); }
const say = (msg, bad) => { ui.auth.msg = msg; ui.auth.bad = !!bad; lastContent = ""; drawAuth(); };
async function signedIn(j) {
  keep(j);
  if (!session.id) { const u = await api("GET", "/auth/v1/user", undefined, session.access); session.id = u.id; session.email = u.email; store.set(session); }
  ui.auth = { mode: "login", pending: null, msg: "", bad: false }; lastContent = "";
  connect(); draw();
}
function signOut(expired, reason) {
  LS.set("vyron.lastOut", (expired ? "expired: " + (reason || "") : "you signed out") + " · " + new Date().toLocaleString());
  const s = session; session = null; store.set(null); disconnect(); closeWatch(); ui.task = null; ui.taskData = null; lastContent = "";
  if (s && !expired) api("POST", "/auth/v1/logout", {}, s.access).catch(() => {});
  if (expired) ui.auth.msg = "Your sign-in has expired. Log in again.";
  draw();
}

/* ---------------- watching a stream ---------------- */
function openWatch() { $("#watch").hidden = false; drawWatch(); }
function drawWatch() {
  const w = LV?.watching; if (!w) return closeWatch();
  const l = LV.lives.get(w.id);
  const v = $("#video");
  if (w.stream && v.srcObject !== w.stream) { v.srcObject = w.stream; v.play().catch(() => { v.muted = true; v.play().catch(() => {}); }); }
  const c = w.ctl, keys = c === "on" ? `<div class="ctlKeys">${[["Esc", 27], ["Tab", 9], ["⌫", 8], ["Enter", 13], ["←", 37], ["↑", 38], ["↓", 40], ["→", 39]].map(([n, k]) => `<button class="btn" data-a="key" data-k="${k}">${n}</button>`).join("")}</div>` : "";
  const ctlBtn = c === "on" ? `<button class="btn icon" data-a="kbdOpen">${ic("kbd")}</button><button class="btn stopc" data-a="ctlStop">Stop</button>`
    : c === "asking" ? `<span class="faint">Waiting for Allow…</span><button class="btn" data-a="ctlStop">Cancel</button>`
    : LV.canAskControl() ? `<button class="btn pri" data-a="ctlAsk">${ic("mouse")}Control</button>` : "";
  $("#watch").classList.toggle("ctl", c === "on");
  setHtml($("#watchBar"), `${keys}${w.ctlError && !c ? `<div class="faint ctlMsg">${esc(w.ctlError)}</div>` : ""}<div class="wrow"><span class="live">LIVE</span><b class="ell grow">${esc(l?.name || "")}</b>${w.state === "live" ? "" : w.state === "failed" ? `<span class="faint ell">${esc(w.error || "Couldn't connect")}</span>` : `<i class="spin"></i>`}${ctlBtn}${c === "on" ? "" : `<button class="btn icon" data-a="full">${ic("full")}</button>`}<button class="btn icon" data-a="unwatch">${ic("x")}</button></div>`);
}
/* Remote control with your fingers: tap = click, drag = drag, hold = right-click, two fingers = scroll. */
(() => {
  const on = () => LV?.watching?.ctl === "on";
  const point = (t) => {
    const v = $("#video"); if (!v || !v.videoWidth) return null;
    const r = v.getBoundingClientRect(), k = Math.min(r.width / v.videoWidth, r.height / v.videoHeight);
    const cw = v.videoWidth * k, ch = v.videoHeight * k;
    const x = (t.clientX - r.left - (r.width - cw) / 2) / cw, y = (t.clientY - r.top - (r.height - ch) / 2) / ch;
    return x < 0 || y < 0 || x > 1 || y > 1 ? null : { x, y };
  };
  let g = null; // { start, last, at, drag, done, two, y, hold }
  const send = (ev) => LV?.input(ev);
  const v = () => $("#video");
  document.addEventListener("touchstart", (e) => {
    if (e.target !== v() || !on()) return;
    e.preventDefault();
    if (e.touches.length >= 2) { if (g?.drag) send({ k: "up", b: "left", ...g.last }); clearTimeout(g?.hold); const t0 = e.touches[0], t1 = e.touches[1]; g = { two: true, y: (t0.clientY + t1.clientY) / 2, x: (t0.clientX + t1.clientX) / 2, p: point(t0) || { x: 0.5, y: 0.5 } }; return; }
    const p = point(e.touches[0]); if (!p) { g = null; return; }
    g = { start: p, last: p, sx: e.touches[0].clientX, sy: e.touches[0].clientY, drag: false, done: false };
    const me = g;
    g.hold = setTimeout(() => { if (g === me && !me.drag) { me.done = true; send({ k: "move", ...p }); send({ k: "down", b: "right", ...p }); send({ k: "up", b: "right", ...p }); navigator.vibrate?.(20); } }, 550);
  }, { passive: false });
  document.addEventListener("touchmove", (e) => {
    if (e.target !== v() || !on() || !g) return;
    e.preventDefault();
    if (g.two) {
      if (e.touches.length < 2) return;
      const t0 = e.touches[0], t1 = e.touches[1], y = (t0.clientY + t1.clientY) / 2, x = (t0.clientX + t1.clientX) / 2;
      const dy = (g.y - y) * 3, dx = (g.x - x) * 3;
      if (Math.abs(dy) >= 8 || Math.abs(dx) >= 8) { send({ k: "wheel", ...g.p, dx: Math.round(dx), dy: Math.round(dy) }); g.y = y; g.x = x; }
      return;
    }
    if (g.done) return;
    const t = e.touches[0], p = point(t); if (!p) return;
    if (!g.drag && Math.hypot(t.clientX - g.sx, t.clientY - g.sy) > 10) { g.drag = true; clearTimeout(g.hold); send({ k: "move", ...g.start }); send({ k: "down", b: "left", ...g.start }); }
    if (g.drag) { g.last = p; send({ k: "move", ...p }); }
  }, { passive: false });
  const end = (e) => {
    if (e.target !== v() || !g) return;
    if (on()) e.preventDefault();
    if (e.touches.length) return;
    const x = g; g = null; clearTimeout(x.hold);
    if (!on() || x.two || x.done) return;
    if (x.drag) send({ k: "up", b: "left", ...x.last });
    else { send({ k: "move", ...x.start }); send({ k: "down", b: "left", ...x.start }); send({ k: "up", b: "left", ...x.start }); }
  };
  document.addEventListener("touchend", end, { passive: false });
  document.addEventListener("touchcancel", end, { passive: false });
  // The phone keyboard: letters are typed as text, special keys as keys.
  const kbd = () => $("#kbd");
  document.addEventListener("beforeinput", (e) => {
    if (e.target !== kbd()) return;
    e.preventDefault();
    if (!on()) return;
    if (e.inputType === "insertText" && e.data) send({ k: "text", s: e.data });
    else if (e.inputType === "insertLineBreak" || e.inputType === "insertParagraph") A.key({ dataset: { k: 13 } });
    else if (e.inputType === "deleteContentBackward") A.key({ dataset: { k: 8 } });
  });
  document.addEventListener("keydown", (e) => {
    if (e.target !== kbd() || !on()) return;
    const vk = { Backspace: 8, Enter: 13, Tab: 9, Escape: 27, ArrowLeft: 37, ArrowUp: 38, ArrowRight: 39, ArrowDown: 40 }[e.key];
    if (vk) { e.preventDefault(); A.key({ dataset: { k: vk } }); }
  });
})();
function closeWatch() { const v = $("#video"); if (v) v.srcObject = null; $("#watch").hidden = true; if (LV?.watching) LV.stopWatching(); }
setInterval(() => { if (!$("#watch").hidden) drawWatch(); }, 700);

/* ---------------- updates ----------------
   The app always opens the newest version when there's internet. "Update" checks right away and reloads. */
const newer = (a, b) => { const x = String(a).split(".").map(Number), y = String(b).split(".").map(Number); for (let i = 0; i < 3; i++) { if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0); } return false; };
async function checkUpdate(manual) {
  try {
    const j = await (await fetch("version.json?t=" + Date.now(), { cache: "no-store" })).json();
    if (newer(j.version, APP_VERSION)) { ui.update = j; draw(); if (manual) return doUpdate(); }
    else if (manual) toast(`You have the newest version (${APP_VERSION}).`);
  } catch { if (manual) toast("Couldn't check for updates. Check your internet.", true); }
}
async function doUpdate() {
  toast("Updating VYRON…");
  try { const reg = await navigator.serviceWorker?.getRegistration(); await reg?.update(); } catch { /* */ }
  try { for (const k of await caches.keys()) await caches.delete(k); } catch { /* */ }
  location.reload();
}

/* ---------------- taps ---------------- */
const A = {
  tab: (el) => { ui.tab = el.dataset.t; LS.set("vyron.tab", ui.tab); ui.revise = null; draw("jump"); if (ui.tab === "claude") syncTask(true); },
  open: (el) => { ui.task = el.dataset.id; ui.taskData = null; draw(); syncTask(true).then(() => draw("jump")); },
  openTask: (el) => { ui.tab = "claude"; A.open(el); },
  back: () => { ui.task = null; ui.taskData = null; draw(); },
  stop: () => act("claudeStop", ui.task).then(() => toast("Stopped.")),
  ask: (el) => act("pcAnswer", el.dataset.id, el.dataset.v).then(() => toast(el.dataset.v === "allow" ? "Allowed." : "Denied.")),
  accept: (el) => act("teamAccept", el.dataset.id).then(() => toast("The team is building your game!")),
  revise: (el) => { ui.revise = ui.revise === el.dataset.id ? null : el.dataset.id; draw(); if (ui.revise) $("#input").focus(); },
  watch: (el) => { LV.watch(el.dataset.id); openWatch(); },
  unwatch: () => closeWatch(),
  ctlAsk: () => { if (LV?.askControl(phoneName())) { toast("Asked. Press Allow on your PC."); drawWatch(); } },
  ctlStop: () => { LV?.input({ k: "release" }); LV?.releaseControl(); $("#kbd")?.blur(); drawWatch(); },
  kbdOpen: () => { const k = $("#kbd"); k.value = ""; k.focus(); },
  key: (el) => { const vk = +el.dataset.k; if (LV?.input({ k: "key", vk, down: true })) LV.input({ k: "key", vk, down: false }); },
  full: () => { const v = $("#video"); (v.webkitEnterFullscreen ? v.webkitEnterFullscreen() : v.requestFullscreen?.()); },
  pickPc: (el) => { RC.want = el.dataset.id; draw(); },
  update: () => (ui.update ? doUpdate() : checkUpdate(true)),
  signOut: () => signOut(false),
  authMode: (el) => { ui.auth = { mode: el.dataset.m, pending: null, msg: "", bad: false }; lastContent = ""; drawAuth(); },
  async signIn() { const email = val("email").toLowerCase(), pw = $("#pw").value; if (!validEmail(email)) throw new Error("Type a valid email address."); if (!pw) throw new Error("Type your password."); await signedIn(await api("POST", "/auth/v1/token?grant_type=password", { email, password: pw })); },
  async signUp() {
    const email = val("email").toLowerCase(), pw = $("#pw").value;
    if (!validEmail(email)) throw new Error("Type a valid email address."); if (pw.length < 8) throw new Error("Use a password with at least 8 characters.");
    const j = await api("POST", "/auth/v1/signup", { email, password: pw });
    if (j?.access_token) return signedIn(j);
    ui.auth.pending = { email, kind: "signup" }; say("");
  },
  async sendCode() { const email = val("email").toLowerCase(); if (!validEmail(email)) throw new Error("Type a valid email address."); await api("POST", "/auth/v1/otp", { email, create_user: false }); ui.auth.pending = { email, kind: "login" }; say(""); },
  async verify() {
    const p = ui.auth.pending, code = val("code").replace(/\s+/g, "");
    if (!/^\d{6,10}$/.test(code)) throw new Error("Type the code from the email.");
    await signedIn(await api("POST", "/auth/v1/verify", { type: p.kind === "signup" ? "signup" : "email", email: p.email, token: code }));
  },
};
document.addEventListener("click", async (e) => {
  const el = e.target.closest("[data-a]"); if (!el || !A[el.dataset.a] || el.disabled) return;
  e.preventDefault();
  if (!session && ["signIn", "signUp", "sendCode", "verify"].includes(el.dataset.a)) {
    el.disabled = true;
    try { await A[el.dataset.a](el); } catch (err) { say(err.message, true); } finally { el.disabled = false; }
    return;
  }
  try { await A[el.dataset.a](el); } catch { /* shown as a toast */ }
});
document.addEventListener("keydown", (e) => { if (e.key === "Enter" && !session && e.target.matches(".login input")) $(".login .btn.pri")?.click(); });

/* the message box: chat with Claude, start a chat, or describe a game */
const input = $("#input");
input.addEventListener("input", () => { input.style.height = "auto"; input.style.height = Math.min(input.scrollHeight, 140) + "px"; });
input.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && matchMedia("(pointer:fine)").matches) { e.preventDefault(); $("#composer").requestSubmit(); } });
$("#composer").addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = input.value.trim(); if (!text || ui.busy) return;
  ui.busy = true; draw();
  try {
    if (ui.tab === "claude" && ui.task) { await act("claudeSend", text, ui.task); }
    else if (ui.tab === "claude") { const id = await act("claudeStartTask", text, text.slice(0, 40)); ui.task = id; ui.taskData = null; }
    else if (ui.tab === "game" && ui.revise) { await act("teamRevise", ui.revise, text); ui.revise = null; toast("The Co-Founder is changing the plan."); }
    else if (ui.tab === "game") { await act("teamPlan", text, [], {}, null); toast("The Co-Founder is making a plan. It shows up here."); }
    input.value = ""; input.style.height = "auto";
  } catch { /* toast shown */ }
  ui.busy = false; draw(); syncTask(true).then(() => draw("jump"));
});

/* ---------------- start ---------------- */
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
try { navigator.storage?.persist?.().catch(() => {}); } catch { /* not supported */ }
(async () => {
  // localStorage lost the login? Take it from IndexedDB.
  const saved = await IDB.get("session");
  why.idb = saved ? "saved" : "none";
  if (!session && saved) { try { session = JSON.parse(saved); LS.set("vyron.app.session", saved); } catch { /* broken */ } }
  else if (session && !saved) IDB.set("session", JSON.stringify(session)); // logged in before this version: save the second copy now
  if (session && !session.id) { LS.set("vyron.lastOut", "saved login had no account id · " + new Date().toLocaleString()); session = null; store.set(null); }
  if (session) connect();
  lastContent = ""; draw();
})();
draw();
checkUpdate(false);
