-- First-person rifle. Runs on the player's own computer (RunContext = Client).
-- Needs: ReplicatedStorage > AR15_Viewmodel (the imported 3D model) and this folder.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Lighting = game:GetService("Lighting")

local folder = script.Parent
local Settings = require(folder:WaitForChild("Settings"))
local Sampler = require(folder:WaitForChild("Sampler"))
local Rig = require(folder:WaitForChild("Rig"))
local Shot = folder:WaitForChild("Shot") -- BindableEvent: fires (origin, direction) for every round, connect your damage code to it

local clips = {}
for _, m in ipairs(folder:WaitForChild("Clips"):GetChildren()) do
	clips[m.Name] = Sampler.load(require(m))
end

local player = Players.LocalPlayer
player.CameraMode = Enum.CameraMode.LockFirstPerson

------------------------------------------------------------------ the model
local source = ReplicatedStorage:WaitForChild("AR15_Viewmodel")
local model = Instance.new("Model")
model.Name = "Viewmodel"
local parts, offsets, bones = {}, {}, {}

local function setup(part)
	part.Anchored = true
	part.CanCollide = false
	part.CanTouch = false
	part.CanQuery = false
	part.CastShadow = false
	part.Massless = true
	part.Parent = model
end

local found = {}
for _, d in ipairs(source:GetDescendants()) do
	if d:IsA("BasePart") then
		found[string.gsub(d.Name, "%.%d+$", "")] = d
	end
end
for name, info in pairs(Rig.Parts) do
	local arm = name == "Left Arm" or name == "Right Arm"
	local original = found[name]
	if original and not (arm and Settings.UseMyArms) then
		local part = original:Clone()
		setup(part)
		part.Size = Vector3.new(info.size[1], info.size[2], info.size[3])
		local offset = CFrame.new(info.center[1], info.center[2], info.center[3])
		if Settings.Flip then
			offset = offset * CFrame.Angles(0, math.pi, 0)
		end
		table.insert(parts, part)
		table.insert(offsets, offset)
		table.insert(bones, info.bone)
		if name == "AR15_SightGlass" then
			part.Material = Enum.Material.Glass
			part.Color = Settings.GlassColor
			part.Transparency = Settings.GlassTransparency
			part.Reflectance = 0.12
		end
	elseif not original and not arm then
		warn("AR15: part '" .. name .. "' is missing from ReplicatedStorage.AR15_Viewmodel")
	end
end

-- your own R6 arms: the block hangs down from the shoulder, so its bottom is the hand
local function useCharacterArms(character)
	local humanoid = Instance.new("Humanoid")
	humanoid.EvaluateStateMachine = false
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
	humanoid.Parent = model
	local shirt = character:FindFirstChildOfClass("Shirt")
	if shirt then
		shirt:Clone().Parent = model
	end
	for _, name in ipairs({ "Left Arm", "Right Arm" }) do
		local theirs = character:FindFirstChild(name)
		local part = Instance.new("Part")
		part.Name = name
		part.Size = Vector3.new(1, 2, 1)
		part.Color = theirs and theirs.Color or Color3.fromRGB(234, 184, 146)
		part.TopSurface = Enum.SurfaceType.Smooth
		part.BottomSurface = Enum.SurfaceType.Smooth
		setup(part)
		table.insert(parts, part)
		table.insert(offsets, CFrame.new(0, 0, -1) * CFrame.Angles(math.pi / 2, 0, 0))
		table.insert(bones, name)
	end
end

------------------------------------------------------------------ red dot: drawn where the aiming line crosses the glass, like a real reflex sight
local lens = Instance.new("Part")
lens.Name = "Dot"
lens.Transparency = 1
setup(lens)
lens.Size = Vector3.new(Rig.Lens.width, Rig.Lens.height, 0.002)
local LENS = CFrame.new(Rig.Lens.center[1], Rig.Lens.center[2], Rig.Lens.center[3])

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

local function updateDot(gunCFrame, eye)
	local cf = gunCFrame * LENS
	lens.CFrame = cf
	local look = gunCFrame.LookVector
	local depth = (cf.Position - eye):Dot(look)
	if depth <= 0 then
		dot.Visible = false
		return
	end
	local p = cf:PointToObjectSpace(eye + look * depth)
	local x, y = p.X / Rig.Lens.width, p.Y / Rig.Lens.height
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
local depthOfField = effect("DepthOfFieldEffect", { Name = "AR15_AimBlur", FarIntensity = 0, NearIntensity = 0, FocusDistance = 60, InFocusRadius = 52 })
local turnBlur = effect("BlurEffect", { Name = "AR15_TurnBlur", Size = 0 })

local recText
if Settings.Bodycam then
	effect("ColorCorrectionEffect", { Name = "AR15_Bodycam", Contrast = 0.12, Saturation = -0.18, Brightness = 0.01, TintColor = Color3.fromRGB(244, 250, 246) })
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

local flash = Instance.new("PointLight")
flash.Color = Color3.fromRGB(255, 170, 90)
flash.Range = 14
flash.Brightness = 0
for _, p in ipairs(parts) do
	if string.find(p.Name, "AR15_Suppressor", 1, true) == 1 then
		flash.Parent = p
	end
end

local sounds = {}
for name, id in pairs(Settings.Sounds) do
	if id ~= "" then
		local s = Instance.new("Sound")
		s.SoundId = id
		s.Parent = lens
		sounds[name] = s
	end
end

------------------------------------------------------------------ state
local equipped, sprintHeld, walkHeld, aimHeld, fireHeld = true, false, false, false, false
local aiming = false
local ammo = Settings.MagazineSize
local action, actionTime, actionPose, lastShot = nil, 0, nil, -1
local clock, loopTime = 0, 0
local weights = { Idle = 1, Walk = 0, Run = 0, Sprint = 0 }
local aim = 0
local lastShake = CFrame.new()
local lastLook
local swayX, swayY, lean = { 0, 0 }, { 0, 0 }, { 0, 0 }
local pose
local eye, gunLook = Vector3.new(), Vector3.new(0, 0, -1)
local fade, fadeFrom = 1, nil

local BLEND = { Equip = 0.01, AimIn = 0.05, AimOut = 0.05, Fire = 0.02, AimFire = 0.02, Reload = 0.10, ReloadEmpty = 0.10 }

local function play(name)
	action, actionTime = name, 0
	fade, fadeFrom = 0, pose
end

local function busy()
	return action == "Reload" or action == "ReloadEmpty" or action == "Equip"
end

local function reload()
	if equipped and not busy() and ammo < Settings.MagazineSize then
		aiming = false
		play(ammo == 0 and "ReloadEmpty" or "Reload")
	end
end

local function shoot(cameraLook)
	if ammo <= 0 then
		reload()
		return
	end
	ammo = ammo - 1
	lastShot = clock
	play(aiming and "AimFire" or "Fire")
	fade = 1 -- a shot kicks at once
	if sounds.shot then
		sounds.shot:Play()
	end
	flash.Brightness = 5
	Shot:Fire(eye, aiming and gunLook or cameraLook) -- while aiming, the round goes where the red dot is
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
	elseif key == Settings.EquipKey then
		equipped = not equipped
		aiming = false
		action = nil
		if equipped then
			pose = nil
			play("Equip")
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

local function toCFrame(v)
	return CFrame.new(v[1], v[2], v[3], v[4], v[5], v[6], v[7])
end

local function approach(a, b, step)
	return a + math.max(-step, math.min(step, b - a))
end

------------------------------------------------------------------ every frame
-- take our shake off again before Roblox moves the camera, otherwise it would add up
RunService:BindToRenderStep("AR15_Undo", Enum.RenderPriority.Camera.Value - 1, function()
	local camera = workspace.CurrentCamera
	camera.CFrame = camera.CFrame * lastShake:Inverse()
	lastShake = CFrame.new()
end)

RunService:BindToRenderStep("AR15_Update", Enum.RenderPriority.Camera.Value + 1, function(dt)
	local camera = workspace.CurrentCamera
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not (humanoid and root and humanoid.Health > 0) then
		model.Parent = nil
		return
	end
	if Settings.UseMyArms and not model:FindFirstChildOfClass("Humanoid") then
		useCharacterArms(character)
	end
	clock = clock + dt
	flash.Brightness = math.max(0, flash.Brightness - dt * 90)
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

	if not equipped then
		model.Parent = nil
		camera.FieldOfView = Settings.HipFov
		depthOfField.NearIntensity = 0
		return
	end
	model.Parent = camera

	-- aiming, firing
	local sprintWeight = weights.Sprint
	if not busy() then
		if aimHeld and not aiming and sprintWeight < 0.5 then
			aiming = true
			play("AimIn")
		elseif not aimHeld and aiming then
			aiming = false
			play("AimOut")
		end
		if fireHeld and sprintWeight < 0.3 and clock - lastShot >= 60 / Settings.RoundsPerMinute then
			shoot(camera.CFrame.LookVector)
			if not Settings.Automatic then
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
			local a, b, c = math.sin(loopTime * 8.5), math.cos(loopTime * 17), still.Gun
			c[1], c[2] = c[1] + 0.012 * a, c[2] + 0.008 * b
		end
		body = still
	end

	-- one-shot action on top
	if action then
		local clip = clips[action]
		local before = actionTime
		actionTime = actionTime + dt
		for name, t in pairs(clip.events) do
			if t >= before and t < actionTime and sounds[name] then
				sounds[name]:Play()
			end
		end
		if actionTime >= clip.duration then
			if action == "Reload" or action == "ReloadEmpty" then
				ammo = Settings.MagazineSize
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

	-- the rifle lags a little behind when you look around, and leans into it
	local look = camera.CFrame
	local turnX, turnY = 0, 0
	if lastLook then
		local r = lastLook:ToObjectSpace(look).LookVector
		turnX, turnY = math.asin(math.max(-1, math.min(1, r.X))) / dt, math.asin(math.max(-1, math.min(1, r.Y))) / dt
	end
	lastLook = look
	local s = Settings.SwayAmount * (aiming and 0.3 or 1)
	local sx = Sampler.spring(swayX, math.max(-6, math.min(6, turnX)), 3.2, 0.55, dt) * 0.012 * s
	local sy = Sampler.spring(swayY, math.max(-6, math.min(6, turnY)), 3.2, 0.55, dt) * 0.010 * s
	local sl = Sampler.spring(lean, root.CFrame.RightVector:Dot(v) / 24, 2.4, 0.7, dt) * 0.05 * s
	local sway = CFrame.new(-sx * 0.5, -sy * 0.5, 0) * CFrame.Angles(-sy, sx, sx * 1.4 - sl)

	-- place every part
	local base = look * sway
	local world = {}
	for _, name in ipairs({ "Gun", "Left Arm", "Right Arm" }) do
		world[name] = base * toCFrame(pose[name])
	end
	local cframes = {}
	for i, bone in ipairs(bones) do
		local b = world[bone]
		if not b then
			b = pose[bone] and world.Gun * toCFrame(pose[bone]) or world.Gun
		end
		cframes[i] = b * offsets[i]
	end
	workspace:BulkMoveTo(parts, cframes, Enum.BulkMoveMode.FireCFrameChanged)

	-- camera shake, zoom, blur, dot
	local shake = toCFrame(pose.CameraBone or { 0, 0, 0, 0, 0, 0, 1 })
	shake = CFrame.new():Lerp(shake, Settings.ShakeAmount)
	camera.CFrame = look * shake
	lastShake = shake
	local goal = aiming and 1 or 0
	aim = aim + (goal - aim) * (1 - math.exp(-dt * 11))
	camera.FieldOfView = Settings.HipFov + (Settings.AimFov - Settings.HipFov) * aim
	depthOfField.NearIntensity = Settings.AimBlur * aim
	turnBlur.Size = math.max(0, math.sqrt(turnX * turnX + turnY * turnY) - 1.5) / 6 * Settings.TurnBlur
	eye, gunLook = camera.CFrame.Position, world.Gun.LookVector
	updateDot(world.Gun, eye)
end)

play("Equip")
