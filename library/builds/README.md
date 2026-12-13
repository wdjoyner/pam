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
| `sheepdog` | quadruped | 1.1 | woolly white body and head (a lamb at a glance), floppy ears, short hanging tail; Shepard in `projects/abe-isaac` |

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

# Sea builds

Phase C5b. `sea.json` holds the builds of the three sea families;
`pam/sea_shapes.py` reads it (and so do the validator, the tracer,
`trace_replay.py` and `trace2blender.py`). A cast entry names one with
`"build"` and `"figure_type"` `swimmer`, `clam` or `octopus`.

| Build | Family | Length | Parts |
|---|---|---|---|
| `dogshark` | swimmer | 4.2 | white belly, tall dorsal fin, forked tail, gill slits, teeth that always show; stands `upright` |
| `fish` | swimmer | 0.7 | round and silver, a fan tail |
| `dolphin` | swimmer | 6.5 | rostrum, blowhole, fluke |
| `clam` | clam | 1.5 | two ribbed shells, eyes on stalks inside |
| `octopus` | octopus | 3.0 | mantle, eight tapering arms |

## Keys

| Key | Meaning |
|---|---|
| `family` | `swimmer` (`SwimmerGraph`), `clam` (`ClamGraph`) or `octopus` (`OctopusGraph`), all in `pam/sea.py` |
| `length` | how long (a clam: how wide; an octopus: about its span) it is at cast `scale` 1, in stage units, so `scale` means what it does for a person |
| `head` | `radius`, in pose units (the size of its eyes' frame and of the bubble's anchor) |
| `standing` | the pose it takes when the cast gives none |
| `colors` | `coat`, `outline`, `eye`, `mouth`, and by family `belly`, `fin`, `teeth`, `gill` (swimmer), `rib`, `inside`, `flesh`, `white` (clam), `far`, `white` (octopus), `bubble` (the fill of its speech bubble); a cast entry's `style` may override any of them |
| `spine` | (swimmer) where the eight spine joints are along the body, 0 (snout) to 1 |
| `profile` | (swimmer) the body's half-width along the body: `[[t, half-width], ...]`, both as fractions of the length |
| `belly` | (swimmer) how much of the body's depth the pale belly covers (0: none) |
| `dorsal`, `pectoral` | (swimmer) fins: `at` (where along the body), `height` or `length`, `base` or `width`, `sweep` |
| `tail` | (swimmer) `style` (`forked`, `fan`, `fluke`), `upper`, `lower`, `width` |
| `gills`, `blowhole` | (swimmer) how many gill slits; where the blowhole is |
| `mouth` | (swimmer) `at`, `width`, `gape`, `teeth` (`always`, or true: when the mouth opens) |
| `eye` | `at` and `up` (swimmer), `size`, `stalk` (clam) |
| `wave` | (swimmer) the swim wave: `amp` (of the length, at the tail, for `wave` 1), `waves` (how many along the body), `rate` (cycles a second at rest), `idle` (the `wave` at rest) |
| `shell` | (clam) `height` and `depth` of the upper and the lower shell (of its width), `open` (degrees at `mouth_open` 1), `ribs` |
| `mantle`, `arms` | (octopus) the mantle's `height` and `width`; the arms' `length`, `width` (at the root) and `tip` |

To add a build, add an entry here and run `pytest -k c5b`: every sea
build is checked in every pose of its family.
