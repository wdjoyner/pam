# The donkey · first look

Claude (Opus 5.6) · Milestone 11e · December 25, 2026. For David's decision
on the look. Speech, ears, the meter, Balaam and the tests come after it.

| Three-quarter | Profile |
| --- | --- |
| ![Three-quarter](stills/portrait.jpg) | ![Profile](stills/profile.jpg) |
| Front | Rear three-quarter |
| ![Front](stills/front.jpg) | ![Rear](stills/rear.jpg) |
| Face | Head lowered (Balak 1, PAM 753) |
| ![Face](stills/face.jpg) | ![Head lowered](stills/lowered.jpg) |

Both animals are at the same drawing scale (k = 1), as in the 11b.1 study.
Their film scales differ.

At film size, Balak 1, Blender 483 and 1507:

![Speaking](stills/film-483.jpg)
![Head lowered](stills/film-1507.jpg)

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
  only. `rig.json`, `quadrupeds.json` and `trace2blender.py` are unchanged.
  Workbench renders show the coat in one plain color.

## Checked

* Shepard's mesh is identical before and after the move, for both noses:
  vertices, faces, weights, materials, fades, shape keys and drivers
  (`quadruped/skin_digest.py`). Three deliberate tiny changes were caught.
* `test_shepard_skin.py` (unchanged), `test_quadruped_contract.py` and
  `test_quadruped_importer.py` pass.
* `verify_import` passes on Balak 1 with the finished skin.

## Known fault

In the lying pose (Balak 1, 147 of the 800 frames measured, worst at Blender
1091) her folded legs go up to 0.011 below the floor. Shepard was held to
0.005. `verify_import` reports this but does not fail on it. To be fixed
after the look is approved.

## Not checked

* No tests of her skin exist yet, and `verify_import` does not judge looks.
* Jaw timing, blinks and gaze; ears against the meter through a scene.
* Balak 2 and 5, and the trot.
* The full test suite.

## Rebuild

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0
T=library/blender/review-11a-names/traces/balak-balaam_scene1_names.trace.json.gz
gzip -dc "$T" > /tmp/b1.json
python trace2blender.py /tmp/b1.json /tmp/b1.blend --quadrupeds auto
python -m library.blender.donkey.review /tmp/donkey
python -m library.blender.donkey.review /tmp/donkey --film /tmp/b1.blend --views 483 1507 --save /tmp/b1_dressed.blend
python -m library.blender.quadruped.verify_import /tmp/b1_dressed.blend /tmp/b1.json --step 2
```
