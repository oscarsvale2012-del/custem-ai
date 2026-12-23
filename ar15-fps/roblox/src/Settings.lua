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
	GlassCrack = 0,
	GlassShatter = 0,
	WoodBreak = 0,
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

			Damage = 34, -- against doors, and against other players if HurtPlayers is on
			Push = 1, -- how hard a hit shoves doors

			Weight = 1, -- how heavy it hangs in the hands: heavier = it lags behind more and swings longer
			Recoil = 1, -- how hard the gun kicks in your hands. 1 = as in the preview, 0 = none, 2 = double
			BareRecoil = 1.15, -- without the suppressor it kicks this much harder
			RecoilVariation = 0.16, -- 0 = every shot moves exactly the same
			ViewKick = 0.36, -- degrees every shot pushes your aim up
			ViewKickSide = 0.11, -- degrees to the side. In a long burst it drifts to one side for a while, then to the other
			ViewReturn = 0.8, -- how much of that comes back down by itself. 1 = all of it
			ViewRise = 28, -- how fast the aim is thrown up. Higher = snappier
			ViewFade = 0.40, -- seconds until it is back down
			ZoomKick = 0.5, -- the picture jumps back by so many degrees with every shot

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

			Weight = 0.55,
			Recoil = 1,
			RecoilVariation = 0.12,
			ViewKick = 1.9,
			ViewKickSide = 0.38,
			ViewReturn = 0.85,
			ViewRise = 17,
			ViewFade = 0.60,
			ZoomKick = 1.8,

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
	WallAmount = 1, -- pulls the gun in when you stand in front of a wall, 0 = off
	JiggleAmount = 1, -- weight of the gun when you start, stop, strafe, jump and land, and how much hands and loose parts wiggle. 0 = off
	TurnBlur = 4, -- 0 = off; motion blur when you turn quickly

	-- smoke, flash and flying cases
	MuzzleEffects = true,
	EjectCases = true,
	ScreenFlash = 1, -- how much the camera is dazzled by a shot, 0 = off

	-- the cursor in the middle of the screen. The mouse arrow is hidden in first person
	Cursor = true,
	CursorColor = Color3.fromRGB(240, 245, 240),

	-- bodycam look: dark corners. Film grain (static) and the text are off
	Bodycam = true,
	BodycamText = "", -- "" = no text and no clock. For example "BODYCAM  UNIT 07"
	BodycamStart = "14:07:31", -- the clock on the screen starts here
	Grain = 0, -- static on the picture, 0 = off

	-- light and colour of the whole game. Set Lighting to false if you want to keep your own light
	Lighting = true,
	SunDirection = Vector3.new(-0.80, 0.50, 0.34), -- where the sun stands, seen from the ground: low, on the window side
	Exposure = { Inside = 0.22, Outside = -0.35 }, -- the camera adapts when you walk in or out. Higher = brighter
	SunBeams = true, -- light hanging in the dust behind the windows
	SkyLight = 1, -- soft blue light from the sky that falls in through the windows, 0 = off
	BounceLight = 1, -- warm light that the sunny patches on the floor throw back into the room, 0 = off

	-- sound: measured all the time by feeling for walls and a roof around you
	Loudness = { Inside = 1, Outside = 1.9 }, -- shots in the open are much louder

	-- bullets against the world
	Range = 1500, -- studs
	MaxHoles = 150, -- the oldest holes disappear first
	GlassHits = 3, -- so many rifle hits until a whole pane comes down; the Deagle counts double
	DoorStrength = 1, -- 2 = doors take twice as many hits
	Shards = 90, -- most pieces a pane breaks into

	HurtPlayers = false, -- true = the guns also hurt other players
	RepairAfter = 60, -- seconds until broken glass and doors are whole again, 0 = never

	-- true = use your own character's R6 arms (skin colour and shirt) instead of the sleeves and gloves
	UseMyArms = false,

	-- size of the gun in the world. 0.371 = its real size next to doors and walls (one stud is 28 cm). It looks just as big on the screen with any number,
	-- but a bigger one reaches further ahead: into walls, and into light that is not where you stand
	GunScale = 0.371,

	-- only if a gun points backwards after importing: set to true
	Flip = false,
}
