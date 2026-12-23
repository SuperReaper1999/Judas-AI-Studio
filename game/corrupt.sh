#!/bin/bash
set -eu
sdk=$(realpath "$1")
out=$(realpath "$2")
test ! -e "$out/broken.json"
printf '{' >"$out/broken.json"
python3 -B game/export.py "$sdk" "$out/corrupt" "$out/broken.json"
cd "$out/corrupt-game"
export XDG_DATA_HOME="$out/data" XDG_CONFIG_HOME="$out/config" XDG_STATE_HOME="$out/state"
export SDL_AUDIODRIVER=dummy
JUDAS_GRAPHICS=vulkan JUDAS_TEST_SCRIPT="$out/play-authored/run.txt" timeout 60 ./judas >corrupt.log 2>&1
grep '^JS: LANE ' corrupt.log >actual
grep '^JS: LANE ' "$out/play-authored/run.log" >expected
test "$(wc -l <actual)" -ge 80
cmp actual expected
