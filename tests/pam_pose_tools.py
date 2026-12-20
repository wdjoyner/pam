"""PAM's built-in poses for tests that need no renderer.

pam_pose(name) gives a pose as {joint: (x, y)} in Manim units, unscaled,
for a build.  Importing the pam package imports Manim; where Manim is
not installed (Blender's own Python, a machine with only the bpy
module) the two modules that hold the poses, pam/poses.py and
pam/builds.py, are loaded on their own instead: they need only NumPy.
"""
import sys
import types
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _modules():
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    try:
        from pam import builds, poses
    except ImportError:
        for k in [k for k in sys.modules if k == "pam" or k.startswith("pam.")]:
            del sys.modules[k]
        pkg = types.ModuleType("pam")       # the package without its
        pkg.__path__ = [str(REPO / "pam")]  # __init__ (no Manim)
        sys.modules["pam"] = pkg
        from pam import builds, poses
    return builds, poses


def pam_pose(name, build="default"):
    builds, poses = _modules()
    made = poses.build_poses(builds.get_build(build)["proportions"], 0.7)
    pose = made[name] if name in made else poses.POSES[name]
    return {k: (float(v[0]), float(v[1])) for k, v in pose.items()}
