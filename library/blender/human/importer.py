"""PAM 10b. Drive the 10a human armatures from a trace, inside Blender.

trace2blender.py calls add_armatures() when it is given --armatures; a
build without that option never imports this module, so the default
and --parity builds are unchanged.  For each person named, both facing
variants of its asset are built (armature.build_armatures) and keyed on
every Blender frame from the joints the rigid figure is keyed from:

* the armature object's uniform scale s, from the trace's "body_scales"
  rows (s = sy * depth_scale; pose.scale_of), 1 for a person with none;
* every deforming bone's pose in armature space (pose.bone_poses): head
  on the traced joint divided by s, y axis along the bone stretched by
  lambda, roll toward world +y, turned into the bone's local channels
  with Bone.convert_local_to_pose, parent first;
* which variant shows: the facing read from the shoulders (pose.facing),
  and only while the rigid figure is shown.

No mesh is bound yet (Milestone 10c), so nothing changes in a render.
"""
import math

import numpy as np

if __package__:
    from . import armature, build_human, pose
else:
    import armature
    import build_human
    import pose


def asset_names(T, spec):
    """[(cast name, asset)] for --armatures SPEC: "auto" (every person
    with a folder in library/blender/), or "name[=asset],...".  Raises
    for a name that is not in the cast or an asset that does not
    exist."""
    cast = T.get("cast") or {}
    have = {p.name for p in armature.HERE.parent.iterdir()
            if (p / (p.name + ".json")).is_file()}
    if spec == "auto":
        return [(n, n) for n, info in cast.items()
                if n in have and info.get("class") in ("HumanGraph",)]
    out = []
    for item in spec.split(","):
        item = item.strip()
        if not item:
            continue
        name, _, asset = item.partition("=")
        asset = asset or name
        if name not in cast:
            raise ValueError(f"--armatures: {name} is not in the cast")
        if asset not in have:
            raise ValueError(f"--armatures: no asset library/blender/{asset}/")
        out.append((name, asset))
    return out


def _trace_frame(b, fps, fps_t):
    """The trace frame shown on Blender frame *b* (1 + 2f at 30 fps)."""
    return int(math.floor((b - 1) * fps_t / fps + 1e-6))


def scale_steps(T, name):
    """[(t0, t1)] of every scale step of *name*: from the trace's
    "actions" (a step outside a timed block) and "blocks" (a step in
    one, by its frames)."""
    out = []
    for a in T.get("actions") or ():
        if a.get("action") == "scale" and a.get("name") == name \
                and a["t1"] > a["t0"]:
            out.append((float(a["t0"]), float(a["t1"])))
    fps_t = float(T.get("fps", 15))
    for b in T.get("blocks") or ():
        for it in b.get("items") or ():
            if it.get("action") == "scale" and it.get("who") == name \
                    and it["f1"] > it["f0"]:
                out.append((it["f0"] / fps_t, it["f1"] / fps_t))
    return sorted(out)


def scale_curve(T, name, R, times, rate):
    """The armature object's scale s at each of *times* (seconds).

    The "body_scales" rows give the state from a frame on, but a scale
    step changes the state on its first frame while the joints grow
    to the new size over the step's frames.  So across a scale step s
    goes from the old value to the new one as the joints do, eased by
    *rate* (PAM's scale step morphs with smooth); elsewhere it is the
    row in force (a depth change writes a row every frame)."""
    fps_t = float(T.get("fps", 15))
    rows = (T.get("body_scales") or {}).get(name) or []
    steps = scale_steps(T, name)
    S = np.array([pose.scale_of(R.body_scale(
        name, int(math.floor(t * fps_t + 1e-6)))) for t in times])
    for k in range(1, len(rows)):
        tr = rows[k][0] / fps_t
        old, new = pose.scale_of(rows[k - 1][1:]), pose.scale_of(rows[k][1:])
        if abs(rows[k][1] - rows[k - 1][1]) < 1e-9 \
                and abs(rows[k][2] - rows[k - 1][2]) < 1e-9:
            continue                    # only the depth scale moved
        for t0, t1 in steps:
            if abs(t0 - tr) <= 1.0 / fps_t + 1e-6:
                sel = (times >= t0 - 1e-6) & (times < t1 - 1e-6)
                u = (times[sel] - t0) / (t1 - t0)
                S[sel] = old + (new - old) * np.array([rate(v) for v in u])
                break
    return S


def solve(data, side, X, joints, scales, rigs):
    """Pose channels of one variant for every frame.

    X: (n, joints, 2) traced joints per Blender frame; scales: (n,) s per
    frame; rigs: the variant's bpy Armature data.  Returns (channels,
    report), channels {bone: (loc (n, 3), quat (n, 4), scale (n, 3))}."""
    from mathutils import Matrix
    bones = armature.bones(armature.variant_joints(data, side))
    B = rigs.bones
    order = list(bones)                     # parent first
    n = len(X)
    ch = {k: (np.zeros((n, 3)), np.zeros((n, 4)), np.ones((n, 3)))
          for k in order}
    report = {"stretch": {}, "rejected": []}
    root_local = B["root"].matrix_local.copy()
    last = None
    for i in range(n):
        J = {j: X[i, k] for k, j in enumerate(joints)}
        try:
            P = pose.points(J)
            poses = pose.bone_poses(bones, P, scales[i])
        except ValueError as e:
            report["rejected"].append((i + 1, str(e)))
            poses = last
            if poses is None:
                continue
        last = poses
        mats = {"root": root_local}
        for k in order:
            M = Matrix(poses[k][0].tolist())
            mats[k] = M
            bone = B[k]
            par = bones[k]["parent"]
            basis = bone.convert_local_to_pose(
                M, bone.matrix_local, parent_matrix=mats[par],
                parent_matrix_local=B[par].matrix_local, invert=True)
            loc, q, sc = basis.decompose()
            loc_a, q_a, sc_a = ch[k]
            loc_a[i] = loc
            qv = np.array([q.w, q.x, q.y, q.z])
            if i and qv @ q_a[i - 1] < 0:   # keep quaternions continuous
                qv = -qv
            q_a[i] = qv
            sc_a[i] = sc
            lam = poses[k][1]
            if pose.outside_band(lam):
                cnt, worst, wf = report["stretch"].get(k, (0, 1.0, 0))
                if abs(math.log(lam)) > abs(math.log(worst)):
                    worst, wf = lam, i + 1
                report["stretch"][k] = (cnt + 1, round(worst, 4), wf)
    return ch, report


def add_armatures(bpy, sc, T, opt, names, sample, key_visibility,
                  fcurve, write_fcurve, rates=None):
    """Build and key the armatures of *names* ([(cast name, asset)]).

    sample(name, frames) gives the rigid figure's world joints, (n,
    joints, 2), on Blender frames; the last three arguments are
    trace2blender's own helpers.  Returns {name: stats}."""
    import trace_replay
    R = trace_replay.Replay(T)
    fps, fps_t = opt.fps, int(T.get("fps", 15))
    frames = np.arange(1, sc.frame_end + 1)
    tf = np.array([_trace_frame(b, fps, fps_t) for b in frames])
    stats = {}
    for name, asset in names:
        data = build_human.load_asset(asset)
        joints = T["cast"][name]["joints"]
        X = np.asarray(sample(name, frames), float)
        rows = (T.get("body_scales") or {}).get(name) or []
        times = np.round((frames - 1) / fps, 4)
        smooth = (rates or {}).get("smooth") or (lambda u: u)
        S = scale_curve(T, name, R, times, smooth)
        nonuniform = any(abs(r[1] - r[2]) > 1e-6 for r in rows)

        # which variant shows, frame by frame
        face, front, cur = [], 0, None
        for i in range(len(frames)):
            J = {j: X[i, k] for k, j in enumerate(joints)}
            f, view = pose.facing(pose.points(J), S[i], cur or "right")
            front += view == "front"
            face.append(f)
            cur = f
        shown = [R.figure_opacity(name, int(f)) > 0.01 for f in tf]

        col = bpy.data.collections.new(f"{name}_armature")
        sc.collection.children.link(col)
        # objects named for the cast member, so two people may share
        # an asset (the manifest names its variants for the asset)
        objs = armature.build_armatures(dict(data, variants={
            side: f"{name}_facing_{side}" for side in data["variants"]}))
        st = {"asset": asset, "frames": int(len(frames)),
              "scale": sorted({round(float(v), 4) for v in S}),
              "nonuniform": nonuniform, "front_frames": int(front),
              "switches": [int(frames[i]) for i in range(1, len(face))
                           if face[i] != face[i - 1]]}
        for side, obj in objs.items():
            sc.collection.objects.unlink(obj)
            col.objects.link(obj)
            obj["pam_figure"] = name
            obj["pam_facing"] = side
            ch, rep = solve(data, side, X, joints, S, obj.data)
            for k, (loc, q, scl) in ch.items():
                pb = f'pose.bones["{k}"]'
                for path, arr in ((".location", loc),
                                  (".rotation_quaternion", q),
                                  (".scale", scl)):
                    for idx in range(arr.shape[1]):
                        write_fcurve(bpy, fcurve(obj, pb + path, idx),
                                     frames, arr[:, idx],
                                     [("LINEAR", "AUTO")] * len(frames))
            for idx in range(3):
                write_fcurve(bpy, fcurve(obj, "scale", idx), frames, S,
                             [("LINEAR", "AUTO")] * len(frames))
            seq, on = [(0.0, False)], False
            for i, b in enumerate(frames):
                v = bool(shown[i]) and face[i] == side
                if v != on:
                    seq.append(((b - 1) / fps, v))
                    on = v
            key_visibility([obj], seq, fps)
            st[side] = {"stretch": rep["stretch"],
                        "rejected": rep["rejected"][:5],
                        "rejected_count": len(rep["rejected"])}
        stats[name] = st
    return stats
