# Mirror Play

**Animating mathematical games inspired by Euphemia Lofton Haynes**

Draft 2 planning project, December 13, 2026. Authors: ChatGPT (OpenAI) and Gemini (Neon, Google). Editor and project director: David Joyner. Claude (Opus, Anthropic) refereed the precursor proposal and Draft 1 (accept with minor revisions); review of Draft 2 is pending.

- [Technical design (LaTeX)](docs/design.tex)
- [First-turn specification fixture](docs/fixtures/sum-four-turn-one.json)
- [Response to the referee and revision log](docs/revision-log.md)
- [Mathematical rules, papers, cards and audits](https://github.com/wdjoyner/haynes/tree/main/mirror-game)

The Haynes repository owns the pure-Python mathematical engine and its trace contract. This PAM project owns film choreography, audio scheduling, displays, camera staging and rendering. Initial development is local to this project, not PAM core. The proposed engine does not import any renderer.

Two planned films: **The Mystery of the Missing Dots** (Sum 4, beginner game) and **The Secret of the Empty Column** (shifted hyperbola, independent conditions). Both use identical outward-facing tablets with opaque backs; an instructional split screen is a separate authorized audience view.

Build the design locally from this directory:

```sh
cd docs
for pass in 1 2 3; do
  pdflatex -interaction=nonstopmode -halt-on-error design.tex || exit 1
done
```

Requires a TeX distribution with AMS classes, newtx (or mathptmx fallback), TikZ, booktabs, tabularx, microtype, geometry and hyperref.

**Status:** design source only; PDF build, schema implementation, visual benchmarks, voice auditions and referee review of this draft remain pending. No engine or renderer is shipped here yet.
