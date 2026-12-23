-- First person camera at the pilot's eyes. Move the mouse to look around, hold the right button to zoom, jump to get out.
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local folder = script.Parent
local Settings = require(folder:WaitForChild("Settings"))
local Pose = require(folder:WaitForChild("Pose"))
local seat = folder:WaitForChild("PilotSeat")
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

-- you see your own body and hands, but not your own head, hats and helmet
local function body(character)
	for _, p in ipairs(character:GetDescendants()) do
		if p:IsA("BasePart") then
			local hat = p:FindFirstAncestorOfClass("Accessory") ~= nil
			p.LocalTransparencyModifier = (hat or FACE[p.Name]) and 1 or 0
		end
	end
end

local function change(camera, humanoid, now)
	inside = now
	if now then
		yaw, pitch, zoom, before = 0, -6, 0, camera.FieldOfView
		camera.CameraType = Enum.CameraType.Scriptable
		UserInputService.MouseIconEnabled = false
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
		change(camera, humanoid, now)
	end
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
	camera.CFrame = seat.CFrame * EYE * lean * CFrame.Angles(0, math.rad(yaw), 0) * CFrame.Angles(math.rad(pitch), 0, 0)
	body(character)
end)
