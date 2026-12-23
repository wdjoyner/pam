"""
Milestone 11a, floating names: what turning introductions on changed.

    python compare_names.py BEFORE.trace.json[.gz] AFTER.trace.json[.gz]

Compares two traces of the same scene, key by key, and sets aside what
introductions are meant to change:

* the "label" of a figure's look (the name on its head);
* overlays of kind "name_intro" (the floating names);
* a prop's "print" (its printed words fading by themselves);
* the shapes those need, and the counts of shapes and overlays;
* the ``introductions`` and ``introduce`` steps in the action list and
  the events they give.

Everything else must be equal: every joint track, the camera, every
prop, bubble, block and opacity list.  Prints a JSON report; "other" is
what differs besides the introductions (empty when nothing does), and
the exit status is 1 when it is not empty.  Needs neither Manim nor
Blender.
"""
import gzip
import json
import sys
from pathlib import Path

STEPS = ("introductions", "introduce")


def load(path):
    path = Path(path)
    if path.suffix == ".gz":
        return json.loads(gzip.open(path, "rt", encoding="utf-8").read())
    return json.loads(path.read_text())


def _without(d, *keys):
    return {k: v for k, v in d.items() if k not in keys}


def _is_intro(item):
    """Is this action or event one of the introductions' own?"""
    text = json.dumps(item)
    return any(f'"{s}"' in text for s in STEPS)


def _renumber(items):
    """Actions and events without the introductions' own, and without
    the running numbers that their presence shifts."""
    out = []
    for it in items:
        if _is_intro(it):
            continue
        out.append(_without(it, "id", "index", "step", "action_id", "i")
                   if isinstance(it, dict) else it)
    return out


def compare(A, B):
    rep = {"labels_removed": {}, "names": [], "prints": [], "other": {}}
    for key in sorted(set(A) | set(B)):
        a, b = A.get(key), B.get(key)
        if a == b:
            continue
        if key == "looks":
            for who in sorted(set(a) | set(b)):
                ra = [[t, _without(l, "label")] for t, l in a.get(who, [])]
                rb = [[t, _without(l, "label")] for t, l in b.get(who, [])]
                if ra != rb:
                    rep["other"][f"looks.{who}"] = "differs"
                la = [(l.get("label") or {}).get("text")
                      for _, l in a.get(who, [])]
                lb = [(l.get("label") or {}).get("text")
                      for _, l in b.get(who, [])]
                if la != lb:
                    rep["labels_removed"][who] = [la, lb]
        elif key == "overlays":
            old = [_without(o, "id", "shape") for o in a]
            new = [_without(o, "id", "shape") for o in b
                   if o["kind"] != "name_intro"]
            if old != new:
                rep["other"]["overlays"] = "differs"
            rep["names"] = [o["char"] for o in b
                            if o["kind"] == "name_intro"]
        elif key == "prop_objects":
            if len(a) != len(b):
                rep["other"]["prop_objects"] = f"{len(a)} and {len(b)}"
                continue
            for x, y in zip(a, b):
                if _without(x, "print") != _without(y, "print"):
                    rep["other"][f"prop_objects.{x['name']}"] = sorted(
                        k for k in set(x) | set(y)
                        if k != "print" and x.get(k) != y.get(k))
                if x.get("print") != y.get("print"):
                    rep["prints"].append(y["name"])
        elif key == "shapes":
            rep["shapes"] = [len(a), len(b)]
        elif key == "stats":
            diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
            if set(diff) - {"shapes", "overlays"}:
                rep["other"]["stats"] = diff
        elif key in ("actions", "events"):
            if _renumber(a) != _renumber(b):
                rep["other"][key] = f"{len(a)} and {len(b)} entries"
            rep[f"{key}_added"] = len(b) - len(a)
        elif key == "trace_version":
            rep["trace_version"] = [a, b]
        elif isinstance(a, dict) and isinstance(b, dict):
            rep["other"][key] = sorted(
                k for k in set(a) | set(b) if a.get(k) != b.get(k))
        else:
            rep["other"][key] = "differs"
    return rep


def main(argv):
    rep = compare(load(argv[0]), load(argv[1]))
    print(json.dumps(rep, indent=1))
    return 1 if rep["other"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
