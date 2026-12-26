#!/usr/bin/env bash
# Draws a style's pictures on a Linux machine: fetches Blender at a fixed version, checks it, draws into film/out/<style>.
#   bash film/draw.sh puppet 0:137:10 1280x720 64 [--gpu]
set -euo pipefail
cd "$(dirname "$0")/.."
style=$1 frames=$2 size=$3 samples=$4
home=${BLENDER_HOME:-$HOME/blender}
name=blender-5.2.6-linux-x64
if [ ! -x "$home/$name/blender" ]; then
  mkdir -p "$home"
  sum=cb46b4a3f2cb033e4a1813d024ca5b184bd8738194e5aca8e6d313cd8a4cde4e
  # the first address refuses some machines; whoever it comes from, it has to be the same file
  for from in https://download.blender.org/release https://ftp.nluug.nl/pub/graphics/blender/release https://ftp.halifax.rwth-aachen.de/blender/release; do
    curl -sSfL --retry 2 -o "$home/$name.tar.xz" "$from/Blender5.2/$name.tar.xz" || continue
    if echo "$sum  $home/$name.tar.xz" | sha256sum -c -; then break; fi
  done
  echo "$sum  $home/$name.tar.xz" | sha256sum -c -
  tar -xf "$home/$name.tar.xz" -C "$home" && rm "$home/$name.tar.xz"
fi
sudo=$(command -v sudo || true)
$sudo apt-get update -q >/dev/null 2>&1 || true
$sudo apt-get install -y -q libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libsm6 libxkbcommon0 libegl1 >/dev/null 2>&1 || true
"$home/$name/blender" -b --factory-startup -P "film/$style/scene.py" -- "film/out/$style" --frames "$frames" --size "$size" --samples "$samples" "${@:5}" 2>&1 |
  grep -E "built in|rror|Traceback|File \"" || true
ls "film/out/$style" | wc -l
test "$(ls "film/out/$style" | wc -l)" -gt 0
