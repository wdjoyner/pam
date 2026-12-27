"""Stage 12e: measure the finished people in a built scene.

    python measure.py SCENE.trace.json SCENE.blend [step]

SCENE.blend is a build with --people.  Everything is read back from the
saved file, on every *step*-th Blender frame (default 10).  Prints JSON:

joints   the most a bone's head is from its traced joint, seen level
floor    the lowest sole of a foot whose ankle PAM has on the ground
through  frames and points where skin that belongs under cloth is seen,
         from the film's camera and from 35 degrees to either side
crossing pairs of faces of the two people that cross, by frame
seek     the largest difference when frames are read backward
"""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
sys.path.insert(0, REPO)
import trace2blender as t2b                                     # noqa: E402
import trace_replay                                             # noqa: E402

HEADS = {"lshoulder": "lshoulder-lelbow", "rshoulder": "rshoulder-relbow",
         "lelbow": "lelbow-lwrist", "relbow": "relbow-rwrist",
         "lhip": "lhip-lknee", "rhip": "rhip-rknee",
         "lknee": "lknee-lankle", "rknee": "rknee-rankle",
         "lankle": "lfoot", "rankle": "rfoot", "head": "skull",
         "neck": "neck-head", "lwrist": "lhand", "rwrist": "rhand"}


def points(ob, deps):
    ev = ob.evaluated_get(deps)
    me = ev.to_mesh()
    co = np.empty(3 * len(me.vertices))
    me.vertices.foreach_get("co", co)
    M = np.array(ev.matrix_world)
    ev.to_mesh_clear()
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


class Body:
    """A finished body: which of its skin belongs under its cloth."""

    def __init__(self, who):
        self.who = who
        self.rig = bpy.data.objects[f"{who}.person"]
        self.ob = bpy.data.objects[f"{who}.person.body"]
        me = self.ob.data
        names = [m.name.split(".")[-1].split("_")[0]
                 for m in me.materials]
        self.faces = [tuple(p.vertices) for p in me.polygons]
        self.color = [names[p.material_index] for p in me.polygons]
        rest = np.array([v.co for v in me.vertices])
        group = {g.index: g.name for g in self.ob.vertex_groups}
        main = [group[max(v.groups, key=lambda g: g.weight).group]
                for v in me.vertices]
        cloth = np.unique([i for f, c in zip(self.faces, self.color)
                           if c == "cloth" for i in f])
        skin = np.unique([i for f, c in zip(self.faces, self.color)
                          if c == "skin" for i in f])
        hem = rest[cloth][:, 2].min()
        sleeves = [i for i in cloth if "elbow-" in main[i]]
        self.under = [i for i in skin if ("hip-" in main[i]
                                          and rest[i, 2] > hem + 0.10)]
        if sleeves:                         # and the arm above the cuff
            cuff = rest[sleeves][:, 2].min()
            self.under += [i for i in skin if ("shoulder-" in main[i]
                                               or "elbow-" in main[i])
                           and rest[i, 2] > cuff + 0.10]
        self.under = np.array(self.under[::3])
        self.arm = [main[i][0] if "elbow-" in main[i] else ""
                    for i in self.under]
        self.feet = {k: np.array([i for i, m in enumerate(main)
                                  if m == k + "foot"]) for k in "lr"}


def seen_through(b, P, tree, along):
    """How many of the covered skin points can be seen.  *along*: which
    way each forearm points; one looks into the cuff of an arm that points
    at the camera, and that is not counted."""
    n = 0
    for yaw in (0, 35, -35):
        a, t = math.radians(yaw), math.radians(8)
        d = Vector((math.sin(a) * math.cos(t), -math.cos(a) * math.cos(t),
                    math.sin(t)))
        for i, arm in zip(b.under, b.arm):
            if arm and d @ along[arm] > 0.35:
                continue
            hit = tree.ray_cast(Vector(P[i]) + d * 0.004, d, 4.0)
            n += hit[0] is None
    return n


def main(trace, blend, step=10):
    T = t2b.load_trace(trace)
    R = trace_replay.Replay(T)
    rates, opt = t2b.load_rates(T), t2b.Options()
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))
    sc = bpy.context.scene
    who = [n for n in ("isaac", "abraham")
           if f"{n}.person" in bpy.data.objects]
    frames = list(range(1, sc.frame_end + 1, int(step)))
    X = {n: t2b.sample_character(n, T, rates, opt, np.array(frames))
         for n in who}
    B = {n: Body(n) for n in who}
    sched = t2b.floor_schedule(T) or [(0.0, t2b.ground_level(T))]
    out = {n: {"joints": 0.0, "floor": [9.0, 0], "through": {},
               "frames": 0} for n in who}
    crossing, first = {}, {}
    for k, f in enumerate(frames):
        sc.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        trees = {}
        for n in who:
            if R.figure_opacity(n, (f - 1) // 2) < 0.01:
                continue
            b, o = B[n], out[n]
            o["frames"] += 1
            ev = b.rig.evaluated_get(deps)
            js = T["cast"][n]["joints"]
            for j, bone in HEADS.items():
                p = ev.matrix_world @ ev.pose.bones[bone].head
                x, z = X[n][k][js.index(j)]
                o["joints"] = max(o["joints"], math.hypot(p.x - x, p.z - z))
            P = points(b.ob, deps)
            if k % 9 == 0:
                first[n, f] = P[::50]
            for q in "lr":
                z = X[n][k][js.index(q + "ankle")][1]
                g = min((q[1] for q in sched), key=lambda v: abs(v - z))
                if abs(z - g) < 0.004:
                    low = float(P[b.feet[q]][:, 2].min()) - (
                        g - t2b.LIMB_R * 0.6)
                    o["floor"] = [round(min(o["floor"][0], low), 4),
                                  round(max(o["floor"][1], low), 4)]
            tree = BVHTree.FromPolygons([Vector(p) for p in P], b.faces)
            along = {}
            for q in "lr":
                pb = ev.pose.bones[f"{q}elbow-{q}wrist"]
                along[q] = (ev.matrix_world.to_3x3()
                            @ (pb.tail - pb.head)).normalized()
            seen = seen_through(b, P, tree, along)
            if seen:
                o["through"][f] = seen
            trees[n] = tree
        if len(trees) == 2:
            c = len(trees[who[0]].overlap(trees[who[1]]))
            if c:
                crossing[f] = c
    back = 0.0
    for n, f in sorted(first, key=lambda q: -q[1]):
        sc.frame_set(f)
        P = points(B[n].ob, bpy.context.evaluated_depsgraph_get())[::50]
        back = max(back, float(np.abs(P - first[n, f]).max()))
    for n in who:
        o = out[n]
        o["joints"] = round(o["joints"], 5)
        o["covered points"] = 3 * len(B[n].under)
    print("MEASURED", json.dumps({"people": out, "crossing": crossing,
                                  "seek": round(back, 7)}))


if __name__ == "__main__":
    main(*sys.argv[1:])
