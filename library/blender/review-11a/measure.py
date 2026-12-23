"""
Milestone 11a: baseline measurements of an animal in a recorded trace.

    python measure.py scene.trace.json[.gz] ANIMAL out.json [--rider NAME]

Reads only the trace (through trace_replay.Replay), on PAM's own frames
(15 fps, zero-based).  Reports:

  shown        the frame ranges on which the animal is on screen
  moves        what it is doing on each frame, read from the motion:
               "trot" (its body travels along the floor), "jump" (it
               travels and its paws leave the floor's level: a deliberate
               leap, written as pose changes with dx and dy), "morph" (a
               pose change on the spot), "hold" (nothing moves)
  trots,       each trot and each jump as [first, last] frames.  *first*
  jumps        is the frame it moves from, so the first step is counted;
               a jump also has its travel and its rise
  lengths      every bone of its skeleton, as a ratio to its length in
               its build's standing pose at its size, by kind of move:
               min, max and the frame of each.  PAM's poses are drawn,
               not rigged, and it moves joints in straight lines between
               them, so a bone changes length from pose to pose and on
               the way; this is that variation, measured.
  feet         per trot, from its first frame: how far each paw or hoof
               slides along the floor on the steps it is within 0.01 of
               the floor at both ends ("planted"), and the largest slide
               in one step.  Jumps are not trots and are left out.
  legs_people  frames on which a person's leg (hip-knee-ankle, as a line)
               passes through the animal's drawn body or head, in the
               picture plane
  props        frames on which a prop's box overlaps the animal's head
               (head disc, ears, muzzle) in the picture plane
  bubbles      for each of the animal's own lines: frames on which the
               bubble's box or tail overlaps its head disc, an ear or its
               muzzle, or a prop on its head, and how deep the overlap
               goes (into the head disc; for a prop, the smaller side of
               the overlapping rectangle; 0 for an ear or the muzzle,
               which are only tested)
  rider        with --rider: the rider's hip to the animal's "back"
               anchor while the ride lock is on (min, max, the frames),
               and "off_seat", the frames on which it is more than 0.05
               from it (the vault on and the swing off, and anything
               else that lifts the rider)
  camera       every camera move and cut

Nothing here judges; 11a's report does.
"""
import gzip
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]       # the PAM repository
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from trace_replay import Replay          # noqa: E402



def load_trace(path):
    """A trace from a .json file or a .json.gz one."""
    path = Path(path)
    if path.suffix == ".gz":
        with gzip.open(path, "rt") as fh:
            return json.load(fh)
    return json.loads(path.read_text())


def standing_pose(T, animal, r, frame):
    """{joint: (x, y)} of the animal's build standing, at its size."""
    import trace_replay
    sh = trace_replay._animal_shapes()
    tests = Path(trace_replay.__file__).resolve().parent / "tests"
    if str(tests) not in sys.path:
        sys.path.insert(0, str(tests))
    import pam_pose_tools
    _builds, poses = pam_pose_tools._modules()
    A = T["cast"][animal]["animal"]
    spec = A.get("spec") or {}
    base = poses.POSES[spec.get("standing", "dog_standing")]
    k = float(r.face(animal, frame).get("k", A.get("size", 1.0)))
    P = sh.build_pose(base, spec)
    return {j: (float(v[0]) * k, float(v[1]) * k) for j, v in P.items()}


def ranges(frames):
    out = []
    for f in sorted(frames):
        if out and f == out[-1][1] + 1:
            out[-1][1] = f
        else:
            out.append([f, f])
    return out


def classify_moves(shown, x, low, moved, tol=0.01):
    """What an animal is doing, read from its motion alone.

    *shown* is the sorted list of frames it is on screen; x[f] is where
    its body is along the floor (the spine's middle), low[f] the height
    of its lowest paw, and moved[f] whether any joint moved between
    frame f - 1 and frame f.  A *step* f is that move from f - 1 to f.

    A step on which the body travels along the floor belongs to a run of
    travel.  A run of one or two steps is a pose change that shifts the
    animal (sitting down, say) and is left as "morph".  In a longer run:

      a jump   every step on which the lowest paw changes height by more
               than *tol*, and the level steps between a take-off and
               the landing that follows it in the same run (the top of a
               leap).  PAM has no jump action for an animal; a deliberate
               jump is written as pose changes with dx and dy, and this
               is how it shows in the motion.
      a trot   every other step of the run: the body travels and no paw
               leaves the floor's level.

    Returns (kind, trots, jumps).  kind[f] is "trot", "jump", "morph" or
    "hold" for the step that arrives at f (the first frame shown is
    "hold").  trots and jumps are lists of [first, last] frames, where
    *first* is the frame the animal moves FROM, still at rest or just
    landed, so that the first step of every trot and jump is inside its
    range; consecutive ranges share that frame.
    """
    kind = {f: "hold" for f in shown}
    step = {}
    prev = None
    for f in shown:
        if prev is not None and prev == f - 1:
            if abs(x[f] - x[prev]) > 1e-4:
                step[f] = "travel"
            elif moved.get(f):
                step[f] = "pose"
        prev = f
    for f, k in step.items():
        if k == "pose":
            kind[f] = "morph"
    trots, jumps = [], []
    for a, b in ranges([f for f, k in step.items() if k == "travel"]):
        if b - a + 1 < 3:
            for f in range(a, b + 1):
                kind[f] = "morph"
            continue
        up = {f: abs(low[f] - low[f - 1]) > tol for f in range(a, b + 1)}
        air, level = False, None
        for f in range(a, b + 1):
            if up[f]:
                if not air:
                    air, level = True, low[f - 1]
                kind[f] = "jump"
                if abs(low[f] - level) <= tol:
                    air = False                  # back at the take-off level
            elif air and any(up[g] for g in range(f + 1, b + 1)):
                kind[f] = "jump"                 # level at the top of a leap
            else:
                air = False                      # landed, on a new level
                kind[f] = "trot"
        for k, into in (("trot", trots), ("jump", jumps)):
            for p, q in ranges([f for f in range(a, b + 1) if kind[f] == k]):
                into.append([p - 1, q])
    return kind, sorted(trots), sorted(jumps)


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def seg_point(a, b, p):
    """Distance from point p to segment ab."""
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L < 1e-12 else max(0.0, min(1.0, ((p[0] - ax) * dx
                                                 + (p[1] - ay) * dy) / L))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def seg_seg(a, b, c, d):
    """Distance between segments ab and cd (0 when they cross)."""
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), \
        orient(c, d, b)
    if (o1 * o2 < 0) and (o3 * o4 < 0):
        return 0.0
    return min(seg_point(a, b, c), seg_point(a, b, d),
               seg_point(c, d, a), seg_point(c, d, b))


def box_point(box, c):
    """Distance from the box [x, y, w, h] (center, size) to point c
    (0 inside it)."""
    x, y, w, h = box
    dx = max(abs(c[0] - x) - w / 2, 0.0)
    dy = max(abs(c[1] - y) - h / 2, 0.0)
    return math.hypot(dx, dy)


def box_disc(box, c, r):
    """Does the box overlap the disc of radius r about c?"""
    return box_point(box, c) < r


def box_seg(box, a, b, r=0.0):
    x, y, w, h = box
    cs = [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2),
          (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]
    inside = abs(a[0] - x) <= w / 2 and abs(a[1] - y) <= h / 2
    if inside:
        return True
    return min(seg_seg(a, b, cs[i], cs[(i + 1) % 4]) for i in range(4)) <= r


def main(argv):
    trace_path, animal, out_path = argv[:3]
    rider = argv[argv.index("--rider") + 1] if "--rider" in argv else None
    T = load_trace(trace_path)
    r = Replay(T)
    N = r.frames
    fps = r.fps
    cast = T["cast"]
    if animal not in cast or not cast[animal].get("animal"):
        raise SystemExit(f"'{animal}' is not an animal build in this trace "
                         f"(a cat, a quadruped build or an upright animal)")
    info = cast[animal]
    edges = [tuple(e) for e in info["edges"]]

    shown = [f for f in range(N) if r.figure_opacity(animal, f) > 0.01]
    out = {"trace": Path(trace_path).name.replace(".gz", ""),
           "animal": animal, "fps": fps, "frames": N,
           "shown": ranges(shown)}

    # what the animal is doing on each frame, found in the motion (see
    # classify_moves): trots, deliberate jumps, pose changes, holds
    J = {f: r.joints(animal, f) for f in shown}
    paws = [j for j in info["joints"] if j.endswith("_paw")]
    moved = {}
    for i, f in enumerate(shown):
        if i and shown[i - 1] == f - 1:
            moved[f] = any(abs(J[f][j][0] - J[f - 1][j][0]) > 1e-4
                           or abs(J[f][j][1] - J[f - 1][j][1]) > 1e-4
                           for j in J[f])
    kind, trots, jumps = classify_moves(
        shown, {f: J[f]["spine_mid"][0] for f in shown},
        {f: min(J[f][p][1] for p in paws) for f in shown}, moved)
    out["moves"] = {k: ranges([f for f in shown if kind[f] == k])
                    for k in ("trot", "jump", "morph", "hold")}
    out["trots"] = [["trot", a, b] for a, b in trots]
    out["jumps"] = [
        {"frames": [a, b],
         "travel": round(abs(J[b]["spine_mid"][0] - J[a]["spine_mid"][0]), 3),
         "rise": round(max(min(J[f][p][1] for p in paws)
                           for f in range(a, b + 1))
                       - min(J[a][p][1] for p in paws), 3)}
        for a, b in jumps]

    # bone lengths against the build's standing pose at the animal's
    # size (pam/poses.py through pam/animal_shapes.build_pose, as
    # QuadrupedGraph makes it), not against whatever pose it enters in
    I = standing_pose(T, animal, r, shown[0])
    L = {(a, b): dist(I[a], I[b]) for a, b in edges}
    out["rest_lengths"] = {f"{a}-{b}": round(v, 4) for (a, b), v in L.items()}
    lengths = {}
    for k in ("trot", "jump", "morph", "hold"):
        fr = [f for f in shown if kind[f] == k]
        if not fr:
            continue
        row = {}
        for (a, b), rest in L.items():
            if rest < 1e-6:
                continue
            ratios = [(dist(J[f][a], J[f][b]) / rest, f) for f in fr]
            lo, hi = min(ratios), max(ratios)
            row[f"{a}-{b}"] = [round(lo[0], 3), lo[1], round(hi[0], 3), hi[1]]
        lo = min(v[0] for v in row.values())
        hi = max(v[2] for v in row.values())
        lengths[k] = {"frames": len(fr), "min": lo, "max": hi, "bones": row}
    out["lengths"] = lengths

    # the paws during each trot.  A trot's frames run from the frame it
    # starts from (the animal still at rest there) to its last, so the
    # first step is counted like every other.
    feet = []
    for act, f0, f1 in out["trots"]:
        fr = list(range(f0, f1 + 1))
        floor = min(J[f][p][1] for f in fr for p in paws)
        worst = 0.0
        total = {p: 0.0 for p in paws}
        planted = {p: 0 for p in paws}
        for f0_, f1_ in zip(fr, fr[1:]):
            for p in paws:
                if (J[f0_][p][1] - floor < 0.01
                        and J[f1_][p][1] - floor < 0.01):
                    d = abs(J[f1_][p][0] - J[f0_][p][0])
                    total[p] += d
                    planted[p] += 1
                    worst = max(worst, d)
        travel = abs(J[fr[-1]]["spine_mid"][0] - J[fr[0]]["spine_mid"][0])
        feet.append({"step": act, "frames": [fr[0], fr[-1]],
                     "steps": len(fr) - 1,
                     "travel": round(travel, 3),
                     "slide_per_paw": {p: round(v, 3)
                                       for p, v in total.items()},
                     "planted_steps": planted,
                     "worst_step_slide": round(worst, 4)})
    out["feet"] = feet

    # the animal's drawn parts
    A = {f: r.animal_points(animal, f, J[f]) for f in shown}

    def head_parts(a):
        S = a["_sizes"]
        discs = [(tuple(a["head"]), S["head"], "head")]
        segs = []
        for nm in ("near", "far"):
            if f"ear_{nm}_base" in a:
                segs.append((tuple(a[f"ear_{nm}_base"]),
                             tuple(a[f"ear_{nm}_tip"]), S.get("ear", 0.0),
                             f"ear_{nm}"))
        if "muzzle_back" in a:
            segs.append((tuple(a["muzzle_back"]), tuple(a["muzzle_tip"]),
                         S.get("muzzle", 0.0), "muzzle"))
        return discs, segs

    # people's legs through the animal's body or head
    legs = {}
    for name, c in cast.items():
        if name == animal or c.get("figure_type") != "human":
            continue
        hit, worst = [], (1e9, None)
        for f in shown:
            if r.figure_opacity(name, f) <= 0.01:
                continue
            P = r.joints(name, f)
            a = A[f]
            S = a["_sizes"]
            body = (tuple(a["body_rear"]), tuple(a["body_front"]),
                    S["body"] / 2)
            d_min = 1e9
            for side in "lr":
                for u, v in (("hip", "knee"), ("knee", "ankle")):
                    if side + u not in P or side + v not in P:
                        continue
                    p, q = P[side + u], P[side + v]
                    d = seg_seg(p, q, body[0], body[1]) - body[2]
                    d = min(d, seg_point(p, q, a["head"]) - S["head"])
                    d_min = min(d_min, d)
            if d_min < 0:
                hit.append(f)
            if d_min < worst[0]:
                worst = (d_min, f)
        if hit or worst[0] < 0.25:
            legs[name] = {"frames": len(hit), "ranges": ranges(hit),
                          "closest": [round(worst[0], 3), worst[1]]}
    out["legs_people"] = legs

    # props over the animal's head
    props = {}
    for rec in T.get("prop_objects") or []:
        hit = []
        deepest = (0.0, None)
        for f in shown:
            p = r.prop(rec, f)
            if not p["visible"] or not p["box"] or len(p["box"]) < 4:
                continue
            if p["box"][2] > 6.0:
                continue                 # a backdrop or a long wall
            discs, segs = head_parts(A[f])
            touch = [nm for c, rad, nm in discs if box_disc(p["box"], c, rad)]
            touch += [nm for s0, s1, rad, nm in segs
                      if box_seg(p["box"], s0, s1, rad)]
            if touch:
                hit.append(f)
        if hit:
            props[rec["name"]] = {"frames": len(hit), "ranges": ranges(hit)}
    out["props_at_head"] = props

    # the animal's own bubbles against its head
    bubbles = []
    on_head = [p["prop"] for p in T.get("props") or []
               if p.get("kind") == "attach" and p.get("char") == animal
               and "head" in (p.get("joints") or [])]
    for b in T.get("bubbles") or []:
        if b.get("owner") != animal:
            continue
        fr = [f for f in shown if b["id"] in r.bubbles_on(f)]
        if not fr:
            continue
        hits, deep = {}, {}

        def hit(key, f, depth):
            hits.setdefault(key, []).append(f)
            deep[key] = max(deep.get(key, 0.0), depth)

        for f in fr:
            x, y = r.bubble_position(b["id"], f)
            box = [x, y, b["w"], b["h"]]
            tail = [(x + t[0], y + t[1]) for t in b.get("tail") or []]
            discs, segs = head_parts(A[f])
            for c, rad, nm in discs:
                d = box_point(box, c)
                if d < rad:
                    hit("box:" + nm, f, rad - d)
                if tail:
                    d = min(seg_point(tail[i], tail[(i + 1) % 3], c)
                            for i in range(3))
                    if d < rad:
                        hit("tail:" + nm, f, rad - d)
            for s0, s1, rad, nm in segs:
                if box_seg(box, s0, s1, rad):
                    hit("box:" + nm, f, 0.0)
                if tail and min(seg_seg(tail[i], tail[(i + 1) % 3], s0, s1)
                                for i in range(3)) <= rad:
                    hit("tail:" + nm, f, 0.0)
            for rec in T.get("prop_objects") or []:
                if rec["name"] not in on_head:
                    continue
                p = r.prop(rec, f)
                if p["visible"] and p["box"] and len(p["box"]) >= 4:
                    px, py, pw, ph = p["box"]
                    ox = (pw + b["w"]) / 2 - abs(px - x)
                    oy = (ph + b["h"]) / 2 - abs(py - y)
                    if ox > 0 and oy > 0:
                        hit("box:" + rec["name"], f, min(ox, oy))
        bubbles.append({"id": b["id"], "text": b["text"].replace("\n", " "),
                        "frames": [fr[0], fr[-1]],
                        "overlaps": {k: {"frames": ranges(v),
                                         "depth": round(deep[k], 3)}
                                     for k, v in hits.items()}})
    out["bubbles"] = bubbles

    # the rider on the animal's back
    if rider:
        rows = []
        for c in T.get("constraints") or []:
            if c.get("type") == "root_lock" and c.get("who") == rider \
                    and c.get("target") == animal:
                ds = []
                for f in range(c["f0"], c["f1"] + 1):
                    if f not in A:
                        continue
                    P = r.joints(rider, f)
                    hip = P[c.get("joint", "lhip")]
                    ds.append((dist(hip, A[f]["back"]), f,
                               hip[1] - A[f]["back"][1]))
                if ds:
                    rows.append({"id": c["id"], "frames": [c["f0"], c["f1"]],
                                 "offset": c.get("offset"),
                                 "hip_to_back_min": [round(min(ds)[0], 4),
                                                     min(ds)[1]],
                                 "hip_to_back_max": [round(max(ds)[0], 4),
                                                     max(ds)[1]],
                                 "hip_above_back": [
                                     round(min(d[2] for d in ds), 4),
                                     round(max(d[2] for d in ds), 4)],
                                 "off_seat": ranges(
                                     [d[1] for d in ds if d[0] > 0.05])})
        out["rider"] = {"who": rider, "locks": rows}

    cam = [{"f0": r.f(m["t0"]), "f1": r.f(m["t1"]),
            "to": [round(m["to"]["center"][0], 3),
                   round(m["to"]["center"][1], 3),
                   round(m["to"]["width"], 3)]}
           for m in T.get("camera") or []]
    out["camera"] = {"initial": T.get("camera_initial"), "moves": cam}
    Path(out_path).write_text(json.dumps(out, indent=1))
    through = sorted(k for k, v in legs.items() if v["frames"])
    print(f"{animal}: shown {out['shown']}; trots {len(trots)}; "
          f"legs through body: {through}; "
          f"props at head: {sorted(props)}")


if __name__ == "__main__":
    main(sys.argv[1:])
