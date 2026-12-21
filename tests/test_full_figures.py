"""Run the 10f saved-file checks with PAM_FIGURES_DIR pointing at a film build."""
import os
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.fixture(scope="module")
def film():
    if not os.getenv("PAM_FIGURES_DIR"):
        pytest.skip("Set PAM_FIGURES_DIR to the 10f Scene 1 output directory")
    pytest.importorskip("bpy")
    return Path(os.environ["PAM_FIGURES_DIR"]).resolve()


def check(name, *paths):
    script = Path(__file__).with_name("blender_figure_"+name+".py")
    subprocess.run([sys.executable, str(script), *paths], check=True)


@pytest.mark.parametrize("look", ["paint", "fabric"])
def test_hair(film, look):
    check("hair", film/(look+".blend"))


def test_contacts(film):
    check("contacts", film/"paint.blend")


def test_walk(film):
    check("walk", film)


def test_layers(film):
    check("layers", film/"paint.blend", film/"probe"/"skin_probe.json")


def test_motion(film):
    check("motion", film/"paint.blend")


def test_head_turn(film):
    check("head_turn", film/"paint.blend")
