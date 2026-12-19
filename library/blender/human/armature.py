"""PAM 10a. Rest data are usable without bpy or Manim."""
import json
import math
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
LIBRARY = HERE.parents[1]
RIG = json.loads((LIBRARY / "rigs/human.json").read_text(encoding="utf8"))
MATERIALS = {"MAT_SKIN": 10, "MAT_SLEEVE_NEAR": 20, "MAT_SLEEVE_FAR": 21,
             "MAT_CUFF": 22, "MAT_TORSO": 30, "MAT_TROUSERS": 31}


def rest_joints(build):
    """PAM standing_side, facing right, unscaled and mapped to Blender XYZ."""
    # pam.__init__ imports Manim. Keep the small STANDING_SIDE template
    # here and compare to pam.poses.build_poses in the PAM integration test.
    get_build = runpy.run_path(str(LIBRARY.parent / "pam/builds.py"))["get_build"]
    p = get_build(build)["proportions"]
    if p["hip_w"] >= 0.85 * p["shoulder_w"]:
        raise ValueError("Split-torso rigs require a different asset")
    # build_poses scales profile X about the torso. Gender overrides
    # for torso_y apply only to the front pose.
    sx = p["shoulder_w"] / get_build("default")["proportions"]["shoulder_w"]
    joints = {"head": [0, 0, 3.0], "neck": [0, 0, 2.3], "torso": [0, 0, 0.7]}
    for name, x, height in (("shoulder", 0.15, 1.7), ("elbow", 0.20, 0.7),
                            ("wrist", 0.25, -0.1), ("hip", 0.0, -0.3),
                            ("knee", 0.05, -1.5), ("ankle", 0.07, -2.6)):
        for side, sign in (("l", -1), ("r", 1)):
            joints[side + name] = [sign * x * sx, 0, height]
    return joints


def endpoints(joints):
    """Also usable on a pose. Coincident hips are valid, unlike zero-length limbs."""
    if set(joints) != set(RIG["joints"]):
        raise ValueError("Expected the human.json joint set")
    for name, point in joints.items():
        if len(point) != 3 or not all(map(math.isfinite, point)) or point[1] != 0:
            raise ValueError(f"Invalid planar joint {name}")
    pelvis = [(a + b) / 2 for a, b in zip(joints["lhip"], joints["rhip"])]
    return dict(joints, pelvis=pelvis)


def bones(joints):
    """Topological order. The pelvis is a point, never a pair of hip bones."""
    points = endpoints(joints)
    result = {}

    def add(a, b, parent, limb=False):
        name = a + "-" + b
        length = math.dist(points[a], points[b])
        if not math.isfinite(length) or length <= 0:
            raise ValueError(f"Invalid length for {name}")
        result[name] = dict(head=a, tail=b, parent=parent, limb=limb, length=length)
        return name

    spine = add("pelvis", "torso", "root")
    chest = add("torso", "neck", spine)
    add("neck", "head", chest)
    parents = {"lhip": spine, "rhip": spine}
    for side in ("l", "r"):
        shoulder = side + "shoulder"
        parents[shoulder] = add("neck", shoulder, chest)
    for chain in RIG["chains"].values():
        a, b, c = chain["joints"]
        upper = add(a, b, parents[a], True)
        add(b, c, upper, True)
    return result


def manifest(character, build):
    joints = rest_joints(build)
    return dict(asset_version=1, rest_pose="standing_side", character=character, rig="rigs/human.json",
                rest_joints=joints, bones=bones(joints), transverse_axis="+Z",
                materials=dict(MATERIALS),
                variants={side: f"{character}_facing_{side}" for side in ("right", "left")})


def variant_joints(data, side):
    """Reflect the canonical rest pose only, retaining anatomical names."""
    sign = {"left": -1, "right": 1}[side]
    return {name: [sign * x, y, z] for name, (x, y, z) in data["rest_joints"].items()}


def build_armatures(data):
    """Create both rest armatures in Object Mode. Return {facing: object}."""
    import bpy
    from mathutils import Vector

    if bpy.context.mode != "OBJECT":
        raise RuntimeError("Start the armature builder in Object Mode")
    if data.get("rest_pose") != "standing_side":
        raise ValueError("Regenerate the profile manifest before binding")
    if bones(data["rest_joints"]) != data["bones"]:
        raise ValueError("Inconsistent rest lengths or hierarchy")
    for name in data["variants"].values():
        if name in bpy.data.objects or name in bpy.data.armatures:
            raise ValueError(f"Asset already exists: {name}")

    result = {}
    view = bpy.context.view_layer
    previous = view.objects.active
    try:
        for side, name in data["variants"].items():
            points = endpoints(variant_joints(data, side))
            rig = bpy.data.armatures.new(name)
            obj = bpy.data.objects.new(name, rig)
            bpy.context.scene.collection.objects.link(obj)
            view.objects.active = obj
            bpy.ops.object.mode_set(mode="EDIT")
            try:
                root = rig.edit_bones.new("root")
                root.head, root.tail = (0, 0, 0), (0, 0, 0.25)
                root.use_deform = False
                root.align_roll(Vector((0, 1, 0)))
                # Recompute order even when loading a key-sorted JSON file.
                for key, spec in bones(variant_joints(data, side)).items():
                    bone = rig.edit_bones.new(key)
                    bone.parent = rig.edit_bones[spec["parent"]]
                    bone.use_connect = False
                    bone.head = points[spec["head"]]
                    bone.tail = points[spec["tail"]]
                    bone.align_roll(Vector((0, 1, 0)))
                    bone.inherit_scale = "NONE"
            finally:
                bpy.ops.object.mode_set(mode="OBJECT")
            obj.hide_render = obj.hide_viewport = side == "left"
            result[side] = obj
    finally:
        view.objects.active = previous
    return result
