# Waydroid on SailfishOS — wayne (SDM660 / Adreno 512)

*Research compiled directly by Dev (delegation provider was down). Every claim carries a URL.
Uncertainty is marked. Last checked 2026-12-06.*

## 1. Latest Waydroid version
- **Latest stable = Waydroid 1.6.3**, tagged 28 May 2026 (`aleasto`). [github.com/waydroid/waydroid/releases](https://github.com/waydroid/waydroid/releases)
- 1.6.x timeline: 1.6.0 (Nov 2025, Android notifications to Linux desktop), 1.6.2 (Feb 2026), **1.6.3 (May 2026, required by newest Android-16 community images)**. [waydroid.org/guides/is-waydroid-still-maintained](https://waydroid.org/guides/is-waydroid-still-maintained/)
- 1.6.3 changelog notes: `aidl5` for API 35+, `aidl6` for API 36+, GPU driver map changes. [debian/changelog](https://github.com/waydroid/waydroid/blob/c78a305a/debian/changelog)

## 2. How Waydroid integrates with SailfishOS specifically
- Waydroid runs a **full Android system in an LXC container** using Linux namespaces (user, pid, uts, net, mount, ipc); the Android side gets direct hardware access. [SailfishOS:Chum waydroid pkg](https://sailfishos-chum.github.io/pkgs/waydroid/)
- On Sailfish it is **packaged via SailfishOS:Chum** (community repo, SFOS 5.1): package `waydroid` v1.4.3+git3, plus helper packages **`waydroid-runner`** and **`waydroid-gbinder-config-mainline`**. [Chum](https://sailfishos-chum.github.io/pkgs/waydroid/) · [sailfishos-open/waydroid](https://github.com/sailfishos-open/waydroid) · [waydroid-runner](https://github.com/sailfishos-open/waydroid-runner)
- Setup steps on Sailfish (community-documented): install `waydroid-runner` + `waydroid-gbinder-config-mainline`, `devel-su`, `waydroid init`, **stop/disable `dnsmasq`** (conflicts with waydroid0 bridge), edit gbinder config (aidl2→aidl3), reboot. [dontbeevil wiki NewUserTips](https://github-wiki-see.page/m/sailfish-on-dontbeevil/documentation/wiki/NewUserTips)
- Networking = `waydroid0` bridge via veth + NAT/MASQUERADE. **wayne's kernel already has veth, bridge, NF_NAT, MASQUERADE ON** (kernel audit) → this prerequisite is satisfied.
- **Jolla's own Android App Support** is also an LXC container running AOSP (F-Droid/microG for apps). Waydroid is the open alternative; **main difference: Waydroid cannot open multiple windows on SailfishOS** (single-window only, due to the Sailfish Wayland compositor). [sailfishos.wiki android-appsupport](https://sailfishos.wiki/books/android-appsupport/page/android-layers-in-sailfish-os/export/html) · [forum: WayDroid on SFOS p12](https://forum.sailfishos.org/t/waydroid-on-sfos/7442?page=12)

## 3. GPU acceleration on Adreno 512 (wayne)
- **wayne's GPU is Adreno 512 (a6xx gen1).** `Adreno 512` is explicitly listed in Mesa's `freedreno_devices.py` (`GPUId(510), GPUId(512)`). [freedreno_devices.py](https://github.com/lfdevs/mesa-for-android-container/blob/turnip-main/src/freedreno/common/freedreno_devices.py) · [a6xx gen1 table incl. 615/616/618/619](https://github.com/yassinsolim/cod4-recomp/blob/main/docs/drafts/older-hardware.md)
- **The acceleration path is freedreno/turnip with the KGSL backend — NOT DRM_MSM.** This is the crucial match: wayne's kernel uses the legacy **fbdev+KGSL** stack (`CONFIG_QCOM_KGSL`), which is exactly what the KGSL backend needs. The KGSL backend was merged into Mesa freedreno ([MR !21570](https://gitlab.freedesktop.org/mesa/mesa/-/merge_requests/21570)); Freedreno covers "Adreno 2xx-6xx" GLES/GL, Turnip covers Vulkan on a6xx. [docs.mesa3d.org/drivers/freedreno](https://docs.mesa3d.org/drivers/freedreno.html)
- Build config used for KGSL: `-Dplatforms=android -Dvulkan-drivers=freedreno -Dfreedreno-kmds=kgsl`; force it at runtime with `mesa.loader.driver.override=kgsl` (or `MESA_LOADER_DRIVER_OVERRIDE=kgsl`). [MR !21570](https://gitlab.freedesktop.org/mesa/mesa/-/merge_requests/21570)
- Community Mesa builds exist specifically for **Adreno HW accel in Android containers** (PROOT/chroot/LXC): [lfdevs/mesa-for-android-container](https://github.com/lfdevs/mesa-for-android-container/blob/adreno-main/.github/README.md) (credits Lucas Fryzek, KGSL backend author).
- ⚠️ **Uncertainty / the real work:** Waydroid's *default* gfx backend is gbm/hwcomposer against a DRM/GBM device. On a legacy fbdev+KGSL device there is **no DRM render node**, so HW-accelerated Waydroid requires either (a) the freedreno-KGSL Mesa inside the container + a compatible gralloc/hwcomposer from the hybris side, or (b) falling back to **swiftshader** (software). Getting (a) working is the single biggest Waydroid-on-wayne engineering task and is NOT guaranteed by kernel support alone. Treat as unverified for wayne specifically.

## 4. Binder / binderfs / memfd on the 4.19 kernel
- Waydroid/Android 11+ userspace needs binder + memfd. wayne's 4.19 audit: **binder, ashmem, memfd_create, cgroups pids/cpuacct, namespaces, veth, NF_NAT all ON.**
- binderfs is a *newer* interface (5.x); a 4.19 kernel uses the **legacy binder mounts** (`/dev/binder`, `/dev/hwbinder`, `/dev/vndbinder`). Waydroid images that require binderfs would need it enabled; mainline images generally work with legacy binder + correct gbinder protocol version. ⚠️ **Verify at bring-up:** which Waydroid image channel (MAINLINE vs HALIUM_13) and whether it needs binderfs.
- Image channels available for arm64: **MAINLINE** (~69–77 MB vendor) and **HALIUM_13** (~20 MB). [SourceForge waydroid_arm64_only](https://sourceforge.net/projects/waydroid/files/images/vendor/waydroid_arm64_only/) — HALIUM_13 is the Halium-hybris-oriented channel.

## 5. Known pitfalls (Sailfish-specific)
- **Single-window only** on Sailfish (Wayland compositor limitation). [forum](https://forum.sailfishos.org/t/waydroid-on-sfos/7442?page=12)
- **dnsmasq conflict** — must be stopped/disabled for waydroid0 networking. [wiki](https://github-wiki-see.page/m/sailfish-on-dontbeevil/documentation/wiki/NewUserTips)
- **gbinder protocol version** (aidl2 vs aidl3) must match the image. [wiki](https://github-wiki-see.page/m/sailfish-on-dontbeevil/documentation/wiki/NewUserTips)
- **Memory pressure** — Waydroid is a full Android in a container; many apps at once slows the phone. [forum](https://forum.sailfishos.org/t/waydroid-on-sfos/7442?page=12)
- **Hardware-specific breakage:** works on some devices (Pro1), not others (XA2) with identical steps → expect wayne-specific debugging. [forum](https://forum.sailfishos.org/t/waydroid-on-sfos/7442?page=12)

## Bottom line for wayne
1. **Waydroid 1.6.3** is the target; on Sailfish the practical install is via **SailfishOS:Chum** (`waydroid-runner` + `waydroid-gbinder-config-mainline`), which currently packages 1.4.3 for SFOS 5.1 — may need building newer.
2. **Networking kernel prereqs are already met** (veth/bridge/NAT ON).
3. **The GPU is the hard part**: Adreno 512 + KGSL backend is the *correct and viable* path (freedreno lists GPUId 512), but wiring it into Waydroid on a fbdev+KGSL (non-DRM) device is real, unverified engineering — likely the last milestone, after native screen/touch work.
4. **binder legacy mounts vs binderfs** must be confirmed against the chosen image channel at bring-up.


---

## 6. Source-checked feasibility addendum — 2026-12-06

**This addendum supersedes the GPU and binder conclusions in sections 3–4 and the earlier bottom line; those sections are retained as historical research, not installation instructions.** In particular, Adreno 512 is **A5xx**, the cited Gallium/KGSL merge request was **not merged**, and this wayne kernel **already has binderfs**.[22][44][18]

**Scope and provenance:** research only; no local hardware/kernel builds, kernel/config/CI changes, flashing, or handset runtime tests. Repository baseline inspected: `fd24f95ffc0f0814eafa524a111f8eb328dcddf8`. Its workflow selects `DevHamid/LKGeek_sdm660`, branch `adios-wayne`, and `vendor/wayne-oss-perf_defconfig`.[47]
The kernel branch resolved during retrieval to `f6721685969a5ee5210ff8630821d9441a6e5be0`; its Makefile reports **4.19.325**, and the kernel citations below pin that source revision.[11][43]
Source-confirmed capability is distinguished below from a proposed integration or an acceptance test.

### 6.1 Latest tools are not the same as a qualified Android image

The upstream latest-release API returned **Waydroid 1.6.3**, published **May 28, 2026**, when checked on December 6, 2026; its release notes describe *initial* Android 16 image support, not qualification of Android 16 on wayne's downstream kernel.[9]
Upstream's 1.6.0 packager notice requires **gbinder-python 1.3.0 or newer**, so updating only an old Sailfish Waydroid package is not a complete upgrade.[45]
Pin the host packages/bindings, container system/vendor images, Android API, selected HALIUM/MAINLINE backend, and image hashes together; choosing a HALIUM generation must follow the actual host BSP, not the GPU name.[23][24][34]

### 6.2 SDM660 graphics: Turnip is out; hardware GLES is a separate question

| Question | Source-confirmed answer | Consequence for this port |
|---|---|---|
| Which GPU/generation? | Qualcomm identifies Snapdragon 660's GPU as **Adreno 512**; Mesa places `GPUId(512)` in `A5xxGPUInfo`.[27][22] | It is **not A6xx**. Recipes whose requirement is Adreno 6xx or newer do not establish compatibility. |
| Turnip Vulkan? | Mesa explicitly excludes A5xx and earlier from Turnip's planned support.[1] | **No hardware Vulkan via Mesa Turnip on A512**, including Turnip's KGSL backend. |
| Freedreno GLES/OpenGL? | Freedreno is Mesa's Gallium GL/GLES driver for older Adreno generations, including A5xx; its device definitions include A512.[1][22] | The GPU is not intrinsically limited to software GLES. A supported kernel interface and working buffer-presentation path are still required. |
| Upstream Gallium on this downstream KGSL kernel? | Mesa's current `meson.options` explicitly says the freedreno Gallium driver does **not** support KGSL and recommends Zink with Turnip for KGSL systems.[21] | This recommendation cannot rescue A512: Zink over **Turnip** still needs a Turnip-supported GPU. Merely enabling `freedreno-kmds=kgsl` does not provide upstream A512 Gallium/KGSL. |
| Does libhybris fill that gap automatically? | Libhybris loads Android/Bionic driver libraries into non-Android Linux processes; Sailfish's native graphics chain uses the Android composer/HAL adaptation.[40][31] | It is **not** an implementation of the missing Gallium/KGSL backend. Native accelerated Sailfish graphics do not prove acceleration inside Waydroid. |

**Important precision about “Vulkan is out”:** that conclusion applies to the **Mesa/Turnip route**, not to the silicon's entire API capability. Qualcomm's own product brief advertises Vulkan for Adreno 512.[27]
This research did not qualify a proprietary Vulkan driver inside a current wayne Waydroid image; such support must not be inferred from the specification either.

**Correction to the earlier KGSL citation:** Mesa MR **!21570**, “WIP: freedreno/drm: Add KGSL backend for freedreno”, is **closed with `merged_at: null`** in the project's API.[44]
Its description discusses Gallium/EGL changes and Qualcomm gralloc/dmabuf handling, including an outstanding surface-alignment fault; it is experimental work, not proof that upstream Gallium supports this phone.[36]
The community Android-container Mesa fork is evidence of ongoing downstream work, but its retrieved tested-GPU table does not establish A512/wayne/Sailfish compatibility.[37]
A device ID appearing in a shared Mesa table is not an end-to-end acceleration test.[22][21]

**What can actually give Waydroid hardware GLES?** Three different engineering paths must not be conflated:

1. **Freedreno on a DRM/MSM Linux adaptation:** A512 is supported by the GL/GLES driver, so a correctly integrated DRM/MSM render device and compatible Wayland buffer allocation/import could support accelerated Waydroid.[1][21][22]
This is a *conditional architecture*, not a result on this phone. The inspected wayne configuration instead enables `QCOM_KGSL`, and the Sailfish build checker requires `FB_MSM_MDSS` and `QCOM_KGSL`; replacing that graphics adaptation is a separate port, not a package switch.[18][46]
2. **Keep Sailfish/libhybris and use compatible Qualcomm Android GLES blobs through the HALIUM path:** this avoids depending on Turnip or on upstream Gallium/KGSL.[34][40]
A community implementation demonstrates the mechanism on **Xperia 10 IV / Adreno 619 / Waydroid 1.4.3**, using host EGL/GLES/mapper libraries, host allocator access through `/dev/host_hwbinder`, and Waydroid's composer presenting buffers to Lipstick through `android_wlegl`.[34]
That is useful integration evidence, **not an A512 or 1.6.3 test**.[34]
For wayne, the candidate must prove the selected vendor libraries load in the container, mapper/gralloc interfaces match, KGSL/ION device permissions are correct, and buffer handles/fences survive presentation. Those are acceptance targets, not accomplished findings.
3. **Experimental A5xx Gallium/KGSL plus compatible presentation glue:** potentially researchable, but neither the unmerged MR nor the examined fork establishes a working wayne implementation.[36][37][44]
Thus “freedreno + libhybris may be possible” is a hypothesis requiring an actual compatible Gallium kernel backend and buffer bridge, **not a currently verified recipe**.[21][40]

**Practical answer:** hardware GLES is *not ruled out by A5xx*, and Waydroid is *not inevitably software-only forever*. However, **there is no demonstrated hardware-GLES configuration for this exact wayne + downstream 4.19 + Sailfish + current Waydroid tuple in the inspected evidence**. On the existing base, the host-blob/HALIUM route is the more directly evidenced candidate; stock upstream Freedreno/Turnip packages alone do not solve it.[21][34][44]

For the first container/UI experiment, upstream documents this **software-rendering** configuration under `[properties]` in `/var/lib/waydroid/waydroid.cfg`, followed by `waydroid upgrade -o` to regenerate the configuration; these instructions were read, **not executed** here.[4]

```ini
ro.hardware.gralloc=default
ro.hardware.egl=swiftshader
```

**SwiftShader and llvmpipe are not hardware acceleration.** Mesa describes llvmpipe as a software rasterizer; the Sailfish community example uses a MAINLINE/Mesa llvmpipe fallback, whereas the upstream documented override above selects SwiftShader.[30][34][4]
Which fallback works depends on the actual image and compositor/buffer path. Software rendering can decouple Android boot/app testing from GPU work, but it does **not** remove the need for working Wayland presentation, input, audio and container integration. No wayne measurements of scrolling, app latency, CPU usage, heat or battery were produced by this research; no daily-use performance claim follows from a successful software-rendered launcher.

### 6.3 Binder/binderfs: a 4.19 backport is needed in principle, but already present here

**Upstream versus this tree:** upstream Linux **v4.19** lacks `ANDROID_BINDERFS`, while **v5.0** includes it.[32][33]
A plain upstream 4.19 tree therefore needs a binderfs backport *if binderfs is the chosen device-allocation mechanism*. But Waydroid's documented fundamental requirement is **binder plus either ashmem or memfd**; binderfs is not universally mandatory when suitable independent static binder devices already exist.[3][23]

For the actual kernel selected by this repository, source inspection found:

- `drivers/android/Kconfig` defines `ANDROID_BINDER_IPC`, `ANDROID_BINDERFS` and `ANDROID_BINDER_DEVICES`; the device-list default is `binder,hwbinder,vndbinder`, and its help explicitly describes a separate context manager per binder device.[15]
- `drivers/android/Makefile` wires `CONFIG_ANDROID_BINDERFS` to `binderfs.o`; `binderfs.c` implements the binder filesystem and `BINDER_CTL_ADD` device allocation.[16][17]
- `vendor/wayne-oss-perf_defconfig` explicitly sets **`CONFIG_ANDROID_BINDER_IPC=y` and `CONFIG_ANDROID_BINDERFS=y`**, as well as `CONFIG_ASHMEM=y`.[18]
The Sailfish image checker additionally requires binder IPC, binderfs, ashmem and `MEMFD_CREATE` in the resolved build configuration.[46]

**Finding: no new binderfs backport is needed for the inspected `adios-wayne` revision. It is already present and selected.** This is source/config-recipe confirmation, not proof that a particular flashed kernel exposes it or that the newest Android userspace boots.[15][17][18]

**Device nodes are not “binder mounts”.** Binderfs is the filesystem; `binder`, `hwbinder` and `vndbinder` are character devices representing separate binder contexts.[5][15]
In this backport specifically, `binderfs_fill_super()` creates `binder-control` **and pre-populates the configured `binder_devices_param` names**; do not assume every fresh mount contains only `binder-control` just because the generic documentation says so.[17][5]
With binderfs enabled, this tree's `binder_init()` skips the ordinary legacy misc-device creation branch, so `/dev/binder` availability depends on the boot-time mount/exposure policy, not only the defconfig.[20]

**Host/container separation is required.** Sailfish's Android hardware-adaptation services need their host contexts; Waydroid's Android service managers need an independent triplet.[10][15]
This kernel rejects a second context manager on an already-owned device with `-EBUSY`.[20]
A new symlink, bind mount, PID namespace or renamed node referring to the **same underlying binder device** does not create another context; a separately allocated device does.[5][17][20]

The Sailfish packaging's documented container names are **`puddlejumper`, `vndpuddlejumper`, `hwpuddlejumper`**; upstream also recognizes `anbox-binder`, `anbox-vndbinder`, `anbox-hwbinder`.[10][23]
For this binderfs-enabled tree, allocate a dedicated triplet through `binder-control` (or use a genuinely independent binderfs instance), expose the intended host paths, and configure Waydroid and its host gbinder clients consistently. This is a proposed runtime setup, not a kernel edit performed by this audit. Waydroid's LXC helper maps the selected nodes to container **`/dev/binder`, `/dev/vndbinder`, `/dev/hwbinder`**, respectively; a HALIUM setup separately exposes the host's **`/dev/hwbinder` as `/dev/host_hwbinder`** for the deliberate HAL bridge.[24]
That bridge is not permission to reuse host hwbinder as the container's own service-manager context.

**Automatic discovery is a real trap:** in 1.6.3, the MAINLINE helper accepts ordinary host binder names and its loop can select them even when prefixed names also exist; the non-MAINLINE branch excludes those ordinary names.[23]
Verify the *generated* `waydroid.cfg` and `config_nodes` mappings after initialization/upgrades, not just the existence of extra device files. On a device with binder IPC built in, trying to load a second `binder_linux` module is not a substitute for allocating independent contexts.[18][23]

### 6.4 Sailfish integration is real, but not generic desktop compatibility

The **official Waydroid installation page explicitly includes “Sailfish OS”** and links to `sailfishos-open/waydroid`; it also documents mainstream GNU/Linux distributions and mobile hosts such as postmarketOS, Droidian and Ubuntu Touch.[26]
Thus “Waydroid only supports plain GNU/Linux and not Sailfish” is inaccurate. Equally, a link to community Sailfish packaging is **not certification of every libhybris device, newest Android image, or wayne**.[26][10]

The packaging recommends full UI, provides `waydroid-settings` and `waydroid-runner`, and distinguishes **`waydroid-gbinder-config-hybris` from `...-mainline`**.[10]
For wayne's libhybris base, use the hybris integration as the starting point; do not blindly copy the earlier mainline-device recipe. The README records direct-Lipstick UI reopening trouble and additional overhead from the runner's nested Wayland compositor; this supports testing full UI first, not a universal claim that all Sailfish multi-window configurations are impossible.[10]

Libhybris supplies the host's Android HAL compatibility layer, **not an Android application framework**; Waydroid is a second Android environment alongside that adaptation.[40][31]
Keep Lipstick in charge of the physical display and keep Waydroid's composer as a Wayland client. The upstream LXC integration and community HALIUM example support that split; the wayne buffer/ABI path remains to be qualified.[24][34]

### 6.5 Concrete prerequisites and go/no-go gates

These are recommended acceptance gates, **not results of handset testing**:

1. **Finish and recoverably boot the Sailfish base first.** Demonstrate rootfs → systemd → authenticated management, working native display/touch and matching Android HALs, with rollback. The inspected CI workflow describes a kernel plus small initramfs, not a complete Sailfish rootfs.[47]
Use the broader [daily-driver assessment](research-daily-driver.md) for native phone/power acceptance; do not treat a built boot image as that evidence.
2. **Package a coherent current Waydroid stack.** Start from the documented Sailfish packaging, update/verify the 1.6.3 tools and required gbinder-python dependency, and pin one compatible ARM64 system/vendor/BSP tuple.[10][9][45]
A HALIUM image label by itself does not validate wayne's vendor ABI.[34]
3. **Qualify kernel/container primitives and binder isolation at runtime.** Confirm the running kernel's binderfs mount and independent contexts, actual LXC device mappings, namespace/cgroup/controller availability, filesystems/security policy and shared memory. Upstream requires binder plus ashmem or memfd, while this build checker deliberately requires both shared-memory facilities; the selected Android image still needs boot and memory-pressure tests.[3][46]
This tree's `MEMFD_CREATE` defaults from `TMPFS || HUGETLBFS`; absence from a minimal defconfig is not proof it is disabled.[42]
Also resolve the **`ANDROID_SIMPLE_LMK` dependency on `!PSI`** against the chosen image's lmkd behavior: upstream troubleshooting recommends PSI for a service-manager-death symptom, but adding `psi=1` cannot enable code not compiled into the kernel.[15][48]
No memory-management configuration is changed by this report.
4. **Make network/DNS and presentation actually work.** Check veth/bridge, forwarding/NAT, DHCP/DNS, host firewall/ConnMan coexistence, Wayland socket access, input and audio. Sailfish's README calls out **`CONFIG_VETH` and `CONFIG_NETFILTER_XT_TARGET_CHECKSUM`**; upstream 1.6.3 defaults to an iptables path and emits a `CHECKSUM` rule, so nftables options alone do not prove the default networking script can finish.[10][41]
Where dnsmasq collides, the packaging documents either disabling the conflicting instance **or** constraining it with `bind-interfaces`; do not blindly disable needed host DNS.[10]
5. **Prove rendering, then measure usability.** First establish an explicitly identified software-rendered UI if necessary; next attempt the compatible Qualcomm-blob/HALIUM GLES path, or a separately scoped Mesa/kernel-backend project.[4][34][21]
Record the Android EGL renderer and SurfaceFlinger/logcat evidence, distinguishing Adreno/Freedreno from SwiftShader/llvmpipe; test frame delivery/fences, app launches, reopen/stop/start, audio and resume. Measure actual required apps, notifications, memory pressure, temperatures and unplugged idle/active drain with Waydroid stopped versus running. Prefer on-demand sessions until the measurements justify background operation. These are proposed tests, not invented FPS/RAM/battery estimates.

**Verdict — conditional research GO; daily-driver promise NO.** A software-rendered Waydroid proof of concept on a completed Sailfish wayne adaptation is a realistic engineering target because upstream provides a software fallback and community Sailfish integration exists.[4][10]
It is **not yet evidence of usable daily-driver Android apps**: host readiness, current-image/kernel compatibility, binder separation, presentation and measured performance remain gates. Software-only use might suffice for selected light/on-demand apps, but must earn that conclusion on the handset. For sustained practical use, hardware GLES is the stronger candidate to qualify through a compatible Qualcomm/HALIUM bridge; **Turnip cannot supply A512 Vulkan, upstream Gallium/KGSL is not the missing automatic solution, and binderfs is already present rather than an outstanding backport**.[1][21][34]
No source inspected establishes a tested current-wayne combination, and this research performed no device tests.

## Sources

[1] https://docs.mesa3d.org/drivers/freedreno.html
[3] https://docs.waydro.id/debugging/getting-essential-information
[4] https://docs.waydro.id/faq/get-waydroid-to-work-through-a-vm
[5] https://docs.kernel.org/admin-guide/binderfs.html
[9] https://api.github.com/repos/waydroid/waydroid/releases/latest
[10] https://raw.githubusercontent.com/sailfishos-open/waydroid/master/README.md
[11] https://api.github.com/repos/DevHamid/LKGeek_sdm660/commits/adios-wayne
[15] https://raw.githubusercontent.com/DevHamid/LKGeek_sdm660/f6721685969a5ee5210ff8630821d9441a6e5be0/drivers/android/Kconfig
[16] https://raw.githubusercontent.com/DevHamid/LKGeek_sdm660/f6721685969a5ee5210ff8630821d9441a6e5be0/drivers/android/Makefile
[17] https://raw.githubusercontent.com/DevHamid/LKGeek_sdm660/f6721685969a5ee5210ff8630821d9441a6e5be0/drivers/android/binderfs.c
[18] https://raw.githubusercontent.com/DevHamid/LKGeek_sdm660/f6721685969a5ee5210ff8630821d9441a6e5be0/arch/arm64/configs/vendor/wayne-oss-perf_defconfig
[20] https://raw.githubusercontent.com/DevHamid/LKGeek_sdm660/f6721685969a5ee5210ff8630821d9441a6e5be0/drivers/android/binder.c
[21] https://gitlab.freedesktop.org/mesa/mesa/-/raw/main/meson.options
[22] https://gitlab.freedesktop.org/mesa/mesa/-/raw/main/src/freedreno/common/freedreno_devices.py
[23] https://raw.githubusercontent.com/waydroid/waydroid/1.6.3/tools/helpers/drivers.py
[24] https://raw.githubusercontent.com/waydroid/waydroid/1.6.3/tools/helpers/lxc.py
[26] https://docs.waydro.id/usage/install-on-desktops.md
[27] https://www.qualcomm.com/content/dam/qcomm-martech/dm-assets/documents/snapdragon_product_brief_660_1.pdf
[30] https://docs.mesa3d.org/drivers/llvmpipe.html
[31] https://docs.sailfishos.org/Reference/Architecture
[32] https://raw.githubusercontent.com/torvalds/linux/v4.19/drivers/android/Kconfig
[33] https://raw.githubusercontent.com/torvalds/linux/v5.0/drivers/android/Kconfig
[34] https://raw.githubusercontent.com/smatkovi/sfos-waydroid-hybris/main/README.md
[36] https://gitlab.freedesktop.org/mesa/mesa/-/merge_requests/21570
[37] https://raw.githubusercontent.com/lfdevs/mesa-for-android-container/adreno-main/.github/README.md
[40] https://raw.githubusercontent.com/libhybris/libhybris/master/README.md
[41] https://raw.githubusercontent.com/waydroid/waydroid/1.6.3/data/scripts/waydroid-net.sh
[42] https://raw.githubusercontent.com/DevHamid/LKGeek_sdm660/f6721685969a5ee5210ff8630821d9441a6e5be0/fs/Kconfig
[43] https://raw.githubusercontent.com/DevHamid/LKGeek_sdm660/f6721685969a5ee5210ff8630821d9441a6e5be0/Makefile
[44] https://gitlab.freedesktop.org/api/v4/projects/mesa%2Fmesa/merge_requests/21570
[45] https://api.github.com/repos/waydroid/waydroid/releases/tags/1.6.0
[46] https://raw.githubusercontent.com/DevHamid/SailfishOS-wayne/fd24f95ffc0f0814eafa524a111f8eb328dcddf8/.github/scripts/sfos_image.py
[47] https://raw.githubusercontent.com/DevHamid/SailfishOS-wayne/fd24f95ffc0f0814eafa524a111f8eb328dcddf8/.github/workflows/sfos-build.yml
[48] https://docs.waydro.id/debugging/troubleshooting.md