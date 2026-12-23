#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sdk=$(realpath "${1:?supply the Linux SDK directory}")
kit="$sdk/share/judas/editor-plugin/v1"
python3 -B "$sdk/tools/package_sdk.py" verify "$sdk"
mkdir -p out/ai-studio
stage=$(mktemp -d out/compile.XXXXXX)
trap 'rm -f "$stage/plugin.so" "$stage/plugin.json"; rmdir "$stage"' EXIT
cc -std=c11 -O2 -Wall -Wextra -Werror -pedantic -shared -fPIC -I"$kit/include" plugin/panel.c -o "$stage/plugin.so"
cp plugin/plugin.json "$stage/"
python3 -B "$kit/bundle.py" "$stage" >/dev/null
python3 -B plugin/notices.py "$sdk" out/ai-studio
mv "$stage/plugin.so" out/ai-studio/
mv "$stage/plugin.json" out/ai-studio/
