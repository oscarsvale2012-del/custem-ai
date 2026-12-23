-- added to the stand-in for Roblox of the gun game (ar15-fps/tests/fake_roblox.lua): seats, joints, models that can be moved and scaled, the mouse
math.clamp = math.clamp or function(x, a, b) assert(a <= b) return x < a and a or x > b and b or x end
function F.FindFirstAncestor(o, n) o = o.Parent while o do if o._p.Name == n then return o end o = o._p.Parent end end
function F.FindFirstChildWhichIsA(o, c, deep) for _, q in ipairs(deep and F.GetDescendants(o) or F.GetChildren(o)) do if isA(q._c, c) then return q end end end
do -- waits like the real one when a limit is given
	local find = F.FindFirstChild
	F.FindFirstChild = function(o, n, deep) if deep then for _, q in ipairs(F.GetDescendants(o)) do if q._p.Name == n then return q end end return nil end return find(o, n) end
	F.WaitForChild = function(o, n, limit) local c, t = find(o, n), now while not c and limit and now - t < limit and coroutine.isyieldable() do task.wait(0.05) c = find(o, n) end assert(c or limit, "WaitForChild would hang: " .. n) return c end
end
local watch = setmetatable({}, { __mode = "k" })
function F.GetPropertyChangedSignal(o, k) assert(o._c.set[k] or o._c.read[k], "no property " .. k) watch[o] = watch[o] or {} watch[o][k] = watch[o][k] or signal() return watch[o][k] end
local function force(o, k, v) o._p[k] = v if watch[o] and watch[o][k] then fire(watch[o][k]) end end
local function base(o) return isA(o._c, "BasePart") end
function F.Sit(seat, h)
	assert(typeof(h) == "Instance" and h._c.name == "Humanoid", "Seat:Sit needs a Humanoid") assert(F.IsDescendantOf(h, workspace), "the character is not in the world") assert(not seat._p.Occupant, "the seat is taken")
	local w = make("Weld") w._p.Name = "SeatWeld" w._p.Part0, w._p.Part1 = seat, F.FindFirstChild(h.Parent, "HumanoidRootPart") w._p.C0, w._p.C1 = CFrame.new(0, 0.5, 0), CFrame.new(0, -1.5, 0) w.Parent = seat
	h._p.SeatPart = seat force(seat, "Occupant", h)
end
function jump(h) local seat = h._p.SeatPart F.Destroy(F.FindFirstChild(seat, "SeatWeld")) h._p.SeatPart = nil force(seat, "Occupant", nil) end
function F.GetScale(m) return rawget(m, "_a").scale__ or 1 end
function F.GetPivot(m)
	if base(m) then return m._p.CFrame end
	if m._p.PrimaryPart then return m._p.PrimaryPart._p.CFrame end
	if not m._a.pivot__ then local lo, hi = { 1e9, 1e9, 1e9 }, { -1e9, -1e9, -1e9 } for _, p in ipairs(F.GetDescendants(m)) do if base(p) then for i, k in ipairs({ "X", "Y", "Z" }) do lo[i], hi[i] = math.min(lo[i], p.Position[k]), math.max(hi[i], p.Position[k]) end end end m._a.pivot__ = CFrame.new((lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2, (lo[3] + hi[3]) / 2) end
	return m._a.pivot__
end
function F.PivotTo(m, to) assert(typeof(to) == "CFrame") local mv = to * F.GetPivot(m):Inverse() for _, p in ipairs(F.GetDescendants(m)) do if base(p) then p._p.CFrame = mv * p._p.CFrame end end if not m._p.PrimaryPart then m._a.pivot__ = to end end
function F.ScaleTo(m, s) assert(s > 0 and s == s) local k, c = s / F.GetScale(m), F.GetPivot(m).p for _, p in ipairs(F.GetDescendants(m)) do if base(p) then p._p.Size = p._p.Size * k p._p.CFrame = cf(c + (p._p.CFrame.p - c) * k, p._p.CFrame.r) end end m._a.scale__ = s end
function F.GetGamepadState() return pad or {} end
function F.IsMouseButtonPressed(_, b) assert(typeof(b) == "EnumItem") return held and held[b.Name] or false end
function move(dx, dy) fire(service("UserInputService").InputChanged, { UserInputType = Enum.UserInputType.MouseMovement, KeyCode = Enum.KeyCode.Unknown, Delta = vec(dx, dy, 0) }, false) end
-- joints: from the fixed parts outwards every joined part takes its place
function solve()
	local J, done, queue = {}, {}, {}
	for _, o in ipairs(F.GetDescendants(workspace)) do
		if (o._c.name == "Weld" or o._c.name == "Motor6D") and o.Enabled ~= false and o._p.Part0 and o._p.Part1 then
			local a, b, m = o._p.Part0, o._p.Part1, o.C0 * o.C1:Inverse()
			J[a] = J[a] or {} J[b] = J[b] or {} table.insert(J[a], { b, m }) table.insert(J[b], { a, m:Inverse() })
		elseif base(o) and o.Anchored then queue[#queue + 1] = o done[o] = true end
	end
	local i = 1 local function spread() while queue[i] do local a = queue[i] for _, j in ipairs(J[a] or {}) do if not done[j[1]] then done[j[1]] = true j[1]._p.CFrame = a._p.CFrame * j[2] queue[#queue + 1] = j[1] end end i = i + 1 end end spread()
	if root and not done[root] and root._p.Parent then done[root] = true queue[#queue + 1] = root spread() end -- a character that stands on its own
end
function set(o, k, v) o[k] = v end
function typeOf(c, k) return class(c).set[k] end
-- a normal standing R6 character, made from the rig of the file
function newPlayer(rig, x, y, z, r15)
	player = make("Player") player._p.Name, player._p.UserId = "Tester", 7 local pg = make("Folder") pg._p.Name = "PlayerGui" pg.Parent = player char = F.Clone(rig) char._p.Name = "Tester" local map = {}
	for _, p in ipairs(F.GetChildren(char)) do map[p.Name] = p end
	for _, j in ipairs(F.GetDescendants(char)) do if j._c.name == "Weld" then F.Destroy(j) elseif j._c.name == "Motor6D" then j._p.Enabled = true j._p.Part0, j._p.Part1 = map[j._p.Part0.Name], map[j._p.Part1.Name] end end
	hum = map.Humanoid root = map.HumanoidRootPart root._p.Anchored = false char._p.PrimaryPart = root root._p.CFrame = CFrame.new(x, y, z)
	local hat, h = make("Accessory"), make("Part") hat._p.Name, h._p.Name = "Hat", "Handle" h.Parent = hat hat.Parent = char local face = make("Decal") face._p.Name = "face" face.Parent = map.Head
	if r15 then for _, n in ipairs({ "Torso", "Left Arm", "Right Arm", "Left Leg", "Right Leg" }) do F.Destroy(map[n]) end end
	char.Parent = workspace camera = make("Camera") camera._p.FieldOfView = 70 camera._p.CameraType = Enum.CameraType.Custom camera._p.CFrame = CFrame.new() camera.Parent = workspace workspace._p.CurrentCamera = camera player._p.Character = char service("Players")._p.LocalPlayer = player
	return char
end
function pressPrompt(p) assert(p.Enabled, "the prompt is off") fire(p.Triggered, player) end
function press(name, k) fire(service("UserInputService").InputBegan, { UserInputType = k and Enum.UserInputType.Keyboard or Enum.UserInputType[name], KeyCode = k and Enum.KeyCode[name] or Enum.KeyCode.Unknown }, false) end
function release(name, k) fire(service("UserInputService").InputEnded, { UserInputType = k and Enum.UserInputType.Keyboard or Enum.UserInputType[name], KeyCode = k and Enum.KeyCode[name] or Enum.KeyCode.Unknown }, false) end
function other(e, ...) fire(e.OnClientEvent, ...) end -- something another player did
DEFAULT.C0, DEFAULT.C1 = CFrame.new(), CFrame.new()
