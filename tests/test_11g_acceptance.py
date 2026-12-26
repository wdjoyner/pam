"""Milestone 11g: independent acceptance of the Blender animals.

The checks are ``library/blender/acceptance`` (Fable).  They read a
saved scene against the trace, the rig manifests and a contact schedule
taken from the trace, and import none of the code that builds the
animals or solves their gaits.

Here they run on a small scene made for them
(``tests/milestone11g/animals.json``): a finished donkey with a rider,
a meter and a speech bubble, a finished sheepdog, a planted walk of
each, and the default trot three ways (a step of its own, a timed
block, an untimed ``parallel`` block).

  * the three builds (film, ``--parity`` with rigs, rigid control)
    against the limits table of 11g, on every output frame;
  * the film build reopened and visited out of order (seeking);
  * the seven deliberate faults of 11g: each must trip its own check.

Two tests are ``xfail``: failures found by 11g and reported, not fixed
(``library/blender/review-11g/REPORT.md``).  They are strict, so they
will say when they are fixed.

Needs bpy; about five minutes.

    python -m pytest tests/test_11g_acceptance.py
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

import trace_tools as tt

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "library" / "blender" / "acceptance"
CUES = Path(__file__).parent / "milestone11g" / "animals.json"

# Reported by 11g and left for their owners (REPORT.md, "Failures").
HEEL = ("proportion.heel_front", "proportion.heel_rear")
TROT_RIDER = ("ride.seat", "prop.socket")


def test_the_checks_do_not_import_what_they_check():
    """Not the solver, the importer, the gait planners or the builders'
    own probes."""
    banned = re.compile(
        r"^\s*(from|import)\s+.*\b(contract|importer|quadruped_gait|gait|"
        r"verify_import|quadruped_walk_probe|ride|check|rig)\b", re.M)
    for path in PKG.glob("*.py"):
        text = path.read_text()
        hits = [m.group(0).strip() for m in banned.finditer(text)]
        assert not hits, (path.name, hits)


def test_the_contact_schedule_comes_from_the_trace(tmp_path):
    """Without Blender: on every frame of a planted walk the trace has
    at least two paws standing, and a default trot has none."""
    from library.blender.acceptance import checks as C

    T, _ = tt.trace_actions(json.loads(CUES.read_text()), tmp_path)
    S = C.Scene.__new__(C.Scene)
    S.T, S.R = T, C.Replay(T)
    S.fps_t, S.last = 15, int(round(T["duration"] * 15))
    walks = [(e["params"]["who"], e["frame"], e["frame"] + e["frames"],
              e["params"].get("gait"))
             for e in T["events"] if e["event"] == "step"
             and e["action"] == "trot_to" and e.get("frames")
             and (e.get("params") or {}).get("who")]
    assert {g for *_x, g in walks} == {"straight", None}
    for who, f0, f1, gait in walks:
        st = C._stances(S, who, f0, f1)
        for f in range(f0, f1 + 1):
            n = sum(any(a <= f <= b for a, b in st[leg]) for leg in C.LEGS)
            if gait == "straight":
                assert n >= 2, (who, f)
            elif f0 < f < f1:
                assert n == 0, (who, f)


bpy = None


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """Trace the scene, build it three ways, sample every frame, visit
    the film build out of order, and run the faults."""
    global bpy
    bpy = pytest.importorskip("bpy")
    d = tmp_path_factory.mktemp("acceptance11g")
    tt.trace_actions(json.loads(CUES.read_text()), d, "animals.json")
    trace = d / "animals.trace.json"
    env = dict(os.environ, PYTHONPATH=str(ROOT), PYTHONHASHSEED="0")

    def run(*args):
        r = subprocess.run([sys.executable, *map(str, args)], cwd=ROOT,
                           env=env, capture_output=True, text=True)
        assert r.returncode in (0, 1), r.stdout[-2000:] + r.stderr[-2000:]
        return r

    rigs = ["--quadrupeds", "auto", "--quadruped-skins", "auto"]
    for name, flags in (("film", rigs), ("parity", ["--parity", *rigs]),
                        ("control", ["--parity"])):
        r = run(ROOT / "trace2blender.py", trace, d / f"{name}.blend",
                *flags)
        assert r.returncode == 0, r.stderr[-2000:]
        run("-m", "library.blender.acceptance.sample", d / f"{name}.blend",
            trace, d / f"{name}.npz")
    run("-m", "library.blender.acceptance.run", "order", d, trace)
    run("-m", "library.blender.acceptance.sample", d / "film.blend", trace,
        d / "seek.npz", "--order", d / "seek_order.json")
    run("-m", "library.blender.acceptance.run", "check", d, trace)
    run("-m", "library.blender.acceptance.faults", d / "film.blend", trace,
        d / "faults", "--no-images")
    return dict(results=json.loads((d / "results.json").read_text()),
                faults=json.loads((d / "faults" / "faults.json").read_text()))


def _failed(findings, only=None, skip=()):
    return [(f["check"], f["who"], f["worst"], f["limit"], f["at"])
            for f in findings if f["ok"] is False
            and (only is None or f["check"] in only)
            and f["check"] not in skip]


@pytest.mark.parametrize("build", ["film", "parity", "control"])
def test_every_frame_is_within_the_11g_limits(built, build):
    F = built["results"][build]
    assert len(F) > 3
    assert not _failed(F, skip=HEEL + TROT_RIDER)


def test_what_was_measured(built):
    """The checks did look: the walks, the rider, the meter, the faces
    and the bubble are all in the findings."""
    seen = {f["check"] for f in built["results"]["film"]
            if f["frames"]}
    for check in ("rig.control", "rig.sole", "rig.lane", "rig.visibility",
                  "proportion.bone", "proportion.foreleg",
                  "proportion.scale", "foot.drift", "foot.gap",
                  "foot.support", "foot.clearance", "foot.cadence",
                  "ride.seat", "ride.lane", "prop.socket", "visible.face",
                  "visible.bubble_over_face", "visible.bubble_cut"):
        assert check in seen, check


def test_seeking_gives_the_same_picture(built):
    F = built["results"]["seek"]
    assert {f["check"] for f in F} == {"seek.visibility", "seek.anchor"}
    assert not _failed(F)
    assert all(f["frames"] > 150 for f in F)


@pytest.mark.parametrize("fault", [
    "collapse_leg", "slide_hoof", "hide_face", "wrong_scale",
    "detach_meter", "lift_rider", "bubble_over_eye"])
def test_each_fault_trips_its_own_check(built, fault):
    row = built["faults"][fault]
    assert row["applied"], row.get("reason")
    assert row["own_tripped"], (row["what"], row["own"],
                                [t["check"] for t in row["tripped"]])


@pytest.mark.xfail(strict=True, reason="11g finding 1: heel to sole "
                   "stretches a little more than the figures accepted "
                   "in review-11d")
@pytest.mark.parametrize("build", ["film", "parity"])
def test_heel_to_sole_is_within_what_was_accepted(built, build):
    assert not _failed(built["results"][build], only=HEEL)


@pytest.mark.xfail(strict=True, reason="11g finding 2: a rider and a "
                   "meter leave a donkey that trots by default as a step "
                   "of its own or in an untimed parallel block")
def test_rider_and_meter_stay_on_through_a_default_trot(built):
    assert not _failed(built["results"]["film"], only=TROT_RIDER)
