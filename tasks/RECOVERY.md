# Supported recovery on a heavier sole

First character experiment, based on Studio 82d02a7. The original experiment used the development SDK `a38e0cfb` with the stock lab from `1c47bf31`. To repeat it on 2.6, use a fresh output area and set `J` to the matching Judas source containing `tests/recovery_lab` and `projects/animation_studio`. These authoring inputs are separate from the installed SDK. Use `B` for all executable tools. Run from the Studio root in a desktop session. Python 3, the lab's Python prerequisites including NumPy, and FFmpeg with drawtext and x264 are needed for validation and video. Keep the generated stock assets local. No model runtime or plugin is needed to play.

```bash
J="$(realpath ../Project-Judas)"
B="$HOME/.local/share/Judas/SDKs/2.6.0-alpha.1"
mkdir -p out
python3 -B tasks/recovery.py "$J" "$B" p6fit1
for mode in compare injury qualify; do
  python3 -B tasks/recovery_checks.py "$J" "$B" out/p6fit1/policy.json "$mode"
done
python3 -B tasks/recovery_report.py out/p6fit1 --raw --clips
bash tasks/recovery_launch.sh "$B" out/p6-compare
"$B/judas_editor" out/p6-injury/lab/lab.judasproj
```

Press Play without holding movement buttons. For a quick replay use the checked-in evidence/p6/policy.json instead of retraining in the checks command. Each output directory must be new. The generated lab lists only its existing studio scene for export because the source template includes an absent rotated scene. Use Python with assertions enabled. Run `python3 -B tasks/recovery_report.py evidence/p6` to refit from records without launching the game.

## Decision and split

One discrete effort decision per rise. Seeds 43, 109 and 211 each contribute three initial conditions × three mass contexts × four actions. Each action runs in a fresh player at 60 fixed steps per simulated second. Minimize average observed cost per context across all actions. All three independent fits chose the same table. No neural network, full motion synthesis or continuous adaptation. Stock poses, gravity, joint constraints, support checks, passive release and character handover remain authored.

At tick 76 check pivot speed, gravity, lateral centre of mass, joint error and both sole masses. On bilateral palm load before tick 110, set ankle effort for stock or hip effort for either heavier side to 55%. Restore on foot load from tick 150 or at 170. Live falls and face-up starts bypass the intervention. An earlier broad reduction produced 661 mm drift and failed on the heavy rig. The rejected pilot record uses a fractional reduction, separate from the final action IDs.

Success requires a sustained supported stand, loaded hands and feet, continuous pivot steps under 60 mm, grounded travel over 0.6 m and no release. See recovery.py for exact windows and cost. Effort integrates squared solved joint torque over the active drive period. Drift sums horizontal travel across both loaded soles after tick 200. This misses early sliding. Saturated drives and angular tracking error are proxies. Actual joint-limit strikes, individual joint velocities and physical energy remain unmeasured.

## Frozen evaluation

* Stock 1.35 kg versus Sole A 2.70 kg changes only that mass. The two uninstrumented runs matched 1,201 pivot, support, rise and motor rows each with their instrumented controls. At 2.70 kg the learned variant averaged 248/254 N on palms and 763 N combined on feet in the measured windows. Both walked 1.02 m from a tick 300 handover. Effort fell 5.64%.
* Seeds 20000–20099 passed 100/100 with distinct initial vertical offsets up to 12 mm. This covers a narrow pose family. Seeds 30000–30011 gave 24 paired unseen mass and clearance trials across both sides. Both variants passed 24/24. Effort fell in every pair, 4.88% overall. Drift increased from 55.3 to 57.0 mm and mean peak angular error rose from 0.357 to 0.421 rad.
* Eight additional matched arm impairment pairs. At 8% both variants released passively at tick 64 in all four. At 50% the authored rig recovered 3/4 and the learned rig 4/4. The injury video highlights the single differing outcome, 2.78 kg A. At 2.46 kg A, drift worsened from 29 to 92 mm. Keep this negative case. Avoid comparing pooled effort over unequal abort durations.
* All 278 raw logs rescored. The 2.70 kg and injury captures matched their recorded trajectory hashes. The original blocked, supine, fall, slope and flat checks passed with the policy installed. Blocked release was at tick 75. Automated Editor Play reached the motor and a relocated native export matched the learned 2.70 kg script output on GL and Vulkan. No frame-rate claim. Reviewed sampled frames of normal and 3× slow footage, continuous human acceptance pending.

Next measure earlier slip, joint limits and angular velocity, then test constrained residuals on fresh holdouts. Reference clips, wider impairment and pose combinations, learned recovery from falls, leg adaptation, navigation, traversal and authored event integration remain open. Keep the authored default.

## P6b — loaded foot drift and range checks

Use the same SDK and original generated lab as above. The first controller stays reproducible. The revised example is generated separately by recovery_game.py.

```bash
python3 -B tasks/recovery_validation.py
# Fresh ignored output folders, same J and B as above
for test in limits gate clearance falls gather game; do
    python3 -B "tasks/recovery_${test}.py" "$J" "$B" || exit 1
done
bash tasks/recovery_launch.sh "$B" out/p6-guard
python3 -B tasks/recovery_validation.py --raw
"$B/judas_editor" out/p6-guard/lab/lab.judasproj
```

The small checked-in records under evidence/p6b support offline refitting. The raw option also checks the 66 original player traces, six knee observations and two native exports. The editor and package exercise the 2.46 kg case. Other variations use SDK player launches. Press Play without input. The injured rig now uses the original tuck in this case. No engine or default game change.

### Decision

In the 2.46 kg A sole and half-strength A shoulder and elbow case, 60 mm of loaded travel occurred in the last 39 ticks of the active rise, long after normal hip effort resumed. A doubled-mass cutoff lost two successful recoveries in the calibration sweep. We also rejected changing all hip weights, the ankle balance gains or the release tick alone. See rejected.txt for exploratory trials (weight, gain index and tick respectively). Gain pairs in order were (1,.31), (1,.7), (2.5,.31), (3.5,1), (5,1.5), (.5,.15). The host correctly refused zero gains.

Reclassify all 14 previous A-side comparisons as calibration data. Use the largest joint tracking error at tick 76, before trimming. Split midway between the largest error with authored success and the smallest one where only the hip intervention succeeded. Retain the previous action above the split. Use the authored tuck below it. The guard is deliberately limited to the stock half-strength A arm with the same-side heavier foot. No claim about other strengths, axes or rigs. For this fixed rig region 1 is the left shoulder. Reject a changed lab source by its digest.

The 2.46 kg replay went from 92.3 to 29.3 mm. At 2.78 kg the improved walking trajectory remained identical. On 20 fresh paired starts (seeds 90002–90021) both learned variants walked 18 times and the original walked eight. The remaining two released passively. On the eight common successes, drift was 44.8 / 85.8 / 48.3 mm for original / P6.1 / revised. Across all 18 learned successes drift fell from 86.5 to 69.8 mm. These are loaded foot-centre travel after tick 200, including rolling. Small clearance and mass changes on one rig do not establish population safety.

### Range and actual falls

Stock joints are unlimited balls. The independent probe substitutes a single X hinge at ShinA with identity constraint frames. It measures relative angular speed and the signed angle of parent Y projected onto child Y/Z once per fixed update. Boundary counts are samples, not solver impulses. At +1.8 rad the original and learned trials overshot by up to 0.0122 and 0.0179 rad and released at tick 351. The build-time clearance check requires the lab's measured tuck envelope with margin (−0.01 through 2.55 rad). It uses the original passive release at tick 75 when authored limits exclude that range. Both restricted A and B controls released with zero drive torque. The wide A hinge walked. This conservative test applies only to the lab's generated identity frames. It cannot handle a changed joint range after generation.

The same −60 forward fall settled at tick 85 in all ten trials. Five gathering durations and five relative arm/core ramps all ended passive. The 75-tick ramp stalled to tick 351. The others released at 53. At tick 49 the stock second palm centre was 0.311 m above ground while the first was 0.032 m high. No tuck intervention ran. Preserve the unbalanced press guard. The next experiment needs a supported hand-placement target before the press, then fresh impulse holdouts. Learned live-fall success, reference motion, impaired-leg control, navigation and traversal remain open.

## P6c — hand placement after a live fall

Use the same SDK and stock lab revision as P6.1. Start without existing p6-elbow, p6-reach or p6-flex folders (the scripts create them and refuse to replace previous runs). Run serially. Close the generated project before trials because the harness temporarily edits that generated scene and script.

```bash
for task in press reach demo holdout load flex wide; do
    python3 -B "tasks/recovery_${task}.py" "$J" "$B" || exit 1
done
python3 -B tasks/recovery_verify.py --raw
"$B/judas_editor" out/p6-reach/lab-fall/lab.judasproj
```

Press Play, then E for a forward hit. For the precise test strike use the exported launcher from out/p6-reach/portable with JUDAS_TEST_SCRIPT pointing to the absolute path of out/p6-reach/kick60/route. Run without that variable for manual input. The automated editor test adds a tick-20 trigger to the generated script temporarily. The exported game uses the normal action. The editor automation stops shortly after motor handover. Full walking checks use the standalone game. For compact records alone, run python3 -B tasks/recovery_verify.py.

### Selection and evidence

The original forward landing settled at tick 85. The second palm centre was 311 mm above the ground at rise tick 49. Tested six opening elbow offsets on that landing, leaving the hit and settle code intact. The 120 degree trial failed the 60 mm pivot-step check at 62.4 mm. The 30 degree trial was the smallest successful magnitude with both palms above 100 N on average over rise ticks 51–65. Its opening target tapers to 12 degrees at tick 30 and zero at tick 50. Inverse local rotation at the wrist preserves the hand orientation target. This is a bounded pose search plus an authored selector. The earlier tuck policy does not run here.

At a supported prone landing, project each shoulder-relative elbow quaternion onto the lab's local X axis. Use the sign of x times w to select the original clip or adjust A, B or both. This requires the stock rig conventions and generated clips. Do not assume the same sign for arbitrary imported skeletons. The measured trajectory through the landing was identical within each paired replay. Drives still own the rise, with the stock unbalanced press, obstruction and grounded handover checks.

* On the calibration hit, ReachB produced 263 and 225 N mean palm loads, 0.022 mm initial activation movement, 19.6 mm maximum pivot step and 1.02 m supported travel. Both relocated GL and Vulkan runs matched. Original release was at tick 53.
* Four comparison impacts gave two walks and two passive outcomes for each controller. Six additional unseen impulses gave five walks each. The backward control walked and the chest and side controls remained passive.
* Eight asymmetric mass trials at 1.7, 2.1, 2.5 and 2.9 kg on either side gave zero authored walks and one adaptive walk (1.7 kg A). The broader symmetric 90 degree alternative also walked with 1.7 kg B, but had zero palm load in the early scoring window there. Keep this as an experiment. Both larger-mass tests and missing bilateral support still need work.
* Local wide1.mp4 and wide3.mp4 use the same wider camera on both sides to retain the head during the walk. Reviewed sampled frames. No human acceptance or full motion quality claim.

The next question is whether a feedback-controlled hand approach can restore bilateral loading on the failed heavier landings before raising the chest. Keep the release and support criteria unchanged.
