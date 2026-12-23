-- Puts an R6 rig into the seat pose: left hand on the throttle, right hand on the stick.
local Pose = require(script.Parent:WaitForChild("Pose"))

local Rig = {}

-- skin block of the jet model -> body part of the R6 rig
Rig.Suit = {
	Pilot_Torso = "Torso",
	Pilot_LeftArm = "Left Arm",
	Pilot_RightArm = "Right Arm",
	Pilot_LeftLeg = "Left Leg",
	Pilot_RightLeg = "Right Leg",
	Pilot_Head = "Head",
	Pilot_Helmet = "Head",
	Pilot_Visor = "Head",
	Pilot_Mask = "Head",
}

-- where every body part is when he sits, seen from the middle of the torso
function Rig.Place(name)
	if name == "Torso" or name == "HumanoidRootPart" then
		return CFrame.new()
	elseif name == "Head" then
		return CFrame.new(0, 1.5, 0)
	end
	return Pose.Limbs[name]
end

local function motorOf(torso, limb)
	for _, j in ipairs(torso:GetChildren()) do
		if j:IsA("Motor6D") and j.Part1 == limb then
			return j
		end
	end
	return nil
end

-- the normal joints (which play the walk and sit animations) rest while a fixed one holds every limb
function Rig.Sit(character)
	local torso = character:FindFirstChild("Torso")
	if not torso then
		return false -- not an R6 rig
	end
	Rig.Stand(character)
	for name, place in pairs(Pose.Limbs) do
		local limb = character:FindFirstChild(name)
		if limb then
			local motor = motorOf(torso, limb)
			if motor then
				motor.Enabled = false
			end
			local weld = Instance.new("Weld")
			weld.Name = "PilotPose"
			weld.Part0 = torso
			weld.Part1 = limb
			weld.C0 = place
			weld.Parent = torso
		end
	end
	return true
end

function Rig.Stand(character)
	local torso = character:FindFirstChild("Torso")
	if not torso then
		return
	end
	for _, j in ipairs(torso:GetChildren()) do
		if j.Name == "PilotPose" then
			j:Destroy()
		elseif j:IsA("Motor6D") then
			j.Enabled = true
		end
	end
end

-- suit and helmet: copies of the painted blocks, fixed to the rig's own body parts.  ownFace: your own head stays, behind the visor
function Rig.Dress(character, blocks, chest, ownFace)
	local suit = Instance.new("Folder")
	suit.Name = "FlightSuit"
	for name, limbName in pairs(Rig.Suit) do
		local block, limb = blocks[name], character:FindFirstChild(limbName)
		if block and limb and not (ownFace and name == "Pilot_Head") then
			local copy = block:Clone()
			copy.Anchored = false
			copy.Massless = true
			copy.Transparency = 0
			copy.CanCollide = false
			copy.CanTouch = false
			copy.CanQuery = false
			local weld = Instance.new("Weld")
			weld.Part0 = limb
			weld.Part1 = copy
			weld.C0 = Rig.Place(limbName):Inverse() * chest:Inverse() * block.CFrame
			weld.Parent = copy
			copy.Parent = suit
		end
	end
	-- the rig's own blocks, hats and hair hide under the suit
	local head = ownFace and character:FindFirstChild("Head")
	for _, p in ipairs(character:GetDescendants()) do
		if (p:IsA("BasePart") or p:IsA("Decal")) and p.Name ~= "HumanoidRootPart" and p ~= head and p.Parent ~= head then
			p:SetAttribute("Shown", p.Transparency)
			p.Transparency = 1
		end
	end
	suit.Parent = character
end

function Rig.Undress(character)
	local suit = character:FindFirstChild("FlightSuit")
	if suit then
		suit:Destroy()
	end
	for _, p in ipairs(character:GetDescendants()) do
		local shown = p:GetAttribute("Shown")
		if shown then
			p.Transparency = shown
			p:SetAttribute("Shown", nil)
		end
	end
end

return Rig
