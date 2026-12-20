# Milestone 10d · Adam's seated prototype

PR #95, revised from 0f2842e on the merged #94 importer (fb45b8f).
Revised following Claude's independent review. David Joyner accepted the
prototype appearance provisionally. The per-clip bake fits trace rebuilds,
and chair-aware corrections preserve the blocking. Revisit the choice
between baked and driven keys before building both complete figures.
The default importer, traced joints, chair, choreography and parity build
are unchanged. This study covers trousers and the two enclosed legs.
The shirt, torso, feet and shoes belong to the full figure.

[Standing, seated and finish comparisons](review.jpg) ·
[Bend and stretch tests](stress.jpg) · [Scene 1 chair](chair.jpg)

## Findings for David

The charcoal paint (#3b3b4a) reads cleanly at film scale. Fine fabric adds
a soft rim and texture visible in the closeups. I would start with paint
for wide shots and compare fabric in motion before committing to it.
The waist has a visible notch in three-quarter view. The deepest bend
narrows the waistband substantially. Please judge that silhouette and
the pinching behind the knees before extending the body. The camera
follows the mesh for diagnosis. The production sheet isolates the actual
chair and lower body and hides the room and floor.

The level-view mask measures coverage inside a disk of radius 0.32 times
scale. Changes over 10% remain artistic flags. The following percentages
compare the right knee with standing in the knee-only sweep.

| Bend | 45° | 52.5° | 90° | 120° | 135° | 150° | 165° |
|---|---:|---:|---:|---:|---:|---:|---:|
| Adam | −3.0 | −3.8 | −14.6 | −19.6 | −24.0 | −28.5 | −33.8 |

With hip and knee moving together the hip changes by −14.8% at 90°
and −56.5% at 165°. Overlap in projection and actual thinning both
contribute. The straight reference is the first visible frame per facing.
The planar study flags 22/34 poses and the lifted study 24/34.

## Cross-section check

The probe sums the vector areas of the polygonal rings in 3D and
divides by the rest ellipse polygon area at the same scale. The revised
outside bulge and use of spare depth between legs keep 100%, 89% and
76% of knee area at 90°, 120° and 165° in the knee-only sweep
(previously 100%, 80%, 57%). In the combined 165° fold the
narrowest thigh section still falls to 42% (previously 33%). Spreading
the approach compression across both legs leaves at least 67% of
the measured knee and thigh areas on the lifted golden trace.
These are area ratios, not measures of full limb volume.

## Changes and numerical results

The original seat settings broke skeleton loading. The loader now
excludes mesh settings from the v1 manifest, as it does for Eve.
After that fix the original polar target had skin crossings on 34/34
planar frames, including 13 overlapping face pairs at rest. The worst
regularized target miss reached 0.08785 units. Adding keys would have
reproduced those errors more accurately.

The revised target sweeps 24-sided rings around spatial tangent arcs
through the hip and knee. The inside radii shrink independently at each
fold. Reducing both radii symmetrically had emptied the entire knee mask
at 165°. The mesh retains one manifold pair of trousers with a shared
waist and bridge. Each smaller inner leg closes just inside the garment,
avoiding a second bridge through the crotch. The mesh uses the existing
bones, normalized linear weights and a pseudoinverse of each actual
blended matrix. Contact compression acts on both layers before solving
back into bind space. The bake still uses the greedy orthogonal basis,
signed linear key curves and a tolerance of .00025 per vertex. It warns
if the 96-key safety limit prevents convergence. Rebuild after changing poses or timing.

| Run | Visible frames | Max bind error | Max posed error | Saved bytes |
|---|---:|---:|---:|---:|
| Planar study | 34 | <.000001 | <.000001 | 2,731,441 |
| Lifted study | 34 | <.000001 | <.000001 | 2,731,441 |
| Golden small, planar | 242 | .000246 | .000259 | 10,380,993 |
| Golden large, planar | 230 | .000243 | .000243 | 10,046,116 |
| Golden large, lifted | 230 | .000127 | .000118 | 11,484,294 |
| Scene 1, either | 1,402 | .000199 | .000193 | 45,267,801 |

Errors are maximum per-vertex distances in unscaled armature units
against the full sampled corrections before Blender serialization.
Posed error applies the frame's blended linear transform to the residual.
All measured clips meet the stopping goal. The studies use 17 keys per
layer. Scene 1 uses 26 inner and 28 trouser keys on the visible variant.
The lifted golden case uses up to 81 inner and 78 trouser keys, reducing
worst bind error from .033596 to .000127. Only the spatial key count
is bounded. Temporal coefficients still grow with the clip.

Eve's paint study rebuilt here at 43,389,037 bytes, with 268 corrective
keys per mesh. Adam's standalone study is 93.7% smaller. The Scene 1
rigid control alone takes 38,498,751 bytes. Eve's saved-file probe passed
64 stress poses and measured elbow changes of −0.8% at 90° and −4.65%
at 120°. Eve preserves more projected area in that test. Different joints,
masks and clip lengths preclude attributing that difference to rank alone.

Both 34-frame studies passed strict saved-file QA, including reverse
seeks on every frame, 52.5° intermediates, 0.50×/1.40× and 0.60×/1.20×
thigh/shin pairs, both facings, and folds to 165°. Maximum projected
endpoint error was 1.39e−6. Peak per-leg depth beyond the leg's joint
interval divided by scale was .198 planar and .204 lifted. The lifted
extreme slightly exceeds the nominal .20 limb radius. The existing .24
diagnostic threshold remains in place. The probe checks nonadjacent face
overlaps on each shell, interlayer crossings, projected leaks, normals,
areas and chair surfaces. It cannot rule out all contained volumes,
adjacent-face folds, subframe errors or unseen poses.

## Golden trace exception

The small planar case passes strict QA. At scale .48 the garment can
fall short of the seat in depth. A missing footprint sample is not
evidence of support. The large lifted case fails strict QA at Blender
frames 161–163 and 256. The left shin segment itself pierces the large
seat at each of these frames. Both layers cross the chair. The test
checks self-intersections, leakage and joint error. Pytest reports
an expected failure only after validating the collision
frames and confirming that a bone intersects each affected chair part.
The strict probe continues to fail. A separate large planar case requires
an actual seat sample with clearance below .01 at frame 241. The measured
gap was .00620. All three golden runs had zero skin/cloth intersections
and projected leaks.

Before the compression revision I tested the side-view far-leg choices in isolation.
Toward camera removed chair hits but introduced 12 self-crossing frames,
nine with skin intersections. Disabling far-leg lift left chair hits on
160–161. Neither override ships. A collision-free solution for this walk
requires a decision on the untraced depth path. The prototype does not
redirect bones to hide the collision.

## Pebble Trouble · Scene 1

I recorded scene1.json in alg-graph-thry 010fa59 with Manim CE 0.22.1
and PAM 0f2842e. Trace v5 has 685 plays, 324 pieces and 46.7 seconds.
Audio files were absent and the recorder skipped their cues. The trace
SHA-256 is 536aedd8d8f309ea5f7d475331f4c8ff96db1cab0b42a33c76ffe9b901bc8b62.
The sit runs from source frame 12 to 22 (Blender 25–45). At Blender
241, scale .85, right/left hip bends are 81.36°/81.29° and knees
79.67°/84.79°. Only the left arm lifts in this production clip. The
importer reports 13 additional obstacle warnings for that arm, outside
this lower-body study. Both leg mappings give the same results.

Both strict runs passed all 1,402 visible frames and 21 reverse seeks.
No nonadjacent self-crossings, interlayer hits, projected leaks or
chair hits were detected. Maximum XZ error was 1.19e−6 against the
importer and 7.66e−5 or less against independent Replay on source
frames. Per-leg depth excess reached .19855 or less. The 10% area
review still flags 1,376 frames, including −27.0% hip and −27.9% knee
on the right at frame 241.

The actual chair seat spans x = [−3.30, −2.60], y = [.10, .60],
with top z = −2.14. On approach the leading surface starts the tuck before the hip arrives.
A leg already behind the chair stays on its side. This cleared two
additional crossings at 160–161 in the large planar walk.
Under load the two layers compress together over the footprint.
These corrections assume an upright, axis-aligned chair. Signed gap
is the lowest vertex above that footprint within .45 times scale
of the hip midpoint, minus seat-top height. The rigid comparison
uses the chest and hip/knee/ankle meshes in the saved control.

| Blender frame | Rigid gap | Trouser gap |
|---|---:|---:|
| 45, end of sit | −.17920 | +.001530 |
| 241, seated hold | −.17920 | +.001529 |
| 457, rebound | −.21319 | +.001530 |

The positive clearance approximates support. It is not a physical
contact simulation. Adam's traced ankles reach z = −3.127 during the
hold, below the room floor at −2.60. I left the coordinates intact.
Review footwear and staging separately before a full-body render.

## Reproduction

Linux x86-64, CPython 3.11.18, bpy 4.5.18 LTS, NumPy 1.26.4,
Pillow 13 and Cycles CPU. The separate Manim environment uses
NumPy 2.4.6. The five requested modules yielded 37 passes and one expected
failure for the lifted golden walk. The executable-only armature test used a local bpy script launcher.
The system CLI is Blender 4.3.2. The 4.5 standalone download returned
HTTP 403. No Apple Silicon or EEVEE measurements are claimed.

From the PAM root, set B to the bpy Python and M to the Manim Python.
For the sheets install Pillow and DejaVu Sans. Each run writes its
own manifests, build and QA records outside the repository.

```bash
set -e
root="$PWD"
out=$(mktemp -d)
film="$root/../alg-graph-thry/games/pebble-trouble/animation/pam"
trace="$out/scene1.trace.json"
(cd "$film" && PAM_SCRIPT="$film/scene1.json" PYTHONPATH="$root" \
  "$M" "$root/pam_trace.py" "$trace")
build=library/blender/adam/build_adam.py
probe=tests/blender_adam_probe.py
for mode in planar lift; do
  extra=()
  if [ "$mode" = lift ]; then extra=(--lift); fi
  "$B" "$build" -- "$out/study" "${extra[@]}"
  "$B" "$probe" -- "$out/study/paint/$mode/adam.blend" --strict
  "$B" "$build" -- "$out/film" --trace "$trace" "${extra[@]}"
  "$B" "$probe" -- "$out/film/paint/$mode/adam.blend" --trace "$trace" --strict
done
"$B" "$build" -- "$out/study" --look fabric --lift
"$B" "$probe" -- "$out/study/fabric/lift/adam.blend" --strict
"$B" library/blender/adam/review.py -- "$out/study" "$out/film" "$out/sheets"
"$B" -m pytest -q tests/test_{adam_seat,human_armature,human_lift,eve_sleeve,eve_turn}.py
# Reproduce the outstanding strict failure separately.
"$B" "$build" -- "$out/golden" --trace tests/golden/action_sit_on.trace.json --actor large --lift
"$B" "$probe" -- "$out/golden/paint/lift/adam.blend" --strict
```
