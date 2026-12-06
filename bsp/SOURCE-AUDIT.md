# Wayne source-input audit: Android-10 candidate, not a qualified BSP

## Outcome and limits

The next prerequisite is a coherent source closure, not a URL for nonexistent wayne RPMs. `source-inputs.lock.json` records **reference inputs only**, with 10 repository/helper pins and 19 bounded source-file SHA256 probes. `scripts/audit_hal_sources` validates those coordinates and optionally hashes pre-staged probes without networking, syncing, building, writing a phone, or changing `rootfs/rootfs.lock.json`.

The audit deliberately retains an unconditional `manifest-closure` blocker: this version does not implement a complete `repo manifest -r` resolver. Removing other warnings cannot authorize a build. `ready` remains false even if a future static preflight passes. Neither source hashes nor parser tests establish HAL ABI compatibility or a boot result.

## Smallest evidenced candidate lane

Use Android **10 / hybris-17.1**, the archived SDM660 **4.4.247** kernel, and a newly reviewed **Android-10-compatible wayne vendor extraction** as one experimental lane. This is a source-engineering recommendation, not a known-working wayne tuple. The donor local manifest couples the SDM660/wayne-common sources and donor kernel; the kernel Makefile identifies 4.4.247.[10][17]

The base manifest repository has been resolved to `mer-hybris/android@f2ffbb25b3669c957848405688f614a5298f940c`. Its default is LineageOS 17.1, its AOSP remote uses `android-10.0.0_r41`, and it explicitly includes hybris-patches, hybris-boot, droidmedia, BusyBox and SELinux stubs. These project revisions still contain moving branches: pinning the manifest repository alone is **not** a resolved Android source closure.[1]

A real **A-only wayne-specific Android-10 source tree exists**: `LineageOS/android_device_xiaomi_wayne@40657c654df26903bf3afa55f181608138cae609` (`lineage-17.1`). Its BoardConfig inherits wayne-common; its product inherits `device/xiaomi/wayne-common/wayne.mk` and `vendor/xiaomi/wayne/wayne-vendor.mk`.[2][3] This is a better reconstruction reference than mechanically renaming jasmine_sprout. Its common device layer inherits SDM660 and vendor common product definitions; the SDM660 BoardConfig provides the Android CPU ABI, HWC2/gralloc1, VNDK, sepolicy and local kernel-source wiring absent from the present local skeleton.[4][5]

Do **not** silently replace the current standalone 4.19.325 boot workflow with this older lane. The current 4.19.325 + captured Android-15 vendor and this Android-10 + 4.4.247 candidate are distinct engineering tracks. No mixed ABI tuple was demonstrated by this audit. The archived donor image is already recorded as non-booting in `rootfs/upstream-sources.json`; none of its references constitute acceptance evidence.

### Exact reference pins

Full repository URLs, helper destinations, probe URLs and content digests are machine-readable in [source-inputs.lock.json](source-inputs.lock.json).

| Input | Repository | Commit |
|---|---|---|
| Base manifest | mer-hybris/android | f2ffbb25b3669c957848405688f614a5298f940c |
| A-only wayne device | LineageOS/android_device_xiaomi_wayne | 40657c654df26903bf3afa55f181608138cae609 |
| SDM660 device common | SailfishOS-MI-A2/android_device_xiaomi_sdm660-common | 0be0d6ae0d709254ae6d157d83994e925aef5278 |
| Wayne device common | SailfishOS-MI-A2/android_device_xiaomi_wayne-common | cc45c4986a55cafe441f7959803b7828e5ed712a |
| SDM660 vendor common | SailfishOS-MI-A2/android_vendor_xiaomi_sdm660-common | 9f043ac4155a35c960090ee818e811dce0471ffd |
| Wayne vendor common | SailfishOS-MI-A2/android_vendor_xiaomi_wayne-common | bd4ea2b3a2765ea19bbf8a80f07f2f28e99bbe02 |
| Kernel | SailfishOS-MI-A2/android_kernel_xiaomi_sdm660 | 23caa3a67c005f0ed156bc98ad2f3f0bc3c28907 |
| HAL helper | SailfishOS-MI-A2/droid-hal-device | 239ee47603e0c9030f23ec5aae6452673241302f |
| Config helper | mer-hybris/droid-hal-configs | c8280ec75ca7e2fe412918089be066555f87fb4c |
| Version helper | mer-hybris/droid-hal-version | 8f869d7aa4e7d541f14c63afed71589d45939197 |

### Vendor is an engineering task, not a missing credential

The LineageOS wayne-specific proprietary list contains only `vendor/etc/MIUI_DualCamera_watermark.png`; the bulk HAL inputs are expected through common inheritance.[7][5] That does **not** mean all vendor compatibility is solved: produce and inspect the generated wayne vendor makefiles and their common dependencies against the chosen Android-10 extraction.

Do not uncomment the archived `android_vendor_xiaomi_wayne@bc15cac572d7166db9a7660597fff2004adb8dfa` (`hybris-16.0`) beside the newer common vendor without review. A literal `PRODUCT_COPY_FILES` destination comparison found 817 distinct destinations in this old wayne makefile, 783 in the hybris-17.1 wayne-common makefile, and **759 overlapping destinations**. This is an overlapping bulk vendor tree, not merely the small wayne-specific watermark delta.[8][9] Counts are lexical source-audit observations, not a Make evaluation or proof every duplicate has different bytes. Review binary hashes, ELF dependencies, VINTF/VNDK assumptions, extraction provenance and redistribution terms before accepting blobs. Firmware source and snapshot digest remain unresolved.

## Bounded scaffold repairs after the source audit

Follow-up scope: remove objectively invalid constructs, **not** reconstruct or qualify the Android product. The real A-only wayne product inherits wayne-common product and vendor inputs, while its BoardConfig separately includes common board configuration.[2][3] Those inputs cannot be imported indiscriminately: the pinned common BoardConfig selects a different kernel default and vendor includes, while the current manifest still selects the custom 4.19 lane.[18]

Implemented in the local scaffold:

- Removed the `installable_zip` definition entirely, not a definition with value 0. This preserves the pinned helper's existence-based semantics and leaves updater packaging disabled.[11]
- Removed BoardConfig from `inherit-product` and removed both RPM specs from Android product inheritance. Kept the real `wayne.mk -> device.mk` product relationship.
- Removed the nonexistent `device/xiaomi/wayne/kernel-modules:root/lib/modules` copy input without inventing an empty directory or copying unrelated modules. Module packaging remains tied to future reviewed build outputs.
- Corrected only `TARGET_KERNEL_SOURCE` to the workspace path `kernel/xiaomi/sdm660`, as demonstrated by the common board source; this is not a kernel-selection change.[4]

The current `adios-wayne` branch, `vendor/wayne-oss-perf_defconfig`, manifest tuple, 4.19 workflow, partition sizes/map, boot arguments, hardware properties and every rescue/init source remain unchanged. No common inheritance, vendor makefile, module payload, Android fstab or helper checkout was manufactured. Full reconstruction is deferred until the vendor/kernel decision and source closure are reviewed. Existing guessed HAL module names and init service assumptions are **not** made trustworthy by these syntax repairs.

Four focused regression tests were run failing before their respective repairs, then passing. Integration assertions now require those five repaired audit IDs to be absent while retaining common-inheritance, product-base, source-layout, kernel-lane, vendor, firmware and manifest-closure blockers. Installer mutation tests explicitly inject definitions with values 0, false and 1, so the original safety guard remains exercised. The audit implementation and both lock files were not loosened or changed; `ready` remains false.

## Concrete local blockers and patch ordering

The following is the original source-audit ordering. The bounded invalid-construct removals described above are now complete; full product reconstruction and all qualification work below remain outstanding.

1. **Replace the synthetic Android product skeleton with a reviewed A-only wayne layer.** Use the pinned wayne tree as the reference, preserve existing rescue/early-init source separately, and inherit wayne-common BoardConfig/product layers. Remove `inherit-product` of BoardConfig and both RPM `.spec` files. `TARGET_KERNEL_SOURCE` must be the workspace path `kernel/xiaomi/sdm660`, not a Git URL; the reference common BoardConfig demonstrates this.[2][3][4] Reconcile the selected kernel's `wayne_defconfig`, boot header offsets and actual captured partition sizes; do not overwrite hardware evidence with donor guesses. Remove the nonexistent `device/xiaomi/wayne/kernel-modules` copy source. Replace guessed `gralloc.default`/`hwcomposer.default` and hand-written qcrild services with the chosen source tree's actual HAL/init/module definitions rather than treating panel/SoC identity as module-name evidence.

2. **Create a real Android fs_mgr fstab input, distinct from Sailfish/Linux fstab.** The source wayne fstab is explicitly non-A/B and defines separate recovery mounts; it also contains `fileencryption=ice` for userdata.[6] Do not copy this into `droid-config-wayne/sparse/etc/fstab.wayne` or remove encryption flags to make a preflight pass. Dhd derives units from built Android `root/fstab*`, `root/*.rc` and vendor fstabs, and skips `/data` in that conversion.[11] Current handset encryption gates remain independent and unchanged.

3. **Resolve packaging layout before syncing/building.** Current `manifests/wayne.xml` clones this entire monorepo at `rpm/`, which leaves the HAL spec at `rpm/droid-hal-wayne/droid-hal-wayne.spec` and no `rpm/dhd`. Supply separate packaging repositories or implement explicit monorepo staging into the standard paths: `rpm/droid-hal-wayne.spec`, `rpm/dhd/`, `hybris/droid-configs/`, and `hybris/droid-hal-version-wayne/`. These locations are used by the donor manifest and helper tooling.[10][12] A nested `.gitmodules` file is not a checked-out helper or an actual superproject gitlink. Materialize each helper at its pinned commit; the config helper is completely missing locally. Add the wayne version spec with `%define device wayne`, `%define rpm_device wayne` and the pinned version include, following the donor version spec's structure without copying device feature claims blindly.[13][14]

4. **Keep all installers disabled until separately reviewed.** Remove the `installable_zip` definition entirely for a source/RPM-only phase; **setting it to 0 does not disable it**, because this helper tests whether the macro exists (`%if 0%{?installable_zip:1}`).[11] Do not copy donor flash-partition or slot-switching hooks: the donor file maps `boot` to `mmcblk0p62`.[16] Preserve wayne **boot p58, recovery p59, vendor p62, userdata p64**, A-only. The source audit rejects active A/B/recovery-as-boot/slotselect settings and the donor boot mapping; it is a conservative scaffold lint, not exhaustive installer validation.

5. **Close source revisions and patch history before an expensive Actions build.** Expand the pinned base manifest and included `snippets/lineage.xml`, resolve all project commits plus submodules, add the wayne product and packaging stage, and inspect transitive board/product includes (including `device/qcom/sepolicy-legacy-um`). Preserve the resulting `repo manifest -r`, helper SHAs and patch digests. The HADK FAQ requires hybris-17.1 patches analogous to hybris-16, `TEMPORARY_DISABLE_PATH_RESTRICTIONS=true`, SELinux enabled/permissive, and Android-10 config/SELinux integration; audit actual init/service-manager/linker-namespace files instead of assuming the three local sparse files are sufficient.[15] This source audit has not certified the branch closure or reproduced patch application.

6. **Only after the source and SDK prerequisites are reviewed, build our own RPMs on standard GitHub Actions.** First use the Android build environment for the selected product's `hybris-hal`/`droidmedia` outputs and preserve resolved config and artifact provenance. Then use matching Sailfish tooling + aarch64 target for `rpm/dhd/helpers/build_packages.sh --droid-hal`, `--configs`, required middleware/graphics packages as needed, and `--version`. These are supported helper entry points; `--gg` groups droidmedia/gst-droid/gmp-droid/audioflingerglue, so select packages deliberately rather than invoking every optional GUI component for headless boot.[11][12] Inspect actual RPM file lists and dependencies; build a complete dependency solution, sign reviewed RPMs with project-controlled signing infrastructure, record exact NEVRAs/URLs/digests/keys and repository metadata, then feed that produced adaptation snapshot into the existing rootfs lock. Neither a preexisting wayne feed nor an operator-supplied mystery RPM URL is a prerequisite. No CI was dispatched here.

## Running the delivered audit

Python 3.9+; standard library only:

```sh
python3 scripts/audit_hal_sources
python3 scripts/audit_hal_sources --source-cache /path/to/pre-staged-probes
python3 -m pytest -q tests/test_hal_source_audit.py
```

Each probe's `cache_path`, immutable source URL and SHA256 are in the reference lock. Downloading is deliberately outside this tool; no network-capable import, subprocess execution, `repo sync`, SDK launch or build action is used by the audit. Cache entries are limited to 1 MiB each and cannot escape the supplied cache directory. Missing/changed/redirected probes fail closed. Exit **2** means blockers or invalid inputs, not a failed compile. The audit cannot qualify or rewrite the rootfs lock.

The real fetched probe cache for this investigation was `/opt/data/cache/scratch/wayne-hal-upstream`; its absolute location is evidence for this session, not a portable build dependency. A real run verified all **19** probe hashes and returned exit **2**, `lock_valid=true`, `ready=false`, and source/layout/vendor/firmware/closure blockers. The new suite was exercised RED then GREEN (27 tests); full-repository regression results are reported with the handoff. No local kernel, HAL or rootfs build, phone access, push, release, or workflow dispatch occurred.

## Sources

[1] https://raw.githubusercontent.com/mer-hybris/android/f2ffbb25b3669c957848405688f614a5298f940c/default.xml
[2] https://raw.githubusercontent.com/LineageOS/android_device_xiaomi_wayne/40657c654df26903bf3afa55f181608138cae609/BoardConfig.mk
[3] https://raw.githubusercontent.com/LineageOS/android_device_xiaomi_wayne/40657c654df26903bf3afa55f181608138cae609/device.mk
[4] https://raw.githubusercontent.com/SailfishOS-MI-A2/android_device_xiaomi_sdm660-common/0be0d6ae0d709254ae6d157d83994e925aef5278/BoardConfigCommon.mk
[5] https://raw.githubusercontent.com/SailfishOS-MI-A2/android_device_xiaomi_wayne-common/cc45c4986a55cafe441f7959803b7828e5ed712a/wayne.mk
[6] https://raw.githubusercontent.com/LineageOS/android_device_xiaomi_wayne/40657c654df26903bf3afa55f181608138cae609/rootdir/etc/fstab.qcom
[7] https://raw.githubusercontent.com/LineageOS/android_device_xiaomi_wayne/40657c654df26903bf3afa55f181608138cae609/proprietary-files.txt
[8] https://raw.githubusercontent.com/SailfishOS-MI-A2/android_vendor_xiaomi_wayne/bc15cac572d7166db9a7660597fff2004adb8dfa/wayne-vendor.mk
[9] https://raw.githubusercontent.com/SailfishOS-MI-A2/android_vendor_xiaomi_wayne-common/bd4ea2b3a2765ea19bbf8a80f07f2f28e99bbe02/wayne-common-vendor.mk
[10] https://raw.githubusercontent.com/SailfishOS-MI-A2/local_manifests/bf73f2e3dad55c59512a123acb633f4413eda53b/jasmine_sprout.xml
[11] https://raw.githubusercontent.com/SailfishOS-MI-A2/droid-hal-device/239ee47603e0c9030f23ec5aae6452673241302f/droid-hal-device.inc
[12] https://raw.githubusercontent.com/SailfishOS-MI-A2/droid-hal-device/239ee47603e0c9030f23ec5aae6452673241302f/helpers/build_packages.sh
[13] https://raw.githubusercontent.com/mer-hybris/droid-hal-configs/c8280ec75ca7e2fe412918089be066555f87fb4c/droid-configs.inc
[14] https://raw.githubusercontent.com/SailfishOS-MI-A2/droid-hal-version-jasmine_sprout/3aa4ed076440ce90c5a744d17b710ed5b378ebfd/rpm/droid-hal-version-jasmine_sprout.spec
[15] https://raw.githubusercontent.com/mer-hybris/hadk-faq/master/README.rst
[16] https://raw.githubusercontent.com/SailfishOS-MI-A2/droid-config-jasmine_sprout/c4ef076f0cf5008cb59a370ed1086eacada2bdca/sparse/var/lib/flash-partition/device-info
[17] https://raw.githubusercontent.com/SailfishOS-MI-A2/android_kernel_xiaomi_sdm660/23caa3a67c005f0ed156bc98ad2f3f0bc3c28907/Makefile
[18] https://raw.githubusercontent.com/SailfishOS-MI-A2/android_device_xiaomi_wayne-common/cc45c4986a55cafe441f7959803b7828e5ed712a/BoardConfigCommon.mk
