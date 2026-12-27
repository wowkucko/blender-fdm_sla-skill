# People: always start from the anatomical base

Read this before modelling any part of a human body: whole figure, bust, head, face, neck, hand, finger, foot. Heads and hands built from spheres, capsules and smooth unions looked wrong after every correction; bending a real anatomical mesh gave a believable result in the first round. **Never build them from primitives, also not "for now" or because they are small.** Cartoon characters start here too: exaggerate the proportions of the base.

Clothes, hair and accessories are built on top as before (`figures-from-pictures.md`). A body part that is fully hidden under clothes may stay simple, but take its proportions from the base body.

## Parts and scripts

`b` = the background runner from SKILL.md; or `bg.ps1`. All lengths in mm, z up, front -Y. `--scale 6` = 1:6.

```bash
b human_base list                                         # the parts, sizes, origins
b human_base sheet parts.png                              # picture of them
b human_base export body_male body.npz --scale 6 --subdiv 1
b human_base export hand handL.stl --scale 6 --subdiv 2 --side L
b hand_pose demo hands.png                                # rest, relaxed, grip, fist, point
b hand_pose pose joints.json hand.npz                     # own joints -> skinned hand
b fit_head marks marks.png                                # which points of the head can be used
b fit_head fit photos.json out/head --scale 6             # head bent to the photos + cameras
```

| Part | Use |
|---|---|
| `head` | faces that change (mouth open, smile, likeness): its loops follow the muscles |
| `head_sculpt` | same face, even quads, for sculpting on |
| `body_male`, `body_female` | proportions, bare or tightly dressed parts, base for clothes; about 169 and 164 cm tall |
| `hand`, `foot` | every visible hand and foot; finer than those of the bodies. `--side` gives the other side |
| `eye`, `jaw` | eyeball (scale it to 24 mm real size), rows of teeth for an open mouth |
| `skull` | skulls, and checking where bone lies under the skin |

Bend the light level (0 or 1) and subdivide afterwards; the scanned forms are in level 1. In the user's open window: `import human_base as hb; hb.add('head', scale=6)` through the bridge (put the `scripts` folder on `sys.path` first), in its own collection.

Muscles: when bare arms, torso or legs are posed, tensed or made stronger than the base body, look up what lies where with `anatomy.py` of the `model-toolbox` skill (`--find`, `--near`, `--picture`). It is an atlas for looking and measuring; the mesh itself still comes from the parts above.

Children: a small adult is not a child. Head larger against the body (about 1:6 at eight years, 1:7.5 in adults), larger eyes, lower face shorter, thinner neck, softer nose and chin. Measure it in the photo.

## Head from photos

1. Read the marks off the photo close up, 12 or more, with `.L` / `.R` = the PERSON'S left and right. Leave out what is not visible.
2. `fit_head fit`. It solves the camera of every photo (position and focal length, all together with the shape), then bends the head with a thin plate spline: it passes near the marks and bends as little as possible in between, so the surface stays smooth and anatomical. Self-test with a known head: 3.4 mm off before, 0.4 mm after with three photos (real size).
3. `FAR ...` lines are marks that do not go with the others: first look whether they were misread. `WARNING ... left and right exchanged`: mirrored picture or mixed-up names. Raise `--stiff` if the surface gets wavy.
4. One photo does not give depth: nose length, cheek and back of the head come from the base. Take a second direction if there is one, otherwise compare the outline (cheek, jaw, chin) by eye.
5. Render from the solved camera (in the `.json`: `location`, `rotation`, `fov_long_side`) and put it beside the photo with `compare.py`. Then look at it from all sides with `views.py --turn 8`: a face can match the photo and still be crooked from the other side.
6. Mouth open or smile: turn the lower jaw about the axis through both ear openings first, with weights that spread softly over the cheeks (harmonic, see below), and fit the marks after that.

Not covered by the script: outlines as constraints, glasses, hair, asymmetric expressions (`--sym 0.2` loosens the symmetry).

**Eyes**
- No hollow behind the eyes. Put in the eyeball and fill the socket solidly behind it, so that no light falls through and no sealed void remains for resin.
- Limit the depth of the eye opening: the eyeball stands right behind the lids. At 1:6 a deep slot turns into a black hole.
- Eyeballs stay round. `fit_head` moves and scales them but does not bend them.
- Iris and pupil as a shallow step, both eyes looking at the same point.

**Neck**
- Check its length against the photos: measure chin to collar and ear to shoulder in the picture, not from the base body. A neck that is too long or too short spoils the likeness more than the nose does.
- The neck leans forward. It runs on 10-15 mm into the collar, without a gap in front.

## Hands

- **Bend along curved bone chains with harmonic weights, not with rigid segments.** Rigid segments give sausages with kinks. `hand_pose` does it: rounded curve through wrist, knuckle, middle joint, end joint, tip; skin weights spread like heat over the surface; a short smoothing where fingers and palm meet.
- **Where from:** `hp.bend(hp.GRIP, side, scale)` gives joints from angles, `hp.place(...)` moves them to the wrist; or take the joints from the object that is held: joint axis = surface of the object + `hp.radius(scale)`. All four fingers of a hand differ in bend and height; equal ones look like a rake.
- **Fingers have different thickness:** thumb thickest, then middle and forefinger, ring finger, little finger clearly thinner; every finger thins towards the tip and is thicker at the joints. The base has this; never even it out, `thickness={'little': .9}` only for small corrections.
- **Nails and creases must be visible** at the final size: nail with an edge all round, three fine lines on the back of the middle and end joints, one on the inside. `detail=1` is made for 1:6; go up to 1.5 for smaller scales, down to 0.5 for 1:1.
- `hp.clash(J)` tells which fingers run into each other. It does not know the held object: check that separately.
- Limits: thumb more than about 40 degrees across the palm folds the skin at its base; a straight finger beside a full fist gets thin at its root. Look at it, and repair with a small filled ball or fewer degrees.
- **Cuff:** it ends BEHIND the wrist and shows a dark gap all round the arm. No finger and no edge of the palm may cut into the hem. Check from above, below and from the thumb side.
- Thumb on the right side? Seen from the back of the hand, fingers up, the thumb of the left hand points to the right.

## Checking

- Same camera as the photo, photo and render side by side, one crop each for face, both eyes, every hand, neck and collar.
- Then all round, 360 degrees, and close-ups from below and behind.
- Ears, both cheeks, chin against the outline in the photo; hands against the object they hold.

## For printing

- Parts are closed, but eyeballs, head, hand and sleeve are separate shells that overlap: join them into one solid before slicing, with a voxel of about 0.1 mm at 1:6. 0.2 mm swallows eyelids, nails and creases.
- Do not decimate faces and hands too much: decimate body, clothes and base instead, or give head and hands their own, much weaker setting (deviation under about 0.02 mm). Look at eyes and nails again afterwards.
- `audit.py` on the finished meshes; for resin also look for sealed voids behind eyes and in the mouth (`resin-print-prep`). For FDM fingers must be thickened or kept together: `fdm-print-prep/references/fdm-rules.md`.
