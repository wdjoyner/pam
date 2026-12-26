"""The 11g limits table, as checks on sampled scenes (Milestone 11g).

Every check takes samples (sample.py) and the trace, and returns
findings: {check, row, who, worst, limit, at, over, ok, note}.  "at" is
a Blender frame, "over" the Blender frames past the limit as ranges.
A finding with limit None is a report, not a pass or a fail.

The references, none of them a production solver's answer:

  the trace replay         joints, opacity, facing, size, props, bubbles
  the rig manifests        rest lengths and which points a bone joins
  the trace's events       which frames a cue asked a gait for, who
                           rides whom, what is carried by whom
  a contact schedule       from the trace: a paw in the same place on
                           two trace frames running is standing
"""
import json
import math
from pathlib import Path

import numpy as np

from trace_replay import Replay

ROOT = Path(__file__).resolve().parents[1]           # library/blender
LEGS = ("fl", "fr", "rl", "rr")

LIMITS = dict(
    joint=0.002,          # rows 1, 2: a joint against the replay
    prop=0.005,           # row 1: a prop against the replay
    socket=0.002,         # row 2: inferred mouth, nose, withers, back
    sole=0.005,           # row 2: sole against paw less the drop
    lane=1e-4,
    film_control=0.02,    # row 2, default build: rig against rigid
                          # control (calibrated in 11b.2, see the
                          # quadruped README, "Tolerances")
    bone=0.005,           # row 3: 0.5 % of scaled rest length
    foreleg=2.0,          # row 3: degrees from straight
    scale=1e-4,           # row 3: bone cross scale against traced size
    drift=0.005,          # row 4
    gap=0.005,            # row 4
    seat=0.005,           # row 5
    prop_socket=0.005,    # row 5
    seek=1e-4,            # row 7
)
LANDING = 0.066           # seen in review-11d ("landing"); no limit
SHOULDER = 0.14           # accepted: review-11d/REPORT.md
HEEL = {"shepard": (0.05, 0.14), "donkey": (0.03, 0.08)}   # the same


def ranges(frames):
    out, start, prev = [], None, None
    for b in sorted(int(x) for x in frames):
        if start is None:
            start = prev = b
        elif b == prev + 1:
            prev = b
        else:
            out.append([start, prev])
            start = prev = b
    if start is not None:
        out.append([start, prev])
    return out


def finding(check, row, who, values, frames, limit, note="", lower=False):
    """*values* per Blender frame in *frames* (NaN where not measured).
    lower=True: the limit is a floor, not a ceiling."""
    v = np.asarray(values, dtype=float)
    fr = np.asarray(frames)
    good = np.isfinite(v)
    if not good.any():
        return dict(check=check, row=row, who=who, worst=None, limit=limit,
                    at=None, over=[], frames=0, ok=None, note=note)
    k = int(np.nanargmin(v) if lower else np.nanargmax(v))
    if limit is None:
        bad = np.zeros(len(v), bool)
    elif lower:
        bad = good & (v < limit)
    else:
        bad = good & (v > limit)
    return dict(check=check, row=row, who=who, worst=float(v[k]),
                limit=limit, at=int(fr[k]), over=ranges(fr[bad]),
                frames=int(good.sum()),
                ok=None if limit is None else not bool(bad.any()), note=note)


class Scene:
    """Samples of one build with its trace."""

    def __init__(self, D, T):
        self.D, self.T, self.R = D, T, Replay(T)
        self.meta = D["meta"]
        self.frames = D["frames"]
        self.row = {int(b): i for i, b in enumerate(self.frames)}
        self.fps_t = int(T.get("fps", 15))
        self.per = self.meta["fps"] // self.fps_t
        self.last = int(round(T["duration"] * self.fps_t))
        self._man = {}

    # frames
    def f(self, b):
        return min((int(b) - 1) // self.per, self.last)

    def native(self, b):
        return (int(b) - 1) % self.per == 0

    def b(self, f):
        return 1 + self.per * int(f)

    def span(self, f0, f1):
        return [b for b in range(self.b(f0), self.b(f1) + 1)
                if b in self.row]

    # the trace
    def opacity(self, who, b):
        return self.R.figure_opacity(who, self.f(b))

    def shown(self, who, b):
        return self.opacity(who, b) > 0.01

    def animal(self, who):
        return self.T["cast"][who].get("animal")

    def k(self, who, f):
        return self.R.face(who, f).get("k", self.animal(who)["size"])

    def facing(self, who, f):
        return self.R.face(who, f).get("facing", self.animal(who)["facing"])

    def steps(self):
        out = []
        for e in self.T["events"]:
            if e["event"] != "step":
                continue
            p = e.get("params") or {}
            who = e.get("who") or p.get("who")
            if not isinstance(who, str):
                who = None
            out.append(dict(who=who, action=e["action"], f0=e["frame"],
                            f1=e["frame"] + (e.get("frames") or 0),
                            gait=p.get("gait"), params=p))
        return out

    def gaits(self, kind):
        """[(who, f0, f1)] of the moves the cues asked a gait for."""
        return [(s["who"], s["f0"], s["f1"]) for s in self.steps()
                if s["gait"] == kind and s["f1"] > s["f0"]
                and s["action"] in ("trot_to", "walk_to")
                and s["who"] in self.T["cast"]]

    def rides(self):
        return [c for c in self.T.get("constraints") or []
                if c["type"] == "root_lock" and c.get("target")
                in self.meta["rigs"]]

    # the manifest
    def manifest(self, who):
        asset = self.meta["rigs"][who]["asset"]
        if asset not in self._man:
            self._man[asset] = json.loads(
                (ROOT / asset / "rig.json").read_text())
        return self._man[asset]

    # Blender
    def joints(self, who):
        """{joint: [n, 3]} of a figure's joint empties."""
        J = self.D[f"fig/{who}/joints"]
        return {j: J[:, i] for i, j in enumerate(self.meta["cast"][who])}

    def points(self, who):
        """{point: [n, 3]} of a rig: every bone end."""
        m = self.manifest(who)
        names = self.meta["rigs"][who]["bones"]
        H, Tl = self.D[f"rig/{who}/head"], self.D[f"rig/{who}/tail"]
        P = {}
        for bone in m["bones"]:
            i = names.index(bone["id"])
            P[bone["start"]] = H[:, i]
            P.setdefault(bone["end"], Tl[:, i])
        return P

    def rig_shown(self, who):
        return self.D[f"rig/{who}/shown"][:, 0].astype(bool)

    def screen(self, P):
        """[n, 2] of world points [n, 3]: 0 to 1 across and up the
        frame of the film camera."""
        out = np.full((len(P), 2), np.nan)
        for i in range(len(P)):
            M = np.linalg.inv(self.D["cam"][i])
            q = M[:3, :3] @ P[i] + M[:3, 3]
            w = self.D["ortho"][i]
            out[i] = (q[0] / w + 0.5,
                      q[1] / (w * self.meta["aspect"]) + 0.5)
        return out

    def replay_joints(self, who, rows):
        """[len(rows), J, 2] of the replay on the trace frames of rows."""
        js = self.meta["cast"][who]
        out = np.empty((len(rows), len(js), 2))
        for n, i in enumerate(rows):
            q = self.R.joints(who, self.f(self.frames[i]))
            out[n] = [q[j][:2] for j in js]
        return out


def _xz(a):
    return a[..., [0, 2]]


# ── row 1: the rigid control ─────────────────────────────────────────────

def control_joints(S):
    """A --parity build without the rigs: every joint of every figure
    on screen against the replay, on the trace's own frames."""
    out = []
    nat = [i for i, b in enumerate(S.frames) if S.native(b)]
    for who in S.meta["cast"]:
        rows = [i for i in nat if S.shown(who, S.frames[i])]
        if not rows:
            continue
        got = _xz(S.D[f"fig/{who}/joints"][rows])
        want = S.replay_joints(who, rows)
        err = np.linalg.norm(got - want, axis=2).max(1)
        out.append(finding("control.joint", 1, who, err, S.frames[rows],
                           LIMITS["joint"]))
    return out


def placed_while_shown(S, rec):
    """The existing exemption (tests/test_blender_parity.py): on the
    frames of a prop's first move that starts on the frame the prop
    appears, the trace has the prop where it was built."""
    vis = [row for row in rec.get("visibility") or [] if row[1]]
    moves = rec.get("moves") or []
    if not vis or not moves:
        return range(0)
    f = S.R.f
    if f(moves[0]["t0"]) != f(vis[0][0]):
        return range(0)
    return range(f(moves[0]["t0"]), f(moves[0]["t1"]))


def control_props(S):
    out = []
    nat = [i for i, b in enumerate(S.frames) if S.native(b)]
    for rec in S.R.prop_objects():
        key = f"prop/{rec['id']}/loc"
        if key not in S.D:
            continue
        skip = placed_while_shown(S, rec)
        err = np.full(len(nat), np.nan)
        for n, i in enumerate(nat):
            f = S.f(S.frames[i])
            q = S.R.prop(rec, f)
            if not q["visible"] or "points" in q or f in skip:
                continue
            err[n] = math.dist(_xz(S.D[key][i]), q["box"][:2])
        out.append(finding("control.prop", 1, rec["name"], err,
                           S.frames[nat], LIMITS["prop"]))
    return out


# ── row 2: the articulated rig ───────────────────────────────────────────

def rig_joints(S, limit=None, check="rig.joint"):
    """Rig joints against the replay on the trace's own frames."""
    limit = LIMITS["joint"] if limit is None else limit
    out = []
    for who in S.meta["rigs"]:
        P = S.points(who)
        shown = S.rig_shown(who)
        rows = [i for i, b in enumerate(S.frames)
                if S.native(b) and shown[i]]
        js = S.meta["cast"][who]
        got = np.stack([_xz(P[j][rows]) for j in js], axis=1)
        err = np.linalg.norm(got - S.replay_joints(who, rows), axis=2).max(1)
        out.append(finding(check, 2, who, err, S.frames[rows], limit))
    return out


def rig_control(S):
    """Rig joints against the rigid control's empties in the same file,
    on every frame.  The limit of a default build."""
    out = []
    for who in S.meta["rigs"]:
        P, J = S.points(who), S.joints(who)
        shown = S.rig_shown(who)
        err = np.full(len(S.frames), np.nan)
        d = np.stack([np.linalg.norm(_xz(P[j]) - _xz(J[j]), axis=1)
                      for j in S.meta["cast"][who]], axis=1).max(1)
        err[shown] = d[shown]
        out.append(finding("rig.control", 2, who, err, S.frames,
                           LIMITS["film_control"],
                           "default build: limit calibrated in 11b.2"))
    return out


def rig_inferred(S):
    """The inferred controls, each against something the solver did not
    make: mouth, nose, withers and back against PAM's own points; the
    sole against the paw lowered by the drop; the depth against the
    lane; the cross scale against the traced size."""
    out = []
    for who, info in S.meta["rigs"].items():
        P = S.points(who)
        shown = S.rig_shown(who)
        nat = [i for i, b in enumerate(S.frames) if S.native(b) and shown[i]]
        err = np.zeros(len(nat))
        for n, i in enumerate(nat):
            parts = S.R.animal_points(who, S.f(S.frames[i]))
            for name in ("mouth", "nose", "withers", "back"):
                err[n] = max(err[n], math.dist(
                    _xz(P["socket." + name][i]), parts[name][:2]))
        out.append(finding("rig.socket", 2, who, err, S.frames[nat],
                           LIMITS["socket"]))
        soles = S.D[f"rig/{who}/soles"]                 # n, 4 legs, 4, 3
        c = soles.mean(2)
        sole = np.full(len(S.frames), np.nan)
        level = np.full(len(S.frames), np.nan)
        d = np.zeros(len(S.frames))
        lv = np.zeros(len(S.frames))
        for k, leg in enumerate(LEGS):
            paw = P[leg + "_paw"]
            want = paw - np.array([0.0, 0.0, info["drop"]])
            d = np.maximum(d, np.linalg.norm(c[:, k] - want, axis=1))
            lv = np.maximum(lv, np.ptp(soles[:, k, :, 2], axis=1))
        sole[shown], level[shown] = d[shown], lv[shown]
        out.append(finding("rig.sole", 2, who, sole, S.frames,
                           LIMITS["sole"], "sole center against the paw "
                           "lowered by the support drop"))
        out.append(finding("rig.sole_level", 2, who, level, S.frames,
                           LIMITS["sole"]))
        mid = (P["spine_front"][:, 1] + P["spine_rear"][:, 1]) / 2
        lane = np.full(len(S.frames), np.nan)
        lane[shown] = np.abs(mid - info["lane"])[shown]
        out.append(finding("rig.lane", 2, who, lane, S.frames,
                           LIMITS["lane"]))
    return out


def rig_cues(S):
    """Cue frames and endpoints: the rig turns on the trace's frame,
    shows on the trace's frames, and is where the trace has it on the
    first and last frame of every step of its own."""
    out = []
    for who in S.meta["rigs"]:
        P = S.points(who)
        shown = S.rig_shown(who)
        sh = S.D[f"rig/{who}/shown"]
        nat = [i for i, b in enumerate(S.frames) if S.native(b)]
        vis = np.array([float(shown[i] != S.shown(who, S.frames[i]))
                        for i in nat])
        out.append(finding("rig.visibility", 2, who, vis, S.frames[nat],
                           0, "frames on which the rig shows and the "
                           "trace does not, or the reverse"))
        same = (sh[:, 0] == sh[:, 1]) & (sh[:, 2] == sh[:, 3]) \
            & (sh[:, 0] == sh[:, 2])
        out.append(finding("rig.viewport", 2, who, (~same).astype(float),
                           S.frames, 0, "render and viewport, rig and "
                           "skin, must agree"))
        rows = [i for i in nat if shown[i]]
        turn = np.zeros(len(rows))
        for n, i in enumerate(rows):
            toes = P["fl_toe"][i][0] - P["fl_paw"][i][0]
            want = 1 if S.facing(who, S.f(S.frames[i])) == "right" else -1
            turn[n] = float(toes * want <= 0)
        out.append(finding("rig.facing", 2, who, turn, S.frames[rows], 0,
                           "frames on which the rig faces the other way "
                           "than the trace"))
        ends = sorted({f for s in S.steps() if s["who"] == who
                       for f in (s["f0"], s["f1"])})
        rows = [S.row[S.b(f)] for f in ends
                if S.b(f) in S.row and shown[S.row[S.b(f)]]]
        if rows:
            js = S.meta["cast"][who]
            got = np.stack([_xz(P[j][rows]) for j in js], axis=1)
            err = np.linalg.norm(got - S.replay_joints(who, rows),
                                 axis=2).max(1)
            limit = LIMITS["joint"] if S.meta["rigs"][who]["parity"] \
                else None
            out.append(finding("rig.endpoint", 2, who, err, S.frames[rows],
                               limit, f"{len(rows)} first and last frames "
                               "of its steps"))
    return out


# ── row 3: proportions ───────────────────────────────────────────────────

TRACED = [("spine_rear", "spine_mid"), ("spine_mid", "spine_front"),
          ("spine_front", "neck"), ("neck", "head")] + \
    [(f"{leg}_hip", f"{leg}_knee") for leg in LEGS] + \
    [(f"{leg}_knee", f"{leg}_paw") for leg in LEGS]


def _len(P, a, b):
    return np.linalg.norm(P[a] - P[b], axis=1)


def _rest(m, a, b):
    return math.dist(m["rest"][a], m["rest"][b])


def _ks(S, who):
    return np.array([S.k(who, S.f(b)) for b in S.frames])


def proportions(S):
    """During a solved gait only: the lengths between traced joints
    against the manifest's rest length times the traced size, and the
    forelegs against straight.  The two lengths David accepted as
    exceptions are reported against what he accepted."""
    out = []
    for who, f0, f1 in S.gaits("straight"):
        if who not in S.meta["rigs"]:
            continue
        m, P, ks = S.manifest(who), S.points(who), _ks(S, who)
        rows = [S.row[b] for b in S.span(f0, f1)
                if S.rig_shown(who)[S.row[b]]]
        if not rows:
            continue
        fr = S.frames[rows]
        tag = f"{who} {f0}-{f1}"
        worst = np.zeros(len(rows))
        for a, b in TRACED:
            r = _len(P, a, b)[rows] / (ks[rows] * _rest(m, a, b))
            worst = np.maximum(worst, np.abs(r - 1))
        out.append(finding("proportion.bone", 3, tag, worst, fr,
                           LIMITS["bone"], "upper and lower legs, spine, "
                           "neck and head, in 3D"))
        bend = np.zeros(len(rows))
        for leg in ("fl", "fr"):
            u = (P[leg + "_knee"] - P[leg + "_hip"])[rows]
            v = (P[leg + "_paw"] - P[leg + "_knee"])[rows]
            cos = (u * v).sum(1) / (np.linalg.norm(u, axis=1)
                                    * np.linalg.norm(v, axis=1))
            bend = np.maximum(bend, np.degrees(np.arccos(
                np.clip(cos, -1, 1))))
        out.append(finding("proportion.foreleg", 3, tag, bend, fr,
                           LIMITS["foreleg"], "degrees between shoulder "
                           "to knee and knee to paw"))
        sh = np.zeros(len(rows))
        for leg, spine in (("fl", "spine_front"), ("fr", "spine_front"),
                           ("rl", "spine_rear"), ("rr", "spine_rear")):
            r = _len(P, spine, leg + "_hip")[rows] / (
                ks[rows] * _rest(m, spine, leg + "_hip"))
            sh = np.maximum(sh, np.abs(r - 1))
        out.append(finding("proportion.shoulder_link", 3, tag, sh, fr,
                           SHOULDER, "accepted exception, review-11d: "
                           "up to 14 %"))
        asset = S.meta["rigs"][who]["asset"]
        for legs, lim, name in ((("fl", "fr"), HEEL[asset][0], "front"),
                                (("rl", "rr"), HEEL[asset][1], "rear")):
            h = np.zeros(len(rows))
            for leg in legs:
                L = _len(P, leg + "_heel", leg + "_sole")[rows]
                h = np.maximum(h, np.abs(L / L[0] - 1))
            out.append(finding(f"proportion.heel_{name}", 3, tag, h, fr,
                               lim, "accepted exception, review-11d: "
                               "heel to sole, against its length on the "
                               "walk's first frame (standing)"))
    return out


def build_scale(S):
    """On every frame an animal shows: each bone's cross scale against
    the size the trace gives it.  A rig restored at the wrong scale, or
    scaled twice, is caught here."""
    out = []
    for who in S.meta["rigs"]:
        shown = S.rig_shown(who)
        ks = _ks(S, who)
        cross = S.D[f"rig/{who}/cross"]
        err = np.full(len(S.frames), np.nan)
        err[shown] = np.abs(cross[shown] - ks[shown, None]).max(1)
        out.append(finding("proportion.scale", 3, who, err, S.frames,
                           LIMITS["scale"], "bone cross scale against "
                           "the traced size k"))
        m, P = S.manifest(who), S.points(who)
        body = np.full(len(S.frames), np.nan)
        r = (_len(P, "spine_rear", "spine_mid")
             + _len(P, "spine_mid", "spine_front")) / (
            ks * (_rest(m, "spine_rear", "spine_mid")
                  + _rest(m, "spine_mid", "spine_front")))
        body[shown] = np.abs(r - 1)[shown]
        out.append(finding("proportion.body", 3, who, body, S.frames,
                           None, "spine length against k times rest, "
                           "every frame (reported: poses may bend it)"))
    return out


def ordinary_poses(S, measured, slack=0.005):
    """Outside the solved gaits: each length between traced joints of a
    rigged animal, as a ratio to the 11a rest length, against the range
    Milestone 11a measured for it on the rigid animal in the same scene
    (review-11a/measurements, all its categories together).  *measured*
    is that file's content.  The size k is taken out, as 11a did."""
    out = []
    who = measured["animal"]
    if who not in S.meta["rigs"]:
        return out
    lo, hi = {}, {}
    for cat in measured["lengths"].values():
        for bone, (a, _fa, b, _fb) in cat["bones"].items():
            lo[bone] = min(lo.get(bone, a), a)
            hi[bone] = max(hi.get(bone, b), b)
    P, ks = S.points(who), _ks(S, who)
    keep = S.rig_shown(who).copy()
    for w, f0, f1 in S.gaits("straight"):
        if w == who:
            for b in S.span(f0, f1):
                keep[S.row[b]] = False
    k0 = float(measured.get("size") or np.nanmedian(ks[keep]))
    worst = np.full(len(S.frames), np.nan)
    name = {}
    for bone, rest in measured["rest_lengths"].items():
        a, b = bone.split("-")
        if bone not in lo or a not in P or b not in P or rest <= 0:
            continue
        # as the film camera's plane has it: 11a measured the picture
        r = np.linalg.norm(_xz(P[a]) - _xz(P[b]), axis=1) / (
            rest * ks / k0)
        over = np.maximum(r - hi[bone], lo[bone] - r)
        over[~keep] = np.nan
        better = np.isnan(worst) | (over > worst)
        for i in np.flatnonzero(better & keep):
            name[i] = bone
        worst = np.fmax(worst, over)
    nat = np.array([S.native(b) for b in S.frames])
    for check, pick, limit, note in (
            ("proportion.vs_11a", nat, slack,
             "outside solved gaits, on the trace's frames: a length "
             "ratio beyond the range 11a measured"),
            ("proportion.vs_11a_between", ~nat, None,
             "the same on in-between frames, which 11a did not "
             "measure: reported")):
        f = finding(check, 3, who, np.where(pick, worst, np.nan),
                    S.frames, limit, note)
        if f["at"] is not None:
            f["note"] += f" (worst: {name.get(S.row[f['at']])})"
        out.append(f)
    return out


# ── row 4: foot support ──────────────────────────────────────────────────

def _floor(S, lows):
    """The floor under an animal on each frame: the builder's floor
    where it is within 0.3 of the soles, else the lowest the soles
    reach in the span."""
    fl = S.D["floor"].copy()
    far = ~np.isfinite(fl) | (np.abs(fl - np.nanmin(lows)) > 0.3)
    fl[far] = np.nanmin(lows)
    return fl


def _runs(mask):
    out, start = [], None
    for i, on in enumerate(mask):
        if on and start is None:
            start = i
        if not on and start is not None:
            out.append((start, i - 1))
            start = None
    if start is not None:
        out.append((start, len(mask) - 1))
    return out


def _stances(S, who, f0, f1):
    """The contact schedule, read from the trace alone: a paw that is in
    the same place on two or more trace frames running stands there.
    {leg: [(fa, fb), ...]} in trace frames."""
    # one trace frame either side: a foot standing before the move, or
    # after it, stands on the move's first or last frame too
    g0, g1 = max(f0 - 1, 0), min(f1 + 1, S.last)
    P = {leg: np.array([S.R.joints(who, f)[leg + "_paw"][:2]
                        for f in range(g0, g1 + 1)]) for leg in LEGS}
    out = {}
    for leg in LEGS:
        same = np.linalg.norm(np.diff(P[leg], axis=0), axis=1) < 5e-4
        out[leg] = [(max(g0 + a, f0), min(g0 + b + 1, f1))
                    for a, b in _runs(same)]
        out[leg] = [(a, b) for a, b in out[leg] if b >= a]
    return out


def foot_support(S, who, f0, f1, tag=None, limits=True):
    """One move of an animal, on every output frame, against a contact
    schedule read from the trace (_stances), not from the solver.

      drift      a sole in stance, from where it stood on the stance's
                 first frame (in-betweens included)
      gap        a sole in stance, from the floor
      support    legs in stance on each frame
      clearance  the lowest contact point of a sole that is not in
                 stance
      lift       how high each swing carries a sole (reported)
      landing    how far a sole that is not in stance, yet within 0.005
                 of the floor, is from the stance beside it.  review-11d
                 calls this landing, saw 0.066 and set no limit: it is
                 reported as a visual warning.
      cadence    steps a second; feet landing together are one step

    limits=False reports only: a move with no solved gait (a default
    trot slides, as accepted)."""
    rows = [S.row[b] for b in S.span(f0, f1) if S.rig_shown(who)[S.row[b]]]
    tag = tag or f"{who} {f0}-{f1}"
    if len(rows) < 4:
        return []
    fr = S.frames[rows]
    at = {int(b): n for n, b in enumerate(fr)}
    soles = S.D[f"rig/{who}/soles"][rows]                # n, 4, 4, 3
    c = soles.mean(2)
    floor = _floor(S, soles[..., 2].min((1, 2)))[rows]
    h = c[:, :, 2] - floor[:, None]                       # n, 4
    low = soles[..., 2].min(2) - floor[:, None]
    n = len(rows)
    stance = np.zeros((n, 4), bool)
    drift = np.full(n, np.nan)
    gap = np.full(n, np.nan)
    landing = np.full(n, np.nan)
    lands = set()
    plants = {k: [] for k in range(4)}
    for k, leg in enumerate(LEGS):
        for fa, fb in _stances(S, who, f0, f1)[leg]:
            idx = [at[b] for b in range(S.b(fa), S.b(fb) + 1) if b in at]
            if not idx:
                continue
            stance[idx, k] = True
            d = np.linalg.norm(c[idx, k, :2] - c[idx[0], k, :2], axis=1)
            drift[idx] = np.fmax(drift[idx], d)
            gap[idx] = np.fmax(gap[idx], np.abs(h[idx, k]))
            plants[k].append((idx[0], idx[-1]))
            if fa > f0:
                lands.add(fa)
    lift = []
    for k in range(4):
        near = ~stance[:, k] & (np.abs(h[:, k]) <= LIMITS["gap"])
        for i in np.flatnonzero(near):
            ends = [c[j, k, :2] for a, b in plants[k] for j in (a, b)]
            if ends:
                d = min(float(np.linalg.norm(c[i, k, :2] - e))
                        for e in ends)
                landing[i] = np.fmax(landing[i], d)
        for a, b in _runs(~stance[:, k]):
            if a > 0 and b < n - 1:
                lift.append((k, float(h[a:b + 1, k].max()), int(fr[a])))
    swing = np.where(~stance, low, np.nan)
    clear = np.full(n, np.nan)
    some = (~stance).any(1)
    if some.any():
        clear[some] = np.nanmin(swing[some], axis=1)
    seconds = (f1 - f0) / S.fps_t
    L = LIMITS if limits else dict(drift=None, gap=None)
    why = "" if limits else "no solved gait: reported only"
    out = [
        finding("foot.drift", 4, tag, drift, fr, L["drift"],
                why or "a sole in stance, from where it stood"),
        finding("foot.gap", 4, tag, gap, fr, L["gap"],
                why or "a sole in stance, from the floor"),
        finding("foot.support", 4, tag, stance.sum(1).astype(float), fr,
                2 if limits else None, "legs in stance", lower=True),
        finding("foot.clearance", 4, tag, clear, fr,
                -LIMITS["gap"] if limits else None,
                "lowest contact point of a sole that is not in stance",
                lower=True),
        finding("foot.landing", 4, tag, landing, fr, None,
                "visual warning: a sole within 0.005 of the floor and "
                "not in stance, from the stance beside it (review-11d "
                f"saw {LANDING}, no limit)"),
    ]
    for name, legs in (("front", (0, 1)), ("rear", (2, 3))):
        v = [x for x in lift if x[0] in legs]
        if v:
            k, m, b0 = min(v, key=lambda x: x[1])
            out.append(dict(check=f"foot.lift_{name}", row=4, who=tag,
                            worst=m, limit=None, at=b0, over=[],
                            frames=len(v), ok=None,
                            note="the lowest any swing carries a sole "
                            f"({len(v)} swings; highest "
                            f"{max(x[1] for x in v):.4f})"))
    if seconds > 0:
        steps, prev = 0, None
        for a in sorted(lands):
            if prev is None or a - prev > 1:
                steps += 1
            prev = a
        rate = steps / seconds
        out.append(dict(check="foot.cadence", row=4, who=tag, worst=rate,
                        limit=[1.0, 3.0], at=None, over=[], frames=n,
                        ok=(1.0 <= rate <= 3.0 + 1e-9) if limits else None,
                        note=f"{steps} steps in {seconds:.2f} s"))
    return out


def feet(S):
    """Every move of every rigged animal: the solved gaits against the
    limits, the others reported."""
    out = []
    solved = {(w, a, b) for w, a, b in S.gaits("straight")}
    for s in S.steps():
        who = s["who"]
        if who not in S.meta["rigs"] or s["action"] != "trot_to" \
                or s["f1"] <= s["f0"]:
            continue
        key = (who, s["f0"], s["f1"])
        out += foot_support(S, who, s["f0"], s["f1"],
                            limits=key in solved,
                            tag=f"{who} {s['f0']}-{s['f1']}"
                            + ("" if key in solved else " (default trot)"))
    return out


def people_walks(S):
    """The people's planted walk (#123), from the ankles alone: on each
    frame of a walk at least one ankle is still.  Reported with the
    number of frames on which both move; the first frame of a walk,
    where the figure turns, is the accepted exception (WALKS.md)."""
    out = []
    for who, f0, f1 in S.gaits("natural"):
        if S.animal(who):
            continue
        rows = [S.row[b] for b in S.span(f0, f1)]
        if len(rows) < 4:
            continue
        J = S.joints(who)
        fr = S.frames[rows]
        mv = np.zeros((len(rows), 2))
        for k, a in enumerate(("lankle", "rankle")):
            p = _xz(J[a][rows])
            mv[1:, k] = np.linalg.norm(p[1:] - p[:-1], axis=1)
        both = mv.min(1)
        first = np.zeros(len(rows), bool)
        first[:S.per + 1] = True
        v = np.where(first, np.nan, both)
        out.append(finding("people.planted", 4, f"{who} {f0}-{f1}", v, fr,
                           None, "least movement of the two ankles "
                           "between frames, first trace frame aside"))
        out.append(dict(check="people.first_frame", row=4,
                        who=f"{who} {f0}-{f1}",
                        worst=float(np.nanmax(both[:S.per + 1])),
                        limit=0.07, at=int(fr[0]), over=[],
                        frames=S.per + 1,
                        ok=bool(np.nanmax(both[:S.per + 1]) <= 0.07),
                        note="accepted exception, WALKS.md: the turn on "
                        "the first frame, at most 0.07"))
    return out


# ── row 5: rider and props ───────────────────────────────────────────────

def seats(S):
    """A rider's locked joint against the saddle socket plus the traced
    offset while the lock holds, and the rider's depth against the
    animal's lane."""
    out = []
    for c in S.rides():
        who, on = c["who"], c["target"]
        f0 = c["f0"] + max(int(c.get("blend") or 0), 0)
        rows = [S.row[b] for b in S.span(min(f0, c["f1"]), c["f1"])
                if S.rig_shown(on)[S.row[b]]]
        if not rows:
            continue
        P, J = S.points(on), S.joints(who)
        seat = _xz(P["socket." + c["socket"]][rows]) + np.array(c["offset"])
        err = np.linalg.norm(_xz(J[c["joint"]][rows]) - seat, axis=1)
        tag = f"{who} on {on} {c['f0']}-{c['f1']}"
        out.append(finding("ride.seat", 5, tag, err, S.frames[rows],
                           LIMITS["seat"]))
        depth = np.abs(S.D[f"fig/{who}/depth"][rows]
                       - S.meta["rigs"][on]["lane"])
        out.append(finding("ride.lane", 5, tag, depth, S.frames[rows],
                           LIMITS["lane"]))
    return out


def carrier(S, rec, t):
    """(who, joint) carrying prop *rec* at time *t*, from the trace's
    attachment rows, or None."""
    cur = None
    for row in rec.get("attachments") or ():
        if row[0] > t + 1e-6:
            break
        cur = row[1]
    if not cur or cur.get("kind") != "character":
        return None
    joint = cur.get("joint")
    if not joint:
        for h in rec.get("holds") or ():
            if h["t0"] - 1e-6 <= t <= (h.get("t1") or 1e9) + 1e-6 \
                    and h.get("joints"):
                joint = h["joints"][0]
    return (cur["to"], joint) if joint else None


def prop_sockets(S, meter=None):
    """Everything worn, held or carried: where it is from the joint
    that carries it, in Blender, against the same in the replay, on the
    trace's own frames.  *meter*: (dx, dz) by which a taxi meter on a
    finished donkey is accepted to stand off its traced place
    (donkey/RIDE.md)."""
    out = []
    nat = [i for i, b in enumerate(S.frames) if S.native(b)]
    for rec in S.R.prop_objects():
        key = f"prop/{rec['id']}/loc"
        if key not in S.D:
            continue
        skip = placed_while_shown(S, rec)
        err = np.full(len(nat), np.nan)
        moved = False
        for n, i in enumerate(nat):
            f = S.f(S.frames[i])
            q = S.R.prop(rec, f)
            if not q["visible"] or "points" in q or f in skip:
                continue
            car = carrier(S, rec, f / S.fps_t)
            if not car or car[0] not in S.meta["cast"] \
                    or car[1] not in S.meta["cast"][car[0]]:
                continue
            who, joint = car
            if not S.shown(who, S.frames[i]):
                continue
            alt = None
            rj = S.R.joints(who, f)
            if who in S.meta["rigs"]:
                if not S.rig_shown(who)[i]:
                    continue
                at = _xz(S.points(who)[joint][i])
                ref = np.array(rj[joint][:2])
                skinned = S.meta["rigs"][who]["skinned"]
            elif joint in ("lhip", "rhip"):
                # the default build draws male hips narrower (the
                # existing exemption of tests/test_blender_parity.py):
                # a prop on a hip must keep its place from that hip (a
                # held satchel) or from the middle of the two (a sash)
                J = S.joints(who)
                at = (_xz(J["lhip"][i]) + _xz(J["rhip"][i])) / 2
                ref = (np.array(rj["lhip"][:2])
                       + np.array(rj["rhip"][:2])) / 2
                alt = (_xz(J[joint][i]), np.array(rj[joint][:2]))
                skinned = False
            else:
                at = _xz(S.joints(who)[joint][i])
                ref = np.array(rj[joint][:2])
                skinned = False
            rel = _xz(S.D[key][i]) - at
            want = np.array(q["box"][:2]) - ref
            if meter and skinned and rec.get("type") == "taxi_meter":
                want = want + np.array(meter)
                moved = True
            err[n] = float(np.linalg.norm(rel - want))
            if alt is not None:
                e2 = (_xz(S.D[key][i]) - alt[0]) \
                    - (np.array(q["box"][:2]) - alt[1])
                err[n] = min(err[n], float(np.linalg.norm(e2)))
        note = "meter: against its accepted place on a finished donkey" \
            if moved else ""
        f_ = finding("prop.socket", 5, rec["name"], err, S.frames[nat],
                     LIMITS["prop_socket"], note)
        if f_["frames"]:
            out.append(f_)
    return out


# ── row 6: visibility ────────────────────────────────────────────────────

def assemblies(S):
    """One intended face per shown head, in the render and in the
    viewport: an animal with a rig shows its skin and none of the rigid
    animal's face; anyone else shows one head; a figure the trace hides
    shows none."""
    out = []
    rows_h = S.T.get("head_hidden") or {}

    def headless(who, b):
        """The trace hides this figure's head at this frame."""
        cur = False
        for t, on in rows_h.get(who) or ():
            if t > S.f(b) / S.fps_t + 1e-6:
                break
            cur = bool(on)
        return cur

    for who in S.meta["cast"]:
        sh = S.D[f"fig/{who}/shown"]
        n = len(S.frames)
        want = np.array([S.shown(who, b) for b in S.frames])
        bad = np.zeros(n)
        if who in S.meta["rigs"]:
            rg = S.D[f"rig/{who}/shown"]
            for col_f, col_r in ((2, 2), (3, 3)):
                count = (sh[:, col_f] > 0).astype(int) + rg[:, col_r]
                bad += (count != want.astype(int))
        elif S.animal(who):
            for col in (2, 3):
                bad += ((sh[:, col] > 0) != want)
        else:
            head = want & ~np.array([headless(who, b) for b in S.frames])
            # A figure faded to nothing is still "rendered" until its
            # hide lands, one trace frame later: fully transparent, so
            # not a second or stray face.
            gone = ~want
            late = gone.copy()
            late[S.per:] &= want[:-S.per]
            for col in (2, 3):
                bad += ((sh[:, col] > 0) != head) & ~late
        out.append(finding("visible.face", 6, who, bad, S.frames, 0,
                           "frames without exactly one face on a shown "
                           "head (render plus viewport)"))
    return out


def features(S):
    """What the film camera sees first on the line to each eye, the
    nose and each ear tip of a finished animal.  A speech bubble in the
    way is a failure.  Another object, or the animal's own body in
    front of both eyes or the nose, is a visual warning, reported with
    its frames."""
    out = []
    names = S.meta["ray_names"]
    for who, info in S.meta["rigs"].items():
        if not info["skinned"]:
            continue
        ray = S.D[f"rig/{who}/ray"]
        feat = info["feats"]
        shown = S.rig_shown(who) & (S.D[f"rig/{who}/shown"][:, 3] > 0)
        col = {t: feat.index(t) for t in feat}
        scr = {t: S.screen(S.D[f"rig/{who}/feat"][:, col[t]]) for t in feat}
        inside = {t: ((scr[t] >= 0) & (scr[t] <= 1)).all(1) for t in feat}
        bubble = np.zeros(len(S.frames))
        other = {}
        for t in feat:
            for i in np.nonzero(shown & inside[t])[0]:
                code = ray[i, col[t]]
                if code >= 2:
                    nm = names[code]
                    if nm.startswith("bubble."):
                        bubble[i] += 1
                    else:
                        other.setdefault(nm.split(".")[0] if not
                                         nm.startswith("prop.") else
                                         ".".join(nm.split(".")[:2]),
                                         []).append(int(S.frames[i]))
        v = np.where(shown, bubble, np.nan)
        out.append(finding("visible.bubble_over_face", 6, who, v, S.frames,
                           0, "eyes, nose or ear tips with a speech "
                           "bubble in front"))
        def warn(check, mask, note):
            frs = S.frames[mask]
            out.append(dict(check=check, row=6, who=who,
                            worst=int(mask.sum()), limit=None,
                            at=int(frs[0]) if len(frs) else None,
                            over=ranges(frs), frames=int(shown.sum()),
                            ok=None, note="visual warning: " + note))

        warn("visible.eye", shown & inside["eye_near"]
             & (ray[:, col["eye_near"]] == 1)
             & (ray[:, col["eye_far"]] == 1),
             "frames on which the animal's own body is in front of both "
             "eyes")
        if "nose" in col:
            warn("visible.nose", shown & inside["nose"]
                 & (ray[:, col["nose"]] == 1),
                 "frames on which the animal's own body is in front of "
                 "its nose")
        warn("visible.in_frame",
             shown & ~(inside["eye_near"] | inside["eye_far"]),
             "frames with both eyes outside the picture")
        for nm, frs in sorted(other.items()):
            out.append(dict(check="visible.behind", row=6,
                            who=f"{who} behind {nm}", worst=len(set(frs)),
                            limit=None, at=min(frs), over=ranges(set(frs)),
                            frames=len(set(frs)), ok=None,
                            note="visual warning: another object in "
                            "front of an eye, the nose or an ear tip"))
    return out


def bubbles(S):
    """No bubble is cut by the frame while it shows."""
    out = []
    for bid in S.meta["bubbles"]:
        sh = S.D[f"bubble/{bid}/shown"][:, 0] > 0
        box = S.D[f"bubble/{bid}/box"]
        if not sh.any():
            continue
        cut = np.zeros(len(S.frames))
        for k in range(4):
            s = S.screen(box[:, k])
            cut = np.maximum(cut, np.maximum(-s, s - 1).max(1))
        v = np.where(sh, cut, np.nan)
        out.append(finding("visible.bubble_cut", 6, f"bubble {bid}", v,
                           S.frames, 0.002, "how far a corner of the box "
                           "is outside the picture, in frame widths"))
    return out


# ── row 7: seeking ───────────────────────────────────────────────────────

def seek_frames(S, extra=200, seed=11):
    """Blender frames to visit again after reopening: entrances and
    exits, cuts, contacts, releases, turns, the first and last frame of
    every gait, and *extra* random frames; each with its neighbors."""
    import random
    fs = set()
    for e in S.T["events"]:
        if e["event"] in ("camera_cut", "figure_shown", "figure_hidden",
                          "prop_shown", "prop_hidden", "prop_attached",
                          "constraint"):
            fs.add(e["frame"])
    for c in S.T.get("constraints") or []:
        fs.update((c["f0"], c["f1"]))
    for who in S.meta["rigs"]:
        prev = None
        for f in range(S.last + 1):
            way = S.facing(who, f)
            if prev is not None and way != prev:
                fs.add(f)
            prev = way
    for kind in ("straight", "natural"):
        for _, f0, f1 in S.gaits(kind):
            fs.update((f0, f1))
    out = set()
    for f in fs:
        for b in (S.b(f) - 1, S.b(f), S.b(f) + 1):
            if b in S.row:
                out.add(b)
    rng = random.Random(seed)
    out.update(rng.sample([int(b) for b in S.frames],
                          min(extra, len(S.frames))))
    order = sorted(out)
    rng.shuffle(order)
    return order


def seeking(S, again):
    """*again*: samples of the same file, reopened and visited out of
    order.  Visibility must match exactly and every anchor within
    0.0001 of the sequential pass."""
    out = []
    rows = [S.row[int(b)] for b in again["frames"]]
    vis, worst = np.zeros(len(rows)), np.zeros(len(rows))
    for key, a in again.items():
        if key in ("meta", "frames") or key.endswith("/ray"):
            continue
        b = S.D[key][rows]
        if key.startswith("bubble/") and not key.endswith("/shown"):
            # a hidden bubble is not evaluated: its box is stale
            k = key.rsplit("/", 1)[0] + "/shown"
            on = (again[k][:, 0] > 0) | (S.D[k][rows][:, 0] > 0)
            a, b = a[on], b[on]
            d = np.abs(np.nan_to_num(a) - np.nan_to_num(b))
            if len(d):
                worst[on] = np.maximum(worst[on],
                                       d.reshape(len(d), -1).max(1))
            continue
        if key.endswith("/shown"):
            vis += (a != b).reshape(len(rows), -1).any(1)
        elif key.endswith(("/feat", "/low", "/fade")) or key == "ortho":
            continue
        else:
            d = np.abs(np.nan_to_num(a) - np.nan_to_num(b))
            d = d.reshape(len(rows), -1).max(1)
            worst = np.maximum(worst, d)
            vis += (np.isnan(a) != np.isnan(b)).reshape(
                len(rows), -1).any(1)
    fr = again["frames"]
    out.append(finding("seek.visibility", 7, "scene", vis, fr, 0,
                       f"{len(rows)} frames visited out of order"))
    out.append(finding("seek.anchor", 7, "scene", worst, fr,
                       LIMITS["seek"], "bones, joints, props, bubbles, "
                       "camera, floor"))
    return out


# ── putting them together ────────────────────────────────────────────────

def film(S, meter=None):
    """The checks a default build is held to.  Its joints are held to
    the rigid control in the same file; against the trace they are
    reported (the default build re-fits walking feet)."""
    inferred = [f for f in rig_inferred(S) if f["check"] != "rig.socket"]
    sockets = [dict(f, limit=None, ok=None, check="rig.trace_socket",
                    note="default build: reported")
               for f in rig_inferred(S) if f["check"] == "rig.socket"]
    trace = [dict(f, limit=None, ok=None, check="rig.trace",
                  note="default build: reported") for f in rig_joints(S)]
    return (rig_control(S) + trace + sockets + inferred + rig_cues(S)
            + proportions(S) + build_scale(S) + feet(S) + people_walks(S)
            + seats(S) + prop_sockets(S, meter) + assemblies(S)
            + features(S) + bubbles(S))


def parity(S):
    """The checks a --parity build with the rigs is held to."""
    return (rig_joints(S) + rig_inferred(S) + rig_cues(S) + proportions(S)
            + build_scale(S) + feet(S) + seats(S) + prop_sockets(S))


def control(S):
    """The checks the rigid --parity control is held to."""
    return control_joints(S) + control_props(S)


def failed(findings):
    return [f for f in findings if f["ok"] is False]
