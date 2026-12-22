"""Milestone 10e. Break a saved skinned build in one known way, so that
tests/test_skin_probe.py can see blender_skin_probe.py catch it.

    blender -b --python tests/blender_skin_sabotage.py -- IN.blend OUT.blend KIND

KIND is one of
  swell     the skin meshes pushed 0.06 out along their normals
            (after the armature): skin through the garment;
  unhide    one garment mesh kept shown when its armature is hidden;
  shift     every armature moved 0.02 across the picture: the joints
            off their trace;
  bulge     the garment meshes pushed 0.3 out along their normals:
            past the depth envelope;
  forearm   every armature's right forearm held to half its length:
            the right wrist, and nothing else, off its trace;
  hide      every armature and its meshes hidden on every frame;
  depth     the garment meshes moved 0.38 toward the camera, whole;
  nopass    the garment materials' pass indices set to 0;
  face      not a fault: every figure given a head ("<figure>.head")
            and one face on it, as trace2blender.py builds a face
            overlay, shown on every frame;
  noface    the same, the face hidden: a bare head;
  twofaces  the same, with a second face shown over the first;
  faceview  the same, the one face hidden in viewports only.
"""
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from library.blender.human.armature import MATERIALS          # noqa: E402

SKIN = MATERIALS["MAT_SKIN"]


def fcurves(action):
    """The F-curves of an action, layered (Blender 4.4 on) or not."""
    if action is None:
        return []
    found = []
    for layer in getattr(action, "layers", ()):
        for strip in layer.strips:
            for bag in getattr(strip, "channelbags", ()):
                found += [(bag.fcurves, fc) for fc in bag.fcurves]
    if not found and hasattr(action, "fcurves"):
        found = [(action.fcurves, fc) for fc in action.fcurves]
    return found


def main(argv):
    src, dst, kind = argv[argv.index("--") + 1:][:3]
    bpy.ops.wm.open_mainfile(filepath=src)
    rigs = [o for o in bpy.context.scene.objects
            if o.type == "ARMATURE" and "pam_figure" in o]
    meshes = [c for r in rigs for c in r.children if c.type == "MESH"]
    skin = [m for m in meshes
            if all(x.pass_index == SKIN for x in m.data.materials)]
    cloth = [m for m in meshes if m not in skin]
    if kind in ("swell", "bulge"):
        for m in (skin if kind == "swell" else cloth):
            mod = m.modifiers.new("sabotage", "DISPLACE")
            mod.strength = 0.06 if kind == "swell" else 0.3
            mod.mid_level = 0.0
    elif kind == "unhide":
        m = cloth[0]
        ad = m.animation_data
        if ad and ad.action:
            m.animation_data_clear()
        m.hide_render = m.hide_viewport = False
    elif kind == "shift":
        for r in rigs:
            r.delta_location.x = 0.02
    elif kind == "forearm":
        for r in rigs:
            c = r.pose.bones["relbow-rwrist"].constraints.new("LIMIT_SCALE")
            c.use_max_y, c.max_y = True, 0.5
            c.owner_space = "LOCAL"
    elif kind == "hide":
        for o in rigs + meshes:
            ad = o.animation_data
            for owner, fc in fcurves(ad.action if ad else None):
                if fc.data_path in ("hide_render", "hide_viewport"):
                    owner.remove(fc)
            o.hide_render = o.hide_viewport = True
    elif kind == "depth":
        for m in cloth:
            mod = m.modifiers.new("sabotage", "DISPLACE")
            mod.direction, mod.space = "Y", "GLOBAL"
            mod.strength, mod.mid_level = -0.38, 0.0
    elif kind == "nopass":
        for m in cloth:
            for x in m.data.materials:
                x.pass_index = 0
    elif kind in ("face", "noface", "twofaces", "faceview"):
        scene = bpy.context.scene
        for name in sorted({r["pam_figure"] for r in rigs}):
            head = bpy.data.objects.new(f"{name}.head", None)
            scene.collection.objects.link(head)
            shape = bpy.data.collections.new(f"{name}.face.parts")
            for n in range(2 if kind == "twofaces" else 1):
                follow = bpy.data.objects.new(f"overlay.{n}.face", None)
                scene.collection.objects.link(follow)
                c = follow.constraints.new("COPY_LOCATION")
                c.target = head
                face = bpy.data.objects.new(f"overlay.{n}.face.shape", None)
                scene.collection.objects.link(face)
                face.parent = follow
                face.instance_type = "COLLECTION"
                face.instance_collection = shape
                face.hide_render = face.hide_viewport = kind == "noface"
                if kind == "faceview":
                    face.hide_viewport = True
    else:
        raise SystemExit("unknown kind " + kind)
    bpy.ops.wm.save_as_mainfile(filepath=dst)


if __name__ == "__main__":
    main(sys.argv)
