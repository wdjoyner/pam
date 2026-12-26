"""Test the tests (Milestone 11g): break a saved scene on purpose.

    python -m library.blender.acceptance.faults FILM.blend TRACE OUTDIR
        [--only NAME,...] [--no-images]

For each fault of the 11g list the file is reopened, broken in memory
(nothing is saved), sampled on a window of frames and put through the
same checks as the film.  A fault "trips" a check when that check fails
on the broken scene and passed, on the same frames, on the scene as
built.  Each fault names the check that is its own; that one must trip.
The others that trip are listed too: a broken scene is often wrong in
more than one way.

  collapse_leg     the upper foreleg at 0.7 of its length, in a walk
                   -> proportion.bone
  slide_hoof       the animal pushed 0.03 along the road while its
                   hooves are planted            -> foot.drift
  hide_face        the finished skin not rendered -> visible.face
  wrong_scale      the rig 1.15 times its size where it stands after
                   a walk                         -> proportion.scale
  detach_meter     the meter 0.06 above its place -> prop.socket
  lift_rider       the rider 0.03 above the saddle -> ride.seat
  bubble_over_eye  a speech bubble moved onto the animal's eye
                                                  -> visible.bubble_over_face

OUTDIR/faults.json has, for each: the frames, the checks tripped with
their worst value, limit, frame and frame ranges, and whether its own
check tripped.  OUTDIR/NAME.png is the picture at the worst frame of
its own check.  Exits 1 unless every applicable fault trips its own.
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

from trace_replay import Replay

from . import checks as C
from . import sample, store

METER = (0.0, 0.042)
OWN = dict(collapse_leg="proportion.bone", slide_hoof="foot.drift",
           hide_face="visible.face", wrong_scale="proportion.scale",
           detach_meter="prop.socket", lift_rider="ride.seat",
           bubble_over_eye="visible.bubble_over_face")


def _curves(obj, path, index=None):
    ad = obj.animation_data
    if not ad or not ad.action:
        return []
    return [fc for fc in ad.action.fcurves if fc.data_path == path
            and (index is None or fc.array_index == index)]


def plan(T, meta):
    """What each fault needs from this scene, or why it cannot be
    applied: {fault: dict(...)} / {fault: "reason"}."""
    fps_t = int(T.get("fps", 15))
    per = meta["fps"] // fps_t
    b = lambda f: 1 + per * f                              # noqa: E731
    rigs = meta["rigs"]
    walks = []
    for e in T["events"]:
        p = e.get("params") or {}
        who = e.get("who") or p.get("who")
        if e["event"] == "step" and e["action"] == "trot_to" \
                and p.get("gait") == "straight" and who in rigs \
                and (e.get("frames") or 0) >= 12:
            walks.append((who, e["frame"], e["frame"] + e["frames"]))
    out = {}
    R = Replay(T)

    def on_screen(who, f):
        cam, x = R.camera(f), R.joints(who, f)["spine_mid"][0]
        return abs(x - cam["center"][0]) < 0.35 * cam["width"]

    def first_seen(who, f, last, n=12):
        """The first trace frame from *f* with *who* in the picture for
        *n* frames; *f* if there is none before *last*."""
        for g in range(f, max(f, last - n) + 1):
            if all(on_screen(who, h) for h in range(g, g + n + 1)):
                return g
        return f

    # the first walk with a stretch of 32 trace frames in the picture
    start = None
    for who, f0, f1 in walks:
        for f in range(f0, f1 - 11):
            if all(on_screen(who, g) for g in range(f, min(f + 32, f1))):
                start = start or (who, f, f1)
                break
    if walks:
        who, f0, f1 = start or walks[0]
        win = (b(f0), min(b(f0) + 64, b(f1)))
        out["collapse_leg"] = dict(who=who, frames=win)
        out["slide_hoof"] = dict(who=who, frames=win)
        out["hide_face"] = dict(who=who, frames=win) \
            if rigs[who]["skinned"] else "the animal has no finished skin"
        out["wrong_scale"] = dict(who=who, frames=(b(f1) + 2, b(f1) + 13))
    else:
        for k in ("collapse_leg", "slide_hoof", "hide_face", "wrong_scale"):
            out[k] = "no solved walk of a rigged animal in the scene"
    ride = next((c for c in T.get("constraints") or []
                 if c["type"] == "root_lock" and c.get("target") in rigs
                 and c["f1"] - c["f0"] > 12), None)
    if ride:
        a = b(first_seen(ride["target"], ride["f0"]
                         + int(ride.get("blend") or 0) + 2, ride["f1"]))
        out["lift_rider"] = dict(who=ride["who"], frames=(a, a + 24))
    else:
        out["lift_rider"] = "nobody rides a rigged animal"
    meter = None
    for rec in T.get("prop_objects") or []:
        for t, cur in rec.get("attachments") or []:
            if cur and cur.get("kind") == "character" \
                    and cur.get("to") in rigs and str(rec["id"]) \
                    in meta["props"]:
                meter = meter or (rec, t, cur["to"])
    if meter:
        rec, t, who = meter
        a = b(first_seen(who, int(round(t * fps_t)) + 12,
                         int(round(T["duration"] * fps_t)) - 14))
        out["detach_meter"] = dict(prop=rec["id"], who=who,
                                   frames=(a, a + 24))
    else:
        out["detach_meter"] = "no prop is carried by a rigged animal"
    bub = None
    for bb in T.get("bubbles") or []:
        t0 = next((t for t, on in bb.get("visibility") or [] if on), None)
        if t0 is not None and bb.get("owner") in rigs \
                and rigs[bb["owner"]]["skinned"] \
                and bb["id"] in meta["bubbles"]:
            bub = bub or (bb, t0)
    if bub:
        bb, t0 = bub
        a = b(int(round(t0 * fps_t)) + 4)
        out["bubble_over_eye"] = dict(bubble=bb["id"], who=bb["owner"],
                                      frames=(a, a + 12))
    else:
        out["bubble_over_eye"] = "a finished animal has no speech bubble"
    return out


def apply(name, spec):
    """Break the open scene.  Returns a sentence saying what was done."""
    sc = bpy.context.scene
    b0, b1 = spec["frames"]
    if name == "collapse_leg":
        arm = sc.objects[spec["who"] + ".quad"]
        fcs = _curves(arm, 'pose.bones["fl_hip"].scale', 1)
        for fc in fcs:
            for kp in fc.keyframe_points:
                if b0 <= kp.co[0] <= b1:
                    kp.co[1] *= 0.7
            fc.update()
        return f"upper left foreleg of {spec['who']} at 0.7 of its length"
    if name == "slide_hoof":
        # the skin is bound by an Armature modifier and is not a child
        # of the rig: both are pushed, so the picture slides
        for name in (spec["who"] + ".quad", spec["who"] + ".quad.proxy"):
            obj = sc.objects.get(name)
            if obj is None:
                continue
            for b, x in ((b0, 0.0), (b0 + 6, 0.0), (b0 + 12, 0.03),
                         (b1, 0.03)):
                obj.location.x = x
                obj.keyframe_insert("location", index=0, frame=b)
            for fc in _curves(obj, "location", 0):
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        return (f"{spec['who']} pushed 0.03 along the road over Blender "
                f"{b0 + 6} to {b0 + 12}")
    if name == "hide_face":
        skin = sc.objects[spec["who"] + ".quad.proxy"]
        for fc in _curves(skin, "hide_render"):
            fc.mute = True
        skin.hide_render = True
        return f"the finished skin of {spec['who']} is not rendered"
    if name == "wrong_scale":
        arm = sc.objects[spec["who"] + ".quad"]
        sc.frame_set(b0)
        dg = bpy.context.evaluated_depsgraph_get()
        e = arm.evaluated_get(dg)
        paws = [e.matrix_world @ e.pose.bones[leg + "_paw"].head
                for leg in C.LEGS]
        p = sum(paws, Vector()) / 4
        s = 1.15
        arm.scale = (s, s, s)
        arm.location = p * (1 - s)
        return f"the rig of {spec['who']} at 1.15 times its size"
    if name == "detach_meter":
        tag = next(o for o in bpy.data.objects
                   if o.name.startswith("prop.")
                   and o.name.endswith("." + str(spec["prop"]))
                   and o.type == "EMPTY")
        fcs = _curves(tag, "location", 2)
        for fc in fcs:                 # delta_location is keyed too
            for kp in fc.keyframe_points:
                kp.co[1] += 0.06
                kp.handle_left[1] += 0.06
                kp.handle_right[1] += 0.06
            fc.update()
        if not fcs:
            tag.location.z += 0.06
        return f"{tag.name} raised 0.06 off {spec['who']}"
    if name == "lift_rider":
        root = sc.objects[spec["who"]]
        fcs = _curves(root, "location", 2)
        for fc in fcs:
            for kp in fc.keyframe_points:
                kp.co[1] += 0.03
                kp.handle_left[1] += 0.03
                kp.handle_right[1] += 0.03
            fc.update()
        if not fcs:
            root.location.z += 0.03
        return f"{spec['who']} raised 0.03 off the saddle"
    if name == "bubble_over_eye":
        root = sc.objects[f"bubble.{spec['bubble']}"]
        box = sc.objects[f"bubble.{spec['bubble']}.box"]
        skin = sc.objects[spec["who"] + ".quad.proxy"]
        sc.frame_set(b0)
        dg = bpy.context.evaluated_depsgraph_get()
        e = skin.evaluated_get(dg)
        feats = sample.feature_sets(skin)
        co = np.empty(len(e.data.vertices) * 3, dtype=np.float32)
        e.data.vertices.foreach_get("co", co)
        xyz = co.reshape(-1, 3)
        cam = sc.camera.evaluated_get(dg)
        view = -Vector(cam.matrix_world.col[2].xyz).normalized()

        def depth(v):
            return Vector(v).dot(view)

        eyes = [Vector(xyz[feats[k]].mean(0).tolist())
                for k in ("eye_near", "eye_far")]
        eye = min(eyes, key=depth)                 # the camera's side
        bx = box.evaluated_get(dg)
        center = sum((bx.matrix_world @ Vector(c) for c in bx.bound_box),
                     Vector()) / 8
        d = eye - center
        d -= view * d.dot(view)
        root.delta_location = d
        return (f"bubble {spec['bubble']} moved {d.length:.2f} onto the "
                f"eye of {spec['who']}")
    raise ValueError(name)


def measure(T, spec, pad=2):
    b0, b1 = spec["frames"]
    sc = bpy.context.scene
    lo, hi = max(sc.frame_start, b0 - pad), min(sc.frame_end, b1 + pad)
    D = sample.collect(T, lo, hi)
    D["meta"] = json.loads(str(D["meta"]))
    return C.film(C.Scene(D, T), METER)


def render(path, frame, res=(640, 360)):
    sc = bpy.context.scene
    sc.frame_set(int(frame))
    r = sc.render
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"
    r.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def run(blend, trace, dest, only=None, images=True):
    T = store.load_trace(trace)
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    D0 = sample.collect(T, 1, 1, rays=False)
    meta = json.loads(str(D0["meta"]))
    todo = plan(T, meta)
    out = {}
    for name, spec in todo.items():
        if only and name not in only:
            continue
        if isinstance(spec, str):
            out[name] = dict(applied=False, reason=spec)
            print(f"{name}: not applicable ({spec})")
            continue
        bpy.ops.wm.open_mainfile(filepath=str(blend))
        before = {(f["check"], f["who"]): f for f in measure(T, spec)}
        what = apply(name, spec)
        after = measure(T, spec)
        tripped = []
        for f in after:
            was = before.get((f["check"], f["who"]))
            if f["ok"] is not False:
                continue
            old = set() if was is None or was["ok"] is not False else {
                b for a, z in was["over"] for b in range(a, z + 1)}
            new = {b for a, z in f["over"] for b in range(a, z + 1)}
            if was is None or was["ok"] is not False or new - old:
                tripped.append({k: f[k] for k in (
                    "check", "who", "worst", "limit", "at", "over",
                    "frames")})
        own = [t for t in tripped if t["check"] == OWN[name]]
        row = dict(applied=True, what=what, frames=list(spec["frames"]),
                   own=OWN[name], own_tripped=bool(own),
                   tripped=tripped,
                   already_failing=sorted(
                       f"{c} {w}" for (c, w), f in before.items()
                       if f["ok"] is False))
        if images and own:
            png = dest / f"{name}.png"
            mid = sum(spec["frames"]) // 2
            shot = min((b for a, z in own[0]["over"]
                        for b in range(a, z + 1)),
                       key=lambda b: abs(b - mid))
            render(png, shot)
            row["image_frame"] = shot
            row["image"] = png.name
        out[name] = row
        others = sorted({t["check"] for t in tripped} - {OWN[name]})
        print(f"{name}: {what}. Own check {OWN[name]}: "
              f"{'TRIPPED' if own else 'NOT TRIPPED'}"
              + (f" (worst {own[0]['worst']:.4g}, limit "
                 f"{own[0]['limit']}, Blender {own[0]['at']})"
                 if own else "")
              + (f". Also: {', '.join(others)}" if others else ""))
    path = dest / "faults.json"
    if only and path.exists():
        out = {**json.loads(path.read_text()), **out}
    path.write_text(json.dumps(out, indent=1))
    return out


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    only = None
    if "--only" in argv:
        only = argv[argv.index("--only") + 1].split(",")
        args.remove(argv[argv.index("--only") + 1])
    out = run(args[0], args[1], args[2], only, "--no-images" not in argv)
    bad = [k for k, v in out.items() if v["applied"]
           and not v["own_tripped"]]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
