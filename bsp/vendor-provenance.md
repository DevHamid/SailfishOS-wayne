# Wayne vendor extraction and firmware provenance prerequisites

**Current selected lane: Android 15 / hybris-22.2 / lineage-22.2 / 4.19.325.**
Use [the A15 extraction route and remaining helper gate](vendor-provenance-a15.md).
The pinned candidate shell delegation is repaired by a small, separately applied
patch to the observed upstream wrappers; the Python helper/tool closure remains
unqualified and `extraction-helper` stays blocked. The source lock/manifest still
retain donor device/common pins pending full migration.

**Everything below is historical A13/donor recipe research and the legacy
checker interface, not current A15 execution or blob-selection guidance.**
Its old rejection of Android-15 captures does not override the current lane.

# Historical Android-13 / donor provenance plan

## Decision and current status

Keep **Android 13 / hybris-20.0 / device kernel 4.19.325 (reference donor kernel 4.4.247) / wayne_defconfig** as a source-only candidate, separate from the working custom 4.19 boot lane. This plan does not qualify that candidate. The source lock stays `reference-only`, `qualified_for_wayne=false`, with `vendor_android_version=null` and `firmware_snapshot_sha256=null`. The rootfs lock is not changed.

**Neither captured Android-15 blobs nor the archived hybris-16.0 monolithic Wayne vendor tree is accepted.** Do not rename either into this lane, inherit its generated makefile, or call a file-list hash a firmware snapshot hash. No compatible vendor extraction, firmware snapshot, trusted provenance packet or kernel/userspace ABI result has been obtained here.

Wayne is A-only. Preserve this map in every later receipt and installation review:

| Partition | Verified target identity |
|---|---|
| boot | `mmcblk0p58` |
| recovery | `mmcblk0p59` |
| vendor | `mmcblk0p62` |
| userdata | `mmcblk0p64` |

**Never import the Mi A2/jasmine_sprout donor's boot-p62 flashing map**, slot handling, recovery-as-boot assumptions or installer hooks. There are no flashing commands in this procedure. Kernel pin selection is not boot validation; retain off-device backups, authenticated rescue and a reviewed rollback path as separate gates before any eventual device test.

## Verified bounded source observations

The authoritative coordinates and SHA256 values are in [source-inputs.lock.json](source-inputs.lock.json). This addition appends **13 newly fetched immutable probes**, leaving all existing sources, pins, probes, lane fields and unresolved items unchanged. The total source lock now contains 45 probes. These are recipe bytes, not proprietary payloads.

| Role / repository | Immutable commit | Relevant observed inputs |
|---|---|---|
| `device_wayne` / LineageOS/android_device_xiaomi_wayne | `40657c654df26903bf3afa55f181608138cae609` | extraction/setup wrappers, proprietary list, dependencies, AndroidProducts.mk, device.mk |
| `device_wayne_common` / SailfishOS-MI-A2/android_device_xiaomi_wayne-common | `cc45c4986a55cafe441f7959803b7828e5ed712a` | extraction/setup wrappers, proprietary list, dependencies |
| `device_sdm660` / SailfishOS-MI-A2/android_device_xiaomi_sdm660-common | `0be0d6ae0d709254ae6d157d83994e925aef5278` | extraction/setup implementation, proprietary list, FM list, dependencies |

The selected product is `lineage_wayne` (AndroidProducts.mk), inheriting `device/xiaomi/wayne-common/wayne.mk` and **`vendor/xiaomi/wayne/wayne-vendor.mk`** (device.mk). The latter must be generated from the selected extraction; the absence of an acceptable Wayne-specific vendor checkout is an engineering prerequisite, not permission to insert the archived tree.

### Extraction is a three-level chain, not a one-file watermark copy

1. Wayne's wrapper exports `DEVICE=wayne`, `VENDOR=xiaomi`, `DEVICE_BRINGUP_YEAR=2018`, `DEVICE_SPECIFIED_COMMON=wayne-common`, then delegates to the Wayne-common wrapper. Its relative command requires the correct working directory.
2. Wayne-common exports `DEVICE_COMMON=sdm660-common` and `DEVICE_SPECIFIED_COMMON_DEVICE="jasmine_sprout wayne"`, then delegates to SDM660-common. After extraction/setup it rewrites the firmware path inside `vendor/lib64/libgf_ca.so` with `sed -i`.
3. SDM660-common sources **`vendor/lineage/build/tools/extract_utils.sh`**, extracts both its normal and `proprietary-files-fm.txt` lists, then the Wayne-common and Wayne-specific lists, and calls setup-makefiles.sh. The setup chain emits all three vendor trees. The FM makefile section is conditional on `BOARD_HAVE_QCOM_FM`; extraction still requests its list.
4. The helper is not independently pinned/probed in this source lock. Resolve it from the complete immutable Android manifest, inspect its parser, filesystem/ADB behavior, certificate inputs and transitive utilities before execution. `lineage.dependencies` supplies paths, **not immutable revisions**; it is not manifest closure.

Observed list inventory (computed from verified bytes, not from generated or installed blobs):

| List | Entries | Entries carrying legacy SHA1 field(s) | Renames |
|---|---:|---:|---:|
| SDM660 proprietary-files.txt | 539 | 539 | 0 |
| SDM660 proprietary-files-fm.txt | 4 | 4 | 0 |
| Wayne-common proprietary-files.txt | 785 | 28 | 11 |
| Wayne proprietary-files.txt | 1 | 0 | 0 |

There are 1329 entries and no repeated literal destinations across these four lists. This is not complete Android Make/Soong destination, module-name or ELF dependency closure. The single Wayne-specific entry is `vendor/etc/MIUI_DualCamera_watermark.png`; it does not contain the rest of the HAL stack. Legacy SHA1 fields, including dual pre/post-fixup hashes, are preserved as recipe annotations, never promoted to SHA256 provenance evidence. The observed `TimeService.apk;:timeservice_app_cert-legacy-um` annotation is preserved as certificate metadata, not misparsed as a copy destination.

### Donor comments are leads, not acquisition receipts

The SDM660 list names jasmine `V11.0.17.0.QDIMIXM` by default, Wayne `V11.0.3.0.PDCCNXM` for Mlipay and jason `V12.0.1.0.PCHCNXM` for one Soter section. Wayne-common also names older jasmine display (`V9.6.17.0.ODIMIFE`) and fingerprint/firmware (`V10.0.2.0.PDIMIFJ`) sources. These observations prove that the recipe describes **mixed origins**; they do not prove availability, Android version, lawful redistribution, byte identity or compatibility on Wayne. A branch name alone (hybris-17.1 or hybris-20.0) does not make every blob match that Android version.

The cached archived Wayne vendor makefile is comparison evidence only, not a selected source pin or an approved input. Do not add it to the manifest or claim that its broad copy list matches the one-entry Wayne recipe. Existing common vendor makefile pins likewise establish source identity, not binary provenance.

## Prerequisite execution order and acceptance evidence

All execution below is **future, separately reviewed work**. This task only read bounded sources, authored the plan/checker and ran host tests. Do not run an extraction wrapper now: it defaults to **`SRC=adb`**, enables **`CLEAN_VENDOR=true`**, can delete existing generated vendor content and modifies blobs. `--no-cleanup`, `--kang` or `--section` must not be used to hide missing inputs or stale content.

### P1 — Off-device source acquisition decision (next)

The orchestrator assigns an acquisition engineer to build a per-section source matrix from the pinned lists. Prefer legally obtainable, identifiable offline ROM/OTA/factory archives or a maintainer's reproducible Android-13-compatible extraction with its complete receipts. Do not assume that an official Android-13 Wayne stock release exists. No source archive URL, payload digest, signature or compatible firmware version has yet been verified for this plan.

For each candidate, record exact URL/redirect chain or custodian, original filename and size, acquisition time, observed SHA256 of actual archive bytes, available publisher signatures/checksums and independent verification method. Distinguish a self-observed hash from authenticated publisher trust. Preserve archive metadata, build/vendor fingerprints, Android release/API, security patch, VNDK version and device/product identities from the source itself. If a source is older but proposed for this Android-13 lane, record its actual version and require an explicit compatibility exception review; never relabel it Android 13.

Map every recipe entry to its source archive/member, source device/release, source path, output path, extraction partition, expected legacy annotations and intended fixups. Unhashed entries need real measured SHA256 too. A pinned common vendor Git repository is insufficient without a reconstructible mapping to payloads. Stop on missing files, ambiguous origin, hash disagreement, mixed unreviewed revisions or unsafe redistribution. Do not fill gaps with Android-15 captures or the monolithic archive.

### P2 — Reproducible isolated extraction, only after P1/helper review

Materialize the three pinned device trees, the reviewed exact extract_utils.sh/tool closure and every auxiliary certificate/firmware list in a disposable workspace. Keep original archives immutable and retain untouched pre-fixup files separately. Record immutable source manifest, script and tool hashes/versions (including `patchelf` and the archive/image readers). Review unpacking for path traversal, sparse/image filesystem handling and symlinks; prefer userspace readers over mounting. Any required mount needs a separately reviewed read-only/no-replay approach.

Use only the explicit offline source directory argument, from `device/xiaomi/wayne`, in a sandbox with networking disabled and no ADB/USB/block-device access. The wrappers are not read-only: allow writes only inside the disposable output workspace. No source script is executed by audit_vendor_plan. Inspect the helper's exact argument semantics before producing an executable extraction command; the unpinned helper is why no runnable extraction command is prescribed here.

Capture stdout/stderr, exit status and exact invocation. Record pre/post SHA256 for every output and each transformation. In particular, preserve SDM660's `patchelf --remove-needed` changes to Mlipay libraries/daemon, its firmware-path edits, and Wayne-common's `libgf_ca.so` edit. Prove that annotations and binary transformations agree with the actual pinned helper rather than silently accepting a fallback. Run a second extraction from empty outputs and compare inventory hashes before declaring reproducibility.

Review generated `vendor/xiaomi/{sdm660-common,wayne-common,wayne}` Android.mk/Android.bp, BoardConfigVendor.mk and vendor makefiles as actually emitted. Bind output hashes to the receipt; require the Wayne-specific product inheritance path above. Check source existence, namespaces, package/module and copy-destination collisions against the selected common trees, architecture, FM guards and fixups. No local skeleton or archived generated makefile substitutes for this output. Check licensing before publishing any output; pin reviewed generated sources only in a later authorized change.

### P3 — Firmware identity and snapshot, independent of blob presence

Inventory **both** filesystem firmware (`vendor/firmware`, other recipe firmware paths) and any separately required raw firmware images/partitions. Determine actual modem, ADSP/CDSP, WLAN/Bluetooth, GPU and trusted-world requirements from the chosen source/kernel and their loaders; these are categories to investigate, not claims that a particular image or version is required. Some recipe entries originate under `etc/firmware`, so preserve source and destination paths separately.

For each firmware item record source archive/member or authorized capture origin, exact image bytes/length/SHA256, device and release identity, known signature/version evidence, filesystem vs raw image distinction and intended consumer/partition **by name**. The boot/recovery/vendor/userdata numbers above do not identify modem, DSP, trustzone or other partition numbers. Do not infer those from jasmine. Mark absent evidence unknown, not compatible. Record installed firmware identity separately from vendor archive identity; a ROM version string does not identify all firmware currently installed.

Create a deterministic manifest with an explicit file ordering/encoding and hash its actual bytes as the snapshot receipt. Hash actual firmware payloads independently; preserve both payload hashes and the manifest hash so the future reviewer can reconstruct what the snapshot binds. This work has not produced that snapshot; do not populate `firmware_snapshot_sha256` from this plan, a recipe list or an arbitrary receipt hash.

Do not copy persist/calibration, modemst, IMEI, credentials or device keys into a public repository. A future physical read-only capture needs separate, specific authorization and privacy handling. Phone access is not needed for P1/helper/source review. Do not ask the operator to downgrade, flash or format merely to collect blobs.

### P4 — Compatibility and redistribution review before a build decision

Review 32/64-bit ELF interpreter/DT_NEEDED/symbol versions, linker namespaces, Bionic/system dependencies and shims against Android 13 and the selected libhybris; resolve VINTF manifests/matrices, HAL versions and VNDK expectations. Preserve tool outputs rather than a boolean "compatible" claim. Check init imports, service managers, SELinux, firmware loaders and kernel UAPI/ioctls, binder/ashmem, graphics/KGSL, camera/media, audio and radio interfaces against the pinned 4.4.247 kernel. Source presence and Android-15/custom-4.19 runtime captures do not establish this ABI.

Review device-specific assumptions and all mixed-origin exceptions. Record reviewer, decision, exact source/output/snapshot hashes, unresolved items and redistribution restrictions. Static checks can reject a tuple but cannot prove hardware operation. Keep runtime qualification deferred until independently qualified SDK/target tooling, full manifest closure, packaging, rootfs handoff, encryption, authenticated rescue and rollback gates permit a separately authorized build/device test. No source or packet parser pass changes the production/rootfs readiness gate.

## Offline checker contract

`../scripts/audit_vendor_plan` uses only the Python standard library and the existing local source-lock validator. It reads caller-staged files; it does not fetch, source shell scripts, extract archives, launch subprocesses, mount, write caches/locks, run a build or contact a phone. Its fixed unresolved qualification gates mean **exit 2 and ready=false even when integrity checks pass**. Exit 0 is deliberately unavailable; this is not a release/build approval interface.

- `--lock PATH`: default is this directory's source-inputs.lock.json. Validate immutable source/probe bindings, reference status, lane and A-only map. Malformed inputs produce JSON blockers.
- `--source-cache DIR`: verify exactly the 15 required recipe probes by SHA256, then parse four lists, preserve legacy fields/comments, count destinations and inspect dependency paths. `recipe_inputs_verified=true` means those bounded inputs verify and parse, not that shell behavior or Android Make has been evaluated. It does not verify all 45 source probes; run audit_hal_sources for that.
- `--packet-dir DIR`: optional integrity-only check of `provenance.json` and seven bounded receipt documents described below. No packet is staged in the actual audit. `packet_integrity_verified=true` is not provenance authentication, payload verification or compatibility approval. A self-authored claim, including a synthetic test fixture, can pass integrity checks and still supplies no trustworthy evidence.
- Files are capped at 1 MiB each, regular-file-only and opened below the caller-selected root without following internal symlinks or opening FIFOs for blocking reads. Unknown list syntax fails closed; only the observed certificate annotation is recognized. Invalid, missing, altered, oversized, duplicate or unsafe inputs cannot establish an integrity pass. The directory itself is selected by the caller.

### Provenance packet interface

Stage `provenance.json` with `schema` integer 1, `device` exactly `wayne`, `android_version` exactly `10` (the **target lane**, not an assertion about each source blob's Android version), `vendor_origin` exactly `regenerated-extraction`, and `partition_map` exactly as above. `artifacts` is a list of seven objects, each with a unique role, unique safe relative `path` and exact lowercase 64-hex `sha256` of its actual nonempty document bytes. There are no example or placeholder digests to copy.

| Required role | Human-reviewed document content required by the plan |
|---|---|
| `source-identities` | P1 archive/custodian/signature/identity matrix, actual Android version per origin and per-blob source mapping; older-source exceptions explicit |
| `extraction-receipt` | P2 exact sources/helper/tool pins, command/log identity, pre/post hashes, fixups and repeatability comparison |
| `blob-inventory` | Full output paths, lengths, SHA256, architectures, original member mapping and exclusions |
| `firmware-inventory` | P3 complete payload inventory, source identities, separate installed-state unknowns, snapshot serialization/hash and consumer mapping |
| `generated-makefiles` | P2 generated-source content/hash manifest and inclusion/collision review |
| `compatibility-review` | P4 ELF/VINTF/VNDK/kernel ABI evidence, reviewers, exceptions and remaining runtime gates |
| `redistribution-review` | Per-origin terms, private/restricted/public disposition and reviewer decision |

Large inventories may be represented by a bounded index that binds their exact external artifact hashes/locations. **The checker hashes only these seven document files, not raw firmware, ROM archives, referenced external inventories or generated trees, and does not interpret their assertions as true.** Verify those payloads and semantic completeness independently before P4. The checker always retains `extraction-helper`, `vendor-tuple`, `firmware-tuple` and `kernel-abi`; no receipt text clears them. Missing/bad packet metadata additionally reports `provenance-packet`. Android-15, hybris-16.0 origins and donor partition metadata are explicitly rejected at the packet header, not silently normalized.

## Reproduction and evidence boundaries

Run from the repository root:

```sh
/opt/data/cache/scratch/sfos-test-env/bin/python -m pytest -q tests
/opt/data/cache/scratch/sfos-test-env/bin/python scripts/audit_vendor_plan \
  --source-cache /opt/data/cache/scratch/wayne-vendor-probes
/opt/data/cache/scratch/sfos-test-env/bin/python scripts/audit_hal_sources \
  --source-cache /opt/data/cache/scratch/wayne-vendor-probes
```

The new scratch cache contains the 32 unchanged source probes copied from the prior verified closure cache and 13 newly fetched immutable files. Original caches were not modified. All 45 hashes were checked against the lock. The cache path is local reproduction evidence, not a portable requirement; other callers must stage the locked files themselves. Acquisition of bounded public source probes was online; **the checker executions are offline**. No proprietary ROM or firmware payload was acquired.

Observed vendor audit: exit 2, `lock_valid=true`, `recipe_inputs_verified=true`, `verified_probes=15`, four lists as tabulated above, `packet_integrity_verified=false`, `ready=false`, with five blocker entries: extraction-helper, vendor-tuple, firmware-tuple, kernel-abi and provenance-packet. Observed source audit: exit 2, `verified_probes=45`, `lock_valid=true`, `ready=false`, and the same ten existing blockers: manifest-version, manifest-closure, kernel-abi, vendor-tuple, firmware-tuple and five unresolved entries. The source audit implementation and pre-existing unresolved list were not altered to reduce the count.

The scoped tests were exercised RED/GREEN for the missing checker, list parser/probe contract, hash-gated recipe inspection, CLI integration, observed certificate annotation, receipt integrity/unsafe-lane rejection and plan absence. Synthetic fixtures test parsers and never stand in for unavailable vendor/firmware evidence. A Python audit-hook test refuses network, subprocess and write operations while running the checker. Full-suite results should be taken from the actual execution report, not inferred from this document.

## Next orchestrator decision

**Approve P1 only: an off-device acquisition/provenance investigation for the Android-13 lane, including exact extract_utils.sh/tool closure resolution and the per-section multi-origin source matrix.** Require verified acquisition receipts and a reviewed isolated extraction proposal before authorizing P2. Do not substitute an unevidenced all-Wayne or all-jasmine archive assumption. Keep independent SDK/version-packaging/manifest work moving, but do not dispatch a build, push/publish blobs, release, access the phone or change either readiness lock on the strength of this plan. If no reconstructible and compatible lawful source set can be established, explicitly reconsider the lane rather than mixing in Android-15 or the archived monolithic vendor.
