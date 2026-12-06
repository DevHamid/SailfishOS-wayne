# SailfishOS + Waydroid as a daily driver on wayne (Mi 6X / SDM660)

*Researched directly by Dev (provider down). Citations on claims. Uncertainty marked.
Last checked 2026-12-06.*

## The governing fact: Sailfish talks to the Android BSP through HAL blobs
The Sailfish architecture table maps **every** subsystem to an Android BSP HAL via
libhybris/libgbinder. This is the master checklist for the port — each row is a subsystem
that must work, and names the exact Android blob it depends on.
[docs.sailfishos.org Architecture](https://docs.sailfishos.org/Reference/Architecture/)

| Area | Call chain (Sailfish side → Android) | Android BSP HAL |
|---|---|---|
| Modem | oFono(ril) <> libgrilio <> ofono-ril-binder-plugin <> libgbinder-radio <> libgbinder | `android.hardware.radio` (BSP ≥ 8) |
| Display | mce <> mce-plugins-libhybris <> libhybris | `gralloc` or `hwcomposer` |
| Graphics | qtbase <> hwcomposer-plugin <> libhybris (+`libhwc2_compat_layer` for BSP ≥ 8) | `android.hardware.graphics.composer` |
| Audio | pulseaudio <> pulseaudio-modules-droid <> libhybris <> audioflingerglue <> libbinder <> miniaf | `audio` |
| Sensors | sensorfw-qt5(-hybris) <> libgbinder (BSP ≥ 8) | `android.hardware.sensors` |
| Fingerprint | sailfish-fpd <> -slave <> libgbinder | `android.hardware.fingerprint` (BSP ≥ 8) |
| GPS | geoclue <> geoclue-providers-hybris <> libgbinder | `android.hardware.gnss` (BSP ≥ 8) |
| Touch | app <> lipstick <> qtbase <> **evdev <> kernel** | (native, no blob) |
| WiFi | connman <> libgsupplicant <> wpa_supplicant <> kernel | (native) |

**Implication for wayne:** our blob inventory already confirmed 395 shared blobs present
including `qcrild`/RIL and Adreno. The port is largely an exercise in pointing these
call chains at the right Android 8.x blobs from the existing MIUI/vendor system.

## 1. Modem / RIL (native telephony — calls/SMS/data)
- Sailfish oFono uses **Android RIL** when Android binaries are available; RIL = RILD +
  vendor RIL + libril; oFono discovers RILD via a socket and drives it.
  [Cellular Modem Abstraction](https://docs.sailfishos.org/Reference/Core_Areas_and_APIs/Networking/Cellular_Modem_Abstraction/) · [Android Telephony HAL](https://docs.sailfishos.org/Reference/Core_Areas_and_APIs/Networking/Android_Telephony_Hardware_Abstraction_Layer/)
- **Prereq (HADK §14.4):** Android's `rild` must be running first (`ps ax | grep rild`,
  expect `/system/bin/rild`); then start oFono. A `qcril_qmi_modem_power_process_bootup:
  ESOC node is not available` error points to **firmware/modem/baseband partition loading**
  issues. [HADK](https://sailfishos.wiki/books/hardware/page/hadk)
- **wayne-specific:** the `wayne-modem-bringup` skill (rmtfs, PIL, QMI/QRTR) covers the
  OpenWrt modem path; on Sailfish the equivalent is making the **vendor qcrild** start from
  the droid-hal init and reach `rild`. Our authored `init.sfos` starts `vendor.qcrild`.
- ⚠️ **Risk — VoLTE/IMS:** on a comparable Snapdragon 665 (Xperia 10 II) Sailfish, VoLTE
  calls crash **Qualcomm's proprietary vendor RIL** (`libril-qc-hal-qmi.so`) in IMS call
  state handling; oFono recovers but the ~28s outage is expected. This is a
  Qualcomm-blob bug, not fixable in Sailfish.
  [forum thread](https://forum.sailfishos.org/t/volte-call-is-not-working-on-sony-xperia-10-ii-caller-specific-reproducible/28984)
- **Bottom line:** native SMS/data/calls should work via the qcrild blob once `rild` boots
  and firmware partitions load. **VoLTE/IMS native is a real risk** (blob-dependent, may
  need a specific vendor image version).

## 2. Display + GPU
- Display routes mce → libhybris → **gralloc/hwcomposer**. Graphics for qt5 uses the
  hwcomposer plugin (+ `libhwc2_compat_layer` on BSP ≥ 8). [Architecture](https://docs.sailfishos.org/Reference/Architecture/)
- wayne panel = `mdss_dsi_nt36672_tianma_fhd_video` (fbdev + KGSL, no DRM_MSM). So the
  hwcomposer blob must speak the fbdev/gralloc path; **hwcomposer2 compatibility layer**
  needed if the blob is HWC2 (Android 8+).
- Known failure mode on comparable sdm660 ports (MI-A2): black/blank/flickering screen.
  See boot-mechanics doc. This is the **highest-risk subsystem** for wayne.

## 3. Touch
- Touch is **native evdev → kernel** (no blob) — the Novatek NVTCapacitiveTouchScreen we
  configured in `touch.idc`. [Architecture](https://docs.sailfishos.org/Reference/Architecture/)
- This is the **lowest-risk** subsystem: as long as the kernel touch driver exposes an
  evdev node, Sailfish lipsticks picks it up. Our kernel (running Android) already drives
  touch, so this should "just work."

## 4. Audio / sensors / fingerprint / GPS
- All route through Android BSP blobs via libhybris/libgbinder (table above). wayne has
  `sdm660-snd-card` (audio), FPC fingerprint, and the standard sensor stack — blobs present.
- These are "bring-up after screen+touch" items; each is a matter of the right blob +
  correct init + selinux contexts.

## 5. Power / suspend / thermal
- dsme + mce handle power key / suspend (5s+ power key → systemd/dsme). [Architecture](https://docs.sailfishos.org/Reference/Architecture/)
- Daily-driver hardening = verify suspend-to-RAM works on the KGSL/fbdev stack (a known
  weak point on hybris Qualcomm ports — display wake/sleep must suspend cleanly).

## 6. Banking apps / Play Integrity
- Android apps run in **Waydroid** (a container) — see research-waydroid.md. Banking apps
  needing **hardware-backed Play Integrity** will NOT pass in a container (no hardware
  attestation). This is a **hard blocker for some banking apps**; mark as known limitation,
  not a bug to fix.

## Prioritized "what actually blocks daily driver" (wayne)
1. **Display** — hwcomposer/gralloc on fbdev+KGSL (no DRM). Highest risk, blocks everything visible. *(MI-A2 never got this clean on 17.1.)*
2. **Modem `rild`/qcrild boot** — firmware partitions must load; then ofono. SMS/data likely OK; **VoLTE/IMS native = risk**.
3. **Touch** — evdev, low risk, expect to just work.
4. **Audio/sensors/fp/GPS** — blob wiring, medium risk, post-screen.
5. **Suspend/thermal** — medium risk; verify after screen stable.
6. **Waydroid** — for Android apps; GPU accel via KGSL is the hard part. **Banking w/ hw Play Integrity = blocked.**

## The single highest-leverage next step
**Get the display up** (hwcomposer/gralloc on the fbdev+KGSL stack). Nothing else is
verifiable without a working screen — you can't see boot logs, touch, or modem state.
Every other subsystem is diagnosable only after the panel lights up. This is why the
MI-A2 17.1 port stalled at black screen.
