"""An animal's walk measured from where its joints are (Milestone 11d).

Knows nothing of ``pam/quadruped_gait.py``: footfalls, steps, plants and
bone lengths are read off positions alone, so a fault of the planner
cannot hide in its own numbers.  In PAM and in the replay the positions
come from the trace, with the frames halfway between; in Blender from the
evaluated armature of a saved scene, on every output frame::

    python tests/quadruped_walk_probe.py OUT.blend TRACE.json out.json
"""
import json
import math
import sys
from pathlib import Path

LEGS = ("fl", "fr", "rl", "rr")
STILL = 0.0015          # a paw that moves less than this has not moved


def dist(a, b):
    return math.dist(a, b)


def halfway(frames):
    """*frames* with the mean of each two neighbors between them."""
    out = []
    for a, b in zip(frames, frames[1:]):
        out += [a, {k: [(p + q) / 2 for p, q in zip(a[k], b[k])] for k in a}]
    return out + [frames[-1]]


def bend(p):
    """Degrees between the upper and the lower half of a leg."""
    a, b, c = p
    u, v = [y - x for x, y in zip(a, b)], [y - x for x, y in zip(b, c)]
    cos = sum(x * y for x, y in zip(u, v)) / (math.hypot(*u) * math.hypot(*v))
    return math.degrees(math.acos(max(-1.0, min(1.0, cos))))


def measure(frames, rest, seconds, up=1, sole=None, body=True):
    """*frames*: joint -> point, for every output frame of one walk, the
    first and the last standing.  *rest*: the standing animal, for the
    lengths and the floor.  *up*: which coordinate is height.  *sole*:
    names of the points that touch the floor (default the paws).
    *body*: measure the spine, neck and head too (not where a head is on
    its way up from a pose that draws it at another length).

    "Planted" means at rest: a foot stands while it does not move.  So
    ``drift`` is small for any foot that stands at all, and a foot that
    slides is caught as one that is never planted: by the support count
    and the clearance.  ``landing`` says how far from its plant a foot is
    while already, or still, within 0.005 of the floor: it is reported,
    not limited, because a step ends by coming down."""
    sole = sole or {leg: leg + "_paw" for leg in LEGS}
    out = {"foreleg_bend": 0.0, "stretch": 0.0, "drift": 0.0, "gap": 0.0,
           "least_support": 4, "clearance": math.inf, "landing": 0.0}
    for p in frames:
        for leg in LEGS:
            q = [p[leg + j] for j in ("_hip", "_knee", "_paw")]
            r = [rest[leg + j] for j in ("_hip", "_knee", "_paw")]
            if leg[0] == "f":
                out["foreleg_bend"] = max(out["foreleg_bend"], bend(q))
            for i in (0, 1):
                out["stretch"] = max(out["stretch"], abs(
                    dist(q[i], q[i + 1]) / dist(r[i], r[i + 1]) - 1))
        for a, b in (("spine_front", "spine_mid"), ("spine_mid", "spine_rear"),
                     ("spine_front", "neck"), ("neck", "head")) * body:
            out["stretch"] = max(out["stretch"], abs(
                dist(p[a], p[b]) / dist(rest[a], rest[b]) - 1))
    # where each foot stands: the longest runs in which it does not move.
    # It stood still before the first frame and stands after the last one,
    # which gives a foot that swings at once, or lands last, its plant.
    frames = [frames[0]] * 2 + list(frames) + [frames[-1]] * 2
    plants = {}
    for leg in LEGS:
        xs, runs, i = [p[sole[leg]] for p in frames], [], 0
        while i < len(xs):
            j = i
            while j + 1 < len(xs) and dist(xs[j], xs[j + 1]) < STILL:
                j += 1
            if j - i >= 2:
                runs.append((i, j))
            i = j + 1
        plants[leg] = runs
        floor = rest[sole[leg]][up]
        for i, j in runs:
            for x in xs[i:j + 1]:
                out["drift"] = max(out["drift"], dist(x, xs[i]))
                out["gap"] = max(out["gap"], abs(x[up] - floor))
        # in the air: between two plants, higher than the floor
        for (_, a), (b, _) in zip(runs, runs[1:]):
            out["clearance"] = min([out["clearance"]] + [
                x[up] - floor for x in xs[a + 2:b - 1]])
            out["landing"] = max([out["landing"]] + [
                min(dist(x, xs[a]), dist(x, xs[b]))
                for x in xs[a + 1:b] if x[up] - floor < 0.005])
    for f in range(len(frames)):
        out["least_support"] = min(out["least_support"], sum(
            any(i <= f <= j for i, j in plants[leg]) for leg in LEGS))
    lifts = sorted((run[1], leg) for leg in LEGS for run in plants[leg][:-1])
    out["swings"] = {leg: len(plants[leg]) - 1 for leg in LEGS}
    out["order"] = [leg for _, leg in lifts]
    steps = out["swings"]["fl"] + out["swings"]["fr"]
    out["cadence"] = steps / seconds
    d = abs(frames[-1]["spine_mid"][0] - frames[0]["spine_mid"][0])
    out["stride"] = 2 * d / (steps - 1) if steps > 1 else 0.0
    out["distance"] = d
    return out


LIMITS = {"foreleg_bend": 2.0, "stretch": 0.005, "drift": 0.005,
          "gap": 0.005}


def failures(m):
    bad = [f"{k} {m[k]:.5f} > {v}" for k, v in LIMITS.items() if m[k] > v]
    if m["least_support"] < 2:
        bad.append(f"only {m['least_support']} feet down")
    if not m["clearance"] > 0.0005:
        bad.append(f"swinging paw clears the floor by {m['clearance']:.5f}")
    pairs = m["swings"]
    if pairs["fl"] != pairs["rr"] or pairs["fr"] != pairs["rl"] \
            or abs(pairs["fl"] - pairs["fr"]) > 1:
        bad.append(f"the feet do not take turns: {pairs}")
    if not 1.0 - 1e-6 <= m["cadence"] <= 3.0 + 1e-6:
        bad.append(f"cadence {m['cadence']:.2f}")
    return bad


def turned_back(frames):
    """*frames*, the last one turned back if the animal is turned round on
    the very frame it arrives.  Every joint keeps its own depth lane at a
    turn, in Blender too, so only x changes."""
    ahead = [p["spine_front"][0] > p["spine_rear"][0] for p in frames[-2:]]
    if ahead[0] == ahead[1]:
        return frames
    mid = frames[-1]["spine_mid"][0]
    return frames[:-1] + [{j: [2 * mid - v[0], *v[1:]]
                           for j, v in frames[-1].items()}]


def in_trace(replay, who, f0, f1):
    """The walk as the trace has it, with the frames halfway between."""
    return halfway(turned_back(
        [{j: list(p[:2]) for j, p in replay.joints(who, f).items()}
         for f in range(f0, f1 + 1)]))


def walks(trace):
    """``[(who, f0, f1, x)]`` of the walks asked for, from the events."""
    out = []
    for e in trace["events"]:
        p = e.get("params") or {}
        if e["event"] == "step" and e["action"] == "trot_to" \
                and p.get("gait"):
            out.append((e.get("who") or p["who"], e["frame"],
                        e["frame"] + e["frames"], p["x"]))
    return out


def in_blender(blend, trace_path):
    import bpy
    T = json.loads(Path(trace_path).read_text())
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    sc, res = bpy.context.scene, []
    for who, f0, f1, x in walks(T):
        rig = next(o for o in sc.objects if o.type == "ARMATURE"
                   and o.name.startswith(who + ".quad"))
        frames = []
        for b in range(1 + 2 * f0, 2 + 2 * f1):
            sc.frame_set(b)
            ev = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
            M, B = ev.matrix_world, ev.pose.bones
            at = lambda n, end="head": list(M @ getattr(B[n], end))  # noqa
            p = {"spine_rear": at("pelvis"), "spine_mid": at("spine"),
                 "spine_front": at("chest"), "neck": at("neck"),
                 "head": at("head")}
            for leg in LEGS:
                for j in ("hip", "knee", "paw", "sole"):
                    p[f"{leg}_{j}"] = at(f"{leg}_{j}")
            frames.append(p)
        frames = turned_back(frames)
        m = measure(frames, frames[0], (f1 - f0) / 15, up=2,
                    sole={leg: leg + "_sole" for leg in LEGS})
        m.update(who=who, f0=f0, f1=f1, frames=len(frames),
                 failed=failures(m))
        res.append(m)
    return res


if __name__ == "__main__":
    got = in_blender(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(json.dumps(got, indent=1))
    for m in got:
        print({k: round(v, 5) if isinstance(v, float) else v
               for k, v in m.items() if k != "order"})
    sys.exit(1 if any(m["failed"] for m in got) or not got else 0)
