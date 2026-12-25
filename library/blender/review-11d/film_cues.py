"""Which of the films' own cues the planted walk could play as they are.

    python library/blender/review-11d/film_cues.py [OUT.json]

Reads the stored traces (review-11a-names/traces) and changes nothing.
"""
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from pam import quadruped_gait as qg                        # noqa: E402
from trace_replay import Replay                             # noqa: E402

rows = []
for path in sorted((ROOT / "library/blender/review-11a-names/traces").glob(
        "*.gz")):
    T = json.loads(gzip.decompress(path.read_bytes()))
    R, scene = Replay(T), path.name.split("_names")[0]
    for e in T["events"]:
        who, n = e.get("who"), e.get("frames")
        spec = (T["cast"].get(who) or {}).get("animal") or {}
        if e["event"] != "step" or e.get("action") != "trot_to" or not n \
                or spec.get("build") not in ("sheepdog", "donkey"):
            continue
        f, face = e["frame"], R.face(who, e["frame"])
        D = e["params"]["x"] - R.joints(who, f)["spine_mid"][0]
        facing = face.get("facing", spec["facing"])
        rest = qg.standing(spec["build"], face["k"], facing)
        row = dict(scene=scene, who=who, frame=f, frames=n,
                   distance=round(abs(D), 2), k=round(face["k"], 3))
        try:
            _, info = qg.walk(rest, D, n)
            row.update(walks=True, steps=info["steps"],
                       cadence=round(info["cadence"], 2))
        except qg.GaitError as err:
            row.update(walks=False, why=str(err).split("forelegs: ")[-1])
        rows.append(row)
        print(row)
if len(sys.argv) > 1:
    Path(sys.argv[1]).write_text(json.dumps(rows, indent=1) + "\n")
