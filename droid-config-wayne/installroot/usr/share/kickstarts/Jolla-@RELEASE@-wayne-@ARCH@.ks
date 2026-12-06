# DisplayName: Jolla wayne/@ARCH@ (release) 1
# KickstartType: release
# DeviceModel: wayne
# DeviceVariant: wayne
# Brand: Jolla
# SuggestedImageType: fs
# SuggestedArchitecture: armv7hl

timezone --utc UTC

### Commands from /tmp/sandbox/usr/share/ssu/kickstart/part/default
part / --size 500 --ondisk sda --fstype=ext4

## No suitable configuration found in /tmp/sandbox/usr/share/ssu/kickstart/bootloader

repo --name=adaptation-community-common-wayne-@RELEASE@ --baseurl=http://repo.merproject.org/obs/nemo:/devel:/hw:/common/sailfish_latest_@ARCH@/
repo --name=apps-@RELEASE@ --baseurl=https://releases.jolla.com/jolla-apps/@RELEASE@/@ARCH@/
repo --name=customer-jolla-@RELEASE@ --baseurl=https://releases.jolla.com/features/@RELEASE@/customers/jolla/@ARCH@/
repo --name=hotfixes-@RELEASE@ --baseurl=https://releases.jolla.com/releases/@RELEASE@/hotfixes/@ARCH@/
repo --name=jolla-@RELEASE@ --baseurl=https://releases.jolla.com/releases/@RELEASE@/jolla/@ARCH@/

%packages
@Jolla Configuration wayne
%end

# Adapted from the jasmine_sprout release kickstart@hybris-17.1 (shared sdm660 community
# adaptation layout). The @RELEASE@/@ARCH@ macros are filled in by the Sailfish image builder.
# NOTE: wayne installs via switchroot on /data (A-only device) — see
# docs/corrections-and-caveats.md; this kickstart produces the rootfs image, the switchroot
# install procedure is documented separately.
