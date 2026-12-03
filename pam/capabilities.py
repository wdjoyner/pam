"""
pam.capabilities — the capability matrix: which kind of figure can do
which action, and with which socket (Phase C6b of
pam-characters-wardrobe-props_plan.tex, "Galleries and a catalog").

The matrix is *generated*, never written by hand.  It is worked out
from the same two things the validator reads: the rig descriptions in
``library/rigs/`` (each rig's capabilities, roles and sockets) and
``library/rigs/actions.json`` (the capability each action needs).  So
it cannot disagree with what ``pam-validate`` accepts.

    python -m pam.capabilities            # print the matrix (Markdown)
    python -m pam.capabilities --write    # write library/rigs/CAPABILITIES.md
    python -m pam.capabilities --check    # exit 1 if that file is stale

``tests/test_capabilities.py`` runs the check, so a pull request that
adds an action or changes a rig without regenerating the file fails.

A cell names the sockets the figure does the action with: the sockets
that play the role the capability asks for (``CAPABILITY_ROLE``; a
person picks things up with ``hand_r``, a dog with its ``mouth``), or a
check mark when the capability is the whole body's.  An empty cell
means the validator reports ``not-capable`` for that action and that
figure.  This module imports nothing from Manim.
"""
from __future__ import annotations

import os
import sys

from pam import rigs as _rigs

PATH = os.path.join(_rigs.RIG_DIR, "CAPABILITIES.md")
YES = "yes"

# capability -> the role whose sockets do it, or a socket by name
# (("socket", name)), or None: the whole body
CAPABILITY_ROLE = {
    "hands": "manipulator",
    "hold_in_hand": "manipulator",
    "hold_in_mouth": ("socket", "mouth"),
    "wave": "gesture",
    "walk": "support", "run": "support", "trot": "support",
    "sit_down": None, "stand_up": None, "sit": None,
    "speak": "speech_origin",
    "bark": "speech_origin", "growl": "speech_origin",
    "lap": ("socket", "mouth"),
    "scratch": ("socket", "paw_rl"),
    "hoof": ("socket", "paw_fl"),
    "press_with_paw": ("socket", "paw_fl"),
    "carry_rider": ("socket", "saddle"),
    "wear": "head_top",
    "breathe": ("socket", "mouth"),
    "constrain_limbs": None, "face": None, "ears": None, "body": None,
    "swim": None, "jet": None, "crawl": None, "glow": None,
    "open": None, "snap_shut": None, "float": None,
}


def rig_names():
    """The rigs of the library, people first, in a fixed order."""
    order = ("human", "alien", "dog", "cat", "quadruped", "swimmer",
             "octopus", "clam", "governor")
    names = [n for n in _rigs.names() if n != "actions"]
    return [n for n in order if n in names] + sorted(
        n for n in names if n not in order)


def sockets_for(rig, capability):
    """The sockets of *rig* that do *capability*: a list of names, or
    ``[]`` when it is the whole body's."""
    how = CAPABILITY_ROLE.get(capability)
    if how is None:
        return []
    if isinstance(how, tuple):
        return [how[1]] if how[1] in _rigs.sockets(rig) else []
    return [s for s in _rigs.role(rig, how)]


def cell(rig, need):
    """What rig *rig* does the action that needs *need* (an entry of
    ``actions.json``) with: ``None`` when it cannot, else
    ``(capability, [sockets])`` for the first capability it has."""
    caps = need.get("capability")
    caps = caps if isinstance(caps, list) else [caps]
    have = _rigs.capabilities(rig)
    for c in caps:
        if c in have:
            return c, sockets_for(rig, c)
    return None


def _floats(rig):
    """True for a rig that glides where another climbs: it has the
    ``float`` capability or no ground joint (``pam.macros``)."""
    return "float" in _rigs.capabilities(rig) or (
        "ground_joint" in rig and rig.get("ground_joint") is None)


def matrix():
    """``{action: {rig: None or (capability, [sockets])}}`` for every
    action of ``actions.json``, in its order."""
    table = _rigs.all_rigs()
    out = {a: {n: cell(table[n], need) for n in rig_names()}
           for a, need in _rigs.action_needs().items()}
    # the macros of Phase C4 that a four-legged animal does with its
    # mouth or a paw (pam/animal_macros.py expands them itself, so
    # actions.json does not ask hands of it)
    from pam import animal_macros as _am
    for a in _am.MOUTH_MACROS:
        if a not in out:
            continue
        for n in out[a]:
            got = out[a][n]
            if n in _am.QUADRUPED_RIGS:
                if got is None:
                    c = "press_with_paw" if a == "press" \
                        else "hold_in_mouth"
                    if c in _rigs.capabilities(table[n]):
                        out[a][n] = (c, sockets_for(table[n], c))
            elif got is not None and got[0] not in ("hands",
                                                    "hold_in_hand"):
                # ... and only a four-legged animal: a fish holds things
                # in its mouth but has no macro to put them down with
                out[a][n] = None
    # a figure that floats glides up a slope (pam/macros.py, climb)
    if "climb" in out:
        for n in out["climb"]:
            if out["climb"][n] is None and _floats(table[n]):
                out["climb"][n] = ("float", [])
    return out


def can(rig_name, action):
    """True when a figure with rig *rig_name* can do *action* (an action
    ``actions.json`` does not list is not checked: True)."""
    if action not in _rigs.action_needs():
        return True
    return matrix()[action].get(rig_name) is not None


def markdown():
    """The matrix as the text of ``library/rigs/CAPABILITIES.md``."""
    names = rig_names()
    table = _rigs.all_rigs()
    needs = _rigs.action_needs()
    out = ["# Capability matrix",
           "",
           "Which kind of figure can do which action, and with which "
           "socket.",
           "",
           "**Generated by `python -m pam.capabilities --write`; do not "
           "edit.**  It is worked out",
           "from the rig descriptions in this folder and from "
           "`actions.json`, which the",
           "validator reads too; `tests/test_capabilities.py` fails "
           "when this file is stale.",
           "",
           "## Figures",
           "",
           "| Rig | Family | Cast `figure_type` | Capabilities |",
           "|---|---|---|---|"]
    for n in names:
        r = table[n]
        out.append(f"| `{n}` | {r.get('family', '')} | "
                   + ", ".join(f"`{t}`" for t in r.get("figure_types") or ())
                   + " | " + ", ".join(sorted(_rigs.capabilities(r)))
                   + " |")
    out += ["",
            "## Actions",
            "",
            "A cell lists the sockets the figure does the action with "
            f"(or \"{YES}\" when it is the",
            "whole body's).  An empty cell: the validator reports "
            "`not-capable`.  An action",
            "that is not in this table is not checked: any figure may "
            "be given it.",
            "",
            "| Action | Needs | " + " | ".join(f"`{n}`" for n in names)
            + " |",
            "|---|---|" + "---|" * len(names)]
    for a, row in matrix().items():
        caps = needs[a].get("capability")
        caps = caps if isinstance(caps, list) else [caps]
        cells = []
        for n in names:
            got = row[n]
            if got is None:
                cells.append("")
            else:
                cells.append(", ".join(f"`{s}`" for s in got[1]) or YES)
        out.append(f"| `{a}` | {' or '.join(caps)} | "
                   + " | ".join(cells) + " |")
    out += ["",
            "## Roles",
            "",
            "Which sockets play each role (`pam/rigs.py`).",
            "",
            "| Role | " + " | ".join(f"`{n}`" for n in names) + " |",
            "|---|" + "---|" * len(names)]
    for role in _rigs.ROLES:
        out.append(f"| {role} | " + " | ".join(
            ", ".join(f"`{s}`" for s in _rigs.role(table[n], role))
            for n in names) + " |")
    return "\n".join(out) + "\n"


def stale(path=PATH):
    """True when the file at *path* is not what ``markdown()`` gives."""
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read() != markdown()
    except FileNotFoundError:
        return True


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--write" in argv:
        with open(PATH, "w", encoding="utf-8") as fh:
            fh.write(markdown())
        print(f"wrote {os.path.relpath(PATH, _rigs.ROOT)}")
        return 0
    if "--check" in argv:
        if stale():
            print("library/rigs/CAPABILITIES.md is stale: run "
                  "python -m pam.capabilities --write")
            return 1
        print("library/rigs/CAPABILITIES.md is up to date")
        return 0
    sys.stdout.write(markdown())
    return 0


if __name__ == "__main__":
    sys.exit(main())
