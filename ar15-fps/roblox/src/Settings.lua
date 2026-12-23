-- Everything you may want to change is in here.
return {
	-- keys (each gun has its own key further down; pressing the key of the gun you hold puts it away)
	AimKey = Enum.UserInputType.MouseButton2,
	FireKey = Enum.UserInputType.MouseButton1,
	ReloadKey = Enum.KeyCode.R,
	SprintKey = Enum.KeyCode.LeftShift,
	WalkKey = Enum.KeyCode.LeftControl, -- hold to walk slowly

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

			Recoil = 1, -- how hard the gun kicks in your hands. 1 = as in the preview, 0 = none, 2 = double
			RecoilVariation = 0.14, -- 0 = every shot moves exactly the same
			ViewKick = 0.34, -- degrees every shot pushes your aim up
			ViewKickSide = 0.10, -- degrees to the side, left or right at random
			ViewReturn = 0.8, -- how much of that comes back down by itself. 1 = all of it

			Flash = 5, -- light at the muzzle
			Sounds = { -- paste sound ids here after uploading the files from "sounds/AR15", for example "rbxassetid://123"
				shot = "",
				mag_release = "",
				mag_out = "",
				mag_touch = "",
				mag_seat = "",
				slap = "",
				charge_back = "",
				bolt_release = "",
				cloth = "",
				grip_snap = "",
				grab = "",
				shoulder = "",
			},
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

			Recoil = 1,
			RecoilVariation = 0.12,
			ViewKick = 1.25,
			ViewKickSide = 0.28,
			ViewReturn = 0.8,

			Flash = 14,
			Sounds = { -- from "sounds/Deagle"
				shot = "",
				mag_release = "",
				mag_out = "",
				mag_touch = "",
				mag_seat = "",
				slide_back = "",
				slide_forward = "",
				cloth = "",
				grab = "",
				shoulder = "",
			},
		},
	},

	-- red dot of the rifle
	DotColor = Color3.fromRGB(255, 24, 18),
	DotSize = 0.011, -- studs on the glass
	GlassColor = Color3.fromRGB(150, 205, 190),
	GlassTransparency = 0.8,

	-- feel
	ShakeAmount = 1, -- camera shake from the animations, 0 = off
	SwayAmount = 1, -- how much the gun lags behind when you look around
	JiggleAmount = 1, -- weight of the gun when you start, stop, strafe, jump and land, and how much hands and loose parts wiggle. 0 = off
	TurnBlur = 4, -- 0 = off; motion blur when you turn quickly

	-- smoke, flash and flying cases
	MuzzleEffects = true,
	EjectCases = true,
	ScreenFlash = 1, -- how much the camera is dazzled by a shot, 0 = off
	EffectPictures = { -- upload the three pictures flash_front, flash_side and smoke from "textures/Effects" and paste their ids here, for example "rbxassetid://123".
		flash_front = "", -- as long as these are empty, the simple flame and smoke that come with Roblox are used
		flash_side = "",
		smoke = "",
	},

	-- bodycam look: colour, dark corners and the REC text
	Bodycam = true,

	-- true = use your own character's R6 arms (skin colour and shirt) instead of the sleeves and gloves
	UseMyArms = false,

	-- only if a gun points backwards after importing: set to true
	Flip = false,
}
