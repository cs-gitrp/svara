#!/usr/bin/env bash
# The painter and its brushes, at fixed versions: stable-diffusion.cpp (MIT) and FLUX.2 [klein] 4B (Apache 2.0) with its text
# encoder Qwen3 4B (Apache 2.0). Everything runs on an ordinary processor. fetch.sh FOLDER
set -euo pipefail
mkdir -p "$1"; cd "$1"
get() { [ -s "$1" ] || curl -sSfL --retry 5 -o "$1" "$3"; echo "$2  $1" | sha256sum -c -; }
hf=https://huggingface.co
get paint.zip f260e334c67355a7b40f97121d188c55a683cdb94571ff79c7d8b64293bf99d1 \
  https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1307-0a45f1e/sd-master-0a45f1e-bin-Linux-Ubuntu-24.04-x86_64.zip
get klein.gguf d1023499ef3f2f82ff7c50e6778495195c1b6cc34835741778868428111f9ff4 \
  $hf/leejet/FLUX.2-klein-4B-GGUF/resolve/3b1f5a9dc3abb32238b053aeb3d823c30afdacbd/flux-2-klein-4b-Q4_0.gguf
get words.gguf f6f851777709861056efcdad3af01da38b31223a3ba26e61a4f8bf3a2195813a \
  $hf/unsloth/Qwen3-4B-GGUF/resolve/22c9fc8a8c7700b76a1789366280a6a5a1ad1120/Qwen3-4B-Q4_K_M.gguf
get eye.safetensors ea4273f02d1fafbf8e1d1c2cf6018ed8748652eb0bf34f2dd91171f16f15ab62 \
  $hf/black-forest-labs/FLUX.2-small-decoder/resolve/a3efc24f613ef42d9428af62fdbd6f5fd8856c4a/full_encoder_small_decoder.safetensors
[ -d bin ] || unzip -q paint.zip -d bin
find bin -name sd-cli -exec chmod +x {} +
