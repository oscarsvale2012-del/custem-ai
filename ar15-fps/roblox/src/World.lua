-- What everybody sees and hears when a bullet arrives: holes, dust, splinters and glass. Runs on every player's own computer.
local Debris = game:GetService("Debris")
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")

local folder = script.Parent
local Settings = require(folder:WaitForChild("Settings"))
local Art = require(folder:WaitForChild("Art"))
local Sounds = require(folder:WaitForChild("Sounds"))
local Glass = require(folder:WaitForChild("Glass"))
local World = {}

local stuff = Instance.new("Folder")
stuff.Name = "FPS_Effects"
stuff.Parent = workspace

local function between(a, b)
	return a + (b - a) * math.random()
end

local function scatter(way, spread) -- a direction close to the given one
	local v = way + Vector3.new(between(-1, 1), between(-1, 1), between(-1, 1)) * spread
	return v.Magnitude > 0.01 and v.Unit or way
end

local function quiet(part)
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Massless = true
	return part
end

------------------------------------------------------------------ pictures on surfaces
local pictures = {}
local function picture(name)
	if pictures[name] == nil then
		pictures[name] = Art.picture(name)
	end
	return pictures[name]
end
World.picture = picture

local stuck = {}
-- lies on a surface; "up" in the picture is up in the world, turned by roll
local function facing(position, normal, roll)
	local up = math.abs(normal.Y) > 0.98 and Vector3.new(1, 0, 0) or Vector3.new(0, 1, 0)
	return CFrame.lookAt(position, position + normal, up) * CFrame.Angles(0, 0, roll or 0)
end

local function sticker(name, position, normal, width, height, roll, target, plain)
	local part = quiet(Instance.new("Part"))
	part.Name = "Mark"
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	local cf = facing(position + normal * (0.012 + 0.006 * math.random()), normal, roll) -- never two at the same height
	local id = picture(name)
	if id ~= "" then
		part.Transparency = 1
		part.Size = Vector3.new(width, height, 0.004)
		part.CFrame = cf
		local decal = Instance.new("Decal")
		decal.Face = Enum.NormalId.Front
		decal.Texture = id
		local relief = picture(name .. "_n")
		if relief ~= "" then
			pcall(function() -- light plays over the edges of the hole; not in every version of Roblox
				decal.ColorMap = id
				decal.NormalMap = relief
			end)
		end
		decal.Parent = part
	else -- the pictures were not imported: a plain round mark
		part.Shape = Enum.PartType.Cylinder
		part.Size = Vector3.new(0.01, width * 0.34, height * 0.34)
		part.Color = plain or Color3.fromRGB(26, 24, 22)
		part.CFrame = cf * CFrame.Angles(0, math.pi / 2, 0)
	end
	if target and not target.Anchored then
		local weld = Instance.new("WeldConstraint")
		weld.Part0, weld.Part1 = target, part
		weld.Parent = part
	else
		part.Anchored = true
	end
	part.Parent = stuff
	table.insert(stuck, part)
	while #stuck > Settings.MaxHoles do
		table.remove(stuck, 1):Destroy()
	end
	return part
end
World.sticker = sticker

------------------------------------------------------------------ dust, splinters, sparks
local bench = quiet(Instance.new("Part")) -- carries the emitters for a moment
bench.Name = "Bench"
bench.Anchored = true
bench.Transparency = 1
bench.Size = Vector3.new(0.1, 0.1, 0.1)
bench.CFrame = CFrame.new(0, 0, 0)
bench.Parent = stuff

local function keys(...)
	local p, out = { ... }, {}
	for i = 1, #p, 2 do
		table.insert(out, NumberSequenceKeypoint.new(p[i], p[i + 1]))
	end
	return NumberSequence.new(out)
end

local function puff(position, way, count, props)
	local spot = Instance.new("Attachment")
	spot.CFrame = facing(position, way)
	spot.Parent = bench
	local e = Instance.new("ParticleEmitter")
	e.Enabled = false
	e.EmissionDirection = Enum.NormalId.Front
	e.Rotation = NumberRange.new(0, 360)
	e.LightInfluence = 1
	for k, v in pairs(props) do
		e[k] = v
	end
	e.Parent = spot
	e:Emit(count)
	Debris:AddItem(spot, 4)
end

local function cloud(position, way, color, size, count, cover)
	local id = picture("dust")
	puff(position, way, count, {
		Texture = id ~= "" and id or "rbxasset://textures/particles/smoke_main.dds",
		Color = ColorSequence.new(color),
		Lifetime = NumberRange.new(0.6, 1.7),
		Speed = NumberRange.new(2, 15),
		Drag = 8,
		SpreadAngle = Vector2.new(24, 24),
		RotSpeed = NumberRange.new(-20, 20),
		Acceleration = Vector3.new(0, -1.2, 0),
		Size = keys(0, 0.12 * size, 0.25, 0.8 * size, 1, 1.7 * size),
		Transparency = keys(0, 1 - 0.75 * cover, 0.3, 1 - 0.5 * cover, 1, 1),
	})
end

local function sparks(position, way, count)
	puff(position, way, count, {
		Texture = "rbxasset://textures/particles/sparkles_main.dds",
		Color = ColorSequence.new(Color3.fromRGB(255, 226, 170), Color3.fromRGB(255, 130, 50)),
		LightEmission = 1, LightInfluence = 0, Brightness = 5,
		Orientation = Enum.ParticleOrientation.VelocityParallel,
		Squash = keys(0, -2, 1, -1),
		Lifetime = NumberRange.new(0.1, 0.4),
		Speed = NumberRange.new(20, 60),
		Drag = 4,
		Acceleration = Vector3.new(0, -90, 0),
		SpreadAngle = Vector2.new(40, 40),
		Size = keys(0, 0.08, 1, 0.02),
		Transparency = keys(0, 0, 0.7, 0.2, 1, 1),
	})
end

local loose = 0
-- little pieces that fly off, bounce and stay for a while
local function chips(position, way, count, color, material, long, speed)
	for _ = 1, count do
		if loose > 110 then
			return
		end
		loose = loose + 1
		local s = between(0.03, 0.09)
		local p = Instance.new(material == Enum.Material.Wood and "Part" or "WedgePart")
		p.Name = "Chip"
		p.Size = Vector3.new(s, s * between(0.4, 0.9), s * between(1, long))
		p.Color = color
		p.Material = material
		p.CanQuery, p.CanTouch, p.CastShadow = false, false, false
		p.CollisionGroup = World.group
		p.CFrame = CFrame.new(position + way * 0.12) * CFrame.Angles(between(0, 6), between(0, 6), between(0, 6))
		p.Parent = stuff
		p.AssemblyLinearVelocity = scatter(way, 0.7) * between(speed * 0.3, speed)
		p.AssemblyAngularVelocity = Vector3.new(between(-40, 40), between(-40, 40), between(-40, 40))
		task.delay(between(4, 7), function()
			loose = loose - 1
			p:Destroy()
		end)
	end
end

local CONCRETE = Color3.fromRGB(168, 164, 156)
local WOOD = Color3.fromRGB(176, 134, 88)

-- walls, floors, crates, barrels
function World.static(hit, direction)
	local at, n, kind = hit.position, hit.normal, hit.kind
	if (at - workspace.CurrentCamera.CFrame.Position).Magnitude > 600 then
		return
	end
	local out = (n * 1.6 + direction - n * (2 * direction:Dot(n))).Unit -- between straight out and the ricochet
	local target = hit.part
	if kind == "concrete" then
		local s = between(0.85, 1.35)
		sticker("hole_concrete" .. math.random(1, 3), at, n, s, s, between(0, 6.28), target)
		cloud(at, n, CONCRETE, 1, 7, 0.75)
		chips(at, out, math.random(3, 6), CONCRETE, Enum.Material.Concrete, 1.6, 26)
		if math.random() < 0.25 then
			sparks(at, out, 5)
		end
	elseif kind == "wood" then
		local s = between(0.75, 1.05)
		sticker("hole_wood" .. math.random(1, 3), at, n, s, s, 0, target, Color3.fromRGB(52, 34, 20))
		cloud(at, n, WOOD, 0.6, 4, 0.5)
		chips(at, out, math.random(3, 5), WOOD, Enum.Material.Wood, 4, 20)
		if hit.exit then
			sticker("exit_wood" .. math.random(1, 2), hit.exit, hit.exitNormal, s * 1.1, s * 1.1, 0, target, Color3.fromRGB(52, 34, 20))
			chips(hit.exit, direction, 4, WOOD, Enum.Material.Wood, 4, 26)
		end
		Sounds.at("HitWood", at, 0.3)
	elseif kind == "metal" then
		sticker("hole_metal1", at, n, 0.62, 0.62, between(0, 6.28), target)
		sparks(at, out, math.random(9, 16))
		Sounds.at("HitMetal", at, 0.25)
	elseif kind == "dirt" then
		cloud(at, n, Color3.fromRGB(108, 92, 70), 1.7, 10, 0.8)
		chips(at, n, math.random(4, 7), Color3.fromRGB(78, 64, 48), Enum.Material.Ground, 1.4, 24)
	else
		cloud(at, n, Color3.fromRGB(180, 172, 160), 0.7, 4, 0.5)
	end
end

------------------------------------------------------------------ doors
function World.door(piece, at, normal, exit, exitNormal, direction, broken)
	if piece and piece.Parent then
		local cf = piece.CFrame
		local p, n = cf:PointToWorldSpace(at), cf:VectorToWorldSpace(normal)
		if #broken == 0 or broken[1] ~= piece then
			-- pictures follow the grain of the boards, which run up and down
			local s = between(0.8, 1.15)
			sticker("hole_wood" .. math.random(1, 3), p, n, s, s * between(1, 1.35), 0, piece, Color3.fromRGB(52, 34, 20))
			if exit then
				sticker("exit_wood" .. math.random(1, 2), cf:PointToWorldSpace(exit), cf:VectorToWorldSpace(exitNormal), s * 1.1, s * 1.4, 0, piece, Color3.fromRGB(52, 34, 20))
			end
		end
		cloud(p, n, WOOD, 0.6, 4, 0.5)
		chips(p, n, 3, WOOD, Enum.Material.Wood, 4, 16)
		chips(exit and cf:PointToWorldSpace(exit) or p, direction, 5, WOOD, Enum.Material.Wood, 5, 30)
		Sounds.at("HitWood", p, 0.4)
	end
	for i, b in ipairs(broken) do
		if b.Parent and i <= 6 then
			cloud(b.Position, direction, WOOD, 1.2, 6, 0.6)
			chips(b.Position, direction, 6, WOOD, Enum.Material.Wood, 7, 24)
		end
	end
	if #broken > 0 then
		Sounds.at("WoodBreak", broken[1].Position, 0.8)
	end
end

------------------------------------------------------------------ glass
local panes = {}

local function drop(pane, shard, push)
	if shard.loose then
		return
	end
	shard.loose = true
	local first = shard.parts[1]
	if not first then
		return
	end
	for i, p in ipairs(shard.parts) do
		if i > 1 then
			local w = Instance.new("WeldConstraint")
			w.Part0, w.Part1 = first, p
			w.Parent = p
		end
		p.CollisionGroup = World.group
		p.CanCollide = true
	end
	for _, p in ipairs(shard.parts) do
		p.Anchored = false
	end
	first.AssemblyLinearVelocity = push + Vector3.new(between(-1, 1), between(-2, 0), between(-1, 1))
	first.AssemblyAngularVelocity = Vector3.new(between(-5, 5), between(-5, 5), between(-5, 5))
	task.delay(between(7, 12), function()
		for _, p in ipairs(shard.parts) do
			p:Destroy()
		end
	end)
end

-- the whole pane turns into shards that still hang in their places
local function crack(pane, x, y, seed)
	local frame, width, height, thick = Glass.frame(pane)
	local state = { shards = {}, frame = frame, parts = {}, marks = {} }
	panes[pane] = state
	thick = math.max(0.03, math.min(thick, 0.08))
	for _, shape in ipairs(Glass.fracture(width, height, x, y, seed, Settings.Shards)) do
		local shard = { x = shape.x, y = shape.y, away = shape.away, rim = shape.rim, area = shape.area, parts = {} }
		local lean = CFrame.Angles(between(-0.012, 0.012), between(-0.012, 0.012), 0) -- every shard mirrors the light a little differently
		for i = 2, #shape.points - 1 do
			for _, w in ipairs(Glass.wedges(shape.points[1], shape.points[i], shape.points[i + 1], thick)) do
				local p = Instance.new("WedgePart")
				p.Name = "Shard"
				p.Size = w[1]
				p.CFrame = frame * CFrame.new(shape.x, shape.y, 0) * lean * CFrame.new(-shape.x, -shape.y, 0) * w[2]
				p.Material = Enum.Material.SmoothPlastic -- not Glass: Roblox hides holes and dust behind that material
				p.Color = pane.Color
				p.Transparency = math.max(0.35, pane.Transparency - 0.12)
				p.Reflectance = 0.14
				p.Anchored = true
				p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
				p.Parent = stuff
				table.insert(shard.parts, p)
				table.insert(state.parts, p)
			end
		end
		table.insert(state.shards, shard)
	end
	pane.LocalTransparencyModifier = 1
	return state
end

local function clear(pane)
	local state = panes[pane]
	if state then
		for _, p in ipairs(state.parts) do
			p:Destroy()
		end
	end
	panes[pane] = nil
	pane.LocalTransparencyModifier = 0
end
World.repair = clear

function World.glass(pane, x, y, seed, broken, direction, power)
	if not pane or not pane.Parent then
		return
	end
	local state = panes[pane]
	local fresh = not state
	state = state or crack(pane, x, y, seed)
	local frame = state.frame
	local at = frame * Vector3.new(x, y, 0)
	local side = frame.LookVector:Dot(direction) > 0 and -1 or 1
	-- the hole with its web of fine cracks
	if not broken then
		local s = between(1.7, 2.4)
		local mark = sticker("hole_glass" .. math.random(1, 2), at + frame.LookVector * (-side * 0.05), frame.LookVector * -side, s, s, between(0, 6.28), nil, Color3.fromRGB(225, 235, 235))
		table.insert(state.marks, { part = mark, x = x, y = y })
		table.insert(state.parts, mark)
	end
	for _, m in ipairs(state.marks) do -- where the glass is gone, its cracks are gone too
		if broken or ((m.x ~= x or m.y ~= y) and math.sqrt((m.x - x) ^ 2 + (m.y - y) ^ 2) < 1.1) then
			m.part:Destroy()
		end
	end
	for _, shard in ipairs(state.shards) do
		local far = math.sqrt((shard.x - x) ^ 2 + (shard.y - y) ^ 2)
		local falls = broken or far < (fresh and 0.2 or 0.75) or (not fresh and far < 2.2 and math.random() < 0.3)
		if broken and shard.rim and shard.area < 1.1 and math.random() < 0.55 then
			falls = false -- teeth stay in the frame
		end
		if falls and not shard.loose then
			local push = direction * (16 * power / (1 + 2.2 * far * far))
			task.delay(broken and far * 0.035 + between(0, 0.22) or 0, function()
				drop(state, shard, push)
			end)
		end
	end
	puff(at, direction, broken and 26 or 9, { -- glitter
		Texture = "rbxasset://textures/particles/sparkles_main.dds",
		Color = ColorSequence.new(Color3.fromRGB(225, 240, 238)),
		LightEmission = 0.3, Brightness = 1.5,
		Lifetime = NumberRange.new(0.3, 0.9), Speed = NumberRange.new(4, 26), Drag = 3, Acceleration = Vector3.new(0, -60, 0), SpreadAngle = Vector2.new(46, 46),
		Size = keys(0, 0.05, 1, 0.03), Transparency = keys(0, 0.2, 0.7, 0.5, 1, 1),
	})
	Sounds.at(broken and "GlassShatter" or "GlassCrack", at, broken and 0.9 or 0.4)
end

-- the bullet itself: a thin bright streak that leaves the barrel and flies to the place where it hits
local flying = {}
local SPEED = 1500
function World.bullet(from, to, bright)
	local way = to - from
	local far = way.Magnitude
	if far < 3 or #flying > 30 then
		return
	end
	local p = Instance.new("Part")
	p.Name = "Bullet"
	p.Anchored = true
	p.CanCollide, p.CanTouch, p.CanQuery, p.CastShadow = false, false, false, false
	p.Material = Enum.Material.Neon
	p.Color = Color3.fromRGB(255, 214, 140)
	p.Transparency = bright and 0.15 or 0.6
	local long = math.min(bright and 7 or 4, far * 0.5)
	p.Size = Vector3.new(0.035, 0.035, long)
	way = way.Unit
	p.CFrame = CFrame.lookAt(from + way * long * 0.5, to)
	p.Parent = stuff
	table.insert(flying, { part = p, way = way, left = far - long })
end

function World.fly(dt)
	for i = #flying, 1, -1 do
		local f = flying[i]
		local step = math.min(SPEED * dt, f.left)
		if f.left <= 0 then
			f.part:Destroy()
			table.remove(flying, i)
		else
			f.part.CFrame = f.part.CFrame + f.way * step
			f.left = f.left - step
		end
	end
end

-- somebody else fires
function World.shot(shooter, gun, covered, origin)
	if shooter ~= Players.LocalPlayer.UserId then
		local config = Settings.Weapons[gun]
		Sounds.at(covered and "ShotSuppressed" or config.ShotSound or "Shot", origin, covered and config.SuppressedVolume or config.ShotVolume, config.ShotSpeed)
	end
end

World.group = "Default"
function World.start()
	if folder:GetAttribute("Groups") then
		World.group = "FPS_Debris"
	end
	local remote = folder:WaitForChild("Effects")
	local me = Players.LocalPlayer.UserId
	remote.OnClientEvent:Connect(function(what, ...)
		if what == "static" then
			local shooter, hit, direction = ...
			if shooter ~= me then -- your own holes are already there
				World.static(hit, direction)
			end
		elseif World[what] then
			World[what](...)
		end
	end)
	for _, pane in ipairs(CollectionService:GetTagged("BreakableGlass")) do -- broken before you came in
		local x, y, seed = pane:GetAttribute("X"), pane:GetAttribute("Y"), pane:GetAttribute("Seed")
		if seed and not pane:GetAttribute("Broken") then
			crack(pane, x, y, seed)
		end
	end
end

return World
