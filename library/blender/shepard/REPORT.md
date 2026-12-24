# Shepard · Review A

Astra · Milestone 11c · Built on #115 (`985ca9a`). First review at `35e591f`.
**David approved nose A and the fuller resting pose** at `a107527`.
David also approved the higher foreleg study at `43ed0ae`.
Fable’s independent review remains open.

## Director’s revisions

The original [leap still](stills/3-1017-A.png) is PAM 508, the apex.
Shepard rises from 505 to 508 and lands at 511. At 507, the following
study raises both forepaws 0.1247 scene units, up from 0.0807 in the
first study. Forward reach stays at 0.088.
The elbows bend to preserve each upper and lower segment length.
The comparison changes one pose in memory. The saved film retains
the original jump, including the level paws at the apex.

| PAM 507 · first lift | PAM 507 · higher lift |
| --- | --- |
| ![First lift](stills/ascent-first.png) | [![Raised forepaws](stills/ascent-raised.png)](stills/3-1015-raised.png) |

[Original level paws](stills/ascent-original.png) · [Original film frame](stills/3-1015-original.png) · [First lift source](https://github.com/wdjoyner/pam/blob/a107527/library/blender/shepard/stills/ascent-raised.png)

At PAM 300 the coat now fills out over the folded hips. A shape key
responds to chest height above the front paws in units of the rig scale.
It eases out as Shepard stands, leaving the upright and seated silhouettes
unchanged. Sole targets and drop are unchanged. The paired close-ups
use the film camera at four times the pixel density.

| PAM 300 · first pass | PAM 300 · fuller waist and hips |
| --- | --- |
| [![First pass](stills/rest-original.png)](stills/6-601-before.png) | [![Fuller coat](stills/rest-fuller.png)](stills/6-601-A.png) |

**Isaac · Milestone 12, #108.** David approved the thinner neck-to-arm
cylinders (80% of the original diameter) and the PAM 300 waist (68% of
the chest width). The earlier shoulder joints were 0.328 apart. The new
fitting study places them at the outer corners of the unchanged chest,
0.442 apart. It lowers the head and neck junction together to close
the gap above the chest. Shoulder fitting remains under review.

At PAM 300 the hip joints coincide. The lower chest corners then run in
the opposite order to the shoulders, so the torso sides cross. The
preview keeps their order consistent and tapers to a finite width over
the hips. The 11c branch retains the original human geometry.

## Nose choice

A gives Shepard a distinct dark button nose beyond the
cheek, while keeping his face compact. B has a longer bridge and a more
visible mouth in profile. Both keep the same skull, ears, eyes and body.

| A · short extension | B · long extension |
| --- | --- |
| ![A three-quarter](stills/portrait-A.png) | ![B three-quarter](stills/portrait-B.png) |
| ![A profile](stills/profile-A.png) | ![B profile](stills/profile-B.png) |

At unit rest scale, the 11b head-to-nose distance is about 0.288. The new
nose centers sit 0.335 and 0.385 along that axis, both lifted 0.028 to
sit on the muzzle. The recorded nose target and muzzle socket stay
where PAM puts them. An object attached to the old socket may need a
visual fit check before a future mouth-prop scene.

## At film size

The strips below are unscaled crops of the crossing at PAM 612, Blender
1225. From left to right they show the [11a depth study](../review-11a/frames/study/abe3_blender_1225_shepard_0.85_nearer.png),
[A](stills/3-1225-A.png) and [B](stills/3-1225-B.png). All use the same
−0.85 lane. The people’s head labels changed in #113.

![11a, A and B at the original pixel scale](stills/crossing.png)

The white stage washes out much of the old face. Both lengths now show
a dark tip. At this distance the difference between them is small. Check
the three-quarter views above for how much of his expression to keep.

## Studio · A

| Front | Rear |
| --- | --- |
| ![Front](stills/front-A.png) | ![Rear](stills/rear-A.png) |
| Opposite profile | Head lift |
| ![Opposite profile](stills/reverse-A.png) | ![Looking up](stills/lift-A.png) |
| Seated, from Scene 6 PAM 880 | Standing |
| ![Seated](stills/sit-A.png) | ![Standing](stills/portrait-A.png) |
| Tail swing | Return |
| ![Tail raised](stills/wag-A.png) | ![Tail returned](stills/return-A.png) |

The lift and tail poses are isolated range studies. The five studio frames
are discrete poses. Near and far paws coincide in a level standing profile,
and the seated rear paws come forward to the front ones in PAM. Inspect
the oblique view and leap for all four feet. I kept the targets in place.
The upper and lower leg pieces meet in a visible seam, especially at the
rear knee. The short tuft can tuck into the rump at one end of the wag.

## Abraham and Isaac · A

Scene 3 · PAM 508 / Blender 1017 · authored leap

![Shepard over the rock](stills/3-1017-A.png)

Scene 3 · PAM 612 / Blender 1225 · crossing

![Shepard in front of Isaac](stills/3-1225-A.png)

Scene 6 · PAM 300 / Blender 601 · resting in the widened shot

![Lying down](stills/6-601-A.png)

Scene 6 · PAM 449 / Blender 899 · approved mark left of the altar

![At the altar](stills/6-899-A.png)

## Construction

The opt-in builder replaces the mesh data on the imported
`shepard.quad.proxy` object, retaining its name for the existing probes,
its keyed visibility, and the material fade animation. It binds the new
57,234 vertices to the existing armature. The coat is displaced geometry.
Overlapping rounded locks follow the surface and lean back slightly.
A matte cream shader darkens at grazing angles against the bright stage.
No hair simulation or playback handler is needed.

The forelock, cheeks, paired muzzle pads and eyes move with the head.
The jaw, ears and three tail segments use the existing deform bones.
Blink and gaze keys use the stored face samples. The four bottom corners
on each paw keep the existing contact measurement. A corrective broadens
the haunch as the pelvis drops. Each folded rear pastern gets its own
taper so the shin stays inside the paw above the sole.

No changes to the importer, manifest, armature, trace schema, film cues,
gait, human figures, donkey or saddle. The original regressions and
goldens are unchanged. The current trot still slides. Walking belongs to
11d and issues #108 and #112 remain with Milestone 12.

## Rebuild

From the repository root, use Python 3.11 with bpy 4.5.18 LTS, NumPy
1.26.4 and pytest. These commands use the committed 11a name-review
traces, which include the approved staging. Use fresh processes because
the studio resets the scene. Output goes outside the checkout.

```sh
out="$(mktemp -d)"
echo "$out"
export OPENBLAS_NUM_THREADS=1 PYTHONHASHSEED=0
R=library/blender
for n in 3 6; do
  gzip -dc "$R/review-11a-names/traces/abe-isaac_scene${n}_names.trace.json.gz" > "$out/$n.json"
  python trace2blender.py "$out/$n.json" "$out/$n.blend" --quadrupeds auto
done
S=library.blender.shepard
python -m "$S.review" "$out" --samples 6 --views portrait profile sit lift front rear reverse wag return --save "$out/Shepard.blend"
python -m "$S.review" "$out" --samples 6 --nose B --views portrait profile --save "$out/Shepard-B.blend"
python -m "$S.review" "$out" --film "$out/3.blend" "$out/3.json" --views 1225 1017 --save "$out/Abraham3.blend"
python -m "$S.review" "$out" --film "$out/3.blend" "$out/3.json" --nose B --views 1225
python -m "$S.review" "$out" --film "$out/6.blend" "$out/6.json" --views 601 899 --save "$out/Abraham6.blend"
python -m "$S.ascent" "$out/Abraham3.blend" "$out/3.json" "$out"
python -m "$S.ascent" "$out/Abraham3.blend" "$out/3.json" "$out" --detail
python -m "$S.ascent" "$out/Abraham6.blend" "$out/6.json" "$out" --rest
python -m "$S.check" "$out/Abraham3.blend" 34 101 600 601 602 1001 1017 1224 1225 1226 1760 1761 1762
python -m "$S.check" "$out/Abraham6.blend" 45 54 600 601 602 730 740 748 898 899 900 1062 1201 1761
for f in 1225 1761; do
  python -m library.blender.quadruped.clearance "$out/Abraham3.blend" "$out/3.json" "$out/$f.json" --frames "$f-$f"
done
python -m library.blender.quadruped.clearance "$out/Abraham6.blend" "$out/6.json" "$out/899.json" --frames 898-900 --step 1
python -m pytest -q tests/test_shepard_skin.py
```

With ImageMagick 6, reproduce the comparison strip without resizing.

```sh
convert "$R/review-11a/frames/study/abe3_blender_1225_shepard_0.85_nearer.png" \
  "$out/3-1225-A.png" "$out/3-1225-B.png" -crop 164x114+0+330 +repage \
  -bordercolor '#dedad0' -border 1 +append "$out/crossing.png"
```

## Evidence for Fable

The five skin and pose tests pass in the bpy environment. They cover the two
noses, reopened mixed-scale samples, mirrored poses, material fades,
hidden frames, held gaze across shared Blender action slots, support surfaces and the low poses from Scene 6.

After the director’s notes, all five tests passed, including the reach
lengths and the coat driver. The 14 Scene 6 samples were rechecked with
the fuller coat and reproduced the values below. The 296-test baseline
on the first review was not rerun in full.

The first lying pass put a folded heel 0.0104 below the support plane.
A first correction cleared that pose but sank the seated heel by 0.011.
The tapered correction below passed both after reopening. Values are
maxima in scene units for A, including in-betweens and shuffled seeks.

| Scene | Samples | Sole center or level error | Skin below lowest support | Vertex change on seek |
| --- | ---: | ---: | ---: | ---: |
| Abraham 3 | 13 | 0.00000113 | 0.00000037 | 0 |
| Abraham 6 | 14 | 0.00000059 | 0.00000033 | 0 |

Support here means the lowest paw target less the imported drop (0.12
and 0.104 respectively). Scene 6 parks the physical stage floor after
frame 54. An airborne sample measures against its lowest moving sole.
This check does not assert a plant during the leap or trot.

The existing triangle clearance probe found no intersection on Blender
frames 1225 and 1761 in Scene 3. The least depth gap to Isaac was 0.1039
at his shoe on each. In Scene 6, frames 898–900 were clear with gaps of
0.3305 to Abraham and 0.3639 to Isaac. The stills show what overlaps
in projection. These are spot checks. Full scene sweeps, motion approval
and the independent fault tests are still ahead.

Studio images are 840 × 640, Cycles CPU, six samples with denoising.
Film frames are 960 × 540, EEVEE 32 samples, original lights, camera
and exposure. On this two-core Cloud machine under concurrent test load,
adding the skin took 2–6 seconds, including gaze keys on film builds.
Studio renders took 28–46 seconds each and film frames 45–81 seconds.
The headless EEVEE process printed EGL context warnings and completed
the PNGs. The low-pose fixes were rerendered for the sit and lying views.
