# droid-hal-wayne

Sailfish **droid-hal** packaging for the Xiaomi Mi 6X (`wayne`, SDM660) — Phase 1.

This is the repo the HADK build uses to turn the Android HAL + our kernel into the Sailfish
`droid-hal-wayne` RPMs. Adapted from `droid-hal-jasmine_sprout@hybris-17.1` (wayne's sdm660
sibling).

## Files
- `droid-hal-wayne.spec` — the build entry point. Defines device macros; `%include`s the
  `dhd/droid-hal-device.inc` helper which does the actual work.
- `.gitmodules` — pulls the `dhd` (droid-hal-device) helper submodule.

## Building (on a HADK host, not a laptop)
```bash
repo init -u https://github.com/mer-hybris/android.git -b hybris-17.1
# add ../manifests/wayne.xml as a local_manifest
repo sync
# from the droid-hal-wayne rpm/ dir:
git submodule update --init
rpm/dhd/helpers/build_packages.sh --droid-hal
```

## Status
- **SKELETON, not build-verified.** The macros are grounded in the shared sdm660 structure and
  the verified blob inventory (`docs/blob-inventory.md`), but this has not been compiled — it
  needs the full HADK SDK + the rest of the manifest repos resolved.
- `installable_zip 1` produces a flashable zip; for wayne (A-only) the install is switchroot
  on `/data`, not A/B slot flash — see `docs/corrections-and-caveats.md`.

## Still needed (Phase 1)
- `device/xiaomi/wayne` device tree (fstab, display/HWC, init) — the wayne-common Android
  trees give most inputs but the Sailfish-side device config is authored separately.
- On-device validation of the fbdev+KGSL graphics path.
