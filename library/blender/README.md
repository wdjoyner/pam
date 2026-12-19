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

## Scale diagnostic for 10b

Check the proposed per-frame median before using it for object size.
The gallery's fixed-size actors change projected limb lengths during sit
and stand transitions. This read-only diagnostic prints the minimum and
maximum estimate with frame numbers on the existing golden trace.

```python
import json
import math
from pathlib import Path
from statistics import median
from trace_replay import Replay
from library.blender.human import armature

replay = Replay(json.loads(Path("tests/golden/action_sit_on.trace.json").read_text()))
for name, build in [("small", "narrow"), ("large", "broad")]:
    rest = armature.manifest(name, build)["bones"]
    samples = []
    for frame in range(replay.frames):
        joints = replay.joints(name, frame)
        if joints:
            ratios = [math.dist(joints[b["head"]], joints[b["tail"]]) / b["length"]
                      for b in rest.values() if b["limb"]]
            samples.append((median(ratios), frame))
    print(name, min(samples), max(samples))
```
