-- Change things here.
return {
	StartInside = true, -- true = you sit in the jet when the game starts. false = walk to the jet and press E
	FlightSuit = true, -- true = your R6 character gets the pilot's suit and helmet while it sits in the jet
	ShowBody = true, -- true = you see your own arms and legs in the seat. false = nothing is in the way of the cockpit. The others always see you
	View = 80, -- how wide you see (degrees)
	ZoomView = 38, -- hold the right mouse button to read the screens
	MouseSpeed = 0.28, -- how fast you look around
	StickSpeed = 130, -- the same for a gamepad (degrees per second)
	LookSide = 150, -- how far you can turn your head (degrees)
	LookUp = 75,
	LookDown = 68,
	ShowKeys = true, -- a small list of the keys for the first seconds

	-- weapons
	GunKey = Enum.UserInputType.MouseButton1, -- hold it
	MissileKey = Enum.KeyCode.F,
	GunRate = 22, -- flashes per second
	GunDown = 1.5, -- how far the gun points down (degrees), so that you can hit the target field from the ground
	HatchAngle = 70, -- how far the hatch in front of the gun opens (degrees)
	MissileBack = 9, -- seconds until a new missile hangs there
	TargetBack = 14, -- seconds until a target stands there again

	-- a number is one of your own sounds, a text is a sound that comes with Roblox
	Sounds = {
		Gun = 9116921804, -- a real minigun, goes round and round while you hold the button
		GunLoop = { 0.35, 1.25 }, -- the piece of it (seconds) that is repeated
		Missile = "rbxasset://sounds/Rocket whoosh 01.wav",
		Explosion = 9114086405 -- earth and a sharp bang,
	},

	-- numbers of the 3D files when they were uploaded with game/publish.py: the game then loads the jet by itself.
	-- Empty = you imported F16_Models.glb by hand
	Models = {},

	LeanBack = 0.55, -- how far you lean to the side when you look back (studs)
}
