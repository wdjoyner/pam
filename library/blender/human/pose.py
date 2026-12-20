"""PAM 10b. Traced joints to the pose of a 10a human armature, without bpy.

Every function here is plain NumPy, so the mapping can be tested without
Blender.  library/blender/human/importer.py keys the result in Blender.

Coordinates: a traced joint (x, y) in Manim units is the Blender point
(x, 0, y), as trace2blender.py places the rigid figures.  The armature
object carries the figure's scale s (2.5 of pam-milestone-10.tex), so a
bone's head in armature space is the traced joint divided by s.
"""
import math

import numpy as np

if __package__:
    from . import armature
else:                                       # run from this folder
    import armature

WORLD_Y = np.array([0.0, 1.0, 0.0])
STRETCH_BAND = (0.85, 1.15)     # 2.5: lambda outside it is reported
FRONT_SPREAD = 0.5              # shoulders wider apart than this, times s:
                                # a front view (PAM's front shoulders are
                                # 1.2 to 2 apart, its profile ones 0.2 to 0.4)
FACING_DEADBAND = 0.02          # a shoulder order closer than this, times
                                # s, keeps the facing it had
MIN_LENGTH = 1e-6


def scale_of(row):
    """The uniform scale of the armature object from a "body_scales" row
    (sx, sy, depth_scale): the height scale times the depth scale."""
    sx, sy, ds = (float(v) for v in row)
    for k, v in (("sx", sx), ("sy", sy), ("depth_scale", ds)):
        if not math.isfinite(v) or v <= 0:
            raise ValueError(f"body scale {k}={v} is not a positive number")
    return sy * ds


def smooth(u, inflection=10.0):
    """Manim's smooth rate function, which PAM's scale step eases by (in
    a timed block too, where the trace keeps no rate table for it)."""
    err = 1.0 / (1.0 + math.exp(inflection / 2.0))
    v = 1.0 / (1.0 + math.exp(-inflection * (u - 0.5)))
    return min(1.0, max(0.0, (v - err) / (1.0 - 2.0 * err)))


def points(joints):
    """Traced joints {name: (x, y)} as Blender points, with the pelvis
    (the hip midpoint).  Raises on a missing or non-finite joint."""
    out = {}
    for name in armature.RIG["joints"]:
        if name not in joints:
            raise ValueError(f"missing joint {name}")
        x, y = (float(v) for v in joints[name][:2])
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError(f"non-finite joint {name}")
        out[name] = np.array([x, 0.0, y])
    out["pelvis"] = (out["lhip"] + out["rhip"]) / 2.0
    return out


def facing(P, s, prev="right"):
    """(facing, view) of a figure from its joints P (see points): the
    order of the near and far shoulders along the body's forward axis.

    In a profile facing right PAM draws the right shoulder ahead of the
    left one; its _left form negates x and keeps the names, so the order
    reverses.  That is exactly what tells the two 10a variants apart.
    The forward axis is the spine (pelvis to neck) turned a quarter turn
    clockwise, so a figure lying down is read the same way.  A front
    view (shoulders spread wider than FRONT_SPREAD * s) keeps *prev*."""
    up = P["neck"] - P["pelvis"]
    n = np.hypot(up[0], up[2])
    if n < MIN_LENGTH:
        return prev, "side"
    up = up / n
    fwd = np.array([up[2], 0.0, -up[0]])
    d = P["rshoulder"] - P["lshoulder"]
    if math.hypot(d[0], d[2]) > FRONT_SPREAD * s:
        return prev, "front"
    order = float(d @ fwd)
    if abs(order) < FACING_DEADBAND * s:
        return prev, "side"
    return ("right" if order > 0 else "left"), "side"


def axes(direction):
    """(x, y, z) unit axes of a bone pointing along *direction*: y along
    the bone, z toward world +y (2.4 of the plan), x = y cross z."""
    y = direction / np.linalg.norm(direction)
    z = WORLD_Y - (WORLD_Y @ y) * y
    nz = np.linalg.norm(z)
    if nz < 1e-4:
        raise ValueError("bone points along the view axis")
    z = z / nz
    return np.cross(y, z), y, z


def bone_poses(bones, P, s):
    """{bone: (4x4 pose matrix in armature space, lambda)} for the
    deforming bones of a manifest, from joints P (see points) and the
    figure's scale s.  The matrix has the bone's head at the traced head
    divided by s, its y axis along the bone stretched by lambda (the
    traced length over s times the rest length) and its z axis toward
    world +y.  Raises on a zero-length target."""
    out = {}
    for name, b in bones.items():
        head = P[b["head"]] / s
        d = P[b["tail"]] / s - head
        length = float(np.linalg.norm(d))
        if not math.isfinite(length) or length < MIN_LENGTH:
            raise ValueError(f"zero-length target for {name}")
        x, y, z = axes(d)
        lam = length / float(b["length"])
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y * lam, z, head
        out[name] = (M, lam)
    return out


def outside_band(lam, band=STRETCH_BAND):
    return lam < band[0] or lam > band[1]


def foreshortening(bones, joints, s=1.0):
    """{bone: lambda} for the deforming bones of a manifest in a pose
    {joint: (x, y)}; the planar mapping's stretch of each bone."""
    return {k: v[1] for k, v in bone_poses(bones, points(joints), s).items()}
