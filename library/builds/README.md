# Quadruped builds

Phase C5a of `pam-characters-wardrobe-props_plan.tex`. A *build* is a
species or a breed on the dog's 19-joint skeleton: a cast entry names one
with `"build"` (`"figure_type"` `quadruped`, `dog` or `cat`). The file
`quadrupeds.json` holds them all; `pam/animal_shapes.py` reads it (and so
do the validator, the tracer and `trace2blender.py`). A dog or a cat with
no build, or with a build that is not here, is drawn as before.

| Build | Family | Withers | Parts |
|---|---|---|---|
| `kitten` | cat | 0.45 | CatGraph, tabby |
| `cat` | cat | 0.85 | CatGraph, gray tabby |
| `siamese` | cat | 0.85 | CatGraph, `points` markings, blue eyes |
| `poodle` | quadruped | 1.3 | floppy ears, topknot, pompoms on legs and tail |
| `retriever` | quadruped | 1.85 | floppy ears, plume tail |
| `donkey` | quadruped | 3.4 | long muzzle, long ears (inner ear), mane, hooves, tufted tail |
| `bull` | quadruped | 4.0 | horns, hooves, tufted tail, heavy body |
| `ram` | quadruped | 2.6 | curled horns, woolly body, dark face and legs, hooves |

## Keys

| Key | Meaning |
|---|---|
| `family` | `cat`: drawn by `CatGraph` (`pam/cat.py`) with the build's `style`; `quadruped`: drawn by `QuadrupedGraph` (`pam/quadruped.py`) |
| `withers` | the height of the back at the shoulders at cast `scale` 1, in stage units: a person at scale 1 stands about 5.9 units tall, so `scale` means the same for an animal as for a person |
| `style` | (cat builds) CatGraph's style keys: `coat`, `markings` (`tabby`, `tuxedo`, `points`), `marking_color`, `eye_color`, ... |
| `proportions` | `length` (the body and the hips, front to back), `height` (up from the floor: longer legs, a higher back), `neck` (the neck and head, out from the front of the spine), `tail`; each 1.0 for the dog. They stretch every quadruped pose about the floor (`animal_shapes.build_pose`). |
| `head` | `radius` (of the cranium, in pose units), `muzzle` (`[length, height]` in head radii), `droop` (degrees the muzzle points down), `topknot` (a poodle's, in head radii) |
| `body` | `top` and `belly` (above and below the spine, in pose units), `round` (how rounded the outline is), `wool` (a scalloped, woolly outline) |
| `legs` | `width` (stroke, as the dog's `edge_width`), `pompoms` (radius of a pompom on each leg) |
| `hooves` | true: hooves on the four feet (and nostrils on the muzzle) |
| `mane` | true: a short mane along the top of the neck |
| `horns` | `bull` (two curved horns) or `ram` (a curled horn) |
| `ears` | `style` (`long`, `floppy`, `small`), `length` and `width` in head radii. The ears' angles are part of the face (`pam/face.py`): a state of each ear, `rest` by default |
| `tail` | `style` (`hang`: hangs from the rump; `joint`: curves up to the skeleton's tail joint; `plume`: as `joint`, thicker), `length` (of a hanging tail), `width`, `tuft`, `pompom` |
| `standing` | the pose it stands in (`dog_standing`) |
| `colors` | `coat`, `muzzle`, `nose`, `ear`, `inner_ear`, `mane`, `hoof`, `horn`, `head`, `leg`, `tail`, `eye`, `outline`; a cast entry's `style` may override any of them |

To add a build, add an entry here and run `pytest -k c5a`: every quadruped
pose must keep its feet on the floor, and the build's parts are drawn in
the gallery `galleries/animals/animal_builds.json`.
