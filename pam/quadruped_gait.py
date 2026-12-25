"""A planted walk with straight forelegs for a four-legged animal.

Milestone 11d.  Opt-in: ``"gait": "straight"`` on a ``trot_to`` in a timed
``parallel`` block, with ``frames``; ``ride_to`` passes the key on to its
mount with ``frames_ride``.  Without the key the trot is unchanged.

    {"action": "parallel", "do": [
      {"action": "trot_to", "who": "shepard", "x": -2.6, "frames": 94,
       "gait": "straight"}]}

How it walks
------------
Diagonal pairs of legs take turns: the far foreleg with the near hind leg,
then the near foreleg with the far hind leg.  While one pair swings the
other is planted, so two feet carry the animal on every frame and all four
are down where the pairs change over.  The first and the last swing go
half as far, so it starts and ends in its standing pose.

A foreleg is a rigid rod from shoulder to paw.  The planted one carries
its shoulder over the paw on an arc.  The swinging one is just as long and
passes the planted one at the same angle, so it can clear the floor only
if its own shoulder rises: the two shoulders move up and down separately,
by the height of the step, and the chest rides halfway between them.  The
hind legs clear the floor by folding.

Choosing the steps
------------------
``steps`` counts swings of a pair.  Of the counts whose cadence lies
between ``CADENCE`` steps a second, the planner takes the one whose stride
(two steps) is nearest the build's preferred length, a leg swung 20
degrees to either side.  Each candidate is laid out on whole frames and
measured again, on the frames and halfway between them (Blender shows
those, as the mean of their neighbors): the legs' lengths, the reach of a
step, the height of the swinging paws.  A walk nobody can walk raises
``GaitError`` with what would work.

This module needs numpy only, so ``pam-validate`` uses it too (``check``).
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import animal_shapes as _shapes

FPS = 15
MODES = ("straight",)
CADENCE = (1.0, 3.0)        # steps (swings of a pair) a second
PREFERRED = 20.0            # degrees a leg swings to either side
WIDEST = 30.0               # ... at the most
SHORTEST = 5.0              # ... at the least
LIFT = 0.07                 # height of a step, of the leg's length
CLEAR = 0.004               # a swinging paw is at least this high (same)
STRETCH = 0.0047            # bone length lost halfway between two frames
ROUNDING = 1e-4             # ... of which the trace's four decimals may
LIMIT = 0.005               #     add this much of a unit; both together
SMALLEST = 0.04             # units: with a shorter bone rounding wins
CROUCH = 0.02               # how much lower the rump rides (same)
STANDING = 0.01             # how far from standing it may start
FORE, HIND = ("fl", "fr"), ("rl", "rr")
PAIRS = (("fr", "rl"), ("fl", "rr"))        # the pair that leads, the other


class GaitError(ValueError):
    """A walk that cannot be walked; the message says what could."""


def _xy(p):
    return np.array([float(p[0]), float(p[1])])


def _gap(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _fold(hip, paw, upper, lower, bend):
    """The knees of a hind leg, frame by frame; *bend* is the side they
    are on (-1: left)."""
    d = paw - hip
    n = np.hypot(d[:, 0], d[:, 1])
    if np.any(n >= upper + lower) or np.any(n <= abs(upper - lower)):
        raise GaitError("a hind leg cannot reach its foothold")
    c = (upper * upper + n * n - lower * lower) / (2 * n)
    h = np.sqrt(np.maximum(0.0, upper * upper - c * c))
    d = d / n[:, None]
    side = np.stack([-d[:, 1], d[:, 0]], axis=1)
    side = np.where((side[:, 0] * bend < 0)[:, None], -side, side)
    return hip + c[:, None] * d + h[:, None] * side


class _Body:
    """What the walk needs of the standing animal, in world units."""

    def __init__(self, rest):
        self.rest = r = {k: _xy(v) for k, v in rest.items()}
        self.dir = 1 if r["spine_front"][0] > r["spine_rear"][0] else -1
        self.floor = min(r[leg + "_paw"][1] for leg in FORE + HIND)
        self.upper = {leg: _gap(r[leg + "_hip"], r[leg + "_knee"])
                      for leg in FORE + HIND}
        self.lower = {leg: _gap(r[leg + "_knee"], r[leg + "_paw"])
                      for leg in FORE + HIND}
        # a small animal's bones have less to spare for rounding
        shortest = min(*self.upper.values(), *self.lower.values())
        self.small = shortest < SMALLEST
        self.stretch = min(STRETCH, LIMIT - ROUNDING / shortest)
        self.leg = min(self.upper[f] + self.lower[f] for f in FORE)
        # the standing length of a hind leg: it keeps its slight bend
        self.hind = min(_gap(r[h + "_hip"], r[h + "_paw"]) for h in HIND)
        self.neutral = {leg: r[leg + "_paw"][0] - r[leg + "_hip"][0]
                        for leg in FORE + HIND}
        self.stride = 4 * self.leg * math.sin(math.radians(PREFERRED))


def _reach(length, dx, what):
    """How high a leg of *length* holds its hip, *dx* away from the paw."""
    if np.any(np.abs(dx) >= length):
        raise GaitError(f"a {what} cannot reach its foothold")
    return np.sqrt(length * length - dx * dx)


def _lay_out(body, distance, frames, steps, ease, fold):
    """``(poses, travel, beats)``: joint -> an array of points about the
    root, and the root's travel, on frames 0 to *frames*."""
    r = body.rest
    s = distance / (steps - 1)
    lean = (body.neutral["rl"] + body.neutral["rr"]) / 2
    centers = np.array([0.0] + [(j + 0.5) * s for j in range(steps - 1)]
                       + [distance])
    # both hind legs equally slanted at the first and last change of feet
    # (the forelegs need not be: each has its own shoulder)
    centers[1] += lean / 2
    centers[-2] += lean / 2
    beats = np.array([round(i * frames / steps) for i in range(steps + 1)])
    f = np.arange(frames + 1)
    i = np.clip(np.searchsorted(beats, f, side="left") - 1, 0, steps - 1)
    u = (f - beats[i]) / (beats[i + 1] - beats[i])
    go = np.where(i == 0, u * u,
                  np.where(i == steps - 1, 1 - (1 - u) ** 2, u))
    travel = centers[i] + (centers[i + 1] - centers[i]) * go
    # the swinging feet: as steady as *ease* lets them; the first swing
    # starts, and the last one ends, gently, as the body does
    w = (1 - ease) * u + ease * u * u * (3 - 2 * u)
    w = np.where(i == 0, 0.5 * u + 0.5 * u * u, w)
    w = np.where(i == steps - 1, 1 - 0.5 * (1 - u) - 0.5 * (1 - u) ** 2, w)
    up = np.sin(math.pi * u) ** 2

    def foothold(leg, j):
        """Where *leg* stands after *j* steps have been taken."""
        return j * s + np.where((j == 0) | (j == steps - 1),
                                body.neutral[leg], 0.0)

    pose, dx, air = {}, {}, {}
    for leg in FORE + HIND:
        air[leg] = i % 2 == (0 if leg in PAIRS[0] else 1)
        a = foothold(leg, np.maximum(0, i - 1))
        b = foothold(leg, np.minimum(steps - 1, i + 1))
        x = np.where(air[leg], a + (b - a) * w, foothold(leg, i))
        dx[leg] = x - travel
    for leg in FORE:
        hip, paw = r[leg + "_hip"], r[leg + "_paw"]
        n = body.upper[leg] + body.lower[leg]
        y = paw[1] + np.where(air[leg], up * LIFT * n, 0.0)
        top = y + _reach(n, dx[leg], "foreleg")
        H = np.stack([np.full(len(f), hip[0]), top], axis=1)
        P = np.stack([hip[0] + dx[leg], y], axis=1)
        pose[leg + "_hip"], pose[leg + "_paw"] = H, P
        pose[leg + "_knee"] = H + (P - H) * (body.upper[leg] / n)
    # the rump rides the same arc between steps, a little lower than
    # standing, so that the hind legs are bent and have give; the
    # swinging one is drawn up by *fold* and its paw clears the floor
    half = s / 2 * np.where(
        i == 0, travel / centers[1], np.where(
            i == steps - 1, (distance - travel) / (distance - centers[-2]),
            2 * (travel - centers[i]) / s - 1))
    ease_in = np.minimum(1.0, np.minimum(f / beats[1],
                                         (frames - f) / (frames - beats[-2])))
    ease_in = ease_in * ease_in * (3 - 2 * ease_in)
    rump = _reach(body.hind, half, "hind leg") - body.hind
    rump = rump - CROUCH * body.hind * ease_in
    for h in HIND:
        hip, paw = r[h + "_hip"], r[h + "_paw"]
        H = np.stack([np.full(len(f), hip[0]), hip[1] + rump], axis=1)
        n = np.hypot(H[:, 1] - paw[1], dx[h])
        n = (n[beats[i]] * (1 - u) + n[beats[i + 1]] * u) * (1 - fold * up)
        y = np.where(air[h] & (u < 1), H[:, 1] - _reach(
            np.maximum(n, np.abs(dx[h]) * 1.001), dx[h], "hind leg"), paw[1])
        P = np.stack([hip[0] + dx[h], y], axis=1)
        pose[h + "_hip"], pose[h + "_paw"] = H, P
        pose[h + "_knee"] = _fold(H, P, body.upper[h], body.lower[h],
                                  -body.dir)
    chest = sum(pose[g + "_hip"][:, 1] - r[g + "_hip"][1] for g in FORE) / 2
    for k, v in r.items():
        if k not in pose:
            dy = (rump if k in ("spine_rear", "tail") else
                  (rump + chest) / 2 if k == "spine_mid" else chest)
            pose[k] = np.stack([np.full(len(f), v[0]), v[1] + dy], axis=1)
    for k in pose:                      # it starts and ends standing
        pose[k][0] = pose[k][-1] = r[k]
    return pose, travel, beats


def _faults(body, pose, travel, beats):
    """What is wrong with a walk laid out on frames: None, or why."""
    if np.min(np.diff(beats)) < 2:
        return "a step has no frame in the air"
    widest = math.sin(math.radians(WIDEST)) + 1e-9
    for leg in FORE:
        n = body.upper[leg] + body.lower[leg]
        if np.max(np.abs(pose[leg + "_paw"][:, 0]
                         - pose[leg + "_hip"][:, 0])) > widest * n:
            return "its steps are too long for its legs"
    for leg in FORE + HIND:
        lead = 0 if leg in PAIRS[0] else 1
        for j in range(lead, len(beats) - 1, 2):
            y = pose[leg + "_paw"][beats[j] + 1:beats[j + 1], 1]
            if np.min(y) < body.rest[leg + "_paw"][1] + CLEAR * body.leg:
                return "a swinging paw would drag on the floor"
        for j, k, n in (("_hip", "_knee", body.upper[leg]),
                        ("_knee", "_paw", body.lower[leg])):
            d = pose[leg + j] - pose[leg + k]
            m = (d[1:] + d[:-1]) / 2
            if np.max(np.abs(np.hypot(m[:, 0], m[:, 1]) / n - 1)) > body.stretch:
                return "its legs would swing too fast"
    return None


def walk(rest, distance, frames):
    """``(poses, info)``: ``poses`` is ``[(pose, travel)]`` for frames 1
    to *frames*, each pose relative to the root in world units; ``info``
    the steps taken.  *rest* is the standing animal, drawn size."""
    body = _Body(rest)
    frames = int(frames)
    if body.small:
        raise GaitError("it is too small to walk with straight forelegs; "
                        "leave the gait out")
    if abs(distance) < 0.01:
        return [], {"steps": 0}
    if distance * body.dir < 0:
        raise GaitError(
            f"it faces {'right' if body.dir > 0 else 'left'} and would walk "
            f"backward; turn it round first")
    got = _best(body, distance, frames)
    if isinstance(got, str):
        raise GaitError(_explain(body, distance, frames, got))
    pose, travel, info = got
    return [({k: v[f] for k, v in pose.items()}, float(travel[f]))
            for f in range(1, frames + 1)], info


def _best(body, distance, frames):
    seconds = frames / FPS
    counts = [n for n in range(2, frames + 1)
              if CADENCE[0] - 1e-9 <= n / seconds <= CADENCE[1] + 1e-9]
    if not counts:
        return ("there is no time for two steps" if seconds < 1 else
                "two steps would take too long")
    D = abs(distance)
    widest = 4 * body.leg * math.sin(math.radians(WIDEST))
    counts = [n for n in counts if 2 * D / (n - 1) <= widest * 1.1]
    if not counts:
        return "its steps are too long for its legs"
    counts.sort(key=lambda n: (abs(2 * D / (n - 1) - body.stride), n))
    shortest = 4 * body.leg * math.sin(math.radians(SHORTEST))
    why = None
    # the widest a rigid leg can turn between two frames
    turn = 2 * math.acos(1 - body.stretch)
    for n in counts:
        if 2 * D / (n - 1) < shortest:
            why = why or "its steps would be too small to see"
            continue
        # a planted foreleg turns through a whole step in one beat: no
        # need to lay out a walk in which that alone is too fast
        half = D / (n - 1) / 2 / body.leg
        if half >= 1:
            why = why or "its steps are too long for its legs"
            continue
        # nor one whose steps last so long that a paw creeps off the floor
        beat = max(round((i + 1) * frames / n) - round(i * frames / n)
                   for i in range(n))
        if beat > 1 and LIFT * math.sin(math.pi / beat) ** 2 < CLEAR * 0.99:
            why = why or "a swinging paw would drag on the floor"
            continue
        if n > 3 and 2 * math.asin(half) > turn * math.ceil(frames / n):
            why = why or "its legs would swing too fast"
            continue
        for ease in (0.6, 0.3, 0.0):
            for fold in (0.06, 0.045, 0.03, 0.02):
                try:
                    pose, travel, beats = _lay_out(
                        body, distance, frames, n, ease, fold)
                    bad = _faults(body, pose, travel, beats)
                except GaitError as e:
                    bad = str(e)
                if bad is None:
                    return pose, travel, {
                        "steps": n, "stride": 2 * D / (n - 1),
                        "cadence": n / seconds,
                        "beats": [int(b) for b in beats]}
                why = why or bad
    return why


def _explain(body, distance, frames, why):
    """The message of an impossible walk, with what is possible."""
    D = abs(distance)
    out = (f"it cannot walk {D:.2f} units in {frames} frames with straight "
           f"forelegs: {why}")

    def walks(n):
        return not isinstance(_best(body, distance, n), str)

    # the duration nearest to the one asked for: away from it in strides
    # of a tenth, then back frame by frame, looked for within two minutes
    fits = None
    for way in (1, -1):
        n, last = frames, frames
        while fits is None and 1 < n + way <= 120 * FPS:
            last, n = n, n + way * max(1, abs(n) // 10)
            if n > 1 and walks(n):
                fits = next(m for m in range(last + way, n + way, way)
                            if walks(m))
    if fits:
        out += f"; {fits} frames would do"
    far = None
    for i in range(1, 41):
        d = D * (1 - i / 40)
        if d > 0.01 and not isinstance(
                _best(body, math.copysign(d, distance), frames), str):
            far = d
            break
    if far:
        out += f"; so would {math.floor(far * 100) / 100:.2f} units"
    return out


# ── the figure ───────────────────────────────────────────────────────────

def unbuild(pose, build, k):
    """The inverse of ``QuadrupedGraph._apply_scale``: the pose to hand
    ``morph_to`` so that the animal is drawn as *pose*."""
    P = (build or {}).get("proportions", {})
    L, H, N, T = (float(P.get(n, 1.0))
                  for n in ("length", "height", "neck", "tail"))
    F = _shapes.FLOOR
    p = {j: np.array([v[0] / k, F + (v[1] - F) / k]) for j, v in pose.items()}
    out = {}
    for j, v in p.items():
        if j.endswith("_hip") or j.startswith("spine_"):
            out[j] = np.array([v[0] / L, F + (v[1] - F) / H])
    for leg in FORE + HIND:
        for j in (leg + "_knee", leg + "_paw"):
            hip = leg + "_hip"
            out[j] = np.array([out[hip][0] + p[j][0] - p[hip][0],
                               F + (p[j][1] - F) / H])
    out["neck"] = out["spine_front"] + (p["neck"] - p["spine_front"]) / (
        N * H ** 0.5)
    out["head"] = out["neck"] + (p["head"] - p["neck"]) / N
    out["tail"] = out["spine_rear"] + (p["tail"] - p["spine_rear"]) / T
    return {j: np.array([v[0], v[1], 0.0]) for j, v in out.items()}


CHAIN = (("neck", "spine_front"), ("head", "neck"), ("tail", "spine_rear"))
NOD = 9.0                   # degrees a carried head may turn in a frame


def _carry(path, now, rest):
    """Take a lowered head, or a tail held up, along into the walk and
    bring it to its standing place by turning it, not in one frame."""
    if not path or all(_gap(now[j], rest[j]) < 1e-3 for j, _ in CHAIN):
        return
    turns = {}
    for j, root in CHAIN:
        a, b = _xy(now[j]) - _xy(now[root]), _xy(rest[j]) - _xy(rest[root])
        turn = math.atan2(a[1], a[0]) - math.atan2(b[1], b[0])
        turn = (turn + math.pi) % (2 * math.pi) - math.pi
        turns[j] = turn, math.hypot(*a) / max(1e-9, math.hypot(*b)) - 1
    worst = math.degrees(max(abs(t) for t, _ in turns.values()))
    over = min(len(path), max(4, math.ceil(1.5 * worst / NOD)))
    for f, (pose, _) in enumerate(path[:over], start=1):
        u = f / over
        left = 1 - u * u * (3 - 2 * u)
        was = {j: pose[j].copy() for j in pose}
        for j, root in CHAIN:
            v, (turn, longer) = was[j] - was[root], turns[j]
            c, s = math.cos(turn * left), math.sin(turn * left)
            pose[j] = pose[root] + (1 + longer * left) * np.array(
                [c * v[0] - s * v[1], s * v[0] + c * v[1]])


def plan(mover, x, frames):
    """``[(pose, dx)]``, one for each frame, that walk the animal *mover*
    to *x*: what ``_trot_plan`` returns, for the timed block."""
    if getattr(mover, "build_spec", None) is None or \
            mover.build_spec.get("family") != "quadruped":
        raise GaitError("only a quadruped with a build can walk so")
    if abs(getattr(mover, "_pam_rotation", 0.0)) > 1e-6:
        raise GaitError("it is rotated; it walks on level ground")
    rest = mover._apply_scale(mover._standing_pose)
    now = {j: mover.dots[j].get_center() - mover.offset for j in rest}
    for j, v in rest.items():
        if _gap(now[j], v) > STANDING and j not in (
                "head", "neck", "tail"):
            raise GaitError("it is not standing; morph it to its standing "
                            "pose first")
    path, _ = walk(rest, float(x) - float(mover.offset[0]), frames)
    _carry(path, now, rest)
    k = mover.size * getattr(mover, "depth_scale", 1.0)
    out, before = [], 0.0
    for pose, travel in path:
        out.append((unbuild(pose, mover.build_spec, k), travel - before))
        before = travel
    if out:
        out[-1] = (mover._standing_pose, out[-1][1])
    return out


# ── before anything plays ────────────────────────────────────────────────

@lru_cache(maxsize=None)
def _standing_dog():
    path = Path(__file__).resolve().parent.parent / "library" / "blender" \
        / "quadruped" / "standing.json"
    try:
        from .poses import POSES
        return {j: tuple(map(float, p[:2]))
                for j, p in POSES["dog_standing"].items()}
    except ImportError:             # (pam-validate without Manim)
        return {j: tuple(p) for j, p in json.loads(path.read_text()).items()}


def standing(build, k, facing):
    """A build's standing pose about its root, at drawing size *k*."""
    B = _shapes.build(build)
    pose = _shapes.build_pose(
        {j: np.array(p) for j, p in _standing_dog().items()}, B)
    F = _shapes.FLOOR
    sign = -1 if facing == "left" else 1
    return {j: np.array([sign * k * p[0], F + k * (p[1] - F)])
            for j, p in pose.items()}


def problems(step, frames="frames"):
    """What is wrong with the ``gait`` of a ``trot_to`` or ``ride_to``
    step itself: a list of messages."""
    out = []
    if step.get("gait") not in MODES:
        out.append(f"unknown gait {step.get('gait')!r} for an animal (it "
                   f"can be 'straight'; leave it out for the trot)")
    n = step.get(frames)
    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        out.append(f"a gait needs '{frames}', a whole number of frames, 1 "
                   f"or more, got {n!r}")
    for key in ("stride", "rt_per_kf", "depth"):
        if step.get(key) is not None:
            out.append(f"'{key}' cannot be used with a gait")
    return out


# steps that leave an animal standing where it is
_STILL = {"say", "face", "follow", "wag", "wait", "fade_in", "fade_out",
          "constrain", "release", "sound_cue", "prop_transition", "mount",
          "dismount", "clear_bubble", "bark"}


class _Books:
    """Where each quadruped stands, as far as the screenplay tells."""

    def __init__(self):
        self.at, self.rides = {}, {}
        self.cannot = set()         # cast as something that never could

    def cast(self, step):
        for name, spec in (step.get("characters") or {}).items():
            if not isinstance(spec, dict):
                continue
            if spec.get("figure_type") is not None or name not in self.cannot:
                self.cannot.discard(name)
                if not _walker(spec) and not (
                        name in self.at and "figure_type" not in spec):
                    self.cannot.add(name)
            if name in self.at or spec.get("figure_type") != "quadruped":
                self.at.pop(name, None)     # (defined again: not followed)
                continue
            try:
                B = _shapes.build(spec["build"])
                k = (float(spec["size"]) if spec.get("size") is not None
                     else _shapes.size_for_scale(B, spec["scale"])
                     if spec.get("scale") is not None else 1.0)
                known = (B["family"] == "quadruped"
                         and not spec.get("pose") and not spec.get("depth")
                         and spec.get("behavior", "natural") == "natural")
                if known:
                    self.at[name] = {
                        "build": spec["build"], "k": k,
                        "x": float(spec["offset"][0]),
                        "facing": spec.get("facing", "right")}
            except (KeyError, TypeError, ValueError, IndexError):
                pass

    def move(self, step, who, x):
        """*who* goes to *x* (None: to a place not known)."""
        if step.get("gait") in MODES and who in self.cannot:
            return (f"'{who}': only a quadruped with a build (Shepard, the "
                    f"donkey) can walk so")
        me = self.at.get(who)
        said = None
        if me and step.get("gait") in MODES and me["x"] is not None \
                and x is not None:
            n = step.get("frames_ride", step.get("frames"))
            try:
                walk(standing(me["build"], me["k"], me["facing"]),
                     x - me["x"], n)
            except GaitError as e:
                said = f"'{who}', from x={me['x']:g} to x={x:g}: {e}"
        if me:
            me["x"] = x
        return said

    def ride(self, step, mount):
        """Where *mount* goes when its rider is to end up at ``x``."""
        me, x = self.at.get(mount), step.get("x")
        if not me or me["x"] is None or not _number(x):
            return None
        J = standing(me["build"], me["k"], me["facing"])
        B = _shapes.build(me["build"])
        _, A = _shapes.quad_parts(
            J, B, -1 if me["facing"] == "left" else 1, me["k"],
            float(B["head"]["radius"]) * me["k"],
            {"mouth_open": 0.0, "blink": 0.0, "look": [0.0, 0.0],
             "ears": [None, None]})
        return float(x) - float(A["back"][0])

    def note(self, step):
        """Follow one step; the message of a walk that cannot be done."""
        act = step.get("action")
        who = step.get("who") or step.get("prop")
        if act == "cast":
            self.cast(step)
        elif act == "mount":
            self.rides[who] = step.get("on")
        elif act == "dismount":
            self.rides.pop(who, None)
        elif act == "ride_to":
            mount = self.rides.get(who)
            return self.move(step, mount, self.ride(step, mount))
        elif act == "trot_to":
            x = step.get("x", step.get("to_x"))
            return self.move(step, who, float(x) if _number(x) else None)
        elif act == "fade_in" and who in self.at:
            # it may come in somewhere else, and facing the other way
            if step.get("x") is not None:
                self.at[who]["x"] = (float(step["x"]) if _number(step["x"])
                                     else None)
            if step.get("facing") in ("left", "right"):
                self.at[who]["facing"] = step["facing"]
        elif act == "body" and set(step) <= {"action", "who", "facing",
                                             "at", "frames"}:
            if who in self.at and step.get("facing") in ("left", "right"):
                self.at[who]["facing"] = step["facing"]
        elif act not in _STILL:
            for name in ([who, step.get("target")]
                         if not isinstance(who, list) else who):
                if isinstance(name, str):
                    self.at.pop(name, None)
        return None


def _walker(spec):
    """Whether a cast entry is a quadruped with a build."""
    try:
        return spec.get("figure_type") == "quadruped" and \
            _shapes.build(spec["build"])["family"] == "quadruped"
    except (KeyError, TypeError, ValueError):
        return False


def _number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and math.isfinite(x)


def check(actions):
    """``[(index, action, message)]`` for every animal's gait that cannot
    be played, found before anything plays.  The player refuses to start
    on any of them and ``pam-validate`` reports them.  An animal that has
    done something this does not follow (a sit, a jump) is checked for
    distance only when it plays."""
    from .timeline import expand_perform, is_timed_parallel
    if '"gait"' not in json.dumps(actions, default=str):
        return []
    books, found = _Books(), []

    def one(step, i, timed):
        if not isinstance(step, dict) or \
                ("action" in step and ("_comment" in step
                                       or "_hint" in step)):
            return
        act = step.get("action")
        if act == "perform":
            got = expand_perform(step)
            step = got[0] if isinstance(got, tuple) else got
            act = step.get("action") if isinstance(step, dict) else None
        if isinstance(step, dict) and isinstance(step.get("do"), list):
            inner = [s for s in step["do"] if isinstance(s, dict)]
            if act == "parallel":
                timed = is_timed_parallel(step)
                inner.sort(key=lambda s: s.get("at", 0) if isinstance(
                    s.get("at", 0), (int, float)) else 0)
            for s in inner:
                one(s, i, timed)
            return
        if act in ("trot_to", "ride_to") and step.get("gait") is not None:
            bad = problems(step, "frames" if act == "trot_to"
                           else "frames_ride")
            if act == "trot_to" and not timed:
                bad.append("a gait needs a timed parallel block (put the "
                           "step in one, with 'frames')")
            if bad:
                found.extend((i, act, m) for m in bad)
                step = {k: v for k, v in step.items() if k != "gait"}
        elif act in ("walk_to", "run_to") and step.get("gait") in MODES:
            found.append((i, act, f"the gait {step['gait']!r} is an "
                          f"animal's; it goes on trot_to"))
        said = books.note(step)
        if said:
            found.append((i, act, said))

    for i, step in enumerate(actions if isinstance(actions, list) else []):
        one(step, i, False)
    return found
