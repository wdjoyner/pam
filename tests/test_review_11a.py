"""
Milestone 11a: the baseline measurement tools of
``library/blender/review-11a`` measure what they say they measure.

  measure.py         an animal in a trace: when it trots, how its bones
                     change length, how its paws slide, whose legs pass
                     through it, what covers its head, where its own
                     bubbles sit
  compare_traces.py  two recordings of a scene
  overlap_probe.py   a built Blender scene: meshes that intersect in 3D
                     and outlines that overlap from the camera, with a
                     depth offset tried by ``--shift``

The first two need no renderer and read ``golden/animal_behaviors.trace
.json`` (a donkey, a retriever, a poodle and a person).  The probe needs
Blender (the ``bpy`` module or a ``blender`` program) and is skipped
without it.  Nothing is written into the repository.
"""
import copy
import importlib.util
import json
import math
import subprocess
import sys

import pytest

import trace_tools as tt
from trace_replay import Replay

TOOLS = tt.REPO / "library" / "blender" / "review-11a"
GOLDEN = tt.GOLDEN_DIR / "animal_behaviors.trace.json"


def _load(name):
    spec = importlib.util.spec_from_file_location(f"review11a_{name}",
                                                  TOOLS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


measure = _load("measure")
compare_traces = _load("compare_traces")


def _measured(tmp_path, trace_path, animal, *more):
    out = tmp_path / f"{animal}.json"
    measure.main([str(trace_path), animal, str(out), *more])
    return json.loads(out.read_text())


# ── the geometry ─────────────────────────────────────────────────────────
def test_segments_boxes_and_ranges():
    assert measure.seg_seg((0, 0), (2, 2), (0, 2), (2, 0)) == 0.0   # cross
    assert measure.seg_seg((0, 0), (2, 0), (0, 1), (2, 1)) == pytest.approx(1)
    assert measure.seg_seg((0, 0), (1, 0), (3, 0), (4, 0)) == pytest.approx(2)
    assert measure.seg_point((0, 0), (2, 0), (1, 3)) == pytest.approx(3)
    assert measure.seg_point((0, 0), (2, 0), (5, 4)) == pytest.approx(5)
    box = [0.0, 0.0, 2.0, 1.0]                      # center, width, height
    assert measure.box_point(box, (0.5, 0.2)) == 0.0
    assert measure.box_point(box, (4.0, 4.5)) == pytest.approx(5.0)
    assert measure.box_disc(box, (1.5, 0.0), 0.6)
    assert not measure.box_disc(box, (1.5, 0.0), 0.4)
    assert measure.box_seg(box, (-3, 0), (3, 0))            # through it
    assert measure.box_seg(box, (-3, 0.7), (3, 0.7), 0.25)  # within 0.25
    assert not measure.box_seg(box, (-3, 0.9), (3, 0.9), 0.25)
    assert measure.ranges([5, 1, 2, 3, 9, 8]) == [[1, 3], [5, 5], [8, 9]]


# ── an animal in a trace ─────────────────────────────────────────────────
def test_trots_are_found_from_the_motion(tmp_path):
    """The donkey's two trots, found without reading the steps: the
    frames on which her body travels along the floor."""
    T = json.loads(GOLDEN.read_text())
    r = Replay(T)
    d = _measured(tmp_path, GOLDEN, "jenny")
    assert d["shown"] == [[16, 279]]
    trots = [t[1:] for t in d["trots"]]
    assert len(trots) == 2
    for a, b in trots:
        xs = [r.joints("jenny", f)["spine_mid"][0]
              for f in range(a - 1, b + 1)]
        assert all(abs(x1 - x0) > 1e-4 for x0, x1 in zip(xs, xs[1:]))
    travelling = {f for a, b in trots for f in range(a, b + 1)}
    for f in range(17, 280):
        if f not in travelling:
            x0 = r.joints("jenny", f - 1)["spine_mid"][0]
            x1 = r.joints("jenny", f)["spine_mid"][0]
            # a single frame of travel is a pose change, not a trot
            assert abs(x1 - x0) <= 1e-4 or f in sum(
                (list(range(a, b + 1)) for a, b in d["moves"]["morph"]), [])


def test_bone_lengths_are_against_the_standing_build(tmp_path):
    """A ratio is the drawn length over the length in the build's
    standing pose at the animal's size, worked out here again."""
    T = json.loads(GOLDEN.read_text())
    r = Replay(T)
    d = _measured(tmp_path, GOLDEN, "jenny")
    rest = measure.standing_pose(T, "jenny", r, 16)
    lo, f_lo, hi, f_hi = d["lengths"]["trot"]["bones"]["fl_knee-fl_paw"]
    L = math.dist(rest["fl_knee"], rest["fl_paw"])
    for ratio, f in ((lo, f_lo), (hi, f_hi)):
        J = r.joints("jenny", f)
        assert math.dist(J["fl_knee"], J["fl_paw"]) / L == \
            pytest.approx(ratio, abs=6e-4)
    # standing still, in the pose the build is made in, nothing stretches
    f = d["moves"]["hold"][0][0]
    J = r.joints("jenny", f)
    for a, b in (("fl_hip", "fl_knee"), ("rl_knee", "rl_paw"),
                 ("spine_front", "spine_rear")):
        assert math.dist(J[a], J[b]) / math.dist(rest[a], rest[b]) == \
            pytest.approx(1.0, abs=0.01)
    assert d["lengths"]["trot"]["min"] < 1.0 < d["lengths"]["trot"]["max"]


def test_paws_slide_in_todays_trot(tmp_path):
    """The baseline 11d starts from: in the four-pose trot no paw is ever
    planted.  Each stays on the floor through the trot and slides along
    it, by more than 0.1 units between two frames at its worst."""
    d = _measured(tmp_path, GOLDEN, "jenny")
    assert d["feet"]
    for row in d["feet"]:
        assert row["travel"] > 0.3
        assert row["worst_step_slide"] > 0.1
        assert all(n > 0 for n in row["planted_frames"].values())


def test_a_bubble_over_the_head_is_reported_and_a_raised_one_is_not(tmp_path):
    T = json.loads(GOLDEN.read_text())
    d = _measured(tmp_path, GOLDEN, "jenny")
    lines = {b["id"]: b for b in d["bubbles"]}
    assert lines, "the donkey has a line in this trace"
    bid, row = next(iter(lines.items()))
    assert row["overlaps"]["box:head"]["depth"] > 0
    raised = copy.deepcopy(T)
    for b in raised["bubbles"]:
        if b["id"] == bid:
            b["initial"][1] += 1.0
            for m in b.get("moves") or []:
                m["from"][1] += 1.0
                m["to"][1] += 1.0
    p = tmp_path / "raised.trace.json"
    p.write_text(json.dumps(raised))
    d2 = _measured(tmp_path, p, "jenny")
    row2 = next(b for b in d2["bubbles"] if b["id"] == bid)
    assert row2["overlaps"] == {}
    assert row2["frames"] == row["frames"]


def test_a_persons_legs_through_the_animal(tmp_path):
    """Alice's leg line passes through the donkey's drawn body on the
    frames reported, and on no frame of a range does it stay clear."""
    T = json.loads(GOLDEN.read_text())
    r = Replay(T)
    d = _measured(tmp_path, GOLDEN, "jenny")
    row = d["legs_people"]["alice"]
    assert row["frames"] == sum(b - a + 1 for a, b in row["ranges"]) > 0
    f = row["closest"][1]
    A = r.animal_points("jenny", f)
    P = r.joints("alice", f)
    half = A["_sizes"]["body"] / 2
    d_min = min(measure.seg_seg(P[s + u], P[s + v], tuple(A["body_rear"]),
                                tuple(A["body_front"])) - half
                for s in "lr" for u, v in (("hip", "knee"), ("knee", "ankle")))
    assert d_min < 0
    assert row["closest"][0] <= round(d_min, 3) + 1e-9


def test_only_an_animal_build_is_measured(tmp_path):
    with pytest.raises(SystemExit, match="not an animal build"):
        measure.main([str(GOLDEN), "alice", str(tmp_path / "x.json")])


@pytest.mark.parametrize("scene, animal, more", [
    ("abe-isaac_scene3", "shepard", ()),
    ("abe-isaac_scene6", "shepard", ()),
    ("balak-balaam_scene1", "donkey", ("--rider", "balaam")),
])
def test_the_stored_measurements_come_from_the_stored_traces(
        tmp_path, scene, animal, more):
    """The 11a report's numbers: each file under ``measurements`` is what
    ``measure.py`` gives for the baseline trace stored beside it."""
    stored = json.loads((TOOLS / "measurements" / f"{scene}.json").read_text())
    again = _measured(tmp_path, TOOLS / "traces" / f"{scene}.trace.json.gz",
                      animal, *more)
    assert again == stored


# ── two recordings ───────────────────────────────────────────────────────
def test_compare_traces_finds_what_moved(tmp_path):
    same = compare_traces.compare(GOLDEN, GOLDEN)
    assert same["figures"] == {} and same["camera"]["same"]
    assert same["bubbles_moved"] == []
    T = json.loads(GOLDEN.read_text())
    # move the donkey's head on every piece that ends on it, and a bubble
    n = 0
    for piece in T["tracks"]["jenny"]:
        for key in ("to", "target"):
            if isinstance(piece.get(key), dict) and "head" in piece[key]:
                piece[key]["head"][1] += 0.3
                n += 1
    assert n
    T["bubbles"][0]["initial"][0] += 0.5
    p = tmp_path / "moved.trace.json"
    p.write_text(json.dumps(T))
    diff = compare_traces.compare(GOLDEN, p)
    assert set(diff["figures"]) == {"jenny"}
    assert diff["figures"]["jenny"]["worst"][2] == "head"
    assert diff["figures"]["jenny"]["worst"][0] == pytest.approx(0.3, abs=1e-3)
    assert [b["id"] for b in diff["bubbles_moved"]] == [T["bubbles"][0]["id"]]


# ── a built scene (Blender) ──────────────────────────────────────────────
def test_overlap_probe_convex_overlap():
    """The probe's own outline and overlap, without Blender's help."""
    src = (TOOLS / "overlap_probe.py").read_text()
    ns = {}
    start, end = src.index("def hull("), src.index("def owner_of(")
    exec(src[start:end], ns)                       # the two pure functions
    sq = ns["hull"]([(0, 0), (2, 0), (2, 2), (0, 2), (1, 1), (2, 2)])
    assert len(sq) == 4
    other = ns["hull"]([(1, 1), (3, 1), (3, 3), (1, 3)])
    assert ns["overlap_area"](sq, other) == pytest.approx(1.0)
    far = ns["hull"]([(5, 5), (6, 5), (6, 6), (5, 6)])
    assert ns["overlap_area"](sq, far) == 0.0
    tri = ns["hull"]([(0, 0), (4, 0), (0, 4)])
    assert ns["overlap_area"](sq, tri) == pytest.approx(4.0)   # all of sq
    assert ns["overlap_area"](sq, [(0, 0), (1, 1)]) == 0.0


def test_overlap_probe_and_a_depth_offset(tmp_path):
    """Built by default, the donkey and Alice share the plane y = 0 and
    their meshes cross where her legs pass through its body.  Moved 1.5
    toward the camera for the run, nothing of the donkey meets her in 3D
    any more, and their outlines still overlap from the camera."""
    import test_blender_build as tb
    blend = tmp_path / "animals.blend"
    cmd = tb._run(tt.REPO / "trace2blender.py", GOLDEN, blend)
    if cmd is None:
        pytest.skip("Blender is not available")
    subprocess.run(cmd, check=True, capture_output=True, cwd=tmp_path)
    d = _measured(tmp_path, GOLDEN, "jenny")
    a, b = d["legs_people"]["alice"]["ranges"][0]
    frames = f"{1 + 2 * a}-{1 + 2 * b}"            # PAM f is Blender 1 + 2f

    def probe(name, *more):
        out = tmp_path / name
        run = tb._run(TOOLS / "overlap_probe.py", blend, "jenny", out,
                      "--frames", frames, *more)
        subprocess.run(run, check=True, capture_output=True, cwd=tmp_path)
        return json.loads(out.read_text())

    flat = probe("flat.json")
    assert flat["others"]["alice"]["world"]["frames"] > 0
    assert flat["others"]["alice"]["projected"]["frames"] > 0
    lane = probe("lane.json", "--shift", "jenny=-1.5")
    assert "world" not in lane["others"].get("alice", {})
    assert lane["others"]["alice"]["projected"]["frames"] > 0
    assert lane["shift"] == {"jenny": -1.5}
