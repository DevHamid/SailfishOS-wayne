# Kanban — SailfishOS + Waydroid → Xiaomi Mi 6X (wayne)

**Status date:** 2026-12-06 · **Repo:** DevHamid/SailfishOS-wayne
**Finish line:** daily-driver SailfishOS (latest) + Waydroid (latest), native pocket modem. A bug-free result remains an acceptance goal, not a guarantee.

## Current priorities — supersede older planning entries below

- **Verified:** standalone 4.19 boot pipeline, camera/IPA compile evidence and built-in
  Bluetooth VHCI (run 47674763168). No qualified Sailfish handset boot.
- **Now:** separate SDK acquisition/qualification (`sdk-qualification.yml`) and source
  repairs driven by `scripts/audit_hal_sources`. Both prerequisites are independent
  of phone availability; neither authorizes rootfs assembly or a release.
- **Source decision:** build our own adaptation RPMs. Missing prebuilt wayne packages
  are engineering work, not operator-supplied credentials. See [source audit](bsp/SOURCE-AUDIT.md).
- **SDK candidate:** official 3.13.5 / Platform SDK 5.1.0.11, with acquisition and
  digest-reviewed execution separated. Rootfs target remains 5.2.0.22; 5.2 target
  compatibility is unqualified. See [SDK evidence](docs/sdk-probe/qualification.md).
- **Candidate BSP:** Android 10 / hybris-17.1 / donor 4.4.247 is a reference lane
  only. A real LineageOS A-only wayne tree exists. Do not silently replace or mix
  the successful custom 4.19 + Android-15 inputs with it.
- **Executed SDK probes:** acquisition run [47682138334](https://github.com/DevHamid/SailfishOS-wayne/actions/runs/47682138334)
  succeeded, actual engine SHA256 `7b2c351b888f6a3d1a9ff8ced5a341805d87b14f056f00e391c15e194b786e4f`.
  Qualification run [47682254585](https://github.com/DevHamid/SailfishOS-wayne/actions/runs/47682254585)
  **failed** on native emulator selection and a wrong-level MIC help assertion;
  Python 3.11.15, RPM 4.16.1.3, MIC 1.0.15/backend and netns executed successfully.
  [Raw reports and follow-up](docs/sdk-probe/runs.md). Corrected run 47683187056
  passed MIC help and proved the static-QEMU package/file exists, but MIC's static
  classifier rejects static PIE. Diagnostic run 47683461833 proved ELF has no
  interpreter/needed libraries and native QEMU executed the fixture. Fixed the
  probe with structural ELF checks (79 tests +54 subtests pass). Fresh run
  **47683933267 passed the native engine-only gate**, source 4ca3fb0; source SHA,
  archive digest and actual ARM64 output verified from its artifacts. No SDK
  supplement; no target/rootfs/BSP/handset qualification; production lock unchanged.
- **Source repairs integrated:** invalid BoardConfig/RPM product inheritance,
  nonexistent module copy and URL-valued kernel source corrected; installer
  packaging disabled by removing the macro definition entirely. Existing 4.19
  selection, manifest and rescue sources unchanged. Combined suite: 74 tests +
  49 subtests pass. This is structural repair, not an Android/HAL build.
- **Next source gates:** repair device/product inheritance and packaging staging,
  regenerate compatible vendor inputs, close manifest/patch/submodule revisions,
  then build Android outputs and our own signed HAL/config/version RPM snapshot
  on Actions. The production rootfs lock remains unresolved.
- **Manifest closure (commit f08f490):** candidate manifest pins now use immutable
  revisions across 20 sources and 32 checksummed probes, with packaging staged at
  `adaptation/wayne` and explicit links into `rpm/` and `hybris/droid-configs/`.
  Offline audit blockers fell **25 → 11** (`ready=false`, exit 2; 91 tests +
  54 subtests pass). Remaining: Wayne version spec, full `repo manifest -r`
  closure, kernel ABI, Android-10 vendor and firmware provenance.
- **Version packaging authored (commit 08bb67f):** a Wayne-only release-identity
  wrapper (`droid-hal-version-wayne/rpm/droid-hal-version-wayne.spec`) plus explicit
  `rpm_device`/`rpm_vendor` in the config spec, with no donor hardware-feature
  macros. The shared helper stays pinned separately; nothing was renamed from the
  donor. Audit blockers **11 → 10** (`version-spec` cleared; `ready=false`, exit 2;
  95 tests + 54 subtests pass). `manifest-version` still holds until this packaging
  is published and its pin/lock refreshed.
- **Open lane decision (flagged, not yet user-decided):** the pinned candidate uses
  the archived donor kernel **4.4.247** because hybris/BSP compatibility is
  evidenced there. Our own **4.19.325** remains the proven standalone boot lane and
  is **not** mixed into this candidate. A daily-driver on 4.19 needs an explicit
  Android-10 vendor + hybris/kernel ABI qualification plan; until that exists the
  two lanes stay separate and neither is qualified for the handset.
- **Phone:** PC SSH verified this run; ADB listed no device. No handset operation.
  Request a specific read-only capture only when its exact inputs are needed.
  Large phone artifacts must download directly on the PC, not through Tailscale.
- **Device test:** deferred until compatible rootfs, management, encryption evidence,
  off-device backup and rollback gates pass. **BOOT-ONLY — DO NOT FLASH.** A future
  RAM-loaded test avoids boot-partition flashing, not all storage writes or risk.
- **Docs:** README is technical; lowercase `progress.md` is the canonical consumer
  log. Uppercase PROGRESS is a compatibility pointer; obsolete percentages removed.

The sections below preserve earlier milestones and decisions. Current priorities
above and subsequent corrections supersede old test/release suggestions.


---

## ✅ DONE — verified / CI-green (evidence-backed, not assumed)
- **Kernel audit** — Android foundation (binder, ashmem, cgroups, netfilter/NAT, bridge, tun, pstore) all ON
- **Kernel `Image.gz-dtb` compiles AND links green** on free GitHub Actions (clang 16 + gcc-4.9 cross) — repeated across many runs
- **First flashable `hybris-boot.img` built + verified byte-level** (run 47643188208, all 14 steps green): valid `ANDROID!` header, gzip kernel @page 4096, 2 appended DTBs, 946 KB initramfs (`busybox` + `switch_root`/`mount`/`mdev`/`blkid`/`sh` + `init` + `fstab.wayne` + `init.wayne.rc` + `touch.idc` + `newroot/`), cmdline carries real device values (`bootdevice=c0c4000.sdhci`, `usbcontroller=a800000.dwc3`, `veritymode=disabled`), all SHA-256 verify
- **Release automation** — `release.yml` (tag/dispatch → changelog + SHA256 + flashing warning), reusing `sfos-build.yml` via `workflow_call`
- **Release `hybris-boot-v0.1.0`** — first flashable image, published
- **Release `hybris-boot-v0.1.1`** — **cellular-data datapath (IPA) compiled in**: `CONFIG_IPA/IPA3/RNDIS_IPA/ECM_IPA=y` in built config; real `.o` files (`ipa_api.o` + `rndis_ipa/ecm_ipa/ipa_usb/ipa_wdi3/ipa_wigig/ipa_gsb/ipa_mhi_client/ipa_uc_offload/odu_bridge`); kernel +593 KB. Fixed the real `ipa_trace.h` clang defect via per-subdir `ccflags-y` (after learning `EXTRA_CFLAGS` is ignored by 4.19 kbuild)
- **Live device capture** — partition map (boot=p58, verity p61), display 1080×2160@440, **A-only confirmed**; root cmdline/inputs/SoC → `docs/device-bringup-data.md`
- **`device/xiaomi/wayne`** — 7 files authored from live data (values trace to cmdline/getprop/input evidence)
- **`droid-hal-wayne` + `droid-config-wayne`** — packaging skeletons from real jasmine_sprout structure
- **Blob inventory** — Adreno 512 + qcrild/RIL + 395 shared blobs confirmed present
- **Daily-driver feasibility report** — `docs/research-daily-driver.md` (43 KB, cited); drove the course-corrections below

## 🚧 IN PROGRESS / GROUNDED-BUT-UNVERIFIED
- **The image is BOOT-ONLY** (`rootfs_included: false`) — kernel + initramfs, **no Sailfish rootfs behind it**. First boot is a *liveness test*, not a working OS.
- **Camera ISP drivers RESTORED + verified compiled-in** — `CONFIG_MSM_CAMERA/MSMB_CAMERA_OSS/MSM_ISP/MSM_CPP/MSM_CSI20|22|30|31/CSID/CSIPHY/ISPIF/CAMERA_SENSOR=y`, full `camera_v2-oss/` tree as real `.o` (`isp/msm_isp48.o`, `fd/`, `common/cam_smmu_api.o`, `pproc/cpp`, `sensor/cci`, `eeprom`, `io`); the clang angled-include fix landed as real `-I.../camera_v2-oss/common` + `-I.../sensor/io` in the V=1 commands; audio `avtimer-legacy` re-enabled (`CONFIG_AVTIMER_LEGACY=y` + `avtimer.o`). Workflow now ASSERTS camera objects + the ISP include in the actual compile command. GREEN run 47653808661 (`sfos-wayne-camera-verified`).
- **Nothing device-boot-tested** — no `fastboot boot` has been run yet.
- **Combined camera+rootfs image** — build dispatched from `main` (run 47656086909) to prove camera-restore + rootfs bring-up initramfs build together.
- **The actual Sailfish rootfs is NOT built yet** — the bring-up *path* exists and is tested, but no rootfs lives at `/data/.stowaways/sailfishos` yet (recipe ready: `scripts/build_sailfish_rootfs` + `rootfs/rootfs.lock.json`).

## 📋 NEXT — ordered by the research report's P0 list
1. **Safe first boot test** — `fastboot boot boot.img` (RAM-only, **no partition write**; normal reboot returns to Android). Answers "does the kernel + initramfs even start?" with zero brick risk. **Needs the phone connected to the PC.**
2. **Restore camera ISP drivers properly** — un-gate, fix clang defects (trace-include via `ccflags-y`, same-dir angled includes), handle the audio `avtimer-legacy` → `msm_isp_set_avtimer_fptr` link coupling. (P0 — camera is a HADK checklist item.)
3. **Sailfish rootfs + droid-hal reaching systemd** — the #1 P0 blocker. **The bring-up path is now IMPLEMENTED + unit-tested (15/15)**: `init.sfos` switchroots to `/data/.stowaways/sailfishos`, verifies the root is a real AArch64 systemd before handoff, execs its init preserving hybris cmdline; on ANY failure STOPs to the authenticated USB rescue shell (keeping PID 1) and NEVER formats/decrypts/repairs. `userdata-policy.sh` is a fail-closed encryption gate (detects FBE/FDE/metadata, requires `ro.crypto.state=unencrypted` + empty `ro.crypto.type`, verifies userdata UUID hasn't drifted). Still needs: the actual rootfs built + a combined-image CI build + a real device boot.
4. **Check userdata encryption mode** — the initramfs has **NO decryption** (ext4/f2fs only). If userdata is file-based-encrypted, the stowaways root is unreadable. Must verify before relying on switchroot. **Do NOT "format data" casually.**
5. **Display** bring-up (fbdev/MDP + KGSL, panel NT36672-tianma) — after a managed shell exists.
6. **Touch** (Novatek) verification.
7. **Modem/RIL native** (qcrild + baseband=sdm) — calls/SMS/data; the pocket-modem finish line. IPA datapath (done) is necessary, not sufficient — still needs RIL/oFono + firmware + a carrier test.
8. **Audio** (`sdm660-snd-card`), sensors, fingerprint (FPC), haptics.
9. **Waydroid** layer — note **Adreno 512 is A5xx, so Turnip (A6xx+) does NOT apply**; GPU accel is a separate, harder problem. Also `SIMPLE_LMK` depends on `!PSI` (mem-mgmt compat question for recent Waydroid).
10. **Daily-driver hardening** — suspend/wake, charging, thermal, multi-day soak.

## 🧱 BLOCKED / DEFERRED
- **Banking apps needing hardware Play Integrity** — not dependable in-container (Google policy wall).
- **VoLTE/IMS native** — highest-risk open-ended item; carrier-dependent.

## ⚠️ COURSE-CORRECTIONS from the research (do not regress)
- **A green link with drivers removed ≠ the feature works.** IPA proved this — it looked healthy while config-disabled. Always verify the subsystem is *compiled in* (`=y` in built config + `.o` files), not just that the build passes.
- **Adreno 512 = A5xx**, not A6xx → Turnip recipes don't transfer.
- **Build-identity:** the workflow uses `vendor/wayne-oss-perf_defconfig` on `adios-wayne` (not the `Wayne_4.19_hybris_defconfig` name). Track the *actual* config for provenance.
- **Android version mismatch:** working Android is 15; hybris references are Android 10 — needs explicit compat testing.


## 🚨 INCIDENT (2026-12-06) — boot-only image was flashed, device bootlooped (RECOVERED)
The first device test was done with `fastboot flash boot` (not the intended RAM-only
`fastboot boot`). Because every image so far is BOOT-ONLY (kernel + starter ramdisk, **no
Sailfish rootfs**), the device hung on the Xiaomi logo and bootlooped. **Recovery:**
`fastboot flash boot <stock-backup>.img` restored Android — bootloader was alive throughout,
only `boot` (p58) was ever touched. Root cause of the scare: the releases were labelled
"flashable", which is wrong for a boot-only image. **Both releases now titled "⚠️ BOOT-ONLY —
`fastboot boot` ONLY, DO NOT FLASH"** with a STOP block at the top. **Going forward:** no image
is shared for device testing until it can boot to *something* (needs the Sailfish rootfs), and
it is always tested via `fastboot boot` (RAM-only), never flashed.

## ✅ MILESTONE (2026-12-06 night) — first fully-GREEN combined build: camera + rootfs bring-up + IPA
Run **47667201451** — all **17/17 steps green** on free GitHub Actions. Produced a verified
`sfos-wayne-camera-rootfs` image (32.7 MB) and `camera-build-diagnostics`. **Proven compiled-in
(evidence, not a green check):**
- **Camera ISP restored:** 51 `camera_v2-oss/*.o` objects (build's own CAMERA_OBJECTS counter); `CONFIG_MSM_CAMERA`,
  `MSMB_CAMERA_OSS`, `MSM_CPP`, `MSM_AVTIMER`, `AVTIMER_LEGACY` all `=y`; ISP↔audio link symbol
  `msm_isp_set_avtimer_fptr` present in `vmlinux`.
- **Cellular-data datapath (IPA) retained:** 65 `ipa/*.o` objects (build's own IPA_OBJECTS counter); `CONFIG_IPA/IPA3/RNDIS_IPA/ECM_IPA=y`.
- **Rootfs bring-up initramfs** packed + byte-verified (still `rootfs_included: false`).

It took 6 CI rounds to get here; the failures were all real and each was root-caused:
(a) host-test portability (runner mawk vs gawk; glibc `MS_*` self-macro — fixed with private
`WAYNE_MS_*`; kernel `<linux/fs.h>` before libc — fixed by include ordering; `chdir` unused-result),
(b) a merge regression (main dropped camera commit `992bdfa`'s sensor/IO `ccflags-y` include),
(c) BusyBox source-build issues (missing blkid/mountpoint probes; duplicate CBQ).

**This proves the PIPELINE, not a bootable OS.** The image is still BOOT-ONLY and per the
2026-12-06 incident rule is NOT being released for device testing. The gate to a bootable
system remains the **Sailfish rootfs** (Phase 1, the #1 blocker).

## 🔬 THREE RESEARCH TRACKS COMPLETED (2026-12-06 night) — commits 7b00cd0 / 40a00b8 / 3796ad9
Parallel, grounded (every claim line-linked to the real resolved config or a cited URL; unknowns
marked UNKNOWN). Three of our earlier assumptions were CORRECTED.

### Track 1 — Sailfish ROOTFS (the #1 blocker): BLOCKED for a qualified CI rootfs (correctly fail-closed)
- Mi A2 (`jasmine_sprout`, same SDM660) Sailfish port EXISTS but is **archived**; its newer
  4.1.0.24 candidate is **explicitly non-booting**; latest non-prerelease is the 4.0.1.48 ARM64
  preview. **No current signed `droid-hal-wayne`/`jasmine_sprout` RPM repo or exact NEVRAs resolved.**
- **Correction:** upstream latest SailfishOS is **5.2.0.22** (released Oct 26), **not 5.1.x**.
- 🚨 **SAFETY:** the donor's flashing config maps `boot` to **mmcblk0p62 — which is VENDOR on
  wayne**. **Do NOT reuse the donor's partition config** (would brick). wayne is A-only, boot=p58.
- Donor tuple is Android 10 / hybris-17.1 / kernel 4.4.247 — **not automatically compatible** with
  our custom 4.19.325 or the saved Android-15 vendor files.
- `scripts/build_sailfish_rootfs` stays **fail-closed** (`ready=false`), 29 host tests pass, no
  fake build, no CI/release dispatched. Precise unblock list recorded in `rootfs/upstream-sources.json`.
- **Unblock needs (human-supplied):** a qualified release/SDK lane (5.1.0.11 has real Platform SDK
  3.13.5) + signed `droid-hal-wayne`/`droid-config-wayne`/`droid-hal-version-wayne` RPMs with exact
  NEVRAs + the full wayne Android/kernel/config/vendor/firmware tuple.

### Track 2 — KERNEL AUDIT: 18 subsystems, 143 line-linked claims (docs/kernel-audit.md)
- **In good shape (enabled):** MDSS/WLED display+backlight, KGSL/ION/fences, Novatek touch,
  CLD/ICNSS Wi-Fi, modem transports/RMNET, ASoC/QDSP6v2/avtimer, FPC fingerprint, SSC sensors,
  DWC3/configfs USB, charging/thermal/PM, binder + container networking. (These are build/config
  foundations, NOT Sailfish runtime passes.)
- **Concrete kernel gap:** `CONFIG_BT_HCIVHCI` disabled — needed for Sailfish's bluebinder
  (Android-BT) route. USB ECM disabled but conditional (ACM/NCM/RNDIS are on).
- **Correction (panel):** captured NT36672 Tianma 1080×2160 + `bl_ctrl_wled` = **WLED-backlit LCD
  (FHD+), NOT AMOLED**. AMOLED is not verified — do not enable AMOLED regulators from that premise.
- **P0 gaps:** qualified rootfs/BSP handoff + authed mgmt; actual USB UDC binding; display/touch
  resume; carrier-qualified calls/SMS/data + call audio + proximity; safe charging/suspend/wake.

### Track 3 — WAYDROID: conditional GO (after Sailfish base works)
- ✅ **Good news:** the wayne 4.19.325 kernel **already has binderfs** (`CONFIG_ANDROID_BINDER_IPC=y`,
  `CONFIG_ANDROID_BINDERFS=y`) — **no backport needed**. Waydroid needs independent binder contexts
  mapped into the container (binder/vndbinder/hwbinder).
- **Adreno 512 = A5xx:** Mesa **Turnip (Vulkan) excludes A5xx** → no Vulkan accel. Freedreno Gallium
  supports A512 GLES **but upstream Gallium does NOT support this downstream KGSL interface**
  (MR !21570 closed/unmerged) → hardware GLES via vendor libs + a HALIUM/Wayland bridge is
  plausible but **unverified**. Software fallback (SwiftShader/llvmpipe) works but isn't accel.
- Waydroid **on Sailfish is officially supported** (community integration listed in Waydroid docs).
  Latest tools **1.6.3**. A software-rendered PoC is realistic once the Sailfish base boots.

## 🔧 SELF-CORRECTION + two more milestones (2026-12-06 late night)
- **Correction (object counts):** earlier entries said "102 camera + 130 IPA objects". The
  **build's own authoritative counters** (`CAMERA_OBJECTS` / `IPA_OBJECTS` in the diagnostics)
  report **51 camera + 65 IPA** — on both the baseline (47667201451) and the new BT run. My
  earlier grep counted each object under **two path forms** (`sort -u` saw both), inflating by
  exactly 2×. The **substance is unchanged and still true** (drivers genuinely compiled in,
  configs `=y`, `msm_isp_set_avtimer_fptr` linked, identical object sets, none removed) — only the
  quoted NUMBERS were wrong. All docs corrected 102→51 / 130→65. Lesson: trust the build's own
  reported counters over an ad-hoc grep.
- **Bluetooth gap closed:** `CONFIG_BT_HCIVHCI=y` added via the config-fragment mechanism
  (`patches/kernel/wayne-4.19-hybris-waydroid.config`), proven by green run **47674763168**
  (commit `b4cd88f`) — resolved config line has `CONFIG_BT_HCIVHCI=y` and the build log shows the
  real `hci_vhci.o` clang invocation. This is the endpoint Sailfish's bluebinder (Android-BT)
  bridge needs. Camera/IPA unchanged. Firmware/pairing/profile qualification still unverified.
- **Release automation upgraded (wayne-openwrt quality):** `release.yml` (commit `e528e26`) now
  emits a linked asset inventory with per-asset size + SHA256 (incl. `SHA256SUMS`), keeps the
  scoped changelog / commit-compare links / contributors, and **preserves the BOOT-ONLY
  'fastboot boot ONLY, DO NOT FLASH' warning verbatim at the top** with publish gated on
  `needs.build.result == success` + `sfos_image.py verify` + `sha256sum --check`. Lint-clean
  (yamllint, actionlint 1.7.12, bash -n, AST). **No release published** — refactor only.

---
*Updated 2026-12-06 evening after the first flashable boot image + IPA datapath restoration.*
