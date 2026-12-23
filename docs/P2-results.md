# P2 results — one isolated body

The predeclared gate passed. Both authored and selected control settled all 100 test cases. Choose the authored controller for faster settling and the selected gains for less effort. This tiny task provides no evidence that a neural model would help.

| Controller | Settled / 100 | Mean time (s) | Mean integrated effort (s) | Mean sampled overshoot (m) | Mean score |
| --- | ---: | ---: | ---: | ---: | ---: |
| Zero | 0 | — | 0 | 0 | −0.5000 |
| Authored PD | 100 | 2.189 | 0.8403 | 0.002806 | 3.3067 |
| Search 42 | 100 | 2.682 | 0.3760 | 0.012876 | 3.3447 |
| Search 43 (locked) | 100 | 2.477 | 0.5108 | 0.000612 | 3.3492 |
| Search 44 | 100 | 2.738 | 0.3665 | 0.003126 | 3.3495 |

Search 43 won validation with normalized gains 1.522141 and 1.083249. Search 44 narrowly led test score. No reselection. Median search time across the three mean settling times was 2.682 s (2.477–2.738). Each policy used the same 100 distinct test seeds. No invalid controls or test boundary exits. Peak sampled overshoot was 0.11067 m authored vs 0.00335 m selected. Effort is a normalized control proxy, not energy. Tolerance hold was evaluated by the engine every physics tick.

## Evidence and limits

- Ryzen 5 5600, Linux CPU only. Verified SDK staged with the e05e81db changes on parent 6d79b3fc before commit, receipt 2.4.0-alpha.1-Experimental-6d79b3f-dirty-07f62cad62c6. The checkout was hidden during client runs. See [report](../evidence/p2/report.json) for exact runner, manifest, protocol and worker hashes, [validation decision](../evidence/p2/locked.json) and [recorded replay](../evidence/p2/worst.json).
- 1,920 search episodes, 703,892 physics ticks in 7.222 s including IPC, resets, scoring and compressed logging. About 266 episodes/s, 97,459 ticks/s or 812 simulated seconds per wall second. Loop-only throughput across the campaign was 103,240 ticks/s. Reset p50/p95 19.2/25.9 microseconds. Process peak RSS 20,832 KiB, maximum child RSS 33,876 KiB including SDK verification. No GPU requested for training. CPU utilization, simultaneous memory peak, swap and VRAM were not instrumented. No parallel scaling claim.
- Another 150 validation and 500 test episodes are separate from training. NaN, stale tick and invalid reset were rejected before advancing. Constant acceleration exited the lane. Engine controls also covered full reset, stale input, close, clamping, oversize lines and terminal priority. Raw episode records remain in ignored out/lane/episodes.z as zlib-compressed JSON lines.
- Lowest selected test return was seed 20088. It settled at tick 233. Raw progress reward favours longer starts, so this short run was not the slowest. All 40 textual observations matched the original, repeated resets and a new process replaying logged actions exactly. Same machine and SDK only.
- To regenerate the view after the experiment run `python3 -B worker/replay.py "$SDK" out/lane out/view` with fresh output paths. Launch `out/view-game/judas`. The gold square follows 20 Hz recorded samples at three scene units per metre. Green marks the tolerance band. This is sampled playback, without live controller inference. Initial attempts hit export path and scene validation errors. The first rendered version lacked a camera and showed a blank background despite correct telemetry. The explicit orthographic view fixed this.
- The final exported player on the GTX 970 produced matching 160-frame numeric telemetry (SHA-256 c08f537e9fecf70b6e51790c72058db2824b7721d761ba50ec1f5bdb4c35c914) on OpenGL and Vulkan at 1280×720 and 1920×1080. Harness clock 1/60 second, entity 1, screenshots frames 1 and 135. Inspected start/end frames on GL 720p and Vulkan 1080p. No rendering performance claim. The local tested output is out/view4-game with captures in out/replay.

Next decision is whether to connect this exact experiment to supervised editor jobs. No P3 implementation here.
