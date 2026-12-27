"""Stage 12f: measure the Balaam cast in a built scene.

    python measure.py SCENE.trace.json SCENE.blend [step]

Everything is read back from the saved file, on every *step*-th Blender
frame (default 20) that a person is seen.  Prints JSON, for each person:

joints   the most a bone's head is from its traced joint, seen level
floor    how far the lowest sole is from the floor, for a foot whose ankle
         PAM has on the ground (the most, either way)
hat      the widest gap between the head and the hat's lower edge, and how
         many points of hair are seen through a cap
napkin   how much of the open napkin's front is inside him (points)
deep     how far back the body goes; flat scenery is at 0.28
seek     the largest difference when frames are read backward
"crossing": frames on which the bodies of two people cross, in the picture.
"""
import json
import os
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
sys.path.insert(0, REPO)
import trace2blender as t2b                                     # noqa: E402
import trace_replay                                             # noqa: E402
from library.blender.human import people                        # noqa: E402

HEADS = {"lshoulder": "lshoulder-lelbow", "rshoulder": "rshoulder-relbow",
         "lelbow": "lelbow-lwrist", "relbow": "relbow-rwrist",
         "lhip": "lhip-lknee", "rhip": "rhip-rknee",
         "lknee": "lknee-lankle", "rknee": "rknee-rankle",
         "lankle": "lfoot", "rankle": "rfoot", "head": "skull",
         "neck": "neck-head", "lwrist": "lhand", "rwrist": "rhand"}
SWAP = {"l": "r", "r": "l"}


def points(ob, deps):
    ev = ob.evaluated_get(deps)
    me = ev.to_mesh()
    co = np.empty(3 * len(me.vertices))
    me.vertices.foreach_get("co", co)
    M = np.array(ev.matrix_world)
    ev.to_mesh_clear()
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def ids(ob, *parts):
    names = [m.name.split(".")[-1].split("_")[0] for m in ob.data.materials]
    return np.unique([i for p in ob.data.polygons
                      if names[p.material_index] in parts
                      for i in p.vertices])


def tree(ob, P):
    return BVHTree.FromPolygons([tuple(p) for p in P],
                                [tuple(f.vertices) for f in ob.data.polygons])


def main(trace, blend, step=20):
    T = t2b.load_trace(trace)
    R = trace_replay.Replay(T)
    rates, opt = t2b.load_rates(T), t2b.Options()
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))
    sc = bpy.context.scene
    cast = [(n, w) for n, w in people.names_of(T, "auto")
            if f"{n}.person" in bpy.data.objects]
    frames = list(range(1, sc.frame_end + 1, int(step)))
    X = {n: t2b.sample_character(n, T, rates, opt, np.array(frames))
         for n, _ in cast}
    obs = bpy.data.objects
    floors = sorted({g for _, g in (t2b.floor_schedule(T) or [])
                     if g is not None}) or [t2b.ground_level(T)]
    out = {n: {"frames": 0, "joints": 0.0, "floor": 0.0, "deep": -9.0}
           for n, _ in cast}
    crossing, first = {}, {}
    for k, f in enumerate(frames):
        on = [n for n, _ in cast if R.figure_opacity(
            n, int((f - 1) / 2 + 1e-6)) > 0.01]
        if not on:
            continue
        sc.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        trees = {}
        for n, w in cast:
            if n not in on:
                continue
            o, rig = out[n], obs[f"{n}.person"].evaluated_get(deps)
            o["frames"] += 1
            js = T["cast"][n]["joints"]
            behind = people.seen_from_behind(n, w)
            for j, bone in HEADS.items():
                b = bone
                if behind and j[0] in SWAP and j[1:] in (
                        "shoulder", "elbow", "wrist", "hip", "knee",
                        "ankle"):
                    b = HEADS[SWAP[j[0]] + j[1:]]
                h = rig.matrix_world @ rig.pose.bones[b].head
                p = X[n][k, js.index(j)]
                o["joints"] = max(o["joints"], float(np.hypot(
                    h.x - p[0], h.z - p[1])))
            body = obs[f"{n}.person.body"]
            P = points(body, deps)
            first[n, f] = P
            if P[:, 1].max() > o["deep"]:
                o["deep"], o["deepest at"] = float(P[:, 1].max()), f
            trees[n] = tree(body, P)
            low = min(X[n][k, js.index(a)][1] for a in ("lankle", "rankle"))
            g = min(floors, key=lambda v: abs(low - v))
            if abs(low - g) < .004:             # (a floor is recorded at
                o["planted"] = o.get("planted", 0) + 1      # the ankle)
                d = float(P[:, 2].min()) - (g - people.SOLE)
                if abs(d) > abs(o["floor"]):
                    o["floor"] = d
            hat = next((obs[f"{n}.person.{q}"] for q in ("crown", "cap")
                        if f"{n}.person.{q}" in obs), None)
            if hat is not None:
                head = obs[f"{n}.person.head"]
                H, C = points(head, deps), points(hat, deps)
                keys = hat.data.shape_keys
                away = keys and max(q.value for q in keys.key_blocks[1:])
                if not away:
                    kd = BVHTree.FromPolygons(
                        [tuple(p) for p in H],
                        [tuple(p.vertices) for p in head.data.polygons])
                    rig_m = np.array(rig.matrix_world
                                     @ rig.pose.bones["skull"].matrix)
                    up = rig_m[:3, 1] / np.linalg.norm(rig_m[:3, 1])
                    z = (C - rig_m[:3, 3]) @ up
                    edge = C[z < z.min() + .15 * np.ptp(z)]
                    gap = max(kd.find_nearest(Vector(p))[3]
                              for p in edge[::7])
                    o["hat"] = max(o.get("hat", 0.0), gap)
            for q in ("neck", "seam", "sash"):
                nap = obs.get(f"{n}.person.napkin.{q}")
                if nap is None or nap.evaluated_get(deps).hide_render:
                    continue
                N = points(nap, deps)
                for i in ids(nap, "napkin")[::9]:
                    c = trees[n].find_nearest(Vector(N[i]))[0]
                    spine = rig.matrix_world @ rig.pose.bones[
                        "pelvis-torso" if q == "sash" else "torso-neck"].head
                    out_ = c - spine
                    if (Vector(N[i]) - c) @ out_ < -0.004 * out_.length:
                        o["napkin"] = o.get("napkin", 0) + 1

        def seen(n):
            q = X[n][k, T["cast"][n]["joints"].index("neck")]
            v = world_to_camera_view(sc, sc.camera, Vector((q[0], 0, q[1])))
            return -.05 < v.x < 1.05 and -.2 < v.y < 1.2

        for i, a in enumerate(on):
            for b in on[i + 1:]:
                if a in trees and b in trees and seen(a) and seen(b):
                    m = len(trees[a].overlap(trees[b]))
                    if m:
                        crossing.setdefault(f"{a} {b}", []).append(f)
    last = 0.0
    for f in frames[::-7]:
        got = [n for n, g in first if g == f]
        if not got:
            continue
        sc.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        for n in got:
            last = max(last, float(np.abs(points(
                obs[f"{n}.person.body"], deps) - first[n, f]).max()))
    print("MEASURED " + json.dumps(
        {"people": out, "seek": last,
         "crossing": {k: [len(v), v[:12]] for k, v in crossing.items()}},
        default=lambda v: round(float(v), 4)))


if __name__ == "__main__":
    main(*sys.argv[1:4])
