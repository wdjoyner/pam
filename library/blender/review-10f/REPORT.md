# Adam and Eve in Pebble Trouble, Scene 1

[Paint](paint-125.png) · [Fabric](fabric-125.png) · [Faces](heads.png) · [Seated](detail-022.png) · [Point](detail-125.png) · [Click](detail-149.png)

![Scene 1 at the first fully extended point](paint-125.png)

These EEVEE stills use Blender 4.5.18 LTS and a fresh Manim CE 0.22.1
recording of [the revised pointing cues](https://github.com/wdjoyner/alg-graph-thry/pull/106)
at c08f342. Speech bubbles are off. The monitor is a blank plate for game footage.

## For David's review

At PAM 125 the gesture aims toward the upper left of the screen. Eve's finger
still overlaps Adam's hair in the level camera view. Moving Eve toward the
camera separates the figures in depth but leaves that silhouette intact.
Recording again with target height 2.4 instead of 2.2 produced a byte-identical
trace. Both select the 15° pointing pose. A distinct intermediate pose or
different blocking would be needed to open a visible gap.

![Pointing hand and hair](heads.png)

The rounded ears and noses intersect the head surfaces. The smaller hair
shells cover the scalp on all nine variants in both finishes. The shirts
meet the heads directly, without the old necks or collars.

The chair remains 0.58 above the floor. The seated trouser gap is about
0.0015. The visible shins shorten to keep the soles at floor height during
the sit, preserving the trace. Check the knee and hip silhouette in the
[click detail](detail-149.png). The wrist aligns with the mouse in projection,
but sits 0.60 closer to the camera, with the palm about 0.79 closer.
A tilted shot would expose this gap.

## Deformation and verification

Both figures share skinning and garment construction. Adam's seat contact
uses a lower-body bake. Eve's severely foreshortened right arm uses the
10d lift and matched skin and sleeve corrections on eight frames. Keeping
these corrections separate avoids applying chair constraints to arm motion.

* Across 1,402 Blender frames of paint, Adam's shoes never penetrated the
  floor. On Eve's 1,390 visible frames her right arm and sleeve had no self
  or mutual intersections. Maximum palm tracking error was under 0.00073.
* Moving Eve toward the camera by up to 1.25 during the walk eliminated
  body mesh intersections on frames 761–1040. The rigid control had 60
  affected frames. This comparison excludes faces and rigid accessories.
* The strict 10e probe with [PR #98](https://github.com/wdjoyner/pam/pull/98)
  passed 35 paint and 10 fabric frames, including the reported sleeve folds.
  The paint sample still flags projected area changes on 34 frames for
  artistic review. The full motion sweep checks fewer properties than 10e.
* The focused seat, sleeve, turn, armature and lift suites had 37 passes
  and one known expected failure for lifted sitting. Earlier rigid parity
  testing found three failures also present on main at c9c33f1.

[Build and test instructions](../README.md#full-adam-and-eve-for-review-a-milestone-10f)
