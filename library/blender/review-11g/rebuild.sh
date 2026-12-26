#!/bin/bash
# Milestone 11g: record a scene's trace, build it three ways, sample
# every output frame, visit the film build out of order, run the limits
# table and the deliberate faults.  About 25 minutes a scene on two cores.
#
#   rebuild.sh PROJECT SCENE WORKDIR [MEASURED.json]
#   rebuild.sh balak-balaam 1 /tmp/11g/balak1 \
#       library/blender/review-11a/measurements/balak-balaam_scene1_staged.json
#
# Run from the repository root with a Python that has bpy and Manim.
set -e
project=$1; scene=$2; out=$3; measured=$4
export PYTHONPATH=. PYTHONHASHSEED=0
mkdir -p "$out"
python library/blender/review-11a/record_baseline.py "$project" "$out/traces" "$scene"
trace=$(ls "$out"/traces/*scene"$scene"*.trace.json* | head -1)
rigs="--quadrupeds auto --quadruped-skins auto"
python trace2blender.py "$trace" "$out/film.blend" $rigs
python trace2blender.py "$trace" "$out/parity.blend" --parity $rigs
python trace2blender.py "$trace" "$out/control.blend" --parity
for b in film parity control; do
  python -m library.blender.acceptance.sample "$out/$b.blend" "$trace" "$out/$b.npz"
done
python -m library.blender.acceptance.run order "$out" "$trace"
python -m library.blender.acceptance.sample "$out/film.blend" "$trace" "$out/seek.npz" --order "$out/seek_order.json"
python -m library.blender.acceptance.run check "$out" "$trace" ${measured:+--measured "$measured"} || true
python -m library.blender.acceptance.faults "$out/film.blend" "$trace" "$out/faults"
python -m library.blender.quadruped.clearance "$out/film.blend" "$trace" "$out/clearance.json" --step 2
