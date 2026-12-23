# P8 results • local test, hold distribution

The frozen search43-v1 policy plus authored return passed the automated fixture on each target below. Results and package hashes are in [the record](../evidence/p8/targets.json). Every launch checked 1,024 controls. Every first run checked 201 decisions. Maximum observed absolute error against the Linux trajectory was zero at logged precision. The save request occurs at tick 45. Completion varies with asynchronous service timing.

| Target | Cold restore tick | Remaining decisions | Scope |
|---|---:|---:|---|
| Linux x86-64 reference | 50 | 184 | Fresh desktop processes, GL, scripted |
| Firefox 157.0 | 45 | 186 | Linux WebGL2, persistent profile reopened |
| Chromium 156.0.8078.4 | 45 | 186 | Linux WebGL2, persistent profile reopened |
| Galaxy S26 Ultra SM-S948B | 45 | 186 | Physical Android 17 API 37 ARM64, two cold launches |

The two browser packages are the same localhost-served bytes. Each browser retained its own storage. The captures show the axis, target and marker before and after browser restart. Chromium's first process failed before launch on a long temporary socket path. Use a short guarded TMPDIR. Its optional favicon request returned 404. All 25 package files passed hash verification. Tested normal Play in both. On Android the package receipt, v2/v3 signing and 16 KiB alignment passed. The phone run used filtered app telemetry and two distinct cold process IDs. No phone screenshot or human phone visual acceptance. No cross-platform save interchange, other devices, Safari, mobile browsers, broad GPU support, continuous performance or production-signing claim.

The [offline record](../evidence/p8/offline.txt) covers ABI 4 Drop and ABI 5 worker cancellation on the installed Linux SDK at a38e0cfb28c395f0b3e2c5e9a7e44f0c73e8f9ef. Desktop and platform game builds used clean Judas 1c47bf313bd870178ab07b8747e818a88bec1c30. Mismatched earlier desktop tools were refused and rebuilt. No changes to engine source. Synthetic [stage curtain](curtain.json) trials hit 60/60 cues across 20 resets versus 1/60 unpowered, including a deterministic repeat. This uses the existing axis runner with a new authored cue schedule, not general scene import.

The APK occupies 66,803,778 bytes and the web directory 102,101,162 bytes including gzip variants. The latter includes a full engine, so a 16-byte gain pair does not imply a tiny download. Local Judas scratch including toolchain caches was about 4,000 MiB. The guard passed with 20,077,604,864 bytes in build and 7,629,422,592 bytes in .cache. Studio out was about 3,754 MiB. Recheck space before another campaign. No CUDA, ML packages or external datasets. No new throughput or peak device RAM measurement. The development APK declares Internet and Vibrate. Review necessity before release.

**Still open** — operator review of P6 real-time and slow-motion clips, P7 handling and P8 visual behaviour. P6 prepared starts passed 100 vertical offsets of one pose but only 6 of 12 fresh asymmetric falls walked with feedback. P7 finished all 100 held-out ellipses but median steering change nearly doubled and braking travel rose from 3.33 to 4.96 m. Keep these separate from the lane results. See the [proposed next tests and rights review](README.md). Studio now uses [Apache-2.0](../docs/LICENSING.md). These prior test binaries have no project release sign-off.
