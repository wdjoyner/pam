"""Reproducible Review A stills from a studio rig or a saved 11b.2 import."""

import argparse
import gzip
import json
import time
from pathlib import Path

import bpy
from mathutils import Vector

from trace2blender import _id_fcurves
from trace_replay import Replay

from ..quadruped import contract, importer, rig
from .skin import NOSES, dress


def studio():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    m = contract.load("shepard")
    arm = rig.create(m, "shepard.quad", sc.collection)
    rig.proxy(arm, m, support_drop=0.12)
    joints = {n: (m["rest"][n][0], m["rest"][n][2]) for n in m["traced"]}
    for f, swing in enumerate([0, -0.09, 0.09], 1):
        face = {"follow": {"tail": [swing, 0.035 if swing else 0]}}
        p = contract.solve(m["build"], joints, "right", 1, face, support_drop=0.12)
        rig.key(arm, m, p, 1, f)
    # Recenter an authored sit at unit scale. The lifted head is a
    # separate range study using the same neck length and shoulder.
    path = contract.HERE.parent / "review-11a-names/traces/abe-isaac_scene6_names.trace.json.gz"
    replay = Replay(json.loads(gzip.decompress(path.read_bytes())))
    face = replay.face("shepard", 880)
    j = replay.joints("shepard", 880)
    origin = (j["spine_mid"][0], j["fl_paw"][1])
    sit = {
        n: ((p[0] - origin[0]) / face["k"], (p[1] - origin[1]) / face["k"]) for n, p in j.items()
    }
    lift = dict(joints, head=(0.535, 0.975))
    for f, pose, expression in [(4, sit, face), (5, lift, {})]:
        p = contract.solve(m["build"], pose, "right", 1, expression, support_drop=0.12)
        rig.key(arm, m, p, 1, f)
    rig.finish(arm)
    sc.frame_end = 5
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.12))
    bpy.context.object.data.materials.append(rig.material("slate", "#607583"))
    bpy.ops.object.camera_add()
    sc.camera = bpy.context.object
    sc.camera.data.type = "ORTHO"
    sc.camera.data.ortho_scale = 2.36
    sc.world = bpy.data.worlds.new("Studio")
    sc.world.color = (0.38, 0.42, 0.5)
    for loc, energy, size in [((2, -3, 4), 280, 3), ((-2, 2, 3), 340, 2), ((3, 3, 2), 110, 3)]:
        bpy.ops.object.light_add(type="AREA", location=loc)
        lamp = bpy.context.object
        lamp.data.energy, lamp.data.size = energy, size
        lamp.rotation_euler = (-lamp.location).to_track_quat("-Z", "Y").to_euler()
    arm.show_in_front = False
    return sc


def eyes(sc, obj, trace):
    replay = Replay(json.loads(trace.read_text()))
    keys = obj.data.shape_keys
    previous = None
    for b in range(sc.frame_start, sc.frame_end + 1):
        f = importer.trace_frame(b, sc.render.fps, replay.T["fps"])
        face = replay.face("shepard", f)
        x, z = face.get("look", (0, 0))
        sign = (
            1
            if face.get("facing", replay.T["cast"]["shepard"]["animal"]["facing"]) == "right"
            else -1
        )
        values = (face.get("blink", 0), sign * x, z)
        if values != previous:
            for name, value in zip(("blink", "look_x", "look_z"), values):
                key = keys.key_blocks[name]
                key.value = value
                key.keyframe_insert("value", frame=b)
            previous = values
    # Blender 4.5 can share the visibility action with the shape keys.
    # The action's first slot may only contain hide_render/hide_viewport.
    for curve in _id_fcurves(keys):
        for pt in curve.keyframe_points:
            pt.interpolation = "CONSTANT"


VIEWS = {
    "profile": (0, -6, 0.48),
    "portrait": (4, -5, 1.55),
    "front": (6, 0, 0.7),
    "rear": (-6, 0, 0.7),
    "reverse": (0, 6, 0.48),
    "wag": (-4, -5, 1.7),
    "sit": (2, -6, 1.2),
    "lift": (1, -6, 0.65),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--nose", choices=NOSES, default="A")
    parser.add_argument("--film", nargs=2, type=Path, metavar=("BLEND", "TRACE"))
    parser.add_argument("--views", nargs="+", default=["portrait"])
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument("--save", type=Path)
    a = parser.parse_args()
    if a.film and a.save and a.save.resolve() == a.film[0].resolve():
        parser.error("Save the dressed scene separately from the proxy input")
    if a.film and not all(v.isdecimal() for v in a.views):
        parser.error("Supply Blender frame numbers with --views for a film")
    if not a.film and set(a.views) - set(VIEWS) - {"return"}:
        parser.error("Unknown studio view")
    a.out.mkdir(parents=True, exist_ok=True)
    if a.film:
        bpy.ops.wm.open_mainfile(filepath=str(a.film[0].resolve()))
        sc = bpy.context.scene
    else:
        sc = studio()
    then = time.monotonic()
    obj = dress(sc.objects["shepard.quad"], a.nose)
    if a.film:
        eyes(sc, obj, a.film[1])
    print("Skin", len(obj.data.vertices), "vertices", time.monotonic() - then, "s", flush=True)
    sc.render.image_settings.file_format = "PNG"
    sc.render.resolution_percentage = 100
    sc.render.resolution_x, sc.render.resolution_y = (960, 540) if a.film else (840, 640)
    if not a.film:
        sc.render.engine = "CYCLES"
        sc.cycles.samples = a.samples
        sc.cycles.use_denoising = True
    for i, view in enumerate(a.views):
        if a.film:
            if not sc.frame_start <= int(view) <= sc.frame_end:
                parser.error("Frame outside imported scene")
            sc.frame_set(int(view))
            label = a.film[0].stem + "-" + view
        else:
            sc.frame_set({"wag": 2, "return": 3, "sit": 4, "lift": 5}.get(view, 1))
            cam = sc.camera
            target = Vector((0.21, 0, 0.5))
            cam.location = target + Vector(VIEWS["wag" if view == "return" else view])
            cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
            label = view
        sc.render.filepath = str(a.out.resolve() / (label + "-" + a.nose + ".png"))
        if i == 0 and a.save:
            for area in bpy.context.screen.areas:
                if area.type == "VIEW_3D":
                    view = area.spaces.active
                    view.region_3d.view_perspective = "CAMERA"
                    view.overlay.show_overlays = False
                    view.shading.color_type = "MATERIAL"
            output = sc.render.filepath
            sc.render.filepath = "//renders/" + a.save.stem + "-"
            bpy.ops.wm.save_as_mainfile(filepath=str(a.save.resolve()), compress=True)
            sc.render.filepath = output
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
