# Wayne headless rootfs bring-up

## Status and scope

**Code/design, not a device boot result.** The existing verified releases are
boot-only. This change adds a guarded root transition, authenticated USB serial
rescue/management, and an executable, provenance-gated offline MIC recipe. It does **not** assert that
Sailfish has booted, that USB enumerates on this handset, or that a compatible
Sailfish/droid-hal tuple already exists. Do not dispatch a kernel/rootfs build just
to read this document. Start with `python3 scripts/build_sailfish_rootfs --dry-run`.

Read [research-daily-driver.md](research-daily-driver.md) first. Its IPA observations
are a historical snapshot: later repository commits restored the IPA compile
path. This work neither changes those driver fixes nor claims runtime IPA works.
The milestone remains **initramfs -> real Sailfish systemd -> authenticated shell
with rollback**, before display, telephony, suspend or Waydroid diagnosis.

Partition identity comes from [device-bringup-data.md](device-bringup-data.md):
A-only, boot p58, recovery p59, Android system p61, vendor p62, userdata p64.
The Android `android-verity` mapping covers **system p61**; p61 is not our rootfs
and must not be treated as a separate writable "verity repair" target.
No script here flashes any partition, formats data, repairs a filesystem,
decrypts userdata, modifies a verity table/hash tree, or writes NV/calibration.
The evidence-capture script only reads an already-authorized Android session.

## 1. Inputs and explicit gates

A later authorized boot trial needs **all** of the following:

* Off-device, hash-checked backups of the handset's known-good boot, and a tested
  physical-button recovery/fastboot route that does not depend on Sailfish.
* A boot bundle built from the intended commit, kernel/config and matching static
  ARM64 BusyBox + `wayne-early`. Preserve the real bootdevice/USB controller args.
* Current Android userdata evidence; a readable **unencrypted** ext4/f2fs backing
  store; and a complete Sailfish directory at `/data/.stowaways/sailfishos`.
* A reviewed release/SDK/RPM/BSP provenance lock (section 5), real systemd, and
  rootfs static recovery executables **byte-identical** to the boot ramdisk's.
* A nonempty SHA512-crypt lab password hash supplied privately to **both** ramdisk
  packaging and rootfs provisioning. No default password exists. Missing evidence
  prohibits handoff; missing ramdisk credentials leaves rescue root **locked**.

The committed lock intentionally has `status: blocked-unresolved-inputs` and null
release/SDK/BSP inputs. These are open engineering dependencies, not fake pins.
The existing Android manifest and droid-hal packaging remain scaffolds. A Mi A2
archive is **not** a proven wayne base; an ARM64 kernel is not proof that arbitrary
32-bit/64-bit Sailfish userspace and Android vendor versions form a working tuple.

### Read-only evidence capture (PC, while known-good Android is running)

```sh
python3 scripts/capture_userdata_evidence --output private-bringup/userdata-evidence
# Optional --serial selects an already-authorized adb device.
```

This captures the Android fstab candidates (with source-path comments), just
`ro.crypto.state`/`ro.crypto.type`, raw p64 `blkid`, timestamp, device identity and
SHA256 manifest. It does not pull a rootfs or issue write/format commands. If
`su`, raw `blkid`, identity or fstab capture fails, stop and investigate; do not
invent an "unencrypted" capture. Review the resulting files before packaging.
Never substitute the ramdisk's Linux six-field `fstab.wayne` for Android's
five-field fs_mgr fstab.

**Freshness limitation:** this is a trusted operator capture, not a live Android
property server or cryptographic proof of present state. UUID binding detects
replacement/reformatting, but encryption policy can change without UUID changes.
Recapture immediately before a trial and after any Android/storage change.
Runtime fscrypt probes are an independent second gate, not decryption. No override
flag exists. Encrypted or unknown userdata requires a separately engineered,
reviewed storage/decryption plan; **"format data" is not routine bring-up**.

## 2. Exact early-init and encryption decisions

`device/xiaomi/wayne/init/init.sfos` is shell PID 1, not hybris Android init. It
mounts devtmpfs/proc/sysfs and a tmpfs `/run`, sets up lab ACM, and records:

1. An unmistakable EARLY PID1 marker and the effective `/proc/cmdline`.
2. Rejection of `root=`, `dm=`, `skip_initramfs` and conflicting
   `androidboot.veritymode`. Hardware/other arguments are not rewritten.
3. The running `/proc/config.gz`: dm-verity variants must be disabled in the
   actual kernel. The packer also checks the resolved kernel config. This is an
   **image-local prohibition**, not a disk-metadata workaround. Active `/sys/block/dm-*`
   is refused rather than removed. No userspace script can rescue a ramdisk that
   the kernel already skipped: absence of the EARLY marker is a boot-path issue.
4. Bounded wait for `/dev/mmcblk0p64`; sysfs must report `PARTNAME=userdata`.
   There is no guessing another partition or following a system dm mapping.
5. Captured crypto state/fstab policy and the live raw BusyBox `blkid` signature.
   Only ext4 or f2fs is accepted; no recognizable signature means UNKNOWN,
   potentially FDE/metadata encryption, **not** permission to format.

The pure `userdata-policy.sh` rejects malformed, recovery-style or Linux fstab
rows, missing `/data`, conflicting/wrong devices, encryption-required flags,
missing/contradictory properties and a missing/changed raw filesystem UUID.
Alternate ext4/f2fs rows for the same physical userdata are accepted.

Key policy (actual code):

```sh
# Only these physical identities are accepted, never /dev/dm-*:
# /dev/(block/)mmcblk0p64 or the known c0c4000/bootdevice/by-name/userdata path.
# Android fs_mgr flags classify:
# fileencryption|forcefdeorfbe -> encrypted-fbe
# forceencrypt -> encrypted-fde
# metadata_encryption|keydirectory -> encrypted-metadata
# encryptable=footer alone is NOT proof of encryption or of plaintext.
[ "$state" = unencrypted ] || return 1
[ -z "$crypto_type" ] || return 1
# A matching, nonempty captured/live UUID is also mandatory.
```

After that preliminary gate, probe userdata **read-only without journal replay**:

```sh
# ext4: ro,noload; f2fs: ro,norecovery
run mount -t "$fstype" -o "$ro_opts" "$DATA" /data
run /bin/wayne-early probe /data
```

The static helper opens directories with `O_NOFOLLOW|O_DIRECTORY` and calls
`FS_IOC_GETFLAGS`. `flags & FS_ENCRYPT_FL` is an FBE hard stop, **even if keys were
somehow present**; an unsupported ioctl/read error is UNKNOWN and also stops.
The shell probes Android's visible top-level directories and usual user,
user_de, misc_ce, misc_de and media children, plus `.stowaways` and `sailfishos`.
This is not an exhaustive recursive encryption audit and cannot validate stale
operator evidence; standard Android layout is an explicitly unverified assumption.
An ext4/f2fs signature alone is never treated as proof of plaintext.

The root and its ancestors must be real, nonredirected directories; dev/proc/sys/
data/run must be real directories. Static recovery binaries must match the boot
ramdisk. `chroot ROOT wayne-early verify-init` resolves `/sbin/init` **inside** the
root and requires an executable AArch64 ELF at the real systemd path; then
`chroot ROOT /sbin/init --version` checks its loader/libraries without starting PID 1.
This preflight chroot is **not** the final root transition.

Only after all gates does init unmount the no-replay probe mount and remount raw
userdata `rw,noatime`. A dirty filesystem that cannot mount safely is a stop, not
a request to repair it automatically. RW mounting can replay the normal journal;
this is a real write, permitted only after the plaintext gate. Rootfs mount paths
must not have separate `/usr` or unresolved required external mounts.

## 3. Systemd handoff and failure handling

The shell bind-mounts the root directory at `/newroot`, syncs logs and performs:

```sh
trap 'fail "PID1 exec launcher failed"' 0
exec /bin/wayne-early switch-root "$@"
```

`wayne-early.c` remains PID 1. It checks the old filesystem is ramfs/tmpfs, verifies
newroot is on a distinct backing filesystem, makes mount propagation private,
and uses native `MS_MOVE` syscalls for `/sys`, `/proc`, `/data`, `/dev`, `/run`, in
that order. Each move is logged; on a failure before the root move it reverses
**only completed moves** and execs static BusyBox rescue.

The decisive root transition is:

```c
chdir("/newroot");
mount(".", "/", NULL, MS_MOVE, NULL);
chroot(".");
chdir("/");
/* verify_init() again resolves /sbin/init -> real ARM64 systemd */
argv[1] = "/sbin/init";
execv(argv[1], argv + 1);
```

The exact production code checks every syscall. This is a **native switch_root**,
not a chroot-only workaround: the new root mount is moved onto `/` before chroot.
It deliberately replaces BusyBox's delete-first switch_root sequence so that
errors before the root move retain rescue material; the small old initramfs is
not recursively deleted and remains a bounded memory cost until reboot. BusyBox's
applet is still packaged, but is not the final PID1 launcher. This is a diagnostic
tradeoff, not a production memory-reclamation claim.

Expected topology: `/` is the bind-mounted Sailfish directory on p64, `/data` is
its retained userdata filesystem, and dev/proc/sys/run are moved live mounts.
The existing configfs gadget and pstore submount move with `/sys`. Kernel init
argv (`"$@"`) and environment are retained; `/proc/cmdline` remains unchanged for
hybris consumers. The full Android cmdline is **not** eval'd or passed as systemd
CLI arguments. No Android `.rc` services are launched by this shell.

A systemd `execv`/loader failure is caught in static PID 1 and enters the rootfs's
static BusyBox rescue. Post-root namespace failure attempts both static rescue
locations before keeping PID 1 alive. Loss of kernel/UDC/USB/capability support,
a failed mount rollback, or systemd crashing **after a successful exec** may still
require hardware recovery; a process cannot supervise its replacement as PID 1.
Do not claim that an arbitrary kernel failure is recoverable over USB.

## 4. Authenticated management without a screen

### Provisioning and PC access

Create a long, unique, disposable lab password hash interactively on the PC:

```sh
umask 077
mkdir -p private-bringup
openssl passwd -6 > private-bringup/rescue.hash
```

Do not pass plaintext passwords on the command line, commit hashes/captures, or
paste credentials into chat. The hash is a secret too: boot/rootfs artifacts
contain it and permit offline guessing. Restrict artifact access; do not publish
a bring-up image with a credential reused anywhere else.

A later CI assembly uses **the same** hash file for `sfos_image.py ramdisk
--password-hash-file ...` and `.github/scripts/prepare_wayne_rootfs.py` (the MIC
recipe invokes the latter automatically). The rootfs provisioner sets the existing
root account's hash and a static BusyBox shell, installs a native systemd getty
drop-in, retains password authentication, and adds ttyGS0 to securetty.

The ramdisk/rootfs gadget script creates **ACM only**, never mass storage, adb or
telnet. It refuses to steal a UDC from another bound gadget. It expects the sole
UDC name to contain `a800000`, derived from the captured controller argument;
actual enumeration is unverified. Linux Foundation example VID/PID values are
**private-lab only**, not assigned shipping identities. No IP addressing, DHCP,
Wi-Fi association or display is required.

On the PC after enumeration:

```sh
python3 scripts/wayne_console --device /dev/ttyACM0
# Or omit --device only when exactly one matching wayne /dev/serial/by-id entry exists.
```

The wrapper uses picocom or screen at 115200. Use a trusted physical cable/host;
serial login is authenticated but is not SSH-encrypted. Press Enter, log in as
`root`, and enter the separately provisioned password. There is **no** default,
`getty -n`, `login -f`, blank password or automatic root shell. Missing credentials
leave the account locked. Rescue is a supervised BusyBox getty/login loop; PID 1
waits/reaps children and retries setup if the serial node has not appeared.
If native dynamic commands are broken, invoke applets explicitly through
`/usr/libexec/wayne/busybox` in real-root rescue or `/bin/busybox` in ramdisk rescue.
The already-bound gadget normally survives a loader failure; transport failure
itself still falls under the hardware-recovery boundary above.

Once systemd runs, `wayne-bringup.target` wants the transport and
`serial-getty@ttyGS0.service`, independently of graphical/radio services. The
rootfs masks usb-moded to avoid two owners of the gadget. It also masks
`droid-hal-init` and oFono until startup/storage review. These masks do **not** prove
kernel firmware/autoboot or NV activity is impossible.

### What to measure from the authenticated shell

```sh
cat /proc/1/comm
readlink /proc/1/exe
cat /proc/cmdline
findmnt /
findmnt /data
systemctl --failed --no-pager
systemctl status wayne-usb-serial.service serial-getty@ttyGS0.service --no-pager
journalctl -b -o short-monotonic --no-pager
cat /run/wayne-initramfs.log
cat /data/.stowaways/bootlogs/last-initramfs.log
```

Acceptance requires **real systemd as PID 1**, correct root and data mounts,
authenticated login across repeated cold boots, and exported logs. Do not infer
this from a green parser test. Radio, display, input and suspend follow from this
shell. If Wi-Fi/SSH is later desired, add a matching signed OpenSSH package to the
locked snapshot, configure public-key-only authentication and verify its host-key
fingerprint through this authenticated serial session before trusting network
access. This change does not claim Wi-Fi drivers/firmware or an SSH daemon work.

For the HAL milestone, inspect the installed droid-hal RPM's actual unit and
ExecStart/import chain, pinned Android init/services and vendor/firmware mounts.
Only after explicit review unmask/start the actual adaptation unit from serial.
Do not start the draft `qcrild` from the copied `.rc`, mount on-phone Android-15
vendor files into an unqualified Android-10 BSP, or run competing service managers.
The first headless target intentionally makes no claim that HAL services started.

## 5. Rootfs source, provenance lock and later CI recipe

**Chosen source:** build a new `aarch64` filesystem image using official Sailfish
HADK/Platform SDK + MIC and an exact-release signed Sailfish RPM snapshot, with
locally built, same-target wayne droid-hal/config/version RPMs. No generic Ubuntu
rootfs, fake init, Mi A2 prebuilt image or moving `sailfish_latest` repository is
accepted as a substitute. The new `rootfs/wayne-headless.ks.in` is separate from
the old armv7hl/template kickstart; it requests the real adaptation package set.
The old template is not quietly promoted to a verified source.

**Provenance actually pinned here:** kickstart SHA256 and retrieved reference
commits: MIC `d8f382b5b1402ac9044558cf9029ee339a7e4ce9`, droid-hal-device
`775f6c05123ca7e58422df1fcfd51943eb56920f`, hybris-boot
`a456e5c89d1110da18314dc1f7a4b5712fc5279c`. These identify inspected implementations,
not a qualification of their compatibility with this BSP.

**Still unapproved as build inputs:** exact Sailfish release, SDK archive SHA256,
complete signed RPM/repodata/key snapshot, resolved Android manifest hash,
kernel/config identity, vendor/firmware snapshots and adaptation NEVRAs. Public
release/SDK candidate URLs are now resolved below; that does not qualify a BSP.
The committed lock refuses a real build until these are populated/reviewed and
`status` is explicitly set to `locked`. Do not fill these with invented values.
A snapshot lock is content-addressed; it is not a promise of bit-reproducible
MIC output or a boot-tested adaptation. Upstream helper/reference pins do not
pin every Android repo: record a fully resolved `repo manifest -r` separately.

### Public-source resolution: 2026-12-06

**Verdict: source reuse is plausible; an existing, qualified device-HAL RPM feed
is not resolved. The recipe remains fail-closed.** The Mi A2 lead is real, but it
is not a current or known-good Android-10 donor. Machine-readable source pins,
repository metadata observations, exact SDK URLs and actionable input requests
are in [`rootfs/upstream-sources.json`](../rootfs/upstream-sources.json).
`--dry-run` now exposes these separately from approved build inputs; it never
copies a candidate URL/version/checksum into the lock.

#### What exists, and what does not follow from it

* The archived [SailfishOS-MI-A2 organization][R1] publishes real
  [droid-hal-jasmine_sprout][R2], [droid-config-jasmine_sprout][R3] and
  [droid-hal-version-jasmine_sprout][R4] sources. Inspected source updates are from
  2021; GitHub marks these repositories archived (2023-08-01). No maintained
  5.1/5.2 Mi A2 port was found in the reviewed GitHub sources or forum searches.
* The highest/newest candidate tag is [20210726][R5], **Sailfish 4.1.0.24**, and
  its actual title is **“Build 20210726 (non-booting)”**, `prerelease=true`.
  The release lists `sailfishos-4.1.0.24-20210726-jasmine_sprout-shou.zip` plus
  `lineage-17.1-20210724-UNOFFICIAL-jasmine_sprout.zip`; these are installer ZIPs,
  **not an RPM repository or a known-good wayne rootfs**. The small published
  SHA256 sidecar was retrieved (value in the JSON report); neither large archive
  was downloaded, checksum-verified locally or boot-tested. GitHub's
  `releases/latest` instead selects [20210323][R6], **4.0.1.48**, whose notes call
  it the first preview aarch64 build. Do not confuse that non-prerelease selection
  with the later, explicitly broken 4.1 candidate.
* The release's Android-10 / `hybris-17.1` requirement is corroborated by the
  [manifest][R7] and HAL spec. The inspected donor kernel is **4.4.247** at
  `23caa3a67c005f0ed156bc98ad2f3f0bc3c28907`.[R8] Source pins/submodule pins in
  the JSON report identify source state, **not** the exact binaries inside a ZIP.
* The donor [adaptation pattern][R9] names `droid-hal-jasmine_sprout`,
  `droid-hal-jasmine_sprout-img-boot`,
  `droid-hal-jasmine_sprout-kernel-modules`, `droid-hal-version-jasmine_sprout`
  and `droid-config-jasmine_sprout-{sailfish,pulseaudio-settings,policy-settings,preinit-plugin,flashing,bluez5}`.
  There is no evidence here for a standalone package named `droid-hal-img-boot`.
  **No exact binary NEVRAs, standalone RPM release assets, device-specific RPM
  baseurl or jasmine OBS project were resolved.** The spec names are not proof
  that a signed binary is currently downloadable.
* The donor [kickstart][R10] references OBS project **`nemo:devel:hw:common`**.
  Its current reachable baseurl is
  `https://repo.sailfishos.org/obs/nemo:/devel:/hw:/common/sailfish_latest_aarch64/`.
  `repo.merproject.org` redirects there. Its inspected, checksum-matched primary
  metadata has **no jasmine_sprout/wayne device HAL**. It is a common support feed,
  not the missing adaptation feed, and its moving `latest` target is not a lock.
  The public [Xiaomi OBS index][R11] has no jasmine/wayne entry. OBS web search
  returned HTTP 401; this was not an exhaustive authenticated OBS search.
* [Forum search for `jasmine_sprout`][R12] returned no posts; `"Mi A2"` returned
  an unrelated old-phone-list topic. The [SDM660 discussion][R13] concerns mainline
  support, not RPM coordinates, and the [community port table][R14] did not list
  Mi A2. These bounded negative results do not prove no private/other port exists.

#### Actual upstream releases and SDKs (not approved build pins)

The “latest is 5.1.x” premise is out of date **on December 6, 2026**:
[Finlayson **5.2.0.22**][R15] was released to all on **October 26, 2026**.
The preceding 5.1 release is [Pispala **5.1.0.11**][R16], released to all on
**June 16, 2026**. Neither has a qualified Mi A2/wayne HAL in the found sources.

The [official SDK inventory][R17] resolves these exact historical/candidate lanes:

| Role | Platform SDK | SDK installer directory | Archive / SDK build tools |
|---|---|---|---|
| Reproducible 5.1 research candidate, NOT qualified | 5.1.0.11 | 3.13.5 | [Platform chroot][R18]; [i486 tooling][R19]; [aarch64 target][R20] |
| Archived 4.1 donor research, explicitly non-booting image | 4.1.0.24 | 3.5.7.deprecated | [Platform chroot][R21]; matching 4.1.0.24 tooling/target links are recorded in JSON |

All six Platform SDK/tooling/target URLs in the JSON report returned HEAD 200.
Only inventories/headers were fetched; **no SDK SHA256 or runtime qualification is
claimed**. Advertised sidecars are MD5, not a reviewed SHA256 acquisition record.
The [target directory][R22] did not list 5.2.0.22 tooling/targets when inspected;
do not manufacture a matching filename or assume the 5.1 chroot qualifies 5.2.
The [official target installation guide][R23] distinguishes the i486 host tooling
from the aarch64 build target; the chroot's i486 suffix is not the phone's ABI.

The exact base RPM sources below all returned real `repodata/repomd.xml` for
5.1.0.11 (GET 200 and primary metadata parsed). These are **not** a full solved,
signature-verified snapshot or the missing HAL feed:

```text
https://releases.jolla.com/releases/5.1.0.11/jolla/aarch64/
https://releases.jolla.com/releases/5.1.0.11/hotfixes/aarch64/
https://releases.jolla.com/features/5.1.0.11/customers/jolla/aarch64/
https://releases.jolla.com/jolla-apps/5.1.0.11/aarch64/
```

The Jolla base indexes for **4.1.0.24**, **5.1.0.11** and **5.2.0.22** also
returned real metadata. Their repomd and compressed-primary SHA256s and selected
binary URLs/NEVRAs are recorded in JSON, without downloading RPM payloads. A
concrete solver blocker was removed: the 5.1 indexes publish **`sailfish-version`**
(`5.1.0-1.13.11.jolla.noarch`), not the recipe's prior `sailfish-release`
requirement (no provider found in the four inspected 5.1 feeds). The kickstart
and required inventory now use `sailfish-version`; explicit `gnu-bash` selects
real GNU Bash rather than either provider of the virtual `bash` capability.
This correction is **not** proof that the remaining minimal KS dependencies solve.

#### Why common hardware does not make the donor binary-safe

The Mi A2 [BoardConfig][R24] actually inherits **wayne-common**, whose config
inherits SDM660-common and selects `wayne_defconfig`.[R25] This is strong source
reuse evidence for SDM660/Adreno 512 and shared board services, **not** identical
boot/storage firmware. Mi A2 explicitly enables **A/B, system-as-root and
recovery-as-boot**; its [fstab][R26] uses `slotselect`. Its archived droid-config
[flash-partition map][R27] sets `boot` to **mmcblk0p62**. On this wayne, **p62 is
vendor**, boot is **p58**, recovery **p59**, and userdata **p64**. Copying that map
or the donor slot-switching installer would target the wrong storage.

Therefore author/review **wayne-specific droid-config and generated HAL mounts**:
A-only partition aliases and vendor/firmware mount policy; remove/exclude donor
slot/OTA/boot-flash hooks; preserve the tested wayne header, attached DTBs, panel
selection and USB/bootdevice args; review the effective cmdline against section 2.
The donor SDM660 BoardConfig uses an `Image.gz-dtb`, 4096-byte pages and the
`a800000.dwc3` controller, but does not prove the current wayne DTBs or panel
selection are interchangeable. Current wayne CI uses a custom **4.19.325** tree,
not the donor **4.4.247**; saved Android captures are **Android 15**, not Android 10.
The Mi 6X-specific archived vendor tree is only `hybris-16.0`, while the donor's
common trees publish `hybris-17.1` (pins recorded in JSON). A fully resolved,
wayne-specific Android-10/BSP + kernel/vendor/firmware ABI review/build is still
needed; neither “same SDM660” nor a bootable kernel establishes it.

Do **not** copy the donor full adaptation pattern wholesale: it includes flashing
and radio/UI components, plus `droid-fake-crypt`. That package name is not evidence
of supported FBE/FDE decryption, and cannot bypass our `/data` policy. A headless
systemd milestone keeps HAL/radio masked until startup/storage review; it does
not require proving the screen or enabling the donor flashing pattern first.

#### Exact unblock contract for a human/next authorized CI round

1. **Choose a lane, then acquire exact SDK bytes on the PC.** For the 5.1 research
   lane use Platform **5.1.0.11**, installer **3.13.5**, and the actual linked
   target/tooling above; provide reviewed SHA256s and prove the disposable runner
   has Python **>=3.9**, MIC/RPM tools and ARM64 execution support. The recipe
   uses modern Python; do not assume an old SDK chroot includes it. The 4.1 lane
   is archival diagnosis, not a known-good baseline; a 5.2 lane needs separately
   qualified SDK/build-tool coordinates. Keep `release`/`sdk.*` null until review.
2. **Supply or build the missing signed wayne adaptation.** Provide a real RPM
   baseurl (or exact OBS project + target resolving to it), metadata/key
   fingerprints, and artifact URLs/SHA256s + full epoch-qualified NEVRAs for
   `droid-hal-wayne`, `droid-config-wayne`, `droid-hal-version-wayne` plus every
   dependency. These are required output names, **not found binary versions**.
   If a porter supplies donor RPMs, first identify their source tuple and rework
   wayne mounts/DT/boot hooks; simply renaming jasmine RPMs does not qualify them.
3. **Populate every explicit lock identity.** `repositories` is a list of
   `{role: base|adaptation, url: HTTPS_BASEURL, repomd_sha256: SHA256}` records
   (multiple base feeds allowed). `sdk.version` is the Platform SDK release,
   separate from the chosen rootfs release. Supply tuple `android_version`,
   `hybris_branch`, `android_manifest_url` + hash of fully resolved `repo manifest
   -r`, `kernel_repo`, `kernel_version`, `kernel_commit`,
   `kernel_config_sha256` of the resolved patched config, `vendor_source`,
   `firmware_source` and both snapshot hashes. Add `droid_config_nevra` and
   `droid_hal_version_nevra` beside `droid_hal_nevra`; the recipe now checks **all
   three** against installed RPMs. Reference pins alone are not this tuple.
4. **Stage a complete signed dependency snapshot and reviewed launcher.** Copy
   the same `repositories` and `tuple` into `provenance.json`, lock every input
   byte, acquire/authenticate keys and solve the corrected KS. The current
   workflow is still boot-only; a disposable SDK/rootfs launcher, including
   Python availability and staged read-only inputs, remains to be implemented
   and exercised **after** these gates clear. Hash/signature/metadata reachability
   tests are not a rootfs, systemd boot or handset proof.
5. **Preserve the independent device gate.** Off-device rollback, fresh crypto
   evidence and a genuinely readable unencrypted stowaways backing store are
   mandatory. Encrypted/unknown `/data` stops handoff; engineer a non-destructive
   storage/decryption plan, **never format userdata**. Provision the same private
   rescue credentials and static binaries, then measure PID 1, mounts and
   authenticated USB ACM first. SSH remains a later separately verified option.

No local hardware/rootfs/HAL build, rootfs CI dispatch, release workflow, release,
phone write or userdata-formatting operation was performed for this research.

### Prepare the later build, without spending CI minutes now

Download large SDK/base packages to the **PC first**; never send an agent to pull
a full rootfs from GitHub over Tailscale. Stage a reviewed input directory:

```text
inputs/
  RPM-GPG-KEY-wayne          # reviewed Jolla + local adaptation public keys
  provenance.json           # release, exact tuple, rpm_origins entries
  repo/repodata/...          # immutable complete local repository metadata
  repo/.../*.rpm             # base + adaptation + ALL resolved dependencies
```

Every regular file (including keys, repodata and provenance.json) must appear as
`relative/path: sha256` in lock `files`; symlinks and extra/missing/changed files
are rejected. `provenance.json` must contain the exact `release`, the same `tuple` and
`repositories` objects as the lock, and `rpm_origins` mapping each RPM-relative path to original
`https://` artifact URL and `sha256`. Record the Android manifest, build run/source
commits, original signed metadata and signing-key fingerprints in this acquisition
record. Review signatures/key ownership on acquisition; a hash of an untrusted
key is not independently proof of vendor authenticity.

The real recipe also verifies every RPM signature using **only** the locked
imported keys in an isolated RPM database. Unsigned locally built adaptation
RPMs must be signed with the reviewed lab key, not accepted with an unsigned flag.
Package names and dependency availability in this conservative headless KS still
need resolution against the selected release; a solver failure is a blocker.

Dry-run is offline and unprivileged:

```sh
python3 scripts/build_sailfish_rootfs --dry-run
# With a completed lock and local snapshot, also verify all input bytes:
python3 scripts/build_sailfish_rootfs --dry-run --lock LOCK.json --inputs INPUTS
```

The actual later Actions SDK job (NOT run here) must verify/extract the exact SDK
archive into a disposable runner environment, set `GITHUB_ACTIONS=true` and set
`WAYNE_PLATFORM_SDK_SHA256` to its verified hash. The marker is a launcher attestation,
not proof by itself that the running SDK was correctly extracted. Supply the same
BusyBox/helper bytes used in the boot image, and call inside that SDK as root:

```sh
python3 scripts/build_sailfish_rootfs --lock LOCK.json --inputs INPUTS \
  --sdk-archive /cache/verified-platform-sdk.tar.bz2 \
  --busybox /cache/boot-busybox --early-helper /cache/boot-wayne-early \
  --password-hash-file /secrets/wayne-rescue.hash --output /work/rootfs-out
```

The executable recipe validates locks/hashes/signatures, runs
`unshare --net mic create fs --arch=aarch64 --record-pkgs=name,url`, verifies actual
installed package inventory and droid-hal NEVRA/startup unit, provisions management,
then packages the tree with numeric owners/xattrs/ACLs/SELinux metadata. It emits
`sailfishos-wayne-rootfs.tar.gz`, installed package inventory, resolved lock,
rendered kickstart, build-info with Actions source/SDK/static-binary hashes, and
SHA256SUMS. The network namespace enforces offline resolution. Rootfs/SDK downloads,
AOSP/HAL compilation, installation to phone and flashing are **not** performed by
this script or the existing boot workflow. Creating the missing adaptation RPMs
in HADK remains separate, potentially expensive work.

The existing boot workflow now adds cheap host checks before kernel work, enables
and checks systemd/configfs ACM requirements (including previously-disabled FHANDLE),
cross-compiles only the small static helper, verifies required BusyBox applets by
QEMU execution and checks a public synthetic SHA512-crypt test vector. It can take
private evidence staged at `$RUNNER_TEMP/wayne-userdata-evidence` and optional
`WAYNE_RESCUE_PASSWORD_HASH` Actions secret. Staging that protected evidence and a
locked SDK/rootfs job are responsibilities of the **next** authorized CI round.
This change adds no automatic rootfs download/job and dispatches nothing.

## 6. Installation boundaries, logs and rollback

Before any authorized phone write, verify boot/rootfs hashes and backups on the
PC, prove recovery entry, and confirm plaintext userdata. Extract only in a
trusted recovery with compatible tar support, to a new staging directory on the
same userdata filesystem, preserving ownership/modes/xattrs. Verify content,
then rename to `.stowaways/sailfishos`; do not overlay a running root or destroy
an earlier root. No installer is shipped that can bypass the encryption gate.
The recipe itself only writes a CI staging tree/archive.

* Early decisions go to console, `/run/wayne-initramfs.log`, and `/dev/kmsg` when
  available. Ramoops/PSTORE_CONSOLE may retain those kernel-console messages.
  Mounting `/sys/fs/pstore` does **not** create a generic writable pstore log file;
  retention requires working reserved RAM/backend/config and is unverified.
* After the plaintext gate and RW mount, logs are copied/appended to
  `/data/.stowaways/bootlogs/last-initramfs.log` (previous boot retained as
  `previous-initramfs.log`), with mode-restricted directory and symlink refusal.
  Logging descriptors survive mount moves; systemd inherits console but log FDs
  are close-on-exec. Read-only/encrypted/unknown userdata cannot safely receive
  that persistent file: console/kmsg/ramoops and authenticated RAM rescue are
  the fallback. Sudden power loss can still lose buffered logs.
* **A-only rollback is not slot switching.** Prefer an authorized transient
  `fastboot boot` trial only if the handset's bootloader has been proven to support
  it. Otherwise an explicitly authorized boot-partition trial requires the real
  backed-up p58 image and functioning recovery/fastboot restore route first.
* On failure, use the hardware route to restore the verified known-good boot
  image to boot only; do not touch recovery, system/vendor, vbmeta/verity,
  userdata or NV to compensate. Preserve pstore/logs before another reboot if
  possible. A failed rootfs can remain on userdata or be renamed in trusted
  recovery; restoring boot does not require deleting or formatting userdata.
* From authenticated rescue, inspect logs and `sync`; leave restarting/restoring
  an explicit operator action. Do not depend on a broken systemd login to roll back.

## 7. Verification boundary

Local checks exercise shell parsing/ShellCheck, Python syntax, rootfs dry-run and
negative provenance gates, synthetic fstab/UUID/crypto cases, cpio packaging and
credential defaults, plus a host-compiled C harness. The harness replaces syscalls
and exercises clear/FBE/unknown ioctl responses, successful mount order, seven
mount-failure rollback positions, same-root refusal and post-move rescue. It does
**not** mount host filesystems, boot systemd, build an ARM64 image or contact a phone.

Unverified: actual UDC/ACM enumeration, BusyBox login on this device, runtime ioctl
behavior on its real filesystem, pstore retention, cgroups/SELinux/userspace ABI,
Sailfish package resolution, compatible droid-hal/BSP/firmware, real systemd handoff,
repeat cold boots and rollback on the handset. The next CI/device round must prove
these, not replace them with a fabricated green report. No CI was dispatched and
no phone was flashed for this deliverable.

## Primary references

* [Official HADK](https://hadk.sailfishos.org/) — Android adaptation process.
* [Pinned hybris init](https://github.com/mer-hybris/hybris-boot/blob/a456e5c89d1110da18314dc1f7a4b5712fc5279c/init-script) — stowaways/switch-root and headless precedent, not a prescription to expose unauthenticated telnet.
* [Pinned HADK build helper](https://github.com/mer-hybris/droid-hal-device/blob/775f6c05123ca7e58422df1fcfd51943eb56920f/helpers/build_packages.sh) — separate droid-hal/config/version/MIC stages and fs image invocation.
* [Pinned MIC fs backend](https://github.com/sailfishos/mic/blob/d8f382b5b1402ac9044558cf9029ee339a7e4ce9/mic/imager/fs.py) — real filesystem-tree output without `--pack-to`.
* [Android FBE](https://source.android.com/docs/security/features/encryption/file-based) — per-directory policies/keys; ext4 signature is insufficient.
* [Linux fscrypt](https://docs.kernel.org/filesystems/fscrypt.html) — encrypted inode semantics and keys.
* [Linux configfs gadget](https://docs.kernel.org/usb/gadget_configfs.html) — function/configuration/UDC binding; hardware-specific support still needs testing.
* Saved device captures, boot policy and caveats remain in the repository's linked research report; they are not fresh phone observations.

## Public-source recheck references

[R1]: https://github.com/SailfishOS-MI-A2
[R2]: https://github.com/SailfishOS-MI-A2/droid-hal-jasmine_sprout/blob/2ef7f25fef0e8812f4128cab2ee071a52f721e19/droid-hal-jasmine_sprout.spec
[R3]: https://github.com/SailfishOS-MI-A2/droid-config-jasmine_sprout/tree/c4ef076f0cf5008cb59a370ed1086eacada2bdca
[R4]: https://github.com/SailfishOS-MI-A2/droid-hal-version-jasmine_sprout/blob/3aa4ed076440ce90c5a744d17b710ed5b378ebfd/rpm/droid-hal-version-jasmine_sprout.spec
[R5]: https://github.com/SailfishOS-MI-A2/Releases/releases/tag/20210726
[R6]: https://github.com/SailfishOS-MI-A2/Releases/releases/tag/20210323
[R7]: https://github.com/SailfishOS-MI-A2/local_manifests/blob/bf73f2e3dad55c59512a123acb633f4413eda53b/jasmine_sprout.xml
[R8]: https://github.com/SailfishOS-MI-A2/android_kernel_xiaomi_sdm660/blob/23caa3a67c005f0ed156bc98ad2f3f0bc3c28907/Makefile
[R9]: https://github.com/SailfishOS-MI-A2/droid-config-jasmine_sprout/blob/c4ef076f0cf5008cb59a370ed1086eacada2bdca/patterns/patterns-sailfish-device-adaptation-jasmine_sprout.inc
[R10]: https://github.com/SailfishOS-MI-A2/droid-config-jasmine_sprout/blob/c4ef076f0cf5008cb59a370ed1086eacada2bdca/installroot/usr/share/kickstarts/Jolla-@RELEASE@-jasmine_sprout-@ARCH@.ks
[R11]: https://repo.sailfishos.org/obs/nemo:/devel:/hw:/xiaomi:/
[R12]: https://forum.sailfishos.org/search.json?q=jasmine_sprout
[R13]: https://forum.sailfishos.org/t/mainline-kernel-support-for-snapdragon-660-and-630/2255
[R14]: https://forum.sailfishos.org/t/community-hardware-adaptations/14081
[R15]: https://forum.sailfishos.org/t/release-notes-finlayson-5-2-0-22/35632/1
[R16]: https://forum.sailfishos.org/t/release-notes-pispala-5-1-0-11/29751
[R17]: https://releases.sailfishos.org/sdk/installers/
[R18]: https://releases.sailfishos.org/sdk/installers/3.13.5/Sailfish_OS-5.1.0.11-Platform_SDK_Chroot-i486.tar.bz2
[R19]: https://releases.sailfishos.org/sdk/targets/Sailfish_OS-5.1.0.11-Sailfish_SDK_Tooling-i486.tar.7z
[R20]: https://releases.sailfishos.org/sdk/targets/Sailfish_OS-5.1.0.11-Sailfish_SDK_Target-aarch64.tar.7z
[R21]: https://releases.sailfishos.org/sdk/installers/3.5.7.deprecated/Sailfish_OS-Jolla_SDK-4.1.0.24-Platform_SDK_Chroot-i486.tar.bz2
[R22]: https://releases.sailfishos.org/sdk/targets/
[R23]: https://docs.sailfishos.org/Tools/Platform_SDK/Target_Installation/
[R24]: https://github.com/SailfishOS-MI-A2/android_device_xiaomi_jasmine_sprout/blob/57f3197fb6c4fc79e3463f09a77d2830a756fc88/BoardConfig.mk
[R25]: https://github.com/SailfishOS-MI-A2/android_device_xiaomi_wayne-common/blob/cc45c4986a55cafe441f7959803b7828e5ed712a/BoardConfigCommon.mk
[R26]: https://github.com/SailfishOS-MI-A2/android_device_xiaomi_jasmine_sprout/blob/57f3197fb6c4fc79e3463f09a77d2830a756fc88/rootdir/etc/fstab.qcom
[R27]: https://github.com/SailfishOS-MI-A2/droid-config-jasmine_sprout/blob/c4ef076f0cf5008cb59a370ed1086eacada2bdca/sparse/var/lib/flash-partition/device-info
