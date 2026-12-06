# Sailfish OS 5.2 + Waydroid on Xiaomi Mi 6X (`wayne`)

Technical feasibility, adaptation architecture, cloud-only build plan, and acceptance gates  
Research snapshot: **6 December 2026, UTC**. This is a researched implementation plan, **not a tested wayne image or a claim that a build has succeeded**.

## Executive decision

**Proceed as a staged hardware-adaptation project, not as a kernel-configuration exercise.** Target **Sailfish OS 5.2.0.22** and **Waydroid 1.6.3**, the latest public releases verified in the retrieved official release material.[8][9][34]
The Waydroid host program, its Android system image, and the phone's Android BSP are three separately versioned things.[8][9][34]

The realistic primary path is **Sailfish/glibc → libhybris/libgbinder → the existing Qualcomm Android HALs → downstream fbdev/MDSS + KGSL kernel**.[1][71][72]
A documented wayne Android 13/4.19 adaptation exists and reports working RIL, graphics-related user-visible functions, camera, GPS and audio under Android; this makes an Android 13/`hybris-20.0` candidate materially more grounded than choosing a new base by version number alone.[1][71][72]
It is not proof that this exact `adios-wayne` kernel, these blobs and Sailfish work together.[1][71][72]

Three corrections materially change the project:

1. **SFOS 5.x does not impose one universal new Android base.** HADK explicitly says to choose the Android base with the best hardware support. A published 5.1 port even uses Android 8.1, while another uses Android 11. Reviving an old BSP is possible in principle; claiming “5.x requires Android 11/13” would be false.[14][43][65]
2. **The Mi A2 `hybris-17.1` reference is not a demonstrated working baseline.** Its 20210726 release is explicitly titled **“Build 20210726 (non-booting)”**. Earlier releases and the README describe the Android 9-era port; the manifest moved to Android 10 later. Reuse the source/configuration work, but do not inherit an unearned “complete and working on 17.1” assumption.[3][11][39]
3. **Native data/SMS/circuit-switched calling and carrier-usable VoLTE are different finish lines.** Qualcomm binder-radio support exists, and the relevant wayne manifest exposes radio and IMS services. That does not prove the IMS registration, carrier profile and call-control bridge work without Android's telephony framework. VoLTE is the highest-risk feature, particularly where 2G/3G fallback is unavailable.[29][63][83]

**Cloud feasibility is conditional:** normal HADK/AOSP instructions do not fit an untouched advertised 14 GB runner. Cleanup, a carefully reduced source manifest, existing BSP images and separate RPM/rootfs jobs are necessary. No retrieved source establishes that a cold wayne Android 13 hybris build fits the proposed reduced budget; the first CI experiment must measure and settle that question.[10][35][38]

## Scope, terminology and evidence rules

- Target hardware is **Xiaomi Mi 6X / `wayne`, SDM660, Adreno 512, 1080×2160**, not Mi 6. Use SDM660-specific sources; the informal “MSM8996-lite” label is not a device-tree or ABI identity.[74]
- User-supplied baseline, accepted without repeating its audit: `DevHamid/LKGeek_sdm660`, branch `adios-wayne`, 4.19.325, `arch/arm64/configs/vendor/wayne-oss-perf_defconfig`; CI is `DevHamid/Kernel_Action`. This report checks only the semantics of the questionable missing symbols, not the full configuration again.
- **Verified source** means a retrieved document or inspected repository file supports the statement. **Recommendation**, **estimate**, **hypothesis** and **unknown** describe planning judgments, not hardware results. Community READMEs are evidence of their authors' reported status, not independent testing on this phone.
- **Native modem** here means Sailfish applications use the modem through host oFono/ConnMan while Waydroid is stopped. It does **not** mean replacing Qualcomm's proprietary modem firmware and vendor RIL with a fully open native Linux stack.[1][40]

---

# 1. HADK flow, release/base selection and the 4.x → 5.x migration

## 1.1 There is no single “SFOS 5 hybris version”

Keep the following versions in the build lockfile rather than collapsing them into “hybris 5”:

| Layer | Researched state | Decision for wayne |
|---|---|---|
| Sailfish distribution | Public 5.2.0.22 release verified; 5.1.0.11 is also used by current community ports.[8][43] | Final target 5.2.0.22; use 5.1 only as a controlled regression reference. |
| Android adaptation manifest | `mer-hybris/android` has `hybris-17.1`, `18.1`, `20.0`, `21.0`, `22.2`, `23.2`; inspected `23.2` explicitly selects LineageOS 23.2 / Android 16.[21][77] | Do not jump to the highest branch merely because it exists. |
| libhybris | A compatibility implementation and packaging, not an SFOS-numbered Android release; Android HAL usage is described separately in the architecture.[1] | Pin the exact working packaging/source revisions and Android-header configuration. |
| Waydroid | Host release 1.6.3; official runtime site identifies Android 13 images.[9][34] | Package 1.6.3, then select a compatible system/vendor image pair separately. |

The official Android 13 Xperia instructions already supported SFOS 4.6, while Android 8.1 and 11 community BSPs are reported running SFOS 5.1.[10][43][65]
These counterexamples show that Android BSP version and Sailfish distribution version are not a mandatory one-to-one pairing.[10][43][65]

Official release dates for reproducibility: **SFOS 5.2.0.22 was released to all on 26 October 2026**; **Waydroid 1.6.3 was published on 28 May 2026**.[8][9]

## 1.2 Base-selection decision tree

**Recommended first step:** inventory the Android ROM that actually boots this physical wayne with `adios-wayne`; preserve that ROM's vendor/system image identities and test its radio. “Same SoC” and “kernel 4.19” are insufficient compatibility tests. HADK requires corresponding Android-base HAL shared objects, and the old and newer wayne manifests show materially different integration details.[14][52][75]

| Candidate | Reason to consider | Main liability / go-no-go condition |
|---|---|---|
| Android 10 / `hybris-17.1` | Closest archived Mi A2 source work, including useful binder-radio configuration.[11][62] | Released 17.1 preview is non-booting; historical kernel/vendor integration is not the present 4.19 port.[39] Treat as archaeology, not guaranteed shortcut. |
| Android 11 / `hybris-18.1` | Official wayne Lineage documentation retained an 18.1 path; another legacy Qualcomm SFOS 5.1 port uses it.[43][70] | Must demonstrate a wayne 4.19-compatible vendor/device combination; do not blindly substitute the old kernel target. |
| **Android 13 / `hybris-20.0`** | An actual wayne 4.19 device tree and reported working Android ROM exist.[71][72] | **Preferred candidate if it matches the running kernel/vendor ABI**, but needs a disk-budget spike and logical-partition handling. |
| Android 14+ | Potentially usable if already proven on this handset and kernel. Newer hybris manifests exist.[21] | Larger build/ABI migration; existence of a branch or sibling device does not establish wayne support. Not the first bring-up target. |

**Partition layout — from owner Ahmad (authoritative):** the installed ROM is a **normal non-dynamic** ROM (classic `system`+`vendor`); the wayne *vendor build tree* declares dynamic partitions and **OrangeFox** recovery is dynamic-partition-capable, but the live device does **NOT** run super/dynamic partitions. Consequence: the hybris route (hybris-boot → boot p58; rootfs under userdata p64 `/.stowaways/sailfishos`) does not require super handling, so flashing can use the simplest model (boot + rootfs) rather than a super.img rebuild. A device-tree BoardConfig describes how *that build* assembles partitions and is **NOT** evidence of the installed layout — always confirm against the device read-only before designing an installer.
It also enables **32-bit-only QTI camera** despite an arm64 primary architecture.[75][76]
These are concrete reasons not to copy the Mi A2 A/B installer or assume a pure-64-bit HAL payload.[75][76]

Do not run the old Mi A2 slot-switching instructions on wayne.[3][72][76]
The Mi A2 README instructs switching slots; the inspected wayne fstab explicitly identifies itself as non-A/B.[3][72][76]
The Android 13 ROM author also warns that original partition sizes matter and that installation formats data.[3][72][76]
Record actual partition metadata and recovery behavior before designing any installer; do not repartition merely to follow this report.[3][72][76]

## 1.3 Exact logical HADK sequence

These are the upstream stages, with device-specific preparation explicitly separated from reproducible commands.[13][14][15]
Commands are **to be run in GitHub Actions/chroots**, not on a new local build server.[13][14][15]

### A. Prepare recovery and freeze the BSP contract

1. Back up recoverable original boot/recovery images, the current partition map and device-unique radio/calibration storage. Verify a route back to the known-good Android installation. Do not publish device-unique modem/NV backups. This is a safety requirement of this plan, prompted by the documented wipe/repartition risk.[72]
2. On the known-good Android installation, save `getprop`, `mount`, by-name partition symlinks, VINTF manifests, `lshal` where available, full service/process inventory, normal `logcat -b radio` and kernel logs. HADK specifically requires actual mountpoint mapping and comparison against a healthy Android radio boot.[14][16]
3. Pin Android manifest revisions, device/vendor trees, firmware baseline, kernel SHA/config, boot-header shape and hashes of each input image. Prove data, SMS and a call under Android before changing userspace. This is a proposed experimental control, not a claim that it has been performed.

### B. Install separate SDKs and target

Use the Sailfish Platform SDK for RPMs/rootfs and an appropriate Android build environment for Bionic code.[13][55]
HADK documents a Focal Android chroot; do not assume every newer Android branch will build in that historical environment without its required JDK/tools.[13][55]
The target documentation offers current tooling/target tarballs and requires tooling before its architecture target.[13][55]

Set, for example:

```sh
export VENDOR=xiaomi
export DEVICE=wayne
export PORT_ARCH=aarch64
export ANDROID_ROOT="$HOME/hadk"
export RELEASE=5.2.0.22
```

Create tooling named for the selected release and a device-specific target named **`xiaomi-wayne-aarch64`**, rather than using a generic target for libhybris.[17][55]
Verify `mb2 -t xiaomi-wayne-aarch64 build-shell` can compile and execute the HADK Hello World test before attempting the adaptation.[17][55]
Exact SDK download artifacts must be resolved and checksummed at implementation time; do not assume a moving `latest` tarball is reproducible.[17][55]

### C. Create/fork adaptation repositories

Use current templates and reviewed submodule revisions for:

- `droid-hal-wayne`, checked out at Android-tree `rpm/`, including `droid-hal-device` as `rpm/dhd`;
- `droid-config-wayne` at `hybris/droid-configs`, including `droid-hal-configs` as `droid-configs-device`;
- `droid-hal-version-wayne` at `hybris/droid-hal-version-wayne`;
- selected Android device/common/kernel/vendor forks and a `hybris-boot` fork containing wayne's **actual** `fixup-mountpoints` mapping.[14][15]

The old Mi A2 local manifest identifies reusable device/common/vendor pieces and packaging locations.[11][75][76]
Rename device identities and review every path rather than performing a global text substitution and assuming the resulting flash logic is safe.[11][75][76]

### D. Sync and build only adaptation targets

Canonical Android-stage shape, using Android 13 as the **conditional chosen candidate**:

```sh
repo init -u https://github.com/mer-hybris/android.git \
  -b hybris-20.0 --depth=1 --no-clone-bundle
# Install the reviewed wayne local manifest and the measured pruning overlay.
repo sync -c -j2 --no-tags --no-clone-bundle
hybris-patches/apply-patches.sh --mb
source build/envsetup.sh
breakfast wayne
make -j2 hybris-hal droidmedia
```

The commands follow HADK's `hybris-hal droidmedia` flow and base-specific patch procedure; they are not a verified ready-to-run wayne recipe until the device forks and reduced manifest exist.[14][23]
Do **not** use `--fetch-submodules` on 18.1+ Android syncs; initialize packaging submodules explicitly.[14][23]
The older 17.1 FAQ additionally requires `TEMPORARY_DISABLE_PATH_RESTRICTIONS=true`, permissive rather than disabled SELinux, and `%define android_version_major 10` in the corresponding config spec.[14][23]

Expected artifacts include `hybris-boot.img`, `hybris-recovery.img`, and the needed `system/`, `root/` and vendor-side HAL payload.[14][56]
A stock Android boot image with its original ramdisk is not a Sailfish boot image: hybris needs its own initramfs/boot path.[14][56]
Preserve this distinction when importing an already-built kernel.[14][56]

### E. Package, build middleware, compose image

Within the Platform SDK and the Android-root layout expected by HADK:

```sh
rpm/dhd/helpers/build_packages.sh --droid-hal
rpm/dhd/helpers/build_packages.sh --configs
rpm/dhd/helpers/build_packages.sh --mw
rpm/dhd/helpers/build_packages.sh --gg
rpm/dhd/helpers/build_packages.sh --version
export RELEASE=5.2.0.22
export EXTRA_NAME=-wayne1
rpm/dhd/helpers/build_packages.sh --mic
```

These are upstream helpers, not invented wrappers. `--droid-hal` creates runtime/devel/kernel-related RPMs; `--configs` packages device overlays and dependency metapackages; middleware and GStreamer integration then build against that device adaptation.[15][18]
MIC consumes the resulting repositories and kickstart to generate the installable rootfs/image.[15][18]

For the split CI design in section 5, make each stage's inputs self-contained first.[56]
The droid-hal spec reads Android source headers, version files, kernel output metadata and, for Android 10–14, selected Soong/Bionic intermediate paths: **copying just `system/` and a boot image is not generally sufficient for packaging**.[56]

### F. Bring up observability before UI

Validate initramfs → mounted Sailfish root → systemd → Android HAL init with USB-network/SSH or the documented early debug path before enabling Lipstick.[14][20][23]
Separate Android `servicemanager`, `hwservicemanager`, `vndservicemanager` from services deliberately replaced by Sailfish.[14][20][23]
The old Mi A2 overlay disables SurfaceFlinger, Android netd and many framework services; those overrides must be reconsidered for the chosen base, not copied as a permanent blacklist.[14][20][23]

## 1.4 What actually breaks across 4.x → 5.x

A **documented real 5.2 migration regression**, rather than a hypothetical ABI concern: Jolla reported on 13 August 2026 that audio-routing changes for the new Jolla Phone had broken other devices and delayed the general 5.2 rollout.[84]
That statement predates the later 5.2.0.22 all-device release; it does not prove the regression remains in .22, but it justifies explicit speaker/headset/in-call routing regression tests on a community port.[8][84]

There are **two independent migrations**: updating Sailfish against an existing BSP, and replacing that BSP.[19]
Do one at a time wherever possible.[19]
The upstream upgrade instructions say to update/recreate the SDK target, rebuild adaptation packages and test a new image; they do not say that an SFOS major upgrade requires replacing all Android blobs.[19]

| Boundary | Concrete failure mechanism | Mitigation / verification |
|---|---|---|
| Old packaging → current distribution | Stale patterns, unavailable dependencies, outdated helper submodules or specs. Patterns-to-metapackages migration was already necessary after 3.4.[23] | Current templates, explicit package resolution, clean target for 5.2; don't reuse an old RPM repository as if ABI-neutral. |
| Android 10 → 11/13 | Bionic/APEX/runtime paths and linker namespaces change; new droid-hal packaging contains version-specific handling.[56] | Keep matching Bionic/libhybris headers and runtime files; diagnose missing symbols/namespaces before changing kernel drivers. |
| Android radio stack → current oFono plugin | Old `ofono-ril-binder-plugin` transports libgrilio RIL requests; newer `ofono-binder-plugin` replaces the RIL plugin and uses different configuration.[29][30][63] | Port settings deliberately; don't install both competing backends or assume `ril_subscription.conf` configures the new backend. |
| Legacy device layout → retrofit dynamic layout | Old hardcoded block mappings and mounts cannot automatically resolve logical partitions or EROFS.[14][76] | Add logical-device activation/mount handling or a reviewed extracted BSP-image strategy; test before HAL startup. |
| 64-bit Sailfish → mixed Android HALs | A 32-bit camera stack cannot be loaded into an arbitrary 64-bit process; wayne's 4.19 tree explicitly requests 32-bit QTI camera.[75] | Preserve arm32 dependencies and choose the proper media-service process architecture. |
| Old workarounds → current service set | Duplicate or disabled services, missing pseudo-netd, audio passthrough waits, display startup races.[20][43][61] | Reproduce one symptom at a time; document which process owns each hardware function. |

**Feasibility conclusion:** there is no demonstrated SFOS-version or SDM660 instruction-set wall. There is an unverified combination of legacy BSP compatibility, a custom kernel, logical partitions, current middleware and tight CI resources. Reachability of a 5.2 UI is plausible; “already solved by the Mi A2 port” is not supported.[39][65][75]

---

# 2. libhybris and the SDM660 HAL integration

## 2.1 Correct graphics architecture: fbdev is the scanout backend, not the entire renderer

For this downstream design the intended chain is:

```text
Sailfish apps → Qt → Lipstick (Wayland compositor)
  → qt5-qpa-hwcomposer-plugin / libhwc2 compatibility
  → libhybris EGL/GLES + Qualcomm gralloc/mapper/allocator/HWC
  → /dev/kgsl-3d0 + /dev/ion + MDSS framebuffer/display interfaces
  → panel
```

This combines Sailfish's documented HWC2/binder graphics chain with wayne's inspected `TARGET_USES_HWC2`, ION and mapper settings.[1][75]
**Do not enable mainline DRM/freedreno and expect it to replace KGSL while retaining these Android blobs.** That would be a separate kernel/driver/userspace port, outside this plan.[1][75]

The earlier Mi A2 manifest declares `IComposer@2.1`, allocator 2.0 and a camera provider; its Sailfish compositor uses `EGL_PLATFORM=hwcomposer`, `QT_QPA_PLATFORM=hwcomposer`, `QPA_HWC_IDLE_TIME=5`, `QPA_HWC_BUFFER_COUNT=3`.[20][52]
Those values are precedent and tuning candidates, not universal requirements or measured optimal wayne values.[20][52]

**First graphics diagnostic ladder (proposed):**

1. Confirm that composer/allocator/mapper services register and that their process bitness/dependencies match the vendor set.
2. Check KGSL/ION/framebuffer node access as both root and the compositor user; make permissions persistent through udev/device configuration, not repeated ad-hoc chmod.
3. Inspect EGL renderer strings and prove a small QML/HWC compositor can draw before debugging Lipstick's full shell.
4. Test blank/unblank, orientation and fence completion, then browser and video buffer import.
5. Compare frame pacing before/after the Mi A2 idle/buffer-count tuning.

HADK FAQ warns that `test_hwcomposer` alone is not a reliable HWC success criterion and suggests a minimal QML compositor when that test is misleading.[23]
It also documents Adreno quirks for black gallery/browser content; apply quirks only when the corresponding failure is reproduced.[23]

## 2.2 HAL-by-HAL worklist and evidence from Mi A2

| Function | Required bridge / ownership | Mi A2 precedent and likely wayne blocker |
|---|---|---|
| Display/GPU | libhybris EGL/GLES, HWC2 QPA, matching Qualcomm gralloc/mapper/allocator and sync fences.[1][75] | HWC compositor config exists, but README records initial black/blank screen and a power-cycle workaround. A drawing shell is not proof of reliable display-power control.[3][20] |
| Media decode/encode | GStreamer `gst-droid` → libhybris → `droidmedia` → mini media services → Android codecs.[1] | Mi A2 ships codec configs, GStreamer/droid packages and VIDC udev rules; recording could break the camera until reboot.[3][20][61] Validate playback and encode independently. |
| Camera | Camera provider HAL + correct media-service bitness, camera configuration and audio-service compatibility.[1][75] | Mi A2 has per-camera `gstdroidcamsrc` config and `jolla-camera-hw.txt`, not a generic camera guarantee. Android 13 wayne explicitly needs 32-bit QTI camera; preserve its dependencies.[20][75] |
| Audio / calls | PulseAudio + droid/HIDL modules, routing policy, Qualcomm mixer/calibration files and audiosystem passthrough.[1][61] | Mi A2 includes ACDB data and a `BT_SCO=on` workaround. Silent calls can be an audio-routing issue after radio call control already succeeds.[16][20] |
| Sensors | `sensorfw` binder adapter → Android sensors service; correct sensor selection and power behavior.[1] | Mi A2 explicitly enables acceleration, ALS, compass, gyro, rotation, step counting and proximity in its sensor override.[20] Check correct axes, batching and suspend wakeup. |
| GNSS/GPS | Geoclue hybris provider → GNSS HIDL, plus vendor location firmware/services.[1] | Mi A2 requires `geoclue-provider-hybris`; common vendor list includes `loc_launcher`, `xtra-daemon`, GNSS libraries and related services.[54][61] Test actual cold fix, not just service registration. |
| Lights / brightness | MCE via kernel nodes or libhybris lights/display bridge.[1] | Mi A2 requires `mce-plugin-libhybris`; the new wayne tree has device-specific light code. Backlight, notification LED and camera torch must be tested separately.[61][71] |
| Vibrator/haptics | Prefer Sailfish's native vibrator path that matches the kernel; Android service may still be required for Waydroid.[5][16] | Mi A2 uses `ngfd-plugin-native-vibrator` and `qt5-feedback-haptics-native-vibrator`.[61] Do not disable the Android vibrator service if the selected container startup needs it. |
| Bluetooth | BlueZ + VHCI/bluebinder + Android Bluetooth HAL on binderized BSPs.[1][23] | Mi A2 README needs repeated manual `bluebinder`; overlay adds delayed service restart. That is an unresolved startup/ordering warning, not a clean fix.[3][20] |
| Fingerprint/TEE | Separate binder fingerprint integration and device-lock policy.[1] | Mi A2 uses community fingerprint and fake-crypt packages with home encryption commented out. This is **not** evidence of secure disk encryption or usable key attestation.[61] |

**Likely difficulty ranking (engineering judgment):** graphics startup/fence compatibility and camera/media process/ABI issues are the initial UI blockers; radio + audio routing + IMS are the daily-driver blockers; sensor/GNSS/light integration is usually more tractable once Android HAL init is healthy.[1][3][16]
The ranking is based on the actual archived failures and the documented bridge boundaries, not a measured wayne bug distribution.[1][3][16]

### Media-specific root-cause discipline

The official subsystem guide documents two distinct causes of black/hung camera operation: missing dummy AudioFlinger passthrough, and an incompatible camera HAL version (for which `FORCE_HAL:=1` is a possible targeted test).[16][43]
A more recent legacy Qualcomm port reports camera-recording deadlock due to missing `media.audio_flinger` plus an oversized advertised video mode.[16][43]
These are useful hypotheses for wayne, **not proven explanations of Mi A2's old recording bug**.[16][43]

Start with conservative, HAL-supported still/recording modes. Verify camera reopen after failed recording, both camera directions, audio capture and encoder buffer release. Do not claim the secondary rear sensor or vendor computational-photo features work merely because the logical rear camera opens; this is a proposed acceptance distinction.

## 2.3 Missing-symbol triage — no repeat of the completed kernel audit

These conclusions come from **the named downstream source's Kconfig/Makefile**, not from assuming every unset-looking defconfig entry is absent in the resolved kernel. The CI-produced resolved `.config` and runtime device behavior remain the acceptance evidence.[46][47][57]

| Questionable symbols | Actual significance for this project |
|---|---|
| `MEMFD_CREATE` | `fs/Kconfig` defines it as **`def_bool TMPFS || HUGETLBFS`**. It can be enabled without any defconfig line; verify resolved config and an actual `memfd_create`/sealing test. Waydroid's troubleshooting requires binder and **either ashmem or memfd**, so supplied working ashmem is already a route, though selected modern userspace may use memfd.[57][60] |
| `SYNC`, `SYNC_FILE`, `ANDROID_SYNC_FENCE` | **`FB_MSM_MDSS` selects `SYNC_FILE` in this exact tree**. Therefore the supplied MDSS configuration explains why an explicit `SYNC_FILE=y` line can be absent. Do not graft obsolete Android sync symbol names into 4.19 without checking they exist. Real HWC/gralloc fence exchange is the functional test.[46][67] |
| `SW_SYNC` | Optional software synchronization validation driver; defaults off, depends on `SYNC_FILE` and `DEBUG_FS`, and is documented for test/debug. Only add if a shipped HAL demonstrably opens/requires its interface; not a blanket libhybris requirement.[67] |
| `DMA_BUF` / `ION_MSM` | `ION` selects **`DMA_SHARED_BUFFER`**, the relevant kernel symbol; there is no need for a fictional `CONFIG_DMA_BUF=y` fix. This tree's ION Makefile includes the Qualcomm `msm/` implementation directly under `CONFIG_ION`; the absence of an `ION_MSM` line is not proof the MSM allocator is absent. Validate heap names/IDs and allocation/import against the blobs.[47][69] |
| `ANDROID_LOW_MEMORY_KILLER` | Do not make the historical in-kernel Android LMK a Sailfish prerequisite. The archived adaptation actually disables Android `lmkd`, showing that host and Android memory-management ownership is deliberate. Define and test a host memory-pressure policy plus the selected Waydroid userspace policy; changing container/cgroup settings can change that policy.[20] |
| `CGROUP_PIDS`, `CGROUP_CPUACCT` | Real optional controllers with no default-y in the inspected `init/Kconfig`. Recommended for process limiting/accounting if the chosen LXC/Android config requests them; their absence is not by itself proof no container can boot. Verify the actual cgroup mounts and LXC config and enable the requested controllers.[48] |
| `NETFILTER_XT_TARGET_MASQUERADE` | The downstream IPv4 Kconfig uses **`IP_NF_TARGET_MASQUERADE`**, already supplied as on; it selects its NAT support. Missing a differently named symbol is not a missing IPv4 MASQUERADE implementation.[68] |
| `NF_TABLES_INET`, `NFT_MASQ`, `NFT_NAT` | Separate nf_tables expressions/family support. Needed if using the corresponding nftables rules, **not automatically required when using the existing legacy iptables path**. `NF_TABLES=y` alone does not enable them.[50][59] |
| `QCOM_QRTR`, `RPMSG`, `QCOM_GLINK_SSR`, `QCOM_RMTFS_MEM` | Use actual transport/binding names, not a mainline-shopping list. QRTR is the relevant supplied symbol; the inspected QCOM SMD RPM option itself depends on RPMSG, so absence of an RPMSG defconfig line cannot settle runtime support. RMTFS/GLINK-SSR requirements depend on downstream versus mainline modem architecture; see section 4.[49] |
| `DRM` | Not a requirement for this fbdev/KGSL/libhybris route. Keep the proven downstream graphics ABI; a mainline DRM replacement is out of scope.[1][75] |
| `PHY_QCOM_USB` / `USB_FUNCTIONFS` | Do not add generic names from another kernel. In this tree configfs FunctionFS is **`USB_CONFIGFS_F_FS`**, selecting `USB_F_FS`; enable if the chosen MTP/ADB/gadget integration uses it. USB networking needs its actual gadget function and PHY/device-tree binding, not merely `USB_CONFIGFS=y`.[51] |

**One additional targeted Waydroid check:** the Sailfish packaging and upstream 1.6.3 network script specifically use `NETFILTER_XT_TARGET_CHECKSUM`, mangle/UDP matching and DHCP/DNS forwarding.[5][59]
This option was not covered by the provided “on” list.[5][59]
Verify the resolved support rather than suppressing the failure as the permanent solution; a missing CHECKSUM target can abort the entire network setup.[5][59]

---

# 3. Waydroid on Sailfish: integration, graphics coexistence and application limits

## 3.1 Select a version tuple, not just “latest Android”

As retrieved, latest upstream Waydroid is **1.6.3**; releases from 1.6.0 onward require **gbinder-python ≥1.3.0**, otherwise a notification with an image can crash the session manager.[9]
Updating only the Waydroid Python package in an old Sailfish packaging tree is therefore insufficient.[9]

Live official ARM64 OTA metadata returned these newest entries at research time:

| Channel | Newest returned artifact | Meaning |
|---|---|---|
| System VANILLA | `lineage-20.0-20260927-VANILLA-waydroid_arm64-system.zip`.[78] | Official Android 13 system candidate. |
| Vendor HALIUM_13 | `lineage-20.0-20261022-HALIUM_13-waydroid_arm64-vendor.zip`.[79] | Candidate for an Android 13 host-BSP integration. |
| Vendor HALIUM_11 | `lineage-18.1-20260402-HALIUM_11-waydroid_arm64-vendor.zip`.[80] | Older vendor family; do not assume interchangeable with HALIUM_13. |
| Vendor HALIUM_10 | `lineage-17.1-20260402-HALIUM_10-waydroid_arm64-vendor.zip`.[81] | Older vendor family used in some legacy-port instructions. |
| Vendor MAINLINE | `lineage-20.0-20261022-MAINLINE-waydroid_arm64-vendor.zip`.[82] | Mesa-oriented path; not automatically hardware-accelerated on downstream KGSL. |

**Recommendation:** for the conditional Android 13 BSP, first validate 1.6.3 + current official arm64 Lineage 20 system + HALIUM_13 vendor integration. Pin the metadata and downloaded image hashes. If choosing Android 10/11 instead, reselect and validate the complete image/backend combination; “latest package” does not make a mismatched graphics ABI compatible.[33][58][79]

## 3.2 What community Sailfish integration actually provides

The Sailfish community packaging provides `waydroid`, `waydroid-settings` and `waydroid-runner`.[5]
Settings can start/stop the systemd-managed session; runner starts it with a dedicated UI.[5]
Full UI is recommended.[5]
The upstream Sailfish packaging documents a Lipstick reopen issue for the direct UI and expects the runner's nested Wayland compositor to add overhead.[5]

A current hybris setup example uses Chum packages, separate binder devices, an EGL/vendor-library overlay and HALIUM images.[32]
Its reported test is **Xperia 10 IV / Adreno 619 / SFOS 5.1 / Waydroid 1.4.3**, not SDM660 or 1.6.3.[32]
Use it to understand integration failure mechanisms, not as proof the script is safe to execute unchanged on wayne.[32]

Proposed ownership diagram:

```text
Host Sailfish/systemd
 ├─ Android HAL environment: host binder/vndbinder/hwbinder
 │   └─ Qualcomm composer/allocator/radio/audio/sensor services
 ├─ Lipstick: physical display owner and Wayland compositor
 ├─ oFono + ConnMan: physical modem and mobile-data ownership
 └─ Waydroid LXC
     ├─ separate binder/vndbinder/hwbinder contexts
     ├─ Android framework + app SurfaceFlinger
     ├─ Waydroid hwcomposer → host Wayland / android_wlegl
     └─ selected host-HAL bridge where required, not wholesale service takeover
```

This separation is consistent with the upstream Sailfish architecture, the community binder requirements and the HALIUM graphics design. The Waydroid SurfaceFlinger is legitimate **inside the container**; host Android SurfaceFlinger must not compete with Lipstick for physical composition.[1][32][65]

## 3.3 Kernel/runtime checklist beyond the supplied audit

1. **Three separate binder contexts for Waydroid.** Provide `puddlejumper`, `vndpuddlejumper`, `hwpuddlejumper` or explicitly configured equivalent binderfs nodes. `binderfs=y` is not proof that distinct nodes were allocated and mounted correctly. Upstream 1.6.3 can otherwise discover the host's ordinary `binder` nodes; its HALIUM path deliberately excludes those ordinary host names.[5][58]
2. **Container primitives and cgroups.** Namespaces, bridge/veth and device access already largely exist per the supplied audit. Check the actual LXC runtime's requested controllers, mount/loop/filesystem operations, device allowlists and shared-memory mechanism. Inspect `lxc-checkconfig` and LXC logs; do not blindly force a newer cgroup-v2 layout on a legacy Android BSP.[34][48][60]
3. **Memory and fences.** Keep ashmem for old HAL users; validate memfd defaults rather than adding redundant symbols. MDSS/ION select the needed common fence/buffer infrastructure, but GPU buffer import must still pass on-device tests.[46][47][60]
4. **Network backend.** Upstream 1.6.3 defaults `LXC_USE_NFT=false`, prefers `iptables-legacy`, creates `waydroid0`, enables IPv4 forwarding and starts its own dnsmasq. Make these rules coexist with ConnMan/tethering and host DNS. If selecting nft instead, implement its required kernel expressions and family support.[50][59]
5. **Host HAL services.** Enable the Android vibrator service if required; preserve consistent allocator/mapper service declarations. Map only required device nodes and libraries. Do not export modem control or entire sensitive host filesystems to arbitrary container apps.[5][32]

The public Sailfish packaging's old libgbinder protocol configuration is required only for libgbinder <1.1.20 according to its README.[5]
Query installed versions rather than assuming SFOS 5.x still has the 4.4-era 1.1.18 limitation.[5]
For every selected container image, verify the protocol actually used by the configured nodes.[5]

## 3.4 fbdev/KGSL graphics coexistence — where most false starts happen

The HALIUM model can expose host allocator services through a **separate host-hwbinder bridge**, load compatible host Adreno EGL/GLES/mapper libraries in the container, and submit buffers to Lipstick using hybris's `android_wlegl`.[32][52][83]
The current example's particular allocator 4.0 setup is device-specific; the wayne manifests inspected here advertise older composer interfaces.[32][52][83]
Negotiate the interfaces actually present rather than copying those versions literally.[32][52][83]

Do **not** overlay the phone's physical-display hwcomposer into Waydroid simply because it fixes native graphics: a published legacy-port setup warns this causes SurfaceFlinger to request hardware DEVICE composition and produces a permanently black container window.[65]
Waydroid must retain its own host-Wayland compositor HAL.[65]

If a MAINLINE image tries GBM/Mesa while the host exports Qualcomm Adreno binaries, initialization can fail with no EGL implementation.[32]
If host vendor libraries override container core runtime libraries, symbol/version mismatches can instead crash the HALs.[32]
The Xperia integration documents both classes of failure; wayne needs its own narrowly reviewed library allowlist and VINTF/mapper checks.[32]

## 3.5 SDM660 performance: known evidence versus expectation

**Unknown:** no reliable, current measured FPS, RAM overhead or battery-life dataset for **this exact wayne + SFOS 5.2 + Waydroid 1.6.3** combination was found. Do not quote near-native percentages or promise a frame rate.

Evidence-backed concerns are nested compositor overhead, direct-UI lifecycle issues, software-rendering fallback, and vendor-buffer/ABI compatibility.[5][32][74]
SDM660 has a real Adreno 512 driver path, but that alone does not prove the container uses it.[5][32][74]

Proposed measurement matrix: native UI idle; Waydroid booted idle; app launch; scrolling/video; backgrounding; screen-off; native modem data; Wi-Fi ↔ mobile-data switch; container stop/restart. Record renderer strings, frame times, RSS/cgroup memory, swap/zram activity, temperature, CPU/GPU load and battery drain. Test the handset's actual RAM variant, not a spec-sheet maximum. Start with Waydroid **off by default** and limit background apps until these tests pass.

## 3.6 Google Play Integrity and banking: a hard product constraint

Waydroid's GApps documentation describes registering an Android ID to remove the initial **Play Protect uncertified-device** warning.[25]
That registration is **not** a Play Integrity hardware-attestation solution.[25]

Google defines `MEETS_DEVICE_INTEGRITY` as a genuine certified Android device; on Android 13+ it includes hardware-backed proof of a locked bootloader and a certified manufacturer OS image. `MEETS_STRONG_INTEGRITY` on Android 13+ additionally requires recent updates for all relevant partitions.[26]
These conditions are not created by running a container on an unlocked Sailfish phone.[26]

Consequently, **do not promise banking, payment, corporate-authentication or DRM-sensitive apps that require device/strong integrity**.[25][26]
Some individual apps may work if their server policy is less strict, but success can disappear after an app/server update.[25][26]
Installing GApps, microG, a newer Waydroid image or changing in-container properties does not establish the missing manufacturer trust chain.[25][26]
Use an approved browser flow or a separate supported phone when a critical institution requires it; do not treat attestation bypass hacks as this port's definition of done.[25][26]

---

# 4. Native modem/RIL — the finish line

## 4.1 Correct the proposed stack: neither “libril alone” nor “libhybris-connman”

Sailfish owns native cellular state through **oFono**.[1][29][30]
Its documented mobile-data path is **ConnMan (`sailfish_ofono`) → libgofono → oFono**.[1][29][30]
The older Android radio path is oFono RIL → libgrilio → socket/rild or `ofono-ril-binder-plugin` → libgbinder-radio/libgbinder → Android `IRadio`.[1][29][30]
Current `ofono-binder-plugin` is a distinct replacement for the older RIL-plugin architecture.[1][29][30]
There is not a documented `libhybris-connman` component connecting ConnMan directly to the Qualcomm modem.[1][29][30]

For the inspected Android 13 wayne candidate:

```text
Native Sailfish Phone / Messages / connection UI
  → Sailfish telephony middleware / D-Bus
  → oFono + selected binder radio plugin
  → android.hardware.radio@1.4::IRadio/slot1, slot2 (actual manifest)
  → Qualcomm qcrild + vendor RIL/QMI libraries
  → downstream Qualcomm IPC + modem firmware

Mobile data: ConnMan → oFono data context → vendor data stack
  → rmnet/IPA kernel interfaces → LTE network

Voice audio: call state/policy → PulseAudio droid routing
  → audio HAL / Qualcomm ADSP + codec
```

Radio interface version 1.4 and two slots are in the candidate manifest; Qualcomm RIL/QMI/data components appear in the related SDM660 vendor sources.[54][83]
Neither fact proves actual registration or audio under Sailfish.[54][83]

**Do not replace this with ModemManager as a quick fix.** A native QMI/raw modem rewrite would need integration with Sailfish's existing telephony API, data control, voice and SIM behavior.[1][40]
It is a different project, whereas the established Sailfish interfaces already speak Android radio HALs.[1][40]

## 4.2 What SDM660 actually needs below oFono

| Component / layer | Why it matters | What must be demonstrated |
|---|---|---|
| Modem firmware and persistent calibration/NV | The host RIL cannot operate a modem whose firmware is missing or whose device-specific storage is inaccessible. HADK explicitly calls for firmware/modem partition and daemon-order comparison against Android.[16][23] | Correct firmware mounts/search paths and preserved device-unique radio storage; no firmware authentication/loading/SSR failure. |
| Qualcomm subsystem loader / shared memory / GLINK or SMD transport | Carries communication with remote firmware. Mainline and downstream variants are not interchangeable merely because names resemble each other.[49] | The actual driver/device-tree bindings and user-visible endpoints used by the known-good Android base are present. |
| QMI + IPC router / QRTR | QMI is the service protocol; QRTR is one transport/service-discovery route. The supplied QMI helper option is a kernel helper, not a userspace RIL implementation.[49] | Vendor libraries can discover/connect to required services. The archived SDM660 init starts `vendor.qrtr-ns`; retain the necessary namespace/security setup for the chosen BSP.[53][54] |
| Remote filesystem service | Qualcomm's modem may require storage RPC servicing. Archived common init launches **vendor `rmt_storage`**.[53] | Match its expected block paths, privileges, shared-memory ABI and startup order. Do not start competing storage servers. |
| `QCOM_RMTFS_MEM` | The inspected Kconfig describes the upstream remote-filesystem memory driver and advises it for modem remoteproc.[49] | Needed **only if the actual chosen modem/RMTFS route uses that device/binding**. Its absence is not automatically a bug in a downstream `rmt_storage` route. |
| `QCOM_GLINK_SSR`, `RPMSG` | These options describe specific remoteproc/RPMSG restart plumbing; the Kconfig dependency chain is explicit.[49] | Identify the existing downstream SSR/transport implementation first. Don't enable an unused parallel framework and call that modem bring-up. |
| IPA + rmnet data/control | Data packets need a working kernel/vendor data path after radio registration. Related SDM660 blobs include `netmgrd`, `libdsi_netctrl`, netmgr/rmnet libraries and data configuration.[54] | A real data interface, negotiated address/MTU/DNS and traffic, not just LTE signal bars. Supplied IPA support is necessary context, not a sufficient success criterion. |
| `qcrild`, vendor RIL, data daemons, properties | Vendor userspace turns radio HAL requests into Qualcomm behavior; Android init properties and runtime directories are part of its contract.[53][54] | No missing library/namespace/property/permission dependency and stable HAL service registration. |
| Audio calibration and DSP routing | Radio call state can work while earpiece/mic audio fails.[16][20] | Two-way audio on earpiece, speaker and supported headset paths; correct muting, volume and proximity. |

**Key distinction:** do not install mainline `rmtfs`/QRTR daemons merely because they are open source while also retaining the vendor equivalent.[49][53][54]
The first experiment should reproduce **the already-working downstream Android firmware + service topology**.[49][53][54]
Moving to upstream remoteproc/QMI networking may be valuable later but expands scope substantially.[49][53][54]

## 4.3 What the Mi A2 and wayne prior art actually establish

The Mi A2 adaptation's metapackage explicitly requires **`ofono-ril-binder-plugin` and `dummy_netd`**.[61][62]
Its `ril_subscription.conf` names binder services `slot1` and `slot2`, enables data profiles and disables the empty-PIN query.[61][62]
This is actionable implementation precedent for native radio integration, not a modem status report.[61][62]

The UBports **actual wayne** repository also contains binder-slot oFono configuration, but with **`SetRadioCapability=off`**, whereas Mi A2 sets it **on**.[22][62]
This disagreement is valuable: cross-slot radio-capability switching is a device/BSP-specific behavior, not a knob to copy from the closest sibling.[22][62]
Start with one SIM and test each option against logs.[22][62]

The archived Mi A2 README's failure list centers on Bluetooth, recording, display and touch; it does **not** supply a comprehensive carrier/radio validation matrix.[3][39][61]
Its Android 10 release is non-booting.[3][39][61]
Therefore the honest conclusion is: **strong architectural and configuration precedent, no verified claim from this research that a released hybris-17.1 Mi A2 build solved all native data/SMS/calls, and no proof of wayne VoLTE**.[3][39][61]

There is stronger adjacent evidence that the approach is viable: the wayne Android 13/4.19 ROM author reports working RIL, and a separate current legacy Qualcomm Sailfish 5.1 port reports tested mobile data, CSFB calls, SMS, DTMF and USSD while still investigating VoLTE.[43][72]
This supports feasibility of the architecture but cannot transfer a device/carrier-specific result.[43][72]

## 4.4 Step-by-step native radio bring-up

**Run every test with Waydroid stopped.** The following ordering is a proposed diagnostic protocol based on upstream cellular bring-up guidance and the real radio interfaces above.[16][40]

### Gate R0 — healthy firmware and vendor stack

- Compare kernel modem boot messages and Android radio log against the known-good ROM, including normal errors that are also present there.
- Check actual radio process names (`qcrild` as well as legacy `rild`), mount paths, permissions and IPC discovery services.
- Trace missing dependencies and startup properties before repeatedly restarting oFono. A running qcrild process is not proof that its modem channel is ready.[16][53][54]

### Gate R1 — HAL registration and plugin selection

- Enumerate available radio and radio-config services and compare with the manifest. A declared service is not proof it registered.
- For a **controlled legacy baseline**, use `ofono-ril-plugin` + `ofono-ril-binder-plugin` and reviewed `ril_subscription.conf` semantics, following the archived integration.
- For the **preferred current architecture**, build/install `ofono-binder-plugin` with matching dependencies and use `binder.conf`/`binder.d`. Do not expect old `ril_0` configuration to apply automatically.[29][62][63]

Minimal **current-plugin configuration candidate**, not a tested wayne fix:

```ini
[Settings]
Device=/dev/hwbinder
ExpectSlots=slot1,slot2

[slot1]
radioInterface=1.4
emptyPinQuery=false

[slot2]
radioInterface=1.4
emptyPinQuery=false
```

All keys above exist in the inspected current-plugin configuration; the candidate interface version comes from the wayne manifest. `ExpectSlots` addresses the documented race where oFono starts before radio services.[29][63][83]
Verify negotiated HAL support in logs and revise per slot if necessary. `emptyPinQuery=false` avoids a vendor implementation consuming a PIN retry when queried with an empty PIN.[29][63][83]

Do not repeatedly enter SIM PIN/PUK during debugging. First test a spare SIM whose PIN state is known; enabling airplane mode or temporarily selecting a different RAT is safer than corrupting calibration or erasing modem state. This is a proposed safety rule, not a workaround guarantee.

### Gate R2 — SIM, registration and SMS

Use `ofono-tests`/D-Bus introspection to check modem existence, powered/online state, SIM presence/PIN state, operator and RAT.[16]
HADK documents `/usr/lib/ofono/test/list-modems` and radio logcat as starting diagnostics.[16]

Then verify outgoing and incoming SMS, multipart/unicode messages, delayed delivery after suspend, delivery acknowledgment behavior and persistence after reboot. Test both SIM slots separately before DSDS switching. These are proposed acceptance tests: a signal icon or one successful outbound SMS does not close this gate.

### Gate R3 — packet data and the netd dependency trap

- Verify APN, authentication and IP family/profile in oFono's data context; observe the vendor setup-data-call response.
- Verify the actual rmnet interface, address, MTU, routes and DNS on the host; then traffic from the **native Sailfish browser**.
- If `netmgrd` waits for Android netd/framework services that Sailfish intentionally disables, provide the **specific required shim/service contract** and let ConnMan retain network policy ownership. The Mi A2 dependency on `dummy_netd` is direct precedent; a current legacy Qualcomm port also documents a no-op Netd HAL to unblock netmgrd. A pseudo-netd is not a general replacement for all networking behavior.[43][61]
- Test reconnection after screen-off, airplane mode, temporary coverage loss, SIM data-slot switch and Wi-Fi → LTE transition. An IP address without successful native DNS/HTTPS is not “mobile data works.”

### Gate R4 — circuit-switched call control and audio

Test outgoing/incoming call, ringback, accept/reject/hangup, DTMF, mute, volume, speaker/earpiece and supported headsets; compare network RAT before/during/after the call.[16]
If calls connect but are silent, diagnose audio policy/calibration/DSP separately from the radio request path.[16]
HADK explicitly points to audiosystem-passthrough dummy AudioFlinger for certain silent-call cases.[16]

Test an incoming call and SMS after a long screen-off interval. A phone that rings only while awake is not a finished modem port. Do not place unsolicited emergency test calls; emergency-number/call routing validation requires the appropriate operator/test arrangement.

### Gate R5 — IMS/VoLTE and LTE SMS, a separate research track

The inspected wayne Android 13 manifest exposes **`vendor.qti.hardware.radio.ims@1.6::IImsRadio/imsradio0` and `imsradio1`**: this is **HIDL**, not the newer AIDL interface.[54][83]
The archived SDM660 vendor list also contains IMS daemons and `ims.apk`.[54][83]
Android normally supplies framework components around these; Sailfish needs the relevant initialization and call-control functionality without merely starting an APK in isolation.[54][83]

A public current Qualcomm IMS extension exists for **AIDL** QCRIL, and its README explicitly limits that interface. It cannot be assumed binary/protocol-compatible with wayne's HIDL 1.x IMS. HIDL-derived implementations exist in UBports/community forks; inspect source and supported interface versions, not just a stale README that still says “demonstration.” The karatep fork has actual IMS call/SMS source files but its port still reports registration difficulty. No retrieved evidence proves it completes wayne/carrier VoLTE.[31][43][66]

Required research/test chain:

1. Preserve and identify the **working Android modem firmware/carrier MBN profile** and prove Android VoLTE with the same SIM/location.
2. Observe the host vendor IMS HAL's real registration, service status and configuration requests under Android; identify which requests are normally driven by the Android framework.
3. Implement/adapt a **HIDL-compatible oFono IMS extension** for that service version and configure it for the selected binder plugin. Do not copy an AIDL-only extension unchanged.[31][63][83]
4. Verify IMS registration, IMS APN/bearer, outgoing/incoming IMS calls, hangup/ringback/audio, SMS-over-IMS where required, suspend delivery and recovery from loss of LTE.
5. Confirm a successful call **stays on LTE**, using actual radio/IMS state, not just an icon or “VoLTE enabled” setting.

**Difficulty verdict:** native LTE data and ordinary SMS are credible goals after vendor-HAL bring-up; CSFB calling is credible where the carrier still provides a usable circuit-switched network; **VoLTE is achievable in some Qualcomm community adaptations but unproven on this device/BSP/carrier combination and may become an open-ended blocker**. An LTE-only network can make “data works, calls fail” an IMS/product limitation rather than a kernel deficiency.[43][63][83]

## 4.5 Evidence bundle and root-cause matrix

Collect persistent journal, kernel log, Android all/radio buffers, service-registration dump, oFono config/package versions, native IP/routing/DNS state and exact test timestamps.[16][41]
The official oFono logging guide covers radio debugging; redact phone numbers, IMSI/ICCID, IMEI, SMS bodies, credentials and other subscriber data before publishing logs.[16][41]

| Symptom | First layer to investigate | Bad shortcut to avoid |
|---|---|---|
| Radio HAL never appears | Modem firmware, init properties, linker dependencies, IPC service discovery and permissions.[16][53] | Rewriting ConnMan or enabling arbitrary QCOM symbols. |
| HAL appears, no oFono modem | Plugin mismatch, wrong config file, slot/service naming, start race.[29][63] | Repeated reflashing without collecting service registration. |
| Registered, no native data | APN/profile/IP-family result, netmgrd/shim dependency, rmnet and routing/DNS.[43][54][61] | Treating signal bars as successful packet data. |
| Call connects but no sound | PulseAudio/droid policy, passthrough, ACDB and audio HAL/DSP routing.[16][20] | Calling it a baseband/RIL failure without testing audio paths. |
| LTE data/SMS okay, voice fails | CSFB availability versus IMS/HIDL integration and carrier provisioning.[43][83] | Assuming the data bearer proves VoLTE support. |
| Only awake-state delivery works | Vendor power/indication handling, wakelocks, modem suspend/resume and oFono reconnection.[16][63] | Declaring daily-driver readiness from a desk test. |

---

# 5. Free GitHub Actions build strategy

## 5.1 Resource truth and non-negotiable limits

GitHub advertises **14 GB SSD** for standard Linux hosted runners, with public-repository x64 Linux runners listed as 4 CPUs/16 GB RAM.[35][37]
Standard public-repository hosted usage is described as free/unlimited, subject to service limits; each hosted job has a **6-hour** execution ceiling.[35][37]
Do not substitute paid larger runners or a rented machine into this plan.[35][37]

The normal official Xperia Android 11/13 workflows state approximately **300 GB build disk and 50 GB download**.[7][10][14]
HADK's much smaller source/output estimates refer to old Android versions and cannot be re-labeled as Android 13 measurements.[7][10][14]
A full AOSP/Lineage ROM build is therefore not the plan.[7][10][14]

A third-party cleanup action reports up to **31 GB reclaimed** on a historical Ubuntu image.[38]
That is evidence that deleting unused preinstalled SDKs can help, **not a promise of 31 GB on a current runner**.[38]
Keep advertised capacity, measured filesystem size and measured free space distinct.[38]

Cache is **10 GB per repository by default**, with unused entries removed after **7 days** by default and paid usage beyond the free threshold if a higher limit is configured.[35][36]
Free-plan artifact storage is listed as **500 MB**.[35][36]
Thus neither “cache the whole AOSP tree” nor “pass many multi-GB Actions artifacts for free forever” is a valid resource model.[35][36]

## 5.2 Proposed architecture: separate the large cold stage from cheap iteration

| CI job | Inputs | Outputs | Why it is separate |
|---|---|---|---|
| **K — existing kernel CI** | Fixed `adios-wayne` SHA/config and matching toolchain | Kernel, modules, DTB/DTBO as applicable, resolved config and provenance | Existing workflow is retained; do not rebuild kernel in every middleware job. Kernel/DTB/module consistency remains mandatory. |
| **A — Android adaptation cold stage** | Pinned reduced mer-hybris manifest, matching prebuilt Android BSP/blobs, kernel artifacts | `hybris-hal`/`droidmedia` payload and a **verified packaging-input bundle**; preferably droid-hal RPMs before export | Largest disk/time risk; runs only when Android-side inputs change.[14][56] |
| **B — Sailfish package jobs** | Pinned Platform SDK/one aarch64 target, droid-hal runtime/devel RPMs, config/middleware source | Config/version/libhybris/QPA/media/radio/Waydroid RPM repository | Cross-builds a bounded package set, not Android systemimage.[15][55] |
| **C — MIC image composition** | SFOS repositories + exact adaptation RPM repo/kickstart | Rootfs/installer image, package manifest and hashes | Does not need the Android checkout or its object tree.[18] |
| **T — device test report** | Release artifacts and checklist | Human-operated wayne results and sanitized logs | Cloud runners cannot validate the physical modem, display or suspend. |

**Important:** merely splitting “repo sync” and “compile” into different jobs does not reduce the compile job's need for a complete dependency graph on disk.[14][56]
Each fresh job restores/downloads its inputs and pays their decompressed disk cost.[14][56]
Split at real binary/RPM boundaries; do not advertise artifact transfer as distributed AOSP compilation.[14][56]

## 5.3 Disk cleanup recipe and budget gate

Proposed cleanup for an **ephemeral GitHub-hosted Ubuntu runner only**, before installing the pinned Android/Sailfish tools:

```sh
set -euo pipefail
df -h "$GITHUB_WORKSPACE"
sudo du -x -h -d1 /usr/local/lib /usr/share /opt 2>/dev/null || true
# Preinstalled app-development SDKs, not the source-tree NDK/toolchain:
sudo rm -rf /usr/local/lib/android /usr/share/dotnet /opt/ghc
sudo apt-get clean
# Only if the job will not need these preloaded images:
docker image prune -af || true
df -h "$GITHUB_WORKSPACE"
```

This is a deliberately narrower variant of the documented cleanup categories.[38]
Do not delete the runner tool cache by default, blindly purge all Java/Clang packages, or remove swap to gain disk while creating an untraceable OOM failure.[38]
If using a cleanup action, review and pin its commit and explicitly preserve tools needed later.[38]

**Proposed budget contract (not measured figures):** before job A, require enough free disk for the measured source checkout + Android output + packaging staging + a safety margin. Before B/C, require SDK/target + RPM cache + buildroot/image + download/archive overlap. Start with **4 GiB reserved headroom** and fail early if the plan cannot fit. Record free space after SDK setup, sync, compile, payload staging, archive creation and upload; transient duplicates often cause the real peak.

Use a machine-checked gate, for example, with the estimate derived from the last successful measured run rather than an arbitrary claim that “40 GB is enough”:

```python
import os, shutil
need = int(os.environ['MEASURED_STAGE_NEED_BYTES'])
reserve = 4 * 1024**3
free = shutil.disk_usage(os.environ['GITHUB_WORKSPACE']).free
if free < need + reserve:
    raise SystemExit(f'Insufficient stage budget: free={free}, need={need}, reserve={reserve}')
```

The initial measurement run must establish `MEASURED_STAGE_NEED_BYTES`; subsequent builds should record and compare their real peak rather than treating that estimate as a guarantee.

## 5.4 Is “just the hybris bits” cross-build feasible?

**Yes as a build target, not as a promise of tiny source requirements.** HADK's normal Android command is already `make hybris-hal droidmedia`, not a full ROM.[14][56]
This still invokes Android build-system dependency discovery and needs Bionic, Binder/HIDL libraries, media dependencies, headers and toolchains.[14][56]
Modern Soong can need projects for namespace/module discovery even when their final apps are not built.[14][56]

Apply these optimizations in order (proposed):

1. **Reuse the existing booting ROM's `system/vendor/product/system_ext` images** and firmware where legally possible; build only the patched compatibility/boot/media pieces. Do not rebuild an Android `systemimage` just to obtain proprietary blobs already installed on the phone.[14]
2. Use current-branch shallow sync, no tags/clone bundles and exact pinned manifest revisions; prune unrelated device families, tests, app packages and unused prebuilts **only after validating the dependency closure**. A hand-written tiny manifest is a bring-up deliverable, not something established by this report.
3. Prebuild kernel/modules in the existing small job. Import a matched artifact set through reviewed BoardConfig/build integration, keeping hybris initramfs assembly. Do not substitute the donor ROM's stock boot ramdisk.[14][56]
4. Bound `-j` to actual RAM; start `-j2`. Bound ccache to a small explicit size such as 2–3 GiB only after measuring its benefit; some Android compiler configurations may not use the cache as expected.
5. Package Android outputs **before deleting dependencies**. The inspected droid-hal include consumes source headers/version files, kernel metadata and selected Soong intermediate libraries. Build a manifest of every consumed path and prove packaging can replay from the exported bundle; otherwise keep packaging in the Android job.[56]
6. Delete Android source/intermediates only after that binary boundary is verified, then do not restore them in B/C. This is the major disk saving, not tarball compression alone.

**Bootstrap alternatives, in preference order:**

- Reuse a **working, precisely compatible existing droid-hal runtime/devel RPM set**, if one is found and its license/provenance permits it, then rebuild just configuration/middleware. **Unknown:** no such tested wayne/4.19/SFOS 5.2 package set was established here.
- Measure whether a pruned `hybris-18.1` candidate with proven kernel/vendor compatibility fits more easily than Android 13; do not downgrade the BSP blindly because the source is smaller.
- Reuse a suitable existing Android hybris/droidmedia payload and create reviewed Sailfish packaging around it. A stock Android ROM alone usually does not contain all Sailfish-specific patched media/boot pieces; no package source must be silently invented.[14][56]
- If the cold stage still exceeds the cleaned runner or six hours, **stop and report the constraint**. Under the stated no-server/no-local-builder rule, an independently produced compatible binary input or a genuinely smaller build closure is needed. Splitting a 100 GB tree into 10 GB caches does not make it build on a 14 GB filesystem.[35][36]

## 5.5 Cache, artifacts, licensing and reproducibility

- Use `actions/cache` for **disposable acceleration**, not the sole copy of a release. Cache key includes runner OS, SDK release, resolved manifest hash, toolchain and architecture; a separate bounded ccache can use carefully scoped restore keys. Cache entries are immutable for a given key, so rotating keys must remain within the total quota.[36]
- Do not put vendor blobs, unique device storage or credentials into public caches. Cache access includes certain PR/base/default-branch scopes; treat it as accessible build data, not secret storage.[36]
- Prefer a small audited transfer bundle or RPMs between jobs. Store large redistributable release deliverables as actual release assets after checking current GitHub terms/limits; don't use git branches as unbounded binary cache history. Apply explicit retention to small diagnostic Actions artifacts; verify account budget and storage before choosing a transfer mechanism.[35]
- Make the **system/vendor firmware prerequisites user-supplied or privately handled when redistribution rights are unclear**. HADK specifically forbids including commercial/proprietary Sailfish packages such as AppSupport, XT9 and proprietary codecs in community images without the necessary rights; Waydroid is not a license to redistribute those packages.[18]
- Emit a provenance record with every output: resolved repo manifest, all device/submodule SHAs, blob/image hashes, kernel SHA/config, toolchain ID, package versions, release number, partition assumptions, build logs and CI run URL. These are proposed acceptance requirements.

## 5.6 Concrete workflow outline

This outline deliberately names **scripts to implement**, not upstream commands that magically already exist. The upstream commands those scripts must run are listed in section 1.3. No workflow is claimed tested or dispatched by this research.

```yaml
name: wayne-sailfish
on:
  workflow_dispatch:
    inputs:
      rebuild_android:
        type: boolean
        default: false
      android_bundle_id:
        type: string
        required: true
permissions:
  contents: read
concurrency:
  group: wayne-sailfish-${{ github.ref }}
  cancel-in-progress: false
jobs:
  android:
    if: inputs.rebuild_android
    runs-on: ubuntu-22.04
    timeout-minutes: 350
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 1
          submodules: recursive
      - run: ci/cleanup-host.sh
      - run: ci/verify-locks-and-budget.sh android
      - uses: actions/cache@v4
        with:
          path: .cache/ccache
          key: wayne-android-${{ runner.os }}-${{ hashFiles('locks/android.lock') }}-${{ github.run_id }}
          restore-keys: |
            wayne-android-${{ runner.os }}-${{ hashFiles('locks/android.lock') }}-
      - run: ci/build-android-payload.sh
      - run: ci/verify-and-export-payload.sh
      - run: ci/publish-bundle.sh "${{ inputs.android_bundle_id }}"
  packages:
    needs: [android]
    if: ${{ !cancelled() && (needs.android.result == 'success' || needs.android.result == 'skipped') }}
    runs-on: ubuntu-22.04
    timeout-minutes: 350
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 1
          submodules: recursive
      - run: ci/cleanup-host.sh
      - run: ci/fetch-and-verify-bundle.sh "${{ inputs.android_bundle_id }}"
      - run: ci/install-platform-sdk-target.sh
      - run: ci/verify-locks-and-budget.sh packages
      - run: ci/build-sailfish-rpms.sh
      - run: ci/verify-and-publish-rpm-repo.sh
  rootfs:
    needs: packages
    runs-on: ubuntu-22.04
    timeout-minutes: 350
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 1
      - run: ci/cleanup-host.sh
      - run: ci/install-platform-sdk-target.sh
      - run: ci/fetch-and-verify-rpm-repo.sh
      - run: ci/verify-locks-and-budget.sh rootfs
      - run: ci/compose-and-verify-image.sh
```

Implementation obligations for the outline:

- Replace action tags with reviewed immutable SHAs when committing the real workflow. Never let untrusted fork PR code run a release-upload job with secrets.
- `build-android-payload.sh` runs the selected Android chroot, reduced sync, patches, `breakfast` and `make hybris-hal droidmedia`; it must stop early enough to publish useful logs before the job ceiling.[14][35]
- `verify-and-export-payload.sh` must either export complete tested packaging inputs **including the headers/APEX/Soong paths needed by the pinned spec**, or export finished droid-hal RPMs. A false “system-only” boundary is unacceptable.[56]
- `build-sailfish-rpms.sh` runs the required HADK helpers in the Platform SDK. If droid-hal RPMs were already produced, it imports them rather than pretending the full Android build tree is present.[15]
- Use an explicit reviewed output transport. The outline's publisher is not implemented; its authorization scope and costs must be chosen before running it. Keep repository-wide `contents: read`; grant write only to a separate approved publishing job if releases are chosen.
- A cold resource-spike run and a fresh-run replay from only published inputs are required before calling this CI strategy viable. No count of green middleware builds substitutes for that acceptance test.

---

# 6. Phased roadmap, effort and definitions of done

## 6.1 Planning assumptions and effort

The following are **engineering estimates**, not sourced completion-time promises: one developer comfortable with kernel/device-tree and C/C++ debugging; a physically accessible recoverable wayne; working USB/recovery; a spare SIM; and ability to test after every CI artifact. A newcomer or unreliable firmware/provenance can take much longer. Effort includes investigation, not just CPU build hours.

The nominal numbered phases below match the requested order, but **start a read-only modem/IMS feasibility spike during phase 0–1**. Otherwise it is possible to spend weeks polishing a Waydroid demo before discovering that the required carrier has no usable voice path. Finish phase 4 before claiming a pocket phone/modem product.

| Phase | Estimated active effort | Work | Definition of done / stop gate |
|---|---|---|---|
| **0 — kernel + BSP contract + CI feasibility** | **2–5 developer-days** | Keep supplied kernel audit; verify only questioned resolved symbols and runtime endpoints. Freeze known-good Android + kernel + radio baseline; record real partition layout; measure cleaned runner budget and dependency-closure spike. | Recoverable Android installation; modem works there; kernel/config/artifact provenance known; early console/recovery available; a measured credible cold-build route or explicit binary-bootstrap requirement. **Stop** if resources or kernel/vendor ABI cannot be reconciled. |
| **1 — droid-hal boots** | **5–15 days** | Current packaging/templates, matched Android compatibility payload, hybris initramfs, logical/static mounts, minimal rootfs and Android HAL service startup. | Ten proposed consecutive cold/reboot tests reach SSH/systemd unaided; HAL init stable; correct system/vendor/firmware/persist mounts; reproducible artifacts from a fresh CI run; no dependency on manual adb fixes. |
| **2 — native UI and essential HALs** | **5–15 days** | HWC/EGL/KGSL path; touch, display power, Wi-Fi, audio, sensors, GNSS and basic camera/media diagnostics. | Lipstick accelerates without software fallback, touch/rotation/brightness/blank/unblank work repeatedly, native networking/audio functional; each unimplemented HAL explicitly listed. Camera recording not required to enter phase 3, but failures remain daily-driver blockers. |
| **3 — latest Waydroid integration** | **5–20 days** | Package 1.6.3 + required gbinder-python; isolated binders, selected image tuple, EGL/mapper bridge, LXC network and lifecycle. | Android UI and representative ARM64 apps launch; renderer verified; stop/start/reopen and suspend/resume repeat; native UI unaffected; network survives Wi-Fi/data switching once phase 4 data exists; app/attestation limitations documented. **No** acceptance criterion promises banking or device integrity. |
| **4 — native modem/RIL** | **10–30 days for basic data/SMS/CSFB**, plus **10–40+ days of IMS investigation** if required; no bounded IMS guarantee | R0–R5 gates, current/legacy plugin decision, netd/data shim as needed, APN/rmnet, SMS and call audio; carrier-specific IMS. | With Waydroid stopped: native mobile HTTPS/DNS, bidirectional SMS, incoming/outgoing calls with two-way audio, correct hangup and wake from suspend. If carrier is LTE-only, **verified VoLTE is mandatory**, not an optional checkbox. Dual-SIM and roaming status explicit. |
| **5 — daily-driver hardening** | **10–30 days**, then continuing maintenance | Power/thermal/memory, charging, storage/encryption, call reliability, Wi-Fi hotspot and USB interactions, updates/rollback, camera/media and peripheral completion. | Proposed 7–14-day supervised soak; no missed-call/SMS regressions, boot/recovery/updates repeatable, idle power measured against Android baseline, data protection assessed, broken features and carrier limits published, tested rollback path. |

Nominal phases 0–5 total **37–115 developer-days excluding the additional IMS research track** (sum of the table's basic ranges). This is roughly a multi-month effort, not a weekend ROM repack; phase overlap does not remove the physical test or CI bootstrap requirement. These are planning estimates, not a date commitment.

The acceptance categories follow the actual subsystem and telephony boundaries documented upstream; the repetitions/soak periods above are **proposed test policy**, not official Jolla certification criteria.[1][16][40]

## 6.2 Phase deliverables and logging contract

Each phase should produce these version-controlled artifacts (proposed):

- **Compatibility lockfile:** exact device/BSP/kernel/firmware identities and the tested partition scheme; separate Sailfish, host Android BSP and Waydroid image versions.
- **Source manifest and patch queue:** changes distinguish kernel, Android HAL, Sailfish middleware, device configuration and container integration. One change class per test where practical.
- **Build evidence:** fresh-run reproducibility, resolved kernel config, package manifest, hashes and actual disk/time peaks; a green job is not a device test.
- **Hardware test matrix:** function, carrier/SIM/slot, procedure, result, log timestamp and known regression. Mark `untested` distinctly from `broken` and `working`.
- **Recovery/rollback:** restore procedure tested on the actual phone; no unreviewed A/B logic, boot addresses, dynamic-partition conversion or format command borrowed from a sibling device.[3][75][76]

For updates, maintain a versioned adaptation RPM repository and test it against the selected Sailfish release before switching users.[19]
HADK documents release-specific adaptation repositories and a test-then-publish OTA workflow; do not change SSU release numbers without publishing compatible packages and verifying the resulting upgrade.[19]

## 6.3 Explicit unknowns that must remain open

1. **No SFOS 5.2 boot has been demonstrated on the supplied kernel/wayne in this work.** Existing Android 13/4.19 and sibling sources establish starting points, not this result.[39][71][72]
2. **Exact firmware/vendor compatibility with `adios-wayne` remains to be established on-device.** The older Mi A2 stack, the Android 13 wayne stack and a current custom ROM must not be mixed by guesswork.[14][52][75]
3. **The minimum cold-build source closure and peak disk/time are unknown.** The workflow outline is a design to measure them, not a tested fit on 14 GB.[7][35][37]
4. **Hardware-accelerated current Waydroid remains unverified on SDM660/SFOS 5.2.** Official images exist; a compatible host-library/allocator/Wayland bridge is still device work.[32][78][79]
5. **Native HIDL IMS/VoLTE, carrier provisioning and LTE SMS behavior are unverified.** Do not infer them from `IRadio`, an IMS service declaration, available source or a successful data call.[43][63][83]
6. **Encrypted userdata, TEE/keymaster integration and secure user-data policy need separate design/testing.** The old port's fake-crypt/fingerprint dependency and commented encryption requirement do not constitute a security solution.[61]
7. **Emergency calling, battery endurance, thermal reliability and vendor-firmware security support are not established.** Retain another dependable phone until the actual carrier/use-case acceptance matrix passes.

## Final recommendation

**Best first investment:** a phase-0 compatibility/resource spike followed by a native droid-hal/SSH boot, using the phone's proven 4.19-compatible BSP. Preserve fbdev/KGSL, reuse the archived Mi A2's configurations as evidence rather than as a binary baseline, and choose `hybris-20.0` only if its exact wayne Android 13 vendor/partition contract is verified. Target current Sailfish independently of that choice.[14][39][75]

**The true finish line is host oFono + ConnMan delivering reliable native mobile data, SMS and carrier-usable calling after suspend, with Waydroid stopped.** Waydroid is an additional application runtime, not the modem solution and not a way around hardware-backed Play Integrity.[1][26][40]
A working UI/container demo is worthwhile, but it is not a daily-driver claim.[1][26][40]

Sources:
[1] https://docs.sailfishos.org/Reference/Architecture
[3] https://github.com/SailfishOS-MI-A2/Releases
[5] https://github.com/sailfishos-open/waydroid
[7] https://docs.sailfishos.org/Develop/HW_Adaptation/Sailfish_X_Xperia_Android_11_Build_and_Flash
[8] https://forum.sailfishos.org/t/release-notes-finlayson-5-2-0-22/35632
[9] https://github.com/waydroid/waydroid/releases
[10] https://docs.sailfishos.org/Develop/HW_Adaptation/Sailfish_X_Xperia_Android_13_Build_and_Flash
[11] https://github.com/SailfishOS-MI-A2/local_manifests
[13] https://hadk.sailfishos.org/setupsdk
[14] https://hadk.sailfishos.org/android
[15] https://hadk.sailfishos.org/droid-hal
[16] https://hadk.sailfishos.org/subsystems
[17] https://hadk.sailfishos.org/build-env
[18] https://hadk.sailfishos.org/mic
[19] https://hadk.sailfishos.org/ota-updates
[20] https://github.com/SailfishOS-MI-A2/droid-config-jasmine_sprout/tree/hybris-17.1/sparse
[21] https://github.com/mer-hybris/android/branches
[22] https://github.com/ubports-xiaomi-sdm660/xiaomi-wayne
[23] https://github.com/mer-hybris/hadk-faq
[25] https://docs.waydro.id/faq/google-play-certification
[26] https://developer.android.com/google/play/integrity/verdicts
[29] https://github.com/mer-hybris/ofono-binder-plugin
[30] https://github.com/mer-hybris/ofono-ril-binder-plugin
[31] https://github.com/rinigus/ofono-binder-plugin-ext-qti
[32] https://github.com/smatkovi/sfos-waydroid-hybris
[33] https://docs.waydro.id/development/compile-waydroid-lineage-os-based-images
[34] https://waydro.id
[35] https://docs.github.com/en/actions/reference/limits
[36] https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching
[37] https://docs.github.com/en/actions/reference/runners/github-hosted-runners
[38] https://github.com/marketplace/actions/free-disk-space-ubuntu
[39] https://github.com/SailfishOS-MI-A2/Releases/releases/tag/20210726
[40] https://docs.sailfishos.org/Reference/Core_Areas_and_APIs/Networking/Cellular_Telephony_Architecture
[41] https://docs.sailfishos.org/Support/Help_Articles/Collecting_Logs/Collect_oFono_Logs
[43] https://github.com/sailfish-on-karatep/karatep-port
[46] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/drivers/video/fbdev/msm/Kconfig
[47] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/drivers/staging/android/ion/Kconfig
[48] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/init/Kconfig
[49] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/drivers/soc/qcom/Kconfig
[50] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/net/netfilter/Kconfig
[51] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/drivers/usb/gadget/Kconfig
[52] https://github.com/SailfishOS-MI-A2/android_device_xiaomi_sdm660-common/blob/hybris-17.1/configs/manifests/manifest.xml
[53] https://github.com/SailfishOS-MI-A2/android_device_xiaomi_sdm660-common/blob/hybris-17.1/rootdir/etc/init.qcom.rc
[54] https://github.com/SailfishOS-MI-A2/android_device_xiaomi_sdm660-common/blob/hybris-17.1/proprietary-files.txt
[55] https://docs.sailfishos.org/Tools/Platform_SDK/Target_Installation
[56] https://github.com/mer-hybris/droid-hal-device/blob/master/droid-hal-device.inc
[57] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/fs/Kconfig
[58] https://github.com/waydroid/waydroid/blob/1.6.3/tools/helpers/drivers.py
[59] https://github.com/waydroid/waydroid/blob/1.6.3/data/scripts/waydroid-net.sh
[60] https://docs.waydro.id/debugging/getting-essential-information
[61] https://github.com/SailfishOS-MI-A2/droid-config-jasmine_sprout/blob/hybris-17.1/patterns/patterns-sailfish-device-adaptation-jasmine_sprout.inc
[62] https://github.com/SailfishOS-MI-A2/droid-config-jasmine_sprout/blob/hybris-17.1/sparse/etc/ofono/ril_subscription.conf
[63] https://github.com/mer-hybris/ofono-binder-plugin/blob/master/binder.conf
[65] https://github.com/smatkovi/sailfishos-kugo
[66] https://github.com/sailfish-on-karatep/ofono-binder-plugin-ext-qti
[67] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/drivers/dma-buf/Kconfig
[68] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/net/ipv4/netfilter/Kconfig
[69] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/drivers/staging/android/ion/Makefile
[70] https://wiki.lineageos.org/devices/wayne
[71] https://github.com/xiaoleGun/android_device_xiaomi_wayne-4.19
[72] https://xdaforums.com/t/rom-13-wayne-kernel-4-19-unofficial-lineageos-20-0.4547261
[74] https://github.com/xiaomi-sdm660/android_device_xiaomi_wayne
[75] https://github.com/xiaoleGun/android_device_xiaomi_wayne-4.19/blob/lineage-20.0/BoardConfig.mk
[76] https://github.com/xiaoleGun/android_device_xiaomi_wayne-4.19/blob/lineage-20.0/rootdir/etc/fstab.qcom
[77] https://github.com/mer-hybris/android/blob/hybris-23.2/default.xml
[78] https://ota.waydro.id/system/lineage/waydroid_arm64/VANILLA.json
[79] https://ota.waydro.id/vendor/waydroid_arm64/HALIUM_13.json
[80] https://ota.waydro.id/vendor/waydroid_arm64/HALIUM_11.json
[81] https://ota.waydro.id/vendor/waydroid_arm64/HALIUM_10.json
[82] https://ota.waydro.id/vendor/waydroid_arm64/MAINLINE.json
[83] https://github.com/xiaoleGun/android_device_xiaomi_wayne-4.19/blob/lineage-20.0/configs/vintf/manifest.xml
[84] https://forum.sailfishos.org/t/sailfish-community-news-13-august-2026-jolla-phone-delivery-update/31829/1
