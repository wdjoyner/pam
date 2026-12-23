"""
Milestone 11a: the baseline measurement tools of
``library/blender/review-11a`` measure what they say they measure.

  measure.py         an animal in a trace: when it trots and when it
                     jumps, how its bones change length, how its paws
                     slide, whose legs pass through it, what covers its
                     head, where its own bubbles sit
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
    """The donkey's two trots, found without reading the steps.  Each is
    [first, last]: she is at rest on *first*, her body travels along the
    floor on every step after it up to *last*, and on no other step of
    the scene does it travel for three steps running."""
    T = json.loads(GOLDEN.read_text())
    r = Replay(T)
    d = _measured(tmp_path, GOLDEN, "jenny")
    assert d["shown"] == [[16, 279]]
    assert d["jumps"] == []
    trots = [t[1:] for t in d["trots"]]
    assert len(trots) == 2

    def x(f):
        return r.joints("jenny", f)["spine_mid"][0]

    inside = set()
    for a, b in trots:
        assert abs(x(a) - x(a - 1)) <= 1e-4          # still at rest on a
        assert all(abs(x(f) - x(f - 1)) > 1e-4 for f in range(a + 1, b + 1))
        assert b == 279 or abs(x(b + 1) - x(b)) <= 1e-4
        inside.update(range(a + 1, b + 1))
    run = 0
    for f in range(17, 280):
        run = run + 1 if f not in inside and abs(x(f) - x(f - 1)) > 1e-4 \
            else 0
        assert run < 3


def test_a_trot_counts_its_first_step(tmp_path):
    """Regression (review of #110): a trot's range used to start on the
    first frame the animal had already moved to, so its first step was
    left out of the travel and of every paw's slide.  Shepard's first
    trot in Abraham and Isaac Scene 3 starts from rest on frame 29 and
    moves 0.28 by frame 30; that step is counted."""
    path = TOOLS / "traces" / "abe-isaac_scene3.trace.json.gz"
    T = measure.load_trace(path)
    r = Replay(T)
    d = _measured(tmp_path, path, "shepard")
    row = d["feet"][0]
    a, b = row["frames"]
    assert [a, b] == d["trots"][0][1:] == [29, 64]
    J = {f: r.joints("shepard", f) for f in range(a - 1, b + 1)}

    def x(f):
        return J[f]["spine_mid"][0]

    assert x(a) == pytest.approx(x(a - 1), abs=1e-4)       # at rest on 29
    first = abs(x(a + 1) - x(a))
    assert first == pytest.approx(0.282, abs=2e-3)         # the first step
    assert row["steps"] == b - a == 35
    assert row["travel"] == pytest.approx(abs(x(b) - x(a)), abs=6e-4)
    assert row["travel"] == pytest.approx(
        abs(x(b) - x(a + 1)) + first, abs=6e-4)
    # one paw's slide, summed again from the frame the trot starts on
    slide = sum(abs(J[f]["fl_paw"][0] - J[f - 1]["fl_paw"][0])
                for f in range(a + 1, b + 1))
    assert row["slide_per_paw"]["fl_paw"] == pytest.approx(slide, abs=6e-4)
    assert row["planted_steps"]["fl_paw"] == 35
    without = sum(abs(J[f]["fl_paw"][0] - J[f - 1]["fl_paw"][0])
                  for f in range(a + 2, b + 1))
    assert slide - without > 0.1          # what the old range dropped


def test_a_deliberate_jump_is_not_a_trot(tmp_path):
    """Regression (review of #110): in Scene 3 Shepard leaps, written as
    two pose changes with dx and dy (frames 505 to 511: 3.0 across, 0.9
    up).  His body travels, so it was measured as a trot and its paws as
    sliding.  It is a jump: reported apart, with its travel and rise, in
    no trot and in no paw measurement.  The trot he lands in starts on
    the frame he lands on."""
    path = TOOLS / "traces" / "abe-isaac_scene3.trace.json.gz"
    T = measure.load_trace(path)
    r = Replay(T)
    d = _measured(tmp_path, path, "shepard")
    assert d["jumps"] == [{"frames": [505, 511], "travel": 3.0, "rise": 0.9}]
    assert d["moves"]["jump"] == [[506, 511]]
    paws = ("fl_paw", "fr_paw", "rl_paw", "rr_paw")

    def low(f):
        J = r.joints("shepard", f)
        return min(J[p][1] for p in paws)

    floor = low(505)
    assert low(511) == pytest.approx(floor, abs=1e-6)       # lands level
    assert all(low(f) > floor + 0.1 for f in range(506, 511))   # airborne
    for row in d["feet"]:
        a, b = row["frames"]
        assert b <= 505 or a >= 511
        assert all(low(f) == pytest.approx(floor, abs=0.01)
                   for f in range(a, b + 1))
    assert ["trot", 511, 520] in d["trots"]
    assert ["trot", 499, 504] in d["trots"]
    # the other two reference scenes have no jump
    for scene, animal in (("abe-isaac_scene6", "shepard"),
                          ("balak-balaam_scene1", "donkey")):
        stored = json.loads(
            (TOOLS / "measurements" / f"{scene}.json").read_text())
        assert stored["jumps"] == [] and stored["moves"]["jump"] == []


def test_classify_moves_on_made_up_motion():
    """The classifier alone.  x is the body along the floor, low the
    lowest paw's height; a step f is the move from frame f - 1 to f."""
    def run(x, low):
        shown = list(range(len(x)))
        moved = {f: x[f] != x[f - 1] or low[f] != low[f - 1]
                 for f in shown[1:]}
        kind, trots, jumps = measure.classify_moves(
            shown, dict(enumerate(x)), dict(enumerate(low)), moved)
        return "".join(kind[f][0] for f in shown), trots, jumps

    # at rest, five steps of trot, at rest: the trot starts on frame 3
    k, trots, jumps = run([0, 0, 0, 0, 1, 2, 3, 4, 5, 5, 5], [0] * 11)
    assert (k, trots, jumps) == ("hhhhttttthh", [[3, 8]], [])
    # a trot, a leap (up, up, down, down), a trot: three ranges that
    # share the take-off and the landing frame
    x = [0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 9]
    low = [0, 0, 0, 0, 0, .4, .8, .4, 0, 0, 0, 0]
    k, trots, jumps = run(x, low)
    assert k == "hhtttjjjjtth"
    assert trots == [[1, 4], [8, 10]] and jumps == [[4, 8]]
    # level at the top of a leap is still the leap
    low = [0, 0, 0, 0, 0, .5, .5, .5, 0, 0, 0, 0]
    assert run(x, low) == ("hhtttjjjjtth", [[1, 4], [8, 10]], [[4, 8]])
    # a jump onto a ledge, then a trot along it
    low = [0, 0, 0, 0, 0, .3, .6, .6, .6, .6, .6, .6]
    assert run(x, low) == ("hhtttjjtttth", [[1, 4], [6, 10]], [[4, 6]])
    # travel for one or two steps is a pose change that shifts the animal
    k, trots, jumps = run([0, 0, 1, 2, 2, 2], [0] * 6)
    assert (k, trots, jumps) == ("hhmmhh", [], [])
    # a pose change on the spot
    k, trots, jumps = run([0, 0, 0, 0], [0, 0, .2, .2])
    assert (k, trots, jumps) == ("hhmh", [], [])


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
        assert all(n == row["steps"] for n in row["planted_steps"].values())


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
    ("abe-isaac_scene6_staged", "shepard", ()),
    ("balak-balaam_scene1_staged", "donkey", ("--rider", "balaam")),
])
def test_the_stored_measurements_come_from_the_stored_traces(
        tmp_path, scene, animal, more):
    """The 11a report's numbers: each file under ``measurements`` is what
    ``measure.py`` gives for the baseline trace stored beside it."""
    stored = json.loads((TOOLS / "measurements" / f"{scene}.json").read_text())
    again = _measured(tmp_path, TOOLS / "traces" / f"{scene}.trace.json.gz",
                      animal, *more)
    assert again == stored


def test_every_reference_frame_has_its_record():
    """Each PNG under ``frames`` is listed in ``blender_frames.json`` or
    ``manim_frames.json`` with the digest of the file as stored.  A
    Blender record says how the frame was made: the trace it was built
    from (one of the three baselines), the frame, the size, the engine
    and samples, the color management, the camera and any depth shift;
    and each problem frame has the Blender frame before and after it."""
    import hashlib
    frames = TOOLS / "frames"
    blender = json.loads((frames / "blender_frames.json").read_text())
    manim = json.loads((frames / "manim_frames.json").read_text())
    base = json.loads((TOOLS / "baseline.json").read_text())
    traces = {v["trace_sha256"] for v in base["reference_scenes"].values()}
    assert {v["trace_sha256"] for k, v in base["staged_scenes"].items()
            if k != "about"}.isdisjoint(traces)
    pngs = sorted(frames.glob("*/*.png"))
    assert len(pngs) == len(blender["frames"]) + len(manim["frames"])
    for path in pngs:
        table = blender if "_blender_" in path.name else manim
        rec = table["frames"][path.name]
        assert rec["folder"] == path.parent.name
        assert rec["file_sha256"] == hashlib.sha256(
            path.read_bytes()).hexdigest(), path.name
    for name, rec in blender["frames"].items():
        assert rec["trace_sha256"] in traces
        assert rec["engine"] and rec["samples"] and rec["size"]
        assert rec["color"]["view_transform"] and "exposure" in rec["color"]
        assert rec["camera"]["type"] == "ORTHO"
        assert rec["camera"]["ortho_scale"] > 0
        assert len(rec["camera"]["location"]) == 3
        f = rec["blender_frame"]
        if rec["pam_frame"] is not None:
            assert f == 1 + 2 * rec["pam_frame"]
        else:
            a, b = rec["between_pam_frames"]
            assert b == a + 1 and f == 2 + 2 * a
        assert (rec["shift"] is not None) == (rec["folder"] == "study")
    for stem, f in (("abe3", 1225), ("abe6", 899), ("balak1", 483)):
        for g in (f - 1, f, f + 1):
            assert f"{stem}_blender_{g:04d}.png" in blender["frames"]


def test_the_staging_david_approved_is_in_the_staged_traces():
    """December 23, 2026 (decisions 3, 4 and 6 of the 11a report), as
    measured on the staged traces stored beside the originals.

    Abraham and Isaac Scene 6: Shepard holds left of the altar, so the
    log is over his head only while he trots past (it was 174 frames);
    the fitted shot from frame 157 is wider and holds him.  Balak and
    Balaam Scene 1: none of the donkey's four lines touches her head, an
    ear, her muzzle or the taxi meter (all four did), and nothing else
    in the scene moved."""
    m = TOOLS / "measurements"

    def load(name):
        return json.loads((m / f"{name}.json").read_text())

    was, now = load("abe-isaac_scene6"), load("abe-isaac_scene6_staged")
    assert was["props_at_head"]["barbell.log"]["frames"] == 174
    assert now["props_at_head"]["barbell.log"]["ranges"] == [[366, 371]]
    cut = {c["f0"]: c["to"] for c in now["camera"]["moves"]}
    old = {c["f0"]: c["to"] for c in was["camera"]["moves"]}
    assert cut[157][2] > old[157][2] and cut[157][0] > old[157][0]
    diff = load("abe-isaac_scene6_staged_vs_original")
    assert set(diff["figures"]) == {"shepard"}
    assert diff["frames"][0] == diff["frames"][1]

    was = load("balak-balaam_scene1")
    now = load("balak-balaam_scene1_staged")
    assert all(b["overlaps"] for b in was["bubbles"])
    assert len(now["bubbles"]) == 4
    assert all(b["overlaps"] == {} for b in now["bubbles"])
    diff = load("balak-balaam_scene1_staged_vs_original")
    assert diff["figures"] == {} and diff["camera"]["same"]
    assert [b["id"] for b in diff["bubbles_moved"]] == [1, 3, 5, 7]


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
    # the head alone: her legs pass through the body, not the head
    head = probe("head.json", "--parts", "head,ear_,muzzle")
    assert head["parts"] == ["head", "ear_", "muzzle"]
    assert head["others"].get("alice", {}).get("world", {}).get(
        "frames", 0) < flat["others"]["alice"]["world"]["frames"]
