#!/usr/bin/env bash
# G-4: record the rig showcase off-screen and turn it into a GIF.
#   tools/art/record_rig.sh <frames_dir> <out.gif> [user args for the showcase, e.g. --rest]
# The project's window override (1600x900) would upscale the stage, so a temporary game/override.cfg makes the
# window exactly the stage size for this run only; it is removed afterwards. Never pops a window on screen.
set -e
GODOT="${GODOT:-/c/Users/ethan/Incremental/tools/godot/Godot_v4.7.2-stable_win64_console.exe}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
FR="$1"; OUT="$2"; shift 2
W=480; H=520
cat > "$ROOT/game/override.cfg" <<CFG
[display]
window/size/viewport_width=$W
window/size/viewport_height=$H
window/size/window_width_override=0
window/size/window_height_override=0
CFG
trap 'rm -f "$ROOT/game/override.cfg"' EXIT
rm -rf "$FR"; mkdir -p "$FR"
QUIT=""
if [ "$1" = "--rest" ]; then QUIT="--quit-after 8"; fi
"$GODOT" --path "$ROOT/game" --write-movie "$FR/f.png" --fixed-fps 30 $QUIT --position -10000,-10000 \
  res://scenes/rig/rig_showcase.tscn -- "$@" 2>&1 | grep -E "SCRIPT ERROR|Parse Error" || true
rm -f "$FR"/*.wav
if [ "$1" = "--rest" ]; then
  cp "$(ls "$FR"/*.png | tail -1)" "$OUT"
else
  python "$ROOT/tools/art/frames_to_gif.py" "$FR" "$OUT" $W 1
fi
