-- Light, colour and the bodycam picture. Runs on every player's own computer.
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")

local folder = script.Parent
local Settings = require(folder:WaitForChild("Settings"))
local Art = require(folder:WaitForChild("Art"))
local Look = {}

local function make(class, props, parent)
	local e = Instance.new(class)
	for k, v in pairs(props) do
		e[k] = v
	end
	e.Parent = parent
	return e
end

local function only(class, name, props)
	for _, old in ipairs(Lighting:GetChildren()) do
		if old:IsA(class) and old.Name ~= name and (class == "Atmosphere") then
			old.Parent = nil -- there can be only one
		end
	end
	local e = Lighting:FindFirstChild(name) or Instance.new(class)
	e.Name = name
	for k, v in pairs(props) do
		e[k] = v
	end
	e.Parent = Lighting
	return e
end

-- the time of day at which the sun stands where we want it
local function aimSun(wanted)
	wanted = wanted.Unit
	local best, hour, latitude = -2, 9, 40
	local function try(h, l)
		Lighting.GeographicLatitude = l
		Lighting.ClockTime = h
		local d = Lighting:GetSunDirection():Dot(wanted)
		if d > best then
			best, hour, latitude = d, h, l
		end
	end
	for h = 6.25, 17.75, 0.25 do
		for l = -80, 80, 10 do
			try(h, l)
		end
	end
	local h0, l0 = hour, latitude
	for i = -5, 5 do
		for k = -5, 5 do
			try(h0 + i * 0.05, l0 + k * 2)
		end
	end
	Lighting.GeographicLatitude = latitude
	Lighting.ClockTime = hour
	return best
end
Look.aimSun = aimSun

function Look.light()
	if not Settings.Lighting then
		return
	end
	for name, value in pairs({
		Ambient = Color3.fromRGB(30, 34, 39), -- what reaches the dark corners inside. Low, because the windows and the sunny floor give real light
		OutdoorAmbient = Color3.fromRGB(128, 129, 131), -- grey, not blue
		Brightness = 3.8,
		ColorShift_Top = Color3.fromRGB(38, 24, 4), -- the sun is a little warm, the shadows stay cool
		ColorShift_Bottom = Color3.fromRGB(0, 0, 0),
		EnvironmentDiffuseScale = 1,
		EnvironmentSpecularScale = 1,
		ExposureCompensation = Settings.Exposure.Inside,
		GlobalShadows = true,
		ShadowSoftness = 0.16,
	}) do
		Lighting[name] = value
	end
	for name, value in pairs({ LightingStyle = Enum.LightingStyle.Realistic, PrioritizeLightingQuality = true, AmbientOcclusionIntensity = 1 }) do
		pcall(function() -- already set in the place file; some versions of Roblox do not let scripts touch it
			Lighting[name] = value
		end)
	end
	aimSun(Settings.SunDirection)
	only("Atmosphere", "FPS_Air", { Density = 0.31, Offset = 0.1, Color = Color3.fromRGB(196, 203, 204), Decay = Color3.fromRGB(116, 122, 122), Glare = 0.35, Haze = 1.7 })
	only("BloomEffect", "FPS_Bloom", { Intensity = 0.5, Size = 34, Threshold = 1.3 })
	only("SunRaysEffect", "FPS_Rays", { Intensity = 0.055, Spread = 0.7 })
	-- colour grading: washed-out bodycam colours, slightly green, blacks a little lifted
	only("ColorCorrectionEffect", "FPS_Colour", { Brightness = 0.008, Contrast = 0.17, Saturation = -0.10, TintColor = Color3.fromRGB(251, 255, 250) })
end

-- the bodycam adapts: step outside and it is blinded for a moment, step inside and the corridor starts dark
local exposure = Settings.Exposure.Inside
function Look.adapt(inside, dt)
	if not Settings.Lighting then
		return
	end
	-- outside the blue sky must not paint everything in the shade blue; inside its light only comes through the windows
	local sky = 0.35 + 0.65 * inside
	if math.abs(Lighting.EnvironmentDiffuseScale - sky) > 0.01 then
		Lighting.EnvironmentDiffuseScale = sky
		Lighting.EnvironmentSpecularScale = 0.45 + 0.55 * inside
	end
	local goal = Settings.Exposure.Outside + (Settings.Exposure.Inside - Settings.Exposure.Outside) * inside
	exposure = exposure + (goal - exposure) * (1 - math.exp(-dt * 1.6))
	if math.abs(Lighting.ExposureCompensation - exposure) > 0.002 then
		Lighting.ExposureCompensation = exposure
	end
end

-- What Roblox leaves out indoors: the sky is a big soft lamp behind every window, and a sunny patch on the floor lights up the room around it.
-- With both, the light has a direction, corners get dark and the gun is lit from the side where the windows are
local function lamp(parent, name, size, cf, face, props)
	local panel = make("Part", { Name = name, Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, CastShadow = false, Transparency = 1, Size = size, CFrame = cf }, parent)
	props.Face = face
	make("SurfaceLight", props, panel)
end

-- calls back for every window of the corridor: its model, its place, and the way the sunlight takes, seen from there
local function windows(back)
	local sun = Lighting:GetSunDirection()
	for _, model in ipairs(workspace:GetDescendants()) do
		local spot = model:IsA("Model") and string.find(model.Name, "^WindowWall") and model:FindFirstChild("Spot")
		if spot then
			back(model, spot, spot.CFrame:VectorToObjectSpace(sun * -1))
		end
	end
end

function Look.windows()
	if not Settings.Lighting then
		return
	end
	windows(function(model, spot, way)
		if Settings.SkyLight > 0 then
			lamp(model, "SkyLight", Vector3.new(0.1, 4.2, 7.4), spot.CFrame * CFrame.new(-5.3, 5.4, -9.2), Enum.NormalId.Right,
				{ Brightness = 1.6 * Settings.SkyLight, Range = 24, Angle = 150, Color = Color3.fromRGB(186, 210, 236), Shadows = true })
		end
		if Settings.BounceLight > 0 and way.X > 0.2 and way.Y < -0.1 then
			local far = math.min(5.4 / -way.Y, 9.6 / way.X) -- where the middle of the window lands on the floor, or low on the wall
			local at = Vector3.new(-5.4, 5.4, -9.2) + way * far
			lamp(model, "BounceLight", Vector3.new(3.4, 0.1, 6), spot.CFrame * CFrame.new(math.min(at.X, 3.6), 0.12, at.Z), Enum.NormalId.Top,
				{ Brightness = 0.9 * Settings.BounceLight, Range = 13, Angle = 170, Color = Color3.fromRGB(255, 218, 172), Shadows = false })
		end
	end)
end

-- sunlight hanging in the dust behind every window
function Look.beams()
	if not (Settings.Lighting and Settings.SunBeams) then
		return
	end
	local picture = Art.picture("beam")
	windows(function(model, spot, way)
		if way.X > 0.2 and way.Y < -0.1 then
			local holder = make("Part", { Name = "Beams", Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, CastShadow = false, Transparency = 1, Size = Vector3.new(0.1, 0.1, 0.1), CFrame = spot.CFrame }, model)
			for i = 0, 1 do
				local from = Vector3.new(-5.4, 5.4, -7.2 - 4 * i)
				local long = math.min(10.6 / way.X, 5.3 / -way.Y)
				local a = make("Attachment", { CFrame = CFrame.new(from) }, holder)
				local b = make("Attachment", { CFrame = CFrame.new(from + way * long) }, holder)
				make("Beam", {
					Attachment0 = a, Attachment1 = b, FaceCamera = true, Width0 = 3.5, Width1 = 4.6, Segments = 1,
					Texture = picture, TextureMode = Enum.TextureMode.Stretch, TextureSpeed = 0, TextureLength = 1,
					Color = ColorSequence.new(Color3.fromRGB(255, 240, 214)), LightEmission = 0.55, LightInfluence = 0,
					Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.84), NumberSequenceKeypoint.new(0.5, 0.91), NumberSequenceKeypoint.new(1, 1) }),
				}, holder)
			end
		end
	end)
end

-- specks of dust that float around you
function Look.dust()
	local box = make("Part", { Name = "FPS_Dust", Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false, CastShadow = false, Transparency = 1, Size = Vector3.new(18, 8, 18) }, workspace)
	local picture = Art.picture("mote")
	make("ParticleEmitter", {
		Texture = picture ~= "" and picture or "rbxasset://textures/particles/sparkles_main.dds",
		Rate = 26, Lifetime = NumberRange.new(5, 9), Speed = NumberRange.new(0.05, 0.3), SpreadAngle = Vector2.new(180, 180), Acceleration = Vector3.new(0, -0.02, 0),
		Shape = Enum.ParticleEmitterShape.Box, ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
		LightEmission = 0.1, LightInfluence = 1, Brightness = 1.4,
		Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.012), NumberSequenceKeypoint.new(1, 0.022) }),
		Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.2, 0.45), NumberSequenceKeypoint.new(0.8, 0.45), NumberSequenceKeypoint.new(1, 1) }),
	}, box)
	return box
end

------------------------------------------------------------------ the bodycam picture: dark corners, grain, two lines of text
local start = 0
do
	local h, m, s = string.match(Settings.BodycamStart, "(%d+):(%d+):(%d+)")
	start = (tonumber(h) or 0) * 3600 + (tonumber(m) or 0) * 60 + (tonumber(s) or 0)
end

function Look.clock(t)
	local s = math.floor(start + t)
	return string.format("REC  %02d:%02d:%02d:%02d", math.floor(s / 3600) % 24, math.floor(s / 60) % 60, s % 60, math.floor(t * 30) % 30)
end

function Look.bodycam()
	if not Settings.Bodycam then
		return
	end
	local screen = make("ScreenGui", { Name = "Bodycam", IgnoreGuiInset = true, ResetOnSpawn = false, DisplayOrder = -5 }, Players.LocalPlayer:WaitForChild("PlayerGui"))
	local corners, grain = Art.picture("vignette"), Art.picture("grain")
	if corners ~= "" then
		make("ImageLabel", { Name = "Corners", BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1), Image = corners }, screen)
	else
		for _, rotation in ipairs({ 0, 90, 180, 270 }) do
			local edge = make("Frame", { Size = UDim2.fromScale(1, 1), BorderSizePixel = 0, BackgroundColor3 = Color3.new(0, 0, 0) }, screen)
			make("UIGradient", { Rotation = rotation, Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.5), NumberSequenceKeypoint.new(0.22, 1), NumberSequenceKeypoint.new(1, 1) }) }, edge)
		end
	end
	if grain ~= "" and Settings.Grain > 0 then
		Look.grain = make("ImageLabel", { Name = "Grain", BackgroundTransparency = 1, Size = UDim2.new(1, 512, 1, 512), Image = grain, ScaleType = Enum.ScaleType.Tile, TileSize = UDim2.fromOffset(256, 256), ImageTransparency = 1 - math.min(1, 0.5 * Settings.Grain) }, screen)
	end
	if Settings.BodycamText == "" then
		return
	end
	local lines = {}
	for i = 1, 2 do
		lines[i] = make("TextLabel", { Name = "Line" .. i, BackgroundTransparency = 1, AnchorPoint = Vector2.new(1, 0), TextXAlignment = Enum.TextXAlignment.Right, TextYAlignment = Enum.TextYAlignment.Top, TextColor3 = Color3.fromRGB(236, 240, 236), TextTransparency = 0.08, TextStrokeColor3 = Color3.new(0, 0, 0), TextStrokeTransparency = 0.72, Text = "" }, screen)
		lines[i].Font = Enum.Font.RobotoMono
		pcall(function()
			lines[i].FontFace = Font.new("rbxasset://fonts/families/RobotoMono.json", Enum.FontWeight.Bold)
		end)
	end
	lines[2].Text = Settings.BodycamText
	local dot = make("Frame", { Name = "Dot", AnchorPoint = Vector2.new(1, 0.5), BackgroundColor3 = Color3.fromRGB(225, 40, 34), BorderSizePixel = 0 }, screen)
	make("UICorner", { CornerRadius = UDim.new(0.5, 0) }, dot)
	Look.lines, Look.dot = lines, dot
end

-- called every frame with the running time
local wide = 0
function Look.update(t, width)
	if Look.grain then
		Look.grain.Position = UDim2.fromOffset(-math.random(0, 511), -math.random(0, 511))
	end
	if not Look.lines then
		return
	end
	local k = math.max(0.75, width / 1280) -- the same size as in the video on every screen
	if width ~= wide then
		wide = width
		for i, line in ipairs(Look.lines) do
			line.TextSize = math.floor(17 * k + 0.5)
			line.Size = UDim2.fromOffset(420 * k, 22 * k)
			line.Position = UDim2.new(1, -30 * k, 0, (24 + 23 * (i - 1)) * k)
		end
		Look.dot.Size = UDim2.fromOffset(11 * k, 11 * k)
	end
	Look.lines[1].Text = Look.clock(t)
	Look.dot.Visible = t % 1 < 0.55
	Look.dot.Position = UDim2.new(1, -30 * k - Look.lines[1].TextBounds.X - 10 * k, 0, 34 * k)
end

function Look.keys()
	if not Settings.ShowKeys then
		return
	end
	local function name(key)
		return key == Enum.UserInputType.MouseButton1 and "left mouse" or key == Enum.UserInputType.MouseButton2 and "right mouse" or key.Name
	end
	local list = { name(Settings.FireKey) .. "  shoot", name(Settings.AimKey) .. "  aim", name(Settings.ReloadKey) .. "  reload", name(Settings.SuppressorKey) .. "  suppressor on / off", name(Settings.SprintKey) .. "  sprint", "E  open a door" }
	for gun, config in pairs(Settings.Weapons) do
		table.insert(list, name(config.Key) .. "  " .. gun)
	end
	local screen = make("ScreenGui", { Name = "Keys", ResetOnSpawn = false }, Players.LocalPlayer:WaitForChild("PlayerGui"))
	make("TextLabel", { BackgroundTransparency = 1, AnchorPoint = Vector2.new(0, 1), Position = UDim2.new(0, 24, 1, -24), Size = UDim2.fromOffset(320, 200), Font = Enum.Font.RobotoMono, TextSize = 14, TextColor3 = Color3.fromRGB(230, 235, 230), TextStrokeTransparency = 0.7, TextTransparency = 0.15, TextXAlignment = Enum.TextXAlignment.Left, TextYAlignment = Enum.TextYAlignment.Bottom, Text = table.concat(list, "\n") }, screen)
	task.delay(14, function()
		screen:Destroy()
	end)
end

return Look
