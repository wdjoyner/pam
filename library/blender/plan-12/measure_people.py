"""What the people of a film ask of the 10a rig (Milestone 12 plan). Reads traces only.

    python library/blender/plan-12/measure_people.py OUT.json TRACE.json [TRACE.json ...]

Per person and trace, over the PAM frames on which they are visible:
front    frames in a front view (human/pose.facing: shoulders more than half a scale apart)
lean     frames with the spine more than 30 degrees from upright
out      frames with some bone of the profile rig drawn outside 0.85 to 1.15 of its length
elbow, knee   the deepest bend in the picture, degrees
width    sx / sy, 1 for a person scaled alike both ways
bones    per bone: frames outside the band, and the worst ratio
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from library.blender.human import armature, pose  # noqa: E402
from trace_replay import Replay  # noqa: E402


def bend(a, b, c):
    u, v = b - a, c - b
    n = np.linalg.norm(u) * np.linalg.norm(v)
    return math.degrees(math.acos(max(-1, min(1, u @ v / n)))) if n > 1e-9 else 0.0


def person(R, who, build, frames):
    bones = armature.bones(armature.rest_joints(build))
    r = dict(build=build, visible=0, front=0, lean=0, out=0, elbow=0.0, knee=0.0)
    widths, worst = set(), {}
    for f in range(frames):
        if R.figure_opacity(who, f) <= 0.01:
            continue
        r["visible"] += 1
        P = pose.points(R.joints(who, f))
        row = R.body_scale(who, f)
        s = pose.scale_of(row)
        widths.add(round(row[0] / row[1], 3))
        r["front"] += pose.facing(P, s)[1] == "front"
        up = P["neck"] - P["pelvis"]
        r["lean"] += math.degrees(math.atan2(abs(up[0]), up[2])) > 30
        bad = False
        for k, b in bones.items():
            lam = float(np.linalg.norm(P[b["tail"]] - P[b["head"]]) / (s * b["length"]))
            if pose.outside_band(lam):
                bad = True
                n, w = worst.get(k, (0, 1.0))
                if abs(math.log(max(lam, 1e-3))) > abs(math.log(max(w, 1e-3))):
                    w = round(lam, 2)
                worst[k] = (n + 1, w)
        r["out"] += bad
        for x in "lr":
            r["elbow"] = max(r["elbow"], bend(*(P[x + j] for j in ("shoulder", "elbow", "wrist"))))
            r["knee"] = max(r["knee"], bend(*(P[x + j] for j in ("hip", "knee", "ankle"))))
    r.update(elbow=round(r["elbow"]), knee=round(r["knee"]), width=sorted(widths), bones=worst)
    return r


def main(out, *traces):
    result = {}
    for path in map(Path, traces):
        T = json.loads(path.read_text())
        R = Replay(T)
        for who, info in T["cast"].items():
            if info.get("class") == "HumanGraph":
                r = person(R, who, info.get("build") or "default", round(T["duration"] * T["fps"]))
                if r["visible"]:
                    result[f"{path.parent.name}/{path.name.split('.')[0]}/{who}"] = r
    Path(out).write_text(json.dumps(result, indent=1) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:])
