"""
Phase C4b: riding (a root lock kept on a socket of another figure;
mount, ride_to, dismount), pressing a control and props that produce
props (press, produce; the taxi meter and its receipt), layered props
(pam/props_layers.py: the meter, the receipt, the punch card, a row of
props that accumulates), the Balak and Balaam props, and their Blender
build.

The tests near the top need no renderer; the traced ones run
pam_trace.py on the C4b gallery clips, and the last ones build in
Blender.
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
from pam import props_layers as layers
from pam import props_library as plib
from pam.validate import validate_file

sys.path.insert(0, str(tt.REPO))
import trace2blender as t2b                        # noqa: E402

GALLERY = tt.REPO / "galleries"
CLIPS = {"action_ride": GALLERY / "actions" / "action_ride.json",
         "action_press_produce": GALLERY / "actions"
         / "action_press_produce.json",
         "balak_gallery": GALLERY / "props" / "balak_gallery.json"}


def world(**rig_of):
    w = ps.World()
    w.characters = set(rig_of)
    w.rigs = dict(rig_of)
    return w


def _write(tmp_path, actions, name="scene.json"):
    p = tmp_path / name
    p.write_text(json.dumps(actions))
    return p


def _codes(rep):
    return [f.code for f in rep.errors]


HUMAN = {"figure_type": "human", "pose": "standing_side",
         "scale": {"sx": 0.3, "sy": 0.3, "anchor": "lankle"},
         "offset": [-4.0, 0.2, 0]}
CAST = {"action": "cast", "characters": {
    "bob": HUMAN, "jenny": {"figure_type": "dog", "offset": [0.0, -1.75, 0]},
    "ann": {**HUMAN, "offset": [4.0, 0.2, 0]}}}


# ── descriptions, rules, layered props ───────────────────────────────────

def test_the_new_descriptions_are_sound():
    for name in ("taxi_meter", "receipt", "punch_card", "whip", "ribs",
                 "tumbleweed", "steps", "sign"):
        d = plib.describe(name)
        assert d is not None and plib.check(d) == [], name
    assert plib.first_role("taxi_meter", "control") == "flag"
    assert plib.first_role("taxi_meter", "outlet") == "outlet"
    assert plib.affords("taxi_meter", "press")
    assert plib.affords("taxi_meter", "produce")
    assert not plib.affords("receipt", "produce")
    assert plib.container("taxi_meter")["hides_contents"] is True
    # the flag is somewhere else once the meter is stopped
    assert plib.fraction("taxi_meter", "flag", "running") != \
        plib.fraction("taxi_meter", "flag", "stopped")


@pytest.mark.parametrize("rule", [
    {"field": "tick", "mod": 8, "min": 3, "max": 4},
    {"field": "fare", "div": 10, "mod": 10, "min": 7, "max": 8},
    {"field": "flip", "mod": 100, "min": 34, "max": 50},
    {"field": "shown", "min": 5},
    {"field": "flag", "min": 67, "max": 101},
])
def test_blender_shows_a_layer_when_manim_does(rule):
    for v in list(range(0, 260, 3)) + [None, True, "x"]:
        d = {rule["field"]: v} if v is not None else {}
        assert layers.rule_on(rule, d) == t2b.layer_rule_on(rule, d), v


def _shown(group):
    return [n for n, mobs, _ in group.pam_layers
            if any(m.get_stroke_opacity() > 0 or m.get_fill_opacity() > 0
                   for mob in mobs for m in mob.family_members_with_points())]


def test_the_meter_shows_its_tick_its_fare_its_coin_and_its_flag():
    from pam.props import build_prop
    m = build_prop("m", type="taxi_meter", x=0.0, y=0.0)
    box0 = (m.width, m.height, tuple(m.get_center()))
    m.pam_draw_display(None, {"tick": 11, "fare": 407, "flip": 260,
                              "flag": 100})
    on = _shown(m)
    assert "needle3" in on and "needle2" not in on
    assert {"fare0_4", "fare1_0", "fare2_7"} <= set(on)
    assert len([n for n in on if n.startswith("fare")]) == 3
    assert "coin3" in on and len([n for n in on if n.startswith("coin")]) == 1
    assert "flag2" in on and "flag0" not in on
    # nothing moved: the box is the same
    assert (m.width, m.height, tuple(m.get_center())) == box0
    assert m.pam_model["kind"] == "layers" and m.pam_model["type"] == \
        "taxi_meter"


def test_a_receipt_comes_out_in_lengths_and_a_card_is_punched():
    from pam.props import build_prop
    r = build_prop("r", type="receipt", x=0.0, y=0.0)
    w0 = r.width
    r.pam_draw_display(None, {"length": 35})
    assert _shown(r) == ["length0", "length1", "length2", "length3"]
    r.pam_draw_display(None, {"length": 0})
    assert _shown(r) == [] and r.width == w0
    c = build_prop("c", type="punch_card", x=0.0, y=0.0)
    c.pam_draw_display(None, {"punched": 3})
    assert _shown(c) == ["hole0", "hole1", "hole2"]


def test_a_row_of_props_shows_its_first_few():
    from pam.props import build_prop
    a = build_prop("a", type="prop_array", of="altar", count=7,
                   spacing=[0.5, 0.0], item={"width": 0.3, "height": 0.1},
                   **{"with": "smoke"})
    assert len(a.pam_layers) == 7
    # the row of altars is centered on x (the smoke drifts right)
    xs = [float(i.get_center()[0]) for i in a.pam_items]
    assert sum(xs) / len(xs) == pytest.approx(0.0, abs=0.005)
    assert xs[1] - xs[0] == pytest.approx(0.5)
    a.pam_draw_display(None, {"shown": 3})
    assert _shown(a) == ["item0", "item1", "item2"]
    a.pam_draw_display(None, {"shown": 0})
    assert _shown(a) == []


def test_a_turned_receipt_keeps_its_end_where_it_is():
    from pam.props import build_prop
    import numpy as np
    r = build_prop("r", type="receipt", x=0.0, y=0.0)
    end = r.pam_point("end")
    assert end == pytest.approx((-0.6, 0.0), abs=1e-6)
    r.rotate(math.pi / 2, about_point=np.array([0.0, 0.0, 0.0]))
    # turned a quarter turn counterclockwise: the end is below
    assert r.pam_point("end") == pytest.approx((0.0, -0.6), abs=1e-6)


def test_steps_have_their_places():
    from pam.props import build_prop
    s = build_prop("s", type="steps", x=0.0, y=-2.6, count=4, rise=0.2,
                   run=0.3)
    assert s.pam_point("foot") == pytest.approx((-0.6, -2.6))
    assert s.pam_point("step1") == pytest.approx((-0.45, -2.4))
    assert s.pam_point("top") == pytest.approx((0.45, -1.8))
    assert s.pam_point("step9") is None


def test_the_meters_flag_follows_its_state():
    w = world()
    rec, problems = w.declare("meter", {"type": "taxi_meter", "x": 0.0,
                                        "y": 0.0})
    assert problems == [] and rec["machine"] == "meter"
    assert rec["state"] == "running" and rec["display"]["flag"] == 0
    assert rec["attached"]["by"] == "bottom"
    ch = w.transition({"action": "prop_transition", "prop": "meter",
                       "to": "stopped", "frames": 6})
    assert ch.ok and ch.display_from["flag"] == 0 \
        and ch.display["flag"] == 100
    # with a display of its own in the same step, both change
    w.declare("m2", {"type": "taxi_meter", "x": 1.0, "y": 0.0})
    ch = w.transition({"action": "prop_transition", "prop": "m2",
                       "to": "stopped", "display": {"fare": 9},
                       "frames": 6})
    assert ch.display["fare"] == 9 and ch.display["flag"] == 100
    rec, _ = w.declare("m3", {"type": "taxi_meter", "x": 1.0, "y": 0.0,
                              "state": "stopped"})
    assert rec["display"]["flag"] == 100


def test_the_openable_props_still_swing_with_their_state():
    w = world()
    w.declare("box", {"type": "box"})
    ch = w.transition({"action": "prop_transition", "prop": "box",
                       "to": "open", "frames": 10})
    assert ch.display_from["swing"] == 0 and ch.display["swing"] == 100


# ── the macros, expanded without a stage ─────────────────────────────────

@pytest.mark.parametrize("step", [
    {"action": "mount", "who": "bob", "on": "jenny"},
    {"action": "press", "who": "bob", "prop": "meter"},
    {"action": "produce", "prop": "receipt", "from": "meter",
     "to": "ann"},
    {"action": "produce", "prop": "receipt", "from": "meter", "x": 1.0},
])
def test_the_new_macros_are_timed_blocks_of_primitives(step):
    block, problems, _ = macros.expand(step)
    assert problems == []
    from pam import timeline
    assert timeline.is_timed_parallel(block)
    assert {s["action"] for s in block["do"]} <= {
        "walk_to", "morph", "constrain", "release", "prop_transition",
        "trot_to"}


def test_mount_locks_the_rider_to_the_saddle_and_dismount_lets_go():
    block, _, after = macros.expand({"action": "mount", "who": "bob",
                                     "on": "jenny"})
    lock = [s for s in block["do"] if s["action"] == "constrain"][0]
    assert lock["type"] == "root_lock" and lock["target"] == "jenny" \
        and lock["socket"] == "saddle" and lock["joint"] == "lhip"
    assert lock["id"] == macros.ride_lock_id("bob") and lock["arc"] > 0
    assert not [s for s in block["do"] if s["action"] == "release"]
    seat = after["seated"]
    assert seat[:2] == ("bob", "jenny") and seat[4] == "ride"
    st = macros.Stage(seated={"bob": seat})
    block, problems, after = macros.expand(
        {"action": "ride_to", "who": "bob", "x": 2.0}, st)
    assert problems == [] and block["do"][0] == {
        "action": "trot_to", "who": "jenny", "x": 2.0}
    block, problems, after = macros.expand(
        {"action": "dismount", "who": "bob", "x": 1.0}, st)
    assert problems == []
    acts = [(s["action"], s.get("id")) for s in block["do"]]
    assert ("release", "ride_bob") in acts
    down = [s for s in block["do"] if s.get("id") == "ride_bob_down"][0]
    assert down["type"] == "root_lock" and down["point"][0] == 1.0
    assert after["seated"] == ("bob", None, 0.0, seat[3])


def test_press_goes_to_the_next_state():
    w = world(bob="human")
    w.declare("meter", {"type": "taxi_meter", "x": 0.0, "y": 0.0})
    block, problems, _ = macros.expand(
        {"action": "press", "who": "bob", "prop": "meter"},
        macros.Stage(world=w))
    assert problems == []
    move = [s for s in block["do"] if s["action"] == "prop_transition"][0]
    assert move["to"] == "stopped"
    hand = [s for s in block["do"] if s["action"] == "constrain"][0]
    assert hand["point"] == "flag"
    # a prop with one state cannot be pressed to another
    w.declare("card", {"type": "punch_card", "x": 1.0, "y": 0.0})
    _, problems, _ = macros.expand(
        {"action": "press", "who": "bob", "prop": "card"},
        macros.Stage(world=w))
    assert any("not" in p or "only one" in p for p in problems)


def test_produce_prints_from_the_slot_and_flies():
    w = world(ann="human")
    w.declare("meter", {"type": "taxi_meter", "x": 0.0, "y": 0.0})
    w.declare("receipt", {"type": "receipt",
                          "attached": {"to": "meter", "mode": "in",
                                       "hidden": True}})
    block, problems, _ = macros.expand(
        {"action": "produce", "prop": "receipt", "from": "meter",
         "to": "ann", "spin": 360}, macros.Stage(world=w))
    assert problems == []
    out, grow, fly = block["do"]
    assert out["attached"]["socket"] == "outlet" \
        and out["attached"]["grip"] == "end" \
        and out["display"] == {"length": 0}
    assert grow["display"] == {"length": 100} and grow["frames"] == 10
    assert fly["attached"]["to"] == "ann" and fly["attached"]["socket"] \
        == "head" and fly["spin"] == 360 and fly["arc"] > 0
    # it must be in the meter to begin with
    w.declare("r2", {"type": "receipt", "x": 3.0, "y": 0.0})
    _, problems, _ = macros.expand(
        {"action": "produce", "prop": "r2", "from": "meter"},
        macros.Stage(world=w))
    assert any("is not in 'meter'" in p for p in problems)


# ── the validator ────────────────────────────────────────────────────────

def test_the_validator_follows_a_rider(tmp_path):
    acts = [CAST, {"action": "fade_in", "who": "bob"},
            {"action": "mount", "who": "bob", "on": "jenny"},
            {"action": "walk_to", "who": "bob", "x": 1.0},
            {"action": "stand_up", "who": "bob"},
            {"action": "ride_to", "who": "bob", "x": 2.0},
            {"action": "dismount", "who": "bob"},
            {"action": "dismount", "who": "bob"},
            {"action": "mount", "who": "bob", "on": "ann"},
            {"action": "mount", "who": "bob", "on": "nobody"}]
    rep = validate_file(_write(tmp_path, acts), sidecar=False)
    msgs = [(f.index, f.code, f.message) for f in rep.errors]
    codes = [c for _, c, _ in msgs]
    assert codes.count("riding") == 1
    assert any("use 'dismount'" in m for _, _, m in msgs)
    assert any(i == 7 and "not riding" in m for i, _, m in msgs)
    assert any("carry_rider" in m for _, _, m in msgs)       # ann
    assert "missing-character" in codes                      # nobody
    # the rest is fine: ride_to and the first dismount
    assert not any(i in (5, 6) for i, _, _ in msgs)


def test_the_validator_checks_a_root_lock_on_a_socket(tmp_path):
    acts = [CAST, {"action": "fade_in", "who": "bob"},
            {"action": "constrain", "id": "a", "type": "root_lock",
             "who": "bob", "target": "jenny", "socket": "hump"},
            {"action": "constrain", "id": "b", "type": "root_lock",
             "who": "bob", "target": "jenny"},
            {"action": "constrain", "id": "c", "type": "root_lock",
             "who": "bob", "point": [1, "a"]},
            {"action": "constrain", "id": "d", "type": "root_lock",
             "who": "bob", "target": "jenny", "socket": "saddle",
             "point": [0, 0]},
            {"action": "constrain", "id": "e", "type": "root_lock",
             "who": "bob", "target": "jenny", "socket": "saddle",
             "offset": [0, 0.1], "blend": 6, "arc": 0.3}]
    rep = validate_file(_write(tmp_path, acts), sidecar=False)
    by = {}
    for f in rep.errors:
        by.setdefault(f.index, []).append(f.code)
    assert by.get(2) == ["unknown-socket"]
    assert by.get(3) == ["bad-constraint"]
    assert by.get(4) == ["bad-constraint"]
    assert by.get(5) == ["bad-constraint"]
    assert 6 not in by


def test_the_galleries_validate():
    for path in CLIPS.values():
        rep = validate_file(path, sidecar=False)
        assert rep.errors == [] and rep.warnings == [], \
            [f.format() for f in rep.findings]


# ── traced ───────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def traced(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("c4b")
    procs = {}
    for name, src in CLIPS.items():
        work = tmp / name
        work.mkdir()
        shutil.copy(src, work / src.name)
        env = tt._env()
        env["PAM_SCRIPT"] = str(work / src.name)
        procs[name] = (work, subprocess.Popen(
            [sys.executable, str(tt.REPO / "pam_trace.py"),
             str(work / "out.trace.json")], cwd=str(work), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
    out = {}
    for name, (work, p) in procs.items():
        log, _ = p.communicate(timeout=900)
        assert p.returncode == 0, log[-3000:]
        out[name] = (json.loads((work / "out.trace.json").read_text()),
                     log)
    return out


def test_riders_go_where_their_mounts_go(traced):
    import trace_replay as tr
    T, log = traced["action_ride"]
    assert "Traceback" not in log
    r = tr.Replay(T)
    locks = {c["id"]: c for c in T["constraints"]}
    assert {"ride_small", "ride_large", "ride_small_down",
            "ride_large_down"} <= set(locks)
    for who, mount in (("small", "jenny"), ("large", "jack")):
        c = locks[f"ride_{who}"]
        assert c["target"] == mount and c["socket"] == "saddle"
        # while it rides (after the vault), the rider's hips stay on the
        # saddle, the mount trotting under it
        for f in range(c["f0"] + c["blend"] + 1, c["f1"], 5):
            hip = r.joints(who, f)["lhip"]
            sp = r.joints(mount, f)["spine_mid"]
            assert abs(hip[0] - sp[0]) < 0.02, (who, f)
            assert 0.0 < hip[1] - sp[1] < 0.2, (who, f)
        # down again, standing on the floor it started on
        end = r.joints(who, int(round(T["duration"] * 15)) - 1)
        assert min(p[1] for p in end.values()) == pytest.approx(-2.4,
                                                                abs=0.01)
    # large got down where it said
    hip = r.joints("large", int(round(T["duration"] * 15)) - 1)["lhip"]
    assert hip[0] == pytest.approx(2.5, abs=0.01)


def test_press_and_produce_reach_and_fly(traced):
    T, log = traced["action_press_produce"]
    assert "Traceback" not in log
    for c in T["constraints"]:
        if c["type"] == "joint_to_prop":
            assert c["point"] == "flag" and c["max_shortfall"] < 0.03, c
    states = {p["name"]: [s for _, s in p["states"]]
              for p in T["prop_states"]}
    assert states["meter"] == ["running", "stopped"]
    assert states["meter2"] == ["running", "stopped"]
    rcpt = tt.prop_object(T, "receipt2")
    atts = [a for _, a in rcpt["attachments"]]
    assert atts[0]["mode"] == "in" and atts[0]["hidden"] is True
    assert any(a.get("to") == "meter2" and a.get("socket") == "outlet"
               for a in atts)
    assert atts[-1]["to"] == "small" and atts[-1]["socket"] == "head"
    lengths = [row["length"] for f, row in next(
        p for p in T["prop_states"] if p["name"] == "receipt2")["display"]]
    assert lengths[0] == 100 or lengths[0] == 0
    assert 0 in lengths and lengths[-1] == 100
    assert any(0 < v < 100 for v in lengths)


def test_the_balak_gallery_accumulates_and_thins(traced):
    T, log = traced["balak_gallery"]
    assert "Traceback" not in log
    disp = {p["name"]: [row for _, row in p["display"]]
            for p in T["prop_states"]}
    shown = [row["shown"] for row in disp["altars"]]
    assert shown[0] == 0 and 7 in shown and 14 in shown \
        and shown[-1] == 21
    assert disp["bulls"][-1]["shown"] == 0
    assert disp["card"][-1]["punched"] == 3
    m = disp["meter"][-1]
    assert m["fare"] == 7 and m["flag"] == 100 and m["flip"] == 200
    models = {p["name"]: (p.get("model") or {}) for p in T["prop_objects"]}
    assert models["altars"]["kind"] == "layers"
    assert len(models["altars"]["layers"]) == 21
    assert models["meter"]["type"] == "taxi_meter"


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


@pytest.mark.parametrize("clip", sorted(CLIPS))
def test_blender_parity_of_the_c4b_clips(traced, tmp_path, clip):
    """Built with --parity: each figure's joints (0.002) and each prop
    (shown when Manim shows it, where it is: 0.005), riders on their
    mounts and the layered props included."""
    import test_blender_build as tb
    import trace_replay as tr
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
            if q["visible"]:
                assert math.dist(d["loc"], q["box"][:2]) <= TOL["prop"], \
                    (clip, f, rec["name"])


def test_the_layers_are_built_and_keyed(traced, tmp_path):
    """Every layer of a layered prop is an object of its own in the
    .blend, shown on the frames its rule passes."""
    T, _ = traced["balak_gallery"]
    trace = tmp_path / "balak.trace.json"
    trace.write_text(json.dumps(T))
    out = tmp_path / "balak.blend"
    log = _blend(trace, out, tmp_path)
    assert "layered" in log or out.exists()
    probe = tmp_path / "layers_probe.py"
    probe.write_text(
        "import bpy, json, sys\n"
        "bpy.ops.wm.open_mainfile(filepath=sys.argv[-1])\n"
        "sc = bpy.context.scene\n"
        "names = [o.name for o in bpy.data.objects]\n"
        "def item(n):\n"
        "    p = n.split('.')\n"
        "    return p[3] if len(p) > 4 and p[0] == 'prop' and\\\n"
        "        p[1] == 'altars' and p[3].startswith('item') else None\n"
        "alt = sorted({item(n) for n in names} - {None})\n"
        "on = {}\n"
        "for f in (sc.frame_start + 2, sc.frame_end - 1):\n"
        "    sc.frame_set(f)\n"
        "    on[f] = len({item(o.name) for o in bpy.data.objects\n"
        "                 if item(o.name) and not o.hide_render})\n"
        "print('PROBE ' + json.dumps({'items': alt, 'on': list(on.values())}))\n")
    import test_blender_build as tb
    cmd = tb._run(probe, out)
    proc = subprocess.run(cmd, cwd=tmp_path, env=tt._env(),
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr[-3000:]
    line = [l for l in proc.stdout.splitlines() if l.startswith("PROBE ")]
    got = json.loads(line[-1][6:])
    assert len(got["items"]) == 21
    assert got["on"] == [0, 21]
