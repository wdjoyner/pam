"""First look at the donkey: studio stills beside Shepard, or film stills.

    python -m library.blender.donkey.review OUT_DIR [--views NAME ...] [--save FILE]
    python -m library.blender.donkey.review OUT_DIR --film SCENE.blend TRACE.json --views 483 ...

SCENE.blend is a trace2blender.py build made with --quadrupeds auto. The two
animals are shown at the same drawing scale (k = 1), as in quadruped/study.png.
"""

import argparse
import gzip
import json
import time
from pathlib import Path

import bpy
from mathutils import Vector

from trace_replay import Replay

from ..quadruped import contract, rig, sculpt
from ..shepard import review as shepard
from ..shepard.skin import dress as dress_shepard
from .skin import dress

TRACES = contract.HERE.parent / "review-11a-names/traces"
# View: camera offset, pose frame, target, width of the picture, both animals?
VIEWS = {
    "portrait": ((4, -5, 1.55), 1, (0, 0, 0.93), 4.7, True),
    "profile": ((0, -12, 1.0), 1, (0, 0, 0.95), 4.9, True),
    "front": ((6, 0, 0.5), 1, (0, 0, 0.94), 4.5, True),
    "rear": ((-4, -5, 1.7), 1, (0, 0, 0.93), 4.7, True),
    "face": ((4, -5, 1.0), 1, (1.02, 0, 1.5), 2.2, False),
    "lowered": ((2.2, -6, 1.0), 2, (0.4, 0, 0.72), 3.2, False),
}


def standing(m):
    return {n: (m["rest"][n][0], m["rest"][n][2]) for n in m["traced"]}


def lowered():
    """Balak 1, PAM 753: her lowest recorded head, recentered at unit scale."""
    path = TRACES / "balak-balaam_scene1_names.trace.json.gz"
    replay = Replay(json.loads(gzip.decompress(path.read_bytes())))
    joints, face = replay.joints("donkey", 753), replay.face("donkey", 753)
    x, y, k = joints["spine_mid"][0], joints["fl_paw"][1], face["k"]
    return {n: ((p[0] - x) / k, (p[1] - y) / k) for n, p in joints.items()}, face


def studio():
    sc = shepard.studio()
    m = contract.load("donkey")
    arm = rig.create(m, "donkey.quad", sc.collection)
    rig.proxy(arm, m, support_drop=0.12)
    for frame, (joints, face) in enumerate([(standing(m), {}), lowered()], 1):
        p = contract.solve(m["build"], joints, "right", 1, face, support_drop=0.12)
        rig.key(arm, m, p, 1, frame)
    rig.finish(arm)
    arm.show_in_front = False
    dress_shepard(sc.objects["shepard.quad"])
    dress(arm)
    return sc


def aim(sc, view):
    offset, pose, target, width, both = VIEWS[view]
    sc.frame_set(pose)
    cam, target = sc.camera, Vector(target)
    cam.location = target + Vector(offset)
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = width
    # Stand them apart across the picture, Shepard on the left.
    right = cam.rotation_euler.to_matrix() @ Vector((1, 0, 0))
    right.z = 0
    right.normalize()
    ahead = 0.0 if view == "front" else 0.12
    gap = {"front": 0.7}.get(view, 1.12)
    for name, side in (("shepard.quad", -1.12 * gap), ("donkey.quad", gap * 0.88)):
        for suffix in ("", ".proxy"):
            obj = sc.objects[name + suffix]
            obj.location = right * side - Vector((ahead, 0, 0)) if both else Vector()
            if name.startswith("shepard"):
                obj.hide_render = not both


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--film", nargs=2, type=Path, metavar=("BLEND", "TRACE"))
    parser.add_argument("--views", nargs="+", default=list(VIEWS))
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument("--save", type=Path)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    then = time.monotonic()
    if a.film:
        bpy.ops.wm.open_mainfile(filepath=str(a.film[0].resolve()))
        sc = bpy.context.scene
        obj = dress(sc.objects["donkey.quad"])
        sculpt.follow_eyes(sc, obj, Replay(json.loads(a.film[1].read_text())), "donkey")
        sc.render.resolution_x, sc.render.resolution_y = 960, 540
    else:
        sc = studio()
        sc.render.resolution_x, sc.render.resolution_y = 1280, 720
        sc.render.engine = "CYCLES"
        sc.cycles.samples = a.samples
        sc.cycles.use_denoising = True
    print("Built in", round(time.monotonic() - then, 1), "s", flush=True)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=str(a.save.resolve()), compress=True)
    for view in a.views:
        if a.film:
            sc.frame_set(int(view))
            label = a.film[0].stem + "-" + view
        else:
            aim(sc, view)
            label = view
        sc.render.filepath = str(a.out.resolve() / (label + ".png"))
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
