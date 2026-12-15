"""
pam.teaching_macros — educational actions (Phase C6b of
pam-characters-wardrobe-props_plan.tex, the priority table's row
"Educational": point at a diagram, write on a board, deal a card,
demonstrate).

Like every macro, each step here becomes a timed ``parallel`` block of
primitives (``walk_to``, ``morph``, ``constrain``, ``release``,
``prop_transition``, ``wait``), worked out from where the actor and the
prop's named places are when it starts.  The props are those of
``pam/props_math.py``.  They are a biped's (rig capability ``hands``).

::

    {"action": "write_on", "who": "ada", "prop": "board", "item": "thm"}
    {"action": "write_on", "who": "ada", "prop": "board", "item": "all"}
    {"action": "deal", "who": "ada", "deck": "deck", "to": "table"}
    {"action": "deal", "who": "ada", "deck": "deck", "prop": "ace",
     "x": 1.2, "y": -1.7, "face_up": true}
    {"action": "demonstrate", "who": "ada", "prop": "g",
     "points": ["v0", "v1", "e0"], "mark": true}

``write_on``     the writer walks to the board, turns to it, and writes
                 ``item`` (an id of the board's ``content``; default:
                 the next item not yet written; ``"all"``: everything
                 that is left): its hand goes from stroke to stroke
                 (``frames_stroke`` each, 2) and the board's ``shown``
                 counts up as it gets to each.  Items are written in
                 the order the board declares them, so writing a later
                 one writes those before it too.  It ends facing the
                 board, the hand down (``then``: another pose).
``deal``         the dealer reaches to ``deck``, and the card ``prop``
                 (default: the next card that waits in the deck) comes
                 out of its top and flies ``to`` a character (to its
                 ``socket``, default a hand) or a prop (its ``socket``,
                 default its first surface), or to (``x``, ``y``); it
                 turns over on the way with ``"face_up": true``, and
                 the deck's ``count`` goes down by one.  ``spin``
                 (degrees, default 0) and ``arc`` as for a throw.
``demonstrate``  the demonstrator points at each of ``points`` (named
                 places of ``prop``: a graph's ``v0``, ``e2``, a
                 board's item id; default its center) in turn, with the
                 pointer if one is in the hand, holding
                 ``frames_hold`` on each; with ``"mark": true`` a
                 graph's vertex or edge is marked as it is pointed at
                 and the ring goes round the vertex.

``mark`` needs nobody: it marks a graph (``pam/props_math.py``) by
lists, in place of the sums of 2^k its display holds::

    {"action": "mark", "prop": "g", "vertices": [0, 2, 5]}
    {"action": "mark", "prop": "g", "edges": [[0, 1], "e4", 7],
     "cursor": 2}
    {"action": "mark", "prop": "g", "vertices": ["a"], "add": true}
    {"action": "mark", "prop": "g", "clear": true}

``vertices`` are numbers, ``v<k>`` or labels; ``edges`` are numbers,
``e<k>`` or pairs of vertices.  The set given replaces what was marked
(a set not given is left as it is); with ``"add": true`` it is added
to it, with ``"remove": true`` taken from it.  ``cursor`` puts the
ring round a vertex (``null``: no ring).  ``"clear": true`` unmarks
everything and takes the ring off, before anything else the step
gives.  It is one ``prop_transition``, at once.  As steps of one timed
block (with ``at``), list them in the order they happen: an ``add``
adds to what the marks listed before it leave.

Pointing at a diagram is the ``point`` of ``pam/gesture_macros.py``: a
figure that holds a ``pointer`` in the pointing hand aims it, and its
tip is put exactly on the target when that is within reach of arm and
stick.

Keys: ``who``, ``prop``; ``hand`` (``rwrist``, default, or ``lwrist``);
``walk`` (false: do not walk to the board or the deck); ``then``;
``acting`` (``pam/acting.py``); ``id``, ``beat``.  Frames:
``frames_walk``, ``frames_reach`` (5), ``frames_stroke`` (2),
``frames_hold`` (10), ``frames_back`` (6), ``frames_out`` (3),
``frames_fly``.
"""
from __future__ import annotations

import math

from pam import acting as _acting
from pam import math_shapes as _ms

TEACHING_MACROS = ("write_on", "deal", "demonstrate")
# a step that changes a prop and needs nobody to do it
PROP_MACROS = ("mark",)
MARK_KEYS = ("action", "prop", "vertices", "edges", "cursor", "add",
             "remove", "clear", "id", "beat", "_comment")
FRAMES = {"frames_walk": None, "frames_reach": 5, "frames_stroke": 2,
          "frames_hold": 10, "frames_back": 6, "frames_out": 3,
          "frames_fly": None}
KEYS = {
    "write_on":    ("item",),
    "deal":        ("deck", "to", "socket", "x", "y", "face_up", "spin",
                    "arc"),
    "demonstrate": ("points", "mark", "view", "turn"),
}
COMMON = ("action", "who", "prop", "hand", "walk", "then", "acting", "id",
          "beat", "_comment")
REFERENCES = {"deal": {"deck": "prop", "to": "any"}}
HANDS = {"rwrist": "hand_r", "lwrist": "hand_l"}
WALK_SPEED = 2.2


def handles(step, st=None):
    """True when this module expands *step*."""
    return isinstance(step, dict) and step.get("action") in (
        TEACHING_MACROS + PROP_MACROS)


def _vertex(ref, n, labels):
    """The number of the vertex *ref* names (a number, ``v<k>`` or a
    label), or None."""
    if isinstance(ref, bool):
        return None
    if isinstance(ref, int):
        return ref if 0 <= ref < n else None
    if isinstance(ref, str):
        if ref in labels:
            return labels.index(ref)
        if len(ref) > 1 and ref[0] == "v" and ref[1:].isdigit():
            return _vertex(int(ref[1:]), n, labels)
    return None


def expand_mark(step, st):
    """``(block, problems, after)`` for a ``mark`` step: the one
    ``prop_transition`` that sets a graph's display."""
    from pam import macros as M
    prop = step.get("prop")
    problems = []
    for k in step:
        if k not in MARK_KEYS and not str(k).startswith("_"):
            problems.append(f"'mark' does not use '{k}'")
    for k in ("add", "remove", "clear"):
        if k in step and not isinstance(step[k], bool):
            problems.append(f"'{k}' must be true or false, got {step[k]!r}")
    add, remove = step.get("add") is True, step.get("remove") is True
    if add and remove:
        problems.append("'add' and 'remove' cannot both be true")
    bid = str(step.get("id") or f"mark_{prop}").replace(".", "_")
    block = {"action": "parallel", "id": bid, "do": [], "_macro": "mark"}
    if "beat" in step:
        block["beat"] = step["beat"]
    if not isinstance(prop, str):
        problems.append("'mark' needs 'prop': the graph")
        return block, problems, {}
    world = st.world
    ptype = M._ptype(world, prop)
    if ptype is not None and ptype != "graph":
        problems.append(f"'{prop}' (a {ptype}) is not a graph")
        return block, problems, {}
    if not any(k in step for k in ("vertices", "edges", "cursor", "clear")):
        problems.append("'mark' needs 'vertices', 'edges', 'cursor' or "
                        "'clear'")
    spec = (getattr(world, "specs", None) or {}).get(prop) \
        if world is not None else None
    V = E = None
    labels = []
    if isinstance(spec, dict):
        V, E, _ = _ms.graph_spec(spec.get("layout"), spec.get("n"),
                                 spec.get("m"), spec.get("vertices"),
                                 spec.get("edges"))
        lab = spec.get("labels")
        labels = [str(x) for x in lab] if isinstance(lab, (list, tuple)) \
            else ([str(k) for k in range(len(V))] if lab else [])
    nv = len(V) if V is not None else _ms.GRAPH_MAX
    ne = len(E) if E is not None else _ms.GRAPH_MAX
    rec = M._record(world, prop) or {}
    now = dict(rec.get("display") or {})
    # (the macros of one timed block are all worked out when the block
    # starts, in the order it lists them: a mark that adds to what an
    # earlier mark of the block marked finds it here, not in the books)
    earlier = st.__dict__.setdefault("_marked", {})
    now.update(earlier.get(prop) or {})
    new = {}

    def combine(field, bits):
        old = int(now.get(field, 0) or 0)
        if step.get("clear") is True and not (add or remove):
            old = 0
        if add:
            return old | bits
        if remove:
            return old & ~bits
        return bits

    if step.get("clear") is True:
        new.update({"vertices": 0, "edges": 0, "cursor": 0})
    if "vertices" in step:
        refs = step["vertices"]
        bits = 0
        if not isinstance(refs, list):
            problems.append(f"'vertices' must be a list, got {refs!r}")
            refs = []
        for ref in refs:
            k = _vertex(ref, nv, labels)
            if k is None:
                problems.append(f"'{prop}' has no vertex {ref!r}")
            else:
                bits |= 1 << k
        new["vertices"] = combine("vertices", bits)
    if "edges" in step:
        refs = step["edges"]
        bits = 0
        if not isinstance(refs, list):
            problems.append(f"'edges' must be a list, got {refs!r}")
            refs = []
        for ref in refs:
            k = None
            if isinstance(ref, int) and not isinstance(ref, bool):
                k = ref if 0 <= ref < ne else None
            elif isinstance(ref, str) and len(ref) > 1 and ref[0] == "e" \
                    and ref[1:].isdigit():
                k = int(ref[1:]) if int(ref[1:]) < ne else None
            elif isinstance(ref, (list, tuple)) and len(ref) == 2:
                a, b = (_vertex(x, nv, labels) for x in ref)
                if E is not None and a is not None and b is not None:
                    for q, (i, j) in enumerate(E):
                        if {i, j} == {a, b}:
                            k = q
                elif E is None:
                    problems.append("an edge given by its two vertices "
                                    "needs the graph's own edges")
                    continue
            if k is None:
                problems.append(f"'{prop}' has no edge {ref!r}")
            else:
                bits |= 1 << k
        new["edges"] = combine("edges", bits)
    if "cursor" in step:
        ref = step["cursor"]
        if ref is None:
            new["cursor"] = 0
        else:
            k = _vertex(ref, nv, labels)
            if k is None:
                problems.append(f"'{prop}' has no vertex {ref!r} (for "
                                f"'cursor'; null takes the ring off)")
            else:
                new["cursor"] = k + 1
    if new:
        block["do"].append({"action": "prop_transition", "prop": prop,
                            "display": new})
        earlier[prop] = {**(earlier.get(prop) or {}), **new}
    return block, problems, {}


def _r(v):
    return round(float(v), 4)


def _xy(p):
    return [_r(p[0]), _r(p[1])]


def next_card(world, deck):
    """The first card that waits in *deck* (in the order the props were
    declared), or None."""
    if world is None or not isinstance(deck, str):
        return None
    for name, rec in world.props.items():
        att = rec.get("attached") or {}
        if att.get("to") == deck and att.get("mode") == "in":
            return name
    return None


def board_content(world, prop):
    """The ``content`` a blackboard was declared with, or None."""
    if world is None or not isinstance(prop, str):
        return None
    spec = (getattr(world, "specs", None) or {}).get(prop)
    if isinstance(spec, dict) and isinstance(spec.get("content"), list):
        return spec["content"]
    return None


def expand(step, st):
    """``(block, problems, after)`` for an educational action (see the
    module docstring); *st* is a ``pam.macros.Stage``."""
    from pam import macros as M
    act = step.get("action")
    if act == "mark":
        return expand_mark(step, st)
    who, prop = step.get("who"), step.get("prop")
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
        v = step.get(k, d)
        if v is not None and (isinstance(v, bool) or not isinstance(v, int)
                              or v < 1):
            problems.append(f"'{k}' must be a whole number of frames, 1 or "
                            f"more, got {v!r}")
            v = d
        if k == "frames_hold":
            v = _acting.hold(v, A)
        elif v is not None:
            v = _acting.tempo(v, A)
        fr[k] = v
    hand = step.get("hand", "rwrist")
    if hand not in HANDS:
        problems.append(f"'hand' must be rwrist or lwrist, got {hand!r}")
        hand = "rwrist"
    walk_ok = step.get("walk", True)
    if not isinstance(walk_ok, bool):
        problems.append(f"'walk' must be true or false, got {walk_ok!r}")
        walk_ok = True
    then = step.get("then")
    if then is not None and not isinstance(then, str):
        problems.append(f"'then' must be a pose name, got {then!r}")
        then = None
    world = st.world
    seated = st.seated.get(who) if isinstance(who, str) else None
    if seated:
        problems.append(f"'{who}' is seated: a {act} is done standing "
                        f"(stand_up first)")
    me = st.fig(who) if isinstance(who, str) else None
    if me is not None and "lshoulder" not in me["joints"]:
        problems.append(f"'{who}' has no arms to {act} with (it is a "
                        f"biped's)")
        me = None
    bid = str(step.get("id") or f"{act}_{who}"
              + (f"_{prop}" if isinstance(prop, str) else "")).replace(
                  ".", "_")
    P = M._Plan(bid)

    def walk_to(x):
        """A walk to *x* when it is more than a step away; its frames."""
        if me is None or not walk_ok or abs(x - me["x"]) < 0.05:
            return 0
        n = fr["frames_walk"] or _acting.tempo(max(6, int(math.ceil(
            abs(x - me["x"]) / (WALK_SPEED * me["scale"]) * 15))), A)
        P.add({"action": "walk_to", "who": who, "x": _r(x), "frames": n})
        return n

    if act == "write_on":
        _write_on(step, st, P, problems, fr, who, prop, hand, me, world,
                  walk_to, then, M)
    elif act == "deal":
        _deal(step, st, P, problems, fr, who, prop, hand, me, world,
              walk_to, then, bid, M)
    elif act == "demonstrate":
        _demonstrate(step, st, P, problems, fr, who, prop, me, world,
                     then, bid, M)
    block = {"action": "parallel", "id": bid, "do": P.do, "_macro": act}
    if "beat" in step:
        block["beat"] = step["beat"]
    return block, problems, {}


# ── write_on ─────────────────────────────────────────────────────────────

def _write_on(step, st, P, problems, fr, who, prop, hand, me, world,
              walk_to, then, M):
    if not isinstance(prop, str):
        problems.append("'write_on' needs 'prop': the board")
        return
    ptype = M._ptype(world, prop)
    if ptype is not None and ptype not in ("blackboard", "chalkboard"):
        problems.append(f"'{prop}' (a {ptype}) is not a blackboard")
        return
    content = board_content(world, prop)
    rows = _ms.board_strokes(content) if content is not None else None
    item = step.get("item")
    if item is not None and not isinstance(item, str):
        problems.append(f"'item' must be an id of the board's content or "
                        f"\"all\", got {item!r}")
        item = None
    rec = M._record(world, prop) or {}
    n0 = int((rec.get("display") or {}).get("shown", 0) or 0)
    n1 = None
    if rows is not None:
        total = sum(n for _, _, n in rows)
        ids = [i for i, _, _ in rows]
        if item == "all":
            n1 = total
        elif item is not None:
            if item not in ids:
                problems.append(f"'{prop}' has no item '{item}' (its "
                                f"items: {', '.join(ids) or 'none'})")
                return
            n1 = _ms.strokes_through(content, item)
        else:
            run = 0
            for i, _, n in rows:
                run += n
                if run > n0:
                    n1 = run
                    break
        if n1 is None or n1 <= n0:
            what = f"'{item}' is" if item not in (None, "all") else \
                "everything is"
            problems.append(f"{what} already written on '{prop}' (wipe it "
                            f"with a prop_transition: \"display\": "
                            f"{{\"shown\": 0}})")
            return
    mob = st.mob(prop)
    strokes = getattr(mob, "pam_strokes", None) if mob is not None else None
    s, r, b = fr["frames_stroke"], fr["frames_reach"], fr["frames_back"]
    if me is None or not strokes or n1 is None:
        # (the validator: one step of each kind)
        P.add({"action": "morph", "who": who or "?",
               "pose": "standing_front", "frames": 3})
        cid = P.cid("s0")
        P.add({"action": "constrain", "id": cid, "type": "joint_to_point",
               "who": who or "?", "joint": hand, "point": [0.0, 0.0],
               "blend": r}, at=3)
        P.add({"action": "prop_transition", "prop": prop,
               "display": {"shown": (n1 if n1 is not None else n0 + 1)}},
              at=3 + r)
        P.add({"action": "release", "id": cid}, at=3 + r + 1)
        P.add({"action": "morph", "who": who or "?",
               "pose": then or "standing_front", "frames": b},
              at=3 + r + 1)
        return
    pts = []
    for m in strokes[n0:n1]:
        c = m.get_center()
        pts.append((float(c[0]), float(c[1])))
    # it stands with its writing shoulder a little short of the first
    # stroke, so that its body does not hide what it writes, and steps
    # sideways whenever the next stroke is out of its arm's reach
    front = st.posed(who, "standing_front") or me["joints"]
    sh = "rshoulder" if hand == "rwrist" else "lshoulder"
    side = 1 if hand == "rwrist" else -1
    lead = 0.3 * me["arm"]
    x_stand = me["x"] + (pts[0][0] - side * lead - front[sh][0])
    t = walk_to(x_stand)
    P.add({"action": "morph", "who": who, "pose": "standing_front",
           "frames": 3}, at=t)
    t += 3
    shx = pts[0][0] - side * lead           # where the shoulder is now
    shy = front[sh][1]
    prev = None
    for k, p in enumerate(pts):
        if math.hypot(p[0] - shx, p[1] - shy) > 0.92 * me["arm"] \
                and abs(p[0] - side * lead - shx) > 0.05:
            dx = p[0] - side * lead - shx
            P.add({"action": "morph", "who": who, "pose": "standing_front",
                   "dx": _r(dx), "frames": 3}, at=t)
            shx += dx
            t += 3
        cid = f"{P.bid}.s{n0 + k}"
        n = r if k == 0 else s
        P.add({"action": "constrain", "id": cid, "type": "joint_to_point",
               "who": who, "joint": hand, "point": _xy(p), "blend": n},
              at=t)
        if prev is not None:
            P.add({"action": "release", "id": prev}, at=t)
        P.add({"action": "prop_transition", "prop": prop,
               "display": {"shown": n0 + k + 1}}, at=t + n)
        prev = cid
        t += n
    t += 1
    P.add({"action": "release", "id": prev}, at=t)
    P.add({"action": "morph", "who": who, "pose": then or "standing_front",
           "frames": b}, at=t)


# ── deal ─────────────────────────────────────────────────────────────────

def _deal(step, st, P, problems, fr, who, prop, hand, me, world, walk_to,
          then, bid, M):
    deck = step.get("deck")
    if not isinstance(deck, str):
        problems.append("'deal' needs 'deck': the deck the card comes from")
        return
    dtype = M._ptype(world, deck)
    if dtype is not None and dtype != "deck":
        problems.append(f"'{deck}' (a {dtype}) is not a deck")
    card = prop if isinstance(prop, str) else next_card(world, deck)
    if card is None:
        if world is not None and deck in getattr(world, "props", {}):
            problems.append(f"no card waits in '{deck}' (declare a card "
                            f"with \"attached\": {{\"to\": \"{deck}\", "
                            f"\"mode\": \"in\", \"hidden\": true}})")
            return
        card = "?"
    ctype = M._ptype(world, card)
    if ctype is not None and ctype not in ("card", "playing_card",
                                           "index_card"):
        problems.append(f"'{card}' (a {ctype}) is not a card")
    for k in ("face_up",):
        if k in step and not isinstance(step[k], bool):
            problems.append(f"'{k}' must be true or false, got {step[k]!r}")
    has_to = isinstance(step.get("to"), str)
    has_x = step.get("x") is not None
    if not has_to and not has_x:
        problems.append("'deal' needs 'to' (a character or a prop) or 'x' "
                        "(and 'y'): where the card goes")
    r, b, out = fr["frames_reach"], fr["frames_back"], fr["frames_out"]
    f = me["facing"] if me else 1
    top = st.socket(deck, "top") if me is not None else None
    t = 0
    if me is not None and top is not None:
        f = 1 if top[0] >= me["x"] else -1
        sh = me["joints"]["rshoulder" if hand == "rwrist" else "lshoulder"]
        if math.hypot(top[0] - sh[0], top[1] - sh[1]) > 0.9 * me["arm"]:
            # it steps up to where the deck is a forearm in front of it
            t = walk_to(top[0] - f * 0.55 * me["arm"])
    side = "" if f > 0 else "_left"
    stand = "standing_side_right" if f > 0 else "standing_side_left"
    cid = P.cid("reach")
    if top is not None:
        # the pose that brings the shoulder within an arm of the deck:
        # upright for one at the waist or above, bent for one lower
        x_at = top[0] - f * 0.55 * me["arm"] if t else me["x"]
        tail = "_r" if hand == "rwrist" else "_l"
        reach_pose = "offer_r"
        sh_name = "rshoulder" if hand == "rwrist" else "lshoulder"
        for name in ("offer_r", "bend_reach" + tail, "bend_low" + tail,
                     "crouch_reach" + tail):
            reach_pose = name
            here = st.posed(who, name + side, x=x_at)
            if here is None or math.dist(here[sh_name], top) \
                    <= 0.95 * me["arm"]:
                break
        P.add({"action": "morph", "who": who, "pose": reach_pose + side,
               "frames": r}, at=t)
        P.add({"action": "constrain", "id": cid, "type": "joint_to_point",
               "who": who, "joint": hand, "point": _xy(top), "blend": r},
              at=t)
    else:
        P.add({"action": "morph", "who": who or "?",
               "pose": "offer_r" + side, "frames": r}, at=t)
        P.add({"action": "constrain", "id": cid, "type": "joint_to_point",
               "who": who or "?", "joint": hand, "point": [0.0, 0.0],
               "blend": r}, at=t)
    t += r
    # the card leaves the deck (the produce macro), and the hand flicks
    made = {"action": "produce", "prop": card, "from": deck,
            "frames_out": out, "id": f"{bid}_card"}
    for k in ("to", "socket", "x", "y", "spin", "arc"):
        if k in step:
            made[k] = step[k]
    if fr["frames_fly"]:
        made["frames_fly"] = fr["frames_fly"]
    if has_to and "socket" not in step and st.fig(step["to"]) is not None:
        # a card dealt to somebody goes to a hand, if it has one
        if st.fig_socket(step["to"], "hand_r") is not None:
            made["socket"] = "hand_r"
    blk, probs, _ = M.expand(made, st)
    problems += probs
    end = t
    for s in blk["do"]:
        a = t + int(s.get("at", 0))
        P.add({k: v for k, v in s.items() if k != "at"}, at=a)
        end = max(end, a + int(s.get("frames", 0)))
    rec = M._record(world, deck) or {}
    left = (rec.get("display") or {}).get("count")
    if isinstance(left, int) and left > 0:
        P.add({"action": "prop_transition", "prop": deck,
               "display": {"count": left - 1}}, at=t + 1)
    if step.get("face_up") is True:
        P.add({"action": "prop_transition", "prop": card,
               "display": {"face": 1}}, at=max(t + out, (t + out + end) // 2))
    P.add({"action": "release", "id": cid}, at=t + out)
    P.add({"action": "morph", "who": who or "?",
           "pose": "throw_follow" + side, "frames": 2}, at=t + out)
    P.add({"action": "morph", "who": who or "?", "pose": then or stand,
           "frames": b}, at=t + out + 2)


# ── demonstrate ──────────────────────────────────────────────────────────

def _demonstrate(step, st, P, problems, fr, who, prop, me, world, then,
                 bid, M):
    from pam import gesture_macros as G
    if not isinstance(prop, str):
        problems.append("'demonstrate' needs 'prop': what is shown")
        return
    points = step.get("points")
    if points is None:
        points = [None]
    if not (isinstance(points, list) and points and all(
            p is None or isinstance(p, str) for p in points)):
        problems.append(f"'points' must be a list of named places of "
                        f"'{prop}', got {points!r}")
        points = [None]
    mark = step.get("mark", False)
    if not isinstance(mark, bool):
        problems.append(f"'mark' must be true or false, got {mark!r}")
        mark = False
    ptype = M._ptype(world, prop)
    if mark and ptype is not None and ptype != "graph":
        problems.append(f"'mark' is for a graph; '{prop}' is a {ptype}")
        mark = False
    rec = M._record(world, prop) or {}
    disp = dict(rec.get("display") or {})
    spec = (getattr(world, "specs", None) or {}).get(prop) \
        if world is not None else None
    nv = ne = None
    if ptype == "graph" and isinstance(spec, dict):
        V, E, _ = _ms.graph_spec(spec.get("layout"), spec.get("n"),
                                 spec.get("m"), spec.get("vertices"),
                                 spec.get("edges"))
        nv, ne = len(V), len(E)
    h = fr["frames_hold"]
    t = 0
    last = None
    for k, name in enumerate(points):
        sub = {"action": "point", "who": who, "target": prop, "stay": True,
               "frames_reach": fr["frames_reach"], "id": f"{bid}_p{k}"}
        if name is not None:
            sub["socket"] = name
        for key in ("view", "turn"):
            if key in step:
                sub[key] = step[key]
        blk, probs, _ = G.expand(sub, st)
        problems += probs
        dur = 0
        for s in blk["do"]:
            a = t + int(s.get("at", 0))
            P.add({q: v for q, v in s.items() if q != "at"}, at=a)
            dur = max(dur, int(s.get("at", 0)) + int(s.get("frames", 0)))
            if s.get("action") == "constrain":
                if last is not None:
                    P.add({"action": "release", "id": last}, at=a)
                last = s["id"]
        t += max(dur, 1)
        if mark and isinstance(name, str) and len(name) > 1 \
                and name[0] in "ve" and name[1:].isdigit():
            q = int(name[1:])
            lim = nv if name[0] == "v" else ne
            if lim is not None and q >= lim:
                problems.append(f"'{prop}' has no "
                                f"{'vertex' if name[0] == 'v' else 'edge'} "
                                f"{q}")
            else:
                fld = "vertices" if name[0] == "v" else "edges"
                disp[fld] = int(disp.get(fld, 0) or 0) | (1 << q)
                new = {fld: disp[fld]}
                if name[0] == "v":
                    new["cursor"] = disp["cursor"] = q + 1
                P.add({"action": "prop_transition", "prop": prop,
                       "display": new}, at=t)
        P.add({"action": "wait", "frames": h}, at=t)
        t += h
    if last is not None:
        P.add({"action": "release", "id": last}, at=t)
    back = then
    if back is None:
        back = "standing_side_right"
        if me is not None:
            if G.view_of(me["fig"]) == "front" and step.get("view") != "side":
                back = "standing_front"
            else:
                tgt = G.target_xy(st, prop)
                f = me["facing"] if tgt is None else (
                    1 if tgt[0] >= me["x"] else -1)
                back = "standing_side_right" if f > 0 \
                    else "standing_side_left"
    P.add({"action": "morph", "who": who or "?", "pose": back,
           "frames": fr["frames_back"]}, at=t)
    if mark and disp.get("cursor"):
        P.add({"action": "prop_transition", "prop": prop,
               "display": {"cursor": 0}}, at=t + fr["frames_back"])
    ptr = G.held_pointer(world, who)
    if ptr is not None and last is not None:
        # the pointer goes back to how it was held
        P.add({"action": "prop_transition", "prop": ptr[0],
               "attached": {**ptr[2], "angle": _r(ptr[2].get("angle", 0.0))},
               "frames": fr["frames_back"]}, at=t)
