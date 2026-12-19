"""Inspect the saved Blender data, independently of the asset builder."""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

data = json.loads(Path(sys.argv[-1]).read_text())
assert set(bpy.context.scene.objects.keys()) == set(data["variants"].values())
for side, name in data["variants"].items():
    obj = bpy.data.objects[name]
    assert obj.type == "ARMATURE"
    assert obj.hide_viewport == obj.hide_render == (side == "left")
    assert tuple(obj.scale) == (1, 1, 1)
    rig = obj.data.bones
    assert set(rig.keys()) == set(data["bones"]) | {"root"}
    assert not rig["root"].use_deform
    points = {k: Vector(p) for k, p in data["rest_joints"].items()}
    if side == "left":
        for p in points.values():
            p.x *= -1
    points["pelvis"] = (points["lhip"] + points["rhip"]) / 2
    for key, spec in data["bones"].items():
        bone = rig[key]
        assert bone.use_deform and not bone.use_connect
        assert bone.parent.name == spec["parent"]
        assert bone.inherit_scale == "NONE"
        assert (bone.head_local - points[spec["head"]]).length < 1e-5
        assert (bone.tail_local - points[spec["tail"]]).length < 1e-5
        assert abs(bone.length - spec["length"]) < 1e-5
        transverse = bone.matrix_local.to_3x3() @ Vector((0, 0, 1))
        assert (transverse - Vector((0, 1, 0))).length < 1e-5, (key, transverse)
