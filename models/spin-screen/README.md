# Spin Screen (model only)

A big screen on a stand, with a small red spin button on a desk in front.
It's only the model for now: nothing spins or shows on the screen yet.

![Spin Screen](preview/front_angle.jpg)

- **Size:** 15 × 15 studs, 7 studs deep. The screen is 10 × 6 studs and the button is about 1.2 studs wide. A player is about 5 studs tall.
- **Look:** blocky stud style, with a blue body, yellow trim, a dark screen, glowing bulbs and a red button. 1,104 triangles.
- **Origin:** on the ground, in the middle of the base. The front faces -Y in Blender.

## Files

| File | What it is |
| --- | --- |
| `spin_screen.blend` | The Blender file, with textures packed and a preview ground, light and camera |
| `spin_screen.fbx` | For Roblox Studio's 3D Importer (textures embedded) |
| `textures/` | The stud textures (one per colour) and the shared normal map |
| `preview/` | Rendered pictures |
| `make_spin_screen.py` | The script that builds everything: `blender --background --python make_spin_screen.py` |

## Parts (each is its own mesh under `SpinScreen`)

`Base`, `BaseCorners`, `Posts`, `Housing`, `Bezel`, `Screen`, `Pointers`, `TopCap`, `Bulbs`,
`Console`, `ConsoleTop`, `SpinButtonRing`, `SpinButton`

- `Screen` is one flat face, ready for the spinning items later.
- `Pointers` are the two small arrows in the middle of the frame that mark what you win.
- `SpinButton` has its origin at its own base, so it can be pushed in when pressed.
- Glowing parts (`Screen`, `Bulbs`, `SpinButton`) use materials ending in `_Glow`: set them to Neon in Studio.

If the size looks wrong after importing, set the importer's file units to meters (1 stud = 0.28 m).
