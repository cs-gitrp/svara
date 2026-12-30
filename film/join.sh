#!/usr/bin/env bash
# Puts the 867 pictures together: AV1 in WebM, H.264 in MP4, and the stills for those who asked for less movement.
#   bash film/join.sh film/out/puppet film/out/film-1600x900
set -euo pipefail
from=$1 to=$2
command -v ffmpeg >/dev/null || { sudo apt-get update -q >/dev/null; sudo apt-get install -y -q ffmpeg >/dev/null; }
test "$(ls "$from" | wc -l)" = 867
mkdir -p "$to"
colour=(-vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv)
in=(-y -loglevel error -framerate 30 -i "$from/%04d.png")
ffmpeg "${in[@]}" "${colour[@]}" -c:v libsvtav1 -preset 3 -crf 33 -g 150 -svtav1-params tune=0 "$to/film.webm"
ffmpeg "${in[@]}" "${colour[@]}" -c:v libx264 -preset veryslow -tune animation -crf 21 -g 150 -movflags +faststart "$to/film.mp4"
# the needle, the first try, so close, oh no, found, the flower, the world, the dance, to the horn, the horn
for k in 0000 0171 0306 0330 0435 0552 0654 0744 0834 0864; do cp "$from/$k.png" "$to/"; done
ls -la "$to"
