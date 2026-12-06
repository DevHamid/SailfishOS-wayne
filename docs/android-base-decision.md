# Wayne Android-base decision: select Android 13 / hybris-20.0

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
