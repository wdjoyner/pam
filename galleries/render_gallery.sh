#!/bin/bash
# Render a gallery screenplay at 15 fps and make a contact sheet of it.
#
#   galleries/render_gallery.sh galleries/costume/costume_gallery.json [out_dir]
#
# Writes out_dir/<name>.mp4 and out_dir/<name>_sheet.png (default out_dir:
# a folder "render" next to the screenplay).  Needs Manim and ffmpeg.
# With BLENDER=1 it also traces the gallery and builds <name>.blend with
# trace2blender.py (needs bpy or a blender program).
set -e
SCRIPT=$(cd "$(dirname "$1")" && pwd)/$(basename "$1")
NAME=$(basename "$1" .json)
OUT=${2:-$(dirname "$SCRIPT")/render}
mkdir -p "$OUT"
cd "$(dirname "$0")/.."
PAM_SCRIPT="$SCRIPT" manim -ql --fps 15 --media_dir "$OUT/media" \
    -o "$NAME.mp4" pam_player.py PAMPlayer
cp "$(find "$OUT/media" -name "$NAME.mp4" | head -1)" "$OUT/$NAME.mp4"
N=$(ffprobe -v error -count_frames -select_streams v:0 \
    -show_entries stream=nb_read_frames -of csv=p=0 "$OUT/$NAME.mp4")
STEP=$(( (N + 5) / 6 ))
ffmpeg -loglevel error -y -i "$OUT/$NAME.mp4" \
    -vf "select='not(mod(n\,$STEP))',scale=640:-1,tile=2x3" \
    -frames:v 1 "$OUT/${NAME}_sheet.png"
if [ -n "$BLENDER" ]; then
    PAM_SCRIPT="$SCRIPT" python pam_trace.py "$OUT/$NAME.trace.json"
    python trace2blender.py "$OUT/$NAME.trace.json" "$OUT/$NAME.blend"
fi
echo "wrote $OUT/$NAME.mp4 and $OUT/${NAME}_sheet.png"
