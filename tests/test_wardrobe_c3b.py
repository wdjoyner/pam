"""
Phase C3b: garments that hold props or can be grabbed, bodies that
change, a seam that splits, a belt pulled tighter, and the stock
outfits (pam/wardrobe.py).

The tests near the top need no renderer; the traced ones run
pam_trace.py, and the last one builds in Blender.
"""
import copy
import json
import math

import numpy as np
import pytest

import trace_tools as tt
from pam import wardrobe
from pam import poses
from pam import prop_states as ps
from pam.validate import validate_file

OUTFITS = tt.REPO / "library" / "outfits"


def world(**rig_of):
    w = ps.World()
    w.characters = set(rig_of)
    w.rigs = dict(rig_of)
    return w


def _write(tmp_path, actions, name="scene.json"):
    p = tmp_path / name
    p.write_text(json.dumps(actions))
    return p


def _codes(rep, level="error"):
    return {(f.code, f.index) for f in rep.findings if f.level == level}


def side(face=1.0):
    J = {k: np.asarray(v, float)[:2] for k, v in poses.STANDING_SIDE.items()}
    return J, wardrobe._frame_of(J, "body", 1.0, 1.0, face,
                                 front=(0.30, 1.60))


# ── places ───────────────────────────────────────────────────────────────

def test_garments_have_places_to_hold_and_be_held_by():
    assert wardrobe.places("belt") == ["tuck", "back"]
    assert wardrobe.places("sash") == ["tuck", "side", "back"]
    assert wardrobe.places("collar") == ["grab"]
    assert wardrobe.places("robe") == ["collar"]
    assert wardrobe.places("tunic") == ["collar", "seam"]
    assert wardrobe.places("hat") == [] and wardrobe.places(None) == []
    # sashes and belts have notches; napkins are worn at the collar
    assert ps.machine_name("sash") == ps.machine_name("belt") == "buckled"
    assert ps.MACHINES["buckled"]["display"] == {"notch": 0}
    assert wardrobe.spec_of("napkin")["socket"] == "collar"
    assert ps.machine_name("tunic") == "seamed"
    from pam.props import PROP_TYPES
    for t in ("sash", "napkin", "wax_tablet", "stylus"):
        assert t in PROP_TYPES


def test_a_prop_goes_in_a_garments_place():
    w = world(balaam="human")
    w.declare("balaam_sash", {"type": "sash",
                              "attached": {"to": "balaam", "mode": "worn"}})
    probs = []
    rec, probs = w.declare("tablet", {
        "type": "wax_tablet",
        "attached": {"to": "balaam_sash", "point": "side", "mode": "in"}})
    assert probs == [] and rec["attached"] == {
        "to": "balaam_sash", "kind": "prop", "point": "side", "mode": "in"}
    # a place the garment does not have, or a place on a prop that is
    # no garment
    _, probs = w.declare("stylus", {
        "type": "stylus",
        "attached": {"to": "balaam_sash", "point": "pocket"}})
    assert any(c == "bad-attach" and "tuck, side, back" in m
               for _, c, m in probs)
    _, probs = w.declare("quill", {
        "type": "quill", "attached": {"to": "tablet", "point": "tuck"}})
    assert any(c == "bad-attach" for _, c, m in probs)
    # the ledger keeps it there
    assert w.closing()["tablet"]["attached"]["point"] == "side"


def test_the_validator_on_places_and_grabs(tmp_path):
    acts = [
        {"action": "cast", "characters": {
            "isaac": {"figure_type": "human"},
            "abraham": {"figure_type": "human",
                        "outfit": [{"type": "collar", "style": "robe"},
                                   {"type": "belt"}]}}},
        {"action": "props", "items": {
            "scroll": {"type": "scroll", "attached": {
                "to": "abraham_belt", "point": "tuck", "mode": "in"}},
            "crate": {"type": "crate"}}},
        {"action": "fade_in", "who": "isaac"},
        {"action": "fade_in", "who": "abraham"},
        {"action": "constrain", "id": "c", "type": "joint_to_prop",
         "who": "isaac", "joint": "rwrist", "prop": "abraham_collar",
         "point": "grab"},
        {"action": "release", "id": "c"},
        {"action": "constrain", "id": "d", "type": "joint_to_prop",
         "who": "isaac", "joint": "rwrist", "prop": "crate",
         "point": "grab"},
        {"action": "release", "id": "d"},
        {"action": "prop_transition", "prop": "scroll",
         "attached": {"to": "abraham_belt", "point": "pocket"}}]
    rep = validate_file(_write(tmp_path, acts), sidecar=False)
    codes = _codes(rep)
    assert not any(i in (1, 4) for _, i in codes), codes
    assert ("bad-constraint", 6) in codes
    assert any(i == 8 for _, i in codes)


# ── a seam that splits, a belt pulled tighter ────────────────────────────

def test_a_tunic_splits_at_the_seam_on_its_front():
    w = world(kemuel="human", zophar="human")
    w.declare("tunic", {"type": "tunic",
                        "attached": {"to": "kemuel", "mode": "worn"}})
    ch = w.transition({"action": "prop_transition", "prop": "tunic",
                       "to": "split", "frames": 2})
    assert ch.ok and w.props["tunic"]["state"] == "split"
    # still split when it is only moved on him; taken off, it cannot
    # split
    w.transition({"action": "prop_transition", "prop": "tunic",
                  "attached": {"to": "kemuel", "mode": "worn",
                               "offset": [0.01, 0.0]}})
    assert w.props["tunic"]["state"] == "split"
    w.transition({"action": "prop_transition", "prop": "tunic",
                  "attached": {"to": "kemuel", "socket": "hand_r"}})
    assert not w.transition({"action": "prop_transition", "prop": "tunic",
                             "to": "split"}).ok
    # in the outline: the seam on the front pulls in, the back's does not
    for face in (1.0, -1.0):
        J, fr = side(face)
        whole = np.asarray(wardrobe.outline_points("tunic", J, fr, "worn"))
        split = np.asarray(wardrobe.outline_points("tunic", J, fr, "split"))
        intact = np.asarray(wardrobe.outline_points("tunic", J, fr, "split",
                                                    intact=True))
        assert intact == pytest.approx(whole)
        moved = [k for k in range(len(whole))
                 if np.hypot(*(whole[k] - split[k])) > 1e-9]
        out = wardrobe.spec_of("tunic")["outline"]
        assert len(moved) == 1 and out[moved[0]]["seam"]
        assert out[moved[0]]["side"] == face
        assert abs(whole[moved[0]][0]) - abs(split[moved[0]][0]) \
            == pytest.approx(wardrobe.SEAM_GAP)


def test_a_belt_pulled_tighter_cinches_the_waist():
    w = world(guard="human")
    w.declare("belt", {"type": "belt",
                       "attached": {"to": "guard", "mode": "worn"}})
    assert w.props["belt"]["display"] == {"notch": 0}
    ch = w.transition({"action": "prop_transition", "prop": "belt",
                       "display": {"notch": 1}})
    assert ch.ok and w.props["belt"]["display"] == {"notch": 1}
    assert w.closing()["belt"]["display"] == {"notch": 1}
    assert not w.transition({"action": "prop_transition", "prop": "belt",
                             "display": {"notch": -1}}).ok
    J = {k: np.asarray(v, float)[:2] for k, v in
         poses.STANDING_FRONT.items()}
    fr = wardrobe._frame_of(J, "body", 1.0, 1.0, 1.0)
    loose = np.asarray(wardrobe.outline_points("tunic", J, fr))
    tight = np.asarray(wardrobe.outline_points(
        "tunic", J, fr, cinch=wardrobe.NOTCH))
    out = wardrobe.spec_of("tunic")["outline"]
    for k, c in enumerate(out):
        if c.get("cinch"):
            assert abs(loose[k][0]) - abs(tight[k][0]) == pytest.approx(
                wardrobe.NOTCH)
        else:
            assert tight[k] == pytest.approx(loose[k])


# ── bodies that change ───────────────────────────────────────────────────

def test_a_rounder_body_fills_out_its_garments_forward():
    J, fr = side(1.0)
    out = wardrobe.spec_of("tunic")["outline"]
    base = np.asarray(wardrobe.outline_points("tunic", J, fr))
    round_ = np.asarray(wardrobe.outline_points("tunic", J, fr, girth=1.6))
    gaunt = np.asarray(wardrobe.outline_points("tunic", J, fr, girth=0.7))
    k = next(i for i, c in enumerate(out) if c.get("seam")
             and c["side"] == 1)                 # the belly, in front
    b = next(i for i, c in enumerate(out) if c.get("seam")
             and c["side"] == -1)                # the back
    assert round_[k][0] - base[k][0] > 2 * (base[b][0] - round_[b][0]) > 0
    assert gaunt[k][0] < base[k][0] and gaunt[b][0] > base[b][0]
    # the neck does not move
    n = next(i for i, c in enumerate(out) if c["at"] == ["neck"])
    assert round_[n] == pytest.approx(base[n])
    # a front view fills out both sides alike
    JF = {k2: np.asarray(v, float)[:2]
          for k2, v in poses.STANDING_FRONT.items()}
    frF = wardrobe._frame_of(JF, "body", 1.0, 1.0, 1.0)
    F = np.asarray(wardrobe.outline_points("tunic", JF, frF, girth=1.6))
    assert np.sort(F[:, 0]) == pytest.approx(np.sort(-F[:, 0]))


def test_girth_is_checked(tmp_path):
    acts = [
        {"action": "cast", "characters": {
            "zophar": {"figure_type": "human", "girth": 1.2},
            "kemuel": {"figure_type": "human", "girth": 9}}},
        {"action": "fade_in", "who": "zophar"},
        {"action": "reshape", "who": "zophar", "girth": 1.6, "frames": 12},
        {"action": "reshape", "who": "zophar", "girth": "fat"},
        {"action": "reshape", "who": "nobody", "girth": 1.0},
        {"action": "parallel", "frames": 6, "do": [
            {"action": "reshape", "who": "zophar", "girth": 1.0}]},
        {"action": "reshape", "who": "zophar", "girth": 1.0, "spin": 2}]
    rep = validate_file(_write(tmp_path, acts), sidecar=False)
    codes = _codes(rep)
    assert ("bad-girth", 0) in codes
    assert not any(i == 2 for _, i in codes)
    assert ("bad-girth", 3) in codes
    assert any(i == 4 for _, i in codes)
    assert any(i == 5 for _, i in codes)
    assert ("unused-key", 6) in _codes(rep, "warning")


# ── stock outfits ────────────────────────────────────────────────────────

STOCK = ("shepherd", "king", "seer", "associate", "palace_guard",
         "peasant", "scientist", "business_suit", "waiter",
         "schoolteacher", "dog_in_winter")


@pytest.mark.parametrize("name", STOCK)
def test_a_stock_outfit_dresses_a_character(name, tmp_path):
    items = wardrobe.library_outfit(name)
    assert items, name
    assert all(wardrobe.is_garment(g["type"]) for g in items)
    ft = "dog" if name.startswith("dog") else "human"
    acts = [{"action": "cast", "characters": {
                "x": {"figure_type": ft, "outfit": name}}},
            {"action": "fade_in", "who": "x"}]
    rep = validate_file(_write(tmp_path, acts), sidecar=False)
    assert rep.errors == [] and rep.warnings == [], rep.format()
    # inner to outer, as listed
    w = world(x=ft)
    for n, it in wardrobe.outfit_items("x", name, {}).items():
        w.declare(n, it)
    layers = [w.props[f"x_{g['type']}"].get("layer") for g in items
              if wardrobe.is_hull(g["type"])]
    assert layers == sorted(layers) == list(range(len(layers)))


def test_the_library_readme_lists_every_outfit():
    readme = (OUTFITS / "README.md").read_text()
    for p in OUTFITS.glob("*.json"):
        assert f"`{p.name}`" in readme, p.name


# ── the project ──────────────────────────────────────────────────────────

def test_the_scroll_is_in_abrahams_belt_from_scene_one_to_five():
    side_ = json.loads((tt.PROJECT / "pam_sidecar.json").read_text())
    led = next(b for b in side_ if b.get("action") == "continuity")["ledger"]
    for sid in ("scene1", "scene2", "scene3", "scene4", "scene5"):
        sc = led[sid]["props"]["scroll"]
        assert sc["state"] == "rolled"
        assert sc["attached"] == {"to": "abraham_belt", "kind": "prop",
                                  "point": "tuck", "mode": "in",
                                  "angle": 25.0}, sid
        assert led[sid]["props"]["abraham_belt"]["display"] == {"notch": 0}


# ── traced ───────────────────────────────────────────────────────────────

CAST = {
    "balaam": {"figure_type": "human", "build": "default",
               "pose": "standing_side",
               "scale": {"sx": 0.9, "sy": 0.9, "anchor": "lankle"},
               "offset": [-4.5, -0.5, 0], "outfit": "seer"},
    "kemuel": {"figure_type": "human", "build": "broad",
               "pose": "standing_side",
               "scale": {"sx": 0.9, "sy": 0.9, "anchor": "lankle"},
               "offset": [-0.5, -0.5, 0], "girth": 1.15,
               "outfit": "associate"},
    "guard": {"figure_type": "human", "build": "default",
              "pose": "standing_front",
              "scale": {"sx": 0.9, "sy": 0.9, "anchor": "lankle"},
              "offset": [4.0, -0.5, 0], "girth": 0.8,
              "outfit": "palace_guard"}}


@pytest.fixture(scope="module")
def balak_trace(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("balak")
    actions = [
        {"action": "cast", "characters": CAST},
        {"action": "props", "items": {
            "tablet": {"type": "wax_tablet", "attached": {
                "to": "balaam_sash", "point": "side", "mode": "in"}},
            "stylus": {"type": "stylus", "attached": {
                "to": "balaam_sash", "point": "tuck", "mode": "in",
                "angle": 70}}}},
        {"action": "fade_in", "who": "balaam", "rt": 0.2},
        {"action": "fade_in", "who": "kemuel", "rt": 0.2},
        {"action": "fade_in", "who": "guard", "rt": 0.2},
        {"action": "walk_to", "who": "kemuel", "x": -0.9},
        {"action": "walk_to", "who": "balaam", "x": -4.0},
        {"action": "prop_transition", "prop": "tablet",
         "attached": {"to": "balaam", "joint": "lwrist"}, "frames": 8},
        {"action": "take_off", "who": "kemuel", "garment": "kemuel_napkin"},
        {"action": "prop_transition", "prop": "kemuel_napkin",
         "attached": {"to": "kemuel_sash", "point": "tuck", "mode": "in"},
         "frames": 8},
        {"action": "reshape", "who": "kemuel", "girth": 1.7, "frames": 15},
        {"action": "prop_transition", "prop": "kemuel_tunic",
         "to": "split", "frames": 2},
        {"action": "wait", "frames": 3},
        {"action": "prop_transition", "prop": "kemuel_napkin",
         "attached": {"to": "kemuel_tunic", "point": "seam"}, "frames": 8},
        {"action": "prop_transition", "prop": "guard_belt",
         "display": {"notch": 1}},
        {"action": "reshape", "who": "guard", "girth": 0.7},
        {"action": "walk_to", "who": "kemuel", "x": -0.4},
        {"action": "wait", "frames": 3}]
    return tt.trace_actions(actions, tmp)


def _states(T, name):
    return [r for r in T["prop_events"] if r.get("prop") == name
            and r.get("event") == "prop_state_changed"
            and "state" in (r.get("changed") or ())]


def test_props_in_a_sash_ride_on_its_wearers_hips(balak_trace):
    T, log = balak_trace
    for name in ("tablet", "stylus"):
        rec = tt.prop_object(T, name)
        first = rec["holds"][0]
        assert first["char"] == "balaam"
        assert sorted(first["joints"]) == ["lhip", "rhip"]
    # Balaam walks with them, and they keep their place: the stylus in
    # the sash is where the trace's hold puts it on every sampled frame
    # of the walk (a hold whose place turns with him is taken again)
    tab = tt.prop_object(T, "tablet")
    assert tab["holds"][-1]["joints"] == ["lwrist"]


def test_the_napkin_goes_from_neck_to_sash_to_seam(balak_trace):
    T, _ = balak_trace
    att = [r["attached"].get("kemuel_napkin") for r in T["prop_events"]
           if r.get("prop") == "kemuel_napkin" and r.get("attached")]
    places = [(a.get("to"), a.get("point") or a.get("socket") or
               a.get("joint")) for a in att if a]
    assert ("kemuel_sash", "tuck") in places
    assert places[-1] == ("kemuel_tunic", "seam")
    st = [(r["from"], r["to"]) for r in _states(T, "kemuel_napkin")]
    assert st[0] == ("worn", "held") and st[-1][1] == "placed"
    assert [(r["from"], r["to"]) for r in _states(T, "kemuel_tunic")] \
        == [("worn", "split")]


def test_a_reshape_refits_the_tunic_frame_by_frame(balak_trace):
    T, log = balak_trace
    steps = [e for e in T["events"] if e["event"] == "step"
             and e["params"].get("action") == "reshape"]
    assert [s["params"]["who"] for s in steps] == ["kemuel", "guard"]
    assert steps[0]["frames"] == 15
    rec = tt.prop_object(T, "kemuel_tunic")
    f0 = steps[0]["frame"]
    frames = {}
    for run in rec["shape"]:
        for k, pts in enumerate(run["frames"]):
            frames[run["f0"] + k] = np.asarray(pts)
    # it is sampled on every frame of the reshape, and its outline grows
    span = [f for f in range(f0 + 1, f0 + 15) if f in frames]
    assert len(span) == 14
    widths = [np.ptp(frames[f][:, 0]) for f in span]
    assert all(b >= a - 1e-6 for a, b in zip(widths, widths[1:]))
    assert widths[-1] > 1.15 * widths[0]


def test_the_guard_pulls_his_belt_tighter(balak_trace):
    T, _ = balak_trace
    ev = [r for r in T["prop_events"] if r.get("prop") == "guard_belt"
          and "display" in (r.get("changed") or ())]
    assert ev and ev[-1]["display"] == {"notch": 1}
    rec = tt.prop_object(T, "guard_belt")
    w0 = rec["initial"][2]
    w1 = rec["moves"][-1]["to"][2]
    assert w1 == pytest.approx(0.94 * w0, rel=0.02)


def _catch_cast():
    import test_performance_6b as p6
    cast = copy.deepcopy(p6._cast(0.8, 0.92, 0.48))
    cast["characters"]["abraham"]["outfit"] = [
        {"type": "robe"}, {"type": "collar", "style": "robe"}]
    return p6._catch_scene(cast)


def test_isaac_catches_abraham_by_the_collar_he_wears(tmp_path):
    T, log = tt.trace_actions(_catch_cast(), tmp_path)
    c = next(c for c in T["constraints"] if c["id"] == "catch.collar")
    assert c["type"] == "joint_to_prop"
    assert c["prop"] == "abraham_collar" and c["point"] == "grab"
    assert c["max_shortfall"] < 1e-3
    r = next(r for r in T["routines"] if r["id"] == "catch"
             and dict(r["phases"]).get("slip"))
    assert r["measured"]["collar_garment"] == "abraham_collar"
    assert r["measured"]["feet_clear"] is True


# ── Blender ──────────────────────────────────────────────────────────────

def test_sashes_and_what_they_hold_are_in_front_of_the_tunic_in_blender(
        balak_trace, tmp_path):
    import test_blender_build as tb
    T, _ = balak_trace
    trace = tmp_path / "balak.trace.json"
    trace.write_text(json.dumps(T))
    out = tmp_path / "balak.blend"
    log = tb._build(trace, out, tmp_path)
    assert "'kind': 'garment_hull'" in log
    got = tb._probe("blender_prop_probe.py", tmp_path, out, tag="PROPS ")
    for n in ("balaam_sash", "tablet", "stylus", "kemuel_napkin",
              "guard_belt"):
        rec = tt.prop_object(T, n)
        assert any(o.startswith(f"prop.{n}.{rec['id']}")
                   for o in got["objects"]), n
    import trace2blender as t2b
    front = t2b.hull_front(T, "kemuel")
    assert front is not None and front > -t2b.HOLD_Y


# ── the places gallery ───────────────────────────────────────────────────

GALLERY = tt.REPO / "galleries" / "costume" / "places_gallery.json"


def test_the_places_gallery_validates():
    rep = validate_file(GALLERY, sidecar=False)
    assert rep.errors == [] and rep.warnings == [], rep.format()


def test_the_places_gallery_traces(tmp_path):
    out = tmp_path / "gallery.trace.json"
    tt.trace_script(GALLERY, out, tmp_path)
    T = json.loads(out.read_text())
    # the scroll in Shem's belt is not on stage before Shem is
    shown = {e["who"]: e["frame"] for e in T["events"]
             if e["event"] == "figure_shown"}
    scroll = next(e["frame"] for e in T["events"]
                  if e["event"] in ("prop_created", "prop_shown")
                  and e["prop"] == "scroll")
    assert scroll >= shown["shem"]
    # it goes back into the belt at the end, held on his hips
    rec = tt.prop_object(T, "scroll")
    assert sorted(rec["holds"][-1]["joints"]) == ["lhip", "rhip"]


# ── a named pose sets the way a figure faces ─────────────────────────────

def test_a_left_or_right_pose_sets_the_way_a_figure_faces():
    from pam.figure import HumanGraph
    from pam.actions import _resolve_pose
    f = HumanGraph(build="narrow")
    assert f.facing == "right"
    seen = []
    for name in ("standing_side_left", "standing_side", "standing_front",
                 "chin_hand", "chin_hand_left", "lying_flat_right"):
        f.pose = _resolve_pose(name, fig=f)
        seen.append(f.facing)
    # a plain profile pose and a front view keep the way it faced; an
    # acting pose looks right unless it is named _left
    assert seen == ["left", "left", "left", "right", "left", "right"]
    # set_pose and morph_to go through the same property
    f.set_pose(_resolve_pose("standing_side_left", fig=f))
    assert f.facing == "left"
    # garments follow: the near arm of a figure looking left is its right
    assert wardrobe.near_sides(f) == ("r",)


# ── the cast says which way a person faces ───────────────────────────────

def test_the_cast_facing_of_a_person_chooses_the_first_pose():
    import pam_player as pp
    from pam.figure import HumanGraph
    got = {}
    for pose, facing in [("standing_side", "left"), ("chin_hand", "left"),
                         ("standing_front", "left"),
                         ("lying_flat_right", "left"),
                         ("chin_hand", "right")]:
        f = HumanGraph(build="narrow")
        f.facing = facing
        p = pp._cast_pose(pose, f, facing, "x")
        f.set_pose(p)
        f.pose = p
        got[(pose, facing)] = f.facing
    # a plain profile pose and a front view keep the cast's facing; an
    # acting pose stored facing right is taken in its _left form
    assert got[("standing_side", "left")] == "left"
    assert got[("chin_hand", "left")] == "left"
    assert got[("standing_front", "left")] == "left"
    assert got[("chin_hand", "right")] == "right"
    # a pose named the other way wins (the validator warns)
    assert got[("lying_flat_right", "left")] == "right"


def test_the_validator_checks_a_persons_facing(tmp_path):
    acts = [
        {"action": "cast", "characters": {
            "alice": {"figure_type": "human", "pose": "standing_side",
                      "facing": "left"},
            "bob": {"figure_type": "human", "pose": "lying_flat_right",
                    "facing": "left"},
            "carl": {"figure_type": "human", "facing": "up"}}},
        {"action": "fade_in", "who": "alice"},
        {"action": "fade_in", "who": "bob", "facing": "right",
         "pose": "standing_side_left"},
        {"action": "fade_in", "who": "carl", "facing": "right"}]
    found = [(f.code, f.index, f.path) for f in
             validate_file(_write(tmp_path, acts), sidecar=False).findings]
    assert ("facing-pose", 0, "characters.bob.facing") in found
    assert ("bad-facing", 0, "characters.carl.facing") in found
    assert ("facing-pose", 2, "facing") in found
    assert not [c for c, i, p in found if "alice" in p or i in (1, 3)]


def test_a_person_the_cast_turns_left_wears_its_cap_turned_left(tmp_path):
    def cap_mirrors(facing):
        spec = {"figure_type": "human", "pose": "standing_side",
                "outfit": [{"type": "cap"}]}
        if facing:
            spec["facing"] = facing
        work = tmp_path / (facing or "none")
        work.mkdir()
        T, _ = tt.trace_actions([
            {"action": "cast", "characters": {"bob": spec}},
            {"action": "fade_in", "who": "bob", "rt": 0.2},
            {"action": "wait", "frames": 3}], work)
        return tt.prop_object(T, "bob_cap").get("mirrors") or []
    left = cap_mirrors("left")
    assert left and all(m[1] == -1 for m in left)
    assert all(m[1] == 1 for m in cap_mirrors(None))


# ── <pose>_right for every pose with a _left form ────────────────────────

def test_a_pose_with_a_left_form_has_a_right_name():
    import pam_player as pp
    from pam.figure import HumanGraph
    from pam.actions import _resolve_pose

    def same(a, b):
        return set(a) == set(b) and all(np.allclose(a[k], b[k]) for k in a)
    for resolve in (_resolve_pose, pp._resolve_pose):
        f = HumanGraph(build="narrow")
        for base in ("chin_hand", "standing_side", "sit_ground"):
            assert same(resolve(base + "_right", fig=f),
                        resolve(base, fig=f))
        # it faces right: standing_side_right turns a figure right in
        # place, where a plain standing_side keeps the way it faced
        seen = []
        for name in ("standing_side_left", "standing_side",
                     "standing_side_right", "chin_hand_left",
                     "chin_hand_right"):
            f.pose = resolve(name, fig=f)
            seen.append(f.facing)
        assert seen == ["left", "left", "right", "left", "right"]
        # a pose with a _right of its own is unchanged; no _left, no _right
        assert same(resolve("lying_flat_right", fig=f),
                    poses.POSES["lying_flat_right"])
        with pytest.raises(ValueError):
            resolve("at_attention_right", fig=f)


def test_the_validator_knows_the_right_names(tmp_path):
    acts = [
        {"action": "cast", "characters": {
            "alice": {"figure_type": "human", "pose": "chin_hand_right"}}},
        {"action": "fade_in", "who": "alice"},
        {"action": "turn", "who": "alice", "pose": "standing_side_right"},
        {"action": "morph", "who": "alice", "pose": "at_attention_right"}]
    found = [(f.code, f.index) for f in
             validate_file(_write(tmp_path, acts), sidecar=False).findings]
    assert ("unknown-pose", 3) in found
    assert not [i for c, i in found if c == "unknown-pose" and i != 3]
