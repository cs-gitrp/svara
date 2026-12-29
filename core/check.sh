#!/usr/bin/env bash
# The engine's checks: format, lints, tests.
cd "$(dirname "$0")" || exit 1
source env.sh
out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
cargo fmt --check >"$out/format" 2>&1; echo $? >"$out/format.rc"
cargo clippy -q --all-targets -- -D warnings >"$out/lint" 2>&1; echo $? >"$out/lint.rc"
cargo test -q >"$out/tests" 2>&1; echo $? >"$out/tests.rc"
bad=0
for rc in "$out"/*.rc; do
  name=$(basename "$rc" .rc)
  if [ "$(cat "$rc")" = 0 ]; then echo "ok    $name: $(grep -h 'test result' "$out/$name" | head -1)"; else bad=1; echo "FAIL  $name"; tail -45 "$out/$name" | cut -c1-200; fi
done
exit $bad
