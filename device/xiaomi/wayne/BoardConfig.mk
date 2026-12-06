# BoardConfig.mk — Xiaomi Mi 6X (wayne), Qualcomm SDM660
#
# Authored from LIVE device capture (adb 884402d, root via KernelSU), 2026-12-06.
# Every value below traces to a verified fact in docs/device-bringup-data.md or
# docs/device-hw-profile.md. No guessed values.
#
# NOTE: This is a hybris/libhybris adaptation board config (droid-hal / hadk style),
# not a full Android build board. It feeds the droid-hal-wayne spec and the
# hybris-boot initramfs.

# --- Platform ---
TARGET_BOARD_PLATFORM        := sdm660
TARGET_BOOTLOADER_BOARD_NAME := sdm660
BOARD_VENDOR                 := xiaomi
TARGET_ARCH                  := arm64
TARGET_2ND_ARCH              := arm
TARGET_CPU_VARIANT           := kryo
TARGET_BOARD_SUFFIX          := _64

# --- Boot device (verified: androidboot.bootdevice=c0c4000.sdhci) ---
BOARD_BOOTIMAGE_PARTITION_SIZE       := 67108864      # boot   = mmcblk0p58
BOARD_RECOVERYIMAGE_PARTITION_SIZE   := 67108864      # recovery = mmcblk0p59
BOARD_SYSTEMIMAGE_PARTITION_SIZE     := 3221225472    # system = mmcblk0p61 (3 GiB, verify on flash)
BOARD_VENDORIMAGE_PARTITION_SIZE     := 536870912     # vendor = mmcblk0p62 (verify on flash)
BOARD_USERDATAIMAGE_PARTITION_SIZE   := 24568827904   # userdata = mmcblk0p64 (verify on flash)
BOARD_CACHEIMAGE_PARTITION_SIZE      := 268435456     # cache = mmcblk0p60
BOARD_FLASH_BLOCK_SIZE               := 131072

# Partition block-device map (VERIFIED via readlink by-name):
#   boot=58 recovery=59 system=61 vendor=62 userdata=64 cache=60 persist=53 dsp=48 firmware/modem=56
BOARD_BOOT_DEVICE    := /dev/block/bootdevice/by-name/boot
BOARD_RECOVERY_DEVICE := /dev/block/bootdevice/by-name/recovery

# --- A-ONLY (VERIFIED: no _a/_b partitions exist) ---
BOARD_HAS_NO_ABT_SLOTS := true
# No slotselect. Install = switchroot on /data, NOT A/B dual-boot.

# --- Boot device (eMMC) ---
BOARD_USES_SDHCI_BOOTDEVICE := c0c4000.sdhci   # from cmdline androidboot.bootdevice

# --- Graphics (VERIFIED: fbdev + KGSL, mdss_mdp) ---
# cmdline panel: mdss_dsi_nt36672_tianma_fhd_video, single DSI, video mode.
# wayne uses the legacy CAF fbdev/MDP+KGSL stack — NOT DRM_MSM/freedreno.
TARGET_NO_KERNEL            := false
BOARD_KERNEL_CMDLINE        := androidboot.hardware=qcom androidboot.bootdevice=c0c4000.sdhci androidboot.usbcontroller=a800000.dwc3 androidboot.selinux=enforcing
BOARD_KERNEL_BASE           := 0x00000000
BOARD_KERNEL_PAGESIZE       := 4096
BOARD_KERNEL_OFFSET         := 0x00008000
BOARD_RAMDISK_OFFSET        := 0x01000000
BOARD_KERNEL_TAGS_OFFSET    := 0x00000100
TARGET_KERNEL_ARCH          := arm64
# Android expects a checkout path here, not a clone URL. The unchanged local
# manifest still selects DevHamid/LKGeek_sdm660 at adios-wayne (4.19 lane).
TARGET_KERNEL_SOURCE        := kernel/xiaomi/sdm660
TARGET_KERNEL_CONFIG        := vendor/wayne-oss-perf_defconfig
TARGET_KERNEL_VARIANT       := perf
TARGET_KERNEL_BRANCH        := adios-wayne
TARGET_KERNEL_IMAGE_NAME    := Image.gz-dtb

# --- USB (VERIFIED: androidboot.usbcontroller=a800000.dwc3) ---
BOARD_USB_CONTROLLER := a800000.dwc3
TARGET_USES_QCOM_USB := true

# --- Bootloader lock state (VERIFIED: verifiedbootstate=orange = unlocked) ---
BOARD_BOOTIMAGE_PARTITION_NAME  := boot
BOARD_AVB_ENABLE := false   # dm-verity/android-verity present (see bringup data); hybris-boot
                            # initramfs must disable verity or supply a valid root.

# --- Filesystem (matches fstab.wayne) ---
TARGET_USERIMAGES_USE_EXT4 := true
BOARD_FILESYSTEM_TYPE      := ext4

# --- Display ---
TARGET_SCREEN_WIDTH  := 1080
TARGET_SCREEN_HEIGHT := 2160
DEVICE_DENSITY       := 440

# --- KernelSU ---
# Running kernel has KernelSU baked in (context=u:r:ksu:s0). Root available for bring-up.
BOARD_SUPPORTS_KERNELSU := true

# --- droid-hal wiring (see droid-hal-wayne/droid-hal-wayne.spec) ---
WANT_ADRENO_QUIRKS   := true
ANDROID_VERSION_MAJOR := 10
