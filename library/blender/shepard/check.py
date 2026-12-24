"""Check finished geometry at selected Blender frames, including shuffled seeks."""

import argparse
import json
from pathlib import Path

import bpy
import numpy as np


def check(blend, frames):
    bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()))
    sc = bpy.context.scene
    skin = sc.objects["shepard.quad.proxy"]
    arm = sc.objects["shepard.quad"]
    drop = arm["support_drop"]
    result = {"sole": 0.0, "under": 0.0, "seek": 0.0, "frames": frames}
    previous = {}
    for f in frames + frames[::2] + frames[1::2]:
        sc.frame_set(f)
        assert not skin.hide_render and not skin.hide_viewport
        dg = bpy.context.evaluated_depsgraph_get()
        obj = skin.evaluated_get(dg)
        bones = arm.evaluated_get(dg).pose.bones
        coords = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
        obj.data.vertices.foreach_get("co", coords)
        xyz = coords.reshape(-1, 3)
        assert np.isfinite(xyz).all()
        if f in previous:
            result["seek"] = max(result["seek"], float(abs(xyz - previous[f]).max()))
        previous[f] = xyz
        floor = min(bones[paw].head.z for paw in skin["sole_indices"]) - drop
        below = float(floor - xyz[:, 2].min())
        if below > result["under"]:
            result.update(under=below, lowest_frame=f)
        for paw, i in skin["sole_indices"].items():
            patch = xyz[i : i + 4]
            target = np.array(bones[paw].head) - [0, 0, drop]
            error = np.linalg.norm(patch.mean(axis=0) - target)
            result["sole"] = max(result["sole"], float(error), float(np.ptp(patch[:, 2])))
    print(json.dumps(result), flush=True)
    if max(result["sole"], result["under"]) > 0.005 or result["seek"] > 0.0001:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blend", type=Path)
    parser.add_argument("frames", type=int, nargs="+")
    args = parser.parse_args()
    check(args.blend, args.frames)
