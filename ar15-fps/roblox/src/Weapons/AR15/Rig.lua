-- made by scripts/export_game.py, do not edit. Sizes and centres in studs, in the space of the bone that carries the part.
return {
	Parts = {
		["AR15_Trigger"] = { bone = "Trigger", size = { 0.07115, 0.32252, 0.11154 }, center = { 0.00000, -0.59434, 1.08462 } },
		["AR15_Suppressor"] = { bone = "Suppressor", size = { 0.38077, 0.38077, 1.88462 }, center = { 0.00000, 0.00000, -4.71154 } },
		["AR15_SightGlass"] = { bone = "Gun", size = { 0.35096, 0.24543, 0.04720 }, center = { 0.00000, 0.64769, 0.34628 } },
		["AR15_Sight"] = { bone = "Gun", size = { 0.41346, 0.58750, 0.85657 }, center = { 0.00000, 0.50817, 0.67364 } },
		["AR15_Selector"] = { bone = "Selector", size = { 0.29327, 0.23173, 0.10000 }, center = { -0.01875, -0.28606, 1.41827 } },
		["AR15_Receiver"] = { bone = "Gun", size = { 0.50529, 1.07661, 3.76346 }, center = { 0.08149, -0.26427, 1.86827 } },
		["AR15_MagRelease"] = { bone = "MagRelease", size = { 0.30865, 0.15577, 0.14327 }, center = { 0.01106, -0.38558, 0.79760 } },
		["AR15_Magazine"] = { bone = "Mag", size = { 0.23462, 1.68963, 0.80381 }, center = { 0.00000, -0.96597, 0.32540 } },
		["AR15_Handguard"] = { bone = "Gun", size = { 0.45000, 0.59327, 3.82692 }, center = { 0.00000, -0.02260, -1.91346 } },
		["AR15_Furniture"] = { bone = "Gun", size = { 0.56196, 1.82075, 6.24416 }, center = { 0.00000, -0.77865, 0.78554 } },
		["AR15_Foregrip"] = { bone = "Foregrip", size = { 0.33846, 1.31643, 0.52446 }, center = { 0.00000, -0.95943, -2.18364 } },
		["AR15_FlashHider"] = { bone = "Gun", size = { 0.18462, 0.18462, 0.47692 }, center = { 0.00000, 0.00000, -3.99808 } },
		["AR15_DustCover"] = { bone = "DustCover", size = { 0.07741, 0.21398, 0.75000 }, center = { 0.18607, -0.16974, 0.50481 } },
		["AR15_ChargingHandle"] = { bone = "Charge", size = { 0.51250, 0.14231, 1.56731 }, center = { -0.00144, 0.17500, 1.05288 } },
		["AR15_BoltCatch"] = { bone = "BoltCatch", size = { 0.05385, 0.25865, 0.13940 }, center = { -0.17115, -0.23990, 0.74135 } },
		["AR15_Bolt"] = { bone = "Bolt", size = { 0.24038, 0.29327, 1.40385 }, center = { 0.00000, 0.02644, 0.91346 } },
		["Right Arm"] = { bone = "Right Arm", size = { 1.00000, 1.00000, 2.00000 }, center = { 0.00000, 0.00000, -1.00000 } },
		["Left Arm"] = { bone = "Left Arm", size = { 1.00000, 1.00000, 2.00000 }, center = { 0.00000, 0.00000, -1.00000 } },
	},
	Muzzle = { 0.00000, 0.00000, -5.69231 },
	Grip = { 0.00000, -0.38462, 1.44231 }, -- the hand the gun turns around
	Port = { 0.17308, -0.07692, 0.50000 }, -- where the empty cases come out
	Case = { 0.0923, 0.4279 },
	Aim = { 0.00000, 0.00000, -1.00000 }, -- the line over the sights
	Effect = { -- what a shot gives off, the same numbers as in Blender
		front = 1.923, light = 2.0, smoke = 4, portSmoke = 1, sparks = { 2, 6 }, wisps = 9, cover = 0.8,
		jets = {
			{ at = { 0.00000, 0.00000, 0.00000 }, way = { 0.00000, 0.00000, -1.00000 }, size = 3.269 },
		},
	},
	BareMuzzle = { 0.00000, 0.00000, -4.25577 },
	BareEffect = { -- what a shot gives off, the same numbers as in Blender
		front = 3.462, light = 4.2, smoke = 4, portSmoke = 1, sparks = { 6, 14 }, wisps = 6, cover = 0.62,
		jets = {
			{ at = { 0.00000, 0.00000, 0.09615 }, way = { 0.00000, 0.00000, -1.00000 }, size = 5.000 },
			{ at = { 0.03846, 0.03846, 0.17308 }, way = { 0.84029, 0.31511, -0.44115 }, size = 2.308 },
			{ at = { -0.03846, 0.03846, 0.17308 }, way = { -0.84029, 0.31511, -0.44115 }, size = 2.308 },
			{ at = { 0.00000, 0.05769, 0.17308 }, way = { 0.00000, 0.88379, -0.46789 }, size = 2.115 },
		},
	},
	Loose = { -- parts with some play: studs, degrees, turning point, direction
		Mag = { 0.0106, 0.55, { 0.00000, -0.76923, 0.43269 }, { 0, -1, 0 } },
		Foregrip = { 0.0000, 1.3, { 0.00000, -0.43750, -2.05769 }, { 0, 0, 0 } },
		Charge = { 0.0087, 0, { 0.00000, 0.18269, 1.77885 }, { 0, 0, 1 } },
	},
	Lens = { width = 0.35769, height = 0.25385, center = { 0.00000, 0.64712, 0.37212 } },
}
