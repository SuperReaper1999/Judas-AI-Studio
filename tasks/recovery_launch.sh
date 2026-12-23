#!/bin/bash
set -eu
sdk=$(realpath "$1")
out=$(realpath "$2")
cd "$out"
unset JUDAS_TEST_SCRIPT
export XDG_DATA_HOME="$out/data" XDG_CONFIG_HOME="$out/config" XDG_STATE_HOME="$out/state" XDG_CACHE_HOME="$out/cache"
export SDL_AUDIODRIVER=dummy JUDAS_WINDOW_SIZE=1280x720
project="$out/lab/lab.judasproj"
test ! -e moved
timeout 180 "$sdk/judas_export" --native "$project" "$out/package" >export.log 2>&1
mv package moved
printf 'FRAMES 452\nFRAME_SECONDS 0.016666667\n' >run.route
for api in opengl vulkan; do
    export JUDAS_GRAPHICS=$api
    (cd moved && JUDAS_TEST_SCRIPT="$out/run.route" timeout 75 ./judas >"$out/game-$api.log" 2>&1)
    grep '^JS: ' "game-$api.log" >"$api.rows"
    grep '^JS: ' learned/log >reference.rows
    cmp reference.rows "$api.rows"
    prefix="$out/editor-$api"
    touch "$prefix".{0.capture,0.resident,0.play,0.drive,1.quit}
    JUDAS_EDITOR_AUTOTEST=$prefix JUDAS_EDITOR_AUTOTEST_PLAY_CYCLES=1 \
        timeout 150 "$sdk/judas_editor" "$project" >"$prefix.log" 2>&1
    grep -q 'cycle 0 started' "$prefix.log"
    grep -q 'finished 0' "$prefix.log"
    grep -q 'failed=0' "$prefix.log"
    echo "$api passed"
done
