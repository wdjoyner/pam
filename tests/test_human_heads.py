"""Milestone 12d: the finished heads (library/blender/human/heads.py) and
their faces over a film (faces.py), without Blender."""
import json
import math
import sys

import numpy as np
import pytest

import trace_tools as tt
sys.path.insert(0, str(tt.REPO))
from library.blender.human import faces, heads      # noqa: E402

PEOPLE = sorted(p.stem for p in heads.PEOPLE.glob("*.json"))


@pytest.fixture(scope="module")
def shapes():
    return {n: heads.shape(heads.load(n)) for n in PEOPLE}


def part(m, color, key=None):
    """The points of one color, in the rest shape or a shape key."""
    ids = sorted({i for f, c in zip(m.faces, m.colors) if c == color
                  for i in f})
    moved = m.keys[key] if key else {}
    return np.array([moved.get(i, m.points[i]) for i in ids])


def test_everybody_in_the_two_films_has_a_head():
    assert {"abraham", "isaac", "nahor", "milcah", "balaam", "balak",
            "zophar", "kemuel", "angel", "guard", "peasant1", "peasant2",
            "peasant3"} == set(PEOPLE)


def test_the_choices_david_made():
    """Decision 2 of pam-milestone-12.tex."""
    look = {n: heads.load(n) for n in PEOPLE}
    for n in ("abraham", "balaam", "balak", "zophar"):
        assert look[n]["beard"], n
    for n in ("isaac", "guard", "kemuel", "angel"):
        assert not look[n]["beard"], n
    assert not look["zophar"]["hair"] and look["kemuel"]["hair"]["curls"]
    c = look["abraham"]["hair"]["color"].lstrip("#")
    rgb = [int(c[i:i + 2], 16) for i in (0, 2, 4)]
    assert max(rgb) - min(rgb) < 20 and 90 < np.mean(rgb) < 170     # gray


def test_a_word_that_is_not_known_is_an_error():
    with pytest.raises(ValueError, match="hat"):
        heads.complete({"hat": 1})
    with pytest.raises(ValueError, match="beard.*color2"):
        heads.complete({"beard": {"color2": 1}})


@pytest.mark.parametrize("name", PEOPLE)
def test_a_head_is_sound(shapes, name):
    m = shapes[name]
    P = np.array(m.points)
    assert np.isfinite(P).all() and np.abs(P).max() < 1.8
    assert len(m.faces) == len(m.colors)
    assert max(max(f) for f in m.faces) < len(P)
    # the same on both sides of the face, but for the light in the eyes
    skin = part(m, "skin")
    assert skin[:, 0].max() == pytest.approx(-skin[:, 0].min(), abs=0.02)
    # eyes, nose and mouth in front
    for color in ("white", "iris", "pupil", "mouth", "lip"):
        assert part(m, color)[:, 1].mean() < -0.4, color


@pytest.mark.parametrize("name", [n for n in PEOPLE if n != "zophar"])
def test_hair_covers_the_back_of_the_head(shapes, name):
    """Every way one looks at the back above the nape, hair is outside the
    skin."""
    look = heads.load(name)
    S, m = heads.Skull(look), shapes[name]
    H = part(m, "hair")
    H = H / np.linalg.norm(H, axis=1)[:, None], np.linalg.norm(H, axis=1)
    for theta in (15, 45, 75, 95):
        for phi in range(125, 236, 10):
            p, _ = S.at(theta, phi)
            r = float(np.linalg.norm(p))
            near = np.argsort(-(H[0] @ (p / r)))[:4]
            assert H[1][near].max() > r + 0.01, (theta, phi)


@pytest.mark.parametrize("key", (None, "half", "blink"))
def test_lids_stay_outside_the_eye(key):
    """Open, half shut and shut: a lid's outer face is never inside the
    ball, and shut lids meet."""
    for s in (-1, 1):
        c = np.array([s * 0.3, -0.6, 0.1])
        up = {None: 28, "half": 6, "blink": -24}[key]
        low = {None: -34, "half": -31, "blink": -28}[key]
        for which, e in (("up", up), ("low", low)):
            P = heads._lid(c, s, which, e)
            P = P[:18] if which == "up" else P[:18]
            assert np.linalg.norm(P - c, axis=-1).min() > heads.EYE_R * 1.02
        if key == "blink":
            assert up - low < 6


def test_the_iris_stays_on_the_eye_as_it_turns(shapes):
    m = shapes["isaac"]
    ids = sorted({i for f, c in zip(m.faces, m.colors) if c == "iris"
                  for i in f})
    rest = np.array([m.points[i] for i in ids])
    white = part(m, "white")
    for g in np.linspace(-heads.LOOK, heads.LOOK, 21):
        P = rest.copy()
        for k, v in heads.gaze_keys(g).items():
            P += v * (np.array([m.keys[k][i] for i in ids]) - rest)
        for s in (-1, 1):
            c = np.array([s * heads.EYE[0], 0, heads.EYE[1]])
            ball = white[np.sign(white[:, 0]) == s]
            c[1] = (ball[:, 1].min() + ball[:, 1].max()) / 2
            Q = P[np.sign(P[:, 0]) == s]
            r = np.linalg.norm(Q - c, axis=1)
            assert r.min() > heads.EYE_R * 0.995, g


def test_gaze_goes_the_way_it_says(shapes):
    m = shapes["balaam"]
    rest = part(m, "pupil")[:, 0].mean()
    assert part(m, "pupil", "right_b")[:, 0].mean() > rest + 0.03
    assert part(m, "pupil", "left_b")[:, 0].mean() < rest - 0.03
    assert set(heads.gaze_keys(0).values()) == {0.0}


def test_the_mouth_opens_and_the_beard_goes_with_it(shapes):
    m = shapes["abraham"]
    shut, wide = part(m, "mouth"), part(m, "mouth", "open")
    assert np.ptp(wide[:, 2]) > 5 * np.ptp(shut[:, 2])
    assert part(m, "beard", "open")[:, 2].min() \
        < part(m, "beard")[:, 2].min() - 0.05
    # the brow and the hair do not
    assert not any(i in m.keys["open"] for f, c in zip(m.faces, m.colors)
                   if c in ("hair", "brow") for i in f)


def test_faces_are_the_same_every_time_and_differ_by_person():
    a = faces.blinks("isaac", 3000, 30)
    assert a == faces.blinks("isaac", 3000, 30)
    assert a[:20] == faces.blinks("isaac", 2000, 30)[:20]
    assert a != faces.blinks("abraham", 3000, 30)
    starts = [f for f, k, _ in a if k == "blink"]
    gaps = np.diff(starts) / 30
    assert gaps.min() > 2 and gaps.max() < 6


def test_a_face_over_a_film():
    yaw = np.array([0.0] * 50 + [90.0] * 50 + [-90.0] * 50)
    v = faces.values("isaac", yaw, [(1.0, 0.0), (1.5, 0.8), (2.0, 0.0)], 30)
    assert v["open"][45] == pytest.approx(0.8)
    assert v["open"][0] == v["open"][149] == 0
    # in profile the eyes come toward us: to the picture's left of his own
    # axes when he faces right
    assert v["left_b"][75] > 0.4 and v["right_b"][75] == 0
    assert v["right_b"][125] > 0.4 and v["left_a"][10] == 0
    assert not ((v["half"] > 0) & (v["blink"] > 0)).any()


def test_a_person_file_is_plain():
    for n in PEOPLE:
        raw = json.loads((heads.PEOPLE / f"{n}.json").read_text())
        assert raw["person"] == n and set(raw) - {"body"} == {"person",
                                                           "head"}
        assert math.isfinite(heads.load(n)["size"])
