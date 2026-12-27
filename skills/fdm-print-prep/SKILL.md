---
name: fdm-print-prep
description: Design and prepare a 3D model for FDM/FFF (filament) printing on the user's Bambu Lab P1P - design rules for walls, overhangs and bridges, splitting so that hardly any support is needed, FDM connectors (lying pins, filament or metal rods, magnets, screws with inserts, dovetails, snap fits), choosing the print orientation, layer checks, and slicing with Bambu Studio to measure support, time and filament. Use whenever a model, STL or Blender object is to be printed in filament (PLA, PETG, ABS, TPU), or for questions about FDM supports, tolerances, connectors or Bambu Studio preparation. If the process is still open, use print-method first.
---

# FDM print preparation

**Goal: the part should need no support at all, or as little as possible, and none on visible faces.** Get there in this order: change the shape, then the orientation, then cut the part; supports are the last resort.

Not decided yet whether FDM or SLA? Ask first (`print-method` skill). Read `references/fdm-rules.md` before modelling: it holds the design rules, snap-fit rules, figure tips and the sources.

Scripts work on binary STL files in millimetres, z up, front = -Y. They run in a background Blender through `bg.ps1` of the `blender-bridge` skill, never in the user's window (tested with Blender 5.2):

```powershell
$bg = "<plugin folder>\skills\blender-bridge\scripts\bg.ps1"; $s = "<plugin folder>\skills\fdm-print-prep\scripts"     # absolute paths
function Run-Bg { powershell -NoProfile -ExecutionPolicy Bypass -File $bg @args }
Run-Bg "$s\check.py" "C:\abs\part.stl"
```

## Printer and slicer

Bambu Lab P1P, 0.4 mm nozzle (taken from the user's Bambu Studio settings; if they name another printer, use that one's values and pass `--machine`, `--process`). Build volume 256 x 256 x 250 mm, the front left corner of 18 x 28 mm is not printable. Line width 0.42 mm, layer 0.2 mm. The user's own filament preset is "SUNLU PETG Flow Rate Calibrated".

## Order of work

1. **Design for it.** Apply the rules below while modelling, not afterwards. One closed volume per part.
2. **`orient.py part.stl [--load x y z]`** - shortlist of directions with the least space under overhangs. `--load` = direction of pull or of bending open. Decide the direction BEFORE placing connectors.
3. **Still a lot of overhang?** Cut the part so that each piece lies on its cut face: **`split.py part.stl out --cut z=40 --type dowel`**. Must say OK. `--main-only` when the plane also crosses an arm or a coat. Several cuts: run it again on the pieces.
4. **The rest in one call: `prep.py outdir piece1.stl piece2.stl ... --pins out_pins.stl [--try 3]`** orients, checks and slices all pieces, three jobs at a time, and prints one line per piece. `--try 3` slices the best three directions of each piece and keeps the one with the least support. Prefer this to calling the scripts one after the other; the single calls below are for a closer look at one piece.
   - **`orient.py piece.stl --pick 1 --write piece_p.stl`** for every piece, then **`check.py piece_p.stl`**. Read the overhang, island, bridge, wall and column lines; `NO BLOCKING FAULT` is not the same as good.
   - **`slice.py out.3mf piece_p.stl ... pins.stl`** - real slicing. Compare variants by `support ... g` and time, and tell the user those numbers. Try `--support off` when check.py lists no overhangs and no islands.
5. **`coupon.py coupon.stl`** once per filament: the user prints it (about 20 minutes) and says which notch number goes in by hand without wobble; pass that gap as `--gap`.
6. Render the pieces and the assembled model and look at them. Deliver the STLs in print pose, the .3mf, and the support settings in one or two sentences.

`fit.py` of the resin skill reports PROBLEM for flat cuts, because the two faces touch by design. `split.py` checks the fit itself.

**Times** with 1.4 million triangles, one job alone: check 4 s, split 15 s, orient 16 s, slicing about 25 s; starting Blender costs 2-3 s per call. So decide the cuts first, run independent cuts in parallel (three at most), and do not thin the mesh just for speed.

## Design rules (0.4 mm nozzle)

| Topic | Value |
|---|---|
| Walls | at least 0.8 mm (two lines); 1.2-1.6 mm for anything handled; 2.4 mm and more where strength counts; multiples of the line width |
| Overhang | up to 45 degrees from vertical free; beyond that change the shape, turn or cut |
| Bridge | up to 5 mm clean, up to 10 mm usable, longer needs support or an arch |
| Upright pins and columns | 4 mm when short, 5 mm and more otherwise, with a rounded or chamfered root |
| Holes | at least 2 mm; add 0.4 mm to the diameter up to 10 mm; drill where it must be exact; horizontal holes as a teardrop |
| Raised or engraved detail | 1.2 mm wide, 0.4 mm deep; engrave rather than emboss |
| Bottom edge | 45 degree chamfer of 0.4-0.6 mm, never a fillet (a fillet is an overhang); it also swallows the elephant's foot |
| Gap per side | 0.2 mm for connectors to push in and glue, 0.3-0.5 mm for parts that move |
| Strength | weakest between layers: load along the layers, no thin upright pegs, no critical section parallel to the plate |
| Whole part | below about 20 mm in all directions keep the shape simple; large thin walls get ribs |

**Ways to get rid of a support, in this order:** 45 degree chamfer instead of a shelf; teardrop, diamond or arch instead of a round hole; ribs or a bracket below a ledge; let hair, cloth and arms touch the body; a flat base; another orientation; a cut at the widest place so that both halves lie on it; an arm or sword as a piece of its own that prints lying.

## Connectors: which one?

| `--type` | Use it for | Remember |
|---|---|---|
| `dowel` (default) | almost everything, figures too | Octagonal pin that prints LYING: layers run along it, it does not snap off like a peg. Both halves have a flat cut face and need no support. Two pins, or the octagon itself, stop turning |
| `rod` | thin necks, arms, ankles; load | A piece of 1.75 mm filament or a metal rod; `--size` is the real diameter |
| `magnet` | parts to take off again | Mark the polarity before gluing. Default 6 x 2 mm; use the size the user really has |
| `screw` | load, repeated opening | M3 with heat-set insert; `--insert` is the hole from the insert maker's data sheet, `--grip` the material under the head. The head recess goes right through the upper half: hide it |
| `dovetail` | long, flat joints, sliding lids | Slide direction upright on the plate, open end of the slot down = no support |
| `peg` | only when one half prints with the peg up anyway (figure on its base) | At least 5 mm thick, breaks between layers. Prefer `dowel` |
| `none` | cut with glue | Add a dowel if alignment matters |
| snap fit | clips, housings | Model by hand after the rules in `references/fdm-rules.md`; PETG or ABS, not PLA; the clip has to print lying |

Useful options: `--count`, `--size`, `--depth`, `--gap`, `--at u v u v` (places in the cut plane, as printed by an earlier run), `--upright` when the halves print with the cut face standing (sockets become teardrops). Not enough room: the script says so; take `rod` instead of making a pin thinner than 4 mm.

## Supports

- They come from **Bambu Studio**, not from Blender: never model them into the STL.
- When some remain: tree supports (`--support auto`); `--support plate` when they must not stand on the part itself. Compare both.
- Same material as the part: 0.2 mm top distance (profile default). If they are hard to remove, raise it in steps of 0.02 mm. Only with a second material that does not stick (PLA under PETG or the other way round, or a support filament; needs an AMS) 0 mm gives a clean underside.
- The profile's threshold angle of 30 degrees counts from the horizontal: Bambu Studio supports less than the 45 degree design rule, so a face between the two prints without support but rougher.
- Islands always need support or a changed shape. A tall narrow part or little contact: brim.
- Supported faces come out rough. Put them underneath or at the back and say where they are.

## What the scripts cannot tell

- `check.py` measures in 0.3 mm steps: overhang areas are approximate, and it does not know cooling, speed or filament.
- "Space under overhangs" in `orient.py` is an upper estimate for comparing directions; tree supports use far less. The number to quote is the one from `slice.py`.
- A successful slice is not a print. Print the coupon and the smallest pair of pieces first.
- Never start a print or send anything to the printer; the user does that in Bambu Studio after looking through the layer preview.
