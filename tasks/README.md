# CPU pilot handoff

For interactive training, start with [Train](TRAINING.md). For the original CPU pilot, read PROTOCOL.md before interpreting the results. Use the
source-hidden SDK and isolated directories described in game/README.md.
Supply an existing fresh P4 fixture as BASE. Run only on local trusted
inputs. This importer checks synthetic teacher replay and rejects shifted
timestamps. It does not verify external rights or support arbitrary files.

```sh
python3 -B worker/tasks.py
timeout 600 python3 -B worker/learn.py "$SDK" out/pilot5
python3 -B worker/review.py "$SDK" out/pilot5 out/review51
python3 -B worker/export_clone.py "$SDK" "$BASE" out/pilot5 out/clone51
```

Run inside the workspace guard. Keep the existing outputs and choose fresh
names for repeat runs. The exporter accepts the exact original pilot lock
or the [verified 2.6 lock](../evidence/sdk26/locked.json) on its corresponding
SDK. Changing even one byte rejects the file. A fresh run on another
platform can differ. Keep the lock frozen when comparing results.
Use JUDAS_EDITOR_PLUGIN with the absolute path to review.so and explicitly
enable the trusted plugin in Window → Editor plugin. The panel compares
the stationary failed control and a successful clone at different seeds.
Use Next 250 ms and toggle effort penalty to preview changed reward on
frozen actions. Task definitions live in axis.json. Use the separate [Bindings](HINGE.md) and [Train](TRAINING.md) panels
for authoring and training. The review panel only previews changes.

## Outcomes

See evidence/p5 for weights, validation and test rows and interaction counts.
Lower mean absolute tracking error wins. Position uses metres and reversal
uses m/s. Boundary losses include the prespecified missing-step penalty.

| Task | Authored | Clone | Scratch range | Fine-tuned range |
| --- | ---: | ---: | ---: | ---: |
| Original | .4210 | .4192 | .7288–1.8631 | .4080–.4371 |
| Wider | .8114 | .8094 | 1.2006–2.6274 | .8173–1.0313 |
| Reverse | .1032 | .1063 | .2392–.2517 | .1109–.1169 |

Each method saw 100 evaluation seeds per layout. Deterministic imitation
and authored evaluations were shared across streams. Cloning narrowly
improved both position means with no exits. No significance claim.
Authored won reversal. Scratch stream 44 left the lane 29 times and the
wide layout 42 times. Fine-tuning had 1, 0 and 7 wide exits. Retain
authored control. No winner was selected on test data.

Each task used 720 scripted teacher decisions, 720 replay checks and one
60-decision invalid replay check, plus a separate 60-decision failed
control. The three streams share each demonstration dataset. Training
uses identical episode caps with fewer actual decisions on early exit.
Four episodes per batch, Gaussian noise 0.2 before clipping, discounted
reward-to-go 0.96, leave-one-out baseline and norm-limited gradient
ascent. This is a small on-policy learner. No dependency downloads.

The GTX 970 desktop ran the CPU experiment on a Ryzen 5 5600. The serial
runner took 16.08 s including validation and evaluation. RSS high-water
marks were 29,404 and 32,456 KiB for trainer and child separately.
Swap and exact simultaneous peak were not measured. The 2,400 test
episodes and training records remain under out/pilot5/episodes.jsonl.gz.
The editor ABI 1 harness verified explicit loading, docking and unload
with unchanged document on both desktop backends. tests/review.c separately
exercises task selection, effort preview and stepping. No human acceptance.

The OpenGL export used the pinned original-lane clone on P4 seed 30001.
All 1,024 grid outputs and 80 live commands matched within tolerance,
two missing sensor inputs returned zero, reversed damping was rejected,
and the last sampled hold was 157 ticks. This is exact math export.
The divergent alternative failed before gameplay. No approximate policy
or broader portability claim. No new engine API, hinge, curriculum,
live tuning, checkpoint browser or game integration in this pass.
