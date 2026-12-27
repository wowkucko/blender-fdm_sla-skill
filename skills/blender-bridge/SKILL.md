---
name: blender-bridge
description: Connect to and drive the Blender that is open on this Windows PC through the "Freebuff Bridge" add-on (127.0.0.1:9876). Use for any Blender task - modelling, sculpting by script, inspecting or changing the open scene, viewport screenshots, renders, STL export, 3D-print preparation - or when the user mentions the bridge, "bridge mód", or an open Blender window. Also use it whenever any part of a human is modelled or corrected - figure, statue, bust, body, head, face, neck, hand, fingers, foot ("emberi test", "fej", "arc", "kéz", "ujjak") - because it holds the anatomical base meshes that this work must start from.
---

# Blender bridge

The add-on keeps a local TCP server in the open Blender. `scripts/bridge.ps1` (next to this file) is the client. It starts together with Blender; if the port does not answer, ask the user to open Blender and check the "Bridge" tab in the 3D view sidebar (N key). On a PC without the add-on, the user has to install it first; it is not part of this skill.

> **Human body, head, face, hand or foot? ALWAYS start from the anatomical base meshes in `assets/human/`, never from primitives.** Read `references/human-anatomy.md` first. Load the parts with `scripts/human_base.py`, bend hands with `scripts/hand_pose.py`, fit a head to photos with `scripts/fit_head.py`. This also holds for small figures, for corrections of older models with home-made heads or hands, and for work in the user's open window.

## Calls (PowerShell; works from Git Bash too)

`$B` = absolute path of `scripts/bridge.ps1` in this skill's folder.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File $B ping
powershell -NoProfile -ExecutionPolicy Bypass -File $B info
powershell -NoProfile -ExecutionPolicy Bypass -File $B exec -File script.py
powershell -NoProfile -ExecutionPolicy Bypass -Command "& '$B' exec -File script.py -Wait 110"
powershell -NoProfile -ExecutionPolicy Bypass -Command "& '$B' view -Args_ @{path='C:\abs\live.png'} -Wait 60"
```

- `exec` runs Python on Blender's main thread and returns whatever the script puts in `result` (JSON-friendly values). It makes an undo checkpoint.
- Default wait is 20 s, set `-Wait` for more. A `busy` reply means that Blender was occupied and the command was cancelled; it does not run later.
- Parameters go in `-Args_` (with the underscore). Paths must be absolute.
- Other commands (`eval`, `render`, `dims`, `unit`, `check`, `validate`, `export`, `snapshot`, `restore`, `diff`) are documented at the top of the add-on: `%APPDATA%\Blender Foundation\Blender\<version>\scripts\addons\blender_bridge_addon.py`.
- The add-on reports sizes with the scene's unit scale (`mm_per_unit`, 1000 by default). Check it before trusting any millimetre value.

## Way of working that proved good

0. **Something to be printed?** Before modelling, clarify whether it is for FDM or SLA (`print-method` skill) unless the user or the scene's `print_method` note already says so. Wall thickness, connectors and cuts depend on it.
1. **Start:** `ping`, then `info`, then a `view`. Look at what is open before changing anything.
2. **Heavy work runs in a separate background Blender**, not in the user's window, which would freeze:
   `"C:\Program Files\Blender Foundation\Blender 4.4\blender.exe" -b --factory-startup -P script.py -- args`
   Its Python has numpy, mathutils and openvdb. Save results as `.npz` and load only the finished mesh through the bridge with `foreach_set`.
3. **At most two or three heavy jobs at once** on the PC this was written on (6 cores, 16 GB RAM, GTX 970, Cycles with CUDA); check the hardware on other machines.
4. **Check by looking, close up.** Render after every visible change and read the picture. A view of the whole model hides faults: look at every hand, edge and seam separately, from all sides, beside the reference (see "Checking tools"). For printable parts also re-import the STL and check: one piece, no bad edges, wall thickness, fit.
5. **Precise shapes** (objects, clothes, connectors; for people see the rule above): script-built signed distance fields turned into a mesh with openvdb gave cleaner results than imitating mouse sculpting.

6. **People, clothes, vehicles or a decorated base from pictures:** read `references/figures-from-pictures.md` first. It holds the measuring method, the close-up checklist and a table of typical faults with their cures. For the people in them also read `references/human-anatomy.md`.
7. **Braid, cape, chain, rope, mail, movable joint, leather or bark surface:** the `model-toolbox` skill has ready scripts for these; use them before building such a piece from scratch.

## Checking tools

Without Git Bash, run every background script with the PowerShell runner, which finds the newest installed Blender: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\bg.ps1 <absolute path of the script> <arguments>`.

Background scripts in `scripts/`; parts can be a folder, `.npz` (v, q), `.stl` or a saved `.blend`. Details at the top of each file.

```bash
B="/c/Program Files/Blender Foundation/Blender 4.4/blender.exe"; S=<this skill's folder>/scripts
b(){ s=$1; shift; "$B" -b --factory-startup --python-exit-code 1 -P $S/$s.py -- "$@" > $s.log 2>&1; r=$?; grep -E "^(VIEWS|COMPARE|ASSEMBLY|CONTACT|GROUPS|OVERHANG|PROBLEM|ALL GOOD)|Error" $s.log; [ $r = 0 ] || echo "$s FAILED, see $s.log"; return $r; }
b views round.png model.blend --scene MyScene --turn 8           # all round; without --scene other scenes are included
b views close.png model.blend --scene MyScene --cols 3 --close 280/5/60/-70/20/140 --close 80/5/60/60/20/140
b compare cmp.png 600 "photo.jpg|350,380,510,560|render.png|350,380,510,560" "photo2.jpg||render2.png|mirror"
b audit model.blend --scene MyScene --base Base                                 # closed, shells, contacts, size, overhang; --walls for thickness
```

- Before the final delivery run all of them on the finished meshes, not on drafts: thinning a mesh or a late fix can break something again.
- Human parts, same way of calling (details in `references/human-anatomy.md`): `b human_base list`, `b human_base export head head.npz --scale 6 --subdiv 1`, `b hand_pose demo hands.png`, `b fit_head fit photos.json out/head --scale 6`. Their result lines start with PART, SHEET, HAND, CLASH, HEAD, FIT, FAR, WARNING: see the `.log`.
- `signature.py` + `replace_meshes.py`: update the user's open scene only if nothing in it was changed since the last saved copy. Move cameras and lights together with the model, then save a new numbered copy and run `audit` on that file.

## Traps that cost time

- **Old pictures.** If a render or build fails, the previous file is still there and looks like the result. Delete the output first, do not hide exit codes behind `| grep` or `; exit 0`, and compare the picture with what was changed.
- **A build step that fails must stop the chain:** `build && finish`, otherwise the finishing step quietly processes the old mesh.
- **One Cycles render at a time.** Two at once ran out of memory on the GTX 970 with an 11-million-triangle scene. CPU builds can run beside it, up to three heavy jobs altogether.
- **Rebuild only what changed**, independent parts in parallel; keep a backup folder of the last delivered state.
- Changing the number of random values drawn in a script reshuffles everything after it: check the whole part again, not only the spot that was fixed.

## Rules for the user's session

- Do not delete or overwrite the user's objects, scenes or files unasked. Put new work in its own scene or collection.
- Never save over the open file. Save numbered copies with `scripts/save_copy.py`.
- Do not open another .blend or start a new file in the user's window without asking: unsaved work would be lost.
- `nanobind` leak messages from background runs are harmless.
