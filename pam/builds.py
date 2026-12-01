"""
PAM — Pose And Motion library for the humanoid skeleton graph.

version 0.9.8

builds.py
~~~~~~~~~
Body-type presets.  A "build" defines proportional overrides for the
skeleton (shoulder width, hip width, limb lengths, head size …) and
a default colour palette.

Three built-in presets:

  • ``default``  — the original PAM proportions (blue palette).
  • ``narrow``   — narrower shoulders and hips, slightly shorter
                   limbs (warm rose/coral palette).
  • ``broad``    — wider shoulders, same hips, slightly longer
                   limbs (cool teal/green palette).

A build is a plain dict with two top-level keys:

  ``"proportions"`` — keyword overrides fed to ``front_pose()`` and
      used as scale factors for ``side_pose()``-based keyframes.

  ``"style"``       — default colour/size overrides (same keys as
      ``DEFAULT_STYLE`` in ``figure.py``).

Users can supply a custom dict in the same format, or start from a
preset and tweak individual keys.
"""

from copy import deepcopy

# ─────────────────────────────────────────────────────────────────────────────
#  PROPORTIONS — fed to front_pose(); side_pose() shares the y-values
#  and uses narrower shoulder widths by convention.
# ─────────────────────────────────────────────────────────────────────────────

_DEFAULT_PROPORTIONS = dict(
    head_y=3.00, neck_y=2.30,
    shoulder_w=0.80, shoulder_y=1.70,
    torso_y=0.70,
    elbow_w=1.30, elbow_y=0.70,
    wrist_w=1.50, wrist_y=-0.10,
    hip_w=0.45, hip_y=-0.30,
    knee_w=0.50, knee_y=-1.50,
    ankle_w=0.52, ankle_y=-2.60,
    # side-view shoulder half-width (used by side_pose and keyframes)
    side_shoulder_hw=0.15,
    # head/node radii (visual, not positional)
    head_radius=0.28,
    node_radius=0.14,
)

_NARROW_PROPORTIONS = dict(
    head_y=3.00, neck_y=2.30,
    shoulder_w=0.60, shoulder_y=1.70,
    torso_y=0.70,
    elbow_w=1.05, elbow_y=0.70,
    wrist_w=1.20, wrist_y=-0.10,
    hip_w=0.40, hip_y=-0.30,
    knee_w=0.42, knee_y=-1.50,
    ankle_w=0.44, ankle_y=-2.60,
    side_shoulder_hw=0.10,
    head_radius=0.26,
    node_radius=0.12,
)

_ALIEN_PROPORTIONS = dict(
    # ~0.8× human height, wide torso (shoulder_w ≈ hip_w * 1.1, no belly gap)
    head_y=2.50, neck_y=1.85,
    shoulder_w=1.10, shoulder_y=1.35,
    torso_y=0.30,                        # male: bar sits low
    torso_bar_scale=1.10,                # male: bar wide (wider than hips)
    elbow_w=1.60, elbow_y=0.55,
    wrist_w=1.80, wrist_y=-0.05,
    hip_w=1.00,   hip_y=-0.20,           # wide hips ≈ shoulder width
    knee_w=1.05,  knee_y=-1.20,
    ankle_w=1.08, ankle_y=-2.10,
    side_shoulder_hw=0.18,
    head_radius=0.30,
    node_radius=0.14,
)

_ALIEN_FEMALE_PROPORTIONS = dict(
    # Slightly narrower shoulders/arms than the default alien,
    # larger head radius — otherwise identical alien geometry.
    head_y=2.50, neck_y=1.85,
    shoulder_w=0.95, shoulder_y=1.35,    # narrower than 1.10
    torso_y=0.80,                        # female: bar sits high
    torso_bar_scale=0.85,                # female: bar narrower than hips
    elbow_w=1.40, elbow_y=0.55,          # narrower arms
    wrist_w=1.60, wrist_y=-0.05,
    hip_w=1.00,   hip_y=-0.20,           # same wide hips
    knee_w=1.05,  knee_y=-1.20,
    ankle_w=1.08, ankle_y=-2.10,
    side_shoulder_hw=0.16,
    head_radius=0.34,                    # larger head
    node_radius=0.13,
)

_BROAD_PROPORTIONS = dict(
    head_y=3.00, neck_y=2.30,
    shoulder_w=0.95, shoulder_y=1.70,
    torso_y=0.70,
    elbow_w=1.50, elbow_y=0.70,
    wrist_w=1.70, wrist_y=-0.10,
    hip_w=0.48, hip_y=-0.30,
    knee_w=0.55, knee_y=-1.50,
    ankle_w=0.57, ankle_y=-2.60,
    side_shoulder_hw=0.18,
    head_radius=0.30,
    node_radius=0.15,
)

# ─────────────────────────────────────────────────────────────────────────────
#  DEFAULT STYLE PALETTES
# ─────────────────────────────────────────────────────────────────────────────

_ALIEN_STYLE = dict(
    edge_color      = "#4db87a",   # Venusian green
    node_color      = "#1a3a28",
    node_stroke     = "#7ddba0",
    head_color      = "#0e2418",
    head_stroke     = "#a0e8b8",
    head_label      = "v₀",
    head_font       = "Courier New",
    head_font_sz    = 14,
    edge_width      = 2.5,
    highlight_color = "#a0e8b8",
)

_DEFAULT_STYLE = dict(
    edge_color      = "#3a7bd5",
    node_color      = "#1e3a5f",
    node_stroke     = "#5b9cf6",
    head_color      = "#0d2340",
    head_stroke     = "#7ec8ff",
    head_label      = "v₀",
    head_font       = "Courier New",
    head_font_sz    = 14,
    edge_width      = 2.5,
    highlight_color = "#7ec8ff",
)

_NARROW_STYLE = dict(
    edge_color      = "#d46a6a",
    node_color      = "#4a1a1a",
    node_stroke     = "#f09999",
    head_color      = "#3a0a0a",
    head_stroke     = "#f4aaaa",
    head_label      = "v₀",
    head_font       = "Courier New",
    head_font_sz    = 14,
    edge_width      = 2.5,
    highlight_color = "#ffcccc",
)

_BROAD_STYLE = dict(
    edge_color      = "#2a9d8f",
    node_color      = "#1a3a35",
    node_stroke     = "#6ec6b8",
    head_color      = "#0a2a25",
    head_stroke     = "#88ddcc",
    head_label      = "v₀",
    head_font       = "Courier New",
    head_font_sz    = 14,
    edge_width      = 2.5,
    highlight_color = "#b0eedb",
)

# ─────────────────────────────────────────────────────────────────────────────
#  BUILD PRESETS
# ─────────────────────────────────────────────────────────────────────────────

BUILDS = {
    "default": {
        "proportions": _DEFAULT_PROPORTIONS,
        "style":       _DEFAULT_STYLE,
    },
    "narrow": {
        "proportions": _NARROW_PROPORTIONS,
        "style":       _NARROW_STYLE,
    },
    "broad": {
        "proportions": _BROAD_PROPORTIONS,
        "style":       _BROAD_STYLE,
    },
    "alien": {
        "proportions": _ALIEN_PROPORTIONS,
        "style":       _ALIEN_STYLE,
    },
    "alien_female": {
        "proportions": _ALIEN_FEMALE_PROPORTIONS,
        "style":       _ALIEN_STYLE,
    },
}


# Other names a screenplay may use for a build (Phase C1).  A Fountain
# CHARACTER line says ``build=medium`` or ``build=stocky``; these are
# the human builds they stand for.  (A quadruped has no builds yet: the
# dog's own proportions stand for every one; see QUADRUPED_BUILDS.)
BUILD_ALIASES = {
    "medium": "default",
    "average": "default",
    "stocky": "broad",
    "slim": "narrow",
    "thin": "narrow",
}

# Build names a quadruped may be given.  Until Phase C5 adds quadruped
# builds, each is drawn as the dog is; the name is kept in the cast so
# that a later build can take it over.
QUADRUPED_BUILDS = ("default", "medium", "stocky", "slim", "small",
                    "large", "non-humanoid")


def resolve_build(name: str) -> str:
    """The build preset *name* stands for (an alias, or itself)."""
    key = str(name).lower().strip()
    return BUILD_ALIASES.get(key, key)


def get_build(name: str) -> dict:
    """Return a deep copy of a named build preset (or of the preset an
    alias in BUILD_ALIASES stands for)."""
    key = resolve_build(name)
    if key not in BUILDS:
        raise ValueError(
            f"Unknown build '{name}'.  Available: {sorted(BUILDS.keys())}"
            f" and the aliases {sorted(BUILD_ALIASES)}"
        )
    return deepcopy(BUILDS[key])
