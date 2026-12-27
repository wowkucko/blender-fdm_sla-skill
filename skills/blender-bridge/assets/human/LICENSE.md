# Human Base Meshes: source and licence

- Source: "Human Base Meshes" asset bundle v1.4.1 by the Blender community and Blender Studio (blender.org, demo files / asset bundles).
- Licence: **CC0 (public domain)**, free for any use, also commercial, no attribution needed. Checked in the bundle itself: its README says "All provided assets are public domain under the CC0 license", and the asset metadata of every mesh taken over says CC0.
- Author in the metadata of the meshes used here: Dan Ulrich (realistic set, made from scan data).
- Left out: planar, primitive and stylized sets and the loose skeleton. The bundle also carries a stray text about the CC BY licence of the character "Rain", on which its stylized female body is based; nothing of that is used here.

| File | Original object | Changes |
|---|---|---|
| `body_male.npz`, `body_female.npz` | GEO-body_male_realistic, GEO-body_female_realistic, with eyes | detail levels 0 and 1 of 3 |
| `head.npz` | GEO-head_animation_realistic, with eyes | levels 0 and 1 (all there are) |
| `head_sculpt.npz` | GEO-head_sculpting_realistic, with eyes | levels 0 and 1 (all) |
| `hand.npz`, `foot.npz` | Hand - Realistic, Foot - Realistic | levels 0 and 1 (all) |
| `eye.npz`, `skull.npz`, `jaw.npz` | Eye, Skull, Jaw - Realistic | base level |
| `hand_rig.npz`, `head_marks.json` | made for this skill | joints and skin weights of the hand; named points on the head |

Format (read it with `scripts/human_base.py`): millimetres in real size, 16-bit steps (about 0.03 mm on a body), stored as differences; quads, a triangle repeats its last index.
