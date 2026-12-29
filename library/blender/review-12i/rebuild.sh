#!/bin/bash
# Milestone 12i: both films, finished people and animals, from a clean checkout.
#
#   git clone https://github.com/wdjoyner/pam && cd pam
#   library/blender/review-12i/rebuild.sh /tmp/12i
#
# Needs uv, ffmpeg, Pango's headers (libpango1.0-dev on Debian and Ubuntu;
# "brew install pango" on a Mac) and Courier New (or Liberation Mono, which
# stands in for it here).  Nothing outside the repository is read.
# About three hours on two cores, without the test suite.
set -e
out=$(mkdir -p "$1" && cd "$1" && pwd); L=library/blender
export PYTHONPATH=. PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1

# Three environments, as in 11h: Manim wants numpy 2.1 or newer, Blender 4.5's
# bpy is built for 1.26.  "both" is for the tests, which need the two together.
for e in manim blender; do
  uv venv --python 3.11 "$out/$e"
  uv pip install --python "$out/$e/bin/python" -r $L/review-11h/requirements-$e.txt
done
uv venv --python 3.11 "$out/both"
echo "numpy==1.26.4" > "$out/override.txt"
uv pip install --python "$out/both/bin/python" --override "$out/override.txt" \
  -r $L/review-11h/requirements-both.txt
B="$out/blender/bin/python"

# 1. the scene files are what the scripts and cues compile to
for p in abe-isaac balak-balaam; do
  "$out/both/bin/python" fountain2pam.py --project projects/$p --check
done

# 2. the recordings; compare with results/scenes.json
for p in abe-isaac balak-balaam; do
  "$out/manim/bin/python" $L/review-11a/record_baseline.py $p "$out/$p"
done

# 3. the twelve scenes as filmed, with the time and size of each
mkdir -p "$out/scenes" "$out/checks"
for p in abe-isaac balak-balaam; do for n in 1 2 3 4 5 6; do
  t="$out/$p/scene$n.trace.json"; b="$out/scenes/$p-$n.blend"; s=$(date +%s)
  "$B" trace2blender.py "$t" "$b" \
    --quadrupeds auto --quadruped-skins auto --people auto
  echo "$p-$n $(( $(date +%s) - s )) seconds $(du -m "$b" | cut -f1) MB" | tee -a "$out/builds.txt"
done; done

# 4. checks read back from the saved scenes: people in one another, joints,
#    feet, hats, skin through cloth, and the rider
for p in abe-isaac balak-balaam; do for n in 1 2 3 4 5 6; do
  t="$out/$p/scene$n.trace.json"; b="$out/scenes/$p-$n.blend"; c="$out/checks/$p-$n"
  "$B" $L/review-12i/crossings.py "$b" "$c.crossings.json" 5
  if [ $p = abe-isaac ]; then "$B" $L/review-12e/measure.py "$t" "$b" > "$c.12e.json"
  else "$B" $L/review-12f/measure.py "$t" "$b" > "$c.12f.json"; fi
done; done
"$B" $L/review-12g/measure.py "$out/balak-balaam/scene1.trace.json" \
  "$out/scenes/balak-balaam-1.blend" > "$out/checks/balak-balaam-1.12g.json"

# 5. the reference frames
RF="$B $L/review-11a/render_frames.py"
$RF "$out/scenes/abe-isaac-3.blend" "$out/frames" 1224,1225,1226 --res 960x540 --name "abe3_{f}"
$RF "$out/scenes/abe-isaac-6.blend" "$out/frames" 898,899,900 --res 960x540 --name "abe6_{f}"
$RF "$out/scenes/balak-balaam-1.blend" "$out/frames" 482,483,484,1427 --res 960x540 --name "balak1_{f}"
$RF "$out/scenes/balak-balaam-2.blend" "$out/frames" 1156,1157,1158 --res 960x540 --name "balak2_{f}"

# The test suite:
#   . "$out/both/bin/activate"
#   PAM_FILM_REPO=../alg-graph-thry PAM_FIGURES_DIR=f10 python -m pytest -rsxXfE
# (see ../review-11h/rebuild.sh for the two folders)
