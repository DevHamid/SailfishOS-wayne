# wayne bring-up data — verified from live device (root via KernelSU)

Captured 2026-12-06 from adb serial `884402d`, `su` (KernelSU, `context=u:r:ksu:s0`).
This is the authoritative hardware data for authoring `device/xiaomi/wayne`.
Capture note: bridge PC SSH stdout is intermittent — reliable method = write to file on PC,
then `scp` back. See `docs/device-hw-profile.md` for partition map.

## Kernel cmdline (verified — /proc/cmdline)
```
androidboot.hardware=qcom
androidboot.usbcontroller=a800000.dwc3
androidboot.configfs=true
androidboot.selinux=enforcing
androidboot.verifiedbootstate=orange
androidboot.keymaster=1
androidboot.veritymode=enforcing
androidboot.bootdevice=c0c4000.sdhci
androidboot.baseband=sdm
androidboot.fpsensor=fpc
androidboot.secureboot=1
androidboot.hwc=CN
androidboot.hwversion=2.1.0
androidboot.hwlevel=MP
androidboot.hwdevice=wayne
buildvariant=user
kpti=off
mdss_mdp.panel=1:dsi:0:qcom,mdss_dsi_nt36672_tianma_fhd_video:config0:1:none:cfg:single_dsi
root=/dev/dm-0  dm="system none ro,0 1 android-verity /dev/mmcblk0p61"
```

### What this tells the port
| Fact | Implication for `device/xiaomi/wayne` |
|---|---|
| `mdss_dsi_nt36672_tianma_fhd_video` | **Display panel = Novatek NT36672 (Tianma), single-DSI video mode.** Display driver = `mdss_mdp` (fbdev). Confirms fbdev+KGSL graphics path — no DRM_MSM. |
| `androidboot.bootdevice=c0c4000.sdhci` | eMMC SDHCI controller. Partition path = `/dev/block/bootdevice/` ✓ matches fstab. |
| `android-verity /dev/mmcblk0p61` | **dm-verity is ON over the system partition.** For switchroot we boot our own root — the initramfs/hybris-boot must either disable verity or supply a valid root. Verifiedbootstate=orange means bootloader unlocked (good). |
| `androidboot.usbcontroller=a800000.dwc3` | USB = DWC3 @ `a800000`. Needed for USB gadget/adb in Sailfish init. |
| `androidboot.fpsensor=fpc` | Fingerprint = FPC. `uinput-fpc` device present. |
| `androidboot.baseband=sdm` | Modem = sdm660 integrated. `qcrild`/RIL blob path confirmed in blob-inventory. |
| `androidboot.hwc=CN`, `hwversion=2.1.0`, `hwlevel=MP` | China hw, rev 2.1, MP (mass-production). |

## Input devices (verified — /proc/bus/input/devices)
| Name | Role |
|---|---|
| `qpnp_pon` | Power button (PMIC QPNP PON) |
| `qti-haptics` | Haptics/vibrator |
| `hall-switch-input` | Hall sensor (flip cover) |
| `NVTCapacitiveTouchScreen` | **Touchscreen (Novatek)** — this is the touch digitizer for TS config |
| `soc:gpio_keys` | GPIO keys (volume etc.) |
| `sdm660-snd-card Headset Jack` / `Button Jack` | Headset jack + button |
| `uinput-fpc` | Fingerprint (FPC) |

## SoC info (verified — /sys/devices/soc0/)
- soc_id = `317` (sdm660)
- machine = `SDM660`
- revision = `1.0`

## Root method
KernelSU is baked into the running `adios-wayne` kernel (`context=u:r:ksu:s0`). This means:
- We can read any protected file for bring-up without a custom recovery.
- The same kernel that boots Android can serve as the hybris-boot base (it's already our tree).

## Remaining to author (device/xiaomi/wayne)
1. `BoardConfig.mk` — partition sizes (from p58-p64 map), bootdevice `c0c4000.sdhci`, panel NT36672, usbcontroller `a800000.dwc3`.
2. `init/hw/init.wayne.rc` + `init.usb.rc` — usbcontroller DWC3, panel, touch.
3. Display: fbdev/mdss_mdp path; panel NT36672-tianma config.
4. Touch: Novatek (`NVTCapacitiveTouchScreen`).
5. Audio: `sdm660-snd-card`.
6. Modem/RIL: qcrild + baseband sdm (pocket-modem path).
7. fstab.wayne — DONE (see droid-config-wayne/sparse/etc/fstab.wayne).

> dm-verity + secureboot=1 are the two boot-time constraints to handle in the hybris-boot
> initramfs. Verifiedbootstate=orange (unlocked BL) makes custom boot viable.
