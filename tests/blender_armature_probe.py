"""Read the 10b armatures of a built .blend (Milestone 10b), inside Blender.

    python tests/blender_armature_probe.py scene.blend out.json [frames]

or through Blender (blender --background --python ... -- args).  For
every armature trace2blender.py built from a 10a asset (its object has
"pam_figure"), writes on each Blender frame asked for (a comma list, in
the order given, so out-of-order frames test direct seeks; default:
every frame): whether it is shown, its object scale, and every deforming
bone's world head and tail and its z axis, and (Milestone 10d) the
rotation its channels hold as XYZ Euler angles ("rot": what a driver
reads as the bone's local rotation), its y scale ("sy") and, when the
scene has a camera, where that camera draws the bone's tail ("screen":
x and y as fractions of the frame, as the camera stands on that frame).  The hidden variant is read
too: its visibility keys are muted first, so the depsgraph evaluates
both variants on every frame; "shown" is what the keys said.
"""
import json
import sys

import bpy


def main(argv):
    a = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    blend, out = a[0], a[1]
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    frames = ([int(x) for x in a[2].split(",")] if len(a) > 2 and a[2]
              else list(range(sc.frame_start, sc.frame_end + 1)))
    rigs = [o for o in bpy.data.objects if o.get("pam_figure")]
    shown_fc = {}
    for o in rigs:
        ad = o.animation_data
        fcs = []
        for fc in _fcurves(o):
            if fc.data_path in ("hide_viewport", "hide_render"):
                fcs.append(fc)
        shown_fc[o.name] = [fc for fc in fcs if fc.data_path == "hide_render"]
        for fc in fcs:
            if fc.data_path == "hide_viewport":
                fc.mute = True
        o.hide_viewport = False
    rows = []
    for b in frames:
        sc.frame_set(b)
        dg = bpy.context.evaluated_depsgraph_get()
        row = {"frame": b, "rigs": {}}
        for o in rigs:
            ev = o.evaluated_get(dg)
            hidden = shown_fc[o.name][0].evaluate(b) if shown_fc[o.name] \
                else o.hide_render
            bones = {}
            mw = ev.matrix_world
            for pb in ev.pose.bones:
                if pb.name == "root":
                    continue
                z = (mw.to_3x3() @ pb.matrix.to_3x3()).col[2].normalized()
                screen = None
                if sc.camera is not None:
                    from bpy_extras.object_utils import world_to_camera_view
                    screen = list(world_to_camera_view(
                        sc, sc.camera, mw @ pb.tail))[:2]
                bones[pb.name] = {"head": list(mw @ pb.head),
                                  "tail": list(mw @ pb.tail),
                                  "z": list(z),
                                  "rot": list(pb.rotation_quaternion
                                              .to_euler("XYZ")),
                                  "sy": pb.scale.y,
                                  "screen": screen}
            row["rigs"][o.name] = {"figure": o["pam_figure"],
                                   "facing": o["pam_facing"],
                                   "shown": not bool(hidden > 0.5),
                                   "scale": list(ev.scale),
                                   "bones": bones}
        rows.append(row)
    with open(out, "w") as f:
        json.dump({"frames": rows}, f)


def _fcurves(o):
    ad = o.animation_data
    if ad is None or ad.action is None:
        return []
    act = ad.action
    if hasattr(act, "fcurves") and act.fcurves is not None:
        try:
            return list(act.fcurves)
        except Exception:
            pass
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for cb in strip.channelbags:
                out += list(cb.fcurves)
    return out


main(sys.argv)
