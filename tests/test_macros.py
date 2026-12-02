"""
Phase C4a: prop descriptions (sockets, roles, affordances, containers),
the throw (a move that arcs and spins), the generic macros
(pam/macros.py), the interactive props (cup, jug, box, book, a door that
opens), the action and prop galleries, and their Blender build.

The tests near the top need no renderer; the traced ones run
pam_trace.py on the gallery clips (about a minute), and the last ones
build in Blender.
"""
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import trace_tools as tt
from pam import macros
from pam import prop_states as ps
from pam import props_library as plib
from pam.validate import validate_file

ACTIONS = tt.REPO / "galleries" / "actions"
CLIPS = sorted(p.name for p in ACTIONS.glob("action_*.json"))
PROP_GALLERY = tt.REPO / "galleries" / "props" / "prop_gallery.json"
PRIMITIVES = {"walk_to", "morph", "constrain", "release",
              "prop_transition",
              # (Phase C4b: ride_to trots the mount)
              "trot_to"}


def world(**rig_of):
    w = ps.World()
    w.characters = set(rig_of)
    w.rigs = dict(rig_of)
    return w


def _write(tmp_path, actions, name="scene.json"):
    p = tmp_path / name
    p.write_text(json.dumps(actions))
    return p


CAST = {"action": "cast", "characters": {
    "bob": {"figure_type": "human", "pose": "standing_side",
            "offset": [-2.0, 0, 0]},
    "rex": {"figure_type": "dog", "offset": [2.0, -1.95, 0]}}}


# ── prop descriptions ────────────────────────────────────────────────────

def test_every_description_is_sound():
    descs = plib.descriptions()
    assert {"chair", "desk", "door", "briefcase", "satchel", "rope", "cup",
            "jug", "box", "book"} <= set(descs)
    for name, d in descs.items():
        assert plib.check(d) == [], (name, plib.check(d))


def test_a_description_covers_its_aliases():
    assert plib.describe("table")["prop"] == "desk"
    assert plib.describe("mug")["prop"] == "cup"
    assert plib.describe("pitcher")["prop"] == "jug"
    assert plib.describe("nothing_like_it") is None


def test_sockets_are_fractions_of_the_box():
    # every prop has the five box points; a description adds its own
    assert set(plib.BOX_POINTS) <= set(plib.sockets("rock"))
    assert plib.fraction("chair", "top") == (0.0, 0.5)
    assert plib.box_xy((1.0, 2.0, 0.7, 1.18), "chair", "seat") == \
        pytest.approx((1.0, 2.0 - 0.034 * 1.18))
    # mirrored
    x, _ = plib.box_xy((0.0, 0.0, 1.0, 1.0), "cup", "handle", flip=-1)
    assert x == pytest.approx(-0.455)
    assert plib.fraction("cup", "nope") is None


def test_a_socket_moves_with_the_state_and_part_way_with_the_swing():
    closed = plib.fraction("box", "lid_edge", "closed")
    opened = plib.fraction("box", "lid_edge", "open")
    assert closed != opened
    half = plib.fraction("box", "lid_edge", swing=0.5)
    assert half == pytest.approx(((closed[0] + opened[0]) / 2,
                                  (closed[1] + opened[1]) / 2))


def test_roles_affordances_and_containers():
    assert plib.first_role("cup", "grip") == "handle"
    assert plib.role("desk", "surface")[0] == "surface_center"
    assert plib.affords("chair", "sit_on")
    assert not plib.affords("cup", "sit_on")
    # a prop type with no description is a plain rigid prop
    assert plib.affordances("flower") == list(plib.RIGID)
    assert plib.container("cup")["liquid"] is True
    assert plib.container("satchel")["hides_contents"] is True
    assert plib.container("chair") is None
    assert plib.open_states("scroll") == ("unrolled", "rolled")
    assert plib.facing("chair") == 1


def test_check_reports_a_bad_description():
    bad = {"prop": "x", "format": 1, "types": ["x"],
           "categories": ["rigid", "squishy"],
           "sockets": {"a": {"x": 0.9, "y": 0.0}},
           "roles": {"seat": "nowhere", "flavor": "a"},
           "affordances": ["sit_on", "fly", "drink"]}
    msgs = " / ".join(plib.check(bad))
    for frag in ("squishy", "'x' must be a fraction", "'nowhere'",
                 "unknown role 'flavor'", "unknown affordance 'fly'",
                 "'drink' needs a container"):
        assert frag in msgs, frag


# ── the books: sockets, machines, a throw ────────────────────────────────

def test_an_attachment_to_a_described_socket_of_a_prop():
    w = world(bob="human")
    w.note_prop("desk", "desk")
    bad = []
    att = w.normalize({"to": "desk", "socket": "surface_right"}, bad)
    assert bad == [] and att["socket"] == "surface_right" \
        and att["point"] == "surface_right"
    bad = []
    w.normalize({"to": "desk", "socket": "seat"}, bad)
    assert bad and bad[0][1] == "unknown-socket" and "surface_left" in \
        bad[0][2]


def test_the_new_props_have_machines_and_stand_on_their_y():
    w = world()
    rec, problems = w.declare("cup", {"type": "cup", "x": 1.0, "y": -1.9,
                                      "state": "filled",
                                      "display": {"level": 60}})
    assert problems == []
    assert rec["machine"] == "vessel" and rec["display"]["level"] == 60
    assert rec["attached"]["by"] == "bottom"
    rec, _ = w.declare("box", {"type": "box", "x": 0.0, "y": -2.6})
    assert rec["machine"] == "openable" and rec["state"] == "closed"
    assert rec["display"]["swing"] == 0
    rec, _ = w.declare("door", {"type": "door", "x": 0.0, "y": -2.6,
                                "state": "open"})
    assert rec["display"]["swing"] == 100
    # a door with no state key is the door it always was
    assert not ps.is_stateful_item({"type": "door", "x": 1.0})
    assert ps.is_stateful_item({"type": "book"})


def test_opening_swings_over_the_steps_frames():
    w = world()
    w.declare("box", {"type": "box"})
    ch = w.transition({"action": "prop_transition", "prop": "box",
                       "to": "open", "frames": 10})
    assert ch.ok and "display" in ch.changed
    assert ch.display_from["swing"] == 0 and ch.display["swing"] == 100


def test_a_throw_arcs_and_spins_only_a_move_that_takes_frames():
    w = world(bob="human")
    w.declare("rock", {"type": "rock", "attached": {"to": "bob"}})
    ch = w.transition({"action": "prop_transition", "prop": "rock",
                       "attached": {"to": None, "x": 2.0, "y": -2.6},
                       "frames": 9, "arc": 0.8, "spin": 360})
    assert ch.ok and ch.arc == 0.8 and ch.spin == 360
    ch = w.transition({"action": "prop_transition", "prop": "rock",
                       "attached": {"to": None, "x": 1.0}, "arc": "high"})
    assert not ch.ok and ch.problems[0][1] == "bad-throw"
    ch = w.transition({"action": "prop_transition", "prop": "rock",
                       "attached": {"to": None, "x": 1.0}, "arc": 0.5})
    assert any(c == "bad-throw" for _, c, _ in ch.problems)


# ── the macros ───────────────────────────────────────────────────────────

def test_which_steps_are_macros():
    # the old pick_up and stand_up keep their meaning
    assert not macros.is_macro({"action": "pick_up", "who": "b",
                                "prop": "p"})
    assert macros.is_macro({"action": "pick_up", "who": "b", "prop": "p",
                            "hand": "rwrist"})
    assert not macros.is_macro({"action": "stand_up", "who": "b"})
    assert macros.is_macro({"action": "stand_up", "who": "b"},
                           seated={"b": ("b", "chair", 0.0, 1)})
    for act in ("place", "give", "throw", "sit_on", "open", "close",
                "read", "drink", "put_in", "take_out", "fill", "empty"):
        assert macros.is_macro({"action": act, "who": "b", "prop": "p"})
    assert not macros.is_macro({"action": "place", "_comment": "off"})


@pytest.mark.parametrize("step", [
    {"action": "pick_up", "who": "bob", "prop": "mug", "hand": "lwrist"},
    {"action": "place", "who": "bob", "prop": "mug", "on": "desk"},
    {"action": "give", "who": "bob", "prop": "mug", "to": "amy"},
    {"action": "throw", "who": "bob", "prop": "mug", "x": 3.0,
     "spin": 180},
    {"action": "sit_on", "who": "bob", "prop": "chair"},
    {"action": "open", "who": "bob", "prop": "box"},
    {"action": "read", "who": "bob", "prop": "book"},
    {"action": "drink", "who": "bob", "prop": "mug"},
    {"action": "put_in", "who": "bob", "prop": "mug", "into": "box"},
    {"action": "fill", "who": "bob", "prop": "mug", "from": "jug"},
    {"action": "empty", "who": "bob", "prop": "mug"},
])
def test_a_macro_is_a_timed_block_of_primitives(step):
    block, problems, _ = macros.expand(step)
    assert problems == []
    assert block["action"] == "parallel" and block["_macro"] == \
        step["action"]
    assert {s["action"] for s in block["do"]} <= PRIMITIVES
    from pam import timeline
    assert timeline.is_timed_parallel(block)


def test_macros_turn_on_the_timeline_and_the_books():
    from pam import timeline
    acts = [{"action": "sit_on", "who": "bob", "prop": "chair"}]
    assert timeline.uses_timeline(acts)
    assert ps.uses_states([{"action": "drink", "who": "b", "prop": "m"}])
    assert not timeline.uses_timeline([{"action": "pick_up", "who": "b",
                                        "prop": "p"}])


def _books():
    w = world(bob="human", amy="human")
    w.declare("mug", {"type": "cup", "state": "filled",
                      "display": {"level": 50},
                      "attached": {"to": "bob", "socket": "hand_r"}})
    w.declare("box", {"type": "box"})
    w.declare("chair", {"type": "chair", "state": "free",
                        "states": {"free": {}}})
    w.note_prop("flower", "flower")
    return w


def test_what_the_books_let_a_macro_do():
    w = _books()
    st = macros.Stage(world=w)

    def probs(**step):
        return macros.expand(step, st)[1]
    assert probs(action="drink", who="bob", prop="mug") == []
    assert "not holding" in probs(action="drink", who="amy",
                                  prop="mug")[0]
    assert "cannot be sat on" in probs(action="sit_on", who="bob",
                                       prop="mug")[0]
    assert "closed; open it first" in probs(action="put_in", who="bob",
                                            prop="mug", into="box")[0]
    assert "already held by 'bob'" in probs(
        action="pick_up", who="amy", prop="mug", hand="rwrist")[0]
    assert "already closed" in probs(action="close", who="bob",
                                     prop="box")[0]
    # a prop with no description affords only what a rigid prop does
    msg = probs(action="read", who="bob", prop="flower")[0]
    assert "affords only pick_up, place, give, throw" in msg
    assert "needs 'into'" in probs(action="put_in", who="bob",
                                   prop="mug")[0]
    assert "'drink' does not use 'level'" in probs(
        action="drink", who="bob", prop="mug", level=3)[0]


def test_a_full_hand_leaves_the_reaching_to_the_other():
    w = _books()
    block, problems, _ = macros.expand(
        {"action": "open", "who": "bob", "prop": "box"},
        macros.Stage(world=w))
    reach = [s for s in block["do"] if s["action"] == "constrain"][0]
    assert reach["joint"] == "lwrist"


def test_sit_on_and_stand_up_keep_their_seat_in_the_books():
    st = macros.Stage(world=_books())
    _, problems, after = macros.expand(
        {"action": "sit_on", "who": "bob", "prop": "chair"}, st)
    assert problems == [] and after["seated"][:2] == ("bob", "chair")
    st.seated["bob"] = after["seated"]
    assert macros.is_macro({"action": "stand_up", "who": "bob"},
                           st.seated)
    _, problems, after = macros.expand(
        {"action": "stand_up", "who": "bob"}, st)
    assert problems == [] and after["seated"][1] is None


def test_the_validator_checks_macros(tmp_path):
    acts = [CAST,
            {"action": "props", "items": {
                "mug": {"type": "cup", "state": "filled",
                        "display": {"level": 50}},
                "chair": {"type": "chair"},
                "box": {"type": "box"}}},
            {"action": "sit_on", "who": "bob", "prop": "mug"},
            {"action": "drink", "who": "bob", "prop": "mug"},
            {"action": "pick_up", "who": "bob", "prop": "mug"},
            {"action": "open", "who": "rex", "prop": "box"},
            {"action": "give", "who": "bob", "prop": "mug", "to": "ghost"},
            {"action": "parallel", "do": [
                {"action": "drink", "who": "bob", "prop": "mug",
                 "frames": 3}]}]
    rep = validate_file(_write(tmp_path, acts), sidecar=False)
    codes = {f.code for f in rep.findings}
    assert {"not-afforded", "bad-macro", "old-pick-up", "not-capable",
            "missing-reference"} <= codes, codes
    # (Phase C4b2: a macro may be a step of a timed block, checked as
    # the steps it stands for: a drink does not take "frames")
    assert any(f.code == "bad-macro" and "'frames'" in f.message
               for f in rep.findings), codes


def test_a_socket_the_constraint_names(tmp_path):
    acts = [CAST, {"action": "props", "items": {
                "mug": {"type": "cup"}}},
            {"action": "constrain", "id": "c", "type": "joint_to_prop",
             "who": "bob", "joint": "rwrist", "prop": "mug",
             "point": "handle", "blend_in": "world"},
            {"action": "constrain", "id": "d", "type": "joint_to_prop",
             "who": "bob", "joint": "lwrist", "prop": "mug",
             "point": "spout", "blend_in": "sideways"}]
    rep = validate_file(_write(tmp_path, acts), sidecar=False)
    errs = [f for f in rep.errors]
    assert len(errs) == 2, [f.format() for f in rep.findings]
    assert any("'spout'" in f.message for f in errs)
    assert any("blend_in" in f.message for f in errs)


@pytest.mark.parametrize("clip", CLIPS + ["prop_gallery"])
def test_the_galleries_validate(clip):
    path = PROP_GALLERY if clip == "prop_gallery" else ACTIONS / clip
    rep = validate_file(path, sidecar=False)
    assert rep.errors == [] and rep.warnings == [], \
        [f.format() for f in rep.findings]


def test_the_old_actions_are_untouched():
    # TNTD uses the old pick_up on props with no description: no new
    # warning, no macro
    rep = validate_file(tt.REPO / "tntd_screenplay+sound_2026-07-12.json",
                        sidecar=False)
    assert not [f for f in rep.findings if f.code == "old-pick-up"]


# ── traced: the action gallery ───────────────────────────────────────────

@pytest.fixture(scope="module")
def traced(tmp_path_factory):
    """Every gallery clip traced, in parallel: {clip: (trace, log)}."""
    tmp = tmp_path_factory.mktemp("c4a")
    procs = {}
    for clip in CLIPS + ["prop_gallery.json"]:
        src = PROP_GALLERY if clip == "prop_gallery.json" \
            else ACTIONS / clip
        work = tmp / Path(clip).stem
        work.mkdir()
        shutil.copy(src, work / clip)
        env = tt._env()
        env["PAM_SCRIPT"] = str(work / clip)
        procs[clip] = (work, subprocess.Popen(
            [sys.executable, str(tt.REPO / "pam_trace.py"),
             str(work / "out.trace.json")], cwd=str(work), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
    out = {}
    for clip, (work, p) in procs.items():
        log, _ = p.communicate(timeout=900)
        assert p.returncode == 0, log[-3000:]
        out[Path(clip).stem] = (
            json.loads((work / "out.trace.json").read_text()), log)
    return out


def _blocks(T, prefix):
    return [b for b in T.get("blocks") or [] if b["id"].startswith(prefix)]


@pytest.mark.parametrize("clip", [Path(c).stem for c in CLIPS])
def test_each_clip_traces_only_primitives_and_every_hand_arrives(traced,
                                                                 clip):
    T, log = traced[clip]
    assert "Traceback" not in log
    macro_blocks = [b for b in T["blocks"] if b["id"].split("_")[0] in (
        "pick", "place", "give", "throw", "sit", "stand", "open", "close",
        "read", "drink", "put", "take", "fill", "empty",
        # (Phase C4b, tests/test_c4b.py)
        "mount", "ride", "dismount", "press", "produce",
        # (Phase C4b2, tests/test_c4b2.py)
        "climb")]
    assert macro_blocks
    for b in macro_blocks:
        assert {i["action"] for i in b["items"]} <= PRIMITIVES, b["id"]
    # both actors take part, and no hand stops short of its place
    who = {i["who"] for b in macro_blocks for i in b["items"]
           if i["action"] in ("morph", "walk_to", "constrain")}
    assert {"small", "large"} <= who
    for c in T["constraints"]:
        # (a rider's lock, Phase C4b, may still be on when the clip
        # ends: it has no shortfall yet)
        assert c.get("max_shortfall", 0.0) < 0.03, (
            clip, c["id"], c.get("max_shortfall"))


def _attach_at_end(T, name):
    return tt.prop_object(T, name)["attachments"][-1][1]


def test_pick_up_and_place(traced):
    T, _ = traced["action_pick_up_place"]
    cup = _attach_at_end(T, "cup_s")
    assert cup["kind"] == "world" and cup["x"] == pytest.approx(-3.1)
    book = _attach_at_end(T, "book_l")
    assert book["to"] == "table_l" and book["mode"] == "on"
    # the cup was held by its handle in small's right hand
    held = [a for _, a in tt.prop_object(T, "cup_s")["attachments"]
            if a.get("kind") == "character"]
    assert held[0]["socket"] == "hand_r" and held[0]["grip"] == "handle"


def test_give_passes_from_hand_to_hand(traced):
    T, _ = traced["action_give"]
    owners = [a.get("to") for _, a in tt.prop_object(T, "rock")[
        "attachments"] if a.get("kind") == "character"]
    assert owners == ["small", "large", "small"]


def test_a_thrown_prop_arcs_spins_and_lands(traced):
    T, _ = traced["action_throw"]
    rec = tt.prop_object(T, "rock")
    att = rec["attachments"][-1][1]
    assert att["kind"] == "world" and att["x"] == pytest.approx(-1.0)
    b = _blocks(T, "throw_small")[0]
    item = [i for i in b["items"] if i["action"] == "prop_transition"][0]
    f0, f1 = item["f0"], item["f1"]
    ys = [tt.prop_box(T, rec, f)[1] for f in range(f0, f1 + 1)]
    # halfway through its flight it is well above the straight line
    # from where it left the hand to where it lands (by about its arc)
    k = len(ys) // 2
    line = ys[0] + (ys[-1] - ys[0]) * k / (len(ys) - 1)
    step = [s for b2 in T["blocks"] if b2["id"] == "throw_small_rock"
            for s in b2["items"] if s["action"] == "prop_transition"]
    assert step
    assert ys[k] - line > 0.25
    assert rec["angles"][-1]["to"] - rec["angles"][0]["from"] == \
        pytest.approx(360.0, abs=0.5)
    assert _attach_at_end(T, "book")["to"] == "table"


def test_sitting_puts_the_hips_on_the_seat(traced):
    import trace_replay as tr
    T, _ = traced["action_sit_on"]
    r = tr.Replay(T)
    for who, chair in (("small", "chair_s"), ("large", "chair_l")):
        b = _blocks(T, f"sit_on_{who}")[0]
        J = r.joints(who, b["f1"])
        hips = ((J["lhip"][0] + J["rhip"][0]) / 2,
                (J["lhip"][1] + J["rhip"][1]) / 2)
        box = tt.prop_box(T, tt.prop_object(T, chair), b["f1"])
        seat = plib.box_xy(box, "chair", "seat")
        assert abs(hips[0] - seat[0]) < 0.06 and 0 < hips[1] - seat[1] < \
            0.08, (who, hips, seat)
        # the feet on the floor
        assert min(J["lankle"][1], J["rankle"][1]) == pytest.approx(
            -2.6, abs=0.02), who
        b = _blocks(T, f"stand_up_{who}")[0]
        J = r.joints(who, b["f1"])
        assert min(J["lankle"][1], J["rankle"][1]) == pytest.approx(
            -2.6, abs=0.02)


def _display(T, name):
    return {p["name"]: p.get("display") for p in T["prop_states"]}[name]


def test_opening_and_closing_swing_the_lid_and_the_door(traced):
    T, _ = traced["action_open_close"]
    for name in ("box", "door"):
        swings = [row["swing"] for _, row in _display(T, name)]
        assert swings[0] == 0 and 100 in swings and swings[-1] == 0
        assert any(0 < s < 100 for s in swings)         # part way
        states = [s for _, s in {p["name"]: p["states"] for p in
                                 T["prop_states"]}[name]]
        assert states == ["closed", "open", "closed"]


def test_reading_opens_what_is_read(traced):
    T, _ = traced["action_read"]
    states = {p["name"]: [s for _, s in p["states"]]
              for p in T["prop_states"]}
    assert states["book"] == ["closed", "open"]
    assert states["scroll"][:2] == ["rolled", "unrolled"]


def test_drinking_lowers_the_level_and_tips_the_cup(traced):
    T, _ = traced["action_drink"]
    small = [row["level"] for _, row in _display(T, "cup_s")]
    large = [row["level"] for _, row in _display(T, "cup_l")]
    assert small[0] == 90 and small[-1] == 50
    assert large[-1] == 0
    states = {p["name"]: [s for _, s in p["states"]]
              for p in T["prop_states"]}
    assert states["cup_l"][-1] == "empty"
    turns = [a["to"] for a in tt.prop_object(T, "cup_s")["angles"]]
    assert max(turns) == pytest.approx(macros.DRINK_TILT)
    assert turns[-1] == pytest.approx(0.0)


def test_put_in_and_take_out(traced):
    T, _ = traced["action_put_in_take_out"]
    rock = [a for _, a in tt.prop_object(T, "rock")["attachments"]]
    into = [a for a in rock if a.get("mode") == "in"]
    assert into and into[0]["to"] == "bowl" and not into[0].get("hidden")
    assert rock[-1]["kind"] == "character"
    book = [a for _, a in tt.prop_object(T, "book")["attachments"]]
    hid = [a for a in book if a.get("mode") == "in"]
    assert hid and hid[0]["to"] == "box" and hid[0]["hidden"] is True
    assert book[-1]["kind"] == "character"


def test_fill_and_empty_move_the_drink(traced):
    T, _ = traced["action_fill_empty"]
    cup = [row["level"] for _, row in _display(T, "cup")]
    jug = [row["level"] for _, row in _display(T, "jug")]
    assert cup[0] == 0 and 100 in cup and cup[-1] == 0
    # a cup holds a third of a jug
    assert jug[-1] == 90 - math.ceil(100 / 3)
    assert _attach_at_end(T, "jug")["socket"] == "surface_right"


def test_the_prop_gallery_shows_every_state(traced):
    T, _ = traced["prop_gallery"]
    states = {p["name"]: [s for _, s in p["states"]]
              for p in T["prop_states"]}
    for name in ("box", "book", "door"):
        assert states[name] == ["closed", "open", "closed"], name
    assert states["cup"] == ["empty", "filled", "empty"]
    assert states["scroll"] == ["rolled", "unrolled", "rolled"]
    models = {p["name"]: (p.get("model") or {}).get("kind")
              for p in T["prop_objects"]}
    assert models["cup"] == "cup" and models["box"] == "box" \
        and models["book"] == "book"


# ── Blender ──────────────────────────────────────────────────────────────

def _blend(trace, out, tmp_path, *extra):
    import test_blender_build as tb
    cmd = tb._run(tt.REPO / "trace2blender.py", trace, out, *extra)
    if cmd is None:
        pytest.skip("Blender is not available")
    proc = subprocess.run(cmd, cwd=tmp_path, env=tt._env(),
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr[-4000:]
    return proc.stdout


def test_the_new_props_are_built_in_blender(traced, tmp_path):
    """The cup, the jug, the box, the book and a door that opens get
    models of their own, keyed from the trace's display rows; described
    props get empties on their sockets."""
    import test_blender_build as tb
    T, _ = traced["prop_gallery"]
    trace = tmp_path / "props.trace.json"
    trace.write_text(json.dumps(T))
    out = tmp_path / "props.blend"
    _blend(trace, out, tmp_path)
    got = tb._probe("blender_c4a_probe.py", tmp_path, out)
    assert {"cup", "jug", "box", "book"} <= set(got["kinds"])
    # the drink rises and falls; the lid, the book's page and the door
    # turn; sockets are where the description puts them
    assert got["drink"]["cup"][0] < 1e-3 < max(got["drink"]["cup"])
    assert max(got["turn"]["box"]) == pytest.approx(math.pi / 2, abs=1e-3)
    assert max(got["turn"]["door"]) == pytest.approx(
        math.acos(0.28), abs=1e-3)
    assert min(got["turn"]["book"]) == pytest.approx(0.0, abs=1e-3)
    assert "socket.chair.seat" in got["sockets"]
    assert "socket.desk.surface_right" not in got["sockets"]  # (a table)
    assert "socket.table.surface_right" in got["sockets"]


PARITY_CLIPS = ("action_drink", "action_open_close", "action_throw")


@pytest.mark.parametrize("clip", PARITY_CLIPS)
def test_blender_parity_of_the_props(traced, tmp_path, clip):
    """Each prop object, built with --parity: shown when Manim shows it,
    where it is (0.005 units); each figure's joints (0.002)."""
    import test_blender_build as tb
    import trace_replay as tr
    sys.path.insert(0, str(tt.REPO))
    import trace2blender as t2b
    T, _ = traced[clip]
    trace = tmp_path / f"{clip}.trace.json"
    trace.write_text(json.dumps(T))
    blend = tmp_path / f"{clip}.blend"
    _blend(trace, blend, tmp_path, "--parity")
    probe = tmp_path / "probe.json"
    proc = subprocess.run(tb._run(tt.REPO / "tests" /
                                  "blender_parity_probe.py", blend, trace,
                                  probe),
                          cwd=tmp_path, env=tt._env(), capture_output=True,
                          text=True)
    assert proc.returncode == 0, proc.stderr[-4000:]
    P = json.loads(probe.read_text())
    r = tr.Replay(T)
    TOL = t2b.PARITY_TOLERANCES
    recs = {p["id"]: p for p in r.prop_objects()}
    for row in P["frames"]:
        f = row["f"]
        for name, d in row["figures"].items():
            q = r.joints(name, f)
            if not d["vis"] or q is None:
                continue
            for j, xy in d["joints"].items():
                assert math.dist(xy, q[j]) <= TOL["joint"], \
                    (clip, f, name, j)
        for pid, d in row["props"].items():
            rec = recs[int(pid)]
            q = r.prop(rec, f)
            assert (d["vis"] and d["op"] > 0.01) == q["visible"], \
                (clip, f, rec["name"])
            if not q["visible"]:
                continue
            assert math.dist(d["loc"], q["box"][:2]) <= TOL["prop"], \
                (clip, f, rec["name"], d["loc"], q["box"][:2])
            if "turn" in d and rec.get("angles"):
                rows = rec["angles"]
                want = float(r._moves(rows[0]["from"], rows, f,
                                      lambda a, b, u: a + (b - a) * u))
                assert abs(d["turn"] - want) <= TOL["prop_turn"], \
                    (clip, f, rec["name"], d["turn"], want)
