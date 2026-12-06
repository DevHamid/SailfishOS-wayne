# Xiaomi Mi 6X (wayne) — verified hardware profile

**Source:** live capture from the device over adb (serial `884402d`) on 2026-12-06, via the
Tailscale bridge PC. This is REAL data, not inferred. Commands used were read-only.

## Identity (verified)
| | |
|---|---|
| Device | `wayne` |
| Model | MI 6X |
| SoC | `sdm660` |
| Running kernel | `4.19.325-LKGeek-perf-devhamid` (matches our `adios-wayne` tree) |
| Android (current) | 15 (Pixel体验/miku build) — but we target the hybris-17.1/Android-10 base |
| adb serial | `884402d` |

## Display (verified)
| | |
|---|---|
| Resolution | **1080 x 2160** (`wm size`) |
| Density | **440** (`wm density`, `ro.sf.lcd_density`) |
| Aspect | 18:9 (2:1) |

> So `%define pixel_ratio 1.75` in `droid-config-wayne.spec` is a placeholder — recompute from
> 1080x2160@440 against the Sailfish base density before image build.

## Partition map (verified — `readlink /dev/block/bootdevice/by-name/*`)
| Partition | Block device | Role |
|---|---|---|
| `boot` | `/dev/block/mmcblk0p58` | kernel + ramdisk (hybris-boot target) |
| `recovery` | `/dev/block/mmcblk0p59` | recovery |
| `system` | `/dev/block/mmcblk0p61` | Android system |
| `vendor` | `/dev/block/mmcblk0p62` | Android vendor (holds hybris blobs) |
| `userdata` | `/dev/block/mmcblk0p64` | **`/data` — Sailfish switchroot lives here** |
| `cache` | `/dev/block/mmcblk0p60` | cache |
| `persist` | `/dev/block/mmcblk0p53` | persist (sensor/wifi cal — do not wipe) |
| `dsp` | `/dev/block/mmcblk0p48` | DSP firmware |
| `firmware`/`modem` | `/dev/block/mmcblk0p56` | modem firmware (pocket-modem) |

There are **64 partitions** (`mmcblk0p1`–`mmcblk0p64`), the full by-name set in
`by-name.txt` on the bridge PC (`~/wayne-hw/`).

## Confirmed: A-only device
Only `system`/`vendor`/`userdata` — **no `system_a`/`system_b`, no `boot_a`/`boot_b`.** This
confirms the earlier caveat: **wayne is A-only, no A/B dual-boot.** Sailfish installs via
switchroot on `userdata` (`/data/.stowaways/sailfishos`), switching root from the Android
system — not by flashing a second slot.

## Graphics / modem driver confirmation (live)
- GPU: Adreno (Adreno 512) — blobs confirmed in `docs/blob-inventory.md`; fbdev+KGSL path in kernel.
- Modem: `qcrild` + RIL present; `firmware`/`modem` partition mounted at `/vendor/firmware_mnt`.

## What this unblocks
`device/xiaomi/wayne` (fstab, display, partition layout) can now be authored from **verified
data** instead of guesses. The `userdata` partition (mmcblk0p64) is where the Sailfish rootfs
will live; `boot` (mmcblk0p58) is what hybris-boot.img replaces (keep a backup!).
