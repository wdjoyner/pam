# Milestone 10 · Scene 1 acceptance

David Joyner approved Review D after the [eyebrow revision](https://github.com/wdjoyner/pam/pull/101). That completes the four artistic reviews for *Pebble Trouble* Scene 1. This report covers the opt-in full-figure build and records the remaining technical exceptions.

| Review | Director’s decision |
| --- | --- |
| A · Look | Matte paint for both characters. Fine fabric remains available. |
| B · Dialogue and mouse | Keep the mouse stationary. Adam presses his hand down for the drag and click. |
| C · Desk crossing | Keep Eve’s seven planted steps, existing arrival time and opposing arm swing. |
| D · Full scene | Keep Adam’s subtle shrug. Give Eve 0.8 seconds to turn her head. Ease the brow into the left profile. |

The reviewed edit runs 46.733 seconds. The screen push starts on PAM 665 and fills the frame at 695, followed by the six-frame hold. All 61 decoded samples from Blender 1331 through 1391 were distinct. The review composite used the dialogue, opening fades, mouth overlays, screen artwork and a final framing adjustment separately from the figure bake. The full-figure builder alone does not reproduce that edited movie.

## What was checked

- [PAM 187ea61](https://github.com/wdjoyner/pam/commit/187ea614b7f46c71ffc31f7199a74e4657721ce4) and [film d5fd7a3](https://github.com/wdjoyner/alg-graph-thry/commit/d5fd7a3bf1c0ebf7310cfeea4a5e4b9db2076bd9), Blender 4.5.18 LTS via bpy, Manim 0.22.1.
- Recorded from `games/pebble-trouble/animation/pam/scene1.json` with its sidecar. The new trace matched the approved recording byte for byte. SHA-256 `21fa5be5bb799147bef501f4e832487a021bf8d7b17bd825826955a533c5bea9`.
- Rebuilt rigid control, matte and fabric files. Frame numbers below are one-based Blender frames unless marked PAM. PAM frame *f* corresponds to Blender frame *1 + 2f*.
- [Review D turn](eve-turn.webp) includes both profile handoffs. On the revised paint and fabric builds, the maximum nearest-point discrepancy between eyebrow outlines at 1019 and 1020 was 0.00020 scene units, down from 0.04213. The saved-file test checks eye alignment and the full brow outline.

## Scene 1 results

The strict matte probe passed **1,402 of 1,402 Blender frames**. It checked pose against independent replay on all 701 visible Adam samples and 695 visible Eve samples at 15 fps. Maximum joint error was **0.000526** against a 0.002 limit. Held hands use the builder’s contact rule. The probe also checked 25 direct seeks. All 11 failure lists were empty, including camera-visible skin leaks, self-intersections and crossed garment layers. No leak masks were emitted because there were no camera leak failures.

All seven saved-file tests passed. Additional checks passed for the paint gait and fabric head turn. Fabric shares the geometry and was not separately swept for all 1,402 frames.

| Check | Measurement and interpretation |
| --- | --- |
| Seated hold, PAM 125 | Seat height 0.580 above the floor, trouser clearance 0.00153. Adam’s soles touch the floor here and at PAM 228. |
| Hand and mouse | Adam’s wrist rests 0.110 above mouse center and descends 0.063 during the press. The approved level camera hides the 0.600 wrist and 0.789 palm offsets in depth. Recheck contact if the camera tilts. |
| Desk crossing | 52 intersecting frames in the rigid control and zero in the skinned build over Blender 761–1040. |
| Walking | Seven alternating support phases with fixed foot plants. Shoe orientation stays level. The shoe shading can change briefly at the walk boundaries. |
| Garments | The full motion sweep found no sleeve self-intersections or crossed layers. Worst palm attachment discrepancy was 0.000526. |

### Visual flags retained for review

The 10% projected joint-area threshold flagged 1,390 frames, and the separate comparison to the rigid reference flagged 1,369 frames. These counts refer to frames with at least one flagged joint. The largest change was Eve’s right elbow at 1123 (−89.52%), where the arm points toward the camera. The largest relative difference against rigid was at 343 (−86.49%). The geometric tests passed even at those poses. At 453 (PAM 226), Adam’s wrist falls short of the requested contact by 0.0359 for one frame. The approved timing and staging are unchanged.

![Review D frames 343 and 453 above, 460 and 1123 below](review-frames.jpg)

Top row shows Blender 343 and 453. Bottom row shows 460 and 1123. These stills come from the approved composite. The technical checks used the fresh build.

![Largest projected area changes for Adam and Eve](masks.png)

Each disk shows the largest absolute area change for one joint. White rays hit the figure and gray rays missed it. Eve’s right elbow appears almost edge-on. These masks were sampled from the revised Review D file. Each area was checked against the fresh probe.

| Actor and Blender frame | Left elbow | Right elbow | Left hip | Right hip | Left knee | Right knee |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Adam (top) | 32 | 460 | 457 | 457 | 43 | 41 |
| Eve (bottom) | 701 | 1123 | 835 | 835 | 900 | 983 |

## Manim before and after

All **6,049 decoded lossless frames matched** across the six Abraham and Isaac scenes. The comparison used [07dd06d](https://github.com/wdjoyner/pam/commit/07dd06d31735c8bfab748fc85d63132504707fd5), the parent of the 10a merge, and 187ea61. The project scripts and the mouth tests are unchanged. Of the golden files, 42 stored traces gained only the 10b body-scale field and the baseline manifest changed. No goldens or tests were edited for this closeout.

| Scene | Lossless frames compared | Different RGBA frames | Different frames in separate default MP4 runs |
| --- | ---: | ---: | ---: |
| 1 | 429 | 0 | 6 |
| 2 | 1,710 | 0 | 6 |
| 3 | 913 | 0 | 0 |
| 4 | 853 | 0 | 3 |
| 5 | 569 | 0 | 8 |
| 6 | 1,575 | 0 | 8 |

The default MP4 comparison was not pixel-exact. A repeat of Scene 1 at the same revision also differed by six decoded frames, by at most four levels per RGB channel. An old/new pair matched exactly on repetition. Use lossless image sequences as the fixed-settings comparison. Do not infer identical MP4 output.

To repeat, use separate clean directories, the same Manim environment, and a fresh media directory per run. Set `PAM_SCRIPT` to the absolute path of each `projects/abe-isaac/sceneN.json` in order and run from that revision’s root.

```sh
PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 manim -ql -r 320,180 --fps 15 \
  --seed 1 --media_dir "$dest" --disable_caching --progress_bar none \
  --format=png-sequence -o shot pam_player.py PAMPlayer
```

[Machine-readable results](checks.json) include a digest for each scene. In sorted file order, take the lowercase SHA-256 hex digest of each decoded RGBA pixel buffer, append one LF per frame and SHA-256 the concatenated lines. The separate MP4 difference indices are zero-based.

## Regression results

**2,013 passed, 11 failed, one expected failure, zero skipped** across 2,025 distinct cases. This replaces the affected results with their reruns and includes the seven saved-file tests. Both Scene 1 endpoint tests passed after setting `PAM_FILM_REPO` to the film checkout.

The wider suite remains red. The following failures concern older scenes and library data. No new failure was identified in the Milestone 10 work.

| Cases | Finding | Evidence |
| ---: | --- | --- |
| 5 | Shepard in Abraham and Isaac | [Issue #92](https://github.com/wdjoyner/pam/issues/92) covers the locomotion check, default Blender parity and replay joint movement in scenes 3 and 6. |
| 2 | Balak and Balaam angel visibility | The same parity checks failed on 07dd06d at scene 1 frame 676 and scene 6 frame 445, both on the angel’s shown state. |
| 2 | Catalog freshness and coverage | Both failed on 07dd06d as well, including the missing sheepdog entry. |
| 2 | Climbing leg lengths | Both front climbing poses failed the base bone check on 07dd06d as well. |

The initial 2,018-case run reported 16 failures and three skips. The temporary bpy launcher dropped the argument separator for the Adam seat tests. After correcting it, the nine seat cases gave eight passes and the known expected failure for the lifted pose crossing the chair. The schema check passed with jsonschema installed.

## Repeat the figure checks

Use the [full-figure instructions](../README.md) through the build step with the revisions above. Use a fresh output directory. Run the merged probe from the PAM root with the same bpy Python, trace and output paths. Omitting the frame selector includes the in-between frames.

```sh
"$B" tests/blender_skin_probe.py "$out/paint.blend" --trace "$trace" \
  --out "$out/probe" --strict --masks
PAM_FIGURES_DIR="$out" "$B" -m pytest -q tests/test_full_figures.py
```

## Independent review and decision

David approved Reviews A–D and Claude accepted the report. Milestone 10 closes with the figure work complete. Claude independently reproduced the full probe results, seven saved-file passes, wrist gap and all 11 older failures. He verified the lossless comparison for Scene 1 only and did not repeat the entire suite or inspect the final composite.

Most area flags reflect the reference poses. Adam stays seated throughout, and the probe compares Eve’s standing knees with her mid-arrival pose at frame 1005. Eve’s right elbow is genuinely foreshortened at 343 and 1123. Those poses and the brief wrist gap were visible in the approved cut.

**Correction (Claude, December 22, after the merge).** The sentence "Adam stays seated throughout" was Claude's and is wrong. Adam stands for his first 24 Blender frames, so the probe did have his legs straight to compare with. His flags are a real measurement: seated, the mask about each hip and knee is 27% to 33% smaller than the same asset standing, on 1,376 frames, and smaller against the rigid figure as well. This is the seated area loss recorded at 10d and 10f, in the seat David approved. The statement about Eve stands. With the reference changed to the median of the straight frames (below), her standing knees are no longer flagged and her flagged frames fall from about 1,265 to 310: the walk, the turn where her legs are in line, and the foreshortened right elbow. The scene's `area` count moves only from 1,390 to 1,376, because Adam's seat accounts for nearly all of it.

## Film work identified at closeout

Neither repository contains the complete compositing steps needed to reproduce the approved movie. Claude found that the raw render shows a black, faceless head for each character’s first 12 frames (0.4 seconds). Adam is affected on Blender frames 1–12 and Eve on 13–24. The approved opening fades hide both intervals. The strict probe checks figure visibility but can miss an absent face.

Before relying on a fresh film build, commit the composite steps and asset references, rebuild from clean checkouts and compare the opening and final screen push with the approved cut. Extend the probe to check face visibility and use representative reference poses for area comparisons.

**Probe update (Claude, December 22).** `tests/blender_skin_probe.py` now has a `faces` check: a shown figure whose head carries faces must have exactly one shown. On this build it fails on Blender frames 1 to 24, the bare heads above, and passes on 25 to 1,402; every other check passes on all 1,402 frames as before. Until the opening is addressed, a `--strict` run that includes any of frames 1 to 24 exits 1. The straight reference for the area flags is now the median over the frames where the joint is within 15 degrees of straight.

### Opening repair after #105

The opt-in figure builder now keys the initial profile at the first visible
body frame for each actor. The raw matte renders show Adam’s face at 1 and
Eve’s at 13. The strict probe passed all 1,402 frames with the face check
enabled. The maximum joint error remained 0.000526. The area flags and
one-frame wrist discrepancy are unchanged from the updated probe.

The [film-side Review D build](https://github.com/wdjoyner/alg-graph-thry/tree/38e4ff059304ac133b56448b0ef48fc012e5d6a3/games/pebble-trouble/animation/pam/review_d)
packages the dialogue, artwork, drawing holds and composite. Its fades are
an editing choice. The faces also appear when opening the Blender file directly.
