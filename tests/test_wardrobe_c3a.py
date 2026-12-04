"""
Phase C3a: region hulls, layering, the jacket and its buttons, and
Abraham's robe (pam/wardrobe.py).

The tests near the top need no renderer (a few build a figure, without
playing a scene); the traced ones run pam_trace.py, and the last ones
build in Blender.
"""
import json
import math

import numpy as np
import pytest

import trace_tools as tt
from pam import wardrobe
from pam import poses
from pam import prop_states as ps
from pam.validate import validate_file

GALLERY = tt.REPO / "galleries" / "costume" / "region_gallery.json"
# (the loose garments of Phase C7b, a cape, a scarf and coattails, are
# hulls too; tests/test_c7b.py has them)
HULLS = sorted(t for t, g in wardrobe.GARMENTS.items()
               if g.get("class") == "hull" and not g.get("loose"))


def world(**rig_of):
    w = ps.World()
    w.characters = set(rig_of)
    w.rigs = dict(rig_of)
    return w


def joints(pose):
    return {k: np.asarray(v, float)[:2] for k, v in pose.items()}


def front_frame():
    return wardrobe._frame_of(joints(poses.STANDING_FRONT), "body",
                              1.0, 1.0, 1.0)


def side_frame(pose=None, face=1.0):
    # a default figure's side pose: its shoulders 0.3 apart, 1.6 in front
    return wardrobe._frame_of(joints(pose or poses.STANDING_SIDE), "body",
                              1.0, 1.0, face, front=(0.30, 1.60))


# ── the registry and the recipes ─────────────────────────────────────────

def test_every_region_hull_is_registered_with_a_recipe():
    assert HULLS == ["dog_sweater", "dress", "jacket", "lab_coat", "robe",
                     "shirt", "skirt", "tunic", "vest"]
    for t in HULLS:
        g = wardrobe.spec_of(t)
        assert wardrobe.is_hull(t) and wardrobe.is_garment(t)
        assert g["model"] == "hull" and g["outline"]
        for c in g["outline"]:
            assert c["side"] in (-1, 0, 1)
            assert 1 <= len(c["at"]) <= 2
            for at in c["at"]:
                if isinstance(at, dict):
                    # two to four joints, weights summing to one
                    assert 2 <= len(at) <= 4
                    assert sum(at.values()) == pytest.approx(1.0)
        T = wardrobe.template(t)
        assert T.shape == (len(g["outline"]), 2)
        # its template hangs from its collar: the top middle is (0, 0)
        assert T[:, 1].max() == pytest.approx(0.0)
        assert wardrobe.anchor_index(t)
    # every hull has a prop builder; a jacket and a lab coat open
    from pam.props import PROP_TYPES
    assert all(t in PROP_TYPES for t in HULLS)
    assert ps.machine_name("jacket") == ps.machine_name("lab_coat") \
        == "fastened"
    assert ps.machine_name("robe") == "garment"


@pytest.mark.parametrize("gtype", ["shirt", "robe", "tunic", "dress",
                                   "vest", "skirt", "jacket", "lab_coat"])
def test_a_hull_is_symmetric_in_a_front_view(gtype):
    P = np.asarray(wardrobe.outline_points(
        gtype, joints(poses.STANDING_FRONT), front_frame(), "closed"))
    # the outline, mirrored, is itself (point for point, in some order)
    M = P * np.array([-1.0, 1.0])
    for p in M:
        assert np.min(np.hypot(*(P - p).T)) < 1e-9, (gtype, p)


def test_a_shirt_covers_the_torso_and_a_robe_reaches_the_shins():
    J = joints(poses.STANDING_FRONT)
    shirt = np.asarray(wardrobe.outline_points("shirt", J, front_frame()))
    robe = np.asarray(wardrobe.outline_points("robe", J, front_frame()))
    for P in (shirt, robe):
        # wider than the shoulders, up to the neck
        assert P[:, 0].max() > J["rshoulder"][0]
        assert P[:, 1].max() == pytest.approx(J["neck"][1] - 0.04)
    assert shirt[:, 1].min() == pytest.approx(J["lhip"][1] - 0.12)
    shin = (J["lknee"][1] + J["lankle"][1]) / 2
    assert J["lankle"][1] < robe[:, 1].min() < shin + 0.1


def test_a_side_view_still_has_a_body():
    """In a side view the two shoulders (and the two hips) are close
    together; every corner on a side is at least its width from the
    spine."""
    fr = side_frame()
    O, s, n = fr[0], fr[1], fr[2]
    J = joints(poses.STANDING_SIDE)
    for gtype in ("shirt", "robe", "tunic", "dress"):
        P = np.asarray(wardrobe.outline_points(gtype, J, fr))
        for c, p in zip(wardrobe.spec_of(gtype)["outline"], P):
            if c["side"]:
                d = float((p - O) @ n)
                assert c["side"] * d >= c["w"] - 1e-9, (gtype, c)


def test_a_robe_hem_follows_the_forward_knee():
    J = joints(poses.WALK_R_LIFT)
    fr = side_frame(poses.WALK_R_LIFT)
    P = np.asarray(wardrobe.outline_points("robe", J, fr))
    hem_front, hem_back = P[0], P[-1]
    knees = [J["lknee"][0], J["rknee"][0]]
    assert hem_front[0] > max(knees)
    assert hem_back[0] < min(knees)


def test_a_jacket_opens_down_the_middle_or_at_the_front():
    J = joints(poses.STANDING_FRONT)
    g = wardrobe.spec_of("jacket")
    closed = np.asarray(wardrobe.outline_points("jacket", J, front_frame(),
                                                "closed"))
    opened = np.asarray(wardrobe.outline_points("jacket", J, front_frame(),
                                                "open"))
    # its two fronts meet at the hem when it is closed, and part by its
    # gap on either side of the middle when it is open
    assert closed[0] == pytest.approx(closed[-2])
    assert opened[0][0] == pytest.approx(g["gap"])
    assert opened[-2][0] == pytest.approx(-g["gap"])
    # in a side view the opening is at the front edge: the side it faces
    for face, side in ((1.0, 1), (-1.0, -1)):
        S = np.asarray(wardrobe.outline_points(
            "jacket", joints(poses.STANDING_SIDE),
            side_frame(face=face), "open"))
        notch = S[[0, -2, -1]]
        assert all(side * x > 0.15 for x in notch[:, 0]), (face, notch)


def test_a_dog_sweater_goes_round_the_spine_back_above_belly():
    J = joints(poses.DOG_STANDING)
    fr = wardrobe._frame_of(J, "spine", 1.0, 1.0, 1.0)
    P = np.asarray(wardrobe.outline_points("dog_sweater", J, fr))
    belly, back = P[:3], P[3:]
    assert back[:, 1].min() > J["spine_mid"][1] > belly[:, 1].max()
    # a dog facing left is dressed the same way up
    L = {k: v * np.array([-1.0, 1.0]) for k, v in J.items()}
    frL = wardrobe._frame_of(L, "spine", 1.0, 1.0, -1.0)
    Q = np.asarray(wardrobe.outline_points("dog_sweater", L, frL))
    assert Q[3:, 1].min() > L["spine_mid"][1] > Q[:3, 1].max()


def test_held_and_laid_hulls_are_the_template_folded():
    T = wardrobe.template("jacket")
    held = np.asarray(wardrobe.hull_held("jacket", 1.0, 2.0, 0.8))
    laid = np.asarray(wardrobe.hull_laid("jacket", 1.0, -2.6, 0.8))
    k = wardrobe.HELD_FOLD * 0.8
    assert held == pytest.approx(np.array([1.0, 2.0]) + k * T)
    assert held[:, 1].max() == pytest.approx(2.0)     # hangs from the hand
    assert laid[:, 1].min() == pytest.approx(-2.6)    # lies on the floor
    assert np.ptp(laid[:, 1]) < np.ptp(held[:, 1]) / 2


# ── states and layers ────────────────────────────────────────────────────

def test_a_jacket_is_open_or_closed_while_it_is_worn():
    w = world(bob="human", alice="human")
    w.declare("jacket", {"type": "jacket",
                         "attached": {"to": "bob", "mode": "worn"}})
    assert w.props["jacket"]["state"] == "open"     # put on: open
    for to in ("closed", "open", "closed"):
        ch = w.transition({"action": "prop_transition", "prop": "jacket",
                           "to": to, "frames": 6})
        assert ch.ok, ch.problems
    # moved on the same wearer it stays buttoned
    ch = w.transition({"action": "prop_transition", "prop": "jacket",
                       "attached": {"to": "bob", "mode": "worn",
                                    "offset": [0.01, 0.0]}})
    assert ch.ok and w.props["jacket"]["state"] == "closed"
    # taken off it is held; held it cannot be buttoned
    w.transition({"action": "prop_transition", "prop": "jacket",
                  "attached": {"to": "bob", "socket": "hand_r"}})
    assert w.props["jacket"]["state"] == "held"
    ch = w.transition({"action": "prop_transition", "prop": "jacket",
                       "to": "closed"})
    assert not ch.ok
    # put on someone else, open, or buttoned at once
    ch = w.transition({"action": "prop_transition", "prop": "jacket",
                       "attached": {"to": "alice", "mode": "worn"},
                       "to": "closed"})
    assert ch.ok and w.props["jacket"]["state"] == "closed"
    # a robe has no buttons
    w.declare("robe", {"type": "robe",
                       "attached": {"to": "bob", "mode": "worn"}})
    assert w.props["robe"]["state"] == "worn"
    assert not w.transition({"action": "prop_transition", "prop": "robe",
                             "to": "closed"}).ok


def test_a_hull_put_on_later_goes_over_the_others():
    w = world(bob="human", alice="human")
    for n in ("shirt", "vest"):
        w.declare(f"bob_{n}", {"type": n,
                               "attached": {"to": "bob", "mode": "worn"}})
    w.declare("coat", {"type": "jacket",
                       "attached": {"to": "alice", "socket": "hand_r"}})
    assert [w.props[n].get("layer") for n in ("bob_shirt", "bob_vest",
                                              "coat")] == [0, 1, None]
    w.transition({"action": "prop_transition", "prop": "coat",
                  "attached": {"to": "bob", "mode": "worn"}})
    assert w.props["coat"]["layer"] == 2
    # taken off, the vest has no layer; put back on, it is outermost
    w.transition({"action": "prop_transition", "prop": "bob_vest",
                  "attached": {"to": "bob", "socket": "hand_l"}})
    assert "layer" not in w.props["bob_vest"]
    w.transition({"action": "prop_transition", "prop": "bob_vest",
                  "attached": {"to": "bob", "mode": "worn"}})
    assert w.props["bob_vest"]["layer"] == 3
    # the ledger keeps it
    assert w.closing()["bob_vest"]["layer"] == 3
    # a band or a hat has no layer
    w.declare("hat", {"type": "hat",
                      "attached": {"to": "bob", "mode": "worn"}})
    assert "layer" not in w.props["hat"]


def test_outfit_order_is_layer_order():
    acts = [{"action": "cast", "characters": {"bob": {
        "figure_type": "human",
        "outfit": [{"type": "shirt"}, {"type": "jacket"},
                   {"type": "sleeves"}]}}}]
    items = wardrobe.cast_outfits(acts)
    w = world(bob="human")
    for n, it in items.items():
        w.declare(n, it)
    assert w.props["bob_shirt"]["layer"] == 0
    assert w.props["bob_jacket"]["layer"] == 1


def _fig(build="default", side=False, facing="right"):
    from pam.figure import HumanGraph
    f = HumanGraph(build=build)
    if side:
        f.set_pose(f._bp["standing_side"])
    f.facing = facing
    return f


class _Mob:
    def __init__(self, z=0.0):
        self.z_index = z

    def set_z_index(self, z):
        self.z_index = z


def test_near_and_far_arms_change_places_as_a_figure_turns():
    f = _fig()
    assert wardrobe.near_sides(f) == ("l", "r")          # front view
    f.set_pose(f._bp["standing_side"])
    assert wardrobe.near_sides(f) == ("l",)               # facing right
    f.facing = "left"
    assert wardrobe.near_sides(f) == ("r",)
    # half way through a turn the shoulders are apart again
    from pam.poses import blend
    f.set_pose(blend(f._bp["standing_side"], f._bp["standing_front"], 0.8))
    assert wardrobe.near_sides(f) == ("l", "r")


def test_a_dressed_figure_is_drawn_in_layers():
    f = _fig(side=True)
    z = lambda m: float(m.z_index)
    shirt, robe = _Mob(), _Mob()
    sl, sr, strap = _Mob(), _Mob(), _Mob()
    knife, scroll = _Mob(), _Mob()
    worn = [("shirt", None, shirt, 0), ("robe", None, robe, 1),
            ("sleeves", "l", sl, 2), ("sleeves", "r", sr, 2),
            ("strap", None, strap, 3)]
    wardrobe.layer_figure(f, worn, [(knife, ["rwrist"]),
                                    (scroll, ["lwrist"])])
    far_arm = f.lines[("rshoulder", "relbow")]
    near_arm = f.lines[("lshoulder", "lelbow")]
    torso = f.lines[("lshoulder", "torso")]
    leg = f.lines[("lhip", "lknee")]
    head = f.dots["head"]
    # back to front
    order = [z(torso), z(far_arm), z(knife), z(sr), z(leg), z(shirt),
             z(robe), z(strap), z(near_arm), z(sl), z(scroll)]
    assert order == sorted(order) and len(set(order)) == len(order)
    assert z(near_arm) == z(head) == 0.0
    # it turns round: the arms (and the knife) change places
    f.facing = "left"
    wardrobe.layer_figure(f, worn, [(knife, ["rwrist"]),
                                    (scroll, ["lwrist"])])
    assert z(f.lines[("rshoulder", "relbow")]) == 0.0
    assert z(f.lines[("lshoulder", "lelbow")]) < z(sl) < z(leg)
    assert z(knife) == wardrobe.NEAR_HELD_Z and z(scroll) < z(leg)
    assert z(sr) == wardrobe.SLOT_Z["near_sleeve"]
    # undressed, it is one layer again
    wardrobe.layer_figure(f, [], [(knife, ["rwrist"]),
                                  (scroll, ["lwrist"])])
    assert {z(m) for m in list(f.lines.values()) + list(f.dots.values())
            + [scroll]} == {0.0}


def test_a_figure_in_sleeves_only_keeps_its_torso():
    f = _fig(side=True)
    sl, sr = _Mob(), _Mob()
    wardrobe.layer_figure(f, [("sleeves", "l", sl, 0),
                              ("sleeves", "r", sr, 0)])
    assert f.lines[("lshoulder", "torso")].z_index == 0.0
    assert f.lines[("lhip", "lknee")].z_index == 0.0
    assert f.lines[("rshoulder", "relbow")].z_index < sr.z_index < 0.0
    assert sl.z_index == wardrobe.SLOT_Z["near_sleeve"]


# ── macros and the validator ─────────────────────────────────────────────

def test_a_jacket_is_taken_by_its_collar():
    for act in ("put_on", "take_off"):
        blk, problems = wardrobe.expand_macro(
            {"action": act, "who": "bob", "garment": "jacket"},
            garment_type="jacket")
        assert problems == []
        grip = next(s for s in blk["do"] if s["action"] == "constrain")
        assert grip["point"] == "collar"
    blk, _ = wardrobe.expand_macro(
        {"action": "put_on", "who": "bob", "garment": "hat"},
        garment_type="hat")
    assert "point" not in blk["do"][0]


def test_the_validator_on_hulls(tmp_path):
    acts = [
        {"action": "cast", "characters": {
            "bob": {"figure_type": "human",
                    "outfit": [{"type": "shirt"}, {"type": "jacket"}]},
            "rex": {"figure_type": "dog",
                    "outfit": [{"type": "dog_sweater"}]}}},
        {"action": "props", "items": {"crate": {"type": "crate"}}},
        {"action": "fade_in", "who": "bob"},
        {"action": "prop_transition", "prop": "bob_jacket", "to": "closed",
         "frames": 6},
        {"action": "take_off", "who": "bob", "garment": "bob_jacket"},
        {"action": "prop_transition", "prop": "bob_jacket", "to": "closed"},
        {"action": "constrain", "id": "c", "type": "joint_to_prop",
         "who": "bob", "joint": "lwrist", "prop": "bob_shirt",
         "point": "collar"},
        {"action": "release", "id": "c"},
        {"action": "constrain", "id": "d", "type": "joint_to_prop",
         "who": "bob", "joint": "lwrist", "prop": "crate",
         "point": "collar"},
        {"action": "release", "id": "d"}]
    p = tmp_path / "scene.json"
    p.write_text(json.dumps(acts))
    rep = validate_file(p, sidecar=False)
    errs = {(f.code, f.index) for f in rep.findings if f.level == "error"}
    assert any(i == 5 for _, i in errs)       # buttoned in the hand
    assert ("bad-constraint", 8) in errs      # a crate has no collar
    assert not any(i in (3, 4, 6) for _, i in errs), errs


def test_the_region_gallery_validates():
    rep = validate_file(GALLERY, sidecar=False)
    assert rep.errors == [] and rep.warnings == [], \
        [(f.code, f.message) for f in rep.findings]


# ── Abraham's robe ───────────────────────────────────────────────────────

def test_abraham_wears_his_robe_in_every_scene():
    side = json.loads((tt.PROJECT / "pam_sidecar.json").read_text())
    cast = next(b for b in side if b.get("action") == "cast")["characters"]
    outfit = [g["type"] for g in cast["abraham"]["outfit"]]
    # the robe first, so everything else goes over it
    assert outfit[:2] == ["robe", "sleeves"]
    led = next(b for b in side if b.get("action") == "continuity")["ledger"]
    assert list(led) == [f"scene{k}" for k in range(1, 7)]
    for sid, e in led.items():
        robe = e["props"]["abraham_robe"]
        assert robe["state"] == "worn" and robe["layer"] == 0, sid
        assert robe["attached"]["to"] == "abraham"
        assert e["props"]["abraham_sleeves"]["state"] == "worn"


# ── traced ───────────────────────────────────────────────────────────────

CAST = {
    "bob": {"figure_type": "human", "build": "broad",
            "pose": "standing_side",
            "scale": {"sy": 0.7, "sx": 0.7, "anchor": "lankle"},
            "offset": [-1.8, 0, 0],
            "outfit": [{"type": "shirt"},
                       {"type": "jacket", "color": "#34495e"}]},
    "alice": {"figure_type": "human", "build": "narrow",
              "pose": "standing_side", "facing": "left",
              "scale": {"sy": 0.6, "sx": 0.6, "anchor": "lankle"},
              "offset": [-0.4, 0, 0],
              "outfit": [{"type": "dress", "color": "#7d3c98"}]}}


@pytest.fixture(scope="module")
def jacket_trace(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("jacket")
    actions = [
        {"action": "cast", "characters": CAST},
        {"action": "fade_in", "who": "bob", "rt": 0.2},
        {"action": "fade_in", "who": "alice", "rt": 0.2},
        {"action": "take_off", "who": "bob", "garment": "bob_jacket"},
        {"action": "hand_over", "who": "bob", "garment": "bob_jacket",
         "to": "alice"},
        {"action": "put_on", "who": "alice", "garment": "bob_jacket"},
        {"action": "prop_transition", "prop": "bob_jacket", "to": "closed",
         "frames": 6},
        {"action": "walk_to", "who": "alice", "x": 0.6},
        {"action": "wait", "frames": 3}]
    return tt.trace_actions(actions, tmp)


def _states(T, name):
    return [r for r in T["prop_events"] if r.get("prop") == name
            and r.get("event") == "prop_state_changed"
            and "state" in (r.get("changed") or ())]


def test_the_jacket_goes_from_bob_to_alice_and_is_buttoned(jacket_trace):
    T, log = jacket_trace
    st = [(r["from"], r["to"]) for r in _states(T, "bob_jacket")]
    assert st == [("open", "held"), ("held", "open"), ("open", "closed")]
    # only primitives are traced, and the hand is on the collar
    assert not any(b.get("_macro") for b in T.get("blocks") or ())
    grips = [c for c in T["constraints"] if c.get("prop") == "bob_jacket"]
    assert grips and all(c.get("point") == "collar" for c in grips)


def test_a_hull_is_traced_corner_by_corner(jacket_trace):
    T, _ = jacket_trace
    rec = tt.prop_object(T, "bob_jacket")
    m = rec["model"]
    assert m["kind"] == "garment_hull" and m["garment"] == "jacket"
    n = len(wardrobe.spec_of("jacket")["outline"])
    assert m["corners"] == n
    runs = rec["shape"]
    assert runs and all(r["points"] == n for r in runs)
    # every frame of the moves is sampled, and of the buttoning
    last = runs[-1]
    assert last["f1"] - last["f0"] + 1 == len(last["frames"])
    # buttoned, its two fronts meet; on Alice's walk it is sampled on
    # every frame and ends round her body
    final = np.asarray(last["frames"][-1])
    assert final[0] == pytest.approx(final[-2], abs=1e-3)
    walk = [p for p in T["tracks"]["alice"] if p.get("kind") != "cut"]
    end = walk[-1]["to"]
    neck = np.asarray(end["neck"])
    assert np.min(np.hypot(*(final - neck).T)) < 0.15
    # Bob's shirt stays on him, under where the jacket was
    shirt = tt.prop_object(T, "bob_shirt")
    assert shirt["model"]["kind"] == "garment_hull"


def test_the_region_gallery_traces(tmp_path):
    out = tmp_path / "gallery.trace.json"
    tt.trace_script(GALLERY, out, tmp_path)
    T = json.loads(out.read_text())
    kinds = {}
    for r in T["prop_objects"]:
        m = r.get("model") or {}
        if m.get("kind") == "garment_hull":
            kinds[m["garment"]] = kinds.get(m["garment"], 0) + 1
    assert set(kinds) == set(HULLS)
    # the jacket ends on Bruno, buttoned over his robe
    st = _states(T, "nate_jacket")
    assert st[-1]["to"] == "closed"
    # the three human builds (and a dog) wear them
    side = json.loads(GALLERY.read_text())
    cast = next(s for s in side if s.get("action") == "cast")["characters"]
    builds = {c.get("build") for c in cast.values()
              if any(wardrobe.is_hull(g["type"]) for g in c["outfit"])}
    assert {"default", "narrow", "broad", None} <= builds


# ── Blender ──────────────────────────────────────────────────────────────

def test_hulls_are_built_in_blender_from_their_traced_outlines(
        jacket_trace, tmp_path):
    import test_blender_build as tb
    T, _ = jacket_trace
    trace = tmp_path / "jacket.trace.json"
    trace.write_text(json.dumps(T))
    out = tmp_path / "jacket.blend"
    log = tb._build(trace, out, tmp_path)
    assert "'kind': 'garment_hull'" in log
    names = []
    for n in ("bob_jacket", "bob_shirt", "alice_dress"):
        rec = tt.prop_object(T, n)
        names.append((n, rec, f"prop.{n}.{rec['id']}.hull"))
    run = tt.prop_object(T, "bob_jacket")["shape"][-1]
    frames = [run["f0"], (run["f0"] + run["f1"]) // 2, run["f1"]]
    got = tb._probe("blender_hull_probe.py", tmp_path, out,
                    ",".join(o for _, _, o in names),
                    ",".join(str(1 + 2 * f) for f in frames), tag="HULL ")
    for f in frames:
        row = got[str(1 + 2 * f)]
        pts = run["frames"][f - run["f0"]]
        hull = row[names[0][2]]
        assert hull["shown"] and hull["fill"] == "BOTH" and hull["cyclic"]
        assert np.asarray(hull["points"]) == pytest.approx(np.asarray(pts),
                                                           abs=2e-3)
        # the jacket is the outer layer: a deeper slab than the shirt
        assert hull["depth"] > row[names[1][2]]["depth"] > 0
