# Brick build spec (shared by all models + renderer)

Each model lives in `builds/<name>/model.json`. The renderer (`builds/tools/render.py`) turns it into
LEGO-style step-by-step instructions (`builds/<name>/instructions.pdf` + `steps/*.png`), a parts list
(`builds/<name>/bom.csv`) and an LDraw file (`builds/<name>/<name>.ldr`) that opens in BrickLink Studio.

## Coordinates
- Grid units: **x** = studs to the right, **y** = studs toward the BACK (front face of the model is y = 0 side), **z** = height in **plates** (1 brick = 3 plates, 1 plate = 1).
- Every part is an axis-aligned box: origin `(x, y, z)` = its front-left-bottom corner; size `w` (studs along x), `d` (studs along y), `h` (plates along z).
- Integers only. Parts must not overlap. Every part except those at z = 0 must rest on/attach to a part below it (or be clipped to one, like a door on a hinge).

## model.json
```json
{
  "name": "drawer",
  "title": "Hofmann WDP1420MGM warming drawer",
  "source_set": "LEGO Classic 10698",
  "steps": [
    {
      "note": "optional short caption",
      "parts": [
        {"part": "3001", "desc": "Brick 2 x 4", "color": "black", "shape": "box",
         "x": 0, "y": 0, "z": 0, "w": 4, "d": 2, "h": 3, "in_10698": true}
      ]
    }
  ]
}
```
- `part`: real LDraw/BrickLink part number (e.g. 3001 brick 2x4, 3010 brick 1x4, 3004 brick 1x2, 3005 brick 1x1, 3020 plate 2x4, 3710 plate 1x4, 3023 plate 1x2, 3024 plate 1x1, 3069b tile 1x2, 2431 tile 1x4, 3068b tile 2x2, 3070b tile 1x1, 4073 round plate 1x1, 3062b round brick 1x1, 3941 round brick 2x2, 4589 cone 1x1, 2429c01 hinge plate 1x4 ...).
  The part's footprint `w x d x h` must match the real part (rotated as needed).
- `shape`: `box` (studs on top), `tile` (smooth top, no studs), `round` (cylinder, studs on top), `round_tile` (cylinder, smooth), `cone`.
- `color`: one of `black, dark_bluish_grey, light_bluish_grey, white, dark_red, reddish_brown, dark_tan, tan, dark_blue, dark_green, orange, trans_clear, trans_orange, trans_yellow`.
- `in_10698`: false if the part/colour is NOT in LEGO Classic 10698 (must be bought separately, e.g. hinges).
- Open doors/drawers: model them in their OPEN position (a door opened 90° = box with swapped w/d placed beside the hinge side; a drawer slid out = shifted to negative y).
- Steps: 3–10 new parts per step, built bottom-up the way a kid would build it. 6–14 steps per model.

## Palette rules (client)
Dark, calm, one solid colour per element, never rainbow. Black / dark bluish grey / light bluish grey dominate; white only where the real appliance is white; tiny warm accents allowed (orange, trans_orange, dark_red). Minifigure scale (~4–7 cm tall). No base plate / foundation under the model.

## LEGO Classic 10698 (790 pcs) — rough colour stock
~48 black, ~18 dark bluish grey, ~31 reddish brown, ~16 dark blue, ~30 dark green, ~14 dark red, ~20 trans-clear, plenty of white / light bluish grey / tan. No hinges, no printed parts, no minifigures. Has 1x2x2 window frames, tyres/rims, 1x1 round plates, cones, 2x2 round bricks, tiles 1x2/2x2.
