"""Milestone 12c: one body that turns (library/blender/human/turning.py).

Pure Python on made-up poses, and Isaac's Scene 4, which has turns from and
to the front and an about-face.
"""
import json
import math
import sys

import numpy as np
import pytest

import trace_tools as tt
sys.path.insert(0, str(tt.REPO))
from library.blender.human import armature, pose, turning      # noqa: E402

FPS = 30
WIDE = 0.92 / 0.80


@pytest.fixture(scope="module")
def rest():
    return turning.rest_joints("broad", WIDE)


@pytest.fixture(scope="module")
def bones(rest):
    return armature.bones({k: tuple(v) for k, v in rest.items()})


def stand(rest, spread=1.0, dx=0.0):
    """The rest pose with its breadth drawn *spread* times as wide."""
    return {k: (v[0] * spread + dx, v[2]) for k, v in rest.items()}


def test_the_rest_pose_is_pams_front_view(rest):
    """As wide as PAM's front view, times the person's own breadth, and
    PAM's l on the left of the picture."""
    from pam.builds import get_build
    p = get_build("broad")["proportions"]
    assert rest["rshoulder"][0] == pytest.approx(p["shoulder_w"] * WIDE)
    assert rest["rhip"][0] == pytest.approx(p["hip_w"] * WIDE)
    assert rest["lshoulder"][0] == -rest["rshoulder"][0]
    assert all(v[1] == 0 for v in rest.values())


def test_yaw_of_a_front_view_and_of_both_profiles():
    for c, want in ((1.0, 0), (0.85, 0), (0.19, 90), (-0.19, -90)):
        yaw, about = turning.yaw_track([c] * 20, FPS)
        assert np.allclose(yaw, want) and not about.any()


@pytest.mark.parametrize("side", (1, -1))
def test_a_turn_goes_one_way_and_eases(side):
    """From the front to a profile, never past it or back; to the left the
    traced shoulders pass through each other on the way."""
    c = [1.0] * 10 + list(np.linspace(1.0, side * 0.19, 6)) \
        + [side * 0.19] * 10
    yaw, about = turning.yaw_track(c, FPS)
    d = np.diff(yaw) * side
    assert d.min() > -1e-9 and not about.any()
    assert yaw[0] == 0 and yaw[-1] == pytest.approx(90 * side)
    assert np.abs(d).max() < 40
    back, _ = turning.yaw_track(c[::-1], FPS)
    assert np.allclose(back[::-1], yaw)


def test_the_quickest_turn_pam_makes_is_not_a_jump():
    yaw, about = turning.yaw_track([1.0] * 9 + [0.41] + [-0.19] * 9, FPS)
    assert np.abs(np.diff(yaw)).max() < 30
    assert np.abs(np.diff(turning.switched(yaw, about))).max() == 90


def test_an_about_face_goes_round_by_the_front():
    c = [-0.19] * 9 + [0.0] + [0.19] * 9
    yaw, about = turning.yaw_track(c, FPS)
    assert yaw[9] == pytest.approx(0) and about[9] == pytest.approx(1)
    assert np.count_nonzero(about) == 1
    assert yaw[0] == -90 and yaw[-1] == 90
    assert set(turning.switched(yaw, about)) == {-90.0, 90.0}


def test_a_pose_held_between_two_views_is_not_a_turn():
    yaw, about = turning.yaw_track([0.19] * 30 + [0.5] * 60, FPS)
    assert not about.any() and 30 < yaw[60] < 70
    assert np.ptp(yaw[40:]) < 1e-9


@pytest.mark.parametrize("yaw", (0, 35, 90, -60, -90))
def test_joints_stay_where_they_are_drawn(rest, bones, yaw):
    c = max(math.cos(math.radians(yaw)), 0.19) * (1 if yaw >= 0 else -1)
    if abs(yaw) < 90:
        c = abs(c)
    J = stand(rest, c, 2.0)
    P, R = turning.solid(J, rest, bones, 1.0, yaw)
    for k, (x, z) in J.items():
        if k != "torso":
            assert P[k][0] == pytest.approx(x) and P[k][2] == pytest.approx(z)
    assert np.allclose(R.T @ R, np.eye(3)) and np.linalg.det(R) > 0


def test_the_near_side_is_the_one_pam_draws_near(rest, bones):
    """Facing right it is PAM's l, facing left its r (pam/wardrobe.py)."""
    P, R = turning.solid(stand(rest, 0.19), rest, bones, 1.0, 90)
    assert P["lshoulder"][1] < -0.8 and P["rshoulder"][1] > 0.8
    assert (R @ [0, -1, 0])[0] == pytest.approx(1)          # faces right
    P, R = turning.solid(stand(rest, -0.19), rest, bones, 1.0, -90)
    assert P["rshoulder"][1] < -0.8 and P["lshoulder"][1] > 0.8
    assert (R @ [0, -1, 0])[0] == pytest.approx(-1)


def test_a_body_keeps_its_breadth_in_an_about_face(rest, bones):
    P, _ = turning.solid(stand(rest, 0.0), rest, bones, 1.0, 0.0, 1.0)
    assert P["rshoulder"][0] - P["lshoulder"][0] == pytest.approx(
        2 * rest["rshoulder"][0])


def test_a_hand_over_the_chest_is_in_front_of_it(rest, bones):
    J = stand(rest)
    J["rwrist"], J["relbow"] = (0.2, 1.2), (1.2, 0.8)
    P, _ = turning.solid(J, rest, bones, 1.0, 0.0)
    assert P["rwrist"][1] < -turning.CHEST
    assert P["lwrist"][1] == pytest.approx(0, abs=0.35)


def test_a_hand_goes_to_what_it_holds(rest, bones):
    P, _ = turning.solid(stand(rest), rest, bones, 1.0, 0.0,
                         hands={"l": (-0.5, 1.0)})
    assert P["lwrist"][1] == pytest.approx(-0.5)


def test_bones_in_the_rest_pose_are_not_turned(rest, bones):
    P = {k: np.array(v) for k, v in rest.items()}
    P["pelvis"] = (P["lhip"] + P["rhip"]) / 2
    for M, _, lam in turning.frames_of(P, bones, np.eye(3)).values():
        assert np.allclose(M.T @ M, np.eye(3)) and np.linalg.det(M) > 0
        assert lam == pytest.approx(1)


def test_swing_is_the_smallest_rotation():
    a, b = np.array([0, 0, 1.0]), np.array([0.6, 0, 0.8])
    M = turning.swing(a, b)
    assert np.allclose(M @ a, b)
    assert (np.trace(M) - 1) / 2 == pytest.approx(0.8)
    assert np.allclose(turning.swing(a, -a) @ a, -a)


@pytest.fixture(scope="module")
def isaac(tmp_path_factory, rest, bones):
    """Isaac's Scene 4, solved on every Blender frame."""
    import trace2blender as t2b
    from trace_replay import Replay
    root = tt.copy_project(tmp_path_factory.mktemp("m12c") / "abe-isaac")
    path = root / "scene4.trace.json"
    tt.trace_script(root / "scene4.json", path, root)
    T = t2b.load_trace(str(path))
    frames = np.arange(1, int(T["duration"] * FPS) + 1)
    X = t2b.sample_character("isaac", T, t2b.load_rates(T), t2b.Options(),
                             frames)
    names = T["cast"]["isaac"]["joints"]
    s = 0.80
    J = [{j: x[k] for k, j in enumerate(names)} for x in X]
    c = [turning.breadth(pose.points(j), 2 * rest["rshoulder"][0] * s)
         for j in J]
    yaw, about = turning.yaw_track(c, FPS)
    R = Replay(json.loads(path.read_text()))
    on = [R.figure_opacity("isaac", i // 2) > 0.01 for i in range(len(X))]
    out = {}
    for i in np.flatnonzero(on):
        P, B = turning.solid(J[i], rest, bones, s, yaw[i], about[i])
        out[int(i)] = (J[i], P, turning.frames_of(P, bones, B, s), B)
    return out, yaw, about


def test_isaac_turns_on_the_trace(isaac):
    solved, yaw, about = isaac
    faces = np.flatnonzero(about)
    assert len(faces) == 1 and faces[0] % 2 == 1    # between two recorded
    assert {-90, 0, 90} <= {int(round(v)) for v in yaw}
    for i, (J, P, _, _) in solved.items():
        if about[i]:
            continue
        for k in armature.RIG["joints"]:
            if k != "torso":
                assert math.dist(P[k][[0, 2]], J[k]) < 1e-9, (i, k)


def test_isaacs_bones_keep_their_lengths(isaac):
    solved, _, _ = isaac
    n = {}
    for _, _, F, _ in solved.values():
        for k, (_, _, lam) in F.items():
            n[k] = n.get(k, 0) + pose.outside_band(lam)
    # the neck, which PAM shortens when he bows, and a few raised arms (his
    # right one, elbow out, is held up for 80 frames at 1.17)
    assert sum(v for k, v in n.items() if k != "neck-head") \
        < 0.09 * len(solved)
    assert n["pelvis-torso"] == n["torso-neck"] == 0


def test_nothing_that_shows_it_spins(isaac):
    """The trunk, the head, the hands and the limbs down to the elbow and
    the knee roll no more from one frame to the next than their own swing
    and the body's call for.  (The forearm and the shin are round, and PAM
    can fold them flat; a hand and a foot have bones of their own.)"""
    solved, yaw, _ = isaac

    def shown(i):
        F, R = solved[i][2], solved[i][3]
        out = {k: M for k, (M, _, _) in F.items()
               if not k.endswith(("wrist", "ankle"))}
        out.update({k + "hand": M for k, M in
                    turning.hands_of(F, R).items()})
        return out
    for i in solved:
        if i + 1 not in solved or abs(yaw[i + 1] - yaw[i]) > 1:
            continue
        after = shown(i + 1)
        lean = math.acos(min(1, max(-1, (np.trace(
            solved[i][3].T @ solved[i + 1][3]) - 1) / 2)))
        for k, M in shown(i).items():
            N = after[k]
            swung = math.acos(min(1, max(-1, float(M[:, 1] @ N[:, 1]))))
            back = turning.swing(M[:, 1], N[:, 1]) @ M
            roll = math.acos(min(1, max(-1, float(back[:, 2] @ N[:, 2]))))
            assert roll < math.radians(10) + 2 * (swung + lean), (i, k)


@pytest.mark.parametrize("bent", range(-120, 121, 15))
def test_a_bent_neck_does_not_turn_the_face_round(bent):
    """Isaac lies back and looks along his body (Scene 5): the head stays
    the way his shoulders are, however far the neck bends."""
    a = math.radians(bent)
    bones = {"neck-head": {"head": "neck", "tail": "head", "limb": False,
                           "length": 1.0}}
    P = {"neck": np.zeros(3),
         "head": np.array([0.0, -math.sin(a), math.cos(a)])}
    M = turning.frames_of(P, bones, np.eye(3))["neck-head"][0]
    assert abs(M[0, 0] + 1) < 1e-9          # as at rest (bent = 0)
