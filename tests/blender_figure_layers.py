"""Localize 10e camera flags without changing or suppressing the full probe."""
from pathlib import Path
import json
import sys

import bpy
from blender_skin_probe import Shape, excluded_faces, leaks, DIRECTIONS


def check_weights(rig):
    for mesh in rig.children:
        groups = {g.index for g in mesh.vertex_groups if g.name in rig.data.bones}
        for vertex in mesh.data.vertices:
            weights = [g.weight for g in vertex.groups if g.group in groups]
            assert 1 <= len(weights) <= 4 and abs(sum(weights)-1) <= 1e-5, mesh.name
        assert mesh.modifiers[0].object == rig
        assert not mesh.modifiers[0].use_deform_preserve_volume


def check_pair(rig, skin, cloth):
    graph = bpy.context.evaluated_depsgraph_get()
    a, b = [bpy.data.objects[rig.name+"_"+part] for part in (skin, cloth)]
    return leaks([Shape(a, graph)], [Shape(b, graph)], [excluded_faces(a)],
                 [excluded_faces(b)], rig.scale.z, DIRECTIONS["camera"])


def main(path, report):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    rigs = [o for o in scene.objects if o.type == "ARMATURE"]
    assert len(rigs) == 4
    for rig in rigs:
        check_weights(rig)
    rows = {}
    for sample in json.loads(report.read_text())["frames"]:
        f = sample["frame"]
        scene.frame_set(f)
        rows[f] = {rig.name: {cloth: check_pair(rig, skin, cloth) for skin, cloth in
                              (("rskin","rsleeve"), ("lskin","lsleeve"),
                               ("underbody","trousers"))}
                   for rig in rigs if not rig.hide_render}
    path.with_suffix(".layers.json").write_text(json.dumps(rows, indent=2)+"\n")
    assert not any(n for row in rows.values() for pair in row.values() for n in pair.values())


if __name__ == "__main__":
    main(*(Path(name).resolve() for name in sys.argv[-2:]))
