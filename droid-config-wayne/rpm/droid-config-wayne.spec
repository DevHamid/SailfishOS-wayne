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
# Selected wayne candidate: Android 13 / hybris-20.0 (not donor qualification).
# HADK FAQ requires this macro for Android 10+ before the shared include.
%define android_version_major 13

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
# - Build-time prerequisite: build libui_compat_layer in HABUILD (not done here).
# - Stage matching task_profiles.json before config packaging; see
#   ../../docs/wayne-android13-config.md. The pinned donor helper rejects 13;
#   qualifying an A13-capable helper remains a separate blocked prerequisite.
# - ofono plugin sets copied from jasmine_sprout (shared modem/Bluetooth); adjust if wayne
#   BT/firmware differs.
