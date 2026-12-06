# Wayne hardware-adaptation identity, not a Sailfish OS release selection.
# The shared helper is pinned separately in manifests/wayne.xml and the source lock.
%define device wayne
%define rpm_device wayne
%define vendor xiaomi
%define rpm_vendor xiaomi
%define vendor_pretty Xiaomi
%define device_pretty Mi 6X

# No optional hardware macros: donor LEDs/haptics/modules are not Wayne evidence.
%include droid-hal-version/droid-hal-version.inc
