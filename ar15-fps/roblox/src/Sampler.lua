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

function Sampler.sample(clip, time)
	if clip.loop then
		time = time % clip.duration
	else
		time = math.max(0, math.min(clip.duration, time))
	end
	local f = time * clip.fps
	local i = math.min(math.floor(f), clip.frames - 2)
	local pose = {}
	for name, data in pairs(clip.bones) do
		pose[name] = lerpInto({}, data, i * 7, data, (i + 1) * 7, f - i)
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

-- how far the shots push the aim itself. c = { up, side, upGoal, sideGoal, upLasting, sideLasting }. Returns the change in this frame.
function Sampler.climb(c, dt)
	local up, side = c[1], c[2]
	local left = math.min(dt, 0.5)
	while left > 0 do
		local h = math.min(left, 1 / 240)
		c[1] = c[1] + (c[3] + c[5] - c[1]) * (1 - math.exp(-24 * h))
		c[2] = c[2] + (c[4] + c[6] - c[2]) * (1 - math.exp(-24 * h))
		local fade = math.exp(-h / 0.55)
		c[3], c[4] = c[3] * fade, c[4] * fade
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
