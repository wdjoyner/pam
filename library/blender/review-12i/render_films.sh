#!/bin/bash
# Milestone 12i: render the whole of one film with the finished figures.
#
#   library/blender/review-12i/render_films.sh balak-balaam ~/Movies/balaam
#   library/blender/review-12i/render_films.sh abe-isaac ~/Movies/abraham
#
# Run it in the PAM folder, in the environment that has Manim.  Stopped
# part way, the same command goes on where it left off.  After changing a
# scene or PAM itself, use a new folder.
#
#   FPS=30         every frame (default 15: every other one, half the time)
#   RES=1920x1080  the size (default 1280x720)
#   SCENES="5 6"   only these scenes
#   FRAMES=1-150  only these Blender frames of each scene, for a quick look
#   VOICES=1      spoken lines instead of speech bubbles (library/voices);
#                  use a folder of its own
#   BLENDER=...    where Blender is, if not in the usual place on a Mac
set -e
film=$1; mkdir -p "$2"; out=$(cd "$2" && pwd); L=library/blender
FPS=${FPS:-15}; RES=${RES:-1280x720}; SCENES=${SCENES:-1 2 3 4 5 6}
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
case $FPS in 15) step=2;; 30) step=1;; *) echo "FPS is 15 or 30"; exit 1;; esac
[ -d "projects/$film" ] || { echo "no projects/$film here"; exit 1; }
command -v "$BLENDER" > /dev/null || { echo "Blender is not at $BLENDER"; exit 1; }
command -v ffmpeg > /dev/null || { echo "ffmpeg is not installed"; exit 1; }
export PYTHONPATH=. PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1

from=$film; bubbles=
if [ -n "$VOICES" ]; then from=$out/project; bubbles=--no-bubbles; fi
if [ ! -f "$out/recorded" ]; then
  if [ -n "$VOICES" ]; then
    python library/voices/lines.py "projects/$film" "$out" $SCENES
  fi
  python $L/review-11a/record_baseline.py "$from" "$out/recordings" ${VOICES:+$SCENES}
  touch "$out/recorded"
fi
rm -f "$out/list.txt"
for n in $SCENES; do
  b="$out/scene$n.blend"; p="$out/pictures-$FPS-$RES/scene$n"
  if [ ! -f "$b" ]; then
    echo "building scene $n"
    "$BLENDER" --background --python-exit-code 1 --python trace2blender.py -- \
      "$out/recordings/scene$n.trace.json" "$out/unfinished.blend" \
      --quadrupeds auto --quadruped-skins auto --people auto $bubbles > "$out/scene$n.log" 2>&1 ||
      { echo "scene $n did not build; see $out/scene$n.log"; exit 1; }
    mv "$out/unfinished.blend" "$b"
  fi
  echo "rendering scene $n"
  "$BLENDER" --background "$b" --python-exit-code 1 --python $L/review-12i/render_scene.py -- \
    "$p" --step $step --res $RES ${FRAMES:+--frames $FRAMES} > >(tee "$out/render$n.log" | grep "minutes to go") 2>&1 ||
    { echo "scene $n did not render; see $out/render$n.log"; exit 1; }
  ffmpeg -nostdin -y -loglevel error -framerate $FPS -pattern_type glob -i "$p/[0-9]*.png" \
    -c:v libx264 -crf 16 -pix_fmt yuv420p "$out/scene$n-$FPS.mp4"
  echo "file 'scene$n-$FPS.mp4'" >> "$out/list.txt"
done
ffmpeg -nostdin -y -loglevel error -f concat -safe 0 -i "$out/list.txt" -c copy "$out/$film.mp4"
if [ -n "$VOICES" ]; then
  mv "$out/$film.mp4" "$out/silent.mp4"
  python library/voices/lines.py --sounds "projects/$film" "$out"
  python library/voices/add_sound.py "$out/project" "$out/recordings" "$out/silent.mp4" \
    "$out/$film.mp4" $(for n in $SCENES; do echo "$out/scene$n-$FPS.mp4"; done)
fi
echo "the film: $out/$film.mp4"
echo
cat $L/review-12i/WATCH.md
