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
WORLD_Z = np.array([0.0, 0.0, 1.0])
STRETCH_BAND = (0.85, 1.15)     # 2.5: lambda outside it is reported
FRONT_SPREAD = 0.5              # shoulders wider apart than this, times s:
                                # a front view (PAM's front shoulders are
                                # 1.2 to 2 apart, its profile ones 0.2 to 0.4)
FACING_DEADBAND = 0.02          # a shoulder order closer than this, times
                                # s, keeps the facing it had
MIN_LENGTH = 1e-6

# ── out-of-plane reconstruction (2.9 of the plan; Milestone 10d) ──
LIFT_BAND = (0.85, 0.70)        # a limb bone drawn at lambda >= 0.85 of
                                # its length stays in the picture plane;
                                # at lambda <= 0.70 it is lifted to its
                                # full length; between, smoothly
CAMERA, AWAY = -1, 1            # depth directions (Blender y)
LIFT_TABLE = {                  # the default direction, by view and limb
    "front": {"arm": CAMERA, "leg": CAMERA},
    "side": {"arm_near": CAMERA, "leg_near": CAMERA,
             "arm_far": AWAY, "leg_far": AWAY},
}
LIFT_WORDS = {"camera": CAMERA, "away": AWAY, "off": 0}
HINGE_FROM, HINGE_FULL = math.radians(10.0), math.radians(35.0)
HINGE_BAND = 0.25               # |hinge . y| below which the hinge has
                                # no side to be on (see limb_rolls)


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


def axes(direction, toward=None, fallback=False, log=None):
    """(x, y, z) unit axes of a bone pointing along *direction*: y along
    the bone, z toward world +y (2.4 of the plan), x = y cross z.

    *toward*: another direction for z (a lifted limb's hinge axis; see
    limb_rolls), orthogonalized against the bone.  A bone pointing
    straight at the camera has no z toward +y: an error in the planar
    mapping, where it cannot happen; with *fallback* (a lifted bone) z
    is taken from world +z instead, and the bone's name is appended to
    *log* by the caller."""
    y = direction / np.linalg.norm(direction)
    for k, ref in enumerate((toward, WORLD_Y, WORLD_Z)):
        if ref is None:
            continue
        z = ref - (ref @ y) * y
        nz = np.linalg.norm(z)
        if nz >= 1e-4:
            if k == 2 and log is not None:
                log.append(True)
            z = z / nz
            return np.cross(y, z), y, z
        if k == 1 and not fallback:
            break
    raise ValueError("bone points along the view axis")


def bone_poses(bones, P, s, rolls=None, log=None):
    """{bone: (4x4 pose matrix in armature space, lambda)} for the
    deforming bones of a manifest, from joints P (see points) and the
    figure's scale s.  The matrix has the bone's head at the traced head
    divided by s, its y axis along the bone stretched by lambda (the
    traced length over s times the rest length) and its z axis toward
    world +y.  Raises on a zero-length target.

    With *rolls* ({bone: direction}, from limb_rolls) the joints may be
    lifted out of the picture plane (see lift): a bone named there
    takes its z axis toward that direction, and a bone pointing at the
    camera takes the roll fallback of 2.4 (its name goes to *log*)."""
    out = {}
    for name, b in bones.items():
        head = P[b["head"]] / s
        d = P[b["tail"]] / s - head
        length = float(np.linalg.norm(d))
        if not math.isfinite(length) or length < MIN_LENGTH:
            raise ValueError(f"zero-length target for {name}")
        if rolls is None:
            x, y, z = axes(d)
        else:
            fb = []
            x, y, z = axes(d, rolls.get(name), fallback=True, log=fb)
            if fb and log is not None:
                log.append(name)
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


# ── out-of-plane reconstruction (2.9 of the plan; Milestone 10d) ──────

def limb_chains():
    """[(kind, side, (a, b, c))] of the rig's limb chains: kind "arm" or
    "leg", side "l" or "r", and the chain's three joints."""
    out = []
    for chain in armature.RIG["chains"].values():
        a, b, c = chain["joints"]
        out.append(("arm" if a[1:] == "shoulder" else "leg", a[0], (a, b, c)))
    return out


def lift_table(override=None):
    """The depth-direction table (LIFT_TABLE) with a figure's own
    entries laid over it.  A value is "camera" (or -1: toward the
    camera), "away" (1), "off" (0: never lift this limb), or a pair of
    them for the limb's upper and lower bone."""
    table = {view: dict(rows) for view, rows in LIFT_TABLE.items()}
    for view, rows in (override or {}).items():
        if view not in table:
            raise ValueError(f"lift table: unknown view {view!r}")
        for limb, v in rows.items():
            if limb not in table[view]:
                raise ValueError(f"lift table: unknown limb {limb!r} "
                                 f"in view {view!r}")
            pair = list(v) if isinstance(v, (list, tuple)) else [v, v]
            pair = [LIFT_WORDS.get(x, x) if isinstance(x, str) else x
                    for x in pair]
            if len(pair) != 2 or any(x not in (-1, 0, 1) for x in pair):
                raise ValueError(
                    f"lift table: {view}.{limb} must be \"camera\", "
                    f"\"away\" or \"off\" (or -1, 1, 0), or a pair of "
                    f"them, not {v!r}")
            table[view][limb] = tuple(pair)
    return table


def lifted_stretch(lam, band=LIFT_BAND):
    """The stretch a limb bone keeps once it is lifted, from its planar
    stretch *lam* (drawn length over s times rest length).  Above the
    band it is lam (the bone stays in the plane); below the band it is
    1 (the bone gets its rest length back); inside, a smooth step
    between the two, so a bone leaves the plane without a jump.  With
    band (1, 1) every bone drawn short is lifted to its full length,
    the plain rule of 2.9."""
    start, full = band
    if lam >= start or lam >= 1.0:
        return lam
    if lam <= full or start <= full:
        return 1.0
    u = (start - lam) / (start - full)
    return lam + (1.0 - lam) * u * u * (3.0 - 2.0 * u)


def lift(P, bones, s, facing="right", view="side", table=None,
         band=LIFT_BAND):
    """Joints lifted out of the picture plane: (P3, depths).

    P: joints as Blender points on the plane y = 0 (see points); P3:
    the same joints with a depth (y) for the elbows, wrists, knees and
    ankles.  Every joint keeps its x and z, so it still projects onto
    its traced position under the reference camera.  A limb bone whose
    planar stretch is below the band (lifted_stretch) has its tail
    moved in depth by sqrt(L3^2 - p^2), p its drawn length and L3 the
    length it is given; the joints below it inherit that depth.  The
    spine, neck and collarbones never move, and a bone drawn longer
    than its rest length cannot be lifted.

    The direction comes from *table* (lift_table) by *view* ("front" or
    "side") and limb; in a side view the near limbs are the right ones
    of a figure facing right and the left ones of a figure facing
    left.  Nothing else enters: no earlier frame.  depths: {bone:
    signed depth given to its tail, relative to its head} for the
    bones lifted."""
    table = table or LIFT_TABLE
    P3 = {k: np.array(v, float) for k, v in P.items()}
    depths = {}
    near = "r" if facing == "right" else "l"
    for kind, side, (a, b, c) in limb_chains():
        key = kind if view == "front" else \
            f"{kind}_{'near' if side == near else 'far'}"
        v = table[view][key]
        signs = tuple(v) if isinstance(v, (list, tuple)) else (v, v)
        y = 0.0
        for (h, t), sign in zip(((a, b), (b, c)), signs):
            d = P[t] - P[h]
            p = math.hypot(d[0], d[2])
            L = s * float(bones[h + "-" + t]["length"])
            lam = p / L
            L3 = lifted_stretch(lam, band) * L
            if sign and L3 > p * (1 + 1e-12):
                dy = sign * math.sqrt(L3 * L3 - p * p)
                depths[h + "-" + t] = dy
                y += dy
            P3[t][1] = y
    return P3, depths


def _step(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


def limb_rolls(P3):
    """{bone: direction for its z axis} for the limb bones of joints P3.

    10c's correctives read a knee's or an elbow's bend as the lower
    bone's rotation about its own z axis.  That holds when both bones
    of the limb have their z axis along the limb's hinge, the normal of
    the plane the two bones span.  In the picture plane the hinge is
    world +y or -y, so taking the hinge on the +y side gives 2.4's roll
    exactly, with the bend signed as before.  A lifted limb keeps the
    rule: z along the hinge, on the +y side.

    Two places have no such direction, and there the roll goes over
    smoothly to 2.4's (toward +y, which bone_poses also uses for a bone
    that gets no direction here), so that it never jumps:

    * a nearly straight limb has no hinge: full hinge from HINGE_FULL
      of bend, none below HINGE_FROM;
    * a hinge lying in the x, z plane is on neither side of it, and the
      side it is given flips as it passes through (a lifted arm whose
      drawn bend changes sign): full hinge while |hinge . y| is
      HINGE_BAND or more, none at 0.

    Between those the lower bone's turn is not about z alone.  The
    direction is a function of the joints, so a direct seek gives what
    playback gives."""
    out = {}
    for _, _, (a, b, c) in limb_chains():
        b1, b2 = P3[b] - P3[a], P3[c] - P3[b]
        n1, n2 = np.linalg.norm(b1), np.linalg.norm(b2)
        if n1 < MIN_LENGTH or n2 < MIN_LENGTH:
            continue
        h = np.cross(b1, b2)
        nh = np.linalg.norm(h)
        bend = math.atan2(nh, float(b1 @ b2))
        if bend <= HINGE_FROM or nh < 1e-12:
            continue
        h = h / nh
        side = float(h @ WORLD_Y)
        if side < 0:
            h = -h
        w = _step((bend - HINGE_FROM) / (HINGE_FULL - HINGE_FROM)) * \
            _step(abs(side) / HINGE_BAND)
        if w <= 0.0:
            continue
        for (p, q), d in (((a, b), b1 / n1), ((b, c), b2 / n2)):
            plain = WORLD_Y - (WORLD_Y @ d) * d
            n = np.linalg.norm(plain)
            z = h if (w >= 1.0 or n < 1e-4) else w * h + (1 - w) * plain / n
            out[p + "-" + q] = z if np.linalg.norm(z) > 1e-3 else h
    return out


def box_distance(p, q, lo, hi):
    """Distance from the segment p to q to the axis-aligned box lo to hi
    (0 when they meet).  The distance to a convex set is convex along
    a segment, so a ternary search finds it."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)

    def dist(t):
        x = p + (q - p) * t
        return float(np.linalg.norm(x - np.clip(x, lo, hi)))
    a, b = 0.0, 1.0
    for _ in range(60):
        m1, m2 = a + (b - a) / 3, b - (b - a) / 3
        if dist(m1) < dist(m2):
            b = m2
        else:
            a = m1
    return min(dist(a), dist(b), dist(0.0), dist(1.0))


def torso_box(P, s, chest_depth, pad):
    """The rigid figure's chest slab as a box (lo, hi): across the
    shoulders and hips with *pad* (times s) each side, from the hips
    to the neck, chest_depth * s deep about y = 0."""
    xs = [P[k][0] for k in ("lshoulder", "rshoulder", "lhip", "rhip")]
    zs = [P[k][2] for k in ("lhip", "rhip", "neck")]
    d = chest_depth * s / 2
    return (np.array([min(xs) - pad * s, -d, min(zs)]),
            np.array([max(xs) + pad * s, d, max(zs)]))


def added_intersections(P, P3, depths, s, radius, boxes, torso=None):
    """[(bone, obstacle)] for the lifted bones (*depths*, from lift)
    that the lift pushes into an obstacle: the bone's capsule of
    *radius* (times s) meets the box in its lifted position P3, and
    its axis is nearer the box there than in its planar position P (a
    planar limb already brushes a chair standing just behind it).  boxes: [(name, lo, hi)]; *torso*:
    the figure's own chest box (torso_box), tested against the lower
    bone of each limb only, since the upper one starts inside it.  An
    intersection the planar figure already has is the rigid build's,
    not the lift's (Review C of the plan), and is not listed."""
    out = []
    lower = {b + "-" + c for _, _, (a, b, c) in limb_chains()}
    lifted = set(depths)
    for _, _, (a, b, c) in limb_chains():     # a bone below a lifted one
        if a + "-" + b in lifted:             # moved in depth too
            lifted.add(b + "-" + c)
    r = radius * s
    for name in sorted(lifted):
        h, t = name.split("-")
        todo = list(boxes)
        if torso is not None and name in lower:
            todo.append(("torso", torso[0], torso[1]))
        for what, lo, hi in todo:
            d3 = box_distance(P3[h], P3[t], lo, hi)
            if d3 < r and d3 < box_distance(P[h], P[t], lo, hi) - 1e-3:
                out.append((name, what))
    return out
