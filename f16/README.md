# F-16

A full F-16 made only with numbers and code: cockpit, jet, weapons, gun with hatch, and effects. No blood, no people get hurt: the bombs hit an empty training range.

**Nothing in this folder was uploaded to Roblox.**

## What is here

| Folder / file | What it is |
|---|---|
| `pictures/` | Photos of the cockpit and the jet |
| `f16_action.mp4` | The action film: fly-by, gun, pilot's view, missile, bombs (sound is made by `scripts/sound.py`, only for the film) |
| `roblox/F16_Models.glb` | The light game version of the jet (every part under 20,000 triangles, every picture at most 2048 x 2048) |
| `effects/` | Moving effect pictures (flipbooks) for Roblox particles: explosion, ground blast, gun flash, rocket fire, smoke |
| `scripts/` | Everything that builds it |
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
* `TANK_L/R`, `PYLON_L/R`, `LAUNCHER_L/R`, `POD`, `Pilot`

## Flipbooks

Set `FlipbookLayout` to `Grid8x8` or `Grid4x4` (see the file name) and `FlipbookMode` to `OneShot`.

## Build it again

```bash
python3 scripts/skin.py work/skin
python3 scripts/jet.py work/jet.blend work/skin work/sky.hdr work/cockpit.blend
python3 scripts/bake.py work/jet.blend work/game
python3 scripts/export_game.py work/jet.blend work/skin work/game roblox/F16_Models.glb
```

`HATCH=70` in front of `jet.py` opens the gun hatch. The film: `film_render.py` (jet), `ground.py` (training range), `film.py` (clouds and effects), `sound.py`.
