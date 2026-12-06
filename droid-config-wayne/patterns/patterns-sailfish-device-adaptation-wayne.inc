%package -n patterns-sailfish-device-adaptation-wayne
Summary: Jolla HW Adaptation wayne (Xiaomi Mi 6X)
Requires: droid-hal-wayne
Requires: droid-hal-wayne-img-boot
Requires: droid-hal-wayne-kernel-modules
Requires: droid-config-wayne-sailfish
Requires: droid-config-wayne-pulseaudio-settings
Requires: droid-config-wayne-policy-settings
Requires: droid-config-wayne-preinit-plugin
Requires: droid-config-wayne-flashing
Requires: droid-config-wayne-bluez5
Requires: droid-hal-version-wayne
# wayne Mi 6X has no fingerprint sensor (jasmine_sprout did) -> droid-biometry-fp omitted.
# Re-add if a fingerprint HAL is ever brought up.

# Hybris packages
Requires: libhybris-libEGL
Requires: libhybris-libGLESv2
Requires: libhybris-libwayland-egl

# Telephony (pocket-modem path: ofono over Android RIL binder)
Requires: ofono-ril-binder-plugin
Requires: dummy_netd

# Bluetooth
Requires: bluebinder

# Sensors
Requires: hybris-libsensorfw-qt5-binder

# Vibra
Requires: ngfd-plugin-native-vibrator
Requires: qt5-feedback-haptics-native-vibrator

# Needed for /dev/touchscreen symlink
Requires: qt5-plugin-generic-evdev

Requires: pulseaudio-modules-droid
Requires: pulseaudio-modules-droid-hidl
Requires: audiosystem-passthrough

# Adapted from patterns-sailfish-device-adaptation-jasmine_sprout.inc@hybris-17.1 (shared
# sdm660 structure). Device-specific deltas for wayne:
#  - dropped droid-biometry-fp (Mi 6X has no fingerprint reader; jasmine_sprout did)
#  - all droid-hal/droid-config package names wayne
# These Requires pull RPMs that must actually be BUILT (droid-hal-wayne etc.) — see
# manifests/wayne.xml TODOs. Nothing here resolves until those packaging repos exist.
