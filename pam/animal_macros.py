"""
pam.animal_macros — what a dog, a cat or a donkey does with its mouth
and its paws (Phase C5a of pam-characters-wardrobe-props_plan.tex).

Like the macros of ``pam/macros.py``, each step here becomes a timed
``parallel`` block of primitives (``trot_to``, ``morph``, ``face``,
``constrain``, ``prop_transition``, ``release``, ``say``), worked out
from where the animal and the props are when it starts, so the trace
records only primitives and the Blender build needs nothing new.

Behaviors (a quadruped: a dog, a cat or a quadruped build)::

    {"action": "lap", "who": "polly", "prop": "bowl", "count": 4}
    {"action": "bark", "who": "randy", "count": 2, "text": "WOOF!"}
    {"action": "growl", "who": "randy", "frames_growl": 20}
    {"action": "scratch_ear", "who": "randy", "count": 5,
     "ears": "flop_back"}
    {"action": "hoof_over", "who": "donkey", "target": "guard1",
     "release": false}

The macros of Phase C4 for a mouth or a paw (``hand``: ``mouth``, the
default for an animal, or ``paw``)::

    {"action": "pick_up", "who": "rex", "prop": "bone", "hand": "mouth"}
    {"action": "place", "who": "rex", "prop": "bone", "x": 1.0}
    {"action": "give", "who": "rex", "prop": "bone", "to": "alice"}
    {"action": "drink", "who": "polly", "prop": "bowl"}     (it laps)
    {"action": "press", "who": "jenny", "prop": "meter", "hand": "paw"}

``hoof_over`` lifts the animal's near forefoot (``fl_paw``) over a foot
of ``target`` (``foot``: ``lankle`` or ``rankle``, default the nearer;
``height`` above it), the head in ``pose`` (default ``dog_look_down``),
stepping closer first if the foot is out of the leg's reach, and holds
it there ``frames_hold`` frames; with ``"release": false`` it
stays until a ``release`` of ``<id>.hoof`` (the block's id, default
``hoof_over_<who>``).  ``scratch_ear`` sits, ducks the head toward the
raised hind leg and puts the hind paw (``rl_paw``) on the ear by the
contact solver, ``count`` strokes; ``ears`` is where the ears end up.

Frames: ``frames_reach`` (8), ``frames_move`` (6), ``frames_back`` (8),
``frames_lap`` (4, one lap), ``frames_bark`` (5, one bark),
``frames_stroke`` (3, one stroke), ``frames_lift`` (6), ``frames_hold``
(30), ``frames_growl`` (20), ``frames_walk`` (the trot, by default from
the distance).
"""
from __future__ import annotations

import math

ANIMAL_MACROS = ("lap", "bark", "growl", "scratch_ear", "hoof_over")
# the Phase C4 macros an animal does with its mouth or a paw
MOUTH_MACROS = ("pick_up", "place", "give", "drink", "press")
FRAMES = {"frames_reach": 8, "frames_move": 6, "frames_back": 8,
          "frames_lap": 4, "frames_bark": 5, "frames_stroke": 3,
          "frames_lift": 6, "frames_hold": 30, "frames_walk": None,
          "frames_growl": 20}
KEYS = {
    "lap":         ("prop", "count", "amount"),
    "drink":       ("prop", "count", "amount"),
    "bark":        ("count", "text", "side", "bubble_scale"),
    "growl":       (),
    "scratch_ear": ("count", "ears", "ear"),
    "hoof_over":   ("target", "foot", "height", "release", "pose"),
    "pick_up":     ("prop", "grip"),
    "place":       ("prop", "on", "x"),
    "give":        ("prop", "to"),
    "press":       ("prop", "to"),
}
COMMON = ("action", "who", "hand", "walk", "id", "beat", "_comment")
TROT_SPEED = 2.0        # stage units a second, at size 1
QUADRUPED_RIGS = ("dog", "cat", "quadruped")


def is_animal(st, who):
    """True when *who* is a quadruped (by its live figure, or by its rig
    in the books when there is none: the validator)."""
    if not isinstance(who, str):
        return False
    f = st.get_fig(who) if getattr(st, "get_fig", None) else None
    if f is not None and getattr(f, "dots", None):
        return "spine_mid" in f.dots
    w = getattr(st, "world", None)
    rigs = getattr(w, "rigs", None) or {}
    return rigs.get(who) in QUADRUPED_RIGS


def has_ears(st, who):
    """True when *who*'s ears move (a quadruped build)."""
    f = st.get_fig(who) if getattr(st, "get_fig", None) else None
    if f is not None and getattr(f, "dots", None):
        from pam import face as _face
        return _face.has_ears(f)
    w = getattr(st, "world", None)
    return (getattr(w, "rigs", None) or {}).get(who) == "quadruped"


def handles(step, st):
    """True when this module expands *step*."""
    act = step.get("action")
    if act in ANIMAL_MACROS:
        return True
    if act in MOUTH_MACROS and is_animal(st, step.get("who")):
        return True
    return False


def _r(v):
    return round(float(v), 4)


def _xy(p):
    return [_r(p[0]), _r(p[1])]


def _pose(name, f):
    return name if f > 0 else f"{name}_left"


# ── where things would be ────────────────────────────────────────────

def _posed_joints(fig, pose_name, x=None):
    """World joints of animal *fig* in pose *pose_name* (as it faces),
    its root at *x* (default where it is)."""
    import numpy as np
    from pam.actions import _lookup_pose
    pose = _lookup_pose(pose_name, fig=fig)
    t = fig._apply_scale(pose)
    off = np.array(fig.offset, dtype=float)
    if x is not None:
        off[0] = float(x)
    return {n: fig._to_world(t[n], off)[:2] for n in t}


def socket_in_pose(fig, sock, pose_name, x=None):
    """World (x, y) of socket *sock* (``mouth``, ``ear``, ``head_top``)
    of animal *fig* in pose *pose_name* at root *x*."""
    import numpy as np
    from pam import animal_shapes as _s
    J = _posed_joints(fig, pose_name, x)
    sign = 1.0 if getattr(fig, "facing", "right") == "right" else -1.0
    R = float(fig.dots["head"].width) / 2
    k = float(getattr(fig, "size", 1.0)) * float(
        getattr(fig, "depth_scale", 1.0) or 1.0)
    spec = getattr(fig, "build_spec", None)
    if spec is not None:
        _, A = _s.quad_parts(J, spec, sign, k, R, fig.face_state())
        if sock == "mouth":
            return tuple(A["mouth"])
        if sock == "ear":
            return tuple(0.6 * A["ear_near_base"] + 0.4 * A["ear_near_tip"])
        return tuple(A["head"] + np.array([0.0, R]))
    if hasattr(fig, "cat_style"):
        A = _s.cat_anchors(J, sign, k, R, fig.face_state())
        if sock == "mouth":
            return tuple(A["mouth"])
        if sock == "ear":
            return tuple(0.5 * A["ear_near_base"] + 0.5 * A["ear_near_tip"])
        return tuple(A["head"] + np.array([0.0, R]))
    h = J["head"]
    rim = {"mouth": (0.87 * sign, -0.5), "ear": (-0.5 * sign, 0.87)}.get(
        sock, (0.0, 1.0))
    return (float(h[0] + rim[0] * R), float(h[1] + rim[1] * R))


# ── expansion ────────────────────────────────────────────────────────

def expand(step, st):
    """``(block, problems, after)`` for an animal's macro (see the module
    docstring); *st* is a ``pam.macros.Stage``."""
    from pam import macros as M
    act = step.get("action")
    who = step.get("who")
    problems = []
    if act == "drink":
        act = "lap"
    allowed = set(COMMON) | set(FRAMES) | set(KEYS.get(act, ()))
    if act == "lap":
        allowed |= set(KEYS["drink"])
    for k in step:
        if k not in allowed and not str(k).startswith("_"):
            problems.append(f"'{step.get('action')}' does not use '{k}' "
                            f"for an animal")
    if not isinstance(who, str):
        problems.append(f"'{act}' needs 'who'")
    elif not is_animal(st, who):
        problems.append(f"'{who}' is not a four-legged animal; '{act}' "
                        f"is an animal's")
    hand = step.get("hand", "paw" if act == "press" else "mouth")
    if hand not in ("mouth", "paw"):
        problems.append(f"an animal's 'hand' is mouth or paw, got {hand!r}")
        hand = "mouth"
    fr = {}
    for k, d in FRAMES.items():
        v = step.get(k, d)
        if v is None:
            fr[k] = None
            continue
        if isinstance(v, bool) or not isinstance(v, int) or v < 1:
            problems.append(f"'{k}' must be a whole number of frames, 1 or "
                            f"more, got {v!r}")
            v = d
        fr[k] = v
    count = step.get("count", 4 if act == "lap" else
                     5 if act == "scratch_ear" else 2)
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        problems.append(f"'count' must be a whole number, 1 or more, got "
                        f"{count!r}")
        count = 2
    walk_ok = step.get("walk", True)
    prop = step.get("prop")
    if act in ("lap", "pick_up", "place", "give", "press") \
            and not isinstance(prop, str):
        problems.append(f"'{step.get('action')}' needs 'prop'")
    if act == "give" and not isinstance(step.get("to"), str):
        problems.append("'give' needs 'to': who takes it")
    if act == "hoof_over" and not isinstance(step.get("target"), str):
        problems.append("'hoof_over' needs 'target': whose foot")
    if act == "hoof_over" and step.get("foot", "lankle") not in (
            "lankle", "rankle"):
        problems.append(f"'foot' must be lankle or rankle, got "
                        f"{step.get('foot')!r}")
    if act == "scratch_ear" and "ears" in step:
        from pam import face as _face
        problems += _face.check({"ears": step["ears"]})
        if isinstance(who, str) and not has_ears(st, who):
            problems.append(f"'{who}' has no ears that move ('ears' is for "
                            f"a quadruped build)")
    ears = isinstance(who, str) and has_ears(st, who)
    world = st.world
    if act in ("pick_up", "place", "give") and world is not None \
            and isinstance(prop, str):
        holder = M._holder(world, prop)
        if act == "pick_up" and holder is not None:
            problems.append(f"'{prop}' is held by '{holder[0]}' already")
        if act in ("place", "give") and (holder is None
                                         or holder[0] != who) \
                and world.props.get(world.split(prop)[0]) is not None:
            problems.append(f"'{who}' is not holding '{prop}'")
    bid = str(step.get("id") or f"{step.get('action')}_{who}"
              + (f"_{prop}" if isinstance(prop, str) else "")).replace(
                  ".", "_")
    P = M._Plan(bid)
    f = 1
    fig = st.get_fig(who) if getattr(st, "get_fig", None) \
        and isinstance(who, str) else None
    if fig is not None and getattr(fig, "dots", None):
        f = 1 if getattr(fig, "facing", "right") == "right" else -1
    stand = _pose(_standing_name(fig), f)
    after = {}

    def trot(x_need, at=None):
        """A trot to *x_need* when it is more than a hair away; the
        frames it takes."""
        if fig is None or not walk_ok:
            return 0
        d = abs(x_need - float(fig.offset[0]))
        if d < 0.03:
            return 0
        n = fr["frames_walk"] or max(4, int(round(
            d / (TROT_SPEED * max(float(getattr(fig, "size", 1.0)), 0.3))
            * 15)))
        P.add({"action": "trot_to", "who": who, "x": _r(x_need),
               "frames": n}, at=P.f if at is None else at)
        return n

    def near_x(target, sock, pose):
        """Where the root goes for socket *sock* in *pose* to be over
        *target*."""
        if fig is None or target is None:
            return None
        s = socket_in_pose(fig, sock, pose)
        return float(fig.offset[0]) + (target[0] - s[0])

    if act == "lap":
        _lap(step, st, P, fr, who, prop, count, f, stand, trot, near_x,
             world)
    elif act == "bark":
        _bark(step, P, fr, who, count, f, stand, ears)
    elif act == "growl":
        _growl(step, P, fr, who, f, stand, ears)
    elif act == "scratch_ear":
        _scratch(step, P, fr, who, count, f, fig)
    elif act == "hoof_over":
        _hoof(step, st, P, fr, who, f, fig, trot, problems, bid)
    elif act == "pick_up":
        tgt = st.socket(prop, step.get("grip") or "center") \
            if isinstance(prop, str) else None
        x = near_x(tgt, "mouth", _pose("dog_pick", f))
        if x is not None:
            P.f += trot(x)
        P.add({"action": "morph", "who": who, "pose": _pose("dog_pick", f),
               "frames": fr["frames_reach"]})
        att = {"to": who, "socket": "mouth", "mode": "held"}
        if step.get("grip"):
            att["grip"] = step["grip"]
        P.add({"action": "prop_transition", "prop": prop, "attached": att,
               "frames": fr["frames_move"]}, at=P.f + fr["frames_reach"])
        P.add({"action": "morph", "who": who, "pose": _pose("dog_carry", f),
               "frames": fr["frames_back"]},
              at=P.f + fr["frames_reach"] + fr["frames_move"])
    elif act == "place":
        on = step.get("on")
        x_to = step.get("x")
        tgt = None
        if isinstance(on, str):
            tgt = st.socket(on, "top")
        elif isinstance(x_to, (int, float)) and fig is not None:
            tgt = (float(x_to), min(float(d.get_center()[1])
                                    for d in fig.dots.values()))
        x = near_x(tgt, "mouth", _pose("dog_pick", f))
        if x is not None:
            P.f += trot(x)
        P.add({"action": "morph", "who": who, "pose": _pose("dog_pick", f),
               "frames": fr["frames_reach"]})
        if isinstance(on, str):
            att = {"to": on, "socket": "top", "mode": "on"}
        else:
            att = {"to": None}
            if tgt is not None:
                att.update({"x": _r(tgt[0]), "y": _r(tgt[1]), "by": "bottom"})
        P.add({"action": "prop_transition", "prop": prop, "attached": att,
               "frames": fr["frames_move"]}, at=P.f + fr["frames_reach"])
        P.add({"action": "morph", "who": who, "pose": stand,
               "frames": fr["frames_back"]},
              at=P.f + fr["frames_reach"] + fr["frames_move"])
    elif act == "give":
        _give(step, st, P, fr, who, prop, f, stand, trot, near_x)
    elif act == "press":
        _press_paw(step, st, P, fr, who, prop, f, stand, hand, problems,
                   world, bid, fig, trot)
    block = {"action": "parallel", "id": bid, "do": P.do,
             "_macro": step.get("action")}
    if "beat" in step:
        block["beat"] = step["beat"]
    return block, problems, after


def _standing_name(fig):
    """The name of the pose the animal stands in."""
    spec = getattr(fig, "build_spec", None)
    if spec is not None:
        return spec.get("standing", "dog_standing")
    if fig is not None and hasattr(fig, "cat_style"):
        return "cat_standing"
    return "dog_standing"


def _lap(step, st, P, fr, who, prop, count, f, stand, trot, near_x, world):
    from pam import macros as M
    tgt = None
    if isinstance(prop, str):
        tgt = st.socket(prop, "top")
    x = near_x(tgt, "mouth", _pose("dog_lap", f))
    if x is not None:
        P.f += trot(x)
    r, n = fr["frames_reach"], fr["frames_lap"]
    P.add({"action": "morph", "who": who, "pose": _pose("dog_lap", f),
           "frames": r})
    t = P.f + r
    for i in range(count):
        P.add({"action": "face", "who": who, "mouth_open": 0.7,
               "frames": max(1, n // 2)}, at=t)
        P.add({"action": "face", "who": who, "mouth_open": 0.1,
               "frames": max(1, n - n // 2)}, at=t + n // 2)
        t += n
    lv = M._level(world, prop)
    if lv is not None:
        amount = int(step.get("amount", 15))
        P.add({"action": "prop_transition", "prop": prop,
               "display": {"level": max(0, lv - amount)},
               "frames": count * n}, at=P.f + r)
    P.add({"action": "face", "who": who, "mouth_open": 0.0, "frames": 1},
          at=t)
    P.add({"action": "morph", "who": who, "pose": stand,
           "frames": fr["frames_back"]}, at=t)


def _bark(step, P, fr, who, count, f, stand, ears=False):
    n = fr["frames_bark"]
    t = P.f
    if ears:
        P.add({"action": "face", "who": who, "ears": "up", "frames": 2},
              at=t)
    for i in range(count):
        P.add({"action": "morph", "who": who, "pose": _pose("dog_bark", f),
               "frames": 2}, at=t)
        P.add({"action": "face", "who": who, "mouth_open": 1.0,
               "frames": 1}, at=t + 1)
        P.add({"action": "face", "who": who, "mouth_open": 0.15,
               "frames": n - 2}, at=t + 2)
        P.add({"action": "morph", "who": who, "pose": stand,
               "frames": n - 2}, at=t + 2)
        t += n
    if isinstance(step.get("text"), str):
        sy = {"action": "say", "who": who, "text": step["text"],
              "frames": max(t - P.f, 6), "frames_in": 2, "frames_out": 2}
        for k in ("side", "bubble_scale"):
            if k in step:
                sy[k] = step[k]
        P.add(sy, at=P.f)
    P.add({"action": "face", "who": who, "mouth_open": 0.0,
           **({"ears": "rest"} if ears else {}), "frames": 2}, at=t)


def _growl(step, P, fr, who, f, stand, ears=False):
    n = fr["frames_growl"]
    t = P.f
    P.add({"action": "morph", "who": who, "pose": _pose("dog_growl", f),
           "frames": 4}, at=t)
    P.add({"action": "face", "who": who, "blink": 0.3,
           **({"ears": "back"} if ears else {}), "frames": 4}, at=t)
    k = 4
    while k + 2 <= n:
        P.add({"action": "face", "who": who,
               "mouth_open": 0.3 if (k // 2) % 2 else 0.18, "frames": 2},
              at=t + k)
        k += 2
    P.add({"action": "face", "who": who, "mouth_open": 0.0, "blink": 0.0,
           **({"ears": "rest"} if ears else {}), "frames": 4}, at=t + n)
    P.add({"action": "morph", "who": who, "pose": stand, "frames": 4},
          at=t + n)


def _scratch(step, P, fr, who, count, f, fig):
    r, s = fr["frames_reach"], fr["frames_stroke"]
    pose = _pose("dog_scratch", f)
    P.add({"action": "morph", "who": who, "pose": pose, "frames": r})
    ear = socket_in_pose(fig, "ear", pose) if fig is not None else (0.0, 0.0)
    unit = 0.05 * float(getattr(fig, "size", 1.0) or 1.0) if fig else 0.05
    t = P.f + r
    P.add({"action": "face", "who": who, "blink": 0.8, "frames": 4}, at=t)
    prev = None
    for i in range(count):
        cid = P.cid(f"stroke{i}")
        dy = unit * 0.3 if i % 2 == 0 else -unit * 0.7
        P.add({"action": "constrain", "id": cid, "type": "joint_to_point",
               "who": who, "joint": "rl_paw",
               "point": _xy((ear[0], ear[1] + dy)),
               "blend": r // 2 if i == 0 else s}, at=t)
        if prev is not None:
            P.add({"action": "release", "id": prev}, at=t)
        prev = cid
        t += (r // 2 if i == 0 else s)
    P.add({"action": "release", "id": prev}, at=t)
    end = {"action": "face", "who": who, "blink": 0.0, "frames": 4}
    if "ears" in step:
        end["ears"] = step["ears"]
        if "ear" in step:
            end["ear"] = step["ear"]
    P.add(end, at=t)
    P.add({"action": "morph", "who": who, "pose": _pose("dog_sitting", f),
           "frames": fr["frames_back"]}, at=t)


def _hoof(step, st, P, fr, who, f, fig, trot, problems, bid):
    target = step.get("target")
    them = st.fig(target) if isinstance(target, str) else None
    if fig is None or them is None:
        # (the validator: nothing is on stage; the steps still check)
        P.add({"action": "constrain", "id": P.cid("hoof"),
               "type": "joint_to_point", "who": who, "joint": "fl_paw",
               "point": [0.0, 0.0], "blend": fr["frames_lift"]})
        if step.get("release", True) is not False:
            P.add({"action": "release", "id": f"{bid}.hoof"},
                  at=fr["frames_lift"] + fr["frames_hold"])
        return
    J = them["joints"]
    foot = step.get("foot")
    if foot not in ("lankle", "rankle"):
        hx = float(fig.dots["fl_paw"].get_center()[0])
        foot = min(("lankle", "rankle"), key=lambda a: abs(J[a][0] - hx))
    fx, fy = J[foot]
    h = float(step.get("height", 0.12 * max(them["scale"], 0.3) / 0.38))
    # the forefoot reaches from its hip: not farther than the leg
    hip = fig.dots["fl_hip"].get_center()
    knee = fig.dots["fl_knee"].get_center()
    paw = fig.dots["fl_paw"].get_center()
    leg = math.dist(hip[:2], knee[:2]) + math.dist(knee[:2], paw[:2])
    point = (fx + f * 0.02, fy + h)
    reach = math.dist((hip[0], hip[1]), point)
    if reach > 0.95 * leg:
        # step closer first: the hip to where the foot is 0.85 of the
        # leg away (straight above it, if it is lower than that)
        dy = abs(hip[1] - point[1])
        want = math.sqrt(max((0.85 * leg) ** 2 - dy * dy, 0.0))
        x_hip = point[0] - want * (1 if point[0] > hip[0] else -1)
        P.f += trot(float(fig.offset[0]) + (x_hip - float(hip[0])))
    head = step.get("pose", "dog_look_down")
    head = head[:-5] if head.endswith("_left") else head
    P.add({"action": "morph", "who": who, "pose": _pose(head, f),
           "frames": fr["frames_lift"]})
    P.add({"action": "face", "who": who, "look": [0.4 * f, -0.6],
           "frames": fr["frames_lift"]})
    P.add({"action": "constrain", "id": P.cid("hoof"),
           "type": "joint_to_point", "who": who, "joint": "fl_paw",
           "point": _xy(point), "blend": fr["frames_lift"]})
    if step.get("release", True) is not False:
        t = P.f + fr["frames_lift"] + fr["frames_hold"]
        P.add({"action": "release", "id": f"{bid}.hoof"}, at=t)
        P.add({"action": "face", "who": who, "look": [0.0, 0.0],
               "frames": 4}, at=t)
        P.add({"action": "morph", "who": who,
               "pose": _pose(_standing_name(fig), f), "frames": 6}, at=t)


def _give(step, st, P, fr, who, prop, f, stand, trot, near_x):
    to = step.get("to")
    them = st.fig(to) if isinstance(to, str) else None
    hand = "rwrist"
    if them is not None:
        J = them["joints"]
        hand = "rwrist" if "rwrist" in J else hand
        # come up to the taker: the mouth a little in front of its hand
        tgt = (J[hand][0] - f * 0.05, J[hand][1])
        x = near_x(tgt, "mouth", _pose("dog_carry", f))
        if x is not None:
            P.f += trot(x)
    P.add({"action": "morph", "who": who, "pose": _pose("dog_carry", f),
           "frames": fr["frames_reach"]})
    t = P.f + fr["frames_reach"]
    P.add({"action": "constrain", "id": P.cid("take"), "type": "joint_to_prop",
           "who": to, "joint": hand, "prop": prop, "point": "center",
           "blend": fr["frames_reach"]}, at=P.f)
    P.add({"action": "prop_transition", "prop": prop,
           "attached": {"to": to, "socket": "hand_r" if hand == "rwrist"
                        else "hand_l", "mode": "held"},
           "frames": fr["frames_move"]}, at=t)
    P.add({"action": "release", "id": f"{P.bid}.take"},
          at=t + fr["frames_move"])
    P.add({"action": "morph", "who": who, "pose": stand,
           "frames": fr["frames_back"]}, at=t + fr["frames_move"])


def _press_paw(step, st, P, fr, who, prop, f, stand, hand, problems, world,
               bid, fig=None, trot=None):
    from pam import macros as M
    from pam import props_library as _plib
    ptype = M._ptype(world, prop)
    to, names = M.next_state(world, prop, step.get("to"))
    if to is not None and names and to not in names:
        problems.append(f"'{prop}' has no state {to!r} (its states: "
                        f"{', '.join(names)})")
        to = None
    ctl = _plib.first_role(ptype, "control", "center")
    joint = "fl_paw" if hand == "paw" else None
    if joint is None:
        problems.append("an animal presses with its 'paw'")
        joint = "fl_paw"
    r, m = fr["frames_reach"], fr["frames_move"]
    target = st.socket(prop, ctl) if isinstance(prop, str) else None
    if fig is not None and target is not None and trot is not None:
        # step up until the control is in the forefoot's reach
        hip = fig.dots["fl_hip"].get_center()
        knee = fig.dots["fl_knee"].get_center()
        paw = fig.dots["fl_paw"].get_center()
        leg = math.dist(hip[:2], knee[:2]) + math.dist(knee[:2], paw[:2])
        reach = math.dist((hip[0], hip[1]), target)
        if reach > 0.9 * leg:
            dy = abs(target[1] - hip[1])
            want = math.sqrt(max((0.8 * leg) ** 2 - dy * dy, 0.0))
            x_hip = target[0] - want * (1 if target[0] > hip[0] else -1)
            P.f += trot(float(fig.offset[0]) + (x_hip - hip[0]))
    P.add({"action": "constrain", "id": P.cid("press"),
           "type": "joint_to_prop", "who": who, "joint": joint,
           "prop": prop, "point": ctl, "blend": r})
    mv = {"action": "prop_transition", "prop": prop, "frames": m}
    if to is not None:
        mv["to"] = to
    P.add(mv, at=P.f + r)
    P.add({"action": "release", "id": f"{bid}.press"}, at=P.f + r + m)
    P.add({"action": "morph", "who": who, "pose": stand,
           "frames": fr["frames_back"]}, at=P.f + r + m)
