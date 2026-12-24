"""11b.1 contract, failure cases and reopen checks."""
import gzip
import json
import subprocess
import sys

import numpy as np
import pytest

from library.blender.quadruped import contract as c
from trace_replay import Replay


@pytest.mark.parametrize("asset", c.BUILDS)
def test_contract(asset):
    m = c.load(asset)
    assert m["asset"] == asset and m["build"] == c.BUILDS[asset]
    assert set(m["traced"]).isdisjoint(m["inferred"])
    assert set(m["rest"]) == set(m["traced"]) | set(m["inferred"])
    for i,b in enumerate(m["bones"]):
        assert -1 <= b["parent"] < i
        axes = np.array(b["axes"])
        assert np.allclose(axes @ axes.T, np.eye(3))
        assert np.linalg.det(axes) == pytest.approx(1.)
        a, end = (np.array(m["rest"][b[k]]) for k in ("start","end"))
        assert np.allclose(a + b["length"]*axes[1], end)
    assert set(m["contacts"]) == {leg+"_paw" for leg in c.LEGS}


def test_rebuild_from_pam():
    pytest.importorskip("manim")
    from pam.poses import POSES
    for asset, build in c.BUILDS.items():
        assert c.manifest(asset, POSES[c.sh.build(build)["standing"]]) == c.load(asset)


@pytest.mark.parametrize("fault", ["joint","duplicate","socket","nan","version"])
def test_corrupt_manifest(fault):
    m = c.load("donkey")
    if fault == "joint":
        del m["rest"]["neck"]
    elif fault == "duplicate":
        m["bones"][1]["id"] = m["bones"][0]["id"]
    elif fault == "socket":
        del m["sockets"]["saddle"]
    elif fault == "nan":
        m["bones"][0]["length"] = float("nan")
    else:
        m["version"] += 1
    with pytest.raises(ValueError):
        c.validate(m)


@pytest.mark.parametrize("scene,name", [
    ("abe-isaac_scene3","shepard"), ("abe-isaac_scene6_staged","shepard"),
    ("balak-balaam_scene1_staged","donkey")])
def test_native_samples(scene, name):
    path = c.HERE.parent/"review-11a/traces"/(scene+".trace.json.gz")
    r = Replay(json.loads(gzip.decompress(path.read_bytes())))
    info = r.T["cast"][name]
    animal = info["animal"]
    assert animal["build"] == c.BUILDS[name]
    visible = 0
    for f in range(r.frames):
        if r.figure_opacity(name,f) <= .01:
            continue
        visible += 1
        face = r.face(name, f)
        j = r.joints(name, f)
        k = face.get("k", animal["size"])
        p = c.solve(animal["build"], j, face.get("facing",animal["facing"]),
                    k, face, info["head_radius"])
        for _,a,b,_ in c.topology():
            assert np.linalg.norm((p[a]-p[b])[[0,2]]) > 1e-8
        parts = r.animal_points(name, f)
        for anchor in ("mouth","back","nose","withers"):
            assert np.linalg.norm(p["socket."+anchor][[0,2]]-parts[anchor]) < .005
    assert visible == {"abe-isaac_scene3":897, "abe-isaac_scene6_staged":1553,
                       "balak-balaam_scene1_staged":800}[scene]


def test_bad_weights():
    pytest.importorskip("bpy")
    from library.blender.quadruped.rig import validate_weights
    for w in ([], [{}], [{"x":.8}], [{"no":1}], [{"x":float("nan")}],
              [{"x":-.5,"y":1.5}]):
        with pytest.raises(ValueError):
            validate_weights(w, 1, {"x","y"})


@pytest.mark.parametrize("drop", [0, .12])
def test_reopen(tmp_path, drop):
    pytest.importorskip("bpy")
    subprocess.run([sys.executable, "-m", "library.blender.quadruped.study",
                    str(tmp_path/"check.blend"), str(drop)], cwd=c.LIB.parent, check=True)


@pytest.mark.parametrize("asset", c.BUILDS)
def test_reach_envelope(asset):
    """Rotate complete leg chains about their roots, including inferred heels."""
    m = c.load(asset)
    rest = {n:np.array(m["rest"][n])[[0,2]] for n in m["traced"]}
    reach = min(contact["reach"] for contact in m["contacts"].values())
    assert m["stride_at_20_deg"] == pytest.approx(4*reach*np.sin(np.radians(20)))
    for angle in (-20, 0, 20):
        j = dict(rest)
        for leg in c.LEGS:
            hip,knee,paw = c.DOG["chains"][leg+"_paw"]["joints"]
            theta = np.radians(angle)
            direction = np.array([np.sin(theta), -np.cos(theta)])
            j[knee] = j[hip]+direction*np.linalg.norm(rest[knee]-rest[hip])
            j[paw] = j[knee]+direction*np.linalg.norm(rest[paw]-rest[knee])
        p = c.solve(m["build"], j, "right", 1)
        for b in m["bones"]:
            if b["id"][:2] in c.LEGS:
                length = np.linalg.norm(p[b["start"]]-p[b["end"]])
                assert abs(length/b["length"]-1) < .005

def test_build_change_explains_recovery(monkeypatch):
    m = c.load("donkey")
    original = c.sh.build

    def recolored(name):
        build = original(name)
        return dict(build, colors={**build["colors"], "coat": "#8a8f99"})

    monkeypatch.setattr(c.sh, "build", recolored)
    with pytest.raises(ValueError, match=r"donkey/rig.json.*materials.*quadrupeds.json.*python .*contract.py"):
        c.validate(m)


def test_drop_preserves_all_traced_targets():
    m = c.load("shepard")
    j = {n: np.array(m["rest"][n])[[0,2]] for n in m["traced"]}
    for drop in (-.01, float("nan"), float("inf")):
        with pytest.raises(ValueError, match="support_drop"):
            c.solve("sheepdog", j, "left", .65, support_drop=drop)
    a = c.solve("sheepdog", j, "right", 1)
    b = c.solve("sheepdog", j, "right", 1, support_drop=.12)
    for n in a:
        delta = -.12 if n.endswith(("_sole","_toe")) else 0
        np.testing.assert_allclose(b[n]-a[n], [0,0,delta])
