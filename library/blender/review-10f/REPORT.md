# Adam and Eve · Review A

For David Joyner and Claude. The room and gestures come from Pebble Trouble
Scene 1. These are EEVEE stills from the full scene with speech bubbles off.
The monitor remains the film's blank plate for later game footage.

[Matte paint](paint-125.png) · [Fine fabric](fabric-125.png) · [Pointing detail](detail-125.png)

![Scene 1 at the first fully extended point](paint-125.png)

## What to judge

I would start with paint. The light cuffs separate wrist from sleeve at
room scale. Compare the fabric sheen at the shoulder and the bend behind
Adam's knee before choosing. These stills cannot settle fabric shimmer.

The cue begins at PAM 120. Eve's right wrist travels from (−4.761, −0.603)
to (−3.623, 1.466) at 124, then (−3.574, 1.555) at 125 and stays there
through 128. I chose **125**, Blender 251, for the first full extension.
The gesture reads upward toward the framed graph above Adam. Following the
index finger does not lead to the monitor. The finger follows the forearm,
without retargeting the trace.

[End of sit](detail-022.png) · [Click with the floor plane hidden](detail-149.png)

The chair is low. The seat top is at −2.14 and the rendered floor at
−2.72, a height of 0.58. The traced standing ankle line is −2.60.
Adam's hips settle at −2.0392. Both soles meet the floor at PAM 22,
with high knees. The trousers clear the seat by approximately 0.00153.
When the leg constraint ends, the shins extend through the floor. By 125
the soles are 0.5272 below it. Eve's soles remain planted at that pose.
The cutaway shows the length of the legs. It is a diagnostic view and
changes no joint or prop keys. For a staging revision, compare keeping
the ankle targets through the hold against raising the entire seated
pose and refitting the desk reach. Raising just the prop would cut into
the hips.

At 125, 141 and 149 the right wrist and mouse marker agree in the image
plane within 0.000002. The socket is 0.60 closer to the camera, and
the near palm is further forward. This is projected contact only.
The 10e held check evaluates the importer's contact rule, including
its deliberate offset from the unconstrained trace.

## Asset choices

Both figures use the same elbow and lower-body mechanisms. The long
sleeves and both actors' arms retain the 10c bend and stretch drivers.
Adam's short sleeves end above the blend band and need no elbow keys.
The 10d spatial bake fits each pair of trousers and enclosed legs to its
own rig and the actual seats. The maximum posed residual is below 0.0002.
A bend-only driver cannot see a chair. A full bake of the arms would lose
interactive elbow correction, so I kept both mechanisms. Each clip needs
a new trouser bake. The production build is planar. It does not certify
lifted limbs or severe foreshortening beyond the 10c driver grid.

The shirt and flared dress are open at the hem and blend across the two
spine bones. The shirt front clears the raised thigh. The dress follows
the pelvis without cloth simulation. Sleeve sections are shallower than
in the isolated study to separate the layers within the depth allowance.
The face overlays, neck and footwear use the existing rigid animation.
The palm follows its wrist with a facing-dependent depth offset. Eve's
index extends as the forearm rises. This pose heuristic can also extend the finger during other gestures. There is no
authored finger track. The graphic collar remains part of the imported face.

[Hair close-up](heads.png) · The original hair outlines spanned the curved
head with flat triangles, letting scalp show through. Fitted hair meshes
now follow the head ellipsoid, with a short cut for Adam and a longer bob
for Eve. Each face expression carries its own hair inside the same animated
collection. On both saved looks the hair was in front of the scalp on all
91 crown and temple rays per face across nine expression and facing variants.

The C2 clothes are removed only in the full
figure copy after saving the rigid control.

## Checks for Claude

PAM c9c33f1, film wdjoyner/alg-graph-thry 8c556de, Linux, Manim 0.22.1,
bpy 4.5.18 LTS. The regenerated 46.7 s trace matched the SHA-256 in
[Adam's report](../adam/REPORT.md). The WAVs were absent. Both 1280×720
renders use the same level camera, lighting, frame and blank screen, with
16 EEVEE samples. [Reproduction commands](../README.md#full-adam-and-eve-for-review-a-milestone-10f).

**10e strict fails.** Paint was sampled on 22 of 1,402 Blender frames.
The 5 fabric samples (45, 251, 299, 851, 1006) agree with paint apart
from the area changes normalized to the respective sample sets.

* The full camera check flags 18 paint frames and 4 fabric frames.
  A bare arm in front of a shirt can trigger this test. Repeating the
  same camera rays for each arm with its own sleeve and the legs with
  their trousers returned zero on all 22 paint samples. That does not
  rule out defects on unsampled frames. No sampled skin–cloth triangle
  crossings, self-crossings, chair or desk hits. No seam groups added
  beyond the existing sleeve margins.
* The other failure is Adam crossing Eve at Blender 851. In a separate
  check of all 280 Blender frames in the desk walk, the rigid bodies
  intersect on 838–897 and the skinned bodies on 838–886, inclusive.
  No added crossing frames. This compares body meshes, omitting face
  overlays, footwear, hands and rigid clothing curves. It does not
  establish the correct character drawing order. Both rigs occupy y=0.
* Materials, visibility, weighted depth, seeks, mesh stability, joints
  and held checks passed on the samples. Worst unconstrained error
  0.0005762 against 0.002, depth 0.24765 against 0.25. Normalized linear
  weights passed on all four variants. Area flags affect 21 paint
  samples, 20 after comparison with rigid coverage. Worst changes in
  magnitude are 39.8% and 30.3%. Review the compressed seated silhouette.
* The 10a–10e regression selection gave 48 passes, one schema skip and
  the known lifted large sit xfail. Repeating the armature module with
  jsonschema installed passed all four. All eight mouth tests passed.
* The six-scene rigid parity suite gave 67 passes and three failures.
  The no-locomotion assertion sees a run for shepard in Scene 3.
  Default-mode head errors are 0.04132 at Scene 3 frame 220 and 0.04482
  at Scene 6 frame 531. Fresh builds from a clean archive of c9c33f1
  with the same traces reproduced the run and both head positions.
  No importer, trace, choreography, golden data or existing tests changed.

This is a still review. Motion, compositing, Apple Silicon and artistic
acceptance remain open.
