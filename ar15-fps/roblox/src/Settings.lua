-- Everything you may want to change is in here.

-- YOUR SOUNDS. Only the number of the sound; 0 = no sound.
-- The files must be your own, or allowed for your game (Creator Dashboard > the sound > Permissions).
local Sounds = {
	Shot = 136180792124884, -- rifle without the suppressor
	ShotSuppressed = 136180792124884, -- with the suppressor: made quieter and duller by the script
	ShotDeagle = 9114696540, -- a real .50 Desert Eagle
	AimIn = 117859315924080,
	AimOut = 131579078619787,

	-- bullets that hit the ground or a wall make NO sound. Only these do, and quietly:
	HitWood = 9125992940,
	HitMetal = 9120102442,
	GlassCrack = 9114590645,
	GlassShatter = 9114593205,
	WoodBreak = 9119482971,
	CaseDrop = { 9113631210, 9113631437, 9113631432 }, -- empty cases on the floor
}

-- one short sound for every movement of the hands, played at the very moment it happens in the animation:
-- { number, volume, speed, seconds until it fades out }. All of them are free sounds from Roblox's own library (Pro Sound Effects)
local CLOTH, GRAB, CLICK, CLINK, SEAT = 9113822732, 9114702107, 9120098445, 9120102442, 9119727134
local PUMP, SMACK, TURN, HANDLE, HOLSTER = 9112912000, 9113823745, 9118043651, 9116362330, 9114701864
local Handling = {
	AR15 = {
		cloth = { CLOTH, 0.35, 1, 0.7 },
		pull_out = { HANDLE, 0.5, 1.1, 0.9 },
		grip_snap = { 81825247415045, 0.8 }, -- the folding grip
		mag_release = { CLICK, 0.6, 1 },
		mag_out = { GRAB, 0.55, 1.25, 0.45 },
		mag_touch = { CLINK, 0.3, 0.9 },
		mag_seat = { SEAT, 0.9, 1 },
		slap = { SMACK, 0.7, 1.2, 0.3 },
		charge_back = { PUMP, 0.75, 1.15, 0.6 }, -- back and forward again in one go
		grab = { GRAB, 0.35, 1.1, 0.35 },
		shoulder = { CLOTH, 0.3, 0.9, 0.6 },
		sup_grab = { GRAB, 0.3, 1.3, 0.3 },
		sup_turn = { TURN, 0.4, 1.15, 0.34 },
		sup_turn2 = { TURN, 0.4, 1.25, 0.34 },
		sup_off = { CLINK, 0.45, 0.8 },
		sup_away = { CLOTH, 0.35, 1, 0.7 },
		sup_show = { CLOTH, 0.35, 1.1, 0.7 },
		sup_touch = { CLINK, 0.3, 1.1 },
		sup_seat = { SEAT, 0.5, 1.2 },
	},
	Deagle = {
		cloth = { CLOTH, 0.35, 1, 0.7 },
		pull_out = { HOLSTER, 0.55, 1.1, 0.8 },
		mag_release = { CLICK, 0.6, 1.1 },
		mag_out = { GRAB, 0.5, 1.4, 0.4 },
		mag_touch = { CLINK, 0.3, 1 },
		mag_seat = { SEAT, 0.8, 1.15 },
		slide_back = { PUMP, 0.7, 1.3, 0.55 }, -- back and forward again in one go
		grab = { GRAB, 0.35, 1.2, 0.35 },
		shoulder = { CLOTH, 0.3, 0.95, 0.6 },
	},
}

return {
	Sounds = Sounds,
	Handling = Handling,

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
			ShotSound = "ShotDeagle",
			ShotFade = 1.1, -- seconds, so that no long tail rolls after it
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
	ShowBullets = true, -- a thin bright streak from the barrel to the hit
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
