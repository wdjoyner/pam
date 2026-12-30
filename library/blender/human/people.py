"""PAM 12e. The finished people of a film, inside Blender.

trace2blender.py calls add_people() when it is given --people; a build
without that option never imports this module.  For each person named:

* one turning body (turning.py) with the clothes of bodies.py and the head
  of heads.py, keyed on every Blender frame from the same joints as
  today's figure, which is hidden with what it wears.  Today's figure
  stays in the file: its joint empties carry the props and the bubbles;
* the props a person holds or wears are moved in depth to where the hand,
  the hip or the shoulder of the new body is (seat_props);
* two people who pass each other are kept apart: the bigger one steps
  back while they are at the same place in the picture (lanes).

Everything keeps its place in the picture, seen level.
"""
import math

import numpy as np

from . import (armature, astride, bodies, faces, heads, importer, plain, pose,
               turning, wear)

SOLE = 0.12                      # an ankle's joint over the floor, world
RAMP = 7                         # frames over which a hand's depth eases
LANE_EASE = 25                   # and over which somebody steps back
CARRIED = ("belt",)              # constraints of one who carries the other
RIDER = -1.0                     # a rider is where the donkey is, in depth
AHEAD = -0.2                     # in front of scenery: everybody's place
FORWARD = -2.3                   # as far as anybody comes forward: room
                                 # for three in profile on one spot
BY_ANIMAL = -0.3                 # and as far as one goes behind an animal
HEAD = 0.57                      # half a head's breadth in the picture, of S


def names_of(T, spec):
    """[(cast name, person file)] for --people SPEC: "auto" (everybody
    with a file that has a body), or "name[=file],...".  A file's "cast"
    lists who it is for, when that is not its own name alone: two guards,
    or a stand-in in another size."""
    import json
    have, who_is = set(), {}
    for p in sorted(heads.PEOPLE.glob("*.json")):
        raw = json.loads(p.read_text("utf8"))
        if "body" in raw:
            have.add(p.stem)
            who_is.update({n: p.stem for n in raw.get("cast", [p.stem])})
    cast = T.get("cast") or {}
    if spec == "auto":
        return [(n, who_is[n]) for n, c in cast.items()
                if n in who_is and c.get("class") == "HumanGraph"]
    out = []
    for item in filter(None, (i.strip() for i in spec.split(","))):
        name, _, who = item.partition("=")
        who = who or who_is.get(name, name)
        if name not in cast:
            raise ValueError(f"--people: {name} is not in the cast")
        if who not in have:
            raise ValueError(f"--people: no finished person "
                             f"library/blender/people/{who}.json")
        out.append((name, who))
    return out


def seen_from_behind(name, who):
    """True for a stand-in drawn from the front in PAM but seen from
    behind in the film (its file's "behind")."""
    import json
    raw = json.loads((heads.PEOPLE / f"{who}.json").read_text("utf8"))
    return name in raw.get("behind", ())


def girths(T, name, frames, fps):
    """How round *name* is on every frame: the cast's girth and the steps
    that change it."""
    g, rows = 1.0, []
    for e in T.get("events") or ():
        q = e.get("params") or {}
        if name in (q.get("characters") or {}):
            g = float(q["characters"][name].get("girth") or 1.0)
        if e.get("action") == "reshape" and q.get("who") == name:
            rows.append((e["frame"], max(e.get("frames") or 0, 1),
                         float(q["girth"])))
    f = (frames - 1) * float(T.get("fps", 15)) / fps
    out = np.full(len(frames), g)
    for f0, n, to in rows:
        out = out + (to - out) * heads._smooth((f - f0) / n)
    return out


def _ease(v, n):
    """*v* smoothed over n frames (a bell, so nothing jumps)."""
    w = np.hanning(n + 2)[1:-1]
    return np.convolve(np.pad(v, n // 2, mode="edge"), w / w.sum(), "valid"
                       )[:len(v)]


class Person:
    """One person's joints, turn and place, before anything is built."""

    def __init__(self, T, R, name, who, frames, fps, sample):
        self.name, self.who = name, who
        self.look, self.cloth = heads.load(who), bodies.load(who)
        info = T["cast"][name]
        rows = (T.get("body_scales") or {}).get(name) or [[0, 1., 1., 1.]]
        self.rest = turning.rest_joints(info["build"], rows[0][1] / rows[0][2])
        self.joints = info["joints"]
        self.bones = armature.bones({k: tuple(v) for k, v in
                                     self.rest.items()})
        self.X = np.asarray(sample(name, frames), float)
        self.S = importer.scale_curve(T, name, R, (frames - 1) / fps,
                                      pose.smooth)
        width = 2 * self.rest["rshoulder"][0]
        c = [turning.breadth(pose.points(self.at(i)), width * self.S[i])
             for i in range(len(frames))]
        self.yaw, self.about = turning.yaw_track(c, fps)
        if seen_from_behind(name, who):
            # his back to us: his left is on the picture's other side
            other = [self.joints.index(
                {"l": "r", "r": "l"}[j[0]] + j[1:]
                if j[1:] in ("shoulder", "elbow", "wrist", "hip", "knee",
                             "ankle") else j) for j in self.joints]
            self.X, self.yaw = self.X[:, other], self.yaw + 180.0
        self.girth = girths(T, name, frames, fps)
        fps_t = int(T.get("fps", 15))
        self.on = np.array([R.figure_opacity(name, int(
            (b - 1) * fps_t / fps + 1e-6)) > 0.01 for b in frames])
        self.lane = np.zeros(len(frames))
        self.legs = astride.legs(T, name, frames, fps, self.S,
                                 self.cloth["muscle"])
        self.hands = {k: [np.zeros(len(frames)), np.zeros(len(frames))]
                      for k in "lr"}
        # (one belly for the film: it grows before anybody sees him)
        round_ = bodies.grown(self.cloth, float(self.girth[-1]))
        self.belly = round_["belly"]
        self.chest = round_["depth"] * 1.12 + round_["chest"] * 1.2 \
            + self.belly

    def at(self, i):
        return {j: self.X[i, k] for k, j in enumerate(self.joints)}

    def track(self, joint):
        return self.X[:, self.joints.index(joint)]

    def solve(self, i):
        held = {k: (y[i] - self.lane[i], w[i])
                for k, (y, w) in self.hands.items()}
        P, _ = turning.solid(self.at(i), self.rest, self.bones, self.S[i],
                             self.yaw[i], self.about[i], held, self.chest,
                             self.legs[i])
        return {k: v + [0, self.lane[i], 0] for k, v in P.items()}

    def reach(self, breadth, depth):
        """How far toward us he goes on every frame, from the middle of his
        body: a slab of half breadth and half depth, turned."""
        a = np.radians(self.yaw)
        return self.S * np.sqrt((breadth * np.sin(a)) ** 2
                                + (depth * np.cos(a)) ** 2)

    def hold(self, k, depth, on):
        """His hand *k* at *depth* on the frames *on*, eased."""
        y, w = self.hands[k]
        w1 = _ease(on.astype(float), RAMP)
        fill = np.where(on, depth, np.nan)
        seen = np.flatnonzero(on)
        if not len(seen):
            return
        near = np.interp(np.arange(len(on)), seen, fill[seen])
        take = w1 > w
        y[take], w[take] = near[take], w1[take]


SIDE_HUG = ("hug.upper", "hug.lower")   # mismatched_hug


def in_front_of_scenery(T):
    """True in a film whose hills, walls and steps are cutouts right behind
    the people: nobody can step back there without going behind them."""
    return any(r["name"] in ("hills", "steps", "terrace", "stand_wall")
               for r in T.get("prop_objects") or ())


def _near_animal(T, p, frames, sample):
    """How much *p* is at the same place in the picture as an animal."""
    w = np.zeros(len(p.S))
    x = p.track("neck")[:, 0]
    for name, info in (T.get("cast") or {}).items():
        if info.get("class") == "HumanGraph":
            continue
        X = np.asarray(sample(name, frames), float)[..., 0]
        gap = np.maximum(X.min(1) - x, x - X.max(1)) - .45 * p.S
        w = np.maximum(w, np.clip(1 - gap / .3, 0, 1))
    return w


def lanes(T, people, fps, frames=None, sample=None):
    """Keep people apart who are at the same place in the picture: the
    bigger one goes back, by as much as both are thick; a little less in
    a hug.  Not while he carries the other.  A rider is where the donkey
    is, nearer than everybody.  Where scenery is right behind them, the
    smaller one comes forward instead, but not into an animal."""
    fps_t = float(T.get("fps", 15))
    riding = {}
    for p in people:
        riding[p.name] = astride.weight(T, p.name, np.arange(
            1, len(p.S) + 1), fps)
    order = sorted(people, key=lambda p: float(np.median(p.S)))
    ahead = in_front_of_scenery(T)
    pairs = [(f, b) for a, f in enumerate(order) for b in order[a + 1:]]
    if ahead:                       # the biggest has his place first
        pairs = [(f, b) for a, f in reversed(list(enumerate(order)))
                 for b in order[a + 1:]]
        for p in people:
            p.lane += AHEAD
    for front, back in pairs:
        n = len(front.S)

        def span(p):
            xs = np.stack([p.track(j)[:, 0] for j in (
                "lshoulder", "rshoulder", "lhip", "rhip", "neck")])
            return xs.min(0) - .22 * p.S, xs.max(0) + .22 * p.S
        (l1, h1), (l2, h2) = span(front), span(back)
        gap = np.maximum(l1 - h2, l2 - h1)
        # heads lean out of that: one head against the other, not against
        # a body, which is lower
        a, b = front.track("head"), back.track("head")
        gap = np.minimum(gap, np.hypot(*(a - b)[:, :2].T)
                         - HEAD * (front.S + back.S))
        w = np.clip(-gap / 0.12 + 1.0, 0, 1) * (front.on & back.on) \
            * (riding[front.name] + riding[back.name] <= 0)
        for c in T.get("constraints") or ():
            kind = c["id"].split(".")[0]
            if c.get("f0") is None or c.get("who") not in (
                    front.name, back.name):
                continue
            f0 = max(int(c["f0"] / fps_t * fps) - 6, 0)
            f1 = min(int(c["f1"] / fps_t * fps) + 6, n)
            if kind in CARRIED:
                w[f0:f1] = 0
            elif c["id"] in SIDE_HUG:       # from the side, one arm behind
                w[f0:f1] = np.minimum(w[f0:f1], 0.3)
            elif kind == "hug":
                w[f0:f1] = np.minimum(w[f0:f1], 0.8)
        apart = front.reach(front.rest["rshoulder"][0] + .16,
                            .34 + front.belly) \
            + back.reach(back.rest["rshoulder"][0] + .20,
                         .42 + back.belly)
        # step back before they meet, and return after
        k = LANE_EASE
        wide = np.array([w[max(0, i - k // 2):i + k // 2 + 1].max()
                         for i in range(n)])
        if ahead:
            go = _ease(wide * np.maximum(apart + AHEAD - back.lane, 0),
                       k)
            front.lane = np.minimum(front.lane, AHEAD - go)
            continue
        go = _ease(wide * np.maximum(apart + front.lane, 0), k)
        back.lane = np.maximum(back.lane, go)
    for p in people:
        if ahead:
            p.lane = np.maximum(p.lane, FORWARD)
            if sample is not None:
                w = _ease(_near_animal(T, p, frames, sample), LANE_EASE)
                p.lane = w * np.maximum(p.lane, BY_ANIMAL) + (1 - w) * p.lane
        w = riding[p.name]
        p.lane = w * RIDER + (1 - w) * p.lane


def barbell_depths(T, person, recs, rates, t2b, opt, frames):
    """Depths of the parts of a load on his shoulders, turned with him:
    {part: (depths, on)}.  Its near end is nearer than his chest, its far
    end beyond him."""
    out = {}
    for rec in recs:
        on = np.zeros(len(frames), bool)
        for h in rec.get("holds") or ():
            if h["char"] == person.name and t2b.is_shoulder_load(rec, h):
                b0, b1 = h["t0"] * opt.fps + 1, h["t1"] * opt.fps + 1
                on |= (frames >= b0 - 1e-6) & (frames <= b1 + 1e-6)
        if not on.any():
            continue
        mates = [r for r in recs if r.get("part_of") == rec.get("part_of")]
        xs = [r["initial"][0] for r in mates]
        side = rec["initial"][0] - (max(xs) + min(xs)) / 2
        a = np.radians(person.yaw)
        front = (person.chest * person.S + 0.13) * np.cos(a)
        # the log goes into the stones, not over them
        back = 0.07 if rec.get("part") not in ("left", "right") else 0.0
        out[rec["id"]] = (person.lane - front + back + side * np.sin(a), on)
    return out


def loose_barbell(T, people, recs, rates, t2b, opt, frames, loads):
    """(the same table as barbell_depths, and the part of it that is in his
    hands) for a barbell in somebody's hands or on the ground: in front of
    him, where he takes it up and puts it down, not behind his feet.  Only while it is one: once its log and
    stones are apart, or are an altar, they are where they were."""
    who = {p.name: p for p in people}
    out, gripped = {}, {}
    for rec in recs:
        if not rec.get("part_of"):
            continue
        mates = {r.get("part"): r for r in recs
                 if r.get("part_of") == rec["part_of"]}
        if not {"log", "left", "right"} <= set(mates):
            continue
        at = {k: np.array([t2b.prop_box_at(r, rates, (b - 1) / opt.fps)
                           for b in frames]) for k, r in mates.items()
              if k in ("log", "left", "right")}
        mid = (at["left"] + at["right"]) / 2
        wide = np.abs(at["right"][:, 0] - at["left"][:, 0])
        whole = (np.hypot(*(mid - at["log"])[:, :2].T) < .1) \
            & (np.abs(at["right"][:, 1] - at["left"][:, 1]) < .1) \
            & (np.abs(wide - wide[0]) < .1)
        att = [_attached(r, frames, opt.fps, T) for r in mates.values()]
        holders = [who[a[0]] for rows in att for a in rows
                   if a is not None and a[0] in who]
        if not holders:
            continue
        p = max(holders, key=holders.count)
        front = p.chest * p.S + 0.13
        y, on = loads.get(rec["id"], (np.zeros(len(frames)),
                                      np.zeros(len(frames), bool)))
        free = ~on & whole
        grip = np.zeros(len(frames), bool)
        for i, a in enumerate(_attached(rec, frames, opt.fps, T)):
            if a is not None:
                grip[i] = any("wrist" in j for j in a[1])
                free[i] &= grip[i]
        depth = np.where(on, y, np.minimum(p.lane, 0) - front)
        out[rec["id"]] = (depth, on | free)
        gripped[rec["id"]] = (depth, on | (free & grip))
    return out, gripped


def _attached(rec, frames, fps, T):
    """The person a prop hangs on and by which joints, on every frame:
    [(name, joints, mode)] or None.  A prop in or on another prop goes
    with that one."""
    by = {}
    for r in T.get("prop_objects") or ():
        by.setdefault(r["name"], r)

    def at(r, t, deep=0):
        cur = None
        for t0, a in r.get("attachments") or ():
            if t0 <= t + 1e-6:
                cur = a
        if not cur or cur.get("to") is None:
            return None
        if cur.get("kind") == "character":
            js = cur.get("joints") or [cur.get("joint")]
            return cur["to"], tuple(j for j in js if j), cur.get("mode")
        other = by.get(cur["to"])
        return at(other, t, deep + 1) if other and deep < 4 else None
    return [at(rec, (b - 1) / fps) for b in frames]


def seat_props(bpy, T, people, spaces, opt, frames, loads, helpers, t2b):
    """Give every held or worn prop the depth of the new body.  Returns
    {prop: frames moved}."""
    fcurve, write_fcurve, _ = helpers
    who = {p.name: p for p in people}
    shifts = {n: ride_shift(T, n, opt, frames) for n in who}
    line = ("LINEAR", "AUTO")
    done = {}
    for rec in T.get("prop_objects") or ():
        garment = (rec.get("model") or {}).get("kind", "").startswith(
            "garment")
        root = bpy.data.objects.get(f"prop.{rec['name']}.{rec['id']}")
        if root is None:
            continue
        att = _attached(rec, frames, opt.fps, T)
        want = np.full(len(frames), np.nan)
        if rec["id"] in loads:
            y, on = loads[rec["id"]]
            want[on] = y[on]
        for i, a in enumerate(att):
            if a is None or a[0] not in who or not np.isnan(want[i]):
                continue
            p, P = who[a[0]], spaces[a[0]]
            js, mode = a[1], a[2]
            s = p.S[i]
            if garment and mode == "worn":
                continue
            if any("wrist" in j for j in js) and rec["name"].endswith(
                    "_napkin"):            # held before him, not in him
                want[i] = min(p.lane[i] - p.out_arm[i],
                              min(P[j][i, 1] for j in js) - .1) - .03
            elif any("wrist" in j for j in js):
                ys = [P[j][i, 1] for j in js if "wrist" in j]
                want[i] = (min(ys) if mode == "around" else np.mean(ys)) \
                    - (0.16 if mode == "around" else 0.075) * s - 0.03
            elif any("shoulder" in j for j in js):
                want[i] = p.lane[i] - p.out_arm[i] - 0.03
            else:
                want[i] = p.lane[i] - p.out_hip[i] - 0.05
                # over his lap, when he sits facing us
                k = js[0][0] if js[0][0] in "lr" else "l"
                lap = P[k + "knee"][i, 1] - P[k + "hip"][i, 1]
                if lap < -0.3 * s and p.legs[i, 2] == 0:
                    want[i] = min(want[i], P[k + "knee"][i, 1] - .36 * s)
        # what a rider holds is moved with today's figure besides
        want = want - _hung(rec, shifts, frames, opt.fps)
        if (rec.get("model") or {}).get("kind", "").startswith("knife"):
            for p in people:                # a sword outside a rider's leg
                on = np.array([a is not None and a[0] == p.name
                               and "hip" in a[1][0] for a in att])
                out_ = p.lane - p.legs[:, 0] - .128 * p.S - .05 \
                    - _hung(rec, shifts, frames, opt.fps)
                want = np.where(on & (p.legs[:, 2] > 0), want + p.legs[:, 2]
                                * (np.minimum(out_, want) - want), want)
        ok = ~np.isnan(want)
        if not ok.any():
            continue
        rope = bpy.data.objects.get(root.name + ".rope")
        if rope is not None and not garment:
            base = _point_depth(rope, frames, t2b)
            dy = np.where(ok, want - base, 0.0)
            write_fcurve(bpy, fcurve(rope, "location", 1), frames, dy,
                         [line] * len(frames))
        elif not garment:
            old = _depth(root, frames, t2b)
            y = np.where(ok, want, old)
            for fc in t2b._id_fcurves(root):
                if fc.data_path == "location" and fc.array_index == 1:
                    fc.keyframe_points.clear()
                    write_fcurve(bpy, fc, frames, y, [line] * len(frames))
        else:
            continue
        done[rec["name"]] = int(ok.sum())
    return done


def full_size(bpy, T):
    """A knife or a sword as big as it is drawn: PAM can draw one bigger
    than its model says, and its blade then leaves its grip.  Returns the
    names of those made bigger."""
    out = []
    for rec in T.get("prop_objects") or ():
        m, g = rec.get("model") or {}, rec.get("geometry") or {}
        if m.get("kind") not in ("knife_handle", "knife_blade") \
                or not g.get("box") or not m.get("length"):
            continue
        k = max(g["box"][2:]) / m["length"]
        root = bpy.data.objects.get(f"prop.{rec['name']}.{rec['id']}")
        if root is None or k < 1.05:
            continue
        for o in root.children_recursive:
            if o.type == "MESH":
                o.scale = [v * k for v in o.scale]
        out.append(rec["name"])
    return out


def ride_shift(T, name, opt, frames):
    """How far --quadrupeds moves today's figure of *name* toward us while
    he rides, and with it what hangs on its joints."""
    from ..quadruped import importer as animals
    if not opt.quadrupeds:
        return np.zeros(len(frames))
    names = animals.asset_names(T, opt.quadrupeds)
    rides = animals.riders(T, names)
    if not any(q["who"] == name for q in rides):
        return np.zeros(len(frames))
    fps_t = float(T.get("fps", 15))
    keys = animals.lane_keys(rides, animals.parse_lanes(
        opt.quadruped_lanes, names), name,
        int(math.floor(float(T["duration"]) * fps_t + 0.5)))
    return np.interp((frames - 1) * fps_t / opt.fps, [k[0] for k in keys],
                     [k[1] for k in keys])


def _hung(rec, shifts, frames, fps):
    """The shift (ride_shift) that a prop's holds give it on every frame."""
    t, out = (frames - 1) / fps, np.zeros(len(frames))
    for h in rec.get("holds") or ():
        if h["char"] in shifts:
            on = (t >= h["t0"] - 1e-6) & (t < h["t1"] - 1e-6)
            out[on] = shifts[h["char"]][on]
    return out


def _depth(ob, frames, t2b):
    y = np.full(len(frames), float(ob.location[1]))
    if ob.animation_data:
        for fc in t2b._id_fcurves(ob):
            if fc.data_path == "location" and fc.array_index == 1:
                y = np.array([fc.evaluate(float(b)) for b in frames])
    return y


def _point_depth(rope, frames, t2b):
    """The depth of a rope's first point on every frame."""
    sp = rope.data.splines[0]
    pt = (list(sp.bezier_points) + list(sp.points))[0]
    y = np.full(len(frames), float(pt.co[1]))
    if rope.data.animation_data:
        for fc in t2b._id_fcurves(rope.data):
            if fc.data_path.endswith("_points[0].co") \
                    and "splines[0]" in fc.data_path and fc.array_index == 1:
                y = np.array([fc.evaluate(float(b)) for b in frames])
    return y


def hands_together(T, people, loads, frames, fps):
    """Where each hand has to be in depth: on the barbell, tied to the
    other hand, or at the other person's joint."""
    fps_t = float(T.get("fps", 15))
    who = {p.name: p for p in people}
    n = len(frames)
    for rec in T.get("prop_objects") or ():
        if rec["id"] in loads and rec.get("part") in ("left", "right"):
            y, on = loads[rec["id"]]
            for p in people:
                if any(h["char"] == p.name for h in rec.get("holds") or ()):
                    k = rec["part"][0]
                    x = np.array([rec_x(rec, b, fps) for b in frames])
                    near = np.abs(p.track(k + "wrist")[:, 0] - x) < 0.48
                    p.hold(k, y - 0.05 - 0.05 * p.S, on & near)
        if "rope" in rec["name"]:
            att = _attached(rec, frames, fps, T)
            for p in people:
                on = np.array([a is not None and a[0] == p.name
                               and a[2] == "around" for a in att])
                if on.any():
                    front = p.lane - p.chest * p.S * np.abs(
                        np.cos(np.radians(p.yaw))) - 0.10
                    # the near hand a little nearer; beside him, not in
                    # him, where it is drawn over his body
                    s = np.sin(np.radians(p.yaw))
                    for k, side in (("l", s), ("r", -s)):
                        y = front - 0.16 * side
                        beside = p.lane - (p.rest["rhip"][0] + .36) * p.S
                        over = _over(p, k) * np.clip(2 * side, 0, 1)
                        p.hold(k, y + over * (np.minimum(beside, y) - y), on)
    spaces = {p.name: _space(p) for p in people}
    for c in T.get("constraints") or ():
        p = who.get(c.get("who"))
        k = (c.get("joint") or "")[:1]
        if p is None or not (c.get("joint") or "").endswith("wrist") \
                or c.get("f0") is None:
            continue
        on = np.zeros(n, bool)
        on[int(c["f0"] / fps_t * fps):int(c["f1"] / fps_t * fps) + 1] = True
        if c["type"] == "joint_to_joint" and c.get("target") in who:
            p.hold(k, spaces[c["target"]][c["target_joint"]][:, 1] - 0.04,
                   on)
        elif c["type"] == "joint_to_prop" and "collar" in c.get("prop", ""):
            for q in people:
                if c["prop"].startswith(q.name):
                    p.hold(k, q.lane + 0.02, on)
        elif c["type"] == "joint_to_point":
            for q in people:            # at the other one's hands: the knot
                if q is p:
                    continue
                if c["id"] in SIDE_HUG:
                    # one hand before the other one's body, one behind it
                    near = np.where((p.yaw > 0) == (k == "l"), -1.0, 1.0)
                    p.hold(k, q.lane + near * (q.chest * q.S + .10), on)
                    continue
                me = p.track(k + "wrist")
                d = np.min([np.hypot(*(q.track(j) - me).T)
                            for j in ("lwrist", "rwrist")], axis=0)
                tied = q.hands["l"][1] > 0.5
                y = (q.hands["l"][0] + q.hands["r"][0]) / 2
                p.hold(k, y - 0.10, on & (d < 0.45) & tied)


def _over(p, k):
    """0 to 1: how far inside the side view of his trunk hand *k* is."""
    out = np.zeros(len(p.S))
    for i in range(len(p.S)):
        P = pose.points(p.at(i))
        e, up = turning.side_axis(P)
        q = P[k + "wrist"] - P["pelvis"]
        tall = float((P["neck"] - P["pelvis"]) @ up)
        ahead = abs(float(q @ e)) - p.chest * p.S[i]
        along = min(float(q @ up) + .3 * p.S[i], tall - float(q @ up))
        out[i] = turning._smooth(.5 - ahead / (.3 * p.S[i])) \
            * turning._smooth(along / (.2 * p.S[i]))
    return _ease(out, RAMP)


def rec_x(rec, b, fps):
    import trace2blender as t2b
    global _RATES
    return t2b.prop_box_at(rec, _RATES, (b - 1) / fps)[0]


_RATES = None


def _space(p):
    out = {}
    for i in range(len(p.S)):
        for j, v in p.solve(i).items():
            out.setdefault(j, np.zeros((len(p.S), 3)))[i] = v
    return out


def strap(bpy, col, p, rig, material, name):
    """The satchel's strap: over the shoulder on the picture's right as he
    faces us, across, to the other hip."""
    rest, look = p.rest, p.cloth
    sh, hip = rest["rshoulder"], rest["rhip"]
    top, low = sh[2] + 0.24, hip[2] - 0.02
    m = bodies.Shape()
    rows = []
    n = 40
    for i in range(n + 1):
        a = 2 * math.pi * i / n
        u = 0.5 + 0.5 * math.cos(a)             # 1 over the shoulder
        z = low + (top - low) * u
        x = -(hip[0] + 0.13) + (hip[0] + 0.13 + sh[0] * 0.62) * u
        front, back = bodies.surface(rest, look, x, min(z, sh[2] + .10))
        side = math.sin(a)
        y = (front - .022 if side > 0 else back + .022) \
            * min(1.0, abs(side) * 1.9) ** .6
        c = np.array([x, y, z])
        t = np.array([-(hip[0] + 0.13 + sh[0] * .62) * .5 * math.sin(a),
                      -math.cos(a) * look["depth"],
                      -(top - low) * .5 * math.sin(a)])
        t = t / np.linalg.norm(t)
        o = np.array([0.35 * (x - 0.0), y * 1.6, 0.25 * (u - .5)])
        o = o - (o @ t) * t
        o = o / np.linalg.norm(o)
        rows.append(bodies._ring(c, np.cross(t, o) * .060, o * .018, 3, 10))
    lo, hi = rest["torso"][2] - 0.40, rest["torso"][2] + 0.30

    def weight(q, _):
        up = bodies._s((q[2] - lo) / (hi - lo))
        return {"pelvis-torso": 1 - up, "torso-neck": up}
    m.tube(rows, weight, "strap", (False, False))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, q)) for q in m.points], [], m.faces)
    me.materials.append(material(name, look["strap"], 0.75))
    me.polygons.foreach_set("use_smooth", [True] * len(m.faces))
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ob.parent = rig
    for i, w in enumerate(m.weights):
        for bone, share in w.items():
            g = ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)
            g.add([i], float(share), "REPLACE")
    ob.modifiers.new("Armature", "ARMATURE").object = rig
    return ob


def hide_today(bpy, T, name, t2b, keep=()):
    """Hide the figure trace2blender built and what it wears, for good."""
    objs = list(bpy.data.collections[name].objects)
    for rec in T.get("prop_objects") or ():
        worn = [a for _, a in rec.get("attachments") or ()
                if a.get("to") == name and a.get("mode") == "worn"]
        if worn and rec["name"] not in keep:
            tag = f"prop.{rec['name']}.{rec['id']}"
            objs += [o for o in bpy.data.objects if o.name.startswith(tag)]
    n = 0
    for o in objs:
        if o.type not in ("MESH", "CURVE", "FONT"):
            continue
        if o.animation_data:
            for fc in list(t2b._id_fcurves(o)):
                if fc.data_path in ("hide_render", "hide_viewport"):
                    fc.mute = True
        o.hide_render = o.hide_viewport = True
        n += 1
    return n


def _floor_under(p, floors):
    """floor(Blender frame): the film floor nearest to his lower ankle."""
    if not floors:
        return None
    low = np.minimum(p.track("lankle")[:, 1], p.track("rankle")[:, 1])
    f = np.array(floors)
    at = f[np.abs(low[:, None] - f[None]).argmin(1)]
    return lambda b: float(at[b - 1])


def add_people(bpy, sc, T, rates, opt, names, sample, helpers, floors, t2b):
    """Build, dress and key the people *names* [(cast name, person)].
    Returns {name: report}."""
    global _RATES
    import trace_replay
    _RATES = rates
    fcurve, write_fcurve, key_visibility = helpers
    R = trace_replay.Replay(T)
    frames = np.arange(1, sc.frame_end + 1)
    people = [Person(T, R, n, w, frames, opt.fps, sample) for n, w in names]
    lanes(T, people, opt.fps, frames, sample)
    recs = T.get("prop_objects") or []
    loads = {}
    for p in people:
        p.out_hip = p.reach(p.rest["rhip"][0] + .25, p.cloth["depth"] + .16)
        p.out_arm = p.reach(p.rest["rshoulder"][0] + .20,
                            p.cloth["depth"] + .12)
        loads.update(barbell_depths(T, p, recs, rates, t2b, opt, frames))
    loose, grips = loose_barbell(T, people, recs, rates, t2b, opt, frames,
                                 loads)
    loads.update(loose)
    hands_together(T, people, {**loads, **grips}, frames, opt.fps)

    def material(name, color, roughness):
        return t2b.material(bpy, name, t2b.hex_rgba(color),
                            roughness=roughness)
    stats, spaces = {}, {}
    for p in people:
        col = bpy.data.collections.new(f"{p.name}_person")
        sc.collection.children.link(col)
        rig, bones, specs = plain.rig(bpy, col, f"{p.name}.person", p.rest)
        spaces[p.name], stretch = plain.key(
            bpy, rig, bones, specs, p.X, p.joints, p.S, p.rest, p.yaw,
            p.about, frames, fcurve, write_fcurve,
            {k: (y - p.lane, w) for k, (y, w) in p.hands.items()},
            _floor_under(p, floors),
            p.lane, p.chest, p.legs)
        points = {k: np.array(v) for k, v in p.rest.items()}
        points["pelvis"] = (points["lhip"] + points["rhip"]) / 2
        axes = turning.frames_of(points, bones, np.eye(3))
        ends = {k + "hand": M for k, M in
                turning.hands_of(axes, np.eye(3)).items()}
        steps = sorted(set(np.round(p.girth, 6)))
        steps = [g for g in steps if g in (np.round(p.girth[0], 6),
                                           np.round(p.girth[-1], 6))]
        bare = _taken_off(T, p.name)
        body = bodies.build(bpy, col, rig, p.rest, ends, p.cloth,
                            p.look["skin"], SOLE / float(np.median(p.S)),
                            f"{p.name}.person.body", material, steps,
                            tuple(bare))
        head = faces.put(bpy, col, rig, p.rest, p.look,
                         f"{p.name}.person.head", material)
        spans = t2b.speech_spans(T, p.name)
        faces.animate(bpy, head, p.name, p.yaw,
                      t2b.mouth_keys(spans) if spans else None, opt.fps,
                      fcurve, write_fcurve)
        seq, on = [(0.0, False)], False
        for b, v in zip(frames, p.on):
            if v != on:
                seq.append(((b - 1) / opt.fps, bool(v)))
                on = v
        objs = [body, head]
        more, alone = dress(bpy, T, col, p, rig, steps, bare, frames, opt,
                            material, helpers)
        objs += more
        for ob, spans in alone:
            key_visibility([ob], _while(seq, spans), opt.fps)
        bag = next((r for r in recs if r["name"] == p.name + "_strap"), None)
        keep = tuple(rec["name"] for rec in recs
                     if rec["name"] in (f"{p.name}_napkin",)
                     or rec["id"] in {r["id"] for r, _ in bare.values()})
        if bag is not None and p.cloth["strap"]:
            band = strap(bpy, col, p, rig, material, f"{p.name}.person.strap")
            off = [t for t, a in bag["attachments"] if a.get("to") != p.name]
            keep += (bag["name"],) if off else ()
            worn = [q for q in seq if not off or q[0] < off[0]]
            if off:
                worn.append((max(off[0], 0.0), False))
                _only_from(bpy, bag, off[0], opt.fps, t2b, key_visibility)
            key_visibility([band], worn, opt.fps)
        key_visibility(objs, seq, opt.fps)
        fades = (T.get("opacity") or {}).get(p.name)
        if fades:
            t2b.fade_objects(bpy, objs, fades, opt.fps, f"{p.name}.person",
                             rates)
        hidden = hide_today(bpy, T, p.name, t2b, keep)
        for rec, t in bare.values():
            _only_from(bpy, rec, t, opt.fps, t2b, key_visibility)
        nap = next((r for r in recs if r["name"] == f"{p.name}_napkin"),
                   None)
        if nap is not None:
            _only_while(bpy, nap, _while(seq, _napkin(nap)["hand"]), opt.fps,
                        t2b, key_visibility)
        out = {k: (int(((v < .85) | (v > 1.15))[p.on].sum()),
                   round(float(v[p.on].min()), 2),
                   round(float(v[p.on].max()), 2))
               for k, v in stretch.items()}
        stats[p.name] = {"person": p.who, "hidden": hidden,
                         "vertices": len(body.data.vertices)
                         + len(head.data.vertices),
                         "furthest back": round(float(p.lane.max()), 3),
                         "stretched": {k: v for k, v in out.items() if v[0]}}
        p.stretch = stretch
    stats["_props"] = seat_props(bpy, T, people, spaces, opt, frames, loads,
                                 helpers, t2b)
    for p in people:
        for rec in recs:
            if (rec.get("model") or {}).get("kind") == "knife_blade":
                _tuck(bpy, T, p, rec, spaces[p.name], opt, frames, material,
                      helpers, t2b)
    grown = full_size(bpy, T)
    if grown:
        stats["_props"]["made as big as drawn"] = grown
    return stats


def tucked(p, rec, z, box, angle):
    """Where the blade *rec* goes through the sash of *p*: ([from, to] in
    seconds, x on every frame) or None.  z: the sash's height; box: the
    blade's middle (x, z) on every frame; angle: its angle then."""
    rows = rec.get("attachments") or ()
    at = [i for i, (_, a) in enumerate(rows)
          if a.get("to") == p.name + "_sash" and a.get("mode") == "in"]
    if not at:
        return None
    t0 = rows[at[0]][0]
    after = [t for t, a in rows[at[0]:] if a.get("to") != p.name + "_sash"]
    a = np.radians(angle)
    x = box[:, 0] + (z - box[:, 1]) * np.cos(a) / np.sin(a)
    return [t0, after[0] if after else 1e9], x


def _tuck(bpy, T, p, rec, space, opt, frames, material, helpers, t2b):
    """A turn of the sash over a blade that is tucked in it."""
    fcurve, write_fcurve, key_visibility = helpers
    ts = (frames - 1) / opt.fps
    z = space["pelvis"][:, 2] + p.cloth["belt_high"] * p.S
    box = np.array([t2b.prop_box_at(rec, _RATES, t)[:2] for t in ts])
    for h in rec.get("holds") or ():        # held, it goes with his joints
        if h["char"] == p.name:
            on = (ts >= h["t0"] - 1e-6) & (ts < h["t1"] + 1e-6)
            box[on] = np.mean([p.track(j)[on] for j in h["joints"]], axis=0) \
                + h["offset"]
    end = next((r["to"] for r in reversed(rec.get("angles") or ())), 0.0)
    got = tucked(p, rec, z, box, end)
    root = bpy.data.objects.get(f"prop.{rec['name']}.{rec['id']}")
    if got is None or root is None:
        return None
    span, x = got
    s = float(np.median(p.S))
    half = max(rec["geometry"]["box"][2:4]) * .127 + .035
    m, rows = bodies.Shape(), []
    for u in np.linspace(-1, 1, 19):
        y = -.035 + .26 * abs(u) ** 3
        rows.append(bodies._ring([half * u, y, 0], [0, .010, 0],
                                 [0, 0, .105 * s], 3, 16))
    m.tube(rows, lambda q, i: {}, "belt")
    me = bpy.data.meshes.new(f"{p.name}.person.tuck")
    me.from_pydata([tuple(map(float, q)) for q in m.points], [], m.faces)
    me.materials.append(material(me.name, p.cloth["belt"], .7))
    me.polygons.foreach_set("use_smooth", [True] * len(m.faces))
    ob = bpy.data.objects.new(me.name, me)
    bpy.data.collections[f"{p.name}_person"].objects.link(ob)
    line = [("LINEAR", "AUTO")] * len(frames)
    y = _depth(root, frames, t2b) + _hung(
        rec, {p.name: ride_shift(T, p.name, opt, frames)}, frames, opt.fps)
    for i, v in enumerate((x, y, z)):
        write_fcurve(bpy, fcurve(ob, "location", i), frames, v, line)
    seq, on = [(0.0, False)], False
    for t, v in zip(ts, p.on):
        if v != on:
            seq.append((t, bool(v)))
            on = v
    key_visibility([ob], _while(seq, [tuple(span)]), opt.fps)
    fades = (T.get("opacity") or {}).get(p.name)
    if fades:
        t2b.fade_objects(bpy, [ob], fades, opt.fps, ob.name, _RATES)
    return ob


def _taken_off(T, name):
    """{"l" or "r": (sandal's record, time)} of the sandals that leave a
    foot of *name* in the film."""
    out = {}
    for rec in T.get("prop_objects") or ():
        rows = rec.get("attachments") or ()
        k = (rec.get("model") or {}).get("part") or rec.get("part")
        if not rec["name"].startswith(name + "_sandals") or not rows \
                or rows[0][1].get("to") != name or k not in ("l", "r"):
            continue
        t = [t for t, a in rows if a.get("to") != name
             or a.get("mode") != "worn"]
        if t:
            out[k] = rec, t[0]
    return out


def _napkin(rec):
    """{"sash", "neck", "seam" or "hand": [(from, to)]} of a napkin."""
    out = {k: [] for k in ("sash", "neck", "seam", "hand")}
    rows = rec.get("attachments") or ()
    for i, (t, a) in enumerate(rows):
        to = str(a.get("to"))
        k = "sash" if to.endswith("_sash") else \
            "seam" if to.endswith("_tunic") else \
            "neck" if a.get("mode") == "worn" else "hand"
        out[k].append((t, rows[i + 1][0] if i + 1 < len(rows) else 1e9))
    return out


def _while(seq, spans):
    """Visibility rows: shown as *seq* says, but only during *spans*."""
    def shown(t):
        now = False
        for t0, v in seq:
            if t0 <= t + 1e-6:
                now = v
        return now and any(a - 1e-6 <= t < b - 1e-6 for a, b in spans)
    rows = []
    for t in sorted({0.0} | {q[0] for q in seq}
                    | {v for ab in spans for v in ab if v < 1e8}):
        if not rows or rows[-1][1] != shown(t):
            rows.append((t, shown(t)))
    return rows


def _track(bpy, block, frames, v, helpers):
    """Key a shape key's value, where it changes."""
    fcurve, write_fcurve, _ = helpers
    d = np.flatnonzero(np.abs(np.diff(v)) > 1e-6)
    at = np.array(sorted({0, len(v) - 1} | set(d) | set(d + 1)))
    write_fcurve(bpy, fcurve(block.id_data,
                             f'key_blocks["{block.name}"].value', 0),
                 frames[at], v[at], [("LINEAR", "AUTO")] * len(at))


def dress(bpy, T, col, p, rig, steps, bare, frames, opt, material, helpers):
    """What he wears besides his tunic (wear.py).  Returns the objects
    that are seen when he is, and [(object, [(from, to)])] of those that
    are seen for a time."""
    name, look, rest = f"{p.name}.person", p.cloth, p.rest
    more, alone = [], []
    states = {s["name"]: s["states"] for s in T.get("prop_states") or ()}
    fps_t = float(T.get("fps", 15))
    recs = {r["name"]: r for r in T.get("prop_objects") or ()}

    def color(part, base):
        rec = recs.get(f"{p.name}_{part}") or {}
        return (rec.get("colors") or {}).get("fill") or base
    if look["hat"]:
        ob = wear.hat(bpy, col, rig, rest, p.look, look["hat"],
                      color(look["hat"], {"crown": wear.CROWN["gold"],
                                          "cap": "#922B21"}[look["hat"]]),
                      f"{name}.{look['hat']}", material)
        if look["hat"] == "crown":
            for k, v in wear.crown_values(T, f"{p.name}_crown", frames,
                                          opt.fps).items():
                if v.any():
                    _track(bpy, ob.data.shape_keys.key_blocks[k], frames, v,
                           helpers)
        more.append(ob)
    if look["cape"]:
        g = steps[-1]
        shapes = [wear.cape(rest, look, g), wear.cape(rest, look, g, 1.0),
                  wear.cape(rest, look, g, 1.0, 1.0)]
        ob = bodies.dress(bpy, col, rig, shapes,
                          {"cape": (look["cape"], .9),
                           "clasp": (look["clasp"], .35)},
                          f"{name}.cape", material)
        keys = ob.data.shape_keys.key_blocks
        keys[1].name, keys[2].name = "blown", "wave"
        blown, wave = wear.cape_values(p.X, p.joints, p.S, p.yaw, opt.fps)
        # (the wave's key is "blown" with a wave in it)
        keys[2].slider_min = -1.0
        _track(bpy, keys["blown"], frames, blown * (1 - wave), helpers)
        _track(bpy, keys["wave"], frames, blown * wave, helpers)
        keys["blown"].slider_max = 2.0
        more.append(ob)
    for k, (_, t) in bare.items():
        m = bodies.Shape()
        bodies.sandal(m, rest, k, SOLE / float(np.median(p.S)))
        ob = bodies.dress(bpy, col, rig, [m],
                          {"sandal": (look["sandal"], .8)},
                          f"{name}.sandal.{k}", material)
        alone.append((ob, [(0.0, t)]))
    rec = recs.get(f"{p.name}_napkin")
    if rec is not None:
        for place, spans in _napkin(rec).items():
            if spans and place != "hand":
                alone.append((wear.napkins(
                    bpy, col, rig, rest, look, place, steps,
                    f"{name}.napkin.{place}", material), spans))
    split = [(f / fps_t, v) for f, v in states.get(f"{p.name}_tunic", ())]
    if any(v == "split" for _, v in split):
        spans = [(t, split[i + 1][0] if i + 1 < len(split) else 1e9)
                 for i, (t, v) in enumerate(split) if v == "split"]
        ob = bodies.dress(bpy, col, rig,
                          [wear.seam(rest, look, g) for g in steps],
                          {"skin": (p.look["skin"], .85),
                           "fray": ("#8C7B5E", .9)},
                          f"{name}.seam", material)
        alone.append((ob, spans))
    if len(steps) > 1:
        v = (p.girth - steps[0]) / (steps[-1] - steps[0])
        for ob in col.objects:
            keys = ob.data.shape_keys if ob.type == "MESH" else None
            if keys and "girth 1" in keys.key_blocks:
                _track(bpy, keys.key_blocks["girth 1"], frames, v, helpers)
    return more, alone


def _only_while(bpy, rec, rows, fps, t2b, key_visibility):
    """Show today's own prop only when *rows* [(t, shown)] say so."""
    tag = f"prop.{rec['name']}.{rec['id']}"
    for o in list(bpy.data.objects):
        if o.name.startswith(tag) and o.type in ("MESH", "CURVE", "FONT"):
            if o.animation_data:
                for fc in list(t2b._id_fcurves(o)):
                    if fc.data_path in ("hide_render", "hide_viewport"):
                        fc.keyframe_points.clear()
            key_visibility([o], rows, fps)


def _only_from(bpy, rec, t, fps, t2b, key_visibility):
    """Show today's own prop only from time *t*: the strap once it is off."""
    tag = f"prop.{rec['name']}.{rec['id']}"
    for o in bpy.data.objects:
        if o.name.startswith(tag) and o.type in ("MESH", "CURVE"):
            if t <= 0:
                continue
            if o.animation_data:
                for fc in list(t2b._id_fcurves(o)):
                    if fc.data_path in ("hide_render", "hide_viewport"):
                        for kp in list(fc.keyframe_points):
                            if kp.co[0] < 1 + t * fps - 1e-3:
                                kp.co[1] = 1.0
