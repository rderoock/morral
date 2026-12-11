#!/bin/sh
# Copy Sala's prompts.py and languages.json from a comun checkout into vendor/comun.
#   scripts/update-comun.sh ../comun
set -eu
src="${1:?path to a comun checkout}"
here="$(cd "$(dirname "$0")/.." && pwd)"
cp "$src/comun/prompts.py" "$src/comun/languages.json" "$here/vendor/comun/"
git -C "$src" rev-parse HEAD > "$here/vendor/comun/COMMIT"
echo "vendor/comun now at $(cat "$here/vendor/comun/COMMIT")"
