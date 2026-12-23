-- made by scripts/export_game.py, do not edit. Sizes and centres in studs, in the space of the bone that carries the part.
return {
	Parts = {
		["DE_Trigger"] = { bone = "Trigger", size = { 0.08846, 0.26832, 0.15184 }, center = { 0.00000, -0.47892, 0.08364 } },
		["DE_SlideStop"] = { bone = "BoltCatch", size = { 0.07308, 0.09250, 0.41175 }, center = { -0.14231, -0.31408, 0.27962 } },
		["DE_Slide"] = { bone = "Bolt", size = { 0.35769, 0.43658, 2.09327 }, center = { 0.00000, -0.03075, -0.16779 } },
		["DE_MagRelease"] = { bone = "MagRelease", size = { 0.04712, 0.06346, 0.06346 }, center = { -0.06202, -0.58405, 0.18047 } },
		["DE_Magazine"] = { bone = "Mag", size = { 0.24615, 1.20464, 0.60773 }, center = { 0.00000, -0.71676, 0.47545 } },
		["DE_Hammer"] = { bone = "Hammer", size = { 0.07500, 0.34410, 0.16197 }, center = { 0.00000, -0.13841, 0.85796 } },
		["DE_Grip"] = { bone = "Gun", size = { 0.33393, 0.92682, 0.68650 }, center = { 0.00000, -0.72864, 0.58569 } },
		["DE_Frame"] = { bone = "Gun", size = { 0.30385, 1.03803, 2.46237 }, center = { 0.00000, -0.75160, -0.10234 } },
		["DE_Barrel"] = { bone = "Gun", size = { 0.30571, 0.47592, 1.49423 }, center = { 0.00000, -0.03031, -0.76250 } },
		["Right Arm"] = { bone = "Right Arm", size = { 1.00000, 1.00000, 2.00000 }, center = { 0.00000, 0.00000, -1.00000 } },
		["Left Arm"] = { bone = "Left Arm", size = { 1.00000, 1.00000, 2.00000 }, center = { 0.00000, 0.00000, -1.00000 } },
	},
	Muzzle = { 0.00000, 0.00000, -1.54808 },
	Grip = { 0.00000, -0.59615, 0.50000 }, -- the hand the gun turns around
	Port = { 0.05769, 0.13462, -0.11538 }, -- where the empty cases come out
	Case = { 0.1338, 0.3166 },
	Aim = { 0.00000, 0.01200, -0.99993 }, -- the line over the sights
	Effect = { -- what a shot gives off, the same numbers as in Blender
		front = 3.077, light = 4.5, smoke = 8, portSmoke = 2, sparks = { 9, 18 }, wisps = 9, cover = 0.85,
		jets = {
			{ at = { 0.00000, 0.00000, 0.00000 }, way = { 0.00000, 0.00000, -1.00000 }, size = 5.385 },
			{ at = { -0.12500, 0.11538, 0.15385 }, way = { -0.49827, 0.83045, -0.24914 }, size = 2.212 },
			{ at = { 0.12500, 0.11538, 0.15385 }, way = { 0.49827, 0.83045, -0.24914 }, size = 2.212 },
		},
	},
	Loose = { -- parts with some play: studs, degrees, turning point, direction
		Mag = { 0.0048, 0.25, { 0.00000, -0.75000, 0.50000 }, { 0, -1, 0 } },
	},
}
