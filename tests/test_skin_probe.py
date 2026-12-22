"""Milestone 10e: the deformation, depth and parity probes of a skinned
build (tests/blender_skin_probe.py; pam-milestone-10.tex, Section 6).

The probe is run on the skinned builds the repository can make without
Manim, and is then shown to catch four builds broken on purpose
(tests/blender_skin_sabotage.py):

  * Eve's arm study (library/blender/eve/build_eve.py): passes; both
    variants probed, the two hidden frames skipped; no skin leak from
    the camera, no crossing layers; the elbow's projected area within
    10% of the straight arm at every bend to 120 degrees; the meshes
    inside the depth envelope; direct seeks equal to the first pass;
  * Adam's seat study (library/blender/adam/build_adam.py): passes;
    the trousers close over the legs, so no leak from any of the six
    directions; the deep knee bends are flagged for review (area
    change over 10%) and are not failures;
  * the golden trace action_sit_on.trace.json, the large figure, built
    with Adam's trousers and --lift: every bone on the joint that
    trace_replay.py gives, in the picture plane, on every traced frame
    (PARITY_TOLERANCES "joint"), with the lifted joints 1.5 deep; the
    trousers crossing the chair on Blender frames 161 to 163 and 256
    (the left shin goes through it there) reported as the only
    failure; --strict then exits 1, and without it the probe exits 0;
  * broken builds: skin swollen through the sleeve (leaks on every
    shown frame, crossing layers); a sleeve left shown when its armature hides (visibility);
    the armatures moved 0.02 (joints, with the trace); the trousers
    pushed out 0.3 (envelope);
  * a limb a contact constraint of the trace holds (a hand on a prop)
    reported apart while the constraint holds, not failed: the builder
    places it on the prop, off the trace, on purpose;
  * two contacts on one hand that meet on a frame (one released as the
    next begins: a hand above a mouse, then pressed on it): that frame
    checked against the second only, which is the one the builder
    poses the hand from;
  * a figure whose head carries faces shown with none of them (a bare
    head), with two, or with one that viewports hide: caught; with
    exactly one: pass;
  * the straight reference of the projected joint area: the median over
    the frames where the joint is within 15 degrees of straight, not
    the least bent frame alone.

Needs Blender: the bpy module, or a blender program on PATH, or BLENDER.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "tests" / "blender_skin_probe.py"
SABOTAGE = ROOT / "tests" / "blender_skin_sabotage.py"
EVE = ROOT / "library" / "blender" / "eve" / "build_eve.py"
ADAM = ROOT / "library" / "blender" / "adam" / "build_adam.py"
TRACE = ROOT / "tests" / "golden" / "action_sit_on.trace.json"
PICK_UP = ROOT / "tests" / "golden" / "action_pick_up_place.trace.json"


def _cmd(script, *args):
    if importlib.util.find_spec("bpy") is not None:
        return [sys.executable, str(script), "--", *map(str, args)]
    blender = os.environ.get("BLENDER") or shutil.which("blender")
    if blender:
        return [blender, "--background", "--factory-startup",
                "--python-exit-code", "1", "--python", str(script), "--",
                *map(str, args)]
    return None


def _call(script, *args, ok=(0,)):
    proc = subprocess.run(_cmd(script, *args), cwd=ROOT, capture_output=True,
                          text=True)
    assert proc.returncode in ok, proc.stdout[-3000:] + proc.stderr[-3000:]
    return proc


def _probe(blend, out, *options, ok=(0,)):
    out.mkdir(parents=True, exist_ok=True)
    proc = _call(PROBE, blend, "--out", out, *options, ok=ok)
    return json.loads((out / "skin_probe.json").read_text()), proc


@pytest.fixture(scope="module")
def tmp(tmp_path_factory):
    if _cmd(PROBE) is None:
        pytest.skip("Blender is not available (no bpy module, no blender "
                    "program on PATH, BLENDER not set)")
    return tmp_path_factory.mktemp("skin_probe")


@pytest.fixture(scope="module")
def eve(tmp):
    _call(EVE, tmp / "eve", "--look", "paint")
    return tmp / "eve" / "paint" / "eve.blend"


@pytest.fixture(scope="module")
def adam(tmp):
    _call(ADAM, tmp / "adam")
    return tmp / "adam" / "paint" / "planar" / "adam.blend"


@pytest.fixture(scope="module")
def golden(tmp):
    _call(ADAM, tmp / "golden", "--trace", TRACE, "--actor", "large", "--lift")
    return tmp / "golden" / "paint" / "lift" / "adam.blend"


@pytest.fixture(scope="module")
def cup(tmp):
    """A hand held on a prop that Blender sets down 0.12 lower than
    Manim drew it (the small figure's cup, trace frames 34 to 52)."""
    _call(ADAM, tmp / "cup", "--trace", PICK_UP, "--actor", "small")
    return tmp / "cup" / "paint" / "planar" / "adam.blend"


def _figs(report, name):
    return [(r["frame"], r["figures"][name]) for r in report["frames"]
            if r["figures"][name].get("shown")]


def test_eve_arm_study(eve, tmp):
    rep, proc = _probe(eve, tmp / "p_eve", "--strict")
    assert rep["passed"] and not any(rep["failures"].values())
    assert "PASSED" in proc.stdout
    assert rep["figures"] == {"eve": ["right", "left"]} or \
        rep["figures"] == {"eve": ["left", "right"]}
    shown = _figs(rep, "eve")
    assert len(rep["frames"]) == 14 and len(shown) == 12     # 11, 12 hidden
    assert {f["shown"] for _, f in shown} == {"right", "left"}
    for frame, f in shown:
        assert f["leaks"] == 0 and f["layer_pairs"] == 0, frame
        assert not f["self_pairs"] and not f["obstacles"], frame
        assert f["envelope"] <= rep["envelope_limit"], frame
        assert set(f["area_change"]) == {"relbow"}, frame    # the one joint
        assert abs(f["area_change"]["relbow"]) < 0.10, frame
    bent = [f for _, f in shown if f["bend"]["relbow"] > 100]
    assert bent and all(f["area_change"]["relbow"] < -0.02 for f in bent)
    ref = rep["area_reference"]["eve_facing_right"]["relbow"]
    assert ref["frame"] == 1 and ref["bend"] < 1.0
    assert rep["review"]["area"] == [] and rep["seek_samples"] >= 10


def test_adam_seat_study(adam, tmp):
    rep, _ = _probe(adam, tmp / "p_adam", "--strict", "--masks")
    assert rep["passed"]
    shown = _figs(rep, "adam")
    assert len(shown) == 34
    for frame, f in shown:
        assert f["leaks"] == 0 and f["leaks_other"] == {}, frame
        assert f["layer_pairs"] == 0 and not f["self_pairs"], frame
        assert set(f["area_change"]) == {"lhip", "rhip", "lknee", "rknee"}
    # the deep bends: flagged for the director, not failed
    deep = [frame for frame, f in shown if f["bend"]["rknee"] > 130]
    assert deep and set(deep) <= set(rep["review"]["area"])
    straight = [f for _, f in shown if f["bend"]["rknee"] < 1
                and f["bend"]["rhip"] < 1]
    assert straight and all(abs(v) < 1e-9 for f in straight
                            for v in f["area_change"].values())
    assert 0.3 < rep["worst"]["area_change"] < 0.7
    # against the rigid figure in the same pose: less, and still flagged
    assert set(rep["review"]["area_vs_rigid"]) <= set(rep["review"]["area"])
    assert 0.1 < rep["worst"]["area_vs_rigid"] < rep["worst"]["area_change"]
    assert all(abs(v) < 1e-9 for f in straight
               for v in f["area_vs_rigid"].values())
    assert not list((tmp / "p_adam").glob("*.pgm"))          # no leak, no mask


def test_golden_lifted_sit(golden, tmp):
    rep, proc = _probe(golden, tmp / "p_golden", "--trace", TRACE)
    assert proc.returncode == 0                  # reports; does not stop
    assert not rep["passed"] and "FAILED" in proc.stdout
    assert rep["failures"]["obstacles"] == [161, 162, 163, 256]
    assert all(not v for k, v in rep["failures"].items() if k != "obstacles")
    assert rep["props"] == ["prop.chair_l.2", "prop.chair_s.1"]
    hit = dict(_figs(rep, "large"))[161]["obstacles"]
    assert [h["with"] for h in hit] == ["prop.chair_l.2"]
    assert 0 < rep["worst"]["joint_error"] < rep["tolerance"]
    assert rep["worst"]["depth"] == pytest.approx(1.502, abs=0.01)
    traced = [f for frame, f in _figs(rep, "large") if "joint_error" in f]
    assert len(traced) > 100
    # --strict turns the failure into an exit status
    _probe(golden, tmp / "p_golden_strict", "--trace", TRACE, "--every", "8",
           "--strict", ok=(0, 1))
    _, strict = _probe(golden, tmp / "p_golden_strict", "--trace", TRACE,
                       "--frames", "160,161,162", "--strict", ok=(1,))
    assert strict.returncode == 1


def _broken(src, tmp, kind):
    dst = tmp / f"broken_{kind}.blend"
    _call(SABOTAGE, src, dst, kind)
    return dst


def test_catches_skin_through_the_sleeve(eve, tmp):
    rep, proc = _probe(_broken(eve, tmp, "swell"), tmp / "p_swell", "--masks",
                       "--strict", ok=(1,))
    assert not rep["passed"]
    assert len(rep["failures"]["leaks"]) >= 10
    assert rep["failures"]["layers"]            # where it crosses the cuff
    assert "FAIL leaks" in proc.stdout
    masks = sorted((tmp / "p_swell").glob("skin_probe_leak_eve_*.pgm"))
    assert 1 <= len(masks) <= 5
    assert masks[0].read_bytes().startswith(b"P5\n")


def test_catches_a_mesh_shown_without_its_armature(eve, tmp):
    rep, _ = _probe(_broken(eve, tmp, "unhide"), tmp / "p_unhide")
    assert not rep["passed"] and rep["failures"]["visibility"]
    row = next(r for r in rep["frames"]
               if r["frame"] == rep["failures"]["visibility"][0])
    assert "hidden apart from" in row["figures"]["eve"]["problems"][0]


def test_catches_joints_off_the_trace(golden, tmp):
    rep, _ = _probe(_broken(golden, tmp, "shift"), tmp / "p_shift", "--trace",
                    TRACE, "--every", "2")
    assert len(rep["failures"]["joints"]) > 50
    assert rep["worst"]["joint_error"] == pytest.approx(0.02, abs=0.002)
    # without the trace there is nothing to compare the joints with
    rep, _ = _probe(_broken(golden, tmp, "shift"), tmp / "p_shift2",
                    "--frames", "101,103")
    assert rep["failures"]["joints"] == []


def test_held_limb_is_checked_against_the_builder(cup, tmp):
    """A hand a joint_to_prop constraint holds on a prop is moved by
    the builder to the prop as Blender places it, and its limb solved
    again, so it stands off the trace on purpose (Adam's hand on the
    mouse in Pebble Trouble Scene 1: 0.16 at the elbow).  The probe
    works the builder's rule out again for the constraint's own frames
    and checks the limb against that; everywhere else, and for a hand
    on a prop Blender leaves where it was, against the trace."""
    rep, proc = _probe(cup, tmp / "p_cup", "--trace", PICK_UP, "--strict")
    assert rep["passed"]
    assert list(rep["constrained"]) == ["pick_up_small_cup_s.reach"]
    assert rep["constrained"]["pick_up_small_cup_s.reach"] == \
        pytest.approx(0.156, abs=0.01)
    assert rep["short_of_contact"] == {}
    assert "checked against the builder's rule): pick_up_small_cup_s.reach" \
        in proc.stdout
    held = [frame for frame, f in _figs(rep, "small") if f.get("constrained")]
    assert held == list(range(69, 106, 2))       # trace frames 34 to 52
    # the large figure's hand is on a book Blender leaves where it was
    rep, _ = _probe(cup.parent / "adam.blend", tmp / "p_cup2", "--trace",
                    PICK_UP, "--frames", "201,221,237")
    assert "pick_up_large_book_l.reach" not in rep["constrained"]


def _back_to_back(tmp):
    """The pick-up trace with the small figure's hold on the cup cut in
    two that meet on trace frame 45: on the cup's center to it, on its
    handle from it (no blend; the hand takes the cup by the handle on
    the hold's last frame), each with its own sampled piece."""
    T = json.loads(PICK_UP.read_text())
    cid = "pick_up_small_cup_s.reach"
    i = next(k for k, c in enumerate(T["constraints"]) if c["id"] == cid)
    first = T["constraints"][i]
    second = dict(first, id="cup_handle", blend=0, f0=45)
    first.update(point="center", f1=45)
    T["constraints"].insert(i + 1, second)
    track = T["tracks"]["small"]
    k = next(n for n, p in enumerate(track) if p.get("constraint") == cid)
    piece = track[k]
    cut = 45 - piece["f0"]
    fps = T["fps"]
    rest = dict(piece, constraint="cup_handle", f0=45, t0=round(45 / fps, 4),
                frames=piece["frames"][cut:])
    piece.update(f1=45, t1=round(45 / fps, 4), frames=piece["frames"][:cut + 1])
    track.insert(k + 1, rest)
    path = tmp / "back_to_back.trace.json"
    path.write_text(json.dumps(T))
    return path


def test_contacts_that_meet_on_a_frame(tmp):
    """Adam's hand in Pebble Trouble Scene 1 is held above the mouse,
    pressed on it for a click and held above it again, each a
    joint_to_prop constraint released on the frame the next begins.
    That frame is the last of one and the first of the other; the
    builder poses the hand from the later sampled piece, and the probe
    checks it against that constraint alone."""
    trace = _back_to_back(tmp)
    _call(ADAM, tmp / "meet", "--trace", trace, "--actor", "small")
    blend = tmp / "meet" / "paint" / "planar" / "adam.blend"
    rep, _ = _probe(blend, tmp / "p_meet", "--trace", trace, "--strict")
    assert rep["passed"]
    assert set(rep["constrained"]) == {"pick_up_small_cup_s.reach",
                                       "cup_handle"}
    held = {frame: list(f.get("constrained") or ())
            for frame, f in _figs(rep, "small")}
    assert held[89] == ["pick_up_small_cup_s.reach"]     # trace frame 44
    assert held[91] == ["cup_handle"]                   # 45: the second only
    assert held[93] == ["cup_handle"]
    assert [f for f, ids in held.items() if ids] == list(range(69, 106, 2))


def test_catches_a_held_limb_off_its_rule(cup, tmp):
    """The forearm halved on every frame: off the trace before the
    hold begins and after it ends (frames an exemption widened by the
    blend would let through), and off the builder's rule during it."""
    rep, _ = _probe(_broken(cup, tmp, "forearm"), tmp / "p_cup_forearm",
                    "--trace", PICK_UP, "--every", "2", ok=(0,))
    joints, held = rep["failures"]["joints"], rep["failures"]["held"]
    assert {53, 61, 67} <= set(joints)           # trace frames 26 to 33
    assert {107, 113, 121} <= set(joints)        # trace frames 53 to 60
    assert not [f for f in joints if 69 <= f <= 105]
    assert held == list(range(69, 106, 2))
    row = next(r for r in rep["frames"] if r["frame"] == 85)
    assert "rwrist is not where" in row["figures"]["small"]["problems"][0]


def test_catches_a_hidden_figure(eve, golden, tmp):
    rep, _ = _probe(_broken(eve, tmp, "hide"), tmp / "p_hide")
    assert not rep["passed"]
    assert rep["failures"]["visibility"] == ["eve never shown"]
    rep, proc = _probe(_broken(golden, tmp, "hide"), tmp / "p_hide2",
                       "--trace", TRACE, "--every", "4", "--strict", ok=(1,))
    shown = rep["failures"]["visibility"]
    assert "large never shown" in shown and len(shown) > 30
    row = next(r for r in rep["frames"] if r["frame"] == shown[0])
    assert row["figures"]["large"]["problems"] == \
        ["hidden while the trace shows it"]
    assert "FAIL visibility" in proc.stdout


def test_envelope_is_each_limbs_own(golden, tmp):
    """The trousers moved 0.38 in depth while an arm is lifted 1.5: the
    arm's depth gives the trousers no room (plan 2.7)."""
    rep, _ = _probe(_broken(golden, tmp, "depth"), tmp / "p_depth", "--trace",
                    TRACE, "--every", "3")
    lifted = [frame for frame, f in _figs(rep, "large")
              if f["joint_depth"] > 0.5]
    assert lifted and set(lifted) <= set(rep["failures"]["envelope"])
    assert rep["worst"]["envelope"] > rep["envelope_limit"] + 0.2


def test_catches_a_mesh_without_its_pass_index(adam, tmp):
    rep, proc = _probe(_broken(adam, tmp, "nopass"), tmp / "p_nopass",
                       "--every", "8", "--strict", ok=(1,))
    assert rep["failures"]["materials"]
    assert all("trouser" in m.lower() or "adam" in m.lower()
               for m in rep["failures"]["materials"])
    assert "FAIL materials" in proc.stdout


def test_catches_a_mesh_past_the_envelope(adam, tmp):
    rep, _ = _probe(_broken(adam, tmp, "bulge"), tmp / "p_bulge", "--every", "4")
    assert rep["failures"]["envelope"]
    assert rep["worst"]["envelope"] > rep["envelope_limit"] + 0.2


def test_one_face_on_a_shown_figure(eve, tmp):
    """A figure whose head carries faces has exactly one shown while it
    is shown.  The arm study itself has no face and is not checked."""
    rep, _ = _probe(eve, tmp / "p_face_none_built", "--frames", "1",
                    "--strict")
    assert rep["failures"]["faces"] == []
    assert all("faces" not in f for _, f in _figs(rep, "eve"))
    rep, _ = _probe(_broken(eve, tmp, "face"), tmp / "p_face", "--frames",
                    "1,9", "--strict")
    assert rep["passed"]
    assert [f["faces"] for _, f in _figs(rep, "eve")] == [1, 1]
    for kind, said in (("noface", "no face shown"),
                       ("twofaces", "2 faces shown"),
                       ("faceview", "a face shown in renders is hidden in "
                                    "viewports")):
        rep, proc = _probe(_broken(eve, tmp, kind), tmp / f"p_{kind}",
                           "--frames", "1,9", "--strict", ok=(1,))
        assert rep["failures"]["faces"] == [1, 9], kind
        assert all(not v for k, v in rep["failures"].items()
                   if k != "faces"), kind
        assert all(said in f["problems"] for _, f in _figs(rep, "eve")), kind
        assert "FAIL faces: 2 frames" in proc.stdout


def test_area_reference_is_the_median_of_the_straight_frames(golden, tmp):
    """The straight reference of a joint's projected area is the median
    over the probed frames where that joint is within 15 degrees of
    straight, worked out again here from the report's own rows."""
    rep, _ = _probe(golden, tmp / "p_median", "--trace", TRACE)
    seen = {}
    for name in rep["figures"]:
        for _, f in _figs(rep, name):
            if "area" not in f:
                continue
            for k, b in f["bend"].items():
                if b <= 15.0:
                    seen.setdefault((f"{name}_facing_{f['shown']}", k),
                                    []).append(f["area"][k])
    checked = several = 0
    for rig, joints in rep["area_reference"].items():
        for k, ref in joints.items():
            if ref["frame"] == "rest":
                assert (rig, k) not in seen and ref["frames"] == 0
                continue
            v = sorted(seen[(rig, k)])
            n = len(v)
            mid = v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2
            assert ref["frames"] == n and ref["area"] == pytest.approx(mid)
            checked += 1
            several += n > 1 and v[0] != v[-1]
    assert checked and several       # a median of differing areas somewhere
