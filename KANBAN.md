# Kanban — SailfishOS + Waydroid → Xiaomi Mi 6X (wayne)

**Status date:** 2026-12-06 (evening) · **Repo:** DevHamid/SailfishOS-wayne
**Finish line:** daily-driver SailfishOS (latest) + Waydroid (latest), native pocket modem, no bugs.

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
- **Camera drivers still GATED** (boot-only compile workaround) — must be restored + qualified before camera works. Same class as the IPA work (config re-enable + trace fix + audio `avtimer-legacy` coupling).
- **Nothing device-boot-tested** — no `fastboot boot` has been run yet.

## 📋 NEXT — ordered by the research report's P0 list
1. **Safe first boot test** — `fastboot boot boot.img` (RAM-only, **no partition write**; normal reboot returns to Android). Answers "does the kernel + initramfs even start?" with zero brick risk. **Needs the phone connected to the PC.**
2. **Restore camera ISP drivers properly** — un-gate, fix clang defects (trace-include via `ccflags-y`, same-dir angled includes), handle the audio `avtimer-legacy` → `msm_isp_set_avtimer_fptr` link coupling. (P0 — camera is a HADK checklist item.)
3. **Sailfish rootfs + droid-hal reaching systemd** — the #1 P0 blocker. Build a provenance-locked rootfs that boots to a managed shell (USB/Wi-Fi auth) with rollback; prove initramfs → `/data/.stowaways/sailfishos` → systemd handoff. **Headless is OK first** — display is milestone #2, not a prerequisite for diagnostics.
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

---
*Updated 2026-12-06 evening after the first flashable boot image + IPA datapath restoration.*
