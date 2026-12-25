"""Milestone 11e, trace2blender.py --quadruped-skins: the finished Shepard
and donkey in an ordinary build."""

import json

import pytest

import trace2blender as t2b
from library.blender.quadruped import importer
from test_quadruped_importer import QUAD, _blender, _stats, traced  # noqa: F401
from test_quadruped_importer import tt

SKIP = "rex,pup,jenny,jack,prop.meter,socket.meter"
ANIMALS = [("rex", "shepard"), ("jenny", "donkey")]


def test_which_animals_are_dressed():
    assert importer.skin_names(ANIMALS, None) == []
    assert importer.skin_names(ANIMALS, "auto") == ANIMALS
    assert importer.skin_names(ANIMALS, "jenny") == ANIMALS[1:]
    with pytest.raises(ValueError, match="ann is not one of the animals"):
        importer.skin_names(ANIMALS, "jenny,ann")


def test_the_option_is_off_and_needs_the_rigs(monkeypatch):
    assert t2b.Options().quadruped_skins is None
    opt = t2b.parse_args(["trace2blender.py", "x.json", "--quadrupeds", "auto", "--quadruped-skins", "auto"])[2]
    assert opt.quadruped_skins == "auto"
    with pytest.raises(SystemExit, match="needs --quadrupeds"):
        t2b.parse_args(["trace2blender.py", "x.json", "--quadruped-skins", "auto"])


@pytest.fixture(scope="module")
def built(traced, tmp_path_factory):  # noqa: F811
    work = tmp_path_factory.mktemp("m11e_blend")
    out = {}
    for key, args in (
        ("proxy", []),
        ("skins", ["--quadruped-skins", "auto"]),
        ("one", ["--quadruped-skins", "jack"]),
    ):
        blend = work / f"{key}.blend"
        log = _blender(
            tt.REPO / "trace2blender.py", traced[0], blend, "--quadrupeds", "auto", *args, cwd=work
        )
        out[key] = (blend, _stats(log))
    return out


def test_only_the_named_animals_wear_skins(built):
    animals = ("rex", "pup", "jenny", "jack")
    dressed = {k: [n for n in animals if "skin" in built[k][1][n]] for k in built}
    assert dressed == {"proxy": [], "skins": list(animals), "one": ["jack"]}
    bpy = pytest.importorskip("bpy")
    for key, names in dressed.items():
        bpy.ops.wm.open_mainfile(filepath=str(built[key][0]))
        for n in animals:
            obj = bpy.data.objects[n + ".quad.proxy"]
            assert ("shepard_skin" in obj or "donkey_skin" in obj) == (n in names)


def test_dressed_animals_pass_the_import_checks(built, traced, tmp_path):  # noqa: F811
    report = tmp_path / "verify.json"
    _blender(
        QUAD / "verify_import.py", built["skins"][0], traced[0], "--step", "4", "--json", report,
        module="library.blender.quadruped.verify_import",
    )  # fmt: skip
    assert json.loads(report.read_text())["failed"] == []


def test_the_meter_stands_on_a_finished_head(built, traced):  # noqa: F811
    """It comes forward 0.3 and up 0.042, only on a dressed donkey."""
    assert "_on_head" not in built["proxy"][1] and "_on_head" not in built["one"][1]
    (tag,) = built["skins"][1]["_on_head"]
    bpy = pytest.importorskip("bpy")
    places = {}
    for key in ("proxy", "skins"):
        bpy.ops.wm.open_mainfile(filepath=str(built[key][0]))
        sc = bpy.context.scene
        rows = []
        for frame in range(1, sc.frame_end + 1, 40):
            sc.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            here = sc.objects[tag].evaluated_get(graph).matrix_world.translation
            rows.append(tuple(here))
        places[key] = rows
    moved = {
        tuple(round(b - a, 4) for a, b in zip(p, q))
        for p, q in zip(places["proxy"], places["skins"])
    }
    assert (0, -0.3, 0.042) in moved
    assert moved <= {(0, -0.3, 0.042), (0, 0, 0)}


def test_everything_else_is_where_it_was(built, tmp_path):
    seen = []
    for key in ("proxy", "skins"):
        out = tmp_path / f"{key}.json"
        _blender(QUAD / "scene_digest.py", built[key][0], "--skip", SKIP, "--json", out)
        seen.append(json.loads(out.read_text()))
    assert seen[0] == seen[1]


def test_both_donkeys_keep_their_sides_and_their_speech(built, traced):  # noqa: F811
    bpy = pytest.importorskip("bpy")
    from library.blender.donkey import check

    bpy.ops.wm.open_mainfile(filepath=str(built["skins"][0]))
    for name in ("jenny", "jack"):
        result = check.measure(bpy.context.scene, traced[1], step=5, name=name)
        assert result["worst"]["frames"] > 40
        assert set(result["failed"]) <= {"bubble"}  # the fixture stages no bubbles
