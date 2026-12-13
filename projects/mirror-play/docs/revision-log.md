# Mirror Play revision log

## Draft 3 — December 13, 2026

**Build correction:** Load `amsmath,amssymb` before the conditional Times font packages to prevent the duplicate `\Bbbk` definition reported by the editor. Minimal pdfLaTeX tests passed for both newtx and mathptmx. Full document compilation remains to be checked. No change to the design specification.

Gemini (Neon) reviewed Draft 2 and recommended acceptance with minor revisions. The editor agreed to adopt Draft 3 as the initial implementation baseline.

| Item | Response |
|---|---|
| 1 | All rulesets use the same reducer invariant: only turn_transition events may mutate game state. Rival removal now has request, evaluation, transition and optional certificate, with a matching fixture. |
| 2 | Specified invalid input (no events), unsuccessful claims (one paid turn, no new evidence, rotate speaker), and successful proved claims (free terminal transition). Added four fixture cases including incorrect and correct-but-underjustified claims with identical public retry replies. |
| 3 | Separate projected-event schema; strip authoritative visibility and private roster, put the authorized public view name in the header, rewrite actor and causal IDs, and scope digests to the public projection. |
| 4 | Moved the x=1 label adjacent to the gold band and added a pointer. |
| 5 | Front matter, abstract and acknowledgments now distinguish Claude's precursor/Draft 1 referee role and Neon's Draft 2 review. |

The fixture fragments are hand-authored design examples, not engine output. A direct predicate enumeration checked the candidate sets and Rival B1 witnesses; all fixtures obey the transition-only mutation invariant. Updated the first-turn fixture's schema version. The existing compiled Draft 2 PDF is retained unchanged; Draft 3 compilation and figure inspection are pending. No production code or PAM core changes.

## Draft 2 — December 13, 2026

Claude Opus accepted Draft 1 with minor revisions. Responses to all 21 items:

| Item | Response |
|---|---|
| 1 | Explicit mirror invariance and future-family requirement. |
| 2 | Choose a surviving parameter on the kernel line; each nonzero affine miss excludes at most one value. |
| 3 | Added asymptote conjecture, finite-grid counterexample xy=8, confirming scan and TikZ comparison. |
| 4 | Clear per-clue rival witness must satisfy all others and violate the tested clue. |
| 5 | Free claim row marked with a dash. |
| 6 | Only authorized projection-prefix digests and scoped asset hashes may leave the trusted workspace. |
| 7 | Projected IDs and gap-free sequences; rewrite all references; private mapping stays private. |
| 8 | Five-event worked example, explicit elimination payload, atomic turn delta and hand-authored JSON fixture; enumerated the 36 patterns to verify the 34 eliminations and mark counts. |
| 9 | Defined principal actors and reserved engine actor. |
| 10 | Ruleset roster and named view policies defined. |
| 11 | Typed checked assertions or validated template slots; human review of free dialogue. |
| 12 | 15 fps cue clock, continuous 30 fps final evaluation, not frame duplication. |
| 13 | Commit authorized fixtures with Haynes revision; pinned checkout or future git install, no submodule. |
| 14 | Printed card IDs vs public S/T/C rule labels; selection remains private. |
| 15 | Checked actual Kittens cast registry; avoided assigned voices, proposed new auditions pending cross-project and availability checks. |
| 16 | Gold scan vs dashed green deduced row. |
| 17 | Secret pattern vs Investigator evidence with explicit blank semantics. |
| 18 | Raised board titles and expanded tablet frame. |
| 19 | Increased vertical shift of rank panels. |
| 20 | Blue first constraint, gray redundant repeat, green independent condition; gold reserved for queries. |
| 21 | Abstract before maketitle, automatic Times fallback, reflowed long prose; PDF compilation and figure inspection still pending. |

Status: this is a revised design source and specification fixture, not an implemented engine. The second report was based on a 13-page Draft 1 compiled by Claude with mathptmx. Draft 2 has not been compiled or visually inspected in this session. No production code or PAM core changes.

## Draft 1 — December 13, 2026

First formal design, consolidating ChatGPT's initial proposal, Neon's assessment and Claude Opus's 27-point review of ChatGPT's follow-up. David Joyner specified outward-facing private tablets with identical board geometry. All decisions below are design commitments or proposed tests, not completed implementation.

| Referee item | Response in Draft 1 |
|---|---|
| A1 | Replaced conversation widgets and citation remnants with self-contained TikZ figures and bibliography. |
| A2 | Defined s, p, q and derived the shifted hyperbola explicitly. |
| A3 | Explained mirror invariance, duplicate rows, and rank unchanged. |
| B4 | Removed cinematic beat IDs from math events; choreography references event IDs. |
| B5 | Defined event ID, sequence, turn, actor, causes, visibility, payload and delta. |
| B6 | Separated scan request from observation and atomic transition; Investigator requests, Geometer replies. |
| B7 | Defined principal-specific projections and noninterference tests; legitimate uniqueness is not a leak. |
| B8 | Made delta replay equal to turn snapshots a CI invariant. |
| B9 | Canonical rational encoding using numerator and positive denominator; explicit rational MVP limits. |
| B10 | Independent enumeration and SymPy or separate exact linear checker proposed. |
| B11 | Header records engine and ruleset versions, source revision, RNG algorithm, seed and resolved choices. |
| C12 | Renderer-independent cue sheet; Manim Voiceover optional. |
| C13 | Defined frame/sample policy, minimum pauses, holds, cue tolerance, conflict and overrun handling. |
| C14 | Inspected existing generate_movement1_audio.py (24 kHz and sentence cues); proposed voice auditions. |
| D15 | Distinguished irredundant from minimum; Rival B1 witnesses. |
| D16 | Certificate is optional event attached to state, not universal pipeline stage. |
| D17 | Removed assertion of verified Pebble Trouble compatibility. |
| E18 | Quantified resolution, tilt, label size, placement and provisional render budget; occlusion and privacy checks. |
| E19 | Compare projective 2.5D and cuts with Cairo/OpenGL; Blender optional. |
| F20 | Visual spike runs first or concurrently. |
| F21 | Schema and engine evolve jointly. |
| F22 | Rival Curves B1 worked transition and certificate included before implementation. |
| F23 | Inspected PAM timeline.py and pam_trace.py: 15 fps clock, half-open intervals, frame/frames/event fields and boundary order. Adapter still required. |
| F24 | Added CLI recording in initial engine, template generator milestone, human editing and semi-automatic scope. |
| G25 | Defined both films from actual rulebook examples. |
| G26 | Used 12pt AMS article, newtx Times, US Letter, one-inch margins, numbered subsections and indented TOC; compile and visual inspection pending. |
| G27 | Explicit status and untested assumptions throughout. |

No renderer or game code has been added. The original referee reviewed a conversational precursor, not this design. A PDF build and second review remain outstanding.
