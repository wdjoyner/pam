"""
Phase C2a: the wardrobe (pam/wardrobe.py).

Garments as props whose attachment is a body region: the registry,
the garment states (worn, held, placed; a pair's "mixed"), outfits and
the "outfits" block, the validator's checks, the old clothing actions
(deprecated, drawn as before), and the phase's completion test: a hat
goes from one head to a hand, to another head, and onto a dog, and the
continuity ledger says who wears it at the end of each scene
(projects/hat-handoff).  The tests near the top need no renderer; the
traced ones run pam_trace.py, and the last ones build in Blender.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

import trace_tools as tt
from pam import rigs, wardrobe
from pam import prop_states as ps
from pam.validate import validate_file

HAT_PROJECT = tt.REPO / "projects" / "hat-handoff"


def world(**rig_of):
    w = ps.World()
    w.characters = set(rig_of)
    w.rigs = dict(rig_of)
    return w


# ── the registry ─────────────────────────────────────────────────────────

def test_every_garment_is_worn_on_a_socket_of_the_human_rig():
    human = rigs.sockets(rigs.load("human"))
    for gtype, g in wardrobe.GARMENTS.items():
        assert g["class"] in wardrobe.CLASSES, gtype
        assert g["slot"] in wardrobe.SLOTS, gtype
        socks = list(g["pair"].values()) if g.get("pair") else [g["socket"]]
        for sk in socks:
            assert sk in human, (gtype, sk)


def test_slots_are_in_draw_order_and_clear_of_the_old_attachments():
    from pam.figure import DEPTH_ATTACH_Z_STEP
    zs = [wardrobe.SLOT_Z[s] for s in wardrobe.SLOTS]
    assert zs == sorted(zs)
    front = [z for z in zs if z > 0]
    # the old attachments (face, icon, harness, tag, gloves, shoes) keep
    # their offsets, 1 to 8 steps above the body, below every garment
    assert min(front) > 8 * DEPTH_ATTACH_Z_STEP
    assert max(abs(z) for z in zs) < 0.01


def test_garment_machines_are_registered():
    for gtype in wardrobe.GARMENTS:
        m = ps.machine_for(gtype)
        assert m is not None and m.get("garment"), gtype
    assert ps.machine_name("shoes") == "garment_pair"
    assert ps.machine_name("collar") == "garment"
    assert ps.machine_name("hat") == "headwear"     # (Phase C2b)
    # new garment types are stateful by type; a hat spawned the old way
    # is not (so old screenplays are played and traced as before)
    assert ps.is_stateful_item({"type": "cap"})
    assert not ps.is_stateful_item({"type": "hat", "x": 1})
    assert ps.is_stateful_item({"type": "hat", "attached": {"to": None}})


# ── garment states ───────────────────────────────────────────────────────

def test_a_worn_hat_goes_on_its_socket_and_its_state_follows_its_attachment():
    w = world(bob="human", alice="human", rex="dog")
    rec, bad = w.declare("hat", {"type": "hat",
                                 "attached": {"to": "bob", "mode": "worn"}})
    assert bad == []
    assert rec["state"] == "worn"
    att = rec["attached"]
    assert att["socket"] == "head_top" and att["joint"] == "head"
    assert att["grip"] == "bottom"
    steps = [({"to": "bob", "socket": "hand_r"}, "held"),
             ({"to": "alice", "socket": "hand_l"}, "held"),
             ({"to": "alice", "mode": "worn"}, "worn"),
             ({"to": "rex", "mode": "worn"}, "worn"),
             ({"to": None, "x": 1.0, "y": -2.0}, "placed")]
    for raw, state in steps:
        ch = w.transition({"action": "prop_transition", "prop": "hat",
                           "attached": raw, "frames": 6})
        assert ch.ok, ch.problems
        assert w.props["hat"]["state"] == state
    assert w.props["hat"]["attached"]["kind"] == "world"


def test_a_to_that_disagrees_with_the_attachment_is_an_error():
    w = world(bob="human")
    w.declare("cap", {"type": "cap", "attached": {"to": None}})
    ch = w.transition({"action": "prop_transition", "prop": "cap",
                       "to": "worn"})
    assert not ch.ok
    assert any(c == "state-requires" for _, c, _ in ch.problems)


def test_only_garments_are_worn_and_only_by_what_can_wear():
    w = world(bob="human", gov="governor")
    _, bad = w.declare("bag", {"type": "briefcase",
                               "attached": {"to": "bob", "mode": "worn"}})
    assert [c for _, c, _ in bad] == ["not-garment"]
    w = world(bob="human", gov="governor")
    w.declare("hat", {"type": "hat", "attached": {"to": "bob",
                                                  "mode": "worn"}})
    ch = w.transition({"action": "prop_transition", "prop": "hat",
                       "attached": {"to": "gov", "mode": "worn",
                                    "socket": "center"}})
    assert not ch.ok


def test_a_pair_is_worn_one_part_per_socket_and_comes_off_one_at_a_time():
    w = world(abe="human")
    rec, bad = w.declare("sandals", {"type": "sandals",
                                     "attached": {"to": "abe",
                                                  "mode": "worn"}})
    assert bad == []
    assert rec["state"] == "worn"
    assert rec["parts"]["l"]["attached"]["socket"] == "foot_l"
    assert rec["parts"]["r"]["attached"]["socket"] == "foot_r"
    assert rec["parts"]["l"]["attached"]["grip"] == "ankle"
    ch = w.transition({"action": "prop_transition", "prop": "sandals.r",
                       "attached": {"to": "abe", "socket": "hand_l"}})
    assert ch.ok, ch.problems
    assert w.props["sandals"]["state"] == "mixed"
    ch = w.transition({"action": "prop_transition", "prop": "sandals",
                       "attached": {"to": "abe", "socket": "hand_l"}})
    assert ch.ok, ch.problems
    assert w.props["sandals"]["state"] == "held"
    row = w.closing()["sandals"]
    assert set(row["parts"]) == {"l", "r"}


def test_shoes_on_a_dog_name_the_socket_it_lacks():
    w = world(rex="dog")
    _, bad = w.declare("s", {"type": "shoes",
                             "attached": {"to": "rex", "mode": "worn"}})
    assert any(c == "unknown-socket" and "foot_l" in m for _, c, m in bad)


def test_a_cat_can_wear_a_bow_tie():
    w = world(mio="cat")
    rec, bad = w.declare("tie", {"type": "bow_tie",
                                 "attached": {"to": "mio", "mode": "worn"}})
    assert bad == [] and rec["state"] == "worn"
    assert rec["attached"]["socket"] == "collar"


# ── outfits ──────────────────────────────────────────────────────────────

def test_outfits_become_one_props_step_after_the_cast():
    actions = [
        {"action": "cast", "characters": {
            "bob": {"figure_type": "human", "outfit": "suit"},
            "rex": {"figure_type": "dog",
                    "outfit": [{"type": "collar"},
                               {"type": "collar", "color": "#00f"}]}}},
        {"action": "outfits", "outfits": {"suit": [
            {"type": "hat"}, {"type": "shoes", "name": "boots"}]}},
        {"action": "fade_in", "who": "bob"}]
    out = wardrobe.expand_outfits(actions)
    assert out[1]["action"] == "props" and out[1]["_outfits"]
    items = out[1]["items"]
    assert set(items) == {"bob_hat", "boots", "rex_collar", "rex_collar_2"}
    assert items["boots"]["attached"] == {"to": "bob", "mode": "worn"}
    # nothing to do without an outfit
    plain = [{"action": "cast", "characters": {"a": {}}}]
    assert wardrobe.expand_outfits(plain) is plain


def test_the_ledger_carries_the_outfits_of_the_sidecar_cast(tmp_path):
    proj = tmp_path / "p"
    shutil.copytree(HAT_PROJECT, proj)
    led = ps.Ledger.load(proj / "pam_sidecar.json")
    assert {"bob_hat", "bob_bow_tie", "bob_shoes", "alice_glasses",
            "rex_collar"} <= set(led.props)
    first = led.initial(["bob", "alice", "rex"])
    assert first["bob_hat"]["state"] == "worn"
    assert first["bob_hat"]["attached"]["to"] == "bob"


def _write(tmp_path, actions, name="scene.json"):
    p = tmp_path / name
    p.write_text(json.dumps(actions))
    return p


def test_the_validator_checks_outfits_and_warns_on_old_clothing_actions(
        tmp_path):
    actions = [
        {"action": "cast", "characters": {
            "bob": {"figure_type": "human", "outfit": "nope"},
            "rex": {"figure_type": "dog",
                    "outfit": [{"type": "poncho"}]}}},
        {"action": "outfits", "outfits": {"x": [{"type": "hat",
                                                  "colour": "red"}]}},
        {"action": "fade_in", "who": "bob"},
        {"action": "attach_gloves", "who": "bob", "color": "#ff0000"},
        {"action": "attach_shoes", "who": "bob", "color": "#000000"}]
    rep = validate_file(_write(tmp_path, actions), sidecar=False)
    codes = {(f.code, f.index) for f in rep.findings}
    assert ("unknown-outfit", None) in codes
    assert ("unknown-garment", None) in codes
    assert ("unused-key", 1) in codes
    # step numbers are the file's own, past the outfits' props step
    assert ("deprecated", 3) in codes and ("deprecated", 4) in codes


def test_a_clean_outfit_validates(tmp_path):
    actions = [
        {"action": "cast", "characters": {
            "bob": {"figure_type": "human",
                    "outfit": [{"type": "hat"}, {"type": "gloves"}]},
            "mio": {"figure_type": "cat",
                    "outfit": [{"type": "bow_tie"}]}}},
        {"action": "fade_in", "who": "bob"},
        {"action": "prop_transition", "prop": "bob_hat",
         "attached": {"to": "mio", "mode": "worn"}, "frames": 6}]
    rep = validate_file(_write(tmp_path, actions), sidecar=False)
    assert rep.errors == [] and rep.warnings == [], \
        [f.format() for f in rep.findings]


# ── traced ───────────────────────────────────────────────────────────────

def _copy_project(tmp_path):
    proj = tmp_path / "hat-handoff"
    shutil.copytree(HAT_PROJECT, proj)
    return proj


@pytest.fixture(scope="module")
def hat_project(tmp_path_factory):
    """projects/hat-handoff traced scene by scene, in playing order,
    from an empty ledger."""
    tmp = tmp_path_factory.mktemp("hat_handoff")
    proj = tmp / "hat-handoff"
    shutil.copytree(HAT_PROJECT, proj)
    side = json.loads((proj / "pam_sidecar.json").read_text())
    for b in side:
        if b.get("action") == "continuity":
            b["ledger"] = {}
    (proj / "pam_sidecar.json").write_text(json.dumps(side, indent=2))
    traces = {}
    for sid in ("scene1", "scene2", "scene3"):
        out = tmp / f"{sid}.trace.json"
        tt.trace_script(proj / f"{sid}.json", out, tmp)
        traces[sid] = json.loads(out.read_text())
    side = json.loads((proj / "pam_sidecar.json").read_text())
    ledger = next(b for b in side if b.get("action") == "continuity")
    return traces, ledger["ledger"], tmp


def test_completion_the_ledger_says_who_wears_the_hat_after_each_scene(
        hat_project):
    traces, ledger, _ = hat_project
    who = {sid: (e["props"]["bob_hat"]["state"],
                 e["props"]["bob_hat"]["attached"]["to"],
                 e["props"]["bob_hat"]["attached"].get("socket"))
           for sid, e in ledger.items()}
    assert who == {"scene1": ("held", "alice", "hand_l"),
                   "scene2": ("worn", "alice", "head_top"),
                   "scene3": ("worn", "rex", "head_top")}
    assert [ledger[s]["opens_from"] for s in ("scene1", "scene2",
                                              "scene3")] == \
        ["initial", "scene1", "scene2"]
    # the rest of the wardrobe stays where it is
    for sid, e in ledger.items():
        assert e["props"]["bob_shoes"]["state"] == "worn"
        assert e["props"]["rex_collar"]["attached"]["to"] == "rex"
        assert "overrides" not in e, sid
        assert e["props"]["bob_hat"]["size"] == \
            ledger["scene1"]["props"]["bob_hat"]["size"]


def test_completion_the_hat_travels_head_hand_head_dog(hat_project):
    traces, _, _ = hat_project
    seq = []
    for sid in ("scene1", "scene2", "scene3"):
        hat = tt.prop_object(traces[sid], "bob_hat")
        for _, att in hat["attachments"]:
            step = (att["to"], att["mode"], att.get("socket"))
            if not seq or seq[-1] != step:
                seq.append(step)
        # a garment is traced as one, with a model for Blender
        assert hat["model"]["kind"] == "garment"
        assert hat["model"]["garment"] == "hat"
    assert seq == [("bob", "worn", "head_top"),
                   ("bob", "held", "hand_r"),
                   ("alice", "held", "hand_l"),
                   ("alice", "worn", "head_top"),
                   ("alice", "held", "hand_r"),
                   ("rex", "worn", "head_top")]


def test_a_worn_hat_sits_on_its_wearers_head_on_every_keyed_frame(
        hat_project):
    traces, _, _ = hat_project
    T = traces["scene3"]
    hat = tt.prop_object(T, "bob_hat")
    holds = [h for h in hat["holds"] if h["char"] == "rex"]
    assert holds and holds[-1]["joints"] == ["head"]
    # sized to Bob, its first wearer, in Scene 1, and kept at that size
    # (the ledger carries it) in Alice's hand and on the dog
    sizes = [tt.prop_object(traces[s], "bob_hat")["model"]["size"][0]
             for s in ("scene1", "scene2", "scene3")]
    assert sizes[1] == pytest.approx(sizes[0], abs=1e-3)
    assert sizes[2] == pytest.approx(sizes[0], abs=1e-3)
    # above the head: the hat's box center is over the head joint
    off = holds[-1].get("offset")
    assert off[1] > 0.2 and abs(off[0]) < 0.05


def test_a_worn_garment_faces_and_tilts_with_its_wearer(tmp_path):
    actions = [
        {"action": "cast", "characters": {"bob": {
            "figure_type": "human", "pose": "standing_side",
            "scale": {"sy": 0.7, "sx": 0.7, "anchor": "lankle"},
            "offset": [0, 0, 0],
            "outfit": [{"type": "cap"}, {"type": "sandals"},
                       {"type": "crown"}]}}},
        {"action": "fade_in", "who": "bob", "rt": 0.2},
        {"action": "walk_to", "who": "bob", "x": -2.0},
        {"action": "rotate", "who": "bob", "angle": 0.3},
        {"action": "wait", "frames": 3}]
    T, _ = tt.trace_actions(actions, tmp_path)
    cap = tt.prop_object(T, "bob_cap")
    crown = tt.prop_object(T, "bob_crown")
    assert cap["mirrors"] and cap["mirrors"][-1][1] == -1
    assert tt.prop_object(T, "bob_sandals.l")["mirrors"][-1][1] == -1
    assert "mirrors" not in crown           # symmetric: never mirrored
    # the rotate turns the head bone 0.3 rad: the cap turns with it
    ang = cap["angles"][-1]["to"]
    assert ang == pytest.approx(17.19, abs=0.5)


def test_an_old_clothing_action_is_drawn_as_before_and_warns(tmp_path):
    actions = [
        {"action": "cast", "characters": {"bob": {
            "figure_type": "human", "offset": [0, 0, 0]}}},
        {"action": "fade_in", "who": "bob", "rt": 0.2},
        {"action": "attach_gloves", "who": "bob", "color": "#cc3333"},
        {"action": "attach_shoes", "who": "bob", "color": "#1a1a1a"},
        {"action": "wait", "frames": 3}]
    T, log = tt.trace_actions(actions, tmp_path)
    kinds = sorted(o["kind"] for o in T["overlays"])
    assert kinds == ["glove", "glove", "shoe", "shoe"]
    shoe = next(o for o in T["overlays"] if o["kind"] == "shoe")
    # the shoe of attach_shoes: 0.32 long, 0.40 of that high
    assert shoe["size"][0] == pytest.approx(0.32 + 0.02, abs=0.03)
    assert "'attach_gloves' is deprecated" in log
    assert "'attach_shoes' is deprecated" in log
    assert T["prop_objects"] == [] or all(
        "garment" not in json.dumps(p.get("model")) for p in
        T["prop_objects"])


# ── Blender ──────────────────────────────────────────────────────────────

def test_garments_are_built_in_blender_and_follow_their_wearer(
        hat_project):
    import test_blender_build as tb
    traces, _, tmp = hat_project
    trace = tmp / "scene3.trace.json"
    out = tmp / "scene3.blend"
    log = tb._build(trace, out, tmp)
    assert "'kind': 'garment'" in log
    T = traces["scene3"]
    hat = tt.prop_object(T, "bob_hat")
    root = f"prop.bob_hat.{hat['id']}"
    last = int(T["duration"] * 15) - 1
    bf = lambda f: 1 + f * 2
    got = tb._probe("blender_prop_probe.py", tmp, out,
                    f"{root}@{bf(last)},rex.head@{bf(last)}",
                    tag="PROPS ")
    assert f"{root}.brim" in got["objects"]
    assert f"{root}.crown" in got["objects"]
    hx, _, hz = got["at"][f"{root}@{bf(last)}"]["loc"]
    rx, _, rz = got["at"][f"rex.head@{bf(last)}"]["loc"]
    assert not got["at"][f"{root}@{bf(last)}"]["hidden"]
    assert abs(hx - rx) < 0.05 and 0.2 < hz - rz < 0.6


def test_validating_writes_the_ledger_playing_writes(hat_project,
                                                      tmp_path):
    """Garment sizes come from the cast entries, so the validator (which
    builds no figure) and the player agree on every ledger entry."""
    from pam.validate import validate_project
    _, played, _ = hat_project
    proj = tmp_path / "hat-handoff"
    shutil.copytree(HAT_PROJECT, proj)
    side = json.loads((proj / "pam_sidecar.json").read_text())
    for b in side:
        if b.get("action") == "continuity":
            b["ledger"] = {}
    (proj / "pam_sidecar.json").write_text(json.dumps(side))
    validate_project(proj / "pam_sidecar.json")
    side = json.loads((proj / "pam_sidecar.json").read_text())
    validated = next(b for b in side
                     if b.get("action") == "continuity")["ledger"]
    assert validated == played


def test_library_outfits_resolve_and_are_well_formed():
    import os
    for f in sorted(os.listdir(wardrobe.OUTFIT_DIR)):
        if not f.endswith(".json"):
            continue
        bad = []
        items = wardrobe.outfit_items("x", f[:-5], {}, bad)
        assert bad == [] and items, f
    # a block of the same name wins over the library
    named = {"pet": [{"type": "bow_tie"}]}
    assert set(wardrobe.outfit_items("mio", "pet", named)) == {"mio_bow_tie"}
    assert set(wardrobe.outfit_items("rex", "pet", {})) == {"rex_collar"}


def test_garments_fade_out_with_their_wearer_and_come_back(tmp_path):
    actions = [
        {"action": "cast", "characters": {"bob": {
            "figure_type": "human", "pose": "standing_side",
            "scale": {"sy": 0.7, "sx": 0.7, "anchor": "lankle"},
            "offset": [0, 0, 0],
            "outfit": [{"type": "hat"}, {"type": "shoes"}]}}},
        {"action": "fade_in", "who": "bob", "rt": 0.2},
        {"action": "wait", "frames": 6},
        {"action": "fade_out", "who": "bob", "rt": 0.6},
        {"action": "wait", "frames": 6},
        {"action": "fade_in", "who": "bob", "rt": 0.2},
        {"action": "wait", "frames": 6}]
    T, _ = tt.trace_actions(actions, tmp_path)
    gone = T["visibility"]["bob"][1][0]
    back = T["visibility"]["bob"][2][0]
    for name in ("bob_hat", "bob_shoes.l", "bob_shoes.r"):
        rec = tt.prop_object(T, name)
        rows = [r[:2] for r in rec["visibility"]]
        assert [gone, False] in rows, name
        assert any(on and t >= back for t, on in rows), name
        # it fades with him (and is fully opaque when it comes back)
        op = rec["opacity"]
        assert any(0.0 < o["to"] < 0.5 for o in op)
        assert op[-1]["to"] == 1.0
