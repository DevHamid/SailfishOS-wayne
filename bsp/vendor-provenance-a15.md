# Wayne lineage-22.2 extraction route — source repair, still blocked

Selected lane: **Android 15 / hybris-22.2 / lineage-22.2 / kernel 4.19.325**.
`ready=false`; no extraction, RPM/Android build or phone operation is authorized
or performed here. The build-input decision is the lineageos-sdm660 tree, not
an import of the installed miku vendor. Neither tuple is ABI-qualified.

## Verified upstream bytes

[android15-helper-observations.json](evidence/android15-helper-observations.json)
retains complete raw source text, immutable URLs and measured SHA256 for:

- `lineageos-sdm660/android_device_xiaomi_wayne@3aa96d1e1a5f3c12fdbda93b653d2e30159966e1`:
  `extract-files.sh` and `setup-makefiles.sh`. Both delegate to missing common
  `.sh` entry points using a caller-relative path.
- `lineageos-sdm660/android_device_xiaomi_wayne-common@42032a22249180fa88ac93ea68d73f3550c217cb`:
  `extract-files.py` and `setup-makefiles.py`. Extraction imports Python
  `extract_utils` from `tools/extract-utils`, sets patchelf version `0_17_2`,
  and constructs `ExtractUtilsModule('wayne-common', 'xiaomi', ...)`.
  The raw setup file is literally `#!./extract-files.py --regenerate_makefiles`;
  it is not a Python source file to pass to `python3` directly.

These are candidate source observations, not replacements for the retired
`lineage-wayne/extract-files.sh` cache probe. That path is an external probe
cache coordinate, **not a vendored extraction executable in this repository**.
The active device/common manifest projects still contain donor pins; this
repair does not pretend that the whole A15 manifest has been migrated.

## Minimal reversible delegation repair

[0001-use-python-extraction.patch](../patches/device-wayne/0001-use-python-extraction.patch)
is for the exact Wayne candidate commit above, applied inside its device-tree
checkout. Before any later authorized extraction, check and apply it with
`git apply --check` followed by `git apply`, using the absolute patch path.
Do not apply it to the retired donor or treat it as automatic manifest staging.

Both repaired shell entry points resolve `../wayne-common` relative to their
own script, change into that directory, and export
`PYTHONPATH=../../../tools/extract-utils`. They then delegate as follows:

```sh
# In device/xiaomi/wayne-common; future reviewed sandbox execution only:
python3 ./extract-files.py "$REVIEWED_OFFLINE_SOURCE"  # explicit offline input
python3 ./extract-files.py --regenerate_makefiles    # setup-makefiles route
```

The setup route avoids the relative interpreter in the upstream setup shebang.
Argument quoting, exit status and caller-independent cwd are preserved by
`exec`; tests apply the patch to the actual observed wrapper bytes and execute
only a **synthetic argv recorder**, never the upstream extractor.

## Why extraction-helper is still blocked

`scripts/audit_vendor_plan` installs `extraction-helper` unconditionally: there
is no receipt, delegation-only or source-cache success path that clears it.
Its requirement is an **immutable, reviewed helper plus full tool closure**,
not merely an existing entry point. Only its explanatory text changes here;
no qualification check or blocker is removed.

For A15 that closure means the Python `tools/extract-utils` revision/modules,
patchelf `0_17_2`, image/archive tools, all consumed proprietary lists and fixups.
These are not yet fully pinned/reviewed. The common module names only
`wayne-common`; its namespace imports do not prove extraction of Wayne or
SDM660 lists. The old Wayne shell `blob_fixup` function remains in the patch's
input but is not invoked by this Python route. Full list/fixup coverage,
including the legacy `libgf_ca.so` transformation where applicable, requires
separate migration/review; the delegation repair is not that review.

The auditor's `REQUIRED_PROBES`/four-list parser and `provenance.json` interface
are still the **legacy donor recipe**, not an A15 extraction validator. A
successful legacy `recipe_inputs_verified` or packet integrity result must not
be presented as A15 source closure. Do not submit an A15 packet under that old
interface or weaken it to manufacture a pass.

Before executing anything, resolve full manifest/helper closure, review exact
argument/default/cleanup behavior, require an explicit offline source in a
disposable sandbox without ADB/USB/block-device access, retain untouched source
bytes and pre/post output hashes, prove repeatability and complete generated
vendor-tree coverage, and review licensing. `vendor-tuple`, `firmware-tuple`,
`kernel-abi` and `manifest-closure` remain unresolved. A source repair or host
test does not establish blob provenance, firmware identity or runtime ABI.

## Config helper is a separate source upgrade

The manifest/source lock now pins `mer-hybris/droid-hal-configs` at
`9dbdf14a36c784df1e0a2c4bba09b5bfe4768d75`. Its actually fetched
`droid-configs.inc` keeps the whitelist **8|9|10|11|13|14|15|16** and rejects other
majors, including 7, 12 and 99. This fixes Android-15 guard acceptance without
qualifying the rest of the helper's packaging/runtime integration. See
[config prerequisites](../docs/wayne-android13-config.md).
