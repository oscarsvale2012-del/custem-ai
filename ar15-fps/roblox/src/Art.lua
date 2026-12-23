-- Finds the imported 3D models and the pictures that came with them, wherever they were dropped.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local FOLDER = "FPS_Models"
local Art = { parts = {}, turns = {} }

local function plain(name)
	return (string.gsub(name, "%.%d+$", "")) -- Blender adds .001 to a name that exists twice
end

local function ours(part)
	local name = plain(part.Name)
	if string.find(name, "^AR15_") or string.find(name, "^DE_") or string.find(name, "^W_") or string.find(name, "^Pic_") then
		return true
	end
	return (name == "Left Arm" or name == "Right Arm") and part:IsA("MeshPart") and not (part.Parent and part.Parent:FindFirstChildOfClass("Humanoid"))
end

-- server: gather everything in one place before the players come in
function Art.collect(uploaded)
	local folder = ReplicatedStorage:FindFirstChild(FOLDER)
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = FOLDER
		folder.Parent = ReplicatedStorage
	end
	local count = 0
	local function gather(place)
		for _, d in ipairs(place:GetDescendants()) do
			if d:IsA("BasePart") and d.Parent ~= folder and ours(d) then
				d.Anchored = true
				d.Parent = folder
				count = count + 1
			end
		end
	end
	for _, place in ipairs({ workspace, ReplicatedStorage, game:GetService("ServerStorage") }) do
		gather(place)
	end
	if count == 0 and #folder:GetChildren() == 0 and #uploaded > 0 then
		local waiting = #uploaded
		for _, id in ipairs(uploaded) do
			task.spawn(function()
				for try = 1, 4 do
					local ok, model = pcall(function()
						return game:GetService("InsertService"):LoadAsset(id)
					end)
					if ok and model then
						gather(model)
						model:Destroy()
						break
					end
					warn("FPS_Guns: the 3D file " .. id .. " did not load (try " .. try .. "): " .. tostring(model))
					task.wait(try)
				end
				waiting = waiting - 1
			end)
		end
		while waiting > 0 do
			task.wait()
		end
	end
	folder:SetAttribute("Ready", true)
	Art.index()
	return folder
end

function Art.index()
	local folder = ReplicatedStorage:WaitForChild(FOLDER, 20)
	if not folder then
		return
	end
	if RunService:IsClient() then
		local limit = os.clock() + 60
		while not folder:GetAttribute("Ready") and os.clock() < limit do
			task.wait(0.1)
		end
	end
	for _, d in ipairs(folder:GetDescendants()) do
		if d:IsA("BasePart") then
			Art.parts[plain(d.Name)] = d
		end
	end
end

-- the id of a picture, "" if it was not imported
function Art.picture(name)
	local part = Art.parts["Pic_" .. name]
	if not part then
		return ""
	end
	local ok, id = pcall(function()
		if part.TextureID ~= "" then
			return part.TextureID
		end
		local skin = part:FindFirstChildOfClass("SurfaceAppearance")
		return skin and skin.ColorMapContent.Uri or part.TextureContent.Uri
	end)
	return ok and id or ""
end

-- Some importer settings turn the meshes. Two known parts tell how: compare where they are with where they should be
local TURNS = {
	CFrame.new(),
	CFrame.Angles(0, math.pi, 0),
	CFrame.Angles(-math.pi / 2, 0, 0),
	CFrame.Angles(math.pi / 2, 0, 0),
	CFrame.Angles(0, math.pi / 2, 0),
	CFrame.Angles(0, -math.pi / 2, 0),
}
local function vector(t)
	return Vector3.new(t[1], t[2], t[3])
end

function Art.turn(group, data)
	if Art.turns[group] then
		return Art.turns[group]
	end
	local names = {}
	for name, info in pairs(data) do
		if Art.parts[name] and (info.bone == nil or info.bone == "Gun") then
			table.insert(names, name)
		end
	end
	table.sort(names)
	local best, score = TURNS[1], 0.5
	local first = names[1] and Art.parts[names[1]]
	if first then
		for _, turn in ipairs(TURNS) do
			local sum, count = 0, 0
			for i = 2, #names do
				local want = vector(data[names[i]].center) - vector(data[names[1]].center)
				local have = turn * first.CFrame:VectorToObjectSpace(Art.parts[names[i]].Position - first.Position)
				if want.Magnitude > 0.05 and have.Magnitude > 0.0005 then
					sum, count = sum + want.Unit:Dot(have.Unit), count + 1
				end
			end
			if count > 0 and sum / count > score + 0.01 then
				best, score = turn, sum / count
			end
		end
	end
	Art.turns[group] = best
	return best
end

-- a copy of a model in its true size. Returns the part and its place relative to the point it is built around
function Art.piece(name, info, turn)
	local original = Art.parts[name]
	if not original then
		return nil
	end
	local part = original:Clone()
	local size = turn:Inverse() * vector(info.size)
	part.Size = Vector3.new(math.abs(size.X), math.abs(size.Y), math.abs(size.Z))
	return part, CFrame.new(info.center[1], info.center[2], info.center[3]) * turn
end

return Art
