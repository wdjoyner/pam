"""Stage 12d: finished heads on plain turning bodies, in a built scene.

    python heads_study.py SCENE.trace.json SCENE.blend OUT.blend who[,who...]

SCENE.blend is a build of trace2blender.py.  Today's figures of the people
named, and their clothes, are hidden; everything else stays.
"""
import importlib.util
import os
import sys

import bpy
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
sys.path.insert(0, REPO)
import trace2blender as t2b                                     # noqa: E402
from library.blender.human import faces, heads, plain           # noqa: E402

spec = importlib.util.spec_from_file_location("turn_study", os.path.join(
    REPO, "library/blender/review-12c/turn_study.py"))
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


def material(name, color, roughness):
    return t2b.material(bpy, name, t2b.hex_rgba(color), roughness=roughness)


def main(trace, blend, out, people):
    T = t2b.load_trace(trace)
    rates, opt = t2b.load_rates(T), t2b.Options()
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(blend))
    sc = bpy.context.scene
    frames = np.arange(1, sc.frame_end + 1)
    floor = t2b.floor_schedule(T) or [(0.0, t2b.ground_level(T))]

    def ground(b):
        z = [g for t, g in floor if t <= (b - 1) / 30.0 + 1e-6]
        return (z[-1] if z else floor[0][1]) - t2b.LIMB_R * 0.6

    helpers = (t2b._fcurve, t2b.write_fcurve, t2b.key_visibility)
    for who in people.split(","):
        study.hide_today(who)
        look = heads.load(who)
        cloth = T["looks"][who][0][1]["edges"]["lshoulder-torso"]["color"]
        colors = {"skin": material(f"{who}.limbs", look["skin"], 0.85),
                  "cloth": material(f"{who}.cloth", cloth, 0.85)}
        rig, body, r = plain.add_person(
            bpy, sc, T, opt, who,
            lambda n, f: t2b.sample_character(n, T, rates, opt, f), helpers,
            "body", study.hand_depths(who, frames), ground, colors, None)
        head = faces.put(bpy, bpy.data.collections[f"{who}_body"], rig,
                         r["rest"], look, f"{who}.head.finished", material)
        spans = t2b.speech_spans(T, who)
        faces.animate(bpy, head, who, r["yaw"],
                      t2b.mouth_keys(spans) if spans else None, opt.fps,
                      t2b._fcurve, t2b.write_fcurve)
        t2b.key_visibility([head], r["shown"], opt.fps)
        print("head", who, len(head.data.vertices), "vertices, speaks",
              [(round(a, 2), round(b, 2)) for a, b in spans])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out))


if __name__ == "__main__":
    main(*sys.argv[1:])
