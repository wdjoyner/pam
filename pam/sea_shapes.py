"""
pam.sea_shapes — the poses and the drawn parts of sea creatures (Phase
C5b of pam-characters-wardrobe-props_plan.tex, "Sea creatures").

Three families, by body plan (``library/builds/sea.json``):

``swimmer``  a fish, a shark, a dolphin: a spine of eight joints from
             snout to tail, a dorsal fin and two pectoral fins
             (``pam.sea.SwimmerGraph``)
``clam``     two shells on one hinge (``pam.sea.ClamGraph``)
``octopus``  a mantle, a head and eight arms of six joints each
             (``pam.sea.OctopusGraph``)

As ``pam/animal_shapes.py`` does for the land animals, this file is the
one place for their geometry, so that Manim, ``trace_replay.py`` and
``trace2blender.py`` draw the same creature from the same joints.
Everything here is a plain function of numbers; it needs neither Manim
nor Blender, and it is loaded by its path where ``pam`` cannot be
imported.

Poses
-----
A sea creature's poses are not stored joint by joint: ``pose(B, name)``
works them out from a few numbers (``SWIMMER_POSES``, ``CLAM_POSES``,
``OCTOPUS_POSES``).  A swimmer's are its pitch (degrees, nose up), a
curl of the whole spine, a nod of the head and the angle of each
pectoral fin; an octopus's are the first angle and the curl of each arm.
Pose units: a swimmer is 1 long and its origin is the middle of its
body (it floats); a clam is 1 wide and an octopus's head is 0.3 in
radius, and their origin is on the floor under them.

The body's state
----------------
Besides the shared face (``mouth_open``, ``blink``, ``look``) a sea
creature's drawing depends on its *body state*, set by the ``body``
step and traced with the face on every frame it changes:

``wave``     a swimmer's swim wave, 0 (still) .. about 1.5: a wave that
             travels from head to tail along the spine, its amplitude
             growing toward the tail; the joints keep their pose, the
             drawn spine (``spine_0`` .. ``spine_7`` of the anchors)
             bends
``phase``    where the wave is in its cycle (radians; the figure moves
             it on with the frame clock at ``rate`` cycles a second)
``squeeze``  an octopus's mantle, 0 (round) .. 1 (squeezed, for a jet)

A clam's ``mouth_open`` is its shell: the upper shell turns on the
hinge, and its eyes peek out of the gap.

Coordinates are stage (world) units; *sign* is +1 for a figure facing
right and -1 for one facing left; *k* is the figure's drawing scale (its
size times its 2.5D depth scale) and *R* the radius of its head.
"""
from __future__ import annotations

import json
import math
import os

import numpy as np

try:
    from . import animal_shapes as _a
except ImportError:      # loaded by its path (trace2blender.py)
    import importlib.util as _ilu
    _p = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      "animal_shapes.py")
    _sp = _ilu.spec_from_file_location("pam_animal_shapes", _p)
    _a = _ilu.module_from_spec(_sp)
    _sp.loader.exec_module(_a)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD_FILE = os.path.join(ROOT, "library", "builds", "sea.json")

FAMILIES = ("swimmer", "clam", "octopus")
# the length, in pose units, that a build's "length" (stage units at
# cast scale 1) stands for
POSE_LENGTH = {"swimmer": 1.0, "clam": 1.0, "octopus": 2.0}

SPINE = ("snout", "head", "spine_1", "spine_2", "spine_3", "spine_4",
         "spine_5", "tail")
SWIMMER_JOINTS = SPINE + ("dorsal", "fin_l", "fin_r")
SWIMMER_EDGES = tuple(zip(SPINE[:-1], SPINE[1:])) + (
    ("spine_2", "dorsal"), ("spine_1", "fin_l"), ("spine_1", "fin_r"))

CLAM_JOINTS = ("head", "hinge", "lip_lower", "lip_upper")
CLAM_EDGES = (("head", "hinge"), ("hinge", "lip_lower"),
              ("hinge", "lip_upper"))

ARMS = 8
ARM_JOINTS = 6
OCTOPUS_JOINTS = ("head", "mantle") + tuple(
    f"a{i}_{j}" for i in range(1, ARMS + 1) for j in range(ARM_JOINTS))
OCTOPUS_EDGES = (("head", "mantle"),) + tuple(
    (f"a{i}_{j}", f"a{i}_{j + 1}")
    for i in range(1, ARMS + 1) for j in range(ARM_JOINTS - 1)) + tuple(
    ("head", f"a{i}_0") for i in range(1, ARMS + 1))

JOINTS = {"swimmer": SWIMMER_JOINTS, "clam": CLAM_JOINTS,
          "octopus": OCTOPUS_JOINTS}
EDGES = {"swimmer": SWIMMER_EDGES, "clam": CLAM_EDGES,
         "octopus": OCTOPUS_EDGES}

BODY_KEYS = ("wave", "rate", "phase", "squeeze", "facing")
BODY_DEFAULT = {"wave": 0.0, "phase": 0.0, "squeeze": 0.0}

_cache = {}


# ── builds ───────────────────────────────────────────────────────────────

def builds(path=None):
    """Every sea build, by name (``library/builds/sea.json``)."""
    path = path or BUILD_FILE
    if path not in _cache:
        with open(path, encoding="utf-8") as fh:
            _cache[path] = json.load(fh).get("builds", {})
    return _cache[path]


def build(name):
    """The sea build called *name* (a copy, with its name); None for a
    name that is not one."""
    b = builds().get(str(name or "").lower())
    if b is None:
        return None
    out = json.loads(json.dumps(b))
    out["name"] = str(name).lower()
    out.setdefault("colors", {})
    out.setdefault("head", {}).setdefault("radius", 0.15)
    return out


def family_of(name):
    """``"swimmer"``, ``"clam"``, ``"octopus"`` or None."""
    b = builds().get(str(name or "").lower())
    return b.get("family") if b else None


def default_build(figure_type):
    """The build a cast entry of *figure_type* gets when it names none."""
    return {"swimmer": "fish", "clam": "clam",
            "octopus": "octopus"}.get(figure_type)


def size_for_scale(B, scale):
    """The drawing size of build *B* at cast scale *scale* (as a
    person's: 1 is life size beside a person at scale 1)."""
    return float(scale) * float(B.get("length", 1.0)) \
        / POSE_LENGTH[B["family"]]


def _c(B, key, default):
    return (B.get("colors") or {}).get(key) or default


def _v(p):
    return np.array([float(p[0]), float(p[1])])


def _unit(v, fallback=(1.0, 0.0)):
    n = float(np.linalg.norm(v))
    if n < 1e-9:
        return np.array(fallback, dtype=float)
    return v / n


def _ccw(v):
    return np.array([-v[1], v[0]])


def _dir(deg):
    a = math.radians(deg)
    return np.array([math.cos(a), math.sin(a)])


def _interp(t, table):
    """Linear interpolation in a table of ``[t, value]`` rows."""
    if t <= table[0][0]:
        return float(table[0][1])
    for (t0, v0), (t1, v1) in zip(table[:-1], table[1:]):
        if t <= t1:
            u = (t - t0) / ((t1 - t0) or 1.0)
            return float(v0 + (v1 - v0) * u)
    return float(table[-1][1])


# ── poses ────────────────────────────────────────────────────────────────

FIN_ANGLES = {"tuck": 12.0, "rest": 52.0, "out": 95.0, "forward": 150.0,
              "up": 196.0}

SWIMMER_POSES = {
    "swim":              {},
    "swim_up":           {"pitch": 25},
    "swim_down":         {"pitch": -25},
    "glide":             {"fin": "out"},
    "dart":              {"fin": "tuck"},
    "turn_bend":         {"curl": 40},
    "surface":           {"pitch": 40, "curl": 15},
    "dive":              {"pitch": -50, "curl": -30},
    "leap":              {"pitch": 35, "curl": 50, "fin": "out"},
    "tail_stand":        {"pitch": 90, "fin": "out"},
    "upright":           {"pitch": 72, "curl": -24},
    "upright_nod":       {"pitch": 72, "curl": -24, "head": -22},
    "upright_look_down": {"pitch": 72, "curl": -24, "head": -50},
    "upright_fin_up":    {"pitch": 72, "curl": -24, "fin": "up"},
    "upright_fin_wave":  {"pitch": 72, "curl": -24, "fin": "forward"},
    "upright_fin_tuck":  {"pitch": 72, "curl": -24, "fin": "tuck"},
    "upright_bow":       {"pitch": 40, "curl": -34, "fin": "forward"},
    "upright_bark":      {"pitch": 80, "curl": -8, "head": 16,
                          "fin": "out"},
    "upright_growl":     {"pitch": 64, "curl": -30, "head": -12},
    "upright_breath":    {"pitch": 78, "curl": -14, "head": 10,
                          "fin": "out"},
}

CLAM_POSES = {
    "rest":      {},
    "tilt":      {"tilt": 14},
    "tilt_back": {"tilt": -12},
}

# an octopus's arms: (first angle, curl per joint) in degrees for each
# arm, by a rule of the arm's place under the head (-1 .. 1, back to
# front) and whether it is a near arm
OCTOPUS_POSES = {
    "rest":      {"arms": "splay"},
    "crawl_a":   {"arms": "crawl", "step": 1, "head": [0.03, 0.03]},
    "crawl_b":   {"arms": "crawl", "step": -1, "head": [0.0, -0.02]},
    "float":     {"arms": "hang"},
    "jet":       {"arms": "trail", "mantle": [-0.62, 0.1]},
    "jet_fwd":   {"arms": "trail", "mantle": [-0.62, 0.1], "mirror": True},
    "wave":      {"arms": "splay", "raise": {4: (38.0, 13.0)}},
    "reach":     {"arms": "splay", "raise": {4: (15.0, 4.0)}},
}

POSES = {"swimmer": SWIMMER_POSES, "clam": CLAM_POSES,
         "octopus": OCTOPUS_POSES}

# where each arm leaves the head (x in head radii): near arms 1..4 from
# back to front, far arms 5..8 between them
ARM_ROOTS = {1: -0.80, 2: -0.27, 3: 0.27, 4: 0.80,
             5: -0.55, 6: -0.02, 7: 0.50, 8: 1.02}


def pose_names(family):
    return tuple(POSES.get(family, ()))


def has_pose(B, name):
    return str(name).lower() in POSES.get(B["family"], {})


def pose(B, name="", facing="right"):
    """Pose *name* of build *B*: ``{joint: array([x, y, 0])}`` in pose
    units, facing *facing*.  Raises KeyError for a name the family does
    not have."""
    fam = B["family"]
    key = str(name or B.get("standing") or "").lower()
    spec = POSES[fam].get(key)
    if spec is None:
        raise KeyError(name)
    if fam == "swimmer":
        P = _swimmer_pose(B, spec)
    elif fam == "clam":
        P = _clam_pose(B, spec)
    else:
        P = _octopus_pose(B, spec)
    if str(facing).lower() == "left":
        P = {j: np.array([-p[0], p[1]]) for j, p in P.items()}
    return {j: np.array([float(p[0]), float(p[1]), 0.0])
            for j, p in P.items()}


def _fin_deg(v, default):
    if v is None:
        return default
    if isinstance(v, str):
        return FIN_ANGLES[v]
    return float(v)


def _swimmer_pose(B, spec):
    ts = [float(t) for t in B["spine"]]
    pitch = float(spec.get("pitch", 0.0))
    curl = float(spec.get("curl", 0.0))
    nod = float(spec.get("head", 0.0))

    def heading(t):
        # the way the body points at t (degrees), nose up positive; the
        # nod turns the head about the first spine joint
        a = pitch + curl * (0.5 - t)
        if t < ts[2]:
            a += nod * (ts[2] - t) / ts[2]
        return a

    # walk the spine from the snout toward the tail
    pts = [np.array([0.0, 0.0])]
    for t0, t1 in zip(ts[:-1], ts[1:]):
        pts.append(pts[-1] - (t1 - t0) * _dir(heading((t0 + t1) / 2)))
    # the origin: the middle of the body
    mid = _spine_point(ts, pts, 0.5)
    pts = [p - mid for p in pts]
    P = dict(zip(SPINE, pts))

    def frame(t):
        c = _spine_point(ts, pts, t)
        tau = _dir(heading(t))
        return c, tau, _ccw(tau)

    d = B.get("dorsal") or {}
    td = float(d.get("at", 0.4)) + float(d.get("sweep", 0.0))
    c, tau, n = frame(td)
    P["dorsal"] = c + n * (_interp(td, B["profile"])
                           + float(d.get("height", 0.15)))
    f = B.get("pectoral") or {}
    tf = float(f.get("at", 0.27))
    c, tau, n = frame(tf)
    root = c - n * 0.55 * _interp(tf, B["profile"])
    L = float(f.get("length", 0.2))
    a_near = _fin_deg(spec.get("fin"), FIN_ANGLES["rest"])
    a_far = _fin_deg(spec.get("fin_far"), FIN_ANGLES["rest"] + 12.0)
    for joint, ang in (("fin_l", a_near), ("fin_r", a_far)):
        r = math.radians(ang)
        P[joint] = root + L * (-tau * math.cos(r) - n * math.sin(r))
    return P


def _spine_point(ts, pts, t):
    if t <= ts[0]:
        return pts[0]
    for i in range(len(ts) - 1):
        if t <= ts[i + 1]:
            u = (t - ts[i]) / ((ts[i + 1] - ts[i]) or 1.0)
            return pts[i] + (pts[i + 1] - pts[i]) * u
    return pts[-1]


def _clam_pose(B, spec):
    sh = B.get("shell") or {}
    depth = float(sh.get("depth", 0.3))
    tilt = math.radians(float(spec.get("tilt", 0.0)))
    P = {"hinge": np.array([-0.47, depth]),
         "lip_lower": np.array([0.47, depth]),
         "lip_upper": np.array([0.47, depth + 0.02]),
         "head": np.array([0.0, depth + 0.08])}
    if tilt:
        # rocked about the bottom of the lower shell
        P = {j: _a._rot(p, tilt) for j, p in P.items()}
    return P


def _arm_angles(rule, x, near, spec, i):
    """(first angle, curl) in degrees of an arm whose root is at *x*
    (-1 back .. 1 front)."""
    o = 1.0 if x >= 0 else -1.0
    s = min(1.0, abs(x))
    if rule == "hang":
        return -90.0 + o * 14.0 * s, o * (3.0 + 4.0 * s)
    if rule == "trail":
        return (x * 9.0 + (0.0 if near else 2.5),
                -x * 2.5 + (1.5 if near else -1.5))
    a0 = -90.0 + o * (24.0 + 34.0 * s)
    curl = o * (11.0 + 9.0 * s)
    if rule == "crawl":
        step = float(spec.get("step", 1))
        # the arms ahead reach while the arms behind gather, and the
        # other way on the next step; near and far arms alternate
        ph = step * o * (1.0 if near else -1.0)
        a0 += o * 14.0 * ph
        curl -= o * 5.0 * ph
    return a0, curl


def _octopus_pose(B, spec):
    R = float(B["head"]["radius"])
    arms = B.get("arms") or {}
    seg = float(arms.get("length", 1.0)) / (ARM_JOINTS - 1)
    hd = spec.get("head") or [0.0, 0.0]
    head = np.array([float(hd[0]), float(hd[1])])
    m = spec.get("mantle") or [-0.16, float((B.get("mantle") or {})
                                           .get("height", 0.6))]
    P = {"head": head, "mantle": head + np.array([float(m[0]),
                                                 float(m[1])])}
    rule = spec.get("arms", "splay")
    raised = spec.get("raise") or {}
    for i in range(1, ARMS + 1):
        x = ARM_ROOTS[i]
        near = i <= 4
        if rule == "trail":
            root = head + np.array([R * 0.75, R * 0.28 * x])
        else:
            root = head + np.array([R * 0.72 * x, -R * 0.62])
        a0, curl = raised.get(i) or _arm_angles(rule, x, near, spec, i)
        p = root
        P[f"a{i}_0"] = root
        for j in range(1, ARM_JOINTS):
            p = p + seg * _dir(a0 + curl * (j - 1))
            P[f"a{i}_{j}"] = p
    if spec.get("mirror"):
        P = {j: np.array([-p[0], p[1]]) for j, p in P.items()}
    # the origin is on the floor under it: the lowest joint at y = 0
    low = min(float(p[1]) for j, p in P.items() if j != "mantle")
    cx = float(P["head"][0]) - float(hd[0])
    return {j: np.array([p[0] - cx, p[1] - low]) for j, p in P.items()}


# ── the face and the body state ──────────────────────────────────────────

def state_of(face):
    """A full face and body state from a partial one (a trace row)."""
    f = {"mouth_open": 0.0, "blink": 0.0, "look": [0.0, 0.0]}
    f.update(BODY_DEFAULT)
    for k_, v in (face or {}).items():
        if v is not None:
            f[k_] = v
    return f


def sea_parts(J, B, sign, k, R, face=None):
    """The drawn parts of sea build *B* with joints *J* (name -> (x, y)).

    Returns ``(parts, anchors)`` as ``animal_shapes.quad_parts`` does:
    *parts* in drawing order, each ``{"name", "kind": "ring" | "line",
    "points", "color", "width"? (a line's), "z", "corners"? (a ring with
    sharp corners), "opacity"?}``; *anchors* the points the Blender build
    hangs its pieces on, plus ``"_sizes"``."""
    fam = B["family"]
    J = {j: _v(p) for j, p in J.items()}
    F = state_of(face)
    if fam == "swimmer":
        return _swimmer_parts(J, B, sign, k, R, F)
    if fam == "clam":
        return _clam_parts(J, B, sign, k, R, F)
    return _octopus_parts(J, B, sign, k, R, F)


def _eye(parts, A, S, c, r, F, color, name="eye_near", z=6.1, white=None,
         unit=None):
    lx, ly = (list(F.get("look") or [0.0, 0.0]) + [0.0, 0.0])[:2]
    bl = float(np.clip(F.get("blink", 0.0), 0.0, 1.0))
    if white:
        parts.append({"name": name + "_white", "kind": "ring",
                      "points": _a.ellipse(c, r, r * max(0.1, 1.0 - bl),
                                           0, 14),
                      "color": white, "z": z - 0.02})
        pr = r * 0.52
        pc = c + r * 0.38 * np.array([float(lx), float(ly)])
    else:
        pr = r
        pc = c + r * 0.25 * np.array([float(lx), float(ly)])
    eh = pr * max(0.1, 1.0 - bl)
    parts.append({"name": name, "kind": "ring",
                  "points": _a.ellipse(pc, pr, eh, 0, 12),
                  "color": color, "z": z})
    A[name] = pc
    S["eye_w"], S["eye_h"] = pr, eh
    if white:
        A[name + "_white"] = c
        S["eye_white"] = r


# ── a swimmer ────────────────────────────────────────────────────────────

def wave_offsets(B, F, L, sign=1.0):
    """How far each spine joint is drawn from where its pose puts it,
    toward its back (stage units), for the body state *F*: the swim
    wave."""
    ts = [float(t) for t in B["spine"]]
    W = B.get("wave") or {}
    amp = float(F.get("wave", 0.0)) * float(W.get("amp", 0.05)) * L
    if abs(amp) < 1e-9:
        return [0.0] * len(ts)
    waves = float(W.get("waves", 1.0))
    ph = float(F.get("phase", 0.0))
    t0, t1 = ts[1], ts[-1]
    out = []
    for t in ts:
        g = max(0.0, (t - t0) / ((t1 - t0) or 1.0)) ** 1.4
        out.append(amp * g * math.sin(ph - 2 * math.pi * waves * t))
    return out


def _swimmer_parts(J, B, sign, k, R, F):
    parts, A, S = [], {}, {}
    ts = [float(t) for t in B["spine"]]
    coat = _c(B, "coat", "#8090a0")
    fin_col = _c(B, "fin", coat)
    P = [J[j] for j in SPINE]
    n_ = len(P)
    span = sum(float(np.linalg.norm(P[i] - P[i + 1]))
               for i in range(n_ - 1))
    L = span / ((ts[-1] - ts[0]) or 1.0)
    if L < 1e-6:
        L = k

    def frames(pts):
        taus, nrm = [], []
        for i in range(len(pts)):
            a = pts[max(i - 1, 0)]
            b = pts[min(i + 1, len(pts) - 1)]
            tau = _unit(a - b, (sign, 0.0))         # toward the head
            taus.append(tau)
            nrm.append(sign * _ccw(tau))            # toward the back
        return taus, nrm

    taus0, nrm0 = frames(P)
    off = wave_offsets(B, F, L, sign)
    D = [P[i] + nrm0[i] * off[i] for i in range(n_)]
    taus, nrm = frames(D)
    for i in range(n_):
        A[f"spine_{i}"] = D[i]
        S[f"w_{i}"] = L * _interp(ts[i], B["profile"])

    def at(t):
        """Center, heading and back normal of the drawn body at *t*."""
        if t <= ts[0]:
            return D[0], taus[0], nrm[0]
        for i in range(n_ - 1):
            if t <= ts[i + 1]:
                u = (t - ts[i]) / ((ts[i + 1] - ts[i]) or 1.0)
                tau = _unit(taus[i] * (1 - u) + taus[i + 1] * u, taus[i])
                return (D[i] + (D[i + 1] - D[i]) * u, tau,
                        sign * _ccw(tau))
        return D[-1], taus[-1], nrm[-1]

    def half(t):
        return L * _interp(t, B["profile"])

    # the body: the profile's stations and the joints, head to tail
    stations = sorted({round(float(t), 4) for t, _ in B["profile"]}
                      | {round(t, 4) for t in ts})
    stations = [t for t in stations if ts[0] <= t <= ts[-1]]
    top, bot = [], []
    for t in stations:
        c, tau, n = at(t)
        top.append(c + n * half(t))
        bot.append(c - n * half(t))
    c0, tau0, n0 = at(ts[0])
    nose = c0 + tau0 * half(ts[0]) * 0.9
    A["snout_tip"] = nose
    body = [nose] + top + bot[::-1]
    # the tail fin, behind the body
    tl = B.get("tail") or {}
    cT, tauT, nT = at(ts[-1])
    wT = half(ts[-1])
    tw = float(tl.get("width", 0.1)) * L
    up, lo = float(tl.get("upper", 0.2)) * L, float(tl.get("lower", 0.2)) * L
    style = tl.get("style", "fan")
    notch = {"forked": 0.42, "fan": 0.8, "fluke": 0.55}.get(style, 0.6)
    tip_up = cT - tauT * tw + nT * up
    tip_lo = cT - tauT * tw * (0.85 if style == "forked" else 1.0) - nT * lo
    tail = [cT + nT * wT, tip_up, cT - tauT * tw * notch, tip_lo,
            cT - nT * wT, cT + tauT * wT]
    parts.append({"name": "tail_fin", "kind": "ring", "points": tail,
                  "color": fin_col, "z": 2.0, "corners": True})
    A["tail_base"], A["tail_up"], A["tail_low"] = cT, tip_up, tip_lo
    # the far pectoral fin, behind the body
    pf = B.get("pectoral") or {}
    tp = float(pf.get("at", 0.27))
    cp, taup, np_ = at(tp)
    fw = float(pf.get("width", 0.1)) * L
    i_f = min(range(n_), key=lambda i: abs(ts[i] - tp))
    fin_shift = nrm0[i_f] * off[i_f]
    root = cp - np_ * 0.55 * half(tp)
    far_tip = J["fin_r"] + fin_shift
    parts.append({"name": "fin_far", "kind": "ring",
                  "points": _a.leaf(root, far_tip, fw, 6),
                  "color": _a._shade(fin_col, 0.8), "z": 1.0})
    A["fin_far_root"], A["fin_far_tip"] = root, far_tip
    # the dorsal fin
    d = B.get("dorsal") or {}
    td, tb = float(d.get("at", 0.4)), float(d.get("base", 0.15))
    ca, _, na = at(td - tb / 2)
    cb, _, nb = at(td + tb / 2)
    cm, _, nm = at(td)
    i_d = min(range(n_), key=lambda i: abs(ts[i] - td))
    d_tip = J["dorsal"] + nrm0[i_d] * off[i_d]
    dorsal = [ca + na * half(td - tb / 2) * 0.8, d_tip,
              cb + nb * half(td + tb / 2) * 0.8, cm]
    parts.append({"name": "dorsal", "kind": "ring", "points": dorsal,
                  "color": fin_col, "z": 2.6, "corners": True})
    A["dorsal_base"], A["dorsal_tip"] = cm + nm * half(td) * 0.8, d_tip
    parts.append({"name": "body", "kind": "ring", "points": body,
                  "color": coat, "z": 3.0})
    belly = float(B.get("belly") or 0.0)
    if belly > 0:
        ups, dns = [], []
        for t in stations:
            if t < 0.05 or t > 0.82:
                continue
            c, tau, n = at(t)
            h = half(t)
            ups.append(c - n * h * (1.0 - 2.0 * belly))
            dns.append(c - n * h * 0.96)
        parts.append({"name": "belly", "kind": "ring",
                      "points": ups + dns[::-1],
                      "color": _c(B, "belly", "#eeeeee"), "z": 3.1})
    # gill slits
    for g in range(int(B.get("gills") or 0)):
        t = 0.2 + 0.024 * g
        c, tau, n = at(t)
        h = half(t)
        parts.append({"name": f"gill_{g}", "kind": "line",
                      "points": [c + n * h * 0.25 - tau * h * 0.06,
                                 c - n * h * 0.35],
                      "color": _c(B, "gill", "#4d5f6d"),
                      "width": 0.008 * L, "z": 3.3})
    if B.get("blowhole"):
        c, tau, n = at(float(B["blowhole"]))
        bc = c + n * half(float(B["blowhole"])) * 0.92
        parts.append({"name": "blowhole", "kind": "ring",
                      "points": _a.ellipse(bc, 0.012 * L, 0.005 * L,
                                           math.atan2(tau[1], tau[0]), 8),
                      "color": _c(B, "outline", "#333333"), "z": 3.3})
        A["blowhole"] = bc
    # the near pectoral fin, over the body
    near_tip = J["fin_l"] + fin_shift
    parts.append({"name": "fin_near", "kind": "ring",
                  "points": _a.leaf(root, near_tip, fw, 6),
                  "color": fin_col, "z": 4.0})
    A["fin_near_root"], A["fin_near_tip"] = root, near_tip
    S["fin"] = fw * 0.25
    # the mouth, under the snout; a shark's teeth
    M = B.get("mouth") or {}
    tm = float(M.get("at", 0.06))
    cmth, taum, nmth = at(tm)
    mo = float(np.clip(F.get("mouth_open", 0.0), 0.0, 1.0))
    hm = half(tm)
    mw = float(M.get("width", 0.08)) * L * (0.5 + 0.12 * mo)
    mh = L * (0.006 + 0.05 * mo) * float(M.get("gape", 1.0))
    mc = cmth - nmth * (hm * 0.62 + mh * 0.75)
    ang = math.atan2(taum[1], taum[0])
    parts.append({"name": "mouth", "kind": "ring",
                  "points": _a.ellipse(mc, mw, mh, ang, 16),
                  "color": _c(B, "mouth", "#3A1A22"), "z": 6.05})
    A["mouth"] = mc
    S["mouth_w"], S["mouth_h"] = mw, mh
    if M.get("teeth"):
        show = M.get("teeth") == "always" or mo > 0.12
        th = L * (0.018 + 0.014 * mo) if show else 0.0
        nt = 6
        for row, sgn_ in (("upper", 1.0), ("lower", -1.0)):
            if row == "lower" and mo < 0.25:
                th_row = 0.0
            else:
                th_row = th
            edge = mc + nmth * sgn_ * mh * 0.9
            pts = []
            for i in range(nt + 1):
                x = (i / nt - 0.5) * 1.7 * mw
                pts.append(edge + taum * x)
                if i < nt:
                    pts.append(edge + taum * (x + 0.85 * mw / nt)
                               - nmth * sgn_ * th_row)
            parts.append({"name": f"teeth_{row}", "kind": "ring",
                          "points": pts, "color": _c(B, "teeth", "#ffffff"),
                          "z": 6.08, "corners": True})
            if row == "upper":
                # (Phase C6a) one tooth, for a bubble on the lens to
                # magnify: the middle of the third upper tooth
                xt = (2 / nt - 0.5) * 1.7 * mw + 0.85 * mw / nt
                A["tooth"] = edge + taum * xt - nmth * th_row * 0.5
        S["teeth"] = th
    # the eye
    E = B.get("eye") or {}
    te = float(E.get("at", 0.1))
    ce, taue, ne = at(te)
    _eye(parts, A, S, ce + ne * half(te) * float(E.get("up", 0.3)),
         float(E.get("size", 0.02)) * L, F, _c(B, "eye", "#1B2230"))
    A["head"] = D[1]
    A["head_top"] = D[1] + nrm[1] * half(ts[1])
    S["head"] = R
    S["length"] = L
    A["_sizes"] = S
    return parts, A


# ── a clam ───────────────────────────────────────────────────────────────

def _clam_parts(J, B, sign, k, R, F):
    parts, A, S = [], {}, {}
    sh = B.get("shell") or {}
    coat = _c(B, "coat", "#d9c7a8")
    rib = _c(B, "rib", "#b39c78")
    hinge, lip = J["hinge"], J["lip_lower"]
    W = float(np.linalg.norm(lip - hinge)) or k
    u = _unit(lip - hinge, (sign, 0.0))
    v = sign * _ccw(u)
    mo = float(np.clip(F.get("mouth_open", 0.0), 0.0, 1.0))
    th = math.radians(float(sh.get("open", 45.0))) * mo * sign
    u2, v2 = _a._rot(u, th), _a._rot(v, th)
    depth = float(sh.get("depth", 0.3)) * W
    height = float(sh.get("height", 0.34)) * W
    mid = (hinge + lip) / 2
    mid2 = hinge + u2 * W / 2
    lip_up = hinge + u2 * W
    n = 9
    lower = [lip, mid, hinge] + [
        mid + u * (W / 2) * math.cos(a) + v * depth * math.sin(a)
        for a in np.linspace(math.pi, 2 * math.pi, n)][1:-1]
    upper = [hinge, mid2, lip_up] + [
        mid2 + u2 * (W / 2) * math.cos(a) + v2 * height * math.sin(a)
        for a in np.linspace(0.0, math.pi, n)][1:-1]
    half_ang = th / 2
    ub = _a._rot(u, half_ang)
    # the inside: dark between the shells, and the flesh
    gap = [hinge, lip + u * 0.0, lip_up]
    parts.append({"name": "inside", "kind": "ring", "points": gap,
                  "color": _c(B, "inside", "#3A1A22"), "z": 2.0,
                  "corners": True})
    fc = hinge + ub * W * 0.55
    parts.append({"name": "flesh", "kind": "ring",
                  "points": _a.ellipse(fc, W * 0.26,
                                       W * 0.5 * math.sin(abs(half_ang))
                                       * 0.55 + 1e-4,
                                       math.atan2(ub[1], ub[0]), 12),
                  "color": _c(B, "flesh", "#f0b8a8"), "z": 2.1})
    parts.append({"name": "shell_lower", "kind": "ring", "points": lower,
                  "color": coat, "z": 3.0})
    parts.append({"name": "shell_upper", "kind": "ring", "points": upper,
                  "color": coat, "z": 3.1})
    ribs = int(sh.get("ribs", 5))
    for i in range(ribs):
        a = math.pi * (i + 1) / (ribs + 1)
        parts.append({"name": f"rib_upper_{i}", "kind": "line",
                      "points": [hinge + u2 * W * 0.06 + v2 * height * 0.1,
                                 mid2 + u2 * (W / 2) * math.cos(a) * 0.93
                                 + v2 * height * math.sin(a) * 0.93],
                      "color": rib, "width": 0.012 * W, "z": 3.2})
        parts.append({"name": f"rib_lower_{i}", "kind": "line",
                      "points": [hinge + u * W * 0.06 - v * depth * 0.1,
                                 mid + u * (W / 2) * math.cos(a) * 0.93
                                 - v * depth * math.sin(a) * 0.93],
                      "color": rib, "width": 0.012 * W, "z": 3.2})
    # eyes on short stalks, peeking out of the gap
    E = B.get("eye") or {}
    er = float(E.get("size", 0.055)) * W * min(1.0, mo / 0.3)
    for nm, f_ in (("near", 0.93), ("far", 0.74)):
        c = hinge + ub * W * f_
        _eye(parts, A, S, c, max(er, 1e-4), F, _c(B, "eye", "#1B2230"),
             name=f"eye_{nm}", z=6.1,
             white=_c(B, "white", "#ffffff"))
    A["hinge"], A["lip_lower"], A["lip_upper"] = hinge, lip, lip_up
    A["top"] = mid2 + v2 * height
    A["bottom"] = mid - v * depth
    A["inside"] = hinge + ub * W * 0.6
    A["mouth"] = hinge + ub * W * 0.97
    A["head"] = J["head"]
    A["shell_mid"] = mid2 + v2 * height * 0.5
    S["width"] = W
    S["height"], S["depth"] = height, depth
    S["gap"] = float(np.linalg.norm(lip_up - lip))
    S["mouth_w"], S["mouth_h"] = W * 0.3, S["gap"] / 2
    S["head"] = R
    A["_sizes"] = S
    return parts, A


# ── an octopus ───────────────────────────────────────────────────────────

def _octopus_parts(J, B, sign, k, R, F):
    parts, A, S = [], {}, {}
    coat = _c(B, "coat", "#c8553d")
    far_col = _c(B, "far", _a._shade(coat, 0.75))
    arms = B.get("arms") or {}
    w0 = float(arms.get("width", 0.085)) * k
    w1 = float(arms.get("tip", 0.02)) * k
    head, mantle = J["head"], J["mantle"]
    sq = float(np.clip(F.get("squeeze", 0.0), 0.0, 1.0))
    mw = float((B.get("mantle") or {}).get("width", 0.36)) * k \
        * (1.0 - 0.4 * sq)
    for i in list(range(5, ARMS + 1)) + list(range(1, 5)):
        near = i <= 4
        pts = [J[f"a{i}_{j}"] for j in range(ARM_JOINTS)]
        left, right = [], []
        for j, p in enumerate(pts):
            a = pts[max(j - 1, 0)]
            b = pts[min(j + 1, ARM_JOINTS - 1)]
            nrm = _ccw(_unit(b - a))
            w = w0 + (w1 - w0) * j / (ARM_JOINTS - 1)
            left.append(p + nrm * w)
            right.append(p - nrm * w)
            A[f"a{i}_{j}"] = p
        tip = pts[-1] + _unit(pts[-1] - pts[-2]) * w1
        parts.append({"name": f"arm_{i}", "kind": "ring",
                      "points": left + [tip] + right[::-1],
                      "color": coat if near else far_col,
                      "z": 2.6 if near else 1.0})
    S["arm"], S["arm_tip"] = w0, w1
    # the mantle and the head, one soft body
    ax = _unit(mantle - head, (0.0, 1.0))
    body = _a.ellipse(head, R, R * 0.95, 0, 14) \
        + _a.ellipse(mantle, mw, mw * (1.0 + 0.25 * sq),
                     math.atan2(ax[1], ax[0]) + math.pi / 2, 12)
    parts.append({"name": "body", "kind": "ring",
                  "points": _a.rounded_hull(body, 0.01 * k),
                  "color": coat, "z": 3.0})
    A["head"], A["mantle"] = head, mantle
    A["mantle_top"] = mantle + ax * mw * (1.0 + 0.25 * sq)
    S["mantle"] = mw
    E = B.get("eye") or {}
    er = float(E.get("size", 0.075)) * k
    for nm, ex in (("near", 0.52), ("far", -0.12)):
        c = head + R * np.array([sign * ex, 0.2])
        _eye(parts, A, S, c, er * (1.0 if nm == "near" else 0.9), F,
             _c(B, "eye", "#1B2230"), name=f"eye_{nm}", z=6.1,
             white=_c(B, "white", "#ffffff"))
    mo = float(np.clip(F.get("mouth_open", 0.0), 0.0, 1.0))
    mc = head + R * np.array([sign * 0.2, -0.42 - 0.1 * mo])
    mwid, mh = R * (0.2 + 0.1 * mo), R * (0.03 + 0.24 * mo)
    parts.append({"name": "mouth", "kind": "ring",
                  "points": _a.ellipse(mc, mwid, mh, 0, 14),
                  "color": _c(B, "mouth", "#3A1A22"), "z": 6.05})
    A["mouth"] = mc
    S["mouth_w"], S["mouth_h"] = mwid, mh
    S["head"] = R
    A["_sizes"] = S
    return parts, A
