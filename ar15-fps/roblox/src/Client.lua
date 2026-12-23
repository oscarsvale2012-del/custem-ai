-- First-person guns. Runs on the player's own computer (RunContext = Client).
-- Needs this folder in ReplicatedStorage and the imported 3D models (FPS_Models.glb) anywhere in the game.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Lighting = game:GetService("Lighting")
local Debris = game:GetService("Debris")
local ContentProvider = game:GetService("ContentProvider")

local folder = script.Parent
local Settings = require(folder:WaitForChild("Settings"))
local Sampler = require(folder:WaitForChild("Sampler"))
local Art = require(folder:WaitForChild("Art"))
local Sounds = require(folder:WaitForChild("Sounds"))
local Look = require(folder:WaitForChild("Look"))
local Cursor = require(folder:WaitForChild("Cursor"))
local World = require(folder:WaitForChild("World"))
local Ballistics = require(folder:WaitForChild("Ballistics"))
local Fire = folder:WaitForChild("Fire") -- tells the server about every round
local Shot = folder:WaitForChild("Shot") -- BindableEvent for your own code: fires (origin, direction, gun name) for every round
Art.index()
Look.light()
Look.bodycam()
Cursor.make()
Look.keys()
Look.windows()
Look.beams()
local dust = Look.dust()
World.start()

local player = Players.LocalPlayer
player.CameraMode = Enum.CameraMode.LockFirstPerson

------------------------------------------------------------------ the guns
local function toCFrame(v)
	return CFrame.new(v[1], v[2], v[3], v[4], v[5], v[6], v[7])
end

-- Rig and animations are made in big numbers (one stud = 104 mm). On its way into the world everything is shrunk towards the eye:
-- the picture stays exactly the same, but the gun is as long as a real one, so it stands in the right light and does not reach into walls
local SCALE = Settings.GunScale
local function shrink(cf)
	return cf.Rotation + cf.Position * SCALE
end

local function setup(part, model)
	part.Anchored = true
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = false
	part.CastShadow = false
	part.Massless = true
	part.Parent = model
end

local buildDot -- see below

------------------------------------------------------------------ fire, sparks and smoke. The numbers come from the Blender scene (Rig.Effect)
local pictures = { flash_front = Art.picture("flash_front"), flash_side = Art.picture("flash_side"), smoke = Art.picture("smoke") }
local function vector(t)
	return Vector3.new(t[1], t[2], t[3])
end

local function sequence(...)
	local points, keys = { ... }, {}
	for i = 1, #points, 2 do
		table.insert(keys, NumberSequenceKeypoint.new(points[i], points[i + 1]))
	end
	return NumberSequence.new(keys)
end

-- a flat picture in the air that shows one of the 16 flames of a sheet
local function buildCard(gun, picture)
	local part = Instance.new("Part")
	part.Name = "Flame"
	part.Transparency = 1
	setup(part, gun.model)
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Back
	gui.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
	gui.CanvasSize = Vector2.new(256, 256)
	gui.LightInfluence = 0
	gui.ResetOnSpawn = false
	gui.Enabled = false
	gui.Adornee = part
	gui.Parent = part
	local image = Instance.new("ImageLabel")
	image.BackgroundTransparency = 1
	image.Size = UDim2.fromScale(1, 1)
	image.Image = picture
	image.ImageRectSize = Vector2.new(256, 256)
	image.Parent = gui
	return { part = part, gui = gui, image = image }
end

local function buildEffects(gun, muzzle, numbers, at)
	local tip = vector(at) * SCALE
	local E = { jets = {} } -- the same numbers in world size
	for k, v in pairs(numbers) do
		if k ~= "jets" then
			E[k] = k == "front" and v * SCALE or v
		end
	end
	for i, jet in ipairs(numbers.jets) do
		E.jets[i] = { at = vector(jet.at) * SCALE, way = vector(jet.way), size = jet.size * SCALE }
	end
	local fx = { E = E, tip = tip, time = math.huge, strength = 0, cards = {}, sparks = {}, wisps = 0, wait = 0 }
	local light = Instance.new("PointLight")
	light.Color = Color3.fromRGB(255, 203, 146) -- burning gas, about as warm as a light bulb
	light.Range = 14 + 4 * E.light
	light.Brightness = 0
	light.Shadows = true -- it lights up the room you are in, not the one behind the wall
	light.Parent = muzzle
	fx.light = light
	local function emitter(at, way, props)
		local spot = Instance.new("Attachment")
		spot.CFrame = CFrame.lookAt(at, at + way)
		spot.Parent = muzzle
		local e = Instance.new("ParticleEmitter")
		for k, v in pairs(props) do
			e[k] = v
		end
		e.Enabled = false
		e.EmissionDirection = Enum.NormalId.Front
		e.Parent = spot
		return e
	end
	local ahead = Vector3.new(0, 0, -1)

	-- fire
	if pictures.flash_front ~= "" and pictures.flash_side ~= "" then
		table.insert(fx.cards, buildCard(gun, pictures.flash_front))
		for _, jet in ipairs(E.jets) do
			local c = buildCard(gun, pictures.flash_side)
			c.jet = jet
			table.insert(fx.cards, c)
		end
	else
		fx.fire = {}
		for _, jet in ipairs(E.jets) do
			table.insert(fx.fire, emitter(jet.at, jet.way, {
				Texture = "rbxasset://textures/particles/fire_main.dds",
				Color = ColorSequence.new(Color3.fromRGB(255, 206, 120), Color3.fromRGB(255, 120, 40)),
				LightEmission = 1,
				LightInfluence = 0,
				Brightness = 4,
				LockedToPart = true,
				Lifetime = NumberRange.new(0.035, 0.065),
				Speed = NumberRange.new(jet.size * 3, jet.size * 9),
				SpreadAngle = Vector2.new(9, 9),
				Rotation = NumberRange.new(0, 360),
				Size = sequence(0, jet.size * 0.34, 0.4, jet.size * 0.5, 1, jet.size * 0.2),
				Transparency = sequence(0, 0.05, 0.5, 0.35, 1, 1),
			}))
		end
	end

	-- glowing powder
	for _, jet in ipairs(E.jets) do
		table.insert(fx.sparks, emitter(jet.at, jet.way, {
			Texture = "rbxasset://textures/particles/sparkles_main.dds",
			Color = ColorSequence.new(Color3.fromRGB(255, 226, 160), Color3.fromRGB(255, 120, 40)),
			LightEmission = 1,
			LightInfluence = 0,
			Brightness = 6,
			Orientation = Enum.ParticleOrientation.VelocityParallel,
			Squash = sequence(0, -2, 1, -1),
			Lifetime = NumberRange.new(0.07, 0.21),
			Speed = NumberRange.new(34 * SCALE, 105 * SCALE),
			Drag = 6,
			Acceleration = Vector3.new(0, -94 * SCALE, 0),
			SpreadAngle = Vector2.new(17, 17),
			Size = sequence(0, 0.09 * SCALE, 1, 0.03 * SCALE),
			Transparency = sequence(0, 0, 0.6, 0.2, 1, 1),
		}))
	end

	-- smoke: every puff plays the 64 pictures of the sheet once and thins out
	local function smoke(at, way, small, big, life, speed, spread, drag, rise, cover)
		local props = {
			Texture = "rbxasset://textures/particles/smoke_main.dds",
			Color = ColorSequence.new(Color3.fromRGB(205, 206, 208)),
			LightEmission = 0,
			LightInfluence = 1,
			Lifetime = NumberRange.new(life[1], life[2]),
			Speed = NumberRange.new(speed[1] * SCALE, speed[2] * SCALE),
			Drag = drag,
			Acceleration = Vector3.new(0, rise * SCALE, 0),
			SpreadAngle = Vector2.new(spread, spread),
			Rotation = NumberRange.new(0, 360),
			RotSpeed = NumberRange.new(-16, 16),
			Size = sequence(0, small, 0.3, small + (big - small) * 0.62, 1, big),
			Transparency = sequence(0, 1 - 0.28 * cover, 0.15, 1 - 0.32 * cover, 1, 1),
		}
		if pictures.smoke ~= "" then
			props.Texture = pictures.smoke
			props.FlipbookLayout = Enum.ParticleFlipbookLayout.Grid8x8
			props.FlipbookMode = Enum.ParticleFlipbookMode.OneShot
			props.Transparency = sequence(0, 1 - cover, 0.6, 1 - cover, 1, 1)
		end
		return emitter(at, way, props)
	end
	fx.cloud = smoke(ahead * 0.4 * SCALE, ahead, E.front * 0.35, E.front * 1.3, { 0.43, 0.97 }, { 5, 33 }, 24, 3.2, 1, E.cover)
	fx.wisp = smoke(Vector3.new(0, 0, 0), Vector3.new(0, 0.8, -0.6), 0.17 * SCALE, 1.1 * SCALE, { 0.57, 1 }, { 1.2, 2.2 }, 8, 1.6, 2, E.cover * 0.75)
	fx.port = smoke(vector(gun.rig.Port) * SCALE - tip, Vector3.new(0.8, 0.55, 0.1), 0.21 * SCALE, 1.25 * SCALE, { 0.33, 0.67 }, { 6, 14 }, 18, 3.2, 1, E.cover * 0.8)
	return fx
end

-- called for every round
local function fireEffects(fx)
	local E = fx.E
	fx.time, fx.strength = 0, 0.82 + 0.36 * math.random()
	fx.wisps, fx.wait = math.min(E.wisps, fx.wisps + E.wisps * 0.4), 0.12
	for _, c in ipairs(fx.cards) do
		c.tile, c.roll = math.random(0, 15), 2 * math.pi * math.random()
		c.size = (c.jet and c.jet.size * (0.85 + 0.3 * math.random()) or E.front) * fx.strength
	end
	for _, e in ipairs(fx.fire or {}) do
		e:Emit(5)
	end
	for _ = 1, math.random(E.sparks[1], E.sparks[2]) do
		fx.sparks[math.random(1, #fx.sparks)]:Emit(1)
	end
	fx.cloud:Emit(E.smoke)
	fx.port:Emit(E.portSmoke)
end

-- called every frame. Returns how bright the flash is right now (0..1)
local function updateEffects(gun, gunCFrame, eye, dt)
	local fx = gun.fx
	local E = fx.E
	local hot = fx.time < 0.030
	local seen = fx.time < 0.063 -- white-hot for two frames, then two frames of dying orange gas
	for _, c in ipairs(fx.cards) do
		c.gui.Enabled = seen
		if seen then
			local size = c.size * (hot and 1 or 1.1)
			local tip = gunCFrame * fx.tip
			local cf
			if c.jet then -- lies along the jet and turns its flat side to the eye
				local up = gunCFrame * c.jet.way - gunCFrame.Position
				local from = tip + (gunCFrame * c.jet.at - gunCFrame.Position)
				local back = eye - from
				back = back - up * back:Dot(up)
				back = back.Magnitude > 0.001 and back.Unit or gunCFrame.RightVector
				cf = CFrame.fromMatrix(from + up * (size * 0.445), up:Cross(back), up, back)
			else
				local back = (eye - tip).Unit
				local right = gunCFrame.RightVector
				right = (right - back * right:Dot(back)).Unit
				cf = CFrame.fromMatrix(tip + gunCFrame.LookVector * (E.front * 0.1), right, back:Cross(right), back) * CFrame.Angles(0, 0, c.roll)
			end
			c.part.Size = Vector3.new(size, size, 0.002)
			c.part.CFrame = cf
			local tile = hot and c.tile or (c.tile + 5) % 16
			c.image.ImageRectOffset = Vector2.new(tile % 4 * 256, math.floor(tile / 4) * 256)
			c.image.ImageColor3 = hot and Color3.fromRGB(255, 255, 255) or Color3.fromRGB(255, 220, 170)
			c.image.ImageTransparency = hot and 0 or 0.45
			c.gui.Brightness = hot and 6 or 1.6
		end
	end
	local level = fx.strength * math.exp(-46 * fx.time)
	level = level > 0.01 and level or 0
	fx.light.Brightness = level * gun.config.Flash * (E.light / 4.2) ^ 1.8 -- the suppressor keeps most of it to itself
	fx.time = fx.time + dt
	-- the barrel keeps smoking for a moment when the shooting stops
	fx.wait = fx.wait - dt
	while fx.wisps >= 1 and fx.wait <= 0 do
		fx.wisp:Emit(1)
		fx.wisps, fx.wait = fx.wisps - 1, fx.wait + 0.083
	end
	return level
end

local function build(name, config)
	local data = folder:WaitForChild("Weapons"):WaitForChild(name)
	local gun = { name = name, config = config, rig = require(data:WaitForChild("Rig")), ammo = config.MagazineSize, clips = {}, parts = {}, offsets = {}, bones = {}, sounds = {}, fades = {}, sounding = {}, can = {}, covered = false }
	local complete = false
	for partName, info in pairs(gun.rig.Parts) do
		complete = complete or (info.bone == "Gun" and Art.parts[partName] ~= nil)
	end
	if not complete then
		warn("Guns: the 3D model of the " .. name .. " is not imported yet. In Studio: File > Import 3D > FPS_Models.glb. " .. name .. " is switched off until then")
		return nil
	end
	for _, m in ipairs(data:WaitForChild("Clips"):GetChildren()) do
		gun.clips[m.Name] = Sampler.load(require(m))
	end
	gun.recoil = Sampler.recoil(gun.clips.Fire)
	gun.aimRecoil = Sampler.recoil(gun.clips.AimFire)
	gun.grip = vector(gun.rig.Grip) -- the right hand: everything turns around it
	gun.open = Sampler.sample(gun.clips.ReloadEmpty, 0) -- where the slide or bolt stays after the last round

	local model = Instance.new("Model")
	model.Name = "Viewmodel"
	gun.model = model
	local turn = Art.turn(name, gun.rig.Parts)
	if Settings.Flip then
		turn = CFrame.Angles(0, math.pi, 0) * turn
	end
	for partName, info in pairs(gun.rig.Parts) do
		local arm = partName == "Left Arm" or partName == "Right Arm"
		local part, offset = nil, nil
		if not (arm and Settings.UseMyArms) then
			part, offset = Art.piece(partName, info, turn)
		end
		if part then
			setup(part, model)
			part.Name = partName
			part.Size = part.Size * SCALE
			table.insert(gun.parts, part)
			table.insert(gun.offsets, offset)
			table.insert(gun.bones, info.bone)
			if string.find(partName, "SightGlass", 1, true) then
				part.Material = Enum.Material.SmoothPlastic -- not Glass: Roblox hides bullet holes and smoke behind that material
				part.Color = Settings.GlassColor
				part.Transparency = Settings.GlassTransparency
				part.Reflectance = 0.03
			elseif info.bone == "Suppressor" then
				table.insert(gun.can, part)
			end
		elseif not arm then
			warn("Guns: part '" .. partName .. "' is missing from the imported model")
		end
	end

	-- an invisible point at the muzzle that carries the flash, the smoke and the sounds; the rifle has a second one for the bare barrel
	local function muzzle(label, m, E)
		local part = Instance.new("Part")
		part.Name = label
		part.Transparency = 1
		setup(part, model)
		part.Size = Vector3.new(0.05, 0.05, 0.05)
		table.insert(gun.parts, part)
		table.insert(gun.offsets, CFrame.new(m[1], m[2], m[3]))
		table.insert(gun.bones, "Gun")
		return part, Settings.MuzzleEffects and buildEffects(gun, part, E, m) or nil
	end
	local tip, fx = muzzle("Muzzle", gun.rig.Muzzle, gun.rig.Effect)
	gun.fxs = { fx }
	if gun.rig.BareMuzzle then
		local _, bare = muzzle("MuzzleBare", gun.rig.BareMuzzle, gun.rig.BareEffect)
		gun.fxs = { fx, bare }
		gun.covered = config.StartSuppressed
	end
	gun.fx = gun.fxs[gun.covered and 1 or #gun.fxs]
	for _, part in ipairs(gun.can) do
		part.Transparency = gun.covered and 0 or 1
	end

	-- sounds. Shots get several voices, so that the tail of one is not cut off by the next
	local function voice(id, volume, speed)
		local s = Instance.new("Sound")
		s.SoundId = id
		s.Volume = volume
		s.PlaybackSpeed = speed or 1
		s.RollOffMinDistance = 12
		s.SoundGroup = Sounds.group
		s.Parent = tip
		return s
	end
	for event, what in pairs(Settings.Handling[name] or {}) do -- every movement has its own sound
		local id = Sounds.id(what[1])
		if id then
			gun.sounds[event] = voice(id, what[2], what[3])
			gun.fades[event] = what[4]
		end
	end
	for _, event in ipairs({ "AimIn", "AimOut" }) do
		local id = Sounds.id(event)
		if id then
			gun.sounds[event] = voice(id, 0.5)
		end
	end
	for _, kind in ipairs({ "Shot", "ShotSuppressed" }) do
		local id = Sounds.id(kind == "Shot" and config.ShotSound or kind)
		if id and (kind == "Shot" or gun.rig.BareMuzzle) then
			local list = {}
			for i = 1, 5 do
				local s = voice(id, kind == "Shot" and config.ShotVolume or config.SuppressedVolume)
				local eq = Instance.new("EqualizerSoundEffect")
				if kind == "Shot" then -- a hard crack with a push in the chest
					eq.LowGain, eq.MidGain, eq.HighGain = 4, 0, 2
				else -- the suppressor eats the crack and leaves a dull thump
					eq.LowGain, eq.MidGain, eq.HighGain = 0, -7, -20
				end
				eq.Parent = s
				list[i] = s
			end
			gun.sounds[kind] = list
		end
	end
	if gun.rig.Lens then
		buildDot(gun)
	end
	return gun
end

-- your own R6 arms: the block hangs down from the shoulder, so its bottom is the hand
local function useCharacterArms(gun, character)
	local humanoid = Instance.new("Humanoid")
	humanoid.EvaluateStateMachine = false
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	humanoid.Parent = gun.model
	local shirt = character:FindFirstChildOfClass("Shirt")
	if shirt then
		shirt:Clone().Parent = gun.model
	end
	for _, name in ipairs({ "Left Arm", "Right Arm" }) do
		local theirs = character:FindFirstChild(name)
		local part = Instance.new("Part")
		part.Name = name
		part.Size = Vector3.new(1, 2, 1) * SCALE
		part.Color = theirs and theirs.Color or Color3.fromRGB(234, 184, 146)
		part.TopSurface = Enum.SurfaceType.Smooth
		part.BottomSurface = Enum.SurfaceType.Smooth
		setup(part, gun.model)
		table.insert(gun.parts, part)
		table.insert(gun.offsets, CFrame.new(0, 0, -1) * CFrame.Angles(math.pi / 2, 0, 0))
		table.insert(gun.bones, name)
	end
end

------------------------------------------------------------------ red dot: drawn where the aiming line crosses the glass, like a real reflex sight
function buildDot(gun)
	local size = gun.rig.Lens
	local lens = Instance.new("Part")
	lens.Name = "Dot"
	lens.Transparency = 1
	setup(lens, gun.model)
	local wide, high = size.width * SCALE, size.height * SCALE
	gun.window = { wide, high }
	lens.Size = Vector3.new(wide, high, 0.002)
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Back
	gui.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
	gui.CanvasSize = Vector2.new(size.width * 1500, size.height * 1500)
	gui.LightInfluence = 0
	gui.Brightness = 4
	gui.ClipsDescendants = true
	gui.ResetOnSpawn = false
	gui.ZOffset = 1 -- in front of the dark glass
	gui.Adornee = lens
	gui.Parent = lens
	-- the glass: clear, a little dark, darker towards the rounded edge, a faint reflection
	local tint = Art.picture("lens")
	if tint ~= "" and Settings.GlassDark > 0 then
		local coat = Instance.new("SurfaceGui")
		coat.Name = "Coat"
		coat.Face = Enum.NormalId.Back
		coat.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
		coat.CanvasSize = gui.CanvasSize
		coat.LightInfluence = 0.75
		coat.Brightness = 1
		coat.ResetOnSpawn = false
		coat.Adornee = lens
		coat.Parent = lens
		local image = Instance.new("ImageLabel")
		image.BackgroundTransparency = 1
		image.Size = UDim2.fromScale(1, 1)
		image.Image = tint
		image.ImageTransparency = 1 - math.min(1, Settings.GlassDark)
		image.Parent = coat
	end
	local dot = Instance.new("Frame")
	dot.AnchorPoint = Vector2.new(0.5, 0.5)
	dot.BackgroundTransparency = 1
	dot.Size = UDim2.fromOffset(0, 0)
	dot.Parent = gui
	local glow = Art.picture("dot")
	if glow ~= "" and Settings.DotGlow > 0 then
		local image = Instance.new("ImageLabel")
		image.AnchorPoint = Vector2.new(0.5, 0.5)
		image.Position = UDim2.fromScale(0.5, 0.5)
		image.BackgroundTransparency = 1
		image.Size = UDim2.fromOffset(Settings.DotSize * 1500 * 6, Settings.DotSize * 1500 * 6)
		image.Image = glow
		image.ImageColor3 = Settings.DotColor
		image.ImageTransparency = 1 - Settings.DotGlow
		image.Parent = dot
	end
	for _, ring in ipairs({ { 4.2, 0.95 }, { 2.8, 0.9 }, { 1.8, 0.72 }, { 1, 0 } }) do
		local f = Instance.new("Frame")
		f.AnchorPoint = Vector2.new(0.5, 0.5)
		f.Position = UDim2.fromScale(0.5, 0.5)
		local px = Settings.DotSize * 1500 * ring[1]
		f.Size = UDim2.fromOffset(px, px)
		f.BackgroundColor3 = Settings.DotColor
		f.BackgroundTransparency = ring[2]
		f.BorderSizePixel = 0
		local round = Instance.new("UICorner")
		round.CornerRadius = UDim.new(0.5, 0)
		round.Parent = f
		f.Parent = dot
	end
	gun.lens, gun.dot = lens, dot
	gun.lensOffset = CFrame.new(vector(size.center) * SCALE)
end

local function updateDot(gun, gunCFrame, eye)
	local cf, dot, wide, high = gunCFrame * gun.lensOffset, gun.dot, gun.window[1], gun.window[2]
	gun.lens.CFrame = cf
	local look = gunCFrame.LookVector
	local depth = (cf.Position - eye):Dot(look)
	if depth <= 0 then
		dot.Visible = false
		return
	end
	local p = cf:PointToObjectSpace(eye + look * depth)
	local x, y = p.X / wide, p.Y / high
	-- the window has round corners; the dot disappears behind them
	local cx, cy = math.max(0, math.abs(p.X) - wide / 2 + high * 0.16), math.max(0, math.abs(p.Y) - high / 2 + high * 0.16)
	dot.Visible = cx * cx + cy * cy < (high * 0.16) ^ 2
	dot.Position = UDim2.fromScale(0.5 + x, 0.5 - y)
end

------------------------------------------------------------------ screen effects
local function effect(class, props)
	local e = Instance.new(class)
	for k, v in pairs(props) do
		e[k] = v
	end
	e.Parent = Lighting
	return e
end
local depthOfField = effect("DepthOfFieldEffect", { Name = "Guns_AimBlur", FarIntensity = 0, NearIntensity = 0, FocusDistance = 40, InFocusRadius = 40 - 8 * SCALE })
local dazzle = effect("ColorCorrectionEffect", { Name = "Guns_Dazzle", Brightness = 0, TintColor = Color3.fromRGB(255, 244, 228), Enabled = false })
local turnBlur = effect("BlurEffect", { Name = "Guns_TurnBlur", Size = 0 })

------------------------------------------------------------------ state
local guns = {}
for name, config in pairs(Settings.Weapons) do
	guns[name] = build(name, config)
end

local gun -- the one in your hands, nil = none
local nextGun, switching, drop = nil, false, 0
local sprintHeld, walkHeld, aimHeld, fireHeld = false, false, false, false
local aiming = false
local action, actionTime, pose = nil, 0, nil
local poseBefore, poseGap -- the pose one frame earlier, and how long ago that was
local carried, calm, fresh = nil, 24, false -- what is left of the last movement, how fast it dies away, and: a new one begins in this frame
local shots = {} -- rounds whose recoil is still running
local climb = { 0, 0, 0, 0, 0, 0 }
local burst, drift, lastShot = 0, 0, -10 -- rounds in this burst, and to which side it wanders
local zoom, jolt = 0, { 0, 0 } -- the picture jumps back and tips a little with every shot
local afterKick -- where the camera pointed before the mouse moved it
local clock, loopTime, readyAt = 0, 0, 0
local running, listen = 0, 1
local weights = { Idle = 1, Walk = 0, Run = 0, Sprint = 0 }
local aim, aimSpring = 0, { 0, 0 }
local stride, bobbing, tired = 0, 0, 0 -- where we are between two steps (1 = left and right), how much the steps shake busy hands, out of breath
local wall = { 0, 0 } -- how far the gun is pulled in because of a wall
local STEPS = { Walk = 0.92, Run = 1.36, Sprint = 1.62 } -- strides per second in the animations; every one of them holds four strides
local lastShake = CFrame.new()
local lastLook
local swayX, swayY, lean = { 0, 0 }, { 0, 0 }, { 0, 0 }
local function springs()
	return { { 0, 0 }, { 0, 0 }, { 0, 0 } }
end
local follow, push, loose, elbow = springs(), springs(), springs(), springs() -- right, up, ahead: see "weight" below
local dip, falling = { 0, 0 }, 0
local eye, aimLine, port, barrel = Vector3.new(), Vector3.new(0, 0, -1), CFrame.new(), Vector3.new() -- the eye, where the sights point, where the cases come out, the end of the barrel

local CALM = { Equip = 40, AimIn = 17, AimOut = 15, Reload = 24, ReloadEmpty = 24, SuppressorOff = 24, SuppressorOn = 24 } -- see `carried`
local HANDS_FULL = { Reload = true, ReloadEmpty = true, SuppressorOff = true, SuppressorOn = true }
local START_SOUND = { Equip = "pull_out", AimIn = "AimIn", AimOut = "AimOut" }

-- plays a sound and remembers when it has to fade out
local function hear(name)
	local sound = gun.sounds[name]
	if sound then
		sound.Volume = (Settings.Handling[gun.name][name] or { 0, 0.5 })[2]
		sound:Play()
		if gun.fades[name] then
			gun.sounding[name] = { sound = sound, time = 0, long = gun.fades[name], volume = sound.Volume }
		end
	end
end

local function fade(dt)
	for name, s in pairs(gun.sounding) do
		s.time = s.time + dt
		if s.time > s.long then
			local left = 1 - (s.time - s.long) / 0.12
			s.sound.Volume = s.volume * math.max(0, left)
			if left <= 0 then
				s.sound:Stop()
				gun.sounding[name] = nil
			end
		end
	end
end

local function play(name)
	action, actionTime = name, 0
	fresh, calm = true, CALM[name]
	if pose and (name == "AimIn" or name == "AimOut") then -- the hands are already on their way: go on from where they are
		actionTime = Sampler.nearest(gun.clips[name], pose, 0.32)
	end
	if START_SOUND[name] then
		hear(START_SOUND[name])
	end
end

-- suppressor on or off: the part, the muzzle, the flash and the sound all change together
local function cover(on)
	gun.covered = on
	for _, part in ipairs(gun.can) do
		part.Transparency = on and 0 or 1
	end
	local fx = gun.fxs[on and 1 or 2]
	if fx and fx ~= gun.fx then
		for _, c in ipairs(gun.fx.cards) do
			c.gui.Enabled = false
		end
		gun.fx.light.Brightness, gun.fx.time, gun.fx.wisps = 0, math.huge, 0
		gun.fx = fx
	end
end

local function busy()
	if action == "Equip" then -- as soon as the hands are on the gun you can shoot, the rest is settling in
		return switching or actionTime < (gun.clips.Equip.events.shoulder or math.huge)
	end
	return switching or HANDS_FULL[action] == true
end

local function suppressor()
	if gun and gun.rig.BareMuzzle and not busy() then
		aiming = false
		play(gun.covered and "SuppressorOff" or "SuppressorOn")
	end
end

local function reload()
	if gun and not busy() and gun.ammo < gun.config.MagazineSize then
		aiming = false
		play(gun.ammo == 0 and "ReloadEmpty" or "Reload")
	end
end

-- lower the gun, then draw the other one
local function switchTo(name)
	if gun and gun.name == name and not switching then -- the key of the gun you hold puts it away
		name = nil
	end
	if name and not guns[name] then
		return
	end
	nextGun, switching = name and guns[name], true
	aiming = false
end

local lastDrop = 0
local function eject(velocity)
	local size = gun.rig.Case
	local case = Instance.new("Part")
	case.Name = "Case"
	case.Shape = Enum.PartType.Cylinder
	case.Size = Vector3.new(size[2], size[1], size[1]) * SCALE
	case.Color = Color3.fromRGB(196, 150, 74)
	case.Material = Enum.Material.Metal
	case.CanCollide = true -- bounces on the floor
	case.CollisionGroup = World.group -- but never off your own body, which stands right next to the port
	case.CanTouch = false
	case.CanQuery = false
	case.CastShadow = false
	case.CFrame = port * CFrame.Angles(0, math.pi / 2, 0)
	case.Parent = workspace
	case.AssemblyLinearVelocity = velocity + port * Vector3.new(11 + 4 * math.random(), 6 + 4 * math.random(), 1.5 + 3 * math.random()) - port.Position -- right, up and a little back
	case.AssemblyAngularVelocity = Vector3.new(30 * math.random(), 60 * math.random() - 30, 40)
	Debris:AddItem(case, 4)
	if clock - lastDrop > 0.09 then -- it clinks when it reaches the floor, not when it leaves the gun
		lastDrop = clock
		task.delay(0.55 + 0.1 * math.random(), function()
			if case.Parent then
				Sounds.at("CaseDrop", case.Position, 0.18)
			end
		end)
	end
end

local bullets = 0
local function shoot(cameraLook, velocity)
	local config = gun.config
	if gun.ammo <= 0 then
		reload()
		return
	end
	gun.ammo = gun.ammo - 1
	readyAt = math.max(readyAt, clock - 0.05) + 60 / config.RoundsPerMinute
	local v = config.RecoilVariation
	burst = clock - lastShot < 0.3 and burst + 1 or 0
	lastShot = clock
	local loud = not gun.covered and config.BareRecoil or 1
	table.insert(shots, {
		time = 0,
		recoil = aiming and gun.aimRecoil or gun.recoil,
		strength = config.Recoil * loud * (1 + v * (2 * math.random() - 1)),
		twist = config.Recoil * v * (2 * math.random() - 1) * 0.12,
		tilt = config.Recoil * v * (2 * math.random() - 1) * 0.25,
	})
	-- the aim: the second to fifth round of a burst climb the most, then the shoulder has got hold of it. Sideways it wanders, it does not flutter
	local hold = burst == 0 and 1 or burst < 5 and 1.15 or 0.85
	drift = math.max(-1, math.min(1, (burst == 0 and 0 or drift) + (2 * math.random() - 1) * 0.75))
	local up = config.ViewKick * loud * hold * (1 + v * (2 * math.random() - 1))
	local across = config.ViewKickSide * loud * math.min(1, 6 * v) * drift
	climb[3], climb[4] = climb[3] + up * config.ViewReturn, climb[4] + across * config.ViewReturn
	climb[5], climb[6] = climb[5] + up * (1 - config.ViewReturn), climb[6] + across * (1 - config.ViewReturn)
	zoom = math.min(2 * config.ZoomKick, zoom + config.ZoomKick * config.Recoil)
	jolt[2] = jolt[2] + (2 * math.random() - 1) * v * 260 * config.ViewKick ^ 0.5
	Cursor.shot()
	local voices = gun.sounds[gun.covered and "ShotSuppressed" or "Shot"]
	if voices then
		gun.voice = (gun.voice or 0) % #voices + 1
		local s = voices[gun.voice]
		s.PlaybackSpeed = (config.ShotSpeed or 1) * (0.97 + 0.06 * math.random()) -- no two shots sound the same
		s.Volume = gun.covered and config.SuppressedVolume or config.ShotVolume
		s:Play()
		if config.ShotFade then
			gun.sounding["shot" .. gun.voice] = { sound = s, time = 0, long = config.ShotFade, volume = s.Volume }
		end
	end
	if gun.fx then
		fireEffects(gun.fx)
	end
	for i = 1, 3 do -- the shot rattles through the magazine and the arms
		loose[i][2] = loose[i][2] + (2 * math.random() - 1) * 34
		elbow[i][2] = elbow[i][2] + (2 * math.random() - 1) * 5
	end
	if Settings.EjectCases then
		eject(velocity)
	end
	local way = aiming and wall[1] < 0.03 and aimLine or cameraLook -- while aiming, the round goes where the sights point
	Shot:Fire(eye, way, gun.name)
	Fire:FireServer(eye, way, gun.name, gun.covered)
	local hits = Ballistics.trace(eye, way, Settings.Range, { player.Character, workspace.CurrentCamera })
	if Settings.ShowBullets then -- it leaves the barrel and goes to exactly the place where the hole appears
		bullets = bullets + 1
		World.bullet(barrel, hits[1] and hits[1].position or eye + way * math.min(Settings.Range, 700), bullets % 3 == 1)
	end
	for _, hit in ipairs(hits) do
		if Ballistics.STATIC[hit.kind] then -- your own holes appear at once; glass and doors are up to the server
			World.static(hit, way)
		end
	end
end

UserInputService.InputBegan:Connect(function(input, processed)
	if processed then
		return
	end
	local kind, key = input.UserInputType, input.KeyCode
	if kind == Settings.AimKey or key == Settings.AimKey then
		aimHeld = true
	elseif kind == Settings.FireKey or key == Settings.FireKey then
		fireHeld = true
	elseif key == Settings.SprintKey then
		sprintHeld = true
	elseif key == Settings.WalkKey then
		walkHeld = true
	elseif key == Settings.ReloadKey then
		reload()
	elseif key == Settings.SuppressorKey then
		suppressor()
	else
		for name, config in pairs(Settings.Weapons) do
			if key == config.Key then
				switchTo(name)
			end
		end
	end
end)
UserInputService.InputEnded:Connect(function(input)
	local kind, key = input.UserInputType, input.KeyCode
	if kind == Settings.AimKey or key == Settings.AimKey then
		aimHeld = false
	elseif kind == Settings.FireKey or key == Settings.FireKey then
		fireHeld = false
	elseif key == Settings.SprintKey then
		sprintHeld = false
	elseif key == Settings.WalkKey then
		walkHeld = false
	end
end)

local function approach(a, b, step)
	return a + math.max(-step, math.min(step, b - a))
end

------------------------------------------------------------------ every frame
-- take our shake off again before Roblox moves the camera, otherwise it would add up; then let the recoil push the aim
RunService:BindToRenderStep("Guns_Undo", Enum.RenderPriority.Camera.Value - 1, function(dt)
	local camera = workspace.CurrentCamera
	local config = gun and gun.config
	local up, side = Sampler.climb(climb, dt, config and config.ViewRise or 20, config and config.ViewFade or 0.5)
	local cf = camera.CFrame * lastShake:Inverse()
	camera.CFrame = cf * CFrame.Angles(math.rad(up), math.rad(side), 0)
	lastShake = CFrame.new()
	afterKick = camera.CFrame
end)

RunService:BindToRenderStep("Guns_Update", Enum.RenderPriority.Camera.Value + 1, function(dt)
	local camera = workspace.CurrentCamera
	running = running + dt
	Look.update(running, camera.ViewportSize.X)
	dust.CFrame = CFrame.new(camera.CFrame.Position)
	listen = listen + dt
	World.fly(dt)
	Look.adapt(Sounds.inside, dt)
	if listen > 0.2 then
		Sounds.listen(camera.CFrame.Position, { camera, dust, player.Character }, listen)
		listen = 0
	end
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local alive = humanoid and root and humanoid.Health > 0
	local sitting = alive and humanoid.SeatPart ~= nil
	local walk = alive and not sitting and root.AssemblyLinearVelocity or Vector3.new()
	Cursor.update(dt, sitting or player.CameraMode == Enum.CameraMode.LockFirstPerson, not alive and 0 or sitting and 1 or 1 - aim, math.sqrt(walk.X * walk.X + walk.Z * walk.Z))
	if not alive then
		if gun then
			gun.model.Parent = nil
		end
		dazzle.Enabled = false
		return
	end
	if gun and Settings.UseMyArms and not gun.model:FindFirstChildOfClass("Humanoid") then
		useCharacterArms(gun, character)
	end
	if humanoid.SeatPart then -- sitting in something (the F-16 for example): the hands are busy, so the gun is put away until you get up
		if gun and gun.model.Parent then
			gun.model.Parent = nil
			if gun.fx then
				gun.fx.light.Brightness, gun.fx.time, gun.fx.wisps = 0, math.huge, 0
			end
		end
		fireHeld, aimHeld, aiming = false, false, false
		climb = { 0, 0, 0, 0, 0, 0 }
		depthOfField.NearIntensity = 0
		dazzle.Enabled = false
		return
	end
	clock = clock + dt
	-- how fast are we going?
	local v = root.AssemblyLinearVelocity
	local speed = math.sqrt(v.X * v.X + v.Z * v.Z)
	if humanoid.FloorMaterial == Enum.Material.Air then
		speed = 0
	end
	local moving = speed > 1
	local wantsSprint = sprintHeld and moving and not aimHeld and not fireHeld and not busy()
	if aiming then
		humanoid.WalkSpeed = Settings.AimSpeed
	elseif wantsSprint then
		humanoid.WalkSpeed = Settings.SprintSpeed
	elseif walkHeld then
		humanoid.WalkSpeed = Settings.WalkSpeed
	else
		humanoid.WalkSpeed = Settings.RunSpeed
	end

	-- changing guns: the old one drops out of view, then the new one is drawn
	if switching then
		drop = gun and drop + dt / 0.17 or 1
		if drop >= 1 then
			if gun then
				gun.model.Parent = nil
				if gun.fx then
					gun.fx.time, gun.fx.wisps = math.huge, 0
				end
			end
			gun, nextGun, switching, drop = nextGun, nil, false, 0
			shots, action, pose, poseBefore, carried = {}, nil, nil, nil, nil
			readyAt = clock
			if gun then
				play("Equip")
			end
		end
	end
	if not gun then
		aim, aimSpring = 0, { 0, 0 }
		camera.FieldOfView = Settings.HipFov
		depthOfField.NearIntensity = 0
		dazzle.Enabled = false
		return
	end
	gun.model.Parent = camera
	local clips = gun.clips

	-- aiming, firing
	if not busy() then
		if aimHeld and not aiming and weights.Sprint < 0.5 then
			aiming = true
			play("AimIn")
		elseif not aimHeld and aiming then
			aiming = false
			play("AimOut")
		end
		if fireHeld and weights.Sprint < 0.3 and clock >= readyAt then
			shoot(camera.CFrame.LookVector, v)
			if not gun.config.Automatic then
				fireHeld = false
			end
		end
	end

	-- idle, walk, run and sprint flow into each other
	local target = "Idle"
	if moving then
		if wantsSprint then
			target = "Sprint"
		elseif speed > (Settings.WalkSpeed + Settings.RunSpeed) / 2 then
			target = "Run"
		else
			target = "Walk"
		end
	end
	loopTime = loopTime + dt
	-- all steps are taken with the same feet: walking, running and sprinting share one stride, and it follows the real speed
	local pace, share = 0, 0
	for name, rate in pairs(STEPS) do
		local w, normal = weights[name], name == "Walk" and Settings.WalkSpeed or name == "Run" and Settings.RunSpeed or Settings.SprintSpeed
		pace, share = pace + w * rate * math.max(0.7, math.min(1.25, speed / normal)), share + w
	end
	stride = (stride + dt * (share > 0 and pace / share or 0)) % 4
	local body, total = nil, 0
	for _, name in ipairs({ "Idle", "Walk", "Run", "Sprint" }) do
		weights[name] = approach(weights[name], name == target and 1 or 0, dt / 0.34)
		local w = weights[name]
		if w > 0 then
			w = w * w * (3 - 2 * w)
			total = total + w
			local p = Sampler.sample(clips[name], name == "Idle" and loopTime or stride / 4 * clips[name].duration)
			body = body and Sampler.mix(body, p, w / total) or p
		end
	end
	if aiming then -- keep the sight on the eye; what is left of the steps comes further down
		body = Sampler.sample(clips.AimIdle, loopTime)
	end

	-- one-shot action instead of it
	local soon -- the same movement a moment later: tells how fast it goes
	if action then
		local clip = clips[action]
		local before = actionTime
		local tempo = action == "Equip" and gun.config.DrawSpeed or (action == "Reload" or action == "ReloadEmpty") and gun.config.ReloadSpeed or 1
		actionTime = actionTime + dt * tempo
		for name, t in pairs(clip.events) do
			if t >= before and t < actionTime then
				hear(name)
				if name == "sup_away" then -- it is out of sight, in the pouch
					cover(false)
				elseif name == "sup_show" then
					cover(true)
				end
			end
		end
		if actionTime >= clip.duration then
			if action == "Reload" or action == "ReloadEmpty" then
				gun.ammo = gun.config.MagazineSize
			end
			action = nil
			fresh, calm = true, 9 -- back to standing or running, without hurry
		else
			body = Sampler.sample(clip, actionTime)
			soon = Sampler.sample(clip, actionTime + 0.01 * tempo)
		end
	end
	if fresh and pose then
		carried = Sampler.carry(pose, poseBefore, poseGap or dt, body, soon or body, 0.01)
	end
	fresh = false
	if carried then
		local left
		body, left = Sampler.settle(body, carried, calm, dt)
		if not left then
			carried = nil
		end
	end
	poseBefore, poseGap, pose = pose, dt, body

	-- recoil: every round adds its own kick to whatever the hands are doing, so rapid fire builds up and settles smoothly
	local shown = pose
	local newest = math.huge
	for i = #shots, 1, -1 do
		local shot = shots[i]
		shot.time = shot.time + dt
		newest = math.min(newest, shot.time)
		if shot.time >= shot.recoil.duration then
			table.remove(shots, i)
		else
			shown = Sampler.kick(shown, shot.recoil, shot.time, shot.strength, shot.twist, shot.tilt)
		end
	end
	if gun.ammo == 0 and action ~= "ReloadEmpty" and newest > 0.035 then -- the last round leaves it locked open
		shown = Sampler.mix(shown, shown, 0.5)
		shown.Bolt, shown.BoltCatch = gun.open.Bolt, gun.open.BoltCatch
	end

	-- the gun lags a little behind when you look around, and leans into it
	local look = camera.CFrame
	local turnX, turnY = 0, 0
	if lastLook then
		local r = lastLook:ToObjectSpace(look).LookVector
		turnX, turnY = math.asin(math.max(-1, math.min(1, r.X))) / dt, math.asin(math.max(-1, math.min(1, r.Y))) / dt
	end
	lastLook = look
	-- pulling the mouse down against the climb uses it up, so the aim does not dip afterwards
	if afterKick then
		local down = -math.deg(math.asin(math.max(-1, math.min(1, afterKick:ToObjectSpace(look).LookVector.Y))))
		local used = math.max(0, math.min(climb[3], down))
		climb[1], climb[3] = climb[1] - used, climb[3] - used
	end
	-- a heavy gun answers later, swings further and takes longer to come to rest
	local heavy = gun.config.Weight * (gun.covered and 1.15 or 1)
	local quick = heavy ^ -0.4
	local s = Settings.SwayAmount * (1 - 0.7 * aim)
	local sx = Sampler.spring(swayX, math.max(-6, math.min(6, turnX)), 2.7 * quick, 0.42, dt) * s
	local sy = Sampler.spring(swayY, math.max(-6, math.min(6, turnY)), 2.7 * quick, 0.42, dt) * s
	local sl = Sampler.spring(lean, root.CFrame.RightVector:Dot(v) / 24, 2.4, 0.7, dt) * 0.05 * s
	local lag = 0.012 + 0.010 * heavy
	local shift = Vector3.new(-sx * 0.022, -sy * 0.020, 0)
	local turned = CFrame.Angles(-sy * lag * 0.8, sx * lag, sx * 0.015 - sl)
	-- out of breath after a sprint: the gun goes up and down with the chest
	tired = math.max(0, math.min(1, tired + dt * (target == "Sprint" and 1 / 5 or -1 / 7)))
	local breath = math.sin(running * 2 * math.pi * 0.62) * tired * tired * s
	shift = shift + Vector3.new(0, 0.030 * breath, 0)
	turned = turned * CFrame.Angles(math.rad(0.55) * breath, 0, 0)
	-- weight: arms and gun stay behind when the body starts, stops, jumps or lands, swing past and settle; what is loose keeps rattling
	local j = Settings.JiggleAmount * (1 - 0.65 * aim)
	local speeds, tension = { v:Dot(look.RightVector), v.Y, v:Dot(look.LookVector) }, {}
	for i = 1, 3 do
		local now = math.max(-45, math.min(45, speeds[i]))
		tension[i] = math.max(-1.2, math.min(1.2, (now - Sampler.spring(follow[i], now, 1.3, 0.9, dt)) / 20))
		Sampler.spring(push[i], tension[i], 3.0 * quick, 0.40, dt)
	end
	if humanoid.FloorMaterial == Enum.Material.Air then
		falling = math.max(falling, -v.Y)
	else
		if falling > 14 then -- the knees give way, everything sinks and bounces back
			local hard = math.min(1, falling / 60)
			dip[2] = dip[2] - 26 * hard
			for i = 1, 3 do
				loose[i][2] = loose[i][2] + 60 * hard
				elbow[i][2] = elbow[i][2] - 14 * hard
			end
		end
		falling = 0
	end
	local d = Sampler.spring(dip, 0, 2.6, 0.38, dt)
	local tug = { (turnX - swayX[1]) * 0.14 + tension[1], (turnY - swayY[1]) * 0.14 + tension[2], tension[3] }
	for i = 1, 3 do
		local goal = -math.max(-1.2, math.min(1.2, tug[i]))
		Sampler.spring(loose[i], goal, 8.5, 0.16, dt)
		Sampler.spring(elbow[i], goal, 3.4, 0.32, dt)
	end
	local px, py, pz = push[1][1], push[2][1], push[3][1]
	shift = shift + Vector3.new(-0.075 * px * j, (-0.10 * py + 0.23 * d) * j, 0.13 * pz * j)
	turned = turned * CFrame.Angles(math.rad(2.0 * pz - 1.8 * py + 3.4 * d) * j, math.rad(1.6 * px) * j, math.rad(-3 * px + 1.2 * d) * j)
	-- the steps go on while the hands are busy or hold the sights in front of the eye
	bobbing = bobbing + ((((action or aiming) and moving) and 1 or 0) - bobbing) * (1 - math.exp(-7 * dt))
	if bobbing > 0.001 then
		local b = bobbing * (0.35 * weights.Walk + 0.9 * weights.Run + 1.5 * weights.Sprint) * (1 - 0.72 * aim) * Settings.JiggleAmount
		local p = 2 * math.pi * stride
		local across, down = math.sin(p) * b, math.cos(2 * p + 0.55 * math.sin(2 * p)) * b
		shift = shift + Vector3.new(0.085 * across, 0.075 * down, 0)
		turned = turned * CFrame.Angles(math.rad(0.8) * math.sin(2 * p + 0.5) * b, math.rad(1.2) * math.sin(p - 0.9) * b, math.rad(-1.7) * math.sin(p - 0.5) * b)
	end

	-- all of this turns the gun around the right hand, not around the eye: the muzzle swings, the hands hold on
	local hand = toCFrame(shown.Gun)
	local grip = hand * gun.grip
	-- in front of a wall the gun is pulled in and the muzzle goes up
	local reach = -(hand * vector(gun.covered and gun.rig.Muzzle or gun.rig.BareMuzzle or gun.rig.Muzzle)).Z * SCALE
	local ahead = RaycastParams.new()
	ahead.FilterType = Enum.RaycastFilterType.Exclude
	ahead.FilterDescendantsInstances = { camera, dust, character }
	local hit = Settings.WallAmount > 0 and workspace:Raycast(look.Position, look.LookVector * (reach + 0.4), ahead)
	local near = hit and math.min(1, (reach + 0.4 - hit.Distance) / (0.7 * reach)) or 0
	local a = math.max(0, Sampler.spring(wall, near, 2.2 * quick, 0.85, dt)) * Settings.WallAmount
	shift = shift + Vector3.new(-0.15 * a, -0.40 * a, 1.6 * a)
	turned = CFrame.Angles(math.rad(72) * a ^ 0.75, math.rad(9) * a, math.rad(7) * a) * turned
	local sway = CFrame.new(grip + shift) * turned * CFrame.new(grip * -1)
	if drop > 0 then
		sway = CFrame.new(0, -2.2 * drop * drop, 0.3 * drop) * CFrame.Angles(-0.9 * drop * drop, 0, 0.2 * drop) * sway
	end

	-- place every part, as seen from the eye
	local world = {}
	for _, name in ipairs({ "Gun", "Left Arm", "Right Arm" }) do
		world[name] = sway * toCFrame(shown[name])
	end
	local swing = math.rad(2.2) * j -- the elbows swing around the hands, which hold on
	for name, side in pairs({ ["Left Arm"] = 1, ["Right Arm"] = 0.8 }) do
		world[name] = world[name] * CFrame.new(0, 0, -1.9) * CFrame.Angles(swing * side * (elbow[2][1] + 0.5 * elbow[3][1]), swing * side * elbow[1][1], 0) * CFrame.new(0, 0, 1.9)
	end
	local rattle = {}
	for bone, l in pairs(gun.rig.Loose) do
		local now = shown[bone]
		if not now or math.abs(now[1]) + math.abs(now[2]) + math.abs(now[3]) < 0.02 then -- not while it is in the hand
			local move, turn, at, way = l[1] * math.abs(loose[2][1]) * j, math.rad(l[2]) * j, vector(l[3]), vector(l[4])
			rattle[bone] = CFrame.new(at + way * move) * CFrame.Angles(loose[2][1] * turn, 0, loose[1][1] * turn) * CFrame.new(at * -1)
		end
	end
	local cframes = {}
	for i, bone in ipairs(gun.bones) do
		local b = world[bone]
		if not b then
			b = shown[bone] and world.Gun * toCFrame(shown[bone]) or world.Gun
			if rattle[bone] then
				b = b * rattle[bone]
			end
		end
		cframes[i] = look * shrink(b * gun.offsets[i])
	end
	local held = look * shrink(world.Gun) -- where the gun is in the world
	workspace:BulkMoveTo(gun.parts, cframes, Enum.BulkMoveMode.FireCFrameChanged)

	-- camera shake, zoom, blur, dot
	local shake = toCFrame(shown.CameraBone or { 0, 0, 0, 0, 0, 0, 1 })
	shake = CFrame.new():Lerp(shake, Settings.ShakeAmount)
	local js = j * Settings.ShakeAmount
	shake = shake * CFrame.new(0, 0.14 * d * js, 0) * CFrame.Angles(math.rad(1.7 * d - 0.35 * pz) * js, 0, math.rad(-0.7 * px) * js)
	local tip = Sampler.spring(jolt, 0, 7.5, 0.32, dt)
	shake = shrink(shake) * CFrame.Angles(0, 0, math.rad(math.max(-1.6, math.min(1.6, tip))) * Settings.ShakeAmount)
	camera.CFrame = look * shake
	lastShake = shake
	aim = math.max(0, math.min(1, Sampler.spring(aimSpring, aiming and 1 or 0, 2.6, 1, dt)))
	zoom = zoom * math.exp(-dt * 13)
	camera.FieldOfView = Settings.HipFov + (gun.config.AimFov - Settings.HipFov) * aim + zoom * Settings.ShakeAmount
	depthOfField.NearIntensity = gun.config.AimBlur * aim
	turnBlur.Size = math.max(0, math.sqrt(turnX * turnX + turnY * turnY) - 1.5) / 6 * Settings.TurnBlur
	eye = camera.CFrame.Position
	local d, p = gun.rig.Aim, gun.rig.Port
	aimLine = held * vector(d) - held.Position
	port = held * CFrame.new(vector(p) * SCALE)
	barrel = held * (vector(gun.covered and gun.rig.Muzzle or gun.rig.BareMuzzle or gun.rig.Muzzle) * SCALE)
	fade(dt)
	if gun.lens then
		updateDot(gun, held, eye)
	end
	if gun.fx then
		local level = updateEffects(gun, held, eye, dt) * gun.fx.E.light / 4.5 * Settings.ScreenFlash
		dazzle.Enabled = level > 0
		dazzle.Brightness = 0.07 * level
	end
end)

-- load the pictures now, so that the first shot already shows them
task.spawn(function()
	local list = {}
	for _, id in pairs(pictures) do
		if id ~= "" then
			table.insert(list, id)
		end
	end
	for name in pairs(Art.parts) do
		local id = string.find(name, "^Pic_") and Art.picture(string.sub(name, 5)) or ""
		if id ~= "" and not table.find(list, id) then
			table.insert(list, id)
		end
	end
	if #list > 0 then
		ContentProvider:PreloadAsync(list)
	end
end)

switchTo(Settings.StartWith)
