# Wayne Android 15 droid-config prerequisites (legacy document path)

**Source packaging configuration only — no RPM build, HABUILD command, rootfs
assembly, or handset boot has been executed by this change.** Both offline
audits must continue to report `lock_valid=true`, `ready=false`. No readiness lock, vendor provenance, partition map, or version wrapper is changed.
The selected kernel source is now the observed lineage-22.2 / 4.19.325 candidate;
the old donor pin is retained in historical source evidence.

The selected candidate is Android 15 / `hybris-22.2`, based on
`mer-hybris/android@4a43daf7abbd3913efb45b8b8772f8549d074f25`, with the documented
`lineageos-sdm660` `lineage-22.2` candidate trees and kernel 4.19.325.
The installed miku vendor differs; see [current base verdict](android-base-decision.md).
That selection is not a claim that the still-mixed source overlay or vendor ABI
is qualified. Android-10 / hybris-17.1 donor material stays historical; changing
the wayne **config** macro does not relabel the unchanged donor HAL spec as A15.
The Mi 6X is A-only: boot p58, recovery p59, vendor p62, userdata p64; the Mi A2
boot-p62 map must never be imported.

## Verified upstream requirements

- The [HADK FAQ `README.rst`, hybris-17.1 section](https://github.com/mer-hybris/hadk-faq/blob/06ae673c2eafac57ca98fc600fa253e8f80303f1/README.rst)
  explicitly requires `%define android_version_major 10` in the config spec for
  that Android-10 base. The selected Android-15 config instead defines
  `%define android_version_major 15`, **before** the shared config include, so
  the shared helper can select the correct Android-specific sparse files.
- [Unofficial community HADK-Hot, hybris-20 WIP](https://sailfishos.wiki/books/hardware/page/hadk-hot#bkmrk-hybris-20-wip)
  was checked directly. For the `logd: libprocessgroup: Loading
  /etc/task_profiles.json ... failed` issue it says to copy
  `/system/etc/task_profiles.json` to `/etc/task_profiles.json` and also create
  `/etc/task_profiles -> /system/etc/task_profiles`. A JSON symlink alone is
  **not** the requested copy. The same section requires current hybris patches
  and says to **build `libui_compat_layer` in HABUILD**. These newer WIP notes
  are not in the older FAQ; they are prerequisites, not compatibility evidence.

**Build-time prerequisite, not executed:** review/pin/apply the appropriate
hybris-22 patches and build `libui_compat_layer` in the selected HABUILD target
before qualifying adaptation RPMs. This repository change does not execute or
claim either action, and does not turn that Android module into an invented
Sailfish RPM dependency.

The fetched HADK-Hot still labels these notes **hybris-20 WIP**, not hybris-22.
For the hybris-22 candidate we retain the reversible offline staging mechanism,
require reviewed A15 task-profile bytes, and leave A15 libprocessgroup/libui
qualification open. No verified hybris-22-specific flow is claimed.

## Packaging stage and ownership

The stager takes one mandatory absolute path to a separately reviewed, offline
Android **system tree** whose `etc/` contains both the matching JSON file and
`task_profiles/` directory. For example, the eventual selected target's staged
system output is a candidate input only after its identity/provenance is
reviewed. Do not use a GSI's version label, host `/system`, or an unrelated A10
donor to select the payload.

After that input is available, **before producing the droid-config source
archive or invoking config RPM packaging**, the orchestrator must run:

```sh
sh droid-config-wayne/rpm/stage-task-profiles.sh "$REVIEWED_ANDROID_SYSTEM_TREE"
```

Stop if it fails; do not continue packaging after a failed staging command.
The script resolves the destination relative to its own location, copies the
JSON byte-for-byte to `droid-config-wayne/sparse/etc/task_profiles.json` with mode
0644, and checks the tracked sparse symlink's exact target. The eventual source
archive must explicitly include this ignored generated JSON: a plain
`git archive`/OBS `tar_git` of tracked files alone is insufficient and must not
be mistaken for a staged payload. It never writes
host `/etc`, falls back to a live phone, or reads host `/system`. Missing source
files/directories, relative paths, host root, wrong link targets and a symlink
JSON destination fail. Re-running with the same input is deterministic; profile
bytes are generated inputs, ignored by Git, not fabricated or committed here.

The [currently pinned common helper](https://github.com/mer-hybris/droid-hal-configs/blob/9dbdf14a36c784df1e0a2c4bba09b5bfe4768d75/droid-configs.inc)
was inspected directly for its ownership order:

1. `%install` scans device `sparse/`, copying files and symlinks into the RPM
   buildroot and collecting `tmp/droid-config.files`. This owns the tracked
   `/etc/task_profiles` symlink in the main droid-config package.
2. `packaged-in-main-spec.files` removes the scanned JSON entry from that list
   **without deleting its payload**.
3. `extra-files.files` appends `/etc/task_profiles.json` exactly once to that
   list unconditionally. If staging was skipped, RPM file collection must fail
   for the absent payload instead of silently producing an incomplete package.

The paired lists avoid duplicate ownership while requiring a real copy.
Nothing runs in `%post` or at first boot: MIC/offline RPM installation need not
have `/system` mounted to copy the JSON. At runtime the directory symlink still
requires the matching Android `/system/etc/task_profiles` to be present and
mounted before its consumers; that ordering is not proven by these host tests.

## Helper guard upgraded; integration verification limits

The retired helper `c8280ec75ca7e2fe412918089be066555f87fb4c` had the `%prep`
guard `8|9|10`, rejecting 15. The manifest and source-lock helper/probe now pin
`9dbdf14a36c784df1e0a2c4bba09b5bfe4768d75`, whose actually fetched
[droid-configs.inc](https://raw.githubusercontent.com/mer-hybris/droid-hal-configs/9dbdf14a36c784df1e0a2c4bba09b5bfe4768d75/droid-configs.inc) retains:

```sh
case %{android_version_major} in 8|9|10|11|13|14|15|16) : ;; *) echo unsupported android_version_major; exit 1; esac
```

The exact raw bytes and SHA256 are retained in
[helper observations](../bsp/evidence/android15-helper-observations.json). Host
tests execute this actual guard for all accepted majors and reject 7, 12 and 99;
they also bind its URL/hash to the selected lock and manifest pin. The ownership
order above is retained in the new include: device sparse copy,
`packaged-in-main-spec.files` removal with payload deletion disabled, then
`extra-files.files` append. Android-15 sparse/SELinux and complete RPM/runtime
integration still require qualification; accepting the macro is not an RPM
build. Both audits remain `lock_valid=true`, `ready=false`.

Tests execute the staging script only against explicitly synthetic offline
fixtures, check exact copied bytes/mode/link target and rejection paths, and
check config macros plus unchanged blocked readiness. They are not an RPM spec
parse/build, Android build, libprocessgroup test, or handset boot result. The
rest of the existing patterns remain an unqualified donor-derived scaffold.

## Reversal

Revert this scoped commit to remove the macro/configuration/stager changes;
this also removes the tracked symlink. If a real payload was staged afterward,
remove only the ignored generated file
`droid-config-wayne/sparse/etc/task_profiles.json` separately. No runtime device
state is changed by this commit; no uninstall script or phone action is needed.
An eventual built RPM's install/uninstall/upgrade behavior remains unverified.
