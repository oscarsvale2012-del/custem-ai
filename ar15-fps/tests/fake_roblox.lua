-- the few parts of the Roblox API the viewmodel uses, just enough to run it outside Studio
unpack = table.unpack
local V, C, U = {}, {}, {}
local function vec(x, y, z) return setmetatable({ X = x or 0, Y = y or 0, Z = z or 0 }, V) end
V.__index = function(a, k)
	if k == "Magnitude" then return math.sqrt(a.X ^ 2 + a.Y ^ 2 + a.Z ^ 2) end
	if k == "Unit" then local m = math.sqrt(a.X ^ 2 + a.Y ^ 2 + a.Z ^ 2) assert(m > 1e-9, "Unit of a zero vector") return vec(a.X / m, a.Y / m, a.Z / m) end
	return V[k]
end
V.__add = function(a, b) return vec(a.X + b.X, a.Y + b.Y, a.Z + b.Z) end
V.__sub = function(a, b) return vec(a.X - b.X, a.Y - b.Y, a.Z - b.Z) end
V.__mul = function(a, b) if type(b) == "number" then return vec(a.X * b, a.Y * b, a.Z * b) end return vec(a.X * b.X, a.Y * b.Y, a.Z * b.Z) end
function V.Cross(a, b) return vec(a.Y * b.Z - a.Z * b.Y, a.Z * b.X - a.X * b.Z, a.X * b.Y - a.Y * b.X) end
function V.Dot(a, b) return a.X * b.X + a.Y * b.Y + a.Z * b.Z end
Vector3 = { new = vec }
Vector2 = { new = function(x, y) return { X = x, Y = y } end }
-- CFrame: position + 3x3 row-major
local function cf(p, r) return setmetatable({ p = p, r = r }, C) end
local I = { 1, 0, 0, 0, 1, 0, 0, 0, 1 }
local function mulv(r, v) return vec(r[1] * v.X + r[2] * v.Y + r[3] * v.Z, r[4] * v.X + r[5] * v.Y + r[6] * v.Z, r[7] * v.X + r[8] * v.Y + r[9] * v.Z) end
local function mulm(a, b)
	local o = {}
	for i = 0, 2 do for j = 1, 3 do o[i * 3 + j] = a[i * 3 + 1] * b[j] + a[i * 3 + 2] * b[3 + j] + a[i * 3 + 3] * b[6 + j] end end
	return o
end
local function tr(r) return { r[1], r[4], r[7], r[2], r[5], r[8], r[3], r[6], r[9] } end
C.__mul = function(a, b) if getmetatable(b) == V then return a.p + mulv(a.r, b) end return cf(a.p + mulv(a.r, b.p), mulm(a.r, b.r)) end
C.__index = function(a, k)
	if k == "Position" then return a.p end
	if k == "LookVector" then return vec(-a.r[3], -a.r[6], -a.r[9]) end
	if k == "RightVector" then return vec(a.r[1], a.r[4], a.r[7]) end
	return C[k]
end
function C.Inverse(a) local r = tr(a.r) return cf(mulv(r, a.p) * -1, r) end
function C.ToObjectSpace(a, b) return a:Inverse() * b end
function C.PointToObjectSpace(a, v) return a:Inverse() * v end
local function quat(x, y, z, w) return { 1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y) } end
function C.Lerp(a, b, t) if t >= 1 then return b end assert(t <= 0, "Lerp between is not faked") return a end
CFrame = { new = function(x, y, z, qx, qy, qz, qw)
	if getmetatable(x) == V then return cf(x, I) end
	if qx then local n = math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw) return cf(vec(x, y, z), quat(qx / n, qy / n, qz / n, qw / n)) end
	return cf(vec(x, y, z), I)
end }
function CFrame.Angles(x, y, z)
	local cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
	return cf(vec(), mulm(mulm({ 1, 0, 0, 0, cx, -sx, 0, sx, cx }, { cy, 0, sy, 0, 1, 0, -sy, 0, cy }), { cz, -sz, 0, sz, cz, 0, 0, 0, 1 }))
end
function CFrame.fromMatrix(p, x, y, z)
	for _, q in ipairs({ x, y, z }) do assert(math.abs(q.Magnitude - 1) < 1e-4, "axis is not one long") end
	assert(math.abs(x:Dot(y)) + math.abs(y:Dot(z)) + math.abs(x:Dot(z)) < 1e-4 and x:Cross(y):Dot(z) > 0.999, "axes are not at right angles")
	return cf(p, { x.X, y.X, z.X, x.Y, y.Y, z.Y, x.Z, y.Z, z.Z })
end
function CFrame.lookAt(a, b)
	local z = (a - b).Unit
	local x = vec(0, 1, 0):Cross(z).Unit
	return CFrame.fromMatrix(a, x, z:Cross(x), z)
end
task = { spawn = function(f, ...) f(...) end }
Color3 = { new = function(...) return { ... } end, fromRGB = function(...) return { ... } end }
UDim = { new = function(a, b) return { a, b } end }
UDim2 = { new = function(...) return { ... } end, fromOffset = function(a, b) return { 0, a, 0, b } end, fromScale = function(a, b) return { a, 0, b, 0 } end }
NumberSequenceKeypoint = { new = function(t, v) return { t, v } end }
ColorSequence = { new = function(a, b) return { a, b or a } end }
NumberRange = { new = function(a, b) return { a, b } end }
NumberSequence = { new = function(k) if type(k) == "table" then assert(#k >= 2 and k[1][1] == 0 and k[#k][1] == 1, "a sequence runs from 0 to 1") for i, q in ipairs(k) do assert(i == 1 or q[1] >= k[i - 1][1], "keys out of order") end end return k end }
Enum = setmetatable({}, { __index = function(t, e) local x = setmetatable({}, { __index = function(q, k) local v = { Name = k, EnumType = e, Value = 200 } rawset(q, k, v) return v end }) rawset(t, e, x) return x end })
-- instances; only properties that exist may be set
local OK = {
	Part = "Name Parent Transparency Size CFrame Color Material Reflectance Anchored CanCollide CanTouch CanQuery CastShadow Massless TopSurface BottomSurface Shape AssemblyLinearVelocity AssemblyAngularVelocity",
	ParticleEmitter = "Name Parent Texture Color LightEmission LockedToPart Lifetime Speed SpreadAngle Rotation Size Transparency Enabled EmissionDirection Drag Acceleration Brightness LightInfluence Orientation Squash RotSpeed FlipbookLayout FlipbookMode",
	Attachment = "Name Parent CFrame", ImageLabel = "Name Parent BackgroundTransparency Size Image ImageRectSize ImageRectOffset ImageColor3 ImageTransparency",
	Model = "Name Parent", Folder = "Name Parent", ModuleScript = "Name Parent", Shirt = "Name Parent", BindableEvent = "Name Parent",
	Humanoid = "Name Parent EvaluateStateMachine DisplayDistanceType WalkSpeed Health FloorMaterial",
	SurfaceGui = "Name Parent Face SizingMode PixelsPerStud LightInfluence Brightness ClipsDescendants ResetOnSpawn Adornee Enabled CanvasSize",
	Frame = "Name Parent AnchorPoint BackgroundTransparency BackgroundColor3 Size Position BorderSizePixel Visible", UICorner = "Name Parent CornerRadius",
	DepthOfFieldEffect = "Name Parent FarIntensity NearIntensity FocusDistance InFocusRadius", BlurEffect = "Name Parent Size", ColorCorrectionEffect = "Name Parent Contrast Saturation Brightness TintColor Enabled",
	ScreenGui = "Name Parent IgnoreGuiInset ResetOnSpawn", UIGradient = "Name Parent Rotation Transparency",
	TextLabel = "Name Parent BackgroundTransparency AnchorPoint Position Size Font TextSize TextXAlignment TextColor3 TextTransparency Text", PointLight = "Name Parent Color Range Brightness", Sound = "Name Parent SoundId PlaybackSpeed",
	Player = "Name Parent CameraMode Character", Camera = "Name Parent CFrame FieldOfView",
}
OK.MeshPart = OK.Part
local M, props = {}, {}
for c, s in pairs(OK) do props[c] = {} for w in s:gmatch("%S+") do props[c][w] = true end end
local function signal() local f = {} return { list = f, Connect = function(_, g) f[#f + 1] = g end } end
local function make(class)
	assert(props[class], "unknown class " .. class)
	return setmetatable({ _c = class, _k = {}, _p = { Name = class } }, M)
end
M.__newindex = function(o, k, v)
	assert(props[o._c][k], o._c .. " has no property " .. tostring(k))
	assert(v ~= nil or k == "Parent", "nil assigned to " .. k)
	if k == "Parent" then
		local old = o._p.Parent
		if old and old._k then for i, c in ipairs(old._k) do if c == o then table.remove(old._k, i) break end end end
		if v and v._k then table.insert(v._k, o) end
	end
	o._p[k] = v
end
local F = {}
M.__index = function(o, k)
	if F[k] then return F[k] end
	local p = rawget(o, "_p")
	if p[k] ~= nil then return p[k] end
	if o._x and o._x[k] ~= nil then return o._x[k] end
	if props[o._c][k] then return nil end
	for _, c in ipairs(o._k) do if c.Name == k then return c end end
	error(o._c .. " has no member " .. tostring(k))
end
function F.FindFirstChild(o, n) for _, c in ipairs(o._k) do if c.Name == n then return c end end end
function F.WaitForChild(o, n, limit) local c = F.FindFirstChild(o, n) assert(c or limit, "WaitForChild would hang: " .. n) return c end
function F.FindFirstChildOfClass(o, n) for _, c in ipairs(o._k) do if c._c == n then return c end end end
function F.GetChildren(o) return { unpack(o._k) } end
function F.GetDescendants(o) local r = {} local function w(q) for _, c in ipairs(q._k) do r[#r + 1] = c w(c) end end w(o) return r end
function F.IsA(o, c) return o._c == c or (c == "BasePart" and (o._c == "Part" or o._c == "MeshPart")) end
function F.Clone(o) local n = make(o._c) for k, v in pairs(o._p) do if k ~= "Parent" then n._p[k] = v end end return n end
function F.Play() end
emitted, cases = 0, 0
function F.Emit(_, n) emitted = emitted + n end
dirError = 0
function F.Fire(_, o, d, name)
	shots = shots + 1
	lastGun, lastDir = name, { d.X, d.Y, d.Z }
	if name ~= "AR15" then return end
	-- where does the dot on the glass appear from the eye? the bullet has to fly there
	local lens = F.FindFirstChild(F.FindFirstChild(workspace.CurrentCamera, "Viewmodel"), "Dot")
	local s = dotState()
	if s[1] and workspace.CurrentCamera.FieldOfView < 35 then
		local p = lens.CFrame * vec((s[2] - 0.5) * lens.Size.X, (0.5 - s[3]) * lens.Size.Y, 0) - o
		p = p * (1 / p.Magnitude)
		dirError = math.max(dirError, (p - d).Magnitude)
		aimedShots = (aimedShots or 0) + 1
	end
end
Instance = { new = make }
warn = function(s) error("warn: " .. s) end
shots = 0
local folder, weapons, storage, char = make("Folder"), make("Folder"), make("Folder"), make("Model")
weapons.Name, weapons.Parent = "Weapons", folder
do local e = make("BindableEvent") e.Name = "Shot" e.Parent = folder end
local values = {}
require = function(m) return values[m] end
local function module(name, src, parent) local m = make("ModuleScript") m.Name = name m.Parent = parent values[m] = assert(load(src, "=" .. name))() return values[m] end
function addModule(name, src) _G[name] = module(name, src, folder) end
Rigs = {}
function addGun(name, rig) local f, c, m = make("Folder"), make("Folder"), make("Model") f.Name, f.Parent, c.Name, c.Parent = name, weapons, "Clips", f
	Rigs[name] = module("Rig", rig, f)
	m.Name = name .. "_Viewmodel" m.Parent = storage
	for n in pairs(Rigs[name].Parts) do local p = make("MeshPart") p.Name = n p.Parent = m end
end
function addClip(gun, name, src) module(name, src, weapons:FindFirstChild(gun):FindFirstChild("Clips")) end
local hum, root, camera = make("Humanoid"), make("Part"), make("Camera")
hum.Parent, root.Parent, root.Name = char, char, "HumanoidRootPart"
hum.Health, hum.WalkSpeed, hum.FloorMaterial = 100, 16, "Grass"
root.CFrame = CFrame.new(0, 5, 0)
rawset(root, "_x", { AssemblyLinearVelocity = vec() })
camera.CFrame = CFrame.new(3, 5, 7) * CFrame.Angles(0, 0.7, 0) * CFrame.Angles(0.1, 0, 0)
local player, pg = make("Player"), make("Folder")
pg.Name, pg.Parent, player.Character = "PlayerGui", player, char
local UIS = { InputBegan = signal(), InputEnded = signal() }
local steps, lighting = {}, make("Folder")
local RS = { BindToRenderStep = function(_, n, p, f) steps[#steps + 1] = { p, f } table.sort(steps, function(a, b) return a[1] < b[1] end) end }
workspace = { CurrentCamera = camera, BulkMoveTo = function(_, ps, cs) assert(#ps == #cs) for i, p in ipairs(ps) do p.CFrame = cs[i] end end }
local S = { Players = { LocalPlayer = player }, RunService = RS, UserInputService = UIS, ReplicatedStorage = storage, Lighting = lighting, Debris = { AddItem = function() cases = cases + 1 end }, ContentProvider = { PreloadAsync = function(_, l) preloaded = #l end } }
game = { GetService = function(_, n) return assert(S[n], n) end }
local turnRate, tiltRate, base = 0, 0, nil
function runClient(src) script = { Parent = folder } assert(load(src, "=Client"))() end
function frame(dt)
	for _, s in ipairs(steps) do
		if s[1] >= 200 then
			if turnRate ~= 0 then camera.CFrame = CFrame.new(camera.CFrame.p.X, camera.CFrame.p.Y, camera.CFrame.p.Z) * CFrame.Angles(0, turnRate * dt, 0) * cf(vec(), camera.CFrame.r) end
			if tiltRate ~= 0 then camera.CFrame = camera.CFrame * CFrame.Angles(tiltRate * dt, 0, 0) end
			base = camera.CFrame
		end
		s[2](dt)
	end
end
local function send(sig, name) local mouse = name:find("Mouse") for _, f in ipairs(sig.list) do f({ UserInputType = mouse and Enum.UserInputType[name] or Enum.UserInputType.Keyboard, KeyCode = mouse and Enum.KeyCode.Unknown or Enum.KeyCode[name] }, false) end end
function press(n) send(UIS.InputBegan, n) end
function release(n) send(UIS.InputEnded, n) end
local function flat(c) local o = { c.p.X, c.p.Y, c.p.Z } for i = 1, 9 do o[3 + i] = c.r[i] end return o end
local function vm() return F.FindFirstChild(camera, "Viewmodel") end
function partPose(n) return flat(F.FindFirstChild(vm(), n).CFrame) end
function basePose() return flat(base) end
function cameraPose() return flat(camera.CFrame) end
function dotState() local d = F.FindFirstChild(vm(), "Dot"):FindFirstChildOfClass("SurfaceGui"):FindFirstChildOfClass("Frame") return { d.Visible, d.Position[1], d.Position[3] } end
function fov() return camera.FieldOfView end
function blur() return lighting:FindFirstChildOfClass("DepthOfFieldEffect").NearIntensity end
function setSpeed(s) root._x.AssemblyLinearVelocity = vec(0, 0, -s) end
function walkSpeed() return hum.WalkSpeed end
function turn(r) turnRate = r end
function tilt(r) tiltRate = r end
function pitch() return math.deg(math.asin(base.LookVector.Y)) end
function shown() return vm() ~= nil end
function kill() hum.Health = 0 end

function air(on, vy) hum.FloorMaterial = on and Enum.Material.Air or "Grass" local v = root._x.AssemblyLinearVelocity root._x.AssemblyLinearVelocity = vec(v.X, vy or 0, v.Z) end
-- the flames of the last shot: { seen, x, y, z of the middle, x, y, z of the flat side, size, tile } for each card
function flames() local o = {} for _, p in ipairs(vm()._k) do if p.Name == "Flame" then local g = p:FindFirstChildOfClass("SurfaceGui") local im = g:FindFirstChildOfClass("ImageLabel") local c = p.CFrame
	o[#o + 1] = g.Enabled and { true, c.p.X, c.p.Y, c.p.Z, c.r[3], c.r[6], c.r[9], p.Size.X, im.ImageRectOffset.X / 256 + im.ImageRectOffset.Y / 64 } or { false } end end return o end
function muzzleLight() return vm():FindFirstChild("Muzzle"):FindFirstChildOfClass("PointLight").Brightness end
