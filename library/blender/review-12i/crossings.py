"""Milestone 12i: who stands inside whom, where the audience can see it.

    python crossings.py SCENE.blend OUT.json [step]

On every *step*-th Blender frame (default 5) of a saved scene, counts the
pairs of faces that cross between two people, or a person and an animal, and
keeps the frames on which at least half of each is inside the film frame.
Prints a line for each run of frames with more than 300 pairs.  Over 1,000
pairs is somebody standing inside somebody; fewer is a sleeve or a hem.
People who hold each other, and riders, are listed too.  OUT.json gets every
count: {"a | b": {frame: pairs}}.
"""
import itertools
import json
import sys

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SHOW = 300


def groups():
    out = {}
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        who, _, part = o.name.partition(".person.")
        if part in ("body", "head"):
            out.setdefault(who, []).append(o)
        elif o.name.endswith(".quad.proxy"):
            out.setdefault(o.name[:-len(".quad.proxy")], []).append(o)
    return out


def surface(objects, deps):
    """The shown meshes of one figure in world space: points and faces."""
    points, faces = [], []
    n = 0
    for o in objects:
        if o.hide_render:
            continue
        ev = o.evaluated_get(deps)
        me = ev.to_mesh()
        co = np.empty(3 * len(me.vertices))
        me.vertices.foreach_get("co", co)
        M = np.array(ev.matrix_world)
        points.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        faces += [tuple(v + n for v in p.vertices) for p in me.polygons]
        n += len(points[-1])
        ev.to_mesh_clear()
    return (np.concatenate(points), faces) if points else None


def in_frame(points, sc):
    P = [world_to_camera_view(sc, sc.camera, Vector(p))
         for p in points[::max(1, len(points) // 60)]]
    return sum(0 <= p.x <= 1 and 0 <= p.y <= 1 for p in P) / len(P) >= 0.5


def main(blend, outp, step=5):
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc, who, step = bpy.context.scene, groups(), int(step)
    out = {}
    for f in range(1, sc.frame_end + 1, step):
        sc.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        S = {w: surface(obs, deps) for w, obs in who.items()}
        S = {w: s for w, s in S.items() if s and in_frame(s[0], sc)}
        box = {w: (s[0].min(0), s[0].max(0)) for w, s in S.items()}
        trees = {}
        for a, b in itertools.combinations(sorted(S), 2):
            if np.any(box[a][0] > box[b][1]) or np.any(box[b][0] > box[a][1]):
                continue
            for w in (a, b):
                if w not in trees:
                    trees[w] = BVHTree.FromPolygons(
                        [tuple(p) for p in S[w][0]], S[w][1])
            n = len(trees[a].overlap(trees[b]))
            if n:
                out.setdefault(f"{a} | {b}", {})[f] = n
    json.dump(out, open(outp, "w"), indent=0)
    for pair, seen in out.items():
        runs = []
        for f in (f for f, n in seen.items() if n > SHOW):
            if runs and f - runs[-1][-1] <= step:
                runs[-1].append(f)
            else:
                runs.append([f])
        for r in runs:
            print(f"{pair}: {r[0]}-{r[-1]}, most {max(seen[f] for f in r)}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
