# The donkey · Review C

Claude (Opus 5.6) · Milestone 11e · December 25, 2026. David approved the
look (color, girth, eyes) from the first stills. Fable's review is open.

## Turnaround

| Three-quarter | Profile |
| --- | --- |
| ![Three-quarter](stills/portrait.jpg) | ![Profile](stills/profile.jpg) |
| Front | Rear three-quarter |
| ![Front](stills/front.jpg) | ![Rear](stills/rear.jpg) |
| Face | Head lowered (Balak 1, PAM 753) |
| ![Face](stills/face.jpg) | ![Head lowered](stills/lowered.jpg) |

Both animals are at the same drawing scale (k = 1), as in the 11b.1 study.
Their film scales differ.

## In the films

[Clip: the default trot, a spoken line and the listening reaction, each at
full and half speed, 15 fps](review-c.mp4)

| Spoken line, Balak 1, Blender 467 | The bubble, Blender 483 (PAM 241) |
| --- | --- |
| ![Speaking](stills/speaking.jpg) | ![Bubble](stills/bubble.jpg) |
| Listening, Balak 5, Blender 2611 | Ears back, Blender 2639 |
| ![Ears up](stills/listening-1.jpg) | ![Ears back](stills/listening-2.jpg) |
| Mounted hold, Balak 1, Blender 1455 | Head lowered with a rider, Blender 1507 |
| ![Mounted](stills/mounted.jpg) | ![Lowered](stills/film-1507.jpg) |

## Construction

* `quadruped/sculpt.py` holds what both animals use: `sphere`, `fleece`,
  `surface`, Sculpt's `piece`, `form` and `sole`, and `wear`, `gaze` and
  `corrective`, which were the general half of Shepard's `dress()`.
* `quadruped/blend.py` makes one smooth skin over overlapping tapered limbs.
  Bone weights blend with the limbs, so the neck, shoulders and thighs have
  no seams. Shepard does not use it.
* `donkey/skin.py` has her shapes and `dress()`. It keeps the proxy object,
  its name, visibility keys and fades, and each sole's four contact vertices.
* The saddle's flat top is 0.40 by 0.28, on the unmoved saddle socket. The
  blanket, flaps and girth are additions that hide how it sits on her back.
* The warm gray, light belly, muzzle and eye rings are in the Blender skin
  only. `rig.json` and `quadrupeds.json` are unchanged.
  Workbench renders show the coat in one plain color.

* Facing left, the rig makes a half turn but each leg and ear keeps its depth.
  A driven shape key (`facing_left`) mirrors the coat, so that every point
  stays on its own side. Without it the coat was pulled through the body.

* David approved a new option, `--quadruped-skins auto`, on December 25. With
  `--quadrupeds auto` it puts the finished animals in an ordinary build.
  `tests/test_quadruped_skins.py` checks it. Without it, builds are unchanged.

## Checked

`donkey/check.py` on the saved scenes: every sixth trace frame, plus every
frame of her lines. Worst values, in scene units:

| Check | Balak 1 | Balak 2 | Balak 5 | Limit |
|---|---:|---:|---:|---:|
| Frames | 239 | 347 | 517 | |
| Sole off its paw, or not level | 0.000002 | 0.000002 | 0.000002 | 0.005 |
| Skin under the floor, lying pose included | 0.000002 | 0.000002 | 0.000002 | 0.005 |
| Jaw open in silence | 0.00002 | 0 | 0.00002 | 0.0005 |
| Jaw against the recorded opening | 0.0004 | 0.00004 | 0.00008 | 0.006 |
| Frames open outside her bubbles | 0 | 0 | 0 | 0 |
| Skin off its own side | 0.014 | 0 | 0.014 | 0.03 |
| Balaam's seat joint against the saddle | 0.0001 | 0.0001 | 0.0002 | 0.005 |
| Frames an ear passes through the meter | 0 | 0 | 0 | 0 |
| Least gap, ear to meter | 0.055 | 0.031 | 0.031 | reported |
| Frames a bubble covers her head or meter | 0 | 0 | **167** | 0 |

* Her jaw opens on the frame after a bubble appears and is shut on its last
  frame, for all 11 lines. The recorded flapping has no full stop inside a
  line, so there is no pause within a line to show.
* `verify_import` passes on all three scenes with the finished skin.
* Shepard's mesh is identical to before, both noses (`skin_digest.py`).
* 114 tests pass: Shepard's (unchanged), the donkey's, the contract, the
  importer and the gait. Eleven deliberate faults each trip their own check.

## Open

* **Balak 5, all five of her lines:** the bubble covers part of the meter
  and her laid-back ears, never her face ([still](stills/bubble-ears.jpg)).
  David: leave them, since the voiced film will have no bubbles. A voiced
  build needs `--no-bubbles`; recorded audio does not remove them by itself.
* **The meter in profile.** Ears and meter never touch, but upright ears hide
  part of the meter from the camera, since the near ear stands in front of it.
* **Balaam** is still the rigid figure, so his legs pass through her
  (Milestone 12, as are the collars of issue #108).

## Not checked

* The full test suite. It was started and stopped at 3% for time. No file
  under `pam/` and no trace was changed; `trace2blender.py` gained one option.
* Frames between those above; Balak 3, 4 and 6; `--parity` builds.
* A film-size blink: no stored trace has one. A test covers its symmetry.
* The hooves still slide in the default trot, as accepted.

## Rebuild

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0
T=library/blender/review-11a-names/traces/balak-balaam_scene1_names.trace.json.gz
gzip -dc "$T" > /tmp/b1.json
python trace2blender.py /tmp/b1.json /tmp/b1.blend --quadrupeds auto
python -m library.blender.donkey.review /tmp/donkey
python -m library.blender.donkey.review /tmp/donkey --film /tmp/b1.blend /tmp/b1.json --views 467 483 1455 1507 --save /tmp/b1_dressed.blend
python -m library.blender.quadruped.verify_import /tmp/b1_dressed.blend /tmp/b1.json --step 4
python -m library.blender.donkey.check /tmp/b1_dressed.blend /tmp/b1.json --step 6
python -m pytest -q tests/test_donkey_skin.py tests/test_shepard_skin.py
```
