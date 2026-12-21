"""Check the 10g arrival in the saved Scene 1 film, including direct seeks."""

import math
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
    brow = []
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
            transform = face.matrix_world @ obj.matrix_world
            stroke = []
            for poly in obj.data.polygons:
                if poly.material_index == 4:
                    for i in poly.vertices:
                        point = transform @ obj.data.vertices[i].co
                        stroke.append((point.x, point.z))
            if face.name.startswith("eve.turn."):
                center = sum(x for x, _ in stroke) / len(stroke)
                assert abs(center - eyes[-1]) < 0.04, frame
            brow.extend(stroke)
    return face.name, x, sorted(eyes), sorted(set(brow))


def check(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    scene = bpy.context.scene
    keys = sorted(
        int(o.name.split(".")[2])
        for o in scene.objects
        if o.name.startswith("eve.turn.") and o.name.endswith(".face.shape")
    )
    first, last = keys[0], keys[-1]
    mid = (first + last) // 2
    assert keys == list(range(first, last + 1))
    assert last - first == round(0.8 * scene.render.fps)
    rows = {f: sample(scene, f) for f in range(first - 1, last + 2)}
    for f in (mid + 4, first - 1, last, mid, first, last + 1, mid - 2):
        assert sample(scene, f) == rows[f], f
    assert rows[first - 1][0].startswith("overlay.")
    assert rows[last + 1][0].startswith("overlay.")
    assert rows[first - 1][0] != rows[last + 1][0]
    _, nose, (left, right), _ = rows[mid]
    assert left < nose < right and abs((left + right) / 2 - nose) < 0.02
    assert rows[first][1] > nose + 0.45 and rows[last][1] < nose - 0.45
    for f in keys:
        name, x, eyes, _ = rows[f]
        assert name.startswith("eve.turn."), f
        assert abs(x - rows[f - 1][1]) < 0.13, f
        assert eyes and all(abs(eye - nose) < 0.55 for eye in eyes), f

    # Compare the full projected brow, including its bend and thickness.
    # A center-only test misses the V flattening on the handoff.

    before, after = rows[last][3], rows[last + 1][3]
    assert before and after
    error = max(
        min(math.dist(a, b) for b in dst)
        for src, dst in ((before, after), (after, before))
        for a in src
    )
    print("Brow handoff", last, last + 1, error)
    assert error < 0.001, error


if __name__ == "__main__":
    check(Path(sys.argv[-1]).resolve())
