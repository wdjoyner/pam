# Human rest armatures (Milestone 10a)

Run from the PAM repository root. The first command needs only Python. The
second runs a standalone Blender process, starts an empty scene and writes
both the manifest and an inspectable armature-only file. Use an output
directory outside the repository. Replace adam with eve for the other cast member.

```sh
python library/blender/human/build_human.py adam /tmp/pam-rigs
blender --background --factory-startup --python-exit-code 1 \
  --python library/blender/human/build_human.py -- adam /tmp/pam-rigs --blend
python tests/test_human_armature.py -v
```

The optional schema and saved-file tests require Python jsonschema (Draft
2020-12) and a blender executable on PATH, respectively. Tests report skips
when a dependency is absent. The generated files are build outputs.

## Importer interface

Inside Blender with the repository root on sys.path, call the builder in
Object Mode. It adds new objects to the scene and refuses name collisions.
The standalone CLI's scene reset is separate from this API.

```python
from library.blender.human import armature, build_human

data = build_human.load_asset("eve")
objects = armature.build_armatures(data)
right = objects["right"]
limbs = {k: b["length"] for k, b in data["bones"].items() if b["limb"]}
```

- Validate serialized data with human/asset-schema.json. The builder also
  recomputes the topology and rest lengths before entering Edit Mode.
- Version 1 stores the right variant in Blender XYZ, unscaled Manim units.
  The rest_pose field selects standing_side. Regenerate any earlier
  front-view manifests and .blend files. PAM scales the profile's X
  coordinates by build width and keeps the side-view torso height. Cast scale, screen position and garment widths do not enter the
  skeleton. Positive X is screen right. To get either rest pose, use
  armature.variant_joints(data, side). Left reflects X once and preserves
  anatomical names. Right starts visible. Switch both hide_viewport and
  hide_render in replay. Do not reflect traced targets again.
- Map the 15 joint centers into the XZ plane. armature.endpoints(joints)
  adds pelvis at the hip midpoint. armature.bones(joints) returns specs
  in parent-first order. Serialized key order has no meaning. Eight limb
  segments and five axial/shoulder bones deform. The root is a nondeforming
  identity control. Bones are parented but disconnected to admit independent
  heads. Both thighs can start at the same point. Sockets remain defined
  in library/rigs/human.json. Material IDs reserve future slots.
- Local Y follows the segment and local Z points along world +Y. Apply
  uniform size to the object and fit pose matrices in armature space.
  The importer owns pose evaluation. No meshes or replay changes ship here.

## Driving the armatures from a trace (Milestone 10b)

```sh
PAM_SCRIPT=scene1.json python pam_trace.py scene1.trace.json
blender --background --python trace2blender.py -- scene1.trace.json \
  scene1.blend --parity --armatures adam,eve
```

`--armatures` takes `auto` (every person with an asset folder of the same
name) or `name[=asset],...`. Without it nothing here is imported, so the
default and `--parity` builds are as before. `human/importer.py` builds
both variants for each person (objects named `<name>_facing_<side>`, in
a collection `<name>_armature`, with custom properties `pam_figure` and
`pam_facing`) and keys them on every Blender frame from the joints the
rigid figure is keyed from (`trace2blender.sample_character`):

- **Scale.** The armature object's uniform scale is s = sy x depth_scale
  from the trace's `"body_scales"` rows (1 for a person with none). A
  scale step changes the row on its first frame while the joints grow
  over the step, so across the step s is eased from the old value to the
  new one as the joints are (`importer.scale_curve`). A person whose sx
  and sy differ is reported (`"nonuniform"`): the armature keeps the
  height.
- **Bones.** `human/pose.py` gives each deforming bone a pose matrix in
  armature space: head on the traced joint / s, y axis along the bone
  stretched by lambda (traced length over s times rest length), z axis
  toward world +Y, x = y cross z. `Bone.convert_local_to_pose` turns it
  into the bone's own location, rotation and scale, parent first, so
  `inherit_scale = 'NONE'` is honored. Lambda outside 0.85 to 1.15 is
  reported per bone (count, worst value, frame); in this planar mapping
  that is a limb PAM draws foreshortened (plan 2.9 is the remedy). A
  missing, non-finite or zero-length target is rejected and the previous
  pose held, and reported.
- **Facing.** The variant shown is the one the figure faces, read from
  the joints: the order of the near and far shoulders along the body's
  forward axis (the spine turned a quarter turn clockwise). That order
  is exactly what tells the right variant from its x-negated left
  mirror. A front view (shoulders more than half of s apart) keeps the
  variant it had and is counted (`"front_frames"`); there is no front
  variant yet. A variant is shown only while the rigid figure is.

The build prints `armatures: {...}` with these numbers. Run
`tests/blender_armature_probe.py scene1.blend out.json` to read every
bone's world head, tail and z axis back out of the `.blend`.
