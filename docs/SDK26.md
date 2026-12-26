# AI Studio with Judas 2.6 Alpha

[Open the editor](../README.md#open-ai-studio) · [Train](../tasks/TRAINING.md) · [Lane](P3.md) · [Circuit](../tasks/CIRCUIT.md)

Use one trusted, unpacked Linux SDK. Its editor, renderer tools, runner, public
headers and example projects should stay together. The shared install can be
read-only. The launcher only offers the selected panel. The editor still needs
explicit approval to run native code. Use a trusted project too.

```sh
SDK="$HOME/.local/share/Judas/SDKs/2.6.0-alpha.1"
python3 -B studio.py --check
python3 -B studio.py --panel tasks --renderer vulkan --run first
```

For a different trusted package pass `--sdk "$SDK"` to each command. The shared
default checks the published manifest digest. The package verifier checks the
files against the manifest. Verify the origin of a download separately.
The older `launch.py` and `train.py` interfaces still accept explicit paths.

Use a writable Studio checkout. Each training run must stay under 1 GiB.
Before running a worker keep `out/` below 3 GiB, 6 GiB of disk free and
4 GiB of RAM available. Reuse a run ID for restoration on the same build.
For different settings, Python, worker or SDK versions, choose a new ID.
The launcher clears inherited Judas and Studio variables before configuring
the selected panel. It does not change the default editor or the project.

## Repeat the lane check

Run serially from the Studio root under X11 with a fresh prefix and output
directory. Use Python with assertions enabled. The first test checks all
three launch configurations without opening a window. The remaining checks
exercise the actual runner and editor.

```sh
python3 -B tests/shared_sdk.py "$SDK"
python3 -B worker/lane.py "$SDK" out/direct26
python3 -B tests/jobs.py "$SDK" "$SDK/share/judas/editor-plugin/v1" "$SDK/judas_editor" dock26
python3 -B tests/recovery.py "$SDK" out/dock26-opengl out/direct26
```

For more coverage run `python3 -B tests/licensing.py "$SDK" out/kit26`
(requires Bubblewrap) and the [Drop](P1.md), [game](../game/README.md)
and [hinge](../tasks/HINGE.md) checks. Outputs include generated games, so
check space between suites.

## Verified scope

The Linux x86-64 release used source [8034bc61](https://github.com/SuperReaper1999/Project-Judas/commit/8034bc61b2a594332d0e383757cfa4b6df163a75).
The [lane receipt](../evidence/sdk26/lane.json) identifies the exact SDK,
runner and ledger. Tests used Python 3.14.4 and a GTX 970 under X11.
These are functional checks. No performance or human acceptance claim.

- OpenGL and Vulkan passed Drop, simultaneous panels, independent unload,
  project switching and a relocated plugin-free Workshop export. The editor
  retired the job, cleared selection history and left both projects unchanged.
- Cancel/restore and pause/resume matched the direct runner across all 2,570
  episodes on each renderer. The 2.5 and 2.6 runners selected the same gains
  and reached the same terminal outcomes. Numeric traces differed in 2,470
  episodes. Only `search44` seed 20017 changed duration, from 356 to 357
  physics ticks. Do not substitute a 2.5 trace for a 2.6 recovery test.
- Both Train paths matched all 13 checkpoints. Forking retained the parent.
  The exported position and reversal sessions matched the 1,024-vector
  checks and 200 live decisions each. Authored reversal still had lower
  mean error on the 100 fixed cases.
- Two fresh pilot runs matched in weights, raw episodes and evaluations.
  The [2.6 pilot lock](../evidence/sdk26/locked.json) exports as
  `clone-sdk26-v1`. The historical `clone-v1` remains available. Changed
  bytes and the wrong SDK for the new lock were rejected. The binding test
  also exercised 100 held-out hinge disturbances and reversed damping.
- The lane game passed cold restore across renderers, explicit migration,
  corrupt-policy fallback and local host authority with two clients and a late
  joiner. Studio Circuit completed one locked lap and accepted manual braking
  on both renderers. Wheel loss refused driving.
- The existing generated character course ran through recovery, fence
  clearance and one strike in both relocated players. Editor Play covered
  the rise and handover. Regenerating this fixture still requires the
  [stock lab inputs](../tasks/RECOVERY.md) from the matching engine source.

The full character calibration and driving sweep, physical LAN, Android and
browser packages were outside this check. Older platform results keep their
original build identities and limits.
