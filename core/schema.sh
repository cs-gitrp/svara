#!/usr/bin/env bash
# The phrase is written once, in core/svara-schema. This writes it again for TypeScript and Python.
#   bash core/schema.sh           write them
#   bash core/schema.sh --check   are the ones in git what these sources give?
set -euo pipefail
cd "$(dirname "$0")"
source env.sh
out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
cargo run -q -p svara-schema --features export --bin export -- "$out"
here() { (cd "$1" && pwd -W 2>/dev/null || pwd); } # Windows programs want a drive letter
(cd ../backend && uv run -q --no-project --with datamodel-code-generator==0.117.0 python -W ignore -m datamodel_code_generator \
  --input "$(here "$out")/phrase.schema.json" --input-file-type jsonschema --output "$(here "$out")/phrase.py" --formatters builtin \
  --output-model-type pydantic_v2.BaseModel --target-python-version 3.12 --use-annotated --use-schema-description \
  --use-field-description --disable-timestamp --custom-file-header '# Written by core/schema.sh from core/svara-schema. Change it there.' &&
  uvx -q ruff@0.17.8 format -q --config pyproject.toml "$(here "$out")/phrase.py" "$(here "$out")/rights.py")
places=("phrase.schema.json core/svara-schema/phrase.schema.json" "phrase.ts frontend/web/src/phrase/phrase.ts" "phrase.py backend/schema/src/svara_schema/phrase.py"
  "rights.py backend/schema/src/svara_schema/rights.py" "yaman.json frontend/web/public/phrases/yaman.json")
bad=0
for place in "${places[@]}"; do
  read -r from to <<<"$place"
  if [ "${1:-}" = --check ]; then
    diff -q <(tr -d '\r' <"$out/$from") <(tr -d '\r' <"../$to") >/dev/null || { echo "schema: $to is not what core/svara-schema gives. Run: bash core/schema.sh"; bad=1; }
  else tr -d '\r' <"$out/$from" >"../$to"; fi
done
[ $bad = 0 ] && echo "schema: the phrase is the same in Rust, TypeScript and Python"
exit $bad
