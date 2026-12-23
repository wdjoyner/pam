"""
Probe a built .blend for floating names (Milestone 11a): for every
"name_intro" overlay that trace2blender.py built, where it sits from
the head it rides on, on the frames asked for.

    python tests/blender_name_probe.py scene.blend out.json F1,F2,...

Writes {"names": {object name: {frame: [dx, dy, dz]}}}: the overlay's
world position less its head's (x across, y toward the back, z up).
"""
import json
import sys

import bpy


def main(argv):
    blend, out, frames = argv[0], argv[1], [int(f) for f in argv[2].split(",")]
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    names = {}
    for o in bpy.data.objects:
        if not o.name.endswith(".name_intro") or not o.constraints:
            continue
        head = o.constraints[0].target
        vals = {}
        for f in frames:
            sc.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get()
            a = o.evaluated_get(dg).matrix_world.translation
            b = head.evaluated_get(dg).matrix_world.translation
            vals[f] = [round(a[i] - b[i], 4) for i in range(3)]
        names[o.name] = vals
    json.dump({"names": names}, open(out, "w"), indent=1)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv \
        else sys.argv[1:]
    main(argv)
