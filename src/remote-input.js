// Stream remote control: performs the viewer's mouse and keyboard on this PC (Windows).
// Only runs after the person at the PC pressed Allow (see renderer/stream.js and main.js).
// One PowerShell helper stays open while control is on and reads short lines on stdin:
//   m X Y   move the pointer (physical screen pixels)
//   b F     mouse button (F is one of the button flags below)
//   w D/h D vertical/horizontal wheel
//   k VK D  key down (1) / up (0)
//   u C     type one character (UTF-16 code)
// The helper can do nothing else: no files, no programs, no scripts from the viewer.
const { spawn } = require("child_process");
const { cleanInput } = require("../renderer/stream.js");

const BTN = { left: [0x0002, 0x0004], right: [0x0008, 0x0010], middle: [0x0020, 0x0040] };

const HELPER = `$ErrorActionPreference='Stop'
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class VyIn {
  [StructLayout(LayoutKind.Sequential)] struct MI { public int dx; public int dy; public uint data; public uint flags; public uint time; public IntPtr extra; }
  [StructLayout(LayoutKind.Sequential)] struct KI { public ushort vk; public ushort scan; public uint flags; public uint time; public IntPtr extra; }
  [StructLayout(LayoutKind.Explicit)] struct U { [FieldOffset(0)] public MI mi; [FieldOffset(0)] public KI ki; }
  [StructLayout(LayoutKind.Sequential)] struct INPUT { public uint type; public U u; }
  [DllImport("user32.dll")] static extern uint SendInput(uint n, INPUT[] i, int size);
  [DllImport("user32.dll")] static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr v);
  [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] static extern uint MapVirtualKey(uint code, uint type);
  [DllImport("user32.dll")] static extern short VkKeyScan(char c);
  [DllImport("user32.dll")] static extern int GetSystemMetrics(int i);
  static int lastDx = -1, lastDy = -1; // where the last move went, so a click always happens right there
  static void Mouse(uint flags, int data) {
    var a = new INPUT[1]; a[0].type = 0; a[0].u.mi.data = (uint)data;
    if (lastDx >= 0) { a[0].u.mi.dx = lastDx; a[0].u.mi.dy = lastDy; flags |= 0x0001 | 0x8000 | 0x4000; }
    a[0].u.mi.flags = flags; SendInput(1, a, Marshal.SizeOf(typeof(INPUT)));
  }
  static void Key(ushort vk, ushort scan, uint flags) { var a = new INPUT[1]; a[0].type = 1; a[0].u.ki.vk = vk; a[0].u.ki.scan = scan; a[0].u.ki.flags = flags; SendInput(1, a, Marshal.SizeOf(typeof(INPUT))); }
  static bool Ext(int vk) { return (vk >= 33 && vk <= 40) || vk == 45 || vk == 46 || vk == 91 || vk == 92 || vk == 93 || vk == 111 || vk == 144 || vk == 163 || vk == 165 || vk == 44; }
  // Like a real keyboard: games (Roblox and others) read the key's scan code, not just its name.
  static void VKey(int vk, bool down) {
    uint scan = MapVirtualKey((uint)vk, 0); // MAPVK_VK_TO_VSC
    uint flags = (uint)((down ? 0 : 2) | (Ext(vk) ? 1 : 0));
    if (scan != 0) Key((ushort)vk, (ushort)scan, flags | 8); // KEYEVENTF_SCANCODE
    else Key((ushort)vk, 0, flags);
  }
  // Typed text: real key presses when the keyboard has the character (so games get it), otherwise as a character.
  static void Type(char c) {
    short s = VkKeyScan(c); int vk = s & 0xff, mods = (s >> 8) & 0xff;
    if (s != -1 && vk != 0xff && (mods & 6) == 0) {
      if ((mods & 1) != 0) VKey(0xA0, true);
      VKey(vk, true); VKey(vk, false);
      if ((mods & 1) != 0) VKey(0xA0, false);
    } else { Key(0, (ushort)c, 4); Key(0, (ushort)c, 6); }
  }
  // Like a real mouse: a movement event (games see it), not just "put the pointer here".
  static void MoveTo(int x, int y) {
    int vx = GetSystemMetrics(76), vy = GetSystemMetrics(77), vw = GetSystemMetrics(78), vh = GetSystemMetrics(79);
    if (vw < 2 || vh < 2) { SetCursorPos(x, y); return; }
    var a = new INPUT[1]; a[0].type = 0;
    a[0].u.mi.dx = (int)(((long)(x - vx) * 65535 + (vw - 1) / 2) / (vw - 1));
    a[0].u.mi.dy = (int)(((long)(y - vy) * 65535 + (vh - 1) / 2) / (vh - 1));
    a[0].u.mi.flags = 0x0001 | 0x8000 | 0x4000; // MOVE | ABSOLUTE | VIRTUALDESK
    lastDx = a[0].u.mi.dx; lastDy = a[0].u.mi.dy;
    SendInput(1, a, Marshal.SizeOf(typeof(INPUT)));
  }
  [StructLayout(LayoutKind.Sequential)] struct RECT { public int L; public int T; public int R; public int B; }
  [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr h, int a, out RECT r, int size);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] static extern bool IsWindow(IntPtr h);
  [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] static extern void SwitchToThisWindow(IntPtr h, bool alt);
  static IntPtr target = IntPtr.Zero; // one shared app window: the mouse stays inside it, keys go to it
  static void Rel(int x, int y) {
    if (target == IntPtr.Zero || !IsWindow(target) || IsIconic(target)) return;
    RECT r; if (DwmGetWindowAttribute(target, 9, out r, 16) != 0) GetWindowRect(target, out r); // the visible frame, same as the stream
    x = Math.Max(0, Math.Min(9999, x)); y = Math.Max(0, Math.Min(9999, y));
    MoveTo(r.L + (int)((long)(r.R - r.L) * x / 10000), r.T + (int)((long)(r.B - r.T) * y / 10000));
  }
  static void Focus() {
    if (target == IntPtr.Zero || !IsWindow(target)) return;
    if (IsIconic(target)) ShowWindow(target, 9);
    if (GetForegroundWindow() == target) return;
    Key(0x12, 0, 0); Key(0x12, 0, 2); // a tap of Alt lets this helper bring a window to the front
    SetForegroundWindow(target);
    if (GetForegroundWindow() != target) { BringWindowToTop(target); SwitchToThisWindow(target, true); }
    System.Threading.Thread.Sleep(40); // let it come to the front before the click lands
  }
  // The PC's own pointer is hidden while it's controlled, so the viewer only sees their own (no laggy second mouse).
  [DllImport("user32.dll")] static extern IntPtr CreateCursor(IntPtr inst, int x, int y, int w, int h, byte[] andMask, byte[] xorMask);
  [DllImport("user32.dll")] static extern bool SetSystemCursor(IntPtr cur, uint id);
  [DllImport("user32.dll")] static extern bool SystemParametersInfo(uint a, uint b, IntPtr c, uint d);
  static bool hidden = false;
  static void HideCursor(bool hide) {
    if (hide == hidden) return;
    hidden = hide;
    if (!hide) { SystemParametersInfo(0x57, 0, IntPtr.Zero, 0); return; } // SPI_SETCURSORS: the normal pointers come back
    uint[] ids = { 32512, 32513, 32514, 32515, 32516, 32642, 32643, 32644, 32645, 32646, 32648, 32649, 32650, 32651 };
    var and = new byte[128]; for (int i = 0; i < 128; i++) and[i] = 0xff; var xor = new byte[128];
    foreach (uint id in ids) SetSystemCursor(CreateCursor(IntPtr.Zero, 0, 0, 32, 32, and, xor), id);
  }
  public static void Run() {
    try { if (!SetProcessDpiAwarenessContext(new IntPtr(-4))) SetProcessDPIAware(); } catch { SetProcessDPIAware(); }
    Console.Out.WriteLine("ready"); Console.Out.Flush();
    string l;
    try {
    while ((l = Console.In.ReadLine()) != null) {
      if (l == "q") break;
      string[] p = l.Split(' ');
      try {
        if (p[0] == "c" && p.Length == 2) HideCursor(p[1] == "1");
        else if (p[0] == "m" && p.Length == 3) MoveTo(int.Parse(p[1]), int.Parse(p[2]));
        else if (p[0] == "t" && p.Length == 2) target = new IntPtr(long.Parse(p[1]));
        else if (p[0] == "r" && p.Length == 3) Rel(int.Parse(p[1]), int.Parse(p[2]));
        else if (p[0] == "f" && p.Length == 1) Focus();
        else if (p[0] == "b" && p.Length == 2) { uint f = uint.Parse(p[1]); if (f == 2 || f == 4 || f == 8 || f == 16 || f == 32 || f == 64) Mouse(f, 0); }
        else if (p[0] == "w" && p.Length == 2) Mouse(0x0800, Math.Max(-2400, Math.Min(2400, int.Parse(p[1]))));
        else if (p[0] == "h" && p.Length == 2) Mouse(0x1000, Math.Max(-2400, Math.Min(2400, int.Parse(p[1]))));
        else if (p[0] == "k" && p.Length == 3) { int vk = int.Parse(p[1]); if (vk > 0 && vk < 255) VKey(vk, p[2] == "1"); }
        else if (p[0] == "u" && p.Length == 2) { int c = int.Parse(p[1]); if (c > 31 && c < 65536) Type((char)c); }
      } catch { }
    }
    } finally { HideCursor(false); } // stopped, VYRON closed or crashed: the pointer always comes back
  }
}
"@
[VyIn]::Run()
`;

/** Viewer point (0..1 of the shared screen) → physical pixel on that screen. */
function toPixel(x, y, rect) {
  return [Math.round(rect.x + Math.min(0.9999, x) * rect.width), Math.round(rect.y + Math.min(0.9999, y) * rect.height)];
}

/** Turns one input message into helper lines. Keeps track of what is held down so it can all be let go.
    target: a whole screen { x, y, width, height } in physical pixels, or one app window { hwnd }. */
function linesFor(ev, target, held) {
  ev = cleanInput(ev);
  if (!ev || !target) return [];
  const win = !!target.hwnd, out = [];
  const move = () => {
    if (win) return out.push(`r ${Math.round(Math.min(0.9999, ev.x) * 10000)} ${Math.round(Math.min(0.9999, ev.y) * 10000)}`);
    const [px, py] = toPixel(ev.x, ev.y, target); out.push(`m ${px} ${py}`);
  };
  const focus = () => { if (win) out.push("f"); }; // one app: bring it to the front so the click and keys land in it
  switch (ev.k) {
    case "move": move(); break;
    case "down": case "up": {
      if (ev.k === "down") focus();
      move();
      const id = "b:" + ev.b;
      if (ev.k === "down") held.add(id); else held.delete(id);
      out.push(`b ${BTN[ev.b][ev.k === "down" ? 0 : 1]}`);
      break;
    }
    case "wheel": // browser: +dy = scroll down; Windows: +delta = scroll up (120 = one notch)
      move();
      if (ev.dy) out.push(`w ${Math.max(-2400, Math.min(2400, Math.round(-ev.dy * 1.2)))}`);
      if (ev.dx) out.push(`h ${Math.max(-2400, Math.min(2400, Math.round(ev.dx * 1.2)))}`);
      break;
    case "key": {
      if (win && (ev.vk === 91 || ev.vk === 92)) break; // one app only: the Windows key would open things the viewer can't see
      const id = "k:" + ev.vk;
      if (ev.down) { focus(); held.add(id); } else held.delete(id);
      out.push(`k ${ev.vk} ${ev.down ? 1 : 0}`);
      break;
    }
    case "text":
      focus();
      for (const ch of ev.s) {
        if (ch === "\n") { out.push("k 13 1", "k 13 0"); continue; }
        const c = ch.charCodeAt(0);
        if (ch.length === 1) out.push(`u ${c}`);
        else for (let i = 0; i < ch.length; i++) out.push(`u ${ch.charCodeAt(i)}`); // emoji: both halves
      }
      break;
    case "release": out.push(...releaseLines(held)); break;
  }
  return out;
}
function releaseLines(held) {
  const out = [];
  for (const id of held) {
    const [t, v] = id.split(":");
    if (t === "b" && BTN[v]) out.push(`b ${BTN[v][1]}`);
    if (t === "k") out.push(`k ${v} 0`);
  }
  held.clear();
  return out;
}

class RemoteInput {
  constructor({ spawnFn } = {}) { this.spawn = spawnFn || spawn; this.proc = null; this.rect = null; this.held = new Set(); }
  get on() { return !!this.proc; }
  /** target: the shared screen in physical pixels { x, y, width, height }, or one shared app window { hwnd }. */
  start(target) {
    this.rect = target;
    const hello = [...(target?.hwnd ? [`t ${target.hwnd}`, "f"] : ["t 0"]), "c 1"];
    if (this.proc) return this.write(hello);
    const enc = Buffer.from(HELPER, "utf16le").toString("base64");
    const p = this.spawn("powershell.exe", ["-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc], { windowsHide: true, stdio: ["pipe", "ignore", "ignore"] }); // its output isn't read: a full pipe would stall it
    this.proc = p;
    p.on("exit", () => { if (this.proc === p) this.proc = null; });
    p.on("error", () => { if (this.proc === p) this.proc = null; });
    p.stdin?.on?.("error", () => {});
    this.write(hello);
  }
  write(lines) {
    if (!this.proc || !lines.length) return;
    try { this.proc.stdin.write(lines.join("\n") + "\n"); } catch { /* helper gone */ }
  }
  handle(ev) { this.write(linesFor(ev, this.rect, this.held)); }
  /** Lets go of every held key and button, then closes the helper. */
  stop() {
    const p = this.proc; if (!p) return;
    this.write([...releaseLines(this.held), "c 0", "q"]);
    this.proc = null;
    try { p.stdin.end(); } catch { /* */ }
    const t = setTimeout(() => { try { p.kill(); } catch { /* */ } }, 1500);
    t.unref?.();
  }
}

module.exports = { RemoteInput, linesFor, releaseLines, toPixel, HELPER, BTN };
