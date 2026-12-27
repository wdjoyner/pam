"""Stage 12c: put a plain turning Isaac into a built film scene, twice.

    python turn_study.py SCENE.trace.json SCENE.blend OUT.blend [who]

SCENE.blend is a build of trace2blender.py.  Today's figure is hidden with
its clothes; the scene, the barbell and everybody else stay.  Two bodies
are added: "<who>.body" really turns, "<who>.switch" is the same body shown
in the nearest of three views.  OUT.json has the numbers of the report.
"""
import json
import math
import os
import sys

import bpy
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
sys.path.insert(0, REPO)
import trace2blender as t2b                                     # noqa: E402
from library.blender.human import plain                         # noqa: E402


def hide_today(who):
    """Hide the rigid figure and what it wears."""
    n = 0
    objs = list(bpy.data.collections[who].objects)
    objs += [o for o in bpy.data.objects
             if o.name.startswith((f"prop.{who}_", f"{who}_"))]
    for o in objs:
        if o.type in ("MESH", "CURVE", "FONT"):
            if o.animation_data:
                for fc in t2b._id_fcurves(o):
                    if fc.data_path in ("hide_render", "hide_viewport"):
                        fc.mute = True
            o.hide_render = o.hide_viewport = True
            n += 1
    return n


def hand_depths(who, frames):
    """{"l", "r": (depth, weight)} where today's build brings a hand
    forward to the barbell."""
    out = {}
    for k in ("l", "r"):
        e = bpy.data.objects[f"{who}.{k}wrist"]
        y = np.full(len(frames), float(e.location[1]))
        for fc in t2b._id_fcurves(e):
            if fc.data_path == "location" and fc.array_index == 1:
                y = np.array([fc.evaluate(float(b)) for b in frames])
        out[k] = (y, np.clip(np.abs(y) / 0.25, 0, 1))
    return out


def main(trace, blend, out, who="isaac"):
    T = t2b.load_trace(trace)
    rates, opt = t2b.load_rates(T), t2b.Options()
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))
    sc = bpy.context.scene
    hidden = hide_today(who)
    frames = np.arange(1, sc.frame_end + 1)
    floor = t2b.floor_schedule(T) or [(0.0, t2b.ground_level(T))]

    def ground(b):
        """The film's floor on Blender frame *b*."""
        z = [g for t, g in floor if t <= (b - 1) / 30.0 + 1e-6]
        return (z[-1] if z else floor[0][1]) - t2b.LIMB_R * 0.6

    colors = {k: t2b.material(bpy, f"plain_{k}", t2b.hex_rgba(v),
                              roughness=0.85)
              for k, v in (("skin", "#B07D48"), ("cloth", "#B32020"))}
    rep = {"hidden": hidden, "frames": len(frames)}
    data = {}
    for turns in ("body", "switch"):
        obj, mesh, r = plain.add_person(
            bpy, sc, T, opt, who,
            lambda n, f: t2b.sample_character(n, T, rates, opt, f),
            (t2b._fcurve, t2b.write_fcurve, t2b.key_visibility), turns,
            hand_depths(who, frames), ground, colors)
        data[turns] = r
        rep[turns] = {"stretch": {k: [int(((v < .85) | (v > 1.15)).sum()),
                                      round(float(v.min()), 3),
                                      round(float(v.max()), 3)]
                                  for k, v in r["stretch"].items()}}
    np.savez_compressed(os.path.splitext(out)[0] + ".npz", **{
        f"{t}_{k}": r[k] for t, r in data.items()
        for k in ("yaw", "about", "breadth")},
        **{f"{t}_P_{j}": v for t, r in data.items()
           for j, v in r["space"].items()},
        **{f"{t}_L_{j}": v for t, r in data.items()
           for j, v in r["stretch"].items()},
        traced=data["body"]["traced"], scale=data["body"]["scale"])
    json.dump(rep, open(os.path.splitext(out)[0] + ".json", "w"), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out))
    print(json.dumps(rep)[:1500])


if __name__ == "__main__":
    main(*sys.argv[1:])
