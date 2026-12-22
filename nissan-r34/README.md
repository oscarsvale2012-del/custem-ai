# Nissan Skyline GT-R R34 (Blender)

A full 3D model of the Bayside Blue R34 GT-R from the three reference photos: exterior, right-hand-drive
interior, and the RB26 engine bay, in a concrete garage. About 884,000 faces, all textures packed inside the file.

| File | What it is |
| --- | --- |
| `nissan_skyline_r34_gtr.blend` | The model. Needs **Blender 5.3 or newer** (free from blender.org) |
| `renders/` | Finished pictures, 1920 x 1080 (the interior is 1600 x 1200) |
| `scripts/` | The Python that builds the whole car |
| `textures/` | Gauge faces, screens and labels |

## Open the bonnet and doors

1. Open the `.blend` file and click the small cube above the roof, called `R34_CONTROLS`
   (or pick it in the list at the top right).
2. Open **Object Properties > Custom Properties**.
3. Drag the sliders from 0 (closed) to 1 (open):
   - `bonnet_open`: the bonnet lifts, the prop rod follows, and the engine lights come on
   - `door_right_open`: driver's door, with cabin lights
   - `door_left_open`: passenger door

## Make your own picture

Press **F12**. To change the view, select a camera from the `Cameras` list and press **Ctrl + Numpad 0**.
`01_Hero` matches the first reference photo. If you have a graphics card, turn it on under
**Edit > Preferences > System > Cycles Render Devices**, then set **Render Properties > Device** to GPU. It is much faster.

## Rebuild from the scripts

```bash
pip install bpy numpy scipy shapely pillow
python scripts/build.py nissan_skyline_r34_gtr.blend
python scripts/render.py nissan_skyline_r34_gtr.blend renders 80 1.0 01 03:1 02:0:1
```

The build also uses the free Inter and DejaVu fonts for the badges and gauges, so install those first.

Camera arguments are `camera[:bonnet:right door:left door]`, so `05:1:1:1` renders camera 05 with everything open.

## What comes from the photos and what does not

- **From the photos:** body shape and panel lines at the front and side, bumper, wheels, dash layout, engine-bay layout, garage.
- **From published figures:** length 4600 mm, width 1785 mm, height 1360 mm, wheelbase 2665 mm.
- **Not visible in the photos, so filled in:** the rear end, tail lamps, exhaust, passenger side and underbody.
  The number plate text, tyre branding, and what the screens show are made up.
