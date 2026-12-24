# Milestone 11b.2 follow-up: clearance rerun and the unbuilt scenes

Claude, December 24, 2026, on merged `main` (985ca9a, which includes
Astra's fix f67fb12). Asked for by David after #115 was merged.

Two things were open: nobody had rerun the clearance probes after the
revisions, and seven of the twelve film scenes had never been built
with the articulated animals. Both are done here. All twelve scenes
pass the reopen check, and no scene shows an intersection that the
lanes cause while an animal stands, walks or is ridden.

## What was run

* Rebuilt with `--quadrupeds auto`, reopened and probed: Balak 1, 2, 5
  and Abraham 3, 6, from the traces stored in `review-11a-names`.
* Recorded today with `record_baseline.py` (both projects, all scenes,
  in order) and then built, reopened and probed: Abraham 1, 2, 4, 5 and
  Balak 3, 4, 6.
* Result files are in `followup/`: `NAME.verify.json` and
  `NAME.clear.json` for each scene.

`clearance.py` now builds a mesh only when its bounding box reaches a
party's. On the same frames of Balak 2 it gives the same file as before
(same owners, same gaps, same intersections) in 2 minutes instead of
4 minutes 45.

## Results

"Control" is the rig against the rigid animal on trace frames (limit
0.02). "Floor" is the lowest sole against the builder's floor (limit
0.005) with the number of frames the floor was under the animal.
"Every" is the clearance sampling, in Blender frames. The last column
leaves out the mount and dismount moments listed further down, where
the rider is between depths.

| Scene | Reopen check | Frames | Control | Floor | Every | Nearest thing not touched |
|---|---|---|---|---|---|---|
| Abraham 1 | pass | 416 | 0.0003 | 0.000002 (416) | 6 | Abraham 0.35 |
| Abraham 2 | pass | 1605 | 0.0037 | 0.000002 (1605) | 6 | Isaac 0.13 |
| Abraham 3 | pass | 1794 | 0.0006 | 0.000004 (1787) | 4 | Isaac 0.13 |
| Abraham 4 | pass | 837 | 0.0002 | 0.000002 (837) | 6 | Isaac 0.49 |
| Abraham 5 | pass | 553 | 0.0001 | 0.000001 (553) | 6 | nothing overlaps him in the picture |
| Abraham 6 | pass | 3106 | 0.0045 | 0.0000001 (10) | 4 | Abraham 0.35 |
| Balak 1 | pass | 1600 | 0.0092 | 0.000002 (1600) | 3 | the Angel's sleeve 0.42 |
| Balak 2 | pass | 1766 | 0.0001 | 0.000001 (1766) | 12 | Kemuel's sleeve 0.45 |
| Balak 3 | pass | 1179 | 0.0001 | 0.000001 (1179) | 12 | Kemuel's sleeve 0.42 |
| Balak 4 | pass | 1613 | 0.0001 | 0.000001 (1613) | 12 | Zophar's head 0.04 from Balaam's, during the mount |
| Balak 5 | pass | 2162 | 0.0055 | 0.000001 (2162) | 12 | Kemuel's sleeve 0.42 |
| Balak 6 | pass | 402 | 0.000005 | 0.000002 (402) | 12 | the far wall 0.31, during the mount |

Every scene: soles 0.000002, visibility exact, fade 0.00000003, bubble
tails below 0.0000001, seek 0, no frame with the toes against the body,
riders on the saddle within 0.0002. The drop is 0.12 everywhere except
Abraham 6 (0.104).

## The clearance rerun

The three scenes probed before the revisions give the same result
after them, on the same frames:

* **Balak 1**: identical owners, gaps and intersections. One bubble is
  now listed in front of the party (0.34 ahead) because its tail is
  longer.
* **Abraham 3 and 6**: identical. Nothing intersected. The shorter drop
  in Abraham 6 does not change a depth.

## What intersects, and why

Shepard intersects nothing in any of the six Abraham scenes.

The donkey intersects nothing outside her party while she stands, walks
or is ridden, in any of the six Balak scenes. What the probe does flag
is all at a mount or a dismount, or was there before:

1. **Dismounts** (Balak 1 at Blender 1357, Balak 2 at 361, Balak 5 at
   505): Balaam's tunic, sash, stylus and tablet cross her trunk for a
   frame or two as he leaves the lane. He is moving through her depth.
   Balak 3 shows the same moment as a near miss at the coarser
   sampling: his left shoe 0.009 from her trunk at Blender 409, in the
   dismount (405 to 425). I would expect a crossing there too. Balak 4
   shows nothing at its dismount (495 to 515) at this sampling. Its
   0.044 is a different thing: Balaam's head and Zophar's head at
   Blender 169, during the mount (165 to 173), with no intersection.
2. **Balak 2, Blender 157: Balaam through Zophar.** Not caused by the
   lane. A plain build has the same crossing on frames 155 to 159
   (Balaam walks through Zophar at the people's depth to reach the
   donkey). With the lane it ends one frame sooner.
3. **Balak 1, Blender 1435 to 1438: `shape.s1`.** As reported before:
   the shape lies in the people's plane and the plain build has it too.
4. **Balak 6, Blender 694 to 700: the Angel and `shape.s1` to `s6`.**
   Corrected after Astra's review; my first account looked at `s1`
   only. A part-by-part probe of every frame from 685 to 711, with and
   without the lane, is in `followup/balak6_lane.fine.json` and
   `balak6_plain.fine.json`.

   Without the lane the Angel stands in these shapes for a long time:
   some part of him touches one from about Blender 393 to 809 (sampled
   every eighth frame). On every frame from 685 to 711 his head, neck
   and shoulders, robe or sleeves cross all six, and his chest crosses
   `s6` throughout and `s2` and `s3` from 696.

   With the lane he leaves them. He starts moving at 694 and is clear
   of all six from 701 on. On the way through, by shape:

   | Shape | Chest | Other parts | Last frame touched |
   |---|---|---|---|
   | `s1` | 695 to 699, new | head, neck and shoulders, arms, robe, sleeves | 700 (robe) |
   | `s2` | 696 to 697, as without the lane | head, neck and shoulders, arms, robe | 699 (head) |
   | `s3` | 696, as without the lane | head, neck and shoulders, arms, robe | 697 |
   | `s4` | 695 to 700, new | head, neck and shoulders, arms, robe, sleeves | 700 |
   | `s5` | 695 to 699, new | head, neck, arms, robe, sleeves | 700 (robe) |
   | `s6` | until 695, as without the lane | head, neck and shoulders, arms, legs, robe | 697 (head) |

   So what the lane adds is his chest through `s1`, `s4` and `s5` and
   his arms through `s1`, `s2`, `s4` and `s5`, for at most six frames. What it
   removes is about a hundred frames of the Angel standing in all six.
   At frame 697, the one the whole-scene probe sampled, the chest
   crosses `s1`, `s2`, `s4` and `s5`; `s3` is crossed by his neck,
   shoulders and robe and `s6` by his head only.

Something I had not seen before: **in Balak 6 the Angel rides the
donkey.** The importer handles him as it does Balaam (in the lane for
the ride, his robe, sleeves and sword with him, his bubble's tail
aimed). Like Balaam he is rigid, so his body passes through her trunk
until Milestone 12.

## Other things seen

* **Balak 6, walking.** The donkey's joints are up to 0.062 from the
  trace while the rig agrees with the rigid animal to 0.000005. This is
  the default build re-fitting a walk, the case the separate tolerances
  are for. It is the largest such difference in the film.
* **Isaac at 0.13** is the tightest gap for Shepard, and it occurs in
  Abraham 2 (Blender 259) as well as Abraham 3 (1761). These are the
  two places to look first with a wider, woolly skin.
* **Abraham 6**: the floor is under Shepard for ten frames only, as
  reported; his soles are on it.

## Not checked

* Balak 2 to 6 were probed every twelfth Blender frame and Abraham 1,
  2, 4, 5 every sixth. A crossing shorter than that can be missed, as
  the dismount in Balak 3 probably was and the one in Balak 4 may have
  been.
* The reopen check read every fourth Blender frame (and every trace
  frame) in Balak 2 to 6, every second in Abraham 1, 2, 4 and 5.
* The five rebuilt scenes used traces recorded before 11b.2. I did not
  compare them with the traces recorded today.
* No stills or motion were rendered for the seven new scenes. I have
  not looked at them.
* Not run with `--armatures` or `--lift`. The full test suite was not
  run; `test_quadruped_importer.py` and `test_quadruped_contract.py`
  pass on this branch.
