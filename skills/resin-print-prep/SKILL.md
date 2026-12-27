---
name: resin-print-prep
description: Prepare a 3D model for resin (SLA/MSLA) printing on the user's Elegoo Saturn 4 Ultra 12K - splitting into parts that slide into each other with hidden seams (leg into the skirt, neck into the collar), fit testing, wall thickness, hollowing with drain holes, finding and filling sealed voids, checking that resin drains and the inside can be washed, choosing the print orientation, hidden support marks, generating supports and a raft, layer-by-layer checks, and checking the finished sliced .ctb or .goo file for islands, resin traps and suction cups. Use whenever a model, STL or Blender object is to be printed in resin, when a sliced resin file is to be checked, or for questions about resin supports, orientation, hollowing, drains or Chitubox preparation. Not for filament (FDM) printing, that is fdm-print-prep; if the process is still open, use print-method first.
---

# Resin print preparation

**Only for resin.** If the user has not said whether the model is for FDM or SLA, ask first (`print-method` skill). For filament use `fdm-print-prep`.

Scripts work on binary STL files in millimetres, z up, front = -Y. Run them with background Blender (tested with 4.4 and 5.2; never in the user's window; for that see the `blender-bridge` skill):

```bash
B="/c/Program Files/Blender Foundation/Blender 4.4/blender.exe"; S="<this skill's folder>/scripts"   # absolute path; adjust B to the installed Blender version
r(){ "$B" -b --factory-startup --python-exit-code 1 -P "$S/$1.py" -- "${@:2}" 2>&1 | grep -vE "^Blender|^$|quit|nanobind|leaked|skipped"; }
```

Without Git Bash (PowerShell only), use the runner that finds the newest installed Blender by itself: `powershell -NoProfile -ExecutionPolicy Bypass -File "<plugin folder>\skills\blender-bridge\scripts\bg.ps1" "<this skill's folder>\scripts\fit.py" upper.stl lower.stl`

## Printer and slicer

Elegoo Saturn 4 Ultra 12K: build volume 218.88 x 122.88 x 220 mm, pixels 19 x 24 um, tilting vat. Slicer: Chitubox Pro. Turning a finished part around the vertical axis on the plate is fine; tilting it is not.

## Order of work

1. **Split** (if needed) **with hidden joints: `r nest ...`**, see "Where and how to split". A plain visible cut is the last resort. Must end with `NEST OK` for every joint.
2. **`r fit upper.stl lower.stl`** - only for joints made another way (pegs along z); `nest` tests its own joints. Assembled coordinates, joined along z. Must say OK.
3. **`r visibility a.stl b.stl ...`** - all SOLID parts together, assembled. Writes `<part>.vis.npz`; everything that hides marks depends on it.
4. **`r orient part.stl`** - shortlist of directions as lean/turn. Look at the best few, do not follow blindly.
5. **`r hollow part.stl part_h.stl --lean L --turn T --vis part.vis.npz --drains 4 [--avoid pegs.json] [--bore holes.json]`** - only for bulky parts. Hollowing depends on the direction, so repeat it when lean/turn change.
   **Then always `r cavity part_h.stl part_c.stl --lean L --turn T --vis part.vis.npz --avoid part_h.drains.json pegs.json --drill`** - also for every model that arrives already hollow or is built from overlapping pieces (there first without an output file and without `--drill`: it only reports). It fills sealed voids up to 0.5 ml (`--fill`), cuts the missing holes on hidden skin and measures again. Must end with `CAVITIES OK`. Go on with `part_c.stl`; if it cut holes, add `part_c.drains.json` to `--avoid` of `support`. On the user's own hollow model show the suggested holes and ask before drilling, above all if one is ON VISIBLE SKIN.
6. **`r pose part_c.stl part_p.stl --lean L --turn T --vis part.vis.npz`**
7. **`r support part_p.stl part_s.stl --vis part_p.vis.npz --avoid part_h.drains.json pegs.json --pose part_p.pose.json [--fine]`** - **the user wants many light tips, not few thick ones: keep the default style.** It adds tips where the load is high instead of thickening them. `--fine` for hair, faces and other delicate parts. `--style strong` (0.30-0.55 mm necks) only if light tips have failed in a real print. `--face x0 x1 y0 y1 z0 z1` (part coordinates) keeps tips off a face except where it really starts in mid-air. Read the `load:`, `tips:` and `trunks:` lines: no tip over the limit, no trunk too weak, the raft in 1 piece. `PROBLEM tips over the limit`: change the lean, hollow or split the part.
8. **`r check part_p.stl --sup part_s.sup.npz`** - integrity, suction pockets, wall thickness, islands, posts cutting into the part. Final pass with real layers: `--only-islands --px .06 --layer .05` (split tall parts into slabs of about 40 mm that overlap by 1 mm, `--z 0 41` / `--z 40 81` ..., and run them side by side: each needs under 1 GB and roughly 1-5 minutes). The layers are cut exactly, as a slicer does it.
9. **Fit test again** on the hollowed parts (sockets and tenons must be untouched by hollowing, drains and tips), render the supported part from several sides and the assembled bust, and look at the pictures.
10. **After slicing in Chitubox: `r sliced plate.ctb`** - reads the finished file with UVtools (only reads it) and prints the print settings, islands, resin traps and suction cups with height and place on the plate. `--quick` looks for islands only (about 40 s); the full check of a 12K plate took 3.5 minutes, so run it in the background. Offer it whenever the user has a sliced file. Needs UVtools installed (`winget install PTRTECH.UVtools`). Tiny islands are normal in finely detailed models; look at the listed ones in the slicer's layer view before calling them faults.

Run two or three parts in parallel at most (16 GB RAM); of the slabs of `check --only-islands` four are fine. Look at the free memory first, the user's own Blender and slicer need theirs. Each script takes roughly 10-130 s per part with 1-2.5 million triangles.

## Rules of thumb

| Topic | Value |
|---|---|
| Supported wall / free-standing detail | at least 0.4 / 0.6 mm; thicken strands and rings to about 1 mm |
| Hollow wall | 3 mm (2 mm is the minimum) |
| Seams | hidden first, along a crease second, visible cut last; the inner part keeps its full section at the edge, so no shoulder and no step |
| Tenon (`nest`) | the limb itself goes on into the other part: 5-12 mm deep, slightly tapered, chamfered end, flat against turning; at least 4 mm thick at its weakest place, else a metal pin |
| Gap of a hidden joint | 0.08 mm at the edge, 0.15 mm inside, 1.5 mm wall around the socket |
| Pegs | only where there is no room for a tenon: 8-12 mm thick, D-shaped or two pegs against turning, rounded root, chamfered socket |
| Gap | 0.15 mm around pegs, 0.2 mm on resting faces |
| Drains | 3.5-5 mm, at least two per room, one at the DEEPEST point of the room in the print pose |
| Inside of hollow parts | no sealed void; at least two openings per room, 2 mm or wider all the way, no nook more than 25 mm off the stream between two openings; nothing left inside in the best position |
| Drain places | sockets, straight through pegs, resting faces, underside, under hair or armour |
| Tilt | 15-30 degrees is often best for hiding marks: the overhang moves to the underside. Compare several with `orient` and `check --quick`; avoid large faces parallel to the plate |
| Tips | many and light: neck 0.20-0.30 mm, at most 0.25 on visible skin, up to 0.40 on hidden skin only where no further tip fits; ball ends 0.08 mm deep, marks about 0.27-0.32 mm across; 2.2 mm apart, closer where the load is high, never under 1.1 mm |
| Posts | the thickness sits here, not at the skin: twigs run into arms, arms into cross-braced trunks of 1.0-3.0 mm sized by load, up to 12 tips each; part 5 mm above the raft |
| Raft | **one connected hexagon grid, 1 mm thick** (the user's choice: stable, and the scraper gets under all of it at once): cells 6 mm, bars 1.2 mm, solid rim with an edge that slopes under. `--raft`, `--hex`, `--bar` |
| Islands | none; every place that starts in mid-air needs a tip |

## Where and how to split

**The user does not want seams that need filler.** Do it like figure designers: one part slides INTO the other and the edge lies where the shape already has a line. Look for the place in this order, and go down only when the one above is impossible:

1. **Hidden:** under clothing, hair, armour, a belt or a bag, where one part really goes under the other: leg up into the skirt, arm into the sleeve, neck into the collar, head under the hair, foot into the trouser leg.
2. **Natural line:** along a crease or edge of the shape: cuff, collar, boot top, belt, strap, border between skin and cloth, armpit fold. The seam can be seen but reads as part of the design.
3. **Visible cut:** across smooth skin or cloth, only if 1 and 2 are impossible. Tell the user BEFORE cutting where it will show and that it may need filler, and offer alternatives (another place, printing in one piece).

`nest.py` does all three. Without output files it only rates the seam, so compare several places first (two or three runs side by side):

```bash
r nest leg.stl skirt.stl [leg_out.stl skirt_out.stl]                                  # two separate closed bodies that overlap or touch: the best case
r nest body.stl [in_out.stl outer_out.stl] --inner x y z --outer x y z                # one fused body: finds the crease between the two skin points
r nest body.stl [in_out.stl outer_out.stl] --plane px py pz nx ny nz --inner x y z    # last resort, plain cut; n points from the inner to the outer part
```

- **Keep the sculpt's own parts as separate bodies as long as possible.** Leg and skirt that were never fused give the cleanest seam. If the user's model or the Blender scene still has them apart, use those, not the fused export.
- When you design a figure yourself, plan the joints while modelling: run the limb 10-15 mm on inside the garment. Bodies, heads and hands come from the anatomical base meshes of the `blender-bridge` skill (`references/human-anatomy.md`); keep their detail when remeshing (about 0.1 mm voxel at 1:6, hardly any decimation).
- Read the result: `SEAM HIDDEN / NATURAL / PARTLY VISIBLE / VISIBLE CUT`, the MEASURED gap at the edge, the tenon at its weakest place, `sliding out: colliding` (must be 0). `in the way` means that the part is trapped: split the outer part, give another `--dir`, or take another seam. If the parts meet in several places (`NOTE`), look at each.
- Three or more parts: make one joint after the other and go on with the output files. The way in of each joint must stay free when the others are already assembled; write down the order of assembly for the user.
- Split first, then `visibility`, `hollow`, `cavity`, `support`. Keep drains, tips and hollowing away from tenon and socket; a tenon may be drilled through as a drain, its sides not.
- Always render every seam close up, assembled and cut open, before going on. Use FLAT shading: with smooth shading the long thin triangles that a Boolean leaves show as dark slits that are not there.

## Before splitting: is the model itself sound?

Run `audit.py --walls` of the `blender-bridge` skill on the finished assembly (in groups of parts with `--only`, two or three at once). Every part closed, no loose shells unless intended, one contact group, nothing past the base.

- Check wall thickness AFTER thinning the mesh; pointed hair tips and glasses frames are the usual weak spots. State the share below 0.4 and 0.6 mm in the report.
- Parts that only touch need a real overlap (some tenths of a millimetre) or a peg; `CONTACT` lists the overlap volume, a few mm3 is just a touch.
- Leave wire, rope and similar out of the print and give them a shallow groove.
- Compare the size of every part with the build volume early. A round base wider than about 218 mm has to be cut into segments; plan the cuts along joints of its pattern.

## Lessons learned

- A tilted room whose drains are not at its lowest point is a sealed cup until the layers reach them. `check` lists this as sealed pockets; small ones (under about 100 mm2) are acceptable.
- Two drains side by side near the plate are not enough: the part hangs upside down, so the far end of the room is a bowl that keeps resin, and no washing liquid passes through it. `cavity` shows this as `hanging on the plate` and `off the stream`; one more hole at the far end cures both.
- `cavity` is geometry only: thick resin runs slowly and clings, so still tell the user to turn the part while it drains, to flush it with a syringe through one hole until clean liquid comes out of the other, to let it dry, and to cure the inside with a UV light through the holes. The 2 mm and 25 mm limits are rules of thumb, not measurements. Openings of 8 mm and more count as open space and are not rated.
- A seam can only disappear where the shape has a line. In the middle of a smooth thigh or cheek every cut shows, however tight it is; `nest` calls that VISIBLE CUT.
- `nest` on a FUSED body finds the crease within about 0.1-0.3 mm and follows it on a 0.2 mm grid, so on a vague crease the edge may look slightly wavy close up; use a finer `--px`, or separate bodies. Two contacts close together (chin and neck at once) give a ragged tenon: look at it cut open even if it says OK.
- The gaps 0.08 and 0.15 mm are ASSUMPTIONS, not measured on this printer. Resin swells and shrinks, and exposure changes the fit. Print one small joint first; too tight: `--rim .12 --gap .2`, loose: `--rim .05 --gap .1`. Write the values that worked into the project notes.
- Do not reach for filler or sanding on a tight joint: paint the parts separately, keep paint off tenon and socket, then glue.
- Do not leave reinforcement lumps hanging from the roof of a room: they start in mid-air.
- Drains can be placed on visible-looking spots of a part if the neighbour covers them. Verify on the assembled model, including the rim of the hole.
- Say honestly where support marks stay visible: count front, side and back separately (`support` prints this). "Hidden" must not mean "hidden from the front only".
- Keep contacts off pegs, sockets and drains, and off faces except for real mid-air starts.
- A bit that `check` reports as hanging free may be an artefact of 0.06 mm pixels when it is thinner than about 0.1 mm2; slice that spot alone at 0.02 mm before changing anything. The coarse pass (0.15 mm pixels) can miss a slanted 0.2-0.3 mm tip and report the bit it carries as hanging: the pass with 0.06 mm decides.
- Look at close-up renders of the supports: walls of posts and tips on the face do not show up in the numbers.
- Supports are separate overlapping shells in the STL. They cannot be edited one by one in Chitubox, so always deliver the unsupported pose too, and ask the user to look through the layer preview.
- Be honest: these checks are not the slicer and not a print. Tip strength depends on the resin; print the smallest, sturdiest part first.

## Support tips: what the sources say (looked up December 2026)

- Ball ends leave small bumps that sand off, plain cones leave pits that need filler (Anycubic support comparison).
- Neck: TitanCraft light/medium/heavy 0.25/0.35/0.45 mm; Mr Resin 0.20-0.30/0.35-0.50/0.60-0.80 mm; Resin & Rolls 0.3 mm fine, 0.5 mm structural. Tough or ABS-like resin: about 0.05 mm more (Dreaming3D).
- Depth: 0.07 mm (TitanCraft), 0.1 mm visible and 0.15 mm hidden (Resin & Rolls); Mr Resin goes deeper, 0.15-0.5 mm.
- Removal (Mr Resin): wash, 15-30 s in 40-50 C water, cut with flush cutters, never pull; only then the final UV cure.

## Load model in `support.py`

Layer pull = 0.053 N/mm2 x layer area. Source: Xu et al., J. Manuf. Sci. Eng. 143 (2021) 051008, table 10: 118.6 N at 2189 mm2, 225.0 N at 4378 mm2, 346.7 N at 6567 mm2, straight pull from a coated rigid vat; a tilting film vat probably needs less. Sealed pockets count like solid area (suction), the weight of the part is added (about 1 % of the pull, so it hardly matters). The pull of each connected piece is spread over its own tips with the tilting moment. Arms are sized for bending, trunks for tension and for buckling between braces under half of the pull; the stiffness of uncured resin (`--green` 300 MPa) is an ASSUMPTION too. Not modelled: peeling at one edge first, speed, how well the raft sticks to the plate. The allowed 10 MPa for uncured resin is an ASSUMPTION, not a measurement. If tips snap, lower `--allow` first (more tips), then raise `--necks`; if everything holds easily, raise `--allow`.
