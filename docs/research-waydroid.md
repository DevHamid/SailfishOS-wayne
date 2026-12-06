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
