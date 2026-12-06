# Wayne blob inventory — hybris driver coverage (verified from archived repos)

Verified 2026-12-06 against `SailfishOS-MI-A2/android_vendor_xiaomi_{wayne-common,sdm660-common}@hybris-17.1`.

libhybris works by loading **Android's proprietary binary drivers** from the vendor partition.
So the single biggest "can this even bring up?" question is: **do the required blobs exist?**
Answer for wayne: **yes, and they're already published.**

## Binary blob totals

| Repo | .so count | Role |
|---|---|---|
| `android_vendor_xiaomi_sdm660-common` | **395** | Shared SoC blobs (GPU, modem, media, Wi-Fi/BT firmware) |
| `android_vendor_xiaomi_wayne-common` | **710** files (incl. ~acdb/camera/thermal + .so) | Board-specific blobs (audio calibration, camera, sensors daemon, thermal) |

## HAL-by-HAL coverage (what libhybris/hybris needs, and where it comes from)

| Function | Blob(s) | Source repo | Status |
|---|---|---|---|
| **GPU / Graphics** (Adreno 512) | `libEGL_adreno.so`, `libGLESv2_adreno.so`, `libGLESv1_CM_adreno.so`, `eglSubDriverAndroid.so`, `libadreno_utils.so`, `librs_adreno.so` | sdm660-common (`lib/egl/`, `lib64/egl/`) | present |
| **Modem / Radio** (qcril) | `qcrild`, `qcrild.rc`, RIL libs | sdm660-common | present |
| **Sensors** | `sensors.ssc.so`, `sensors.qti` daemon | wayne-common | present |
| **Audio calibration** | `acdbdata/MTP/*.acdb` (Bluetooth/Handset/Speaker/Headset cal) | wayne-common | present |
| **Camera** | `camera_config.xml` + camera libs | wayne-common | present |
| **Thermal** | `thermal-engine` | wayne-common | present |
| **Keymaster / Gatekeeper** | `keymaster@3.0-service-qti`, `gatekeeper@1.0-service-qti` | wayne-common | present |

## What this means

- **Graphics bring-up has its driver.** The Adreno blobs libhybris loads (`libEGL_adreno.so` et
  al. via the fbdev+KGSL path) are present. This was the #1 "will the screen work" unknown.
- **The pocket-modem path has its driver.** `qcrild` + RIL libs are present, so ofono's
  `ofono-ril-binder-plugin` (already in `droid-config-wayne`) has something real to talk to.
- **Licensing caveat:** these are Xiaomi/Qualcomm **proprietary binaries** redistributed in a
  community repo. For a personal port that's the norm; for any public image distribution the
  licensing should be reviewed.

## What is NOT resolved by this

Having blobs ≠ working HAL. Each still needs:
1. The correct **hybris wrapper** (libhybris must know how to load that specific blob version).
2. **`device/xiaomi/wayne`** authored (fstab, display/HWC config, init) — still a Phase 1 task.
3. **On-device validation** — blobs are the necessary input, not the finished result.

So: the binary-driver foundation is confirmed present (a major de-risk), but bring-up still
requires authoring the device tree and testing on hardware.
