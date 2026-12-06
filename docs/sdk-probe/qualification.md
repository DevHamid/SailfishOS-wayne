# SDK tooling lane and qualification gate

**Latest correction:** subsequent runner inventory proved the native static-QEMU
package was already installed. Its valid static-PIE binary executes the ARM64
fixture; MIC's legacy `file` wording check falsely rejects it. The probe now uses
ELF structure plus actual execution, with no SDK augmentation. The package-install
suggestions below were provisional alternatives, **not the required fix**. See
[runs.md](runs.md) for preserved failed evidence and the fresh gate result.
The fixed native engine-only probe passed run **47683933267** at source
`4ca3fb054ec32972c8b116d1f7e7de33a7b1fcdc`; raw runtime and verdict reports
are preserved there. Tooling/target/rootfs/BSP qualification is still pending.


## Follow-up after actual runner qualification

The initial research below is historical; subsequent runner evidence is owned
in [runs.md](runs.md). Parent-provided acquisition run `47682138334` acquired
287317564 bytes with SHA256
`7b2c351b888f6a3d1a9ff8ced5a341805d87b14f056f00e391c15e194b786e4f`.
This follow-up read the actual local `runtime.json` from qualification run
`47682254585`: Python 3.11.15, RPM 4.16.1.3, MIC 1.0.15, backend, netns and
MIC aarch64 policy passed. These supersede the initial "not executed" status.
The rootfs lock is unchanged; no rootfs/device qualification is inferred.

Two issues are distinct:

1. **Checker bug fixed:** global `--arch`/`--record-pkgs` flags are advertised by
   `mic create --help`, not `mic create fs --help`. The latter correctly shows
   only the filesystem plugin options. Source at MIC 1.0.15 commit
   `95f49e49563ed76301ac6ffcded4ab624f5d6183` defines them in
   `Creator.get_optparser`. The revised checker uses the correct help level;
   it still requires the actual flag strings and successful CLI execution.
2. **Real missing/unusable native emulator:** `StopIteration` only established
   that neither expected native path passed the static-binary test. It did not
   establish whether files were absent, dynamic, broken symlinks, or whether
   the static check failed. Revised runtime evidence now reports each case,
   and records qemu path/symlink inventory, complete installed RPM NEVRAs,
   qemu package file lists/ownership, MIC's actual source path and known
   tooling/target source locations. Inventory is diagnostic, not a passing
   ARM64 execution result.

### Concrete Sailfish-native package path (preferred next augmentation)

A fresh GET of the official 5.1 i486 filelists was verified against its
repomd checksum:

- Filelists URL: https://releases.jolla.com/releases/5.1.0.11/jolla/i486/repodata/846dded2df582ffd8e5cc7bf2338440b2724a72a21a0e9be23e4c2a679602374-filelists.xml.gz
- Acquired compressed metadata SHA256:
  `846dded2df582ffd8e5cc7bf2338440b2724a72a21a0e9be23e4c2a679602374`
- `qemu-usermode-static-5.1.0+git4-1.7.5.jolla.i486` explicitly owns
  `/usr/bin/qemu-aarch64-static` and its binfmt configuration.
- Published RPM URL: https://releases.jolla.com/releases/5.1.0.11/jolla/i486/oss/i486/qemu-usermode-static-5.1.0+git4-1.7.5.jolla.i486.rpm
- Metadata-advertised RPM SHA256:
  `689dbe777f9d2a4db7076d8585c5123d42daaeb1b0e448c319088e787bb6db1c`
- `qemu-usermode` owns **`qemu-aarch64-dynamic`**, not the static executable.

The RPM payload/signature was not downloaded/verified in this follow-up.
This is a real published missing-component route, not a request for a
prebuilt wayne adaptation feed. After parent review, the next separate
runner lane should preserve baseline evidence, inspect configured signed
5.1 repositories, acquire/check the pinned RPM and dependencies, and install
it through SDK zypper without disabling GPG checks or auto-trusting new keys:

```sh
# In a reviewed disposable SDK setup phase WITH network, not the offline probe:
sudo zypper ref
sudo zypper --non-interactive install 'qemu-usermode-static=5.1.0+git4-1.7.5.jolla'
rpm -q qemu-usermode-static
rpm -ql qemu-usermode-static
# Then rerun the fixture/probe in the existing offline namespace.
```

Before claiming this augmented lane qualified, preserve original repo URLs,
repomd identities, approved signing-key fingerprints, actual cached RPM
bytes/SHA256/signature output, dependency NEVRAs, and the installed emulator
SHA256. Abort on any version/hash/signature mismatch. This is **SDK plus an
explicit Sailfish RPM supplement**, not proof the original SDK archive
shipped a working emulator. The current archive-native gate must remain
failed for its original evidence; augmentation needs its own named verdict.

The official `sdk-assistant create` tooling-first/aarch64-target-second path
below is another supported setup route for later adaptation builds. Its
archive hashes and actual emulator locations must be acquired; do not assume
target installation alone fixes the engine's emulator path.

### Explicit Ubuntu fallback, not a silent replacement

Ubuntu's [Noble amd64 qemu-user-static package](https://packages.ubuntu.com/noble/qemu-user-static)
and [file list](https://packages.ubuntu.com/noble/amd64/qemu-user-static/filelist)
confirm `/usr/bin/qemu-aarch64-static`. An amd64 static emulator can execute
under the runner's x86_64 kernel while entered into an i486 SDK, without
needing that SDK's dynamic loader. This remains a candidate until exercised.

A separately reviewed fallback should use the runner's signature-verified
Ubuntu APT indexes to select an **exact** `qemu-user-static:amd64` version,
record its repository URL/version/Packages SHA256, download that exact `.deb`,
verify its SHA256 against the signed index chain, extract rather than install
its binfmt hooks, and record the extracted binary's SHA256. Copy only the
reviewed executable to `/probe/ubuntu-qemu-aarch64-static`. Invoke that path
explicitly on the same fixture and emit `emulator_source=ubuntu-supplement`
in a separate artifact/verdict, never replace SDK `/usr/bin/qemu-*` or claim
native success. No Ubuntu payload digest was acquired or fabricated here.
The controller now rejects augmented evidence submitted to its native gate.
A successful fallback still needs separately tested MIC/binfmt/scriptlet
integration before a real rootfs lane; `rootfs_qualified=false` remains.

This follow-up changes only the probe/controller, workflow naming, tests and
this document. No augmentation was executed, no CI dispatched and no push
performed by this worker.

---

## Initial metadata-only investigation (historical)

Observation date: 2026-12-06. Scope: SDK tooling only. No phone access, SDK archive
download, SDK execution, kernel/HAL/rootfs build, CI dispatch, release or push
was performed during this investigation. The main rootfs lock is unchanged.

## Decision

Use the **official SDK 3.13.5 / Platform SDK 5.1.0.11 i486 archive** as the
concrete bootstrap engine to qualify on a disposable standard GitHub runner.
Do not invent a 5.2 archive URL. The full official public target listing ends
at **5.1.0.11**; the current SDK release notes explicitly say its build targets
match Pispala 5.1.0. The `latest` Platform SDK and versioned 5.1 archive advertise
the same MD5 and byte size. This is evidence of intended aliasing, not a local
comparison of archive bytes.

The desired phone rootfs remains **5.2.0.22**, not downgraded by this proposal.
A MIC host engine and an image release are separate identities: a working 5.1
MIC engine is a candidate for processing a locked 5.2 RPM snapshot. That must
be tested later, not presumed. A matching prebuilt 5.2 SDK target/tooling was
**not found in the inspected public listings**. This does not prove that no
private/newer distribution channel exists.

We must build our own wayne adaptation from reviewed source and publish/lock
our own resulting RPMs. A missing prebuilt wayne feed is not the next research
request. SDK qualification can proceed independently of adaptation and kernel
builds; passing it does not resolve the Android 15 vendor/custom 4.19/hybris
compatibility tuple.

## Verified coordinates, not acquired archive hashes

| Component | Official versioned URL | Listed bytes |
|---|---|---:|
| Platform SDK engine | https://releases.sailfishos.org/sdk/installers/3.13.5/Sailfish_OS-5.1.0.11-Platform_SDK_Chroot-i486.tar.bz2 | 287317564 |
| Build tooling | https://releases.sailfishos.org/sdk/targets/Sailfish_OS-5.1.0.11-Sailfish_SDK_Tooling-i486.tar.7z | 476603520 |
| ARM64 build target | https://releases.sailfishos.org/sdk/targets/Sailfish_OS-5.1.0.11-Sailfish_SDK_Target-aarch64.tar.7z | 196094719 |

Actual small sidecar GETs yielded these **published MD5 values**, not SHA256
trust anchors:

- Engine: `be6edde8076e43147a816a2a1e927788`
- Tooling: `2516f8cd3be63ea23b75496b2a153510`
- ARM64 target: `24b40e5e6c1366996dc5a4a69a46e3b3`

No archive SHA256 has been acquired. Do not copy a sidecar's SHA256 into an
archive lock. [sdk-listing-observations.json](sdk-listing-observations.json)
records full-listing hashes, link counts, release enumeration, sidecar URLs,
sidecar text/hashes and explicitly null archive SHA256s.

## Python uncertainty reduced, not hand-waved away

Both i486 release primary metadata files were downloaded and their compressed
SHA256 verified against their respective repomd XML:

| Release | `python3-base` advertised | MIC advertised | Primary SHA256 |
|---|---|---|---|
| 5.1.0.11 | 3.11.15+git1 | 1.0.15 | `0d19f547cb8ac4b14a3de1ed09e18b22671206f5fa7aa0b483e29afadab7f89d` |
| 5.2.0.22 | 3.11.17+git1 | 1.0.16 | `795ca971f7910cde97f05a204dc6aa05958f38b22b4140ee22e0153f14f04d17` |

Thus "the current SDK must be too old for Python 3.9" is not established.
The package repositories advertise a suitable Python. An archive can contain
a different snapshot, so execution of `python3` **inside the acquired SDK**
remains mandatory. `Path.is_relative_to` in `scripts/build_sailfish_rootfs`
requires Python >=3.9. These metadata hashes are consistency observations,
not authenticated RPM signature validation. Exact RPM URLs, metadata checksums
and versions are in [rpm-metadata-observations.json](rpm-metadata-observations.json).

## Official MIC run environment

- The [Platform SDK installation guide](https://docs.sailfishos.org/Tools/Platform_SDK/Installation/)
  specifies Linux, an x86 CPU, sudo, a standard filesystem without `nosuid`,
  an installation path containing `sdks`, and roughly 3 GB minimum for SDK plus
  one build target. i486 is the **host tooling** architecture, not the phone.
  An x86_64 runner must actually execute its 32-bit userland; a tar listing is
  not enough. Unlike the historical docs example, our download never uses `-k`.
- The [toolchain reference](https://docs.sailfishos.org/Reference/Toolchain/)
  says MIC runs in the **build engine**, not the Scratchbox2 build shell.
  For the supported regular Sailfish SDK alternative, the official command is
  `sfdk engine exec mic ...`, not `sfdk build-shell` followed by MIC.
- [Target installation](https://docs.sailfishos.org/Tools/Platform_SDK/Target_Installation/)
  installs tooling first, then aarch64 target using `sdk-assistant create`.
  These are needed for building our own ARM64 adaptation RPMs with `mb2`, not
  for merely proving MIC's executable and imports start.
- MIC needs its Sailfish RPM/Python bindings and zypp backend; do not replace
  it with an unrelated host `pip install mic`. Sailfish's MIC configuration
  selects `pkgmgr=zypp`, with native engine runtime (no bootstrap fetching).
- Source inspected at [MIC 1.0.16 commit d8f382b5b1402ac9044558cf9029ee339a7e4ce9](https://github.com/sailfishos/mic/tree/d8f382b5b1402ac9044558cf9029ee339a7e4ce9):
  `mic/creator.py` accepts `--arch=aarch64` and `--record-pkgs=name,url`;
  `rpm/mic.conf` selects zypp; `mic/utils/misc.py:768-835` selects a static
  `/usr/bin/qemu-aarch64` or `qemu-aarch64-static`, copies it into the generated
  root, mounts/registers `binfmt_misc` and may use modprobe/mount. Explicit QEMU
  execution is therefore **not** the full transparent MIC/binfmt integration.
  The metadata-matching MIC 1.0.15 tag resolves to
  `95f49e49563ed76301ac6ffcded4ab624f5d6183`; it was not executed here.

A real rootfs launcher must also qualify private mounts, binfmt registration,
RPM scriptlets and a dependency-solved signed offline repository. The current
recipe uses `unshare --net`; do not weaken that isolation or signature gates.

## Probe delivered here

`.github/workflows/sdk-qualification.yml` is manual-only, read-only token,
standard `ubuntu-24.04`, 20-minute timeout, with two separate review stages:

1. **acquire** (default): download only the fixed official engine archive on
   the runner, record actual SHA256, headers, size, source SHA and MD5 sidecar.
   Never extract or execute it. Preserve small evidence artifacts, not an OS.
2. **qualify**: require a separately reviewed 64-lowercase-hex SHA256 before
   downloading; rehash and refuse mismatch before extraction. In a private
   mount/network namespace, enter the SDK using a deliberately minimal direct
   chroot. No home/checkout/credential or broad `/parentroot` binds; only proc
   and four harmless device nodes. Do not invoke an unreviewed SDK helper.
   Record the actual `sdk-chroot` file hash for later launcher review.

The runtime checks cover SDK Python >=3.9, `rpm`, `rpmkeys`, MIC version/help,
zypp/RPM imports and native runtime configuration, MIC's aarch64 policy,
network namespace creation, and execution of a tiny static AArch64 syscall
fixture with the SDK's own static QEMU. The fixture is not a kernel, HAL or
rootfs; the runner assembles it using Ubuntu's ARM64 binutils. No target or
host QEMU is silently injected to hide an SDK gap.

All required checks must pass. Missing commands, timeout, wrong SDK release,
old Python, missing CLI options or wrong ARM64 output fail the gate. Evidence
uploads use `always()`. Acquisition success is **not qualification**; every
verdict explicitly retains `rootfs_qualified=false` and
`device_boot_tested=false`. The probe deliberately does not install targets,
register binfmt or run `mic create` without `--help`.

The direct-chroot probe does not certify the official interactive `sdk-chroot`
mount setup. Chroot is not an adversarial security sandbox: reviewed official
SDK code executes with runner privilege, so do not add repository/environment
secrets or run untrusted SDK payloads. This is a prerequisite tool check, not
the final image launcher.
Both GitHub action pins were checked against their exact version tags.

## Next executable step (parent review first; not run here)

Review/cherry-pick the scoped commit from this checkout. After separately
authorizing its push/dispatch, run **only acquisition** on the reviewed ref:

```sh
gh workflow run sdk-qualification.yml --repo DevHamid/SailfishOS-wayne \
  --ref REVIEWED_REF -f mode=acquire
```

Read the resulting `archive.json` and download evidence; review the trust
basis (HTTPS plus the actual acquired digest is not a vendor signature).
Only after a second decision:

```sh
gh workflow run sdk-qualification.yml --repo DevHamid/SailfishOS-wayne \
  --ref REVIEWED_REF -f mode=qualify -f sdk_sha256=REVIEWED_ACTUAL_SHA256
```

If engine Python passes, there is no reason to rewrite the recipe for Python
3.8. If it does not, the supported official engine-upgrade mechanism is
`sudo ssu re EXACT_RELEASE; sudo zypper ref; sudo zypper dup` **inside the SDK**
([installation guide, Updating](https://docs.sailfishos.org/Tools/Platform_SDK/Installation/#updating-the-sailfish-platform-sdk)).
This changes the SDK snapshot: capture the resulting package/repository set,
verify signatures and rerun qualification rather than pretending it is still
the original archive. A 5.2 upgrade is a candidate, not an executed result.

After engine success, acquire/review hashes for the published tooling and
ARM64 target on the runner, then in a normal reviewed Platform SDK session:

```sh
sdk-assistant create SailfishOS-5.1.0.11 VERIFIED_TOOLING_ARCHIVE.tar.7z
sdk-assistant create SailfishOS-5.1.0.11-aarch64 VERIFIED_TARGET_ARCHIVE.tar.7z
sdk-assistant list
```

Next build **our source adaptation**, initially just a small reviewed RPM
using `mb2 -t SailfishOS-5.1.0.11-aarch64 build`, with kernel compilation
excluded. For true 5.2 target/tooling qualification, inspect the installed SSU
repository configuration and use the documented target/tooling update path
(or obtain an official 5.2 target channel), preserving resulting snapshots.
Do not relabel a 5.1 target as 5.2 or promote successful engine help output
into 5.2 ABI/BSP qualification.

## Local verification and remaining limits

RED/GREEN tests were executed for each controller behavior, followed by:

```sh
/opt/data/cache/scratch/sfos-test-env/bin/python -m pytest -q tests
```

Result: **36 passed, 49 subtests passed**. Workflow YAML parses, all embedded
shell and the namespace launcher pass `bash -n`, and `git diff --check` is
clean. Negative CLI runs reject an empty reviewed SHA and reject local runtime
execution outside the Actions/root guard.

No SDK archive has been downloaded, extracted, trusted or run. Neither the
ARM64 fixture nor the workflow has been executed on a runner. Local ARM64
binutils/QEMU were absent; syntax/unit tests are not execution evidence for
those components. The exact 5.2 tooling/target lane, transparent binfmt setup,
real image creation and BSP remain separate gates, not claimed completions.

Additional authoritative references:
- [Current SDK and release notes link](https://docs.sailfishos.org/Tools/Sailfish_SDK/)
- [SDK 3.13 release notes](https://forum.sailfishos.org/t/30094)
- [Regular SDK installation, Docker/VirtualBox engines](https://docs.sailfishos.org/Tools/Sailfish_SDK/Installation/)
- [Platform SDK package builds](https://docs.sailfishos.org/Tools/Platform_SDK/Building_Packages/)
