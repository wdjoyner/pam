# 11b.1 · Shared quadruped rig

![Rest proxies at unit drawing scale](study.png)

These are joint volumes and test skins. Teal marks the trunk, amber the
legs and navy the support surfaces. The rose block is a rigid rider seat.
This view compares builds at drawing scale k = 1. Their film scales differ.
The render does not choose a coat, face, saddle or gait.

## Rebuild from the repository root

Use Manim's Python for the first command. Use a separate Python with the
Blender 4.5.18 LTS bpy module for the remaining commands. Run the study
and studio in fresh processes. They replace the current scene.

```sh
python library/blender/quadruped/contract.py
python -m library.blender.quadruped.study /tmp/samples.blend
python -m library.blender.quadruped.studio /tmp/samples.blend /tmp/quadrupeds.png
python -m pytest -q tests/test_quadruped_contract.py
```

The generator reads PAM's dog_standing pose, writes its unmodified XY
snapshot in standing.json and generates ../shepard/rig.json and
../donkey/rig.json. Run the tests in both environments to include pose
regeneration and saved-file evaluation. The studio writes an inspection
.blend beside its image. In samples.blend the two assets share world space
for measurements. Isolate one collection at a time. The studio separates
them for viewing.

## Importer agreement for Claude (11b.2)

Use the following sequence in the opt-in adapter. It assumes a linked,
active collection in Object mode and identity object transforms. One rig
per character. Existing imports, traces, timings and rigid builds are unchanged.

```python
from library.blender.quadruped import contract as c, rig
m = c.load(asset)  # shepard or donkey
arm = rig.create(m, character, collection)
drop = 0.12  # film floor. Use zero on the study plane.
skin = rig.proxy(arm, m, support_drop=drop)
# For each output frame, using the importer’s own sample clock
points = c.solve(m["build"], joints, facing, k, face, radius, depth, support_drop=drop)
rig.key(arm, m, points, k, blender_frame)
# Once after all keys
rig.finish(arm)
```

* The shared topology has 50 bones (version 2). Bone parent indices refer to the
  ordered bones array, with -1 at the root. Each axes array contains
  local X, Y and Z expressed in world coordinates. Local Y follows the
  segment. Local X points toward the camera for a right-facing planar
  segment. Left-facing poses reverse the transverse axis to keep feet up.
  The matrices are proper rotations with positive scales.
* Use the 18 actual names inherited from library/rigs/dog.json. The build
  file's introductory count of 19 differs from the registry. The traced
  map preserves every joint including the tail target. The inferred list
  includes geometry anchors, socket controls and helper endpoints.
* Replay joints are already posed, proportioned, mirrored and scaled.
  Pass their world XY directly. Supply facing from face.facing with the
  animal's facing as fallback, k from face.k with animal.size as fallback,
  and radius from cast.head_radius as Replay.animal_points does. Only
  unscaled rest geometry takes build_pose. The armature remains at unit
  object scale. X maps to X, screen up to Z and depth to Blender Y.
  Near legs (fl, rl) stay toward negative Y. Depth is an explicit lane
  offset in world units. Move attached props and rider consistently.
* Key every Blender output sample. Keys use constant interpolation to
  avoid blending across cuts. Supply in-betweens in the adapter. There
  is no dependency on the previous sample. The fixture uses deliberate
  out-of-order poses. It is not a playback clip.
* The heel lies 32% (dog) or 44% (donkey) up the lower limb, displaced
  toward the rear in the shin frame. Rear offset is 0.085 or 0.055
  times k and front offset is 0.03 times k. Pads and hooves stay level.
  Each *_sole bone starts at the bottom center. Leg bend preferences
  come from dog.json. Flexion limits in degrees are proposed bounds
  for solved locomotion, measured from straight. Authored poses can
  stretch. The solver deliberately does not clamp them.
* The head aims at the nose. Jaw excursion follows mouth_open. Both
  ears and the three visible tail segments come from animal_shapes,
  including ear angles and follow offsets. tail_tip remains the PAM
  target even on a build with a hanging tail. Socket positions use
  the **head** of each socket bone. Its short vertical axis is a mount
  reference. Shoulder, saddle, muzzle and ear anchors use the same
  formulas as QuadrupedGraph.pam_socket_xy. A socket is not a deform
  group. Use rig.bind on an unbound mesh in rest world coordinates.
* The shared rig provides controls, not a visibility or callout policy.
  The adapter owns cuts, staging, visibility, rider orientation and prop
  timing. Facial surfaces and expressive controls belong to 11c and 11e.

## Calibration and evidence

The rest reach is the sum of the traced upper and lower segment lengths.
For a symmetric straight support leg sweeping 20 degrees on either side
of vertical, the full stride is four times the shorter leg reach times
sin(20 degrees). These are geometric starting values, not validated
cadences. The trunk must drop to keep the foot planted at an angle.

| Build at k = 1 | Front reach | Rear reach | Full stride at 20 degrees |
|---|---:|---:|---:|
| Sheepdog | 0.54148 | 0.54240 | 0.74079 |
| Donkey | 0.75107 | 0.75173 | 1.02752 |

Multiply distances once by k. Tests rotate straightened leg chains
through -20, 0 and +20 degrees and check the 0.5% segment tolerance.
11d must still check achievable support, swing and timing in PAM.

The geometry tests cover 897 visible frames of Abraham 3, 1,553 of
staged Abraham 6 and 800 of staged Balak 1. They check projected
segment degeneracy and four sockets against replay. The separate
Blender fixture keys eight samples per species. Frames 1–4 cover
right and left at 1 and 0.65. Frames 5–8 use Abraham 3 frames
612, 508, 500, 612 and Balak 1 frames 241, 440, 560, 241.
The common -0.85 lane in this fixture is only a test input.

| Reopened Blender 4.5.18 measurement | Maximum error | 11g threshold |
|---|---:|---:|
| Traced joints | 0.00000146 | 0.002 |
| Inferred control endpoints | 0.00000146 | measured separately |
| Socket endpoints | 0.00000169 | 0.005 |
| Evaluated sole centers vs paw targets | 0.00000146 | 0.005 |
| Rigid seat underside vs saddle | 0.00000097 | 0.005 |
| Shuffled vs sequential seeks | 0 | 0.0001 |

The first proxy extended below the floor at the heel by 0.0108.
Terminating the shin inside the pad fixed it. The rest tests check
every vertex against the floor and all four corners of every sole.
Retain the plan's tolerances. A measured sole-to-target error does
not establish a stationary foot during today's sliding trot. Full
imported scene parity, occlusion, moving contact intervals, and
rider collisions remain to be checked after the adapter lands.

## Revision after independent review

The donkey now has a flat saddle proxy. Its top is 0.40 k along X and
0.28 k across Y, centered at the unchanged saddle socket. The rigid test
block is still the rider. The seat has its own deform bone on both rigs
to keep the topology identical. Only the donkey gets a seat mesh.
The four other new bones control individual soles. The original paw
bones and paw sockets remain on the recorded targets.

Pass the same nonnegative **world-unit** support_drop to proxy and
solve. The default is zero. For the film floor pass LIMB_R * 0.6,
currently 0.12, once regardless of k. The bottom of each pad or hoof
is that distance below its own target, including in flight. The heel
segment reaches the sole. No other target moves. To repeat the film
floor test run the following in the Blender Python environment.

```sh
python -m library.blender.quadruped.study /tmp/film.blend 0.12
```

The reopened study checks every seat corner and every bottom corner
of each foot in both configurations. At 0.12 drop all maximum errors
were below 0.000002 and shuffled seek error was zero. The table above
uses zero drop. If a build edit invalidates a manifest (including
a palette change), inspect library/builds/quadrupeds.json and run
`python library/blender/quadruped/contract.py` with Manim, then review
both regenerated files and run the tests.

### Importer decisions and remaining checks

David approved a starting lane of -0.85 for Shepard and -1.0 for the
donkey. Keep Balaam rigid on the saddle until Milestone 12. The 11a
depth studies used Shepard in both cases (-0.85 in Abraham 3 and
-1.0 in Abraham 6). Recheck Abraham 6 and measure donkey clearance
with the rider and his props before treating those lanes as final.

* Claude's zero-drop samples found floor intrusion in seated or lying
  limb volumes up to 0.058 for Shepard and 0.041 for the donkey.
  Check those poses at the actual film drop and fit the final skins.
* The symmetric estimate above would require about 8–11 strides per
  second for Shepard's dashes. In 11d test longer bounds and preserve
  the authored leap. No cadence or sliding exception is approved here.
* Facing left uses a half-turn in 3D rather than a planar mirror.
  Check any one-sided markings and the near/far leg convention at turns.

## The importer (11b.2)

`trace2blender.py SCENE.trace.json OUT.blend --quadrupeds auto` shows
every sheepdog and donkey of the cast as its rig (`importer.py`). It is
off by default, and a build without the option never imports it.

* On every Blender frame the rig's 18 joints are the rigid animal's own
  (`sample_character`), and facing, size, ears and mouth come from the
  face row of the trace frame shown. Nothing is re-timed and no gait is
  solved. At a turn, the frame between two trace frames takes the
  facing its body has.
* Lanes: Shepard -0.85, the donkey -1.0 (`--quadruped-lanes name=dy`
  for another; 0 with `--parity` unless given). The rigid animal is
  moved into the same lane and hidden (`--quadruped-control` keeps it
  showing). Its joint empties still carry what the trace hangs on it.
* `support_drop` is `LIMB_R * 0.6` (0.12), passed to both `proxy` and
  `solve`.
* A rider (a `root_lock` onto the animal) stays the rigid figure it is
  and moves into the lane while the lock blends in, out over four trace
  frames after the release. Props the trace puts on the animal or the
  rider move with them.
* The rig and proxy show exactly when the rigid animal would. A fade is
  a cut for the proxy.

Three tools reopen a saved scene (run from the repo root, with bpy):

```sh
python -m library.blender.quadruped.verify_import OUT.blend SCENE.trace.json
python -m library.blender.quadruped.clearance OUT.blend SCENE.trace.json out.json
python library/blender/quadruped/scene_digest.py OUT.blend --skip NAME,...
```

`verify_import` measures joints, inferred controls, sockets, soles,
lanes, scale, visibility, the rider's seat and out-of-order seeking
against the trace and exits 1 past a limit. `clearance` reports what an
animal, its rider and what they carry intersect or pass in depth.
`scene_digest` shows that everything else is where a plain build has
it. Results for the film scenes are in
`library/blender/review-11b2/REPORT.md`.

