"""PAM 12c. A plain body on one turning skeleton, inside Blender.

The skeleton is the front view's (turning.rest_joints) with a bone
for each hand and foot and for the head; the body is a smooth trunk, two
arms, two legs, hands, feet, a neck and a head with a nose, so that its
turns can be judged before any finished mesh is made.  Bones are keyed on every
Blender frame.
"""
import math

import numpy as np

from . import armature, importer, pose, turning

RINGS = 20


def rig(bpy, col, name, rest):
    """The armature object of *rest*, its bones rolled as turning.frames_of
    rolls them in the rest pose, and {bone: spec} with the feet."""
    points = {k: np.array(v, float) for k, v in rest.items()}
    points["pelvis"] = (points["lhip"] + points["rhip"]) / 2
    bones = armature.bones({k: tuple(v) for k, v in rest.items()})
    axes = turning.frames_of(points, bones, np.eye(3))
    data = bpy.data.armatures.new(name)
    obj = bpy.data.objects.new(name, data)
    col.objects.link(obj)
    view = bpy.context.view_layer
    before, view.objects.active = view.objects.active, obj
    from mathutils import Vector
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        root = data.edit_bones.new("root")
        root.head, root.tail, root.use_deform = (0, 0, 0), (0, 0, 0.25), False
        root.align_roll(Vector((0, 1, 0)))
        specs = {k: dict(b) for k, b in bones.items()}
        for k in ("l", "r"):
            specs[k + "foot"] = dict(head=k + "ankle", parent=k + "knee-" + k
                                     + "ankle", length=turning.FOOT)
            specs[k + "hand"] = dict(head=k + "wrist", parent=k + "elbow-" + k
                                     + "wrist", length=0.25)
        # the head does not stretch with the neck
        specs["skull"] = dict(head="head", parent="neck-head", length=0.3)
        ends = {k + "foot": M for k, M in
                turning.feet_of(points, np.eye(3)).items()}
        ends.update({k + "hand": M for k, M in
                     turning.hands_of(axes, np.eye(3)).items()})
        ends["skull"] = axes["neck-head"][0]
        for key, b in specs.items():
            bone = data.edit_bones.new(key)
            bone.parent = data.edit_bones[b["parent"]]
            bone.use_connect = False
            M = ends[key] if key in ends else axes[key][0]
            bone.head = points[b["head"]]
            bone.tail = points[b["head"]] + M[:, 1] * b["length"]
            bone.align_roll(Vector(M[:, 2]))
            bone.inherit_scale = "NONE"
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")
        view.objects.active = before
    return obj, bones, specs


def key(bpy, obj, bones, specs, X, joints, S, rest, yaw, about, frames,
        fcurve, write_fcurve, hands=None, floor=None, lane=None,
        chest=turning.CHEST, legs=None):
    """Key the bones from the traced joints.  Returns the joints in space
    of every frame, {joint: (n, 3)}, and the stretch of every bone.
    lane: how far back he stands, per frame; hands: {"l", "r": (depths,
    weights)}, depths from where he stands; legs: rows of a rider's
    (knee, ankle, weight), see turning.solid."""
    from mathutils import Matrix
    n, B = len(X), obj.data.bones
    ch = {k: (np.zeros((n, 3)), np.zeros((n, 4)), np.ones((n, 3)))
          for k in specs}
    space, stretch = {}, {k: np.ones(n) for k in bones}
    root = B["root"].matrix_local.copy()
    for i in range(n):
        J = {j: X[i, k] for k, j in enumerate(joints)}
        held = {k: (y[i], w[i]) for k, (y, w) in (hands or {}).items()}
        P, R = turning.solid(J, rest, bones, S[i], yaw[i], about[i], held,
                             chest, None if legs is None else legs[i])
        if lane is not None:
            P = {k: v + [0.0, lane[i], 0.0] for k, v in P.items()}
        for j, v in P.items():
            space.setdefault(j, np.zeros((n, 3)))[i] = v
        poses = turning.frames_of(P, bones, R, S[i])
        ground = None if floor is None else floor(int(frames[i]))
        for k, M in turning.feet_of(P, R, ground, S[i]).items():
            poses[k + "foot"] = (M, P[k + "ankle"] / S[i], 1.0)
        for k, M in turning.hands_of(poses, R).items():
            poses[k + "hand"] = (M, P[k + "wrist"] / S[i], 1.0)
        poses["skull"] = (poses["neck-head"][0], P["head"] / S[i], 1.0)
        mats = {"root": root}
        for k, b in specs.items():
            M3, head, lam = poses[k]
            M = np.eye(4)
            M[:3, :3], M[:3, 3] = M3, head
            M[:3, 1] *= lam
            if k in stretch:
                stretch[k][i] = lam
            mats[k] = Matrix(M.tolist())
            par = b["parent"]
            basis = B[k].convert_local_to_pose(
                mats[k], B[k].matrix_local, parent_matrix=mats[par],
                parent_matrix_local=B[par].matrix_local, invert=True)
            loc, q, sc = basis.decompose()
            q = np.array([q.w, q.x, q.y, q.z])
            if i and q @ ch[k][1][i - 1] < 0:
                q = -q
            ch[k][0][i], ch[k][1][i], ch[k][2][i] = loc, q, sc
    line = [("LINEAR", "AUTO")] * n
    for k, cols in ch.items():
        for path, arr in zip(("location", "rotation_quaternion", "scale"),
                             cols):
            for idx in range(arr.shape[1]):
                write_fcurve(bpy, fcurve(
                    obj, f'pose.bones["{k}"].{path}', idx), frames,
                    arr[:, idx], line)
    for idx in range(3):
        write_fcurve(bpy, fcurve(obj, "scale", idx), frames, S, line)
    return space, stretch


def _tube(rows, close=(True, True)):
    """(verts, faces, ring of each vertex) of a tube through *rows*, each
    (center, u, v): an ellipse with half axes u and v."""
    verts, faces, ring = [], [], []
    for i, (c, u, v) in enumerate(rows):
        for j in range(RINGS):
            a = 2 * math.pi * j / RINGS
            verts.append(np.asarray(c) + math.cos(a) * np.asarray(u)
                         + math.sin(a) * np.asarray(v))
            ring.append(i)
    for i in range(len(rows) - 1):
        for j in range(RINGS):
            p, q = i * RINGS + j, i * RINGS + (j + 1) % RINGS
            faces.append((p, q, q + RINGS, p + RINGS))
    if close[0]:
        faces.append(tuple(reversed(range(RINGS))))
    if close[1]:
        faces.append(tuple(range((len(rows) - 1) * RINGS, len(rows) * RINGS)))
    return verts, faces, ring


def _cap(rows, end, reach):
    """Round off the *end* (0 or -1) of a tube: four closing ellipses."""
    c, u, v = rows[end]
    out = [(np.asarray(c) + reach * math.sin(t),
            np.asarray(u) * math.cos(t), np.asarray(v) * math.cos(t))
           for t in (0.45, 0.85, 1.2, 1.45)]
    return list(reversed(out)) + rows if end == 0 else rows + out


def _limb(rest, chain, r, blend=0.16):
    """Tube and weights of a limb; r: radii at its three joints."""
    a, b, c = (np.array(rest[j], float) for j in chain)
    rows, w = [], []
    for (p, q), (r0, r1), base in (((a, b), r[:2], 0), ((b, c), r[1:], 1)):
        d = (q - p) / np.linalg.norm(q - p)
        length = np.linalg.norm(q - p)
        u = np.cross([0, 1, 0], d)
        u = u / np.linalg.norm(u)
        for t in np.linspace(0, 1, 15)[(1 if base else 0):]:
            rad = r0 + (r1 - r0) * t
            rows.append((p + (q - p) * t, u * rad, np.array([0, rad, 0])))
            far = t * length if base else (t - 1) * length
            w.append(turning._smooth(0.5 + far / (2 * blend)))
    d0, d1 = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
    rows = _cap(_cap(rows, 0, d0 * r[0]), -1, d1 * r[2])
    return rows, [0.0] * 4 + w + [1.0] * 4


def _trunk(rest, k):
    """Rows of the trunk from under the hips to the neck, and its depth."""
    sh, hip = rest["rshoulder"], rest["rhip"]
    zs = [(hip[2] - 0.22, hip[0] + 0.10, 0.20),
          (hip[2] - 0.05, hip[0] + 0.17, 0.25),
          (hip[2] + 0.35, hip[0] + 0.14, 0.24),
          (rest["torso"][2], hip[0] + 0.17, 0.25),
          (sh[2] - 0.45, sh[0] - 0.06, 0.29),
          (sh[2] - 0.12, sh[0] - 0.01, 0.27),
          (sh[2] + 0.06, sh[0] - 0.10, 0.23),
          (sh[2] + 0.24, sh[0] * 0.52, 0.18),
          (rest["neck"][2] - 0.18, 0.17, 0.14)]
    z = np.linspace(zs[0][0], zs[-1][0], 34)
    return [((0, 0, h), (np.interp(h, [q[0] for q in zs],
                                   [q[1] for q in zs]), 0, 0),
             (0, np.interp(h, [q[0] for q in zs], [q[2] for q in zs]) * k, 0))
            for h in z]


def body(bpy, col, obj, rest, colors, head=0.42):
    """The plain mesh on armature *obj*; colors: {"skin", "cloth"}.
    head None: no head (heads.py makes one)."""
    parts = []                          # (verts, faces, groups, material)

    def add(rows, weights, mat, close=(True, True)):
        v, f, ring = _tube(rows, close)
        parts.append((v, f, [weights(p, i) for p, i in zip(v, ring)], mat))

    lo, hi = rest["torso"][2] - 0.35, rest["torso"][2] + 0.35
    sh = rest["rshoulder"][0]

    def trunk(p, _):
        up = turning._smooth((p[2] - lo) / (hi - lo))
        arm = turning._smooth((abs(p[0]) - 0.35 * sh) / (0.6 * sh)) \
            * turning._smooth((p[2] - hi) / 0.5)
        side = "r" if p[0] > 0 else "l"
        return {"pelvis-torso": (1 - up), "torso-neck": up * (1 - arm),
                f"neck-{side}shoulder": up * arm}
    rows = _trunk(rest, 1.0)
    add(_cap(rows, 0, np.array([0, 0, -0.10])), trunk, "cloth")
    for k in ("l", "r"):
        for chain, r in (((k + "shoulder", k + "elbow", k + "wrist"),
                          (0.155, 0.115, 0.085)),
                         ((k + "hip", k + "knee", k + "ankle"),
                          (0.20, 0.145, 0.095))):
            rows, w = _limb(rest, chain, r)
            names = [chain[0] + "-" + chain[1], chain[1] + "-" + chain[2]]
            add(rows, lambda p, i, w=w, m=names: {m[0]: 1 - w[i], m[1]: w[i]},
                "skin")
        hand = np.array(rest[k + "wrist"], float)
        d = hand - np.array(rest[k + "elbow"], float)
        d = d / np.linalg.norm(d)
        rows = [(hand + d * t, np.array([0.075 * r, 0, 0]),
                 np.array([0, 0.11 * r, 0]))
                for t, r in ((-0.06, 0.7), (0.02, 0.95), (0.12, 1.0),
                             (0.22, 0.75), (0.28, 0.3))]
        add(rows, lambda p, i, k=k: {k + "hand": 1.0}, "skin")
        ank = np.array(rest[k + "ankle"], float)
        rows = [(ank + np.array([0, -t, h]), np.array([w, 0, 0]),
                 np.array([0, 0, z]))
                for t, h, w, z in ((-0.13, -0.05, 0.05, 0.05),
                                   (-0.09, -0.02, 0.10, 0.09),
                                   (0.03, -0.01, 0.11, 0.10),
                                   (0.18, -0.05, 0.125, 0.06),
                                   (0.31, -0.07, 0.11, 0.04),
                                   (0.36, -0.08, 0.05, 0.02))]
        add(rows, lambda p, i, k=k: {k + "foot": 1.0}, "skin")
    neck, top = np.array(rest["neck"], float), np.array(rest["head"], float)
    rows = [(neck + (top - neck) * t, (0.13, 0, 0), (0, 0.13, 0))
            for t in (-0.45, 0.0, 0.5)]
    add(rows, lambda p, i: {"torso-neck": max(0, 1 - i), "neck-head":
                            min(1, i)}, "skin")
    if head:
        rows = [(top + np.array([0, 0, -head * math.cos(a)]),
                 (head * 0.92 * math.sin(a) + 1e-4, 0, 0),
                 (0, head * math.sin(a) + 1e-4, 0))
                for a in np.linspace(0.06, math.pi - 0.06, 15)]
        add(rows, lambda p, i: {"skull": 1.0}, "skin")
        rows = [(top + np.array([0, -head * (0.88 + 0.30 * t), -0.05]),
                 (0.085 * (1 - t * t) + 1e-3, 0, 0),
                 (0, 0, 0.085 * (1 - t * t) + 1e-3))
                for t in np.linspace(0, 1, 7)]
        add(rows, lambda p, i: {"skull": 1.0}, "skin")

    verts, faces, groups, mats = [], [], [], []
    names = list(colors)
    for v, f, g, m in parts:
        off = len(verts)
        verts += [tuple(map(float, p)) for p in v]
        faces += [tuple(off + q for q in face) for face in f]
        groups += g
        mats += [names.index(m)] * len(f)
    me = bpy.data.meshes.new(obj.name + ".body")
    me.from_pydata(verts, [], faces)
    for m in names:
        me.materials.append(colors[m])
    me.polygons.foreach_set("material_index", mats)
    me.polygons.foreach_set("use_smooth", [True] * len(faces))
    me.update()
    ob = bpy.data.objects.new(me.name, me)
    col.objects.link(ob)
    ob.parent = obj
    vg = {}
    for i, g in enumerate(groups):
        for k, w in g.items():
            if w > 1e-6:
                if k not in vg:
                    vg[k] = ob.vertex_groups.new(name=k)
                vg[k].add([i], float(w), "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = obj
    return ob


def add_person(bpy, sc, T, opt, name, sample, helpers, turns="body",
               hands=None, floor=None, colors=None, head=0.42):
    """A plain turning body for cast member *name*, keyed over the film.

    sample(name, frames): the rigid figure's joints; helpers:
    trace2blender's (_fcurve, write_fcurve, key_visibility); turns:
    "body" (turn the body) or "switch" (show the nearest of three
    views).  Returns (armature object, mesh object, report)."""
    import trace_replay
    fcurve, write_fcurve, key_visibility = helpers
    info = T["cast"][name]
    rows = (T.get("body_scales") or {}).get(name) or [[0, 1.0, 1.0, 1.0]]
    wide = rows[0][1] / rows[0][2]
    rest = turning.rest_joints(info["build"], wide)
    frames = np.arange(1, sc.frame_end + 1)
    X = np.asarray(sample(name, frames), float)
    R = trace_replay.Replay(T)
    S = importer.scale_curve(T, name, R, (frames - 1) / opt.fps, pose.smooth)
    joints = info["joints"]
    width = 2 * rest["rshoulder"][0]
    c = [turning.breadth(pose.points({j: X[i, k] for k, j in
                                      enumerate(joints)}), width * S[i])
         for i in range(len(X))]
    yaw, about = turning.yaw_track(c, opt.fps)
    if turns == "switch":
        yaw, about = turning.switched(yaw, about), np.zeros(len(yaw))
    col = bpy.data.collections.new(f"{name}_{turns}")
    sc.collection.children.link(col)
    obj, bones, specs = rig(bpy, col, f"{name}.{turns}", rest)
    space, stretch = key(bpy, obj, bones, specs, X, joints, S, rest, yaw,
                         about, frames, fcurve, write_fcurve, hands, floor)
    mesh = body(bpy, col, obj, rest, colors, head)
    fps_t = int(T.get("fps", 15))
    seq, on = [(0.0, False)], False
    for b in frames:
        v = R.figure_opacity(name, int((b - 1) * fps_t / opt.fps + 1e-6)) \
            > 0.01
        if v != on:
            seq.append(((b - 1) / opt.fps, v))
            on = v
    key_visibility([mesh], seq, opt.fps)
    return obj, mesh, {"yaw": yaw, "about": about, "breadth": np.array(c),
                       "space": space, "stretch": stretch, "traced": X,
                       "scale": S, "joints": joints, "rest": rest,
                       "shown": seq}
