# P7 • Studio Circuit

A fictional NPC drives a flat closed course on the stock Workshop combustion chassis. Only the simulation is supported. There are no road vehicle interfaces.

## Run with the Linux SDK

The [2.6 Linux SDK](../README.md#open-ai-studio) includes Vehicles V2 Workshop.
Studio creates an editable project under `out/` even when the SDK is read-only.
For a short check use the locked profile on one layout, including wheel loss,
manual braking, Editor Play and a relocated export on both renderers.

```sh
B="$HOME/.local/share/Judas/SDKs/2.6.0-alpha.1"
python3 -B tests/circuit_sdk.py "$B" circuit-one
"$B/judas_editor" out/circuit-one/game/Vehicle_V2_Workshop.judasproj
```

For the full sweep use `J="$B"` to take the Workshop from the SDK as well.
The original development results below retain their own source identity. Run from the Studio root with fresh output names and no inherited test harness environment. The matrix launches 269 short SDK player processes serially. The package check creates a new project and moves its exported game before launch.

```sh
python3 -B tasks/circuit_eval.py "$J" "$B" circuit-test
python3 -B tasks/circuit_negative.py out/circuit-test
python3 -B tasks/circuit_report.py out/circuit-test
python3 -B tasks/circuit_package.py "$J" "$B" circuit-demo out/circuit-test
"$B/judas_editor" out/circuit-demo/game/Vehicle_V2_Workshop.judasproj
```

Click Play. Watch the chase camera and telemetry through the bend. Space latches the brake. Stop and Play again to restart. For the standalone game run `cd out/circuit-demo/relocated && ./judas`. The automated copy includes a console recorder. Pass trace=False to Bench.create to omit the recorder marker. The car still drives using the same script. This fixture has no trainer or plugin dependency.

## What is fixed before evaluation

* Three development ellipses use radii (14,16), (18,15), (15,19) metres. Search three paired speed/acceleration settings (8,3.7), (9,4.25), (10,5) in SI units. Minimise total seconds to settled stop plus 10 times RMS steering change and 1000 per failed lap. Lock before testing. This deterministic search tunes two parameters of an authored controller. No neural model or RL claim.
* Test 100 different radius pairs from a disjoint 10 by 10 grid, all flat and counterclockwise in the x/−z plane. Stress groups use test indices 0, 49 and 98. Layouts vary length and bend tightness within one family. These are paired deterministic simulations, not 100 independent road networks.
* Both controllers use the same planned 64-point corridor, speed-dependent lookahead and steering rate cap. The reference asks for 7 m/s. The fitted driver limits speed using curvature and filtered tyre slip. Both use the same safety supervisor. Only normal drivetrain and wheel commands actuate the car. The position and orientation come from simulated pose sensing. No reward, barrier location or future pose goes into the driver.
* A forward sphere sweep supplies up to 20 m of simulated range. The delayed wall trial adds 100 ms and deterministic ±12 cm error. Stale samples older than 200 ms, missing readings, an open door or a missing wheel latch braking. Lost readings begin at tick 195. The wall spans the entire corridor at vertex nine. The driver can brake and refuse. It has no alternative route planner.
* Physical variants change ground friction .8 to .5, wheel friction 1.05 to .65, chassis mass 500 to 650 kg or combustion curve torque by about −30%. A removed front wheel and an attached open-door compound shape exercise preflight interlocks. The door sensor is the presence of that fixture part. No mid-lap wheel detachment claim.
* Score 20 Hz samples from 60 Hz physics. Require all ordered gates within 1.95 m, no jump above 1 m per sample, positive lateral margin and ten stopped samples under .15 m/s with brake held and throttle zero. Progress is ordered chord length. Stop distance integrates travel from the first latch. Smoothness is RMS change in normalised steering per decision. The geometric scorer projects the chassis onto the nearest route normal and the barrier normal. Crossing the barrier plane counts as collision. This is a conservative barrier check and an approximate lane margin, not a contact impulse counter or continuous collision proof. Terrain and wheels touching the floor are expected. An intervention is a non-finish stop.
* All scripts and SDK logs stay local. Reuse the existing Studio guard. Fixed harness frames omit most presentation work. No FPS, allocation-free execution, network authority or real-world safety claim.

## Recorded result

[All laps](../evidence/p7/laps.jsonl) · [Grouped scores](../evidence/p7/groups.json) · [SDK and sample counts](../evidence/p7/identity.json) · [Launch checks](../evidence/p7/entry.json). Group arrays give minimum, median and maximum. Local raw logs live in out/p7qualification and out/p7play.

| Paired nominal outcomes | Authored | Fitted |
|---|---:|---:|
| Completed | 100/100 | 100/100 |
| Barrier crossings or lane departures | 0 | 0 |
| Median simulation seconds through rest | 17.975 | 16.000 |
| Median braking travel in m | 3.330 | 4.963 |
| Median steering RMS change | .01287 | .02548 |
| Smallest estimated side margin in m | 2.610 | 2.459 |

Both completed all three layouts in each of the loose, reduced grip, high mass and reduced torque groups. Both refused all three in each of the six blocked or invalid groups. Worst stop after loss of range was 3.583 m fitted versus 3.207 m authored. The fitted car left at least 3.701 m at the delayed noisy barrier. Prefer the conservative driver where stopping margin or smoothness matters.

On GTX 970 Linux, test map 49 matched the first 139 samples through tick 459 in Editor Play on GL and Vulkan. Both stopped back into the unchanged document. The relocated native game matched every recorded lap sample on both backends and produced identical manual braking traces. Compared 720p chase images at the bend and after override. This is automated functional verification. The playable export disables saves because transient references are initialised at start. The earlier combined stdout/stderr check broke one JSON line, so the final editor check separates streams.

A future game could require a salvaged circuit board and roof camera before enabling assistance. Require server validation of driver and equipment, immediate manual takeover, controlled stop on lost sensing and explicit save/rejoin tests before adoption. No such integration is included.
