#!/bin/bash
# Milestone 11h: both films from a clean checkout and an empty cache.
#
#   git clone https://github.com/wdjoyner/pam && cd pam
#   library/blender/review-11h/rebuild.sh /tmp/11h
#
# Needs uv, ffmpeg and Courier New (or Liberation Mono, which stands in
# for it here).  Nothing outside the repository is read.  About three hours
# on two cores, without the test suite, which takes several more.
set -e
out=$(mkdir -p "$1" && cd "$1" && pwd); here=library/blender/review-11h
export PYTHONPATH=. PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1

# Three environments: Manim 0.22.1 wants numpy 2.1 or newer, Blender 4.5's
# bpy is built for numpy 1.26.  "both" overrides Manim's wish, for the
# tests that need the two in one interpreter.
for e in manim blender; do
  uv venv --python 3.11 "$out/$e"
  uv pip install --python "$out/$e/bin/python" -r $here/requirements-$e.txt
done
uv venv --python 3.11 "$out/both"
echo "numpy==1.26.4" > "$out/override.txt"
uv pip install --python "$out/both/bin/python" --override "$out/override.txt" \
  -r $here/requirements-both.txt

# 1. the scene files are what the scripts and cues compile to
for p in abe-isaac balak-balaam; do
  "$out/both/bin/python" fountain2pam.py --project projects/$p --check
done

# 2. traces; compare with results/traces.json
"$out/manim/bin/python" library/blender/review-11a/record_baseline.py abe-isaac "$out/abe-isaac"
"$out/manim/bin/python" library/blender/review-11a/record_baseline.py balak-balaam "$out/balak-balaam"

# 3. each look: what is filmed, held to the trace, and the rigid control;
#    4. the 11g limits on every frame, for the three reference scenes
B="$out/blender/bin/python"; rigs="--quadrupeds auto --quadruped-skins auto"
M=library/blender/review-11a/measurements
for s in abe-isaac:3:abe-isaac_scene3 abe-isaac:6:abe-isaac_scene6_staged \
         balak-balaam:1:balak-balaam_scene1_staged; do
  IFS=: read p n m <<< "$s"; d="$out/$p-$n"; t="$out/$p/scene$n.trace.json"
  mkdir -p "$d"
  "$B" trace2blender.py "$t" "$d/film.blend" $rigs
  "$B" trace2blender.py "$t" "$d/parity.blend" --parity $rigs
  "$B" trace2blender.py "$t" "$d/control.blend" --parity
  for b in film parity control; do
    "$B" -m library.blender.acceptance.sample "$d/$b.blend" "$t" "$d/$b.npz"
  done
  "$B" -m library.blender.acceptance.run order "$d" "$t"
  "$B" -m library.blender.acceptance.sample "$d/film.blend" "$t" "$d/seek.npz" --order "$d/seek_order.json"
  "$B" -m library.blender.acceptance.run check "$d" "$t" --measured $M/$m.json || true
  "$B" -m library.blender.quadruped.clearance "$d/film.blend" "$t" "$d/clearance.json" --step 4
done

# 5. the reference frames
RF="$B library/blender/review-11a/render_frames.py"
$RF "$out/abe-isaac-3/film.blend" "$out/frames" 1224,1225,1226 --res 960x540 --name "abe3_blender_{f}"
$RF "$out/abe-isaac-6/film.blend" "$out/frames" 898,899,900 --res 960x540 --name "abe6_blender_{f}"
$RF "$out/balak-balaam-1/film.blend" "$out/frames" 482,483,484,1427 --res 960x540 --name "balak1_blender_{f}"

# 6. a review clip: every other Blender frame, played at the trace's 15 fps
$RF "$out/abe-isaac-6/film.blend" "$out/clip" $(seq -s, 1001 2 1061) --res 640x360 --name "c_{f}"
ffmpeg -y -loglevel error -framerate 15 -pattern_type glob -i "$out/clip/c_*.png" \
  -c:v libx264 -pix_fmt yuv420p "$out/clip.mp4"

# The test suite, with nothing skipped but the one test that needs the
# blender program itself.  The film repository is
# https://github.com/wdjoyner/alg-graph-thry; the figures in f10 are built by
# "Full Adam and Eve for Review A" in library/blender/README.md.
#   . "$out/both/bin/activate"
#   PAM_FILM_REPO=../alg-graph-thry PAM_FIGURES_DIR=f10 python -m pytest -rsxXfE
