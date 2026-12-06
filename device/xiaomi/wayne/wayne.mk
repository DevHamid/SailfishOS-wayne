# wayne.mk — top product makefile for Xiaomi Mi 6X (wayne)
#
# Authored from live-device bring-up data. Pairs with droid-hal-wayne + droid-config-wayne.
$(call inherit-product, device/xiaomi/wayne/device.mk)

PRODUCT_NAME    := wayne
PRODUCT_DEVICE  := wayne
PRODUCT_BRAND   := Xiaomi
PRODUCT_MODEL   := MI 6X
PRODUCT_MANUFACTURER := Xiaomi

# droid-hal adaptation wiring (hybris)
$(call inherit-product-if-exists, droid-hal-wayne/droid-hal-wayne.spec)
$(call inherit-product-if-exists, droid-config-wayne/droid-config-wayne.spec)

# Target boot image
PRODUCT_COPY_FILES += \
    device/xiaomi/wayne/init/init.wayne.rc:root/init.wayne.rc
