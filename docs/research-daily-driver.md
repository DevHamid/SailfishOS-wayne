# Daily-driver feasibility: Sailfish OS + Waydroid on Xiaomi Mi 6X (wayne / SDM660)

**Research snapshot:** 2026-12-06.[44][45] **Repository baseline inspected:** `fcaa5871a0bd88b6921fd5fd2a2e3d3f43ab98de`.[44][45] This is an engineering readiness assessment, not a claim that Sailfish or Waydroid has been boot-tested on this handset.[44][45] Device-specific observations below come from the repository's saved Android captures, not a fresh connection to the phone.[44][45]

## Executive verdict

**Feasible to investigate; not yet demonstrated as a usable phone.** A linked kernel and a well-formed Android boot image do not establish a complete Sailfish adaptation: the current workflow explicitly produces a boot-only image without a Sailfish root filesystem, and the manifest still describes unverified adaptation dependencies.[46][47][50]

The immediate dependency is **a coherent, recoverable Sailfish rootfs + Android hardware-adaptation tuple that actually reaches systemd and an authenticated management connection**.[1][6][7] Display is the next interactive milestone, not a prerequisite for diagnosing everything: upstream hybris initramfs provides headless boot diagnostics, and the Mi A2 release history includes USB/Wi-Fi management independently of a reliable screen.[1][6][7]

Two concrete findings change the production outlook:

- **The current CI recipe removes IPA and camera driver builds to obtain a green link.** Its comments claiming that RIL and camera HAL blobs eliminate the need for their kernel drivers are not a valid daily-driver architecture.[46][17][3] IPA is a kernel datapath subsystem with a QMI control implementation in this tree; Android camera middleware still sits above a hardware kernel interface.[46][17][3] Restore and qualify the selected drivers before claiming cellular-data or camera readiness; fix the actual trace-header/include/build defects instead of treating exclusion as a finished fix.[46][17][3]
- **Adreno 512 is A5xx, not A6xx.** Turnip's documented target excludes A5xx.[38][4] Consequently, “Turnip + KGSL” is not an established acceleration solution for this phone; accelerated native Sailfish graphics and accelerated Waydroid are separate integration problems.[38][4]

**Build-identity discrepancy to preserve:** the task names `Wayne_4.19_hybris_defconfig`, but the inspected workflow actually selects `vendor/wayne-oss-perf_defconfig` on `DevHamid/LKGeek_sdm660` branch `adios-wayne` and then appends a fragment/overrides.[46] Do not silently rename either identifier: establish which exact CI run, source commit and resolved config produced the image being tested.[46]

**Evidence labels:** *Observed* means a saved target capture; *source-confirmed* means inspected implementation/configuration; *inference* names a proposed mechanism, not a measured failure; *acceptance target* is a recommended test, not an achieved result. Citations identify retrieved URLs; a sibling port is reference evidence, never proof of wayne compatibility.

## Rootfs source recheck: December 6, 2026

**The community Mi A2 port exists, but no current, qualified HAL RPM feed was
resolved.** The archived `SailfishOS-MI-A2` organization has real
[droid-hal-jasmine_sprout][61], [droid-config-jasmine_sprout][62] and
[droid-hal-version-jasmine_sprout][63] sources. They are useful porting inputs,
not evidence of a maintained 5.x device adaptation. The newest candidate
[20210726][64] is **4.1.0.24**, `prerelease=true`, and its actual title is
**“Build 20210726 (non-booting)”**. GitHub `releases/latest` instead selects the
[20210323 / 4.0.1.48 first aarch64 preview][65]. Neither qualifies a wayne rootfs.

The release has installer ZIP assets, including a Lineage-17.1 base, but **no
standalone droid-hal RPM assets**. The donor pattern's exact boot package name is
`droid-hal-jasmine_sprout-img-boot`, not generic `droid-hal-img-boot`; it also
requires the device kernel-modules/config/version packages.[62] No matching
binary NEVRAs, public device RPM baseurl or OBS project were found in the
reviewed source/release/index searches. The real common OBS feed is
`https://repo.sailfishos.org/obs/nemo:/devel:/hw:/common/sailfish_latest_aarch64/`
(project `nemo:devel:hw:common`); parsed primary metadata contains no
jasmine_sprout/wayne HAL. A common support repo cannot replace the device feed.
Forum searches found no jasmine port-release topic; the [community table][66]
does not list Mi A2. OBS web search returned 401, so absence is bounded evidence,
not a claim that no private/unindexed adaptation exists.

**Version correction:** upstream latest is now [**5.2.0.22 (Finlayson)**][67],
released to all **October 26, 2026**, not 5.1.x. The last 5.1 release is
[**5.1.0.11 (Pispala)**][68], released to all **June 16, 2026**. The actual
[SDK 3.13.5 directory][69] publishes Platform SDK **5.1.0.11**; matching i486
tooling and aarch64 target links exist in the [SDK target inventory][70]. The
historical **4.1.0.24** chroot is in SDK **3.5.7.deprecated**.[71] Headers/links
are verified, not SDK archive SHA256s or SDK execution. No matched 5.2.0.22 build
target/tooling was listed there during this check; do not invent one.

**Same platform is not same boot/storage contract.** Mi A2's BoardConfig inherits
wayne-common but explicitly sets A/B/system-as-root/recovery-as-boot; its fstab
uses slotselect.[72][73] Its archived droid-config maps `boot` to **mmcblk0p62**,
which is **vendor on this wayne**.[74][45] Wayne needs its own A-only config,
generated mount policy, safe OTA/boot-hook exclusions, actual panel/cmdline and
attached-DTB review. The inspected Android-10/hybris-17.1 donor kernel is
**4.4.247**, not the wayne custom **4.19.325**; the saved on-phone vendor capture
is **Android 15**.[75][45] Reuse the shared sources, not the donor installer,
partition map, kernel image or an unqualified mix of vendor binaries.

**What advanced:** `scripts/build_sailfish_rootfs --dry-run` now reports citable
candidate coordinates and an explicit human-supply contract. Real assembly still
refuses unresolved SDK/version/hash, base/adaptation repo metadata identities,
Android/kernel/config/vendor/firmware tuple and **all three** wayne adaptation
NEVRAs. The kickstart's unresolvable `sailfish-release` requirement is corrected
to metadata-confirmed `sailfish-version`; GNU Bash is explicitly `gnu-bash`.
Official 4.1/5.1/5.2 Jolla base indexes were parsed, not merely guessed URLs.
See [rootfs-bringup.md, public-source resolution](rootfs-bringup.md#public-source-resolution-2026-12-06)
and [`rootfs/upstream-sources.json`](../rootfs/upstream-sources.json) for exact
SDK/archive/base-RPM URLs, source/submodule pins, observed metadata hashes and
the six concrete unblock requirements. Candidate findings never unlock the lock.

**Next:** obtain/build signed wayne HAL/config/version RPMs for one resolved BSP
and release, acquire/hash the exact SDK + dependency snapshot, then implement
and exercise the isolated Actions rootfs launcher. A scratch HADK adaptation is
plausible, not an already-running CI build. Keep `/data` encryption/unknown state
a hard stop; never substitute formatting. First prove real systemd PID 1,
correct mounts and authenticated USB logs; SSH/display/radio qualification
follows. No rootfs CI/release was dispatched and no hardware/rootfs build or
phone write was performed for this source recheck.

**Historical scope note:** kernel exclusions and the old shell handoff discussed
below describe the pinned `fcaa587` research baseline, not current main. Subsequent
camera/IPA compile fixes and guarded native switch-root work are separate;
this rootfs research does not undo them or turn compile tests into a device result.

## 1. A-only boot, android-verity, and the stowaways root

### 1.1 What the existing phone actually boots

The saved wayne inventory identifies one `boot` at `mmcblk0p58`, separate `recovery` at `p59`, `system` at `p61`, `vendor` at `p62`, and `userdata` at `p64`, without `_a`/`_b` slots.[45][6][14] Preserve this A-only recovery model; do not copy the Mi A2's slot-switching installer or substitute a sibling device's partition numbers.[45][6][14]

The recorded Android command line includes these exact relevant values:[44]

```text
root=/dev/dm-0
 dm="system none ro,0 1 android-verity /dev/mmcblk0p61"
androidboot.veritymode=enforcing
androidboot.verifiedbootstate=orange
androidboot.baseband=sdm
mdss_mdp.panel=1:dsi:0:qcom,mdss_dsi_nt36672_tianma_fhd_video:config0:1:none:cfg:single_dsi
```

**Root cause of the potential conflict:** this `dm=` expression is an Android system-as-root boot instruction for **system**, not the location of the Sailfish root.[14][23][39] AOSP documents essentially the same `android-verity` syntax, often paired with `skip_initramfs`; this kernel parses `dm=` in `init/do_mounts_dm.c`, and invokes `dm_run_setup()` on the normal block-root preparation path in `init/do_mounts.c`.[14][23][39]

The exact kernel startup branch strengthens this distinction: `init/main.c` defaults the ramdisk command to `/init` and calls `prepare_namespace()` only when that path is absent; `prepare_namespace()` contains the normal block-root setup.[58][39] Therefore, “our shell never calls dmsetup, so verity cannot matter” is too broad. **The chosen kernel root path and the effective bootloader command line matter.** A valid initramfs `/init` must run rather than being skipped; this kernel's `skip_initramfs` handler explicitly frees/bypasses the supplied initrd when that argument is present.[15][23][39] A userspace script cannot repair a ramdisk that the kernel has already skipped.[15][23][39]

### 1.2 Required boot policy—not a destructive verity workaround

Recommended policy for the dedicated Sailfish image:

1.[47][48][15] **Make the custom initramfs the early root.** Verify a static ARM64 interpreter, executable `/init`, needed applets, userdata filesystem/block drivers and an unmistakable early-init log marker.[47][48][15] Inspect the donor boot header, DTBs and effective command line; successful mkbootimg round-tripping does not validate the handset's load addresses.[47][48][15]
2.[14][15][47] **Remove the Android block-root instructions from the intended boot command line:** `root=/dev/dm-0`, its `dm="...android-verity..."` table, and `skip_initramfs` if present.[14][15][47] Keep the hardware-identification/panel/USB arguments required by the tested DT and drivers.[14][15][47] Verify `/proc/cmdline` after boot: empty built-in `CONFIG_CMDLINE` does not prove the bootloader appended nothing.[14][15][47]
3.[46][47] **Treat disabling verity as image-local policy, not a mandatory filesystem operation.** The current workflow disables `DM_VERITY`, `DM_ANDROID_VERITY`, related variants and `CMDLINE_FORCE`, with an empty built-in command line; its packer emits no Android `root=`/`dm=` pair.[46][47] This prevents relying on those verity targets in this build, but is not a substitute for checking the bootloader's effective arguments or ramdisk execution.[46][47]
4.[48][14][23] **Do not alter system hash trees, format userdata, wipe persist, or modify NV/EFS to solve this handoff.** The intended root is a directory on userdata, so repairing verity metadata on `p61` is not the prerequisite.[48][14][23] Leaving verity support compiled in can also be compatible with a custom initramfs when the unwanted block-root path is not taken; that alternative needs its own boot test.[48][14][23]

The saved `orange` state is evidence of the Android verified-boot state, not a fresh fastboot unlock query or proof this particular custom image will be accepted.[44][47][49] Putting `verifiedbootstate=orange` into a command line or setting a property cannot itself unlock the bootloader.[44][47][49]

### 1.3 How `/data/.stowaways/sailfishos` becomes `/`

Upstream hybris-boot mounts Android userdata, bind-mounts a selected stowaways directory as its target root, exposes userdata inside that root and performs `switch_root`; the archived Mi A2 fork documents the same design, with its historical path under `data/media/0`.[1][7] The path is a port configuration choice, not a requirement to copy that layout.[1][7]

The current wayne shell implements this specific variant:[48]

```text
mount raw userdata /dev/mmcblk0p64 at /data
verify /data/.stowaways/sailfishos and executable /sbin/init
bind /data/.stowaways/sailfishos at /newroot
move /sys, /proc, /data and /dev beneath /newroot
exec busybox switch_root /newroot /sbin/init
```

This is **not chroot and not a second Android slot**: PID 1 is replaced by the installed rootfs init, and the directory containing that rootfs remains backed by userdata.[48][1] The rootfs must contain a real, compatible Sailfish userspace and its loader/libraries/systemd, not merely a directory or init placeholder.[48][1]

**Hard gate: userdata readability.** The shell only recognizes ext4/f2fs signatures and expressly has no decryption implementation.[48] An ext4 signature alone does not establish that a directory on file-based-encrypted userdata is readable without keys.[48] Check the actual encryption mode and installed directory's access from the intended early-boot environment before choosing this scheme; do not prescribe “format data” as routine bring-up.[48]

**Boot handoff is only stage one.** Not mounting `/system` and `/vendor` in early init is sensible isolation, but the later adaptation must supply the matching Android libraries, Android init/services, device nodes, properties, firmware mounts and binder service managers.[48][3][32] “Never mount system” must not be misread as “libhybris never needs Android system libraries.”[48][3][32]

Two source-confirmed integration gaps need resolution:

- `init.wayne.rc` is packaged under `etc/device/xiaomi/wayne`, while `/init` is a BusyBox shell.[47][48][49] Nothing in that shell parses Android `.rc` syntax or starts Android init.[47][48][49] The packaged `start qcrild` action is therefore **not proof of a running RIL**; the rootfs must provide a deliberate droid-hal startup/import chain.[47][48][49]
- The sparse `fstab.wayne` is a Linux-style six-field table, but the Android `.rc` calls `mount_all /fstab.wayne`; additionally, the minimal ramdisk's file of that name contains only a userdata mount line.[49][51][47] These are different consumers and mount policies.[49][51][47] Reconcile their formats, by-name links and Android system-as-root directory layout instead of assuming the shared filename connects them automatically.[49][51][47]

**Acceptance target:** repeated cold boots reach real Sailfish systemd with the expected root mount, userdata preserved, logs exported and a recoverable authenticated USB/Wi-Fi shell. Check loaded artifact hashes, `/proc/cmdline`, mount topology and init identity. Back up the real boot off-device and prove recovery before any authorized device trial; no flash or phone trial was performed for this report.

## 2. Display: MDSS/MDP + fbdev + KGSL, not a generic DRM desktop

### 2.1 The hardware path

The saved panel-selection argument names `mdss_dsi_nt36672_tianma_fhd_video` and `single_dsi`.[44][30] The kernel DTS describes the Tianma NT36672 panel on `mdss_dsi0`, `dsi_video_mode`, 1080 × 2160 at 60 Hz, four DSI lanes, WLED backlight control, power-off commands and ULPS/PHY power-off features.[44][30] Single DSI means one controller/link, not one DSI lane.[44][30]

For this downstream adaptation, distinguish three jobs: **KGSL executes GPU rendering; gralloc allocates/imports buffers; MDSS/MDP and HWC present/composite buffers to the panel.** The build explicitly requires `QCOM_KGSL` and `FB_MSM_MDSS`; replacing this stack with DRM_MSM/freedreno is a different hardware adaptation project, not a missing configuration checkbox.[47][30][3]

### 2.2 What libhybris actually needs

For Android 8+, Sailfish's documented path is Qt/Lipstick → `qt5-qpa-hwcomposer-plugin` → `libhwc2_compat_layer`/libgbinder → Android graphics-composer HAL; display power control also uses MCE's libhybris plugin and gralloc/HWC.[3][32] The sibling Android-10 manifest declares composer 2.1, allocator 2.0 and mapper 2.1.[3][32] The **actual chosen BSP manifest**, not the SoC name alone, must determine the interfaces.[3][32]

Engineering requirements are a matched set: EGL/GLES blobs, gralloc/mapper/allocator, composer service, libhybris ABI and linker namespace configuration, binder services, ION/dma-buf allocation/import, kernel IOCTL compatibility and working fences.[3][32][47] Presence of an Adreno shared object establishes an input to this chain, not a working compositor.[3][32][47]

The saved working Android capture is Android 15, while the proposed hybris manifest is Android 10 and the sibling history includes older kernels.[45][50][6] **Do not mix current on-phone vendor files, archived Android-10 libraries and the custom 4.19 kernel without proving interface compatibility.** Establish one tested donor/BSP tuple and record system/vendor/firmware hashes before blaming libhybris for a black screen.[45][50][6]

### 2.3 Real sibling evidence and discriminating tests

The Mi A2 release named **Build 20210726 (non-booting)** switched to hybris-17.1, official Lineage-17.1 trees and a new kernel base.[6] Older notes report black/blank startup display and a screen needing a power-button suspend/wake cycle.[6] That establishes a historical sdm660 integration hazard, **not** proof every later sdm660 port fails or that HWC was the measured cause of that release's failure.[6]

Recommended diagnostic ladder, with a management shell throughout:

| Observation | Layer to investigate next; not an automatic diagnosis |
|---|---|
| No early-init marker or management transport | Boot/header/DT/initramfs/rootfs handoff, before HWC. |
| Kernel alive, no correct panel/fb device | DT selection, panel power/reset/DSI clocks, driver linkage. |
| Panel/backlight exists, no visible frames | Composer registration, EGL/gralloc import and fence waits; distinguish backlight from scanout. |
| Test EGL client works, Lipstick fails | Qt platform plugin, session environment, compositor configuration and service ownership. |
| Only fails after blank/unblank | MCE/HWC power sequencing, panel ULPS/reset and associated touch resume callbacks. |

These are proposed tests derived from the component boundaries and panel/driver implementation, not measurements from Sailfish on wayne.[3][30][37]

Do not start a second Android SurfaceFlinger competing for the display just to make a test pass.[3][9] Diagnose graphics with the selected adaptation's test clients and one display owner. `WANT_ADRENO_QUIRKS` is a documented HADK remedy for particular black-gallery/browser problems, not a universal fix for a kernel panel failure or missing composer service.[3][9]

**Acceptance target:** correct orientation/density, stable composed frames and brightness control through repeated lock/unlock, resume, rotation and application use, without blank screens or growing fence timeouts. First light is a milestone, not display completion.

## 3. Touch: Novatek input, including the display-resume dependency

The saved Android input inventory contains `NVTCapacitiveTouchScreen`.[44][3] Sailfish's chain is native evdev → Qt → Lipstick, **not an Android touchscreen HAL**; its architecture documentation gives `evdev_trace --show-readers` and Qt's `qt.qpa.input` logging for diagnosis.[44][3]

An Android `.idc` file is not proof Qt consumed a calibration: verify event capabilities, touchscreen classification/permissions, multitouch slot/tracking semantics and coordinates on Sailfish itself.[3][49] Use the real event node discovered by device name, not a permanently hardcoded `/dev/input/eventN`.[3][49]

**Nontrivial root-cause link:** this kernel's Novatek driver suspends/resumes from framebuffer blank notifications (`FB_EARLY_EVENT_BLANK`/`FB_EVENT_BLANK`).[37][6] A touch device can consequently work in Android or at initial boot and fail after Sailfish's different display-power sequence.[37][6] Mi A2 notes independently report double-tap-to-wake causing touch loss after wake/reboot and disable it; that is reason to start with gestures off, not evidence wayne has the identical firmware bug.[37][6]

**Acceptance target:** edge-to-edge taps, keyboard/swipes, simultaneous contacts, releases without stuck touches, and repeated screen-off/on recovery. Separate absent events (driver/IRQ/power/firmware) from correct evdev events but wrong UI behavior (Qt mapping/permissions). Do not flash different touch firmware to compensate for an unproven mapping defect.

## 4. Native phone service: qcrild, oFono, voice, SMS and packet data

### 4.1 The actual layers and an incorrect launcher

“Native Sailfish telephony” means Sailfish applications and oFono controlling Android's radio backend—not replacing Qualcomm firmware with a Linux modem implementation.[3][28] The documented Android-8+ path is oFono RIL → libgrilio/binder transport → libgbinder-radio → `android.hardware.radio`; the legacy `/dev/socket/rild` path is for older adaptations.[3][28]

The sibling sdm660 manifest declares IRadio 1.4 instances `slot1`/`slot2`.[32][35][49] Its real service file starts **`vendor.qcrild /vendor/bin/hw/qcrild`**, a second instance with `-c 2`, radio groups and explicit capabilities.[32][35][49] The local draft instead declares **`qcrild /system/bin/qcrild -r -d /dev/smd0`**.[32][35][49] That is not the retrieved donor's executable path, instance model or startup contract; replace it after inventorying the selected vendor rather than assuming these flags/devices exist.[32][35][49]

Qcrild running is merely one gate. Recommended dependency chain:

1. Correct modem/DSP firmware and board data, preserved NV/calibration, correct firmware mount path, transport and kernel subsystem drivers.
2. Stable modem boot/PIL/remote subsystem lifecycle and service discovery; distinguish failed firmware load from a later subsystem restart.
3. Vendor support daemons and permissions/properties/storage ready before qcrild relies on them.
4. Radio binder services register; oFono binds correct slot instances; SIM applications become usable and network registration succeeds.
5. Voice/SMS work end-to-end; audio routes correctly; packet-data bearer, kernel interface, addresses, routes and DNS work through ConnMan.
6. Incoming calls/messages and data recovery still work after suspend, airplane-mode transitions and a controlled service restart.

This order follows the inspected radio manifest/service, Qualcomm storage service and Sailfish's separation of modem management from ConnMan mobile data.[32][54][3] It is an acceptance plan, not a statement these gates passed.[32][54][3]

### 4.2 What transfers from the wayne OpenWrt modem work

Useful transferable knowledge is **below** the host telephony API: firmware filename/mount correctness, PIL authentication/boot, QMI service reachability over the actual SMD/GLINK/QRTR transport, remote storage, calibration and restart sequencing.[54][55] The open rmtfs implementation publishes a QMI service over QRTR and maps storage names such as `modemst1`, `modemst2`, `fsg` and `fsc`; that is fundamentally different from providing a complete phone UI/voice stack.[54][55]

What does **not** transfer automatically is the OpenWrt userspace recipe.[54][55][3] The archived sdm660 vendor tree includes `rmt_storage`.[60] A vendor-backed Sailfish adaptation may use this and vendor service-locator/file services rather than linux-msm replacements; inventory the chosen init/services and run one owner for each function. Do not run ModemManager and oFono as independent competing radio controllers, or add duplicate QRTR/storage daemons because their names appeared in another OS's notes.[54][55][3]

The related OpenWrt investigation contains evolving DIAG/QRTR/SSR hypotheses. **None is established here as the current Sailfish root cause.** Use those notes to choose observables—transport binding, announcement timing, service table, firmware fatal text, AP panic versus modem-only restart—and reproduce a discriminating observation with this exact kernel/BSP before transplanting patches. A visible QMI service or modem marked ONLINE is not proof of SIM readiness, usable data, voice or sustained stability.

Storage caution is concrete: rmtfs has read-only mode and shadow-storage handling; protecting its backing writes is not equivalent to proving no NV/calibration activity anywhere.[54][55] Never create empty NV files, copy another handset's calibration or make EFS writes a diagnostic default.[54][55]

### 4.3 The IPA issue is a real readiness blocker

CI currently comments out IPA-related `obj-` lines and clients to bypass compilation/link errors.[46][17][18] The upstream Makefile builds IPA v2/v3 and clients, and its QMI implementation exchanges modem-init/control messages.[46][17][18] **RIL controls the bearer; it does not carry IP packets instead of the kernel datapath.** A working alternative datapath would need independent proof; none is supplied by this build.[46][17][18]

Before cellular acceptance, restore the board's correct IPA/RMNET/transport implementation and fix its build properly.[46][17] Check link output/System.map or extracted kernel markers as well as `.config`: `CONFIG_IPA=y` cannot establish that an object explicitly excluded by Kbuild was linked.[46][17]

### 4.4 Calls, SMS, IMS and carrier viability

Treat circuit-switched voice, SMS, LTE data and IMS/VoLTE as separate features.[32][57] The archived vendor manifest exposes Qualcomm-specific radio interfaces, while a publicly available oFono QTI extension repository describes itself as a demonstration of the IMS extension mechanism.[32][57] An IMS-related repository name is not evidence of complete supported VoLTE on wayne.[32][57]

**Carrier-dependent go/no-go:** if the user's network requires IMS for voice, working LTE data without a compatible IMS control path is not a daily-driver phone.[32][57] Determine the carrier's fallback and requirements with a primary source for that country/SIM; no carrier was specified, so this report cannot conclude either that fallback exists or that VoLTE is impossible.[32][57] Vendor IMS interface versions, subscription provisioning, modem configuration and two-way calls require qualification as a complete tuple.[32][57]

Do not generalize a different Sony device's RIL crash into “Qualcomm VoLTE cannot be fixed”; no such conclusion is justified for this build. Do not test emergency numbers casually: emergency-call capability requires an appropriate authorized carrier/lab procedure. Until established, this must not be the user's sole emergency phone.

**Acceptance target:** outgoing/incoming calls, intelligible two-way audio, SMS receive while asleep, APN/data/DNS, dual-SIM behavior if required, recovery and no unbounded modem/AP crash loops. Demonstrate results on the actual network before promotion to primary phone.

## 5. Audio, sensors, FPC fingerprint and haptics

### Audio: a sound-card name is not a call path

The saved input capture exposes `sdm660-snd-card` headset/button events.[44][3][32] Sailfish's audio stack includes PulseAudio, droid modules, libhybris/audio glue and the Android audio HAL; sibling manifests declare audio 5.0, while wayne-common carries board-specific `audio_platform_info.xml`.[44][3][32] These are separate compatibility/routing layers.[44][3][32]

Engineering work includes preserving matching codec/DSP/ASoC kernel drivers, loading board ACDB/calibration, correct audio policy/mixer paths and configuring Sailfish droid profiles/routing.[3][34] Speaker media playback does not establish the modem voice route, earpiece/microphone gain, echo behavior or headset switching.[3][34]

**Acceptance target:** ringtone/alarm, media, recorder, handset/speakerphone two-way calls, volume/mute, wired headset detect/buttons, Bluetooth call/media routes if required and recovery after suspend. Log failures by route, not a single “audio” checkbox. Restore any camera-linked audio dependency removed during compile triage after identifying its call/link dependency; disabling a chain of drivers does not establish the missing function is unnecessary.

### Sensors: proximity is a phone-safety feature

For this BSP, sensorfw/libgbinder talks to `android.hardware.sensors`; the sibling manifest advertises sensors 1.0.[3][32] Verify HAL service availability, DSP/firmware/calibration and coordinate transforms independently of whether a sensor node exists.[3][32]

**Acceptance target:** proximity reliably blanks/locks touch during calls, ambient light drives sensible brightness, accelerometer orientation matches the panel and required compass/gyro behavior survives resume. Leave unused high-rate sensors off while measuring idle power. Proximity failure outranks cosmetic rotation because it can cause unintended in-call input.

### FPC fingerprint: `uinput-fpc` does not prove authentication

Saved boot properties select FPC and the input list contains `uinput-fpc`.[44][3][33] Sailfish authentication nevertheless needs fpd/slave and the fingerprint HAL, not merely a key/input node.[44][3][33] Sibling device init handles FPC persist/data locations, demonstrating storage/lifecycle handling accompanies the service.[44][3][33]

**Acceptance target:** enroll, verify, reject incorrect fingers, delete templates, reboot and lock/unlock without stale authentication or crashes; retain a reliable passcode fallback.[3][33] Preserve secure/calibration state, review the chosen blob's TEE/keymaster dependencies and never infer secure enrollment from an input event alone.[3][33]

### Haptics

`qti-haptics` is observed in the input inventory; discover the driver's actual actuator interface and chosen Sailfish feedback backend instead of guessing a `timed_output` path.[44][2] Sailfish Waydroid packaging separately warns that Android vibration is disabled in Sailfish and must be enabled for Waydroid, so host feedback and container vibration need explicit ownership/testing.[44][2]

**Acceptance target:** bounded touch/call/notification feedback, no stuck motor after crashes and no unexpected vibration wakeups. Fingerprint is deferrable if passcode works; call audio and proximity are not.

## 6. Recent Waydroid inside Sailfish: a second Android, not the adaptation

### 6.1 Choose and pin the integration tuple

The retrieved upstream release page lists Waydroid **1.6.3** with initial Android-16 image support and identifies `gbinder-python >= 1.3.0` as required for the 1.6 series.[20] This establishes upstream functionality, **not** availability of an equivalent tested Sailfish package or compatibility of the newest image with this downstream 4.19 kernel.[20]

The Sailfish packaging offers `waydroid-settings` and nested-compositor `waydroid-runner`, recommends full-UI mode and documents different startup/reopen/performance behavior.[2] It also documents device-specific binder node/protocol configuration.[2] This is a genuine starting point; do not prescribe a mainline-device configuration for wayne merely because it is ARM64 Linux.[2]

Recommended plan: first qualify one conservative, pinned ARM64 system/vendor image with the actual Sailfish packages; then evaluate newer Android.[2][20][12] Record tools version, Python/libgbinder bindings, runner/compositor, image checksums/channel, Android API and binder protocol.[2][20][12] “Latest” is not a compatibility contract.[2][20][12]

### 6.2 Binder, binderfs, memfd and container kernel requirements

This 4.19 tree **already contains a binderfs backport** (`ANDROID_BINDERFS` in Kconfig).[36][47] The image checker requires binder IPC, binderfs, ashmem and memfd.[36][47] The earlier assertion that 4.19 necessarily uses only legacy binder nodes is false for this tree.[36][47]

Binderfs provides independent devices, initially only `binder-control`, and allocation via `BINDER_CTL_ADD`.[13][12] Waydroid's helper discovers existing named nodes or mounts binderfs and allocates them.[13][12] Thus **binderfs is useful but not universally mandatory** when suitable static nodes exist; verify the implementation, not the version string.[13][12]

The host's Android HAL services and Waydroid must have **distinct binder contexts**.[2][13][36] Use a dedicated triplet such as the packaging's `puddlejumper,hwpuddlejumper,vndpuddlejumper` or verified binderfs allocations; map all three into the container and configure host gbinder clients for those nodes/protocols.[2][13][36] A bind mount/symlink to the same underlying host device does not create another context manager.[2][13][36]

Waydroid's official minimum is binder plus **ashmem or memfd**. `MEMFD_CREATE` is necessary for a memfd path, but the selected image's ashmem compatibility, sealing behavior, binder feature/security IOCTLs and userspace must actually run.[40][12][47] A config grep is not a modern Android compatibility test.[40][12][47]

Container qualification must cover namespaces, cgroups/controllers, filesystem mounts, security policy, bridge/veth/NAT/DNS and iptables/nftables backend—not only fragment additions.[2][47] Sailfish packaging explicitly calls out `VETH` and `NETFILTER_XT_TARGET_CHECKSUM`; modules need packaging/loading.[2][47] The documented dnsmasq bind conflict has two solutions, including retaining host dnsmasq with `bind-interfaces`; blanket disabling useful host DNS is not the only production answer.[2][47]

**Load-bearing memory-management risk:** this kernel's `ANDROID_SIMPLE_LMK` depends on `!PSI`, while Waydroid troubleshooting flags PSI when Android's service manager dies.[36][5] Decide memory-pressure management from the image's lmkd logs and resolved kernel config; do not simply append `psi=1` to a kernel compiled without PSI or disable the host memory killer without a replacement.[36][5] Qualify host/container under pressure together.[36][5]

### 6.3 Adreno 512 acceleration: what is proven and what is not

**Do not repeat the A6xx/Turnip error.** Adreno 512 is identified as A512 in the kernel; Mesa documents Freedreno GLES/GL for older generations but excludes A5xx from Turnip plans.[38][4] A Turnip Vulkan KGSL backend does not make Turnip support this GPU.[38][4]

Separate the paths:

1.[3][32] **Native Sailfish:** Qualcomm Android EGL/GLES + gralloc/HWC through libhybris is the intended host path.[3][32] Proving it does not automatically expose a compatible EGL implementation inside a newer Android container.[3][32]
2.[3][32][2] **Device-specific Android/Halium-style container graphics:** potentially reuse compatible vendor GPU/buffer libraries with a Wayland presentation bridge.[3][32][2] This needs proven ABI/linker dependencies, KGSL/ION access, handle/import formats and fence transfer across the boundary.[3][32][2] It is a candidate, **unverified for wayne**, not a promise that copying `libGLESv2_adreno.so` suffices.[3][32][2]
3.[59][4] **Mesa GLES over KGSL:** evaluate only an actual implementation and tested A512 import/presentation path.[59][4] A retrieved Mesa branch distinguishes Turnip KGSL support from Gallium's supported backends: the phrase “KGSL backend” is not a universal driver.[59][4] This is not evidence about every current Mesa fork; this research did not validate an A512 Gallium/KGSL container build.[59][4]
4.[43][30] **Software fallback:** Waydroid documents `ro.hardware.gralloc=default` and `ro.hardware.egl=swiftshader`.[43][30] Useful for proving boot/UI/network independently of GPU integration; performance, heat and battery at this resolution require measurement, not a claim of daily-driver acceleration.[43][30]

A generic DRM/GBM configuration cannot be presumed to work on fbdev/KGSL.[47][3][4] Conversely, replacing the host with a mainline DRM adaptation to obtain a render node expands the project into display/modem/power bring-up; it is not the minimal next step.[47][3][4]

**Acceptance target:** Android finishes boot, UI/touch work in the chosen presentation path, renderer identifies hardware rather than SwiftShader, buffers/fences survive launches/resume and sustained workloads do not destabilize the host.[2][3] Test audio, networking, sensors/GNSS forwarding and notifications separately; a graphics demo establishes none of them.[2][3]

### 6.4 Daily-use application limits

Do not assume Waydroid apps become authoritative SIM controllers; keep modem ownership on the host and require an explicit bridge for desired container telephony.[2][3][20] Test notifications/always-on messaging with the actual start/freeze policy instead of assuming host suspend and container lifetime are transparent.[2][3][20]

Google Play Integrity requires a certified manufacturer image and locked-bootloader hardware-backed proof for `MEETS_DEVICE_INTEGRITY` on Android 13+, with additional strong-integrity requirements.[27] An unlocked community Sailfish/Waydroid deployment cannot be promised these verdicts.[27] **App-specific acceptance is mandatory:** some banks/work profiles/DRM apps may work, others may refuse; workarounds are not a dependable production contract.[27]

## 7. Battery, suspend, thermal and reliability hardening

### 7.1 Screen-off is not suspend

MCE manages device modes; the architecture separates display-power and power-key paths.[42][3][25] Linux distinguishes ordinary interrupts from wake-capable interrupts in suspend.[42][3][25] A dark backlight or successful `mcetool` request is not measurement of CPU/SoC sleep or wake reliability.[42][3][25]

Recommended controlled comparisons: Waydroid stopped/running, airplane mode/registered radio, Wi-Fi on/off and charger disconnected.[26][25] Record elapsed time and exposed battery charge/energy counters, CPU idle residency, suspend success/failure and wakeup-source deltas.[26][25] Verify diagnostic interfaces exist before relying on debugfs or modern upstream sysfs paths on this vendor kernel.[26][25]

**Root-cause candidates, not findings:** held wakelocks, repeated modem/DIAG restart work, WLAN interrupts, sensor rates, stuck fences and touch gesture IRQs can keep the system active.[25][26][37] Correlate a measured blocker with timing/logs and change one owner at a time.[25][26][37] Do not solve a wake storm by disabling a wake source needed for incoming calls.[25][26][37]

### 7.2 Thermal and charging are release gates

Sibling wayne init grants access to charging/thermal controls, demonstrating these are board-adaptation functions rather than generic desktop behavior.[33] Retain compatible thermal/charger control, temperature sensing and emergency limits; never copy guessed sysfs values, disable thermal protection for benchmarks or use a newer kernel banner as proof of safe charging.[33]

**Acceptance targets:** sustained media/navigation/call/Waydroid load without unsafe temperatures, graceful throttling, charge/discharge reporting, safe charging through lock/unlock, low-battery shutdown and reliable reboot/power-off. Baseline against the same handset's known-good Android under comparable conditions; battery age and radio signal otherwise confound comparisons.

### 7.3 Define daily-driver completion before polishing

Suggested release qualification—not achieved measurements:

| Gate | Required demonstration |
|---|---|
| Recoverability | Off-device boot backup, tested recovery route, documented rollback; no dependence on a broken rootfs to repair itself. |
| Sleep/wake | Overnight unplugged run and repeated resumes; alarms/calls/SMS arrive asleep. Report measured drain, not an invented target. |
| Telephony | Carrier-qualified calls/SMS/data, audio/proximity and recovery; IMS where needed. |
| UI/input | No black-screen/touch-resume failures; usable brightness, keys and lock/passcode. |
| Android apps | Required apps, notifications and login/authentication work acceptably; no universal banking claim. |
| Stability | Multi-day mixed-use soak with exported crash evidence; no unexplained AP reboots, modem loops or growing memory leak. |
| Updates/security | Pinned sources/artifacts, compatible repositories, signed update policy and tested rollback. Development telnet/ADB/debug roots are not a shipping security design. |

The HADK FAQ's daily-driver checklist includes audio, texts, calls, data, WLAN, GPS, camera, light/proximity/accelerometer, volume keys, vibration and power.[9][46][3] Thus **Wi-Fi/BT, GNSS, camera/video and USB must not disappear from scope**.[9][46][3] Camera is especially concrete because CI removes its drivers; that is an acknowledged limitation, not something a proprietary HAL bypasses.[9][46][3]

## 8. What actually blocks daily-driver use—prioritized

Priorities reflect dependencies and phone safety, not a claim every untested subsystem is broken.

1.[46][48][49] **P0—Real, coherent and recoverable boot/rootfs/HAL integration.** CI is boot-only; decryption is unsupported; the shell does not execute packaged Android `.rc`; the donor/BSP/kernel tuple is unresolved.[46][48][49] Until real Sailfish reaches a managed shell, a green kernel/image checksum does not establish a port.[46][48][49]
2.[46][17][18] **P0—Restore production kernel functionality excluded for compilation.** IPA/datapath and camera exclusions invalidate data/camera readiness; prove linked drivers and runtime interfaces, not just config symbols.[46][17][18]
3.[30][32][37] **P0—Stable display/touch across blank/resume.** Match composer/gralloc/EGL, preserve the NT36672 configuration and qualify Novatek's framebuffer-notifier lifecycle.[30][32][37] Mi A2 history justifies tests, not blanket pessimism.[30][32][37]
4.[35][3][57] **P0—Carrier-qualified phone service, call audio and proximity.** Correct qcrild + binder/oFono + firmware/storage/transport are all needed; IMS can stop the project on a carrier without fallback, but is neither assumed working nor universally impossible.[35][3][57]
5.[25][26][33] **P0—Suspend, wake delivery, charging and thermal safety.** Missing calls, overnight drain, overheating or failed wake disqualify a daily driver even with a working launcher/LTE data.[25][26][33]
6.[2][36][4] **P1, or P0 if required apps depend on it—Waydroid compatibility and usable graphics.** Binder isolation, image/API/memfd/PSI compatibility, networking and A512 acceleration remain unvalidated.[2][36][4] Turnip is not the A512 solution; software rendering is a diagnostic fallback with unmeasured daily cost.[2][36][4]
7.[9][3][27] **P1—Remaining hardware/application qualification.** Media/headsets/BT/GNSS/camera, sensors, notifications, updates and critical apps must pass.[9][3][27] Fingerprint can follow safe passcode; integrity requirements may remain external limitations.[9][3][27]

## 9. Single highest-leverage next step

**Produce and boot one provenance-locked, debug-capable Sailfish rootfs + droid-hal image on this exact handset, with an authenticated management path and rollback, and demonstrate the initramfs → userdata stowaways → systemd handoff before starting Waydroid.**

The bounded deliverable is: recorded donor/header/DT/BSP/firmware hashes; readable rootfs without destructive decryption shortcuts; effective command line without unintended Android block-root/skip-initramfs; `/` and `/data` mount proof; real systemd and intended Android HAL service-manager identities; exported boot logs; and management surviving a blank screen.[47][48][49] Keep native radio off until its startup/storage scope is reviewed.[47][48][49] This resolves the boot-only and inert-`.rc` gaps and makes display/radio/suspend defects measurable.[47][48][49]

**Not the next step:** blind Kconfig changes, treating Mi A2 as a proven working baseline, installing newest Waydroid first, removing verity metadata, or declaring daily readiness because CI linked. Sources establish dependencies; acceptance measurements establish completion.

## Sources

[1] https://github.com/mer-hybris/hybris-boot/blob/master/init-script
[2] https://github.com/sailfishos-open/waydroid
[3] https://docs.sailfishos.org/Reference/Architecture
[4] https://docs.mesa3d.org/drivers/freedreno.html
[5] https://docs.waydro.id/debugging/troubleshooting
[6] https://github.com/SailfishOS-MI-A2/releases/releases
[7] https://github.com/SailfishOS-MI-A2/hybris-boot
[9] https://github.com/mer-hybris/hadk-faq
[12] https://github.com/waydroid/waydroid/blob/main/tools/helpers/drivers.py
[13] https://docs.kernel.org/admin-guide/binderfs.html
[14] https://source.android.com/docs/core/architecture/partitions/system-as-root
[15] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/init/initramfs.c
[17] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/drivers/platform/msm/ipa/Makefile
[18] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/drivers/platform/msm/ipa/ipa_v2/ipa_qmi_service.c
[20] https://github.com/waydroid/waydroid/releases
[23] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/init/do_mounts_dm.c
[25] https://www.kernel.org/doc/html/latest/power/suspend-and-interrupts.html
[26] https://docs.kernel.org/power/basic-pm-debugging.html
[27] https://developer.android.com/google/play/integrity/verdicts
[28] https://github.com/mer-hybris/ofono-ril-binder-plugin/blob/master/README
[30] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/arch/arm64/boot/dts/vendor/qcom/xiaomi/longcheer/common/display/dsi-panel-tianma-nt36672-1080p-video.dtsi
[32] https://github.com/SailfishOS-MI-A2/android_device_xiaomi_sdm660-common/blob/hybris-17.1/configs/manifests/manifest.xml
[33] https://github.com/SailfishOS-MI-A2/android_device_xiaomi_wayne-common/blob/hybris-17.1/rootdir/etc/init.device.rc
[34] https://github.com/SailfishOS-MI-A2/android_device_xiaomi_wayne-common/blob/hybris-17.1/audio/audio_platform_info.xml
[35] https://github.com/SailfishOS-MI-A2/android_vendor_xiaomi_sdm660-common/blob/hybris-17.1/proprietary/vendor/etc/init/qcrild.rc
[36] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/drivers/android/Kconfig
[37] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/drivers/input/touchscreen/nt36xxx/nt36xxx.c
[38] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/drivers/gpu/msm/adreno.h
[39] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/init/do_mounts.c
[40] https://docs.waydro.id/debugging/getting-essential-information
[42] https://docs.sailfishos.org/Reference/Core_Areas_and_APIs/Device_Management/Mce
[43] https://docs.waydro.id/faq/get-waydroid-to-work-through-a-vm
[44] https://github.com/DevHamid/SailfishOS-wayne/blob/fcaa5871a0bd88b6921fd5fd2a2e3d3f43ab98de/docs/device-bringup-data.md
[45] https://github.com/DevHamid/SailfishOS-wayne/blob/fcaa5871a0bd88b6921fd5fd2a2e3d3f43ab98de/docs/device-hw-profile.md
[46] https://github.com/DevHamid/SailfishOS-wayne/blob/fcaa5871a0bd88b6921fd5fd2a2e3d3f43ab98de/.github/workflows/sfos-build.yml
[47] https://github.com/DevHamid/SailfishOS-wayne/blob/fcaa5871a0bd88b6921fd5fd2a2e3d3f43ab98de/.github/scripts/sfos_image.py
[48] https://github.com/DevHamid/SailfishOS-wayne/blob/fcaa5871a0bd88b6921fd5fd2a2e3d3f43ab98de/device/xiaomi/wayne/init/init.sfos
[49] https://github.com/DevHamid/SailfishOS-wayne/blob/fcaa5871a0bd88b6921fd5fd2a2e3d3f43ab98de/device/xiaomi/wayne/init/init.wayne.rc
[50] https://github.com/DevHamid/SailfishOS-wayne/blob/fcaa5871a0bd88b6921fd5fd2a2e3d3f43ab98de/manifests/wayne.xml
[51] https://github.com/DevHamid/SailfishOS-wayne/blob/fcaa5871a0bd88b6921fd5fd2a2e3d3f43ab98de/droid-config-wayne/sparse/etc/fstab.wayne
[54] https://github.com/linux-msm/rmtfs/blob/master/rmtfs.c
[55] https://github.com/linux-msm/rmtfs/blob/master/storage.c
[57] https://github.com/droidian/ofono-binder-plugin-ext-qti
[58] https://github.com/DevHamid/LKGeek_sdm660/blob/adios-wayne/init/main.c
[59] https://chromium.googlesource.com/chromiumos/third_party/mesa/+/refs/heads/factory-rauru-16167.B-chromeos-freedreno/meson_options.txt
[60] https://github.com/SailfishOS-MI-A2/android_vendor_xiaomi_sdm660-common/tree/hybris-17.1/proprietary/vendor/bin

[61]: https://github.com/SailfishOS-MI-A2/droid-hal-jasmine_sprout/blob/2ef7f25fef0e8812f4128cab2ee071a52f721e19/droid-hal-jasmine_sprout.spec
[62]: https://github.com/SailfishOS-MI-A2/droid-config-jasmine_sprout/tree/c4ef076f0cf5008cb59a370ed1086eacada2bdca
[63]: https://github.com/SailfishOS-MI-A2/droid-hal-version-jasmine_sprout/blob/3aa4ed076440ce90c5a744d17b710ed5b378ebfd/rpm/droid-hal-version-jasmine_sprout.spec
[64]: https://github.com/SailfishOS-MI-A2/Releases/releases/tag/20210726
[65]: https://github.com/SailfishOS-MI-A2/Releases/releases/tag/20210323
[66]: https://forum.sailfishos.org/t/community-hardware-adaptations/14081
[67]: https://forum.sailfishos.org/t/release-notes-finlayson-5-2-0-22/35632/1
[68]: https://forum.sailfishos.org/t/release-notes-pispala-5-1-0-11/29751
[69]: https://releases.sailfishos.org/sdk/installers/3.13.5/
[70]: https://releases.sailfishos.org/sdk/targets/
[71]: https://releases.sailfishos.org/sdk/installers/3.5.7.deprecated/
[72]: https://github.com/SailfishOS-MI-A2/android_device_xiaomi_jasmine_sprout/blob/57f3197fb6c4fc79e3463f09a77d2830a756fc88/BoardConfig.mk
[73]: https://github.com/SailfishOS-MI-A2/android_device_xiaomi_jasmine_sprout/blob/57f3197fb6c4fc79e3463f09a77d2830a756fc88/rootdir/etc/fstab.qcom
[74]: https://github.com/SailfishOS-MI-A2/droid-config-jasmine_sprout/blob/c4ef076f0cf5008cb59a370ed1086eacada2bdca/sparse/var/lib/flash-partition/device-info
[75]: https://github.com/SailfishOS-MI-A2/android_kernel_xiaomi_sdm660/blob/23caa3a67c005f0ed156bc98ad2f3f0bc3c28907/Makefile
