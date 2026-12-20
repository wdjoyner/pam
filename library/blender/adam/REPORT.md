# Milestone 10d · Adam's seat prototype (draft for independent review)

Implementation by ChatGPT; Claude owns the importer and independent
referee report; Neon contributed design review; David Joyner directs and
edits. Base: fb45b8f (merged PR #94). **Not ready to merge.**

## Production evidence

Pebble Trouble's animation/pam/scene1.json calls
`{"action":"sit_on","who":"adam","prop":"chair","walk":false}`.
PAM's macros.py selects the chair-facing `sit_side` or `sit_side_left`
pose, not `sitting_down`; it aligns the hip midpoint with the seat socket
plus 0.06 times actor scale. The milestone design gives the side thigh
length as 1.201 (rest length), compared with 0.602 in sitting_down.
The film sidecar specifies scale 0.85, default build, charcoal trousers
#3b3b4a, purple shirt #6a4c93 and skin #c98f62. The chair is at (-2.95,-2.6)
with attrs.scale=2. No trace was recorded here; these are source-level
findings, not measurements of the final frame or the rendered chair.
The far-leg lift override is deliberately **not** enabled. Test the
default mapping before changing directions.

## Implementation and provisional appearance

- A single closed trouser surface with two ring lofts joined at a
  crotch bridge and a shared waistband; a separately closed inner body.
  The legs have 24 vertices per ring, tapered cuffs ending at the ankle
  sockets and subtle depth separation in the rest mesh. No new bones.
- Use the existing MAT_TROUSERS, MAT_SKIN and MAT_TORSO palette/pass
  assignments (torso color reserved for later; no torso or shoes built).
  Both paint and fabric use human/materials.py. Fabric is the same
  procedural noise, bump and sheen as Eve.
- Smooth normalized pelvis, thigh and shin weights; ordinary linear
  blend skinning with Preserve Volume disabled. The upper hip rings
  compress in armature Z as the spatial hip angle increases.
- The spatial corrective kernel replaces each blended radial deformation
  by its closest proper rotation, keeping the weighted center and
  approximately retaining cross-section radii despite axial stretch.
  It solves back into bind coordinates with a regularized pseudoinverse
  and displacement cap. This is not an exact volume-preserving
  deformation, a tangent fillet, a cloth simulation, or a guarantee of
  collision-free deep folds. Both shells use the same rule. No chair,
  bone, target, pose or camera projection in the importer is changed.
- For each visible frame, evaluate the actual bone matrices (including
  roll, lift and stretch), compute the corrections, then approximate
  those bind offsets by a deterministic greedy orthonormal basis. At
  most 16 corrective keys per mesh (plus Basis), with signed, linearly
  keyed coefficients. The build records both the maximum bind-space
  compression residual and posed-space regularization miss. This avoids
  the 268-key Cartesian grid of Eve, but the bake is specific to each
  clip and has no live arbitrary-pose drivers. Rebake after editing
  choreography or poses. At exact 180 degrees the inverse is singular.
- Existing rigid/default/parity paths are untouched. Trace studies save
  a rigid-control.blend and use its actual chair meshes unchanged. They
  isolate the seat and props for diagnostic renders, not a replacement
  full-body production scene.

Artistic choices requiring David's review: rather close-fitting,
straight-legged trousers, an unadorned waistband, subdued dark fabric,
depth offsets of 0.095 units per leg, and 36% maximum upper hip
compression. The actual compression of a vertex is weighted by its
hip blend and angle. The silhouette, seat fit, crossover at the crotch,
and material shimmer need visual review; the model does not include
shirt hem, feet, or torso.

## Validation evidence

The execution environment had neither a Blender executable nor bpy.
A pip attempt could not resolve the package index. Git network access
was also unavailable in the local runtime; the source was fetched and
committed through GitHub. Manim is not available here. No .blend, PNG,
Blender geometry result, regression pass, or file-size improvement is
claimed. Four local numerical checks of the byte-identical
spatial_correctives.py (blob 1da5ae6c424c18aa7fa6384ae0bf07a0827f319d)
passed: identity, a 65-degree off-axis rotation plus 1.4x stretch
(residual 5.21e-18), singularity cap/weight validation, and rank-three
reconstruction (residual 9.96e-16). These are numerical kernel checks,
not Blender integration tests.

The automated integration tests exercise the planar and lifted
synthetic studies (both facing variants; 0, 45, 52.5, 90, 120, 135, 150,
165 degrees and combined hip/knee motion; 0.50x thighs and 1.40x shins),
and the actual action_sit_on golden trace with small/planar and
large/lift. Both actors are deliberately mapped to the Adam default
asset; their traced scales and targets are retained. The probe uses
evaluated mesh geometry, BVH overlaps, orthographic ray masks,
joint-centered area, endpoint error, minimum face area and normals,
depth extent, chair triangle overlap and signed hip gap. It checks
weights, pass indices, visibility and reverse seeking. The 10% area
flag is a director-review flag. Contact gap is a diagnostic, not an
automatic determination of seated support. The coarse depth check uses
a joint range plus 0.24 times scale; it is not a proof of the full
per-limb rigid envelope. Chair checks include mesh surface crossings,
not all possible enclosed-volume intersections. Geometry flags are
reported rather than suppressed or called passes; --strict fails on
them. The first visible frame of each facing serves as area reference,
which may not be standing on arbitrary traces.

## Reproduce on macOS (from PAM root)

```sh
export BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
out=$(mktemp -d)
echo "$out"
python3 tests/test_adam_seat.py -v
for look in paint fabric; do
  for mode in planar lift; do
    extra=""
    [ "$mode" = lift ] && extra="--lift"
    "$BLENDER" -b --factory-startup --python-exit-code 1 \
      -P library/blender/adam/build_adam.py -- "$out/study" \
      --look "$look" $extra --eevee --render
    "$BLENDER" -b --python-exit-code 1 -P tests/blender_adam_probe.py -- \
      "$out/study/$look/$mode/adam.blend"
  done
done
for mode in planar lift; do
  extra=""
  [ "$mode" = lift ] && extra="--lift"
  "$BLENDER" -b --factory-startup --python-exit-code 1 \
    -P library/blender/adam/build_adam.py -- "$out/golden" \
    --trace tests/golden/action_sit_on.trace.json --actor large $extra
  "$BLENDER" -b --python-exit-code 1 -P tests/blender_adam_probe.py -- \
    "$out/golden/paint/$mode/adam.blend"
done
python3 tests/test_human_armature.py -v
python3 tests/test_human_lift.py -v
python3 tests/test_eve_sleeve.py -v
python3 tests/test_eve_turn.py -v
```

Remove --eevee for Cycles. Study frames 1–17 face right; 18–34 face
left. Frames 16, 17, 33, 34 are the shortened/stretched cases. Every
render request produces level side and three-quarter PNGs. Frame
numbers for --frames are **one-based Blender frames**. Each output
contains the v1 manifest, import.json, build.json, projection.json and
adam.blend; the probe writes qa.json. Inspect bind_residual and
regularization_miss before treating the reduced key count as successful.

With the film checkout next to PAM and its existing Manim environment
active, record and build Scene 1. The full trace must be recorded from
the production script rather than substituting a synthetic pose:

```sh
root="$PWD"
film="$root/../alg-graph-thry/games/pebble-trouble/animation/pam"
trace="$out/scene1.trace.json"
(cd "$film" && PAM_SCRIPT="$film/scene1.json" PYTHONPATH="$root:${PYTHONPATH:-}" \
  python3 "$root/pam_trace.py" "$trace")
for mode in planar lift; do
  extra=""
  [ "$mode" = lift ] && extra="--lift"
  "$BLENDER" -b --factory-startup --python-exit-code 1 \
    -P library/blender/adam/build_adam.py -- "$out/film" \
    --trace "$trace" $extra --eevee --render --frames 241 251 257
  "$BLENDER" -b --python-exit-code 1 -P tests/blender_adam_probe.py -- \
    "$out/film/paint/$mode/adam.blend"
done
```

Frame 241 is the previously documented Eve pointing cue, not an
assertion about Adam's sitting transition. Also select the actual
sit-on transition and seated hold after inspecting the trace or
build.json. The level camera is enforced for the side diagnostic; the
three-quarter view is not used for projection measurements.

## Blocking items for Claude

Run the saved-file tests with Blender 4.5 LTS; inspect the actual
geometry and renders at 90, 120, 150 and 165 degrees and the
intermediate angles. Check for self-intersection at the crotch,
trouser/skin leakage, sitting contact, floating, actual per-limb depth
envelope and the signed hip gap relative to the rigid control. Confirm
the mapping of side/far legs before enabling any override. Check
keyframe interpolation on direct seeks, residuals and saved-file size.
If the compact polar basis produces unacceptable sharp bends,
replace its target surface with a spatial tangent fillet or constrained
contact target rather than increasing rank blindly. Verify the
production trace and both finishes before merge.
