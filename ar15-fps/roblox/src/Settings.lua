-- Everything you may want to change is in here.

-- YOUR SOUNDS. Only the number of the sound; 0 = no sound.
-- The files must be your own, or allowed for your game (Creator Dashboard > the sound > Permissions).
local Sounds = {
	FoldingGrip = 81825247415045,
	Shot = 136180792124884, -- without the suppressor
	ShotSuppressed = 136180792124884, -- with the suppressor: made quieter and duller by the script
	PullOut = 136180792124884, -- both guns. ATTENTION: this is the same number as the shot
	Reload = 6808988331, -- both guns, starts with the reload
	Bolt = 6808988331, -- pulling the charging handle or the slide. The same number as the reload
	AimIn = 117859315924080,
	AimOut = 131579078619787,

	-- not sent yet. Ready-made files are in the folder "sounds/World": upload them and put the numbers here
	SuppressorTurn = 0,
	SuppressorOff = 0,
	SuppressorOn = 0,
	HitConcrete = 0,
	HitWood = 0,
	HitMetal = 0,
	HitDirt = 0,
	HitBody = 0,
	GlassCrack = 0,
	GlassShatter = 0,
	WoodBreak = 0,
	BodyFall = 0,
	CaseDrop = 0,
}

return {
	Sounds = Sounds,

	-- numbers of the 3D files when they were uploaded with scripts/publish.py: the game then loads them by itself.
	-- Empty = you imported FPS_Models.glb by hand
	Models = {},

	-- keys (each gun has its own key further down; pressing the key of the gun you hold puts it away)
	AimKey = Enum.UserInputType.MouseButton2,
	FireKey = Enum.UserInputType.MouseButton1,
	ReloadKey = Enum.KeyCode.R,
	SuppressorKey = Enum.KeyCode.T, -- takes the suppressor off and puts it back on
	SprintKey = Enum.KeyCode.LeftShift,
	WalkKey = Enum.KeyCode.LeftControl, -- hold to walk slowly
	ShowKeys = true, -- a small list of the keys for the first seconds

	-- movement speed of the character (studs per second)
	WalkSpeed = 8,
	RunSpeed = 15,
	SprintSpeed = 24,
	AimSpeed = 7,

	-- camera. Matches the preview videos. Wider than about 56 can show the back ends of the arms.
	HipFov = 54,

	-- the guns
	StartWith = "AR15",
	Weapons = {
		AR15 = {
			Key = Enum.KeyCode.One,
			MagazineSize = 30,
			RoundsPerMinute = 750,
			Automatic = true,
			DrawSpeed = 1, -- pull-out: 1 = as in the preview, 1.5 = half as fast again
			ReloadSpeed = 1,
			AimFov = 34,
			AimBlur = 0.4, -- 0 = off; how soft the gun gets while you look through the sight
			StartSuppressed = true,

			Damage = 34, -- body; the head counts four times, arms and legs a bit more than half
			Push = 1, -- how hard a hit shoves doors and bodies

			Recoil = 1, -- how hard the gun kicks in your hands. 1 = as in the preview, 0 = none, 2 = double
			RecoilVariation = 0.14, -- 0 = every shot moves exactly the same
			ViewKick = 0.34, -- degrees every shot pushes your aim up
			ViewKickSide = 0.10, -- degrees to the side, left or right at random
			ViewReturn = 0.8, -- how much of that comes back down by itself. 1 = all of it

			Flash = 5, -- light at the muzzle
			ShotVolume = 1.6, -- without the suppressor, inside. Outside it gets louder, see Loudness
			SuppressedVolume = 0.55,
		},
		Deagle = {
			Key = Enum.KeyCode.Two,
			MagazineSize = 7,
			RoundsPerMinute = 210, -- the fastest you can click
			Automatic = false,
			DrawSpeed = 1, -- pull-out: 1 = as in the preview, 1.5 = half as fast again
			ReloadSpeed = 1,
			AimFov = 34,
			AimBlur = 0,

			Damage = 70,
			Push = 2.4,

			Recoil = 1,
			RecoilVariation = 0.12,
			ViewKick = 1.25,
			ViewKickSide = 0.28,
			ViewReturn = 0.8,

			Flash = 14,
			ShotVolume = 2,
			ShotSpeed = 0.88, -- a little deeper than the rifle
		},
	},

	-- red dot sight of the rifle
	DotColor = Color3.fromRGB(255, 24, 18),
	DotSize = 0.011, -- studs on the glass while aiming
	DotGlow = 1, -- 0 = only the point
	GlassColor = Color3.fromRGB(26, 28, 30), -- clear glass, a little dark
	GlassTransparency = 0.94,
	GlassDark = 1, -- how dark the glass and its rim look: 0 = perfectly clear

	-- feel
	ShakeAmount = 1, -- camera shake from the animations, 0 = off
	SwayAmount = 1, -- how much the gun lags behind when you look around
	JiggleAmount = 1, -- weight of the gun when you start, stop, strafe, jump and land, and how much hands and loose parts wiggle. 0 = off
	TurnBlur = 4, -- 0 = off; motion blur when you turn quickly

	-- smoke, flash and flying cases
	MuzzleEffects = true,
	EjectCases = true,
	ScreenFlash = 1, -- how much the camera is dazzled by a shot, 0 = off

	-- bodycam look: colour, dark corners, film grain and the text
	Bodycam = true,
	BodycamText = "BODYCAM  UNIT 07",
	BodycamStart = "14:07:31", -- the clock on the screen starts here
	Grain = 1, -- 0 = off

	-- light and colour of the whole game. Set Lighting to false if you want to keep your own light
	Lighting = true,
	SunDirection = Vector3.new(-0.80, 0.50, 0.34), -- where the sun stands, seen from the ground: low, on the window side
	Exposure = { Inside = 0.12, Outside = -0.35 }, -- the camera adapts when you walk in or out. Higher = brighter
	SunBeams = true, -- light hanging in the dust behind the windows

	-- sound: measured all the time by feeling for walls and a roof around you
	Echo = 1, -- echo and reverb inside, 0 = off
	Loudness = { Inside = 1, Outside = 1.9 }, -- shots in the open are much louder

	-- bullets against the world
	Range = 1500, -- studs
	MaxHoles = 150, -- the oldest holes disappear first
	GlassHits = 3, -- so many rifle hits until a whole pane comes down; the Deagle counts double
	DoorStrength = 1, -- 2 = doors take twice as many hits
	Shards = 90, -- most pieces a pane breaks into

	-- blood: leave this "Off". Roblox warned about the blood pictures, so they are no longer in FPS_Models.glb, see README
	Blood = "Off",
	HurtPlayers = false, -- true = the guns also hurt other players
	RespawnDummies = 14, -- seconds until a dead dummy stands up again, 0 = never
	RepairAfter = 60, -- seconds until broken glass and doors are whole again, 0 = never

	-- true = use your own character's R6 arms (skin colour and shirt) instead of the sleeves and gloves
	UseMyArms = false,

	-- only if a gun points backwards after importing: set to true
	Flip = false,
}
