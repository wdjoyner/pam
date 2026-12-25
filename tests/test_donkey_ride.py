"""Milestone 11f. Balaam on the donkey: a clean ride, and faults that must be caught."""

import gzip
import json

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from library.blender.donkey import ride
from library.blender.quadruped import contract, importer, rig
from trace_replay import Replay

# Balak 1: getting on, a trot with a rider, getting off, getting on again.
FRAMES = [*range(58, 74), *range(340, 352), *range(672, 690), *range(712, 730)]


@pytest.fixture(scope="module")
def trace():
    path = contract.HERE.parent / "review-11a-names/traces/balak-balaam_scene1_names.trace.json.gz"
    return json.loads(gzip.decompress(path.read_bytes()))


def scene(T, place=lambda name, f, p: p):
    """The rig, and empties where a build has Balaam's joints and what he
    carries. *place* may move an empty before it is keyed."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps, sc.frame_start, sc.frame_end = 30, 1, 1656
    m, R = contract.load("donkey"), Replay(T)
    arm = rig.create(m, "donkey.quad", sc.collection)
    arm["pam_lane"] = -1.0
    rides = importer.riders(T, [("donkey", "donkey")])
    recs = {r["name"]: r for r in T["prop_objects"]}
    empties = {}

    def key(name, f, p):
        if name not in empties:
            empties[name] = bpy.data.objects.new(name, None)
            sc.collection.objects.link(empties[name])
        empties[name].location = place(name, f, np.array(p, float))
        empties[name].keyframe_insert("location", frame=1 + 2 * f)

    for f in FRAMES:
        face = R.face("donkey", f)
        p = contract.solve(
            m["build"], R.joints("donkey", f), "right", face["k"], face, depth=-1.0
        )  # fmt: skip
        rig.key(arm, m, p, face["k"], 1 + 2 * f)
        lane = importer.ride_lane(rides, {"donkey": -1.0}, "balaam", f, 828)
        joints = {n: (q[0], lane, q[1]) for n, q in R.joints("balaam", f).items()}
        for n, q in joints.items():
            key("balaam." + n, f, q)
        for prop, at in (("tablet", joints["lwrist"]), ("meter", p["socket.head_top"])):
            key(f"prop.{prop}.{recs[prop]['id']}", f, at)
    rig.finish(arm)
    return sc


def test_a_clean_ride_passes(trace):
    result = ride.measure(scene(trace), trace, frames=set(FRAMES))
    assert result["failed"] == []
    assert result["frames"] >= len(FRAMES)
    assert result["worst"]["pose"] < 0.001


def mount_twice(T):
    start = Replay(T).joints("donkey", 340)["spine_mid"][0]

    def place(name, f, p):
        if name.startswith("balaam.") and 340 <= f < 352:
            p[0] += Replay(T).joints("donkey", f)["spine_mid"][0] - start
        return p

    return place


def lifted(name, f, p):
    if name.startswith("balaam.") and 340 <= f:
        p[2] += 0.01
    return p


def lost_gesture(name, f, p):
    if name == "balaam.lwrist" and f > 700:
        p[2] -= 0.1
    return p


def wrong_lane(name, f, p):
    if name.startswith("balaam."):
        p[1] = -1.0
    return p


def dropped(prop):
    def place(name, f, p):
        if name.startswith("prop." + prop) and f > 345:
            p[2] -= 0.1
        return p

    return place


def floating_meter(name, f, p):
    if name.startswith("prop.meter"):
        p[1] += 0.3
    return p


@pytest.mark.parametrize(
    "fault, caught",
    [
        (mount_twice, {"pose", "seat", "jump"}),
        (lifted, {"seat"}),
        (lost_gesture, {"pose", "twice"}),
        (wrong_lane, {"depth"}),
        (dropped("tablet"), {"props"}),
        (dropped("meter"), {"props"}),
        (floating_meter, {"aside"}),
    ],
    ids=["mount added twice", "rider lifted", "gesture lost", "lane", "tablet", "meter", "floating"],
)
def test_a_fault_is_caught(trace, fault, caught):
    place = fault(trace) if fault is mount_twice else fault
    assert set(ride.measure(scene(trace, place), trace, frames=set(FRAMES))["failed"]) >= caught
    if fault is not mount_twice and fault is not lifted:
        assert set(ride.measure(scene(trace, place), trace, frames=set(FRAMES))["failed"]) == caught
