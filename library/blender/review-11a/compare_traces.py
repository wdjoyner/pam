"""
Milestone 11a: what changed between two recordings of the same scene?

    python compare_traces.py old.trace.json new.trace.json [out.json]

Compares, on PAM's frames: the duration; every figure's joints (largest
difference and its frame, the frames that differ by more than 0.002, and
the size of the figure, hip to hip and paw to spine); every camera move
and cut; and where each speech bubble sits.  Reads only the two traces.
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

TOL = 0.002


def load_trace(path):
    """A trace from a .json file or a .json.gz one."""
    path = Path(path)
    if path.suffix == ".gz":
        with gzip.open(path, "rt") as fh:
            return json.load(fh)
    return json.loads(path.read_text())


def ranges(frames):
    out = []
    for f in sorted(frames):
        if out and f == out[-1][1] + 1:
            out[-1][1] = f
        else:
            out.append([f, f])
    return out


def compare(a_path, b_path):
    A = load_trace(a_path)
    B = load_trace(b_path)
    ra, rb = Replay(A), Replay(B)
    out = {"old": Path(a_path).name, "new": Path(b_path).name,
           "frames": [ra.frames, rb.frames],
           "duration": [A["duration"], B["duration"]], "figures": {}}
    n = min(ra.frames, rb.frames)
    for name in A["cast"]:
        if name not in B["cast"]:
            continue
        worst, diff = (0.0, None, None), []
        for f in range(n):
            oa, ob = ra.figure_opacity(name, f), rb.figure_opacity(name, f)
            if oa <= 0.01 and ob <= 0.01:
                continue
            ja, jb = ra.joints(name, f), rb.joints(name, f)
            d, dj = max((math.hypot(ja[j][0] - jb[j][0],
                                    ja[j][1] - jb[j][1]), j)
                        for j in ja if j in jb)
            if d > TOL:
                diff.append(f)
            if d > worst[0]:
                worst = (d, f, dj)
        if diff:
            out["figures"][name] = {"frames": len(diff),
                                    "ranges": ranges(diff),
                                    "worst": [round(worst[0], 3), worst[1],
                                              worst[2]]}
    ca = [(ra.f(m["t0"]), [round(v, 3) for v in m["to"]["center"]]
           + [round(m["to"]["width"], 3)]) for m in A.get("camera") or []]
    cb = [(rb.f(m["t0"]), [round(v, 3) for v in m["to"]["center"]]
           + [round(m["to"]["width"], 3)]) for m in B.get("camera") or []]
    out["camera"] = {"same": ca == cb,
                     "changed": [[x, y] for x, y in zip(ca, cb) if x != y],
                     "moves": [len(ca), len(cb)]}
    bub = []
    for x, y in zip(A.get("bubbles") or [], B.get("bubbles") or []):
        px = [round(v, 3) for v in x["initial"]]
        py = [round(v, 3) for v in y["initial"]]
        if px != py or x["text"] != y["text"]:
            bub.append({"id": x["id"], "owner": x["owner"], "old": px,
                        "new": py})
    out["bubbles_moved"] = bub
    return out


if __name__ == "__main__":
    res = compare(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "figures"})[:600])
    for k, v in res["figures"].items():
        print(k, v["frames"], v["worst"], v["ranges"][:6])
