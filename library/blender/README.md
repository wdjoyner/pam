# Human rest armatures (Milestone 10a)

Run from the PAM repository root. The first command needs only Python. The
second runs a standalone Blender process, starts an empty scene and writes
both the manifest and an inspectable armature-only file. Use an output
directory outside the repository. Replace adam with eve for the other cast member.

```sh
python library/blender/human/build_human.py adam /tmp/pam-rigs
blender --background --factory-startup --python-exit-code 1 \
  --python library/blender/human/build_human.py -- adam /tmp/pam-rigs --blend
python tests/test_human_armature.py -v
```

The optional schema and saved-file tests require Python jsonschema (Draft
2020-12) and a blender executable on PATH, respectively. Tests report skips
when a dependency is absent. The generated files are build outputs.

## Importer interface

Inside Blender with the repository root on sys.path, call the builder in
Object Mode. It adds new objects to the scene and refuses name collisions.
The standalone CLI's scene reset is separate from this API.

```python
from library.blender.human import armature, build_human

data = build_human.load_asset("eve")
objects = armature.build_armatures(data)
right = objects["right"]
limbs = {k: b["length"] for k, b in data["bones"].items() if b["limb"]}
```

- Validate serialized data with human/asset-schema.json. The builder also
  recomputes the topology and rest lengths before entering Edit Mode.
- Version 1 stores the right variant in Blender XYZ, unscaled Manim units.
  The rest_pose field selects standing_side. Regenerate any earlier
  front-view manifests and .blend files. PAM scales the profile's X
  coordinates by build width and keeps the side-view torso height. Cast scale, screen position and garment widths do not enter the
  skeleton. Positive X is screen right. To get either rest pose, use
  armature.variant_joints(data, side). Left reflects X once and preserves
  anatomical names. Right starts visible. Switch both hide_viewport and
  hide_render in replay. Do not reflect traced targets again.
- Map the 15 joint centers into the XZ plane. armature.endpoints(joints)
  adds pelvis at the hip midpoint. armature.bones(joints) returns specs
  in parent-first order. Serialized key order has no meaning. Eight limb
  segments and five axial/shoulder bones deform. The root is a nondeforming
  identity control. Bones are parented but disconnected to admit independent
  heads. Both thighs can start at the same point. Sockets remain defined
  in library/rigs/human.json. Material IDs reserve future slots.
- Local Y follows the segment and local Z points along world +Y. Apply
  uniform size to the object and fit pose matrices in armature space.
  The importer owns pose evaluation. No meshes or replay changes ship here.

## Driving the armatures from a trace (Milestone 10b)

```sh
PAM_SCRIPT=scene1.json python pam_trace.py scene1.trace.json
blender --background --python trace2blender.py -- scene1.trace.json \
  scene1.blend --parity --armatures adam,eve
```

`--armatures` takes `auto` (every person with an asset folder of the same
name) or `name[=asset],...`. Without it nothing here is imported, so the
default and `--parity` builds are as before. `human/importer.py` builds
both variants for each person (objects named `<name>_facing_<side>`, in
a collection `<name>_armature`, with custom properties `pam_figure` and
`pam_facing`) and keys them on every Blender frame from the joints the
rigid figure is keyed from (`trace2blender.sample_character`):

- **Scale.** The armature object's uniform scale is s = sy x depth_scale
  from the trace's `"body_scales"` rows (1 for a person with none). A
  scale step changes the row on its first frame while the joints grow
  over the step, so across the step s is eased from the old value to the
  new one as the joints are (`importer.scale_curve`). A person whose sx
  and sy differ is reported (`"nonuniform"`): the armature keeps the
  height. A scale row that is not a positive number is an error. A
  trace recorded before 10b has no `"body_scales"` at all, so everyone in
  it gets scale 1; when the drawn limbs say otherwise (the median limb
  stretch at scale 1 is off by more than 15%) the build warns and the
  report's `"warning"` says so: regenerate the trace with `pam_trace.py`.
  `"scale_source"` says where s came from.
- **Bones.** `human/pose.py` gives each deforming bone a pose matrix in
  armature space: head on the traced joint / s, y axis along the bone
  stretched by lambda (traced length over s times rest length), z axis
  toward world +Y, x = y cross z. `Bone.convert_local_to_pose` turns it
  into the bone's own location, rotation and scale, parent first, so
  `inherit_scale = 'NONE'` is honored. Lambda outside 0.85 to 1.15 is
  reported per bone (count, worst value, frame); in this planar mapping
  that is a limb PAM draws foreshortened (plan 2.9 is the remedy).
- **Rejected frames.** Before anything reads a frame (facing, poses),
  its targets and scale are checked: a missing, non-finite or
  zero-length target, or a bad scale, rejects the frame, which then
  holds the nearest valid frame before it (after it, before the first
  valid one): its joints *and* its scale, so the figure keeps its last
  world pose even while its scale would have changed. The report lists
  the first rejections and their count. With no valid frame at all the
  build stops with an error; a bone's rotation is never left at zero.
- **Facing.** The variant shown is the one the figure faces, read from
  the joints: the order of the near and far shoulders along the body's
  forward axis (the spine turned a quarter turn clockwise). That order
  is exactly what tells the right variant from its x-negated left
  mirror. A front view (shoulders more than half of s apart) keeps the
  variant it had and is counted (`"front_frames"`); there is no front
  variant yet. A variant is shown only while the rigid figure is. By
  default the switch lands on the first Blender frame whose
  interpolated joints face the other way (frame 1006 for Eve in Pebble
  Trouble Scene 1, between trace frames 502 and 503); with `--parity`
  the facing is read only on frames that show a trace frame (1 + 2f) and
  held between them, so the switch lands on a traced frame. Hiding an
  armature does not hide a mesh parented to it: 10c must hide the mesh
  objects with their variant, and test it.

The build prints `armatures: {...}` with these numbers. Run
`tests/blender_armature_probe.py scene1.blend out.json` to read every
bone's world head, tail and z axis back out of the `.blend`.

## Lifting foreshortened limbs (Milestone 10d)

PAM draws a limb that points at the camera short: a seated front view's
thigh is drawn at half its length. The planar mapping above stretches
the bone to fit, and a mesh would squash with it. `--lift` (with
`--armatures`, never with `--parity`) moves such a bone's tail in depth
instead, so the bone keeps its length (plan 2.9):

```
python trace2blender.py scene1.trace.json scene1.blend --armatures adam,eve --lift
```

Every joint keeps its x and z, so it still projects onto its traced
position under a level orthographic camera: build with `--tilt 0` (or
`--look flat`) when the picture has to match PAM's exactly. The default
camera looks down 8 degrees in wide shots, and under it anything off
the plane y = 0 is drawn depth x sin(tilt) up or down the screen, a
lifted joint included: 21 pixels at 720p for an ankle 1.5 units deep.
The build prints that distance (`NOTE: --lift with the camera tilted
...`) and records it as `"screen_shift"`. Without `--lift` a build is
exactly as before.

- **Which bones.** Only the eight limb bones. A bone drawn at 0.85 or
  more of its length (times s) stays in the plane; one drawn at 0.70 or
  less is lifted to its full length; between the two it is lifted part
  of the way, so nothing jumps. `--lift-band A,B` changes the two
  numbers (`1,1` lifts every bone drawn short, in full). A bone drawn
  too long cannot be lifted and is still reported as stretched. The
  joints below a lifted joint inherit its depth.
- **Which way.** From a table by view and limb, read from the frame's
  own pose and the facing variant shown on it, never from an earlier
  frame. A front view lifts arms and legs toward the camera. A side
  view lifts the near limbs toward the camera and the far ones away;
  the near limbs are the right ones of a figure facing right. A
  character changes its own entries with a `"lift"` key in its JSON:

  ```json
  {"character": "adam", "build": "default",
   "lift": {"side": {"leg_far": "camera"},
            "front": {"arm": ["camera", "off"]}}}
  ```

  The views are `front` (limbs `arm`, `leg`) and `side` (`arm_near`,
  `arm_far`, `leg_near`, `leg_far`). A value is `"camera"`, `"away"` or
  `"off"`, or a pair for the limb's upper and lower bone.
- **Roll.** With `--lift` the two bones of a limb take their z axis
  along the limb's hinge (the normal of the plane the two bones span,
  on the +Y side). In the picture plane that is world +Y, as before.
  Out of it, the lower bone still turns about its own z axis only, by
  the bend between the two bones, so a corrective driven by that
  rotation (10c) sees a lifted knee as it sees a planar one. Two
  places have no hinge to give, and there the roll goes over smoothly
  to the planar rule (z toward +Y) so that it never jumps: a limb bent
  less than 35 degrees (nothing of the hinge below 10), and a hinge
  within about 15 degrees of the x, z plane, where the +Y side changes
  (a lifted arm whose drawn bend changes sign). Between those the bend
  is not on z alone. The roll is a function of the frame's joints, so
  a direct seek gives what playback gives. A bone pointing straight at
  the camera with no hinge to go by takes its z from world +Z and is
  counted (`"roll_fallback"`).
- **Checks.** The report gains `"lift"` for each person: the frames
  with a lifted bone, each lifted bone's frame count and deepest depth,
  the depth range the joints reach (the articulated envelope of plan
  2.7), and `"added"`: bones the lift pushes into the figure's own
  chest slab or into a chair, desk or table (boxes where this builder
  puts the prop, floor placement included, and as deep as it makes
  it). Each is printed as a warning naming the frame,
  bone and prop. The bone is not put back; change that limb's direction
  in the character's table.

## Eve's right arm and sleeve (Milestone 10c)

[Render comparison](eve/review.jpg) · [Implementation and test report](eve/REPORT.md)

This separate study builds just the arm on both 10a rigs. It calls 10b
directly. The normal rigid and `--armatures` commands still work as before.
Run from the PAM root. On macOS use the application executable below.
On Linux set BLENDER to the path returned by `command -v blender`.

```sh
export BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
out="$(mktemp -d)"
echo "$out"
python3 tests/test_eve_sleeve.py -v
for look in paint fabric; do
  "$BLENDER" -b --factory-startup --python-exit-code 1 \
    -P library/blender/eve/build_eve.py -- "$out" --look "$look" --render
  "$BLENDER" -b "$out/$look/eve.blend" --python-exit-code 1 \
    -P tests/blender_eve_probe.py
done
```

Add `--eevee` after `--render` for EEVEE. Otherwise the study uses
Cycles CPU. Omit `--render` for geometry and tests alone. Each look gets
its own blend, PNGs, v1 eve.manifest.json, build.json (inputs and Blender
version) and import.json (10b diagnostics). The saved-file probe writes
qa.json and PGM masks. Add `-- --stress-render` after the study probe
script name to save four additional [stress views](eve/stress.jpg).
The tests also accept an installed bpy module. Use separate output directories for different runs.

Frames 1–4 face right at 0°, 45°, 90°, 120°. Frames 5–8 face left at
the same bends. Frames 9–10 turn back, 11–12 hide both variants, and
13–14 show PAM's point_up30 pose at Eve's 0.799 scale. These are study
frames. The hand socket is preserved and the arm ends at the wrist.

### Film trace

With the film checkout beside PAM and PAM's Manim environment active,
run these commands after setting BLENDER and out above. The camera follows
the arm for inspection. This does not render the room or the rigid cast.

```sh
root="$PWD"
film="$root/../alg-graph-thry/games/pebble-trouble/animation/pam"
trace="$out/scene1.trace.json"
(cd "$film" && PAM_SCRIPT="$film/scene1.json" PYTHONPATH="$root:${PYTHONPATH:-}" \
  python3 "$root/pam_trace.py" "$trace")
for look in paint fabric; do
  "$BLENDER" -b --factory-startup --python-exit-code 1 \
    -P library/blender/eve/build_eve.py -- "$out/film" --trace "$trace" \
    --look "$look" --eevee --render --frames 119 120 122 124 125 126 128
  "$BLENDER" -b "$out/film/$look/eve.blend" --python-exit-code 1 \
    -P tests/blender_eve_probe.py -- "$trace"
done
```

The optional `--frames` list takes zero-based PAM frames. Without it the
builder picks the first visible trace frame. Hidden selections are skipped.
An entirely hidden clip still saves a rig. Out-of-range selections give a
CLI error. The trace option uses 10b with parity settings, including the trace scale
and held facing. In the example, PNG numbers are Blender frames for PAM 119, 120, 122,
124, 125, 126 and 128. Compare arm-0241.png (cue) with arm-0251.png
(scheduled end of reach). The trace probe compares projected bone
endpoints with Replay on displayed trace frames and checks visibility,
depth and skin/cloth intersections across the animation. Use
`--actor small` with tests/golden/gesture_point.trace.json for the
standalone regression case. The default actor is eve.

## Probing a skinned build (Milestone 10e)

`tests/blender_skin_probe.py` checks any saved file that holds the
importer's armatures with meshes parented to them: the two studies, a
`trace2blender.py` build, later the whole characters. It changes
nothing in the file.

```
python tests/blender_skin_probe.py FILE.blend [--trace TRACE.json] [--out DIR]
       [--frames 1,5,9 | --every N] [--strict] [--masks]
```

(with the `bpy` module; or `blender -b --python tests/blender_skin_probe.py -- FILE.blend ...`.)
It prints a summary and writes `skin_probe.json`. By default it only
reports and exits 0; `--strict` exits 1 when a check fails.

| Check | Fails when |
|---|---|
| `materials` | a mesh parented to an armature has no material, or one whose pass index is not in the plan's table (2.8) |
| `visibility` | two variants are shown; a mesh is hidden or shown apart from its armature; a figure is never shown; with `--trace`, a figure is hidden while the trace shows it, or shown while the trace hides it |
| `faces` | a shown figure whose head carries faces (collection instances named `....face.shape` under an object that follows `<figure>.head`, as `trace2blender.py` builds a face overlay) has none of them shown, or more than one, or one that viewports hide; a file with no face for a figure is not checked |
| `joints` (needs `--trace`) | a bone's head or tail is more than 0.002 from the replayed joint in the picture plane, on a traced frame |
| `held` (needs `--trace`) | a limb held on a prop is not where the builder's rule puts it (below) |
| `seeks` | a frame read again out of order gives other vertices |
| `mesh_edit` | a mesh's own data changed during the pass |
| `leaks` | from the camera, skin is seen before the garment that covers it (one weighted to a bone in common) and lies behind it |
| `layers`, `self` | skin and garment surfaces cross; a mesh crosses itself |
| `envelope` | a vertex reaches more than 0.25 s in depth beyond the bones it is weighted to (each limb has its own envelope, plan 2.7) |
| `obstacles` | a mesh crosses a chair, desk or table, or another figure's mesh |

A hand that a `joint_to_prop` constraint holds on a prop is moved by
the builder to the prop as Blender places it, so it is off the trace on
purpose. On the constraint's own frames (`f0` to `f1`), where the file
has the `contact.<id>` marker and Blender has the prop somewhere else
than the trace, the probe works the builder's rule out again (the hand
at the marker, or on its way during the blend in; the middle joint
where the two bones put it; a limb out of reach straight toward the
marker) and checks the limb against that. On every other frame, and
for every other constraint, the limb is checked against the trace.

Listed under `review`, for the director, and not failures: `area`, a
projected joint area more than 10% from the same asset straight (the
median over the probed frames where that joint is within 15 degrees of
straight; the asset at rest where there is none);
`area_vs_rigid`, the same after dividing by what the rigid figure's
limbs (capsules of radius 0.2 s on the same bones) cover in the same
pose, which takes out the part a bent limb hides of itself;
`short_of_contact`, a held limb that is straight and still short of
its prop. The
`joints` check wants a build made with `--hips 1` (or `--parity`):
by default the builder narrows a man's hips on purpose. For the film:

```
cd ../alg-graph-thry/games/pebble-trouble/animation/pam
PAM_SCRIPT="$PWD/scene1.json" PYTHONPATH=~/Projects/pam \
    python ~/Projects/pam/pam_trace.py /tmp/scene1.trace.json
cd ~/Projects/pam
python library/blender/adam/build_adam.py -- /tmp/film --trace /tmp/scene1.trace.json
python tests/blender_skin_probe.py /tmp/film/paint/planar/adam.blend \
    --trace /tmp/scene1.trace.json --masks
```

## Adam's seated hip, knee and trousers (Milestone 10d)

[Measured results, reproduction commands and open issues](adam/REPORT.md).
The separate `adam/build_adam.py` study uses the existing trace armatures,
with optional `--lift`, and a connected trouser shell with enclosed legs.
The spatial bake adds keys to meet a per-vertex tolerance, warns at the
96-key safety limit if the error remains too large, and requires a rebuild
after changing the trace. Both looks and both facing variants are supported
by the study. The default renderer and strict parity path are unchanged.
Review [finishes](adam/review.jpg), [stress poses](adam/stress.jpg) and
[Scene 1](adam/chair.jpg). Both production mappings passed strict checks.
The lifted golden walk still drives a shin through the chair on four frames.

## Full Adam and Eve for Review A (Milestone 10f)

[David's review stills and measurements](review-10f/REPORT.md)

Use separate Python environments for Manim CE 0.22.1 and bpy 4.5.18 LTS
(Python 3.11, NumPy 1.26). Set M and B to the respective interpreters.
Start in the PAM checkout with sibling alg-graph-thry at d5fd7a3 or its
Review D follow-up. Use the current probe, which checks the opening faces.
The full-figure builder brings Adam’s first profile in on Blender frame 1
and Eve’s on frame 13 as the opaque bodies enter. The approved film still
fades the complete figures in separately during compositing.

```sh
root="$PWD"
out="$root/../review-10f"
film="$root/../alg-graph-thry/games/pebble-trouble/animation/pam"
mkdir -p "$out"
trace="$out/scene1.trace.json"
(cd "$film" && PAM_SCRIPT="$film/scene1.json" PYTHONPATH="$root" \
    "$M" "$root/pam_trace.py" "$trace")
"$B" library/blender/build_figures.py "$trace" "$out" --frames 125
"$B" library/blender/review_figures.py "$out"
frames=1,12,13,24,25,45,63,241,249,251,257,283,299,341,342,343,344,345,457,458,459,460,461,462,687,703,810,838,851,886,945,1005,1006,1122,1123,1124,1148,1149,1401
probe="$root/tests/blender_skin_probe.py"
"$B" "$probe" "$out/paint.blend" --trace "$trace" --frames "$frames" --out "$out/probe" --strict
"$B" "$probe" "$out/fabric.blend" --trace "$trace" --frames 45,251,299,342,343,460,851,1006,1122,1123 --out "$out/fabric-probe" --strict
PAM_FIGURES_DIR="$out" "$B" -m pytest -q tests/test_full_figures.py
```

The builder takes zero-based PAM frames. The probe takes one-based Blender
frames. Omit its frame list for an exhaustive run. Skip worktree creation if
already present. The pre-98 probe can flag bare forearms in front of shirts.

This opt-in build expects both named actors, C2 outfits and PAM wrist,
shoe and face objects. It saves a rigid control, two rest manifests, the
lower-body bake and residuals, and paint and fabric files. Each wardrobe.json
body row gives rest height, half-width and half-depth in unscaled units.
Negative cuff stations run along the upper arm. Review the depth keys in
human/staging.py after any timing change and rebuild from the new trace.

### Review D head turn (10g)

[Milestone 10 acceptance report](review-10g/REPORT.md)

The full-figure builder bakes Eve’s approved head turn when
`eve_walks_round` ends at the `eve_arrives` left turn. It begins 0.2 seconds
before arrival and lasts 0.8 seconds (Blender frames 995–1019 inclusive at
30 fps). The original rigs, sleeve exchange, speech track and step timing
continue on their own clocks. No playback handler is required.

This treatment is specific to Eve’s current profile artwork and the level
review camera. It uses rotated solids and two stylized eye drawings. Each
sample has a collection instance following the existing head anchor.
For the separate speech composite, use the visible instance’s first decal
mesh, material index 5, transformed by both the instance and mesh matrices.
The opposite decal’s duplicate mouth is hidden inside the head.
The ordinary importer and Manim retain their original profile switch.

[View the saved Blender turn](review-10g/eve-turn.webp) at 30 fps with
frames 992–1025, including both handoffs and short endpoint holds. This crop precedes the speech composite.

## Milestone 11b.1

[Shared quadruped rig, build instructions and importer contract](quadruped/README.md)

## Milestone 11c

[Shepard · Review A, two muzzle lengths, film stills and build instructions](shepard/REPORT.md)

[The donkey · Review C, stills, checks and build instructions](donkey/REPORT.md)

[Balaam on the donkey · Review D, the rider, saddle and props](donkey/RIDE.md)

The separate `library.blender.shepard.review` command dresses a saved
11b.2 scene or builds a neutral studio figure. Keep the original import
for the mechanical control.

## Milestone 11h

[Both films rebuilt from a clean copy: commands, results and known limitations](review-11h/REPORT.md)

## One turning body (Milestone 12c)

`human/turning.py` (no Blender needed) and `human/plain.py` pose a person as one
body as wide as PAM's front view, which turns about its spine, in place of the
two flat profile versions above. `turning.yaw_track` reads how far the body is
turned from the traced shoulders, `turning.solid` gives the joints their depth,
and `turning.frames_of`, `hands_of` and `feet_of` the axes of the bones. Adam and
Eve do not use it, and no build option does yet. The study, its numbers and how
to rebuild it: [review-12c/REPORT.md](review-12c/REPORT.md).

## Heads (Milestone 12d)

`human/heads.py` builds the head of a person from `people/<name>.json`: only the
keys that differ from its `DEFAULT`, `HAIR`, `BEARD` and `BROW` tables need to be
there, and an unknown key is an error. `human/faces.py` hangs it on the turning
body and keys its mouth, eyes and blinks. See
[review-12d/REPORT.md](review-12d/REPORT.md).

## Finished people (Milestone 12e)

`trace2blender.py ... --people auto` shows everybody who has a `"body"` in
`people/<name>.json` as a finished person: `human/bodies.py` makes the body and
its clothes, `human/heads.py` the head, and `human/people.py` puts them on the
turning skeleton, moves props to their hands and keeps people from walking
through each other. See [review-12e/REPORT.md](review-12e/REPORT.md).

## The Balaam cast (Milestone 12f)

`--people auto` now dresses everybody in *The Donkey and Balaam*, and Nahor and
Milcah. A person's file may say `"cast"` (the names it is for, such as both guards,
or a stand-in in another size) and `"behind"` (stand-ins seen from behind).
`human/wear.py` makes what is worn besides a tunic: Balak's crown and cape, the
guards' caps, Kemuel's napkin and his split seam. A person's girth comes from the
film. See [review-12f/REPORT.md](review-12f/REPORT.md).

## Riders astride (Milestone 12g)

With `--people` and `--quadrupeds` a rider sits astride: `human/astride.py` puts a
leg on either side of the animal and shapes thighs and tunic against her surface (the
shape key "astride" of his body). See [review-12g/REPORT.md](review-12g/REPORT.md).
