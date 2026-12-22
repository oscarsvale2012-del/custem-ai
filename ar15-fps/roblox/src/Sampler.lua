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
