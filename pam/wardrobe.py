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

Bone bands (Phase C2b)
----------------------
A band is a tapered strip whose center line is worked out on every
frame, like a rope's shape (it is a deformable prop: the trace records
its control points, and Blender draws it as a tube):

    sleeves    a pair, along shoulder-elbow-wrist; "span" [t0, t1] of
               the limb's length (default [0, 0.85]); style "short"
               [0, 0.42] or "long" [0, 0.95]
    trousers   a pair, along hip-knee-ankle (default [0, 0.9]); style
               "shorts" [0, 0.45]
    strap      from its socket (default shoulder_r) to its "end": a
               place of a prop ({"prop": "satchel", "point": "top"}) or
               another socket ({"socket": "hip_l"}, the default)

A band that is held hangs from the hand; placed, it lies flat (a strap
moved onto its satchel lies on it).  Its ``size`` is its width.

Hats (Phase C2b)
----------------
A hat, cap, delivery cap or crown (machine ``headwear``) has two more
ways of being worn: ``crooked`` (tipped forward and slid down one side)
and ``over_eyes`` (dropped over the eyes: Balak's oversized crown).
``{"action": "prop_transition", "prop": "crown", "to": "over_eyes",
"frames": 8}`` moves it there over the step's frames; it stays that way
when it is only nudged on the same head, and is simply ``worn`` when it
goes on another.

Macros (Phase C2b)
------------------
``put_on``, ``take_off`` and ``hand_over`` (see "macros" below) are
worked out from where the actors are when they start and become a timed
parallel block of ``constrain``, ``prop_transition`` and ``release``
steps, so the trace records only primitives.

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
BAND_POINTS = 6         # control points of a band (its center line)

GARMENTS = {
    # ── head ──
    "hat": {
        "class": "rigid", "socket": "head_top", "machine": "headwear",
        "grip": "bottom",
        "slot": "hat_glasses", "measure": "head", "fit": 0.9,
        "tilt": "head", "model": "hat",
        "builder": "pam.props_carried:build_hat",
        "legacy": ["spawn_prop with on_head_of"],
    },
    "delivery_cap": {
        "class": "rigid", "socket": "head_top", "machine": "headwear",
        "grip": "bottom",
        "slot": "hat_glasses", "measure": "head", "fit": 0.95,
        "tilt": "head", "mirror": True, "model": "cap",
        "builder": "pam.props_accessories:build_delivery_cap",
        "legacy": ["spawn_prop with on_head_of"],
    },
    "cap": {
        "class": "rigid", "socket": "head_top", "machine": "headwear",
        "grip": "bottom",
        "slot": "hat_glasses", "measure": "head", "fit": 0.95,
        "tilt": "head", "mirror": True, "model": "cap",
    },
    "crown": {
        "class": "rigid", "socket": "head_top", "machine": "headwear",
        "grip": "bottom",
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
    "belt": {
        "class": "rigid", "socket": "belt", "grip": "center",
        "slot": "collar_tie", "measure": "body", "fit": 0.42,
        "model": "belt",
    },
    # ── bone bands (Phase C2b): a tapered strip along a limb, or a
    #    strap between two places, its shape worked out on every frame
    "sleeves": {
        "class": "band", "pair": {"l": "shoulder_l", "r": "shoulder_r"},
        "chain": {"l": ["lshoulder", "lelbow", "lwrist"],
                  "r": ["rshoulder", "relbow", "rwrist"]},
        "span": [0.0, 0.85], "styles": {"short": [0.0, 0.42],
                                         "long": [0.0, 0.95]},
        "slot": "near_sleeve", "measure": "body", "fit": 0.13,
        "taper": 0.85, "model": "band",
    },
    "trousers": {
        "class": "band", "pair": {"l": "hip_l", "r": "hip_r"},
        "chain": {"l": ["lhip", "lknee", "lankle"],
                  "r": ["rhip", "rknee", "rankle"]},
        "span": [0.0, 0.9], "styles": {"shorts": [0.0, 0.45]},
        "slot": "torso_garment", "measure": "body", "fit": 0.16,
        "taper": 0.8, "model": "band",
    },
    "strap": {
        "class": "band", "socket": "shoulder_r", "end": {"socket": "hip_l"},
        "slot": "collar_tie", "measure": "body", "fit": 0.05,
        "taper": 1.0, "model": "band",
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


# Hats (Phase C2b): besides worn, held and placed, a hat (a cap, a
# crown) can sit crooked, or drop over its wearer's eyes (Balak's
# oversized crown).  Each is a way of being worn: where it sits on the
# head, as (dx forward, dy up) in head radii and a turn in degrees
# (tipped toward the face for a positive turn).
HAT_POSES = {
    WORN:        (0.0, 0.0, 0.0),
    "crooked":   (0.35, -0.18, -18.0),
    "over_eyes": (0.0, -1.05, 0.0),
}
WORN_STATES = (WORN, "crooked", "over_eyes")
MACHINES["headwear"] = {
    "initial": PLACED,
    "states": {
        WORN:        {"mode": ["worn"]},
        "crooked":   {"mode": ["worn"]},
        "over_eyes": {"mode": ["worn"]},
        HELD:        {"mode": ["held"]},
        PLACED:      {"mode": list(PLACED_MODES)},
    },
    "garment": True,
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
    if is_pair(gtype):
        return "garment_pair"
    return (spec_of(gtype) or {}).get("machine", "garment")


def type_machines():
    """``{garment type: machine name}`` for prop_states.TYPE_MACHINE."""
    return {t: machine_name(t) for t in GARMENTS}


def state_of_mode(mode):
    if mode == "worn":
        return WORN
    if mode == "held":
        return HELD
    return PLACED


def derive_state(rec, old=None):
    """The state a garment's record means, from its attachments.  A hat
    still worn by the same wearer keeps its way of being worn (crooked
    stays crooked when it is only nudged)."""
    if old is not None and "parts" not in rec \
            and old.get("state") in WORN_STATES[1:]:
        a, b = rec.get("attached") or {}, old.get("attached") or {}
        if a.get("mode") == "worn" and a.get("to") == b.get("to"):
            return old["state"]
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
                "label", "state", "attached", "end", "span")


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
    tilt, off = tilt_of(fig, gtype), offset_of(gtype, fig)
    # a hat's state (crooked, over the eyes) moves it on the head
    pose, ramp_over = hat_pose(mgr, mob, fig)
    if pose is not None:
        sx = facing_sign(fig)
        r = _head_diameter(fig) / 2.0
        off = [(off or [0.0, 0.0])[0] + sx * pose[0] * r,
               (off or [0.0, 0.0])[1] + pose[1] * r]
        tilt = (tilt or 0.0) + sx * pose[2]
    return tilt, off, flipped or ramp_over


def hat_pose(mgr, mob, fig):
    """``(pose, ended)``: where a hat's state puts it on the head on this
    frame, as ``(dx, dy, angle)`` (head radii, degrees; None when it
    sits as worn and is not moving), eased over the frames of the step
    that changed the state; *ended* is true on the frame such a move
    finishes (the hat is held on the head again, with its new offset)."""
    ramp = getattr(mob, "pam_pose_ramp", None)
    rec = getattr(mob, "pam_state_record", None) or {}
    target = HAT_POSES.get(rec.get("state"))
    if ramp is None:
        if target is None or target == HAT_POSES["worn"]:
            return None, False
        return target, False
    n = max(int(ramp["frames"]), 1)
    k = (mgr.frame() - ramp["f0"]) / n
    if k >= 1.0:
        mob.pam_pose_ramp = None
        return ramp["to"], True
    a = k * k * (3 - 2 * k)                 # smooth
    p = [ramp["from"][i] + a * (ramp["to"][i] - ramp["from"][i])
         for i in range(3)]
    return p, False


def start_pose_ramp(mob, from_state, to_state, f0, frames):
    """A hat's state changed on frame *f0*: move it on the head from the
    first state's place to the second's over *frames* (0: at once)."""
    a, b = HAT_POSES.get(from_state), HAT_POSES.get(to_state)
    if a is None or b is None or a == b:
        mob.pam_pose_ramp = None
        return False
    if not frames:
        mob.pam_pose_ramp = {"from": b, "to": b, "f0": f0, "frames": 1}
        return True
    mob.pam_pose_ramp = {"from": a, "to": b, "f0": f0, "frames": frames}
    return True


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
        if style == "robe":
            # a robe's collar: the band alone (something to be caught by)
            g = VGroup(band)
        else:
            tag = Circle(radius=0.08 * w).move_to(P(0.0, -0.2))
            tag.set_fill("#e0b030", 1.0).set_stroke(sk, 1.0)
            g = VGroup(band, tag)
        grip = P(0.0, 0.0)
    elif gtype == "belt":
        c = color or "#5a3b22"
        band = RoundedRectangle(width=w, height=0.22 * w,
                                corner_radius=0.08 * w).move_to(P(0, 0))
        band.set_fill(c, 1.0).set_stroke(sk, 1.4)
        bw = 0.45 if style == "championship" else 0.2   # (Isaac's)
        buckle = RoundedRectangle(width=bw * w, height=1.6 * bw * 0.18 * w
                                  if style == "championship" else 0.18 * w,
                                  corner_radius=0.03 * w).move_to(P(0, 0))
        buckle.set_fill("#c9a227", 1.0).set_stroke(sk, 1.0)
        g = VGroup(band, buckle)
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


def is_band(gtype):
    return (spec_of(gtype) or {}).get("class") == "band"


def band_mob(name, gtype, part=None, color=None, width=None, span=None,
             style=None, end=None, stroke=None, x=0.0, y=0.0):
    """A bone band (a sleeve, a trouser leg, a strap): a strip drawn
    along its center line, a few control points that are worked out on
    every frame (``band_shape``).  Like a rope, it is a deformable prop:
    ``pam_set_shape(points)``, ``pam_shape()``."""
    import numpy as np
    from manim import VMobject
    g = spec_of(gtype) or {}
    w = float(width) if width else fitted_width(gtype)
    if span is None:
        span = (g.get("styles") or {}).get(style, g.get("span", [0, 1]))
    col = color or "#6a4c93"
    sk = stroke or DEFAULT_STROKE
    m = VMobject()
    m.set_fill(col, 1.0).set_stroke(sk, 1.4)
    m.pam_band = {"type": gtype, "part": part, "width": w,
                  "span": [float(span[0]), float(span[1])],
                  "taper": float(g.get("taper", 1.0)),
                  "end": end if end is not None else g.get("end")}
    pts0 = [[x + 0.1 * k, y] for k in range(BAND_POINTS)]
    m.pam_points_now = [list(p) for p in pts0]

    def set_shape(pts, _m=m):
        pts = [[float(p[0]), float(p[1])] for p in pts]
        _m.pam_points_now = pts
        outline = band_outline(pts, _m.pam_band["width"],
                               _m.pam_band["taper"])
        _m.set_points_as_corners([np.array([px, py, 0.0])
                                  for px, py in outline + outline[:1]])

    def shape(_m=m):
        return [list(p) for p in _m.pam_points_now]

    def anchor(_m=m):
        return np.array(_m.pam_points_now[0] + [0.0])
    set_shape(pts0)
    m.pam_set_shape, m.pam_shape, m.pam_anchor = set_shape, shape, anchor
    m.pam_deformable = True
    m.pam_no_outline = True
    m.pam_sized = True
    from pam.props_core import _attach_pam_attrs
    _attach_pam_attrs(m, name, "garment_piece" if part else gtype, x, y,
                      surface_y=y)
    m.pam_garment = {"type": gtype, "part": part}
    m.pam_model = {"kind": "garment_band", "garment": gtype, "side": part,
                   "width": round(w, 4), "taper": m.pam_band["taper"],
                   "colors": {"rope": col, "fill": col, "stroke": sk}}
    return m


def band_outline(pts, width, taper=1.0):
    """The outline of a strip along *pts*, *width* wide at its start and
    *taper* times that at its end."""
    import numpy as np
    P = np.asarray(pts, float)
    n = len(P)
    left, right = [], []
    for i in range(n):
        a, b = P[max(i - 1, 0)], P[min(i + 1, n - 1)]
        d = b - a
        L = float(np.hypot(*d)) or 1.0
        nx, ny = -d[1] / L, d[0] / L
        h = 0.5 * width * (1.0 + (taper - 1.0) * i / max(n - 1, 1))
        left.append([P[i][0] + nx * h, P[i][1] + ny * h])
        right.append([P[i][0] - nx * h, P[i][1] - ny * h])
    return left + right[::-1]


def _resample(poly, t0, t1, n=BAND_POINTS):
    """*n* points along polyline *poly* from fraction *t0* to *t1* of
    its length."""
    import numpy as np
    P = np.asarray(poly, float)
    seg = np.hypot(*(P[1:] - P[:-1]).T)
    total = float(seg.sum()) or 1e-9
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    out = []
    for t in np.linspace(t0, t1, n):
        d = t * total
        i = min(int(np.searchsorted(cum, d, side="right")) - 1,
                len(seg) - 1)
        i = max(i, 0)
        u = (d - cum[i]) / (seg[i] or 1e-9)
        q = P[i] + min(max(u, 0.0), 1.0) * (P[i + 1] - P[i])
        out.append([float(q[0]), float(q[1])])
    return out


def band_shape(mgr, link):
    """The center line of a band on this frame, or None when what it is
    on is not on stage.  Worn: along its limb (from fraction t0 to t1 of
    the chain), or from its socket to its end (a strap: a place of a
    prop, or another socket).  Held: hanging from the hand.  Placed:
    lying flat."""
    import numpy as np
    from pam import rigs as _rigs
    mob, att = link.mob, link.attach or {}
    band = mob.pam_band
    g = spec_of(band["type"]) or {}
    n = BAND_POINTS
    length = 4.0 * band["width"]
    kind = att.get("kind")
    fig = mgr.get_fig(att.get("to")) if kind == "character" else None
    if kind == "character" and (fig is None
                                or getattr(fig, "dots", None) is None):
        return None
    if kind == "character" and att.get("mode") == "worn":
        set_slot(mob, fig, g.get("slot"))
        chain = (g.get("chain") or {}).get(band["part"])
        if chain:
            if any(j not in fig.dots for j in chain):
                return None
            poly = [fig.dots[j].get_center()[:2] for j in chain]
            return _resample(poly, *band["span"])
        try:
            a = _rigs.socket_xy(fig, att.get("socket") or g.get("socket"))
        except (KeyError, IndexError):
            return None
        end = band.get("end") or {}
        b = None
        if end.get("prop"):
            pm = mgr.mob_of(end["prop"])
            if pm is not None:
                # the prop it ends on is put where it belongs first (it
                # may come on stage on this very frame, with the wearer)
                if end["prop"] in mgr.links:
                    mgr._settle(end["prop"])
                from pam.prop_states import point_of
                b = point_of(pm, end.get("point", "top"))
        if b is None:
            try:
                b = _rigs.socket_xy(fig, end.get("socket", "hip_l"))
            except (KeyError, IndexError):
                return None
        return _resample([a, b], 0.0, 1.0)
    if kind == "character":
        tgt = mgr._joints_xy(att)
        if tgt is None:
            return None
        x, y = tgt.mean(axis=0)
        set_slot(mob, fig, "held_prop")
        return [[x, y - length * k / (n - 1)] for k in range(n)]
    if kind == "prop":
        pm = mgr.mob_of(att["to"])
        if pm is None:
            return None
        from pam.prop_states import point_of
        x, y = point_of(pm, att.get("point", "top"))
    else:
        cur = mob.pam_shape()
        c = np.mean(np.asarray(cur, float), axis=0)
        x, y = att.get("x", float(c[0])), att.get("y", float(c[1]))
    return [[x - length / 2 + length * k / (n - 1), y] for k in range(n)]


def build_band(name, type="sleeves", x=0.0, y=0.0, color=None, size=None,
               style=None, span=None, end=None, stroke=None, **kw):
    """The prop builder of a band garment: one band (a strap), or a pair
    of them (sleeves, trouser legs) as the parts ``l`` and ``r``."""
    from manim import VGroup
    gtype = str(type).lower()
    g = spec_of(gtype) or {}
    if not g.get("pair"):
        return band_mob(name, gtype, None, color, size, span, style, end,
                        stroke, x, y)
    parts = {side: band_mob(f"{name}.{side}", gtype, side, color, size,
                            span, style, end, stroke, x, y)
             for side in ("l", "r")}
    for side, m in parts.items():
        m.pam_part_of, m.pam_part = name, side
    grp = VGroup(parts["l"], parts["r"])
    from pam.props_core import _attach_pam_attrs
    _attach_pam_attrs(grp, name, gtype, x, y, surface_y=y)
    grp.pam_parts = parts
    grp.pam_composite = True
    grp.pam_garment = {"type": gtype}
    grp.pam_deformable = True
    grp.pam_set_shape = lambda pts: None      # (its parts are shaped)
    grp.pam_shape = lambda: parts["l"].pam_shape()
    return grp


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
           for t in ("cap", "crown", "glasses", "collar", "bow_tie",
                     "belt")}
    for t in ("sleeves", "trousers", "strap"):
        out[t] = (lambda t: lambda name, **kw: build_band(
            name, type=t, **{k: v for k, v in kw.items() if k != "type"}))(t)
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


# ── macros: put_on, take_off, hand_over (Phase C2b) ──────────────────────
#
# A macro is worked out from where the actors are when it starts, and
# becomes an ordinary timed parallel block of primitives (constrain,
# prop_transition, release), so the trace records only those.  Its
# phases, each a number of frames:
#
#   reach  the hand goes to the garment (put_on, take_off) or to the
#          meeting point between the two hands (hand_over)
#   move   the garment goes where it is going: onto the wearer's socket
#          with the hand on it (put_on), into the hand (take_off), or
#          from one hand to the other (hand_over)
#   back   the hand (both hands) goes back to where it was
#
#   {"action": "put_on", "who": "alice", "garment": "bob_hat"}
#   {"action": "put_on", "who": "alice", "garment": "bob_hat",
#    "on": "rex", "state": "crooked", "frames_move": 12}
#   {"action": "take_off", "who": "bob", "garment": "bob_hat",
#    "hand": "lwrist"}
#   {"action": "hand_over", "who": "bob", "garment": "bob_hat",
#    "to": "alice"}
#
# Keys: who (the actor), garment (a garment, or one part of a pair:
# "abe_sandals.r"), hand (the actor's hand: rwrist, the default, or
# lwrist), on (put_on: who wears it; default the actor), state (put_on:
# a way of being worn, such as crooked), to (hand_over: who takes it),
# to_hand (hand_over: which hand takes it; default the one nearer the
# actor), frames_reach, frames_move, frames_back (defaults 8, 10, 8),
# id, at and beat (as on any step).

MACROS = ("put_on", "take_off", "hand_over")
MACRO_KEYS = ("action", "who", "garment", "hand", "on", "state", "to",
              "to_hand", "frames_reach", "frames_move", "frames_back",
              "id", "at", "beat", "_comment")
MACRO_FRAMES = {"frames_reach": 8, "frames_move": 10, "frames_back": 8}
HAND_SOCKET = {"rwrist": "hand_r", "lwrist": "hand_l"}


def is_macro(step):
    return isinstance(step, dict) and step.get("action") in MACROS \
        and "_comment" not in step


def expand_macro(step, where=None):
    """The timed parallel block a macro step stands for, and its
    problems (a list of strings).  *where(name, joint)* gives a joint's
    position on stage now ((x, y), or None); without it (the validator)
    the positions are left at (0, 0), which changes nothing it checks."""
    problems = []
    act = step.get("action")
    who, garment = step.get("who"), step.get("garment")
    for k in step:
        if k not in MACRO_KEYS and not str(k).startswith("_"):
            problems.append(f"'{act}' does not use '{k}'")
    if not isinstance(who, str) or not isinstance(garment, str):
        problems.append(f"'{act}' needs 'who' and 'garment'")
    hand = step.get("hand", "rwrist")
    if hand not in HAND_SOCKET:
        problems.append(f"'hand' must be rwrist or lwrist, got {hand!r}")
        hand = "rwrist"
    f = {}
    for k, d in MACRO_FRAMES.items():
        v = step.get(k, d)
        if isinstance(v, bool) or not isinstance(v, int) or v < 1:
            problems.append(f"'{k}' must be a whole number of frames, 1 "
                            f"or more, got {v!r}")
            v = d
        f[k] = v
    r, m, b = f["frames_reach"], f["frames_move"], f["frames_back"]
    bid = step.get("id") or f"{act}_{who}_{garment}".replace(".", "_")

    def pos(name, joint):
        p = where(name, joint) if where is not None else None
        return [round(float(p[0]), 4), round(float(p[1]), 4)] \
            if p is not None else [0.0, 0.0]

    rest = pos(who, hand)
    do = []
    if act == "put_on":
        wearer = step.get("on", who)
        att = {"to": wearer, "mode": "worn"}
        move = {"action": "prop_transition", "prop": garment,
                "attached": att, "at": r, "frames": m}
        if "state" in step:
            move["to"] = step["state"]
        do = [{"action": "constrain", "id": f"{bid}.grip",
               "type": "joint_to_prop", "who": who, "joint": hand,
               "prop": garment, "blend": r},
              move,
              {"action": "release", "id": f"{bid}.grip", "at": r + m},
              {"action": "constrain", "id": f"{bid}.back",
               "type": "joint_to_point", "who": who, "joint": hand,
               "point": rest, "blend": b, "at": r + m},
              {"action": "release", "id": f"{bid}.back", "at": r + m + b}]
    elif act == "take_off":
        do = [{"action": "constrain", "id": f"{bid}.grip",
               "type": "joint_to_prop", "who": who, "joint": hand,
               "prop": garment, "blend": r},
              {"action": "prop_transition", "prop": garment,
               "attached": {"to": who, "socket": HAND_SOCKET[hand]},
               "at": r, "frames": m},
              {"action": "release", "id": f"{bid}.grip", "at": r + m},
              {"action": "constrain", "id": f"{bid}.back",
               "type": "joint_to_point", "who": who, "joint": hand,
               "point": rest, "blend": b, "at": r + m},
              {"action": "release", "id": f"{bid}.back", "at": r + m + b}]
    elif act == "hand_over":
        taker = step.get("to")
        if not isinstance(taker, str):
            problems.append("'hand_over' needs 'to': who takes it")
            taker = who
        th = step.get("to_hand")
        if th is None:
            # the taker's hand nearer the actor's
            th = "lwrist"
            if where is not None:
                a = where(who, hand)
                cand = [(j, where(taker, j)) for j in HAND_SOCKET]
                cand = [(j, p) for j, p in cand if p is not None]
                if a is not None and cand:
                    th = min(cand, key=lambda c: math.hypot(
                        c[1][0] - a[0], c[1][1] - a[1]))[0]
        elif th not in HAND_SOCKET:
            problems.append(f"'to_hand' must be rwrist or lwrist, got "
                            f"{th!r}")
            th = "lwrist"
        rest2 = pos(taker, th)
        meet = [round((rest[0] + rest2[0]) / 2, 4),
                round((rest[1] + rest2[1]) / 2, 4)]
        do = [{"action": "constrain", "id": f"{bid}.give",
               "type": "joint_to_point", "who": who, "joint": hand,
               "point": [meet[0] - 0.04, meet[1]], "blend": r},
              {"action": "constrain", "id": f"{bid}.take",
               "type": "joint_to_point", "who": taker, "joint": th,
               "point": [meet[0] + 0.04, meet[1]], "blend": r},
              {"action": "prop_transition", "prop": garment,
               "attached": {"to": taker, "socket": HAND_SOCKET[th]},
               "at": r, "frames": m},
              {"action": "release", "id": f"{bid}.give", "at": r + m},
              {"action": "release", "id": f"{bid}.take", "at": r + m},
              {"action": "constrain", "id": f"{bid}.back",
               "type": "joint_to_point", "who": who, "joint": hand,
               "point": rest, "blend": b, "at": r + m},
              {"action": "constrain", "id": f"{bid}.back2",
               "type": "joint_to_point", "who": taker, "joint": th,
               "point": rest2, "blend": b, "at": r + m},
              {"action": "release", "id": f"{bid}.back", "at": r + m + b},
              {"action": "release", "id": f"{bid}.back2",
               "at": r + m + b}]
    block = {"action": "parallel", "id": bid, "do": do,
             "_macro": act}
    for k in ("beat",):
        if k in step:
            block[k] = step[k]
    return block, problems
