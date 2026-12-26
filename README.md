# AI Studio — a Judas plugin

> [!WARNING]
> **Use the [Judas 2.6 Alpha Linux SDK](https://github.com/SuperReaper1999/Project-Judas/releases/tag/v2.6.0-alpha.1). The minimum is Judas 2.5. Judas 2.4 and older are unsupported.**
>
> **Experimental, with limited validation and no warranty.** Only specific behaviours and configurations have been tested. AI Studio is not generally qualified for production. Review native plugin code before enabling it.

AI Studio is a Linux editor plugin for building and testing simulated game behaviours. The examples cover small physics tasks, character recovery and closed-course driving. The portability check uses a small lane controller. Results from that controller do not establish support for arbitrary policies.

[Apache-2.0](LICENSE) · [Attribution](NOTICE) · [Commercial game use and third-party terms](docs/LICENSING.md)

## Open AI Studio

Use a trusted Linux x86-64 SDK, Python 3.11+, Bash and a C11 compiler (`cc`).
The default shared installation is `~/.local/share/Judas/SDKs/2.6.0-alpha.1`,
with `judas_editor`, `judas_physics_runner` and `SDK_MANIFEST.json` at its root.
Studio uses the installed tools and headers directly. Keep this checkout writable
and separate from the SDK.

```sh
python3 -B studio.py --check
python3 -B studio.py
```

1. In the AI Workshop, stay in Edit mode. Choose **Window → Editor plugins → ai-studio.tasks → Enable trusted plugin** after checking the library path. A trusted native panel runs with your account permissions.
2. In **AI Studio | Train**, click a setting to change it, then **Start job**. The worker runs a small simulated task independently of the project. Opening the editor starts no training.
3. Use **Pause job** or **Cancel job** to save progress. Reopen the same run and choose **Restore job**. At completion use **Browse checkpoints** to compare the 13 results.

The bundled Workshop is a read-only example in a shared install. For your own
work use `--project /path/to/Game.judasproj`. Use `--sdk "/path/to/linux-sdk"`
on each command for another trusted installation. No package is downloaded.
The default run folders are `out/tasks-2-6` and `out/lane-2-6`. Use a fresh
`--run` for different settings or when changing Python, worker or SDK builds.
Checkpoints from another build must be restored with the original tools.

```sh
python3 -B studio.py --renderer vulkan --run first
python3 -B studio.py --panel lane --run lane-01
python3 -B studio.py --panel drop
```

The Lane and Drop entries are `ai-studio.lane` and `ai-studio` in the same menu.
See [2.6 checks and limits](docs/SDK26.md) for the verified package, storage
requirements and differences from the original experiments.

## Examples and evidence

**P8 — portable policy.** [See platform results, limits and the distribution decision](portability/RESULTS.md).

**P7 — Studio Circuit.** [Drive the simulated lap and review the braking tradeoff](tasks/CIRCUIT.md).

**P6 — playable character course.** [Try the recovery, fence and authored strike](tasks/CHARACTER.md).

**P6c — recovery after a live hit.** [Play the paired fall and review the limits](tasks/RECOVERY.md#p6c--hand-placement-after-a-live-fall).

**P6.1 — supported get-up.** [Replay the sole-mass experiment and inspect held-out results](tasks/RECOVERY.md).
**P5 — configurable feedback control.** Start with [binding sensors and balancing a hinge](tasks/HINGE.md), [training and forking](tasks/TRAINING.md) or [the CPU comparison and review panel](tasks/README.md). See [P4 game qualification](game/README.md) for standalone saves and network authority.

**P3 — supervised lane search.** Follow the [dock and checkpoint guide](docs/P3.md) for the Linux ABI 5 worker panel. This runs the P2 task separately from the authored game.

**P1 — Linux panel proof.** The dockable panel runs two fixed sphere drops using public ABI 4. The panel has no trainer or general-purpose simulation. This repository is independent of Judas.

A game developer should be able to select a behaviour, demonstrate it, train it against a playable simulation, watch failures, compare alternatives and ship only the chosen behaviour. A valid outcome is to retain the original authored controller. Success means a better game on the target machine.

## Start here

- [Milestones and decision gates](docs/ROADMAP.md) describes the first experiment through the production pipeline.
- [Design and SDK audit](docs/DESIGN.md) covers the editor, boundaries, data formats and missing engine contracts.
- [Qualification and rights](docs/QUALIFICATION.md) defines evidence, resource limits and the dependency review.

CrazyIdea can supply engine-independent world geometry, routes, assets and variation metadata. Animation tools and SuperKenimatics (SK) supply reviewed clips and contact annotations. Studio consumes versioned inputs, records their provenance, and returns behaviours to the game's ordinary build. Judas remains MIT and owns simulation, scripting, presentation and game export. No training libraries enter Judas. No sibling checkout or online account should be needed.

## Building a standalone Drop panel

For the lower-level build scripts, set `SDK` to the trusted package root.
The default example below uses the same shared install as `studio.py`.
The v1 kit, schema 1 manifest, plugin ABI 1–5 and individual panel versions
use separate numbering. Historical experiments used development snapshots
before 2.5 shipped. Those build identifiers describe the original evidence.

```sh
SDK="$HOME/.local/share/Judas/SDKs/2.6.0-alpha.1"
bash build.sh "$SDK"
python3 -B "$SDK/share/judas/editor-plugin/v1/bundle.py" out/ai-studio
```

The command prints the bundle entry. Open it with `python3 -B studio.py --panel drop`, enable `ai-studio` as above and drag the AI Studio tab to dock it.

In Edit mode select **A** (2 m, 480 ticks) or **B** (5 m, 240 ticks) and click **Run drop**. Watch progress or cancel. The result view shows the last completed run per preset, end centre height, peak downward speed and observed wall time. Choose **Back to presets** to repeat or switch. **Compare results** recalls the table after cancellation. Scroll or resize a short dock. The time includes editor scheduling and any time hidden until the panel next sees completion. It is not a physics benchmark. Reload clears results.

See [P1 checks and limitations](docs/P1.md). P2 adds a separate [command-line control experiment](docs/P2.md) and [measured results](docs/P2-results.md).
The shared SDK supplies the required `judas_physics_runner`.
The CLI remains available separately from the dock. No policy is deployed into games.

## Repository layout and planned additions

| Future path | Responsibility |
| --- | --- |
| plugin/ | Thin C ABI adapter, panel state, manifest |
| contracts/ | Engine-neutral task, trajectory, job, checkpoint and policy schemas with golden examples |
| worker/ | Local supervisor client, trainer adapters, evaluation and checkpoint tools |
| adapters/judas/ | Public SDK client for the engine-owned simulation runner |
| runtime/ | Optional portable policy specification, reference evaluator and conformance vectors |
| examples/ and tests/ | Small permissioned tasks, negative controls, replays and benchmarks |

Keep local runs, datasets, weights and SDKs outside Git. Changes needed in Judas go through its own Experimental workflow. No private editor headers, internal linking or source-tree fallbacks.
