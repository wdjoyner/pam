"""PAM 11b.2. Check a saved --quadrupeds build against its trace.

    python -m library.blender.quadruped.verify_import SCENE.blend TRACE
        [--step N] [--json OUT]

Reopens the file and, without using the importer's own sampling, checks
on Blender frames (every one, or every Nth and all the trace's own):

joint     an armature joint against the trace replay, on the trace's own
          frames (Blender frame 1 + 2f), in the picture plane.  A limit
          only in a --parity build: the default build moves a walking
          figure's feet off the trace on purpose (spline locomotion,
          foot locking; a trotting paw by up to 0.05), the rigid animal
          and the armature alike, so there it is reported as "trace"
control   the same against the rigid control's joint empty
between   armature against control on the frames between.  The control
          joins its trace frames by straight lines; the armature takes
          the figure's own sample of the half frame, as the people and
          a rider do, so the two part a little in a fast move
solve     every bone end (joints, inferred controls and sockets, in
          three dimensions) against contract.solve run here on the
          trace's face row and the replay's joints (--parity) or the
          joints the armature has (default)
socket    mouth, nose, withers and back against the replay's own points
          (--parity; "trace_socket" in a default build)
sole      each sole's center against the paw lowered by the floor drop,
          and how level the sole is
lane      the armature's depth against its lane
scale     each bone's cross scale against the traced size k (a double
          scaling shows as k squared)
shown     visibility against the traced opacity (a count of frames
          that differ)
rider     a rider's locked joint against the saddle socket plus the
          traced offset, while the lock holds, and its depth
seek      frames visited again out of order against the first visit
floor     the lowest any sole comes, over the frames on which the
          builder's floor (the object "Floor", read on each frame: it
          is keyed) is within 0.3 of the soles, against that floor
under     how far the lowest point of the proxy is under that floor on
          those frames, and on how many it is more than 0.005 under
          (reported, not a limit: a lying or sitting animal's limb
          volumes, to be fitted with the final skins)
fade      the proxy's fade factor against the traced opacity, on the
          trace's frames on which it is shown (1 for an animal that
          never fades)
tail      for each speech bubble of an animal or its rider, on its
          first frame: how far the tail's tip was moved in the panel
          against the speaker's depth times the camera's tilt (what
          the lane moves the speaker on the screen)
backward  the frames on which the toes point one way and the chest is
          on the other side of the rump (reported, not a limit: inside
          an authored turn the trace's facing changes on one frame while
          the joints swing through over several)

A rig is measured only on frames where it is shown: Blender does not
evaluate a hidden object.  "hidden" counts the frames skipped.

Prints the worst of each as JSON and exits 1 when a limit is passed.
There are two sets of limits, chosen by how the scene was built
(LIMITS["parity"], LIMITS["default"]); see PARITY and DEFAULT below
and "Tolerances" in library/blender/quadruped/README.md.
"""
import gzip
import json
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

from trace_replay import Replay
from . import contract as c, importer

# Limits both kinds of build are held to.
COMMON = dict(solve=0.002, sole=0.005, level=0.005, floor=0.005, lane=1e-4,
              scale=1e-4, shown=0, fade=0.002, tail=0.002, rider=0.005,
              rider_lane=1e-4, seek=0.0)
# A --parity build is the trace: joints, sockets and the rigid control
# all within the 11g joint limit.
PARITY = dict(COMMON, joint=0.002, socket=0.002, control=0.002,
              between=0.002)
# A default build is the film: Blender re-fits walking feet (spline
# locomotion, foot locking) and keys the rigid animal to a fit
# tolerance, so the rig is held to the rigid control it replaces, not
# to the trace.  "trace" and "trace_socket" are reported, not limited.
DEFAULT = dict(COMMON, control=0.02, between=0.02)
LIMITS = dict(parity=PARITY, default=DEFAULT)
FLOOR_NEAR = 0.3         # a floor farther than this is another level


def load_trace(path):
    raw = Path(path).read_bytes()
    if str(path).endswith(".gz"):
        raw = gzip.decompress(raw)
    return json.loads(raw)


def ends(arm, m):
    """{point: world position} of every bone end of an evaluated rig."""
    got = {}
    for b in m["bones"]:
        pb = arm.pose.bones[b["id"]]
        got[b["start"]] = arm.matrix_world @ pb.head
        got[b["end"]] = arm.matrix_world @ pb.tail
    return got


def verify(blend, trace, step=1, seed=11):
    T = load_trace(trace)
    R = Replay(T)
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    sc = bpy.context.scene
    fps, fps_t = sc.render.fps, int(T.get("fps", 15))
    per = fps // fps_t
    arms = {o["pam_character"]: o for o in sc.objects
            if o.type == "ARMATURE" and "pam_character" in o}
    if not arms:
        raise SystemExit("no quadruped armature in " + str(blend))
    names = [(n, a["asset"]) for n, a in arms.items()]
    rides = importer.riders(T, names)
    frames = [b for b in range(1, sc.frame_end + 1)
              if (b - 1) % step == 0 or (b - 1) % per == 0]
    floor0 = sc.objects.get("Floor")
    cam0 = sc.camera
    bubbles = {}
    for bb in T.get("bubbles") or []:
        t0 = next((t for t, on in bb.get("visibility") or [] if on), None)
        if t0 is not None and len(bb.get("tail") or []) == 3 \
                and bb.get("owner") in T["cast"]:
            bubbles.setdefault(int(round(1 + t0 * fps)), []).append(bb)
    for b in bubbles:
        if b not in frames and 1 <= b <= sc.frame_end:
            frames.append(b)
    frames.sort()
    again = random.Random(seed).sample(frames, min(60, len(frames)))
    out = {}
    first = {}
    for name, arm0 in arms.items():
        out[name] = dict(joint=0., trace=0., control=0., between=0., solve=0.,
                         socket=0., trace_socket=0., sole=0.,
                         level=0., lane=0., scale=0., shown=0, seek=0.,
                         hidden=0, sought=0, backward=[],
                         under=0., under_frames=0, floor=0.,
                         floor_frames=0, fade=0., faded=False, tail=0.,
                         tails=0,
                         frames=0, native=0, facing=set(), k=set())
    for who in {r["who"] for r in rides}:
        out[who] = dict(rider=0., rider_lane=0., locked=0, tail=0.,
                        tails=0)
    lowest = {}
    for visit, b in enumerate(frames + again):
        sc.frame_set(b)
        dg = bpy.context.evaluated_depsgraph_get()
        f, native = (b - 1) // per, (b - 1) % per == 0
        floor = floor0.evaluated_get(dg).matrix_world.translation.z \
            if floor0 else None
        if visit < len(frames):
            up = cam0.evaluated_get(dg).matrix_world.col[1].xyz
            for bb in bubbles.get(b, ()):
                who = bb["owner"]
                tail = sc.objects.get(f"bubble.{bb['id']}.tail")
                root = sc.objects.get(f"bubble.{bb['id']}")
                if who not in out or tail is None or root is None:
                    continue
                i = importer.tail_tip(bb["tail"])
                moved = (tail.data.vertices[i].co.z - bb["tail"][i][1]) \
                    * root.evaluated_get(dg).matrix_world.to_scale().z
                depth = sc.objects[who].evaluated_get(
                    dg).matrix_world.translation.y
                out[who]["tail"] = max(out[who]["tail"],
                                       abs(moved - depth * up.y))
                out[who]["tails"] += 1
        for name, arm0 in arms.items():
            w = out[name]
            m = c.load(arm0["asset"])
            info = T["cast"][name]
            arm = arm0.evaluated_get(dg)
            skin = sc.objects[arm0.name + ".proxy"].evaluated_get(dg)
            lane, drop = arm0["pam_lane"], arm0["pam_support_drop"]
            parity = bool(arm0.get("pam_parity"))
            tj, ts = ("joint", "socket") if parity else ("trace",
                                                         "trace_socket")
            w["parity"] = parity
            shown = R.figure_opacity(name, f) > 0.01
            if visit < len(frames) and native \
                    and (arm.hide_render is False) != shown:
                w["shown"] += 1
            if arm.hide_render:
                # Blender does not evaluate a hidden rig: nothing to
                # measure, and nothing of it is in the picture
                if visit < len(frames):
                    w["hidden"] += 1
                continue
            got = ends(arm, m)
            if visit >= len(frames):
                w["seek"] = max(w["seek"], max(
                    (v - first[name, b][n]).length for n, v in got.items()))
                w["sought"] += 1
                continue
            first[name, b] = {n: v.copy() for n, v in got.items()}
            w["frames"] += 1
            for j in info["joints"]:
                e = sc.objects[f"{name}.{j}"].evaluated_get(dg)
                ctl = e.matrix_world.translation
                if native:
                    x, z = R.joints(name, f)[j]
                    w[tj] = max(w[tj], abs(got[j].x - x), abs(got[j].z - z))
                d = max(abs(got[j].x - ctl.x), abs(got[j].z - ctl.z))
                if native:
                    w["control"] = max(w["control"], d)
                elif d > w["between"]:
                    w["between"], w["between_at"] = d, [b, j]
            if native:
                w["native"] += 1
                face = R.face(name, f)
                k = face.get("k", info["animal"]["size"])
                facing = face.get("facing", info["animal"]["facing"])
                w["facing"].add(facing)
                w["k"].add(round(k, 4))
                J = R.joints(name, f) if parity else {
                    j: (got[j].x, got[j].z) for j in info["joints"]}
                p = c.solve(m["build"], J, facing, k, face,
                            arm0["pam_head_radius"], lane,
                            support_drop=drop)
                w["solve"] = max(w["solve"], max(
                    (v - Vector(p[n])).length for n, v in got.items()))
                parts = R.animal_points(name, f)
                for n in ("mouth", "nose", "withers", "back"):
                    v = got["socket." + n]
                    w[ts] = max(w[ts], abs(v.x - parts[n][0]),
                                abs(v.z - parts[n][1]))
                for b_ in m["bones"]:
                    pb = arm.pose.bones[b_["id"]]
                    for col in (0, 2):
                        w["scale"] = max(w["scale"], abs(
                            pb.matrix.col[col].xyz.length - k))
            for paw, i in skin["sole_indices"].items():
                vs = [skin.matrix_world @ skin.data.vertices[t].co
                      for t in range(i, i + 4)]
                center = sum(vs, Vector()) / 4
                target = got[paw] - Vector((0, 0, drop))
                w["sole"] = max(w["sole"], (center - target).length)
                w["level"] = max(w["level"],
                                 max(abs(v.z - target.z) for v in vs))
            if native:
                want = R.figure_opacity(name, f)
                node = None
                for slot in skin.material_slots:
                    nt = slot.material.node_tree if slot.material else None
                    node = nt.nodes.get("fade") if nt else None
                    have = node.inputs[0].default_value if node else 1.0
                    w["fade"] = max(w["fade"], abs(have - want))
                    w["faded"] = w["faded"] or node is not None
            soles = [got[paw].z - drop for paw in skin["sole_indices"]]
            if floor is not None and abs(min(soles) - floor) < FLOOR_NEAR:
                w["floor_frames"] += 1
                lowest[name] = min(lowest.get(name, 9.0), min(soles) - floor)
                me = skin.to_mesh()
                co = np.empty(len(me.vertices) * 3)
                me.vertices.foreach_get("co", co)
                skin.to_mesh_clear()
                M = np.array(skin.matrix_world)
                z = co.reshape(-1, 3) @ M[2, :3] + M[2, 3]
                d = float(floor - z.min())
                if d > w["under"]:
                    w["under"], w["under_at"] = d, b
                if d > 0.005:
                    w["under_frames"] += 1
            toes = got["fl_toe"].x - got["fl_paw"].x
            body = got["spine_front"].x - got["spine_rear"].x
            if toes * body < 0:
                w["backward"].append(b)
            mid = (got["spine_front"].y + got["spine_rear"].y) / 2
            w["lane"] = max(w["lane"], abs(mid - lane))
        if visit >= len(frames):
            continue
        for r in rides:
            if not (r["f0"] + r["blend"] <= (b - 1) / per <= r["f1"]):
                continue
            arm0 = arms[r["on"]]
            if arm0.evaluated_get(dg).hide_render:
                continue
            m = c.load(arm0["asset"])
            seat = ends(arm0.evaluated_get(dg), m)["socket." + r["socket"]]
            e = sc.objects[f"{r['who']}.{r['joint']}"].evaluated_get(dg)
            at = e.matrix_world.translation
            w = out[r["who"]]
            w["locked"] += 1
            w["rider"] = max(w["rider"],
                             abs(at.x - seat.x - r["offset"][0]),
                             abs(at.z - seat.z - r["offset"][1]))
            w["rider_lane"] = max(w["rider_lane"],
                                  abs(at.y - arm0["pam_lane"]))
    bad = []
    for name, w in out.items():
        for key in ("facing", "k"):
            if key in w:
                w[key] = sorted(w[key])
        if name in lowest:
            w["floor"] = abs(lowest[name])
        mode = "parity" if any(a.get("pam_parity") for a in arms.values()) \
            else "default"
        for key, lim in LIMITS[mode].items():
            if key in w and w[key] > lim:
                bad.append(f"{name}.{key} = {w[key]:.6g} > {lim}")
    return out, bad


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    step, dest = 1, None
    for i, a in enumerate(argv):
        if a == "--step":
            step = int(argv[i + 1])
            args.remove(argv[i + 1])
        if a == "--json":
            dest = argv[i + 1]
            args.remove(argv[i + 1])
    out, bad = verify(args[0], args[1], step)
    text = json.dumps(dict(worst=out, failed=bad), indent=1)
    print(text)
    if dest:
        Path(dest).write_text(text + "\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
