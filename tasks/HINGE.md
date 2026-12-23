# Hinge transfer protocol

Use stock 60 Hz rigid bodies and real world-side hinge constraints, one
1 kg rod, 1 m tall, per episode. Apply uniform gravity at the centre of
mass and a deterministic external torque for twelve ticks. Three seconds
of control. Seeds 50100–50115 for teacher fitting, 51000–51015 for
validation, 52000–52099 once for frozen testing. Report mean absolute
upright angle, peak pivot error and episodes beyond 0.7 rad. First two
validation moments are also exercised with no actuator to prove failure.
Reject pivot drift above 0.02 m in controlled episodes. Prefer a learned
controller only if angle decreases without extra violations. Use a
supervised two-channel tanh feedback clone, no fitting on validation or
holdout. Keep the prior lane reinforcement comparison independent.

## Try it

Use the public Linux SDK from Judas a38e0cfb28c395f0b3e2c5e9a7e44f0c73e8f9ef
and the source-hidden guarded workspace described in game/README.md.
Set SDK to the verified kit. Use fresh ignored directories. Keep the
4 GiB total Studio output cap, 1 GiB per run and 5 GiB free.

```sh
python3 -B worker/bind.py "$SDK" balance-demo --fit
```

In the stock AI Workshop editor choose Window → Editor plugin → Enable
trusted plugin after checking the path. Dock Studio | Bindings. Click the
two input buttons to cycle through distinct supported sensors. Click a
scale to use 1, 0.5 or 2. The actuator button switches between the task
limit and 75 percent. Change task switches between Lane and Hinge.
Save bindings locks this selection. Close the editor to materialize
out/balance-demo/task.json and run the requested fit. Omit --fit to
author only. Use a new name for each variant. The training and review
panels in TRAINING.md and README.md remain separate workflows.

Only the developer-owned capability table becomes C labels. The launcher
accepts bounded indices and validates the catalog fingerprint, units,
actuator limits and input identity. There is no arbitrary code evaluation.
This is a two-input, one-actuator surface. New physics adapters need
an implementation. These scalar bindings do not describe arbitrary rigs.

## Reproduce the frozen trial

```sh
python3 -B tests/bind.py "$SDK" out/author5
python3 -B worker/hinge.py "$SDK" out/rod1 tasks/hinge.json smoke
python3 -B worker/hinge.py "$SDK" out/rod2 tasks/hinge.json fit
sha256sum out/rod2/locked.json
python3 -B worker/hinge.py "$SDK" out/rodtest tasks/hinge.json test out/rod2/locked.json "$APPROVED_HASH"
python3 -B worker/hinge.py "$SDK" out/rodplay tasks/hinge.json play out/rod2/locked.json "$APPROVED_HASH"
python3 -B worker/hinge.py "$SDK" out/rodverify tasks/hinge.json verify out/rod2/locked.json "$APPROVED_HASH"
```

Review the locked file before supplying its SHA-256. The recorded checkpoint
is eecfee89b5273ee29984662b941ae9d75dd42265511ca39784f8d686f6c81504.
Keep the original held-out data separate from later tuning. The play export
uses independent seed 53001. Open out/rodplay/play-game/judas. Gold is
authored PD, green is the clone. Both receive the same 0.2 second torque
pulse every three seconds with alternating sign. In the smoke fixture the
left gold rod has no control. No trainer or plugin is required to play.

The SDK axis runner only handles translation. Hinge trials instead use
ordinary native exports with the fixed-frame player harness. They require
desktop graphics. Noninteracting rigs are separated by 3 m and run in
one world. The rods rotate around a Z hinge anchored to the world. No
joint motor, angular limit or spring assists control. Torque is capped at
6 N m. Disturbance magnitude is uniform from 1 to 4 N m, random sign.
The clone fits two gains via least squares on inverse tanh of teacher
commands below 0.99 magnitude. Degenerate feature sets fail explicitly.
Training uses 2,880 teacher samples before filtering. No hinge RL or
general headless articulation API is claimed.

## Results

| Set | Authored mean absolute angle | Clone | Falls per controller |
| --- | ---: | ---: | ---: |
| Vulkan validation, 16 | 0.013045 rad | 0.013056 rad | 0 |
| OpenGL test, 100 | 0.012980 rad | 0.012960 rad | 0 |

Both uncontrolled cases exceeded 0.7 rad. Both controlled cases passed.
Peak controlled test pivot drift was 0.2404 mm or less. The tiny metric
lead changes direction and rig placement differs within the world.
Keep authored as the default. No claim of a robust learned advantage.

The standalone GL pair and instrumented Vulkan pair on seed 53001
produced identical summary values. The diagnostic export added 1,024
command probes, maximum normalized error 1.11e-16, 32 absent-input probes
with zero torque, and rejected a sign-flipped damping comparison.
See evidence/p5/hinge.json for digests. The smoke run preceded the change
to restore temporary joint references. Save migration was not tested here.

The binding panel loaded, docked and unloaded on GL and Vulkan in the
stock editor. Alternate settings were exercised separately through the
public C callbacks. Half-scale sine tilt and angular rate passed 16
hinge validation trials. Half-scale position error with a 3 m/s² cap
settled in all 16 lane trials. Human acceptance and throughput benchmarks
are outside these functional checks.
