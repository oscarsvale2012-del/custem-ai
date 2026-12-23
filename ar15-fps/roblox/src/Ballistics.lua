-- Where does a bullet go? Used by the player's computer (to show the hole at once) and by the server (which decides).
local CollectionService = game:GetService("CollectionService")
local Ballistics = {}

local MATERIAL = {
	Wood = "wood", WoodPlanks = "wood",
	Metal = "metal", DiamondPlate = "metal", CorrodedMetal = "metal", Foil = "metal",
	Grass = "dirt", LeafyGrass = "dirt", Ground = "dirt", Mud = "dirt", Sand = "dirt", Snow = "dirt",
	Fabric = "cloth", Cardboard = "cloth", Carpet = "cloth",
}
-- how much of its force a bullet keeps on the other side
local KEEP = { glass = 0.95, door = 0.75, wood = 0.65, body = 0.5, cloth = 0.8 }
local THICK = { glass = 2, door = 2, wood = 1.7, body = 3, cloth = 1.5 }
Ballistics.STATIC = { concrete = true, wood = true, metal = true, dirt = true, cloth = true }

local function above(part, test)
	local at = part
	while at and at ~= workspace do
		if test(at) then
			return at
		end
		at = at.Parent
	end
	return nil
end

function Ballistics.kind(part)
	if CollectionService:HasTag(part, "BreakableGlass") then
		return "glass", part
	end
	local door = above(part, function(o)
		return CollectionService:HasTag(o, "WoodenDoor")
	end)
	if door then
		return "door", door
	end
	local body = above(part, function(o)
		return o:IsA("Model") and o:FindFirstChildOfClass("Humanoid") ~= nil
	end)
	if body then
		return "body", body
	end
	return MATERIAL[part.Material.Name] or "concrete", nil
end

-- returns a list of { kind, part, owner, position, normal, power, exit, exitNormal }
function Ballistics.trace(origin, direction, range, ignore)
	local hits, power, from, left = {}, 1, origin, range
	local skip = { table.unpack(ignore) }
	local seen = {}
	for _ = 1, 8 do
		local params = RaycastParams.new()
		params.FilterType = Enum.RaycastFilterType.Exclude
		params.FilterDescendantsInstances = skip
		params.IgnoreWater = true
		local hit = workspace:Raycast(from, direction * left, params)
		if not hit then
			break
		end
		local kind, owner = Ballistics.kind(hit.Instance)
		local record = { kind = kind, part = hit.Instance, owner = owner, position = hit.Position, normal = hit.Normal, power = power }
		if KEEP[kind] then -- does it come out again? look back from behind
			local only = RaycastParams.new()
			only.FilterType = Enum.RaycastFilterType.Include
			only.FilterDescendantsInstances = { hit.Instance }
			local deep = THICK[kind] + 0.5
			local back = workspace:Raycast(hit.Position + direction * deep, direction * -deep, only)
			if back and (back.Position - hit.Position).Magnitude < THICK[kind] then
				record.exit, record.exitNormal = back.Position, back.Normal
			end
		end
		if not (owner and kind == "body" and seen[owner]) then -- one bullet hurts a body once
			table.insert(hits, record)
		end
		if owner then
			seen[owner] = true
		end
		if not record.exit or power < 0.2 then
			break
		end
		power = power * KEEP[kind]
		left = left - (hit.Position - from).Magnitude
		from = hit.Position
		table.insert(skip, owner or hit.Instance) -- glass, a whole door, a whole body
	end
	return hits
end

return Ballistics
