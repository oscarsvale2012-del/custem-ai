-- Reads the animation clips and blends them. Plain numbers only: a pose is { [bone] = {x, y, z, qx, qy, qz, qw} }.
local Sampler = {}

local function decode(text)
	local out, n = {}, 0
	for v in string.gmatch(text, "-?%d+") do
		n = n + 1
		out[n] = tonumber(v) / 100000
	end
	return out
end

-- raw = { fps, frames, loop, events, bones = { [name] = "x,y,z,qx,qy,qz,qw,..." } }
function Sampler.load(raw)
	local clip = { fps = raw.fps, frames = raw.frames, loop = raw.loop, events = raw.events, bones = {} }
	clip.duration = (raw.frames - 1) / raw.fps
	for name, text in pairs(raw.bones) do
		clip.bones[name] = decode(text)
	end
	return clip
end

local function lerpInto(out, a, i, b, j, t)
	local s = 1 - t
	local dot = a[i + 4] * b[j + 4] + a[i + 5] * b[j + 5] + a[i + 6] * b[j + 6] + a[i + 7] * b[j + 7]
	local u = dot < 0 and -t or t
	for k = 1, 3 do
		out[k] = a[i + k] * s + b[j + k] * t
	end
	local n = 0
	for k = 4, 7 do
		local v = a[i + k] * s + b[j + k] * u
		out[k] = v
		n = n + v * v
	end
	n = 1 / math.sqrt(n)
	for k = 4, 7 do
		out[k] = out[k] * n
	end
	return out
end

-- a smooth curve through four pictures of the clip (Catmull-Rom): hands and gun flow instead of moving in small straight pieces
local function curveInto(out, d, a, b, c, e, t)
	local t2, t3 = t * t, t * t * t
	local wa, wb, wc, we = (2 * t2 - t - t3) / 2, (3 * t3 - 5 * t2 + 2) / 2, (4 * t2 - 3 * t3 + t) / 2, (t3 - t2) / 2
	for k = 1, 3 do
		out[k] = d[a + k] * wa + d[b + k] * wb + d[c + k] * wc + d[e + k] * we
	end
	local function side(i) -- the same turn can be written in two ways: take the one next to b
		return d[i + 4] * d[b + 4] + d[i + 5] * d[b + 5] + d[i + 6] * d[b + 6] + d[i + 7] * d[b + 7] < 0 and -1 or 1
	end
	wa, wc, we = wa * side(a), wc * side(c), we * side(e)
	local n = 0
	for k = 4, 7 do
		local v = d[a + k] * wa + d[b + k] * wb + d[c + k] * wc + d[e + k] * we
		out[k] = v
		n = n + v * v
	end
	n = 1 / math.sqrt(n)
	for k = 4, 7 do
		out[k] = out[k] * n
	end
	return out
end

local FLOWS = { Gun = true, ["Left Arm"] = true, ["Right Arm"] = true, CameraBone = true } -- the rest are machine parts that hit hard stops

function Sampler.sample(clip, time)
	if clip.loop then
		time = time % clip.duration
	else
		time = math.max(0, math.min(clip.duration, time))
	end
	local f = time * clip.fps
	local last = clip.frames - 1
	local i = math.min(math.floor(f), last - 1)
	local before, after = i - 1, i + 2
	if before < 0 then
		before = clip.loop and last - 1 or 0
	end
	if after > last then
		after = clip.loop and 1 or last
	end
	local pose = {}
	for name, data in pairs(clip.bones) do
		if FLOWS[name] then
			pose[name] = curveInto({}, data, before * 7, i * 7, (i + 1) * 7, after * 7, f - i)
		else
			pose[name] = lerpInto({}, data, i * 7, data, (i + 1) * 7, f - i)
		end
	end
	return pose
end

local REST = { 0, 0, 0, 0, 0, 0, 1 }

-- a mixed towards b by t (0..1); a bone that is missing in one of them is at rest there
function Sampler.mix(a, b, t)
	if t <= 0 then
		return a
	elseif t >= 1 then
		return b
	end
	local out = {}
	for name, v in pairs(a) do
		out[name] = lerpInto({}, v, 0, b[name] or REST, 0, t)
	end
	for name, v in pairs(b) do
		if not a[name] then
			out[name] = lerpInto({}, REST, 0, v, 0, t)
		end
	end
	return out
end

------------------------------------------------------------------ recoil
-- out = a * b, for two transforms written as seven numbers; i and j say where they start
local function compose(out, a, i, b, j)
	local ax, ay, az, aw = a[i + 4], a[i + 5], a[i + 6], a[i + 7]
	local bx, by, bz, bw = b[j + 4], b[j + 5], b[j + 6], b[j + 7]
	local x, y, z = b[j + 1], b[j + 2], b[j + 3]
	local tx, ty, tz = 2 * (ay * z - az * y), 2 * (az * x - ax * z), 2 * (ax * y - ay * x)
	out[1] = a[i + 1] + x + aw * tx + ay * tz - az * ty
	out[2] = a[i + 2] + y + aw * ty + az * tx - ax * tz
	out[3] = a[i + 3] + z + aw * tz + ax * ty - ay * tx
	out[4] = aw * bx + ax * bw + ay * bz - az * by
	out[5] = aw * by - ax * bz + ay * bw + az * bx
	out[6] = aw * bz + ax * by - ay * bx + az * bw
	out[7] = aw * bw - ax * bx - ay * by - az * bz
	return out
end

local function inverse(a, i)
	local x, y, z = a[i + 1], a[i + 2], a[i + 3]
	local r = { 0, 0, 0, -a[i + 4], -a[i + 5], -a[i + 6], a[i + 7] }
	return compose({}, r, 0, { -x, -y, -z, 0, 0, 0, 1 }, 0)
end

local BODY = { "Gun", "Left Arm", "Right Arm", "CameraBone" }

-- turns a firing animation into the movement it adds, so that it can go on top of any other pose
function Sampler.recoil(clip)
	local out = { fps = clip.fps, frames = clip.frames, duration = clip.duration, loop = false, bones = {} }
	for name, data in pairs(clip.bones) do
		out.bones[name] = data
	end
	for _, name in ipairs(BODY) do
		local data, moved = clip.bones[name], {}
		local rest = inverse(data, 0)
		for f = 0, clip.frames - 1 do
			for _, v in ipairs(compose({}, data, f * 7, rest, 0)) do
				table.insert(moved, v)
			end
		end
		out.bones[name] = moved
	end
	local gun = out.bones.Gun
	out.peak = 0
	for f = 0, clip.frames - 1 do
		out.peak = math.max(out.peak, math.sqrt(gun[f * 7 + 4] ^ 2 + gun[f * 7 + 5] ^ 2 + gun[f * 7 + 6] ^ 2))
	end
	return out
end

local function copy(pose)
	local out = {}
	for name, v in pairs(pose) do
		out[name] = v
	end
	return out
end

local function travel(v)
	return v and math.abs(v[1]) + math.abs(v[2]) + math.abs(v[3]) + math.abs(v[4]) + math.abs(v[5]) + math.abs(v[6]) or 0
end

-- adds one shot to a pose. strength: 1 = as animated. twist, tilt: small extra turn (radians) that makes every round different
function Sampler.kick(pose, recoil, time, strength, twist, tilt)
	local shot = Sampler.sample(recoil, time)
	local out = copy(pose)
	local g = shot.Gun
	local rise = math.sqrt(g[4] ^ 2 + g[5] ^ 2 + g[6] ^ 2) / recoil.peak
	local n = 1 / math.sqrt(1 + (twist * rise / 2) ^ 2 + (tilt * rise / 2) ^ 2)
	local turn = { 0, 0, 0, 0, twist * rise / 2 * n, tilt * rise / 2 * n, n }
	local p = pose.Gun
	local extra = compose({}, compose({}, { p[1], p[2], p[3], 0, 0, 0, 1 }, 0, turn, 0), 0, { -p[1], -p[2], -p[3], 0, 0, 0, 1 }, 0)
	for name, v in pairs(shot) do
		if name == "Gun" or name == "Left Arm" or name == "Right Arm" or name == "CameraBone" then
			local d = {}
			for k = 1, 6 do
				d[k] = v[k] * strength
			end
			d[7] = math.sqrt(math.max(0, 1 - d[4] ^ 2 - d[5] ^ 2 - d[6] ^ 2))
			local moved = compose({}, d, 0, pose[name] or REST, 0)
			out[name] = name == "CameraBone" and moved or compose({}, extra, 0, moved, 0)
		elseif travel(v) > travel(pose[name]) then -- slide, hammer, trigger: whoever has moved them further
			out[name] = v
		end
	end
	return out
end

------------------------------------------------------------------ changing from one movement to the next
-- Nothing is faded. The new movement starts at once, and what was different at that moment (place, turn and speed) dies away like a damped spring.
-- So the hands never stop, jump or slide between two animations.
local HANDS = { "Gun", "Left Arm", "Right Arm", "CameraBone" }

-- what turns pose b into pose a, for one bone: { x, y, z, rx, ry, rz }
local function apart(a, b)
	local x, y, z, w = -b[4], -b[5], -b[6], b[7]
	local ax, ay, az, aw = a[4], a[5], a[6], a[7]
	local qx, qy, qz, qw = aw * x + ax * w + ay * z - az * y, aw * y - ax * z + ay * w + az * x, aw * z + ax * y - ay * x + az * w, aw * w - ax * x - ay * y - az * z
	if qw < 0 then
		qx, qy, qz, qw = -qx, -qy, -qz, -qw
	end
	local s = math.sqrt(qx * qx + qy * qy + qz * qz)
	local k = s > 1e-9 and 2 * math.asin(math.min(1, s)) / s or 2
	return { a[1] - b[1], a[2] - b[2], a[3] - b[3], qx * k, qy * k, qz * k }
end

-- was, wasBefore: the last two poses that were shown, dt apart. now, soon: the new movement at this moment and h later
function Sampler.carry(was, wasBefore, dt, now, soon, h)
	local rest = {}
	for _, name in ipairs(HANDS) do
		local a, b = was[name] or REST, now[name] or REST
		local gap = apart(a, b)
		local v1 = wasBefore and apart(a, wasBefore[name] or REST) or { 0, 0, 0, 0, 0, 0 }
		local v2 = apart(soon[name] or REST, b)
		for k = 1, 6 do
			local most = k <= 3 and 30 or 14 -- studs or radians per second: nobody is faster than that
			gap[6 + k] = math.max(-most, math.min(most, (wasBefore and v1[k] / dt or 0) - v2[k] / h))
			gap[k] = gap[k] + v2[k] / h * dt -- `was` is one frame old: compare it with where the new movement was then
		end
		rest[name] = gap
	end
	return rest
end

-- adds what is left of the old movement. speed: how fast it dies away (1/s). Returns the pose, and false when nothing is left
function Sampler.settle(pose, rest, speed, dt)
	local out, left = {}, false
	for name, v in pairs(pose) do
		out[name] = v
	end
	local e = math.exp(-speed * dt)
	for name, r in pairs(rest) do
		for k = 1, 6 do
			local x, v = r[k], r[6 + k]
			local j = v + speed * x
			r[k], r[6 + k] = (x + j * dt) * e, (v - speed * j * dt) * e
			left = left or math.abs(r[k]) > 2e-5 or math.abs(r[6 + k]) > 1e-3
		end
		local p = pose[name] or REST
		local angle = math.sqrt(r[4] ^ 2 + r[5] ^ 2 + r[6] ^ 2)
		local s = angle > 1e-9 and math.sin(angle / 2) / angle or 0.5
		local turned = compose({}, { 0, 0, 0, r[4] * s, r[5] * s, r[6] * s, math.cos(angle / 2) }, 0, { 0, 0, 0, p[4], p[5], p[6], p[7] }, 0)
		turned[1], turned[2], turned[3] = p[1] + r[1], p[2] + r[2], p[3] + r[3]
		out[name] = turned
	end
	return out, left
end

-- the moment of a clip (not later than `limit` seconds) where the gun is closest to where it is now
function Sampler.nearest(clip, pose, limit)
	local data, best, at = clip.bones.Gun, math.huge, 0
	for f = 0, math.min(clip.frames - 1, math.floor(limit * clip.fps)) do
		local d = apart(pose.Gun, { data[f * 7 + 1], data[f * 7 + 2], data[f * 7 + 3], data[f * 7 + 4], data[f * 7 + 5], data[f * 7 + 6], data[f * 7 + 7] })
		local far = d[1] ^ 2 + d[2] ^ 2 + d[3] ^ 2 + d[4] ^ 2 + d[5] ^ 2 + d[6] ^ 2
		if far < best * 0.98 then
			best, at = far, f / clip.fps
		end
	end
	return at
end

-- how far the shots push the aim itself. c = { up, side, upGoal, sideGoal, upLasting, sideLasting }. rise: how fast (1/s), fade: seconds until it is back.
-- Returns the change in this frame.
function Sampler.climb(c, dt, rise, fade)
	local up, side = c[1], c[2]
	local left = math.min(dt, 0.5)
	while left > 0 do
		local h = math.min(left, 1 / 240)
		c[1] = c[1] + (c[3] + c[5] - c[1]) * (1 - math.exp(-rise * h))
		c[2] = c[2] + (c[4] + c[6] - c[2]) * (1 - math.exp(-rise * h))
		local less = math.exp(-h / fade)
		c[3], c[4] = c[3] * less, c[4] * less
		left = left - h
	end
	return c[1] - up, c[2] - side
end

-- spring that follows a moving goal: s = {x, v}
function Sampler.spring(s, goal, freq, damping, dt)
	local w = 2 * math.pi * freq
	local left = math.min(dt, 0.1)
	while left > 0 do
		local h = math.min(left, 1 / 240)
		s[2] = s[2] + (w * w * (goal - s[1]) - 2 * damping * w * s[2]) * h
		s[1] = s[1] + s[2] * h
		left = left - h
	end
	return s[1]
end

return Sampler
