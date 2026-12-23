# P8 · portable policy qualification

**Binary distribution is on hold.** [Apache-2.0 applies to Studio](../docs/LICENSING.md). Operator review and binary packaging remain open. This proof covers one two-gain policy on named builds.

## What the test exercises

The synthetic lane starts from P4's seed 30001. The stage in fixture/ contains only a scene, a project and a script identifier. The exporter embeds the exact locked P2 search43 gains. The simulation uses current body state, applies bounded velocity increments in a 60 Hz fixed update, makes a decision every third tick, requests a full save after tick 44 and deliberately switches to an authored return controller at tick 300. A fresh process requests the slot list and waits for the service before deciding whether to load. The original prototype queried the unrefreshed list and restarted from zero with a valid save present.

The return controller exercises an explicit fallback transition. A missing or altered policy at build time rejects export. No model loader, network dependency, neural operators or runtime code generation. The target allowlist is a schema check. Browser support still requires the normal Judas loader capability checks, Android requires an ARM64 API 26+ target and neither check certifies an untested device.

The verifier checks all 1,024 vector results in each launch against independent scalar arithmetic to 1e-10. It checks all 201 uninterrupted samples and every remaining decision after reload against Linux to 1e-4. Disk commits are asynchronous so compare by restored tick, never wall clock or an assumed tick 45. Require both terminal errors below 1 mm. The intentionally short trace stops at tick 600. No real-time performance claim.

## Reproduction

Use a verified Linux SDK for the offline editor proof. Run from Studio with a fresh work directory, isolated user data, the normal storage guards and a local X11 session. Do not disable Python assertions. The two offline builds use only the installed compiler, Python standard library, packaged SDK and Studio sources in a network-isolated bubblewrap namespace. The editor smoke runs afterwards on the host desktop. This is a clean local build and load, not a prebuilt installer or a test of a blank OS.

```sh
bash portability/offline.sh "$SDK" out/offline-fresh
bash portability/worker.sh "$SDK" out/worker-fresh
python3 -B portability/curtain.py "$SDK"
python3 -B portability/emit.py linux-x86_64 portability/policy.json out/lane-fresh
```

For target qualification set S to the absolute Studio root and P to a fresh guarded build subdirectory in Judas. Use the exact engine revision from the receipts with matching Release judas and judas_export, the installed host ICU 76.1 tools, Emscripten and Android prerequisites from Judas docs. These are source toolchains on Linux. The SDK alone does not cross-compile. Build serially with tools/workspace_storage.py run. Emit the same game into "$P/game3" and compare all target profiles with controls.py. Only the four target strings listed in emit.py are accepted.

* Launch judas on game3/Lane.judasproj twice with one isolated XDG_DATA_HOME and a JUDAS_TEST_SCRIPT containing FRAMES 1800 and FRAME_SECONDS 0.016666667. Save stdout as ref-first.log and ref-reload.log. Run `python3 -B "$S/portability/controls.py" "$P"`.
* Use tools/build_browser.py with explicit -ExpBrowserSupport=1, output "$P/web" and a fresh build cache. Export S, P and PLAYWRIGHT_MODULE. The local browser.sh pins the installed Playwright browser paths. Adapt those paths to a reviewed local installation. The browser harness starts the packaged localhost server, launches from Play, closes the persistent context and reopens it on the same origin. No remote pages.
* Use tools/build_android.py with arm64-v8a, Experimental, a local development key, landscape and id org.projectjudas.studiolane. Verify the APK, receipt, signature and alignment. Use a fresh test install only. With adb on PATH run `bash "$S/portability/phone.sh" SERIAL "$P/phone"`. Only the test app is stopped. Do not clear device data. Keep the phone unlocked and the test in the foreground.
* The verifier accepts three files in order, the Linux reference and the target first and reload logs. Check for the terminal JSON result. An attempted build, a screenshot or the presence of a report filename alone cannot pass a platform.

## Resource and rights review

* The portable state is two learned doubles (16 bytes of parameter data) plus a version label, command and tick. The checkpoint JSON also contains historical metrics. No external inference library, Python runtime or trainer is installed in the game. Probe logging and the 32 by 32 test input grid are qualification instrumentation. No claim of allocation-free inference, battery endurance, cold-start budget or phone GPU performance. The earlier desktop P4 timings are historical only.
* Build one target at a time. Keep P8 target outputs under the Judas guard and Studio runs under the separate Studio guard. The phone and browser profiles are local test data. Keep signing keys, device IDs, pairing secrets, profiles and unrelated logs out of Git. Check hashes and recorded sizes before reusing anything.
* Original Studio code and synthetic policy examples are covered by Apache-2.0 to the extent rights exist. The frozen inputs are synthetic, created in the P2 experiment, with no downloaded datasets, real vehicle recordings, performers or external pretrained model. The fixture is generated from the Studio P4 lane. P6 animations and P7 Workshop assets are absent from this game. Their rights require separate review if distributed.
* Judas has its own MIT notice and bundled dependencies. Preserve the exact engine licence and third_party/RUNTIME_NOTICES.txt. Inventory generated native code, fonts, ICU data, SDL, Android runtime libraries, browser glue and applicable toolchain redistribution terms per package before any distribution. Local compiler, Playwright, browser and SDK installations are tools, not items proposed for redistribution. No blanket compatibility or rights clearance. A named reviewer, scope and notice delivery remain necessary for project release sign-off.

## Improvements after qualification

1. Freeze the current paired P6 inputs and report passive outcomes separately. Add fresh off-axis hits, contact geometry, timing, friction and asymmetric sole mass combinations held out by whole motion family. Compare bilateral load before lift, unsupported rises, head clearance, joint limits, foot drift, energy and successful handover. Keep a safe abort preferable to an unsupported stand. Review real time and one-third speed before accepting motion.
2. For P7, keep the same driver and compare anticipatory speed planning and brake distance under delay against the reference. Prioritise zero collisions, the existing refusal gate and a stop-distance ceiling per surface before lap time. Penalise steering rate and jerk. Use fresh reverse-direction, S-bend and variable-grip layouts and keep the earlier 100 ellipses as regressions.
3. Only after those checks expand the straight P6 fence route to unseen approach directions, varying step heights and recovery-to-turn transitions. Retain authored fallback and manual override. No game integration in this phase.
