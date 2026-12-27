"""PAM 12g. Sitting astride: a leg on either side of the donkey, and thighs
and tunic that lie on her and on the saddle instead of going through.

PAM draws a rider in the picture plane, with both legs over one another.
legs() says how far to either side the knees and the ankles go and when;
turning.solid puts them there, without moving anything in the picture.
seat() is called when the animals are built: it shapes the rider against
the donkey's own surface and keeps that in a shape key, "astride".

Around her the shape is worked out like this.  In a slice across the donkey
a point of the rider is at some distance from the middle of her barrel, in
some direction; her surface is at another distance that way.  A point nearer
than her surface and a leg's thickness T goes to between CLEAR and T
outside it, in the same order, so that a thigh is flattened on her side and
cloth lies on top of cloth.  Points farther out stay.  Under the middle of
the barrel the direction is straight to the side, so that cloth hangs; the
part of a tunic between the legs goes up over her back instead, and is
gathered in front of him, off her neck.
"""
import math

import numpy as np

HALF = 0.29                      # half her breadth where a knee is, world
CLEAR = 0.010                    # from her to what lies on her
THICK = 0.085                    # how far out points are pushed together
AXIS = 0.27                      # the middle of the barrel under the seat
MIDDLE = 0.15                    # half the breadth of what goes over her back
AHEAD = 0.27                     # how far ahead of him that reaches
PASSES = 3                       # times the last points are put right
DOWN_RAMP = 8                    # trace frames, if nothing says how he leaves


def weight(T, name, frames, fps):
    """0 to 1: how much *name* sits astride on every Blender frame: 1 from
    when he is on her until he starts to get off."""
    f = (frames - 1) * float(T.get("fps", 15)) / fps
    out = np.zeros(len(frames))
    locks = [c for c in T.get("constraints") or ()
             if c.get("type") == "root_lock" and c.get("who") == name
             and c.get("f0") is not None]
    end = float(T.get("duration", 0)) * float(T.get("fps", 15))
    for c in locks:
        if not c.get("target"):
            continue
        up = max(int(c.get("blend") or 0), 1)
        down = next((max(int(d["f1"]) - int(d["f0"]), 1) for d in locks
                     if not d.get("target") and d["f0"] == c["f1"]),
                    DOWN_RAMP)
        w = np.clip((f - c["f0"]) / up, 0, 1)
        if c["f1"] < end - 1:
            w = np.minimum(w, np.clip(1 - (f - c["f1"]) / down, 0, 1))
        out = np.maximum(out, w)
    return _ease(out)


def legs(T, name, frames, fps, S, muscle):
    """Rows (knee, ankle, weight) for turning.solid: both sides alike."""
    w = weight(T, name, frames, fps)
    knee = HALF + .128 * muscle * S + CLEAR
    return np.stack([knee, knee - .015, w], 1)


def spread(r, surface, thick=THICK, clear=CLEAR):
    """The new distance of points at distances *r* from the middle of the
    barrel, her surface at *surface* that way."""
    r, surface = np.asarray(r, float), np.asarray(surface, float)
    far = surface + thick
    return np.where(r >= far, r,
                    surface + clear + (thick - clear) * r / far)


def gathered(x, reach=AHEAD):
    """Distances ahead (or behind) that never pass *reach*; the first half
    of it as it is."""
    x = np.asarray(x, float)
    half, a = reach / 2, np.abs(x)
    return np.where(a <= half, x, np.sign(x) * (
        half + half * np.tanh((a - half) / half)))


def around(P, seat, tree, vector, thick=THICK):
    """The points *P* laid on the animal's surface *tree* (a BVHTree),
    around the line under *seat*."""
    y, up = P[:, 1] - seat[1], P[:, 2] - (seat[2] - AXIS)
    side = _ease(np.abs(y) / MIDDLE)
    P, X = P.copy(), P[:, 0] - seat[0]
    side2 = _ease((np.abs(y) / MIDDLE - .6) / 1.0)
    P[:, 0] = seat[0] + side2 * X + (1 - side2) * gathered(X)
    # from where, and which way: the axis, but at his own height beside her
    base = np.stack([np.full(len(P), seat[1]),
                     seat[2] - AXIS + np.minimum(up, 0) * side], 1)
    d = np.stack([y, np.maximum(up, .12 * (1 - side))], 1)
    r = np.linalg.norm(d, axis=1)
    u = d / np.maximum(r, 1e-6)[:, None]
    out, reach = P.copy(), 0.9
    for i in np.flatnonzero(r < 0.55):
        # her surface that way, looked for from outside
        o = vector((P[i, 0], base[i, 0] + reach * u[i, 0],
                    base[i, 1] + reach * u[i, 1]))
        hit = tree.ray_cast(o, vector((0, -u[i, 0], -u[i, 1])), reach)
        if hit[0] is None:
            continue
        far = reach - hit[3]
        out[i, 1:] = base[i] + u[i] * spread(r[i], far, thick)
    return out


def _ease(u):
    u = np.clip(u, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _smooth(D, faces, moved, times):
    """Displacements *D* evened out over the mesh, where something moved."""
    n = len(D)
    e = np.array([(f[k], f[(k + 1) % len(f)]) for f in faces
                  for k in range(len(f))])
    count = np.bincount(e.ravel(), minlength=n)[:, None]
    for _ in range(times):
        total = np.zeros_like(D)
        np.add.at(total, e[:, 0], D[e[:, 1]])
        np.add.at(total, e[:, 1], D[e[:, 0]])
        D = np.where(moved[:, None], .5 * D + .5 * total
                     / np.maximum(count, 1), D)
    return D


def _points(ob, deps):
    ev = ob.evaluated_get(deps)
    me = ev.to_mesh()
    co = np.empty(3 * len(me.vertices))
    me.vertices.foreach_get("co", co)
    M = np.array(ev.matrix_world)
    faces = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], faces


def _skinning(ob, rig, deps):
    """(n, 3, 3): how the armature turns a small step at each vertex, from
    the rest shape to the world."""
    ev = rig.evaluated_get(deps)
    W = np.array(ev.matrix_world)[:3, :3]
    B = {}
    for g in ob.vertex_groups:
        pb = ev.pose.bones.get(g.name)
        if pb is not None:
            B[g.index] = W @ np.array(
                pb.matrix @ pb.bone.matrix_local.inverted())[:3, :3]
    out = np.zeros((len(ob.data.vertices), 3, 3))
    for v in ob.data.vertices:
        total = 0.0
        for g in v.groups:
            if g.group in B:
                out[v.index] += g.weight * B[g.group]
                total += g.weight
        out[v.index] /= max(total, 1e-9)
    return out


def seat(bpy, T, names, opt, helpers):
    """Shape every rider among *names* (cast names) against the animal he
    rides.  Returns {name: (frames looked at, most a point moves)}."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    fcurve, write_fcurve, _ = helpers
    sc, done = bpy.context.scene, {}
    frames = np.arange(1, sc.frame_end + 1)
    for name in names:
        body = bpy.data.objects.get(f"{name}.person.body")
        on = next((c["target"] for c in T.get("constraints") or ()
                   if c.get("type") == "root_lock" and c.get("who") == name
                   and c.get("target")), None)
        beast = bpy.data.objects.get(f"{on}.quad.proxy") if on else None
        w = weight(T, name, frames, opt.fps)
        full = np.flatnonzero(w > 0.999)
        if body is None or beast is None or not len(full):
            continue
        rig = bpy.data.objects[f"{name}.person"]
        look = full[np.unique(np.linspace(0, len(full) - 1, 14).astype(int))]
        rest = np.empty(3 * len(body.data.vertices))
        body.data.vertices.foreach_get("co", rest)
        rest = rest.reshape(-1, 3)

        def push(thick):
            """What moves him off her on every frame looked at, at rest."""
            best = np.zeros_like(rest)
            for i in look:
                sc.frame_set(int(frames[i]))
                deps = bpy.context.evaluated_depsgraph_get()
                P, _ = _points(body, deps)
                Q, qf = _points(beast, deps)
                tree = BVHTree.FromPolygons([tuple(q) for q in Q], qf)
                ev = rig.evaluated_get(deps)
                hips = [ev.matrix_world @ ev.pose.bones[k].head
                        for k in ("lhip-lknee", "rhip-rknee")]
                at = np.array((hips[0] + hips[1]) / 2)
                D = around(P, at, tree, Vector, thick) - P
                D = np.einsum("nij,nj->ni", np.linalg.pinv(
                    _skinning(body, rig, deps)), D)
                more = np.linalg.norm(D, axis=1) \
                    > np.linalg.norm(best, axis=1)
                best[more] = D[more]
            # what is above the belt sits as it is
            belt = float(rig.data.bones["lhip-lknee"].head_local.z)
            return best * _ease((belt + .09 - rest[:, 2]) / .10)[:, None]
        best = push(THICK)
        moved = np.linalg.norm(best, axis=1) > 1e-6
        faces = [tuple(q.vertices) for q in body.data.polygons]
        best = _smooth(best, faces, moved, 3)
        if body.data.shape_keys is None:
            body.shape_key_add(name="Basis")
        key = body.shape_key_add(name="astride")
        key.value = 1.0
        # evened out, a few points are in her again: off, and no more
        for again in range(PASSES + 1):
            key.data.foreach_set("co", (rest + best).ravel())
            body.data.update()
            if again < PASSES:
                best = best + push(CLEAR)
        step = np.flatnonzero(np.abs(np.diff(w)) > 1e-9)
        rows = np.array(sorted({0, len(w) - 1} | set(step) | set(step + 1)))
        write_fcurve(bpy, fcurve(body.data.shape_keys,
                                 'key_blocks["astride"].value', 0),
                     frames[rows], w[rows], [("LINEAR", "AUTO")] * len(rows))
        s = float(np.abs(np.array(rig.matrix_world)[0, :3]).max())
        done[name] = (len(look), round(float(
            np.linalg.norm(best, axis=1).max()) * s, 3))
    sc.frame_set(1)
    return done
