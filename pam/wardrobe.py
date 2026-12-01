"""
pam.wardrobe — garments, layering slots and outfits (Phase C2).

Phase C2 of ``pam-characters-wardrobe-props_plan.tex``.  *A garment is a
prop whose attachment is a body region.*  It keeps its identity and its
look while its attachment changes between being **worn** (on a socket
of a character's rig description), **held** (in a hand, or a dog's
mouth) and **placed** (on a prop, in one, or at rest on the stage).
Taking off a hat, handing it to someone and putting it on a dog are
attachment changes made by the Milestone 4 machinery
(``pam/prop_states.py``): they are recorded in the trace, and the
continuity ledger carries them from scene to scene.

This module imports nothing from Manim at import time, so the validator
and ``trace2blender.py`` can use the registry; the builders import
Manim when they are called.

Contents:
  The garment registry      GARMENTS: every garment type, its class,
                            socket, grip, slot, size and builder
  Garment states            the machines "garment" and "garment_pair",
                            and how a state follows the attachment
  Layering slots            SLOTS, mapped onto the depth system
  Outfits                   the cast entry's "outfit", the "outfits"
                            sidecar block, library/outfits/
  Fitting a worn garment    size, tilt, mirror and slot on every frame
  Builders                  what each garment looks like in Manim
  The existing mechanisms   attach_gloves, attach_shoes,
                            attach_torso_icon, attach_name_tag, the dog
                            harness, face-builder hats, on_head_of and
                            on_torso_of, now reached through this module

The garment registry
--------------------
``GARMENTS`` maps a garment type (the ``type`` of a prop item) to::

    {"class":  "rigid"            one shape on one socket (Phase C2);
                                  "band" and "hull" come later
     "socket": "head_top"         where it is worn (on a rig without
                                  that socket it cannot be worn there)
     "pair":   {"l": "foot_l",    a pair: two parts, each worn on its
                "r": "foot_r"}    own socket (shoes, sandals, gloves)
     "grip":   "bottom"           which place of the garment goes on
                                  the socket ("bottom" of a hat; a
                                  shoe's "ankle"; default "center")
     "slot":   "hat_glasses"      its layering slot while it is worn
     "measure": "head", "fit": 0.9   its default size: fit x the
                                  wearer's head diameter ("head") or
                                  body scale ("body")
     "tilt":   "head"             it turns with the wearer's head
                                  (the neck-to-head bone; bipeds)
     "mirror": true               it is mirrored when its wearer faces
                                  left (an asymmetric shape: a cap's
                                  bill, a sandal's strap)
     "offset": [dx, dy]           (in head radii) from the socket, in
                                  the wearer's frame (glasses)
     "model":  "cap"              what trace2blender.py builds
     "legacy": [...]}             the existing mechanisms it replaces

Garment items
-------------
A garment is declared as a prop item, like any other prop::

    {"action": "props", "items": {
       "bob_hat": {"type": "hat", "color": "#333333",
                   "attached": {"to": "bob", "mode": "worn"}}}}

and moved with ``prop_transition`` (or ``reparent_prop`` with an
attachment object)::

    {"action": "prop_transition", "prop": "bob_hat",
     "attached": {"to": "alice", "socket": "hand_r"}, "frames": 8}
    {"action": "prop_transition", "prop": "bob_hat",
     "attached": {"to": "rex", "mode": "worn"}, "frames": 10}

Keys a garment item adds to a prop item: ``size`` (its width, in stage
units; default: fitted to the first character it is attached to),
``style``, ``color``, ``stroke``, ``text`` (a name tag).

``"mode": "worn"`` (new) puts a garment on its wearer.  With no
``socket`` and no ``joint`` it is worn on the garment's own socket (a
hat on ``head_top``, a collar on ``collar``) and by its own grip.  A
pair, given one attachment, is worn with each part on its own socket;
its parts can also be moved one by one (``"prop": "abe_sandals.l"``).
Only a garment can be worn, and only by a character whose rig has the
``wear`` capability.

Garment states
--------------
A garment is a stateful prop.  Its state follows its attachment::

    worn     mode "worn"
    held     mode "held" (in a hand, a dog's mouth)
    placed   mode "on", "in" or "free" (on a prop, in one, at rest)

A ``prop_transition`` that moves a garment and gives no ``to`` puts it
in the state its new attachment means; a ``to`` that disagrees with the
attachment is an error.  A pair is ``worn``, ``held`` or ``placed`` when
both its parts are, and ``mixed`` otherwise (one sandal off).  Hats get
more states in Phase C2b (crooked, over the eyes).

Layering slots
--------------
Draw order inside a character, from back to front (Carbon's proposal,
plan Section "Layering")::

    far_limb, far_sleeve, cape_tail, torso, torso_garment, collar_tie,
    head_face, hat_glasses, held_prop, near_limb, near_sleeve

A slot is a small fractional z offset above the wearer's depth
(``SLOT_Z``), extending what ``figure.apply_depth_z`` does for faces,
torso icons, gloves and shoes.  The figure's body is one layer (its
``depth``), so slots before ``torso`` draw behind the whole body and
the others in front of it, in slot order; the existing attachments keep
the small offsets they have always had (0.001 to 0.008), below every
garment slot in front of the body.  Far and near limbs swap when the
figure turns (Phase C3, with sleeves); a pair is worn in ``near_limb``.

Outfits
-------
A cast entry may name an outfit (new key, Phase C2)::

    "abraham": {"figure_type": "human", ..., "outfit": "shepherd"}
    "bob":     {..., "outfit": [{"type": "hat", "color": "#333"},
                                {"type": "gloves", "color": "#c33"}]}

An outfit is a list of garment items (each without ``attached``: they
are worn).  A named outfit is looked up in ``outfits`` blocks (in the
scene or the sidecar)::

    {"action": "outfits", "outfits": {"shepherd": [
        {"type": "sandals", "color": "#7a5230"},
        {"type": "collar",  "color": "#d8c8a0"}]}}

and then in ``library/outfits/<name>.json`` (an object with
``"garments"``).  Each garment becomes a prop named
``<character>_<type>`` (or the item's ``name``), worn by the character
when the scene opens.  In a project with a continuity ledger, the
outfits of the sidecar's cast are props of the ledger: a hat taken off
in Scene 1 is still off when Scene 2 opens.
"""
from __future__ import annotations

import copy
import json
import math
import os

# ── the registry ─────────────────────────────────────────────────────────

CLASSES = ("rigid", "band", "hull", "loose")

GARMENTS = {
    # ── head ──
    "hat": {
        "class": "rigid", "socket": "head_top", "grip": "bottom",
        "slot": "hat_glasses", "measure": "head", "fit": 0.9,
        "tilt": "head", "model": "hat",
        "builder": "pam.props_carried:build_hat",
        "legacy": ["spawn_prop with on_head_of"],
    },
    "delivery_cap": {
        "class": "rigid", "socket": "head_top", "grip": "bottom",
        "slot": "hat_glasses", "measure": "head", "fit": 0.95,
        "tilt": "head", "mirror": True, "model": "cap",
        "builder": "pam.props_accessories:build_delivery_cap",
        "legacy": ["spawn_prop with on_head_of"],
    },
    "cap": {
        "class": "rigid", "socket": "head_top", "grip": "bottom",
        "slot": "hat_glasses", "measure": "head", "fit": 0.95,
        "tilt": "head", "mirror": True, "model": "cap",
    },
    "crown": {
        "class": "rigid", "socket": "head_top", "grip": "bottom",
        "slot": "hat_glasses", "measure": "head", "fit": 0.8,
        "tilt": "head", "model": "crown",
    },
    "glasses": {
        "class": "rigid", "socket": "head", "grip": "center",
        "slot": "hat_glasses", "measure": "head", "fit": 0.75,
        "tilt": "head", "mirror": True, "offset": [0.22, 0.12],
        "model": "glasses",
    },
    # ── neck and chest ──
    "collar": {
        "class": "rigid", "socket": "collar", "grip": "center",
        "slot": "collar_tie", "measure": "head", "fit": 0.6,
        "model": "collar",
    },
    "bow_tie": {
        "class": "rigid", "socket": "collar", "grip": "center",
        "slot": "collar_tie", "measure": "head", "fit": 0.55,
        "model": "bow_tie",
    },
    "name_tag": {
        "class": "rigid", "socket": "chest", "grip": "center",
        "slot": "torso_garment", "measure": "body", "fit": 0.55,
        "model": "name_tag",
        "builder": "pam.props_accessories:build_name_tag",
        "legacy": ["attach_name_tag", "attach_torso_icon (name_tag)",
                   "spawn_prop with on_torso_of"],
    },
    # ── hands and feet: pairs ──
    "gloves": {
        "class": "rigid", "pair": {"l": "hand_l", "r": "hand_r"},
        "grip": "center", "slot": "near_limb", "measure": "body",
        "fit": 0.22, "model": "glove",
        "legacy": ["attach_gloves"],
    },
    "shoes": {
        "class": "rigid", "pair": {"l": "foot_l", "r": "foot_r"},
        "grip": "ankle", "slot": "near_limb", "measure": "body",
        "fit": 0.32, "mirror": True, "model": "shoe",
        "legacy": ["attach_shoes", "cast shoe_color"],
    },
    "sandals": {
        "class": "rigid", "pair": {"l": "foot_l", "r": "foot_r"},
        "grip": "ankle", "slot": "near_limb", "measure": "body",
        "fit": 0.30, "mirror": True, "model": "sandal",
    },
}

# The existing mechanisms that are not garment types of their own: the
# wardrobe names them, builds them, and says what replaces them.  Their
# output is exactly what it was (see "The existing mechanisms" below).
LEGACY = {
    "attach_gloves":     {"garment": "gloves",
                          "builder": "legacy_glove"},
    "attach_shoes":      {"garment": "shoes",
                          "builder": "legacy_shoe"},
    "attach_torso_icon": {"garment": "name_tag",
                          "builder": "torso_icon_preset"},
    "attach_name_tag":   {"garment": "name_tag",
                          "builder": "name_tag_text"},
    "detach_gloves":     {"garment": "gloves"},
    "detach_shoes":      {"garment": "shoes"},
    "detach_torso_icon": {"garment": "name_tag"},
    "detach_name_tag":   {"garment": "name_tag"},
    "detach_harness":    {"garment": "harness",
                          "builder": "harness_polygon"},
    "harness":           {"garment": "harness (a cast style, "
                                     "cloth_style \"harness\")",
                          "builder": "harness_polygon"},
    "face_hat":          {"garment": "hat",
                          "builder": "pam.face_builder:_build_hat"},
    "face_hat_side":     {"garment": "hat",
                          "builder": "pam.face_builder:_build_hat_side"},
}

# Old clothing actions: still played as before, with a warning naming
# the garment that replaces them (decided in Revision 2 of the plan).
DEPRECATED_ACTIONS = {
    "attach_gloves":     "a 'gloves' garment",
    "detach_gloves":     "taking off a 'gloves' garment",
    "attach_shoes":      "a 'shoes' (or 'sandals') garment",
    "detach_shoes":      "taking off a 'shoes' garment",
    "attach_torso_icon": "a 'name_tag' garment",
    "detach_torso_icon": "taking off a 'name_tag' garment",
    "attach_name_tag":   "a 'name_tag' garment",
    "detach_name_tag":   "taking off a 'name_tag' garment",
    "detach_harness":    "taking off a garment (the harness becomes a "
                         "garment in Phase C3)",
}


def deprecation(action):
    """The warning for an old clothing action, or None."""
    use = DEPRECATED_ACTIONS.get(action)
    if use is None:
        return None
    return (f"'{action}' is deprecated; use {use} "
            f"(see pam/wardrobe.py); it still works as before")


# ── layering slots ───────────────────────────────────────────────────────

SLOTS = ("far_limb", "far_sleeve", "cape_tail", "torso", "torso_garment",
         "collar_tie", "head_face", "hat_glasses", "held_prop",
         "near_limb", "near_sleeve")
# z above the wearer's depth.  The figure's body is one layer at its
# depth; the existing attachments sit at +0.001 to +0.008
# (figure.DEPTH_ATTACH_Z_STEP); the garment slots in front of the body
# come after them, and every offset stays far below the spacing of two
# depths.
SLOT_Z = {"far_limb": -0.0008, "far_sleeve": -0.0006, "cape_tail": -0.0004,
          "torso": 0.0, "torso_garment": 0.0091, "collar_tie": 0.0092,
          "head_face": 0.0093, "hat_glasses": 0.0094, "held_prop": 0.0095,
          "near_limb": 0.0096, "near_sleeve": 0.0097}

# ── garment states ───────────────────────────────────────────────────────

WORN, HELD, PLACED, MIXED = "worn", "held", "placed", "mixed"
PLACED_MODES = ("on", "in", "free")

MACHINES = {
    "garment": {
        "initial": PLACED,
        "states": {
            WORN:   {"mode": ["worn"]},
            HELD:   {"mode": ["held"]},
            PLACED: {"mode": list(PLACED_MODES)},
        },
        "garment": True,
    },
    "garment_pair": {
        "parts": {"l": {"type": "garment_piece", "offset": [-0.1, 0.0]},
                  "r": {"type": "garment_piece", "offset": [0.1, 0.0]}},
        "initial": PLACED,
        "states": {
            WORN:   {"connected": False, "requires": {
                "l": {"mode": ["worn"]}, "r": {"mode": ["worn"]}}},
            HELD:   {"connected": False, "requires": {
                "l": {"mode": ["held"]}, "r": {"mode": ["held"]}}},
            PLACED: {"connected": False, "requires": {
                "l": {"mode": list(PLACED_MODES)},
                "r": {"mode": list(PLACED_MODES)}}},
            MIXED:  {"connected": False},
        },
        "garment": True,
    },
}


def spec_of(gtype):
    """The registry entry of garment type *gtype*, or None."""
    return GARMENTS.get(str(gtype or "").lower())


def is_garment(gtype):
    return spec_of(gtype) is not None


def is_pair(gtype):
    return bool((spec_of(gtype) or {}).get("pair"))


def machine_name(gtype):
    if not is_garment(gtype):
        return None
    return "garment_pair" if is_pair(gtype) else "garment"


def type_machines():
    """``{garment type: machine name}`` for prop_states.TYPE_MACHINE."""
    return {t: machine_name(t) for t in GARMENTS}


def state_of_mode(mode):
    if mode == "worn":
        return WORN
    if mode == "held":
        return HELD
    return PLACED


def derive_state(rec):
    """The state a garment's record means, from its attachments."""
    if "parts" in rec:
        states = {state_of_mode(((p.get("attached") or {}).get("mode")))
                  for p in (rec.get("parts") or {}).values()}
        return states.pop() if len(states) == 1 else MIXED
    return state_of_mode((rec.get("attached") or {}).get("mode"))


def wear_socket(gtype, part=None):
    """The socket a garment (or one part of a pair) is worn on."""
    g = spec_of(gtype) or {}
    if g.get("pair"):
        return g["pair"].get(part) if part else None
    return g.get("socket")


def fill_wear(gtype, raw, part=None):
    """*raw* (an attachment as written) with a worn garment's socket and
    grip filled in when it names neither a socket nor a joint."""
    if not isinstance(raw, dict) or raw.get("mode") != "worn":
        return raw
    g = spec_of(gtype)
    if g is None:
        return raw
    out = dict(raw)
    if not any(k in out for k in ("socket", "joint", "joints")):
        sk = wear_socket(gtype, part)
        if sk:
            out["socket"] = sk
    if "grip" not in out and "by" not in out \
            and g.get("grip", "center") != "center":
        out["grip"] = g["grip"]
    return out


def split_pair(gtype, raw):
    """One attachment for a whole pair, as ``{part: attachment}``: worn,
    each part on its own socket; otherwise both parts on the same place,
    side by side."""
    g = spec_of(gtype) or {}
    out = {}
    for part in (g.get("pair") or {}):
        a = dict(raw) if isinstance(raw, dict) else raw
        if isinstance(a, dict) and a.get("mode") != "worn" \
                and a.get("to") is not None and "offset" not in a:
            a["offset"] = [-0.06 if part == "l" else 0.06, 0.0]
        out[part] = fill_wear(gtype, a, part)
    return out


# ── outfits ──────────────────────────────────────────────────────────────

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTFIT_DIR = os.path.join(ROOT, "library", "outfits")
OUTFITS = "outfits"
GARMENT_KEYS = ("type", "name", "color", "stroke", "size", "style", "text",
                "label", "state", "attached")


def library_outfit(name, outfit_dir=None):
    path = os.path.join(outfit_dir or OUTFIT_DIR, f"{name}.json")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    g = data.get("garments") if isinstance(data, dict) else data
    return g if isinstance(g, list) else None


def outfit_blocks(actions):
    """``{outfit name: [garment item, ...]}`` from every ``outfits``
    block in *actions* (a later block wins)."""
    out = {}
    for s in actions if isinstance(actions, list) else ():
        if isinstance(s, dict) and s.get("action") == OUTFITS \
                and isinstance(s.get("outfits"), dict):
            for k, v in s["outfits"].items():
                if isinstance(v, dict) and isinstance(v.get("garments"),
                                                      list):
                    v = v["garments"]
                out[k] = v
    return out


def resolve_outfit(value, named, problems=None, where="outfit"):
    """The garment items of a cast entry's ``outfit``: a list, or the
    name of one in *named* or in the library."""
    bad = problems if problems is not None else []
    if isinstance(value, list):
        items = value
    elif isinstance(value, str):
        items = named.get(value)
        if items is None:
            items = library_outfit(value)
        if items is None:
            bad.append(("error", "unknown-outfit",
                        f"'{where}': no outfit '{value}' (in an "
                        f"'outfits' block or library/outfits/)"))
            return []
    else:
        bad.append(("error", "bad-outfit",
                    f"'{where}' must be a list of garments or an outfit "
                    f"name"))
        return []
    if not isinstance(items, list):
        bad.append(("error", "bad-outfit",
                    f"'{where}': an outfit is a list of garments"))
        return []
    return items


def outfit_items(char, value, named, problems=None):
    """``{prop name: item}`` for character *char*'s outfit: each garment
    worn by the character (unless the item says where it is)."""
    bad = problems if problems is not None else []
    out = {}
    for k, g in enumerate(resolve_outfit(value, named, bad,
                                         f"{char}.outfit")):
        where = f"{char}.outfit[{k}]"
        if not isinstance(g, dict) or not isinstance(g.get("type"), str):
            bad.append(("error", "bad-outfit",
                        f"'{where}' must be a garment item with a 'type'"))
            continue
        if not is_garment(g["type"]):
            bad.append(("error", "unknown-garment",
                        f"'{where}': '{g['type']}' is not a garment type "
                        f"(garments: {', '.join(sorted(GARMENTS))})"))
            continue
        for key in g:
            if key not in GARMENT_KEYS and not key.startswith("_"):
                bad.append(("warning", "unused-key",
                            f"'{where}.{key}' is not a key of a garment "
                            f"(keys: {', '.join(GARMENT_KEYS)})"))
        name = g.get("name") or f"{char}_{g['type']}"
        base, n = name, 2
        while name in out:
            name, n = f"{base}_{n}", n + 1
        item = {k: copy.deepcopy(v) for k, v in g.items() if k != "name"}
        item.setdefault("attached", {"to": char, "mode": "worn"})
        out[name] = item
    return out


def cast_outfits(actions, named=None, problems=None):
    """``{prop name: item}`` for every cast character with an
    ``outfit`` in *actions*."""
    named = outfit_blocks(actions) if named is None else named
    out = {}
    for s in actions if isinstance(actions, list) else ():
        if isinstance(s, dict) and s.get("action") == "cast" \
                and isinstance(s.get("characters"), dict):
            for char, spec in s["characters"].items():
                if isinstance(spec, dict) and "outfit" in spec:
                    out.update(outfit_items(char, spec["outfit"], named,
                                            problems))
    return out


def expand_outfits(actions, problems=None):
    """*actions* with the garments of every cast outfit declared in one
    ``props`` step right after the last ``cast`` step (garments the
    scene, or the continuity ledger, already declares are left alone).
    The same list when no character has an outfit."""
    if not isinstance(actions, list):
        return actions
    items = cast_outfits(actions, problems=problems)
    if not items:
        return actions
    declared = set()
    last_cast = -1
    for k, s in enumerate(actions):
        if not isinstance(s, dict):
            continue
        a = s.get("action")
        if a == "cast":
            last_cast = k
        elif a in ("props", "scene_props") and isinstance(s.get("items"),
                                                          dict):
            declared |= set(s["items"])
        elif a == "spawn_prop" and isinstance(s.get("prop"), str):
            declared.add(s["prop"])
    items = {n: v for n, v in items.items() if n not in declared}
    if not items:
        return actions
    out = list(actions)
    out.insert(last_cast + 1, {"action": "props", "rt": 0.0,
                               "items": items, "_outfits": True})
    return out


# ── fitting a worn garment (needs a live figure) ─────────────────────────

def _head_diameter(fig):
    from pam import rigs as _rigs
    try:
        return 2.0 * _rigs._rim_radius(fig, "head", False)
    except Exception:
        return 0.56


def _body_scale(fig):
    from pam import rigs as _rigs
    try:
        return float(_rigs._scale_of(fig, _rigs.rig_for(fig))[1])
    except Exception:
        return 1.0


def fitted_width(gtype, fig=None):
    """A garment's default width on *fig* (None: a human at scale 1)."""
    g = spec_of(gtype) or {}
    k = float(g.get("fit", 1.0))
    if g.get("measure") == "head":
        return k * (_head_diameter(fig) if fig is not None else 0.56)
    return k * (_body_scale(fig) if fig is not None else 1.0)


def cast_measures(spec):
    """``(head diameter, body scale)`` of a character from its cast
    entry alone, without building it: what a garment is fitted to.  A
    figure's head circle has the size of its build (it does not change
    with the figure's ``scale``); its body scale is ``scale.sy``."""
    spec = spec if isinstance(spec, dict) else {}
    ft = str(spec.get("figure_type") or "human").lower()
    style = spec.get("style") if isinstance(spec.get("style"), dict) else {}
    if ft in ("dog", "quadruped"):
        return 2.0 * float(style.get("head_radius", 0.22)), 1.0
    if ft == "cat":
        k = float(spec.get("size", 1.0) or 1.0)
        return 2.0 * 0.25 * k, k
    hr = style.get("head_radius")
    if not isinstance(hr, (int, float)):
        try:
            from pam.builds import get_build
            hr = get_build(spec.get("build") or "default")[
                "proportions"].get("head_radius", 0.28)
        except Exception:
            hr = 0.28
    sc = spec.get("scale")
    sy = float(sc.get("sy", 1.0)) if isinstance(sc, dict) else 1.0
    h = spec.get("height", 1.0)
    if isinstance(h, (int, float)) and not isinstance(h, bool):
        sy *= float(h)
    return 2.0 * float(hr), sy


def width_for(gtype, cast_spec=None):
    """A garment's width when it is fitted to the character of
    *cast_spec* (None: a human of the default build at scale 1)."""
    g = spec_of(gtype) or {}
    head, body = cast_measures(cast_spec) if cast_spec is not None \
        else (0.56, 1.0)
    k = float(g.get("fit", 1.0))
    return round(k * (head if g.get("measure") == "head" else body), 4)


def bone_angle(fig, a="neck", b="head"):
    """The direction of the bone from joint *a* to *b*, in degrees."""
    dots = getattr(fig, "dots", None) or {}
    if a not in dots or b not in dots:
        return None
    p, q = dots[a].get_center(), dots[b].get_center()
    return math.degrees(math.atan2(float(q[1] - p[1]), float(q[0] - p[0])))


def tilt_of(fig, gtype):
    """How far a worn garment is turned by its wearer's head (degrees),
    or None when it does not turn.  The neck-to-head bone of a biped is
    upright at rest; a quadruped's hat stays level (its head does not
    sit on its neck the way a biped's does)."""
    g = spec_of(gtype) or {}
    if g.get("tilt") != "head":
        return None
    from pam import rigs as _rigs
    try:
        fam = _rigs.rig_for(fig).get("family")
    except Exception:
        fam = None
    if fam != "biped":
        return 0.0
    ang = bone_angle(fig)
    return 0.0 if ang is None else ang - 90.0


def facing_sign(fig):
    return -1.0 if str(getattr(fig, "facing", "right")).lower() == "left" \
        else 1.0


def offset_of(gtype, fig):
    """A garment's offset from its socket on *fig* (``[dx, dy]``), in
    stage units: the registry's offset, in head radii, mirrored when the
    wearer faces left."""
    g = spec_of(gtype) or {}
    off = g.get("offset")
    if not off or fig is None:
        return None
    r = _head_diameter(fig) / 2.0
    return [facing_sign(fig) * float(off[0]) * r, float(off[1]) * r]


def sized_width(rec, part=None):
    """The width the books keep for a garment (a pair: each part)."""
    v = (rec or {}).get("size")
    return float(v) if isinstance(v, (int, float)) else None


def size_mob(mob, width):
    """Scale a garment's mobject (its builder drew it at some width) to
    *width*, about its grip, once."""
    if getattr(mob, "pam_sized", False):
        return
    w = float(mob.width) or 1.0
    k = float(width) / w
    if abs(k - 1.0) > 1e-9:
        mob.scale(k)
    mob.pam_sized = True
    model = getattr(mob, "pam_model", None)
    if isinstance(model, dict):
        model["size"] = [round(float(mob.width), 4),
                         round(float(mob.height), 4)]


def mirror_mob(mob, sign, about):
    """Mirror *mob* about the vertical through *about* so that it faces
    the way *sign* says (+1 right, -1 left)."""
    import numpy as np
    cur = float(getattr(mob, "pam_mirror", 1.0) or 1.0)
    if cur == sign:
        return False
    mob.flip(np.array([0.0, 1.0, 0.0]),
             about_point=np.array([about[0], about[1], 0.0]))
    mob.pam_mirror = sign
    return True


def fit(mgr, link):
    """Fit a garment on its attachment for this frame (called by the
    StateManager before it places the garment).  Sizes it once (to the
    character it is first attached to), puts it in its layering slot,
    and, while it is worn, mirrors it with its wearer's facing.
    Returns ``(angle, offset, mirrored)``: the turn the wearer's head
    gives it (None: as it is), an extra ``[dx, dy]`` from the socket
    (None: none), and whether it was mirrored on this frame."""
    mob = link.mob
    info = getattr(mob, "pam_garment", None) or {}
    gtype = info.get("type")
    att = link.attach or {}
    fig = mgr.get_fig(att.get("to")) \
        if att.get("kind") == "character" else None
    if fig is not None and getattr(fig, "dots", None) is None:
        fig = None
    if getattr(mob, "pam_sized", True) is False:
        size_mob(mob, fitted_width(gtype, fig))
        # the books keep its size: the ledger carries it to the next
        # scene, where the garment keeps it whoever has it first
        base = str(link.target).split(".")[0]
        rec = mgr.world.props.get(base)
        if rec is not None and "size" not in rec:
            rec["size"] = round(float(mob.width), 4)
    if fig is None:
        return None, None, False
    g = spec_of(gtype) or {}
    if att.get("mode") != "worn":
        if att.get("mode") == "held":
            set_slot(mob, fig, "held_prop")
        return None, None, False
    set_slot(mob, fig, g.get("slot"))
    flipped = False
    if g.get("mirror"):
        about = None
        pt = getattr(mob, "pam_point", None)
        if callable(pt):
            about = pt("grip")
        if about is None:
            c = mob.get_center()
            about = (float(c[0]), float(c[1]))
        flipped = mirror_mob(mob, facing_sign(fig), about)
    return tilt_of(fig, gtype), offset_of(gtype, fig), flipped


def garments_of(scene, who):
    """The garment mobjects character *who* wears or holds on stage now
    (its fade_out fades them with it)."""
    mgr = getattr(scene, "_pam_prop_states", None)
    if mgr is None:
        return []
    out = []
    for link in list(mgr.links.values()):
        att = link.attach or {}
        if att.get("to") != who or att.get("kind") != "character" \
                or getattr(link.mob, "pam_garment", None) is None:
            continue
        if link.mob in scene.mobjects and link.shown is not False:
            out.append(link.mob)
    return out


TILT_EPS = 0.25         # degrees: a smaller change of tilt is not drawn


def set_slot(mob, fig, slot):
    """Put a worn garment in its layering slot above its wearer."""
    if not hasattr(mob, "set_z_index"):
        return
    z = float(getattr(fig, "depth", 0.0) or 0.0) + SLOT_Z.get(slot, 0.0)
    if abs(float(getattr(mob, "z_index", 0.0)) - z) > 1e-12:
        mob.set_z_index(z)


# ── builders (Manim) ─────────────────────────────────────────────────────
#
# Every builder draws the garment with its grip at (x, y) and a given
# width, stamps the usual prop attributes, and tells the tracer what to
# build in Blender (``pam_model``).  The garment's size can change once,
# when it is first fitted to a wearer (``size_mob``).

DEFAULT_STROKE = "#18120c"      # figure._BAND_DEFAULT_STROKE


def _stamp(group, name, gtype, x, y, grip_xy=None, points=None, **model):
    from pam.props_core import _attach_pam_attrs
    _attach_pam_attrs(group, name, gtype, x, y, surface_y=y)
    group.pam_garment = {"type": gtype}
    pts = dict(points or {})
    if grip_xy is not None:
        base = group.get_center()
        rel = (float(grip_xy[0] - base[0]), float(grip_xy[1] - base[1]))
        h0 = float(group.height) or 1.0
        w0 = float(group.width) or 1.0

        # a named point stays where it is on the garment as it is
        # scaled, moved or mirrored (relative to its bounding box)
        def _grip(_m=group, _rel=rel, _w=w0, _h=h0):
            c = _m.get_center()
            sx = float(getattr(_m, "pam_mirror", 1.0) or 1.0)
            return (float(c[0]) + sx * _rel[0] * float(_m.width) / _w,
                    float(c[1]) + _rel[1] * float(_m.height) / _h)
        pts["grip"] = _grip
        pts.setdefault("ankle", _grip)

    def _point(key, _pts=pts):
        f = _pts.get(key)
        return f() if callable(f) else None
    group.pam_point = _point
    group.pam_model = {"kind": "garment", "garment": gtype, **model}
    return group


def _build(name, gtype, x=0.0, y=0.0, color=None, size=None, style=None,
           stroke=None, text=None, **kw):
    """The builder of every new garment type (not pairs)."""
    import numpy as np
    from manim import (VGroup, Polygon, Ellipse, Circle, Line, Arc,
                       RoundedRectangle, ArcBetweenPoints)
    w = float(size) if size else fitted_width(gtype)
    sk = stroke or DEFAULT_STROKE
    P = lambda dx, dy: np.array([x + dx * w, y + dy * w, 0.0])
    if gtype == "cap":
        c = color or "#2a4a8a"
        dome = ArcBetweenPoints(P(-0.5, 0.0), P(0.5, 0.0), angle=-math.pi)
        dome = Polygon(*[dome.point_from_proportion(t)
                         for t in np.linspace(0, 1, 17)])
        dome.set_fill(c, 1.0).set_stroke(sk, 1.6)
        bill = Polygon(P(0.3, 0.0), P(0.85, -0.02), P(0.82, 0.07),
                       P(0.3, 0.08))
        bill.set_fill(c, 1.0).set_stroke(sk, 1.6)
        g = VGroup(dome, bill)
        grip = P(0.0, 0.0)
    elif gtype == "crown":
        c = color or "#e0b030"
        pts = [P(-0.5, 0.0), P(-0.5, 0.42), P(-0.3, 0.22), P(-0.15, 0.5),
               P(0.0, 0.25), P(0.15, 0.5), P(0.3, 0.22), P(0.5, 0.42),
               P(0.5, 0.0)]
        band = Polygon(*pts).set_fill(c, 1.0).set_stroke(sk, 1.6)
        gems = VGroup(*[Circle(radius=0.045 * w).set_fill("#b3261e", 1.0)
                        .set_stroke(sk, 0.8).move_to(P(dx, 0.1))
                        for dx in (-0.25, 0.0, 0.25)])
        g = VGroup(band, gems)
        grip = P(0.0, 0.0)
    elif gtype == "glasses":
        c = color or "#222222"
        r = 0.21 * w
        lens = [Circle(radius=r).move_to(P(dx, 0.0)) for dx in (-0.27, 0.27)]
        for L in lens:
            L.set_fill("#cfe8f0", 0.35).set_stroke(c, 2.0)
        bridge = Line(P(-0.06, 0.03), P(0.06, 0.03)).set_stroke(c, 2.0)
        arm = Line(P(0.48, 0.02), P(0.62, 0.06)).set_stroke(c, 2.0)
        g = VGroup(*lens, bridge, arm)
        grip = P(0.0, 0.0)
    elif gtype == "collar":
        c = color or "#c0392b"
        band = RoundedRectangle(width=w, height=0.24 * w,
                                corner_radius=0.1 * w).move_to(P(0, 0))
        band.set_fill(c, 1.0).set_stroke(sk, 1.6)
        tag = Circle(radius=0.08 * w).move_to(P(0.0, -0.2))
        tag.set_fill("#e0b030", 1.0).set_stroke(sk, 1.0)
        g = VGroup(band, tag)
        grip = P(0.0, 0.0)
    elif gtype == "bow_tie":
        c = color or "#b3261e"
        left = Polygon(P(-0.5, 0.25), P(-0.5, -0.25), P(0.0, 0.0))
        right = Polygon(P(0.5, 0.25), P(0.5, -0.25), P(0.0, 0.0))
        for s in (left, right):
            s.set_fill(c, 1.0).set_stroke(sk, 1.4)
        knot = Circle(radius=0.1 * w).move_to(P(0, 0))
        knot.set_fill(c, 1.0).set_stroke(sk, 1.4)
        g = VGroup(left, right, knot)
        grip = P(0.0, 0.0)
    else:
        raise ValueError(f"no builder for garment '{gtype}'")
    g.pam_sized = bool(size)       # else fitted to its first wearer
    return _stamp(g, name, gtype, x, y, grip_xy=grip,
                  colors={"fill": color or None, "stroke": sk},
                  size=[round(float(g.width), 4), round(float(g.height), 4)],
                  style=style)


def _wrap_legacy(builder):
    """A builder for a garment type that already had a prop builder (a
    hat, a delivery cap, a name tag): the same drawing, scaled to
    ``size`` when an item gives one.  It becomes a garment (``adopt``)
    only when it is declared as one, so a hat spawned the old way is
    traced exactly as before."""
    def build(name, x=0.0, y=0.0, size=None, **kw):
        mob = builder(name=name, x=x, y=y, **kw)
        if size:
            mob.pam_grip0 = (float(x), float(y))
            size_mob(mob, float(size))
        return mob
    return build


def adopt(mob, gtype):
    """Make a prop built by an existing builder (a hat, a delivery cap,
    a name tag) a garment: its grip, and what Blender builds.  Called
    when it is declared as a stateful garment."""
    if getattr(mob, "pam_garment", None) is not None:
        return mob
    g = spec_of(gtype) or {}
    grip = None
    if g.get("grip") == "bottom":
        import numpy as np
        b = mob.get_bottom()
        grip = np.array([float(mob.get_center()[0]), float(b[1]), 0.0])
    pts = {}
    if grip is not None:
        base = mob.get_center()
        rel = (float(grip[0] - base[0]), float(grip[1] - base[1]))
        w0, h0 = float(mob.width) or 1.0, float(mob.height) or 1.0

        def _grip(_m=mob, _rel=rel, _w=w0, _h=h0):
            c = _m.get_center()
            sx = float(getattr(_m, "pam_mirror", 1.0) or 1.0)
            return (float(c[0]) + sx * _rel[0] * float(_m.width) / _w,
                    float(c[1]) + _rel[1] * float(_m.height) / _h)
        pts["grip"] = _grip

    def _point(key, _pts=pts):
        f = _pts.get(key)
        return f() if callable(f) else None
    mob.pam_point = _point
    mob.pam_garment = {"type": gtype}
    col = {}
    try:
        col = {"fill": _hex(mob.submobjects[-1].get_fill_color()),
               "stroke": _hex(mob.submobjects[0].get_stroke_color())}
    except Exception:
        pass
    mob.pam_model = {"kind": "garment", "garment": gtype, "colors": col,
                     "size": [round(float(mob.width), 4),
                              round(float(mob.height), 4)]}
    if not getattr(mob, "pam_sized", False):
        mob.pam_sized = False
    return mob


def _hex(c):
    try:
        return c.to_hex()
    except Exception:
        return None


def build_pair(name, type="shoes", x=0.0, y=0.0, color=None, size=None,
               stroke=None, **kw):
    """A pair (shoes, sandals, gloves): a group of two parts, ``l`` and
    ``r``, each a garment piece of its own (``pam_parts``)."""
    import numpy as np
    from manim import VGroup
    gtype = str(type).lower()
    w = float(size) if size else fitted_width(gtype)
    sk = stroke or DEFAULT_STROKE
    parts = {}
    for side, dx in (("l", -0.6), ("r", 0.6)):
        if gtype == "gloves":
            m = legacy_glove(color or "#cc3333", w, stroke_color=sk)
            m.move_to(np.array([x + dx * w, y, 0.0]))
            grip = m.get_center()
        elif gtype == "shoes":
            m, y_drop = legacy_shoe(color or "#3a2a14", w, stroke_color=sk)
            m.move_to(np.array([x + dx * w, y - y_drop, 0.0]))
            grip = np.array([x + dx * w, y, 0.0])
        else:
            m, grip = sandal(color or "#7a5230", w, x + dx * w, y, sk)
        _stamp(m, f"{name}.{side}", "garment_piece", float(grip[0]),
               float(grip[1]), grip_xy=grip, side=side, of=gtype,
               colors={"fill": color, "stroke": sk},
               size=[round(float(m.width), 4), round(float(m.height), 4)])
        m.pam_garment = {"type": gtype, "part": side}
        m.pam_part_of, m.pam_part = name, side
        m.pam_sized = bool(size)    # else fitted to its first wearer
        parts[side] = m
    g = VGroup(parts["l"], parts["r"])
    from pam.props_core import _attach_pam_attrs
    _attach_pam_attrs(g, name, gtype, x, y, surface_y=y)
    g.pam_parts = parts
    g.pam_composite = True          # (traced as its two parts)
    g.pam_garment = {"type": gtype}
    return g


def sandal(color, length, x, y, stroke=DEFAULT_STROKE):
    """A sandal: a thin sole under the ankle and a strap over the foot,
    the toe toward +x.  Returns (mobject, grip point)."""
    import numpy as np
    from manim import VGroup, RoundedRectangle, ArcBetweenPoints
    h = 0.14 * length
    sole = RoundedRectangle(width=length, height=h, corner_radius=h * 0.45)
    sole.set_fill(color, 1.0).set_stroke(stroke, 1.6)
    sole.move_to(np.array([x + 0.18 * length, y - 0.30 * length, 0.0]))
    strap = ArcBetweenPoints(np.array([x - 0.12 * length, y - 0.24 * length, 0]),
                             np.array([x + 0.42 * length, y - 0.24 * length, 0]),
                             angle=-1.9)
    strap.set_stroke(color, 4.0)
    return VGroup(sole, strap), np.array([x, y, 0.0])


# ── the existing mechanisms, moved under the wardrobe ────────────────────
#
# These builders are the code the existing actions always ran, moved
# here; figure.py, actions.py and face_builder.py call them, and they
# draw exactly what they drew before (the golden traces check it).

def legacy_glove(color, size, stroke_color=DEFAULT_STROKE, stroke_width=2.0):
    """``attach_gloves``: a mitten ellipse, *size* wide and 0.85 of that
    high."""
    from manim import Ellipse
    glove = Ellipse(width=size, height=0.85 * size)
    glove.set_fill(color=color, opacity=1.0)
    glove.set_stroke(color=stroke_color, width=stroke_width)
    return glove


def legacy_shoe(color, size, stroke_color=DEFAULT_STROKE, stroke_width=2.0):
    """``attach_shoes``: an ellipse *size* long and 0.40 of that high,
    drawn with the ankle 60% up its short axis.  Returns (shoe, y_drop):
    the shoe's center is *y_drop* below the ankle."""
    from manim import Ellipse
    height = 0.40 * size
    shoe = Ellipse(width=size, height=height)
    shoe.set_fill(color=color, opacity=1.0)
    shoe.set_stroke(color=stroke_color, width=stroke_width)
    return shoe, 0.30 * height


def torso_icon_preset(preset, step):
    """``attach_torso_icon``: a torso icon from a named preset, or None
    for an unknown one (only ``name_tag``)."""
    if preset != "name_tag":
        return None
    from manim import Text, RoundedRectangle, VGroup, BOLD
    text = step.get("text", "NAME")
    fill = step.get("fill", "#f0e4b8")
    stroke = step.get("stroke", "#3a2a14")
    scale = float(step.get("scale", 1.0))
    label = Text(text, font="Courier New", font_size=14, color=stroke,
                 weight=BOLD)
    pad_x, pad_y = 0.08, 0.05
    plate = RoundedRectangle(width=label.width + 2 * pad_x,
                             height=label.height + 2 * pad_y,
                             corner_radius=0.04, color=stroke,
                             fill_color=fill, fill_opacity=1.0,
                             stroke_width=1.6)
    label.move_to(plate.get_center())
    g = VGroup(plate, label)
    g.scale(scale)
    return g


def name_tag_text(text, color="#ffffff", font_size=18):
    """``attach_name_tag``: the tag's text."""
    from manim import Text
    return Text(text, color=color, font_size=font_size)


def harness_polygon(sm, sign, color, stroke_width, tail, head, drop):
    """The dog harness (cast style ``cloth_style: "harness"``): a
    triangle on the back, its wide end toward the head.  *sm* is
    spine_mid; returns (polygon, the offset of its bounding-box center
    from spine_mid)."""
    import numpy as np
    from manim import Polygon
    A = sm + np.array([sign * tail, 0, 0])
    B = sm + np.array([sign * head, 0, 0])
    C = sm + np.array([sign * head, drop, 0])
    panel = Polygon(A, B, C, color=color, fill_color=color,
                    fill_opacity=1.0, stroke_width=stroke_width)
    return panel, np.array([sign * (tail + head) / 2, drop / 2, 0])


def _resolve(ref):
    mod, _, fn = ref.partition(":")
    import importlib
    return getattr(importlib.import_module(mod), fn)


def face_hat(view, *args, **kw):
    """A face-builder hat (FACE_DATA ``hat_style``), front or side view,
    built by the face builder's own hat code through this registry."""
    key = "face_hat_side" if view == "side" else "face_hat"
    return _resolve(LEGACY[key]["builder"])(*args, **kw)


def spawn_socket(ptype, on_head):
    """The socket ``spawn_prop`` puts a prop on for ``on_head_of``
    (*on_head*) or ``on_torso_of``: a garment's own socket where it is
    worn on the head (a hat or cap: ``head_top``), otherwise ``head``
    and ``chest`` as in Phase C1 (``silver_hair`` is hair: the face
    builder's business in Phase C3)."""
    if not on_head:
        return "chest"
    if str(ptype).lower() == "silver_hair":
        return "head_top"
    g = spec_of(ptype) or {}
    return "head_top" if g.get("socket") == "head_top" else "head"


def prop_builders():
    """``{garment type: builder}`` for pam/props.py: the garment types
    that had no prop builder before Phase C2."""
    out = {t: (lambda t: lambda name, **kw: _build(name, t, **kw))(t)
           for t in ("cap", "crown", "glasses", "collar", "bow_tie")}
    for t in ("shoes", "sandals", "gloves"):
        out[t] = (lambda t: lambda name, **kw: build_pair(
            name, type=t, **{k: v for k, v in kw.items() if k != "type"}))(t)
    return out


def wrap_existing(registry):
    """Make the existing hat, delivery cap and name tag builders of
    pam/props.py garments: the same drawing, which a wearer can size."""
    for t in ("hat", "delivery_cap", "name_tag"):
        if t in registry and not getattr(registry[t], "pam_wrapped", False):
            b = _wrap_legacy(registry[t])
            b.pam_wrapped = True
            registry[t] = b
    return registry
