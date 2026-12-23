"""
pam/introductions.py — names that float over a head, once.

(Milestone 11a.)  A film that turns introductions on draws no name on a
character's head.  The first time a character is in the shot, its name
is drawn above its head, holds, and fades out; from then on the head is
blank.  Words printed on a prop (the napkin's "NAPKIN") can be tied to a
character: they stay on the prop and fade on the same frames as that
character's name.

The step, at the top of a scene (``fountain2pam.py --project`` writes
it from the project's ``"introductions"`` setting)::

    {"action": "introductions",
     "who": ["kemuel", "zophar"],        # introduced in this scene
     "hold": 2.5, "fade": 1.0,           # seconds (the defaults)
     "with": {"kemuel_napkin": "kemuel"}}

``who`` lists the characters this scene may introduce; without it,
every character of the scene is introduced.  A character is introduced
when it is drawn, its whole head is inside the camera frame, and the
name over it is inside the frame from side to side (not merely on
stage: Kemuel is on stage from frame 39 of *Balak*, Scene 1, and in the
shot around frame 200).  The name's time
runs only on frames
where the character is in the shot: if a cut takes the character away
during the hold, the name comes back with it and holds for what was
left; if it is taken away during the fade, the introduction is over.

Two characters with the same name on their heads (``angel`` and
``angel_pov``) are one character here: there is one introduction for
the name, on whichever of them is in the shot.  A character with no
name on its head (an animal, an extra) is never introduced.

Where the name sits.  Its bottom is 0.10 above the head, or above
whatever the character wears on its head (a crown, a cap), and it is
centered on the head.  Three keys move it:

* ``"offset": {"angel_pov": [-0.3, 0.0]}`` moves one character's name
  by that much (stage units, for a head of the usual size), for a name
  that would touch something beside it;
* ``"clear": {"isaac": ["barbell"]}`` names props the character
  carries: on every frame the name sits above any of them that is over
  the head and under the name, and comes back down with it;
* ``"groups": {"Guards": ["guard1", "guard2"]}`` gives several
  characters one name, centered over them all and above the highest of
  them, shown when all of them are in the shot.  Their own names are
  not used.

``"after": {"guard1": "balak"}`` holds a name back until another
character's name has finished, so that two names do not compete.

A printed prop named under ``with`` is blank in a scene that does not
introduce its character.  ``{"action": "introduce", "prop": NAME}``
shows its words again (hold, then fade), and ``{"action": "introduce",
"who": NAME}`` floats a name again.

What is drawn changes only where the step is: a scene without it plays
exactly as before.
"""
import numpy as np

FPS = 15
HOLD = 2.5                  # seconds at full strength
FADE = 1.0                  # seconds fading out
FONT_SIZE = 20              # of the floating name, for a head of the
HEAD_RADIUS = 0.28          # usual size (it grows with the head)
GAP = 0.10                  # between the head and the name, likewise
INK = "#1d1d1d"
Z_INDEX = 995               # over figures, clothes and props; under bubbles
KEYS = ("who", "hold", "fade", "with", "font_size", "color",
        "offset", "clear", "groups", "after", "display")


# ── what needs no Manim ──────────────────────────────────────────────────

def frames(seconds):
    """A duration as a whole number of frames (at least one)."""
    return max(1, int(round(float(seconds) * FPS)))


def strength(age, hold_f, fade_f):
    """How opaque a name is *age* frames after it appeared: 1.0 through
    the hold, then down to 0.0 in a straight line; 0.0 from frame
    ``hold_f + fade_f`` on."""
    if age <= hold_f:
        return 1.0
    return max(0.0, 1.0 - (age - hold_f) / float(fade_f))


def head_in_frame(center, radius, cam_center, cam_w, cam_h):
    """Is the whole head (a circle) inside the camera frame?"""
    return (abs(center[0] - cam_center[0]) <= cam_w / 2.0 - radius
            and abs(center[1] - cam_center[1]) <= cam_h / 2.0 - radius)


def first_scenes(scene_names, used, labels):
    """Which scene introduces whom.  *scene_names* in film order;
    *used* maps a scene to the characters its steps name; *labels* maps
    a character to the name on its head ("" or None for none).  Returns
    ``{scene: [characters]}``: every character that has a name and whose
    name has not been used by an earlier scene.  Characters that share a
    name are listed together, in the scene where the first of them
    appears (the player introduces whichever is in the shot first)."""
    out, seen = {}, set()
    for sc in scene_names:
        here = [c for c in used.get(sc, ()) if (labels.get(c) or "").strip()]
        new = {(labels[c] or "").strip() for c in here} - seen
        out[sc] = sorted(c for c in here
                         if (labels[c] or "").strip() in new)
        seen |= new
    return out


def check_step(step):
    """Problems with an ``introductions`` step, as a list of strings."""
    bad = []
    who = step.get("who")
    if who is not None and not (isinstance(who, list) and all(
            isinstance(w, str) for w in who)):
        bad.append("'who' must be a list of character names")
    for k in ("hold", "fade"):
        v = step.get(k)
        if v is not None and (isinstance(v, bool) or not isinstance(
                v, (int, float)) or v < 0 or (k == "fade" and v == 0)):
            bad.append(f"'{k}' must be a number of seconds"
                       + (" above 0" if k == "fade" else ""))
    w = step.get("with")
    if w is not None and not (isinstance(w, dict) and all(
            isinstance(a, str) and isinstance(b, str) for a, b in w.items())):
        bad.append("'with' must map a prop to a character")
    display = step.get("display", {})
    if not isinstance(display, dict) or not all(
            isinstance(k, str) and isinstance(v, str) and v.strip()
            for k, v in display.items()):
        bad.append("'display' must map characters to nonempty text")
    off = step.get("offset")
    if off is not None and not (isinstance(off, dict) and all(
            isinstance(k, str) and isinstance(v, (list, tuple))
            and len(v) == 2 and all(isinstance(x, (int, float))
                                    and not isinstance(x, bool) for x in v)
            for k, v in off.items())):
        bad.append("'offset' must map a character to [dx, dy]")
    for key, what in (("clear", "a list of props"),
                      ("groups", "a list of characters")):
        v = step.get(key)
        if v is not None and not (isinstance(v, dict) and all(
                isinstance(k, str) and isinstance(x, list) and x
                and all(isinstance(i, str) for i in x)
                for k, x in v.items())):
            bad.append(f"'{key}' must map a "
                       f"{'character' if key == 'clear' else 'name'} to "
                       f"{what}")
    g = step.get("groups")
    if isinstance(g, dict) and not bad:
        seen = [c for cs in g.values() for c in cs]
        if len(seen) != len(set(seen)):
            bad.append("'groups': a character is in two groups")
    a = step.get("after")
    if a is not None and not (isinstance(a, dict) and all(
            isinstance(k, str) and isinstance(v, str) for k, v in a.items())):
        bad.append("'after' must map a character to a character")
    return bad


def group_labels(labels, groups):
    """*labels* (character -> the name on its head) with the members of
    every group given the group's name."""
    out = dict(labels)
    for name, members in (groups or {}).items():
        for c in members:
            out[c] = name
    return out


def name_base(tops, clear_boxes, span):
    """The height a name's bottom rests on, before the gap: the highest
    of *tops* (the heads and what is worn on them) and of the tops of
    the *clear_boxes* ``(x0, x1, top)`` that lie under the name's
    *span* ``(x0, x1)``."""
    base = max(tops)
    for x0, x1, top in clear_boxes:
        if x1 > span[0] and x0 < span[1] and top > base:
            base = top
    return base


# ── the words printed on a prop ──────────────────────────────────────────

def printed(mob):
    """The members of *mob* that are printed words (pam/wardrobe.py
    marks them ``pam_print``)."""
    return [m for m in mob.get_family()
            if getattr(m, "pam_print", False) and len(m.points)]


def cloth_opacity(mob):
    """How opaque the prop itself is: its first drawn part that is not
    printed words."""
    for m in mob.get_family():
        if len(m.points) and not getattr(m, "pam_print", False):
            try:
                return float(m.get_fill_opacity())
            except Exception:
                return 1.0
    return 1.0


# ── the scene's introductions ────────────────────────────────────────────

class Introductions:
    """One scene's introductions.  ``start`` reads the step; the player
    calls ``tick`` on every frame Manim draws (PAMPlayer.update_self),
    after the figures have moved."""

    def __init__(self, scene, cast, prop_mob=None, headgear=None):
        self.scene = scene
        self.cast = cast                 # the player's {name: {"fig", ...}}
        self.prop_mob = prop_mob or (lambda name: None)
        # what a character wears on its head, as mobjects
        self.headgear = headgear or (lambda cname: [])
        self.offset, self.clear = {}, {}
        self.groups, self.after = {}, {}
        self.on = False
        self.labels = {}                 # character -> the name it had
        self.who = None                  # may be introduced (None: all)
        self.names = {}                  # name -> its state (see _state)
        self.prints = {}                 # prop -> {"char", "age"}
        self.shown_on = {}               # name -> first frame shown
        self.last_f = None
        self._dims = {}                  # the size of a name, once made
        self._ticking = False
        self.hold_f, self.fade_f = frames(HOLD), frames(FADE)
        self.font_size, self.color = FONT_SIZE, None

    # ── the step ──────────────────────────────────────────────────────
    def start(self, step):
        bad = check_step(step)
        for msg in bad:
            print(f"PAMPlayer: introductions — {msg}; the step is played "
                  f"with its defaults.")
        ok = not bad
        self.on = True
        hold = step.get("hold", HOLD) if ok else HOLD
        self.hold_f = int(round(float(hold) * FPS))
        self.fade_f = frames(step["fade"] if ok and "fade" in step else FADE)
        self.font_size = float(step.get("font_size") or FONT_SIZE)
        self.color = step.get("color")
        who = step.get("who") if ok else None
        self.who = None if who is None else set(who)
        self.prints = {p: {"char": c, "age": None}
                       for p, c in ((step.get("with") or {}) if ok
                                    else {}).items()}
        for key in ("offset", "clear", "groups", "after", "display"):
            setattr(self, key, dict(step.get(key) or {}) if ok else {})
        self._blank()
        self.labels = group_labels(self.labels, self.groups)
        self._watch()

    def _blank(self):
        """Take the name off every head, and remember it."""
        for cname, rec in self.cast.items():
            style = rec.get("style") or {}
            label = (style.get("head_label") or "").strip()
            if label:
                self.labels[cname] = label
                rec["style"] = dict(style, head_label="")
            fig = rec.get("fig")
            if fig is not None:
                self._blank_fig(cname, fig)

    def _blank_fig(self, cname, fig):
        head = getattr(fig, "dots", {}).get("head")
        subs = getattr(head, "submobjects", None) or []
        if len(subs) < 2:
            return
        lbl = subs[1]
        if not lbl.family_members_with_points():
            return
        text = (getattr(lbl, "text", "") or "").strip()
        if text and cname not in self.labels:
            self.labels[cname] = text
        from manim import VMobject
        empty = VMobject()
        empty.text = ""
        head.submobjects[1] = empty

    def _state(self, name):
        st = self.names.get(name)
        if st is None:
            st = self.names[name] = {"age": None, "tag": None, "char": None,
                                     "done": False, "only": None}
        return st

    def _members(self, name):
        """The characters of group *name* that are in the cast, or None
        when it is not a group."""
        if name not in self.groups:
            return None
        return [c for c in self.groups[name] if c in self.cast]

    def _candidates(self, name, st):
        if st["only"] is not None:
            return [st["only"]]
        members = self._members(name)
        if members is not None:
            ok = members and all(self.who is None or c in self.who
                                 for c in members)
            return members[:1] if ok else []
        return [c for c in self.cast
                if self.labels.get(c) == name
                and (self.who is None or c in self.who)]

    def _open(self):
        """The names still to be introduced, or being introduced."""
        out = []
        for name in dict.fromkeys(self.labels.values()):
            st = self._state(name)
            if not st["done"] and self._candidates(name, st):
                out.append(name)
        return out

    def _busy(self):
        return bool(self.prints) or bool(self._open())

    def _watch(self):
        """While there is something to do, keep Manim drawing frame by
        frame (a scene with a scene updater has no frozen waits); the
        player calls ``tick`` after its scene updaters."""
        if self._busy() and not self._ticking:
            self.scene.add_updater(self._keep)
            self._ticking = True
        elif self._ticking and not self._busy():
            self.scene.remove_updater(self._keep)
            self._ticking = False

    @staticmethod
    def _keep(dt):
        """A scene updater that does nothing (see ``_watch``)."""

    # ── every frame ───────────────────────────────────────────────────
    def frame(self):
        """The frame Manim draws next."""
        import math
        return int(math.floor(float(self.scene.renderer.time) * FPS + 0.5))

    def tick(self):
        """Called by the player on every frame, after the figures have
        moved and before the frame is drawn."""
        if not self.on or not self._ticking:
            return
        f = self.frame()
        step = 0 if self.last_f is None else max(0, f - self.last_f)
        self.last_f = f
        on_stage = None
        for cname, rec in self.cast.items():
            if rec.get("fig") is not None:
                self._blank_fig(cname, rec["fig"])
        for name in self._open():
            if on_stage is None:
                on_stage = {id(m) for m in
                            self.scene.get_mobject_family_members()}
            self._name(name, f, step, on_stage)
        for pname in self.prints:
            self._print(pname, step)
        self._watch()

    def _in_shot(self, cname, on_stage):
        fig = (self.cast.get(cname) or {}).get("fig")
        if fig is None:
            return False
        head = getattr(fig, "dots", {}).get("head")
        subs = getattr(head, "submobjects", None) or []
        if not subs or (id(subs[0]) not in on_stage
                        and id(head) not in on_stage):
            return False
        circ = subs[0]
        try:
            if float(circ.get_fill_opacity()) < 0.5:
                return False
        except Exception:
            return False
        fr = self.scene.camera.frame
        return head_in_frame(circ.get_center(), circ.width / 2.0,
                             fr.get_center(), fr.width, fr.height)

    def _seen(self, name, cname, on_stage):
        """Is *cname*, the carrier of *name*, in the shot?  For a group,
        are all its members?"""
        members = self._members(name) or [cname]
        return all(self._in_shot(c, on_stage) for c in members)

    def _held_back(self, name):
        """Is *name* waiting for another name to finish (``after``)?"""
        for c in (self._members(name) or
                  [c for c in self.cast if self.labels.get(c) == name]):
            other = self.labels.get(self.after.get(c))
            if other and other != name:
                st = self._state(other)
                if not st["done"] and self._candidates(other, st):
                    return True
        return False

    def _name(self, name, f, step, on_stage):
        st = self._state(name)
        cands = self._candidates(name, st)
        # a name starts where it can be read whole; once started it
        # stays with its head
        carrier = st["char"] if st["char"] in cands and self._seen(
            name, st["char"], on_stage) else next(
                (c for c in cands if self._seen(name, c, on_stage)
                 and (st["age"] is not None or self._fits(c, name))), None)
        if carrier is not None and st["age"] is None \
                and self._held_back(name):
            carrier = None
        if carrier is None:
            self._drop_tag(st)
            if st["age"] is not None and st["age"] >= self.hold_f:
                st["done"] = True           # it was fading: that is all
            return
        if st["age"] is None:
            st["age"] = 0
            self.shown_on.setdefault(name, f)
        elif st["tag"] is not None:
            st["age"] += step               # (else: it comes back as it was)
        if strength(st["age"], self.hold_f, self.fade_f) <= 0.0:
            self._drop_tag(st)
            st["done"] = True
            return
        fig = self.cast[carrier]["fig"]
        if st["tag"] is None or st["char"] != carrier:
            self._drop_tag(st)
            st["tag"], st["char"] = self._tag(fig, self.display.get(carrier, name)), carrier
            self.scene.add(st["tag"])
            fig._name_intro = st["tag"]
        elif getattr(fig, "_name_intro", None) is not st["tag"]:
            fig._name_intro = st["tag"]     # (the figure was rebuilt)
        st["tag"].move_to(self._where(name, carrier, st["tag"].width,
                                      st["tag"].height))
        st["tag"].set_opacity(strength(st["age"], self.hold_f, self.fade_f))

    # ── where a name sits ─────────────────────────────────────────────
    @staticmethod
    def _box(mob):
        """(x0, x1, top) of a mobject that is drawn, else None."""
        try:
            if not mob.family_members_with_points():
                return None
            return (float(mob.get_left()[0]), float(mob.get_right()[0]),
                    float(mob.get_top()[1]))
        except Exception:
            return None

    def _where(self, name, carrier, w, h):
        """The center of *name*'s tag (*w* by *h*) over *carrier*, or
        over all the members of a group: above the heads and what is
        worn on them, above the props to clear, moved by the offset."""
        members = self._members(name) or [carrier]
        heads = [self.cast[c]["fig"].dots["head"][0] for c in members]
        k = (heads[0].width / 2.0) / HEAD_RADIUS
        dx, dy = (float(v) for v in self.offset.get(carrier, (0.0, 0.0)))
        x = sum(float(c.get_center()[0]) for c in heads) / len(heads) \
            + dx * k
        tops = [float(c.get_top()[1]) for c in heads]
        boxes = []
        on_stage = None
        for c in members:
            for mob in self.headgear(c):
                b = self._box(mob)
                if b is not None:
                    tops.append(b[2])
            for pname in self.clear.get(c, ()):
                mob = self.prop_mob(pname)
                if mob is None:
                    continue
                if on_stage is None:
                    on_stage = {id(m) for m in
                                self.scene.get_mobject_family_members()}
                if id(mob) not in on_stage and not any(
                        id(m) in on_stage for m in mob.get_family()):
                    continue
                b = self._box(mob)
                if b is not None:
                    boxes.append(b)
        base = name_base(tops, boxes, (x - w / 2.0, x + w / 2.0))
        return np.array([x, base + (GAP + dy) * k + h / 2.0, 0.0])

    def _fits(self, cname, name):
        """Would the name over *cname*'s head (or over its group) be
        inside the frame from side to side?  (A character walking in is
        introduced when the name has come in with it.  A shot so tight
        that the name is cut at the top still introduces: it would
        otherwise never do so.)"""
        fig = self.cast[cname]["fig"]
        circ = fig.dots["head"][0]
        key = (cname, name, round(float(circ.width), 4))
        if key not in self._dims:
            tag = self._tag(fig, self.display.get(cname, name))
            self._dims[key] = (float(tag.width), float(tag.height))
        w, h = self._dims[key]
        x = self._where(name, cname, w, h)[0]
        fr = self.scene.camera.frame
        return abs(x - fr.get_center()[0]) <= fr.width / 2.0 - w / 2.0

    def _drop_tag(self, st):
        tag = st["tag"]
        if tag is None:
            return
        self.scene.remove(tag)
        fig = (self.cast.get(st["char"]) or {}).get("fig")
        if fig is not None and getattr(fig, "_name_intro", None) is tag:
            fig._name_intro = None
        st["tag"] = None

    def _tag(self, fig, text):
        from manim import Text
        s = getattr(fig, "s", None) or {}
        circ = fig.dots["head"][0]
        k = (circ.width / 2.0) / HEAD_RADIUS
        tag = Text(text, font=s.get("head_font", "Courier New"),
                   font_size=self.font_size, color=self.color or INK)
        tag.scale(k)
        tag.set_z_index(Z_INDEX)
        return tag

    # ── printed words ─────────────────────────────────────────────────
    def _print(self, pname, step=0):
        """The words on prop *pname*: with their character's name, or on
        their own clock after an ``introduce`` step."""
        st = self.prints[pname]
        mob = self.prop_mob(pname)
        if mob is None:
            return
        words = printed(mob)
        if not words:
            return
        if st["age"] is not None:               # shown by 'introduce'
            op = strength(st["age"], self.hold_f, self.fade_f)
            st["age"] += step
            if op <= 0.0:
                st["age"] = None
                st["spent"] = True
        else:
            name = self.labels.get(st["char"])
            ns = self.names.get(name) if name else None
            if st.get("spent") or name is None:
                op = 0.0
            elif ns is not None and ns["age"] is not None:
                op = 0.0 if ns["done"] else strength(
                    ns["age"], self.hold_f, self.fade_f)
            else:
                # its character is still to come (then the words show),
                # or was introduced in an earlier scene (then they do not)
                op = 1.0 if (ns is None or not ns["done"]) and (
                    self.who is None or st["char"] in self.who) else 0.0
        op *= cloth_opacity(mob)
        for m in words:
            m.set_fill(opacity=op)
            m.pam_print_op = 1.0

    # ── the introduce step ────────────────────────────────────────────
    def introduce(self, step):
        """``{"action": "introduce", "who": NAME}`` or ``"prop": NAME``:
        show a name, or a prop's words, again."""
        if not self.on:
            print("PAMPlayer: introduce — this scene has no "
                  "'introductions' step; nothing to do.")
            return
        pname, cname = step.get("prop"), step.get("who")
        if pname is None and cname is None:
            print("PAMPlayer: introduce — give 'who' or 'prop'.")
            return
        if pname is not None:
            self.prints.setdefault(pname, {"char": None, "age": None})
            self.prints[pname]["age"] = 0
            self._print(pname)
        if cname is not None:
            name = self.labels.get(cname)
            if not name:
                print(f"PAMPlayer: introduce — '{cname}' has no name; "
                      f"nothing to do.")
            else:
                st = self._state(name)
                self._drop_tag(st)
                st.update(age=None, done=False, only=cname, char=None)
        self._watch()

    def report(self):
        """At the end of the scene: whose name was to be shown and never
        was (the character never came into the shot)."""
        missed = [n for n in self._open() if self.names[n]["age"] is None]
        for name in missed:
            cs = self._candidates(name, self.names[name])
            print(f"PAMPlayer: introductions — {', '.join(cs)} "
                  f"('{name}') never came into the shot in this scene; "
                  f"the name was not shown.")
        return missed
