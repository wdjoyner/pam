# Milestone 11g: independent verification of the Blender animals

Fable, December 26, 2026. Main at `e65ca02` (after #122 and #123).

**Result.** Every output frame of the three approved 11a reference scenes is
inside the 11g limits table, with one exception: the heel-to-sole length
stretches slightly more than the figures accepted in review-11d (finding 1).
A second failure is outside the films (finding 2). Each of the seven
deliberate faults trips its own check. Four visual warnings need David's
disposition. Nothing was fixed here.

## How it was checked

The checks are new: `library/blender/acceptance`. They read the saved,
evaluated scene on every Blender frame (`sample.py`) and compare it
(`checks.py`) with the trace through `trace_replay.Replay`, with the
`rig.json` manifests read as plain JSON, and with a contact schedule read
from the trace: a paw in the same place on two or more trace frames running
is standing. They import none of `contract.solve`, the importer,
`pam/quadruped_gait`, `pam/gait`, `shepard/check`, `donkey/check`,
`donkey/ride`, `verify_import` or `tests/quadruped_walk_probe`.

Traces were recorded on `e65ca02` with `review-11a/record_baseline.py`.
Each was built three ways: the film build (`--quadrupeds auto
--quadruped-skins auto`), the same with `--parity`, and the rigid control
(`--parity` alone).

| Scene | Trace frames | Blender frames checked | Seek frames |
|---|---:|---:|---:|
| Balak and Balaam 1 | 858 | 1,716 | 335 |
| Abraham and Isaac 3 | 913 | 1,826 | 219 |
| Abraham and Isaac 6 | 1,599 | 3,198 | 308 |

## The limits table, worst value on any frame

`-` means the scene has nothing of that kind (Abraham 3 has no planted walk;
only Balak 1 has a rider). Film and `--parity` builds agree to the digits
shown unless two values are given.

| Row | Check | Limit | Balak 1 | Abraham 3 | Abraham 6 |
|---|---|---:|---:|---:|---:|
| 1 | Rigid control, joints against the trace | 0.002 | 0.0003 | 0.0008 | 0.0008 |
| 1 | Rigid control, props against the trace (existing exemption kept) | 0.005 | 0.0019 | 0.0020 | 0.0021 |
| 2 | Rig joints against the replay, native frames (`--parity`) | 0.002 | 0.0003 | 0.0006 | 0.0003 |
| 2 | Rig against the rigid control in the same file (film build) | 0.02 | 0.0107 | 0.0006 | 0.0047 |
| 2 | Inferred: mouth, nose, withers, back sockets (`--parity`) | 0.002 | 0.0002 | 0.0006 | 0.0002 |
| 2 | Inferred: soles under the paws, level; depth lane | 0.005; 0.0001 | 0.0000 | 0.0000 | 0.0000 |
| 2 | Cue frames: shown, hidden, facing, on the right frame | exact | exact | exact | exact |
| 2 | Endpoints of each move (`--parity`) | 0.002 | 0.0002 | 0.0002 | 0.0003 |
| 3 | Fixed-length bones in a planted walk, 3D | 0.5% | 0.47% | - | 0.47% |
| 3 | Forelegs from straight in a planted walk | 2° | 0.02° | - | 0.04° |
| 3 | Build scale of the rig against the traced size | 0.0001 | 0.0000 | 0.0000 | 0.0000 |
| 3 | Ordinary poses against the 11a ranges, trace frames | 0.005 | 0.0006 | 0.0009 | 0.0006 |
| 4 | Drift of a sole in stance | 0.005 | 0.0001 | - | 0.0001 |
| 4 | Gap or penetration of a sole in stance | 0.005 | 0.0000 | - | 0.0000 |
| 4 | Fewest legs in stance | 2 | 2 | - | 2 |
| 4 | Lowest point of a swinging sole (below the floor fails) | -0.005 | +0.0016 | - | 0.0000 |
| 4 | Cadence, steps a second | 1 to 3 | 2.8 to 3.0 | - | 1.6 to 2.6 |
| 5 | Rider's hip against the saddle socket | 0.005 | 0.0002 | - | - |
| 5 | Rider's depth against the animal's lane | 0.0001 | 0.0000 | - | - |
| 5 | Worn, held and carried props against their joint | 0.005 | 0.0040 film, 0.0019 parity | 0.0020 | 0.0021 |
| 6 | One face per shown head, render and viewport | exact | exact | exact | exact |
| 6 | Speech bubble in front of an eye, the nose or an ear tip | 0 frames | 0 | 0 | 0 |
| 6 | Speech bubble cut by the frame | 0.002 | 0 | 0 | 0 |
| 7 | Seeking: visibility | exact | exact | exact | exact |
| 7 | Seeking: anchors against the sequential pass | 0.0001 | 0.0000 | 0.0000 | 0.0000 |

Build scale across the three trot forms (a step of its own, a timed block,
an untimed `parallel` block) is checked on `tests/milestone11g/animals.json`
with a sheepdog and a donkey: 0.0000 on every frame.

All numbers, with frames, are in `results/`.

## Failures

**1. Heel to sole stretches a little more than was accepted.** Review-11d
accepted up to 5% in front and 14% behind on Shepard, 3% and 8% on the
donkey. In the films:

| Animal | Leg | Accepted | Measured | Where (Blender) |
|---|---|---:|---:|---|
| Donkey, Balak 1 | front | 3% | 3.4% | 26 frames in three walks, worst at 703 |
| Donkey, Balak 1 | rear | 8% | 8.2% | one frame, 715 |
| Shepard, Abraham 6 | front | 5% | 5.4% | 4 frames, worst at 2651 |
| Shepard, Abraham 6 | rear | 14% | 15.9% | 63 frames in three walks, worst at 2663 |

Same in the `--parity` builds. I measured against the length on each walk's
first frame. Review-11d does not record what it measured against, so part of
the difference may be the definition. Owner: Opus and Astra (the rig keeps
the sole flat under the paw). It needs either a fix or David's acceptance of
the larger figures.

**2. Not in the films: a rider and a meter leave a donkey that trots by
default as a step of its own, or in an untimed `parallel` block.** On
`tests/milestone11g/animals.json` the rider's hip is up to 0.050 from the
saddle in the film build (0.012 with `--parity`) and the meter up to 0.039
from her head (film build only), against 0.005. A timed block is clean.
Both films time every ridden move, so neither shows it. Owner: Opus.

Both are strict `xfail`s in `tests/test_11g_acceptance.py`.

## Visual warnings for David

| | Warning | Where | Disposition |
|---|---|---|---|
| A | **Rear feet barely leave the ground in the planted walk.** A swing carries the donkey's rear hooves 0.013 to 0.015 high (front 0.049) and Shepard's rear paws 0.007 to 0.023 (front 0.025). So a foot within 0.005 of the floor, and not in stance, is up to 0.22 from its stance in mid-walk (donkey) and 0.16 (Shepard). Review-11d called this "landing", saw 0.066 on its test walks and set no limit. No standing foot slides. | Balak 1, all five walks; Abraham 6, walks at Blender 2637 and 2871 (the walk at 1061 lifts 0.023) | |
| B | **The meter's base is inside her head**, up to 0.15 deep, on every frame she wears it. It is a flat picture on the middle plane of her head, where RIDE.md moved it. RIDE.md says the meter touches nothing on her. | Balak 1, Blender 69 to 1715 | |
| C | **One in-between frame of a fast change of pose** has Shepard's lower foreleg 8.9% shorter than anything 11a measured. Smaller cases: Balak 1 at 1106, 1108, 1406, 1408 (1.5%); Abraham 3 (0.6%). 11a measured trace frames only. | Abraham 6, Blender 728 | |
| D | **Both eyes outside the picture** while the animal is shown: entrances, exits and close shots. No frame has the animal's own body in front of both eyes or its nose, and nothing else in front of an eye, the nose or an ear tip. | Balak 1: 57 to 337, 511 to 560, 1615 to 1716. Abraham 3: 33 to 85, 1157 to 1204, 1748 to 1826. Abraham 6: 1877 to 1936, 2283 to 2438, 3013 to 3198 | |

## Accepted exceptions, as seen

* Shoulder link: up to 9.8% (accepted 14%).
* Meter on a finished donkey: 0.042 above its traced place, as RIDE.md
  says. The prop check allows exactly that offset and no other.
* Balaam through the donkey (until Milestone 12): thighs, shins, chest
  block and tunic on every riding frame; right shoe and sandal strap at 837
  to 1109 (RIDE.md's 814 to 1075, before #122 lengthened the film); the left
  ankle too at 833 to 971 and 1541 to 1551; one sample as he gets off
  (1383); his head and `shape.s1` at 1459 to 1463 (RIDE.md's 1437).
* Default trots slide: Shepard's five in Abraham 3 and one in Abraham 6, the
  donkey's step back in Balak 1. Reported, no limit.
* People's natural walk, Balak 1: ten walks, 876 frames, one ankle still on
  every frame, the first-frame turn 0.00 (accepted up to 0.07).
* Shepard touches nothing in Abraham 3 or 6. The donkey's party touches
  nothing but what is listed above.

## Test the tests

Each fault is put into the saved film build in memory, and the same checks
run on a window of frames before and after. Balak 1 has all seven. Abraham 6
(Shepard) has the five that apply to it, and all five trip.

| Fault | What was done | Own check | Worst | Limit | Frames (Blender) | Also tripped |
|---|---|---|---:|---:|---|---|
| Collapse a leg | Upper left foreleg at 0.7 of its length | `proportion.bone` | 30% | 0.5% | 661 to 687 | drift, gap, rig against control |
| Slide a hoof | Donkey pushed 0.03 along the road while planted | `foot.drift` | 0.030 | 0.005 | 668 to 677 | prop, seat, rig against control |
| Hide a face | Her skin not rendered | `visible.face` | 1 | 0 | 659 to 689 | viewport |
| Wrong scale | Rig at 1.15 times its size | `proportion.scale` | 0.155 | 0.0001 | 687 to 702 | bone, shoulder link, prop, seat, sole, rig against control |
| Detach the meter | Meter raised 0.06 | `prop.socket` | 0.060 | 0.005 | 407 to 435 | none |
| Lift the rider | Balaam raised 0.03 | `ride.seat` | 0.030 | 0.005 | 407 to 435 | none |
| Bubble over an eye | Bubble 1 moved 1.31 onto her eye | `visible.bubble_over_face` | 3 points | 0 | 467 to 483 | none |

Records and one image per fault are in `faults/`. The collapsed leg and the
slid hoof are hard to see in a still; the numbers show them.

## Corrections to my own checks, made while building them

None of these was reported to David first.

* The first foot check took "on the ground" from height alone. With feet
  that skim, it called a swinging foot a sliding one. It now uses the stance
  schedule from the trace, and still catches the slide fault.
* The face check skipped every human, because of a wrong test of the
  trace's `head_hidden` field. Fixed; the humans pass.
* A prop on a hip is held to its own hip or to the middle of the hips,
  because the default build draws male hips narrower (the existing
  exemption). A satchel follows its hip; a sash follows the middle.
* A figure faded to nothing is still marked "rendered" for one trace frame.
  Its fade is 0.0 on those frames (checked on the Angel, Balak 1, 1379 to
  1380), so it is not a stray face.

## Not checked

* Balak 2 to 6 and Abraham 1, 2, 4 and 5. Only the three 11a reference
  scenes. The Angel's ride (Balak 6) and the bubbles over the meter in
  Balak 5 were not looked at.
* Rendered pictures. Visibility is from hide flags, the fade value and
  camera rays to the eyes, nose and ear tips, not from pixels. The muzzle is
  checked only as part of the one face; it has no ray of its own.
* Contacts between frames: the contact probe sampled every second frame of
  Balak 1 and every fourth of Abraham 3 and 6. It is my 11b.2 probe
  (`quadruped/clearance.py`) and does import the importer.
* Whether the 0.02 limit on the film build's rig against its rigid control
  is right. It is the 11b.2 figure; I only applied it.
* How deep Balaam goes into the donkey, and anything else left for
  Milestone 12. Issues #108 and #112.
* The full test suite. I ran `tests/test_11g_acceptance.py` only.
* The fault images were not compared by eye with clean frames.
* `rebuild.sh` end to end. I ran its steps by hand, in two Python
  environments (Manim for the traces, bpy for the rest).

## Rebuild

`rebuild.sh PROJECT SCENE WORKDIR [MEASURED.json]` records, builds, samples
and checks one scene (about 25 minutes on two cores).
`python -m pytest tests/test_11g_acceptance.py` runs the same checks and the
seven faults on the small scene (about five minutes with bpy).
