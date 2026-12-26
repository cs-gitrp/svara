#!/usr/bin/env bash
# Paints one of our own pictures anew: repaint.sh TOOLS LOOK FROM.png TO.png [SEED] [WxH]
# The words are ours and name no artist, no studio and no film.
set -euo pipefail
tools=$1 look=$2 from=$3 to=$4 seed=${5:-11} size=${6:-1024x576}
case $look in
  gouache) how="thick matte gouache on toned paper, visible dry brush strokes, flat shapes with soft lost edges" ;;
  glass) how="oil paint pushed with fingertips on backlit glass, glowing, soft blurred edges, swirling wet strokes, a frame of paint-on-glass animation" ;;
  wash) how="loose ink line and wet watercolour wash, pigment blooming at the edges, a lot of untouched white paper, a quick broken line" ;;
  pastel) how="soft oil pastel and wax crayon on rough paper, thick waxy strokes, colours rubbed into each other, the paper showing through" ;;
  impasto) how="thick impasto oil on canvas, heavy palette knife ridges, short swirling strokes that follow every form, luminous colour" ;;
  lino) how="a hand-pulled linocut print, carved lines, bold light and shadow, slightly misregistered ink, paper grain" ;;
esac
bin=$(find "$tools/bin" -name sd-cli | head -1)
export LD_LIBRARY_PATH="$(dirname "$bin"):${LD_LIBRARY_PATH:-}"
"$bin" --diffusion-model "$tools/klein.gguf" --llm "$tools/words.gguf" --vae "$tools/eye.safetensors" \
  -r "$from" --cfg-scale 1.0 --sampling-method euler --steps 4 -W "${size%x*}" -H "${size#*x}" --seed "$seed" -t "$(nproc)" -o "$to" \
  -p "Repaint this picture completely by hand as $how. Keep the composition, the pose, the open or closed eyes, the mouth and every colour exactly as they are. A small Indian girl with warm brown skin, smooth round young cheeks and short black hair, in a simple frock. Beside her a big fluted horn of shiny bright magenta pink with a thin yellow rim, on a bright pink box with a black record. The horn and the box stay bright pink: nothing is golden, brown, brass or wooden. Real paint only: no felt, no wool, no plastic, no 3D render, no text."
