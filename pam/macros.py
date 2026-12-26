"""
pam.macros — generic routines for using props (Phase C4a of
pam-characters-wardrobe-props_plan.tex).

A *macro* is a routine whose phases are worked out from where the
actors are, how big they are and how long their limbs are, and from
the sockets of the prop they use (``library/props/``,
``pam/props_library.py``).  It is played as the ordinary timed
``parallel`` block of primitives it stands for (``walk_to``, ``morph``,
``constrain``, ``release``, ``prop_transition``), so hand-written JSON
and ``fountain2pam.py`` cues can both use it, and the trace records only
primitives.  The wardrobe macros of Phase C2b (``put_on``,
``take_off``, ``hand_over``, in ``pam/wardrobe.py``) are the model.

The macros
----------
::

    {"action": "pick_up",  "who": "bob", "prop": "mug", "hand": "rwrist"}
    {"action": "place",    "who": "bob", "prop": "mug", "on": "desk"}
    {"action": "place",    "who": "bob", "prop": "mug", "x": 1.5}
    {"action": "give",     "who": "bob", "prop": "mug", "to": "alice"}
    {"action": "throw",    "who": "balak", "prop": "sandal",
     "to": "balaam", "socket": "head", "arc": 0.6, "spin": 720}
    {"action": "sit_on",   "who": "bob", "prop": "chair"}
    {"action": "stand_up", "who": "bob"}            (after a sit_on)
    {"action": "open",     "who": "bob", "prop": "box"}
    {"action": "close",    "who": "bob", "prop": "box"}
    {"action": "read",     "who": "bob", "prop": "book", "frames_read": 30}
    {"action": "drink",    "who": "bob", "prop": "mug", "amount": 30}
    {"action": "put_in",   "who": "bob", "prop": "apple", "into": "box"}
    {"action": "take_out", "who": "bob", "prop": "apple", "from": "box"}
    {"action": "fill",     "who": "bob", "prop": "mug", "from": "jug"}
    {"action": "empty",    "who": "bob", "prop": "mug", "into": "jug"}

Phase C4b adds riding, a control a hand presses and props that produce
props::

    {"action": "mount",    "who": "balaam", "on": "donkey"}
    {"action": "ride_to",  "who": "balaam", "x": 3.0}
    {"action": "dismount", "who": "balaam", "x": 2.5}
    {"action": "press",    "who": "balaam", "prop": "meter"}
    {"action": "produce",  "prop": "receipt", "from": "meter",
     "to": "balak", "socket": "head", "spin": 360}

``mount`` walks the rider to its mount and vaults it onto the mount's
``saddle`` socket, where a root lock with a target keeps its hips (id
``ride_<rider>``, on until ``dismount``); while it rides it counts as
seated, and leans along the mount's neck (``ride_lean``) for a place
ahead of it.  ``ride_to`` trots the mount; ``dismount`` drops the rider
to the floor it mounted from (``frames_vault``, ``frames_ride``).
``press`` puts the hand on the prop's ``control`` socket and moves the
prop to its next state (or ``to``).  ``produce`` brings a prop that
waits hidden in another out of its ``outlet`` socket, prints it to its
full length if it is a printout (``frames_out``), and, with ``to`` or
``x``, flies it there as a throw does.

Two of these names were already actions: ``pick_up`` (both hands to the
prop's surface, then ``carry_hold``) and ``stand_up`` (after
``sit_down``).  They keep their meaning.  A ``pick_up`` is this macro
only when the step uses one of its own keys (``hand``, ``grip``,
``from``, ``walk``, ``gait``, ``frames_walk``, ``frames_reach``, ``frames_move``,
``frames_back``); a ``stand_up`` is this macro only for a figure that
sat down with ``sit_on``.

Keys
----
``who``          the actor (a figure with hands: rig capability
                 ``hands``)
``prop``         the prop the macro uses
``hand``         the actor's hand: ``rwrist`` (default) or ``lwrist``
``grip``         (pick_up) the prop's socket taken in hand; default the
                 prop's ``grip`` role, else its center
``on``, ``socket``  (place) the prop it goes on and that prop's socket
                 (default its first ``surface``, else ``top``); without
                 ``on``, the floor at ``x`` (default: in front of the
                 actor)
``to``           (give) who takes it; ``to_hand`` which hand.
                 (throw) a character or a prop the thrown prop sticks
                 to, at ``socket`` (a character's default ``head``; a
                 prop's its first ``surface``); without ``to``, it
                 lands on the floor at ``x`` (and ``y``)
``arc``, ``spin``  (throw) how high the flight arcs above the straight
                 line (default from the distance) and how many degrees
                 the prop turns on the way (default 0)
``into``, ``from``  (put_in, take_out, fill, empty) the container
``amount``       (drink, fill) how much of the level, 0 to 100, is
                 drunk (default 30) or poured in (default: to the top)
``walk``         false: never walk to the prop (default: walk when it
                 is out of reach)
``gait``         (pick_up, place, give, sit_on, mount) "natural": that
                 walk takes planted, alternating steps (pam/gait.py);
                 default the ordinary walk
``frames_walk``, ``frames_reach``, ``frames_move``, ``frames_back``,
``frames_fly``, ``frames_read``, ``frames_drink``, ``frames_pour``
                 the lengths of the phases, in frames
``id``, ``beat`` as on any step

What every macro does
---------------------
1. *Approach*: when the place it reaches for is out of reach, the actor
   walks to where the hand that reaches has it in front of it
   (``walk_to``), facing it.
2. *Reach*: the actor takes the pose that brings the hand near the
   place's height: ``offer_r`` at the waist and above, then
   ``bend_reach_r`` (bent at the waist), ``bend_low_r`` (bent further,
   knees bent) and ``crouch_reach_r``, the first whose shoulder has the
   place within the arm's length (``_l`` for the left hand; each with
   ``_left`` when the actor faces left).  When even the crouch is not
   low enough, its hips go lower still and its feet stay on the floor
   (``constrain`` with ``"blend_in": "world"``), and a contact
   constraint (``joint_to_prop`` or ``joint_to_point``) puts the hand
   on the place.
3. *Move*: the prop changes attachment, state or display
   (``prop_transition``) while the hand is on it.
4. *Back*: the constraint is released and the actor returns to
   ``standing_side`` (``standing_side_left``), the prop in hand if it
   kept it.  A seated actor (after ``sit_on``) stays seated: it neither
   walks nor changes pose, and only its arm moves.

The positions are measured when the macro starts.  Without them (the
validator) they are left at 0, which changes nothing it checks.
"""
from __future__ import annotations

import math

from pam import props_library as _plib

MACROS = ("pick_up", "place", "give", "throw", "sit_on", "stand_up",
          "open", "close", "read", "drink", "put_in", "take_out", "fill",
          "empty", "mount", "ride_to", "dismount", "press", "produce",
          "climb",
          # (Phase C5a, pam/animal_macros.py) an animal's behaviors
          "lap", "bark", "growl", "scratch_ear", "hoof_over",
          # (Phase C5b, pam/sea_macros.py) how a sea creature gets about
          "swim_to", "jet_to", "crawl_to", "breathe",
          # (Phase C6b, pam/gesture_macros.py) gestures and comedy
          "point", "beckon", "applaud", "cross_arms", "salute",
          "trip", "stumble", "double_take", "recoil", "spit_take",
          # (Phase C6b, pam/teaching_macros.py) educational actions
          "write_on", "deal", "demonstrate", "mark",
          # (Phase C6b, pam/acting.py) a walk or a run with an "acting"
          # block; without one they are the actions they always were
          "walk_to", "run_to")
# the riding macros (Phase C4b): about a character, not a prop
RIDING = ("mount", "ride_to", "dismount")
# keys only the pick_up macro uses: a pick_up with none of them is the
# old two-handed action
PICK_UP_KEYS = ("hand", "grip", "from", "walk", "gait", "frames_walk",
                "frames_reach", "frames_move", "frames_back")
FRAME_KEYS = {"frames_reach": 8, "frames_move": 10, "frames_back": 8,
              "frames_fly": None, "frames_read": 30, "frames_drink": 12,
              "frames_pour": 15, "frames_walk": None, "frames_vault": 12,
              "frames_ride": None, "frames_out": 10,
              "frames_step": None, "frames_glide": None}
COMMON_KEYS = ("action", "who", "prop", "hand", "walk", "id", "beat",
               "_comment")
KEYS = {
    "pick_up":  ("grip", "from", "gait"),
    "place":    ("on", "socket", "x", "gait"),
    "give":     ("to", "to_hand", "gait"),
    "throw":    ("to", "socket", "x", "y", "arc", "spin"),
    "sit_on":   ("gait",),
    "stand_up": (),
    "open":     (),
    "close":    (),
    "read":     (),
    "drink":    ("amount",),
    "put_in":   ("into",),
    "take_out": ("from",),
    "fill":     ("from", "amount"),
    "empty":    ("into",),
    "mount":    ("on", "gait"),
    "ride_to":  ("x", "gait"),
    "dismount": ("x",),
    "press":    ("to",),
    "produce":  ("from", "to", "socket", "x", "y", "arc", "spin", "angle"),
    "climb":    ("to", "angle", "x", "gait", "backward", "glide"),
}
# the macros whose walk to the place can take planted steps
NATURAL_WALK = ("pick_up", "place", "give", "sit_on", "mount")
# the affordance each macro asks of its prop (and of its target)
AFFORDANCE = {"pick_up": "pick_up", "place": "place", "give": "give",
              "throw": "throw", "sit_on": "sit_on", "open": "open",
              "close": "close", "read": "read", "drink": "drink",
              "put_in": "place", "take_out": "pick_up", "fill": "fill",
              "empty": "empty", "press": "press", "climb": "climb"}
TARGET_AFFORDANCE = {"place": ("on", "place_on"),
                     "put_in": ("into", "put_in"),
                     "take_out": ("from", "take_out"),
                     "fill": ("from", "pour"),
                     "empty": ("into", "fill"),
                     "produce": ("from", "produce")}
# keys that name a character or a prop, and which (for the validator)
REFERENCES = {
    "give": {"to": "character"},
    "throw": {"to": "any"},
    "place": {"on": "prop"},
    "put_in": {"into": "prop"},
    "take_out": {"from": "prop"},
    "fill": {"from": "prop"},
    "empty": {"into": "prop"},
    "produce": {"from": "prop", "to": "any"},
    # (Phase C5a)
    "lap": {"prop": "prop"},
    "hoof_over": {"target": "character"},
    # (Phase C6b)
    "spit_take": {"spray": "prop"},
    "deal": {"deck": "prop", "to": "any"},
}
HAND_SOCKET = {"rwrist": "hand_r", "lwrist": "hand_l"}
WALK_SPEED = 2.2        # stage units a second, at scale 1
DRINK_TILT = 55.0       # degrees a cup tips to the lips
POUR_TILT = 70.0        # ... and a jug over a cup
SIP = 30                # level drunk by default
import os as _os
_DEBUG = bool(_os.environ.get("PAM_MACRO_DEBUG"))


def is_macro(step, seated=()):
    """True when *step* is one of these macros (see the module
    docstring for ``pick_up`` and ``stand_up``)."""
    if not isinstance(step, dict) or "_comment" in step \
            or "_hint" in step:
        return False
    act = step.get("action")
    if act not in MACROS:
        return False
    if act == "pick_up":
        return any(k in step for k in PICK_UP_KEYS)
    if act == "stand_up":
        return step.get("who") in seated
    if act in ("walk_to", "run_to"):
        return "acting" in step
    return True


def _r(v):
    return round(float(v), 4)


def _xy(p):
    return [_r(p[0]), _r(p[1])]


def _side(name, f):
    """A side pose for an actor facing *f* (+1 right, -1 left)."""
    return name if f > 0 else f"{name}_left"


def _rot(v, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (c * v[0] - s * v[1], s * v[0] + c * v[1])


class _Plan:
    """The block a macro builds, step by step on a frame cursor."""

    def __init__(self, bid):
        self.bid = bid
        self.do = []
        self.f = 0              # the frame the next phase starts on
        self.n = 0

    def add(self, step, at=None):
        s = dict(step)
        a = self.f if at is None else at
        if a:
            s["at"] = int(a)
        self.do.append(s)
        return s

    def cid(self, what):
        self.n += 1
        return f"{self.bid}.{what}"


class Stage:
    """Where things are on stage, for a macro that is about to play.
    The player makes one from its live figures and props; the validator
    has none (``None``).  ``world`` is the ``pam.prop_states.World``
    (who holds what, what state each prop is in)."""

    def __init__(self, get_fig=None, get_prop=None, world=None,
                 seated=None):
        self.get_fig = get_fig
        self.get_prop = get_prop
        self.world = world
        self.seated = seated if seated is not None else {}

    # ── figures ───────────────────────────────────────────────────────
    def fig(self, who):
        """A summary of figure *who* now, or None."""
        f = self.get_fig(who) if self.get_fig else None
        if f is None or not getattr(f, "dots", None):
            return None
        from pam import choreography as ch
        w = {j: (float(d.get_center()[0]), float(d.get_center()[1]))
             for j, d in f.dots.items()}
        import numpy as np
        wn = {j: np.array([p[0], p[1], 0.0]) for j, p in w.items()}
        arm = ch._length(wn, ch.ARMS["r"]) if "rwrist" in w else 0.5
        leg = ch._leg_length(wn) if "lankle" in w else 1.0
        sy = float(getattr(f, "_scale_sy", 1.0) or 1.0)
        head_r = float((getattr(f, "style", None) or {}).get(
            "head_radius", 0.28)) * sy
        if "head" in f.dots:
            head_r = float(f.dots["head"].width) / 2.0
        return {"joints": w, "facing": -1 if getattr(
                    f, "facing", "right") == "left" else 1,
                "x": float(f.offset[0]), "y": float(f.offset[1]),
                "ground": min(p[1] for p in w.values()),
                "arm": arm, "leg": leg, "scale": sy, "head_r": head_r,
                "fig": f}

    def posed(self, who, pose, x=None, dy=0.0):
        """World joints figure *who* would have in pose *pose* with its
        root at *x* (default: where it is), *dy* higher."""
        f = self.get_fig(who) if self.get_fig else None
        if f is None:
            return None
        from pam import choreography as ch
        from pam.actions import _lookup_pose
        import numpy as np
        off = np.array(f.offset, dtype=float)
        if x is not None:
            off[0] = float(x)
        off[1] += float(dy)
        w = ch._posed(f, _lookup_pose(pose, fig=f), off)
        return {j: (float(p[0]), float(p[1])) for j, p in w.items()}

    # ── props ─────────────────────────────────────────────────────────
    def mob(self, prop):
        return self.get_prop(prop) if self.get_prop else None

    def socket(self, prop, name):
        """World (x, y) of a socket of a prop now, or None (a named
        point the prop draws, a scroll's grip, comes first; then its
        description's sockets; see ``constraints.prop_point``)."""
        m = self.mob(prop)
        if m is None or not hasattr(m, "get_center"):
            return None
        from pam.constraints import prop_point
        p = prop_point(m, name or "center")
        return (float(p[0]), float(p[1]))

    def angle(self, prop):
        m = self.mob(prop)
        return float(getattr(m, "pam_angle", 0.0) or 0.0) if m else 0.0

    def fig_socket(self, who, name):
        """World (x, y) of a socket of figure *who*'s rig now, or None
        (a donkey's ``saddle``)."""
        f = self.get_fig(who) if self.get_fig else None
        if f is None or not getattr(f, "dots", None):
            return None
        from pam import rigs as _rigs
        try:
            x, y = _rigs.socket_xy(f, name)
        except (KeyError, TypeError):
            return None
        return (float(x), float(y))


# ── the world's books ────────────────────────────────────────────────

def _ptype(world, prop):
    if world is None or not isinstance(prop, str):
        return None
    return world.types.get(world.split(prop)[0])


def _attach(world, prop):
    """The prop's attachment in the books, or None when unknown."""
    if world is None or not isinstance(prop, str):
        return None
    base, part = world.split(prop)
    rec = world.props.get(base)
    if rec is None:
        return None
    if part is not None:
        return (rec.get("parts") or {}).get(part, {}).get("attached")
    return rec.get("attached")


def _holder(world, prop):
    """``(who, joint, socket)`` holding *prop*, or None."""
    att = _attach(world, prop)
    if att and att.get("kind") == "character" and att.get("mode") in (
            "held", None):
        return att.get("to"), att.get("joint"), att.get("socket")
    return None


def _hands_full(world, who):
    """The joints of *who* that hold a prop, by the books."""
    out = set()
    if world is None:
        return out
    for name, rec in world.props.items():
        atts = [rec.get("attached")] + [p.get("attached") for p in
                                        (rec.get("parts") or {}).values()]
        for a in atts:
            if a and a.get("kind") == "character" and a.get("to") == who \
                    and a.get("mode") in ("held", None) \
                    and not a.get("hidden"):
                if a.get("joint"):
                    out.add(a["joint"])
    return out


def _record(world, prop):
    if world is None or not isinstance(prop, str):
        return None
    return world.props.get(world.split(prop)[0])


def _level(world, prop):
    rec = _record(world, prop)
    d = (rec or {}).get("display") or {}
    v = d.get("level")
    return int(v) if isinstance(v, int) else None


def _state(world, prop):
    return (_record(world, prop) or {}).get("state")


# ── expansion ────────────────────────────────────────────────────────

def expand(step, stage=None):
    """``(block, problems, after)`` for a macro step: the timed parallel
    block it stands for, a list of problems (strings; errors), and what
    the books should note once it has played (``{"seated": (who, seat
    or None, dy)}``, or ``{}``)."""
    st = stage or Stage()
    from pam import gesture_macros as _gm
    if _gm.handles(step, st):
        # (Phase C6b) a gesture or a comedy routine
        return _gm.expand(step, st)
    from pam import teaching_macros as _tm
    if _tm.handles(step, st):
        # (Phase C6b) an educational action
        return _tm.expand(step, st)
    from pam import acting as _acting
    if _acting.is_acted(step):
        # (Phase C6b) a walk or a run with an "acting" block
        return _acting.expand_walk(step, st)
    from pam import sea_macros as _sm
    if _sm.handles(step, st):
        # (Phase C5b) a sea creature's locomotion, breath and voice
        return _sm.expand(step, st)
    from pam import animal_macros as _am
    if _am.handles(step, st):
        # (Phase C5a) an animal's behavior, or a macro done with a mouth
        # or a paw
        return _am.expand(step, st)
    world = st.world
    problems = []
    act = step.get("action")
    who, prop = step.get("who"), step.get("prop")
    allowed = set(COMMON_KEYS) | set(FRAME_KEYS) | set(KEYS.get(act, ()))
    for k in step:
        if k not in allowed and not str(k).startswith("_"):
            problems.append(f"'{act}' does not use '{k}'")
    if not isinstance(who, str) and act != "produce":
        problems.append(f"'{act}' needs 'who'")
    if act != "stand_up" and act not in RIDING and act != "climb" \
            and not isinstance(prop, str):
        problems.append(f"'{act}' needs 'prop'")
    hand = step.get("hand", "rwrist")
    if hand not in HAND_SOCKET:
        problems.append(f"'hand' must be rwrist or lwrist, got {hand!r}")
        hand = "rwrist"
    if "hand" not in step and act in ("pick_up", "take_out", "open",
                                      "close") and isinstance(who, str):
        # a hand that holds something already leaves the reaching to
        # the other one, when that one is free
        busy = _hands_full(world, who)
        if hand in busy:
            other = "lwrist" if hand == "rwrist" else "rwrist"
            if other not in busy:
                hand = other
    fr = {}
    for k, d in FRAME_KEYS.items():
        v = step.get(k, d)
        if v is None:
            fr[k] = None
            continue
        if isinstance(v, bool) or not isinstance(v, int) or v < 1:
            problems.append(f"'{k}' must be a whole number of frames, 1 "
                            f"or more, got {v!r}")
            v = d
        fr[k] = v
    walk_ok = step.get("walk", True)
    if not isinstance(walk_ok, bool):
        problems.append(f"'walk' must be true or false, got {walk_ok!r}")
        walk_ok = True
    # the walk to the place: the ordinary one, or planted steps
    # (pam/gait.py) for a macro that takes "gait": "natural"
    stride = {}
    if act in NATURAL_WALK and step.get("gait") is not None:
        if step["gait"] == "natural":
            stride = {"gait": "natural"}
        else:
            problems.append(f"'gait' must be \"natural\" for '{act}', "
                            f"got {step['gait']!r}")
    bid = step.get("id") or (f"{act}_{who}" if who else act) \
        + (f"_{prop}" if prop else "")
    bid = str(bid).replace(".", "_")
    P = _Plan(bid)
    ptype = _ptype(world, prop)

    # the affordances
    aff = AFFORDANCE.get(act)
    if aff and isinstance(prop, str) and (world is None
                                          or prop in world.types
                                          or world.split(prop)[0]
                                          in world.types):
        if ptype is not None and not _plib.affords(ptype, aff):
            what = _plib.AFFORDANCES[aff][1]
            problems.append(
                f"'{prop}' (a {ptype}) cannot be {what}: its description "
                f"does not list '{aff}' (it affords: "
                f"{', '.join(_plib.affordances(ptype)) or 'nothing'})"
                + ("" if _plib.describe(ptype) else
                   "; a prop type with no description in library/props/ "
                   "affords only " + ", ".join(_plib.RIGID)))
    tkey = TARGET_AFFORDANCE.get(act)
    if tkey:
        key, taff = tkey
        tgt = step.get(key)
        ttype = _ptype(world, tgt)
        if isinstance(tgt, str) and ttype is not None \
                and not _plib.affords(ttype, taff):
            what = {"place_on": "something put on it",
                    "put_in": "something put in it",
                    "take_out": "something taken out of it",
                    "pour": "poured from", "fill": "filled",
                    "produce": "made to produce a prop"}[taff]
            problems.append(
                f"'{tgt}' (a {ttype}) cannot be {what}: its description "
                f"does not list '{taff}'" if taff in ("pour", "fill",
                                                      "produce")
                else f"'{tgt}' (a {ttype}) cannot have {what}: its "
                f"description does not list '{taff}'")

    seated = st.seated.get(who) if isinstance(who, str) else None
    me = st.fig(who) if isinstance(who, str) else None
    after = {}

    # ── shared phases ──────────────────────────────────────────────────
    def face_toward(x):
        if me is None:
            return 1
        cx = sum(me["joints"][j][0] for j in ("lhip", "rhip")) / 2 \
            if "lhip" in me["joints"] else me["x"]
        if abs(x - cx) < 1e-3:
            return me["facing"]
        return 1 if x > cx else -1

    REACH = ("offer_r", "bend_reach_r", "bend_low_r", "crouch_reach_r")
    low = {"dy": 0.0}           # how far the reach lowered the hips

    def reach_pose(target, f, at_x=None):
        """The pose that brings the hand near *target*, the root x it is
        taken at, and how far the hips go down besides: the first of
        ``REACH``, from the one its height asks for, whose shoulder has
        *target* within the arm's length once its hand is level with
        it; else the deepest, lowered until it does (its feet are kept
        on the floor, and the knees fold)."""
        if me is None:
            return _side("offer_r", f), None, 0.0
        j = me["joints"]
        hip = (j["lhip"][1] + j["rhip"][1]) / 2
        knee = (j["lknee"][1] + j["rknee"][1]) / 2
        y = target[1]
        first = 0 if y >= hip - 0.15 * me["leg"] else (
            1 if y >= knee else 2)
        sh = "rshoulder" if hand == "rwrist" else "lshoulder"
        pick = None
        reach = 0.92 * me["arm"]
        for name in REACH[first:]:
            if hand == "lwrist" and name != "offer_r":
                name = name[:-2] + "_l"
            pose = _side(name, f)
            here = st.posed(who, pose)
            if here is None or hand not in here:
                return pose, None, 0.0
            x_need = me["x"] + (target[0] - here[hand][0]) \
                if at_x is None else at_x
            s = here.get(sh, here[hand])
            hx = abs(s[0] + x_need - me["x"] - target[0])
            v = s[1] - target[1]
            d = math.hypot(hx, v)
            dy = 0.0
            if d > reach and hx < reach and v > 0:
                dy = math.sqrt(reach * reach - hx * hx) - v
                hips = (here["lhip"][1] + here["rhip"][1]) / 2
                dy = max(dy, -(hips - me["ground"] - 0.12 * me["leg"]))
            pick = (pose, x_need, dy)
            if _DEBUG:
                print(f"macros: {who} {pose} x_need={x_need:.3f} "
                      f"shoulder-target={d:.3f} arm={me['arm']:.3f} "
                      f"dy={dy:.3f} target={target}")
            if d <= 0.97 * me["arm"]:
                return pose, x_need, 0.0
        return pick

    def approach(target, f=None):
        """Walk (if need be) to where *hand* has *target* in front of
        it, then take the reach pose; returns (facing, frames used)."""
        if f is None:
            f = face_toward(target[0]) if target else 1
        if _riding(seated) and me is not None and target is not None:
            # a rider leans forward along its mount's neck for a place
            # ahead that is out of reach from the saddle (Phase C4b)
            fc = seated[3]
            sh = me["joints"].get("rshoulder" if hand == "rwrist"
                                  else "lshoulder")
            if sh and (target[0] - sh[0]) * fc > 0 and math.hypot(
                    target[0] - sh[0], target[1] - sh[1]) \
                    > 0.9 * me["arm"]:
                P.add({"action": "morph", "who": who,
                       "pose": _side("ride_lean", fc),
                       "frames": fr["frames_reach"]}, at=P.f)
                low["lean"] = fc
            return fc, 0
        if seated or me is None or target is None:
            return f, 0
        pose, x_need, dy = reach_pose(target, f)
        if x_need is None:
            x_need = me["x"]
        dx = x_need - me["x"]
        far = abs(dx) > 0.35 * me["arm"]
        forward = dx * f > 0
        used = 0
        if walk_ok and (far and (forward or abs(dx) > 0.9 * me["arm"])):
            n = fr["frames_walk"] or max(
                6, int(math.ceil(abs(dx) / (WALK_SPEED * me["scale"])
                                 * 15)))
            P.add({"action": "walk_to", "who": who, "x": _r(x_need),
                   "frames": n, **stride})
            used = n
        else:
            # it reaches from where it stands
            x_need = me["x"]
            pose, _, dy = reach_pose(target, f, at_x=x_need)
        mv = {"action": "morph", "who": who, "pose": pose,
              "frames": fr["frames_reach"]}
        if dy < -1e-3:
            # lower than the pose goes: the hips go down and the feet
            # stay on the floor
            mv["dy"] = _r(dy)
            low["dy"] = dy
            sat = st.posed(who, pose, x=x_need, dy=dy)
            for jn in ("lankle", "rankle"):
                if sat and jn in sat:
                    P.add({"action": "constrain", "id": P.cid(jn),
                           "type": "joint_to_point", "who": who,
                           "joint": jn, "point": [_r(sat[jn][0]),
                                                  _r(me["ground"])],
                           "blend": fr["frames_reach"],
                           "blend_in": "world", "bend": "up"}, at=P.f + used)
        P.add(mv, at=P.f + used)
        return f, used

    def back(f, at):
        """Release the hand and stand again."""
        if low.get("lean"):
            P.add({"action": "morph", "who": who,
                   "pose": _side(RIDE_POSE, low["lean"]),
                   "frames": fr["frames_back"]}, at=at)
        if not seated:
            mv = {"action": "morph", "who": who,
                  "pose": _side("standing_side", f),
                  "frames": fr["frames_back"]}
            if low["dy"]:
                mv["dy"] = _r(-low["dy"])
                for jn in ("lankle", "rankle"):
                    P.add({"action": "release", "id": f"{bid}.{jn}"},
                          at=at)
            P.add(mv, at=at)

    def rest_point():
        if me is None:
            return [0.0, 0.0]
        return _xy(me["joints"].get(hand, (0.0, 0.0)))

    def hold_in_hand(gname=None):
        att = {"to": who, "socket": HAND_SOCKET[hand]}
        if gname and gname != "center":
            att["grip"] = gname
        return att

    def grip_of(p, override=None):
        g = override or _plib.first_role(_ptype(world, p), "grip")
        return g or "center"

    def needs_holding(p):
        h = _holder(world, p)
        if world is not None and _record(world, p) is not None \
                and (h is None or h[0] != who):
            problems.append(f"'{who}' is not holding '{p}'"
                            + (f" ({h[0]} is)" if h else ""))
            return None
        return h

    # ── the macros ─────────────────────────────────────────────────────
    r, m, b = fr["frames_reach"], fr["frames_move"], fr["frames_back"]
    if act == "pick_up" or act == "take_out":
        src = step.get("from") if act == "take_out" else None
        h = _holder(world, prop)
        if h is not None:
            problems.append(f"'{prop}' is already held by '{h[0]}'"
                            + ("; use 'give'" if h[0] != who else ""))
        att = _attach(world, prop)
        if act == "take_out":
            if not isinstance(src, str):
                problems.append("'take_out' needs 'from': the container")
            elif att is not None and not (att.get("to") == src
                                          and att.get("mode") == "in"):
                problems.append(f"'{prop}' is not in '{src}'")
            if isinstance(src, str) and _plib.open_states(
                    _ptype(world, src)) and _state(world, src) == \
                    _plib.open_states(_ptype(world, src))[1]:
                problems.append(f"'{src}' is closed; open it first")
        gname = grip_of(prop, step.get("grip"))
        if step.get("grip") is not None and not _plib.has_socket(
                ptype, step["grip"]):
            problems.append(f"'{prop}' has no socket "
                            f"{step['grip']!r} to grip (its sockets: "
                            f"{', '.join(_plib.sockets(ptype))})")
        target = st.socket(prop, gname)
        if act == "take_out" and isinstance(src, str):
            o = _plib.first_role(_ptype(world, src), "opening")
            target = st.socket(src, o) or target
        f, used = approach(target)
        P.f += used
        if act == "take_out":
            P.add({"action": "constrain", "id": P.cid("reach"),
                   "type": "joint_to_point", "who": who, "joint": hand,
                   "point": _xy(target) if target else [0.0, 0.0],
                   "blend": r})
        else:
            P.add({"action": "constrain", "id": P.cid("reach"),
                   "type": "joint_to_prop", "who": who, "joint": hand,
                   "prop": prop, "point": gname, "blend": r})
        P.add({"action": "prop_transition", "prop": prop,
               "attached": hold_in_hand(gname), "frames": m},
              at=P.f + r)
        P.add({"action": "release", "id": f"{bid}.reach"}, at=P.f + r + m)
        back(f, P.f + r + m)
    elif act in ("place", "put_in"):
        h = needs_holding(prop)
        if h is not None and h[1] in HAND_SOCKET:
            hand = h[1]
        tgt_name = step.get("on") if act == "place" else step.get("into")
        if act == "put_in" and not isinstance(tgt_name, str):
            problems.append("'put_in' needs 'into': the container")
        ttype = _ptype(world, tgt_name)
        if act == "put_in":
            if isinstance(tgt_name, str) and _plib.open_states(ttype) \
                    and _state(world, tgt_name) == \
                    _plib.open_states(ttype)[1]:
                problems.append(f"'{tgt_name}' is closed; open it first")
            sock = _plib.first_role(ttype, "inside", "center")
            reach_at = st.socket(tgt_name, _plib.first_role(
                ttype, "opening", "top"))
            cont = _plib.container(ttype) or {}
            att = {"to": tgt_name, "socket": sock, "mode": "in"}
            if cont.get("hides_contents"):
                att["hidden"] = True
            hand_at = reach_at
        else:
            sock = step.get("socket")
            if isinstance(tgt_name, str):
                if sock is None:
                    sock = _plib.first_role(ttype, "surface", "top")
                elif not _plib.has_socket(ttype, sock):
                    problems.append(
                        f"'{tgt_name}' has no socket {sock!r} (its "
                        f"sockets: {', '.join(_plib.sockets(ttype))})")
                att = {"to": tgt_name, "socket": sock, "grip": "bottom",
                       "mode": "on"}
                spot = st.socket(tgt_name, sock)
            else:
                if sock is not None:
                    problems.append("'socket' needs 'on'")
                x = step.get("x")
                if x is None and me is not None:
                    x = me["x"] + me["facing"] * 0.6 * me["arm"]
                if x is not None and not isinstance(x, (int, float)):
                    problems.append(f"'x' must be a number, got {x!r}")
                    x = None
                g = me["ground"] if me is not None else -2.6
                att = {"to": None, "x": _r(x or 0.0), "y": _r(g),
                       "grip": "bottom"}
                spot = (float(x or 0.0), g)
            hand_at = None
            if spot is not None:
                g = st.socket(prop, grip_of(prop))
                bot = st.socket(prop, "bottom")
                if g is not None and bot is not None:
                    hand_at = (spot[0] + g[0] - bot[0],
                               spot[1] + g[1] - bot[1])
                else:
                    hand_at = spot
        f, used = approach(hand_at)
        P.f += used
        P.add({"action": "constrain", "id": P.cid("reach"),
               "type": "joint_to_point", "who": who, "joint": hand,
               "point": _xy(hand_at) if hand_at else [0.0, 0.0],
               "blend": r})
        P.add({"action": "prop_transition", "prop": prop, "attached": att,
               "frames": m}, at=P.f + r)
        P.add({"action": "release", "id": f"{bid}.reach"}, at=P.f + r + m)
        back(f, P.f + r + m)
    elif act == "give":
        h = needs_holding(prop)
        if h is not None and h[1] in HAND_SOCKET:
            hand = h[1]
        taker = step.get("to")
        if not isinstance(taker, str):
            problems.append("'give' needs 'to': who takes it")
            taker = who
        th = step.get("to_hand")
        them = st.fig(taker) if taker != who else None
        if th is None:
            th = "lwrist"
            if me is not None and them is not None:
                a = me["joints"].get(hand)
                cand = [(j, them["joints"][j]) for j in HAND_SOCKET
                        if j in them["joints"]]
                if a is not None and cand:
                    th = min(cand, key=lambda c: math.hypot(
                        c[1][0] - a[0], c[1][1] - a[1]))[0]
        elif th not in HAND_SOCKET:
            problems.append(f"'to_hand' must be rwrist or lwrist, got "
                            f"{th!r}")
            th = "lwrist"
        a = me["joints"].get(hand) if me else None
        c = them["joints"].get(th) if them else None
        meet = (0.0, 0.0)
        if me is not None and them is not None:
            # where the hands meet: below the lower shoulder, each hand
            # coming as far as it comfortably can; the giver walks up
            # to the taker when they stand too far apart
            shg = me["joints"]["rshoulder" if hand == "rwrist"
                               else "lshoulder"]
            sht = them["joints"]["rshoulder" if th == "rwrist"
                                 else "lshoulder"]
            my = max(min(shg[1], sht[1]) - 0.35 * min(me["arm"],
                                                       them["arm"]),
                     shg[1] - 0.85 * me["arm"], sht[1] - 0.85 * them["arm"])

            def across(s, arm):
                v = s[1] - my
                return 0.85 * math.sqrt(max(0.0, arm * arm - v * v))
            hg, ht = across(shg, me["arm"]), across(sht, them["arm"])
            f = 1 if sht[0] >= shg[0] else -1
            gap = abs(sht[0] - shg[0])
            want = hg + ht
            x_g = me["x"]
            if walk_ok and gap > want + 0.05:
                step_x = f * (gap - want)
                x_g = me["x"] + step_x
                n = fr["frames_walk"] or max(6, int(math.ceil(
                    abs(step_x) / (WALK_SPEED * me["scale"]) * 15)))
                P.add({"action": "walk_to", "who": who, "x": _r(x_g),
                       "frames": n, **stride})
                P.f = n
                shg = (shg[0] + step_x, shg[1])
                gap = want
            meet = (shg[0] + f * gap * hg / max(1e-6, hg + ht), my)
        gname = grip_of(prop)
        t0 = P.f
        sg = -1 if (them and me and them["x"] < me["x"]) else 1
        P.add({"action": "constrain", "id": P.cid("give"),
               "type": "joint_to_point", "who": who, "joint": hand,
               "point": [_r(meet[0] - sg * 0.04), _r(meet[1])],
               "blend": r}, at=t0)
        P.add({"action": "constrain", "id": P.cid("take"),
               "type": "joint_to_point", "who": taker, "joint": th,
               "point": [_r(meet[0] + sg * 0.04), _r(meet[1])],
               "blend": r}, at=t0)
        att = {"to": taker, "socket": HAND_SOCKET[th]}
        if gname != "center":
            att["grip"] = gname
        P.add({"action": "prop_transition", "prop": prop, "attached": att,
               "frames": m}, at=t0 + r)
        P.add({"action": "release", "id": f"{bid}.give"}, at=t0 + r + m)
        P.add({"action": "release", "id": f"{bid}.take"}, at=t0 + r + m)
        back_at = t0 + r + m
        if me is not None and not seated:
            # the giver's hand goes back as the giver stands again; the
            # taker brings what it took to its side
            P.add({"action": "morph", "who": who,
                   "pose": _side("standing_side", sg), "frames": b},
                  at=back_at)
        else:
            P.add({"action": "constrain", "id": P.cid("back"),
                   "type": "joint_to_point", "who": who, "joint": hand,
                   "point": rest_point(), "blend": b}, at=back_at)
            P.add({"action": "release", "id": f"{bid}.back"},
                  at=back_at + b)
        P.add({"action": "constrain", "id": P.cid("back2"),
               "type": "joint_to_point", "who": taker, "joint": th,
               "point": _xy(c) if c is not None else [0.0, 0.0],
               "blend": b}, at=back_at)
        P.add({"action": "release", "id": f"{bid}.back2"}, at=back_at + b)
    elif act == "throw":
        h = needs_holding(prop)
        if h is not None and h[1] in HAND_SOCKET:
            hand = h[1]
        tgt = step.get("to")
        sock = step.get("socket")
        tkind = world.kind(tgt) if (world is not None
                                    and isinstance(tgt, str)) else None
        if isinstance(tgt, str) and world is not None and tkind is None:
            problems.append(f"'to': '{tgt}' is not a known character or "
                            f"prop at this step")
        land = None
        if isinstance(tgt, str):
            if tkind == "character" or (tkind is None and world is None):
                sock = sock or "head"
                att = {"to": tgt, "socket": sock, "mode": "on"}
                tf = st.fig(tgt)
                if tf is not None:
                    from pam import rigs as _rigs
                    try:
                        land = _rigs.socket_xy(tf["fig"], sock)
                    except KeyError:
                        land = None
            else:
                tt = _ptype(world, tgt)
                sock = sock or _plib.first_role(tt, "surface", "top")
                att = {"to": tgt, "socket": sock, "mode": "on"}
                land = st.socket(tgt, sock)
        else:
            if sock is not None:
                problems.append("'socket' needs 'to'")
            x = step.get("x")
            if x is None and me is not None:
                x = me["x"] + me["facing"] * 2.5
            g = step.get("y", me["ground"] if me is not None else -2.6)
            att = {"to": None, "x": _r(x or 0.0), "y": _r(g),
                   "grip": "bottom"}
            land = (float(x or 0.0), float(g))
        f = face_toward(land[0]) if land else (me["facing"] if me else 1)
        dist = math.hypot(land[0] - me["joints"][hand][0],
                          land[1] - me["joints"][hand][1]) \
            if (land and me and hand in me["joints"]) else 2.0
        arc = step.get("arc", round(0.15 * dist + 0.25, 3))
        spin = step.get("spin", 0)
        for k, v in (("arc", arc), ("spin", spin)):
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                problems.append(f"'{k}' must be a number, got {v!r}")
        fly = fr["frames_fly"] or max(6, int(round(dist / 4.5 * 15)))
        sh = me["joints"].get("rshoulder" if hand == "rwrist"
                              else "lshoulder") if me else None
        arm = me["arm"] if me else 1.0
        wind = (sh[0] - f * 0.35 * arm, sh[1] + 0.55 * arm) if sh \
            else (0.0, 0.0)
        rel = (sh[0] + f * 0.8 * arm, sh[1] + 0.35 * arm) if sh \
            else (0.0, 0.0)
        if not seated:
            P.add({"action": "morph", "who": who,
                   "pose": _side("standing_side", f), "frames": r})
        P.add({"action": "constrain", "id": P.cid("wind"),
               "type": "joint_to_point", "who": who, "joint": hand,
               "point": _xy(wind), "blend": r})
        swing = 3
        P.add({"action": "constrain", "id": P.cid("swing"),
               "type": "joint_to_point", "who": who, "joint": hand,
               "point": _xy(rel), "blend": swing}, at=r)
        P.add({"action": "release", "id": f"{bid}.wind"}, at=r)
        move = {"action": "prop_transition", "prop": prop, "attached": att,
                "frames": fly, "rate": "linear"}
        if isinstance(arc, (int, float)) and not isinstance(arc, bool):
            move["arc"] = _r(arc)
        if spin:
            move["spin"] = spin
        P.add(move, at=r + swing)
        P.add({"action": "release", "id": f"{bid}.swing"},
              at=r + swing + 2)
        back(f, r + swing + 2)
    elif act == "sit_on":
        if seated:
            problems.append(f"'{who}' is already sitting on '{seated[0]}'")
        seat_s = _plib.first_role(ptype, "seat")
        seat = st.socket(prop, seat_s) if seat_s else None
        fc = _plib.facing(ptype)
        mob = st.mob(prop)
        if mob is not None and getattr(mob, "pam_mirrored", False):
            fc = -fc
        pose = _side("sit_side", fc)
        dy, x_sit = 0.0, (me["x"] if me else 0.0)
        if seat is not None and me is not None:
            sat = st.posed(who, pose)
            hips = ((sat["lhip"][0] + sat["rhip"][0]) / 2,
                    (sat["lhip"][1] + sat["rhip"][1]) / 2)
            pad = 0.06 * me["scale"]
            x_sit = me["x"] + (seat[0] - hips[0])
            dy = seat[1] + pad - hips[1]
        used = 0
        if me is not None and walk_ok and abs(x_sit - me["x"]) > 0.05:
            n = fr["frames_walk"] or max(6, int(math.ceil(
                abs(x_sit - me["x"]) / (WALK_SPEED * me["scale"]) * 15)))
            P.add({"action": "walk_to", "who": who, "x": _r(x_sit),
                   "frames": n, **stride})
            used = n
        P.add({"action": "morph", "who": who, "pose": pose,
               "frames": m, "dy": _r(dy)}, at=used)
        if me is not None and dy < -0.01:
            # a seat lower than the pose's: the feet stay on the floor
            # and the knees come up (the solver bends them)
            sat = st.posed(who, pose, x=x_sit, dy=dy)
            for j in ("lankle", "rankle"):
                if sat and j in sat:
                    P.add({"action": "constrain", "id": P.cid(j),
                           "type": "joint_to_point", "who": who,
                           "joint": j, "point": [_r(sat[j][0]),
                                                 _r(me["ground"])],
                           "blend": m, "blend_in": "world", "bend": "up"}, at=used)
                    P.add({"action": "release", "id": f"{bid}.{j}"},
                          at=used + m)
        after["seated"] = (who, prop, _r(dy), fc)
    elif act == "stand_up":
        if not seated:
            problems.append(f"'{who}' is not sitting on anything "
                            f"(sit_on)")
            seated = (None, None, 0.0, 1)
        if _riding(seated):
            problems.append(f"'{who}' is riding '{seated[1]}': use "
                            f"'dismount'")
            return {"action": "parallel", "id": bid, "do": [],
                    "_macro": act}, problems, after
        _, chair, dy, fc = seated[:4]
        P.add({"action": "morph", "who": who,
               "pose": _side("standing_side", fc), "frames": m,
               "dy": _r(-float(dy or 0.0))})
        after["seated"] = (who, None, 0.0, fc)
    elif act in ("open", "close"):
        states = _plib.open_states(ptype)
        to = None
        if states is None:
            if ptype is not None:
                problems.append(f"'{prop}' (a {ptype}) does not open or "
                                f"close")
        else:
            to = states[0] if act == "open" else states[1]
            if _state(world, prop) == to:
                problems.append(f"'{prop}' is already {to}")
        held = _holder(world, prop)
        mv = {"action": "prop_transition", "prop": prop}
        if to:
            mv["to"] = to
        if held is not None and held[0] == who:
            P.add({**mv, "frames": m})
        else:
            hs = _plib.first_role(ptype, "handle", "center")
            target = st.socket(prop, hs)
            # the hand stays on the handle as it swings: stand where the
            # end of its way farther from the actor is in reach (the
            # nearer end is then nearer the shoulder too)
            mob = st.mob(prop)
            at = getattr(mob, "pam_point_at", None)
            if callable(at) and target is not None and to \
                    and me is not None:
                end = at(hs, 1.0 if to == states[0] else 0.0)
                if end is not None and abs(end[0] - me["x"]) > abs(
                        target[0] - me["x"]):
                    target = end
            f, used = approach(target)
            P.f += used
            P.add({"action": "constrain", "id": P.cid("reach"),
                   "type": "joint_to_prop", "who": who, "joint": hand,
                   "prop": prop, "point": hs, "blend": r})
            P.add({**mv, "frames": m}, at=P.f + r)
            P.add({"action": "release", "id": f"{bid}.reach"},
                  at=P.f + r + m)
            back(f, P.f + r + m)
    elif act == "read" and is_posted(world, prop):
        _read_posted(step, st, P, problems, me, seated, fr, prop, bid)
    elif act == "read":
        h = needs_holding(prop)
        if h is not None and h[1] in HAND_SOCKET:
            hand = h[1]
        states = _plib.open_states(ptype)
        f = me["facing"] if me else 1
        t = 0
        if states and _state(world, prop) not in (None, states[0]) \
                and not (ptype == "scroll" and _state(world, prop)
                         in ("edited", "trailing")):
            P.add({"action": "prop_transition", "prop": prop,
                   "to": states[0], "frames": 6})
        if me is not None:
            hd = me["joints"]["head"]
            spot = (hd[0] + f * 0.55 * me["arm"],
                    hd[1] - 0.25 * me["arm"])
        else:
            spot = (0.0, 0.0)
        P.add({"action": "constrain", "id": P.cid("raise"),
               "type": "joint_to_point", "who": who, "joint": hand,
               "point": _xy(spot), "blend": r}, at=t)
        if not seated:
            P.add({"action": "morph", "who": who,
                   "pose": _side("look_down", f), "frames": r}, at=t)
        hold = fr["frames_read"]
        P.add({"action": "constrain", "id": P.cid("lower"),
               "type": "joint_to_point", "who": who, "joint": hand,
               "point": rest_point(), "blend": b}, at=t + r + hold)
        P.add({"action": "release", "id": f"{bid}.raise"},
              at=t + r + hold)
        P.add({"action": "release", "id": f"{bid}.lower"},
              at=t + r + hold + b)
        back(f, t + r + hold)
    elif act == "drink":
        h = needs_holding(prop)
        if h is not None and h[1] in HAND_SOCKET:
            hand = h[1]
        lv = _level(world, prop)
        amount = step.get("amount", SIP)
        if isinstance(amount, bool) or not isinstance(amount, int) \
                or not 0 < amount <= 100:
            problems.append(f"'amount' must be a whole number from 1 to "
                            f"100, got {amount!r}")
            amount = SIP
        if lv is not None and lv <= 0:
            problems.append(f"'{prop}' is empty")
        f = me["facing"] if me else 1
        tilt = f * DRINK_TILT
        lip = _plib.first_role(ptype, "lip", "top")
        gname = grip_of(prop)
        if me is not None:
            from pam import rigs as _rigs
            try:
                mouth = _rigs.socket_xy(me["fig"], "mouth")
            except KeyError:
                mouth = me["joints"]["head"]
            # the lips: on the front of the head, a little low, so
            # that the cup is in front of the face and not behind it
            mouth = (mouth[0] + f * 1.05 * me["head_r"],
                     mouth[1] - 0.45 * me["head_r"])
            gp, lp = st.socket(prop, gname), st.socket(prop, lip)
            if gp is not None and lp is not None:
                v = _rot((lp[0] - gp[0], lp[1] - gp[1]),
                         tilt - st.angle(prop))
                spot = (mouth[0] - v[0], mouth[1] - v[1])
            else:
                spot = mouth
        else:
            spot = (0.0, 0.0)
        hold = hold_in_hand(gname)
        sip = fr["frames_drink"]
        P.add({"action": "constrain", "id": P.cid("raise"),
               "type": "joint_to_point", "who": who, "joint": hand,
               "point": _xy(spot), "blend": r})
        P.add({"action": "prop_transition", "prop": prop,
               "attached": {**hold, "angle": _r(tilt)}, "frames": r})
        left = max(0, (lv if lv is not None else 100) - amount)
        P.add({"action": "prop_transition", "prop": prop,
               "display": {"level": left},
               **({"to": "empty"} if left == 0
                  and _state(world, prop) != "empty" else {}),
               "frames": sip}, at=r)
        P.add({"action": "prop_transition", "prop": prop,
               "attached": {**hold, "angle": 0.0}, "frames": b},
              at=r + sip)
        P.add({"action": "constrain", "id": P.cid("lower"),
               "type": "joint_to_point", "who": who, "joint": hand,
               "point": rest_point(), "blend": b}, at=r + sip)
        P.add({"action": "release", "id": f"{bid}.raise"}, at=r + sip)
        P.add({"action": "release", "id": f"{bid}.lower"},
              at=r + sip + b)
    elif act in ("fill", "empty"):
        # fill: pour from the jug *from* (held) into *prop*;
        # empty: pour *prop* (held) out, into *into* or onto the floor
        if act == "fill":
            src, dst = step.get("from"), prop
            if not isinstance(src, str):
                problems.append("'fill' needs 'from': what it is filled "
                                "from (held by the actor)")
        else:
            src, dst = prop, step.get("into")
        h = needs_holding(src) if isinstance(src, str) else None
        stype, dtype = _ptype(world, src), _ptype(world, dst)
        cap_s = float((_plib.container(stype) or {}).get("capacity", 1))
        cap_d = float((_plib.container(dtype) or {}).get("capacity", 1))
        ls = _level(world, src)
        ld = _level(world, dst) if isinstance(dst, str) else None
        if ls is not None and ls <= 0:
            problems.append(f"'{src}' is empty")
        if act == "fill":
            room = 100 - (ld or 0)
            amount = step.get("amount", room)
            if isinstance(amount, bool) or not isinstance(amount, int) \
                    or not 0 < amount <= 100:
                problems.append(f"'amount' must be a whole number from 1 "
                                f"to 100, got {amount!r}")
                amount = room
            amount = min(amount, room)
            if ld is not None and room <= 0:
                problems.append(f"'{dst}' is full")
            take = int(math.ceil(amount * cap_d / cap_s))
            if ls is not None and take > ls:
                problems.append(f"'{src}' holds too little to fill "
                                f"'{dst}' by {amount}")
                take = ls
                amount = int(ls * cap_s / cap_d)
            new_s, new_d = max(0, (ls or 100) - take), \
                min(100, (ld or 0) + amount)
        else:
            new_s = 0
            new_d = None
            if isinstance(dst, str):
                new_d = min(100, (ld or 0) + int(round(
                    (ls or 0) * cap_s / cap_d)))
        f = me["facing"] if me else 1
        spout = _plib.first_role(stype, "spout",
                                 _plib.first_role(stype, "lip", "top"))
        gname = grip_of(src) if isinstance(src, str) else "center"
        gp, sp = st.socket(src, gname), st.socket(src, spout)
        sgn = -1.0 if (gp and sp and sp[0] > gp[0]) else 1.0
        if gp is None:
            sgn = -float(f)
        tilt = sgn * POUR_TILT
        if isinstance(dst, str):
            o = st.socket(dst, _plib.first_role(dtype, "opening", "top"))
            mouth = (o[0], o[1] + 0.05) if o else None
        elif me is not None:
            mouth = (me["joints"][hand][0] + f * 0.15,
                     me["joints"][hand][1])
        else:
            mouth = None
        if mouth is not None and gp is not None and sp is not None:
            v = _rot((sp[0] - gp[0], sp[1] - gp[1]),
                     tilt - st.angle(src))
            spot = (mouth[0] - v[0], mouth[1] - v[1])
        else:
            spot = mouth or (0.0, 0.0)
        hold = hold_in_hand(gname)
        if h is not None:
            hold = {"to": who, "socket": h[2] or HAND_SOCKET[hand]}
            if gname != "center":
                hold["grip"] = gname
        pour = fr["frames_pour"]
        hand_j = hand
        if h is not None and h[1] in HAND_SOCKET:
            hand_j = h[1]
            hold["socket"] = HAND_SOCKET[hand_j]
        if isinstance(dst, str) and not seated and me is not None:
            f2, used = approach(spot)
            P.f += used
        P.add({"action": "constrain", "id": P.cid("raise"),
               "type": "joint_to_point", "who": who, "joint": hand_j,
               "point": _xy(spot), "blend": r}, at=P.f)
        P.add({"action": "prop_transition", "prop": src,
               "attached": {**hold, "angle": _r(tilt)}, "frames": r},
              at=P.f)
        P.add({"action": "prop_transition", "prop": src,
               "display": {"level": new_s},
               **({"to": "empty"} if new_s == 0
                  and _state(world, src) != "empty" else {}),
               "frames": pour}, at=P.f + r)
        if isinstance(dst, str) and new_d is not None:
            P.add({"action": "prop_transition", "prop": dst,
                   "display": {"level": new_d},
                   **({"to": "filled"} if new_d > 0
                      and _state(world, dst) != "filled" else {}),
                   "frames": pour}, at=P.f + r)
        P.add({"action": "prop_transition", "prop": src,
               "attached": {**hold, "angle": 0.0}, "frames": b},
              at=P.f + r + pour)
        P.add({"action": "release", "id": f"{bid}.raise"},
              at=P.f + r + pour)
        if isinstance(dst, str) and not seated and me is not None:
            back(f, P.f + r + pour)
        else:
            P.add({"action": "constrain", "id": P.cid("lower"),
                   "type": "joint_to_point", "who": who, "joint": hand_j,
                   "point": rest_point(), "blend": b}, at=P.f + r + pour)
            P.add({"action": "release", "id": f"{bid}.lower"},
                  at=P.f + r + pour + b)
    elif act == "press":
        _press(step, st, P, problems, me, seated, fr, hand, bid, prop,
               ptype, approach, back)
    elif act == "produce":
        _produce(step, st, P, problems, fr, prop, ptype)
    elif act == "mount":
        _riding_mount(step, st, P, problems, after, me, seated, fr,
                      walk_ok, stride)
    elif act == "ride_to":
        _riding_ride_to(step, st, P, problems, seated, fr)
    elif act == "dismount":
        _riding_dismount(step, st, P, problems, after, me, seated, fr)
    elif act == "climb":
        _climb(step, st, P, problems, me, seated, fr, bid)
    block = {"action": "parallel", "id": bid, "do": P.do, "_macro": act}
    if "beat" in step:
        block["beat"] = step["beat"]
    return block, problems, after


# ── riding (Phase C4b) ───────────────────────────────────────────────
# A rider is kept on its mount's ``saddle`` socket by a root lock with a
# target (pam/constraints.py), from the vault of ``mount`` to the drop of
# ``dismount``.  While it rides, the books count it as seated on the
# mount (``(who, mount, ground_y, facing, "ride")``): the other macros
# move only its arms, and ``ride_to`` trots the mount, the rider going
# along.

RIDE_POSE = "ride_astride"
RIDE_JOINT = "lhip"
RIDE_PAD = 0.03         # the hips above the saddle socket, at scale 1


def ride_lock_id(who):
    """The id of the root lock that keeps *who* on its mount."""
    return f"ride_{who}"


def _riding(seated):
    return bool(seated) and len(seated) > 4 and seated[4] == "ride"


def _mount_rig_ok(world, mount, problems):
    rig = world.rig(mount) if world is not None and hasattr(
        world, "rig") else None
    if rig is None:
        return
    from pam import rigs as _rigs
    if "carry_rider" not in _rigs.capabilities(rig):
        problems.append(f"'{mount}' is a {rig.get('rig')} and cannot be "
                        f"ridden: its rig has no 'carry_rider' capability")
    elif "saddle" not in _rigs.sockets(rig):
        problems.append(f"'{mount}' (a {rig.get('rig')}) has no 'saddle' "
                        f"socket")


def _riding_mount(step, st, P, problems, after, me, seated, fr, walk_ok,
                  stride):
    who, mount = step.get("who"), step.get("on")
    if not isinstance(mount, str):
        problems.append("'mount' needs 'on': the character to ride")
        return
    if mount == who:
        problems.append(f"'{who}' cannot ride itself")
        return
    world = st.world
    if world is not None and mount not in getattr(world, "characters",
                                                  (mount,)):
        return          # (the validator says it is not a character)
    if seated:
        problems.append(f"'{who}' is already "
                        + ("riding" if _riding(seated) else "sitting on")
                        + f" '{seated[1]}'")
    for other in st.seated.values():
        if _riding(other) and other[1] == mount and other[0] != who:
            problems.append(f"'{mount}' already carries '{other[0]}'")
    if mount in st.seated:
        problems.append(f"'{mount}' is riding something itself")
    _mount_rig_ok(st.world, mount, problems)
    them = st.fig(mount)
    fc = them["facing"] if them else 1
    saddle = st.fig_socket(mount, "saddle")
    vault = fr["frames_vault"]
    used = 0
    ground = me["ground"] if me else 0.0
    if me is not None and saddle is not None:
        # walk to stand beside the mount, the hips under the saddle
        here = st.posed(who, _side("standing_side", fc))
        hips_x = (here["lhip"][0] + here["rhip"][0]) / 2 if here else me["x"]
        x_walk = me["x"] + saddle[0] - hips_x
        if walk_ok and abs(x_walk - me["x"]) > 0.05:
            n = fr["frames_walk"] or max(6, int(math.ceil(
                abs(x_walk - me["x"]) / (WALK_SPEED * me["scale"]) * 15)))
            P.add({"action": "walk_to", "who": who, "x": _r(x_walk),
                   "frames": n, **stride})
            used = n
    leg = me["leg"] if me else 1.0
    scale = me["scale"] if me else 1.0
    P.add({"action": "morph", "who": who, "pose": _side(RIDE_POSE, fc),
           "frames": vault}, at=used)
    P.add({"action": "constrain", "id": ride_lock_id(who),
           "type": "root_lock", "who": who, "joint": RIDE_JOINT,
           "target": mount, "socket": "saddle",
           "offset": [0.0, _r(RIDE_PAD * scale)], "blend": vault,
           "arc": _r(0.35 * leg)}, at=used)
    # (the lock stays on after the block: dismount releases it)
    after["seated"] = (who, mount, _r(ground), fc, "ride")


def _riding_ride_to(step, st, P, problems, seated, fr):
    who = step.get("who")
    x = step.get("x")
    if not _riding(seated):
        problems.append(f"'{who}' is not riding anything (mount)")
        return
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        problems.append(f"'ride_to' needs 'x': where the rider ends up, "
                        f"got {x!r}")
        return
    mount = seated[1]
    them = st.fig(mount)
    saddle = st.fig_socket(mount, "saddle")
    to = float(x)
    if them is not None and saddle is not None:
        to = them["x"] + (float(x) - saddle[0])
        if (to - them["x"]) * them["facing"] < -0.05:
            # (a quadruped cannot turn round yet: it would trot
            # backward)
            problems.append(f"'{mount}' faces "
                            + ("right" if them["facing"] > 0 else "left")
                            + f" and would trot backward to x={x}")
    mv = {"action": "trot_to", "who": mount, "x": _r(to)}
    if fr["frames_ride"]:
        mv["frames"] = fr["frames_ride"]
    if step.get("gait") is not None:
        # (Milestone 11d) the mount's gait, pam/quadruped_gait.py
        from pam import quadruped_gait as _qgait
        problems.extend(_qgait.problems(step, "frames_ride"))
        mv["gait"] = step["gait"]
    P.add(mv)


def _riding_dismount(step, st, P, problems, after, me, seated, fr):
    who = step.get("who")
    if not _riding(seated):
        problems.append(f"'{who}' is not riding anything (mount)")
        return
    mount, ground, fc = seated[1], float(seated[2] or 0.0), seated[3]
    vault = fr["frames_vault"]
    x = step.get("x")
    if x is not None and (isinstance(x, bool)
                          or not isinstance(x, (int, float))):
        problems.append(f"'x' must be a number, got {x!r}")
        x = None
    stand = _side("standing_side", fc)
    hip_h = 0.0
    land = float(x) if x is not None else 0.0
    if me is not None:
        here = st.posed(who, stand)
        if here:
            hy = (here["lhip"][1] + here["rhip"][1]) / 2
            hip_h = hy - min(p[1] for p in here.values())
        hips = me["joints"][RIDE_JOINT]
        # down the near side, a little behind the saddle
        land = hips[0] - fc * 0.25 * me["leg"] if x is None else float(x)
    P.add({"action": "release", "id": ride_lock_id(who)})
    P.add({"action": "morph", "who": who, "pose": stand, "frames": vault})
    P.add({"action": "constrain", "id": f"{ride_lock_id(who)}_down",
           "type": "root_lock", "who": who, "joint": RIDE_JOINT,
           "point": [_r(land), _r(ground + hip_h)], "blend": vault,
           "arc": _r(0.12 * (me["leg"] if me else 1.0))})
    P.add({"action": "release", "id": f"{ride_lock_id(who)}_down"},
          at=vault)
    after["seated"] = (who, None, 0.0, fc)


# ── pressing and producing (Phase C4b) ───────────────────────────────

def next_state(world, prop, to=None):
    """The state *prop* goes to when pressed: *to*, else the one after
    its state in its machine's list (round again after the last)."""
    m = world.machine(world.split(prop)[0]) if world is not None \
        and hasattr(world, "machine") else None
    names = list(((m or {}).get("states") or {}).keys())
    if to is not None:
        return to, names
    cur = _state(world, prop)
    if cur in names and len(names) > 1:
        return names[(names.index(cur) + 1) % len(names)], names
    return None, names


def _press(step, st, P, problems, me, seated, fr, hand, bid, prop, ptype,
           approach, back):
    """A hand goes to the prop's ``control`` socket and the prop goes to
    its next state (or ``to``) while it is there: Balaam slaps the
    meter's flag down."""
    who = step.get("who")
    world = st.world
    to, names = next_state(world, prop, step.get("to"))
    if to is not None and names and to not in names:
        problems.append(f"'{prop}' has no state {to!r} (its states: "
                        f"{', '.join(names)})")
        to = None
    elif to is not None and _state(world, prop) == to:
        problems.append(f"'{prop}' is already {to}")
    elif to is None and world is not None and _record(world, prop) \
            is not None and len(names) < 2:
        problems.append(f"'{prop}' has only one state: nothing to press "
                        f"it to")
    ctl = _plib.first_role(ptype, "control", "center")
    target = st.socket(prop, ctl)
    r, m = fr["frames_reach"], fr["frames_move"]
    f, used = approach(target)
    P.f += used
    P.add({"action": "constrain", "id": P.cid("press"),
           "type": "joint_to_prop", "who": who, "joint": hand,
           "prop": prop, "point": ctl, "blend": r})
    mv = {"action": "prop_transition", "prop": prop, "frames": m}
    if to is not None:
        mv["to"] = to
    P.add(mv, at=P.f + r)
    P.add({"action": "release", "id": f"{bid}.press"}, at=P.f + r + m)
    back(f, P.f + r + m)


def _produce(step, st, P, problems, fr, prop, ptype):
    """*prop* comes out of the ``outlet`` of the prop ``from`` (it was
    in it, hidden), a printout growing to its full length, and then,
    with ``to`` (a character and its ``socket``, default ``head``; or a
    prop) or ``x``, flies there."""
    world = st.world
    src = step.get("from")
    if not isinstance(src, str):
        problems.append("'produce' needs 'from': the prop it comes out of")
        return
    stype = _ptype(world, src)
    att = _attach(world, prop)
    if att is not None and not (att.get("to") == src
                                and att.get("mode") == "in"):
        problems.append(f"'{prop}' is not in '{src}' (attach it "
                        f"{{\"to\": \"{src}\", \"mode\": \"in\"}} "
                        f"to begin with)")
    outlet = _plib.first_role(stype, "outlet", "top")
    grip = _plib.first_role(ptype, "grip")
    out_t = fr["frames_out"]
    hold = {"to": src, "socket": outlet, "mode": "on",
            "angle": 90.0}
    if grip:
        hold["grip"] = grip
    has_len = False
    if world is not None and hasattr(world, "machine"):
        mm = world.machine(world.split(prop)[0]) or {}
        has_len = "length" in (mm.get("display") or {})
    if has_len:
        # out of the slot at no length, then printed to its full length
        P.add({"action": "prop_transition", "prop": prop,
               "attached": hold, "display": {"length": 0}})
        P.add({"action": "prop_transition", "prop": prop,
               "display": {"length": 100}, "frames": out_t}, at=1)
    else:
        P.add({"action": "prop_transition", "prop": prop,
               "attached": hold, "frames": out_t})
    tgt = step.get("to")
    sock = step.get("socket")
    land, att2 = None, None
    start = st.socket(src, outlet)
    if isinstance(tgt, str):
        tkind = world.kind(tgt) if world is not None else None
        if world is not None and tkind is None:
            problems.append(f"'to': '{tgt}' is not a known character or "
                            f"prop at this step")
        if tkind == "character" or (tkind is None and world is None):
            sock = sock or "head"
            att2 = {"to": tgt, "socket": sock, "mode": "on"}
            tf = st.fig(tgt)
            if tf is not None:
                from pam import rigs as _rigs
                try:
                    land = _rigs.socket_xy(tf["fig"], sock)
                except KeyError:
                    land = None
        else:
            tt = _ptype(world, tgt)
            sock = sock or _plib.first_role(tt, "surface", "top")
            att2 = {"to": tgt, "socket": sock, "mode": "on"}
            land = st.socket(tgt, sock)
    elif step.get("x") is not None:
        if sock is not None:
            problems.append("'socket' needs 'to'")
        x = step.get("x")
        y = step.get("y", -2.6)
        att2 = {"to": None, "x": _r(x), "y": _r(y), "grip": "bottom"}
        land = (float(x), float(y))
    elif sock is not None:
        problems.append("'socket' needs 'to'")
    if att2 is None:
        return
    ang = step.get("angle", 0.0)
    if isinstance(ang, bool) or not isinstance(ang, (int, float)):
        problems.append(f"'angle' must be a number, got {ang!r}")
        ang = 0.0
    att2["angle"] = _r(ang)
    dist = math.hypot(land[0] - start[0], land[1] - start[1]) \
        if (land and start) else 2.0
    arc = step.get("arc", round(0.15 * dist + 0.25, 3))
    spin = step.get("spin", 0)
    for k, v in (("arc", arc), ("spin", spin)):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            problems.append(f"'{k}' must be a number, got {v!r}")
            arc = 0.5 if k == "arc" else arc
            spin = 0 if k == "spin" else spin
    fly = fr["frames_fly"] or max(6, int(round(dist / 4.5 * 15)))
    move = {"action": "prop_transition", "prop": prop, "attached": att2,
            "frames": fly, "rate": "linear", "arc": _r(arc)}
    if spin:
        move["spin"] = spin
    P.add(move, at=out_t + (1 if has_len else 0))


# ── climbing (Phase C4b2) ────────────────────────────────────────────
# A figure climbs a flight of steps (a prop whose places are ``foot``,
# ``step1`` ... ``step<n>`` and ``top``), or a slope (``angle`` degrees,
# to ``x``), one step at a time: a root lock carries its hips along the
# line of the treads, a little lower than it stands (its knees bent so
# that both feet reach), a contact puts the leading foot on the next
# tread by way of a point above the nose of the step, and the other
# foot stays planted where it is until it leads.  The climbing poses
# (``climb_l``, ``climb_r``) give the knees, the trunk and the arms.  It
# ends standing on the last tread, where the lock leaves it, so the
# next ``walk_to`` walks along the top.  A figure that floats (a rig
# with the capability ``float``, or ``"glide": true``) glides along the
# same line instead, keeping its height above it.

CLIMB_STEP = {"walk": 6, "run": 3}      # frames a step, by gait
CLIMB_STRIDE = 0.45                     # a flat stride, in legs
CLIMB_SLOPE_STRIDE = 0.40               # a stride up a slope, in legs
CLIMB_REACH = 0.97                      # of the leg: both feet reach
CLIMB_LIFT = 0.15                       # the foot clears a nose by this
GLIDE_SPEED = 1.6                       # stage units a second, at scale 1


def climb_treads(st, prop):
    """``[(x, y), ...]``: where the feet go on the steps *prop*, from the
    ground just before its foot (index 0) to its top tread (index n),
    and the way the steps climb (+1: to the right).  None without the
    prop's geometry."""
    m = st.mob(prop)
    named = getattr(m, "pam_point", None) if m is not None else None
    if not callable(named):
        return None, 1
    pts = []
    k = 1
    while k < 200:
        xy = named(f"step{k}")
        if xy is None:
            break
        pts.append((float(xy[0]), float(xy[1])))
        k += 1
    foot = named("foot")
    if not pts or foot is None:
        return None, 1
    s = 1 if len(pts) < 2 or pts[1][0] >= pts[0][0] else -1
    run = abs(pts[1][0] - pts[0][0]) if len(pts) > 1 else 0.3
    ground = (float(foot[0]) - s * 0.5 * run, float(foot[1]))
    return [ground] + pts, s


def _climb_index(to, n):
    if to in (None,):
        return None
    if to == "top":
        return n
    if to == "foot":
        return 0
    if isinstance(to, str) and to.startswith("step") and to[4:].isdigit():
        return int(to[4:])
    return None


def _climb(step, st, P, problems, me, seated, fr, bid):
    who = step.get("who")
    prop, angle, x = step.get("prop"), step.get("angle"), step.get("x")
    gait = step.get("gait", "walk")
    if gait not in CLIMB_STEP:
        problems.append(f"'gait' must be walk or run, got {gait!r}")
        gait = "walk"
    backward = step.get("backward", False)
    glide = step.get("glide")
    for k, v in (("backward", backward), ("glide", glide)):
        if v is not None and not isinstance(v, bool):
            problems.append(f"'{k}' must be true or false, got {v!r}")
    backward = backward is True
    if seated:
        problems.append(f"'{who}' is "
                        + ("riding" if _riding(seated) else "sitting on")
                        + f" '{seated[1]}' and cannot climb; "
                        + ("dismount" if _riding(seated) else "stand_up")
                        + " first")
    to = step.get("to")
    if isinstance(prop, str):
        if angle is not None or x is not None:
            problems.append("'climb' takes 'prop' (and 'to'), or 'angle' "
                            "and 'x', not both")
        if to is not None and _climb_index(to, 1) is None:
            problems.append(f"'to' must be foot, top or step<n>, got "
                            f"{to!r}")
            to = None
    else:
        if to is not None:
            problems.append("'to' needs 'prop': the steps")
        for k, v in (("angle", angle), ("x", x)):
            if v is None:
                problems.append(f"'climb' needs 'prop' (steps), or "
                                f"'angle' and 'x' (a slope): no '{k}'")
            elif isinstance(v, bool) or not isinstance(v, (int, float)):
                problems.append(f"'{k}' must be a number, got {v!r}")
        if isinstance(angle, (int, float)) and not isinstance(angle, bool) \
                and not -60 <= angle <= 60:
            problems.append(f"'angle' must be from -60 to 60 degrees, got "
                            f"{angle!r}")
    # does it float?
    floats = False
    world = st.world
    rig = world.rig(who) if world is not None and hasattr(world, "rig") \
        and isinstance(who, str) else None
    if rig is not None:
        from pam import rigs as _rigs
        floats = "float" in _rigs.capabilities(rig) or (
            "ground_joint" in rig and rig.get("ground_joint") is None)
        if not floats and glide is not True and not {
                "lankle", "rankle"} <= set(rig.get("joints") or ()):
            problems.append(f"'{who}' is a {rig.get('rig')} and cannot "
                            f"climb on its feet yet (it has no lankle and "
                            f"rankle); give it \"glide\": true")
    if glide is not None:
        floats = glide is True
    if problems or me is None:
        # (the validator: one step of each kind, on frame 0)
        if floats:
            # (it takes no climbing pose: one root lock carries it)
            P.add({"action": "wait", "frames": 1})
        else:
            P.add({"action": "morph", "who": who or "?",
                   "pose": "climb_l", "frames": 1})
        if not floats:
            P.add({"action": "constrain", "id": P.cid("lankle"),
                   "type": "joint_to_point", "who": who or "?",
                   "joint": "lankle", "point": [0.0, 0.0]}, at=1)
            P.add({"action": "release", "id": f"{bid}.lankle"}, at=2)
        return

    # the line of treads
    j = me["joints"]
    hips = ((j["lhip"][0] + j["rhip"][0]) / 2,
            (j["lhip"][1] + j["rhip"][1]) / 2) if "lhip" in j else (
        me["x"], me["y"])
    feet = [j[a] for a in ("lankle", "rankle") if a in j]
    ground = (hips[0], min(p[1] for p in feet) if feet else me["ground"])
    leg = me["leg"]
    path = []                   # tread points, in the order walked
    if isinstance(prop, str):
        treads, s = climb_treads(st, prop)
        if treads is None:
            problems.append(f"'{prop}' has no steps to climb (a prop with "
                            f"places foot, step1 ... and top)")
            return
        n = len(treads) - 1
        # where is it now: on a tread, or on the ground beside the steps
        def dist(p):
            return abs(p[1] - ground[1]) * 3 + abs(p[0] - ground[0])
        here = min(range(n + 1), key=lambda k: dist(treads[k]))
        if abs(treads[here][1] - ground[1]) > 0.5 * abs(
                treads[min(n, 1)][1] - treads[0][1]) + 0.02:
            problems.append(f"'{who}' is not standing on '{prop}' or "
                            f"beside its foot or its top")
        dest = _climb_index(to, n)
        if dest is None:
            dest = 0 if here > n / 2 else n
        if dest > n:
            problems.append(f"'{prop}' has {n} steps: there is no {to!r}")
            dest = n
        if dest == here:
            problems.append(f"'{who}' is already at {to or 'that end'} of "
                            f"'{prop}'")
            return
        d = 1 if dest > here else -1
        # first along the level to the tread it starts from
        start = treads[here]
        path = _level_strides(ground, start, leg)
        path += [treads[k] for k in range(here + d, dest + d, d)]
        travel = s * d
    else:
        a = math.radians(float(angle))
        dx = float(x) - hips[0]
        travel = 1 if dx >= 0 else -1
        m = max(1, int(math.ceil(abs(dx) / (CLIMB_SLOPE_STRIDE * leg))))
        dy = abs(dx) * math.tan(a)
        path = [(ground[0] + dx * k / m, ground[1] + dy * k / m)
                for k in range(1, m + 1)]
    if not path:
        return
    f = -travel if backward else travel
    stand = _side("standing_side", f)
    # (a figure that floats takes no standing pose: a fish has none)
    posed = {} if floats else (st.posed(who, stand) or {})
    if "lhip" in posed:
        amid = ((posed["lankle"][0] + posed["rankle"][0]) / 2,
                min(posed["lankle"][1], posed["rankle"][1]))
        hrel = (posed["lhip"][0] - amid[0], posed["lhip"][1] - amid[1])
    else:
        hrel = (0.0, 0.95 * leg)
    lhip_off = ((j["lhip"][0] - hips[0]) if "lhip" in j else 0.0, 0.0)
    lock = f"{bid}.hips"
    if floats:
        # a floating figure glides along the line, at its height above it
        end = path[-1]
        up = hips[1] - ground[1]
        tgt = (end[0] + lhip_off[0], end[1] + up)
        if "lhip" not in j and j:
            # (a fish, a dog: the lock is on its first joint, which is
            # not where its middle is)
            j0 = j[next(iter(j))]
            tgt = (tgt[0] + j0[0] - hips[0], tgt[1] + j0[1] - hips[1])
        dist = math.hypot(end[0] - ground[0], end[1] - ground[1])
        n = fr["frames_glide"] or max(6, int(math.ceil(
            dist / (GLIDE_SPEED * me["scale"]) * 15)))
        P.add({"action": "constrain", "id": lock, "type": "root_lock",
               "who": who, "joint": "lhip" if "lhip" in j else
               next(iter(j)), "point": _xy(tgt), "blend": n})
        P.add({"action": "release", "id": lock}, at=n)
        return
    ns = fr["frames_step"] or CLIMB_STEP[gait]
    if ns < 2:
        problems.append("'frames_step' must be 2 or more")
        ns = 2
    # which foot leads first: the one behind, in the way it travels
    lead = "lankle" if (j["lankle"][0] - j["rankle"][0]) * travel <= 0 \
        else "rankle"
    other = "rankle" if lead == "lankle" else "lankle"
    t = 0
    prev = ground
    pos = {lead: tuple(j[lead]), other: tuple(j[other])}
    P.add({"action": "constrain", "id": f"{bid}.{other}",
           "type": "joint_to_point", "who": who, "joint": other,
           "point": _xy(pos[other]), "bend": "keep"}, at=0)
    for k, p in enumerate(path):
        mid = ((prev[0] + p[0]) / 2, (prev[1] + p[1]) / 2)
        rise = p[1] - prev[1]
        half = abs(p[0] - prev[0]) / 2
        hc = math.sqrt(max(1e-6, (CLIMB_REACH * leg) ** 2 - half * half)) \
            - abs(rise) / 2
        hc = min(hc, hrel[1])
        P.add({"action": "constrain", "id": lock, "type": "root_lock",
               "who": who, "joint": "lhip",
               "point": _xy((mid[0] + lhip_off[0], mid[1] + hc)),
               "blend": ns}, at=t)
        pose = "climb_l" if lead == "lankle" else "climb_r"
        P.add({"action": "morph", "who": who, "pose": _side(pose, f),
               "frames": ns}, at=t)
        lift = (mid[0], max(prev[1], p[1]) + CLIMB_LIFT * leg)
        h1 = ns // 2
        P.add({"action": "constrain", "id": f"{bid}.{lead}",
               "type": "joint_to_point", "who": who, "joint": lead,
               "point": _xy(lift), "blend": h1, "blend_in": "world",
               "bend": "keep"}, at=t)
        P.add({"action": "constrain", "id": f"{bid}.{lead}",
               "type": "joint_to_point", "who": who, "joint": lead,
               "point": _xy(p), "blend": ns - h1, "blend_in": "world",
               "bend": "keep"}, at=t + h1)
        t += ns
        prev = p
        lead, other = other, lead
    # the last step: the other foot comes up beside it, and it stands
    end = path[-1]
    P.add({"action": "constrain", "id": lock, "type": "root_lock",
           "who": who, "joint": "lhip",
           "point": _xy((end[0] + hrel[0], end[1] + hrel[1])),
           "blend": ns}, at=t)
    P.add({"action": "morph", "who": who, "pose": stand, "frames": ns},
          at=t)
    beside = (end[0] - travel * 0.04 * leg, end[1])
    P.add({"action": "constrain", "id": f"{bid}.{lead}",
           "type": "joint_to_point", "who": who, "joint": lead,
           "point": _xy(beside), "blend": ns, "blend_in": "world",
           "bend": "keep"}, at=t)
    t += ns
    for jn in ("lankle", "rankle"):
        P.add({"action": "release", "id": f"{bid}.{jn}"}, at=t)
    P.add({"action": "release", "id": lock}, at=t)


def _level_strides(frm, to, leg):
    """Tread points along the level from *frm* to *to* (excluded
    *frm*; *to* included when it is not where it stands)."""
    dx = to[0] - frm[0]
    if abs(dx) < 0.04 * leg and abs(to[1] - frm[1]) < 0.02:
        return []
    m = max(1, int(math.ceil(abs(dx) / (CLIMB_STRIDE * leg))))
    return [(frm[0] + dx * k / m, frm[1] + (to[1] - frm[1]) * k / m)
            for k in range(1, m + 1)]



# ── reading what is posted (Phase C4b2) ──────────────────────────────
# A prop pinned or set on another prop (a scroll on the taxi stand's
# wall, a sign) is read where it is: the reader looks at it, and needs
# no hands.  The placeholder donkey reads her scroll this way.

READ_LOOK_DOG = "dog_read"


def is_posted(world, prop):
    """True when *prop* is on or pinned to another prop (not held by a
    character, not inside a container, not lying loose on the floor):
    it is read where it is."""
    att = _attach(world, prop)
    if att is None and world is not None and _record(world, prop) is None:
        # a sign that stands on its own (a prop the books do not follow,
        # whose description makes it a standing support with text)
        cats = (_plib.describe(_ptype(world, prop)) or {}).get(
            "categories") or ()
        return "support" in cats and "text_bearing" in cats
    if not att or not att.get("to") or att.get("mode") == "in":
        return False
    if att.get("kind") == "character":
        return False
    if world is not None and hasattr(world, "kind") \
            and world.kind(att.get("to")) == "character":
        return False
    return True


def needs_no_hands(step, world):
    """True for a step the validator should not ask hands of: a read of
    a posted prop, a climb that glides."""
    act = step.get("action")
    from pam import sea_macros as _sm
    if _sm.handles(step, Stage(world=world)):
        # (Phase C5b) a sea creature's macro: its rig must be able to
        # (library/rigs/actions.json: swim, jet, crawl, breathe, bark)
        return False
    from pam import animal_macros as _am
    if _am.handles(step, Stage(world=world)):
        # (Phase C5a) an animal's macro checks its own animal
        return True
    if act == "read":
        return is_posted(world, step.get("prop"))
    if act == "climb":
        if step.get("glide") is not None:
            return step.get("glide") is True
        rig = world.rig(step.get("who")) if world is not None \
            and hasattr(world, "rig") and isinstance(step.get("who"),
                                                      str) else None
        if rig is None:
            return False
        from pam import rigs as _rigs
        return "float" in _rigs.capabilities(rig) or (
            "ground_joint" in rig and rig.get("ground_joint") is None)
    return False


def _read_posted(step, st, P, problems, me, seated, fr, prop, bid):
    """The reader looks at *prop* where it hangs for ``frames_read``
    frames, then looks away: a person lifts or lowers the head toward it,
    a quadruped raises its head (``dog_read``)."""
    who = step.get("who")
    world = st.world
    rig = world.rig(who) if world is not None and hasattr(world, "rig") \
        and isinstance(who, str) else None
    family = (rig or {}).get("family")
    target = st.socket(prop, _plib.first_role(_ptype(world, prop),
                                              "text", "center"))
    hold, r, b = fr["frames_read"], fr["frames_reach"], fr["frames_back"]
    f = me["facing"] if me else 1
    if me is not None and target is not None:
        hd = me["joints"].get("head") or (me["x"], me["y"])
        if (target[0] - hd[0]) * f < -0.05:
            problems.append(f"'{who}' faces "
                            + ("right" if f > 0 else "left")
                            + f", away from '{prop}'")
    if family == "quadruped" or (me is not None
                                 and "spine_mid" in me["joints"]):
        look = READ_LOOK_DOG + ("_left" if f < 0 else "")
        back_pose = "dog_standing" + ("_left" if f < 0 else "")
    else:
        hd = me["joints"].get("head") if me else None
        down = hd is not None and target is not None \
            and target[1] < hd[1] - 0.3 * me["arm"]
        look = _side("look_down", f) if down else _side("standing_side", f)
        back_pose = _side("standing_side", f)
    if seated:
        # a rider or a sitter reads it from where it is, without moving
        P.add({"action": "wait", "frames": r + hold + b})
        return
    P.add({"action": "morph", "who": who, "pose": look, "frames": r})
    P.add({"action": "morph", "who": who, "pose": back_pose,
           "frames": b}, at=r + hold)


# ── macros as steps of a timed block (Phase C4b2) ────────────────────
# Three people climb the steps together, each starting a few frames
# after the one before: a macro may be a step of a timed ``parallel``
# block, with ``at``.  Every macro of the block is worked out when the
# block starts, from where everybody is then, in the order the block
# lists them (so a ``mount`` listed before a ``ride_to`` is seen by
# it), and its steps take their place in the block, shifted by its
# ``at``.

def has_macro(block, seated=()):
    """True when the ``do`` list of *block* has a macro step."""
    return isinstance(block, dict) and any(
        is_macro(s, seated) for s in (block.get("do") or ())
        if isinstance(s, dict))


def flatten_block(block, stage):
    """``(block, problems, afters)``: *block* with each macro step
    replaced by the steps of the block it stands for, shifted by the
    step's ``at``; ``problems`` is ``[(index in do, message)]``, and
    ``afters`` the macros' ``after`` notes, in order.  *stage* (a
    ``Stage``) gives where everybody is now; its ``seated`` is updated
    as each macro would leave it."""
    out = dict(block)
    do, problems, afters = [], [], []
    for i, sub in enumerate(block.get("do") or []):
        if not (isinstance(sub, dict) and is_macro(sub, stage.seated)):
            do.append(sub)
            continue
        at = sub.get("at", 0)
        if isinstance(at, bool) or not isinstance(at, int) or at < 0:
            problems.append((i, f"'at' must be a whole number of frames, "
                                f"0 or more, got {at!r}"))
            at = 0
        inner = {k: v for k, v in sub.items() if k != "at"}
        blk, probs, after = expand(inner, stage)
        problems += [(i, m) for m in probs]
        afters.append(after)
        seat = after.get("seated")
        if seat is not None:
            if seat[1] is None:
                stage.seated.pop(seat[0], None)
            else:
                stage.seated[seat[0]] = seat
        for s in blk["do"]:
            s2 = dict(s)
            a = int(s.get("at", 0)) + at
            if a:
                s2["at"] = a
            else:
                s2.pop("at", None)
            do.append(s2)
    out["do"] = do
    return out, problems, afters
