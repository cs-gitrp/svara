#!/usr/bin/env bash
# Builds the one WASM file that both the web app and the evals run, and writes down which sources it came from.
set -euo pipefail
cd "$(dirname "$0")"
source env.sh
sources() { cat Cargo.toml svara-core/Cargo.toml svara-wasm/Cargo.toml $(ls svara-core/src/*.rs svara-wasm/src/*.rs | LC_ALL=C sort) | tr -d '\r' | sha256sum | cut -d' ' -f1; }
if [ "${1:-}" = --check ]; then
  [ "$(cat ../frontend/web/public/engine/sources.sha256)" = "$(sources)" ] && echo "engine: the committed WASM was built from these sources" && exit 0
  echo "engine: core/ changed after the WASM was built. Run: bash core/build.sh"; exit 1
fi
[ "${1:-}" = --tune ] && features=(--features tune) || features=()
# the stack is small and the memory fixed: the audio thread never grows it
RUSTFLAGS="-C target-feature=+simd128,+bulk-memory -C link-arg=-zstack-size=262144 --remap-path-prefix=$PWD=core" \
  cargo build -q --release --target wasm32-unknown-unknown -p svara-wasm "${features[@]}"
if [ "${1:-}" = --tune ]; then mkdir -p ../.scratch; cp target/wasm32-unknown-unknown/release/svara_wasm.wasm ../.scratch/svara-tune.wasm; exit 0; fi
mkdir -p ../frontend/web/public/engine
cp target/wasm32-unknown-unknown/release/svara_wasm.wasm ../frontend/web/public/engine/svara.wasm
sources > ../frontend/web/public/engine/sources.sha256
echo "engine: $(stat -c %s ../frontend/web/public/engine/svara.wasm) bytes"
