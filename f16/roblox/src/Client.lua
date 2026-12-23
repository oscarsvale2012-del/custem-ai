-- First person camera at the pilot's eyes. Move the mouse to look around, hold the right button to zoom, jump to get out.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local folder = script.Parent
local Settings = require(folder:WaitForChild("Settings"))
local Pose = require(folder:WaitForChild("Pose"))
local Weapons = require(folder:WaitForChild("Weapons"))
local seat = folder:WaitForChild("PilotSeat")
local weapon = folder:WaitForChild("Weapon")
local player = Players.LocalPlayer

local EYE = Pose.TorsoFromEye:Inverse() -- the eye, seen from the middle of the torso
local FACE = { Head = true, Pilot_Head = true, Pilot_Helmet = true, Pilot_Visor = true, Pilot_Mask = true }

local inside = false
local yaw, pitch, zoom, before = 0, 0, 0, 70

local function look(x, y)
	local slow = 1 - 0.55 * zoom
	yaw = math.clamp(yaw - x * slow, -Settings.LookSide, Settings.LookSide)
	pitch = math.clamp(pitch - y * slow, -Settings.LookDown, Settings.LookUp)
end

UserInputService.InputChanged:Connect(function(input, busy)
	if not inside then
		return
	end
	if input.UserInputType == Enum.UserInputType.MouseMovement then
		look(input.Delta.X * Settings.MouseSpeed, input.Delta.Y * Settings.MouseSpeed)
	elseif input.UserInputType == Enum.UserInputType.Touch and not busy then
		look(input.Delta.X * Settings.MouseSpeed * 1.4, input.Delta.Y * Settings.MouseSpeed * 1.4)
	end
end)

local function gamepad(dt)
	for _, state in ipairs(UserInputService:GetGamepadState(Enum.UserInputType.Gamepad1)) do
		if state.KeyCode == Enum.KeyCode.Thumbstick2 then
			local x, y = state.Position.X, state.Position.Y
			if math.abs(x) + math.abs(y) > 0.15 then
				look(x * Settings.StickSpeed * dt, -y * Settings.StickSpeed * dt)
			end
		end
	end
end

------------------------------------------------------------------ the weapons
local jet -- see Weapons.lua. Not there yet while the 3D files are loading
task.spawn(function()
	local model = workspace:WaitForChild("F16_Jet", 600)
	while model and not model:GetAttribute("Ready") do
		task.wait(0.1)
	end
	if model then
		jet = Weapons.new(model, seat.CFrame * EYE)
	end
end)

local function gun(on)
	if jet and jet.firing ~= on then
		jet:gun(on)
		weapon:FireServer("Gun", on)
	end
end

UserInputService.InputBegan:Connect(function(input, busy)
	if busy or not inside or not jet then
		return
	end
	if input.UserInputType == Settings.GunKey or input.KeyCode == Settings.GunKey then
		gun(true)
	elseif input.KeyCode == Settings.MissileKey then
		local name = jet:ready()
		if name then
			jet:missile(name)
			weapon:FireServer("Missile", name)
		end
	end
end)
UserInputService.InputEnded:Connect(function(input)
	if input.UserInputType == Settings.GunKey or input.KeyCode == Settings.GunKey then
		gun(false)
	end
end)
weapon.OnClientEvent:Connect(function(who, kind, value)
	if who == player or not jet then
		return
	end
	if kind == "Gun" then
		jet:gun(value)
	elseif kind == "Missile" then
		jet:missile(value)
	end
end)

-- a small list of the keys
local shown = false
local function keys()
	if shown or not Settings.ShowKeys then
		return
	end
	shown = true
	local gui = Instance.new("ScreenGui")
	gui.Name = "F16_Keys"
	gui.ResetOnSpawn = false
	local text = Instance.new("TextLabel")
	text.AnchorPoint = Vector2.new(0.5, 1)
	text.Position = UDim2.new(0.5, 0, 1, -24)
	text.Size = UDim2.fromOffset(640, 26)
	text.BackgroundTransparency = 1
	text.TextColor3 = Color3.fromRGB(230, 236, 232)
	text.TextStrokeTransparency = 0.6
	text.TextSize = 17
	text.Text = "Left mouse: gun     F: missile     Right mouse: zoom     Space: get out"
	text.Parent = gui
	gui.Parent = player:WaitForChild("PlayerGui")
	task.delay(10, function()
		gui:Destroy()
	end)
end

-- you see your own body and hands (unless ShowBody is off), but not your own head, hats and helmet
local function body(character)
	for _, p in ipairs(character:GetDescendants()) do
		if p:IsA("BasePart") then
			local hat = p:FindFirstAncestorOfClass("Accessory") ~= nil
			p.LocalTransparencyModifier = (hat or FACE[p.Name] or not Settings.ShowBody) and 1 or 0
		end
	end
end

local function change(camera, humanoid, now)
	inside = now
	if now then
		yaw, pitch, zoom, before = 0, -6, 0, camera.FieldOfView
		camera.CameraType = Enum.CameraType.Scriptable
		UserInputService.MouseIconEnabled = false
		task.spawn(keys)
	else
		camera.CameraType = Enum.CameraType.Custom
		camera.FieldOfView = before
		UserInputService.MouseBehavior = Enum.MouseBehavior.Default
		UserInputService.MouseIconEnabled = true
		if humanoid then
			camera.CameraSubject = humanoid
			for _, p in ipairs(humanoid.Parent:GetDescendants()) do
				if p:IsA("BasePart") then
					p.LocalTransparencyModifier = 0
				end
			end
		end
	end
end

RunService:BindToRenderStep("F16_Eyes", Enum.RenderPriority.Last.Value, function(dt)
	local camera = workspace.CurrentCamera
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local now = humanoid ~= nil and humanoid.Health > 0 and humanoid.SeatPart == seat
	if now ~= inside then
		if not now then
			gun(false)
		end
		change(camera, humanoid, now)
	end
	local shake = jet and jet:update(dt) or 0
	if not now then
		return
	end
	UserInputService.MouseBehavior = Enum.MouseBehavior.LockCenter
	gamepad(dt)
	local wanted = UserInputService:IsMouseButtonPressed(Enum.UserInputType.MouseButton2) and 1 or 0
	zoom = zoom + (wanted - zoom) * (1 - math.exp(-12 * dt))
	camera.FieldOfView = Settings.View + (Settings.ZoomView - Settings.View) * zoom
	-- looking back over the shoulder: the head leans to that side, past the seat
	local turn = math.max(0, math.abs(yaw) - 60) / 90
	local lean = CFrame.new((yaw > 0 and -1 or 1) * math.min(turn, 1) * Settings.LeanBack, 0, 0)
	local rattle = CFrame.Angles(math.rad((math.random() - 0.5) * 0.7 * shake), math.rad((math.random() - 0.5) * 0.7 * shake), 0)
	camera.CFrame = seat.CFrame * EYE * rattle * lean * CFrame.Angles(0, math.rad(yaw), 0) * CFrame.Angles(math.rad(pitch), 0, 0)
	body(character)
end)
