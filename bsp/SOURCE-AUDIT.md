# Wayne source-input audit: pinned candidate, not a qualified BSP

## Outcome and limits

The local manifest now declares immutable inputs for the **Android 10 / hybris-17.1 / archived SDM660 4.4.247** reference lane. This is not a known-working Wayne tuple, a complete Android source lock, or permission to build. `source-inputs.lock.json` remains `reference-only` and `qualified_for_wayne=false`; the rootfs lock is untouched.

There are **20 source identities and 32 bounded content probes**, including the libhybris wrapper's separately identified child gitlink. The original ten identities were already commit-pinned; this change adds the named shared/platform and packaging inputs and replaces the local manifest's floating branches. A successful raw-file fetch establishes those bytes at that commit, not compatibility of today's shared project tip with the historical Android lane.

The audit remains offline and read-only. It always retains `manifest-closure` and `kernel-abi`, and never sets `ready=true`. A complete, reviewed `repo manifest -r`, transitive gitlinks/patch application, Android-10 vendor inputs, firmware provenance and ABI qualification are still missing. No full Android `repo sync`, SDK execution, local HAL/kernel/rootfs build, CI dispatch, release, push or phone access was performed.

## What changed

### Product and kernel source declarations

`manifests/wayne.xml` now names the real A-only Wayne product, `LineageOS/android_device_xiaomi_wayne@40657c654df26903bf3afa55f181608138cae609`, rather than a TODO for a nonexistent repository. Its pinned BoardConfig includes Wayne-common; its product inherits Wayne-common and `vendor/xiaomi/wayne/wayne-vendor.mk`; its Android fs_mgr fstab retains `fileencryption=ice`.[2][3][6]

The common device/vendor trees and reference kernel are pinned to the identities already recorded in the lock. **The manifest's kernel selection changes from floating custom `adios-wayne` to the archived 4.4.247 reference commit.** This makes the candidate manifest agree with the reference lock; it does not qualify that kernel or replace the independently proven 4.19 boot lane. No workflow, local BoardConfig, boot arguments, partition map or rescue code was changed. The current local scaffold still selects `adios-wayne` and `vendor/wayne-oss-perf_defconfig`; it must not be overlaid on this candidate as if the two lanes were interchangeable.

With a complete hash-verified cache and a matching manifest device pin, the audit reads the selected upstream BoardConfig, device product, top-level product and Android fstab rather than treating the inactive local skeleton as those source inputs. This clears `board-inheritance`, `product-base` and `android-fstab` only when their real pinned bytes are verified. Missing, changed or unverified cache inputs retain the conservative local-scaffold findings. The selected fstab remains subject to the A-only checks, and its encryption flags are not removed. Android init/SELinux/service-manager integration and preservation of this repository's authenticated rescue remain separate unresolved engineering gates. No fstab, vendor makefile or empty placeholder was manufactured to silence the audit.

### Explicit packaging layout

The packaging monorepo is fetched at **`adaptation/wayne`**, pinned to the remotely verified `DevHamid/SailfishOS-wayne@5456c55caf1c5fffd141b0f4900c341977becaa2`. It is no longer cloned at `rpm/`. Standard repo `linkfile` declarations place the existing source files/directories where the pinned helper expects them:

| Source in pinned monorepo | Android workspace destination |
|---|---|
| `droid-hal-wayne/droid-hal-wayne.spec` | `rpm/droid-hal-wayne.spec` |
| `droid-config-wayne/rpm` | `hybris/droid-configs/rpm` |
| `droid-config-wayne/sparse` | `hybris/droid-configs/sparse` |
| `droid-config-wayne/patterns` | `hybris/droid-configs/patterns` |
| `droid-config-wayne/installroot` | `hybris/droid-configs/installroot` |

Independent, immutable helper **checkout declarations** populate:

- `rpm/dhd`: `SailfishOS-MI-A2/droid-hal-device@239ee47603e0c9030f23ec5aae6452673241302f`.
- `hybris/droid-configs/droid-configs-device`: `mer-hybris/droid-hal-configs@c8280ec75ca7e2fe412918089be066555f87fb4c`.
- `hybris/droid-hal-version-wayne/droid-hal-version`: `mer-hybris/droid-hal-version@8f869d7aa4e7d541f14c63afed71589d45939197`.

These resolve the HAL/config placement declarations, not a complete source tree or a build. A separate bounded placement check at `/opt/data/cache/scratch/wayne-hal-placement-check` fetched all three real helpers at their exact commits, extracted the packaging directories with `git archive` from the remotely verified packaging commit, applied the declared links, verified locked helper/spec/pattern hashes and confirmed every required include/tool path exists. It also confirmed that the Wayne version spec is absent. No upstream script was executed. No `repo sync` or submodule update ran. `.gitmodules` text is not treated as a populated helper. The offline audit itself still checks declarations and bounded cache files, not these external checkouts. The HAL spec still leaves `installable_zip` entirely undefined; setting it to 0 would activate the helper's existence-based installer branch.[11][12]

### Wayne release-identity/version packaging (authored locally, staging still blocked)

`droid-hal-version-wayne/rpm/droid-hal-version-wayne.spec` now supplies a newly authored Wayne identity wrapper, with explicit `device=wayne`, `rpm_device=wayne`, `vendor=xiaomi`, `rpm_vendor=xiaomi`, `vendor_pretty=Xiaomi` and `device_pretty=Mi 6X`. The config spec now makes the same RPM-side device/vendor identities explicit rather than relying on the helper defaults. The version wrapper includes only `droid-hal-version/droid-hal-version.inc`; it does not import the donor's LED/native-vibrator feature macros, install hooks, partition map or other unqualified hardware claims.[14]

The existing helper declaration remains pinned to `mer-hybris/droid-hal-version@8f869d7aa4e7d541f14c63afed71589d45939197`. Its source declares the adaptation version package, a documentation subpackage and generated `/etc/hw-release`; its default `Version: 0.0.1` is **not** the Sailfish OS release. The local release counter is time-derived and the non-OBS flavour is `unknown`. No OS release, NEVRA, RPM, helper checkout or device result has been invented. `sailfish-version` remains the separate OS release-identity package. Optional macro absence avoids existence-based feature enablement; the helper's unconditional dependencies still require target-side review. See [the wrapper source contract and staging instructions](../droid-hal-version-wayne/README.md).

This clears **exactly `version-spec`**, the local source-absence check. The pinned packaging commit `5456c55caf1c5fffd141b0f4900c341977becaa2` still does not contain this new source. Therefore `manifest-version` and the unresolved *published* version-source item remain legitimate blockers. No manifest, lock, probe receipt/cache or audit implementation was changed. The audit currently checks a parent project at `hybris/droid-hal-version-wayne`; a future reviewed monorepo link layout must be validated explicitly, not hidden by a dummy project declaration. The correct eventual spec destination remains `hybris/droid-hal-version-wayne/rpm/droid-hal-version-wayne.spec`, alongside the independent helper checkout.

The scoped source-contract tests were exercised RED/GREEN (missing wrapper, then missing explicit config RPM identity), verify the exact identity-only contract, compare the complete findings before/after adding the authored spec, and prove the CLI stays fail-closed without mutating either lock. Actual full-suite output after this addition: **95 passed, 54 subtests passed in 2.27s**. The real offline command `python scripts/audit_hal_sources --source-cache /opt/data/cache/scratch/wayne-hal-closure-upstream` returned **exit 2**, `lock_valid=true`, `verified_probes=32`, `ready=false`, `source_preflight_passed=false`, `network=none`, with **10 blocker entries** (previous source-pin baseline: 11). Remaining IDs are `manifest-version`, `manifest-closure`, `kernel-abi`, `vendor-tuple`, `firmware-tuple` and five `unresolved` entries. RPM/rpmspec tooling was not installed here, so these are source-contract/parser tests, not real RPM macro evaluation, dependency solving or a build. No build, push, CI dispatch, release or phone access occurred.

**Next version-packaging orchestrator step:** review/integrate this authored source; only after explicit publication authorization, publish and verify the exact packaging commit, refresh its immutable pin/probes, add the real version-RPM link and extend the placement validator to bind it to those verified bytes. Preserve the blocked published-source state until that evidence exists, then evaluate the wrapper with qualified Sailfish target tooling before any separately authorized build. This supersedes the local-spec absence and authoring TODOs in the earlier baseline sections below; their publication, full manifest closure, vendor/firmware/ABI and product/rescue gates remain open.

### Shared project pins

Projects already present in the pinned base manifest or `snippets/lineage.xml` use path-qualified **`extend-project`** declarations rather than duplicate project entries. The base repository remains `mer-hybris/android@f2ffbb25b3669c957848405688f614a5298f940c`; the rest of its Android project revisions are not fully resolved.[1]

| Input | Repository | Commit |
|---|---|---|
| Hybris patches | mer-hybris/hybris-patches | 909f62c465f458655eedc0b5c3417f5440c42976 |
| Hybris boot | mer-hybris/hybris-boot | a456e5c89d1110da18314dc1f7a4b5712fc5279c |
| Droidmedia | sailfishos/droidmedia | f045c162b469a7a3b052023b11f8a37ea54d9e93 |
| Kernel checker | mer-hybris/mer-kernel-check | e6b57641e65b8cd88b9daa92e668a2f389a32a4d |
| Android BusyBox prebuilt source | mer-hybris/android_external_busybox_prebuilt | 43ddd0a269a817ea7d45e2622c685fb8a2b2fe66 |
| SELinux stubs | mer-hybris/android_external_selinux_stubs | e63ed1f44eda1673f003155cbdaf146063c871a2 |
| Legacy-UM policy | LineageOS/android_device_qcom_sepolicy | f8f8387170f4d153e0c25a76add08718da9eed5e |
| Libhybris packaging wrapper | mer-hybris/libhybris | 2b39e63191ad931a8440517f232a5f03beb692d3 |
| Libhybris child gitlink | sailfishos-mirror/libhybris | 02f9f62678ba2902d5fc0a180e0526525cca0a3b |

The libhybris wrapper is not the library source itself: the immutable Git tree API identifies a mode-160000 child at `libhybris`; `.gitmodules` names `https://github.com/sailfishos-mirror/libhybris.git`. The manifest requests `sync-s=true`, and the lock binds the child commit separately. This bounded observation does not close all other submodules or prove recursive sync works.

## Remaining engineering gates

1. Review the Android-10/4.4.247 candidate as a **separate lane** from the custom 4.19 kernel and captured Android-15 vendor. The audit now distinguishes a source-selection mismatch (`kernel-lane`, cleared) from actual compatibility (`kernel-abi`, still blocked).
2. Reconcile the real upstream Wayne product with the local authenticated rescue/early-init sources, partition-size evidence and Android init/SELinux configuration. Do not overwrite the known local rescue assets with donor assumptions merely to eliminate scaffold lint.
3. Author, review and publish Wayne version-package source, then pin and stage that exact commit. This worker's scope did not include creating a new version-package source directory.
4. Resolve the full base/included Android manifest and every transitive patch/submodule input, preserve `repo manifest -r`, and verify patch application before any expensive build. The named shared project pins are only a bounded subset.
5. Generate the Wayne-specific vendor makefiles from an Android-10-compatible extraction, inspect binary hashes, ELF dependencies, VINTF/VNDK expectations and redistribution terms. The archived `hybris-16.0` monolithic Wayne vendor remains excluded. Its 817 distinct literal copy destinations overlap the newer Wayne-common tree in 759 destinations; it is not a harmless watermark-only addition.[7][8][9]
6. Establish firmware provenance and qualify the kernel/userspace/vendor ABI. An Android-15 handset capture and the donor's non-booting release do not qualify this Android-10 tuple. Preserve A-only Wayne **boot p58, recovery p59, vendor p62, userdata p64**; never copy the donor boot-p62 flashing map.[16]
7. Only after source and independent SDK/target gates pass, authorize a standard-runner source/RPM build, preserve artifacts/provenance, inspect actual RPM contents/dependencies, sign a reviewed adaptation snapshot and supply exact NEVRAs, digests, keys and metadata to the rootfs lock. Missing Wayne RPMs are an engineering deliverable, not an operator credential request.

**Next orchestrator decision:** retain this pinned Android-10 candidate for source-only closure, assign the out-of-scope version-spec/product-rescue integration work, and choose an auditable Android-10 vendor extraction/provenance strategy. Do not dispatch a build or substitute the captured Android-15 blobs. If the project instead chooses the custom 4.19 lane, create a separately reviewed lock and ABI qualification plan rather than mixing this manifest with it.

## Verification

```sh
/opt/data/cache/scratch/sfos-test-env/bin/python -m pytest -q tests
/opt/data/cache/scratch/sfos-test-env/bin/python scripts/audit_hal_sources \
  --source-cache /opt/data/cache/scratch/wayne-hal-closure-upstream
```

The original immutable cache at `/opt/data/cache/scratch/wayne-hal-upstream` was not modified. The extended cache above contains its existing probes plus newly fetched immutable files; its absolute path is session evidence, not a portable source dependency. Every probe URL and SHA256 is in the lock. Cache paths are bounded, regular-file-only and cannot escape the selected directory.

RED/GREEN was exercised for the manifest/source bindings, reduced placement blockers, explicit kernel-ABI gate, per-role probe requirement, shared-project substitution rejection, libhybris gitlink consistency, fixed helper destinations, transport/recursion/duplicate guards, and hash-gated selected-product inspection including rejection of A/B fstab flags. Actual full-suite output: **91 passed, 54 subtests passed**. The real offline audit returned **exit 2**, `lock_valid=true`, `verified_probes=32`, `ready=false`, `source_preflight_passed=false`; blocker entries fell from **25 to 11** against the original checkout/cache.

Remaining structural/qualification IDs are `manifest-version`, `version-spec`, `manifest-closure`, `kernel-abi`, `vendor-tuple`, `firmware-tuple`, plus five explicit unresolved engineering items. Cleared declaration IDs are `manifest-floating`, `manifest-device`, `manifest-configs`, `manifest-rpm-layout`, `kernel-lane`, `hal-helper` and `configs-helper`; the verified selected product additionally clears `board-inheritance`, `product-base` and `android-fstab`. Without a verified source cache those three local-scaffold findings remain conservative blockers. Cleared helper IDs mean correct pinned declarations, not a completed full source checkout. Parser tests and source hashes are not an Android make evaluation, SDK target qualification, RPM build, rootfs or handset result.

## Immutable references

Full coordinates, helper destinations and content digests are in [source-inputs.lock.json](source-inputs.lock.json).

[1] https://raw.githubusercontent.com/mer-hybris/android/f2ffbb25b3669c957848405688f614a5298f940c/default.xml
[2] https://raw.githubusercontent.com/LineageOS/android_device_xiaomi_wayne/40657c654df26903bf3afa55f181608138cae609/BoardConfig.mk
[3] https://raw.githubusercontent.com/LineageOS/android_device_xiaomi_wayne/40657c654df26903bf3afa55f181608138cae609/device.mk
[6] https://raw.githubusercontent.com/LineageOS/android_device_xiaomi_wayne/40657c654df26903bf3afa55f181608138cae609/rootdir/etc/fstab.qcom
[7] https://raw.githubusercontent.com/LineageOS/android_device_xiaomi_wayne/40657c654df26903bf3afa55f181608138cae609/proprietary-files.txt
[8] https://raw.githubusercontent.com/SailfishOS-MI-A2/android_vendor_xiaomi_wayne/bc15cac572d7166db9a7660597fff2004adb8dfa/wayne-vendor.mk
[9] https://raw.githubusercontent.com/SailfishOS-MI-A2/android_vendor_xiaomi_wayne-common/bd4ea2b3a2765ea19bbf8a80f07f2f28e99bbe02/wayne-common-vendor.mk
[11] https://raw.githubusercontent.com/SailfishOS-MI-A2/droid-hal-device/239ee47603e0c9030f23ec5aae6452673241302f/droid-hal-device.inc
[12] https://raw.githubusercontent.com/SailfishOS-MI-A2/droid-hal-device/239ee47603e0c9030f23ec5aae6452673241302f/helpers/build_packages.sh
[14] https://raw.githubusercontent.com/SailfishOS-MI-A2/droid-hal-version-jasmine_sprout/3aa4ed076440ce90c5a744d17b710ed5b378ebfd/rpm/droid-hal-version-jasmine_sprout.spec
[16] https://raw.githubusercontent.com/SailfishOS-MI-A2/droid-config-jasmine_sprout/c4ef076f0cf5008cb59a370ed1086eacada2bdca/sparse/var/lib/flash-partition/device-info
