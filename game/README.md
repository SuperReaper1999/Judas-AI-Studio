# P4 • live lane qualification

Use the [shared Linux SDK](../README.md#open-ai-studio). The original evidence below used development build `a38e0cfb`.
The lane is a synthetic controller fixture. It uses the two locked search43 gains
from evidence/p2/locked.json directly. The runner supplies only the initial
state for unseen seed 30001. The game reads current position and speed and
applies clamped acceleration in fixed updates. The runner steps at 120 Hz,
the player at 60 Hz. The nominal decision rate is 20 Hz. The single lane
also recomputes after a zero command, including a version reset.

## Repeat

Start from Studio with an isolated HOME and a fresh ignored output path for
each suite. Use the guarded workspace runner with a read-only SDK, a display,
dummy audio and no engine source visible. The presentation observer is the
external diagnostic library from the Judas build, required only for the last two
performance commands. Keep 6 GiB free, under 1 GiB per run and `out/` below
3 GiB for the Studio worker. Keep Python assertions enabled.

```sh
bash game/run.sh "$SDK" out/lane-proof
bash game/editor.sh "$SDK" out/lane-proof
python3 -B game/migrate.py "$SDK" out/lane-proof
bash game/corrupt.sh "$SDK" out/lane-proof
python3 -B game/network.py "$SDK" out/loopback out/lane-proof/play-learned/run.log
python3 -B game/performance.py "$SDK" out/performance "$OBSERVER"
python3 -B game/report.py out/performance
```

The player launchers are play-learned/judas and play-authored/judas under
the lane proof. Only the network test export starts a loopback session.
Use its harness to select a local port and start the dedicated host.
The game never needs Python, Studio or the training runner to play.

## Evidence

Local source-hidden runs used out/live42, out/net42 and out/perf4.
The SDK compiler produced native exports. Both relocated players reached
the target. At 60 Hz the first sampled half-second hold was tick 126 learned
and 111 authored. Authored won this seed. GL save at frame 26 resumed on
Vulkan at tick 27. All 71 overlapping decisions matched, and both launches
matched 1,024 reference commands with zero maximum error. Both desktop
editors reopened the project and ran the controller in Play via automation.
Editor timing and human review remain unqualified.

Missing, truncated JSON and unknown-version inputs select authored gains at
export. The corrupt Vulkan and missing GL builds produced the same 80 decision
records. This policy is compiled into the game. Replacing installed binaries
or runtime hot-swapping files is outside this proof.

Strict cold load rejected changed game content before replacing the world.
The approved migration pins the original content and tests the saved policy
ID. It writes a separate test-updated slot. The incompatible v2 policy
fixture selected authored gains, cleared the obsolete command at tick 27,
and settled after loading the converted slot. Original save SHA-256 stayed
8936986a89e7d0a4b7fb70137238908febace1ab8ae361a9f1bade0b29094934.
Never substitute an unreviewed source hash. A new fixture revision may
require a new explicit approval.

The dedicated host started movement after receiving negative input from
two independent GL clients. A third joined at tick 188. All attempted state
writes raised TypeError. All 80 host decisions matched offline, and 81, 81
and 18 overlapping position observations matched to within 0.000001 m.
This covers localhost authority only. The first attempt exhausted the
fast harness frame limit before late join, so the final run used normal
player processes with a wall-clock watchdog.

## Timing

See performance.json for each run in milliseconds. Threshold arrays give
miss count and longest consecutive run. Ryzen 5 5600, GTX 970, NVIDIA
580.196.07. External observer SHA-256
ebe90daa337015d6f486ad251575d1db4e9b5b271c10970fb14d2b20567b7cf8.
The benchmark uses the same command function in a batched loop with
one or 32 bodies. Target direction reverses every 180 steps. Disabled
retains the reads and writes with zero action. Each 32-body GL/Vulkan
pair used identical camera, 41 visible objects and 82 triangles at
1280×720 and 1920×1080. Alternate three pairs, uncapped, observer interval
zero, PRESENT_ALL at 1/60 simulated second per frame. All 1,140 frames
per run had one step and no clipping or discarded simulation. Exclude
140 entry frames from steady statistics. Entry is first active frame,
not total launch or a flushed driver cache. Harness CSV overhead remains
in both paths. The first profiler files had no scopes, so only short
profiles were repeated with explicit profiling enabled.

All paired p99 increases were below 0.5 ms. Worst learned warm frame
was 2.435 ms. First Vulkan active frame reached 9.844 ms, over the
8.33 ms target. Profiled decision-frame p95 includes the entire fixed
callback, observations, and velocity writes. Worst aggregate 0.1453 ms
for 32, about 4.54 microseconds per agent amortized. The single-agent
case reached 0.022 ms. Allocation-free steady inference was not
instrumented. This small sprite test establishes no performance claim
for full games, editor UI, networking, Android or browsers.
