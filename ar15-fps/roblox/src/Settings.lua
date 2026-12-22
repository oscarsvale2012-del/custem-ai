-- Everything you may want to change is in here.
return {
	-- keys
	AimKey = Enum.UserInputType.MouseButton2,
	FireKey = Enum.UserInputType.MouseButton1,
	ReloadKey = Enum.KeyCode.R,
	SprintKey = Enum.KeyCode.LeftShift,
	WalkKey = Enum.KeyCode.LeftControl, -- hold to walk slowly
	EquipKey = Enum.KeyCode.One, -- put the rifle away / pull it out

	-- movement speed of the character (studs per second)
	WalkSpeed = 8,
	RunSpeed = 15,
	SprintSpeed = 24,
	AimSpeed = 7,

	-- camera. These match the preview video. Wider than about 56 can show the back ends of the arms.
	HipFov = 54,
	AimFov = 34,

	-- gun
	MagazineSize = 30,
	RoundsPerMinute = 750,
	Automatic = true,

	-- red dot
	DotColor = Color3.fromRGB(255, 24, 18),
	DotSize = 0.011, -- studs on the glass
	GlassColor = Color3.fromRGB(150, 205, 190),
	GlassTransparency = 0.8,

	-- blur
	AimBlur = 0.4, -- 0 = off; how soft the gun gets while you look through the sight
	TurnBlur = 4, -- 0 = off; motion blur when you turn quickly

	-- feel
	ShakeAmount = 1, -- camera shake from the animations, 0 = off
	SwayAmount = 1, -- how much the rifle lags behind when you look around

	-- bodycam look: colour, dark corners and the REC text
	Bodycam = true,

	-- true = use your own character's R6 arms (skin colour and shirt) instead of the sleeves and gloves
	UseMyArms = false,

	-- only if the rifle points backwards after importing: set to true
	Flip = false,

	-- paste sound ids here after uploading the files from the "sounds" folder, for example "rbxassetid://123"
	Sounds = {
		shot = "",
		mag_release = "",
		mag_out = "",
		mag_touch = "",
		mag_seat = "",
		slap = "",
		bolt_release = "",
		cloth = "",
		grip_snap = "",
		grab = "",
		shoulder = "",
	},
}
