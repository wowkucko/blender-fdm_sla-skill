# FDM design rules, with their sources

Looked up December 2026. [B] = Bitfab design guide (PDF, p. = page), [H] = Hubs articles on FDM, snap fits and interlocking joints, [P] = Prusa "Modeling with 3D printing in mind", [BS] = the Bambu Studio 2.8 profile "0.20mm Standard @BBL P1P" as installed. "Own" = own choice, not from a source; change it when test prints say otherwise.

## Numbers and where they come from

| Topic | Source values | Used here |
|---|---|---|
| Wall | [B p.13] thinnest 0.8 mm, recommended 2.4 mm and more, multiples of 0.4 mm. [P] below one line nothing prints; 2 lines = 0.9 mm, 3 = 1.35 mm | 0.8 / 1.2-1.6 (own) / 2.4 mm |
| Overhang | [B p.16] and [H] support beyond 45 degrees. [P] 45-60 degrees print cleanly depending on nozzle and settings. [BS] support threshold 30 degrees from horizontal | design to 45; check.py reports from about 51 degrees |
| Bridge | [B p.16] up to 10 mm without support. [H] always some sag beyond 5 mm | 5 clean, 10 the limit |
| Hole | [B p.14] at least 2 mm, prints too small, add 0.4 mm to the diameter up to 10 mm, drill or ream if exact. [H] same effect, no number | as [B] |
| Upright pin | [B p.14] at least 4 mm if short, thicker if long. [H] below 5 mm only outlines and weak: use a bought pin in a drilled hole; fillet at the root | 4 mm lying dowel, 5 mm fixed peg |
| Detail | [B p.15] embossed and engraved at least 1.2 mm wide, 0.4 mm high or deep; prefer engraving | as [B] |
| Accuracy | [B p.12] +-0.5 %, at least +-0.5 mm (a service's promise). [P] 0.2 mm on their printers | test with coupon.py |
| Gap | [H] 0.5 mm for snap fits and interlocking parts. [P] start at 0.3 mm for moving parts. Maker sources 0.15-0.25 mm for pegs | 0.2 mm per side for push-in and glue (own, to be tested); 0.3-0.5 mm moving |
| Small parts | [B p.11] below 20 x 20 x 20 mm only simple shapes | as [B] |
| Strength | [B p.19], [H], [P] weakest between layers; no long pins or critical sections across Z | dowels print lying |
| Bottom edge | [H] 45 degree chamfer against the elephant's foot. [P] chamfer, because a fillet there is a steep overhang. [BS] compensates 0.15 mm | chamfer 0.4-0.6 mm |
| Support | [BS] tree (auto), top distance 0.2 mm, 2 interface layers, side distance 0.35 mm, off by default | slice.py switches it on |

The sources disagree on gaps and accuracy because printers and filaments differ. That is why the coupon comes before a print with many joints.

## Finish and orientation

- Best faces: top and vertical ones; the bottom takes the texture of the plate; sloping and supported undersides are the coarsest [B p.18]. Put the finest detail on top or on upright faces, for example a face upright and never downwards.
- Shallow slopes near the top show steps. Turn the part, or use 0.12 mm layers or variable layer height there.
- Holes in several directions: keep the blind, the small and the important ones upright [H].
- Every part needs a flat bottom, otherwise the slicer has to support everything [B p.18].
- Make cylinders with enough sides (chord error below 0.05 mm), or facets become visible.

## Snap fits (model by hand)

- Clip prints LYING, so that it bends along the layers; a clip that stands upright breaks at a layer [H].
- Gap 0.5 mm to start with, width at least 5 mm, root radius at least half of the root thickness, thinner towards the tip [H]. Hook depth about 1 mm, lead-in slope 30-45 degrees (own).
- It must be relaxed when closed; it bends only while closing [H].
- PETG, ABS or nylon; PLA only for clips that are closed once or twice. Lugs beside the clip take the shear load [H].
- Print one clip alone and open and close it 20 times before the whole housing.

## Figures and statues in FDM

- **Cut along the clothing:** neck under the collar, waist at the belt, wrist at the cuff, boots at the hem. The cut must be a flat plane; `--main-only` keeps a nearby arm out of it.
- **Head:** lies on the neck face, looks sideways. Chin and nose are the usual overhangs: fill the space under the chin gently, or tip the neck plane back by 10-20 degrees so that the face points slightly up.
- **Arms, weapons, tools:** pieces of their own, printed lying, joined with a rod or a 4 mm dowel. Give an arm a flat of 2-3 mm on the hidden side.
- **Hair and cloth:** thick closed locks and folds lying on the body, tips blunt and at least 1.2 mm thick, undersides at 45 degrees or merged into the body. Loose strands belong in resin.
- **Fingers:** together or around the object they hold; at small scales a mitten with engraved lines.
- **Glasses, straps, reins:** engraved or raised by 0.4-0.8 mm on the surface, or made of wire.
- **Exaggerate** relief: seams, pockets, eyes and wrinkles at least 0.4 mm deep and 1.2 mm wide, otherwise the layers swallow them.
- **Base:** FDM is ideal for it, flat side down, rim pattern as engraving. Cut a base that is wider than 256 mm along its pattern and join it with dovetails or dowels.
- **Colours:** parts of different colour can be separate pieces; that saves painting and purge waste.
- **Mixed job:** head, hands and small parts in resin, body and base in FDM. Give the resin side the peg (gap 0.2 mm to the FDM socket) or join with a metal rod.

## Not available

The Monash University PDF "Section 6 - FDM Printing Basics", which the user named, refused automated download (December 2026), so nothing here comes from it. If the user supplies the file, compare it with the table above.

## Links

- Bitfab: https://bitfab.io/wp-content/uploads/2018/08/Design-for-3D-printing-ebook.pdf
- Hubs: https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/ , https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/ , https://www.hubs.com/knowledge-base/how-design-interlocking-joints-fastening-3d-printed-parts/
- Prusa: https://help.prusa3d.com/en/article/modeling-with-3d-printing-in-mind_164135/
