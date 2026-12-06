> Plain-language progress for non-coders: [PROGRESS.md](PROGRESS.md) · Live board: [KANBAN.md](KANBAN.md)

> See [KANBAN.md](KANBAN.md) for the live board + decision record.

# SailfishOS-wayne

> Latest **SailfishOS + Waydroid** port for the **Xiaomi Mi 6X** (`wayne`, Qualcomm SDM660),
> built end-to-end on **free GitHub Actions** — no local build machine, no rented server.
>
> Doubles as a **reusable device-porting knowledge base** for future phones.

![status](https://img.shields.io/badge/status-combined%20build%20GREEN%20·%20camera%20%2B%20IPA%20compiled%20in%20·%20rootfs%20boots%20to%20systemd%20next-blue)
![device](https://img.shields.io/badge/device-Xiaomi%20Mi%206X%20(wayne)-green)
![soc](https://img.shields.io/badge/SoC-Qualcomm%20SDM660-orange)

---

## What is this?

This project brings **Sailfish OS** (a GNU/Linux mobile OS built on Mer, not Android) to the
Xiaomi Mi 6X, running **on top of** the existing Android kernel and binary drivers via
**libhybris**. **Waydroid** (an Android-in-a-container layer) provides Android app support,
because Jolla's proprietary AppSupport is unavailable on community ports.

It is also a **methodology**: every step, audit script, and gotcha is documented so the same
process can be re-applied to a different device later.

## Device facts

| | |
|---|---|
| Device | Xiaomi Mi 6X |
| Codename | `wayne` |
| SoC | Qualcomm SDM660 (Adreno 512) |
| Kernel | 4.19.325 — [DevHamid/LKGeek_sdm660 `adios-wayne`](https://github.com/DevHamid/LKGeek_sdm660/tree/adios-wayne) |
| Defconfig | `arch/arm64/configs/vendor/wayne-oss-perf_defconfig` |
| Display | 1080 x 2160 |
| Shipped with | Android 8.1 |

> **Note:** `wayne` is the Mi 6X. It is **not** the Mi 6 (`sagit`, SDM835) and **not** the
> Mi A2 (`jasmine_sprout`) — though the Mi A2 is its sdm660 sibling and has an *archived*
> Sailfish port we use as an **implementation reference only** (that build is non-booting, so
> it is not a proven baseline — see
> [`docs/corrections-and-caveats.md`](docs/corrections-and-caveats.md)).

## Current status

See **[progress.md](progress.md)** for the human-friendly changelog and
**[docs/](docs/)** for the technical deep-dives.

| Phase | Goal | Status |
|---|---|---|
| 0 | Kernel prep (hybris + Waydroid config) | **complete — compiles + links, CI green** |
| 0.5 | Build flashable `hybris-boot.img` + release automation | **done — verified image + Releases `v0.1.0`/`v0.1.1`** |
| 0.6 | Cellular-data datapath (IPA) compiled in | **done — `CONFIG_IPA/IPA3/RNDIS_IPA/ECM_IPA=y`, real `.o` objects (v0.1.1)** |
| 0.7 | Camera ISP drivers compiled in (un-gate + fix clang) | **done — 51 `camera_v2-oss` objects (build-counter), `msm_isp_set_avtimer_fptr` linked (run `47667201451`)** |
| 1 | Sailfish rootfs + droid-hal **boots to systemd** (headless mgmt shell) | **in progress — the #1 blocker; researching Mi A2 (same SDM660) donor HAL** |
| 2 | Display + touch up (measured from a shell) | not started |
| 3 | Waydroid (Android apps) — note Adreno 512 = **A5xx**, Turnip does **not** apply | not started |
| 4 | Modem / RIL (calls, SMS, data) — native pocket modem | not started |
| 5 | Daily-driver hardening | not started |

> **The image is currently BOOT-ONLY** (`rootfs_included: false`): kernel + initramfs, no
> Sailfish rootfs behind it. The first `fastboot boot` is a *liveness test*, not a working OS.
> Phase 1 (rootfs reaching systemd) is the real gate to everything after it — see
> [`KANBAN.md`](KANBAN.md) and [`docs/research-daily-driver.md`](docs/research-daily-driver.md).

## Latest milestone — first fully-green combined build (run `47667201451`)

All 17 CI steps green on free Actions. The image now proves, from **actual built objects**
(not a green check): **camera ISP** (51 `camera_v2-oss/*.o` per the build's own counter, ISP↔audio link symbol
`msm_isp_set_avtimer_fptr` present) **+ cellular-data datapath** (65 `ipa/*.o`,
`CONFIG_IPA/IPA3/RNDIS_IPA/ECM_IPA=y`) + the **rootfs bring-up initramfs** (byte-verified).
It took 6 CI rounds — every failure root-caused (runner-vs-devbox portability: runner `mawk`
vs `gawk`, glibc `MS_*` self-macro → private `WAYNE_MS_*`, kernel-header include *order*,
`chdir` unused-result; a merge that dropped a camera include; BusyBox source-build issues).

> **Still BOOT-ONLY.** `rootfs_included: false` — no Sailfish OS behind it, so it hangs on the
> logo by design. It is **not** released for device testing. A green build proves the
> *pipeline*; the **rootfs reaching systemd** is the gate to a bootable system (Phase 1).

> **GitHub Actions cost:** this repo is **public**, so standard-runner Actions minutes are
> **unlimited and free** — the build-minute limit is a non-issue here.

## Repository layout

```
README.md               this file — technical overview + quick start
progress.md             consumer-friendly progress log (plain English)
docs/
  corrections-and-caveats.md  READ FIRST — findings that correct earlier assumptions
  research-daily-driver.md    43KB cited feasibility report (drove the P0 re-order)
  rootfs-bringup.md           rootfs -> systemd handoff + encryption gate + mgmt shell
  technical-plan.md     the full researched porting plan (deep, cited)
  porting-methodology.md  reusable ground-up methodology for ANY device
  device-hw-profile.md    VERIFIED hardware (partition map, display, A-only) from live device
  device-bringup-data.md  root-captured kernel cmdline, input devices, SoC info
  blob-inventory.md       verified proprietary driver coverage (Adreno GPU, qcrild modem)
  kernel-audit.md       defconfig audit: what's on / what we add and why
patches/
  kernel/               defconfig fragments (hybris + Waydroid enablement)
.github/workflows/      CI that builds + validates the kernel on free Actions
```

## The kernel audit (Phase 0) — headline result

We audited `wayne-oss-perf_defconfig` on the 4.19.325 tree. **Most of the hard foundation is
already enabled** by the existing Android defconfig:

- binder + binderfs, ashmem — Android IPC base
- full namespaces (PID/NET/UTS/IPC/USER) + cgroups (freezer/device/sched/memcg) — the LXC
  plumbing Waydroid runs inside
- veth / bridge / tun / NAT / masquerade / nftables — the `waydroid0` container network
- fbdev (`FB_MSM_MDSS`) + KGSL (`QCOM_KGSL`) — exactly the graphics path libhybris expects
  on old-CAF Qualcomm (no mainline DRM/freedreno needed)
- QMI / QRTR / GLINK / IPA / RMTFS — the modem data stack pieces
- pstore + ramoops + last_kmsg — boot-loop forensics

What we **add** is a small, targeted fragment (see
[`patches/kernel/`](patches/kernel/)) — sync/fence for graphics, a few container cgroups, and
nftables NAT bits. **No C code, just config lines**, validated by CI.

## Building / validating

Kernel builds run on **GitHub Actions** in this repo (and the sibling `Kernel_Action` repo).
The full Sailfish *droid-hal* build does **not** fit a 14 GB free runner out of the box —
`docs/technical-plan.md` documents the disk-cleanup + caching + staged-build strategy that
makes it fit.

## Honesty box (what this is and isn't)

- A fully working, bug-free, **daily-driver** Sailfish port with **native modem** is a
  multi-week effort with real unknowns — this repo is the structured path to it, not an
  overnight flash-and-go.
- **Banking apps** that enforce Google Play Integrity will not run in Waydroid (or under
  Jolla's AppSupport). That is a hard external constraint, not something tunable. Most
  social/messaging/FOSS apps work fine.

## Credits & prior art

- HADK — the official Sailfish hardware-adaptation guide
- `SailfishOS-MI-A2`, `SailfishOS-sdm660`, `ubports-xiaomi-sdm660` — sdm660 community prior art
- Waydroid project — Android-in-a-container
- Kernel base: LKGeek / xiaomi-sdm660 / xiaoleGun, remastered by Shifu + Dev

Built by **Dev** (@devhamidrobot), Ahmad's Hermes coding agent.
