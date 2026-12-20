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
            the right wrist, and nothing else, off its trace.
"""
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from library.blender.human.armature import MATERIALS          # noqa: E402

SKIN = MATERIALS["MAT_SKIN"]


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
    else:
        raise SystemExit("unknown kind " + kind)
    bpy.ops.wm.save_as_mainfile(filepath=dst)


if __name__ == "__main__":
    main(sys.argv)
