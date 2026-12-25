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


def skin_names(names, spec):
    """The animals of *names* ([(cast name, asset)]) that --quadruped-skins
    SPEC dresses: "auto" (all), "name,...", or None (none)."""
    if not spec:
        return []
    if spec == "auto":
        return list(names)
    wanted = [item.strip() for item in spec.split(",") if item.strip()]
    for name in wanted:
        if name not in dict(names):
            raise ValueError(f"--quadruped-skins: {name} is not one of the "
                             f"animals of --quadrupeds")
    return [(name, asset) for name, asset in names if name in wanted]


def dress(sc, replay, name, asset):
    """Put the finished skin of *asset* (its skin.py) on an animal already
    built and keyed, and key its eyes.  Returns its number of vertices."""
    import importlib
    from library.blender.quadruped import sculpt
    skin = importlib.import_module(f"library.blender.{asset}.skin")
    obj = skin.dress(sc.objects[name + ".quad"])
    sculpt.follow_eyes(sc, obj, replay, name)
    return len(obj.data.vertices)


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


def ride_lane(rides, lanes, who, f, last):
    """The depth of rider *who* on trace frame *f*.  Each ride pulls the
    rider toward its animal's lane with a weight: 0 before the lock
    starts, rising to 1 while the lock blends in (at once when the
    blend is 0), 1 while it holds, and falling to 0 over RIDE_RAMP
    frames after the release (a ride that lasts to the end of the scene
    never lets go). An active lock overrides any release ramp, even
    when a rider switches to a shallower lane."""
    best = 0.0
    locked = None
    for r in rides:
        if r["who"] != who:
            continue
        f0, f1, blend = r["f0"], r["f1"], max(int(r["blend"]), 0)
        hold = min(f0 + blend, f1)
        if f < f0:
            w = 0.0
        elif f < hold:
            w = (f - f0) / float(hold - f0)
        elif f <= f1 or f1 >= last:
            # The previous mount can be farther from zero even while
            # releasing. Respect the new lock even in lane zero.
            if locked is None or f0 >= locked[0]:
                locked = (f0, lanes[r["on"]])
            continue
        else:
            w = max(0.0, 1.0 - (f - f1) / float(RIDE_RAMP))
        y = w * lanes[r["on"]]
        if abs(y) > abs(best):
            best = y
    return best if locked is None else locked[1]


def lane_keys(rides, lanes, who, last):
    """[(trace frame, lane)] for rider *who*: ride_lane on every trace
    frame, with the rows a straight line through their neighbors would
    give left out.  Joined by straight lines they give ride_lane back
    on every trace frame."""
    if not any(r["who"] == who for r in rides):
        return [(0, 0.0)]
    ys = [ride_lane(rides, lanes, who, f, last) for f in range(last + 1)]
    keys = [(0, ys[0])]
    for f in range(1, last):
        if abs(ys[f + 1] - 2 * ys[f] + ys[f - 1]) > 1e-9:
            keys.append((f, ys[f]))
    if last > 0:
        keys.append((last, ys[last]))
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


FLOOR_FIT = 0.06         # the most a drop is changed to reach the floor


def floor_drop(paw, floor, base):
    """The support drop that puts an animal's soles on the floor.

    *paw* is the lowest height its paws reach in the trace and *floor*
    the builder's floor when the animal first shows.  The builder lays
    the floor *base* under the lowest foot on stage, so the answer is
    *base* when the animal is the lowest.  Where the people stand a
    little higher than the animal is authored (Abraham Scene 6: 0.016)
    the soles would sink by that much, so the drop is shortened by it;
    the traced joints do not move.  A floor more than FLOOR_FIT from
    where *base* expects it is another level of the set (a platform, a
    floor parked out of sight): *base* is kept."""
    if floor is None or paw is None:
        return base
    fit = paw - floor
    return fit if abs(fit - base) <= FLOOR_FIT and fit >= 0 else base


def first_shown(vis):
    """The time an animal first shows, from its rows [(t, shown)]."""
    return next((t for t, on in vis if on), None)


def lowest_paw(T, name):
    """The lowest height the animal's paws reach in the trace."""
    info = T["cast"][name]
    paws = [j for j in info["joints"] if j.endswith("_paw")]
    poses = [T["initial"].get(name) or {}]
    poses += [p.get("to") or {} for p in T["tracks"].get(name, [])]
    ys = [pose[j][1] for pose in poses for j in paws if j in pose]
    return min(ys) if ys else None


def node_materials(bpy, obj):
    """Give the proxy's plain materials a node surface of the same
    color, so that they can be faded (trace2blender's fade mixes a
    material's node surface with a transparent one)."""
    for slot in obj.material_slots:
        m = slot.material
        if m is None or m.use_nodes:
            continue
        color = tuple(m.diffuse_color)
        rough, metal = m.roughness, m.metallic
        m.use_nodes = True
        bsdf = next((n for n in m.node_tree.nodes
                     if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal


HEAD_RAISE = 0.042       # what an 8 degree tilt takes off 0.3 of depth


def on_head(by_name, rec, t, animals, depth=0):
    """The animal on whose head-top socket prop *rec* stands at time *t*,
    by itself or on a prop that does (what the meter prints), or None."""
    cur = None
    for row in rec.get("attachments") or ():
        if row[0] > t + 1e-6:
            break
        cur = row[1]
    if not cur:
        return None
    if cur.get("kind") == "character":
        return cur.get("to") if cur.get("socket") == "head_top" \
            and cur.get("to") in animals else None
    other = by_name.get(cur.get("to"))
    if other is None or other is rec or depth > 4:
        return None
    return on_head(by_name, other, t, animals, depth + 1)


def seat_on_head(bpy, T, lanes, fps, last):
    """Stand what an animal carries on its head (the taxi meter) on the
    middle of a finished head.  The builder gives a prop drawn behind its
    owner a depth of its own, 0.3 behind, which leaves the meter in the
    air beyond the far ear.  It comes forward by that much, between the
    ears, and up by HEAD_RAISE, so that under the film's tilt it keeps
    its place on the screen (David, December 25, 2026).  *lanes* maps an
    animal to its depth.  Returns {prop tag: shift in depth}."""
    from trace2blender import _id_fcurves
    fps_t = int(T.get("fps", 15))
    recs = T.get("prop_objects") or []
    by_name = {r["name"]: r for r in recs}
    out = {}
    base = {}
    for rec in recs:                    # each animal's own prop comes first
        tag = f"prop.{rec['name']}.{rec['id']}"
        root = bpy.data.objects.get(tag)
        who = [on_head(by_name, rec, f / fps_t, lanes)
               for f in range(last + 1)]
        if root is None or not any(who):
            continue
        for w, f in zip(who, range(last + 1)):
            if w and w not in base:
                base[w] = -_curve_value(root, "location", 1,
                                        1.0 + f * fps / fps_t,
                                        root.location.y)
        was = [_curve_value(root, "delta_location", 1, 1.0 + f * fps / fps_t,
                            root.delta_location.y) for f in range(last + 1)]
        rows = [(f, was[f] + (base[w] if w else 0.0),
                 HEAD_RAISE if w else 0.0) for f, w in enumerate(who)]
        for fc in [fc for fc in _id_fcurves(root)
                   if fc.data_path == "delta_location"]:
            root.animation_data.action.fcurves.remove(fc)
        for i, (f, y, z) in enumerate(rows):
            if 0 < i < last and rows[i - 1][1:] == (y, z) == rows[i + 1][1:]:
                continue
            root.delta_location.y, root.delta_location.z = y, z
            for axis in (1, 2):
                root.keyframe_insert("delta_location", index=axis,
                                     frame=1.0 + f * fps / fps_t)
        for fc in _id_fcurves(root):
            if fc.data_path == "delta_location":
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        root["pam_head_raise"] = HEAD_RAISE
        out[tag] = round(base[next(w for w in who if w)], 4)
    return out


def _curve_value(obj, path, index, frame, default):
    ad = obj.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == path and fc.array_index == index:
                return fc.evaluate(frame)
    return default


def tail_tip(tail):
    """Index of the tip of a bubble's tail [[x, y] x3]: the corner that
    is not on the box's edge (the other two share a height)."""
    ys = sorted(p[1] for p in tail)
    return max(range(3), key=lambda i: abs(tail[i][1] - ys[1]))


def aim_tails(bpy, T, lanes, fps):
    """Point each speech bubble's tail at its speaker in the lane.

    A bubble is a panel in front of the cast, placed so that it shows
    where Manim draws it for a speaker at the people's depth.  Under
    the tilted camera a speaker *lane* nearer is drawn lane * sin(tilt)
    lower on the screen, so the tail's tip is moved by that much in the
    panel (over the panel's scale).  The box, border and text are not
    touched.  The lane and tilt are those of the bubble's first frame
    on screen.  Returns {bubble id: shift on screen}."""
    fps_t = int(T.get("fps", 15))
    out = {}
    for b in T.get("bubbles") or []:
        who, tail = b.get("owner"), b.get("tail") or []
        ob = bpy.data.objects.get(f"bubble.{b['id']}.tail")
        root = bpy.data.objects.get(f"bubble.{b['id']}")
        if who not in lanes or len(tail) != 3 or ob is None or root is None:
            continue
        t0 = next((t for t, on in b.get("visibility") or [] if on), None)
        if t0 is None:
            continue
        lane = lane_at(lanes[who], int(round(t0 * fps_t)))
        frame = 1.0 + t0 * fps
        tilt = -_curve_value(root, "rotation_euler", 0, frame,
                             root.rotation_euler[0])
        scale = _curve_value(root, "scale", 2, frame, root.scale[2])
        shift = lane * math.sin(tilt)
        if abs(shift) < 1e-9 or abs(scale) < 1e-9:
            continue
        ob.data.vertices[tail_tip(tail)].co.z += shift / scale
        ob.data.update()
        out[b["id"]] = round(shift, 6)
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
                   rigid, vis, fade=None, floor_at=None):
    """Build and key the armatures of *names* ([(cast name, asset)]).

    sample(name, frames) gives the rigid figure's world joints, (n,
    joints, 2), on Blender frames; key_visibility is trace2blender's.
    *roots* maps a cast name to its rigid figure's root empty, *rigid*
    to its rigid meshes, *vis* to its visibility rows [(t, shown)].
    fade(objs, name) is trace2blender's fade for a figure that has
    "opacity" moves (it returns the number of materials keyed, 0 for a
    figure that does not fade); floor_at(t) the builder's floor height.
    Returns {name: stats}."""
    import trace_replay
    R = trace_replay.Replay(T)
    fps, fps_t = opt.fps, int(T.get("fps", 15))
    last = int(math.floor(float(T["duration"]) * fps_t + 0.5))
    frames = np.arange(1, sc.frame_end + 1)
    lanes = parse_lanes(getattr(opt, "quadruped_lanes", None), names)
    base = float(getattr(opt, "quadruped_drop", 0.0))
    control = bool(getattr(opt, "quadruped_control", False))
    stats = {}
    for name, asset in names:
        m = c.load(asset)
        info = T["cast"][name]
        lane = lanes[name]
        t_on = first_shown(vis[name])
        floor = floor_at(t_on) if floor_at and t_on is not None else None
        drop = floor_drop(lowest_paw(T, name), floor, base)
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
        faded = 0
        if fade is not None and (T.get("opacity") or {}).get(name):
            node_materials(bpy, skin)
            faded = fade([skin], name + ".quad")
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
            frames=len(rows), lane=lane, support_drop=round(drop, 6),
            faded=faded,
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
    tails = aim_tails(bpy, T, rows, fps)
    if tails:
        stats["_tails"] = tails
    return stats
