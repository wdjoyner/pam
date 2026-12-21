"""Compare rigid and skinned body crossings around the desk (Review C).

Counts body triangles only. Excludes faces, rigid accessories and C2 curves.
Report a baseline rather than assuming a single collision is inherited.
"""
import json
from pathlib import Path
import sys

import bpy
from blender_skin_probe import Shape


def meshes(scene, actor, rigid):
    if rigid:
        for obj in scene.objects:
            if obj.type != "MESH" or not obj.name.startswith(actor+"."):
                continue
            part = obj.name.split(".", 1)[1]
            if part == "chest" or ("-" in part and "head" not in part) or (
                    part.endswith(".ball") and part not in
                    {"head.ball", "neck.ball", "lwrist.ball", "rwrist.ball"}):
                yield obj
    else:
        for rig in scene.objects:
            if rig.type == "ARMATURE" and rig.name.startswith(actor+"_facing_"):
                yield from rig.children


def crossings(path, rigid):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    groups = [list(meshes(scene, actor, rigid)) for actor in ("adam", "eve")]
    assert all(groups)
    hits = {}
    for frame in range(761, 1041):
        scene.frame_set(frame)
        if not rigid:
            for anchor in scene.objects:
                if anchor.name.endswith(".face") and any(
                        c.type == "COPY_LOCATION" and c.target == scene.objects["eve.head"]
                        for c in anchor.constraints):
                    assert abs(anchor.matrix_world.translation.y -
                               scene.objects["eve.head"].matrix_world.translation.y) < .002, frame
        graph = bpy.context.evaluated_depsgraph_get()
        left, right = [[Shape(o, graph) for o in group if not o.hide_render]
                       for group in groups]
        pairs = [a.obj.name+" / "+b.obj.name for a in left for b in right
                 if a.tree.overlap(b.tree)]
        if pairs:
            hits[frame] = pairs
    return hits


if __name__ == "__main__":
    out = Path(sys.argv[-1]).resolve()
    control = crossings(out/"control.blend", True)
    paint = crossings(out/"paint.blend", False)
    (out/"walk.json").write_text(json.dumps(dict(
        control=control, paint=paint, added=sorted(paint.keys()-control.keys())), indent=2))
    assert control, "Expected a rigid crossing in the Scene 1 control"
    assert not paint, sorted(paint)
