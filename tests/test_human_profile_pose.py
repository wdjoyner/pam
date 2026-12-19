"""Check Blender's standalone rest template against PAM's actual pose generator."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from library.blender.human import armature, build_human
from pam.builds import get_build
from pam.poses import build_poses


def test_profile_rest_pose():
    for who, build, torso_y in (("adam", "default", 0.4), ("eve", "narrow", 1.0)):
        reference = build_poses(get_build(build)["proportions"], torso_y)["standing_side"]
        asset = build_human.load_asset(who)
        assert asset["rest_pose"] == "standing_side"
        for side, sign in (("right", 1), ("left", -1)):
            actual = armature.variant_joints(asset, side)
            assert actual.keys() == reference.keys()
            for joint, (x, y, _) in reference.items():
                assert math.dist(actual[joint], [sign * x, 0, y]) < 1e-12, (who, side, joint)


if __name__ == "__main__":
    test_profile_rest_pose()
