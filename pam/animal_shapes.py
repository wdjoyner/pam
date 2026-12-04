"""
pam.animal_shapes — the drawn parts of four-legged animals, worked out
from their joints (Phase C5a of pam-characters-wardrobe-props_plan.tex).

One place for the geometry of an animal's body, neck, muzzle, ears,
eyes, mouth, horns, tail, mane and hooves, so that Manim
(``pam.quadruped.QuadrupedGraph``, and the parts of ``pam.cat.CatGraph``
that Blender rebuilds) and ``trace2blender.py`` draw the same animal
from the same joints.  Everything here is a plain function of numbers:
it needs neither Manim nor Blender, and ``trace2blender.py`` loads this
file by its path, so it imports nothing from ``pam``.

Builds
------
A *build* is a species or a breed on the 19-joint quadruped skeleton
(``library/builds/quadrupeds.json``).  Its ``proportions`` stretch any
quadruped pose about the floor (``build_pose``), so every dog pose, the
trot and the acting poses work on every build:

* ``length``  the spine and the hips, front to back, about the middle;
* ``height``  everything, up from the floor (longer legs, a higher back);
* ``neck``    the neck and the head, out from the front of the spine;
* ``tail``    the tail joint, out from the rear of the spine.

Faces
-----
The face is the interface every family shares (Section "Faces and
speech" of the plan): ``mouth_open`` (0 shut .. 1 wide), ``blink`` (0
open .. 1 shut), ``look`` (an eye offset, a pair in head radii) and,
for an animal with ears, ``ears``: the angle of the near and the far
ear in degrees from straight up toward the back (``None``: the build's
own resting angle).  ``EAR_STATES`` gives the named states.

A face may also carry ``follow`` (Phase C7, ``pam/follow.py``): the
follow-through of the loose parts, ``{"tail" | "ear_near" | "ear_far":
[dx, dy]}``, each the offset of the part's tip from where the joints
alone put it.  The part is aimed at that point and keeps its length
(``aim``).  The functions here only draw what they are given: the
spring that makes the offsets is stepped by the figure in Manim, and a
replay or the Blender build reads the offsets from the trace.

Coordinates are stage (world) units; *sign* is +1 for a figure facing
right and -1 for one facing left; *k* is the figure's drawing scale
(its size times its 2.5D depth scale) and *R* the radius of its head
as drawn.
"""
from __future__ import annotations

import json
import math
import os

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD_FILE = os.path.join(ROOT, "library", "builds", "quadrupeds.json")

FLOOR = -0.65           # the floor under a quadruped pose's origin

_cache = {}


# ── builds ───────────────────────────────────────────────────────────────

def builds(path=None):
    """Every quadruped build, by name (``library/builds/quadrupeds.json``)."""
    path = path or BUILD_FILE
    if path not in _cache:
        with open(path, encoding="utf-8") as fh:
            _cache[path] = json.load(fh).get("builds", {})
    return _cache[path]


def build(name):
    """The build called *name*, with its defaults filled in; None for a
    name that is not a quadruped build."""
    b = builds().get(str(name or "").lower())
    if b is None:
        return None
    out = json.loads(json.dumps(b))
    out["name"] = str(name).lower()
    out.setdefault("proportions", {})
    for k in ("length", "height", "neck", "tail"):
        out["proportions"].setdefault(k, 1.0)
    out.setdefault("head", {})
    out["head"].setdefault("radius", 0.22)
    out["head"].setdefault("muzzle", [1.0, 0.5])
    out["head"].setdefault("droop", 10)
    out.setdefault("body", {})
    for k, v in (("top", 0.10), ("belly", 0.20), ("round", 0.12)):
        out["body"].setdefault(k, v)
    out.setdefault("legs", {})
    out["legs"].setdefault("width", 7.0)
    out.setdefault("ears", {"style": "floppy", "length": 1.0, "width": 0.6})
    out.setdefault("tail", {"style": "joint"})
    out.setdefault("colors", {})
    out.setdefault("standing", "dog_standing")
    return out


def family_of(name):
    """``"cat"``, ``"quadruped"`` or None (not a quadruped build)."""
    b = builds().get(str(name or "").lower())
    return b.get("family") if b else None


# ── proportions ──────────────────────────────────────────────────────────

_SPINE = ("spine_front", "spine_mid", "spine_rear")
_HIPS = ("fl_hip", "fr_hip", "rl_hip", "rr_hip")


def build_pose(pose, B):
    """*pose* (a quadruped pose: joint -> [x, y(, z)]) stretched by the
    build's proportions about the floor.  A plain dict of numpy arrays
    of the same length as the pose's own."""
    P = B.get("proportions", {}) if B else {}
    L = float(P.get("length", 1.0))
    H = float(P.get("height", 1.0))
    N = float(P.get("neck", 1.0))
    T = float(P.get("tail", 1.0))
    if L == H == N == T == 1.0:
        return pose
    src = {j: np.asarray(v, dtype=float) for j, v in pose.items()}
    out = {}

    def up(p):
        q = np.array(p, dtype=float)
        q[0] = q[0] * L
        q[1] = FLOOR + (q[1] - FLOOR) * H
        return q

    for j in _SPINE + _HIPS:
        if j in src:
            out[j] = up(src[j])
    for side in ("fl", "fr", "rl", "rr"):
        hip = f"{side}_hip"
        for j in (f"{side}_knee", f"{side}_paw"):
            if j in src and hip in src:
                q = np.array(src[j], dtype=float)
                q[0] = out[hip][0] + (src[j][0] - src[hip][0])
                q[1] = FLOOR + (src[j][1] - FLOOR) * H
                out[j] = q
    if "neck" in src and "spine_front" in src:
        out["neck"] = out["spine_front"] + N * H ** 0.5 * (
            src["neck"] - src["spine_front"])
        if "head" in src:
            out["head"] = out["neck"] + N * (src["head"] - src["neck"])
    if "tail" in src and "spine_rear" in src:
        out["tail"] = out["spine_rear"] + T * (src["tail"] - src["spine_rear"])
    for j, v in src.items():
        out.setdefault(j, v.copy())
    return out


def withers_in_pose(B):
    """Height of the front of the spine above the floor, in pose units,
    in the build's standing pose (before its size): the dog's standing
    back is 0.75 above the floor, stretched by the build's height."""
    return 0.75 * float((B.get("proportions") or {}).get("height", 1.0))


def size_for_scale(B, scale):
    """The drawing size of a build at cast *scale* (1: life size next to
    a person at scale 1)."""
    return float(scale) * float(B.get("withers", 1.0)) / withers_in_pose(B)


# ── small geometry ───────────────────────────────────────────────────────

def _v(p):
    return np.array([float(p[0]), float(p[1])])


def _rot(v, a):
    c, s = math.cos(a), math.sin(a)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


def _hull(points):
    """Convex hull (monotone chain) of 2-D points, counterclockwise."""
    pts = sorted(set((round(float(p[0]), 6), round(float(p[1]), 6))
                     for p in points))
    if len(pts) <= 2:
        return [np.array(p) for p in pts]

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return [np.array(p) for p in lower[:-1] + upper[:-1]]


def rounded_hull(points, r):
    """Vertices of the convex hull of *points* pushed out by *r* (three
    per corner), for a smooth closed outline."""
    hull = _hull(points)
    n = len(hull)
    if n < 3:
        return [np.array(p) for p in hull]
    out = []
    for i in range(n):
        a, b, c = hull[i - 1], hull[i], hull[(i + 1) % n]
        e1 = (b - a) / (np.linalg.norm(b - a) or 1)
        e2 = (c - b) / (np.linalg.norm(c - b) or 1)
        n1, n2 = np.array([e1[1], -e1[0]]), np.array([e2[1], -e2[0]])
        for nrm in (n1, (n1 + n2) / (np.linalg.norm(n1 + n2) or 1), n2):
            out.append(b + r * nrm)
    return out


def ellipse(c, a, b, ang, n=18):
    """Points of an ellipse: center *c*, semi-axes *a* (along angle
    *ang*, radians) and *b*."""
    ca, sa = math.cos(ang), math.sin(ang)
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = a * math.cos(t), b * math.sin(t)
        out.append(np.array([c[0] + ca * x - sa * y, c[1] + sa * x + ca * y]))
    return out


def leaf(base, tip, w, n=7):
    """A leaf (an ear) from *base* to *tip*, widest (*w*) 40% of the
    way: the outline, closed at the base."""
    base, tip = _v(base), _v(tip)
    d = tip - base
    L = float(np.linalg.norm(d)) or 1e-6
    u = d / L
    p = np.array([-u[1], u[0]])
    side_a, side_b = [], []
    for i in range(1, n):
        t = i / n
        half = 0.5 * w * math.sin(math.pi * min(1.0, t / 0.8) ** 0.8)
        if t > 0.8:
            half = 0.5 * w * (1 - t) / 0.2 * 0.6
        q = base + d * t
        side_a.append(q + p * half)
        side_b.append(q - p * half)
    return [base + p * 0.18 * w] + side_a + [tip] + side_b[::-1] + \
        [base - p * 0.18 * w]


def aim(base, tip, d):
    """Follow-through (Phase C7, pam/follow.py): the tip of a loose part
    (a tail, an ear) pushed by offset *d* from its rest *tip*, its
    distance from *base* kept, so the part swings and does not stretch.
    *d* None or zero leaves the tip where it is."""
    if d is None or not (d[0] or d[1]):
        return tip
    base, tip = _v(base), _v(tip)
    L = float(np.linalg.norm(tip - base))
    to = tip + np.array([float(d[0]), float(d[1])]) - base
    n = float(np.linalg.norm(to))
    if L < 1e-9 or n < 1e-9:
        return tip
    return base + to * (L / n)


def _swing(q, d):
    """A tail drawn through the four points *q* (base first), swung by
    offset *d* of its tip: the tip is aimed (``aim``), and the two points
    between follow it part of the way, so the tail bends from its root."""
    if d is None or not (d[0] or d[1]):
        return
    tip = aim(q[0], q[3], d)
    move = tip - q[3]
    q[3] = tip
    q[2] = q[2] + 0.6 * move
    q[1] = q[1] + 0.22 * move


def follow_of(face):
    """The follow-through offsets in a face (``{channel: [dx, dy]}``;
    empty when there are none)."""
    return (face or {}).get("follow") or {}


def bezier(p0, p1, p2, p3, n=8):
    out = []
    for i in range(n + 1):
        t = i / n
        mt = 1 - t
        out.append(mt ** 3 * p0 + 3 * mt * mt * t * p1 + 3 * mt * t * t * p2
                   + t ** 3 * p3)
    return out


# ── the face ─────────────────────────────────────────────────────────────

FACE_DEFAULT = {"mouth_open": 0.0, "blink": 0.0, "look": [0.0, 0.0],
                "ears": [None, None]}

# Ear angles (degrees from straight up toward the back), by ear style:
# the resting angle of the near and the far ear, and the named states.
EAR_REST = {"long": (16.0, 26.0), "floppy": (165.0, 170.0),
            "small": (100.0, 108.0), "pointed": (8.0, 14.0)}
EAR_STATES = {
    "up":        {"long": 6.0, "floppy": 55.0, "small": 70.0, "pointed": 4.0},
    "down":      {"long": 125.0, "floppy": 172.0, "small": 135.0,
                  "pointed": 110.0},
    "back":      {"long": 100.0, "floppy": 135.0, "small": 120.0,
                  "pointed": 95.0},
    "flop_fwd":  {"long": -90.0, "floppy": -95.0, "small": -90.0,
                  "pointed": -90.0},
    "flop_back": {"long": 92.0, "floppy": 95.0, "small": 92.0,
                  "pointed": 92.0},
}


def ear_angle(style, state, which=0):
    """Degrees for ear state *state* (a name, ``"rest"`` or a number) of
    an ear of *style*; *which* 0 is the near ear, 1 the far one."""
    if state is None or state == "rest":
        return EAR_REST.get(style, EAR_REST["floppy"])[which]
    if isinstance(state, (int, float)) and not isinstance(state, bool):
        return float(state)
    row = EAR_STATES.get(str(state))
    if row is None:
        raise KeyError(state)
    return row.get(style, row["floppy"])


def face_of(face):
    """A full face dict from a partial one."""
    f = dict(FACE_DEFAULT)
    f.update({k: v for k, v in (face or {}).items() if v is not None
              or k == "ears"})
    if f.get("ears") is None:
        f["ears"] = [None, None]
    return f


# ── the head's frame ─────────────────────────────────────────────────────

def _head_turn(J, sign, rest):
    """How far the head is turned (radians, nose up > 0) from its
    resting carriage *rest* (the angle above level of neck to head, in
    the facing frame), from where the neck and the head are."""
    nk = _v(J["head"]) - _v(J["neck"])
    phi = math.atan2(nk[1], nk[0] * sign) if np.linalg.norm(nk) > 1e-6 \
        else rest
    return float(np.clip((phi - rest) * 0.7, -1.25, 1.25))


def _dirv(sign, a):
    """Unit vector at angle *a* (radians) above level, in the facing
    frame, in world coordinates."""
    return np.array([sign * math.cos(a), math.sin(a)])


def rest_carriage(B):
    """The resting angle of the build's neck-to-head line (radians)."""
    from_std = build_pose({"spine_front": [0.45, 0.10], "neck": [0.65, 0.18],
                           "head": [0.85, 0.35], "fl_hip": [0.4, -0.05]}, B)
    d = from_std["head"] - from_std["neck"]
    return math.atan2(d[1], d[0])


# ── a quadruped build's parts ────────────────────────────────────────────

def _c(B, key, default):
    return (B.get("colors") or {}).get(key) or default


def quad_parts(J, B, sign, k, R, face=None):
    """The drawn parts of build *B* with joints *J* (name -> (x, y)).

    Returns ``(parts, anchors)``.  *parts* is a list of dicts in drawing
    order: ``{"name", "kind": "ring" | "line" | "disc", "points",
    "color", "width"? (a line's, in stage units), "z"}``: a ring is a
    closed filled outline, a line an open stroke.  *anchors* names the
    points the Blender build hangs its pieces on (and the parity test
    compares): ``{name: (x, y)}`` plus ``"_sizes"`` (radii, widths)."""
    F = face_of(face)
    J = {j: _v(p) for j, p in J.items()}
    coat = _c(B, "coat", "#8a8f98")
    outline = _c(B, "outline", "#333333")
    parts, A, S = [], {}, {}
    body = B["body"]
    top, bot, rnd = (float(body["top"]) * k, float(body["belly"]) * k,
                     float(body["round"]) * k)
    sr, sm, sf = J["spine_rear"], J["spine_mid"], J["spine_front"]
    axis = sf - sr
    if np.linalg.norm(axis) < 1e-6:
        axis = np.array([sign, 0.0])
    axis = axis / np.linalg.norm(axis)
    n = np.array([-axis[1], axis[0]])
    if n[1] < 0:
        n = -n
    pts = [sr + n * top, sr - n * bot * 0.85, sm + n * top * 0.9,
           sm - n * bot * 1.05, sf + n * top, sf - n * bot * 0.9,
           J["fl_hip"], J["rl_hip"]]
    if J["rl_hip"][1] < sr[1] - 2.2 * bot:
        # sitting: the haunch
        pts.append((J["rl_hip"] + J["rl_knee"]) / 2)
    ring = rounded_hull(pts, rnd)
    if body.get("wool"):
        ring = [p + (p - (sm - n * (bot - top) / 2))
                / (np.linalg.norm(p - sm) or 1) * (0.025 * k * (i % 2))
                for i, p in enumerate(ring)]
    mid_off = n * (top - bot) / 2
    A["body_rear"], A["body_front"] = sr + mid_off - axis * rnd * 0.6, \
        sf + mid_off + axis * rnd * 0.6
    S["body"] = (top + bot) / 2 + rnd
    A["back"] = sm + n * (top + rnd)        # where a rider sits
    A["withers"] = sf + n * (top + rnd)
    # the head's frame
    rest = rest_carriage(B)
    rho = _head_turn(J, sign, rest)
    head = J["head"]
    fwd = _dirv(sign, rho)
    up_h = _dirv(sign, rho + math.pi / 2)    # the head's own "up"
    # neck
    nb_top = sf + n * top * 0.95
    nb_bot = sf - n * bot * 0.55 + axis * rnd * 0.3
    nt_top = head + R * (0.55 * up_h - 0.35 * fwd)
    nt_bot = head + R * (-0.55 * up_h - 0.10 * fwd)
    neck = rounded_hull([nb_top, nb_bot, nt_top, nt_bot], rnd * 0.55)
    A["neck_base"] = (nb_top + nb_bot) / 2
    A["neck_top"] = (nt_top + nt_bot) / 2
    S["neck"] = float(np.linalg.norm(nb_top - nb_bot)) / 2
    # legs, tail, body and neck, back to front
    tail = B["tail"]
    tstyle = tail.get("style", "joint")
    T = float(B["proportions"].get("tail", 1.0))
    tail_col = _c(B, "tail", coat)
    floor_y = min(J[p][1] for p in ("fl_paw", "fr_paw", "rl_paw", "rr_paw"))
    base = sr - axis * rnd * 0.4 + n * top * 0.4
    fd = follow_of(F).get("tail")
    if tstyle == "hang":
        L = float(tail.get("length", 0.6)) * k * T
        q = [base,
             base + np.array([-sign * 0.22 * L, -0.30 * L]),
             base + np.array([-sign * 0.30 * L, -0.70 * L]),
             base + np.array([-sign * 0.28 * L, -1.0 * L])]
        _swing(q, fd)
        for i in range(1, 4):
            q[i][1] = max(q[i][1], floor_y + 0.02 * k)
        tl = bezier(q[0], q[1], q[2], q[3], 8)
        tw = 0.035 * k
    else:
        tip = aim(base, J["tail"], fd)
        c1 = base + np.array([-sign * 0.20 * k, -0.10 * k])
        c2 = tip + np.array([sign * 0.04 * k, -0.18 * k])
        tl = bezier(base, c1, c2, tip, 8)
        tw = (0.05 if tstyle == "plume" else 0.03) * k \
            * float(tail.get("width", 1.0))
    parts.append({"name": "tail", "kind": "line", "points": tl,
                  "color": tail_col, "width": tw, "z": 2.0})
    for i, t in enumerate((0, 3, 6, 8)):
        A[f"tail_{i}"] = tl[t]
    S["tail"] = tw / 2
    if tail.get("tuft"):
        tc = tl[-1]
        tu = ellipse(tc, float(tail["tuft"]) * k, float(tail["tuft"]) * k
                     * 0.6, math.atan2(*(tl[-1] - tl[-2])[::-1]), 12)
        parts.append({"name": "tuft", "kind": "ring", "points": tu,
                      "color": _c(B, "mane", "#3a3a3a"), "z": 2.1})
        A["tuft"] = tc
        S["tuft"] = float(tail["tuft"]) * k
    if tail.get("pompom"):
        parts.append({"name": "tail_pompom", "kind": "ring",
                      "points": ellipse(tl[-1], float(tail["pompom"]) * k,
                                        float(tail["pompom"]) * k, 0, 14),
                      "color": coat, "z": 2.1})
        A["tail_pompom"] = tl[-1]
        S["tail_pompom"] = float(tail["pompom"]) * k
    parts.append({"name": "body", "kind": "ring", "points": ring,
                  "color": coat, "z": 3.0})
    parts.append({"name": "neck", "kind": "ring", "points": neck,
                  "color": coat, "z": 3.05})
    if B.get("mane"):
        # along the top of the neck, from the withers to the poll
        lift = rnd * 0.55
        d_ = nt_top - nb_top
        u_ = np.array([-d_[1], d_[0]]) / (np.linalg.norm(d_) or 1)
        if u_[1] < 0:
            u_ = -u_
        mp = [nb_top + u_ * lift * 0.6 + d_ * 0.04,
              nb_top + d_ * 0.38 + u_ * lift * 0.9,
              nb_top + d_ * 0.70 + u_ * lift * 0.9,
              nt_top + u_ * lift * 0.5]
        parts.append({"name": "mane", "kind": "line", "points": mp,
                      "color": _c(B, "mane", "#444444"),
                      "width": 0.22 * R, "z": 3.2})
        for i, p in enumerate((mp[0], mp[1], mp[3])):
            A[f"mane_{i}"] = p
        S["mane"] = 0.15 * R
    # hooves and pompoms on the paws
    for leg in ("fl", "fr", "rl", "rr"):
        paw, knee = J[f"{leg}_paw"], J[f"{leg}_knee"]
        far = leg in ("fr", "rr")
        if B.get("hooves"):
            d = paw - knee
            ang = math.atan2(d[1], d[0]) + math.pi / 2
            hc = paw + np.array([0.0, 0.012 * k])
            parts.append({"name": f"hoof_{leg}", "kind": "ring",
                          "points": [hc + _rot(np.array(v) * k, ang)
                                     for v in ((-0.05, -0.035),
                                               (0.05, -0.035),
                                               (0.045, 0.035),
                                               (-0.045, 0.035))],
                          "color": _c(B, "hoof", "#2a2a2a"),
                          "z": 1.2 if far else 4.2})
            A[f"hoof_{leg}"] = hc
            S["hoof"] = 0.05 * k
        pp = (B.get("legs") or {}).get("pompoms")
        if pp:
            c = knee + 0.72 * (paw - knee)
            parts.append({"name": f"pompom_{leg}", "kind": "ring",
                          "points": ellipse(c, pp * k, pp * k, 0, 12),
                          "color": coat, "z": 1.3 if far else 4.3})
            A[f"pompom_{leg}"] = c
            S["pompom"] = pp * k
    _head_parts(parts, A, S, B, head, fwd, up_h, rho, sign, R, F, coat)
    S["head"] = R
    A["head"] = head
    A["_sizes"] = S
    return parts, A



def _head_parts(parts, A, S, B, head, fwd, up_h, rho, sign, R, F, coat):
    """The parts of an animal's head (ears, topknot, horns, muzzle, nose,
    mouth, eyes) in the head's frame (*fwd*, *up_h*, turned *rho*):
    added to *parts*, *A* and *S*.  A quadruped's head and an upright
    animal's (on the biped rig) are drawn by it alike."""
    # ears (far ear behind the head, near ear over it)
    E = B["ears"]
    style = E.get("style", "floppy")
    ears = list(F.get("ears") or [None, None]) + [None, None]
    elen, ew = float(E.get("length", 1.0)) * R, float(E.get("width", 0.6)) * R
    bases = {"long": ((-0.10, 0.82), (-0.36, 0.78)),
             "floppy": ((-0.32, 0.62), (-0.52, 0.55)),
             "small": ((-0.48, 0.48), (-0.62, 0.42)),
             "pointed": ((0.0, 0.85), (-0.3, 0.8))}[style]
    ear_col = _c(B, "ear", coat)
    for which, (bx, by) in enumerate(bases):
        th = math.radians(ear_angle(style, ears[which], which))
        b0 = head + R * (bx * fwd + by * up_h)
        d = math.cos(th) * up_h - math.sin(th) * fwd
        nm = "near" if which == 0 else "far"
        tip = aim(b0, b0 + elen * d, follow_of(F).get(f"ear_{nm}"))
        parts.append({"name": f"ear_{nm}", "kind": "ring",
                      "points": leaf(b0, tip, ew),
                      "color": ear_col if which == 0 else
                      _shade(ear_col, 0.85),
                      "z": 5.4 if which == 0 else 4.8})
        if which == 0 and B["colors"].get("inner_ear") and style == "long":
            parts.append({"name": "ear_inner", "kind": "ring",
                          "points": leaf(b0 + (tip - b0) * 0.12,
                                         b0 + (tip - b0) * 0.85, ew * 0.45),
                          "color": B["colors"]["inner_ear"], "z": 5.45})
        A[f"ear_{nm}_base"], A[f"ear_{nm}_tip"] = b0, tip
    S["ear"] = ew / 2
    # the cranium is the head dot (drawn by the figure); a topknot
    tk = (B.get("head") or {}).get("topknot")
    if tk:
        c = head + R * (0.10 * fwd + 0.95 * up_h)
        parts.append({"name": "topknot", "kind": "ring",
                      "points": ellipse(c, tk * R, tk * R * 0.85, 0, 14),
                      "color": coat, "z": 5.1})
        A["topknot"] = c
        S["topknot"] = tk * R
    # horns
    horns = B.get("horns")
    hcol = _c(B, "horn", "#efe6d0")
    if horns == "bull":
        for which, (bx, s_) in enumerate(((-0.10, 1.0), (-0.42, -1.0))):
            b0 = head + R * (bx * fwd + 0.78 * up_h)
            pts_h = [b0, b0 + R * (0.45 * s_ * fwd + 0.22 * up_h),
                     b0 + R * (0.70 * s_ * fwd + 0.80 * up_h)]
            nm = "near" if which == 0 else "far"
            parts.append({"name": f"horn_{nm}", "kind": "line",
                          "points": bezier(pts_h[0], pts_h[1], pts_h[1],
                                           pts_h[2], 6),
                          "color": hcol if which == 0 else _shade(hcol, 0.85),
                          "width": 0.22 * R, "z": 5.5 if which == 0 else 4.7})
            for i, p in enumerate(pts_h):
                A[f"horn_{nm}_{i}"] = p
        S["horn"] = 0.11 * R
    elif horns == "ram":
        c = head + R * (-0.28 * fwd + 0.30 * up_h)
        sp = []
        for i in range(15):
            t = i / 14
            a = math.pi / 2 + t * 2.3 * math.pi
            r = R * (0.62 - 0.45 * t)
            sp.append(c + r * (math.cos(a) * -fwd + math.sin(a) * up_h))
        parts.append({"name": "horn_near", "kind": "line", "points": sp,
                      "color": hcol, "width": 0.20 * R, "z": 5.5})
        for i, t in enumerate((0, 5, 10, 14)):
            A[f"horn_near_{i}"] = sp[t]
        S["horn"] = 0.10 * R
    # muzzle, nose, mouth, eyes
    H = B["head"]
    ml, mh = float(H["muzzle"][0]), float(H["muzzle"][1])
    am = rho - math.radians(float(H.get("droop", 10)))
    dm = _dirv(sign, am)
    pm = np.array([-dm[1] * sign, dm[0] * sign])
    a_, b_ = 0.75 * ml * R, 0.5 * mh * R
    mc = head + dm * (0.75 * ml * R + 0.05 * R) - pm * 0.10 * R
    ang = math.atan2(dm[1], dm[0])
    parts.append({"name": "muzzle", "kind": "ring",
                  "points": ellipse(mc, a_, b_, ang, 20),
                  "color": _c(B, "muzzle", coat), "z": 5.2})
    A["muzzle_back"] = mc - dm * a_
    A["muzzle_tip"] = mc + dm * a_
    S["muzzle"] = b_
    nostril = bool(B.get("hooves"))
    if nostril:
        nc = mc + dm * a_ * 0.72 + pm * b_ * 0.30
        nose = ellipse(nc, 0.12 * R, 0.07 * R, ang + 0.5 * sign, 10)
        S["nose"] = 0.10 * R
    else:
        nc = mc + dm * a_ * 0.92 + pm * b_ * 0.35
        nose = ellipse(nc, 0.17 * R, 0.13 * R, ang, 12)
        S["nose"] = 0.15 * R
    parts.append({"name": "nose", "kind": "ring", "points": nose,
                  "color": _c(B, "nose", "#2a1f1f"), "z": 6.0})
    A["nose"] = nc
    mo = float(np.clip(F.get("mouth_open", 0.0), 0.0, 1.0))
    mcen = mc + dm * a_ * 0.45 - pm * b_ * (0.62 + 0.25 * mo)
    mw = R * (0.30 + 0.22 * mo) * (ml / 1.2) ** 0.5
    mhh = R * (0.035 + 0.30 * mo)
    parts.append({"name": "mouth", "kind": "ring",
                  "points": ellipse(mcen, mw, mhh, ang, 16),
                  "color": "#3A1A22", "z": 6.05})
    A["mouth"] = mcen
    S["mouth_w"], S["mouth_h"] = mw, mhh
    lx, ly = (list(F.get("look") or [0.0, 0.0]) + [0.0, 0.0])[:2]
    bl = float(np.clip(F.get("blink", 0.0), 0.0, 1.0))
    eh = R * 0.30 * max(0.08, 1.0 - bl)
    for which, (ex, ey) in enumerate(((0.36, 0.30), (0.70, 0.26))):
        c = head + R * (ex * fwd + ey * up_h) \
            + R * np.array([lx * 0.12, ly * 0.12])
        nm = "near" if which == 0 else "far"
        parts.append({"name": f"eye_{nm}", "kind": "ring",
                      "points": ellipse(c, R * 0.10, eh / 2, 0, 12),
                      "color": _c(B, "eye", "#1B2230"), "z": 6.1})
        A[f"eye_{nm}"] = c
    S["eye_w"], S["eye_h"] = R * 0.10, eh / 2
    S["head"] = R
    A["head"] = head


# ── an upright (anthropomorphic) animal on the biped rig ────────────────

def upright_parts(J, B, sign, k, R, face=None):
    """The parts of build *B* drawn on a person's skeleton (an
    anthropomorphic animal, Section "Natural and anthropomorphic
    animals" of the plan): the build's head (muzzle, ears, horns, eyes,
    mouth) on the person's head, level when the neck is upright, and
    its tail from the hips.  *k* is the person's scale.  Returns
    ``(parts, anchors)`` as ``quad_parts`` does."""
    F = face_of(face)
    J = {j: _v(p) for j, p in J.items()}
    coat = _c(B, "coat", "#8a8f98")
    parts, A, S = [], {}, {}
    head = J["head"]
    rho = _head_turn(J, sign, math.pi / 2)
    fwd = _dirv(sign, rho)
    up_h = _dirv(sign, rho + math.pi / 2)
    # the tail, from between the hips, behind
    tail = B["tail"]
    hips = (J["lhip"] + J["rhip"]) / 2
    floor_y = min(J["lankle"][1], J["rankle"][1])
    L = float(tail.get("length", 0.6)) * k * 2.2
    base = hips + np.array([-sign * 0.06 * k * 2.2, -0.04 * k * 2.2])
    if tail.get("style", "joint") == "hang":
        q = [base, base + np.array([-sign * 0.18 * L, -0.25 * L]),
             base + np.array([-sign * 0.28 * L, -0.62 * L]),
             base + np.array([-sign * 0.30 * L, -0.90 * L])]
        _swing(q, follow_of(F).get("tail"))
        for i in range(1, 4):
            q[i][1] = max(q[i][1], floor_y + 0.02)
        tw = 0.035 * k * 2.2
    else:
        q = [base, base + np.array([-sign * 0.35 * L, -0.12 * L]),
             base + np.array([-sign * 0.55 * L, 0.25 * L]),
             base + np.array([-sign * 0.48 * L, 0.55 * L])]
        tw = (0.05 if tail.get("style") == "plume" else 0.03) * k * 2.2 \
            * float(tail.get("width", 1.0))
        _swing(q, follow_of(F).get("tail"))
    tl = bezier(q[0], q[1], q[2], q[3], 8)
    parts.append({"name": "tail", "kind": "line", "points": tl,
                  "color": _c(B, "tail", coat), "width": tw, "z": -0.5})
    for i, t in enumerate((0, 3, 6, 8)):
        A[f"tail_{i}"] = tl[t]
    S["tail"] = tw / 2
    if tail.get("tuft"):
        tu = float(tail["tuft"]) * k * 2.2
        parts.append({"name": "tuft", "kind": "ring",
                      "points": ellipse(tl[-1], tu, tu * 0.6, 0.0, 12),
                      "color": _c(B, "mane", "#3a3a3a"), "z": -0.4})
        A["tuft"] = tl[-1]
        S["tuft"] = tu
    if tail.get("pompom"):
        pp = float(tail["pompom"]) * k * 2.2
        parts.append({"name": "tail_pompom", "kind": "ring",
                      "points": ellipse(tl[-1], pp, pp, 0, 14),
                      "color": coat, "z": -0.4})
        A["tail_pompom"] = tl[-1]
        S["tail_pompom"] = pp
    _head_parts(parts, A, S, B, head, fwd, up_h, rho, sign, R, F, coat)
    A["_sizes"] = S
    return parts, A

def _shade(hex_color, f):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(c * f)))
                                   for c in (r, g, b))


# ── a CatGraph's parts, as pam/cat.py draws them ─────────────────────────

def cat_anchors(J, sign, k, R, face=None):
    """The points of a CatGraph's drawn parts, worked out as
    ``CatGraph._sync_decor`` works them out (the tests hold the two
    together): ears (base and tip), eyes, nose, mouth, muzzle, the
    tail's curve, the body; with ``"_sizes"``."""
    F = face_of(face)
    J = {j: _v(p) for j, p in J.items()}
    A, S = {}, {}
    head = J["head"]
    fwd = np.array([sign, 0.0])
    up = np.array([0.0, 1.0])
    nk = head - J["neck"]
    tilt = math.atan2(nk[0] * sign, nk[1]) if np.linalg.norm(nk) > 1e-6 \
        else 0.0
    tilt = float(np.clip(tilt, -0.9, 0.9))

    def rot(v):
        return _rot(v, -sign * tilt * 0.6)

    for i in range(2):
        side = -1 if i == 0 else 1
        base_c = head + rot(R * (0.82 * up + 0.46 * side * fwd))
        apex = base_c + rot(R * 0.78 * up + 0.08 * side * R * fwd)
        nm = "far" if i == 0 else "near"
        A[f"ear_{nm}_base"], A[f"ear_{nm}_tip"] = base_c, apex
    S["ear"] = R * 0.31
    lx, ly = (list(F.get("look") or [0.0, 0.0]) + [0.0, 0.0])[:2]
    bl = float(F.get("blink", 0.0))
    eh = R * 0.34 * max(0.08, 1.0 - bl)
    for i in range(2):
        off = R * ((0.02 + 0.40 * i + 0.12) * fwd + 0.10 * up) \
            + R * np.array([lx * 0.12, ly * 0.12])
        A["eye_near" if i == 0 else "eye_far"] = head + rot(off)
    S["eye_w"], S["eye_h"] = R * 0.11, eh / 2
    A["muzzle_tip"] = head + rot(R * (0.48 * fwd - 0.38 * up))
    S["muzzle"] = R * 0.31
    A["nose"] = head + rot(R * (0.66 * fwd - 0.20 * up))
    S["nose"] = R * 0.16
    mo = float(np.clip(F.get("mouth_open", 0.0), 0, 1))
    A["mouth"] = head + rot(R * (0.56 * fwd - (0.46 + 0.10 * mo) * up))
    S["mouth_w"], S["mouth_h"] = R * (0.22 + 0.14 * mo) / 2, \
        R * (0.05 + 0.34 * mo) / 2
    rear = J["spine_rear"]
    tip = aim(rear, J["tail"], follow_of(F).get("tail"))
    c1 = rear + np.array([-sign * 0.20 * k, -0.22 * k])
    c2 = tip + np.array([sign * 0.02 * k, -0.24 * k])
    tl = bezier(rear, c1, c2, tip, 6)
    for i, t in enumerate((0, 2, 4, 6)):
        A[f"tail_{i}"] = tl[t]
    S["tail"] = 0.0
    A["body_rear"], A["body_front"] = J["spine_rear"], J["spine_front"]
    A["haunch"] = (J["spine_rear"] + J["rl_knee"]) / 2
    S["body"] = 0.17 * k
    A["head"] = head
    S["head"] = R
    A["_sizes"] = S
    return A


def tail_width(k, leg_width):
    """A CatGraph tail's stroke (pixels) in stage units, as drawn."""
    return leg_width * k * 1.1 / 100.0
