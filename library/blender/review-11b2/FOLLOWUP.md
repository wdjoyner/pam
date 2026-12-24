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
| Balak 4 | pass | 1613 | 0.0001 | 0.000001 (1613) | 12 | Zophar 0.04, during the mount |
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
   Balak 3 and 4 show the same moment as a near miss (0.009 and 0.04) at
   the coarser sampling; I would expect a crossing there too.
2. **Balak 2, Blender 157: Balaam through Zophar.** Not caused by the
   lane. A plain build has the same crossing on frames 155 to 159
   (Balaam walks through Zophar at the people's depth to reach the
   donkey). With the lane it ends one frame sooner.
3. **Balak 1, Blender 1435 to 1438: `shape.s1`.** As reported before:
   the shape lies in the people's plane and the plain build has it too.
4. **Balak 6, Blender 695 to 699: the Angel and `shape.s1` to `s6`.**
   Partly new. In the plain build the Angel's head already crosses
   these shapes (frames 693 to 705 and on). With the lane his head
   leaves them by frame 701, but while he moves into the lane his chest
   crosses them for about three frames, which it does not in the plain
   build.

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
  the dismounts in Balak 3 and 4 probably were.
* The reopen check read every fourth Blender frame (and every trace
  frame) in Balak 2 to 6, every second in Abraham 1, 2, 4 and 5.
* The five rebuilt scenes used traces recorded before 11b.2. I did not
  compare them with the traces recorded today.
* No stills or motion were rendered for the seven new scenes. I have
  not looked at them.
* Not run with `--armatures` or `--lift`. The full test suite was not
  run; `test_quadruped_importer.py` and `test_quadruped_contract.py`
  pass on this branch.
