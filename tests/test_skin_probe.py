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
    places it on the prop, off the trace, on purpose.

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


def test_constrained_limb_is_reported_not_failed(golden, tmp):
    """A hand a contact constraint holds on a prop is solved again by
    the builder onto the prop as Blender places it, so it stands off
    the trace on purpose (Adam's hand on the mouse in Pebble Trouble
    Scene 1: 0.16 at the elbow).  With the constraint in the trace the
    probe reports that limb apart; without it, the same wrist fails."""
    broken = _broken(golden, tmp, "forearm")
    rep, _ = _probe(broken, tmp / "p_forearm", "--trace", TRACE, "--every", "2")
    assert len(rep["failures"]["joints"]) > 50
    assert "hand_on_prop" not in rep["constrained"]
    T = json.loads(TRACE.read_text())
    T["constraints"] = list(T.get("constraints") or []) + [{
        "id": "hand_on_prop", "type": "joint_to_prop", "who": "large",
        "joints": ["rshoulder", "relbow", "rwrist"], "joint": "rwrist",
        "blend": 4, "f0": 60, "f1": 100}]
    held = tmp / "held.trace.json"
    held.write_text(json.dumps(T))
    rep, proc = _probe(broken, tmp / "p_forearm2", "--trace", held, "--every",
                       "2")
    failing = rep["failures"]["joints"]
    # trace frames 56 to 104 are Blender frames 113 to 209
    assert failing and not [f for f in failing if 113 <= f <= 209]
    assert rep["constrained"]["hand_on_prop"] > 0.1
    assert "constrained limbs off the trace (not failed): hand_on_prop" \
        in proc.stdout


def test_catches_a_mesh_past_the_envelope(adam, tmp):
    rep, _ = _probe(_broken(adam, tmp, "bulge"), tmp / "p_bulge", "--every", "4")
    assert rep["failures"]["envelope"]
    assert rep["worst"]["envelope"] > rep["envelope_limit"] + 0.2
