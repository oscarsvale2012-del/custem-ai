-- All sounds of the guns and the range. Feels for walls and a roof around the camera: in the open shots are louder.
-- There is no echo and no reverb anywhere, and Roblox's own room echo is switched off too.
local SoundService = game:GetService("SoundService")
local Sounds = { inside = 0, candidates = {} }

local folder = script.Parent
local Settings = require(folder:WaitForChild("Settings"))

local group = Instance.new("SoundGroup")
group.Name = "FPS_Sounds"
group.Parent = SoundService
SoundService.AmbientReverb = Enum.ReverbType.NoReverb
for _, name in ipairs({ "ReverbEnabled", "AcousticSimulationEnabled" }) do -- newer settings, older versions of Roblox do not have them
	pcall(function()
		SoundService[name] = false
	end)
end
Sounds.group = group

local UP = { Vector3.new(0, 1, 0), Vector3.new(0.5, 0.86, 0), Vector3.new(-0.5, 0.86, 0), Vector3.new(0, 0.86, 0.5), Vector3.new(0, 0.86, -0.5) }
local AROUND = {}
for i = 1, 10 do
	local a = i * math.pi / 5
	table.insert(AROUND, Vector3.new(math.cos(a), 0.12, math.sin(a)))
end
local REACH = 110

local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Exclude
params.IgnoreWater = true

local function feel(at, list)
	local hits = 0
	for _, way in ipairs(list) do
		if workspace:Raycast(at, way * REACH, params) then
			hits = hits + 1
		end
	end
	return hits / #list
end

-- called a few times per second
function Sounds.listen(at, ignore, dt)
	params.FilterDescendantsInstances = ignore
	local roof = feel(at, UP)
	local walls = feel(at, AROUND)
	local goal = math.min(1, roof * 1.25) * math.min(1, 0.35 + walls * 0.9)
	local soft = 1 - math.exp(-dt * 5) -- walking through a door takes a moment
	Sounds.inside = Sounds.inside + (goal - Sounds.inside) * soft

	local loud = Settings.Loudness
	group.Volume = loud.Outside + (loud.Inside - loud.Outside) * Sounds.inside
end

------------------------------------------------------------------ sounds in the world
local BUILT_IN = { -- quiet stand-ins that come with Roblox, until the numbers in Settings.Sounds are filled in
	HitConcrete = { "collide.mp3", "collide.wav" },
	HitWood = { "snap.mp3", "snap.wav" },
	HitMetal = { "electronicpingshort.wav", "electronicpingshort.mp3" },
	HitDirt = { "grass.mp3", "grass.ogg" },
	GlassCrack = { "snap.mp3", "snap.wav" },
	GlassShatter = { "Glassbreak.wav", "glassbreak.mp3" },
	WoodBreak = { "snap.mp3", "snap.wav" },
}

function Sounds.id(name)
	local number = Settings.Sounds[name]
	if number and number ~= 0 and number ~= "" then
		return type(number) == "number" and string.format("rbxassetid://%.0f", number) or number
	end
	local list = BUILT_IN[name]
	if not list then
		return nil
	end
	for _, file in ipairs(list) do
		local try = Sounds.candidates[file]
		if try and try.TimeLength > 0 then
			return try.SoundId
		end
	end
	return nil
end

-- which of the stand-ins exist in this version of Roblox?
function Sounds.prepare()
	for name, list in pairs(BUILT_IN) do
		if (Settings.Sounds[name] or 0) == 0 then
			for _, file in ipairs(list) do
				if not Sounds.candidates[file] then
					local s = Instance.new("Sound")
					s.Name = file
					s.SoundId = "rbxasset://sounds/" .. file
					s.Parent = group
					Sounds.candidates[file] = s
				end
			end
		end
	end
end

local anchor
function Sounds.at(name, position, volume, speed)
	local id = Sounds.id(name)
	if not id then
		return
	end
	if not anchor then
		anchor = Instance.new("Part")
		anchor.Name = "FPS_Sounds"
		anchor.Anchored, anchor.CanCollide, anchor.CanQuery, anchor.CanTouch, anchor.Transparency = true, false, false, false, 1
		anchor.CFrame = CFrame.new(0, 0, 0)
		anchor.Parent = workspace
	end
	local spot = Instance.new("Attachment")
	spot.CFrame = CFrame.new(position)
	spot.Parent = anchor
	local s = Instance.new("Sound")
	s.SoundId = id
	s.Volume = volume or 0.6
	s.PlaybackSpeed = (speed or 1) * (0.92 + 0.16 * math.random())
	s.RollOffMode = Enum.RollOffMode.InverseTapered
	s.RollOffMinDistance = 9
	s.RollOffMaxDistance = 700
	s.SoundGroup = group
	s.Parent = spot
	s:Play()
	game:GetService("Debris"):AddItem(spot, 5)
end

return Sounds
