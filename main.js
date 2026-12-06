// VYRON — Electron main process. Hosts the backend and the window.
const { app, BrowserWindow, ipcMain, dialog, safeStorage, shell, session, Tray, Menu, Notification, nativeImage, screen, globalShortcut, desktopCapturer } = require("electron");
const os = require("os");
const path = require("path");
const fs = require("fs");
const { Backend } = require("./src/core");
const { dispatch, lockedState } = require("./src/api");
const { AccountManager, loadAccountConfig } = require("./src/account");
const { ControlServer } = require("./src/control");
const { RemoteInput } = require("./src/remote-input");

let win;
let backend;
let auth;
let control;
let started = false;
let quitting = false;

app.setName("VYRON");
// Testing: run a separate copy with its own data (and its own single-instance lock).
if (process.env.VYRON_DATA_DIR) app.setPath("userData", process.env.VYRON_DATA_DIR);
if (process.platform === "win32") app.setAppUserModelId("com.vyron.app");

// Only one VYRON window at a time: opening it again focuses the running one.
const gotLock = app.requestSingleInstanceLock();
if (!gotLock) app.quit();
app.on("second-instance", () => { if (win) { if (win.isMinimized()) win.restore(); win.show(); win.focus(); } });

/* Earlier versions were called AgentForge. Move their data (projects, agents,
   encrypted keys, Roblox sign-in) to VYRON's folder on first start. The
   "Local State" file holds the key that decrypts saved secrets, so it moves too. */
(function migrateFromAgentForge() {
  try {
    const newDir = app.getPath("userData");
    const oldDir = path.join(app.getPath("appData"), "AgentForge");
    if (path.resolve(oldDir).toLowerCase() === path.resolve(newDir).toLowerCase()) return;
    if (!fs.existsSync(path.join(oldDir, "agentforge-data.json")) || fs.existsSync(path.join(newDir, "agentforge-data.json"))) return;
    fs.mkdirSync(newDir, { recursive: true });
    for (const item of ["agentforge-data.json", "Local State", "history", "snapshots", "Partitions"]) {
      const from = path.join(oldDir, item);
      if (fs.existsSync(from)) fs.cpSync(from, path.join(newDir, item), { recursive: true });
    }
  } catch (e) {
    console.error("Could not move AgentForge data:", e.message);
  }
})();

const encrypt = (s) => (safeStorage.isEncryptionAvailable() ? "enc:" + safeStorage.encryptString(s).toString("base64") : "plain:" + Buffer.from(s).toString("base64"));
const decrypt = (s) => {
  if (s.startsWith("enc:")) return safeStorage.decryptString(Buffer.from(s.slice(4), "base64"));
  if (s.startsWith("plain:")) return Buffer.from(s.slice(6), "base64").toString();
  return s; // v0.1 stored plain values
};

/* ---------- Roblox account session ----------
   The user signs in on roblox.com in its own window. The session lives in a
   separate, persistent cookie store that is only used for roblox.com requests
   and never reaches the interface. */
const ROBLOX_PARTITION = "persist:roblox";
const rbx = () => session.fromPartition(ROBLOX_PARTITION);
const isRoblox = (u) => { try { const h = new URL(u).hostname; return new URL(u).protocol === "https:" && (h === "roblox.com" || h.endsWith(".roblox.com")); } catch { return false; } };
const hasRobloxSession = async () => (await rbx().cookies.get({ domain: "roblox.com", name: ".ROBLOSECURITY" })).length > 0;

const robloxHost = {
  // picture sheets are cut in the backend; Electron reads and writes the pictures
  decodeImage: (buf) => { const im = nativeImage.createFromBuffer(buf); if (im.isEmpty()) return null; const s = im.getSize(); return { width: s.width, height: s.height, data: im.toBitmap() }; },
  encodePng: (p) => nativeImage.createFromBitmap(p.data, { width: p.width, height: p.height }).toPNG(),
  robloxFetch: (url) => {
    if (!isRoblox(url)) throw new Error("Only roblox.com can be called with the Roblox session");
    return rbx().fetch(url, { headers: { Accept: "application/json" } });
  },
  robloxLogin: () => new Promise((resolve) => {
    const w = new BrowserWindow({
      parent: win, modal: true, width: 520, height: 780, title: "Sign in to Roblox", autoHideMenuBar: true, backgroundColor: "#ffffff",
      webPreferences: { partition: ROBLOX_PARTITION, contextIsolation: true, nodeIntegration: false, sandbox: true },
    });
    const done = async (url) => {
      if (!/\/(login|newlogin|signup|account\/signupredir)/i.test(new URL(url).pathname) && (await hasRobloxSession())) w.close();
    };
    w.webContents.on("did-navigate", (_e, url) => done(url).catch(() => {}));
    w.webContents.on("did-navigate-in-page", (_e, url) => done(url).catch(() => {}));
    // Stay on roblox.com; anything else opens in the normal browser.
    w.webContents.on("will-navigate", (e, url) => { if (!isRoblox(url)) { e.preventDefault(); shell.openExternal(url); } });
    w.webContents.setWindowOpenHandler(({ url }) => { if (/^https:\/\//.test(url)) shell.openExternal(url); return { action: "deny" }; });
    w.on("closed", () => resolve());
    w.loadURL("https://www.roblox.com/login");
  }),
  robloxLogout: async () => { await rbx().clearStorageData(); },
};

/* ---------- ChatGPT inside VYRON ----------
   Its own window with its own saved login (separate from Roblox and the interface). The prompt arrives filled in,
   the user presses Enter and Download, and the picture lands in the images folder under the right name. */
const CHATGPT_PARTITION = "persist:chatgpt";
const LOGIN_HOST = /(^|\.)(chatgpt\.com|openai\.com|google\.com|live\.com|microsoftonline\.com|microsoft\.com|apple\.com|icloud\.com)$/;
let gptWin = null, gptFor = null;
function gptSession() {
  const ses = session.fromPartition(CHATGPT_PARTITION);
  if (!ses.__vyron) {
    ses.__vyron = true;
    ses.setUserAgent(ses.getUserAgent().replace(/\s(Electron|VYRON|vyron)\/\S+/g, "")); // a normal Chrome to the sign-in pages
    ses.on("will-download", (_e, item) => {
      const id = gptFor, target = backend.picturePathFor(id, item.getFilename()), part = target + ".part";
      item.setSavePath(part);
      item.once("done", (_d, state) => {
        if (state !== "completed") { fs.rm(part, { force: true }, () => {}); return; }
        try { fs.renameSync(part, target); } catch (err) { backend.log(`Couldn't save the picture: ${err.message}`, "warn", "Pictures"); return; }
        if (id && gptFor === id) gptFor = null;
        if (id === "batch") {
          try { backend.pictureSheet(fs.readFileSync(target)); fs.rmSync(target, { force: true }); } catch (err) { backend.log(`Couldn't cut the picture sheet (${err.message}) — it's saved as ${path.basename(target)}.`, "warn", "Pictures"); }
          return;
        }
        backend.pictureGot(id, target);
      });
    });
  }
  return ses;
}
function openChatGPT(url, id) {
  if (!/^https:\/\/chatgpt\.com\//.test(String(url))) return null;
  gptFor = id || null;
  if (!gptWin || gptWin.isDestroyed()) {
    const webPreferences = { session: gptSession(), contextIsolation: true, nodeIntegration: false, sandbox: true };
    gptWin = new BrowserWindow({ width: 1180, height: 880, minWidth: 600, minHeight: 500, title: "ChatGPT · VYRON", icon: ICON, autoHideMenuBar: true, backgroundColor: "#212121", show: false, webPreferences });
    gptWin.webContents.on("page-title-updated", (e) => { e.preventDefault(); gptWin.setTitle("ChatGPT · VYRON"); });
    // Sign-in pop-ups (Google, Microsoft, Apple) open with the same login; any other link goes to the normal browser.
    gptWin.webContents.setWindowOpenHandler(({ url: u }) => {
      let h = ""; try { const x = new URL(u); if (x.protocol === "https:") h = x.hostname; } catch { /* not a link */ }
      if (h && LOGIN_HOST.test(h)) return { action: "allow", overrideBrowserWindowOptions: { parent: gptWin, width: 520, height: 720, autoHideMenuBar: true, webPreferences } };
      if (h) shell.openExternal(u);
      return { action: "deny" };
    });
    gptWin.once("ready-to-show", () => gptWin.show());
    gptWin.on("closed", () => { gptWin = null; gptFor = null; });
  }
  gptWin.loadURL(url);
  if (gptWin.isVisible()) { if (gptWin.isMinimized()) gptWin.restore(); gptWin.focus(); }
  return true;
}

// Links the app may open in the normal browser.
const SAFE_LINK = /^https:\/\/(chatgpt\.com|create\.roblox\.com|www\.roblox\.com|www\.ecb\.europa\.eu|claude\.ai|github\.com|www\.blender\.org|console\.firebase\.google\.com|console\.cloud\.google\.com)\//;

let tray = null;
let forceQuit = false;
let hintShown = false;
const ICON = path.join(__dirname, "renderer", "icon.png");
function showWindow() { if (!win) return; if (win.isMinimized()) win.restore(); win.show(); win.focus(); }
function desktopNote(title, body, onClick) {
  if (!Notification.isSupported()) return;
  const n = new Notification({ title, body, icon: ICON, silent: true }); // VYRON plays its own sound
  n.on("click", () => { showWindow(); onClick?.(); });
  n.show();
}
/* VYRON-style pop-up in the bottom-right corner (shown even when VYRON is in the tray). */
let popup = null, popAsk = null; // popAsk: the PC question the pop-up is showing (it stays until it's answered)
const POP_W = 400, POP_H = 116, POP_ASK_H = 164, POP_MS = 7000, ASK_MS = 120000;
const askOpen = (id) => !!id && !!backend?.pcAsks.some((x) => x.id === id);
function showPopup(a) {
  if (!a.askId && askOpen(popAsk) && popup && !popup.isDestroyed() && popup.isVisible()) return; // never replace a question that waits for an answer
  popAsk = a.askId || null;
  const look = backend?.d.settings.themeLook || {};
  const data = { title: a.title, body: a.body, kind: a.kind, taskId: a.taskId || "", askId: a.askId || "", page: a.page || "", bg: look.bg, accent: look.accent, light: !!look.light, ms: a.askId ? Math.max(3000, ASK_MS - (Date.now() - (a.at || Date.now()))) : POP_MS };
  const wa = screen.getPrimaryDisplay().workArea, H = a.askId || a.page ? POP_ASK_H : POP_H;
  if (!popup || popup.isDestroyed()) {
    popup = new BrowserWindow({
      width: POP_W, height: POP_H, x: wa.x + wa.width - POP_W - 12, y: wa.y + wa.height - POP_H - 12,
      frame: false, transparent: true, resizable: false, movable: false, minimizable: false, maximizable: false, fullscreenable: false,
      skipTaskbar: true, alwaysOnTop: true, focusable: false, show: false, hasShadow: false,
      webPreferences: { preload: path.join(__dirname, "preload.js"), contextIsolation: true, nodeIntegration: false, sandbox: true },
    });
    popup.setAlwaysOnTop(true, "screen-saver");
    popup.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
    popup.webContents.on("will-navigate", (e) => e.preventDefault());
    popup.on("closed", () => (popup = null));
  }
  popup.setBounds({ x: wa.x + wa.width - POP_W - 12, y: wa.y + wa.height - H - 12, width: POP_W, height: H });
  popup.loadFile(path.join(__dirname, "renderer", "popup.html"), { hash: encodeURIComponent(JSON.stringify(data)) }).then(() => popup && !popup.isDestroyed() && popup.showInactive()).catch(() => {});
}
function hidePopup() { popAsk = null; if (popup && !popup.isDestroyed()) popup.hide(); }
/** The PC question waiting for an answer, as a pop-up with Deny / Allow (when VYRON isn't in front). */
function showAsk() { const a = backend?.pcAsks[0]; if (a) showPopup({ kind: "approval", askId: a.id, title: "Claude wants to use your PC", body: a.what, at: a.at }); }

/** Tell the user, the way they chose in Settings: VYRON pop-up, Windows notification, or nothing. */
function alertUser(a) {
  const style = backend?.d.settings.notifyStyle || "vyron";
  if (a.askId) return showPopup(a); // a question always has its buttons, whatever the notification style
  if (style === "off") return;
  if (style === "windows") return desktopNote(a.title, a.body, () => a.taskId && win.webContents.send("event", "openTask", a.taskId));
  showPopup(a);
}

function createTray() {
  tray = new Tray(nativeImage.createFromPath(ICON).resize({ width: 16, height: 16 }));
  tray.setToolTip("VYRON");
  const menu = () => Menu.buildFromTemplate([
    { label: "Open VYRON", click: showWindow },
    { type: "separator" },
    { label: "Quit VYRON (stops Claude's tasks)", click: () => { forceQuit = true; app.quit(); } },
  ]);
  tray.setContextMenu(menu());
  tray.on("click", showWindow);
}

function createWindow() {
  win = new BrowserWindow({
    width: 1480,
    height: 920,
    minWidth: 1100,
    minHeight: 700,
    frame: false,
    backgroundColor: "#0a0b10",
    title: "VYRON",
    icon: path.join(__dirname, "renderer", "icon.png"),
    show: false,
    webPreferences: { preload: path.join(__dirname, "preload.js"), contextIsolation: true, nodeIntegration: false, sandbox: true, backgroundThrottling: false },
  });
  win.loadFile(path.join(__dirname, "renderer", "index.html"));
  win.once("ready-to-show", () => win.show());
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (SAFE_LINK.test(url)) shell.openExternal(url);
    return { action: "deny" };
  });
  // Closing the window keeps VYRON (and Claude's tasks) running in the tray.
  win.on("close", (e) => {
    if (forceQuit || !backend || backend.d.settings.keepRunning === false) return;
    e.preventDefault();
    win.hide();
    if (!hintShown) { hintShown = true; alertUser({ kind: "message", title: "VYRON is still running", body: "Claude keeps working in the background. Click the VYRON icon by the clock to open it, or right-click it to quit." }); }
  });
  // A PC question follows you: in VYRON when it's in front, otherwise as a pop-up with the same buttons.
  win.on("focus", () => { if (popAsk) hidePopup(); });
  win.on("blur", () => showAsk());
  win.on("maximize", () => win.webContents.send("event", "window", { maximized: true }));
  win.on("unmaximize", () => win.webContents.send("event", "window", { maximized: false }));
}

ipcMain.handle("call", async (_e, method, args) => {
  try {
    return { ok: true, value: await dispatch({ backend, auth, control }, method, args) };
  } catch (err) {
    return { ok: false, error: String(err?.message || err) };
  }
});
ipcMain.handle("host", async (_e, cmd, arg) => {
  if (cmd === "pickFolder") {
    const r = await dialog.showOpenDialog(win, { properties: ["openDirectory", "createDirectory"], title: "Choose your Rojo project folder" });
    return r.canceled ? null : r.filePaths[0];
  }
  if (cmd === "openPath" && typeof arg === "string") return shell.openPath(arg);
  if (cmd === "minimize") win.minimize();
  if (cmd === "toggleMaximize") (win.isMaximized() ? win.unmaximize() : win.maximize());
  if (cmd === "close") win.close();
  if (cmd === "isDesktop") return true;
  if (cmd === "popupAnswer") { // only the pop-up itself, only for the question it shows
    if (!popup || popup.isDestroyed() || _e.sender !== popup.webContents || !arg || arg.id !== popAsk || !["deny", "allow", "allow10"].includes(arg.val)) return null;
    hidePopup();
    backend.pcAnswer(arg.id, arg.val);
    return null;
  }
  if (cmd === "popupPage") { hidePopup(); showWindow(); if (/^[a-z]+$/.test(String(arg))) win.webContents.send("event", "openPage", String(arg)); return null; }
  if (cmd === "popupClose") return hidePopup();
  if (cmd === "popupOpen") { hidePopup(); showWindow(); if (arg) win.webContents.send("event", "openTask", String(arg)); return null; }
  if (cmd === "testPopup") return showPopup({ kind: "done", title: "Claude finished", body: "This is how VYRON tells you when a task is done." });
  if (cmd === "openUrl" && SAFE_LINK.test(String(arg))) return shell.openExternal(arg);
  if (cmd === "chatgpt") return openChatGPT(arg?.url || "https://chatgpt.com/", typeof arg?.id === "string" ? arg.id : null);
  // Stream: list screens/windows, pick one for the next getDisplayMedia, and sign the live channel in.
  if (cmd === "streamSources") return streamSources();
  if (cmd === "streamPick" && _e.sender === win?.webContents && typeof arg?.id === "string") { streamPicked = { id: arg.id, audio: !!arg.audio, at: Date.now() }; return true; }
  if (cmd === "streamAuth") {
    if (_e.sender !== win?.webContents || !auth || auth.locked || !auth.cfg) return null;
    return { url: auth.cfg.url, key: auth.cfg.key, token: await auth.token(), userId: auth.user.id, name: os.hostname() };
  }
  // Stream remote control: only after the person at this PC pressed Allow in the VYRON window.
  if (cmd === "controlAsk" && _e.sender === win?.webContents) { showWindow(); win.flashFrame(true); return null; } // so the Allow / Deny question is seen
  if (cmd === "controlOn" && _e.sender === win?.webContents) return controlOn(arg);
  // While this window watches a stream, it's left out of screen captures, so watching your own screen doesn't make an endless mirror.
  if (cmd === "watchProtect" && _e.sender === win?.webContents) { win.setContentProtection(!!arg); return null; }
  if (cmd === "controlInput" && _e.sender === win?.webContents) { if (ctl) ctl.input.handle(arg); return null; }
  if (cmd === "controlOff" && _e.sender === win?.webContents) { controlOff(false); return null; }
  if (cmd === "controlBannerStop" && ctl && ctl.banners.some((b) => !b.isDestroyed() && b.webContents === _e.sender)) { controlOff(true); return null; }
  if (cmd === "hotkeysPause") { hotkeysPaused = !!arg; applyHotkeys(); return null; } // while a shortcut box is recording keys
  return null;
});

/* ---------- Stream (live screen share, nothing is saved) ----------
   The Stream page picks a screen or window here; the next getDisplayMedia from the VYRON window gets exactly that one. */
let streamPicked = null;
let streamDisplay = null;

/* Remote control: the viewer's mouse and keyboard are done here, on the shared screen.
   A red banner with Stop shows on every screen, and Ctrl+Alt+X stops it at once. */
let ctl = null; // { who, input: RemoteInput, banners: BrowserWindow[] }
function sharedRect() {
  const all = screen.getAllDisplays();
  const d = (streamDisplay?.displayId && all.find((x) => String(x.id) === streamDisplay.displayId)) || (all.length === 1 ? all[0] : null);
  if (!d) return null;
  if (process.platform === "win32" && screen.dipToScreenRect) return screen.dipToScreenRect(null, d.bounds); // physical pixels
  const f = d.scaleFactor || 1;
  return { x: Math.round(d.bounds.x * f), y: Math.round(d.bounds.y * f), width: Math.round(d.bounds.width * f), height: Math.round(d.bounds.height * f) };
}
function controlOn(arg) {
  if (process.platform !== "win32" || !streamDisplay || !auth || auth.locked) return false;
  const rect = streamDisplay.hwnd ? { hwnd: streamDisplay.hwnd } : sharedRect(); // one app: the mouse and keys stay in that app
  if (!rect) return false;
  const who = String(arg?.who || "Another device").replace(/[\u0000-\u001f]/g, "").slice(0, 60);
  if (ctl) { ctl.who = who; ctl.input.start(rect); return true; }
  ctl = { who, input: new RemoteInput(), banners: [] };
  ctl.input.start(rect);
  ctl.banners = screen.getAllDisplays().map((d) => {
    const W = 520, H = 56;
    const b = new BrowserWindow({
      width: W, height: H, x: Math.round(d.bounds.x + (d.bounds.width - W) / 2), y: d.bounds.y + 10,
      frame: false, transparent: true, resizable: false, movable: false, minimizable: false, maximizable: false, fullscreenable: false,
      focusable: false, skipTaskbar: true, hasShadow: false, show: false, alwaysOnTop: true, backgroundColor: "#00000000",
      webPreferences: { preload: path.join(__dirname, "preload.js"), sandbox: true, contextIsolation: true, nodeIntegration: false },
    });
    b.setAlwaysOnTop(true, "screen-saver");
    b.setVisibleOnAllWorkspaces(true);
    b.webContents.setWindowOpenHandler(() => ({ action: "deny" }));
    b.webContents.on("will-navigate", (e) => e.preventDefault());
    b.loadFile(path.join(__dirname, "renderer", "control.html"), { query: { who, stop: STOP_KEY } });
    b.once("ready-to-show", () => b.showInactive());
    return b;
  });
  applyHotkeys();
  return true;
}
/** fromPC: stopped here (banner Stop, Ctrl+Alt+X, lock), so the VYRON window tells the viewer. */
function controlOff(fromPC) {
  if (!ctl) return;
  const c = ctl; ctl = null;
  c.input.stop();
  for (const b of c.banners) if (!b.isDestroyed()) b.destroy();
  applyHotkeys();
  if (fromPC && win && !win.isDestroyed()) win.webContents.send("event", "controlStopped", {});
}
async function streamSources() {
  const list = await desktopCapturer.getSources({ types: ["screen", "window"], thumbnailSize: { width: 320, height: 180 }, fetchWindowIcons: false });
  return list.filter((s) => s.name && !/^VYRON$/.test(s.name) && !s.thumbnail.isEmpty())
    .map((s) => ({ id: s.id, name: s.id.startsWith("screen:") && list.filter((x) => x.id.startsWith("screen:")).length === 1 ? "Whole screen" : s.name, screen: s.id.startsWith("screen:"), thumb: s.thumbnail.toDataURL() }));
}
function setupStreamCapture() {
  session.defaultSession.setDisplayMediaRequestHandler(async (req, callback) => {
    const p = streamPicked; streamPicked = null;
    if (!p || Date.now() - p.at > 60000 || !win || !req.frame || req.frame.processId !== win.webContents.mainFrame.processId || req.frame.routingId !== win.webContents.mainFrame.routingId) return callback({});
    try {
      const src = (await desktopCapturer.getSources({ types: ["screen", "window"], thumbnailSize: { width: 0, height: 0 } })).find((s) => s.id === p.id);
      if (!src) return callback({});
      // what control acts on: a whole screen, or one app window ("window:<handle>:0")
      const hwnd = /^window:(\d+):/.exec(src.id)?.[1];
      streamDisplay = src.id.startsWith("screen:") ? { displayId: String(src.display_id || "") } : hwnd ? { hwnd } : null;
      callback(p.audio && process.platform === "win32" ? { video: src, audio: "loopback" } : { video: src });
    } catch { callback({}); }
  });
}

/* Keyboard shortcuts that open VYRON, Roblox Studio, Claude desktop and Blender from anywhere in Windows. */
let hotkeysPaused = false;
function applyHotkeys() {
  globalShortcut.unregisterAll();
  if (!backend || !started) { if (ctl) { try { globalShortcut.register(STOP_KEY, () => controlOff(true)); } catch { /* taken */ } } return; }
  const errors = {};
  if (!hotkeysPaused) for (const [id, key] of Object.entries(backend.hotkeys())) {
    if (!key) continue;
    let ok = false;
    try {
      ok = globalShortcut.register(key, () => {
        if (id === "vyron") return showWindow();
        backend.openApp(id).then((r) => { if (!r.ok) alertUser({ kind: "message", title: "Couldn't open it", body: r.message }); }).catch((e) => alertUser({ kind: "message", title: "Couldn't open it", body: e.message }));
      });
    } catch { ok = false; }
    if (!ok) errors[id] = `${key} is taken by another program. Pick another shortcut.`;
  }
  // While VYRON uses the computer: Ctrl+Alt+X stops it (shown on the purple glow).
  if (glowWins.length || ctl) { try { globalShortcut.register(STOP_KEY, () => { if (ctl) controlOff(true); if (glowWins.length) backend.pcRevoke(); }); } catch { /* taken */ } }
  backend.hotkeyErrors = errors;
  backend.hotkeysLive = !hotkeysPaused;
  backend.changed();
}
app.on("will-quit", () => globalShortcut.unregisterAll());

/* Purple glow around every screen while VYRON (or Claude through PC control) uses the computer.
   Click-through, never takes focus, and hidden from screenshots so Claude doesn't see it. */
const STOP_KEY = "Ctrl+Alt+X";
let glowWins = [];
function showGlow(on) {
  if (!on) { for (const w of glowWins) if (!w.isDestroyed()) w.destroy(); glowWins = []; applyHotkeys(); return; }
  if (glowWins.length) return;
  glowWins = screen.getAllDisplays().map((d) => {
    const w = new BrowserWindow({
      ...d.bounds, frame: false, transparent: true, resizable: false, movable: false, minimizable: false, maximizable: false, fullscreenable: false,
      focusable: false, skipTaskbar: true, hasShadow: false, show: false, alwaysOnTop: true, backgroundColor: "#00000000",
      webPreferences: { sandbox: true, contextIsolation: true, nodeIntegration: false },
    });
    w.setIgnoreMouseEvents(true);
    w.setAlwaysOnTop(true, "screen-saver");
    w.setContentProtection(true); // left out of screenshots (Windows 10 2004+)
    w.setVisibleOnAllWorkspaces(true);
    w.loadFile(path.join(__dirname, "renderer", "glow.html"), { query: { stop: STOP_KEY } });
    w.once("ready-to-show", () => w.showInactive());
    return w;
  });
  applyHotkeys();
}

app.whenReady().then(async () => {
  if (!gotLock) return;
  const dataDir = app.getPath("userData");
  backend = new Backend({ dataDir, encrypt, decrypt, host: robloxHost });
  // Sign-in gate: nothing in the backend starts until the user is signed in.
  // VYRON account: nothing in the backend starts until you are signed in.
  auth = new AccountManager({ dataDir, encrypt, decrypt, config: loadAccountConfig(__dirname) });
  auth.beforeSignOut = () => started && backend.accountPush();
  auth.openExternal = (url) => shell.openExternal(url);
  backend.authInfo = () => auth.public();
  const send = (type, payload) => win && !win.isDestroyed() && win.webContents.send("event", type, payload);
  // The Claude desktop app starts VYRON.exe in Node mode with the bridge script.
  const bridgeScript = app.isPackaged ? path.join(process.resourcesPath, "app.asar.unpacked", "src", "mcp-bridge.js") : path.join(__dirname, "src", "mcp-bridge.js");
  const bridge = { command: process.execPath, args: app.isPackaged ? [bridgeScript] : [path.join(__dirname), bridgeScript].slice(1), env: { ELECTRON_RUN_AS_NODE: "1", ...(process.env.VYRON_DATA_DIR ? { VYRON_DATA_DIR: process.env.VYRON_DATA_DIR } : {}) } };
  control = new ControlServer({ dataDir, getCtx: () => ({ backend, auth, control }), log: (t, l, s) => backend.log(t, l, s), version: app.getVersion(), bridge });
  control.onSeen = () => backend.changed();
  backend.controlInfo = (withKey) => (withKey ? { ...control.status(), token: control.cfg.token } : control.status());
  backend.on("notify", (n) => { send("notify", n); if (win && !win.isFocused()) win.flashFrame(true); if (win && (!win.isVisible() || !win.isFocused())) alertUser({ kind: "message", title: "Message from Claude", body: n.text }); });
  // Task done / failed / out of usage / needs your OK: sound in the app + a Windows notification.
  backend.on("alert", (a) => {
    send("alert", a);
    if (!win || !win.isVisible() || !win.isFocused()) alertUser(a);
    if (win && !win.isFocused()) win.flashFrame(true);
  });
  backend.on("state", () => { if (popAsk && !askOpen(popAsk)) hidePopup(); }); // answered somewhere else or timed out
  const C = backend.claude;
  const tip = () => tray && tray.setToolTip(C.running() ? `VYRON — Claude: ${C.running()} working${C.tasks.some((t) => t.queued) ? ", more waiting" : ""}` : "VYRON");
  C.on("change", tip);
  const startBackend = async () => {
    if (started) return;
    started = true;
    await backend.init();
    if (control.cfg.enabled) await control.start();
    applyHotkeys();
  };
  backend.on("hotkeys", applyHotkeys);
  backend.on("glow", (g) => showGlow(!!g.on));
  screen.on("display-added", () => { if (glowWins.length) { showGlow(false); showGlow(true); } });
  screen.on("display-removed", () => { if (glowWins.length) { showGlow(false); showGlow(true); } });
  robloxHost.showWindow = showWindow;
  robloxHost.openExternal = (u) => shell.openExternal(u);
  robloxHost.openPath = async (p) => { const err = await shell.openPath(p); if (err) throw new Error(err); };
  const sendState = () => send("state", !auth.locked && started ? backend.publicState() : lockedState(auth));
  backend.on("state", (s) => !auth.locked && send("state", s));
  backend.on("log", (l) => !auth.locked && send("log", l));
  auth.on("change", () => { if (auth.locked && ctl) controlOff(true); sendState(); });
  auth.on("signedIn", async () => { await startBackend(); sendState(); backend.accountSignedIn(auth).catch(() => {}); });
  auth.on("signedOut", async () => {
    // Restart into the sign-in screen with everything stopped (your data was saved to your account first).
    quitting = true;
    try { await backend.shutdown(); } finally { app.relaunch(); app.exit(0); }
  });
  createWindow();
  setupStreamCapture();
  createTray();
  await auth.restore();
  if (!auth.locked) await startBackend();
  sendState();
});

app.on("before-quit", async (e) => {
  forceQuit = true;
  if (quitting || !backend) return;
  e.preventDefault();
  quitting = true;
  try { await control?.stop(); await backend?.shutdown(); } finally { app.exit(0); }
});
app.on("window-all-closed", () => app.quit());
