---
name: print-method
description: Ask whether a 3D model is meant for FDM (filament) or SLA (resin) printing BEFORE designing, splitting or preparing it, and design accordingly. Use at the start of every job that models, changes, splits, adds connectors to or prepares a physical object, figure, statue or part for 3D printing when the user has not said which process it is for, and when they switch from one process to the other or mix both.
---

# FDM or SLA? Ask first

The process decides wall thickness, connectors, where the model is cut and how supports work. Finding out afterwards means modelling twice.

## The question

1. **Already answered?** Do not ask again when the user said it in this conversation ("gyantára", "FDM", "filament", "resin", "Bambu", "Saturn", "Chitubox"), or when the open Blender scene carries the note from step 3. Just say in one line which one you are working to.
2. **Otherwise ask before the first modelling step**, with the question tool (AskUserQuestion) when there is one, in the user's language, together with any other question you need. In Hungarian:
   - Question: "Milyen nyomtatásra szánod a modellt?"
   - "FDM (Bambu Lab P1P, filament)": strong and large, few supports; details from about 0.8-1.2 mm, visible layers
   - "SLA (Elegoo Saturn 4 Ultra, gyanta)": finest detail, thin parts possible; brittle, washing and curing, hollowing
   - "Vegyes": for example the base in FDM and the figure in resin; ask or suggest which part goes where
   
   For FDM also ask for the filament (PETG and PLA behave differently at snap fits and supports) and, only if it matters, whether the part carries load and in which direction.
   
   Do not ask for things that are only viewed or rendered. If the user does not know yet, recommend one with a reason; design to the FDM limits when it has to work on both, because those are the stricter ones for walls and overhangs.
3. **Write the answer down** so that later steps and sessions find it: through the bridge, on your own scene or collection, `scene["print_method"] = "FDM"` (or `"SLA"`); in a mixed job on each object, `obj["print_method"] = ...`. Name export folders and files accordingly (`..._FDM_...`).
4. **Go on with the right skill:** FDM → `fdm-print-prep`, SLA → `resin-print-prep`. Never use the resin rules (hollowing, drains, 15-30 degree tilt, 0.4 mm walls, supports in the STL) for an FDM part, or the other way round.

## What changes in the design

| | SLA (Saturn 4 Ultra) | FDM (P1P, 0.4 mm nozzle) |
|---|---|---|
| Thinnest wall / free detail | 0.4 / 0.6 mm | 0.8 mm at the very least, 1.2 mm and more for anything handled, 2.4 mm where it must be strong |
| Free-standing pins, fingers, strands | thicken to about 1 mm | 4-5 mm if upright; thinner ones lie flat, merge into the body, or become a metal rod or filament |
| Raised or engraved detail | fractions of a millimetre | at least 1.2 mm wide and 0.4 mm deep; engraving prints better than embossing |
| Connectors | the part itself slides into the other one (`nest.py`), gap 0.08 mm at the edge, 0.15 mm inside; pegs or metal pins only where there is no room | separate lying pins, magnets, screws, dovetails; gap 0.2 mm, tested with `coupon.py` |
| Orientation | tilted, no large face parallel to the plate | big flat face ON the plate, load along the layers |
| Overhang | everything that starts in mid-air needs a tip | free up to 45 degrees, bridges up to 5-10 mm: design supports away |
| Supports | made by `support.py`, part of the STL | made by Bambu Studio (tree), never part of the STL |
| Inside | hollow with drain holes | solid mesh; the slicer sets walls and infill |
| Where to cut | hidden under clothing, hair or armour first, along a crease or edge second, a visible cut only as the last resort | flat faces that become the bottom of each piece |
| Build volume | 218 x 122 x 220 mm | 256 x 256 x 250 mm |

## Switching a finished model to the other process

- **SLA → FDM** is a redesign, not an export: start from the unhollowed, unsupported solid without drains, thicken thin parts, replace the pegs, cut again along flat faces, then `fdm-print-prep` from step 1. Tell the user which details get lost or have to be exaggerated.
- **FDM → SLA**: hollow it, add drains, reduce the gaps to 0.15 mm, then `resin-print-prep`. Check the smaller build volume first.
