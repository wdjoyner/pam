# Pose and Motion Pictures presents

Use [the full opening](PAM-presenter.mp4) for a premiere and [the short opening](PAM-short.mp4) for returning episodes. Both are silent H.264 clips at 1280 × 720 and 30 fps. Each photograph lasts two frames, so both versions keep the approved 15-pose-per-second gallop.

| Time in the full opening | Action |
| --- | --- |
| 0–1.5 s | Muybridge's photographic gallop |
| 1.5–3 s | The skeleton appears over the photographs |
| 3–4 s | The horse and jockey appear in color and move left |
| 4–5 s | The title appears |
| 5–7.5 s | The complete title holds while the horse gallops |
| 7.5–8 s | Fade to black |

The four-second version opens directly on the illustrated horse and title.

## Render both clips

Install Python 3.10 or later, Pillow, and FFmpeg with libx264 on PATH. From this folder run

```sh
python3 -m pip install Pillow
python3 make_presenter_card.py
```

This overwrites both MP4s and pam_poses.json. The standalone renderer uses the landmarks directly. It requires no changes to PAM or Manim. The exported poses have not been tested in Manim.

## Source and motion data

Eadweard Muybridge, *The Horse in Motion*, Sallie Gardner, June 19, 1878. [Library of Congress record](https://www.loc.gov/pictures/resource/ppmsca.06607/) and [original TIFF](https://tile.loc.gov/storage-services/master/pnp/ppmsca/06600/06607u.tif).

The 4352 × 2713 source scan has SHA-256 `1f84b62996956cd35b6807639747fe82677d680e2019470eff7e04d9f081cd2f`.

- base0.png through base10.png contain the eleven galloping photographs in reading order. The standing portrait is excluded.
- pose0.png through pose10.png are the corresponding baked skeleton overlays. Changes to landmarks require regenerating those overlays separately.
- muybridge_keypoints.json stores hand-estimated horse and rider landmarks in crop pixels from the top left. Occluded joints and near/far assignments are approximate.
- pam_poses.json contains eleven poses using the 18 names returned by PAM's dog_side_pose. The coordinate origin is pixel (412, 445), with 240 pixels per unit and positive y upward. Convert each xyz list to a NumPy array when loading.
- Playfair Display is bundled under the [SIL Open Font License](fonts/OFL.txt).

## Reassemble the archival scan

The TIFF is split to fit upload limits. Rendering uses the included crops, so this step is optional. From this directory on macOS or Linux run

```sh
cat scan/06607u.tif.part-* > 06607u.tif
shasum -a 256 06607u.tif
```

Compare the result with the source checksum above.
