# Bodycam shooting range for Roblox R6: AR-15 and Deagle

A finished Roblox place with two guns in first person, bodycam look, realistic light, glass that shatters, and doors that
splinter. All models and textures were made in Blender.

The range together with the F-16 in one game: folder [`game`](../game).

## Start it in Roblox Studio

1. Open **`roblox/Bodycam_Range.rbxl`** (File > Open from File). You see plain blocks at first, that is normal.
2. **File > Import 3D**, choose **`roblox/FPS_Models.glb`**, leave every option as it is and press **Import**. It takes a few minutes, because 80
   pictures are uploaded to your account. It does not matter where the models land.
3. **Allow your sounds**: they must belong to you, or be allowed for this game (Creator Dashboard > the sound > Permissions).
   Save the place to Roblox first (**File > Save to Roblox**), so that it has a game to allow them for.
4. Press **Play**.

Do not use an `.fbx` for this: only the `.glb` carries the full colours.

| Key | |
|---|---|
| `1` / `2` | AR-15 / Deagle (the same key again puts it away) |
| Left mouse / right mouse | fire / aim |
| `R` | reload |
| `T` | take the suppressor off, put it back on |
| `E` | open and close a door |
| `Shift` / `Ctrl` | sprint / walk |

## Or publish it without Studio

`scripts/publish.py` uploads the 3D files with Roblox Open Cloud and puts the finished place into a game you already have. The game then loads its models
by itself (`Models` in `Settings`), so nothing has to be imported by hand. It needs an API key with the rights *assets: read, write* and
*universe-places: write* for that one game.

```
python scripts/publish.py roblox PLACE_ID saved            # `published` instead of `saved` makes it the live version, --sounds uploads sounds/World too
```

## Put it into your own game

1. Import `FPS_Models.glb` as above.
2. Drag `roblox/FPS_Guns.rbxmx` from your folder into the Studio window, then move `FPS_Guns` into **ReplicatedStorage**.
3. **Game Settings > Avatar**: choose **R6**.
4. Name any part of your map and it comes to life when the game starts:

| Name of the part | What it becomes |
|---|---|
| `BreakableGlass` | a pane that cracks and shatters. Any size, thin in one direction |
| `WoodenDoor` | a wooden door with hinges that breaks into splinters. 4.2 x 7 x 0.22 studs |

The scripts set the light and colours of the whole game. If you want to keep your own light, set `Lighting = false` in `Settings`.

## Settings

Everything you may want to change is in the module `FPS_Guns > Settings`: sounds, keys, speeds, ammo, damage, recoil, scope glass (`GlassDark`), red dot,
bodycam text, light, echo, how many hits glass and doors take.

**Your sounds** are already in there. Two things to know:

* The number for *pull-out* is the same as the number for the *shot*. Put the right one into `PullOut`.
* The bolt uses the same number as the reload.

**More sounds**: the folder `roblox/sounds/World` has 11 files for what was still missing (glass, wood, concrete, metal, empty cases, turning the
suppressor). Upload them in Studio (**Asset Manager > Import**) and write their numbers into `Settings`. Until then the game uses simple sounds that come with Roblox, where there is one that fits.

**No blood, anywhere.** There are no such pictures, models, scripts or settings in here, and `tests/play.py calm` checks that it stays that way. Do not upload pictures like that yourself either:
Roblox checks every picture that is imported. There is still shooting in the game, so fill in the content questionnaire honestly.

## What is in it

| File | What it is |
|---|---|
| `roblox/Bodycam_Range.rbxl` | the ready-made place (`.rbxlx` is the same as text) |
| `roblox/FPS_Models.glb` | all 3D models and pictures in one file: both guns, arms, corridor, door, bullet holes, cracks |
| `roblox/FPS_Guns.rbxmx` | all scripts and animations, for your own game |
| `roblox/sounds/`, `roblox/textures/` | sounds and pictures as single files |
| `guns_in_the_game.mp4` | both guns as the game moves them: the real scripts, drawn by Blender |
| `renders/` | pictures of the guns and the range; `all_80_pictures.jpg` shows every picture that is inside `FPS_Models.glb` |
| `suppressor_and_scope.mp4`, `all_animations_ar15.mp4`, `all_animations_deagle.mp4` | every single animation with its name (made with the older, darker gun colours) |
| `ar15_fps.blend`, `deagle_fps.blend` | the Blender scenes: rig, camera, animations (Blender 5.3 or newer) |
| `roblox/*_Rig_Animated.fbx` | the skinned rigs with every clip, for other programs |

## How it behaves

* **Bullets** go through glass and thin wood and hit what is behind. Concrete gets a crater with dust and chips, wood a small hole in front and a torn one behind, metal sparks.
* **Glass** cracks from the point you hit. After three rifle hits (two from the Deagle) the pane comes down; a few teeth stay in the frame.
* **Doors** are built from 40 pieces. A piece breaks out after three hits, you can shoot and look through the hole, and whatever loses its hold falls.
* Glass and doors come back after a while.
* **Sound** depends on where you are: the script feels for walls and a roof around the camera. Inside there is echo, the bigger the room the longer. Outside shots are about twice as loud, with a long roll.
* **Light**: low sun from the window side with real shadows, soft blue light from the sky through every window, warm light from the sunny patches on the floor, light beams in the dust. The muzzle flash lights up the room and throws shadows. The camera adapts: outside you are blinded for a moment.
* **Scope**: clear glass, a little dark, with a black rounded rim. The red dot is a real reflex dot: it is drawn where the aiming line crosses the glass, so it stays on the target when the gun moves and leaves the glass when your eye is off-axis.
* **Server**: damage is decided on the server. It ignores shots from too far away or faster than the gun can fire. `FPS_Guns > Shot` fires `(origin, direction, gun name)` for your own scripts. `HurtPlayers` decides whether players can hurt each other.

## Animations

`Equip`, `Idle`, `Walk`, `Run`, `Sprint`, `AimIn`, `AimIdle`, `AimOut`, `Fire`, `AimFire`, `Reload`, `ReloadEmpty`, and for the rifle `SuppressorOff` and `SuppressorOn`. In Blender: select the
rig `Viewmodel` and pick one in the Action editor. `Showreel` plays them all as one take.

* **Pull-out**: the rifle is hauled up on its sling, the charging handle ripped back and let go, the folding grip snapped down. The pistol comes out of the holster, the left hand racks the slide and closes around the grip.
* **Reload**: old magazine out, new one in, then the charging handle (rifle) or the slide (pistol) is pulled by hand, every time.
* **Suppressor**: the left hand turns it twice, draws it off and puts it away; on again it comes from the belt, finds the end of the barrel and is turned tight.
* **Deagle grip**: both hands stay on the gun while standing, walking, running, sprinting, aiming and shooting.
* **Weight**: the muzzle stays behind when the hands speed up and swings past when they stop. Magazine, folding grip and charging handle rattle, elbows swing after the hands.

In the game a second layer reacts to what you do. The gun turns around the right hand, not around your eye: when you turn, the muzzle stays behind and swings past.
It hangs back when you start, stop or strafe, floats in a jump, sinks when you land, and goes up and down with your breath after a sprint. In front of a wall it is pulled in and the muzzle goes up.
`Weight` of each gun sets how heavy it feels: the rifle answers slowly and swings long, the Deagle is quicker. `SwayAmount`, `JiggleAmount`, `WallAmount` and `ShakeAmount` in `Settings` set how much, 0 switches it off.

* **No cuts between movements**: every new movement starts from where the hands are and with the speed they have. You can tap the aim key as wildly as you like.
* **One stride**: walking, running and sprinting share the same steps, and the steps follow your real speed.
* **Real size**: the gun is as long in the world as a real one (`GunScale`), so it stands in the same light as you and does not reach through walls.

## Muzzle flash

Every shot picks one of 16 flames for the front and one for each jet of gas, with its own size and angle, so no two look alike: two frames
white-hot, two frames of dying orange gas. With it come glowing powder, a cloud of smoke, gas from the ejection port, a flickering light and a
short dazzle of the camera. After the last shot the barrel keeps smoking for a moment. With the suppressor the rifle's flash is small and hardly lights the room, without it a star
of five flames bursts from the flash hider; the Deagle throws a fireball and two more flames out of the slots on top of the barrel.

## Recoil

Each gun has a character of its own:

* **AR-15**: a shove, not a flip. Three quick beats: the bullet leaves (straight back into the shoulder), the bolt hits the end of its travel (second shove, the muzzle rises 3 degrees), the bolt slams home (the gun nods). It is quiet again after 0.2 seconds.
* **Deagle**: the whole gun flips up 20 degrees around the wrists, hangs there, and the arms haul it back down in about 0.4 seconds, a little too far.
* **Bursts**: the second to fifth round climb the most, then the shoulder has got hold of it. Sideways the aim wanders instead of fluttering. Without the suppressor the rifle kicks harder.

`Fire` and `AimFire` hold one shot from bang to rest. The game does not simply play them: it adds the movement of every single round to
whatever the hands are doing. So you can shoot while walking, aiming or in full auto, the kicks build up, and everything settles smoothly.
The aim climbs as well and comes back down. If you pull the mouse down against it, it does not dip afterwards.

## Good to know

* The scripts were tested outside Roblox: a stand-in plays the real place and checks every property against Roblox's own list (`tests/`). They have **not** been run in Roblox Studio yet. How heavy the doors feel can only be judged there; `DoorStrength` and `Push` in `Settings` are the first things to try.
* The pictures in `renders/` show this place drawn by Blender, not by Roblox.
* If a gun points backwards after importing, set `Flip = true`. Normally the script notices that by itself.
* Every mesh stays below Roblox's limit of 20,000 triangles.
* The markings (LEGEND ARMS CO., LEGEND FORCE PISTOL, TAC-FOLD, REFLEX 1X) are invented on purpose instead of real brands.

## Build it again

```
python scripts/gun.py    work textures 2048                 # model, unwrap, bake (GUN=deagle in front of a command does the Deagle)
COLOURS=1 python scripts/gun.py work textures 2048           # after changing colours in mats.py: takes a minute instead of twenty
python scripts/r6arms.py work textures                      # arms
python scripts/bake_world.py corridor 4096                  # preview corridor with its light baked in
python scripts/effects.py roblox/textures/Effects           # flames and smoke
python scripts/scene.py  work/gun.blend textures scene.blend corridor
python scripts/gallery.py render scene.blend frames 800 5 ; python scripts/gallery.py film frames scene.blend.json all_animations_ar15.mp4
python scripts/export_game.py work/gun.blend textures roblox

python scripts/kit_textures.py sheets ; python scripts/kit_pictures.py pictures            # the range: walls, door, holes
python scripts/world_kit.py sheets pictures kit.blend kit                                  # -> kit/World_Kit.glb
python scripts/merge_glb.py roblox/FPS_Models.glb roblox/AR15_Viewmodel.glb roblox/Deagle_Viewmodel.glb kit/World_Kit.glb
python scripts/sounds.py roblox/sounds
python scripts/roblox_api.py node_modules/@rbxts/types api.json                            # Roblox's own list of classes and enums
python scripts/place.py roblox api.json                                                    # Bodycam_Range.rbxlx and FPS_Guns.rbxmx
cargo run --release --manifest-path scripts/to_binary/Cargo.toml roblox/Bodycam_Range.rbxlx roblox/Bodycam_Range.rbxl

python tests/run.py AR15 ; python tests/run.py Deagle ; python tests/run.py both
python tests/play.py glass ; python tests/play.py door ; python tests/play.py server ; python tests/play.py calm ; python tests/play.py look ; python tests/play.py plain ; python tests/play.py cloud
python tests/publish.py

python tests/film.py record rifle rifle.json ; python tests/film.py render rifle.json frames 960 540 24 ; python tests/film.py cut film.mp4 1280x720 rifle.json frames 0 338      # a film of the game scripts at work
```
