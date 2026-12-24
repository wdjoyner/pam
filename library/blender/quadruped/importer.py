"""PAM 11b.2. Drive the 11b.1 quadruped armatures from a trace, in Blender.

trace2blender.py calls add_quadrupeds() when it is given --quadrupeds; a
build without that option never imports this module, so the default and
--parity builds are unchanged.  For each animal named:

* its armature and mechanical proxy are built by the shared rig
  (rig.create, rig.proxy) from the species manifest (contract.load);
* on every Blender frame its 18 joints are the rigid figure's own
  (trace2blender.sample_character, the control), and its facing, drawing
  size, ears and mouth are the trace's face row of the trace frame shown
  (contract.solve, rig.key).  Nothing is re-timed and no gait is solved;
* it stands in a depth lane (Blender y; negative is nearer the camera),
  and its soles reach the film floor (``support_drop``);
* it shows exactly while the rigid animal would, and the rigid animal is
  hidden (kept, with --quadruped-control, for comparison).  The rigid
  animal stays in the file either way: its joint empties carry the props
  and bubbles the trace hangs on the animal, in the same lane.

A rider (a ``root_lock`` constraint of the trace onto the animal: Balaam
on the donkey) is moved into the animal's lane while it rides, with
everything it wears and holds.  It stays the rigid figure it is.

Lanes approved by David (December 24, 2026): Shepard -0.85, the donkey
-1.0 (LANES).  ``--quadruped-lanes name=dy,...`` overrides them.
"""
import math

import numpy as np

if __package__:
    from . import contract as c, rig
else:                                           # pragma: no cover
    import contract as c
    import rig

# asset -> depth lane (Blender y), David's decisions of December 24, 2026
LANES = {"shepard": -0.85, "donkey": -1.0}
ASSETS = {build: asset for asset, build in c.BUILDS.items()}
RIDE_RAMP = 4            # trace frames to leave the lane after a ride


def asset_names(T, spec):
    """[(cast name, asset)] for --quadrupeds SPEC: "auto" (every animal
    of the cast whose build has an asset: sheepdog -> shepard, donkey ->
    donkey), or "name[=asset],...".  Raises for a name that is not an
    animal of the cast, an unknown asset, or an asset of another build."""
    cast = T.get("cast") or {}

    def build_of(name):
        return ((cast.get(name) or {}).get("animal") or {}).get("build")

    if spec == "auto":
        return [(n, ASSETS[build_of(n)]) for n in cast
                if build_of(n) in ASSETS]
    out = []
    for item in spec.split(","):
        item = item.strip()
        if not item:
            continue
        name, _, asset = item.partition("=")
        if name not in cast or not build_of(name):
            raise ValueError(f"--quadrupeds: {name} is not an animal of "
                             f"the cast")
        asset = asset or ASSETS.get(build_of(name))
        if asset not in c.BUILDS:
            raise ValueError(f"--quadrupeds: no quadruped asset for {name} "
                             f"(build {build_of(name)})")
        if c.BUILDS[asset] != build_of(name):
            raise ValueError(f"--quadrupeds: asset {asset} is a "
                             f"{c.BUILDS[asset]}, and {name} is a "
                             f"{build_of(name)}")
        out.append((name, asset))
    return out


def parse_lanes(spec, names):
    """{cast name: lane} from LANES and "--quadruped-lanes name=dy,..."."""
    lanes = {name: LANES[asset] for name, asset in names}
    for item in (spec or "").split(","):
        item = item.strip()
        if not item:
            continue
        name, _, dy = item.partition("=")
        if name not in lanes:
            raise ValueError(f"--quadruped-lanes: {name} is not one of the "
                             f"animals of --quadrupeds")
        try:
            lanes[name] = float(dy)
        except ValueError:
            raise ValueError(f"--quadruped-lanes: {item}: not a number")
        if not math.isfinite(lanes[name]):
            raise ValueError(f"--quadruped-lanes: {item}: not a number")
    return lanes


def trace_frame(b, fps, fps_t):
    """The trace frame shown on Blender frame *b* (1 + 2f at 30 fps)."""
    return int(math.floor((b - 1) * fps_t / fps + 1e-6))


def facing_of(J, before, after):
    """Which way an animal faces on a frame between two trace frames
    whose faces say *before* and *after*.  When they agree, that; at a
    turn, the one the body itself points (its chest ahead of its
    rump), so a frame that has the turned joints is not solved as if
    it still faced the old way."""
    if before == after:
        return before
    dx = J["spine_front"][0] - J["spine_rear"][0]
    if abs(dx) < 1e-9:
        return before
    return "right" if dx > 0 else "left"


def samples(T, R, name, X, frames, fps):
    """What contract.solve needs on each of *frames* (Blender frames):
    [{"b", "f", "joints", "facing", "k", "face"}].  *X* is the control's
    joints on those frames, (n, joints, 2)."""
    info = T["cast"][name]
    animal = info["animal"]
    joints = info["joints"]
    fps_t = int(T.get("fps", 15))
    last = int(math.floor(float(T["duration"]) * fps_t + 0.5))
    out = []
    for i, b in enumerate(frames):
        f = trace_frame(b, fps, fps_t)
        on_trace = abs((b - 1) * fps_t / fps - f) < 1e-6
        face = R.face(name, f)
        J = {j: (float(X[i, n, 0]), float(X[i, n, 1]))
             for n, j in enumerate(joints)}
        facing = face.get("facing", animal["facing"])
        if not on_trace and f < last:
            nxt = R.face(name, f + 1)
            facing = facing_of(J, facing, nxt.get("facing", animal["facing"]))
            if facing != face.get("facing", animal["facing"]):
                face = nxt                  # the turn has happened
        out.append(dict(b=int(b), f=f, joints=J, facing=facing,
                        k=float(face.get("k", animal["size"])), face=face))
    return out


def riders(T, names):
    """The rides of the trace on the animals of *names*:
    [{"who", "on", "f0", "f1", "blend", "joint", "socket", "offset"}]
    (a ``root_lock`` constraint whose target is one of them)."""
    on = {name for name, _ in names}
    out = []
    for con in T.get("constraints") or []:
        if con.get("type") == "root_lock" and con.get("target") in on \
                and con.get("who") in (T.get("cast") or {}):
            out.append(dict(who=con["who"], on=con["target"],
                            f0=int(con["f0"]), f1=int(con["f1"]),
                            blend=int(con.get("blend") or 0),
                            joint=con.get("joint"),
                            socket=con.get("socket"),
                            offset=list(con.get("offset") or (0.0, 0.0))))
    return out


def lane_keys(rides, lanes, who, last):
    """[(trace frame, lane)] for rider *who*: in the animal's lane from
    the frame the lock holds (f0 + blend), moving into it while the
    lock blends in, and out of it over RIDE_RAMP frames after the
    release.  Joined by straight lines."""
    keys = [(0, 0.0)]
    for r in sorted((r for r in rides if r["who"] == who),
                    key=lambda r: r["f0"]):
        lane = lanes[r["on"]]
        a, b = r["f0"], min(r["f0"] + max(r["blend"], 1), r["f1"])
        rows = [(a, 0.0), (b, lane), (r["f1"], lane)]
        if r["f1"] < last:                  # (a ride to the end stays)
            rows.append((min(r["f1"] + RIDE_RAMP, last), 0.0))
        for f, y in rows:
            if f > keys[-1][0]:
                keys.append((f, y))
            elif f == keys[-1][0]:
                keys[-1] = (f, y)
    return keys


def follow_depth(bpy, root):
    """Everything hung on the joints of the figure whose root is *root*
    (a prop, a garment, a face, a floating name: a Copy Location onto
    one of its joint empties that leaves y alone) now copies y as well,
    so it stays with the figure when the figure changes lane.  Its own
    y stays as an offset.  Returns how many constraints were changed."""
    mine = {o for o in bpy.data.objects if o.parent is root}
    mine.add(root)
    n = 0
    for o in bpy.data.objects:
        for con in o.constraints:
            # (with "offset" on, as the builder makes them, the object's
            # own y, its depth layer, is kept and the joint's is added)
            if con.type == "COPY_LOCATION" and con.target in mine \
                    and con.use_offset and not con.use_y:
                con.use_y = True
                n += 1
    return n


def lane_at(keys, f):
    """The lane of rows [(trace frame, y)] on trace frame *f*."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (fa, ya), (fb, yb) in zip(keys, keys[1:]):
        if f <= fb:
            return ya + (yb - ya) * (f - fa) / float(fb - fa)
    return keys[-1][1]


def owner_at(T, by_name, rec, t, depth=0):
    """The character prop *rec* is on at time *t* (worn, held, or on a
    prop that is), or None: the trace's "attachments" rows, the last
    one at or before *t*."""
    cur = None
    for row in rec.get("attachments") or ():
        if row[0] > t + 1e-6:
            break
        cur = row[1]
    if not cur:
        return None
    if cur.get("kind") == "character":
        return cur.get("to")
    other = by_name.get(cur.get("to"))
    if other is None or other is rec or depth > 4:
        return None
    return owner_at(T, by_name, other, t, depth + 1)


def follow_props(bpy, T, lanes, fps, last):
    """Move every prop the trace puts on a figure that has a lane (the
    meter between the donkey's ears, Balaam's tunic and sleeves) into
    that lane while it is on the figure.  *lanes* maps a cast name to
    its rows [(trace frame, y)].  A prop that already follows its
    figure's joints in depth (follow_depth) is left alone.  Its own y,
    its depth layer, is kept: the lane is added as a delta.  Returns
    {prop tag: frames keyed}."""
    fps_t = int(T.get("fps", 15))
    recs = T.get("prop_objects") or []
    by_name = {r["name"]: r for r in recs}
    out = {}
    for rec in recs:
        ys = []
        for f in range(last + 1):
            who = owner_at(T, by_name, rec, f / fps_t)
            ys.append(lane_at(lanes[who], f) if who in lanes else 0.0)
        if not any(ys):
            continue
        tag = f"prop.{rec['name']}.{rec['id']}"
        tops = [o for o in bpy.data.objects
                if (o.name == tag or o.name.startswith(tag + "."))
                and (o.parent is None
                     or not o.parent.name.startswith(tag))]
        if not tops or any(con.type == "COPY_LOCATION" and con.use_y
                           and con.use_offset
                           for o in tops for con in o.constraints):
            continue
        rows = [(f, y) for f, y in enumerate(ys)
                if f in (0, last) or y != ys[f - 1] or y != ys[f + 1]]
        for o in tops:
            if len({y for _, y in rows}) == 1:
                o.delta_location.y = rows[0][1]
                continue
            for f, y in rows:
                o.delta_location.y = y
                o.keyframe_insert("delta_location", index=1,
                                  frame=1.0 + f * fps / fps_t)
            for fc in o.animation_data.action.fcurves:
                if fc.data_path == "delta_location":
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"
        out[tag] = len(rows)
    return out


def set_lane(root, keys, fps, fps_t):
    """Put a figure's root in a lane: constant when *keys* has one row,
    else keyed, straight lines between rows of (trace frame, y)."""
    if len(keys) == 1:
        root.location.y = keys[0][1]
        return
    for f, y in keys:
        root.location.y = y
        root.keyframe_insert("location", index=1,
                             frame=1.0 + f * fps / fps_t)
    for fc in root.animation_data.action.fcurves:
        if fc.data_path == "location" and fc.array_index == 1:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    root.location.y = keys[0][1]


def hide(objs):
    """Hide *objs* for good: no visibility keys, never rendered."""
    for o in objs:
        ad = o.animation_data
        if ad and ad.action:
            for fc in [fc for fc in ad.action.fcurves
                       if fc.data_path in ("hide_render", "hide_viewport")]:
                ad.action.fcurves.remove(fc)
        o.hide_render = True
        o.hide_viewport = True


def add_quadrupeds(bpy, sc, T, opt, names, sample, key_visibility, roots,
                   rigid, vis):
    """Build and key the armatures of *names* ([(cast name, asset)]).

    sample(name, frames) gives the rigid figure's world joints, (n,
    joints, 2), on Blender frames; key_visibility is trace2blender's.
    *roots* maps a cast name to its rigid figure's root empty, *rigid*
    to its rigid meshes, *vis* to its visibility rows [(t, shown)].
    Returns {name: stats}."""
    import trace_replay
    R = trace_replay.Replay(T)
    fps, fps_t = opt.fps, int(T.get("fps", 15))
    last = int(math.floor(float(T["duration"]) * fps_t + 0.5))
    frames = np.arange(1, sc.frame_end + 1)
    lanes = parse_lanes(getattr(opt, "quadruped_lanes", None), names)
    drop = float(getattr(opt, "quadruped_drop", 0.0))
    control = bool(getattr(opt, "quadruped_control", False))
    stats = {}
    for name, asset in names:
        m = c.load(asset)
        info = T["cast"][name]
        lane = lanes[name]
        arm = rig.create(m, name + ".quad", sc.collection)
        skin = rig.proxy(arm, m, support_drop=drop)
        X = np.asarray(sample(name, frames), float)
        rows = samples(T, R, name, X, frames, fps)
        radius = float(info.get("head_radius", 0.25))
        seen = {"left": 0, "right": 0}
        for s in rows:
            p = c.solve(m["build"], s["joints"], s["facing"], s["k"],
                        s["face"], radius, lane, support_drop=drop)
            rig.key(arm, m, p, s["k"], s["b"])
            seen[s["facing"]] += 1
        rig.finish(arm)
        key_visibility([arm, skin], vis[name], fps)
        arm["pam_character"] = name
        arm["pam_lane"] = lane
        arm["pam_support_drop"] = drop
        arm["pam_head_radius"] = radius
        arm["pam_parity"] = bool(getattr(opt, "parity", False))
        # the rigid animal: in the same lane (it carries the props the
        # trace hangs on the animal), hidden unless kept as a control
        set_lane(roots[name], [(0, lane)], fps, fps_t)
        followed = follow_depth(bpy, roots[name])
        if not control:
            hide(rigid[name])
        stats[name] = dict(
            asset=asset, version=m["version"], bones=len(m["bones"]),
            frames=len(rows), lane=lane, support_drop=drop,
            facing=seen, k=sorted({round(s["k"], 4) for s in rows}),
            control="shown" if control else "hidden", followed=followed)
    rides = riders(T, names)
    rows = {name: [(0, lanes[name])] for name, _ in names}
    for who in sorted({r["who"] for r in rides}):
        if who in dict(names):
            continue
        keys = lane_keys(rides, lanes, who, last)
        set_lane(roots[who], keys, fps, fps_t)
        rows[who] = keys
        stats.setdefault("_riders", {})[who] = dict(
            on=sorted({r["on"] for r in rides if r["who"] == who}),
            lane=[[f, y] for f, y in keys],
            followed=follow_depth(bpy, roots[who]))
    moved = follow_props(bpy, T, rows, fps, last)
    if moved:
        stats["_props"] = moved
    return stats
