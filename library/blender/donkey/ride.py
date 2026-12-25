"""Check a rider on the donkey in a saved film scene, against its trace (11f).

    python -m library.blender.donkey.ride SCENE.blend TRACE.json [--step N] [--json OUT]

Measured on trace frames from 12 before each ride to 12 after it, so that
mounting and dismounting are included. Distances are scene units.

pose     every joint of the rider in the picture against the trace replay
twice    the same, less the seat joint's own error: a mount's movement added
         twice, or a gesture lost, shows here
depth    every joint's depth against the lane the ride gives the rider
seat     while the lock holds, the seat joint against the saddle's own top
aside    the meter's depth against the middle of her head
props    each thing carried or worn: how far it has moved against the joint
         or prop that carries it, compared with the trace
jump     at a mount or a release, the largest step of the seat joint between
         two trace frames beyond the step the trace itself takes
apart    how far each carried prop stands from its carrier in depth
         (reported: the film camera cannot show it)
"""

import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

from trace_replay import Replay

from ..quadruped import importer
from ..quadruped.verify_import import load_trace

LIMITS = dict(pose=0.02, twice=0.02, depth=1e-4, seat=0.005, props=0.02, jump=0.02, aside=0.02)
AROUND = 12


def measure(sc, T, name="donkey", step=1, frames=None):
    R = Replay(T)
    per = sc.render.fps // int(T["fps"])
    arm = sc.objects[name + ".quad"]
    lanes = {name: arm["pam_lane"]}
    last = int(np.floor(T["duration"] * T["fps"] + 0.5))
    shown = (sc.frame_end - 1) // per  # the last trace frame that is rendered
    rides = importer.riders(T, [(name, "donkey")])
    worst, where, apart, seen = {k: 0.0 for k in LIMITS}, {}, {}, 0

    def note(key, value, *at):
        if value > worst[key]:
            worst[key], where[key] = float(value), list(at)

    tracked = []
    for rec in T.get("prop_objects") or []:
        root = sc.objects.get(f"prop.{rec['name']}.{rec['id']}")
        kind = (rec.get("model") or {}).get("kind", "")
        if root and not kind.startswith("garment_") and rec.get("initial"):
            tracked.append((rec, root))
    by_name = {r["name"]: r for r in T.get("prop_objects") or []}
    for ride in rides:
        who = ride["who"]
        mine = [r for r in rides if r["who"] == who]
        names = T["cast"][who]["joints"]
        first, previous = {}, None
        lo, hi = max(0, ride["f0"] - AROUND), min(shown, ride["f1"] + AROUND)
        for f in range(lo, hi + 1):
            edge = min(abs(f - ride["f0"]), abs(f - ride["f1"])) <= AROUND
            if (frames is not None and f not in frames) or (f % step and not edge):
                previous = None
                continue
            sc.frame_set(1 + per * f)
            dg = bpy.context.evaluated_depsgraph_get()

            def at(obj):
                return np.array(obj.evaluated_get(dg).matrix_world.translation)

            want = {n: np.array(p[:2]) for n, p in R.joints(who, f).items()}
            got = {n: at(sc.objects[f"{who}.{n}"]) for n in names}
            seen += 1
            # The film build stands people with narrower hips than PAM does,
            # so compare the middle of the hips.
            for joints in (want, got):
                joints["lhip"] = joints["rhip"] = (joints["lhip"] + joints["rhip"]) / 2
            seat = ride["joint"]
            slip = got[seat][[0, 2]] - want[seat]
            lane = importer.ride_lane(mine, lanes, who, f, last)
            for n in names:
                error = got[n][[0, 2]] - want[n]
                note("pose", np.linalg.norm(error), f, n)
                note("twice", np.linalg.norm(error - slip), f, n)
                note("depth", abs(got[n][1] - lane), f, n)
            if previous is not None:
                a, b = previous
                note("jump", np.linalg.norm((got[seat][[0, 2]] - a) - (want[seat] - b)), f)
            previous = got[seat][[0, 2]], want[seat]
            holds = ride["f0"] + ride["blend"] <= f <= ride["f1"]
            if not holds:
                continue
            saddle = arm.evaluated_get(dg).pose.bones["socket.saddle"].head
            offset = np.array([ride["offset"][0], 0, ride["offset"][1]])
            note("seat", np.linalg.norm(got[seat] - np.array(saddle) - offset), f)
            for rec, root in tracked:
                owner = importer.owner_at(T, by_name, rec, f / T["fps"])
                state = R.prop(rec, f)
                if owner not in (who, name) or not state["visible"]:
                    continue
                if owner == who:
                    joint = next(
                        (r[1] for r in reversed(rec["attachments"]) if r[0] <= f / T["fps"] + 1e-6),
                        {},
                    ).get("joint", seat)
                    joint = joint if joint in names else seat
                    carrier, traced = got[joint], want[joint]
                else:
                    carrier = np.array(arm.evaluated_get(dg).pose.bones["socket.head_top"].head)
                    traced = np.array(R.animal_points(name, f)["head"][:2])
                    joint = "head"
                here = at(root)
                key = (rec["id"], joint)
                offset_now = (here - carrier)[[0, 2]]
                first.setdefault(key, offset_now)
                if owner == who:
                    # Held things keep their place on the joint that holds them.
                    note("props", np.linalg.norm(offset_now - first[key]), f, rec["name"])
                else:
                    carrier[2] += root.get("pam_head_raise", 0)
                    note("props", np.linalg.norm(here[[0, 2]] - carrier[[0, 2]]), f, rec["name"])
                    note("aside", abs(here[1] - carrier[1]), f, rec["name"])
                side = here[1] - carrier[1]
                if abs(side) > abs(apart.get(rec["name"], 0)):
                    apart[rec["name"]] = round(float(side), 4)
    failed = [k for k, limit in LIMITS.items() if worst[k] > limit]
    return dict(worst=worst, where=where, apart=apart, frames=seen, failed=failed)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("blend", type=Path)
    parser.add_argument("trace", type=Path)
    parser.add_argument("--step", type=int, default=1)
    parser.add_argument("--json", type=Path)
    a = parser.parse_args()
    bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()))
    result = measure(bpy.context.scene, load_trace(a.trace), step=a.step)
    text = json.dumps(result, indent=1)
    print(text)
    if a.json:
        a.json.write_text(text + "\n")
    return 1 if result["failed"] else 0


if __name__ == "__main__":
    sys.exit(main())
