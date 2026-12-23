"""
Milestone 11a: record a project's scenes as baseline traces.

    python record_baseline.py PROJECT OUTDIR [SCENE ...]

PROJECT is a folder name under projects/ (abe-isaac, balak-balaam).  The
project is copied to OUTDIR/project, so the continuity ledger is written
there and nothing is written into the repository.  The scenes are traced
in order (each opens from the ledger the one before it left), with the
frame probe on: OUTDIR/sceneN.trace.json and OUTDIR/sceneN.frames.json.
With SCENE numbers only those are traced, still in order; a scene that
reads the ledger needs the scenes before it traced first.

OUTDIR/record.json gets, per scene: the SHA-256 of the scene file and of
the trace, the duration, the frame rate, the number of frames and the
seconds the recording took; and once, the versions of everything a trace
depends on (tests/trace_tools.environment) and the commit.

Run it with PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1, as the Milestone 10
report does.  Needs Manim (requirements.txt); no video is written.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]       # the PAM repository
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import trace_tools as tt                          # noqa: E402


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main(argv):
    proj, out = argv[0], Path(argv[1]).resolve()
    scenes = [int(n) for n in argv[2:]] or None
    src = ROOT / "projects" / proj
    out.mkdir(parents=True, exist_ok=True)
    root = out / "project"
    if root.exists():
        shutil.rmtree(root)
    shutil.copytree(src, root)
    names = json.loads((src / "project.json").read_text()).get("scenes")
    count = len(names) if names else len(list(src.glob("scene*.json")))
    rows = {}
    for n in range(1, count + 1):
        if scenes and n not in scenes:
            continue
        t0 = time.time()
        tr, fr = out / f"scene{n}.trace.json", out / f"scene{n}.frames.json"
        tt.trace_with_frames(root / f"scene{n}.json", tr, fr, root)
        T = json.loads(tr.read_text())
        rows[str(n)] = {
            "scene_sha256": sha(src / f"scene{n}.json"),
            "trace_sha256": sha(tr),
            "duration": T["duration"], "fps": T.get("fps"),
            "frames": int(round(T["duration"] * (T.get("fps") or 15))),
            "trace_version": T["trace_version"],
            "seconds": round(time.time() - t0, 1)}
        print(proj, n, rows[str(n)]["duration"], rows[str(n)]["seconds"],
              flush=True)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                            capture_output=True, text=True).stdout.strip()
    (out / "record.json").write_text(json.dumps(
        {"project": proj, "commit": commit, "environment": tt.environment(),
         "scenes": rows}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
