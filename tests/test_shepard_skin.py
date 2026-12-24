"""Review A. Evaluate the skin in Blender, including the imported fade."""

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from library.blender.quadruped import contract, importer, rig, study
from library.blender.shepard.skin import NOSES, dress
from trace2blender import fade_objects, key_visibility


def coords(mesh):
    values = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", values)
    return values.reshape(-1, 3)


def test_reopened_shepard(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    m = contract.load("shepard")
    arm = rig.create(m, "rex", sc.collection)
    proxy = rig.proxy(arm, m, 0.12)
    importer.node_materials(bpy, proxy)
    fade_objects(bpy, [proxy], [{"from": 0, "to": 1, "t0": 0, "t1": 1}], 4, "test")
    cases = list(study.samples(m, 0.12))
    for frame, (_, k, pose) in enumerate(cases, 1):
        rig.key(arm, m, pose, k, frame)
    rig.finish(arm)
    key_visibility([arm, proxy], [(0, True), (2, False)], 4)
    skin = dress(arm)
    assert skin == proxy
    assert len(skin.modifiers) == 1
    assert not skin.data.validate()
    path = str(tmp_path / "rex.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    arm, skin = sc.objects["rex"], sc.objects["rex.proxy"]
    assert len(arm.pose.bones) == len(m["bones"])
    observed = {}
    for f in [*range(1, 9), 9, 4, 1, 8, 5]:
        sc.frame_set(f)
        assert skin.hide_render == arm.hide_render == (f == 9)
        assert skin.hide_viewport == arm.hide_viewport == (f == 9)
        if f == 9:
            continue
        for slot in skin.material_slots:
            mix = slot.material.node_tree.nodes["fade"]
            assert mix.inputs[0].default_value == pytest.approx(min(1, (f - 1) / 4))
        points = coords(skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
        assert np.isfinite(points).all()
        if f in observed:
            assert np.max(np.abs(points - observed[f])) < 0.0001
        observed[f] = points
        joints, k, _ = cases[f - 1]
        assert points[:, 2].min() >= min(joints[name][1] for name in m["contacts"]) - 0.12001
        for name, index in skin["sole_indices"].items():
            patch = points[index : index + 4]
            x, z = joints[name][:2]
            assert patch.mean(axis=0) == pytest.approx(
                (x, (-0.1 if name[1] == "l" else 0.1) * k + (-0.85 if f > 4 else 0), z - 0.12),
                abs=2e-5,
            )
            assert np.ptp(patch[:, 2]) < 2e-5


def test_nose_options_keep_the_cranium():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = contract.load("shepard")
    versions = []
    for name in NOSES:
        arm = rig.create(m, name, bpy.context.scene.collection)
        rig.proxy(arm, m)
        mesh = dress(arm, name).data
        versions.append(coords(mesh))
        fixed = [
            v
            for poly in mesh.polygons
            if mesh.materials[poly.material_index].name.startswith(
                ("Shepard.coat", "Shepard.eye", "Shepard.ear")
            )
            for v in poly.vertices
        ]
    a, b = versions
    assert np.array_equal(a[fixed], b[fixed])
    assert 0.04 < b[:, 0].max() - a[:, 0].max() < 0.05


def test_low_poses_at_scene_six_drop():
    import gzip
    import json

    from trace_replay import Replay

    path = contract.HERE.parent / "review-11a-names/traces/abe-isaac_scene6_names.trace.json.gz"
    replay = Replay(json.loads(gzip.decompress(path.read_bytes())))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    m = contract.load("shepard")
    arm = rig.create(m, "dog", sc.collection)
    rig.proxy(arm, m, 0.104)
    skin = dress(arm)
    for frame in [22, 300, 365, 370, 449, 880]:
        face = replay.face("shepard", frame)
        joints = replay.joints("shepard", frame)
        pose = contract.solve(
            m["build"], joints, face.get("facing", "left"), face["k"], face, support_drop=0.104
        )
        rig.key(arm, m, pose, face["k"], frame)
        sc.frame_set(frame)
        evaluated = skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
        coat = skin.data.shape_keys.key_blocks["resting_coat"]
        if frame in (22, 300):
            assert coat.value > 0.95
            # Compare the same rear section with and without the corrective.
            basis = skin.data.shape_keys.key_blocks["Basis"]
            pelvis = skin.vertex_groups["pelvis"].index
            pairs = [
                (a.co.z, b.co.z)
                for a, b, vertex in zip(basis.data, coat.data, skin.data.vertices)
                if -0.38 < a.co.x < -0.25 and any(g.group == pelvis for g in vertex.groups)
            ]
            before, after = np.array(pairs).T
            assert np.ptp(after) > 1.25 * np.ptp(before)
        elif frame in (449, 880):
            assert coat.value == 0
        floor = min(joints[name][1] for name in m["contacts"]) - 0.104
        assert coords(evaluated.data)[:, 2].min() == pytest.approx(floor, abs=0.005)


def test_gaze_holds_until_the_trace_changes(tmp_path):
    import gzip
    import json

    from library.blender.shepard.review import eyes
    from trace_replay import Replay

    source = contract.HERE.parent / "review-11a-names/traces/abe-isaac_scene6_names.trace.json.gz"
    trace = tmp_path / "scene6.json"
    trace.write_bytes(gzip.decompress(source.read_bytes()))
    replay = Replay(json.loads(trace.read_bytes()))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = 30
    sc.frame_end = 1800
    m = contract.load("shepard")
    arm = rig.create(m, "dog", sc.collection)
    proxy = rig.proxy(arm, m, 0.104)
    key_visibility([arm, proxy], [(0, True)], 30)
    eyes(sc, dress(arm), trace)
    path = str(tmp_path / "eyes.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    keys = sc.objects["dog.proxy"].data.shape_keys.key_blocks
    for b in (1761, 899, 900, 601, 1501, 1762):
        sc.frame_set(b)
        face = replay.face("shepard", (b - 1) // 2)
        x, z = face["look"]
        sign = 1 if face.get("facing", "left") == "right" else -1
        assert keys["look_x"].value == pytest.approx(x * sign)
        assert keys["look_z"].value == pytest.approx(z)
        assert keys["blink"].value == pytest.approx(face["blink"])


def test_ascent_study_keeps_segment_lengths_and_rear_pose():
    import gzip
    import json

    from library.blender.shepard.ascent import FRAME, reach
    from trace_replay import Replay

    path = contract.HERE.parent / "review-11a-names/traces/abe-isaac_scene3_names.trace.json.gz"
    replay = Replay(json.loads(gzip.decompress(path.read_bytes())))
    original = replay.joints("shepard", FRAME)
    assert original["fl_paw"][1] < replay.joints("shepard", FRAME + 1)["fl_paw"][1]
    k = replay.face("shepard", FRAME)["k"]
    pose = reach(original, k)
    for name, point in original.items():
        if name not in ("fl_knee", "fl_paw", "fr_knee", "fr_paw"):
            np.testing.assert_array_equal(pose[name], point[:2])
    for leg in ("fl", "fr"):
        assert pose[leg + "_paw"][1] - pose["r" + leg[1] + "_paw"][1] == pytest.approx(0.11 * k)
        for a, b in (("_hip", "_knee"), ("_knee", "_paw")):
            before = np.array(original[leg + a][:2]) - original[leg + b][:2]
            after = pose[leg + a] - pose[leg + b]
            assert np.linalg.norm(after) == pytest.approx(np.linalg.norm(before))
