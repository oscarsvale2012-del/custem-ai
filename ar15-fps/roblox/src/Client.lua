-- First-person guns. Runs on the player's own computer (RunContext = Client).
-- Needs: ReplicatedStorage > AR15_Viewmodel and Deagle_Viewmodel (the imported 3D models) and this folder.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Lighting = game:GetService("Lighting")
local Debris = game:GetService("Debris")

local folder = script.Parent
local Settings = require(folder:WaitForChild("Settings"))
local Sampler = require(folder:WaitForChild("Sampler"))
local Shot = folder:WaitForChild("Shot") -- BindableEvent: fires (origin, direction, gun name) for every round, connect your damage code to it

local player = Players.LocalPlayer
player.CameraMode = Enum.CameraMode.LockFirstPerson

------------------------------------------------------------------ the guns
local function toCFrame(v)
	return CFrame.new(v[1], v[2], v[3], v[4], v[5], v[6], v[7])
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

local function build(name, config)
	local source = ReplicatedStorage:WaitForChild(name .. "_Viewmodel", 5)
	if not source then
		warn("Guns: put the 3D model " .. name .. "_Viewmodel into ReplicatedStorage. " .. name .. " is switched off until then")
		return nil
	end
	local data = folder:WaitForChild("Weapons"):WaitForChild(name)
	local gun = { name = name, config = config, rig = require(data:WaitForChild("Rig")), ammo = config.MagazineSize, clips = {}, parts = {}, offsets = {}, bones = {}, sounds = {} }
	for _, m in ipairs(data:WaitForChild("Clips"):GetChildren()) do
		gun.clips[m.Name] = Sampler.load(require(m))
	end
	gun.recoil = Sampler.recoil(gun.clips.Fire)
	gun.aimRecoil = Sampler.recoil(gun.clips.AimFire)
	gun.open = Sampler.sample(gun.clips.ReloadEmpty, 0) -- where the slide or bolt stays after the last round

	local model = Instance.new("Model")
	model.Name = "Viewmodel"
	gun.model = model
	local found = {}
	for _, d in ipairs(source:GetDescendants()) do
		if d:IsA("BasePart") then
			found[string.gsub(d.Name, "%.%d+$", "")] = d
		end
	end
	for partName, info in pairs(gun.rig.Parts) do
		local arm = partName == "Left Arm" or partName == "Right Arm"
		local original = found[partName]
		if original and not (arm and Settings.UseMyArms) then
			local part = original:Clone()
			setup(part, model)
			part.Size = Vector3.new(info.size[1], info.size[2], info.size[3])
			local offset = CFrame.new(info.center[1], info.center[2], info.center[3])
			if Settings.Flip then
				offset = offset * CFrame.Angles(0, math.pi, 0)
			end
			table.insert(gun.parts, part)
			table.insert(gun.offsets, offset)
			table.insert(gun.bones, info.bone)
			if string.find(partName, "SightGlass", 1, true) then
				part.Material = Enum.Material.Glass
				part.Color = Settings.GlassColor
				part.Transparency = Settings.GlassTransparency
				part.Reflectance = 0.12
			end
		elseif not original and not arm then
			warn("Guns: part '" .. partName .. "' is missing from ReplicatedStorage." .. name .. "_Viewmodel")
		end
	end

	-- an invisible point at the muzzle that carries the flash, the smoke and the sounds
	local muzzle = Instance.new("Part")
	muzzle.Name = "Muzzle"
	muzzle.Transparency = 1
	setup(muzzle, model)
	muzzle.Size = Vector3.new(0.05, 0.05, 0.05)
	local m = gun.rig.Muzzle
	table.insert(gun.parts, muzzle)
	table.insert(gun.offsets, CFrame.new(m[1], m[2], m[3]))
	table.insert(gun.bones, "Gun")
	local flash = Instance.new("PointLight")
	flash.Color = Color3.fromRGB(255, 170, 90)
	flash.Range = 14
	flash.Brightness = 0
	flash.Parent = muzzle
	gun.flash = flash
	if Settings.MuzzleEffects then
		local power = config.Flash / 14
		local function emitter(props)
			local e = Instance.new("ParticleEmitter")
			for k, v in pairs(props) do
				e[k] = v
			end
			e.Enabled = false
			e.EmissionDirection = Enum.NormalId.Front
			e.Parent = muzzle
			return e
		end
		gun.fire = emitter({
			Texture = "rbxasset://textures/particles/fire_main.dds",
			Color = ColorSequence.new(Color3.fromRGB(255, 190, 110)),
			LightEmission = 1,
			LockedToPart = true,
			Lifetime = NumberRange.new(0.03, 0.05),
			Speed = NumberRange.new(4, 10),
			SpreadAngle = Vector2.new(14, 14),
			Rotation = NumberRange.new(0, 360),
			Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.25 + power), NumberSequenceKeypoint.new(1, 0.1) }),
			Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.2), NumberSequenceKeypoint.new(1, 1) }),
		})
		gun.smoke = emitter({
			Texture = "rbxasset://textures/particles/smoke_main.dds",
			Color = ColorSequence.new(Color3.fromRGB(190, 190, 190)),
			LightEmission = 0.1,
			Lifetime = NumberRange.new(0.35, 0.8),
			Speed = NumberRange.new(2, 7),
			Drag = 4,
			SpreadAngle = Vector2.new(12, 12),
			Rotation = NumberRange.new(0, 360),
			Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.15), NumberSequenceKeypoint.new(1, 0.9 + power) }),
			Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.82), NumberSequenceKeypoint.new(1, 1) }),
		})
	end
	for sound, id in pairs(config.Sounds) do
		if id ~= "" then
			local s = Instance.new("Sound")
			s.SoundId = id
			s.Parent = muzzle
			gun.sounds[sound] = s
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
		part.Size = Vector3.new(1, 2, 1)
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
	lens.Size = Vector3.new(size.width, size.height, 0.002)
	local gui = Instance.new("SurfaceGui")
	gui.Face = Enum.NormalId.Back
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 1500
	gui.LightInfluence = 0
	gui.Brightness = 4
	gui.ClipsDescendants = true
	gui.ResetOnSpawn = false
	gui.Adornee = lens
	gui.Parent = lens
	local dot = Instance.new("Frame")
	dot.AnchorPoint = Vector2.new(0.5, 0.5)
	dot.BackgroundTransparency = 1
	dot.Size = UDim2.fromOffset(0, 0)
	dot.Parent = gui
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
	gun.lensOffset = CFrame.new(size.center[1], size.center[2], size.center[3])
end

local function updateDot(gun, gunCFrame, eye)
	local cf, dot, size = gunCFrame * gun.lensOffset, gun.dot, gun.rig.Lens
	gun.lens.CFrame = cf
	local look = gunCFrame.LookVector
	local depth = (cf.Position - eye):Dot(look)
	if depth <= 0 then
		dot.Visible = false
		return
	end
	local p = cf:PointToObjectSpace(eye + look * depth)
	local x, y = p.X / size.width, p.Y / size.height
	dot.Visible = math.abs(x) < 0.5 and math.abs(y) < 0.5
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
local depthOfField = effect("DepthOfFieldEffect", { Name = "Guns_AimBlur", FarIntensity = 0, NearIntensity = 0, FocusDistance = 60, InFocusRadius = 52 })
local turnBlur = effect("BlurEffect", { Name = "Guns_TurnBlur", Size = 0 })

local recText
if Settings.Bodycam then
	effect("ColorCorrectionEffect", { Name = "Guns_Bodycam", Contrast = 0.12, Saturation = -0.18, Brightness = 0.01, TintColor = Color3.fromRGB(244, 250, 246) })
	local screen = Instance.new("ScreenGui")
	screen.Name = "Bodycam"
	screen.IgnoreGuiInset = true
	screen.ResetOnSpawn = false
	for i, rotation in ipairs({ 0, 90, 180, 270 }) do -- dark corners
		local edge = Instance.new("Frame")
		edge.Size = UDim2.fromScale(1, 1)
		edge.BorderSizePixel = 0
		edge.BackgroundColor3 = Color3.new(0, 0, 0)
		local g = Instance.new("UIGradient")
		g.Rotation = rotation
		g.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.45), NumberSequenceKeypoint.new(0.22, 1), NumberSequenceKeypoint.new(1, 1) })
		g.Parent = edge
		edge.Parent = screen
	end
	recText = Instance.new("TextLabel")
	recText.BackgroundTransparency = 1
	recText.AnchorPoint = Vector2.new(1, 0)
	recText.Position = UDim2.new(1, -28, 0, 24)
	recText.Size = UDim2.fromOffset(300, 24)
	recText.Font = Enum.Font.Code
	recText.TextSize = 18
	recText.TextXAlignment = Enum.TextXAlignment.Right
	recText.TextColor3 = Color3.fromRGB(235, 240, 235)
	recText.TextTransparency = 0.15
	recText.Text = ""
	recText.Parent = screen
	screen.Parent = player:WaitForChild("PlayerGui")
end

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
local fade, fadeFrom = 1, nil
local shots = {} -- rounds whose recoil is still running
local climb = { 0, 0, 0, 0, 0, 0 }
local afterKick -- where the camera pointed before the mouse moved it
local clock, loopTime, readyAt = 0, 0, 0
local weights = { Idle = 1, Walk = 0, Run = 0, Sprint = 0 }
local aim, aimFov, aimBlur = 0, Settings.HipFov, 0
local lastShake = CFrame.new()
local lastLook
local swayX, swayY, lean = { 0, 0 }, { 0, 0 }, { 0, 0 }
local eye, aimLine, port = Vector3.new(), Vector3.new(0, 0, -1), CFrame.new()

local BLEND = { Equip = 0.01, AimIn = 0.05, AimOut = 0.05, Reload = 0.10, ReloadEmpty = 0.10 }

local function play(name)
	action, actionTime = name, 0
	fade, fadeFrom = 0, pose
end

local function busy()
	return switching or action == "Reload" or action == "ReloadEmpty" or action == "Equip"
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

local function eject(velocity)
	local size = gun.rig.Case
	local case = Instance.new("Part")
	case.Name = "Case"
	case.Shape = Enum.PartType.Cylinder
	case.Size = Vector3.new(size[2], size[1], size[1])
	case.Color = Color3.fromRGB(196, 150, 74)
	case.Material = Enum.Material.Metal
	case.CanCollide = false
	case.CanTouch = false
	case.CanQuery = false
	case.CastShadow = false
	case.CFrame = port * CFrame.Angles(0, math.pi / 2, 0)
	case.Parent = workspace
	case.AssemblyLinearVelocity = velocity + port * Vector3.new(16 + 5 * math.random(), 13 + 5 * math.random(), 3 * math.random()) - port.Position
	case.AssemblyAngularVelocity = Vector3.new(30 * math.random(), 60 * math.random() - 30, 40)
	Debris:AddItem(case, 1)
end

local function shoot(cameraLook, velocity)
	local config = gun.config
	if gun.ammo <= 0 then
		reload()
		return
	end
	gun.ammo = gun.ammo - 1
	readyAt = math.max(readyAt, clock - 0.05) + 60 / config.RoundsPerMinute
	local v = config.RecoilVariation
	local side = math.random() < 0.5 and -1 or 1
	table.insert(shots, {
		time = 0,
		recoil = aiming and gun.aimRecoil or gun.recoil,
		strength = config.Recoil * (1 + v * (2 * math.random() - 1)),
		twist = config.Recoil * v * (2 * math.random() - 1) * 0.12,
		tilt = config.Recoil * v * (2 * math.random() - 1) * 0.25,
	})
	local up, across = config.ViewKick * (1 + v * (2 * math.random() - 1)), config.ViewKickSide * side * (0.4 + 0.6 * math.random())
	climb[3], climb[4] = climb[3] + up * config.ViewReturn, climb[4] + across * config.ViewReturn
	climb[5], climb[6] = climb[5] + up * (1 - config.ViewReturn), climb[6] + across * (1 - config.ViewReturn)
	if gun.sounds.shot then
		gun.sounds.shot:Play()
	end
	gun.flash.Brightness = config.Flash
	if gun.fire then
		gun.fire:Emit(3)
		gun.smoke:Emit(config.Flash > 8 and 9 or 3)
	end
	if Settings.EjectCases then
		eject(velocity)
	end
	Shot:Fire(eye, aiming and aimLine or cameraLook, gun.name) -- while aiming, the round goes where the sights point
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
	local up, side = Sampler.climb(climb, dt)
	local cf = camera.CFrame * lastShake:Inverse()
	camera.CFrame = cf * CFrame.Angles(math.rad(up), math.rad(side), 0)
	lastShake = CFrame.new()
	afterKick = camera.CFrame
end)

RunService:BindToRenderStep("Guns_Update", Enum.RenderPriority.Camera.Value + 1, function(dt)
	local camera = workspace.CurrentCamera
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (humanoid and root and humanoid.Health > 0) then
		if gun then
			gun.model.Parent = nil
		end
		return
	end
	if gun and Settings.UseMyArms and not gun.model:FindFirstChildOfClass("Humanoid") then
		useCharacterArms(gun, character)
	end
	clock = clock + dt
	if gun then
		gun.flash.Brightness = math.max(0, gun.flash.Brightness - dt * 18 * gun.config.Flash)
	end
	if recText then
		local s = math.floor(clock)
		recText.Text = string.format("%s REC  %02d:%02d:%02d", s % 2 == 0 and "●" or " ", math.floor(s / 3600), math.floor(s / 60) % 60, s % 60)
	end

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
				gun.flash.Brightness = 0
			end
			gun, nextGun, switching, drop = nextGun, nil, false, 0
			shots, action, pose = {}, nil, nil
			readyAt = clock
			if gun then
				play("Equip")
			end
		end
	end
	if not gun then
		aim = 0
		camera.FieldOfView = Settings.HipFov
		depthOfField.NearIntensity = 0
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
	local body, total = nil, 0
	for _, name in ipairs({ "Idle", "Walk", "Run", "Sprint" }) do
		weights[name] = approach(weights[name], name == target and 1 or 0, dt / 0.32)
		local w = weights[name]
		if w > 0 then
			w = w * w * (3 - 2 * w)
			total = total + w
			local p = Sampler.sample(clips[name], loopTime)
			body = body and Sampler.mix(body, p, w / total) or p
		end
	end
	if aiming then
		-- keep the sight on the eye while moving; only a small part of the steps comes through
		local still = Sampler.sample(clips.AimIdle, loopTime)
		if moving then
			local a, b = 0.012 * math.sin(loopTime * 8.5), 0.008 * math.cos(loopTime * 17)
			for _, name in ipairs({ "Gun", "Left Arm", "Right Arm" }) do
				local c = still[name]
				c[1], c[2] = c[1] + a, c[2] + b
			end
		end
		body = still
	end

	-- one-shot action on top
	if action then
		local clip = clips[action]
		local before = actionTime
		actionTime = actionTime + dt
		for name, t in pairs(clip.events) do
			if t >= before and t < actionTime and gun.sounds[name] then
				gun.sounds[name]:Play()
			end
		end
		if actionTime >= clip.duration then
			if action == "Reload" or action == "ReloadEmpty" then
				gun.ammo = gun.config.MagazineSize
			end
			action = nil
		else
			body = Sampler.mix(body, Sampler.sample(clip, actionTime), 1 - math.max(0, (actionTime - clip.duration + 0.1) / 0.1))
			if fade < 1 and fadeFrom then
				fade = math.min(1, fade + dt / BLEND[action])
				body = Sampler.mix(fadeFrom, body, fade)
			end
		end
	end
	pose = body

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
	local s = Settings.SwayAmount * (aiming and 0.3 or 1)
	local sx = Sampler.spring(swayX, math.max(-6, math.min(6, turnX)), 3.2, 0.55, dt) * 0.012 * s
	local sy = Sampler.spring(swayY, math.max(-6, math.min(6, turnY)), 3.2, 0.55, dt) * 0.010 * s
	local sl = Sampler.spring(lean, root.CFrame.RightVector:Dot(v) / 24, 2.4, 0.7, dt) * 0.05 * s
	local sway = CFrame.new(-sx * 0.5, -sy * 0.5, 0) * CFrame.Angles(-sy, sx, sx * 1.4 - sl)
	if drop > 0 then
		sway = CFrame.new(0, -2.2 * drop * drop, 0.3 * drop) * CFrame.Angles(-0.9 * drop * drop, 0, 0.2 * drop) * sway
	end

	-- place every part
	local base = look * sway
	local world = {}
	for _, name in ipairs({ "Gun", "Left Arm", "Right Arm" }) do
		world[name] = base * toCFrame(shown[name])
	end
	local cframes = {}
	for i, bone in ipairs(gun.bones) do
		local b = world[bone]
		if not b then
			b = shown[bone] and world.Gun * toCFrame(shown[bone]) or world.Gun
		end
		cframes[i] = b * gun.offsets[i]
	end
	workspace:BulkMoveTo(gun.parts, cframes, Enum.BulkMoveMode.FireCFrameChanged)

	-- camera shake, zoom, blur, dot
	local shake = toCFrame(shown.CameraBone or { 0, 0, 0, 0, 0, 0, 1 })
	shake = CFrame.new():Lerp(shake, Settings.ShakeAmount)
	camera.CFrame = look * shake
	lastShake = shake
	local goal = aiming and 1 or 0
	aim = aim + (goal - aim) * (1 - math.exp(-dt * 11))
	aimFov, aimBlur = gun.config.AimFov, gun.config.AimBlur
	camera.FieldOfView = Settings.HipFov + (aimFov - Settings.HipFov) * aim
	depthOfField.NearIntensity = aimBlur * aim
	turnBlur.Size = math.max(0, math.sqrt(turnX * turnX + turnY * turnY) - 1.5) / 6 * Settings.TurnBlur
	eye = camera.CFrame.Position
	local d, p = gun.rig.Aim, gun.rig.Port
	aimLine = world.Gun * Vector3.new(d[1], d[2], d[3]) - world.Gun.Position
	port = world.Gun * CFrame.new(p[1], p[2], p[3])
	if gun.lens then
		updateDot(gun, world.Gun, eye)
	end
end)

switchTo(Settings.StartWith)
