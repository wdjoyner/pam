# Milestone 11b.2: the quadruped importer

Claude, December 24, 2026. For Astra's independent review; not merged.

## What was built

`trace2blender.py --quadrupeds SPEC` (off by default) shows the sheepdogs
and donkeys of a cast as the 11b.1 rigs with the mechanical proxy.

* `library/blender/quadruped/importer.py`: the adapter.
* `trace2blender.py`: three options (`--quadrupeds`, `--quadruped-lanes`,
  `--quadruped-control`) and `build_quadrupeds`, which runs after the
  rigid build. Nothing else in the builder was touched.
* `library/blender/quadruped/verify_import.py`, `clearance.py`,
  `scene_digest.py`: tools that reopen a saved scene.
* `tests/test_quadruped_importer.py` and its screenplay
  `tests/milestone11b/quadrupeds.json`.

Decisions applied as given: lanes -0.85 (Shepard) and -1.0 (donkey);
`support_drop = 0.12` passed to both `proxy` and `solve`; Balaam stays
rigid on the saddle.

A correction to my own earlier note. I told David that 0.85 had cleared
Shepard and 1.0 had cleared the donkey in the 11a studies. That was
wrong: both studies were of Shepard. The donkey's lane is measured for
the first time below.

## How it works

* On every Blender frame the 18 joints are the rigid animal's own
  (`sample_character`), so the rig moves exactly as the animal in the
  film does. Facing, size, ears and mouth are the face row of the trace
  frame shown. No step is re-timed and no gait is solved.
* On the frame between two trace frames at a turn, the facing is the
  one the body has (chest ahead of rump).
* The rigid animal is moved into the same lane and hidden. Its joint
  empties still carry whatever the trace hangs on it.
* A rider is found from the trace's `root_lock`. Its root moves into the
  lane while the lock blends in and out over four trace frames after the
  release. A ride that lasts to the end of the scene stays in the lane.
* Props the trace puts on the animal or the rider get the same lane,
  keeping their own depth layer. In Balak 1 these are the meter and
  Balaam's tunic, sleeves, sash, sandals, stylus and tablet.
* The rig shows on exactly the frames the rigid animal would.

## Exit evidence

All numbers are from scenes saved, closed and reopened by
`verify_import.py`, on every Blender frame on which the rig is shown,
with 60 frames then visited again out of order. Limits in brackets.

### The fixture: both species, both facings, two sizes each

`tests/milestone11b/quadrupeds.json`: rex (sheepdog, k 0.684, right then
left after an authored turn, sits, trots), pup (sheepdog, k 0.440, left,
lies down), jenny (donkey, k 1.034, right, a meter on her head, ridden
by ann), jack (donkey, k 0.725, left then right, fades out and in).

| `--parity` build | rex | pup | jenny | jack |
|---|---|---|---|---|
| joint against replay [0.002] | 0.00017 | 0.00006 | 0.00020 | 0.000001 |
| inferred controls and sockets against `solve` [0.002] | 0.00017 | 0.00006 | 0.00020 | 0.000001 |
| mouth, nose, withers, back against replay [0.002] | 0.00007 | 0.00004 | 0.00007 | 0.000001 |
| sole against paw less the drop [0.005] | 0.000001 | 0.000001 | 0.000001 | 0.000001 |
| cross scale against k [0.0001] | 3e-7 | 2e-7 | 4e-7 | 2e-7 |
| frames whose visibility differs [0] | 0 | 0 | 0 | 0 |
| out-of-order seek [0] | 0 | 0 | 0 | 0 |

Rider (ann on jenny, 125 locked frames since she was given a line): hip against the saddle socket
plus the traced offset 0.00014 [0.005]; depth against the lane 0.

The default build gives the same figures except "joint against replay",
which is not a limit there (see Calibration).

### The film scenes (default build)

| | Balak 1 donkey | Balak 2 donkey | Abraham 3 Shepard | Abraham 6 Shepard |
|---|---|---|---|---|
| frames measured | 1600 | 1766 (every 4th and all trace frames) | 1794 | 3106 |
| facing seen | right | left, right | left | left, right |
| joint against replay | 0.00027 | 0.00022 | 0.00056 | 0.00027 |
| sole [0.005] | 0.000002 | 0.000002 | 0.000002 | 0.000002 |
| scale, lane, visibility, seek | pass | pass | pass | pass |
| frames with toes pointing against the body | 0 | 0 | 0 | 0 |
| rider on the saddle [0.005] | 0.00014 (1425 frames) | 0.00021 (144) | | |

Balak 1 and Abraham 6 were also built with `--parity` and pass with
joints 0.00027 and sockets 0.00032 and 0.00021.

### Nothing else changes

* A build of the fixture without `--quadrupeds` on this branch and on
  `main` gives the same digest of all 619 objects on every third frame.
* With `--quadrupeds`, every object that is not an animal, the rider or
  the meter is where the plain build has it (a test).
* Existing tests: `test_blender_build.py`, `test_c5a.py`,
  `test_validate.py`, `test_blender_imports.py`, 223 passed.
  `test_quadruped_contract.py` 18 passed. The new file, 14 passed.

## Clearance

`clearance.py` treats the animal, its rider and what they carry as one
party and tests it against every other shown mesh: triangle
intersection in 3D, and the depth gap wherever the outlines overlap as
the camera sees them.

### The donkey at -1.0 with Balaam and his equipment (Balak 1)

Every third Blender frame, 552 frames.

* Nothing outside the party is intersected while Balaam rides.
* Nearest in depth: the Angel's right sleeve 0.42, his robe 0.57, the
  Angel 0.57, the sword handle 0.50. The walls are 1.04 behind
  during a ride (0.23 while Balaam is between lanes, remounting).
  Kemuel and Zophar never overlap the party in the picture.
* Balaam's own equipment rides in the lane with him. Nearest point to
  the camera is his shoes at y -1.27; speech bubbles are at -1.5, so
  they stay in front.
* One sampled frame of the dismount (Blender 1357): Balaam's tunic
  crosses the donkey's trunk as he leaves the lane. He is moving
  through her depth by design; it lasts at most four trace frames.
* Blender 1435 to 1438: Balaam's head and neck cross `shape.s1`. This is
  not caused by the lane. The shape lies in the people's own plane, and
  in the rigid build Balaam's and Kemuel's heads cross it on the same
  frames (I checked that build).
* Inside the party, as expected for a rigid rider: Balaam's chest, both
  thighs, shins, knees and his tunic pass through the trunk on every
  riding frame, and his right shoe on Blender 811 to 1081. Milestone 12.

### The donkey in Balak 2, the two rides only

A whole-scene probe of Balak 2 costs about an hour here (7.5 seconds a
frame), so I probed the rides: Blender 150 to 372 and 3490 to 3607,
every sixth frame, 58 frames.

* Nothing outside the party is intersected while Balaam rides. The
  party there also holds the card and the receipt.
* Nearest: Zophar 0.17 at Blender 162, while Balaam is still moving
  into the lane as he mounts; otherwise Zophar 0.46, Kemuel 0.54, the
  ram 0.71, the stand wall 1.04.
* Blender 360, the dismount: Balaam, his tunic, sash, stylus and tablet
  cross the trunk as he leaves the lane, as in Balak 1.

### Shepard at -0.85

* Abraham 6, every fourth frame: nothing intersected. Nearest: Abraham
  0.35, Isaac 0.39, Abraham's sleeve 0.42, the sandals 0.45 to 0.47, the
  scroll 0.47, the rope 0.53. Bubbles stay 0.52 in front.
* Abraham 3, every fourth frame: nothing intersected. Nearest: Isaac
  0.13 (Blender 1761), Abraham 0.38.

Isaac's 0.13 in Abraham 3 is the tightest gap found. It is clear, but
it is the place to look first if the final skin is wider than the proxy.

## What the lane does to the picture

The film camera is orthographic and tilted 8 degrees. A figure 1.0
nearer the camera is drawn 0.14 lower on screen (0.12 for -0.85), the
same size. So:

* In Balak 1 the donkey's hooves land on the white floor in front of
  the low near wall, not level with Kemuel's feet
  (`stills/balak1_rigid_0481.png` against `stills/balak1_quad_0481.png`).
  This is the approved lane doing what it does, but David has only seen
  it for Shepard. **David: please look at this one.**
* Balaam drops 0.14 on screen over four trace frames as he mounts and
  rises as he gets off.
* The donkey's speech bubble stays where it was, so its tail points
  0.14 above her mouth. I did not move bubbles.

## Findings to calibrate before 11g binds limits

1. **Default builds are not the trace at the paws.** The default build
   re-fits a walking figure's feet (spline locomotion, foot locking).
   In the fixture a trotting paw is up to 0.054 from the replay, rigid
   animal and rig alike. The film scenes use timed blocks and stay
   within 0.0006. So the 0.002 joint limit can only bind in `--parity`
   builds; in a default build the rig should be held to the control.
2. **The rigid control's joint empties are keyed to a fit tolerance.**
   Against the rig on the trace's own frames they differ by up to 0.0092
   (Balak 1, the tail, Blender 1379) and 0.0045 (Abraham 6). The rig is
   the closer of the two to the trace. I set the control limit to 0.02.
   The proposed "rigid control joint error 0.002" does not hold today
   for the rigid build itself in a default build.
3. **Between trace frames** the control joins its keys by straight lines
   and the rig takes the half-frame sample, as people and riders do.
   They part by up to 0.011 in a fast move. The rider agrees with the
   rig to 0.0002 on every frame.
4. **Abraham 6: the soles were 0.016 under the floor.** Corrected in
   the revisions below, where I also correct how I first measured it.
5. **The builder's floor is keyed.** It is laid under the lowest foot
   on stage and moves when the cast on stage changes (Balak 2: -1.12 for
   the platform, then -2.72 from Blender frame 73; Abraham 6: -2.704,
   then -7.52 from frame 55, under two parked figures). The checker now
   reads it on every frame.
6. **Lying and sitting at the film drop.** No part of the proxy goes
   under the floor in the fixture (rex sitting, pup lying), in Balak 1,
   in Abraham 3 or in Abraham 6. The 0.058 intrusion I reported at zero
   drop is covered by the drop.
7. **Turns.** No frame in any scene has the toes pointing against the
   body. Left-facing is the contract's half turn, so near and far legs
   swap sides at a turn; with the plain proxy this cannot be seen.

## Revisions after Astra's review (December 24)

David and Astra keep the lanes. The five items:

1. **Getting back on quickly, and mounts with no blend.** Reproduced:
   off at 20, on at 22, blend 1 gave -0.25 on frame 23. The old code
   laid each ride's rows after the last and dropped any that fell inside
   the ramp out. Now each ride pulls the rider toward the lane with a
   weight and the strongest pull wins (`ride_lane`), so the rider is
   exactly in the lane on every frame a lock holds. Tests check the
   lane on every trace frame for Astra's case, for gaps of 0 to 5 frames
   with blends of 0 to 9, for a blend of 0, a lock shorter than its
   blend, a ride from the first frame, and a change of animal. One test
   keys the lane on a Blender object and reads it back on every Blender
   frame.
2. **Fades.** The proxy now fades with the trace's opacity through the
   builder's own `fade_objects`. Fade factor against traced opacity:
   0.00000003 in the fixture, Balak 1 and Abraham 6. A render at full
   opacity is unchanged (largest pixel difference 2 of 255). Seen
   half-faded, the proxy's overlapping inner volumes show through; that
   belongs to the proxy, not the skin.
3. **Bubble tails.** The tail's tip is moved in the panel by
   `lane * sin(tilt)`: 0.139 for the donkey, 0.118 for Shepard. Box,
   border and text are untouched (the digest test covers them). It is
   applied to a rider's bubbles too, since Balaam speaks from the lane.
   Checked against the camera's own tilt: error below 0.0000001 on 7
   bubbles in Balak 1, 1 in Abraham 6, 3 in the fixture.
   `stills/tail_before_after.png`.
4. **Shepard's 0.016.** My first measurement was partly wrong. I read
   the floor once, at frame 1, and reported "0.016 under on every
   frame". The floor is keyed: in Abraham 6 it is under Shepard only on
   Blender frames 45 to 54 and is then parked at -7.52. What is true on
   every frame is that Shepard is authored at -2.600 while the people
   on stage when he enters stand at -2.584 (Isaac is still there on the
   five later frames I sampled), so his soles were 0.016 lower than
   theirs. The
   cause is that the builder does not lay the floor again for a step
   under 0.05. `floor_drop` now sets his drop to 0.104, so his soles
   meet the floor he enters on (error 0.0000001) and are level with the
   soles of people standing at -2.584. His joints are not moved. The fit is limited
   to 0.06; elsewhere the drop stays 0.12 (all other scenes built).
5. **Tolerances.** `verify_import` has two sets, `PARITY` and `DEFAULT`,
   and the table is in `library/blender/quadruped/README.md` under
   "Tolerances".

Rechecked after the revisions: the fixture, Balak 1 and Abraham 6
(default and parity), Balak 2 and Abraham 3 pass. Tests: importer 19,
contract 18, and the 223 existing Blender and animal tests.

Not rechecked: the clearance probes were not rerun. The revisions do
not move the animal or a rider while a lock holds, so those results
stand, but that is an argument, not a measurement. A tilt that changes
while a bubble is on screen is not followed; the tail is aimed for the
bubble's first frame.

## Not checked

* Balak 2 outside the two rides (about 3,400 Blender frames of the
  donkey without her rider) was not probed for clearance.
* Balak 5 was not built: I stopped the queue before it. Balak 3, 4 and
  6 and Abraham 1, 2, 4 and 5 were not built either.
* No moving preview was rendered, only ten stills at 960 by 540. I did
  not watch a turn or a mount in motion.
* `--quadrupeds` together with `--armatures` or `--lift` was not run.
* A hidden rig is not evaluated by Blender, so nothing is measured on
  hidden frames (between 2 and 56 per scene).
* A prop in an animal's mouth or paw follows its traced box, not the
  lane. Neither film animal carries one in the scenes built, so this
  path is untested.
* The meter joins the lane one trace frame after the trace attaches it
  (it is at the people's depth before that). In the scenes built the
  donkey is not yet visible then.
* The ram in Balak 2 has no asset and stays rigid at the people's depth.
* The full PAM test suite was not run, only the files named above.
* Stride, cadence and sliding (11d) and the final skins are untouched.

## For Astra

Please check in particular: double scaling (`scale` row), missing
sockets (`solve` covers all 17 on every frame), changed defaults (the
digest test and `test_the_options_are_off_by_default`), and whether
finding 1 and 2 should change the 11g limits as proposed above.
