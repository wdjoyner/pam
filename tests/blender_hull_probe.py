"""
Where a garment's region hull is, inside a built .blend, on given
frames (Phase C3a).  Used by test_wardrobe_c3a.py.

    python blender_hull_probe.py scene.blend "obj,obj" "f,f,..."

Prints one line: HULL {json} with, for every frame,

    {curve object: {"shown": bool, "fill": its fill mode, "depth": its
     extrusion, "points": [[x, z], ...]}}: the corners of its outline in
    world coordinates (the figures' plane), as Blender evaluates them
"""
import json
import sys

import bpy
from mathutils import Vector


def main(blend, names, frames):
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    obs = [bpy.data.objects[n] for n in names.split(",") if n]
    out = {}
    for f in [int(x) for x in frames.split(",") if x]:
        sc.frame_set(f)
        row = {}
        for ob in obs:
            sp = ob.data.splines[0]
            M = ob.matrix_world
            ws = [M @ Vector(tuple(q.co)[:3]) for q in sp.points]
            row[ob.name] = {
                "shown": not ob.hide_render,
                "fill": ob.data.fill_mode,
                "depth": round(ob.data.extrude, 5),
                "cyclic": bool(sp.use_cyclic_u),
                "points": [[round(w.x, 5), round(w.z, 5)] for w in ws]}
        out[str(f)] = row
    print("HULL " + json.dumps(out))


if __name__ == "__main__":
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    main(*argv)
