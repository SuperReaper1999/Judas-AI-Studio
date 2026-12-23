#!/bin/bash
set -eu
sdk=$(realpath "$1")
out=$(realpath "$2")
mkdir "$out"
export XDG_DATA_HOME="$out/data" XDG_CONFIG_HOME="$out/config" XDG_STATE_HOME="$out/state"
export SDL_AUDIODRIVER=dummy
for mode in learned authored; do
    policy=evidence/p2/locked.json
    if [ "$mode" = authored ]; then policy="$out/missing"; fi
    python3 -B game/export.py "$sdk" "$out/$mode" "$policy"
    mv -T "$out/$mode-game" "$out/play-$mode"
    (
        cd "$out/play-$mode"
        printf 'FRAMES 240\nFRAME_SECONDS 0.016666667\nENTITY 1\nSCREENSHOT 5 first.png\nSCREENSHOT 160 last.png\n' >run.txt
        if [ "$mode" = learned ]; then
            printf 'SAVE_SLOT test-lane 26\nWAIT_SERVICES save 30000 26\n' >>run.txt
        fi
        JUDAS_GRAPHICS=opengl JUDAS_TEST_SCRIPT="$PWD/run.txt" timeout 60 ./judas >run.log 2>&1
        if [ "$mode" = learned ]; then
            printf 'FRAMES 225\nFRAME_SECONDS 0.016666667\nENTITY 1\nLOAD_SLOT test-lane 2\nWAIT_SERVICES save 30000 2\nSCREENSHOT 160 cold.png\n' >load.txt
            JUDAS_GRAPHICS=vulkan JUDAS_TEST_SCRIPT="$PWD/load.txt" timeout 60 ./judas >cold.log 2>&1
        fi
    )
done
python3 -B game/check.py "$out/play-learned"
