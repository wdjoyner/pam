"""PAM 12c. One body that really turns, without bpy.

Milestone 10 has two flat versions of a person, one for each profile, and
no front view.  Here a person is one body as wide as PAM's front view,
standing on its own rest joints (rest_joints), and it turns about its
spine.  PAM's drawings fit that: its profile shoulders, 0.19 of the front
width apart, are what is seen of a body turned about 80 degrees, with the
arm on the camera's side drawn where the turned body has it.

Everything is read from the traced joints:

* yaw_track: how far the body is turned on every frame, 0 facing the
  camera, +90 facing right, -90 facing left;
* solid: the joints in space.  A shoulder or a hip gets the depth the
  turned body gives it, and a limb drawn short is brought toward the
  camera or away from it until it has its length (pose.lifted_stretch).
  Every joint keeps its traced x and z, so it is still drawn where PAM
  draws it.  One exception: in an about-face, from one profile to the
  other, PAM slides the shoulders through each other; a body cannot, so
  it goes round by the front, and its shoulders, hips and limbs are to
  the side of their traced places on the frames in between;
* frames_of: the axes of every bone, by the smallest rotation from the
  rest pose, so that nothing spins as a limb swings.

Coordinates as in pose.py: a traced (x, y) is the Blender point (x, 0, y),
and the camera looks along +y.  "Depth" is y; negative is nearer.
"""
import math

import numpy as np

if __package__:
    from . import armature, pose
else:                                       # run from this folder
    import armature
    import pose

SIDE = 0.19                  # shoulders drawn this far apart, over the
FULL = 0.80                  # front view's: a profile, and a full front
SETTLED = (0.10, 0.30)       # what counts as standing in profile
TURN_MAX = 0.5               # seconds: a longer change is a held pose
EASE = (1, 2, 3, 2, 1)       # frames over which a turn is eased
MIN_WIDTH = 1e-6
FOOT = 0.26                  # ankle to toes, unscaled
CHEST = 0.29                 # half the trunk's depth, unscaled
HAND = 0.12                  # and a hand's, with a little air


def rest_joints(build, wide=1.0):
    """The front view's rest pose, facing the camera, unscaled, in Blender
    XYZ: PAM's standing_front, *wide* times as broad (a person scaled more
    across than up), with the arms a little closer in, so that an arm is
    as long as the middle between PAM's front and profile drawings."""
    p = armature.runpy.run_path(str(armature.LIBRARY.parent / "pam/builds.py")
                                )["get_build"](build)["proportions"]
    out = {"head": [0, 0, p["head_y"]], "neck": [0, 0, p["neck_y"]],
           "torso": [0, 0, p["torso_y"]]}
    sh = p["shoulder_w"] * wide
    rows = {"shoulder": (sh, p["shoulder_y"]),
            "elbow": (sh + 0.62 * (p["elbow_w"] - p["shoulder_w"]),
                      p["elbow_y"]),
            "wrist": (sh + 0.62 * (p["wrist_w"] - p["shoulder_w"]),
                      p["wrist_y"]),
            "hip": (p["hip_w"] * wide, p["hip_y"]),
            "knee": (p["knee_w"] * wide, p["knee_y"]),
            "ankle": (p["ankle_w"] * wide, p["ankle_y"])}
    for part, (x, z) in rows.items():
        out["l" + part] = [-x, 0, z]        # PAM's l is on the left of the
        out["r" + part] = [x, 0, z]         # picture when he faces us
    return {k: [float(v) for v in xyz] for k, xyz in out.items()}


def side_axis(P):
    """The unit vector across the body in the picture: the spine, neck
    over torso, turned a quarter turn clockwise (+x when he stands)."""
    up = P["neck"] - P["torso"]
    n = math.hypot(up[0], up[2])
    if n < MIN_WIDTH:
        return np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0])
    up = up / n
    return np.array([up[2], 0.0, -up[0]]), up


def breadth(P, width):
    """The traced shoulders' distance across the body over the front
    view's *width*: 1 facing us, SIDE facing right, -SIDE facing left."""
    e, _ = side_axis(P)
    return float((P["rshoulder"] - P["lshoulder"]) @ e) / width


def _smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


def yaw_track(c, fps, start="right"):
    """(yaw in degrees, about) per frame, from the breadths *c* of every
    frame at *fps*.  about: 1 in the middle of an about-face, where the
    body is broader than PAM draws it, 0 elsewhere.

    A function of the whole trace, not of the frame before, so a frame
    reached out of order is the same."""
    c = np.asarray(c, float)
    n = len(c)
    kind = np.where(c >= FULL, 2, 0)                    # 2: facing us
    lo, hi = SETTLED
    kind[(c > lo) & (c < hi)] = 1                       # facing right
    kind[(c < -lo) & (c > -hi)] = -1                    # facing left
    # a profile passed through on the way (from the front to a left
    # profile the shoulders cross) is not a profile he stands in
    i = 0
    while i < n:
        j = i
        while j < n and kind[j] == kind[i]:
            j += 1
        if abs(kind[i]) == 1 and i > 0 and j < n \
                and np.ptp(c[i:j]) + (0 if j - i > 1 else 1) > 0.02 \
                and j - i < TURN_MAX * fps:
            kind[i:j] = 0
        i = j
    side = np.zeros(n, int)
    cur = 1 if start == "right" else -1
    seen = [k for k in range(n) if abs(kind[k]) == 1]
    if seen:
        cur = kind[seen[0]]
    for k in range(n):
        if abs(kind[k]) == 1:
            cur = kind[k]
        side[k] = cur
    yaw, about = np.zeros(n), np.zeros(n)

    def turned(v):
        return 90.0 - math.degrees(math.asin(
            min(1.0, max(0.0, (v - SIDE) / (FULL - SIDE)))))

    k = 0
    while k < n:
        if kind[k]:
            yaw[k] = 0.0 if kind[k] == 2 else 90.0 * kind[k]
            k += 1
            continue
        j = k
        while j < n and not kind[j]:
            j += 1
        a = kind[k - 1] if k else 0
        b = kind[j] if j < n else 0
        if a * b == -1 and j - k <= TURN_MAX * fps:     # an about-face
            for m in range(k, j):
                u = (m - k + 1) / (j - k + 1)
                yaw[m] = 90.0 * a * (1.0 - 2.0 * u)
                about[m] = math.cos(math.radians(yaw[m]))
        else:
            # a turn from or to the front looks to the profile it has at
            # one end; anything held in between, to the last one he had
            s = b if abs(b) == 1 else a if abs(a) == 1 else side[k]
            for m in range(k, j):
                yaw[m] = s * turned(c[m] if a == 2 or b == 2
                                    else abs(c[m]))
        k = j
    return eased(yaw), about


def eased(yaw):
    """PAM's turns leave one to three Blender frames between two views.
    The body starts a couple of frames sooner and settles a couple later;
    its joints stay where they are drawn, so only their depth eases."""
    pad = np.pad(yaw, len(EASE) // 2, mode="edge")
    return np.convolve(pad, np.array(EASE) / sum(EASE), "valid")


def switched(yaw, about):
    """The same turns made by swapping versions: each frame shows the
    nearest of front, right and left; an about-face goes straight from
    one profile to the other."""
    out = np.where(np.abs(yaw) < 45.0, 0.0, 90.0 * np.sign(yaw))
    for i in np.flatnonzero(about):
        out[i] = out[i - 1] if i else out[i]
    return out


def turn(yaw, up):
    """3x3: the rest body's axes (x across, y back, z up) turned by *yaw*
    degrees about its spine and leaned with it in the picture."""
    a = math.radians(yaw)
    e = np.array([up[2], 0.0, -up[0]])
    y = np.array([0.0, 1.0, 0.0])
    # facing the camera his right is at -x; turned +90 it is nearest us
    x = math.cos(a) * e + math.sin(a) * y
    back = -math.sin(a) * e + math.cos(a) * y
    return np.column_stack([x, back, up])


def solid(J, rest, bones, s, yaw, about=0.0, hands=None, chest=CHEST,
          legs=None):
    """The joints in space of one frame, and the body's axes: (P, R).

    J: traced joints {name: (x, y)}; rest: rest_joints; s: his scale;
    hands: {"l" or "r": (depth, weight)} of a hand that holds something
    at that depth; chest: half the depth of his trunk; legs: (knee, ankle,
    weight) of a rider: how far to either side of him they are."""
    P = pose.points(J)
    e, up = side_axis(P)
    R = turn(yaw, up)
    c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    moved = {"l": np.zeros(3), "r": np.zeros(3)}
    for part, chain in (("shoulder", ("shoulder", "elbow", "wrist")),
                        ("hip", ("hip", "knee", "ankle"))):
        half = rest["r" + part][0] * s
        mid = (P["l" + part] + P["r" + part]) / 2
        for k, sign in (("l", -1.0), ("r", 1.0)):
            j = k + part
            shift = np.zeros(3)
            if about > 0:                   # as broad as the turned body
                now = float((P[j] - mid) @ e)
                shift = about * (sign * half * c - now) * e
            y = sign * half * sn
            for name in chain:
                P[k + name] = P[k + name] + shift
                P[k + name][1] = y
            moved[k] = shift
    for kind, k, (a, b, d) in pose.limb_chains():
        # the camera's side of the body, or both sides when he faces us:
        # toward us; the far side: away
        near = -1.0 if (k == "l") == (yaw > 0) else 1.0
        toward = max(-1.0, min(1.0, 2.0 * near * abs(sn) - 1.2 * c))
        L1, L2 = (s * bones[u + "-" + v]["length"]
                  for u, v in ((a, b), (b, d)))
        lift = []
        for (u, v), L in (((a, b), L1), ((b, d), L2)):
            p = math.dist(P[u][[0, 2]], P[v][[0, 2]])
            L3 = pose.lifted_stretch(p / L) * L
            lift.append(math.sqrt(max(0.0, L3 * L3 - p * p)))
        y0 = P[a][1]
        ys = [y0 + toward * lift[0], y0 + toward * (lift[0] + lift[1])]
        want = (hands or {}).get(k) if kind == "arm" else None
        if kind == "arm" and not (want and want[1] >= 1):
            want = over_chest(P, d, ys[1], rest, s, e, up, c, want,
                              chest)
        if want and want[1] > 0:
            held = _held(P, (a, b, d), y0, want[0], L1, L2)
            ys = [(1 - want[1]) * v + want[1] * h
                  for v, h in zip(ys, held)]
        if kind == "leg" and legs is not None and legs[2] > 0:
            side = math.copysign(1.0, P[a][1]) if abs(sn) > .2 else 0.0
            ys = [(1 - legs[2]) * v + legs[2] * side * out
                  for v, out in zip(ys, legs[:2])]
        P[b][1], P[d][1] = ys
    P["pelvis"] = (P["lhip"] + P["rhip"]) / 2
    # PAM's "torso" is a corner of its drawing, not a joint: it slides up
    # and down the spine from view to view.  It keeps its bend across the
    # spine, at the place along it the rest pose has
    line = P["neck"] - P["pelvis"]
    n = float(np.linalg.norm(line))
    if n > MIN_WIDTH:
        line = line / n
        hip = rest["lhip"][2]
        at = (rest["torso"][2] - hip) / (rest["neck"][2] - hip)
        off = P["torso"] - P["pelvis"]
        P["torso"] = P["pelvis"] + at * n * line + off - (off @ line) * line
    return P, R


def over_chest(P, wrist, y, rest, s, e, up, facing, want, chest=CHEST):
    """(depth, weight) for a hand drawn over the trunk while he faces us:
    in front of it, never inside.  *facing*: cosine of the yaw."""
    q = P[wrist] - P["pelvis"]
    tall = float((P["neck"] - P["pelvis"]) @ up)
    half = (rest["rshoulder"][0] - 0.05) * s
    inside = _smooth((half - abs(float(q @ e))) / (0.25 * s)) \
        * _smooth(float(q @ up) / (0.2 * s) + 1.0) \
        * _smooth((tall - float(q @ up)) / (0.2 * s)) \
        * _smooth((facing - 0.3) / 0.4)
    front = -(chest + HAND) * s
    if inside <= 0 or y <= front:
        return want
    if want:
        inside, front = (max(inside, want[1]),
                         min(front, want[0]) if want[1] > 0 else front)
    return front, inside


def _held(P, chain, y0, yh, L1, L2):
    """(elbow, wrist) depths of an arm whose hand is at depth *yh*: the
    elbow where both bones are nearest their lengths."""
    a, b, d = chain
    p1 = math.dist(P[a][[0, 2]], P[b][[0, 2]])
    p2 = math.dist(P[b][[0, 2]], P[d][[0, 2]])
    reach = np.linspace(min(y0, yh) - 0.8 * L1, max(y0, yh) + 0.8 * L1, 161)
    best = min((_miss(y, y0, yh, p1, p2, L1, L2), y) for y in reach)
    return best[1], yh


def _miss(y, y0, yh, p1, p2, L1, L2):
    return (math.log(math.hypot(p1, y - y0) / L1) ** 2
            + math.log(math.hypot(p2, yh - y) / L2) ** 2
            + 1e-3 * (y - (y0 + yh) / 2) ** 2)


def swing(a, b):
    """The smallest rotation (3x3) that takes the unit vector a to b."""
    v, c = np.cross(a, b), float(a @ b)
    if c < -1.0 + 1e-9:                     # opposite: about any normal
        n = np.cross(a, [0.0, 1.0, 0.0])
        if np.linalg.norm(n) < 1e-6:
            n = np.cross(a, [1.0, 0.0, 0.0])
        n = n / np.linalg.norm(n)
        return 2.0 * np.outer(n, n) - np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1.0 + c)


def _unit(v):
    return v / np.linalg.norm(v)


def _bone_axes(y, z):
    """Axes of a bone along unit *y*, z as near *z* as it goes."""
    z = _unit(z - (z @ y) * y)
    return np.column_stack([np.cross(y, z), y, z])


# the direction each upper limb bone's roll is measured from, in the body's
# own axes: an arm from straight out to the side, which no pose turns away
# from by half a turn, a leg from straight down
OUT = {"l": np.array([-1.0, 0.0, 0.0]), "r": np.array([1.0, 0.0, 0.0])}
DOWN = np.array([0.0, 0.0, -1.0])
BACK = np.array([0.0, 1.0, 0.0])


def frames_of(P, bones, R, s=1.0):
    """{bone: (3x3 axes, head, stretch)} in his own unscaled space.  The
    trunk, neck and collarbones roll with the body (z to his back)."""
    out = {}
    for name, b in bones.items():
        d = P[b["tail"]] - P[b["head"]]
        length = float(np.linalg.norm(d))
        if length < pose.MIN_LENGTH:
            raise ValueError(f"zero-length target for {name}")
        y = d / length
        if name == "neck-head":         # a neck can bend a quarter turn:
            M = _bone_axes(R[:, 2], R @ BACK)    # his face goes with it
            M = swing(M[:, 1], y) @ M
        elif not b["limb"]:
            M = _bone_axes(y, R @ BACK)
        elif b["head"][1:] in ("shoulder", "hip"):
            ref = OUT[name[0]] if b["head"][1:] == "shoulder" else DOWN
            M = R @ _bone_axes(ref, BACK)
            M = swing(M[:, 1], y) @ M
        else:
            up = out[b["parent"]][0]
            M = swing(up[:, 1], y) @ up
        out[name] = (M, P[b["head"]] / s, length / s / b["length"])
    return out


def hands_of(poses, R):
    """{"l", "r": 3x3 axes of a hand}: y along the forearm.  Its roll is
    measured from an arm held straight out ahead, not from the forearm: PAM
    can fold an arm flat, where a forearm's own roll has no direction (it
    is round, so that does not show; on a hand it would).  Hanging down,
    the palms face the thighs; held out to the side, they face ahead."""
    ahead, up = R @ np.array([0.0, -1.0, 0.0]), R @ np.array([0.0, 0.0, 1.0])
    M = _bone_axes(ahead, up)
    return {k: swing(ahead, _unit(poses[f"{k}elbow-{k}wrist"][0][:, 1])) @ M
            for k in ("l", "r")}


def feet_of(P, R, floor=None, s=1.0):
    """{"l", "r": 3x3 axes of a foot}: y to the toes, z up.  A foot on the
    floor lies flat and points where he faces; off the floor it goes over
    to standing square on its shin."""
    out = {}
    ahead = R @ np.array([0.0, -1.0, 0.0])
    for k in ("l", "r"):
        shin = _unit(P[k + "knee"] - P[k + "ankle"])
        up = np.array([0.0, 0.0, 1.0])
        if floor is not None:
            w = _smooth((P[k + "ankle"][2] - floor) / (0.6 * s))
            if w > 0:
                up = _unit((1 - w) * up + w * shin)
        y = ahead - (ahead @ up) * up
        if np.linalg.norm(y) < 1e-3:
            y = -(R @ np.array([0.0, 0.0, 1.0]))
            y = y - (y @ up) * up
        y = _unit(y)
        out[k] = np.column_stack([np.cross(y, up), y, up])
    return out
