# First-person guns for Roblox R6: AR-15 and Deagle

Two guns made from the photos, each with its own textures, sounds, R6 first-person arms, first-person camera and 12 animations:

* **AR-15** with reflex sight, suppressor and folding foregrip
* **Deagle** in stainless steel, with the ported barrel and black rubber grips

| File | What it is |
|---|---|
| `all_animations_ar15.mp4`, `all_animations_deagle.mp4` | every animation of each gun, one after another, through the first-person bodycam |
| `renders/` | close-ups and views through the first-person camera |
| `ar15_fps.blend`, `deagle_fps.blend` | the full Blender scenes: rig, camera, animations, preview corridor (Blender 5.3 or newer) |
| `roblox/AR15_Viewmodel.glb`, `roblox/Deagle_Viewmodel.glb` | the 3D models for Roblox Studio (`.fbx` is the same without textures) |
| `roblox/FPS_Guns.rbxmx` | the scripts and animations of both guns for Roblox Studio |
| `roblox/textures/` | colour, roughness, metalness and normal maps |
| `roblox/textures/Effects/` | muzzle flames and smoke as picture sheets, from a small gas simulation |
| `roblox/sounds/` | shots, reloads, slide and cloth sounds, made from scratch |
| `roblox/*_Rig_Animated.fbx` | the skinned rigs with every clip, for other programs |

## Put them in your game

1. In Roblox Studio: **Import 3D** and choose `AR15_Viewmodel.glb`. Leave the sizes alone, the script sets the exact sizes itself. Do the same with `Deagle_Viewmodel.glb`.
2. Name the imported models `AR15_Viewmodel` and `Deagle_Viewmodel` and drag them into **ReplicatedStorage**.
3. Right-click **ReplicatedStorage**, *Insert from File*, choose `FPS_Guns.rbxmx`.
4. In **Game Settings > Avatar** choose **R6**. Press **Play**.

| Key | |
|---|---|
| `1` / `2` | AR-15 / Deagle (the same key again puts it away) |
| Right mouse / left mouse | aim / fire |
| `R` | reload |
| `Shift` / `Ctrl` | sprint / walk |

Everything you may want to change is in the `Settings` module: speeds, zoom, blur, dot colour, ammo, bodycam look, your own character's
arms, and for each gun how hard it kicks (`Recoil`), how far it pushes your aim (`ViewKick`) and how much of that comes back (`ViewReturn`).
`DrawSpeed` and `ReloadSpeed` make the pull-out and the reloads faster. If a gun points backwards after importing, set `Flip = true`.

Two things need an upload first (**Asset Manager > Import**), because a script cannot carry files. Paste the ids into `Settings`:

* **Sounds**: the files from `sounds/`, into `Sounds` of each gun.
* **Muzzle flames and smoke**: `flash_front`, `flash_side` and `smoke` from `textures/Effects`, into `EffectPictures`. Until then the game
  shows a simpler flame and smoke that come with Roblox.
 `FPS_Guns > Shot` is a BindableEvent that fires `(origin, direction, gun name)` for every round: connect your damage
code to it, and check hits on the server.

## Animations

`Equip`, `Idle`, `Walk`, `Run`, `Sprint`, `AimIn`, `AimIdle`, `AimOut`, `Fire`, `AimFire`, `Reload`, `ReloadEmpty`. In Blender: select the
rig `Viewmodel` and pick one in the Action editor. `Showreel` plays them all as one take.

* **Pull-out**: the rifle is hauled up on its sling, the charging handle ripped back and let go, the folding grip snapped down. The pistol comes out of the holster, the left hand racks the slide and closes around the grip.
* **Reload**: old magazine out, new one in, then the charging handle (rifle) or the slide (pistol) is pulled by hand, every time.
* **Deagle grip**: both hands stay on the gun while standing, walking, running, sprinting, aiming and shooting.
* **Weight**: the muzzle stays behind when the hands speed up and swings past when they stop. Magazine, folding grip and charging handle rattle, elbows swing after the hands.

In the game a second layer reacts to what you do: the gun hangs back when you turn, start, stop or strafe, floats in a jump, and sinks when
you land. `SwayAmount`, `JiggleAmount` and `ShakeAmount` in `Settings` set how much, 0 switches it off.

## Muzzle flash

Every shot picks one of 16 flames for the front and one for each jet of gas, with its own size and angle, so no two look alike: two frames
white-hot, two frames of dying orange gas. With it come glowing powder, a cloud of smoke, gas from the ejection port, a flickering light and a
short dazzle of the camera. After the last shot the barrel keeps smoking for a moment. The rifle has a suppressor, so its flash is small; the Deagle throws a
fireball and two more flames out of the slots on top of the barrel.

## Recoil

`Fire` and `AimFire` hold one shot from bang to rest. The game does not simply play them: it adds the movement of every single round to
whatever the hands are doing. So you can shoot while walking, aiming or in full auto, the kicks build up, and everything settles smoothly.
The aim climbs as well and comes back down. If you pull the mouse down against it, it does not dip afterwards.

## Good to know

* The scripts were tested outside Roblox against a small stand-in (`tests/run.py`): every part lands where Blender puts it, also during recoil. Flames, light, smoke and the live jiggle are checked there as well. They have **not** been run in Roblox Studio yet.
* The red dot is a real reflex dot: it is drawn where the aiming line crosses the glass, so it stays on the target when the gun moves, and leaves the glass when your eye is off-axis.
* Every mesh stays below Roblox's limit of 20,000 triangles. In total the rifle has about 87,000 and the Deagle about 26,000.
* The markings (LEGEND ARMS CO., LEGEND FORCE PISTOL, TAC-FOLD, REFLEX 1X) are invented on purpose instead of real brands.

## Build it again

```
python scripts/gun.py    work textures 2048                 # model, unwrap, bake (GUN=deagle in front of a command does the Deagle)
python scripts/r6arms.py work textures                      # arms
python scripts/bake_world.py corridor 4096                  # preview corridor with its light baked in
python scripts/effects.py roblox/textures/Effects             # flames and smoke
python scripts/scene.py  work/gun.blend textures scene.blend corridor
python scripts/gallery.py render scene.blend frames 800 5 ; python scripts/gallery.py film frames scene.blend.json all_animations_ar15.mp4
python scripts/export_game.py work/gun.blend textures roblox
python tests/run.py AR15 ; python tests/run.py Deagle ; python tests/run.py both
```
