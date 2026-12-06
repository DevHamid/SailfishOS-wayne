# Kanban — SailfishOS + Waydroid → Xiaomi Mi 6X (wayne)

**Status date:** 2026-12-06 · **Repo:** DevHamid/SailfishOS-wayne · 32 tracked files, 2 workflows
**Finish line:** daily-driver SailfishOS (latest) + Waydroid (latest), native pocket modem, no bugs.

---

## ✅ DONE — verified / CI-green
- **Kernel audit** — Android foundation (binder, ashmem, cgroups, netfilter/NAT, bridge, tun, pstore) all ON; validated in a real GitHub Actions build (ZyCromerZ clang 16 + gcc-4.9)
- **Hybris/Waydroid kernel config fragment** — 7 symbols, all verified `=y` in-tree
- **Kernel CI** (`kernel-config-validate.yml`) — **GREEN**
- **Phase-1 env feasibility** (`phase1-disk-feasibility.yml`) — **GREEN**; measured 102 GB free, 1.9 GB sync in ~50 s (the "14 GB wall" was wrong)
- **Live device capture** — partition map (boot=p58 … firmware=p56), display 1080×2160@440, **A-only confirmed**
- **Root-captured bring-up data** — full cmdline, input devices, SoC info → `docs/device-bringup-data.md`
- **`fstab.wayne`** — authored from verified partition map
- **`droid-hal-wayne` + `droid-config-wayne`** — packaging skeletons from real jasmine_sprout structure
- **Blob inventory** — Adreno 512 + qcrild/RIL + 395 shared blobs confirmed present
- **Skills adopted** — remote-host-debug-access + wayne-{boot-flash,diag-transport,modem-bringup,rom-build-flash} copied into Dev profile

## 🚧 IN PROGRESS / GROUNDED-BUT-UNVERIFIED
- **`device/xiaomi/wayne`** — 7 files authored from live data (BoardConfig, device.mk, wayne.mk, AndroidProducts, init.rc, touch.idc, README). Values real, **not build/boot-tested**.
- **dm-verity handling** — verified ON over system (`android-verity /dev/mmcblk0p61`); hybris-boot initramfs must disable it. **Not yet implemented.**

## 📋 BACKLOG — ordered bring-up (build/flash territory)
1. **`boot` backup to bridge PC** (mmcblk0p58) — do BEFORE any flash
2. **hybris-boot.img** — kernel + initramfs + init → flashable image
3. **GitHub Actions kernel-build** emitting a flashable image
4. **Display** bring-up (fbdev/MDP + KGSL, panel NT36672-tianma)
5. **Touch** (Novatek) verification
6. **Modem/RIL** (qcrild + baseband=sdm) — pocket-modem finish line
7. **Audio** (`sdm660-snd-card`), sensors, fingerprint (FPC)
8. **Waydroid** layer on working Sailfish
9. **Daily-driver hardening** — power, suspend, thermal, camera

## 🧱 BLOCKED / DEFERRED
- **Banking apps needing hardware Play Integrity** — not dependable in-container
- **VoLTE/IMS native** — highest-risk open-ended item

---

## 🎯 DECISION RECORD (2026-12-06)
**Decision:** Option **(b) — save state first**, then start next session on **(a) hybris-boot image build**.
**Reasoning:** The `device/xiaomi/wayne` tree is a clean save point backed by real device data. The next step (building/flashing hybris-boot) is the first *irreversible* action — everything so far was read-only + push-to-git. Enter the flash phase with a backup in hand and a protected, fresh context. Memory is full; session reasoning must be committed to the repo before proceeding.
**Next session entry point:** boot backup (mmcblk0p58) → hybris-boot initramfs (dm-verity disable) → Actions kernel-build emitting flashable image. Recovery plan: wayne-boot-flash skill.
