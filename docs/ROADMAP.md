# Delivery roadmap

Each phase ends with a runnable demonstration and evidence. Numbers below are proposed gates, not measured results. Lock tasks and budgets before running comparisons. Preserve negative results. Require a decision before widening scope.

## P1 — a real SDK consumer

Build the independent AI Studio panel against the packaged ABI 4 header. Use text and buttons for two fixed drop presets, progress, cancel, repeat and a small comparison table in panel memory. For the reference preset use 2 m and 480 ticks. Record requested settings, final height, peak descent and elapsed time. No new Judas API required.

**Exit.** Build with the checkout hidden. Install beside Counter, explicitly enable, run twice and compare with the stock SDK Drop result (0.25 m resting height within 0.02 m, peak about 5.804 m/s). Cancel midway, reload and close a project during a job. Confirm Counter survives independent unload, the authored scene stays unchanged and an export runs with both plugins absent. Test GL and Vulkan. Report this as a panel and lifecycle proof only.

## P2 — the first actual control task

Agree a minimal task contract and request the generic runner in Judas separately. Until available, use a recorded message fixture only for parser tests. Do not build a replacement physics simulator. In a stock small scene let one rigid body move along a bounded lane toward a target. One runner, no rendering. Start with a command-line experiment and existing player replay.

- At 120 Hz physics, choose a normalized force every six ticks, capped at 4 m/s² equivalent acceleration. Observe signed target error and velocity. Clamp finite values and log requested vs applied action. Limit each episode to five seconds.
- Seed 42 for debugging. Randomize start and target within ±2 m, minimum separation 0.5 m. Fail beyond ±3 m or on invalid state. Succeed after holding error ≤0.10 m and speed ≤0.10 m/s for 0.5 s. Score reduction in absolute error, a small squared effort cost, terminal success bonus and exit penalty. Count success independently of reward.
- Measure zero action and a tuned proportional-derivative controller. Search two linear feedback gains with a fixed-seed population search and a 2,000-episode ceiling. This is a cheap policy search baseline. Save the best validation candidate and replay its worst case.

**Exit.** Fresh vs reset trace parity, repeated fixed-seed replay and at least 90 successes in 100 unseen episodes with zero invalid actions. Compare effort, overshoot and settling against the authored controller. Demonstrate a real result even if the authored baseline wins. Do not claim a need for neural inference from this task.

## P3 — run that experiment from the dock

Use the reviewed supervisor API. Select a task preset, set seed and budget, run P2, see live metrics, pause, checkpoint, kill the worker, restart and resume. Include a deliberately hung worker and disk-full test. Validate IPC before exposing more controls.

**Exit.** Exact serial continuation from an episode boundary on the same build, preserved last checkpoint, bounded UI response, no orphan children after unload or close. Show results for one runner before trying two. Keep parallelism only if completed episodes per second increase at equal correctness and acceptable editor responsiveness.

## P4 — one complete game round trip

Ship the tiny controller through a supported ordinary game path first. Use validated bounded JudasJS math for the two gains if practical. Add a general artifact evaluator only when a real policy needs it. Compare a selected checkpoint and baseline on the same visible replay. Retain an explicit authored fallback.

**Exit.** Reopen the game without the plugin, export, relocate and replay on Linux. Corrupt and remove the policy, exercise cold save/load, change policy version, and test a server with two clients and a late join. No client action can override authority. Compare predictions and actions to the offline reference. Establish the per-agent and whole-frame cost before scaling.

## P5 — configurable behaviour authoring and learning

Expose task bindings and reward previews, bounded curriculum stages, trajectory recording/import, checkpoint browser, live evaluation and forked tuning. First transfer the lane task to a second layout and then a different task, such as balancing a hinged body. Collect permissioned human or scripted demonstrations. Fit a small behaviour-cloning model, then try a bounded on-policy reinforcement algorithm with a fixed evaluation schedule. Compare from scratch, imitation only and fine-tuning at equal interaction budgets. Document all demonstration costs.

**Exit.** A developer configures a second behaviour without changing the panel or runner. Validate wrong units and stale bindings, show a failed demonstration and a held-out rollout side by side. Require improvement in a prespecified game metric without increased violations before recommending a learned option. Verify an exported small model against its checkpoint. Reject an intentionally divergent distilled controller.

## P6 — character trials

1. Compare a supported balance/get-up controller with the authored Recovery Lab baseline. Begin face-down on level ground. Learn bounded residual pose targets or effort adjustments over existing drives. Observe local joint errors, velocities, support contacts, centre of mass, gravity and phase. Score sustained balance, controlled motion and contact support. Penalize slipping, joint-limit hits and energy. Never teleport the root.
2. Add permissioned reference motion, starts from physical falls, face-up cases, slopes and obstruction. Hold out combinations of limb mass, range, strength and impaired-leg asymmetry. Measure rise time, hand load, foot drift, distance walked, falls, blocked clearance and safe abort. A severe injury may justify dragging a leg, crawling or staying down. Never reward cosmetic dragging alone.
3. Use authored navigation or utility AI to request locomotion, approach, fence traversal and recovery. Test a held-out fence height and blocked landing. Preserve authored attack clips and game-controlled animation events, timing and hit decisions. Lower-level control may adapt balance. Keep original animation available.

**Exit.** At least 95% successful rises on 100 nominal starts, zero forced stands through obstacles or root snaps, and no extra falls versus the baseline on paired injury trials. Require a measurable mobility or effort gain in a held-out impairment group. Review real-time and slow-motion comparisons before acceptance.

## P7 — vehicle trials, simulation only

Start with a simulated NPC following a closed course. Compare with authored route tracking and braking. Route planning selects a target corridor. A controller adjusts bounded steering, throttle and brake from local heading, speed, route curvature, slip, wheel availability and simulated range readings. No real vehicle interfaces.

Vary unseen road layouts, surfaces, obstacles, damage, tyre grip, missing wheels, door state, sensor delay, noise and missing readings. Include impossible routes. Score legal progress along the route, clearance, smoothness and controlled stopping. Record collisions, departures, completion, interventions and stopping distance separately. Split by map before training. Guard against shortcuts, stationary reward and invisible sensor information.

**Exit.** At least 95 of 100 nominal routes complete, no increase in collisions versus authored control, and safe fallback on every designated invalid-sensor or uncontrollable test. Compare damage groups independently. Only then propose an optional in-game autopilot upgrade for Z-Night with manual override, server ownership checks, safe deceleration and save/rejoin proof. No live game change in this plan.

## P8 — portability and production decision

Qualify a small frozen policy on Android ARM64 and browser builds individually. Compare the same vectors, save, fallback and actual routes on a physical phone, Firefox and Chromium. Flag unsupported operators and devices at export. Keep Linux as the authoring host. Exercise one unrelated user-defined task to detect assumptions about humanoids or wheels.

**Exit.** A clean offline installation, documented target matrix, resource and rights audit, reproducibility record, operator review of visual behaviour and explicit distribution decision. A failed platform stays unqualified. Scaling, hosted services and large model training require new evidence and approval.
