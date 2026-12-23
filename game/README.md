# The whole game: bodycam range, guns and F-16

One place with everything: you start outside with the AR-15, the shooting range is on your left, the F-16 on your right. No blood anywhere.

| File | |
|---|---|
| `Bodycam_and_F16.rbxlx` | the finished place (without the 3D models, they come from the two `.glb` files) |
| `upload.py` | uploads the 3D files and puts the place into a game you already have |
| `build.py` | builds the place from `ar15-fps` and `f16` |
| `test.py`, `test_upload.py` | plays the whole game, and the upload, on this computer without Roblox |
| `photo.py`, `pictures/` | pictures of the game, drawn by Blender from what the scripts do |
| `all_pictures.py` | one sheet with every picture inside a 3D file |

## Without uploading by script

1. Open `Bodycam_and_F16.rbxlx` in Studio.
2. **File > Import 3D**: `../ar15-fps/roblox/FPS_Models.glb`, then `../f16/roblox/F16_Models.glb`. It does not matter where they land.
3. **Game Settings > Avatar**: choose **R6**. Press **Play**.

Importing uploads every picture in the files to your account. They are all shown in `../ar15-fps/renders/all_80_pictures.jpg` and `../f16/roblox/all_pictures.jpg`.

## Keys

On foot: `1` / `2` guns, left mouse fire, right mouse aim, `R` reload, `T` suppressor, `E` doors and get into the jet, `Shift` sprint.
In the jet: left mouse gun, `F` missile, right mouse zoom, `Space` get out. The gun in your hands is put away while you sit.

Nobody sits in the jet until you get in. The mouse arrow is hidden in first person; our own cursor (`Cursor` in the Settings of the guns) stands in the middle. No static, no text on the screen, no echo.

There is shooting in the game: fill in the content questionnaire honestly.
