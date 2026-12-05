"""
trace2blender.py runs in Blender's own Python (Dec 2026).

Blender 5.x does not put the folder of a ``--python`` script on
``sys.path``, and Blender's Python has no Manim, so ``import pam`` (whose
``__init__`` needs Manim) fails there.  On Blender 5.3 the build stopped
with ``ModuleNotFoundError: No module named 'trace_replay'`` for any trace
with an animal in it.  Now the script puts its own folder on the path and
loads the pam modules it needs (props_library) by their path.

This test loads trace2blender.py the way Blender does: from another
folder, with nothing of PAM on the path and ``import manim`` failing.

    python -m pytest tests/test_blender_imports.py
"""
from __future__ import annotations

import subprocess
import sys
import textwrap

import trace_tools as tt


def test_trace2blender_imports_without_manim_or_its_folder(tmp_path):
    stub = tmp_path / "stub"
    stub.mkdir()
    (stub / "manim.py").write_text(
        "raise ImportError(\"no Manim in Blender's Python\")\n")
    script = tt.REPO / "trace2blender.py"
    code = textwrap.dedent(f"""
        import importlib.util, sys
        sys.path.insert(0, {str(stub)!r})
        spec = importlib.util.spec_from_file_location("t2b", {str(script)!r})
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        import trace_replay
        assert trace_replay.Replay
        pl = m.pam_module("props_library")
        assert pl.describe("punch_card") is not None
        try:
            import pam
        except ImportError:
            pass
        else:
            raise AssertionError("pam imported without Manim")
        print("ok")
    """)
    # -I: no PYTHONPATH and no script folder on the path, as in Blender
    r = subprocess.run([sys.executable, "-I", "-c", code], cwd=tmp_path,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0 and r.stdout.strip() == "ok", r.stderr[-2000:]
