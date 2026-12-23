-- Puts the jet, the R6 pilot and the seat together, and lets a player get in and out.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local folder = script.Parent
local Settings = require(folder:WaitForChild("Settings"))
local Pose = require(folder:WaitForChild("Pose"))
local Jet = require(folder:WaitForChild("Jet"))
local Rig = require(folder:WaitForChild("Rig"))

local seat = folder:WaitForChild("PilotSeat") -- its middle is the middle of the pilot's torso
local pilot = folder:WaitForChild("R6 Pilot")
local chest = seat.CFrame
local eye = chest * Pose.TorsoFromEye:Inverse()

------------------------------------------------------------------ the jet
local blocks = {}
local model = Jet.Find({ workspace, ReplicatedStorage, ServerStorage })
if model then
	blocks = Jet.Fit(model, eye) or {}
	Jet.Look(blocks)
	model.Parent = workspace
	model.Name = "F16"
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	for name in pairs(Rig.Suit) do
		if blocks[name] then
			blocks[name].Transparency = 1 -- only copies of these are shown, on the rig
			blocks[name].CastShadow = false
		end
	end
	local plain = folder:FindFirstChild("StandIn")
	if plain then
		plain:Destroy()
	end
else
	warn("F-16: import F16_Models.glb first (Avatar tab, Import 3D). Until then you sit in a plain one.")
end

------------------------------------------------------------------ the R6 rig: sits there while nobody else does
local function dress(character, ownFace)
	if blocks.Pilot_Torso then
		Rig.Dress(character, blocks, chest, ownFace)
	end
end
pilot:PivotTo(chest)
Rig.Sit(pilot)
dress(pilot)

------------------------------------------------------------------ getting in and out
local prompt = Instance.new("ProximityPrompt")
prompt.ActionText = "Get in"
prompt.ObjectText = "F-16"
prompt.KeyboardKeyCode = Enum.KeyCode.E
prompt.MaxActivationDistance = 45
prompt.RequiresLineOfSight = false
prompt.HoldDuration = 0.3
prompt.Parent = seat

local inside -- the character in the seat

local function getIn(player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if inside or not humanoid or humanoid.Health <= 0 or not character:FindFirstChild("HumanoidRootPart") then
		return
	end
	inside = character
	pilot.Parent = nil -- makes room
	prompt.Enabled = false
	seat:Sit(humanoid)
	local weld = seat:FindFirstChild("SeatWeld") or seat:WaitForChild("SeatWeld", 2)
	if weld then
		weld.C0 = CFrame.new() -- exactly in the pilot's place
		weld.C1 = CFrame.new()
	end
	if Rig.Sit(character) and Settings.FlightSuit then
		dress(character, true)
	end
end

prompt.Triggered:Connect(getIn)

seat:GetPropertyChangedSignal("Occupant"):Connect(function()
	if seat.Occupant or not inside then
		return
	end
	local character = inside
	inside = nil
	prompt.Enabled = true
	pilot.Parent = folder
	if character.Parent then
		Rig.Stand(character)
		Rig.Undress(character)
		task.wait() -- the jump first, then beside the jet
		character:PivotTo(eye * CFrame.new(-16, 0, 0))
	end
end)

local function join(player)
	local first = true
	local function spawned(character)
		character:WaitForChild("HumanoidRootPart", 10)
		character:WaitForChild("Humanoid", 10)
		if Settings.StartInside and first then
			first = false
			task.wait(0.5) -- until the clothes are on
			getIn(player)
		end
	end
	player.CharacterAdded:Connect(spawned)
	if player.Character then
		task.spawn(spawned, player.Character)
	end
end
Players.PlayerAdded:Connect(join)
for _, player in ipairs(Players:GetPlayers()) do
	task.spawn(join, player)
end
