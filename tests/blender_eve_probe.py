"""Run inside Blender on the saved 10c study, without rebuilding it."""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from library.blender.human.armature import MATERIALS
from trace2blender import LIMB_R, limb_taper, PARITY_TOLERANCES
from trace_replay import Replay

# The module runner passes the blend as the first argument. Also accept
# the original Blender CLI form with the file already loaded.
ARGS = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
if ARGS and ARGS[0].endswith(".blend"):
    bpy.ops.wm.open_mainfile(filepath=str(Path(ARGS.pop(0)).resolve()))
OUT = Path(bpy.data.filepath).parent
CONFIG = json.loads((OUT/"build.json").read_text())["arm"]
N = CONFIG["sides"]
SCENE = bpy.context.scene


def geometry(obj):
    mod, = obj.modifiers
    assert mod.object == obj.parent and not mod.use_deform_preserve_volume
    for v in obj.data.vertices:
        weights = [g.weight for g in v.groups if obj.vertex_groups[g.group].name
                   in obj.parent.data.bones]
        assert 1 <= len(weights) <= 4 and abs(sum(weights)-1) < 1e-5
    for m in obj.data.materials:
        assert m.pass_index == MATERIALS[m.name]
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.data
    verts = [evaluated.matrix_world @ v.co for v in mesh.vertices]
    faces = [tuple(p.vertices) for p in mesh.polygons]
    centers = [sum(verts[i:i+N], Vector())/N for i in range(0, len(verts), N)]
    # Check each outer quad against the radial direction. The turned-back
    # inside cuff intentionally has inward normals.
    count = len(centers) - (3 if len(mesh.materials) == 2 else 1)
    for p in mesh.polygons:
        assert p.area > 1e-9
        if p.index < N*count:
            i = p.index//N
            assert p.normal.dot(p.center - (centers[i]+centers[i+1])/2) > 0
    return BVHTree.FromPolygons(verts, faces), verts, centers


def mask(frame, skin, shell, angle):
    """Parallel +Y rays, 250 pixels/unit. Compare first hits independently."""
    pixels = np.zeros((560, 560), dtype=np.uint8)
    leaks = 0
    for i in range(560):
        z = (279.5-i)/250
        for j in range(560):
            x = (j-279.5)/250
            ray = ((x,-1,z), (0,1,0))
            a, b = skin.ray_cast(*ray)[3], shell.ray_cast(*ray)[3]
            if a is not None or b is not None:
                pixels[i,j] = 255
            if a is not None and b is not None and a < b-1e-6:
                leaks += 1
                pixels[i,j] = 128
    (OUT/f"mask-{frame}.pgm").write_bytes(b"P5\n560 560\n255\n"+pixels.tobytes())
    z, x = np.mgrid[0:560,0:560]
    x, z = (x-279.5)/250, (279.5-z)/250
    window = x*x+z*z <= .4**2
    # Analytic projection of the plain tapered rigid limb and elbow ball.
    r0, r1 = limb_taper("rshoulder","relbow")
    _, r2 = limb_taper("relbow","rwrist")
    t = x*math.sin(angle)-z*math.cos(angle)
    h = x*math.cos(angle)+z*math.sin(angle)
    rigid = ((x*x+z*z <= (LIMB_R*r1)**2) |
             ((z>=0) & (abs(x)<=LIMB_R*(r1+(r0-r1)*z))) |
             ((t>=0) & (abs(h)<=LIMB_R*(r1+(r2-r1)*t/.8))))
    area = int(np.count_nonzero(window & (pixels>0)))
    return dict(pixels=area, leaks=leaks, rigid_pixels=int(np.sum(window & rigid)))


def probe():
    rows = []
    for f in [*range(1,15),5,9,1]:
        SCENE.frame_set(f)
        for side in ("right", "left"):
            rig = bpy.data.objects["eve_facing_"+side]
            hidden = 11 <= f <= 12 or (side=="left") != (5 <= f <= 8)
            assert len(rig.children) == 2
            for obj in [rig, *rig.children]:
                assert obj.hide_render == obj.hide_viewport == hidden, (f, obj.name)
        if f == 13:
            right = bpy.data.objects["eve_facing_right"]
            assert abs(right.scale.x-.799) < 1e-5
            for obj in right.children:
                ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
                assert max(abs((ev.matrix_world @ v.co).y) for v in ev.data.vertices) <= .799*LIMB_R
        if len(rows) >= 8:
            continue
        sign = 1 if f <= 4 else -1
        angle = sign*(0,45,90,120)[(f-1)%4]
        name = "eve_facing_" + ("right" if sign==1 else "left")
        arm, cloth = [bpy.data.objects[name+"_"+part] for part in ("skin","sleeve")]
        assert [m.pass_index for m in cloth.data.materials] == [20 if sign==1 else 21,22]
        assert arm.data.materials[0].pass_index == 10
        for obj in (arm, cloth):
            keys = obj.data.shape_keys.key_blocks
            if angle:
                assert keys[f"Bend {angle:+d}"].value > .999
            assert abs(sum(k.value for k in list(keys)[1:])-bool(angle)) < .001
        skin, sv, sc = geometry(arm)
        shell, cv, cc = geometry(cloth)
        assert not skin.overlap(shell), f
        wrist = arm.parent.pose.bones["relbow-rwrist"].tail
        assert math.dist(sc[-1].xz, wrist.xz) < 1e-5
        cuff = cc[-3]
        assert math.dist(cuff.xz, .875*wrist.xz) < 1e-5
        depth = max(abs(v.y) for v in cv+sv)
        assert depth <= LIMB_R+1e-6
        row = mask(f, skin, shell, math.radians(angle))
        row.update(frame=f, bend=angle, depth=round(depth,6),
                   change=round(100*(row["pixels"]/(rows or [row])[0]["pixels"]-1),2),
                   vs_rigid=round(100*(row["pixels"]/row["rigid_pixels"]-1),2))
        row["review"] = abs(row["change"]) > 10
        print(row, flush=True)
        rows.append(row)
    (OUT/"qa.json").write_text(json.dumps(rows, indent=2)+"\n")
    assert not any(r["leaks"] for r in rows)
    for a,b in zip(rows[:4], rows[4:]):
        assert abs(a["pixels"]-b["pixels"]) <= 5


def stress():
    """Pose the reopened study in memory after all playback tests."""
    from mathutils import Quaternion
    SCENE.frame_set(1)
    rig = bpy.data.objects["eve_facing_right"]
    rig.animation_data_clear()
    a = rig.pose.bones["rshoulder-relbow"]
    b = rig.pose.bones["relbow-rwrist"]
    straight = b.rotation_quaternion.copy()
    for obj in rig.children:
        assert all(fc.driver.is_valid and fc.driver.is_simple_expression
                   for fc in obj.data.shape_keys.animation_data.drivers)
    cases = [(7.5*i, 1, 1) for i in range(1, 23)]
    for angle, scale in [(90,.6), (120,.6), (120,.85), (150,.85), (165,1.15)]:
        cases.extend([(angle, scale, 1), (angle, 1, scale)])
    for sign in (1, -1):
        for angle, up, low in cases:
            b.rotation_quaternion = straight @ Quaternion((0,0,1), -sign*math.radians(angle))
            a.scale.y, b.scale.y = up, low
            bpy.context.view_layer.update()
            assert (a.tail-b.head).length < 1e-5
            if angle == 52.5:
                for obj in rig.children:
                    keys = obj.data.shape_keys.key_blocks
                    for k in (45,60):
                        assert abs(keys[f"Bend {sign*k:+d}"].value-.5) < .001
            graph = bpy.context.evaluated_depsgraph_get()
            skin, cloth = [BVHTree.FromObject(o, graph) for o in rig.children]
            assert not skin.overlap(cloth), (sign*angle, up, low)
            if sign == 1 and (angle,up,low) in (
                    (90,1,.6), (120,.85,1), (150,1,1), (165,1,1)):
                for obj in rig.children:
                    geometry(obj)
                if "--stress-render" in ARGS:
                    SCENE.render.filepath = str(OUT/f"stress-{int(angle)}.png")
                    bpy.ops.render.render(write_still=True)
    print("Stress poses passed", 2*len(cases))


def check_trace():
    """Check each shown mesh pair in a saved trace replay, in world units."""
    stats = json.loads((OUT/"import.json").read_text())
    actor, = stats
    replay = Replay(json.loads(Path(ARGS[0]).read_text()))
    worst = 0
    failures = []
    shown = 0
    for f in range(1, SCENE.frame_end+1):
        SCENE.frame_set(f)
        visible = []
        for side in ("right", "left"):
            rig = bpy.data.objects[actor+"_facing_"+side]
            for obj in rig.children:
                assert obj.hide_render == obj.hide_viewport == rig.hide_render
            if not rig.hide_render:
                visible.append(rig)
        assert bool(visible) == (replay.figure_opacity(actor, (f-1)//2) > .01)
        if not visible:
            continue
        rig, = visible
        shown += 1
        if f % 2:
            expected = replay.joints(actor, (f-1)//2)
            for name in ("rshoulder-relbow", "relbow-rwrist"):
                bone = rig.pose.bones[name]
                for key, p in zip(name.split("-"), (bone.head,bone.tail)):
                    world = rig.matrix_world @ p
                    worst = max(worst, math.dist(world.xz, expected[key]))
        graph = bpy.context.evaluated_depsgraph_get()
        a,b = [BVHTree.FromObject(o, graph) for o in rig.children]
        if a.overlap(b):
            failures.append(f)
        for obj in rig.children:
            ev = obj.evaluated_get(graph)
            assert max(abs((ev.matrix_world @ Vector(v)).y) for v in ev.bound_box) <= LIMB_R*rig.scale.y+1e-5
    print("Visible frames", shown, "intersection frames", failures)
    print("Max projected endpoint error", worst)
    assert shown and not failures and worst < PARITY_TOLERANCES["joint"]


if __name__ == "__main__":
    if json.loads((OUT/"build.json").read_text())["source"] == "study":
        probe()
        stress()
    else:
        check_trace()
