-- Fits the imported jet (F16_Models.glb) to the seat. It works for every size and every direction the importer can give it.
local Parts = require(script.Parent:WaitForChild("Parts"))
local Screens = require(script.Parent:WaitForChild("Screens"))

local Jet = {}

-- a frame made from three parts that are far away from each other: front, back and fin
local function frameOf(nose, tail, fin)
	local back = (tail - nose).Unit
	local up = fin - nose
	up = (up - back * up:Dot(back)).Unit
	return CFrame.fromMatrix(nose, up:Cross(back), up, back)
end

-- three parts of this model that are as far away from each other as possible: they tell how it lies and how big it is
local function choose(found)
	local names = {}
	for name in pairs(found) do
		if Parts[name] then
			table.insert(names, name)
		end
	end
	table.sort(names)
	local a, b, c
	local far = 0.5
	for i, n in ipairs(names) do
		for k = i + 1, #names do
			local d = (Parts[n].center - Parts[names[k]].center).Magnitude
			if d > far then
				a, b, far = n, names[k], d
			end
		end
	end
	if not a then
		return nil
	end
	local start = Parts[a].center
	local line = (Parts[b].center - start).Unit
	far = 0.5
	for _, n in ipairs(names) do
		local d = (Parts[n].center - start):Cross(line).Magnitude
		if d > far then
			c, far = n, d
		end
	end
	return c and { a, b, c }
end

local function measure(three, find)
	local a, b, c = find(three[1]), find(three[2]), find(three[3])
	return frameOf(a, b, c), (b - a).Magnitude
end

-- the models that were imported, wherever they are (one file, or several when the jet was uploaded in pieces)
function Jet.Find(places)
	local list, known = {}, {}
	for _, place in ipairs(places) do
		for _, thing in ipairs(place:GetDescendants()) do
			if Parts[thing.Name] and thing:IsA("BasePart") and not thing:FindFirstAncestor("R6 Pilot") and not thing:FindFirstAncestor("StandIn") then
				local model = thing:FindFirstAncestorOfClass("Model")
				while model and model.Parent and model.Parent:IsA("Model") and model.Parent ~= place do
					model = model.Parent
				end
				if model and not known[model] then
					known[model] = true
					table.insert(list, model)
				end
			end
		end
	end
	return list
end

-- loads the uploaded 3D files
function Jet.Load(ids, parent)
	local waiting = #ids
	for _, id in ipairs(ids) do
		task.spawn(function()
			for try = 1, 4 do
				local ok, model = pcall(function()
					return game:GetService("InsertService"):LoadAsset(id)
				end)
				if ok and model then
					model.Parent = parent
					break
				end
				warn("F-16: the 3D file " .. id .. " did not load (try " .. try .. "): " .. tostring(model))
				task.wait(try)
			end
			waiting = waiting - 1
		end)
	end
	while waiting > 0 do
		task.wait()
	end
end

-- moves and scales the model so that the pilot's eye is exactly at `eye`
function Jet.Fit(model, eye)
	local found = {}
	for _, p in ipairs(model:GetDescendants()) do
		if p:IsA("BasePart") and Parts[p.Name] then
			found[p.Name] = p
			p.Anchored = true
			p.CanCollide = false
			p.CanTouch = false
			p.CanQuery = false
		end
	end
	local function real(name)
		return found[name] and found[name].Position
	end
	local function plan(name)
		return Parts[name] and Parts[name].center
	end
	local three = choose(found)
	if not three then
		return nil
	end
	local wanted, long = measure(three, plan)
	local _, size = measure(three, real)
	model:ScaleTo(model:GetScale() * long / size)
	local now = measure(three, real)
	model:PivotTo(eye * wanted * now:Inverse() * model:GetPivot())
	Jet.Name(model, eye, found)
	return found
end

-- Roblox sometimes gives a part another name (Gear_Wheel.001 for a wheel). Such a part is known by its place and its size
local function sorted(v)
	local t = { v.X, v.Y, v.Z }
	table.sort(t)
	return Vector3.new(t[1], t[2], t[3])
end
function Jet.Name(model, eye, found)
	for _, p in ipairs(model:GetDescendants()) do
		if p:IsA("BasePart") and found[p.Name] ~= p then
			local at, size = eye:PointToObjectSpace(p.Position), sorted(p.Size)
			local best, off = nil, 0.25
			for name, plan in pairs(Parts) do
				local d = (plan.center - at).Magnitude + (sorted(plan.size) - size).Magnitude
				if not found[name] and d < off then
					best, off = name, d
				end
			end
			if best then
				p.Name = best
				p.Anchored = true
				p.CanCollide = false
				p.CanTouch = false
				p.CanQuery = false
				found[best] = p
			end
		end
	end
end

-- the id of a picture that came with the jet
function Jet.Picture(card)
	local ok, id = pcall(function()
		local skin = card:FindFirstChildOfClass("SurfaceAppearance")
		if skin then
			return skin.ColorMapContent.Uri
		end
		return card.TextureID ~= "" and card.TextureID or card.TextureContent.Uri
	end)
	return ok and id ~= "" and id or nil
end

-- the screens and the HUD shine by themselves: a picture that needs no light lies on every one of them
function Jet.Light(found, eye, parent)
	local box = Instance.new("Model")
	box.Name = "Screens"
	local lit = 0
	for _, s in ipairs(Screens) do
		local card = found[s.picture]
		local id = card and Jet.Picture(card)
		if id then
			local hud = s.picture == "Fx_HUD"
			local inside = hud and 1 or 0.985 -- a hair smaller than the frame around it
			local back = s.right:Cross(s.up)
			local p = Instance.new("Part")
			p.Name = hud and "HudPicture" or "ScreenPicture"
			p.Anchored = true
			p.CanCollide = false
			p.CanTouch = false
			p.CanQuery = false
			p.CastShadow = false
			p.Transparency = 1
			p.Size = Vector3.new(s.size.X * inside, s.size.Y * inside, 0.01)
			p.CFrame = eye * CFrame.fromMatrix(s.at + back * (hud and 0 or 0.012), s.right, s.up, back)
			p.Parent = box
			local gui = Instance.new("SurfaceGui")
			gui.Face = Enum.NormalId.Back -- the side that looks at the pilot
			gui.SizingMode = Enum.SurfaceGuiSizingMode.FixedSize
			local fine = hud and 1024 or 2048 -- the big picture, in pixels
			gui.CanvasSize = Vector2.new((s.to.X - s.from.X) * fine, (s.to.Y - s.from.Y) * fine)
			gui.LightInfluence = 0
			gui.Brightness = hud and 2 or 1.3
			gui.Parent = p
			local frame = Instance.new("Frame")
			frame.Size = UDim2.fromScale(1, 1)
			frame.BackgroundColor3 = Color3.new(0, 0, 0)
			frame.BackgroundTransparency = hud and 1 or 0
			frame.BorderSizePixel = 0
			frame.ClipsDescendants = true
			frame.Parent = gui
			local image = Instance.new("ImageLabel")
			image.BackgroundTransparency = 1
			image.Size = UDim2.fromOffset(fine, fine) -- only its own piece of the picture shows in the frame
			image.Position = UDim2.fromOffset(-s.from.X * fine, -s.from.Y * fine)
			image.Image = id
			image.Parent = frame
			lit = lit + 1
		end
	end
	if lit > 0 and found.Fx_HUD and found.HUD_Symbols then
		found.HUD_Symbols.Transparency = 1 -- the picture does it now
	end
	box.Parent = parent
	return lit
end

-- glass is clear
function Jet.Look(found)
	for name, p in pairs(found) do
		if name:sub(1, 5) == "Glass" then
			p.Material = Enum.Material.SmoothPlastic
			p.Transparency = name == "Glass_HUD" and 0.93 or 0.86
			p.Color = name == "Glass_HUD" and Color3.fromRGB(150, 200, 180) or Color3.fromRGB(150, 145, 120)
			p.Reflectance = 0.04
			p.CastShadow = false
		elseif name:sub(1, 3) == "Fx_" then
			p.Transparency = 1 -- the effects only need its picture
			p.CastShadow = false
		elseif name == "Cockpit_Screens" or name == "HUD_Symbols" then
			p.CastShadow = false
		end
	end
end

return Jet
