# wayne.mk — top product makefile for Xiaomi Mi 6X (wayne)
#
# Authored from live-device bring-up data. Pairs with droid-hal-wayne + droid-config-wayne.
$(call inherit-product, device/xiaomi/wayne/device.mk)

PRODUCT_NAME    := wayne
PRODUCT_DEVICE  := wayne
PRODUCT_BRAND   := Xiaomi
PRODUCT_MODEL   := MI 6X
PRODUCT_MANUFACTURER := Xiaomi

# HAL/config RPM specs are packaging inputs, not Android product makefiles.
# Their separate HADK staging remains unresolved; see bsp/SOURCE-AUDIT.md.

# Target boot image
PRODUCT_COPY_FILES += \
    device/xiaomi/wayne/init/init.wayne.rc:root/init.wayne.rc
