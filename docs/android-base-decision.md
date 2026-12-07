# Wayne Android-base decision: select Android 15 / hybris-22.2

Status: **selected engineering candidate; not a qualified BSP or build recipe**.
This verdict supersedes the historical A13 selection and upstream-tree ceiling
below. Decision baseline: `fb34f20` (installed-vendor per-blob evidence).

## Current A15 / hybris-22.2 verdict (2026-12-06)

Select **Android 15 / `hybris-22.2` / `lineage-22.2`**, with the observed
**4.19.325** kernel source candidate. This is a reversible source decision,
not runtime qualification: both offline audits must retain `lock_valid=true`,
`ready=false`, and rootfs qualification stays blocked.

### Installed vendor: the evidence, not the old upstream label

The authoritative record is
[`bsp/evidence/vendor-installed-identity.json`](../bsp/evidence/vendor-installed-identity.json).
The actual installed partition was captured as `vendorUP.zip`, SHA256
`6841ac72130b14e4380fa7df4cc9eebf590920804fe84d0f7067937664cb0039`,
reconstructed to `vendor.img` on the owner's PC, then read cleanly via ext4
`debugfs`. Its own `/build.prop` declares:

- `ro.vendor.build.version.sdk=35`, release `15`;
- fingerprint `Xiaomi/miku_wayne/wayne:15/AP4A.250205.002/177:user/release-keys`;
- `ro.product.first_api_level=27`, `ro.board.api_level=202404`,
  `ro.board.platform=sdm660`, vendor security patch `2018-11-01`.

The old patch date does **not** establish that the whole set is legacy. The
clean per-blob `android_note` audit covers all **59 HAL ELFs** (33 lib64, 26 lib):

| Android note API | Count |
|---|---:|
| 28 | 3 |
| 29 | 5 |
| 30 | 9 |
| 33 | 1 |
| 35 | 40 |
| No Android note (unknown) | 1 |

Distinct numeric APIs are `{28,29,30,33,35}`; **40/58 known notes are API 35**.
The hybris-critical API-35 set is: `hwcomposer.sdm660.so` (both architectures),
`gralloc.sdm660.so` and `gralloc.default.so` (both architectures),
`audio.primary.sdm660.so` (both architectures), `audio.primary.default.so`,
`audio.bluetooth.default.so`, `android.hardware.graphics.mapper@3.0-impl-qti-display.so`,
`android.hardware.graphics.mapper@4.0-impl-qti-display.so`,
`android.hardware.camera.provider@2.4-impl.so`, `android.hardware.audio@6.0-impl.so`,
`android.hardware.audio.effect@6.0-impl.so`, `android.hardware.soundtrigger@2.3-impl.so`,
`android.hardware.sensors@1.0-impl.so`, `android.hardware.gnss@2.1-impl-qti.so`,
and health 2.1 (`android.hardware.health@2.0-impl-2.1.so`).
Notable lower APIs: `camera.sdm660.so=33`, `vulkan.adreno.so=30`, and
IR/fingerprint/keymaster at 28–29. Verdict: **mixed-generation, predominantly
Android-15-targeted**, not a wholly legacy vendor relabelled A15.

This installed **miku A15 vendor is not the xiaoleGun upstream vendor tree**.
The older `xiaoleGun/android_vendor_xiaomi_wayne-4.19` sample covered 20 blobs
and topped out at API 31. That bounded observation remains valid for that tree,
but its use as a proxy for this handset's vendor is superseded. The append-only
`vendor_a13_evidence` appendix and historical A10 evidence are unchanged.
The installed record still contains old `what_remains_unqualified` entries
about clean reads/notes; those entries are superseded by its later clean-read
and per-blob sections, not treated as current missing observations here.

### Ceiling principle and limits

**The achievable droid-hal ceiling is bounded by the vendor's actual blob
API/ABI, not by which upstream Lineage trees exist.** libhybris loads vendor
blobs against the Android **headers** hybris is built with. An A17 GSI instead
uses Android SYSTEM's HAL/VINTF bridging; its boot does not establish an A17
libhybris ABI. `hybris-22.2` / A15 matches the API-35 critical blobs as a
candidate. **`hybris-23.2+` / A16–A17 remains STRETCH-TO-TEST**, not assumed
compatible and not ruled out solely by missing upstream wayne branches.
Android notes are editable build-target metadata, not pristine provenance or
an ABI/linker-namespace/dependency/runtime test. Older retained blobs still
need qualification, as do mixed-bitness dependencies and the exact kernel ABI.

### Verified upstream pins and coherent A15 source selection

Fresh `git ls-remote` observations resolved `hybris-22.2` and the relevant
`lineage-22.2` branches. Actual immutable raw bytes and their SHA256 are retained
in [`android15-source-observations.json`](../bsp/evidence/android15-source-observations.json):

- [android `default.xml`](https://raw.githubusercontent.com/mer-hybris/android/4a43daf7abbd3913efb45b8b8772f8549d074f25/default.xml), commit `4a43daf7abbd3913efb45b8b8772f8549d074f25`, SHA256 `bf38234a836c8922d7de75d8b12927e90cc5ec2c0e57631a197a4be7753a9d4b`.
- [android `snippets/lineage.xml`](https://raw.githubusercontent.com/mer-hybris/android/4a43daf7abbd3913efb45b8b8772f8549d074f25/snippets/lineage.xml), commit `4a43daf7abbd3913efb45b8b8772f8549d074f25`, SHA256 `8baa5952994dbe68114f4d1a030f418f5c90073ffbb57559d986e3044c395764`.
- [android_kernel_xiaomi_sdm660 `Makefile`](https://raw.githubusercontent.com/lineageos-sdm660/android_kernel_xiaomi_sdm660/0eaf76b319b586a7974036cbcdd1c1e8f35364bd/Makefile), commit `0eaf76b319b586a7974036cbcdd1c1e8f35364bd`, SHA256 `48d029cb15487fae7aa0fba7edf74c17efa7166d4d9ef3d5dd417bfb1028bf06`.
- [android_device_xiaomi_wayne `BoardConfig.mk`](https://raw.githubusercontent.com/lineageos-sdm660/android_device_xiaomi_wayne/3aa96d1e1a5f3c12fdbda93b653d2e30159966e1/BoardConfig.mk), commit `3aa96d1e1a5f3c12fdbda93b653d2e30159966e1`, SHA256 `31e1449d305a8a32afb4c627d1c646181efb21e50df1b539cc5de46030928664`.
- [proprietary_vendor_xiaomi_wayne `wayne-vendor.mk`](https://raw.githubusercontent.com/lineageos-sdm660/proprietary_vendor_xiaomi_wayne/d31c6f6243085d0fea6947d10f1d178ced2d2512/wayne-vendor.mk), commit `d31c6f6243085d0fea6947d10f1d178ced2d2512`, SHA256 `537cc38dcac10be564c931136c6cc121baf3f390c5f3aa2eaa82a279f99ed0d0`.
- [android_device_xiaomi_sdm660-common `BoardConfigCommon.mk`](https://raw.githubusercontent.com/lineageos-sdm660/android_device_xiaomi_sdm660-common/a1be222f513e198aa7603ab09071a1152fbfb6ae/BoardConfigCommon.mk), commit `a1be222f513e198aa7603ab09071a1152fbfb6ae`, SHA256 `e4fe1e5d55a421553f0c074d2afbb77b798c6a3a8418b409c58a3621f21c712f`.
- [android_kernel_xiaomi_sdm660 `arch/arm64/configs/vendor/sdm660-perf_defconfig`](https://raw.githubusercontent.com/lineageos-sdm660/android_kernel_xiaomi_sdm660/0eaf76b319b586a7974036cbcdd1c1e8f35364bd/arch/arm64/configs/vendor/sdm660-perf_defconfig), commit `0eaf76b319b586a7974036cbcdd1c1e8f35364bd`, SHA256 `75449d0d705b2c6e0e54066d2dac249deb5c8993572f511dccff54f7983c5e54`.
- [android_kernel_xiaomi_sdm660 `arch/arm64/configs/vendor/xiaomi/sdm660.config`](https://raw.githubusercontent.com/lineageos-sdm660/android_kernel_xiaomi_sdm660/0eaf76b319b586a7974036cbcdd1c1e8f35364bd/arch/arm64/configs/vendor/xiaomi/sdm660.config), commit `0eaf76b319b586a7974036cbcdd1c1e8f35364bd`, SHA256 `f3681171ff962ecbde9d62158811ba7b3f4ec1ffb00da674388f4cb1e08b70e1`.

The base's fetched `default.xml` selects `refs/heads/lineage-22.2`,
`android-15.0.0_r32`, and `hybris-patches` `hybris-22.2`. The fetched kernel
Makefile actually reads `VERSION=4`, `PATCHLEVEL=19`, `SUBLEVEL=325`.
The observed common BoardConfig selects `vendor/sdm660-perf_defconfig` plus
`vendor/xiaomi/sdm660.config`; both exact files are probed. This matches the
captured kernel's **version**, not necessarily its source/config/DTB/modules.

The source-lock auditor compares `lane.kernel_version` with the selected
kernel source's `observed_kernel_version`. Therefore the kernel repository,
commit, manifest project and probes were migrated together to the real
`lineageos-sdm660` 4.19.325 candidate: the old donor's 4.4.247 observation was
**not relabelled**. Old A13 base and donor-kernel source records/probes are
retained verbatim in `historical_android13_selection`; `historical_base_evidence`
is unchanged. New active A15 base/kernel probes are appended after unaffected
probes. Canonical A15→22.2 acceptance retains branch/kernel mismatch rejection.

**Settled vendor binding:** droid-hal selects the **lineageos-sdm660
lineage-22.2 device+vendor tree**, not an import of the installed miku partition.
The installed miku vendor is feasibility evidence, not proof that the selected
upstream blobs match its bytes or ABI. The real vendor coordinate is
`proprietary_vendor_xiaomi_wayne`, not `android_vendor_xiaomi_wayne`.

`manifests/wayne.xml` and the source lock now select the verified A15
lineage-22.2 device, common, vendor and kernel trees coherently; they were
previously a mixed A10/A15 overlay. `rpm/dhd` now selects upstream
`mer-hybris/droid-hal-device@775f6c05123ca7e58422df1fcfd51943eb56920f`, with
explicit Android-15 packaging/header handling. The already-correct droidmedia
pin `f045c162b469a7a3b052023b11f8a37ea54d9e93` is retained: PR #133 merged
Android 15/16 support upstream and the android15 branch was deleted. Its
`services.h` and `audiopolicy.h` dispatch Android 15 to `*_15_0_0.h`.
Read-only repository/commit/branch checks and actual raw-byte probe hashes are
recorded in [manifest selection evidence](../bsp/evidence/android15-manifest-selection.json).
Old donor source/probe records are preserved under `historical_android10_overlay`;
installed-vendor, A13 and historical-base evidence are unchanged.

**Closure is still NOT materialized: no `repo sync` was run.** The next closure
step is a separately authorized real `repo sync` and `repo manifest -r`, not more
project-by-project HTTP enumeration. The older manifest-closure inventory is a
historical HTTP observation, not the current overlay or sync proof. Remaining
hybris-patch/sepolicy/helper integration, staged extraction repair, packaging,
provenance and ABI qualification remain open. **DO NOT sync/build** without a
separately reviewed materialization plan; these pins are not build-ready or
ABI-qualified. `lock_valid=true`, `ready=false` remain mandatory.
`vendor_android_version` and the qualified firmware digest remain null: source
selection is not a qualified vendor/firmware/kernel tuple.

### Config integration and remaining gates

The existing offline task-profile stager is retained for the hybris-22 candidate:
a real `task_profiles.json` copy plus `/etc/task_profiles` directory symlink,
packaged exactly once, never copied in a runtime `%post` or into host `/etc`.
Stage from the reviewed **A15** system tree, not an A13 payload or GSI label.
The live unofficial [HADK-Hot](https://sailfishos.wiki/books/hardware/page/hadk-hot)
still places the copy/symlink and `libui_compat_layer` guidance under hybris-20
WIP, not an independently verified hybris-22-specific procedure. Retaining that
build-time scaffold is the safe reversible choice; A15 libprocessgroup and
libui integration must be reviewed/tested, not claimed complete. The pinned
config helper previously accepted only `8|9|10`. It is now pinned to
`9dbdf14a36c784df1e0a2c4bba09b5bfe4768d75`, whose retained whitelist is
`8|9|10|11|13|14|15|16`; **15 is accepted**, but RPM/runtime qualification remains
a prerequisite. See [config prerequisites](wayne-android13-config.md) (legacy URL)
and [the staged extraction delegation repair](../bsp/vendor-provenance-a15.md).

Full resolved manifest closure, qualified vendor/firmware/kernel tuple,
Android headers/Bionic/APEX/namespaces/HAL interfaces, signed adaptation RPMs,
SDK/rootfs inputs, mount/encryption/rescue and handset runtime all remain gates.
A-only partition identities are unchanged. No push, CI dispatch, Android build,
phone access or host `/etc` change is authorized or performed by this re-pin.

### Local verification of the coherent overlay correction

The bounded overlay correction passed **173 tests + 54 subtests**; both offline
audits exit **2**, with `lock_valid=true`, `ready=false`, `network=none`.
The only auditor schema change requires the previously unlocked Wayne vendor
source and its immutable probe; no qualification gate was relaxed. Legacy shell
recipe tests use preserved donor fixtures. A separate selected-A15 regression
confirms the unreviewed Python chain is not accepted as that legacy recipe.
`manifest-closure`, `kernel-abi`, `vendor-tuple`, `firmware-tuple`,
`extraction-helper` and `provenance-packet` remain blockers. No sync, build, CI,
push or phone access was performed.

### Earlier local verification of the A15 base re-pin (historical)

The baseline suite passed **148 tests + 54 subtests**. After the re-pin, the full
suite passed **150 tests + 54 subtests**. The new canonical-lane regression first
failed because A15 was absent from the map; migrated selection/config checks
failed on A13 before the re-pin. The vendor-audit wording regression caught
its stale A13/4.4 messages before they were made selected-lane-derived.
Both offline audits exit **2** (expected qualification blockers), with
**`lock_valid=true`, `ready=false`, `network=none`**. No qualification blocker
was cleared merely to select A15; source preflight and recipe/packet integrity
remain unverified. These are host-source/test results, not an Android/RPM build
or device test.

## Historical A13 decision and research (superseded, retained for provenance)

**Everything below records the earlier decision, its old lock/audit state and
verification counts; it is not the current lane or audit verdict.** In
particular the old "only A13 matches installed vendor" and tree-existence
ceiling conclusions are superseded by the clean installed-image evidence above.

### Earlier Android 13 / hybris-20.0 decision

Status: **selected engineering candidate, not a qualified BSP or build recipe**.
Decision baseline: `11691b081c70adbdf777fe2a6570c8db69ec3f8d`.

## Decision and corrected device identity

Select **Android 13 / `hybris-20.0`** for the next adaptation-source qualification.
Retire Android 10 / `hybris-17.1` as the selected lane; retain its immutable
source/probe evidence as reference material. Android 11 / `hybris-18.1` is a
conditional fallback, not an automatic downgrade if A13 needs work.

Ahmad, the handset owner, corrected the premise: **the installed vendor is
Android 13; the current system is an Android 17 GSI; the captured kernel is
4.19.325**. The GSI replaces system, not vendor. These are operator-supplied
identities, not newly captured property/image/checksum evidence from this task.
An Android 17 system boot does not turn the vendor into A17 or qualify a newer
hybris stack; nor does it prove that all HALs work with Sailfish. No phone was
accessed or changed for this decision. Vendor binary dependencies, VNDK/API,
VINTF, firmware and exact kernel artifact/source identity remain unqualified.

This supersedes the *base-selection assumption* behind the old Android-10
reference lock. It does not supersede actual byte/hash evidence. Sailfish
release, host Android BSP and Waydroid container images remain independently
versioned; this is not a change to the Sailfish release or Waydroid image lock.

## Per-criterion comparison

Verdicts distinguish a better starting point from demonstrated compatibility.

| Criterion | A10 / hybris-17.1 | A13 / hybris-20.0 | A11 / hybris-18.1 fallback | Verdict |
|---|---|---|---|---|
| Actual vendor generation | Does not match the reported A13 vendor. Old donor blobs are not a replacement for this phone's tuple. | Matches the reported generation; exact blob/API compatibility still needs evidence. | Also older than the reported vendor; no qualified A11 replacement tuple is supplied. | **A13 wins**, as a candidate only. |
| Kernel and device prior art | Lock points at donor 4.4.247, not captured wayne 4.19.325. Shared SDM660 is insufficient ABI evidence. | Wayne-specific `lineage-20.0` tree explicitly targets 4.19 [S2]; associated ROM author reports working Android RIL, camera, GPS, audio and user-visible graphics [S4]. Not proof of this exact kernel/vendor or Sailfish. | Historical wayne 18.1 route exists in the technical plan [S7], but no corresponding qualified 4.19/A11 vendor tuple here. | **A13 wins prior-art fit**; precise kernel/userspace ABI is open. |
| Donor reliability | Mi A2 20210726 release explicitly says **non-booting** and requires lineage-17.1 [S5]. Older working releases cannot validate this candidate. | No completed wayne Sailfish boot is claimed. Better Android precedent, not a working Sailfish baseline. | Community precedent on other Qualcomm devices is not wayne runtime proof. | Reject the claimed A10 shortcut; **none is device-qualified**. |
| Upstream manifest identity | Existing immutable A10 base and probes retained. | Remote branch resolved to `1e982642f81b76b4fb7830baba06d9d8c756454d`; retrieved default selects `lineage-20.0` and hybris patches `hybris-20.0` [S1]. | Remote branch resolved to `7038420aaaef5c162469a632afd44d5fd3b43f7e`; retrieved default selects `lineage-18.1` [S8]. | **A13 can be pinned now**, but no manifest is a full resolved build closure. |
| Sailfish support and integration cost | FAQ documents A10-specific configuration, not guaranteed compatibility with A13 HALs [S6]. | Community HADK-Hot labels hybris-20 WIP: current patches, task profiles and `libui_compat_layer` work remain [S9]. | A real upstream branch, potentially useful for a separately proven BSP/resource fallback. | **A13 costs explicit integration work**; age alone does not justify A10/A11. No universal SFOS-5 Android-base minimum [S7]. |
| Storage / boot topology | Donor static/A/B assumptions must not migrate. | Inspected tree uses non-A/B retrofit dynamic partitions across physical system/vendor/cust, logical system/system_ext/product/vendor, EROFS and ext4 [S2,S3]. Exact installed metadata is not yet established by that tree. | Must establish its own layout; branch choice cannot authorize repartitioning. | **A13 exposes a real mount-design blocker**, not a reason to flash a donor layout. |
| HAL bitness and graphics | Arm64 packaging alone does not justify dropping arm32 dependencies. | Tree explicitly enables arm secondary ABI and 32-bit-only QTI camera, KGSL-era ION/HWC2/mapper configuration [S2]. | Must inspect actual binaries and media-service architecture separately. | **Preserve mixed bitness**; source flags do not prove runtime graphics/camera. |
| Build resources | Older source may be cheaper, but this candidate is not proven booting. | Cold source/output closure, peak disk/RAM/time and packaging boundary are unmeasured [S7]. | Consider only after a measured A13 failure and a proven compatible fallback tuple. | **No measured resource winner**. Do not invent a fit or run a build in this decision task. |
| Provenance / release safety | Reference hashes do not qualify vendor or firmware. | Same requirement: matching vendor, kernel, firmware, HAL RPMs and rescue/handoff evidence. | Same requirement. | **Tie: all remain blocked** from rootfs qualification/release/device tests. |

## The real re-pin and its deliberately limited meaning

`bsp/source-inputs.lock.json` now selects:

```diff
- "android_version": "10",
- "hybris_branch": "hybris-17.1",
+ "android_version": "13",
+ "hybris_branch": "hybris-20.0",

  "role": "base_manifest",
- "commit": "f2ffbb25b3669c957848405688f614a5298f940c",
- "observed_branch": "hybris-17.1",
+ "commit": "1e982642f81b76b4fb7830baba06d9d8c756454d",
+ "observed_branch": "hybris-20.0",
```

Two new immutable base probes were appended, with SHA256 computed from actual
retrieved raw bytes, not from a page rendering:

| File at selected base commit | New cache path | Observed SHA256 |
|---|---|---|
| `default.xml` | `android13/base-default.xml` | `6c1124d513dab5328351bac203de8a74c8377e84e7061fb97731b0ff99a0c6b8` |
| `snippets/lineage.xml` | `android13/base-snippets.xml` | `1f597e8e63115a88ad7303c3b113ba7a1034f5736e5b1fad1b47efa96a3ee9fb` |

All **32 existing probes** remain unchanged and in order; the **19 non-base
source records** remain unchanged. `manifests/wayne.xml`'s base comment now
identifies the A13 pin, labels the remaining projects as retired donor
references, and explicitly says **DO NOT sync/build this mixed overlay**.
There is no actual `repo init` base declaration in that local overlay: the lock
and comment supply the selected upstream base; no new project declaration
pretends to replace the upstream base manifest.

The retained `lane.kernel_version=4.4.247` and `kernel_config=wayne_defconfig`
describe the still-pinned donor source, **not** the captured kernel. They were
not relabelled 4.19.325 without source/artifact evidence. The selected *base* has
changed; the BSP closure has **not** been migrated. `vendor_android_version`
remains null: the owner report motivates selection but is not a qualified vendor
capture. `status=reference-only`, `qualified_for_wayne=false`, and firmware
snapshot null remain intact. No rootfs lock or readiness flag was changed.

### Why the current auditor rejects the lock

`scripts/audit_hal_sources` still hardcodes the retired A10/4.4 contract and
requires every probe for a role to bind its single currently selected commit.
Preserving the historical A10 base probes while selecting A13 therefore produces
**three** `source-lock` findings: one lane mismatch and two historical-probe
binding mismatches. That is an intentional fail-closed migration barrier, not
proof of corrupt upstream bytes. This task does not widen that auditor or hide
its errors. Its early validation failure also means it does **not** enumerate
later BSP blockers for the new selection.

Scoped tests continue exercising the unchanged A10 audit's mutation, cache,
FIFO and packaging checks using an explicit **retired reference fixture**.
Separate current-lock tests require the actual A13 selection to be rejected,
retain both generations' base probes, and keep readiness false. The fixture is
test-only; it is not a build input or an assertion that A10 remains selected.

## Honest blocker set after selection

1. **Audit/schema migration and full source closure.** Distinguish historical
   probe evidence from active probes without deleting it; review lane-specific
   invariants rather than changing `10` to `13` globally. Replace donor
   device/common/vendor/kernel/patch/sepolicy pins with inspected A13/4.19
   inputs and resolve all includes/projects/submodules into `repo manifest -r`.
   The A13 default also includes `snippets/pixel.xml`, not just `lineage.xml`;
   that additional include is not probed/resolved here. The current overlay
   forces A10 hybris-patches and sepolicy despite the A13 base selecting newer
   branches: those pins must not be called compatible merely because immutable.
2. **Actual vendor + firmware + kernel tuple.** Use the vendor-provenance lane
   to bind owner-reported A13 to captured fingerprints, VINTF/API/VNDK, ELF
   dependencies/bitness and image/blob hashes, then exact 4.19.325
   kernel/config/DTB/modules and firmware identities. A17 GSI system libraries
   are not automatically the correct A13 adaptation runtime. No invented ROM
   origin, image SHA or firmware checksum is accepted.
3. **A13-specific userspace integration.** Review/pin current hybris-20 patches;
   apply and verify them before a build. Set `%define android_version_major 13`
   in droid-config, not the version identity wrapper. Review task-profile
   packaging: copy matching `/system/etc/task_profiles.json` to
   `/etc/task_profiles.json` and provide `/etc/task_profiles` pointing at
   `/system/etc/task_profiles`; build `libui_compat_layer` in HABUILD [S9].
   Qualify libhybris Android headers, Bionic/APEX/linker namespaces, init/import
   and SELinux policy/service ownership, matching droidmedia and arm32 media
   dependencies. These are requirements to implement, not fixes performed here.
4. **Mounts, encryption and rescue.** Determine the installed logical-partition
   metadata and filesystem formats; design activation/read-only mounts or a
   reviewed extracted-image strategy. Physical vendor p62 is not proof of a
   mountable static vendor filesystem in a retrofit layout. Preserve authenticated
   rescue across initramfs-to-systemd handoff; establish actual userdata FBE/key
   accessibility. The candidate fstab specifies `fileencryption=ice` [S3]; that
   is not a fresh handset encryption capture. Do not format/repartition to bypass
   the gate.
5. **Packages, SDK and measured feasibility.** Continue the independent SDK and
   version-packaging workers, then review publication/staging pins and build the
   missing device-HAL/config/version/middleware RPM snapshot through the approved
   build path. Host tests are not RPM parsing/building, signed package resolution
   or rootfs composition. Measure a reduced A13 cold-stage resource budget only
   after the source/tooling gates and separate execution authorization.
6. **Runtime qualification.** No Sailfish systemd/SSH handoff, HAL startup,
   display, camera, radio, suspend or VoLTE result is established by this change.
   Rootfs release/package locks and device-test gates remain closed. Historical
   lock `unresolved` wording about Android-10 extraction or old captured system
   versions must be reconciled by the follow-up lane owners, not mistaken for
   current device identity or treated as newly resolved.

**Invariant:** wayne is A-only: **boot=p58, recovery=p59, vendor=p62,
userdata=p64**. Never import Mi A2's boot-p62 map, A/B slot switching,
recovery-as-boot, installer hooks or format policy. No workflow, installer,
phone, CI run, release or remote branch was changed by this decision.

## Fallback and reversal policy

A13 loses its preference only on concrete evidence: an irreconcilable required
HAL/kernel ABI, an unfixable required integration gap, or a measured cold-stage
resource failure under the allowed build model. First investigate the failing
boundary, not the branch number. A11 becomes eligible only with its own pinned,
known-good wayne vendor/kernel/firmware tuple and a reviewed source/mount/service
closure. Do not silently use A13 blobs with A11 Bionic or ask Ahmad to downgrade
his phone for speculative convenience. A10 remains historical research unless an
independently demonstrated suitable tuple overturns its present mismatch.
The base re-pin is a small, reversible git change; reverting it does not change
the phone and does not make the retired donor build-ready.

## Local verification and next orchestrator step

Executed in the isolated `work/wayne-android-base-compare` worktree:

```text
$ /opt/data/cache/scratch/sfos-test-env/bin/python -m pytest -q tests
Baseline: 95 passed, 54 subtests passed in 2.30s
After scoped changes: 98 passed, 54 subtests passed in 2.41s
```

The new selection regression first failed on the unchanged A10 lock (`'10' !=
'13'`), then passed after the actual re-pin. Initial full-suite failures exposed
four A10-current-lock assumptions; those checks now explicitly use the retired
reference fixture instead of weakening the production auditor. New tests cover
current A13 fail-closed behavior separately.

```text
$ /opt/data/cache/scratch/sfos-test-env/bin/python scripts/audit_hal_sources
exit 2
ready=false; source_preflight_passed=false; lock_valid=false
network=none; verified_probes=0
source-lock: reference lane is Android 10 / hybris-17.1 / 4.4.247 / wayne_defconfig; mixed lanes need a new review
source-lock: probe must bind repository, immutable commit, file and SHA256
source-lock: probe must bind repository, immutable commit, file and SHA256
```

These are host test/source-audit results, **not** an Android build, RPM build,
rootfs qualification or handset test.

**Next orchestrator step:** integrate this decision with the independent
vendor-provenance and packaging/SDK results, then assign a bounded **A13/4.19
manifest-and-auditor migration**: active/historical probe model, immutable device
and patch closure, kernel artifact linkage, and explicit unresolved checks. Have
the config owner implement/review `android_version_major 13` and A13 task-profile
packaging. Re-run host tests and the dry-run audits; keep all readiness gates
false. Do not dispatch CI or request a handset experiment merely because the
base selection and host suite passed.

## Evidence coordinates

- **[S1] Selected base:** [default.xml](https://github.com/mer-hybris/android/blob/1e982642f81b76b4fb7830baba06d9d8c756454d/default.xml), [snippets/lineage.xml](https://github.com/mer-hybris/android/blob/1e982642f81b76b4fb7830baba06d9d8c756454d/snippets/lineage.xml). Immutable raw URLs and actual raw SHA256 are in the appended lock probes. Branch tip resolved by `git ls-remote`, not inferred from a version label.
- **[S2] Wayne A13/4.19 candidate:** [BoardConfig.mk](https://github.com/xiaoleGun/android_device_xiaomi_wayne-4.19/blob/b55f09667e1f5682faaabf7afca8cd076007a0df/BoardConfig.mk), observed raw SHA256 `8d4665ef93c12da4742134af96e068d3e1c285e477ffc5eb2343123b9ad28cdd`. This exact tree is prior art, not selected/imported device source and not evidence of the owner's vendor provenance.
- **[S3] Candidate storage/crypto declarations:** [fstab.qcom](https://github.com/xiaoleGun/android_device_xiaomi_wayne-4.19/blob/b55f09667e1f5682faaabf7afca8cd076007a0df/rootdir/etc/fstab.qcom), observed raw SHA256 `996b26bcf040a7bad1dba483b7c211a674866f84ce85a9e89563d5c0f1dbfa93`.
- **[S4] Author's Android functionality report:** [XDA LineageOS 20 / wayne 4.19 thread](https://xdaforums.com/t/rom-13-wayne-kernel-4-19-unofficial-lineageos-20-0.4547261), already recorded in [technical plan](technical-plan.md), sections 1.2 and 4.3. Not independently tested on Ahmad's handset.
- **[S5] Retired donor candidate:** [Build 20210726 (non-booting)](https://github.com/SailfishOS-MI-A2/Releases/releases/tag/20210726); live release title/body re-read for this decision.
- **[S6] Official HADK / older FAQ:** [Android HAL guide](https://hadk.sailfishos.org/android/), [FAQ at 06ae673c2eafac57ca98fc600fa253e8f80303f1](https://github.com/mer-hybris/hadk-faq/blob/06ae673c2eafac57ca98fc600fa253e8f80303f1/README.rst). The README is `.rst`, not `.md`; it documents 17.1 and its Android-major macro. It does not contain the newer hybris-20 WIP notes.
- **[S7] Existing researched comparison and resource gates:** [technical plan](technical-plan.md), sections 1.1–1.3, 5.1–5.4, 6.3. Historical conditional recommendations are now narrowed by the corrected owner report, not converted into runtime facts.
- **[S8] Fallback base:** [A11 default at 7038420aaaef5c162469a632afd44d5fd3b43f7e](https://github.com/mer-hybris/android/blob/7038420aaaef5c162469a632afd44d5fd3b43f7e/default.xml), observed raw SHA256 `00805fdea82d22a2f663aae95193f0578d60366436df8c45793700f05020f4ce`. Observation only; fallback not selected.
- **[S9] Newer community instructions:** [HADK-Hot, hybris-20 WIP](https://sailfishos.wiki/books/hardware/page/hadk-hot#bkmrk-hybris-20-wip). Page explicitly calls itself unofficial; its live HTML was checked for the exact task-profile, current-patch and `libui_compat_layer` statements. Treat as engineering prerequisites, not certification or permission to copy its unrelated formatting advice.

## Upstream base ceiling (read-only research, 2026-12-06)

Question: can we target Android 16? Answer, with cited upstream evidence — the
achievable droid-hal base is bounded by which **wayne vendor/device/kernel** trees
actually exist, **not** by the handset's Android 17 GSI (a GSI replaces `system`
only; libhybris must match the **vendor** blob version it loads).

| Android / hybris | Real wayne sources | Kernel | Verdict |
|---|---|---|---|
| 10 / 17.1 | Mi A2 donor `SailfishOS-MI-A2/*wayne-common` | 4.4.247 | **NO** for this A13-vendor/4.19 device |
| 11 / 18.1 | `xiaomi-sdm660/*wayne*` branch `11`; `Jasmine-Wayne-4-19` | 4.4 or 4.19 | **CONDITIONAL** separate older-vendor lane |
| **13 / 20.0** | `xiaoleGun/android_device_xiaomi_wayne-4.19` `lineage-20.0` + `android_vendor_xiaomi_wayne-4.19` | **4.19** | **GO — selected baseline** (matches installed A13 vendor) |
| 14 / 21.0 | `lineageos-sdm660/*wayne*` `lineage-21` | **4.19.325** | **CONDITIONAL** |
| 15 / 22.2 | `lineageos-sdm660/*wayne*` `lineage-22.2` (real `.so` + generated makefiles verified) | **4.19.325** | **CONDITIONAL — highest evidenced source candidate** |
| 16 / 23.2 | generic hybris manifest only; **no wayne `lineage-23.2` device/vendor/kernel family** (404) | none | **NO ready upstream lane** |

**Conclusion:** **A13/`hybris-20.0` stays the selected baseline** (it is the only
candidate that matches the installed A13 vendor *and* the 4.19 kernel). **A15 is
the highest research-backed alternative**, but is a separate, not-yet-qualified
complete tuple — not a relabel of the installed A13 vendor. **A16 is not currently
reachable** for wayne; reaching it would be new porting work, not a manifest-branch
bump. Version-number matches do not prove the captured 4.19.325 kernel has
identical source, config or ABI.

**Partition note (source vs device):** the `xiaoleGun` `lineage-20.0` tree sets
`PRODUCT_USE_DYNAMIC_PARTITIONS := true` **and**
`PRODUCT_RETROFIT_DYNAMIC_PARTITIONS := true` — i.e. real dynamic logical
partitions implemented via retrofit over physical `system`/`vendor`/`cust`. This
describes *that build tree*. It is **not** evidence of the owner's installed
layout, which the owner reports as a normal non-dynamic ROM. Always confirm the
live partition model on-device before designing an installer.
