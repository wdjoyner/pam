"""Eve's approved right-to-left arrival in the Scene 1 full-figure build."""

from math import cos, pi, sin

import bpy
from mathutils import Matrix, Vector


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def progress(t):
    return 0.42 * (t - 0.72 * sin(2 * pi * t) / (2 * pi)) + 0.58 * (
        0.5 - 0.5 * cos(pi * t)
    )


def brow_targets(profile):
    """Match the projected outline of the incoming left profile.

    The profile strokes use six vertices per ring. Mirroring reverses their
    vertical order. Match top to top so the stroke keeps its thickness.
    """
    mesh = bpy.data.objects[profile.name].data
    ids = sorted(
        {i for p in mesh.polygons if p.material_index == 4 for i in p.vertices}
    )
    if not ids or len(ids) % 6:
        raise ValueError("Unexpected Eve eyebrow topology")
    result = {}
    for start in range(0, len(ids), 6):
        ring = ids[start : start + 6]
        for j, i in enumerate(ring):
            result[i] = mesh.vertices[ring[(1 - j) % 6]].co.copy()
    return result


def features(source, mesh, side, u, brow):
    """Wrap the profile drawing around the head, keeping the decals legible."""
    th = pi * u
    view = th if side == 1 else pi - th
    vis = 1 - ease((view - 1.82) / 0.77)
    center = (0.265 * cos(view) - 0.215 * sin(view)) * (1 + 0.26 * sin(2 * view))
    if view > pi / 2:
        center = -0.215 - 0.265 * (view - pi / 2)
    for p in source.polygons:
        mi = p.material_index
        for k in p.vertices:
            v = source.vertices[k].co
            x, z = v.x - 0.046, v.z + 0.057
            if mi == 5:
                # Keep one mouth. The speech pass uses its animated center.
                x += 0.323 * (cos(th) - 1)
                y = -0.58 if side == 1 else 0
            else:
                dx = x - 0.265
                x = side * (center + dx * vis)
                z = 0.09 + (z - 0.09) * (0.8 + 0.2 * vis)
                if mi == 4:
                    z += 0.012 * u - 0.028 * u * cos(dx * 27)
                    if side == -1:
                        # Keep the front view, then settle into the actual
                        # profile drawing before its visibility key takes over.
                        blend = ease(2 * u - 1)
                        # Only reshape the stroke relative to the moving eye.
                        x += blend * (brow[k].x + 0.046 + 0.265 - center - x)
                        z += blend * (brow[k].z + 0.057 - z)
                y = -0.57 - mi * 0.006 if vis > 0.005 else 0
            mesh.vertices[k].co = x, y, z
    mesh.update()


def pose(profile, anchor, frame, t, target, brow):
    """One held drawing. Share solid meshes, isolate both sets of decals."""
    u = progress(t)
    th = pi * u
    center = target + 0.010 * u - 0.043 * (1 - ease(t * 4))
    offset = Matrix.Translation(
        Vector(
            (
                center - anchor.matrix_world.translation.x,
                0,
                -0.057 - 0.022 * sin(th) ** 2,
            )
        )
    )
    parts = bpy.data.collections.new(f"eve.turn.{frame}")
    for ob in profile.objects:
        decal = ob.name == profile.name
        for side in [1, -1] if decal or ".ear" in ob.name else [1]:
            obj = ob.copy()
            parts.objects.link(obj)
            if decal:
                obj.data = ob.data.copy()
                features(ob.data, obj.data, side, u, brow)
                obj.matrix_world = offset
                continue
            transform = (
                Matrix.Rotation(-th, 4, "Z")
                @ Matrix.Diagonal((1, side, 1, 1))
                @ Matrix.Translation((-0.046, 0, 0.057))
                @ ob.matrix_world
            )
            if ob.name.endswith("nose"):
                transform.translation.y += 0.063 * cos(th) * (1 - cos(th))
                transform.translation.x += 0.063 * sin(th)
            obj.matrix_world = offset @ transform
    return parts


def visible(obj, frame, show):
    for path in ("hide_render", "hide_viewport"):
        setattr(obj, path, not show)
        obj.keyframe_insert(path, frame=frame)


def profile_at(scene, frame):
    scene.frame_set(frame)
    (obj,) = [
        o
        for o in scene.objects
        if o.name.endswith(".face.shape")
        and not o.hide_render
        and any(
            c.type == "COPY_LOCATION" and c.target == scene.objects["eve.head"]
            for c in o.parent.constraints
        )
    ]
    return obj


def bake(scene, trace):
    """Limit the shot-specific artwork to the named Scene 1 turn."""
    cue = next(
        (
            e
            for e in trace["events"]
            if e.get("beat") == "eve_arrives"
            and e.get("action") == "turn"
            and e.get("who") == "eve"
            and e["params"].get("pose") == "standing_side_left"
        ),
        None,
    )
    if cue is None:
        return
    walk = next(
        (
            e
            for e in trace["events"]
            if e.get("action") == "walk_to"
            and e.get("who") == "eve"
            and e.get("beat") == "eve_walks_round"
            and e["frame"] + e["frames"] == cue["frame"]
        ),
        None,
    )
    if walk is None:
        return
    fps = scene.render.fps
    first = 1 + round(fps * (cue["frame"] / trace["fps"] - 0.2))
    last = first + round(0.8 * fps)
    saved = scene.frame_current
    try:
        right = profile_at(scene, first)
        left = profile_at(scene, last)
        if right == left:
            raise ValueError("Eve's arrival requires both profile overlays")
        target = walk["params"]["x"]
        profile = right.instance_collection
        brow = brow_targets(left.instance_collection)
        # Keep the original visibility tracks outside this interval.
        anchors = [profile_at(scene, f) for f in range(first, last + 1)]
        switch = anchors.index(left)
        if anchors != [right] * switch + [left] * (len(anchors) - switch):
            raise ValueError("Unexpected profile change during Eve's arrival")
        for f, anchor in enumerate(anchors, first):
            scene.frame_set(f)
            obj = anchor.copy()
            obj.animation_data_clear()
            obj.name = f"eve.turn.{f}.face.shape"
            obj.instance_collection = pose(
                profile, anchor, f, (f - first) / (last - first), target, brow
            )
            scene.collection.objects.link(obj)
            visible(obj, f - 1, False)
            visible(obj, f, True)
            visible(obj, f + 1, False)
        visible(right, first, False)
        visible(left, first + switch, False)
        visible(left, last + 1, True)
    finally:
        scene.frame_set(saved)
