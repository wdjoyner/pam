"""
Milestone 11a: where does an animal's body meet a person or a prop?

    python overlap_probe.py scene.blend ANIMAL out.json [--frames A-B]
        [--step N] [--shift NAME=dy[,NAME=dy]] [--parts TEXT[,TEXT]]

Reads a saved Blender scene built by trace2blender.py (any look) and, on
every Blender frame on which ANIMAL is shown, reports two kinds of overlap
between the animal's meshes and those of every other figure and prop:

  world       the evaluated meshes intersect in 3D (a triangle of one
              crosses a triangle of the other);
  projected   their outlines overlap as the film camera sees them (the
              convex outline of each part, projected onto the camera's
              picture plane; the area of the overlap in scene units^2).

A depth offset cures the first and leaves the second, so both are kept.
An animal's own parts, its bubbles and anything parented to it (a prop it
carries, a rider locked to its back) are reported under "attached" and
are not counted as problems.

--parts keeps only the animal's meshes whose names contain one of the
given texts (--parts head,ear,muzzle,nose,eye,mouth for the head alone),
to ask which part of it an overlap is about.

Nothing is changed in the scene.  The result is JSON: per other owner,
the frame ranges of each kind and the worst frame.
"""
import json
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def hull(points):
    """Convex outline of 2D points, counterclockwise (monotone chain)."""
    P = sorted(set((round(float(x), 6), round(float(y), 6))
                   for x, y in points))
    if len(P) < 3:
        return P

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def overlap_area(A, B):
    """Area common to two convex outlines (each counterclockwise): A
    clipped by every edge of B (Sutherland-Hodgman), then the shoelace
    formula.  0 when either is not a polygon."""
    if len(A) < 3 or len(B) < 3:
        return 0.0
    out = list(A)
    for i in range(len(B)):
        a, b = B[i], B[(i + 1) % len(B)]
        src, out = out, []
        if not src:
            return 0.0

        def side(p):
            return ((b[0] - a[0]) * (p[1] - a[1])
                    - (b[1] - a[1]) * (p[0] - a[0]))
        for j in range(len(src)):
            p, q = src[j], src[(j + 1) % len(src)]
            sp, sq = side(p), side(q)
            if sp >= 0:
                out.append(p)
            if (sp > 0 > sq) or (sp < 0 < sq):
                t = sp / (sp - sq)
                out.append((p[0] + t * (q[0] - p[0]),
                            p[1] + t * (q[1] - p[1])))
    if len(out) < 3:
        return 0.0
    return abs(sum(out[i][0] * out[(i + 1) % len(out)][1]
                   - out[(i + 1) % len(out)][0] * out[i][1]
                   for i in range(len(out)))) / 2.0


def owner_of(name):
    """'isaac.lknee-lankle' -> 'isaac'; 'prop.barbell.log.20' ->
    'prop.barbell.log.20'; 'bubble.3.border' -> 'bubble.3'."""
    parts = name.split(".")
    if parts[0] == "prop":
        # prop.<name...>.<id>[.piece]: keep through the numeric id
        for i in range(1, len(parts)):
            if parts[i].isdigit():
                return ".".join(parts[:i + 1])
        return name
    if parts[0] in ("bubble", "shape", "contact", "socket"):
        return ".".join(parts[:2])
    return parts[0]


def shown(ob):
    if ob.hide_render:
        return False
    p = ob.parent
    while p is not None:
        if p.hide_render:
            return False
        p = p.parent
    return True


def world_mesh(ob, dg):
    ev = ob.evaluated_get(dg)
    try:
        me = ev.to_mesh()
    except RuntimeError:
        return None
    if me is None or not me.polygons:
        if me is not None:
            ev.to_mesh_clear()
        return None
    mw = ev.matrix_world
    V = [mw @ v.co for v in me.vertices]
    P = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return V, P


def ranges(frames, step=1):
    """[first, last] runs of the frames probed (every *step*-th)."""
    out, frames = [], sorted(frames)
    for f in frames:
        if out and f == out[-1][1] + step:
            out[-1][1] = f
        else:
            out.append([f, f])
    return out


def main(argv):
    blend, animal, out_path = argv[:3]
    lo = hi = None
    step = 1
    if "--frames" in argv:
        a, b = argv[argv.index("--frames") + 1].split("-")
        lo, hi = int(a), int(b)
    if "--step" in argv:
        step = int(argv[argv.index("--step") + 1])
    parts = None
    if "--parts" in argv:
        parts = argv[argv.index("--parts") + 1].split(",")
    shifts = {}
    if "--shift" in argv:
        # a staging study: NAME=dy[,NAME=dy] moves a figure in depth
        # (Blender y; negative is toward the camera) for this run only
        for item in argv[argv.index("--shift") + 1].split(","):
            nm, dy = item.split("=")
            shifts[nm] = float(dy)
    bpy.ops.wm.open_mainfile(filepath=blend)
    for nm, dy in shifts.items():
        bpy.data.objects[nm].delta_location.y = dy
    sc = bpy.context.scene
    lo = sc.frame_start if lo is None else lo
    hi = sc.frame_end if hi is None else hi
    cam = sc.camera
    meshes = [o for o in bpy.data.objects
              if o.type in ("MESH", "CURVE", "FONT")
              and o.name not in ("Floor", "BackWall")]
    mine = [o for o in meshes if owner_of(o.name) == animal
            and (parts is None
                 or any(t in o.name.split(".", 1)[1] for t in parts))]
    others = [o for o in meshes if owner_of(o.name) != animal]
    res = {}          # owner -> {"world": {f: n}, "projected": {f: area}}
    attached = set()
    pairs = {}        # owner -> {(animal part, other object)} in 3D
    shown_frames = []
    for f in range(lo, hi + 1, step):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        A = [(o, world_mesh(o, dg)) for o in mine if shown(o)]
        A = [(o, m) for o, m in A if m]
        if not A:
            continue
        shown_frames.append(f)
        ci = cam.evaluated_get(dg).matrix_world.inverted()

        def flat(V):
            return np.array([(ci @ v)[:2] for v in V])

        a_tree = [(o, BVHTree.FromPolygons(m[0], m[1]),
                   np.array(m[0]), hull(flat(m[0])))
                  for o, m in A]
        amin = np.min([t[2].min(0) for t in a_tree], 0) - 0.05
        amax = np.max([t[2].max(0) for t in a_tree], 0) + 0.05
        for o in others:
            if not shown(o):
                continue
            m = world_mesh(o, dg)
            if not m:
                continue
            own = owner_of(o.name)
            p = o.parent
            is_att = False
            while p is not None:
                if owner_of(p.name) == animal:
                    is_att = True
                p = p.parent
            Vn = np.array(m[0])
            # quick reject on x and z only (depth may differ)
            if (Vn[:, 0].max() < amin[0] or Vn[:, 0].min() > amax[0]
                    or Vn[:, 2].max() < amin[2] or Vn[:, 2].min() > amax[2]):
                continue
            if is_att:
                attached.add(own)
                continue
            tree = BVHTree.FromPolygons(m[0], m[1])
            other = hull(flat(m[0]))
            w = 0
            area = 0.0
            for ao, at, _av, ah in a_tree:
                if at.overlap(tree):
                    w += 1
                    pairs.setdefault(own, set()).add(
                        (ao.name.split(".", 1)[1], o.name))
                area = max(area, overlap_area(ah, other))
            r = res.setdefault(own, {"world": {}, "projected": {}})
            if w and not own.startswith("bubble"):
                r["world"][f] = r["world"].get(f, 0) + w
            if area > 1e-6:
                r["projected"][f] = max(r["projected"].get(f, 0.0), area)
    out = {"blend": blend.split("/")[-1], "animal": animal,
           "frames": [lo, hi], "step": step, "shift": shifts,
           "parts": parts,
           "shown": ranges(shown_frames, step), "attached": sorted(attached),
           "others": {}}
    for own, r in sorted(res.items()):
        e = {}
        if r["world"]:
            wf = max(r["world"], key=r["world"].get)
            e["world"] = {"frames": len(r["world"]),
                          "ranges": ranges(r["world"], step),
                          "worst_frame": wf, "worst_pairs": r["world"][wf],
                          "animal_parts": sorted({a for a, _ in pairs[own]}),
                          "other_objects": sorted({b for _, b in pairs[own]})}
        if r["projected"]:
            pf = max(r["projected"], key=r["projected"].get)
            e["projected"] = {"frames": len(r["projected"]),
                              "ranges": ranges(r["projected"], step),
                              "worst_frame": pf,
                              "worst_area": round(r["projected"][pf], 4)}
        if e:
            out["others"][own] = e
    with open(out_path, "w") as fh:
        json.dump(out, fh, indent=1)
    print(f"{animal}: shown on {len(shown_frames)} frames; "
          f"{sum(1 for e in out['others'].values() if 'world' in e)} owners "
          f"intersect in 3D, {len(out['others'])} overlap in projection")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv \
        else sys.argv[1:]
    main(args)
