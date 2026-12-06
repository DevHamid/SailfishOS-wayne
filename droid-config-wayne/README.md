# droid-config-wayne (SKELETON — Phase 1)

This is the start of the wayne (Xiaomi Mi 6X) Sailfish device-configuration package,
adapted from `droid-config-jasmine_sprout@hybris-17.1` (wayne's sdm660 sibling).

**Status: scaffold, NOT build-verified.** Wayne HAL/config/version source wrappers
are authored; built and qualified adaptation RPMs do not exist yet. The selected
config candidate is now **Android 13 / hybris-20.0**, not a relabelling of the
historical Android-10 donor. See [Android-13 packaging prerequisites](../docs/wayne-android13-config.md)
for mandatory task-profile staging, the pending `libui_compat_layer` HABUILD
requirement, and the pinned common helper's Android-13 support blocker.

## What's here (adapted from jasmine_sprout)

| File | Purpose | Confidence |
|---|---|---|
| `rpm/droid-config-wayne.spec` | Package entry point; defines device macros | high (mechanical rename) |
| `patterns/patterns-sailfish-device-adaptation-wayne.inc` | HW adaptation packages (hybris, telephony, BT, sensors) | high; dropped `droid-biometry-fp` (Mi 6X has no fingerprint reader) |
| `patterns/patterns-sailfish-device-configuration-wayne.inc` | Config + bring-up tooling | high |
| `patterns/jolla-configuration-wayne.yaml` | Top pattern | high |
| `installroot/.../Jolla-@RELEASE@-wayne-@ARCH@.ks` | Image kickstart | high |
| `sparse/etc/ofono/ril_subscription.conf` | **Modem**: ofono <-> Android RIL over binder (dual-SIM) | medium — structure correct, needs on-device validation |

## What is deliberately NOT here yet

The full jasmine_sprout config is **106 files**. Waypoint files that need **real device data**
(and must NOT be invented) are deferred until hardware bring-up:

- `sparse/etc/mce/60-doubletap-wayne.conf` + `.ini` — double-tap-to-wake (needs input device)
- `sparse/etc/sensorfw/...` — sensor selection (needs the actual sensor list)
- `sparse/etc/gst-droid/...` — camera/codec config (needs camera HAL bring-up)
- `sparse/lib/udev/rules.d/*` — device-specific udev
- `sparse/etc/selinux/...` — policy (generated from the running system)
- `documentation.list`, `sparse/bin/bootctl`, `installroot` extras

## Why this is a reasonable starting point

wayne and jasmine_sprout share the **same SoC (sdm660), modem, and most of the board**. The
telephony path (`ofono-ril-binder-plugin`), Bluetooth (`bluebinder`), sensors
(`hybris-libsensorfw-qt5-binder`) and hybris graphics packages are the shared sdm660 stack.
The device-*specific* deltas (fingerprint, double-tap, sensors, camera) are exactly the parts
deferred above.

See `docs/corrections-and-caveats.md` before assuming anything about baselines.
