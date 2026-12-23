-- The weapons of the jet: hatch, gun, missiles, explosions. Only light, fire and smoke for the eyes: nothing in here hurts anybody.
-- Runs on every player's own computer. Everything is placed as seen from the eye of the pilot (front = -Z).
local Debris = game:GetService("Debris")

local folder = script.Parent
local Settings = require(folder:WaitForChild("Settings"))
local Gun = require(folder:WaitForChild("Gun"))
local Jet = require(folder:WaitForChild("Jet"))

local Weapons = {}
Weapons.__index = Weapons
Weapons.Order = { "AIM9X_L", "AIM9X_R", "AIM120_L", "AIM120_R" }

local AHEAD = Vector3.new(0, 0, -1)

local function numbers(...)
	local points, keys = { ... }, {}
	for i = 1, #points, 2 do
		table.insert(keys, NumberSequenceKeypoint.new(points[i], points[i + 1]))
	end
	return NumberSequence.new(keys)
end

local function invisible(name, parent)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.CastShadow = false
	p.Transparency = 1
	p.Size = Vector3.new(0.2, 0.2, 0.2)
	p.Parent = parent
	return p
end

-- the id of a picture that came with the jet
local function picture(model, name)
	local card = model:FindFirstChild("Fx_" .. name, true)
	if not card then
		return nil
	end
	return Jet.Picture(card)
end

local function emitter(parent, texture, book, props)
	local e = Instance.new("ParticleEmitter")
	e.Enabled = false
	e.EmissionDirection = Enum.NormalId.Front
	if texture then
		e.Texture = texture
		e.FlipbookLayout = book and Enum.ParticleFlipbookLayout[book] or Enum.ParticleFlipbookLayout.None
		e.FlipbookMode = Enum.ParticleFlipbookMode.OneShot
	else
		e.Texture = "rbxasset://textures/particles/" .. (props.LightEmission and props.LightEmission > 0.4 and "fire_main.dds" or "smoke_main.dds")
	end
	for k, v in pairs(props) do
		e[k] = v
	end
	e.Parent = parent
	return e
end

local function sound(parent, id, volume, speed, reach)
	local s = Instance.new("Sound")
	s.SoundId = type(id) == "number" and string.format("rbxassetid://%.0f", id) or id
	s.Volume = volume
	s.PlaybackSpeed = speed
	s.RollOffMinDistance = 20
	s.RollOffMaxDistance = reach or 1500
	s.Parent = parent
	return s
end

-- model: the jet. eye: where the pilot's eye is
function Weapons.new(model, eye)
	local self = setmetatable({ eye = eye, firing = false, open = 0, spin = 0, turn = 0, wait = 0, round = 0, flying = {}, shake = 0, nextTarget = 0, away = {} }, Weapons)
	self.parts = {}
	for _, p in ipairs(model:GetDescendants()) do
		if p:IsA("BasePart") then
			self.parts[p.Name] = p
		end
	end
	self.home = {}
	for _, name in ipairs({ "Gun_Hatch", "Gun_Barrels" }) do
		if self.parts[name] then
			self.home[name] = eye:ToObjectSpace(self.parts[name].CFrame)
		end
	end
	local box = Instance.new("Folder")
	box.Name = "F16_Effects"
	box.Parent = workspace
	self.box = box
	self.pictures = {}
	for _, name in ipairs({ "Explosion", "GroundBlast", "GunFlash", "RocketFire", "Smoke" }) do
		self.pictures[name] = picture(model, name)
	end
	-- the gun points a little down, so that its rounds land on the target field and not behind the hills
	local muzzle = eye * CFrame.new(Gun.Muzzle) * CFrame.Angles(-math.rad(Settings.GunDown), 0, 0)
	self.muzzle = muzzle
	local tip = invisible("Muzzle", box)
	tip.CFrame = muzzle * CFrame.new(-0.35, 0.2, -1.2)
	self.tip = tip
	self.flash = emitter(tip, self.pictures.GunFlash, "Grid4x4", {
		Size = numbers(0, 5, 1, 6.5),
		Transparency = numbers(0, 0, 0.7, 0.1, 1, 1),
		Lifetime = NumberRange.new(0.045, 0.07),
		Speed = NumberRange.new(4, 8),
		Rotation = NumberRange.new(-8, 8),
		LightEmission = 0.9,
		LightInfluence = 0,
		LockedToPart = true,
	})
	if self.flash.FlipbookLayout ~= Enum.ParticleFlipbookLayout.None then
		self.flash.FlipbookMode = Enum.ParticleFlipbookMode.Random
	end
	self.haze = emitter(tip, self.pictures.Smoke, "Grid8x8", {
		Size = numbers(0, 1.2, 1, 7),
		Transparency = numbers(0, 0.55, 0.3, 0.7, 1, 1),
		Lifetime = NumberRange.new(0.7, 1.2),
		Speed = NumberRange.new(14, 22),
		SpreadAngle = Vector2.new(9, 9),
		Drag = 2.5,
		Acceleration = Vector3.new(0, 3, 0),
		Rotation = NumberRange.new(0, 360),
	})
	local lamp = Instance.new("PointLight")
	lamp.Color = Color3.fromRGB(255, 196, 128)
	lamp.Range = 26
	lamp.Brightness = 0
	lamp.Parent = tip
	self.lamp = lamp
	self.voice = sound(tip, Settings.Sounds.Gun, 0, 1)
	self.voice.Looped = true
	self.voice.PlaybackRegionsEnabled = true
	self.voice.LoopRegion = NumberRange.new(Settings.Sounds.GunLoop[1], Settings.Sounds.GunLoop[2])
	self.loud = 0
	-- where the rounds land
	local land = invisible("Land", box)
	self.land = land
	self.dust = emitter(land, self.pictures.Smoke, "Grid8x8", {
		Color = ColorSequence.new(Color3.fromRGB(150, 134, 110)),
		Size = numbers(0, 1.5, 0.3, 4, 1, 7),
		Transparency = numbers(0, 0.2, 0.5, 0.55, 1, 1),
		Lifetime = NumberRange.new(0.6, 1),
		Speed = NumberRange.new(5, 9),
		SpreadAngle = Vector2.new(20, 20),
		Drag = 3,
	})
	return self
end

function Weapons:tracer(from, way, reach)
	local t = invisible("Tracer", self.box)
	t.Transparency = 0
	t.Material = Enum.Material.Neon
	t.Color = Color3.fromRGB(255, 176, 74)
	t.Size = Vector3.new(0.16, 0.16, 14)
	t.CFrame = CFrame.lookAt(from, from + way)
	table.insert(self.flying, { part = t, way = way, left = reach, speed = 1500 })
end

local function ground(from, way, reach, ignore)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	return workspace:Raycast(from, way * reach, params)
end

function Weapons:shot()
	self.round = self.round + 1
	self.flash:Emit(1)
	self.haze:Emit(1)
	self.lamp.Brightness = 5 + 5 * math.random()
	local spread = CFrame.Angles((math.random() - 0.5) * 0.012, (math.random() - 0.5) * 0.012, 0)
	local way = (self.muzzle * spread).LookVector
	local from = self.muzzle.Position + way * 3
	local hit = ground(from, way, 2400, { self.box })
	local reach = hit and (hit.Position - from).Magnitude or 2400
	if self.round % 2 == 0 then
		self:tracer(from, way, reach)
	end
	if hit then
		local at = hit.Position
		task.delay(reach / 1500, function()
			self.land.CFrame = CFrame.new(at) * CFrame.Angles(math.pi / 2, 0, 0) -- the dust jumps up
			self.dust:Emit(2)
		end)
	end
	self.shake = math.min(1, self.shake + 0.25)
end

function Weapons:gun(on)
	self.firing = on
end

-- things on the field with the name JetTarget: the next one gets the missile
function Weapons:target()
	local list = {}
	for _, d in ipairs(workspace:GetDescendants()) do
		if d.Name == "JetTarget" and d:IsA("Model") and not d:GetAttribute("Gone") then
			table.insert(list, d)
		end
	end
	if #list == 0 then
		return nil
	end
	self.nextTarget = self.nextTarget % #list + 1
	return list[self.nextTarget]
end

-- the next missile that is still there
function Weapons:ready()
	for _, name in ipairs(Weapons.Order) do
		if self.parts[name] and not self.away[name] then
			return name
		end
	end
	return nil
end

function Weapons:missile(name)
	local original = self.parts[name]
	if not original or self.away[name] then
		return
	end
	self.away[name] = true
	local m = original:Clone()
	m.Name = "Missile"
	m.Parent = self.box
	original.LocalTransparencyModifier = 1
	local tail = Instance.new("Attachment")
	tail.CFrame = m.CFrame:ToObjectSpace(self.eye.Rotation + m.Position - self.eye.LookVector * 7.5) * CFrame.Angles(0, math.pi, 0)
	tail.Parent = m
	local fire = emitter(tail, self.pictures.RocketFire, "Grid4x4", {
		Size = numbers(0, 9, 1, 7),
		Transparency = numbers(0, 0, 0.8, 0.1, 1, 1),
		Lifetime = NumberRange.new(0.06, 0.09),
		Rate = 45,
		Speed = NumberRange.new(2, 4),
		LightEmission = 0.9,
		LightInfluence = 0,
		LockedToPart = true,
	})
	local trail = emitter(tail, self.pictures.Smoke, "Grid8x8", {
		Size = numbers(0, 2.5, 0.2, 7, 1, 13),
		Transparency = numbers(0, 0.15, 0.5, 0.45, 1, 1),
		Lifetime = NumberRange.new(3, 4),
		Rate = 110,
		Speed = NumberRange.new(10, 18),
		SpreadAngle = Vector2.new(4, 4),
		Drag = 3,
		Rotation = NumberRange.new(0, 360),
	})
	local lamp = Instance.new("PointLight")
	lamp.Color = Color3.fromRGB(255, 190, 120)
	lamp.Range = 40
	lamp.Brightness = 0
	lamp.Parent = tail
	local goal = self:target()
	local place = goal and goal:GetPivot().Position or (self.eye * CFrame.new(0, -14, -700)).Position
	local drop = string.sub(name, 1, 6) == "AIM120" and 0.28 or 0
	table.insert(self.flying, {
		part = m, turn = self.eye.Rotation:Inverse() * m.CFrame.Rotation, way = self.eye.LookVector, speed = 0, time = -drop, goal = place, target = goal,
		fire = fire, trail = trail, lamp = lamp, life = 9, missile = true,
	})
	task.delay(Settings.MissileBack, function() -- the ground crew hangs up a new one
		original.LocalTransparencyModifier = 0
		self.away[name] = nil
	end)
end

-- plays one of the picture sheets (8 x 8 small pictures) once, as big as you like. Particles may be limited to 10 studs
function Weapons:film(spot, texture, small, big, life, ahead)
	if not texture then
		local cloud = emitter(spot, nil, nil, {
			Size = numbers(0, 6, 1, 10),
			Transparency = numbers(0, 0.1, 1, 1),
			Lifetime = NumberRange.new(life * 0.6, life),
			Speed = NumberRange.new(6, 20),
			SpreadAngle = Vector2.new(180, 180),
		})
		cloud:Emit(25)
		return
	end
	local gui = Instance.new("BillboardGui")
	gui.Name = "Film"
	gui.Adornee = spot
	gui.Size = UDim2.fromScale(small, small)
	gui.StudsOffset = Vector3.new(0, 0, ahead)
	gui.LightInfluence = 0
	gui.ResetOnSpawn = false
	local image = Instance.new("ImageLabel")
	image.BackgroundTransparency = 1
	image.Size = UDim2.fromScale(1, 1)
	image.Image = texture
	image.ImageRectSize = Vector2.new(128, 128)
	image.Parent = gui
	gui.Parent = spot
	table.insert(self.flying, { film = gui, image = image, small = small, big = big, long = life, time = 0 })
end

function Weapons:explode(at, target)
	local spot = invisible("Blast", self.box)
	spot.CFrame = CFrame.new(at + Vector3.new(0, 16, 0))
	self:film(spot, self.pictures.GroundBlast, 44, 70, 3.3, 0)
	self:film(spot, self.pictures.Explosion, 26, 50, 2.2, 5)
	local sparks = emitter(spot, nil, nil, {
		Texture = "rbxasset://textures/particles/sparkles_main.dds",
		Color = ColorSequence.new(Color3.fromRGB(255, 190, 90), Color3.fromRGB(255, 110, 40)),
		Size = numbers(0, 1.3, 1, 0),
		Lifetime = NumberRange.new(0.8, 1.8),
		Speed = NumberRange.new(50, 130),
		SpreadAngle = Vector2.new(180, 180),
		Acceleration = Vector3.new(0, -70, 0),
		LightEmission = 1,
		LightInfluence = 0,
	})
	sparks:Emit(50)
	local lamp = Instance.new("PointLight")
	lamp.Color = Color3.fromRGB(255, 180, 100)
	lamp.Range = 60
	lamp.Brightness = 14
	lamp.Parent = spot
	table.insert(self.flying, { lampOnly = lamp, time = 0 })
	local far = (at - self.eye.Position).Magnitude
	task.delay(math.min(far / 1600, 1), function() -- first you see it, then you hear it
		sound(spot, Settings.Sounds.Explosion, 2, 0.85, 4000):Play()
		self.shake = math.min(1.6, self.shake + 1.4 * math.clamp(1 - far / 1500, 0.1, 1))
	end)
	Debris:AddItem(spot, 7)
	if target and not target:GetAttribute("Gone") then
		target:SetAttribute("Gone", true)
		for _, p in ipairs(target:GetDescendants()) do
			if p:IsA("BasePart") then
				p.LocalTransparencyModifier = 1
			end
		end
		task.delay(Settings.TargetBack, function()
			target:SetAttribute("Gone", nil)
			for _, p in ipairs(target:GetDescendants()) do
				if p:IsA("BasePart") then
					p.LocalTransparencyModifier = 0
				end
			end
		end)
	end
end

function Weapons:fly(f, dt)
	if f.lampOnly then
		f.time = f.time + dt
		f.lampOnly.Brightness = 14 * math.max(0, 1 - f.time / 0.9) ^ 2
		return f.time < 0.9
	end
	if f.film then
		f.time = f.time + dt
		local t = f.time / f.long
		if t >= 1 then
			f.film:Destroy()
			return false
		end
		local n = math.floor(t * 64)
		f.image.ImageRectOffset = Vector2.new(n % 8 * 128, math.floor(n / 8) * 128)
		f.image.ImageTransparency = math.max(0, t - 0.7) / 0.3
		local size = f.small + (f.big - f.small) * (1 - (1 - t) ^ 2)
		f.film.Size = UDim2.fromScale(size, size)
		return true
	end
	if not f.missile then
		local step = math.min(f.speed * dt, f.left)
		f.left = f.left - step
		f.part.CFrame = f.part.CFrame + f.way * step
		if f.left <= 0 then
			f.part:Destroy()
			return false
		end
		return true
	end
	f.time = f.time + dt
	f.life = f.life - dt
	local at = f.part.Position
	if f.time < 0 then -- it falls free first, then the motor starts
		f.part.CFrame = f.part.CFrame + Vector3.new(0, -9 * dt, 0)
		return true
	end
	if not f.fire.Enabled then
		f.fire.Enabled, f.trail.Enabled, f.lamp.Brightness = true, true, 9
		sound(f.part, Settings.Sounds.Missile, 2, 0.8, 3000):Play()
	end
	f.speed = math.min(520, f.speed + 420 * dt)
	local to = f.goal - at
	local left = to.Magnitude
	if f.time > 0.35 and left > 1 then
		local pull = 1 - math.exp(-dt * (1.2 + 2.5 * math.clamp(1 - left / 700, 0, 1)))
		f.way = (f.way + (to.Unit - f.way) * pull).Unit
	end
	local step = f.speed * dt
	local hit = ground(at, f.way, step + 6, { self.box })
	if left < step + 4 or hit or f.life < 0 then
		self:explode(hit and hit.Position or left < step + 4 and f.goal or at, f.target)
		f.fire.Enabled, f.trail.Enabled, f.lamp.Brightness = false, false, 0
		f.part.Transparency = 1
		Debris:AddItem(f.part, 4.5) -- the trail stays in the air until it has faded
		return false
	end
	f.part.CFrame = CFrame.lookAt(at, at + f.way) * f.turn + f.way * step
	return true
end

-- every frame. Gives back how much the camera shakes (0 to 1.6)
function Weapons:update(dt)
	local function go(a, b, speed)
		return a + math.clamp(b - a, -speed * dt, speed * dt)
	end
	self.open = go(self.open, (self.firing or self.spin > 8) and 1 or 0, 6)
	self.spin = go(self.spin, self.firing and 42 or 0, self.firing and 150 or 45)
	self.turn = (self.turn + self.spin * dt) % (2 * math.pi)
	local hatch, barrels = self.parts.Gun_Hatch, self.parts.Gun_Barrels
	if hatch then
		local a, b = Gun.Hinge[1], Gun.Hinge[2]
		local hinge = CFrame.lookAt(a, b)
		local smooth = self.open * self.open * (3 - 2 * self.open)
		hatch.CFrame = self.eye * hinge * CFrame.Angles(0, 0, math.rad(Settings.HatchAngle) * smooth) * hinge:Inverse() * self.home.Gun_Hatch
	end
	if barrels then
		local axis = CFrame.new(Gun.Axis)
		barrels.CFrame = self.eye * axis * CFrame.Angles(0, 0, self.turn) * axis:Inverse() * self.home.Gun_Barrels
	end
	self.lamp.Brightness = self.lamp.Brightness * math.exp(-40 * dt)
	self.wait = math.max(0, self.wait - dt)
	-- one long roar as long as rounds come out, gone at once when you let go
	local roar = self.firing and self.open >= 1
	if roar and not self.roaring then
		self.voice:Play()
	end
	self.roaring = roar
	if roar or self.loud > 0 then
		self.loud = go(self.loud, roar and 1 or 0, roar and 30 or 9)
		self.voice.Volume = 1.1 * self.loud
		if self.loud <= 0 then
			self.voice:Stop()
		end
	end
	if self.firing and self.open >= 1 and self.wait <= 0 then
		self.wait = 1 / Settings.GunRate
		self:shot()
	end
	for i = #self.flying, 1, -1 do
		if not self:fly(self.flying[i], dt) then
			table.remove(self.flying, i)
		end
	end
	self.shake = self.shake * math.exp(-5 * dt)
	return self.shake
end

return Weapons
