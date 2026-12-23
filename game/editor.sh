#!/bin/bash
set -eu
sdk=$(realpath "$1")
out=$(realpath "$2")
export XDG_DATA_HOME="$out/data" XDG_CONFIG_HOME="$out/config" XDG_STATE_HOME="$out/state"
export SDL_AUDIODRIVER=dummy
for api in opengl vulkan; do
    prefix="$out/editor-$api"
    touch "$prefix".{0.capture,0.resident,0.play,1.quit}
    JUDAS_GRAPHICS=$api JUDAS_EDITOR_AUTOTEST=$prefix JUDAS_EDITOR_AUTOTEST_PLAY_CYCLES=1 \
        timeout 150 "$sdk/judas_editor" "$out/learned/Lane.judasproj" >"$prefix.log" 2>&1
    grep -q 'cycle 0 started' "$prefix.log"
    grep -q 'finished 0' "$prefix.log"
    grep -q 'failed=0' "$prefix.log"
done
cd "$out/play-authored"
if JUDAS_GRAPHICS=opengl JUDAS_TEST_SCRIPT="$out/play-learned/load.txt" timeout 60 ./judas >migration.log 2>&1; then
    echo "unexpected acceptance of mismatched content"
    exit 1
fi
grep -q 'Load refused before world replacement' migration.log
