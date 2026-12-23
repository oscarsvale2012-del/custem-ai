-- A stand-in for the parts of Roblox the game uses, enough to run server and client together outside Studio.
-- Names, types and access rights of all properties, methods and events come from the real API (roblox_api.lua): anything that does not exist there is an error.
unpack = table.unpack
table.find = function(t, v) for i, x in ipairs(t) do if x == v then return i end end end
local realType = type
local V, V2, C, U = {}, {}, {}, {}
local function vec(x, y, z) return setmetatable({ X = x or 0, Y = y or 0, Z = z or 0 }, V) end
V.__index = function(a, k)
	if k == "Magnitude" then return math.sqrt(a.X ^ 2 + a.Y ^ 2 + a.Z ^ 2) end
	if k == "Unit" then local m = math.sqrt(a.X ^ 2 + a.Y ^ 2 + a.Z ^ 2) assert(m > 1e-9, "Unit of a zero vector") return vec(a.X / m, a.Y / m, a.Z / m) end
	return rawget(V, k) or error("Vector3 has no member " .. tostring(k))
end
V.__newindex = function() error("a Vector3 cannot be changed") end
V.__add = function(a, b) return vec(a.X + b.X, a.Y + b.Y, a.Z + b.Z) end
V.__sub = function(a, b) return vec(a.X - b.X, a.Y - b.Y, a.Z - b.Z) end
V.__unm = function(a) return vec(-a.X, -a.Y, -a.Z) end
V.__eq = function(a, b) return a.X == b.X and a.Y == b.Y and a.Z == b.Z end
V.__mul = function(a, b) if type(a) == "number" then a, b = b, a end if type(b) == "number" then return vec(a.X * b, a.Y * b, a.Z * b) end return vec(a.X * b.X, a.Y * b.Y, a.Z * b.Z) end
V.__div = function(a, b) return vec(a.X / b, a.Y / b, a.Z / b) end
function V.Cross(a, b) return vec(a.Y * b.Z - a.Z * b.Y, a.Z * b.X - a.X * b.Z, a.X * b.Y - a.Y * b.X) end
function V.Dot(a, b) return a.X * b.X + a.Y * b.Y + a.Z * b.Z end
Vector3 = { new = vec }
Vector2 = { new = function(x, y) return setmetatable({ X = x, Y = y }, V2) end }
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
C.__sub = function(a, b) assert(getmetatable(b) == V) return cf(a.p - b, a.r) end
C.__add = function(a, b) assert(getmetatable(b) == V) return cf(a.p + b, a.r) end
C.__index = function(a, k)
	if k == "Position" then return a.p end
	if k == "Rotation" then return cf(vec(), a.r) end
	if k == "LookVector" then return vec(-a.r[3], -a.r[6], -a.r[9]) end
	if k == "RightVector" then return vec(a.r[1], a.r[4], a.r[7]) end
	if k == "UpVector" then return vec(a.r[2], a.r[5], a.r[8]) end
	return rawget(C, k) or error("CFrame has no member " .. tostring(k))
end
function C.Inverse(a) local r = tr(a.r) return cf(mulv(r, a.p) * -1, r) end
function C.ToObjectSpace(a, b) return a:Inverse() * b end
function C.PointToObjectSpace(a, v) return a:Inverse() * v end
function C.PointToWorldSpace(a, v) return a * v end
function C.VectorToWorldSpace(a, v) return mulv(a.r, v) end
function C.VectorToObjectSpace(a, v) return mulv(tr(a.r), v) end
local function quat(x, y, z, w) return { 1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y) } end
function C.Lerp(a, b, t) if t >= 1 then return b end assert(t <= 0, "Lerp between is not faked") return a end
CFrame = { new = function(x, y, z, qx, qy, qz, qw)
	if getmetatable(x) == V then assert(y == nil, "CFrame.new(position, look) is not faked") return cf(x, I) end
	if qx then local n = math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw) return cf(vec(x, y, z), quat(qx / n, qy / n, qz / n, qw / n)) end
	return cf(vec(x, y, z), I)
end }
function CFrame.Angles(x, y, z)
	local cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
	return cf(vec(), mulm(mulm({ 1, 0, 0, 0, cx, -sx, 0, sx, cx }, { cy, 0, sy, 0, 1, 0, -sy, 0, cy }), { cz, -sz, 0, sz, cz, 0, 0, 0, 1 }))
end
function CFrame.fromAxisAngle(a, t) a = a.Unit local s = math.sin(t / 2) return cf(vec(), quat(a.X * s, a.Y * s, a.Z * s, math.cos(t / 2))) end
function CFrame.fromMatrix(p, x, y, z)
	for _, q in ipairs({ x, y, z }) do assert(math.abs(q.Magnitude - 1) < 1e-4, "axis is not one long") end
	assert(math.abs(x:Dot(y)) + math.abs(y:Dot(z)) + math.abs(x:Dot(z)) < 1e-4 and x:Cross(y):Dot(z) > 0.999, "axes are not at right angles")
	return cf(p, { x.X, y.X, z.X, x.Y, y.Y, z.Y, x.Z, y.Z, z.Z })
end
function CFrame.lookAt(a, b, up)
	local z = (a - b).Unit
	local x = (up or vec(0, 1, 0)):Cross(z)
	if x.Magnitude < 1e-3 then assert(not up, "lookAt along its own up") x = vec(1, 0, 0) end -- Roblox picks something as well
	x = x.Unit
	return CFrame.fromMatrix(a, x, z:Cross(x), z)
end
function rawCFrame(...) local v = { ... } return cf(vec(v[1], v[2], v[3]), { unpack(v, 4, 12) }) end
local function kind(name) return function(...) return setmetatable({ ... }, { name = name }) end end
Color3 = { new = kind("Color3") } Color3.fromRGB = function(r, g, b) return Color3.new(r / 255, g / 255, b / 255) end
UDim = { new = kind("UDim") }
UDim2 = { new = kind("UDim2") } UDim2.fromOffset = function(a, b) return UDim2.new(0, a, 0, b) end UDim2.fromScale = function(a, b) return UDim2.new(a, 0, b, 0) end
NumberSequenceKeypoint = { new = function(t, v) assert(realType(v) == "number") return { t, v } end }
ColorSequence = { new = function(a, b) assert(getmetatable(a).name == "Color3") return kind("ColorSequence")(a, b or a) end }
NumberRange = { new = function(a, b) assert(not b or b >= a, "NumberRange backwards") return kind("NumberRange")(a, b or a) end }
NumberSequence = { new = function(k)
	if type(k) == "table" then assert(#k >= 2 and #k <= 20 and k[1][1] == 0 and k[#k][1] == 1, "a sequence runs from 0 to 1") for i, q in ipairs(k) do assert(i == 1 or q[1] >= k[i - 1][1], "keys out of order") end end
	return kind("NumberSequence")(k) end }
PhysicalProperties = { new = kind("PhysicalProperties") }
TweenInfo = { new = kind("TweenInfo") }
Font = { new = kind("Font") }
Random = { new = function(seed) local s = seed % 2147483647 + 1 return { NextNumber = function(_, a, b) s = s * 48271 % 2147483647 local x = s / 2147483647 return a and a + (b - a) * x or x end } end }
RaycastParams = { new = function() return setmetatable({}, { __newindex = function(t, k, v) assert(({ FilterType = 1, FilterDescendantsInstances = 1, IgnoreWater = 1, CollisionGroup = 1 })[k], k) rawset(t, k, v) end }) end }

local API = apiTable
Enum = {}
for e, items in pairs(API.enums) do
	local t = {}
	for name, value in pairs(items) do t[name] = setmetatable({ Name = name, Value = value, EnumType = e }, { name = "Enum." .. e }) end
	Enum[e] = setmetatable(t, { __index = function(_, k) error("Enum." .. e .. " has no item " .. tostring(k)) end })
end
setmetatable(Enum, { __index = function(_, k) error("no Enum " .. tostring(k)) end })

------------------------------------------------------------------ time
now, threads = 0, {}
os = setmetatable({ clock = function() return now end }, { __index = os })
local function resume(co, ...)
	local ok, wait = coroutine.resume(co, ...)
	if not ok then error(debug.traceback(co, tostring(wait))) end
	if coroutine.status(co) ~= "dead" then
		if realType(wait) == "number" then table.insert(threads, { now + math.max(wait, 1e-6), co, now }) end
	end
	return co
end
task = {
	spawn = function(f, ...) return resume(coroutine.create(f), ...) end,
	delay = function(t, f, ...) local a = { ... } table.insert(threads, { now + math.max(t, 1e-6), coroutine.create(function() f(unpack(a)) end), now }) end,
	wait = function(t) return coroutine.yield(t or 0) end,
}
local function run_due()
	local due = {}
	for i = #threads, 1, -1 do if threads[i][1] <= now then table.insert(due, table.remove(threads, i)) end end
	table.sort(due, function(a, b) return a[1] < b[1] end)
	for _, d in ipairs(due) do resume(d[2], now - d[3]) end
end
local S = {}
S.__index = { Connect = function(s, f) table.insert(s.list, f) return { Disconnect = function() table.remove(s.list, table.find(s.list, f)) end } end, Wait = function(s) table.insert(s.waiting, (coroutine.running())) return coroutine.yield() end }
local function signal() return setmetatable({ list = {}, waiting = {} }, S) end
local function fire(s, ...)
	for _, f in ipairs({ unpack(s.list) }) do task.spawn(f, ...) end
	local w = s.waiting s.waiting = {}
	for _, co in ipairs(w) do resume(co, ...) end
end

------------------------------------------------------------------ instances
local chain, info = {}, {}
local function words(s) local t = {} for w in s:gmatch("%S+") do t[w] = true end return t end
local function class(name)
	if info[name] then return info[name] end
	local a = assert(API.classes[name], "no class " .. name)
	local base = a[1] ~= "" and API.classes[a[1]] and class(a[1]) or nil
	local function join(own, theirs) return setmetatable(own, { __index = theirs }) end
	local w = {} for k, t in a[2]:gmatch("([%w_]+):(%S*)") do w[k] = t end
	info[name] = { name = name, base = base, set = join(w, base and base.set), read = join(words(a[3]), base and base.read), methods = join(words(a[4]), base and base.methods), events = join(words(a[5]), base and base.events) }
	return info[name]
end
local M, F, revision = {}, {}, 0
local DEFAULT = { Anchored = false, CanCollide = true, CanQuery = true, CanTouch = true, CastShadow = true, Transparency = 0, Reflectance = 0, LocalTransparencyModifier = 0, Massless = false, TextureID = "", Enabled = true, Volume = 0.5, PlaybackSpeed = 1, Health = 100, MaxHealth = 100, WalkSpeed = 16, CollisionGroup = "Default" }
local function make(name)
	local c = class(name)
	local p = { Name = name, ClassName = name }
	if c.set.Anchored then p.CFrame, p.Size, p.Color, p.Material, p.AssemblyLinearVelocity, p.AssemblyAngularVelocity = CFrame.new(), vec(4, 1, 2), Color3.new(0.6, 0.6, 0.6), Enum.Material.Plastic, vec(), vec() end
	if c.set.CFrame and not p.CFrame then p.CFrame = CFrame.new() end
	if name == "MeshPart" then p.TextureContent = { Uri = "" } end
	if name == "HumanoidRootPart" then error() end
	return setmetatable({ _c = c, _k = {}, _p = p, _a = {}, _e = {}, _dead = false, _goal = false, _rest = false }, M)
end
function typeof(v)
	local m = getmetatable(v)
	if m == V then return "Vector3" elseif m == V2 then return "Vector2" elseif m == C then return "CFrame" elseif m == M then return "Instance" elseif realType(m) == "table" and m.name then return m.name:match("^Enum%.") and "EnumItem" or m.name end
	return realType(v)
end
local function isA(c, name) while c do if c.name == name then return true end c = c.base end return false end
local function check(o, k, v)
	local want, have = o._c.set[k], getmetatable(v)
	if want == "number" then assert(realType(v) == "number" and v == v, o._c.name .. "." .. k .. " needs a number, got " .. typeof(v))
	elseif want == "string" or want == "ContentId" then assert(realType(v) == "string", o._c.name .. "." .. k .. " needs a text, got " .. typeof(v))
	elseif want == "boolean" then assert(realType(v) == "boolean", o._c.name .. "." .. k .. " needs true or false, got " .. typeof(v))
	elseif want:match("^Enum") then assert(realType(have) == "table" and have.name == want, o._c.name .. "." .. k .. " needs " .. want)
	
	elseif API.classes[want] then assert(typeof(v) == "Instance" and isA(v._c, want), o._c.name .. "." .. k .. " needs a " .. want)
	else assert(typeof(v) == want, o._c.name .. "." .. k .. " needs " .. want .. ", got " .. typeof(v)) end
	if k == "Size" and typeof(v) == "Vector3" then assert(v.X > 0 and v.Y > 0 and v.Z > 0, "empty size for " .. o.Name) end
	if k == "CFrame" then for i = 1, 9 do assert(v.r[i] == v.r[i], "broken CFrame for " .. o.Name) end end
end
M.__newindex = function(o, k, v)
	assert(not o._dead or k ~= "Parent" or v == nil, "the Parent of a destroyed " .. o._p.Name .. " is locked")
	if k == "Position" and o._c.set.Anchored then o._p.CFrame = cf(v, o._p.CFrame.r) return end
	assert(o._c.set[k], o._c.name .. (o._c.read[k] and " does not let scripts set " or " has no property ") .. tostring(k))
	if v == nil then assert(k == "Parent" or API.classes[o._c.set[k]], "nil assigned to " .. k) else check(o, k, v) end
	if k == "Parent" then
		local old = o._p.Parent
		if old then table.remove(old._k, table.find(old._k, o)) end
		if v then table.insert(v._k, o) end
		revision = revision + 1
	end
	o._p[k] = v
end
M.__index = function(o, k)
	local p, c = rawget(o, "_p"), rawget(o, "_c")
	if c.methods[k] then return F[k] or error("method not faked: " .. k) end
	if p[k] ~= nil then return p[k] end
	if k == "Position" and p.CFrame then return p.CFrame.p end
	if c.events[k] then o._e[k] = o._e[k] or signal() return o._e[k] end
	if k == "AssemblyMass" then return F.GetMass(o) end
	if k == "TimeLength" then return (p.SoundId or ""):find("%.wav") and 1 or 0 end -- of the built-in sounds only some exist
	if k == "TextBounds" then return Vector2.new(0.6 * p.TextSize * #p.Text, 1.3 * p.TextSize) end
	if k == "ColorMapContent" then return { Uri = "" } end
	if c.set[k] or c.read[k] then return DEFAULT[k] end
	for _, q in ipairs(o._k) do if q._p.Name == k then return q end end
	error(c.name .. " " .. p.Name .. " has no member " .. tostring(k))
end
M.__tostring = function(o) return o._p.Name end
function F.FindFirstChild(o, n) for _, c in ipairs(o._k) do if c._p.Name == n then return c end end end
function F.WaitForChild(o, n, limit) local c = F.FindFirstChild(o, n) assert(c or limit, "WaitForChild would hang: " .. n) return c end
function F.FindFirstChildOfClass(o, n) for _, c in ipairs(o._k) do if c._c.name == n then return c end end end
function F.FindFirstAncestorOfClass(o, n) o = o.Parent while o do if o._c.name == n then return o end o = o._p.Parent end end
function F.GetChildren(o) return { unpack(o._k) } end
function F.GetDescendants(o) local r = {} local function w(q) for _, c in ipairs(q._k) do r[#r + 1] = c w(c) end end w(o) return r end
function F.IsA(o, c) assert(API.classes[c], "no class " .. c) return isA(o._c, c) end
function F.IsDescendantOf(o, a) o = o._p.Parent while o do if o == a then return true end o = o._p.Parent end return false end
local tags = {}
function F.Clone(o) local n = make(o._c.name) for k, v in pairs(o._p) do if k ~= "Parent" then n._p[k] = v end end for k, v in pairs(o._a) do n._a[k] = v end for _, c in ipairs(o._k) do F.Clone(c).Parent = n end return n end
function F.Destroy(o) for _, c in ipairs({ unpack(o._k) }) do F.Destroy(c) end o.Parent = nil rawset(o, "_dead", true) for _, t in pairs(tags) do local i = table.find(t, o) if i then table.remove(t, i) end end end
function F.GetAttribute(o, k) return o._a[k] end
function F.SetAttribute(o, k, v) o._a[k] = v end
function F.GetMass(o) local s = o._p.Size return s.X * s.Y * s.Z * 0.7 end
function F.ApplyImpulse(o, v)
	assert(typeof(v) == "Vector3" and not o.Anchored) pushed = (pushed or 0) + 1
	for _, w in ipairs(F.GetDescendants(workspace)) do if w._c.name == "WeldConstraint" and w._p.Part1 == o then return end end -- part of a door that hangs: the whole door takes the push
	o._p.AssemblyLinearVelocity = o._p.AssemblyLinearVelocity + v / F.GetMass(o)
end
function F.ApplyImpulseAtPosition(o, v, p) assert(typeof(p) == "Vector3") F.ApplyImpulse(o, v) end
function F.ApplyAngularImpulse(o, v) assert(typeof(v) == "Vector3" and not o.Anchored) end
function F.SetNetworkOwner(o) assert(not o.Anchored, "anchored parts have no owner") end
function F.TakeDamage(o, n) o._p.Health = math.max(0, o._p.Health - n) end
sounds, emitted, cases, shots, dirError = {}, 0, 0, 0, 0
function F.Stop(o) o._p.Playing = false end
function F.Play(o) if o._c.name == "Sound" then sounds[#sounds + 1] = { now, o._p.SoundId, o.Volume } elseif o._goal then for k, v in pairs(o._goal[2]) do o._goal[1][k] = v end end end
function F.Emit(_, n) emitted = emitted + n end
Instance = { new = function(c) return make(c) end }
warnings = {}
warn = function(s) table.insert(warnings, s) end
print = function() end

------------------------------------------------------------------ services
game = make("DataModel" and "Folder")
local services = {}
function service(name) if not services[name] then services[name] = make(name) services[name]._p.Name = name end return services[name] end
game = setmetatable({}, { __index = function(_, k) if k == "GetService" then return function(_, n) return service(n) end end error("game." .. k) end })
workspace = service("Workspace")
workspace._p.Gravity = 196.2
local steps = {}
function F.BindToRenderStep(_, n, p, f) steps[#steps + 1] = { p, f } table.sort(steps, function(a, b) return a[1] < b[1] end) end
function F.IsClient() return not serverSide end
function F.IsServer() return serverSide end
function F.BulkMoveTo(_, ps, cs) assert(#ps == #cs) for i, p in ipairs(ps) do p.CFrame = cs[i] end end
function F.AddItem(_, o, t) assert(typeof(o) == "Instance") if o.Name == "Case" then cases = cases + 1 end task.delay(t, function() if o._p.Parent then F.Destroy(o) end end) end
function F.PreloadAsync(_, l) preloaded = #l end
function F.AddTag(a, b, c) if c then tags[c] = tags[c] or {} table.insert(tags[c], b) else error("AddTag") end end
function F.HasTag(_, o, t) return tags[t] ~= nil and table.find(tags[t], o) ~= nil end
function F.GetTagged(_, t) return { unpack(tags[t] or {}) } end
local groups = {}
local tries = {}
function F.LoadAsset(_, id) -- the first try fails, as it can happen on a real server
	task.wait(0.3)
	tries[id] = (tries[id] or 0) + 1
	if tries[id] == 1 and id % 2 == 1 then error("HTTP 502") end
	return assert(cloud[id], "no such asset")
end
function F.RegisterCollisionGroup(_, n) assert(not groups[n]) groups[n] = true end
function F.CollisionGroupSetCollidable(_, a, b, x) assert(groups[a] and groups[b] and realType(x) == "boolean") end
function F.Create(_, o, t, goal) assert(typeof(t) == "TweenInfo") for k, v in pairs(goal) do check(o, k, v) end local w = make("Tween") rawset(w, "_goal", { o, goal }) return w end
function F.GetPlayers() return { player } end
function F.GetPlayerFromCharacter(_, c) return c == player.Character and player or nil end
function F.GetSunDirection(o) -- the public formula of the engine
	local t = o._p.ClockTime / 24 * 2 * math.pi
	local s, c, l = math.sin(t), -math.cos(t), math.rad(o._p.GeographicLatitude or 41.7)
	return vec(s, c * math.cos(l), c * math.sin(l)).Unit
end
function F.FireServer(o, ...) fire(o.OnServerEvent, player, ...) end
function F.FireAllClients(o, ...) sent = sent or {} sent[#sent + 1] = { ... } fire(o.OnClientEvent, ...) end
local list, rev = {}, -1
rays = 0
function F.Raycast(_, from, way, params)
	rays = rays + 1
	if rev ~= revision then list, rev = {}, revision for _, d in ipairs(F.GetDescendants(workspace)) do if d._c.set.Anchored then list[#list + 1] = d end end end
	local best, hit, normal = 1, nil, nil
	local filter = {} for _, f in ipairs(params.FilterDescendantsInstances) do filter[f] = true end
	local only = params.FilterType == Enum.RaycastFilterType.Include
	local ox, oy, oz, dx, dy, dz = from.X, from.Y, from.Z, way.X, way.Y, way.Z
	for i = 1, #list do
		local d = list[i]
		if d.CanQuery then
			local inside, a = false, d
			while a do if filter[a] then inside = true break end a = a._p.Parent end
			if inside == only then
				local c, s = d._p.CFrame, d._p.Size
				local r, p = c.r, c.p
				local x, y, z = ox - p.X, oy - p.Y, oz - p.Z
				local lo, hi, ax = -1, best, 0
				local half = { s.X / 2, s.Y / 2, s.Z / 2 }
				for k = 1, 3 do
					local o = r[k] * x + r[3 + k] * y + r[6 + k] * z
					local v = r[k] * dx + r[3 + k] * dy + r[6 + k] * dz
					if math.abs(v) < 1e-9 then if math.abs(o) > half[k] then hi = -1 end
					else
						local t0, t1 = (-half[k] - o) / v, (half[k] - o) / v
						if t0 > t1 then t0, t1 = t1, t0 end
						if t0 > lo then lo, ax = t0, v > 0 and -k or k end
						if t1 < hi then hi = t1 end
					end
				end
				if lo >= 0 and lo <= hi and lo < best then best, hit, normal = lo, d, ax end
			end
		end
	end
	if not hit then return nil end
	local k, r = math.abs(normal), hit._p.CFrame.r
	local g = normal > 0 and 1 or -1
	return { Instance = hit, Position = from + way * best, Normal = vec(r[k] * g, r[3 + k] * g, r[6 + k] * g), Distance = way.Magnitude * best, Material = hit.Material }
end

------------------------------------------------------------------ the game: things are made by world.py from the place file and the 3D file
function new(c, name, parent) local o = API.classes[c] and API.classes[c][1] ~= "" and services[c] or nil if parent == nil then o = service(c) else o = make(c) o._p.Name = name o._p.Parent = parent table.insert(parent._k, o) revision = revision + 1 end return o end
function put(o, k, v) o._p[k] = v end
function enumOf(e, n) for _, i in pairs(API.enums[e]) do end for name, value in pairs(API.enums[e]) do if value == n then return Enum[e][name] end end error(e .. " has no value " .. n) end
function skin(o, id) local s = make("SurfaceAppearance") s._p.ColorMapContent = { Uri = id } s.Parent = o end
local loaded = {}
local function env(s) return setmetatable({ script = s }, { __index = _G }) end
require = function(m)
	if loaded[m] == nil then loaded[m] = assert(load(m._p.Source, "=" .. m.Name, "t", env(m)))() end
	return loaded[m]
end
function runScript(s, server) serverSide = server task.spawn(assert(load(s._p.Source, "=" .. s.Name, "t", env(s)))) serverSide = false end

local char, hum, root, head, camera
function enter(x, y, z)
	player = make("Player") player._p.Name, player._p.UserId = "Tester", 7
	char, hum, root, head, camera = make("Model"), make("Humanoid"), make("Part"), make("Part"), make("Camera")
	char.Name, root.Name, head.Name = "Tester", "HumanoidRootPart", "Head"
	hum.Parent, root.Parent, head.Parent, char.Parent = char, char, char, workspace
	hum._p.FloorMaterial = Enum.Material.Concrete
	root.Size, head.Size, root.Anchored, head.Anchored = vec(2, 2, 1), vec(1, 1, 1), true, true
	local pg = make("Folder") pg._p.Name = "PlayerGui" pg.Parent = player
	player._p.Character = char
	service("Players")._p.LocalPlayer = player
	camera._p.ViewportSize = Vector2.new(1280, 720) camera._p.FieldOfView = 70
	camera.Parent = workspace workspace._p.CurrentCamera = camera
	stand(x, y, z, 0, 0)
end
function stand(x, y, z, yaw, pitch)
	root.CFrame, head.CFrame = CFrame.new(x, 3, z), CFrame.new(x, y, z)
	camera.CFrame = CFrame.new(x, y, z) * CFrame.Angles(0, yaw, 0) * CFrame.Angles(pitch, 0, 0)
end
function lookAt(x, y, z) camera.CFrame = CFrame.lookAt(camera.CFrame.Position, vec(x, y, z)) end
function watchShots(e) e.Event:Connect(function(o, d, name)
	shots = shots + 1
	lastGun, lastDir = name, { d.X, d.Y, d.Z }
	if name ~= "AR15" then return end
	-- where does the dot on the glass appear from the eye? the bullet has to fly there
	local lens = F.FindFirstChild(F.FindFirstChild(camera, "Viewmodel"), "Dot")
	local s = dotState()
	if s[1] and camera.FieldOfView < 36 then
		local p = lens.CFrame * vec((s[2] - 0.5) * lens.Size.X, (0.5 - s[3]) * lens.Size.Y, 0) - o
		dirError = math.max(dirError, (p.Unit - d).Magnitude)
		aimedShots = (aimedShots or 0) + 1
	end
end) end
function F.Fire(o, ...) fire(o.Event, ...) end
-- only for pictures: what is loose falls down and stays where it lands
local function fall(dt)
	local all, held, hangs = F.GetDescendants(workspace), {}, {}
	for _, w in ipairs(all) do if w._c.name == "WeldConstraint" and w._p.Part0 and w._p.Part1 and w._p.Part1._p.Parent then held[w._p.Part1] = true hangs[w._p.Part0] = hangs[w._p.Part0] or {} table.insert(hangs[w._p.Part0], w._p.Part1) end end
	for _, d in ipairs(all) do
		local wood = d.Name:match("^W_Door")
		if (d.Name == "Chip" or d.Name == "Case" or d.Name == "Shard" or wood) and not held[d] and not rawget(d, "_rest") and not d.Anchored then
			local v = d._p.AssemblyLinearVelocity + vec(0, -120 * dt, 0) d._p.AssemblyLinearVelocity = v
			local move = v * dt
			if d.Position.Y + move.Y < 0.03 then
				move = vec(0, 0.02 + 0.03 * (wood and 1 or math.random()) - d.Position.Y, 0) rawset(d, "_rest", true)
				if d.Name ~= "Case" then d._p.CFrame = CFrame.new(d.Position) * CFrame.Angles(math.pi / 2 * (d.Name == "Shard" and d.Size.X < 0.1 and 0 or 1), 0, d.Name == "Shard" and math.pi / 2 or 0) end
			end
			d._p.CFrame = cf(d._p.CFrame.p + move, d._p.CFrame.r)
			for _, p in ipairs(hangs[d] or {}) do p._p.CFrame = cf(p._p.CFrame.p + move, p._p.CFrame.r) end
		end
	end
end
gravity = false
local turnRate, tiltRate, base = 0, 0, nil
function frame(dt)
	now = now + dt
	for _, s in ipairs(steps) do
		if s[1] >= 200 then
			if turnRate ~= 0 then camera.CFrame = CFrame.new(camera.CFrame.p.X, camera.CFrame.p.Y, camera.CFrame.p.Z) * CFrame.Angles(0, turnRate * dt, 0) * cf(vec(), camera.CFrame.r) end
			if tiltRate ~= 0 then camera.CFrame = camera.CFrame * CFrame.Angles(tiltRate * dt, 0, 0) end
			base = camera.CFrame
		end
		s[2](dt)
	end
	local R = service("RunService")
	fire(R.Stepped, now, dt) run_due() fire(R.Heartbeat, dt) if gravity then fall(dt) end
end
local function send(sig, name) local mouse = name:find("Mouse") fire(sig, { UserInputType = mouse and Enum.UserInputType[name] or Enum.UserInputType.Keyboard, KeyCode = mouse and Enum.KeyCode.Unknown or Enum.KeyCode[name] }, false) end
function press(n) send(service("UserInputService").InputBegan, n) end
function release(n) send(service("UserInputService").InputEnded, n) end
local function flat(c) local o = { c.p.X, c.p.Y, c.p.Z } for i = 1, 9 do o[3 + i] = c.r[i] end return o end
local function vm() return F.FindFirstChild(camera, "Viewmodel") end
function partPose(n) return flat(F.FindFirstChild(vm(), n).CFrame) end
function partClear(n) return F.FindFirstChild(vm(), n).Transparency end
function basePose() return flat(base) end
function cameraPose() return flat(camera.CFrame) end
function dotState() for _, g in ipairs(F.FindFirstChild(vm(), "Dot")._k) do if g.Name ~= "Coat" then local d = F.FindFirstChildOfClass(g, "Frame") return { d.Visible, d.Position[1], d.Position[3] } end end end
function fov() return camera.FieldOfView end
function blur() return F.FindFirstChildOfClass(service("Lighting"), "DepthOfFieldEffect").NearIntensity end
function setSpeed(s) root._p.AssemblyLinearVelocity = vec(0, 0, -s) end
function walkSpeed() return hum.WalkSpeed end
function turn(r) turnRate = r end
function tilt(r) tiltRate = r end
function pitch() return math.deg(math.asin(base.LookVector.Y)) end
function shown() return vm() ~= nil end
function kill() hum._p.Health = 0 end
function air(on, vy) hum._p.FloorMaterial = on and Enum.Material.Air or Enum.Material.Grass local v = root._p.AssemblyLinearVelocity root._p.AssemblyLinearVelocity = vec(v.X, vy or 0, v.Z) end
-- the flames that are lit: { x, y, z of the middle, x, y, z of the flat side, size, tile } for each card
function flames() local o = {} for _, p in ipairs(vm()._k) do if p.Name == "Flame" then local g = F.FindFirstChildOfClass(p, "SurfaceGui") local im = F.FindFirstChildOfClass(g, "ImageLabel") local c = p.CFrame
	if g.Enabled then o[#o + 1] = { c.p.X, c.p.Y, c.p.Z, c.r[3], c.r[6], c.r[9], p.Size.X, im.ImageRectOffset.X / 256 + im.ImageRectOffset.Y / 64 } end end end return o end
function muzzleLight() local m = 0 for _, n in ipairs({ "Muzzle", "MuzzleBare" }) do local p = F.FindFirstChild(vm(), n) if p then m = math.max(m, F.FindFirstChildOfClass(p, "PointLight").Brightness) end end return m end
-- everything that stands in the world, for a look at it in Blender
function dump() local o = {} for _, d in ipairs(F.GetDescendants(workspace)) do if F.IsDescendantOf(d, char) then elseif d._c.set.Anchored and d.Transparency + d.LocalTransparencyModifier < 1 or (d._c.set.Anchored and d.Name == "Mark") then
	local dec = F.FindFirstChildOfClass(d, "Decal") local s = d.Size
	o[#o + 1] = { d.Name, d._c.name, { s.X, s.Y, s.Z }, flat(d.CFrame), dec and dec.Texture or "", dec and (dec._p.Color3 or Color3.new(1, 1, 1)) or d.Color, d.Transparency, d._p.Shape and d._p.Shape.Name or "Block", d._p.Mesh or "", d.Material.Name } end end return o end
function sightGlass() local p = vm() and F.FindFirstChild(vm(), "Dot") if not p then return nil end local s = dotState() return { flat(p.CFrame), { p.Size.X, p.Size.Y }, s[1], s[2], s[3] } end
function lamps() local o = {} for _, d in ipairs(F.GetDescendants(workspace)) do if d._c.name == "SurfaceLight" then local p = d.Parent.Position o[#o + 1] = { { p.X, p.Y, p.Z }, d.Range, 320 * d.Brightness, { 0.9, 0.95, 1 } } end end return o end
function count(name) local n = 0 for _, d in ipairs(F.GetDescendants(workspace)) do if d.Name == name then n = n + 1 end end return n end
function find(name, i) for _, d in ipairs(F.GetDescendants(workspace)) do if d.Name == name then i = i - 1 if i == 0 then return d end end end end
function where(o) return flat(o.CFrame) end
function sunAt() return service("Lighting"):GetSunDirection() end
