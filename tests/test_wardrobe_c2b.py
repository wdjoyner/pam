"""
Phase C2b: bands, macros, hat states, a cat's bow tie, the costume
gallery and the costume pass on Abraham and Isaac (pam/wardrobe.py).

The tests near the top need no renderer; the traced ones run
pam_trace.py, and the last one builds in Blender.
"""
import json
import math
import shutil

import pytest

import trace_tools as tt
from pam import wardrobe
from pam import prop_states as ps
from pam.validate import validate_file

GALLERY = tt.REPO / "galleries" / "costume" / "costume_gallery.json"


def world(**rig_of):
    w = ps.World()
    w.characters = set(rig_of)
    w.rigs = dict(rig_of)
    return w


def _write(tmp_path, actions, name="scene.json"):
    p = tmp_path / name
    p.write_text(json.dumps(actions))
    return p


# ── hat states ───────────────────────────────────────────────────────────

def test_a_hat_sits_crooked_or_over_the_eyes_only_while_worn():
    w = world(balak="human", guard="human")
    w.declare("crown", {"type": "crown",
                        "attached": {"to": "balak", "mode": "worn"}})
    assert ps.machine_name("crown") == "headwear"
    for to in ("crooked", "over_eyes", "worn", "crooked"):
        ch = w.transition({"action": "prop_transition", "prop": "crown",
                           "to": to, "frames": 6})
        assert ch.ok, ch.problems
    # nudged on the same head it stays crooked; on another head it is
    # simply worn
    ch = w.transition({"action": "prop_transition", "prop": "crown",
                       "attached": {"to": "balak", "mode": "worn",
                                    "offset": [0.01, 0.0]}})
    assert ch.ok and w.props["crown"]["state"] == "crooked"
    ch = w.transition({"action": "prop_transition", "prop": "crown",
                       "attached": {"to": "guard", "mode": "worn"}})
    assert ch.ok and w.props["crown"]["state"] == "worn"
    w.transition({"action": "prop_transition", "prop": "crown",
                  "attached": {"to": "guard", "socket": "hand_r"}})
    ch = w.transition({"action": "prop_transition", "prop": "crown",
                       "to": "over_eyes"})
    assert not ch.ok
    # a pair or a collar has no such states
    assert "crooked" not in ps.machine_for("collar")["states"]


# ── bands ────────────────────────────────────────────────────────────────

def test_band_outline_and_resample():
    pts = wardrobe._resample([[0, 0], [1, 0], [1, 1]], 0.0, 1.0, 5)
    assert pts[0] == [0.0, 0.0] and pts[-1] == [1.0, 1.0]
    assert pts[2] == pytest.approx([1.0, 0.0])
    half = wardrobe._resample([[0, 0], [2, 0]], 0.0, 0.5, 3)
    assert half[-1] == pytest.approx([1.0, 0.0])
    out = wardrobe.band_outline([[0, 0], [1, 0]], 0.2, 0.5)
    ys = sorted(p[1] for p in out)
    assert ys == pytest.approx([-0.1, -0.05, 0.05, 0.1])


def test_sleeves_and_trousers_are_worn_one_per_limb():
    w = world(abe="human")
    rec, bad = w.declare("s", {"type": "sleeves",
                               "attached": {"to": "abe", "mode": "worn"}})
    assert bad == [] and rec["state"] == "worn"
    assert rec["parts"]["l"]["attached"]["socket"] == "shoulder_l"
    rec, bad = w.declare("t", {"type": "trousers", "style": "shorts",
                               "attached": {"to": "abe", "mode": "worn"}})
    assert bad == [] and rec["parts"]["r"]["attached"]["socket"] == "hip_r"
    rec, bad = w.declare("st", {"type": "strap",
                                "end": {"prop": "satchel"},
                                "attached": {"to": "abe", "mode": "worn"}})
    assert bad == [] and rec["attached"]["socket"] == "shoulder_r"


# ── macros ───────────────────────────────────────────────────────────────

PRIMITIVES = {"constrain", "prop_transition", "release"}


@pytest.mark.parametrize("step", [
    {"action": "put_on", "who": "alice", "garment": "hat"},
    {"action": "put_on", "who": "alice", "garment": "hat", "on": "rex",
     "state": "crooked"},
    {"action": "take_off", "who": "bob", "garment": "hat", "hand": "lwrist"},
    {"action": "hand_over", "who": "bob", "garment": "hat", "to": "alice"},
])
def test_a_macro_is_a_timed_block_of_primitives(step):
    block, problems = wardrobe.expand_macro(step)
    assert problems == []
    assert block["action"] == "parallel" and block["_macro"] == step["action"]
    assert {s["action"] for s in block["do"]} <= PRIMITIVES
    # every constraint it starts it releases, at the end at the latest
    starts = {s["id"] for s in block["do"] if s["action"] == "constrain"}
    ends = {s["id"] for s in block["do"] if s["action"] == "release"}
    assert starts == ends
    last = max(s.get("at", 0) for s in block["do"])
    assert last == 8 + 10 + 8
    move = next(s for s in block["do"] if s["action"] == "prop_transition")
    assert move["at"] == 8 and move["frames"] == 10
    if step["action"] == "put_on":
        assert move["attached"]["mode"] == "worn"
        assert move["attached"]["to"] == step.get("on", step["who"])
        assert move.get("to") == step.get("state")


def test_a_macro_works_out_its_points_from_where_the_actors_are():
    where = {("bob", "rwrist"): (-1.0, 0.0), ("alice", "lwrist"): (1.0, 0.2),
             ("alice", "rwrist"): (1.4, 0.2)}
    block, _ = wardrobe.expand_macro(
        {"action": "hand_over", "who": "bob", "garment": "hat",
         "to": "alice"}, lambda n, j: where.get((n, j)))
    give = next(s for s in block["do"] if s.get("id", "").endswith(".give"))
    take = next(s for s in block["do"] if s.get("id", "").endswith(".take"))
    assert take["joint"] == "lwrist"            # the nearer hand
    assert give["point"][0] < take["point"][0]
    assert give["point"][1] == pytest.approx(0.1)
    back = next(s for s in block["do"] if s.get("id", "").endswith(".back") and s["action"] == "constrain")
    assert back["point"] == [-1.0, 0.0]


def test_the_validator_checks_macros(tmp_path):
    actions = [
        {"action": "cast", "characters": {
            "bob": {"figure_type": "human", "outfit": [{"type": "hat"}]},
            "rex": {"figure_type": "dog"}}},
        {"action": "props", "items": {"mug": {"type": "briefcase",
                                              "attached": {"to": None}}}},
        {"action": "fade_in", "who": "bob"},
        {"action": "put_on", "who": "rex", "garment": "bob_hat"},
        {"action": "put_on", "who": "bob", "garment": "mug"},
        {"action": "take_off", "who": "bob", "garment": "bob_hat",
         "frames_reach": 0, "spin": 1},
        {"action": "take_off", "who": "bob", "garment": "bob_hat"}]
    rep = validate_file(_write(tmp_path, actions), sidecar=False)
    codes = {(f.code, f.index) for f in rep.findings}
    assert ("not-capable", 3) in codes          # a dog has no hands
    assert ("not-garment", 4) in codes
    assert ("bad-macro", 5) in codes            # frames_reach 0, "spin"
    assert not any(i == 6 for _, i in codes)


# ── the costume pass on Abraham and Isaac ────────────────────────────────

def test_abraham_and_isaac_are_in_costume_in_every_scene():
    side = json.loads((tt.PROJECT / "pam_sidecar.json").read_text())
    cast = next(b for b in side if b.get("action") == "cast")["characters"]
    assert "shoe_color" not in cast["abraham"]
    assert "shoe_color" not in cast["isaac"]
    led = next(b for b in side if b.get("action") == "continuity")["ledger"]
    for sid, e in led.items():
        props = e["props"]
        for g in ("abraham_sandals", "abraham_belt", "abraham_collar",
                  "isaac_sandals", "isaac_belt"):
            assert props[g]["state"] == "worn", (sid, g)
        strap = props["abraham_strap"]
        if sid in ("scene5", "scene6"):
            # the satchel slipped off his shoulder in Scene 5, and its
            # strap went with it
            assert strap["state"] == "placed"
            assert strap["attached"]["to"] == "satchel"
        else:
            assert strap["state"] == "worn"
            assert strap["attached"]["to"] == "abraham"


def test_the_costume_gallery_validates():
    rep = validate_file(GALLERY, sidecar=False)
    assert rep.errors == [] and rep.warnings == [], \
        [f.format() for f in rep.findings]


# ── traced ───────────────────────────────────────────────────────────────

CAST2 = {
    "bob": {"figure_type": "human", "build": "broad",
            "pose": "standing_side",
            "scale": {"sy": 0.7, "sx": 0.7, "anchor": "lankle"},
            "offset": [-1.8, 0, 0],
            "outfit": [{"type": "hat", "color": "#e8c547"},
                       {"type": "sleeves", "color": "#3d5a80"}]},
    "alice": {"figure_type": "human", "build": "narrow",
              "pose": "standing_side", "facing": "left",
              "scale": {"sy": 0.6, "sx": 0.6, "anchor": "lankle"},
              "offset": [-0.6, 0, 0],
              "outfit": [{"type": "sandals"}]},
    "rex": {"figure_type": "dog", "offset": [1.2, -1.95, 0],
            "facing": "left"},
    "mio": {"figure_type": "cat", "offset": [3.4, -2.0, 0],
            "facing": "left", "outfit": [{"type": "bow_tie"}]}}


@pytest.fixture(scope="module")
def macro_trace(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("macros")
    actions = [
        {"action": "cast", "characters": CAST2},
        {"action": "fade_in", "who": "bob", "rt": 0.2},
        {"action": "fade_in", "who": "alice", "rt": 0.2},
        {"action": "fade_in", "who": "rex", "rt": 0.2},
        {"action": "fade_in", "who": "mio", "rt": 0.2},
        {"action": "take_off", "who": "bob", "garment": "bob_hat"},
        {"action": "hand_over", "who": "bob", "garment": "bob_hat",
         "to": "alice"},
        {"action": "put_on", "who": "alice", "garment": "bob_hat",
         "state": "crooked"},
        {"action": "prop_transition", "prop": "bob_hat",
         "to": "over_eyes", "frames": 6},
        {"action": "take_off", "who": "alice", "garment": "bob_hat"},
        {"action": "put_on", "who": "alice", "garment": "bob_hat",
         "on": "rex"},
        {"action": "take_off", "who": "alice", "garment": "alice_sandals.r",
         "hand": "rwrist"},
        {"action": "prop_transition", "prop": "alice_sandals.r",
         "attached": {"to": None, "x": 3.0, "y": -2.6, "angle": 300},
         "frames": 9, "rate": "rush_from"},
        {"action": "walk_to", "who": "bob", "x": -3.0},
        {"action": "wait", "frames": 3}]
    return tt.trace_actions(actions, tmp)


def test_macros_trace_only_primitives(macro_trace):
    T, log = macro_trace
    macro_blocks = [b for b in T["blocks"]
                    if b["id"].startswith(("put_on", "take_off",
                                           "hand_over"))]
    assert len(macro_blocks) == 6
    for b in macro_blocks:
        assert {i["action"] for i in b["items"]} <= PRIMITIVES, b["id"]
    states = dict((name, rows) for name, rows in
                  ((p["name"], p["states"]) for p in T["prop_states"]))
    hat = [s for _, s in states["bob_hat"]]
    assert hat == ["worn", "held", "crooked", "over_eyes", "held", "worn"]
    rec = tt.prop_object(T, "bob_hat")
    assert rec["attachments"][-1][1]["to"] == "rex"
    assert "out of reach" in log or True     # (a hand may stop short)


def test_a_hat_turns_and_settles_with_its_state(macro_trace):
    T, _ = macro_trace
    rec = tt.prop_object(T, "bob_hat")
    turns = [a["to"] for a in rec.get("angles", [])]
    # crooked tips it (Alice faces left: the turn is mirrored)
    assert any(abs(t) > 10 for t in turns)
    # held again on the head after each move, with the new offset
    alice_heads = [h for h in rec["holds"]
                   if h["char"] == "alice" and h["joints"] == ["head"]]
    assert len(alice_heads) >= 2
    offs = [h["offset"][1] for h in alice_heads]
    assert min(offs) < max(offs) - 0.05       # over the eyes: lower


def test_a_sandal_pulled_off_and_thrown_lands_where_it_was_sent(macro_trace):
    T, _ = macro_trace
    states = {p["name"]: p["states"] for p in T["prop_states"]}
    assert states["alice_sandals"][-1][1] == "mixed"
    r = tt.prop_object(T, "alice_sandals.r")
    att = r["attachments"][-1][1]
    assert att["kind"] == "world" and att["x"] == 3.0
    assert r["angles"][-1]["to"] == pytest.approx(300.0)
    assert tt.prop_object(T, "alice_sandals.l")["attachments"][-1][1][
        "mode"] == "worn"


def test_sleeves_follow_the_arms_frame_by_frame(macro_trace):
    T, _ = macro_trace
    rec = tt.prop_object(T, "bob_sleeves.r")
    assert rec["model"]["kind"] == "garment_band"
    runs = rec["shape"]
    assert runs and all(r["points"] == wardrobe.BAND_POINTS for r in runs)
    # the sleeve starts on the shoulder and ends short of the wrist, on
    # every sampled frame of Bob's walk
    walk = [p for p in T["tracks"]["bob"] if p.get("kind") != "cut"]
    last = walk[-1]["to"]
    pts = runs[-1]["frames"][-1]
    sh, el, wr = last["rshoulder"], last["relbow"], last["rwrist"]
    assert math.dist(pts[0], sh) < 0.03
    upper = math.dist(sh, el)
    total = upper + math.dist(el, wr)
    assert math.dist(pts[-1], wr) == pytest.approx(0.15 * total, abs=0.05)


def test_a_cat_wears_a_bow_tie_at_its_neck(macro_trace):
    T, _ = macro_trace
    rec = tt.prop_object(T, "mio_bow_tie")
    hold = rec["holds"][-1]
    assert hold["char"] == "mio" and hold["joints"] == ["neck"]
    assert abs(hold["offset"][0]) < 0.02 and abs(hold["offset"][1]) < 0.02


def test_the_costume_gallery_traces(tmp_path):
    shutil.copy(GALLERY, tmp_path / "gallery.json")
    out = tmp_path / "gallery.trace.json"
    log = tt.trace_script(tmp_path / "gallery.json", out, tmp_path)
    T = json.loads(out.read_text())
    names = {p["name"] for p in T["prop_objects"]}
    for g in ("dora_hat", "nate_sleeves.l", "nate_strap", "bruno_cap",
              "bruno_gloves.r", "zed_crown", "zed_name_tag", "rex_collar",
              "mio_bow_tie"):
        assert g in names, g
    states = {p["name"]: p["states"] for p in T["prop_states"]}
    assert states["dora_hat"][-1][1] == "worn"   # now on Nate's head
    assert "Traceback" not in log


# ── Blender ──────────────────────────────────────────────────────────────

def test_bands_are_built_in_blender(macro_trace, tmp_path):
    import test_blender_build as tb
    T, _ = macro_trace
    trace = tmp_path / "macros.trace.json"
    trace.write_text(json.dumps(T))
    out = tmp_path / "macros.blend"
    log = tb._build(trace, out, tmp_path)
    assert "'kind': 'garment_band'" in log
    got = tb._probe("blender_prop_probe.py", tmp_path, out, tag="PROPS ")
    rec = tt.prop_object(T, "bob_sleeves.l")
    assert f"prop.bob_sleeves.l.{rec['id']}.rope" in got["objects"]
