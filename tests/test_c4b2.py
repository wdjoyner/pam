"""
Phase C4b2: the climb macro (steps, or a slope by its angle; a floating
figure glides), the wall with a scroll pinned to it and reading what is
posted (no hands needed: the placeholder donkey reads her scroll), the
donkey's acting poses, macros as steps of a timed block, fade_in's "y",
and the film: projects/balak-balaam, compiled from the screenplay with
its cues (the completion test), built in Blender.

The tests near the top need no renderer; the traced ones run
pam_trace.py on the two C4b2 gallery clips and on the film's scenes,
and the last ones build in Blender.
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

sys.path.insert(0, str(tt.REPO))
import trace2blender as t2b                        # noqa: E402

GALLERY = tt.REPO / "galleries"
CLIPS = {"action_climb": GALLERY / "actions" / "action_climb.json",
         "action_read_posted": GALLERY / "actions"
         / "action_read_posted.json"}
PROJECT = tt.REPO / "projects" / "balak-balaam"
SCENES = [f"scene{i}" for i in range(1, 7)]
# (Draft 6, Dec 11 2026) the continuity ledger carries the terrace days
LEDGER = ["scene2", "scene3", "scene4", "scene5"]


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
         "scale": {"sx": 0.38, "sy": 0.38, "anchor": "lankle"},
         "offset": [-4.0, 0, 0]}
STEPS = {"type": "steps", "x": 0.0, "y": -2.6, "count": 6, "rise": 0.2,
         "run": 0.28}


# ── descriptions and poses ───────────────────────────────────────────────

def test_the_wall_and_the_steps_are_described():
    d = plib.describe("wall")
    assert d is not None and plib.check(d) == []
    assert plib.first_role("wall", "post") == "pin"
    assert plib.first_role("wall", "surface") == "top"
    assert plib.affords("steps", "climb")
    assert not plib.affords("wall", "climb")


def test_the_wall_measures_its_places():
    from pam.props import build_prop
    w = build_prop("w", type="wall", x=1.0, y=-2.6, width=3.0, height=1.2,
                   pin=[0.5, 0.9])
    assert w.pam_point("top") == pytest.approx((1.0, -1.4), abs=0.03)
    assert w.pam_point("pin") == pytest.approx((1.5, -1.7), abs=0.03)
    assert w.pam_point("left")[0] == pytest.approx(-0.5, abs=0.03)
    w2 = build_prop("w2", type="wall", x=0.0, y=-2.6, width=3.0,
                    height=1.5)
    # the default pin: a third of the way in, two thirds of the way up
    assert w2.pam_point("pin") == pytest.approx((-0.5, -1.6), abs=0.03)


def test_the_new_poses_exist_both_ways():
    from pam.poses import POSES
    for n in ("climb_l", "climb_r", "bow", "hop_one", "shoo", "cock_arm",
              "throw_follow"):
        assert n in POSES and f"{n}_left" in POSES
        assert POSES[f"{n}_left"]["head"][0] == pytest.approx(
            -POSES[n]["head"][0])
    for n in ("dog_read", "dog_look_down", "dog_lean_in", "dog_hoof_up"):
        assert n in POSES and f"{n}_left" in POSES
        assert POSES[f"{n}_left"]["fl_paw"][0] == pytest.approx(
            -POSES[n]["fl_paw"][0])
    # the hoof is up
    assert POSES["dog_hoof_up"]["fl_paw"][1] > POSES["dog_standing"][
        "fl_paw"][1] + 0.2


# ── climb, without a renderer ────────────────────────────────────────────

def test_climb_is_a_timed_block_of_primitives():
    w = world(bob="human")
    blk, probs, after = macros.expand(
        {"action": "climb", "who": "bob", "prop": "steps"},
        macros.Stage(world=w))
    assert probs == [] and after == {}
    assert {s["action"] for s in blk["do"]} <= {
        "morph", "constrain", "release"}


@pytest.mark.parametrize("step, msg", [
    ({"prop": "steps", "angle": 20, "x": 1.0}, "not both"),
    ({"angle": 20}, "no 'x'"),
    ({"x": 2.0}, "no 'angle'"),
    ({"angle": 80, "x": 2.0}, "-60 to 60"),
    ({"prop": "steps", "to": "roof"}, "foot, top or step"),
    ({"prop": "steps", "gait": "hop"}, "walk or run"),
    ({"to": "top"}, "needs 'prop'"),
])
def test_climb_says_what_is_wrong(step, msg):
    blk, probs, _ = macros.expand({"action": "climb", "who": "bob",
                                   **step}, macros.Stage())
    assert any(msg in p for p in probs), probs


def test_a_dog_climbs_only_by_gliding():
    w = world(rex="dog")
    _, probs, _ = macros.expand({"action": "climb", "who": "rex",
                                 "angle": 10, "x": 2.0},
                                macros.Stage(world=w))
    assert any("glide" in p for p in probs)
    _, probs, _ = macros.expand({"action": "climb", "who": "rex",
                                 "angle": 10, "x": 2.0, "glide": True},
                                macros.Stage(world=w))
    assert probs == []


def test_the_validator_follows_climbs_and_needs_hands_only_to_hold(
        tmp_path):
    actions = [
        {"action": "cast", "characters": {
            "bob": HUMAN,
            "jenny": {"figure_type": "dog", "facing": "left",
                      "offset": [-2.9, -1.95, 0]}}},
        {"action": "props", "items": {
            "steps": STEPS,
            "wall": {"type": "wall", "x": -5.4, "y": -2.6, "width": 3.6,
                     "height": 1.2},
            "notice": {"type": "scroll", "state": "unrolled",
                       "text": ["NEWS"],
                       "attached": {"to": "wall", "socket": "pin",
                                    "mode": "on"}},
            "book": {"type": "book", "x": 3.0, "y": -2.6}}},
        {"action": "fade_in", "who": "bob"},
        {"action": "fade_in", "who": "jenny"},
        {"action": "climb", "who": "bob", "prop": "steps"},
        {"action": "read", "who": "jenny", "prop": "notice"},
        {"action": "read", "who": "jenny", "prop": "book"},
    ]
    rep = validate_file(str(_write(tmp_path, actions)))
    errs = [(f.index, f.code) for f in rep.errors]
    # the scroll on the wall is read with no hands; the book on the
    # floor would need them (and holding)
    assert not [e for e in errs if e[0] <= 5], errs
    assert any(e[0] == 6 for e in errs), errs


def test_macros_are_steps_of_a_timed_block(tmp_path):
    actions = [
        {"action": "cast", "characters": {
            "bob": HUMAN, "ann": {**HUMAN, "offset": [-5.0, 0, 0]},
            "jenny": {"figure_type": "dog", "offset": [2.0, -1.95, 0]}}},
        {"action": "props", "items": {"steps": STEPS}},
        {"action": "fade_in", "who": "bob"},
        {"action": "fade_in", "who": "ann"},
        {"action": "fade_in", "who": "jenny"},
        {"action": "parallel", "id": "up", "do": [
            {"action": "climb", "who": "bob", "prop": "steps"},
            {"action": "climb", "who": "ann", "prop": "steps",
             "to": "step3", "at": 10}]},
        {"action": "parallel", "id": "ride", "do": [
            {"action": "mount", "who": "bob", "on": "jenny"},
            {"action": "ride_to", "who": "bob", "x": 3.0, "at": 20}]},
    ]
    rep = validate_file(str(_write(tmp_path, actions)))
    assert rep.errors == [], [f.format() for f in rep.errors]


def test_flatten_shifts_a_macro_by_its_at():
    blk = {"action": "parallel", "id": "b", "do": [
        {"action": "wait", "frames": 3},
        {"action": "climb", "who": "bob", "prop": "steps", "at": 7}]}
    out, probs, afters = macros.flatten_block(blk, macros.Stage())
    assert probs == [] and len(afters) == 1
    assert out["do"][0] == {"action": "wait", "frames": 3}
    assert all(s.get("at", 0) >= 7 for s in out["do"][1:])
    assert not any(s.get("action") == "climb" for s in out["do"])


# ── the compiler ─────────────────────────────────────────────────────────

pytest.importorskip("screenplain")


def test_numbered_characters_are_two_characters(tmp_path):
    import fountain2pam as f2p
    src = tmp_path / "s.fountain"
    src.write_text(
        "[[ CHARACTER: name=guard1 type=human gender=male label=Guard 1 ]]\n"
        "[[ CHARACTER: name=guard2 type=human gender=male label=Guard 2 ]]\n"
        "\nEXT. TERRACE - DAY\n\nGUARD 1\nMove it.\n\nGUARD 2\nNo.\n")
    actions, _ = f2p.convert_fountain(str(src))
    who = [a.get("who") for a in actions if a.get("action") == "say"]
    assert who == ["guard1", "guard2"]


def test_a_camera_note_sizes_the_bubbles_of_its_shot():
    import fountain2pam as f2p
    cam = f2p.parse_camera_tag("FRAMING=medium | SUBJECT=Balak | "
                               "MARGIN=0.2 | BUBBLE=0.5")
    assert cam["bubble"] == 0.5 and cam["margin"] == 0.2
    assert "bubble" not in f2p.parse_camera_tag("FRAMING=medium | BUBBLE=9")


def test_the_project_is_compiled_and_up_to_date():
    """The completion test, first half: the scene files are what the
    screenplay and the cue file compile to, every beat has its cue and
    every cue its beat, and the six scenes validate with no error and
    no review comment left."""
    proc = subprocess.run([sys.executable, "fountain2pam.py", "--project",
                           str(PROJECT), "--check"], cwd=tt.REPO,
                          capture_output=True, text=True, env=tt._env())
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-2000:]
    assert "0 orphaned, 0 beat(s) without a cue" in proc.stdout
    side = (PROJECT / "pam_sidecar.json").read_text()
    for s in SCENES:
        rep = validate_file(str(PROJECT / f"{s}.json"))
        assert rep.errors == [], (s, [f.format() for f in rep.errors])
        assert not [f for f in rep.findings if f.code == "review-comment"]
    assert (PROJECT / "pam_sidecar.json").read_text() == side


def test_the_script_copy_is_recorded():
    import hashlib
    pj = json.loads((PROJECT / "project.json").read_text())
    src = PROJECT / pj["source"]["file"]
    assert hashlib.sha256(src.read_bytes()).hexdigest() == \
        pj["source"]["copy_of"]["sha256"]


def test_the_ledger_carries_the_film():
    """The meter's fare climbs, the altars accumulate seven a day, the
    pen empties, the crown is crooked from Day 3, the seam stays split
    and Guard 1's belt one notch in.  (Draft 6, Dec 11 2026: the ledger
    carries the four terrace days, scenes 2 to 5 since the rides home
    were cut, Dec 12; the vineyard road scenes declare their own props.)"""
    cont = [b for b in json.loads((PROJECT / "pam_sidecar.json")
                                  .read_text())
            if b.get("action") == "continuity"][0]
    assert cont["scenes"] == LEDGER
    L = cont["ledger"]
    assert [L[s]["props"]["altars"]["display"]["shown"] for s in LEDGER] \
        == [0, 7, 14, 21]
    assert [L[s]["props"]["bulls"]["display"]["shown"] for s in LEDGER] \
        == [21, 14, 7, 0]
    fares = [L[s]["props"]["meter"]["display"].get("fare", 0)
             for s in LEDGER]
    assert fares == sorted(fares) and fares[-1] > fares[0]
    assert L["scene5"]["props"]["meter"]["state"] == "stopped"
    assert L["scene4"]["props"]["balak_crown"]["state"] == "crooked"
    assert L["scene4"]["props"]["kemuel_tunic"]["state"] == "split"
    assert L["scene4"]["props"]["guard1_belt"]["display"]["notch"] == 1
    assert L["scene5"]["props"]["card"]["attached"]["to"] == "balak"


# ── traced ───────────────────────────────────────────────────────────────

def _trace_all(tmp, items):
    procs = {}
    for name, (src, extra) in items.items():
        work = tmp / name
        work.mkdir()
        shutil.copy(src, work / src.name)
        for e in extra:
            shutil.copy(e, work / e.name)
        env = tt._env()
        env["PAM_SCRIPT"] = str(work / src.name)
        procs[name] = (work, subprocess.Popen(
            [sys.executable, str(tt.REPO / "pam_trace.py"),
             str(work / "out.trace.json")], cwd=str(work), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
    out = {}
    for name, (work, p) in procs.items():
        log, _ = p.communicate(timeout=3000)
        assert p.returncode == 0, log[-3000:]
        out[name] = (json.loads((work / "out.trace.json").read_text()),
                     log)
    return out


@pytest.fixture(scope="module")
def traced(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("c4b2")
    return _trace_all(tmp, {k: (v, ()) for k, v in CLIPS.items()})


def test_climbers_stand_on_the_treads(traced):
    T, _ = traced["action_climb"]
    small = tt.figure_frames(T, "small")
    large = tt.figure_frames(T, "large")
    # at the top (y = -1.0): both on the terrace, feet on its top
    tops = [f for f in small if abs(small[f]["lankle"][1] + 1.0) < 0.02
            and abs(small[f]["rankle"][1] + 1.0) < 0.02]
    assert tops
    assert any(abs(large[f]["lankle"][1] + 1.0) < 0.02 for f in large)
    # never a foot below the floor or inside a step by more than a hair
    for F in (small, large):
        for f, j in F.items():
            for a in ("lankle", "rankle"):
                assert j[a][1] >= -2.62
    # small ends on the floor again, large back on the level by gliding
    last = max(small)
    assert small[last]["lankle"][1] == pytest.approx(-2.6, abs=0.02)
    lastl = max(large)
    assert large[lastl]["lankle"][1] == pytest.approx(-2.6, abs=0.03)


def test_the_donkey_reads_her_scroll(traced):
    T, log = traced["action_read_posted"]
    assert "read —" not in log
    jenny = tt.figure_frames(T, "jenny")
    heads = [jenny[f]["head"][1] for f in sorted(jenny)]
    # her head goes up to read and comes down again
    assert max(heads) > heads[0] + 0.15
    assert heads[-1] == pytest.approx(heads[0], abs=0.02)


@pytest.fixture(scope="module")
def film(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("balak_film")
    side = PROJECT / "pam_sidecar.json"
    return _trace_all(tmp, {s: (PROJECT / f"{s}.json", (side,))
                            for s in SCENES})


def test_the_film_plays_every_gag(film):
    """The completion test, second half: each scene traced, and what the
    script asks of it is on stage.  (Draft 6, Dec 11 2026: the Donkey's
    point of view; the scene numbers are Draft 6's.)"""
    T2, _ = film["scene2"]
    bal = tt.figure_frames(T2, "balaam")
    # Balaam rides in, then climbs to the terrace (feet at y = -1.0)
    assert any(abs(j["lankle"][1] + 1.0) < 0.02 for j in bal.values())
    T8, log8 = film["scene5"]
    g1 = tt.figure_frames(T8, "guard1")
    don = tt.figure_frames(T8, "donkey")
    # Guard 1 comes down off the steps to the donkey
    first = min(g1)
    assert g1[first]["lankle"][1] > -2.5
    assert any(abs(j["lankle"][1] + 2.6) < 0.02 for j in g1.values())
    # her hoof goes up (the near forefoot off the floor, over his toes)
    assert max(j["fl_paw"][1] for j in don.values()) > \
        min(j["fl_paw"][1] for j in don.values()) + 0.1
    _real_donkey(film)
    states = tt.prop_state(T8, "meter")["states"]
    assert states and states[-1][1] == "stopped"
    rec = tt.prop_object(T8, "receipt")
    assert rec["attachments"][-1][1].get("to") == "balak"
    # the three run off on foot, off the stage to the left, and then
    # she trots off alone the same way
    bal8 = tt.figure_frames(T8, "balaam")
    assert bal8[max(bal8)]["head"][0] < -7.1
    assert don[max(don)]["head"][0] < -7.1
    # the cold open: she lies down with him on her back (his hips stay
    # on her saddle, low), and gets up again
    import trace_replay as tr
    T1, _ = film["scene1"]
    r = tr.Replay(T1)
    n = int(T1["duration"] * 15)
    backs = [r.animal_points("donkey", f)["back"][1] for f in range(n)]
    low = min(range(n), key=lambda f: backs[f])
    assert backs[low] < backs[0] - 0.12
    assert abs(r.joints("balaam", low)["lhip"][1] - backs[low]) < 0.15
    assert backs[-1] > backs[low] + 0.1
    # the Angel is seen three times there, and once at the end, where he
    # rides off on her
    assert len([e for e in T1["events"] if e["event"] == "figure_shown"
                and e.get("who") == "angel"]) == 3
    T9, _ = film["scene6"]
    locks = [c for c in T9.get("constraints") or []
             if c.get("type") == "root_lock" and c.get("who") == "angel"
             and c.get("target") == "donkey"]
    assert locks
    don9 = tt.figure_frames(T9, "donkey")
    assert don9[max(don9)]["head"][0] < don9[min(don9)]["head"][0] - 4.0


def _talk_frames(T, who):
    rows = (T.get("faces") or {}).get(who) or []
    out = set()
    for i, (f, row) in enumerate(rows):
        f1 = rows[i + 1][0] if i + 1 < len(rows) else f + 1
        if row["mouth_open"] > 0.05:
            out |= set(range(f, f1))
    return out


def _real_donkey(film):
    """The completion test of Phase C5a (test film 2 with its real
    donkey), as Draft 6 has it: she is the donkey build; she talks (her
    muzzle moves while each of her lines shows, and only then), keeps
    her meter running, threatens a guard's foot (her forefoot over it),
    reads her scroll posted on the wall (her head comes up to it), and
    carries Balaam onto the terrace each morning and off it after every
    visit but the last; on the last day the
    three run off on foot, her head toss stops the meter, and she leaves
    on her own."""
    import trace_replay as tr
    for s in SCENES:
        T, _ = film[s]
        info = T["cast"]["donkey"]
        assert info["class"] == "QuadrupedGraph"
        assert info["animal"]["build"] == "donkey"
    # she talks: in every scene with a line of hers, the mouth moves
    # while the bubble shows, and only then
    for s in ("scene1", "scene2", "scene4", "scene5", "scene6"):
        T, _ = film[s]
        r = tr.Replay(T)
        talk = _talk_frames(T, "donkey")
        shown = set()
        for b in T["bubbles"]:
            if b.get("owner") != "donkey":
                continue
            shown |= {f for f in range(int(T["duration"] * 15) + 1)
                      if r.bubble_opacity(b["id"], f) > 0.01}
        assert len(talk) > 10 and talk <= shown, s
    # the meter between her ears ticks in every scene but the last
    # (stopped since she sent the bill)
    for s in SCENES[:-1]:
        T, _ = film[s]
        rows = tt.prop_state(T, "meter").get("display") or []
        ticks = [row.get("tick", 0) for _, row in rows]
        assert ticks and max(ticks) > min(ticks), s
    # she reads her scroll (Day 2): her mouth comes up to the notice
    T4, _ = film["scene3"]
    r = tr.Replay(T4)
    note = tt.prop_object(T4, "notice")
    n4 = int(T4["duration"] * 15)
    box = r.prop(note, 0)["box"]
    near = min(math.dist(r.animal_points("donkey", f)["muzzle_tip"],
                         box[:2]) for f in range(n4))
    assert near < 0.45
    # she threatens Guard 1's foot (Day 4): her forefoot over his toes
    T8, _ = film["scene5"]
    r = tr.Replay(T8)
    n8 = int(T8["duration"] * 15)
    over = [f for f in range(n8)
            if min(math.dist(r.joints("donkey", f)["fl_paw"],
                             (r.joints("guard1", f)[a][0],
                              r.joints("guard1", f)[a][1] + 0.12))
                   for a in ("lankle", "rankle")) < 0.08]
    assert len(over) > 20
    # she brings Balaam each morning (on her saddle from the first
    # frame, then off at the foot of the steps) and carries him off the
    # terrace after every visit but the last, and home along the road
    # (locked on her saddle while she trots off the stage to the left)
    for s in SCENES:
        T, _ = film[s]
        r = tr.Replay(T)
        n = int(T["duration"] * 15)
        locks = [c for c in T.get("constraints") or []
                 if c.get("type") == "root_lock" and c.get("who") == "balaam"
                 and c.get("target") == "donkey"]
        if s in ("scene2", "scene3", "scene4", "scene5"):
            assert locks and locks[0]["f0"] < 120, s
            assert locks[0].get("f1") is not None and locks[0]["f1"] < n, s
        if s in ("scene2", "scene3", "scene4"):
            f0 = locks[-1]["f0"]
            xs = [r.joints("donkey", f)["head"][0] for f in range(f0, n)]
            assert xs[-1] < xs[0] - 4.0 and xs[-1] < -7.1, s
            saddle_gap = max(
                abs(r.joints("balaam", f)["lhip"][1]
                    - r.animal_points("donkey", f)["back"][1])
                for f in range(f0 + 15, n))
            assert saddle_gap < 0.15, s
    # the last day: nobody rides her after he gets off, and the meter
    # stops after the three have bolted
    T8, _ = film["scene5"]
    locks = [c for c in T8.get("constraints") or []
             if c.get("type") == "root_lock" and c.get("who") == "balaam"
             and c.get("target") == "donkey"]
    assert len(locks) == 1
    runs = [b for b in T8.get("blocks") or [] if b["id"] == "s05_bolt"]
    stops = [e for e in T8["events"] if e["event"] == "prop_state_changed"
             and e.get("prop") == "meter"
             and "state" in (e.get("changed") or ())]
    assert runs and stops and stops[-1]["frame"] > runs[0]["f1"]


def crowded(T, min_run=8, gap=0.6):
    """Pairs of people who stand still side by side on the same level
    (their feet within 0.03 of each other's) and in the shot, with their
    heads closer than *gap* (a head is 0.28 across the middle), for
    *min_run* frames or more: ``[(a, b, f0, f1), ...]``.  People on the
    far plane (the peasants a step back) are on another level."""
    import trace_replay as tr
    r = tr.Replay(T)
    n = int(math.floor(T["duration"] * 15 + 0.5))
    people = [nm for nm, i in T["cast"].items() if "lankle"
              in i["joints"]]
    prev, runs = {}, {}
    for f in range(n + 1):
        cam = r.camera(f)
        half = cam["width"] / 2
        cur = {}
        for nm in people:
            if r.figure_opacity(nm, f) < 0.5:
                continue
            J = r.joints(nm, f)
            if abs(J["head"][0] - cam["center"][0]) > half:
                continue
            cur[nm] = J
        still = sorted(nm for nm, J in cur.items() if nm in prev and max(
            math.dist(J[j], prev[nm][j]) for j in J) < 1e-3)
        for i, a in enumerate(still):
            for b in still[i + 1:]:
                A, B = cur[a], cur[b]
                fa = min(A["lankle"][1], A["rankle"][1])
                fb = min(B["lankle"][1], B["rankle"][1])
                if abs(fa - fb) > 0.03:
                    continue
                if math.dist(A["head"], B["head"]) < gap:
                    runs.setdefault((a, b), []).append(f)
        prev = cur
    out = []
    for (a, b), fs in runs.items():
        f0 = fs[0]
        for i in range(1, len(fs) + 1):
            if i == len(fs) or fs[i] > fs[i - 1] + 2:
                if fs[i - 1] - f0 + 1 >= min_run:
                    out.append((a, b, f0, fs[i - 1]))
                if i < len(fs):
                    f0 = fs[i]
    return out


def bubbles_off_frame(T):
    """The speech bubbles of trace *T* whose box leaves the camera's
    frame on a frame they show on: ``[(owner, text, side, by, frame),
    ...]``, *by* in stage units at the worst frame."""
    import trace_replay as tr
    r = tr.Replay(T)
    aspect = T["frame"]["width"] / T["frame"]["height"]
    out = []
    for b in T.get("bubbles") or []:
        worst = None
        for f in range(int(round(T["duration"] * 15)) + 1):
            if r.bubble_opacity(b["id"], f) <= 0.01:
                continue
            cam = r.camera(f)
            w, h = cam["width"], cam["width"] / aspect
            (cx, cy), (x, y) = cam["center"], r.bubble_position(b["id"], f)
            over = {"left": (cx - w / 2) - (x - b["w"] / 2),
                    "right": (x + b["w"] / 2) - (cx + w / 2),
                    "top": (y + b["h"] / 2) - (cy + h / 2),
                    "bottom": (cy - h / 2) - (y - b["h"] / 2)}
            side = max(over, key=over.get)
            if over[side] > 0 and (worst is None or over[side] > worst[3]):
                worst = (b.get("owner"), b["text"], side, over[side], f)
        if worst:
            out.append(worst)
    return out


def test_no_speech_bubble_leaves_the_frame(film):
    """Dec 13: every speech bubble of the film is inside the frame for
    as long as it shows.  (A fitted shot magnifies its bubbles; the
    shot's BUBBLE sizes the uncued lines, and a cue's own ``say`` steps
    must carry the same ``bubble_scale``.  Two of Balaam's goodbyes,
    "See you back here tomorrow." on Day 2 and "See you tomorrow, your
    highness." on Day 3, did not, and ran off the left of the frame.)"""
    bad = [(s,) + row for s in SCENES
           for row in bubbles_off_frame(film[s][0])]
    assert bad == []


def test_the_ram_is_within_earshot_on_day_3(film):
    """Dec 13: on Day 3 (scene4) the featured ram has come down to the
    roadside.  While "I just drive." shows he is in front of the
    Donkey, a head's reach from hers and not a fifth of her size up by
    the pen; afterwards the taxi-stand wall hides him."""
    import trace_replay as tr
    T, _ = film["scene4"]
    r = tr.Replay(T)
    line = [b for b in T["bubbles"] if b.get("owner") == "donkey"]
    assert [b["text"] for b in line] == ["I just drive."]
    shown = [f for f in range(int(T["duration"] * 15) + 1)
             if r.bubble_opacity(line[0]["id"], f) > 0.01]
    assert shown
    for f in (shown[0], shown[-1]):
        don, ram = r.joints("donkey", f), r.joints("ram", f)
        # in front of her (she faces right), nose to nose
        assert don["head"][0] < ram["head"][0] < don["head"][0] + 1.0
        assert math.dist(don["head"], ram["head"]) < 1.0
        # on the road with her, give or take a step back from it
        assert abs(ram["fl_paw"][1] - don["fl_paw"][1]) < 0.25
    # more than half her size (he was a fifth of it, up by the pen)
    size = {w: T["cast"][w]["animal"]["size"] for w in ("donkey", "ram")}
    assert size["ram"] > 0.5 * size["donkey"]
    # at the end of the day he is behind the wall: inside its span and
    # lower than its top
    wall = r.prop(tt.prop_object(T, "stand_wall"), 0)["box"]
    last = r.joints("ram", int(T["duration"] * 15))
    xs = [p[0] for p in last.values()]
    assert wall[0] - wall[2] / 2 < min(xs) and max(xs) < wall[0] + wall[2] / 2
    assert max(p[1] for p in last.values()) < wall[1] + wall[3] / 2 - 0.2


def test_nobody_crowds_anybody(film):
    """Phase C5a: the spacing between the people of the film.  Nobody
    standing still on the terrace, on the steps or in the street stands
    head to head with anybody else on the same level for two seconds
    or more (a pause at the foot of the steps on the way off is
    shorter), but for the gag
    that puts them there: Zophar steps in front of Kemuel to hide his
    split seam (Day 3, scene4 since Draft 6)."""
    bad = []
    for s in SCENES:
        T, _ = film[s]
        seam = [b["f0"] for b in T.get("blocks") or []
                if b["id"] == "s04_seam"]
        for a, b, f0, f1 in crowded(T, min_run=30):
            if s == "scene4" and (a, b) == ("kemuel", "zophar") \
                    and seam and f0 >= seam[0]:
                continue            # he steps in front of the seam
            bad.append((s, a, b, f0, f1))
    assert bad == []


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


def _parity(T, name, tmp_path):
    """Build *T* with --parity, probe it in Blender, and hold it to the
    replay as Milestone 8 does (tests/test_blender_parity.py, its
    "parity" mode): every figure's joints (0.002), and each prop shown
    when Manim shows it, as opaque, where it is (0.005), its points (a
    rope, a garment hull), its turn and its size."""
    import test_blender_build as tb
    import test_blender_parity as tbp
    import trace_replay as tr
    trace = tmp_path / f"{name}.trace.json"
    trace.write_text(json.dumps(T))
    blend = tmp_path / f"{name}.blend"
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
    exempt = {pid: tbp.placed_while_shown(r, p) for pid, p in recs.items()}
    n = 0
    hats = [0.0]
    for row in P["frames"]:
        f = row["f"]
        for who, d in row["figures"].items():
            op = r.figure_opacity(who, f)
            # shown as a prop is, just below: not hidden and not fully
            # faded.  On the last frame of a fade out Manim draws the
            # figure at opacity 0 and removes it on the next; Blender
            # keys the same, so the figure is unhidden but invisible
            # (the angel, scene1 frame 676 and scene6 frame 445).
            shown = d["vis"] and d["op"] > 0.01
            assert shown == (op > 0.01), (name, f, who, "shown")
            if not shown:
                continue
            q = r.joints(who, f)
            for j, xy in d["joints"].items():
                assert math.dist(xy, q[j]) <= TOL["joint"], \
                    (name, f, who, j)
                n += 1
            if T["cast"][who].get("animal"):
                # (Phase C5a) the donkey's body, ears, muzzle, tail,
                # eyes and mouth hang on points keyed from the replay
                A = r.animal_points(who, f)
                assert d.get("animal"), (name, who)
                for k, xy in d["animal"].items():
                    assert math.dist(xy, A[k]) <= TOL["prop"], \
                        (name, f, who, k)
        for pid, d in row["props"].items():
            pid = int(pid)
            rec = recs[pid]
            q = r.prop(rec, f)
            assert (d["vis"] and d["op"] > 0.01) == q["visible"], \
                (name, f, rec["name"], "shown")
            if not q["visible"]:
                continue
            assert abs(d["op"] - q["op"]) <= TOL["opacity"], \
                (name, f, rec["name"])
            if "points" in q:
                assert max(math.dist(a, b) for a, b in
                           zip(d["points"], q["points"])) \
                    <= TOL["prop_points"], (name, f, rec["name"])
                continue
            if "turn" in d:
                assert abs(d["turn"] - tbp.prop_angle(r, rec, f)) \
                    <= TOL["prop_turn"], (name, f, rec["name"])
            if f in exempt[pid]:
                continue
            e = math.dist(d["loc"], q["box"][:2])
            if rec["name"].endswith(("_cap", "_crown", "_hat")):
                hats[0] = max(hats[0], e)
            tol = TOL["prop"]
            assert e <= tol, \
                (name, f, rec["name"], d["loc"], q["box"][:2])
    assert n > 0
    print(f"{name}: largest gap of a hat {hats[0]:.4f}")
    return hats[0]


@pytest.mark.parametrize("clip", sorted(CLIPS))
def test_blender_parity_of_the_c4b2_clips(traced, tmp_path, clip):
    """Built with --parity: climbers' joints (0.002) and every prop,
    the wall and the scroll pinned to it (0.005)."""
    _parity(traced[clip][0], clip, tmp_path)


@pytest.mark.parametrize("scene", SCENES)
def test_blender_parity_of_the_film(film, tmp_path, scene):
    """Each scene of Balak and Balaam built with --parity, against the
    replay of its trace."""
    _parity(film[scene][0], scene, tmp_path)
