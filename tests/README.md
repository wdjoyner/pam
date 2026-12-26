# PAM tests

Regression tests for *PAM: The Road to Blender*: the Milestone 1 baseline,
the vertical slice, the Milestone 2 timeline, the Milestone 3 constraints
and choreography routines, Milestone 4 (stateful props and the
continuity ledger, Stage 4a; the scroll, a text-bearing prop, Stage 4b;
the rope, a deformable attachment, Stage 4c), Milestone 5 (Fountain+
choreography cues, projects, and inserts framed from their subject), and
Milestone 6 (the performance of the project's scenes: Scenes 1 and 2,
Stage 6a; Scenes 3 and 4, Stage 6b; Scenes 5 and 6, Stage 6c), and
Milestone 7 (the semantic trace: a replay of each scene's trace against
what Manim drew on every frame), and Milestone 8 (Blender parity: each
scene built in Blender, read on its keyed frames, against the replay).
None of them writes a video, and none writes into the repository.

All of them (Milestone 11h: 2,277 tests, three and a half hours on two
cores) need Manim and `bpy` in one environment, activated, so that
`python3` is that environment's:
`library/blender/review-11h/requirements-both.txt`, installed with numpy held
at 1.26.4 as `library/blender/review-11h/rebuild.sh` does. Eleven skip unless
they are given what they need: `PAM_FILM_REPO` (a checkout of
alg-graph-thry; 2), `PAM_FIGURES_DIR` (the Milestone 10f build; 7),
`jsonschema` (1) and the `blender` program itself (1). Four are expected to
fail: three findings of Milestone 11g and the Milestone 10d chair.

```bash
python -m pytest             # all tests (about three and a half hours)
python -m pytest -k prop_states   # Milestone 4: the ledger and the knife's
                                  # completion test (no rendering, 3 seconds)
python -m pytest -k scroll        # Stage 4b: the scroll, its text, and its
                                  # completion test (the first file needs
                                  # no renderer and takes a second)
python -m pytest -k rope          # Stage 4c: the rope, its shapes, its
                                  # completion test (test_rope.py needs no
                                  # renderer and takes a second)
python -m pytest -k choreography  # Milestone 3, with its completion test
python -m pytest -k fountain_cues # Milestone 5: cues, the project, and its
                                  # completion test (about a minute)
python -m pytest -k performance   # Milestone 6: acting phases, tics, and
                                  # Scenes 1 to 4 (Stages 6a and 6b; a few
                                  # minutes)
python -m pytest -k performance_6b  # Stage 6b: catch_by_collar, tie_wrist_loop,
                                    # and Scenes 3 and 4 (a few minutes)
python -m pytest -k performance_6c  # Stage 6c: reach_and_tighten,
                                    # altar_tumble_hug, hoist_overhead,
                                    # and Scenes 5 and 6 (about two minutes)
python -m pytest -k replay        # Milestone 7: the six scenes replayed
                                  # from their traces against what Manim
                                  # drew (about four minutes)
python -m pytest -k blender_parity  # Milestone 8: the six scenes built in
                                    # Blender (with --parity and by
                                    # default) against the replay (about
                                    # five minutes)
python -m pytest tests/test_quadruped_gait.py  # Milestone 11d: the
                             # opt-in walk with straight forelegs, in the
                             # trace and in Blender (needs Manim and bpy in
                             # one interpreter for both; six minutes)
python -m pytest -k rigs     # Phase C1: rig descriptions, sockets, the
                             # validator's new checks, and its completion
                             # tests (a few seconds)
python -m pytest -k wardrobe # Phase C2 and C3: garments, outfits, the old
                             # clothing actions, the hat hand-off
                             # completion test, bands, hat states, the
                             # macros, the galleries, region hulls and
                             # layering, garment places and bodies that
                             # change (about three minutes)
python -m pytest -k macros   # Phase C4a: prop descriptions, the throw,
                             # the generic macros, the action and prop
                             # galleries traced, and three clips built in
                             # Blender (about two minutes)
python -m pytest -k c4b      # Phase C4b: riding, press and produce,
                             # layered props, the Balak and Balaam props,
                             # the three C4b clips traced and built in
                             # Blender (about two minutes)
python -m pytest -k c4b2     # Phase C4b2: climb, the wall and reading
                             # what is posted, macros in a timed block,
                             # the two C4b2 clips and the five scenes of
                             # projects/balak-balaam traced and built in
                             # Blender (about twenty minutes)
python -m pytest -k c5a      # Phase C5a: the land animals (builds, the
                             # face, herds and crowds, behaviors, the
                             # kittens as before), the two animal clips
                             # traced with the frame probe and built in
                             # Blender (about five minutes); the real
                             # donkey's completion test is in -k c4b2
python -m pytest -k c5b      # Phase C5b: the sea creatures (builds, poses,
                             # the swim wave and the body step, FABRIK,
                             # the macros, the underwater props), the
                             # four sea clips traced with the frame probe
                             # and built in Blender, and the film
                             # projects/quarantine-dogs traced and built
                             # (about half an hour; without the film,
                             # -k "c5b and not film": about five minutes)
python -m pytest -k c6a      # Phase C6a: the video-meeting grid (tiles,
                             # joins, speaker view, a window's camera,
                             # video, muting, captions, the banner, the
                             # lens; the steps, the validator), the
                             # staging clip traced with the frame probe
                             # and built in Blender (a scene per window,
                             # composited), a riding prop on a curved
                             # path, and the film projects/quarantine-dogs
                             # on the grid, traced and built (about half
                             # an hour; without the film,
                             # -k "c6a and not film": about five minutes)
python -m pytest -k c6b      # Phase C6b, first half: gestures and comedy
                             # routines as macros, the acting modifiers,
                             # the spray, the eleven clips of
                             # galleries/acting traced and built in
                             # Blender (about a minute; without a
                             # renderer, -k "c6b and not traced": a
                             # second)
python -m pytest -k c6b2     # Phase C6b, second half: the mathematical
                             # props, the educational actions, the five
                             # clips of galleries/math traced and built
                             # in Blender (about a minute)
python -m pytest -k c7a      # Phase C7a: follow-through (the spring, the
                             # shapes, the follow and wag steps, the
                             # validator), the clip of galleries/follow
                             # traced, replayed and built in Blender
                             # (about half a minute; without a
                             # renderer, -k "c7a and not traced": a
                             # second)
python -m pytest -k c7b      # Phase C7b: loose garments (a cape, a scarf,
                             # coattails), cloth as a part of follow,
                             # the clip of galleries/follow traced,
                             # replayed and built in Blender (about
                             # half a minute)
python -m pytest -k catalog  # the catalog is up to date, its links
                             # resolve, every action has an example (a
                             # few seconds)
python -m pytest -k capabilities  # the capability matrix is up to date
                                  # and agrees with the validator (a
                                  # second)
python -m pytest -k human_importer  # Milestone 10b: body scales in the
                                    # trace, the armature importer, the
                                    # test screenplay and Pebble Trouble
                                    # Scene 1 built in Blender (about a
                                    # minute and a half; Scene 1 needs
                                    # alg-graph-thry beside PAM or
                                    # PAM_FILM_REPO)
python -m pytest -k review_11a  # Milestone 11a: the baseline measurement
                               # tools (an animal in a trace, two
                               # recordings compared, the overlap probe
                               # on a built scene, the two regressions
                               # from the review of #110; about three
                               # minutes, the last test needs Blender)
python -m pytest -k golden   # golden-trace comparison only
python -m pytest -k validate # validator only (a few seconds)
```

Needs `pytest` and a working PAM install (Manim). Two groups of tests need
something extra and are skipped without it:

| Tests | Need |
|---|---|
| `test_fountain2pam_warnings.py`, `test_fountain_cues.py` | `screenplain` (as `fountain2pam.py` does) |
| `test_wardrobe.py`, `test_wardrobe_c2b.py` (their last tests) | Blender, as below |
| `test_blender_build.py`, `test_blender_mouth.py`, `test_blender_parity.py` | Blender: `pip install bpy`, or a `blender` program on `PATH`, or `BLENDER=/path/to/blender` |

## What is covered

| File | What it checks |
|---|---|
| `test_golden_traces.py` | A fresh `pam_trace.py` trace of each fixture matches the stored one within 0.002. One comparison covers scaling, locomotion, poses, prop attachment and handoff, camera moves, and speech bubbles. Since Phase C4a the fixtures include the nine clips of the action gallery and the prop gallery. |
| `test_wardrobe.py` | Phase C2a. Without a renderer: every garment type worn on a socket of the human rig, the layering slots in draw order and clear of the old attachments, the garment machines; a hat's state following its attachment (worn, held, placed), a `to` that disagrees with the attachment, only garments worn and only by what can wear (`not-garment`, the Governor), a pair worn one part per socket and taken off one part at a time (`mixed`), shoes on a dog, a bow tie on a cat; outfits expanded into one props step, the ledger carrying the outfits of the sidecar's cast, the validator on outfits and on the old clothing actions (`deprecated`), library outfits. Traced: `projects/hat-handoff` from an empty ledger, with the completion test (the ledger says who wears the hat after each scene: Alice's hand, Alice's head, Rex's head; the hat travels head, hand, hand, head, hand, dog; it keeps its size from scene to scene), the ledger written by validating equal to the one written by playing, a cap and sandals mirrored and a cap turned with the wearer, and `attach_gloves` and `attach_shoes` drawn as before with their warnings. In Blender: the hat built as a brim and a crown and sitting on Rex's head at the end. |
| `test_wardrobe_c2b.py` | Phase C2b. Without a renderer: the hat states (`crooked`, `over_eyes`: only while worn; kept when nudged on the same head), band outlines and resampling, sleeves, trousers and a strap worn on their sockets, each macro a timed block of primitives that releases every constraint it starts, a macro's points worked out from where the actors are, the validator on macros (a dog cannot `put_on`; a briefcase is no garment; bad frames and keys), the Abraham and Isaac costume in every scene of the ledger (the strap on the satchel after it slips in Scene 5), the costume gallery validating. Traced: `take_off`, `hand_over`, `put_on` (crooked, onto a dog) recording only primitives, the hat's states and turns and its new holds, a sandal pulled off and thrown (the pair `mixed`), sleeves following the arm through a walk, a cat's bow tie at its neck, the gallery. In Blender: a sleeve built as a tube. |
| `test_wardrobe_c3a.py` | Phase C3a. Without a renderer: every region hull registered with a recipe (corners of two to four joints, weights summing to one) and a template; a hull symmetric in a front view; a shirt down to the hips and a robe to the shins; a side view keeping the width of a body; a robe's hem following the forward knee; a jacket's fronts meeting when closed and parting by its gap when open, down the middle in a front view and at the front edge in a side view, either way the figure faces; a dog's sweater back above belly, either way; held and laid hulls folded from the template; a jacket `open` or `closed` only while worn, kept when nudged, a robe with no buttons; hulls put on later going over the others (`layer`, kept by the ledger), outfit order as layer order; near and far arms changing places through a turn; a dressed figure's layers in order, and undone when undressed; a figure in sleeves keeping its torso; a hull taken by its collar; the validator on hulls; the region gallery validating; Abraham's robe in every scene of the ledger. Traced: a jacket taken off, handed over, put on over a dress and buttoned (only primitives, the hand on the collar), traced corner by corner on every frame; the region gallery. In Blender: hulls built as filled curves from their traced outlines, an outer one deeper than an inner one. |
| `test_wardrobe_c3b.py` | Phase C3b. Without a renderer: garment places (a belt's, a sash's, a collar's, a hull's), the sash, napkin, wax tablet and stylus; a prop put in a place, a place a garment does not have, the ledger keeping it; the validator on places and grabs; a tunic splitting at its front seam (only while worn), a belt pulled a notch tighter cinching the waist; girth filling a garment out forward (and both sides alike in a front view), gaunt narrower; the validator on `girth` and `reshape`; every stock outfit dressing a character, inner to outer; the outfits README; the scroll in Abraham's belt in the ledger. Traced: props in a sash held on the wearer's hips; the napkin from neck to sash to seam; a reshape sampled on every frame, the tunic growing; the belt narrowing; Isaac catching Abraham by the collar he wears. A pose named `_left` (or an acting pose, looking right) setting the way a figure faces, and its garments following. The cast's `facing` for a person: the first pose it chooses, the validator on it (`bad-facing`, `facing-pose`), and a cap turned left from the first frame. `<pose>_right` for every pose with a `_left` form (the pose itself, facing right), in the player and the validator. In Blender: sashes and what they hold built in front of the tunic. |
| `test_macros.py` | Phase C4a. Without a renderer: every prop description in `library/props/` is sound; aliases, sockets as fractions of the box (moving with a state, and part way with a swing), roles, affordances (a prop with no description is a plain rigid prop), containers; an attachment to a described socket and to one a prop lacks; the cup's `vessel` and the box's `openable` machines, standing on their `y`, a swing that follows the state over the step's frames; a throw's `arc` and `spin`; which steps are macros (the old `pick_up` and `stand_up` keep their meaning); each macro a timed block of primitives; what the books let a macro do (not holding, cannot be sat on, closed, already held, already closed, a prop with no description, a key a macro does not use); a full hand leaving the reaching to the other; `sit_on` and `stand_up` in the books; the validator on macros (`not-afforded`, `bad-macro`, `old-pick-up`, `not-capable`, a missing reference, a macro in a parallel block) and on sockets and `blend_in` in `constrain`; the galleries validate; TNTD gets no new warning. Traced (the ten gallery screenplays, in parallel): only primitives, both actors, every hand on its place (shortfall under 0.03); pick up and place on the floor and on a table; a rock from hand to hand and back; a throw that arcs above the straight line, turns 360 degrees and lands, a book thrown onto a table; hips on the seat and feet on the floor for both sizes, and standing again; a lid and a door swinging part way, open and closed; reading opening a book and unrolling a scroll; drinking lowering the level and tipping the cup; a rock in a bowl that shows and a book in a box that hides; filling a cup from a jug (a third of the jug) and emptying it; every state of the prop gallery. In Blender: the cup's drink rising and falling, the lid, the page and the door turning, socket empties; parity of figures (0.002), props (0.005) and turns (0.1 degree) for three clips built with `--parity`. |
| `test_c5a.py` | Phase C5a. Without a renderer: every quadruped build, its feet kept on the floor in every pose at any size, a cast scale meaning life size, a left-facing build a mirror image, the parts of each build and the sockets measured on them, the ears and the mouth; **every kitten drawn exactly as before** (CatGraph against a copy of its code from before the phase, `tests/reference/cat_before_c5a.py`, in every pose, size, marking and face), the cat parts Blender builds where Manim draws them; the face on every family and the `face` step's checks; the validator on animal steps and casts; each behavior a timed block of primitives that lets go of every constraint it starts; herds and crowds; the rigs, natural and anthropomorphic. Traced (the two animal clips, with the frame probe): the animals talk only while their bubbles show; the mouth at the bowl, the hind paw at the ear, the ear flopped, the bone from the floor to the mouth to a hand, the forefoot over a foot; a herd thinning and a crowd reaching one after another; where Manim drew every animal's parts against the replay (0.005). In Blender: joints (0.002) and every animal point (0.005). |
| `test_animal_trot_keeps_build.py` | Issue #92: a sheepdog and a donkey each trot as a step of its own, in a timed block and in an untimed `parallel` block; the length of the body is the same on every frame (a trot in a block used to place the raw trot pose, so the animal was drawn as the plain dog, full size, until it was next posed). |
| `test_bubble_offset.py` | Milestone 11a, one line's speech bubble placed by itself. A `say` with `"bubble_offset": [dx, dy]` is drawn that far from where the same line is drawn without it, for a person and for an animal, and the line after it is drawn as usual; a `say` with `frames` in a timed block takes the key; an offset past the edge of the stage stops at the edge; anything that is not two numbers is a `bad-key` warning from the validator and two numbers are not. In `projects/balak-balaam`, the cue file's `say.donkey.lines` places each of the donkey's four lines of Scene 1, the compiled scene carries exactly those offsets on her lines, and no other scene has the key; compiling reports a `lines` entry that matches no uncued line (a line misspelled in a copy of the project) and says nothing about the four that match. |
| `test_introductions.py` | Milestone 11a, names that float over a head once (`pam/introductions.py`). Without a renderer: the hold and the straight-line fade, 53 frames in all; the whole head must be inside the frame; the compiler's plan (each name in the first scene that uses it, characters that share a name together, none for a character without one); what a bad step is. Traced: a scene without the step has its names on its heads and no floating name; with it, a character on stage out of frame is not introduced until the first frame its whole head is in the frame (found again from the replay), the name sits centered just above the head, holds 38 frames and fades in 15; `who` limits whom a scene introduces and `[]` introduces no one, heads blank all the same; `hold` and `fade` can be set; two figures named "Angel" share one introduction that passes from one to the other; a name whose character is faded out during the hold waits and comes back for what was left; `introduce` shows a name again. A napkin's words fade on the frames of its character's name while the cloth stays, are part of the outline at full strength, are not drawn in a scene that does not introduce the character, and are shown again by `introduce`. The compiler writes the step into every scene of a project with the setting and nothing without it, and refuses a bad setting; both films have it on, each name in one scene. The validator knows both steps. Where a name sits: what it rests on, without a renderer; `offset` moves one character's name by [dx, dy] and no one else's; a name sits 0.10 above a crown; a prop named under `clear` and raised past the head passes through the name without the key and never touches it with the key, the name riding 0.10 above it and coming back down, with the offset in the trace frame by frame (`offsets`, read by `Replay.overlay_offset`); a group has one name centered over its members; `after` starts a name on the frame after another has gone. In Blender: the name's decal and the words' own objects fade on frame 1 + 2 f, and a name that moves (`clear`, a group, an `offset`) sits where the trace has it on every frame probed (`blender_name_probe.py`). On the traces stored in `library/blender/review-11a-names`: each reference scene (*Balak* 1, *Abraham* 3 and 6) against the trace approved before differs by the names and nothing else, and `compare_names.py` reports a camera or a prop that moved; in *Balak* 1 each name starts when its character is in the shot (Kemuel on stage from 39, head in frame at 200; Zophar 45 and 345), none is cut by the frame, the Angel's two figures share 53 frames, and NAPKIN fades on the frames of Kemuel's name; in the insert of *Balak* Scene 5 the word is at full strength throughout; the stored measurements are what `check_names.py` gives for the stored traces. The collisions Astra found on #113, on the stored traces: no name's box overlaps a prop worn on a head or carried in any of the seven; Isaac's name rises over the barbell on frames 31 to 46 and is back over his head after, and with the trace's `offsets` taken out the checker finds the collision on those frames; "Balak" sits 0.10 above his crown on frames 24 to 76, then one "Guards", centered over the two guards and 0.10 above their caps, on 77 to 129; the Angel's name stands 0.30 clear of his sword in the shot from Balaam's side; both films' settings, and the two later NAPKIN steps in the cue file. |
| `test_quadruped_contract.py` | Milestone 11b.1. Two species manifests, reach and reference samples, bad data, skin weights and Blender reopen checks. Run with Manim for rest generation and bpy for saved assets. |
| `test_quadruped_importer.py` | Milestone 11b.2, `trace2blender.py --quadrupeds` (`library/blender/quadruped/importer.py`). Without a renderer: which animals get a rig (`auto`, names, `name=asset`, and what is refused); the lanes (Shepard -0.85, the donkey -1.0, `--quadruped-lanes`); the trace frame a Blender frame shows; the facing on a frame between two trace frames at a turn; a rider's lane on every trace frame (in while the lock blends in, out after the release, staying when the ride runs to the end; exactly the lane on every frame a lock holds when the rider gets back on before the ramp out has ended, with a blend of 0, or changes animal), and the same lane keyed and read back in Blender; the drop that reaches the floor (`floor_drop`); a bubble tail's tip; which figure a prop is on; the options off by default and the importer imported only behind the option. Traced (`tests/milestone11b/quadrupeds.json`: both species, both facings, two sizes each, a sit, a turn, a lying dog, speech, an ear cue, a fade, a meter on a donkey's head, a rider): the samples handed to the solver on every Blender frame. In Blender: the fixture built by default and with `--parity`, reopened by `library/blender/quadruped/verify_import.py` (joints, inferred controls and sockets 0.002, soles on the film floor 0.005, the floor, lanes, no double scaling, visibility, the fades, the bubble tails of an animal and a rider, the rider on the saddle 0.005, 60 frames sought out of order; the `--parity` and default limits are separate, see the quadruped README); everything that is not an animal, its rider or the meter where a build without the option puts it (`scene_digest.py`); the rigid animals hidden, or kept with `--quadruped-control`. |
| `test_shepard_skin.py` | Milestone 11c. With bpy, compare muzzle variants, reopen the weighted figure at two scales in both directions, check held gaze, fades, visibility, sole geometry, the folded heel, resting coat, ascent study segment lengths and out-of-order seeks. See [Review A](../library/blender/shepard/REPORT.md) for the film checks. |
| `test_donkey_skin.py` | Milestone 11e. With bpy, a small scene from *Balak* 1's trace (standing, her first line and its edges, lying down, glancing back, head lowered) reopened and passed by `library/blender/donkey/check.py`; eleven deliberate faults, each caught by its own check (a hoof lifted or slid, a leg through the floor, a bent saddle, the meter in an ear, a lifted rider, dead eyes, a bubble over the face, a mute jaw, a jaw open in silence, a line that ends late); facing left, every point of the coat stays on its own side; each ear turns alone; name, fades and visibility kept; the mesh closed and repeatable, the saddle's top 0.40 by 0.28 on its socket; Shepard's rig refused. |
| `test_donkey_ride.py` | Milestone 11f. With bpy, Balaam's joints and what he carries on the donkey's rig from *Balak* 1's trace (getting on, trotting, getting off, getting on again) passed by `library/blender/donkey/ride.py`, and seven deliberate faults caught: the mount's movement added twice, a lifted rider, a lost gesture, a wrong lane, a dropped tablet, a dropped meter, a meter floating beside her head. |
| `test_11g_acceptance.py` | Milestone 11g, the independent checks of `library/blender/acceptance`, which import none of the solver, the importer, the gait planners or the builders' probes. Without bpy: the package's imports, and the contact schedule read from the trace (two paws standing on every frame of a planted walk, none in a default trot). With bpy (about five minutes): `milestone11g/animals.json` (a finished donkey with a rider, a meter and a speech bubble, a finished sheepdog, a planted walk of each, the default trot three ways) is traced, built three ways and sampled on every output frame against the limits table of 11g; the film build is reopened and visited out of order; and the seven deliberate faults of 11g (collapsed leg, slid hoof, hidden face, wrong scale, detached meter, lifted rider, bubble over an eye) each trip their own check. Two findings of 11g are strict `xfail`s. See [the 11g report](../library/blender/review-11g/REPORT.md). |
| `test_quadruped_skins.py` | Milestone 11e, `trace2blender.py --quadruped-skins`: off by default, refused without `--quadrupeds` or for an animal it does not have; in the 11b fixture only the named animals are dressed, everything else in the scene is where it was except the meter, which stands on the middle of a finished head, `verify_import.py` passes, and both donkeys, one of them turning, keep their sides and their speech. |
| `test_review_11a.py` | Milestone 11a, the tools of `library/blender/review-11a`. Without a renderer: the geometry (segments, boxes, discs, frame ranges); `classify_moves` on made-up motion (a trot starts on the frame the animal moves from; a leap between two trots, level at its top, and a jump onto a ledge are jumps; one or two steps of travel are a pose change); on `golden/animal_behaviors.trace.json`, the donkey's trots found from the motion alone, each from rest; a bone's ratio is its drawn length over its length in the build's standing pose at the animal's size, worked out again in the test, and is 1 standing still; in today's four-pose trot no paw is planted (each stays at the floor's level on every step and slides); a bubble over the head is reported with its depth, and the same bubble raised by 1 is not; a person's leg through the animal's drawn body, checked again from the replay; a figure that is not an animal build is refused. Two regressions from the review of #110, on the stored trace of *Abraham and Isaac* Scene 3: Shepard's first trot is counted from frame 29, where he is at rest, so its first step of 0.28 is in the travel and in each paw's slide; his leap (frames 505 to 511, 3.0 across, 0.9 up, written as two pose changes with `dx` and `dy`) is a jump, in no trot and in no paw measurement, and the other two reference scenes have none. Each file under `measurements` is what `measure.py` gives for the baseline trace stored beside it. Every PNG under `frames` has a record with the stored file's digest, and a Blender record names its trace, frame, size, engine, samples, color management, camera and depth shift, with the Blender frame before and after each problem frame. `compare_traces.py` finds nothing between a trace and itself and finds a head moved by 0.3 and a bubble moved; the probe's convex outline and overlap area on squares and a triangle. In Blender: the golden trace built by default, where the donkey and a person share the plane y = 0 and their meshes cross on the frames her legs pass through its body; with `--shift jenny=-1.5` nothing crosses in 3D and the outlines still overlap from the camera; with `--parts` the head alone crosses on fewer frames. The staged traces (December 23, 2026) are measured too: Shepard's head is under the log on 6 frames of Scene 6 where it was 174, the fitted shot from frame 157 is wider and further right, and only Shepard moved; none of the donkey's four lines in *Balak* 1 overlaps her head, ears, muzzle or meter, and nothing else in that scene moved. |
| `test_c5b.py` | Phase C5b. Without a renderer: every sea build in every pose of its family, both ways; a cast scale meaning life size; a swimmer floating about its middle and a clam and an octopus standing on the floor; the parts of each family and a skeleton that never shows; the swim wave (still at the head, largest at the tail, traveling with the phase, the joints unmoved); the clam's shell turning on its hinge by the build's angle, its eyes and its sockets; FABRIK (reaching a point with its bones kept, the root fixed, repeatable, a limb out of reach straightened with a shortfall) and an octopus's arm held on a point by the limb constraint; the face on the new families, the `body` step and what it rejects; turning round, also a quadruped build; the validator on sea steps and casts; each sea macro a timed block of primitives, measured on the stage; a school scattering and bubbles rising, layer by layer; `fountain2pam.py` on sea types, a two-word cue and a voice-over; the project compiled and up to date, its script copy recorded and every line of dialogue and action kept; props behind the figures at a negative depth. Traced (the four sea clips, with the frame probe): only primitives recorded; the shark's wave idling, rising and settling, its phase found from the rows alone, the turn, the tail swinging while the head holds, the wetsuit in his mouth; talking, barking, growling, breathing; the school drifting, scattering and gathering, the dolphin's leap and tail stand; the clam talking, snapping shut and holding the wetsuit inside; the octopus's arm on the pearl by FABRIK with its bones kept, the crawl on the floor, the jet; where Manim drew every part against the replay (joints 0.002, points 0.005). In Blender: parity of the four clips (joints 0.002, points and props 0.005) and what each family is built of. (The film `projects/quarantine-dogs` is traced and built in `test_c6a.py`, which staged it on the meeting grid.) |
| `test_c6a.py` | Phase C6a. Without a renderer (`pam/panels.py`): tiles 16 to 9, inside the frame and apart, for one to nine windows; nothing shown until a window joins; a join's pop and the others' glide, a layout begun before the last one settled; speaker view and back, a window asked for before it joined; leaving, closing and opening again; a window's own camera (a move, a cut) and where a point of the stage falls on the frame; members by strip; video, the muted mark, captions, a join's word, the banner; furniture moving with its tile; a bubble on the lens (its circle, what it looks at, its rim cut off at the tile, brushed away, none while the video is off); how long each step takes, what a grid and a step refuse, what the steps write; the steps in a timed block; the validator (`bad-grid`, `bad-window`, `missing-reference`, `window-state`, `unknown-key`). Traced with the frame probe (`galleries/staging/meeting_grid.json`): every window and lens Manim drew through, on every frame, against the replay (tiles and the stage point at their center 0.002, a member's joints on the screen through its window 0.005); the grid in the trace (members, joins and their words, layouts, the gray window and its caption, a window's camera, speaker view on a cut, muting and the banner); bubbles sized for the screen and inside their windows; the lens on one tooth, magnifying, brushed off the glass; the cloud hiding the shark and staying in his window; a prop in a mouth along a curved move traced where Manim draws it (the item left open by C5b). In Blender: a scene per window with its own members, mattes, the shark's own water and light, the compositor's layers; the grid on every keyed frame against the replay (each window shown or not, its tile and camera 0.002, a figure on the screen through its window 0.005, each join, the lens 0.002, the furniture that shows); the stage itself as every clip is held; `--no-grid`. The film (`projects/quarantine-dogs`): the completion test of Phase C6 in two halves (`test_the_film_is_a_meeting`: the four windows join one by one with a sound, labels, sets, the gray CEO window, captions, the flicker, the shots, the muted ending; `test_the_film_plays_every_gag`: the laps, the squirrel and the curtains, Randy out of frame, the ear, the wetsuit, the growls and the clam, the breath, the lens, the three-count, the barks, the cloud, Mr. Mio), spacing window by window, and its Blender parity. |
| `test_c6b.py` | Phase C6b, first half. Without a renderer: the new poses, each with its mirror; a fall pose is the build's own; a pointing arm straight and at its angle, every 15 degrees; each of the ten macros a timed block of primitives that starts no constraint; `stay`; counts and frames setting the length; a trip that stays down or gets up; a spit take that sips, then sprays; the spray's layout (ever further out, smaller, the same on every machine); acting off by default (a walk without the block is no macro; a neutral block changes nothing), energy as tempo and exaggeration as size, each emotion resolving to primitives with its face put on and taken off, what a block refuses; the validator (`not-capable`, `bad-macro`, `missing-reference`, `missing-prop`); `point_at` and `fall_down` untouched; the gallery validating. Traced (the eleven clips of `galleries/acting`): only primitives recorded; a pointing arm straight and within 8 degrees of its target, with the arm on the target's side when facing the audience, and still up with `stay`; claps and beckons counted; arms folded and hands at the brow; a trip over the rock and up again, a trip that stays down with its hands on the floor, a stumble that carries the figure on and sways both ways; the double take's glance, look away and snap; a recoil of the distance asked, kept with `stay`; the spray at the mouth, the mouth wide open, the drops counted out one way only; acting: an exhausted walk slower than a confident one and that slower than a nervous one, bent over at its end, the face on and off, the eyes on what is attended to, an angry point quicker and a sad one slower, a recoil four times as far at four times the exaggeration. In Blender: parity of the eleven clips (joints 0.002, props 0.005). |
| `test_c6b2.py` | Phase C6b, second half. Without a renderer: a board's strokes counted item by item; the named graphs (the Petersen graph 3-regular) and what a graph refuses; a mask as a set, and the layer rule that reads one bit of it; the five descriptions and four machines; the blackboard drawn stroke by stroke with its named places, `chalk` the last stroke shown; a card's two sides and a deck thinning; a graph's marked vertices, edges, ring and labels, and its `v<k>`, `e<k>` places; a pointer's handle and tip, turned with it; each teaching macro a timed block of primitives that lets go of everything it holds; what is written next (the next item, a later one by name, all; already written; no such item); a deal taking the next card or one by name, counting the deck down, face up only when asked, and what it refuses; a demonstration marking what it points at; a pointer found in the books; the validator (`not-capable`, `bad-macro`, `missing-reference`, `missing-prop`, `bad-display`); the gallery validating. Traced (the five clips of `galleries/math`): only primitives recorded; every prop through its states; the writing hand on each stroke as it appears, strokes in order, the hand down again; a pointer's tip within 0.03 of the circle's center and of its radius, arm and stick in one line, the stick back as it was held, and aimed within 2 degrees at what is out of reach; cards dealt to a hand and onto a table, face up or down, each out of sight until dealt, the decks counted down; a path in a five-cycle marked vertex, edge, vertex with the tip on each. In Blender: parity of the five clips (joints 0.002, props 0.005). |
| `test_c7a.py` | Phase C7a. Without a renderer (`pam/follow.py`): the spring's step against a fine integration of its equation; a part that lags, swings on and comes to rest exactly; the same frames giving the same offsets however often a frame is drawn, to four decimals; a jump or a turn starting a part at rest; the limit; looseness; a wag starting and ending at rest, and exact on a tail that does not lag; `follow` values. The shapes: `aim` keeping a part's length; every anchor of every build exactly where it was with no offsets; an offset swinging a tail and an ear from its root and moving nothing else, on a quadruped build, a cat and an upright animal. The figures: which have a tail and which ears that lag; a figure that never asks untouched (no follower, no ticker, the same parts). The rigs and the matrix; the validator on the `follow` and `wag` steps and the cast key (`bad-follow`, `not-capable`, `unknown-key`); neither step a pose writer. Traced with the frame probe (`galleries/follow/follow_tails_ears.json`): offsets only for who asked; a tail and ears still moving after the stop and then at rest; a wag with and without follow-through; ears overshooting a flop; follow-through turned off by a step; where Manim drew every part against the replay (0.005; in fact under 0.001), and the same comparison failing with the offsets taken out of the trace; the golden trace. In Blender: parity of the clip (joints 0.002, points 0.005). |
| `test_c7b.py` | Phase C7b. Without a renderer: the three loose garments registered as hulls with a pin, a hem and no cover; a cape behind the back in a side view (facing either way, mirror images) and on both sides in a front view; coattails hanging from the hips; the corners of every hull of Phase C3 unchanged (a fingerprint from before `outline_points` was touched); an offset swinging the hem about the pin with its length kept and the fastened corners still; `cloth` as a part of `follow`, a channel for each garment made when it is first drawn, gone when cloth is turned off; a cloth channel lagging, swinging on and settling; the rigs (a person can follow and cannot wag); the validator. Traced with the frame probe (`galleries/follow/follow_garments.json`): the garments as hulls, nothing new in the trace; a cape still swinging after the stop while a rigid one is still, and at rest before the turn; the hem trailing at a run and past its rest as its wearer pulls up, about as far from the neck throughout; cloth turned off by a step; every garment lagging on its wearer, and the upright retriever's tail and ears too; every corner Manim drew against the replay (0.002); the golden trace. In Blender: parity of the clip, and the cape's corners read back from the build. |
| `test_catalog.py` | Phase C6b. `catalog/*.md` is what `pam/catalog.py` generates, and every thumbnail a page shows is there (a stale page and a missing thumbnail are noticed); every link of every page resolves; the catalog covers the library (every prop description with its affordances, every rig, build and outfit, every macro and routine); every action has an example that is its own, from the clip named for it when there is one; "who can" is the capability matrix; the gallery clips the examples are taken from validate. |
| `test_capabilities.py` | Phase C6b. `library/rigs/CAPABILITIES.md` is what `pam/capabilities.py` generates (and a stale or missing file is noticed); the matrix covers every rig and every action of `actions.json`; a cell names the sockets the figure uses (a person's hands, a dog's mouth, a paw); and it agrees with the validator: for every listed action and every rig, an empty cell is exactly where `pam-validate` refuses, and no primitive of an expanded macro is refused where the action was not. What that corrected: `place` and `give` need hands, `climb` needs `walk` or `float`, every rig with no ground joint floats and no other; a fish is told plainly, and a dog still places and gives; a fish glides up a slope (validated, expanded, and traced: 5 units along at 20 degrees). |
| `test_scroll.py` | Milestone 4, Stage 4b, without a renderer. The scroll's machine; writing, crossing out and replacing text, and what an op may not do; text and shape changing independently; text shown letter by letter and a line through a phrase growing from its left end; the validator on scroll steps, also in timed blocks; the ledger carrying the text and its revisions; and the six-scene project, with the completion test for the scroll (below). |
| `test_rope.py` | Milestone 4, Stage 4c, without a renderer. The rope's machine (loose, tied, tightened, snapped; nothing follows a snap); a rope tied only while it is `around` something; attachments to several `joints`, and what an attachment may not say; its two pieces, joined until it snaps and each on its own attachment after; the validator on rope steps, also in timed blocks; the ledger carrying the rope and its pieces; and the six-scene project, with the completion test for the rope (below). |
| `test_rope_shapes.py` | The rope's shapes, plain functions of world positions (`pam.props_carried`): a coil hanging from a shoulder or lying on the ground; a loop that goes round both wrists, stays clear of them, has its knot on top and its break under them, smaller when tight; a piece lying where it fell or hanging from a hand; the throw of a broken end; `attrs.scale`. |
| `test_blender_build.py` | `trace2blender.py` builds a `.blend` from a stored golden trace without error (both version 4 traces with figures, a dog and props among them); fades (Milestone 7): a prop fading in and a `screen_fade` to black fade in the built scene on the trace's frames; in the built scene a constrained hand stays on the wrist it holds, including a wrist that moves, and the contacts of the Scene 2 routines hold (the pull, the offered hand, the pop). Stateful props: the knife's handle and blade are built once each and are where the trace has them before and after the break; a hand held on a prop is on it in Blender, also on a prop the builder moves (a door set on the floor); a stateful phone gets its screens. The scroll: its roll, sheet and ribbon each shown in its state, its text letter by letter and the lines through struck text as long as the trace has them, on the same frames, and its grip in Abraham's hand. The rope: each piece built once, as a curve object; its control points in Blender are the trace's, and it is shown when the trace shows it, on every frame of every change and between them; the break of the tied rope is under Isaac's wrists, between them, as Blender places them. |
| `test_eve_sleeve.py` | Milestone 10c. Build and reopen Eve's arm for both looks. Check weights, normals, facing, projected elbow area, skin leaks, 64 signed bend and stretch combinations, and full and shortened gesture traces. Run with `python tests/test_eve_sleeve.py -v` using bpy, BLENDER or blender on PATH. |
| `test_human_importer.py` | Milestone 10b. Without a renderer: a bone's pose matrix (head on the joint over s, tail at lambda times the rest length, z toward +y, a zero-length or non-finite target rejected); facing read from the shoulder order (right, left, a front view keeping the facing it had, a figure lying down, a scaled one); the plan's foreshortening test (thigh 1.201 in `standing_side` and `sit_side`, 0.602 in `sitting_down`, reported only there). The trace: every golden trace of a scaled person carries its cast scale in `"body_scales"` and no unscaled person has rows; the test screenplay `tests/milestone10b/scales_and_turns.json` writes a row on the first frame and on the scale step's first frame, a depth scale for a figure at a depth, nothing for an unscaled person; the importer's scale follows the joints through the scale step, and through one inside a timed block (`tests/milestone10b/scale_in_block.json`, eased by Manim's smooth); bad scale rows are errors; rejected frames hold their last world pose (joints and scale) and a trace with nothing valid stops the build; a trace recorded before 10b warns when its drawn limbs disagree with scale 1. With `--parity` the facing switch lands on a traced frame. `tests/check_body_scales_only.py REV` (not a test) shows that each re-recorded golden trace equals its version at REV apart from `"body_scales"`. In Blender (`--armatures`): every bone's head and tail on every frame against the replay (0.002), roll toward +y, one variant shown at a time and switched inside each turn, both variants posed alike, out-of-order frames equal to frames in order; Pebble Trouble Scene 1 built with `--parity` (against the replay) and by default (against the rigid figure's joints), Adam facing right throughout, Eve switching inside her turn, scales 0.85 and 0.799, nothing rejected. |
| `test_eve_turn.py` | Milestone 10c, the plan's turn test on the meshes of Eve's arm study (`library/blender/eve/build_eve.py`, read by `blender_eve_turn_probe.py`). The study turns right to left and back. On every frame: one variant shown, its armature and both meshes together, the other's hidden; the near and far sleeves exchanged (`MAT_SLEEVE_NEAR` toward the camera facing right, `MAT_SLEEVE_FAR` away from it facing left); the marked cuff (`MAT_CUFF`) on the forearm between 0.70 and 0.875 of the way to the right wrist; a lettered mark (three cuff vertices, the corner of an L) seen first by the camera, facing it and with the same handedness in both facings; frames read out of order equal to frames read in order. Needs Blender. |
| `test_human_lift.py` | Milestone 10d, the importer's `--lift` (plan 2.9). Without a renderer: the lifting band (0.85 to 0.70, no jump; `1,1` the plain rule); the plan's foreshortening test with lifting on (`sitting_down`'s thighs keep their rest length, the knees 1.039 toward the camera and still on the traced knees, the ankles at the knees' depth; `standing_side` and `sit_side` posed exactly as the planar mapping poses them); directions by view and limb and a character's own table; the lower bone of every limb turning about its own z axis only, by the bend, lifted or not; the roll fallback for a bone pointing at the camera; the lower bone's turn on z alone wherever the limb has a hinge (bent 35 degrees, hinge clear of the x, z plane); the roll never jumping (the steps of `action_sit_on` where it once turned 173 degrees, cut into 64; a lifted arm swept through a drawn bend that changes sign); a segment's distance to a box, and a far leg lifted into a chair reported while one lifted toward the camera, or one the planar figure already meets, is not; the furniture boxes standing where the builder puts the props (both chairs 0.12 down); the report in plain numbers; `--lift` needing `--armatures` and refused with `--parity`. In Blender: `blender_lift_study.py` (a front view sitting down, profiles with short forearms, no Manim): every bone on its joint in projection on every frame in both variants, the seated thigh at its rest length, bends on z only, the report, direct seeks; and `golden/action_sit_on.trace.json` built with `--lift --tilt 0`: every bone on the replayed joint in projection on every traced frame (0.002), the camera drawing each bone's tail where it does without `--lift` (0.01 pixel), no z axis turning 90 degrees between two frames, the far leg lifted into the chair reported; and with the default tilted camera, the build's note of the distance a lifted joint is drawn from its traced position (21.13 pixels) agreeing with the camera. `pam_pose_tools.py` gives PAM's poses without Manim. |
| `test_full_figures.py` | 10f saved-file checks. Set `PAM_FIGURES_DIR` to the output of the [Scene 1 build and probe](../library/blender/README.md#full-adam-and-eve-for-review-a-milestone-10f) and run pytest with bpy. Each script below runs in a fresh process. |
| `blender_figure_hair.py` | Scalp coverage and ear and nose attachment on both finishes. |
| `blender_figure_contacts.py` | Seat gap, floor and mouse alignment at desk poses, the hand measured to whichever of the mouse's contact markers holds it; where the trace has the click (`contact.adam_drag`), the hand goes down 0.063 on PAM frame 149 and the mouse stays where it was. |
| `blender_figure_layers.py` | Weights and camera rays for each garment on the probe frames. |
| `blender_figure_walk.py` | Rigid control and skinned body crossings at the desk, plus face tracking. |
| `blender_figure_head_turn.py` | 10g Scene 1 arrival. One visible face, centered front pose, bounded nose travel, brow alignment and outline continuity, and direct seeks through both profile handoffs. |
| `blender_figure_gait.py` | Run with bpy and the natural-walk Scene 1 `paint.blend` path. Checks alternating support, floor height, sliding and shoe separation at 30 fps. |
| `blender_figure_motion.py` | Every frame of paint, checking Adam’s soles, Eve’s right arm and sleeve intersections and wrist alignment. |
| `test_skin_probe.py` | Milestone 10e, the deformation, depth and parity probes of a skinned build (`blender_skin_probe.py`; plan Section 6). The probe reads any saved file holding the importer's armatures with meshes parented to them and reports, frame by frame: every mesh with pass indices of the plan's table; one variant shown with its meshes, and with `--trace` shown exactly while the trace shows the figure; with `--trace`, every bone on the independently replayed joint in the picture plane (0.002), a limb held on a prop (`joint_to_prop`) checked on the constraint's own frames against the builder's rule worked out again (where two such constraints on one joint meet on a frame, one released as the next begins, that frame against the later one only), and how deep the lifted joints go; skin seen before a garment from the camera (ray test, `qa_exclude_*` groups left out); skin and garment surfaces crossing, and a mesh crossing itself; each elbow's, hip's and knee's projected area against the same asset straight and against the rigid figure in the same pose (over 10% is a flag for review, not a failure); each vertex's reach in depth beyond the bones it is weighted to (envelope 0.25, each limb its own); meshes crossing chairs, desks, tables or another figure; direct seeks; no mesh edited. It reports and exits 0; `--strict` exits 1 on a failure. Tested on Eve's arm study and Adam's seat study (pass), on `golden/action_sit_on.trace.json` built with Adam's trousers and `--lift` (the trousers crossing the chair on frames 161 to 163 and 256 the only failure), on `golden/action_pick_up_place.trace.json` (a hand on a cup Blender sets down lower than Manim drew it: pass) and on the same trace with that hold cut in two that meet on a frame (pass), on the arm study given a head with one face (pass), no face shown, two faces shown and a face that viewports hide (each caught), and that the straight reference of a joint's projected area is the median over the frames where the joint is within 15 degrees of straight, and on builds broken on purpose by `blender_skin_sabotage.py` (skin through the sleeve, a sleeve shown without its armature, armatures moved off the trace, trousers past the envelope, a forearm off the trace before, during and after a hold, a figure hidden, trousers moved in depth beside a lifted arm, pass indices removed). Needs Blender, not Manim. |
| `test_blender_mouth.py` | Talking mouths in the Blender export: shown only while the character's bubble is showing, kept with `--no-bubbles`, removed by `--no-mouths`. |
| `test_timeline.py` | The 15 fps frame clock: a duration in `frames` lasts exactly that many frames, sequences and beats land on their frames, and legacy screenplays are not touched. |
| `test_natural_gait.py` | Recorded timed walks in both directions with scaled characters, foot plants, limb lengths, swing angles, opposing arms and arrival timing. |
| `test_timeline_blocks.py` | Timed `parallel` blocks (Milestone 2): overlapping moves start and end on their frames and keep their easing, a line of dialogue and a camera cut land on their frames, walks take exactly their frames, constraints start and end inside a block, repeated runs are identical, a block is exact at 30 fps, and ordinary `parallel` blocks and `say` lines are not touched. |
| `test_timeline_hardening.py` | The corrections from the referee report on Milestone 2: every overlapping pair of moves of one figure is found and two pose moves at once are an error; a block that would run over is an error; a camera cut in the middle of a walk or a slide frames the drawn figure; a move ending, a move starting, a cut and a release on one frame; the block's frame listener ends with the block; a block that starts off the 15 fps grid at 30 fps. |
| `test_constraints.py` | The two-bone solver, `joint_to_joint` and `root_lock`, release on a set frame, the fall and the comic hold, the `sampled` trace piece, and the same gag at other character scales. |
| `test_choreography.py` | Milestone 3. `joint_to_point` and `joint_to_prop` (a hand on a point, a foot planted, a hand that follows a moving prop, a hand on a wrist that is itself held). How a routine's `frames` are shared over its phases. The Scene 2 routines `pull_immovable`, `cork_pop_up` and `mismatched_hug`: phases on their frames, a routine as a step of a timed block, and what each gag must show. The roadmap's completion test (below). |
| `test_prop_states.py` | Milestone 4, Stage 4a, without a renderer. The prop state machines (the knife, the phone, an item's own, and doors, lids and the Governor as machines of the same kind); what a `prop_transition` may and may not do; the validator on stateful props, also in timed blocks; the continuity ledger file (written, read by the next scene, overrides reported, nothing rewritten when nothing changed); and the six-scene project, with the roadmap's completion test for the knife (below). |
| `test_prop_trace.py` | The same things as the player plays them: prop identities and `prop_state_changed` events in the trace, where every part is on every frame of the knife break, a transition as a step of a timed block, a hand held on a part of the knife, the phone's display changing while the phone stays put (and the reverse), the blade stuck in the altar, the ledger written by playing equal to the one written by validating, and doors, a lid and the Governor through `prop_transition`. The scroll: its text in the trace on every frame of every step that writes or crosses out, exactly as `prop_states.text_row` shows it; its steps in timed blocks; its grip in the hand on every frame, also while Abraham runs; its shape in each state; and in the project, the trace and the ledger agreeing at the end of every scene. The rope: its two pieces and their shapes in the trace, one rope until it snaps, every frame of a change sampled, the coil riding on Abraham's shoulder as he walks, the knot following Isaac's wrists on every frame, pulled tight over its frames, the broken ends springing apart and the pieces lying where the snap puts them; its steps in timed blocks; and in the project, the trace and the ledger agreeing at the end of every scene. |
| `test_fountain_cues.py` | Milestone 5. Beat notes change nothing without a cue file; a cued action or line compiles to a copy of its cue, an empty cue to nothing, an uncued beat as before; the cue report (orphaned cues, beats without cues, duplicates, notes that are not identifiers, cues filed under another scene); malformed cue files; the project's source is the recorded copy of the script, and its scene files are what `fountain2pam.py --project` compiles; no invented cast or props in a project. `pam/shot_targets.py` on its own (the frame for a box, closing in on text, the steps of a shot), the validator on `fit` and `margin`, a fitted cut in a timed block, and an insert without `fit` framed as before. The roadmap's completion test (below). |
| `test_performance.py` | Milestone 6, Stage 6a. The `perform` action: steps placed by acting phase, `until`, a routine's phases given by acting phase, the problems it reports; retiming one phase moves exactly the steps it should and rewrites nothing. `react` with `fragment` (a tic on the frame clock) and `sound_cue` on exact frames; a tic is a pose writer. The acting poses keep the bones and the shoulders of each build and have mirrors facing left. The `barbell` and `magazine` props; the cue file's `scenes.<id>.say`. Traced: a small scene played with two phase tables (the timing changes as expected and a tic returns to its pose), and Scenes 1 and 2 of the project, with the key pose of every gag (below). |
| `test_performance_6b.py` | Milestone 6, Stage 6b. The routines `catch_by_collar` and `tie_wrist_loop`: known to the player, the validator and `perform`; `release: false` and a last phase of 0 frames keep the hold; the catch moves both figures and the tie only the one who ties. The new tic fragments and acting poses (crawling on hands and knees, seated with the feet on the ground, lying back, hanging, the heroic poses). Every cue of Scenes 3 and 4 compiled, the routines on beat notes of action lines, no prose left to stage, no invented dialogue. Traced: the catch and the tie at four combinations of sizes, and Scenes 3 and 4 of the project, with the key pose of every gag (below). |
| `test_performance_6c.py` | Milestone 6, Stage 6c. The routines `reach_and_tighten`, `altar_tumble_hug` and `hoist_overhead`: known to the player, the validator and `perform`; which figures each moves; `release: false` keeps the hold. `screen_fade` at the top level and in a timed block. The new tic fragments and acting poses. Every cue of Scenes 5 and 6 compiled, the routines on beat notes of action lines, no prose left to stage, no invented dialogue. Traced: the three routines at four combinations of sizes, and Scenes 4 to 6 of the project, with the key pose of every gag (below). |
| `test_replay.py` | Milestone 7. Each of the six project scenes is traced with the frame probe on (`PAM_TRACE_FRAMES`), and `trace_replay.py`, reading only the trace, must give what Manim drew on every frame, within the tolerances below: joint movement, the camera and its cuts, props (position, size, opacity, a rope's points), every prop state, display and text, the bubbles (and, since Milestone 8, their fades), cards and background, the number of frames, and the frame of every event that shows. The fade to black at the end of Scene 6. The event vocabulary covers what the six scenes do, and every step is an event. Without a renderer: `trace_replay.py` reads all nine golden traces (version 4 included), and a figure is where each move leaves it. |
| `test_blender_parity.py` | Milestone 8. Each of the six project scenes is traced and built with `trace2blender.py` twice (with `--parity`, and by default), `blender_parity_probe.py` reads each built scene with bpy on the keyed frames (trace frame f on Blender frame 1 + 2f), and the result is held to `trace_replay.py` within the tolerances below: the frame count and the film's length, one Blender object per figure and per prop object, the camera (center, width, and its tilt), every joint, where joints, props and bubbles are on the screen, each prop's visibility, opacity, position, turn, size, a rope's points and the scroll's shape, the scroll's text and strike lines, the phone's screens, the bubbles and cards (shown, fading, and with `--parity` placed), and the background. Also: the six scenes need neither spline locomotion nor floor lifts, and a bubble in a tilted shot shows where Manim draws it without touching the top of the frame. |
| `test_scale_anchor.py` | A scaled figure does not bob when it walks: through every walk and run keyframe the lower foot is where the scaled pose puts it and the head rises only as much as the pose's own head; a pose with the anchor on the floor is scaled as before; nothing changes across the body; the depth scale behaves the same; an unscaled figure is untouched. No renderer. |
| `test_rigs.py` | Phase C1 of the characters, wardrobe and props plan. The rig descriptions in `library/rigs/` are well formed, cover the five figure classes, and list each skeleton's joints; the human chains are the solver's old table, dogs and cats have leg chains, a cat extends the dog; the format covers the families to come (`tests/rigs/`: a swimmer with no ground joint, an octopus with many-segment arms, a clam with a hinge) and reports a bad rig. Sockets: `on_head_of` and `on_torso_of` place props exactly where they went before (several builds, scales and poses); a hand socket is the wrist; a dog's mouth is on the side it faces; a cat's sockets grow with it. The validator: a dog holding a briefcase "in its hand" (by joint, by socket, by `pick_up`), a dog holding it in its mouth, constraints on the follower's own limbs, actions a rig cannot perform, sockets and grips on props, `reparent_prop` with an attachment object, build aliases, and a Fountain `CHARACTER` line with `type=quadruped`. Traced: the completion test (a cat's paw placed on a prop by the solver, its bones kept), sockets recorded in the trace and placed where they should be, and (with Blender) placed in the same places by `trace2blender.py`. |
| `test_validate.py` | The JSON validator and the `pam-validate` command, including what they report for each fixture. |
| `test_action_specs.py` | `pam/action_specs.py` lists exactly the actions `pam_player.py` dispatches. |
| `test_fountain2pam_warnings.py` | `fountain2pam.py --warnings-json`, and that the validator reports the same `# REVIEW` comments. |
| `test_dry_run_updaters.py` | Manim advances updaters on every frame in dry-run mode (see below). |
| `test_version_label.py` | `pam.__version__` and the module docstrings agree. |

## Fixtures and golden traces

The fixtures are nine screenplays in the repository root:

- `screenplay_alice-meets-bob.json`
- `lucy-meets-lenny2_pam.json`
- `wdj_nona-vs-governor-venus3.json`
- `abe-isaac_wrist-pull_slice.json` (the vertical slice: timeline, contact
  constraint, sampled trace piece; trace version 5)
- `abe-isaac_overlap_timeline.json` (Milestone 2: one timed parallel block
  with a walk, overlapping moves, two lines of dialogue, two camera moves,
  and a grip that starts and ends inside the block)
- `abe-isaac_scene2-gags.json` (Milestone 3: `pull_immovable`, `slip_on_back`,
  `cork_pop_up` and `mismatched_hug`; the last two run inside timed parallel
  blocks, under dialogue and camera cuts)
- `abe-isaac_knife-break.json` (Milestone 4, Stage 4a: the breakaway knife of
  Scene 2. Abraham draws the knife from his satchel, Isaac takes it by the
  handle with a `joint_to_prop` constraint, the handle comes away and the
  blade drops into the bowl inside a timed parallel block, and Abraham
  gathers the pieces and drops them into the satchel)
- `abe-isaac_scroll-revision.json` (Milestone 4, Stage 4b: the scroll.
  Abraham takes it from his belt, unrolls it, writes the line with a quill
  while he moves, turns its period into a question mark, crosses out THE
  KNIFE? and writes HIS SON. while Isaac says a line, and lets it trail as
  he runs; three of these are steps of timed parallel blocks)
- `abe-isaac_rope-snap.json` (Milestone 4, Stage 4c: the rope. Abraham
  slings the coil over his shoulder and walks with it, winds it round
  Isaac's wrists while Isaac says a line, and yanks the knot tight; it
  follows the wrists as Isaac moves his arms; Isaac flexes and it snaps,
  with two camera cuts, and its pieces recoil and lie on either side of
  the altar. The tie and the snap are steps of timed parallel blocks)

`projects/abe-isaac/` is another kind of fixture: six scenes and a sidecar
with a `continuity` block. The tests always work on a private copy of it,
since validating or playing a scene writes to the ledger. Since Milestone
5 its scene files are compiled from `source/script.fountain` and
`cues/animation_cues.json` (`fountain2pam.py --project`); the Milestone
4 tests run on them as they are.

The first three predate the timeline. They are the proof that it is opt-in:
they must keep tracing as version 4 and keep matching their golden traces.

Their traces are stored in `tests/golden/`. `tests/golden/BASELINE.json` records
the reference commit (`8af434d`, the code the baseline protects), the PAM
version label at that commit, the tolerance, and the recording environment
(Python, Manim, platform). Each fixture also has a `recorded_at` entry; the
`lucy-meets-lenny2_pam.json` trace was recorded again after that fixture was
corrected.

The six version 5 traces were recorded again in Milestone 7, when the
trace gained `"events"`, `"opacity"` and the `"params"` of the steps of
timed blocks. The change only adds keys: each stored trace is the one
before with those keys added, and no value it already had changed. The
three version 4 traces did not change.

Five of the six version 5 traces (all but the wrist-pull slice, which
has no dialogue) gained an `"opacity"` list on their speech bubbles in
Milestone 8, when the tracer started recording a line's fades
(`frames_in`, `frames_out`). Only that key was added: every other value
is as it was.

Eight of the nine traces were recorded again (each has a new
`recorded_at`) when scaled figures stopped bobbing as they walk
(`test_scale_anchor.py`): only heights changed, of the joints of scaled
figures in poses that lift the anchor foot (walk and run keyframes, the
lean of `pull_immovable`) and of the props and rope those figures carry;
no horizontal position, frame or timing changed. `abe-isaac_knife-break.json`
did not change.

### When a golden test fails

The failure lists the values that differ, by their path in the trace, for example
`tracks.lenny[3].to.head[0]: golden 4.5003, fresh 4.5028`.

- If you did not mean to change how PAM moves or times things, the change you
  made has a side effect. That is what the test is for.
- If the change is intended, record new golden traces and commit them with a
  note on why they changed:

  ```bash
  python tests/update_golden.py                              # all of them
  python tests/update_golden.py lucy-meets-lenny2_pam.json   # just one
  git diff --stat tests/golden
  ```

Editing a fixture screenplay also requires recording its trace again; a test
says so if you forget.

### Strict and portable comparison

PAM draws text in "Courier New". A machine without that font substitutes
another, so speech-bubble sizes and glyph outlines differ from machine to
machine even when the performance is identical. The tests therefore measure
one line of text first:

- **strict**: the measurement matches `BASELINE.json`; every value is compared.
- **portable**: it does not match; the font-dependent values (bubble size,
  position and tail, card and prop outlines) are skipped, with a warning.
  Joint motion, timing, camera, props, visibility, and actions are still
  compared.

The stored traces were recorded on Linux, where Liberation Mono stands in for
Courier New. On a Mac with the real font, expect the portable comparison. To
get the strict comparison on your own machine, first check that the portable
comparison passes, then run `python tests/update_golden.py` there and commit
the result. `PAM_GOLDEN_MODE=strict` or `PAM_GOLDEN_MODE=portable` forces a
mode.

## The Milestone 8 completion test

The roadmap's test for Milestone 8 reads: *Blender matches the Manim
animation in movement, staging, prop identity, and timing before
detailed geometry and materials are added.* It is
`test_blender_parity.py`, over all six scenes of `projects/abe-isaac`.
Blender renders at 30 fps from the 15 fps trace; trace frame f is keyed
on Blender frame 1 + 2f, and parity is checked on the keyed frames,
with the tolerances of `trace2blender.PARITY_TOLERANCES`, against
`trace_replay.py` (which the Milestone 7 test holds to what Manim drew):

| What | Tolerance |
|---|---|
| every joint of every figure on screen | 0.002 units |
| the camera's center (on the figures' plane) and width, cuts included | 0.002 units |
| joints, props and bubbles on the screen (through the Blender camera, against Manim's frame) | 0.5 % of the frame |
| a prop's position (box center, or its anchor) | 0.005 units |
| a prop's turn | 0.1 degree |
| a scaled prop's size | 2 % |
| a rope's control points | 0.002 units |
| a speech bubble's position (`--parity`) | 0.005 units |
| the opacity of figures, props, cards and bubbles | 0.002 |
| what is on screen (figures, props, bubbles, cards), prop states (the scroll's shape), the phone's screens, the scroll's text and strike lines, the background, the number of keyed frames and the film's length (frame 2N), one Blender object per figure and per prop object | exact |

The `--parity` build is held to all of it; it turns off the builder's
departures from Manim (`trace2blender.set_parity`). The measured worst
joint error is 0.0009 units, and the camera's 4e-7.

The default build keeps its departures, with these stated exceptions:

- a move keyed with Blender's own easing curve (`--tol`, default
  0.015): a joint or a held prop may be off by 1.5 % of the distance
  its move travels, besides the tolerance (measured: 0.0087 units, at
  the knife's handoff in Scene 2);
- the narrower male hips (`--hips 0.65`): the hips are compared by
  their midpoint, and a prop carried on a hip (the satchel, the scroll
  in Abraham's belt) is not compared;
- speech bubbles kept at their wide-shot size and inside the frame
  (all of Scene 5's, about half of Scene 6's): compared for timing and
  opacity only;
- the camera's tilt, which follows the framing (8 degrees in shots at
  least 6 units wide, level in shots 2 units wide or less): the screen
  is compared in level shots only.

Cards are shown without their backing panel in both builds; that is
appearance, and their place, timing and fades are compared. The
default build's spline locomotion (with foot locking and a hip bob)
and its floor lift for props and ropes do not apply to the six scenes
(every move is a step of a timed block, and every prop already stands
on the floor); `test_no_locomotion_or_floor_lift_in_the_six_scenes`
checks that. The known open item of Milestone 7 (a prop placed while
its holder fades in) is exempted on the same frames as there.

## The Milestone 7 completion test

The roadmap's test for Milestone 7 reads: *a trace replay reconstructs the
Manim performance's joint movement, camera cuts, prop states, and frame
timings within specified numerical tolerances; version 4 traces still
build.* It is `test_replay.py`, over all six scenes of `projects/abe-isaac`,
with the tolerances of `trace_replay.TOLERANCES`:

| What | Tolerance |
|---|---|
| every joint of every figure on stage, on every frame | 0.002 units |
| the camera's center and width, on every frame, cuts included | 0.002 units |
| a prop's position (box center, or its anchor) | 0.005 units |
| a prop's size | 2 % (the tracer writes a change of size only beyond that) |
| a rope's control points | 0.002 units |
| the opacity of figures, props and on-screen cards | 0.002 |
| what is on screen (figures, props, bubbles, cards), prop states, displays and text, the background, the number of frames, and the frame of every event that shows (a cut, a line, a figure or prop appearing or leaving, a change of state, a display) | exact |

For scale, the frame is 14.2 units wide in a wide shot; the measured worst
case on the six scenes is 0.0003 for joints and 0 for the camera. The one
exception is a known open item: a prop placed while its holder fades in is
recorded where it was built for the frames of that play, so its position is
not compared on the frames of a prop's first move when that move starts on
the frame the prop is first shown (at most six frames for any prop; a test
checks that too). The version 4 half is `test_blender_build.py`, which builds
all three version 4 golden traces, and the golden comparison, which proves
that they are still written byte for byte as before.

## The Milestone 3 completion test

The roadmap's test for Milestone 3 reads: *change Isaac's scale from 1.15 to
1.30 and replay the Scene 2 physical gags; the movements remain coherent
without manual re-blocking, and no elbow or knee flips direction.* It is
`test_gags_survive_isaac_at_1_30` in `test_choreography.py`.

The fixture's Isaac is 0.80 tall and 0.92 wide, which is 1.15 times 0.80, next
to an Abraham of 0.48. The test traces `abe-isaac_scene2-gags.json` again with
only Isaac's `scale` changed, in two readings of "1.15 to 1.30":

- **wider**: his width factor goes from 1.15 to 1.30 (0.92 to 1.04);
- **larger**: all of him grows by 1.30/1.15 (0.80 by 0.92 to 0.904 by 1.04).

For each it checks:

- **no re-blocking**: every beat and every block is on the frame it was on;
- **the pull reads**: Abraham's hand is on Isaac's wrist from the end of the
  reach to the release, Isaac's joints do not move, Abraham's shoulder goes
  back and down until the arm is taut, the arm slackens and snaps taut in the
  heaves, and his feet stay on the ground;
- **the slip reads**: he ends flat, on the ground, head away from Isaac;
- **the cork-pop reads**: Isaac's hand gets down to the offered point, the two
  hands stay together through the pop, Abraham leaves the ground by the
  routine's hop and ends upright on it, beside Isaac and not inside him, and
  Isaac is back exactly where he started;
- **the hug reads**: Abraham stands against Isaac's near side, both arms go
  across Isaac, an arm that cannot reach is straight, and the reported
  shortfall is the measured one;
- **nothing flips**: on every constrained limb the elbow or knee stays on one
  side for the life of the constraint, the side a bent limb was already on;
  and no elbow or knee of either figure jumps from one side to the other
  between two frames of a routine.

A third test sets Isaac's scale to 1.30 outright (more than two and a half
times Abraham). That is outside the character design, and the routines
re-block: Abraham pulls Isaac by the knee and hugs his leg. Two more run the
scene mirrored, and with an Isaac small enough that the hug reaches around.

"Reads" here means these measurable properties. Whether a gag is funny at a
given size is still a judgment for someone watching the render.

## The Milestone 4 completion test (the knife)

The roadmap's test reads: *every knife component reaches its expected state
and location in every scene, with no disappearing or duplicated pieces; the
ledger tests pass independently of the renderer.* It is
`test_knife_completion` in `test_prop_states.py`, and it imports nothing that
draws.

`projects/abe-isaac/scene1.json` to `scene6.json` are validated in order with
`validate_project` (which is what `pam-validate --project` runs). Each scene
opens from the closing entry the one before wrote. The test then reads the
ledger and compares it with a table taken from Draft 3 of the script
(`writing-guides`, `shorts/abe-and-isaac/script.fountain`):

| Scene | Knife | Handle | Blade | Phone |
|---|---|---|---|---|
| 1 | `intact` | joined; the knife is in the satchel | joined | `standby`, with Isaac, out of sight |
| 2 | `broken` | in the satchel | in the satchel | `standby`, with Isaac, out of sight |
| 3 | `broken` | in the satchel | in the satchel | `standby`, with Isaac, out of sight |
| 4 | `blade_carried` | held by Abraham | in the satchel | `recording`, held by Abraham |
| 5 | `blade_embedded` | held by Abraham | embedded in the altar | `live`, on its rock, 480 viewers |
| 6 | `blade_embedded` | at rest on the ground | embedded in the altar | `live`, held by Isaac, 900 viewers |

For every scene it also checks that the knife has exactly its two parts, each
attached to something, that no second knife or stray part is in the entry,
and that the validator found nothing lost or misplaced.
`test_knife_goes_through_the_script_inside_each_scene` checks every change
between the scene ends (the handle in Isaac's fingers and the blade in the
bowl, before Abraham gathers them). `test_prop_trace.py` then plays the six
scenes: the ledger the player writes is equal to the validator's, no scene's
trace has a piece twice, and each piece is drawn at the end of a scene
exactly when the ledger says it is not hidden.

Three choices in those scenes are blocking decisions, not the script's:
Isaac puts the handle in the bowl before Abraham picks the pieces up; Isaac
pockets his phone as he leaves the cave; and Abraham holds the knife by the
blade, handle toward Isaac.

No scene overrides the ledger, and a test checks that. Building these scenes
showed two places where Draft 3 did not say where the knife was (the pieces
in Abraham's hands at the end of Scene 2 and in a satchel at the start of
Scene 3; both in the satchel at the end of Scene 3 and the blade going *into*
it in Scene 4). The script was edited: Abraham has the satchel from Scene 2
on, draws the knife from it, drops the pieces into it, and in Scene 4 takes
both out before he puts the blade back. The satchel is carried in the ledger
with the knife and the phone.

## The Stage 4b completion test (the scroll)

The task's completion test reads: *without rendering, the scroll has its
expected state, text and location at the end of every scene.* It is
`test_scroll_completion` in `test_scroll.py`, and like the knife's it
imports nothing that draws.

The six scenes are validated in order and the ledger is compared with a
table taken from Draft 3 of the script with the scroll-continuity edits
(writing-guides pull request 10):

| Scene | State | Where | What it says |
|---|---|---|---|
| 1 | `rolled` | in Abraham's belt (right hip) | GENESIS / B'RESHIT; AND ABRAHAM RAISED THE KNIFE? |
| 2 to 5 | `rolled` | in Abraham's belt | the same |
| 6 | `trailing` | held by Abraham (left wrist) | GENESIS / B'RESHIT; AND ABRAHAM RAISED HIS SON. |

It also checks the number of revisions in each scene (two after Scene 1,
three after Scene 6), and that the ledger has exactly one scroll and the
validator found nothing misplaced. Two more tests check the revisions:
each carries the scene it was made in from scene to scene, and every
change inside Scenes 1 and 6 comes in the script's order. The page at the
end still shows the struck words (THE KNIFE, the period, the question
mark) with HIS SON. after them.

Draft 3 did not say what the scroll says or where it is in four places:
whether the question mark replaces the period, where the scroll is from
Scene 1 to Scene 5 (in the satchel or in his hands), that he takes it
from somewhere in Scene 6, and who holds it as it trails. The proposed
script edits (a pull request in `writing-guides`) answer all four, and
the scenes follow them. `test_the_project_needs_the_script_edits` shows
what happens with the other reading of the question mark (`KNIFE.?`):
Scene 6 cannot cross out THE KNIFE?.

One choice is blocking, not the script's: the quill lives in the
satchel (Scene 6 "pulls a quill from the satchel"); Abraham takes it out
to write in Scene 1 and in Scene 6 and puts it back each time.

## The Stage 4c completion test (the rope)

The task's completion test reads: *without rendering, the rope has its
expected state, pieces and location at the end of every scene.* It is
`test_rope_completion` in `test_rope.py`, and like the others it renders
nothing. With the knife's and the scroll's, it completes Milestone 4.

The six scenes are validated in order and the ledger is compared with a
table taken from Draft 3 of the script with the rope-continuity edits
(a pull request in `writing-guides`):

| Scene | State | Pieces | Where |
|---|---|---|---|
| 1 | `loose` | joined | at rest by the cave entrance, out of sight (in the cave) |
| 2 | `loose` | joined | on Abraham (`rshoulder`) |
| 3 | `loose` | joined | on Abraham (`rshoulder`) |
| 4 | `tightened` | joined | around Isaac (`lwrist`, `rwrist`) |
| 5 | `tightened` | joined | around Isaac (`lwrist`, `rwrist`) |
| 6 | `snapped` | apart | `piece_a` at rest left of the altar (x 0.25), `piece_b` at rest right of it (x 2.95), on the ground |

For every scene it also checks that the rope has exactly its two pieces,
joined to it until it snaps, that there is one rope, and that the
validator found nothing lost or misplaced.
`test_the_rope_goes_through_the_script_inside_each_scene` checks every
change between the scene ends, and `test_no_scene_overrides_the_rope`
that no scene departs from the ledger. `test_prop_trace.py` plays the
six scenes and checks that the trace shows the rope where the ledger
says at the end of each.

Draft 3 did not say where the rope was or what became of it in three
places: where it came from (it first appeared in Scene 3, with nothing
in Scene 2), how Abraham carried it in Scene 3 and where it was when he
began to tie Isaac in Scene 4, and where its halves went when it
snapped in Scene 6. The proposed script edits answer all three: a coil
lies by the cave entrance in Scene 2 and Abraham slings it over his
shoulder as he leaves; he carries it there in Scene 3 and takes it from
his shoulder in Scene 4; and its two halves fly off Isaac's wrists and
land in the dirt on either side of the altar. The scenes follow them.
`test_the_project_needs_the_script_edits` shows what happens without
the pickup: the rope is still by the cave entrance in Scene 3.

Two choices are blocking, not the script's: the coil hangs from
Abraham's right shoulder (his satchel is at his left hip), and Isaac
holds out his wrists in the `reach_forward` pose, which Scenes 5 and 6
open in. The roadmap's routine table puts `reach_and_tighten` ("Isaac
accidentally tightens his knot") in Scene 5. That beat is from Draft 2;
in Draft 3 Abraham yanks the knot tight himself in Scene 4 and nothing
happens to the rope in Scene 5, so the scenes follow Draft 3.

## The Milestone 5 completion test

The roadmap's test reads: *recompiling the Fountain screenplay does not
erase hand-authored choreography or incorrectly frame the critical
inserts. Orphaned cues are reported.* It is in `test_fountain_cues.py`,
in three parts, and it renders nothing (the inserts are checked in
traces, a dry run).

**The choreography is kept.**
`test_recompiling_keeps_the_hand_authored_choreography` compiles the
project and finds each of the 42 cues in its scene, verbatim and in one
piece after its `# CUE` comment, and each scene's `before` and `after`
steps at its start and end. `test_rewriting_the_prose_keeps_the_choreography`
rewrites the prose around two beats (and moves one note to its own line)
and recompiles: the steps come out the same. The Milestone 4 tests run
on the compiled scenes: the knife, scroll and rope completion tests
pass, and the ledger the six scenes write is byte for byte the one the
hand-authored scenes wrote (`test_the_ledger_in_the_repository_is_up_to_date`).

**Orphans are reported.** `test_orphaned_cues_are_reported` renames one
beat in the screenplay and deletes the paragraph of another: the
compiler lists the two cues that lost their beats and the beat with no
cue, and `--check` fails. `test_a_cue_for_another_scene_is_reported`
does the same for a cue filed under the wrong scene and a setup for a
scene the project does not have.

**The critical inserts are framed.** Scenes 1, 2, 4, 5 and 6 are traced,
and every insert is a fitted shot:

| Scene | Insert | Framed on | What the test checks |
|---|---|---|---|
| 1 | the scroll, "AND ABRAHAM RAISED THE KNIFE." | its text (5.8% cap height) | all the text in the frame on every frame, filling it from side to side; the line reads as the script says |
| 2 | the knife coming apart in Isaac's hands | the knife (0.55 wide) | the handle in the frame on every frame; the knife whole in the frame at the cut, broken by the end |
| 2 | the blade dropping into the bowl | the bowl, and where the blade lands (0.72 wide) | the bowl in the frame on every frame; the blade lands during the shot and is in the frame from then on; the CAMERA note stands for the cue's cut, not a second one |
| 4 | the phone, a big red LIVE button | the phone (4.1%) | the phone in the frame; its screen shows the record button |
| 5 | the phone going LIVE, the count climbing | the phone, from frame 0 | in the frame; the count reaches 240; the scene opens on it |
| 5 | the count doubling, the comment | the phone on its rock | in the frame; 480 and IS THAT A REAL KNIFE; the legacy insert (7 wide, centered at y = 1.5) would miss it |
| 6 | the scroll, "AND ABRAHAM RAISED HIS SON." | its text (4.3%) | as in Scene 1 |

On every frame of each insert the smallest text on the subject is at
least `TEXT_MIN` (3%) of the frame's height, measured on the scroll's
lines and the phone's screen as they are drawn on that frame.

What "frames well" leaves to a person: nothing checks that another prop does not cover the subject
(in Scene 4 the knife handle covered the LIVE button until a pose step
was added to the cue `s04_picks_up_phone`).

## Findings recorded while building the baseline

**Updaters in dry-run mode (Milestone 1, task 7).** Manim does advance
updaters on every frame in the dry-run mode the tracer uses: with Manim 0.22.1
(Cairo renderer) a dry run calls each updater at exactly the same times and
with the same `dt` as a render that writes video. So the tracer does not need
to step constraints itself. One thing to plan for in Milestone 3: the tracer
looks at the scene only before and after each `play`, so it does not yet *see*
the frames in between. Recording a `sampled` piece needs a per-frame sampler,
and an updater is a workable place for one.

**A frame listener that outlived its block (fixed in the timeline
hardening).** `pam.timeline.Block.run` adds a scene updater while a tracer is
listening and removed it with `scene.remove_updater(self._tick)`. Manim removes
updaters by identity, and `self._tick` is a new bound-method object each time it
is written, so the updater stayed. After the first timed block of a scene the
tracer went on recording frame by frame to the end of the scene. The positions
were right, and ordinary renders were never affected, because the updater is
only added while tracing; but the trace was larger than it had to be, and moves
after the block lost their pose names and easing in it. `Block.run` now keeps
the bound method in a variable and uses it for both calls. Two golden traces
were recorded again for this: in `abe-isaac_overlap_timeline.json` only
`stats.plays` changed (96 to 90: the six frames of the closing wait are one
wait again), and in `abe-isaac_scene2-gags.json` Abraham's four-frame slip is
one piece with its easing instead of four straight ones.

**The `scale` action does not run (found in the timeline hardening, not
changed).** `act_scale` in `pam/actions.py` calls `fig.set_scale(...)`, and no
figure class has that method, so a `{"action": "scale", ...}` step raises
`AttributeError`, at the top level and in any `parallel` block. No fixture or
screenplay in the repository uses it; characters get their scale from the
`cast` step. It is listed among the actions a timed block can run, and the
validator accepts it.

**Stateful props (Milestone 4, Stage 4a).** Five things turned up.

- *A display may only be redrawn between two plays* (the same Manim rule as
  for bubbles in timed blocks). A viewer count that climbs is therefore one
  play per frame, and the phone's screen is redrawn after each.
- *A prop moved by something else's updater is not redrawn.* Manim paints
  everything before the first "moving" mobject once per play. A prop kept
  on an attachment gets an updater of its own that does nothing, which marks
  it as moving.
- *A prop on a hand and a hand on a prop.* Attachments are placed, then the
  contact constraints are solved, then attachments are placed again, on
  every frame, so a prop in a constrained hand and a hand constrained to a
  held prop both come out right.
- *A turned blade's bounding box is not centered on the blade.* Manim keeps
  the box center on the target; the Blender model is shifted back by the
  difference at each angle (up to 0.016 units).
- *The elevator's doors slide inside its own outline*, so the prop's box in
  the trace never showed them opening. Its state does now.

**The scroll (Milestone 4, Stage 4b).** Four things turned up.

- *Text is redrawn between plays, like a display.* Writing over `frames`
  is one play per frame, as a climbing viewer count already was.
- *A prop whose shape changes must not be followed by its bounding box.*
  Rolled, open and trailing, the scroll's box is in three different
  places relative to the hand. The scroll is kept on its attachment by its
  grip (its near roller), the tracer records the grip as its position, and
  the Blender model is built from the grip, so the hold offset Blender
  uses does not change when the scroll unrolls in the hand.
- *A prop that had not yet arrived on its attachment traveled from where
  it was built (fixed).* A prop attached to a character is put on its
  attachment on the first frame played after the character is on stage.
  If the very next step moved the prop over some frames, the move began
  from where the prop was built (the middle of the stage), and the trace
  had no record of its first attachment. This was Stage 4a behavior, for
  every stateful prop. A prop that is about to travel is now put on its
  attachment first, and so is what it is attached to (the quill in the
  satchel on Abraham's hip). No golden trace changed with the fix: in the
  seven fixtures before this stage no prop moves in that situation.
  `test_a_prop_moved_right_after_its_holder_appears_starts_on_its_attachment`
  in `test_prop_trace.py` checks it.
- *Fonts.* Installing the TeX fonts needed to rebuild
  `pam-reference-book.pdf` (Debian's `texlive-fonts-extra`) also installs
  `fonts-croscore`, and fontconfig then gives Cousine instead of Liberation
  Mono for "Courier New". Its metrics are the same, so the text probe still
  passes and the comparison stays strict, but the glyph outlines in the
  traces differ and two legacy golden traces fail. Check
  `fc-match "Courier New"` before recording or comparing golden traces.

The README's "Stateful props" examples named `open_doors` and `close_doors`
as actions. Those are methods of the prop; the actions are `elevator_open`
and `elevator_close`. The examples are corrected.

**The rope (Milestone 4, Stage 4c).** Seven things turned up.

- *A rope's shape is not in the books.* The `World` (and so the
  validator and the ledger) keeps the rope's state and attachments; its
  shape follows from them and is worked out on every frame by the
  `StateManager`. So the ledger stays small and the completion test
  needs no geometry.
- *Changing shape in place is a travel too.* Pulling the knot tight
  changes no attachment, only the state. A rope that is where it
  belongs would take the new state's shape at once when it is put on
  its attachment again at the start of the step, so a step with
  `frames` keeps the shape the rope had and turns it into the new one
  over its frames, as a move does.
- *A blend of two shapes shrinks.* Blending a coil into a loop point by
  point made the rope shrink to a small knot halfway across.
  `_blend_shapes` moves its middle in a straight line and its points
  toward their new places, while its size goes evenly from one shape's
  to the other's. In the fixture and in Scene 4, Isaac's turn to hold
  out his wrists and the rope's move from Abraham's shoulder now share
  their frames (one timed block, both 18 frames), so the rope arrives as
  his hands do. Aiming at a loop round his wrists while they were still
  far apart stretched the rope across his body on the way, so a rope
  going round joints it was not round before aims at a loop drawn in
  toward their middle that opens out as it arrives.
- *A rope is not held.* A prop on a character emits `prop_attach` and
  the tracer turns that into a hold, which Blender follows with a
  constraint on the hand. A rope's pieces have no holds: their control
  points already say where they are, frame by frame, and Blender keys
  them directly.
- *Blender does not recompute automatic handles on animated points.*
  With `AUTO` handles the curve kept the handles of its first shape and
  drew spikes as the points moved. `trace2blender.py` works out smooth
  (Catmull-Rom) handles itself and keys them with the points; the curve
  passes through every control point.
- *`figure_frames` is exact only at the ends of moves outside timed
  blocks.* The tests that follow the rope on Abraham's shoulder as he
  walks, and round Isaac's wrists as he moves his arms, check the
  frames on which it is exact.
- *Fonts, again.* The reference book needs `newtx` (in Debian's
  `texlive-fonts-extra`), `binhex.tex` (`texlive-plain-generic`) and the
  TeX Gyre metrics (`tex-gyre`). Installed with
  `apt-get install --no-install-recommends`, `fonts-croscore` is not
  pulled in and "Courier New" still falls back to Liberation Mono, so
  the golden traces stay strict.

**The referee report on Milestone 2.** `test_timeline_hardening.py` holds what
came out of it:

- Overlap detection compared only neighboring moves of a figure, so a long move
  with two short ones inside it was reported once. Every pair is compared now.
- Two steps that set the whole pose of one figure on the same frames are an
  error, and so is a block whose `frames` is shorter than its steps need. Both
  were warnings. The player is unchanged and plays such a block.
- A camera cut in the middle of a move framed the figure where the move would
  leave it: one stride ahead in a walk, the whole distance in a sliding
  `morph`. It frames the drawn figure now. A cut on a figure at rest is
  unchanged. One cut in `abe-isaac_scene2-gags.json` falls on the first frame
  of Abraham's pop and moved with this (camera center 0.24 to -0.72).
- On a frame where one move ends, another begins, the camera cuts and a
  constraint is released, the order is: ends, constraints, starts.
- At 30 fps an untimed action can leave the scene half a frame off the 15 fps
  clock. Lengths were already exact. Reported frame numbers could be off by
  one, and a constraint with `frames` could be released half a frame early or
  late; frames are now counted from where the block or the constraint starts.
  The tracer always runs at 15 fps, where this cannot happen.
- A `fade_out` on a figure that another step is moving is still a warning. It
  holds the figure still where it is while it fades.

**The fixtures themselves.** `pam-validate` finds no errors in the three
fixtures. `lucy-meets-lenny2_pam.json` originally had two dead steps left by
the compiler: `trot_to` aimed at `lucy` (a human) and at `ramis` (a name that
is never spawned; the dog prop is called `dog`). The player skipped both with
a "not a DogGraph" message. The fixture now spawns the dog first and has it
trot to center stage, and its golden trace was recorded again. The cause was
in `fountain2pam.py`: its "trots/jogs" rule used the character's name where
the `dog` prop key belongs, and applied to humans too. The rule now addresses
a dog by its prop key, spawns the dog before its first trot, and leaves a
human who jogs to the humanoid rules (which emit `run_to`). Of the four
`.fountain` files in the repository only `lucy-meets-lenny2_pam.fountain`
compiles differently.

**Every screenplay in the repository validates.** `test_validate.py` checks
all the `.json` screenplays in the repository root, not only the fixtures.
In `tntd_screenplay+sound_2026-07-12.json` this meant three corrections:
26 `pause` steps (not an action, so the pauses never happened) became `wait`;
`set_uniform` became `change_uniform`; and a `move_prop` that named
`athena_seat` now moves `seat_athena`.

**The patch guide.** `fountain2pam.py` prints "(Hints also written as
_comment entries at bottom of JSON.)", but it appends the hints after the
JSON file has been written, so they are not in the file. The compiler's
output is unchanged here; `--warnings-json` captures the hints.

**Frame counts in Manim (vertical slice).** Manim renders
`len(numpy.arange(0, run_time, 1/fps))` frames for a play, and for some whole
numbers of frames the plain quotient is a hair too large: 23/15 and 31/15
seconds render 24 and 32 frames. A wait during which nothing can change is
counted differently again (`int(run_time * fps)` copies of one frozen frame).
`pam/timeline.py` therefore passes `n/15` seconds less one nanosecond, and the
player steps a wait given in frames frame by frame. `test_timeline.py` checks
every count from 1 to 45.

**Two tracer fixes found on the way.** `Scene.wait` plays through `Scene.play`,
and the tracer wraps both, so a change during a wait was recorded twice; the
duplicate is now dropped. Overlay ids for gloves and shoes were handed out in
set order, which varies from run to run, so two traces of the same scene could
differ; the order is now sorted. Neither changes the three legacy golden
traces.

**Timed blocks (Milestone 2).** Four things turned up while building them.

- *Mobjects can only come and go between plays.* Manim decides at the start
  of a `Scene.play` which mobjects it redraws, so a bubble that fades in
  halfway through a play is not drawn. A timed block is therefore cut at
  every frame on which a step starts or ends, and each stretch is its own
  play. An empty mobject at the back of the scene makes Manim redraw
  everything during the block.
- *Finishing an animation undoes a contact for an instant.* When a step ends,
  its animation puts the joints on the pose's targets, including a wrist that
  a constraint was holding. Nothing is drawn in that state, but the tracer
  saw it and recorded a jump (0.6 units, visible in Blender). The block now
  runs the updaters again after finishing steps, as `Scene.play` does.
- *A fade-out needs its group in the scene.* `Scene.play` adds an animated
  mobject that is not in the scene as itself (a figure's edge group; its lines
  are) before it begins, and `FadeOut` relies on that to remove it at the end.
  The block does the same.
- *One frame is exactly 1/15 s.* For a single frame the nanosecond that
  `frames_to_seconds` subtracts makes Manim warn that the play is too short
  (and then use 1/15 s anyway). One frame is now passed as exactly 1/15 s,
  which is exact at 15, 30 and 60 fps.

The tracer records a timed block frame by frame (one linear piece per frame
for whatever moved), since a play there is a stretch of several moves and has
no single rate function. `seconds_to_frames` now rounds halves up (0.3 s is 5
frames); Python's own rounding would give 4 for 0.3 s and 8 for 0.5 s.

**The camera mode switch.** `PAM_CAMERA_MODE=0` does not turn camera mode
off: the player tests `bool(os.environ.get("PAM_CAMERA_MODE", "1"))`, and the
string `"0"` is true. Only an empty value turns it off. This is left as it
is here, because changing it would change how existing command lines render.

**What the Blender check does and does not show.** The tests measure, inside
the built `.blend`, the distance between the constrained hand and the wrist on
every frame: zero for the wrist-pull, under 0.002 on keyed frames and under
0.01 between them when the wrist itself moves. They do not judge how the scene
looks.

**Fountain+ cues and fitted inserts (Milestone 5).** Seven things turned up.

- *The compiler dropped every insert.* Without a project, `fountain2pam.py`
  places a camera marker where a speaker's clip ends, with the clip's last
  `CAMERA` note; a `CAMERA` note between two action lines is overwritten by
  the next one before any clip ends. Compiled that way, none of the six
  inserts of Draft 3 survives (its markers are all wide or medium shots). This is left alone (it would change
  the output for every screenplay); in project mode the cut is where the
  note is.
- *The legacy insert misses props low on the stage.* It is 7 units wide and
  centered at y = 1.5, so a phone propped on a rock (y about -2) is below
  the frame. Fitted shots (`"fit": "bounds"`) are opt-in, so the legacy
  insert is unchanged.
- *A broken knife moves out of a frame set at the cut.* At the cut the knife
  is whole in two hands; the blade then drops 2.2 units into the bowl.
  Framing the box at the cut would show the hands and lose the blade, so a
  fitted shot also holds where the shot's steps send its subject before the
  next cut. The steps are read from the screenplay, not simulated: a target
  that moves during the shot (Isaac's hand, as he straightens) is taken
  where it is at the cut, which the margin covers here.
- *One shot was too wide for the knife.* Holding both the hands and the
  bowl 2.2 units below made a 5.2-unit medium cut-in. The script now has
  two inserts (the knife, then the bowl), the cue makes the second cut on
  frame 6 of the break block, and a move counts only in the shot it ends
  in. The screenplay's CAMERA notes after a beat stand for the cuts its
  cue makes, so they are not cut twice.
- *A fitted cut needs its subject.* Scene 5 opens on an insert of the
  phone in Abraham's hand, before he fades in. At first the opening cut
  came after the scene's `before` steps (18 frames of wide shot); it now
  comes first, and the phone is found in the hand of Abraham as his
  `fade_in` will build him. Played in that order, the setup left 12
  frames of empty sky in the insert, so Abraham now fades in first: 6
  frames of him drawing in at the insert's size, then the phone, while
  the rock, the altar and Isaac fade in out of the shot. A `fade_in`
  always takes frames (an edge pass, then a dot pass), so a scene that
  opens on a prop in a hand opens on the hand drawing in.
- *A prop that appears in a hand is traced at the origin for a moment.*
  When a figure fades in holding a prop, the trace has the prop at the
  origin and moving to the hand during the next step that is not a
  timed block (frames 6 to 9 of Scene 5; on main the scroll in Scene 2
  and the phone in Scene 6 do the same). The render has it in the hand
  on every frame. This is left alone (fixing it would change traces);
  the insert tests skip the frames of that move. A subject that is declared but not yet on its
  attachment is framed where the prop-state books keep it.
- *The trace follows a scroll by its grip*, not by the center of its
  bounding box, so the completion test places the scroll's text on the
  grip.
- *Finding a character cue.* The compiler finds an element's line in the
  file by matching the start of the line, so `ISAAC` also matches the
  action line `Isaac finally looks up.`; that is left as it is for the
  notes it already fires, and beat notes use the line that is the cue
  itself.
- *`fountain2pam.py` never had PAM's prop types.* It loads `pam/props.py`
  under a stand-in Manim to read `PROP_TYPES`, the import fails
  (`linear` is not defined), and it falls back to ten built-in names, so
  it does not know `knife`, `phone`, `scroll`, `rope`, `bowl` or `altar`.
  This is left alone (it would change its output); the stand-in module
  was also left in `sys.modules`, which mattered only in a process that
  imports Manim afterwards, and it is now removed.

## Manim version

`requirements.txt` pins Manim 0.22.1, the version the golden traces were
recorded with. The timed blocks rely on three things about that version: a
mobject added or removed in the middle of a play is not redrawn, an animation's
`finish()` puts a constrained joint back where the pose has it, and a fade-out
expects its mobject in the scene. `pam/timeline.py` works around each inside
the block runner. To try a newer Manim, install it and run `python -m pytest`:
`test_timeline_blocks.py`, `test_timeline_hardening.py` and
`test_choreography.py` exercise all three, and `test_golden_traces.py` says
whether anything else moved.

## The Stage 6a checks (Milestone 6: Scenes 1 and 2 performed)

The roadmap's acceptance rows for Scenes 1 and 2 are judgments
("reads clearly"); `test_performance.py` checks what can be measured,
on a trace of each scene:

| Scene | Gag | What the trace must show |
|---|---|---|
| 1 | Abraham writes | the text is written over 30 frames while his quill hand moves |
| 1 | the insert | at least 24 frames on a fitted insert, with the quill off the line |
| 1 | the question mark | the period becomes `?` on the second insert; a hold of 12 frames or more to read KNIFE?, with nothing over the line |
| 1 | the THUD | his head rises during the startle and he ends looking toward the cave |
| 2 | scale contrast | Isaac's height over Abraham's is 0.80/0.48, on one floor, in one shot |
| 2 | the lift | the barbell above Isaac's head, then on the floor as THUD! comes |
| 2 to 6 | the barbell becomes the altar | hidden in the cave (1), carried off (2), on his shoulders (3), then in Scene 4 on the ground at the THUD and taken apart: boulders apart, the log across their tops, the left boulder straightened by Abraham and put back crooked by Isaac; an altar in the ledger through Scene 6, and never a barbell again |
| 2 | counting | five finger taps (a beat each), none on "And then...", then the hand held up to his face |
| 2 | the wrist pull | his hand on Isaac's wrist for the whole pull, and Isaac's feet do not move |
| 2 | the fall | flat on his back, then a comic hold of 9 frames or more |
| 2 | the cork-pop | the hands together through the pop, Abraham off the ground, then upright |
| 2 | the hug | the arms do not reach around; he is still holding on during "Have you thought about a diet?" |
| 2 | the broken knife | the handle in Isaac's hand and the blade in the bowl |
| 1, 2 | dialogue | every sentence of the script is spoken in a bubble, and no bubble says words the script does not |

They also check that every cue of the two scenes is compiled, that the
Scene 2 routines are on beat notes of action lines, and that the two
scenes end where the ledger says. The contact sheets in the pull
request are the visual check.

## The Stage 6b checks (Milestone 6: Scenes 3 and 4 performed)

`test_performance_6b.py` measures, on a trace of each scene, what the
roadmap's two acceptance rows (Scene 3: "Isaac's effortless movement
contrasts with Abraham's struggles"; Scene 4: "props are staged
correctly; rope and phone interactions are clear") come down to:

| Scene | Gag | What the trace must show |
|---|---|---|
| 3 | the climb | Isaac covers far more ground than Abraham, moving forward on every frame of his stride; Abraham hunches lower than he stands and makes no headway for 8 frames or more |
| 3 | catching his breath | Abraham bent over and heaving while Isaac does not move a joint |
| 3 | the rock | Isaac goes over it in one bound, his feet above it wherever they are over it; Abraham's climb takes four times as long, mostly on hands and knees, with one slide back to the ground; he stands on its top before he slips |
| 3 | the catch | the hand on the collar on every frame from the catch to the set-down, his feet off the ground all that time, the barbell on Isaac's shoulders; he kicks; all five lines in between are said while he hangs; he is set down on his feet and let go |
| 3 | walking on | both off stage, to the left, at the end |
| 4 | the altar | built beside Isaac: neither of his feet is inside it while it goes up |
| 4 | the phone | upright on the top of the rock, put there by Isaac crouched beside it |
| 4 | the heroic pose | Isaac's fists on his hips; Abraham one fist on a hip and the other hand above his neck; side by side |
| 4 | the rope | Isaac seated on the log with his feet on the ground while it is wound round his wrists; loose, tied, tightened, in that order; Abraham's hands near the knot; the yank pulls them away from it on the frames the rope goes tight |
| 4 | lying back | his head drops; his elbows on the log; his wrists together |
| 4 | the phone again | Abraham's hand at the phone on its rock when he picks it up, and the phone in his hand, by the rock, at the end of the scene |
| 3, 4 | dialogue | every sentence of the script is spoken in a bubble, and no bubble says words the script does not |

The same file traces `catch_by_collar` and `tie_wrist_loop` in small
scenes at four combinations of sizes (as cast; Isaac 1.30 wide; Isaac
larger all over; Abraham 0.70, nearly as tall): the collar is held with
no shortfall and the feet clear the ground, and the hands loop round the
wrists at least twice, within reach, without falling short.

## The Stage 6c checks (Milestone 6: Scenes 5 and 6 performed)

`test_performance_6c.py` measures, on a trace of each scene, what the
roadmap's last two acceptance rows (Scene 5: "the accidental livestream,
blade incident, and dramatic silence work"; Scene 6: "rope snap,
embrace, tumble, scroll editing, and final image are complete") come
down to:

| Scene | Gag | What the trace must show |
|---|---|---|
| 4 to 6 | continuity | each figure opens a scene within 0.03 of where the scene before left it (0.06 for the wrists) |
| 5 | the livestream | in the insert, the phone slips with the hand that drops after it, and goes live as he catches it; then he backs away from it facing it, to where the satchel will fall |
| 5 | the knot | Isaac's hands go out toward the phone and stay there through his line; the gap between his wrists ends under 0.4 of what it was; the rope stays `tightened` |
| 5 | the speech | the handle above his head and in his hand; three fingers counted off; the handle higher on "Raise my knife" |
| 5 | the blade | stuck by Isaac, the satchel on the ground, CLATTER! on the frames it flies |
| 5 | the silence | from the end of Isaac's stare to "And then..." (78 frames, over 60 required), no joint of either figure moves (no breathing either), no bubble appears, the shots are the medium on Isaac, the insert (on screen for 24 frames or more with the comment up) and the medium on Abraham, and the handle stays raised |
| 5 | out of fingers | the hand at his face, the handle down; his head lower at the blade than at Isaac; round to the phone |
| 6 | the handle | laid down by his hand, more than 3 from the blade |
| 6 | the knot | Isaac's wrists do not move while it is worked and heaved; Abraham heaves back; his head at the knot for the teeth and for "Not now." |
| 6 | the embrace, the snap, the tumble | Abraham's arms round Isaac before the flex; the rope snaps on the flex frames, the wrists flung apart; Isaac's arms round his father with no shortfall; after the landing, through the hold, Abraham flat on the ground on his back and Isaac above him, both clear of the altar; the halves of the rope on either side of it |
| 6 | the phone | taken from the rock by Isaac; 900 viewers at the end |
| 6 | the scroll | the quill from the satchel; in his hand while he writes; an insert held 30 frames or more with AND ABRAHAM RAISED HIS SON. and THE KNIFE? crossed out |
| 6 | the final image | Abraham flat over Isaac's head on every frame of the carry; caught in three strides; the scroll trailing from his hand; both still in the frame when the black fade begins, and black to the end |
| 5, 6 | dialogue and framing | every sentence is spoken in a bubble, no bubble says words the script does not, and every bubble is inside the frame when it is shown |
| 5, 6 | the ledger | the knife, rope, phone and scroll end each scene in the state, and the phone with the display, the ledger records |

The same file traces the three routines in small scenes at the four
combinations of sizes of Stage 6b: the hands go out at the target and the
wrists come together and only get tighter; the tumble lands the one who
hugs on his back with the other on top, hands on their marks; the hoist
keeps the man held overhead flat and above the lifter's head, both
moving together.

### Adam seat prototype (Milestone 10d)

Run `python3 -m pytest -q -rx tests/test_adam_seat.py` (NumPy; Blender executable or bpy
for saved-file integration). The probe records actual mesh overlaps,
contact gaps, projection, transverse sections and area changes. The lifted
golden walk has a documented expected failure for four bone/seat collisions.
The large planar sit tests support independently. Use `--strict` on
`blender_adam_probe.py` to fail on flagged geometry. See
[the report](../library/blender/adam/REPORT.md) for commands and limitations.
