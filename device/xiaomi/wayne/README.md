# device/xiaomi/wayne

Xiaomi Mi 6X (SDM660) droid-hal / hybris device tree. **Authored from live-device
capture** (adb serial `884402d`, root via KernelSU) on 2026-12-06.

## Evidence sources (read these first)
- `docs/device-hw-profile.md` — identity, display, partition map, A-only confirmation
- `docs/device-bringup-data.md` — full kernel cmdline, input devices, SoC info, root method

## Contents
| File | Purpose |
|---|---|
| `BoardConfig.mk` | Platform, partition sizes, bootdevice, panel, USB, kernel config |
| `device.mk` | Device packages + properties (GPU, USB, touch, audio, modem) |
| `wayne.mk` / `AndroidProducts.mk` | Product layer |
| `init/init.wayne.rc` | Device init (USB, display, modem, mount_all fstab) |
| `init/touch.idc` | Touch digitizer config (Novatek NT touchscreen) |

## Key verified facts baked into this tree
- **Panel:** `mdss_dsi_nt36672_tianma_fhd_video` (Novatek NT36672, Tianma, single-DSI video) → fbdev/MDP + KGSL, **not** DRM_MSM
- **Bootdevice:** `c0c4000.sdhci` → `/dev/block/bootdevice/` paths in fstab
- **USB:** `a800000.dwc3`, configfs on
- **A-only:** no `_a`/`_b` slots → switchroot on `/data` (userdata = mmcblk0p64), not A/B
- **dm-verity ON** over system (`android-verity /dev/mmcblk0p61`); BL unlocked (`verifiedbootstate=orange`)
- **Touch:** Novatek (`NVTCapacitiveTouchScreen`)
- **Fingerprint:** FPC (`androidboot.fpsensor=fpc`, `uinput-fpc`)
- **Audio:** `sdm660-snd-card`
- **Root:** KernelSU baked into the running kernel (`context=u:r:ksu:s0`)

## Status
Grounded skeleton — values traced to verified device data, but **NOT build-verified or
boot-tested**. Boot/screen/modem testing requires flashing a hybris-boot image (back up
`boot` = mmcblk0p58 first). See `docs/porting-methodology.md` for the bring-up order.
