-- Breaks a pane into shards around the point that was hit. Only sums, no parts: the same number gives the same shards on every screen.
local Glass = {}

local function clip(poly, axis, limit, sign) -- keep the side where sign * coordinate <= limit
	local out, n = {}, #poly
	for i = 1, n do
		local a, b = poly[i], poly[i % n + 1]
		local da, db = sign * a[axis] - limit, sign * b[axis] - limit
		if da <= 0 then
			table.insert(out, a)
		end
		if (da < 0 and db > 0) or (da > 0 and db < 0) then
			local t = da / (da - db)
			table.insert(out, { a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t })
		end
	end
	return out
end

local function area(poly)
	local s = 0
	for i = 2, #poly - 1 do
		s = s + (poly[i][1] - poly[1][1]) * (poly[i + 1][2] - poly[1][2]) - (poly[i + 1][1] - poly[1][1]) * (poly[i][2] - poly[1][2])
	end
	return s / 2
end

-- width and height of the pane, the point that was hit (0, 0 = middle), a number that decides the pattern, the most shards allowed
-- returns shards: { points = {{x, y}, ...}, x, y (middle), area, away (from the hit), rim (touches the frame) }
function Glass.fracture(width, height, px, py, seed, most)
	local random = Random.new(seed)
	local reach = 2 * (width + height)
	local spokes = math.max(7, math.min(13, math.floor(most / 7)))
	local rings = { 0, 0.24, 0.9, 2.2, reach }
	local angle, radius = {}, {}
	local turn = random:NextNumber(0, 6.28)
	for i = 1, spokes do
		angle[i] = turn + (i + random:NextNumber(-0.32, 0.32)) * 2 * math.pi / spokes
		radius[i] = {}
		for j = 2, #rings do
			radius[i][j] = j == #rings and reach or rings[j] * random:NextNumber(0.74, 1.28)
		end
	end
	local function point(i, j)
		i = (i - 1) % spokes + 1
		if j == 1 then
			return { px, py }
		end
		local bend = j == #rings and 0 or 0.05 * math.sin(i * 7.3 + j * 2.1)
		return { px + math.cos(angle[i] + bend) * radius[i][j], py + math.sin(angle[i] + bend) * radius[i][j] }
	end
	local shards = {}
	local function add(...)
		local poly = { ... }
		for _, cut in ipairs({ { 1, width / 2, 1 }, { 1, width / 2, -1 }, { 2, height / 2, 1 }, { 2, height / 2, -1 } }) do
			poly = clip(poly, cut[1], cut[2], cut[3])
			if #poly < 3 then
				return
			end
		end
		local a = math.abs(area(poly))
		if a < 0.0004 then
			return
		end
		local x, y, rim = 0, 0, false
		for _, p in ipairs(poly) do
			x, y = x + p[1] / #poly, y + p[2] / #poly
			rim = rim or math.abs(p[1]) > width / 2 - 0.001 or math.abs(p[2]) > height / 2 - 0.001
		end
		table.insert(shards, { points = poly, x = x, y = y, area = a, away = math.sqrt((x - px) ^ 2 + (y - py) ^ 2), rim = rim })
	end
	for i = 1, spokes do
		add(point(i, 1), point(i, 2), point(i + 1, 2))
		for j = 2, #rings - 1 do
			local a, b, c, d = point(i, j), point(i + 1, j), point(i + 1, j + 1), point(i, j + 1)
			if random:NextNumber() < 0.5 then
				add(a, b, c)
				add(a, c, d)
			else
				add(a, b, d)
				add(b, c, d)
			end
		end
	end
	return shards
end

-- a flat triangle is two wedges back to back. a, b, c = corners in the plane of the pane. Returns { size, cframe } twice
function Glass.wedges(a, b, c, thick)
	local A, B, C = Vector3.new(a[1], a[2], 0), Vector3.new(b[1], b[2], 0), Vector3.new(c[1], c[2], 0)
	local ab, bc, ca = (B - A).Magnitude, (C - B).Magnitude, (A - C).Magnitude
	if ab >= bc and ab >= ca then -- the longest side goes to the bottom
		A, B, C = A, B, C
	elseif bc >= ca then
		A, B, C = B, C, A
	else
		A, B, C = C, A, B
	end
	local base = B - A
	local along = base.Unit
	local foot = (C - A):Dot(along)
	local up = C - (A + along * foot)
	local tall = up.Magnitude
	if tall < 0.004 then
		return {}
	end
	up = up.Unit
	local out = {}
	for _, side in ipairs({ { A, foot, along }, { B, base.Magnitude - foot, along * -1 } }) do
		local wide, way = side[2], side[3]
		if wide > 0.004 then
			-- a wedge is high at its back (+z) and runs out to nothing at its front (-z)
			local middle = side[1] + way * (wide / 2) + up * (tall / 2)
			table.insert(out, { Vector3.new(thick, tall, wide), CFrame.fromMatrix(middle, up:Cross(way), up, way) })
		end
	end
	return out
end

-- the plane of a pane: which way is wide, which way is up, whatever side of the part is the thin one
function Glass.frame(pane)
	local s = pane.Size
	if s.X <= s.Y and s.X <= s.Z then
		return pane.CFrame * CFrame.Angles(0, math.pi / 2, 0), s.Z, s.Y, s.X
	elseif s.Y <= s.Z then
		return pane.CFrame * CFrame.Angles(-math.pi / 2, 0, 0), s.X, s.Z, s.Y
	end
	return pane.CFrame, s.X, s.Y, s.Z
end

return Glass
