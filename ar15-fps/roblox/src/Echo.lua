-- Feels for walls and a roof around the camera and shapes every sound with it:
-- inside a room shots ring and echo, in the open they are much louder and only roll back from far away.
local SoundService = game:GetService("SoundService")
local Echo = { inside = 0, size = 10, candidates = {} }

local folder = script.Parent
local Settings = require(folder:WaitForChild("Settings"))

local group = Instance.new("SoundGroup")
group.Name = "FPS_Sounds"
local reverb = Instance.new("ReverbSoundEffect")
reverb.DryLevel = 0
reverb.WetLevel = -80
reverb.Parent = group
local slap = Instance.new("EchoSoundEffect")
slap.DryLevel = 0
slap.WetLevel = -80
slap.Parent = group
group.Parent = SoundService
Echo.group = group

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
	local hits, far = 0, 0
	for _, way in ipairs(list) do
		local hit = workspace:Raycast(at, way * REACH, params)
		if hit then
			hits = hits + 1
			far = far + (hit.Position - at).Magnitude
		end
	end
	return hits / #list, hits > 0 and far / hits or REACH
end

-- called a few times per second
function Echo.listen(at, ignore, dt)
	params.FilterDescendantsInstances = ignore
	local roof, high = feel(at, UP)
	local walls, wide = feel(at, AROUND)
	local goal = math.min(1, roof * 1.25) * math.min(1, 0.35 + walls * 0.9)
	local soft = 1 - math.exp(-dt * 5) -- walking through a door takes a moment
	Echo.inside = Echo.inside + (goal - Echo.inside) * soft
	Echo.size = Echo.size + (math.max(high, wide) - Echo.size) * soft

	local n, k = Echo.inside, Settings.Echo
	local size = math.min(1, Echo.size / 45)
	if k <= 0 then
		reverb.Enabled, slap.Enabled = false, false
	else
		-- inside: a hard concrete room. Outside: almost nothing comes back, only a long quiet roll
		reverb.DecayTime = 0.9 + 2.9 * size * n + 0.9 * (1 - n)
		reverb.Density = 0.55 + 0.45 * n
		reverb.Diffusion = 0.6 + 0.3 * n
		reverb.WetLevel = math.max(-80, -19 + 14 * n + 8 * math.log(k, 2))
		slap.Delay = n > 0.5 and 0.07 + 0.20 * size or 0.42 -- the far wall, or the houses on the other side of the yard
		slap.Feedback = 0.12 + 0.30 * n
		slap.WetLevel = math.max(-80, -17 + 5 * n + 8 * math.log(k, 2))
	end
	local loud = Settings.Loudness
	group.Volume = loud.Outside + (loud.Inside - loud.Outside) * n
end

------------------------------------------------------------------ sounds in the world
local BUILT_IN = { -- quiet stand-ins that come with Roblox, until the numbers in Settings.Sounds are filled in
	HitConcrete = { "collide.mp3", "collide.wav" },
	HitWood = { "snap.mp3", "snap.wav" },
	HitMetal = { "electronicpingshort.wav", "electronicpingshort.mp3" },
	HitDirt = { "grass.mp3", "grass.ogg" },
	HitBody = { "splat.mp3", "splat.wav" },
	GlassCrack = { "snap.mp3", "snap.wav" },
	GlassShatter = { "Glassbreak.wav", "glassbreak.mp3" },
	WoodBreak = { "snap.mp3", "snap.wav" },
	BodyFall = { "collide.mp3", "collide.wav" },
}

function Echo.id(name)
	local number = Settings.Sounds[name]
	if number and number ~= 0 and number ~= "" then
		return type(number) == "number" and string.format("rbxassetid://%.0f", number) or number
	end
	local list = BUILT_IN[name]
	if not list then
		return nil
	end
	for _, file in ipairs(list) do
		local try = Echo.candidates[file]
		if try and try.TimeLength > 0 then
			return try.SoundId
		end
	end
	return nil
end

-- which of the stand-ins exist in this version of Roblox?
function Echo.prepare()
	for name, list in pairs(BUILT_IN) do
		if (Settings.Sounds[name] or 0) == 0 then
			for _, file in ipairs(list) do
				if not Echo.candidates[file] then
					local s = Instance.new("Sound")
					s.Name = file
					s.SoundId = "rbxasset://sounds/" .. file
					s.Parent = group
					Echo.candidates[file] = s
				end
			end
		end
	end
end

local anchor
function Echo.at(name, position, volume, speed)
	local id = Echo.id(name)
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

return Echo
