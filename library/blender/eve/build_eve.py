"""Opt-in 10c arm study. Run in a clean background Blender process."""
import argparse
import json
import math
from pathlib import Path
import sys
import runpy

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
import trace2blender as replay
from library.blender.human import armature, build_human, importer, materials, skinning

ANGLES = (0, 45, 90, 120)


def study(scene, data):
    """Feed known projection targets through the real 10b solve and switch."""
    joints = armature.RIG["joints"]
    targets = []
    for side in ("right", "left"):
        sign = 1 if side == "right" else -1
        for degrees in ANGLES:
            j = armature.variant_joints(data, side)
            a = math.radians(degrees)
            dx, _, dz = j["rshoulder"]
            for v in j.values():
                v[0] -= dx
                v[2] += data["bones"]["rshoulder-relbow"]["length"] - dz
            j["relbow"] = [0, 0, 0]
            length = data["bones"]["relbow-rwrist"]["length"]
            j["rwrist"] = [sign*length*math.sin(a), 0, -length*math.cos(a)]
            targets.append([[j[k][0], j[k][2]] for k in joints])
    targets.extend([targets[0]]*4)
    # Standalone pose reference only. No film timing is inferred here.
    acting = runpy.run_path(str(HERE.parents[2]/"pam/acting_poses.py"))
    base = {k: np.array([x,z,0]) for k,(x,y,z) in data["rest_joints"].items()}
    point = acting["build"]("point_up30", base)
    mid = (point["rshoulder"] + point["rwrist"])/2
    targets.extend([[(.799*(point[k]-mid))[:2] for k in joints]]*2)
    trace = dict(body_scales={"eve": [[0,1,1,1],[6,.799,.799,1]]},
                 cast={"eve": {"joints": joints}},
                 visibility={"eve": [[0, True], [5/15, False], [6/15, True]]})
    scene.frame_end = len(targets)
    return importer.add_armatures(
        bpy, scene, trace, replay.Options(), [("eve", "eve")],
        lambda name, frames: targets, replay.key_visibility,
        replay._fcurve, replay.write_fcurve)


def attach(data, config, slots):
    chain = armature.RIG["chains"][armature.RIG["sockets"][config["socket"]]["joint"]]["joints"]
    pairs = {}
    for side, name in data["variants"].items():
        rig = bpy.data.objects[name]
        near = side == "right"
        y = config["depth_offset"] * (-1 if near else 1)
        skin = skinning.loft(rig, chain, config["skin"], config, "skin",
                             slots["MAT_SKIN"], offset=y)
        sleeve = skinning.loft(rig, chain, config["sleeve"], config, "sleeve",
                               slots["MAT_SLEEVE_NEAR" if near else "MAT_SLEEVE_FAR"],
                               slots["MAT_CUFF"], y)
        pairs[side] = skin, sleeve
        # Mirror the already resolved 10b visibility keys, including fades.
        curve = next(fc for fc in replay._id_fcurves(rig) if fc.data_path == "hide_render")
        seq = [((p.co.x-1)/30, p.co.y < .5) for p in curve.keyframe_points]
        replay.key_visibility(pairs[side], seq, 30)
    return pairs


def studio(scene, engine):
    scene.render.engine = engine
    scene.render.resolution_x = scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = False
    scene.cycles.seed = 10
    scene.world = bpy.data.worlds.new("Soft gray")
    scene.world.color = (.34, .38, .43)
    bpy.ops.object.camera_add(location=(0,-6,0), rotation=(math.pi/2,0,0))
    cam = scene.camera = bpy.context.object
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 2.36
    for pos, power, size in [((-3,-4,4), 510, 4), ((2,2,3), 370, 3)]:
        bpy.ops.object.light_add(type="AREA", location=pos)
        lamp = bpy.context.object
        lamp.rotation_euler = (-lamp.location).to_track_quat('-Z','Y').to_euler()
        lamp.data.energy, lamp.data.size = power, size
        lamp.parent = cam
        lamp.matrix_parent_inverse = cam.matrix_world.inverted()
    return cam


def focus(scene, pairs, frame):
    scene.frame_set(frame)
    objects = [o for pair in pairs.values() for o in pair if not o.hide_render]
    if len(objects) != 2:
        raise ValueError(f"Expected visible arm at frame {frame}")
    corners = [o.matrix_world @ Vector(v)
               for o in objects for v in o.bound_box]
    for axis in (0, 2):
        vals = [v[axis] for v in corners]
        scene.camera.location[axis] = (min(vals)+max(vals))/2


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--look", choices=["paint", "fabric"], default="paint")
    parser.add_argument("--trace", type=Path)
    parser.add_argument("--frames", type=int, nargs="+", metavar="PAM_FRAME",
                        help="Zero-based trace frames (default: first visible)")
    parser.add_argument("--actor", default="eve")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--eevee", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.frames and not args.trace:
        parser.error("--frames requires --trace")
    if not bpy.app.background:
        raise RuntimeError("Background mode required")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 30
    data = build_human.load_asset("eve")
    config = json.loads((HERE/"eve.json").read_text())["arm"]
    if args.trace:
        trace = replay.load_trace(str(args.trace))
        opt = replay.Options()
        replay.set_parity(opt)
        opt.armatures = args.actor+"=eve"
        data["variants"] = {side: f"{args.actor}_facing_{side}" for side in data["variants"]}
        scene.frame_end = max(1, round(trace["duration"]*30))
        stats = replay.build_armatures(bpy, scene, trace, replay.load_rates(trace), opt)
        from trace_replay import Replay
        reader = Replay(trace)
        if args.frames is None:
            first = next((f for f in range(reader.frames)
                          if reader.figure_opacity(args.actor, f) > .01), None)
            requested = [] if first is None else [first]
        else:
            requested = args.frames
        frames = []
        for f in requested:
            if not 0 <= f < reader.frames:
                parser.error(f"Trace frame {f} outside 0..{reader.frames-1}")
            if reader.figure_opacity(args.actor, f) <= .01:
                print(f"Skipping frame {f}: {args.actor} is hidden")
            else:
                frames.append(round(replay.frame_of(f/reader.fps, scene.render.fps)))
        if not frames:
            print("No visible frames selected. Saving the rig without stills.")
    else:
        stats = study(scene, data)
        frames = list(range(1, 9)) + [13]
    pairs = attach(data, config, materials.palette(config["colors"], args.look))
    studio(scene, "BLENDER_EEVEE_NEXT" if args.eevee else "CYCLES")
    out = args.output.resolve()/args.look
    out.mkdir(parents=True, exist_ok=True)
    build = dict(blender=bpy.app.version_string, engine=scene.render.engine,
                 look=args.look, arm=config, frames=frames,
                 source=args.trace.name if args.trace else "study")
    for name, obj in [("eve.manifest", data), ("import", stats), ("build", build)]:
        (out/(name+".json")).write_text(json.dumps(obj, indent=2, sort_keys=True)+"\n")
    if args.trace and frames:
        focus(scene, pairs, frames[0])
    else:
        scene.camera.location.z = .12
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"eve.blend"))
    if args.render:
        for f in frames:
            if args.trace:
                focus(scene, pairs, f)
            else:
                scene.frame_set(f)
            scene.render.filepath = str(out/f"arm-{f:04}.png")
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
