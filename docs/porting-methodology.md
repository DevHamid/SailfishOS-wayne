# Android phone to Linux phone: a reusable porting methodology

**Proposed home:** `DevHamid/SailfishOS-wayne`  
**Audience:** Ahmad, first-time builders, and experienced device porters  
**Worked example:** Xiaomi Mi 6X (`wayne`), Qualcomm SDM660, with `DevHamid/LKGeek_sdm660`, branch `adios-wayne`  
**Status:** Research-backed methodology and documentation blueprint. This is **not** a tested wayne installation guide, a completed kernel audit, or a claim that Sailfish OS already boots on this device.

> **The first success is a recoverable phone with a reachable shell, not a working desktop.** Keep Android restore files and an independently usable recovery route before changing anything.

The HADK warns that replacing device software can cause data loss, security problems, and other damage; use a spare device and accept the risks before flashing.[11]

## How to use this knowledge base

Read sections 1-3 before running commands. Complete the discovery checklist before selecting kernel changes. Follow the Sailfish-specific adaptation path in sections 5-6 only after selecting a compatible Android base. Use section 8 to test one layer at a time. For a future phone, copy the template in section 11 rather than replacing every occurrence of `wayne` in an installation script.

Commands are labeled by where they run:

| Label | Meaning |
|---|---|
| **HOST** | The Linux computer connected to the phone, or a specifically identified CI runner. |
| **ANDROID** | A shell inside the currently installed Android system. Commands needing root say so. |
| **HABUILD SDK** | The Android/HA build environment, normally an Ubuntu chroot configured by the HADK. |
| **PLATFORM SDK** | The Sailfish environment for building RPM packages and installation images. |
| **SAILFISH** | A shell on the phone after switching into the Sailfish root filesystem. |
| **RECOVERY / INITRD** | A small rescue or early-boot environment, not necessarily the installed OS or its kernel. |

The HADK deliberately separates its HA build SDK from its Platform SDK; they build different parts of the port.[15] A **chroot** is a separate directory treated as the filesystem root by a group of processes. It is not a virtual machine and still uses the host kernel.

**Placeholder rule:** Values such as `REPLACE_ME`, `OWNER`, and `DEVICE` in templates are not working repository names or validated device settings. Replace them using your inventory. Never guess a partition number, RAM address, boot-image header, or firmware version.

---

## 1. The mental model: what are we actually porting?

### 1.1 Replace the operating environment, not necessarily every driver

Android already uses a Linux kernel. The difficult part is making a different mobile operating system use the phone's hardware correctly. A normal desktop installer does not know the phone's boot format, display wiring, modem services, partition map, or vendor interfaces.

For a **Sailfish/libhybris port**, the usual strategy is to retain a compatible Android-derived kernel and vendor hardware implementation, adapt the Android pieces that the hardware needs, and run a Sailfish GNU/Linux userspace above them. Sailfish's official adaptation documentation describes this as a board-support-package layer plus a hybris layer.[1][15]

```text
Native Linux applications and mobile interface
                  |
Sailfish userspace: services, package manager, graphics/audio middleware
                  |
Hardware adaptation and libhybris bridges
                  |
Selected Android libraries, HAL services, and vendor binary libraries
                  |
Device-specific Linux kernel + device tree + kernel drivers
                  |
Phone hardware and peripheral firmware
```

Plain-language vocabulary:

- **Kernel:** the privileged core that manages memory, processes, and hardware.
- **Userspace:** everything outside the kernel: shells, services, applications, and the mobile interface.
- **GNU/Linux userspace:** the Linux operating environment used by Sailfish Core. Do not assume every alternative mobile OS uses the same libraries or init system.
- **Driver:** code that operates hardware. Some drivers run in the kernel; vendor hardware support also includes libraries and services outside it.
- **Firmware:** programs loaded into separate processors, such as a Wi-Fi chip or modem. Firmware is not the same thing as an Android userspace library.
- **BSP, or board support package:** the hardware-support collection for a particular board/platform.
- **HAL, or hardware abstraction layer:** a standard-facing interface over hardware-specific implementations. The word can refer to Android HAL modules or the broader Sailfish adaptation; specify which you mean.
- **Blob:** a binary supplied without its corresponding source code, often a vendor library or firmware file.
- **ABI, or application binary interface:** the precise binary-level agreement between programs and libraries. Having the same CPU architecture alone does not guarantee ABI compatibility.

Android libraries generally use **Bionic**, Android's C library. Sailfish uses **glibc**, the GNU C library. **libhybris** allows glibc-based programs to access selected Bionic-based libraries; it does not replace missing kernel drivers or make arbitrary Android-version combinations compatible.[1] Keep the kernel, Android hardware base, HAL interfaces, vendor libraries, and firmware as a documented compatibility set. UBports similarly stresses that vendor blobs are specific to the device **and** Android version.[4]

### 1.2 The boot journey

For the classic HADK deployment, the build produces `hybris-boot.img`, containing a kernel and custom initial RAM filesystem, and a separate Sailfish root filesystem. The root filesystem commonly lives in a subdirectory of Android's `/data` partition. The early environment mounts the required storage and switches into that root filesystem.[15][16]

```text
Power button
  -> bootloader selects a boot image
  -> Linux kernel starts
  -> initrd/initramfs runs its /init program
  -> early USB diagnostics and storage setup
  -> locate and mount the Sailfish rootfs
  -> switch_root into it
  -> systemd starts Sailfish services and the Android hardware adaptation
  -> display, input, network, audio, and other services become usable
```

- **Bootloader:** the small program that decides which signed/authorized image to start.
- **Boot image:** a device-specific package of startup components. It is not the complete OS installation.
- **Initrd/initramfs:** a tiny first filesystem loaded into RAM. Documentation often uses these names loosely; here they mean the early rescue/startup environment.
- **Rootfs:** the main root filesystem containing directories such as `/etc`, `/usr`, and `/var`.
- **Mount:** attach a filesystem at a directory so its files become accessible.
- **Bind mount:** expose an existing directory at an additional location.
- **`switch_root`:** hand over from the temporary startup filesystem to the real OS root.
- **systemd:** the service manager used by Sailfish; it starts and supervises system services.

The HADK's traditional arrangement keeps Android partitions and puts Sailfish beside Android's data. That **does not itself provide a boot menu or prove dual boot works**.[15] The early boot code must also be able to access `/data`: its filesystem, encryption, directory permissions, and any necessary keys are part of the port. A recovery that decrypts Android data does not prove a different initrd can decrypt it.

**New-device exception:** not every Android phone stores everything in one classic `boot.img`. Modern layouts can split the kernel, vendor ramdisk, device tree, and generic ramdisk across `boot`, `vendor_boot`, and `init_boot`. Inspect the actual image headers and board configuration; do not choose a layout merely from the installed Android version.[39][40]

### 1.3 A/B slots and dual boot: an option, not a universal requirement

An **A/B device** has two sets of selected OS partitions. Android designed these slots for resilient updates: install into the unused slot, try it, and fall back if it does not boot. The slots have bootable/successful state, and an unsuccessful slot can be abandoned by the bootloader.[17]

On some devices, a porter can deliberately use one boot path for Android and another for Linux. Treat this as a separate, device-specific dual-boot project, not the standard meaning of A/B. Confirm all of the following before implementing it:

1. The device really has the required slotted partitions.
2. Each boot image uses the correct vendor/system/firmware set for that boot path.
3. The initrd intentionally selects the correct rootfs and Android hardware partitions.
4. The port handles slot-success bookkeeping instead of unexpectedly falling back.
5. Shared `/data` access, encryption, and filesystem ownership are understood.
6. Android OTA updates cannot silently overwrite the Linux slot or its dependencies.
7. The restore guide covers failure in either slot, including verified-boot requirements.

An A/B slot is not a virtual machine or a second independent phone. Do not promise complete storage isolation.

**Important wayne correction:** community device documentation distinguishes Mi 6X `wayne`, which is **A-only**, from Mi A2 `jasmine`/`jasmine_sprout`, which uses A/B. Their relationship does not make their images or partition instructions interchangeable.[22] On an unmodified wayne, do **not** use `boot_b`, `--set-active`, or Mi A2 slot instructions. Confirm the physical phone's current map because previously modified devices may differ. Possible experiments include temporary RAM boot where supported, or an explicitly developed A-only boot-switching arrangement; neither is promised here. Do not repartition to create slots as a beginner prerequisite.

### 1.4 What generalizes to Ubuntu Touch and postmarketOS?

| Route | What is reused | What changes in the workflow |
|---|---|---|
| Sailfish/libhybris | Android kernel, compatible vendor implementation, selected Android components | HADK, hybris boot/initrd, droid-hal/config RPMs, Sailfish middleware and rootfs. |
| Ubuntu Touch/Halium | Android hardware base, device-compatible blobs and kernel | Follow the selected Halium version and current UBports build/installation path. Do not substitute Sailfish RPMs or initrd scripts. |
| postmarketOS-style downstream port | Device's vendor kernel, device metadata, required firmware | `pmbootstrap`, device/kernel packages, `APKBUILD` recipes, distro-specific rootfs/initramfs. Proprietary Android graphics support is not automatically supplied by reusing a kernel. |
| Mainline Linux port | Upstream-compatible kernel drivers, device tree, required peripheral firmware | Hardware enablement rather than a libhybris adaptation; use native graphics/input/audio interfaces and the chosen distribution's packaging. |

UBports describes a port as the UT rootfs, Halium, and matching vendor blobs; its current guide separates modern standalone-kernel work from deprecated full-system/halium-boot methods.[4][23]

The postmarketOS porting material distinguishes downstream kernels from shared close-to-mainline kernels and documents device, kernel, and firmware packages.[18] Its upstream-first explanation explicitly contrasts that route with Android/Halium userspace dependencies.[30]

**What stays universal:** identify the device, prove recovery, choose a hardware interface strategy, document a compatible stack, audit the kernel, build reproducibly, bring up a shell, test subsystems, and publish evidence. **What is not universal:** libhybris, glibc, systemd, RPM packaging, rootfs-on-`/data`, or A/B dual boot.

---

## 2. Stage zero: decide whether the device is a sensible target

Use a spare phone. First collect facts while Android still works. **An unknown item is not a pass.**

### 2.1 Device-agnostic feasibility checklist

| Check | Evidence to record | Stop or investigate if... |
|---|---|---|
| Exact identity | Marketing model, model number, board revision, Android codename, bootloader product | Marketing name and bootloader identity disagree. |
| SoC and architecture | SoC family, CPU architecture, GPU, platform string; kernel architecture and Android library bitness separately | A related phone is your only hardware evidence. |
| Bootloader unlock | Vendor-supported procedure or reliable device-specific documentation; current lock state | There is no known path to start custom images. Root access alone is not proof. |
| Recovery and restore | Tested hardware key sequence, working recovery/fastboot access, exact matching stock images | You cannot recover independently after Android stops booting. |
| Kernel source | Repository, branch, exact commit, defconfig, device-tree target, toolchain, license | Source is incomplete, cannot reproduce a known Android boot, or does not match the hardware. |
| Existing work | Sailfish/mer-hybris, UBports/Halium, postmarketOS device pages; maintained Android device/common trees | A forum claim has no source, base version, logs, or working feature list. |
| Android hardware base | Exact ROM release/fingerprint, Android version, vendor image and firmware requirements | Kernel and blobs are being mixed only because they are newer. |
| Partition layout | A-only/A/B/virtual A/B, physical/dynamic partitions, block mapping, sizes, boot headers, verified-boot chain | You cannot name the exact image destination and rollback path. |
| `/data` suitability | Actual free bytes, filesystem, encryption mode, access from intended initrd | Linux cannot access its rootfs or expected unpacked size will not fit. |
| Hardware baseline | What works in Android today: display, touch, Wi-Fi, audio, modem, sensors, suspend | A Linux failure might actually be an existing hardware/Android failure. |
| Maintenance | Available maintainers, kernel/security state, build resources, blob redistribution constraints | You need a dependable daily driver before basic bring-up exists. |

A previous port is reusable evidence, not an automatic compatibility guarantee. Record its **base Android version, kernel commit, release date, maintained status, and limitations** before borrowing anything. Search the codename together with `Sailfish`, `Halium`, `Ubuntu Touch`, `postmarketOS`, `device tree`, and the SoC name. Check repositories and issue history, not just search-result titles.

### 2.2 Collect a read-only Android baseline

**HOST, Android running with USB debugging authorized:**

```bash
mkdir -p device-evidence
adb devices
adb shell getprop ro.product.device > device-evidence/codename.txt
adb shell getprop ro.product.model > device-evidence/model.txt
adb shell getprop ro.board.platform > device-evidence/platform.txt
adb shell getprop ro.product.cpu.abilist > device-evidence/android-abis.txt
adb shell getprop ro.build.fingerprint > device-evidence/android-fingerprint.txt
adb shell getprop ro.vendor.build.fingerprint > device-evidence/vendor-fingerprint.txt
adb shell getprop ro.boot.slot_suffix > device-evidence/slot-suffix.txt
adb shell getprop ro.boot.verifiedbootstate > device-evidence/verified-boot.txt
adb shell getprop ro.crypto.type > device-evidence/encryption-type.txt
adb shell uname -a > device-evidence/android-kernel.txt
adb shell cat /proc/partitions > device-evidence/partitions.txt
adb shell cat /proc/mounts > device-evidence/mounts.txt
adb shell df -h /data > device-evidence/data-space.txt
adb shell 'ls -l /dev/block/by-name /dev/block/bootdevice/by-name' \
  > device-evidence/by-name.txt 2>&1
```

Some paths/properties will not exist or will be permission-restricted. Preserve the error; do not replace it with an assumed value. The HADK specifically derives mountpoint mappings from the running Android base and its fstab rather than copying another phone's block numbers.[2]

**Optional, only when Android `su` is already available:**

```bash
adb exec-out su -c 'cat /proc/config.gz' > device-evidence/android-config.gz
adb exec-out su -c 'dmesg' > device-evidence/android-dmesg.txt
```

`/proc/config.gz` needs the relevant kernel config-export options; if unavailable, obtain the resolved `.config` from the exact Android build instead. Do not obtain an unrelated stock config and label it as the running custom kernel.

**HOST, after deliberately entering the bootloader using the device's documented procedure:**

```bash
fastboot devices
fastboot getvar product 2>&1
fastboot getvar current-slot 2>&1
fastboot getvar slot-count 2>&1
fastboot getvar has-slot:boot 2>&1
```

An unsupported `getvar` is not proof that a partition scheme is absent. Cross-check the block map, fstab, and device tree. These are queries; do not add unlock, flash, erase, format, or slot-changing commands to this inventory block.

Before publishing evidence, remove serial numbers, IMEIs, MAC addresses, personal network names, account data, and authentication material. Keep unredacted backups private. Back up personal files and device-specific calibration/persistent data using a verified device-specific procedure; never restore another phone's calibration identifiers.

### 2.3 `/data` capacity: calculate from your image, not a magic minimum

Record both free bytes and free inodes. Budget for the **uncompressed** rootfs, package installation/update working space, logs, Linux user files, any retained download archive, optional container images, and Android's continued use of the same storage. Measure a representative extracted rootfs on the build machine with `du`, then document the chosen reserve. A small compressed download does not establish that installation fits.

If data is encrypted, document how the initrd unlocks it and where keys come from. An unencrypted development setup is a security trade-off, not an invisible prerequisite. A format destroys data and can destroy the rootfs too; any device-specific installation guide must put backup and explicit consent before that step.

**Gate A:** proceed only after exact identity, a restore route, a plausible matched hardware stack, storage access, and enough measured space are documented.

---

## 3. Establish the worked example without confusing it with universal facts

| Item | wayne example | Evidence / remaining work |
|---|---|---|
| Device | Xiaomi Mi 6X, codename `wayne`, SDM660 | Owner-provided target; the kernel branch describes the same target.[8] |
| Kernel repository | `https://github.com/DevHamid/LKGeek_sdm660` | Branch `adios-wayne`; record an exact commit for every real audit.[8] |
| Kernel release | Source Makefile declares `4.19.325` | Source version is not evidence that this kernel is running on the phone.[25] |
| Candidate build config | `arch/arm64/configs/vendor/wayne-oss-perf_defconfig` | Branch documentation identifies it; confirm the actual build workflow still selects it.[8][26] |
| Partition assumption | A-only, not Mi A2 A/B | Community documentation; verify the physical device before installation.[22] |
| Android base and blobs | Not selected in this methodology | Must be established from a booting compatible base and supported hybris branch. |
| Recovery, encryption, free space | Not measured here | Collect on the physical device. |
| Existing Sailfish boot / hardware support | Not established here | Do not label a future README as working based on this methodology. |

Two useful **source-level examples**, not a complete audit:

- The retrieved candidate defconfig explicitly disables `CONFIG_FHANDLE`. That is a reason to run the target Sailfish kernel checker and review requirements, not a reason to assume the existing Android config is already Sailfish-ready.[26][33]
- Upstream Linux v4.19's Android Kconfig does not declare binderfs, whereas the retrieved wayne tree's Android Kconfig **does** declare `ANDROID_BINDERFS`. This is a concrete example of a backport: kernel version alone cannot determine availability. Its Kconfig presence still does not prove the option resolves enabled or works at runtime.[27][28]

The LineageOS wayne page currently warns that the device is no longer maintained. Its build/installation information is a reference for discovery, not evidence that official current builds or a Linux port exist.[9]

---

## 4. Kernel preparation: a repeatable audit for any device

### 4.1 Define three profiles before changing config

Keep separate requirement lists:

1. **Base boot/Linux:** initrd, storage/filesystems, service-manager requirements, USB access, diagnostics.
2. **Android hardware adaptation:** binder interfaces, shared-memory and graphics interfaces expected by the selected Android base, vendor drivers, required compatibility support.
3. **Optional Android application container:** Waydroid/LXC isolation, cgroups, separate binder devices, container networking, and a compatible rendering path.

Do not make optional containers a prerequisite for proving the first Linux boot. Waydroid documentation asks for binder and **either ashmem or memfd**, but the correct choice still depends on its Android image and runtime.[12] A memfd-capable kernel does not automatically make an old vendor library stop expecting `/dev/ashmem`.

An **Android hardware container/service environment** and an **Android app container** solve different problems. If both run, plan separate binder contexts, mounts, devices, and service names so their context managers cannot collide. Binderfs supports independent instances with private binder devices; mounting it initially provides `binder-control`, not every binder node an Android stack needs.[13]

### 4.2 First identify the real inputs

**HOST, inside the discovered kernel checkout:**

```bash
git status --short
git branch --show-current
git rev-parse HEAD
git log -1 --format='%H %cI %s'
grep -E '^(VERSION|PATCHLEVEL|SUBLEVEL|EXTRAVERSION) *=' Makefile
```

Then read the Android `BoardConfig*.mk`, kernel build wrapper, CI workflow, config fragments, and build log. Search for `TARGET_KERNEL_CONFIG`, `DEFCONFIG`, `KERNEL_CONFIG`, `merge_config`, and `olddefconfig`. The HADK explicitly recommends examining both board configuration and the build's actual make invocation to identify the selected defconfig.[2]

**Defconfig** is a short configuration input. **Kconfig** defines available options, dependencies, defaults, and selections. **Resolved `.config`** is the expanded result that the build actually uses. Kernel documentation warns that symbols can change across releases and that forced settings still obey dependencies.[24]

Audit these independently:

```text
source implementation exists
    -> Kconfig symbol exists and is reachable for this architecture
    -> intended input requests the setting
    -> final .config resolves to the required value
    -> required files/modules enter the installation image
    -> the running phone exposes and successfully uses the interface
```

Never compress this chain into “supported” after a single grep.

### 4.3 Exact symbol categories to investigate

This table is a **search/decision matrix**, not a universal fragment to enable wholesale. Prefix every symbol below with `CONFIG_`. `y` means built in; `m` means a separately loaded module; `n` means disabled. Hidden/selected symbols may not be directly settable. Older vendor trees and backports can use different names.[24]

| Category | Symbols / interfaces to inspect | How to decide and verify |
|---|---|---|
| Early boot and rootfs | `BLK_DEV_INITRD`, matching `RD_*`, `DEVTMPFS`, `DEVTMPFS_MOUNT`, `TMPFS`, `PROC_FS`, `SYSFS`, `EXT4_FS`/`F2FS_FS`, actual storage drivers; `BLK_DEV_LOOP` for image-backed roots | Everything needed before rootfs/module loading must be built in or included and loaded in the initrd. Match the actual initrd compression and filesystem. |
| Service-manager basics | `FHANDLE`, `EPOLL`, `SIGNALFD`, `TIMERFD`, `INOTIFY_USER`, `TMPFS_POSIX_ACL`, `UNIX`, `CGROUPS`; selected release's checker requirements | Run `mer-kernel-check` against the resolved config. Requirements come from the target release, not a remembered list.[33] |
| Binder IPC | `ANDROID` where present, `ANDROID_BINDER_IPC`, `ANDROID_BINDER_DEVICES`; device nodes such as `binder`, `hwbinder`, `vndbinder` | Match the HAL generation and expected device paths. A string setting is not a yes/no option. Inspect service access and permissions.[27][28] |
| Binderfs | `ANDROID_BINDERFS`; `/proc/filesystems`; runtime binder mounts | Useful for separate Android environments; determine whether the chosen container integration requires it. Check actual backport code, not kernel release alone.[13][27] |
| Legacy ashmem | `ASHMEM`, its `SHMEM` dependency, `/dev/ashmem` | Keep if the selected Android HAL/app image expects the ashmem interface. Upstream v4.19 declares it under staging Android.[38] |
| memfd/shared memory | `MEMFD_CREATE`, `SHMEM`, `TMPFS`; actual `memfd_create` syscall behavior | Required for a chosen memfd-based userspace path. It is not an ashmem emulation switch.[12][37] |
| Sync/fences | Older trees: `SYNC` if defined; newer/backported trees: `SYNC_FILE`, `DMA_SHARED_BUFFER`; `SW_SYNC` only if genuinely needed | A fence says when a shared graphics buffer is ready. Inspect allocator/compositor expectations. Upstream v4.19 labels `SW_SYNC` a test/debug interface, not a universal production requirement.[29] |
| Namespaces | `NAMESPACES`, `UTS_NS`, `IPC_NS`, `PID_NS`, `NET_NS`, `USER_NS`; `CGROUP_NS` only in trees that actually define it | Namespaces give containers separate views of process IDs, mounts, networking, and related resources. User namespaces depend on the selected privileged/unprivileged model. Do not invent `CONFIG_MNT_NS`: mount-namespace support is not a separate switch of that name in ordinary Linux trees.[19][31] |
| Cgroup core/controllers | `CGROUPS`, `CGROUP_SCHED`, `FAIR_GROUP_SCHED`, `CFS_BANDWIDTH`, `CPUSETS`, `CGROUP_CPUACCT`, `MEMCG`, `BLK_CGROUP`, `CGROUP_PIDS`, `CGROUP_FREEZER`, `CGROUP_DEVICE` where defined | Controllers manage resource allocation. Check which the chosen LXC/Android version uses, how systemd mounts/delegates them, and whether v1/v2/hybrid matches. “All cgroups enabled” does not establish a usable hierarchy.[19][36] |
| Container filesystem/security | `DEVPTS_MULTIPLE_INSTANCES` on older trees, `POSIX_MQUEUE`, `SECCOMP`, `SECCOMP_FILTER`, `OVERLAY_FS` if used, `KEYS`; required LSM support | Validate actual runtime policy, device permissions, and mount setup. Seccomp filters system calls. An LSM is a security-policy framework such as SELinux or AppArmor; choose policy according to the OS, not a blanket disable rule. |
| veth/bridge | `NET`, `INET`, `NET_NS`, `VETH`, `BRIDGE`, `BRIDGE_NETFILTER` if bridge filtering is required, `TUN` if the runtime needs it | A veth pair is a virtual cable; a bridge is a virtual network switch. Verify link creation, addresses, and forwarding in a controlled test. |
| Routing/NAT/firewall | `NETFILTER`, `NF_CONNTRACK`, `NF_NAT`, `NETFILTER_XTABLES`, `IP_NF_IPTABLES`, `IP_NF_FILTER`, `IP_NF_NAT`, `NETFILTER_XT_MATCH_CONNTRACK`, and the tree's masquerade target | NAT lets a private container network share the host connection. Inspect the actual iptables/nftables backend and Android netd requirements; add IPv6 and policy-routing features where used. Upstream v4.19 uses `IP_NF_TARGET_MASQUERADE` and additional IPv4 NAT symbols.[32] |
| GPU/display/memory allocation | Vendor path: tree-specific `QCOM_KGSL`, Qualcomm display/MDSS/SDE, `ION`, `ION_*`, or allocator backports; native path: `DRM`, `DRM_MSM` on applicable Qualcomm platforms, matching Mesa driver | Audit the whole chain: kernel GPU/display driver, allocator, firmware, EGL/GLES or Mesa, hwcomposer/native compositor, permissions. KGSL and DRM/Mesa are not interchangeable by toggling one flag. A successful Sailfish compositor does not prove Waydroid GPU compatibility.[1][15] |
| USB debugging network | `USB_GADGET`, controller driver, legacy `USB_ETH`/`USB_ETH_RNDIS` or configfs `USB_CONFIGFS`, `USB_CONFIGFS_RNDIS`, `USB_CONFIGFS_ECM` as supported | Match the initrd's gadget setup and host drivers; do not enable conflicting gadget approaches blindly. Early USB networking is the HADK's main blind-debugging route.[16] |
| Persistent crash logs | `PSTORE`, `PSTORE_RAM`, `PSTORE_CONSOLE`, optionally `PSTORE_PMSG`; vendor-only `PSTORE_LAST_KMSG` if defined | Ramoops also needs correctly reserved persistent RAM and a functioning backend. Its device-tree resources and warm-reset survival must be tested.[14] |
| Config provenance | `IKCONFIG`, `IKCONFIG_PROC`, release/localversion/build ID | Make it possible to compare the running config and kernel identity with the artifact. These aid verification; they do not make the port compatible. |

Do not treat `CONFIG_ANDROID_PARANOID_NETWORK=n` or “disable SELinux” as timeless universal rules. The retrieved `mer_verify_kernel_config` explicitly allows `ANDROID_PARANOID_NETWORK` either way and explains the group-membership handling; the HADK's SELinux workaround is scoped to particular older Android bases. Check your adaptation generation and policy.[16][33]

### 4.4 Copy-paste discovery: grep first, then map the symbols

**HOST, kernel checkout; set `DEFCONFIG` to the actual relative path:**

```bash
export DEFCONFIG='REPLACE_ME'
test "$DEFCONFIG" != REPLACE_ME && test -f "$DEFCONFIG" || {
  printf '%s\n' 'Set DEFCONFIG to the file selected by your build.' >&2
  exit 1
}
grep -nE 'CONFIG_(ANDROID|ASHMEM|MEMFD|SHMEM|SYNC|DMA_SHARED_BUFFER|NAMESPACES|.*_NS|CGROUP.*|MEMCG|CPUSETS|VETH|BRIDGE.*|NF_.*|IP_NF_.*|NETFILTER.*|DRM.*|QCOM_KGSL|ION.*|PSTORE.*|FHANDLE)' \
  "$DEFCONFIG" || true
```

This prints enabled entries **and** `# CONFIG_... is not set` lines. No output means no matching explicit input, not necessarily disabled: Kconfig defaults, selected dependencies, and later fragments still matter.

Map a symbol in the actual tree, not in an unrelated current kernel:

```bash
git grep -n -E '^[[:space:]]*(menu)?config[[:space:]]+(ANDROID_BINDERFS|ASHMEM|MEMFD_CREATE|SYNC_FILE|PSTORE_RAM)([[:space:]]|$)' \
  -- '*Kconfig*'
git grep -n 'IP_NF_TARGET_MASQUERADE' -- '*Kconfig*' '*Makefile*'
```

Open the matching Kconfig section and follow `depends on`, `select`, `default`, and parent `if`/menu conditions. Compare with the source of the version your requirements were written for. Record an explicit alias/absence decision, for example:

| Requirement wording | Target-tree finding | Decision |
|---|---|---|
| binderfs on generic v4.19 | Not declared by upstream v4.19 Android Kconfig | Look for a vendor backport; do not add a dead config line.[28] |
| binderfs on the example wayne tree | `ANDROID_BINDERFS` declared | Inspect dependencies, resolved config, device allocation, and real container behavior.[27] |
| “enable sync” from an old guide | Target has `SYNC_FILE` | Verify equivalent interface with the actual graphics stack; do not assume an old `SYNC` line works.[29] |
| Modern masquerade config spelling | Upstream v4.19 has `IP_NF_TARGET_MASQUERADE` | Use target-tree definitions and dependencies; vendor backports may differ again.[32] |

### 4.5 Reusable audit helper: distinguish explicit input, source presence, and final output

Save this as `scripts/audit-kernel-config.py` in the future documentation repo. It uses Python 3's standard library. It **does not edit the kernel**, infer dependency satisfaction, automatically rename symbols, or certify a port.

```python
#!/usr/bin/env python3
"""Inventory selected kernel symbols; this is not a compatibility checker."""
import argparse
import csv
import os
import re
import sys
from pathlib import Path

GROUPS = {
    "boot": "BLK_DEV_INITRD DEVTMPFS DEVTMPFS_MOUNT TMPFS PROC_FS SYSFS EXT4_FS F2FS_FS BLK_DEV_LOOP FHANDLE",
    "binder": "ANDROID ANDROID_BINDER_IPC ANDROID_BINDER_DEVICES ANDROID_BINDERFS",
    "memory": "ASHMEM MEMFD_CREATE SHMEM",
    "fences": "SYNC SYNC_FILE DMA_SHARED_BUFFER SW_SYNC",
    "namespaces": "NAMESPACES UTS_NS IPC_NS PID_NS NET_NS USER_NS CGROUP_NS",
    "cgroups": "CGROUPS CGROUP_SCHED FAIR_GROUP_SCHED CFS_BANDWIDTH CPUSETS CGROUP_CPUACCT MEMCG BLK_CGROUP CGROUP_PIDS CGROUP_FREEZER CGROUP_DEVICE",
    "container": "DEVPTS_MULTIPLE_INSTANCES POSIX_MQUEUE SECCOMP SECCOMP_FILTER OVERLAY_FS KEYS",
    "network": "VETH BRIDGE BRIDGE_NETFILTER TUN NETFILTER NF_CONNTRACK NF_NAT NETFILTER_XTABLES IP_NF_IPTABLES IP_NF_FILTER IP_NF_NAT IP_NF_TARGET_MASQUERADE NETFILTER_XT_TARGET_MASQUERADE NETFILTER_XT_MATCH_CONNTRACK",
    "graphics": "QCOM_KGSL DRM DRM_MSM ION",
    "usb": "USB_GADGET USB_CONFIGFS USB_CONFIGFS_RNDIS USB_CONFIGFS_ECM USB_ETH USB_ETH_RNDIS",
    "diagnostics": "PSTORE PSTORE_RAM PSTORE_CONSOLE PSTORE_PMSG PSTORE_LAST_KMSG IKCONFIG IKCONFIG_PROC",
}


def read_config(path):
    values, duplicates = {}, set()
    for line in path.read_text(errors="replace").splitlines():
        match = re.match(r"^(CONFIG_[A-Za-z0-9_]+)=(.*)$", line)
        off = re.match(r"^# (CONFIG_[A-Za-z0-9_]+) is not set$", line)
        if match:
            key, value = match.groups()
        elif off:
            key, value = off.group(1), "n"
        else:
            continue
        if key in values:
            duplicates.add(key)
        values[key] = value
    return values, duplicates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tree", type=Path)
    parser.add_argument("defconfig", type=Path)
    parser.add_argument("--resolved", type=Path)
    args = parser.parse_args()
    tree = args.tree.resolve()
    if not tree.is_dir():
        parser.error("tree must be an existing kernel source directory")
    inputs, duplicates = read_config(args.defconfig)
    final, final_duplicates = read_config(args.resolved) if args.resolved else ({}, set())
    index = {}
    for root, dirs, files in os.walk(tree):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in {"out", "audit-out"}]
        for name in files:
            if not name.startswith("Kconfig"):
                continue
            path = Path(root) / name
            for number, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
                match = re.match(r"^\s*(?:menu)?config\s+(\w+)\s*(?:#.*)?$", line)
                if match:
                    key = "CONFIG_" + match.group(1)
                    index.setdefault(key, []).append(f"{path.relative_to(tree)}:{number}")
    writer = csv.writer(sys.stdout)
    writer.writerow(["category", "symbol", "declared_in_tree", "explicit_input", "resolved", "locations", "notes"])
    for category, names in GROUPS.items():
        for name in names.split():
            key = "CONFIG_" + name
            notes = []
            if key in duplicates or key in final_duplicates:
                notes.append("DUPLICATE: inspect order/fragments; displayed value is last textual occurrence")
            if key not in index:
                notes.append("NOT_FOUND: investigate version/rename/backport before requiring")
            writer.writerow([category, key, "yes" if key in index else "no",
                             inputs.get(key, "NO_ENTRY"),
                             final.get(key, "NO_ENTRY") if args.resolved else "NOT_PROVIDED",
                             ";".join(index.get(key, [])), ";".join(notes)])


if __name__ == "__main__":
    main()
```

**HOST:**

```bash
python3 scripts/audit-kernel-config.py "$KERNEL_TREE" "$KERNEL_TREE/$DEFCONFIG" \
  > kernel-audit-input.csv
# After the real build/config-generation step:
python3 scripts/audit-kernel-config.py "$KERNEL_TREE" "$KERNEL_TREE/$DEFCONFIG" \
  --resolved "$RESOLVED_CONFIG" > kernel-audit-resolved.csv
```

Set all three variables to actual paths first. A `NOT_FOUND` row for an optional or obsolete symbol is **not** a failed port. A symbol found in another architecture's Kconfig is **not** proof it is available to this build. The helper intentionally leaves such interpretation to the porter. Add your device-specific storage/display/allocator symbols to `GROUPS` as needed.

### 4.6 Generate and check the configuration the build will really use

Prefer the device's actual build wrapper. For a simple standalone kernel tree, the general shape is below. This block is a **method**, not a tested wayne toolchain command:

```bash
# HOST, kernel checkout; configure the matching compiler/toolchain first.
# ARCH is commonly arm64 here, but must match the target device.
export ARCH=arm64
export CONFIG_TARGET='REPLACE_ME'  # Relative to arch/$ARCH/configs/
test "$CONFIG_TARGET" != REPLACE_ME || exit 1
make O=audit-out ARCH="$ARCH" "$CONFIG_TARGET"
make O=audit-out ARCH="$ARCH" olddefconfig
```

Pass the **same compiler, cross-compiler prefix, LLVM flags, fragments, and post-processing** as the production build. `olddefconfig` alone does not reproduce an Android build that merges other fragments afterward. If your wrapper regenerates config, inspect the `.config` after its final generation step and archive that exact file.

For a needed option, change the tracked defconfig/fragment using the tree's configuration tools, resolve dependencies again, and compare the result. Do not add duplicate contradictory lines. Do not force hidden architecture/internal capability symbols merely to satisfy a textual grep.

**`=y`, `=m`, and defaults:**

- Require `=y` for a needed interface before modules can be loaded, unless the correct module is packaged and loaded in the initrd.
- Accept `=m` only when the matching module, dependencies, firmware, permissions, and loading mechanism are in the installed image.
- A Kconfig `default y` is not the same as an explicit input requirement, and can be conditional. The resolved `.config` is the evidence of the value used.
- Record intentional, user-settable portability requirements explicitly in a tracked fragment where practical; record hidden/default-selected requirements in the audit with their dependency chain.
- A line for an undefined symbol does not implement a driver. Identify source/API/backport work separately.

**HABUILD SDK, inside the configured Android tree:**

```bash
hybris/mer-kernel-check/mer_verify_kernel_config \
  "out/target/product/$DEVICE/obj/KERNEL_OBJ/.config"
```

That is the documented HADK command; adjust the output path only from your actual build log.[2] Use the checker revision appropriate to your Android/Sailfish adaptation and archive its output. Resolve errors, review warnings individually, rebuild, and re-run. A clean checker is necessary evidence for its checked requirements, **not** a complete HAL, GPU, LXC, or runtime test.[33]

Once Linux runs, compare `uname -a`, `/proc/version`, and the running config with the artifacts. Run `lxc-checkconfig` when LXC is installed; LXC documents it as a helper for required/missing kernel functionality.[19] Also inspect actual cgroup mounts and delegation, binder mounts and device allocations, and container logs. Do not remount cgroups or create binder devices manually while the adaptation or container service is using them.

**Gate B:** publish the resolved config, input-to-output differences, checker report, required/optional decisions, module packaging plan, and unresolved source gaps. “grep found binder” is not an exit criterion.

---

## 5. Sailfish droid-hal adaptation: assemble the compatible hardware layer

### 5.1 Choose a base and record a compatibility contract

Start with the current Sailfish HADK entry point, then the chosen mer-hybris Android branch and its base-specific notes.[10][2] The guide contains historical examples; a Nexus 5/CyanogenMod command is an illustration, not a recommended wayne base.

Record this contract before syncing a large tree:

```yaml
# Example record format; values marked NOT_SELECTED are deliberately unresolved.
device: wayne
android_base: NOT_SELECTED
android_base_build_fingerprint: NOT_SELECTED
hybris_manifest_branch_and_commit: NOT_SELECTED
kernel_repository: https://github.com/DevHamid/LKGeek_sdm660
kernel_branch: adios-wayne
kernel_commit: NOT_RECORDED
kernel_defconfig: arch/arm64/configs/vendor/wayne-oss-perf_defconfig
vendor_blob_source_and_checksums: NOT_SELECTED
required_firmware: NOT_SELECTED
sailfish_release_and_target_architecture: NOT_SELECTED
```

Choose userspace architecture from the supported adaptation, toolchain, and blob ABI. An ARM64 CPU does not imply that all vendor libraries or historical Sailfish adaptations are 64-bit.

### 5.2 Understand the repositories

| Component | Plain-language job | Typical location |
|---|---|---|
| Main manifest | List of shared Android/hybris repositories | Selected branch of `mer-hybris/android`. |
| Local manifest | Additional/forked repositories for this phone | `.repo/local_manifests/DEVICE.xml`. |
| Device tree, Android meaning | Build recipes, board settings, product files, fstab, init service configuration | `device/VENDOR/DEVICE` and any common-device tree. |
| Kernel device tree | Hardware wiring/resource descriptions compiled into DTB/DTBO | Kernel `.dts`/`.dtsi` sources or the device's actual DT build location. Not the same as the Android device tree. |
| Vendor tree | Blob list/extraction scripts and vendor libraries or references | Usually `vendor/VENDOR/DEVICE`, plus common vendor trees. |
| droid-hal device packaging | Turn Android build outputs into installable Sailfish hardware RPMs | `rpm/`, with `droid-hal-device` helper submodule. |
| droid-configs | Sailfish configuration files, package patterns, hardware policy | `hybris/droid-configs`, normally a `droid-config-DEVICE` repository. |
| droid-hal-version | Package that tracks adaptation version/dependencies | `hybris/droid-hal-version-DEVICE`. |

The HADK documents the local manifest/device/kernel setup and these adaptation packaging repositories separately.[2][3]

### 5.3 Prepare a local manifest deliberately

The following is an **XML template**, not evidence that these example repositories exist. Every `REPLACE_ME` must be replaced and every referenced repository/revision must be checked before `repo sync`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<manifest>
  <remote name="port-github" fetch="https://github.com/" />
  <project remote="port-github" path="device/xiaomi/wayne"
           name="REPLACE_ME/android_device_xiaomi_wayne"
           revision="REPLACE_ME_VERIFIED_COMMIT" />
  <project remote="port-github" path="kernel/xiaomi/sdm660"
           name="DevHamid/LKGeek_sdm660"
           revision="REPLACE_ME_COMMIT_FROM_adios-wayne" />
  <project remote="port-github" path="vendor/xiaomi/wayne"
           name="REPLACE_ME/proprietary_vendor_xiaomi_wayne"
           revision="REPLACE_ME_VERIFIED_COMMIT" />
  <project remote="port-github" path="rpm"
           name="REPLACE_ME/droid-hal-wayne"
           revision="REPLACE_ME_VERIFIED_COMMIT" />
  <project remote="port-github" path="hybris/droid-configs"
           name="REPLACE_ME/droid-config-wayne"
           revision="REPLACE_ME_VERIFIED_COMMIT" />
  <project remote="port-github" path="hybris/droid-hal-version-wayne"
           name="REPLACE_ME/droid-hal-version-wayne"
           revision="REPLACE_ME_VERIFIED_COMMIT" />
</manifest>
```

The kernel/vendor paths must match what your selected board files expect, not merely the names above. Add common-device/common-vendor dependencies. Override shared hybris projects through an intentional fork and matching manifest entries when patches are needed. Resolve duplicate project paths with the manifest's project-removal/replacement mechanism, rather than leaving two repositories assigned to the same directory. Pin resolved commits for releases and export a revision manifest, for example `repo manifest -r -o manifest-pinned.xml`.

The HADK warns not to use `repo sync --fetch-submodules` on hybris-18.1 or newer bases; follow the branch-specific instructions and initialize required packaging submodules appropriately.[2] Do not blindly copy a historical sync command.

### 5.4 Build the selected Android hardware outputs

**HABUILD SDK, after source sync, base-specific fixes, and environment setup:**

```bash
cd "$ANDROID_ROOT"
source build/envsetup.sh
breakfast "$DEVICE"
set -o pipefail
make -j"${JOBS:-2}" hybris-hal droidmedia 2>&1 | tee hybris-hal.log
```

This is the documented general target sequence; use the selected base's actual product setup if it differs.[2] `JOBS` controls parallel compilation; choose it from available memory rather than blindly maximizing CPU use.

Expected classic outputs include `hybris-boot.img`, `hybris-recovery.img`, and Android `system/`/`root/` hardware files.[2] Check actual contents, image size, device tree, kernel release, and ramdisk scripts. An Android AnyKernel ZIP that replaces a kernel is **not** automatically a Sailfish boot image or rootfs installer.

### 5.5 Adapt mounts, services, permissions, and middleware

Work from the running Android base's fstab, block-map evidence, and init files. The HADK converts required Android mounts into systemd mount units and uses device-specific mountpoint fixups during early boot.[2] Record precisely which system/vendor/firmware/persist partitions are needed, read/write intent, and any slot suffix handling. Preserve calibration partitions.

In `droid-configs`, maintain tracked configuration rather than undocumented edits on the phone:

- Hardware service enablement and dependencies.
- Device-node ownership and udev rules.
- Graphics/hwcomposer and compositor configuration.
- Touch orientation, screen geometry, backlight paths, and power policy.
- Audio routing and microphone/headset mappings.
- Sensors, Wi-Fi/Bluetooth integration, modem enablement, and firmware paths.
- Package **patterns**, which are named selections of packages needed by this adaptation.

A **sparse overlay** is a directory tree of configuration files copied into the resulting filesystem. An **RPM** is an installable software package; its `.spec` file is the recipe describing build steps, dependencies, installed files, and metadata. Package the Android HAL outputs so installations and upgrades can track them instead of relying on manual file copying.[3][34]

### 5.6 Package HALs as RPMs

Create device repositories from the HADK's actual `droid-hal-device`, `droid-hal-configs`, and `droid-hal-version` templates; review generated names and dependency declarations before committing.[3]

**PLATFORM SDK, not HABUILD SDK:**

```bash
cd "$ANDROID_ROOT"
rpm/dhd/helpers/build_packages.sh --droid-hal
rpm/dhd/helpers/build_packages.sh --configs
rpm/dhd/helpers/build_packages.sh --mw
rpm/dhd/helpers/build_packages.sh --version
```

The HADK documents these stages and additional helper modes, including `--gg`; inspect the helper and selected release instructions for the exact middleware/graphics set your base needs.[3] Rebuild only the affected stage during iteration, but rebuild downstream packages whenever their actual inputs changed.

A successful RPM command is not sufficient: inspect package file lists, dependencies, architecture, init/service configuration, firmware references, and kernel-module versions. Resolve “installed but unpackaged” files intentionally in the spec; do not hide arbitrary missing-file failures.[3]

**Gate C:** the Android hardware outputs are reproducible; kernel checks are recorded; the HAL/config/middleware packages can be installed together without missing required files or dependencies.

---

## 6. Build the root filesystem and installation artifact

Use the Sailfish Platform SDK and a target for the selected architecture/release. The Platform SDK documentation describes its chroot installation and target setup; the HADK requires the image release to match the build target's repositories.[35][34]

**PLATFORM SDK, after the target and adaptation RPM repositories are configured:**

```bash
cd "$ANDROID_ROOT"
export RELEASE='REPLACE_ME_MATCHING_TARGET_RELEASE'
export EXTRA_NAME='-dev1'
test "$RELEASE" != REPLACE_ME_MATCHING_TARGET_RELEASE || exit 1
rpm/dhd/helpers/build_packages.sh --mic
```

`mic` is the image-creation tool: it assembles a filesystem from package repositories and a **kickstart**, the recipe describing the image. The HADK's helper integrates that stage.[15][34]

Inspect the generated image before touching the phone:

1. Required base, HAL, config, middleware, and diagnostic packages are present.
2. No unresolved package-installation errors were ignored merely because a ZIP exists.
3. The boot image contains the expected kernel, correct DT/DTBO arrangement, and intended initrd.
4. Installer scripts refer only to the verified device and partition paths.
5. The uncompressed rootfs fits the chosen storage budget.
6. File ownership, executable permissions, links, and required extended metadata survive packaging and extraction.
7. The release bundle contains checksums, exact source revisions, a tested-device status, and restore instructions.

The HADK prohibits redistributing certain proprietary/commercial Sailfish components, including Android App Support, in community images. A community port is not an entitlement to those packages.[34] Audit vendor blob/firmware redistribution permissions separately. Do not upload personal backups, modem calibration, keys, or private build credentials as CI artifacts.

**Gate D:** produce an inspectable image and a device-specific installation/rollback draft. Only a real recovery-and-boot test can promote it to a tested installation guide.

---

## 7. Build and CI: design around storage, not wishful thinking

### 7.1 The GitHub Actions free-tier reality

GitHub's standard hosted runner table currently specifies **14 GB SSD storage** for common public-repository Linux runners, and states that standard hosted runner use in public repositories is free. Private-repository compute and paid/larger runners follow different rules.[20] This is not a promise that every image exposes the same free space or that all Actions-related storage is free: measure the current filesystem and review the applicable account limits.

The HADK gives historical examples of **13 GB** for an old synced source tree, **10 GB** for another base's output directory, and additional SDK space. These are dated examples for different trees, not a modern combined requirement or a sizing guarantee.[2][15] They are enough to show why “just build all of Android, both SDKs, RPMs, and rootfs on a 14 GB runner” is not a credible default.

### 7.2 Measure first; clean only known disposable data

**HOST, disposable GitHub runner, before downloads and at stage boundaries:**

```bash
df -h
df -i
free -h
for path in /usr/local/lib/android /usr/share/dotnet /opt/hostedtoolcache \
            "$GITHUB_WORKSPACE" "$RUNNER_TEMP"; do
  if [ -n "$path" ] && [ -d "$path" ]; then
    du -sh "$path" 2>/dev/null || true
  fi
done
```

Suggested policy, not a universal cleanup script:

1. Inventory installed software and measure large directories.
2. Remove unused SDKs/toolchains **only if** the pinned runner image contains them and the job demonstrably does not need them.
3. Package-manager cache cleanup, such as `sudo apt-get clean` on Ubuntu, can be reasonable on a disposable runner; it does not remove the source/build-output budget.
4. Remove downloaded archives after checksum verification and successful extraction, once no later stage needs them.
5. Avoid pulling a large Docker image while retaining duplicate archives and expanded SDKs.
6. Set a measured minimum-free-space gate before expensive stages and fail clearly if it cannot be met.
7. Record before/after disk and inode usage in the job summary.

Do not delete the active compiler, mounted SDK, source checkout, recovery artifacts, or security tools to chase a promised fixed number of recovered gigabytes. Do not reuse disposable-runner cleanup commands on Ahmad's PC. Repartitioning or deleting swap is not the first-line CI storage strategy.

### 7.3 Recommended staged pipeline

| Stage | Inputs | Outputs / acceptance | Sensible execution place |
|---|---|---|---|
| Documentation and static validation | Markdown, manifest/config templates, helper scripts | Links/English-only checks, script tests, XML/YAML syntax, placeholder rejection in release files | Small hosted job. |
| Kernel/config audit | Pinned kernel, actual config/fragments, toolchain metadata | CSV audit, resolved `.config`, checker log, explicit unresolved decisions | Hosted job if measured footprint fits. |
| Kernel + boot/initrd iteration | Known source/toolchain and adaptation inputs | Kernel, DTs, modules, boot image, provenance, checksum | Hosted runner if it fits; otherwise persistent builder. |
| Android hardware layer | Pinned Android/hybris manifest, device/common/vendor trees | Required HAL outputs and reproducibility record | Persistent Linux builder/self-hosted runner is often more practical for a large tree. |
| HAL/config/middleware packaging | Exact Android outputs and Platform SDK target | RPM repository, package file/dependency checks | Separate job/builder with sufficient measured storage. |
| Rootfs/image assembly | Matching RPM repo, kickstart/patterns, release target | Installable image, package inventory, checksums | Separate measured-space job. |
| Device validation | Exact release artifacts on the physical phone | Test matrix and logs linked to artifact hashes | Manual or controlled hardware-in-the-loop; not proven by cloud CI. |

Splitting jobs only helps if each job's peak usage fits its runner. `needs:` controls order; it does not carry files across machines. Transfer the exact required outputs, configuration, and metadata as artifacts or use a persistent builder. Do not assume the RPM stage can work from only `hybris-boot.img`; it also needs the Android output layout/files and build metadata expected by its packaging tools.

### 7.4 Cache bounded, reproducible inputs

GitHub distinguishes dependency caches from other workflow data, evicts caches not accessed for over seven days, and currently documents a default **10 GB per-repository cache limit** with possible paid expansion.[21] Check the repository's current settings before budgeting caches.

- Cache verified toolchain/SDK downloads when their compressed size makes sense.
- Bound `ccache` to the portion of storage the job can afford. Use keys including runner/architecture, compiler identity, kernel/base branch or compatibility boundary, and config/fragments.
- Do not treat a broad restored cache as proof of a correct artifact. Record the exact compiler/config/source and perform a clean control rebuild when diagnosing stale results.
- Avoid caching an entire Android source tree plus `out/` on an undersized runner. Restoring/extracting it still consumes disk space and can have its own peak usage.
- Preserve already-built stage outputs as identified artifacts, not as anonymous mutable caches.
- Run the first complete build on a measured, adequately sized builder. Only then decide which stages can move to free hosted runners.

### 7.5 Make failures diagnosable and builds attributable

Use `set -o pipefail` around `make ... | tee build.log`; otherwise `tee` can hide a failing build command. Upload build logs and resolved config with an always-run artifact step, including on failure. Limit retention and review artifact contents for private data.

Every release should record:

```text
Device and selected Android hardware base
Repo manifest with resolved commits and submodule revisions
Kernel commit, defconfig/fragments, and final .config
SDK target/release and compiler/toolchain identity
Exact build commands and workflow run URL
Kernel/DT/modules/boot-image and rootfs package inventories
Artifact filenames and SHA-256 checksums
Peak disk usage per stage
Physical-device tests and known failures
```

A green workflow proves that its recorded job completed. It does not prove that the phone booted, that a cache contained the intended change, or that graphics/audio/calls work.

---

## 8. Testing and bring-up: make failures smaller

### 8.1 Safety before the first boot

- Confirm the exact codename again and compare the artifact's metadata.
- Have matching stock boot/recovery files and the device-specific restore procedure available offline.
- Know the hardware key sequences to reach recovery and the bootloader.
- Keep sufficient battery and use a reliable cable/direct USB port.
- Prefer a supported temporary RAM-boot path for experiments, when the bootloader and image format permit it. Do not assume `fastboot boot` is supported everywhere.
- Do not flash unrelated `vbmeta`, bootloader, radio, or partition-table images, or relock a bootloader with an unvalidated custom stack.
- For wayne specifically, do not borrow Mi A2 A/B commands; published community notes also warn about rollback protection.[22]

This methodology intentionally does not provide a generic `fastboot flash` command. The destination partition, image format, encryption handling, and recovery procedure belong in a **validated device-specific guide**.

### 8.2 First milestone: a shell over USB

The HADK's hybris initrd provides early USB networking and a development telnet service, with USB descriptor text carrying boot status. Its examples show `192.168.2.15`, port 23 for early access, and port 2323 after a successful root switch in that configuration.[16] These are documented examples, not guaranteed addresses or ports for every port.

**HOST, monitor while booting:**

```bash
sudo dmesg -w
# In another host terminal:
lsusb
lsusb -v 2>/dev/null | grep -E 'iSerial|iProduct|iManufacturer'
ip -br link
ip -br address
```

Look for a new USB network interface and the initrd's reported status. Give the **correct** interface a host address in the corresponding subnet using your host network manager; do not assume its name is `usb0` or that another interface can be reconfigured safely. If using the HADK example subnet, select an unused host address distinct from the phone's address.

Connect to the address/port actually advertised by your build. Telnet has no transport encryption: use it only for isolated development USB access, not a public interface. After the real rootfs starts, enable the intended authenticated SSH path and document the configured user, address, and host-key verification. Do not assume a universal default password or that SSH exists in the initrd.

**HOST, after SSH has deliberately been configured:**

```bash
ssh PORT_USER@PHONE_USB_IP
```

`PORT_USER` and `PHONE_USB_IP` are placeholders. Record whether this shell is in initrd, recovery, or Sailfish. A shell in recovery only proves recovery works.

### 8.3 Bring-up order and exit criteria

The following order is a proposed testing discipline, not a guarantee of hardware support:

| Order | Milestone | Minimal evidence before moving on |
|---|---|---|
| 0 | Recovery and baseline | Android restore path, saved identity/partition map, known-good artifact. |
| 1 | Kernel and initrd | Stable USB enumeration, readable boot status, reachable early shell, expected kernel version. |
| 2 | Storage and root switch | Correct partitions mounted, rootfs found, successful switch, persistent shell, no filesystem errors. |
| 3 | Basic userspace | systemd is PID 1, mounts correct, required service dependencies available, logs captured, restart/reboot behavior understood. |
| 4 | HAL environment | Required Android services start, binder nodes/contexts and permissions correct, no repeated fatal crashes. |
| 5 | Display and input | Compositor starts, frame updates, brightness works, touch coordinates/orientation and buttons verified. |
| 6 | USB SSH and Wi-Fi | Reliable remote shell, association, IP address, route, DNS, traffic, reconnect. Test these separately. |
| 7 | Audio | Speaker, earpiece where applicable, microphone, headset paths, volume, routing and recording. |
| 8 | Power and thermal behavior | Charging state, battery reporting, suspend/resume, idle drain, wake sources, safe temperatures. Repeat after later hardware changes. |
| 9 | Modem and telephony | Only after stable logs: SIM detection, registration, data, calls/SMS and audio routing under explicit tests. Do not infer VoLTE from data registration. |
| 10 | Remaining peripherals | Bluetooth pairing/audio, sensors, rotation/proximity, GNSS, camera/photo/video, flashlight as applicable. |
| 11 | Waydroid/LXC, if desired | Kernel/runtime checks, separate binder setup, container boot, rendering, input/audio, network/DNS, host suspend interaction. |
| 12 | Release and maintenance | Repeated cold/warm boots, regression matrix, package update and rollback tests, usable recovery instructions. |

Do not test emergency calls on live networks. A booting interface is not a daily-driver certificate; unsupported telephony, thermal behavior, or suspend can be release-blocking even when screenshots look good. Enable unstable subsystems one at a time so a modem crash cannot hide a storage or compositor problem.

### 8.4 Capture logs with context

**SAILFISH, appropriate root/devel-su privileges:**

```bash
uname -a
cat /proc/version
cat /proc/cmdline
cat /etc/os-release
findmnt
systemctl --failed
systemctl list-units --all 'droid*'
journalctl -b -o short-monotonic --no-pager
dmesg
```

Save command output on the host, with artifact checksum, build commit, boot mode, test action, and observation. Service names vary: discover them before issuing `systemctl status NAME` or `journalctl -u NAME`. Collect Android HAL `logcat` from the adaptation's configured environment; do not assume a desktop `logcat` binary or an Android `adb shell` exists after root switch.

Enable persistent journaling according to the installed systemd version and available storage. The HADK documents creating `/var/log/journal` and adjusting storage mode to preserve logs across reboots.[16] Cap storage and consider privacy; a persistent journal cannot record a failure that happens before the rootfs/journald starts. `journalctl -b -1` only works when the previous boot was actually preserved.

For Waydroid, collect `systemctl status waydroid-container.service`, `waydroid log`, and `waydroid logcat` using the permissions required by the installed version. These are the diagnostic entry points documented by Waydroid.[12] Separate “container did not start” from “Android booted but compositor/network integration failed.”

### 8.5 One change, one hypothesis, one result

For every failure, record:

```text
Expected behavior:
Exact artifact/commit/config:
Phone boot mode and running kernel:
Smallest repeatable test:
Observed failure and timestamp:
Relevant logs:
Hypothesis:
Single change made:
Retest result:
Rollback result:
```

Do not “fix” audio, permissions, SELinux, binder, and power management in one undocumented step. If a workaround is necessary, mark it temporary, explain what it sacrifices, and turn the successful change into a tracked package/config/kernel commit.

---

## 9. Bootloops: pstore/ramoops and early-boot evidence

**pstore** is the kernel interface for persistent diagnostic records. **ramoops** is a pstore backend that stores logs in reserved RAM intended to survive a restart. Enabling config flags alone is not enough: the memory reservation, backend binding, record sizes, reset behavior, and dump conditions matter.[14]

### 9.1 Before changing anything, establish what failed

| Observation | First investigations |
|---|---|
| No USB enumeration | Boot image/header, kernel/DT match, USB controller/gadget path; bootloader rejection versus kernel failure. |
| Initrd USB shell available, no root switch | Block-device mapping, filesystem support, encryption/unlock, rootfs directory and permissions. |
| Root switch succeeds, no persistent shell | systemd startup, mount ordering, userspace architecture/linker, network service handover. |
| UI black, SSH works | HAL services, graphics allocator/compositor, GPU firmware/device permissions, touch/display independently. |
| Reboot after enabling one HAL/modem service | That service's logs and its kernel subsystem; preserve pstore before further boots. |
| Blank pstore after a freeze | Verify kernel/config/backend and capture conditions. A freeze or abrupt reset need not execute a panic-dump path. |

### 9.2 Ramoops verification checklist

1. **Prove the running kernel.** Compare `/proc/version` and `uname` with the artifact. Recovery may use its own kernel; its `dmesg` is not the previous Sailfish kernel's log.
2. **Prove compiled support.** Check the resolved and running config for `PSTORE`, `PSTORE_RAM`, `PSTORE_CONSOLE`, and optional `PSTORE_PMSG`. `PSTORE_LAST_KMSG` and `/proc/last_kmsg` are vendor-specific, not universal requirements.
3. **Prove reservation and binding.** Inspect the compiled device tree/boot arguments, boot log, and driver binding. Reserve a valid, non-overlapping physical RAM range using the device's actual memory map. Never copy an address from another device.
4. **Prove availability.** Check whether pstore is supported and mounted. A missing `/sys/fs/pstore` directory alone does not prove config is disabled; sysfs/mount state and boot phase matter too.
5. **Prove persistence.** Validate record retrieval after a controlled warm restart and, if explicitly approved and recoverable, a controlled diagnostic panic. Do not provide beginners a blind panic-trigger command.
6. **Prove the trigger.** Panic/oops dumping and persistent console logging are distinct capture paths. An unlogged lockup/reset can leave no useful record even with correct config. Diagnose watchdog behavior before changing unrelated memory reservations.
7. **Collect immediately.** Rescue boots and userspace log services can consume, archive, or overwrite records. Save originals before repeated reboots or deletion.

The kernel documentation explains RAM survival, record sizing, dump filtering, and alternate parameter/reservation methods.[14] Check your **target kernel's** documentation and implementation: current documentation can describe features an old vendor kernel does not have.

**RECOVERY / SAILFISH, read-only collection, root as needed:**

```bash
uname -a
cat /proc/filesystems
mount
ls -la /sys/fs/pstore
# Only if this vendor interface exists:
ls -l /proc/last_kmsg
```

**HOST, only when a rooted recovery with ADB is active:**

```bash
mkdir -p crash-evidence
adb pull /sys/fs/pstore crash-evidence/pstore
# Optional, only when present/readable:
adb pull /proc/last_kmsg crash-evidence/last_kmsg.txt
```

Expected names can include `dmesg-ramoops-*`, `console-ramoops-*`, and `pmsg-ramoops-*`; exact names and available record types vary. If a pstore service already archived records, inspect its configured archive location before concluding the crash had no record.

**Gate E:** each claimed fix links a reproducible failing test to a specific change and a passing retest on the exact new artifact. Keep “source added,” “built,” “booted,” and “hardware tested” as separate statuses.

---

## 10. Documentation architecture for `SailfishOS-wayne`

### 10.1 Exact proposed layout

This is a **proposed repository layout**, not a claim that these files have been created by this task. Keep Markdown usable directly on GitHub; a website is optional later. The structure borrows the linked documentation index approach from Droidspaces, the task-guide/reference/decision separation from Relate, and a dedicated installation page from BakaSU without copying their installation instructions.[5][6][7]

```text
SailfishOS-wayne/
|-- README.md
|-- CONTRIBUTING.md
|-- LICENSE
|-- docs/
|   |-- README.md
|   |-- methodology.md
|   |-- glossary.md
|   |-- device-selection.md
|   |-- install-guide.md
|   |-- kernel-audit.md
|   |-- hal-porting.md
|   |-- ci-build.md
|   |-- debugging.md
|   |-- testing.md
|   |-- rollback.md
|   |-- sources.md
|   |-- templates/
|   |   |-- device-porting-template.md
|   |   |-- kernel-audit-template.csv
|   |   |-- test-report-template.md
|   |   `-- release-checklist.md
|   |-- devices/
|   |   `-- xiaomi-wayne/
|   |       |-- README.md
|   |       |-- inventory.md
|   |       |-- compatibility.md
|   |       |-- partitions.md
|   |       |-- install.md
|   |       |-- restore.md
|   |       |-- kernel-audit.md
|   |       |-- bring-up.md
|   |       |-- known-issues.md
|   |       `-- evidence/
|   |           `-- README.md
|   |-- reference/
|   |   |-- kernel-symbol-map.md
|   |   |-- boot-and-storage.md
|   |   `-- artifact-contract.md
|   `-- decisions/
|       `-- 0001-porting-strategy.md
|-- manifests/
|   `-- README.md
|-- configs/
|   `-- README.md
|-- scripts/
|   |-- audit-kernel-config.py
|   `-- README.md
`-- .github/
    `-- workflows/
        `-- docs-check.yml
```

### 10.2 What each main page must answer

| File | Responsibility |
|---|---|
| `README.md` | One-screen introduction, honest wayne status, supported-device warning, links to Start Here/Install/Port/Debug. No untested flash commands. |
| `docs/README.md` | Documentation table of contents with separate reader tracks. |
| `docs/methodology.md` | This universal process, with a worked example and explicit boundaries. |
| `docs/glossary.md` | Short definitions and links back to explanations: kernel, rootfs, initrd, BSP, HAL, ABI, binder, cgroups, slots, RPM. |
| `docs/device-selection.md` | Feasibility checklist and safe discovery procedure. |
| `docs/install-guide.md` | Beginner entry page: choose exact codename/release, read limitations, then follow the validated per-device guide. Never a generic partition-writing recipe. |
| `docs/kernel-audit.md` | Reusable profiles, symbol categories, helper usage, source/default/resolved/runtime distinction. |
| `docs/hal-porting.md` | Android-base selection, manifest/tree dependencies, HAL RPMs, config overlays, middleware, and image integration. |
| `docs/ci-build.md` | Environment/runner requirements, measured storage, cleanup policy, cache keys, stages and artifact contracts. |
| `docs/debugging.md` | USB/initrd access, SSH, systemd/HAL logs, boot-stage decision table, pstore/ramoops. |
| `docs/testing.md` | Ordered tests, pass/fail definitions, regression policy, release confidence levels. |
| `docs/rollback.md` | Universal backup/restore principles and links to tested per-device restore pages. |
| `docs/devices/xiaomi-wayne/*` | Facts and instructions tied to the physical wayne, selected base, commits, and tested release. |
| `docs/reference/*` | Dense lookup tables and interface/artifact contracts, not step-by-step installation. |
| `docs/decisions/*` | Why a base, kernel, rootfs location, graphics path, or CI arrangement was chosen; rejected alternatives and consequences. |
| `docs/sources.md` | Original documentation links, retrieved/checked revision when available, scope and known age/redirect caveats. |

**Reader tracks:**

- **I want to understand:** glossary -> methodology -> wayne inventory/status.
- **I want to install:** install entry -> exact device/release limitations -> backup -> per-device install -> verification -> restore.
- **I want to port a new phone:** device selection -> fill template -> kernel audit -> HAL/image work -> CI -> bring-up -> release checklist.
- **I have a failure:** identify boot stage -> debugging -> device known issues -> evidence-backed issue report.

### 10.3 Use the same page contract everywhere

Start each task guide with:

```text
Purpose:
Applies to (device/base/release/commit):
Status: researched / source-audited / built / device-tested
Prerequisites and files required:
Where commands run:
Risk and backup/rollback:
Numbered steps:
Expected observable result:
If the result differs:
How this was verified:
References for this page:
```

An installation guide must name artifact filenames/checksums, supported firmware/base, required recovery, encryption/data-loss effects, exact destinations, first-boot checks, and rollback. A future device owner should never need to infer a destructive step from the universal methodology.

Keep large build images/log archives in suitable release/artifact storage rather than normal Git history. Keep only small redacted evidence and metadata in `evidence/`, with links to immutable build/release identifiers. Record whether a status was verified on hardware or only inferred from source.

---

## 11. Copyable `device-porting-template.md`

Copy the following into `docs/devices/VENDOR-CODENAME/README.md`, or keep it as a fill-in template under `docs/templates/`. Unfilled fields below are deliberate questions, **not inferred device facts**.

```markdown
# Device port: MANUFACTURER MODEL (CODENAME)

## Status and evidence
- Maintainer/contact:
- Last hardware-tested artifact/checksum:
- Source commit / pinned manifest:
- Current milestone: researched / source-audited / built / booted / hardware-tested
- Safe for daily use? Evidence and limitations:
- Source URLs for device facts:

## 1. Identity and Android baseline
- Marketing model and exact model number:
- Bootloader product and Android codename:
- SoC / CPU architecture / RAM / GPU:
- Android userspace ABIs and vendor library bitness:
- Known-working Android base, fingerprint and download/checksum:
- Vendor image and required firmware versions:
- Android hardware baseline and pre-existing faults:

## 2. Unlock, rescue, and restore
- Current bootloader lock state:
- Unlock documentation and data-loss warning:
- Hardware keys for bootloader/recovery:
- Validated recovery image/version/checksum:
- Private backup locations and verification:
- Stock restore package/version/checksum:
- Anti-rollback / verified-boot constraints:
- Tested restore procedure and test date/artifact:

## 3. Boot and storage map
- A-only / A/B / virtual A/B; evidence:
- Physical/dynamic partition layout:
- Boot/recovery/vendor_boot/init_boot presence and header versions:
- Table: partition name | exact block target | size | filesystem | slot | purpose
- Rootfs location and initrd lookup method:
- /data filesystem, free bytes/inodes, measured installation budget:
- Encryption and unlock implementation:
- Intended dual-boot strategy, or explicitly unsupported:
- OTA interaction and rollback route:

## 4. Compatibility contract and source manifest
- Chosen OS/release and userspace architecture:
- Strategy: Sailfish/hybris / UT/Halium / downstream native / mainline:
- Android/hybris/Halium base and pinned manifest:
- Device/common-device/vendor/common-vendor repositories + commits:
- Kernel repository, branch, commit, DT target:
- Actual defconfig, fragments, post-processing and toolchain:
- Vendor blob extraction source, checksums and redistribution terms:
- Firmware source, checksums and redistribution terms:
- Unsupported or deliberately excluded components:

## 5. Kernel audit
- Requirement profile/revision and checker revision:
- Table: category | requirement | target symbol | source location | explicit input | resolved value | module/image packaging | runtime evidence | decision
- Symbol aliases, obsolete names, missing backports:
- Required boot/HAL failures remaining:
- Optional Waydroid/LXC requirements and isolation model:
- Resolved .config and checker output links:
- Running kernel/config identity evidence:

## 6. HAL and rootfs integration
- Local manifest file and pinned export:
- Boot image/initrd and mountpoint-fixup changes:
- Android init/service and partition-mount adaptations:
- droid-hal/config/version package repositories and commits:
- Middleware/graphics/audio and permission configuration:
- Rootfs release/target, patterns/kickstart, package inventory:
- Installation image content/size checks:

## 7. Build and CI
- Host/runner image and measured resource requirements:
- SDK/toolchain versions or digests:
- Build commands and staged pipeline:
- Cleanup policy and disk-free gates:
- Cache keys, size caps and clean-build procedure:
- Artifacts transferred between stages:
- Build log, resolved config, checksums and workflow URLs:

## 8. Bring-up and feature matrix
| Feature | Result | Artifact | Test procedure | Log/evidence | Known issue |
|---|---|---|---|---|---|
| Recovery/restore | NOT_TESTED | | | | |
| Kernel/initrd USB shell | NOT_TESTED | | | | |
| Root switch and SSH | NOT_TESTED | | | | |
| HAL services/binder | NOT_TESTED | | | | |
| Display/touch/brightness | NOT_TESTED | | | | |
| Wi-Fi/USB networking | NOT_TESTED | | | | |
| Audio/microphones/headset | NOT_TESTED | | | | |
| Charging/thermals/suspend | NOT_TESTED | | | | |
| Modem/data/calls/SMS | NOT_TESTED | | | | |
| Bluetooth/sensors/GNSS | NOT_TESTED | | | | |
| Cameras/photo/video | NOT_TESTED | | | | |
| Optional Waydroid/LXC | NOT_TESTED | | | | |
| Update and rollback | NOT_TESTED | | | | |

## 9. Debugging and crash capture
- Early USB address/port discovery and boot-state indicators:
- SSH setup and service names:
- Journal persistence/limits and HAL logcat procedure:
- pstore/ramoops config, reservation, backend and warm-reset test:
- Recovery kernel versus installed kernel distinction:
- Reproducible open issues with one-change retest records:

## 10. Installation and release
- Tested install guide link and exact compatible artifacts:
- Tested restore guide link:
- Data-loss/encryption/security warnings:
- Known limitations and untested functions:
- Redistribution/license audit:
- Release acceptance checklist and reviewer:

## Decisions and sources
- Decision records:
- Numbered source links for externally sourced claims:
```

### 11.1 Recommended release acceptance checklist

- [ ] Every install command is scoped to a verified device, partition map, and release.
- [ ] Source manifests, submodules, compiler identity, and kernel config are reproducible.
- [ ] Kernel audit/checker errors are fixed or explicitly release-blocking.
- [ ] Package/image contents match the intended build, not merely a green CI status.
- [ ] Checksums and file sizes correspond to published artifacts.
- [ ] A real phone booted those exact artifacts; shell/kernel identity was recorded.
- [ ] The hardware matrix distinguishes working, partial, broken, untested, and unsupported.
- [ ] Recovery and rollback were tested, with the result linked to the release.
- [ ] Data-loss, encryption, telephony, thermal, and update limitations are prominent.
- [ ] Public logs are redacted; redistributed packages/blobs are legally permitted.
- [ ] A beginner can follow the install page without reading build internals.
- [ ] A future porter can fill the template without treating wayne-specific facts as universal.

---

## 12. What this methodology establishes, and what remains open

This document supplies a reusable process, an auditable symbol-discovery helper, staged build/bring-up gates, and a proposed documentation structure. The kernel version, candidate defconfig, source-level binderfs difference, and A-only caution have retrieved evidence. They do **not** establish a working wayne Sailfish adaptation.

The next real engineering evidence must come from the physical-device inventory and a pinned compatibility contract: Android base/blobs, actual recovery/storage/encryption state, final kernel config and checker report, and a boot image proven to reach an early shell. Keep optional Waydroid and dual boot behind that first reliable recovery-and-shell milestone.

**Source-reading caveats:** The HADK contains historical examples and dated disk figures; verify the selected release/base. Current kernel documentation may describe interfaces absent from older vendor trees. During research, the postmarketOS porting/FAQ URLs redirected to Nura-branded pages; the sources below preserve the retrieved destinations. Use those pages for the documented pmbootstrap/downstream/mainline distinction, and verify the active project's release-specific instructions before building. Repository branches are mutable; pin commits when turning this methodology into an actual audit or release.

## Sources

[1] https://docs.sailfishos.org/Tools/Hardware_Adaptation_Development_Kit
[2] https://hadk.sailfishos.org/android
[3] https://hadk.sailfishos.org/droid-hal
[4] https://docs.ubports.com/en/latest/porting/introduction/Intro.html
[5] https://github.com/ravindu644/droidspaces-oss
[6] https://github.com/relatedb/relate/tree/main/docs
[7] https://bakasu.org/guide/install
[8] https://github.com/DevHamid/LKGeek_sdm660/tree/adios-wayne
[9] https://wiki.lineageos.org/devices/wayne
[10] https://docs.sailfishos.org/Develop/HADK
[11] https://hadk.sailfishos.org
[12] https://docs.waydro.id/debugging/getting-essential-information
[13] https://docs.kernel.org/admin-guide/binderfs.html
[14] https://docs.kernel.org/admin-guide/ramoops.html
[15] https://hadk.sailfishos.org/overview
[16] https://hadk.sailfishos.org/getting-in
[17] https://source.android.com/docs/core/ota/ab
[18] https://wiki.nura.eco/wiki/Porting_to_a_new_device
[19] https://linuxcontainers.org/lxc/manpages/man7/lxc.7.html
[20] https://docs.github.com/en/actions/reference/runners/github-hosted-runners
[21] https://docs.github.com/en/actions/reference/workflows-and-actions/dependency-caching
[22] https://github.com/TrebleDroid/treble_experimentations/wiki/Xiaomi-Mi-6X
[23] https://docs.ubports.com/en/latest/porting/build_and_boot/index.html
[24] https://docs.kernel.org/kbuild/kconfig.html
[25] https://raw.githubusercontent.com/DevHamid/LKGeek_sdm660/adios-wayne/Makefile
[26] https://raw.githubusercontent.com/DevHamid/LKGeek_sdm660/adios-wayne/arch/arm64/configs/vendor/wayne-oss-perf_defconfig
[27] https://raw.githubusercontent.com/DevHamid/LKGeek_sdm660/adios-wayne/drivers/android/Kconfig
[28] https://raw.githubusercontent.com/torvalds/linux/v4.19/drivers/android/Kconfig
[29] https://raw.githubusercontent.com/torvalds/linux/v4.19/drivers/dma-buf/Kconfig
[30] https://nura.eco/faq
[31] https://raw.githubusercontent.com/torvalds/linux/v4.19/init/Kconfig
[32] https://raw.githubusercontent.com/torvalds/linux/v4.19/net/ipv4/netfilter/Kconfig
[33] https://raw.githubusercontent.com/mer-hybris/mer-kernel-check/master/mer_verify_kernel_config
[34] https://hadk.sailfishos.org/mic
[35] https://docs.sailfishos.org/Tools/Platform_SDK/Installation
[36] https://docs.kernel.org/admin-guide/cgroup-v2.html
[37] https://raw.githubusercontent.com/torvalds/linux/v4.19/mm/Kconfig
[38] https://raw.githubusercontent.com/torvalds/linux/v4.19/drivers/staging/android/Kconfig
[39] https://source.android.com/docs/core/architecture/bootloader/boot-image-header
[40] https://source.android.com/docs/core/architecture/partitions/generic-boot
