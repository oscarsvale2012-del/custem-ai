-- The cursor in the middle of the screen: a dot with four short lines. In first person it takes the place of the mouse arrow.
local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")

local Settings = require(script.Parent:WaitForChild("Settings"))
local Cursor = {}

local screen, dot
local lines = {}
local WAYS = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }
local seen, gap, kick = 0, 0, 0

local function bar(name)
	local f = Instance.new("Frame")
	f.Name = name
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.BackgroundColor3 = Settings.CursorColor
	f.BorderSizePixel = 0
	local edge = Instance.new("UIStroke") -- a thin dark edge, so that you also see it in front of the sky
	edge.Color = Color3.new(0, 0, 0)
	edge.Thickness = 1
	edge.Parent = f
	f.Parent = screen
	return { f, edge }
end

function Cursor.make()
	if not Settings.Cursor then
		return
	end
	screen = Instance.new("ScreenGui")
	screen.Name = "Cursor"
	screen.IgnoreGuiInset = true
	screen.ResetOnSpawn = false
	screen.DisplayOrder = 5
	dot = bar("Dot")
	dot[1].Position = UDim2.fromScale(0.5, 0.5)
	dot[1].Size = UDim2.fromOffset(3, 3)
	for i, way in ipairs(WAYS) do
		lines[i] = bar("Line" .. i)
		lines[i][1].Size = way[1] ~= 0 and UDim2.fromOffset(8, 2) or UDim2.fromOffset(2, 8)
	end
	screen.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
end

-- a shot pushes the lines apart for a moment
function Cursor.shot()
	kick = math.min(12, kick + 5)
end

-- called every frame. first: you look through the eyes of your character. show: 1 = there, 0 = gone (you look through the sight). speed: how fast you walk
function Cursor.update(dt, first, show, speed)
	if UserInputService.MouseIconEnabled ~= (not first) then
		UserInputService.MouseIconEnabled = not first
	end
	if not screen then
		return
	end
	seen = seen + ((first and show or 0) - seen) * (1 - math.exp(-22 * dt))
	kick = kick * math.exp(-11 * dt)
	gap = gap + (math.min(speed, 24) * 0.35 - gap) * (1 - math.exp(-10 * dt))
	screen.Enabled = seen > 0.02
	for i, way in ipairs(WAYS) do
		local far = 10 + gap + kick
		lines[i][1].Position = UDim2.new(0.5, way[1] * far, 0.5, way[2] * far)
	end
	for _, piece in ipairs({ dot, lines[1], lines[2], lines[3], lines[4] }) do
		piece[1].BackgroundTransparency = 1 - 0.92 * seen
		piece[2].Transparency = 1 - 0.55 * seen
	end
end

return Cursor
