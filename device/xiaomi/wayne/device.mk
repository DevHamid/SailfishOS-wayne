# device.mk — Xiaomi Mi 6X (wayne)
#
# Authored from live-device bring-up data (docs/device-bringup-data.md).
# Every device-specific setting traces to a verified fact. This file is the
# droid-hal device layer that pairs with droid-config-wayne + droid-hal-wayne.

# BoardConfig.mk is loaded by Android's board configuration, not inherit-product.
# This remains an incomplete product: the pinned A-only wayne reference inherits
# device/xiaomi/wayne-common/wayne.mk and vendor/xiaomi/wayne/wayne-vendor.mk.
# Do not add those inputs until the vendor/kernel lane is reviewed; see
# bsp/SOURCE-AUDIT.md (bounded scaffold repairs).

DEVICE_PACKAGE_OVERLAYS := device/xiaomi/wayne/overlay

# --- Product identity (verified via getprop) ---
PRODUCT_NAME      := wayne
PRODUCT_DEVICE    := wayne
PRODUCT_BRAND     := Xiaomi
PRODUCT_MODEL     := MI 6X
PRODUCT_MANUFACTURER := Xiaomi
PRODUCT_PLATFORM  := sdm660

# --- Graphics (VERIFIED: fbdev/MDP + KGSL, panel NT36672 tianma video) ---
# libhybris binds to the Android HWComposer + Gralloc. The legacy fbdev+KGSL
# stack is what wayne ships (cmdline mdss_mdp.panel=...nt36672_tianma_fhd_video).
PRODUCT_PACKAGES += \
    gralloc.default \
    hwcomposer.default \
    libEGL_adreno \
    libGLESv2_adreno \
    libgsl \
    libllvm-glnext \
    libOpenCL

# Adreno 512 (sdm660) — WANT_ADRENO_QUIRKS handles the CAF fbdev+KGSL integration.
PRODUCT_PROPERTY_OVERRIDES += \
    ro.hardware.egl=adreno \
    ro.hardware.gralloc=default \
    debug.sf.hw=1 \
    ro.opengles.version=196610

# --- Display panel (VERIFIED from cmdline) ---
PRODUCT_PROPERTY_OVERRIDES += \
    ro.sf.lcd_density=440 \
    persist.panel.display_fps=60

# --- USB (VERIFIED: androidboot.usbcontroller=a800000.dwc3, configfs=true) ---
PRODUCT_PROPERTY_OVERRIDES += \
    sys.usb.controller=a800000.dwc3 \
    sys.usb.configfs=1

# --- Touch (VERIFIED: NVTCapacitiveTouchScreen) ---
PRODUCT_COPY_FILES += \
    device/xiaomi/wayne/init/touch.idc:system/usr/idc/touch.idc

# --- Audio (VERIFIED: sdm660-snd-card) ---
PRODUCT_PACKAGES += \
    audio.primary.sdm660 \
    audio.usb.default \
    audio.r_submix.default \
    libaudio-resampler
PRODUCT_PROPERTY_OVERRIDES += \
    ro.hardware.audio.primary=sdm660

# --- Sensors (VERIFIED: /vendor/etc/sensors/hals.conf present) ---
PRODUCT_PACKAGES += \
    sensors.sdm660

# --- Fingerprint (VERIFIED: androidboot.fpsensor=fpc, uinput-fpc present) ---
PRODUCT_PACKAGES += \
    fingerprint.default

# --- Haptics (VERIFIED: qti-haptics input device) ---
PRODUCT_PACKAGES += \
    vibrator.default

# --- Modem / RIL (VERIFIED: baseband=sdm, firmware/modem=p56, qcrild blobs) ---
# Pocket-modem path. transport=binder:name=slot1 set in droid-config-wayne.
PRODUCT_PACKAGES += \
    qcrild \
    libril-qc-hal-qmi \
    rmt_storage \
    ipacm
PRODUCT_PROPERTY_OVERRIDES += \
    ro.telephony.default_network=9,1 \
    persist.radio.multisim.config=dsds

# Kernel module packaging must use outputs of the reviewed kernel/vendor lane.
# No device-local kernel-modules input exists; do not invent an empty placeholder.

# KernelSU is baked into the running kernel (context=u:r:ksu:s0) — root for bring-up.
PRODUCT_PROPERTY_OVERRIDES += \
    ro.boot.verifiedbootstate=orange
