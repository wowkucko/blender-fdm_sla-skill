# Building a figure or statue from reference pictures

Read this before modelling people, clothes, vehicles or a decorated base from photos or renders. It comes from a 1:6 motorcycle statue that needed three rounds, because faults the user saw at once had not been noticed. Every rule below stands for a real fault.

## 1. Before modelling

- **People start from the anatomical base meshes**, never from primitives: `human-anatomy.md`. Braids, capes, chains and surface textures have ready scripts in the `model-toolbox` skill.
- **FDM or resin?** Settle it first (`print-method` skill). For FDM, hair, fingers, straps and folds have to be built thicker and with 45 degree undersides from the start: see "Figures and statues in FDM" in `fdm-print-prep/references/fdm-rules.md`.
- **Solve the camera of every reference picture** (position, focal length) from points that can be recognised in several pictures. Then every shape can be measured in the pictures and rendered from exactly the same place.
- **Check whether a picture is mirrored** and whether the pictures agree. AI renders of the same object often contradict each other (repeats of a pattern, position of a plate). Decide on one regular solution and tell the user.
- **Measure, never guess.** Trace outlines and convert them with the camera. A boy's head became too fat because only the near cheek was measured and the far one was assumed (about 2 mm per side at 1:6). Check width, depth and height separately, on BOTH sides.
- Write down what no picture shows (inside of cuffs, back of a seat, under the coat) and shape it as it would be in reality.
- When the user describes a detail ("the thumbs lie on the inner edge of the rim", "he grips the bar from below"), check it against the picture and model exactly that.

## 2. Looking: the check that was missing

A picture of the whole figure hides nearly everything. After each build, and again on the FINAL meshes:

1. `compare.py`: photo crop above render crop, same camera, about 600 px high, one crop per item: face, each hand, each cuff, pockets, collar or hood, hair, buckles, hem, pattern of the base.
2. `views.py --turn 8`: all round, then `--close` from behind, from above, from slightly below, and between neighbouring parts.
3. Go through this list and answer each line from a close-up, not from memory:
   - Hands: right number of fingers, thumb on the correct side, does it touch what it holds, does the wrist continue the forearm?
   - Head: turned the right way on the neck, width against the picture, both cheeks, ears, hairline.
   - Straps, belts, goggles: a separate band all round? Hair or cloth continues on both sides, no bare skin, no gap?
   - Clothes: pocket and flap edges whole, cuffs closed UNDERNEATH too, hems without torn tongues, hood closes at the nape.
   - Anything that floats, sticks out like a thorn, or ends abruptly?
   - Hidden sides: between leg and sidecar, behind the backrest, under the coat.
4. Fix, rebuild, and look at the SAME crops again. Go on until a full round finds nothing new.

Report the remaining differences honestly instead of "matches the picture".

## 3. Faults that script-built shapes produce, and the cure

| What it looks like | Cause | Cure |
|---|---|---|
| Notch or hole in an unrelated part (underside of both cuffs missing) | A cutting shape, here the coat opening, also reaches another limb | Limit every cut to its area and exclude neighbours explicitly; look at everything inside the box of the cut |
| Ragged pocket flap, patches showing through | Folds or padding under the patch are higher than the patch | Outside of the patch at least 1 mm above the highest fold; keep the padding below it; give the edge a closed rolled border |
| Thorns of trousers through the coat | Inner layer has its own folds | Clip the inner layer to the outer one minus about 1.5 mm |
| Drop or tongue hanging in the air | A fold was added after the cut, or beyond the edge of the cloth | Add folds first, cut last; no folds past the edge |
| Square corner where cloth meets a seat | Box-shaped cut | Rounded, tapering cut; let the cloth touch the seat |
| Lock of hair floating off the head | Starting point computed on a rough ellipsoid | Start locks on the real surface (ray cast), inside it by 1-2 mm |
| Bare skin above or below a strap | Hair ends at the strap | Strands run under the strap, the next row starts directly below it; the strap itself lies close to the skull |
| Visible step in long hair | One layer ends in a row of thick tips | Leave out the last short rows, cover the edge with longer locks of varying length, pointed tips |
| Dark hole in the hair | Scalp mass cut off too high | Extend the mass until it is hidden under the strap or the strands |
| Stitches look half sunk | Offset smaller than the relief of the cloth | Raise the row by the cloth's relief |
| A whole part disappears in the union | A tiny hole in the mesh lets the volume leak | Close holes before turning a mesh into a volume; `audit.py` reports "empty as a volume" |

## 4. Base

- Measure the farthest point of the figure from the base centre and make the base larger; `audit.py --base NAME` gives the smallest reserve. "Nothing may overhang" also covers posts, handlebars and exhausts.
- Wheels stand in the ruts: compare the centre of each contact patch with the centre line of the rut, and let the tyre sink in by about 0.2 mm so that it touches.
- Unroll the pattern of the rim from the pictures (angle against height), trace it once and repeat it.
- Things too thin to print (wire, rope) are left out if the user agrees; leave shallow grooves where they will sit.
- Tell the user when the size changes a lot or when a part no longer fits the printer.
