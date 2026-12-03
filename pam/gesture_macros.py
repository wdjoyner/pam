"""
pam.gesture_macros — gestures and comedy routines (Phase C6b of
pam-characters-wardrobe-props_plan.tex, the priority table's rows
"Gestures" and "Comedy").

Like the macros of ``pam/macros.py``, each step here becomes a timed
``parallel`` block of primitives (``morph``, ``walk_to``, ``face``,
``wait``, ``react``, ``prop_transition``), worked out from where the
actor and what it attends to are when it starts, so the trace records
only primitives and the Blender build needs nothing new.  They are a
biped's (a person, an alien, an upright animal on the biped rig).

Gestures::

    {"action": "point", "who": "alice", "target": "bob"}
    {"action": "point", "who": "alice", "target": [3.0, 1.5],
     "stay": true}
    {"action": "beckon", "who": "alice", "target": "bob", "count": 2}
    {"action": "applaud", "who": "bob", "count": 5}
    {"action": "cross_arms", "who": "bob", "frames_hold": 20}
    {"action": "salute", "who": "bob", "target": "alice"}

Comedy::

    {"action": "trip", "who": "bob", "prop": "rock", "then": "up"}
    {"action": "stumble", "who": "bob", "count": 3}
    {"action": "double_take", "who": "bob", "target": "shark"}
    {"action": "recoil", "who": "bob", "target": "shark"}
    {"action": "spit_take", "who": "bob", "prop": "mug",
     "spray": "spray", "target": "alice"}

``point``        the arm straight toward ``target`` (a character: its
                 ``socket``, default ``head``; a prop: its ``socket``,
                 default its center; or ``[x, y]``), in the pointing
                 pose nearest its direction (every 15 degrees, so within
                 8; ``pam/acting_poses.py``), held ``frames_hold``
                 frames.  A figure standing sideways turns to face the
                 target; one facing the audience stays so and points
                 with the arm on the target's side.
                 A figure with a ``pointer`` (``pam/props_math.py``) in
                 the pointing hand aims it: the wrist goes where arm
                 and stick are in one line to the target and the stick
                 is turned along it, so that its tip is on the target
                 when that is within reach of both (a ``constrain``,
                 released when the arm comes down; with ``"stay":
                 true`` it is ``<id>.point``, to ``release`` later).
``beckon``       turned to ``target``, the hand curls toward the face
                 ``count`` times (2).
``applaud``      ``count`` claps (4), in front of the chest; facing the
                 audience or sideways, as the figure stands.
``cross_arms``   the forearms folded over the chest and held.
``salute``       the right hand snapped to the brow and held; turned to
                 ``target`` if there is one.
``trip``         the figure walks to ``x`` (default: just short of
                 ``prop``, the thing it trips over; else where it is),
                 pitches forward and lands on its hands and knees;
                 ``"then": "up"`` gets it back on its feet.
``stumble``      a foot caught: the arms wheel, forward and back,
                 ``count`` times (2), and the figure ends upright, ``dx``
                 further on (default 0.6 of a leg).
``double_take``  a glance at ``target``, a look away, a beat, and the
                 head snaps back with a start.
``recoil``       a jump back from ``target`` (``dx``, default 0.45 of a
                 leg), the hands up, held, then upright again.
``spit_take``    a sip from ``prop`` (a cup it holds; the ``drink``
                 macro), a beat (``frames_beat``, where the news lands),
                 then the head goes forward and the drops of ``spray``
                 (a ``spray`` prop, ``pam/props_acting.py``) fly out of
                 the mouth, toward ``target`` if there is one.  Without
                 ``prop`` there is no sip; without ``spray`` no drops.

Keys every one takes: ``who``; ``then`` (the pose it ends in; default
standing as it stood, or sideways toward its target); ``"stay": true``
(``point``, ``cross_arms``, ``salute``, ``recoil``: stay in the pose);
``"turn": false`` (do not turn to the target); ``view`` (``"side"`` or
``"front"``, for ``applaud``, ``cross_arms``, ``salute`` and ``point``:
default as the figure stands); ``acting`` (``pam/acting.py``); ``id``,
``beat``.

Frames: ``frames_reach`` (5; 3 for a salute), ``frames_hold`` (12),
``frames_back`` (6), ``frames_beat`` (4: one clap, one curl of the
hand, one wobble; 6: the beat of a double take or a spit take),
``frames_walk`` (the walk to where it trips, by default from the
distance), ``frames_fall`` (9), ``frames_drink`` (8).
"""
from __future__ import annotations

import math

from pam import acting as _acting
from pam import acting_poses as _ap

GESTURES = ("point", "beckon", "applaud", "cross_arms", "salute")
COMEDY = ("trip", "stumble", "double_take", "recoil", "spit_take")
GESTURE_MACROS = GESTURES + COMEDY
FRAMES = {"frames_reach": 5, "frames_hold": 12, "frames_back": 6,
          "frames_beat": None, "frames_walk": None, "frames_fall": 9,
          "frames_drink": 8}
BEAT = {"beckon": 4, "applaud": 4, "stumble": 4, "double_take": 6,
        "spit_take": 6}
KEYS = {
    "point":       ("target", "socket", "stay", "turn", "view"),
    "beckon":      ("target", "socket", "count", "turn"),
    "applaud":     ("count", "view"),
    "cross_arms":  ("stay", "view"),
    "salute":      ("target", "socket", "stay", "turn", "view"),
    "trip":        ("prop", "x"),
    "stumble":     ("count", "dx", "x"),
    "double_take": ("target", "socket"),
    "recoil":      ("target", "socket", "dx", "stay"),
    "spit_take":   ("prop", "spray", "target", "socket", "turn"),
}
COMMON = ("action", "who", "then", "acting", "id", "beat", "_comment")
# keys that name a character or a prop, and which (for the validator;
# "target" and "prop" are checked as any step's are)
REFERENCES = {"spit_take": {"spray": "prop"}}
NEEDS_TARGET = ("point", "double_take", "recoil")
WALK_SPEED = 2.2        # stage units a second, at scale 1
BIPED_JOINTS = ("lshoulder", "rshoulder", "lwrist", "rwrist", "lankle",
                "rankle", "head")


def handles(step, st=None):
    """True when this module expands *step*."""
    return isinstance(step, dict) and step.get("action") in GESTURE_MACROS


def _r(v):
    return round(float(v), 4)


def target_xy(st, target, socket=None):
    """The stage point of *target* now: ``[x, y]`` itself; a
    character's *socket* (default its head); a prop's (default its
    center).  None when it cannot be found (the validator has no
    stage)."""
    if isinstance(target, (list, tuple)) and len(target) == 2 and all(
            isinstance(v, (int, float)) and not isinstance(v, bool)
            for v in target):
        return (float(target[0]), float(target[1]))
    if not isinstance(target, str) or st is None \
            or getattr(st, "get_fig", None) is None:
        return None
    me = st.fig(target)
    if me is not None:
        p = st.fig_socket(target, socket or "head")
        if p is None:
            p = me["joints"].get("head") or (me["x"], me["y"])
        return (float(p[0]), float(p[1]))
    try:
        p = st.socket(target, socket or "center")
    except (KeyError, ValueError, TypeError):
        p = None
    return (float(p[0]), float(p[1])) if p is not None else None


def held_pointer(world, who):
    """``(name, joint, attachment)`` of the pointer figure *who* holds
    in a hand, by the books; None when it holds none (Phase C6b,
    ``pam/props_math.py``)."""
    if world is None or not isinstance(who, str):
        return None
    for name, rec in world.props.items():
        att = rec.get("attached") or {}
        if world.types.get(name) == "pointer" and att.get("to") == who \
                and att.get("kind") == "character" \
                and att.get("mode") in ("held", None) \
                and att.get("joint") in ("rwrist", "lwrist"):
            keep = {k: v for k, v in att.items()
                    if k in ("to", "socket", "grip", "angle")}
            if "socket" not in keep:
                keep["socket"] = "hand_r" if att["joint"] == "rwrist" \
                    else "hand_l"
            return name, att["joint"], keep
    return None


def view_of(fig):
    """``"front"`` or ``"side"``: how biped *fig* stands now, by how far
    apart its shoulders are (as ``pam.figure.profile_facing`` judges a
    pose)."""
    bp = getattr(fig, "_bp", None) or {}
    try:
        sep = abs(float(fig.pose["rshoulder"][0])
                  - float(fig.pose["lshoulder"][0]))
        side = abs(float(bp["standing_side"]["rshoulder"][0])
                   - float(bp["standing_side"]["lshoulder"][0]))
        front = abs(float(bp["standing_front"]["rshoulder"][0])
                    - float(bp["standing_front"]["lshoulder"][0]))
    except (KeyError, TypeError, IndexError, AttributeError):
        return "side"
    return "front" if sep > (side + front) / 2.0 else "side"


def _side(name, f):
    """Side pose *name* for a figure facing *f* (+1 right, -1 left)."""
    return name if f > 0 else f"{name}_left"


def _stand(f, view="side"):
    if view == "front":
        return "standing_front"
    return "standing_side_right" if f > 0 else "standing_side_left"


def expand(step, st):
    """``(block, problems, after)`` for a gesture or a comedy routine
    (see the module docstring); *st* is a ``pam.macros.Stage``."""
    from pam import macros as M
    act = step.get("action")
    who = step.get("who")
    problems = []
    allowed = set(COMMON) | set(FRAMES) | set(KEYS.get(act, ()))
    for k in step:
        if k not in allowed and not str(k).startswith("_"):
            problems.append(f"'{act}' does not use '{k}'")
    if not isinstance(who, str):
        problems.append(f"'{act}' needs 'who'")
    if "acting" in step:
        problems += _acting.check(step["acting"])
    A = _acting.resolve(step.get("acting"))
    fr = {}
    for k, d in FRAMES.items():
        if k == "frames_beat":
            d = BEAT.get(act, 4)
        if k == "frames_reach" and act == "salute":
            d = 3
        v = step.get(k, d)
        if v is not None and (isinstance(v, bool) or not isinstance(v, int)
                              or v < 1):
            problems.append(f"'{k}' must be a whole number of frames, 1 or "
                            f"more, got {v!r}")
            v = d
        if k == "frames_hold":
            v = _acting.hold(v, A)
        elif k != "frames_walk" or v is not None:
            v = _acting.tempo(v, A)
        fr[k] = v
    count = step.get("count", 4 if act == "applaud" else 2)
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        problems.append(f"'count' must be a whole number, 1 or more, got "
                        f"{count!r}")
        count = 2
    for k in ("stay", "turn"):
        if k in step and not isinstance(step[k], bool):
            problems.append(f"'{k}' must be true or false, got {step[k]!r}")
    view = step.get("view")
    if view not in (None, "side", "front"):
        problems.append(f"'view' must be side or front, got {view!r}")
        view = None
    if "dx" in step and not (isinstance(step["dx"], (int, float))
                             and not isinstance(step["dx"], bool)
                             and step["dx"] >= 0):
        problems.append(f"'dx' must be a distance, 0 or more, got "
                        f"{step['dx']!r}")
    if act == "trip" and step.get("then") not in (None, "up", "down"):
        problems.append(f"a trip's 'then' is up or down, got "
                        f"{step.get('then')!r}")
    tgt_name = step.get("target")
    if act in NEEDS_TARGET and tgt_name is None:
        problems.append(f"'{act}' needs 'target': a character, a prop or "
                        f"[x, y]")
    if tgt_name is not None and not isinstance(tgt_name, str) and not (
            isinstance(tgt_name, (list, tuple)) and len(tgt_name) == 2
            and all(isinstance(v, (int, float)) and not isinstance(v, bool)
                    for v in tgt_name)):
        problems.append(f"'target' must be a character, a prop or [x, y], "
                        f"got {tgt_name!r}")
        tgt_name = None
    if tgt_name == who and isinstance(who, str):
        problems.append(f"'{who}' is its own target")
        tgt_name = None

    seated = st.seated.get(who) if isinstance(who, str) else None
    if seated:
        problems.append(f"'{who}' is seated: a {act} is done standing "
                        f"(stand_up first)")
    me = st.fig(who) if isinstance(who, str) else None
    if me is not None and not all(j in me["joints"] for j in BIPED_JOINTS):
        problems.append(f"'{who}' has no arms and legs to {act} with (a "
                        f"gesture or a comedy routine is a biped's)")
        me = None
    f0 = me["facing"] if me else 1
    view0 = view_of(me["fig"]) if me else "side"
    tgt = target_xy(st, tgt_name, step.get("socket"))
    turn = step.get("turn", True) is not False
    f = f0
    if tgt is not None and me is not None:
        cx = me["x"]
        if abs(tgt[0] - cx) > 1e-3:
            f = 1 if tgt[0] > cx else -1

    bid = str(step.get("id") or f"{act}_{who}").replace(".", "_")
    P = M._Plan(bid)
    world = st.world

    def morph(pose, frames, at=None, dx=None):
        s = {"action": "morph", "who": who, "pose": pose,
             "frames": int(frames)}
        if dx:
            s["dx"] = _r(dx)
        P.add(s, at=P.f if at is None else at)

    def wait(frames, at=None):
        P.add({"action": "wait", "frames": int(frames)},
              at=P.f if at is None else at)

    def leg():
        return me["leg"] if me else 1.0

    # the face of the emotion, for as long as the block lasts
    look = None
    if A["attention"] is not None and me is not None:
        look = _acting.look_at(A, me["joints"].get("head"),
                               target_xy(st, A["attention"]))
    on = _acting.face_on(A, who, look)
    if on:
        P.add(on, at=0)

    r, h, b, beat = (fr["frames_reach"], fr["frames_hold"],
                     fr["frames_back"], fr["frames_beat"])
    stay = step.get("stay") is True
    then = step.get("then")
    if then is not None and not isinstance(then, str):
        problems.append(f"'then' must be a pose name, got {then!r}")
        then = None

    def finish(default_pose, frames=None):
        """The return to standing (or to ``then``)."""
        morph(then if then and act != "trip" else default_pose,
              b if frames is None else frames)
        P.f += b if frames is None else frames

    def held(frames):
        """A hold of *frames* frames, with the emotion's mannerism."""
        tics = _acting.tic_steps(A, who, P.f, frames)
        for s in tics:
            P.do.append(s)
        if not tics:
            wait(frames)
        P.f += frames

    if act == "point":
        v = view or view0
        angle = 0.0
        arm = "r"
        ptr = held_pointer(world, who)
        if ptr is not None and v != "front" and ptr[1] != "rwrist":
            ptr = None      # (sideways, the right arm is the one that points)
        sh = None
        if tgt is not None and me is not None:
            if v == "front":
                arm = "r" if tgt[0] >= me["x"] else "l"
                if ptr is not None:
                    arm = ptr[1][0]     # the hand that has the pointer
                sh = me["joints"][f"{arm}shoulder"]
                angle = math.degrees(math.atan2(
                    tgt[1] - sh[1], abs(tgt[0] - sh[0])))
            else:
                ff = f if turn else f0
                here = st.posed(who, _stand(ff)) or me["joints"]
                sh = here["rshoulder"]
                angle = math.degrees(math.atan2(
                    tgt[1] - sh[1], (tgt[0] - sh[0]) * ff))
                if angle > 90.0:
                    angle = 90.0
        angle = max(-75.0, min(90.0, angle))
        if v == "front":
            pose = _ap.point_name(angle, "front", arm)
            back = "standing_front"
        else:
            ff = f if turn else f0
            pose = _side(_ap.point_name(angle), ff)
            back = _stand(ff)
        morph(pose, r)
        cid = None
        rest = 0.0
        if ptr is not None and sh is not None:
            # (Phase C6b) a pointer in the hand: the wrist goes where
            # arm and stick are in one line to the target, and the
            # stick is turned along it, so that its tip is on the
            # target when that is within reach of both
            name, joint, att = ptr
            rest = float(att.get("angle", 0.0) or 0.0)
            a_, b_ = st.socket(name, "handle"), st.socket(name, "tip")
            L = math.dist(a_, b_) if a_ and b_ else 1.0
            d = math.dist(sh, tgt)
            ux, uy = ((tgt[0] - sh[0]) / d, (tgt[1] - sh[1]) / d) \
                if d > 1e-6 else (1.0, 0.0)
            far = 0.98 * me["arm"]
            low = max(0.15 * me["arm"], L - d + 1e-3)
            if d - L >= low or low > far:
                # in one line: the tip is on the target when it is not
                # further than arm and stick together
                w = min(far, max(low, d - L))
                wrist = (sh[0] + ux * w, sh[1] + uy * w)
            else:
                # the target is nearer than the stick is long (or
                # nearly): the hand drops below the line, as far from
                # the shoulder as it has to be for the tip to reach
                w = low
                along = (w * w - L * L + d * d) / (2 * d)
                off = math.sqrt(max(w * w - along * along, 0.0))
                c1 = (sh[0] + ux * along - uy * off,
                      sh[1] + uy * along + ux * off)
                c2 = (sh[0] + ux * along + uy * off,
                      sh[1] + uy * along - ux * off)
                wrist = c1 if c1[1] <= c2[1] else c2
            turn_to = math.degrees(math.atan2(tgt[1] - wrist[1],
                                              tgt[0] - wrist[0]))
            cid = f"{bid}.point"
            P.add({"action": "constrain", "id": cid,
                   "type": "joint_to_point", "who": who, "joint": joint,
                   "point": [_r(wrist[0]), _r(wrist[1])], "blend": r})
            P.add({"action": "prop_transition", "prop": name,
                   "attached": {**att, "angle": _r(turn_to)}, "frames": r})
        elif ptr is not None and me is None:
            # (the validator: one step of each kind)
            cid = f"{bid}.point"
            P.add({"action": "constrain", "id": cid,
                   "type": "joint_to_point", "who": who, "joint": ptr[1],
                   "point": [0.0, 0.0], "blend": r})
        P.f += r
        if not stay:
            held(h)
            if cid is not None:
                P.add({"action": "release", "id": cid})
                if ptr is not None and me is not None and sh is not None:
                    P.add({"action": "prop_transition", "prop": ptr[0],
                           "attached": {**ptr[2], "angle": _r(rest)},
                           "frames": b})
            finish(back)

    elif act == "beckon":
        ff = f if turn else f0
        morph(_side("beckon_out", ff), r)
        P.f += r
        for _ in range(count):
            half = max(1, beat // 2)
            morph(_side("beckon_in", ff), half)
            morph(_side("beckon_out", ff), max(1, beat - half),
                  at=P.f + half)
            P.f += half + max(1, beat - half)
        finish(_stand(ff))

    elif act == "applaud":
        v = view or view0
        tail = "_front" if v == "front" else ""
        name = (lambda n: n + tail) if v == "front" else (
            lambda n: _side(n, f0))
        morph(name("clap_open"), r)
        P.f += r
        for _ in range(count):
            shut = min(2, max(1, beat - 1))
            morph(name("clap_shut"), shut)
            morph(name("clap_open"), max(1, beat - shut), at=P.f + shut)
            P.f += shut + max(1, beat - shut)
        finish(_stand(f0, v))

    elif act in ("cross_arms", "salute"):
        v = view or view0
        ff = f0
        if act == "salute" and tgt is not None and turn and view is None:
            v, ff = "side", f
        base = "arms_crossed" if act == "cross_arms" else "salute"
        pose = base + "_front" if v == "front" else _side(base, ff)
        morph(pose, r)
        P.f += r
        if not stay:
            held(h)
            finish(_stand(ff, v))

    elif act in ("trip", "stumble"):
        ff = f0
        x_at = step.get("x")
        if act == "trip" and x_at is None and isinstance(
                step.get("prop"), str) and me is not None:
            p = target_xy(st, step["prop"])
            if p is not None:
                ff = 1 if p[0] >= me["x"] else -1
                # its leading foot reaches the thing as it pitches
                x_at = p[0] - ff * 0.35 * leg()
        if isinstance(x_at, (int, float)) and not isinstance(x_at, bool) \
                and me is not None and abs(x_at - me["x"]) > 0.03:
            ff = 1 if x_at > me["x"] else -1
            n = fr["frames_walk"] or _acting.tempo(max(6, int(math.ceil(
                abs(x_at - me["x"]) / (WALK_SPEED * me["scale"]) * 15))), A)
            P.add({"action": "walk_to", "who": who, "x": _r(x_at),
                   "frames": n})
            P.f += n
        elif x_at is not None and not (isinstance(x_at, (int, float))
                                       and not isinstance(x_at, bool)):
            problems.append(f"'x' must be a number, got {x_at!r}")
        if act == "trip":
            d = _acting.reach(leg(), A)
            parts = _share3(fr["frames_fall"])
            for pose, n, k in (("trip_pitch", parts[0], 0.35),
                               ("trip_catch", parts[1], 0.40),
                               ("trip_down", parts[2], 0.25)):
                morph(_side(pose, ff), n, dx=ff * k * d)
                P.f += n
            if step.get("then") == "up":
                held(h)
                morph(_stand(ff), b + 2)
                P.f += b + 2
        else:
            d = step.get("dx")
            d = _acting.reach(float(d) if isinstance(d, (int, float))
                              and not isinstance(d, bool)
                              else 0.6 * leg(), A)
            seq = [("wobble_fwd", 0.60), ("wobble_back", 0.10)]
            share = {1: (1.0,), 2: (0.75, 0.25)}
            wob = [seq[i % 2][0] for i in range(count)]
            w = share.get(count) or tuple(
                [0.6] + [0.4 / (count - 1)] * (count - 1))
            for i, pose in enumerate(wob):
                n = max(2, beat - (1 if i % 2 == 0 else 0))
                morph(_side(pose, ff), n, dx=ff * w[i] * d)
                P.f += n
            finish(_stand(ff))

    elif act == "double_take":
        away = -f
        morph(_side("glance", f), 3)
        P.f += 3
        wait(2)
        P.f += 2
        morph(_side("glance", away), 3)
        P.f += 3
        wait(beat)
        P.f += beat
        jolt = _acting.reach(0.15 * leg(), A)
        morph(_side("take_snap", f), 2, dx=-f * jolt)
        P.f += 2
        held(h)
        finish(_stand(f))

    elif act == "recoil":
        d = step.get("dx")
        d = _acting.reach(float(d) if isinstance(d, (int, float))
                          and not isinstance(d, bool) else 0.45 * leg(), A)
        morph(_side("recoil", f), 2, dx=-f * d)
        P.f += 2
        if not stay:
            held(h)
            finish(_stand(f))

    elif act == "spit_take":
        ff = f if turn else f0
        prop, spray = step.get("prop"), step.get("spray")
        if view0 == "front" or ff != f0:
            morph(_stand(ff), 3)
            P.f += 3
        if prop is not None:
            if not isinstance(prop, str):
                problems.append("'prop' must name the cup it sips from")
            else:
                sip = {"action": "drink", "who": who, "prop": prop,
                       "amount": 10, "frames_reach": r,
                       "frames_drink": fr["frames_drink"],
                       "frames_back": b, "id": f"{bid}_sip"}
                blk, probs, _ = M.expand(sip, st)
                problems += probs
                t0 = P.f
                for s in blk["do"]:
                    P.add({k: v for k, v in s.items() if k != "at"},
                          at=t0 + int(s.get("at", 0)))
                P.f = t0 + r + fr["frames_drink"] + b
        wait(beat)
        P.f += beat
        # the spray: the head goes forward and the drops fly
        morph(_side("spit_fwd", ff), 2)
        P.add({"action": "face", "who": who, "mouth_open": 1.0,
               "frames": 1}, at=P.f + 1)
        t = P.f + 2
        steps = 6
        if spray is not None and not isinstance(spray, str):
            problems.append("'spray' must name a spray prop")
            spray = None
        if isinstance(spray, str):
            mob = st.mob(spray)
            if mob is not None:
                if getattr(mob, "pam_type", None) != "spray":
                    problems.append(f"'{spray}' is not a spray prop")
                steps = int(getattr(mob, "pam_puffs", steps) or steps)
            elif world is not None and M._ptype(world, spray) not in (
                    None, "spray"):
                problems.append(f"'{spray}' is not a spray prop")
            field = "puff" if ff > 0 else "puff_left"
            other = "puff_left" if ff > 0 else "puff"
            if me is not None:
                here = st.posed(who, _side("spit_fwd", ff)) or me["joints"]
                hd = here["head"]
                mouth = (hd[0] + ff * 0.95 * me["head_r"],
                         hd[1] - 0.35 * me["head_r"])
                P.add({"action": "prop_transition", "prop": spray,
                       "attached": {"to": None, "x": _r(mouth[0]),
                                    "y": _r(mouth[1])},
                       "display": {field: 0, other: 0}}, at=t - 1)
            for i in range(1, steps + 2):
                P.add({"action": "prop_transition", "prop": spray,
                       "display": {field: i}}, at=t + i - 1)
        P.f = t + steps + 1
        P.add({"action": "face", "who": who, "mouth_open": 0.0,
               "frames": 2}, at=P.f)
        held(max(1, h // 2))
        finish(_stand(ff))

    off = _acting.face_off(A, who, look)
    if off:
        P.add(off, at=max(0, P.f - 2))
    block = {"action": "parallel", "id": bid, "do": P.do, "_macro": act}
    if "beat" in step:
        block["beat"] = step["beat"]
    return block, problems, {}


def _share3(total):
    """*total* frames over the three poses of a fall, at least one
    each."""
    total = max(3, int(total))
    a = total // 3
    return (a, a, total - 2 * a)
