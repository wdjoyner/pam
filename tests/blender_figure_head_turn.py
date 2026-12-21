"""Check the 10g arrival in the saved Scene 1 film, including direct seeks."""

import sys
from pathlib import Path

import bpy


def sample(scene, frame):
    scene.frame_set(frame)
    faces = [
        o
        for o in scene.objects
        if o.name.endswith(".face.shape")
        and any(
            c.type == "COPY_LOCATION" and c.target == scene.objects["eve.head"]
            for c in o.parent.constraints
        )
    ]
    shown = [o for o in faces if not o.hide_render]
    assert shown == [o for o in faces if not o.hide_viewport], frame
    (face,) = shown
    parts = face.instance_collection.objects
    (nose,) = [o for o in parts if ".head.nose" in o.name]
    x = (face.matrix_world @ nose.matrix_world).translation.x
    eyes = []
    for obj in parts:
        if len(obj.material_slots) < 6:
            continue
        points = [
            face.matrix_world @ obj.matrix_world @ obj.data.vertices[i].co
            for p in obj.data.polygons
            if p.material_index == 3
            for i in p.vertices
        ]
        if points and min(p.y for p in points) < -0.4:
            eyes.append(sum(p.x for p in points) / len(points))
    return face.name, x, sorted(eyes)


def check(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    rows = {f: sample(scene, f) for f in range(994, 1021)}
    for f in (1011, 994, 1019, 1007, 995, 1020, 1005):
        assert sample(scene, f) == rows[f], f
    assert rows[994][0].startswith("overlay.")
    assert rows[1020][0].startswith("overlay.")
    assert rows[994][0] != rows[1020][0]
    assert rows[995][1] > 2.95 and rows[1019][1] < 2.05
    for f in range(995, 1020):
        name, x, eyes = rows[f]
        assert name.startswith("eve.turn."), f
        assert abs(x - rows[f - 1][1]) < 0.13, f
        assert eyes and all(abs(eye - 2.5) < 0.55 for eye in eyes), f
    _, nose, (left, right) = rows[1007]
    assert left < nose < right and abs(nose - 2.5) < 0.02


if __name__ == "__main__":
    check(Path(sys.argv[-1]).resolve())
