"""Blender integration tests for the isolated Milestone 10c builder."""
import importlib.util
import json
import sys
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BPY = importlib.util.find_spec("bpy") is not None
BLENDER = os.environ.get("BLENDER") or shutil.which("blender")
BUILD = ROOT / "library/blender/eve/build_eve.py"
PROBE = ROOT / "tests/blender_eve_probe.py"


@unittest.skipUnless(BLENDER or BPY, "Install bpy or set BLENDER to a Blender executable")
class EveSleeve(unittest.TestCase):
    def check_build(self, look, trace=None, frames=None):
        def run(script, *args):
            cmd = ([sys.executable] if BPY else
                   [BLENDER, "--background", "--factory-startup",
                    "--python-exit-code", "1", "--python"])
            subprocess.run([*cmd, script, "--", *args], cwd=ROOT, check=True)

        with tempfile.TemporaryDirectory() as tmp:
            extra = ["--trace", trace, "--actor", "small"] if trace else []
            if frames:
                extra.extend(["--frames", *map(str, frames)])
            run(BUILD, tmp, "--look", look, *extra)
            path = Path(tmp)/look
            run(PROBE, path/"eve.blend", *([trace] if trace else []))
            return json.loads((path/"build.json").read_text())["frames"]

    def test_paint(self):
        self.check_build("paint")

    def test_fabric(self):
        self.check_build("fabric")

    def test_scaled_point_trace(self):
        trace = ROOT/"tests/golden/gesture_point.trace.json"
        self.assertEqual(self.check_build("paint", trace), [33])
        with tempfile.TemporaryDirectory() as tmp:
            short = Path(tmp)/"short.json"
            short.write_text(json.dumps(dict(json.loads(trace.read_text()), duration=1.6)))
            self.assertEqual(self.check_build("paint", short, [0, 16, 22]), [33, 45])


if __name__ == "__main__":
    unittest.main()
