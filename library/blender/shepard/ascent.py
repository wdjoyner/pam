"""Isolated pose comparisons for Abraham 3 and 6. Never save the modified scene."""

import argparse
import json
from pathlib import Path

import bpy
import numpy as np

from trace_replay import Replay

from ..quadruped import contract, rig

FRAME = 507
LIFT = 0.17  # forepaw rise at unit drawing scale


def reach(joints, k):
    """Bend each elbow back to lift its paw while preserving both segment lengths."""
    pose = {n: np.array(p[:2], dtype=float) for n, p in joints.items()}
    forward = np.sign(pose["spine_front"][0] - pose["spine_rear"][0])
    for leg in ("fl", "fr"):
        hip, elbow, paw = [leg + "_" + part for part in ("hip", "knee", "paw")]
        upper = np.linalg.norm(pose[elbow] - pose[hip])
        lower = np.linalg.norm(pose[paw] - pose[elbow])
        pose[paw] += k * np.array([forward * 0.12, LIFT])
        axis = pose[paw] - pose[hip]
        distance = np.linalg.norm(axis)
        if not abs(upper - lower) < distance < upper + lower:
            raise ValueError("Forepaw outside the study pose's reach")
        axis /= distance
        along = (upper**2 - lower**2 + distance**2) / (2 * distance)
        normal = forward * np.array([axis[1], -axis[0]])
        pose[elbow] = pose[hip] + along * axis + np.sqrt(upper**2 - along**2) * normal
    return pose


def detail(sc, x, y, width, height):
    """Render a region of the film camera at four times the pixel density."""
    r = sc.render
    r.resolution_x, r.resolution_y = 3840, 2160
    r.use_border = r.use_crop_to_border = True
    r.border_min_x, r.border_max_x = x / 960, (x + width) / 960
    r.border_min_y, r.border_max_y = 1 - (y + height) / 540, 1 - y / 540


def resting(sc, out):
    sc.frame_set(601)
    detail(sc, 696, 376, 192, 120)
    skin = sc.objects["shepard.quad.proxy"]
    coat = skin.data.shape_keys.key_blocks["resting_coat"]
    for label in ("original", "fuller"):
        coat.mute = label == "original"
        sc.render.filepath = str(out.resolve() / f"rest-{label}.png")
        bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blend", type=Path)
    parser.add_argument("trace", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--detail", action="store_true")
    parser.add_argument("--rest", action="store_true", help="Compare the Scene 6 coat in close-up")
    args = parser.parse_args()
    replay = Replay(json.loads(args.trace.read_text()))
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
    sc = bpy.context.scene
    args.out.mkdir(parents=True, exist_ok=True)
    if args.rest:
        return resting(sc, args.out)
    arm = sc.objects["shepard.quad"]
    frame = 1 + 2 * FRAME
    sc.frame_set(frame)
    m = contract.load("shepard")
    face = replay.face("shepard", FRAME)
    info = replay.T["cast"]["shepard"]
    k = face["k"]
    pose = reach(replay.joints("shepard", FRAME), k)
    points = contract.solve(
        m["build"],
        pose,
        face.get("facing", info["animal"]["facing"]),
        k,
        face,
        info["head_radius"],
        arm["pam_lane"],
        support_drop=arm["support_drop"],
    )
    if args.detail:
        detail(sc, 349, 296, 152, 95)
    prefix = "ascent" if args.detail else "3-1015"
    for label in ("original", "raised"):
        if label == "raised":
            rig.key(arm, m, points, k, frame)
            sc.frame_set(frame)
        bones = arm.pose.bones
        dz = [
            bones["f" + side + "_sole"].head.z - bones["r" + side + "_sole"].head.z
            for side in ("l", "r")
        ]
        print(label, dz, flush=True)
        if not np.allclose(dz, 0 if label == "original" else LIFT * k, atol=0.0001):
            raise ValueError("Expected the Scene 3 ascent at Blender frame 1015")
        sc.render.filepath = str(args.out.resolve() / f"{prefix}-{label}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
