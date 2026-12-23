---
title: "Fountain+ Annotation Manual"
subtitle: "fountain2pam.py — v0.9.8"
author: "David Joyner"
date: 2026
geometry: margin=1in
monofont: "Courier"
header-includes: |
  \usepackage{xcolor}
  \definecolor{codegray}{gray}{0.30}
  \let\oldtexttt\texttt
  \renewcommand{\texttt}[1]{\oldtexttt{\color{codegray}#1}}
  \usepackage{fancyvrb}
  \DefineVerbatimEnvironment{Highlighting}{Verbatim}{commandchars=\\\{\},formatcom=\color{codegray}}
---

<!--
  PDF conversion note
  ~~~~~~~~~~~~~~~~~~~
  This markdown is designed for conversion with pandoc:

      pandoc fountain2pam-manual.md -o fountain2pam-manual.pdf \
        --pdf-engine=xelatex

  The YAML front-matter sets code/monospace text to Courier in a dark
  gray (30% black) so code blocks print cleanly on black-and-white
  printers.  If converting with a different tool, add equivalent CSS:

      code, pre { font-family: Courier, monospace; color: #4d4d4d; }
-->

<style>
/* For HTML renderers (GitHub, Marked, grip, etc.) */
code, pre, code span { font-family: Courier, "Courier New", monospace; color: #4d4d4d; }
pre { background: #f5f5f5; padding: 0.8em; border-radius: 4px; }
</style>

# Fountain+ Annotation Manual
## fountain2pam.py — v0.9.8

**Fountain+** is the annotation layer that sits on top of standard Fountain
syntax.  Annotations are written as Fountain notes — `[[ KEY: value ]]` —
which are invisible to standard screenplay renderers (Highland, Fade In, etc.)
but are read by `fountain2pam.py` during conversion.

---

## Contents

1. [How annotations work](#1-how-annotations-work)
2. [Quick-reference card](#2-quick-reference-card)
3. [Scoping rules](#3-scoping-rules)
4. [Key reference](#4-key-reference)
   - [MOOD](#mood--scene-level)
   - [SCENE POPULATION](#scene-population--beat-scoped)
   - [NEGATIVE](#negative--beat-scoped)
   - [CAMERA](#camera--beat-scoped)
   - [LIGHTING](#lighting--beat-scoped)
   - [KIND](#kind--file-level)
   - [CHARACTER](#character--file-level)
   - [CAPTION](#caption--beat-scoped)
   - [SOUND](#sound--beat-scoped)
   - [PHONE](#phone--beat-scoped)
   - [FOCUS](#focus--beat-scoped) *(new in v0.9.7)*
   - [PRODUCTION NOTE](#production-note--file-level)
   - [ZONE (dot-slug)](#zone-sub-location-dot-slugs)
   - [BEAT](#beat--element-scoped) *(Milestone 5)*
5. [CAMERA sub-key vocabulary](#5-camera-sub-key-vocabulary)
6. [LIGHTING vocabulary](#6-lighting-vocabulary)
7. [Action interpreter](#7-action-interpreter)
8. [Implied prop inference](#8-implied-prop-inference)
9. [Command-line reference](#9-command-line-reference)
10. [Output files](#10-output-files)
11. [Character registry](#11-character-registry)
12. [Validation and patch guide](#12-validation-and-patch-guide)
13. [Choreography cues and projects](#13-choreography-cues-and-projects) *(Milestone 5)*
14. [Complete example](#14-complete-example)
15. [Changelog](#15-changelog)

---

## 1. How annotations work

Annotations use standard Fountain note syntax and are therefore hidden by any
compliant Fountain renderer.  The converter strips them before passing the file
to screenplain, so they never interfere with dialogue or action parsing.

```fountain
[[ KEY: value ]]
```

- The key is **case-insensitive**.
- The value runs to the closing `]]`.
- Notes may span multiple lines — whitespace is normalized to a single space.
- Notes placed **before the first scene heading** are ignored (except
  `KIND`, `CHARACTER`, and `PRODUCTION NOTE`, which are file-level).

Multi-line example:

```fountain
[[ NEGATIVE: No additional human figures. No crowd. No extras.
   No faces on the dodecahedron. ]]
```

---

## 2. Quick-reference card

| Annotation | Scope | Purpose |
|---|---|---|
| `[[ MOOD: cool blue-green, holographic ]]` | Scene | Color palette / atmosphere |
| `[[ SCENE POPULATION: Nona, Sidel. No extras. ]]` | Beat | Who is in the shot |
| `[[ NEGATIVE: No crowd. No faces on the dodecahedron. ]]` | Beat | What to exclude |
| `[[ CAMERA: FRAMING=wide \| SUBJECT=ensemble \| MOVE=drift \| TRANSITION=hold ]]` | Beat | Camera framing and movement |
| `[[ CAMERA: Slow push toward the dodecahedron. ]]` | Beat | Freeform camera note |
| `[[ LIGHTING: evenly-lit practical-cool ]]` | Beat | Lighting setup |
| `[[ LIGHTING: high-contrast screen-glow ]]` | Beat | Two-value lighting combo |
| `[[ KIND: Venusian \| green skin, wide waist, large eyes... ]]` | File | Species/type visual template |
| `[[ CHARACTER: name=sidel type=alien gender=female color=#3dd68c label=S ]]` | File | Register a character |
| `[[ CAPTION: In the not-too-distant future... ]]` | Beat | On-screen text caption |
| `[[ CAPTION: TEXT=Venus City \| POSITION=top \| DURATION=4.0 \| STYLE=bold ]]` | Beat | Structured caption |
| `[[ SOUND: RING! ]]` | Beat | Diegetic sound cue flash |
| `[[ PHONE: on ]]` / `[[ PHONE: off ]]` | Beat | Intercut telephone mode |
| `[[ FOCUS: ON=Thalia,Bevers \| DIM=all_others \| OPACITY=0.25 ]]` | Beat | Attention focus / dim *(v0.9.7)* |
| `[[ FOCUS: RESET ]]` | Beat | Restore full brightness *(v0.9.7)* |
| `[[ PRODUCTION NOTE: Sidel's accent is mid-Atlantic. ]]` | File | Non-rendering note |
| `.Secretary's pod` | Scene | Sub-location zone shift |
| `[[ beat: s02_pull_attempt ]]` | Element | Names the action or line it is next to; compiles to its cue with `--cues` / `--project` *(Milestone 5)* |
| `[[ CAMERA: FRAMING=insert \| SUBJECT=phone \| MARGIN=0.15 ]]` | Beat | Frame the shot from its subject's bounding box *(Milestone 5)* |
| `[[ CAMERA: FRAMING=medium \| SUBJECT=Balak \| MARGIN=0.2 \| BUBBLE=0.5 ]]` | Beat | The size of the bubbles of the shot's uncued lines *(Phase C4b2)* |

---

## 3. Scoping rules

**File-level** — `KIND`, `CHARACTER`, `PRODUCTION NOTE`
May appear anywhere in the file. Processed before scene conversion begins.

**Scene-level** — `MOOD`
Set once per scene, directly below the scene heading. The first occurrence
wins; later occurrences in the same scene are ignored.

**Beat-scoped** — everything else
Takes effect at the point in the file where it appears and **persists**
until another note of the same key replaces it, or until a new scene
heading resets it.  You only need to write a new note when something
changes.  A single `[[ CAMERA: ]]` early in a scene covers all subsequent
clips until you override it.

```fountain
INT. VENUS CITY OBSERVATORY - NIGHT

[[ MOOD: cool blue-green, holographic, bureaucratic-noir ]]
[[ SCENE POPULATION: Governor, Sidel. No other characters. ]]
[[ NEGATIVE: No crowd. No extras. No faces on the dodecahedron. ]]
[[ CAMERA: FRAMING=wide | SUBJECT=ensemble | MOVE=drift | TRANSITION=hold ]]
[[ LIGHTING: evenly-lit practical-cool ]]

The room is a domed observatory ...

GOVERNOR
I'm waiting for your report, Sergeant Sidel.

[[ CAMERA: FRAMING=medium-close | SUBJECT=Sidel | MOVE=static | TRANSITION=cut ]]
SIDEL
Madam Governor, I need to hack Earth satellites for this report.
```

In the example above, `MOOD`, `SCENE POPULATION`, `NEGATIVE`, and `LIGHTING`
all persist unchanged while only `CAMERA` changes between beats.

---

## 4. Key reference

---

### MOOD — scene-level

Sets the visual tone and color palette for the entire scene.  Written
into the `[SETTING / ATMOSPHERE]` paragraph of every subscene prompt.

```fountain
[[ MOOD: cool blue-green, holographic, bureaucratic-noir ]]
```

**Placement:** directly below the scene heading, before any action or
dialogue.  Only the first `MOOD` note per scene is used.

---

### SCENE POPULATION — beat-scoped

Human-readable description of which characters are present at this point
in the scene.  Written into the `[CHARACTERS & ACTION]` paragraph.
Update it whenever the cast changes.

```fountain
[[ SCENE POPULATION: Governor, Sidel. No other characters until Nona enters. ]]
```

Later in the scene:

```fountain
[[ SCENE POPULATION: Sidel, Nona only. Governor has exited. ]]
```

---

### NEGATIVE — beat-scoped

Verbatim text for the `negative_prompt` field of every subscene.
Describes what should be absent from the shot — used by Blender layout
notes and still-image generation.

```fountain
[[ NEGATIVE: No additional human figures. No crowd. No extras.
   No faces on the dodecahedron. ]]
```

Update when the staging changes:

```fountain
[[ NEGATIVE: No dodecahedron. No geometric objects. No additional figures. ]]
```

---

### CAMERA — beat-scoped

Camera framing and movement for the clips that follow.  Two formats are
accepted; the converter detects which by the presence of `=`.

**Structured format** (recommended):

```fountain
[[ CAMERA: FRAMING=wide | SUBJECT=ensemble | MOVE=drift | TRANSITION=hold ]]
```

**Freeform format** (prose passed directly into the shot paragraph):

```fountain
[[ CAMERA: Slow push toward the dodecahedron as it dims. ]]
```

`LIGHTING` may be embedded as a sub-key inside a structured CAMERA note:

```fountain
[[ CAMERA: FRAMING=close | SUBJECT=Nona | MOVE=static | TRANSITION=cut | LIGHTING=high-contrast screen-glow ]]
```

See [§5 CAMERA sub-key vocabulary](#5-camera-sub-key-vocabulary) for all
valid values.

---

### LIGHTING — beat-scoped

Lighting setup for the clips that follow.  May be used as a standalone
note or embedded inside a `CAMERA` note as `LIGHTING=value`.

Accepts **one or two** space-separated values — the first sets the
exposure/contrast register, the second names the dominant source type.

```fountain
[[ LIGHTING: evenly-lit practical-cool ]]
[[ LIGHTING: high-contrast screen-glow ]]
[[ LIGHTING: deep-shadow single-source ]]
```

See [§6 LIGHTING vocabulary](#6-lighting-vocabulary) for all valid values.

---

### KIND — file-level

Defines a visual description template for a species or character type.
The template is prepended to a character's individual description wherever
they appear in the prompts.

**Format** — pipe separates the kind name from its description:

```fountain
[[ KIND: Venusian | green skin, wide waist, large eyes and mouth,
   small ears and nose, minimal body hair, full head of hair,
   shorter and rounder than humans due to lower gravity ]]
```

Tag a character in an action line to apply the template:

```fountain
SERGEANT SIDEL [Kind: Venusian] — compact, mid-40s, blue uniform.
```

The `[Kind: ...]` tag is stripped from the action text before display.

Multiple KIND templates may be defined in a single file.  KIND names
are also used to infer figure type and build via the `_KIND_PROP_MAP`
and `_KIND_BUILD_MAP` tables in the converter:

| KIND name | Effect |
|---|---|
| `Venusian` / `alien` | `build=alien` (AlienGraph proportions) |
| `Dog` / `robot dog` | `figure_type=dog` (DogGraph) |
| `Dodecahedron` / `Governor` | `figure_type=dodecahedron` (prop character) |

---

### CHARACTER — file-level

Declares a PAM character and syncs it to both `characters.txt` and
`characters.json` in the same directory as the `.fountain` file.  If a
character with the same `name` already exists, it is updated in-place;
new names are appended.

**Format** — `key=value` pairs on one line:

```fountain
[[ CHARACTER: name=sidel type=alien gender=female color=#3dd68c label=S ]]
```

| Key | Required | Values |
|---|---|---|
| `name` | ✓ | Lowercase identifier (no spaces) |
| `type` | ✓ | `human` \| `alien` \| `dog` \| `dodecahedron` |
| `gender` | ✓ | `male` \| `female` \| `child` |
| `color` | — | Hex color for the PAM stick figure |
| `torso_color` | — | Hex color for the torso zone (uniform, jacket, etc.) |
| `label` | — | Short name shown on the figure's head |
| `height` | — | Float scale modifier |
| `build` | — | `default` \| `narrow` \| `broad` \| `alien` |
| `style` | — | Type-specific style name (e.g. `schlegel` for dodecahedron) |
| `scale` | — | Float; stored as `{sy, sx, anchor}` in the cast block |

When `gender` is omitted, the converter defaults to `male` with a warning.
When `color` is provided, a full six-key palette (`edge_color`, `node_color`,
`node_stroke`, `head_color`, `head_stroke`, `highlight_color`) is
automatically derived and placed in the character's `style` dict.

Full cast declaration example:

```fountain
[[ CHARACTER: name=chava    type=human        gender=female color=#e8943a torso_color=#7a4010 build=narrow label=Chava ]]
[[ CHARACTER: name=freydoon type=human        gender=male   color=#e8a87c label=Freydoon ]]
[[ CHARACTER: name=sidel    type=alien        gender=female color=#3dd68c label=S ]]
[[ CHARACTER: name=nona     type=alien        gender=female color=#aacc00 label=N ]]
[[ CHARACTER: name=governor type=dodecahedron gender=female color=#e8c547 label=G style=schlegel ]]
[[ CHARACTER: name=ramis    type=dog          gender=male   color=#c8832a label=R ]]
```

Sea creatures (Phase C5b): `type=swimmer`, `type=clam` and `type=octopus`
declare the figures of `pam/sea.py`; `build` picks one from
`library/builds/sea.json` (default `fish` for a swimmer).

```fountain
[[ CHARACTER: name=douglas type=swimmer build=dogshark label=Douglas ]]
[[ CHARACTER: name=clam    type=clam    label=Clam ]]
```

A swimmer starts afloat and the others on the floor.  A walk the
converter would give one of them becomes a `swim_to` (a swimmer) or a
`crawl_to` (a clam, an octopus).  A cue of two words is matched to a
name with an underscore (`MR. MIO` to `name=mr_mio`), and a cue with
`(V.O.)` speaks for the character of that name without bringing it on
stage.

After conversion, run `character_gallery.py` to render a reference sheet:

```
python fountain2pam.py tntd.fountain
manim -pqh --save_last_frame character_gallery.py CharacterGallery
```

See [§11 Character registry](#11-character-registry) for how `CHARACTER`
annotations interact with `characters.json`.

---

### CAPTION — beat-scoped

Renders an on-screen caption or subtitle via `pam_player.py`.  Emitted
directly into the PAM JSON as a `caption` action.

**Shorthand** — the entire value becomes the caption text:

```fountain
[[ CAPTION: In the not-too-distant future... ]]
```

**Structured format:**

```fountain
[[ CAPTION: TEXT=Venus City, 2157 | POSITION=top | DURATION=4.0 | STYLE=bold ]]
```

| Sub-key | Default | Values |
|---|---|---|
| `TEXT` | *(whole value)* | Any string |
| `POSITION` | `bottom` | `bottom` \| `top` \| `lower-third` |
| `DURATION` | `3.0` | Float seconds |
| `STYLE` | `normal` | `normal` \| `italic` \| `bold` |

PAM output:

```json
{"action": "caption", "text": "In the not-too-distant future...",
 "position": "bottom", "duration": 3.0, "style": "normal"}
```

---

### SOUND — beat-scoped

Marks a diegetic sound effect whose label should flash briefly on screen
during PAM playback.  Use for significant in-scene sounds: phone rings,
knocks, elevator dings.

```fountain
[[ SOUND: RING! ]]
[[ SOUND: KNOCK KNOCK ]]
[[ SOUND: DING! ]]
```

PAM output:

```json
{"action": "sound_cue", "label": "RING!", "display": true}
```

---

### PHONE — beat-scoped

Marks the start (or end) of an intercut telephone conversation.  While
active, all `say` and `prop_say` actions receive `"os_bubble": true`,
which triggers a dashed/jagged speech bubble style in `pam_player.py`.

```fountain
[[ PHONE: on ]]
SIDEL
I'm calling from the surface.

NONA (V.O.)
I can barely hear you.
[[ PHONE: off ]]
```

- `on` activates phone mode; `off` deactivates it.
- Phone mode also resets automatically at each new scene heading.
- Pairs well with standard Fountain `(V.O.)` and `(O.S.)` parentheticals.

---

### FOCUS — beat-scoped *(new in v0.9.7)*

Dims or brightens characters to direct viewer attention.  When active,
named characters stay at full brightness while everyone else fades to a
reduced opacity.

**Structured format:**

```fountain
[[ FOCUS: ON=Thalia,Bevers | DIM=all_others | OPACITY=0.25 | BRIGHT=1.0 | RT=0.4 ]]
```

| Sub-key | Default | Values |
|---|---|---|
| `ON` | *(required)* | Comma-separated character names, or `all` / `everyone` (triggers reset) |
| `DIM` | `all_others` | `all_others` (dims everyone not in ON list), or comma-separated names |
| `OPACITY` | `0.30` | Float (0.0–1.0) — opacity for dimmed characters |
| `BRIGHT` | `1.0` | Float — opacity for focused characters |
| `RT` | `0.4` | Float seconds — transition duration |

**Reset** — restore all characters to full brightness:

```fountain
[[ FOCUS: RESET ]]
[[ FOCUS: off ]]
[[ FOCUS: ON=all ]]
```

All three forms emit the same `focus_reset` action.

PAM output (focus):

```json
{"action": "focus", "on": ["thalia", "bevers"],
 "dim": "all_others", "opacity": 0.25, "bright": 1.0, "rt": 0.4}
```

PAM output (reset):

```json
{"action": "focus_reset", "rt": 0.4}
```

---

### PRODUCTION NOTE — file-level

A non-rendering annotation intended for performance, dubbing, or
production notes.  Stored in the prompts metadata but never emitted as a
PAM action and never included in visual prompts.

```fountain
[[ PRODUCTION NOTE: Sidel's accent is mid-Atlantic, not Venusian. ]]
[[ PRODUCTION NOTE: Governor's voice is processed — pitch shift down one octave. ]]
```

---

### ZONE — sub-location dot-slugs

Standard Fountain allows sub-location headings using a leading dot.
`fountain2pam.py` intercepts these and emits a `zone_shift` action
instead of treating the line as a full scene break.

```fountain
INT. GOVERNOR'S OFFICE - DAY

.Secretary's pod
Nona approaches the reception desk.

.Executive suite
The Governor's dodecahedron hovers above the partition.
```

The zone name is normalized to `snake_case` for the `zone` field and
preserved as-is in the `label` field:

```json
{"action": "zone_shift", "zone": "secretary_s_pod",
 "label": "Secretary's pod"}
```

Zone shifts are instantaneous (zero animation cost) and do not close the
current scene's subscene.  They are intended to cue `pam_player.py` to
shift its camera region without starting a new scene.

---

### BEAT — element-scoped *(Milestone 5)*

A beat identifier names the action paragraph or line of dialogue it sits
next to, so that a cue file can give that element hand-authored PAM steps
(section 13).  Put the note at the end of the line, or on its own line
just before the element:

```fountain
Abraham grabs Isaac's wrist. Nothing moves. [[beat: s02_pull_attempt]]

ISAAC
That'll be a short ceremony. [[beat: s02_short_ceremony]]
```

- The identifier is a letter, then letters, digits, `_`, `-` or `.`.
  Prefixing it with the scene (`s02_`) keeps it unique in the screenplay.
- One element may have several beats; their cues are compiled in the order
  the notes are written.
- The note is invisible to screenplay renderers, and the identifier
  survives any rewrite of the prose around it.
- **Without `--cues` or `--project` a beat note does nothing**, as before
  Milestone 5 (an unknown note key was always ignored).  The
  scene-purpose notes some screenplays carry, such as
  `[[#2 | BEAT: WTF / Reactions | ... ]]`, are not beat notes: their key is
  not `BEAT`.
- A beat note next to a scene heading, a transition, dual dialogue, a
  `.zone` line or a centered line names nothing; the compiler reports it.

---

## 5. CAMERA sub-key vocabulary

### FRAMING

How much of the scene the lens captures.

| Value | Description |
|---|---|
| `wide` | Full environment; characters small in frame |
| `medium` | Waist-up; two or three characters |
| `medium-close` | Chest-up; one character; some background visible |
| `close` | Face and shoulders only |
| `ots-left` | Over-the-shoulder; camera behind the left character |
| `ots-right` | Over-the-shoulder; camera behind the right character |
| `oneshot` | Single character centered |
| `insert` | Extreme close on a prop or detail |

### SUBJECT

Who or what the camera centers on.  Use a character name as it appears in
the Fountain file, a prop name, or the special value `ensemble`.  Background
elements (building facades, signs) may also be named here — the converter
stores the value as-is.

```fountain
SUBJECT=Nona
SUBJECT=Governor
SUBJECT=dodecahedron
SUBJECT=ensemble
SUBJECT=building_facade
```

### MOVE

Camera motion during the clip.

| Value | Description |
|---|---|
| `static` | Camera locked off (default when MOVE is absent) |
| `push` | Slow dolly toward subject |
| `pull` | Slow dolly away from subject |
| `pan-follow` | Camera pans to track a moving character |
| `pan-up` | Camera tilts up to reveal full height of subject |
| `pan-down` | Camera tilts down — e.g. from a sign to a character |
| `drift` | Very slow imperceptible creep — atmospheric |

### TRANSITION

How the clip ends; drives the `[DRAMA / CUT]` line in the prompt.

| Value | Description |
|---|---|
| `cut` | Hard cut — default |
| `hold` | Freeze or slow-hold before cut |
| `hold-empty` | Hold on empty space after subject exits |
| `smash` | Hard cut before action completes (mid-sentence interrupt) |

### LIGHTING (embedded sub-key)

`LIGHTING` may appear inside a structured CAMERA note instead of as a
separate `[[ LIGHTING: ]]` note.  Accepts the same values — see §6.

```fountain
[[ CAMERA: FRAMING=close | SUBJECT=Nona | MOVE=static | TRANSITION=cut | LIGHTING=deep-shadow ]]
```

### MARGIN *(Milestone 5)*

`MARGIN=0.15` frames the shot from its subject's bounding box, leaving that
fraction of the frame clear on each side (a number from 0 to below 0.5).
The compiled marker's `_shot_meta` gets `"fit": "bounds"` and
`"margin": 0.15`; `pam_player.py` then frames what is visible of the
subject, where the shot takes it before the next cut, and its text at a
readable size (section 11 of `pam-player_manual.md`).  In project mode
(`--project`) every `insert` is framed this way, with the default margin
(0.12) when the note gives none.

`SUBJECT` may name several things joined by `+`, all of which a fitted
shot holds:

```fountain
[[ CAMERA: FRAMING=insert | SUBJECT=knife+bowl | MOVE=static | TRANSITION=cut | MARGIN=0.1 ]]
```

Without MARGIN, and outside project mode, a CAMERA note compiles exactly as
before.

### BUBBLE *(Phase C4b2)*

`BUBBLE=0.5` gives every uncued line of dialogue in the shot a
`"bubble_scale": 0.5` (project mode).  A fitted shot of a small figure
magnifies its speech bubbles along with it; this keeps them the size they
look in a wide shot.  A cue's own `say` steps keep what they say, and the
next CAMERA note (or scene heading) ends it.  It is a number above 0 and
at most 2.

```fountain
[[ CAMERA: FRAMING=medium | SUBJECT=Balak | MOVE=static | TRANSITION=cut | MARGIN=0.2 | BUBBLE=0.5 ]]
```

### CAMERA notes on a meeting grid *(Phase C6a)*

The compiler does nothing new for a video-meeting grid: its steps
(`meeting_grid`, `window`, `grid`; "The video-meeting grid" in
`pam-player_manual.md`) are written in the cue file, as any step is, and
a CAMERA note compiles to the marker it always did.  What changes is what
the player does with the marker while a grid is open: the shot chooses
the windows that are shown.

```fountain
[[ CAMERA: FRAMING=wide | SUBJECT=ensemble | MOVE=static | TRANSITION=cut | BUBBLE=0.7 ]]
[[ CAMERA: FRAMING=medium | SUBJECT=Douglas | MOVE=static | TRANSITION=cut | BUBBLE=0.9 ]]
```

- `SUBJECT=ensemble` shows every window that has joined.
- `SUBJECT=Douglas` shows the window Douglas is in, alone in the frame
  (speaker view); `SUBJECT=Polly+Randy` shows those two.  A subject may
  be a character, a prop, or a window's own id.
- `MOVE=static` is a cut; any other move glides the tiles over six
  frames.
- `FRAMING` and `MARGIN` have no meaning on a grid (no fitted shot is
  worked out); write the framing a reader expects.
- `BUBBLE` is, on a grid, the size of the bubbles on the screen: 0.7 is
  0.7 of the usual bubble whatever the window's magnification.

Before the grid opens (before its first window joins) a CAMERA note
frames the stage as always, so a scene can begin in a room and become a
meeting.

Two rules hold in project mode only. A cue may make its own cuts (a
`_subscene_marker` inside a timed block, on a frame of the block). A
CAMERA note after the cue's beat, before the next action, whose `FRAMING`
is that of a cut the cue makes and whose subjects are among that cut's,
stands for that cut: no second marker is placed, and the scene file has
the comment `# CUT <framing> on <subject>: made by cue <id> on frame <n>
of a block` where the note is. And a fitted cut that opens a scene (one
before the scene's first action) is placed before the scene's `before`
steps, so the scene opens on it.

---

## 6. LIGHTING vocabulary

Two values may be combined with a space.  The first sets the
exposure/contrast register; the second names the dominant source type.
All combinations are valid.

### Exposure / contrast register

| Value | Description |
|---|---|
| `evenly-lit` | Uniform exposure, minimal shadows — comedy/sitcom default |
| `high-contrast` | Strong key, minimal fill, deep shadows |
| `deep-shadow` | Extreme contrast, near-noir; almost no fill |

### Source type

| Value | Description |
|---|---|
| `practical-cool` | Lit by cool in-scene sources (screens, holograms, neon) |
| `practical-warm` | Lit by warm in-scene sources (lamps, candles, fire) |
| `motivated` | Motivated off-frame source (window, streetlamp) |
| `single-source` | One hard directional source (flashlight, spotlight) |
| `daylight` | Natural exterior daylight, even exposure |
| `golden-hour` | Warm backlit golden-hour light, long shadows |
| `candlelight` | Warm flickering practical, intimate |
| `neon` | Mixed cool/warm neon practicals |
| `screen-glow` | Subject lit by monitor/device, cool directional |

**Examples:**

```fountain
[[ LIGHTING: evenly-lit ]]
[[ LIGHTING: evenly-lit practical-cool ]]
[[ LIGHTING: high-contrast screen-glow ]]
[[ LIGHTING: deep-shadow single-source ]]
[[ LIGHTING: golden-hour motivated ]]
```

---

## 7. Action interpreter

`fountain2pam.py` reads action lines and parentheticals and attempts to
convert them to PAM actions automatically.  Lines it cannot resolve are
flagged as `# REVIEW` comments in the PAM JSON for manual editing.

### Recognized patterns

The converter recognizes the following action phrases (case-insensitive).
Where a prop name is needed, it uses fuzzy matching against the prop
registry, stripping common adjectives (small, large, golden, floating, etc.)
to find the core noun.

| Pattern | PAM action |
|---|---|
| *"sweeps in / enters / arrives"* | `fade_in` |
| *"leaves / exits / walks out / departs"* | `exit_through` (if door prop exists), else `fade_out` |
| *"rushes out / storms out"* | As above, with `run_to` instead of `walk_to` |
| *"exits through the doors / blast doors"* | `turn → run_to/walk_to(x=door) → fade_out` + REVIEW hint |
| *"walks to the \<prop\>"* | `turn → walk_to_prop → turn` |
| *"runs to the \<prop\>"* | `turn → run_to_prop → turn` |
| *"sits down / sits in / sits at"* | `turn → walk_to_prop(seat) → turn → sit_down` |
| *"stands up"* | `stand_up` |
| *"waves"* | `wave` |
| *"looks up"* | `turn` with `pose=look_up` |
| *"picks up / takes the \<prop\>"* | `pick_up` |
| *"grabs / snatches the \<prop\>"* | `pick_up` with `style=grab` |
| *"drops / puts / places \<prop\> on \<surface\>"* | `put_down` |
| *"places / sets \<prop\> on \<surface\>"* | `place_on` |
| *"moves the \<prop\> aside"* | `move_aside` |
| *"reaches for the \<prop\>"* | `reach_for` |
| *"punches / jabs / presses the button"* | `punch_button` |
| *"sticks / attaches \<prop\> to \<surface\>"* | `stick_to` |
| *"snaps a photo / photographs \<subject\>"* | `snap_photo` |
| *"hangs up / replaces the receiver"* | `hang_up` |
| *"smirks"* | `react` with `expression=smirk` |
| *"rolls her/his eyes"* | `react` with `expression=eye_roll` |
| *"jumps up / leaps up / bolts up"* | `jump_up` |
| *"dodges / sidesteps"* | `walk_to` with `style=dodge` + REVIEW hint for x |
| *"searches / rummages through the drawers"* | `search_drawers` |
| *"pats the \<prop\>"* | `pat` |
| *"carrying / holding \<prop\>"* alongside locomotion | adds `carrying=<prop_id>` to the locomotion action |
| *"goes gold / turns red / pulses orange"* | `prop_color` |
| *"stares at / looks at / gazes"* | `wait` (0.8 s) |
| *"a beat"* | `wait` (1.0 s) |
| *"starts working / works on"* | `wait` (1.0 s) |
| *"vanishes / disappears"* | `remove_prop` (if prop named) or `fade_out` |

### Prop characters

Characters whose "body" is a prop rather than a HumanGraph stick figure
are defined in the `PROP_CHARACTER_TYPES` table.  These characters
(e.g. the Governor, a dog) skip stick-figure creation; their dialogue
is routed to `prop_say` actions instead of `say`.

The current prop-character mappings:

| Character cue | Prop type |
|---|---|
| `GOVERNOR` | `dodecahedron` |
| `DOG` | `dog` (DogGraph) |

KIND tags also drive prop-character detection: a `[Kind: Dog]` tag on a
character introduction automatically routes that character to DogGraph.

### Seats

When chairs are present, each humanoid character is assigned a named seat
(e.g. `seat_lucy`, `seat_lenny`).  These keys appear in the `props` block
of the PAM JSON.  The `sit_down` interpreter walks the character to their
assigned seat before sitting.  "Seat" reflects positional assignment, not
ownership.

### Parallel locomotion

When an action line describes two or more characters moving simultaneously
("Nona and Sidel walk to the right"), the converter wraps the locomotion
actions in a `parallel` block automatically.  The converter also detects
dog-alongside-human patterns (e.g. "Ramis trots alongside Lucy") and
folds the `trot_to` into the same parallel block.

### Filler stubs for unresolved movement

When the converter detects a movement line it cannot fully resolve (e.g.
missing destination), it emits a filler `walk_to` or `run_to` with
`x=0.01` and a `_hint` comment containing a ready-to-paste replacement
template with the correct action verb, parallel wrapping (if multi-
character), and directional guidance.

### REVIEW flags

Any action line the converter cannot resolve is emitted as:

```json
{"_comment": "# REVIEW: <original line>"}
```

These are listed in the conversion summary printed to stdout.  Edit the
PAM JSON directly to replace them with the correct actions.

---

## 8. Implied prop inference

Screenplays frequently describe actions that *imply* a prop without
naming one.  "Lucy sits down" implies a seat; "Lenny types at the
computer" implies a desk.  The converter infers these props at three
confidence tiers:

| Tier | Behavior | Example trigger |
|---|---|---|
| 1 — High | Prop added automatically; hint emitted | *"sits down"* → chair inferred |
| | | *"types at the computer"* → desk inferred |
| | | *"exits"* → door inferred |
| 2 — Medium | Prop added with confirm-needed hint | *"answers the phone"* → desk placeholder |
| | | *"pours"* → desk placeholder (no vessel prop type yet) |
| 3 — Low | Hint only; no prop added | *"turns on the lights"* → ambiguous |
| | | *"picks up"* → object unspecified |
| | | *"hands X to Y"* → object unspecified |

Tier 1 and 2 inferences add the prop to the `props` block only if that
prop type is not already declared in the scene.  All tiers emit `_hint`
comments in the PAM JSON explaining the inference.

---

## 9. Command-line reference

```
python fountain2pam.py <fountain_file> [options]
python fountain2pam.py --project <dir> [--check] [--warnings-json <file>]
```

| Option | Default | Description |
|---|---|---|
| `-o <file>` | `<stem>.json` | PAM JSON output path |
| `--prompts <file>` | `<stem>_prompts.json` | Prompts output path |
| `--characters <file>` | `characters.json` (same dir) | Character registry path (JSON) |
| `--scale <float>` | `0.7` | Character height scale |
| `--clip-mode` | `per-speaker` | `per-speaker` or `timed` |
| `--prompts-only` | off | Write prompts only; skip PAM JSON |
| `--shot-count` | off | Assign `shot_label` / `shot_number` fields |
| `--csv <file>` | — | Export shot-list CSV (implies `--shot-count`) |
| `--title <text>` | From title page | Override title in output |
| `--no-comments` | off | Strip `_comment` / `_hint` entries from PAM JSON |
| `--no-validate` | off | Skip post-conversion validation checks |
| `--warnings-json <file>` | — | Also write everything that needs a look as JSON (with `--cues` or `--project`, a `cues` report too) |
| `--cues <file>` | — | Compile with a choreography cue file (section 13) *(Milestone 5)* |
| `--project <dir>` | — | Compile a project's scenes from `<dir>/project.json`; no `<fountain_file>` (section 13) *(Milestone 5)* |
| `--check` | off | With `--project`: write nothing; exit 1 if a scene file is out of date or the cue report finds anything *(Milestone 5)* |

### Clip modes

**`per-speaker`** (default) — closes a subscene whenever the active
speaker changes.  Each clip contains at most one speaker's continuous
contribution.  Recommended for Blender layout because each subscene maps
cleanly to a single camera setup.

**`timed`** — uses the original 5–10 second drama-aware window.  Clips
may span multiple speakers.

---

## 10. Output files

### `screenplay.json` (PAM JSON)

A list of action dicts consumed by `pam_player.py`.  Key action types:

| Action | Description |
|---|---|
| `title` | Title card |
| `cast` | Character definitions and palette |
| `props` | Scene prop declarations |
| `fade_in` / `fade_out` | Character entrance / exit |
| `say` / `prop_say` | Speech bubble (with `os_bubble: true` in phone mode) |
| `walk_to` / `walk_to_prop` | Locomotion |
| `run_to` / `run_to_prop` | Fast locomotion |
| `trot_to` | Dog locomotion |
| `sit_down` / `stand_up` | Seated/standing transitions |
| `turn` | Pose change (`standing_front`, `standing_side`, `look_up`) |
| `wave` | Arm wave; `hand` key selects `"right"` (default) or `"left"` |
| `parallel` | Simultaneous actions |
| `spawn_prop` / `remove_prop` | Add/remove scene props |
| `prop_color` | Change a prop's color |
| `on_screen_text` | Centered on-screen text |
| `caption` | Subtitle / caption overlay |
| `sound_cue` | Diegetic sound label flash |
| `zone_shift` | Sub-location transition |
| `pick_up` / `put_down` | Prop interaction |
| `place_on` | Set carried prop onto surface |
| `move_aside` | Push prop laterally |
| `reach_for` | Arm extension toward prop |
| `punch_button` | Sharp tap at button panel |
| `stick_to` | Attach prop to surface |
| `snap_photo` | Point-and-flash photograph |
| `hang_up` | Return phone to cradle |
| `react` | Expression glyph (`smirk`, `eye_roll`) |
| `jump_up` | Eager upward body translation |
| `dodge` | Lateral sidestep |
| `search_drawers` | Rummaging macro |
| `pat` | Repeated gentle tap |
| `exit_through` | Walk to door + disappear |
| `elevator_open` | Slide elevator doors fully open |
| `elevator_close` | Slide elevator doors closed; `fraction` key for partial close |
| `focus` / `focus_reset` | Dim/brighten characters *(v0.9.7)* |
| `_subscene_marker` | Camera-mode sync point (for `pam_player --camera-mode`) |

Entries prefixed with `_comment` or `_hint` are editorial notes; they
carry no animation weight and can be stripped with `--no-comments`.
`_subscene_marker` entries are always preserved regardless of
`--no-comments` — they are required by `pam_player --camera-mode`.

### `prompts.json`

Structured shot descriptions for Blender layout and still-image
generation.  Top-level structure:

```json
{
  "title":          "Too Nice to Die",
  "source":         "tntd.fountain",
  "subscene_count": 42,
  "characters":     { ... },
  "scenes": [
    {
      "scene_heading": "INT. VENUS CITY OBSERVATORY - NIGHT",
      "setting":       "...",
      "subscenes": [
        {
          "subscene_id":          "venus_city_obs_ss01",
          "estimated_duration_s": 6.2,
          "drama_type":           "neutral",
          "shot_meta": {
            "framing":    "wide",
            "subject":    "ensemble",
            "move":       "drift",
            "transition": "hold",
            "lighting":   ["evenly-lit", "practical-cool"],
            "freeform":   false
          },
          "beat_summary":    ["Governor says: \"I'm waiting...\""],
          "video_prompt":    "...",
          "negative_prompt": "...",
          "still_prompts":   { "first_frame": "...", "last_frame": "...", ... }
        }
      ]
    }
  ]
}
```

When `--shot-count` is active, each subscene also contains:

```json
"shot_label":  "S-03",
"shot_number": 3
```

### Shot-list CSV (`--csv`)

One row per subscene.  Columns: `shot_label`, `shot_number`, `subscene_id`,
`scene`, `duration_s`, `drama_type`, `framing`, `subject`, `move`,
`transition`, `lighting`, `beat_summary`, `negative_prompt`.

---

## 11. Character registry

### Overview

`fountain2pam.py` maintains a `characters.json` file alongside your
Fountain source.  This file is the single source of truth for canonical
character definitions — colors, build, gender, style — across all scenes
in your project.

The registry solves a common problem: in a multi-scene project, characters
like Chava or Freydoon appear in many scene files.  Without the registry,
their full definition (color, torso_color, build, gender, style) has to be
copy-pasted into every `[[ CHARACTER: ]]` annotation.  With it, you define
each character once; subsequent scenes inherit the stored definition
automatically.

### How it works

On every conversion run:

1. **Read** — `characters.json` is loaded and any stored canonical fields
   are merged into the current scene's cast block, filling in anything not
   explicitly overridden in the Fountain+ annotations.

2. **Convert** — the screenplay is converted normally.  Scene-specific
   fields (`offset`, `scale`, `pose`) are always set by the scene and are
   never overridden by the registry.

3. **Write** — canonical fields from the converted cast block are written
   back to `characters.json`, creating or updating each character's entry.

### Canonical vs. scene-specific fields

| Canonical (stored in registry) | Scene-specific (never stored) |
|---|---|
| `figure_type` | `offset` |
| `build` | `scale` |
| `gender` | `pose` |
| `color` | |
| `torso_color` | |
| `style` | |
| `default_scale` | |

`default_scale` is the scale stored from the first scene that defines it.
Individual scenes may still override `scale` freely — a character can
appear full-size in one scene and miniaturized in another.

### Color authority *(v0.9.8 fix)*

The `characters.json` file is authoritative for color.  When a character
has a `color` field stored in the registry, the converter re-derives the
full six-key palette from it and stamps it into the character's `style`
dict, overwriting any round-robin palette that was assigned during
conversion.

A `[[ CHARACTER: color=... ]]` annotation in the Fountain file is applied
during conversion *before* the registry is consulted, but if its color
differs from the stored color, the stored color prevails.  This is the
desired behavior when `tntd_characters.json` is the canonical palette
file — it ensures that characters like Freydoon, Brad, and Mrs. Bosch
always render with their designated colors regardless of which scene file
is being converted.

To change a character's canonical color, edit `characters.json` directly.

### Example `characters.json`

```json
{
  "chava": {
    "figure_type": "human",
    "build": "narrow",
    "gender": "female",
    "color": "#e8943a",
    "torso_color": "#7a4010",
    "style": {"head_label": "Chava"},
    "default_scale": {"sy": 0.48, "sx": 0.48, "anchor": "lankle"}
  },
  "freydoon": {
    "figure_type": "human",
    "build": "default",
    "gender": "male",
    "style": {
      "head_label": "Freydoon",
      "edge_color": "#e8a87c",
      "node_color": "#7a4a2a",
      "node_stroke": "#f0c090",
      "head_color": "#5a3010",
      "head_stroke": "#f5d0a0",
      "highlight_color": "#fde8c0"
    },
    "default_scale": {"sy": 0.7, "sx": 0.7, "anchor": "lankle"}
  }
}
```

### Custom registry path

By default the registry is written to `characters.json` in the same
directory as the `.fountain` file.  Override with `--characters`:

```
python fountain2pam.py scene_b.fountain --characters ~/tntd/tntd_characters.json
```

---

## 12. Validation and patch guide

### Validation

After each conversion, `fountain2pam.py` runs a validation pass over the
generated PAM JSON and prints any warnings to the console.  Warnings do
not stop the conversion — they are advisory.

#### Checks performed

| Check | Example warning |
|---|---|
| Character used in action but not in cast | `'chava' used in 'fade_in' but not found in cast` |
| Prop referenced but never declared | `prop 'laptop' used in 'remove_prop' but never declared` |
| `parent` key references unknown name | `parent=brad not found in cast or props` |
| `remove_prop` targets undeclared prop | `remove_prop 'chava_cap' was never declared or spawned` |
| Prop action references undeclared prop | Various prop actions (`elevator_open`, `elevator_close`, etc.) checked |

#### Example output

```
────────────────────────────────────────────────────
VALIDATION WARNINGS
────────────────────────────────────────────────────
  ⚠  'chava_cap' used in 'fade_out' but not found in cast.
  ⚠  prop 'chava_bouquet' used in 'remove_prop' but never declared.
────────────────────────────────────────────────────
```

#### Suppressing validation

Pass `--no-validate` to skip the validation pass entirely — useful during
rapid iterative editing when you know warnings are expected:

```
python fountain2pam.py scene.fountain --no-validate
```

### Patch guide *(new in v0.9.7)*

After validation, the converter runs a **patch guide** that checks for
common issues requiring manual edits.  The guide prints to the console and
also appends `_comment` entries at the bottom of the PAM JSON.

Patch guide checks include:

| Check | Category |
|---|---|
| Prop-character (dog, dodecahedron) has no `spawn_prop` | `PATCH` |
| Prop-character `spawn_prop` appears after first `prop_say` | `PATCH` |
| Dog spawn at `x=0.0` (likely needs repositioning) | `PATCH` |
| Movement lines needing manual x targets | `PATCH` |
| Palette mismatch heuristics (Lucy, Lenny color checks) | `PATCH` |
| Character using CLI default scale 0.7 | `PATCH (optional)` |
| `pan-up` markers missing tilt parameters | `PATCH` |
| Camera markers reference buildings but no `scene_objects` block | `PATCH` |
| Costume accessories mentioned but no spawn generated | `PATCH` |
| Spurious wide/static shot before a `pan-up` | `PATCH` |

Example output:

```
──────────────────────────────────────────────────────────
PATCH GUIDE  (manual edits needed in PAM JSON)
──────────────────────────────────────────────────────────
  ⚠  'dog' (dog) has no spawn_prop — add one after fade_in.
  ⚠  2 movement line(s) need manual x targets — replace
     # REVIEW comments with walk_to / run_to / trot_to.
  ℹ  'brad' uses CLI default scale 0.7 — add scale=<float>
     to CHARACTER annotation for a per-character override.
──────────────────────────────────────────────────────────
(Hints also written as _comment entries at bottom of JSON.)
```

---

## 13. Choreography cues and projects

*Milestone 5 of "PAM: The Road to Blender".*  The screenplay should stay
readable as a screenplay.  Movement the action interpreter can read off
the prose ("Bob walks to the left") still compiles automatically;
choreography it cannot (a pull on a wrist that does not move, a knife
that comes apart) is written once, by hand, in a **cue file**, and named
in the screenplay by a beat note (section 4, BEAT).  Recompiling the
screenplay then copies the cue in, so it never overwrites hand-authored
choreography.

### The cue file

```json
{
 "cue_format": 1,
 "scenes": {
  "scene2": {"before": [{"action": "set_background", "color": "#a9c8e6"},
                        {"action": "fade_in", "who": "isaac", "rt": 0.2}],
             "after": []}
 },
 "cues": {
  "s02_draws_knife": {"scene": "scene2",
                      "steps": [{"action": "morph", "who": "abraham",
                                 "pose": "look_up_point", "frames": 6}],
                      "note": "anything"},
  "s02_slings_rope": [{"action": "prop_transition", "prop": "rope",
                       "frames": 9, "attached": {"to": "abraham",
                                                 "joint": "rshoulder"}}],
  "s02_short_ceremony": []
 }
}
```

- A **cue** is a list of PAM steps, any steps a scene may have (timed
  blocks, sequences, prop transitions, camera markers, lines of dialogue),
  or an object with `steps` and, optionally, `scene` (the scene its beat
  belongs to; the compiler checks it) and `note`.
- An **empty cue** compiles to nothing: use it for a line of dialogue that
  another cue already speaks on an exact frame, so that it is not spoken
  twice.
- `scenes` is for project mode: the steps each scene file starts
  (`before`) and ends (`after`) with, such as its background, its props
  and who is on stage when it opens.
- `scenes.<scene>.say` *(Milestone 6)*: keys that every uncued line of a
  character gets in that scene, added to the `say` step the line
  compiles to (a cued line has its own steps).  For example, Abraham
  stands to the left of Isaac in Scene 2, so his bubbles go on his left:

  ```json
  "scene2": {"before": [ ... ], "after": [ ... ],
             "say": {"abraham": {"side": "left"},
                     "isaac": {"side": "right"}}}
  ```

  A value must be an object for each character; otherwise the cue file
  is rejected.  Without `say`, uncued lines compile as before.

  *(Milestone 11a)* A character's object may also hold `lines`: keys
  for one uncued line by itself, named by the line as it is spoken.
  They are added over the character's other keys, for that line only.
  It is how one bubble is moved off something it would cover
  (`bubble_offset`, see the player manual), without a beat note in the
  screenplay:

  ```json
  "say": {"donkey": {"side": "right",
                     "lines": {"Watch your feet.":
                                   {"bubble_offset": [-0.92, 1.23]}}}}
  ```

  The text is matched whole, with runs of spaces counted as one; a long
  line that the compiler splits into several bubbles is named piece by
  piece.  An entry that matches no uncued line of that character in the
  scene is reported when the project is compiled.

### Introductions *(Milestone 11a)*

A project can take the names off its characters' heads and float each
name over the head once, the first time the character is in the shot
(`introductions` in the player manual).  It is one setting in
`project.json`:

```json
"introductions": {"with": {"kemuel_napkin": "kemuel"}}
```

or `"introductions": true` for the defaults.  The object may hold
`hold` and `fade` (seconds), `font_size`, `color`, and `with`, which
ties the words printed on a prop to a character.  The optional `display` map changes the text shown for a character without combining introductions. Four more keys place
and order the names (see the player manual): `offset` moves one
character's name, `clear` lists props a character carries that its
name must stay above, `groups` gives several characters one name
(`"groups": {"Guards": ["guard2", "guard1"]}`; the group's name stands
for theirs when the scenes are planned), and `after` holds a name back
until another has finished.  Every character these name must be in the
cast.  The compiler writes
an `introductions` step at the top of every scene.  Its `who` lists
the characters that scene introduces: those named by the scene's steps
whose name (the cast's `head_label`) no earlier scene has used.
Characters with the same name are listed together and share one
introduction.  The player waits, within that scene, for the character
to come into the shot; if it never does there, the player says so and
the name is not shown.  A cue can show a name or a prop's words again
with an `introduce` step.  A project without the setting compiles as
before.

### Gestures, comedy routines and acting in cues

*Phase C6b.*  A cue is a list of player steps, so the gestures and
comedy routines of the player manual ("Gestures, comedy routines and
acting modifiers") go in a cue as they are, and so does an `acting`
block on any of them or on a walk:

```json
"s03_hears_the_news": [
  {"action": "parallel", "id": "s03_news", "do": [
     {"action": "spit_take", "who": "bob", "prop": "mug",
      "spray": "spray", "target": "alice"},
     {"action": "say", "who": "alice", "text": "You're fired.",
      "at": 14, "frames": 14},
     {"action": "recoil", "who": "alice", "target": "bob", "at": 36}]}],
"s03_slinks_off": [
  {"action": "walk_to", "who": "bob", "x": -5.0,
   "acting": {"emotion": "sad"}}]
```

### Follow-through in cues

*Phase C7a.*  Tails and long ears that lag behind the skeleton are
turned on for a character in the sidecar's cast, not on its `CHARACTER`
line, so the screenplay stays as it is:

```json
"randy": {"figure_type": "quadruped", "build": "retriever",
          "scale": 0.42, "talk": true, "follow": true}
```

The same key makes a person's loose garments lag (Phase C7b: a `cape`, a
`scarf` or `coattails` in the `outfit`); `{"cloth": 1.6}` sets how loose.

A cue turns it on or off for part of a scene with the `follow` step, and
wags a tail with `wag`.  A wag moves no joint, so inside a timed block
it adds no frames to the scene and can share them with the same
character's line or walk:

```json
"s01_stare": [
  {"action": "parallel", "id": "s01_stare", "do": [
     {"action": "face", "who": "randy", "ears": "up", "frames": 3},
     {"action": "wag", "who": "mr_mio", "cycles": 2, "frames": 12,
      "at": 5},
     {"action": "wait", "at": 3, "frames": 14}]}]
```

A `wag` on its own in a cue takes its frames (six a cycle unless it
says), as any step does; to keep a scene's length, put it in a block or
in place of a `wait` of the same length.

### Educational actions in cues

The educational actions (Phase C6b, second half) go in the same way.
The board and what is to be written on it are props of the scene's
setup, and a cue writes it:

```json
"scenes": {"scene1": {"before": [
  {"action": "props", "items": {"board": {"type": "blackboard",
     "x": 0.0, "y": -2.6, "content": [
       {"id": "thm", "text": "a + b = c", "x": -0.44, "y": 0.3}]}}}]}},
"cues": {"s01_writes_theorem": [
  {"action": "write_on", "who": "ada", "prop": "board", "item": "thm"}]}
```

The compiler copies them and does not look inside: `pam-validate` on the
compiled scene checks them.  An uncued action line ("Bob trips.") still
compiles as it did; the action interpreter has not been taught the new
names, so that no existing screenplay compiles differently.

### How an element compiles

| The element has | It compiles to |
|---|---|
| no beat note | what it compiled to before Milestone 5 |
| beats, one or more with a cue | a `# CUE id (n steps): <its prose>` comment and the cue's steps, for each beat in order; a beat of the element that has no cue leaves a `# REVIEW: beat id has no cue` comment |
| beats, none with a cue | what it compiled to before (and the report lists the beats) |

The steps are copied: the compiled file never shares an object with the
cue file, and two beats with the same cue get two copies.  The speaker of
a cued line of dialogue is faded in first if they are not on stage, as
for any line.

### The report

With `--cues` or `--project` the console ends with a **Cues** section, and
`--warnings-json` writes it as `"cues"`:

| Key | What it lists |
|---|---|
| `cues_used` | every cue compiled: id, scene, line, number of steps |
| `orphaned_cues` | cues whose beat no longer appears in the screenplay |
| `beats_without_cues` | beats the cue file has no cue for (their element was compiled automatically) |
| `duplicate_beats` | beats that appear more than once |
| `invalid_beats` | `[[beat: ...]]` notes whose value is not an identifier |
| `misplaced_beats` | beat notes next to nothing a cue can replace (section 4) |
| `wrong_scene` | cues whose `scene` is not the scene their beat is in |
| `orphaned_scene_setups` | `scenes` entries for a scene the project does not have |

```text
Cues:       cues/animation_cues.json  (40 compiled, 1 orphaned, 1 beat(s) without a cue)
  ⚠  orphaned cue 's02_knife_breaks': no [[beat: s02_knife_breaks]] in the screenplay
  ⚠  beat 's02_knife_snaps' (line 105, scene2) has no cue; compiled automatically
```

### Projects

`--project DIR` compiles a whole animation project.  `DIR/project.json`
says where everything is:

```json
{
 "project": "abe-isaac",
 "source": {"file": "source/script.fountain",
            "copy_of": {"repository": "wdjoyner/writing-guides",
                        "path": "shorts/abe-and-isaac/script.fountain",
                        "commit": "<the commit it was copied from>",
                        "sha256": "<of the copy>"}},
 "cues": "cues/animation_cues.json",
 "sidecar": "pam_sidecar.json",
 "scenes": ["scene1.json", "scene2.json", "scene3.json",
            "scene4.json", "scene5.json", "scene6.json"]
}
```

`source` may also be a plain path.  The screenplay kept with the project
is a copy of the authoritative literary version (for the short, the script
in `writing-guides`); `copy_of` records which, so that the copy is
reproducible.  In project mode:

- each **scene heading** compiles to the next file in `scenes` (the
  screenplay must have as many headings as the project has scene files);
- the **cast and props come from the project**: no `title`, `cast` or
  `props` block is written (the player merges the sidecar), nothing is
  written next to the screenplay (`characters.txt`, `characters.json`),
  and the line-by-line interpreter's invented props (chairs, doors, desks)
  are not used: an uncued line that would need one, or that would move a
  prop the continuity ledger carries, is left as a `# REVIEW` comment with
  the reason;
- a **camera cut is placed where each structured `CAMERA` note is**
  (a `_subscene_marker` named `<scene>_shotNN`), instead of once per
  speaker's clip; every `insert`, and every shot with `MARGIN`, is framed
  from its subject's bounding box (`"fit": "bounds"`);
- each scene starts with its `before` steps and ends with its `after`
  steps from the cue file, and has no automatic closing `fade_out`;
- the scene files are written only when they change, as JSON with a
  one-space indent, after a comment that says they are compiled output.

```bash
python fountain2pam.py --project projects/abe-isaac            # compile
python fountain2pam.py --project projects/abe-isaac --check    # up to date?
./pam-validate --project projects/abe-isaac                    # the ledger
```

`projects/balak-balaam` (Phase C4b2) is the second project: *Balak and
Balaam*, five scenes, every beat cued.  Two things were added for it:

- a character whose cue name has two words that its `CHARACTER` line runs
  together (`GUARD 1`, `name=guard1`) is that character: `GUARD 1` and
  `GUARD 2` are two characters, not one called `guard` (a name that is not
  run together is keyed by its first word, as always);
- a cue may make a macro (`climb`, `mount`, `read`, ...) a step of a timed
  `parallel` block, with `at` (section 14.26 of the reference book).

Prompts (`prompts.json`) are not written in project mode.

### Voiced dialogue: line notes and line audio

*Dec 2026.*  A **line note** gives a line of dialogue a stable
identifier, the way a beat note names an element:

```fountain
EVE
Twenty cards. [[line: s01.b01.l02]]
```

The identifier follows the rule of a beat identifier.  On its own a line
note does nothing.  A project whose `project.json` names a **line-audio
file** voices every line that has one:

```json
{"source": "source/script.fountain", "cues": "cues/animation_cues.json",
 "sidecar": "pam_sidecar.json", "line_audio": "line_audio.json",
 "scenes": ["scene1.json", "scene2.json"]}
```

```json
{"line_audio_format": 1,
 "fps": 15,
 "lines": {"s01.b01.l02": {"audio": "audio/s01.b01.l02.wav",
                           "frames": 47, "pause_before": 5}}}
```

- `audio` is the recorded clip, relative to the line-audio file.
- `frames` is its length in base frames (15 a second), rounded up, so the
  line is never cut short or sped up.
- `pause_before` (default 0) is the silence before the line, in base
  frames.

A line of dialogue with a line note and an entry in the file compiles to:

1. its parentheticals, as before;
2. a `wait` of `pause_before` frames, when it is not 0;
3. **one** `say` for the whole line (not one per sentence), with
   `frames` from the entry and the clip as its sound (`sfx`, with
   `"sfx_trigger": "start"`), the path written relative to the scene
   files' folder, where the player looks for sounds.

The scene's `say` defaults (`side`) and the shot's `BUBBLE` apply as to
any line.  A line whose note has no entry compiles as before.  The file
is made by whatever makes the voices: a text-to-speech script, or a
recording session.  PAM only reads it.

**A cued beat on a line wins**, as always: the cue's steps replace the
line.  To keep the recorded audio, the cue speaks the line with a `say`
step that names it:

```json
"s03.b04": [{"action": "say", "who": "adam",
             "text": "Only if the desk is otherwise empty.",
             "line": "s03.b04.l01"},
            {"action": "wait", "frames": 15}]
```

The compiler gives that step the line's `frames` and sound and removes
`"line"`.

The report gains a **Lines** section (`--warnings-json`: the same keys
beside the cue report's):

| Key | What it lists |
|---|---|
| `lines_voiced` | every line given its audio, and by what (`line`, or the cue that speaks it) |
| `lines_without_audio` | line notes the line-audio file has no entry for (compiled as before) |
| `orphaned_line_audio` | entries for lines that are not in the screenplay |
| `duplicate_lines` | line identifiers used more than once |
| `invalid_lines` | `[[line: ...]]` notes whose value is not an identifier |
| `misplaced_lines` | line notes next to no line of dialogue (dual dialogue included) |
| `unvoiced_cued_lines` | lines in a cued beat whose cue does not speak them with `"line"` |

Everything but `lines_voiced` makes `--check` fail, as the cue report's
findings do, so `pam-review` will not render a film whose voices have
gone out of step with its script.  When the clips change, recompile: a
new `frames` makes the scene files out of date.

**Joining voiced scenes.**  `pam_markers.py` (and so `pam-review`) pads
each scene's sound with silence to the length of its picture before
joining the scenes, and builds the film's sound as one track.  Before,
the scenes' sound tracks were copied end to end, and a voiced film drifted
out of sync by the gap at the end of every scene whose sound ended before
its picture (about a third of a second a scene).

---

## 14. Complete example

```fountain
Title: Too Nice to Die
Author: David Joyner

[[ KIND: Venusian | green skin, wide waist, large eyes and mouth,
   small ears and nose, minimal body hair, full head of hair,
   shorter and rounder than humans due to lower gravity ]]

[[ CHARACTER: name=chava    type=human        gender=female color=#e8943a torso_color=#7a4010 build=narrow label=Chava ]]
[[ CHARACTER: name=sidel    type=alien        gender=female color=#3dd68c label=S ]]
[[ CHARACTER: name=nona     type=alien        gender=female color=#aacc00 label=N ]]
[[ CHARACTER: name=governor type=dodecahedron gender=female color=#e8c547 label=G style=schlegel ]]

FADE IN:

INT. VENUS CITY OBSERVATORY - NIGHT

[[ MOOD: cool blue-green, holographic, bureaucratic-noir ]]
[[ SCENE POPULATION: Governor, Sidel. No other characters until Nona enters. ]]
[[ NEGATIVE: No additional human figures. No crowd. No extras.
   No faces on the dodecahedron. ]]
[[ CAMERA: FRAMING=wide | SUBJECT=ensemble | MOVE=drift | TRANSITION=hold ]]
[[ LIGHTING: evenly-lit practical-cool ]]

[[ CAPTION: Venus City — Year 2157 ]]

The GOVERNOR OF VENUS — a slowly rotating dodecahedron, gold and translucent,
about the size of a basketball — hovers at the centre of the room.
SERGEANT SIDEL [Kind: Venusian] stands at attention nearby.

GOVERNOR
I'm waiting for your report, Sergeant Sidel.

[[ CAMERA: FRAMING=medium-close | SUBJECT=Sidel | MOVE=static | TRANSITION=cut ]]
SIDEL
Madam Governor, I need to hack Earth satellites for this report.

[[ CAMERA: FRAMING=medium | SUBJECT=Governor | MOVE=static | TRANSITION=cut ]]
GOVERNOR
Approved.

[[ CAMERA: FRAMING=wide | SUBJECT=ensemble | MOVE=pan-follow | TRANSITION=cut ]]
Sidel crosses to the desk and settles in front of the computer terminal.

[[ SCENE POPULATION: Governor, Sidel, then Nona enters. No other characters. ]]
[[ CAMERA: FRAMING=wide | SUBJECT=ensemble | MOVE=static | TRANSITION=cut ]]
NONA SONNOF [Kind: Venusian] sweeps in through the blast doors.

[[ CAMERA: FRAMING=oneshot | SUBJECT=Nona | MOVE=static | TRANSITION=cut ]]
NONA
Why is my city still on forty percent power?

[[ FOCUS: ON=Nona | DIM=all_others | OPACITY=0.25 ]]

[[ CAMERA: FRAMING=insert | SUBJECT=dodecahedron | MOVE=push | TRANSITION=hold ]]
The dodecahedron dims to amber-orange.

[[ FOCUS: RESET ]]

[[ SCENE POPULATION: Sidel, Nona only. Governor exits here. ]]
[[ NEGATIVE: No dodecahedron. No geometric objects. No additional figures. ]]
[[ CAMERA: FRAMING=wide | SUBJECT=ensemble | MOVE=drift | TRANSITION=hold ]]
The dodecahedron dims, slows, and goes dark. It vanishes.

FADE OUT.
```

Running the converter:

```
python fountain2pam.py tntd.fountain \
    -o tntd.json \
    --prompts tntd_prompts.json \
    --shot-count \
    --csv tntd_shots.csv
```

On the first run this creates `characters.json` in the same directory.
Subsequent scene files inherit Chava's color, build, and gender without
repeating the full `CHARACTER` annotation.

---

## 15. Changelog

### Voiced dialogue (PAM 1.0.1, Dec 2026)

- **Line notes and line audio** (section 13, "Voiced dialogue"): in a
  project with a `line_audio` file, a line of dialogue with a
  `[[line: id]]` note compiles to one `say` as long as its recorded clip,
  with the clip as its sound; a cue speaks a line with its audio with
  `"line"`.  Without a `line_audio` file nothing changes.
- **Back-to-back speeches by one character.**  The compiler's place in
  the raw script now moves past each speech it compiles.  Before, a
  second speech right after the first by the same character found the
  first one's cue line again, and a beat or line note on the second
  speech was reported as misplaced.  No screenplay in the repository
  compiles differently.
- **pam_markers.py** pads each scene's sound to its picture when it joins
  scenes, so voiced films stay in sync.

### Phase C7b (PAM 1.0.1)

Nothing changed in the compiler.  A cape, a scarf and coattails are
garment types of the player's wardrobe ("Loose garments" in the player
manual): they go in a character's `outfit` in the sidecar's cast, and
`"follow": true` beside it makes their hems lag.  A costume the script
should mention is a line of the script, as before (Balak's "a red cape
snapping behind him" in *Balak and Balaam*).

### Phase C7a (PAM 1.0.1)

Nothing changed in the compiler: its output for any screenplay, with or
without a cue file, is what it was.  Follow-through (the player manual's
"Follow-through: tails and ears that lag, and a wag") is asked for
outside the screenplay's text: `"follow"` goes in a character's entry in
the project's `pam_sidecar.json` cast, and a cue may use the player's
`follow` and `wag` steps ("Follow-through in cues", section 13).

### Phase C6b, second half (PAM 1.0.1)

Nothing changed in the compiler: its output for any screenplay, with or
without a cue file, is what it was.  Cues may now use the player's
educational actions (`write_on`, `deal`, `demonstrate`, and `point` with
a pointer in the hand), and a cue file's `props` may declare a
`blackboard`, a `pointer`, a `card`, a `deck` or a `graph` ("Gestures,
comedy routines and acting in cues", section 13).  `catalog/` lists
every action and prop with a JSON example to copy into a cue.

Added after it, again with no change to the compiler: a cue may use the
player's `mark` step, which marks a `graph` by lists of vertices and
edges (`{"action": "mark", "prop": "g", "vertices": [0, 2, 5]}`) in
place of the sums of 2^k its display holds.

### Phase C6b, first half (PAM 1.0.1)

Nothing changed in the compiler: its output for any screenplay, with or
without a cue file, is what it was.  Cues may now use the player's
gestures (`point`, `beckon`, `applaud`, `cross_arms`, `salute`) and
comedy routines (`trip`, `stumble`, `double_take`, `recoil`,
`spit_take`), and may give any of them, or a `walk_to` or `run_to`, an
`acting` block ("Gestures, comedy routines and acting in cues",
section 13).  A cue file's `props` may declare a `spray`.

### Phase C6a (PAM 1.0.1)

Nothing changed in the compiler: its output for any screenplay, with or
without a cue file, is what it was.  Cues may now use the player's
`meeting_grid`, `window` and `grid` steps, and while a grid is open the
player reads a CAMERA note as a choice of windows ("CAMERA notes on a
meeting grid", section 5).

### Milestone 6, Stage 6c (PAM 1.0.1)

Nothing changed in the compiler: its output for any screenplay, with or
without a cue file, is what it was.  Cues may now use the player's
Stage 6c syntax, which the compiler copies as it is:

- the routines **`reach_and_tighten`** (phases `reach`, `cinch`, `tug`,
  `settle`; its `target` may be a prop), **`altar_tumble_hug`** (phases
  `embrace`, `flex`, `close`, `tumble`, `land`, `hold`, `let_go`) and
  **`hoist_overhead`** (phases `grab`, `lift`, `carry`; key `x`), with
  their phases settable by acting phase inside a `perform` and played
  apart by giving the other phases 0 frames;
- **`screen_fade`**, the frame fading to a color (a FADE OUT; a step of
  a timed block too);
- **`bubble_scale`** on a `say`: a smaller bubble for a shot framed
  closer than the full width;
- the tic fragments `fumble_l`, `count_off_l` and `gnaw`, and nine
  more acting poses.

A beat note may stand on a transition such as `FADE OUT.`: with a cue it
compiles to the cue (in the *Abraham and Isaac* project that cue is
empty, since the fade is a step of the shot before it), as an action
line does; without one it is a review comment, as before.  A `CAMERA`
note with `MARGIN` may name several subjects (`SUBJECT=Isaac+Abraham+
rock+barbell`): the shot is fitted to all of them, as an insert's two
subjects always were.  See section 9 of `pam-player_manual.md`.

### Milestone 6, Stage 6b (PAM 1.0.1)

Nothing changed in the compiler: its output for any screenplay, with or
without a cue file, is what it was.  Cues may now use the player's
Stage 6b syntax, which the compiler copies as it is:

- the routines **`catch_by_collar`** (phases `slip`, `catch`, `dangle`,
  `set_down`) and **`tie_wrist_loop`** (phases `approach`, `wind`,
  `knot`, `yank`, `let_go`), with their phases settable by acting phase
  inside a `perform` (`"frames_dangle": "reaction"`), and played apart
  by giving the other phases 0 frames;
- the tic fragments `pant`, `leg_kick`, `tremble`, `bar_bounce` and
  `wrist_tug`;
- 21 more acting poses (crawling, climbing, catching his breath,
  dangling, sitting sideways and lying back, a heroic pose, ...).

A beat with a cue may stand on a line of dialogue as well as on an action
line, as before: in the *Abraham and Isaac* project most acted lines of
Scenes 3 and 4 have one, and their cues speak the line inside a
`perform` with the gesture that goes with it.  See section 9 of
`pam-player_manual.md`.

### Milestone 6, Stage 6a (PAM 1.0.1)

All opt-in: a screenplay compiled without a cue file, or with a cue file
that does not use it, comes out as before.

- **`scenes.<scene>.say`** in the cue file — keys that every uncued line
  of a character gets in that scene (section 13).
- Cues may use the player's new Milestone 6 syntax (`perform`, `react`
  with `fragment`, `sound_cue` on the frame clock, the acting poses, the
  `barbell` and `magazine` props): the compiler copies a cue as it is,
  so nothing changed here for them.  See section 9 of
  `pam-player_manual.md`.

### Milestone 5 (PAM 1.0.1)

All opt-in: a screenplay compiled without `--cues` or `--project` comes out
as before, beat notes and all.

- **Choreography cues** — `[[ beat: id ]]` notes, `--cues`, the cue file
  and its report: orphaned cues, beats without cues (section 13).
- **Projects** — `--project` and `--check`, `project.json` (section 13).
- **MARGIN** — a `CAMERA` sub-key: frame the shot from its subject's
  bounding box (section 5).  `SUBJECT` may join names with `+`.
- Importing `fountain2pam` into a process that already has Manim no longer
  replaces the `manim` module.

### v0.9.8

- **Color authority fix** — `characters.json` is now authoritative for
  character colors.  When a stored record carries a `color` field, the
  palette is re-derived and stamped into the entry's `style` dict,
  overwriting any round-robin fallback color.  This ensures consistent
  palettes across multi-scene projects when using a canonical
  `tntd_characters.json`.

### v0.9.7

- **FOCUS annotation** — new beat-scoped `[[ FOCUS: ... ]]` note to
  dim/brighten characters for attention direction.  Supports structured
  `ON=` / `DIM=` / `OPACITY=` / `BRIGHT=` / `RT=` sub-keys and
  shorthand reset (`RESET`, `off`, `clear`, `all`).
- **Patch guide** — post-conversion patch guide prints actionable
  warnings and appends `_comment` entries to the PAM JSON.  Covers
  missing prop-character spawns, dog positioning, movement x-targets,
  palette mismatches, default scale, pan-up tilt parameters, missing
  scene_objects, costume accessories, and spurious wide shots.
- **Filler stubs** — unresolved movement lines now emit a filler
  `walk_to`/`run_to` with `x=0.01` and a `_hint` containing a
  ready-to-paste replacement template.

### v0.9.6

- **CAPTION annotation** — on-screen caption/subtitle support with
  shorthand and structured (`TEXT=`, `POSITION=`, `DURATION=`, `STYLE=`)
  formats.
- **SOUND annotation** — diegetic sound cue labels (`RING!`, `KNOCK`,
  `DING!`) flashed by `pam_player.py`.
- **PHONE annotation** — intercut telephone mode sets `os_bubble: true`
  on subsequent `say`/`prop_say` actions for dashed speech bubbles.
- **PRODUCTION NOTE annotation** — non-rendering metadata notes for
  performance/dubbing guidance.
- **ZONE (dot-slug)** — sub-location headings (`.Secretary's pod`)
  emit `zone_shift` actions instead of full scene breaks.
- **`pan-down` camera move** — tilts down from signage to character.
- New action patterns: `jump_up`, `dodge`, `search_drawers`, `pat`.

### v0.9.5

- Tiered implied prop inference (3-tier system for seats, desks, doors,
  phones, vessels, lights, etc.).
- Character description extractor with `[Kind]` tag stripping.

### v0.9.3–v0.9.4

- **CHARACTER annotation** — declare characters in Fountain and sync to
  `characters.txt` and `characters.json`.
- `characters.json` registry with canonical vs. scene-specific field
  separation.
- Automatic palette derivation from `color=` hex value.
- `torso_color` support for uniforms and jackets.

### v0.9.2

- **LIGHTING annotation** — standalone and embedded sub-key with
  exposure/contrast register and source type vocabulary.
- Lighting prose generation for `[SHOT / CAMERA]` and
  `[SETTING / ATMOSPHERE]` paragraphs.

### v0.9.1

- **CAMERA annotation** — structured (`FRAMING=`, `SUBJECT=`, `MOVE=`,
  `TRANSITION=`) and freeform formats.
- Shot-count system (`--shot-count`, `--csv`).
- `per-speaker` clip mode (default).
- `_subscene_marker` entries for `pam_player --camera-mode`.

---

*fountain2pam.py v0.9.8 — PAM / TNTD project*
