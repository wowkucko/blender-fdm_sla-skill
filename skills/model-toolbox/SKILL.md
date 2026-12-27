---
name: model-toolbox
description: Ready-made building blocks for 3D models that are hard to model by hand - hair braids, draped cloth (capes, skirts, blankets), chains, ropes and chain mail, movable ball and pin joints, real surface textures (leather, bark, stone, fabric) pressed into the mesh, a look-up atlas of human muscles and bones, and clean quad remeshing. Use while modelling or finishing a figure, statue or printable part in Blender whenever one of these is needed (Hungarian - hajfonat, ruha, köpeny, lánc, kötél, láncing, ízület, felület, textúra, izom, anatómia, remesh), before building it from scratch.
---

# Model toolbox

Scripts that make one finished, closed piece in millimetres (z up, front = -Y), to be placed on the model afterwards. They run in a separate background Blender, never in the user's window. Tested with Blender 4.4 on Windows only.

## Set up once per PC

`powershell -NoProfile -ExecutionPolicy Bypass -File "<this skill's folder>\scripts\setup.ps1"`

It downloads the free tools listed at the end into `%USERPROFILE%\blender-eszkozok` (about 110 MB, 500 MB on disk; other place: `$env:MODEL_TOOLS`), each pinned to one version and checked by SHA-256. Nothing gets installed into Blender. Run without missing parts it only reports `present`. On a PC where the folder is missing, ask the user before downloading. `braid`, `drape`, the chains and the rope work without it; mail needs `plume`, `joint` needs `click`, `quads` needs `autoremesher`, `anatomy` needs `zanatomy` (`-Only plume,click` fetches just these).

## Calls

```bash
B="/c/Program Files/Blender Foundation/Blender 4.4/blender.exe"; S="<this skill's folder>/scripts"
t(){ "$B" -b --factory-startup --python-exit-code 1 -P "$S/$1.py" -- "${@:2}" 2>&1 | grep -vE "^Blender|^$|nanobind|leaked|skipped|^Saved|Time: "; }
```

(PowerShell only: `bg.ps1` of the `blender-bridge` skill.) Every script explains all its options at the top of the file.

| Need | Call | Time |
|---|---|---|
| Three-strand braid with band and tuft | `t braid out.stl --points x y z x y z ... --picture p.png` | 10 s |
| Chain, anchor chain | `t chain out.stl --kind chain --points ... --size 1.2 [--closed] [--fuse .1]` | 1-30 s |
| Rope, cord | `t chain out.stl --kind rope --points ... --size 3` | 5 s |
| Chain mail on a body | `t chain out.stl --kind mail --points <closed outline in front of the body> --size 1 --drape body.stl --offset -.3` | 5 s |
| Cape, skirt, blanket, hood | `t drape body.stl out.stl --size 90 90 --round --hole 8.5 --z 62 --stiff .5 --thickness 1.2` | 1 min |
| Movable joint | `t joint limb.stl outdir --at x y z --axis x y z [--type pin]` | 5 s |
| Leather, bark, stone ... | `t surface --search leather`, then `t surface in.stl out.stl --material Leather037 --tile 25 --depth .5` | 30 s |
| Which muscle is where | `t anatomy --find deltoid --height 75`, `t anatomy --near x y z --height 75`, `t anatomy --picture p.png --names deltoid` | 10-25 s |
| Clean quad mesh | `t quads in.stl out.obj --quads 20000` | 10 s and up |

Work with real coordinates of the model: export the body from the scene as STL, take the points for a braid or chain from its surface, and load the result back through the bridge. Look at the `--picture` and then at the piece ON the model, close up.

## Choosing well

- **FDM or resin first** (`print-method`). Resin: wire 0.8 mm or more, cloth 1-1.5 mm thick, relief at least 0.15 mm deep. FDM: no fine chain or mail (use a rope or a relief), cloth 2 mm and more, relief at least 0.4 mm deep with details above 0.8 mm. These limits are rules of thumb, not test prints.
- **Static figure:** pieces must be anchored. Let a braid start 1-2 mm inside the head, use `--fuse` for chains (the links then touch and form one solid), and lay mail with a negative `--offset` so that rings grow into the body. Then run `audit.py` of `blender-bridge`.
- **Moving chain:** leave `--fuse` out and read `closest distance`. Below about 0.15 mm the links stick together in print; the mail weave is tight, so mail is for static figures.
- **Cloth** falls straight down and stays where it lands. With a neck hole start it just above the shoulders (`--z`), hole slightly larger than the neck. If the script warns that it slid to the ground, make the hole smaller. Fitted clothes (trousers, gloves, tight shirts) are built from the body surface instead.
- **Joints** need a closed mesh and room: the script says how thick the wall around the socket is. Read `the parts run into each other by`; it must be 0. A ball that snaps in can crack brittle resin: use tough resin or filament, and print one test joint first. The 0.2 mm gap is the add-on's default, not measured on the user's printers.
- **Surfaces** go on before cutting and hollowing. Restrict them with `--box`, keep sockets, tenons and resting faces smooth. The first use of a material downloads 5-30 MB.
- **Anatomy** is for looking and measuring. The body itself always starts from the base meshes of the `blender-bridge` skill (`references/human-anatomy.md`); the atlas tells which muscle to push and by how much: where a muscle starts and ends, what lies at a point, how it bulges. It is one lean adult man with hanging arms, so other builds, ages and poses still have to be judged from references. The first call takes half a minute and stores a small copy.
- **Quads** are a base for posing and sculpting. AutoRemesher returns about a third to a half of the number asked for, so ask for more, and fine relief gets lost: never put the result in place of a finished detailed part.
- At most two or three scripts at once. Pictures queue up by themselves, because several background Blenders starting OpenGL at the same moment crashed one of them.

## Where the tools come from

Not part of this plugin; `setup.ps1` and `surface.py` fetch them from the publishers.

| Tool | Licence | Meaning for the user |
|---|---|---|
| Plume ALFATORA 3.49.0, Click Joints 0.1.14 (extensions.blender.org) | GPL-3.0 | The licence covers the add-ons, not the models made with them |
| AutoRemesher 1.2.0 (github.com/huxingyi/autoremesher) | MIT | free |
| Z-Anatomy (github.com/Z-Anatomy) | CC BY-SA 4.0, some parts non-commercial | Reference only; do not build its meshes into a model that is sold or shared without checking |
| ambientCG materials | CC0 | free, also for sale |
| UVtools (used by `sliced.py` in `resin-print-prep`) | AGPL-3.0 | the user installs it: `winget install PTRTECH.UVtools` |

Braids, chains, ropes and cloth are this plugin's own scripts. The cloth uses Blender's built-in simulation.
