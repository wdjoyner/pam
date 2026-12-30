"""
pam.acting_poses — poses for acting, built on each figure's own build.

Milestone 6 of *PAM: The Road to Blender* (the complete Manim
performance of *Abraham and Isaac, Revisited*).  A figure acts with its
arms and head: it counts on its fingers, stares at its hand, holds a
magazine up beside its head.  The poses in ``pam/poses.py`` are written
for the default proportions, and a ``broad`` or ``narrow`` figure that
morphs into one of them takes on the default shoulders and hips for the
length of the pose.  The poses here are written instead as changes to
a *base* pose of the figure's own build (its ``standing_side``,
``standing_front`` or ``sitting_down``; Stage 6c adds
``lying_flat_right``), so they keep its proportions.

A pose is::

    "count_hand": {"base": "standing_side",
                   "set": {"lwrist": ("lshoulder", 0.80, -0.35),
                           "rwrist": ("rshoulder", 0.70, -0.15)}}

``set`` gives a joint's new place, either ``(other joint, dx, dy)``,
the base pose's *other joint* moved by ``(dx, dy)``, or ``("abs", x,
y)``, a place in pose units.  ``move`` gives ``{joint: (dx, dy)}``
moves of a joint of the base and, with ``"lower"``, of everything above
the hips (a crouch).  When a wrist or an ankle is set and its elbow or
knee is not, the elbow or knee is solved so that both bones keep the
lengths they have in the base, bent to the side they are bent in the
base (the analytic two-bone solution of ``pam/constraints.py``).  A
target out of reach gets a straight limb pointing at it.

Stage 6b adds two keys, for crawling, sitting and lying back.
``bend`` pitches everything above the hips forward by that many degrees
(toward +x; negative: back) about the middle of the hips, before the
``set`` places are measured, so that the bones of the trunk keep their
lengths.  ``bends`` chooses which way a solved elbow or knee bends,
``{end joint: +1 or -1}`` (+1: to the left of the line from the root to
the end, which for a knee going down and forward in a side pose is
forward), when the base pose is too straight to say.  A knee is solved
whenever its ankle is set.

Side poses face stage right (+x), as every side pose of PAM does.  Each
pose also has a mirror, ``<name>_left``, that faces stage left (the
same pose with x negated; every joint keeps its name).  So does the
build's ``standing_side``: ``standing_side_left``.

The names are added to ``pam.poses.POSES`` (built on the default
proportions, for the validator and for code without a figure), and
``pam.actions._resolve_pose`` builds them on the figure's own base
when it has a figure.  Nothing that does not name one of them is
changed.
"""
from __future__ import annotations

import math

import numpy as np

LOWER = ("lhip", "rhip", "lknee", "rknee", "lankle", "rankle")
ARMS = (("lshoulder", "lelbow", "lwrist"), ("rshoulder", "relbow", "rwrist"))
LEGS = (("lhip", "lknee", "lankle"), ("rhip", "rknee", "rankle"))


def _p(x, y):
    return np.array([float(x), float(y), 0.0])


# ── the poses ─────────────────────────────────────────────────────────────
#
# Abraham's (side, facing his son).  Isaac's (front).  Abraham in Scene 1
# (seated on a rock, front, writing).

ACTING_POSES = {
    # ── side poses ───────────────────────────────────────────────────
    # one hand up in front of the chest, the other just above it: ready
    # to tick items off on the fingers (tic "count_tap_r")
    "count_hand": {"base": "standing_side", "set": {
        "lwrist": ("lshoulder", 0.85, -0.40),
        "rwrist": ("rshoulder", 0.70, 0.10)}},
    # the counting hand raised in front of the face, stared at
    "stare_hand": {"base": "standing_side", "set": {
        "lwrist": ("lshoulder", 0.80, 1.20),
        "head":   ("head", 0.12, -0.06),
        "rwrist": ("rshoulder", 0.35, -1.45)}},
    # a finger pointing up (at God)
    "point_up": {"base": "standing_side", "set": {
        "rwrist": ("rshoulder", 0.40, 1.65)}},
    # a raised finger toward the other person: "Watch that attitude"
    "wag_finger": {"base": "standing_side", "set": {
        "rwrist": ("rshoulder", 1.00, 0.30)}},
    # both palms up and forward: an appeal
    "palms_up": {"base": "standing_side", "set": {
        "lwrist": ("lshoulder", 0.95, -0.80),
        "rwrist": ("rshoulder", 1.05, -0.62)}},
    # a hand to the chin: thinking it over
    "chin_hand": {"base": "standing_side", "set": {
        "rwrist": ("rshoulder", 0.30, 0.62),
        "head":   ("head", 0.04, -0.04)}},
    # both hands clapped over the mouth (Balaam's unwanted blessing,
    # Balak and Balaam Draft 6)
    "hands_mouth": {"base": "standing_side", "set": {
        "rwrist": ("rshoulder", 0.36, 0.70),
        "lwrist": ("lshoulder", 0.42, 0.64),
        "head":   ("head", -0.03, 0.03)}},
    # climbing a flight of steps, seen from in front or from behind
    # (The Donkey and Balaam, the Donkey's view up the steps): one knee
    # raised onto the next tread (the thigh foreshortened), the other
    # arm swung up; alternate them with "morph" and "dy"
    "climb_front_l": {"base": "standing_front", "set": {
        "lknee":  ("abs", -0.55, -0.95),
        "lankle": ("abs", -0.55, -1.75),
        "rwrist": ("abs", 1.30, 0.25),
        "lwrist": ("abs", -1.45, -0.35)}},
    "climb_front_r": {"base": "standing_front", "set": {
        "rknee":  ("abs", 0.55, -0.95),
        "rankle": ("abs", 0.55, -1.75),
        "lwrist": ("abs", -1.30, 0.25),
        "rwrist": ("abs", 1.45, -0.35)}},
    # a thumb over the shoulder, at the way out behind him: "Come on."
    "thumb_back": {"base": "standing_side", "set": {
        "rwrist": ("rshoulder", -1.70, -0.10)}},
    # a hand at the satchel on his left hip
    "reach_satchel": {"base": "standing_side", "set": {
        "rwrist": ("lhip", 0.10, 0.05)}},
    # one hand held out in front, at chest height: offering something
    "offer_r": {"base": "standing_side", "set": {
        "rwrist": ("rshoulder", 1.10, -0.30)}},
    # both hands in front at waist height: holding something low
    "hands_low": {"base": "standing_side", "set": {
        "lwrist": ("lshoulder", 0.80, -1.25),
        "rwrist": ("rshoulder", 0.75, -1.15)}},
    # a little crouch to pick something up from the floor
    "stoop_pick": {"base": "standing_side", "move": {"lower": (0.0, -0.45),
                                                     "head": (0.25, -0.10)},
                   "set": {"rwrist": ("rankle", 0.55, 1.05),
                           "lwrist": ("lankle", 0.30, 1.20)}},

    # ── front poses (Isaac) ──────────────────────────────────────────
    # the phone held up at the chest in the right hand, head bent to it
    "phone_check": {"base": "standing_front", "set": {
        "rwrist": ("rshoulder", -0.70, -0.60),
        "head":   ("head", 0.10, -0.18)}},
    # the right hand up beside the head: showing something off
    "hold_up_r": {"base": "standing_front", "set": {
        "rwrist": ("rshoulder", 0.45, 1.20)}},
    # both hands at the cheeks, head back: a wail
    "hands_cheeks": {"base": "standing_front", "set": {
        "lwrist": ("head", -0.55, -0.45),
        "rwrist": ("head", 0.55, -0.45),
        "head":   ("head", 0.0, 0.12)}},
    # hands on the hips
    "hands_hips": {"base": "standing_front", "set": {
        "lwrist": ("lhip", -0.40, 0.20),
        "rwrist": ("rhip", 0.40, 0.20)}},
    # looking down to his right (stage left), at someone small
    "look_down_l": {"base": "standing_front", "set": {
        "head": ("head", -0.30, -0.22)}},
    # looking off to his left (stage right), at something beside him
    "look_side_r": {"base": "standing_front", "set": {
        "head": ("head", 0.30, -0.10)}},
    # the right forefinger up: an idea
    "finger_up_r": {"base": "standing_front", "set": {
        "rwrist": ("rshoulder", 0.20, 1.35),
        "head":   ("head", 0.0, 0.06)}},
    # a deep squat, hands down at a weight on the floor
    "lift_squat": {"base": "standing_front", "move": {"lower": (0.0, -0.95)},
                   "set": {"lwrist": ("lshoulder", -0.20, -1.85),
                           "rwrist": ("rshoulder", 0.20, -1.85)}},
    # the weight held at the chest
    "lift_chest": {"base": "standing_front", "set": {
        "lwrist": ("lshoulder", 0.05, 0.10),
        "rwrist": ("rshoulder", -0.05, 0.10)}},
    # the weight held overhead, arms straight up
    "lift_overhead": {"base": "standing_front", "set": {
        "lwrist": ("lshoulder", -0.25, 1.85),
        "rwrist": ("rshoulder", 0.25, 1.85),
        "head":   ("head", 0.0, 0.04)}},
    # ── Milestone 12b: a weight resting on the front of the shoulders, a
    # hand on each end of it (Isaac's barbell): his right hand (on the
    # left as we see him) holds the end, his left is under the other.
    "yoke": {"base": "standing_front", "set": {
        "lelbow": ("lshoulder", -0.342, -0.625),
        "relbow": ("rshoulder", 0.364, -0.8375),
        "lwrist": ("lshoulder", 0.027, 0.075),
        "rwrist": ("rshoulder", 0.0815, -0.10)}},
    # ... looking off to his left (stage right), as look_side_r does
    "yoke_look_r": {"base": "standing_front", "set": {
        "lelbow": ("lshoulder", -0.342, -0.625),
        "relbow": ("rshoulder", 0.364, -0.8375),
        "lwrist": ("lshoulder", 0.027, 0.075),
        "rwrist": ("rshoulder", 0.0815, -0.10),
        "head":   ("head", 0.30, -0.10)}},
    # ... in profile: the weight has turned with him, so its near end is
    # in front of his chest and both hands are under it.
    "yoke_side": {"base": "standing_side", "set": {
        "lelbow": ("neck", 0.08, -1.55),
        "relbow": ("neck", 0.17, -1.58),
        "lwrist": ("neck", 0.37, -0.81),
        "rwrist": ("neck", 0.37, -0.81)}},
    # something carried under the right arm
    "tuck_r": {"base": "standing_front", "set": {
        "rwrist": ("rhip", 0.55, 0.45)}},

    # ── seated, front (Abraham on his rock, Scene 1) ─────────────────
    # the scroll open on the lap in the left hand, the quill over it
    "sit_write": {"base": "sitting_down", "set": {
        "lwrist": ("abs", -0.55, -0.45),
        "rwrist": ("abs", 0.40, -0.32)}},
    # the right hand across to the satchel on his left hip
    "sit_reach_satchel": {"base": "sitting_down", "set": {
        "lwrist": ("abs", -0.55, -0.45),
        "rwrist": ("lhip", 0.10, -0.08),
        "head":   ("head", -0.08, -0.08)}},
    # the quill lifted off the page, the scroll still open on the lap
    "sit_admire": {"base": "sitting_down", "set": {
        "lwrist": ("abs", -0.55, -0.45),
        "rwrist": ("rshoulder", 0.45, 0.10),
        "head":   ("head", 0.0, 0.05)}},
    # bent over the scroll, reading it closely
    "sit_study": {"base": "sitting_down", "set": {
        "lwrist": ("abs", -0.55, -0.45),
        "rwrist": ("abs", 0.55, -0.45),
        "head":   ("head", 0.12, -0.28),
        "neck":   ("neck", 0.06, -0.12)}},
    # sitting up straight, arms flung up: startled
    "sit_startle": {"base": "sitting_down", "set": {
        "lwrist": ("lshoulder", -0.55, 0.85),
        "rwrist": ("rshoulder", 0.55, 0.85),
        "head":   ("head", 0.0, 0.18),
        "neck":   ("neck", 0.0, 0.08)}},
    # looking off to his left (stage right), toward the cave
    "sit_look_r": {"base": "sitting_down", "set": {
        "lwrist": ("abs", -0.55, -0.45),
        "rwrist": ("abs", 0.40, -0.32),
        "head":   ("head", 0.28, 0.02)}},

    # ── Stage 6b: Scene 3, the climb (Abraham, side) ─────────────────
    # bent over, hands on his knees: catching his breath
    "catch_breath": {"base": "standing_side",
                     "move": {"lower": (-0.40, -0.35)}, "bend": 66,
                     "bends": {"lankle": 1, "rankle": 1},
                     "set": {"lwrist": ("lknee", 0.28, 0.38),
                             "rwrist": ("rknee", 0.36, 0.34),
                             "head":   ("neck", 0.52, 0.45)}},
    # on hands and knees, crawling (two keyframes, the hands and knees
    # changing over)
    "crawl_a": {"base": "standing_side", "move": {"lower": (0.0, -1.02)},
                "bend": 76, "bends": {"lankle": 1, "rankle": 1},
                "set": {"lankle": ("lhip", -0.85, -1.26),
                        "rankle": ("rhip", -1.15, -1.26),
                        "lwrist": ("lhip", 2.20, -1.23),
                        "rwrist": ("rhip", 1.90, -1.24),
                        "head":   ("head", -0.10, 0.22)}},
    "crawl_b": {"base": "standing_side", "move": {"lower": (0.0, -1.02)},
                "bend": 76, "bends": {"lankle": 1, "rankle": 1},
                "set": {"lankle": ("lhip", -1.15, -1.26),
                        "rankle": ("rhip", -0.85, -1.26),
                        "lwrist": ("lhip", 1.90, -1.24),
                        "rwrist": ("rhip", 2.20, -1.23),
                        "head":   ("head", -0.10, 0.22)}},
    # both hands on a ledge at hip height, one knee coming up onto it
    "climb_reach": {"base": "standing_side", "bend": 22,
                    "bends": {"rankle": 1},
                    "set": {"lwrist": ("lhip", 0.95, 0.05),
                            "rwrist": ("rhip", 1.05, -0.05),
                            "rankle": ("rhip", 0.55, -1.05)}},
    # hunched and heavy-footed, arms hanging: staggering uphill
    "stagger": {"base": "standing_side", "move": {"lower": (0.04, -0.14)},
                "bend": 20, "bends": {"lankle": 1, "rankle": 1},
                "set": {"lwrist": ("lshoulder", 0.35, -1.55),
                        "rwrist": ("rshoulder", 0.22, -1.60),
                        "head":   ("head", 0.08, -0.06)}},
    # standing tall: chin up, a hand on his chest, the other on his hip
    "proud": {"base": "standing_side", "set": {
        "rwrist": ("rshoulder", 0.30, -0.55),
        "lwrist": ("lhip", -0.30, 0.30),
        "head":   ("head", -0.05, 0.08)}},
    # pitching forward off his feet, arms flung out, a foot kicked back
    "topple": {"base": "standing_side", "bend": 38,
               "bends": {"lankle": 1},
               "set": {"lwrist": ("lshoulder", 0.80, 0.85),
                       "rwrist": ("rshoulder", 1.00, 0.50),
                       "lankle": ("lhip", -1.05, -1.75),
                       "head":   ("head", 0.05, 0.12)}},
    # hanging by the collar: arms limp, legs hanging, toes down
    "dangle": {"base": "standing_side", "bends": {"lankle": 1, "rankle": 1},
               "set": {"lwrist": ("lshoulder", 0.30, -1.62),
                       "rwrist": ("rshoulder", 0.45, -1.55),
                       "lankle": ("lhip", 0.20, -2.22),
                       "rankle": ("rhip", -0.05, -2.26),
                       "head":   ("head", 0.10, -0.10)}},
    # ... and pointing up while he hangs: "God will provide."
    "dangle_point_up": {"base": "standing_side",
                        "bends": {"lankle": 1, "rankle": 1},
                        "set": {"lwrist": ("lshoulder", 0.30, -1.62),
                                "rwrist": ("rshoulder", 0.35, 1.62),
                                "lankle": ("lhip", 0.20, -2.22),
                                "rankle": ("rhip", -0.05, -2.26),
                                "head":   ("head", 0.08, 0.04)}},

    # a spring: knees bent, arms swung back (Isaac about to bound)
    "hop_crouch": {"base": "standing_side",
                   "move": {"lower": (-0.12, -0.50)}, "bend": 16,
                   "bends": {"lankle": 1, "rankle": 1},
                   "set": {"lwrist": ("lshoulder", -0.70, -1.30),
                           "rwrist": ("rshoulder", -0.60, -1.35)}},
    # in the air, knees tucked up, arms forward
    "hop_tuck": {"base": "standing_side", "bends": {"lankle": 1,
                                                    "rankle": 1},
                 "set": {"lankle": ("lhip", 0.10, -1.15),
                         "rankle": ("rhip", -0.10, -1.20),
                         "lwrist": ("lshoulder", 0.90, -0.25),
                         "rwrist": ("rshoulder", 0.95, -0.40)}},

    # ── Stage 6b: Scene 4, the altar (side) ──────────────────────────
    # a deep crouch, one hand reaching down in front: putting something
    # on the ground, or picking it up
    "crouch_reach_r": {"base": "standing_side",
                       "move": {"lower": (-0.15, -1.0)}, "bend": 55,
                       "bends": {"lankle": 1, "rankle": 1},
                       "set": {"rwrist": ("rshoulder", 0.60, -1.65),
                               "lwrist": ("lknee", 0.30, 0.35)}},
    # ... with the left hand
    "crouch_reach_l": {"base": "standing_side",
                       "move": {"lower": (-0.15, -1.0)}, "bend": 55,
                       "bends": {"lankle": 1, "rankle": 1},
                       "set": {"lwrist": ("lshoulder", 0.60, -1.65),
                               "rwrist": ("rknee", 0.30, 0.35)}},
    # a foot pushed forward along the ground: a nudge
    "foot_nudge": {"base": "standing_side", "bend": -6,
                   "bends": {"rankle": 1},
                   "set": {"rankle": ("rhip", 1.00, -2.05)}},
    # ── Phase C4a: reaching down to a prop (pam/macros.py) ───────────
    # bent at the waist, the knees a little bent, one hand down in
    # front: a cup on a table at the hips, a book on a low shelf
    "bend_reach_r": {"base": "standing_side", "bend": 45,
                     "move": {"lower": (-0.10, -0.12)},
                     "set": {"rwrist": ("rshoulder", 0.45, -1.62),
                             "lwrist": ("lshoulder", 0.15, -1.55)}},
    "bend_reach_l": {"base": "standing_side", "bend": 45,
                     "move": {"lower": (-0.10, -0.12)},
                     "set": {"lwrist": ("lshoulder", 0.45, -1.62),
                             "rwrist": ("rshoulder", 0.15, -1.55)}},
    # ... further down, the knees bent more: something at the knees
    "bend_low_r": {"base": "standing_side", "bend": 65,
                   "move": {"lower": (-0.18, -0.30)},
                   "bends": {"lankle": 1, "rankle": 1},
                   "set": {"rwrist": ("rshoulder", 0.40, -1.64),
                           "lwrist": ("lshoulder", 0.10, -1.55)}},
    "bend_low_l": {"base": "standing_side", "bend": 65,
                   "move": {"lower": (-0.18, -0.30)},
                   "bends": {"lankle": 1, "rankle": 1},
                   "set": {"lwrist": ("lshoulder", 0.40, -1.64),
                           "rwrist": ("rshoulder", 0.10, -1.55)}},
    # seated sideways on something about knee high, hands on thighs
    "sit_side": {"base": "standing_side", "move": {"lower": (0.0, -1.0)},
                 "bends": {"lankle": 1, "rankle": 1},
                 "set": {"lankle": ("lhip", 1.12, -1.28),
                         "rankle": ("rhip", 1.22, -1.28),
                         "lwrist": ("lhip", 0.70, 0.18),
                         "rwrist": ("rhip", 0.80, 0.18)}},
    # ── Phase C4b: riding (pam/macros.py mount, ride_to, dismount) ───
    # astride a donkey, seen from the side: upright, the legs down the
    # flank with the knees a little forward, both hands low in front on
    # the reins (the hips are kept on the mount's saddle socket)
    "ride_astride": {"base": "standing_side", "bend": -4,
                     "bends": {"lankle": 1, "rankle": 1,
                               "lwrist": -1, "rwrist": -1},
                     "set": {"lankle": ("lhip", 0.30, -1.85),
                             "rankle": ("rhip", 0.40, -1.85),
                             "lwrist": ("lshoulder", 0.75, -0.80),
                             "rwrist": ("rshoulder", 0.85, -0.85)}},
    # ... leaning far forward along the mount's neck, the right hand
    # reaching ahead (a macro's reach from the saddle: Balaam slaps the
    # meter flag between the donkey's ears)
    "ride_lean": {"base": "standing_side", "bend": 55,
                  "bends": {"lankle": 1, "rankle": 1,
                            "lwrist": -1, "rwrist": -1},
                  "set": {"lankle": ("lhip", 0.30, -1.85),
                          "rankle": ("rhip", 0.40, -1.85),
                          "lwrist": ("lshoulder", 0.75, -0.80),
                          "rwrist": ("rshoulder", 1.20, -0.45)}},
    # ... holding out both wrists together, to be tied
    "sit_wrists_out": {"base": "standing_side",
                       "move": {"lower": (0.0, -1.0)},
                       "bends": {"lankle": 1, "rankle": 1},
                       "set": {"lankle": ("lhip", 1.12, -1.28),
                               "rankle": ("rhip", 1.22, -1.28),
                               "lwrist": ("lshoulder", 1.05, -0.52),
                               "rwrist": ("rshoulder", 1.05, -0.62)}},
    # lying back, propped on his elbows, the (tied) hands on his chest,
    # the neck upright
    "recline_elbows": {"base": "standing_side",
                       "move": {"lower": (0.0, -1.0)}, "bend": -60,
                       "bends": {"lankle": 1, "rankle": 1,
                                 "lwrist": -1, "rwrist": -1},
                       "set": {"lankle": ("lhip", 1.30, -1.28),
                               "rankle": ("rhip", 1.40, -1.28),
                               "lwrist": ("lshoulder", 0.80, -0.32),
                               "rwrist": ("rshoulder", 0.80, -0.40),
                               "head":   ("neck", 0.0, 0.70)}},
    # ... and pointing with both (tied) hands
    "recline_point": {"base": "standing_side",
                      "move": {"lower": (0.0, -1.0)}, "bend": -60,
                      "bends": {"lankle": 1, "rankle": 1,
                                "lwrist": -1, "rwrist": -1},
                      "set": {"lankle": ("lhip", 1.30, -1.28),
                              "rankle": ("rhip", 1.40, -1.28),
                              "lwrist": ("lshoulder", 1.55, 0.35),
                              "rwrist": ("rshoulder", 1.55, 0.27),
                              "head":   ("neck", 0.0, 0.70)}},

    # ── Stage 6c: Scene 5, live (side) ───────────────────────────────
    # one hand raised high (holding the knife handle aloft), the other
    # out in front at chest height, counting off what God said
    "raise_count": {"base": "standing_side", "set": {
        "rwrist": ("rshoulder", 0.80, 1.40),
        "lwrist": ("lshoulder", 0.85, -0.25)}},
    # ... and the raised hand thrust higher: "Raise my knife --"
    "raise_high": {"base": "standing_side", "set": {
        "rwrist": ("rshoulder", 0.55, 1.70),
        "lwrist": ("lshoulder", 0.85, -0.25),
        "head":   ("head", -0.04, 0.08)}},
    # a step backward, still facing the way he faces: one foot reaching
    # back, the trunk leaning back a little (backing away)
    # (Phase C4b2) climbing: a knee up for the next step, the trunk
    # leaning a little into the climb, the arms swinging against the
    # legs.  The climb macro puts the feet on the treads; these give the
    # knees, the trunk and the arms.
    "climb_l": {"base": "standing_side", "bend": 8,
                "bends": {"lankle": 1, "rankle": 1},
                "set": {"lankle": ("lhip", 0.30, -0.95),
                        "rankle": ("rhip", -0.12, -1.95),
                        "lwrist": ("lshoulder", -0.32, -1.25),
                        "rwrist": ("rshoulder", 0.42, -1.20)}},
    "climb_r": {"base": "standing_side", "bend": 8,
                "bends": {"lankle": 1, "rankle": 1},
                "set": {"rankle": ("rhip", 0.30, -0.95),
                        "lankle": ("lhip", -0.12, -1.95),
                        "rwrist": ("rshoulder", -0.32, -1.25),
                        "lwrist": ("lshoulder", 0.42, -1.20)}},
    # (Phase C4b2, Balak and Balaam) a low bow, the arms hanging
    "bow": {"base": "standing_side", "bend": 50,
            "set": {"lwrist": ("lshoulder", 0.30, -1.20),
                    "rwrist": ("rshoulder", 0.40, -1.15)}},
    # hopping on the left foot, the right knee up, the arms flung out
    "hop_one": {"base": "standing_side", "move": {"lower": (0.0, 0.10)},
                "bends": {"rankle": 1},
                "set": {"rankle": ("rhip", 0.35, -0.95),
                        "lankle": ("lhip", 0.0, -1.85),
                        "lwrist": ("lshoulder", -0.70, 0.35),
                        "rwrist": ("rshoulder", 0.80, 0.45)}},
    # both hands pushing forward and down: shooing someone back
    "shoo": {"base": "standing_side", "bend": 10,
             "set": {"lwrist": ("lshoulder", 1.05, -0.55),
                     "rwrist": ("rshoulder", 1.15, -0.35)}},
    # a throwing arm cocked back over the shoulder
    "cock_arm": {"base": "standing_side", "bend": -8,
                 "set": {"rwrist": ("rshoulder", -0.55, 0.85),
                         "lwrist": ("lshoulder", 0.80, 0.10)}},
    # the throw let go: the arm flung forward
    "throw_follow": {"base": "standing_side", "bend": 16,
                     "set": {"rwrist": ("rshoulder", 1.25, -0.10),
                             "lwrist": ("lshoulder", -0.50, -1.10)}},
    "back_step": {"base": "standing_side", "bend": -4,
                  "bends": {"rankle": 1},
                  "set": {"rankle": ("rhip", -0.62, -2.18)}},
    # looking down at something on the ground in front of him
    "look_down": {"base": "standing_side", "set": {
        "head": ("head", 0.24, -0.30),
        "neck": ("neck", 0.06, -0.08)}},
    # lying back on the elbows, the head tipped forward: staring down at
    # something beside him (the blade in the log)
    "recline_stare": {"base": "standing_side",
                      "move": {"lower": (0.0, -1.0)}, "bend": -60,
                      "bends": {"lankle": 1, "rankle": 1,
                                "lwrist": -1, "rwrist": -1},
                      "set": {"lankle": ("lhip", 1.30, -1.28),
                              "rankle": ("rhip", 1.40, -1.28),
                              "lwrist": ("lshoulder", 0.80, -0.32),
                              "rwrist": ("rshoulder", 0.80, -0.40),
                              "head":   ("neck", 0.28, 0.64)}},

    # ── Stage 6c: Scene 6, the revision (side) ───────────────────────
    # bent over a knot held at the height of his face, teeth on it
    "bite_knot": {"base": "standing_side", "bend": 20,
                  "move": {"lower": (-0.55, -0.65)},
                  "set": {"lwrist": ("neck", 0.95, 0.10),
                          "rwrist": ("neck", 1.05, -0.05),
                          "head":   ("neck", 0.22, 0.65)}},
    # standing, the scroll held open in front in the left hand, the
    # quill at it in the right
    "hold_write": {"base": "standing_side", "set": {
        "lwrist": ("lshoulder", 0.80, -0.55),
        "rwrist": ("rshoulder", 0.62, -0.38),
        "head":   ("head", 0.12, -0.10)}},
    # sitting on the ground, legs out in front, leaning back on the
    # hands: getting up after a fall
    "sit_ground": {"base": "standing_side", "move": {"lower": (0.0, -2.05)},
                   "bend": -18, "bends": {"lankle": 1, "rankle": 1},
                   "set": {"lankle": ("lhip", 2.05, -0.24),
                           "rankle": ("rhip", 2.15, -0.24),
                           "lwrist": ("lhip", -0.55, 0.02),
                           "rwrist": ("rhip", -0.45, 0.02)}},

    # lying face down on top of someone, head to the right, knees bent
    # and the feet kicked up behind (the end of the tumble in Scene 6)
    "pile_on": {"base": "lying_flat_right", "turn_over": True,
                "bends": {"lankle": 1, "rankle": 1},
                "set": {"lankle": ("lhip", -0.55, 1.15),
                        "rankle": ("rhip", -0.35, 1.10)}},

    # ── Stage 6b: front poses ────────────────────────────────────────
    # both hands up and apart: a headline in lights
    "headline": {"base": "standing_front", "set": {
        "lwrist": ("lshoulder", -0.65, 1.30),
        "rwrist": ("rshoulder", 0.65, 1.30),
        "head":   ("head", 0.0, 0.06)}},
    # fists on hips, chin up: a heroic pose
    "hero": {"base": "standing_front", "set": {
        "lwrist": ("lhip", -0.40, 0.20),
        "rwrist": ("rhip", 0.40, 0.20),
        "head":   ("head", 0.0, 0.12)}},
    # the same, gone wrong: one fist on a hip, the other hand shading
    # the eyes
    "hero_shade": {"base": "standing_front", "set": {
        "lwrist": ("lhip", -0.40, 0.20),
        "rwrist": ("head", 0.22, 0.12),
        "head":   ("head", 0.0, 0.06)}},

    # ── Phase C6b: gestures (pam/gesture_macros.py) ──────────────────
    # the arm out toward somebody, the hand up: the start of a beckon
    "beckon_out": {"base": "standing_side", "set": {
        "rwrist": ("rshoulder", 1.45, 0.40)}},
    # ... and the hand curled back toward the face: "come here"
    "beckon_in": {"base": "standing_side", "set": {
        "rwrist": ("rshoulder", 0.42, 0.78),
        "head":   ("head", -0.05, 0.02)}},
    # the hands apart in front of the chest, about to clap
    "clap_open": {"base": "standing_side", "set": {
        "lwrist": ("lshoulder", 0.78, -0.72),
        "rwrist": ("rshoulder", 0.80, 0.10)}},
    # ... and together
    "clap_shut": {"base": "standing_side", "set": {
        "lwrist": ("lshoulder", 0.95, -0.36),
        "rwrist": ("rshoulder", 0.67, -0.30)}},
    "clap_open_front": {"base": "standing_front", "set": {
        "lwrist": ("neck", -0.78, -1.30),
        "rwrist": ("neck", 0.78, -1.30)}},
    "clap_shut_front": {"base": "standing_front", "set": {
        "lwrist": ("neck", -0.05, -1.22),
        "rwrist": ("neck", 0.05, -1.22)}},
    # the forearms folded over the chest
    "arms_crossed": {"base": "standing_side", "set": {
        "lwrist": ("lshoulder", 0.64, -0.86),
        "rwrist": ("rshoulder", 0.40, -0.70),
        "head":   ("head", -0.03, 0.03)}},
    "arms_crossed_front": {"base": "standing_front", "set": {
        "lwrist": ("rshoulder", -0.32, -0.92),
        "rwrist": ("lshoulder", 0.32, -0.74),
        "head":   ("head", 0.0, 0.03)}},
    # the right hand at the brow
    "salute": {"base": "standing_side", "set": {
        "rwrist": ("head", 0.34, 0.14),
        "head":   ("head", 0.0, 0.05)}},
    "salute_front": {"base": "standing_front", "set": {
        "rwrist": ("head", 0.40, 0.16),
        "head":   ("head", 0.0, 0.05)}},

    # ── Phase C6b: comedy (pam/gesture_macros.py) ────────────────────
    # the three poses of a fall (each build's own stumble, fall_catch
    # and on_hands_knees), named so that each has a _left mirror
    "trip_pitch": {"base": "stumble"},
    "trip_catch": {"base": "fall_catch"},
    "trip_down":  {"base": "on_hands_knees"},
    # a foot caught, the arms wheeling for balance, still upright
    # (the right foot is the one that leaves the floor here and in
    # "recoil": the left is the anchor a scaled figure is scaled about,
    # and a pose that moved it would drag the figure along)
    "wobble_fwd": {"base": "standing_side", "bend": 24,
                   "bends": {"rankle": 1},
                   "set": {"lwrist": ("lshoulder", -0.85, 0.55),
                           "rwrist": ("rshoulder", 1.00, 0.35),
                           "rankle": ("rhip", -0.80, -1.95)}},
    # ... thrown the other way, leaning back, a foot out in front
    "wobble_back": {"base": "standing_side", "bend": -20,
                    "bends": {"rankle": 1},
                    "set": {"lwrist": ("lshoulder", -0.70, 0.80),
                            "rwrist": ("rshoulder", 0.75, 0.95),
                            "rankle": ("rhip", 0.85, -1.95)}},
    # the second look of a double take: the head thrust forward, the
    # arms out from the sides
    "take_snap": {"base": "standing_side", "bend": 16, "set": {
        "head":   ("head", 0.22, 0.0),
        "lwrist": ("lshoulder", -0.60, -1.62),
        "rwrist": ("rshoulder", -0.42, -1.70)}},
    # pulled back from something, the hands up in front, a foot behind
    "recoil": {"base": "standing_side", "bend": -18,
               "bends": {"rankle": 1},
               "set": {"lwrist": ("lshoulder", 0.55, 0.50),
                       "rwrist": ("rshoulder", 0.75, 0.30),
                       "rankle": ("rhip", -0.70, -2.17),
                       "head":   ("head", -0.08, 0.04)}},
    # the head thrown forward, the mouth emptied: a spit take
    "spit_fwd": {"base": "standing_side", "bend": 20, "set": {
        "head":   ("head", 0.16, -0.02),
        "lwrist": ("lshoulder", -0.45, -1.20)}},
    # the head turned toward something: the first look of a double take
    "glance": {"base": "standing_side", "set": {
        "head": ("head", 0.17, -0.03),
        "neck": ("neck", 0.04, 0.0)}},
}


# (Phase C6b) an arm pointing: a straight arm every 15 degrees from 75
# below level to straight up.  The wrist is set far out of reach, so
# the arm is straight on any build.  Side poses point the right arm
# the way the figure faces; front poses point the right arm to stage
# right (``point_front_r_...``) or the left arm to stage left
# (``point_front_l_...``).
POINT_ANGLES = tuple(range(-75, 91, 15))


def point_name(angle, view="side", arm="r"):
    """The name of the pointing pose nearest *angle* (degrees above
    level, -75 .. 90)."""
    a = min(POINT_ANGLES, key=lambda v: abs(v - float(angle)))
    tail = "level" if a == 0 else f"{'up' if a > 0 else 'dn'}{abs(a)}"
    return f"point_{tail}" if view == "side" else f"point_front_{arm}_{tail}"


def _point_poses():
    out = {}
    for a in POINT_ANGLES:
        c = round(3.0 * math.cos(math.radians(a)), 4)
        s = round(3.0 * math.sin(math.radians(a)), 4)
        out[point_name(a)] = {"base": "standing_side", "set": {
            "rwrist": ("rshoulder", c, s)}}
        out[point_name(a, "front", "r")] = {"base": "standing_front", "set": {
            "rwrist": ("rshoulder", c, s)}}
        out[point_name(a, "front", "l")] = {"base": "standing_front", "set": {
            "lwrist": ("lshoulder", -c, s)}}
    return out


ACTING_POSES.update(_point_poses())


# ── building a pose on a base ─────────────────────────────────────────────

def _two_bone(root, target, l1, l2, bend):
    """Middle joint of a two-bone limb from *root* toward *target*,
    bones *l1* and *l2*, bent to the left (+1) or right (-1) of the line
    from root to target; the end joint where it gets to."""
    rx, ry = float(root[0]), float(root[1])
    dx, dy = float(target[0]) - rx, float(target[1]) - ry
    d = math.hypot(dx, dy)
    ux, uy = (dx / d, dy / d) if d > 1e-9 else (1.0, 0.0)
    if d >= l1 + l2:
        return (_p(rx + ux * l1, ry + uy * l1),
                _p(rx + ux * (l1 + l2), ry + uy * (l1 + l2)))
    end = _p(target[0], target[1])
    if d < abs(l1 - l2) + 1e-6:
        # too close to fold onto: fold as far as the bones allow
        d = abs(l1 - l2) + 1e-6
        end = _p(rx + ux * d, ry + uy * d)
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    mx, my = rx + ux * a, ry + uy * a
    # left of the direction (ux, uy) is (-uy, ux)
    mid = _p(mx - uy * h * bend, my + ux * h * bend)
    return mid, end


def _bend_side(root, mid, end):
    c = ((end[0] - root[0]) * (mid[1] - root[1])
         - (end[1] - root[1]) * (mid[0] - root[0]))
    return 1 if c > 0 else -1


def _seen_from_side(base):
    """True for a base pose in profile: the shoulders nearly in line."""
    if not all(j in base for j in ("lshoulder", "rshoulder", "neck", "lhip")):
        return False
    trunk = np.linalg.norm((np.asarray(base["neck"], dtype=float)
                            - np.asarray(base["lhip"], dtype=float))[:2])
    return abs(base["rshoulder"][0] - base["lshoulder"][0]) < 0.33 * trunk


def _seen_from_front(base):
    return (all(j in base for j in ("lshoulder", "rshoulder", "neck", "lhip"))
            and not _seen_from_side(base))


def _front_elbow(root, end, base):
    """The side an elbow goes to seen from the front: out from the body,
    or down when the hand is more beside the shoulder than above or below
    it.  Never in over the shoulder."""
    mid = (base["lshoulder"][0] + base["rshoulder"][0]) / 2
    dx, dy = float(end[0] - root[0]), float(end[1] - root[1])
    if abs(dx) > abs(dy):
        return -1 if dx > 0 else 1      # +1: left of the line to the hand
    return -1 if (root[0] > mid) == (dy > 0) else 1


def build(name, base):
    """Pose *name* built on *base* (a pose dict: the build's base pose).
    Returns a new dict."""
    spec = ACTING_POSES[name]
    if spec.get("turn_over"):       # lying on his front: l and r change
        other = {"l": "r", "r": "l"}
        base = {other[j[0]] + j[1:] if j[1:] in SIDED else j: p
                for j, p in base.items()}
    out = {j: np.array(p, dtype=float) for j, p in base.items()}
    moves = dict(spec.get("move", {}))
    lower = moves.pop("lower", None)
    if lower is not None:
        d = _p(*lower)
        for j in out:
            if j not in ("lknee", "rknee", "lankle", "rankle"):
                out[j] = out[j] + d
    for j, (dx, dy) in moves.items():
        if j in out:
            out[j] = out[j] + _p(dx, dy)
    bend = spec.get("bend")
    if bend:
        # the body above the hips pitched forward (toward +x) by *bend*
        # degrees about the middle of the hips (negative: back)
        hips = [out[j] for j in ("lhip", "rhip") if j in out]
        if hips:
            pivot = np.mean(hips, axis=0)
            a = -math.radians(float(bend))
            c, s = math.cos(a), math.sin(a)
            for j in out:
                if j in LOWER:
                    continue
                d = out[j] - pivot
                out[j] = pivot + _p(c * d[0] - s * d[1], s * d[0] + c * d[1])
    sets = spec.get("set", {})
    for j, (ref, x, y) in sets.items():
        if j not in out:
            continue
        if ref == "abs":
            out[j] = _p(x, y)
        elif ref in base:
            # relative to the joint as it now stands (after the moves)
            out[j] = out[ref] + _p(x, y) if ref in out else \
                np.array(base[ref], dtype=float) + _p(x, y)
    # solve elbows and knees that were not set
    sides = spec.get("bends", {})
    for root, mid, end in ARMS + LEGS:
        if root not in out or mid in sets:
            continue
        moved = (end in sets or lower is not None
                 or np.linalg.norm(out[root] - base[root]) > 1e-9)
        if not moved:
            continue
        l1 = float(np.linalg.norm(base[mid] - base[root]))
        l2 = float(np.linalg.norm(base[end] - base[mid]))
        side = sides.get(end)
        if side is None and mid.endswith("elbow") and _seen_from_side(base):
            side = -1       # an elbow bends the forearm forward, on both arms
        elif side is None and mid.endswith("elbow") and _seen_from_front(base):
            side = _front_elbow(out[root], out[end], base)
        elif side is None:
            side = _bend_side(base[root], base[mid], base[end])
        if (root, mid, end) in LEGS and lower is None and end not in sets:
            continue
        m, e = _two_bone(out[root], out[end], l1, l2, side)
        out[mid] = m
        if (root, mid, end) in ARMS or end in sets:
            out[end] = e
    return out


SIDED = ("shoulder", "elbow", "wrist", "hip", "knee", "ankle")


def mirror(pose):
    """The pose facing the other way (x negated; joints keep names)."""
    flip = np.array([-1.0, 1.0, 1.0])
    return {j: np.array(p, dtype=float) * flip for j, p in pose.items()}


def names():
    """Every pose name this module provides."""
    out = set(ACTING_POSES)
    out |= {f"{n}_left" for n in ACTING_POSES}
    out.add("standing_side_left")
    return out


def resolve(key, base_of):
    """The pose *key* (one of ``names()``), with *base_of(name)*
    returning the figure's base pose of that name; None when *key* is
    not one of ours."""
    left = key.endswith("_left") and key[:-5] in (set(ACTING_POSES)
                                                  | {"standing_side"})
    name = key[:-5] if left else key
    if name == "standing_side" and left:
        pose = {j: np.array(p, dtype=float)
                for j, p in base_of("standing_side").items()}
    elif name in ACTING_POSES:
        base = ACTING_POSES[name]["base"]
        try:
            got = base_of(base)
        except KeyError:
            # (the same for every build: pam/poses.py passes it through;
            # Phase C6b: the poses of a fall, for code that has no
            # figure and gives only the standing and sitting bases)
            from pam import poses as _poses
            fixed = {"lying_flat_right": "LYING_FLAT_RIGHT",
                     "stumble": "STUMBLE", "fall_catch": "FALL_CATCH",
                     "on_hands_knees": "ON_HANDS_KNEES"}
            if base not in fixed:
                raise
            got = getattr(_poses, fixed[base])
        pose = build(name, got)
    else:
        return None
    return mirror(pose) if left else pose
