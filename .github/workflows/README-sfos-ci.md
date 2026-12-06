# SailfishOS wayne CI: build first, publish only verified assets

This lane builds **boot.img**, also named **hybris-boot.img** (identical bytes),
not a complete SailfishOS ROM. It creates an Android boot-header-v0 container
for the unlocked, A-only Mi 6X. CI never connects to or flashes a phone.
A structurally valid image is **not** proof of a successful device boot.

## Proven patterns and their sources

| New file | Pattern adapted from |
| --- | --- |
| `sfos-build.yml` | This repo's **`kernel-config-validate.yml`**: ubuntu-22.04, exact ZyCromerZ clang 16.0.6 URL, AOSP aarch64 GCC-4.9 archive/git fallback, shallow kernel + KernelSU, the vendor defconfig, explicit make compiler arguments, Image.gz-dtb. Narrow runner SDK cleanup comes from `phase1-disk-feasibility.yml`. |
| `sfos-release.yml` | **DevHamid/wayne-openwrt `.github/workflows/nightly.yml`**: one moving `nightly` tag/release, daily schedule, contents/actions write permissions. **`.github/workflows/build-2410-split-rom.yml`**: successful-build artifact reuse, release-tag handling, stable-tag changelog baseline, `gh release create --prerelease`, notes + asset upload. |
| `../scripts/changelog_local.py` | Copied from **wayne-openwrt `.github/scripts/changelog_local.py`**, supplied locally as `/opt/data/cache/scratch/wo/changelog_local.py`. Stdlib-only, conventional types, scopes/icons, breaking changes, contributors, commit and compare links. Adapted legacy mapping for this repo. |

Intentional safety improvements over the sibling nightly: use `workflow_call`
with a `needs` dependency instead of fire-and-forget dispatch; build and verify
**before** clearing the previous nightly. Serialize rolling releases, snapshot
the previous tag/release/assets, stage the replacement as a draft, download and
hash its actual uploaded assets, then publish. Build failure leaves the old
nightly untouched; upload failure never exposes an incomplete public release.

## Maintainer setup and dispatch

- Commit these files, `.github/scripts/sfos_image.py`, and
  `device/xiaomi/wayne/init/init.sfos` to **DevHamid/SailfishOS-wayne**. Keep the
  existing fragment, `init.wayne.rc`, and `touch.idc`. Install both workflows in
  the default branch for scheduled/manual discovery. No paid runner, custom
  runner label, external secret, AOSP sync, or private rootfs is required.
- Enable Actions. Repository/org policy must permit `GITHUB_TOKEN` with
  **`contents: write` + `actions: write`** for the release caller (matching the
  sibling dispatch pattern). The reusable build deliberately reduces its own
  permission to `contents: read`. Built-in `github.token` supplies `GH_TOKEN`.
  No PAT is needed. The local reusable call itself does not require dispatch.
- Run **Sailfish wayne boot image** with `artifact_name` (default
  `sfos-wayne-boot`) for an artifact only. Run **Sailfish wayne rolling nightly**
  with `release_tag=nightly` for build + auto-release. Other tags are rejected;
  stable version releases belong in a separate lane. Scheduled runs use
  `nightly` daily at **06:00 UTC** on the default branch.
- CLI equivalent: `gh workflow run sfos-release.yml --repo DevHamid/SailfishOS-wayne -f release_tag=nightly`.
- Both jobs use the free **ubuntu-22.04** hosted runner. The build shallow-clones
  only the kernel and small packer; cleans only the proven disposable SDK
  directories; checks for 10 GiB free; caps execution at 180 minutes. Free-tier
  quotas, network availability, and actual compile/disk success remain CI gates,
  not claims proven by local YAML checks. It never skips compilation when cross
  tools are absent: it fails. AOSP's archive may contain only binutils; test the
  cross binutils, not a nonexistent GCC executable, with `CC=clang` on every make.

## Image policy and gates

`Image.gz-dtb` already gzips the arm64 Image and appends DTBs; **do not gzip the
combined result again**. AOSP mkbootimg at `android-12.1.0_r27` packs header v0,
base `0x00000000`, page size `4096`, kernel offset `0x8000`, ramdisk offset
`0x1000000`, tags offset `0x100`. Hardware/bootdevice/USB cmdline values are
`qcom`, `c0c4000.sdhci`, and `a800000.dwc3`. The image must fit the 64 MiB boot
partition. Both image names, resolved config, provenance JSON, and SHA256SUMS
are uploaded only after all steps pass.

The ramdisk uses **real ARM64 static BusyBox** from signed Ubuntu Jammy package
indexes (isolated apt state), checks its ELF architecture/static linkage, and
checks applets through QEMU. `init.sfos` becomes executable `/init` in a
root-owned gzip/newc archive, including real console/null device nodes.
The existing Android `init.wayne.rc`/`touch.idc` are retained under
`/etc/device/xiaomi/wayne` as adaptation inputs; a shell cannot execute Android
`.rc` syntax. Running droid-hal/Android services is a later rootfs task.

**Disabling verity is real, not just a boot property:** this build disables
`DM_VERITY`, `DM_ANDROID_VERITY`, `DM_VERITY_AVB`, and `DM_VERITY_FEC`, then checks
the resolved config. Early init never imports Android fs_mgr/fstab, never creates
the Android `android-verity` mapping over `/dev/mmcblk0p61`, and never mounts
system/vendor. Its fstab contains only raw userdata `/dev/mmcblk0p64`. Cmdline
`androidboot.veritymode=disabled` is descriptive, not the sole mechanism.
This does **not** permanently disable verification for the installed Android
boot image or edit vbmeta/system/persist. Encrypted userdata is unsupported:
init stops, never formats, repairs, or silently drops into an unauthenticated shell.

The verifier checks gzip/arm64 magic + appended DTBs, header addresses/page size,
cmdline, partition limit, cpio entries/modes/symlinks/device nodes, static BusyBox,
resolved config, and SHA-identical kernel/ramdisk pack-unpack round trips.
Publication additionally checks source SHA, both image aliases, all checksums,
uploaded bytes, prerelease state, asset names/sizes, and the new nightly tag SHA.
Any verification failure stops that stage. No `continue-on-error` packaging.

## Rootfs TODO: exact switchroot mechanism, not an invented image

A full Sailfish rootfs/adaptation is **not built here**. Follow up using the
Sailfish SDK/HADK: build `droid-hal-wayne` and `droid-config-wayne` RPMs for the
selected Sailfish release, generate a matching kickstart and real rootfs with
`mic`, and validate its Android HAL/blob and kernel compatibility. Export the
rootfs as a versioned tar archive and keep its checksums/provenance. A future
assembly step may put **real** flat `rootfs*` asset files into `dist/` before
packing/checksumming; the upload/release steps attach every verified file there.
Update `build-info.json` rootfs metadata if that lane is implemented.

Installation is **switchroot on `/data/.stowaways/sailfishos`**, not A/B slots:
from a separately reviewed recovery/install flow, extract that real rootfs to
that directory on userdata (`mmcblk0p64`) preserving ownership, permissions,
symlinks, and xattrs. It must contain executable `/sbin/init` and real directories
`/dev`, `/proc`, `/sys`, `/data`. The boot ramdisk waits for the raw userdata
node, mounts ext4/f2fs at `/data`, bind-mounts the Sailfish directory at
`/newroot`, moves userdata/dev/proc/sys mounts under it, then **executes BusyBox
`switch_root /newroot /sbin/init` as PID 1**. Without the compatible rootfs it
reports the reason on the console and waits; this is not a ready-to-use OS.
No installation or flashing command is executed by either workflow.

## Changelog and recovery

`LEGACY_MAP` covers `CI`, `progress`, `Phase`, `Correct`, and
`SailfishOS-wayne`; special handling preserves `Phase N` scopes and classifies
`Phase N CI` as CI. Baseline order: reachable `v[0-9]*` tag, ancestral old nightly,
first commit. The lower bound is exclusive. The compare URL targets the immutable
built source SHA even though the displayed version is `nightly`. Local preview:

```sh
cd /path/to/SailfishOS-wayne
python3 .github/scripts/changelog_local.py --git . \
  --from 9e6975f2ff6ccc09b111379285eef69b6d4c17e5 --to HEAD \
  --repo DevHamid/SailfishOS-wayne
```

Build artifacts and `sfos-nightly-backup-<run>-<attempt>` rollback material are
retained for **14 days**. After a publication failure, download that backup and
inspect `release.json`, `tag.json`, `assets/`, and `nightly.bundle`. Do not promote
a partial draft. To restore, remove only the failed replacement nightly draft/tag,
fetch `refs/tags/nightly` from the saved bundle into a temporary ref, push it back
as `refs/tags/nightly`, then recreate the saved title/body/prerelease state and
upload the saved assets with `gh release create`/`upload`, checking their hashes.
This restores content/ref, not the old GitHub release's numeric ID, URL metadata,
or download counts. Review/delete no unrelated release. If snapshot/upload failed,
the clear step never ran. No remote release mutation is needed for local testing.
