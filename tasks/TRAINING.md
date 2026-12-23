# P5 • authoring a bounded training run

From the Studio repository use the verified ABI 5 Linux SDK from Judas
a38e0cfb28c395f0b3e2c5e9a7e44f0c73e8f9ef. Keep Studio out/ under
4 GiB, each new run below 1 GiB and 5 GiB free. The launcher checks the
SDK, compiles a trusted in-process panel and configures one explicit
CPU worker. Use the workspace guard for the commands below. Supply a
trusted SDK and project. Never enable unfamiliar native code.

```sh
python3 -B train.py "$SDK" "$PROJECT" attempt1
python3 -B train.py "$SDK" "$PROJECT" attempt2 --fork attempt1:4
```

Enable the trusted panel under Window → Editor plugins. In Edit mode,
click a setting to alternate its values before starting. Choose position
or speed reversal, 2 or 3 m range, effort penalty, an optional half-run
easy curriculum and imitation or scratch initialization. Start job
writes the five choices once. A fresh ID is required for different
settings. Use Pause job, Resume job or Cancel job at a batch boundary.
Reopen the same ID and use Restore job after cancellation. The panel
shows progress and measured validation errors. Browse checkpoints to
cycle backwards. The leader minimizes exits first, then maximizes return.
The last weights need not be the best ones.

Use --fork with the source ID and checkpoint number 0–12 for a new
experiment. It copies the selected weights and pins parent identity.
The objective stays fixed. Adjust difficulty, curriculum and reward in
the new run. The parent stays untouched. Changes to an active run are
deliberately isolated this way. The separate Review panel allows immediate
reward previews on recorded actions. It does not retrain the policy.

Each run evaluates initialization plus 12 batches of eight episodes.
The first six use range 1 m and minimum gap 0.4 m if curriculum is on.
The full configured task always determines validation, seeds 10010–10025.
The stochastic updates use a smaller normalized gradient step than the
exploratory pilot. Training seeds 208–303, fork seeds 408–503. Earlier
P2 work used the same training pool. No pilot test seeds were reused for
this evaluation. Controls and observations remain axis-v1. This is a
two-gain controller authoring surface. Arbitrary bindings, articulated
rigs and a visual task graph are outside this implementation.

## Reproduce

Use fresh run prefixes, the existing source-hidden setup and P4 source
fixture as BASE. Run serially. The exporter requires the SHA-256 of the
reviewed checkpoint.json and independently checks the stored digest,
selected validation row and task contract. Inspect the ordinary game
under game/judas in each destination.

```sh
python3 -B tests/train.py "$SDK" "$SDK/share/judas/editor-plugin/v1" "$SDK/judas_editor" fit2
python3 -B tests/fork.py "$SDK" fit2-opengl tuned2
python3 -B worker/export_clone.py "$SDK" "$BASE" out/tuned2-position out/play52-position "$POSITION_SHA"
python3 -B worker/export_clone.py "$SDK" "$BASE" out/tuned2-fork out/play52-fork "$FORK_SHA"
```

## Recorded pass

On the GTX 970 desktop, GL and Vulkan editor runs cancelled after two
checkpoints. Cold restore and pause/resume matched all 13 records across
both renderers and the sample project remained unchanged. Worker-mode
editor frames during pause/resume had p95 10.149 / 10.256 ms and maximum
42.001 / 46.607 ms respectively. These are automation frame intervals,
including capture activity. No claim of gameplay throughput or input
latency. The configuration changes were exercised via C panel callbacks
and a real worker, separate from live editor lifecycle automation.

See evidence/p5/training.json for the reported checkpoints and hashes.
Frozen validation selection preceded 100 new seeds 31000–31099 per
comparison. The position candidate at checkpoint 1 averaged 0.842695 m
error versus 0.844306 authored. The reversal fork of parent checkpoint 4
selected its initialization, averaging 0.110626 m/s versus 0.108868
authored. All four sets had zero boundary exits. Keep authored reversal.
The modest position difference is descriptive only.

Native exports used seed 32001. GL position and Vulkan reversal each
matched 1,024 golden predictions exactly and 200 live decisions within
1e-5, neutralized missing input and rejected a reversed sign. The
player's velocity challenge repeats after the original reversal to stay
in view. The top rail compares speed with target. The lower rail shows
position. Neither player loads Studio or a trainer. Editor and play
artifacts are local only. Human review is pending.
