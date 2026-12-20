"""Milestone 10d. Build a small lifted scene for tests/test_human_lift.py.

    blender -b --python tests/blender_lift_study.py -- OUT.blend STATS.json

(or with the bpy module).  Adam's two armatures are keyed through the
10b importer with --lift, from joints made here (no Manim, no trace
file), at scale 0.85 and walking nowhere:

  frames  1 to 13   a front view sitting down: standing_front morphed
                    in a straight line to sitting_down;
  frames 14 to 20   seated (sitting_down);
  frame  21         a profile facing right (standing_side) with both
                    forearms drawn at half length;
  frame  22         the same facing left;
  frames 23, 24     standing_side as PAM draws it, facing right.

The joints are also written to STATS.json ("targets"), with the
importer's report ("stats").
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import trace2blender as t2b                                  # noqa: E402
from library.blender.human import armature, importer         # noqa: E402
from pam_pose_tools import pam_pose                          # noqa: E402

SCALE = 0.85


def targets():
    joints = armature.RIG["joints"]

    def arr(J, mirror=False):
        return np.array([[(-1 if mirror else 1) * J[k][0], J[k][1]]
                         for k in joints]) * SCALE

    stand, sit = arr(pam_pose("standing_front")), arr(pam_pose("sitting_down"))
    side = pam_pose("standing_side")
    short = dict(side)
    for s in "lr":                  # forearms at half length
        e, w = np.array(side[s + "elbow"]), np.array(side[s + "wrist"])
        short[s + "wrist"] = tuple(e + (w - e) / 2)
    rows = [stand + (sit - stand) * k / 12 for k in range(13)]
    rows += [sit] * 7
    rows += [arr(short), arr(short, mirror=True), arr(side), arr(side)]
    return joints, np.array(rows)


def main():
    out, stats_path = sys.argv[sys.argv.index("--") + 1:][:2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 30
    joints, X = targets()
    sc.frame_end = len(X)
    trace = {"fps": 15, "cast": {"adam": {"joints": joints}},
             "body_scales": {"adam": [[0, SCALE, SCALE, 1.0]]},
             "visibility": {"adam": [[0, True]]}}
    opt = t2b.Options()
    opt.lift = True
    stats = importer.add_armatures(
        bpy, sc, trace, opt, [("adam", "adam")], lambda name, frames: X,
        t2b.key_visibility, t2b._fcurve, t2b.write_fcurve)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()))
    Path(stats_path).write_text(json.dumps(
        {"stats": stats, "joints": joints, "targets": X.tolist(),
         "scale": SCALE}))


if __name__ == "__main__":
    main()
