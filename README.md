> Plain-language updates: [progress.md](progress.md) · Tasks and decisions: [KANBAN.md](KANBAN.md) · Daily-driver plan: [docs/daily-driver-plan.md](docs/daily-driver-plan.md)

# SailfishOS + Waydroid for Xiaomi Mi 6X (`wayne`)

An experimental hardware adaptation aiming for a current SailfishOS phone with
Waydroid and native calls, SMS and mobile data. **This is not a working daily-driver
ROM yet.** Kernel and OS builds run on standard GitHub Actions runners, not locally.

## Safety and current artifact status

**BOOT-ONLY — DO NOT FLASH the published images.** They contain a kernel and
initramfs, with `rootfs_included: false`; no qualified Sailfish filesystem has been
built or installed. Do not overwrite your working Android boot partition.

Device testing is paused until a compatible rootfs, authenticated management path,
verified off-device boot backup and rollback procedure are ready. An eventual
`fastboot boot` test avoids flashing the boot partition, but the code it runs can
still write storage: RAM-loading is not a zero-risk or globally read-only test.
The previous boot-partition overwrite incident and recovery are recorded in
[KANBAN.md](KANBAN.md#-incident-2026-12-06--boot-only-image-was-flashed-device-bootlooped-recovered).

## Verified foundation

- **Device:** Xiaomi Mi 6X, not Mi 6 (`sagit`) or Mi A2 (`jasmine_sprout`).
- **Hardware evidence:** SDM660, Adreno 512 (A5xx), NT36672 Tianma WLED-backlit
  LCD, Novatek touch and FPC fingerprint. See [captured device
  data](docs/device-bringup-data.md) and [kernel audit](docs/kernel-audit.md).
- **A-only layout:** boot `mmcblk0p58`, recovery `p59`, vendor `p62`, userdata `p64`.
  Never import the Mi A2 donor's boot-`p62` mapping or slot-switching installer.
- **Standalone kernel:** [LKGeek_sdm660 / adios-wayne](https://github.com/DevHamid/LKGeek_sdm660/tree/adios-wayne),
  4.19.325, `vendor/wayne-oss-perf_defconfig` plus the reviewed config fragment.
- **Combined build evidence:** [run 47667201451](https://github.com/DevHamid/SailfishOS-wayne/actions/runs/47667201451)
  compiled 51 camera and 65 IPA objects according to the build's counters, retained
  the ISP/audio link, and verified the boot-image packaging.
- **Bluetooth bridge prerequisite:** [run 47674763168](https://github.com/DevHamid/SailfishOS-wayne/actions/runs/47674763168)
  resolved `CONFIG_BT_HCIVHCI=y` and compiled `hci_vhci.o`, retaining camera/IPA.

These are **build/config facts**, not proof of a working screen, Bluetooth, camera
or modem in Sailfish. No Sailfish rootfs-to-systemd handset boot is verified.

## Current work: build the missing system, not another kernel-only image

There is no resolved current wayne adaptation RPM feed to install. We must build
our own Android HAL outputs and Sailfish adaptation packages. Missing packages
are engineering work, not credentials or mystery RPMs Ahmad must supply.

Two independent prerequisites now have executable checks:

1. **SDK engine qualification:** [workflow](.github/workflows/sdk-qualification.yml)
   and [evidence/usage](docs/sdk-probe/qualification.md). The publicly listed
   matching bootstrap set is SDK installer **3.13.5 / Platform SDK 5.1.0.11**.
   Acquisition records actual bytes and SHA256 without execution; qualification
   requires a separately reviewed digest. The intended phone release remains
   **5.2.0.22** as recorded in the [upstream observations](rootfs/upstream-sources.json).
   A 5.1 engine is not proof of a qualified 5.2 target or rootfs.
2. **HAL/BSP source audit:** [findings](bsp/SOURCE-AUDIT.md),
   [reference pins](bsp/source-inputs.lock.json), `scripts/audit_hal_sources`,
   [Android base decision](docs/android-base-decision.md).
   The device's **installed vendor is Android 15** (`ro.vendor.build.version.sdk=35`,
   `release=15`, fingerprint `Xiaomi/miku_wayne/wayne:15/AP4A.250205.002/177`), so the
   selected bridge lane targets **Android 15 / `hybris-22.2`** (lineage-22.2,
   kernel 4.19.325 — matching the captured kernel).
   The archived Android-10 / hybris-17.1 / 4.4.247 Mi A2 donor tuple is retained
   only as **historical reference evidence**, not as the selected lane — it is not
   a known-booting wayne tuple. The Android 17 system GSI on the handset does not
   change the vendor the bridge must match.
   **Why A15 (and why the ceiling is the vendor's blobs, not upstream trees):** the
   installed vendor was reconstructed from a real on-device vendor package, and all 59
   HAL blobs had their ELF `android_note` API measured: distinct APIs
   **{28, 29, 30, 33, 35}**, with **40/58 blobs at API 35** and the **hybris-critical
   set entirely API 35** (hwcomposer, gralloc, primary + bluetooth audio, graphics
   mappers, camera provider, sensors, gnss). So the vendor is a *mixed-generation,
   predominantly Android-15* blob set — not a legacy set relabelled A15. Because
   libhybris loads vendor blobs against the Android headers it is built with, the
   matched lane is `hybris-22.2` (A15). `hybris-23.2+` (A16/A17) remains a
   **stretch to test**, not assumed from the A17 GSI (a GSI's *system* bridges HALs
   via VINTF; libhybris does not). See
   [Android base decision](docs/android-base-decision.md) and
   [installed vendor identity evidence](bsp/evidence/vendor-installed-identity.json).
   **A15 config prerequisites:** `android_version_major 15` in the droid-config spec,
   with hybris-22 `task_profiles` staging retained offline/reversible
   ([details](docs/wayne-android13-config.md)).
   **Still open (why `vendor-tuple` stays blocked):** which vendor the droid-hal
   actually builds against — the installed `miku` A15 vendor (feasibility evidence
   that A15 blobs run on this hardware) vs. the `lineageos-sdm660` `lineage-22.2`
   build tree's blobs — plus ABI/linker-namespace and runtime qualification. The
   earlier A13 provenance appendix (`xiaoleGun` tree, blobs topping out at API 31)
   is retained as historical candidate evidence and no longer drives the lane.

**SDK engine gate passed:** [run 47683933267](https://github.com/DevHamid/SailfishOS-wayne/actions/runs/47683933267)
verified Python 3.11.15, RPM 4.16.1.3, MIC 1.0.15/backend, namespaces, CLI options
and the SDK's own static-PIE QEMU executing an ARM64 fixture. No replacement
emulator was installed. The archive SHA256 is
`7b2c351b888f6a3d1a9ff8ced5a341805d87b14f056f00e391c15e194b786e4f`.
Earlier failures traced to wrong-level MIC help and a static-PIE wording defect,
not a missing emulator. [Raw evidence and diagnosis](docs/sdk-probe/runs.md)
are preserved. This is **engine-only**, not tooling/target, rootfs or BSP qualification.

The first source repairs are implemented and regression-tested: BoardConfig and
RPM specs are no longer inherited as Android product makefiles; the nonexistent
module-copy input is removed; `TARGET_KERNEL_SOURCE` is a workspace path; and the
installer macro is entirely undefined (setting it to `0` would still enable the
old helper's installer branch). The 4.19 branch/config and rescue sources are unchanged.

Remaining defects include missing common-device inheritance, misplaced HAL
packaging, missing helpers/version packaging, and overlapping old/new vendor
inputs. Reference-source pins do not close all Android projects, patches and
submodules. These repairs are not a HAL compile or a qualified BSP.

**Version packaging authored:** a Wayne-only release-identity wrapper
(`droid-hal-version-wayne/rpm/droid-hal-version-wayne.spec`) and explicit
`rpm_device`/`rpm_vendor` identity in the config spec. The shared helper stays
pinned separately and nothing was renamed from the donor. Audit blockers fell from
11 to 10 (`version-spec` cleared; `ready=false`, exit 2; 95 tests + 54 subtests
pass). `manifest-version` remains until this packaging is published and its pin and
lock are refreshed.

**Source pins closed:** the candidate manifest and audit now use immutable commits
for 20 upstream sources with 32 checksummed probes, packaging staged at
`adaptation/wayne` with explicit links into `rpm/` and `hybris/droid-configs/`.
Offline audit blockers fell from 25 to 10 (`ready=false`, exit 2). Still open:
full `repo manifest -r` closure, kernel ABI, Android-13 vendor and firmware
provenance.

**Kernel lane is deliberately split.** The selected Android-13 bridge lane still
pins the archived donor 4.4.247 kernel source as *reference* because hybris/BSP
compatibility is evidenced there. Our own proven 4.19.325 boot lane is **not**
mixed into it. Building a daily driver on the captured 4.19.325 kernel requires an
explicit Android-13 vendor plus hybris/kernel ABI qualification plan; until then
neither lane is qualified for the handset.

### Gate order

1. Acquire and qualify the SDK engine; then qualify tooling and the ARM64 target.
2. Repair/stage the A-only wayne product and packaging; resolve the complete source
   manifest and coherent vendor/firmware identity. Preserve rescue tooling.
3. Build Android `hybris-hal`/`droidmedia`, then our own HAL/config/version RPMs in
   Actions. Inspect dependencies and file lists; sign and lock the resulting snapshot.
4. Assemble a real Sailfish rootfs through the existing fail-closed recipe.
5. Verify storage/encryption evidence, backup and authenticated USB rescue; only
   then attempt a controlled RAM-loaded boot reaching systemd.
6. Qualify display/touch, native calls/SMS/data and call audio, then other hardware,
   Waydroid, suspend/charging/thermal behavior and multi-day use.

Never format userdata as a bring-up shortcut. The current initramfs does not
implement Android userdata decryption. See [rootfs safeguards](docs/rootfs-bringup.md).

## Development checks (not OS builds)

```sh
python3 -m pytest -q tests
python3 scripts/audit_hal_sources
python3 scripts/build_sailfish_rootfs --dry-run
```

The source audit exits **2** when prerequisites remain unresolved; this is an
expected blocked audit, not a failed kernel compile. Supply `--source-cache` to
verify pre-staged immutable source-file probes. Both checks leave the production
rootfs lock unchanged and must not be treated as OS or handset qualification.

## Build resources and releases

This public repository uses standard GitHub-hosted runners, whose build minutes
are free. Per-job time, disk, concurrency and artifact-retention limits still
apply. A previous reduced adaptation-source sync measured runner space; it did
**not** prove that the complete Android tree and HAL build fit. See
[disk measurements](docs/phase1-disk-feasibility.md).

The release workflow reuses the verified boot build, generates a sectioned
changelog with commit/contributor links, and lists asset SHA256 checksums. Publishing
is gated on build and payload verification. Release automation is not a rootfs
builder or a device-readiness certificate; its boot-only warning must remain.
SDK qualification must never invoke the boot release pipeline.

## Phone access and remaining limits

The approved route is SSH over Tailscale to Ahmad's PC at `100.86.22.114`, then the
PC's USB connection to the phone. Download large assets directly on the PC, verify
them there, then transfer to the phone over USB; do not relay ROM bytes through
the control tunnel. SDK-only work runs directly on GitHub's disposable runner.

A later read-only handset capture must bind HAL/vendor files to exact Android,
firmware and kernel identities. Copying proprietary blobs is not building Sailfish
adaptation RPMs. No phone OS switch is needed for the current source/SDK checks.

Waydroid graphics acceleration is unresolved: Adreno 512 is A5xx, not supported
by Turnip, and upstream Gallium does not support this downstream KGSL interface.
Native VoLTE/IMS and hardware-backed Play Integrity remain separate high-risk or
external constraints. No Android app, carrier, or bug-free daily-driver guarantee
is made. See [Waydroid research](docs/research-waydroid.md) and
[daily-driver acceptance research](docs/research-daily-driver.md).

## Navigation

- [progress.md](progress.md): canonical plain-language progress log.
- [KANBAN.md](KANBAN.md): task history, current priorities and incident record.
- [docs/sdk-probe/qualification.md](docs/sdk-probe/qualification.md): SDK lane and probe limits.
- [bsp/SOURCE-AUDIT.md](bsp/SOURCE-AUDIT.md): source defects and implementation order.
- [docs/kernel-audit.md](docs/kernel-audit.md): resolved-config evidence, not runtime claims.
- [docs/technical-plan.md](docs/technical-plan.md): original roadmap; current gate status above supersedes older assumptions.

Built by Dev for Ahmad, using the Sailfish HADK, mer-hybris, LineageOS and SDM660
community references. This repository records reusable evidence and procedures,
not a finished port.
