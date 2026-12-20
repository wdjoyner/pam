"""Blender integration tests for the isolated Milestone 10c builder."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BLENDER = os.environ.get("BLENDER") or shutil.which("blender")
BUILD = ROOT / "library/blender/eve/build_eve.py"
PROBE = ROOT / "tests/blender_eve_probe.py"


@unittest.skipUnless(BLENDER, "Set BLENDER to a Blender executable")
class EveSleeve(unittest.TestCase):
    def check_build(self, look, trace=None):
        def run(*args):
            subprocess.run([BLENDER, "--background", "--factory-startup",
                            "--python-exit-code", "1", *args], cwd=ROOT, check=True)

        with tempfile.TemporaryDirectory() as tmp:
            extra = ["--trace", trace, "--actor", "small"] if trace else []
            run("--python", BUILD, "--", tmp, "--look", look, *extra)
            run(Path(tmp)/look/"eve.blend", "--python", PROBE, "--",
                *([trace] if trace else []))

    def test_paint(self):
        self.check_build("paint")

    def test_fabric(self):
        self.check_build("fabric")

    def test_scaled_point_trace(self):
        self.check_build("paint", ROOT/"tests/golden/gesture_point.trace.json")


if __name__ == "__main__":
    unittest.main()
