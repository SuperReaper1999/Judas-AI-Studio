# Qualification, budgets and rights

## Proposed guard policy

Design machine — Ryzen 5600, 16 GB RAM, GTX 970. Verify installed resources before each measured run. These limits are starting proposals for Studio, separate from Judas workspace policy.

| Resource | Initial rule |
| --- | --- |
| CPU | One headless runner, one trainer thread, numerical libraries capped to one thread each. Try two then at most four concurrent runners only after measuring contention. Avoid nested pools. |
| RAM | Worker tree soft limit 3 GiB, hard limit 4 GiB. Reserve at least 4 GiB available for the OS/editor. Refuse launch or checkpoint and stop under pressure. Measure aggregate peak and swap. |
| GPU | CPU by default. No required CUDA or Torch. Probe actual backend support and free VRAM before optional acceleration. Start with at most 512 MiB training use, reserve 1 GiB free, disable acceleration during graphical qualification. |
| Time | P2 stops at 2,000 episodes or 15 minutes, whichever comes first. Explicit new budget for longer jobs. No automatic restart loops. |
| Storage | Outside game, SDK and engine trees. Default 1 GiB/run, 4 GiB total Studio runs, 64 MiB/trajectory shard, 128 MiB/visual capture. Maintain 5 GiB free. Reserve space for atomic writes. Stop before exceeding any cap. |
| Runtime | Initial policy ≤64 KiB, ≤16k parameters and ≤64 KiB scratch per agent, all limits apply together. No heap allocation on steady inference. Begin at 20 decisions/s with physics stepping independently. |

Keep latest two valid checkpoints plus best and explicitly pinned evidence. Count deduplicated retained bytes. Rotate only identified disposable Studio-owned temporary outputs under an approved retention rule. Never evict originals, user saves or unique evidence. Pause and report if new output cannot fit. Reject unsafe paths. Keep datasets separate with explicit size and permission review. Any future Judas-side build uses its own storage wrapper and current policy. Do not borrow release-candidate space.

## Evidence protocol

- Record SDK manifest digest, editor/runner/player hashes, plugin and trainer revisions, dependency lock, OS, device and driver, task/schema versions, asset hashes, solver settings, tick rate, observation/action scaling, curriculum, randomization distributions and all seeds. Include elapsed wall time, termination reasons, resume lineage and raw run logs.
- For the lane task reserve training seeds 0–1999, validation 10000–10049 and test 20000–20099. Freeze test scenes before fitting. For larger tasks split by map, skeleton, performer or damage family as well as seed. No test-derived normalization, checkpoints or reward tuning. If a test informs a change, record that set as development data and obtain an untouched replacement.
- Run repeatable serial evaluation first. Assign streams by episode index. Merge parallel outputs in index order. Compare a fresh run, reset, and checkpoint resume tick by tick, including the first post-restore action. Exact same-build serial hashes are the initial goal. Report first differing tick, field and magnitude. Do not promise bitwise equality across hardware. Pin the deterministic evaluation policy separately from stochastic training.
- For numeric export require finite bounded values and compare at least 1,000 golden observations including saturation and missing-sensor cases. Initial absolute tolerance 1e-5 for normalized same-precision actions, exact discrete choices. Report threshold flips separately. For approximate distillation predeclare error and outcome margins before fitting. No new unsafe events. Repeat closed-loop tests because small deviations can accumulate.
- Measure cold scene setup and reset p50/p95, steps/s, episodes/s, simulated seconds/wall second, sample efficiency, update time, serialization, queue stalls, editor latency, aggregate CPU, peak RAM/VRAM and bytes written. Compare fresh vs reused worlds and 1/2/4 runners for identical episode lists. Target ≥2× real time on the tiny single environment and ≥20% throughput improvement before accepting more workers. Hold a fixed interaction budget for quality comparisons. Report three independent training seeds, per-group counts, median and spread. A small pilot is not statistical proof.
- Benchmark normal editor and standalone entry points separately. Match routes, camera, resolution, visuals, actor counts, fixed steps, caps, VSync and replay. GL and Vulkan at 1280×720 and 1920×1080. Alternate baseline/candidate order for three paired runs, at least 1,000 warm frames each. Include cold entry and worst consecutive hitches separately. Record p50/p95/p99/max, misses over 8.33 and 16.67 ms, CPU submission, GPU timing where available, memory and discarded ticks. Inspect actual frames and outcomes. Keep profiler attribution separate from clean timing.
- Target 120 FPS and minimum 60 FPS for declared playable workloads. Report absolute failures separately. First runtime gate at 32 agents is ≤0.5 ms p95 aggregate decision work on update frames and ≤0.5 ms whole-frame p99 regression against the same authored route. Include observations and applying controls. Measure one agent and disabled path too. For concurrent editing aim for p95 input-to-panel response below 100 ms and cancellation acknowledgement within one second. No hidden changes to fidelity or simulation rate.
- Exercise malformed and conflicting manifests, invalid ABI, stale selection, unsupported task, corrupt checkpoint, hostile lengths, timeout, worker crash, rapid unload/reload, project switch, read-only destination, exhausted quota, bad model and absent runtime. Verify no unexpected project mutation, dangling process or lost last good checkpoint. Keep a minimized failing replay. Human review remains separate.

## Dependency and rights register

Studio uses Apache-2.0. See [current scope and package inventory](LICENSING.md). Optional dependencies below are planning candidates unless explicitly included in that audit.

| Candidate | Current evidence or question | Decision |
| --- | --- | --- |
| Judas and public SDK | Checkout LICENSE states MIT. SDK includes separately attributed components. | Consume externally. Review notices for any copied headers, examples or redistributed binaries. No trainer dependencies in Judas. |
| Studio panel, worker and generated templates | Original Studio code under Apache-2.0. | Carry LICENSE, NOTICE and any applicable third-party notices with distributions. |
| Minimal CPU search and evaluator | The current original CPU implementation uses the Python standard library. Compiler, C/C++ runtime and platform link inputs require separate checks. | Prefer this for the first task. Review static vs dynamic distribution and notices. |
| CPython for workers and optional future NumPy | Candidate PSF terms for CPython. Local Debian NumPy copyright lists BSD-3-Clause plus other component licenses. Exact interpreter, wheels and BLAS remain unreviewed. | Record hashes and transitive notices. Prefer a user-provided isolated environment when approved. |
| Gymnasium, Stable-Baselines3, PyTorch, ONNX Runtime | Candidate MIT, MIT, BSD-style and MIT respectively, unverified here. Acceleration providers, binary wheels, operators and bundled libraries may differ. | Defer until a measured need. Inspect pinned upstream license files, notices and binary contents individually. Never infer GPU support from package availability. |
| GPU toolkits and drivers | Vendor terms and supported compute targets unresolved. | Optional only. No bundling or download by default. |
| CrazyIdea assets, SK outputs, reference BVH, demonstrations and recorded game data | Tool licenses, creator consent, underlying maps, performers, texturing and conversion rights are separate. Local proof usage grants no presumed training or distribution rights. | Start with self-authored synthetic tasks. Quarantine unclear inputs. Exclude personal data and record deletion consent. |
| Pretrained weights, fine-tunes, distilled code, generated assets and exported policies | Dataset and model terms may differ from trainer terms. Template code, restrictions on commercial use and redistribution require review. | Keep provenance and rights decisions per output. No distribution with unresolved inputs. |

For every proposed release record component, version, origin, hash, license evidence, copyright, changes, intended use, training permission, redistribution scope, notices, attribution, source obligations, reviewer and decision. Separate editor bundle, optional worker environment, dataset, weights, generated source and shipped game inventories. Escalate ambiguous rights for qualified review or replace the dependency. Do not change Judas licensing to resolve a Studio dependency.
