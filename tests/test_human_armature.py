"""Milestone 10a. These tests need neither Manim nor a graphics device."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from library.blender.human import armature, build_human

try:
    from jsonschema import Draft202012Validator
except ImportError:
    Draft202012Validator = None


class HumanArmature(unittest.TestCase):
    def test_contract(self):
        for who in ("adam", "eve"):
            data = build_human.load_asset(who)
            self.assertEqual(data, build_human.load_asset(who))
            self.assertEqual(len(data["bones"]), 13)
            self.assertEqual(sum(b["limb"] for b in data["bones"].values()), 8)
            for side in ("left", "right"):
                joints = armature.variant_joints(data, side)
                self.assertEqual(armature.bones(joints), data["bones"])
                self.assertEqual(data["variants"][side], who + "_facing_" + side)
        self.assertNotEqual(build_human.load_asset("adam")["rest_joints"],
                            build_human.load_asset("eve")["rest_joints"])

    def test_coincident_hips_and_invalid_targets(self):
        joints = build_human.load_asset("eve")["rest_joints"]
        self.assertEqual(joints["lhip"], joints["rhip"])
        bones = armature.bones(joints)
        for thigh in ("lhip-lknee", "rhip-rknee"):
            self.assertEqual(bones[thigh]["parent"], "pelvis-torso")
        for bad in (joints["lhip"], [0, 0, float("nan")], [0, 1, 0]):
            with self.assertRaises(ValueError):
                armature.bones(dict(joints, lknee=bad))
        del joints["head"]
        with self.assertRaises(ValueError):
            armature.bones(joints)

    @unittest.skipUnless(Draft202012Validator, "install jsonschema for schema checks")
    def test_schema(self):
        schema = json.loads((armature.HERE / "asset-schema.json").read_text())
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        for who in ("adam", "eve"):
            data = build_human.load_asset(who)
            validator.validate(data)
            self.assertFalse(validator.is_valid(dict(data, rest_pose="standing_front")))
            for key, value in (("parent", "root"), ("length", 0), ("limb", False)):
                bad = copy.deepcopy(data)
                bad["bones"]["lhip-lknee"][key] = value
                self.assertFalse(validator.is_valid(bad))
            for field in ("rest_joints", "bones", "materials", "variants"):
                bad = copy.deepcopy(data)
                bad[field].popitem()
                self.assertFalse(validator.is_valid(bad))

    @unittest.skipUnless(shutil.which("blender"), "Blender not installed")
    def test_saved_rigs(self):
        with tempfile.TemporaryDirectory() as out:
            for who in ("adam", "eve"):
                base = ["blender", "--background", "--factory-startup", "-t", "1"]
                script = ["--python-exit-code", "1", "--python"]
                subprocess.run(base + script + [str(armature.HERE / "build_human.py"),
                               "--", who, out, "--blend"], check=True, timeout=90)
                asset = Path(out) / who
                saved = json.loads(asset.with_suffix(".manifest.json").read_text())
                self.assertEqual(saved, build_human.load_asset(who))
                probe = Path(__file__).with_name("blender_human_armature_probe.py")
                subprocess.run(base + [str(asset.with_suffix(".blend"))] + script +
                               [str(probe), "--", str(asset.with_suffix(".manifest.json"))],
                               check=True, timeout=90)


if __name__ == "__main__":
    unittest.main()
