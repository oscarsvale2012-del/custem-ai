-- The world's side of the guns. Runs on the server: checks every shot, breaks glass and doors.
-- Any part in the Workspace with one of these names comes to life, wherever you put it and whatever size it has:
--   BreakableGlass   a pane that cracks and shatters
--   WoodenDoor       a door of boards that swings, gets holes and breaks into pieces (the hinges are on its left side)
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")
local PhysicsService = game:GetService("PhysicsService")
local RunService = game:GetService("RunService")
local Players = game:GetService("Players")
local Debris = game:GetService("Debris")

local folder = script.Parent:FindFirstChild("Ballistics") and script.Parent or ReplicatedStorage:WaitForChild("FPS_Guns")
if folder:GetAttribute("Running") then
	return -- the script is there twice
end
folder:SetAttribute("Running", true)
local Settings = require(folder:WaitForChild("Settings"))
local Art = require(folder:WaitForChild("Art"))
local Ballistics = require(folder:WaitForChild("Ballistics"))
local Glass = require(folder:WaitForChild("Glass"))
local Kit = require(folder:WaitForChild("Kit"))
local Fire = folder:WaitForChild("Fire") -- player -> server
local Effects = folder:WaitForChild("Effects") -- server -> everybody

pcall(function() -- shards and splinters do not trip anybody; doors do not jam in their frames
	for _, name in ipairs({ "FPS_Debris", "FPS_Door", "FPS_Body" }) do
		PhysicsService:RegisterCollisionGroup(name)
	end
	for _, pair in ipairs({ { "FPS_Debris", "FPS_Debris" }, { "FPS_Debris", "FPS_Body" }, { "FPS_Debris", "FPS_Door" }, { "FPS_Door", "FPS_Door" } }) do
		PhysicsService:CollisionGroupSetCollidable(pair[1], pair[2], false)
	end
	folder:SetAttribute("Groups", true)
end)
local function group(name)
	return folder:GetAttribute("Groups") and name or "Default"
end

------------------------------------------------------------------ put the imported models in their places
Art.collect(Settings.Models)
local missing = {}
local function piece(name)
	local part, place = Art.piece(name, Kit[name], Art.turn("World", Kit))
	if part then
		part.CanCollide, part.CanQuery, part.CanTouch = false, false, false
	else
		missing[name] = true
	end
	return part, place
end

local function named(name)
	local list = {}
	for _, d in ipairs(workspace:GetDescendants()) do
		if d.Name == name and d:IsA("BasePart") then
			table.insert(list, d)
		end
	end
	return list
end

local function dress()
	for _, model in ipairs(workspace:GetDescendants()) do
		local name = "W_" .. model.Name
		local spot = model:IsA("Model") and Kit[name] and model:FindFirstChild("Spot")
		if spot then
			local part, place = piece(name)
			if part then
				part.Anchored = true
				part.CastShadow = true
				part.CFrame = spot.CFrame * place
				for _, plain in ipairs(model:GetChildren()) do -- the plain blocks stay as walls for bullets and feet, but nobody sees them
					if plain:IsA("BasePart") then
						plain.Transparency = 1
						plain.CastShadow = false
					end
				end
				part.Parent = model
			end
		end
	end
end
dress()

------------------------------------------------------------------ glass
local panes = {}
for _, pane in ipairs(named("BreakableGlass")) do
	pane.Anchored = true
	CollectionService:AddTag(pane, "BreakableGlass")
	panes[pane] = { hits = 0, transparency = pane.Transparency }
end

local function hitGlass(hit, direction, gun)
	local pane, state = hit.part, panes[hit.part]
	if not state then
		return
	end
	local frame, width, height = Glass.frame(pane)
	local at = frame:PointToObjectSpace(hit.position)
	local x, y = math.max(-width / 2, math.min(width / 2, at.X)), math.max(-height / 2, math.min(height / 2, at.Y))
	state.hits = state.hits + (gun.Damage >= 60 and 2 or 1) * hit.power
	if not state.seed then
		state.seed = math.random(1, 1000000)
		pane:SetAttribute("X", x)
		pane:SetAttribute("Y", y)
		pane:SetAttribute("Seed", state.seed)
	end
	local broken = state.hits >= Settings.GlassHits - 0.35
	Effects:FireAllClients("glass", pane, x, y, state.seed, broken, direction, hit.power)
	if broken then
		pane:SetAttribute("Broken", true)
		pane.CanCollide, pane.CanQuery, pane.Transparency = false, false, 1
		if Settings.RepairAfter > 0 then
			task.delay(Settings.RepairAfter, function()
				if pane.Parent then
					state.hits, state.seed = 0, nil
					for _, name in ipairs({ "X", "Y", "Seed", "Broken" }) do
						pane:SetAttribute(name, nil)
					end
					pane.CanCollide, pane.CanQuery, pane.Transparency = true, true, state.transparency
					Effects:FireAllClients("repair", pane)
				end
			end)
		end
	end
end

------------------------------------------------------------------ doors
local BOARD = PhysicalProperties.new(1.2, 0.6, 0.2)
local doors = {}

local function buildDoor(spot)
	local size = spot.Size
	local scale = Vector3.new(size.X / 4.2, size.Y / 7, size.Z / 0.22)
	local hinge = spot.CFrame * CFrame.new(-size.X / 2, -size.Y / 2, 0)
	local model = Instance.new("Model")
	model.Name = "Door"
	local door = { model = model, pieces = {}, spot = spot, hinge = hinge, size = size }
	local function block(name, anchored)
		local p = Instance.new("Part")
		p.Name = name
		p.Size = Vector3.new(0.2, size.Y, 0.2)
		p.CFrame = hinge * CFrame.new(0, size.Y / 2, 0)
		p.Transparency = 1
		p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = false, false, false, false
		p.Anchored = anchored
		p.Parent = model
		local a = Instance.new("Attachment")
		a.CFrame = CFrame.Angles(0, 0, math.pi / 2) -- the axis of a hinge is the x of its attachments: turned upright
		a.Parent = p
		return p, a
	end
	local post, a0 = block("Post", true)
	local root, a1 = block("Root", false)
	root.CustomPhysicalProperties = BOARD
	door.root = root
	local function board(part, place, name, center, half)
		part.Name = name
		local s = (place - place.Position):Inverse() * scale -- the mesh may lie on its side, see Art.turn
		part.Size = part.Size * Vector3.new(math.abs(s.X), math.abs(s.Y), math.abs(s.Z))
		part.CFrame = hinge * CFrame.new(place.Position * scale) * (place - place.Position)
		part.Anchored = false
		part.CustomPhysicalProperties = BOARD
		part.CollisionGroup = group("FPS_Door")
		part.CanTouch, part.CastShadow = false, true
		part.Parent = model
		local weld = Instance.new("WeldConstraint")
		weld.Part0, weld.Part1 = root, part
		weld.Parent = part
		door.pieces[part] = { health = 100 * Settings.DoorStrength, weld = weld, center = center, half = half }
		return door.pieces[part]
	end
	for name, info in pairs(Kit) do
		if string.find(name, "^W_Door_%d") then
			local center, half = Vector3.new(info.center[1], info.center[2], info.center[3]), Vector3.new(info.size[1], info.size[2], info.size[3]) * 0.5
			local part, place = piece(name)
			if not part then -- not imported: plain boards
				part = Instance.new("Part")
				part.Size = Vector3.new(info.size[1] - 0.02, info.size[2] - 0.3, 0.22)
				part.Material = Enum.Material.WoodPlanks
				part.Color = Color3.fromRGB(118, 88, 60)
				place = CFrame.new(center.X, center.Y, 0)
			end
			local b = board(part, place, name, center, half)
			b.holds = center.X < 0.7 and (math.abs(center.Y - 1.2) < half.Y or math.abs(center.Y - 5.9) < half.Y)
			part.CanCollide, part.CanQuery = true, true
		end
	end
	local iron, place = piece("W_DoorIron")
	if iron then
		local b = board(iron, place, "Handle", Vector3.new(3.54, 3.39, 0), Vector3.new(0.3, 0.3, 0.3))
		b.iron = true
	end
	-- which boards hold which?
	for p, a in pairs(door.pieces) do
		a.next = {}
		for q, b in pairs(door.pieces) do
			local d, reach = a.center - b.center, a.half + b.half
			if p ~= q and math.abs(d.X) < reach.X + 0.05 and math.abs(d.Y) < reach.Y - 0.05 then
				table.insert(a.next, q)
			end
		end
	end
	local swing = Instance.new("HingeConstraint")
	swing.Attachment0, swing.Attachment1 = a0, a1
	swing.LimitsEnabled = true
	swing.LowerAngle, swing.UpperAngle, swing.Restitution = -108, 108, 0.25
	swing.ActuatorType = Enum.ActuatorType.Motor -- a motor that wants to stand still = rust in the hinges
	swing.AngularVelocity = 0
	swing.MotorMaxAcceleration = 500
	swing.MotorMaxTorque = 34 * scale.X * scale.X * scale.Y
	swing.Parent = root
	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText, prompt.ObjectText = "Open / close", "Door"
	prompt.HoldDuration, prompt.MaxActivationDistance, prompt.RequiresLineOfSight = 0, 9, false
	local handle = Instance.new("Attachment")
	handle.CFrame = CFrame.new(size.X * 0.85, 0, 0)
	handle.Parent = root
	prompt.Parent = handle
	door.move = 0
	prompt.Triggered:Connect(function(player)
		local character = player.Character
		local body = character and character:FindFirstChild("HumanoidRootPart")
		if not body then
			return
		end
		door.move = door.move + 1
		local mine = door.move
		local function angle() -- 0 = closed, positive = swung to the back
			local x = hinge:VectorToObjectSpace(root.CFrame.RightVector)
			return math.atan2(-x.Z, x.X)
		end
		local goal = 0
		if math.abs(angle()) < 0.3 then
			goal = hinge:PointToObjectSpace(body.Position).Z > 0 and 1.62 or -1.62 -- away from whoever opens it
		end
		local up, time = hinge.UpVector, 0
		while mine == door.move and root.Parent and time < 2 and math.abs(goal - angle()) > 0.03 do
			root.AssemblyAngularVelocity = up * math.max(-2.7, math.min(2.7, (goal - angle()) * 4))
			time = time + RunService.Heartbeat:Wait()
		end
	end)
	model.Parent = spot.Parent
	CollectionService:AddTag(model, "WoodenDoor")
	pcall(function()
		root:SetNetworkOwner(nil) -- so that every bullet pushes it the same way for everybody
	end)
	doors[model] = door
	return door
end

local function release(door, part, push)
	local b = door.pieces[part]
	if not b then
		return
	end
	door.pieces[part] = nil
	b.weld:Destroy()
	part.CollisionGroup = group("FPS_Debris")
	part.CanCollide = true
	part.CanQuery = false
	part:ApplyImpulse(push * part.AssemblyMass)
	part:ApplyAngularImpulse(Vector3.new(math.random() - 0.5, math.random() - 0.5, math.random() - 0.5) * part.AssemblyMass * 3)
	Debris:AddItem(part, 30)
end

-- everything that no longer hangs on the hinges comes down
local function loosen(door)
	local held, queue = {}, {}
	for p, b in pairs(door.pieces) do
		if b.holds then
			held[p] = true
			table.insert(queue, p)
		end
	end
	while #queue > 0 do
		for _, q in ipairs(door.pieces[table.remove(queue)].next) do
			if door.pieces[q] and not held[q] then
				held[q] = true
				if not door.pieces[q].iron then
					table.insert(queue, q)
				end
			end
		end
	end
	local fall = {}
	for p in pairs(door.pieces) do
		if not held[p] then
			table.insert(fall, p)
		end
	end
	return fall
end

local function hitDoor(hit, direction, gun)
	local door = doors[hit.owner]
	local b = door and door.pieces[hit.part]
	if not b then
		return
	end
	local cf = hit.part.CFrame
	local at, normal = cf:PointToObjectSpace(hit.position), cf:VectorToObjectSpace(hit.normal)
	local exit = hit.exit and cf:PointToObjectSpace(hit.exit)
	local exitNormal = hit.exitNormal and cf:VectorToObjectSpace(hit.exitNormal)
	hit.part:ApplyImpulseAtPosition(direction * (15 * gun.Push * hit.power), hit.position)
	b.health = b.health - gun.Damage * hit.power
	local broken = {}
	if b.health <= 0 and not b.iron then
		release(door, hit.part, direction * 14 + Vector3.new(0, 3, 0))
		table.insert(broken, hit.part)
		for _, p in ipairs(loosen(door)) do
			release(door, p, direction * 3)
			table.insert(broken, p)
		end
		if Settings.RepairAfter > 0 and not door.repair then
			door.repair = true
			task.delay(Settings.RepairAfter, function()
				doors[door.model] = nil
				door.model:Destroy()
				buildDoor(door.spot)
			end)
		end
	end
	Effects:FireAllClients("door", hit.part, at, normal, exit, exitNormal, direction, broken)
end

for _, spot in ipairs(named("WoodenDoor")) do
	spot.Transparency = 1
	spot.CanCollide, spot.CanQuery, spot.CanTouch, spot.CastShadow, spot.Anchored = false, false, false, false, true
	buildDoor(spot)
end

------------------------------------------------------------------ other players: only if Settings.HurtPlayers is on. They lose health, nothing is shown
local function hitPlayer(hit, gun)
	local humanoid = hit.owner:FindFirstChildOfClass("Humanoid")
	if not (humanoid and Settings.HurtPlayers) then
		return
	end
	local name = hit.part.Name
	local limb = string.find(name, "Arm") or string.find(name, "Leg") or string.find(name, "Hand") or string.find(name, "Foot")
	humanoid:TakeDamage(gun.Damage * hit.power * (name == "Head" and 4 or limb and 0.55 or 1))
end

------------------------------------------------------------------ shots
local last = {}
local function fine(v)
	return typeof(v) == "Vector3" and v.X == v.X and v.Y == v.Y and v.Z == v.Z and v.Magnitude < 1e6
end

Fire.OnServerEvent:Connect(function(player, origin, direction, name, covered)
	local gun = type(name) == "string" and Settings.Weapons[name]
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local head = character and character:FindFirstChild("Head")
	if not (gun and humanoid and head and humanoid.Health > 0 and fine(origin) and fine(direction) and direction.Magnitude > 0.5) then
		return
	end
	if (origin - head.Position).Magnitude > 12 then
		return
	end
	-- not faster than the gun can fire; a few rounds may arrive bunched together
	local now, l = os.clock(), last[player] or { time = 0, rounds = 0 }
	l.rounds = math.max(0, l.rounds - (now - l.time) * gun.RoundsPerMinute / 60 * 1.1)
	l.time = now
	last[player] = l
	if l.rounds > 5 then
		return
	end
	l.rounds = l.rounds + 1
	direction = direction.Unit
	Effects:FireAllClients("shot", player.UserId, name, covered == true, origin)
	for _, hit in ipairs(Ballistics.trace(origin, direction, Settings.Range, { character })) do
		if hit.kind == "glass" then
			hitGlass(hit, direction, gun)
		elseif hit.kind == "door" then
			hitDoor(hit, direction, gun)
		elseif hit.kind == "body" then
			hitPlayer(hit, gun)
		else
			Effects:FireAllClients("static", player.UserId, hit, direction)
		end
	end
end)

local function dressPlayer(character)
	for _, p in ipairs(character:GetDescendants()) do
		if p:IsA("BasePart") then
			p.CollisionGroup = group("FPS_Body")
		end
	end
end
local function join(player)
	player.CharacterAdded:Connect(dressPlayer)
	if player.Character then
		dressPlayer(player.Character)
	end
end
Players.PlayerAdded:Connect(join)
for _, player in ipairs(Players:GetPlayers()) do
	join(player)
end
Players.PlayerRemoving:Connect(function(player)
	last[player] = nil
end)

if next(missing) then
	warn("FPS_Guns: the 3D models are not imported yet, so you see plain blocks. In Studio: File > Import 3D > FPS_Models.glb")
end
