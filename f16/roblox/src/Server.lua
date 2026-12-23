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
local pilot = folder:FindFirstChild("R6 Pilot") -- the rig that sits there while nobody else does; may be missing
local chest = seat.CFrame
local eye = chest * Pose.TorsoFromEye:Inverse()

------------------------------------------------------------------ the jet
local blocks = {}
local PLACES = { workspace, ReplicatedStorage, ServerStorage }
local models = Jet.Find(PLACES)
if #models == 0 and #Settings.Models > 0 then
	Jet.Load(Settings.Models, ServerStorage)
	models = Jet.Find(PLACES)
end
if #models > 0 then
	local jet = Instance.new("Model")
	jet.Name = "F16_Jet"
	for _, model in ipairs(models) do
		for name, p in pairs(Jet.Fit(model, eye) or {}) do
			blocks[name] = p
			p.Parent = jet
		end
		if not model:FindFirstChildWhichIsA("BasePart", true) then
			model:Destroy() -- only the empty shell is left
		end
	end
	Jet.Look(blocks)
	jet.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	for name in pairs(Rig.Suit) do
		local block = blocks[name]
		if block and (pilot or Settings.FlightSuit) then
			block.Transparency = 1 -- only copies of these are shown, on the rig
			block.CastShadow = false
		elseif block then
			block:Destroy() -- nobody wears it
			blocks[name] = nil
		end
	end
	Jet.Light(blocks, eye, jet)
	local missing = {}
	for name in pairs(require(folder:WaitForChild("Parts"))) do
		if not blocks[name] and not Rig.Suit[name] then
			table.insert(missing, name)
		end
	end
	if #missing > 0 then
		table.sort(missing)
		warn("F-16: these parts did not arrive: " .. table.concat(missing, ", "))
	end
	local plain = folder:FindFirstChild("StandIn")
	if plain then
		plain:Destroy()
	end
	jet.Parent = workspace
	jet:SetAttribute("Ready", true)
else
	warn("F-16: import F16_Models.glb first (Avatar tab, Import 3D). Until then you sit in a plain one.")
end

------------------------------------------------------------------ the R6 rig: sits there while nobody else does
local function dress(character, ownFace)
	if blocks.Pilot_Torso then
		Rig.Dress(character, blocks, chest, ownFace)
	end
end
if pilot then
	pilot:PivotTo(chest)
	Rig.Sit(pilot)
	dress(pilot)
end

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
	if pilot then
		pilot.Parent = nil -- makes room
	end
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

------------------------------------------------------------------ the pilot fires: everybody else sees it too
local weapon = folder:WaitForChild("Weapon")
local lastMissile = 0
weapon.OnServerEvent:Connect(function(player, kind, value)
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if not humanoid or seat.Occupant ~= humanoid then
		return -- only the pilot
	end
	if kind == "Gun" then
		weapon:FireAllClients(player, "Gun", value == true)
	elseif kind == "Missile" and type(value) == "string" and #value < 12 and os.clock() - lastMissile > 0.4 then
		lastMissile = os.clock()
		weapon:FireAllClients(player, "Missile", value)
	end
end)

seat:GetPropertyChangedSignal("Occupant"):Connect(function()
	if seat.Occupant or not inside then
		return
	end
	local character = inside
	inside = nil
	weapon:FireAllClients(nil, "Gun", false)
	prompt.Enabled = true
	if pilot then
		pilot.Parent = folder
	end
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
