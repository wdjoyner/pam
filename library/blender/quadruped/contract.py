"""11b.1. Pure geometry shared by the manifest writer and Blender."""
import importlib.util
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
LIB = HERE.parents[1]
spec = importlib.util.spec_from_file_location("quad_shapes", LIB.parent / "pam/animal_shapes.py")
sh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sh)
DOG = json.loads((LIB / "rigs/dog.json").read_text())
QUAD = json.loads((LIB / "rigs/quadruped.json").read_text())
SOCKETS = {**DOG["sockets"], **QUAD["sockets"]}
LEGS = ("fl", "fr", "rl", "rr")
BUILDS = {"shepard": "sheepdog", "donkey": "donkey"}


def unit(v):
    length = np.linalg.norm(v)
    if not np.isfinite(length) or length < 1e-9:
        raise ValueError("invalid or collapsed axis")
    return v / length


def axes(a, b, sign=1):
    y = unit(b - a)
    z = unit(np.cross([0, -sign, 0], y))
    return np.array([np.cross(y, z), y, z])


def solve(build, joints, facing, k, face=None, radius=None, depth=0, support_drop=0):
    """PAM world XY in, Blender world XYZ out. k includes depth scaling."""
    if not math.isfinite(support_drop) or support_drop < 0:
        raise ValueError("support_drop must be finite and nonnegative")
    if facing not in ("left", "right") or not math.isfinite(k) or k <= 0:
        raise ValueError("bad facing or scale")
    if not set(DOG["joints"]) <= joints.keys():
        raise ValueError("missing joint")
    j = {n: np.asarray(joints[n], float)[:2] for n in DOG["joints"]}
    if not np.isfinite(list(j.values())).all():
        raise ValueError("nonfinite joint")
    B = sh.build(build)
    sign = 1 if facing == "right" else -1
    R = B["head"]["radius"] * k if radius is None else radius
    face = face or {}
    _, part = sh.quad_parts(j, B, sign, k, R, face)
    p = {}

    def put(name, xy, lane=0):
        p[name] = np.array([xy[0], depth + lane * k, xy[1]], float)

    for n, xy in j.items():
        put(n, xy)
    hoof = bool(B.get("hooves"))
    for leg in LEGS:
        lane = (-1 if leg[1] == "l" else 1) * (.115 if hoof else .10)
        hip, knee, paw = DOG["chains"][leg + "_paw"]["joints"]
        for n in (hip, knee, paw):
            put(n, j[n], lane)
        # Preserve the trace paw above the independent sole. A longer pastern on
        # the donkey, a more pronounced rear hock on the dog.
        bend = .03 if leg[0] == "f" else (.055 if hoof else .085)
        shin = j[knee] - j[paw]
        normal = unit(np.array([-shin[1], shin[0]]))
        put(leg + "_heel", j[paw] + (.44 if hoof else .32) * shin
            + sign * bend * k * normal, lane)
        sole = j[paw] - [0, support_drop]
        put(leg + "_sole", sole, lane)
        put(leg + "_toe", sole + [sign * .10 * k, 0], lane)
        put(leg + "_paw_end", j[paw] + [sign * .10 * k, 0], lane)
    for i in range(4):
        put(f"tail_{i}", part[f"tail_{i}"])
    for side, lane in (("near", -.16), ("far", .16)):
        for end in ("base", "tip"):
            n = f"ear_{side}_{end}"
            put(n, part[n], lane)
    put("nose", part["nose"])
    put("jaw", part["mouth"] - [0, R * (.10 + .25 * face.get("mouth_open", 0))])
    # Match QuadrupedGraph.pam_socket_xy, including the fixed head-top gap.
    base = (part["ear_near_base"] + part["ear_far_base"]) / 2
    special = dict(back=part["back"], saddle=part["back"], nose=part["nose"],
                   withers=part["withers"], mouth=part["mouth"],
                   chest=part["body_front"] + np.array([sign, -1]) * .05 * k,
                   ear=.6 * part["ear_near_base"] + .4 * part["ear_near_tip"],
                   head_top=j["head"] + unit(base-j["head"]) * (R + .02))
    for name, rule in SOCKETS.items():
        if name in special:
            put("socket." + name, special[name])
        else:
            p["socket." + name] = p[rule["joint"]].copy()
    for n in list(p):
        if n.startswith("socket.") or n == "tail":
            p[n + ".end"] = p[n] + [0, 0, .05*k]
    if not np.isfinite(list(p.values())).all():
        raise ValueError("nonfinite result")
    return p


def topology():
    yield "pelvis", "spine_rear", "spine_mid", None
    yield "spine", "spine_mid", "spine_front", "pelvis"
    yield "chest", "spine_front", "neck", "spine"
    yield "neck", "neck", "head", "chest"
    yield "head", "head", "nose", "neck"
    yield "jaw", "head", "jaw", "head"
    for side in ("near", "far"):
        n = "ear_" + side
        yield n, n + "_base", n + "_tip", "head"
    for i in range(3):
        yield f"tail{i}", f"tail_{i}", f"tail_{i+1}", f"tail{i-1}" if i else "pelvis"
    yield "tail_target", "tail", "tail.end", "pelvis"
    for leg in LEGS:
        parent = "chest" if leg.startswith("f") else "pelvis"
        for a, b in zip(("hip", "knee", "heel", "paw"), ("knee", "heel", "sole", "paw_end")):
            name = leg + "_" + a
            yield name, name, leg + "_" + b, parent
            parent = name
        yield leg + "_sole", leg + "_sole", leg + "_toe", leg + "_heel"
    yield "seat", "socket.saddle", "socket.saddle.end", "spine"
    for name, rule in SOCKETS.items():
        parent = {"neck": "neck", "spine_front": "chest", "spine_mid": "spine",
                  "spine_rear": "pelvis", "tail": "tail_target", "head": "head"}
        n = "socket." + name
        yield n, n, n + ".end", parent.get(rule["joint"], rule["joint"])


def manifest(asset, standing):
    build = BUILDS[asset]
    B = sh.build(build)
    rest = sh.build_pose(standing, B)
    j = {n: [float(x), float(y-sh.FLOOR)] for n, (x, y, *_) in rest.items()}
    p = solve(build, j, "right", 1.)
    bones, ids = [], {}
    for name, a, b, parent in topology():
        ids[name] = len(bones)
        bones.append(dict(id=name, parent=ids[parent] if parent else -1,
                          start=a, end=b, axes=axes(p[a], p[b]).tolist(),
                          length=float(np.linalg.norm(p[b]-p[a])),
                          deform=not (name.startswith("socket.") or name=="tail_target")))
    contacts = {}
    for leg in LEGS:
        paw = leg + "_paw"
        hip, knee, _ = DOG["chains"][paw]["joints"]
        length = sum(np.linalg.norm(p[a]-p[b]) for a,b in [(hip,knee),(knee,paw)])
        contacts[paw] = dict(surface="hoof" if B.get("hooves") else "pad",
                             normal=[0,0,1], half_width=.045, half_length=.075,
                             bend=DOG["chains"][paw]["straight_bend"],
                             flexion_deg=[0, 2 if leg[0]=="f" else 135],
                             reach=float(length))
    reach = min(c["reach"] for c in contacts.values())
    seat = dict(width=.28, length=.40, thickness=.075) if B.get("hooves") else None
    return canonical(dict(version=2, seat=seat, stride_at_20_deg=4*reach*math.sin(math.radians(20)), asset=asset, build=build, facing="right", k=1,
                rest={n:v.tolist() for n,v in p.items()}, bones=bones,
                traced={n:n for n in DOG["joints"]},
                inferred=sorted(set(p)-set(DOG["joints"])),
                sockets={n:"socket."+n for n in SOCKETS}, contacts=contacts,
                materials=B["colors"]))


def canonical(m):
    # Avoid last-bit differences between NumPy versions in Manim and bpy.
    return json.loads(json.dumps(m, allow_nan=False), parse_float=lambda v: round(float(v), 12))


def unique(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError("duplicate identifier")
    return d


def validate(m):
    """Version one has exactly two canonical assets, no custom overrides."""
    json.dumps(m, allow_nan=False)
    if m.get("asset") not in BUILDS:
        raise ValueError("unknown asset")
    base = json.loads((HERE/"standing.json").read_text(), object_pairs_hook=unique)
    expected = manifest(m["asset"], base)
    if m != expected:
        changed = sorted(k for k in expected.keys() | m.keys() if expected.get(k) != m.get(k))
        raise ValueError(
            f"library/blender/{m['asset']}/rig.json differs in {changed}. "
            "Check library/builds/quadrupeds.json and the rig sources. "
            "Regenerate with Manim Python: python library/blender/quadruped/contract.py")
    return m


def load(asset):
    if asset not in BUILDS:
        raise ValueError("unknown asset")
    m = json.loads((HERE.parent/asset/"rig.json").read_text(), object_pairs_hook=unique)
    return validate(m)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(LIB.parent))
    from pam.poses import POSES
    base = {n: list(map(float, v[:2])) for n,v in POSES["dog_standing"].items()}
    (HERE/"standing.json").write_text(json.dumps(base, indent=2)+"\n")
    for asset, build in BUILDS.items():
        m = manifest(asset, POSES[sh.build(build)["standing"]])
        (HERE.parent/asset/"rig.json").write_text(json.dumps(m, indent=2, allow_nan=False)+"\n")
