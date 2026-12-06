> Plain-language progress for non-coders: [PROGRESS.md](PROGRESS.md) · Live board: [KANBAN.md](KANBAN.md)

> See [KANBAN.md](KANBAN.md) for the live board + decision record.

# SailfishOS-wayne

> Latest **SailfishOS + Waydroid** port for the **Xiaomi Mi 6X** (`wayne`, Qualcomm SDM660),
> built end-to-end on **free GitHub Actions** — no local build machine, no rented server.
>
> Doubles as a **reusable device-porting knowledge base** for future phones.

![status](https://img.shields.io/badge/status-Phase%200%20done%20·%20boot--image%20CI%20in%20progress-blue)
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
| 0.5 | Build flashable `hybris-boot.img` (kernel + initramfs) on CI | **in progress — first image** |
| 1 | droid-hal boots to a shell | not started |
| 2 | Sailfish UI (Lipstick) up | not started |
| 3 | Waydroid (Android apps) | not started |
| 4 | Modem / RIL (calls, SMS, data) | not started |
| 5 | Daily-driver hardening | not started |

## Repository layout

```
README.md               this file — technical overview + quick start
progress.md             consumer-friendly progress log (plain English)
docs/
  corrections-and-caveats.md  READ FIRST — findings that correct earlier assumptions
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
