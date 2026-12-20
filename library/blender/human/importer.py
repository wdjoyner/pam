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

With --lift (Milestone 10d; never with --parity) a limb drawn
foreshortened is lifted out of the picture plane so it keeps its
length (pose.lift), and the limb bones roll about their hinge
(pose.limb_rolls); every joint still projects onto its traced position.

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


def solve(data, side, X, joints, scales, rigs, lifting=None):
    """Pose channels of one variant for every frame.

    X: (n, joints, 2) traced joints per Blender frame; scales: (n,) s per
    frame; rigs: the variant's bpy Armature data.  Returns (channels,
    report), channels {bone: (loc (n, 3), quat (n, 4), scale (n, 3))}.

    lifting (Milestone 10d, --lift): {"face": facing per frame, "view":
    view per frame, "table", "band"}.  The joints are then lifted out
    of the picture plane (pose.lift) before the bones are posed, and
    the limb bones roll about their hinge (pose.limb_rolls)."""
    from mathutils import Matrix
    bones = armature.bones(armature.variant_joints(data, side))
    B = rigs.bones
    order = list(bones)                     # parent first
    n = len(X)
    ident = np.array([1.0, 0.0, 0.0, 0.0])
    ch = {k: (np.zeros((n, 3)), np.tile(ident, (n, 1)), np.ones((n, 3)))
          for k in order}
    report = {"stretch": {}, "roll_fallback": 0}
    root_local = B["root"].matrix_local.copy()
    for i in range(n):
        # every frame is valid here: add_armatures has replaced each
        # rejected frame with the one it holds (hold_rejected)
        J = {j: X[i, k] for k, j in enumerate(joints)}
        if lifting is None:
            poses = pose.bone_poses(bones, pose.points(J), scales[i])
        else:
            P3, _ = pose.lift(pose.points(J), bones, scales[i],
                              lifting["face"][i], lifting["view"][i],
                              lifting["table"], lifting["band"])
            log = []
            poses = pose.bone_poses(bones, P3, scales[i],
                                    pose.limb_rolls(P3), log)
            report["roll_fallback"] += bool(log)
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


def hold_rejected(X, S, joints, bones):
    """Validate every frame's targets and scale before anything else
    reads them (facing, poses).  A frame with a missing, non-finite or
    zero-length target, or a scale that is not a positive number, is
    rejected and replaced by the nearest valid frame before it (after
    it, for frames before the first valid one): its joints *and* its
    scale, so the figure holds its last world pose even while the
    object scale would have changed.  Returns (X, S, rejected), with
    rejected [(index, reason)]; raises when no frame is valid."""
    n = len(X)
    ok = np.zeros(n, bool)
    why = {}
    for i in range(n):
        try:
            if not (math.isfinite(S[i]) and S[i] > 0):
                raise ValueError(f"scale {S[i]} is not a positive number")
            J = {j: X[i, k] for k, j in enumerate(joints)}
            pose.bone_poses(bones, pose.points(J), S[i])
            ok[i] = True
        except ValueError as e:
            why[i] = str(e)
    if not ok.any():
        raise ValueError("no frame has valid targets: "
                         + next(iter(why.values()), "no frames"))
    X, S = X.copy(), np.array(S, float)
    good = np.flatnonzero(ok)
    for i in np.flatnonzero(~ok):
        before = good[good < i]
        src = before[-1] if len(before) else good[0]
        X[i], S[i] = X[src], S[src]
    return X, S, sorted(why.items())


def scale_provenance(T, name, X, joints, bones):
    """("body_scales" or "none", warning or None).  A person with no rows
    gets scale 1: right for an unscaled person, wrong for a scaled one
    in a trace recorded before Milestone 10b, which has no
    "body_scales" at all.  For such a trace, warn when the drawn limbs
    say otherwise (the median over frames of the median limb stretch at
    scale 1 differs from 1 by more than 15%); regenerate the trace."""
    if ((T.get("body_scales") or {}).get(name)):
        return "body_scales", None
    if "body_scales" in T:
        return "none", None             # a 10b trace: this person is unscaled
    limbs = [k for k, b in bones.items() if b.get("limb")]
    meds = []
    for i in range(0, len(X), max(1, len(X) // 200)):
        J = {j: X[i, k] for k, j in enumerate(joints)}
        try:
            lam = pose.bone_poses(bones, pose.points(J), 1.0)
        except ValueError:
            continue
        meds.append(float(np.median([lam[k][1] for k in limbs])))
    if meds and abs(float(np.median(meds)) - 1.0) > 0.15:
        return "none", (f"{name}: the trace has no \"body_scales\" (recorded "
                        f"before Milestone 10b?) and the drawn limbs suggest "
                        f"scale {np.median(meds):.3f}; using 1. Regenerate "
                        f"the trace with pam_trace.py.")
    return "none", None


def lift_report(X, S, joints, bones, frames, face, views, table, band,
                obstacles=None):
    """What lifting does to one person, without Blender: how many
    Blender frames have a lifted bone, per bone how many frames and the
    deepest it goes, the depth range the lifted joints reach (the
    articulated envelope of 2.7, joint centers, world units), and the
    intersections the lift adds (pose.added_intersections) with the
    figure's own chest and with the chairs, desks and tables
    *obstacles* gives: {"limb_r", "chest_depth", "chest_pad", "boxes":
    f(Blender frame) -> [(name, lo, hi)]}.  A bone the lift pushes
    into something is a warning: turn that limb
    the other way, or off, in the figure's lift table."""
    per, lo, hi, count, added = {}, 0.0, 0.0, 0, []
    for i in range(len(X)):
        J = {j: X[i, k] for k, j in enumerate(joints)}
        P = pose.points(J)
        P3, depths = pose.lift(P, bones, S[i], face[i], views[i], table,
                               band)
        if not depths:
            continue
        count += 1
        for k, dy in depths.items():
            n, worst = per.get(k, (0, 0.0))
            per[k] = (n + 1, float(dy) if abs(dy) > abs(worst) else worst)
        ys = [float(p[1]) for p in P3.values()]
        lo, hi = min(lo, min(ys)), max(hi, max(ys))
        if obstacles:
            torso = pose.torso_box(P, S[i], obstacles["chest_depth"],
                                   obstacles["chest_pad"])
            for bone, what in pose.added_intersections(
                    P, P3, depths, S[i], obstacles["limb_r"],
                    obstacles["boxes"](int(frames[i])), torso):
                added.append((int(frames[i]), bone, what))
    return {"band": list(band), "frames": count,
            "bones": {k: (n, round(d, 4)) for k, (n, d) in sorted(per.items())},
            "depth": [round(float(lo), 4), round(float(hi), 4)],
            "added": added[:5], "added_count": len(added)}


def add_armatures(bpy, sc, T, opt, names, sample, key_visibility,
                  fcurve, write_fcurve, rates=None, obstacles=None):
    """Build and key the armatures of *names* ([(cast name, asset)]).

    sample(name, frames) gives the rigid figure's world joints, (n,
    joints, 2), on Blender frames; the next three arguments are
    trace2blender's own helpers.  With opt.lift (Milestone 10d) the
    foreshortened limbs are lifted out of the picture plane (2.9 of the
    plan); *obstacles* then lets the lift be checked against the
    furniture (lift_report).  Returns {name: stats}."""
    import trace_replay
    lift = bool(getattr(opt, "lift", False))
    if lift and getattr(opt, "parity", False):
        raise ValueError("--lift cannot be used with --parity: the strict "
                         "parity build never lifts a bone (plan 2.9)")
    band = tuple(getattr(opt, "lift_band", None) or pose.LIFT_BAND)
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
        smooth = (rates or {}).get("smooth") or pose.smooth
        S = scale_curve(T, name, R, times, smooth)
        nonuniform = any(abs(r[1] - r[2]) > 1e-6 for r in rows)
        rbones = armature.bones(armature.variant_joints(data, "right"))
        source, warning = scale_provenance(T, name, X, joints, rbones)
        if warning:
            print("WARNING:", warning)
        X, S, rejected = hold_rejected(X, S, joints, rbones)

        # which variant shows, frame by frame.  With --parity the facing
        # is read only on the frames that show a trace frame (1 + 2f at
        # 30 fps) and held between them, so a switch lands on a traced
        # frame; otherwise on the first Blender frame whose interpolated
        # joints face the other way.
        step = max(1, int(round(fps / fps_t))) if getattr(opt, "parity",
                                                         False) else 1
        face, views, front, cur, view = [], [], 0, None, "side"
        for i in range(len(frames)):
            if (frames[i] - 1) % step == 0 or cur is None:
                J = {j: X[i, k] for k, j in enumerate(joints)}
                f, view = pose.facing(pose.points(J), S[i], cur or "right")
                front += view == "front"
                cur = f
            face.append(cur)
            views.append(view)
        lifting = None
        if lift:
            # the direction a limb is lifted in is read from the frame's
            # own pose: its view, and the facing variant shown on it
            lifting = {"face": face, "view": views, "band": band,
                       "table": pose.lift_table(
                           build_human.lift_overrides(asset))}
        shown = [R.figure_opacity(name, int(f)) > 0.01 for f in tf]

        col = bpy.data.collections.new(f"{name}_armature")
        sc.collection.children.link(col)
        # objects named for the cast member, so two people may share
        # an asset (the manifest names its variants for the asset)
        objs = armature.build_armatures(dict(data, variants={
            side: f"{name}_facing_{side}" for side in data["variants"]}))
        st = {"asset": asset, "frames": int(len(frames)),
              "scale_source": source, "warning": warning,
              "rejected": [(int(frames[i]), w) for i, w in rejected[:5]],
              "rejected_count": len(rejected),
              "scale": sorted({round(float(v), 4) for v in S}),
              "nonuniform": nonuniform, "front_frames": int(front),
              "switches": [int(frames[i]) for i in range(1, len(face))
                           if face[i] != face[i - 1]]}
        for side, obj in objs.items():
            sc.collection.objects.unlink(obj)
            col.objects.link(obj)
            obj["pam_figure"] = name
            obj["pam_facing"] = side
            ch, rep = solve(data, side, X, joints, S, obj.data, lifting)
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
            st[side] = {"stretch": rep["stretch"]}
            if lift:
                st[side]["roll_fallback"] = rep["roll_fallback"]
        if lift:
            st["lift"] = lift_report(X, S, joints, rbones, frames, face,
                                     views, lifting["table"], band,
                                     obstacles)
            if st["lift"]["added_count"]:
                f, bone, what = st["lift"]["added"][0]
                print(f"WARNING: {name}: lifting adds "
                      f"{st['lift']['added_count']} intersection(s), the "
                      f"first on frame {f}: {bone} with {what}. Change "
                      f"that limb's direction in the lift table of "
                      f"library/blender/{asset}/{asset}.json.")
        stats[name] = st
    return stats
