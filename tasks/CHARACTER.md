# P6 character trial

Start in the Studio repository. This is a Linux SDK experiment for the stock humanoid. It uses generated lab projects, never a live game. The [earlier calibration record](RECOVERY.md) covers the fitted effort table, opening poses, shoulder injury and baseline trials.

## Play the course

Open `out/p6-combined/game/lab.judasproj` and press Play. Press **E** once to knock the actor forward. Use the launcher in `out/p6-combined/portable` to try the same thing without Studio. Exact timing matters. Idle motion changes the landing, and the character may stay down.

For the recorded hit, run this from the Studio root after generating the course.

```bash
route="$PWD/evidence/p6d/replay.txt"
(cd out/p6-combined/portable && JUDAS_TEST_SCRIPT="$route" ./judas)
```

Watch `out/p6-combined/course1.mp4` and `course3.mp4` for a matched 20 Hz capture and a one-third speed replay. Both arms are driven by the same physics before the landing. The left player has opening-pose selection only. The right adds feedback with a 1.70 kg B sole in both cases. The body starts in motion and the fall is simulated. No reset to a prepared prone pose occurs.

## Decision path

1. Let the passive rig settle. Keep the existing unsafe-landing, clearance and unbalanced-press exits. A shoulder already supporting more than 0.8 N·s keeps the authored gathering pose. Two lost recoveries in an earlier batch led to this guard.
2. Select an opening pose from the elbow orientations. Only start feedback if both palm centres are above 20 cm and at least one reaches 30 cm on this flat support plane. Each fixed update measures each palm's height error above 32 mm, vertical velocity and support impulse. Blend the unloaded arm toward a reference elbow pose, at most 0.08 weight change per tick, fading the correction before the tuck. The layer drives the arm through the existing actuators. Direct additional torque trials failed to improve the original heavier-foot set.
3. The effort table from P6.1 applies to prepared starts. Live recovery uses the sampled opening pose and feedback with authored admission checks. This is a bounded search over pose options with explicit rules. It does not train a neural locomotion controller. The 150 degree option is an authored reference offset with a variable blend, not an instantaneous rotation.
4. After stable motor handover, the utility controller runs toward the fence, checks height and landing clearance, jumps with the existing motor, approaches on foot and uses the authored Strike marker. The CC0 Animation Studio Run and Walk clips provide extracted forward velocities of 4 and 2 m/s. See the source project's Sources/LICENSE.txt for the original motions. Existing gameplay decides whether a contact is in range and which body receives the impulse. The course uses a known straight route and a stationary initial target. It is not general pathfinding.

## Acceptance evidence

* The combined prepared-start check passed 100/100 new vertical offsets on the same face-down pose. The largest pivot movement was 14.2 mm per tick. This does not estimate success over arbitrary falls.
* The 34 calibration falls gave 4 stock walks, 7 using opening selection and 17 with feedback. The original eight heavy trials are included in that count. On 12 new asymmetric falls at 1.55, 1.85, 2.15, 2.45, 2.75 and 3.05 kg on either side the counts were 1, 3 and 6. All 46 triples matched through the landing and retained every previous walk. The other six fresh trials ended passive. The small test set gives no population guarantee.
* The held-out leg test varies one knee and ankle's drive effort plus sole mass and knee range. Matching arm regions are merged to respect the public eight-region cap. Both variants walked in nine supported conditions. The severe three excluded the required tuck and released at tick 75. Mean squared torque integral in successful pairs fell 2.82%, from 8808.6 to 8560.0. Loaded foot-centre travel increased from 45.2 to 51.6 mm. No sampled knee coordinate exceeded its bounds by 0.01 rad. The effort measure is a proxy. There is no claimed metabolic energy measurement, learned limp or crawl. The motor takes over after a successful rise.
* On the integrated course both palms took load (268 and 176 N). The pivot did not move on the handover tick. The 0.65 and 0.96 m fences and held-out 0.81 m height cleared. The blocked landing and 1.25 m fence stopped the actor before takeoff. At 0.81 m the minimum measured motor clearance within 30 cm of the plane was 17.8 cm. One contact event fired at authored time 0.38 s. The target moved 2.72 m.
* OpenGL and Vulkan on the GTX 970 matched the entire recorded JudasJS trace in the relocated native export. Editor automation injected the same strike on tick 20 and verified recovery and motor handover before stopping. Full traversal evidence comes from the player. Video review used sampled frames. Human acceptance and performance qualification are separate.

## Reproduce

For a compact offline check run `python3 -B tasks/recovery_audit.py`. Full replay uses the SDK and paths in RECOVERY.md. Generate the P6.1 qualification fixture and P6c reach fixture there first. Use new output folders. Do not delete previous evidence to make a test pass. The variants run one at a time. The original fixture scripts, generated assets and SDK binaries are local inputs. The packaged player has no Python or Studio dependency.

```bash
set -e
for test in feedback layers closed admission shoulder leg nominal regression course combined package; do
    python3 -B "tasks/recovery_${test}.py" "$J" "$B"
done
python3 -B tasks/recovery_audit.py --raw
python3 -B tasks/recovery_route_check.py
python3 -B tasks/recovery_evidence.py
```

The JSONL records in evidence/p6d retain the intermediate failures. In particular, force and layers include rejected search trials. The early closed and admit rows were calibration once their outcomes informed the final shoulder rule. Only shoulder's last twelve fresh conditions serve as the final live holdout. The evidence hashes identify the original local builds. Recompilation on a different host may change binary hashes.
