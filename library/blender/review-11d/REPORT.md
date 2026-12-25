# Milestone 11d: the planted walk

Claude (Opus 5.6), December 24, 2026. Built by Claude instead of Astra at
David's request. Claude Fable refereed it in a separate session with its own
measurements (comment on #118, verdict: revise). This is the revision; see
"The review, and what changed". The revision itself has not been reviewed.

## Review B: David's decisions, December 24, 2026

From the comparison clip (default trot above, planted walk below):

* **Shepard: the planted walk.**
* **The donkey: the default trot.** She keeps the motion she has, so no
  donkey cue should ask for `"gait": "straight"`. Her hooves therefore still
  slide, and the 11d plant limits do not apply to her. The key still works
  on a donkey, and its tests stay. The plan's 11e page asks for "the
  approved walk on the finished donkey"; that now means the default trot.
* **The bend above the front paws is accepted.** The 11b.1 rig is unchanged.

Not decided yet: which film cues get the walk. None has been changed.

## What was built

* `pam/quadruped_gait.py`: `"gait": "straight"` on a timed `trot_to` of a
  quadruped with a build; `ride_to` passes it on with `frames_ride`.
* Refusals before playback, in `pam-validate` (`bad-gait`) and the player.
* `tests/quadruped_walk_probe.py`: measures a walk from joint positions
  alone, in the trace or in a saved Blender scene.
* No film, existing golden, trace format or importer was changed.

## Measured, on every output frame including in-betweens

Ten walks: two sizes of each species, both ways, a short approach, a turn
on the frame of arrival, a stop into a sit, two riders. Worst values, in
Blender (default and `--parity` builds agree):

| Check | Worst | Limit |
|---|---:|---:|
| Foreleg bend, shoulder to knee to paw | 0.05 degrees | 2 |
| Traced bones: upper and lower legs, spine, neck, head | 0.46% | 0.5% |
| Drift of a planted sole | 0.0001 | 0.005 |
| Gap or penetration | 0.00001 | 0.005 |
| Fewest feet down | 2 | 2 |
| Cadence, steps a second | 1.69 to 2.25 | 1 to 3 |
| Lowest swinging paw, away from the plants | 0.0013 | above 0 |
| Rider's hip against the saddle | 0.0002 | 0.005 |

Bone length is close to its limit by design: the planner uses what the
trace's rounding leaves of it. The loss is only on in-between frames, where
Blender shows the mean of two poses.

**What "planted" means here.** A foot is planted while it does not move, so
the drift of a planted foot is small almost by definition. A foot that
slides is caught as one that never stands, by the count of feet down, the
turns the legs take, and the clearance. The probe also reports `landing`: a
paw already, or still, within 0.005 of the floor is up to 0.066 units from
where it stands, on the frames beside lift-off and touchdown. That is a foot
coming down, not a slide, and it has no limit.

## Exceptions to the "fixed-length bones" row of 11g

Two lengths change and are not in the table. David accepted both as
exceptions on December 24, 2026.

* **Shoulder link** (PAM's line from spine to shoulder): up to 14%. This is
  how the shoulders move separately, as David approved.
* **Heel to sole in the Blender rig:** up to 5% in front and 14% behind on
  Shepard, 3% and 8% on the donkey. The 11b.1 rig keeps the sole flat under
  the paw. It is the rig's doing, not the walk's, and was not changed.

`verify_import` passes on every build. Six deliberate faults (bent foreleg,
shrunk bone, sliding, floating and dragging foot, hop) each trip their own
check.

## Decisions to review

1. **Shoulders move separately** (approved by David). Two equal straight
   legs on one shoulder pass each other at the same height, so the swinging
   shoulder rises by the height of the step, 7% of the leg.
2. **Steps are counted, not strides.** The plan enumerates whole strides
   `N` with cadence `2N/T`. The walk here starts and ends with a half
   swing, so `n` swings cover `n - 1` steps, and odd `n` is allowed. The
   cadence bounds are the plan's. Whole strides alone would refuse some
   short approaches that can be walked.
3. **Reach.** Preferred 20 degrees to either side, at most 30, at least 5.
4. **"Straight" is shoulder, knee and paw.** The Blender rig bends at the
   front heel, and it shows. Standing in a scene the bend is 20 degrees for
   Shepard and 16 for the donkey; as the leg swings it varies from 5 to 31
   and from 7 to 23. (An earlier version of this report said a fixed 28 and
   18. Those are the angles of the bind pose in `rig.json`, not of the
   animal as drawn.) Straightening it would be a change to the 11b.1 rig.

## The films' cues

`film_cues.json` tries the timed cues of the seven stored traces. Shepard: 3
of 13 can be walked as they are, all in Scene 6 (PAM 530, 1318, 1411). The
donkey: 4 of 11. For the others the file gives the frames or distance that
would do. No cue was changed.

## Not checked

* Abraham 4 and 5 and Balak 3, 4 and 6, for cues.
* The walk inside a film scene: clearance, bubbles, framing. The walk moves
  the back down and up by 6% to 9% of the leg, and a rider with it.
* Film lighting in motion. The clip is a Workbench render.
* Tilted ground, a rotated animal, and 2.5D depth.

## Rebuild

```sh
python tests/quadruped_walk_probe.py OUT.blend TRACE.json out.json
python library/blender/review-11d/clip.py OUT.blend TRACE.json FRAMES_DIR
python library/blender/review-11d/film_cues.py
python -m pytest tests/test_quadruped_gait.py
```

The clip's screenplay is `comparison.json`.

## The review, and what changed

| Finding | Outcome |
|---|---|
| The head snaps up when a walk starts from `dog_look_down` | Fixed. Head, neck and a raised tail are turned to their standing place, at most about 9 degrees a frame |
| Bone limit exceeded on very small animals | Fixed. The margin grows as bones shrink; with a bone under 0.04 units the walk is refused |
| Two changing lengths not stated | Stated above |
| The front bend is not constant | Corrected above |
| "Planted" not defined | Defined above; `landing` added to the probe |
| A cat or a dog without a build is refused only when it plays | Fixed. `pam-validate` reports it from the cast |
| Slow refusals | Fixed: 14 units in 10 frames went from 7 to 1.4 seconds here, 3 units in 900 frames from 13.5 to 1.8 |
| Distances under about a sixth of a leg are refused | Kept. A slower or shorter shuffle does not read as a walk |
| The walk is slow; feet stop within a frame; the back dips sharply | Not changed. David approved the look from the clip, and that clip's walks are identical after the revision |

An animal that is rotated or not standing is still refused only when it
plays.

Two walks of the sheepdog fixture moved by up to 0.011 units because of the
new margin, so its golden, new in this pull request, was recorded again. The
probe also had two faults, both found in this round and fixed: in Blender it
did not undo a turn made on the frame of arrival, and it did not check in
Blender that the legs take turns.

## Tests run

The full suite below was run before the revision. After it: the gait tests
(52), and the golden traces (112) before the last changes, which touched
only the probe and its test.


Manim 0.22.1, bpy 4.5.18, NumPy 1.26.4, Python 3.11, all in one interpreter.

* The full suite: 1832 passed, 38 skipped, 1 expected failure. Another 11
  failures and 3 import errors had one cause, the `screenplain` package
  missing from this machine. With it installed, those six files pass (345).
* The files that skip without `screenplain` were run again with it:
  `test_fountain_cues`, `test_line_audio`, `test_fountain2pam_warnings` and
  the compile test of `test_c4b2` pass.
* The other skips (the film repository, Milestone 10 figure output) were
  not run.
* Every existing golden trace matches. Three were added, for the new
  fixtures, and `BASELINE.json` gained their entries only.
