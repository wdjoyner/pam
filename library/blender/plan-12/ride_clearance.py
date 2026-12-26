"""How far apart Balaam's legs must be to clear the donkey (Milestone 12 plan).

    python library/blender/plan-12/ride_clearance.py SCENE.blend

SCENE.blend is a film build with --quadrupeds auto --quadruped-skins auto. His legs
are moved in depth only, in memory. Printed for each trial, over every 40th
Blender frame he spends in her lane: how far the axis of the leg stays outside her,
saddle included (negative: inside), and the longest thigh or shin over its drawn length.
"""
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TRIALS = ((0, 0, 0), (.12, .33, .27), (.14, .38, .30), (.16, .42, .34), (.18, .45, .36))

bpy.ops.wm.open_mainfile(filepath=sys.argv[1])
sc, O = bpy.context.scene, bpy.context.scene.objects
lane = O["donkey.quad"]["pam_lane"]
worst = {t: (9.0, 0, "") for t in TRIALS}
stretch = dict.fromkeys(TRIALS, 0.0)
for f in range(141, sc.frame_end + 1, 40):
    sc.frame_set(f)
    if abs(O["balaam.lhip"].matrix_world.translation.y - lane) > 1e-3:
        continue
    skin = O["donkey.quad.proxy"].evaluated_get(bpy.context.evaluated_depsgraph_get())
    me, M = skin.to_mesh(), skin.matrix_world
    tree = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
    skin.to_mesh_clear()
    for t in TRIALS:
        for side, sign in (("r", -1), ("l", 1)):      # facing right, the right leg is near
            drawn = [O[f"balaam.{side}{j}"].matrix_world.translation.copy() for j in ("hip", "knee", "ankle")]
            P = [p + Vector((0, sign * d, 0)) for p, d in zip(drawn, t)]
            for k, name in enumerate(("thigh", "shin")):
                stretch[t] = max(stretch[t], (P[k+1]-P[k]).length / (drawn[k+1]-drawn[k]).length)
                for u in np.linspace(0 if k else .35, 1, 10):      # the first third sits on the saddle
                    q = P[k].lerp(P[k+1], u)
                    hit = tree.ray_cast(Vector((q.x, q.y + 3*sign, q.z)), Vector((0, -sign, 0)))[0]
                    gap = 9.0 if hit is None else sign * (q.y - hit.y)
                    if gap < worst[t][0]:
                        worst[t] = (gap, f, f"{side} {name}")
for t in TRIALS:
    print("hip %.2f knee %.2f ankle %.2f:" % t, "clear by %.3f (frame %d, %s)," % worst[t], "stretch %.3f" % stretch[t])
