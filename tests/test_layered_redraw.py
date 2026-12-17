"""A figure drawn in layers has every bone and joint drawn again on
every frame, so that Manim does not paint a part of it once for a whole
``play`` (a far arm left behind, bare, beside its sleeve)."""
from types import SimpleNamespace

from manim import Dot, Line, VGroup

from pam import wardrobe as W


def _figure():
    joints = ("lshoulder", "lelbow", "lwrist", "rshoulder", "relbow",
              "rwrist", "torso")
    dots = {j: Dot() for j in joints}
    lines = {("lshoulder", "lelbow"): Line(), ("lelbow", "lwrist"): Line(),
             ("rshoulder", "relbow"): Line(), ("relbow", "rwrist"): Line()}
    return SimpleNamespace(dots=dots, lines=lines, group=VGroup(), depth=0.0,
                           facing=1)


def _parts(fig):
    return list(fig.lines.values()) + list(fig.dots.values())


def test_layered_figure_is_redrawn_and_unlayered_is_not():
    fig = _figure()
    sleeve = W.band_mob("s.l", "sleeves", part="l")
    W.layer_figure(fig, [("sleeves", "l", sleeve, 0)])
    assert fig.pam_layered
    assert all(W._redraw in m.get_updaters() for m in _parts(fig))
    W.layer_figure(fig, [("sleeves", "l", sleeve, 0)])     # once only
    assert all(m.get_updaters().count(W._redraw) == 1 for m in _parts(fig))
    W.layer_figure(fig, [])
    assert not fig.pam_layered
    assert not any(W._redraw in m.get_updaters() for m in _parts(fig))


def test_figure_without_layers_is_left_alone():
    fig = _figure()
    W.layer_figure(fig, [])
    assert not any(m.get_updaters() for m in _parts(fig))
