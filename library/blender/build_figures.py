"""Opt-in complete figures for Pebble Trouble Scene 1 (Blender 4.5 bpy)."""
import argparse
import json
import math
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import trace2blender as replay
from library.blender.adam import build_adam as seat
from library.blender.human import build_human, hair, materials, skinning, staging
from library.blender.eve import head_turn


ARM_DEPTH = .222


def config(actor):
    return json.loads((HERE / actor / (actor + ".json")).read_text())


def palette(actor):
    colors = dict(config("adam")["seat"]["colors"], **config("eve")["arm"]["colors"])
    colors.update(json.loads((HERE / actor / "wardrobe.json").read_text())["colors"])
    return colors


def lower_body(trace, out):
    options = replay.Options()
    options.armatures = "adam,eve"
    options.tilt = options.bob = 0
    options.hips = 1
    options.locomotion = "exact"
    options.footlock = options.bubbles = False
    replay.build(str(trace), str(out / "control.blend"), options)
    scene = bpy.context.scene
    # Scene 1 has one level floor. Keep the seat and hip placement intact.
    floor = scene.objects["Floor"].location.z
    for side in "lr":
        shoe = scene.objects[f"adam.{side}shoe"]
        stop = shoe.constraints.new("LIMIT_LOCATION")
        stop.use_min_z = True
        stop.min_z = floor + shoe.dimensions.z/2
    report = {}
    for actor in ("adam", "eve"):
        data = build_human.load_asset(actor)
        (out / f"{actor}.manifest.json").write_text(json.dumps(data, indent=2))
        # The same profile is fitted to each build's own rest skeleton.
        params = config("adam")["seat"]
        if actor == "adam":
            params["ankle_floor"] = floor + replay.LIMB_R*.6
        slots = materials.palette(palette(actor), "paint")
        for key, mat in slots.items():
            mat.name = actor + "." + key
            mat.use_fake_user = True
        for facing in ("left", "right"):
            rig = bpy.data.objects[f"{actor}_facing_{facing}"]
            layers = [seat.bind(rig, params, slots["MAT_SKIN"], "underbody", True),
                      seat.bind(rig, params, slots["MAT_TROUSERS"], "trousers")]
            report[rig.name] = seat.bake(scene, rig, layers, params)["layers"]
            print(rig.name, report[rig.name], flush=True)
    (out / "bake.json").write_text(json.dumps(report, indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "lower.blend"))


def bodice(rig, slots, wardrobe):
    """Open-hem elliptical loft. Blend through the waist into the upper spine."""
    profile = wardrobe["body"]
    n = 32
    front = 1 if rig["pam_facing"] == "right" else -1
    verts, faces = [], []
    for i, (z, width, depth) in enumerate(profile):
        for j in range(n):
            a = math.tau * j / n
            # Taper the lower back into the space above the waistband.
            # Give the thighs room under a flared hem without widening the waist.
            exponent = .48 if z < 0 else 1.
            x = width * math.copysign(abs(math.cos(a))**exponent, math.cos(a))
            y = depth * math.copysign(abs(math.sin(a))**exponent, math.sin(a))
            if wardrobe.get("short_back") and x*front < 0:
                x *= .64 + .36*seat.smooth((z-.34)/.65)
            # Raise only the shirt front over the rising thigh on the sit.
            rise = 0.
            if wardrobe.get("short_back"):
                rise = .054 * max(0., front*x/width)**2 * seat.smooth((.16-z)/.16)
            verts.append((x, y, z+rise))
            if i:
                p, q = i*n+j, i*n+(j+1) % n
                faces.append((p-n, q-n, q, p))
    faces.append(tuple(range(len(verts)-n, len(verts))))
    mesh = bpy.data.meshes.new(rig.name + "_bodice")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    rig.users_collection[0].objects.link(obj)
    obj.parent = rig
    mesh.materials.append(slots["MAT_TORSO"])
    groups = [obj.vertex_groups.new(name=k) for k in ("pelvis-torso", "torso-neck")]
    for i, (z, _, _) in enumerate(profile):
        w = seat.smooth((z-.35)/.7)
        for group, weight in zip(groups, (1-w, w)):
            if weight:
                group.add(list(range(i*n, (i+1)*n)), weight, "REPLACE")
    for poly in mesh.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    obj.modifiers.new("Spine", "ARMATURE").object = rig
    return obj


def dress(rig, slots, wardrobe):
    parts = [bodice(rig, slots, wardrobe)]
    arm = config("eve")["arm"]
    arm.update(wardrobe.get("arm", {}))
    arm.update(depth_ratio=.135, sides=16)
    for side in "lr":
        chain = [side+j for j in ("shoulder", "elbow", "wrist")]
        near = (side == "r") == (rig["pam_facing"] == "right")
        offset = -ARM_DEPTH if near else ARM_DEPTH
        sleeve = slots["MAT_SLEEVE_NEAR" if near else "MAT_SLEEVE_FAR"]
        for layer, mat, cuff in (("skin", slots["MAT_SKIN"], None),
                                 ("sleeve", sleeve, slots["MAT_CUFF"])):
            parts.append(skinning.loft(rig, chain, arm[layer], arm, side+layer,
                                       mat, cuff, offset))
    vis = next(f for f in replay._id_fcurves(rig) if f.data_path == "hide_render")
    fps = bpy.context.scene.render.fps
    replay.key_visibility(parts, [((k.co.x-1)/fps, k.co.y < .5)
                                  for k in vis.keyframe_points], fps)


def opening_profiles(scene):
    """The opaque skinned bodies enter before the trace finishes fading in."""
    original = scene.frame_current
    try:
        for actor in ("adam", "eve"):
            rigs = [scene.objects[f"{actor}_facing_{side}"] for side in ("left", "right")]
            head = scene.objects[actor + ".head"]
            faces = [o for o in scene.objects if o.name.endswith(".face.shape")
                     and o.parent and any(c.type == "COPY_LOCATION" and c.target == head
                                          for c in o.parent.constraints)]
            first = None
            for frame in range(1, min(scene.frame_end, 25) + 1):
                scene.frame_set(frame)
                if all(rig.hide_render for rig in rigs):
                    first = None
                    continue
                if first is None:
                    first = frame
                visible = [o for o in faces if not o.hide_render]
                if visible:
                    profile, = visible
                    if first < frame:
                        head_turn.visible(profile, first, True)
                    break
    finally:
        scene.frame_set(original)


def finish(out, trace):
    bpy.ops.wm.open_mainfile(filepath=str(out / "lower.blend"))
    recorded = replay.load_trace(str(trace))
    hair.fit(recorded, replay)
    for actor in ("adam", "eve"):
        retire_rigid_body(actor)
        accessories(actor)
        walking_shoes(actor, recorded)
        wardrobe = json.loads((HERE / actor / "wardrobe.json").read_text())
        slots = {m.name.split(".")[1]: m for m in bpy.data.materials
                 if m.name.startswith(actor + ".MAT_")}
        for facing in ("left", "right"):
            rig = bpy.data.objects[f"{actor}_facing_{facing}"]
            print("Dressing", rig.name, flush=True)
            dress(rig, slots, wardrobe)
    shifts = staging.unfold(bpy.context.scene, replay)
    staging.walk(bpy.context.scene)
    staging.fit_lift(bpy.context.scene, shifts, ARM_DEPTH)
    opening_profiles(bpy.context.scene)
    head_turn.bake(bpy.context.scene, recorded)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "paint.blend"))


def retire_rigid_body(actor):
    """Keep the importer's keyed face, wrist sockets and footwear."""
    joints = set(seat.armature.RIG["joints"])
    replace = {"chest"} | {j+".ball" for j in joints
                           if j not in {"head", "lwrist", "rwrist"}}
    props = tuple(f"prop.{actor}_{k}." for k in
                  ("shirt", "dress", "sleeves", "trousers", "shoes"))
    for obj in list(bpy.context.scene.objects):
        # PAM C2 garment hulls and bands are separate animated prop objects.
        if obj.type in {"MESH", "CURVE"} and obj.name.startswith(props):
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        prefix, _, part = obj.name.partition(".")
        if prefix != actor or obj.type != "MESH":
            continue
        a, sep, b = part.partition("-")
        if part in replace or (sep and a in joints and b in joints):
            bpy.data.objects.remove(obj, do_unlink=True)


def walking_shoes(actor, recorded):
    """Separate the feet in depth like the two trouser legs during a walk.

    The timed player supplies planar ankle tracks with no toe heading.
    The default ellipsoids share a depth and would pass through one
    another at mid-swing. Keep the original silhouette and sole height.
    """
    scene = bpy.context.scene
    for event in recorded.get("events", []):
        if (event.get("action") != "walk_to" or event.get("who") != actor
                or event.get("params", {}).get("gait") != "natural"):
            continue
        ratio = scene.render.fps / recorded["fps"]
        first = 1 + round(event["frame"]*ratio)
        last = 1 + round((event["frame"]+event["frames"])*ratio)
        scene.frame_set(first)
        right = scene.objects[actor+"_facing_right"]
        depth = config("adam")["seat"]["leg_depth"] * right.scale.z
        for side in "lr":
            shoe = scene.objects[actor+"."+side+"shoe"]
            near = (side == "r") != right.hide_render
            for path, value in (("location", -depth if near else depth),
                                ("scale", .94*depth)):
                vec = getattr(shoe, path)
                initial = vec.y
                for f, y in ((first-1, initial), (first, value),
                             (last, value), (last+1, initial)):
                    vec.y = y
                    shoe.keyframe_insert(path, index=1, frame=f)


def accessories(actor):
    objects = bpy.data.objects
    right = objects[actor+"_facing_right"]
    # Rigid hands stay on the original wrist empties. Offset the palm
    # along the view axis with the same depth and facing as the sleeve.
    for side in "lr":
        shoe = objects[actor+"."+side+"shoe"]
        shoe.material_slots[0].material = replay.material(
            bpy, actor+" footwear", materials.linear("e8e4d8" if actor == "adam" else "3b3b4a"))
        palm = objects[actor+"."+side+"wrist.ball"]
        palm.material_slots[0].material = bpy.data.materials[actor+".MAT_SKIN"]
        palm.scale.x *= 1.18
        palm.scale.y *= .48
        driver = palm.driver_add("location", 1).driver
        for name, path in (("hidden", "hide_render"), ("size", "scale[2]")):
            var = driver.variables.new()
            var.name, var.type = name, "SINGLE_PROP"
            var.targets[0].id = right
            var.targets[0].data_path = path
        sign = -1 if side == "r" else 1
        driver.expression = f"{sign*ARM_DEPTH}*size*(1-2*hidden)"
        track = palm.constraints.new("DAMPED_TRACK")
        track.target = objects[actor+"."+side+"elbow"]
        track.track_axis = "TRACK_NEGATIVE_X"
        # A rounded thumb in the local forearm frame, inheriting visibility.
        thumb = palm.copy()
        thumb.name = actor+"."+side+"thumb"
        palm.users_collection[0].objects.link(thumb)
        thumb.driver_remove("location", 1)
        thumb.constraints.clear()
        thumb.parent = palm
        thumb.location = (.04, -.46, .67)
        thumb.scale = (.65, .38, .44)
        if actor == "eve" and side == "r":
            # A straight index follows the forearm during an upward point.
            index = thumb.copy()
            index.name = actor+".index"
            palm.users_collection[0].objects.link(index)
            index.animation_data.action = thumb.animation_data.action.copy()
            index.location = (.78, 0, .4)
            index.scale = (.96, .56, .32)
            driver = index.driver_add("scale", 0).driver
            for name, obj in (("wrist", palm.parent), ("elbow", track.target)):
                var = driver.variables.new()
                var.name, var.type = name, "TRANSFORMS"
                var.targets[0].id = obj
                var.targets[0].transform_type = "LOC_Z"
            driver.expression = ".22+.8*min(1,max(0,(wrist-elbow)*4))"


def fabric():
    """Replace only cloth shaders on the very same evaluated geometry."""
    for actor in ("adam", "eve"):
        original = {m.name.split(".")[1]: m for m in bpy.data.materials
                    if m.name.startswith(actor+".MAT_") and m.pass_index != 10}
        colors = {k: palette(actor)[k] for k in original}
        for key, mat in materials.palette(colors, "fabric").items():
            old = original[key]
            old.user_remap(mat)
            old.use_fake_user = False
            old.name = actor+".paint."+key
            mat.name = actor+"."+key


def render(out, frames, samples):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = samples
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    for look in ("paint", "fabric"):
        if look == "fabric":
            fabric()
            bpy.ops.wm.save_as_mainfile(filepath=str(out / "fabric.blend"))
        for frame in frames:
            scene.frame_set(1 + 2*frame)
            scene.render.filepath = str(out / f"{look}-{frame:03}.png")
            bpy.ops.render.render(write_still=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trace", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--frames", type=int, nargs="+", default=[125], help="PAM frames")
    p.add_argument("--samples", type=int, default=16)
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    lower_body(args.trace.resolve(), out)
    finish(out, args.trace)
    render(out, args.frames, args.samples)


if __name__ == "__main__":
    main()
