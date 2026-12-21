"""Presentation adjustments for Pebble Trouble Scene 1, at 30 fps."""
import bpy
import numpy as np
from mathutils import Matrix

from . import armature, build_human, pose


def walk(scene):
    # Match the drawing order. Keep both the rigid face and shoes and
    # the two facing rigs on the same track, clear of the furniture.
    for obj in scene.objects:
        if obj.name.endswith(".face"):
            for constraint in obj.constraints:
                if constraint.type == "COPY_LOCATION" and constraint.target == scene.objects["eve.head"]:
                    constraint.use_y = True
    for name in ("eve", "eve_facing_left", "eve_facing_right"):
        obj = scene.objects[name]
        for pam, depth in ((118, 0), (123, -.55), (138, -.55), (144, 0),
                           (380, 0), (387, -.55), (403, -.55), (415, -1.25), (450, -1.25), (470, 0)):
            obj.location.y = depth
            obj.keyframe_insert("location", index=1, frame=1+2*pam)


def shift_depth(value, scale):
    return np.sign(value)*scale*spread(abs(value)/scale)


def spread(d):
    # Leave the upper-arm cap planar; ease into a deeper slope after
    # the shoulder. At full extension the wrist is inside the envelope.
    # Smooth the change in slope across the first third of the arm.
    transition = np.clip(d-.12, 0., .25)
    return .10*d + .92*(transition**2/.50 + np.maximum(d-.37, 0.))


def unfold(scene, replay):
    """Use the 10d lift for a shortening, folding right arm only."""
    actor = "eve"
    data = build_human.load_asset(actor)
    joints = armature.RIG["joints"]
    upper, lower = "rshoulder-relbow", "relbow-rwrist"
    table = pose.lift_table({"side": {"arm_near": "camera",
                                     "arm_far": "away",
                                      "leg_near": "off", "leg_far": "off"}})
    wrist = scene.objects["eve.rwrist"]
    elbow = scene.objects["eve.relbow"]
    shifts = {}
    for side in ("right", "left"):
        rig = scene.objects["eve_facing_"+side]
        bones = armature.bones(armature.variant_joints(data, side))
        curves = list(replay._id_fcurves(rig))
        # Skip the rest of the clip without evaluating a full scene per frame.
        scales = [fc for fc in curves if fc.array_index == 1 and
                  fc.data_path in [f'pose.bones["{k}"].scale' for k in (upper, lower)]]
        for f in range(1, scene.frame_end+1):
            if min(fc.evaluate(f) for fc in scales) >= .67:
                continue
            scene.frame_set(f)
            if rig.hide_render:
                continue
            P = pose.points({j: (scene.objects["eve."+j].location.x,
                                 scene.objects["eve."+j].location.z) for j in joints})
            a, b, c = (P[k] for k in ("rshoulder", "relbow", "rwrist"))
            u, v = b-a, c-b
            if u@v >= 0:
                continue
            s = rig.scale.x
            lifted, depths = pose.lift(P, bones, s, side, "side", table, (.84, .75))
            if not depths:
                continue
            # In the narrow profile use the true hinge, so the sleeve's
            # local-Z driver sees the spatial bend even at a projected fold.
            axis = np.cross(lifted["relbow"]-a, lifted["rwrist"]-lifted["relbow"])
            if axis[1] < 0:
                axis = -axis
            rolls = {upper: axis, lower: axis}
            poses = pose.bone_poses(bones, lifted, s, rolls)
            for k in (upper, lower):
                bone = rig.data.bones[k]
                local = bone.convert_local_to_pose(
                    Matrix(poses[k][0].tolist()), bone.matrix_local,
                    parent_matrix=Matrix(poses[bone.parent.name][0].tolist()),
                    parent_matrix_local=bone.parent.matrix_local, invert=True)
                loc, quat, scale = local.decompose()
                pb = rig.pose.bones[k]
                if quat.dot(pb.rotation_quaternion) < 0:
                    quat.negate()
                pb.location, pb.rotation_quaternion, pb.scale = loc, quat, scale
                for prop in ("location", "rotation_quaternion", "scale"):
                    pb.keyframe_insert(prop, frame=f)
            shifts[f] = (rig, lifted)
    for f in sorted({k+d for k in shifts for d in (-1, 0, 1)}):
        for obj, joint in ((wrist, "rwrist"), (elbow, "relbow")):
            obj.location.y = shift_depth(shifts[f][1][joint][1], shifts[f][0].scale.x) if f in shifts else 0.
            obj.keyframe_insert("location", index=1, frame=f)
    print("Lifted", sorted(shifts))
    return shifts


def fit_lift(scene, shifts, depth):
    """Return the two lifted shells to the same shoulder and palm sockets.

    Hinge roll rotates the profile's lateral separation into the picture.
    Undo that common translation, then round off the depth at the shoulder
    and cuff. Use the same monotone map on both shells to keep their order.
    """
    from .spatial_correctives import solve

    for f, (rig, _) in shifts.items():
        scene.frame_set(f)
        sign = -1 if rig["pam_facing"] == "right" else 1
        bones = [rig.pose.bones[k] for k in ("rshoulder-relbow", "relbow-rwrist")]
        axis = np.array(bones[0].z_axis.normalized())
        transforms = np.array([np.array(b.matrix @ b.bone.matrix_local.inverted())
                               for b in bones])
        transforms[:, :3, 3] = 0.  # Invert a displacement, not a point.
        for layer in ("rskin", "rsleeve"):
            obj = scene.objects[rig.name+"_"+layer]
            graph = bpy.context.evaluated_depsgraph_get()
            verts = np.array([tuple(v.co) for v in obj.evaluated_get(graph).data.vertices])
            goal = verts - sign*depth*axis
            d = sign*goal[:, 1]
            # The bends face the camera. Keep the sleeve behind the torso
            # on a left-facing profile by reflecting the lift in depth.
            goal[:, 1] = sign*(depth + spread(d))
            weights = np.zeros((len(verts), 2))
            for v in obj.data.vertices:
                for g in v.groups:
                    if g.group < 2:
                        weights[v.index, g.group] = g.weight
            delta, miss = solve(np.zeros_like(verts), weights, transforms,
                                goal-verts)
            if miss > .0001:
                raise ValueError(f"Unstable lift at {f}")
            basis = np.array([tuple(v.co) for v in obj.data.vertices])
            key = obj.shape_key_add(name=f"Shoulder {f}", from_mix=False)
            key.data.foreach_set("co", (basis+delta).astype(np.float32).ravel())
            for frame, value in ((f-1, 0.), (f+1, 0.), (f, 1.)):
                key.value = value
                key.keyframe_insert("value", frame=frame)
