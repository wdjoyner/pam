"""Stage 12g: measure the riders in a built scene.

    python measure.py SCENE.trace.json SCENE.blend [step]

For everybody who rides, on every *step*-th Blender frame (default 6) of the
ride, and on every frame while he gets on or off.  Read back from the file:

riding   frames looked at while he sits, and of those the frames on which his
         body's surface crosses hers, with the most points of his inside her
         and how deep the deepest is
moving   the same while he gets on or off, frame by frame
joints   the most a leg's joint is from the trace, seen level
legs     longest and shortest thigh and shin, over their length
"""
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
sys.path.insert(0, REPO)
import trace2blender as t2b                                     # noqa: E402
from library.blender.human import astride                       # noqa: E402

JOINTS = {"lhip": "lhip-lknee", "rhip": "rhip-rknee",
          "lknee": "lknee-lankle", "rknee": "rknee-rankle",
          "lankle": "lfoot", "rankle": "rfoot"}


def inside(P, tree, near):
    """How deep each point of *P* (those within *near* of her) is in her:
    inside when most of five rays cross her surface an odd number of times."""
    out = np.zeros(len(P))
    rays = [Vector(v).normalized() for v in (
        (.1, 1, .05), (.1, -1, .07), (.05, .1, 1), (1, .13, .2),
        (-1, .2, .11))]
    for i, p in enumerate(P):
        p = Vector(p)
        c = tree.find_nearest(p, near)
        if c[0] is None:
            continue
        odd = 0
        for d in rays:
            o, n = p.copy(), 0
            while n < 40:
                h = tree.ray_cast(o, d)
                if h[0] is None:
                    break
                n += 1
                o = h[0] + d * 1e-5
            odd += n % 2
        if odd >= 4:
            out[i] = c[3]
    return out


def main(trace, blend, step=6):
    T = t2b.load_trace(trace)
    rates, opt = t2b.load_rates(T), t2b.Options()
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))
    sc = bpy.context.scene
    frames = np.arange(1, sc.frame_end + 1)
    out = {}
    for name in T["cast"]:
        body = bpy.data.objects.get(f"{name}.person.body")
        w = astride.weight(T, name, frames, opt.fps)
        if body is None or not w.any():
            continue
        on = next(c["target"] for c in T["constraints"]
                  if c.get("who") == name and c.get("target")
                  and c["type"] == "root_lock")
        beast = bpy.data.objects[f"{on}.quad.proxy"]
        rig = bpy.data.objects[f"{name}.person"]
        X = t2b.sample_character(name, T, rates, opt, frames)
        js = T["cast"][name]["joints"]
        o = out[name] = {"riding": [0, 0, 0, 0.0], "moving": {},
                         "joints": 0.0, "legs": [9.0, 0.0]}
        full = np.flatnonzero(w > .999)
        part = np.flatnonzero((w > 0) & (w <= .999))
        for i in list(full[::int(step)]) + list(part):
            sc.frame_set(int(frames[i]))
            deps = bpy.context.evaluated_depsgraph_get()
            P, faces = astride._points(body, deps)
            Q, qf = astride._points(beast, deps)
            hers = BVHTree.FromPolygons([tuple(q) for q in Q], qf)
            his = BVHTree.FromPolygons([tuple(p) for p in P], faces)
            pairs = len(his.overlap(hers))
            deep = inside(P[::3], hers, .35) if pairs else np.zeros(1)
            row = [int((deep > .002).sum()), round(float(deep.max()), 3)]
            ev = rig.evaluated_get(deps)
            H = {j: ev.matrix_world @ ev.pose.bones[b].head
                 for j, b in JOINTS.items()}
            if w[i] > .999:
                r = o["riding"]
                r[0] += 1
                r[1] += row[0] > 0
                r[2], r[3] = max(r[2], row[0]), max(r[3], row[1])
                for j, h in H.items():
                    x, z = X[i][js.index(j)]
                    o["joints"] = max(o["joints"], float(np.hypot(
                        h.x - x, h.z - z)))
                for k in "lr":
                    for a in ("hip-?knee", "knee-?ankle"):
                        v = float(ev.pose.bones[k + a.replace("?", k)
                                                ].scale[1])
                        o["legs"] = [min(o["legs"][0], v),
                                     max(o["legs"][1], v)]
            elif row[0]:
                o["moving"][int(frames[i])] = row
        o["getting on or off"] = len(part)
    print("MEASURED " + json.dumps(out, default=lambda v: round(float(v), 4)))


if __name__ == "__main__":
    main(*sys.argv[1:4])
