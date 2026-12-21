"""Run with bpy and the path to Scene 1's natural-walk paint.blend."""
import sys
from pathlib import Path

import bpy


def check(scene):
    floor = scene.objects["Floor"].location.z
    previous = {}
    contacts = []
    # PAM 403..500 at twice the trace rate, including interpolated frames.
    for frame in range(807, 1002):
        scene.frame_set(frame)
        planted = {}
        depth = {}
        for side in "lr":
            shoe = scene.objects["eve." + side + "shoe"]
            world = shoe.matrix_world
            sole = min((world @ v.co).z for v in shoe.data.vertices)
            depth[side] = [(world @ v.co).y for v in shoe.data.vertices]
            assert sole >= floor - .0005, (frame, side, sole)
            if sole <= floor + .0005:
                planted[side] = world.translation.x
                if side in previous:
                    assert abs(planted[side] - previous[side]) < .0005, (frame, side)
        assert planted, frame
        assert max(depth["r"]) < min(depth["l"]), frame
        if len(planted) == 1 and planted.keys() != previous.keys():
            contacts.extend(planted)
        previous = planted
    assert contacts == list("lrlrlrl"), contacts


if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=str(Path(sys.argv[-1]).resolve()))
    check(bpy.context.scene)
