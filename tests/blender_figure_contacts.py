"""Measure Scene 1 staging on the saved full cast, including rigid accessories."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np


def vertices(obj):
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return np.array([tuple(evaluated.matrix_world @ v.co) for v in evaluated.data.vertices])


def measure(scene, frame):
    scene.frame_set(1 + frame * 2)
    objects = scene.objects
    floor = objects["Floor"].matrix_world.translation.z
    chair = next(o for o in objects if o.name.endswith(".seat") and not o.hide_render)
    seat = vertices(chair)
    lo, hi = seat.min(0), seat.max(0)
    pants = next(o for o in objects if o.name.startswith("adam_facing_")
                 and o.name.endswith("_trousers") and not o.hide_render)
    rig = pants.parent
    hip = rig.matrix_world @ rig.pose.bones["pelvis-torso"].head
    cloth = vertices(pants)
    above = ((cloth[:, :2] >= lo[:2]) & (cloth[:, :2] <= hi[:2])).all(1)
    close = np.linalg.norm(cloth - np.array(hip), axis=1) < .45 * rig.scale.z
    supported = cloth[above & close]
    wrist = objects["adam.rwrist"].matrix_world.translation
    # The hand changes constraint when the button goes down and comes up,
    # so the mouse carries one marker for each. Measure to the nearest.
    mouse = objects["contact.adam_on_mouse"].parent
    marks = [o for o in objects if o.name.startswith("contact.") and o.parent == mouse]
    held = min(marks, key=lambda o: (o.matrix_world.translation - wrist).length)
    target = held.matrix_world.translation
    return dict(pam=frame, floor=floor, seat_top=hi[2], seat_height=hi[2]-floor,
                hip_z=hip.z, contact=held.name, mouse_z=mouse.matrix_world.translation.z,
                wrist_z=wrist.z, seat_gap=min(supported[:, 2])-hi[2] if len(supported) else None,
                sole_gap={o.name: vertices(o)[:, 2].min()-floor for o in objects
                          if o.name.endswith(("lshoe", "rshoe")) and not o.hide_render},
                palm_minus_mouse=list(objects["adam.rwrist.ball"].matrix_world.translation-target),
                wrist_minus_mouse=list(wrist-target),
                pointing_wrist=list(objects["eve.rwrist"].matrix_world.translation))


if __name__ == "__main__":
    path = Path(sys.argv[-1]).resolve()
    bpy.ops.wm.open_mainfile(filepath=str(path))
    rows = [measure(bpy.context.scene, f)
            for f in (0, 22, 31, 120, 122, 124, 125, 126, 128, 141, 148, 149, 228, 343)]
    path.with_suffix(".contacts.json").write_text(json.dumps(rows, indent=2)+"\n")
    for row in rows:
        for side in "lr":
            assert abs(row["sole_gap"]["adam."+side+"shoe"]) < .002, row
        if row["pam"] >= 22:
            assert 0 <= row["seat_gap"] < .01, row
        if row["pam"] >= 31:
            x, _, z = row["wrist_minus_mouse"]
            assert np.hypot(x, z) < .002, row
    if "contact.adam_drag" in bpy.context.scene.objects:
        # The button goes down on 149: the hand presses, the mouse stays.
        up, down = (next(r for r in rows if r["pam"] == f) for f in (148, 149))
        assert up["contact"] == "contact.adam_on_mouse", up
        assert down["contact"] == "contact.adam_drag", down
        assert abs(down["mouse_z"] - up["mouse_z"]) < 1e-6, (up, down)
        assert .05 < up["wrist_z"] - down["wrist_z"] < .08, (up, down)
