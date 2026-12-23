-- What everybody sees and hears when a bullet arrives: holes, dust, splinters, glass and blood. Runs on every player's own computer.
local Debris = game:GetService("Debris")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")

local folder = script.Parent
local Settings = require(folder:WaitForChild("Settings"))
local Art = require(folder:WaitForChild("Art"))
local Echo = require(folder:WaitForChild("Echo"))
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

local stuck, blood = {}, {}
-- lies on a surface; "up" in the picture is up in the world, turned by roll
local function facing(position, normal, roll)
	local up = math.abs(normal.Y) > 0.98 and Vector3.new(1, 0, 0) or Vector3.new(0, 1, 0)
	return CFrame.lookAt(position, position + normal, up) * CFrame.Angles(0, 0, roll or 0)
end

local function sticker(name, position, normal, width, height, roll, target, list, plain)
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
		if list == blood then
			decal.Color3 = Color3.new(0.72, 0.6, 0.6) -- darker: it is not paint
		end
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
	list = list or stuck
	table.insert(list, part)
	while #list > Settings.MaxHoles do
		table.remove(list, 1):Destroy()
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
		Echo.at("HitConcrete", at, 0.7)
	elseif kind == "wood" then
		local s = between(0.75, 1.05)
		sticker("hole_wood" .. math.random(1, 3), at, n, s, s, 0, target, nil, Color3.fromRGB(52, 34, 20))
		cloud(at, n, WOOD, 0.6, 4, 0.5)
		chips(at, out, math.random(3, 5), WOOD, Enum.Material.Wood, 4, 20)
		if hit.exit then
			sticker("exit_wood" .. math.random(1, 2), hit.exit, hit.exitNormal, s * 1.1, s * 1.1, 0, target, nil, Color3.fromRGB(52, 34, 20))
			chips(hit.exit, direction, 4, WOOD, Enum.Material.Wood, 4, 26)
		end
		Echo.at("HitWood", at, 0.7)
	elseif kind == "metal" then
		sticker("hole_metal1", at, n, 0.62, 0.62, between(0, 6.28), target)
		sparks(at, out, math.random(9, 16))
		Echo.at("HitMetal", at, 0.6)
	elseif kind == "dirt" then
		cloud(at, n, Color3.fromRGB(108, 92, 70), 1.7, 10, 0.8)
		chips(at, n, math.random(4, 7), Color3.fromRGB(78, 64, 48), Enum.Material.Ground, 1.4, 24)
		Echo.at("HitDirt", at, 0.6)
	else
		cloud(at, n, Color3.fromRGB(180, 172, 160), 0.7, 4, 0.5)
		Echo.at("HitDirt", at, 0.4)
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
			sticker("hole_wood" .. math.random(1, 3), p, n, s, s * between(1, 1.35), 0, piece, nil, Color3.fromRGB(52, 34, 20))
			if exit then
				sticker("exit_wood" .. math.random(1, 2), cf:PointToWorldSpace(exit), cf:VectorToWorldSpace(exitNormal), s * 1.1, s * 1.4, 0, piece, nil, Color3.fromRGB(52, 34, 20))
			end
		end
		cloud(p, n, WOOD, 0.6, 4, 0.5)
		chips(p, n, 3, WOOD, Enum.Material.Wood, 4, 16)
		chips(exit and cf:PointToWorldSpace(exit) or p, direction, 5, WOOD, Enum.Material.Wood, 5, 30)
		Echo.at("HitWood", p, 0.8)
	end
	for i, b in ipairs(broken) do
		if b.Parent and i <= 6 then
			cloud(b.Position, direction, WOOD, 1.2, 6, 0.6)
			chips(b.Position, direction, 6, WOOD, Enum.Material.Wood, 7, 24)
		end
	end
	if #broken > 0 then
		Echo.at("WoodBreak", broken[1].Position, 1, 0.85)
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
				p.Material = Enum.Material.SmoothPlastic -- not Glass: Roblox hides holes, dust and blood behind that material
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
		local mark = sticker("hole_glass" .. math.random(1, 2), at + frame.LookVector * (-side * 0.05), frame.LookVector * -side, s, s, between(0, 6.28), nil, nil, Color3.fromRGB(225, 235, 235))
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
	Echo.at(broken and "GlassShatter" or "GlassCrack", at, broken and 1.2 or 0.8, broken and 1 or 1.5)
end

------------------------------------------------------------------ blood
local function level() -- without the pictures there is no blood, whatever the settings say
	return picture("blood_splat1") ~= "" and Settings.Blood or "Off"
end
local RED = Color3.fromRGB(92, 8, 8)
local ray = RaycastParams.new()
ray.FilterType = Enum.RaycastFilterType.Exclude

local function others() -- bodies and guns do not catch the drops
	local list = { stuff, workspace.CurrentCamera }
	for _, m in ipairs(CollectionService:GetTagged("TestDummy")) do
		table.insert(list, m)
	end
	for _, p in ipairs(Players:GetPlayers()) do
		if p.Character then
			table.insert(list, p.Character)
		end
	end
	return list
end

local function stain(name, hit, size, roll)
	local mark = sticker(name, hit.Position, hit.Normal, size, size, roll or between(0, 6.28), hit.Instance, blood, RED)
	return mark
end

-- runs down a wall
local function run(hit, size)
	local mark = sticker("blood_drip1", hit.Position, hit.Normal, size, size * 0.6, 0, hit.Instance, blood, RED)
	if not mark.Anchored then
		return
	end
	local long = size * between(2.2, 4.5)
	TweenService:Create(mark, TweenInfo.new(between(4, 8), Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Size = Vector3.new(size, long, 0.004), CFrame = mark.CFrame * CFrame.new(0, -(long - size * 0.6) / 2, 0) }):Play()
end

local drops = {}
local function spill(position, way, count, speed, spread)
	for _ = 1, count do
		if #drops > 120 then
			return
		end
		local p = quiet(Instance.new("Part"))
		local s = between(0.025, 0.07)
		p.Name = "Drop"
		p.Color = RED
		p.Material = Enum.Material.SmoothPlastic -- wet
		p.Reflectance = 0.1
		p.Anchored = true
		p.Size = Vector3.new(s, s, s * 2.4)
		p.CFrame = CFrame.new(position)
		p.Parent = stuff
		table.insert(drops, { part = p, at = position, speed = scatter(way, spread) * between(speed * 0.35, speed), size = s, age = 0 })
	end
end

local GRAVITY = Vector3.new(0, -62, 0)
function World.step(dt)
	dt = math.min(dt, 0.05)
	if #drops == 0 then
		return
	end
	ray.FilterDescendantsInstances = others()
	for i = #drops, 1, -1 do
		local d = drops[i]
		d.age = d.age + dt
		d.speed = d.speed + GRAVITY * dt
		local move = d.speed * dt
		local hit = workspace:Raycast(d.at, move, ray)
		if hit or d.age > 3 then
			d.part:Destroy()
			table.remove(drops, i)
			if hit then
				local s = d.size * between(5, 11)
				stain("blood_splat" .. math.random(1, 3), hit, s)
				if math.abs(hit.Normal.Y) < 0.4 and s > 0.35 then
					run(hit, s * 0.5)
				end
			end
		else
			d.at = d.at + move
			d.part.CFrame = CFrame.lookAt(d.at, d.at + d.speed)
		end
	end
end

local room -- see below
local function mist(position, way, count, size)
	local id = picture("blood_mist")
	puff(position, way, count, {
		Texture = id ~= "" and id or "rbxasset://textures/particles/smoke_main.dds",
		Color = ColorSequence.new(id ~= "" and Color3.new(1, 1, 1) or RED),
		Lifetime = NumberRange.new(0.18, 0.5), Speed = NumberRange.new(3, 16), Drag = 7, SpreadAngle = Vector2.new(22, 22), Acceleration = Vector3.new(0, -9, 0),
		Size = keys(0, 0.15 * size, 0.4, 0.8 * size, 1, 1.2 * size), Transparency = keys(0, 0.25, 0.4, 0.55, 1, 1),
	})
end

-- how wide may a spot get before it hangs over the edge of the arm or leg?
room = function(part, at, normal)
	local s, free = part.Size, 4
	for _, axis in ipairs({ { at.X, s.X, normal.X }, { at.Y, s.Y, normal.Y }, { at.Z, s.Z, normal.Z } }) do
		if math.abs(axis[3]) < 0.7 then
			free = math.min(free, 2.3 * (axis[2] / 2 - math.abs(axis[1])))
		end
	end
	return math.max(0.34, free)
end

local bodies = {} -- model -> { wounds, next, pool }

function World.body(part, at, normal, exit, exitNormal, direction, power, dead, head)
	if not part or not part.Parent then
		return
	end
	local cf = part.CFrame
	local p, n = cf:PointToWorldSpace(at), cf:VectorToWorldSpace(normal)
	Echo.at("HitBody", p, 0.9)
	local mode = level()
	if mode == "Off" then
		cloud(p, n, Color3.fromRGB(150, 146, 134), 0.8, 5, 0.6)
		return
	end
	local model = part:FindFirstAncestorOfClass("Model")
	local full = mode == "Realistic"
	mist(p, n, full and 5 or 3, full and 1 or 0.6)
	local s = between(0.36, 0.5)
	sticker("wound" .. math.random(1, 2), p, n, s, s, between(0, 6.28), part, blood, RED)
	if not full then
		return
	end
	-- the cloth soaks it up: a spot that keeps growing
	local wet = sticker("blood_stain1", p - n * 0.006, n, 0.3, 0.3, between(0, 6.28), part, blood, RED)
	local big = math.min(between(0.85, 1.25), room(part, at, normal))
	TweenService:Create(wet, TweenInfo.new(9, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Size = Vector3.new(big, big, 0.004) }):Play()
	spill(p, (n + Vector3.new(0, 0.35, 0)).Unit, math.random(4, 7), 13 * power, 0.6)
	-- out at the back: this is where most of it goes
	local from, way = p, direction
	if exit then
		from = cf:PointToWorldSpace(exit)
		local en = cf:VectorToWorldSpace(exitNormal)
		sticker("wound" .. math.random(1, 2), from, en, s * 1.5, s * 1.5, between(0, 6.28), part, blood, RED)
		mist(from, way, head and 14 or 8, head and 1.8 or 1.3)
		spill(from, way, head and 22 or 12, 34 * power, 0.35)
		ray.FilterDescendantsInstances = others()
		local wall = workspace:Raycast(from, way * 14, ray)
		if wall then
			local far = (wall.Position - from).Magnitude
			task.delay(far / 60, function()
				local size = (head and 2.2 or 1.3) * (0.55 + far * 0.09)
				stain("blood_spray" .. math.random(1, 2), wall, size)
				if math.abs(wall.Normal.Y) < 0.4 then
					for _ = 1, head and 4 or 2 do
						local side = wall.Normal:Cross(Vector3.new(0, 1, 0)).Unit
						local spot = { Position = wall.Position + side * between(-0.3, 0.3) * size + Vector3.new(0, between(-0.2, 0.15) * size, 0), Normal = wall.Normal, Instance = wall.Instance }
						run(spot, between(0.10, 0.22))
					end
				end
			end)
		end
	end
	if model then
		local b = bodies[model] or { wounds = {}, wait = 0.4 }
		bodies[model] = b
		table.insert(b.wounds, { part = part, at = at, age = 0 })
		b.dead = b.dead or dead
	end
end

-- wounds keep dripping; under a body that lies still a pool spreads. Called a few times per second
function World.bleed(dt)
	for model, b in pairs(bodies) do
		local torso = model.Parent and model:FindFirstChild("Torso")
		if not torso then
			bodies[model] = nil
		elseif level() == "Realistic" then
			local humanoid = model:FindFirstChildOfClass("Humanoid")
			b.dead = b.dead or (humanoid and humanoid.Health <= 0)
			b.wait = b.wait - dt
			for _, w in ipairs(b.wounds) do
				w.age = w.age + dt
			end
			if b.wait <= 0 then
				local w = b.wounds[math.random(1, #b.wounds)]
				b.wait = between(0.25, 0.7) * (1 + w.age * 0.08)
				if w.part.Parent and w.age < 40 then
					spill(w.part.CFrame:PointToWorldSpace(w.at), Vector3.new(0, -1, 0), 1, 3, 0.5)
				end
			end
			if b.dead and not b.pool then
				b.still = torso.AssemblyLinearVelocity.Magnitude < 1.2 and (b.still or 0) + dt or 0
				if b.still > 0.5 then
					ray.FilterDescendantsInstances = others()
					local floor = workspace:Raycast(torso.Position, Vector3.new(0, -4, 0), ray)
					if floor then
						b.pool = sticker("blood_pool1", floor.Position, floor.Normal, 0.5, 0.5, between(0, 6.28), floor.Instance, blood, RED)
						local big = between(3.6, 4.8)
						TweenService:Create(b.pool, TweenInfo.new(22, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Size = Vector3.new(big, big, 0.004) }):Play()
						Echo.at("BodyFall", torso.Position, 0.8, 0.8)
					end
				end
			end
		end
	end
end

------------------------------------------------------------------ the dummies breathe, and flinch when they are hit
local flinch = {}
function World.flinch(model, direction, amount)
	flinch[model] = { direction = direction, speed = 7 * amount, angle = 0 }
end

function World.animate(t, dt)
	for i, model in ipairs(CollectionService:GetTagged("TestDummy")) do
		local torso, humanoid = model:FindFirstChild("Torso"), model:FindFirstChildOfClass("Humanoid")
		local root = model:FindFirstChild("HumanoidRootPart")
		if torso and root and humanoid and humanoid.Health > 0 then
			local a = t * 1.5 + i * 1.7
			local f, bend = flinch[model], CFrame.new()
			if f then
				f.speed = f.speed + (-90 * f.angle - 11 * f.speed) * math.min(dt, 0.033)
				f.angle = f.angle + f.speed * math.min(dt, 0.033)
				local way = root.CFrame:VectorToObjectSpace(f.direction)
				bend = CFrame.Angles(way.Z * f.angle, 0, -way.X * f.angle)
			end
			for name, turn in pairs({
				RootJoint = CFrame.new(0, 0.012 * math.sin(a), 0) * bend,
				Neck = CFrame.Angles(0.03 * math.sin(a * 0.5), 0.12 * math.sin(a * 0.23), 0) * bend,
				["Right Shoulder"] = CFrame.Angles(0.02 * math.sin(a), 0, 0.03 + 0.012 * math.sin(a)) * bend * bend,
				["Left Shoulder"] = CFrame.Angles(0.02 * math.sin(a + 0.6), 0, -0.03 - 0.012 * math.sin(a)) * bend * bend,
			}) do
				local joint = name == "RootJoint" and root:FindFirstChild(name) or torso:FindFirstChild(name)
				if joint then
					joint.Transform = turn
				end
			end
		end
	end
end

-- somebody else fires
function World.shot(shooter, gun, covered, origin)
	if shooter ~= Players.LocalPlayer.UserId then
		local config = Settings.Weapons[gun]
		Echo.at(covered and "ShotSuppressed" or "Shot", origin, covered and config.SuppressedVolume or config.ShotVolume, config.ShotSpeed)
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
		elseif what == "body" then
			local model, amount, part, at, normal, exit, exitNormal, direction, power, dead, head = ...
			World.flinch(model, direction, amount)
			World.body(part, at, normal, exit, exitNormal, direction, power, dead, head)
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
	Echo.prepare()
	local slow = 0
	RunService.Heartbeat:Connect(function(dt)
		World.step(dt)
		slow = slow + dt
		if slow > 0.1 then
			World.bleed(slow)
			slow = 0
		end
	end)
	local clock = 0
	RunService.Stepped:Connect(function(_, dt)
		clock = clock + dt
		World.animate(clock, dt)
	end)
end

return World
