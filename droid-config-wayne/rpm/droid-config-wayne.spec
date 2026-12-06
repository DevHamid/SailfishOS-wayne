# These and other macros are documented in ../droid-configs-device/droid-configs.inc
%define device wayne
%define rpm_device wayne
%define vendor xiaomi
%define rpm_vendor xiaomi
%define vendor_pretty Xiaomi
%define device_pretty Mi 6X
%define dcd_path ./
# wayne: 1080x2160 5.99". jasmine_sprout (same panel class) uses 1.75; confirm on device.
%define pixel_ratio 1.75
# wayne is dual-SIM (same sdm660 modem as jasmine_sprout)
%define have_modem 1
# Base Android for hybris-17.1 is Android 10
%define android_version_major 10

# Device-specific usb-moded configuration
Provides: usb-moded-configs

# Device-specific ofono configuration
Provides: ofono-configs
Obsoletes: ofono-configs-mer

Obsoletes: qt5-qpa-surfaceflinger-plugin

# Community HW adaptations need this
%define community_adaptation 1

%define ofono_enable_plugins bluez5,hfp_ag_bluez5
%define ofono_disable_plugins bluez4,dun_gw_bluez4,hfp_ag_bluez4,hfp_bluez4,dun_gw_bluez5,hfp_bluez5

%include droid-configs-device/droid-configs.inc
%include patterns/patterns-sailfish-device-adaptation-wayne.inc
%include patterns/patterns-sailfish-device-configuration-wayne.inc

# NOTES / TODO (wayne bring-up):
# - pixel_ratio 1.75 assumed from jasmine_sprout (same 1080x2160 panel class); VERIFY on device.
# - android_version_major 10 matches hybris-17.1 base.
# - ofono plugin sets copied from jasmine_sprout (shared modem/Bluetooth); adjust if wayne
#   BT/firmware differs.
