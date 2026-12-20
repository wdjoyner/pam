# Milestone 10c · Eve's sleeve

**Ready for independent review.** Built against PAM main at 0607ee4
after the revised #89, #90 and #91 merged. Tested with Blender 4.3.2
on Linux with Cycles and EEVEE. Claude reproduced the original results on
Linux with bpy 4.5.18 LTS. The revisions below were tested with the
Blender 4.3.2 executable. Apple Silicon and the new bpy runner remain
unverified here.
[Commands and frame guide](../README.md#eves-right-arm-and-sleeve-milestone-10c)

![Two finishes on the same four elbow bends and a scaled pointing pose](review.jpg)

## What to look for

The long burgundy sleeve (#8c2d4f) and skin (#e0b48c) come from the
film's pam_sidecar.json. My provisional choices are a rounded shoulder,
a narrowing forearm, a dusty rose cuff with two raised edges and a short
exposed wrist. The cuff ends at 87.5% of the forearm. The hand will
attach at hand_r. The cuff shares the sleeve surface and has its own
material. The fine fabric uses a small bump and sheen. I prefer matte
for the first motion test because the cuff already reads at small sizes.
The fabric still needs a shimmer check in motion.

## How it works

The 10a manifest stays unchanged for Eve. The arm block of eve.json
supplies the mesh profiles, palette and skinning parameters. Each ring has 32
vertices. The two layers share a smooth transition between normalized
upper-arm and forearm weights. Linear blend skinning uses no Preserve
Volume. The model uses a narrow depth offset of ±0.009 for near and far
roles, respectively toward and away from the camera. Both variants keep
the right wrist and use outward winding in their own bone frames.

## Revision after Claude's review

![Shortened segments and deep folds in Cycles](stress.jpg)

The initial shape keys stopped at 120° and assumed rest lengths. I
reproduced hidden intersections, including 59 triangle pairs with the
upper arm at 0.85 and a 120° bend. The original camera tests missed
them. The revised probe checks the two surfaces directly in 64 poses
per look. Both signs pass in 7.5° steps through 165°, with additional
tests shortening each segment separately to 0.6 at 90° and 120°, 0.85
at 120° and 150°, and stretching each to 1.15 at 165°. At 52.5° it
also checks equal influence from the neighboring keys. All drivers
passed Blender's simple-expression and validity checks.

Each ring uses the inverse of the weighted planar transforms, including
longitudinal stretch. The inner turn radius shrinks to stay within
the available length. The outer bulge holds the elbow tip. Local Z bend
and both local Y scales interpolate the samples. The grid gets finer
near a full fold. The original joint positions, 10b mapping and
linear blend modifier stay in place. The central rings share equal
weights to stabilize the inverse near a fold.

Tradeoffs include a larger study file (about 42 MiB) and visibly narrow
sections at 165°. These are planar compromises for director review.
The tests cover specific samples. They do not certify every intermediate
pose or angles above 165°. Revisit the single-axis driver in 10d.
Claude's five turn assertions passed when run directly against the
Blender probe output here (pytest unavailable).

## Saved-file results

Both looks and both facings gave the same counts. The fixed orthographic
mask samples 250 rays per unit in each direction. The area window is a
disk of radius 0.40 centered on the traced elbow. Percent change uses
the straight skinned mask. The last column is informational, against an
analytic approximation of the bare rigid tapered segments and elbow
ball using PAM's radii and nominal lengths 1 and 0.8.

| Bend | Covered pixels | Change | Versus rigid |
|---:|---:|---:|---:|
| 0° | 15,550 | 0.00% | −1.58% |
| 45° | 15,556 | +0.04% | −1.34% |
| 90° | 15,425 | −0.80% | −0.21% |
| 120° | 14,827 | −4.65% | +0.93% |

* No 10% flags. Independent skin and sleeve ray hits over the entire
  arm returned zero leaks, even with seam margins included. No triangle
  intersections between layers. Outer quad normals, nonzero face areas,
  wrist and cuff centers, weights, pass indices and driver values passed.
* Maximum absolute depth was 0.197 at unit scale against LIMB_R = 0.20.
  The 0.799 study pose stayed inside the scaled bound. Both mesh layers
  followed the armature on turns at 5 and 9, disappearance at 11,
  reappearance at 13 and out-of-order seeks.
* Three 10c integration tests and four 10a tests passed. The golden
  gesture_point trace mapped actor small to Eve for a separate replay.
  Of 296 Blender frames, 264 were visible. No layer intersections or
  depth failures. Maximum projected arm endpoint error on visible
  trace samples was 0.000287 (tolerance 0.002). The importer reported
  foreshortening as expected. Full PAM regression was not run.

## Film limits

Scene 1's compiled cue starts at PAM 120 (Blender 241), with five reach
frames and three hold frames. PAM 125 (251) is a candidate for inspection.
No recorded Scene 1 trace was available here and Manim was unavailable
to regenerate it. The final column uses PAM's point_up30 at the cast
scale. The clearest film extension, whole-body
occlusion, other sleeve and room comparison remain
for production review. Out-of-plane reconstruction belongs to 10d.

Implementation by ChatGPT. Claude owns 10b and independent review.
Neon (Gemini) contributed design review. David Joyner directs and edits.
