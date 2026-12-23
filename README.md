# AI Studio — a Judas plugin

> [!WARNING]
> **Requires Judas 2.5 or newer. Judas 2.5 is in QA and has not been released. Judas 2.4 and older are unsupported.**
>
> **Experimental, with limited validation and no warranty.** Only specific behaviours and configurations have been tested. AI Studio is not generally qualified for production. Review native plugin code before enabling it.

AI Studio is a Linux editor plugin for building and testing simulated game behaviours. The examples cover small physics tasks, character recovery and closed-course driving. The portability check uses a small lane controller. Results from that controller do not establish support for arbitrary policies.

[Apache-2.0](LICENSE) · [Attribution](NOTICE) · [Commercial game use and third-party terms](docs/LICENSING.md)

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

## Development baseline

Linux x86-64. Use a verified Judas 2.5+ development SDK with the public plugin kit and compatible worker APIs. Older proof records refer to internal Experimental commits, some labelled 2.4 before the version change. Check the SDK receipt, kit contents and header hash as well as engine identity. The frozen 2.4 candidate lacks the kit. Kit v1, bundle schema 1, descriptor ABI 1–5 and individual plugin versions are independent numbers. No Windows editor target.

From the Studio root in Bash, set SDK to the absolute verified SDK directory. Python 3 and a native Linux C compiler are required. Build outputs stay under ignored `out/`.

```sh
set -e
bash build.sh "$SDK"
kit="$SDK/share/judas/editor-plugin/v1"
unset JUDAS_EDITOR_PLUGIN
panels=$(python3 -B "$kit/bundle.py" "$PWD/out/ai-studio")
JUDAS_EDITOR_PLUGINS="$panels" "$SDK/judas_editor" "$SDK/projects/ai_workshop/AI_Workshop.judasproj"
```

Open **Window → Editor plugins → ai-studio**, check the path and explicitly enable. Native code executes with your privileges. Only load reviewed binaries. Drag the AI Studio tab to dock it.

In Edit mode select **A** (2 m, 480 ticks) or **B** (5 m, 240 ticks) and click **Run drop**. Watch progress or cancel. The result view shows the last completed run per preset, end centre height, peak downward speed and observed wall time. Choose **Back to presets** to repeat or switch. **Compare results** recalls the table after cancellation. Scroll or resize a short dock. The time includes editor scheduling and any time hidden until the panel next sees completion. It is not a physics benchmark. Reload clears results.

See [P1 checks and limitations](docs/P1.md). P2 adds a separate [command-line control experiment](docs/P2.md) and [measured results](docs/P2-results.md).
It requires an SDK with judas_physics_runner from Judas Experimental e05e81db.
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
