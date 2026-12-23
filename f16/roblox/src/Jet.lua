-- Fits the imported jet (F16_Models.glb) to the seat. It works for every size and every direction the importer can give it.
local Parts = require(script.Parent:WaitForChild("Parts"))

local Jet = {}

-- a frame made from three parts that are far away from each other: front, back and fin
local function frameOf(nose, tail, fin)
	local back = (tail - nose).Unit
	local up = fin - nose
	up = (up - back * up:Dot(back)).Unit
	return CFrame.fromMatrix(nose, up:Cross(back), up, back)
end

local function middle(find, list)
	local sum = Vector3.new(0, 0, 0)
	for _, name in ipairs(list) do
		local p = find(name)
		if not p then
			return nil
		end
		sum = sum + p
	end
	return sum / #list
end

local FRONT = { "Body_FrontL", "Body_FrontR" }
local BACK = { "Body_BackL", "Body_BackR" }
local FIN = { "Tail_FinL", "Tail_FinR" }

local function measure(find)
	local a, b, c = middle(find, FRONT), middle(find, BACK), middle(find, FIN)
	if not (a and b and c) then
		return nil
	end
	return frameOf(a, b, c), (b - a).Magnitude
end

-- the model that was imported, wherever it is
function Jet.Find(places)
	for _, place in ipairs(places) do
		for _, thing in ipairs(place:GetDescendants()) do
			if thing.Name == "Body_FrontL" and thing:IsA("BasePart") then
				local model = thing:FindFirstAncestorOfClass("Model")
				while model and model.Parent and model.Parent:IsA("Model") and model.Parent ~= place do
					model = model.Parent
				end
				return model
			end
		end
	end
	return nil
end

-- moves and scales the model so that the pilot's eye is exactly at `eye`
function Jet.Fit(model, eye)
	local found = {}
	for _, p in ipairs(model:GetDescendants()) do
		if p:IsA("BasePart") then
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
	local wanted, long = measure(plan)
	local now, size = measure(real)
	if not now then
		return nil
	end
	model:ScaleTo(model:GetScale() * long / size)
	now = measure(real)
	model:PivotTo(eye * wanted * now:Inverse() * model:GetPivot())
	return found
end

-- glass is clear, screens and the green HUD shine
function Jet.Look(found)
	for name, p in pairs(found) do
		if name:sub(1, 5) == "Glass" then
			p.Material = Enum.Material.SmoothPlastic
			p.Transparency = name == "Glass_HUD" and 0.93 or 0.86
			p.Color = name == "Glass_HUD" and Color3.fromRGB(150, 200, 180) or Color3.fromRGB(150, 145, 120)
			p.Reflectance = 0.04
			p.DoubleSided = true
			p.CastShadow = false
		elseif name == "Cockpit_Screens" or name == "HUD_Symbols" then
			p.DoubleSided = true
			p.CastShadow = false
			local skin = p:FindFirstChildOfClass("SurfaceAppearance")
			if skin then
				skin.EmissiveStrength = name == "HUD_Symbols" and 3 or 1.5
			end
		end
	end
end

return Jet
