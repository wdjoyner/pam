"""Numerical and opt-in Blender regression checks for Adam's seat."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from library.blender.human.spatial_correctives import corrected_offsets, compact_basis

BLENDER = os.environ.get("BLENDER") or shutil.which("blender")
BPY = importlib.util.find_spec("bpy") is not None
BUILD = ROOT/"library/blender/adam/build_adam.py"
PROBE = ROOT/"tests/blender_adam_probe.py"


class SpatialKernel(unittest.TestCase):
    def test_identity(self):
        v = np.array([[.1,0,0],[0,.2,0]])
        c = np.zeros_like(v)
        w = np.array([[.5,.5],[1,0]])
        t = np.repeat(np.eye(4)[None,:,:],2,axis=0)
        d,miss = corrected_offsets(v,c,w,t)
        np.testing.assert_allclose(d,0,atol=1e-12)
        self.assertLess(miss,1e-12)

    def test_oblique_bend_and_stretch(self):
        # Different rotations on several axes, not a local Z hinge.
        a = np.radians(65)
        R = np.array([[np.cos(a),0,np.sin(a)],[0,1,0],
                      [-np.sin(a),0,np.cos(a)]])
        t = np.repeat(np.eye(4)[None,:,:],2,axis=0)
        t[1,:3,:3] = R@np.diag([1.,1.4,1.])
        v = np.array([[.1,0,0],[0,.1,0],[0,0,.1]])
        w = np.tile([.5,.5],(3,1))
        d,miss = corrected_offsets(v,np.zeros_like(v),w,t)
        self.assertLess(miss,1e-9)
        actual = (v+d)@((t[0,:3,:3]+t[1,:3,:3])/2).T
        np.testing.assert_allclose(np.linalg.norm(actual,axis=1),.1,atol=1e-9)

    def test_singular_and_bad_weights(self):
        t = np.repeat(np.eye(4)[None,:,:],2,axis=0)
        t[1,:3,:3] = np.diag([-1,-1,1])
        v = np.array([[1.,0,0]])
        d,miss = corrected_offsets(v,np.zeros_like(v),[[.5,.5]],t)
        self.assertTrue(np.isfinite(d).all())
        self.assertLessEqual(np.linalg.norm(d),.45+1e-12)
        self.assertGreater(miss,.1)
        with self.assertRaises(ValueError):
            corrected_offsets(v,np.zeros_like(v),[[.5,.6]],t)

    def test_compact_basis(self):
        rng = np.random.default_rng(10)
        a = rng.normal(size=(12,3))
        b = rng.normal(size=(3,8,3))
        samples = np.einsum("ij,jkl->ikl",a,b)
        keys,coeffs,error = compact_basis(samples,rank=3,tolerance=1e-10)
        self.assertEqual(len(keys),3)
        np.testing.assert_allclose(np.einsum("ij,jkl->ikl",
            np.asarray(coeffs).T,keys),samples,atol=1e-10)
        self.assertLess(error,1e-10)
        self.assertLessEqual(np.abs(coeffs).max(),1.)
        _,_,short_error = compact_basis(samples,rank=1)
        self.assertGreater(short_error,0.)


@unittest.skipUnless(BLENDER or BPY,"Set BLENDER or install bpy")
class AdamSeat(unittest.TestCase):
    def run_script(self,script,*args):
        cmd = [BLENDER,"-b","--factory-startup","--python-exit-code","1","-P"] if BLENDER and not BPY else [sys.executable]
        subprocess.run([*cmd,str(script),"--",*map(str,args)],cwd=ROOT,check=True)

    def check_study(self,look,lift,trace=None,actor=None):
        with tempfile.TemporaryDirectory() as tmp:
            extra = ["--lift"] if lift else []
            if trace:
                extra += ["--trace",str(trace),"--actor",actor]
            self.run_script(BUILD,tmp,"--look",look,*extra)
            out = Path(tmp)/look/("lift" if lift else "planar")
            # In the lifted golden walk a shin passes through the rigid
            # chair. Keep probing it, including the actual surface overlaps.
            strict = [] if trace and lift else ["--strict"]
            self.run_script(PROBE,out/"adam.blend",*strict)
            qa = json.loads((out/"qa.json").read_text())
            self.assertGreater(len(qa["frames"]),0)
            self.assertGreater(qa["seek_frames"],0)
            for row in qa["frames"]:
                self.assertEqual(row["self_hits"]+row["inner_self_hits"],0,row)
                self.assertEqual(row["skin_intersections"]+row["projected_skin_leaks"],0,row)
                self.assertLess(row["projected_joint_error"],.002,row)
                if row["frame"] in qa["geometry_flags"]:
                    collisions = [c for c in row["chair"] if c["triangles"] or c["skin_hits"]]
                    self.assertTrue(collisions,row)
                    for contact in collisions:
                        self.assertIn("lknee-lankle",contact["bone_crossings"],row)
            report = json.loads((out/"build.json").read_text())
            for side in report["reports"].values():
                for mesh in side["layers"]:
                    self.assertLessEqual(mesh["keys"],16)
                    self.assertTrue(np.isfinite(mesh["bind_residual"]))
                    self.assertTrue(np.isfinite(mesh["posed_residual"]))
                    if not trace:
                        self.assertLess(mesh["posed_residual"],.003)
            if not trace:
                self.assertEqual({r["side"] for r in qa["frames"]},{"right","left"})
                self.assertEqual(len(qa["frames"]),len(report["labels"]))
                self.assertTrue(any(r["knee"]==52.5 for r in report["labels"]))
                for row in qa["frames"]:
                    self.assertGreater(min(row["joint_area"].values()),0,row)
            else:
                self.assertTrue(any(r["chair"] for r in qa["frames"]))
            print("Geometry flags (review, not a passing geometry certificate):",
                  qa["geometry_flags"])

    def test_planar(self):
        self.check_study("paint",False)

    def test_lift_fabric(self):
        self.check_study("fabric",True)

    def test_golden_planar(self):
        self.check_study("paint",False,ROOT/"tests/golden/action_sit_on.trace.json","small")

    def test_golden_lift(self):
        self.check_study("paint",True,ROOT/"tests/golden/action_sit_on.trace.json","large")


if __name__=="__main__":
    unittest.main()
