"""Exercise cache decisions through ./pam-review without rendering a film."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def review(tmp_path, monkeypatch):
    for name in ("pam-review", "pam_review_cache.py", "pam_player.py"):
        shutil.copy2(ROOT / name, tmp_path / name)
    monkeypatch.chdir(tmp_path)
    project = Path("projects/demo")
    (project / "source").mkdir(parents=True)
    (project / "project.json").write_text("{}")
    (project / "source/script.fountain").write_text("INT. ROOM - DAY\n")
    (project / "scene1.json").write_text('[{"action":"wait","rt":1}]')
    (project / "scene2.json").write_text('[{"action":"say","sound":"voice.wav"}]')
    (project / "voice.wav").write_bytes(b"original")
    Path("fountain2pam.py").write_text("# project freshness is tested by fountain2pam")
    Path("fountain2latex.py").write_text("""
from pathlib import Path
import sys
Path(sys.argv[-1]).write_text('tex')
""")
    Path("pam_markers.py").write_text("""
from pathlib import Path
import sys
Path("joined.txt").write_text("\\n".join(sys.argv[2:4]))
for name in ("Test.mp4", "Test_review.mp4", "Test.fcpxml", "Test.srt"):
    Path(name).write_text('joined')
""")
    tools = Path("tools").resolve()
    tools.mkdir()

    def stub(name, src):
        path = tools / name
        path.write_text("#!" + sys.executable + "\n" + src)
        path.chmod(0o755)

    stub("manim", """
import json
import os
from pathlib import Path
import sys

args = sys.argv[1:]
if args == ["--version"]:
    print("test Manim")
    sys.exit(0)
scene = Path(os.environ["PAM_SCRIPT"])
name = args[args.index("-o") + 1]
vol = Path(args[args.index("--media_dir") + 1])
out = vol / "videos/pam_player" / "test"
out.mkdir(parents=True, exist_ok=True)
if Path("fail-" + scene.stem).exists():
    sys.exit(1)
(out / name).write_bytes(scene.read_bytes())
(out / name.replace(".mp4", ".markers.json")).write_text(json.dumps({
    "pam_markers": 1, "scene": scene.stem, "fps": 15, "frames": 15, "markers": [],
}))
sidecar = scene.with_name("pam_sidecar.json")
if sidecar.is_file():
    blocks = json.loads(sidecar.read_bytes())
    cont = blocks[0]
    previous = cont["ledger"].get("scene1", {}).get("props", {})
    result = json.loads(scene.read_bytes())[0].get("closing", previous)
    cont["ledger"][scene.stem] = {"props": result}
    sidecar.write_text(json.dumps(blocks))
""")
    stub("pdflatex", 'from pathlib import Path\nPath("Test_review.pdf").write_text("pdf")\n')
    stub("ffmpeg", 'print("test ffmpeg")\n')
    stub("ffprobe", 'print("test ffprobe")\n')
    stub("fc-list", "pass\n")
    # pam-review requires Pillow; CI renders or stubs need not install it.
    Path("PIL.py").touch()
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    monkeypatch.setenv("PATH", f"{tools}:{Path(sys.executable).parent}:/usr/bin:/bin")
    monkeypatch.setenv("HOME", str(tmp_path))

    def run(*flags, ok=True):
        p = subprocess.run(
            ["./pam-review", "demo", "Test", "Test", "--f2l", str(tmp_path), *flags],
            text=True, capture_output=True, check=False,
        )
        assert (p.returncode == 0) == ok, p.stdout + p.stderr
        return p.stdout + p.stderr

    return project, run


def assert_scenes(log, render=(), reuse=()):
    for index in (1, 2):
        assert (f"rendering scene {index} of 2" in log) == (index in render), log
        assert (f"reusing scene {index} of 2" in log) == (index in reuse), log


def test_entry_point_reuses_only_unchanged_pairs(review):
    project, run = review
    flags = ("--reuse-unchanged",)
    assert_scenes(run(*flags), render=(1, 2))
    assert_scenes(run(*flags), reuse=(1, 2))
    assert Path("Test_review.pdf").is_file()
    assert Path("joined.txt").read_text().splitlines() == [
        "media_demo_1/videos/pam_player/test/scene1.mp4",
        "media_demo_2/videos/pam_player/test/scene2.mp4",
    ]
    (project / "scene1.json").write_text('[{"action":"wait","rt":2}]')
    assert_scenes(run(*flags), render=(1,), reuse=(2,))
    (project / "voice.wav").write_bytes(b"new recording")
    assert_scenes(run(*flags), render=(2,), reuse=(1,))
    Path("media_demo_2/videos/pam_player/test/scene2.markers.json").write_text("{}")
    assert_scenes(run(*flags), render=(2,), reuse=(1,))
    assert_scenes(run(*flags, "--quality", "l"), render=(1, 2))
    assert_scenes(run(*flags, "--quality", "l", "--fps", "30"), render=(1, 2))
    assert_scenes(run(), render=(1, 2))
    assert_scenes(run("--join-only"))
    assert_scenes(run(*flags), render=(1, 2))
    assert "cannot be combined" in run(*flags, "--join-only", ok=False)


def test_continuity_propagates_only_when_carried_state_changes(review):
    project, run = review
    (project / "pam_sidecar.json").write_text(json.dumps([
        {"action": "continuity", "scenes": ["scene1", "scene2"], "ledger": {}},
    ]))
    scene = project / "scene1.json"
    scene.write_text('[{"action":"wait","rt":1,"closing":{"hat":"on"}}]')
    flags = ("--reuse-unchanged",)
    assert_scenes(run(*flags), render=(1, 2))
    assert_scenes(run(*flags), reuse=(1, 2))
    scene.write_text('[{"action":"wait","rt":2,"closing":{"hat":"on"}}]')
    assert_scenes(run(*flags), render=(1,), reuse=(2,))
    scene.write_text('[{"action":"wait","rt":2,"closing":{"hat":"off"}}]')
    assert_scenes(run(*flags), render=(1, 2))
    assert_scenes(run(*flags), reuse=(1, 2))


def test_failed_render_cannot_leave_a_cache_hit(review):
    project, run = review
    flags = ("--reuse-unchanged",)
    run(*flags)
    (project / "scene2_prompts.json").write_text('{"scenes":[]}')
    Path("fail-scene2").touch()
    assert_scenes(run(*flags, ok=False), render=(2,), reuse=(1,))
    assert not Path("media_demo_2/.pam-review-cache.json").exists()
    Path("fail-scene2").unlink()
    assert_scenes(run(*flags), render=(2,), reuse=(1,))
