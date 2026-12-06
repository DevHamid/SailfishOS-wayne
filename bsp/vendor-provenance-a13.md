# A13 vendor provenance: candidate evidence, not qualification

This report describes a bounded upstream candidate, not the installed vendor image or a qualified Sailfish BSP. The append-only `vendor_a13_evidence` section of `source-inputs.lock.json` remains `status=candidate-evidence-only`, `ready=false` and `qualified_for_wayne=false`. It does not replace the selected-source section or authorize a build, flash, or release.

## Resolved upstream snapshots

| Role | Repository | Observed branch | Resolved commit |
| --- | --- | --- | --- |
| device | https://github.com/xiaoleGun/android_device_xiaomi_wayne-4.19 | `lineage-20.0` | `b55f09667e1f5682faaabf7afca8cd076007a0df` |
| vendor | https://github.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19 | `lineage-20.0` | `ee06a2e37993065cda8e2b465ffb718d78affe7f` |
| android_build_reference | https://github.com/LineageOS/android_build | `lineage-20.0` | `f3bb11d8739b84a311a40a3069dc4cfca688be22` |
| bionic_reference | https://github.com/LineageOS/android_bionic | `lineage-20.0` | `998f94cdcddfd9b5134bbdaf4b0752156fd89ab4` |

A lineage branch name describes a build-tree context, not the Android origin or compatibility of every proprietary blob. Source text is preserved in `evidence/vendor-a13-sources.json`; pinned URLs, byte sizes, SHA-256 and Git object IDs are recorded in the lock appendix. ELF observations and readelf output are preserved in `evidence/vendor-a13-elf.json`.

### Recorded source-text probes

| Role | Path | Size (bytes) | SHA-256 | Source |
| --- | --- | ---: | --- | --- |
| device | `BoardConfig.mk` | 5689 | `8d4665ef93c12da4742134af96e068d3e1c285e477ffc5eb2343123b9ad28cdd` | [source](https://raw.githubusercontent.com/xiaoleGun/android_device_xiaomi_wayne-4.19/b55f09667e1f5682faaabf7afca8cd076007a0df/BoardConfig.mk) |
| device | `device.mk` | 18800 | `6bf5c4bb6dc7febbbd21a1146bb3069c6824ebe783f7d39d2da8869b0ae6c3e3` | [source](https://raw.githubusercontent.com/xiaoleGun/android_device_xiaomi_wayne-4.19/b55f09667e1f5682faaabf7afca8cd076007a0df/device.mk) |
| device | `lineage_wayne.mk` | 838 | `25676ac2285789e77c2805ccca29eba20690d16b44fa8b9aea032463753cbbdb` | [source](https://raw.githubusercontent.com/xiaoleGun/android_device_xiaomi_wayne-4.19/b55f09667e1f5682faaabf7afca8cd076007a0df/lineage_wayne.mk) |
| device | `lineage.dependencies` | 102 | `7fd0330a65caa3c9fe0f3b4a040afbfec6c6a49b5844b2a4f482110d85a31d97` | [source](https://raw.githubusercontent.com/xiaoleGun/android_device_xiaomi_wayne-4.19/b55f09667e1f5682faaabf7afca8cd076007a0df/lineage.dependencies) |
| device | `proprietary-files.txt` | 98119 | `d553864a0d7a162bcb66b5299df4dff68047682bb28daca6b289bc691db982b6` | [source](https://raw.githubusercontent.com/xiaoleGun/android_device_xiaomi_wayne-4.19/b55f09667e1f5682faaabf7afca8cd076007a0df/proprietary-files.txt) |
| device | `properties/vendor.prop` | 5265 | `b9ce1f57646e9de2074e89c0d717664d0ccf9d27e7eb90cc4e16ca3d6adee775` | [source](https://raw.githubusercontent.com/xiaoleGun/android_device_xiaomi_wayne-4.19/b55f09667e1f5682faaabf7afca8cd076007a0df/properties/vendor.prop) |
| device | `rootdir/etc/fstab.qcom` | 5098 | `996b26bcf040a7bad1dba483b7c211a674866f84ce85a9e89563d5c0f1dbfa93` | [source](https://raw.githubusercontent.com/xiaoleGun/android_device_xiaomi_wayne-4.19/b55f09667e1f5682faaabf7afca8cd076007a0df/rootdir/etc/fstab.qcom) |
| device | `extract-files.sh` | 1729 | `9a67399b188e44a028d6ffc2b4db87b246cb8cddbf483de790d574699541cf63` | [source](https://raw.githubusercontent.com/xiaoleGun/android_device_xiaomi_wayne-4.19/b55f09667e1f5682faaabf7afca8cd076007a0df/extract-files.sh) |
| device | `setup-makefiles.sh` | 730 | `205f20d2cb30f088fb47d32713b7b2f467bfd2e8dd41a80b9fa329dbbe068a17` | [source](https://raw.githubusercontent.com/xiaoleGun/android_device_xiaomi_wayne-4.19/b55f09667e1f5682faaabf7afca8cd076007a0df/setup-makefiles.sh) |
| vendor | `wayne-vendor.mk` | 202940 | `8540d49b26b2f9f20a4f3645aa7e8fff86dd2650a85f3139b4f69272bfd0747b` | [source](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/wayne-vendor.mk) |
| vendor | `BoardConfigVendor.mk` | 116 | `59176b1f6466957d05f0bb184608feda8f960987bc13ac5eaacce10178be99f0` | [source](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/BoardConfigVendor.mk) |
| vendor | `Android.bp` | 10761 | `97d9c2a2c4b34eef2ec8923b3e0c28ec7748f047cd252076a9d155d07ae34c59` | [source](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/Android.bp) |
| vendor | `Android.mk` | 183 | `1d2623474436ee899cc2c27ed4d76e34f514e2ef338607e11e1a1480040582b8` | [source](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/Android.mk) |
| android_build_reference | `core/version_defaults.mk` | 4497 | `32743e5c8e58c23bf9783ad4c81670750dff825924a35f946df4922d55509527` | [source](https://raw.githubusercontent.com/LineageOS/android_build/f3bb11d8739b84a311a40a3069dc4cfca688be22/core/version_defaults.mk) |
| bionic_reference | `libc/arch-common/bionic/crtbrand.S` | 1981 | `c4d083478b33ee6c44113fb8dbecd5a156226ab98eed780a2aa7f11e534c8bcb` | [source](https://raw.githubusercontent.com/LineageOS/android_bionic/998f94cdcddfd9b5134bbdaf4b0752156fd89ab4/libc/arch-common/bionic/crtbrand.S) |

## Bounded ELF observations

The sample comprises 20 blobs totaling 46851828 bytes. The recorded Android-note API levels are {None, 28, 29, 30, 31}. `None` means no matching Android API note was observed, not API zero or a known origin.

| Android-note API | Sample count |
| --- | ---: |
| None (absent) | 1 |
| 28 | 3 |
| 29 | 1 |
| 30 | 13 |
| 31 | 2 |

No sampled blob carries API 33 (Android 13). These sampled legacy vendor blobs are not proven to be Android-13-origin and are not proven compatible with hybris-20.0. Neither an older note nor a missing note alone establishes incompatibility: compatibility remains unqualified, rather than disproved.

### Per-blob identity and upstream bytes

| Role / hardware role | Path | Size (bytes) | SHA-256 | android_note_api | Upstream bytes |
| --- | --- | ---: | --- | --- | --- |
| vendor / graphics | `proprietary/vendor/lib64/egl/libEGL_adreno.so` | 39864 | `9d5ae7e33ed39f69fecf3c7a6121602155959aa98714f01b214074ec64485b48` | 30 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib64/egl/libEGL_adreno.so) |
| vendor / graphics | `proprietary/vendor/lib64/egl/libGLESv2_adreno.so` | 3525152 | `c311a164399d8e56b8f97dbb0ebede4ee7bca9c40a3af1aa4edda5626a9cd228` | 30 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib64/egl/libGLESv2_adreno.so) |
| vendor / graphics | `proprietary/vendor/lib/egl/libEGL_adreno.so` | 21536 | `3d9f8eabf49631f8f6cf604589762d5c0fc56c0404e29ad0d3a7a53498fe4132` | 30 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib/egl/libEGL_adreno.so) |
| vendor / graphics | `proprietary/vendor/lib/egl/libGLESv2_adreno.so` | 2486308 | `5d3c64a4c04f7d3a8ee6c8e6ff4abb2b53e7dc4ab4ac8bcdc8ae46fd4da95a00` | 30 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib/egl/libGLESv2_adreno.so) |
| vendor / graphics | `proprietary/vendor/lib64/libgsl.so` | 2129944 | `a8b64fc9b4f18778c03cbeb1750fe31cf7cff5b8c1607398eb049d662355cef7` | 30 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib64/libgsl.so) |
| vendor / graphics | `proprietary/vendor/lib/libgsl.so` | 1957612 | `2ccc1d58dc0adcce44b818affe213b0af3b59de35e118c600520b4c31b0d905f` | 30 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib/libgsl.so) |
| vendor / camera | `proprietary/vendor/lib/libmmcamera2_sensor_modules.so` | 1113468 | `40432d96c7ebb47b26975314261f466cb045ecae541eff09c451139632505d46` | 31 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib/libmmcamera2_sensor_modules.so) |
| vendor / camera | `proprietary/vendor/lib/libmmcamera2_mct.so` | 136104 | `23847b1bf15071c85e356cf9fcb8f431d3503d66489b91b755beef84aed87c5a` | 31 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib/libmmcamera2_mct.so) |
| vendor / audio | `proprietary/vendor/lib/libacdbloader.so` | 95460 | `f8ff8f87f525d31a433da6484e837cda4a5bda2d4ff0328856c6bbab386e9cc5` | 30 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib/libacdbloader.so) |
| vendor / audio | `proprietary/vendor/lib/libqtigef.so` | 12308 | `949ee5b46b77cab029ab47e19bfdbb77929acd4ca2e4c2b8f4972db535e78434` | 30 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib/libqtigef.so) |
| vendor / sensors | `proprietary/vendor/lib64/sensors.ssc.so` | 296264 | `c99afd9456e4e53236228da67d5891e849a36f2e2ec134247a879b757b0cb6ca` | 30 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib64/sensors.ssc.so) |
| vendor / sensors | `proprietary/vendor/bin/sensors.qti` | 243400 | `234d20fcecbe0d768d74598ade99bba0cf07e66937a5aca7ff5572482754902e` | 30 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/bin/sensors.qti) |
| vendor / fingerprint | `proprietary/vendor/lib64/hw/fingerprint.sdm660.so` | 68488 | `8a811d1e7f277af0e68c0b774adcb6a08cbfca7c59e633d453b31f62970d1699` | 28 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib64/hw/fingerprint.sdm660.so) |
| vendor / fingerprint | `proprietary/vendor/lib64/hw/fingerprint.fpc.default.so` | 200912 | `d116e82c745ae29cccb324bb1a6b88edead7c886cca4ef9641e458ed3fd1bbfb` | 28 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib64/hw/fingerprint.fpc.default.so) |
| vendor / fingerprint | `proprietary/vendor/lib64/hw/fingerprint.goodix.default.so` | 10160 | `a12c5dccdbcbab69003e748250f4fe417fcd14e638dab8af75766a566bcde486` | None | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib64/hw/fingerprint.goodix.default.so) |
| vendor / IR | `proprietary/vendor/lib64/hw/consumerir.lirc.sdm660.so` | 68440 | `102fc37c6905b07987386af9e5c8601748bfffe02db5f183b4a6e0459aa04d22` | 28 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib64/hw/consumerir.lirc.sdm660.so) |
| vendor / IR | `proprietary/vendor/lib64/hw/consumerir.spi.sdm660.so` | 15520 | `9a6901eb0bd4f2b231be8caf7ba0fc02b8c02ebdd439cc8cc6ad9dfa15d3c18b` | 29 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib64/hw/consumerir.spi.sdm660.so) |
| vendor / radio | `proprietary/vendor/bin/hw/qcrild` | 11928 | `e8122c4e2a045ab6aa8d2c29ba276db90c5166f89d2e4b01da13880c6fb6dc77` | 30 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/bin/hw/qcrild) |
| vendor / radio | `proprietary/vendor/lib64/libqcrilFramework.so` | 765160 | `9eff6f3463430759d50c09a6e6cc09850c6f243df286bb777a6f0705d6677356` | 30 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib64/libqcrilFramework.so) |
| vendor / radio | `proprietary/vendor/lib64/libril-qc-hal-qmi.so` | 33653800 | `702514120db6e3db096911fa97d04cf7e870280e538f50b7efa6d693da5b9f38` | 30 | [bytes](https://raw.githubusercontent.com/xiaoleGun/android_vendor_xiaomi_wayne-4.19/ee06a2e37993065cda8e2b465ffb718d78affe7f/proprietary/vendor/lib64/libril-qc-hal-qmi.so) |

### Direct dependency and symbol-version observations

These are static `DT_NEEDED` names and observed version names, not a resolved transitive dependency graph or proof that hybris supplies the required symbols and linker namespaces. The original readelf output remains in the ELF evidence JSON; no ELF was loaded for this report.

| Path | Direct DT_NEEDED | Observed symbol-version names |
| --- | --- | --- |
| `proprietary/vendor/lib64/egl/libEGL_adreno.so` | `libadreno_utils.so`, `libgsl.so`, `libcutils.so`, `libdl.so`, `libz.so`, `liblog.so`, `libc++.so`, `libc.so`, `libm.so` | `LIBC`, `LIBC_P`, `LIBLOG` |
| `proprietary/vendor/lib64/egl/libGLESv2_adreno.so` | `libadreno_utils.so`, `libgsl.so`, `libllvm-glnext.so`, `libcutils.so`, `libdl.so`, `libz.so`, `liblog.so`, `libc++.so`, `libc.so`, `libm.so` | `LIBC`, `LIBC_N`, `LIBC_P`, `LIBLOG` |
| `proprietary/vendor/lib/egl/libEGL_adreno.so` | `libadreno_utils.so`, `libgsl.so`, `libcutils.so`, `libdl.so`, `libz.so`, `liblog.so`, `libc++.so`, `libc.so`, `libm.so` | `LIBC`, `LIBC_N`, `LIBC_P`, `LIBLOG` |
| `proprietary/vendor/lib/egl/libGLESv2_adreno.so` | `libadreno_utils.so`, `libgsl.so`, `libllvm-glnext.so`, `libcutils.so`, `libdl.so`, `libz.so`, `liblog.so`, `libc++.so`, `libc.so`, `libm.so` | `LIBC`, `LIBC_N`, `LIBC_P`, `LIBLOG` |
| `proprietary/vendor/lib64/libgsl.so` | `libcutils.so`, `liblog.so`, `libz.so`, `libsync.so`, `libion.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC`, `LIBC_N`, `LIBC_P`, `LIBLOG`, `LIBSYNC` |
| `proprietary/vendor/lib/libgsl.so` | `libcutils.so`, `liblog.so`, `libz.so`, `libsync.so`, `libion.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC`, `LIBC_N`, `LIBC_P`, `LIBLOG`, `LIBSYNC` |
| `proprietary/vendor/lib/libmmcamera2_sensor_modules.so` | `libcutils.so`, `libmmcamera2_mct.so`, `libz.so`, `libxml2.so`, `libmmcamera_dbg.so`, `liblog.so`, `libmmcamera_pdaf.so`, `libmmcamera_pdafcamif.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC`, `LIBC_N`, `LIBLOG` |
| `proprietary/vendor/lib/libmmcamera2_mct.so` | `liblog.so`, `libcutils.so`, `libmmcamera_dbg.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC`, `LIBC_N`, `LIBLOG` |
| `proprietary/vendor/lib/libacdbloader.so` | `libcutils.so`, `libutils.so`, `liblog.so`, `libaudcal.so`, `libtinyalsa.so`, `libacdbrtac.so`, `libadiertac.so`, `libacdb-fts.so`, `libion.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC`, `LIBLOG` |
| `proprietary/vendor/lib/libqtigef.so` | `liblog.so`, `libcutils.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC`, `LIBLOG` |
| `proprietary/vendor/lib64/sensors.ssc.so` | `libutils.so`, `libcutils.so`, `liblog.so`, `libhardware.so`, `libsensor1.so`, `libsensor_reg.so`, `libdiag.so`, `libpower.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC`, `LIBLOG` |
| `proprietary/vendor/bin/sensors.qti` | `libdiag.so`, `liblog.so`, `libcutils.so`, `libqmi_common_so.so`, `libqmi_cci.so`, `libqmi_encdec.so`, `libqmi_csi.so`, `libsensor1.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC`, `LIBC_P`, `LIBLOG` |
| `proprietary/vendor/lib64/hw/fingerprint.sdm660.so` | `liblog.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC`, `fingerprint.default.so` |
| `proprietary/vendor/lib64/hw/fingerprint.fpc.default.so` | `liblog.so`, `libutils.so`, `libcutils.so`, `libhidlbase.so`, `libhidltransport.so`, `android.hardware.biometrics.fingerprint@2.1.so`, `com.fingerprints.extension@1.0.so`, `libQSEEComAPI.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC`, `LIBC_N`, `fingerprint.fpc.default.so` |
| `proprietary/vendor/lib64/hw/fingerprint.goodix.default.so` | `libcutils.so`, `libc.so`, `libc++.so`, `libbase.so`, `libdl.so`, `libhardware.so`, `libcrypto.so`, `libgf_hal.so`, `libgf_ca.so`, `libvendor.goodix.hardware.fingerprint@1.0.so`, `libvendor.goodix.hardware.fingerprint@1.0-service.so`, `libm.so`, `liblog.so` | `LIBC`, `LIBLOG` |
| `proprietary/vendor/lib64/hw/consumerir.lirc.sdm660.so` | `liblog.so`, `libcutils.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC`, `consumerir.default.so` |
| `proprietary/vendor/lib64/hw/consumerir.spi.sdm660.so` | `liblog.so`, `libcutils.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC`, `LIBC_N`, `LIBLOG` |
| `proprietary/vendor/bin/hw/qcrild` | `libcutils.so`, `liblog.so`, `libril-qc-hal-qmi.so`, `libhardware_legacy.so`, `libutils.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC`, `LIBLOG` |
| `proprietary/vendor/lib64/libqcrilFramework.so` | `libdiag.so`, `liblog.so`, `qtimutex.so`, `libril-qc-logger.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC` |
| `proprietary/vendor/lib64/libril-qc-hal-qmi.so` | `libhidlbase.so`, `vendor.qti.hardware.radio.ims@1.0.so`, `vendor.qti.hardware.radio.ims@1.1.so`, `vendor.qti.hardware.radio.ims@1.2.so`, `vendor.qti.hardware.radio.ims@1.3.so`, `vendor.qti.hardware.radio.ims@1.4.so`, `vendor.qti.hardware.radio.ims@1.5.so`, `vendor.qti.hardware.radio.ims@1.6.so`, `vendor.qti.hardware.radio.ims@1.7.so`, `vendor.qti.hardware.radio.am@1.0.so`, `vendor.qti.hardware.radio.qcrilhook@1.0.so`, `vendor.qti.hardware.radio.uim@1.0.so`, `vendor.qti.hardware.radio.uim@1.1.so`, `vendor.qti.hardware.radio.uim@1.2.so`, `vendor.qti.hardware.radio.uim_remote_server@1.0.so`, `vendor.qti.hardware.radio.uim_remote_client@1.0.so`, `vendor.qti.hardware.radio.uim_remote_client@1.1.so`, `vendor.qti.hardware.radio.uim_remote_client@1.2.so`, `vendor.qti.hardware.radio.lpa@1.0.so`, `vendor.qti.hardware.radio.lpa@1.1.so`, `vendor.qti.hardware.radio.qtiradio@1.0.so`, `vendor.qti.hardware.radio.qtiradio@2.0.so`, `vendor.qti.hardware.radio.qtiradio@2.1.so`, `vendor.qti.hardware.radio.qtiradio@2.2.so`, `vendor.qti.hardware.radio.qtiradio@2.3.so`, `vendor.qti.hardware.radio.qtiradio@2.4.so`, `android.hardware.radio@1.0.so`, `android.hardware.radio.config@1.0.so`, `android.hardware.radio.config@1.1.so`, `android.hardware.radio.config@1.2.so`, `libqcrilFramework.so`, `android.hardware.secure_element@1.0.so`, `android.hardware.secure_element@1.1.so`, `android.hardware.secure_element@1.2.so`, `vendor.qti.hardware.radio.internal.deviceinfo@1.0.so`, `libdsutils.so`, `libcutils.so`, `liblog.so`, `libutils.so`, `qcrild_librilutils.so`, `libqmi_cci.so`, `libqmi_client_qmux.so`, `libdiag.so`, `libhardware_legacy.so`, `libqmiservices.so`, `librilqmiservices.so`, `libqmi_client_helper.so`, `libidl.so`, `libtime_genoff.so`, `libsqlite.so`, `libbinder.so`, `libmdmdetect.so`, `libperipheral_client.so`, `libril-qc-logger.so`, `android.hardware.radio@1.1.so`, `android.hardware.radio@1.2.so`, `android.hardware.radio@1.3.so`, `android.hardware.radio@1.4.so`, `android.hardware.radio@1.5.so`, `android.hardware.radio.deprecated@1.0.so`, `qtimutex.so`, `libprotobuf-cpp-full-3.9.1.so`, `libvndksupport.so`, `libbase.so`, `libz.so`, `libqdi.so`, `libnetmgr.so`, `libconfigdb.so`, `libxml.so`, `qtibus.so`, `libsystem_health_mon.so`, `libpdmapper.so`, `libpdnotifier.so`, `libxml2.so`, `libdsi_netctrl.so`, `libqdp.so`, `liblqe.so`, `vendor.qti.hardware.data.iwlan@1.0.so`, `vendor.qti.hardware.data.connection@1.0.so`, `vendor.qti.hardware.data.connection@1.1.so`, `libc++.so`, `libc.so`, `libm.so`, `libdl.so` | `LIBC`, `LIBC_DEPRECATED`, `LIBC_N`, `LIBC_O`, `LIBLOG` |

## What remains unqualified

- Full vendor payload coverage is not enumerated or qualified: only 20 sampled blobs were inspected. The saved Git tree is metadata, not a full byte inventory or inspection of every vendor file.
- Installed-vendor identity versus the upstream vendor tree has not been compared. An owner-reported ROM version is not a vendor-image digest or a file-by-file match.
- ABI and linker-namespace compatibility remain unqualified, including transitive dependencies, versioned symbols, source-built HAL closure and the actual kernel/firmware/userspace tuple.
- The owner reports a normal non-dynamic installed ROM layout. Do not import the xiaoleGun dynamic/retrofit build-tree partition model, logical-vendor mappings, fstab or partition rules. Upstream source settings do not establish the installed partition layout.

Additional unresolved items recorded in the unchanged lock appendix:

- Installed Android-13 vendor image identity, bytes and match against this upstream candidate are unverified; owner reports are not an image digest.
- The selected upstream device requires retrofit dynamic partitions, logical vendor, EROFS and rawdump metadata; owner reports a non-dynamic installed ROM. Do not import its fstab or partition rules.
- Mixed-generation blobs: observed Android ELF notes 28/29/30/31, one absent; no sampled platform note 33. A13 build declarations do not prove A13 byte origin or hybris compatibility.
- Complete transitive DT_NEEDED, symbol/namespace and source-built HAL closure (including legacy libhidltransport) remains unqualified against hybris-20.0.
- Captured kernel 4.19.325, actual installed firmware, KGSL/ION/camera/modem ABI and runtime hardware remain unqualified as a tuple.
- The existing selected source lock still mixes the A13 base with retired A10/4.4 donor pins. No manifest or production-audit policy is changed here.
- Extraction helper/tool closure, redistribution review, Android init/SELinux and authenticated rootfs rescue handoff remain unresolved.

## Next qualification gate

Review this candidate-only evidence before selecting a vendor lane. A future, separately authorized read-only comparison of installed-vendor identity and a complete ABI/dependency/namespace review are required before qualification can advance. Keep both production audits fail-closed; this report does not make any source or hardware lane ready.
