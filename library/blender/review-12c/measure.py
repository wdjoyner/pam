"""Stage 12c: measure the two bodies in a file turn_study.py saved.

    python measure.py SCENE.trace.json OUT.blend SCENE.blend [who]

Reads the saved .blend, not the numbers it was built from: bone heads and
the deformed mesh, on every frame of every turn, and on a sample of the
rest.  SCENE.blend is today's build, for comparison.  Prints JSON.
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
import trace_replay                                             # noqa: E402

HEADS = {"lshoulder": "lshoulder-lelbow", "rshoulder": "rshoulder-relbow",
         "lelbow": "lelbow-lwrist", "relbow": "relbow-rwrist",
         "lhip": "lhip-lknee", "rhip": "rhip-rknee",
         "lknee": "lknee-lankle", "rknee": "rknee-rankle",
         "lankle": "lfoot", "rankle": "rfoot", "head": "skull",
         "neck": "neck-head"}


def turns_of(yaw):
    """[(first, last)] array indices of the runs where the body turns."""
    out = []
    for i in np.flatnonzero(np.abs(np.diff(yaw)) > 1.0):
        if out and i - out[-1][1] <= 1:
            out[-1][1] = i + 1
        else:
            out.append([i, i + 1])
    return out


def mesh_points(ob, deps):
    ev = ob.evaluated_get(deps)
    me = ev.to_mesh()
    co = np.empty(3 * len(me.vertices))
    me.vertices.foreach_get("co", co)
    M = np.array(ev.matrix_world)
    ev.to_mesh_clear()
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def main(trace, blend, today, who="isaac"):
    T = t2b.load_trace(trace)
    R = trace_replay.Replay(T)
    D = np.load(os.path.splitext(blend)[0] + ".npz")
    yaw, about = D["body_yaw"], D["body_about"]
    n = len(yaw)
    on = [R.figure_opacity(who, i // 2) > 0.01 for i in range(n)]
    runs = [r for r in turns_of(yaw) if on[r[0]] and on[r[1]]]
    turning = {i for a, b in runs for i in range(a, b + 1)}
    look = sorted(turning | {i for i in range(0, n, 10) if on[i]})
    joints = T["cast"][who]["joints"]
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))
    sc = bpy.context.scene
    floor = t2b.floor_schedule(T) or [(0.0, t2b.ground_level(T))]

    def ground(b):
        """The film's floor on Blender frame *b*."""
        z = [g for t, g in floor if t <= (b - 1) / 30.0 + 1e-6]
        return (z[-1] if z else floor[0][1]) - t2b.LIMB_R * 0.6

    out = {"frames shown": int(sum(on)), "turns": len(runs),
           "about-faces": int(sum(any(about[a:b + 1] > 0) for a, b in runs)),
           "frames looked at": len(look)}
    first = {}
    for kind in ("body", "switch"):
        rig = bpy.data.objects[f"{who}.{kind}"]
        mesh = bpy.data.objects[f"{who}.{kind}.body"]
        # the trunk: vertices of the cloth, for its breadth on the screen
        cloth = np.zeros(len(mesh.data.vertices), bool)
        for p in mesh.data.polygons:
            if p.material_index == 1:
                cloth[list(p.vertices)] = True
        feet = {k: np.array([any(g.group == mesh.vertex_groups[k + "foot"]
                                 .index and g.weight > 0.5 for g in v.groups)
                             for v in mesh.data.vertices]) for k in "lr"}
        worst, off, wide, low, jump, prev = 0.0, 0.0, {}, 9.0, 0.0, None
        for i in look:
            sc.frame_set(i + 1)
            deps = bpy.context.evaluated_depsgraph_get()
            ev = rig.evaluated_get(deps)
            for j, b in HEADS.items():
                p = ev.matrix_world @ ev.pose.bones[b].head
                e = math.hypot(p.x - D["traced"][i, joints.index(j), 0],
                               p.z - D["traced"][i, joints.index(j), 1])
                if kind == "body" and about[i] > 0:
                    off = max(off, e)
                else:
                    worst = max(worst, e)
            V = mesh_points(mesh, deps)
            if kind == "body" and i % 97 == 0:
                first[i] = V
            wide[i] = float(np.ptp(V[cloth][:, 0]))
            for k in "lr":
                low = min(low, float(V[feet[k]][:, 2].min()
                                     - ground(i + 1)))
            if prev and prev[0] == i - 1 and i in turning:
                jump = max(jump, float(np.linalg.norm(
                    V[cloth] - prev[1][cloth], axis=1).max()))
            prev = (i, V)
        y = D[f"{kind}_yaw"]
        out[kind] = {
            "joint off the trace, but in an about-face": round(worst, 5),
            "joint off the trace in an about-face": round(off, 3),
            "most the body turns in a frame, degrees":
                round(float(np.abs(np.diff(y)).max()), 1),
            "furthest a point of the trunk moves in a frame of a turn":
                round(jump, 3),
            "narrowest trunk in a turn": round(min(
                [wide[i] for i in turning] or [0]), 3),
            "lowest foot against the floor": round(low, 4)}
    seek = 0.0                                  # the same frames, backward
    mesh = bpy.data.objects[f"{who}.body.body"]
    for i in sorted(first, reverse=True):
        sc.frame_set(i + 1)
        V = mesh_points(mesh, bpy.context.evaluated_depsgraph_get())
        seek = max(seek, float(np.abs(V - first[i]).max()))
    out["reached out of order, largest difference"] = round(seek, 7)
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(today))
    sc, chest = bpy.context.scene, bpy.data.objects[f"{who}.chest"]
    w = []
    for i in sorted(turning):
        sc.frame_set(i + 1)
        w.append(float(np.ptp(mesh_points(
            chest, bpy.context.evaluated_depsgraph_get())[:, 0])))
    out["today: narrowest chest in a turn"] = round(min(w), 3) if w else None
    print("MEASURED", json.dumps(out))


if __name__ == "__main__":
    main(*sys.argv[1:])
