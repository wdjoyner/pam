"""
trace2blender.py — build an animated Blender scene from a PAM motion
trace produced by pam_trace.py.

Run inside Blender:
    blender --background --python trace2blender.py -- trace.json out.blend [options]
or with the standalone bpy module:
    python trace2blender.py trace.json out.blend [options]

Options:
    --fps N            frame rate (default 30)
    --res WxH          render resolution (default 1280x720)
    --tol T            max easing error (fraction of the move) accepted
                       when mapping a Manim rate function onto a native
                       Blender easing; otherwise the move is baked per
                       frame (default 0.015)
    --exact            bake every non-linear move per frame (no native
                       easing approximations at all)
    --parity           Blender parity (Milestone 8): turn off everything
                       that moves something away from the Manim
                       animation: --exact, --locomotion exact
                       --no-footlock --bob 0, --hips 1, --tilt 0,
                       --bubbles-world with bubbles not kept inside the
                       frame, and no props or ropes lifted onto the
                       floor.  Appearance is not changed.  Options after
                       --parity override it.
    --locomotion MODE  "spline" (default): walk/run/carry cycles use a
                       C1 cubic spline through the keyframe poses, a
                       steady root, foot locking and hip bob.
                       "exact": per-keyframe Manim easing, still with
                       foot locking.
    --no-footlock      disable foot locking
    --bob S            hip-bob scale (default 1.0; 0 disables)
    --look LOOK        "eevee" (default): solid rounded figures, lights,
                       cast shadows on a floor and back wall (EEVEE);
                       "studio": the same figures with fast Workbench
                       shading; "flat": the original thin, unlit look
    --tilt DEG         camera tilt down toward the floor (default 8;
                       ignored by the flat look).  The tilt follows the
                       framing: all of it in shots 6 units wide or more,
                       none (level, as in Manim) in shots 2 units wide
                       or less, in proportion between; --camera wide
                       keeps all of it
    --no-bubbles       leave out the speech bubbles
    --no-mouths        leave out the talking mouths (a small dark mouth
                       on the lower half of the head that opens and shuts
                       while the character's speech bubble is showing; it
                       is kept when --no-bubbles is given, so a film with
                       a voice track still shows who is speaking)
    --no-overlays      leave out faces, torso icons, name tags, gloves,
                       PAM's shoes and on-screen cards (trace version 4)
    --no-labels        leave out the head labels ("Sidel", "Nona", ...)
    --card-bg A        opacity of the dark panel behind on-screen text cards
                       and captions (default 0: see-through; 1: as in Manim)
    --flat-faces       draw faces as flat decals instead of 3D heads
    --hem F            torso hem length below the hips, times the default
                       (0: the torso ends at the hips, as before)
    --camera wide      hold the widest framing the scene uses for the
                       whole film, ignoring PAM's camera moves and cuts
                       (default "manim": follow them)
    --bubble-lift V    raise very dark bubble backgrounds to brightness V
                       (HSV value, default 0.5; 0 keeps PAM's colors)
    --bubbles-world    keep PAM's world-space bubble size in close-ups
                       (by default a bubble keeps its wide-shot screen size,
                       down to half, and stays inside the frame; in tilted
                       shots it is raised to show where Manim draws it; a
                       line's fades, frames_in and frames_out, play over
                       the same frames)
    --no-props         leave out props and scene objects (trace version 3)
    --armatures SPEC   (Milestone 10b) also build the 10a human armatures
                       (library/blender/<asset>/) of these people and key
                       them from the trace: "auto" (every person with an
                       asset folder of the same name) or "name[=asset],..."
                       (e.g. adam,eve).  No mesh is bound yet, so a render
                       is unchanged; without the option nothing is built.
    --lift             (Milestone 10d; with --armatures, never with
                       --parity) lift a limb PAM draws foreshortened out
                       of the picture plane, so its bones keep their
                       length: a seated front view's thighs come toward
                       the camera.  Every joint keeps its x and z, so it
                       still projects onto its traced position under a
                       level camera (--tilt 0); under the default tilted
                       camera it is drawn depth * sin(tilt) off (the
                       build says how much).  Directions come from a table by
                       view and limb, which a character's JSON may
                       change ("lift"; library/blender/README.md).
    --lift-band A,B    a limb bone drawn at A or more of its length
                       stays in the plane, at B or less it is lifted to
                       its full length, smoothly between (default
                       0.85,0.70; 1,1 lifts every bone drawn short)
    --quadrupeds SPEC  (Milestone 11b.2) show these four-legged animals
                       as the 11b.1 articulated rigs
                       (library/blender/quadruped/, with the mechanical
                       proxy until a skin is bound): "auto" (every
                       sheepdog and donkey of the cast) or
                       "name[=asset],..." (e.g. shepard,donkey).  The
                       rig takes the rigid animal's own joints on every
                       Blender frame and the trace's facing, size, ears
                       and mouth; nothing is re-timed.  It stands in a
                       depth lane nearer the camera (Shepard -0.85, the
                       donkey -1.0), soles on the floor, with whatever
                       the animal carries; a rider (a root_lock onto
                       the animal) and what the rider wears and holds
                       move into the lane for the ride.  The rig fades
                       as the animal does; the tails of its and its
                       rider's speech bubbles are aimed at them in the
                       lane (the boxes stay); the soles meet the floor
                       where the animal is authored up to 0.06 off it.
                       The rigid animal is hidden.  Without the option
                       nothing changes.
    --people SPEC      (Milestone 12e) show these people finished, with
                       faces, hands, feet and clothes, in place of today's
                       rigid figures: auto (everybody of the cast with a
                       body in library/blender/people/), or
                       name[=person],...  Not with --parity.  Without it
                       a build is as before.
    --quadruped-skins SPEC
                       (Milestone 11e) put the finished skins on the
                       animals of --quadrupeds in place of the
                       mechanical proxy, and key their eyes from the
                       trace: "auto" (all of them) or "name,...".
                       Without it the proxy shows, as before.
    --quadruped-lanes name=dy,...
                       another lane for an animal (Blender y; negative
                       is nearer the camera).  With --parity the lanes
                       are 0 unless given here.
    --quadruped-control
                       keep the rigid animals showing, in the same
                       lanes, to compare
    --no-grid          leave out the meeting grid (Phase C6a): one scene,
                       the stage seen by the main camera, as a trace
                       without a grid is built
    --hips F           male hip spread, as a fraction of PAM's (default
                       0.65; 1 keeps PAM's spread).  The tops of the legs
                       move in; the feet stay where they are.
    --skin A=#hex,...  skin color for the head, neck, arms and legs (the
                       chest, shoulders and hips keep the figure's color,
                       as clothing).  A cast entry's "skin" (or
                       style.skin_color) does the same from the screenplay.
    --shoes HEX        shoe color (default #4a3020, brown); --no-shoes for none
    --female A,B       draw these characters with a female chest (narrow
                       top, wide bottom); --male A,B the reverse.
    --bust             add a bust to female chests (off by default)
                       Otherwise the screenplay's "gender" is used, and a
                       "narrow" build counts as female.

Coordinate mapping: PAM/Manim (x right, y up) -> Blender (x right, z up),
characters live on the y = 0 plane, the camera looks along +y.

Frames: Blender renders at 30 fps from the 15 fps trace.  Trace frame f
is keyed on Blender frame 1 + 2f, and the frames between are
interpolated; the film ends on frame 2N for a trace of N frames, so it
lasts as long as the Manim animation.  How closely a build matches the
trace on the keyed frames is PARITY_TOLERANCES (tests/test_blender_parity.py).

Works with Blender 3.x, 4.x and 5.x.  Trace version 1 (the original
probe) is still accepted; version 2 adds the hook data used for easing,
foot locking and visibility; version 3 adds props and scene objects.

Props: desks, tables and consoles (with their monitor), doors, chairs,
cellphones and the Governor dodecahedron get simple 3D models; any other
prop type is extruded from its 2D Manim outline.  Held props follow the
holding figure's hand(s) (or head/torso for pam_follows accessories),
floor-standing props are set on the floor, and a prop placed on a table
lies on its top.  The Governor spins (when its step asks for "spin"),
glows gold, flares word by word while it speaks, and dims to amber and
slows down in its low-power state.

Stateful props (trace version 5, "prop_states"; pam/prop_states.py):
each part of a composite prop is built once, from the prop object the
trace gives it, and is the same object before and after the prop
breaks; the composite itself has no geometry, so nothing is built
twice.  A knife's handle and blade get simple 3D models.  A part
follows the attachments the trace records: on a hand it rides on the
joint at the offset Manim had it; on or in another prop it shares that
prop's place in depth and its lift onto the floor; hidden, it is not
shown.  A turn ("angles") turns it in the picture plane.  A phone with
a state shows its screen: the red LIVE button, the LIVE badge, the
viewer count as it climbs, and a comment.  A scroll is built from its
model, with its grip at the prop's position: a roll, the open sheet
between its rollers, or the trailing ribbon, each shown in its state;
its text is set in the same columns as in Manim, written letter by
letter, with a line through crossed-out text that grows as it does in
the trace.

A hand held on a prop (constraint type joint_to_prop).  The trace holds
the hand where Manim drew it, on the prop as Manim placed it.  Blender
may place the prop elsewhere: set on the floor, or riding on another
hand.  The prop is the driver, so the hand goes to the prop: every
sample of the constrained limb is moved by the prop's displacement and
its elbow (or knee) is solved again with the same two-bone rules, the
bend kept on the side it was on.  Where Blender leaves the prop where
Manim had it, the samples are used untouched.  An empty named
"contact.<constraint id>" marks the held point on the prop.
"""
import json
import math
import os
import sys

import numpy as np

# (Dec 2026) This script's folder on the module path, so that its
# sibling trace_replay.py imports when Blender runs the script: Blender
# 5.x does not put the folder of a --python script on sys.path.
_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

_PAM_MODULES = {}


def pam_module(name):
    """pam/<name>.py, loaded by its path, without pam/__init__ (which
    needs Manim, and Blender's Python has no Manim).  For the modules
    that import nothing of pam (props_library)."""
    if name not in _PAM_MODULES:
        pkg = sys.modules.get("pam")
        mod = getattr(pkg, name, None) if pkg is not None else None
        if mod is None:
            import importlib.util
            path = os.path.join(_HERE, "pam", name + ".py")
            spec = importlib.util.spec_from_file_location("pam_" + name,
                                                          path)
            mod = importlib.util.module_from_spec(spec)
            sys.modules["pam_" + name] = mod
            spec.loader.exec_module(mod)
        _PAM_MODULES[name] = mod
    return _PAM_MODULES[name]

FPS = 30
BONE_R = 0.045       # bone tube radius, Manim units
JOINT_R = 0.07
CUT_NUDGE = 0.02     # frames between the two keys of a hard cut (Blender
                     # 5.x merges keys closer than 0.01 frame)

LEGS = (("lhip", "lknee", "lankle"), ("rhip", "rknee", "rankle"))
STRAIGHT = 0.985     # planted legs reach at most this fraction of full length
SOFT_IK = 0.96       # swinging legs ease into full extension from here
BOB = {"walk": 0.030, "carry_walk": 0.025, "side_carry_r_walk": 0.025,
       "squeeze_walk": 0.015, "run": 0.050}

# How closely a build matches its trace on the keyed frames (Blender
# frame 1 + 2f for trace frame f), as tests/test_blender_parity.py
# checks it against trace_replay.py (Milestone 8).  Distances are in
# Manim units (Blender x and z are PAM's x and y; a wide shot is 14.2
# units across); "screen" is a fraction of the frame's width or height,
# where the Blender camera puts a point against where Manim's frame
# does; turns are in degrees, opacity from 0 to 1.
PARITY_TOLERANCES = {
    "joint": 0.002,         # every joint of every figure on screen
    "camera": 0.002,        # the camera's center (on the figures' plane)
                            # and width, cuts included
    "screen": 0.005,        # joints, props and bubbles on the screen
    "prop": 0.005,          # a prop's position (its box center or anchor)
    "prop_turn": 0.1,       # a prop's turn in the picture plane
    "prop_size": 0.02,      # a scaled prop's size, relative
    "prop_points": 0.002,   # a rope's control points
    "bubble": 0.005,        # a speech bubble's position (--parity)
    "opacity": 0.002,       # figures, props, cards, speech bubbles
    "window": 0.002,        # (Phase C6a) a meeting grid: a window's tile
                            # and a lens's circle on the frame (frame
                            # units), and the stage point at its center;
                            # a figure's joints on the screen through its
                            # window are held to "screen", in frame units
    # and exactly, on every keyed frame: what is on screen (figures,
    # props, bubbles, cards), prop states (the scroll's shape), phone
    # displays, the scroll's text and the lines through it, the
    # background, the number of keyed frames and the film's length,
    # and one Blender object for every figure and every prop object
    "frames": 0,
}


# ═════════════════════════════════════════════════════════════════════════
#  Options
# ═════════════════════════════════════════════════════════════════════════

class Options:
    fps = FPS
    res = (1280, 720)
    tol = 0.015
    exact = False
    locomotion = "spline"
    footlock = True
    bob = 1.0
    look = "eevee"
    female = ()
    male = ()
    bust = False
    tilt = 8.0
    bubbles = True
    mouths = True
    props = True
    hips = 0.65
    skin = {}
    shoes = "#4a3020"
    bubble_size = "screen"
    camera = "manim"
    overlays = True
    labels = True
    bubble_lift = 0.50      # see BUBBLE_LIFT
    card_bg = 0.0           # opacity of on-screen card / caption backings
    hem = 1.0               # torso hem length (times HEM_MALE / HEM_FEMALE)
    faces_3d = True
    parity = False          # --parity (see set_parity)
    floor_lift = True       # set props (and rope) on the floor
    bubble_nudge = True     # keep bubbles inside the camera frame
    grid = True             # build a meeting grid's windows (--no-grid)
    armatures = None        # (Milestone 10b) --armatures SPEC
    lift = False            # (Milestone 10d) --lift
    lift_band = None        # --lift-band A,B (None: pose.LIFT_BAND)
    quadrupeds = None       # (Milestone 11b.2) --quadrupeds SPEC
    quadruped_skins = None  # (Milestone 11e) --quadruped-skins SPEC
    people = None           # (Milestone 12e) --people SPEC
    quadruped_lanes = None  # --quadruped-lanes name=dy,...
    quadruped_control = False   # --quadruped-control: show the rigid animal


def set_parity(opt):
    """--parity: turn off every departure from the Manim animation that
    moves something (Milestone 8).  Moves keep Manim's own rate
    functions (--exact), walks follow the trace (--locomotion exact,
    no foot locking, no hip bob), the hips keep PAM's spread (--hips 1),
    the camera looks straight on (--tilt 0), speech bubbles keep PAM's
    size and place (--bubbles-world, and not kept inside the frame), and
    props and ropes are not lifted onto the floor.  Appearance (solid
    figures, joint balls, shoes, the look, mouths, fades, cards without
    their backing panel) is not changed.  Options given after --parity
    override it."""
    opt.parity = True
    opt.exact = True
    opt.locomotion = "exact"
    opt.footlock = False
    opt.bob = 0.0
    opt.hips = 1.0
    opt.tilt = 0.0
    opt.bubble_size = "world"
    opt.bubble_nudge = False
    opt.floor_lift = False


def parse_args(argv):
    a = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    opt = Options()
    pos = []
    i = 0
    while i < len(a):
        k = a[i]
        if k == "--fps":
            opt.fps = int(a[i + 1]); i += 1
        elif k == "--res":
            w, h = a[i + 1].lower().split("x"); opt.res = (int(w), int(h)); i += 1
        elif k == "--tol":
            opt.tol = float(a[i + 1]); i += 1
        elif k == "--exact":
            opt.exact = True
        elif k == "--parity":
            set_parity(opt)
        elif k == "--locomotion":
            opt.locomotion = a[i + 1]; i += 1
        elif k == "--no-footlock":
            opt.footlock = False
        elif k == "--bob":
            opt.bob = float(a[i + 1]); i += 1
        elif k == "--look":
            opt.look = a[i + 1]; i += 1
        elif k == "--tilt":
            opt.tilt = float(a[i + 1]); i += 1
        elif k == "--no-bubbles":
            opt.bubbles = False
        elif k == "--no-mouths":
            opt.mouths = False
        elif k == "--no-grid":
            opt.grid = False
        elif k == "--armatures":
            opt.armatures = a[i + 1]; i += 1
        elif k == "--lift":
            opt.lift = True
        elif k == "--quadrupeds":
            opt.quadrupeds = a[i + 1]; i += 1
        elif k == "--people":
            opt.people = a[i + 1]; i += 1
        elif k == "--quadruped-skins":
            opt.quadruped_skins = a[i + 1]; i += 1
        elif k == "--quadruped-lanes":
            opt.quadruped_lanes = a[i + 1]; i += 1
        elif k == "--quadruped-control":
            opt.quadruped_control = True
        elif k == "--lift-band":
            opt.lift_band = tuple(float(v) for v in a[i + 1].split(","))
            i += 1
        elif k == "--no-props":
            opt.props = False
        elif k == "--hips":
            opt.hips = float(a[i + 1]); i += 1
        elif k == "--skin":
            for item in a[i + 1].split(","):
                if "=" in item:
                    nm, hx = item.split("=", 1)
                    opt.skin[nm.strip()] = hx.strip()
            i += 1
        elif k == "--shoes":
            opt.shoes = a[i + 1]; i += 1
        elif k == "--no-shoes":
            opt.shoes = None
        elif k == "--bubbles-world":
            opt.bubble_size = "world"
        elif k == "--camera":
            opt.camera = a[i + 1]; i += 1
        elif k == "--no-overlays":
            opt.overlays = False
        elif k == "--no-labels":
            opt.labels = False
        elif k == "--bubble-lift":
            opt.bubble_lift = float(a[i + 1]); i += 1
        elif k == "--hem":
            opt.hem = float(a[i + 1]); i += 1
        elif k == "--card-bg":
            opt.card_bg = float(a[i + 1]); i += 1
        elif k == "--flat-faces":
            opt.faces_3d = False
        elif k == "--bust":
            opt.bust = True
        elif k == "--female":
            opt.female = tuple(x for x in a[i + 1].split(",") if x); i += 1
        elif k == "--male":
            opt.male = tuple(x for x in a[i + 1].split(",") if x); i += 1
        else:
            pos.append(k)
        i += 1
    if not pos:
        sys.exit("usage: trace2blender.py trace.json [out.blend] [options]")
    check_lift(opt)
    if opt.people and opt.parity:
        sys.exit("--people cannot be used with --parity: the strict parity "
                 "build keeps everybody in the picture plane")
    if opt.quadruped_skins and not opt.quadrupeds:
        sys.exit("--quadruped-skins needs --quadrupeds: it dresses those "
                 "animals")
    return pos[0], (pos[1] if len(pos) > 1 else "pam_scene.blend"), opt


def check_lift(opt):
    """--lift (Milestone 10d) belongs to the skinned build: it needs
    --armatures, and the strict parity build never lifts a bone."""
    if not opt.lift and opt.lift_band is None:
        return
    if not opt.lift:
        sys.exit("--lift-band needs --lift")
    if not opt.armatures:
        sys.exit("--lift needs --armatures: it lifts the bones of the "
                 "skinned figures")
    if opt.parity:
        sys.exit("--lift cannot be used with --parity: the strict parity "
                 "build never lifts a bone (pam-milestone-10.tex, 2.9)")
    band = opt.lift_band
    if band is not None and not (len(band) == 2
                                 and 0 < band[1] <= band[0] <= 1):
        sys.exit("--lift-band A,B needs 0 < B <= A <= 1")


# ═════════════════════════════════════════════════════════════════════════
#  Rate functions (Manim -> Python)
# ═════════════════════════════════════════════════════════════════════════

def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def _smooth(t, inflection=10.0):
    err = _sigmoid(-inflection / 2)
    return np.clip((_sigmoid(inflection * (t - 0.5)) - err) / (1 - 2 * err),
                   0, 1)


def _tabwp(t):
    a = 3.0
    return np.where(t < 1 / 3, _smooth(a * t),
                    np.where(t < 2 / 3, 1.0, _smooth(a - a * t)))


EXACT_RATES = {
    "linear": lambda t: t,
    "smooth": _smooth,
    "rush_from_start": lambda t: 1 - (1 - t) ** 2,
    "rush_into_start": lambda t: t ** 2,
    "slow_into": lambda t: np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)),
    "there_and_back_with_pause": _tabwp,
    "there_and_back": lambda t: np.where(t < 0.5, _smooth(2 * t),
                                         _smooth(2 - 2 * t)),
    "double_smooth": lambda t: np.where(t < 0.5, 0.5 * _smooth(2 * t),
                                        0.5 * (1 + _smooth(2 * t - 1))),
    "rush_into": lambda t: 2 * _smooth(t / 2.0),
    "rush_from": lambda t: 2 * _smooth(t / 2.0 + 0.5) - 1,
}

GRID = np.linspace(0.0, 1.0, 65)


class Rate:
    """A Manim rate function, exact when known by name, else tabulated."""

    def __init__(self, name, samples=None):
        self.name = name
        fn = EXACT_RATES.get(name)
        if fn is None and name.rsplit("_", 1)[0] in EXACT_RATES \
                and name.rsplit("_", 1)[-1].isdigit():
            fn = EXACT_RATES[name.rsplit("_", 1)[0]]
        if fn is not None and samples is not None:
            # only trust the formula if it matches what was recorded
            if np.max(np.abs(np.asarray(fn(GRID), float)
                             - np.asarray(samples, float))) > 2e-3:
                fn = None
        self.table = (np.asarray(samples, float) if samples is not None
                      else np.asarray(EXACT_RATES.get(name, lambda t: t)(GRID),
                                      float))
        self.fn = fn

    def __call__(self, a):
        a = np.clip(np.asarray(a, float), 0.0, 1.0)
        if self.fn is not None:
            return np.asarray(self.fn(a), float)
        return np.interp(a, GRID, self.table)

    @property
    def end(self):
        return float(self(1.0))

    @property
    def monotone(self):
        d = np.diff(self(np.linspace(0, 1, 257)))
        return bool(np.all(d >= -1e-9))


# Penner easing curves as implemented by Blender (used to pick a native
# interpolation; every choice is verified against Blender's own fcurve
# evaluation before use).
def _penner():
    def io(f_in):
        def f(u):
            u = np.asarray(u, float)
            return np.where(u < 0.5, f_in(2 * u) / 2,
                            1 - f_in(2 - 2 * u) / 2)
        return f

    def out(f_in):
        return lambda u: 1 - f_in(1 - np.asarray(u, float))

    ins = {
        "SINE": lambda u: 1 - np.cos(u * np.pi / 2),
        "QUAD": lambda u: u ** 2,
        "CUBIC": lambda u: u ** 3,
        "QUART": lambda u: u ** 4,
        "QUINT": lambda u: u ** 5,
        "EXPO": lambda u: np.where(u <= 0, 0.0, 2.0 ** (10 * (u - 1))),
        "CIRC": lambda u: 1 - np.sqrt(np.clip(1 - u * u, 0, 1)),
    }
    cand = {("LINEAR", "AUTO"): lambda u: np.asarray(u, float)}
    for k, f in ins.items():
        cand[(k, "EASE_IN")] = f
        cand[(k, "EASE_OUT")] = out(f)
        cand[(k, "EASE_IN_OUT")] = io(f)
    return cand


PENNER = _penner()


def best_native(rate, tol):
    """(interpolation, easing, max_error) of the closest native easing,
    or None if no candidate is within *tol*."""
    if not rate.monotone or abs(rate.end - 1.0) > 1e-6 or abs(float(rate(0.0))) > 1e-6:
        return None
    u = np.linspace(0, 1, 401)
    r = rate(u)
    best = None
    for key, f in PENNER.items():
        e = float(np.max(np.abs(f(u) - r)))
        if best is None or e < best[2]:
            best = (key[0], key[1], e)
    return best if best[2] <= tol else None


# ═════════════════════════════════════════════════════════════════════════
#  Trace loading (v1 compatibility)
# ═════════════════════════════════════════════════════════════════════════

def _free_animal_holds(T):
    """(Phase C5a) A prop in a four-legged animal's mouth or paw rides on
    a socket worked out from the drawn muzzle or paw, not on a joint at
    a fixed offset, so it follows its traced box (its moves) instead:
    the hold is set apart as "_animal_holds".  A prop that follows an
    animal (a meter between the ears) and an upright animal's hands are
    held as before."""
    cast = T.get("cast") or {}
    for rec in T.get("prop_objects") or ():
        keep, free = [], []
        for h in rec.get("holds") or ():
            A = (cast.get(h.get("char")) or {}).get("animal")
            if A and A.get("family") != "upright" \
                    and h.get("start") != "follows" and rec.get("moves"):
                free.append(h)
            else:
                keep.append(h)
        if free:
            rec["holds"] = keep
            rec["_animal_holds"] = free


def load_trace(path):
    """The trace at *path* (or a trace dict, which is copied), with the
    sampled pieces kept apart (version 5) and version 1 converted."""
    T = json.loads(json.dumps(path)) if isinstance(path, dict) \
        else json.load(open(path))
    if T.get("trace_version", 1) >= 2:
        T.setdefault("prop_objects", [])       # added in trace version 3
        # Trace version 5: sampled pieces (constrained limbs) are kept
        # apart from the ordinary pieces, which everything below walks.
        T["sampled"] = {}
        for name, tr in T["tracks"].items():
            sp = [p for p in tr if p.get("kind") == "sampled"]
            if sp:
                T["sampled"][name] = sp
                T["tracks"][name] = [p for p in tr
                                     if p.get("kind") != "sampled"]
        _free_animal_holds(T)
        return T
    # ── version 1: snapshots at play/wait boundaries -> linear pieces ──
    S = T["samples"]
    tracks, vis, initial = {}, {}, {}
    camera, last_cam = [], None
    prev = {}
    for i, s in enumerate(S):
        for name, joints in s["figs"].items():
            w = {j: v for j, v in joints.items() if not j.startswith("_")}
            on = joints.get("_opacity", 1) > 0.01
            tracks.setdefault(name, [])
            vis.setdefault(name, [])
            if not vis[name] or vis[name][-1][1] != on:
                t = s["t"]
                if on and s["kind"] == "play" and i > 0:
                    t = S[i - 1]["t"]      # appeared during this play
                vis[name].append([t, on, 1.0 if on else 0.0])
            if name in prev:
                t0, w0 = prev[name]
                if w0 != w:
                    tracks[name].append({"t0": t0, "t1": s["t"],
                                         "kind": "play", "source": "play",
                                         "rate": "linear",
                                         "from": w0, "to": w})
            else:
                initial[name] = w
            prev[name] = (s["t"], w)
        cam = s["cam"]
        if last_cam is not None and cam != last_cam[1]:
            camera.append({"t0": last_cam[0], "t1": s["t"], "rate": "linear",
                           "from": last_cam[1], "to": cam})
        last_cam = (s["t"], cam)
    cast = {}
    for name, info in T["cast"].items():
        info = dict(info)
        info.setdefault("joints", list(initial.get(name, {}).keys()))
        cast[name] = info
    return {"trace_version": 1, "duration": S[-1]["t"],
            "frame": {"width": S[0]["cam"]["width"]},
            "rate_funcs": {}, "cast": cast, "tracks": tracks,
            "visibility": vis, "initial": initial,
            "camera_initial": S[0]["cam"], "camera": camera,
            "actions": [], "props": [], "prop_objects": []}


# ═════════════════════════════════════════════════════════════════════════
#  Motion evaluation (pure numpy; no bpy needed)
# ═════════════════════════════════════════════════════════════════════════

def _arr(d, joints):
    return np.array([d[j] for j in joints], float)


def _smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _hermite_tangents(ts, ps):
    """Monotone (Fritsch-Carlson-style) tangents: average of neighboring
    secants, zero at local extrema and at both ends -- the same shape
    rule as Blender's auto-clamped Bezier handles."""
    n = len(ts)
    m = np.zeros_like(ps)
    if n < 3:
        return m
    d = np.diff(ps, axis=0) / np.diff(ts)[:, None, None]
    for k in range(1, n - 1):
        a, b = d[k - 1], d[k]
        avg = 0.5 * (a + b)
        same = (a * b) > 0
        m[k] = np.where(same, avg, 0.0)
        # clamp to avoid overshoot (Fritsch-Carlson limit 3x secant)
        lim = 3 * np.minimum(np.abs(a), np.abs(b))
        m[k] = np.clip(m[k], -lim, lim)
    return m


def _hermite_eval(ts, ps, ms, t):
    """Evaluate a cubic Hermite spline (keys ts, values ps (K,J,2),
    tangents ms) at times t (N,) -> (N,J,2)."""
    t = np.clip(t, ts[0], ts[-1])
    k = np.clip(np.searchsorted(ts, t, side="right") - 1, 0, len(ts) - 2)
    h = (ts[k + 1] - ts[k])
    s = np.where(h > 0, (t - ts[k]) / np.where(h > 0, h, 1), 0.0)
    s2, s3 = s * s, s * s * s
    h00 = 2 * s3 - 3 * s2 + 1
    h10 = s3 - 2 * s2 + s
    h01 = -2 * s3 + 3 * s2
    h11 = s3 - s2
    H = lambda c: c[:, None, None]
    return (H(h00) * ps[k] + H(h10 * h) * ms[k]
            + H(h01) * ps[k + 1] + H(h11 * h) * ms[k + 1])


def piece_eval(piece, joints, rate, t):
    """World joints (N,J,2) of a simple piece at times t."""
    a0 = _arr(piece["from"], joints)
    a1 = _arr(piece["to"], joints)
    dur = piece["t1"] - piece["t0"]
    al = np.clip((t - piece["t0"]) / dur, 0, 1) if dur > 0 else np.ones_like(t)
    r = rate(al)
    if "target" in piece:
        tg = np.array([piece["target"].get(j, piece["to"][j]) for j in joints],
                      float)
    elif abs(rate.end - 1.0) > 1e-6 and abs(rate.end) > 1e-6:
        tg = a0 + (a1 - a0) / rate.end
    else:
        tg = a1
    return a0[None] + r[:, None, None] * (tg - a0)[None]


class LocoRun:
    """A contiguous walk/run/carry sequence of one character: a spline
    through the keyframe poses, a steady root, foot locking with
    two-bone leg IK, and a subtle hip bob."""

    def __init__(self, pieces, joints, rates, prev_contacts, opt):
        self.p = pieces
        self.J = joints
        self.ji = {j: i for i, j in enumerate(joints)}
        self.opt = opt
        self.t0 = pieces[0]["t0"]
        self.t1 = pieces[-1]["t1"]
        ts = [pieces[0]["t0"]] + [p["t1"] for p in pieces]
        self.ts = np.array(ts, float)
        W = [_arr(pieces[0]["from"], joints)] + [_arr(p["to"], joints)
                                                  for p in pieces]
        self.W = np.array(W)                                   # (K+1,J,2)
        O = [pieces[0].get("offset0") or pieces[0]["offset"]] + \
            [p["offset"] for p in pieces]
        self.O = np.array(O, float)[:, None, :]                # (K+1,1,2)
        self.L = self.W - self.O                               # rotated local
        self.rates = rates
        gaits = [p.get("gait") for p in pieces if p.get("gait")]
        self.gait = max(set(gaits), key=gaits.count) if gaits else None
        # contacts at every boundary
        C = [set(prev_contacts) if prev_contacts is not None
             else self._geom_contacts(0)]
        for k, p in enumerate(pieces, start=1):
            c = p.get("contacts")
            C.append(set(c) if c is not None else self._geom_contacts(k))
        self.C = C
        self._reground()
        self._prepare()

    def _reground(self):
        """PAM scales a figure about a *live* joint (by default its
        lankle).  When that ankle lifts in a walk/run keyframe, the whole
        scaled body rises with it -- a hop of (1 - scale) x lift that the
        Manim render shows too.  Re-seat each keyframe so its planted
        feet stay on the run's ground line; keyframes with no planted
        foot (run flight) take the interpolated correction of their
        neighbors.  The run's first and last keyframes are untouched, so
        the run still starts and ends exactly where Manim does."""
        K = len(self.p)
        self.shift = np.zeros(K + 1)
        ank = [a for _, _, a in LEGS if a in self.ji]
        if not ank:
            return
        c0 = [a for a in ank if a in self.C[0]] or ank
        ref = min(self.W[0, self.ji[a], 1] for a in c0)
        known = {}
        for k in range(K + 1):
            ck = [a for a in ank if a in self.C[k]]
            if ck:
                known[k] = ref - min(self.W[k, self.ji[a], 1] for a in ck)
        known[0] = 0.0
        known[K] = 0.0
        ks = np.array(sorted(known))
        self.shift = np.interp(np.arange(K + 1), ks,
                               np.array([known[k] for k in ks]))

    def _geom_contacts(self, k):
        out = set()
        ys = {a: self.L[k, self.ji[a], 1] for _, _, a in LEGS if a in self.ji}
        if ys:
            lo = min(ys.values())
            out = {a for a, y in ys.items() if y < lo + 0.03}
        return out

    # ── raw (pre-locking) motion ────────────────────────────────────────
    def raw(self, t):
        X = self._raw(t)
        X[:, :, 1] += _hermite_eval(self.ts, self.shift[:, None, None],
                                    self.mS, t)[:, :, 0]
        return X

    def _raw(self, t):
        if self.opt.locomotion == "exact":
            out = np.empty((len(t), len(self.J), 2))
            k = np.clip(np.searchsorted(self.ts, t, side="right") - 1,
                        0, len(self.p) - 1)
            for i, p in enumerate(self.p):
                sel = k == i
                if np.any(sel):
                    out[sel] = piece_eval(p, self.J, self.rates[p["rate"]],
                                          t[sel])
            return out
        return (_hermite_eval(self.ts, self.L, self.mL, t)
                + _hermite_eval(self.ts, self.O, self.mO, t))

    def _prepare(self):
        self.mL = _hermite_tangents(self.ts, self.L)
        self.mO = _hermite_tangents(self.ts, self.O)
        self.mS = _hermite_tangents(self.ts, self.shift[:, None, None])
        # lock intervals per ankle
        self.locks = {}
        self.ground = None
        self.has_legs = all(j in self.ji for leg in LEGS for j in leg)
        if not self.has_legs:
            return
        K = len(self.p)
        ji = self.ji
        legs = [np.linalg.norm(self.L[:, ji[k]] - self.L[:, ji[h]], axis=1)
                + np.linalg.norm(self.L[:, ji[a]] - self.L[:, ji[k]], axis=1)
                for h, k, a in LEGS]
        self.leg = float(np.mean(legs))
        self.cap = 0.06 * self.leg          # max hip drop for reaching
        # Which way each knee bends, decided once per run from the
        # keyframes (a per-frame choice could flip on near-straight legs).
        self.knee_side = {}
        for hip, knee, ank in LEGS:
            v1 = self.L[:, ji[ank]] - self.L[:, ji[hip]]
            v2 = self.L[:, ji[knee]] - self.L[:, ji[hip]]
            cr = float(np.sum(v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0]))
            self.knee_side[hip] = 1.0 if cr >= 0 else -1.0
        if not self.opt.footlock:
            return
        for hip, knee, ank in LEGS:
            ivs, cur = [], None
            for k in range(1, K + 1):
                on = ank in self.C[k - 1] and ank in self.C[k]
                if on:
                    cur = [k - 1, k] if cur is None else [cur[0], k]
                elif cur is not None:
                    ivs.append(cur); cur = None
            if cur is not None:
                ivs.append(cur)
            locks = []
            for a, b in ivs:
                ta, tb = self.ts[a], self.ts[b]
                ai = self.ji[ank]
                if a == 0:
                    pin = self.W[0, ai].copy()
                elif b == K:
                    pin = self.W[K, ai].copy()
                else:
                    tt = np.linspace(ta, tb, 33)
                    pin = self.raw(tt)[:, ai].mean(axis=0)
                # A foot that stays put from the run's start (or lands for
                # the final settle) can be left far behind (or reach far
                # ahead) when the root travels farther than the legs can
                # stride.  Instead of stretching or sliding, release it
                # (toe-off) once it is out of reach, or land it once it
                # comes into reach; the freed time becomes swing.
                if (a == 0) != (b == K):
                    tt = np.linspace(ta, tb, 61)
                    ok = self._reachable(hip, knee, ank, pin, tt)
                    if a == 0 and not ok.all():
                        i = int(np.argmin(ok))
                        tb = tt[max(i - 1, 1)]
                    elif b == K and not ok.all():
                        i = len(ok) - 1 - int(np.argmin(ok[::-1]))
                        ta = tt[min(i + 1, len(tt) - 2)]
                locks.append((ta, tb, pin))
            self.locks[ank] = locks
        pins = [pin[1] for v in self.locks.values() for (_, _, pin) in v]
        self.ground = min(pins) if pins else None

    def _reachable(self, hip, knee, ank, pin, tt):
        X = self.raw(tt)
        H, Kn, A = X[:, self.ji[hip]], X[:, self.ji[knee]], X[:, self.ji[ank]]
        L = np.linalg.norm(Kn - H, axis=1) + np.linalg.norm(A - Kn, axis=1)
        dx = H[:, 0] - pin[0]
        need = H[:, 1] - (pin[1] + np.sqrt(np.clip(L * L - dx * dx, 0, None)))
        return (np.abs(dx) < L) & (need <= self.cap)

    # ── final motion ────────────────────────────────────────────────────
    def _targets(self, t, X):
        """Ankle targets (planted pins, eased swings) and lock flags."""
        ji = self.ji
        # ankle targets and lock flags
        tgt, locked = {}, {}
        for _, _, ank in LEGS:
            ai = ji[ank]
            A = X[:, ai].copy()
            lk = np.zeros(len(t), bool)
            locks = self.locks.get(ank, [])
            if locks:
                corr = np.zeros((len(t), 2))
                # boundaries: (time, correction) sequence incl. run ends
                for (ta, tb, pin) in locks:
                    sel = (t >= ta) & (t <= tb)
                    A[sel] = pin
                    lk |= sel
                # blend corrections in the gaps between locks
                pts = []
                for (ta, tb, pin) in locks:
                    ca = pin - self.raw(np.array([ta]))[0, ai]
                    cb = pin - self.raw(np.array([tb]))[0, ai]
                    pts.append((ta, tb, ca, cb))
                edges = [(self.t0, np.zeros(2))]
                for (ta, tb, ca, cb) in pts:
                    edges.append((ta, ca))
                    edges.append((tb, cb))
                edges.append((self.t1, np.zeros(2)))
                for i in range(0, len(edges) - 1, 2):
                    (ga, ca), (gb, cb) = edges[i], edges[i + 1]
                    sel = (t > ga) & (t < gb) & ~lk
                    if np.any(sel) and gb > ga:
                        w = _smoothstep((t[sel] - ga) / (gb - ga))[:, None]
                        corr[sel] = (1 - w) * ca + w * cb
                A = np.where(lk[:, None], A, A + corr)
                # Swing between two plants: travel from pin to pin with
                # zero speed at lift-off and touch-down (smoothstep), and
                # keep the keyframes' own swing shape (their deviation from
                # a straight chord), faded in and out with sin(pi v) so it
                # adds no speed at the ends either.  A minimum clearance
                # arc keeps an early-released foot off the ground.
                for i in range(1, len(locks)):
                    ga, gb = locks[i - 1][1], locks[i][0]
                    pa, pb = locks[i - 1][2], locks[i][2]
                    sel = (t > ga) & (t < gb) & ~lk
                    if not np.any(sel) or gb <= ga:
                        continue
                    v = (t[sel] - ga) / (gb - ga)
                    ra = self.raw(np.array([ga]))[0, ai]
                    rb = self.raw(np.array([gb]))[0, ai]
                    dev = X[sel, ai] - (ra + (rb - ra) * v[:, None])
                    A[sel] = (pa + (pb - pa) * _smoothstep(v)[:, None]
                              + dev * np.sin(np.pi * v)[:, None])
                    if self.ground is not None:
                        A[sel, 1] = np.maximum(
                            A[sel, 1],
                            self.ground + 0.10 * self.leg * np.sin(np.pi * v))
            if self.ground is not None:
                A[:, 1] = np.maximum(A[:, 1], np.where(lk, A[:, 1], self.ground))
            tgt[ank], locked[ank] = A, lk
        return tgt, locked

    def _drop_raw(self, t, X, tgt, locked):
        """Hip drop needed to reach the planted feet, combined with the
        hip bob (before temporal smoothing)."""
        ji = self.ji
        r_in = max(self.ts[1] - self.ts[0], 1e-3)
        r_out = max(self.ts[-1] - self.ts[-2], 1e-3)
        env = np.minimum(_smoothstep((t - self.t0) / r_in),
                         _smoothstep((self.t1 - t) / r_out))
        drop_ik = np.zeros(len(t))
        lens = {}
        for hip, knee, ank in LEGS:
            H, Kn, A0 = X[:, ji[hip]], X[:, ji[knee]], X[:, ji[ank]]
            l1 = np.linalg.norm(Kn - H, axis=1)
            l2 = np.linalg.norm(A0 - Kn, axis=1)
            lens[hip] = (l1, l2)
            L = (l1 + l2) * STRAIGHT     # keep planted knees slightly bent
            A = tgt[ank]
            dx = H[:, 0] - A[:, 0]
            reach = np.sqrt(np.clip(L * L - dx * dx, 0, None))
            need = H[:, 1] - (A[:, 1] + reach)
            need = np.where(locked[ank], np.maximum(need, 0), 0)
            drop_ik = np.maximum(drop_ik, need)
        drop_ik = np.minimum(drop_ik, self.cap)

        # hip bob
        amp = BOB.get(self.gait, 0.0) * self.opt.bob
        bob = np.zeros(len(t))
        if amp > 0:
            st = []
            for v in self.locks.values():
                st += [(ta, tb) for (ta, tb, _) in v]
            st.sort()
            in_stance = np.zeros(len(t), bool)
            for ta, tb in st:
                sel = (t >= ta) & (t <= tb)
                u = (t[sel] - ta) / max(tb - ta, 1e-6)
                if self.gait == "run":
                    val = amp * np.sin(np.pi * u)               # compress
                else:
                    val = amp * (1 - np.sin(np.pi * u))         # vault
                bob[sel] = np.where(in_stance[sel], np.maximum(bob[sel], val), val)
                in_stance |= sel
            if self.gait == "run":
                # flight phases rise a little
                gaps = [(st[i][1], st[i + 1][0]) for i in range(len(st) - 1)
                        if st[i + 1][0] > st[i][1]]
                for ga, gb in gaps:
                    sel = (t > ga) & (t < gb) & ~in_stance
                    v = (t[sel] - ga) / (gb - ga)
                    bob[sel] = -0.6 * amp * np.sin(np.pi * v)
            bob *= env
        return np.maximum(drop_ik, bob) if amp > 0 else drop_ik

    def _drop(self, t):
        """Smoothed hip drop.  The raw curve has kinks where feet plant
        and lift (and is a max of two curves); it is dilated by 60 ms (so
        the smoothed curve still covers what the planted feet need) and
        then Gaussian-smoothed (sigma 30 ms), and tapered to zero at the
        run's ends so it meets the neighboring Manim poses exactly."""
        if getattr(self, "_drop_grid", None) is None:
            dt = 1.0 / 240.0
            n = max(int(math.ceil((self.t1 - self.t0) / dt)) + 1, 2)
            tg = np.linspace(self.t0, self.t1, n)
            Xg = self.raw(tg)
            tgt, locked = self._targets(tg, Xg)
            d = self._drop_raw(tg, Xg, tgt, locked)
            step = (self.t1 - self.t0) / (n - 1)
            r = max(int(round(0.06 / step)), 1)
            pad = np.pad(d, r, mode="edge")
            win = np.lib.stride_tricks.sliding_window_view(pad, 2 * r + 1)
            d = win.max(axis=1)
            sig = max(0.03 / step, 1.0)
            k = np.arange(-int(3 * sig), int(3 * sig) + 1)
            g = np.exp(-0.5 * (k / sig) ** 2)
            g /= g.sum()
            d = np.convolve(np.pad(d, len(k) // 2, mode="edge"), g, mode="valid")
            taper = np.minimum(_smoothstep((tg - self.t0) / 0.1),
                               _smoothstep((self.t1 - tg) / 0.1))
            self._drop_grid = (tg, d * taper)
        tg, d = self._drop_grid
        return np.interp(t, tg, d)

    # ── final motion ────────────────────────────────────────────────────
    def eval(self, t):
        t = np.asarray(t, float)
        X = self.raw(t)
        if not self.has_legs:
            return X
        if self.opt.locomotion == "exact" and not self.opt.footlock \
                and not self.opt.bob:
            # (Phase C5a) the walk exactly as traced: no leg is solved
            # again, so a knee that bends backward in a held pose (an
            # upright animal's standing_side_left) is not flipped
            return X
        ji = self.ji
        tgt, locked = self._targets(t, X)
        lens = {}
        for hip, knee, ank in LEGS:
            lens[hip] = (np.linalg.norm(X[:, ji[knee]] - X[:, ji[hip]], axis=1),
                         np.linalg.norm(X[:, ji[ank]] - X[:, ji[knee]], axis=1))
        drop = self._drop(t)

        Y = X.copy()
        lower = {ji[k] for _, k, _ in LEGS} | {ji[a] for _, _, a in LEGS}
        for j in range(len(self.J)):
            if j not in lower:
                Y[:, j, 1] -= drop

        # two-bone IK per leg (knee bends to the same side as in the pose)
        for hip, knee, ank in LEGS:
            H = Y[:, ji[hip]]
            A = tgt[ank]
            l1, l2 = lens[hip]
            D = A - H
            d = np.linalg.norm(D, axis=1)
            dmax = (l1 + l2) * (1 - 1e-9)
            dmin = np.abs(l1 - l2) + 1e-6
            # A planted foot that is out of reach even after the hip drop
            # rises in place (heel-off) instead of sliding: keep its x and
            # put it on the leg-length circle below the hip.
            lk = locked[ank]
            far = lk & (d > dmax)
            if np.any(far):
                dx = A[far, 0] - H[far, 0]
                ok = np.abs(dx) < dmax[far]
                yy = H[far, 1] - np.sqrt(np.clip(dmax[far] ** 2 - dx ** 2, 0, None))
                A = A.copy()
                A[np.flatnonzero(far)[ok], 1] = yy[ok]
                D = A - H
                d = np.linalg.norm(D, axis=1)
            dc = np.clip(d, dmin, dmax)
            # soft IK for swinging legs: approach full extension smoothly
            # (an exact solve snaps the knee as the leg straightens)
            ds = dmax * SOFT_IK
            soft = ~lk & (d > ds)
            if np.any(soft):
                w = dmax[soft] - ds[soft]
                dc[soft] = ds[soft] + w * (1 - np.exp(-(d[soft] - ds[soft]) / w))
            u = D / np.maximum(d, 1e-9)[:, None]
            A = H + u * dc[:, None]                       # reachable ankle
            cosa = np.clip((l1 ** 2 + dc ** 2 - l2 ** 2) / (2 * l1 * dc), -1, 1)
            sina = np.sqrt(1 - cosa ** 2)
            perp = np.stack([-u[:, 1], u[:, 0]], axis=1) * self.knee_side[hip]
            Kn = H + l1[:, None] * (cosa[:, None] * u + sina[:, None] * perp)
            Y[:, ji[knee]] = Kn
            Y[:, ji[ank]] = A
        return Y


def sampled_overlaps(T, name, t0, t1):
    """True when a sampled piece of *name* covers part of [t0, t1]."""
    return any(p["t0"] < t1 + 1e-9 and p["t1"] > t0 - 1e-9
               for p in (T.get("sampled") or {}).get(name, ()))


def drives_constraint(T, name, t0, t1):
    """True when *name* is the target of a contact constraint during
    part of [t0, t1].  Such a figure's motion is baked frame by frame
    rather than handed to one of Blender's easing curves: those only
    approximate Manim's rate functions, and a hand that is sampled
    exactly would drift off a wrist that is not."""
    fps = float(T.get("fps", 15))
    for c in T.get("constraints") or ():
        if c.get("target") != name or c.get("f1") is None:
            continue
        if c["f0"] / fps < t1 + 1e-9 and c["f1"] / fps > t0 - 1e-9:
            return True
    return False


def sample_times(T, name, t0, t1):
    """The trace's own frame times inside (t0, t1) on which a sampled
    piece of *name* has a sample."""
    fps = float(T.get("fps", 15))
    out = set()
    for p in (T.get("sampled") or {}).get(name, ()):
        for i in range(len(p["frames"])):
            t = p["t0"] + i / fps
            if t0 + 1e-9 < t < t1 - 1e-9:
                out.add(round(t, 9))
    return sorted(out)


def apply_sampled(T, name, joints, t, X, tc=None):
    """Overwrite, in world joints X (N,J,2) at times *t*, the joints
    that a sampled piece holds (trace version 5).

    A constrained limb's samples are the resolved positions Manim drew
    on each frame of the 15 fps clock; they replace whatever the
    ordinary pieces say for those joints.  Between two samples the
    position is interpolated linearly.  Nothing is solved here."""
    pieces = (T.get("sampled") or {}).get(name)
    if not pieces:
        return X
    fps = float(T.get("fps", 15))
    t = np.asarray(t, float)
    # (Milestone 10b) tc: the same times rounded as the trace's, to
    # decide which piece holds them (sample_character)
    tc = t if tc is None else np.asarray(tc, float)
    for p in pieces:
        sel = (tc >= p["t0"] - 1e-9) & (tc <= p["t1"] + 1e-9)
        if not np.any(sel):
            continue
        ts = p["t0"] + np.arange(len(p["frames"])) / fps
        for j in p["joints"]:
            if j not in joints:
                continue
            k = joints.index(j)
            for c in (0, 1):
                vals = [fr[j][c] for fr in p["frames"]]
                X[sel, k, c] = np.interp(t[sel], ts, vals)
    return X


def build_timeline(name, T, rates, opt):
    """Return [(kind, obj)] for one character: ("piece", p) or
    ("run", LocoRun)."""
    joints = T["cast"][name]["joints"]
    tr = sorted(T["tracks"].get(name, []), key=lambda p: (p["t0"], p["t1"]))
    out = []
    i = 0
    prev_contacts = None
    while i < len(tr):
        p = tr[i]
        if p.get("gait") and "local" in p and "offset" in p \
                and p["kind"] != "cut":
            j = i
            while j + 1 < len(tr):
                q = tr[j + 1]
                contiguous = abs(q["t0"] - tr[j]["t1"]) < 1e-3 \
                    and q["kind"] != "cut" and "local" in q and "offset" in q
                if not contiguous:
                    break
                if q.get("gait"):
                    j += 1
                    continue
                # one trailing settle piece (no root motion)
                if np.allclose(q["offset"], tr[j]["offset"], atol=1e-6) \
                        and q.get("view") == tr[j].get("view"):
                    j += 1
                break
            run = tr[i:j + 1]
            if sum(1 for q in run if q.get("gait")) >= 2:
                out.append(("run", LocoRun(run, joints, rates, prev_contacts,
                                           opt)))
                prev_contacts = run[-1].get("contacts")
                i = j + 1
                continue
        out.append(("piece", p))
        if p.get("contacts") is not None or p.get("pose"):
            prev_contacts = p.get("contacts")
        i += 1
    return out


def sample_character(name, T, rates, opt, frames):
    """Evaluate a character's world joints at the given frames (used by
    the verification tools; Blender itself only sees keyframes)."""
    joints = T["cast"][name]["joints"]
    t = (np.asarray(frames, float) - 1) / opt.fps
    # (Milestone 10b) which piece holds a frame is decided on times
    # rounded as the trace rounds its own (0.1 ms), so a frame that a cut
    # or a sampled piece starts on falls in it, as frame_of snaps such a
    # frame for the keys; the pieces are still evaluated at exact times
    tc = np.round(t, 4)
    X = np.repeat(_arr(T["initial"][name], joints)[None], len(t), axis=0)
    for kind, obj in build_timeline(name, T, rates, opt):
        if kind == "run":
            sel = (tc >= obj.t0) & (tc <= obj.t1)
            if np.any(sel):
                X[sel] = obj.eval(t[sel])
            X[tc > obj.t1] = obj.W[-1]
        else:
            p = obj
            sel = (tc >= p["t0"]) & (tc <= p["t1"])
            if np.any(sel) and p["t1"] > p["t0"]:
                X[sel] = piece_eval(p, joints, rates[p["rate"]], t[sel])
            X[tc > p["t1"]] = _arr(p["to"], joints)
            if p["t1"] <= p["t0"]:
                X[tc >= p["t0"]] = _arr(p["to"], joints)
    return apply_sampled(T, name, joints, t, X, tc)


# ═════════════════════════════════════════════════════════════════════════
#  Keyframe assembly
# ═════════════════════════════════════════════════════════════════════════

class KeyList:
    """Keys shared by all channels of one animated thing.  values are
    (n_channels,) arrays; spec is the interpolation of the segment that
    *starts* at this key: ("LINEAR"|"CONSTANT"|<Penner>, easing)."""

    def __init__(self, fps):
        self.fps = fps
        self.f, self.v, self.spec = [], [], []

    def frame(self, t):
        return frame_of(t, self.fps)

    def add(self, t, vals, spec=("LINEAR", "AUTO")):
        f = self.frame(t)
        vals = np.asarray(vals, float).ravel()
        if self.f and f <= self.f[-1] + 1e-6:
            if np.allclose(self.v[-1], vals, atol=1e-6):
                self.spec[-1] = spec
                return
            # hard cut: the new value lands on the cut's own frame (as in
            # Manim); the old one is held until just before it.  If the
            # previous key is too close to move back, jump just after.
            self.spec[-1] = ("CONSTANT", "AUTO")
            if abs(f - self.f[-1]) < 1e-6 and (
                    len(self.f) < 2 or self.f[-2] < self.f[-1] - 2 * CUT_NUDGE):
                self.f[-1] -= CUT_NUDGE
                f = self.f[-1] + CUT_NUDGE
            else:
                f = self.f[-1] + CUT_NUDGE
        self.f.append(f)
        self.v.append(vals)
        self.spec.append(spec)


def assemble_character(name, T, rates, opt, native):
    joints = T["cast"][name]["joints"]
    keys = KeyList(opt.fps)
    keys.add(0.0, _arr(T["initial"][name], joints))
    nbake = 0
    for kind, obj in build_timeline(name, T, rates, opt):
        if kind == "run":
            ts = _inner_times(obj.t0, obj.t1, opt.fps)
            tt = np.concatenate([[obj.t0], ts, [obj.t1]])
            if sampled_overlaps(T, name, obj.t0, obj.t1):
                tt = np.array(sorted(set(np.round(tt, 9))
                                     | set(sample_times(T, name, obj.t0,
                                                        obj.t1))))
            Y = apply_sampled(T, name, joints, tt, obj.eval(tt))
            for i, t in enumerate(tt):
                keys.add(t, Y[i])
            nbake += len(tt)
            continue
        p = obj
        a0 = _arr(p["from"], joints)
        a1 = _arr(p["to"], joints)
        if p["kind"] == "cut" or p["t1"] <= p["t0"]:
            # a constrained limb is its samples on the cut's own frame
            # too (and just before it, while a sampled piece ends there)
            if sampled_overlaps(T, name, p["t0"], p["t0"]):
                a0, a1 = (apply_sampled(T, name, joints, np.array([t]),
                                        a.reshape(1, -1, 2).copy())[0]
                          for a, t in ((a0, p["t0"] - 1e-6), (a1, p["t0"])))
            # a key already on the cut's frame (the end of the move
            # before it) is the pose held until the cut, so the cut's
            # frame shows the pose after it, as Manim draws it
            if not (keys.f and abs(keys.frame(p["t0"]) - keys.f[-1]) < 1e-6):
                keys.add(p["t0"], a0)
            keys.add(p["t0"], a1)
            continue
        r = rates[p["rate"]]
        nat = None if (opt.exact and p["rate"] != "linear") else native.get(p["rate"])
        if "target" in p:
            nat = None
        # A constrained limb does not follow the piece's own curve: bake
        # the piece and lay the samples over it.
        held = sampled_overlaps(T, name, p["t0"], p["t1"])
        if held or drives_constraint(T, name, p["t0"], p["t1"]) \
                or drives_prop_contact(T, name, p["t0"], p["t1"]):
            nat = None
        if nat is not None:
            keys.add(p["t0"], a0, (nat[0], nat[1]))
            keys.add(p["t1"], a1)
        else:
            ts = _inner_times(p["t0"], p["t1"], opt.fps)
            tt = np.concatenate([[p["t0"]], ts, [p["t1"]]])
            if held:
                tt = np.array(sorted(set(np.round(tt, 9))
                                     | set(sample_times(T, name, p["t0"],
                                                        p["t1"]))))
            Y = piece_eval(p, joints, r, tt)
            Y[-1] = a1
            if held:
                Y = apply_sampled(T, name, joints, tt, Y)
            for i, t in enumerate(tt):
                keys.add(t, Y[i])
            nbake += len(tt)
    return keys, nbake


def _inner_times(t0, t1, fps):
    f0, f1 = 1 + t0 * fps, 1 + t1 * fps
    fr = np.arange(math.floor(f0) + 1, math.ceil(f1))
    fr = fr[(fr > f0 + 1e-6) & (fr < f1 - 1e-6)]
    return (fr - 1) / fps


# The camera's tilt follows the framing (Milestone 8): the full --tilt
# in shots at least TILT_FULL_W wide, level (straight on, as in Manim) in
# shots TILT_LEVEL_W wide or less, and in between in proportion.  In a
# close shot the floor is out of the frame, so the tilt adds nothing,
# and it would move anything in front of or behind the figures up or
# down on the screen by depth * sin(tilt) -- a large part of an insert.
TILT_FULL_W = 6.0
TILT_LEVEL_W = 2.0


def tilt_for_width(w, opt):
    """The camera's tilt (radians) for a frame *w* units wide."""
    if opt.look == "flat":
        return 0.0
    base = math.radians(opt.tilt)
    if opt.camera == "wide":
        return base             # one held shot: as before
    u = (float(w) - TILT_LEVEL_W) / (TILT_FULL_W - TILT_LEVEL_W)
    return base * min(1.0, max(0.0, u))


def assemble_camera(T, rates, opt, native):
    """Camera keys, one row per key: [center x, center y, width, rotation
    about x, location y, location z] (the last three from the tilt for
    the width; see tilt_for_width)."""
    keys = KeyList(opt.fps)
    c0 = T.get("camera_initial") or (T["camera"][0]["from"] if T["camera"]
                                     else {"center": [0, 0],
                                           "width": T["frame"]["width"]})

    def v(c):
        if isinstance(c, dict):
            c = [c["center"][0], c["center"][1], c["width"]]
        tl = tilt_for_width(c[2], opt)
        return np.array([c[0], c[1], c[2], math.pi / 2 - tl,
                         -CAM_DIST * math.cos(tl),
                         c[1] + CAM_DIST * math.sin(tl)])
    keys.add(0.0, v(c0))
    for p in T["camera"]:
        a0, a1 = v(p["from"]), v(p["to"])
        if p["t1"] <= p["t0"]:
            keys.add(p["t0"], a0); keys.add(p["t0"], a1)
            continue
        nat = None if (opt.exact and p["rate"] != "linear") else native.get(p["rate"])
        if abs(a0[3] - a1[3]) > 1e-9:
            nat = None          # the tilt changes over the move: bake it
        if nat is not None:
            keys.add(p["t0"], a0, (nat[0], nat[1])); keys.add(p["t1"], a1)
        else:
            r = rates[p["rate"]]
            ts = _inner_times(p["t0"], p["t1"], opt.fps)
            tt = np.concatenate([[p["t0"]], ts, [p["t1"]]])
            al = (tt - p["t0"]) / (p["t1"] - p["t0"])
            rr = r(al)
            if abs(r.end - 1) > 1e-6 and abs(r.end) > 1e-6:
                rr = rr / r.end
            for t, x in zip(tt, rr):
                keys.add(t, v(a0[:3] + x * (a1[:3] - a0[:3])))
    return keys


def load_rates(T):
    rates = {n: Rate(n, s) for n, s in T.get("rate_funcs", {}).items()}
    rates.setdefault("linear", Rate("linear"))
    for tr in T["tracks"].values():
        for p in tr:
            rates.setdefault(p["rate"], Rate(p["rate"]))
    for p in T.get("camera", []):
        rates.setdefault(p["rate"], Rate(p["rate"]))
    return rates


# ═════════════════════════════════════════════════════════════════════════
#  Blender side
# ═════════════════════════════════════════════════════════════════════════

def _lin(c):
    """sRGB component -> scene-linear (Blender colors are linear)."""
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(h):
    h = h.lstrip("#")[:6]
    return tuple(_lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)


def _fcurves(act):
    """Blender 4.4+/5.x use layered actions; older use act.fcurves."""
    if hasattr(act, "fcurves") and act.fcurves is not None:
        try:
            return list(act.fcurves)
        except Exception:
            pass
    out = []
    for layer in getattr(act, "layers", []):
        for strip in layer.strips:
            for cb in strip.channelbags:
                out += list(cb.fcurves)
    return out


def _id_fcurves(idblock):
    """FCurves animating *idblock*.  Blender 4.4+ may share one layered
    action between several IDs (e.g. a camera object and its camera
    data), each with its own slot, so look in that ID's slot first."""
    ad = idblock.animation_data
    act = ad.action
    slot = getattr(ad, "action_slot", None)
    if slot is not None and getattr(act, "layers", None):
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                cb = None
                if hasattr(strip, "channelbag"):
                    try:
                        cb = strip.channelbag(slot)
                    except Exception:
                        cb = None
                if cb is not None:
                    out += list(cb.fcurves)
        if out:
            return out
    return _fcurves(act)


def _fcurve(idblock, path, index):
    """Create (via keyframe_insert, which works on 3.x-5.x) and return the
    fcurve animating idblock.path[index]."""
    prop = idblock.bl_rna.properties.get(path)
    if prop is not None and not getattr(prop, "is_array", False):
        idblock.keyframe_insert(path, frame=0.0)        # scalar property
        index = 0
    else:
        try:
            idblock.keyframe_insert(path, index=index, frame=0.0)
        except TypeError:
            # nested scalar, e.g. 'constraints["hold"].influence'
            idblock.keyframe_insert(path, frame=0.0)
            index = 0
    for fc in _id_fcurves(idblock):
        if fc.data_path == path and fc.array_index == index:
            fc.keyframe_points.clear() if hasattr(fc.keyframe_points, "clear") \
                else [fc.keyframe_points.remove(k) for k in
                      list(fc.keyframe_points)[::-1]]
            return fc
    raise RuntimeError(f"fcurve {path}[{index}] not found")


_INTERP_IDS = {}
_EASING_IDS = {}


def _enum_ids(bpy):
    if _INTERP_IDS:
        return
    for prop, table in (("interpolation", _INTERP_IDS), ("easing", _EASING_IDS)):
        items = bpy.types.Keyframe.bl_rna.properties[prop].enum_items
        for it in items:
            table[it.identifier] = it.value


def write_fcurve(bpy, fc, frames, values, specs):
    n = len(frames)
    kp = fc.keyframe_points
    kp.add(n)
    co = np.empty(2 * n, np.float32)
    co[0::2] = frames
    co[1::2] = values
    kp.foreach_set("co", co)
    interp = [s[0] for s in specs]
    eas = [s[1] for s in specs]
    try:
        kp.foreach_set("interpolation",
                       np.array([_INTERP_IDS[i] for i in interp], np.int32))
        kp.foreach_set("easing",
                       np.array([_EASING_IDS[e] for e in eas], np.int32))
    except Exception:
        for k, i, e in zip(kp, interp, eas):
            k.interpolation = i
            k.easing = e
    # flat handles at the keys (only BEZIER keys would use them)
    try:
        kp.foreach_set("handle_left", co)
        kp.foreach_set("handle_right", co)
    except Exception:
        pass
    fc.update()


def apply_keys(bpy, idblock, path, chans, keys):
    """chans: list of (array_index, column, transform)."""
    if not keys.f:
        return
    F = np.array(keys.f)
    V = np.array(keys.v)
    for index, col, tf in chans:
        fc = _fcurve(idblock, path, index)
        write_fcurve(bpy, fc, F, tf(V[:, col]), keys.spec)


def verify_native(bpy, rates, opt):
    """Pick a native Blender easing for each rate function and verify it
    against Blender's own fcurve evaluation."""
    _enum_ids(bpy)
    native = {}
    ob = bpy.data.objects.new("_ease_probe", None)
    bpy.context.scene.collection.objects.link(ob)
    for name, r in rates.items():
        if name == "linear":
            cand = ("LINEAR", "AUTO", 0.0)
        else:
            cand = best_native(r, opt.tol)
        if cand is None:
            continue
        ob.animation_data_clear()
        fc = _fcurve(ob, "location", 0)
        write_fcurve(bpy, fc, np.array([1.0, 101.0]), np.array([0.0, 1.0]),
                     [(cand[0], cand[1]), ("LINEAR", "AUTO")])
        u = np.linspace(0, 1, 101)
        got = np.array([fc.evaluate(1 + 100 * x) for x in u])
        err = float(np.max(np.abs(got - r(u))))
        if err <= max(opt.tol, 1e-4) + 1e-4:
            native[name] = (cand[0], cand[1], err)
    bpy.data.objects.remove(ob)
    return native


# ── look: materials, meshes, stage, bubbles ─────────────────────────────

ENGINE_EEVEE = ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE")   # 4.2-4.4 / 3.x, 5.x
CAM_DIST = 20.0
TORSO_JOINTS = {"neck", "torso", "torso_left", "torso_right"}
REF_HEIGHT = 5.1          # head-to-ankle height of a default front-view figure
LIMB_R, TORSO_R, NECK_R, HEAD_R = 0.20, 0.15, 0.09, 0.50
SHOULDER_R = 2 * TORSO_R  # neck-to-shoulder bars
INNER_JOINTS = {"torso", "torso_left", "torso_right"}   # inside the chest
HEM_JOINTS = {"lhip", "rhip"}         # inside the hem (when there is one)
CLOTHED_JOINTS = {"lshoulder", "rshoulder", "lhip", "rhip"}
SHOE_L, SHOE_W, SHOE_H = 0.85, 0.50, 0.34    # shoe size (times figure scale)
SHOE_FWD = 0.22                              # toe-ward offset of its center
HINGE_SCALE = 1.15        # knee/elbow balls this much wider than the limb
HINGES = {"lknee", "rknee", "lelbow", "relbow"}
CHEST_CORNERS = ("lshoulder", "rshoulder", "rhip", "lhip")
CHEST_DEPTH = 0.50        # front-to-back thickness of the chest slab (deep
                          # enough to hold the tops of the thighs)
CHEST_PAD = 0.24          # extra width, so side views still show a body
CHEST_GRID = 8            # chest surface subdivisions (for the bust)
FEMALE_TOP = 0.45         # female chest: top width relative to the shoulders
FEMALE_FLARE = 1.6        # female chest: bottom at least this x the top
HEM_MALE = 0.30           # the torso reaches this far below the hips (a
HEM_FEMALE = 0.50         # shirt / a short dress), times figure scale; the
                          # legs come out from under it
HEM_FLARE = 1.12          # the hem is this much wider than the hips
# tapered limbs: radius (times LIMB_R * figure scale) at the near and far
# end of each segment
LIMB_TAPER = {("shoulder", "elbow"): (1.0, 0.82),
              ("elbow", "wrist"): (0.82, 0.62),
              ("hip", "knee"): (1.15, 0.85),
              ("knee", "ankle"): (0.85, 0.62)}
BUST_R = 0.20             # female chest: bust radius (times figure scale)
BUST_U, BUST_V = 0.27, 0.30   # bust position across / down the chest
FONT_PATHS = (
    "/System/Library/Fonts/Supplemental/Courier New Bold.ttf",
    "/Library/Fonts/Courier New Bold.ttf",
    "C:/Windows/Fonts/courbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
)


def _socket(node, *names):
    for n in names:
        if n in node.inputs:
            return node.inputs[n]
    return None


def material(bpy, name, color, roughness=0.35, emission=False):
    """A Principled material (or an unlit emission material for bubbles).
    diffuse_color is set too, so Workbench looks shows the same color."""
    m = bpy.data.materials.new(name)
    m.diffuse_color = color
    if bpy.app.version < (5, 0, 0):              # always on in Blender 5+
        m.use_nodes = True
    nt = getattr(m, "node_tree", None)
    if nt is None:
        return m
    try:
        if emission:
            for n in list(nt.nodes):
                nt.nodes.remove(n)
            em = nt.nodes.new("ShaderNodeEmission")
            em.inputs["Color"].default_value = color
            em.inputs["Strength"].default_value = 1.0
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
        else:
            b = nt.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = color
            b.inputs["Roughness"].default_value = roughness
            sp = _socket(b, "Specular IOR Level", "Specular")
            if sp is not None:
                sp.default_value = 0.5
    except Exception as exc:
        print("material setup:", exc)
    m.roughness = roughness
    return m


def _shade_smooth(ob):
    for p in ob.data.polygons:
        p.use_smooth = True


def frame_of(t, fps):
    """Frame number of time t.  Trace times are rounded to 0.1 ms, so a
    time meant to fall on a frame can land a hair after it; snap those
    back, or a cut or an exit slips one frame late."""
    f = 1.0 + t * fps
    r = round(f)
    return float(r) if abs(f - r) < 0.01 else f


def key_visibility(objs, seq, fps):
    """Key hide_render / hide_viewport on *objs* at the (t, visible)
    changes in *seq*, with CONSTANT interpolation.  (Boolean fcurves
    default to Bezier; Blender 5.x evaluates them as discrete steps,
    but 4.x truncates the interpolated value, so a prop or bubble keyed
    hidden ... visible shows up early.)"""
    for o in objs:
        for t, on in seq:
            f = frame_of(t, fps)
            o.hide_render = not on
            o.hide_viewport = not on
            o.keyframe_insert("hide_render", frame=f)
            o.keyframe_insert("hide_viewport", frame=f)
        if o.animation_data and o.animation_data.action:
            for fc in _id_fcurves(o):
                if fc.data_path in ("hide_render", "hide_viewport"):
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"


def unit_bone_mesh(bpy):
    """Unit-radius cylinder from y=0 to y=1 (Stretch To works along local
    Y); each bone object scales X/Z to its own radius."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=1.0, depth=1.0)
    ob = bpy.context.active_object
    ob.rotation_euler = (math.pi / 2, 0, 0)
    bpy.ops.object.transform_apply(rotation=True)
    for v in ob.data.vertices:
        v.co.y += 0.5          # base at origin
    _shade_smooth(ob)
    me = ob.data
    me.materials.append(None)      # one slot; each object links its own
    bpy.data.objects.remove(ob)
    return me


def unit_ball_mesh(bpy):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=24, ring_count=12)
    ob = bpy.context.active_object
    _shade_smooth(ob)
    me = ob.data
    me.materials.append(None)      # one slot; each object links its own
    bpy.data.objects.remove(ob)
    return me


def figure_scale(T, name):
    """Size factor of a character relative to a default PAM figure, so
    small characters (scaled figures, dogs) get proportionally thinner
    limbs.  It is read from the height of the first pose; a person whose
    first pose is well short of their standing height (lying, sitting,
    bent over) is as big as they are standing."""
    ys = [p[1] for p in T["initial"][name].values()]
    h = max(ys) - min(ys)
    stand = standing_height(T, name)
    if stand is not None and h < STANDING_MIN * stand:
        h = stand
    return float(np.clip(h / REF_HEIGHT, 0.3, 1.5))


STANDING_MIN = 0.85


def standing_height(T, name):
    """How tall person *name* is standing up, from the bones of their
    first pose (their lengths before the body's scale, laid end to end),
    or None: not a person, or a trace without "body_scales"."""
    rows = (T.get("body_scales") or {}).get(name) or []
    J = T["initial"][name]
    need = ("head", "neck", "lhip", "rhip", "lknee", "rknee",
            "lankle", "rankle")
    if not rows or any(j not in J for j in need):
        return None
    sx, sy = float(rows[0][1]), float(rows[0][2])
    if sx <= 0 or sy <= 0:
        return None
    P = {j: np.array([J[j][0] / sx, J[j][1] / sy]) for j in need}
    d = lambda a, b: float(np.linalg.norm(a - b))
    hips = (P["lhip"] + P["rhip"]) / 2
    legs = max(d(P[s + "hip"], P[s + "knee"]) + d(P[s + "knee"],
               P[s + "ankle"]) for s in "lr")
    return sy * (d(P["head"], P["neck"]) + d(P["neck"], hips) + legs)


def edge_radius(a, b, sf, look):
    if look == "flat":
        return BONE_R
    if {a, b} in ({"neck", "lshoulder"}, {"neck", "rshoulder"}):
        r = SHOULDER_R
    elif {a, b} & {"head"}:
        r = NECK_R
    elif {a, b} & TORSO_JOINTS:
        r = TORSO_R
    else:
        r = LIMB_R
    return r * sf


def ground_level(T):
    """Lowest ankle/paw height anywhere in the trace (the stage floor)."""
    lo = None
    for name, info in T["cast"].items():
        feet = [j for j in info["joints"] if "ankle" in j or "paw" in j]
        if not feet:
            continue
        cands = [T["initial"].get(name) or {}]
        cands += [p["to"] for p in T["tracks"].get(name, [])]
        for c in cands:
            for j in feet:
                if j in c:
                    lo = c[j][1] if lo is None else min(lo, c[j][1])
    return lo


def floor_schedule(T):
    """[(t, ground_y)]: the floor height for each stretch of the film,
    taken as the lowest foot among the characters on stage whenever the
    cast on stage changes.  Scenes stand characters at different
    heights, so one floor for the whole film would leave some floating."""
    feet = {n: [j for j in info["joints"] if "ankle" in j or "paw" in j]
            for n, info in T["cast"].items()}
    tracks = {n: sorted(T["tracks"].get(n, []), key=lambda p: p["t1"])
              for n in T["cast"]}

    def pos_at(n, t):
        cur = T["initial"].get(n) or {}
        for p in tracks[n]:
            if p["t1"] <= t + 1e-6:
                cur = p["to"]
            else:
                break
        return cur

    events = sorted({row[0] for rows in T["visibility"].values()
                     for row in rows})
    state = {n: False for n in T["cast"]}
    vis_rows = {n: sorted(T["visibility"].get(n, [])) for n in T["cast"]}
    out = []
    for t in events:
        for n, rows in vis_rows.items():
            for tt, on, _ in rows:
                if tt <= t + 1e-6:
                    state[n] = bool(on)
        ys = []
        for n, on in state.items():
            if on and feet[n]:
                c = pos_at(n, t + 0.5)        # just after a fade-in starts
                ys += [c[j][1] for j in feet[n] if j in c]
        if ys:
            g = min(ys)
            if not out or abs(out[-1][1] - g) > 0.05:
                out.append((t, g))
    return out


def setup_look(bpy, sc, T, opt, bg_rgb):
    """Render engine, lights and stage for the chosen --look."""
    if opt.look == "flat":
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light = "FLAT"
        sh.color_type = "MATERIAL"
        sh.background_type = "WORLD"
        return
    if opt.look == "studio":
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light = "STUDIO"
        sh.color_type = "MATERIAL"
        sh.background_type = "WORLD"
        sh.show_shadows = True
        sh.show_cavity = True
        sh.show_specular_highlight = True
        sh.shadow_intensity = 0.6
        sc.display.light_direction = (0.4, -0.6, 0.7)
    else:                                              # "eevee"
        engines = [e.identifier for e in
                   sc.render.bl_rna.properties["engine"].enum_items]
        sc.render.engine = next(e for e in ENGINE_EEVEE if e in engines)
        ee = sc.eevee
        for attr, val in (("taa_render_samples", 32), ("use_soft_shadows", True),
                          ("use_gtao", True), ("gtao_distance", 1.0),
                          ("use_shadows", True)):
            if hasattr(ee, attr):
                try:
                    setattr(ee, attr, val)
                except Exception:
                    pass
        # key light: sun from the front-left, casting shadows back onto
        # the floor and the back wall
        sun = bpy.data.lights.new("Key", "SUN")
        sun.energy = 3.5
        if hasattr(sun, "angle"):
            sun.angle = math.radians(4)
        so = bpy.data.objects.new("Key", sun)
        so.rotation_euler = (math.radians(42), 0, math.radians(-28))
        sc.collection.objects.link(so)
        # soft fill near the camera (no shadows)
        fill = bpy.data.lights.new("Fill", "AREA")
        fill.energy = 900
        fill.size = 12
        if hasattr(fill, "use_shadow"):
            fill.use_shadow = False
        fo = bpy.data.objects.new("Fill", fill)
        fo.location = (6, -14, 4)
        fo.rotation_euler = (math.radians(75), 0, math.radians(25))
        sc.collection.objects.link(fo)
        try:
            sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
        except Exception:
            pass
    # stage: floor at the on-stage characters' feet and a back wall
    sched = floor_schedule(T)
    if not sched:
        g = ground_level(T)
        if g is None:
            return
        sched = [(0.0, g)]
    stage = material(bpy, "Stage", tuple(min(1.0, c * 2.2 + 0.01) for c in bg_rgb)
                     + (1.0,), roughness=0.8)
    floor_z = sched[0][1] - LIMB_R * 0.6
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, floor_z))
    fl = bpy.context.active_object
    fl.name = "Floor"
    fl.data.materials.append(stage)
    if len(sched) > 1:
        for k, (t, g) in enumerate(sched):
            fl.location.z = g - LIMB_R * 0.6
            fl.keyframe_insert("location", index=2,
                               frame=1.0 if k == 0 else frame_of(t, opt.fps))
        for fc in _id_fcurves(fl):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
    # tall enough to reach below the floor at every height it takes
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 4.0, floor_z),
                                     rotation=(math.pi / 2, 0, 0))
    wl = bpy.context.active_object
    wl.name = "BackWall"
    wl.data.materials.append(stage)


def _rounded_rect(w, h, r, n=6):
    r = min(r, w / 2, h / 2)
    pts = []
    for cx, cz, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
                       (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def _flat_mesh(bpy, name, pts2d, y):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, z) for x, z in pts2d], [], [list(range(len(pts2d)))])
    me.update()
    return me


def _font(bpy):
    for p in FONT_PATHS:
        if os.path.exists(p):
            try:
                return bpy.data.fonts.load(p, check_existing=True)
            except Exception:
                pass
    return None


def _font_metrics(bpy, font):
    """Character advance and line height of *font* at size 1, measured
    once from a probe text object."""
    cu = bpy.data.curves.new("_probe", "FONT")
    if font is not None:
        cu.font = font
    cu.size = 1.0
    ob = bpy.data.objects.new("_probe", cu)
    bpy.context.scene.collection.objects.link(ob)
    cu.body = "M" * 20
    bpy.context.view_layer.update()
    adv = ob.dimensions.x / 20.0
    cu.body = "M\nM\nM\nM"
    bpy.context.view_layer.update()
    line_h = ob.dimensions.y / 4.0
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    return max(adv, 1e-3), max(line_h, 1e-3)


def has_chest(joints, look):
    return look != "flat" and all(j in joints for j in CHEST_CORNERS)


def is_torso_edge(a, b):
    """Edges that the chest slab replaces: the struts inside the torso
    (shoulders/hips to the torso joints) and the shoulder and hip bars."""
    inner = {"torso", "torso_left", "torso_right"}
    ends = {a, b}
    if ends & inner:
        return not ends & {"neck", "head"}
    return ends in ({"lshoulder", "rshoulder"}, {"lhip", "rhip"})


def is_female(name, info, opt):
    """--female/--male override the screenplay; otherwise the cast's
    "gender", and a "narrow" build counts as female when none is given."""
    if name in opt.female:
        return True
    if name in opt.male:
        return False
    g = (info.get("gender") or "").lower()
    if g:
        return g == "female"
    return (info.get("build") or "") == "narrow"


def limb_taper(a, b):
    """(radius factor at a, at b) for a tapered limb segment, or None."""
    def kind(j):
        return j[1:] if j[:1] in ("l", "r") else j
    ka, kb = kind(a), kind(b)
    if (ka, kb) in LIMB_TAPER and a[:1] == b[:1]:
        return LIMB_TAPER[ka, kb]
    if (kb, ka) in LIMB_TAPER and a[:1] == b[:1]:
        fb, fa = LIMB_TAPER[kb, ka]
        return fa, fb
    return None


def chest_corner_values(V, joints, female, sf, hem=1.0):
    """Chest corner positions for every key (columns x, y for the four
    corners in CHEST_CORNERS order), derived from the shoulders and hips.
    Male: the joints' own spread plus padding (wide top, narrow bottom).
    Female: a narrower top and a wider bottom.  Both keep a minimum width
    so a side view still shows a body."""
    ji = {j: i for i, j in enumerate(joints)}
    P = lambda j: V[:, 2 * ji[j]:2 * ji[j] + 2]
    ls, rs, rh, lh = (P(j) for j in CHEST_CORNERS)
    pad = CHEST_PAD * sf / 2

    def frame(a, b):
        mid = (a + b) / 2
        half = (b - a) / 2
        n = np.linalg.norm(half, axis=1)
        d = np.where(n[:, None] > 1e-4, half / np.maximum(n, 1e-9)[:, None],
                     np.array([1.0, 0.0]))
        return mid, d, n

    ms, ds, ns = frame(ls, rs)
    mh, dh, nh = frame(lh, rh)
    # the hips run the way the shoulders do: in profile both hips share a
    # point, or cross it, and the slab must not twist to a point there
    dh = np.where(nh[:, None] > 1e-4, dh, ds)
    dh = np.where((dh * ds).sum(axis=1)[:, None] < 0, -dh, dh)
    if female:
        top = FEMALE_TOP * ns + pad
        bot = np.maximum(nh + pad, FEMALE_FLARE * top)
    else:
        top = ns + pad
        bot = nh + pad
    # the hem: the torso continues below the hips, along the body's axis
    axis = mh - ms
    n = np.linalg.norm(axis, axis=1)
    axis = np.where(n[:, None] > 1e-4, axis / np.maximum(n, 1e-9)[:, None],
                    np.array([0.0, -1.0]))
    drop = (HEM_FEMALE if female else HEM_MALE) * sf * hem
    mb = mh + axis * drop
    bot = bot * (HEM_FLARE if hem > 0 else 1.0)
    out = [ms - ds * top[:, None], ms + ds * top[:, None],
           mb + dh * bot[:, None], mb - dh * bot[:, None]]
    return np.concatenate(out, axis=1)


def bust_values(CV):
    """Per-key centers of the two bust shapes: points on the upper
    chest, a bilinear blend of the four chest corners."""
    ls, rs, rh, lh = (CV[:, 2 * i:2 * i + 2] for i in range(4))
    out = []
    for u in (BUST_U, 1 - BUST_U):
        v = BUST_V
        out.append((1 - u) * (1 - v) * ls + u * (1 - v) * rs
                   + u * v * rh + (1 - u) * v * lh)
    return np.concatenate(out, axis=1)


def build_chest(bpy, col, name, corners, mat, sf, female):
    """A solid chest: a subdivided box whose surface is a bilinear blend
    of four corner empties (hook modifiers with bilinear vertex weights),
    beveled for a rounded look.  (Female busts are separate objects; see
    bust_values.)"""
    import bmesh
    d = CHEST_DEPTH * sf / 2
    nu = nv = CHEST_GRID
    bm = bmesh.new()
    front, back = {}, {}
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            front[i, j] = bm.verts.new((0.0, -d, 0.0))
            back[i, j] = bm.verts.new((0.0, d, 0.0))
    for j in range(nv):
        for i in range(nu):
            bm.faces.new([front[i, j], front[i + 1, j], front[i + 1, j + 1],
                          front[i, j + 1]])
            bm.faces.new([back[i, j + 1], back[i + 1, j + 1], back[i + 1, j],
                          back[i, j]])
    ring = ([(i, 0) for i in range(nu)] + [(nu, j) for j in range(nv)]
            + [(i, nv) for i in range(nu, 0, -1)] + [(0, j) for j in range(nv, 0, -1)])
    for k in range(len(ring)):
        a, b = ring[k], ring[(k + 1) % len(ring)]
        bm.faces.new([front[a], front[b], back[b], back[a]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(f"{name}.chest")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(f"{name}.chest", me)
    col.objects.link(ob)
    ob.data.materials.append(mat)
    # bilinear corner weights: (u, v) = (0,0) ls, (1,0) rs, (1,1) rh, (0,1) lh
    groups = [ob.vertex_groups.new(name=c) for c in CHEST_CORNERS]
    for vtx in me.vertices:
        idx = vtx.index // 2
        i, j = idx % (nu + 1), idx // (nu + 1)
        u, v = i / nu, j / nv
        for g, w in zip(groups, ((1 - u) * (1 - v), u * (1 - v), u * v,
                                 (1 - u) * v)):
            if w > 0:
                g.add([vtx.index], w, "REPLACE")
    for g, corner in zip(groups, CHEST_CORNERS):
        h = ob.modifiers.new(f"hook {corner}", "HOOK")
        h.object = corners[corner]
        h.vertex_group = g.name
    bev = ob.modifiers.new("round", "BEVEL")
    bev.width = 0.06 * sf
    bev.segments = 3
    if hasattr(bev, "limit_method"):
        bev.limit_method = "ANGLE"
        if hasattr(bev, "angle_limit"):
            # only the slab's real edges, not the grid lines inside it
            # (those make spikes at a flared hem's corners)
            bev.angle_limit = math.radians(60)
    for poly in me.polygons:
        poly.use_smooth = True
    return ob


def combine_vis(seq, hidden_rows):
    """Visibility (t, on) changes for something shown when *seq* is on
    and *hidden_rows* ([[t, hidden], ...]) says it is not hidden."""
    ev = sorted([(t, 0, on) for t, on in seq] +
                [(t, 1, h) for t, h in (hidden_rows or [])])
    on, hid, out, cur = False, False, [], None
    for t, kind, val in ev:
        if kind == 0:
            on = bool(val)
        else:
            hid = bool(val)
        v = on and not hid
        if v != cur:
            if out and abs(out[-1][0] - t) < 1e-9:
                out[-1] = (t, v)
            else:
                out.append((t, v))
            cur = v
    return out or [(0.0, False)]


def subtract_spans(seq, spans):
    """*seq* visibility with the (t0, t1) *spans* cut out."""
    rows = []
    for t0, t1 in spans:
        rows += [[t0, True], [t1, False]]
    rows.sort()
    return combine_vis(seq, rows)


# ── talking mouths ───────────────────────────────────────────────────────
#
# A character has no face unless PAM attached one, so with the speech
# bubbles left out (a film with a voice track) nothing on screen says who
# is speaking.  A small dark mouth on the lower half of the head opens
# and shuts while the character's bubble is showing.  The timing comes
# from the trace's bubble records; nothing is added to the Manim render.

MOUTH_HALF = 2 / 15        # seconds from shut to open: two frames of the
                           # trace's 15 fps clock, about 3.75 openings a second
MOUTH_OPEN = (1.0, 0.55, 0.85, 0.45, 0.7)   # how wide, cycling, so the
                                            # flapping is not mechanical
MOUTH_GAP = 0.2            # lines closer together than this run together
# size and place, as fractions of the head radius
MOUTH_W, MOUTH_H, MOUTH_D = 0.34, 0.24, 0.10
MOUTH_DROP = 0.45          # how far below the head's center
MOUTH_SHUT = 0.12          # height of the shut mouth, relative to open
MOUTH_COLOR = "#1a0d0a"


def speech_spans(T, name):
    """[(t0, t1), ...]: when *name*'s speech bubbles are showing, with
    lines that follow one another at once merged into one span."""
    spans = []
    for b in T.get("bubbles") or []:
        if b.get("owner") != name:
            continue
        t_on = None
        for row in b.get("visibility") or []:
            t, on = row[0], bool(row[1])
            if on and t_on is None:
                t_on = t
            elif not on and t_on is not None:
                if t > t_on:
                    spans.append((t_on, t))
                t_on = None
        if t_on is not None:
            spans.append((t_on, float(T.get("duration", t_on))))
    spans.sort()
    merged = []
    for t0, t1 in spans:
        if merged and t0 - merged[-1][1] < MOUTH_GAP:
            merged[-1] = (merged[-1][0], max(merged[-1][1], t1))
        else:
            merged.append((t0, t1))
    return merged


def mouth_keys(spans, half=MOUTH_HALF):
    """[(t, openness), ...] for a mouth that flaps through each span:
    shut (0) at the start and the end, opening to one of MOUTH_OPEN in
    between.  Times are increasing."""
    keys = []
    k = 0
    for t0, t1 in spans:
        keys.append((t0, 0.0))
        n = int((t1 - t0) / half + 1e-9)       # whole half-beats that fit
        if n < 2:
            # too short to open and shut on the beat: one quick opening
            keys.append(((t0 + t1) / 2, MOUTH_OPEN[k % len(MOUTH_OPEN)]))
            k += 1
        else:
            if n % 2:
                n -= 1                         # end on a shut beat
            for i in range(1, n):
                if i % 2:
                    keys.append((t0 + i * half,
                                 MOUTH_OPEN[k % len(MOUTH_OPEN)]))
                    k += 1
                else:
                    keys.append((t0 + i * half, 0.0))
        keys.append((t1, 0.0))
    return keys


def build_mouth(bpy, col, name, head_empty, head_r, ball_me, mat, T, fps,
                head_seq):
    """Add *name*'s talking mouth to its head.  Returns the object, or
    None when the character never speaks.  *head_seq* is the head's own
    visibility: the mouth is hidden whenever the head is (a 3D face
    replaces it, or the character is off stage)."""
    spans = speech_spans(T, name)
    if not spans:
        return None
    ob = bpy.data.objects.new(f"{name}.mouth", ball_me)
    col.objects.link(ob)
    ob.material_slots[0].link = "OBJECT"
    ob.material_slots[0].material = mat
    ob.parent = head_empty
    # on the front of the head (the camera looks along +Y), lower half
    front = math.sqrt(max(1.0 - MOUTH_DROP ** 2, 0.0))
    ob.location = (0.0, -head_r * front * 0.98, -head_r * MOUTH_DROP)
    w, h, d = head_r * MOUTH_W, head_r * MOUTH_H, head_r * MOUTH_D
    for t, opened in mouth_keys(spans):
        ob.scale = (w * (0.8 + 0.2 * opened), d,
                    h * (MOUTH_SHUT + (1.0 - MOUTH_SHUT) * opened))
        ob.keyframe_insert("scale", frame=frame_of(t, fps))
    if ob.animation_data and ob.animation_data.action:
        for fc in _id_fcurves(ob):
            if fc.data_path == "scale":
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
    seq = [(0.0, False)] if spans[0][0] > 0 else []
    for t0, t1 in spans:
        seq += [(t0, True), (t1, False)]
    hidden_rows = [[t, not v] for t, v in head_seq]    # no head, no mouth
    key_visibility([ob], combine_vis(seq, hidden_rows), fps)
    return ob


_CONES = {}


def unit_cone_mesh(bpy, ratio):
    """Like unit_bone_mesh, but its radius goes from 1 at y=0 to *ratio*
    at y=1 (a tapered sleeve or trouser leg)."""
    key = round(ratio, 2)
    if key in _CONES:
        return _CONES[key]
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=1.0,
                          radius2=max(key, 0.05), depth=1.0)
    for v in bm.verts:
        z = v.co.z + 0.5          # 0 at the base, 1 at the tip
        v.co.z = -v.co.y
        v.co.y = z
    me = bpy.data.meshes.new(f"cone.{key}")
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    me.materials.append(None)
    _CONES[key] = me
    return me


# ── animals (Phase C5a) ───────────────────────────────────────────────────
# A cat (CatGraph) or a quadruped build (QuadrupedGraph) is drawn in Manim
# with a body, a neck, a muzzle, ears, eyes, a mouth, a tail (and horns, a
# mane, hooves) worked out from its joints and its face on every frame by
# pam/animal_shapes.py.  The Blender build reads the same file (by its
# path: it imports nothing of pam), works the same points out from the
# replayed joints and the traced face ("faces") on every frame, keys an
# empty on each, and hangs rigid pieces on the empties as the rest of a
# figure is built: a capsule between two empties (body, neck, muzzle,
# tail, horns, mane), a cone for an ear, a ball for an eye, the nose, a
# hoof; the mouth is a dark ball scaled by mouth_open, so the muzzle
# talks as the trace says it did.  The empties are named
# "<name>.animal.<point>"; tests/blender_parity_probe.py reads them.

_ANIMAL_SHAPES = [None]


def animal_shapes():
    """pam/animal_shapes.py, loaded by its path (without pam/__init__,
    which needs Manim)."""
    if _ANIMAL_SHAPES[0] is None:
        import importlib.util
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "pam", "animal_shapes.py")
        spec = importlib.util.spec_from_file_location("pam_animal_shapes",
                                                      path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _ANIMAL_SHAPES[0] = mod
    return _ANIMAL_SHAPES[0]


# the dog skeleton's edges and joints that an animal's body hides (as
# pam/cat.py and pam/quadruped.py hide them in Manim)
ANIMAL_HIDDEN_EDGES = {
    ("head", "neck"), ("neck", "spine_front"), ("spine_front", "spine_mid"),
    ("spine_mid", "spine_rear"), ("spine_rear", "tail"),
    ("spine_mid", "fl_hip"), ("spine_mid", "rl_hip"),
    ("spine_front", "fl_hip"), ("spine_front", "fr_hip"),
    ("spine_rear", "rl_hip"), ("spine_rear", "rr_hip"),
}
ANIMAL_SHOWN_JOINTS = {"head", "fl_knee", "fl_paw", "fr_knee", "fr_paw",
                       "rl_knee", "rl_paw", "rr_knee", "rr_paw"}


def face_at(rows, f):
    """The traced face of frame *f* ("faces" rows: [[frame, face], ...])."""
    cur = None
    for fr, row in rows or ():
        if fr > f:
            break
        cur = row
    return cur or {}


def animal_points(T, name, replay=None):
    """``{frame: anchors}`` for animal *name* on every frame of the
    trace, worked out from the replayed joints and its face as Manim
    worked them out (trace_replay.Replay.animal_points)."""
    import trace_replay as tr
    r = replay or tr.Replay(T)
    n = int(math.floor(float(T["duration"]) * 15 + 0.5))
    out = {}
    for f in range(n + 1):
        try:
            A = r.animal_points(name, f)
        except KeyError:
            A = None
        if A:
            out[f] = A
    return out


def _key_locations(ob, rows, fps):
    """Key ob.location on Blender frame 1 + fps/15 f for every
    ``(f, (x, z))`` of *rows*, linearly between."""
    if not rows:
        return
    ob.location = (rows[0][1][0], 0.0, rows[0][1][1])
    ob.keyframe_insert("location", frame=1)
    for fc in _id_fcurves(ob):
        if fc.data_path != "location":
            continue
        i = fc.array_index
        if i == 1:
            continue
        kps = fc.keyframe_points
        kps.clear()
        kps.add(len(rows))
        co = []
        for f, xy in rows:
            co += [1.0 + f * fps / 15.0, float(xy[0] if i == 0 else xy[1])]
        kps.foreach_set("co", co)
        for kp in kps:
            kp.interpolation = "LINEAR"
        fc.update()


def _key_scale(ob, rows, fps):
    """Key ob.scale (x, y, z) on the frames of *rows* (only where it
    changes), constant in between... linear, as the face moves."""
    last = None
    for f, sc_ in rows:
        if last is not None and all(abs(a - b) < 1e-5
                                    for a, b in zip(last, sc_)):
            continue
        ob.scale = sc_
        ob.keyframe_insert("scale", frame=1.0 + f * fps / 15.0)
        last = sc_
    if ob.animation_data and ob.animation_data.action:
        for fc in _id_fcurves(ob):
            if fc.data_path == "scale":
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"


def build_animal(bpy, col, name, T, opt, root, ball_me, bone_me, meshes,
                 replay=None):
    """The parts of animal *name* (a cat or a quadruped build); see the
    comment above.  Adds every mesh to *meshes* and returns a summary."""
    sh = animal_shapes()
    info = T["cast"][name]
    A = info["animal"]
    pts = animal_points(T, name, replay)
    if not pts:
        return {}
    if A["family"] in SEA_FAMILIES:
        return build_sea(bpy, col, name, T, opt, root, ball_me, bone_me,
                         meshes, pts)
    frames = sorted(pts)
    names = [a for a in pts[frames[0]] if not a.startswith("_")]
    empties = {}
    for a in names:
        e = bpy.data.objects.new(f"{name}.animal.{a}", None)
        e.empty_display_size = 0.03
        e.parent = root
        col.objects.link(e)
        _key_locations(e, [(f, pts[f][a]) for f in frames if a in pts[f]],
                       opt.fps)
        empties[a] = e
    S = pts[frames[0]]["_sizes"]
    if A["family"] in ("quadruped", "upright"):
        spec = A["spec"]
        colors = spec.get("colors") or {}
        coat = colors.get("coat", "#8a8f98")
    else:
        spec = {}
        colors = {}
        cs = A.get("style") or {}
        coat = cs.get("coat") or "#e8873a"
        colors = {"coat": coat,
                  "muzzle": cs.get("marking_color") if cs.get("markings")
                  in ("tuxedo", "points") else coat,
                  "nose": cs.get("nose_color") or "#F2A0B6",
                  "eye": cs.get("eye_color") or "#1B2230",
                  "ear": cs.get("marking_color") if cs.get("markings")
                  == "points" else coat,
                  "tail": cs.get("marking_color") if cs.get("markings")
                  == "points" else coat}
    mats = {}

    def mat(hx):
        hx = hx or coat
        if hx not in mats:
            mats[hx] = material(bpy, f"{name} animal {hx}", hex_rgba(hx))
        return mats[hx]

    built = []

    def capsule(tag, a, b, r, color, ratio=1.0):
        if a not in empties or b not in empties or r <= 0:
            return None
        me = unit_cone_mesh(bpy, ratio) if abs(ratio - 1.0) > 1e-3 \
            else bone_me
        ob = bpy.data.objects.new(f"{name}.animal_part.{tag}", me)
        col.objects.link(ob)
        ob.material_slots[0].link = "OBJECT"
        ob.material_slots[0].material = mat(color)
        ob.scale = (r, 1.0, r)
        c1 = ob.constraints.new("COPY_LOCATION")
        c1.target = empties[a]
        c2 = ob.constraints.new("STRETCH_TO")
        c2.target = empties[b]
        c2.rest_length = 1.0
        c2.volume = "NO_VOLUME"
        built.append(ob)
        # round ends
        for end in (a, b):
            if ratio != 1.0 and end == b:
                continue
            ball(f"{tag}.{end}", end, r, color)
        return ob

    def ball(tag, a, r, color, flat=(1.0, 1.0, 1.0)):
        if a not in empties:
            return None
        ob = bpy.data.objects.new(f"{name}.animal_part.{tag}", ball_me)
        col.objects.link(ob)
        ob.material_slots[0].link = "OBJECT"
        ob.material_slots[0].material = mat(color)
        ob.parent = empties[a]
        ob.location = (0, 0, 0)
        ob.scale = (r * flat[0], r * flat[1], r * flat[2])
        built.append(ob)
        return ob

    # body (and a cat's haunch), neck, muzzle (an upright animal has the
    # person's body)
    capsule("body", "body_rear", "body_front", S.get("body", 0.1),
            coat)
    if "haunch" in empties:
        ball("haunch", "haunch", S.get("body", 0.1) * 1.05, coat)
    if "neck_base" in empties:
        capsule("neck", "neck_base", "neck_top", S.get("neck", 0.08) * 0.9,
                coat, 0.7)
    if "muzzle_back" in empties:
        capsule("muzzle", "muzzle_back", "muzzle_tip",
                S.get("muzzle", 0.05), colors.get("muzzle", coat), 0.85)
    else:
        ball("muzzle", "muzzle_tip", S.get("muzzle", 0.05),
             colors.get("muzzle", coat), (1.0, 0.8, 0.7))
    # ears
    ear_col = colors.get("ear", coat)
    for side in ("near", "far"):
        capsule(f"ear_{side}", f"ear_{side}_base", f"ear_{side}_tip",
                S.get("ear", 0.04), ear_col, 0.25)
    # tail
    tw = S.get("tail") or 0.0
    if not tw:
        lw = float(((A.get("style") or {}).get("leg_width")) or 7.0)
        tw = lw * float(A.get("size", 1.0)) * 1.1 / 100.0 / 2.0
    for i in range(3):
        capsule(f"tail_{i}", f"tail_{i}", f"tail_{i + 1}", tw,
                colors.get("tail", coat))
    for extra in ("tuft", "tail_pompom", "topknot"):
        if extra in empties:
            ball(extra, extra, S.get(extra, 0.05),
                 colors.get("mane", "#3a3a3a") if extra == "tuft" else coat)
    for leg in ("fl", "fr", "rl", "rr"):
        if f"hoof_{leg}" in empties:
            ball(f"hoof_{leg}", f"hoof_{leg}", S.get("hoof", 0.04),
                 colors.get("hoof", "#2a2a2a"), (1.2, 1.0, 0.8))
        if f"pompom_{leg}" in empties:
            ball(f"pompom_{leg}", f"pompom_{leg}", S.get("pompom", 0.05),
                 coat)
    if "mane_0" in empties:
        capsule("mane_0", "mane_0", "mane_1", S.get("mane", 0.03),
                colors.get("mane", "#444444"))
        capsule("mane_1", "mane_1", "mane_2", S.get("mane", 0.03),
                colors.get("mane", "#444444"))
    for side in ("near", "far"):
        hs = [f"horn_{side}_{i}" for i in range(4) if f"horn_{side}_{i}"
              in empties]
        for i in range(len(hs) - 1):
            capsule(f"horn_{side}_{i}", hs[i], hs[i + 1], S.get("horn", 0.03),
                    colors.get("horn", "#efe6d0"),
                    0.6 if i == len(hs) - 2 else 1.0)
    # the face: eyes, nose, mouth (keyed by the traced face)
    rows = (T.get("faces") or {}).get(name) or []
    eye_col = colors.get("eye", "#1B2230")
    for side in ("near", "far"):
        ob = ball(f"eye_{side}", f"eye_{side}", 1.0, eye_col)
        if ob is not None:
            _key_scale(ob, [(f, (pts[f]["_sizes"]["eye_w"], 0.02,
                                 pts[f]["_sizes"]["eye_h"]))
                            for f in frames], opt.fps)
            ob.location = (0, -0.05, 0)
    ball("nose", "nose", S.get("nose", 0.03), colors.get("nose", "#2a1f1f"))
    mouth = ball("mouth", "mouth", 1.0, MOUTH_COLOR)
    if mouth is not None:
        mouth.location = (0, -0.04, 0)
        _key_scale(mouth, [(f, (pts[f]["_sizes"]["mouth_w"], 0.02,
                                pts[f]["_sizes"]["mouth_h"]))
                           for f in frames], opt.fps)
    meshes.extend(built)
    _ = sh
    return {"anchors": len(empties), "parts": len(built),
            "talking_frames": sum(1 for f in frames
                                  if face_at(rows, f).get("mouth_open", 0)
                                  > 0.05)}


# ── sea creatures (Phase C5b) ─────────────────────────────────────────────
# A swimmer, a clam or an octopus (pam/sea.py) is drawn in Manim from its
# joints, its face and its body state by pam/sea_shapes.py, which
# trace_replay.py reads too: animal_points() above gives the same points
# on every frame (the drawn spine with its swim wave, the fins, the
# shells on their hinge, every joint of every arm), an empty is keyed on
# each ("<name>.animal.<point>"), and the pieces hang on the empties as a
# land animal's do.  A swimmer's body is a tube swept along its drawn
# spine: a tapered segment between each pair of spine points, of the
# build's own width there, so the swim wave runs down it; its fins and
# its tail are tapered segments too.  A clam is two shells that turn on
# its hinge (the upper one stretched to the drawn upper lip, which
# mouth_open lifts), with its eyes between them.  An octopus is a mantle
# and eight arms of five tapered segments each, which follow the traced
# joints (FABRIK's included).  Nothing of its skeleton is built.

SEA_FAMILIES = ("swimmer", "clam", "octopus")
SEA_CLASSES = ("SwimmerGraph", "ClamGraph", "OctopusGraph")


def build_sea(bpy, col, name, T, opt, root, ball_me, bone_me, meshes, pts):
    """The parts of sea creature *name*; see the comment above."""
    A = T["cast"][name]["animal"]
    fam = A["family"]
    spec = A["spec"]
    colors = spec.get("colors") or {}
    coat = colors.get("coat", "#8090a0")
    frames = sorted(pts)
    names = [a for a in pts[frames[0]] if not a.startswith("_")]
    empties = {}
    for a in names:
        e = bpy.data.objects.new(f"{name}.animal.{a}", None)
        e.empty_display_size = 0.03
        e.parent = root
        col.objects.link(e)
        _key_locations(e, [(f, pts[f][a]) for f in frames if a in pts[f]],
                       opt.fps)
        empties[a] = e
    S = pts[frames[0]]["_sizes"]
    mats = {}
    built = []

    def mat(hx):
        hx = hx or coat
        if hx not in mats:
            mats[hx] = material(bpy, f"{name} sea {hx}", hex_rgba(hx))
        return mats[hx]

    def seg(tag, a, b, r, color, ratio=1.0, caps=True):
        if a not in empties or b not in empties or r <= 0:
            return None
        ratio = max(0.05, min(float(ratio), 20.0))
        me = unit_cone_mesh(bpy, ratio) if abs(ratio - 1.0) > 1e-3 \
            else bone_me
        ob = bpy.data.objects.new(f"{name}.animal_part.{tag}", me)
        col.objects.link(ob)
        ob.material_slots[0].link = "OBJECT"
        ob.material_slots[0].material = mat(color)
        ob.scale = (r, 1.0, r)
        c1 = ob.constraints.new("COPY_LOCATION")
        c1.target = empties[a]
        c2 = ob.constraints.new("STRETCH_TO")
        c2.target = empties[b]
        c2.rest_length = 1.0
        c2.volume = "NO_VOLUME"
        built.append(ob)
        if caps:
            ball(f"{tag}.a", a, r, color)
        return ob

    def ball(tag, a, r, color, flat=(1.0, 1.0, 1.0), front=0.0):
        if a not in empties:
            return None
        ob = bpy.data.objects.new(f"{name}.animal_part.{tag}", ball_me)
        col.objects.link(ob)
        ob.material_slots[0].link = "OBJECT"
        ob.material_slots[0].material = mat(color)
        ob.parent = empties[a]
        ob.location = (0, -front, 0)
        ob.scale = (r * flat[0], r * flat[1], r * flat[2])
        built.append(ob)
        return ob

    def eye(side, front):
        ob = ball(f"eye_{side}", f"eye_{side}", 1.0,
                  colors.get("eye", "#1B2230"), front=front + 0.012)
        if ob is not None:
            _key_scale(ob, [(f, (pts[f]["_sizes"]["eye_w"], 0.02,
                                 pts[f]["_sizes"]["eye_h"]))
                            for f in frames], opt.fps)
        w = ball(f"eye_{side}_white", f"eye_{side}_white", 1.0,
                 colors.get("white", "#ffffff"), front=front)
        if w is not None:
            _key_scale(w, [(f, (pts[f]["_sizes"]["eye_white"], 0.02,
                                pts[f]["_sizes"]["eye_white"]))
                           for f in frames], opt.fps)

    def mouth(front):
        ob = ball("mouth", "mouth", 1.0, MOUTH_COLOR, front=front)
        if ob is not None:
            _key_scale(ob, [(f, (max(pts[f]["_sizes"]["mouth_w"], 1e-4),
                                 0.02,
                                 max(pts[f]["_sizes"]["mouth_h"], 1e-4)))
                            for f in frames], opt.fps)

    if fam == "swimmer":
        n = sum(1 for a in names if a.startswith("spine_"))
        w = [float(S[f"w_{i}"]) for i in range(n)]
        fin = colors.get("fin", coat)
        seg("snout", "spine_0", "snout_tip", w[0], coat, 0.35)
        for i in range(n - 1):
            seg(f"body_{i}", f"spine_{i}", f"spine_{i + 1}", w[i], coat,
                w[i + 1] / max(w[i], 1e-5))
        ball("body_end", f"spine_{n - 1}", w[-1], coat)
        seg("tail_up", "tail_base", "tail_up", w[-1] * 1.3, fin, 0.2)
        seg("tail_low", "tail_base", "tail_low", w[-1] * 1.3, fin, 0.2)
        seg("dorsal", "dorsal_base", "dorsal_tip", S["fin"] * 2.2, fin,
            0.15)
        seg("fin_near", "fin_near_root", "fin_near_tip", S["fin"] * 1.6,
            fin, 0.3)
        seg("fin_far", "fin_far_root", "fin_far_tip", S["fin"] * 1.6, fin,
            0.3)
        eye("near", w[1] * 0.9)
        mouth(w[0] * 0.5)
    elif fam == "clam":
        W = float(S["width"])
        seg("shell_lower", "hinge", "lip_lower", S["depth"] * 0.62, coat)
        ball("shell_lower.b", "lip_lower", S["depth"] * 0.62, coat)
        seg("shell_upper", "hinge", "lip_upper", S["height"] * 0.62, coat)
        ball("shell_upper.b", "lip_upper", S["height"] * 0.62, coat)
        ob = ball("inside", "inside", 1.0, colors.get("inside", "#3A1A22"))
        if ob is not None:
            _key_scale(ob, [(f, (W * 0.3, W * 0.2,
                                 max(pts[f]["_sizes"]["gap"] * 0.4, 1e-4)))
                            for f in frames], opt.fps)
        for side in ("near", "far"):
            eye(side, W * 0.22)
    else:
        far = colors.get("far", coat)
        R = float(S["head"])
        ball("head", "head", R, coat)
        m = seg("mantle", "head", "mantle_top", 1.0, coat, caps=False)
        if m is not None:
            _key_scale(m, [(f, (pts[f]["_sizes"]["mantle"], 1.0,
                                pts[f]["_sizes"]["mantle"]))
                           for f in frames], opt.fps)
        mb = ball("mantle_end", "mantle", 1.0, coat)
        if mb is not None:
            _key_scale(mb, [(f, (pts[f]["_sizes"]["mantle"],) * 3)
                            for f in frames], opt.fps)
        w0, w1 = float(S["arm"]), float(S["arm_tip"])
        nj = 6
        for i in range(1, 9):
            for j in range(nj - 1):
                ra = w0 + (w1 - w0) * j / (nj - 1)
                rb = w0 + (w1 - w0) * (j + 1) / (nj - 1)
                seg(f"arm_{i}_{j}", f"a{i}_{j}", f"a{i}_{j + 1}", ra,
                    coat if i <= 4 else far, rb / ra)
        for side in ("near", "far"):
            eye(side, R * 0.9)
        mouth(R * 0.92)
    meshes.extend(built)
    rows = (T.get("faces") or {}).get(name) or []
    return {"anchors": len(empties), "parts": len(built), "family": fam,
            "talking_frames": sum(1 for f in frames
                                  if face_at(rows, f).get("mouth_open", 0)
                                  > 0.05)}


def narrow_hips(keys, joints, f):
    """Pull the two hip joints toward their midpoint by factor *f* in
    every key (male figures: narrower hips under wide shoulders).  The
    chest's bottom corners follow; knees and feet are not moved."""
    if "lhip" not in joints or "rhip" not in joints or not keys.v:
        return
    li, ri = joints.index("lhip"), joints.index("rhip")
    keys.v = [np.array(v, float) for v in keys.v]    # rows may share memory
    for v in keys.v:
        L = v[2 * li:2 * li + 2].copy()
        R = v[2 * ri:2 * ri + 2].copy()
        mid = (L + R) / 2
        v[2 * li:2 * li + 2] = mid + (L - mid) * f
        v[2 * ri:2 * ri + 2] = mid + (R - mid) * f


def _toe_angle(piece, prev):
    """Shoe heading (rotation about z) for a motion piece: 0 points the
    toes at the camera (front view); side views point them the way the
    figure is moving, or else keep the last heading (PAM's carry does
    not update the figure's "facing", so a leftward carry still reports
    "right"), or else follow "facing"."""
    view = piece.get("view")
    if view == "front":
        return 0.0
    if view == "side":
        o0, o1 = piece.get("offset0"), piece.get("offset")
        if o0 and o1 and abs(o1[0] - o0[0]) > 1e-3:
            return math.pi / 2 if o1[0] > o0[0] else -math.pi / 2
        if prev is not None and abs(prev) > 1e-6:
            return prev
        f = (piece.get("facing") or "right").lower()
        return -math.pi / 2 if f in ("left", "lside") else math.pi / 2
    return prev


def shoe_keys(T, name, fps):
    """Shoe heading keys: held between moves, turning during each move
    that changes the view (a turn)."""
    keys = KeyList(fps)
    tr = sorted(T["tracks"].get(name, []), key=lambda p: (p["t0"], p["t1"]))
    ang = None
    for p in tr:
        a = _toe_angle(p, ang)
        if a is None:
            continue
        if ang is None:
            keys.add(0.0, [a])
        elif abs(a - ang) > 1e-6:
            keys.add(p["t0"], [ang])
            keys.add(p["t1"], [a])
        ang = a
    if not keys.f:
        keys.add(0.0, [0.0])
    return keys


def build_shoes(bpy, col, name, empties, sf, shoe_mat, ball_me, T, fps,
                pam_shoes=()):
    """An ellipsoid shoe under each ankle, its bottom on the floor when
    the foot is planted, turned to match the figure's view.  Returns
    (default shoes by side, [(shoe, visibility rows)] for the shoes PAM
    attached with attach_shoes, in their own color and length)."""
    default, extra = {}, []
    keys = shoe_keys(T, name, fps)
    L, W, H = SHOE_L * sf, SHOE_W * sf, SHOE_H * sf

    def shoe_obj(piv, nm, m, l, w, h):
        shoe = bpy.data.objects.new(nm, ball_me)
        col.objects.link(shoe)
        shoe.material_slots[0].link = "OBJECT"
        shoe.material_slots[0].material = m
        shoe.parent = piv
        # the floor sits LIMB_R * 0.6 below a planted ankle (setup_look)
        shoe.location = (0.0, -SHOE_FWD * sf, -LIMB_R * 0.6 + h / 2)
        shoe.scale = (w / 2, l / 2, h / 2)
        return shoe
    for side in ("l", "r"):
        ank = empties.get(f"{side}ankle")
        if ank is None:
            continue
        piv = bpy.data.objects.new(f"{name}.{side}shoe.pivot", None)
        piv.empty_display_size = 0.05
        col.objects.link(piv)
        piv.parent = ank
        apply_keys(bpy, piv, "rotation_euler", [(2, 0, lambda v: v)], keys)
        if shoe_mat is not None:
            default[side] = shoe_obj(piv, f"{name}.{side}shoe", shoe_mat,
                                     L, W, H)
        for o in pam_shoes:
            if o.get("slot") != f"shoe_{side}":
                continue
            ln = max(float(o["size"][0]), 0.2 * sf)
            m = material(bpy, f"{name} shoe {o['colors'].get('fill')}",
                         hex_rgba(o["colors"].get("fill") or "#4a3020"),
                         roughness=0.3)
            extra.append((shoe_obj(piv, f"{name}.{side}shoe.{o['id']}", m,
                                   ln * 1.05, ln * 0.55, max(H, ln * 0.4)),
                          o.get("visibility") or []))
    return default, extra


BUBBLE_Y = -1.5            # bubble panels' depth (in front of the cast)
BUBBLE_MARGIN = 0.12       # keep bubbles this far inside the camera frame
BUBBLE_MIN_SCALE = 0.5     # close-up bubbles shrink to at most this much
BUBBLE_LIFT = 0.50         # very dark bubble fills are lifted to this HSV
                           # value (same hue), to stand out on the stage


def lift_dark(hx, v_min):
    """A very dark color raised to brightness *v_min* (HSV value) with its
    hue and saturation kept; other colors unchanged."""
    import colorsys
    h = hx.lstrip("#")[:6]
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hh, ss, vv = colorsys.rgb_to_hsv(r, g, b)
    if v_min <= 0 or vv >= v_min:
        return hx
    r, g, b = colorsys.hsv_to_rgb(hh, min(ss, 0.85), v_min)
    return "#%02x%02x%02x" % tuple(int(round(c * 255)) for c in (r, g, b))


def _move_eval(c0, moves, rates, t, key=None):
    """Value at time t of something that starts at c0 and changes by
    camera-style moves ({"t0", "t1", "rate", "from", "to"})."""
    get = key or (lambda v: np.asarray(v, float))
    cur = get(c0)
    for m in moves:
        if m["t0"] > t + 1e-9:
            break
        a0, a1 = get(m["from"]), get(m["to"])
        if m["t1"] <= t or m["t1"] <= m["t0"]:
            cur = a1
            continue
        r = rates.get(m["rate"]) or rates["linear"]
        x = float(r(np.array([(t - m["t0"]) / (m["t1"] - m["t0"])]))[0])
        if abs(r.end - 1) > 1e-6 and abs(r.end) > 1e-6:
            x /= r.end
        cur = a0 + x * (a1 - a0)
    return cur


def camera_at(T, rates, t):
    """(center x, center y, width) of the Manim camera frame at time t."""
    c0 = T.get("camera_initial") or {"center": [0, 0],
                                     "width": T["frame"]["width"]}
    return _move_eval(c0, T.get("camera", []), rates, t,
                      key=lambda c: np.array([c["center"][0], c["center"][1],
                                              c["width"]], float))


def bubble_track(b, T, rates, opt):
    """Keys (t, [x, z, scale, rotation about x]) for a bubble while it is
    shown, whether they differ from the plain Manim placement, and
    whether the bubble was resized or moved to stay inside the frame.

    A bubble panel stands in front of the cast (BUBBLE_Y) and faces the
    camera.  Where the camera is tilted (tilt_for_width) its height is
    corrected so that it shows on the screen where Manim draws it
    (otherwise it would show depth * sin(tilt) too low).

    PAM sizes and places bubbles in world space by the speaker, so in a
    close-up a bubble grows on screen and part of it can fall outside the
    frame (in the Manim video too).  Here, unless --bubbles-world is
    given, a bubble keeps the screen size it would have in the opening
    wide shot (scaling toward its tail tip, so the tail still points at
    the speaker), and unless --parity is given it is then nudged to stay
    inside the frame, BUBBLE_MARGIN from its edges."""
    rows = b.get("visibility") or []
    spans = []
    for k, (t, on) in enumerate(rows):
        if on:
            spans.append((t, rows[k + 1][0] if k + 1 < len(rows) else T["duration"]))
    aspect = opt.res[1] / opt.res[0]
    w_ref = float((T.get("camera_initial") or {}).get("width")
                  or T["frame"]["width"])
    border = 0.035
    tail = b.get("tail") or []
    tip = min(tail, key=lambda p: p[1]) if tail else [0.0, -b["h"] / 2]
    out, changed, nudged = [], False, False
    # (Phase C6a) a bubble in a window of a meeting grid is seen by the
    # window's own level camera, where PAM has already sized it for the
    # screen and kept it inside the window: it stays where PAM put it
    G = T.get("grid") if opt.grid else None
    in_window = G is not None and any(
        b["id"] in (w.get("members") or {}).get("bubbles", ())
        for w in G["windows"].values())
    fps_t = int(T.get("fps", 15))
    for ta, tb in spans:
        ts = np.concatenate([[ta], _inner_times(ta, tb, opt.fps), [tb]])
        for t in ts:
            x, z = _move_eval(b["initial"], b.get("moves", []), rates, t)
            if in_window and panels().is_open(G, t * fps_t + 1e-3):
                out.append((float(t), [x, z, 1.0, 0.0]))
                continue
            # a cut that coincides with the bubble's entrance has already
            # happened on the entrance frame
            cx, cy, W = camera_at(T, rates, t + 1e-4)
            tl = tilt_for_width(W, opt)
            ct, st = math.cos(tl), math.sin(tl)
            sc_ = 1.0 if opt.bubble_size == "world" else \
                float(np.clip(W / w_ref, BUBBLE_MIN_SCALE, 1.0))
            # scale about the tail tip: the tail keeps pointing at the
            # speaker
            x0, z0 = x, z
            x += (1 - sc_) * tip[0]
            z += (1 - sc_) * tip[1]
            # the screen height of a point at depth y is
            # y*sin(tilt) + (z - cy)*cos(tilt); put the panel's center
            # at Manim's screen height
            z = cy + (z - cy - BUBBLE_Y * st) / ct
            zc = z
            if opt.bubble_nudge:
                hw = (b["w"] / 2 + border) * sc_
                top = (b["h"] / 2 + border) * sc_
                bot = max(b["h"] / 2 + border, -tip[1]) * sc_
                H = W * aspect
                m = BUBBLE_MARGIN * W / w_ref
                lo, hi = cx - W / 2 + m + hw, cx + W / 2 - m - hw
                nx = cx if lo > hi else min(max(x, lo), hi)
                # the panel faces the camera: its top and bottom are
                # top and bot above and below its center on the screen
                zhi = cy + (H / 2 - m - top - BUBBLE_Y * st) / ct
                zlo = cy + (-H / 2 + m + bot - BUBBLE_Y * st) / ct
                nz = min(max(z, zlo), zhi) if zlo <= zhi else zhi
                nudged |= abs(nx - x) > 1e-4 or abs(nz - z) > 1e-4
                x, z = nx, nz
            nudged |= abs(sc_ - 1) > 1e-4
            changed |= abs(sc_ - 1) > 1e-4 or abs(x - x0) > 1e-4 \
                or abs(z - z0) > 1e-4 or abs(zc - z0) > 1e-4
            out.append((float(t), [x, z, sc_, -tl]))
    return out, changed, nudged


def build_bubbles(bpy, sc, T, rates, opt, native, tilt):
    """Speech bubbles as camera-facing panels: rounded box with a border,
    tail, and real text, shown and moved exactly as in the trace."""
    bubbles = T.get("bubbles") or []
    if not bubbles:
        return 0
    col = bpy.data.collections.new("bubbles")
    sc.collection.children.link(col)
    font = _font(bpy)
    mats = {}
    adv, line_h = _font_metrics(bpy, font)
    nbubble_nudged = [0]
    nbubble_placed = [0]
    nbubble_faded = [0]

    def mat(hx):
        if hx not in mats:
            mats[hx] = material(bpy, "bubble " + hx, hex_rgba(hx), emission=True)
        return mats[hx]

    for b in bubbles:
        if not b.get("visibility"):
            continue
        root = bpy.data.objects.new(f"bubble.{b['id']}", None)
        root.empty_display_size = 0.2
        col.objects.link(root)
        root.rotation_euler = (-tilt, 0, 0)       # face the camera (keyed
                                                  # below with its tilt)
        parts = []
        w, h = b["w"], b["h"]
        os_style = b.get("style") in ("os", "phone", "aside")
        border = 0.035
        # border (stroke color) behind, fill in front
        me = _flat_mesh(bpy, "bubble border", _rounded_rect(w + 2 * border,
                        h + 2 * border, 0.15 + border), 0.012)
        ob = bpy.data.objects.new(f"bubble.{b['id']}.border", me)
        ob.data.materials.append(mat(b["stroke"]))
        parts.append(ob)
        if not (os_style and b.get("fill_opacity", 1) < 0.05):
            me = _flat_mesh(bpy, "bubble box", _rounded_rect(w, h, 0.15), 0.0)
            ob = bpy.data.objects.new(f"bubble.{b['id']}.box", me)
            ob.data.materials.append(mat(lift_dark(b["fill"], opt.bubble_lift)))
            parts.append(ob)
        if len(b.get("tail") or []) == 3:
            tail = [(x, z) for x, z in b["tail"]]
            me = _flat_mesh(bpy, "bubble tail", tail, 0.0)
            ob = bpy.data.objects.new(f"bubble.{b['id']}.tail", me)
            ob.data.materials.append(mat(lift_dark(b["fill"], opt.bubble_lift)
                                         if not os_style else b["stroke"]))
            parts.append(ob)
        # text
        cu = bpy.data.curves.new(f"bubble.{b['id']}.text", "FONT")
        cu.body = b["text"]
        if font is not None:
            cu.font = font
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.size = 1.0
        tx = bpy.data.objects.new(f"bubble.{b['id']}.text", cu)
        tx.rotation_euler = (math.pi / 2, 0, 0)
        tx.location = (0, -0.01, 0)
        cu.materials.append(mat(b["text_color"]))
        parts.append(tx)
        for ob in parts:
            col.objects.link(ob)
            ob.parent = root
            if hasattr(ob, "visible_shadow"):
                ob.visible_shadow = False
        # scale the text to Manim's measured text size (monospace font:
        # width = longest line x advance, height = lines x line height)
        lines = b["text"].split("\n") or [""]
        dw = max(len(ln) for ln in lines) * adv
        dh = len(lines) * line_h
        if dw > 1e-6 and dh > 1e-6:
            # match Manim's text width, but keep the lines inside the box
            cu.size = min(b["text_w"] / dw, 0.9 * b["h"] / dh)
        # position (front of the characters) and moves
        keys = KeyList(opt.fps)
        track, changed, nudged = bubble_track(b, T, rates, opt)
        if track:
            root.rotation_euler = (track[0][1][3], 0, 0)
        if changed:
            sk = KeyList(opt.fps)
            rk = KeyList(opt.fps)
            # placed for the camera: baked over its time on screen
            for t, v in track:
                keys.add(t, v[:2])
                sk.add(t, v[2:3])
                rk.add(t, v[3:4])
            for kl, first in ((keys, track[0][1][:2]), (sk, track[0][1][2:3]),
                              (rk, track[0][1][3:4])):
                if track and track[0][0] > 0:
                    kl.f.insert(0, 1.0)
                    kl.v.insert(0, np.asarray(first, float))
                    kl.spec.insert(0, ("CONSTANT", "AUTO"))
            if any(abs(v[0] - 1) > 1e-4 for v in sk.v):
                apply_keys(bpy, root, "scale",
                           [(i, 0, lambda v: v) for i in range(3)], sk)
            if len({round(float(v[0]), 9) for v in rk.v}) > 1:
                apply_keys(bpy, root, "rotation_euler",
                           [(0, 0, lambda v: v)], rk)
            nbubble_placed[0] += 1
            nbubble_nudged[0] += bool(nudged)
        else:
            keys.add(0.0, b["initial"])
            for mv in b.get("moves", []):
                if mv["t1"] <= mv["t0"]:
                    keys.add(mv["t0"], mv["from"]); keys.add(mv["t0"], mv["to"])
                    continue
                nat = native.get(mv["rate"])
                keys.add(mv["t0"], mv["from"],
                         (nat[0], nat[1]) if nat else ("LINEAR", "AUTO"))
                keys.add(mv["t1"], mv["to"])
        root.location = (b["initial"][0], BUBBLE_Y, b["initial"][1])
        if len(keys.f) > 1:
            apply_keys(bpy, root, "location",
                       [(0, 0, lambda v: v), (2, 1, lambda v: v)], keys)
        # visibility, keyed only at changes
        seq = [(0.0, False)] + [(t, bool(on)) for t, on in b["visibility"]]
        key_visibility(parts, seq, opt.fps)
        # a bubble that fades in or out (its "opacity", trace version 5:
        # a line's frames_in and frames_out)
        if b.get("opacity"):
            fade_objects(bpy, parts, b["opacity"], opt.fps,
                         f"bubble.{b['id']}", rates)
            nbubble_faded[0] += 1
    print(f"bubbles placed for the tilted camera: {nbubble_placed[0]}, "
          f"resized or kept inside the camera frame: "
          f"{nbubble_nudged[0]}, fading: {nbubble_faded[0]}, "
          f"of {len(bubbles)}")
    return len(bubbles)


# ═════════════════════════════════════════════════════════════════════════
#  Props and scene objects (trace version 3)
# ═════════════════════════════════════════════════════════════════════════
#
# Each prop gets a root empty whose keyed location follows the prop's free
# path (Manim x -> Blender x, Manim y -> Blender z, plus a depth y chosen
# by prop kind).  While a figure holds the prop, Copy Location constraints
# (with "offset", Y left alone) add the holding joint(s) to the root's own
# location, which is then keyed to the small hold offset; their influence
# switches on at the attach and ramps off during the release move (the
# place_on slide), so the prop travels from the Blender hand to its rest.

WALL_Y = 4.0                 # back wall plane (see setup_look)
FURN_Y, FURN_D = 0.75, 0.90  # desks / tables: center depth and depth size
CHAIR_Y, CHAIR_D = 0.35, 0.50
LOOSE_Y = 0.30               # free-standing small props, just behind the cast
HOLD_Y = -0.20               # held props, just in front of the hands
GOV_Y = 0.50
REST_TILT = math.radians(25)  # a phone left on a table leans back this far
                              # from flat, so the camera still sees its face
SPIN_DEFAULT = 0.35          # rad/s, GovernorGraph's spin rate
AMBER_SPIN = 0.3             # low-power spin, as a fraction of normal
RELEASE_WINDOW = (-0.05, 0.35)   # a move starting this soon after a
                                 # release is the release's own motion

DESK_TYPES = {"desk", "table", "console", "computer", "workstation",
              "terminal"}
FLOOR_TYPES = DESK_TYPES | {"chair", "door", "pocket_door", "elevator",
                            "avatar_pod", "pod", "potted_plant", "plant",
                            "building"}
BACK_TYPES = {"door": WALL_Y - 0.06, "pocket_door": WALL_Y - 0.06,
              "elevator": WALL_Y - 0.10, "backdrop": WALL_Y - 0.10,
              "tv_monitor": WALL_Y - 0.10, "monitor": WALL_Y - 0.10,
              "building": WALL_Y - 0.60, "sun": WALL_Y - 0.15,
              "moon": WALL_Y - 0.15,
              # Phase C5b (pam/props_sea.py): the water behind an
              # underwater set, its sand floor and its seaweed
              "water": WALL_Y - 0.10, "seabed": WALL_Y - 0.14,
              "seaweed": WALL_Y - 0.18}


# Parts of stateful props that have a 3D model (the trace says which
# in a prop object's "model").
MODEL_KINDS = ("knife_handle", "knife_blade", "scroll", "rope_piece",
               "garment", "garment_band", "garment_hull",
               # Phase C4a (pam/props_household.py)
               "cup", "jug", "box", "book",
               # Phase C4b (pam/props_layers.py): drawn in layers that
               # the display shows or hides
               "layers")
# Garments (Phase C2, pam/wardrobe.py) built as solids; the others
# (crown, glasses, collar, bow tie, name tag) are their Manim outlines
# extruded, as any cutout.
GARMENT_SOLIDS = ("hat", "cap", "shoe", "sandal", "glove")


def garment_model(rec):
    """What to build for a garment's prop object: its registry model
    (hat, cap, shoe, ...) and its size [w, h], or (None, None)."""
    m = rec.get("model") or {}
    if m.get("kind") != "garment":
        return None, None
    g = m.get("garment")
    if g == "garment_piece":
        g = {"shoes": "shoe", "sandals": "sandal",
             "gloves": "glove"}.get(m.get("of"), m.get("of"))
    else:
        try:
            from pam import wardrobe as _w
            g = (_w.spec_of(g) or {}).get("model", g)
        except Exception:
            pass
    return g, m.get("size")


def mirror_at(rec, t):
    """+1 or -1: whether a prop object is drawn mirrored at time t (its
    "mirrors" rows; Phase C2)."""
    v = 1
    for tm, sgn in rec.get("mirrors") or ():
        if tm <= t + 1e-6:
            v = int(sgn)
        else:
            break
    return v
ATTACH_FRONT = 0.05          # a prop on another sits this far in front
BLADE_THICK, HANDLE_THICK = 0.012, 0.035
ROPE_Y = -0.15               # a rope sits just in front of the figures
BAND_OVER_LIMB = 1.15        # a sleeve is this much thicker than the limb
# A region hull (Phase C3a: a shirt, a robe) is its traced outline given
# a little thickness: a slab round the chest, this much deeper than the
# chest (times the wearer's figure scale), each layer over the one
# under it (a jacket over a shirt) a little deeper again.
HULL_OVER_CHEST = 0.06
HULL_LAYER = 0.03
HULL_THIN = 0.04             # a hull that is held or put down


HULL_CLEAR = 0.03            # a held prop this far in front of a hull


def hull_front(T, char):
    """How far in front of the figures' plane the front of *char*'s
    outermost region hull is (Phase C3a), or None when *char* wears
    none.  Cached in the trace dict."""
    cache = T.setdefault("_hull_front", {})
    if char in cache:
        return cache[char]
    n = 0
    for o in T.get("prop_objects") or ():
        if (o.get("model") or {}).get("kind") == "garment_hull" and any(
                a.get("to") == char and a.get("mode") == "worn"
                for _, a in o.get("attachments") or ()):
            n += 1
    front = None
    if n and char in (T.get("cast") or {}):
        front = (CHEST_DEPTH / 2 + HULL_OVER_CHEST + HULL_LAYER * (n - 1)) \
            * figure_scale(T, char)
    cache[char] = front
    return front


LOAD_CLEAR = 0.14            # a load on the shoulders, off the clothes
LOAD_HANDOVER = 1.0          # seconds, at most, from the hands to there


def is_shoulder_load(rec, h):
    """True when hold *h* rests the prop on its carrier's shoulders
    (Milestone 12b: an attachment with ``mode`` "on" and both
    shoulders)."""
    att = attachment_at(rec, h["t0"]) or {}
    return att.get("mode") == "on" \
        and set(att.get("joints") or ()) == {"lshoulder", "rshoulder"}


def shoulder_load(T, rec, h, rates, opt, ts):
    """Rows ``(dx, y, dz, width)`` at the times *ts* for a load that
    turns with its carrier's shoulders: its traced box measured from the
    shoulders, its depth, and its traced width over its built one.  It is
    in front of the chest facing the camera; in profile its near end
    stays there and its far end is beyond him."""
    char = h["char"]
    joints = T["cast"][char]["joints"]
    ix = [joints.index(j) for j in ("lshoulder", "rshoulder")]
    X = sample_character(char, T, rates, opt, [1 + t * opt.fps for t in ts])
    kin = [r for r in T.get("prop_objects") or ()
           if rec.get("part_of") and r.get("part_of") == rec["part_of"]]
    kin = kin or [rec]
    front = (hull_front(T, char)
             or CHEST_DEPTH / 2 * figure_scale(T, char)) + LOAD_CLEAR
    built = [r["initial"] for r in kin]
    span0 = max(b[0] for b in built) - min(b[0] for b in built)
    mid0 = (max(b[0] for b in built) + min(b[0] for b in built)) / 2
    side = rec["initial"][0] - mid0                 # where it is along it
    out = []
    for k, t in enumerate(ts):
        b = prop_box_at(rec, rates, t)
        sx, sz = np.mean([X[k][i] for i in ix], axis=0)
        cs = [prop_box_at(r, rates, t)[0] for r in kin]
        across = (max(cs) - min(cs)) / span0 if span0 > 1e-6 \
            else b[2] / rec["initial"][2]
        across = min(1.0, max(0.0, across))
        ahead = (max(cs) + min(cs)) / 2 - sx
        if abs(side) < 0.1 * span0 or span0 <= 1e-6:
            y = 0.05 - front                    # the log, behind its near end
        elif side * ahead > 0:
            # the end going far: past the shoulder only once he is well
            # round, so that it does not sink into him on the way
            y = front * (2.0 * max(0.0, 1.0 - across / 0.6) - 1.0)
        else:
            y = -front                          # the end that stays near
        out.append((b[0] - sx, y, b[1] - sz, b[2] / rec["initial"][2]))
    return out


def built_load(rec):
    """Give a load on the shoulders its built width again: its outline is
    recorded when it is first drawn, end-on if its carrier comes on in
    profile."""
    geo = rec.get("geometry") or {}
    box = geo.get("box")
    if not box or box[2] <= 1e-6 or not any(
            is_shoulder_load(rec, h) for h in rec.get("holds") or ()):
        return
    k = rec["initial"][2] / box[2]
    if k <= 1.01:
        return
    parts = [dict(p, paths=[[v * k if i % 2 == 0 else v
                             for i, v in enumerate(flat)]
                            for flat in p["paths"]])
             for p in geo.get("parts") or ()]
    rec["geometry"] = dict(geo, box=[box[0], box[1], rec["initial"][2],
                                     box[3]], parts=parts)


def hands_to_load(bpy, T, rates, opt, empties):
    """Bring the hands that hold up a load on the shoulders forward to
    it, and the elbows half as far (depth only: the picture is drawn by
    the trace).  A hand counts while it is on its end of the load."""
    fps = float(T.get("fps", 15))
    out = {}
    recs = T.get("prop_objects") or ()
    for rec in recs:
        side = {"left": "l", "right": "r"}.get(rec.get("part"))
        for h in rec.get("holds") or ():
            if side is None or h.get("t1") is None \
                    or h["t1"] - h["t0"] < 1.0 / fps \
                    or h["char"] not in empties \
                    or not is_shoulder_load(rec, h):
                continue
            ts = [n / fps for n in range(round(h["t0"] * fps),
                                         round(h["t1"] * fps) + 1)]
            ts[-1] = min(ts[-1], h["t1"] - 1e-4)
            char = h["char"]
            j = T["cast"][char]["joints"].index(side + "wrist")
            X = sample_character(char, T, rates, opt,
                                 [1 + t * opt.fps for t in ts])
            rows = shoulder_load(T, rec, h, rates, opt, ts)
            w = []
            for k, t in enumerate(ts):
                b = prop_box_at(rec, rates, t)
                w.append(float(abs(X[k][j][0] - b[0]) <= b[2] / 2 + 0.08
                               and abs(X[k][j][1] - b[1]) <= b[3] / 2 + 0.08))
            # two frames to reach it and to leave it, none for a turn
            w = np.array(w)
            for k in range(1, len(w) - 1):
                if w[k] == 0 and w[max(0, k - 3):k].any() \
                        and w[k + 1:k + 4].any():
                    w[k] = 1.0
            pad = np.pad(w, 2, mode="edge")
            w = np.minimum(w, np.convolve(pad, np.ones(5) / 5, "valid"))
            for joint, part in (("wrist", 1.0), ("elbow", 0.5)):
                e = empties[char].get(side + joint)
                if e is None:
                    continue
                base = float(e.location[1])
                keys = KeyList(opt.fps)
                keys.add(max(ts[0] - 1.0 / fps, 0.0), [base],
                         ("LINEAR", "AUTO"))
                for k, t in enumerate(ts):
                    y = base + w[k] * part * (rows[k][1] - 0.12 - base)
                    keys.add(t, [y], ("LINEAR", "AUTO"))
                keys.add(ts[-1] + 1.0 / fps, [base], ("LINEAR", "AUTO"))
                apply_keys(bpy, e, "location", [(1, 0, lambda v: v)], keys)
                out[f"{char}.{side}{joint}"] = int(w.sum())
    return out


def rope_front(T, rec, t):
    """Where a rope lies in depth at time *t*: just in front of the
    figures, or, tied round someone's wrists, in front of the clothes
    on their chest too (hands rest there)."""
    att = attachment_at(rec, t) or {}
    if att.get("mode") == "around" and att.get("kind") == "character":
        front = hull_front(T, att.get("to"))
        if front is not None:
            return min(ROPE_Y, -(front + HULL_CLEAR))
    return ROPE_Y


def phone_clear(T, rec, char, joints):
    """How far in front of the figures' plane a phone in the hand of
    *char* must be for its screen to clear the cuff of a sleeve, or
    None: not a phone in a hand, or no sleeves."""
    if rec.get("name") != "phone" and rec.get("type") != "phone":
        return None
    if not any("wrist" in j for j in joints) \
            or char not in (T.get("cast") or {}):
        return None
    for o in T.get("prop_objects") or ():
        m = o.get("model") or {}
        if m.get("garment") == "sleeves" and any(
                a.get("to") == char and a.get("mode") == "worn"
                for _, a in o.get("attachments") or ()):
            r = max(float(m.get("width") or 0.0) / 2.0,
                    BAND_OVER_LIMB * LIMB_R * figure_scale(T, char))
            return -ROPE_Y + r + HULL_CLEAR
    return None


def smooth_handles(P):
    """Bezier handles that make a smooth curve through the points *P*
    (n x 3): Catmull-Rom tangents, a third of the way to each
    neighbor; the ends point at their one neighbor.  Returns (left,
    right).  (Blender's automatic handles are not worked out again
    while the points are animated, so they are keyed with them.)"""
    P = np.asarray(P, float)
    T = np.zeros_like(P)
    if len(P) > 2:
        T[1:-1] = (P[2:] - P[:-2]) / 2
    if len(P) > 1:
        T[0] = P[1] - P[0]
        T[-1] = P[-1] - P[-2]
    return P - T / 3, P + T / 3


def rope_keys(rec, fps_trace=15):
    """[(trace frame, points)] for a deformable prop (a rope's piece):
    every sample of every run of its "shape", and before a run that
    follows a stretch with no samples, the shape the stretch held, on
    the frame before the run (so that Blender holds it rather than
    easing into the next run).  Frame 0 has the first shape."""
    out = []
    last = None
    for run in rec.get("shape") or ():
        f0 = int(run["f0"])
        if last is None:
            if f0 > 0:
                out.append((0, run["frames"][0]))
        elif f0 > last[0] + 1:
            out.append((f0 - 1, last[1]))
        for k, pts in enumerate(run["frames"]):
            out.append((f0 + k, pts))
        last = (int(run["f1"]), run["frames"][-1])
    return out


def is_stateful(rec):
    """True for a prop object that pam/prop_states.py placed (it has
    attachments, turns, a model, or is a part of a composite prop)."""
    return bool(rec.get("attachments") or rec.get("angles")
                or rec.get("model") or rec.get("part_of"))


def attachment_at(rec, t):
    """The attachment a prop object is on at time t (None before its
    first one)."""
    cur = None
    for ta, att in rec.get("attachments") or ():
        if ta <= t + 1e-6:
            cur = att
        else:
            break
    return cur


def angle_at(rec, rates, t):
    """A prop object's turn at time t, in degrees."""
    rows = rec.get("angles") or []
    if not rows:
        return 0.0
    return float(_move_eval([rows[0]["from"]], rows, rates, t,
                            key=lambda v: np.atleast_1d(
                                np.asarray(v, float)))[0])


def blade_outline(length, width):
    """The knife blade's outline at angle 0 (as props_carried draws
    it), about the center of its bounding box: point toward +x."""
    h, w = length / 2, width / 2
    return [(-h, -w), (-h, w), (h * 0.45, w * 0.9), (h, 0.0),
            (h * 0.45, -w * 0.9)]


def hat_outline(rec):
    """The outline of a hat that turns with its wearer's head (Phase
    C4b2), about the middle of its box as drawn before it is turned or
    mirrored (the tracer records it in the hat's "model"), or None."""
    m = rec.get("model") or {}
    if m.get("kind") != "garment" or not m.get("outline"):
        return None
    return [tuple(p) for p in m["outline"]]


def angle_at(rec, t, rates=None):
    """A prop's turn (degrees) at time *t*, from its "angles" rows (each
    eased by its rate, when *rates* has it)."""
    rows = rec.get("angles") or []
    if not rows:
        return 0.0
    a = rows[0]["from"]
    for r in rows:
        if t < r["t0"] - 1e-9:
            break
        if r["t1"] <= r["t0"] or t >= r["t1"]:
            a = r["to"]
        else:
            u = (t - r["t0"]) / (r["t1"] - r["t0"])
            f = (rates or {}).get(r.get("rate") or "linear")
            if f is not None:
                u = float(f(u))
            a = r["from"] + u * (r["to"] - r["from"])
    return float(a)


def hat_half_height(pts, angle_deg):
    """Half the height of a hat's box turned by *angle_deg*.  Manim
    keeps the bottom middle of a worn hat's box on the head-top socket
    as the hat turns (its grip is "bottom", Phase C2), so the middle of
    the box sits this high above the socket."""
    a = math.radians(angle_deg)
    c, sn = math.cos(a), math.sin(a)
    ys = [x * sn + y * c for x, y in pts]
    return (max(ys) - min(ys)) / 2


def box_center_shift(points, angle_deg):
    """Center of the bounding box of *points* turned by *angle_deg*
    about the origin.  Manim keeps a turned prop's bounding-box center
    on its target, so the model is shifted back by this much."""
    a = math.radians(angle_deg)
    c, sn = math.cos(a), math.sin(a)
    xs = [x * c - y * sn for x, y in points]
    ys = [x * sn + y * c for x, y in points]
    return ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2)


def layer_rule_on(rule, display):
    """True when a layer with *rule* shows for *display*: the same test
    as ``pam.props_layers.rule_on`` (copied here so that Blender's own
    Python needs nothing of PAM's; tests/test_props_balak.py checks
    that the two agree)."""
    v = (display or {}).get(rule.get("field"), 0)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        v = 0
    v = int(v)
    d = int(rule.get("div", 1) or 1)
    if d != 1:
        v = v // d
    if rule.get("mod"):
        v = v % int(rule["mod"])
    if "min" in rule and v < rule["min"]:
        return False
    if "max" in rule and v >= rule["max"]:
        return False
    return True


def layer_total(rec):
    """How many drawn parts a layered prop has, base and layers."""
    m = rec.get("model") or {}
    return len(m.get("base") or []) + sum(
        len(L.get("parts") or []) for L in m.get("layers") or ())


def prop_type(rec):
    spec = rec.get("spec") or {}
    t = spec.get("type") if spec.get("action") != "spawn_prop" or \
        spec.get("type") else None
    return str(t or rec.get("type") or "").lower()


def prop_kind(rec):
    """Which builder makes this prop: "governor", "dodecahedron", "desk",
    "table", "door", "chair", "phone" or the generic "cutout"."""
    t = prop_type(rec)
    model = (rec.get("model") or {}).get("kind")
    if model in MODEL_KINDS:
        return model            # a part with a 3D model of its own
    if rec.get("governor"):
        return "governor"
    if t == "dodecahedron":
        return "dodecahedron"
    if t == "table":
        return "table"
    if t in DESK_TYPES or rec.get("type") == "desk":
        return "desk"
    if t == "door":
        return "door"
    if t == "chair":
        return "chair"
    if rec.get("type") == "phone" and \
            (rec.get("meta") or {}).get("phone_style", "cellphone") == "cellphone":
        return "phone"
    return "cutout"


def _visible_from(rec):
    for t, on, _ in rec.get("visibility", []):
        if on:
            return t
    return None


def _floor_at(sched, t):
    """Floor z (as built by setup_look) in effect at time t."""
    if not sched:
        return None
    g = sched[0][1]
    for ts, gy in sched:
        if ts <= t + 1e-6:
            g = gy
        else:
            break
    return g - LIMB_R * 0.6


def near_backdrop(kind, meta):
    """True for a backdrop that somebody stands on: one with a "depth"
    between -1 and 0.  It is put just behind the cast, not on the back
    wall, where a camera that looks down would draw it higher up the
    picture than the feet on it (painted steps seen from the front)."""
    return kind == "backdrop" and -1.0 < float(meta.get("depth") or 0) < 0.0


class PropPlan:
    """Layout decisions for one prop record (pure Python; no bpy)."""

    def __init__(self, rec, sched, lift=True):
        self.rec = rec
        self.kind = prop_kind(rec)
        self.type = prop_type(rec)
        self.meta = rec.get("meta") or {}
        self.spec = rec.get("spec") or {}
        built_load(rec)
        box = (rec.get("geometry") or {}).get("box") or rec["initial"]
        self.box = box                       # geometry reference box
        self.cx, self.cy, self.w, self.h = box
        self.t_vis = _visible_from(rec)
        k = self.kind
        # depth (Blender y) of the prop's center when free
        if k in ("desk", "table"):
            self.depth, self.dsize = FURN_Y, FURN_D
        elif k == "chair":
            self.depth, self.dsize = CHAIR_Y, CHAIR_D
        elif k in ("governor", "dodecahedron"):
            self.depth, self.dsize = GOV_Y, self.w
        elif near_backdrop(self.type, self.meta):
            self.depth, self.dsize = LOOSE_Y, 0.06
        elif self.type in BACK_TYPES:
            self.depth, self.dsize = BACK_TYPES[self.type], 0.1
        else:
            self.depth, self.dsize = LOOSE_Y, 0.06
        # thickness when lying flat on a surface
        self.thick = 0.035 * max(self.w / 0.22, 0.5) if k == "phone" else 0.04
        # floor snap: floor-standing props sit on the stage floor
        self.dz = 0.0
        bottom = self.meta.get("y") if k in ("desk", "table", "door",
                                             "chair") else None
        if bottom is None:
            bottom = rec["initial"][1] - rec["initial"][3] / 2
        self.bottom = bottom
        fz = _floor_at(sched, self.t_vis if self.t_vis is not None else 0.0)
        if k == "scroll" or not lift:
            fz = None       # placed by its grip, which is not its bottom
                            # (or --parity: nothing is lifted)
        if fz is not None:
            gap = fz - bottom
            if self.type in FLOOR_TYPES or k in ("desk", "table", "door",
                                                 "chair"):
                if abs(gap) < 1.5:
                    self.dz = gap
            elif 0.0 < gap < 1.0 and not rec.get("holds"):
                self.dz = gap                # never leave a prop buried
        # top surface (for props placed on this one), in Manim units
        st = self.meta.get("surface_y")
        self.top_manim = st if (st is not None and k in ("desk", "table",
                                                         "chair")) \
            else rec["initial"][1] + rec["initial"][3] / 2

    @property
    def top_z(self):
        return self.top_manim + self.dz

    def rest_y(self):
        """Depth where a prop placed on this one rests: near its front."""
        return self.depth - self.dsize / 2 + min(0.3, self.dsize / 2)


def _parent_changes(rec):
    """[(t_effective, parent)]: a parent set at the end of place_on applies
    from the end of the move that carried the prop there."""
    out = []
    moves = rec.get("moves", [])
    prev = -1.0
    for t, parent in rec.get("parents", []):
        eff = t
        for m in moves:
            if prev < m["t1"] <= t + 1e-6 and m["t1"] > m["t0"]:
                eff = m["t1"]
        out.append((eff, parent))
        prev = eff
    return out


def _find_plan(plans, name, t):
    best = None
    for p in plans:
        if p.rec["name"] == name and (p.t_vis is None or p.t_vis <= t + 1e-6):
            best = p
    if best is None:
        # a composite prop is its parts: any of them stands for it
        for p in plans:
            if p.rec.get("part_of") == name and (
                    p.t_vis is None or p.t_vis <= t + 1e-6):
                return p
    return best


def make_prop_plans(T):
    """The PropPlan of every prop object that is ever visible (pure
    Python; used by the builder and by apply_prop_contacts)."""
    sched = floor_schedule(T)
    if not sched:
        g = ground_level(T)
        sched = [(0.0, g)] if g is not None else []
    recs = [r for r in T.get("prop_objects", []) if _visible_from(r)
            is not None]
    lift = T.get("_floor_lift", True)
    plans = [PropPlan(r, sched, lift) for r in recs]
    # near backdrops lie on one another in the order they were made
    # (each a little nearer the camera, or they would fight over the picture)
    near = [p for p in plans if near_backdrop(p.type, p.meta)]
    for k, p in enumerate(near):
        p.depth -= 0.2 * k / len(near)
    # unparented props resting on a snapped table/desk share its lift
    for p in plans:
        if p.kind in ("desk", "table", "door", "chair") or p.rec.get("parents"):
            continue
        for q in plans:
            if q.kind in ("desk", "table") and abs(q.dz) > 1e-6 and \
                    abs(p.bottom - q.top_manim) < 0.25 and \
                    abs(p.rec["initial"][0] - (q.meta.get("x", q.cx))) < q.w / 2:
                p.dz, p.depth = q.dz, q.rest_y()
    return plans


# ── a hand held on a prop (constraint type joint_to_prop) ────────────────

LIMB_CHAINS = {
    "lwrist": ("lshoulder", "lelbow", "lwrist"),
    "rwrist": ("rshoulder", "relbow", "rwrist"),
    "lankle": ("lhip", "lknee", "lankle"),
    "rankle": ("rhip", "rknee", "rankle"),
}
PROP_POINTS = {"center": (0.0, 0.0), "top": (0.0, 0.5),
               "bottom": (0.0, -0.5), "left": (-0.5, 0.0),
               "right": (0.5, 0.0)}
# A prop that Blender places less than this from where the trace has it
# is not moved: the held hand stays on its traced samples.  It is the
# joint tolerance of the parity checks.  Nearer than that the hand is
# already on the prop to within what is checked, and moving it would
# take the limb's middle joint further off the trace than the prop is
# (a nearly straight arm: 0.0014 at the wrist was 0.0022 at the elbow).
CONTACT_EPS = PARITY_TOLERANCES["joint"]


def prop_box_at(rec, rates, t):
    """A prop object's Manim bounding box [x, y, w, h] at time t."""
    return _move_eval(rec["initial"], rec.get("moves") or [], rates, t)


def prop_blender_xz(plan, plans, T, rates, opt, t):
    """Where the builder puts a prop's root at time t, as (x, z) in
    Manim units: on the joint that holds it (plus the hold's offset),
    else its Manim box center with the placement's lift."""
    rec = plan.rec
    for h in rec.get("holds") or ():
        if h.get("t1") is None or not (h["t0"] - 1e-6 <= t < h["t1"] - 1e-6):
            continue
        joints = T["cast"].get(h["char"], {}).get("joints") or []
        js = [j for j in h["joints"] if j in joints]
        if not js:
            continue
        X = sample_character(h["char"], T, rates, opt, [1 + t * opt.fps])[0]
        xy = np.mean([X[joints.index(j)] for j in js], axis=0)
        off = h.get("offset") or [0.0, 0.0]
        if is_shoulder_load(rec, h):
            dx, _, dz, _ = shoulder_load(T, rec, h, rates, opt, [t])[0]
            off = [dx, dz]
        return float(xy[0] + off[0]), float(xy[1] + off[1])
    box = prop_box_at(rec, rates, t)
    _, zo, dz, _ = prop_placement(plan, plans, _parent_changes(rec), t)
    return float(box[0]), float(zo if zo is not None else box[1] + dz)


def contact_target(T, plans, c, rates):
    """(plan, [dx, dy]) for a joint_to_prop constraint: the prop object
    that stands for the prop, and the held point from that object's box
    center, measured when the constraint starts."""
    fps = float(T.get("fps", 15))
    t0 = c["f0"] / fps
    name = c.get("prop")
    members = [p for p in plans if p.rec["name"] == name
               and (p.t_vis is None or p.t_vis <= c["f1"] / fps + 1e-6)]
    if not members:
        members = [p for p in plans if p.rec.get("part_of") == name]
    if not members:
        return None, None
    boxes = [prop_box_at(p.rec, rates, t0) for p in members]
    x0 = min(b[0] - b[2] / 2 for b in boxes)
    x1 = max(b[0] + b[2] / 2 for b in boxes)
    y0 = min(b[1] - b[3] / 2 for b in boxes)
    y1 = max(b[1] + b[3] / 2 for b in boxes)
    pt = c.get("point", "center")
    if isinstance(pt, str):
        fx, fy = PROP_POINTS.get(pt, (0.0, 0.0))
        if pt not in PROP_POINTS:
            # a socket of the prop's description (Phase C4a)
            _plib = pam_module("props_library")
            fr = _plib.fraction(prop_type(members[0].rec), pt)
            if fr is not None:
                fx, fy = fr
        world = ((x0 + x1) / 2 + fx * (x1 - x0),
                 (y0 + y1) / 2 + fy * (y1 - y0))
    else:
        world = ((x0 + x1) / 2 + pt[0], (y0 + y1) / 2 + pt[1])
    ref = members[-1] if members[-1].rec["name"] == name else members[0]
    b = prop_box_at(ref.rec, rates, t0)
    return ref, [world[0] - b[0], world[1] - b[1]]


def resolve_limb(root, mid, end, target):
    """Two-bone solve (the rules of pam/constraints.py): the limb
    root-mid-end, with its bone lengths, reaches for *target*; the
    middle joint stays on the side of the line root-end it is on.  Out
    of reach, the limb straightens toward the target and stops short.
    Returns (mid, end)."""
    root, mid, end, target = (np.asarray(v, float)
                              for v in (root, mid, end, target))
    l1 = float(np.linalg.norm(mid - root))
    l2 = float(np.linalg.norm(end - mid))
    d = target - root
    dist = float(np.linalg.norm(d))
    if dist < 1e-9 or l1 < 1e-9 or l2 < 1e-9:
        return mid, end
    u = d / dist
    if dist >= l1 + l2 - 1e-9:
        return root + u * l1, root + u * (l1 + l2)
    dist = max(dist, abs(l1 - l2) + 1e-9)
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    hgt = math.sqrt(max(l1 * l1 - a * a, 0.0))
    e = end - root
    side = e[0] * (mid[1] - root[1]) - e[1] * (mid[0] - root[0])
    sign = 1.0 if side >= 0 else -1.0
    perp = np.array([-u[1], u[0]]) * sign
    new_mid = root + u * a + perp * hgt
    return new_mid, root + u * dist


def drives_prop_contact(T, name, t0, t1):
    """True when figure *name* holds a prop that another figure's hand
    is held on (joint_to_prop) during part of [t0, t1]: its motion is
    then baked frame by frame, like a joint_to_joint driver's."""
    holders = T.get("_contact_holders")
    if holders is None:
        holders = T["_contact_holders"] = []
        fps = float(T.get("fps", 15))
        for c in T.get("constraints") or ():
            if c.get("type") != "joint_to_prop" or c.get("f1") is None:
                continue
            for r in T.get("prop_objects") or ():
                if r["name"] != c.get("prop") \
                        and r.get("part_of") != c.get("prop"):
                    continue
                for h in r.get("holds") or ():
                    if h.get("t1") is None:
                        continue
                    a = max(h["t0"], c["f0"] / fps)
                    b = min(h["t1"], c["f1"] / fps)
                    if b > a - 1e-9:
                        holders.append((h["char"], a, b))
    return any(n == name and a < t1 + 1e-9 and b > t0 - 1e-9
               for n, a, b in holders)


def apply_prop_contacts(T, rates, opt):
    """The Blender side of joint_to_prop: move the samples of every
    hand held on a prop to where the builder puts that prop.

    Returns {constraint id: {"moved": largest displacement, "frames"}}.
    Sampled pieces of T are changed in place; a contact whose prop the
    builder leaves where Manim had it is not touched.
    """
    out = {}
    cons = [c for c in T.get("constraints") or ()
            if c.get("type") == "joint_to_prop" and c.get("f1") is not None]
    if not cons or not T.get("prop_objects"):
        return out
    fps = float(T.get("fps", 15))
    plans = make_prop_plans(T)
    for c in cons:
        # the limb the trace recorded (root, middle, end: any rig's,
        # a dog's or a cat's paw too, Phase C1); older traces name only
        # a human wrist or ankle
        js = c.get("joints") or ()
        chain = tuple(js) if len(js) == 3 else LIMB_CHAINS.get(c.get("joint"))
        piece = next((p for p in (T.get("sampled") or {}).get(c["who"], ())
                      if p.get("constraint") == c["id"]), None)
        ref, off = contact_target(T, plans, c, rates)
        if chain is None or piece is None or ref is None \
                or not all(j in piece["joints"] for j in chain):
            continue
        blend = int(c.get("blend") or 0)
        deltas, points = [], []
        for i in range(len(piece["frames"])):
            t = (piece["f0"] + i) / fps
            bx, bz = prop_blender_xz(ref, plans, T, rates, opt, t)
            box = prop_box_at(ref.rec, rates, t)
            deltas.append((bx - box[0], bz - box[1]))
            points.append((bx + off[0], bz + off[1]))
        moved = max(math.hypot(dx, dy) for dx, dy in deltas)
        out[c["id"]] = {"moved": round(moved, 5),
                        "frames": len(piece["frames"])}
        if moved < CONTACT_EPS:
            continue
        root, mid, end = chain
        for i, fr in enumerate(piece["frames"]):
            w = 1.0 if blend <= 0 else min(
                1.0, max(0.0, (piece["f0"] + i - c["f0"]) / blend))
            dx, dy = deltas[i]
            # once the hand has arrived it aims at the held point
            # itself (so a hand that fell short in Manim reaches a prop
            # the builder brought closer); on its way there it is
            # carried along by its share of the prop's displacement
            target = points[i] if w >= 1.0 else (
                fr[end][0] + w * dx, fr[end][1] + w * dy)
            m, e = resolve_limb(fr[root], fr[mid], fr[end], target)
            fr[mid] = [float(m[0]), float(m[1])]
            fr[end] = [float(e[0]), float(e[1])]
    return out


def prop_placement(plan, plans, pchanges, t):
    """(depth y, z of the box center for Manim center y=None, lying) at
    time t.  Returns (y, z_override, dz, lying)."""
    att = attachment_at(plan.rec, t)
    if att is not None:
        # placed by a prop_transition: on or in another prop it shares
        # that prop's lift onto the floor and sits just in front of it
        if att.get("kind") == "prop":
            P = _find_plan(plans, att.get("to"), t)
            if P is not None and P is not plan:
                return P.depth - ATTACH_FRONT, None, P.dz, False
        return plan.depth, None, plan.dz, False
    parent = None
    for te, pn in pchanges:
        if te <= t + 1e-6:
            parent = pn
    if parent:
        P = _find_plan(plans, parent, t)
        if P is not None and P is not plan:
            lying = plan.kind == "phone"
            half = (plan.h / 2 * math.sin(REST_TILT)
                    + plan.thick / 2 * math.cos(REST_TILT)) if lying \
                else plan.h / 2
            return P.rest_y(), P.top_z + half, P.dz, lying
    return plan.depth, None, plan.dz, False


def prop_keys(plan, plans, T, rates, opt, native, joints_of):
    """Keys for one prop's root: columns x, y, z, rot_x, scale, then one
    influence column per (char, joint) hold constraint.  Returns
    (KeyList, constraint list [(char, joint)])."""
    rec = plan.rec
    pch = _parent_changes(rec)
    cons = []
    holds = []
    for h in rec.get("holds", []):
        js = [j for j in h["joints"] if j in joints_of.get(h["char"], ())]
        if not js or h.get("t1") is None or h["t1"] <= h["t0"]:
            continue
        for j in js:
            if (h["char"], j) not in cons:
                cons.append((h["char"], j))
        holds.append((h, js))
    nc = len(cons)
    w0 = plan.w if plan.w > 1e-6 else 1.0

    def free_vec(box, t):
        y, zo, dz, lying = prop_placement(plan, plans, pch, t)
        z = zo if zo is not None else box[1] + dz
        s = box[2] / w0 if plan.kind in ("governor", "dodecahedron",
                                         "cutout") else 1.0
        rot = -(math.pi / 2 - REST_TILT) if lying else 0.0
        return [box[0], y, z, rot, s] + [0.0] * nc

    # free path: (t, vec, spec)
    free = []
    cur = rec["initial"]
    free.append((0.0, free_vec(cur, 0.0), ("LINEAR", "AUTO")))
    for m in rec.get("moves", []):
        nat = native.get(m["rate"]) if m["t1"] > m["t0"] else None
        if opt.exact and m["rate"] != "linear":
            # (Phase C5a) --exact: a prop's move keeps Manim's own rate
            # too, as a figure's does (a meter on a donkey's head follows
            # its traced box, see _free_animal_holds)
            nat = None
        free.append((m["t0"], free_vec(m["from"], m["t0"]),
                     (nat[0], nat[1]) if nat else ("LINEAR", "AUTO")))
        if nat is None and m["t1"] > m["t0"] and m["rate"] in rates:
            r = rates[m["rate"]]
            ts = _inner_times(m["t0"], m["t1"], opt.fps)
            a, b = np.array(m["from"], float), np.array(m["to"], float)
            for t in ts:
                al = r((t - m["t0"]) / (m["t1"] - m["t0"]))
                free.append((t, free_vec(list(a + al * (b - a)), t),
                             ("LINEAR", "AUTO")))
        free.append((m["t1"], free_vec(m["to"], m["t1"]), ("LINEAR", "AUTO")))
        cur = m["to"]
    # parent changes without a move (e.g. a prop declared on a desk)
    for te, _ in pch:
        box = rec["initial"]
        for m in rec.get("moves", []):
            if m["t1"] <= te + 1e-6:
                box = m["to"]
        free.append((te, free_vec(box, te + 1e-6), ("LINEAR", "AUTO")))
    free.sort(key=lambda k: k[0])

    def free_at(t):
        v = free[0][1]
        for tk, vk, _ in free:
            if tk <= t + 1e-6:
                v = vk
            else:
                break
        return list(v)

    # hold spans (and, for a load on the shoulders, a row per frame)
    spans, loads = [], {}
    hold_starts = {round(h["t0"], 6) for h, _ in holds}
    for h, js in holds:
        vec_h = None
        off = h.get("offset") or [0.0, 0.0]
        hy = HOLD_Y if h.get("start") != "follows" else 0.0
        front = hull_front(T, h.get("char"))
        if front is not None and h.get("start") != "follows":
            # in front of the wearer's region hulls (Phase C3a/C3b): a
            # belt, a sash, what is tucked in it or held in a hand
            hy = min(hy, -(front + HULL_CLEAR))
        cuff = phone_clear(T, rec, h.get("char"), js)
        if cuff is not None:
            hy = min(hy, -cuff)
        load = is_shoulder_load(rec, h) and h.get("char") in T["cast"]
        t_rel = h["t1"]
        ramp = None
        # (no release ramp for a hold another one takes over from at
        # once: a garment held again after its wearer turns)
        if h.get("end") not in ("exit", "handoff", "follows") \
                and not (round(t_rel, 6) in hold_starts
                         and t_rel > h["t0"]):
            for m in rec.get("moves", []):
                if RELEASE_WINDOW[0] <= m["t0"] - t_rel <= RELEASE_WINDOW[1] \
                        and m["t1"] > m["t0"]:
                    ramp = m
                    break
        infl = [0.0] * nc
        for j in js:
            infl[cons.index((h["char"], j))] = 1.0 / len(js)
        vec_h = [off[0], hy, off[1], 0.0, 1.0] + infl
        if load:
            fps = float(T.get("fps", 15))
            n0, n1 = round(h["t0"] * fps), round(h["t1"] * fps)
            ts = [n / fps for n in range(n0, n1 + 1)]
            ts[-1] = min(ts[-1], h["t1"] - 1e-4)
            rows = [[dx, y, dz, 0.0, w] + infl for dx, y, dz, w in
                    shoulder_load(T, rec, h, rates, opt, ts)]
            loads[id(h)] = (ts, rows)
            vec_h = rows[0]
        spans.append((h, vec_h, ramp))

    # a load that goes from its carrier's hands to the shoulders stays in
    # front of the chest on the way (between two holds a prop is free,
    # and a free prop is behind the figures)
    handed = set()
    for h, vec_h, _ in spans:
        if id(h) not in loads:
            continue
        for p, vec_p, _ in spans:
            if p["char"] == h["char"] \
                    and 0.0 < h["t0"] - p["t1"] <= LOAD_HANDOVER:
                handed.add(id(h))
                y = min(vec_p[1], vec_h[1])
                for tk, vk, _ in free:
                    if p["t1"] - 1e-6 <= tk <= h["t0"] + 1e-6:
                        vk[1] = y

    # (Phase C4b2) a hat's box keeps its bottom middle on the head-top
    # socket as the hat turns: the middle of its box, which the hold's
    # offset gives on the hold's first frame, rises and falls with the
    # height of the turned box
    hat = hat_outline(rec)

    def hat_vec(h, vec_h, t):
        if hat is None or not rec.get("angles"):
            return vec_h
        a0, a = angle_at(rec, h["t0"], rates), angle_at(rec, t, rates)
        if abs(a - a0) < 1e-9:
            return vec_h
        # (mirrored, as it is drawn while the hold lasts)
        pts = hat if mirror_at(rec, h["t0"]) > 0 \
            else [(-x, y) for x, y in hat]
        v = list(vec_h)
        v[2] += hat_half_height(pts, a) - hat_half_height(pts, a0)
        return v

    def in_span(t):
        # the end of a span counts as inside it: the span's own end keys
        # (below) say where the prop goes from there, and a key of the
        # free path on that same time, sorted before them, would blend
        # the prop from the hand to its free path over the whole hold
        for h, _, ramp in spans:
            end = ramp["t1"] if ramp else h["t1"]
            if h["t0"] - 1e-6 <= t <= end + 1e-6:
                return True
        return False

    events = [(tk, 0, vk, sp) for tk, vk, sp in free if not in_span(tk)]
    # a hold that takes over from another on the same time (a garment
    # held again after its wearer turns) needs no free-path keys between
    # the two: the offset changes on that frame
    starts = {round(h["t0"], 6) for h, _, _ in spans}
    ends = {round(h["t1"], 6) for h, _, ramp in spans if ramp is None}
    ending = {round(h["t1"], 6): vec for h, vec, ramp in spans
              if ramp is None}
    for h, vec_h, ramp in spans:
        if round(h["t0"], 6) not in ends:
            # (a load arrives on the shoulders where its slide ends)
            before = 0.0 if id(h) in handed else 1e-4
            events.append((h["t0"], 1, free_at(h["t0"] - before),
                           ("CONSTANT", "AUTO")))
        # (Phase C4b2) a garment held again after its wearer turns by a
        # morph: Manim slides it to its new place over a short move that
        # starts with the new hold, so the offset goes there over the
        # move too, instead of on the frame
        slide = None
        at_start = [m for m in rec.get("moves", [])
                    if abs(m["t0"] - h["t0"]) < 1e-6]
        if not any(m["t1"] <= m["t0"] for m in at_start):
            # (an instant flip is a move that takes no time; a slide is
            # one eased move, not the frame-by-frame steps of a walk)
            for m in at_start:
                if m["t1"] > m["t0"] and m["t1"] <= h["t1"] + 1e-6 \
                        and (m.get("rate") or "linear") != "linear":
                    slide = m
                    break
        prev = ending.get(round(h["t0"], 6))
        if round(h["t0"], 6) not in ends:
            slide = None
        if slide is not None and prev is not None:
            nat = native.get(slide["rate"])
            spec = (nat[0], nat[1]) if nat else ("SINE", "EASE_IN_OUT")
            events.append((h["t0"], 2, prev, spec))
            events.append((slide["t1"], 2, vec_h, ("LINEAR", "AUTO")))
        else:
            events.append((h["t0"], 2, vec_h, ("LINEAR", "AUTO")))
        if hat is not None and rec.get("angles"):
            # the hat's box moves as it turns (see hat_vec)
            for row in rec["angles"]:
                tks = [row["t0"], row["t1"]]
                if row["t1"] > row["t0"]:
                    tks[1:1] = [float(x) for x in _inner_times(
                        row["t0"], row["t1"], opt.fps)]
                for tk in tks:
                    if h["t0"] + 1e-6 < tk < h["t1"] - 1e-6:
                        events.append((tk, 2, hat_vec(h, vec_h, tk),
                                       ("LINEAR", "AUTO")))
            vec_end = hat_vec(h, vec_h, h["t1"])
        elif id(h) in loads:
            for tk, row in zip(*loads[id(h)]):
                if h["t0"] + 1e-6 < tk < h["t1"] - 1e-3:
                    events.append((tk, 2, row, ("LINEAR", "AUTO")))
            vec_end = loads[id(h)][1][-1]
        else:
            vec_end = vec_h
        # (a hold that ends on the time another begins, as when a
        # garment is held again after its wearer turns, Phase C2b, ends
        # before the next one starts: its end keys sort first)
        e3, e4 = (3, 4) if h["t1"] <= h["t0"] + 1e-6 else (-2, -1)
        if ramp is not None:
            nat = native.get(ramp["rate"])
            spec = (nat[0], nat[1]) if nat else ("SINE", "EASE_IN_OUT")
            events.append((ramp["t0"], e3, vec_end, spec))
            events.append((ramp["t1"], e4, free_at(ramp["t1"]), ("LINEAR", "AUTO")))
        else:
            events.append((h["t1"], e3, vec_end, ("CONSTANT", "AUTO")))
            if round(h["t1"], 6) not in starts or h["t1"] <= h["t0"]:
                events.append((h["t1"], e4, free_at(h["t1"]),
                               ("LINEAR", "AUTO")))
    events.sort(key=lambda e: (e[0], e[1]))
    keys = KeyList(opt.fps)
    for t, _, v, sp in events:
        keys.add(max(t, 0.0), v, sp)
    return keys, cons


def _box_mesh(bpy, name, sx, sy, sz, loc=(0, 0, 0), bevel=0.0):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = v.co.x * sx + loc[0]
        v.co.y = v.co.y * sy + loc[1]
        v.co.z = v.co.z * sz + loc[2]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def _cyl_mesh(bpy, name, r, z0, z1, x, y, verts=12):
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r,
                          radius2=r, depth=z1 - z0)
    for v in bm.verts:
        v.co.x += x
        v.co.y += y
        v.co.z += (z0 + z1) / 2
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def _dodeca_mesh(bpy, name, radius):
    """A regular dodecahedron (pentagon faces) with the given
    circumradius."""
    import bmesh
    phi = (1 + 5 ** 0.5) / 2
    pts = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    for a in (-1, 1):
        for b in (-1, 1):
            pts += [(0, a / phi, b * phi), (a / phi, b * phi, 0),
                    (b * phi, 0, a / phi)]
    k = radius / 3 ** 0.5
    bm = bmesh.new()
    vs = [bm.verts.new((x * k, y * k, z * k)) for x, y, z in pts]
    bmesh.ops.convex_hull(bm, input=vs)
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1.0),
                             verts=bm.verts, edges=bm.edges)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def _mix(h1, h2, a):
    c1, c2 = hex_rgba(h1), hex_rgba(h2)
    return tuple(c1[i] * (1 - a) + c2[i] * a for i in range(3)) + (1.0,)


class PropBuilder:
    def __init__(self, bpy, sc, T, rates, opt, native):
        self.bpy, self.sc, self.T = bpy, sc, T
        self.rates, self.opt, self.native = rates, opt, native
        self.mats = {}
        self.print_objs = {}        # prop id -> its printed words' objects
        self.col = bpy.data.collections.new("props")
        sc.collection.children.link(self.col)
        self.font = None

    def mat(self, key, color, roughness=0.5, metallic=0.0, emission=None,
            strength=0.0):
        if key in self.mats:
            return self.mats[key]
        m = material(self.bpy, "prop " + key, color, roughness=roughness)
        nt = getattr(m, "node_tree", None)
        try:
            b = nt.nodes["Principled BSDF"]
            b.inputs["Metallic"].default_value = metallic
            if emission is not None:
                ec = _socket(b, "Emission Color", "Emission")
                es = _socket(b, "Emission Strength")
                if ec is not None:
                    ec.default_value = emission
                if es is not None:
                    es.default_value = strength
        except Exception as exc:
            print("prop material:", exc)
        self.mats[key] = m
        return m

    def obj(self, name, data, parent, mat=None, loc=(0, 0, 0)):
        ob = self.bpy.data.objects.new(name, data)
        self.col.objects.link(ob)
        ob.parent = parent
        ob.location = loc
        if mat is not None and data is not None:
            data.materials.append(mat)
        return ob

    # ── models (local coordinates: origin = Manim box center) ──────────
    def build_desk(self, plan, root, tag):
        rec, m = plan.rec, plan.meta
        fill = rec["colors"].get("fill") or "#1a2a3a"
        stroke = rec["colors"].get("stroke") or "#5588aa"
        if plan.spec.get("monitor"):
            fill = "#1a2a3a"                 # the box color is the screen's
            for p in (rec.get("geometry") or {}).get("parts", []):
                if p["fill"].lower() != "#1af0c4" and p["fill_opacity"] > 0.5:
                    fill = p["fill"]
                    break
        top_m = self.mat("desk top " + fill + stroke, _mix(fill, stroke, 0.45),
                         roughness=0.45)
        leg_m = self.mat("desk leg " + stroke, hex_rgba(stroke), roughness=0.4,
                         metallic=0.3)
        W = float(plan.spec.get("length") or plan.spec.get("width") or plan.w)
        x0 = (m.get("x", plan.cx)) - plan.cx
        top = m.get("surface_y", plan.cy + plan.h / 2) - plan.cy
        bot = m.get("y", plan.cy - plan.h / 2) - plan.cy
        D = plan.dsize
        out = []
        out.append(self.obj(tag + ".top", _box_mesh(self.bpy, tag + ".top",
                   W, D, 0.08, (x0, 0, top - 0.04)), root, top_m))
        for sx in (-1, 1):
            for sy in (-1, 1):
                out.append(self.obj(tag + ".leg", _cyl_mesh(
                    self.bpy, tag + ".leg", 0.035, bot, top - 0.08,
                    x0 + sx * (W / 2 - 0.1), sy * (D / 2 - 0.1)), root, leg_m))
        if plan.kind == "desk":              # modesty panel at the back
            out.append(self.obj(tag + ".panel", _box_mesh(
                self.bpy, tag + ".panel", W - 0.2, 0.03, (top - bot) * 0.45,
                (x0, D / 2 - 0.1, top - 0.08 - (top - bot) * 0.225)),
                root, top_m))
        if plan.spec.get("monitor"):
            mc = plan.spec.get("monitor_color") or "#1af0c4"
            scr_m = self.mat("screen " + mc, hex_rgba(mc), roughness=0.3,
                             emission=hex_rgba(mc), strength=1.2)
            mw, mh = 0.45, 0.35
            mz = top + 0.06 + mh / 2
            out.append(self.obj(tag + ".bezel", _box_mesh(
                self.bpy, tag + ".bezel", mw + 0.05, 0.05, mh + 0.05,
                (x0, -0.05, mz)), root, leg_m))
            out.append(self.obj(tag + ".screen", _box_mesh(
                self.bpy, tag + ".screen", mw, 0.01, mh, (x0, -0.08, mz)),
                root, scr_m))
            out.append(self.obj(tag + ".stand", _box_mesh(
                self.bpy, tag + ".stand", 0.08, 0.08, 0.08,
                (x0, -0.05, top + 0.03)), root, leg_m))
        return out

    def build_door(self, plan, root, tag, rows=()):
        rec = plan.rec
        fill = rec["colors"].get("fill") or "#2a3a4a"
        stroke = rec["colors"].get("stroke") or "#667788"
        W, H = plan.w, plan.h
        if any("swing" in r for _, r in rows or ()):
            return self.build_swing_door(plan, root, tag, rows, fill,
                                         stroke)
        panel_m = self.mat("door " + fill, _mix(fill, stroke, 0.25),
                           roughness=0.55)
        frame_m = self.mat("door frame " + stroke, hex_rgba(stroke),
                           roughness=0.4, metallic=0.2)
        knob_m = self.mat("door handle", hex_rgba("#cccccc"), roughness=0.25,
                          metallic=0.8)
        f = 0.08
        out = [self.obj(tag + ".panel", _box_mesh(self.bpy, tag + ".panel",
                        W - 0.02, 0.06, H - 0.01, (0, 0, -0.005)), root,
                        panel_m)]
        # recessed lower and upper panels for some relief
        for zc, hh in ((-H * 0.22, H * 0.38), (H * 0.24, H * 0.38)):
            out.append(self.obj(tag + ".inset", _box_mesh(
                self.bpy, tag + ".inset", W * 0.7, 0.02, hh, (0, -0.035, zc)),
                root, frame_m))
        for sx in (-1, 1):
            out.append(self.obj(tag + ".jamb", _box_mesh(
                self.bpy, tag + ".jamb", f, 0.16, H + f,
                (sx * (W / 2 + f / 2), 0, f / 2)), root, frame_m))
        out.append(self.obj(tag + ".header", _box_mesh(
            self.bpy, tag + ".header", W + 2 * f, 0.16, f,
            (0, 0, H / 2 + f / 2)), root, frame_m))
        hx = W / 2 - 0.15
        hz = -H / 2 + H * 0.45
        out.append(self.obj(tag + ".handle", _cyl_mesh(
            self.bpy, tag + ".handle", 0.025, hz - 0.12, hz + 0.12, hx, -0.07),
            root, knob_m))
        return out

    # ── Phase C4a: interactive props (pam/props_household.py) ─────────
    def key_rows(self, ob, path, index, rows, value, hold_last=True):
        """Key *ob*.*path*[*index*] to value(row) on each display row's
        time (the trace's rows are frame by frame while a value ramps),
        with CONSTANT interpolation."""
        last = None
        for t, row in rows:
            v = value(row)
            if v == last:
                continue
            f = frame_of(t, self.opt.fps)
            vec = getattr(ob, path)
            vec[index] = v
            setattr(ob, path, vec)
            ob.keyframe_insert(path, index=index, frame=f)
            last = v
        if ob.animation_data and ob.animation_data.action:
            for fc in _id_fcurves(ob):
                if fc.data_path == path:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"

    def build_vessel(self, plan, root, tag, rows):
        """A cup or a jug: an open body, a handle, a jug's spout, and
        the drink inside, its height keyed to the level the trace's
        display rows give (0 to 100)."""
        m = plan.rec.get("model") or {}
        w, h = float(m.get("width", 0.14)), float(m.get("height", 0.17))
        wall = float(m.get("wall", 0.012))
        bx, bz = (m.get("body") or [0.0, 0.0])
        D = w * 0.9
        col = m.get("colors") or {}
        body_m = self.mat("vessel " + col.get("body", "#d8d2c4"),
                          hex_rgba(col.get("body", "#d8d2c4")),
                          roughness=0.35)
        drink_m = self.mat("drink " + col.get("drink", "#6b3b1c"),
                           hex_rgba(col.get("drink", "#6b3b1c")),
                           roughness=0.15)
        out = []
        # the body: a floor and four walls, open at the top
        for nm, sx, sy, sz, loc in (
                ("floor", w, D, wall, (bx, 0, bz - h / 2 + wall / 2)),
                ("front", w, wall, h, (bx, -D / 2 + wall / 2, bz)),
                ("back", w, wall, h, (bx, D / 2 - wall / 2, bz)),
                ("left", wall, D, h, (bx - w / 2 + wall / 2, 0, bz)),
                ("right", wall, D, h, (bx + w / 2 - wall / 2, 0, bz))):
            out.append(self.obj(f"{tag}.{nm}", _box_mesh(
                self.bpy, f"{tag}.{nm}", sx, sy, sz, loc), root, body_m))
        hs = -1.0 if m.get("handle_side") == "left" else 1.0
        hx = bx + hs * (w / 2 + 0.25 * h * 0.5)
        for nm, sx, sz, loc in (
                ("handle_top", 0.25 * h, wall * 1.4,
                 (bx + hs * (w / 2 + 0.125 * h), 0, bz + 0.30 * h)),
                ("handle_bot", 0.25 * h, wall * 1.4,
                 (bx + hs * (w / 2 + 0.125 * h), 0, bz - 0.25 * h)),
                ("handle_side", wall * 1.4, 0.55 * h + wall * 1.4,
                 (hx + hs * 0.125 * h * 0.5, 0, bz + 0.025 * h))):
            out.append(self.obj(f"{tag}.{nm}", _box_mesh(
                self.bpy, f"{tag}.{nm}", sx, wall * 1.4, sz, loc), root,
                body_m))
        if m.get("spout"):
            s = 0.05
            out.append(self.obj(tag + ".spout", _box_mesh(
                self.bpy, tag + ".spout", s, D * 0.4, wall * 1.4,
                (bx - hs * (w / 2 + s / 2), 0, bz + h / 2 + 0.01)),
                root, body_m))
        # the drink: a block whose bottom stays on the cup's floor
        inner = h - 2 * wall
        me = _box_mesh(self.bpy, tag + ".drink", w - 2 * wall,
                       D - 2 * wall, 1.0, (0, 0, 0.5))
        drink = self.obj(tag + ".drink", me, root, drink_m,
                         loc=(bx, 0, bz - h / 2 + wall))
        lv = lambda r: max(1e-4, inner * min(100, max(
            0, int(r.get("level") or 0))) / 100.0)
        drink.scale = (1.0, 1.0, lv(rows[0][1]) if rows else 1e-4)
        self.key_rows(drink, "scale", 2, rows, lv)
        out.append(drink)
        return out

    @staticmethod
    def box_lid(W, H, L, t):
        """A box's lid corners (body frame: the body's center is the
        origin) when it is open *t*, as props_household.build_box draws
        it: turned up about the body's top left corner by 90 t degrees."""
        a = math.radians(90.0 * t)
        along = (math.cos(a), math.sin(a))
        up = (-math.sin(a), math.cos(a))
        h0 = (-W / 2, H / 2)
        return [h0, (h0[0] + W * along[0], h0[1] + W * along[1]),
                (h0[0] + W * along[0] + L * up[0],
                 h0[1] + W * along[1] + L * up[1]),
                (h0[0] + L * up[0], h0[1] + L * up[1])]

    def build_layers(self, plan, root, tag, rows):
        """A layered prop (Phase C4b, pam/props_layers.py): each layer
        of its model built as a cutout and shown while the display row
        passes the layer's rule, as Manim shows it."""
        rule_on = layer_rule_on
        rec = plan.rec
        m = rec.get("model") or {}
        out = []
        order = len(m.get("base") or [])
        total = layer_total(rec)
        initial = m.get("display") or {}
        rows = rows or [(0.0, initial)]
        for L in m.get("layers") or ():
            objs = self.build_cutout(plan, root, f"{tag}.{L['name']}",
                                     L.get("parts") or [], order, total)
            order += len(L.get("parts") or [])
            rule = L.get("rule") or {}
            self.show_when(objs, rows, lambda r, _r=rule: rule_on(_r, r),
                           rec)
            out += objs
        self.layered = getattr(self, "layered", 0) + 1
        return out

    def build_box(self, plan, root, tag, rows):
        """A box and its lid, turned up about its hinge by the trace's
        display rows (swing 0 to 100).  The root is the Manim box's
        center, which rises as the lid stands up: the body is keyed to
        stay where Manim draws it."""
        m = plan.rec.get("model") or {}
        W, H = float(m.get("width", 0.5)), float(m.get("height", 0.3))
        L = float(m.get("lid", 0.06))
        D = 0.45 * W
        col = m.get("colors") or {}
        body_m = self.mat("box " + col.get("body", "#a0783c"),
                          hex_rgba(col.get("body", "#a0783c")),
                          roughness=0.6)
        lid_m = self.mat("box lid " + col.get("lid", "#8a6432"),
                         hex_rgba(col.get("lid", "#8a6432")), roughness=0.6)
        pivot = self.bpy.data.objects.new(tag + ".body", None)
        pivot.empty_display_size = 0.05
        self.col.objects.link(pivot)
        pivot.parent = root
        body = self.obj(tag + ".box", _box_mesh(self.bpy, tag + ".box", W,
                                                D, H), pivot, body_m)
        hinge = self.bpy.data.objects.new(tag + ".hinge", None)
        hinge.empty_display_size = 0.03
        self.col.objects.link(hinge)
        hinge.parent = pivot
        hinge.location = (-W / 2, 0, H / 2)
        lid = self.obj(tag + ".lid", _box_mesh(
            self.bpy, tag + ".lid", W, D, L, (W / 2, 0, L / 2)), hinge,
            lid_m)

        def t_of(r):
            v = r.get("swing")
            return min(1.0, max(0.0, float(v) / 100.0)) if isinstance(
                v, (int, float)) else (1.0 if r.get("screen") == "open"
                                       else 0.0)

        def center(t):
            P = [(-W / 2, -H / 2), (W / 2, H / 2)] + self.box_lid(W, H, L,
                                                                   t)
            xs, ys = [p[0] for p in P], [p[1] for p in P]
            return (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
        t0 = t_of(rows[0][1]) if rows else 0.0
        c0 = center(t0)
        pivot.location = (-c0[0], 0, -c0[1])
        hinge.rotation_euler = (0, -math.radians(90.0 * t0), 0)
        self.key_rows(hinge, "rotation_euler", 1, rows,
                      lambda r: -math.radians(90.0 * t_of(r)))
        self.key_rows(pivot, "location", 0, rows, lambda r: -center(
            t_of(r))[0])
        self.key_rows(pivot, "location", 2, rows, lambda r: -center(
            t_of(r))[1])
        return [body, lid]

    def build_book(self, plan, root, tag, rows):
        """A book seen from the front: closed, its cover; open, two
        pages, the right one turned out from the spine so that it shows
        as wide as Manim draws it (swing 0 to 100)."""
        m = plan.rec.get("model") or {}
        W, H = float(m.get("width", 0.22)), float(m.get("height", 0.30))
        Tk = float(m.get("thick", 0.04))
        col = m.get("colors") or {}
        cover_m = self.mat("book " + col.get("cover", "#2f5d8a"),
                           hex_rgba(col.get("cover", "#2f5d8a")),
                           roughness=0.5)
        page_m = self.mat("book page " + col.get("page", "#efe6cc"),
                          hex_rgba(col.get("page", "#efe6cc")),
                          roughness=0.8)
        pivot = self.bpy.data.objects.new(tag + ".body", None)
        pivot.empty_display_size = 0.05
        self.col.objects.link(pivot)
        pivot.parent = root
        cover = self.obj(tag + ".cover", _box_mesh(
            self.bpy, tag + ".cover", W, Tk, H), pivot, cover_m)
        left = self.obj(tag + ".page_l", _box_mesh(
            self.bpy, tag + ".page_l", W, Tk / 2, H), pivot, page_m)
        spine = self.bpy.data.objects.new(tag + ".spine", None)
        spine.empty_display_size = 0.03
        self.col.objects.link(spine)
        spine.parent = pivot
        spine.location = (W / 2, 0, 0)
        right = self.obj(tag + ".page_r", _box_mesh(
            self.bpy, tag + ".page_r", W, Tk / 2, H, (W / 2, 0, 0)), spine,
            page_m)

        def t_of(r):
            v = r.get("swing")
            return min(1.0, max(0.0, float(v) / 100.0)) if isinstance(
                v, (int, float)) else (1.0 if r.get("screen") == "open"
                                       else 0.0)
        t0 = t_of(rows[0][1]) if rows else 0.0
        pivot.location = (-W * t0 / 2, 0, 0)
        spine.rotation_euler = (0, 0, -math.acos(min(1.0, max(0.0, t0))))
        self.key_rows(pivot, "location", 0, rows,
                      lambda r: -W * t_of(r) / 2)
        self.key_rows(spine, "rotation_euler", 2, rows,
                      lambda r: -math.acos(min(1.0, max(0.0, t_of(r)))))
        if rows:
            self.show_when([left, right], rows, lambda r: t_of(r) > 0,
                           plan.rec)
            self.show_when([cover], rows, lambda r: t_of(r) <= 0,
                           plan.rec)
        else:
            self.visibility([cover], plan.rec)
            key_visibility([left, right], [(0.0, False)], self.opt.fps)
        return [cover, left, right]

    def build_swing_door(self, plan, root, tag, rows, fill, stroke):
        """A door that opens (an item with a state, machine "openable"):
        its panel turns toward the camera about its hinge, the left
        edge, so that it shows as narrow as Manim draws it (swing 0 to
        100: k = 1 - 0.72 swing, cos(turn) = k), and the dark doorway
        shows behind it."""
        W, H = plan.w, plan.h
        panel_m = self.mat("door " + fill, _mix(fill, stroke, 0.25),
                           roughness=0.55)
        frame_m = self.mat("door frame " + stroke, hex_rgba(stroke),
                           roughness=0.4, metallic=0.2)
        knob_m = self.mat("door handle", hex_rgba("#cccccc"),
                          roughness=0.25, metallic=0.8)
        dark_m = self.mat("doorway", hex_rgba("#0d1218"), roughness=0.9)
        hinge = self.bpy.data.objects.new(tag + ".hinge", None)
        hinge.empty_display_size = 0.05
        self.col.objects.link(hinge)
        hinge.parent = root
        hinge.location = (-W / 2, 0, 0)
        out = [self.obj(tag + ".panel", _box_mesh(
            self.bpy, tag + ".panel", W - 0.02, 0.06, H - 0.01,
            (W / 2, 0, -0.005)), hinge, panel_m)]
        for zc, hh in ((-H * 0.22, H * 0.38), (H * 0.24, H * 0.38)):
            out.append(self.obj(tag + ".inset", _box_mesh(
                self.bpy, tag + ".inset", W * 0.7, 0.02, hh,
                (W / 2, -0.035, zc)), hinge, frame_m))
        hz = -H / 2 + H * 0.45
        out.append(self.obj(tag + ".handle", _cyl_mesh(
            self.bpy, tag + ".handle", 0.025, hz - 0.12, hz + 0.12,
            W - 0.15, -0.07), hinge, knob_m))
        f = 0.08
        for sx in (-1, 1):
            out.append(self.obj(tag + ".jamb", _box_mesh(
                self.bpy, tag + ".jamb", f, 0.16, H + f,
                (sx * (W / 2 + f / 2), 0, f / 2)), root, frame_m))
        out.append(self.obj(tag + ".header", _box_mesh(
            self.bpy, tag + ".header", W + 2 * f, 0.16, f,
            (0, 0, H / 2 + f / 2)), root, frame_m))
        way = self.obj(tag + ".doorway", _box_mesh(
            self.bpy, tag + ".doorway", W, 0.02, H, (0, 0.08, 0)), root,
            dark_m)
        out.append(way)

        def turn(r):
            v = r.get("swing")
            t = min(1.0, max(0.0, float(v) / 100.0)) if isinstance(
                v, (int, float)) else (1.0 if r.get("screen") == "open"
                                       else 0.0)
            return -math.acos(min(1.0, max(0.0, 1.0 - 0.72 * t)))
        hinge.rotation_euler = (0, 0, turn(rows[0][1]) if rows else 0.0)
        self.key_rows(hinge, "rotation_euler", 2, rows, turn)
        return out

    def build_sockets(self, plan, root, tag):
        """Empties on the sockets of a prop's description (Phase C4a,
        library/props/), where they are on its box as built; named
        "socket.<prop>.<socket>", children of the prop's root."""
        _plib = pam_module("props_library")
        ptype = plan.type
        if _plib.describe(ptype) is None:
            return []
        box = plan.rec.get("initial") or [0, 0, plan.w, plan.h]
        out = []
        for name in (_plib.describe(ptype).get("sockets") or {}):
            fx, fy = _plib.fraction(ptype, name)
            e = self.bpy.data.objects.new(
                f"socket.{plan.rec['name']}.{name}", None)
            e.empty_display_size = 0.02
            self.col.objects.link(e)
            e.parent = root
            e.location = (fx * box[2], -0.01, fy * box[3])
            e["pam_socket"] = name
            out.append(e)
        return out

    def build_chair(self, plan, root, tag):
        rec, m = plan.rec, plan.meta
        stroke = rec["colors"].get("stroke") or "#5588aa"
        fill = rec["colors"].get("fill") or "#1a2a3a"
        seat_m = self.mat("chair " + fill + stroke, _mix(fill, stroke, 0.45),
                          roughness=0.5)
        leg_m = self.mat("desk leg " + stroke, hex_rgba(stroke), roughness=0.4,
                         metallic=0.3)
        x0 = m.get("x", plan.cx) - plan.cx
        bot = m.get("y", plan.cy - plan.h / 2) - plan.cy
        seat = bot + 0.55
        D = plan.dsize
        out = [self.obj(tag + ".seat", _box_mesh(self.bpy, tag + ".seat",
                        0.7, D, 0.06, (x0, 0, seat)), root, seat_m),
               self.obj(tag + ".back", _box_mesh(self.bpy, tag + ".back",
                        0.06, D, 0.62, (x0 - 0.32, 0, seat + 0.34)), root,
                        seat_m)]
        for sx in (-1, 1):
            for sy in (-1, 1):
                out.append(self.obj(tag + ".leg", _cyl_mesh(
                    self.bpy, tag + ".leg", 0.025, bot, seat,
                    x0 + sx * 0.29, sy * (D / 2 - 0.05)), root, leg_m))
        return out

    def build_phone(self, plan, root, tag):
        rec = plan.rec
        body = (plan.spec.get("color") or rec["colors"].get("stroke")
                or "#223344")
        W, H, Tk = plan.w, plan.h, plan.thick
        body_m = self.mat("phone " + body, hex_rgba(body), roughness=0.3,
                          metallic=0.6)
        scr_m = self.mat("phone screen", hex_rgba("#0a1a2a"), roughness=0.15,
                         emission=hex_rgba("#1af0c4"), strength=0.25)
        out = [self.obj(tag + ".body", _box_mesh(self.bpy, tag + ".body",
                        W, Tk, H), root, body_m)]
        bev = out[0].modifiers.new("round", "BEVEL")
        bev.width = min(W, H) * 0.08
        bev.segments = 3
        out.append(self.obj(tag + ".screen", _box_mesh(
            self.bpy, tag + ".screen", W * 0.82, 0.004, H * 0.80,
            (0, -Tk / 2 - 0.002, H * 0.03)), root, scr_m))
        cam_m = self.mat("phone camera", hex_rgba("#333333"), roughness=0.2)
        out.append(self.obj(tag + ".cam", _cyl_mesh(
            self.bpy, tag + ".cam", W * 0.06, -0.006, 0.006, 0, 0), root,
            cam_m))
        out[-1].rotation_euler = (math.pi / 2, 0, 0)
        out[-1].location = (0, -Tk / 2 - 0.004, H / 2 - H * 0.07)
        return out

    def build_knife_handle(self, plan, root, tag):
        """A wooden grip lying along x (angle 0), about its center."""
        m = plan.rec.get("model") or {}
        L, W = m.get("length", plan.w), m.get("width", plan.h)
        wood = plan.rec["colors"].get("fill") or "#6b4423"
        ob = self.obj(tag + ".grip", _box_mesh(self.bpy, tag + ".grip",
                      L, HANDLE_THICK, W), root,
                      self.mat("knife wood " + wood, hex_rgba(wood),
                               roughness=0.7))
        bev = ob.modifiers.new("round", "BEVEL")
        bev.width = min(W, HANDLE_THICK) * 0.3
        bev.segments = 3
        return [ob]

    def build_knife_blade(self, plan, root, tag):
        """A flat steel blade whose point is at +x (angle 0)."""
        m = plan.rec.get("model") or {}
        pts = blade_outline(m.get("length", plan.w), m.get("width", plan.h))
        n, y = len(pts), BLADE_THICK / 2
        verts = [(x, -y, z) for x, z in pts] + [(x, y, z) for x, z in pts]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        me = self.bpy.data.meshes.new(tag + ".steel")
        me.from_pydata(verts, [], faces)
        me.update()
        steel = plan.rec["colors"].get("fill") or "#9aa0a6"
        return [self.obj(tag + ".steel", me, root,
                         self.mat("knife steel " + steel, hex_rgba(steel),
                                  roughness=0.25, metallic=0.9))]

    def build_band(self, plan, tag):
        """A garment's band (Phase C2b): a sleeve, a trouser leg or a
        strap, built as a rope piece is (a curve through its traced
        center line, keyed frame by frame), thick enough to cover the
        limb it is worn on: a little more than the wearer's limb radius
        (a strap: its own width)."""
        rec = plan.rec
        m = rec.get("model") or {}
        width = float(m.get("width", 0.05))
        wearer = next((a.get("to") for _, a in rec.get("attachments") or ()
                       if a.get("mode") == "worn" and a.get("kind")
                       == "character"), None)
        if wearer in (self.T.get("cast") or {}) and m.get("garment") in (
                "sleeves", "trousers"):
            sf = figure_scale(self.T, wearer)
            width = max(width, 2.0 * BAND_OVER_LIMB * LIMB_R * sf)
        return self.build_rope_piece(plan, tag, width=width,
                                     color=(m.get("colors") or {}).get(
                                         "fill"))

    def build_hull(self, plan, tag):
        """A garment's region hull (Phase C3a): a shirt, a robe, a
        jacket.  Its traced outline, keyed corner by corner on every
        frame of its "shape" runs (as a rope's points are), filled and
        given a little thickness: a flat curve object in the figures'
        plane, extruded to a slab round the wearer's chest (deeper for
        an outer garment over an inner one).  It is not parented to the
        prop's root: its corners already say where it is.  Nothing is
        solved."""
        bpy = self.bpy
        rec = plan.rec
        rows = rope_keys(rec, int(self.T.get("fps", 15)))
        if not rows:
            return []
        m = rec.get("model") or {}
        col = dict(m.get("colors") or {})
        fill = col.get("fill") or "#c8b48a"
        wearer = next((a.get("to") for _, a in rec.get("attachments") or ()
                       if a.get("mode") == "worn" and a.get("kind")
                       == "character"), None)
        sf = figure_scale(self.T, wearer) \
            if wearer in (self.T.get("cast") or {}) else 1.0
        # inner and outer: the order of the wearer's hulls in the trace
        layer = 0
        for o in self.T.get("prop_objects") or ():
            if o is rec:
                break
            om = o.get("model") or {}
            if om.get("kind") == "garment_hull" and any(
                    a.get("to") == wearer and a.get("mode") == "worn"
                    for _, a in o.get("attachments") or ()):
                layer += 1
        depth = (CHEST_DEPTH / 2 + HULL_OVER_CHEST
                 + HULL_LAYER * layer) * sf if wearer else HULL_THIN
        # (Phase C7b) a cape or coattails: a thin sheet behind the
        # wearer (the camera is at -y), not a slab round the chest
        behind = bool(wearer) and m.get("slot") == "cape_tail"
        back_y = (CHEST_DEPTH / 2 + HULL_OVER_CHEST + HULL_LAYER
                  * (layer + 1) + HULL_THIN) * sf if behind else 0.0
        if behind:
            depth = HULL_THIN * sf
        n = len(rows[0][1])
        cu = bpy.data.curves.new(tag + ".hull", "CURVE")
        cu.dimensions = "2D"
        cu.fill_mode = "BOTH"
        cu.extrude = depth
        cu.resolution_u = 1
        sp = cu.splines.new("POLY")
        sp.points.add(n - 1)
        sp.use_cyclic_u = True
        mat = self.mat("hull " + fill, hex_rgba(fill), roughness=0.9)
        ob = self.obj(tag + ".hull", cu, None, mat)
        # the curve's plane (x, y) is the figures' plane (x, z)
        ob.rotation_euler = (math.pi / 2, 0.0, 0.0)
        ob.location = (0.0, back_y, 0.0)
        fps_t = float(self.T.get("fps", 15))
        frames = np.array([frame_of(f / fps_t, self.opt.fps)
                           for f, _ in rows], float)
        P = np.array([[[float(p[0]), float(p[1])] for p in pts]
                      for _, pts in rows], float)
        for i, q in enumerate(sp.points):
            q.co = (P[0, i, 0], P[0, i, 1], 0.0, 1.0)
        _enum_ids(bpy)
        spec = [("LINEAR", "AUTO")] * len(rows)
        for i in range(n):
            path = f"splines[0].points[{i}].co"
            for k in range(2):
                fc = _fcurve(cu, path, k)
                write_fcurve(bpy, fc, frames, P[:, i, k], spec)
        return [ob]

    def build_rope_piece(self, plan, tag, width=None, color=None):
        """One piece of a rope as a curve object: a Bezier spline
        through the piece's control points, with smooth handles
        (``smooth_handles``), given thickness by a bevel.  Its points
        and handles are keyed on every frame of the trace's "shape"
        runs, in world coordinates, so it is not parented to the
        prop's root: the points already say where it is.  Nothing is
        solved."""
        bpy = self.bpy
        rec = plan.rec
        rows = rope_keys(rec, int(self.T.get("fps", 15)))
        if not rows:
            return []
        m = rec.get("model") or {}
        col = dict(m.get("colors") or {})
        if color:
            col["rope"] = color
        n = len(rows[0][1])
        width = float(width or m.get("width", 0.024))
        cu = bpy.data.curves.new(tag + ".rope", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = width / 2
        cu.bevel_resolution = 2
        cu.resolution_u = 6
        if hasattr(cu, "use_fill_caps"):
            cu.use_fill_caps = True
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(n - 1)
        for bp in sp.bezier_points:
            bp.handle_left_type = "FREE"
            bp.handle_right_type = "FREE"
        mat = self.mat("rope " + col.get("rope", "#c9a46a"),
                       hex_rgba(col.get("rope", "#c9a46a")), roughness=0.85)
        ob = self.obj(tag + ".rope", cu, None, mat)
        sched = floor_schedule(self.T) or []
        fps_t = float(self.T.get("fps", 15))

        def xyz(p, f):
            fz = _floor_at(sched, f / fps_t) if sched else None
            z = float(p[1])
            if fz is not None and self.opt.floor_lift:
                z = max(z, fz + width / 2)
            return (float(p[0]), rope_front(self.T, rec, f / fps_t), z)

        frames = np.array([frame_of(f / fps_t, self.opt.fps)
                           for f, _ in rows], float)
        P = np.array([[xyz(p, f) for p in pts] for f, pts in rows], float)
        HL, HR = zip(*(smooth_handles(p) for p in P))
        HL, HR = np.array(HL), np.array(HR)
        for i, bp in enumerate(sp.bezier_points):
            bp.co, bp.handle_left, bp.handle_right = P[0, i], HL[0, i], \
                HR[0, i]
        _enum_ids(bpy)
        spec = [("LINEAR", "AUTO")] * len(rows)
        for i in range(n):
            for prop, V in (("co", P), ("handle_left", HL),
                            ("handle_right", HR)):
                path = f"splines[0].bezier_points[{i}].{prop}"
                for k in range(3):
                    fc = _fcurve(cu, path, k)
                    write_fcurve(bpy, fc, frames, V[:, i, k], spec)
        return [ob]

    def turn_keys(self, plan):
        """Keys for a turned prop's pivot: columns angle (degrees) and
        the shift (x, z) that keeps the turned model's bounding-box
        center on the root, where Manim had it."""
        rec = plan.rec
        rows = rec.get("angles") or []
        if not rows:
            return None
        m = rec.get("model") or {}
        pts = blade_outline(m.get("length", plan.w),
                            m.get("width", plan.h)) \
            if plan.kind == "knife_blade" else None
        if m.get("outline"):
            # a cup or a jug (Phase C4a): its outline about its box's
            # center, as built (pam/props_household._hull)
            pts = [tuple(p) for p in m["outline"]]

        hat = hat_outline(rec)
        if hat is not None:
            # (Phase C4b2) a hat: its own outline, mirrored as it is
            # drawn at the time
            pts = hat

        def vec(a, t=0.0):
            p = pts
            if hat is not None and mirror_at(rec, t) < 0:
                p = [(-x, y) for x, y in pts]
            sx, sz = box_center_shift(p, a) if p else (0.0, 0.0)
            return [a, -sx, -sz]

        ev = [(0.0, vec(rows[0]["from"]))]
        for r in rows:
            if r["t1"] <= r["t0"]:
                ev.append((r["t0"], vec(r["from"], r["t0"] - 1e-4)))
                ev.append((r["t0"], vec(r["to"], r["t0"])))
                continue
            rate = self.rates.get(r["rate"]) or self.rates["linear"]
            ts = _inner_times(r["t0"], r["t1"], self.opt.fps)
            tt = np.concatenate([[r["t0"]], ts, [r["t1"]]])
            al = rate((tt - r["t0"]) / (r["t1"] - r["t0"]))
            for t, x in zip(tt, al):
                ev.append((float(t), vec(r["from"] + float(x)
                                         * (r["to"] - r["from"]), float(t))))
        if hat is not None and rec.get("mirrors"):
            # (Phase C4b2) a hat mirrored while it is turned: its shift
            # changes then (unless a turn that takes no time is keyed
            # there already)
            steps = {round(r["t0"], 6) for r in rows if r["t1"] <= r["t0"]}
            for tm, _ in rec["mirrors"]:
                if round(tm, 6) in steps or tm <= 0.0:
                    continue
                ev.append((tm, vec(angle_at(rec, tm - 1e-6), tm - 1e-4)))
                ev.append((tm, vec(angle_at(rec, tm), tm)))
        keys = KeyList(self.opt.fps)
        for t, v in sorted(ev, key=lambda e: e[0]):     # (stable)
            keys.add(t, v)
        return keys

    # ── a phone's display (stateful phones only) ───────────────────────
    def text(self, name, body, parent, loc, max_w, max_h, mat):
        """A flat line of text facing the camera, scaled to fit."""
        bpy = self.bpy
        if self.font is None:
            self.font = _font(bpy) or False
        cu = bpy.data.curves.new(name, "FONT")
        if self.font:
            cu.font = self.font
        cu.body = body
        cu.align_x = "CENTER"
        cu.align_y = "CENTER"
        cu.size = 1.0
        ob = self.obj(name, cu, parent, mat)
        bpy.context.view_layer.update()
        dx, dy = max(ob.dimensions.x, 1e-6), max(ob.dimensions.y, 1e-6)
        k = min(max_w / dx, max_h / dy)
        ob.scale = (k, k, k)
        ob.rotation_euler = (math.pi / 2, 0, 0)
        ob.location = loc
        return ob

    def display_rows(self, rec):
        """[(t, row)] of what a prop's display shows, from the trace's
        "prop_states"; empty for a prop without a display."""
        fps = float(self.T.get("fps", 15))
        for ps in self.T.get("prop_states") or ():
            if ps.get("object") == rec["id"]:
                return [(f / fps, row) for f, row in ps.get("display") or ()]
        return []

    def show_when(self, objs, rows, test, rec):
        """Key *objs* visible while the display row passes *test* and
        the prop itself is visible."""
        vis = [(t, bool(on)) for t, on, _ in rec.get("visibility", [])]

        def prop_on(t):
            cur = False
            for tv, on in vis:
                if tv <= t + 1e-6:
                    cur = on
            return cur

        def row_on(t):
            cur = False
            for tr, row in rows:
                if tr <= t + 1e-6:
                    cur = bool(test(row))
            return cur

        times = sorted({0.0} | {t for t, _ in vis} | {t for t, _ in rows})
        seq, last = [], None
        for t in times:
            on = prop_on(t) and row_on(t)
            if on != last:
                seq.append((t, on))
                last = on
        key_visibility(objs, seq, self.opt.fps)

    def build_phone_display(self, plan, root, tag, rows):
        """The screens of a stateful phone: a lit screen, the red LIVE
        button (recording), and the LIVE badge, the viewer count and
        the comment (live).  One text object per value shown."""
        rec = plan.rec
        W, H, Tk = plan.w, plan.h, plan.thick
        front = -Tk / 2 - 0.006
        k = W / 0.22
        white = self.mat("phone text", hex_rgba("#ffffff"), roughness=0.4,
                         emission=hex_rgba("#ffffff"), strength=1.0)
        red = self.mat("phone red", hex_rgba("#e02020"), roughness=0.4,
                       emission=hex_rgba("#e02020"), strength=0.8)
        amber = self.mat("phone comment", hex_rgba("#ffe08a"),
                         roughness=0.4, emission=hex_rgba("#ffe08a"),
                         strength=1.0)
        lit = self.mat("phone screen lit", hex_rgba("#12404a"),
                       roughness=0.15, emission=hex_rgba("#1af0c4"),
                       strength=0.6)
        made = []
        on = self.obj(tag + ".screen_on", _box_mesh(
            self.bpy, tag + ".screen_on", W * 0.82, 0.004, H * 0.80,
            (0, -Tk / 2 - 0.003, H * 0.03)), root, lit)
        self.show_when([on], rows, lambda r: r.get("screen") in (
            "record_button", "live"), rec)
        made.append(on)
        # recording: the big red button
        button = self.obj(tag + ".live_button", _cyl_mesh(
            self.bpy, tag + ".live_button", 0.050 * k, -0.003, 0.003, 0, 0),
            root, red)
        button.rotation_euler = (math.pi / 2, 0, 0)
        button.location = (0, front, -0.26 * H)
        label = self.text(tag + ".live_button_text", "LIVE", root,
                          (0, front - 0.004, -0.26 * H), 0.070 * k,
                          0.030 * k, white)
        self.show_when([button, label], rows,
                       lambda r: r.get("screen") == "record_button", rec)
        made += [button, label]
        # live: badge, viewer count, comment
        badge = self.obj(tag + ".live_badge", _box_mesh(
            self.bpy, tag + ".live_badge", 0.105 * k, 0.004, 0.042 * k,
            (0, front, 0.27 * H)), root, red)
        btext = self.text(tag + ".live_badge_text", "LIVE", root,
                          (0, front - 0.004, 0.27 * H), 0.075 * k,
                          0.026 * k, white)
        self.show_when([badge, btext], rows,
                       lambda r: r.get("screen") == "live", rec)
        made += [badge, btext]
        live = [r for _, r in rows if r.get("screen") == "live"]
        for n in sorted({int(r.get("viewers") or 0) for r in live}):
            ob = self.text(f"{tag}.viewers.{n}", f"{n:,}", root,
                           (0, front, 0.08 * H), 0.150 * k, 0.050 * k,
                           white)
            self.show_when([ob], rows, lambda r, n=n: (
                r.get("screen") == "live"
                and int(r.get("viewers") or 0) == n), rec)
            made.append(ob)
        for i, text in enumerate(sorted({r["comment"] for r in live
                                         if r.get("comment")})):
            lines, cur = [], ""
            for word in text.split():
                if cur and len(cur) + 1 + len(word) > 10:
                    lines.append(cur)
                    cur = word
                else:
                    cur = (cur + " " + word).strip()
            lines.append(cur)
            ob = self.text(f"{tag}.comment.{i}", "\n".join(lines[:4]),
                           root, (0, front, -0.20 * H), 0.150 * k,
                           0.090 * k, amber)
            self.show_when([ob], rows, lambda r, text=text: (
                r.get("screen") == "live" and r.get("comment") == text),
                rec)
            made.append(ob)
        return made

    # ── a scroll (text-bearing; trace "prop_states" ... "text") ─────────
    def text_rows(self, rec):
        """[(t, row)] of what a text-bearing prop shows, from the
        trace's "prop_states"; a row is {"state", "lines"} (see
        pam/prop_states.text_row)."""
        fps = float(self.T.get("fps", 15))
        for ps in self.T.get("prop_states") or ():
            if ps.get("object") == rec["id"]:
                return [(f / fps, row) for f, row in ps.get("text") or ()]
        return []

    def build_scroll(self, plan, root, tag, rows):
        """A scroll from its model (props_carried.SCROLL): rolled, open
        (unrolled or edited), or trailing, each shown in its state; and
        its text, set in the same columns as in Manim, written letter
        by letter and crossed out as the trace has it.  The origin is
        the grip, where the trace puts the prop."""
        bpy = self.bpy
        m = plan.rec.get("model") or {}
        col = m.get("colors") or {}
        W, H = m.get("width", 0.70), m.get("height", 0.34)
        rod, over = m.get("rod", 0.026), m.get("rod_over", 0.05)
        knob = m.get("knob", 0.022)
        thick = 0.006
        wood = self.mat("scroll wood", hex_rgba(col.get("wood", "#7a4e2a")),
                        roughness=0.6)
        knb = self.mat("scroll knob", hex_rgba(col.get("knob", "#5c3a1e")),
                       roughness=0.5)
        sheet = self.mat("scroll sheet", hex_rgba(col.get("sheet",
                                                          "#efe2bf")),
                         roughness=0.8)
        roll_m = self.mat("scroll roll", hex_rgba(col.get("roll",
                                                          "#e2d1a4")),
                          roughness=0.8)
        tie = self.mat("scroll tie", hex_rgba(col.get("tie", "#9c2a22")),
                       roughness=0.6)
        ink = self.mat("scroll ink", hex_rgba(col.get("ink", "#2b1d12")),
                       roughness=0.9)

        def roller(name, x, z=0.0):
            out = [self.obj(name, _cyl_mesh(bpy, name, rod / 2,
                                            z - H / 2 - over,
                                            z + H / 2 + over, x, 0), root,
                            wood)]
            for sgn in (-1, 1):
                zc = z + sgn * (H / 2 + over)
                out.append(self.obj(name + ".knob", _cyl_mesh(
                    bpy, name + ".knob", knob, zc - knob, zc + knob, x, 0),
                    root, knb))
            return out

        def wave(x):
            u = x - W
            if u <= 0:
                return 0.0
            lam = m.get("wavelength", 0.5)
            return m.get("wave", 0.05) * min(1.0, u / lam) * \
                math.sin(2 * math.pi * u / lam)

        def is_open(r):
            return r.get("state") in ("unrolled", "edited", "trailing")

        made = []
        # rolled
        L, D = m.get("roll_len", 0.34), m.get("roll_dia", 0.075)
        rolled = [self.obj(tag + ".roll", _cyl_mesh(
            bpy, tag + ".roll", D / 2, -L / 2, L / 2, 0, 0), root, roll_m),
            self.obj(tag + ".tie", _cyl_mesh(
                bpy, tag + ".tie", D / 2 * 1.04, -0.009, 0.009, 0, 0), root,
                tie),
            self.obj(tag + ".rod", _cyl_mesh(
                bpy, tag + ".rod", rod / 3, -L / 2 - over, L / 2 + over, 0,
                0), root, wood)]
        for sgn in (-1, 1):
            zc = sgn * (L / 2 + over)
            rolled.append(self.obj(tag + ".roll_knob", _cyl_mesh(
                bpy, tag + ".roll_knob", knob, zc - knob, zc + knob, 0, 0),
                root, knb))
        self.show_when(rolled, rows, lambda r: r.get("state") == "rolled",
                       plan.rec)
        made += rolled
        # open: the sheet between two rollers
        opened = [self.obj(tag + ".sheet", _box_mesh(
            bpy, tag + ".sheet", W - rod, thick, H, (W / 2, 0, 0)), root,
            sheet)]
        opened += roller(tag + ".roller_near", 0.0)
        opened += roller(tag + ".roller_far", W)
        self.show_when(opened, rows, lambda r: r.get("state") in (
            "unrolled", "edited"), plan.rec)
        made += opened
        # trailing: the ribbon, flat under the text and waving beyond
        Lr = m.get("ribbon", 1.30)
        xs = [rod / 2 + i * 0.02 for i in range(int((Lr - rod / 2) / 0.02))]
        xs.append(Lr)
        verts, faces = [], []
        for x in xs:
            for z in (-H / 2, H / 2):
                for y in (-thick / 2, thick / 2):
                    verts.append((x, y, z + wave(x)))
        for i in range(len(xs) - 1):
            a, b = 4 * i, 4 * (i + 1)
            faces += [(a, b, b + 2, a + 2), (a + 1, a + 3, b + 3, b + 1),
                      (a, a + 1, b + 1, b), (a + 2, b + 2, b + 3, a + 3)]
        faces += [(0, 2, 3, 1), (4 * (len(xs) - 1), 4 * (len(xs) - 1) + 1,
                                 4 * (len(xs) - 1) + 3,
                                 4 * (len(xs) - 1) + 2)]
        me = bpy.data.meshes.new(tag + ".ribbon")
        me.from_pydata(verts, [], faces)
        me.update()
        trailing = [self.obj(tag + ".ribbon", me, root, sheet)]
        trailing += roller(tag + ".ribbon_near", 0.0)
        trailing += roller(tag + ".ribbon_far", Lr, wave(Lr))
        self.show_when(trailing, rows, lambda r: r.get("state") ==
                       "trailing", plan.rec)
        made += trailing
        made += self.build_scroll_text(plan, root, tag, rows, m, ink,
                                       is_open, thick)
        return made

    def build_scroll_text(self, plan, root, tag, rows, m, ink, is_open,
                          thick):
        """The scroll's text: one text object for every run (and every
        stage of writing it) the trace shows, and one bar for every
        line through struck text, scaled as far as it has been drawn."""
        bpy = self.bpy
        if self.font is None:
            self.font = _font(bpy) or False
        adv, _ = _font_metrics(bpy, self.font or None)
        rows_n, cw0 = int(m.get("rows", 7)), m.get("cell_w", 0.0143)
        x0, b0, lh = m.get("text_x", 0.05), m.get("baseline0", 0.1),\
            m.get("line_h", 0.034)
        cols = m.get("cols", 42)
        front = -thick / 2 - 0.002
        texts, bars = {}, {}

        def layout(runs):
            width = max([r["at"] + len(r["text"]) for r in runs] + [0])
            return min(1.0, cols / width) if width else 1.0

        for _, row in rows:
            for j, runs in enumerate((row.get("lines") or [])[-rows_n:]):
                f = layout(runs)
                for r in runs:
                    n = r.get("shown", len(r["text"]))
                    body = r["text"][:n].rstrip()
                    if body.strip():
                        texts.setdefault((j, r["at"], body, f), None)
                    if r.get("struck") is not None:
                        bars.setdefault((j, r["at"], len(r["text"]), f),
                                        None)
        made = []
        for key in sorted(texts, key=str):
            j, at, body, f = key
            cw = cw0 * f
            name = f"{tag}.text.{len(made)}"
            cu = bpy.data.curves.new(name, "FONT")
            if self.font:
                cu.font = self.font
            # leading spaces keep their columns
            cu.body = body
            cu.align_x = "LEFT"
            cu.align_y = "BOTTOM_BASELINE"
            cu.size = cw / adv
            ob = self.obj(name, cu, root, ink)
            ob.rotation_euler = (math.pi / 2, 0, 0)
            ob.location = (x0 + at * cw, front, b0 - j * lh)

            def test(row, key=key):
                if not is_open(row):
                    return False
                lines = (row.get("lines") or [])[-rows_n:]
                if key[0] >= len(lines):
                    return False
                runs = lines[key[0]]
                if layout(runs) != key[3]:
                    return False
                return any(r["at"] == key[1] and r["text"][:r.get(
                    "shown", len(r["text"]))].rstrip() == key[2]
                    for r in runs)

            self.show_when([ob], rows, test, plan.rec)
            texts[key] = ob
            made.append(ob)
        fps = self.opt.fps
        for key in sorted(bars, key=str):
            j, at, n, f = key
            cw = cw0 * f
            name = f"{tag}.strike.{len(made)}"
            ob = self.obj(name, _box_mesh(bpy, name, n * cw, 0.001,
                                          0.08 * cw, (n * cw / 2, 0, 0)),
                          root, ink)
            ob.location = (x0 + at * cw, front - 0.001,
                           b0 - j * lh + m.get("strike_y", 0.55) * cw)

            def frac(row, key=key):
                if not is_open(row):
                    return 0.0
                lines = (row.get("lines") or [])[-rows_n:]
                if key[0] >= len(lines) or layout(lines[key[0]]) != key[3]:
                    return 0.0
                for r in lines[key[0]]:
                    if r["at"] == key[1] and len(r["text"]) == key[2] \
                            and r.get("struck") is not None:
                        return float(r.get("strike") or 0.0)
                return 0.0

            self.show_when([ob], rows, lambda r, frac=frac: frac(r) > 0,
                           plan.rec)
            last = None
            for t, row in rows:
                a = max(frac(row), 1e-3)
                if a != last:
                    ob.scale = (a, 1.0, 1.0)
                    ob.keyframe_insert("scale", frame=frame_of(t, fps))
                    last = a
            if ob.animation_data and ob.animation_data.action:
                for fc in _id_fcurves(ob):
                    if fc.data_path == "scale":
                        for kp in fc.keyframe_points:
                            kp.interpolation = "CONSTANT"
            made.append(ob)
        return made

    def build_contacts(self, plans, roots):
        """An empty on the prop for every hand held on one (constraint
        type joint_to_prop): "contact.<id>", at the held point."""
        out = {}
        for c in self.T.get("constraints") or ():
            if c.get("type") != "joint_to_prop" or c.get("f1") is None:
                continue
            ref, off = contact_target(self.T, plans, c, self.rates)
            if ref is None or id(ref) not in roots:
                continue
            mk = self.bpy.data.objects.new(f"contact.{c['id']}", None)
            mk.empty_display_size = 0.05
            self.col.objects.link(mk)
            mk.parent = roots[id(ref)]
            # in the prop's own plane; the picture plane is x-z
            mk.location = (off[0], 0.0, off[1])
            out[c["id"]] = ref.rec["name"]
        return out

    def build_governor(self, plan, root, tag):
        """Gold dodecahedron with accent edges; returns (parts, spin
        empty, scale empty, face material)."""
        g = plan.rec.get("governor") or {}
        gold = g.get("gold") or plan.spec.get("color") or "#e8c547"
        accent = g.get("accent") or plan.spec.get("accent") or "#cc3333"
        r = float(g.get("radius") or 0.42) * 1.15
        pulse = self.bpy.data.objects.new(tag + ".pulse", None)
        self.col.objects.link(pulse)
        pulse.parent = root
        spin = self.bpy.data.objects.new(tag + ".spin", None)
        self.col.objects.link(spin)
        spin.parent = pulse
        face_m = material(self.bpy, f"{tag} faces", hex_rgba(gold),
                          roughness=0.25)
        nt = getattr(face_m, "node_tree", None)
        try:
            b = nt.nodes["Principled BSDF"]
            b.inputs["Metallic"].default_value = 0.7
            ec = _socket(b, "Emission Color", "Emission")
            if ec is not None:
                ec.default_value = hex_rgba(gold)
        except Exception as exc:
            print("governor material:", exc)
        edge_m = self.mat("gov edge " + accent, hex_rgba(accent),
                          roughness=0.3, emission=hex_rgba(accent),
                          strength=0.6)
        me = _dodeca_mesh(self.bpy, tag + ".dodeca", r)
        body = self.obj(tag + ".body", me, spin, face_m)
        body.rotation_euler = (math.radians(31.7), 0, math.radians(12))
        bev = body.modifiers.new("round", "BEVEL")
        bev.width = r * 0.04
        bev.segments = 2
        wire_me = _dodeca_mesh(self.bpy, tag + ".edges", r * 1.01)
        wire = self.obj(tag + ".edges", wire_me, spin, edge_m)
        wire.rotation_euler = body.rotation_euler
        wm = wire.modifiers.new("edges", "WIREFRAME")
        wm.thickness = r * 0.045
        wm.use_replace = True
        return [body, wire], spin, pulse, face_m

    def build_garment(self, plan, root, tag):
        """A garment (Phase C2): a hat or cap, a shoe, a sandal or a
        glove as a simple solid about the center of its bounding box
        (as Manim draws it before it is mirrored; the toe or bill toward
        +x); anything else as its extruded outline.  Rigid: it follows
        its socket through the holds, turns with the wearer's head
        (its "angles") and is mirrored with the wearer's facing (its
        "mirrors")."""
        import bmesh
        bpy = self.bpy
        rec = plan.rec
        kind, size = garment_model(rec)
        if kind not in GARMENT_SOLIDS:
            return self.build_cutout(plan, root, tag)
        w, h = (size or [plan.w, plan.h])[:2]
        cols = (rec.get("model") or {}).get("colors") or {}
        fill = cols.get("fill") or rec["colors"].get("fill") or "#5a3b22"
        mat = self.mat("garment " + fill, hex_rgba(fill), roughness=0.6)

        def ellipsoid(name, rx, ry, rz, loc, m):
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10,
                                      radius=1.0)
            for v in bm.verts:
                v.co.x = v.co.x * rx + loc[0]
                v.co.y = v.co.y * ry + loc[1]
                v.co.z = v.co.z * rz + loc[2]
            me = bpy.data.meshes.new(name)
            bm.to_mesh(me)
            bm.free()
            for p in me.polygons:
                p.use_smooth = True
            return self.obj(name, me, root, m)

        out = []
        if kind == "hat":
            out.append(self.obj(tag + ".brim", _cyl_mesh(
                bpy, tag + ".brim", w / 2, -h / 2, -h / 2 + 0.02, 0, 0, 20),
                root, mat))
            out.append(self.obj(tag + ".crown", _cyl_mesh(
                bpy, tag + ".crown", w * 0.28, -h / 2, h / 2, 0, 0, 20),
                root, mat))
        elif kind == "cap":
            d = w / 1.35                    # the dome (the bill sticks out)
            cx = -0.175 * d
            out.append(ellipsoid(tag + ".dome", d / 2, d / 2, h,
                                 (cx, 0, -h / 2), mat))
            out.append(self.obj(tag + ".bill", _box_mesh(
                bpy, tag + ".bill", 0.55 * d, d * 0.6, 0.02,
                (cx + 0.58 * d, 0, -h / 2 + 0.02)), root, mat))
        elif kind == "shoe":
            out.append(ellipsoid(tag + ".shoe", w / 2, w * 0.2, h / 2,
                                 (0, 0, 0), mat))
        elif kind == "sandal":
            out.append(self.obj(tag + ".sole", _box_mesh(
                bpy, tag + ".sole", w, w * 0.32, max(h * 0.35, 0.012),
                (0, 0, -h / 2 + h * 0.175)), root, mat))
            out.append(self.obj(tag + ".strap", _box_mesh(
                bpy, tag + ".strap", w * 0.12, w * 0.36, h * 0.6,
                (-0.05 * w, 0, 0)), root, mat))
        elif kind == "glove":
            out.append(ellipsoid(tag + ".glove", w / 2, w / 2, h / 2,
                                 (0, 0, 0), mat))
        for o in out:
            if hasattr(o, "visible_shadow"):
                o.visible_shadow = True
        return out

    def mirror_keys(self, plan, body, tag):
        """A garment mirrored with its wearer's facing (Phase C2): an
        empty between the model and its parent whose x scale is +1 or
        -1, keyed with constant steps.  A model built from the Manim
        outline is mirrored relative to how it was when the outline was
        captured."""
        rec = plan.rec
        rows = rec.get("mirrors") or []
        if not rows:
            return body
        ref = 1
        if garment_model(rec)[0] not in GARMENT_SOLIDS:
            ref = mirror_at(rec, _visible_from(rec) or 0.0)
        mir = self.bpy.data.objects.new(tag + ".mirror", None)
        mir.empty_display_size = 0.04
        self.col.objects.link(mir)
        mir.parent = body
        keys = KeyList(self.opt.fps)
        keys.add(0.0, [mirror_at(rec, 0.0) * ref], ("CONSTANT", "AUTO"))
        for t, sgn in rows:
            keys.add(t, [int(sgn) * ref], ("CONSTANT", "AUTO"))
        apply_keys(self.bpy, mir, "scale", [(0, 0, lambda v: v)], keys)
        return mir

    def build_cutout(self, plan, root, tag, parts=None, order0=0, total=None):
        """Extrude the Manim outline: filled shapes become thin solids,
        strokes become round tubes; later parts sit closer to the camera
        (Manim draws them on top).  *parts* (default: the prop's
        geometry) may be given, *order0* of *total* in drawing order (a
        layered prop's layers, Phase C4b)."""
        bpy = self.bpy
        # (Milestone 11a) words printed on the prop that fade by
        # themselves (the trace's "print"): their own objects
        words = set()
        if parts is None:
            geo = plan.rec.get("geometry") or {}
            parts = geo.get("parts") or []
            pr = plan.rec.get("print")
            if pr:
                words = set(pr.get("parts") or ())
                if not pr.get("opacity"):
                    # never shown in this scene
                    parts = [dict(p, fill_opacity=0.0, stroke_width=0.0)
                             if i in words else p
                             for i, p in enumerate(parts)]
        out = []
        merge = len(parts) > 24
        groups = {}
        for i, p in enumerate(parts):
            w = ("print",) if i in words else ()
            if p["fill_opacity"] >= 0.2:
                groups.setdefault((("fill", p["fill"]) if merge else
                                   ("fill", i)) + w, []).append((i, p))
            if p["stroke_width"] > 0 and p["stroke_opacity"] >= 0.2:
                groups.setdefault(
                    (("stroke", p["stroke"], p["stroke_width"])
                     if merge else ("stroke", i)) + w, []).append((i, p))
        n = max(total or len(parts), 1)
        for key, items in groups.items():
            kind = key[0]
            cu = bpy.data.curves.new(f"{tag}.{kind}", "CURVE")
            cu.dimensions = "2D" if kind == "fill" else "3D"
            if kind == "fill":
                cu.fill_mode = "BOTH"
                cu.extrude = 0.012
                color = items[0][1]["fill"]
            else:
                cu.bevel_depth = max(items[0][1]["stroke_width"] * 0.005, 0.004)
                cu.bevel_resolution = 2
                if hasattr(cu, "use_fill_caps"):
                    cu.use_fill_caps = True
                color = items[0][1]["stroke"]
            for _, p in items:
                for flat in p["paths"]:
                    self._add_spline(cu, flat, closed_only=(kind == "fill"))
            if not cu.splines:
                bpy.data.curves.remove(cu)
                continue
            order = order0 + min(i for i, _ in items)
            ob = bpy.data.objects.new(
                f"{tag}.print.{kind}" if key[-1] == "print"
                else f"{tag}.{kind}", cu)
            self.col.objects.link(ob)
            ob.parent = root
            ob.rotation_euler = (math.pi / 2, 0, 0)
            ob.location = (0, -0.03 * order / n - (0.004 if kind == "stroke"
                                                   else 0.0), 0)
            cu.materials.append(self.mat("cut " + color, hex_rgba(color),
                                         roughness=0.55))
            out.append(ob)
            if key[-1] == "print":
                self.print_objs.setdefault(plan.rec["id"], []).append(ob)
        return out

    @staticmethod
    def _add_spline(cu, flat, closed_only=False):
        pts = [(flat[k], flat[k + 1]) for k in range(0, len(flat) - 1, 2)]
        nseg = len(pts) // 4
        if nseg == 0:
            return
        segs = [pts[4 * s:4 * s + 4] for s in range(nseg)]
        anchors = [segs[0][0]] + [s[3] for s in segs]
        closed = math.hypot(anchors[0][0] - anchors[-1][0],
                            anchors[0][1] - anchors[-1][1]) < 1e-3
        if closed_only and not closed:
            return
        if closed:
            anchors = anchors[:-1]
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(len(anchors) - 1)
        for k, bp in enumerate(sp.bezier_points):
            bp.co = (anchors[k][0], anchors[k][1], 0.0)
            right = segs[k][1] if k < nseg else anchors[k]
            if k > 0:
                left = segs[k - 1][2]
            elif closed:
                left = segs[-1][2]
            else:
                left = anchors[0]
            bp.handle_left_type = bp.handle_right_type = "FREE"
            bp.handle_left = (left[0], left[1], 0.0)
            bp.handle_right = (right[0], right[1], 0.0)
        sp.use_cyclic_u = closed

    # ── animation ───────────────────────────────────────────────────────
    def visibility(self, objs, rec):
        changes, cur = [], False
        for t, on, _ in rec.get("visibility", []):
            if bool(on) != cur:
                changes.append((t, bool(on)))
                cur = bool(on)
        if changes and changes[0][0] <= 1e-6:
            seq = changes
        else:
            seq = [(0.0, False)] + changes
        key_visibility(objs, seq, self.opt.fps)

    def governor_anim(self, plan, spin, mat, bubbles):
        """Spin (slower in low power), gold/amber color, and a glow that
        flares word by word while the Governor speaks."""
        bpy, opt = self.bpy, self.opt
        rec = plan.rec
        g = rec.get("governor") or {}
        gold = hex_rgba(g.get("gold") or "#e8c547")
        amber = hex_rgba(g.get("amber") or "#d47b00")
        vis = [(t, on) for t, on, _ in rec.get("visibility", [])]
        t_on = next((t for t, on in vis if on), 0.0)
        t_off = next((t for t, on in vis if not on and t > t_on),
                     self.T["duration"])
        traced = [(t, r) for t, r in g.get("spin", []) if r > 0]
        want = plan.spec.get("animate", "spin") == "spin"
        base = traced[0][1] if traced else (SPIN_DEFAULT if want else 0.0)
        states = [(t, s) for t, s in g.get("states", []) if s]
        if not states:
            states = [(t_on, "gold")]

        def state_at(t):
            s = "gold"
            for ts, st in states:
                if ts <= t + 1e-6:
                    s = st
            return s

        def ramp_end(t):
            for m in g.get("moves", []):
                if abs(m["t0"] - t) < 1e-3 and m["t1"] > m["t0"]:
                    return m["t1"]
            return t + 0.4
        # spin: constant rate within each state
        rk = KeyList(opt.fps)
        ang = 0.0
        pts = sorted({t_on, t_off} | {t for t, _ in states if t_on < t < t_off})
        rk.add(0.0, [0.0])
        for a, b in zip(pts[:-1], pts[1:]):
            rk.add(a, [ang])
            st = state_at(a)
            rate = base * (AMBER_SPIN if st == "amber" else
                           0.0 if st == "dark" else 1.0)
            ang += rate * (b - a)
            rk.add(b, [ang])
        apply_keys(bpy, spin, "rotation_euler", [(2, 0, lambda v: v)], rk)
        # glow: strength and color, keyed on the face material
        nt = getattr(mat, "node_tree", None)
        if nt is None:
            return
        b = nt.nodes.get("Principled BSDF")
        names = [i.name for i in b.inputs]
        si = next((k for k, n in enumerate(names)
                   if n == "Emission Strength"), None)
        ci = next((k for k, n in enumerate(names)
                   if n in ("Emission Color", "Emission")), None)
        bi = names.index("Base Color")
        if si is None or ci is None:
            return
        idle = {"gold": 0.7, "amber": 0.3, "dark": 0.0}
        sl = []                       # (t, strength), sorted below
        ck = KeyList(opt.fps)
        sl.append((0.0, idle["gold"]))
        ck.add(0.0, list(gold[:3]))
        prev = "gold"
        for t, st in states:
            if st == prev:
                continue
            t1 = ramp_end(t)
            sl.append((t, idle[prev]))
            sl.append((t1, idle[st]))
            ck.add(t, list((gold if prev != "amber" else amber)[:3]))
            ck.add(t1, list((gold if st != "amber" else amber)[:3]))
            prev = st
        # speaking: one flare per word over the bubble's time on screen
        name = rec["name"]
        flares = []
        for bb in bubbles:
            if bb.get("owner") != name:
                continue
            rows = bb.get("visibility") or []
            for k, (t, on) in enumerate(rows):
                if on:
                    t_end = rows[k + 1][0] if k + 1 < len(rows) else t + 1.5
                    flares.append((t, t_end, max(1, len(bb["text"].split()))))
        for ta, tb, nw in sorted(flares):
            st = state_at(ta)
            lo = idle[st]
            hi = lo + (1.6 if st == "gold" else 0.8)
            beat = max((tb - ta) / nw, 0.12)
            t = ta
            sl.append((ta, lo))
            k = 0
            while t + beat <= tb + 1e-6:
                sl.append((t + beat * 0.35, hi if k % 2 == 0 else hi * 0.8))
                sl.append((t + beat, lo + (hi - lo) * 0.35))
                t += beat
                k += 1
            sl.append((tb, lo))
        sk = KeyList(opt.fps)
        for t, v in sorted(sl, key=lambda e: e[0]):
            sk.add(t, [v], ("SINE", "EASE_IN_OUT"))
        apply_keys(bpy, nt, f'nodes["{b.name}"].inputs[{si}].default_value',
                   [(0, 0, lambda v: v)], sk)
        for path_i in (ci, bi):
            apply_keys(bpy, nt, f'nodes["{b.name}"].inputs[{path_i}].default_value',
                       [(0, 0, lambda v: v), (1, 1, lambda v: v),
                        (2, 2, lambda v: v)], ck)

    def fade(self, parts, rec, tag):
        """A prop that fades in or out (its "opacity", trace version 5):
        its parts and everything parented to them."""
        # (Milestone 11a) printed words with a fade of their own: keyed
        # from the trace's "print", which is their whole opacity
        words = self.print_objs.get(rec["id"]) or []
        if words and (rec.get("print") or {}).get("opacity"):
            n = fade_objects(self.bpy, words, rec["print"]["opacity"],
                             self.opt.fps, tag + ".print", self.rates)
            self.faded = getattr(self, "faded", 0) + n
        if not rec.get("opacity"):
            return
        objs, todo = [], list(parts)
        while todo:
            o = todo.pop()
            if o in objs:
                continue
            if o not in words:
                objs.append(o)
            todo.extend(o.children)
        n = fade_objects(self.bpy, objs, rec["opacity"], self.opt.fps, tag,
                         self.rates)
        self.faded = getattr(self, "faded", 0) + n

    def build(self, bubbles, empties):
        T, opt = self.T, self.opt
        plans = make_prop_plans(T)
        joints_of = {n: set(i["joints"]) for n, i in T["cast"].items()}
        stats = {}
        roots = {}
        for plan in plans:
            rec = plan.rec
            tag = f"prop.{rec['name']}.{rec['id']}"
            root = self.bpy.data.objects.new(tag, None)
            root.empty_display_size = 0.15
            self.col.objects.link(root)
            roots[id(plan)] = root
            k = plan.kind
            gov = None
            # a prop that turns is built on a pivot, so that the turn
            # does not disturb the root's own keys
            turn = self.turn_keys(plan) if rec.get("angles") else None
            body = root
            if turn is not None:
                body = self.bpy.data.objects.new(tag + ".pivot", None)
                body.empty_display_size = 0.05
                self.col.objects.link(body)
                body.parent = root
            rows = self.display_rows(rec) if k == "phone" else []
            if k in ("rope_piece", "garment_band", "garment_hull"):
                # a rope's piece (or a garment's band or hull): a curve
                # keyed point by point, in world coordinates; no root
                # keys, no holds
                parts = self.build_rope_piece(plan, tag) \
                    if k == "rope_piece" else self.build_band(plan, tag) \
                    if k == "garment_band" else self.build_hull(plan, tag)
                self.visibility(parts, rec)
                self.fade(parts, rec, tag)
                stats[tag] = {"kind": k, "keys": len(rope_keys(rec)),
                              "holds": 0, "dz": 0.0, "stateful": True}
                continue
            if k == "garment":
                parts = self.build_garment(
                    plan, self.mirror_keys(plan, body, tag), tag)
            elif k == "knife_handle":
                parts = self.build_knife_handle(plan, body, tag)
            elif k == "knife_blade":
                parts = self.build_knife_blade(plan, body, tag)
            elif k == "scroll":
                parts = []      # shapes and text come with its state
            elif k == "phone" and (rows or turn is not None):
                parts = self.build_phone(plan, body, tag)
            elif k in ("cup", "jug"):
                parts = self.build_vessel(plan, body, tag,
                                          self.display_rows(rec))
            elif k == "box":
                parts = self.build_box(plan, root, tag,
                                       self.display_rows(rec))
            elif k == "book":
                parts = []      # its cover and pages come with its state
            elif k == "layers":
                parts = self.build_cutout(
                    plan, body, tag + ".base",
                    (rec.get("model") or {}).get("base") or [], 0,
                    layer_total(rec))
            elif k in ("desk", "table"):
                parts = self.build_desk(plan, root, tag)
            elif k == "door":
                parts = self.build_door(plan, root, tag,
                                        self.display_rows(rec))
            elif k == "chair":
                parts = self.build_chair(plan, root, tag)
            elif k == "phone":
                parts = self.build_phone(plan, root, tag)
            elif k in ("governor", "dodecahedron"):
                parts, spin, pulse, fmat = self.build_governor(plan, root, tag)
                gov = (spin, pulse, fmat)
            else:
                parts = self.build_cutout(plan, body, tag)
            if turn is not None:
                # Manim turns counterclockwise in x-y; seen from the
                # camera that is a negative turn about Blender's y
                apply_keys(self.bpy, body, "rotation_euler",
                           [(1, 0, lambda v: -np.radians(v))], turn)
                apply_keys(self.bpy, body, "location",
                           [(0, 1, lambda v: v), (2, 2, lambda v: v)], turn)
            keys, cons = prop_keys(plan, plans, T, self.rates, opt,
                                   self.native, joints_of)
            for ci, (char, joint) in enumerate(cons):
                c = root.constraints.new("COPY_LOCATION")
                c.name = f"hold {char}.{joint}"
                c.target = empties[char][joint]
                c.use_offset = True
                c.use_y = False
                apply_keys(self.bpy, root,
                           f'constraints["{c.name}"].influence',
                           [(0, 5 + ci, lambda v: v)], keys)
            apply_keys(self.bpy, root, "location",
                       [(0, 0, lambda v: v), (1, 1, lambda v: v),
                        (2, 2, lambda v: v)], keys)
            if any(abs(v[3]) > 1e-6 for v in keys.v):
                apply_keys(self.bpy, root, "rotation_euler",
                           [(0, 3, lambda v: v)], keys)
            if gov is not None:
                # the speaking pulse scales the shape, not the whole rig
                apply_keys(self.bpy, gov[1], "scale",
                           [(i, 4, lambda v: v) for i in range(3)], keys)
                self.governor_anim(plan, gov[0], gov[2], bubbles)
            elif k == "cutout" and any(abs(v[4] - 1) > 1e-3 for v in keys.v):
                # (a load that turns is only seen shorter, not smaller)
                axes = (0,) if any(is_shoulder_load(rec, h) for h in
                                   rec.get("holds") or ()) else range(3)
                apply_keys(self.bpy, root, "scale",
                           [(i, 4, lambda v: v) for i in axes], keys)
            for o in parts:
                if hasattr(o, "visible_shadow") and k == "cutout" and \
                        plan.type in BACK_TYPES:
                    o.visible_shadow = False
            self.visibility(parts, rec)
            if rows:
                # the screens come and go with the phone's state
                parts += self.build_phone_display(plan, body, tag, rows)
            if k == "scroll":
                # its shape and its text come and go with its state
                parts += self.build_scroll(plan, body, tag,
                                           self.text_rows(rec))
            if k == "book":
                parts += self.build_book(plan, body, tag,
                                         self.display_rows(rec))
            if k == "layers":
                parts += self.build_layers(plan, body, tag,
                                           self.display_rows(rec))
            self.fade(parts, rec, tag)
            stats[tag] = {"kind": k, "keys": len(keys.f),
                          "holds": len(rec.get("holds", [])),
                          "dz": round(plan.dz, 3)}
            if is_stateful(rec):
                stats[tag]["stateful"] = True
            # Phase C4a: the sockets of its description, and what it
            # is put in (a container's contents)
            socks = self.build_sockets(plan, root, tag)
            if socks:
                stats[tag]["sockets"] = sorted(o["pam_socket"]
                                               for o in socks)
            inside = [(t, a.get("to")) for t, a in rec.get("attachments")
                      or () if a.get("mode") == "in"]
            if inside:
                root["pam_in"] = ",".join(sorted({n for _, n in inside}))
                stats[tag]["in"] = [[round(t, 4), n] for t, n in inside]
        marks = self.build_contacts(plans, roots)
        if marks:
            stats["contacts"] = marks
        return stats


def build_props(bpy, sc, T, rates, opt, native, empties):
    if not T.get("prop_objects"):
        return {}
    return PropBuilder(bpy, sc, T, rates, opt, native).build(
        T.get("bubbles") or [], empties)


# ═════════════════════════════════════════════════════════════════════════
#  Overlays: faces, torso icons, name tags, harnesses, head labels,
#  gloves, PAM shoes, and on-screen cards (trace version 4)
# ═════════════════════════════════════════════════════════════════════════
#
# Faces, icons, tags and labels are flat decals made from their Manim
# outlines, riding just in front of the figure on their anchor joints;
# the camera always looks from the front, so they read exactly as in
# Manim.  Each distinct outline is built once, as one mesh in its own
# collection, and shown through collection instances (TNTD attaches a
# face 1272 times, from 307 distinct faces).  Cards (on_screen_text,
# captions, title text) are shown where they sit in the Manim frame,
# even when the Blender camera differs (--camera wide).

DECAL_Y = {"face": -0.30, "torso_icon": -0.36, "name_tag": -0.38,
           "harness": -0.16,
           # (Milestone 11a) a name floating over a head
           # (pam/introductions.py), in front of the rest
           "name_intro": -0.42}
CARD_DIST = 1.0            # cards sit this far in front of the camera,
                           # ahead of everything (the camera is
                           # orthographic, so their size does not change)
DECAL_LAYER = 0.004        # depth between successive outline parts
BAND_SCALE = 1.25          # clothed-limb radius = band half-width x this


def _outline_parts(bpy, parts, mat_of, layer=DECAL_LAYER, extrude=0.002):
    """Curve objects for a list of outline parts (see pam_trace
    capture_outline), in the XZ plane; later parts toward -y.  Returns
    [(object, material, part index)].  A part may carry "_alpha" (0..1)
    for a see-through fill."""
    out = []
    for i, p in enumerate(parts):
        for kind in ("fill", "stroke"):
            if kind == "fill" and p["fill_opacity"] < 0.2:
                continue
            if kind == "stroke" and (p["stroke_width"] <= 0
                                     or p["stroke_opacity"] < 0.2):
                continue
            cu = bpy.data.curves.new(f"part.{i}.{kind}", "CURVE")
            cu.resolution_u = 4      # PAM's Bezier segments are short
            if kind == "fill":
                cu.dimensions = "2D"
                cu.fill_mode = "BOTH"
                cu.extrude = extrude
                color = p["fill"]
            else:
                cu.dimensions = "3D"
                cu.bevel_depth = max(p["stroke_width"] * 0.005, 0.003)
                cu.bevel_resolution = 1
                color = p["stroke"]
            for flat in p["paths"]:
                PropBuilder._add_spline(cu, flat, closed_only=(kind == "fill"))
            if not cu.splines:
                bpy.data.curves.remove(cu)
                continue
            ob = bpy.data.objects.new(cu.name, cu)
            ob.rotation_euler = (math.pi / 2, 0, 0)
            ob.location = (0, -layer * (i + (0.5 if kind == "stroke" else 0.0)),
                           0)
            alpha = p.get("_alpha") if kind == "fill" else None
            out.append((ob, mat_of(color) if alpha is None
                        else mat_of(color, alpha), i))
    return out


def outline_meshes(bpy, jobs, mat_of, layer=DECAL_LAYER, batch=40):
    """Build one mesh object (not linked anywhere) per (name, parts[,
    xform]) job (xform(part index, (x, y, z)) -> (x, y, z) reshapes the
    vertices of each part, e.g. onto a 3D head),
    holding every part of that outline with one material slot per color.

    The parts are made as curves and evaluated to meshes in batches: one
    depsgraph update and one batch_remove per batch.  (Removing IDs one
    by one, or updating the view layer per outline, gets slow once the
    scene holds thousands of objects.)"""
    out = {}
    for k in range(0, len(jobs), batch):
        chunk = jobs[k:k + batch]
        tmp = bpy.data.collections.new("_outline_tmp")
        bpy.context.scene.collection.children.link(tmp)
        built = []
        for job in chunk:
            name, parts = job[0], job[1]
            xform = job[2] if len(job) > 2 else None
            mo = job[3] if len(job) > 3 and job[3] is not None else mat_of
            obs = _outline_parts(bpy, parts, mo, layer)
            for ob, _, _ in obs:
                tmp.objects.link(ob)
            built.append((name, obs, xform))
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        trash = [tmp]
        for name, obs, xform in built:
            verts, faces, fmat, mats = [], [], [], []
            for ob, m, pi in obs:
                if m not in mats:
                    mats.append(m)
                mi = mats.index(m)
                ev = ob.evaluated_get(dg)
                try:
                    me = ev.to_mesh()
                except Exception:
                    me = None
                if me is not None:
                    M = ob.matrix_world
                    base = len(verts)
                    if xform is None:
                        verts += [tuple(M @ v.co) for v in me.vertices]
                    else:
                        verts += [xform(pi, tuple(M @ v.co))
                                  for v in me.vertices]
                    for poly in me.polygons:
                        faces.append([base + i for i in poly.vertices])
                        fmat.append(mi)
                    ev.to_mesh_clear()
                trash += [ob, ob.data]
            me = bpy.data.meshes.new(name)
            me.from_pydata(verts, [], faces)
            me.update()
            for m in mats:
                me.materials.append(m)
            if fmat:
                me.polygons.foreach_set("material_index", fmat)
            ob = bpy.data.objects.new(name, me)
            if hasattr(ob, "visible_shadow"):
                ob.visible_shadow = False
            out[name] = ob
        bpy.data.batch_remove(trash)
    return out


def _blend(m):
    """Let *m* be see-through in EEVEE (Blender 3.x-5.x)."""
    if hasattr(m, "surface_render_method"):          # 4.2+
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    if hasattr(m, "blend_method"):
        try:
            m.blend_method = "BLEND"
        except Exception:
            pass
    if hasattr(m, "shadow_method"):
        try:
            m.shadow_method = "NONE"
        except Exception:
            pass


def _faded_material(bpy, m, tag):
    """A copy of material *m* whose surface is mixed with a transparent
    one by a "fade" Mix Shader (factor 1: as *m*; 0: not seen).  Returns
    (copy, the factor socket to key)."""
    c = m.copy()
    c.name = f"{m.name} [{tag}]"
    if bpy.app.version < (5, 0, 0):
        c.use_nodes = True
    nt = getattr(c, "node_tree", None)
    if nt is None:
        return c, None
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None:
        return c, None
    links = [ln for ln in nt.links if ln.to_socket == out.inputs["Surface"]]
    if not links:
        return c, None
    src = links[0].from_socket
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.name = mix.label = "fade"
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(src, mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    _blend(c)
    return c, mix.inputs[0]


def _key_fade(socket, moves, fps, rates=None):
    """Key the fade factor *socket* from an "opacity" list of moves
    (trace version 5): each move from its start to its end, a change
    at once as a hard cut.  The tracer writes linear moves; a move with
    another rate function is keyed on every Blender frame."""
    def put(v, f):
        socket.default_value = float(v)
        socket.keyframe_insert("default_value", frame=f)
    put(moves[0]["from"], 0)
    for m in moves:
        f0, f1 = frame_of(m["t0"], fps), frame_of(m["t1"], fps)
        if f1 <= f0:
            put(m["from"], f0 - CUT_NUDGE)
            put(m["to"], f0)
            continue
        put(m["from"], f0)
        rate = (rates or {}).get(m.get("rate") or "linear")
        if rate is not None and m.get("rate") != "linear":
            for f in range(int(math.floor(f0)) + 1, int(math.ceil(f1))):
                u = (f - f0) / (f1 - f0)
                put(m["from"] + (m["to"] - m["from"]) * rate(u), f)
        put(m["to"], f1)
    nt = socket.id_data
    ad = getattr(nt, "animation_data", None)
    if ad is not None and ad.action is not None:
        for fc in _id_fcurves(nt):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def fade_objects(bpy, objs, moves, fps, tag, rates=None, coll=None):
    """Fade *objs* in and out as the trace's "opacity" list *moves* says
    (trace version 5): a figure fading in, a prop appearing, the
    screen_fade card darkening the frame.  Every material the objects
    use is copied once for this group and mixed with a transparent
    surface whose amount is keyed.  A collection instance (a card, a
    label) gets its own copy of the collection, so other instances of
    the same shape do not fade with it.  Returns the number of
    materials keyed."""
    if not moves:
        return 0
    copies = {}

    def faded(m):
        if m is None:
            return None
        if m.name not in copies:
            c, sock = _faded_material(bpy, m, tag)
            if sock is not None:
                _key_fade(sock, moves, fps, rates)
            copies[m.name] = c
        return copies[m.name]

    def visit(o):
        if o.instance_type == "COLLECTION" and o.instance_collection:
            src = o.instance_collection
            own = bpy.data.collections.new(f"{src.name} [{tag}]")
            for so in src.objects:
                co = so.copy()
                own.objects.link(co)
                fix(co)
            o.instance_collection = own
            return
        fix(o)

    def fix(o):
        slots = getattr(o, "material_slots", None)
        for s in slots or ():
            m = s.material
            if m is None:
                continue
            s.link = "OBJECT"
            s.material = faded(m)
    for o in objs:
        visit(o)
    return len(copies)


def unlit(bpy, cache, hx, alpha=None):
    """Flat color for decals and cards: emission only, so Manim's colors
    come through unchanged; *alpha* < 1 makes it see-through."""
    key = (hx, alpha)
    if key in cache:
        return cache[key]
    m = material(bpy, "flat " + hx + ("" if alpha is None else f" {alpha:g}"),
                 hex_rgba(hx), emission=True)
    if alpha is not None and alpha < 1.0:
        nt = m.node_tree
        em = next(n for n in nt.nodes if n.type == "EMISSION")
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = float(alpha)
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        _blend(m)
    cache[key] = m
    return m


def lit(bpy, cache, hx, glow=0.25):
    """A lit color with a little self-glow, for the 3D faces."""
    key = ("lit", hx)
    if key not in cache:
        m = material(bpy, "lit " + hx, hex_rgba(hx), roughness=0.55)
        try:
            b = m.node_tree.nodes["Principled BSDF"]
            ec = _socket(b, "Emission Color", "Emission")
            es = _socket(b, "Emission Strength")
            if ec is not None:
                ec.default_value = hex_rgba(hx)
            if es is not None:
                es.default_value = glow
        except Exception:
            pass
        cache[key] = m
    return cache[key]


def _bbox(part):
    xs = [v for fl in part["paths"] for v in fl[0::2]]
    ys = [v for fl in part["paths"] for v in fl[1::2]]
    return min(xs), max(xs), min(ys), max(ys)


FACE_DEPTH = 0.85          # 3D head depth as a fraction of its half width
FACE_BODY_Y = -0.30        # neck / bib parts: flat, in front of the chest


def face_plan(parts, head):
    """Split a face outline (relative to its own center) into the head
    shape (the largest filled part around the head joint *head*), parts
    to wrap onto it, and flat body parts below it.  Returns None if no
    head shape is found."""
    best = None
    for i, p in enumerate(parts):
        if p["fill_opacity"] < 0.5:
            continue
        x0, x1, y0, y1 = _bbox(p)
        if x0 <= head[0] <= x1 and y0 <= head[1] <= y1:
            area = (x1 - x0) * (y1 - y0)
            if best is None or area > best[0]:
                best = (area, i, (x0, x1, y0, y1))
    if best is None:
        return None
    _, disc, (x0, x1, y0, y1) = best
    cx, cz = (x0 + x1) / 2, (y0 + y1) / 2
    a, c = (x1 - x0) / 2, (y1 - y0) / 2
    roles = {}
    for i, p in enumerate(parts):
        if i == disc:
            roles[i] = "disc"
            continue
        px0, px1, py0, py1 = _bbox(p)
        mx, mz = (px0 + px1) / 2, (py0 + py1) / 2
        if mz < y0 + 0.15 * c and abs(mx - cx) < a:
            roles[i] = "body"            # neck, bib
        else:
            roles[i] = "head"            # features, hair, ears
    return {"disc": disc, "center": (cx, cz), "radii": (a, a * FACE_DEPTH, c),
            "skin": parts[disc]["fill"], "roles": roles}


def face_xform(plan, layer=DECAL_LAYER):
    """Vertex transform for face_plan: head parts wrapped onto the front
    of the head ellipsoid (later parts slightly in front), parts beyond
    its rim flat in its middle plane, body parts flat on the chest."""
    cx, cz = plan["center"]
    a, b, c = plan["radii"]
    roles = plan["roles"]

    def xf(i, co):
        x, y, z = co
        lift = -layer * (i + 1)
        if roles.get(i) == "body":
            return (x, FACE_BODY_Y + y, z)
        u, w = (x - cx) / a, (z - cz) / c
        r2 = u * u + w * w
        if r2 >= 1.0:
            return (x, lift, z)
        return (x, -b * math.sqrt(1.0 - r2) * 1.01 + lift, z)
    return xf


class OverlayBuilder:
    def __init__(self, bpy, sc, T, rates, opt, tilt, empties):
        self.bpy, self.sc, self.T = bpy, sc, T
        self.rates, self.opt, self.tilt = rates, opt, tilt
        self.empties = empties
        self.mats = {}
        self.shape_cols = {}
        self.col = bpy.data.collections.new("overlays")
        sc.collection.children.link(self.col)
        self.lib = bpy.data.collections.new("overlay_shapes")
        sc.collection.children.link(self.lib)
        # the library itself is never rendered, only its instances
        lc = sc.view_layers[0].layer_collection.children.get("overlay_shapes")
        if lc is not None:
            lc.exclude = True

    def prebuild(self, sids, kinds=None):
        """Build the outline meshes for every shape in *sids* (call it
        before the scene fills up).  *kinds* maps a sid to how it is used:
        "card" (its backing panel follows --card-bg) or ("face", head
        joint position in the shape) (built as a 3D head, --flat-faces
        aside)."""
        shapes = self.T.get("shapes") or {}
        kinds = kinds or {}
        bpy, opt = self.bpy, self.opt
        jobs, extra = [], {}
        for sid in sids:
            if sid in self.shape_cols or not (shapes.get(sid) or {}).get("parts"):
                continue
            parts = shapes[sid]["parts"]
            kind = kinds.get(sid)
            if kind == "card" and parts and opt.card_bg < 1.0:
                p0 = parts[0]
                x0, x1, y0, y1 = _bbox(p0)
                W, H = shapes[sid]["box"][2], shapes[sid]["box"][3]
                if p0["fill_opacity"] > 0.2 and \
                        (x1 - x0) * (y1 - y0) >= 0.9 * W * H:
                    p0 = dict(p0)            # the backing panel
                    if opt.card_bg <= 0:
                        p0["fill_opacity"] = 0.0
                    else:
                        p0["_alpha"] = opt.card_bg * p0["fill_opacity"]
                    parts = [p0] + parts[1:]
            if isinstance(kind, tuple) and kind[0] == "face" and opt.faces_3d:
                plan = face_plan(parts, kind[1])
                if plan is not None:
                    keep = [dict(p, fill_opacity=0.0, stroke_opacity=0.0)
                            if i == plan["disc"] else p
                            for i, p in enumerate(parts)]
                    jobs.append((f"shape.{sid}", keep, face_xform(plan),
                                 lambda hx, al=None: lit(bpy, self.mats, hx)))
                    extra[f"shape.{sid}"] = plan
                    continue
            jobs.append((f"shape.{sid}", parts))
        obs = outline_meshes(bpy, jobs,
                             lambda hx, al=None: unlit(bpy, self.mats, hx, al))
        for name, ob in obs.items():
            col = bpy.data.collections.new(name)
            self.lib.children.link(col)
            col.objects.link(ob)
            plan = extra.get(name)
            if plan is not None:
                head = bpy.data.objects.new(name + ".head",
                                            self.ball_mesh())
                head.material_slots[0].link = "OBJECT"
                head.material_slots[0].material = lit(bpy, self.mats,
                                                      plan["skin"], glow=0.1)
                head.location = (plan["center"][0], 0.0, plan["center"][1])
                a, b, c = plan["radii"]
                head.scale = (a, b, c)
                col.objects.link(head)
            self.shape_cols[name[len("shape."):]] = col

    def ball_mesh(self):
        me = self.bpy.data.meshes.get("_face_ball")
        if me is None:
            me = unit_ball_mesh(self.bpy)
            me.name = "_face_ball"
        return me

    def shape_collection(self, sid):
        """A collection holding the outline mesh of shape *sid*, centered
        on its box center."""
        if sid not in self.shape_cols:
            self.prebuild([sid])
        return self.shape_cols.get(sid)

    def instance(self, name, sid, parent):
        col = self.shape_collection(sid)
        if col is None:
            return None
        inst = self.bpy.data.objects.new(name, None)
        inst.instance_type = "COLLECTION"
        inst.instance_collection = col
        self.col.objects.link(inst)
        inst.parent = parent
        return inst

    @staticmethod
    def vis_seq(rows):
        changes, cur = [], False
        for t, on, *_ in rows:
            if bool(on) != cur:
                changes.append((t, bool(on)))
                cur = bool(on)
        if changes and changes[0][0] <= 1e-6:
            return changes
        return [(0.0, False)] + changes

    def anchored(self, name, char, joints, offset, y):
        """An empty riding on the average of *joints* of *char*, plus a
        constant (dx, y, dz) offset."""
        root = self.bpy.data.objects.new(name, None)
        root.empty_display_size = 0.05
        self.col.objects.link(root)
        n = len(joints)
        for j in joints:
            tgt = self.empties.get(char, {}).get(j)
            if tgt is None:
                continue
            c = root.constraints.new("COPY_LOCATION")
            c.target = tgt
            c.use_offset = True
            c.use_y = False
            c.influence = 1.0 / n
        root.location = (offset[0], y, offset[1])
        return root

    def build(self):
        stats = {"decals": 0, "gloves": 0, "cards": 0, "skipped": 0}
        for o in self.T.get("overlays") or []:
            k = o["kind"]
            if k in ("shoe",):
                continue                    # handled with the 3D shoes
            if o["char"] and o["char"] not in self.empties:
                stats["skipped"] += 1
                continue
            tag = f"overlay.{o['id']}.{k}"
            seq = self.vis_seq(o.get("visibility") or [])
            if k == "glove":
                root = self.anchored(tag, o["char"], o["joints"], [0, 0], 0.0)
                w, h = o["size"]
                me = self.bpy.data.meshes.get("_glove_ball") or unit_ball_mesh(self.bpy)
                me.name = "_glove_ball"
                g = self.bpy.data.objects.new(tag + ".mitt", me)
                self.col.objects.link(g)
                g.material_slots[0].link = "OBJECT"
                g.material_slots[0].material = material(
                    self.bpy, f"{tag} glove", hex_rgba(o["colors"].get("fill")
                                                       or "#cc3333"),
                    roughness=0.4)
                g.parent = root
                g.scale = (w / 2, w / 2 * 0.8, h / 2)
                key_visibility([g], seq, self.opt.fps)
                stats["gloves"] += 1
            elif k == "card":
                if not o.get("shape"):
                    continue
                root = self.bpy.data.objects.new(tag, None)
                self.col.objects.link(root)
                root.rotation_euler = (-self.tilt, 0, 0)
                inst = self.instance(tag + ".shape", o["shape"], root)
                if inst is None:
                    continue
                self.card_keys(o, root)
                key_visibility([inst], seq, self.opt.fps)
                if o.get("opacity"):
                    # a fade (screen_fade, a sound_cue's word): its own
                    # copy of the shape, its materials keyed
                    fade_objects(self.bpy, [inst], o["opacity"],
                                 self.opt.fps, tag, self.rates)
                    stats["faded"] = stats.get("faded", 0) + 1
                stats["cards"] += 1
            else:
                if not o.get("shape"):
                    stats["skipped"] += 1
                    continue
                y = 0.0 if (k == "face" and self.opt.faces_3d) \
                    else DECAL_Y.get(k, -0.3)
                root = self.anchored(tag, o["char"], o["joints"],
                                     o["offset"], y)
                inst = self.instance(tag + ".shape", o["shape"], root)
                if inst is None:
                    continue
                key_visibility([inst], seq, self.opt.fps)
                if k == "name_intro" and o.get("offsets"):
                    # it moves over its head (it rises over a lifted
                    # prop; a group's name): the offset is keyed
                    for fr, dx, dz in o["offsets"]:
                        root.location = (dx, y, dz)
                        root.keyframe_insert(
                            "location", frame=frame_of(
                                fr / float(self.T.get("fps", 15)),
                                self.opt.fps))
                    ad = root.animation_data
                    for fc in _id_fcurves(root) if ad else ():
                        for kp in fc.keyframe_points:
                            kp.interpolation = "LINEAR"
                    stats["moved"] = stats.get("moved", 0) + 1
                if k == "name_intro" and o.get("opacity"):
                    # it fades out: its own copy of the shape, its
                    # materials keyed (as a card's)
                    fade_objects(self.bpy, [inst], o["opacity"],
                                 self.opt.fps, tag, self.rates)
                    stats["faded"] = stats.get("faded", 0) + 1
                stats["decals"] += 1
        return stats

    def card_keys(self, o, root):
        """Place a card where it sits in the Manim frame: Manim camera ->
        screen position -> Blender camera, frame by frame while shown."""
        T, opt, rates = self.T, self.opt, self.rates
        manim = {"camera_initial": T.get("camera_manim_initial")
                 or T.get("camera_initial"),
                 "camera": T.get("camera_manim", T.get("camera", [])),
                 "frame": T["frame"]}
        rows = o.get("visibility") or []
        spans = [(t, rows[k + 1][0] if k + 1 < len(rows) else T["duration"])
                 for k, (t, on, *_) in enumerate(rows) if on]
        keys = KeyList(opt.fps)
        for ta, tb in spans:
            ts = np.concatenate([[ta], _inner_times(ta, tb, opt.fps), [tb]])
            for t in ts:
                p = _move_eval(o["initial"], o.get("moves", []), rates, t,
                               key=lambda b: np.array(b[:2], float))
                mx, my, mw = camera_at(manim, rates, t + 1e-4)
                bx, by, bw = camera_at(T, rates, t + 1e-4)
                tl = tilt_for_width(bw, opt)
                ct, st = math.cos(tl), math.sin(tl)
                lift = CAM_DIST * st
                k = bw / mw
                u, v = (p[0] - mx) * k, (p[1] - my) * k
                # camera at (bx, -CAM_DIST cos, by + lift), looking along
                # (0, cos, -sin) with up (0, sin, cos)
                d = CARD_DIST
                x = bx + u
                y = -CAM_DIST * ct + d * ct + v * st
                z = by + lift - d * st + v * ct
                keys.add(float(t), [x, y, z, k, -tl])
        if not keys.f:
            return
        if keys.f[0] > 1.0:
            keys.f.insert(0, 1.0)
            keys.v.insert(0, keys.v[0])
            keys.spec.insert(0, ("CONSTANT", "AUTO"))
        apply_keys(self.bpy, root, "location",
                   [(0, 0, lambda v: v), (1, 1, lambda v: v),
                    (2, 2, lambda v: v)], keys)
        apply_keys(self.bpy, root, "scale",
                   [(i, 3, lambda v: v) for i in range(3)], keys)
        if len({round(float(v[4]), 9) for v in keys.v}) > 1:
            apply_keys(self.bpy, root, "rotation_euler",
                       [(0, 4, lambda v: v)], keys)
        else:
            root.rotation_euler = (float(keys.v[0][4]), 0, 0)


# ═════════════════════════════════════════════════════════════════════════
#  The video-meeting grid (Phase C6a)
# ═════════════════════════════════════════════════════════════════════════
#
# pam/panels.py has the geometry: a window is a camera on a strip of the
# stage, shown in a tile of the frame.  Here every window is a small
# scene of its own, composited into the grid:
#
#   "PAM.win.<id>"   what stands in the window's strip (linked, not
#                    copied: the same objects the main scene has), its
#                    own camera, lights and world.  The camera is a
#                    level orthographic one, as wide as the whole frame
#                    seen through the window's magnification and placed
#                    so that the window's part of the stage falls on its
#                    tile; a holdout matte with a hole the shape of that
#                    part cuts everything else away.  A window with a
#                    sea creature in it has water and light of its own.
#   "PAM.lens.<n>"   a bubble on the lens: the same objects once more,
#                    closer, through a round hole, with the bubble's rim
#                    and glint; a second matte keeps it inside its
#                    window's tile.
#   "PAM.grid"       the furniture: borders, labels, muted marks, gray
#                    panels, captions, the banner.
#   "PAM.screen"     what is drawn on the screen and not on the stage
#                    (a screen_fade) while the grid is open.
#
# The main scene's compositor lays them over one another: its own render
# (the stage seen directly, before the grid opens), the grid's
# background color while it is open, the windows, the lenses, the
# furniture, the screen.  Holdout mattes need EEVEE or Cycles.

GRID_PREFIX = "PAM."
MATTE_Y = -CAM_DIST + 1.0       # just in front of a window's camera
MATTE_FAR = 4000.0
WATER_TINT = "#2f7fb5"
WATER_ALPHA = 0.14


def panels():
    """pam/panels.py, loaded by its path (it imports nothing of pam)."""
    if panels.mod is None:
        import importlib.util
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "pam", "panels.py")
        spec = importlib.util.spec_from_file_location("pam_panels", path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["pam_panels"] = mod
        spec.loader.exec_module(mod)
        panels.mod = mod
    return panels.mod


panels.mod = None


def _mesh_object(bpy, name, verts, faces):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    return bpy.data.objects.new(name, me)


def _matte(bpy, name, round_hole=False, n=64):
    """A holdout sheet in the picture plane with a hole in it: a
    rectangle 1 wide and 9/16 high, or a circle of radius 1."""
    F = MATTE_FAR
    if round_hole:
        inner = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n))
                 for k in range(n)]
        outer = [(F * x, F * z) for x, z in inner]
    else:
        h = 0.5 * 9.0 / 16.0
        inner = [(-0.5, -h), (0.5, -h), (0.5, h), (-0.5, h)]
        outer = [(-F, -F), (F, -F), (F, F), (-F, F)]
    m = len(inner)
    verts = [(x, 0.0, z) for x, z in inner] + [(x, 0.0, z) for x, z in outer]
    faces = [(k, (k + 1) % m, m + (k + 1) % m, m + k) for k in range(m)]
    ob = _mesh_object(bpy, name, verts, faces)
    ob.is_holdout = True
    if hasattr(ob, "visible_shadow"):
        ob.visible_shadow = False
    return ob


def _grid_scene(bpy, sc, name, transparent=True):
    """A scene that renders as *sc* does."""
    ns = bpy.data.scenes.new(name)
    ns.render.engine = sc.render.engine
    ns.render.resolution_x = sc.render.resolution_x
    ns.render.resolution_y = sc.render.resolution_y
    ns.render.resolution_percentage = sc.render.resolution_percentage
    ns.render.fps = sc.render.fps
    ns.frame_start, ns.frame_end = sc.frame_start, sc.frame_end
    ns.render.film_transparent = transparent
    ns.world = sc.world
    try:
        ns.view_settings.view_transform = sc.view_settings.view_transform
    except Exception:
        pass
    for attr in ("taa_render_samples", "use_soft_shadows", "use_gtao",
                 "gtao_distance", "use_shadows"):
        if hasattr(sc.eevee, attr):
            try:
                setattr(ns.eevee, attr, getattr(sc.eevee, attr))
            except Exception:
                pass
    for attr in ("light", "color_type", "background_type", "show_shadows",
                 "show_cavity", "show_specular_highlight",
                 "shadow_intensity"):
        try:
            setattr(ns.display.shading, attr,
                    getattr(sc.display.shading, attr))
        except Exception:
            pass
    return ns


def _ortho_camera(bpy, scene, name):
    cd = bpy.data.cameras.new(name)
    cd.type = "ORTHO"
    cd.clip_end = 1000.0
    cam = bpy.data.objects.new(name, cd)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    cam.location = (0.0, -CAM_DIST, 0.0)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


class _Series:
    """Values of one property on every Blender frame, keyed where they
    change (and on the frame before, so that nothing is interpolated
    across a stretch in which nothing moved)."""

    def __init__(self):
        self.rows = []

    def add(self, value):
        self.rows.append(tuple(float(v) for v in value)
                         if isinstance(value, (tuple, list))
                         else float(value))

    def frames(self):
        v = self.rows
        n = len(v)
        return [b for b in range(n)
                if b == 0 or v[b] != v[b - 1]
                or (b + 1 < n and v[b] != v[b + 1])]

    def key(self, setter, inserter):
        for b in self.frames():
            setter(self.rows[b])
            inserter(float(b + 1))


def _linear(idblock):
    for fc in _id_fcurves(idblock):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def _key_object(ob, loc=None, scale=None):
    if loc is not None:
        loc.key(lambda v: setattr(ob, "location", v),
                lambda f: ob.keyframe_insert("location", frame=f))
    if scale is not None:
        scale.key(lambda v: setattr(ob, "scale", (v, v, v)),
                  lambda f: ob.keyframe_insert("scale", frame=f))
    _linear(ob)


def _grid_item_objects(bpy, col, name, item, layer, mats, font, metrics):
    """Blender objects for one furniture item of pam/panels.py (in the
    item's own units, in the picture plane), at depth *layer*."""
    out = []
    kind = item["kind"]
    y = -0.01 * layer

    def mat(hx, alpha=1.0):
        return unlit(bpy, mats, hx, None if alpha >= 0.999 else alpha)

    def add(ob, m):
        ob.data.materials.append(m)
        col.objects.link(ob)
        out.append(ob)

    def quad(nm, pts, m):
        add(_mesh_object(bpy, nm, [(px, y, pz) for px, pz in pts],
                         [tuple(range(len(pts)))]), m)

    def frame(nm, cx, cz, w, h, t, m):
        o = [(cx - w / 2 - t / 2, cz - h / 2 - t / 2),
             (cx + w / 2 + t / 2, cz - h / 2 - t / 2),
             (cx + w / 2 + t / 2, cz + h / 2 + t / 2),
             (cx - w / 2 - t / 2, cz + h / 2 + t / 2)]
        i = [(cx - w / 2 + t / 2, cz - h / 2 + t / 2),
             (cx + w / 2 - t / 2, cz - h / 2 + t / 2),
             (cx + w / 2 - t / 2, cz + h / 2 - t / 2),
             (cx - w / 2 + t / 2, cz + h / 2 - t / 2)]
        verts = [(px, y - 0.002, pz) for px, pz in o + i]
        faces = [(k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k) for k in range(4)]
        add(_mesh_object(bpy, nm, verts, faces), m)

    if kind == "rect":
        cx, cz, w, h = item["box"]
        if item.get("fill"):
            quad(name, [(cx - w / 2, cz - h / 2), (cx + w / 2, cz - h / 2),
                        (cx + w / 2, cz + h / 2), (cx - w / 2, cz + h / 2)],
                 mat(item["fill"], item.get("fill_opacity", 1.0)))
        if item.get("stroke"):
            frame(name + ".edge", cx, cz, w, h,
                  item.get("stroke_width", 0.02), mat(item["stroke"]))
    elif kind == "line":
        (x0, z0), (x1, z1) = item["from"], item["to"]
        d = math.hypot(x1 - x0, z1 - z0) or 1e-6
        nx, nz = -(z1 - z0) / d * item["width"] / 2, \
            (x1 - x0) / d * item["width"] / 2
        quad(name, [(x0 - nx, z0 - nz), (x1 - nx, z1 - nz),
                    (x1 + nx, z1 + nz), (x0 + nx, z0 + nz)],
             mat(item["color"]))
    elif kind == "circle":
        cx, cz = item["center"]
        r, n = item["radius"], 48
        ring = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n))
                for k in range(n)]
        if item.get("fill"):
            quad(name, [(cx + r * a, cz + r * b) for a, b in ring],
                 mat(item["fill"], item.get("fill_opacity", 1.0)))
        if item.get("stroke"):
            t = item.get("stroke_width", 0.02) / 2
            verts = [(cx + (r + t) * a, y - 0.002, cz + (r + t) * b)
                     for a, b in ring] \
                + [(cx + (r - t) * a, y - 0.002, cz + (r - t) * b)
                   for a, b in ring]
            faces = [(k, (k + 1) % n, n + (k + 1) % n, n + k)
                     for k in range(n)]
            add(_mesh_object(bpy, name + ".edge", verts, faces),
                mat(item["stroke"], item.get("stroke_opacity", 1.0)))
    elif kind == "text" and (item.get("text") or "").strip():
        adv, line_h = metrics
        cu = bpy.data.curves.new(name, "FONT")
        if font is not None:
            cu.font = font
        cu.body = item["text"]
        # the letters are fitted into the width the label was given
        size = item["width"] / max(adv * len(item["text"]), 1e-6)
        size = min(size, 1.35 * item["height"] / 0.72)
        cu.size = size
        cu.align_x = "LEFT" if item.get("anchor") == "left" else "CENTER"
        cu.align_y = "CENTER"
        ob = bpy.data.objects.new(name, cu)
        ob.rotation_euler = (math.pi / 2, 0, 0)
        ob.location = (item["at"][0], y - 0.004, item["at"][1])
        add(ob, mat(item["color"]))
    return out


def _spans_to_seq(frames_on, n, fps_trace=15):
    """[(t, visible)] from the set of trace frames something shows on."""
    seq, cur = [(0.0, False)], False
    for f in range(n + 2):
        on = f in frames_on
        if on != cur:
            seq.append((f / float(fps_trace), on))
            cur = on
    if len(seq) > 1 and seq[1][0] == 0.0:
        seq = seq[1:]
    return seq


def build_grid(bpy, sc, T, rates, opt):
    """Build the meeting grid of trace *T* (its "grid" block) around
    the scene *sc* that has just been built.  See the comment above."""
    import trace_replay as _tr
    P = panels()
    G = T["grid"]
    r = _tr.Replay(T)
    fps_t = int(T.get("fps", 15))
    n_t = int(math.floor(float(T["duration"]) * fps_t + 0.5))
    n_b = int(sc.frame_end)
    FW = P.FRAME_W
    stats = {"windows": [], "lenses": 0, "furniture": 0}
    if sc.render.engine not in ENGINE_EEVEE + ("CYCLES",):
        print("trace2blender: the meeting grid's windows are cut out "
              "with holdout mattes, which the '%s' look does not draw; "
              "use --look eevee." % opt.look)

    def ft(b):                      # the trace frame of Blender frame b + 1
        return b * fps_t / float(opt.fps)

    # ── who is in which window ───────────────────────────────────────
    sc.frame_set(n_b)
    bpy.context.view_layer.update()
    in_layer = list(sc.view_layers[0].objects)
    top = set(sc.collection.objects)
    fig_cols = {nm: bpy.data.collections.get(nm) for nm in T["cast"]}
    fig_objs = {o for c in fig_cols.values() if c is not None
                for o in c.all_objects}
    screen_tags = tuple(f"overlay.{o['id']}." for o in T.get("overlays") or []
                        if o.get("screen"))
    by_window = {w: [] for w in G["order"]}
    screen_objs = []
    # an object is its window's by its name (the trace says which props,
    # bubbles and cards stand in which strip; a face or a glove goes
    # with its figure); what has no such name goes with its parent, or
    # by where it stands (a hidden object is not evaluated, so where it
    # stands cannot be asked of everything)
    tags = {}
    fig_window = {}
    for wid in G["order"]:
        mem = G["windows"][wid].get("members") or {}
        for nm in mem.get("figures", ()):
            fig_window[nm] = wid
        for pid in mem.get("props", ()):
            rec = next((p for p in T.get("prop_objects") or []
                        if p["id"] == pid), None)
            if rec is not None:
                tags[f"prop.{rec['name']}.{pid}"] = wid
        for bid in mem.get("bubbles", ()):
            tags[f"bubble.{bid}"] = wid
        for oid in mem.get("cards", ()):
            tags[f"overlay.{oid}"] = wid
    for o in T.get("overlays") or []:
        if o.get("char") in fig_window:
            tags[f"overlay.{o['id']}"] = fig_window[o["char"]]

    def named(ob):
        nm = ob.name
        while nm:
            if nm in tags:
                return tags[nm]
            cut = max(nm.rfind("."), nm.rfind(" "))
            nm = nm[:cut] if cut > 0 else ""
        return None

    def window_of(ob):
        cur = ob
        while cur is not None:
            wid = named(cur)
            if wid is not None:
                return wid
            cur = cur.parent
        return P.member_of(G, float(ob.matrix_world.translation.x))
    for ob in in_layer:
        if ob in top or ob in fig_objs:
            continue
        if screen_tags and (ob.name + ".").startswith(screen_tags):
            screen_objs.append(ob)
            continue
        wid = window_of(ob)
        if wid is not None:
            by_window[wid].append(ob)
    sc.frame_set(1)
    stage_extras = [o for o in top if o.name in ("Floor", "BackWall")]
    lights = [o for o in top if o.type == "LIGHT"]

    def fill_scene(ns, wid, tag):
        col = bpy.data.collections.new(f"{tag} members")
        ns.collection.children.link(col)
        for ob in by_window[wid]:
            col.objects.link(ob)
        mem = (G["windows"][wid].get("members") or {})
        for nm in mem.get("figures", ()):
            if fig_cols.get(nm) is not None:
                ns.collection.children.link(fig_cols[nm])
        for ob in stage_extras:
            ns.collection.objects.link(ob)
        st = G["windows"][wid]["strip"]
        sea = any(((T["cast"].get(nm) or {}).get("animal") or {})
                  .get("family") in SEA_FAMILIES
                  for nm in mem.get("figures", ()))
        for lo in lights:
            ld = lo.data.copy()
            no = bpy.data.objects.new(f"{tag} {lo.name}", ld)
            no.rotation_euler = lo.rotation_euler
            no.location = lo.location
            if ld.type != "SUN":
                # a lamp near the camera: over this window's stage
                no.location.x = lo.location.x + (st[0] + st[1]) / 2
            if sea:
                ld.color = (0.55, 0.82, 1.0)
                ld.energy = ld.energy * 0.85
            ns.collection.objects.link(no)
        if sea:
            # water between the camera and the stage, and a bluer world
            w = _mesh_object(bpy, f"{tag} water",
                             [(st[0], -3.0, -40), (st[1], -3.0, -40),
                              (st[1], -3.0, 40), (st[0], -3.0, 40)],
                             [(0, 1, 2, 3)])
            w.data.materials.append(unlit(bpy, mats, WATER_TINT,
                                          WATER_ALPHA))
            if hasattr(w, "visible_shadow"):
                w.visible_shadow = False
            ns.collection.objects.link(w)
            wd = sc.world.copy() if sc.world is not None \
                else bpy.data.worlds.new(f"{tag} world")
            wd.name = f"{tag} world"
            try:
                bg = wd.node_tree.nodes["Background"]
                bg.inputs["Color"].default_value = (0.10, 0.30, 0.55, 1.0)
            except Exception:
                pass
            wd.color = (0.10, 0.30, 0.55)
            ns.world = wd
        return sea

    mats = {}
    # ── one scene per window ─────────────────────────────────────────
    layers = []                     # (scene, name, factor series)
    meta = {"windows": {}, "lenses": {}, "nodes": {}}
    for wid in G["order"]:
        tag = f"{GRID_PREFIX}win.{wid}"
        ns = _grid_scene(bpy, sc, tag)
        sea = fill_scene(ns, wid, tag)
        cam = _ortho_camera(bpy, ns, f"{tag} cam")
        matte = _matte(bpy, f"{tag} matte")
        ns.collection.objects.link(matte)
        cl, co, ml, ms, fac = (_Series() for _ in range(5))
        last = None
        for b in range(n_b):
            f = ft(b)
            t = P.tile(G, wid, f) if P.is_open(G, f) else None
            c = P.camera(G, wid, f)
            on = t is not None and P.video(G, wid, f)
            if t is not None:
                m = t[2] / c[2]
                last = ((c[0] - t[0] / m, -CAM_DIST, c[1] - t[1] / m),
                        FW / m, (c[0], MATTE_Y, c[1]), c[2])
            elif last is None:
                last = ((c[0], -CAM_DIST, c[1]), c[2],
                        (c[0], MATTE_Y, c[1]), c[2])
            cl.add(last[0])
            co.add(last[1])
            ml.add(last[2])
            ms.add(last[3])
            fac.add(1.0 if on else 0.0)
        _key_object(cam, loc=cl)
        co.key(lambda v: setattr(cam.data, "ortho_scale", v),
               lambda f: cam.data.keyframe_insert("ortho_scale", frame=f))
        _linear(cam.data)
        _key_object(matte, loc=ml, scale=ms)
        layers.append((ns, tag, fac))
        meta["windows"][wid] = {"scene": tag, "camera": cam.name,
                                "matte": matte.name, "sea": sea}
        stats["windows"].append(wid)
    # ── a scene per lens bubble ──────────────────────────────────────
    for L in G.get("lenses") or []:
        wid = L["window"]
        tag = f"{GRID_PREFIX}lens.{L['id']}"
        ns = _grid_scene(bpy, sc, tag)
        fill_scene(ns, wid, tag)
        cam = _ortho_camera(bpy, ns, f"{tag} cam")
        matte = _matte(bpy, f"{tag} matte", round_hole=True)
        ns.collection.objects.link(matte)
        # the bubble's rim and glint ride on the round matte, in front
        # of it; a second matte, nearer still, with the window's tile
        # for a hole, cuts off what of the bubble is past the window
        rim_col = bpy.data.collections.new(f"{tag} rim")
        ns.collection.children.link(rim_col)
        for k, it in enumerate(P.lens_chrome({"center": [0.0, 0.0],
                                              "radius": 1.0})):
            for ob in _grid_item_objects(
                    bpy, rim_col, f"{tag}.{it['part']}", it, 20 + k,
                    mats, None, None):
                ob.parent = matte
                stats["furniture"] += 1
        edge = _matte(bpy, f"{tag} edge")
        ns.collection.objects.link(edge)
        el, es = _Series(), _Series()
        cl, co, ml, ms, fac = (_Series() for _ in range(5))
        last = ((0.0, -CAM_DIST, 0.0), FW, (0.0, MATTE_Y, 0.0), 1.0,
                (0.0, MATTE_Y - 0.6, 0.0), 1.0)
        for b in range(n_b):
            f = ft(b)
            v = None
            if L["f0"] <= f and (L["f1"] is None or f < L["f1"]) \
                    and P.is_open(G, f):
                tgt = r.lens_target(L, int(math.floor(f + 1e-6)))
                if tgt is not None:
                    v = P.lens_view(G, L, f, tgt)
            if v is not None:
                s = v["scale"]
                t = v["tile"]
                last = ((v["at"][0] - v["center"][0] / s, -CAM_DIST,
                         v["at"][1] - v["center"][1] / s), FW / s,
                        (v["at"][0], MATTE_Y, v["at"][1]),
                        v["radius"] / s,
                        (v["at"][0] + (t[0] - v["center"][0]) / s,
                         MATTE_Y - 0.6,
                         v["at"][1] + (t[1] - v["center"][1]) / s),
                        t[2] / s)
            cl.add(last[0])
            co.add(last[1])
            ml.add(last[2])
            ms.add(last[3])
            el.add(last[4])
            es.add(last[5])
            fac.add(1.0 if v is not None else 0.0)
        _key_object(edge, loc=el, scale=es)
        _key_object(cam, loc=cl)
        co.key(lambda v: setattr(cam.data, "ortho_scale", v),
               lambda f: cam.data.keyframe_insert("ortho_scale", frame=f))
        _linear(cam.data)
        _key_object(matte, loc=ml, scale=ms)
        layers.append((ns, tag, fac))
        meta["lenses"][str(L["id"])] = {"scene": tag, "camera": cam.name,
                                        "matte": matte.name,
                                        "edge": edge.name, "window": wid}
        stats["lenses"] += 1
    # ── the furniture ────────────────────────────────────────────────
    gs = _grid_scene(bpy, sc, f"{GRID_PREFIX}grid")
    gcam = _ortho_camera(bpy, gs, f"{GRID_PREFIX}grid cam")
    gcam.data.ortho_scale = FW
    gcol = bpy.data.collections.new(f"{GRID_PREFIX}grid furniture")
    gs.collection.children.link(gcol)
    font = _font(bpy)
    metrics = _font_metrics(bpy, font)

    def furnish(prefix, per_frame, parent):
        """Objects for every distinct item *per_frame(f)* gives over
        the film, each shown on the frames it is among them."""
        seen, order = {}, []
        for f in range(n_t + 1):
            for it in per_frame(f):
                key = json.dumps(it, sort_keys=True)
                if key not in seen:
                    seen[key] = (it, set())
                    order.append(key)
                seen[key][1].add(f)
        for k, key in enumerate(order):
            it, on = seen[key]
            obs = _grid_item_objects(
                bpy, gcol, f"{prefix}.{it.get('part', 'item')}.{k}", it,
                k + 1, mats, font, metrics)
            for ob in obs:
                ob.parent = parent
            key_visibility(obs, _spans_to_seq(on, n_t, fps_t), opt.fps)
            stats["furniture"] += len(obs)

    for wid in G["order"]:
        root = bpy.data.objects.new(f"{GRID_PREFIX}grid.{wid}", None)
        gcol.objects.link(root)
        loc, scl = _Series(), _Series()
        last = (0.0, 0.0, 0.0)
        for b in range(n_b):
            f = ft(b)
            t = P.tile(G, wid, f) if P.is_open(G, f) else None
            if t is not None:
                last = (t[0], 0.0, t[1])
            loc.add(last)
            scl.add(t[3] if t is not None else 0.0)
        _key_object(root, loc=loc, scale=scl)
        furnish(f"{GRID_PREFIX}grid.{wid}",
                lambda f, w=wid: P.window_chrome(G, w, f), root)
        meta["windows"][wid]["furniture"] = root.name
    broot = bpy.data.objects.new(f"{GRID_PREFIX}grid.banner", None)
    broot.location = (0.0, -1.0, 0.0)
    gcol.objects.link(broot)
    furnish(f"{GRID_PREFIX}grid.banner",
            lambda f: P.banner_chrome(G, f) if P.is_open(G, f) else [],
            broot)
    # ── what is drawn on the screen ──────────────────────────────────
    ss = _grid_scene(bpy, sc, f"{GRID_PREFIX}screen")
    ss.camera = sc.camera
    scol = bpy.data.collections.new(f"{GRID_PREFIX}screen cards")
    ss.collection.children.link(scol)
    for ob in screen_objs:
        scol.objects.link(ob)
    ss.collection.objects.link(sc.camera)
    # ── the compositor ───────────────────────────────────────────────
    if bpy.app.version >= (5, 0, 0):
        tree = bpy.data.node_groups.new("PAM grid", "CompositorNodeTree")
        tree.interface.new_socket(name="Image", in_out="OUTPUT",
                                  socket_type="NodeSocketColor")
        sc.compositing_node_group = tree
        out = tree.nodes.new("NodeGroupOutput")
    else:
        sc.use_nodes = True
        tree = sc.node_tree
        for nd in list(tree.nodes):
            tree.nodes.remove(nd)
        out = tree.nodes.new("CompositorNodeComposite")
    sc.render.use_compositing = True

    def over(name, back, fore, series):
        ao = tree.nodes.new("CompositorNodeAlphaOver")
        ao.name = ao.label = name
        colors = [i for i in ao.inputs if i.type == "RGBA"]
        fac = next(i for i in ao.inputs if i.type == "VALUE")
        tree.links.new(back, colors[0])
        tree.links.new(fore, colors[1])
        series.key(lambda v: setattr(fac, "default_value", v),
                   lambda f: fac.keyframe_insert("default_value", frame=f))
        meta["nodes"][name] = list(ao.inputs).index(fac)
        return ao.outputs[0]

    opened = _Series()
    for b in range(n_b):
        opened.add(1.0 if P.is_open(G, ft(b)) else 0.0)
    rl = tree.nodes.new("CompositorNodeRLayers")
    rl.scene = sc
    rl.name = rl.label = "stage"
    rgb = tree.nodes.new("CompositorNodeRGB")
    rgb.outputs[0].default_value = hex_rgba(G["background"])
    cur = over("grid background", rl.outputs["Image"], rgb.outputs[0],
               opened)
    for ns, tag, fac in layers:
        nd = tree.nodes.new("CompositorNodeRLayers")
        nd.scene = ns
        nd.name = nd.label = tag
        cur = over(f"{tag} over", cur, nd.outputs["Image"], fac)
    for ns, tag in ((gs, f"{GRID_PREFIX}grid"), (ss, f"{GRID_PREFIX}screen")):
        nd = tree.nodes.new("CompositorNodeRLayers")
        nd.scene = ns
        nd.name = nd.label = tag
        cur = over(f"{tag} over", cur, nd.outputs["Image"], opened)
    tree.links.new(cur, out.inputs[0])
    if tree.animation_data and tree.animation_data.action:
        for fc in _fcurves(tree.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
    try:
        bpy.context.window.scene = sc
    except Exception:
        pass
    sc["pam_grid"] = json.dumps(meta)
    return stats



def hold_wide_camera(T):
    """Replace the camera track with the widest framing it uses (the
    earliest one on a tie), held for the whole film."""
    states = [T.get("camera_initial")] + [m[k] for m in T.get("camera", [])
                                          for k in ("from", "to")]
    states = [c for c in states if c]
    if not states:
        return
    # keep PAM's camera: cards are placed by where they sit in its frame
    T["camera_manim_initial"] = T.get("camera_initial")
    T["camera_manim"] = list(T.get("camera", []))
    wide = max(states, key=lambda c: c["width"] + 1e-6 * (c is states[0]))
    T["camera_initial"] = {"center": list(wide["center"]),
                           "width": wide["width"]}
    T["camera"] = []


def build(trace_path, out_path, opt=None):
    import bpy
    opt = opt or Options()
    T = load_trace(trace_path)
    T["_floor_lift"] = opt.floor_lift
    if opt.camera == "wide":
        hold_wide_camera(T)
    rates = load_rates(T)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = opt.fps
    sc.frame_start = 1
    # trace frame f is keyed on frame 1 + f * fps / 15 (1 + 2f at 30
    # fps); the film is as long as Manim's: its last frame is the one
    # after the last keyed frame (at 30 fps, frame 2N for N trace frames)
    sc.frame_end = max(1, int(round(T["duration"] * opt.fps)))
    sc.render.resolution_x, sc.render.resolution_y = opt.res
    native = verify_native(bpy, rates, opt)

    # world / background color (sRGB hex from Manim -> linear)
    world = bpy.data.worlds.new("World")
    sc.world = world
    if bpy.app.version < (5, 0, 0):              # always on in Blender 5+
        world.use_nodes = True
    bgs = T.get("background") or [[0.0, "#000000"]]
    for k, (t, hx) in enumerate(bgs):
        rgb = hex_rgba(hx)[:3]
        world.color = rgb
        try:
            world.node_tree.nodes["Background"].inputs["Color"].default_value = rgb + (1.0,)
        except Exception:
            pass
        if len(bgs) > 1:
            world.keyframe_insert("color", frame=1.0 if k == 0 else frame_of(t, opt.fps))
    if len(bgs) > 1 and world.animation_data:
        for fc in _fcurves(world.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "CONSTANT"
    bg_rgb = hex_rgba(bgs[0][1])[:3]

    setup_look(bpy, sc, T, opt, bg_rgb)
    try:
        sc.view_settings.view_transform = "Standard"   # keep Manim's colors
    except Exception:
        pass

    # Render straight to an H.264 MP4 next to the .blend (Blender 3.x-5.x).
    im = sc.render.image_settings
    if "media_type" in im.bl_rna.properties:      # Blender 5.x
        im.media_type = "VIDEO"
    else:                                         # Blender 3.x / 4.x
        im.file_format = "FFMPEG"
    sc.render.ffmpeg.format = "MPEG4"
    sc.render.ffmpeg.codec = "H264"
    sc.render.ffmpeg.constant_rate_factor = "HIGH"
    stem = os.path.splitext(os.path.basename(out_path))[0]
    sc.render.filepath = "//" + stem + "_"     # "//" = folder of the .blend

    # orthographic camera tracking the Manim frame; tilted down a little
    # in wide shots (except in the flat look) so the floor and the
    # shadows read as 3D, and level in close shots (tilt_for_width)
    tilt = 0.0 if opt.look == "flat" else math.radians(opt.tilt)
    cd = bpy.data.cameras.new("Cam")
    cd.type = "ORTHO"
    cd.clip_end = 1000.0
    cam = bpy.data.objects.new("Cam", cd)
    cam.rotation_euler = (math.pi / 2 - tilt, 0, 0)
    ylift = CAM_DIST * math.sin(tilt)
    cam.location = (0.0, -CAM_DIST * math.cos(tilt), ylift)
    sc.collection.objects.link(cam)
    sc.camera = cam
    ck = assemble_camera(T, rates, opt, native)
    apply_keys(bpy, cam, "location",
               [(0, 0, lambda v: v), (1, 4, lambda v: v),
                (2, 5, lambda v: v)], ck)
    apply_keys(bpy, cam, "rotation_euler", [(0, 3, lambda v: v)], ck)
    apply_keys(bpy, cd, "ortho_scale", [(0, 2, lambda v: v)], ck)

    # hands held on props go where the props are built (see the module
    # docstring); this must happen before the characters are keyed
    contacts = apply_prop_contacts(T, rates, opt) if opt.props else {}

    bone_me = unit_bone_mesh(bpy)
    ball_me = unit_ball_mesh(bpy)
    stats = {}
    mouth_mat = [None]          # made on first use
    animal_replay = [None]      # (Phase C5a) made on first use
    all_empties = {}
    ob_builder = OverlayBuilder(bpy, sc, T, rates, opt, tilt, all_empties) \
        if (opt.overlays or opt.labels) and opt.look != "flat" else None
    if ob_builder is not None:
        sids, kinds = [], {}
        if opt.overlays:
            for o in T.get("overlays") or []:
                if not o.get("shape"):
                    continue
                sids.append(o["shape"])
                if o["kind"] == "card":
                    parts = ((T.get("shapes") or {}).get(o["shape"])
                             or {}).get("parts") or []
                    # a card that fades and is one filled shape (a
                    # screen_fade) is what it shows, not the panel
                    # behind a caption: it keeps its fill
                    kinds[o["shape"]] = "fade" if (
                        o.get("opacity") and len(parts) == 1) else "card"
                elif o["kind"] == "face":
                    kinds[o["shape"]] = ("face", (-o["offset"][0],
                                                  -o["offset"][1]))
        if opt.labels:
            for rows in (T.get("looks") or {}).values():
                lb = rows[0][1].get("label") if rows else None
                if lb and lb.get("shape"):
                    sids.append(lb["shape"])
        ob_builder.prebuild(list(dict.fromkeys(sids)), kinds)
    for name, info in T["cast"].items():
        joints = info["joints"]
        if name not in T["initial"] or not T["initial"][name]:
            continue
        sf = figure_scale(T, name)
        col = bpy.data.collections.new(name)
        sc.collection.children.link(col)
        mat = material(bpy, f"{name}_mat", hex_rgba(info["color"]))
        root = bpy.data.objects.new(f"{name}", None)
        col.objects.link(root)
        keys, nbake = assemble_character(name, T, rates, opt, native)
        stats[name] = {"keys": len(keys.f), "baked": nbake}
        # a dog, a cat or a quadruped build; a cat and a build get their
        # body, ears, face and tail below (Phase C5a)
        is_dog = info.get("class") in ("DogGraph", "CatGraph",
                                       "QuadrupedGraph") + SEA_CLASSES
        animal = info.get("animal") if opt.look != "flat" else None
        # (the skeleton an animal's body hides: a four-legged one's)
        animal4 = animal if animal and animal.get("family") in (
            "quadruped", "cat") else None
        # (Phase C5b) a sea creature: none of its skeleton is built
        sea = bool(animal) and animal.get("family") in SEA_FAMILIES
        chest = has_chest(joints, opt.look) and not is_dog
        female = is_female(name, info, opt) if chest else False
        if chest and not female and abs(opt.hips - 1.0) > 1e-6:
            narrow_hips(keys, joints, opt.hips)
        # skin (head, neck, arms, legs) vs clothing (chest, shoulders, hips)
        skin_hex = opt.skin.get(name) or info.get("skin")
        skin = mat
        if skin_hex and opt.look != "flat":
            skin = material(bpy, f"{name}_skin", hex_rgba(skin_hex))
            stats[name]["skin"] = skin_hex
        # the figure's own Manim colors (trace version 4): limb lines,
        # clothed-limb bands (sleeves, trouser legs), the torso
        looks = (T.get("looks") or {}).get(name) or []
        look = looks[0][1] if looks and opt.look != "flat" else {}
        lmats = {}

        def lmat(hx, kind="look"):
            if not hx:
                return mat
            if (kind, hx) not in lmats:
                lmats[kind, hx] = material(bpy, f"{name} {kind} {hx}",
                                           hex_rgba(hx))
            return lmats[kind, hx]
        ecol = {tuple(k.split("-", 1)): v
                for k, v in (look.get("edges") or {}).items()}
        bands = {k: v for k, v in ecol.items() if v.get("band")}
        for (a, b) in ("lshoulder", "torso_left"), ("torso_left", "torso_right"), \
                ("lshoulder", "rshoulder"), ("neck", "lshoulder"), ("lhip", "rhip"):
            if (a, b) in ecol and ecol[a, b].get("color"):
                if ecol[a, b]["color"].lower() != (info["color"] or "").lower():
                    mat = lmat(ecol[a, b]["color"], "torso")
                break
        if not skin_hex:
            skin = mat
        # joint ball radius = thickest bone meeting it (rounded joints)
        jr = {}
        jband = {}
        for a, b in info["edges"]:
            r = edge_radius(a, b, sf, opt.look)
            bd = bands.get((a, b))
            ra = rb = r
            tp = limb_taper(a, b) if opt.look != "flat" else None
            if tp is not None:
                ra, rb = r * tp[0], r * tp[1]
            if bd:
                ra, rb = (w / 2 * BAND_SCALE for w in bd["band"])
                jband.setdefault(a, bd["color"])
                jband.setdefault(b, bd["color"])
            # tapered segments meet at the same radius at each joint
            jr[a] = max(jr.get(a, 0), ra)
            jr[b] = max(jr.get(b, 0), rb)
        empties, meshes = {}, []
        head_ball, head_r = None, HEAD_R * sf
        for ji, j in enumerate(joints):
            e = bpy.data.objects.new(f"{name}.{j}", None)
            e.empty_display_size = 0.08
            e.parent = root
            col.objects.link(e)
            empties[j] = e
            all_empties.setdefault(name, {})[j] = e
            apply_keys(bpy, e, "location",
                       [(0, 2 * ji, lambda v: v), (2, 2 * ji + 1, lambda v: v)],
                       keys)
            if chest and (j in INNER_JOINTS or (opt.hem > 0 and j in HEM_JOINTS)):
                continue                  # hidden inside the chest
            if animal4 and j not in ANIMAL_SHOWN_JOINTS:
                continue                  # inside the animal's body
            if sea:
                continue                  # its parts are built below
            if j == "head":
                r = (info.get("head_radius", 0.28) if opt.look == "flat"
                     or animal else HEAD_R * sf)
            else:
                r = JOINT_R if opt.look == "flat" else jr.get(j, LIMB_R * sf)
                if opt.look != "flat" and j in HINGES:
                    r *= HINGE_SCALE
            ball = bpy.data.objects.new(f"{name}.{j}.ball", ball_me)
            col.objects.link(ball)
            ball.material_slots[0].link = "OBJECT"
            if j in CLOTHED_JOINTS or (not chest and j in INNER_JOINTS):
                ball.material_slots[0].material = mat
            elif j in jband:
                ball.material_slots[0].material = lmat(jband[j], "band")
            else:
                ball.material_slots[0].material = skin
            ball.parent = e
            ball.location = (0, 0, 0)
            ball.scale = (r, r, r)
            if j == "head":
                head_ball, head_r = ball, r
                if animal:
                    # (Phase C5a) the animal's own head color
                    _ac = ((animal.get("spec") or {}).get("colors") or {})
                    _hx = _ac.get("head") or _ac.get("coat") or (
                        (animal.get("style") or {}).get("coat"))
                    if _hx:
                        ball.material_slots[0].material = material(
                            bpy, f"{name} head {_hx}", hex_rgba(_hx))
            else:
                meshes.append(ball)
        if chest and keys.f:
            CV = chest_corner_values(np.array(keys.v), joints, female, sf,
                                     opt.hem)
            ck = KeyList(opt.fps)
            ck.f, ck.v, ck.spec = list(keys.f), list(CV), list(keys.spec)
            corners = {}
            for ci, c in enumerate(CHEST_CORNERS):
                e = bpy.data.objects.new(f"{name}.chest.{c}", None)
                e.empty_display_size = 0.05
                e.parent = root
                col.objects.link(e)
                corners[c] = e
                apply_keys(bpy, e, "location",
                           [(0, 2 * ci, lambda v: v), (2, 2 * ci + 1, lambda v: v)],
                           ck)
            meshes.append(build_chest(bpy, col, name, corners, mat, sf, female))
            if female and opt.bust:
                bk = KeyList(opt.fps)
                bk.f, bk.v, bk.spec = list(keys.f), list(bust_values(CV)), list(keys.spec)
                for bi, side in enumerate(("l", "r")):
                    e = bpy.data.objects.new(f"{name}.bust.{side}", None)
                    e.empty_display_size = 0.05
                    e.parent = root
                    col.objects.link(e)
                    apply_keys(bpy, e, "location",
                               [(0, 2 * bi, lambda v: v), (2, 2 * bi + 1, lambda v: v)],
                               bk)
                    ball = bpy.data.objects.new(f"{name}.bust.{side}.ball", ball_me)
                    col.objects.link(ball)
                    ball.material_slots[0].link = "OBJECT"
                    ball.material_slots[0].material = mat
                    ball.parent = e
                    rb = BUST_R * sf
                    # sits on the chest's front face, flattened front-to-back
                    ball.location = (0, -CHEST_DEPTH * sf / 2, 0)
                    ball.scale = (rb, rb * 0.75, rb * 0.9)
                    meshes.append(ball)
            stats[name]["chest"] = "female" if female else "male"
        for a, b in info["edges"]:
            if a not in empties or b not in empties:
                continue
            if chest and is_torso_edge(a, b):
                continue
            if animal4 and (a, b) in ANIMAL_HIDDEN_EDGES:
                continue                  # the animal's body replaces it
            if sea:
                continue
            bd = bands.get((a, b))
            if bd:
                # clothed limb: a tapered sleeve / trouser leg in the
                # band's color
                ra, rb = (w / 2 * BAND_SCALE for w in bd["band"])
                ob = bpy.data.objects.new(f"{name}.{a}-{b}",
                                          unit_cone_mesh(bpy, rb / max(ra, 1e-4)))
                col.objects.link(ob)
                ob.material_slots[0].link = "OBJECT"
                ob.material_slots[0].material = lmat(bd["color"], "band")
                r = ra
            else:
                tp = limb_taper(a, b) if opt.look != "flat" else None
                if tp is not None:
                    ob = bpy.data.objects.new(
                        f"{name}.{a}-{b}", unit_cone_mesh(bpy, tp[1] / tp[0]))
                else:
                    ob = bpy.data.objects.new(f"{name}.{a}-{b}", bone_me)
                col.objects.link(ob)
                ob.material_slots[0].link = "OBJECT"
                clothed = {a, b} & (TORSO_JOINTS - {"neck"}) or \
                    {a, b} in ({"neck", "lshoulder"}, {"neck", "rshoulder"},
                               {"lhip", "rhip"}, {"lshoulder", "rshoulder"})
                if clothed:
                    ob.material_slots[0].material = mat
                elif skin_hex:
                    ob.material_slots[0].material = skin
                else:
                    ob.material_slots[0].material = lmat(
                        (ecol.get((a, b)) or {}).get("color") or info["color"])
                r = edge_radius(a, b, sf, opt.look)
                if tp is not None:
                    r *= tp[0]
            ob.scale = (r, 1.0, r)
            c1 = ob.constraints.new("COPY_LOCATION")
            c1.target = empties[a]
            c2 = ob.constraints.new("STRETCH_TO")
            c2.target = empties[b]
            c2.rest_length = 1.0
            c2.volume = "NO_VOLUME"
            meshes.append(ob)
        if animal:
            if animal_replay[0] is None:
                import trace_replay as _tr
                animal_replay[0] = _tr.Replay(T)
            stats[name]["animal"] = build_animal(
                bpy, col, name, T, opt, root, ball_me, bone_me, meshes,
                animal_replay[0])
        pam_shoes = [o for o in (T.get("overlays") or [])
                     if o["kind"] == "shoe" and o["char"] == name] \
            if opt.overlays else []
        shoes_default, shoes_pam = {}, []
        if opt.look != "flat" and not is_dog and (opt.shoes or pam_shoes):
            shoes_default, shoes_pam = build_shoes(
                bpy, col, name, empties, sf,
                material(bpy, f"{name}_shoes", hex_rgba(opt.shoes),
                         roughness=0.3) if opt.shoes else None,
                ball_me, T, opt.fps, pam_shoes)
        # visibility: sparse keys, only where it changes
        rows = T["visibility"].get(name, [])
        changes, cur = [], False
        for t, on, _op in rows:
            if bool(on) != cur:
                changes.append((t, bool(on)))
                cur = bool(on)
        first_on = changes[0][0] if changes and changes[0][1] else None
        seq = [(0.0, False)] if first_on is None or first_on > 0 else []
        seq += changes
        if (T["cast"][name].get("animal")
                and (T.get("opacity") or {}).get(name)):
            # (Phase C5a) a cat or a build fades in with FadeIn, so it is
            # on stage a frame or two before it can be seen; show it from
            # the first frame its traced opacity says so, as Manim does
            if animal_replay[0] is None:
                import trace_replay as _tr
                animal_replay[0] = _tr.Replay(T)
            fps_t = int(T.get("fps", 15))
            n_t = int(math.floor(float(T["duration"]) * fps_t + 0.5))
            seq, cur = [(0.0, False)], False
            for f in range(n_t + 1):
                on = animal_replay[0].figure_opacity(name, f) > 0.01
                if on != cur:
                    seq.append((f / fps_t, on))
                    cur = on
        key_visibility(meshes, seq, opt.fps)
        stats[name]["vis_keys"] = len(seq)
        # the head: hidden while a face replaces it (as in Manim)
        hidden = (T.get("head_hidden") or {}).get(name) if opt.overlays else None
        head_seq = combine_vis(seq, hidden) if hidden else seq
        if head_ball is not None:
            key_visibility([head_ball], head_seq, opt.fps)
            label = look.get("label") if opt.labels else None
            if label and ob_builder is not None and label.get("shape"):
                k = head_r / max(float(label.get("head_radius") or 0.28), 1e-3)
                inst = ob_builder.instance(f"{name}.label", label["shape"],
                                           empties["head"])
                if inst is not None:
                    off = label.get("offset") or [0, 0]
                    inst.location = (off[0] * k, -head_r - 0.006, off[1] * k)
                    inst.scale = (k, k, k)
                    key_visibility([inst], head_seq, opt.fps)
                    stats[name]["label"] = label.get("text")
            if opt.mouths and opt.look != "flat" and not is_dog \
                    and not animal:
                if mouth_mat[0] is None:
                    mouth_mat[0] = material(bpy, "mouth",
                                            hex_rgba(MOUTH_COLOR),
                                            roughness=0.9)
                if build_mouth(bpy, col, name, empties["head"], head_r,
                               ball_me, mouth_mat[0], T, opt.fps,
                               head_seq) is not None:
                    stats[name]["mouth"] = len(speech_spans(T, name))
        # shoes: the default pair, except while PAM's own shoes are on
        for side, shoe in shoes_default.items():
            spans = []
            for o in pam_shoes:
                if o.get("slot") == f"shoe_{side}":
                    rows = o.get("visibility") or []
                    spans += [(t, rows[i + 1][0] if i + 1 < len(rows)
                               else T["duration"])
                              for i, (t, on, *_) in enumerate(rows) if on]
            key_visibility([shoe], subtract_spans(seq, spans), opt.fps)
        for shoe, rows in shoes_pam:
            key_visibility([shoe], combine_vis(
                seq, [[t, not on] for t, on, *_ in rows] or None), opt.fps)
        # a figure that fades in or out (its "opacity", trace version 5):
        # everything in its collection fades with it
        fades = (T.get("opacity") or {}).get(name)
        if fades:
            stats[name]["faded"] = fade_objects(
                bpy, list(col.objects), fades, opt.fps, name, rates)

    pstats = build_props(bpy, sc, T, rates, opt, native, all_empties) \
        if opt.props else {}
    if opt.props and pstats:
        hands = hands_to_load(bpy, T, rates, opt, all_empties)
        if hands:
            pstats["hands on a shoulder load (frames)"] = hands
    ostats = ob_builder.build() if ob_builder is not None and opt.overlays \
        else {}
    nb = build_bubbles(bpy, sc, T, rates, opt, native, tilt) if opt.bubbles else 0
    # (Phase C6a) the meeting grid: a scene per window, composited
    gstats = build_grid(bpy, sc, T, rates, opt) \
        if T.get("grid") and opt.grid else None

    # (Milestone 10b) the human armatures, only when asked for
    astats = build_armatures(bpy, sc, T, rates, opt) if opt.armatures \
        else None
    # (Milestone 12e) the finished people, only when asked for
    if opt.people:
        stats["_people"] = build_people(bpy, sc, T, rates, opt)
        print("people:", stats["_people"])
    # (Milestone 11b.2) the quadruped armatures, only when asked for
    if opt.quadrupeds:
        stats["_quadrupeds"] = build_quadrupeds(bpy, sc, T, rates, opt)
        print("quadrupeds:", stats["_quadrupeds"])
        if opt.people:                  # (Milestone 12g) riders astride
            from library.blender.human import astride
            stats["_astride"] = astride.seat(
                bpy, T, list(stats["_people"]), opt,
                (_fcurve, write_fcurve, key_visibility))
            print("astride:", stats["_astride"])

    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out_path))
    print(f"wrote {out_path}: {len(T['cast'])} characters, {len(pstats)} props, "
          f"{nb} speech bubbles, "
          f"{sc.frame_end} frames @ {opt.fps} fps, look={opt.look}, "
          f"engine={sc.render.engine} (trace v{T.get('trace_version', 1)})")
    print("native easings:", {k: (v[0], v[1], round(v[2], 4))
                              for k, v in native.items()})
    print("keys:", stats)
    if pstats:
        print("props:", pstats)
    if contacts:
        print("prop contacts:", contacts)
    if ostats:
        print("overlays:", ostats)
    if gstats:
        print("grid:", gstats)
    if astats:
        print("armatures:", astats)
        stats["_armatures"] = astats
    return stats


def build_armatures(bpy, sc, T, rates, opt):
    """(Milestone 10b) Build and key the 10a armatures of the people
    --armatures names (library/blender/human/importer.py), from the same
    joints as their rigid figures: sample_character on every Blender
    frame, with the hips narrowed when the rigid figure's are."""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    from library.blender.human import importer
    names = importer.asset_names(T, opt.armatures)

    def sample(name, frames):
        info = T["cast"][name]
        joints = info["joints"]
        X = sample_character(name, T, rates, opt, frames)
        if has_chest(joints, opt.look) and not is_female(name, info, opt) \
                and abs(opt.hips - 1.0) > 1e-6:
            li, ri = joints.index("lhip"), joints.index("rhip")
            mid = (X[:, li] + X[:, ri]) / 2
            X[:, li] = mid + (X[:, li] - mid) * opt.hips
            X[:, ri] = mid + (X[:, ri] - mid) * opt.hips
        return X

    stats = importer.add_armatures(bpy, sc, T, opt, names, sample,
                                   key_visibility, _fcurve, write_fcurve,
                                   rates, lift_obstacles(T, opt))
    note_tilt(stats, opt, T)
    return stats


def build_people(bpy, sc, T, rates, opt):
    """(Milestone 12e) Show the people --people names as finished people
    (library/blender/human/people.py) in place of the rigid figures, from
    the same joints: sample_character on every Blender frame."""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    from library.blender.human import people
    names = people.names_of(T, opt.people)
    sched = floor_schedule(T) or [(0.0, ground_level(T))]

    # every height the film has a floor at: a person stands on the one that
    # is nearest (Scene 6 of Abraham and Isaac has the cave far below)
    floors = sorted({g for _, g in sched if g is not None})
    return people.add_people(
        bpy, sc, T, rates, opt, names,
        lambda name, frames: sample_character(name, T, rates, opt, frames),
        (_fcurve, write_fcurve, key_visibility), floors,
        sys.modules[__name__])


def animal_visibility(T, name, replay):
    """[(t, shown)] for animal *name*, as the rigid animal is keyed: from
    the first frame its traced opacity shows it (it fades in, so it is
    on stage a frame or two before it can be seen), else from its
    visibility rows."""
    rows = T["visibility"].get(name, [])
    changes, cur = [], False
    for t, on, _op in rows:
        if bool(on) != cur:
            changes.append((t, bool(on)))
            cur = bool(on)
    first_on = changes[0][0] if changes and changes[0][1] else None
    seq = [(0.0, False)] if first_on is None or first_on > 0 else []
    seq += changes
    if (T.get("opacity") or {}).get(name):
        fps_t = int(T.get("fps", 15))
        n_t = int(math.floor(float(T["duration"]) * fps_t + 0.5))
        seq, cur = [(0.0, False)], False
        for f in range(n_t + 1):
            on = replay.figure_opacity(name, f) > 0.01
            if on != cur:
                seq.append((f / fps_t, on))
                cur = on
    return seq


def build_quadrupeds(bpy, sc, T, rates, opt):
    """(Milestone 11b.2) Build and key the 11b.1 armatures of the animals
    --quadrupeds names (library/blender/quadruped/importer.py), from the
    same joints as their rigid builds: sample_character on every Blender
    frame.  The soles reach the floor this builder lays (LIMB_R * 0.6
    under the joints' ground).  With --parity the animals stay in the
    picture plane unless --quadruped-lanes says otherwise."""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import trace_replay
    from library.blender.quadruped import importer
    names = importer.asset_names(T, opt.quadrupeds)
    R = trace_replay.Replay(T)
    opt.quadruped_drop = LIMB_R * 0.6
    if opt.parity and not opt.quadruped_lanes:
        opt.quadruped_lanes = ",".join(f"{n}=0" for n, _ in names)
    roots = {n: bpy.data.objects[n] for n in T["cast"]
             if n in bpy.data.objects}
    rigid = {n: [o for o in bpy.data.collections[n].objects
                 if o.type in ("MESH", "CURVE", "FONT")]
             for n, _ in names}
    vis = {n: animal_visibility(T, n, R) for n, _ in names}
    sched = floor_schedule(T) or [(0.0, ground_level(T))]

    def floor_at(t):
        g = sched[0][1]
        for ts, gs in sched[1:]:
            if ts <= t + 1e-6:
                g = gs
        return None if g is None else g - LIMB_R * 0.6

    def fade(objs, tag):
        return fade_objects(bpy, objs, (T.get("opacity") or {})[tag[:-5]],
                            opt.fps, tag, rates)

    skins = importer.skin_names(names, opt.quadruped_skins)
    stats = importer.add_quadrupeds(
        bpy, sc, T, opt, names,
        lambda name, frames: sample_character(name, T, rates, opt, frames),
        key_visibility, roots, rigid, vis, fade, floor_at)
    for name, asset in skins:
        stats[name]["skin"] = importer.dress(sc, R, name, asset)
    if skins and not opt.parity:
        last = int(math.floor(float(T["duration"]) * T.get("fps", 15) + 0.5))
        seated = importer.seat_on_head(
            bpy, T, {n: stats[n]["lane"] for n, _ in skins}, opt.fps, last)
        if seated:
            stats["_on_head"] = seated
    return stats


def note_tilt(stats, opt, T):
    """(Milestone 10d) A lifted joint keeps its world x and z, so it
    projects onto its traced position under a level camera (--tilt 0,
    or --look flat).  The default camera looks down by --tilt degrees
    in wide shots (tilt_for_width), and under it anything off the
    plane y = 0 is drawn depth * sin(tilt) up or down the screen: the
    lifted joints too.  Record the most that can be, for each person,
    as lift["screen_shift"] (scene units, at the full tilt), and say
    so once."""
    tilt = 0.0 if opt.look == "flat" else math.radians(opt.tilt)
    worst = 0.0
    for st in stats.values():
        lift = st.get("lift")
        if not lift:
            continue
        deep = max(abs(lift["depth"][0]), abs(lift["depth"][1]))
        lift["screen_shift"] = round(deep * math.sin(abs(tilt)), 4)
        worst = max(worst, lift["screen_shift"])
    if worst > 0:
        c0 = T.get("camera_initial") or (T["camera"][0]["from"]
                                         if T.get("camera") else None)
        width = c0["width"] if isinstance(c0, dict) else \
            (c0[2] if c0 else T["frame"]["width"])
        print(f"NOTE: --lift with the camera tilted {opt.tilt:g} degrees: a "
              f"lifted joint is drawn up to {worst:.3f} units "
              f"({worst * opt.res[0] / width:.1f} pixels at the opening "
              f"shot's framing) from its traced position in wide shots. "
              f"Build with --tilt 0 for an exact projection.")


def lift_obstacles(T, opt):
    """(Milestone 10d) What a lifted limb is checked against
    (importer.lift_report): the rigid figure's limb radius and chest
    slab, and the chairs, desks and tables of the trace as boxes, each
    where this builder puts it: across and up where the trace has it on
    that frame, raised or lowered onto the floor as the builder does it
    (PropPlan.dz), and as deep as the builder makes it (PropPlan.depth
    and dsize).  None without --lift."""
    if not opt.lift:
        return None
    import trace_replay
    R = trace_replay.Replay(T)
    fps_t = float(T.get("fps", 15))
    plans = [p for p in make_prop_plans(T)
             if p.kind in ("desk", "table", "chair")]

    def boxes(b):
        f = int(math.floor((b - 1) * fps_t / opt.fps + 1e-6))
        out = []
        for plan in plans:
            p = R.prop(plan.rec, f)
            if not p["visible"] or not p["box"]:
                continue
            cx, cz, w, h = p["box"][:4]
            cz += plan.dz
            y, d = plan.depth, plan.dsize
            out.append((str(plan.rec.get("name") or plan.rec.get("id")),
                        (cx - w / 2, y - d / 2, cz - h / 2),
                        (cx + w / 2, y + d / 2, cz + h / 2)))
        return out

    return {"limb_r": LIMB_R, "chest_depth": CHEST_DEPTH,
            "chest_pad": CHEST_PAD / 2, "boxes": boxes}


if __name__ == "__main__":
    tp, op, o = parse_args(sys.argv)
    build(tp, op, o)
