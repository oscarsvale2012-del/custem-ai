# F-16

A full F-16 made only with numbers and code: cockpit, jet, weapons, gun with hatch, and effects. No blood, no people get hurt: the bombs hit an empty training range.

## Play it in Roblox Studio

The easiest way is the finished game in the folder [`game`](../game): jet, range and guns together. Only the jet:

1. Open `roblox/F16_Cockpit.rbxlx` (File > Open from File).
2. **File > Import 3D**, choose `roblox/F16_Models.glb`, press **Import** (look at `roblox/all_pictures.jpg` first, see below).
3. **Game Settings > Avatar**: choose **R6**. Press **Play**.

| Key | In the jet |
|---|---|
| `E` / `Space` | get in / get out |
| Mouse / right mouse | look around / zoom |
| Left mouse | gun: the small hatch opens, the barrels spin, then it fires |
| `F` | missile: flies to a steel box on the field. Four of them, they come back after a while |

You sit in the jet as an **R6** character with your hands on the stick and the throttle, and see through the pilot's eyes. `Settings` inside `F16_Cockpit` changes keys, zoom, sounds and speeds.
`roblox/F16_R6.rbxmx` is the same (seat, pilot, scripts) for your own game. Any model or part called `JetTarget` becomes something the missiles aim at.

The jet stands on its landing gear (the doors are open, yellow blocks hold the main wheels). It does not fly yet, and the bombs only drop in the film.

**Tested only outside Roblox** (`tests/run.py`, a stand-in that runs the real scripts), not in Studio yet.

## What is here

| Folder / file | What it is |
|---|---|
| `pictures/` | Photos of the cockpit, the jet and the R6 pilot |
| `f16_action.mp4` | The action film: fly-by, gun, pilot's view, missile, bombs (sound is made by `scripts/sound.py`, only for the film) |
| `roblox/F16_Models.glb` | The light game version of the jet (every part under 20,000 triangles, every picture at most 2048 x 2048) |
| `roblox/all_pictures.jpg` | Every picture that is inside `F16_Models.glb` |
| `roblox/F16_Cockpit.rbxlx`, `F16_R6.rbxmx`, `src/` | The place, the seat with pilot for your own game, the scripts |
| `effects/` | Moving effect pictures (flipbooks) for Roblox particles: explosion, ground blast, gun flash, rocket fire, smoke |
| `scripts/` | Everything that builds it |
| `tests/` | Tests of the scripts |
| `textures/`, `fonts/` | The cockpit screens and the letters on the panels |

## Before you import it

Importing the `.glb` in Studio uploads every picture in it to your account. Look at `roblox/all_pictures.jpg` first: it shows every picture in the file.

## Parts in the game file

Front is `-Z` in Roblox. Sizes are in metres.

* `Body_*`, `Wing_*`, `Tail_*`, `Intake`, `Jet_Parts`, `Jet_Nozzle`: the jet
* `Cockpit_*`: panels, side consoles with stick and throttle, seat. `Cockpit_Screens` and `HUD_Symbols` should glow
* `Glass_Canopy`, `Glass_HUD`: see-through
* `Gun_Barrels`: spins around its long axis. `Gun_Hatch`: turns open around its hinge (its centre sits on the hinge)
* `AIM120_L/R`, `AIM9X_L/R`, `JDAM_L/R`: weapons, the centre is at the tip, so they can be launched one by one
* `Gear_Nose`, `Gear_Left`, `Gear_Right`: legs and open doors. `Wheel_Nose`, `Wheel_Left`, `Wheel_Right` can spin around their axle. `Gear_Wells`: the inside of the belly
* `TANK_L/R`, `PYLON_L/R`, `LAUNCHER_L/R`, `POD`, `Pilot`

## Flipbooks

Set `FlipbookLayout` to `Grid8x8` or `Grid4x4` (see the file name) and `FlipbookMode` to `OneShot`.

## Build it again

```bash
python3 scripts/skin.py work/skin
python3 scripts/jet.py work/jet.blend work/skin work/sky.hdr work/cockpit.blend
python3 scripts/r6.py work/jet.blend work/r6.blend          # the R6 pilot
python3 scripts/gear.py work/r6.blend work/gear.blend      # landing gear, wheel wells, doors
python3 scripts/orient.py work/gear.blend work/src.blend      # all faces look outwards, thin walls get a second side
python3 scripts/bake.py work/src.blend work/game
python3 scripts/export_game.py work/src.blend work/skin work/game roblox/F16_Models.glb
python3 scripts/finish.py roblox/F16_Models.glb        # names, paint and screens the way real Roblox wants them
python3 ../game/all_pictures.py roblox/F16_Models.glb roblox/all_pictures.jpg
python3 scripts/place.py roblox api.json               # the place and the scripts
python3 tests/run.py
```

`HATCH=70` in front of `jet.py` opens the gun hatch. The film: `film_render.py` (jet), `ground.py` (training range), `film.py` (clouds and effects), `sound.py`.
