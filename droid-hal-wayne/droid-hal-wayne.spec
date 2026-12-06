# These and other macros are documented in dhd/droid-hal-device.inc
# droid-hal-wayne: Sailfish droid-hal packaging for Xiaomi Mi 6X (wayne, SDM660).
# Adapted from droid-hal-jasmine_sprout.spec@hybris-17.1 (shared sdm660 structure).

%define device wayne
%define vendor xiaomi

%define vendor_pretty Xiaomi
%define device_pretty Mi 6X

# Installer packaging intentionally disabled: leave installable_zip undefined.
# The pinned dhd helper checks macro existence, so a value of 0 still enables it.
# A-only wayne flashing/updater policy requires separate review.

%define droid_target_aarch64 1
%define android_version_major 10

# Adreno quirks required for the browser and other subtle GPU issues (same Adreno 512 as
# jasmine_sprout). Keep enabled.
%define android_config \
#define WANT_ADRENO_QUIRKS 1\
%{nil}

#wayne mounts the standard sdm660 Android partitions; these are bind-mounted / created by the
# init of the Sailfish side. Matches jasmine_sprout's straggler list (shared SoC layout).
%define straggler_files \
  /bugreports \
  /bt_firmware \
  /cache \
  /dsp \
  /firmware \
  /persist \
  /product \
  /product_services \
  /sdcard \
  /d \
  /verity_key \
%{nil}

%define makefstab_skip_entries /dev/stune /dev/cpuset /sys/fs/pstore /dev/cpuctl

%include rpm/dhd/droid-hal-device.inc

# NOTES (wayne):
# - android_version_major 10 matches the hybris-17.1 base (see manifests/wayne.xml).
# - WANT_ADRENO_QUIRKS: the Adreno blobs (libEGL_adreno.so etc.) are present in
#   vendor/xiaomi/sdm660-common (see docs/blob-inventory.md); the quirk flag handles known
#   Adreno-on-hybris rendering issues.
# - The dhd submodule (droid-hal-device) provides droid-hal-device.inc which turns these
#   macros into the actual RPM build. It must be checked out (git submodule update --init).
# IMPORTANT if you want to comment out any macros in your .spec, delete the % sign.
