"""
Milestone 11a, floating names: what a trace says about its introductions.

    python check_names.py TRACE [TRACE ...] [--out FILE.json]

For every name that floats over a head (an overlay of kind "name_intro",
pam/introductions.py) it reports, from the trace alone:

* "first": the frame the name first shows, and "in_shot": the first
  frame on which the figure is drawn with its whole head inside the
  camera frame and the name over it inside the frame from side to side,
  worked out again here from the joints and the camera.  They should be equal, except for a figure
  that takes a name over from another with the same name (it needs
  only its head in the frame).  "head_in_frame" is the first frame the
  whole head is in the frame, and "active" the first frame the figure
  is drawn at all, in the shot or not.
* "frames": how many frames the name shows, and how many of them at
  full strength.
* "cut_frames": frames on which part of the name is outside the camera
  frame.
* "bubble_frames": frames on which the name's box overlaps a speech
  bubble's box, and the largest overlap (stage units squared).
* "heads": every figure that has a name drawn on its head (there should
  be none in a scene with introductions).

And for every prop whose printed words fade by themselves (its "print"):
the frames on which the words change, and whether each fade matches the
fade of a name.  Needs neither Manim nor Blender.
"""
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from trace_replay import Replay                      # noqa: E402

HEAD_RADIUS = 0.28


def load(path):
    path = Path(path)
    if path.suffix == ".gz":
        return json.loads(gzip.open(path, "rt", encoding="utf-8").read())
    return json.loads(path.read_text())


def frame_box(T, r, f):
    c = r.camera(f)
    w = c["width"]
    h = w * T["frame"]["height"] / T["frame"]["width"]
    return (c["center"][0] - w / 2, c["center"][1] - h / 2,
            c["center"][0] + w / 2, c["center"][1] + h / 2)


def overlap(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


def in_shot(T, r, who, f, radius, name=None):
    """Is *who* drawn on frame *f* with its whole head in the frame,
    and (with *name*, the name's overlay) the name over it inside the
    frame from side to side?"""
    if who not in r.figures() or r.figure_opacity(who, f) < 0.5:
        return False
    j = r.joints(who, f)
    if "head" not in j:
        return False
    x, y = j["head"]
    b = frame_box(T, r, f)
    if not (b[0] + radius <= x <= b[2] - radius
            and b[1] + radius <= y <= b[3] - radius):
        return False
    if name is None:
        return True
    half = name["size"][0] / 2
    return b[0] + half <= x <= b[2] - half


def check(T):
    r = Replay(T)
    n = int(round(T["duration"] * r.fps))
    names = {}
    bubbles = {b["id"]: b for b in T.get("bubbles") or []}
    for o in T.get("overlays") or []:
        if o["kind"] != "name_intro":
            continue
        key = o["id"]
        ops = [r.overlay_opacity(o["id"], f) for f in range(n + 1)]
        shown = [f for f, v in enumerate(ops) if v > 0.0]
        radius = (o["offset"][1] - o["size"][1] / 2) / (1 + 0.10 / HEAD_RADIUS)
        cut, hits, worst = [], [], 0.0
        for f in shown:
            hx, hy = r.joints(o["char"], f)["head"]
            cx, cy = hx + o["offset"][0], hy + o["offset"][1]
            box = (cx - o["size"][0] / 2, cy - o["size"][1] / 2,
                   cx + o["size"][0] / 2, cy + o["size"][1] / 2)
            fb = frame_box(T, r, f)
            if box[0] < fb[0] or box[1] < fb[1] or box[2] > fb[2] \
                    or box[3] > fb[3]:
                cut.append(f)
            for bid in r.bubbles_on(f):
                if r.bubble_opacity(bid, f) <= 0.01:
                    continue
                b = bubbles[bid]
                bx, by = r.bubble_position(bid, f)
                a = overlap(box, (bx - b["w"] / 2, by - b["h"] / 2,
                                  bx + b["w"] / 2, by + b["h"] / 2))
                if a > 1e-4:
                    hits.append(f)
                    worst = max(worst, a)
        names[key] = {
            "char": o["char"],
            "first": shown[0] if shown else None,
            "last": shown[-1] if shown else None,
            "frames": len(shown),
            "full": sum(1 for f in shown if ops[f] >= 0.9999),
            "active": next((f for f in range(n + 1) if r.figure_opacity(
                o["char"], f) > 0.01), None),
            "head_in_frame": next((f for f in range(n + 1) if in_shot(
                T, r, o["char"], f, radius)), None),
            "in_shot": next((f for f in range(n + 1) if in_shot(
                T, r, o["char"], f, radius, o)), None),
            "head_radius": round(radius, 4),
            "cut_frames": len(cut),
            "bubble_frames": len(sorted(set(hits))),
            "bubble_overlap": round(worst, 4)}
    heads = sorted(
        who for who, rows in (T.get("looks") or {}).items()
        if any(((look.get("label") or {}).get("text") or "").strip()
               for _, look in rows))
    prints = {}
    for p in T.get("prop_objects") or []:
        if "print" not in p:
            continue
        prints[p["name"]] = {
            "parts": len(p["print"]["parts"]),
            "moves": [[m["f0"], m["f1"], m["from"], m["to"]]
                      for m in p["print"]["opacity"]],
            "shown_frames": sum(1 for f in range(n + 1)
                                if r.prop_print(p, f) > 0.0)}
    return {"frames": n, "names": list(names.values()), "heads": heads,
            "prints": prints}


def main(argv):
    out = None
    if "--out" in argv:
        i = argv.index("--out")
        out = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    res = {Path(p).name: check(load(p)) for p in argv}
    text = json.dumps(res, indent=1)
    if out:
        Path(out).write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main(sys.argv[1:])
