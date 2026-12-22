"""Check crown and temple coverage on every saved Scene 1 face variant."""
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def check_opening(scene):
    """Both entrances must use the first profile, even on a direct seek."""
    faces = [o for o in scene.objects if o.name.endswith(".face.shape")
             and o.instance_collection]
    scene.frame_set(25)
    profiles = {o.parent.constraints[0].target.name: o for o in faces
                if not o.hide_render}
    assert set(profiles) == {"adam.head", "eve.head"}
    for frame in (13, 1, 25, 12, 24, *range(1, 26)):
        scene.frame_set(frame)
        expected = {profiles["adam.head"]}
        if frame >= 13:
            expected.add(profiles["eve.head"])
        for flag in ("hide_render", "hide_viewport"):
            assert {o for o in faces if not getattr(o, flag)} == expected, (frame, flag)


def check(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    check_opening(bpy.context.scene)
    heads = [o for o in bpy.data.objects if o.name.startswith("shape.")
             and o.name.endswith(".head")]
    assert len(heads) == 9, len(heads)
    for head in heads:
        face = bpy.data.objects[head.name.removesuffix(".head")]
        hair = bpy.data.objects[face.name + ".hair"]
        assert hair.users_collection == head.users_collection
        assert hair.location == head.location
        assert hair.data.materials[0] not in list(face.data.materials)
        # The eye lies in front of the ear on both mirrored profiles.
        iris = next(i for i, m in enumerate(face.data.materials)
                    if m.name in ("lit #3A2412", "lit #2F5A3A"))
        eye = next(p.center.x for p in face.data.polygons if p.material_index == iris)
        forward = 1 if eye > head.location.x else -1
        trees = [BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices],
                                      [tuple(p.vertices) for p in o.data.polygons])
                 for o in (hair, head)]
        for label in ("nose", "ear"):
            feature = bpy.data.objects[head.name+"."+label]
            assert feature.users_collection == head.users_collection
            surface = BVHTree.FromPolygons(
                [feature.matrix_world @ v.co for v in feature.data.vertices],
                [tuple(p.vertices) for p in feature.data.polygons])
            assert surface.overlap(trees[1]), feature.name
        count = 0
        for i in range(-19, 20):
            for j in range(-4, 20):
                x, z = i/20, j/20
                if x*x + z*z >= .96:
                    continue
                if z < .85 and not (x < -.72 and z >= 0):
                    continue
                ray = head.location + Vector((forward*x*head.scale.x, -2, z*head.scale.z))
                distances = [tree.ray_cast(ray, Vector((0, 1, 0)))[3] for tree in trees]
                assert None not in distances and distances[0] < distances[1], (
                    head.name, x, z, distances)
                count += 1
        print(head.name, count, "covered rays")


if __name__ == "__main__":
    check(Path(sys.argv[-1]).resolve())
