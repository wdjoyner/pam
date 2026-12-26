"""Milestone 11g: run the limits table on one scene's three builds.

    python -m library.blender.acceptance.run order DIR TRACE
    python -m library.blender.acceptance.run check DIR TRACE
        [--measured review-11a/measurements/SCENE.json]

DIR holds the samples (sample.py) of three builds of one trace:

  film.npz      --quadrupeds auto --quadruped-skins auto (what is filmed)
  parity.npz    the same with --parity (held to the trace)
  control.npz   --parity alone (the rigid control)
  seek.npz      film.blend reopened and visited in the order of
                DIR/seek_order.json, which "order" writes

"check" writes DIR/results.json (every finding) and prints the
failures and the visual warnings.  It exits 1 if anything failed.
"""
import json
import sys
from pathlib import Path

from . import checks as C
from . import store

METER = (0.0, 0.042)       # donkey/RIDE.md: the meter on a finished donkey


def scene(d, name, T):
    p = Path(d) / f"{name}.npz"
    return C.Scene(store.load(p), T) if p.exists() else None


def main(argv):
    cmd, d, trace = argv[:3]
    T = store.load_trace(trace)
    if cmd == "order":
        S = scene(d, "film", T)
        order = C.seek_frames(S)
        (Path(d) / "seek_order.json").write_text(json.dumps(order))
        print(len(order), "frames")
        return 0
    out = {}
    S = scene(d, "film", T)
    if S:
        out["film"] = C.film(S, METER)
        if "--measured" in argv:
            m = json.loads(Path(
                argv[argv.index("--measured") + 1]).read_text())
            out["film"] += C.ordinary_poses(S, m)
        again = Path(d) / "seek.npz"
        if again.exists():
            out["seek"] = C.seeking(S, store.load(again))
    S = scene(d, "parity", T)
    if S:
        out["parity"] = C.parity(S)
    S = scene(d, "control", T)
    if S:
        out["control"] = C.control(S)
    (Path(d) / "results.json").write_text(json.dumps(out, indent=1))
    bad = 0
    for build, F in out.items():
        fails = C.failed(F)
        bad += len(fails)
        print(f"{build}: {len(F)} findings, {len(fails)} failed")
        for f in fails:
            n = sum(b - a + 1 for a, b in f["over"])
            print(f"  FAIL {f['check']:26s} {f['who'][:36]:36s} "
                  f"{f['worst']:.5g} > {f['limit']} at {f['at']} "
                  f"({n} frames) {f['note'][:60]}")
        for f in F:
            if f["ok"] is None and f["worst"] and f["check"] in (
                    "visible.eye", "visible.nose", "visible.behind"):
                print(f"  warn {f['check']:26s} {f['who'][:36]:36s} "
                      f"{f['frames']} frames, first {f['at']}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
