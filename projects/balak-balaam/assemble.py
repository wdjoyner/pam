#!/usr/bin/env python3
"""Prepend the full PAM presenter to an assembled film or ordered scene clips."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PRESENTER = ROOT / "library/title_cards/pose_and_motion/PAM-presenter.mp4"

def probe(path):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_format",
        "-of", "json", str(path)
    ], text=True)
    info = json.loads(raw)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    duration = float(video.get("duration") or info["format"]["duration"])
    if duration <= 0:
        raise ValueError(f"Invalid video duration: {path}")
    audio = any(s["codec_type"] == "audio" for s in info["streams"])
    return duration, audio

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clips", nargs="+", type=Path,
                        help="One assembled film, or scene clips in story order")
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    if any(n <= 0 or n % 2 for n in (args.width, args.height)):
        parser.error("width and height must be positive even integers")
    clips = [PRESENTER, *args.clips]
    if any(args.output.resolve() == p.resolve() for p in clips):
        parser.error("output must not overwrite an input")
    info = [probe(p) for p in clips]
    if abs(info[0][0] - 8) > 1 / 30:
        parser.error("expected the full eight-second presenter clip")
    audio = any(a for _, a in info[1:])
    cmd = ["ffmpeg", "-y" if args.overwrite else "-n"]
    for path in clips:
        cmd += ["-i", str(path)]
    filters, labels = [], []
    w, h = args.width, args.height
    for i, (duration, has_audio) in enumerate(info):
        filters.append(
            f"[{i}:v:0]setpts=PTS-STARTPTS,fps=30,"
            f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
            f"format=yuv420p[v{i}]"
        )
        labels.append(f"[v{i}]")
        if audio:
            if has_audio:
                filters.append(
                    f"[{i}:a:0]aresample=48000:first_pts=0,"
                    f"aformat=sample_fmts=fltp:channel_layouts=stereo,"
                    f"apad,atrim=duration={duration:.9f},asetpts=PTS-STARTPTS[a{i}]"
                )
            else:
                filters.append(
                    f"anullsrc=r=48000:cl=stereo,"
                    f"atrim=duration={duration:.9f},asetpts=PTS-STARTPTS[a{i}]"
                )
            labels.append(f"[a{i}]")
    filters.append("".join(labels) +
                   f"concat=n={len(clips)}:v=1:a={int(audio)}[v]" +
                   ("[a]" if audio else ""))
    cmd += ["-filter_complex", ";".join(filters), "-map", "[v]",
            "-c:v", "libx264", "-crf", "18", "-preset", "medium",
            "-pix_fmt", "yuv420p"]
    if audio:
        cmd += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
    cmd += ["-movflags", "+faststart", str(args.output)]
    subprocess.run(cmd, check=True)

if __name__ == "__main__":
    main()
