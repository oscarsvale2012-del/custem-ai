# AR-15 first-person kit (Roblox R6)

The rifle from the photos (reflex sight, suppressor, folding foregrip) with textures, an R6 first-person rig, a
first-person camera and 12 animations.

| File | What it is |
|---|---|
| `preview.mp4` | the whole thing in motion, through the first-person bodycam |
| `renders/` | close-ups of the rifle and views through the first-person camera |
| `ar15_fps.blend` | the full Blender scene: rig, camera, animations, preview corridor (Blender 5.3 or newer) |
| `roblox/AR15_Viewmodel.glb` | the 3D model for Roblox Studio (`.fbx` is the same without textures) |
| `roblox/AR15_FPS.rbxmx` | the scripts and animations for Roblox Studio |
| `roblox/textures/` | colour, roughness, metalness and normal maps |
| `roblox/sounds/` | shot, reload, grip and cloth sounds, made from scratch |
| `roblox/AR15_Rig_Animated.fbx` | the skinned rig with every clip, for other programs |

## Put it in your game

1. In Roblox Studio: **Import 3D** and choose `AR15_Viewmodel.glb`. Leave the sizes alone, the script sets the exact sizes itself.
2. Name the imported model `AR15_Viewmodel` and drag it into **ReplicatedStorage**.
3. Right-click **ReplicatedStorage**, *Insert from File*, choose `AR15_FPS.rbxmx`.
4. In **Game Settings > Avatar** choose **R6**. Press **Play**.

Right mouse aims, left mouse fires, `R` reloads, `Shift` sprints, `Ctrl` walks, `1` puts the rifle away and pulls it out again.

Everything you may want to change (speeds, zoom, blur, dot colour, ammo, bodycam look, your own character's arms) is in
the `Settings` module. If the rifle points backwards after importing, set `Flip = true` there. To hear the sounds, upload the files
from `sounds/` and paste their ids into `Settings`. `AR15_FPS > Shot` is a BindableEvent that fires `(origin, direction)` for every
round: connect your damage code to it, and check hits on the server.

## Animations

`Equip` (pull-out, the grip snaps open), `Idle`, `Walk`, `Run`, `Sprint`, `AimIn`, `AimIdle`, `AimOut`, `Fire`, `AimFire`, `Reload`,
`ReloadEmpty` (ends with the bolt release). In Blender: select the rig `Viewmodel` and pick one in the Action editor. `Showreel` is the take in the preview.

## Good to know

* The scripts were tested outside Roblox against a small stand-in (`tests/run.py`): every part lands where Blender puts it. They have **not** been run in Roblox Studio yet.
* The red dot is a real reflex dot: it is drawn where the aiming line crosses the glass, so it stays on the target when the gun moves, and leaves the glass when your eye is off-axis.
* Every mesh stays below Roblox's limit of 20,000 triangles; the rifle is about 87,000 in total.
* The markings (LEGEND ARMS CO., TAC-FOLD, REFLEX 1X) are invented on purpose instead of real brands.

## Build it again

```
python scripts/gun.py    work textures 2048        # model, unwrap, bake
python scripts/r6arms.py work textures             # arms
python scripts/scene.py  work/gun.blend textures ar15_fps.blend
python scripts/export_game.py work/gun.blend textures roblox
python tests/run.py
```
