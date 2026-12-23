-- The seat of the jet and the guns are made for R6. If the game is still set to R15, everybody gets an R6 body with the same look.
-- (Better: Studio > Avatar settings > R6. Then this script has nothing to do.)
local Players = game:GetService("Players")

local function change(player, character)
	local humanoid = character:WaitForChild("Humanoid", 10)
	if not humanoid or humanoid.RigType == Enum.HumanoidRigType.R6 then
		return
	end
	if not character:FindFirstChild("HumanoidRootPart") then
		character:WaitForChild("HumanoidRootPart", 10)
	end
	local ok, body = pcall(function()
		local look = Players:GetHumanoidDescriptionFromUserId(math.max(player.UserId, 1))
		return Players:CreateHumanoidModelFromDescription(look, Enum.HumanoidRigType.R6)
	end)
	if not ok or not body then
		warn("R6: could not change the body of " .. player.Name .. ": " .. tostring(body))
		return
	end
	if player.Character ~= character or not character.Parent then
		body:Destroy()
		return
	end
	body.Name = player.Name
	body:PivotTo(character:GetPivot())
	player.Character = body
	body.Parent = workspace
	character:Destroy()
end

local function join(player)
	player.CharacterAdded:Connect(function(character)
		change(player, character)
	end)
	if player.Character then
		change(player, player.Character)
	end
end
Players.PlayerAdded:Connect(join)
for _, player in ipairs(Players:GetPlayers()) do
	task.spawn(join, player)
end
