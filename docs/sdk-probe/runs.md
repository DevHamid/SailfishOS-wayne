# SDK runner evidence — 2026-12-06

## Latest result: native engine probe passed

[Run 47683933267](https://github.com/DevHamid/SailfishOS-wayne/actions/runs/47683933267)
passed at source `4ca3fb054ec32972c8b116d1f7e7de33a7b1fcdc`. The exact run's
source-sha report, archive digest and runtime checks were downloaded and checked
against GitHub's run record. [Raw verdict](runs/47683933267/verdict.json):

```json
{"tooling_probe_passed": true, "blockers": [], "rootfs_qualified": false, "device_boot_tested": false}
```

The [runtime report](runs/47683933267/runtime.json) proves all required engine
checks, including the SDK's own static-PIE QEMU executing the real ARM64 fixture.
No emulator supplement or SDK package installation was used. The SDK archive
retains SHA256 `7b2c351b888f6a3d1a9ff8ced5a341805d87b14f056f00e391c15e194b786e4f`.

**Scope:** engine Python/RPM/MIC/zypp, namespaces, CLI options and explicit ARM64
execution only. Target/tooling installation, transparent binfmt, RPM scriptlets,
real MIC assembly, 5.2 compatibility and wayne BSP/boot are still unqualified.
The production rootfs lock remains closed. Earlier failed verdicts below are
preserved, not relabelled as successes.

These are actual GitHub Actions observations, separate from local unit-test
fixtures and the production rootfs lock. Raw reports in `runs/` are preserved
from the corresponding artifact. None of these runs built a kernel, HAL RPM or
rootfs, and none accessed the phone. Verify the saved report bytes with
`(cd docs/sdk-probe/runs && sha256sum --check SHA256SUMS)` from the repository root.

## Acquisition: succeeded

- [Run 47682138334](https://github.com/DevHamid/SailfishOS-wayne/actions/runs/47682138334),
  source `5cbb95868c9ac9081a196ba80319f5e34819ab9c`.
- Official Platform SDK 5.1.0.11 / installer 3.13.5 URL returned HTTP 200.
- Acquired size: **287317564 bytes**.
- Actual archive SHA256: `7b2c351b888f6a3d1a9ff8ced5a341805d87b14f056f00e391c15e194b786e4f`.
- [Archive report](runs/47682138334/archive.json),
  [HTTP headers](runs/47682138334/download-headers.txt),
  [source SHA](runs/47682138334/source-sha.txt).
- No extraction/execution in this run. The trust basis is HTTPS acquisition and
  recorded bytes, **not** a vendor signature or fully verified RPM snapshot.

The orchestrator reviewed the fixed official URL, successful transfer/length,
source revision and observed digest before passing that digest explicitly to the
separate qualification run. The production lock was not approved or changed.

## Unmodified engine qualification: failed, with useful execution evidence

- [Run 47682254585](https://github.com/DevHamid/SailfishOS-wayne/actions/runs/47682254585),
  same source revision and acquired archive digest.
- The digest matched before SDK extraction/execution on the disposable runner.
- Actual engine identity: **SailfishOS 5.1.0.11**.
- **Passed:** Python **3.11.15**, RPM/rpmkeys **4.16.1.3**, MIC **1.0.15**, RPM/zypp
  imports/native configuration, MIC aarch64 architecture policy and network
  namespace creation.
- **Failed ARM64 execution:** the probe could not select an SDK-shipped static
  `/usr/bin/qemu-aarch64` or `/usr/bin/qemu-aarch64-static` (`StopIteration`). This
  establishes failure at those checked paths, not exhaustive absence of all
  possible emulator packages or locations.
- **Failed MIC CLI assertion:** `mic create fs --help` prints plugin-local options
  only; the probe wrongly expected create-level `--arch`/`--record-pkgs` there.
  The matching MIC source defines them in `Creator.get_optparser()`:
  https://github.com/sailfishos/mic/blob/95f49e49563ed76301ac6ffcded4ab624f5d6183/mic/creator.py
- Raw [runtime report](runs/47682254585/runtime.json) and
  [failed verdict](runs/47682254585/verdict.json). The failed verdict is preserved,
  not rewritten into a passing result.

## Corrected native probe: package present, classification still fails

[Run 47683187056](https://github.com/DevHamid/SailfishOS-wayne/actions/runs/47683187056)
executed source `dd4a5ff7bc2449232673e8ff917462479e174dc6` against the same
reviewed SDK archive. The corrected `mic create --help` check passed.

The [actual inventory](runs/47683187056/runtime.json) lists
`qemu-usermode-static-5.1.0+git4-1.7.5.jolla.i486` installed, with
`/usr/bin/qemu-aarch64-static` present. MIC's `is_statically_linked()` returns
false for it; that function matches the text `, statically linked, ` from `file`.
The [verdict remains failed](runs/47683187056/verdict.json). A missing package is
**not** the established cause; installing another copy is not justified.

The next diagnostic records `file`, ELF headers, binary SHA256, emulator version
and a direct fixture execution separately from the strict gate. This separates a
classification defect from an actual executable/runtime defect without masking
or overwriting the failed native evidence.

## Root cause established: static PIE, not a missing emulator

[Run 47683461833](https://github.com/DevHamid/SailfishOS-wayne/actions/runs/47683461833),
source `8b46d8a184992a8aa6bdd9c5e87d34e258a89017`, added bounded diagnostics.
The [actual report](runs/47683461833/runtime.json) records:

- `file`: ELF32 i386, **static-pie linked**.
- `readelf`: ET_DYN, loadable segments, no PT_INTERP and no DT_NEEDED libraries.
- Native QEMU SHA256: `30374803f168bac687c4803d284f78fa0a12f1cbb0889002b99636b4589833b5`.
- QEMU version 5.1.0; direct execution printed `wayne-sdk-aarch64-probe`.

MIC's old wording-based helper rejected static PIE despite successful execution.
The strict gate was still red, correctly preserving its prior result. The probe
now checks ELF executable/load information and rejects an interpreter or needed
shared libraries, then still requires the actual ARM64 fixture output. Failed or
incomplete readelf inspections fail closed. No SDK bytes or emulator packages were
replaced. Regression tests cover static PIE, loaders, dependencies and malformed
inspection, including rejection of the live host's dynamically linked `/bin/sh`.

The fixed probe subsequently passed the fresh engine-only run 47683933267 above.

## Engineering follow-up

The MIC help-level and static-PIE probe defects are fixed and regression-tested.
Next qualify the published tooling and ARM64 target, then transparent binfmt, RPM
scriptlets and real image assembly. Build the wayne adaptation from reviewed
sources; engine success does not resolve the vendor/kernel tuple.

**Current conclusion:** the official 32-bit engine executes on the standard
64-bit runner and has a suitable Python/RPM/MIC backend. The native engine probe
**has passed** after the fixes, but no 5.2 target or BSP is qualified, and
`rootfs_qualified=false` / `device_boot_tested=false` remain mandatory.
