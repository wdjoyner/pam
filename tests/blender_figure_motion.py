"""Evaluate the sleeve, palm and seated floor contacts on every Blender frame."""
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def sweep(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    objects = scene.objects
    report = dict(frames=0, eve_frames=0, self_hits=[], layers=[], floor=0., palm=0.)
    faces = {}
    for f in range(scene.frame_start, scene.frame_end+1):
        scene.frame_set(f)
        graph = bpy.context.evaluated_depsgraph_get()
        report["frames"] += 1
        for side in "lr":
            shoe = objects["adam."+side+"shoe"]
            sole = min((shoe.matrix_world @ Vector(v)).z for v in shoe.bound_box)
            report["floor"] = max(report["floor"], objects["Floor"].location.z-sole)
        for variant in ("right", "left"):
            rig = objects["eve_facing_"+variant]
            if rig.hide_render:
                continue
            report["eve_frames"] += 1
            shells = []
            for layer in ("rskin", "rsleeve"):
                obj = objects[rig.name+"_"+layer]
                if obj.name not in faces:
                    faces[obj.name] = [set(p.vertices) for p in obj.data.polygons]
                polygons = faces[obj.name]
                tree = BVHTree.FromObject(obj, graph)
                shells.append(tree)
                if any(i < j and polygons[i].isdisjoint(polygons[j])
                       for i, j in tree.overlap(tree)):
                    report["self_hits"].append((f, layer))
                if layer == "rskin":
                    mesh = obj.evaluated_get(graph).data
                    ring = [mesh.vertices[i].co for i in mesh.polygons[-1].vertices]
                    end = obj.matrix_world @ (sum(ring, Vector())/len(ring))
                    palm = objects["eve.rwrist.ball"].matrix_world.translation
                    report["palm"] = max(report["palm"], (end-palm).length)
            if shells[0].overlap(shells[1]):
                report["layers"].append(f)
    path.with_suffix(".motion.json").write_text(json.dumps(report, indent=2)+"\n")
    print(report)
    assert report["eve_frames"] and not report["self_hits"] and not report["layers"]
    assert report["floor"] < .002 and report["palm"] < .002


if __name__ == "__main__":
    sweep(Path(sys.argv[-1]).resolve())
