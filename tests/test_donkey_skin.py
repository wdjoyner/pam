"""Milestone 11e. The finished donkey in Blender, and faults that must be caught."""

import gzip
import json

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from library.blender.donkey import check
from library.blender.donkey.skin import dress, sculpted
from library.blender.quadruped import contract, importer, rig, sculpt
from trace2blender import fade_objects, key_visibility
from trace_replay import Replay

LANE = -1.0
# Balak 1: standing, the first line and its edges, lying, glancing back, head down.
FRAMES = [100, *range(226, 259), 545, 640, 753]


@pytest.fixture(scope="module")
def trace():
    path = contract.HERE.parent / "review-11a-names/traces/balak-balaam_scene1_names.trace.json.gz"
    return json.loads(gzip.decompress(path.read_bytes()))


def poses(m, replay, frames, change=None):
    for f in frames:
        face = dict(replay.face("donkey", f))
        if change:
            face.update(change(f))
        yield (
            f,
            face["k"],
            contract.solve(
                m["build"],
                replay.joints("donkey", f),
                face.get("facing", "right"),
                face["k"],
                face,
                depth=LANE,
                support_drop=0.12,
            ),
        )


def scene(T, change=None):
    """A small film scene: the donkey, a card for the meter, the rider's joint."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps, sc.frame_start, sc.frame_end = 30, 1, 1656
    m, replay = contract.load("donkey"), Replay(T)
    arm = rig.create(m, "donkey.quad", sc.collection)
    rig.proxy(arm, m, 0.12)
    arm["pam_lane"] = LANE
    card = bpy.data.meshes.new("card")
    card.from_pydata(
        [(-0.17, 0, 0.0), (0.17, 0, 0.0), (0.17, 0, 0.22), (-0.17, 0, 0.22)], [], [(0, 1, 2, 3)]
    )
    meter = bpy.data.objects.new("prop.meter.1", card)
    ride = importer.riders(T, [("donkey", "donkey")])[0]
    joint = bpy.data.objects.new(f"{ride['who']}.{ride['joint']}", None)
    panel = bpy.data.meshes.new("panel")
    panel.from_pydata([(-1, 0, 1.2), (1, 0, 1.2), (1, 0, 1.6), (-1, 0, 1.6)], [], [(0, 1, 2, 3)])
    bubble = bpy.data.objects.new("bubble.1.box", panel)
    sc.camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    sc.camera.data.type, sc.camera.rotation_euler.x = "ORTHO", np.pi / 2
    for obj in (meter, joint, bubble, sc.camera):
        sc.collection.objects.link(obj)
    for f, k, p in poses(m, replay, FRAMES, change):
        b = 1 + 2 * f
        rig.key(arm, m, p, k, b)
        meter.location = p["socket.head_top"]
        joint.location = p["socket.saddle"] + [ride["offset"][0], 0, ride["offset"][1]]
        bubble.location = p["socket.head_top"] + [0, -2, 0]
        for obj in (meter, joint, bubble):
            obj.keyframe_insert("location", frame=b)
    rig.finish(arm)
    skin = dress(arm)
    sculpt.follow_eyes(sc, skin, replay, "donkey")
    return sc, skin


def failed(sc, T):
    return check.measure(sc, T, frames=[1 + 2 * f for f in FRAMES])["failed"]


def test_clean_scene_survives_reopening(trace, tmp_path):
    sc, skin = scene(trace)
    assert not skin.data.validate()
    path = str(tmp_path / "donkey.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    result = check.measure(bpy.context.scene, trace, frames=[1 + 2 * f for f in FRAMES])
    assert result["failed"] == []
    assert result["worst"]["frames"] == len(FRAMES)
    assert result["worst"]["metered"] == len(FRAMES)
    assert result["lines"][0][2:] == [24, 25]


def shift(skin, pick, delta):
    """Move rest vertices in every shape key, as a wrongly built mesh would have them."""
    for key in skin.data.shape_keys.key_blocks:
        for i in pick:
            key.data[i].co += rig.Vector(delta)


def bone_vertices(skin, name):
    group = skin.vertex_groups[name].index
    return [v.index for v in skin.data.vertices if any(g.group == group for g in v.groups)]


def lift_hoof(sc, skin):
    first = skin["sole_indices"]["fl_paw"]
    shift(skin, range(first, first + 4), (0, 0, 0.02))


def slide_hoof(sc, skin):
    first = skin["sole_indices"]["rr_paw"]
    shift(skin, range(first, first + 4), (0.02, 0, 0))


def sink_leg(sc, skin):
    shift(skin, bone_vertices(skin, "fr_heel")[:40], (0, 0, -0.3))


def tip_saddle(sc, skin):
    shift(skin, [skin["seat_top"]], (0, 0, 0.012))


def move_meter(sc, skin):
    sc.objects["prop.meter.1"].delta_location.y = -0.17


def lift_rider(sc, skin):
    joint = next(o for o in sc.objects if o.type == "EMPTY")
    joint.delta_location.z = 0.03


def cover_eye(sc, skin):
    sc.objects["bubble.1.box"].delta_location.z = -1.5


def freeze_eyes(sc, skin):
    skin.data.shape_keys.animation_data_clear()
    skin.data.shape_keys.key_blocks["look_x"].value = 0


@pytest.mark.parametrize(
    "fault, caught",
    [
        (lift_hoof, "sole"),
        (slide_hoof, "sole"),
        (sink_leg, "under"),
        (tip_saddle, "seat"),
        (move_meter, "meter"),
        (lift_rider, "rider"),
        (freeze_eyes, "gaze"),
        (cover_eye, "bubble"),
    ],
)
def test_a_fault_in_the_scene_is_caught(trace, fault, caught):
    sc, skin = scene(trace)
    fault(sc, skin)
    assert failed(sc, trace) == caught.split()


@pytest.mark.parametrize(
    "change, caught",
    [
        (lambda f: {"mouth_open": 0.0}, {"speech", "timing"}),
        (lambda f: {"mouth_open": 0.5} if f == 100 else {}, {"silent", "timing"}),
        # The last word hangs on past the end of its bubble.
        (lambda f: {"mouth_open": 0.4} if 255 <= f <= 257 else {}, {"silent", "timing"}),
    ],
    ids=["mute", "open in silence", "late ending"],
)
def test_a_wrong_jaw_is_caught(trace, change, caught):
    sc, _ = scene(trace, change)
    assert set(failed(sc, trace)) == caught


def test_facing_left_keeps_every_side(trace):
    """The same standing pose, mirrored in the picture: depth must not change."""
    m, replay = contract.load("donkey"), Replay(trace)
    joints, k = replay.joints("donkey", 100), replay.face("donkey", 100)["k"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    arm = rig.create(m, "donkey", sc.collection)
    rig.proxy(arm, m)
    mirrored = {n: (-p[0], p[1]) for n, p in joints.items()}
    for frame, (pose, facing) in enumerate([(joints, "right"), (mirrored, "left")], 1):
        rig.key(arm, m, contract.solve(m["build"], pose, facing, k, {}, depth=LANE), k, frame)
    rig.finish(arm)
    skin = dress(arm)
    keys = skin.data.shape_keys.key_blocks

    def points(frame):
        sc.frame_set(frame)
        dg = bpy.context.evaluated_depsgraph_get()
        return check.Skin.read(skin.evaluated_get(dg).data)

    for blink, look in ((0, 0), (1, 0), (0, -1)):
        keys["blink"].value, keys["look_x"].value = blink, look
        a, b = points(1), points(2)
        assert abs(a * [-1, 1, 1] - b).max() < 1e-4
    skin.data.shape_keys.driver_remove('key_blocks["facing_left"].value')
    keys["blink"].value = keys["look_x"].value = keys["facing_left"].value = 0
    assert abs(points(2)[:, 1] - points(1)[:, 1]).max() > 0.2  # the fault this prevents


def test_ears_turn_apart_from_each_other(trace):
    replay, m = Replay(trace), contract.load("donkey")
    angles = {}
    for ears in ([0, 0], [70, 0], [0, 70]):
        face = dict(replay.face("donkey", 100), ears=ears)
        p = contract.solve(m["build"], replay.joints("donkey", 100), "right", face["k"], face)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        arm = rig.create(m, "donkey", bpy.context.scene.collection)
        rig.proxy(arm, m)
        rig.key(arm, m, p, face["k"], 1)
        skin = dress(arm)
        points = check.Skin.read(
            skin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        )
        angles[tuple(ears)] = [points[bone_vertices(skin, e)] for e in ("ear_near", "ear_far")]
    rest, near, far = angles.values()
    assert abs(near[0] - rest[0]).max() > 0.3 and abs(near[1] - rest[1]).max() < 1e-5
    assert abs(far[1] - rest[1]).max() > 0.3 and abs(far[0] - rest[0]).max() < 1e-5


def test_skin_keeps_name_fade_and_visibility(trace):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    m = contract.load("donkey")
    arm = rig.create(m, "ass", sc.collection)
    proxy = rig.proxy(arm, m, 0.12)
    importer.node_materials(bpy, proxy)
    fade_objects(bpy, [proxy], [{"from": 0, "to": 1, "t0": 0, "t1": 1}], 4, "test")
    for f, k, p in poses(m, Replay(trace), FRAMES[:9]):
        rig.key(arm, m, p, k, FRAMES.index(f) + 1)
    rig.finish(arm)
    key_visibility([arm, proxy], [(0, True), (2, False)], 4)
    skin = dress(arm)
    assert skin == proxy and skin.name == "ass.proxy" and len(skin.modifiers) == 1
    for f in (9, 1, 5, 3):
        sc.frame_set(f)
        assert skin.hide_render == (f == 9)
        for slot in skin.material_slots:
            mix = slot.material.node_tree.nodes["fade"]
            assert mix.inputs[0].default_value == pytest.approx(min(1, (f - 1) / 4))


def test_mesh_is_closed_mirrored_and_repeatable():
    meshes = []
    for _ in range(2):
        sculpted.cache_clear()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        arm = rig.create(contract.load("donkey"), "donkey", bpy.context.scene.collection)
        rig.proxy(arm, contract.load("donkey"))
        skin = dress(arm)
        meshes.append(check.Skin.read(skin.data))
    assert np.array_equal(*meshes)
    # Every form is closed. Locks of the mane may pinch together where they
    # touch (an edge of four faces); nothing else may.
    edges, mane = {}, set()
    for poly in skin.data.polygons:
        hair = skin.data.materials[poly.material_index].name.startswith("Donkey.mane")
        for e in poly.edge_keys:
            edges[e] = edges.get(e, 0) + 1
            if hair:
                mane.add(e)
    assert {n for e, n in edges.items() if e not in mane} == {2}
    assert all(n % 2 == 0 for n in edges.values())
    seat = meshes[0][skin["seat_top"] : skin["seat_top"] + 4]
    socket = np.array(contract.load("donkey")["rest"]["socket.saddle"])
    assert np.ptp(seat, axis=0) == pytest.approx([0.40, 0.28, 0], abs=1e-6)
    assert seat.mean(axis=0) == pytest.approx(socket, abs=1e-6)


def test_dress_refuses_shepard():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = contract.load("shepard")
    arm = rig.create(m, "shepard", bpy.context.scene.collection)
    rig.proxy(arm, m)
    with pytest.raises(ValueError, match="donkey"):
        dress(arm)
