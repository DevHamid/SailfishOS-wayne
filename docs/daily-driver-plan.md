# Daily-driver plan — wayne (Mi 6X, SDM660) on SailfishOS

Status: **planning, not qualified.** No rootfs, no handset boot, `ready=false`.
This records the root-cause plan and the settled vendor-binding decision that came
out of the 2026-12-06 A15 pivot. Evidence: `docs/android-base-decision.md`,
`bsp/evidence/vendor-installed-identity.json`.

## Settled: which vendor the droid-hal builds against

**Decision: bind to the `lineageos-sdm660` `lineage-22.2` source tree**, not an
import of the phone's installed `miku` vendor. Reason: a Sailfish droid-hal is built
from a device+vendor **tree** (extract-files/extract_utils pull proprietary blobs and
the hybris adaptation builds against them). The installed miku vendor is
**feasibility evidence** that an API-35 HAL set runs on this hardware — it is not a
buildable tree and not a drop-in substitute.

Pinned lineage-22.2 source family (all verified HTTP 200, real commits):

| repo | commit | last commit (UTC) |
|---|---|---|
| android_device_xiaomi_wayne | `3aa96d1e1a5f3c12fdbda93b653d2e30159966e1` | 2026-09-24 |
| android_device_xiaomi_wayne-common | `42032a22249180fa88ac93ea68d73f3550c217cb` | 2026-09-27 |
| android_device_xiaomi_sdm660-common | `a1be222f513e198aa7603ab09071a1152fbfb6ae` | 2026-11-12 |
| proprietary_vendor_xiaomi_wayne | `d31c6f6243085d0fea6947d10f1d178ced2d2512` | 2026-09-25 |
| proprietary_vendor_xiaomi_wayne-common | `7d6fe29148fb8567fe6f1e6a05b12b8cb2b62cb0` | 2026-06-11 |
| proprietary_vendor_xiaomi_sdm660-common | `1d5bcb7a1460c9c924fa36c053a0ba08c5cb97b9` | 2026-08-29 |
| android_kernel_xiaomi_sdm660 | `0eaf76b319b586a7974036cbcdd1c1e8f35364bd` | 2026-06-11 |

(`android_vendor_xiaomi_wayne` 404s — the real repo is `proprietary_vendor_xiaomi_wayne`.)

### Critical nuance — the tree is NOT the phone's vendor

- The lineage-22.2 tree **builds most hybris-critical HALs from source** (audio@6.0,
  audio.primary.sdm660, camera.provider@2.4, mapper@3.0/4.0, gralloc.sdm660,
  composer) — it does **not** ship the miku API-35 binaries.
- Measured difference: upstream `proprietary/vendor/lib/hw/camera.sdm660.so` is
  **android_note API 29**; the phone's is **API 33**. Same filename, different blob.
  (`vulkan.adreno.so` matched at API 30 — same target, not byte-verified.)
- The sdm660 product requests `hwcomposer.qcom`, **not** the installed
  `hwcomposer.sdm660`. Camera provider + audio 6.0 are selected as **32-bit**; do not
  assume the phone's mixed-bitness inventory is identical.
- ⇒ An A15 branch label ≠ matching bytes/ABI. The tree is a **credible source
  baseline to qualify**, not a reproduction of the miku vendor.

### Extraction delegation repair staged; helper closure still blocked

The upstream Wayne shell wrappers target missing common `.sh` scripts. A small
[reviewed source patch and A15 route](../bsp/vendor-provenance-a15.md) now delegate
to `extract-files.py` from the common directory; setup uses
`--regenerate_makefiles`. It is not automatically applied to the still-mixed
manifest. Python helper/tool pins and complete list/fixup migration remain open;
`extraction-helper` is **not** cleared by the host delegation tests.

## Finish-line risk ranking (root blockers)

1. **Modem / RIL / IMS-VoLTE — HIGH (reduced by operator decision).** SDM660
   integrated modem + qcrild. Must load vendor firmware, bridge the radio HAL
   into oFono (`ofono-binder-plugin` + QTI ext), and resolve IMS without
   Android's framework. IPA compilation ≠ working rmnet data.
   **OPERATOR DECISION (2026-12-07, Ahmad): VoLTE is a NICE-TO-HAVE, not
   required.** Daily-driver calls use **CSFB (circuit-switched fallback)**.
   This lifts the "carrier-mandatory VoLTE" risk: the finish line is
   **data (rmnet/IPA) + SMS + CSFB calls working**; VoLTE/IMS is a later,
   optional enhancement, not a first-boot gate.
2. **Camera / hardware media — HIGH.** Mixed-bitness provider/backend/media-service,
   linker namespaces, gralloc buffer sharing, droidmedia/gst-droid API. A
   `provider@2.4` filename ≠ usable camera API.
3. **Graphics — the A5xx wall.** Adreno 512: Mesa Turnip **excludes A5xx**; Freedreno
   is not a rescue. Graphics goes through the **blob + hybris/gralloc** path
   (`hwcomposer`/`gralloc.sdm660` + libhybris), not an open GPU driver.
4. **Suspend/resume**, **audio routing**, **BT audio** — bring audio + proximity into
   the radio milestone, not a late multimedia phase. Test suspend early and repeatedly.

## First-boot critical path (before any HAL)

Verified boot image must run its **initramfs `/init`** (not the captured Android
`root=/dev/dm-0`/dm-verity path, which maps Android *system* p61, not Sailfish root) →
mount **userdata p64** → bind `/data/.stowaways/sailfishos` as new root → preserve
`/dev`,`/proc`,`/sys`,`/run`,`/data` → **exec ARM64 systemd as PID 1**. The project
deliberately rejects `root=`, `dm=`, `skip_initramfs`. Use physical userdata p64 +
vendor p62 (A-only, non-dynamic; never Mi A2's boot-p62). Encryption hard gate: the
initramfs does **not** decrypt FBE/FDE — if userdata is encrypted, install stays
blocked; never format as routine bring-up.

## Ranked next actions

1. **Finish manifest/dependency closure + vendor contract — PARTIAL, still blocked.**
   [Machine-readable inventory](../bsp/evidence/manifest-closure.json) now enumerates
   **1,156 required/conservative checkout paths**: all **1,141** declarations from
   the pinned base's `default.xml` + `snippets/lineage.xml` + `snippets/pixel.xml`,
   plus the selected Wayne/config/packaging/libhybris-child requirements. **612**
   repository/revision pairs resolved to real immutable commits; **544** remain
   explicitly unresolved. This is a declared sync superset, **not** a verified
   minimal build graph or `repo manifest -r`.
   - All seven already-selected `lineageos-sdm660` device/vendor/kernel pins were
     re-verified without changing them. `hardware/xiaomi` is an additional direct
     dependency from the pinned sdm660 `lineage.dependencies`.
   - Added only verified declarations to `manifests/wayne.xml`: the missing
     `proprietary_vendor_xiaomi_wayne`, `LineageOS/android_hardware_xiaomi`, and
     path-qualified pins for inherited `tools/extract-utils` and
     `prebuilts/extract-tools`. Tool pins do **not** qualify extraction/fixups.
   - **Hard source gap:** the base requests `sailfishos/droidmedia` `android15`,
     but its commits API returns **HTTP 422, no commit found** and its fetched
     branch list has no exact `android15`. `android15-cameraproxy` is observed,
     **not** silently substituted. This requires an explicit reviewed source choice.
   - The other **543** unresolved entries are native AOSP projects: **128** still
     have HTTP 429/503 resolution failures after a bounded cooldown/retry, and
     **415** were deliberately deferred after repeated native-host throttling.
     Every deferred entry identifies its real manifest-declaration fetch; none
     invents a revision-lookup URL/status or SHA. Resume at a host-accepted rate.
   - The requested `droid-hal-configs` `variants/device/lge/...` and probed Xiaomi/
     Wayne paths return **404**. Its complete, untruncated recursive Git tree has
     **no variants/Wayne/SDM660 registry**: this is the shared RPM config helper,
     not a device source manifest. The device config is the adaptation monorepo's
     `droid-config-wayne` layer, linked explicitly by the overlay.
   - Existing retired donor declarations/source-lock probes are intentionally
     retained as a **mixed overlay**; the evidence lists **11** exact active-vs-
     selected-lane mismatches and six integration gaps. Migrate these together,
     pin every inherited revision, finish recursive/transitive review, and resolve
     packaging/Android-major/version placement before materializing source closure.
     The auditor has no satisfiable evidence-only closure gate, so its
     `manifest-closure` blocker stays unchanged. **DO NOT sync/build this mixed
     overlay.** `ready=false`, `qualified_for_wayne=false`; vendor binding remains
     the pinned lineage-22.2 tree, with ELF/bitness/VINTF/firmware qualification open.
2. **Qualify the A15-capable helpers**: the config helper is now pinned to upstream
   `9dbdf14a36c784df1e0a2c4bba09b5bfe4768d75`, whose whitelist is
   `8|9|10|11|13|14|15|16` (not every integer 8–16). RPM/runtime integration remains
   untested. Pin current `droid-hal-device` (A15 `/apex`, bootstrap libs,
   `api-level.h`), `hybris-boot a16`, `hybris-patches hybris-22.2`; their verified
   candidate SHAs are in the inventory, not yet migrated into the mixed overlay.
   Resolve the missing `droidmedia android15` source explicitly (Action #1), rather
   than treating a non-resolving branch name as a usable pin.
3. **Apply the staged Wayne delegation patch and resolve Python extraction closure**
   before depending on blob regeneration; review all lists/fixups, not just wrappers.
4. **Qualify tooling + build the HAL/config/version/middleware RPM snapshot** (authorized
   build, no phone): hybris-hal/droidmedia outputs, signed adaptation RPMs + dev headers,
   inspected package file lists/deps/mount units.
5. **Compose + validate the headless rootfs** + matched boot/rescue bundle (authorized
   build, off-device): real aarch64 filesystem, executable systemd, complete initramfs,
   correct physical partitions, HAL/oFono initially masked, encrypted-data gate closed.
6. **Only then** authorize device preflight + first controlled headless boot (phone
   required, read-only backup/rollback first). The phone stays untouched until a genuinely
   bootable rootfs exists.

## Reference ports (archaeology, not donors)

- **sailfish-on-karatep** (SDM660, Sailfish, QTI ofono ext) — closest sibling; native
  radio reference.
- **sailfish-lavender** (Redmi Note 7, SDM660) — real droid-hal/config/kernel/boot
  sources; 2023 Sailfish 4.5 with partial BT/fingerprint, nonworking camera.
- **UBports Mi A2 jasmine-sprout (Halium-9)** — SDM660 HALs work without full Android
  framework (calls/data/SMS/WiFi/BT/camera marked working; VoLTE not); excludes Mi 6X.
- **UBports lavender/clover** — failure-mode references (clover modem-less).
- None is a complete daily-driver donor or an A15 binary baseline.

## Honest limits

"No bugs" is not a finite test. Translate to explicit feature/carrier/suspend/recovery/
regression acceptance criteria. A UI demo, green kernel build, signal icon, camera preview
or an LTE data session is **not** daily-driver qualification.
